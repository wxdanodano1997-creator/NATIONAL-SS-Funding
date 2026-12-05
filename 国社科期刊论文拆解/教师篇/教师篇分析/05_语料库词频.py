# -*- coding: utf-8 -*-
"""教师篇 反应词词频：以反应整体为单位，在 OpenSubtitles2018 字幕语料中实际计数（12月5日起的主分析做法）。

依据：
  - 以反应整体为分析单位（蓝图第四部分）；多词表达的整串频率有心理现实性（Arnon & Snider, 2010），
    以整串在大型语料中的出现频率衡量多词表达（Jolsvai, McCauley & Christiansen, 2013）。
  - 语料：OPUS 的 OpenSubtitles2018 单语语料（Lison, Tiedemann & Kouylekov, 2018），与 SUBTLEX 同属影视字幕。
  - Zipf = log10[(频次+1)/(语料百万词数+词型百万数)] + 3（van Heuven et al., 2014）。
计数规则（两种语言相同）：
  - 语料先分词（汉语：繁体统一转简体后用 jieba 精确模式；英语：转小写后按字母串切分），标点处断开；
  - 一个反应的频次 = 语料中"相连的若干个词合起来恰好等于该反应"的次数。单个词即词频；多词表达即整串频率。
    因此"水"只在"水"作为独立的词出现时计数，"水果"中的"水"不计。
  - 两种语言的语料规模相同：英语语料（约24亿词次）是汉语（约0.84亿词次）的29倍，若直接使用，同样"未出现"的
    反应在两种语言中会得到不同的 Zipf 值（平滑后的最低值取决于语料规模），干扰年龄 × 语言的比较。
    因此英语语料按行系统抽样（每 EN_K=29 行取第1行），使两种语言的词次规模相当、测量精度相同。
  - 同时统计词向量所用各词的频次，供 RQ2、RQ3 的词频协变量使用（与向量的构成一致：整词用整词，实词平均用各实词的平均）。
输入：OPUS_DIR 下的 zh_cn.txt.gz、en.txt.gz（来自 https://object.pouta.csc.fi/OPUS-OpenSubtitles/v2018/mono/，不进仓库）
输出：资源/语料库词频.csv（每个计数对象的频次与 Zipf）、资源/语料库信息.csv；并在 资源/反应表示与词频.csv 中写入两列：
      Zipf_反应整体（结果变量"反应词词频"）、Zipf_向量词（协变量）
运行：python3 05_语料库词频.py
"""
import os, re, gzip, importlib.util, collections
from multiprocessing import Pool
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OPUS_DIR = os.environ.get('OPUS_DIR', '/tmp/claude-0/opus')
NW = int(os.environ.get('N_WORKERS', 4))
EN_K = int(os.environ.get('EN_K', 29))          # 英语语料系统抽样间隔
spec = importlib.util.spec_from_file_location('r01', os.path.join(HERE, '01_资源准备.py'))
r01 = importlib.util.module_from_spec(spec); spec.loader.exec_module(r01)
KEEP_ZH = re.compile(r'[一-鿿a-z0-9]')
EN_SEG = re.compile(r"[.,;:!?\"()\[\]{}…—–/\\]+|--+| - ")       # 英语的断句标点：多词表达不跨越这些标点
EN_TOK = re.compile(r"[a-z0-9]+(?:'[a-z]+)*")

# ---------- 计数对象 ----------
def targets():
    d = pd.read_csv(r01.DATA); d = d[d['反应状态'] == '有效']
    rep = pd.read_csv(os.path.join(HERE, '资源', '反应表示与词频.csv'))
    resp_units, vec_units = {}, {}
    for r in rep.itertuples(index=False):
        lang = 'zh' if r.语言 == '汉语' else 'en'
        resp_units[(r.语言, r.反应)] = unit(lang, r.反应)
        if r.向量方式 == '整词':
            vec_units[(r.语言, r.反应)] = [unit(lang, r.反应)]
        elif r.向量方式 == '实词平均':
            used = set(str(r.向量所用词).split('|'))
            toks = [t for t in r01.tokens(lang, r.反应) if t in used or r01.s2t.convert(t) in used]
            vec_units[(r.语言, r.反应)] = [unit(lang, t) for t in toks]
    return rep, resp_units, vec_units

def unit(lang, s):
    """计数用的形式：汉语为去掉空白后的字符串；英语为词的元组。"""
    if lang == 'zh': return re.sub(r'\s+', '', s.lower())
    return tuple(EN_TOK.findall(s.lower()))

