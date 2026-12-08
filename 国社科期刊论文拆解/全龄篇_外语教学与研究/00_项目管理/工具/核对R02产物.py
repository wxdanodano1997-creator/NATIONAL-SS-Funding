"""Validate R02 provenance, reference links and saved handoff, not scientific truth."""
from pathlib import Path
import csv
import hashlib
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
import pypdfium2 as pdf

P=Path(__file__).resolve().parents[2]
B=P/'02_资料索引/R02_20261124'
def rows(name):
    with (B/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
refs=rows('文献登记.csv');claims=rows('论断证据表.csv');recent=rows('近期文献与边界更新.csv')
ids={r['ref_id'] for r in refs}
assert len(refs)==len(ids)==11
assert sum(r['role']=='核心精读' for r in refs)==4
assert len(claims)==len({c['claim_id'] for c in claims})==18
assert len(recent)==4
assert all(r['read_scope'] and r['limit'] and r['decision'] and r['primary_url'].startswith('https://') for r in refs)
for c in claims:
    assert c['locator'] and c['support'] and c['limit'] and c['status']
    linked=set(c['ref_ids'].split(';'))-{''}
    assert linked<=ids,(c['claim_id'],linked-ids)
    assert linked or c['claim_id']=='C14' # Explicitly recorded inference constraint, not a literature finding.
assert all(r['ref_id'] in ids for r in recent)

def norm(s):return re.sub(r'\s+','',unicodedata.normalize('NFKC',s)).lower()
core_text={k:(B/(k+'_全文提取.txt')).read_text(encoding='utf-8') for k in ['L01','L02','L03','L04']}
core_text['B01']=(B/'B01_相关页提取.txt').read_text(encoding='utf-8')
manifest=json.loads((B/'本地来源指纹.json').read_text(encoding='utf-8'))
for r in manifest:
    f=P.parent/r['path'];assert f.is_file(),r['path']
    assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256'],r['ref_id']
evidence=json.loads((B/'证据文件指纹.json').read_text(encoding='utf-8'))
for r in evidence['files']:
    f=B/r['path'];assert f.is_file()
    assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256'],r['path']

source_index=json.loads((P/'02_资料索引/来源清单.json').read_text(encoding='utf-8'))
mmaf=next(s for s in source_index['sources'] if s['source_id']=='S039')
d=pdf.PdfDocument(str(P.parent/mmaf['relative_to_materials_root']))
core_text['B03']=''.join(d[i].get_textpage().get_text_range() for i in range(len(d)))
for key,file in [('B04','B04_PLOS.xml'),('B05','B05_Hayes.html'),('B07','B07_preprint.html')]:
    core_text[key]=(B/'公开网页'/file).read_text(encoding='utf-8')
doi_checks=[]
for r in refs:
    key=r['ref_id']
    if r['doi'] and key in core_text:
        assert norm(r['doi']) in norm(core_text[key]),(key,r['doi'])
        doi_checks.append(key)
assert len(doi_checks)==9
plos=ET.parse(B/'公开网页/B04_PLOS.xml')
title=plos.find('.//article-meta/title-group/article-title')
assert title is not None
assert ' '.join(title.itertext()).strip()==next(r['title'] for r in refs if r['ref_id']=='B04')
assert '19 blanks' in ' '.join(plos.getroot().itertext())

memo=(P/'01_研究设计/R02_理论论证与中心问题_20261124.md').read_text(encoding='utf-8')
assert all(s in memo for s in ['不是已经证明的统计独立','不能宣传为未接触结果的预注册','不能以两次语言内检验显著性不同冒充交互','不是全球首例声明','各语言共同参照网络'])
assert memo.count('**RQ1：')==memo.count('**RQ2：')==1
assert '**RQ3' not in memo
broken=[];links=0
for f in P.rglob('*.md'):
    for target in re.findall(r'\]\(([^)]+)\)',f.read_text(encoding='utf-8')):
        if re.match(r'^[a-zA-Z]+://',target) or target.startswith('#'):continue
        links+=1
        if not (f.parent/target.split('#')[0]).is_file():broken.append([str(f.relative_to(P)),target])
assert not broken,broken
state=json.loads((P/'00_项目管理/run_state.json').read_text(encoding='utf-8'))
assert state['next_run']=='R03' and state['completed_runs']==['R01','R02']
report=dict(checked_on='2026-11-24',passed=True,reference_records=11,core_related_section_reads=4,background_carried_or_screened=7,claim_records=18,recent_updates=4,all_claim_reference_ids_resolve=True,doi_matches_to_local_originals=doi_checks,local_source_hashes_checked=len(manifest),saved_evidence_hashes_checked=len(evidence['files']),key_pdf_pages_visually_reviewed=['L01 p19','L02 p6','L03 p20','L04 p12','B02 p3'],local_links_checked=links,broken_links=broken,next_run='R03',limitations=['Checks verify provenance and record consistency, not scientific truth','Related-section close reading is not page-by-page review of all four full papers','B06 DOI and sample verified only through original publisher search-index abstract; no full text','Exact sample overlap, network construction and inference remain unaudited','No study-data cleaning or statistical analysis performed'])
(P/'00_项目管理/R02验收检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=True,indent=2))
