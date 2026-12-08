# -*- coding: utf-8 -*-
"""教师篇 跨语言一致性（组层面）步骤C′：指标与置换检验（见《教师篇跨语言一致性_分析规划_20261208》第八部分）。

比较单位是"一个年龄组的汉语反应整体"与"一个年龄组的英语反应整体"，不需要个人层面的汉英配对。
组别：汉语按原始工作表的年龄段（汉语答卷没有个人年龄）；英语按被试填写的年龄（即清理后数据的组别）。
每格（汉语组 × 英语组 × 刺激词）：
  词汇：汉→英，把汉语反应按译词判定表（判定为 1）平均分配到英语译词上，与英语实际分布逐词取较小比例相加；
        英→汉同理；两方向平均。
  语义：该汉语组全部反应与该英语组全部反应两两余弦的平均（等于两组单位向量均值的内积）。
指标 = 同组格 − 基线（该组汉语 × 其他三组英语、该组英语 × 其他三组汉语，共 6 格的平均）。
各语言内每组随机抽 27 人，抽 K 次取平均；观测值与每次置换用同样的方法计算。
检验：指标有效性与年龄对比——每种语言内各自打乱组别标签；词类与年龄 × 词类——打乱 30 个刺激词的词类标签。
输出：结果/组层面_指标_组x刺激词.csv、结果/组层面_检验.csv、结果/组层面_描述.csv
运行：python3 10_组层面跨语言一致性.py（N_PERM、K 可用环境变量调整）
"""
import os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from importlib import import_module
load_data = import_module('06_译词候选').load_data
OUT = os.path.join(HERE, '结果')
GROUPS = ['青年', '中青年', '中年', '老年']
POS = {'n.': '名词', 'v.': '动词', 'adj.': '形容词'}
N_PERM = int(os.environ.get('N_PERM', 10000)); K = int(os.environ.get('K', 20)); SUB = 27
SEED = 20261208
LIN = np.array([-1.5, -0.5, 0.5, 1.5]) / 5; OLD = np.array([-1/3, -1/3, -1/3, 1])

def sheet_group(pid):
    i = int(pid[1:])
    return GROUPS[0] if i <= 30 else GROUPS[1] if i <= 60 else GROUPS[2] if i <= 90 else GROUPS[3]

def prepare():
    d, vec = load_data()
    # 两种语言各自的被试（汉语 117 人、英语 116 人：英语 P12 为重复录入已剔除）；不在该语言中的被试组别记为 -1
    persons = sorted(d['被试编号'].unique(), key=lambda s: int(s[1:])); P = len(persons); pix = {p: i for i, p in enumerate(persons)}
    zset = set(d.loc[d['语言'] == '汉语', '被试编号'])
    gz = np.array([GROUPS.index(sheet_group(p)) if p in zset else -1 for p in persons])
    ge_map = d[d['语言'] == '英语'].drop_duplicates('被试编号').set_index('被试编号')['组别']
    ge = np.array([GROUPS.index(ge_map[p]) if p in ge_map.index else -1 for p in persons])
    tab = pd.read_csv(os.path.join(HERE, '资源', '译词判定表.csv'), dtype=str)
    tab = tab[tab['判定'] == '1']
    pos = pd.read_csv(os.path.join(HERE, '..', '教师篇数据', '02_刺激词对照表.csv')).set_index('刺激词_英')['词性'].map(POS)
    cues = sorted(d['刺激词_英'].unique()); data = []
    for c in cues:
        dc = d[d['刺激词_英'] == c]; zc = dc[dc['语言'] == '汉语']; ec = dc[dc['语言'] == '英语']
        zt = sorted(zc['清理后反应'].unique()); et = sorted(ec['清理后反应'].unique())
        zi = {w: i for i, w in enumerate(zt)}; ei = {w: i for i, w in enumerate(et)}
        Cz = np.zeros((P, len(zt))); Ce = np.zeros((P, len(et)))
        for p, w in zip(zc['被试编号'], zc['清理后反应']): Cz[pix[p], zi[w]] += 1
        for p, w in zip(ec['被试编号'], ec['清理后反应']): Ce[pix[p], ei[w]] += 1
        M = np.zeros((len(zt), len(et)))
        for z, e in zip(*[tab.loc[tab['刺激词_英'] == c, k] for k in ('汉语反应', '英语反应')]):
            if z in zi and e in ei: M[zi[z], ei[e]] = 1
        with np.errstate(invalid='ignore', divide='ignore'):
            Mz = np.nan_to_num(M / M.sum(1, keepdims=True)); Me = np.nan_to_num(M.T / M.T.sum(1, keepdims=True))
        dim = len(next(iter(vec.values())))
        Vz = np.zeros((P, dim)); Nz = np.zeros(P); Ve = np.zeros((P, dim)); Ne = np.zeros(P)
        for p, w in zip(zc['被试编号'], zc['清理后反应']):
            if ('汉语', w) in vec: Vz[pix[p]] += vec[('汉语', w)]; Nz[pix[p]] += 1
        for p, w in zip(ec['被试编号'], ec['清理后反应']):
            if ('英语', w) in vec: Ve[pix[p]] += vec[('英语', w)]; Ne[pix[p]] += 1
        data.append(dict(cue=c, Cz=Cz, Ce=Ce, Mz=Mz, Me=Me, M=M, Vz=Vz, Nz=Nz, Ve=Ve, Ne=Ne))
    return persons, gz, ge, cues, np.array([pos[c] for c in cues]), data

