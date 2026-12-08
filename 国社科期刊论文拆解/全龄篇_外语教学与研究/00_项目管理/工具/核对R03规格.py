"""Known-answer checks for R03 definitions and provenance, not a study pipeline."""
from pathlib import Path
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from zipfile import ZipFile
import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
P=Path(__file__).resolve().parents[2]
B=P/'02_资料索引/R03_20261125'
D=P/'01_研究设计'
def readcsv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
cats=readcsv(D/'R03_MMAF类别与分母_20261125.csv')
assert len(cats)==len({c['code'] for c in cats})==16
assert Counter(c['semantic_level2'] for c in cats)=={'PARA':5,'SYNT':6,'':5}
assert sum(c['cn_applicability']=='eligible' for c in cats)==13
assert {c['code'] for c in cats if c['cn_applicability']!='eligible'}=={'LM','DER','INF'}
spec=json.loads((D/'R03_网络构建规格_20261125.json').read_text(encoding='utf-8'))
assert spec['edge_rule']['position_pairs']==[[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]]
assert spec['reference_graph']['unique_responses_removed'] is False
assert spec['individual_summary']['token_occurrence_weighting'] is True
assert spec['primary_candidate_metrics']['degree']['weighted'] is False
assert spec['primary_candidate_metrics']['local_clustering']['weighted'] is False
assert spec['self_inclusion']['leave_one_out_is_independence_solution'] is False

src=json.loads((B/'本地来源指纹.json').read_text(encoding='utf-8'))
for r in src:
    p=P.parent/r['path'];assert p.is_file()
    assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'],r['source_id']
symbol_file=P.parent/next(r['path'] for r in src if r['source_id']=='S030')
with ZipFile(symbol_file) as z:root=ET.fromstring(z.read('word/document.xml'))
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
doc_codes=[]
for tr in root.findall('.//w:tbl/w:tr',ns):
    cells=[''.join(t.text or '' for t in tc.findall('.//w:t',ns)).strip() for tc in tr.findall('w:tc',ns)]
    if cells and re.fullmatch('[A-Z]{2,3}',cells[-1]):doc_codes.append(cells[-1])
assert len(doc_codes)==16 and set(doc_codes)=={c['code'] for c in cats}

code_records=json.loads((B/'作者代码获取记录.json').read_text(encoding='utf-8'))
code_checks=[]
for r in code_records:
    f=B/'作者公开代码'/r['name'];assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256']
    notebook=json.loads(f.read_text(encoding='utf-8'))
    code='\n'.join(''.join(c['source']) for c in notebook['cells'] if c.get('cell_type')=='code')
    compact=re.sub(r'\s+','',code)
    for token in ['G=nx.Graph()','G.degree()','G.degree(weight=\'weight\')','nx.clustering(G)','forassoinpp_id_asso:',"groupby(['id']).mean()"]:
        assert token in compact,(r['name'],token)
    assert 'nx.clustering(G,weight=' not in compact
    assert all(f'(node{a},node{b})' in compact for a,b in [(1,2),(1,3),(1,4),(2,3),(2,4),(3,4)])
    code_checks.append(dict(file=r['name'],unweighted_degree_and_clustering=True,response_occurrence_mean=True,notebook_executed=False))

# Small definitions only: independent of empirical files and the future NetworkX implementation.
def build(trials):
    weights=Counter();nodes=set();loops=0;events=0
    for trial in trials:
        positions=[x for x in trial if x is not None]
        nodes.update(positions)
        for a,b in combinations(positions,2):
            if a==b:loops+=1;continue
            weights[tuple(sorted((a,b)))]+=1;events+=1
    return nodes,weights,loops,events
def local(nodes,weights):
    adj={n:set() for n in nodes}
    for a,b in weights:adj[a].add(b);adj[b].add(a)
    out={}
    for n,neighbors in adj.items():
        k=len(neighbors);t=sum(b in adj[a] for a,b in combinations(neighbors,2))
        out[n]={'degree':k,'C':F(2*t,k*(k-1)) if k>=2 else F(0)}
    return out
