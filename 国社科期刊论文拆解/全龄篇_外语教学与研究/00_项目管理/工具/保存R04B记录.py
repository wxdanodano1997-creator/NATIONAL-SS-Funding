from pathlib import Path
import csv,json
P=Path(__file__).resolve().parents[2]
def load(path):
    with (P/path).open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f);return list(r.fieldnames),list(r)
def save(path,fields,rows):
    with (P/path).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def append_text(path,marker,text):
    f=P/path;t=f.read_text(encoding='utf-8')
    if marker not in t:f.write_text(t+'\n'+text.strip()+'\n',encoding='utf-8')

f,rows=load('00_项目管理/执行队列.csv')
for r in rows:
    if r['run_id'] in ['R04','R04B']:r['status']='已完成'
child={'run_id':'R05A','stage':'数据','task':'反应版本审计与人工分类包准备','prerequisites':'R03;R04',
       'work':'从已核定来源和已授权处置生成反应长表；先核对原词形、短语及位置变化，再准备两份同版去旧标签MMAF材料和操作说明',
       'scope':'233人完整配对主样本及另存的4条汉语记录；按反应问题拆批，不跳过版本审计；不代替人工分类',
       'deliverables':'反应版本审计和改写记录；无旧分类提示的同版人工材料；MMAF操作与回传说明；必要时先交审计子批',
       'acceptance':'材料可回到原单元格，隔离及恢复决策落实；原始/分类/网络词形分开；两份材料版本一致；版本仍有重大疑点时不发包',
       'user_review_focus':'检查分类边界及上下文；材料正式交付后由用户与专家独立分类','status':'待执行'}
