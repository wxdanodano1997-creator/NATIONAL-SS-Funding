"""Reconstruct named provenance from keyed intermediate tables; preserve all raw surfaces.
Two matching normalizations are diagnostics only, never response recoding rules.
Writes a restoration proposal applied only to LS0001, already approved in conversation.
"""
import argparse,csv,hashlib,json,re,sys,unicodedata
from collections import Counter,defaultdict
from pathlib import Path
from functools import lru_cache
import openpyxl

P=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--config',default='04_分析/config/R04B_追溯配置.json');args=ap.parse_args()
C=json.loads((P/args.config).read_text(encoding='utf-8'));O=P/C['output_dir'];O.mkdir(parents=True,exist_ok=True);E=P/C['evidence_dir']
S={s['source_id']:s for s in json.loads((P/C['source_registry']).read_text(encoding='utf-8'))['sources']}
inventory=json.loads((P/C['supplement_inventory']).read_text(encoding='utf-8'))
F={r['file']:dict(r,source_id=f'R04B-F{i:02d}') for i,r in enumerate(inventory,1)}
paths={k:Path(v['absolute_path']) for k,v in S.items()}|{v['source_id']:Path(v['path']) for v in F.values()}
def export(name,rows,fields=None):
    rows=list(rows);fields=fields or list(dict.fromkeys(k for r in rows for k in r))
    with (O/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
@lru_cache(maxsize=200000)
def norm(v):
    s=unicodedata.normalize('NFKC',str(v)).strip().casefold() if v is not None else ''
    return '' if s in ['', '0','none','nan','na','n/a'] else s
@lru_cache(maxsize=200000)
def diagnostic_norm(v):
    s=norm(v)
    # Remove explicit POS suffixes, including the visibly truncated '(n' form.
    s=re.sub(r'\s*\((?:n|v|a|adj|adv)\.?\)?\s*$', '', s)
    return s.strip(' \t\r\n.,，。;；:：!！?？')
def cuen(v):
    s=unicodedata.normalize('NFKC',str(v)).replace('\\xa0','').strip().casefold()
    s=re.sub(r'\([^)]*\)','',s);s=re.sub(r'\s+(?:n|v|adj)\.\s*$','',s)
    return re.sub(r'\s+','',s)
def headers(hs):
    out={};prev=None
    for i,h in enumerate(hs):
        t=unicodedata.normalize('NFKC',str(h)).strip() if h is not None else ''
        m=re.match(r'^(.*?)(?:_联想|[-—–－])\s*([123])\s*$',t,re.S)
        if m:prev=cuen(m[1]);out[i]=(prev,int(m[2]))
        elif t in ['2','3'] and prev:out[i]=(prev,int(t))
    return out
cache={}
def read(sid,sh=None):
    key=(sid,sh)
    if key in cache:return cache[key]
    w=openpyxl.load_workbook(paths[sid],read_only=True,data_only=True);s=w[sh] if isinstance(sh,str) else w.worksheets[sh or 0]
    rows=list(s.iter_rows(max_col=min(s.max_column,C['allowed_source_columns']),values_only=True));hs=rows[0];hh=headers(hs)
    rr=[{'sid':sid,'sheet':s.title,'row':i,'headers':hs,'values':r,'profile':{k:r[j] for j,k in hh.items()},'columns':{k:openpyxl.utils.get_column_letter(j+1) for j,k in hh.items()}} for i,r in enumerate(rows[1:],2) if any(v is not None for v in r)]
    w.close();cache[key]=rr;return rr
def loc(r):return f"{r['sid']}|{r['sheet']}|row={r['row']}"
def get(r,*names):
    for n in names:
        if n in r['headers']:return r['values'][r['headers'].index(n)]
    return None
def ident(v):
    s=str(v).strip();return int(s[1:] if s.upper().startswith('P') else s)
def name(r):return get(r,'姓名','学生姓名')
def group(r):return get(r,'年级','目前所在年级')
def byid(rr):
    out={ident(r['values'][0]):r for r in rr};assert len(out)==len(rr);return out
canon={l:byid(read('S018',s)) for l,s in [('CN','汉语'),('EN','英语')]}
keys={l:sorted(canon[l][1]['profile']) for l in canon};assert all(len(v)==90 for v in keys.values())
def compare(a,b,l,fn=norm):
    kk=keys[l];return {'nonmissing_equal':sum(bool(fn(a['profile'].get(k))) and fn(a['profile'].get(k))==fn(b['profile'].get(k)) for k in kk),
                     'all_equal':sum(fn(a['profile'].get(k))==fn(b['profile'].get(k)) for k in kk),
                     'nonmissing_a':sum(bool(fn(a['profile'].get(k))) for k in kk),
                     'nonmissing_b':sum(bool(fn(b['profile'].get(k))) for k in kk)}
def triple_to_long(sid,sh):
    rr=read(sid,sh);groups=defaultdict(list)
    for r in rr:
        if r['values'][0] is not None:current=norm(r['values'][0])
        groups[current].append(r)
    out=[]
    for n,rs in groups.items():
        p={};cols={};cellmap={}
        for r in rs:
            for pos in [1,2,3]:
                k=(cuen(r['values'][1]),pos);assert k not in p
                p[k]=r['values'][pos+1];cellmap[k]=f"{openpyxl.utils.get_column_letter(pos+2)}{r['row']}"
        out.append(dict(rs[0],profile=p,name=rs[0]['values'][0],cellmap=cellmap))
    return out

# Register supplementary files without rewriting historical source fingerprints.
supp=[]
for f,z in F.items():
    h=hashlib.sha256(paths[z['source_id']].read_bytes()).hexdigest();assert h==z['sha256']
    supp.append({'source_id':z['source_id'],'file':f,'absolute_path':z['path'],'sha256':h,
                 'identical_to_base_source_ids':';'.join(k for k,s in S.items() if s['sha256']==h)})
dump(E/'补充来源登记.json',supp)
base_checks={sid:hashlib.sha256(paths[sid].read_bytes()).hexdigest()==z['sha256'] for sid,z in S.items()};assert all(base_checks.values())

bridge_sid=F[C['identity_bridge_file']]['source_id'];selected_sid=F[C['selected_file']]['source_id'];before_sid=F[C['before_selection_file']]['source_id']
bridge={l:{} for l in canon}
for sh in F[C['identity_bridge_file']]['sheets']:
    lang='CN' if '汉' in sh['sheet'] else 'EN'
    records=byid(read(bridge_sid,sh['sheet']))
    assert not set(records).intersection(bridge[lang]);bridge[lang].update(records)
assert all(set(b)==set(range(1,238)) for b in bridge.values())
assert all(norm(name(bridge['CN'][i]))==norm(name(bridge['EN'][i])) and norm(get(bridge['CN'][i],'年龄'))==norm(get(bridge['EN'][i],'年龄')) and group(bridge['CN'][i])==group(bridge['EN'][i]) for i in range(1,238))

# Reconstruct raw original identity from preserved names, not best-response candidate alone.
raw_adol={};raw_college={};raw_teacher={};old={}
for l,zh in [('CN','汉语'),('EN','英语')]:
    for g in ['初二','高二']:
        raw_adol[(l,g)]={norm(r['name']):r for r in triple_to_long('S012',g+zh)}
    sh='0719-第一次汉语测试' if l=='CN' else '0712-第一次英语测试'
    raw_college[(l,'Hunan')]={norm(name(r)):r for r in read('S014',sh)}
    raw_college[(l,'Wuxi')]={norm(name(r)):r for r in read('S010',zh+'转置')}
    for sh in ['30-40','41-50','51-60','61-70']:
        raw_teacher[(l,sh)]=byid(read('S015' if l=='CN' else 'S016',sh))
    old[l]={}
    for cohort,sh in [('adolescent',f'初二高二{zh}-88人'),('college',f'大一大三{zh}-39人'),('teacher',f'中老年{zh}-117人')]:
        for r in read('S017',sh):old[l][(cohort,ident(r['values'][0]))]=r

teacher_pairs=[(sh,i,{l:raw_teacher[(l,sh)][i] for l in canon}) for sh in ['30-40','41-50','51-60','61-70'] for i in raw_teacher[('CN',sh)]]
teacher_identity_evidence=[]
lineage=[];master=[];raw_for={};identity_diffs=[];age_diffs=[]
for i in range(1,238):
    g=group(canon['CN'][i]);b=bridge['CN'][i];n=name(b);ls=f'LS{i:04d}'
    if i<=60:
        batch='adolescent';rr={l:raw_adol[(l,g)][norm(n)] for l in canon};role='same_group_and_preserved_name'
    elif i<=120:
        batch='Hunan' if norm(n) in raw_college[('CN','Hunan')] else 'Wuxi';rr={l:raw_college[(l,batch)][norm(n)] for l in canon};role='same_preserved_name_in_paired_raw_sheets'
    else:
        batch='teacher'
        # Source rows were regrouped before receiving global IDs. Never assume the same ordinal.
        ranked=[]
        for sh0,j,pair in teacher_pairs:
            score=sum(compare(bridge[l][i],pair[l],l,diagnostic_norm)['all_equal'] for l in canon)
            ranked.append((score,sh0,j,pair))
        ranked.sort(key=lambda x:(-x[0],x[1],x[2]));top=ranked[0]
        assert top[0]>ranked[1][0],('teacher paired profile tied',i)
        sh,local,rr=top[1:];role='unique_joint_CN_EN_profile_plus_shared_source_sheet_local_ID_not_external_identity_manifest'
        teacher_identity_evidence.append({'participant_id':ls,'source_group':sh,'source_local_ID':local,'best_joint_equal_of_180':top[0],
                                         'runner_up_equal_of_180':ranked[1][0],'gap':top[0]-ranked[1][0],
                                         'target_CN':loc(bridge['CN'][i]),'target_EN':loc(bridge['EN'][i]),'source_CN':loc(rr['CN']),'source_EN':loc(rr['EN'])})
    row={'participant_id':ls,'original_S018_id':i,'group_as_recorded':g,'age_S018':get(canon['CN'][i],'年龄'),
         'identity_bridge_CN':loc(b),'identity_bridge_EN':loc(bridge['EN'][i]),'preserved_name_in_bridge':n,'batch':batch,'identity_evidence':role,
         'identity_status':'provenance_reconstructed_not_final_inclusion_lock'}
    for l in canon:
        raw=rr[l];raw_for[(l,i)]=raw;t=canon[l][i];br=bridge[l][i]
        st=compare(t,raw,l);dia=compare(t,raw,l,diagnostic_norm);bt=compare(t,br,l)
        row[l+'_raw_source']=loc(raw);row[l+'_raw_identity']=raw.get('name',name(raw)) if i<=120 else raw['values'][0]
        row[l+'_raw_equal_strict']=st['all_equal'];row[l+'_raw_equal_diagnostic']=dia['all_equal'];row[l+'_raw_nonmissing']=st['nonmissing_b']
        lineage.append({'participant_id':ls,'language':l,'stage':'S018_to_named_raw','target':loc(t),'source':loc(raw),**st,
                        'diagnostic_equal':dia['all_equal'],'identity_basis':role})
        lineage.append({'participant_id':ls,'language':l,'stage':'S018_to_global_ID_bridge','target':loc(t),'source':loc(br),**bt,'identity_basis':'matching_global_ID_metadata_and_contents'})
        for k in keys[l]:
            if norm(t['profile'].get(k))!=norm(raw['profile'].get(k)):
                identity_diffs.append({'participant_id':ls,'language':l,'cue':k[0],'position':k[1],
                    'S018_value':t['profile'].get(k),'raw_value':raw['profile'].get(k),
                    'diagnostic_equivalent':diagnostic_norm(t['profile'].get(k))==diagnostic_norm(raw['profile'].get(k)),
                    'raw_source':loc(raw),'raw_cell':raw.get('cellmap',{}).get(k,raw.get('columns',{}).get(k,'')+str(raw['row']))})
    if batch=='teacher':
        enraw=rr['EN'];row['age_teacher_raw']=get(enraw,'年龄');row['birth_year_teacher_raw']=get(enraw,'出生年份');row['raw_teacher_group']=enraw['sheet']
        if float(row['age_S018'])!=float(row['age_teacher_raw']):age_diffs.append({k:row[k] for k in ['participant_id','group_as_recorded','age_S018','age_teacher_raw','birth_year_teacher_raw','raw_teacher_group','EN_raw_source']})
    master.append(row)

# Trace selection by explicit names in 88/60; disclose exact replacements and eligibility unknowns.
selection=[];selection_changes=[]
for l,zh in [('CN','汉语'),('EN','英语')]:
    before=read(before_sid,'初二高二'+zh+'-88人');after=read(selected_sid,'初二高二'+zh+'-60人')
    bn={(group(r),norm(name(r))):r for r in before};an={(group(r),norm(name(r))):r for r in after};assert len(bn)==88 and len(an)==60
    for key,r in bn.items():selection.append({'language':l,'old_id':r['values'][0],'name':name(r),'group':group(r),'retained_name':key in an,'source':loc(r),'selected_source':loc(an[key]) if key in an else ''})
    for key,r in an.items():
        orig=bn[key];cmp=compare(r,orig,l)
        if cmp['all_equal']<90:
            ranked=sorted([(compare(r,a,l)['all_equal'],loc(a),a) for a in before],key=lambda x:(-x[0],x[1]));best=ranked[0]
            selection_changes.append({'language':l,'selected_name':name(r),'group':group(r),'selected_source':loc(r),'own_prior_source':loc(orig),
                                      'own_equal':cmp['all_equal'],'best_prior_source':best[1],'best_prior_name':name(best[2]),'best_equal':best[0]})

# Track all global-ID intermediate versions; sheet/row sorting never changes keys.
timeline=[]
for filename,z in F.items():
    if filename.startswith(('1020-全部WA数据-全部merge','1022-全部WA数据-全部merge','1025-全部WA数据')):
        for l,sh in [('CN','汉语'),('EN','英语')]:
            for i,r in byid(read(z['source_id'],sh)).items():
                if i not in canon[l]:continue
                ragged=filename.endswith('预处理用.xlsx') and i>60
                st=compare(r,canon[l][i],l) if not ragged else {'all_equal':'not_compared_incompatible_row_schema'}
                timeline.append({'participant_id':f'LS{i:04d}','language':l,'version_file':filename,'source':loc(r),'age':get(r,'年龄'),'group':group(r),
                                 'matches_S018_including_missing':st['all_equal'],'original_ID':r['values'][0],
                                 'contains_name':bool(name(r))})

# Approved restoration is taken from S012 long source, NOT the already normalized S017 merge.
repair=C['approved_repair'];r=raw_for[('EN',1)];assert r['name']==repair['identity']
restore=[]
for k in keys['EN']:
    v=r['profile'].get(k);restore.append({'participant_id':repair['participant_id'],'language':'EN','cue':k[0],'position':k[1],
        'S018_original_value':canon['EN'][1]['profile'].get(k),'restored_raw_value':v,'source_id':'S012','sheet':r['sheet'],'cell':r['cellmap'][k],
        'missing_as_source_placeholder':not bool(norm(v)),'decision':'user_approved_20261125_restore_own_original_keep_missing'})
assert len(restore)==90 and sum(r['missing_as_source_placeholder'] for r in restore)==29

# Detect duplicates in named raw cohorts with both literal and diagnostic fingerprints.
duplicates=[]
for label,rrs in [
    *[(f'adolescent_{l}_{g}',list(rr.values())) for (l,g),rr in raw_adol.items()],
    *[(f'teacher_{l}_{g}',list(rr.values())) for (l,g),rr in raw_teacher.items()]]:
    l=label.split('_')[1]
    for mode,fn in [('strict',norm),('diagnostic_POS_and_terminal_punctuation',diagnostic_norm)]:
        d=defaultdict(list)
        for r in rrs:d[tuple(fn(r['profile'].get(k)) for k in keys[l])].append(r)
        for vv in d.values():
            if len(vv)>1:duplicates.append({'cohort':label,'mode':mode,'n':len(vv),'sources':';'.join(loc(r) for r in vv),
                'names_or_local_ids':';'.join(str(r.get('name',r['values'][0])) for r in vv)})

export('来源核定映射_待异常处置.csv',master);export('按身份追溯证据.csv',lineage);export('原始与现有词形差异.csv',identity_diffs)
export('教师双语联合身份追溯.csv',teacher_identity_evidence)
export('初高中88至60纳入名单.csv',selection);export('缩样时反应变更.csv',selection_changes)
export('各中间版本ID追踪.csv',timeline);export('教师年龄跨版本差异.csv',age_diffs,fields=['participant_id','group_as_recorded','age_S018','age_teacher_raw','birth_year_teacher_raw','raw_teacher_group','EN_raw_source'])
export('LS0001_英语原记录恢复_已授权.csv',restore);export('原表整套重复筛查.csv',duplicates)
eligible=[];counts=[];quarantine=set(C['quarantine_approved_EN_records'])
assert len(quarantine)==4
for r in master:
    for l in canon:
        ls=r['participant_id'];single=not (l=='EN' and ls in quarantine)
        eligible.append({'participant_id':ls,'language':l,'group':r['group_as_recorded'],
            'source_raw':r[l+'_raw_source'],'single_language_record_eligible':single,
            'complete_paired_primary_eligible':ls not in quarantine,
            'status':'quarantined_original_preserved' if not single else ('retained_CN_outside_paired_primary' if ls in quarantine else 'eligible_for_R05_version_audit'),
            'approved_LS0001_restore':ls=='LS0001' and l=='EN',
            'use_in_reference_graph':'not_yet_locked_R07; do_not_automatically_add_extra_CN_records'})
for g in dict.fromkeys(r['group_as_recorded'] for r in master):
    for l in canon:
        rr=[r for r in eligible if r['group']==g and r['language']==l]
        counts.append({'group':g,'language':l,'original_records':len(rr),'single_language_eligible':sum(r['single_language_record_eligible'] for r in rr),
                       'complete_paired_primary':sum(r['complete_paired_primary_eligible'] for r in rr)})
export('记录纳入与隔离状态_已授权.csv',eligible);export('修复隔离后样本流向.csv',counts)
checks={'version':C['version'],'base_source_fingerprints':base_checks,'supplement_n':len(F),
        'supplement_aliases_to_base_n':sum(bool(r['identical_to_base_source_ids']) for r in supp),
        'bridge_unique_complete_IDs_both_languages':True,'bridge_pair_metadata_equal':True,'people':len(master),
        'raw_identity_link_rows':len(lineage)//2,'selection_changes':selection_changes,'raw_duplicates':duplicates,
        'teacher_age_changes_n':len(age_diffs),'teacher_age_changes':age_diffs,
        'teacher_joint_identity_min_score':min(r['best_joint_equal_of_180'] for r in teacher_identity_evidence),
        'teacher_joint_identity_min_gap':min(r['gap'] for r in teacher_identity_evidence),
        'LS0001_approved_restoration_slots':len(restore),'LS0001_approved_restoration_missing':sum(r['missing_as_source_placeholder'] for r in restore),
        'raw_strict_match_min':{l:min(r[l+'_raw_equal_strict'] for r in master if r['participant_id']!='LS0001') for l in canon},
        'raw_diagnostic_match_min':{l:min(r[l+'_raw_equal_diagnostic'] for r in master if r['participant_id']!='LS0001') for l in canon},
        'low_diagnostic_matches_under_60':[{'participant_id':r['participant_id'],'language':l,'matches':r[l+'_raw_equal_diagnostic'],'raw':r[l+'_raw_source']} for r in master for l in canon if r[l+'_raw_equal_diagnostic']<60],
        'batch_counts':dict(Counter(r['batch'] for r in master)),
        'single_language_records_eligible':dict(Counter(r['language'] for r in eligible if r['single_language_record_eligible'])),
        'complete_paired_primary_n':len({r['participant_id'] for r in eligible if r['complete_paired_primary_eligible']}),
        'inclusion_decisions_recorded':True,'response_version_locked':False,
        'note':'User-approved LS0001 restoration and EN quarantine4 recorded; raw records preserved. R05 must audit surfaces; R07 must lock exact models and graph membership.'}
dump(O/'追溯检查.json',checks);dump(E/'运行环境.json',{'python':sys.version,'openpyxl':openpyxl.__version__,'executable':sys.executable,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'config':C})
print(json.dumps({k:v for k,v in checks.items() if k!='base_source_fingerprints'},ensure_ascii=False,indent=2))
