"""Read-only participant/provenance audit. No models, response recoding or age repairs.
Run with bundled Python; --config is resolved relative to project root.
Approximate profile links are evidence grades, not independent verification of identity.
"""
import argparse, csv, hashlib, json, re, statistics, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path
import openpyxl
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser()
ap.add_argument('--config', default='04_分析/config/R04_样本审计.json')
args = ap.parse_args()
cfg = json.loads((ROOT / args.config).read_text(encoding='utf-8'))
OUT = ROOT / cfg['output_dir']; OUT.mkdir(parents=True, exist_ok=True)
EVID = ROOT / cfg['evidence_dir']; EVID.mkdir(parents=True, exist_ok=True)
sources = {s['source_id']: s for s in json.loads((ROOT/cfg['sources']).read_text(encoding='utf-8'))['sources']}

@lru_cache(maxsize=200000)
def norm(v):
    s = unicodedata.normalize('NFKC', str(v)).strip().casefold() if v is not None else ''
    return '' if s in cfg['missing_identity_values'] else s

def cue_norm(v):
    s = unicodedata.normalize('NFKC', str(v)).strip().casefold()
    s = s.replace('\\xa0', '')
    s = re.sub(r'\([^)]*\)', '', s)
    s = re.sub(r'\s+(?:adj|n|v)\.\s*$', '', s)
    return re.sub(r'\s+', '', s)

def header_keys(headers):
    keys = {}; previous = None
    for i, h in enumerate(headers):
        if h is None: continue
        t = unicodedata.normalize('NFKC', str(h)).strip()
        m = re.match(r'^(.*?)(?:_联想|[-—–－])\s*([123])\s*$', t, re.S)
        if m:
            previous = cue_norm(m[1]); keys[i] = (previous, int(m[2]))
        elif t in ['2','3'] and previous:
            keys[i] = (previous, int(t))
    return keys

cache = {}
def read(sid, sheet=None):
    key=(sid,sheet)
    if key in cache: return cache[key]
    w=openpyxl.load_workbook(sources[sid]['absolute_path'],read_only=True,data_only=True)
    sh=w[sheet] if isinstance(sheet,str) else w.worksheets[sheet or 0]
    rows=list(sh.iter_rows(max_col=min(sh.max_column,cfg['max_read_columns']),values_only=True))
    hs=rows[0]; hk=header_keys(hs); result=[]
    for rn,r in enumerate(rows[1:],2):
        if all(v is None for v in r): continue
        result.append({'sid':sid,'sheet':sh.title,'row':rn,'values':r,'headers':hs,
                       'profile':{k:r[i] for i,k in hk.items()}})
    w.close(); cache[key]=result
    return result

def loc(r):return f"{r['sid']}|{r['sheet']}|row={r['row']}"
def val(r, name):
    return r['values'][r['headers'].index(name)] if name in r['headers'] else None
def pid(r):return f"LS{int(r['values'][0]):04d}"
def profile_hash(r, keys):
    return hashlib.sha256(json.dumps([norm(r['profile'].get(k)) for k in keys],ensure_ascii=False).encode()).hexdigest()
def write_csv(name, rows, fields=None):
    rows=list(rows)
    if fields is None:fields=list(dict.fromkeys(k for r in rows for k in r))
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

# Canonical participant inventory is explicitly keyed by original S018 ID, not rows.
cn=read('S018','汉语'); en=read('S018','英语')
canonical={'CN':{pid(r):r for r in cn},'EN':{pid(r):r for r in en}}
keys={l:sorted(next(iter(rs.values()))['profile']) for l,rs in canonical.items()}
assert all(len(k)==90 for k in keys.values())
checks={'version':cfg['version'],'python':sys.version,'openpyxl':openpyxl.__version__,
        'canonical_counts':{l:len(rs) for l,rs in canonical.items()},'source_sha256':{},'failures':[]}
for sid,s in sources.items():
    actual=hashlib.sha256(Path(s['absolute_path']).read_bytes()).hexdigest()
    checks['source_sha256'][sid]={'matches_registered':actual==s['sha256'],'actual':actual}
    if actual!=s['sha256']:checks['failures'].append(f'{sid} source changed')
