"""Validate preservation, equal availability, classification, evidence and generated views."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re
from urllib.parse import unquote

from render_library import render
from find_jokes import validate_joke

ROOT = Path(__file__).resolve().parents[1]


def table_rows(text):
    return [[cell.strip() for cell in line.strip().strip('|').split('|')]
            for line in text.splitlines() if line.startswith('| ')
            and not line.startswith(('| 梗 |', '| ---'))]


from functools import lru_cache

@lru_cache(maxsize=None)
def anchors(path):
    text = path.read_text(encoding='utf-8')
    explicit = set(re.findall(r'<a id="([^"]+)"', text))
    for heading in re.findall(r'^#+\s+(.+)$', text, flags=re.M):
        explicit.add(re.sub(r'[^\w\s-]', '', heading.lower()).replace(' ', '-'))
    return explicit


def main():
    problems = []

    def check(condition, message):
        if not condition:
            problems.append(message)

    manifest = json.loads((ROOT / 'references/history/source-manifest.json').read_text(encoding='utf-8'))
    for rel, digest in manifest['files'].items():
        path = ROOT / 'references/history/v0.3' / manifest.get('archive_paths', {}).get(rel, rel)
        check(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest,
              f'Historical bytes changed or absent: {rel}')

    catalog = json.loads((ROOT / 'references/catalog.json').read_text(encoding='utf-8'))
    check([p.relative_to(ROOT).as_posix() for p in ROOT.rglob('SKILL.md')] == ['SKILL.md'],
          'Historical entry point would be discovered as a duplicate skill')
    records = catalog['records']
    ids = {r['record_id'] for r in records}
    pairs = set()
    for pair in catalog['relations']:
        key = frozenset([pair['left'], pair['right']])
        check(len(key)==2 and key <= ids and key not in pairs, f'Invalid relation: {pair}')
        pairs.add(key)
        check(pair['kind'] in ('共句','递进','择一','回扣') and pair['when'] and pair['stop'], 'Incomplete relation')
    for r in records:
        check(validate_joke(catalog,r), f"Missing joke mechanism: {r['name']}")
        mode = catalog['delivery_modes'].get(r.get('delivery'), {})
        check(all(mode.get(k) for k in ('before','voice','after')) and r.get('plain_rewrite') and r.get('spoken_function'), f"Missing use: {r['name']}")
    print(f"Checked delivery for {len(records)} records and {len(pairs)} pairs")
    originals = [r for r in records if r['origin_type'] == 'original-zip']
    new = [r for r in records if r['origin_type'] == 'github']
    patterns = [r for r in records if r['origin_type'] == 'editorial-pattern']
    shared = [r for r in records if r['shared_netfeel']]
    check(len(originals) == 225, 'Original archive is missing records')
    check(len(records) == len(originals) + len(new) + len(patterns) + sum(r["origin_type"]=="douyin" for r in records), 'Unrecognized record provenance')
    check(len({r['record_id'] for r in records}) == len(records), 'Duplicate record IDs')
    check(len({r['name'] for r in records}) == len(records), 'Duplicate exact names')
    check(catalog['policy']['all_records_available'] is True and catalog['policy']['default_weight'] == 1,
          'Policy does not enable full equal-weight use')
    required = ['name', 'scenario', 'position', 'medium', 'example', 'unsuitable_contexts',
                'tags', 'source_note', 'classified_levels', 'classification_reason']
    old_gates = ['未经用户逐条批准进入成稿', '把图文收录当成口播批准', '不自动进成稿', '自动选用；恢复已拒绝']
    for r in records:
        check(r['status'] == 'available' and r['weight'] == 1, f'Not available/equal-weight: {r["name"]}')
        check(all(r.get(field) for field in required), f'Missing field: {r["name"]}')
        if r.get('introduced_in') == '0.7':
            check(r.get('spoken_function') and r.get('plain_rewrite'), f'Missing oral use or plain rendering: {r["name"]}')
        if r['origin_type'] == 'editorial-pattern':
            check(not r['sources'] and 'upstream_entry_index' not in r, f'Editorial pattern claims external source: {r["name"]}')
        levels = r['classified_levels']
        check(levels == sorted(set(levels)) and set(levels) <= {1, 2, 3, 4}, f'Invalid levels: {r["name"]}')
        check(r['primary_level'] in levels, f'Primary classification absent: {r["name"]}')
        if r['shared_netfeel']:
            check(levels == [1, 2, 3, 4], f'Shared vocabulary unavailable in some level: {r["name"]}')
        active = '\n'.join(r[field] for field in ('scenario', 'position', 'medium', 'example', 'unsuitable_contexts'))
        check(not any(gate in active for gate in old_gates), f'Old approval gate in active usage: {r["name"]}')
        if r['origin_type']=='douyin':
            e=r['douyin_evidence']
            def enough(display, low):
                return re.fullmatch(r'[0-9]+(?:[.][0-9]+)?万',display or '') and float(display[:-1])>=low
            check(enough(r['work_likes'],1 if ((r.get('introduced_in')=='1.4' and e['posted']>='2026-09-12') or (r.get('introduced_in')=='weekly' and (__import__('datetime').date.fromisoformat(r['like_observed_at'])-__import__('datetime').date.fromisoformat(e['posted'])).days<=92)) else 5) and e['posted']<=r['like_observed_at'] and e['title_hint'], r['name'])
            check(re.fullmatch(r'https://www.douyin.com/video/[0-9]+',r['sources'][0]['url']),r['name'])
            check((e['field']=='评论' and e['comment_hint'] and enough(r['comment_likes'],1)) or (e['field']=='标题或话题' and not e['comment_hint'] and r['comment_likes'] is None),r['name'])
        else:
            check(all(r[field] is None for field in ('work_likes', 'comment_likes', 'like_observed_at')),
              f'Unsupported like count or timestamp: {r["name"]}')

    for name, expected in [('approved', 120), ('base', 54), ('pending', 51)]:
        rows = table_rows((ROOT / f'references/history/v0.3/references/{name}.md').read_text(encoding='utf-8'))
        selected = [r for r in originals if r['original']['file'] == f'references/{name}.md']
        check(len(rows) == len(selected) == expected, f'Original group count changed: {name}')
        check(rows == [r['original']['cells'] for r in selected], f'Original text/order changed: {name}')
        check([r['original']['row_ordinal'] for r in selected] == list(range(1, expected + 1)),
              f'Original row ordinals changed: {name}')
        for r in selected:
            original_label = r['original']['cells'][0]
            match = re.match(r'^(\d+) (.*)$', original_label)
            check(r['name'] == (match.group(2) if match else original_label), f'Original name changed: {original_label}')
            check(r['original']['number'] == (int(match.group(1)) if match else None), f'Original number changed: {original_label}')
        print(f'{name}: preserved {len(selected)} original rows and fields')

    for source, expected in [('approved', list(range(1, 51))), ('pending', list(range(51, 101)))]:
        actual = [r['original']['number'] for r in originals
                  if r['original']['file'] == f'references/{source}.md' and r['original']['number'] is not None]
        check(actual == expected, f'Batch numbering changed: {source}')
    by_name = {r['name']: r for r in records}
    check(by_name['67（six seven）']['original']['number'] is None, 'Meme name 67 assigned original number')
    check(by_name['气笑了']['original']['number'] == 67, 'Original item 67 confused')
    check(by_name['有种经济上行的美']['original']['number'] is None, 'Unnumbered entry assigned number')
    check(sum(r['origin_type'] == 'original-zip' for r in shared) == 12, 'Original shared vocabulary changed')

    evidence = json.loads((ROOT / 'references/github-evidence.json').read_text(encoding='utf-8'))
    evidence_terms = {e['term']: e['upstream_entry_index'] for e in evidence['selected_terms']}
    check({r['name']: r['upstream_entry_index'] for r in new} == evidence_terms, 'New terms disagree with downloaded-source evidence')
    check(re.fullmatch(r'[a-f0-9]{64}', evidence['data_sha256']) is not None, 'Source snapshot hash absent')
    check(evidence['license'] == 'CC-BY-4.0', 'License provenance lost')
    check((ROOT / 'references/licenses/chinese-meme-dict-CC-BY-4.0.txt').is_file(), 'Attribution/license material absent')

    views = render(catalog)
    for rel, expected in views.items():
        path = ROOT / rel
        check(path.is_file() and path.read_text(encoding='utf-8') == expected, f'Stale generated view: {rel}')

    terms=[r for r in records if r['origin_type']!='editorial-pattern']
    check(len(terms)>=500,'Fewer than 500 actual terms')
    check(len({re.sub(r'[^\w]', '', r['name'].casefold()) for r in terms})>=500,'Fewer than 500 normalized names')
    print('Excluding editorial devices:',len(terms))
    checked_links = 0
    for md in ROOT.rglob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)', md.read_text(encoding='utf-8')):
            if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', target):
                continue
            local, _, anchor = target.partition('#')
            resolved = (md.parent / unquote(local)).resolve() if local else md
            checked_links += 1
            valid = resolved.is_relative_to(ROOT) and resolved.exists()
            check(valid, f'Broken/outside relative link: {md.relative_to(ROOT)} -> {target}')
            if valid and anchor and resolved.suffix == '.md':
                check(unquote(anchor) in anchors(resolved), f'Broken anchor: {md.relative_to(ROOT)} -> {target}')

    counts = Counter(n for r in records for n in r['classified_levels'])
    print(f'Total {len(records)} available, all weight=1; shared netfeel {len(shared)}')
    print(f'Classification membership (overlapping): {dict(sorted(counts.items()))}')
    print(f'Historical hashes {len(manifest["files"])}; generated views {len(views)}; local links/anchors {checked_links}')
    if problems:
        raise SystemExit('\n'.join(problems))
    print('PASS: preservation, availability, equal weights, classifications, source evidence, views and references')


if __name__ == '__main__':
    main()
