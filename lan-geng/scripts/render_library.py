"""Render reader views from catalog.json. No approval, scoring or data mutation."""
from collections import Counter
from datetime import date
from calendar import monthrange
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]


def cell(value):
    return str(value).replace('|', '／').replace('\n', ' ')


def render(catalog):
    records = catalog['records']
    counts = Counter(r['original']['file'] for r in records if r['original'])
    origins = Counter(r['origin_type'] for r in records)
    shared = [r for r in records if r['shared_netfeel']]
    index = [
        '# 全量梗库索引', '',
        f'当前版本 v{catalog["skill_version"]}。共 {len(records)} 条记录（原库 {origins["original-zip"]}＋GitHub 来源 {origins["github"]}＋抖音抽象 {origins["douyin"]}＋自编口播手法 {origins["editorial-pattern"]}），全部可用，基础权重全部为 1。', '',
        '原分组只作资料追溯，不代表优先级。列表顺序、编号大小、出现先后不增加权重；具体语境只决定本次是否合适。', '',
        '读 [全部词条](library.md) 选用；[catalog.json](catalog.json) 是唯一维护数据源。本页和旧文件名下的分组索引均由脚本生成。', '',
        '| 原记录来源 | 记录数 | 当前可用性／权重 |', '| --- | --- | --- |',
        f'| [原 approved 分组](approved.md) | {counts["references/approved.md"]} | 全部可用／1 |',
        f'| [原 base 分组](base.md) | {counts["references/base.md"]} | 全部可用／1 |',
        f'| [原 pending 分组](pending.md) | {counts["references/pending.md"]} | 全部可用／1 |',
        f'| [GitHub 来源](external-sources.md) | {origins["github"]} | 全部可用／1 |',
        f'| [抖音抽象与高赞评论](douyin.md) | {origins["douyin"]} | 全部可用／1 |',
        f'| [自编口播手法](spoken-functions.md) | {origins["editorial-pattern"]} | 全部可用／1 |', '',
        '## 按四档与网感查找', '',
        '- [1 原味](levels/1-original.md)：保留白话逻辑，允许共享网感词自然措辞，不另起独立梗包袱。',
        '- [2 轻度](levels/2-light.md)：低密度、低抽象，少量合适落点。',
        '- [3 中度](levels/3-medium.md)：依据篇幅用多个合适梗，密度和抽象程度高于轻度。',
        '- [4 高度](levels/4-high.md)：同篇幅内更密集、更抽象，主线清楚，结论正常讲。',
        f'- [网感共用分类](netfeel.md)：{len(shared)} 条，1–4 档全部可用。', '',
        '- [口播用法索引](spoken-functions.md)：从句子需要的作用找表达。也可[按笑点选梗](mechanisms.md)。', '',
        '一个条目可归入多个档位；档位按梗的密度和抽象程度共同递增，具体数量依据原稿篇幅。分类不改变权重。主要在原句内调整，不因升档大面积扩写。[档位与篇幅控制](level-control.md)。', '',
        '数字梗「67（six seven）」没有原批次编号；原编号 67 的条目是「气笑了」。二者均可用、同权。末尾无编号「有种经济上行的美」仍不补造原编号。', '',
        '原始文件见 [v0.3 原入口存档](history/v0.3/SKILL.original.txt) 和 [输入哈希清单](history/source-manifest.json)。历史里的“待审”“仅参考”“不默认调用”是旧决定，已由当前全量授权覆盖。未收录的固定后句不补猜。', '',
        '## 全量目录', '', '| 梗名 | 检索标签 | 分类档位 | 原来源／原编号 | 当前状态 | 基础权重 |', '| --- | --- | --- | --- | --- | --- |',
    ]
    full = ['# 全量梗库', '',
            f'{len(records)} 条全部保存、全部可用、同等基础权重 1；没有优选层、待审层或低权重层。具体场景、画面与受众条件照常匹配。', '',
            '本文件由 [catalog.json](catalog.json) 生成；维护数据后运行 `python scripts/render_library.py`。原始记录逐字存于 JSON 的 original.cells 及 [历史文件](history/v0.3/SKILL.original.txt)，当前字段只移除旧审批门槛，不改写例句风格。', '',
            '例句为自拟示范，不是真实经历；新增网感词的说明和例句是本项目整理。赞数来自各条标注的快照，缺失不记作 0。GitHub 词名已核对，原抖音链接未重新访问；均不作为首发证明。', '',
            'GitHub 新增词的署名、许可和整理范围见 [外部资料与署名](external-sources.md)。', '']
    grouped = {name: [f'# 原 {name} 分组索引', '',
                       '本文件名仅为保留旧路径。以下条目现在全部可用、基础权重 1，与其他分组同权；旧审核状态不生效。', '',
                       '[返回全量索引](library-index.md) · [全部词条](library.md)', '',
                       '| 原记录名称 | 当前梗名／词条 | 状态 | 基础权重 |', '| --- | --- | --- | --- |']
               for name in ('approved', 'base', 'pending')}
    for r in records:
        rid, original = r['record_id'], r['original']
        source = original['file'].split('/')[-1].removesuffix('.md') if original else (
            '自编口播手法' if r['origin_type'] == 'editorial-pattern' else ('抖音' if r['origin_type']=='douyin' else 'GitHub 来源')
        )
        number = original['number'] if original and original['number'] is not None else '无编号'
        levels = '／'.join(str(n) for n in r['classified_levels'])
        index.append(f'| [{cell(r["name"])}](library.md#{rid}) | {cell("／".join(r["tags"]))} | {levels} | {source}／{number} | 可用 | 1 |')
        if original:
            grouped[source].append(f'| {cell(original["cells"][0])} | [{cell(r["name"])}](library.md#{rid}) | 可用 | 1 |')
        full.extend([f'<a id="{rid}"></a>', '', f'## {r["name"]}', '',
                     f'- 当前状态：可用；基础权重：1。记录键：`{rid}`（检索键，不是新增梗编号）。',
                     f'- 原分组／原编号：{original["group"] if original else source}／{number}。',
                     f'- 分类档位：{levels}；主分类：{r["primary_level"]}。{r["classification_reason"]}',
                     f'- 四档共用网感：{"是" if r["shared_netfeel"] else "否，按本次叙述作用选用"}。',
                     f'- 检索标签：{"／".join(r["tags"])}。',
                     f'- 使用场景：{r["scenario"]}', f'- 适合的位置：{r["position"]}',
                     f'- 口播或画面：{r["medium"]}', f'- 自然例句：{r["example"]}',
                     f'- 不适用／禁用场景：{r["unsuitable_contexts"]}',
                     f'- 来源说明：{r["source_note"]}',
                     f'- 作品赞：{r["work_likes"] or "未提供"}；评论赞：{r["comment_likes"] or "未记录"}；查阅日期：{r["like_observed_at"] or "未提供"}。' ])
        for s in r['sources']:
            full.append(f'- 来源：[{s["type"]}]({s["url"]})；{s["verification"]}。')
        mode = catalog['delivery_modes'][r['delivery']]
        full.extend([f"- 语气建议：{mode['voice']}。接前文：{mode['before']}，以本条使用场景为准。接后文：{mode['after']}。",
                     f"- 口播作用：{r['spoken_function']}。题材举例：{r.get('topic','按原场景判断')}。"])
        j=r['joke']
        full.extend([f"- {j['kind']} · {j['mechanism']}　{j['trigger']}", f"- 接法　{j['move']}"])
        if r.get('plain_rewrite'):
            full.append(f'- 白话对照：{r["plain_rewrite"]}')
        full.append('')
    out = {'references/library-index.md': '\n'.join(index) + '\n',
           'references/library.md': '\n'.join(full) + '\n'}
    out.update({f'references/{name}.md': '\n'.join(lines) + '\n' for name, lines in grouped.items()})
    level_names = {1: ('原味', '1-original'), 2: ('轻度', '2-light'), 3: ('中度', '3-medium'), 4: ('高度', '4-high')}
    for n, (title, filename) in level_names.items():
        selected = [r for r in records if n in r['classified_levels']]
        lines = [f'# {n} 档：{title}', '',
                 f'本目录 {len(selected)} 条，基础权重均为 1。分类可重叠，不改变全量可用状态；成稿按篇幅安排密度与抽象程度，升档不扩长篇。', '',
                 '[全量索引](../library-index.md) · [四档共用网感](../netfeel.md) · [档位与篇幅控制](../level-control.md)', '']
        if n == 1:
            lines += ['按用户最新要求，原味也可以使用共用网感词作为正常措辞。只改逻辑、节奏和说法，不另加独立梗句、梗框架或小剧场。', '']
        else:
            lines += ['按原稿篇幅安排有效落点；本档较低档同时提高梗密度与抽象程度。共用普通词不冒充独立梗，具体梗形成笑点时可计入但不重复计数；缺少适配不硬塞，也不扩故事凑数。', '']
        lines += ['| 梗名 | 本档角色 | 原有场景 |', '| --- | --- | --- |']
        for r in selected:
            role = '共用网感措辞' if r['shared_netfeel'] else {2: '局部落句', 3: '框架组织／局部演绎', 4: '角色／小剧场'}[n]
            lines.append(f'| [{cell(r["name"])}](../library.md#{r["record_id"]}) | {role} | {cell(r["scenario"])} |')
        out[f'references/levels/{filename}.md'] = '\n'.join(lines) + '\n'
    netfeel = ['# 网感共用词汇', '',
               f'共 {len(shared)} 条，全部可用、基础权重 1，适用于 1／2／3／4 档。', '',
               '用于让表达更顺口、有反应和具体感。1 档允许词汇级润色；2／3／4 档按原稿篇幅逐步提高有效梗密度与抽象程度。具体梗可计作有效包袱，普通程度词不冒充多个独立梗。不为用词大面积扩写。', '',
               '[全量索引](library-index.md) · [GitHub 来源与署名](external-sources.md)', '',
               '| 词汇 | 功能 | 适合位置 | 简短自拟例句 | 来源 |', '| --- | --- | --- | --- | --- |']
    for r in shared:
        netfeel.append(f'| [{cell(r["name"])}](library.md#{r["record_id"]}) | {cell(r.get("netfeel_category", "口语措辞／短反应"))} | {cell(r["position"])} | {cell(r["example"])} | {"原库" if r["original"] else "GitHub 核对词名＋本项目整理"} |')
    out['references/netfeel.md'] = '\n'.join(netfeel) + '\n'
    mechanisms=['# 按笑点选梗', '', '先把原稿缩成一句事件，再找相同的因果或反差。点击梗名检查例句、媒介和禁用条件。类别不改变权重。', '']
    for name,spec in catalog['mechanisms'].items():
        group=[r for r in records if r['joke']['mechanism']==name]
        if not group: continue
        mechanisms.extend([f'## {name}（{len(group)}）','',spec['move'],'','| 词条 | 作用 | 触发条件 |','|---|---|---|'])
        for r in group:
            j=r['joke']
            mechanisms.append(f"| [{cell(r['name'])}](library.md#{r['record_id']}) | {j['kind']} | {cell(j['trigger'])} |")
        mechanisms.append('')
    out['references/mechanisms.md']=chr(10).join(mechanisms)+chr(10)
    by_function = {}
    for record in records:
        if 'spoken_function' in record:
            by_function.setdefault(record['spoken_function'], []).append(record)
    functions = ['# 口播用法索引', '',
                 '从一句话需要起的作用入手。例句和白话对照都可以按原稿人称、语气和具体动作改写。覆盖全库，具体语气和接法见词条，完整记录见全量索引。', '',
                 '[全量索引](library-index.md) · [档位与篇幅控制](level-control.md)', '']
    for category, group in by_function.items():
        functions.extend([f'## {category}', '', '| 词条或手法 | 适合在哪一句用 | 口播例句 | 白话对照 |', '| --- | --- | --- | --- |'])
        for record in group:
            name = f'[{cell(record["name"])}](library.md#{record["record_id"]})'
            functions.append('| ' + ' | '.join([name, cell(record['scenario']), cell(record['example']), cell(record.get('plain_rewrite', '—'))]) + ' |')
        functions.append('')
    out['references/spoken-functions.md'] = '\n'.join(functions) + '\n'
    links = {r['record_id']: f"[{cell(r['name'])}](library.md#{r['record_id']})" for r in records}
    lines = ['# 多梗关系表', '', '按原稿的变化选择。递进有方向，共句只占一个落点，回扣需改变原话的意义，择一不叠用。没有列出的组合也可以按同样条件判断。', '',
             '| 关系 | 前项 | 后项 | 接得上的条件 | 停用或缩短 |', '| --- | --- | --- | --- | --- |']
    for pair in catalog['relations']:
        lines.append('| ' + ' | '.join([pair['kind'],links[pair['left']],links[pair['right']],cell(pair['when']),cell(pair['stop'])]) + ' |')
    out['references/relations.md'] = chr(10).join(lines) + chr(10)
    dy = [r for r in records if r['origin_type']=='douyin']
    observed = sorted({r['like_observed_at'] for r in dy})
    as_of = date.fromisoformat(observed[-1])
    year, month = divmod(as_of.year * 12 + as_of.month - 4, 12)
    month += 1
    cutoff = date(year, month, min(as_of.day, monthrange(year, month)[1])).isoformat()
    lines=['# 抖音高赞作品和评论里的抽象梗','',f"本批 {len(dy)} 条，来自 {len({r['sources'][0]['url'] for r in dy})} 个作品页，其中 {sum(bool(r['comment_likes']) for r in dy)} 条取自评论。截至 {as_of} 分批查阅公开网页搜索快照，抓取时间不一。一般作品门槛 5 万赞，近期补充为 1 万至不足 5 万赞，评论另要求 1 万赞。数值保留页面显示精度，非实时排名。空白代表未记录。",'',
           '按标题、标签或评论提炼梗名和结构，未逐条观看视频。点词名看自拟用法，点日期查作品。赞数属于原作品或评论，不属于改写后的句式。评论只有所在作品链接，可能因排序变化找不到。', '',
           '| 梗与用法 | 原逻辑 | 作品发布日期 | 作品赞 | 评论赞 | 查阅日 | 标题或评论检索片段 |','|---|---|---|---|---|---|---|']
    for r in dy:
        e=r['douyin_evidence']
        lines.append(f"| [{cell(r['name'])}](library.md#{r['record_id']}) | {cell(r['scenario'])} | [{e['posted']}]({r['sources'][0]['url']}) | {r['work_likes']} | {r['comment_likes'] or ''} | {r['like_observed_at']} | {e['field']} · {cell(e['comment_hint'] or e['title_hint'])} |")
    out['references/douyin.md']=chr(10).join(lines)+chr(10)
    latest=[r for r in dy if r.get('introduced_in') in ('1.4', 'weekly')]
    lines=['# 按作品日期查梗', '', f'更新至 {as_of}，包含 v1.4 与历次周审收录。近三个月从 {cutoff} 算起。按示例作品的日期分组，旧梗也有新用例。日期不能证明梗的首发时间或近期流行度。粗分题材的依据是原稿动作。先读条件，别直接抄梗名。', '', '[作品与评论线索](douyin.md) · [搭配与停用](relations.md)', '']
    for title,group in [('近三个月 · 作品至少 5 万赞',[r for r in latest if r['douyin_evidence']['posted']>=cutoff and float(r['work_likes'][:-1])>=5]),('近期补充 · 作品 1 万至不足 5 万赞',[r for r in latest if r['douyin_evidence']['posted']>=cutoff and float(r['work_likes'][:-1])<5]),('较早用例与经典句式',[r for r in latest if r['douyin_evidence']['posted']<cutoff])]:
        lines += [f'## {title}（{len(group)} 条）','','| 梗 | 原稿需具备的条件 | 口播或画面示例 | 作品日期 | 作品赞 | 评论赞 |','|---|---|---|---|---|---|']
        for r in sorted(group,key=lambda i:i['douyin_evidence']['posted'],reverse=True):
            lines.append(f"| {links[r['record_id']]} | {cell(r['scenario'])} | {cell(r['example'])} | [{r['douyin_evidence']['posted']}]({r['sources'][0]['url']}) | {r['work_likes']} | {r['comment_likes'] or '—'} |")
        lines.append('')
    out['references/recent.md']=chr(10).join(lines)+chr(10)
    return out


def main():
    catalog = json.loads((ROOT / 'references/catalog.json').read_text(encoding='utf-8'))
    for rel, content in render(catalog).items():
        (ROOT / rel).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / rel).write_text(content, encoding='utf-8')
    print(f'Rendered library views for {len(catalog["records"])} records.')


if __name__ == '__main__':
    main()