def shuffle(labels, rng):
    """只在该语言的被试之间打乱组别标签（保持各组人数）。"""
    out = labels.copy(); m = labels >= 0; out[m] = rng.permutation(labels[m]); return out

def draw_members(labels, rng, n_draw):
    """每次抽样：每组随机抽 SUB 人。返回 (n_draw, 4, P) 的 0/1 矩阵。"""
    P = len(labels); G = np.zeros((n_draw, 4, P))
    idx = [np.where(labels == g)[0] for g in range(4)]
    for k in range(n_draw):
        for g in range(4): G[k, g, rng.choice(idx[g], SUB, replace=False)] = 1
    return G

def cell_values(Gz, Ge, x):
    """Gz, Ge: (D,4,P)。返回词汇、语义 (D,4,4) 矩阵：行 = 汉语组，列 = 英语组。"""
    pz = Gz @ x['Cz']; pz /= pz.sum(-1, keepdims=True)              # (D,4,Tz)
    pe = Ge @ x['Ce']; pe /= pe.sum(-1, keepdims=True)              # (D,4,Te)
    q = pz @ x['Mz']; r = pe @ x['Me']                              # 汉→英 (D,4,Te)、英→汉 (D,4,Tz)
    lex = (np.minimum(q[:, :, None, :], pe[:, None, :, :]).sum(-1) +
           np.minimum(pz[:, :, None, :], r[:, None, :, :]).sum(-1)) / 2
    cz = (Gz @ x['Vz']) / (Gz @ x['Nz'])[..., None]; ce = (Ge @ x['Ve']) / (Ge @ x['Ne'])[..., None]
    sem = cz @ ce.transpose(0, 2, 1)
    return lex, sem

def index_from_cells(C):
    """C: (D,4,4)。返回同组值、基线、指标，各为 (D,4)。"""
    diag = np.diagonal(C, axis1=1, axis2=2)
    rows = (C.sum(2) - diag) / 3; cols = (C.sum(1) - diag) / 3
    base = (rows + cols) / 2
    return diag, base, diag - base

def compute(gz, ge, data, rng, n_draw):
    """返回 dict：词汇/语义 → (同组值, 基线, 指标)，各为 (4, 30)，K 次抽样平均。"""
    Gz = draw_members(gz, rng, n_draw); Ge = draw_members(ge, rng, n_draw)
    res = {'词汇': [[], [], []], '语义': [[], [], []]}
    for x in data:
        lex, sem = cell_values(Gz, Ge, x)
        for name, C in (('词汇', lex), ('语义', sem)):
            for k, v in enumerate(index_from_cells(C)): res[name][k].append(v.mean(0))
    return {n: tuple(np.array(v).T for v in vals) for n, vals in res.items()}

def age_stats(I):
    """I: (4,30) 指标。返回 总体均值、年龄线性、老年对其余三组（三类词平均）。"""
    return np.array([I.mean(), (LIN @ I).mean(), (OLD @ I).mean()])

def class_stats(I, pos):
    M = I.mean(0); L = LIN @ I; O = OLD @ I
    m = lambda v, k: v[pos == k].mean()
    return np.array([m(M, '名词') - m(M, '动词'), m(M, '形容词') - m(M, '名词'), m(M, '形容词') - m(M, '动词'),
                     m(L, '名词') - m(L, '动词'), m(O, '名词') - m(O, '动词')])

def pooled_sd(v, pos, ks):
    x = [v[pos == k] for k in ks]
    return np.sqrt(sum(((a - a.mean()) ** 2).sum() for a in x) / (sum(len(a) for a in x) - len(x)))

