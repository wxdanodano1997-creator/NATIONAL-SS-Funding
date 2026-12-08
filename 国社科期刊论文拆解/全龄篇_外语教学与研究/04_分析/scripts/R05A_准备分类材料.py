"""Create human-rating inputs and exact token/unit/context mapping; NO semantic coding."""
import csv,hashlib,json
from collections import defaultdict,Counter
from pathlib import Path
P=Path(__file__).resolve().parents[2];D=P/'03_数据/R05A_反应版本审计_20261125';E=P/'02_资料索引/R05A_20261125'
OUT=P/'03_数据/R05A_人工分类包_20261125';OUT.mkdir(exist_ok=True)
def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(path,rr):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
def keyid(prefix,key):return prefix+hashlib.sha256(json.dumps(key,ensure_ascii=False).encode()).hexdigest()[:14].upper()
primary=rows(D/'配对主样本反应位置.csv');q=[r for r in primary if not r['missing_status']];assert len(q)==41837
units={};contexts={};mapping=[]
for r in q:
    k=(r['language'],r['pair_id'],r['response_display']);uid=keyid('U',k)
    ctx=(uid,int(r['position']),r['trial_R1_raw'],r['trial_R2_raw'],r['trial_R3_raw']);cid=keyid('X',ctx)
    unit=[uid,r['language'],r['cue'],r['cue_POS'],r['response_display'],'','','']
    if uid in units:assert units[uid][:5]==unit[:5]
    else:units[uid]=unit
    context=[uid,cid,int(r['position']),r['trial_R1_raw'],r['trial_R2_raw'],r['trial_R3_raw'],'','','']
    if cid in contexts:assert contexts[cid][:6]==context[:6]
    else:contexts[cid]=context
    mapping.append({'token_id':r['token_id'],'unit_id':uid,'context_id':cid,'source_id':r['source_id'],'source_sheet':r['source_sheet'],'source_cell':r['source_cell']})
assert len(units)==15853 and len(contexts)==40914 and len({r['token_id'] for r in mapping})==41837
unitrows=sorted(units.values(),key=lambda r:(r[1],r[2],r[4],r[0]));ctxrows=sorted(contexts.values(),key=lambda r:(r[0],r[1]))
codes=rows(P/'01_研究设计/R03_MMAF类别与分母_20261125.csv');assert len(codes)==16
coderows=[[r['code'],r['label_cn'],r['level1'],r['semantic_level2'] or '不适用',r['rule'],r['cn_applicability']] for r in codes]
instructions=[
 ['项目','MMAF独立人工分类。版本：R05A-20261125-v1。主样本233人，按原始词对编码。'],
 ['填写位置','在“词对分类”F列填写末端代码。G列仅在需要时选“按上下文拆分”“疑似非作答”或“待议”，H列写理由。'],
 ['独立性','A与B分别独立完成，不查看对方文件或旧分类表；先交回未协商原稿。之后再整理分歧和协商。'],
 ['编码单位','同一语言、同一刺激词和同一原始反应只编码一次。保留大小写、拼写、词尾、短语；不先还原词形，也不合并不同刺激。'],
 ['上下文','在“上下文”按编码ID筛选，可见每种三反应序列及当前反应位置。没有姓名、年龄组、出现次数或旧标签。'],
 ['拆分填写','若同一词对需要随上下文改变分类，在主表G列选“按上下文拆分”；再在上下文G列填该词对所有上下文的末端代码。一般词对不用填上下文。'],
 ['疑似非作答','斜线、含糊文字或“无”等不自动算缺失或OTH。如判断并非作答，请在处理标记选“疑似非作答”并写理由，暂不填末端代码。'],
 ['OTH','OTH是有效反应的其他关联，不能用来代替空白、漏填、尚未判断或确定的非作答。'],
 ['原词形','不要改E列反应或上下文原词形；明显错拼、词性附注、语音转写疑点请在备注说明判断依据。若影响类别且不确定，标待议。'],
 ['短语','完整短语是一个原始反应，不切成多个词、不截取中心词。不要将前一反应代替刺激词；可参照三反应上下文判断。'],
 ['层级','只填16个末端代码，SEM/NSEM与PARA/SYNT由执行者映射；不要在代码格填中文类别名、SEM或SYNT。'],
 ['语言适用性','汉语L1当前不使用LM、DER、INF。若认为原记录必须如此解释，先标待议并说明，不能悄悄改为OTH。'],
 ['边界','横纵关系不只按词性决定；LM是有依据的分类判断，不直接证明在线中介机制。含有形态变化时保留实际词尾再判断。'],
 ['工作量','词对分类15,853行；上下文40,914行仅供查询与必要拆分。无需逐条重新填写所有上下文。'],
 ['分批保存','可筛选语言、刺激词分批填写。保存可自行追加进度日期，不删除、添加或改写ID；排序时整张表一起排序。'],
 ['回传','先分别交回两份原始独立文件，执行者核漏填与代码后计算协商前一致性，再给出分歧表。不要先把两份结果合并。'],
 ['类别来源','张萍（2026）《汉英词汇联想反应分类的共用框架：MMAF的构建及可适性分析》，世界汉语教学40(1):101–112，最终表3。'],
 ['DOI','https://doi.org/10.13724/j.cnki.ctiw.2026.01.005'],
 ['来源与方法','本材料由本项目核定原表派生；只有缓存的引用单元格已交叉核对并固定为文字。网络用词形另行处理，不改变本次分类依据。'],
 ['信度单位','同一词对只计一个独立判断；回填到反应位置不增加独立判断次数。主信度和必要上下文拆分的报告由执行者完成。']]
payload={'version':'R05A-20261125-v1','unit_headers':['编码ID','语言','刺激词','刺激词词性','原始反应','末端代码','处理标记','备注'],
         'unit_rows':unitrows,'context_headers':['编码ID','上下文ID','反应位置','同试次反应1','同试次反应2','同试次反应3','末端代码_仅拆分时','处理标记_仅拆分时','备注'],
         'context_rows':ctxrows,'code_headers':['代码','名称','第一层','语义第二层','操作提示','汉语适用性'],'code_rows':coderows,
         'instructions':instructions,'code_values':[r['code'] for r in codes],
         'unit_method_approved':'User approved literal cue-response units with contextual splitting on 2026-11-25'}
(E/'分类材料内容.json').write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
write(D/'反应出现至词对及上下文映射.csv',mapping)
write(D/'结构问题词对清单_内部.csv',[{'unit_id':keyid('U',(r['language'],r['pair_id'],r['response_display'])),'token_id':r['token_id'],'flags':r['flags']} for r in q if r['flags']])
manifest={'version':payload['version'],'unit_count':len(unitrows),'context_count':len(ctxrows),'token_map_count':len(mapping),
          'content_sha256':hashlib.sha256((E/'分类材料内容.json').read_bytes()).hexdigest(),
          'raters_independent':True,'rating_cells_prefilled':False,'age_names_old_labels_in_rating_sheets':False,
          'wordforms_rewritten':False,'source_missing_markers_excluded_from_rating':103,'unresolved_validity_candidates_kept_for_human_rating':True,
          'CN_reserve_and_quarantined_EN_not_in_primary_pack':True,'code_generated_by_AI':0,
          'unit_method_approved':payload['unit_method_approved']}
(OUT/'分类材料版本.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(manifest,ensure_ascii=False,indent=2))
