# -*- coding: utf-8 -*-
"""教师篇 跨语言一致性（个体层面）：每个汉英配对者 × 每对刺激词的跨语言词汇一致性与跨语言语义一致性（见《教师篇跨语言一致性_分析规划_20261208》第四部分）。

词汇一致性
  自身得分：此人对该刺激词的全部有效汉、英反应中，能在另一种语言的反应里找到译词的反应所占比例。
  他人基线：此人汉语反应 × 另一被试英语反应、此人英语反应 × 另一被试汉语反应，分别按同样方法计分，
            对其余全部被试取平均（两个方向各自先对被试平均，再取两方向的平均）。
  指标 = 自身得分 − 他人基线。至少有一个有效汉语反应和一个有效英语反应才计算。
语义一致性
  自身得分：汉语反应与英语反应两两余弦相似度的平均（全部汉 × 英组合，只用有向量的反应）；基线、指标同上。
译词判定取 资源/译词判定表.csv 中判定为 1 的词对；判定为 ? 的存疑词对在用户裁定前按 0 处理。
输入：../教师篇数据/04_反应数据_清理后.csv、02_刺激词对照表.csv，资源/译词判定表.csv、反应表示与词频.csv、词向量_本研究用词.npz
个人：按 ../教师篇数据/07_汉英个体配对表.csv 纳入的 94 人，汉语反应取汉语编号、英语反应取英语编号
      （见《教师篇研究设计_个体层面修订_20261212》第三、四部分；2026-12-08 版按同一编号配对，已停用）。
输出：结果/个体_指标_配对x刺激词.csv
运行：python3 07_跨语言一致性.py
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from importlib import import_module
load_data = import_module('06_译词候选').load_data          # 与步骤A用同一份数据和向量
DATA = os.path.join(HERE, '..', '教师篇数据')
OUT = os.path.join(HERE, '结果')
GROUPS = ['青年', '中青年', '中年', '老年']
POS = {'n.': '名词', 'v.': '动词', 'adj.': '形容词'}

def lex_score(Z, E, T):
    """Z、E 为汉、英反应列表；T 为该刺激词下互为译词的（汉, 英）集合。返回有译词的反应比例。"""
    hz = sum(any((z, e) in T for e in E) for z in Z)
    he = sum(any((z, e) in T for z in Z) for e in E)
    return (hz + he) / (len(Z) + len(E))

def main():
    d, vec = load_data()
    pos = pd.read_csv(os.path.join(DATA, '02_刺激词对照表.csv')).set_index('刺激词_英')['词性'].map(POS)
    tab = pd.read_csv(os.path.join(HERE, '资源', '译词判定表.csv'), dtype=str)
    T = {c: set(zip(g['汉语反应'], g['英语反应'])) for c, g in tab[tab['判定'] == '1'].groupby('刺激词_英')}
    pair = pd.read_csv(os.path.join(DATA, '07_汉英个体配对表.csv'), dtype=str)
    pair = pair[pair['纳入'] == '是']
    bg = pd.read_csv(os.path.join(DATA, '01_被试信息.csv')).set_index('被试编号')
    info = pair.set_index('配对编号')[['汉语编号', '英语编号', '组别']].join(
        bg[['年龄', '自评英语水平', '留学经历']], on='英语编号')
    zmap = dict(zip(pair['汉语编号'], pair['配对编号'])); emap = dict(zip(pair['英语编号'], pair['配对编号']))
    rows = []
    for c in sorted(d['刺激词_英'].unique()):
        dc = d[d['刺激词_英'] == c]
        Z = {zmap[p]: v for p, v in dc[dc.语言 == '汉语'].groupby('被试编号')['清理后反应'].apply(list).items() if p in zmap}
        E = {emap[p]: v for p, v in dc[dc.语言 == '英语'].groupby('被试编号')['清理后反应'].apply(list).items() if p in emap}
        Tc = T.get(c, set())
        # 语义：每人汉、英反应的单位向量矩阵
        Zv = {p: np.array([vec[('汉语', z)] for z in L if ('汉语', z) in vec]) for p, L in Z.items()}
        Ev = {p: np.array([vec[('英语', e)] for e in L if ('英语', e) in vec]) for p, L in E.items()}
        Zv = {p: v for p, v in Zv.items() if len(v)}; Ev = {p: v for p, v in Ev.items() if len(v)}
        for p in sorted(set(Z) & set(E)):
            r = dict(被试编号=p, 汉语编号=info.loc[p, '汉语编号'], 英语编号=info.loc[p, '英语编号'], 组别=info.loc[p, '组别'],
                     年龄=info.loc[p, '年龄'], 自评英语水平=info.loc[p, '自评英语水平'], 留学经历=info.loc[p, '留学经历'],
                     刺激词_英=c, 词性=pos[c],
                     汉语反应数=len(Z[p]), 英语反应数=len(E[p]))
            r['词汇_自身'] = lex_score(Z[p], E[p], Tc)
            b1 = [lex_score(Z[p], E[q], Tc) for q in E if q != p]   # 此人汉语 × 他人英语
            b2 = [lex_score(Z[q], E[p], Tc) for q in Z if q != p]   # 他人汉语 × 此人英语
            r['词汇_基线'] = (np.mean(b1) + np.mean(b2)) / 2
            r['词汇_指标'] = r['词汇_自身'] - r['词汇_基线']
            r['有译词的汉语反应数'] = sum(any((z, e) in Tc for e in E[p]) for z in Z[p])
            r['有译词的英语反应数'] = sum(any((z, e) in Tc for z in Z[p]) for e in E[p])
            if p in Zv and p in Ev:
                r['语义_自身'] = float((Zv[p] @ Ev[p].T).mean())
                s1 = [float((Zv[p] @ Ev[q].T).mean()) for q in Ev if q != p]
                s2 = [float((Zv[q] @ Ev[p].T).mean()) for q in Zv if q != p]
                r['语义_基线'] = (np.mean(s1) + np.mean(s2)) / 2
                r['语义_指标'] = r['语义_自身'] - r['语义_基线']
            rows.append(r)
    out = pd.DataFrame(rows)
    out['组别'] = pd.Categorical(out['组别'], GROUPS, ordered=True)
    out = out.sort_values(['被试编号', '刺激词_英'])
    out.to_csv(os.path.join(OUT, '个体_指标_配对x刺激词.csv'), index=False, encoding='utf-8-sig')
    print('格数', len(out), '；被试', out.被试编号.nunique(), '；有语义指标的格', out['语义_指标'].notna().sum())
    cols = ['词汇_自身', '词汇_基线', '词汇_指标', '语义_自身', '语义_基线', '语义_指标']
    print(out.groupby(['组别', '词性'], observed=True)[cols].mean().round(3))
    print(out.groupby('组别', observed=True)[cols].mean().round(3))

if __name__ == '__main__':
    main()