assert not checks['failures'], checks['failures']
checks['pair_id_sets_equal']=set(canonical['CN'])==set(canonical['EN'])
checks['metadata_mismatches']=[]
people=[]
for p,r in canonical['CN'].items():
    e=canonical['EN'][p]
    if norm(r['values'][1])!=norm(e['values'][1]) or r['values'][2]!=e['values'][2]:
        checks['metadata_mismatches'].append(p)
    people.append({'participant_id':p,'original_S018_id':r['values'][0],
                   'group_as_recorded':r['values'][2],'age_S018_CN':r['values'][1],
                   'age_S018_EN':e['values'][1],'CN_source':loc(r),'EN_source':loc(e),
                   'CN_profile_sha256':profile_hash(r,keys['CN']),
                   'EN_profile_sha256':profile_hash(e,keys['EN'])})
checks['duplicate_profiles']={}
for l,rs in canonical.items():
    d=defaultdict(list)
    for p,r in rs.items():d[profile_hash(r,keys[l])].append(p)
    checks['duplicate_profiles'][l]=[v for v in d.values() if len(v)>1]

# Content match uses 90 keyed cue/position slots. Missing=missing never contributes.
links=[]; diffs=[]
def rank_link(label, lang, target, candidates, target_id='', restrict=None):
    kk=keys[lang]
    ranked=[]
    for r in candidates:
        if restrict and not restrict(r):continue
        overlap=sum(norm(target['profile'].get(k))==norm(r['profile'].get(k)) and bool(norm(target['profile'].get(k))) for k in kk)
        equal=sum(norm(target['profile'].get(k))==norm(r['profile'].get(k)) for k in kk)
        ranked.append((overlap,equal,loc(r),r))
    ranked.sort(key=lambda x:(-x[0],-x[1],x[2]))
    assert ranked, (label,loc(target))
    b=ranked[0]; second=ranked[1][0] if len(ranked)>1 else 0
    complete_keys=set(kk).issubset(target['profile']) and set(kk).issubset(b[3]['profile'])
    exact=complete_keys and b[1]==90
    qualified=complete_keys and b[0]>=cfg['minimum_profile_matches'] and b[0]-second>=cfg['minimum_runner_up_gap']
    tied=[a[2] for a in ranked if a[:2]==b[:2]]
    status=('ambiguous_identical_profile' if len(tied)>1 else 'exact_normalized_profile') if exact else ('unique_high_agreement_profile_not_independent_identity' if qualified else 'unresolved')
    link={'comparison':label,'language':lang,'participant_id':target_id,'target':loc(target),
          'best_source':b[2],'nonmissing_slot_matches':b[0],'equal_including_missing':b[1],
          'runner_up_nonmissing_matches':second,'match_gap':b[0]-second,
          'target_key_count':len(target['profile']),'source_key_count':len(b[3]['profile']),
          'status':status}
    link['top_tied_sources']=';'.join(tied) if len(tied)>1 else ''
    links.append(link)
    for k in kk:
        a=target['profile'].get(k); c=b[3]['profile'].get(k)
        if norm(a)!=norm(c):
            diffs.append({'comparison':label,'language':lang,'participant_id':target_id,
                          'target':loc(target),'best_source':b[2],'cue':k[0],'position':k[1],
                          'target_value':a,'source_value':c,'link_status':status})
    return b[3],link

# S019/20 have discarded IDs: validate by keyed contents, not apparent row alignment.
for l,sid in [('CN','S019'),('EN','S020')]:
    for target in read(sid):
        r,link=rank_link('final_to_S018',l,target,list(canonical[l].values()),restrict=lambda r:r['values'][2]==target['values'][0])
        link['participant_id']=pid(r) if link['status']!='ambiguous_identical_profile' else ''

# S017 is the older 244-person merge; scoped P IDs are never treated globally unique.
old={l:[] for l in ['CN','EN']}; old_by_loc={}
for l in old:
    for cohort,sh in [('adolescent',f'初二高二{"汉语" if l=="CN" else "英语"}-88人'),
                      ('college',f'大一大三{"汉语" if l=="CN" else "英语"}-39人'),
                      ('teacher',f'中老年{"汉语" if l=="CN" else "英语"}-117人')]:
        for r in read('S017',sh):
            r['cohort']=cohort;r['scoped_source_id']=f"S017:{cohort}:{r['values'][0]}"
            old[l].append(r);old_by_loc[loc(r)]=r
