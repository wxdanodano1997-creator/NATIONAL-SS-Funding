# -*- coding: utf-8 -*-
"""教师篇 汉英数据配对核查（2026年12月8日，跨语言一致性步骤C之后发现问题而补做）。

背景：教师汉语、英语联想数据来自两个文件（结项核心数据 04、05），汉语文件只有行号，没有编号、姓名和背景信息；
清理脚本按"同一年龄段工作表内的行号"把两者配成同一被试。本脚本检验这一配对是否成立。

逻辑：同一个人如果在汉语里写了少见的反应（全体中至多 2 人写过），在英语里写出它的译词的概率应高于随机。
  统计"稀有译词对"（汉、英两边各至多 2 人写过）中，写汉语的人和写英语的人是同一被试的次数，与随机期望比较。
  学生数据的汉英两表都有姓名，可以可靠配对，作为对照：方法若有效，学生应明显高于随机。
另报告反应长度（汉语按字数、英语按词数）的被试层面跨语言相关：长度在各语言内很稳定，同一人应有正相关。
输入：结项核心数据 06_全部年龄组WA合并数据.xlsx；CC-CEDICT（CEDICT_ZIP，同 06 脚本）；教师另用 资源/译词判定表.csv
运行：python3 09_汉英配对核查.py
"""
import os, re, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from importlib import import_module
m6 = import_module('06_译词候选')
RAW = os.path.join(HERE, '..', '..', '..', '国社科结项报告核心数据', '01_原始与预处理数据', '06_全部年龄组WA合并数据.xlsx')
CUES = pd.read_csv(os.path.join(HERE, '..', '教师篇数据', '02_刺激词对照表.csv'))
Z2E = dict(zip(CUES['刺激词_汉'], CUES['刺激词_英']))

def longform(df, key):
    rc = [c for c in df.columns if re.search(r'-\d$', str(c))]
    out = [(str(r[key]).strip(), re.sub(r'-\d$', '', c), str(r[c]).strip())
           for _, r in df.iterrows() for c in rc if pd.notna(r[c]) and str(r[c]).strip()]
    return pd.DataFrame(out, columns=['id', 'cue', 'resp'])

def rare_pairs(z, e, is_pair, N):
    gz = z.groupby(['cue', 'resp'])['id'].apply(set).to_dict(); ge = e.groupby(['cue', 'resp'])['id'].apply(set).to_dict()
    es = e.groupby('cue')['resp'].apply(set).to_dict()
    n = hit = 0; exp = 0.0
    for (c, zr), a in gz.items():
        if len(a) > 2: continue
        for er in es.get(c, ()):
            b = ge[(c, er)]
            if len(b) <= 2 and is_pair(c, zr, er):
                n += 1; hit += bool(a & b); exp += 1 - (1 - len(a) * len(b) / N)
    return n, hit, exp

def main():
    zh2en = m6.load_cedict()
    by_dict = lambda c, zr, er: bool(m6.en_forms(er) & zh2en.get(zr, set()))
    tab = pd.read_csv(os.path.join(HERE, '资源', '译词判定表.csv'), dtype=str)
    T = set(zip(tab.loc[tab['判定'] == '1', '刺激词_英'], tab.loc[tab['判定'] == '1', '汉语反应'], tab.loc[tab['判定'] == '1', '英语反应']))
    rows = []
    for label, zs, es, key in [('大学生（按姓名配对）', '大一大三汉语-39人', '大一大三英语-39人', '姓名'),
                               ('中学生（按姓名配对）', '初二高二汉语-88人', '初二高二英语-88人', '姓名'),
                               ('教师（按行号配对）', '中老年汉语-117人', '中老年英语-117人', '编号')]:
        z = longform(pd.read_excel(RAW, zs, dtype=str), key); e = longform(pd.read_excel(RAW, es, dtype=str), key)
        z['cue'] = z['cue'].map(Z2E); e['resp'] = e['resp'].str.lower()
        ids = sorted(set(z['id']) & set(e['id'])); z = z[z['id'].isin(ids)]; e = e[e['id'].isin(ids)]
        zl = z.groupby('id')['resp'].apply(lambda s: s.str.len().mean())
        el = e.groupby('id')['resp'].apply(lambda s: s.str.split().str.len().mean())
        n, hit, exp = rare_pairs(z, e, by_dict, len(ids))
        rows.append(dict(样本=label, 人数=len(ids), 译词判定='CC-CEDICT 自动匹配', 稀有译词对=n, 同一人=hit,
                         随机期望=round(exp, 1), 倍数=round(hit / exp, 2), 反应长度跨语言r=round(np.corrcoef(zl[ids], el[ids])[0, 1], 2)))
    # 教师：用人工核定的译词判定表、清理后数据再算一次
    d = m6.load_data()[0]
    z = d[d['语言'] == '汉语'].rename(columns={'被试编号': 'id', '刺激词_英': 'cue', '清理后反应': 'resp'})[['id', 'cue', 'resp']]
    e = d[d['语言'] == '英语'].rename(columns={'被试编号': 'id', '刺激词_英': 'cue', '清理后反应': 'resp'})[['id', 'cue', 'resp']]
    n, hit, exp = rare_pairs(z, e, lambda c, zr, er: (c, zr, er) in T, d['被试编号'].nunique())
    rows.append(dict(样本='教师（按行号配对，清理后数据）', 人数=d['被试编号'].nunique(), 译词判定='人工核定判定表',
                     稀有译词对=n, 同一人=hit, 随机期望=round(exp, 1), 倍数=round(hit / exp, 2), 反应长度跨语言r=np.nan))
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(HERE, '结果', '核查_汉英配对.csv'), index=False, encoding='utf-8-sig')
    print(out.to_string(index=False))
    # 教师反应长度：各语言内分半信度（组内）与跨语言相关（组内）
    d = d.copy(); d['长度'] = np.where(d['语言'] == '汉语', d['清理后反应'].str.len(), d['清理后反应'].str.split().str.len())
    cues = sorted(d['刺激词_英'].unique()); d['半'] = d['刺激词_英'].map({c: i % 2 for i, c in enumerate(cues)})
    g = d.drop_duplicates('被试编号').set_index('被试编号')['组别']
    t = d.groupby(['被试编号', '语言', '半'])['长度'].mean().unstack(['语言', '半'])
    w = t - t.groupby(g.loc[t.index].values).transform('mean')
    print('教师反应长度（组内）：分半 r 汉语 %.2f、英语 %.2f；跨语言 r %.2f、%.2f' % (
        w[('汉语', 0)].corr(w[('汉语', 1)]), w[('英语', 0)].corr(w[('英语', 1)]),
        w[('汉语', 0)].corr(w[('英语', 1)]), w[('汉语', 1)].corr(w[('英语', 0)])))

if __name__ == '__main__':
    main()
