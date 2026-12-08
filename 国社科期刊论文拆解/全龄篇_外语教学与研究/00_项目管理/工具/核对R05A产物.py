"""Read source cells and saved rating files independently of the generation transform."""
import csv,hashlib,json,re,zipfile
from collections import Counter,defaultdict
from pathlib import Path
import openpyxl
P=Path(__file__).resolve().parents[2];D=P/'03_数据/R05A_反应版本审计_20261125';O=P/'03_数据/R05A_人工分类包_20261125';E=P/'02_资料索引/R05A_20261125'
def rows(f):
    with f.open(encoding='utf-8-sig',newline='') as h:return list(csv.DictReader(h))
raw=rows(D/'全部反应位置_原词形.csv');assert len(raw)==42660
S={r['source_id']:r for r in json.loads((P/'02_资料索引/来源清单.json').read_text(encoding='utf-8'))['sources']}
by_source=defaultdict(list)
for r in raw:by_source[r['source_id']].append(r)
checked=0
for sid,rr in by_source.items():
    f=Path(S[sid]['absolute_path']);assert hashlib.sha256(f.read_bytes()).hexdigest()==S[sid]['sha256']
    w=openpyxl.load_workbook(f,read_only=True,data_only=True);by_sheet=defaultdict(list)
    for r in rr:by_sheet[r['source_sheet']].append(r)
    for sh,tt in by_sheet.items():
        targets={r['source_cell']:r for r in tt};assert len(targets)==len(tt)
        found={}
        for row in w[sh].iter_rows(max_col=145):
            for c in row:
                if getattr(c,'coordinate',None) in targets:found[c.coordinate]=c.value
        assert set(found)==set(targets)
        for cell,r in targets.items():
            assert found[cell]==json.loads(r['response_raw_json']),(sid,sh,cell)
            assert ('' if found[cell] is None else str(found[cell]).strip())==r['response_display']
            checked+=1
    w.close()
primary=[r for r in raw if r['scope']=='paired_primary'];assert len(primary)==41940
candidate=[r for r in primary if not r['missing_status']];assert len(candidate)==41837
mapping=rows(D/'反应出现至词对及上下文映射.csv');assert len(mapping)==len(candidate)
assert {r['token_id'] for r in mapping}=={r['token_id'] for r in candidate}
payload=json.loads((E/'分类材料内容.json').read_text(encoding='utf-8'))
units={r[0]:r for r in payload['unit_rows']};contexts={r[1]:r for r in payload['context_rows']}
original={r['token_id']:r for r in candidate}
for m in mapping:
    t=original[m['token_id']];u=units[m['unit_id']];c=contexts[m['context_id']]
    assert u[1:5]==[t['language'],t['cue'],t['cue_POS'],t['response_display']]
    assert c[:1]==[m['unit_id']] and c[2:6]==[int(t['position']),t['trial_R1_raw'],t['trial_R2_raw'],t['trial_R3_raw']]
assert sum(bool(r['missing_status']) for r in primary)==103
for pid in ['LS0038','LS0059','LS0132','LS0137']:assert not any(t['participant_id']==pid for t in primary)
restore=[r for r in primary if r['participant_id']=='LS0001' and r['language']=='EN'];assert len(restore)==90 and sum(bool(r['missing_status']) for r in restore)==29
ns={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
from xml.etree import ElementTree as ET
files=[O/f'MMAF独立分类_{r}_20261125.xlsx' for r in ['A','B']]
assert hashlib.sha256(files[0].read_bytes()).hexdigest()==hashlib.sha256(files[1].read_bytes()).hexdigest()
for f in files:
    w=openpyxl.load_workbook(f,read_only=True,data_only=False)
    assert w.sheetnames==['词对分类','上下文','填写说明','类别字典']
    for sh,header,expected in [('词对分类',payload['unit_headers'],payload['unit_rows']),('上下文',payload['context_headers'],payload['context_rows'])]:
        r=list(w[sh].iter_rows(values_only=True));assert list(r[0])==header and len(r)-1==len(expected)
        for got,want in zip(r[1:],expected):assert ['' if v is None else v for v in got]==want,(f.name,sh)
    assert all(not x for r in w['词对分类'].iter_rows(min_row=2,min_col=6,max_col=8,values_only=True) for x in r)
    assert all(not x for r in w['上下文'].iter_rows(min_row=2,min_col=7,max_col=9,values_only=True) for x in r)
    w.close()
    with zipfile.ZipFile(f) as z:
        assert not any('externalLink' in x for x in z.namelist())
        formula_count=0;validation_count=0
        for part in [x for x in z.namelist() if x.startswith('xl/worksheets/sheet') and x.endswith('.xml')]:
            t=ET.fromstring(z.read(part));formula_count+=len(t.findall('.//x:f',ns));validation_count+=len(t.findall('.//x:dataValidation',ns))
        assert formula_count==0 and validation_count>=4
check={'run_id':'R05A','all_original_cells_rechecked':checked,'source_values_and_display_equal':True,
       'primary_slots':41940,'source_missing_markers':103,'candidate_occurrences':41837,'coding_units':len(units),'contexts':len(contexts),
       'all_token_to_unit_context_links_checked':True,'approved_restoration_and_quarantine_preserved':True,
       'two_files_identical_before_rating':True,'all_rating_cells_empty':True,'no_external_links_or_formulas_in_rating_files':True,
       'native_validation_rules_exported':True,'semantic_classifications_created':0,
       'verification_limit':'Structural and source checks plus rendering; no claim that semantic coding is correct or that Excel UI has been manually exercised.'}
(P/'00_项目管理/R05A验收检查.json').write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf-8')
manifest=json.loads((O/'分类材料版本.json').read_text(encoding='utf-8'));manifest['workbooks']=[{'file':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in files];manifest['structural_and_source_checks_passed']=True
(O/'分类材料版本.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(check,ensure_ascii=False,indent=2))