def main():
    t0 = time.time(); rng = np.random.default_rng(SEED)
    persons, gz, ge, cues, pos, data = prepare()
    print('各组人数 汉语', np.bincount(gz[gz >= 0]).tolist(), '英语', np.bincount(ge[ge >= 0]).tolist())
    obs = compute(gz, ge, data, rng, K)
    # 指标表
    rows = []
    for gi, g in enumerate(GROUPS):
        for ci, c in enumerate(cues):
            r = dict(组别=g, 刺激词_英=c, 词性=pos[ci])
            for n in ('词汇', '语义'):
                same, base, idx = obs[n]
                r[n + '_同组'] = same[gi, ci]; r[n + '_基线'] = base[gi, ci]; r[n + '_指标'] = idx[gi, ci]
            rows.append(r)
    pd.DataFrame(rows).to_csv(os.path.join(OUT, '组层面_指标_组x刺激词.csv'), index=False, encoding='utf-8-sig')
    # 置换：组别标签（每种语言内各自打乱，保持各组人数）
    null_age = {n: np.zeros((N_PERM, 3)) for n in obs}
    for b in range(N_PERM):
        res = compute(shuffle(gz, rng), shuffle(ge, rng), data, rng, K)
        for n in obs: null_age[n][b] = age_stats(res[n][2])
        if (b + 1) % 1000 == 0: print(f'  组别置换 {b + 1}/{N_PERM}，{time.time() - t0:.0f} 秒', flush=True)
    # 置换：词类标签
    out = []
    names_age = ['总体均值（指标有效性）', '年龄线性趋势（三类词平均）', '老年对其余三组（三类词平均）']
    names_cls = ['名词−动词', '形容词−名词（探索性）', '形容词−动词（探索性）', '年龄线性趋势 × 名词−动词', '老年对其余三组 × 名词−动词']
    for n in obs:
        I = obs[n][2]; a = age_stats(I); L = LIN @ I; O = OLD @ I; M = I.mean(0)
        d_age = [I.mean() / I.mean(0).std(ddof=1), L.mean() / L.std(ddof=1), O.mean() / O.std(ddof=1)]
        for k in range(3):
            p = (np.sum(np.abs(null_age[n][:, k]) >= abs(a[k])) + 1) / (N_PERM + 1)
            out.append(dict(指标=n, 检验=names_age[k], 估计值=a[k], 置换方式='组别标签', p=p, d=d_age[k]))
        cs = class_stats(I, pos); nc = np.array([class_stats(I, rng.permutation(pos)) for _ in range(N_PERM)])
        sds = [pooled_sd(M, pos, ['名词', '动词']), pooled_sd(M, pos, ['形容词', '名词']), pooled_sd(M, pos, ['形容词', '动词']),
               pooled_sd(L, pos, ['名词', '动词']), pooled_sd(O, pos, ['名词', '动词'])]
        for k in range(5):
            p = (np.sum(np.abs(nc[:, k]) >= abs(cs[k])) + 1) / (N_PERM + 1)
            out.append(dict(指标=n, 检验=names_cls[k], 估计值=cs[k], 置换方式='词类标签', p=p, d=cs[k] / sds[k]))
    out = pd.DataFrame(out); out.to_csv(os.path.join(OUT, '组层面_检验.csv'), index=False, encoding='utf-8-sig')
    # 描述：各组 × 词类均值；各组（全员）汉、英反应中有译词的比例
    tbl = pd.DataFrame(rows)
    desc = tbl.groupby(['组别', '词性'], sort=False).mean(numeric_only=True).reset_index()
    share = []
    for gi, g in enumerate(GROUPS):
        hz = nz = he = ne = 0
        for x in data:
            pz = x['Cz'][gz == gi].sum(0); pe = x['Ce'][ge == gi].sum(0)
            hz += pz[(x['M'] @ (pe > 0)) > 0].sum(); nz += pz.sum()
            he += pe[((pz > 0) @ x['M']) > 0].sum(); ne += pe.sum()
        share.append(dict(组别=g, 汉语反应中有同组英语译词的比例=hz / nz, 英语反应中有同组汉语译词的比例=he / ne))
    desc.to_csv(os.path.join(OUT, '组层面_描述.csv'), index=False, encoding='utf-8-sig')
    pd.DataFrame(share).to_csv(os.path.join(OUT, '组层面_有译词比例.csv'), index=False, encoding='utf-8-sig')
    pd.set_option('display.width', 200)
    print(out.round(4).to_string(index=False)); print(desc.round(4).to_string(index=False)); print(pd.DataFrame(share).round(3))
    print(f'用时 {time.time() - t0:.0f} 秒')

if __name__ == '__main__':
    main()
