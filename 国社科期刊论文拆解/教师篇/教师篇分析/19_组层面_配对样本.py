# -*- coding: utf-8 -*-
"""教师篇 组层面补充分析（配对样本）：见《教师篇研究设计_个体层面修订_20261212》第六部分。

与 10_组层面跨语言一致性.py（第三稿，汉语 117 人、英语 116 人）的方法相同，只有三处不同：
  1. 只用 07_汉英个体配对表.csv 纳入的 94 人；每人的汉语答卷取汉语编号、英语答卷取英语编号。
  2. 组别按英语答卷填写的年龄（汉英两种语言用同一组别）；每组抽 20 人（老年组人数），汉英两种语言抽同一批人。
  3. 置换检验以人为单位：每个人的汉、英答卷一起随机分到四组（保持各组人数）。
输出：结果/组层面配对_指标_组x刺激词.csv、结果/组层面配对_检验.csv、结果/组层面配对_描述.csv、结果/组层面配对_有译词比例.csv
运行：python3 19_组层面_配对样本.py（N_PERM、K 可用环境变量调整）
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from importlib import import_module
m = import_module('10_组层面跨语言一致性')
GROUPS = m.GROUPS
m.SUB = 20

def prepare():
    d, vec = m.load_data()
    pair = pd.read_csv(os.path.join(HERE, '..', '教师篇数据', '07_汉英个体配对表.csv'), dtype=str)
    pair = pair[pair['纳入'] == '是']
    zmap = dict(zip(pair['汉语编号'], pair['配对编号'])); emap = dict(zip(pair['英语编号'], pair['配对编号']))
    z = d[(d['语言'] == '汉语') & d['被试编号'].isin(zmap)].copy(); z['被试编号'] = z['被试编号'].map(zmap)
    e = d[(d['语言'] == '英语') & d['被试编号'].isin(emap)].copy(); e['被试编号'] = e['被试编号'].map(emap)
    d2 = pd.concat([z, e])
    m.load_data = lambda: (d2, vec)                      # 让 10 号脚本的 prepare 读配对后的数据
    persons, _, _, cues, pos, data = ORIG_PREPARE()
    gmap = pair.set_index('配对编号')['组别']
    g = np.array([GROUPS.index(gmap[p]) for p in persons])
    return persons, g, g.copy(), cues, pos, data

ORIG_PREPARE = m.prepare
m.prepare = prepare

_compute = m.compute
def compute(gz, ge, data, rng, n_draw):
    """汉英抽同一批人：只按 gz 抽样，英语用同一抽样矩阵。"""
    G = m.draw_members(gz, rng, n_draw)
    res = {'词汇': [[], [], []], '语义': [[], [], []]}
    for x in data:
        lex, sem = m.cell_values(G, G, x)
        for name, C in (('词汇', lex), ('语义', sem)):
            for k, v in enumerate(m.index_from_cells(C)): res[name][k].append(v.mean(0))
    return {n: tuple(np.array(v).T for v in vals) for n, vals in res.items()}
m.compute = compute

_shuffle = m.shuffle
_state = {}
def shuffle(labels, rng):
    """以人为单位：同一次置换中汉语、英语用同一组打乱结果（10 号脚本先后对 gz、ge 各调用一次）。"""
    key = id(rng)
    if _state.get('pending') is None:
        out = _shuffle(labels, rng); _state['pending'] = out; return out
    out = _state.pop('pending'); return out
m.shuffle = shuffle

# 输出文件名改为 组层面配对_*
_to_csv = pd.DataFrame.to_csv
def to_csv(self, path=None, *a, **k):
    if isinstance(path, str) and os.path.basename(path).startswith('组层面_'):
        path = os.path.join(os.path.dirname(path), os.path.basename(path).replace('组层面_', '组层面配对_'))
    return _to_csv(self, path, *a, **k)
pd.DataFrame.to_csv = to_csv

if __name__ == '__main__':
    m.main()