n,w,l,e=build([['cat','dog','animal','paw'],['animal','dog','cat','rabbit']])
assert len(n)==5 and len(w)==9 and sum(w.values())==12 and l==0
assert {edge for edge,v in w.items() if v==2}=={tuple(sorted(x)) for x in [('cat','dog'),('cat','animal'),('dog','animal')]}
v=local(n,w)
assert all(v[x]=={'degree':4,'C':F(5,6)} for x in ['cat','dog','animal'])
assert all(v[x]=={'degree':3,'C':F(1)} for x in ['paw','rabbit'])
assert F(sum(v[x]['degree'] for x in ['dog','animal','paw']),3)==F(11,3)
assert sum(v[x]['C'] for x in ['dog','animal','paw'])/3==F(8,9)
token_mean=F(sum(v[x]['degree'] for x in ['dog','dog','paw']),3)
type_mean=F(sum(v[x]['degree'] for x in {'dog','paw'}),2)
assert token_mean==F(11,3) and type_mean==F(7,2) and token_mean!=type_mean

n2,w2,l2,e2=build([['q','r','r','s']])
assert w2=={('q','r'):2,('q','s'):1,('r','s'):2} and l2==1 and e2==5
n3,w3,l3,e3=build([['q','a','b','c']]);v3=local(n3,w3)
assert all(x=={'degree':3,'C':F(1)} for x in v3.values())
n4,w4,l4,e4=build([['q','r',None,None],['only_cue',None,None,None]])
v4=local(n4,w4)
assert v4['r']=={'degree':1,'C':F(0)} and v4['only_cue']=={'degree':0,'C':F(0)}
# Known denominator fixture: 12 slots, 10 observed, 8 classified; SEM6=PARA4+SYNT2, NSEM2.
assert 12==2+2+6+2 and 6==4+2
assert F(6,8)==F(3,4) and F(4,6)==F(2,3)
assert F(2,8)==F(1,4) and F(2,4)==F(1,2)

methods=readcsv(B/'方法逐项复核表.csv')
unknown=readcsv(D/'R03_适配与未知项_20261125.csv')
assert len(methods)==len({r['item_id'] for r in methods})==29
assert len(unknown)==len({r['item_id'] for r in unknown})==12
assert all(r['source_locator'] and r['working_rule'] and r['relation_to_source'] for r in methods)
assert all(r['next_run'] and r['effect_if_unresolved'] for r in unknown)
report=dict(checked_on='2026-11-25',passed=True,scope='specification_and_known_answer_examples_only',categories=16,shared_categories_in_this_design=13,classification_codes_match_original_S030=True,original_source_fingerprints_checked=3,author_code_readonly_checks=code_checks,method_review_rows=29,adaptation_or_unknown_rows=12,
    known_answers={'published_figure2':{'nodes':5,'edges':9,'weight_sum':12,'individual_A_mean_degree':'11/3','individual_A_mean_C':'8/9'},'token_vs_type_mean_degree':{'token':'11/3','type':'7/2'},'repeated_response_trial':{'edge_weight_sum':5,'self_loop_events_excluded':1},'single_trial_clique':{'degree':3,'C':1},'missing_response_fixture':'degree1 and degree0 C=0 by convention; missing tokens are not nodes','denominator_fixture':{'SEM_all':'6/8','PARA_given_SEM':'4/6','leaf_all':'2/8','leaf_given_PARA':'2/4'}},
    limitations=['No author notebook executed','No project study data opened or analyzed','Known-answer examples are not the formal R11 implementation','Full graph versus giant component is an explicit working adaptation','Shared reference inference and cross-language scale remain pending R07'])
(B/'规格与小例核对结果.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=True,indent=2))
