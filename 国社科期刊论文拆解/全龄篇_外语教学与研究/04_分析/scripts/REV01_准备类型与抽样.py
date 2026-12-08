import csv,json,re,unicodedata,hashlib,random,math,shutil
from collections import defaultdict,Counter
from pathlib import Path
P=Path(__file__).resolve().parents[2];C=json.loads((P/'04_分析/config/REV01_分类材料修订.json').read_text(encoding='utf-8'));O=P/C['output_dir'];E=P/C['evidence_dir'];O.mkdir(exist_ok=True);E.mkdir(exist_ok=True)
def read(f):
    with f.open(encoding='utf-8-sig',newline='') as h:return list(csv.DictReader(h))
def write(name,rr):
    with (E/name).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
def h(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False).encode()).hexdigest()
def norm(s):
    t=unicodedata.normalize('NFKC',s).strip()
    t=re.sub(r'\s*\((?:n|v|a|adj|adv)\.?\)?\s*$','',t,flags=re.I)
    t=' '.join(t.split());t=t.rstrip('.,，。;；:：!?！？').strip()
    return (t or s).casefold()
q=[r for r in read(P/C['input_tokens']) if not r['missing_status']];assert len(q)==41837
groups=defaultdict(list)
for r in q:groups[(r['language'],r['pair_id'],norm(r['response_display']))].append(r)
old={r['token_id']:r['unit_id'] for r in read(P/'03_数据/R05A_反应版本审计_20261125/反应出现至词对及上下文映射.csv')}
unitrows=[];maps=[];strata=defaultdict(list)
for k,rr in sorted(groups.items()):
    uid='T'+h(k)[:14].upper();variants=sorted({r['response_display'] for r in rr});first=rr[0]
    forms=' / '.join(variants) if len(variants)>1 or variants[0]!=k[2] else ''
    unitrows.append([uid,k[0],first['cue'],first['cue_POS'],k[2],forms,'','',''])
    strata[k[:2]].append(uid)
    for r in rr:maps.append({'token_id':r['token_id'],'old_v1_unit_id':old[r['token_id']],'v02_type_id':uid,
                            'language':k[0],'pair_id':k[1],'response_type':k[2],'raw_form':r['response_display'],
                            'source_id':r['source_id'],'source_sheet':r['source_sheet'],'source_cell':r['source_cell']})
N=len(unitrows);assert N==14152 and len({r[0] for r in unitrows})==N
target=round(N*C['b_fraction']);alloc={k:math.floor(len(v)*C['b_fraction']) for k,v in strata.items()}
left=target-sum(alloc.values());ranked=sorted(strata,key=lambda k:(-(len(strata[k])*C['b_fraction']-alloc[k]),h([C['seed'],k])))
for k in ranked[:left]:alloc[k]+=1
selected=set();draw=[]
for k in sorted(strata):
    universe=sorted(strata[k]);rng=random.Random(int(h([C['seed'],k]),16));chosen=set(rng.sample(universe,alloc[k]));selected.update(chosen)
    draw.append({'language':k[0],'pair_id':k[1],'type_population':len(universe),'B_n':alloc[k],
                 'inclusion_probability':alloc[k]/len(universe),'seed':C['seed']})
