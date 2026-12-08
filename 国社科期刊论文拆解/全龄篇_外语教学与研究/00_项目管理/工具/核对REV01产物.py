import csv,json,re,unicodedata,hashlib,random,math,zipfile
from collections import Counter,defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
import openpyxl
P=Path(__file__).resolve().parents[2];E=P/'02_资料索引/REV01_20261125';O=P/'03_数据/R05A_人工分类包_20261125_v02'
def read(f):
    with f.open(encoding='utf-8-sig',newline='') as h:return list(csv.DictReader(h))
p=json.loads((E/'分类材料内容_v02.json').read_text(encoding='utf-8'));A={r[0]:r for r in p['A_rows']};B={r[0]:r for r in p['B_rows']}
assert len(A)==14152 and len(B)==2830 and set(B)<set(A)
assert all(r==A[k] for k,r in B.items())
assert len({(r[1],r[2],r[4]) for r in A.values()})==len(A)
assert all(not v for rr in [A,B] for r in rr.values() for v in r[6:])
types={r['v02_type_id']:(r['language'],r['pair_id'],r['response_type']) for r in read(E/'token至type及旧版ID映射.csv')}
mapping=read(E/'token至type及旧版ID映射.csv');tokens=[r for r in read(P/'03_数据/R05A_反应版本审计_20261125/配对主样本反应位置.csv') if not r['missing_status']]
assert len(mapping)==len(tokens)==41837 and len({r['token_id'] for r in mapping})==len(tokens)
t={r['token_id']:r for r in tokens}
def normalize(s):
    x=unicodedata.normalize('NFKC',s).strip();x=re.sub(r'\s*\((?:n|v|a|adj|adv)\.?\)?\s*$','',x,flags=re.I)
    x=re.sub(r'\s+',' ',x).rstrip('.,，。;；:：!?！？').strip();return (x or s).casefold()
for m in mapping:
    r=t[m['token_id']];u=A[m['v02_type_id']]
    assert (u[1],u[2],u[4])==(r['language'],r['cue'],normalize(r['response_display']))
    assert m['raw_form']==r['response_display'] and (m['source_id'],m['source_sheet'],m['source_cell'])==(r['source_id'],r['source_sheet'],r['source_cell'])
assert normalize('attempt')!=normalize('attempts') and normalize('attract')!=normalize('attractive')
assert normalize('attention')!=normalize('attetion') and normalize('ice-cream')!=normalize('ice cream')
strata=defaultdict(list)
for uid in A:strata[types[uid][:2]].append(uid)
assert len(strata)==60
target=round(len(A)*0.2);alloc={k:math.floor(len(v)*0.2) for k,v in strata.items()}
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False).encode()).hexdigest()
ranked=sorted(strata,key=lambda k:(-(len(strata[k])*0.2-alloc[k]),digest([20261125,k])))
for k in ranked[:target-sum(alloc.values())]:alloc[k]+=1
selected=set()
for k in sorted(strata):selected.update(random.Random(int(digest([20261125,k]),16)).sample(sorted(strata[k]),alloc[k]))
assert selected==set(B)
ns={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
files=[]
for role,name in [('A','MMAF_A全量type_20261125_v02.xlsx'),('B','MMAF_B随机20%_20261125_v02.xlsx')]:
    f=O/name;w=openpyxl.load_workbook(f,read_only=True,data_only=False)
    assert w.sheetnames==['词对分类','MMAF规则与示例','填写与抽样说明']
    rr=list(w['词对分类'].iter_rows(values_only=True));assert list(rr[0])==p['headers']
    got=[['' if v is None else v for v in r] for r in rr[1:]];assert got==p[role+'_rows']
    rules=[['' if v is None else v for v in r] for r in w['MMAF规则与示例'].iter_rows(values_only=True)]
    assert rules==[p['rules_headers'],*p['rules']]
    assert all(not v for r in got for v in r[6:]);w.close()
    with zipfile.ZipFile(f) as z:
        assert not any('externalLink' in n for n in z.namelist());val=0;fcount=0
        for n in z.namelist():
            if n.startswith('xl/worksheets/sheet') and n.endswith('.xml'):
                x=ET.fromstring(z.read(n));val+=len(x.findall('.//x:dataValidation',ns));fcount+=len(x.findall('.//x:f',ns))
        assert val>=2 and fcount==0
    files.append({'role':role,'file':name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
assert len(p['rules'])==16
assert all(r[5] and r[7] for r in p['rules'])
manifest=json.loads((O/'分类材料版本_v02.json').read_text(encoding='utf-8'));manifest['workbooks']=files;manifest['saved_file_checks_passed']=True
assert hashlib.sha256((O/'MMAF原文_张萍2026.pdf').read_bytes()).hexdigest()==manifest['source_MMAF_sha256']
(O/'分类材料版本_v02.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
checks={'run_id':'REV01','A_unique_type_n':len(A),'B_random_type_n':len(B),'B_true_subset_of_A':True,'all_60_language_cue_strata_present':True,
        'fixed_sample_reproduced':True,'all_41837_occurrences_mapped':True,'inflection_derivation_spelling_and_internal_hyphens_preserved':True,
        'rules_and_examples_16_rows_readback_equal':True,'all_rating_fields_empty':True,'no_token_or_full_context_sheet':True,
        'no_external_links_or_formulas':True,'copied_MMAF_matches_original':True,'independent_human_labels_generated':0}
(P/'00_项目管理/REV01验收检查.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(checks,ensure_ascii=False,indent=2))
