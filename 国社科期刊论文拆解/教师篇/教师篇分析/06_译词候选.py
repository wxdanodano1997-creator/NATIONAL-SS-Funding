# -*- coding: utf-8 -*-
"""教师篇 跨语言一致性 步骤A：译词候选、人工判定合并、漏判核查样本（见《教师篇跨语言一致性_分析规划_20261208》第三部分）。

候选（同一刺激词下的"汉语反应—英语反应"词对，在反应类型层面判定，不看被试与组别）：
  - 词典匹配：汉语反应是 CC-CEDICT 词条，英语反应（去掉 a/an/the/to/be，还原词形后）是其释义之一；
  - 向量候选：词典未匹配，但在同一刺激词下，两者在对齐词向量空间中互为最近邻（Joulin et al., 2018）。
人工判定写在 资源/译词人工判定.csv（刺激词_英, 汉语反应, 英语反应, 判定, 说明），判定为 1／0／?。
  未列入人工判定文件的词典候选默认为 1、向量候选默认为 0；人工判定文件只需列出与默认不同的和存疑的。
输入：CEDICT_ZIP（默认 /tmp/claude-0/dict/cedict.zip，来自 https://www.mdbg.net/chinese/export/cedict/cedict_1_0_ts_utf-8_mdbg.zip，不进仓库）
输出：资源/译词候选.csv（全部候选）、资源/译词判定表.csv（候选 + 最终判定）、资源/译词漏判核查样本.csv
运行：python3 06_译词候选.py
"""
import os, re, zipfile, collections
import numpy as np, pandas as pd
from lemminflect import getLemma

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, '资源')
CEDICT_ZIP = os.environ.get('CEDICT_ZIP', '/tmp/claude-0/dict/cedict.zip')
ART = re.compile(r'^(to|a|an|the|be) ')
SKIP = re.compile(r'^(CL:|variant of|old variant|see |surname |abbr\. for|used in )')

def load_data():
    d = pd.read_csv(os.path.join(HERE, '..', '教师篇数据', '04_反应数据_清理后.csv'))
    d = d[d['反应状态'] == '有效'].copy()
    rep = pd.read_csv(os.path.join(RES, '反应表示与词频.csv'))
    npz = np.load(os.path.join(RES, '词向量_本研究用词.npz'))
    w2v = {'汉语': dict(zip(npz['words_zh'], npz['vecs_zh'])), '英语': dict(zip(npz['words_en'], npz['vecs_en']))}
    vec = {}
    for r in rep.itertuples(index=False):
        if r.向量方式 != '无':
            v = np.mean([w2v[r.语言][w] for w in str(r.向量所用词).split('|')], axis=0).astype(np.float64)
            vec[(r.语言, r.反应)] = v / np.linalg.norm(v)
    return d, vec

def load_cedict():
    zh2en = collections.defaultdict(set)
    z = zipfile.ZipFile(CEDICT_ZIP)
    for l in z.read(z.namelist()[0]).decode('utf-8').splitlines():
        if l.startswith('#'): continue
        m = re.match(r'(\S+) (\S+) \[[^\]]*\] /(.*)/$', l)
        if not m: continue
        for g in m.group(3).split('/'):
            if SKIP.match(g): continue
            for gg in g.split(';'):
                n = ART.sub('', re.sub(r'\([^)]*\)', '', gg).strip().lower()).strip()
                if n: zh2en[m.group(2)].add(n)        # 以简体词条为键
    return zh2en

def en_forms(e):
    """英语反应的匹配形式：原形、去冠词／to 后的形式，单词另加动词、名词、形容词的词形还原。"""
    e = e.lower().strip(); b = ART.sub('', e).strip(); out = {e, b}
    if b and ' ' not in b:
        for pos in ('VERB', 'NOUN', 'ADJ'): out.update(getLemma(b, upos=pos))
    return {x for x in out if x}

