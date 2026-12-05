# -*- coding: utf-8 -*-
"""教师篇 参照资源核查（应用户要求，判断结果是否由所选参照资源造成；不属于论文的确认性分析）。

注意：本脚本于12月5日针对当时的主分析（词频取自 SUBTLEX）运行，结果/核查_* 反映的是那一版。
此后主分析的词频改为 OpenSubtitles2018 语料库实际计数（05_语料库词频.py），本脚本不再重跑，仅作记录。

做法：换一种参照资源，其余步骤完全不变，重跑 02、03，看结论是否改变。
  核查A 词频：SUBTLEX（字幕语料）→ wordfreq（维基、字幕、新闻、图书、网页、社交媒体的综合词频）
  核查B 词向量：fastText 维基百科对齐向量 → fastText Common Crawl 向量（Grave et al., 2018，网页语料，词表更大）
        Common Crawl 向量未做跨语言对齐，只看各语言内部的年龄效应；语言主效应不比较
  核查A2 词频只计词频库整词收录的反应（组合词、短语和未收录词不计），其余同主分析
  核查C 测量信度：各指标的分半信度（奇数／偏数刺激词），看指标本身的噪声是否大到掩盖年龄差异
输出：结果/核查_*/ 与 结果/核查_汇总.csv
运行：python3 04_参照资源核查.py  （之后由本脚本调用 02 与 03）
"""
import os, io, gzip, shutil, subprocess, importlib.util, urllib.request
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.environ.get('CHECK_TMP', '/tmp/claude-0/check')            # 临时资源（不进仓库）
spec = importlib.util.spec_from_file_location('r01', os.path.join(HERE, '01_资源准备.py'))
r01 = importlib.util.module_from_spec(spec); spec.loader.exec_module(r01)
GROUPS = ['青年', '中青年', '中年', '老年']

def build_rep(lookup, zipf, has_whole):
    """与 01 相同的表示规则：整词优先；否则去虚词后取实词平均。lookup/zipf 由所用资源决定。"""
    d = pd.read_csv(r01.DATA); d = d[d['反应状态'] == '有效']
    d['lang'] = d['语言'].map({'汉语': 'zh', '英语': 'en'})
    rows, used = [], {'zh': set(), 'en': set()}
    for lang, resp in d[['lang', '清理后反应']].drop_duplicates().itertuples(index=False):
        k = lookup(lang, resp)
        if k is not None: vway, vw = '整词', [k]
        else:
            vw = [x for x in (lookup(lang, t) for t in r01.tokens(lang, resp)) if x is not None]
            vway = '实词平均' if vw else '无'
        used[lang].update(vw)
        if has_whole(lang, resp): fz = zipf(lang, resp)
        else: fz = float(np.mean([zipf(lang, t) for t in r01.tokens(lang, resp)]))
        rows.append({'语言': {'zh': '汉语', 'en': '英语'}[lang], '反应': resp, '向量方式': vway,
                     '向量所用词': '|'.join(vw), 'Zipf': round(float(fz), 4)})
    return pd.DataFrame(rows), used

def run_pipeline(rep_dir, out_dir):
    env = dict(os.environ, REP_DIR=rep_dir, OUT_DIR=out_dir, LC_ALL='C.UTF-8', LANG='C.UTF-8')
    subprocess.run(['python3', os.path.join(HERE, '02_指标与置换检验.py')], env=env, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['Rscript', os.path.join(HERE, '03_混合模型.R')], env=env, check=True, stdout=subprocess.DEVNULL)

# ---------- 核查A：词频改用 wordfreq ----------
def check_freq():
    from wordfreq import zipf_frequency
    main = pd.read_csv(os.path.join(HERE, '资源', '反应表示与词频.csv'))
    def zf(lang, w):
        z = zipf_frequency(w, lang)
        return z if z > 0 else 1.0          # 未收录词取 wordfreq 的最低报告值
    out = []
    for r in main.itertuples(index=False):
        lang = 'zh' if r.语言 == '汉语' else 'en'
        z = zipf_frequency(r.反应, lang)
        if z == 0: z = float(np.mean([zf(lang, t) for t in r01.tokens(lang, r.反应)]))
        out.append(round(z, 4))
    alt = main.copy(); alt['Zipf'] = out
    rd = os.path.join(TMP, '词频wordfreq'); os.makedirs(rd, exist_ok=True)
    alt.to_csv(os.path.join(rd, '反应表示与词频.csv'), index=False, encoding='utf-8-sig')
    shutil.copy(os.path.join(HERE, '资源', '词向量_本研究用词.npz'), rd)
    r = np.corrcoef(main['Zipf'], alt['Zipf'])[0, 1]
    print('两种词频的相关', round(r, 3))
    run_pipeline(rd, os.path.join(HERE, '结果', '核查_词频wordfreq'))
    return r

