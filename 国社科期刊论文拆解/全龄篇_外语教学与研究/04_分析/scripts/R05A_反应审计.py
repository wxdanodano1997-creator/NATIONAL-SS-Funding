"""Source-referenced raw token audit. Does not perform MMAF coding or lemma cleaning."""
import argparse,csv,hashlib,json,re,sys,unicodedata,zipfile
from collections import Counter,defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
import openpyxl
P=Path(__file__).resolve().parents[2]
a=argparse.ArgumentParser();a.add_argument('--config',default='04_分析/config/R05A_反应审计.json');args=a.parse_args()
C=json.loads((P/args.config).read_text(encoding='utf-8'));M=json.loads((P/C['sample_manifest']).read_text(encoding='utf-8'))
O=P/C['output_dir'];O.mkdir(parents=True,exist_ok=True);E=P/C['evidence_dir'];E.mkdir(parents=True,exist_ok=True)
S={r['source_id']:r for r in json.loads((P/M['source_registry']).read_text(encoding='utf-8'))['sources']}
sup={r['source_id']:r for r in json.loads((P/M['supplement_registry']).read_text(encoding='utf-8'))}
def readcsv(path):
    with (P/path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def export(name,rows,fields=None):
    rows=list(rows);fields=fields or list(dict.fromkeys(k for r in rows for k in r))
    with (O/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
people={r['participant_id']:r for r in readcsv(M['mapping'])};elig={(r['participant_id'],r['language']):r for r in readcsv(M['eligibility'])}
def cuen(v):
    s=unicodedata.normalize('NFKC',str(v)).strip().casefold().replace('\\xa0','')
    s=re.sub(r'\([^)]*\)','',s);s=re.sub(r'\s+(?:n|v|adj)\.\s*$','',s)
    return re.sub(r'\s+','',s)
def hk(hs):
    out={};prev=None
    for i,h in enumerate(hs):
        t=unicodedata.normalize('NFKC',str(h)).strip() if h is not None else ''
        m=re.match(r'^(.*?)(?:_联想|[-—–－])\s*([123])\s*$',t,re.S)
        if m:prev=cuen(m[1]);out[i]=(prev,int(m[2]))
        elif t in ['2','3'] and prev:out[i]=(prev,int(t))
    return out
def display(v):return '' if v is None else str(v).strip()
def missing(v):
    if v is None or not display(v):return 'blank'
    if v==0 or display(v)=='0':return 'source_zero'
    if display(v) in ['NA','N/A']:return 'source_NA'
    return ''
cache={}
def sheet(sid,sh):
    k=(sid,sh)
    if k in cache:return cache[k]
    path=S.get(sid,sup.get(sid))['absolute_path']
    w=openpyxl.load_workbook(path,read_only=True,data_only=True);ws=w[sh]
    rr=list(ws.iter_rows(max_col=min(ws.max_column,C['max_read_columns']),values_only=True));w.close();cache[k]=rr;return rr
def parse_source(loc):
    sid,sh,rn=loc.split('|');return sid,sh,int(rn.split('=')[1])

# Exact cue-pair/POS source: S007 table 4.2; no translation guesses.
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
with zipfile.ZipFile(S['S007']['absolute_path']) as z:root=ET.fromstring(z.read('word/document.xml'))
pairlist=[]
for ti,t in enumerate(root.findall('.//w:tbl',ns),1):
    rr=[[''.join(a.text or '' for a in c.findall('.//w:t',ns)) for c in r.findall('w:tc',ns)] for r in t.findall('w:tr',ns)]
    if rr and rr[0]==['词性','类别','英语词','具体性','词长','汉语词']:
        pos='';conc=''
        for j,r in enumerate(rr[1:],2):
            pos=r[0] or pos;conc=r[1] or conc
            pairlist.append({'pair_id':f'C{len(pairlist)+1:02d}','CN':cuen(r[5]),'EN':cuen(r[2]),'POS':pos,
                             'concreteness_source_label_unverified_not_used':conc,'source':f'S007|XMLtable={ti}|row={j}'})
assert len(pairlist)==30 and len({p['CN'] for p in pairlist})==len({p['EN'] for p in pairlist})==30
assert Counter(p['POS'] for p in pairlist)=={'名词':10,'动词':10,'形容词':10}
pairby={l:{p[l]:p for p in pairlist} for l in ['CN','EN']}
export('刺激词对及词性.csv',pairlist)
def raw_profile(loc,pid):
    sid,sh,rn=parse_source(loc);rr=sheet(sid,sh);out={}
    if sid=='S012':
        target=people[pid]['preserved_name_in_bridge'];current=None
        for row,r in enumerate(rr[1:],2):
            if r[0] is not None:current=display(r[0])
            if current!=target:continue
            for j in [1,2,3]:
                key=(cuen(r[1]),j);assert key not in out
                out[key]={'value':r[j+1],'cell':f'{openpyxl.utils.get_column_letter(j+2)}{row}'}
    else:
        hs=hk(rr[0]);r=rr[rn-1]
        for col,key in hs.items():
            assert key not in out;out[key]={'value':r[col],'cell':f'{openpyxl.utils.get_column_letter(col+1)}{rn}'}
    return out

old={}
for l,sh in [('CN','汉语'),('EN','英语')]:
    rr=sheet('S018',sh);hh=hk(rr[0]);old[l]={int(r[0]):{k:r[j] for j,k in hh.items()} for r in rr[1:]}
tokens=[];sourcecells=[]
for pid,pr in people.items():
    for l in ['CN','EN']:
        el=elig[(pid,l)];loc=el['source_raw'];sid,sh,rn=parse_source(loc);prof=raw_profile(loc,pid)
        assert set(prof)=={(cue,j) for cue in pairby[l] for j in [1,2,3]},(pid,l,'cue schema mismatch')
        for cue,pair in pairby[l].items():
            triple=[prof[(cue,j)]['value'] for j in [1,2,3]]
            for j in [1,2,3]:
                d=prof[(cue,j)];v=d['value'];text=display(v);miss=missing(v);before=old[l][int(pr['original_S018_id'])][(cue,j)]
                flags=[]
                if not miss:
                    if l=='EN' and re.search(r'\s',text):flags.append('contains_whitespace_EN')
                    if re.search(r'[（(](?:n|v|a|adj|adv)\.?[）)]?\s*$',text,re.I):flags.append('explicit_POS_suffix')
                    if re.search(r'[\u4e00-\u9fff]',text) and l=='EN':flags.append('contains_Han_in_EN')
                    if re.fullmatch(r'[\W_]+',text):flags.append('punctuation_only')
                    if text in ['无','不知道','不会','没有','none','None','不知道了','不懂']:flags.append('possible_nonresponse_keep_for_review')
                    if len(text)>60:flags.append('long_response_over60_chars')
                scope='paired_primary' if el['complete_paired_primary_eligible']=='True' else ('retained_CN_reserve' if l=='CN' else 'quarantined_EN')
                token={'token_id':f'{pid}_{l}_{pair["pair_id"]}_R{j}','participant_id':pid,'language':l,'pair_id':pair['pair_id'],'cue':cue,'cue_POS':pair['POS'],
                       'position':j,'scope':scope,'source_id':sid,'source_sheet':sh,'source_cell':d['cell'],
                       'response_raw_json':json.dumps(v,ensure_ascii=False),'response_display':text,'missing_status':miss,
                       'trial_R1_raw':display(triple[0]),'trial_R2_raw':display(triple[1]),'trial_R3_raw':display(triple[2]),
                       'source_sha256':S[sid]['sha256'],'S018_value':before,'S018_raw_text_differs':text!=display(before),
                       'flags':';'.join(flags),'word_shape_policy':'raw_preserved_no_lemma_or_spelling_rewrite'}
                tokens.append(token);sourcecells.append((sid,sh,d['cell']))

assert len(tokens)==42660 and len({r['token_id'] for r in tokens})==42660
assert len(set(sourcecells))==len(sourcecells),'reused original cell across participant slots'
primary=[r for r in tokens if r['scope']=='paired_primary'];assert len(primary)==41940
reserve=[r for r in tokens if r['scope']=='retained_CN_reserve'];assert len(reserve)==360
quar=[r for r in tokens if r['scope']=='quarantined_EN'];assert len(quar)==360

# Unit-count candidates, not a decided classification scheme and not frequency weighting.
unit_counts={}
for l in ['CN','EN']:
    q=[r for r in primary if r['language']==l and not r['missing_status']]
    pair_key=lambda r:(r['language'],r['pair_id'],r['response_display'])
    contextual=lambda r:pair_key(r)+(r['position'],r['trial_R1_raw'],r['trial_R2_raw'],r['trial_R3_raw'])
    bypair=defaultdict(list)
    for r in q:bypair[pair_key(r)].append(r)
    unit_counts[l]={'nonmissing_slots':len(q),'unique_literal_cue_response_pairs':len(bypair),
                    'unique_pair_and_full_trial_position_context':len({contextual(r) for r in q}),
                    'pairs_with_multiple_trial_contexts':sum(len({contextual(r) for r in rr})>1 for rr in bypair.values())}

# Diagnose response position permutations and resegmentation at trial level; do not repair automatically.
permutations=[];trial_diffs=[]
groups=defaultdict(list)
for r in primary:groups[(r['participant_id'],r['language'],r['pair_id'])].append(r)
for k,rr in groups.items():
    rr.sort(key=lambda r:r['position']);raw=[r['response_display'] for r in rr];after=[display(r['S018_value']) for r in rr]
    if raw!=after:
        simple=lambda s:unicodedata.normalize('NFKC',s).strip().casefold().strip('.,，。;；')
        a0=[simple(s) for s in raw];b0=[simple(s) for s in after]
        row={'participant_id':k[0],'language':k[1],'pair_id':k[2],'cue':rr[0]['cue'],
             'raw_R1':raw[0],'raw_R2':raw[1],'raw_R3':raw[2],'S018_R1':after[0],'S018_R2':after[1],'S018_R3':after[2],
             'exact_triple_permutation':Counter(a0)==Counter(b0) and a0!=b0,
             'source_cells':';'.join(r['source_cell'] for r in rr)}
        trial_diffs.append(row)
        if row['exact_triple_permutation']:permutations.append(row)

# XML scan ensures formula-cached blanks are not silently counted as missing responses.
used=set(sourcecells);formula_cells=[];seen=[]
xmlns={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
for sid in sorted({r['source_id'] for r in tokens}):
    path=Path(S[sid]['absolute_path']);assert hashlib.sha256(path.read_bytes()).hexdigest()==S[sid]['sha256'];seen.append(sid)
    with zipfile.ZipFile(path) as z:
        wb=ET.fromstring(z.read('xl/workbook.xml'));rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        rels={r.attrib['Id']:r.attrib['Target'] for r in rels}
        for sh in wb.findall('x:sheets/x:sheet',xmlns):
            title=sh.attrib['name'];target=rels[sh.attrib['{'+xmlns['r']+'}id']];part=target.lstrip('/') if target.startswith('/') else 'xl/'+target
            for cell in ET.fromstring(z.read(part)).findall('.//x:sheetData/x:row/x:c',xmlns):
                if (sid,title,cell.attrib['r']) in used and cell.find('x:f',xmlns) is not None:
                    f=cell.find('x:f',xmlns);v=cell.find('x:v',xmlns)
                    formula_cells.append({'source_id':sid,'sheet':title,'cell':cell.attrib['r'],'formula':f.text or '',
                                          'cache_type':cell.attrib.get('t','n'),'cache_text':v.text if v is not None else None,
                                          'cache_present':v is not None and v.text is not None})
        if sid=='S016':
            ext=ET.fromstring(z.read('xl/externalLinks/externalLink1.xml'))
            extmap={c.attrib['r']:c.find('x:v',xmlns).text for c in ext.findall('.//x:sheetData[@sheetId="0"]/x:row/x:cell',xmlns) if c.find('x:v',xmlns) is not None}
            for r in formula_cells:
                if r['source_id']!=sid:continue
                m=re.fullmatch(r'\[1\]Sheet1!([A-Z]+[0-9]+)',r['formula']);assert m
                r['external_cached_cell']=m[1];r['external_cache_equal']=extmap.get(m[1])==r['cache_text']
                assert r['external_cache_equal'],(r['cell'],'external cache differs')
formula_map={(r['source_id'],r['sheet'],r['cell']):r for r in formula_cells}
for r in tokens:
    f=formula_map.get((r['source_id'],r['source_sheet'],r['source_cell']))
    r['source_storage']='direct_external_reference_with_matching_frozen_caches' if f else 'literal'
    r['source_formula']=f['formula'] if f else ''
    if f:assert json.loads(r['response_raw_json'])==f['cache_text']
export('原始表公式与缓存追溯.csv',formula_cells,fields=['source_id','sheet','cell','formula','cache_type','cache_text','cache_present','external_cached_cell','external_cache_equal'])
formula_missing=[r for r in formula_cells if not r['cache_present']]
export('全部反应位置_原词形.csv',tokens);export('配对主样本反应位置.csv',primary);export('保留汉语记录_未进配对主样本.csv',reserve);export('隔离英语记录_不供分类.csv',quar)
export('原表至S018试次差异.csv',trial_diffs);export('反应位置置换疑点.csv',permutations,fields=list(trial_diffs[0]))
flagged=[r for r in primary if r['flags']];export('待核形式与可能非作答.csv',flagged)
summary=[]
for scope in ['paired_primary','retained_CN_reserve','quarantined_EN']:
    for l in ['CN','EN']:
        rr=[r for r in tokens if r['scope']==scope and r['language']==l]
        if rr:summary.append({'scope':scope,'language':l,'slots':len(rr),'nonmissing_candidates':sum(not r['missing_status'] for r in rr),
                              'blank':sum(r['missing_status']=='blank' for r in rr),'source_NA':sum(r['missing_status']=='source_NA' for r in rr),
                              'source_zero':sum(r['missing_status']=='source_zero' for r in rr),'flagged_not_excluded':sum(bool(r['flags']) for r in rr)})
export('反应位置与缺失初核汇总.csv',summary)
report={'version':C['version'],'total_slots':len(tokens),'primary_slots':len(primary),'reserve_CN_slots':len(reserve),'quarantined_EN_slots':len(quar),
        'all_keys_and_original_cells_unique':True,'cue_pairs':len(pairlist),'source_formula_cell_count':len(formula_cells),'formula_cache_missing_count':len(formula_missing),
        'formula_examples':formula_cells[:3],
        'verified_raw_source_ids':seen,'summary':summary,'coding_unit_candidates':unit_counts,
        'cue_POS_source_counts':dict(Counter(p['POS'] for p in pairlist)),
        'concreteness_source_labels_not_verified_or_used':dict(Counter(p['concreteness_source_label_unverified_not_used'] for p in pairlist)),
        'primary_exact_case_sensitive_raw_display_vs_S018_differences':sum(r['S018_raw_text_differs'] for r in primary),
        'primary_trial_differences':len(trial_diffs),'trial_permutation_candidates':len(permutations),
        'primary_flags':dict(Counter(f for r in flagged for f in r['flags'].split(';') if f)),
        'semantic_labels_generated':0,'coding_pack_released':False,'missing_rules_are_audit_not_final_validity_decisions':True}
dump(O/'审计检查.json',report);dump(E/'运行环境与输入.json',{'python':sys.version,'openpyxl':openpyxl.__version__,'config':C,
     'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'sample_manifest_sha256':hashlib.sha256((P/C['sample_manifest']).read_bytes()).hexdigest()})
print(json.dumps(report,ensure_ascii=False,indent=2))
