"""Install the bundled Skill, refresh data from a trusted release and roll back."""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile, uuid, zipfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
NAME = 'lan-geng'
BUNDLE = ROOT / NAME
CAT = 'references/catalog.json'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(base, script):
    subprocess.run([sys.executable, '-B', '-X', 'utf8', str(base/'scripts'/script)], check=True)


def verify(base):
    for s in ['check_trials.py','validate_library.py','check_fusion.py']:
        run(base, s)


def read(path):
    return json.loads(path.read_text('utf-8-sig'))


def check_tree(path):
    require(not path.is_symlink() and not getattr(path,'is_junction',lambda:False)(), 'Linked path refused')
    for item in path.rglob('*'):
        require(not item.is_symlink() and not getattr(item,'is_junction',lambda:False)(), 'Linked file refused')


def download(repo):
    if not repo:
        remote = subprocess.check_output(['git','remote','get-url','origin'], cwd=ROOT, text=True).strip()
        repo = re.sub(r'^https://github.com/|^git@github.com:', '', remote).removesuffix('.git')
    require(re.fullmatch(r'[\w-]+/[\w.-]+',repo) and '..' not in repo, 'Specify --repo OWNER/REPOSITORY')
    base = 'https://github.com/'+repo+'/releases/latest/download/'
    def fetch(name,limit):
        with urlopen(base+name,timeout=30) as response:
            body=response.read(limit+1)
            require(len(body)<=limit, 'Oversized release file')
            return body
    data=fetch('catalog.json', 32*1024*1024)
    digest=fetch('catalog.json.sha256', 512).decode().split()[0]
    require(hashlib.sha256(data).hexdigest()==digest, 'Checksum mismatch')
    return json.loads(data)


def refresh(stage, incoming):
    previous=read(stage/CAT)
    require(previous.keys()==incoming.keys(), 'Schema changed. Use a new full release.')
    for k in previous:
        if k not in ('records','relations'):
            require(incoming[k]==previous[k], 'Different format or policy. Use a new full release.')
    for k in ('records','relations'):
        require(incoming[k][:len(previous[k])]==previous[k], 'Diverging data or downgrade. Keep your local edits.')
    if incoming==previous:
        return False
    for r in incoming['records'][len(previous['records']):]:
        require(r['origin_type']=='douyin' and r['introduced_in']=='weekly' and not r['shared_netfeel']
                and not r['original'] and re.fullmatch('dy-[a-z0-9-]+',r['record_id']), 'Expected weekly data')
        require(len(r['sources'])==1, 'Expected one source')
    (stage/CAT).write_text(json.dumps(incoming,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    for p in (stage/'SKILL.md',stage/'references/maintenance.md'):
        text=p.read_text('utf8')
        total=len(incoming['records'])
        dy=sum(r['origin_type']=='douyin' for r in incoming['records'])
        text=re.sub('共 [*][*][0-9]+ 条[*][*]，含原库',f'共 **{total} 条**，含原库',text)
        text=re.sub(r'(抖音抽象表达(?:\]\(douyin.md\))? )\d+ 条',lambda m:m[1]+str(dy)+' 条',text)
        p.write_text(text,encoding='utf8')
    run(stage,'render_library.py')
    return True


def publish():
    verify(BUNDLE)
    dist=ROOT/'dist'
    dist.mkdir(exist_ok=True)
    shutil.copyfile(BUNDLE/CAT,dist/'catalog.json')
    with zipfile.ZipFile(dist/(NAME+'.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for line in (BUNDLE/'package-files.txt').read_text('utf8').splitlines():
            p=BUNDLE/line
            require(p.resolve().is_relative_to(BUNDLE) and not p.is_symlink(), 'Invalid path')
            z.write(p,NAME+'/'+line)
    for path in [dist/'catalog.json',dist/(NAME+'.zip')]:
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        (dist/(path.name+'.sha256')).write_text(digest+'  '+path.name+'\n',encoding='ascii')


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=['install','update','rollback','check','build'])
    cli.add_argument('--root',type=Path,default=Path.home()/'.agents'/'skills')
    cli.add_argument('--replace',action='store_true')
    cli.add_argument('--repo')
    cli.add_argument('--file',type=Path)
    args=cli.parse_args()
    if args.action=='check':
        return verify(BUNDLE)
    if args.action=='build':
        return publish()
    base=args.root.expanduser().resolve()
    dest=base/NAME
    require(not dest.is_relative_to(ROOT) and not ROOT.is_relative_to(dest), 'Choose a separate installation path')
    backup=base.parent/('.'+base.name+'-meme-backups')
    check_tree(dest)
    check_tree(backup)
    if dest.exists():
        require((dest/'SKILL.md').is_file() and 'name: lan-geng' in (dest/'SKILL.md').read_text('utf8'), 'Unrecognized destination')
        require(args.action!='install' or args.replace,'Already installed. Back up and replace with install --replace.')
    else:
        require(args.action=='install','Install first')
    base.mkdir(parents=True,exist_ok=True)
    backup.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=backup) as tmp:
        stage=Path(tmp)/NAME
        if args.action=='rollback':
            latest=backup/'last'
            require(latest.is_file(),'No previous installation')
            key=latest.read_text().strip()
            require(re.fullmatch('[a-f0-9]{32}',key), 'Invalid backup identifier')
            source=backup/key
        else:
            source=BUNDLE if args.action=='install' else dest
        check_tree(source)
        shutil.copytree(source,stage,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.git'))
        if args.action=='update' and not refresh(stage,read(args.file) if args.file else download(args.repo)):
            print('Already up to date')
            return
        verify(stage)
        previous=backup/uuid.uuid4().hex
        if dest.exists():
            dest.rename(previous)
        try:
            stage.rename(dest)
        except BaseException:
            if previous.exists():
                previous.rename(dest)
            raise
        if previous.exists():
            (backup/'last').write_text(previous.name)
        print(args.action, dest)


if __name__=='__main__':
    main()