# ---------- 核查A2：词频只计整词收录的反应 ----------
def check_freq_listed():
    out = os.path.join(HERE, '结果', '核查_词频仅整词'); os.makedirs(out, exist_ok=True)
    c = pd.read_csv(os.path.join(HERE, '结果', 'C_指标_被试x刺激词.csv'))
    d = pd.read_csv(r01.DATA); d = d[(d['反应状态'] == '有效') & (d['同题重复'] != '是')]
    rep = pd.read_csv(os.path.join(HERE, '资源', '反应表示与词频.csv')).rename(columns={'反应': '清理后反应'})
    m = d.merge(rep, on=['语言', '清理后反应']); m = m[m['词频方式'] == '整词']
    f = m.groupby(['被试编号', '语言', '刺激词_英'])['Zipf'].mean().rename('反应词词频').reset_index()
    c = c.drop(columns='反应词词频').merge(f, on=['被试编号', '语言', '刺激词_英'], how='left')
    c.to_csv(os.path.join(out, 'C_指标_被试x刺激词.csv'), index=False, encoding='utf-8-sig')
    env = dict(os.environ, OUT_DIR=out, LC_ALL='C.UTF-8', LANG='C.UTF-8')
    subprocess.run(['Rscript', os.path.join(HERE, '03_混合模型.R')], env=env, check=True, stdout=subprocess.DEVNULL)

# ---------- 核查B：词向量改用 Common Crawl ----------
CC_URL = 'https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.{}.300.vec.gz'
CC_KEEP = {'zh': 2_000_000, 'en': 1_000_000}
def cc_vectors(lang):
    vd = os.path.join(TMP, 'cc'); os.makedirs(vd, exist_ok=True)
    fn = os.path.join(vd, f'{lang}.npy')
    if not os.path.exists(fn):
        f = io.TextIOWrapper(gzip.GzipFile(fileobj=urllib.request.urlopen(CC_URL.format(lang))), encoding='utf-8', errors='replace')
        n, dim = map(int, f.readline().split()); words, vecs = [], []
        for i, line in enumerate(f):
            if i >= CC_KEEP[lang]: break
            p = line.rstrip('\n').rstrip(' ').split(' ')
            if len(p) != dim + 1: continue
            words.append(p[0]); vecs.append(np.asarray(p[1:], dtype=np.float32))
        np.save(fn, np.vstack(vecs)); open(os.path.join(vd, f'{lang}.words'), 'w', encoding='utf-8').write('\n'.join(words))
    words = open(os.path.join(vd, f'{lang}.words'), encoding='utf-8').read().split('\n')
    idx = {}
    for i, w in enumerate(words): idx.setdefault(w, i)
    return idx, np.load(fn, mmap_mode='r')

