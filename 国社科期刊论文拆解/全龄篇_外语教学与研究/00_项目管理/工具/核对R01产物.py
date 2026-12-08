"""Check saved R01 artifacts against the retrieved publisher data and files."""
from pathlib import Path
import csv
import hashlib
import json
import re

P=Path(__file__).resolve().parents[2]
B=P/'02_资料索引/R01_20261124'
def read_table(name):
    with (B/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
papers=read_table('代表论文核对.csv')
overlap=read_table('既有发表重叠对照.csv')
sources=read_table('来源与阅读记录.csv')
assert len(papers)==5 and len(overlap)==6
assert len({r['id'] for r in papers})==5
keys=['network_2024','cognitive_2025','emotion_2025','dynamic_2025','construction_2026']
metadata=[]
for paper,key in zip(papers,keys):
    records=json.loads((B/f'原始网页/{key}_records.json').read_text(encoding='utf-8'))
    found=[r for r in records if r.get('summary') and r.get('resName')==paper['title']]
    assert len(found)==1,(key,'missing unique original abstract')
    r=found[0]
    assert str(r['year']) in paper['citation']
    if paper['doi']:assert paper['doi']==r['doi']
    a,z=re.search(r':(\d+)–(\d+)',paper['issue']).groups()
    assert a==str(r['firstPageNum']) and z==str(r['lastPageNum'])
    metadata.append(dict(id=paper['id'],title_year_pages_match=True,doi_status='verified_match' if paper['doi'] else 'unverified_not_supplied',reading_level=paper['level']))
assert sum(r['level']=='官方原始摘要' for r in papers)==4
assert all(r['accessed']=='2026-11-24' for r in sources)
assert all(r['locator'] and r['limit'] and r['url'].startswith('https://') for r in papers)
assert all(r['evidence'] and r['required'] and r['cannot_claim'] for r in overlap)

manifest=json.loads((B/'证据文件指纹.json').read_text(encoding='utf-8'))
for row in manifest['files']:
    f=B/row['path'];assert f.is_file()
    assert hashlib.sha256(f.read_bytes()).hexdigest()==row['sha256'],row['path']
local_links=0;broken=[]
for f in P.rglob('*.md'):
    for target in re.findall(r'\]\(([^)]+)\)',f.read_text(encoding='utf-8')):
        if re.match(r'^[a-zA-Z]+://',target) or target.startswith('#'):continue
        local_links+=1
        if not (f.parent/target.split('#')[0]).is_file():broken.append([str(f.relative_to(P)),target])
assert not broken,broken
state=json.loads((P/'00_项目管理/run_state.json').read_text(encoding='utf-8'))
assert state['next_run']=='R02' and state['completed_runs']==['R01']
memo=(P/'01_研究设计/R01_期刊定位与创新边界_20261124.md').read_text(encoding='utf-8')
assert all(t in memo for t in ['不是已经获得的实证发现','不能转用为本篇237人编码信度','不能只因一项显著','未取得可核验的正文'])
report=dict(checked_on='2026-11-24',passed=True,representative_papers=5,fulltext_key_sections=1,official_abstract_only=4,overlap_rows=6,publisher_metadata_checks=metadata,evidence_fingerprints_checked=len(manifest['files']),local_links_checked=local_links,broken_links=broken,state_consistent=True,original_data_analysis_performed=False,limitations=['Not a fulltext review of all five papers','Not a comprehensive survey of the journal or global novelty','Full submission-guide text unavailable; detailed format rules not verified','Exact participant overlap and coding reliability deferred to data audit'])
(P/'00_项目管理/R01验收检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=True,indent=2))
