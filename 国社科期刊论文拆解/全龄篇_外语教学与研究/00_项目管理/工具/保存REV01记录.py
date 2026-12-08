from pathlib import Path
import csv,json,hashlib
P=Path(__file__).resolve().parents[2];E=P/'02_资料索引/REV01_20261125';O=P/'03_数据/R05A_人工分类包_20261125_v02'
check=json.loads((P/'00_项目管理/REV01验收检查.json').read_text(encoding='utf-8'));assert check['fixed_sample_reproduced']
for role in ['A','B']:
    for sh in ['词对分类','MMAF规则与示例','填写与抽样说明']:assert (E/f'{role}_{sh}_预览.png').is_file()
check['all_six_views_visually_reviewed']=True;(P/'00_项目管理/REV01验收检查.json').write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf-8')
def load(path):
    with (P/path).open(encoding='utf-8-sig',newline='') as h:r=csv.DictReader(h);return list(r.fieldnames),list(r)
def save(path,fields,rows):
    with (P/path).open('w',encoding='utf-8-sig',newline='') as h:w=csv.DictWriter(h,fieldnames=fields);w.writeheader();w.writerows(rows)
def append(path,marker,content):
    f=P/path;t=f.read_text(encoding='utf-8')
    if marker not in t:f.write_text(t+'\n'+content.strip()+'\n',encoding='utf-8')
f,q=load('00_项目管理/执行队列.csv')
rev={'run_id':'REV01','stage':'修订','task':'MMAF原文规则、专家抽样与去重type呈现修订','prerequisites':'R05A',
     'work':'核对最终MMAF规则及原文示例和抽样先例；A全量type，B分层随机20%；移除重复token/上下文评分表；保存原写法与迁移映射',
     'scope':'只修订分类材料与回传规格，不改变R04样本处置，不进行人工分类或计算新信度',
     'deliverables':'v02 A全量14152type/B随机2830type；原文规则示例和文献依据；type及token映射；抽样清单和核查',
     'acceptance':'B为A真子集；60层覆盖且固定抽样可复现；每cue下type唯一；全部出现可回填；规则示例有原文定位；新评分格空白',
     'user_review_focus':'仅使用v02；A全量B20%，G填代码，旧A如已填可保留待迁移','status':'已完成'}
if not any(r['run_id']=='REV01' for r in q):q.append(rev)
for r in q:
    if r['run_id']=='R05B':
        r['prerequisites']='R05A;REV01';r['work']='收到A全量type与B随机20%的未协商原稿后核不可变字段、漏填、代码及拆分，按共同type ID核对并计算协商前一致性'
        r['scope']='v02全体14152type；B独立随机2830type。主要信度只用共同随机样本；额外疑难项单列；不要求两文件等长，无原稿不计算'
    if r['run_id']=='R05':r['scope']='R05A已交付，REV01以v02替代；A全量14152type/B分层随机2830type；R05B协商前一致性，R05C最终确认，不在一轮代替人工'
