# -*- coding: utf-8 -*-
"""教师篇 步骤C、D1、D2、D5：计算三个指标与反应词词频；RQ1、RQ2 置换检验；短语型反应描述。

输入：../教师篇数据/04_反应数据_清理后.csv；资源/词向量_本研究用词.npz；资源/反应表示与词频.csv（需先运行 05_语料库词频.py）
输出：结果/C_指标_被试x刺激词.csv（RQ1、RQ3、词频，供 03_混合模型.R 使用）
      结果/C_指标_RQ2_组x刺激词.csv
      结果/D1_RQ1_置换检验.csv、结果/D2_RQ2_置换检验.csv
      结果/描述_各组均值.csv、结果/D5_短语型反应比例.csv、结果/D2_词频回归斜率.csv
运行：python3 02_指标与置换检验.py
"""
import os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT_DIR', os.path.join(HERE, '结果'))          # 核查时可改为其他目录
REP_DIR = os.environ.get('REP_DIR', os.path.join(HERE, '资源'))      # 核查时可换用其他参照资源
os.makedirs(OUT, exist_ok=True)
GROUPS = ['青年', '中青年', '中年', '老年']
LANGS = ['汉语', '英语']
B = int(os.environ.get('N_PERM', 10000))  # 置换次数
rng = np.random.default_rng(20261202)

# ---------- 读取 ----------
d = pd.read_csv(os.path.join(HERE, '..', '教师篇数据', '04_反应数据_清理后.csv'))
d = d[d['反应状态'] == '有效'].copy()
rep = pd.read_csv(os.path.join(REP_DIR, '反应表示与词频.csv'))
npz = np.load(os.path.join(REP_DIR, '词向量_本研究用词.npz'))
W2V = {'汉语': dict(zip(npz['words_zh'], npz['vecs_zh'])), '英语': dict(zip(npz['words_en'], npz['vecs_en']))}
# 词频（均来自 OpenSubtitles2018 语料库实际计数，见 05_语料库词频.py）：
#   ZIPF   结果变量"反应词词频"：反应整体的频率
#   ZCOV   协变量：词向量所用各词的平均频率（与向量的构成一致，用于校正低频词向量的噪声）
VEC, ZIPF, ZCOV = {}, {}, {}
for r in rep.itertuples(index=False):
    ZIPF[(r.语言, r.反应)] = r.Zipf_反应整体
    ZCOV[(r.语言, r.反应)] = r.Zipf_向量词
    if r.向量方式 != '无':
        v = np.mean([W2V[r.语言][w] for w in str(r.向量所用词).split('|')], axis=0).astype(np.float64)
        VEC[(r.语言, r.反应)] = v / np.linalg.norm(v)
subj = d[['被试编号', '组别']].drop_duplicates().sort_values('被试编号', key=lambda s: s.str[1:].astype(int)).reset_index(drop=True)
N = len(subj); P = {p: i for i, p in enumerate(subj['被试编号'])}
g_true = subj['组别'].map({g: k for k, g in enumerate(GROUPS)}).to_numpy()
cues = sorted(d['刺激词_英'].unique()); C = len(cues)
cue_zh = d.drop_duplicates('刺激词_英').set_index('刺激词_英')['刺激词_汉'].to_dict()

def onehot(g): return np.eye(4)[g]

# ---------- 数据结构 ----------
first = d.sort_values('反应位置').groupby(['被试编号', '语言', '刺激词_英']).head(1)
FIRST = {(r.被试编号, r.语言, r.刺激词_英): r.清理后反应 for r in first.itertuples(index=False)}
SETS = d.groupby(['被试编号', '语言', '刺激词_英'])['清理后反应'].apply(set).to_dict()

