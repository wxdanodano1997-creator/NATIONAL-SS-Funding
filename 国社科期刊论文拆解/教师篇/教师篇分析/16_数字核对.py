"""正文数字核对（完成规划第 1.4 项）：用法 python3 16_数字核对.py 初稿.md

1. 从结果 CSV 计算正文应有的数字（按正文的格式），逐项检查是否出现在稿中；
2. 列出稿中所有小数，标出不在"应有数字"集合里的，交人工核对。
"""
import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
R = HERE / '结果'
md = Path(sys.argv[1]).read_text(encoding='utf-8')
GROUPS = ['青年', '中青年', '中年', '老年']


def f(x, nd=3, lead=False):
    """APA 式：去掉前导 0，负号用 −。"""
    s = f'{x:.{nd}f}'
    if not lead:
        s = s.replace('0.', '.', 1) if abs(x) < 1 else s
    return s.replace('-', '−')


def fp(p):
    return '< .001' if p < .001 else f(p, 3)


exp = []  # (说明, 应出现的字符串)
t = pd.read_csv(R / '组层面_检验.csv')
for _, r in t.iterrows():
    lab = f"{r['指标']}·{r['检验']}"
    nd = 4 if r['指标'] == '语义' or '总体' in r['检验'] or '×' in r['检验'] or '−' in r['检验'] or '老年对其余' in r['检验'] or '线性' in r['检验'] else 3
    exp += [(lab + '·估计值(表4)', f(r['估计值'], 4)), (lab + '·p(表4)', fp(r['p'])),
            (lab + '·d', f(r['d'], 2, lead=True)), (lab + '·p(正文两位)', '< .001' if r['p'] < .001 else f(r['p'], 2))]
g = pd.read_csv(R / '组层面_指标_组x刺激词.csv')
gm = g.groupby('组别')[['词汇_同组', '词汇_基线', '词汇_指标', '语义_同组', '语义_基线', '语义_指标']].mean()
for grp in GROUPS:
    for c in gm.columns:
        exp.append((f'表3·{grp}·{c}', f(gm.loc[grp, c])))
    exp.append((f'表3·{grp}·正值刺激词', str(int((g[g['组别'] == grp]['词汇_指标'] > 0).sum()))))
for c in ['词汇_同组', '词汇_基线', '词汇_指标', '语义_同组', '语义_基线', '语义_指标']:
    exp.append((f'总体·{c}', f(g[c].mean())))
for cls, v in g.groupby('词性')['词汇_指标'].mean().items():
    exp.append((f'词类均值·{cls}', f(v)))
tr = pd.read_csv(R / '组层面_有译词比例.csv')
for _, r in tr.iterrows():
    exp += [(f'有译词比例·{r["组别"]}·汉', f(r.iloc[1], 2)), (f'有译词比例·{r["组别"]}·英', f(r.iloc[2], 2))]
disp = pd.read_csv(R / '词汇离散_语言内_检验.csv')
for _, r in disp.iterrows():
    exp.append((f'离散·{r["语言"]}·{r["检验"]}·p', f(r['p'], 3)))
    if not np.isnan(r['d']):
        exp.append((f'离散·{r["语言"]}·{r["检验"]}·d', f(r['d'], 2, lead=True)))
tj = pd.read_csv(HERE / '资源' / '译词判定表.csv')
exp += [('译词候选数', f'{len(tj):,}'), ('判为译词数', f"{int((tj['判定'] == 1).sum()):,}")]
d = pd.read_csv(HERE.parent / '教师篇数据' / '04_反应数据_清理后.csv')
for lang, n in d[d['反应状态'] == '有效'].groupby('语言').size().items():
    exp.append((f'有效反应·{lang}', f'{n:,}'))

bg = pd.read_csv(HERE.parent / '教师篇数据' / '01_被试信息.csv')
bg = bg[bg['纳入分析'] == '是']
for grp, x in bg.groupby('组别'):
    exp += [(f'表2·{grp}·年龄M', f"{x['年龄'].mean():.2f}"), (f'表2·{grp}·年龄SD', f"{x['年龄'].std():.2f}")]
ap = pd.read_csv(R / '附录_逐词指标.csv')
for _, r in ap.iterrows():
    exp += [(f'逐词·{r["刺激词_英"]}·词汇同组', f(r['词汇同组值_四组平均'])),
            (f'逐词·{r["刺激词_英"]}·词汇指标', f(r['词汇指标_四组平均']))]
for cls, x in ap.groupby('词性'):
    exp.append((f'逐词·{cls}·不大于0个数', str(int((x['词汇指标_四组平均'] <= 0).sum()))))
ex = pd.read_csv(R / '描述_典型对应示例.csv')
for _, r in ex.iterrows():
    exp += [(f'表5·{r["刺激词_英"]}·{r["组别"]}·{r["汉语反应"]}', f(r['汉语比例'], 2)),
            (f'表5·{r["刺激词_英"]}·{r["组别"]}·{r["英语反应"]}', f(r['英语比例'], 2))]
rel = pd.read_csv(R / '核查_译词编码一致性.csv').set_index('范围')
exp += [('编码一致率', f"{rel.loc['全部', '一致率'] * 100:.1f}%"), ('编码kappa', f(rel.loc['全部', 'kappa'], 2))]
# 文献中的数字（出处见 文献/论断证据表.csv），不由本研究计算
LIT = {'0.80': 'Verhaeghen 2003 摘要'}
exp += [(f'文献·{v}', k) for k, v in LIT.items()]
ok, miss = [], []
for lab, s in exp:
    (ok if s in md else miss).append((lab, s))
print(f'应有数字 {len(exp)} 项：出现 {len(ok)}，未出现 {len(miss)}（未出现不一定是错，可能正文未报告）')
for lab, s in miss:
    print('  未出现', lab, s)
known = {s for _, s in exp}
body = md.split('## 参考文献')[0]
nums = sorted(set(re.findall(r'−?\.\d{2,4}|−?\b\d+\.\d{2}\b', body)))
other = [n for n in nums if n not in known]
print(f'\n稿中小数 {len(nums)} 个，不在应有集合中的 {len(other)} 个（请人工核对）：')
for n in other:
    ctx = [m.start() for m in re.finditer(re.escape(n), body)][:2]
    for c in ctx:
        print(f'  {n}：…{body[max(0, c - 25):c + 15]}…'.replace('\n', ' '))
