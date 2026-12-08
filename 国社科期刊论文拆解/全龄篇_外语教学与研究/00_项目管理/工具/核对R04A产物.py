"""Independent, bounded checks of the audit inventory and selected original cells.
Not a verification of participant truth or a repair of source files.
"""
import csv, hashlib, json, math, re, unicodedata, zipfile
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
import openpyxl

P=Path(__file__).resolve().parents[2]
O=P/'03_数据/R04_样本审计_20261125'
E=P/'02_资料索引/R04_20261125'
S={s['source_id']:s for s in json.loads((P/'02_资料索引/来源清单.json').read_text(encoding='utf-8'))['sources']}
def csvrows(name):
    with (O/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def norm(v):
    t=unicodedata.normalize('NFKC',str(v)).strip().casefold() if v is not None else ''
    return '' if t in ['','0','none','nan'] else t
def cells(sid,sh,rows,ncol):
    w=openpyxl.load_workbook(S[sid]['absolute_path'],read_only=True,data_only=True)
    data=list(w[sh].iter_rows(max_row=max(rows),max_col=ncol,values_only=True));w.close()
    return {i:data[i-1] for i in rows}

master=csvrows('被试主映射_暂定.csv'); summary=csvrows('样本年龄汇总.csv')
assert len(master)==237 and len({r['participant_id'] for r in master})==237
assert all(r['mapping_status']=='provisional_audit_inventory_not_analysis_lock' for r in master)
grouped=defaultdict(list)
for r in master:grouped[r['group_as_recorded']].append(float(r['age_S018_CN']))
for r in summary:
    aa=grouped[r['group']];mean=sum(aa)/len(aa);sd=math.sqrt(sum((a-mean)**2 for a in aa)/(len(aa)-1))
    assert int(r['n'])==len(aa) and abs(float(r['age_mean'])-mean)<1e-10 and abs(float(r['age_sd_sample'])-sd)<1e-10

# Read both complete sheets independently: ID uniqueness, metadata equality, exact duplicates.
w=openpyxl.load_workbook(S['S018']['absolute_path'],read_only=True,data_only=True)
data={l:list(w[sh].iter_rows(min_row=2,max_col=93,values_only=True)) for l,sh in [('CN','汉语'),('EN','英语')]};w.close()
assert {r[0] for r in data['CN']}=={r[0] for r in data['EN']}==set(range(1,238))
cm={r[0]:r for r in data['CN']};em={r[0]:r for r in data['EN']}
assert all([norm(x) for x in cm[i][:3]]==[norm(x) for x in em[i][:3]] for i in cm)
dd=defaultdict(list)
for r in data['EN']:dd[tuple(norm(v) for v in r[3:])].append(r[0])
duplicate_ids=sorted(sorted(v) for v in dd.values() if len(v)>1)
assert duplicate_ids==[[38,59],[132,137]]

# Raw teacher duplicate confirmed literally, without case/punctuation normalization.
raw=cells('S016','30-40',[13,18],99)
assert raw[13][9:99]==raw[18][9:99] and len(raw[13][9:99])==90
high=cells('S017','初二高二英语-88人',[53,74],94)
high_differences=[{'one_based_response_slot_in_source':i+1,'P52':a,'P73':b} for i,(a,b) in enumerate(zip(high[53][4:],high[74][4:])) if a!=b]
assert len(high_differences)==3
expected=cells('S017','初二高二英语-88人',[2,45],94)
ls1=em[1][3:]
ls1_match={str(i):sum(norm(a)==norm(b) and bool(norm(a)) for a,b in zip(ls1,expected[i][4:])) for i in [2,45]}
assert ls1_match=={'2':0,'45':87}

# Recover exact table 4.1 from source DOCX; never choose tables just by first cell.
with zipfile.ZipFile(S['S007']['absolute_path']) as z:
    root=ET.fromstring(z.read('word/document.xml'))
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}; report_table=None
for i,t in enumerate(root.findall('.//w:tbl',ns),1):
    rows=[[''.join(a.text or '' for a in cell.findall('.//w:t',ns)) for cell in r.findall('./w:tc',ns)] for r in t.findall('./w:tr',ns)]
    if rows and rows[0]==['年龄组','被试数量','年龄区间','平均年龄','标准差']:
        assert report_table is None
        report_table={'source_id':'S007','table_label':'4.1','xml_table_index':i,'rows':rows}
assert report_table and len(report_table['rows'])==9
(E/'S007_表4.1.json').write_text(json.dumps(report_table,ensure_ascii=False,indent=2),encoding='utf-8')
comparison=[]
for fresh,old in zip(summary,report_table['rows'][1:]):
    comparison.append({'group':fresh['group'],'n_current':fresh['n'],'n_report':old[1],
                       'mean_current':f"{float(fresh['age_mean']):.2f}",'mean_report':old[3],
                       'sd_current':f"{float(fresh['age_sd_sample']):.2f}",'sd_report':old[4],
                       'meaning':'S018 field recomputation only, not corrected ages'})
with (O/'年龄统计与结项报告对照.csv').open('w',encoding='utf-8-sig',newline='') as f:
    ww=csv.DictWriter(f,fieldnames=list(comparison[0]));ww.writeheader();ww.writerows(comparison)
raw_ages=csvrows('教师原表年龄全量.csv');assert len(raw_ages)==117
outside=[r for r in raw_ages if not int(r['source_group_label'].split('-')[0])<=float(r['age_as_entered'])<=int(r['source_group_label'].split('-')[1])]
assert len(outside)==13
checks={'run_id':'R04A','inventory_rows':237,'inventory_unique_ids':True,'CN_EN_metadata_match':True,
        'all_8_age_summaries_recomputed_with_sum_formula':True,'EN_normalized_duplicate_original_ids':duplicate_ids,
        'S016_youth_ID12_ID17_literal_90_responses_equal':True,
        'S017_high_school_P52_P73_original_3_differences':high_differences,
        'LS0001_EN_matches_against_S017_row2_and_row45':ls1_match,
        'raw_teacher_age_outside_labels_n':len(outside),
        'report_table_correctly_identified_by_entire_header':report_table['xml_table_index'],
        'report_mean_disagreements_at_2dp':sum(r['mean_current']!=r['mean_report'] for r in comparison),
        'validation_result':'audit_inventory_checks_passed; data_lock_not_passed',
        'limitation':'Candidate profile links do not prove identity. R04B must resolve or explicitly bound provenance problems before R04 can complete.'}
(P/'00_项目管理/R04A验收检查.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
files=[p for p in O.iterdir() if p.is_file()]+[p for p in E.iterdir() if p.is_file() and p.name!='R04A_证据文件指纹.json']
files+=[P/'04_分析/config/R04_样本审计.json',P/'04_分析/scripts/R04_样本审计.py',Path(__file__)]
manifest=[{'path':str(p.relative_to(P)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in files]
(E/'R04A_证据文件指纹.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(checks,ensure_ascii=False,indent=2))
