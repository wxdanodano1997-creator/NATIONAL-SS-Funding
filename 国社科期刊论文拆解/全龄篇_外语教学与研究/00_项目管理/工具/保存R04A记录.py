from pathlib import Path
import csv,json

P=Path(__file__).resolve().parents[2]
def readcsv(path):
    with (P/path).open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f);return list(reader.fieldnames),list(reader)
def writecsv(path,fields,rows):
    with (P/path).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
fields,rows=readcsv('00_项目管理/执行队列.csv')
parent=next(r for r in rows if r['run_id']=='R04')
parent['status']='部分完成'
parent['scope']='R04A全量样本清点与异常证据；R04B追溯中间版本、核定身份及采集复用；不同时审计全部分类'
children=[
{'run_id':'R04A','stage':'数据','task':'样本全量清点与异常证据','prerequisites':'R01',
 'work':'建立暂定ID；全量核对元数据、来源候选、重复与年龄；单列弱匹配和版本差异，不冒充身份锁定',
 'scope':'一个可复核样本清点与异常证据单元；身份重建与完整采集/复用审计续入R04B',
 'deliverables':'暂定被试映射；来源匹配和配对诊断；年龄原表及报告对照；异常说明；独立核查',
 'acceptance':'237个编号与474条主表记录全量检查；候选与核定身份分开；异常可追溯；直接原单元格和独立汇总复核一致',
 'user_review_focus':'优先看跨语来源冲突、重复对及年龄口径；尚不开始人工分类','status':'已完成'},
{'run_id':'R04B','stage':'数据','task':'异常追溯、身份核定与采集复用审计','prerequisites':'R04A',
 'work':'追查中间合并版本，处理错配和重复疑点；核定各阶段连接及年龄纳入口径；完善采集程序和精确样本复用证据',
 'scope':'以R04A异常为边界继续追溯；必要时按来源拆子轮；未能解决的真实事实具体列明，不自动删除或替换',
 'deliverables':'核定或明确隔离的身份连接；样本流向与异常处置；采集混杂及已发表复用说明；R04接受标准核查',
 'acceptance':'满足R04父任务全部标准方完成R04；未解身份记录有明确处理范围；反应版本及人工分类材料可可靠衔接',
 'user_review_focus':'核定来源、保留/隔离的依据及尚需原始记录确认的事实','status':'待执行'}]
for child in children:
    if not any(r['run_id']==child['run_id'] for r in rows):rows.insert(rows.index(parent)+1+(child['run_id']=='R04B'),child)
writecsv('00_项目管理/执行队列.csv',fields,rows)

state=json.loads((P/'00_项目管理/run_state.json').read_text(encoding='utf-8'))
state.update(plan_version='v1.1-20261125-R04拆轮',updated_on='2026-11-25',current_run=None,
             last_completed='R04A',next_run='R04B',
             note='R04A样本清点和异常证据完成，R04父任务部分完成。发现LS0001跨语来源冲突、两对英语整套重复、年龄口径及来源弱匹配，下一轮R04B先追溯本地中间表再核定身份/采集/复用。R05A分类包尚未启动；不把暂定映射当分析锁定版。')