# ---------- 语料计数（各进程处理第 w, w+NW, ... 行） ----------
def count_worker(args):
    lang, w, tset, pset = args
    import jieba; from opencc import OpenCC
    jieba.setLogLevel(60); jieba.initialize(); cc = OpenCC('t2s')
    hits, uni, n_tok, n_line = collections.Counter(), collections.Counter(), 0, 0
    fn = os.path.join(OPUS_DIR, 'zh_cn.txt.gz' if lang == 'zh' else 'en.txt.gz')
    with gzip.open(fn, 'rt', encoding='utf-8', errors='replace') as f:
        for i, line in enumerate(f):
            if lang == 'en':
                if i % EN_K != 0 or (i // EN_K) % NW != w: continue
            elif i % NW != w: continue
            n_line += 1
            if lang == 'zh':
                segs, cur = [], []
                for t in jieba.lcut(cc.convert(line.strip().lower())):
                    if KEEP_ZH.search(t) and not t.isspace(): cur.append(t.strip())
                    elif cur: segs.append(cur); cur = []
                if cur: segs.append(cur)
                for sg in segs:
                    uni.update(sg); n_tok += len(sg)
                    for a in range(len(sg)):
                        s = ''
                        for b in range(a, len(sg)):
                            s += sg[b]
                            if s not in pset: break
                            if s in tset: hits[s] += 1
            else:
                for part in EN_SEG.split(line.lower()):
                    sg = EN_TOK.findall(part)
                    if not sg: continue
                    uni.update(sg); n_tok += len(sg)
                    for a in range(len(sg)):
                        if (sg[a],) not in pset: continue
                        for b in range(a, len(sg)):
                            s = tuple(sg[a:b + 1])
                            if s not in pset: break
                            if s in tset: hits[s] += 1
    return hits, uni, n_tok, n_line

def count_corpus(lang, units):
    tset = set(units)
    pset = set()
    for u in tset:
        for k in range(1, len(u) + 1): pset.add(u[:k])
    with Pool(NW) as p:
        res = p.map(count_worker, [(lang, w, tset, pset) for w in range(NW)])
    hits, uni = collections.Counter(), collections.Counter()
    n_tok = n_line = 0
    for h, u, n, l in res:
        hits.update(h); uni.update(u); n_tok += n; n_line += l
    return hits, n_tok, len(uni), n_line

def main():
    rep, resp_units, vec_units = targets()
    info, rows, Z = [], [], {}
    for lang, L in (('zh', '汉语'), ('en', '英语')):
        units = {u for (l, _), u in resp_units.items() if l == L} | {u for (l, _), us in vec_units.items() if l == L for u in us}
        units = {u for u in units if u}
        hits, N, T, n_line = count_corpus(lang, units)
        denom = (N + T) / 1e6
        info.append({'语言': L, '语料': 'OpenSubtitles2018 单语（zh_cn，全部）' if lang == 'zh' else f'OpenSubtitles2018 单语（en，每{EN_K}行取1行）', '行数': n_line, '词次N': N, '词型T': T})
        for u in units:
            c = hits.get(u, 0); z = np.log10((c + 1) / denom) + 3
            Z[(L, u)] = z
            rows.append({'语言': L, '计数对象': u if lang == 'zh' else ' '.join(u), '频次': c, 'Zipf': round(float(z), 4)})
        Z[(L, ())] = Z[(L, '')] = np.nan
        print(L, 'N', N, 'T', T, '计数对象', len(units))
    pd.DataFrame(rows).sort_values(['语言', '频次'], ascending=[True, False]).to_csv(
        os.path.join(HERE, '资源', '语料库词频.csv'), index=False, encoding='utf-8-sig')
    pd.DataFrame(info).to_csv(os.path.join(HERE, '资源', '语料库信息.csv'), index=False, encoding='utf-8-sig')
    rep['Zipf_反应整体'] = [round(float(Z[(r.语言, resp_units[(r.语言, r.反应)])]), 4) for r in rep.itertuples(index=False)]
    rep['Zipf_向量词'] = [round(float(np.mean([Z[(r.语言, u)] for u in vec_units[(r.语言, r.反应)]])), 4)
                         if (r.语言, r.反应) in vec_units and vec_units[(r.语言, r.反应)] else np.nan for r in rep.itertuples(index=False)]
    rep = rep.rename(columns={'Zipf': 'Zipf_SUBTLEX（旧，仅供对照）', '词频方式': 'SUBTLEX取值方式（旧）'})
    rep.to_csv(os.path.join(HERE, '资源', '反应表示与词频.csv'), index=False, encoding='utf-8-sig')

if __name__ == '__main__':
    main()
