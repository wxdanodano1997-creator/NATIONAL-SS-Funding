"""One-time R03 specification capture. No empirical data are opened or analyzed."""
from pathlib import Path
import csv
import hashlib
import json
P=Path(__file__).resolve().parents[2]
B=P/'02_资料索引/R03_20261125'
D=P/'01_研究设计'
if (B/'方法逐项复核表.csv').exists():raise SystemExit('R03 specifications already captured; edit individual records rather than replaying.')
def table(path,fields,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def js(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

cats=[
('HH','上下级','Hypernymy/hyponymy','PARA','保留上位/下位合并类别，不自行拆成两个主类别'),
('COO','同级','Co-ordination','PARA','同属词汇/概念集合的协调关系'),
('SYN','近义','Synonymy','PARA','近义关系，不只依词性判定'),
('ANT','反义','Antonymy','PARA','反义关系'),
('MER','成分','Meronymy','PARA','成分或整体关系，按原框架操作'),
('MOD','修饰','Modification','SYNT','吸收旧特征；形名、名名及副词修饰等；普通动词副词不自动判PV'),
('ACT','动作','Action','SYNT','涵盖行为与参与者关系及两个联想方向；不是只判自然语序'),
('PV','语块','Phrasal verb/chunks','SYNT','短语动词与程式语块；旧补充须回看词对，不整批改名'),
('LOC','处所','Location','SYNT','空间处所关系；歧义按更直接关联核对'),
('INS','工具','Instrument','SYNT','功能性工具关系'),
('CON','语境','Context','SYNT','原内含扩展为语境；不等同成分或修饰'),
('PO','音形','Phonology/Orthography','', '音形相似关系；不将全部NSEM等同PO'),
('LM','母语（汉）中介','L1 mediation','', '本研究汉语L1、英语L2；编码推断不等于直接测得中介机制'),
('DER','衍生（英）','Derivation','', '英语衍生；含有明确生成关系的生造，不将任意乱码纳入'),
('INF','屈折（英）','Inflection','', '英语屈折；分类用词形不得先做词元合并'),
('OTH','其他','Other','', '可含语义无关及误看类；缺失、未编码不进入此类'),
]
rows=[]
for code,cn,en,branch,rule in cats:
    sem=bool(branch);app='not_applicable_in_this_L1_design' if code in {'LM','DER','INF'} else 'eligible'
    parent=branch if sem else 'NSEM'
    rows.append(dict(code=code,label_cn=cn,label_en=en,level1='SEM' if sem else 'NSEM',semantic_level2=branch,display_depth='3' if sem else '2_3_merged_in_original_table',cn_applicability=app,en_applicability='eligible',unconditional_denominator='N_classified',conditional_denominator='N_'+parent,source='S039 表3；PDF第9页/印刷页109；代码据S030',rule=rule,audit_status='target_dictionary_only_not_token_audited'))
catfile=D/'R03_MMAF类别与分母_20261125.csv';table(catfile,list(rows[0]),rows)

spec={
 'version':'R03-v0.1-20261125','status':'working_specification_before_R07_lock','not_an_empirical_result':True,
 'sources':{'framework':'S039 Table 3 and sections 4.1-4.3','codes':'S030 classification symbol document','network_paper':'S043 sections 2.3-2.5, PDF pp7-14','author_code':'OSF ud7tv, individual English/Dutch/Spanish notebooks, downloaded 2026-11-25; not executed'},
 'input':{'trial_key':['participant_id','language','cue_pair_id'],'response_key':['participant_id','language','cue_pair_id','response_position'],'response_positions':[1,2,3],'classification_form_preserved':True,'network_form_field':'response_network_form','missing_text_is_not_OTH':True,'uncoded_text_is_not_automatically_invalid':True},
 'taxonomy':{'leaf_dictionary':catfile.name,'leaf_count':16,'semantic_paradigmatic_leaves':5,'semantic_syntagmatic_leaves':6,'nonsemantic_leaves':5,'shared_leaf_count_in_this_design':13,'CN_LM_DER_INF':'review_unexpected_codes_no_automatic_drop','primary_level2_denominator':'SEM only','parent_zero_conditional_proportion':None},
 'reference_graph':{'one_per_language':True,'languages':['CN','EN'],'age_scope':'all_included_groups','participant_scope':'all_included_participants_no_size_balancing_subsampling','directed':False,'multigraph':False,'self_loops':False,'nodes':'union of valid cue and response surface forms','node_key':['language','network_form'],'initial_main_component_scope':'all_components','published_component_scope':'largest_connected_component','largest_component_use':'comparison_and_coverage_sensitivity','component_choice_is_explicit_adaptation':True,'unique_responses_removed':False,'edge_threshold':None},
 'normalization':{'policy':'minimal_surface_normalization_pending_R06_mapping','classification_surface_separate':True,'lemmatize':False,'merge_synonyms':False,'translate_across_languages':False,'drop_function_words':False,'split_multiword_response':False,'normalization_collisions':'record_and_review_before_lock'},
 'edge_rule':{'unit':'one participant-language-cue trial','position_pairs':[[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]],'position0':'cue','skip_missing_endpoints':True,'skip_equal_normalized_endpoints':True,'skipped_self_loop_events':'count_and_record','deduplicate_response_positions_before_counting':False,'count_per_position_pair':1,'edge_weight':'w_CR + w_RR','store_separate_CR_RR_counts':True,'cross_participant_response_cliques':False,'cross_cue_person_response_cliques':False,'retain_contributions_by_participant_and_trial':True},
 'primary_candidate_metrics':{'degree':{'definition':'number of distinct neighbors; no self-loops','weighted':False,'normalized':False,'author_call':'G.degree()'},'local_clustering':{'definition':'2*T(v)/(k(v)*(k(v)-1)) for k>=2; 0 for k<2','weighted':False,'author_call':'nx.clustering(G)','k_below_2_flag':True,'task_induced_triangles_must_be_audited':True}},
 'individual_summary':{'unit':['participant_id','language'],'source_nodes':'response occurrences only; cue nodes count only when produced as responses','token_occurrence_weighting':True,'deduplicate_across_cues':False,'aggregator':'arithmetic mean of mapped valid response occurrences','denominator':'N_mapped_response_tokens','report_counts':['N_expected_slots','N_valid_response_tokens','N_classified_tokens','N_mapped_response_tokens','mapping_coverage'],'no_mapped_response_result':None,'unmapped_imputation':None},
 'supplementary_candidates':{'strength':'weighted degree as implementation/weight diagnostic, not substitute for degree','betweenness':'not primary; if used, distance=1/weight; explicit normalization/endpoints and cost assessment required','weighted_clustering':'candidate sensitivity with existing documented definition; not yet locked; original-method evidence must be completed at R07 if selected','average_pairwise_distance':'not a primary outcome in this paper'},
 'required_diagnostics':['edge contribution conservation','component and response coverage','normalization collisions and self-loop exclusions','node support by independent trials and participants','degree versus local clustering; k<2 and C=1 provenance','same-node metrics unchanged between full graph and its largest component for degree and local clustering'],
 'self_inclusion':{'working_reference':'includes participants own contributions','sensitivity_specification':'subtract all contributions of one participant, recompute reference membership, remap original responses; never delete a shared node just because the held-out person used it','unmapped_exclusive_words':'missing_with_coverage_report_not_zero','leave_one_out_is_independence_solution':False,'final_uncertainty_method':'pending_R07_with_literature_basis'},
 'language_comparison':{'raw_absolute_comparison_automatically_valid':False,'within_language_standardization_implies_absolute_language_gap':False,'default_if_scale_unresolved':'report language-specific age patterns; do not claim direct interaction from different p-values','final_scale_and_contrasts':'pending_R07'},
 'implementation_stage':'formal pipeline and known-answer validation at R08/R11; no study graph calculated at R03'
}
js(D/'R03_网络构建规格_20261125.json',spec)

fields=['item_id','topic','published_rule','source_locator','author_code_evidence','working_rule','relation_to_source','remaining_task']
items=[
['M01','最终分类版本','表3为最终MMAF，16个末端类','S039 §4.3及表3，PDF第8—9页','不适用','使用5 PARA+6 SYNT+5 NSEM；不采用表1/表2中间版','原文复核','R05核逐反应版本'],
['M02','非平衡层级','SEM下PARA/SYNT，NSEM直接列末端类','S039 表3，PDF第9页','不适用','NSEM不填伪造的PARA/SYNT分支，保留16末端代码','忠于结构；数据字段属适配','R05连接核查'],
['M03','旧新类别','特征并入修饰；补充调整；词缀拆分等','S039 §4.1—4.3，PDF第6—8页','S030代码已对应最终16类','代码目标表可登记；旧补充等须回看词对再映射','不能仅靠标签改名复现','R05分类审计'],
['M04','歧义边界','DRY-desert与COOK-kitchen按直接关系判断','S039 §4.3，PDF第8页','不适用','保留理由和歧义标记；不编造通用自动优先级','原文例证+审计安排','R05边界样本核查'],
['M05','分母','框架区分宏观与分支内关系；正文非正式统计手册','S039 §4.1、表3','S030层级表','SEM/NSEM用N_classified；PARA/SYNT用N_SEM；末端全体/条件两套分母','本研究可执行操作化，非原文已规定的模型','R07模型与多重性'],
['M06','语言特有类','母语汉中介、衍生英、屈折英','S039 表3及§4.2，PDF第7—9页','不适用','本设计汉语LM/DER/INF结构性不适用；异常出现回查，不静默删除','基于本研究L1/L2身份适配','R05核实际代码'],
['M07','缺失和OTH','其他合并误看与语义无关','S039 §4.2，PDF第7页','不适用','缺失、未知编码与OTH分别记录，父分母0比例记NA','本研究操作约束','R05—R06锁定缺失'],
['M08','信度','20%抽样，双评分κ=.895','S039 §4.3，PDF第8页','不适用','不转用为本篇信度；核对现有评分员记录','原文适用范围限制','R05'],
['N01','共同图节点','刺激和反应为节点；跨年龄合并','S043 §2.3，PDF第7、10页','English CELL9/行79—87','每语言一张图，所有纳入年龄；刺激也可作为反应进入个人均值','忠于方向；不照搬1000人抽样','R04纳入、R11构图'],
['N02','连边单位','同一人同一刺激，C-R与R-R均连','S043 §2.3.1—2.3.2及图1—2','English CELL9/行89—129；另两语核对核心调用','同试次最多6个位置对；不跨人混合反应互连','直接复核','R11已知例验证'],
['N03','图方向','无向图','S043 图1—2','三语使用nx.Graph()','无向带权简单图','作者代码补足','R11'],
['N04','边权','已有边每次贡献+1','S043 §2.3.1，PDF第7页','English CELL9/行89—129','按位置对累计，另存CR与RR贡献数','直接复核及审计字段适配','R11守恒'],
['N05','重复反应','正文未完整说明重复边界','S043 §2.3.1—2.3.2','English CELL9六个位置对无预先去重','保留按出现计数；不先去重；记录重复及规范化碰撞','以公开代码澄清；合法性待数据审计','R05—R06'],
['N06','自环','正文未明确排除','S043 §2.3','作者代码没有node1!=node2等同形保护','不形成自环并记录被排除贡献','明确适配，不冒称原文规则','R05重复合法性、R11实现'],
['N07','缺失节点','正文允许未知词/无更多反应','S043 §2.2，PDF第6页','代码pd.notna控制边，但预加入节点可含缺失','只把有效文本节点入图；不将None/占位符作为节点','防御性输入适配','R05—R06'],
['N08','连通分量','原文分析最大连通分量','S043 PDF第12—13页','English CELL12/行142—143','工作主规格全图D/C；最大分量为对照并报告覆盖','明确适配；待R07锁定','R07、R11—R12'],
['N09','普通度','degree为邻接边数','S043 §2.4.2，PDF第13页','三语G.degree()；English CELL17/行160','普通度不加权、不按n-1归一；不替换为strength','作者代码明确','R11—R12'],
['N10','加权度','正文未列为四个主要个人结果之一','S043 §2.4.2','English CELL18/行164另算degree_weight；回归用degree','只作权重/实现诊断','区分代码中额外量与主结果','R07是否需补充'],
['N11','局部聚类权重','正文说明邻居互连比例','S043 §2.4.2，PDF第13页','三语nx.clustering(G)未传weight；English CELL19/行168','主候选不加权C；图带权不自动改变该函数','作者代码澄清','R11结构诊断'],
['N12','个人平均','每个人所有反应的指标均值','S043 §2.4.2，PDF第13页','English CELL23—26/行191—233；按出现追加后groupby mean','反应token算术平均；跨刺激重复词重复计入','正文与代码一致','R12汇总分母'],
['N13','介数与距离','边距离=1/weight；个人节点介数','S043 §2.4.1—2.4.2','English CELL14、20/行151—173','介数候选补充，若使用则明确distance、归一和算法精度','原文复核，尚未纳入主指标','R07和成本评估'],
['N14','反应间距离','同刺激反应两两路径均值再跨刺激平均','S043 §2.4.2，PDF第13页','English CELL30/行247—265；边界处理须另核','不作本篇主指标；不是向量语义距离或全图平均路径','范围取舍，避免照搬代码边界','有新理由再设计'],
['N15','个人统计模型','每语言每指标线性回归，年龄组作自变量','S043 §2.4.2','English CELL32—后续回归；未作本篇配对结构','不照搬为本篇最终统计；汉英被试内，组别与采集条件不同','明确统计适配待定','R07'],
['N16','抽样','原文每年龄抽1000；群体重复10次','S043 §2.1、2.3.1','三语random.sample(...,1000)','本篇全237基线不做人数平衡抽样或BFS伪独立网络','样本规模与任务适配','R04、R07'],
['N17','代码版本','论文列OSF ud7tv','S043 §2.5，PDF第14页','3个公开文件修改日2024-06-30；本轮已留SHA','只读核查，不运行作者代码、不宣称重现最终发表值','版本与阅读范围限制','正式实现单独验证'],
['N18','自我纳入','全人共同图包括被评价者','S043 §2.3.2及§4限制','构图df与个人映射age_df来自同批数据','本人贡献纳入主参照；扣本人贡献敏感性需报告失映射','原文方向+本研究检查规格','R07依赖推断方案、R12/R15检查'],
['N19','量尺','三语分别构图；原文还做跨语言比较','S043 §2.3、§2.4及补充材料目录','独立语言数据；未提供本篇同人汉英共同量尺','不自动使用原始指标作绝对语言比较；标准化不能恢复绝对差距','测量边界与待决策项','R07'],
['N20','任务三角形','同试次互连使局部形成团','S043 图2；普通C标准定义','English CELL9 + CELL19','诊断单试次节点、低度及C=1来源，不自动解释为专门化','构图规则的可手算推论，不是项目结果','R11—R12；R07定敏感性'],
['N21','函数文档','普通度、strength、不加权C及weighted C定义不同','NetworkX官方文档，访问2026-11-25','本轮未安装NetworkX；文档显示3.7','记录数学定义；R08锁定实际运行版本，不冒称作者2024版本','官方定义补充，非原论文软件版本证据','R07/R08'],
]
table(B/'方法逐项复核表.csv',fields,[dict(zip(fields,x)) for x in items])

uf=['item_id','issue','working_resolution','status','next_run','effect_if_unresolved']
unknown=[
['U01','最大分量与全图选择','全图D/C为工作主规格；最大分量做覆盖对照','明确适配，待最终锁定','R07','不得称完全复制原文最大分量分析'],
['U02','规范化碰撞与词形','最小表面规范化；保留分类词形；不词元化或翻译合并','原则明确，实际映射未审计','R05;R06','重复合并会改变边权、度和个人计数'],
['U03','重复反应及自环','按位置保留贡献，排除同节点自环并记录；重复是否合法按任务资料核查','操作适配明确，合法性待审计','R05;R06','不能悄悄去重或把循环计成普通邻居'],
['U04','MMAF边界与旧类映射','目标字典16类；旧补充等回看词对，不仅改标签','定义已核，逐反应未核','R05','不能断言历史分类已等价MMAF'],
['U05','真实编码信度','核现有评分记录，不转用框架κ=.895，不制造AI评分员','待审计','R05','只能报告有记录支持范围的信度'],
['U06','共同图共享依赖与自我纳入','界定本人贡献与留本人之外的诊断；不声称留一法自动独立','正式不确定性方法待文献论证','R07','不能仅有个人数值就采用无条件独立推断'],
['U07','汉英网络量尺','先报告语言内模式；绝对比较与交互须单独论证','未解决，属方案锁定条件','R07','原始数值差异或两次p值不能充当共同尺度效应'],
['U08','聚类的任务生成成分','诊断单试次、低度、C=1节点；若选加权敏感性补核原方法','问题已识别，影响量尚未计算','R07;R11;R12','不得将高C自动当成熟/专门化或独立于度的证据'],
['U09','代码是否对应最终发表数值','留下载SHA与2024-06-30修改时间；只核核心实现','最终发表版本未证明；不影响核心规则定位','R08;R11','不能声称已重现作者结果或复制所有边界'],
['U10','中文示例黑块','原PDF表3部分汉语示例本身为黑块；采用清晰正文定义，不猜填缺字','已明确证据限制','R05','疑难词对仍需现有编码依据，不以猜测示例纠错'],
['U11','主次指标及比较','度+C为候选；介数、加权C须有明确用途和定义后再锁定','未锁定正式统计检验','R07','不能据显著性选择指标、节点或年龄组'],
['U12','留本人外参照的覆盖','本人独有词可失映射，记NA并报覆盖；不删除共享节点','检查规格已明确，尚未计算','R12;R15','不能补零并将覆盖变化写成词汇能力差异'],
]
table(D/'R03_适配与未知项_20261125.csv',uf,[dict(zip(uf,x)) for x in unknown])

# Original sources stay in place; this manifest does not change the 43-source baseline.
index=json.loads((P/'02_资料索引/来源清单.json').read_text(encoding='utf-8'))
src=[]
for sid in ['S030','S039','S043']:
    r=next(x for x in index['sources'] if x['source_id']==sid);f=P.parent/r['relative_to_materials_root']
    assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256']
    src.append(dict(source_id=sid,path=r['relative_to_materials_root'],sha256=r['sha256']))
js(B/'本地来源指纹.json',src)
print(json.dumps({'categories':len(rows),'method_checks':len(items),'adaptation_or_unknown_items':len(unknown),'source_files':len(src)}))