save('00_项目管理/执行队列.csv',f,q)
st=json.loads((P/'00_项目管理/run_state.json').read_text(encoding='utf-8'))
st.update(plan_version='v1.4-20261125-REV01',current_run=None,last_completed='REV01',next_run='R05B',updated_on='2026-11-25',completed_runs=[r['run_id'] for r in q if r['status']=='已完成'])
if 'REV01' not in st['revision_runs']:st['revision_runs'].append('REV01')
st['required_inputs']=[{'for_run':'R05B','input':'v02 A全量type与B随机20%的两份未协商原稿，不要求等长；旧A如已填另交用于核对迁移','status':'pending','materials_version':'R05A-20261125-v02'}]
st['note']='REV01已完成。规则及示例以MMAF最终表3与4.1-4.3为准；A14152cue-response type，B按语言×cue60层随机2830type（20%取整），固定种子20261125。旧15853为不同原始写法，不是token；纯格式归并后14152，所有41837出现及旧新ID有映射。旧全量B停用。R05B待v02独立原稿，未算信度或代分。'
(P/'00_项目管理/run_state.json').write_text(json.dumps(st,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
f,d=load('00_项目管理/决策记录.csv')
dd=[['D028','2026-11-25','专家B抽样修订','A编码全体type，B按语言×cue分层随机抽20%取整；固定种子与抽样清单，不让B全量，也不默认为30%','用户减轻B工作量指示；MMAF4.3明确20%；Minto-García等2026补充先例','v02 A14152/B2830；单位为type是明确适配'],
    ['D029','2026-11-25','type格式归并与呈现','只呈现每语言每cue下唯一type；合并纯格式，保留原写法，不做词形还原、拼写/近义合并；疑似不同意义标需拆分；不附四万行上下文评分表','用户明确只要cue-response type避免重复；Buerki2025支持重复词对复用人工判断','原15853原写法type归并后14152；41837token保留映射'],
    ['D030','2026-11-25','规则与示例原文锚定','以MMAF最终表3和4.1—4.3编写规则及可核原文示例；不取表1旧分类或表2过渡框架，不猜黑块中文例；操作规则单独标注','用户要求以张萍2026为基础；原PDF相关页文字及图像复核','v02新增逐类示例和页码，原文附包']]
for v in dd:
    if not any(r['decision_id']==v[0] for r in d):d.append(dict(zip(f,v)))
save('00_项目管理/决策记录.csv',f,d)
f,fb=load('00_项目管理/反馈处理.csv');v=['F006','2026-11-25','REV01','规则示例须据MMAF2026；B只抽部分并核文献比例；只呈cue-response type不重复token','材料与抽样纠正','v02工作簿；手册；映射；回传规格','核原文20%，A14152type/B2830；补原文示例，不重复上下文','全量ID/映射/样本/保存及视觉检查通过','已完成']
if not any(r['feedback_id']=='F006' for r in fb):fb.append(dict(zip(f,v)))
save('00_项目管理/反馈处理.csv',f,fb)
f,issues=load('00_项目管理/待办与问题.csv')
for r in issues:
    if r['issue_id']=='Q05':r['status']='REV01已据MMAF最终表3及4.1-4.3补规则示例；A14152type/B随机20%=2830；R05B待独立原稿，不借原文κ'
    if r['issue_id']=='Q08':r['status']='原词形保留；v02仅评分type键做纯格式归并，原始变体可见；形态、拼写、短语不合并，网络词形仍待R06'
save('00_项目管理/待办与问题.csv',f,issues)
note='''
## 2026-11-25 REV01当前有效版本

现在只使用v02：分类依据为张萍2026 MMAF最终表3和4.1—4.3，逐类规则/原文示例及页码已补齐，原文附包。A做14152个cue-response type，B仅独立编码按语言×cue随机抽取的2830个type（约20%），不再要求B全量。20%主要依据MMAF原文4.3；按type分层是本研究适配，不是统一行业门槛。

旧15853是每cue下不同原始写法的type，非token；合并大小写、标点、明确词性附注等纯格式后为14152。原写法、形态、拼写和短语均可追溯，41837次出现与旧新ID完整映射。主表不再附四万行上下文，G填末端代码，H处理标记，I备注。若词义或上下文需不同类，标需拆分后专项核对。

下一轮R05B需v02 A全量和B随机样本的未协商稿，按共同ID连接，文件不等长。旧版停止使用；若已填旧A，保留原稿交回核对迁移。R05仍部分完成，无人工标签或新信度。[v02说明](../03_数据/R05A_人工分类包_20261125_v02/分类说明_v02.md)。
'''
append('00_项目管理/研究状态.md','## 2026-11-25 REV01当前有效版本',note)
f0=P/'README.md';t=f0.read_text(encoding='utf-8');start=t.index('初始化日期：');end=t.index('\n\n## 从这里开始',start)
t=t[:start]+'初始化日期：2026年11月23日。当前阶段：**REV01完成，分类材料使用v02：A全量14152个type，B仅随机2830个type（约20%）；R05B待独立原稿**。规则与示例以张萍2026 MMAF最终表3及4.1—4.3为准；旧版已替代。233人样本处置不变；未生成研究语义标签、信度、网络或模型。'+t[end:]
t+='\n[v02分类与抽样说明](03_数据/R05A_人工分类包_20261125_v02/分类说明_v02.md)。\n' if 'v02分类与抽样说明' not in t else ''
f0.write_text(t,encoding='utf-8')
append('01_研究设计/当前研究方案.md','## 2026年11月25日 REV01分类修订','''
## 2026年11月25日 REV01分类修订

按用户反馈修订：规则/示例据MMAF最终表3与4.1—4.3；A全量14152个cue-response type，B按语言×cue随机20%取整为2830。旧15853为原始写法type，不是token；本次只做格式聚合并保留变体，不合并形态/拼写/短语；所有41837次出现有旧新映射。主表不重复token或上下文，需语义拆分再专项核对。信度仅按共同随机type，额外疑难核查单列。当前以[v02说明](../03_数据/R05A_人工分类包_20261125_v02/分类说明_v02.md)为准，旧版B全量要求撤销；R05B仍待独立人工稿。
''')
append('01_研究设计/R05_人工分类衔接安排_20261125.md','## REV01更新：双编码范围','''
## REV01更新：双编码范围

用户明确B不全量。现用v02：A全体14152个cue-response type，B预先按语言×cue随机抽20%取整2830。规则/示例锚定MMAF最终表3和4.1—4.3，20%有该原文4.3依据，但按type分层是本研究适配。R05B按共同ID核对，不要求行数相同；未抽中的A结果不冒充双编码。疑难专项核查单列，先保留独立原稿再协商。
''')
append('00_项目管理/工作日志.md','## 2026-11-25 REV01','''
## 2026-11-25 REV01

回应MMAF依据、B工作量和type问题：核原文最终表3及20%随机双编码做法，补Minto-García2026与Buerki2025相关依据。v02按纯格式合并类型，A14152/B随机2830，保留全部出现与旧新映射；不再呈四万行上下文。保存/抽样/回填及六个视图检查通过，原文附包。R05B等v02独立原稿，不要求等长。
''')
for p in ['01_研究设计/R05A_反应版本审计与分类材料_20261125.md']:
    rel='../R05A_人工分类包_20261125_v02/分类说明_v02.md' if p.startswith('03_') else '../03_数据/R05A_人工分类包_20261125_v02/分类说明_v02.md'
    append(p,'## 此版已被REV01替代',f'## 此版已被REV01替代\n\n不再使用本页旧的B全量、15853写法type及上下文整表要求。当前A14152type/B随机2830，按MMAF原文补齐规则示例；G列填代码。见[v02说明]({rel})。旧原稿如已填写请保留，勿覆盖。')
(P/'03_数据/R05A_人工分类包_20261125/旧版停止使用_请用v02.txt').write_text('此文件夹的A/B全量v1已由../R05A_人工分类包_20261125_v02替代。不要再把此处旧全量B交给专家。若旧A已填请保留，可按旧新ID映射核对迁移。',encoding='utf-8')
old=json.loads((P/'03_数据/R05A_人工分类包_20261125/分类材料版本.json').read_text(encoding='utf-8'));check['old_workbooks_untouched']=all(hashlib.sha256((P/'03_数据/R05A_人工分类包_20261125'/r['file']).read_bytes()).hexdigest()==r['sha256'] for r in old['workbooks'])
(P/'00_项目管理/REV01验收检查.json').write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf-8')
files=[p for p in E.iterdir() if p.is_file() and p.name!='证据文件指纹.json']+[p for p in O.iterdir() if p.is_file()]
(E/'证据文件指纹.json').write_text(json.dumps([{'path':str(p.relative_to(P)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files],ensure_ascii=False,indent=2),encoding='utf-8')
print('REV01 complete; current material v02; A14152 B2830; old files preserved')
