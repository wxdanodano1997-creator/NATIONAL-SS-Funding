"""第四稿正文数字核对：用法 python3 23_数字核对_第四稿.py 第四稿.md

与 16_数字核对.py（第三稿）做法相同，数字来源改为个体层面与配对样本的结果：
1. 从结果 CSV 计算正文应有的数字（多种常用位数），逐项检查是否出现在稿中；
2. 列出稿中所有小数，标出不在"应有数字"集合里的，交人工核对。
"""
import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
R = HERE / '结果'
DATA = HERE.parent / '教师篇数据'
md = Path(sys.argv[1]).read_text(encoding='utf-8')
GROUPS = ['青年', '中青年', '中年', '老年']


def f(x, nd=3, lead=False):
    s = f'{x:.{nd}f}'
    if not lead:
        s = s.replace('0.', '.', 1) if abs(x) < 1 else s
    return s.replace('-', '−')


def fp(p):
    return '< .001' if p < .001 else f(p, 3)


exp = []
def add(lab, x, nds=(3,), lead=False):
    for nd in nds:
        exp.append((f'{lab}[{nd}]', f(x, nd, lead)))

# 个体层面模型
for name, fn in [('词汇', '个体_RQ1_词汇一致性'), ('语义', '个体_RQ2_语义一致性'),
                 ('补充词汇', '个体_补充模型_词汇'), ('补充语义', '个体_补充模型_语义')]:
    t = pd.read_csv(R / f'{fn}.csv')
    for _, r in t.iterrows():
        lab = f'{name}·{r["检验"]}'
        add(lab + '·估计', r['估计值'], (3, 4))
        if not pd.isna(r['CI下限']):
            add(lab + '·CI下', r['CI下限'], (3, 4)); add(lab + '·CI上', r['CI上限'], (3, 4))
        exp.append((lab + '·p', fp(r['p'])))
        add(lab + '·t', r['t'], (2,), lead=True); add(lab + '·df', r['df'], (1,), lead=True)
        if not pd.isna(r['d']):
            add(lab + '·d', r['d'], (2,), lead=True)
# 描述
dsc = pd.read_csv(R / '个体_描述.csv')
for _, r in dsc.iterrows():
    for c in ['词汇_自身', '词汇_基线', '词汇_指标', '语义_自身', '语义_基线', '语义_指标']:
        add(f'描述·{r["组别"]}·{r["词性"]}·{c}', r[c])
    for c in ['词汇指标大于0的人数比例', '语义指标大于0的人数比例']:
        exp.append((f'描述·{r["组别"]}·{r["词性"]}·{c}', f'{r[c] * 100:.0f}%'))
ind = pd.read_csv(R / '个体_指标_配对x刺激词.csv')
for c in ['词汇_自身', '词汇_基线', '词汇_指标', '语义_自身', '语义_基线', '语义_指标']:
    add(f'总体·{c}', ind[c].mean(), (3, 4))
for cls, v in ind.groupby('词性')[['词汇_指标', '语义_指标']].mean().iterrows():
    add(f'词类·{cls}·词汇', v['词汇_指标'], (3, 4)); add(f'词类·{cls}·语义', v['语义_指标'], (3, 4))
cue = ind.groupby('刺激词_英')['词汇_指标'].mean()
for c, v in cue.items():
    add(f'逐词·{c}', v)
for (c, g), v in ind.groupby(['刺激词_英', '组别'])['词汇_指标'].mean().items():
    if c == 'realize':
        add(f'逐词·{c}·{g}', v)
pm = ind.groupby('被试编号')[['词汇_指标', '语义_指标']].mean()
for c in pm:
    exp.append((f'指标>0人数比例·{c}', f'{(pm[c] > 0).mean() * 100:.0f}%'))
own = pd.read_csv(R / '个体_自身译词对_同组共有.csv')
for _, r in own.iterrows():
    exp.append((f'自身译词对·{r["组别"]}', f'{r["同组共有比例"] * 100:.1f}%'))
# 离散（配对样本）
disp = pd.read_csv(R / '词汇离散_配对样本_检验.csv')
for _, r in disp.iterrows():
    exp.append((f'离散·{r["语言"]}·{r["检验"]}·p', f(r['p'], 3)))
    if not np.isnan(r['d']):
        add(f'离散·{r["语言"]}·{r["检验"]}·d', r['d'], (2,), lead=True)
    for g in GROUPS:
        add(f'离散·{r["语言"]}·{g}', r[f'{g}_均值'])
# 组层面（配对样本）
t = pd.read_csv(R / '组层面配对_检验.csv')
for _, r in t.iterrows():
    lab = f'组层面·{r["指标"]}·{r["检验"]}'
    add(lab + '·估计', r['估计值'], (4,)); exp.append((lab + '·p', fp(r['p'])))
    add(lab + '·d', r['d'], (2,), lead=True)
    if r['p'] >= .13 and '形容词' in r['检验']:
        exp.append(('形容词探索性下限', '.13'))
tr = pd.read_csv(R / '组层面配对_有译词比例.csv')
for _, r in tr.iterrows():
    add(f'有译词比例·{r["组别"]}·汉', r.iloc[1], (2,)); add(f'有译词比例·{r["组别"]}·英', r.iloc[2], (2,))
# 样本
bg = pd.read_csv(R / '个体_样本背景.csv')
for _, r in bg.iterrows():
    exp += [(f'表2·{r["组别"]}·M', f'{r["年龄M"]:.2f}'), (f'表2·{r["组别"]}·SD', f'{r["年龄SD"]:.2f}')]
# 数据处理
pair = pd.read_csv(DATA / '07_汉英个体配对表.csv', dtype=str); pair = pair[pair['纳入'] == '是']
d = pd.read_csv(DATA / '04_反应数据_清理后.csv'); d = d[d['反应状态'] == '有效']
nz = ((d['语言'] == '汉语') & d['被试编号'].isin(pair['汉语编号'])).sum()
ne = ((d['语言'] == '英语') & d['被试编号'].isin(pair['英语编号'])).sum()
exp += [('有效反应·汉', f'{nz:,}'), ('有效反应·英', f'{ne:,}')]
tj = pd.read_csv(HERE / '资源' / '译词判定表.csv')
exp += [('译词候选数', f'{len(tj):,}'), ('判为译词数', f"{int((tj['判定'] == 1).sum()):,}")]
rel = pd.read_csv(R / '核查_译词编码一致性.csv').set_index('范围')
exp += [('编码一致率', f"{rel.loc['全部', '一致率'] * 100:.1f}%"), ('编码kappa', f(rel.loc['全部', 'kappa'], 2))]
# 文献中的数字（出处见 文献/论断证据表.csv）
exp += [('文献·Verhaeghen 2003', '0.80')]

ok, miss = [], []
for lab, s in exp:
    (ok if s in md else miss).append((lab, s))
print(f'应有数字 {len(exp)} 项：出现 {len(ok)}')
known = {s for _, s in exp}
body = md.split('## 参考文献')[0]
nums = sorted(set(re.findall(r'−?\.\d{2,4}|−?\b\d+\.\d{1,2}\b', body)))
other = [n for n in nums if n not in known]
print(f'稿中小数 {len(nums)} 个，不在应有集合中的 {len(other)} 个（请人工核对）：')
for n in other:
    for m in list(re.finditer(re.escape(n), body))[:2]:
        c = m.start()
        print(f'  {n}：…{body[max(0, c - 25):c + 15]}…'.replace('\n', ' '))
