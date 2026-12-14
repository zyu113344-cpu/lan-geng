"""用固定的作品时间测试检索和梗的实际落点。幽默感留给试读。"""
import json
from datetime import date
from find_jokes import ROOT, catalog, match, recent

c=catalog()
by={r['record_id']:r for r in c['records']}
day=date(2026,12,14)
cases=json.loads((ROOT/'references/trial-cases.json').read_text('utf8'))
tested=0
hits=set()
for case in cases:
    if 'event' not in case:continue
    candidates=match(c,case['event'],today=day)
    assert set(case['retrieve'])<={x['id'] for x in candidates['candidates']},case['title']
    for v in case['versions']:
        ids=v['entries']
        assert len(v['anchors'])==len(ids)
        assert len(v['body'])<=len(case['source'])*1.20,case['title']
        pos=0
        for k,anchor in zip(ids,v['anchors']):
            assert len(anchor)>=3 and anchor in v['body'][pos:],(case['title'],anchor)
            pos=v['body'].index(anchor,pos)+len(anchor)
            assert by[k]['joke']['kind'] not in ('网感','写法','音画')
        if v['level']<3:continue
        assert any(by[x]['joke']['kind']=='抽象' for x in ids)
        assert any(by[x]['origin_type']=='douyin' for x in ids)
        assert set(ids)<=set(case['retrieve'])
        if len(ids)>1:
            assert any(p['left']==ids[0] and p['right']==ids[1] and p['kind']!='择一' for p in candidates['related'])
        tested+=1
        hits.update(ids)
assert tested>=6 and len(hits)>=8
assert not match(c,'周三暂停开放',today=day)['candidates']
q='上台机会刚一出现，自己先说嘴笨，拒绝了机会保住人设'
a=match(c,q,4,'近期热梗',day)['candidates']
assert {'露头就秒','还好我反应够快'}<={x['name'] for x in a[:3]}
assert all(x['recent'] for x in a)
assert not any(x['name']=='露头就秒' for x in match(c,q,4,'近期热梗',day,blocked=['露头就秒'])['candidates'])
assert all(by[x['id']]['shared_netfeel'] for x in match(c,q,1,today=day)['candidates'])
assert recent({'douyin_evidence':{'posted':'2026-09-14'}},day)
assert not recent({'douyin_evidence':{'posted':'2026-09-13'}},day)
print('PASS',tested,'annotated readings;',len(hits),'distinct terms;',len([i for i in hits if recent(by[i],day)]),'recent examples')