# RQ1：A[c,i,j]=1 表示 i 的首个反应出现在 j 的任一反应中；Vj[c,j]=j 对该刺激词有有效反应；Vi[c,i]=i 有首个反应
RQ1 = {}
for L in LANGS:
    A = np.zeros((C, N, N)); Vi = np.zeros((C, N)); Vj = np.zeros((C, N))
    for c, cue in enumerate(cues):
        for p, i in P.items():
            s = SETS.get((p, L, cue))
            if s: Vj[c, i] = 1
            f = FIRST.get((p, L, cue))
            if f is not None: Vi[c, i] = 1
        for p, i in P.items():
            f = FIRST.get((p, L, cue))
            if f is None: continue
            for q, j in P.items():
                if j != i and f in SETS.get((q, L, cue), ()): A[c, i, j] = 1
    RQ1[L] = (A, Vi, Vj)

def rq1_person(L, g):
    """每人的个体间词汇离散（对刺激词取平均）：1 − 同组其他人中写出该人首个反应的比例。"""
    A, Vi, Vj = RQ1[L]; G = onehot(g)
    num = np.einsum('cij,jk->cik', A, G)[:, np.arange(N), g]              # 同组中共享的人数（A 对角为0）
    den = (Vj @ G)[:, g] - Vj                                            # 同组其他有效人数
    ok = (Vi == 1) & (den > 0)
    sc = np.where(ok, 1 - num / np.where(den > 0, den, 1), np.nan)
    return np.nanmean(sc, axis=0), sc                                    # 被试层面、被试×刺激词

# RQ2：词形不同、都有向量的首个反应对的余弦距离；先按语言在全体被试的反应对上估计距离对词频的斜率（刺激词内）
RQ2, SLOPE = {}, []
for L in LANGS:
    D = np.zeros((C, N, N)); Wt = np.zeros((C, N, N)); F = np.zeros((C, N, N))
    for c, cue in enumerate(cues):
        for p, i in P.items():
            fi = FIRST.get((p, L, cue))
            if fi is None or (L, fi) not in VEC: continue
            for q, j in P.items():
                fj = FIRST.get((q, L, cue))
                if j == i or fj is None or fj == fi or (L, fj) not in VEC: continue
                D[c, i, j] = 1 - VEC[(L, fi)] @ VEC[(L, fj)]
                F[c, i, j] = (ZCOV[(L, fi)] + ZCOV[(L, fj)]) / 2
                Wt[c, i, j] = 1
    iu = np.triu_indices(N, 1)
    dd = np.concatenate([D[c][iu][Wt[c][iu] == 1] for c in range(C)])
    ff = np.concatenate([F[c][iu][Wt[c][iu] == 1] for c in range(C)])
    cc = np.concatenate([np.full(int(Wt[c][iu].sum()), c) for c in range(C)])
    dm = dd - pd.Series(dd).groupby(cc).transform('mean').to_numpy()       # 刺激词内去均值
    fm = ff - pd.Series(ff).groupby(cc).transform('mean').to_numpy()
    b = float((dm @ fm) / (fm @ fm)); fbar = float(ff.mean())
    SLOPE.append({'语言': L, '斜率（每1个Zipf单位）': round(b, 4), '反应对数': len(dd), '平均Zipf': round(fbar, 3),
                  '与词频的相关（刺激词内）': round(float(np.corrcoef(dm, fm)[0, 1]), 3)})
    Dadj = np.where(Wt == 1, D - b * (F - fbar), 0)
    RQ2[L] = (D * Wt, Dadj, Wt)

def rq2_group(L, g, adjusted=True):
    """各组、各刺激词：同组不同被试、词形不同的首个反应对的平均（调整后）余弦距离。返回 (C,4)。"""
    Draw, Dadj, Wt = RQ2[L]; G = onehot(g); X = Dadj if adjusted else Draw
    s = np.einsum('cij,jk,ik->ck', X, G, G); w = np.einsum('cij,jk,ik->ck', Wt, G, G)
    return np.where(w > 0, s / np.where(w > 0, w, 1), np.nan)

