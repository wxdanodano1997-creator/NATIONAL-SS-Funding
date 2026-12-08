# -*- coding: utf-8 -*-
"""教师篇 个体间词汇离散的年龄差异（各语言分别检验，汉英不作配对）。供论文方法部分说明"为什么要扣除他组基线"。

指标定义与原 02_指标与置换检验.py 的 RQ1 相同：
  每人 × 每个刺激词：1 − 同组其他人中写出（作为任一反应）此人首个反应的比例；对刺激词取平均得到被试层面的值。
与 02 的区别（汉英答卷并非同一人，见 09_汉英配对核查.py）：
  - 两种语言各自使用本语言的被试：汉语 117 人（含 P12），英语 116 人；
  - 组别：汉语按原始工作表的年龄段，英语按被试填写的年龄（清理后数据的组别）；
  - 置换检验在每种语言内部各自进行（10,000 次，保持各组人数），不再做依赖个人配对的汉英比较。
对比：四组线性趋势；老年组对其余三组。效应量 d：老年组对其余三组之差 ÷ 被试层面值的组内合并标准差。
输出：结果/词汇离散_语言内_检验.csv
运行：python3 11_词汇离散_语言内.py
"""
import os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '结果')
GROUPS = ['青年', '中青年', '中年', '老年']
LIN = np.array([-1.5, -0.5, 0.5, 1.5]) / 5; OLD = np.array([-1/3, -1/3, -1/3, 1])
B = int(os.environ.get('N_PERM', 10000)); SEED = 20261208

def sheet_group(pid):
    i = int(pid[1:])
    return GROUPS[0] if i <= 30 else GROUPS[1] if i <= 60 else GROUPS[2] if i <= 90 else GROUPS[3]

def prepare(d, L):
    x = d[d['语言'] == L]
    persons = sorted(x['被试编号'].unique(), key=lambda s: int(s[1:])); P = {p: i for i, p in enumerate(persons)}; N = len(persons)
    if L == '汉语': g = np.array([GROUPS.index(sheet_group(p)) for p in persons])
    else: g = np.array([GROUPS.index(v) for v in x.drop_duplicates('被试编号').set_index('被试编号').loc[persons, '组别']])
    first = x.sort_values('反应位置').groupby(['被试编号', '刺激词_英']).head(1)
    FIRST = {(r.被试编号, r.刺激词_英): r.清理后反应 for r in first.itertuples(index=False)}
    SETS = x.groupby(['被试编号', '刺激词_英'])['清理后反应'].apply(set).to_dict()
    cues = sorted(x['刺激词_英'].unique()); C = len(cues)
    A = np.zeros((C, N, N)); Vi = np.zeros((C, N)); Vj = np.zeros((C, N))
    for c, cue in enumerate(cues):
        for p, i in P.items():
            if (p, cue) in SETS: Vj[c, i] = 1
            f = FIRST.get((p, cue))
            if f is None: continue
            Vi[c, i] = 1
            for q, j in P.items():
                if j != i and f in SETS.get((q, cue), ()): A[c, i, j] = 1
    return persons, g, (A, Vi, Vj)

def person_scores(M, g):
    A, Vi, Vj = M; N = len(g); G = np.eye(4)[g]
    num = np.einsum('cij,jk->cik', A, G)[:, np.arange(N), g]
    den = (Vj @ G)[:, g] - Vj
    ok = (Vi == 1) & (den > 0)
    return np.nanmean(np.where(ok, 1 - num / np.where(den > 0, den, 1), np.nan), axis=0)

def stats(M, g):
    s = person_scores(M, g); m = np.array([s[g == k].mean() for k in range(4)])
    return np.array([LIN @ m, OLD @ m]), s, m

def main():
    d = pd.read_csv(os.path.join(HERE, '..', '教师篇数据', '04_反应数据_清理后.csv')); d = d[d['反应状态'] == '有效']
    rng = np.random.default_rng(SEED); rows = []
    for L in ('汉语', '英语'):
        persons, g, M = prepare(d, L)
        obs, s, m = stats(M, g)
        null = np.array([stats(M, rng.permutation(g))[0] for _ in range(B)])
        sd = np.sqrt(sum(((s[g == k] - s[g == k].mean()) ** 2).sum() for k in range(4)) / (len(s) - 4))
        for k, name in enumerate(['年龄线性趋势', '老年对其余三组']):
            p = (np.sum(np.abs(null[:, k]) >= abs(obs[k]) - 1e-12) + 1) / (B + 1)
            rows.append(dict(语言=L, 人数=len(persons), 检验=name, 估计值=obs[k], p=p, d=(obs[k] / sd if k == 1 else np.nan),
                             **{f'{GROUPS[j]}_均值': m[j] for j in range(4)}, **{f'{GROUPS[j]}_人数': int((g == j).sum()) for j in range(4)}))
    out = pd.DataFrame(rows); out.to_csv(os.path.join(OUT, '词汇离散_语言内_检验.csv'), index=False, encoding='utf-8-sig')
    pd.set_option('display.width', 200); print(out.round(4).to_string(index=False))

if __name__ == '__main__':
    main()