state['completed_runs']=[r['run_id'] for r in rows if r['status']=='已完成']
state['child_runs']['R04']={'status':'部分完成','children':{'R04A':'已完成','R04B':'待执行'},'reason':'身份来源冲突、整套重复及版本差异需额外追溯，保留R04原接受标准'}
(P/'00_项目管理/run_state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

f,issues=readcsv('00_项目管理/待办与问题.csv')
status={
'Q02':'R01对照已形成；R04A确认相关样本批次及重复/错配疑点，精确ID复用续入R04B',
'Q03':'R04A完成237编号清点与候选来源；首条跨语冲突、重复及弱匹配尚待R04B，未锁定',
'Q04':'R04A原表13年龄越界、8组中7组均值不符表4.1；保留原值，具体口径待R04B',
'Q14':'R04A初核纸笔/线上、7日标签/两周/6个月及顺序混杂；完整程序与时间戳续入R04B',
'Q17':'R04A未完成预印本版本与个体ID关系核对；续入R04B，不作为独立复制证据'}
for r in issues:
    if r['issue_id'] in status:r['status']=status[r['issue_id']]
new=[
{'issue_id':'Q20','category':'配对与重复','question':'追溯LS0001两语来源冲突、LS0038/0059及LS0132/0137整套英语重复；不自动替换或按整行去重','timing':'R04B；R05A前','status':'R04A直接单元格证据已保存；待查本地中间版本和最早记录'},
{'issue_id':'Q21','category':'版本连接','question':'核定12条S018至旧来源弱匹配、教师原表回溯弱匹配及4条最终英语歧义；附词性反应不能当错配','timing':'R04B；R05A前','status':'候选和差异已单列，暂定映射未作为分析锁定版'}]
for r in new:
    if not any(a['issue_id']==r['issue_id'] for a in issues):issues.append(r)
writecsv('00_项目管理/待办与问题.csv',f,issues)

f,decisions=readcsv('00_项目管理/决策记录.csv')
vals=['D020','2026-11-25','R04拆轮与数据状态','R04A交付样本清点及异常证据，R04B追溯身份和采集复用；父任务未完成前不发人工分类包；保留原记录，不据重复或组标签自动剔除、改龄、换反应','R04A全量内容核对和直接原单元格复核发现来源冲突、重复与年龄口径差异','审计完成不等于数据通过；三篇问题与方法方向不变']
if not any(r[f[0]]=='D020' for r in decisions):decisions.append(dict(zip(f,vals)))
writecsv('00_项目管理/决策记录.csv',f,decisions)

readme=P/'README.md';t=readme.read_text(encoding='utf-8')
old='初始化日期：2026年11月23日。当前阶段：**R03方法原文复核与工作规格已完成，下一轮为R04样本与采集审计**。截至2026年11月25日未开展研究数据的正式统计分析；R03仅核对规格小例，目录中的样本信息和问题清单继承既有资料核对记录；不代表已完成本篇的数据审计。'
new='初始化日期：2026年11月23日。当前阶段：**R04A样本清点与异常证据已完成，下一轮R04B追溯身份、采集与复用；R04整体部分完成**。已开展原表样本审计及年龄描述统计，未开展本篇正式模型或研究网络分析。发现跨语来源冲突、整套重复及年龄口径差异，暂定映射尚未锁定，人工分类包未交付。'
if old in t:t=t.replace(old,new)
t=t.replace('基础路线29个工作单元，复杂任务按容量拆子轮；R01—R03已完成，其余待执行。','基础路线29个工作单元，R04已增加A/B两个子轮；R01—R03及R04A已完成，R04B待执行，R04父任务部分完成。')
link='[R04A样本审计与异常证据](01_研究设计/R04A_样本审计与异常证据_20261125.md)；[R04A执行记录](00_项目管理/runs/R04A_20261125.md)。'
if link not in t:t+='\n'+link+'\n'
readme.write_text(t,encoding='utf-8')

statusfile=P/'00_项目管理/研究状态.md';t=statusfile.read_text(encoding='utf-8')
t=t.replace('R01—R03已完成；R04—R29待执行，未开始本篇正式清洗、网络计算或模型分析。','R01—R03及R04A已完成；R04整体部分完成，下一轮R04B；R05—R29待执行。已做原表清点与年龄重算，未开始正式清洗、研究网络计算或模型分析。')
t=t.replace('样本人数、分类框架与既有数据问题继承前期核对，不在本次重新宣称为全量审计完成。','R04A新增全量编号、元数据、内容来源候选、重复及年龄审计；发现来源冲突等未解项，未宣称身份全核定或数据全锁定。')
t=t.replace('下一轮为R04“样本与采集审计”：核对ID、汉英配对、真实年龄、样本复用及采集混杂。','下一轮为R04B：追溯中间合并版本、重复与来源冲突，核定身份和年龄口径，完善采集混杂与已发表复用说明。R04A已交付样本清点和异常证据，R04父任务尚未完成。')
t=t.replace('先做R04，再由R05A准备并交付同版分类材料；','先完成R04（当前下一轮R04B），再由R05A准备并交付同版分类材料；').replace('当前下一轮仍是R04。','人工分类尚未启动，当前下一轮为R04B。')
extra='''
## R04A样本审计结论

237个编号在汉英主表中唯一，组别与年龄字段对应；内容回溯发现LS0001两语来源冲突、两对整套英语重复，以及不能唯一连接的来源记录。大学生批次初核湖师大39＋无锡21，旧合并表采用湖师大第一次测试；苏大99人英语元数据不得按行接入。原教师表13人年龄超出工作表标签；现有8组中7组平均年龄与结项表4.1不同。均未静默修正、删除或替换。

详见[样本审计与异常证据](../01_研究设计/R04A_样本审计与异常证据_20261125.md)。R04A完成的是可复核的清点与异常证据单元；R04B负责追溯和核定，原R04接受标准不变。暂定被试映射不能当作分析锁定版，R05A分类材料待R04核定后准备。
'''
if '## R04A样本审计结论' not in t:t+='\n'+extra
statusfile.write_text(t,encoding='utf-8')

plan=P/'01_研究设计/当前研究方案.md';t=plan.read_text(encoding='utf-8')
extra='''
## 2026年11月25日 R04A数据可用性补充

已建立237个暂定审计ID并全量核对主表；源文件内容仍存在跨语身份冲突、整套重复及年龄口径差异。详见[R04A审计](R04A_样本审计与异常证据_20261125.md)。八组237人是当前文件框架，尚非身份核定后的最终分析样本；不根据异常自动减样本、改龄或替换反应。R04拆A/B，下一轮先追溯本地中间表并核定来源及采集复用，完成R04后再准备R05A人工分类包。
'''
if '## 2026年11月25日 R04A数据可用性补充' not in t:t+='\n'+extra
plan.write_text(t,encoding='utf-8')

log=P/'00_项目管理/工作日志.md';t=log.read_text(encoding='utf-8')
entry='''
## 2026-11-25 R04A

完成样本全量清点与异常证据，执行全量候选内容连接及原单元格/求和公式复核。原资料43份指纹不变。发现首条跨语来源冲突、两对英语重复、原教师年龄13条越界及7组平均年龄不符报告。将R04拆A/B，父任务部分完成；下一轮R04B先追溯中间版本、核定身份及采集复用，不跳到分类。交付R04A说明、暂定映射、来源与年龄表及检查记录；未运行正式模型/研究网络。
'''
if '## 2026-11-25 R04A' not in t:t+='\n'+entry
log.write_text(t,encoding='utf-8')
print('R04A status saved; R04 remains partial; next R04B')