wuxi={l:read('S010',f'{"汉语" if l=="CN" else "英语"}转置') for l in ['CN','EN']}
source_matches={}
for l,rs in canonical.items():
    for p,r in rs.items():
        g=r['values'][2];cohort='adolescent' if g in ['初二','高二'] else ('college' if g in ['大一','大三'] else 'teacher')
        candidates=[a for a in old[l] if a['cohort']==cohort]+(wuxi[l] if cohort=='college' else [])
        matched,link=rank_link('S018_to_prior_merge_or_Wuxi',l,r,candidates,p)
        source_matches[(l,p)]=(matched,link)
        link['scoped_source_id']=matched.get('scoped_source_id','S010:Wuxi:'+str(matched['values'][0]))

# Raw parents: same raw source ID + source worksheet metadata is retained for audit.
rawlinks={}
for l in ['CN','EN']:
    lang='汉语' if l=='CN' else '英语'
    adolescent=read('S012','初二'+lang)+read('S012','高二'+lang)
    # Long-form records grouped by explicit name; no three-response rows are participants.
    by_name=defaultdict(list)
    for a in adolescent:
        name=a['values'][0]
        if name is not None: current=(a['sheet'],norm(name))
        by_name[current].append(a)
    long_people=[]
    for (sheet,name),rr in by_name.items():
        prof={}
        for a in rr:
            for pos in [1,2,3]:prof[(cue_norm(a['values'][1]),pos)]=a['values'][pos+1]
        long_people.append({'sid':'S012','sheet':sheet,'row':rr[0]['row'],'values':(rr[0]['values'][0],),
                            'headers':('姓名',),'profile':prof,'source_rows':len(rr)})
    for r in [a for a in old[l] if a['cohort']=='adolescent']:
        same_name=[a for a in long_people if norm(a['values'][0])==norm(r['values'][1]) and a['sheet'].startswith(r['values'][2])]
        m,link=rank_link('S017_adolescent_to_raw',l,r,same_name or long_people,r['scoped_source_id'])
        link['name_equal']=norm(r['values'][1])==norm(m['values'][0]);rawlinks[(l,loc(r))]=(m,link)
    college=[]
    for sh in (['0719-第一次汉语测试','0802-第二次汉语测试'] if l=='CN' else ['0712-第一次英语测试','0726-第二次英语测试']):
        college+=read('S014',sh)
    for r in [a for a in old[l] if a['cohort']=='college']:
        same_name=[a for a in college if norm(a['values'][0])==norm(r['values'][1])]
        m,link=rank_link('S017_college_to_raw_wave',l,r,same_name or college,r['scoped_source_id'])
        link['name_equal']=norm(r['values'][1])==norm(m['values'][0]);rawlinks[(l,loc(r))]=(m,link)
    teachers=[]
    for sh in ['30-40','41-50','51-60','61-70']:teachers+=read('S015' if l=='CN' else 'S016',sh)
    for r in [a for a in old[l] if a['cohort']=='teacher']:
        m,link=rank_link('S017_teacher_to_raw',l,r,teachers,r['scoped_source_id'])
        rawlinks[(l,loc(r))]=(m,link)