def check_vec():
    V = {l: cc_vectors(l) for l in ('zh', 'en')}
    def lookup(lang, w):
        idx = V[lang][0]
        if w in idx: return w
        if lang == 'zh':
            t = r01.s2t.convert(w)
            if t in idx: return t
        return None
    cnt, zipf = r01.load_freq()
    rep, used = build_rep(lookup, zipf, lambda lang, w: w in cnt[lang])
    rd = os.path.join(TMP, '向量cc'); os.makedirs(rd, exist_ok=True)
    rep.to_csv(os.path.join(rd, '反应表示与词频.csv'), index=False, encoding='utf-8-sig')
    save = {}
    for lang in ('zh', 'en'):
        idx, M = V[lang]; w = sorted(used[lang])
        save[f'words_{lang}'] = np.array(w); save[f'vecs_{lang}'] = np.vstack([M[idx[x]] for x in w]).astype(np.float32)
    np.savez_compressed(os.path.join(rd, '词向量_本研究用词.npz'), **save)
    # 覆盖率（按组 × 语言）
    d = pd.read_csv(r01.DATA); d = d[d['反应状态'] == '有效']
    m = d.merge(rep.rename(columns={'反应': '清理后反应'}), on=['语言', '清理后反应'])
    cov = m.groupby(['语言', '组别'])['向量方式'].apply(lambda s: (s != '无').mean()).unstack()[GROUPS].round(4)
    out = os.path.join(HERE, '结果', '核查_向量cc'); os.makedirs(out, exist_ok=True)
    cov.to_csv(os.path.join(out, '覆盖率.csv'), encoding='utf-8-sig'); print(cov)
    run_pipeline(rd, out)

# ---------- 核查C：分半信度 ----------
def split_half(res_dir):
    c = pd.read_csv(os.path.join(res_dir, 'C_指标_被试x刺激词.csv'))
    cues = sorted(c['刺激词_英'].unique()); half = {q: i % 2 for i, q in enumerate(cues)}
    c['半'] = c['刺激词_英'].map(half); rows = []
    for col in ['个体间词汇离散', '个体内语义离散', '反应词词频']:
        for L in ['汉语', '英语']:
            x = c[c['语言'] == L].groupby(['被试编号', '半'])[col].mean().unstack()
            r = x[0].corr(x[1]); rows.append({'指标': col, '语言': L, '分半相关': round(r, 3), '信度（Spearman-Brown）': round(2 * r / (1 + r), 3)})
    return pd.DataFrame(rows)

# ---------- 汇总 ----------
def summarize():
    keys = ['年龄线性趋势（两语平均）', '老年对其余三组（两语平均）', '年龄线性趋势 × 语言（汉−英）', '老年对其余三组 × 语言（汉−英）',
            '汉语内：年龄线性趋势', '汉语内：老年对其余三组', '英语内：年龄线性趋势', '英语内：老年对其余三组']
    files = {'RQ2 个体间语义离散': ('D2_RQ2_置换检验.csv', 'p（双侧，置换）'), 'RQ3 个体内语义离散': ('D3_RQ3_混合模型.csv', 'p'),
             '反应词词频': ('D4_词频_混合模型.csv', 'p')}
    srcs = {'主分析（SUBTLEX＋维基对齐向量）': os.path.join(HERE, '结果'), '核查A（wordfreq词频）': os.path.join(HERE, '结果', '核查_词频wordfreq'),
            '核查A2（词频仅整词）': os.path.join(HERE, '结果', '核查_词频仅整词'),
            '核查B（Common Crawl向量）': os.path.join(HERE, '结果', '核查_向量cc')}
    rows = []
    for ind, (fn, pc) in files.items():
        for src, dr in srcs.items():
            if src.startswith('核查A2') and ind != '反应词词频': continue
            t = pd.read_csv(os.path.join(dr, fn), encoding='utf-8-sig').set_index('检验')
            for k in keys:
                rows.append({'指标': ind, '资源': src, '检验': k, '估计值': round(t.at[k, '估计值'], 4), 'p': round(t.at[k, pc], 4)})
    s = pd.DataFrame(rows); s.to_csv(os.path.join(HERE, '结果', '核查_汇总.csv'), index=False, encoding='utf-8-sig')
    rel = pd.concat([split_half(os.path.join(HERE, '结果')).assign(资源='主分析'),
                     split_half(os.path.join(HERE, '结果', '核查_向量cc')).assign(资源='Common Crawl向量')])
    rel.to_csv(os.path.join(HERE, '结果', '核查_分半信度.csv'), index=False, encoding='utf-8-sig')
    print(s.pivot_table(index=['指标', '检验'], columns='资源', values='p').round(3).to_string()); print(rel.to_string(index=False))

if __name__ == '__main__':
    import sys
    step = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if step in ('freq', 'all'): check_freq()
    if step in ('listed', 'all'): check_freq_listed()
    if step in ('vec', 'all'): check_vec()
    if step in ('sum', 'all'): summarize()
