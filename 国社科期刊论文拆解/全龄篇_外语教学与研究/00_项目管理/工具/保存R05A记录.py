from pathlib import Path
import csv,json,hashlib
P=Path(__file__).resolve().parents[2]
assert json.loads((P/'00_项目管理/R05A验收检查.json').read_text(encoding='utf-8'))['all_rating_cells_empty']
assert all((P/f'02_资料索引/R05A_20261125/{s}_预览.png').exists() for s in ['词对分类','上下文','填写说明','类别字典'])
auditfile=P/'03_数据/R05A_反应版本审计_20261125/审计检查.json'
audit=json.loads(auditfile.read_text(encoding='utf-8'));audit['coding_pack_released']=True;auditfile.write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
checkfile=P/'00_项目管理/R05A验收检查.json';check=json.loads(checkfile.read_text(encoding='utf-8'));check['four_sheet_previews_visually_reviewed']=True;check['frozen_header_and_ID_columns_confirmed_in_saved_XML']=True;checkfile.write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf-8')
export_record={'builder':'04_分析/scripts/R05A_生成分类工作簿.mjs','runtime_bundle':'26.1123.11515','node_flags':['--max-old-space-size=8192'],
               'sheets_visually_checked':['词对分类 A1:H12','上下文 A1:I10','填写说明 A1:B8','类别字典 A1:F9'],
               'same_initial_workbooks_no_second_render_needed':True,'saved_panes':{'词对分类':{'xSplit':3,'ySplit':1},'上下文':{'xSplit':2,'ySplit':1}},
               'final_files_passed_readback':True,'first_default_heap_export_failed_without_output_then_successfully_retried':True}
(P/'02_资料索引/R05A_20261125/导出与视觉检查.json').write_text(json.dumps(export_record,ensure_ascii=False,indent=2),encoding='utf-8')
def load(path):
    with (P/path).open(encoding='utf-8-sig',newline='') as f:r=csv.DictReader(f);return list(r.fieldnames),list(r)
def save(path,fields,rows):
    with (P/path).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def append(path,marker,text):
    f=P/path;t=f.read_text(encoding='utf-8')
    if marker not in t:f.write_text(t+'\n'+text.strip()+'\n',encoding='utf-8')
f,q=load('00_项目管理/执行队列.csv')
for r in q:
    if r['run_id']=='R05A':r['status']='已完成'
    if r['run_id']=='R05':r['status']='部分完成'
children=[
{'run_id':'R05B','stage':'数据','task':'独立人工稿核对与协商前一致性','prerequisites':'R05A',
 'work':'收到用户及专家两份未协商原稿后，核对不可变字段、漏填、代码、非作答与上下文拆分；再计算适当层级一致性并整理分歧',
 'scope':'以本次15853词对及必要上下文为判断单位；分批稿只核已提交部分，不将未填当类别；无原稿不计算信度',
 'deliverables':'两份独立原稿留存；回传核查；协商前一致性；可追溯分歧表',
 'acceptance':'两份独立结果到位；原始判断保留；单位、分母及上下文对应明确；不以回填出现数冒充独立判断数',
 'user_review_focus':'独立完成并回传，不先互看或协商；分歧表形成后再共同确认','status':'待人工输入'},
{'run_id':'R05C','stage':'数据','task':'人工分歧确认后的分类终核','prerequisites':'R05B',
 'work':'收到人工分歧确认后合并，保留独立判断与最终判断，核对最终有效性和层级映射及出现回填',
 'scope':'完整分类闭环；不因收到一份稿或一致性完成而跳过分歧确认',
 'deliverables':'最终分类映射；最终分母与缺失/非作答记录；分类审计',
 'acceptance':'必要人工确认到位；全部分类来源可追溯；主键及回填守恒；R05全部接受标准通过后才完成父任务',
 'user_review_focus':'确认具体分歧和边界；不承担连接、统计或数据整理','status':'待执行'}]
for r in children:
    if not any(x['run_id']==r['run_id'] for x in q):q.insert(next(i for i,x in enumerate(q) if x['run_id']=='R05A')+1+(r['run_id']=='R05C'),r)
