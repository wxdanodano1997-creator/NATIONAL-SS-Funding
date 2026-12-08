"""One-time capture of R02 literature and claim records. No study data are edited."""
from pathlib import Path
import csv
import hashlib
import json

P=Path(__file__).resolve().parents[2]
B=P/'02_资料索引/R02_20261124'
if (B/'文献登记.csv').exists():raise SystemExit('R02 evidence already saved; edit individual records rather than replaying this capture.')
def table(name,fields,rows):
    with (B/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

fields=['ref_id','role','authors','year','title','publication','doi','primary_url','local_source','read_scope','evidence_status','use','limit','decision']
data=[
['L01','核心精读','Jeong, D.; Hills, T. T.','2024','Age-Related Diversification and Specialization in the Mental Lexicon: Comparing Aggregate and Individual-Level Network Approaches','Cognitive Science, 48, e70008','10.1111/cogs.70008','https://doi.org/10.1111/cogs.70008','研究对象文献/2024-Jeong-Age‐Related Diversification and Spe.pdf；原索引S043','摘要、引言、§2.1、§3.2—4；PDF第1—5、15—20页；第19页视觉核对','本地原文相关章节；题录与机构开放版本检索相符','共同参照位置的解释；年龄相关的度/聚类模式；个人网络与位置的区别','不是被试内汉英比较；非本篇刺激和样本；操作细节未在R02完成复现','保留核心；R03继续方法复核'],
['L02','核心精读','Dubossarsky, H.; De Deyne, S.; Hills, T. T.','2017','Quantifying the structure of free association networks across the life span','Developmental Psychology, 53(8), 1560–1570','10.1037/dev0000347','https://warwick.ac.uk/fac/sci/psych/people/thills/thills/2017dubossarskydedeynehills.pdf','网络分析文献/2017-Dubossarsky-Quantifying the structure of1.pdf','封面、摘要、引言、样本、主要结果与讨论；PDF第1—3、6、8—9页；第6页视觉核对','本地原文相关章节；期刊题录经PubMed检索核对','年龄模式不是单一曲线；群体常模的推断边界','本地为在线优先排版含封面；页码定位用PDF页，不把内部页数当正式卷期页码；群体结果不直接迁移个体位置','保留经典先例；不照搬U形和年龄拐点'],
['L03','核心精读','Fitzpatrick, T.; Thwaites, P.','2020','Word association research and the L2 lexicon','Language Teaching, 53(3), 237–274','10.1017/S0261444820000105','https://www.cambridge.org/core/journals/language-teaching/article/abs/word-association-research-and-the-l2-lexicon/D8EF85FD456582DE61FEA17AFDA25E1A','语义分析文献/2020-LT--Fitzpatrick--WA research and the L2 l.pdf','摘要/引言；§4.1—4.3、§5.1、§5.3；PDF第14—17、19—23、27—30页；第20页视觉核对','本地综述原文相关章节；正式卷期页码以出版页为准','关系分类与网络视野；理论驱动分类；年龄/水平/语言特性混杂；任务资料与心理表征区别','综述中的他人研究仅作为综述性证据；未逐篇追溯所有原始实验；本地PDF内部页1—38不是正式刊页','保留核心；不把其2020年空缺原封不动当2026年空缺'],
['L04','核心精读','Siew, C. S. Q.; Wulff, D. U.; Beckage, N. M.; Kenett, Y. N.','2019','Cognitive Network Science: A Review of Research on Cognition through the Lens of Network Representations, Processes, and Dynamics','Complexity, 2019, Article 2108423','10.1155/2019/2108423','https://doi.org/10.1155/2019/2108423','文献综述第一章-心理词库/心理词库的网络结构/2019-Siew-Cognitive network science_ A review.pdf','摘要；§2.1、§3.5—3.6及§4.1—4.3相关段；PDF第2—3、12—15页；第12页视觉核对','本地综述原文相关章节；机构开放副本检索支持题录','关系网络的表示选择；结构与过程不可直接分离；经验相关的结构差异','不是直接检验本篇MMAF与conglomerate的实验；不能据此声称已识别加工机制','保留方法论基础；不扩展为过程模型研究'],
['B01','背景原文节选','Jiang, N.; Zhang, J.','2021','Form prominence in the L2 lexicon: Further evidence from word association','Second Language Research, 37(1), 69–90','10.1177/0267658319827053','https://journals.sagepub.com/doi/abs/10.1177/0267658319827053','语义分析文献/2021-Jiang-Form prominence in the L2 lexicon_.pdf','PDF第1—2页：摘要及引言；未精读完整方法和结果','本地原文节选；出版社摘要及正式卷期核对；在线首发2019、卷期2021','二语形式关系的候选方向；提醒二语经验不同未必带来形式反应单调下降','英语母语/非母语组比较不等于同人汉语/英语；form不等于MMAF全部NSEM','保留受限背景；后续若成为关键假设依据再补全文方法'],
['B02','上位理论节选','Baltes, P. B.','1987','Theoretical propositions of life-span developmental psychology: On the dynamics between growth and decline','Developmental Psychology, 23(5), 611–626','','https://www.imprs-life.mpg.de/25277/022_baltes_1987.pdf','本轮公开网页/B02_baltes.pdf','PDF第1、3页，印刷页611、613；摘要、引言和表1；第3页视觉核对','机构公开原文节选；DOI未填写','毕生发展多向性、历史情境与非单向成熟视角','不是词汇联想的指标理论，不能直接预测度、聚类、细类比例方向','保留理论视角；不宣称完整精读16页'],
['B03','承接R01框架依据','张萍','2026','汉英词汇联想反应分类的共用框架：MMAF的构建及可适性分析','世界汉语教学','10.13724/j.cnki.ctiw.2026.01.005','https://doi.org/10.13724/j.cnki.ctiw.2026.01.005','原索引S039','承接R01的§4.3及框架资料核对；R02不新增全篇操作复核','已发表框架；不是本轮新增精读名额','关系表征的三级测量依据','已经有跨年龄验证；本篇编码信度须另查；具体映射由R03复核','保留既有框架；不称本篇理论创新'],
['B04','近期邻近研究筛查','Fernandez-Duque, M.; Marian, V.','2026','Free flowing thought in bilinguals and monolinguals: How language experience and lexical properties influence word associations','PLOS One, 21(10), e0359889','10.1371/journal.pone.0359889','https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0359889','公开网页/B04_PLOS.xml','原始XML摘要与Methods/Measures的Forward Flow任务；未全篇精读','出版社原始XML核对；非网页生成解读','语言经验相关的联想模式；区分连续词链与固定刺激三反应任务','不是conglomerate；不能把Forward Flow公式移植给本篇三反应；不增加向量距离主指标','保留近期背景；不新增分析支线'],
['B05','近期反例筛查','Hayes, R. L.; Kan, P. F.','2025','The semantic depth of Japanese-English bilingual children','Frontiers in Language Sciences, 4, 1601352','10.3389/flang.2025.1601352','https://www.frontiersin.org/journals/language-sciences/articles/10.3389/flang.2025.1601352/full','公开网页/B05_Hayes.html','官方摘要与§5.1；未全篇方法精读','出版社原始网页核对','限制普遍横组合到纵聚合转换的表述','日英儿童2—8岁，30人；不能直接预测本篇少年—老年汉英效应；未发现转换不等于证明永无转换','保留有限反例；不推广为所有双语年龄规律'],
['B06','既有成果摘要补核','Huang, X.; Liu, P.（出版页显示Huang Xu、Liu Ping）','2026','Concreteness shapes the bilingual aging lexicon: word associations of Chinese–English younger and older adults','Lingua, 343, 104267','10.1016/j.lingua.2026.104267','https://www.sciencedirect.com/science/article/abs/pii/S0024384126001610','网页检索的出版页摘要；此前无本地全文','出版页索引摘要：57名教师，青年30、老年27；本轮未取得全文','原出版页搜索索引可读，直接打开403','补充R01中具体性成果的题录及样本边界','摘要层证据；精确ID与任务版本待审计；不改写R01历史访问状态','保留既有成果对照；不作为唯一理论依据'],
['B07','潜在版本关系线索','Huang, X.; Wu, M.（原平台署名Xu HUANG、Minhao WU）','2026','Age-Related and Cross-Linguistic Differences in Bilingual Semantic Organization: Evidence from Word Association','Research Square，v1，预印本','10.21203/rs.3.rs-9796980/v1','https://www.researchsquare.com/article/rs-9796980/v1','公开网页/B07_preprint.html','原平台题录、摘要与预印本状态；未逐节审查全文','原平台已核对；非同行评议期刊论文','与S042的中老年分类研究高度相近，需核对版本/样本关系','不能断定为同稿、同数据或独立复制；不据作者变化推断不当行为；日期索引不一致不填精确发布日期','列入R04来源/复用核查；暂不当独立证据计数'],
]
refs=[dict(zip(fields,r),accessed='2026-11-24') for r in data]
table('文献登记.csv',fields+['accessed'],refs)

cf=['claim_id','claim','kind','ref_ids','locator','support','application','limit','status']
claims=[
['C01','毕生发展允许多向性及历史情境依赖','他人理论','B02','表1；PDF第3页/印刷页613','上位理论直接支持','不把所有年龄指标排成一个成熟分数','不直接预测词汇指标方向','已核实相关原文'],
['C02','2017年联想网络年龄结果不能概括成所有指标同一U形','他人发现','L02','结果与讨论；PDF第6、8页','原始实证直接支持','分别说明度、路径与聚类的年龄形状','群体荷兰语图不等于本篇个人汉英位置','已核实正文及相关图页'],
['C03','聚类的年龄模式会随群体图与共同图个人位置的估计对象而变','他人发现','L01','§3.2—4；PDF第15—18页','原始实证直接支持','改变推断对象具有理论意义','不是所有指标都反向，不能统称旧研究全错','已核实相关原文'],
['C04','conglomerate个人位置不等于实际个人知识网络','他人界定与限制','L01','引言PDF第4页；讨论PDF第19页','作者明确限定','按个人反应词在共同图中的位置写方法和结论','不因采用新图自动获得完全独立的个人网络','已核实正文及视觉页'],
['C05','词对分类与网络表示具有不同的解释对象','本研究综合推论','L03;L04;B03','L03§4.3、5.1/PDF第19—23页；L04§2.1/PDF第2—3页；B03沿用R01','综述和框架支持区别；具体组合属本研究论证','以关系性质与结构位置统摄两个维度','文献没有直接证实本篇两个维度在统计或认知上独立','综合推论，非他人原句'],
['C06','结构与提取过程不能仅凭联想网络直接分离','他人方法论限制','L04;L01','L04§3.5/PDF第12—13页；L01讨论第18—19页','相关原文直接支持','不将拓扑差异写成速度或控制机制','本篇没有新增过程任务或过程模型','已核实相关原文'],
['C07','联想分类结果受刺激、语言特性、年龄与水平混杂影响','他人综述','L03','§4.1—4.3/PDF第14—15、19—20页','综述直接支持','同人汉英比较仍须限制母语身份与语言类型混杂','不能直接给出本篇混杂的实际大小','已核实相关原文'],
['C08','二语形式相关反应并非不同经验组都递减','他人发现的有限核对','B01','原文摘要/PDF第1页；出版社摘要','摘要层直接支持该样本结果','不预设所有年龄的英语形式反应单调减少','不是本篇年龄设计或同人汉英实验','摘要与引言已核实；完整方法未审'],
['C09','日英双语儿童研究未检出横到纵的转换','他人发现的有限核对','B05','官方摘要与§5.1','原文相关部分支持','作为普遍转换叙事的边界例证','2—8岁和30人不能代替本篇少年至老年证据','摘要和讨论已核实；非全文评价'],
['C10','两个维度并用不要求设第三个相关或耦合问题','本研究设计取舍','L03;L04;L01','本轮备忘第三—四部分；上述来源提供测量边界','本研究判断','分别回答两个主问题，不用相关证明必要性','不是任何原文规定不许做相关；有依据时仍可补充','当前设计建议'],
['C11','英语音形关系较突出可列为弱候选预期','本研究迁移预期','B01;L03','B01摘要；L03§4.1—4.3','间接，需分类与刺激条件成立','E01；后续检查可比音形类别的语言差异','不能将英语母语/非母语比较直接等同同人汉英；不能扩到全部NSEM','待R03—R05决定能否正式检验'],
['C12','成年段低度、高局部聚类是有依据但未锁定的候选方向','本研究迁移预期','L01','§3.2—4/PDF第15—19页','外部原始结果直接；向本篇迁移间接','E03；复核年龄对比与度/聚类指标','不假定全八组单调，不等同个人完整网络或能力变化','待R03—R04固定比较'],
['C13','两语言分图的同名数值不自动构成共同心理量尺','本研究测量审查问题','L01;L04','L01第4页的每语言参照框架；L04§2.1；本项目方案','由测量对象作出的审查要求，非文献已证偏差','RQ2语言主效应/交互须先论证尺度','没有在R02解决标准化或推断方法，不冒称原文已有通用校正','待R03及后续网络验证'],
['C14','关系与拓扑不同显著性不能据以声称分离','本研究推断边界','','本轮备忘第一、六部分；R01已登记','基本推断约束；此处不提出新跨量尺检验','删除强制分离/不同步命题','若未来要正式检验效应差异须另补统计文献与方法','当前约束；非分析结果'],
['C15','近期Forward Flow任务与本篇固定刺激三反应不同','他人任务界定','B04','原始XML，Methods/Measures/Forward Flow','原始任务说明直接支持','不新增Forward Flow或照搬其公式','未精读全文；其语言经验结果不等于本篇网络位置预测','摘要与任务原文已核实'],
['C16','具体性既有成果的正式题录及57人样本已补到摘要层','既有发表补核','B06','出版页搜索索引摘要与题录','官方摘要层支持','更新R01待核元数据，保持历史记录','直开仍403，无全文；ID重叠待审计','摘要层更新'],
['C17','新检出的预印本与S042存在需要核对的相似性','来源审计线索','B07','原平台摘要；S042的R01对照','两份摘要/题录可比；版本关系尚未证实','R04登记潜在版本或数据复用关系','不重复计为独立研究，不断言同稿或同数据','待核；不作论文理论依据'],
['C18','当前空缺应限定于统一汉英年龄问题与两种组织证据的整合','本研究定位判断','L01;L02;L03;B03','本轮备忘第七部分及R01重叠对照','由已读范围形成的有限定位','不声称全龄联想、MMAF跨年龄或类型加网络均为首次','不是全球穷尽检索，创新分量仍取决于执行与发现','理论工作稿，不作首例声明'],
]
table('论断证据表.csv',cf,[dict(zip(cf,r)) for r in claims])

nf=['ref_id','finding','boundary_update','reading_level','follow_up']
new=[
['B04','2026年PLOS双语连续词链研究；词汇与优势语言和Forward Flow有关','表明语言经验不能只用年龄替代；任务与指标均不同，不据此新增因变量','原始XML摘要与任务段','后续引言需要近期背景时保留，正式引用前按用途补读'],
['B05','2025年日英儿童研究未检出横纵转换','限制普遍成熟叙事；不预测本篇少年或教师效应','原始摘要与§5.1','如用作关键反例，后续文献复核轮补方法与结果评价'],
['B06','2026年Lingua正式题录：343，104267；57名青年/老年教师','补足R01当时缺少的DOI和摘要样本；具体性仍非全龄篇主问题','官方出版页搜索索引摘要，直开403','R04查ID；有原文后补样本与方法对照'],
['B07','Research Square v1预印本，中年30、老年27教师，三级分类','与S042相近；尚不确定版本及数据关系；非同行评议成果','原平台题录、摘要、预印本状态','进入R04来源审计；不作为独立重复验证或新理论支持'],
]
table('近期文献与边界更新.csv',nf,[dict(zip(nf,r)) for r in new])

sf=['date','purpose','query_or_channel','selection','result_or_exclusion']
search=[
['2026-11-24','四篇核心来源','本地文件检索：Jeong/Hills、Dubossarsky、Fitzpatrick/Thwaites、Siew','与年龄组织、关系分类和网络推断直接相关；用完整本地PDF定位','4篇相关章节精读；只读范围单独标明'],
['2026-11-24','元数据与开放版本核实','Jeong Hills 2024 diversification specialization；Dubossarsky 2017 lifespan；Fitzpatrick Thwaites 2020 L2 lexicon；Siew 2019 review','优先出版社和作者机构，题录辅以PubMed','发现机构开放版本；Fitzpatrick正式刊页237—274，区别本地在线排版1—38'],
['2026-11-24','双语和毕生理论补充','Jiang Zhang form prominence 2021；Baltes 1987 life span developmental psychology','只读与当前论断直接相关的摘要/引言/理论表；不扩为新综述','保留B01、B02节选；未把Baltes当词汇指标专门理论'],
['2026-11-24','近期研究与反例扫描','bilingual word association lifespan 2025 network；bilingual word association age 2026 individual；Age-Related and Cross-Linguistic Differences exact title','官方原文优先；不以第三方摘要单独支撑核心主张','纳入B04—B07有限筛查；预印本随后取得原平台摘要，未据索引认作正式期刊文'],
['2026-11-24','范围排除','临床衰退、词色配对学习、2027卷期待发表综述、一般网页','与本篇任务/样本不直接匹配或超出当前论断用途','不扩展临床或新干预任务；不采用一般网页解释替代原文'],
]
table('检索记录.csv',sf,[dict(zip(sf,r)) for r in search])

snapshot=[]
for f in sorted(B.rglob('*')):
    if f.is_file() and f.suffix in {'.pdf','.html','.xml','.txt','.json'} and f.name!='证据文件指纹.json':
        snapshot.append(dict(path=str(f.relative_to(B)),sha256=hashlib.sha256(f.read_bytes()).hexdigest(),bytes=f.stat().st_size))
(B/'证据文件指纹.json').write_text(json.dumps({'registered_on':'2026-11-24','files':snapshot},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'references':len(refs),'core_related_section_reads':4,'claims':len(claims),'recent_updates':len(new),'pinned_files':len(snapshot)}))