def candidates(d, vec, zh2en):
    cue_zh = d.drop_duplicates('刺激词_英').set_index('刺激词_英')['刺激词_汉'].to_dict()
    rows = []
    for c in sorted(d['刺激词_英'].unique()):
        zs = sorted(set(d[(d.语言 == '汉语') & (d.刺激词_英 == c)]['清理后反应']))
        es = sorted(set(d[(d.语言 == '英语') & (d.刺激词_英 == c)]['清理后反应']))
        zi = [z for z in zs if ('汉语', z) in vec]; ei = [e for e in es if ('英语', e) in vec]
        S = np.array([vec[('汉语', z)] for z in zi]) @ np.array([vec[('英语', e)] for e in ei]).T
        bz, be = S.argmax(1), S.argmax(0)
        mnn = {(zi[a], ei[b]): float(S[a, b]) for a, b in enumerate(bz) if be[b] == a}
        sim = lambda z, e: float(vec[('汉语', z)] @ vec[('英语', e)]) if ('汉语', z) in vec and ('英语', e) in vec else np.nan
        for z in zs:
            g = zh2en.get(z, set())
            for e in es:
                hit = sorted(en_forms(e) & g)
                if hit:
                    rows.append((c, cue_zh[c], z, e, '词典', '|'.join(hit), sim(z, e)))
                elif (z, e) in mnn:
                    rows.append((c, cue_zh[c], z, e, '向量最近邻', '', mnn[(z, e)]))
    return pd.DataFrame(rows, columns=['刺激词_英', '刺激词_汉', '汉语反应', '英语反应', '来源', '匹配的词典释义', '相似度'])

def main():
    d, vec, zh2en = *load_data(), load_cedict()
    cand = candidates(d, vec, zh2en)
    cand['相似度'] = cand['相似度'].round(3)
    cand.to_csv(os.path.join(RES, '译词候选.csv'), index=False, encoding='utf-8-sig')
    key = ['刺激词_英', '汉语反应', '英语反应']
    cand['判定'] = np.where(cand['来源'] == '词典', '1', '0'); cand['说明'] = ''
    man_f = os.path.join(RES, '译词人工判定.csv')
    if os.path.exists(man_f):
        man = pd.read_csv(man_f, dtype=str).fillna('')
        bad = man.merge(cand[key], on=key, how='left', indicator=True); bad = bad[bad['_merge'] == 'left_only']
        assert bad.empty, f'人工判定中有不在候选里的词对：\n{bad[key]}'
        cand = cand.set_index(key); man = man.set_index(key)
        cand.loc[man.index, '判定'] = man['判定']; cand.loc[man.index, '说明'] = man['说明']
        cand = cand.reset_index()
    cand.to_csv(os.path.join(RES, '译词判定表.csv'), index=False, encoding='utf-8-sig')
    # 漏判核查：同一被试、同一刺激词下，不在候选中的汉英反应对，随机抽 300 对
    z = d[d.语言 == '汉语'][['被试编号', '刺激词_英', '清理后反应']]; e = d[d.语言 == '英语'][['被试编号', '刺激词_英', '清理后反应']]
    m = z.merge(e, on=['被试编号', '刺激词_英'], suffixes=('_汉', '_英'))
    m = m.rename(columns={'清理后反应_汉': '汉语反应', '清理后反应_英': '英语反应'})[key].drop_duplicates()
    m = m.merge(cand[key], on=key, how='left', indicator=True); m = m[m['_merge'] == 'left_only'][key]
    s = m.sample(300, random_state=20261208).sort_values(key)
    s['是否译词'] = ''
    s.to_csv(os.path.join(RES, '译词漏判核查样本.csv'), index=False, encoding='utf-8-sig')
    print('候选', len(cand), cand['来源'].value_counts().to_dict(), '判定', cand['判定'].value_counts().to_dict(),
          '；不在候选中的同人词对', len(m))

if __name__ == '__main__':
    main()