# Per-person raw provenance, age discrepancies and two-language original metadata checks.
anomalies=[]; raw_people={}; sample_counts=Counter()
for row in people:
    p=row['participant_id']; matched_pair={}
    for l in ['CN','EN']:
        m,link=source_matches[(l,p)]
        if m['sid']=='S017': raw,rl=rawlinks[(l,loc(m))]
        else: raw=m;rl=None
        matched_pair[l]=raw;raw_people[(l,p)]=raw
        row[l+'_prior_source']=loc(m);row[l+'_raw_source']=loc(raw)
        row[l+'_source_match_status']=link['status'];row[l+'_raw_match_status']=rl['status'] if rl else 'direct_Wuxi_transposed_source'
        row[l+'_raw_name_or_id']=raw['values'][0]
    a,b=matched_pair['CN'],matched_pair['EN']
    if a['sid']=='S015':
        row['collection_batch']='teacher'; row['raw_group_label']=b['sheet']
        # Do not calculate age discrepancies from an unresolved or cross-person link.
        raw_age=val(b,'年龄');birth=val(b,'出生年份')
        row['age_raw_S016']=raw_age;row['birth_year_raw_S016']=birth
        row['raw_pair_check']='same_sheet_and_local_ID' if (a['sheet'],a['values'][0])==(b['sheet'],b['values'][0]) else 'MISMATCH'
        link_chain_ok = all(source_matches[(l,p)][1]['status'] in ['exact_normalized_profile','unique_high_agreement_profile_not_independent_identity'] and rawlinks[(l,loc(source_matches[(l,p)][0]))][1]['status'] in ['exact_normalized_profile','unique_high_agreement_profile_not_independent_identity'] for l in ['CN','EN'])
        if not link_chain_ok or row['raw_pair_check']=='MISMATCH':
            row['age_link_status']='candidate_only_not_used_for_age_discrepancy'
            continue
        row['age_link_status']='profile_supported_same_local_ID_still_not_external_identity_proof'
        age=float(row['age_S018_EN']); row['age_diff_S018_minus_raw']=age-float(raw_age)
        if age!=float(raw_age):
            anomalies.append({'participant_id':p,'kind':'age_changed_between_raw_and_merge','raw':raw_age,'merged':age,'source':loc(b),'note':'preserved; no repair'})
        lo,hi=map(int,b['sheet'].split('-'))
        if not lo<=float(raw_age)<=hi:
            anomalies.append({'participant_id':p,'kind':'raw_age_outside_raw_sheet_label','raw':raw_age,'merged':age,'source':loc(b),'note':b['sheet']})
        if not lo<=age<=hi:
            anomalies.append({'participant_id':p,'kind':'merged_age_outside_raw_sheet_label','raw':raw_age,'merged':age,'source':loc(b),'note':b['sheet']})
        try:row['birth_plus_raw_age_not_collection_year']=int(float(birth))+float(raw_age)
        except (ValueError,TypeError):row['birth_plus_raw_age_not_collection_year']=''
    else:
        row['collection_batch']='Wuxi_2025_reported' if a['sid']=='S010' else ('Hunan_repeated_test' if a['sid']=='S014' else 'adolescent')
        row['raw_pair_check']='same_name' if norm(a['values'][0])==norm(b['values'][0]) else 'MISMATCH'
    sample_counts[(row['group_as_recorded'],row['collection_batch'])]+=1
    row['participant_link_limit']='source identity not independently externally verified; profile evidence and paired original metadata retained'

# Sample batch counts use the CN profile-supported origin only; EN unresolved links remain separate.
sample_counts=Counter((r['group_as_recorded'],r['collection_batch']) for r in people)

# Independent raw-age inventory does not depend on tentative S018-to-raw mapping.
raw_age_rows=[]
for sh in ['30-40','41-50','51-60','61-70']:
    for r in read('S016',sh):
        a=val(r,'年龄');b=val(r,'出生年份');lo,hi=map(int,sh.split('-'))
        raw_age_rows.append({'source':loc(r),'source_group_label':sh,'within_group_id':r['values'][0],
                             'age_as_entered':a,'birth_year_as_entered':b,
                             'age_outside_sheet_label':not lo<=float(a)<=hi,
                             'birth_plus_age_not_a_verified_collection_year':float(a)+float(b)})

# Explicit paired-source comparison: use CN provenance to nominate the same scoped ID/name in EN.
# This is a diagnostic, never silently substitutes responses or resolves a mismatched pair.
pair_diagnostics=[]
for row in people:
    p=row['participant_id'];m,ml=source_matches[('CN',p)]
    if ml['status'] not in ['exact_normalized_profile','unique_high_agreement_profile_not_independent_identity']:continue
    if m['sid']=='S017':expected=[a for a in old['EN'] if a['scoped_source_id']==m['scoped_source_id']]
    else:expected=[a for a in wuxi['EN'] if norm(a['values'][0])==norm(m['values'][0])]
    if len(expected)!=1:continue
    e=expected[0];t=canonical['EN'][p];best,bl=source_matches[('EN',p)]
    equal=sum(norm(t['profile'].get(k))==norm(e['profile'].get(k)) for k in keys['EN'])
    pair_diagnostics.append({'participant_id':p,'CN_nominated_expected_EN_source':loc(e),
                             'expected_EN_nonmissing_slot_matches':sum(norm(t['profile'].get(k))==norm(e['profile'].get(k)) and bool(norm(t['profile'].get(k))) for k in keys['EN']),
                             'expected_EN_equal_including_missing':equal,'profile_best_EN_source':loc(best),
                             'profile_best_EN_nonmissing_matches':bl['nonmissing_slot_matches'],
                             'best_is_expected':loc(best)==loc(e),'best_status':bl['status'],
                             'note':'diagnostic only; parent CN provenance is also graded evidence'})

