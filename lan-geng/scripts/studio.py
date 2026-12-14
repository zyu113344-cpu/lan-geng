"""Local preview, decision import and validated weekly builds. No network access."""
import sys,json,re,hashlib,shutil,subprocess,tempfile,zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
home=Path.home()/'.web-meme-copy'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
    tmp.replace(p)
def check(test):
    if not test:raise ValueError('Invalid or stale selection / draft')
from datetime import date
from find_jokes import catalog, styles, recent, validate_joke

def prepare(d,c,local):
    """Verify every reference before displaying the author's choices."""
    date_at=date.fromisoformat(d.get('as_of') or date.today().isoformat())
    d['as_of']=date_at.isoformat()
    d['styles']=c['styles']
    d['style']=d.get('style') or local.get('style') or c['styles'][0]
    d['level']=int(d.get('level') or local.get('level') or 2)
    check(d['style'] in d['styles'] and d['level'] in range(1,5))
    by={x['record_id']:x for x in c['records']}
    d['info']={}
    for r in d['rows']:
        check(r['original'].strip())
        if r.get('fixed'):continue
        keys=r['variants']
        check(r['plain'].strip() and 'A' in keys and 1 in keys['A']['levels'])
        for key,v in keys.items():
            check(re.fullmatch('[A-Z]',key) and v['text'].strip())
            check(v['levels'] and set(v['levels'])<={1,2,3,4})
            ids=v['ids']
            check(len(ids)==len(set(ids)) and all(k in by and by[k]['name'] not in local.get('blocked',[]) for k in ids))
            check(not ids or v.get('why'))
            if 1 in v['levels']:check(all(by[k]['shared_netfeel'] for k in ids))
            if key=='D':check(sum(by[k]['joke']['kind'] not in ('网感','写法','音画') for k in ids)>=2 and v.get('bridge'))
            if key in ('C','D'):check(any(by[k]['joke']['kind']=='抽象' for k in ids))
            for pair in c['relations']:
                a,b=pair['left'],pair['right']
                if a in ids and b in ids:
                    check(pair['kind']!='择一' and (pair['kind']!='递进' or ids.index(a)<ids.index(b)))
            for rid in ids:
                x=by[rid]
                d['info'][rid]={k:x.get(k) for k in ('name','joke','medium','example','unsuitable_contexts','sources','like_observed_at','work_likes','comment_likes','douyin_evidence')}
                d['info'][rid]['recent']=recent(x,date_at)
            available={s for k in ids for s in styles(by[k],date_at)}
            v['styles']=['智能混合']+[s for s in d['styles'][1:] if s in available and s in v.get('styles',d['styles'])]
            for lock in r.get('locks',[]):check(lock in v['text'] and lock in r['original'] and lock in r['plain'])
        if r.get('default'):check(r['default'] in keys)
        if r.get('neutral'):check(not any(v['ids'] for v in keys.values()))
        for lv,route in r.get('routes',{}).items():
            for style,key in route.items():
                check(key in keys and int(lv) in keys[key]['levels'] and style in keys[key]['styles'])

