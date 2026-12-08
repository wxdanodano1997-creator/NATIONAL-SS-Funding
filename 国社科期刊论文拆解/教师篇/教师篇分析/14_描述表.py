"""论文描述材料（完成规划第 1.3 项），不是新分析。

1. 典型对应示例：选定刺激词，列出各组汉、英最常见的三个反应及其占该组反应的比例，
   并标出哪些汉英反应互为译词（按译词判定表）。
2. 附录：30 个刺激词的词汇、语义指标（四组平均及各组值）。

输出：结果/描述_典型对应示例.csv、结果/附录_逐词指标.csv
"""
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / '教师篇数据' / '04_反应数据_清理后.csv'
GROUPS = ['青年', '中青年', '中年', '老年']
EXAMPLES = ['dog', 'drink', 'soft', 'realize']


def sheet_group(p):
    n = int(p[1:])
    return '青年' if n <= 30 else '中青年' if n <= 60 else '中年' if n <= 90 else '老年'


d = pd.read_csv(DATA)
d = d[d['反应状态'] == '有效'].copy()
zh = d['语言'] == '汉语'
d.loc[zh, '组别'] = d.loc[zh, '被试编号'].map(sheet_group)
tr = pd.read_csv(HERE / '资源' / '译词判定表.csv')
tr = tr[tr['判定'] == 1]
pairs = set(zip(tr['刺激词_英'], tr['汉语反应'], tr['英语反应']))

rows = []
for cue in EXAMPLES:
    for g in GROUPS:
        z = d[zh & (d['刺激词_英'] == cue) & (d['组别'] == g)]['清理后反应']
        e = d[~zh & (d['刺激词_英'] == cue) & (d['组别'] == g)]['清理后反应']
        zt, et = z.value_counts(normalize=True).head(3), e.value_counts(normalize=True).head(3)
        for k in range(3):
            wz, we = zt.index[k], et.index[k]
            rows.append({'刺激词_英': cue, '组别': g, '名次': k + 1,
                         '汉语反应': wz, '汉语比例': round(zt.iloc[k], 3),
                         '汉语反应的英语译词在本组英语前三': any((cue, wz, x) in pairs for x in et.index),
                         '英语反应': we, '英语比例': round(et.iloc[k], 3),
                         '英语反应的汉语译词在本组汉语前三': any((cue, x, we) in pairs for x in zt.index)})
pd.DataFrame(rows).to_csv(HERE / '结果' / '描述_典型对应示例.csv', index=False, encoding='utf-8-sig')

m = pd.read_csv(HERE / '结果' / '组层面_指标_组x刺激词.csv')
cue_zh = d.drop_duplicates('刺激词_英').set_index('刺激词_英')['刺激词_汉']
w = m.pivot_table(index=['刺激词_英', '词性'], columns='组别', values='词汇_指标')[GROUPS]
w.columns = [f'词汇指标_{g}' for g in GROUPS]
avg = m.groupby(['刺激词_英', '词性'])[['词汇_同组', '词汇_指标', '语义_指标']].mean()
avg.columns = ['词汇同组值_四组平均', '词汇指标_四组平均', '语义指标_四组平均']
out = avg.join(w).reset_index()
out.insert(1, '刺激词_汉', out['刺激词_英'].map(cue_zh))
order = {'名词': 0, '动词': 1, '形容词': 2}
out = out.sort_values(['词性', '词汇指标_四组平均'], key=lambda s: s.map(order) if s.name == '词性' else -s)
out.round(4).to_csv(HERE / '结果' / '附录_逐词指标.csv', index=False, encoding='utf-8-sig')
print('saved')
