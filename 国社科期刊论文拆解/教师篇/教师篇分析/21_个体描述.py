# -*- coding: utf-8 -*-
"""教师篇 个体层面描述：配对样本背景（表 1）、各组 × 词类的自身得分／基线／指标、指标大于 0 的人数比例。
输入：../教师篇数据/07_汉英个体配对表.csv、01_被试信息.csv，结果/个体_指标_配对x刺激词.csv
输出：结果/个体_样本背景.csv、结果/个体_描述.csv、结果/个体_自身译词对_同组共有.csv
（自身译词对：同一人同一刺激词下互为译词的汉、英反应；同组共有比例 = 同组其他人中也写出这一对的比例，描述用，不做检验）
运行：python3 21_个体描述.py
"""
import os
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '结果')
G = ['青年', '中青年', '中年', '老年']; POS = ['名词', '动词', '形容词']
pair = pd.read_csv(os.path.join(HERE, '..', '教师篇数据', '07_汉英个体配对表.csv'), dtype=str)
pair = pair[pair['纳入'] == '是']
bg = pd.read_csv(os.path.join(HERE, '..', '教师篇数据', '01_被试信息.csv')).set_index('被试编号')
b = pair.join(bg.drop(columns=['组别', '年龄']), on='英语编号'); b['年龄'] = b['年龄'].astype(float)
rows = []
for g in G + ['合计']:
    x = b if g == '合计' else b[b['组别'] == g]
    rows.append(dict(组别=g, 人数=len(x), 年龄M=x['年龄'].mean(), 年龄SD=x['年龄'].std(), 最小=x['年龄'].min(), 最大=x['年龄'].max(),
                     女=(x['性别'] == '女').sum(), 男=(x['性别'] == '男').sum(), 自评精通=(x['自评英语水平'] == '精通').sum(),
                     有留学经历=(x['留学经历'] == '是').sum(), 教授=(x['职称'] == '教授').sum()))
S = pd.DataFrame(rows); S.to_csv(os.path.join(OUT, '个体_样本背景.csv'), index=False, encoding='utf-8-sig')
d = pd.read_csv(os.path.join(OUT, '个体_指标_配对x刺激词.csv'))
cols = ['词汇_自身', '词汇_基线', '词汇_指标', '语义_自身', '语义_基线', '语义_指标']
desc = []
for g in G:
    for p in POS + ['合计']:
        x = d[d['组别'] == g] if p == '合计' else d[(d['组别'] == g) & (d['词性'] == p)]
        pm = x.groupby('被试编号')[['词汇_指标', '语义_指标']].mean()
        desc.append(dict(组别=g, 词性=p, **x[cols].mean().to_dict(),
                         词汇指标大于0的人数比例=(pm['词汇_指标'] > 0).mean(), 语义指标大于0的人数比例=(pm['语义_指标'] > 0).mean(),
                         有译词的汉语反应比例=x['有译词的汉语反应数'].sum() / x['汉语反应数'].sum(),
                         有译词的英语反应比例=x['有译词的英语反应数'].sum() / x['英语反应数'].sum()))
D = pd.DataFrame(desc); D.to_csv(os.path.join(OUT, '个体_描述.csv'), index=False, encoding='utf-8-sig')
pd.set_option('display.width', 250); print(S.round(2).to_string(index=False)); print(D[D['词性'] == '合计'].round(3).to_string(index=False))
pm = d.groupby('被试编号')[['词汇_指标', '语义_指标']].mean(); print('全体指标>0比例', (pm > 0).mean().round(3).to_dict())

# 自身译词对的同组共有程度
import sys, collections
sys.path.insert(0, HERE)
tab = pd.read_csv(os.path.join(HERE, '资源', '译词判定表.csv'), dtype=str); tab = tab[tab['判定'] == '1']
T = collections.defaultdict(set)
for c, a, e in zip(tab['刺激词_英'], tab['汉语反应'], tab['英语反应']): T[c].add((a, e))
raw = pd.read_csv(os.path.join(HERE, '..', '教师篇数据', '04_反应数据_清理后.csv')); raw = raw[raw['反应状态'] == '有效']
zmap = dict(zip(pair['汉语编号'], pair['配对编号'])); emap = dict(zip(pair['英语编号'], pair['配对编号']))
gmap = pair.set_index('配对编号')['组别']
Zs = raw[(raw['语言'] == '汉语') & raw['被试编号'].isin(zmap)].assign(id=lambda x: x['被试编号'].map(zmap)).groupby(['id', '刺激词_英'])['清理后反应'].apply(set).to_dict()
Es = raw[(raw['语言'] == '英语') & raw['被试编号'].isin(emap)].assign(id=lambda x: x['被试编号'].map(emap)).groupby(['id', '刺激词_英'])['清理后反应'].apply(set).to_dict()
own = {k: {(a, e) for a in zs for e in Es.get(k, set()) if (a, e) in T[k[1]]} for k, zs in Zs.items()}
rr = []
for (p, c), prs in own.items():
    others = [q for q in gmap.index if gmap[q] == gmap[p] and q != p]
    for pr in prs:
        rr.append(dict(组别=gmap[p], 共有比例=sum(pr in own.get((q, c), ()) for q in others) / len(others)))
R = pd.DataFrame(rr).groupby('组别')['共有比例'].agg(['size', 'mean']).reindex(G).rename(columns={'size': '译词对数', 'mean': '同组共有比例'})
R['每人平均译词对数'] = R['译词对数'] / pair.groupby('组别').size().reindex(G)
R.to_csv(os.path.join(OUT, '个体_自身译词对_同组共有.csv'), encoding='utf-8-sig'); print(R.round(3))