def main():
    cmd,src,*args=sys.argv[1:]
    src=Path(src).resolve()
    check(not src.is_relative_to(root))
    d=read(src)
    rows=d['rows']
    weekly=d['kind']=='weekly'
    check(rows and d['kind'] in ('weekly','draft'))
    token=hashlib.sha256(src.read_bytes()).hexdigest()[:16]
    pref=home/'preferences.json'
    local=read(pref) if pref.exists() else {}
    modern=not weekly and d.get('schema')==3
    if modern:prepare(d,catalog(),local)
    for r in rows:
        check(r['name'])
        if weekly:
            check(re.fullmatch(r'https://www.douyin.com/video/\d+',r['url']))
            check(r['name'] not in local.get('blocked',[]))
        elif not modern and not r.get('fixed'):
            check(all(r.get(k) for k in ['A','B','轻','中','重','plain']))
    if cmd=='page':
        display=dict(d,id=token,weekly=weekly)
        display['rows']=[{k:v for k,v in r.items() if k!='record'} for r in rows]
        html=(root/'scripts/studio.html').read_text('utf8').replace('__DATA__',json.dumps(display,ensure_ascii=False).replace('<',r'\u003c'))
        src.with_suffix('.html').write_text(html,'utf8')
        print('meme-'+token+'.json')
        return
    check(cmd=='apply')
    reply=read(Path(args[0]))
    check(reply['id']==token and len(reply['state'])==len(rows))
    texts=[];approved=[];blocked=[];history=[]
    for r,s in zip(rows,reply['state']):
        k=s['choice'];history.append(k)
        if weekly:
            check(k in ['收录','跳过','不再推荐'])
            if k=='不再推荐':blocked.append(r['name'])
            if k=='收录':approved.append(r)
        else:
            allowed=list(r.get('variants',{})) if modern else ['A','B','轻','中','重']
            check(k in ['原稿','删除','自改']+allowed)
            check(not r.get('fixed') or k=='原稿')
            if modern and k in allowed:
                val=r['variants'][k]['text']
            else:
                val=s.get('custom') if k=='自改' else r[{'原稿':'original','删除':'plain'}.get(k,k)]
            check(isinstance(val,str) and val.strip())
            check(all(t in val for t in r.get('locks',[])))
            texts.append(val)
    if reply.get('refresh'):
        check(weekly)
        print('换一批，未应用此批选择');return
    if approved:
        build(approved,src.parent,token)
    if texts:src.with_suffix('.txt').write_text('\n\n'.join(texts),'utf8')
    if blocked:local['blocked']=sorted(set(local.get('blocked',[])+blocked))
    if reply.get('preferences'):
        p=reply['preferences']
        check(p['level'] in ['','1','2','3','4'] and 60<=p['speed']<=600 and isinstance(p['note'],str))
        if not p['level']:p['level']=local.get('level','')
        local.update({k:p[k] for k in ('level','speed','note')})
        if modern:
            check(p.get('style') in d['styles'])
            local['style']=p['style']
            feedback=[dict(row=n+1,choice=s['choice'],reason=s['feedback']) for n,s in enumerate(reply['state']) if s.get('feedback') in ['自然好笑','太刻意','太淡','看不懂','太长']]
            if feedback:local.setdefault('feedback',{})[token]=feedback
        local.setdefault('choices',{})[token]=list(zip([r['name'] for r in rows],history))
    if blocked or reply.get('preferences'):write(pref,local)
    print('Processed',token)
def build(approved,out,token):
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)/root.name
        shutil.copytree(root,stage,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.git'))
        cat=stage/'references/catalog.json'
        c=read(cat)
        for r in approved:
            x=r['record']
            check(x['name']==r['name'] and x['scenario']==r['logic'] and x['example']==r['example'])
            check(x['origin_type']=='douyin' and x['introduced_in']=='weekly' and x['original'] is None)
            check(x['work_likes']==r['work'] and x['comment_likes']==r.get('comment') and x['douyin_evidence']['posted']==r['date'])
            check(len(x['sources'])==1 and x['sources'][0]['url']==r['url'])
            check(re.fullmatch('dy-[0-9a-z-]+',x['record_id']))
            check(validate_joke(c,x))
            c['records'].append(x)
        write(cat,c)
        for path in [stage/'SKILL.md',stage/'references/maintenance.md']:
            text=path.read_text('utf8')
            dy=sum(x['origin_type']=='douyin' for x in c['records'])
            text=re.sub(r'共 \*\*\d+ 条\*\*，含原库',f"共 **{len(c['records'])} 条**，含原库",text)
            text=re.sub(r'(抖音抽象表达(?:\]\(douyin.md\))? )\d+ 条',lambda m:m[1]+str(dy)+' 条',text)
            path.write_text(text,'utf8')
        for script in ['render_library','check_trials','check_fusion','validate_library']:
            subprocess.run([sys.executable,'-B','-X','utf8',str(stage/'scripts'/(script+'.py'))],check=True)
        package=out/('weekly-'+token+'.zip')
        with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED) as z:
            for f in stage.rglob('*'):
                if f.is_file():z.write(f,f.relative_to(stage.parent))
        print(package)
if __name__=='__main__':main()

