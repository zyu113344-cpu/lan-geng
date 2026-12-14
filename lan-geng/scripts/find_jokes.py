"""检索候选，最终语境由改稿时判断。只读本地资料。"""
from datetime import date
from calendar import monthrange
from pathlib import Path
import json, re, argparse
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
def catalog():
    return json.loads((ROOT/'references/catalog.json').read_text('utf8'))

def recent(r, today):
    y,m=divmod(today.year*12 + today.month - 4,12)
    cutoff=date(y,m+1,min(today.day,monthrange(y,m+1)[1]))
    posted=(r.get('douyin_evidence') or {}).get('posted')
    return bool(posted and cutoff.isoformat()<=posted<=today.isoformat())

def styles(r,today):
    return ['智能混合'] + r['joke']['styles'] + (['近期热梗'] if recent(r,today) else [])

def validate_joke(c,r):
    j=r.get('joke') or {}
    return (j.get('mechanism') in c['mechanisms'] and
            j.get('kind') in ('写法','反应','音画','网感','情境','抽象') and
            all(isinstance(j.get(k),str) and j[k].strip() for k in ['trigger','move']) and
            isinstance(j.get('cues'),list) and all(isinstance(t,str) and t.strip() for t in j['cues']) and
            isinstance(j.get('styles'),list) and set(j['styles'])<=set(c['styles'][2:]) and
            (r['origin_type']!='editorial-pattern' or j['kind']=='写法'))

def match(c,text,level=3,style='智能混合',today=None,mechanism=None,visual=False,limit=8,blocked=()):
    """Explicit event cues and local phrase overlap. Scores are query-only, never saved."""
    today=today or date.today()
    if style not in c['styles'] or level not in (1,2,3,4):
        raise ValueError('不支持的档位或风格')
    def grams(s):
        return set(re.findall(r'(?=([\u4e00-\u9fff]{2}))',s))
    query=grams(text)
    found=[]
    for r in c['records']:
        j=r['joke']; k=j['mechanism']
        if r['name'] in blocked or (mechanism and k!=mechanism): continue
        if level==1 and not r['shared_netfeel']: continue
        if not visual and (j['kind']=='音画' or re.search('必须有|仅食物|纯口播不强念',r['medium'])):continue
        if level>1 and style not in styles(r,today): continue
        if j['kind']=='写法': continue
        hints=set(t for t in j['cues'] if t in text)
        family=set(t for t in c['mechanisms'][k]['cues'] if t in text)
        exact=r['name']==text.strip() or (len(r['name'])>=4 and r['name'] in text)
        overlap=query & grams(j['trigger']+' '+r['scenario']+' '+r['example'])
        if not (exact or hints or mechanism or len(family)>=2 or (family and overlap) or len(overlap)>=3):continue
        score=30*exact+sum(4+len(t) for t in hints)+2*len(family)+min(6,len(overlap))
        if level>=3:score+=int(j['kind']=='抽象')+int(recent(r,today))
        score+=int(level in r['classified_levels'])
        found.append((score,r,sorted(hints|family|overlap)[:8]))
    ordered=[]; seen=Counter()
    while found and len(ordered)<limit:
        idx=max(range(len(found)),key=lambda n:found[n][0]-3*seen[found[n][1]['joke']['mechanism']])
        _,r,hits=found.pop(idx)
        j=r['joke'];seen[j['mechanism']]+=1
        ordered.append(dict(id=r['record_id'],name=r['name'],kind=j['kind'],mechanism=j['mechanism'],
                            trigger=j['trigger'],move=j['move'],hits=hits,example=r['example'],avoid=r['unsuitable_contexts'],
                            medium=r['medium'],recent=recent(r,today),date=(r.get('douyin_evidence') or {}).get('posted')))
    ids={r['id'] for r in ordered}
    names={r['record_id']:r['name'] for r in c['records'] if r['name'] not in blocked}
    pairs=[dict(p,first=names[p['left']],then=names[p['right']]) for p in c['relations']
           if {p['left'],p['right']}<=names.keys() and (p['left'] in ids or p['right'] in ids)] if level>=3 else []
    pairs.sort(key=lambda p: not {p['left'],p['right']}<=ids)
    return dict(candidates=ordered,related=pairs,as_of=today.isoformat())

if __name__=='__main__':
    c=catalog()
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('event')
    a.add_argument('--level',type=int,choices=range(1,5),default=3)
    a.add_argument('--style',choices=c['styles'],default='智能混合')
    a.add_argument('--date',type=date.fromisoformat,default=date.today())
    a.add_argument('--mechanism',choices=c['mechanisms'])
    a.add_argument('--visual',action='store_true')
    a.add_argument('--limit',type=int,default=6)
    opt=a.parse_args()
    p=Path.home()/'.web-meme-copy/preferences.json'
    blocked=json.loads(p.read_text('utf-8-sig')).get('blocked',[]) if p.exists() else []
    print(json.dumps(match(c,opt.event,opt.level,opt.style,opt.date,opt.mechanism,opt.visual,opt.limit,blocked),ensure_ascii=False,indent=2))
