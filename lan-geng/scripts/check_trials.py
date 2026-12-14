"""Rebuild the annotated reading sheet or verify stored trial constraints."""
import json, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'references'
def load(name):
    return json.loads((root/(name+'.json')).read_text(encoding='utf8'))
def size(text):
    return len(''.join(text.split()))
catalog=load('catalog')
by_id={r['record_id']:r for r in catalog['records']}
cases=load('trial-cases')
lines=['# 跨题材口播试跑','', '以下均为自拟测试稿，非真实经历。正文按非空白字符计数，含标点。用法说明不念。只检查文本，未进行真人盲听。','']
count=0
for case in cases:
    src=case['source']
    lines+=['## '+case['title'],'',f"原稿（{size(src)} 字）",'',src,'']
    for item in case['versions']:
        count+=1
        body=item['body']
        level=item['level']
        ids=item['entries']
        assert level in range(1,5) and body and item['note']
        assert all(k in src and k in body for k in case['locks']),case['title']
        assert len(set(ids))==len(ids)
        assert all(by_id[k]['shared_netfeel'] for k in ids) if level==1 else True
        for pair in catalog['relations']:
            if {pair['left'],pair['right']} <= set(ids):
                assert pair['kind']!='择一', pair
                if pair['kind']=='递进':
                    assert ids.index(pair['left'])<ids.index(pair['right'])
        names='、'.join(f"[{by_id[k]['name']}](library.md#{k})" for k in ids) or '未新增'
        diff=size(body)-size(src)
        print(case['title'],level,size(src),size(body),diff)
        lines += [f"### {level} 档（{size(body)} 字，{diff:+d}）",'',body,'',f"用法　{names}。{item['note']}",'']
        if item.get('anchors'):
            lines+=['核对　'+' → '.join(item['anchors']),'']
assert any({v['level'] for v in case['versions']}=={1,2,3,4} for case in cases)
assert any(v['level']==4 and not v['entries'] and v['body']==case['source'] for case in cases for v in case['versions'])
doc='\n'.join(lines)+'\n'
target=root/'trials.md'
if '--write' in sys.argv:
    target.write_text(doc,encoding='utf8')
assert target.read_text(encoding='utf8')==doc
print('PASS',len(cases),'inputs',count,'outputs')

