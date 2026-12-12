# -*- coding: utf-8 -*-
"""教师篇 个体间词汇离散的年龄差异（配对样本 94 人）：用于对照个体层面与组层面的结果
（见《教师篇研究设计_个体层面修订_20261212》第六部分：组层面变化有多少来自组内各人之间的差异）。
方法与 11_词汇离散_语言内.py 相同（每人 × 每个刺激词：1 − 同组其他人中写出此人首个反应的比例；
置换检验 10,000 次，保持各组人数），只是：只用 07_汉英个体配对表.csv 纳入的 94 人，两种语言都按英语答卷填写的年龄分组。
输出：结果/词汇离散_配对样本_检验.csv
运行：python3 20_词汇离散_配对样本.py
"""
import os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from importlib import import_module
m = import_module('11_词汇离散_语言内')

pair = pd.read_csv(os.path.join(HERE, '..', '教师篇数据', '07_汉英个体配对表.csv'), dtype=str)
pair = pair[pair['纳入'] == '是']
GMAP = pair.set_index('配对编号')['组别'].to_dict()
m.sheet_group = lambda p: GMAP[p]
_read = pd.read_csv
def read_csv(path, *a, **k):
    d = _read(path, *a, **k)
    if str(path).endswith('04_反应数据_清理后.csv'):
        zmap = dict(zip(pair['汉语编号'], pair['配对编号'])); emap = dict(zip(pair['英语编号'], pair['配对编号']))
        z = d[(d['语言'] == '汉语') & d['被试编号'].isin(zmap)].copy(); z['被试编号'] = z['被试编号'].map(zmap)
        e = d[(d['语言'] == '英语') & d['被试编号'].isin(emap)].copy(); e['被试编号'] = e['被试编号'].map(emap)
        d = pd.concat([z, e]); d['组别'] = d['被试编号'].map(GMAP)
    return d
pd.read_csv = read_csv
_to_csv = pd.DataFrame.to_csv
pd.DataFrame.to_csv = lambda self, path=None, *a, **k: _to_csv(self, str(path).replace('词汇离散_语言内_检验', '词汇离散_配对样本_检验'), *a, **k)

if __name__ == '__main__':
    m.main()