if not any(r['run_id']=='R05A' for r in rows):rows.insert(next(i for i,r in enumerate(rows) if r['run_id']=='R05')+1,child)
save('00_项目管理/执行队列.csv',f,rows)
state=json.loads((P/'00_项目管理/run_state.json').read_text(encoding='utf-8'))
state.update(current_run=None,last_completed='R04B',next_run='R05A',updated_on='2026-11-25',plan_version='v1.2-20261125-R04收口',completed_runs=[r['run_id'] for r in rows if r['status']=='已完成'])
state['child_runs']['R04']={'status':'已完成','children':{'R04A':'已完成','R04B':'已完成'},'note':'完成来源、授权修复/隔离及解释边界；反应版本/有效数和最终分析锁定仍属R05/R06/R07'}
state['child_runs']['R05']={'status':'待执行','children':{'R05A':'待执行'},'note':'R05B/C待独立人工结果及分歧确认，不冒充已完成'}
state['note']='R04样本审计收口；LS0001恢复本人61非空/29缺失，隔离4条英语，完整配对暂233。教师原年龄均一致。用户不要求采集年份；否认教师同批/版本概括，排除黄旭张萍及Huang-Wu引用，Cognitive Science仅背景。下一轮R05A先反应版本审计再准备分类包；未开展人工分类或正式模型。'
(P/'00_项目管理/run_state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

f,dec=load('00_项目管理/决策记录.csv')
new=[
['D021','2026-11-25','首条错配修复','LS0001恢复陈晨本人S012英语90位置，61非空/29缺失；不以最若熙的反应补缺','用户会话明确同意建议；88至60中间版本变化和S012原记录','已写恢复表与来源映射；原文件未改'],
['D022','2026-11-25','整套重复隔离','隔离LS0038/0059/0132/0137四条英语；汉语与原记录保留；完整汉英配对主样本暂233','用户会话明确选择先隔离4条英语，配对暂233','已执行纳入状态；参考图成员待R07统一锁定'],
['D023','2026-11-25','教师年龄与组别','按身份回溯117名教师原年龄均一致；沿用实际30—39/40—49/50—59/60+分组及范围，不按旧标签剔除端点','原始分组与联合两语来源核定；中间分组表','年龄来源已核；不推算当前年龄'],
['D024','2026-11-25','采集年份范围','不追问或补写采集年份，不作为流程前提；程序描述仅用本篇本地证据，不能从别的样本论文代填间隔','用户明确表示该项不用管','已执行；不再列为待确认'],
['D025','2026-11-25','教师资料关系与引用','采用用户对同批/版本概括的否认；不将人数或结果相近当复用证据；黄旭—张萍与Huang—Wu不列入论文引用，Cognitive Science仅作背景','用户本轮明确纠正和引用指示','当前方案优先；历史排查记录仅内部留痕']]
for v in new:
    if not any(r['decision_id']==v[0] for r in dec):dec.append(dict(zip(f,v)))
save('00_项目管理/决策记录.csv',f,dec)
f,issues=load('00_项目管理/待办与问题.csv')
updates={'Q02':'R04B已明确用户纠正：不推断教师同批/版本；S042与B07不引用，S040背景。其余不凭人数断言精确ID重叠',
         'Q03':'R04完成来源核定及授权处置；CN237/EN233，完整配对暂233；R05继续反应版本',
         'Q04':'R04B按身份核教师117人年龄与原表全一致；旧标签越界已解释，实际60+范围61—80保留；样本表重算',
         'Q08':'R04B原词形差异5635位置已留痕；含词形/短语/内容/位置变化，R05先审计再准备材料',
         'Q14':'本地程序证据和解释限制已登记；用户不要求采集年份，不再作为待确认；不从其他样本论文代填间隔',
         'Q17':'按用户本轮纠正收口：不判教师同批/版本，不引用S042和B07；S040仅背景，停止将此当必要追问',
         'Q20':'已按用户意见恢复LS0001原英语，隔离4条英语，完整配对暂233；原记录保留，未来有可靠证据才恢复隔离',
         'Q21':'R04B用姓名桥梁及教师联合两语原ID恢复来源；弱单语匹配/无锡词性附注不再等同错配。词形细审续R05'}
for r in issues:
    if r['issue_id'] in updates:r['status']=updates[r['issue_id']]
save('00_项目管理/待办与问题.csv',f,issues)
f,feedback=load('00_项目管理/反馈处理.csv')
ff=[['F001','2026-11-25','R04B','按建议恢复首条本人的原英语并保留缺失','数据处置','LS0001恢复表；纳入清单','恢复90位置，不修改原文件','逐项重读S012一致，29缺失','已完成'],
    ['F002','2026-11-25','R04B','先隔离4条英语记录，配对主样本暂233','数据处置','纳入表；样本流向；方案','只隔离指定4条英语，保留汉语','237CN/233EN/233完整配对检查','已完成'],
    ['F003','2026-11-25','R04B','无需采集年份，该项不用管','范围调整','当前方案；待办与状态','不再追问或设为门槛','待办及接续中已移除要求','已完成'],
    ['F004','2026-11-25','R04B','不是同批资料；不引用黄旭张萍和Huang-Wu，Cognitive Science仅背景','事实纠正与引用范围','R01/R02解释；R04B说明；方案/状态','纠正当前解释，保留历史排查留痕但不作论文证据','当前优先说明和引用政策已保存','已完成']]
for v in ff:
    if not any(r['feedback_id']==v[0] for r in feedback):feedback.append(dict(zip(f,v)))
save('00_项目管理/反馈处理.csv',f,feedback)

now='''
## 2026-11-25 R04B当前有效状态

R04样本审计已完成。完整汉英配对主样本暂233人；原237条汉语保留，4条英语隔离；LS0001恢复本人原英语61项非空/29项缺失。117名教师按身份核对后原年龄全部一致；工作表旧标签不能视作真实年龄上限。下一轮R05A先审计反应版本再准备分类材料，未开始人工编码或正式分析。

用户明确不要求采集年份，不再追问或设门槛；否认教师相关文献同批/版本的概括，不从相似人数、计数推断复用。黄旭—张萍及Huang—Wu不进入论文引用，Cognitive Science仅作研究背景。该说明优先于先前R01/R02/R04A中的待核复用推测；历史文件保留原核查过程。程序事实不从其他样本论文代填。

详见[来源核定与样本处置](../01_研究设计/R04B_来源核定与样本处置_20261125.md)。
'''
append_text('00_项目管理/研究状态.md','## 2026-11-25 R04B当前有效状态',now)
# Replace top-level current-state wording; historical sections remain dated evidence.
f0=P/'00_项目管理/研究状态.md';t=f0.read_text(encoding='utf-8')
t=t.replace('R04整体部分完成，下一轮R04B；R05—R29待执行。','R04整体完成，下一轮R05A；R05—R29待执行。')
t=t.replace('下一轮为R04B：追溯中间合并版本、重复与来源冲突，核定身份和年龄口径，完善采集混杂与已发表复用说明。R04A已交付样本清点和异常证据，R04父任务尚未完成。','下一轮为R05A：先审计原始反应及版本变化，再准备人工MMAF分类材料。R04来源核定与授权处置已完成；最新资料关系和引用范围见末节，早期相似性推测不再作为同批证据。')
t=t.replace('先完成R04（当前下一轮R04B），再由R05A','R04已完成，下一轮由R05A').replace('人工分类尚未启动，当前下一轮为R04B。','人工分类尚未启动，当前下一轮为R05A。')
f0.write_text(t,encoding='utf-8')
append_text('01_研究设计/当前研究方案.md','## 2026年11月25日 R04B有效更新','''
## 2026年11月25日 R04B有效更新

完整配对主样本暂233人（高二28、青年教师28，其余30、老年27）。LS0001恢复本人原英语61项非空/29项缺失；4条指定英语隔离，汉语原237条及全部原始数据保留。教师117名年龄按身份与原表全一致，使用实际30—39/40—49/50—59/60+分组，老年实际61—80。R04已完成，来源清单可用于R05；反应版本和模型/参照图成员仍待对应阶段锁定。

用户不要求采集年份，不追问或设门槛；否认教师文献同批/版本概括，黄旭—张萍及Huang—Wu不列论文参考文献，Cognitive Science仅作背景。本条覆盖前述复用猜测，不能从人数/计数相近反推。方法描述只用本篇本地程序证据，不把其他样本的间隔代填。本篇仍须回应既有网络/分类研究的理论边界，不能因引用范围调整声称首次采用这些概念。

[R04B说明](R04B_来源核定与样本处置_20261125.md)。下一轮R05A先核原词形、短语和位置变化，再交付同版无旧标签的人工材料；尚不开始人工分类。
''')
append_text('00_项目管理/工作日志.md','## 2026-11-25 R04B','''
## 2026-11-25 R04B

追溯13条补充工作簿（8个不同版本），核定来源，完成用户批准的首条恢复及4条英语隔离，暂233完整配对。教师年龄原值无改变，发现旧标签/重分组造成的误判已纠正。用户不要求采集年份，否认教师同批/版本概括并限定引用，均已更新。R04收口，下一轮R05A反应版本与材料准备；正式网络、模型、人工编码未开始。
''')
r=P/'README.md';t=r.read_text(encoding='utf-8')
start=t.index('初始化日期：');end=t.index('\n\n## 从这里开始',start)
t=t[:start]+'初始化日期：2026年11月23日。当前阶段：**R04来源审计与已授权处置已完成，下一轮R05A反应版本审计及人工材料准备**。完整汉英配对主样本暂233人，原237条汉语保留、4条英语隔离；首条英语恢复本人原记录。未开展MMAF人工分类、正式网络或模型。最新资料关系及引用范围以研究状态末节和D025为准。'+t[end:]
t=t.replace('基础路线29个工作单元，R04已增加A/B两个子轮；R01—R03及R04A已完成，R04B待执行，R04父任务部分完成。','基础路线29个工作单元，已登记R04A/B和R05A子轮；R01—R04及R04A/B已完成，下一轮R05A。')
link='[R04B来源核定与样本处置](01_研究设计/R04B_来源核定与样本处置_20261125.md)；[R04B执行记录](00_项目管理/runs/R04B_20261125.md)。'
if link not in t:t+='\n'+link+'\n'
r.write_text(t,encoding='utf-8')
for path in ['01_研究设计/R01_期刊定位与创新边界_20261124.md','01_研究设计/R02_理论论证与中心问题_20261124.md','01_研究设计/R04A_样本审计与异常证据_20261125.md']:
    append_text(path,'## 后续有效纠正（2026-11-25 R04B）','''
## 后续有效纠正（2026-11-25 R04B）

用户本轮否认教师相关文献同批/版本的概括，黄旭—张萍及Huang—Wu不列论文引用，Cognitive Science仅作研究背景。本文中的相似性排查/待核推测不再作为同批或复用事实。R04B已授权恢复首条本人英语，隔离4条英语，完整配对暂233人；教师原年龄均一致，旧标签问题已解释。最新结论见[R04B说明](R04B_来源核定与样本处置_20261125.md)，不沿用本文阶段性状态。
''')
meta=P/'00_项目管理/项目元数据.json';m=json.loads(meta.read_text(encoding='utf-8'));m.update(sample_audit_completed=True,supplementary_source_paths_R04B=13,paired_primary_sample_provisional=233);meta.write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf-8')
print('R04 completed; next R05A; user corrections saved')