# ---------- 统计量 ----------
W_LIN = np.array([-1.5, -0.5, 0.5, 1.5]) / 5     # 线性趋势：相邻两组之间的平均变化量
W_OLD = np.array([-1 / 3, -1 / 3, -1 / 3, 1])    # 老年组 − 其余三组平均
def contrasts(m):
    """m: 4组 × 2语言（汉、英）的组均值。"""
    avg, dif = m.mean(axis=1), m[:, 0] - m[:, 1]
    return {'年龄线性趋势（两语平均）': W_LIN @ avg, '老年对其余三组（两语平均）': W_OLD @ avg,
            '年龄线性趋势 × 语言（汉−英）': W_LIN @ dif, '老年对其余三组 × 语言（汉−英）': W_OLD @ dif,
            '汉语内：年龄线性趋势': W_LIN @ m[:, 0], '汉语内：老年对其余三组': W_OLD @ m[:, 0],
            '英语内：年龄线性趋势': W_LIN @ m[:, 1], '英语内：老年对其余三组': W_OLD @ m[:, 1]}

def gmeans_person(x, g): return np.array([np.nanmean(x[g == k]) for k in range(4)])

def perm_test(stat_fn, lang_obs, lang_null):
    obs = stat_fn(g_true)
    null = {k: np.empty(B) for k in obs}
    for b in range(B):
        s = stat_fn(rng.permutation(g_true))           # 被试在组间随机重新分配，各组人数不变
        for k in obs: null[k][b] = s[k]
    rows = [{'检验': k, '估计值': obs[k], 'p（双侧，置换）': (1 + np.sum(np.abs(null[k]) >= abs(obs[k]) - 1e-12)) / (B + 1)} for k in obs]
    rows.insert(0, {'检验': '语言主效应（汉−英，各组平均）', '估计值': lang_obs,
                    'p（双侧，置换）': (1 + np.sum(np.abs(lang_null) >= abs(lang_obs) - 1e-12)) / (B + 1)})
    return pd.DataFrame(rows)

def signflip(x, wfun):
    """语言主效应：随机翻转每个单位（被试或刺激词）汉−英之差的正负号。"""
    obs = wfun(x); null = np.empty(B)
    for b in range(B): null[b] = wfun(x * rng.choice([-1, 1], size=x.shape[0]))
    return obs, null

# ---------- D1：RQ1 ----------
def stat_rq1(g):
    m = np.column_stack([gmeans_person(rq1_person(L, g)[0], g) for L in LANGS]); return contrasts(m)
p_zh, sc_zh = rq1_person('汉语', g_true); p_en, sc_en = rq1_person('英语', g_true)
diff = p_zh - p_en
def lang_stat_rq1(x): return np.mean([np.nanmean(x[g_true == k]) for k in range(4)])
lo, ln = signflip(diff, lang_stat_rq1)
res1 = perm_test(stat_rq1, lo, ln)
res1.to_csv(os.path.join(OUT, 'D1_RQ1_置换检验.csv'), index=False, encoding='utf-8-sig'); print('RQ1\n', res1.round(4).to_string(index=False))

# ---------- D2：RQ2 ----------
def stat_rq2(g):
    m = np.column_stack([np.nanmean(rq2_group(L, g), axis=0) for L in LANGS]); return contrasts(m)
v_zh, v_en = rq2_group('汉语', g_true), rq2_group('英语', g_true)
cdiff = np.nanmean(v_zh - v_en, axis=1)                                # 每个刺激词：汉−英（各组平均）
lo2, ln2 = signflip(cdiff, np.mean)
res2 = perm_test(stat_rq2, lo2, ln2)
res2.to_csv(os.path.join(OUT, 'D2_RQ2_置换检验.csv'), index=False, encoding='utf-8-sig'); print('RQ2\n', res2.round(4).to_string(index=False))
pd.DataFrame(SLOPE).to_csv(os.path.join(OUT, 'D2_词频回归斜率.csv'), index=False, encoding='utf-8-sig'); print(pd.DataFrame(SLOPE))