save('00_项目管理/执行队列.csv',f,q)
st=json.loads((P/'00_项目管理/run_state.json').read_text(encoding='utf-8'))
st.update(current_run=None,last_completed='R05A',next_run='R05B',updated_on='2026-11-25',plan_version='v1.3-20261125-R05A交付',
          completed_runs=[r['run_id'] for r in q if r['status']=='已完成'])
st['child_runs']['R05']={'status':'部分完成','children':{'R05A':'已完成','R05B':'待人工输入','R05C':'待执行'},'note':'两份独立人工稿是下一步必要输入；没有AI代分或捏造信度'}
st['required_inputs']=[{'for_run':'R05B','input':'用户及专家两份未协商MMAF工作簿；可先部分回传核格式','status':'pending','materials_version':'R05A-20261125-v1'}]
st['note']='R05A已交付两份同版15853词对分类材料，40914上下文及41837出现映射；用户批准按词对编码必要时拆分。主样本233、隔离4英语和恢复LS0001均落实。现在用户/专家独立编码，R05B待两份独立原稿。未计算MMAF分布、信度、正式模型或研究网络。采集年份与引用范围仍按D024/D025。'
(P/'00_项目管理/run_state.json').write_text(json.dumps(st,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
f,d=load('00_项目管理/决策记录.csv')
new=[['D026','2026-11-25','人工编码单位','按语言＋刺激词＋原始反应词对独立编码，必要时按完整三反应上下文和位置拆分；保留所有出现回填映射，不提前词形还原','用户本轮明确选择词对编码、必要时按上下文拆分','已交付15853词对/40914上下文；人工判断尚未返回'],
     ['D027','2026-11-25','分类材料词形版本','采用核定原始记录与首条授权恢复，不迁入旧表词元化、短语截取或顺序变化；1,888个直接引用公式的两套缓存逐项相符，材料固定为值','R05A原始单元格/外部缓存及无锡原表转置核查','版本已交付；非作答和语义标签待人工，不自动判OTH或删除']]
for v in new:
    if not any(r['decision_id']==v[0] for r in d):d.append(dict(zip(f,v)))
save('00_项目管理/决策记录.csv',f,d)
f,feedback=load('00_项目管理/反馈处理.csv');v=['F005','2026-11-25','R05A','按词对编码，必要时按上下文拆分','编码单位决定','分类材料；出现映射；一致性单位','生成15853词对和全部上下文，保留41837出现映射','逐出现回填及两份文件空白编码检查','已完成']
if not any(r['feedback_id']=='F005' for r in feedback):feedback.append(dict(zip(f,v)))
save('00_项目管理/反馈处理.csv',f,feedback)
f,issues=load('00_项目管理/待办与问题.csv')
updates={'Q05':'R05A已交付16类字典及两份独立分类材料；R05B等待用户和专家原稿，未借用框架κ',
         'Q06':'R05A原表初核主样本缺失占位103、候选作答41837；斜线/无/转写疑点保留供人工，最终有效数未锁',
         'Q08':'R05A已按原词形/短语/位置生成分类材料，1,888公式缓存完整相符；网络词形仍待R06',
         'Q21':'来源和反应版本已核，原试次顺序保留；已授权处置全部落实。R05B核人工回传和必要上下文拆分'}
for r in issues:
    if r['issue_id'] in updates:r['status']=updates[r['issue_id']]
save('00_项目管理/待办与问题.csv',f,issues)

update='''
## 2026-11-25 R05A当前有效状态

R05A已交付同版A/B人工分类工作簿。按用户选择，以15853个原始词对为基本编码单位，必要时在40914个上下文中拆分；41837个候选作答出现全部保留映射。主样本233人，原缺失占位103；非作答疑点未自动删去，最终有效数待人工与R06。1,888个外部直接引用的两套缓存逐项一致，分类表已固定为值，不含外部链接。

现在可以由用户和专家独立分类，勿先互看或协商。下一轮R05B需要两份未协商原稿；可先部分回传核填写格式。没有人工结果时不计算信度或虚构分类。R05父任务部分完成，R06等依赖最终分类的工作仍未就绪。最新引用及采集年份范围继续按D024/D025。

[分类与回传说明](../03_数据/R05A_人工分类包_20261125/开始分类与回传说明.md)；[审计与材料说明](../01_研究设计/R05A_反应版本审计与分类材料_20261125.md)。
'''
append('00_项目管理/研究状态.md','## 2026-11-25 R05A当前有效状态',update)
f0=P/'00_项目管理/研究状态.md';t=f0.read_text(encoding='utf-8').replace('R04整体完成，下一轮R05A；R05—R29待执行。','R04整体完成，R05A已交付，下一轮R05B待独立人工稿；R05整体部分完成。')
t=t.replace('下一轮为R05A：先审计原始反应及版本变化，再准备人工MMAF分类材料。','R05A原始反应审计及两份同版分类材料已交付；下一轮R05B等待用户及专家独立原稿。')
t=t.replace('人工分类尚未启动，当前下一轮为R05A。','分类材料已交付，现在由用户与专家独立分类；下一轮R05B待两份独立原稿。')
f0.write_text(t,encoding='utf-8')
append('01_研究设计/当前研究方案.md','## 2026年11月25日 R05A有效更新','''
## 2026年11月25日 R05A有效更新

两份MMAF材料已交付，用户/专家独立按15853个原始词对编码，必要时按完整上下文拆分；原有41837个候选作答出现及103个源缺失占位均留映射，最终有效数未锁。短语/词形/原位置用于分类，不迁入旧表清理；1,888直接引用缓存已核，材料为值。R05B待两份独立原稿，协商前一致性按真实人工判断单位报告，不把回填次数当独立判断。详见[R05A说明](R05A_反应版本审计与分类材料_20261125.md)。
''')
f0=P/'README.md';t=f0.read_text(encoding='utf-8');start=t.index('初始化日期：');end=t.index('\n\n## 从这里开始',start)
t=t[:start]+'初始化日期：2026年11月23日。当前阶段：**R05A分类材料已交付，用户与专家现在可以独立编码；R05B等待两份未协商原稿**。15853个词对及完整上下文已准备，主样本233人。未生成研究语义标签、信度、正式网络或模型；最新资料关系与引用范围以D025为准。'+t[end:]
t=t.replace('已登记R04A/B和R05A子轮；R01—R04及R04A/B已完成，下一轮R05A。','已登记R04A/B和R05A/B/C子轮；R01—R04及R05A已完成，R05整体部分完成，下一轮R05B待人工输入。')
link='[R05A审计与分类材料](01_研究设计/R05A_反应版本审计与分类材料_20261125.md)；[人工分类与回传](03_数据/R05A_人工分类包_20261125/开始分类与回传说明.md)。'
if link not in t:t+='\n'+link+'\n'
f0.write_text(t,encoding='utf-8')
f0=P/'01_研究设计/R05_人工分类衔接安排_20261125.md';t=f0.read_text(encoding='utf-8').replace('当前仍为R03完成、下一轮R04；本安排不表示分类包或人工分类已经完成。','当前R04及R05A已完成，两份同版分类工作簿已交付；用户与专家现在独立编码。下一轮R05B待两份未协商原稿，人工分类及R05整体尚未完成。');f0.write_text(t,encoding='utf-8')
append('00_项目管理/工作日志.md','## 2026-11-25 R05A','''
## 2026-11-25 R05A

全量读取42660个原始位置，主样本41940，103源缺失占位，41837候选作答；核定公式缓存和无锡转置来源。用户选择按词对编码必要时拆分，交付两份15853词对/40914上下文工作簿，所有评分格空白；编码字典和回传说明齐备。R05A完成，R05父任务部分完成，R05B待两份独立人工原稿。未冒充人工评分或计算研究结果。
''')
files=[p for p in (P/'03_数据/R05A_反应版本审计_20261125').iterdir() if p.is_file()]+[p for p in (P/'03_数据/R05A_人工分类包_20261125').iterdir() if p.is_file()]+[p for p in (P/'02_资料索引/R05A_20261125').iterdir() if p.is_file() and p.name!='证据文件指纹.json']
manifest=[{'path':str(p.relative_to(P)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
(P/'02_资料索引/R05A_20261125/证据文件指纹.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print('R05A delivered; R05B requires two independent human originals')