assert len(selected)==target==2830 and len(strata)==60
unitrows.sort(key=lambda r:(r[1],r[2],r[4],r[0]));Brows=[r for r in unitrows if r[0] in selected]
# Rules/examples are paraphrases of final MMAF definitions; examples transcribed only where legible.
rules=[
 ['HH','上下级','SEM','PARA','刺激与反应存在上位或下位关系；原文合为一类，不另造两类。','EAT–chew','', '表3，p.109；§4.1'],
 ['COO','同级','SEM','PARA','同一语义集合中的并列成员，按语义关系判断。','CLIMB–walk','', '表3，p.109；§4.1'],
 ['SYN','近义','SEM','PARA','刺激与反应具有近义关系，不只凭词性相同判断。','THROW–toss','', '表3，p.109；§4.1'],
 ['ANT','反义','SEM','PARA','刺激与反应具有反义关系。','WHITE–black','', '表3，p.109；§4.1'],
 ['MER','成分','SEM','PARA','刺激与反应体现整体、成分或构成材料的关系。','DOOR–wood','', '表3，p.109；§4.1'],
 ['MOD','修饰','SEM','SYNT','形容词/名词修饰名词、副词修饰动词等；最终框架将特征并入修饰。','CLIMB–quickly','男–学生；旧–报纸；慢慢地–走','表3，p.109；§4.1，p.106；§4.3，p.108'],
 ['ACT','动作','SEM','SYNT','涵盖行为与参与者的关系，包括述宾与主谓及两个联想方向；不是只看自然词序。','SUPPLY–food','喝–汤；小孩–哭了','表3，p.109；§4.1，p.106'],
 ['PV','语块','SEM','SYNT','短语动词及程式语块；汉语可含动补、联合、连谓。不是所有短语反应都归PV。','GO–away','吃–撑了；走–出去；看–清','表3，p.109；§4.1，pp.106–107'],
 ['LOC','处所','SEM','SYNT','与空间、地理环境或典型发生场所有关；歧义按直接关系判断。','OFFICE–seminar；COOK–kitchen','', '表3，p.109；§4.1，p.107；§4.3，p.108'],
 ['INS','工具','SEM','SYNT','体现实体功能、动作与所用工具之间的关系。','CUT–knife','', '表3，p.109；§4.1，p.107'],
 ['CON','语境','SEM','SYNT','保留原内含的隐含/情感联系并扩展语境、主题、概念联系；不保留另一个内含类。','SMILE–ease','家–温暖；沉默–紧张','表3，p.109；§4.1，p.107'],
 ['PO','音形','NSEM','无第二层分支','刺激与反应的语音、正字法相似联系；不把全部非语义都叫音形。','SUN–son；SLEEP–sheep','睡–锤','表3，p.109；§4.2，p.107'],
 ['LM','母语（汉）中介','NSEM','无第二层分支','英语二语反应可依赖汉语词汇/文化对应关系。按原文证据判断，不将语义不自然一律归LM。','DOG–pig；RIVER–no return；SUGAR–red','本研究汉语L1不使用','表3，p.109；§4.2，pp.107–108'],
 ['DER','衍生（英）','NSEM','无第二层分支','刺激与反应之间的衍生关系；有明确形态生成关系的生造并入此类，不等于任意乱码。','ATTRACT–attractive；ATTEMPT–attemption','本研究汉语L1不使用','表3，p.109；§4.2，p.107'],
 ['INF','屈折（英）','NSEM','无第二层分支','刺激与反应之间的时态、数等屈折对应；保留词尾，不能先还原词形。','THROW–threw','本研究汉语L1不使用','表3，p.109；§4.2，p.107'],
 ['OTH','其他','NSEM','无第二层分支','有效反应中的语义无关或误看等；缺失、待议和未填不是OTH。','PROPER–beautiful','', '表3，p.109；§4.2，p.107']]
