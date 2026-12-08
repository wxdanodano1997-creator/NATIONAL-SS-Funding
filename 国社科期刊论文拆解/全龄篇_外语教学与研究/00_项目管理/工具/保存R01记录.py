"""Save R01 evidence tables and workflow handoff. No original data are edited."""
from pathlib import Path
import csv
import hashlib
import json

P = Path(__file__).resolve().parents[2]
B = P / '02_资料索引/R01_20261124'
DATE = '2026-11-24'

# One-time capture: never rewind a later run or duplicate log entries.
if 'R01' in json.loads((P/'00_项目管理/run_state.json').read_text(encoding='utf-8'))['completed_runs']:
    raise SystemExit('R01 is already recorded. Edit specific artifacts instead of replaying this capture.')

def table(path, fields, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

papers = [
    dict(id='J01', citation='陈士法、周越、彭玉乐、刘洁、Brent Wolter（2024）', title='中国学习者英语二语心理词汇网络结构研究', issue='56(2):239–250', doi='', url='https://wjyy.publish.founderss.cn/zh/article/67477737/?viewType=HTML', level='全文关键章节核对', locator='公开PDF/network.pdf；§2.2–2.3，PDF第3页；§3.2.3，PDF第7–9页；讨论与结语；第3、7、8页另做视觉检查', verified='英语二语高低水平与英语母语组；40个正式刺激；网络宏中观参数及微观反应类型', implication='类型与网络结合已有同刊先例；不能声称首次组合；本篇需依靠统一年龄问题、被试内汉英和个体参照位置', limit='未核实DOI；不因刊发即认可全部网络推断或加工速度解释'),
    dict(id='J02', citation='谢枝龙、王玮（2025）', title='认知控制的不同成分对二语写作表现的影响', issue='57(3):427–438', doi='10.19923/j.cnki.fltr.2025.03.005', url='https://www.hssonline.cn/zh/article/doi/10.19923/j.cnki.fltr.2025.03.005/', level='官方原始摘要', locator='原始网页/cognitive_2025_records.json；inforData.summary', verified='60名汉英双语者；四项认知任务和一项写作任务；成分效果有别', implication='多指标应区分理论作用；保留选择性与不显著发现', limit='未取得全文；不据摘要照搬逐步回归或评定完整模型质量'),
    dict(id='J03', citation='汤恩泽、丁红卫、樊心然（2025）', title='情绪效价和二语水平对自然阅读情境中情绪负载词加工的影响：来自眼动的证据', issue='57(4):546–558', doi='10.19923/j.cnki.fltr.2025.04.005', url='https://wjyy.publish.founderss.cn/zh/article/doi/10.19923/j.cnki.fltr.2025.04.005/', level='官方原始摘要', locator='原始网页/emotion_2025_records.json；inforData.summary', verified='中国英语学习者；自然阅读眼动；不同效价与水平呈条件性模式', implication='指标需由理论解释对象串联；不照搬加工阶段术语到网络位置', limit='未取得全文；样本数、清洗与完整统计方法未核实'),
    dict(id='J04', citation='安颖（2025）', title='英语二语口语动态系统的复杂机制研究——基于词汇与句法耦合发展模型', issue='57(4):571–583', doi='10.19923/j.cnki.fltr.2025.04.007', url='https://wjyy.publish.founderss.cn/zh/article/doi/10.19923/j.cnki.fltr.2025.04.007/', level='官方原始摘要', locator='原始网页/dynamic_2025_records.json；inforData.summary', verified='两年；960个历时观测点；实验与模型互证', implication='两个维度不自动构成耦合机制；本篇横断面不能沿用纵向动态解释', limit='960是观测点非已核实被试数；未取得全文或复核其模型'),
    dict(id='J05', citation='张萍（2026）', title='英语“动–宾–方位”构式加工中的频率和形义或然性效应研究', issue='58(5):704–717', doi='10.19923/j.cnki.fltr.2026.05.009', url='https://wjyy.publish.founderss.cn/zh/article/doi/10.19923/j.cnki.fltr.2026.05.009/', level='官方原始摘要', locator='原始网页/construction_2026_records.json；inforData.summary', verified='50名高水平学习者；160条VOL材料；短语决策；明确频率假设', implication='问题集中仍可具有理论价值；条件性结果可服务理论边界', limit='未取得全文；不能把同基金推成相同237人数据'),
]
table(B/'代表论文核对.csv', list(papers[0])+['accessed'], [dict(x, accessed=DATE) for x in papers])

overlap = [
    dict(id='O01', source='S041', citation='Zhang & Wang（2026），Journal of Child Language', scope='初高中各44人，共88人；汉英；30对刺激、每词三反应', old_question='青少年双语词汇网络的组间与语言差异', old_method='年龄×语言群体反应网络；排除单人独特反应；BFS固定200节点子图', evidence='原文§2.1、§2.3–2.4；历史提取文本可检索44、idiosyncratic、200 nodes', overlap='本篇初高中基线各30人；高度相关资料，具体ID重叠及筛选差异未审计', cannot_claim='首次初高中汉英词汇网络比较；新采集了这部分资料', potential_new='统一少年—大学—教师问题；共同图的个人位置；细化关系证据', required='R04核对88与60的ID及纳入；披露复用；不复用原文主图表作本篇新结果', status='原文关键章节核对；个体身份重叠待审计', url='https://doi.org/10.1017/S0305000926100695'),
    dict(id='O02', source='S040', citation='Zhang & Wang（2026），Cognitive Science 50:e70205', scope='四个教师组，共117人；汉英；原文年龄上限70', old_question='双语老化网络与L1/L2不对称；丰富化解释', old_method='年龄组群体网络；BFS1000节点、每网络100次', evidence='原文摘要、引言、§2.1、网络构建与BFS部分、讨论；可检索117、100 replicates、enrichment', overlap='与本篇教师四组人数一致；原始表年龄上限口径冲突尚待R04核对', cannot_claim='首次双语老化网络研究；首次用丰富化解释；首次引入Jeong与Hills文献', potential_new='估计对象转为个人反应位置，并与关系维度构成统一年龄问题', required='核对真实年龄；说明共享参照依赖和推断改变；不把换算法自动算作理论创新', status='原文关键章节核对；ID及年龄冲突待审计', url='https://doi.org/10.1111/cogs.70205'),
    dict(id='O03', source='S042', citation='黄旭、张萍（2025），外国语言文学，2025(6):3–15', scope='中年30人、老年27人；汉英', old_question='中老年联想反应类型共性及差异', old_method='联想反应大类与细类；年龄及语言比较', evidence='原文摘要、§2.1–2.3与分类结果；PDF第1、3页可定位样本及程序', overlap='名义组别与人数同本篇中年和老年；具体ID待R04', cannot_claim='首次中老年汉英反应类型比较', potential_new='统一年龄框架下有理论选择的MMAF细类及个体拓扑证据', required='引用旧类型结果；避免仅扩大年龄范围而重复同一故事', status='原文关键章节核对；精确ID重叠未审计', url='本地S042'),
    dict(id='O04', source='S039', citation='张萍（2026），世界汉语教学，MMAF框架论文', scope='青年英语40人、青年汉语39人；中年30人、老年27人', old_question='构建共用分类框架并验证跨语言、跨年龄适用性', old_method='MMAF三级细分类；既有常模数据验证；抽样双编码信度', evidence='§4.3；PDF第8–9页，印刷页108–109；第8页已视觉核对', overlap='教师组名义人数相同，青年来源与本篇大学组是否同个体未核实', cannot_claim='新建MMAF；首次跨年龄使用MMAF；本篇编码信度κ=.895', potential_new='从框架适用性转向明确的年龄组织理论检验', required='R03复核框架；R04查来源；R05另核本篇编码信度', status='原文相关章节核对；不是本篇全量分类审计', url='https://doi.org/10.13724/j.cnki.ctiw.2026.01.005'),
    dict(id='O05', source='外部待核', citation='Huang & Liu（2026），Lingua，Concreteness shapes the bilingual aging lexicon', scope='此前记录为青年—老年教师资料；本轮未独立证实样本数', old_question='具体性与双语年龄联想', old_method='待获取原文后确认', evidence='既有索引的出版页面；本轮打开返回403，无本地PDF', overlap='潜在教师资料重叠；未审计', cannot_claim='已完成该文全文对照；具体样本完全相同或独立', potential_new='本篇不以具体性为主问题；不能据未取得的全文论证全球空缺', required='R02补查题录/摘要；有全文后完善方法与样本边界', status='访问受限；本轮不作全文结论', url='https://www.sciencedirect.com/science/article/abs/pii/S0024384126001610'),
    dict(id='O06', source='J01', citation='陈士法等（2024），外语教学与研究56(2):239–250', scope='外部研究；二语高低水平与英语母语组', old_question='英语二语心理词汇网络多层面结构', old_method='网络宏中观参数、微观语义/非语义及横纵组合分析', evidence='§2.2–2.3；§3.2.3；PDF第3、7–9页', overlap='无本项目数据复用证据；属于研究问题和分析组合的近邻', cannot_claim='首次结合网络结构与联想反应类型', potential_new='同一人的汉英年龄模式；MMAF细分；共同图中个人位置', required='引言直接回应这一同刊先例；不把对方母语组误写成同人汉语任务', status='完整PDF可用；关键方法和结果核对', url=papers[0]['url']),
]
table(B/'既有发表重叠对照.csv', list(overlap[0]), overlap)

sources = []
for filename in ['获取记录.json','补充获取记录.json']:
    for row in json.loads((B/filename).read_text(encoding='utf-8')):
        key=row['key']
        status='已保存原始页面'
        reading='导航/目录；不代表整期论文全文已读'
        if key.startswith('guide'):
            status='跳转动态页面，未取得指南正文'
            reading='仅记录重定向与入口；不支持字数和排版细则'
        elif key=='notice_2025_6':reading='官方稿约原始摘要第1节收稿范围；不是完整全文'
        elif key in ['cognitive_2025','dynamic_2025','construction_2026','emotion_2025']:reading='inforData.summary官方原始摘要；不使用AI解读'
        elif key=='network_2024':reading='官方摘要及公开PDF关键方法、结果、讨论'
        sources.append(dict(id=key,url=row['url'],accessed=DATE,status=status,reading=reading,local='原始网页/'+key+'.html',sha256=row.get('sha256',''),limit='定向取样；不声称全刊穷尽检索'))
for row in papers:
    sources.append(dict(id=row['id'],url=row['url'],accessed=DATE,status=row['level'],reading=row['locator'],local='代表论文核对.csv',sha256='',limit=row['limit']))
sources.append(dict(id='Lingua_access',url=overlap[4]['url'],accessed=DATE,status='网页工具403',reading='未取得全文或新的摘要',local='既有发表重叠对照.csv',sha256='',limit='本轮不将旧线索升级为全文证据'))
table(B/'来源与阅读记录.csv',list(sources[0]),sources)

searches=[
    ['目标期刊稿约与投稿指南','外语教学与研究 官网 投稿指南 本刊稿约','优先官方期刊/出版平台；排除其他期刊同名投稿说明','找到2025年第6期官方稿约摘要与官网导航；完整指南动态正文未取得'],
    ['近邻研究','外语教学与研究 心理词汇 网络 词汇联想','最直接近邻优先，不受近一年硬截断','陈士法等2024取得公开PDF，确认类型与网络并用'],
    ['近期实证取样','外语教学与研究 2025 2026 认知 词汇 加工 动态','2025—2026相关实证；官方摘要可辨研究对象与设计','另选4篇；非穷尽检索，不估计录用偏好或占比'],
    ['既有发表复用','本地S039—S042的样本、材料、方法、讨论','优先直接重叠成果正文，区别问题重叠与同个体重叠','回查关键章节；精确ID重叠留R04'],
    ['反向排除误匹配','CELEA 8000—9000字；出版社投稿说明；第三方转载','必须是目标期刊官方且可核验，不以搜索摘要代替规范','其他期刊或图书稿件要求不采用；第三方字数不写成正式要求'],
]
table(B/'检索策略与边界.csv',['purpose','query_or_path','selection_rule','result'],[dict(zip(['purpose','query_or_path','selection_rule','result'],r)) for r in searches])

# Pin downloaded evidence without changing the 43 original source fingerprints.
manifest=[]
for f in sorted(B.rglob('*')):
    if f.is_file() and f.suffix in {'.html','.pdf','.json'} and f.name!='证据文件指纹.json':
        manifest.append(dict(path=str(f.relative_to(B)),bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
(B/'证据文件指纹.json').write_text(json.dumps({'registered_on':DATE,'scope':'R01 downloaded and extracted evidence files only','files':manifest},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

queue=P/'00_项目管理/执行队列.csv'
with queue.open(encoding='utf-8-sig',newline='') as f: reader=csv.DictReader(f); fields=reader.fieldnames; rows=list(reader)
for r in rows:
    if r['run_id']=='R01':r['status']='已完成'
table(queue,fields,rows)
state=json.loads((P/'00_项目管理/run_state.json').read_text(encoding='utf-8'))
state.update(updated_on=DATE,current_run=None,last_completed='R01',next_run='R02',completed_runs=['R01'],note='R01定位及创新边界完成；详细排版条款未取得现行官方正文，留写作前补查及R28终核；尚未开展正式数据分析。')
(P/'00_项目管理/run_state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

readme=P/'README.md'
s=readme.read_text(encoding='utf-8').replace('当前阶段：**初始化与分轮流程已建立，下一轮为R01期刊定位与创新边界**','当前阶段：**R01期刊定位与创新边界已完成，下一轮为R02理论论证与核心文献**').replace('本次未开展新的统计分析','截至2026年11月24日未开展新的统计分析').replace('当前均待执行。','R01已完成，其余待执行。')
s+='\n## 最新交付\n\n[R01期刊定位与创新边界](01_研究设计/R01_期刊定位与创新边界_20261124.md)；[本轮执行与检查记录](00_项目管理/runs/R01_20261124.md)。\n'
readme.write_text(s,encoding='utf-8')

status=P/'00_项目管理/研究状态.md'
s=status.read_text(encoding='utf-8').replace('更新日期：2026年11月23日。','更新日期：2026年11月24日。').replace('R01—R29均未执行，未开始本篇正式清洗、网络计算或模型分析。','R01已完成；R02—R29待执行，未开始本篇正式清洗、网络计算或模型分析。').replace('下一轮为R01“期刊定位与创新边界”：核对目标期刊现行要求及代表性文章，对照既有发表，形成贡献边界。','下一轮为R02“理论论证与核心文献”：论证关系构成与拓扑嵌入的必要区别，并形成可检验的年龄与语言预期。R01已核对官方收稿范围、5篇同刊代表研究及直接重叠成果；完整排版细则仍待补查。')
s+='\n## R01定位结论\n\n同刊已存在类型与网络并用的研究，MMAF原文也已验证跨年龄适用性，成人网络论文已讨论语言不对称与丰富化。上述内容不能直接包装为新意。建议以统一汉英年龄框架中关系构成与个体拓扑嵌入的不同年龄模式为中心；属于待R02论证的建议，未增加第三个主问题或预设发现。详见[本轮备忘](../01_研究设计/R01_期刊定位与创新边界_20261124.md)。\n'
status.write_text(s,encoding='utf-8')

plan=P/'01_研究设计/当前研究方案.md'
with plan.open('a',encoding='utf-8') as f:f.write('\n## 2026年11月24日 R01定位补充\n\n期刊定位与创新边界核查见[R01备忘](R01_期刊定位与创新边界_20261124.md)。两个主问题和现题暂不改变。中心论证建议从“全龄＋方法升级”推进为“统一双语年龄框架中关系构成与个体拓扑嵌入的年龄模式”；该建议交R02进行理论检验，不是已确认的分离效应。既有发表的精确样本重叠、MMAF编码信度和共同图推断条件仍待对应轮次审计。\n')

guide=P/'07_投稿与排版/要求核对清单.md'
guide.write_text('''# 投稿与排版要求核对清单

更新：2026-11-24，R01。目标期刊：《外语教学与研究》。

| 项目 | 核对状态 | 官方来源与后续处理 |
| --- | --- | --- |
| 收稿范围 | 已核对2025年第6期《本刊稿约》的公开摘要第1节，非完整全文 | [官方稿约](https://www.hssonline.cn/zh/article/139399405/)，访问2026-11-24；支持理论性语言研究及第二语言习得实证 |
| 在线投稿入口 | 已核对官网导航所列链接；未登录 | [官网](https://www.hssonline.cn/WJYY/zh/home/)；导航链接指向 https://journals.hssonline.cn/ |
| 投稿指南全文 | 未取得正文 | 官网导航有“投稿指南”；本轮访问转向动态页面，不将其视为已读指南 |
| 篇幅、摘要字数、关键词 | 未核实 | 不采用第三方转载数字作为硬规范；写作前补查，R28再核 |
| 匿名、作者与基金信息、文件格式 | 未核实 | 写作前补查；R28形成匿名版与信息文件要求映射 |
| 引文、参考文献、表图、附录 | 未核实完整细则 | 写作保留可追溯书目与可编辑表图；R28按现行官方规范统一 |
| 数据复用、伦理及附件要求 | 未核实目标期刊专门条款 | 主动准确披露复用是本研究安排，不冒称期刊已核实的具体规定；投稿前查专门要求 |

本轮是定位核查，不能表述为现行投稿规范全部确认。公开页面及失败/跳转情况见[来源记录](../02_资料索引/R01_20261124/来源与阅读记录.csv)。

正式写作前继续获取指南全文；R28排版时再次核对官方来源、访问日期和适用版本。投稿前检查数值、表图、引文、匿名信息、Word/PDF全部页面及文件版本。当前不创建投稿账户或提交稿件。
''',encoding='utf-8')

dec=P/'00_项目管理/决策记录.csv'
with dec.open(encoding='utf-8-sig',newline='') as f:reader=csv.DictReader(f);fields=reader.fieldnames;rows=list(reader)
assert len(fields)==6
values=['D013',DATE,'创新论证边界','不以类型加网络、MMAF跨年龄应用或网络丰富化直接声称新意；中心论证交R02展开','R01同刊原文及S039—S042关键章节核查','已核查边界；理论提案待论证']
if not any(r[fields[0]]=='D013' for r in rows):rows.append(dict(zip(fields,values)))
table(dec,fields,rows)

issues=P/'00_项目管理/待办与问题.csv'
with issues.open(encoding='utf-8-sig',newline='') as f:reader=csv.DictReader(f);fields=reader.fieldnames;rows=list(reader)
for r in rows:
    if r['issue_id']=='Q02':r['status']='R01对照已形成；精确ID复用范围待R04'
table(issues,fields,rows)

with (P/'02_资料索引/方法文献与既有成果.md').open('a',encoding='utf-8') as f:f.write('\n## R01证据更新（2026-11-24）\n\n已回看S039—S042的直接相关章节；MMAF原文§4.3已包含跨语言和年龄验证，原文κ=.895不能直接用于本篇。已取得陈士法等（2024）公开PDF并核对其类型与网络并用；这是必须回应的同刊先例。另核对4篇2025—2026官方原始摘要，未声称取得这些文章全文。详细[代表研究](R01_20261124/代表论文核对.csv)、[重叠对照](R01_20261124/既有发表重叠对照.csv)及[证据阅读记录](R01_20261124/来源与阅读记录.csv)已保存。既有来源指纹登记不等于全文审计，未改动43项原始来源状态。\n')
with (P/'00_项目管理/工作日志.md').open('a',encoding='utf-8') as f:f.write('\n## 2026年11月24日 R01期刊定位与创新边界\n\n- 核对官方收稿范围、官网导航投稿入口；完整投稿指南动态正文未取得，未采用第三方字数作为现行硬要求。\n- 取样5篇同刊代表研究：2024年最直接词汇网络先例1篇（关键章节全文核对），2025—2026年实证4篇（官方原始摘要）。\n- 回查S039—S042的样本、方法和相关讨论，形成6行重叠对照；其中Lingua线索访问受限，明确不作全文结论。\n- 形成期刊定位、不可再用的创新说法、中心问题建议及另两篇边界；未新增数据分析、未宣称已证明维度分离。\n- 原始材料只读，新网页/PDF及指纹单独归档。实际检查结果见R01运行报告和R01验收检查.json。\n- R01交付后下一轮为R02理论论证与核心文献；本轮不提前展开正式统计或完整理论综述。\n')
print(json.dumps({'tables':len(papers),'overlap_rows':len(overlap),'web_records':len(sources),'state':'R01 completed; R02 next'},ensure_ascii=True))
