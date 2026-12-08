"""Independent checks: approved restoration, eligibility, raw ages and lineage uniqueness."""
import csv,hashlib,json,math
from collections import Counter
from pathlib import Path
import openpyxl
P=Path(__file__).resolve().parents[2];O=P/'03_数据/R04B_来源核定_20261125';E=P/'02_资料索引/R04B_20261125'
S={r['source_id']:r for r in json.loads((P/'02_资料索引/来源清单.json').read_text(encoding='utf-8'))['sources']}
def read(name):
    with (O/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(name,rows):
    with (O/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
restored=read('LS0001_英语原记录恢复_已授权.csv');assert len(restored)==90
w=openpyxl.load_workbook(S['S012']['absolute_path'],read_only=True,data_only=True)
rr=list(w['初二英语'].iter_rows(max_col=5,values_only=True));w.close()
actual={(str(r[1]).strip(),j):r[j+1] for r in rr[1:] if r[0]=='陈晨' for j in [1,2,3]}
assert len(actual)==90
for r in restored:
    raw=actual[(r['cue'],int(r['position']))]
    assert str(raw)==r['restored_raw_value']
assert sum(r['missing_as_source_placeholder']=='True' for r in restored)==29

elig=read('记录纳入与隔离状态_已授权.csv');assert len(elig)==474
assert len({(r['participant_id'],r['language']) for r in elig})==474
bad=[r for r in elig if r['single_language_record_eligible']=='False']
assert {(r['participant_id'],r['language']) for r in bad}=={(p,'EN') for p in ['LS0038','LS0059','LS0132','LS0137']}
assert sum(r['language']=='CN' and r['single_language_record_eligible']=='True' for r in elig)==237
assert sum(r['language']=='EN' and r['single_language_record_eligible']=='True' for r in elig)==233
paired={r['participant_id'] for r in elig if r['complete_paired_primary_eligible']=='True'};assert len(paired)==233
assert all(sum(r['participant_id']==p and r['complete_paired_primary_eligible']=='True' for r in elig)==2 for p in paired)
master=read('来源核定映射_待异常处置.csv');assert len(master)==237
teacher=[r for r in master if r['batch']=='teacher'];assert len(teacher)==117
assert len({r['EN_raw_source'] for r in teacher})==117 and len({r['CN_raw_source'] for r in teacher})==117
w=openpyxl.load_workbook(S['S016']['absolute_path'],read_only=True,data_only=True)
age_cells={sh:list(w[sh].iter_rows(max_col=6,values_only=True)) for sh in w.sheetnames};w.close()
for r in teacher:
    sid,sh,rn=r['EN_raw_source'].split('|');assert sid=='S016'
    age=age_cells[sh][int(rn.split('=')[1])-1][5]
    assert float(age)==float(r['age_S018'])==float(r['age_teacher_raw'])
    # Chinese and English point to the same source-group local-ID record.
    assert r['CN_raw_source'].split('|')[1:]==r['EN_raw_source'].split('|')[1:]

flow=read('初高中88至60纳入名单.csv')
for l in ['CN','EN']:
    q=[r for r in flow if r['language']==l];assert len(q)==88 and sum(r['retained_name']=='True' for r in q)==60
    assert all(r['retained_name']=='False' for r in q if r['name'] in ['王子睿','杨叶凡'])
count=Counter((r['language'],r['group']) for r in elig if r['complete_paired_primary_eligible']=='True')
assert set(count.values())=={27,28,30}
age_summary=[]
for g in dict.fromkeys(r['group_as_recorded'] for r in master):
    ages=[float(r['age_S018']) for r in master if r['group_as_recorded']==g and r['participant_id'] in paired]
    m=sum(ages)/len(ages);sd=math.sqrt(sum((a-m)**2 for a in ages)/(len(ages)-1))
    age_summary.append({'group':g,'paired_n':len(ages),'age_min':min(ages),'age_max':max(ages),'age_mean':m,'age_sd_sample':sd,'age_basis':'historical_source_fields; not recalculated from current year'})
write('233人配对样本年龄汇总.csv',age_summary)
manifest={'version':'sample-provenance-v1-20261125','status':'sample_provenance_and_dispositions_ready_for_R05A; response_surfaces_not_locked',
          'source_registry':'02_资料索引/来源清单.json','supplement_registry':'02_资料索引/R04B_20261125/补充来源登记.json',
          'mapping':'03_数据/R04B_来源核定_20261125/来源核定映射_待异常处置.csv',
          'eligibility':'03_数据/R04B_来源核定_20261125/记录纳入与隔离状态_已授权.csv',
          'approved_restoration':'03_数据/R04B_来源核定_20261125/LS0001_英语原记录恢复_已授权.csv',
          'complete_paired_people':233,'paired_slots':233*180,'CN_single_language_records':237,'EN_single_language_records':233,
          'paired_CN_and_EN_each_slots':233*90,'quarantined_EN_records':sorted(r['participant_id'] for r in bad),
          'group_counts':dict(Counter(r['group_as_recorded'] for r in master if r['participant_id'] in paired)),
          'constraints':['do not use S018 normalized words as automatic MMAF source','R05A must audit raw surfaces/phrases and preserve context','extra CN records not automatically included in shared reference graph; R07 locks graph membership','collection year not requested or required per user instruction','no claim of independent replication for related publications without source identity evidence']}
manifest['citation_policy']={'user_correction':'Do not infer same teacher dataset or versions from similar counts; user denied that characterization',
                             'exclude_from_manuscript':['S042 Huang & Zhang','B07 Huang & Wu'],
                             'S040_Cognitive_Science':'research_background_only'}
(O/'样本来源与纳入清单_v1.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
checks={'run_id':'R04B','restored_90_values_equal_raw_S012':True,'restored_missing29':True,'CN237_EN233_complete_pairs233':True,
        'quarantine_only_four_approved_EN_records':True,'teacher_all_117_source_rows_unique_and_paired':True,
        'teacher_all_117_ages_equal_original':True,'initial_duplicate_CN_pair_outside_selected60':True,
        'paired_slots':233*180,'actual_stage_boundary':'R04 sample audit; no MMAF classifications or formal statistical models run'}
(P/'00_项目管理/R04B验收检查.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
fingerprints=[{'path':str(f.relative_to(P)),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in O.iterdir() if f.is_file()]
fingerprints += [{'path':str(f.relative_to(P)),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in E.iterdir() if f.is_file() and f.name!='证据文件指纹.json']
(E/'证据文件指纹.json').write_text(json.dumps(fingerprints,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(checks,ensure_ascii=False,indent=2))