boundary=[
 ['分类依据','张萍（2026）MMAF最终表3与§4.1—4.3。不是表1旧框架，也不是表2尚有独立“特征”的过渡阶段。'],
 ['来源区别','“规则与示例”的定义为对原文的转述；词对示例均能在原文清晰定位。空白中文例不是遗漏补写，原表部分中文有黑块，未猜测。'],
 ['原文歧义处理','§4.3 p.108：DRY–desert有修饰/地点两解，原文归修饰；COOK–kitchen因场所关系更突出归处所。这不是给16类建立通用固定优先级。'],
 ['语义边界','不只按词性判横纵。修饰与特征合并；普通动词与副词不自动当语块；屈折/衍生须看反应与刺激的形态对应。'],
 ['本研究操作规定','去重、格式变体聚合、编码ID、处理标记与20%分层抽样是本研究操作适配，不声称均为原文逐字规定。'],
 ['type与token','原41,837次候选反应先成为15,853个不同原始写法词对；合并纯格式后14,152个cue–response type。每个语言、cue下的type只出现一行。'],
 ['格式聚合','只统一Unicode宽度/空白/大小写、首尾句末标点及明确词性附注。原始写法保留在F列，F空白表示与E相同；不是拼写校正、词形还原或同义合并。'],
 ['保持不同','attempt/attempts、attract/attractive、不同拼写及完整短语仍分开。不同语言或不同cue下的相同反应不合并。'],
 ['变体歧义','若合并的原始写法或不同上下文代表不同意义/类别，在H列标“需拆分”并注明。我会按原始出现提供专项核对，不强迫统一分类。'],
 ['填写','在主表G列填写末端代码；H列可标“需拆分”“疑似非作答”“待议”，I列写理由。A全量、B仅随机样本。'],
 ['上下文','主表不重复呈现token，也不再放四万行上下文。内部保留全部出现、反应序列及位置；需要时提供指定type的上下文。'],
 ['OTH及非作答','无、没有、斜线等尚未自动删除；若认为并非作答，标疑似非作答且暂不填代码，说明理由；不要用OTH代替未填。'],
 ['独立性','熟悉同一套MMAF规则和原文示例后，各自独立分类；不查看对方或旧分类结果。交回未协商原稿后先计算随机重叠样本的一致性。'],
 ['B抽样','依据MMAF §4.3的20%先例，按语言×cue分层随机抽取type，总体20%取整、固定种子。抽样单位为type是本研究适配，原文未明确说以去重type抽20%。'],
 ['不额外加任务','不要求B先分全部、也不把所有疑难词对塞入随机样本。额外讨论的疑难项与正式随机一致性样本分开记录。'],
 ['回传','请保留ID及A—F列，分批可筛选语言/刺激词。交回各自原稿，不先合并。A、B不要求行数相同，以共同type ID连接。'],
 ['框架文献','张萍（2026）世界汉语教学40(1):101–112，DOI 10.13724/j.cnki.ctiw.2026.01.005。附原文供查。'],
 ['抽样参照','Minto-García等（2026），Linguistics 64(2):377–398，§2.4采用20%随机双编码。该文分类体系不同，不借其类别或κ作本篇结果。'],
 ['type去重参照','Buerki（2025），Journal of Open Research Software 13:2，DOI 10.5334/jors.399：相同cue-response pair复用人工分类，只呈现新词对。此文不替代MMAF分类。']]
payload={'version':C['version'],'headers':['编码ID','语言','刺激词','刺激词词性','反应type','原始写法（格式变体）','末端代码','处理标记','备注'],
         'A_rows':unitrows,'B_rows':Brows,'rules_headers':['代码','名称','第一层','语义第二层','规则要点（据原文转述）','英语原文示例','清晰可核的中文示例','原文位置'],
         'rules':rules,'instructions':boundary,'codes':[r[0] for r in rules]}
(E/'分类材料内容_v02.json').write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
write('token至type及旧版ID映射.csv',maps);write('B抽样分层计数.csv',draw)
write('B样本ID.csv',[{'type_id':r[0],'language':r[1],'cue':r[2],'response_type':r[4]} for r in Brows])
sources=json.loads((P/'02_资料索引/来源清单.json').read_text(encoding='utf-8'))['sources'];src=next(r for r in sources if r['source_id']=='S039');assert hashlib.sha256(Path(src['absolute_path']).read_bytes()).hexdigest()==src['sha256'];shutil.copyfile(src['absolute_path'],O/'MMAF原文_张萍2026.pdf')
manifest={'version':C['version'],'previous_raw_type_count':15853,'type_count':N,'type_by_language':dict(Counter(r[1] for r in unitrows)),
          'tokens':len(q),'merged_format_types':sum(len({r['response_display'] for r in rr})>1 for rr in groups.values()),
          'A_n':N,'B_n':len(Brows),'B_fraction_actual':len(Brows)/N,'B_by_language':dict(Counter(r[1] for r in Brows)),
          'sampling_seed':C['seed'],'sampling_strata':60,'classification_basis':'Zhang 2026 final table3 and 4.1-4.3',
          'old_context_sheet_removed':True,'all_rating_cells_empty':True,'AI_assigned_labels':0,
          'content_sha256':hashlib.sha256((E/'分类材料内容_v02.json').read_bytes()).hexdigest(),'source_MMAF_sha256':src['sha256']}
(O/'分类材料版本_v02.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(manifest,ensure_ascii=False,indent=2))