# College S013 is EN only: report overlap evidence, never attach its VLT by position.
suda=read('S013')
suda_links=[]
for p,r in canonical['EN'].items():
    if r['values'][2] not in ['大一','大三']:continue
    # Low matches deliberately retained as non-match evidence only.
    m,link=rank_link('college_to_S013_screen', 'EN',r,suda,p)
    suda_links.append(link)

summary=[]
for g in dict.fromkeys(r['group_as_recorded'] for r in people):
    rr=[r for r in people if r['group_as_recorded']==g];ages=[float(r['age_S018_EN']) for r in rr]
    summary.append({'group':g,'n':len(rr),'age_min':min(ages),'age_max':max(ages),'age_mean':statistics.mean(ages),'age_sd_sample':statistics.stdev(ages)})

# Slot differences from unrelated S013 candidate matches are intentionally not a cleaning map.
# Do not expose provisional best matches as if they were verified source identities.
for row in people:
    for l in ['CN','EN']:
        for suffix in ['prior_source','raw_source','raw_name_or_id']:
            k=l+'_'+suffix
            if k in row:row[l+'_candidate_'+suffix]=row.pop(k)
    row['mapping_status']='provisional_audit_inventory_not_analysis_lock'
write_csv('被试主映射_暂定.csv',people)
write_csv('来源匹配证据.csv',links)
write_csv('来源版本差异.csv',[r for r in diffs if r['comparison']!='college_to_S013_screen'])
write_csv('年龄异常.csv',anomalies)
write_csv('教师原表年龄全量.csv',raw_age_rows)
write_csv('汉英配对诊断.csv',pair_diagnostics)
write_csv('样本年龄汇总.csv',summary)
write_csv('样本批次计数.csv',({'group':g,'batch':b,'n':n} for (g,b),n in sample_counts.items()))
checks['profile_link_summary']={}
for label in dict.fromkeys(x['comparison'] for x in links):
    rr=[x for x in links if x['comparison']==label]
    checks['profile_link_summary'][label]={'n':len(rr),'status':dict(Counter(x['status'] for x in rr)),
        'min_nonmissing_matches':min(x['nonmissing_slot_matches'] for x in rr),
        'min_gap':min(x['match_gap'] for x in rr)}
checks['participant_raw_pair_checks']=dict(Counter(r['raw_pair_check'] for r in people))
checks['final_mapping_one_to_one']={l:len({x['participant_id'] for x in links if x['comparison']=='final_to_S018' and x['language']==l})==237 for l in ['CN','EN']}
checks['age_anomaly_counts']=dict(Counter(r['kind'] for r in anomalies))
checks['raw_age_outside_group_count']=sum(r['age_outside_sheet_label'] for r in raw_age_rows)
checks['raw_age_outside_group_by_group']=dict(Counter(r['source_group_label'] for r in raw_age_rows if r['age_outside_sheet_label']))
checks['sample_counts']=[{'group':g,'batch':b,'n':n} for (g,b),n in sample_counts.items()]
checks['college_raw_wave_counts']=dict(Counter(x['best_source'].split('|')[1] for x in links if x['comparison']=='S017_college_to_raw_wave'))
checks['raw_name_mismatches']=[x for x in links if x.get('name_equal') is False]
checks['suda_best_max']=max(x['nonmissing_slot_matches'] for x in suda_links)
checks['old_merge_duplicate_profiles']={}
for l,rr in old.items():
    dd=defaultdict(list)
    for r in rr:dd[profile_hash(r,keys[l])].append(loc(r))
    checks['old_merge_duplicate_profiles'][l]=[v for v in dd.values() if len(v)>1]
checks['canonical_ids_are_unique']={l:len(rs)==len(cn if l=='CN' else en)==237 for l,rs in canonical.items()}
checks['canonical_age_group_counts']=dict(Counter(r['group_as_recorded'] for r in people))
checks['source_profile_column_counts']={sid_sheet[0]+':'+str(sid_sheet[1]): sorted(set(len(r['profile']) for r in rr)) for sid_sheet,rr in cache.items()}
dump(OUT/'程序检查.json',checks)
dump(EVID/'审计运行环境.json',{'executable':sys.executable,'python':sys.version,'openpyxl':openpyxl.__version__,'config':cfg,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
print(json.dumps({k:v for k,v in checks.items() if k not in ['source_sha256','source_profile_column_counts']},ensure_ascii=False,indent=2))