# ---------- C：被试 × 刺激词层面的指标（RQ1、RQ3、词频） ----------
rows = []
for L in LANGS:
    sc = sc_zh if L == '汉语' else sc_en
    for p, i in P.items():
        for c, cue in enumerate(cues):
            rows.append({'被试编号': p, '组别': subj.at[i, '组别'], '语言': L, '刺激词_英': cue, '个体间词汇离散': sc[c, i]})
ind = pd.DataFrame(rows)
dd3 = d[d['同题重复'] != '是']
r3 = []
for (p, L, cue), x in dd3.groupby(['被试编号', '语言', '刺激词_英']):
    resp = list(x['清理后反应'])
    zf = np.mean([ZIPF[(L, w)] for w in resp])
    vs = [VEC[(L, w)] for w in resp if (L, w) in VEC]
    zv = np.mean([ZCOV[(L, w)] for w in resp if (L, w) in VEC]) if vs else np.nan
    pr = [1 - vs[a] @ vs[b] for a in range(len(vs)) for b in range(a + 1, len(vs))]
    r3.append({'被试编号': p, '语言': L, '刺激词_英': cue, '个体内语义离散': np.mean(pr) if pr else np.nan, '个体内_反应对数': len(pr),
               '个体内_反应词频': zv, '反应词词频': zf, '有效反应数': len(resp)})
ind = ind.merge(pd.DataFrame(r3), on=['被试编号', '语言', '刺激词_英'], how='left')
ind['年龄'] = ind['被试编号'].map(d.drop_duplicates('被试编号').set_index('被试编号')['年龄'])
ind.to_csv(os.path.join(OUT, 'C_指标_被试x刺激词.csv'), index=False, encoding='utf-8-sig')
r2 = []
for L, v in (('汉语', v_zh), ('英语', v_en)):
    vr = rq2_group(L, g_true, adjusted=False)
    for c, cue in enumerate(cues):
        for k, gname in enumerate(GROUPS):
            r2.append({'语言': L, '刺激词_英': cue, '组别': gname, '个体间语义离散（控制词频）': v[c, k], '个体间语义离散（未调整）': vr[c, k]})
pd.DataFrame(r2).to_csv(os.path.join(OUT, 'C_指标_RQ2_组x刺激词.csv'), index=False, encoding='utf-8-sig')

# ---------- 描述：各组 × 语言均值（标准差） ----------
pl = ind.groupby(['被试编号', '组别', '语言'])[['个体间词汇离散', '个体内语义离散', '反应词词频']].mean().reset_index()
desc = []
for L in LANGS:
    v = v_zh if L == '汉语' else v_en; vr = rq2_group(L, g_true, adjusted=False)
    for k, gname in enumerate(GROUPS):
        x = pl[(pl['语言'] == L) & (pl['组别'] == gname)]
        row = {'语言': L, '组别': gname, '人数': len(x)}
        for col in ['个体间词汇离散', '个体内语义离散', '反应词词频']:
            row[col + '_M'] = x[col].mean(); row[col + '_SD'] = x[col].std()
        row['个体间语义离散（控制词频）_M'] = np.nanmean(v[:, k]); row['个体间语义离散（控制词频）_SD（刺激词间）'] = np.nanstd(v[:, k], ddof=1)
        row['个体间语义离散（未调整）_M'] = np.nanmean(vr[:, k])
        desc.append(row)
desc = pd.DataFrame(desc); desc.to_csv(os.path.join(OUT, '描述_各组均值.csv'), index=False, encoding='utf-8-sig'); print(desc.round(4).to_string(index=False))

# ---------- D5：短语型反应比例 ----------
ph = d.groupby(['语言', '组别'])['短语型反应'].apply(lambda s: (s == '是').mean()).unstack()[GROUPS].round(4)
ph.to_csv(os.path.join(OUT, 'D5_短语型反应比例.csv'), encoding='utf-8-sig'); print(ph)
