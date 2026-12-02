# -*- coding: utf-8 -*-
"""教师篇 步骤B：资源准备（词频、词向量、反应的表示、覆盖率、合理性检查）。

输入：
  ../教师篇数据/04_反应数据_清理后.csv
  词频库（SUBTLEX-US 含 Zipf 版、SUBTLEX-CH-WF），放在 RES_DIR（默认云端临时目录）
  对齐词向量：首次运行时从 fastText 官网流式下载，只在临时目录保存前若干词（不进仓库）
输出（本目录 资源/ 与 结果/）：
  资源/词向量_本研究用词.npz     本研究用到的词的向量（仓库只保存这个小文件）
  资源/反应表示与词频.csv         每个不同反应的向量来源与 Zipf 词频
  结果/B4_覆盖率.csv
  结果/B5_合理性检查_*.csv
运行：python3 01_资源准备.py
"""
import os, re, io, sys, urllib.request
import numpy as np, pandas as pd
import jieba, jieba.posseg as pseg
from opencc import OpenCC

jieba.setLogLevel(60)
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', '教师篇数据', '04_反应数据_清理后.csv')
RES_DIR = os.environ.get('RES_DIR', '/tmp/claude-0/res')       # 词频库
VEC_DIR = os.environ.get('VEC_DIR', '/tmp/claude-0/vec')       # 词向量临时目录（不进仓库）
OUT_RES = os.path.join(HERE, '资源'); OUT = os.path.join(HERE, '结果')
os.makedirs(OUT_RES, exist_ok=True); os.makedirs(OUT, exist_ok=True)
VEC_URL = 'https://dl.fbaipublicfiles.com/fasttext/vectors-aligned/wiki.{}.align.vec'
KEEP = {'zh': 10 ** 7, 'en': 10 ** 6}     # 英语只保留按词频排在前100万的词，汉语全部保留
s2t = OpenCC('s2t')

# ---------- 词向量 ----------
def stream_vectors(lang):
    """流式读取官方 .vec 文件，原始文件不写盘；只保存前 KEEP[lang] 个词到临时目录。"""
    r = urllib.request.urlopen(VEC_URL.format(lang))
    f = io.TextIOWrapper(r, encoding='utf-8', errors='replace')
    n, d = map(int, f.readline().split())
    words, vecs = [], []
    for i, line in enumerate(f):
        if i >= KEEP[lang]: break
        p = line.rstrip('\n').rstrip(' ').split(' ')
        if len(p) != d + 1: continue
        words.append(p[0]); vecs.append(np.asarray(p[1:], dtype=np.float32))
    np.save(os.path.join(VEC_DIR, f'{lang}.npy'), np.vstack(vecs))
    open(os.path.join(VEC_DIR, f'{lang}.words'), 'w', encoding='utf-8').write('\n'.join(words))

def load_vectors(lang):
    os.makedirs(VEC_DIR, exist_ok=True)
    if not os.path.exists(os.path.join(VEC_DIR, f'{lang}.npy')): stream_vectors(lang)
    words = open(os.path.join(VEC_DIR, f'{lang}.words'), encoding='utf-8').read().split('\n')
    M = np.load(os.path.join(VEC_DIR, f'{lang}.npy'), mmap_mode='r')
    idx = {}
    for i, w in enumerate(words):
        idx.setdefault(w, i)          # 同形词取排位靠前（词频较高）的一个
    return idx, M

# ---------- 词频（Zipf；van Heuven et al., 2014：log10[(频次+1)/(语料百万词数+词型百万数)]+3） ----------
def load_freq():
    us = pd.read_excel(os.path.join(RES_DIR, 'SUBTLEX-US frequency list with PoS and Zipf information.xlsx'))
    us['Word'] = us['Word'].astype(str).str.lower()
    us = us.groupby('Word', as_index=False)['FREQcount'].sum()
    ch = pd.read_excel(os.path.join(RES_DIR, 'SUBTLEX-CH-WF.xlsx'), header=None, skiprows=3)
    ch = ch.iloc[:, :2]; ch.columns = ['Word', 'WCount']; ch['Word'] = ch['Word'].astype(str)
    ch = ch.groupby('Word', as_index=False)['WCount'].sum()
    size = {'en': (51.0, len(us) / 1e6),               # SUBTLEX-US：5100万词（官方Zipf值按此计算，已核对）
            'zh': (33.546516, len(ch) / 1e6)}          # SUBTLEX-CH：33,546,516词（文件首行）
    cnt = {'en': dict(zip(us['Word'], us['FREQcount'])), 'zh': dict(zip(ch['Word'], ch['WCount']))}
    def zipf(lang, w):
        n, t = size[lang]
        return np.log10((cnt[lang].get(w, 0) + 1) / (n + t)) + 3
    return cnt, zipf

# ---------- 虚词 ----------
EN_FUNC = set('''a an the this that these those my your his her its our their some any every each
of in on at to for with by from about into onto over under above below between among through during before after
up down out off around across against along without within upon via per like
and or but so nor yet if because as than while though although whether
be is am are was were been being do does did have has had can could will would shall should may might must 's'''.split())
ZH_FUNC_FLAGS = ('u', 'p', 'c', 'y', 'e', 'x', 'w')    # 助词、介词、连词、语气词、叹词、标点

def tokens(lang, s):
    """多词反应切分后去掉虚词；全是虚词时保留原切分。"""
    if lang == 'en':
        t = [w for w in s.split(' ') if w]
        c = [w for w in t if w not in EN_FUNC]
    else:
        t = [(w, f) for w, f in pseg.lcut(s) if w.strip() and not re.fullmatch(r'[\W_]+', w)]
        c = [w for w, f in t if not f.startswith(ZH_FUNC_FLAGS)]
        t = [w for w, f in t]
    return c if c else t

def main():
    d = pd.read_csv(DATA)
    d = d[d['反应状态'] == '有效'].copy()
    d['lang'] = d['语言'].map({'汉语': 'zh', '英语': 'en'})
    cnt, zipf = load_freq()
    V = {l: load_vectors(l) for l in ('zh', 'en')}

    def lookup(lang, w):
        idx, M = V[lang]
        if w in idx: return w
        if lang == 'zh':
            t = s2t.convert(w)
            if t in idx: return t
        return None

    rows, used = [], {'zh': set(), 'en': set()}
    for (lang, resp) in d[['lang', '清理后反应']].drop_duplicates().itertuples(index=False):
        # 向量
        k = lookup(lang, resp)
        if k is not None:
            vway, vwords = '整词', [k]
        else:
            ks = [lookup(lang, t) for t in tokens(lang, resp)]
            ks = [x for x in ks if x is not None]
            vway, vwords = ('实词平均', ks) if ks else ('无', [])
        used[lang].update(vwords)
        # 词频
        if resp in cnt[lang]:
            fway, fz = '整词', zipf(lang, resp)
        else:
            tk = tokens(lang, resp)
            if len(tk) == 1 and tk[0] == resp:
                fway, fz = '未收录（平滑最低值）', zipf(lang, resp)
            else:
                fway, fz = '实词平均', float(np.mean([zipf(lang, t) for t in tk]))
        rows.append({'语言': lang, '反应': resp, '向量方式': vway, '向量所用词': '|'.join(vwords),
                     '词频方式': fway, 'Zipf': round(float(fz), 4)})
    rep = pd.DataFrame(rows)

    # 刺激词（合理性检查用）
    cues = pd.read_csv(os.path.join(HERE, '..', '教师篇数据', '02_刺激词对照表.csv'))
    cues['zh'] = [re.sub('的$', '', c) for c in cues['刺激词_汉']]
    def rep_words(lang, s):
        k = lookup(lang, s)
        if k is not None: return [k]
        return [x for x in (lookup(lang, t) for t in tokens(lang, s)) if x is not None]
    for c in cues['zh']: used['zh'].update(rep_words('zh', c))
    for c in cues['刺激词_英']: used['en'].update(rep_words('en', c))

    # 保存本研究用到的词的向量
    save = {}
    for lang in ('zh', 'en'):
        idx, M = V[lang]; w = sorted(used[lang])
        save[f'words_{lang}'] = np.array(w); save[f'vecs_{lang}'] = np.vstack([M[idx[x]] for x in w]).astype(np.float32)
    np.savez_compressed(os.path.join(OUT_RES, '词向量_本研究用词.npz'), **save)
    rep['语言'] = rep['语言'].map({'zh': '汉语', 'en': '英语'})
    rep.to_csv(os.path.join(OUT_RES, '反应表示与词频.csv'), index=False, encoding='utf-8-sig')

    # ---------- B4 覆盖率 ----------
    m = d.merge(rep.rename(columns={'反应': '清理后反应'}), on=['语言', '清理后反应'])
    m['有向量'] = m['向量方式'] != '无'
    first = m.sort_values('反应位置').groupby(['被试编号', '语言', '刺激词_英']).head(1)
    order = ['青年', '中青年', '中年', '老年']
    cov = []
    for (lang, g), x in m.groupby(['语言', '组别']):
        f = first[(first['语言'] == lang) & (first['组别'] == g)]
        cov.append({'语言': lang, '组别': g, '有效反应数': len(x), '全部反应_有向量比例': round(x['有向量'].mean(), 4),
                    '其中整词比例': round((x['向量方式'] == '整词').mean(), 4), '其中实词平均比例': round((x['向量方式'] == '实词平均').mean(), 4),
                    '首个反应_有向量比例': round(f['有向量'].mean(), 4), '词频_整词收录比例': round((x['词频方式'] == '整词').mean(), 4)})
    cov = pd.DataFrame(cov); cov['组别'] = pd.Categorical(cov['组别'], order); cov = cov.sort_values(['语言', '组别'])
    cov.to_csv(os.path.join(OUT, 'B4_覆盖率.csv'), index=False, encoding='utf-8-sig'); print(cov.to_string(index=False))

    # ---------- B5 合理性检查 ----------
    def vec(lang, w):
        idx, M = V[lang]; ks = rep_words(lang, w)
        return None if not ks else np.mean([np.asarray(M[idx[k]], dtype=np.float64) for k in ks], axis=0)
    def cos(a, b): return float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))
    # (1) 互译刺激词：汉语刺激词与全部英语刺激词的相似度中，其译词的排名
    ok = [vec('zh', a) is not None and vec('en', b) is not None for a, b in zip(cues['zh'], cues['刺激词_英'])]
    if not all(ok): print('刺激词无向量，不参加互译检查：', list(cues.loc[[not o for o in ok], '刺激词_汉']))
    cues = cues[ok].reset_index(drop=True); nc = len(cues)
    Z = np.vstack([vec('zh', c) for c in cues['zh']]); E = np.vstack([vec('en', c) for c in cues['刺激词_英']])
    Zn = Z / np.linalg.norm(Z, axis=1, keepdims=True); En = E / np.linalg.norm(E, axis=1, keepdims=True)
    S = Zn @ En.T
    idx_en, M_en = V['en']; top = np.asarray(M_en[:50000], dtype=np.float32)
    top = top / np.linalg.norm(top, axis=1, keepdims=True); words_en = sorted(idx_en, key=idx_en.get)[:50000]
    nn = Zn.astype(np.float32) @ top.T
    r1 = []
    for i, (cz, ce) in enumerate(zip(cues['zh'], cues['刺激词_英'])):
        r1.append({'汉语刺激词': cz, '英语刺激词': ce, '互译余弦相似度': round(S[i, i], 3),
                   '在全部英语刺激词中的排名': int((S[i] > S[i, i]).sum() + 1),
                   '英语中最近的5个词（前5万高频词）': ', '.join(words_en[j] for j in np.argsort(-nn[i])[:5])})
    r1 = pd.DataFrame(r1); r1.to_csv(os.path.join(OUT, 'B5_合理性检查_互译刺激词.csv'), index=False, encoding='utf-8-sig')
    print('互译排名第1的比例', (r1['在全部英语刺激词中的排名'] == 1).mean(), '平均相似度', r1['互译余弦相似度'].mean().round(3),
          '非互译对平均相似度', round((S.sum() - np.trace(S)) / (nc * (nc - 1)), 3))
    # (2) 典型词对
    pairs = [('en', 'dog', 'cat'), ('en', 'dog', 'puppy'), ('en', 'dog', 'loyal'), ('en', 'dog', 'computer'), ('en', 'dog', 'faith'),
             ('en', 'river', 'water'), ('en', 'river', 'bridge'), ('en', 'river', 'mental'), ('en', 'hot', 'cold'), ('en', 'hot', 'summer'), ('en', 'hot', 'philosophy'),
             ('zh', '狗', '猫'), ('zh', '狗', '小狗'), ('zh', '狗', '忠诚'), ('zh', '狗', '计算机'), ('zh', '狗', '信念'),
             ('zh', '河流', '水'), ('zh', '河流', '桥'), ('zh', '河流', '心智'), ('zh', '热', '冷'), ('zh', '热', '夏天'), ('zh', '热', '哲学'),
             ('x', '狗', 'dog'), ('x', '猫', 'cat'), ('x', '狗', 'cat'), ('x', '狗', 'computer')]
    r2 = []
    for l, a, b in pairs:
        va = vec('zh' if l in ('zh', 'x') else 'en', a); vb = vec('en' if l in ('en', 'x') else 'zh', b)
        r2.append({'类型': {'en': '英语内', 'zh': '汉语内', 'x': '跨语言'}[l], '词1': a, '词2': b, '余弦距离': round(1 - cos(va, vb), 3)})
    r2 = pd.DataFrame(r2); r2.to_csv(os.path.join(OUT, 'B5_合理性检查_典型词对.csv'), index=False, encoding='utf-8-sig'); print(r2.to_string(index=False))
    # (3) 实际数据：每个刺激词下首个反应中，距离最近与最远的词形不同的反应对（各语言取前6个刺激词）
    r3 = []
    for lang in ('汉语', '英语'):
        L = 'zh' if lang == '汉语' else 'en'
        f = first[(first['语言'] == lang) & first['有向量']]
        for cue, x in list(f.groupby('刺激词_英'))[:6]:
            u = x['清理后反应'].value_counts().index[:25].tolist()
            vs = {w: np.mean([vec(L, t) for t in rep.loc[(rep['语言'] == lang) & (rep['反应'] == w), '向量所用词'].iloc[0].split('|')], axis=0) for w in u}
            pr = sorted(((1 - cos(vs[a], vs[b]), a, b) for i, a in enumerate(u) for b in u[i + 1:]))
            for tag, sel in (('最近', pr[:3]), ('最远', pr[-3:])):
                for dist, a, b in sel:
                    r3.append({'语言': lang, '刺激词': cue, '类别': tag, '反应1': a, '反应2': b, '余弦距离': round(dist, 3)})
    pd.DataFrame(r3).to_csv(os.path.join(OUT, 'B5_合理性检查_实际反应对.csv'), index=False, encoding='utf-8-sig')
    print(rep.groupby(['语言', '向量方式']).size(), rep.groupby(['语言', '词频方式']).size())

if __name__ == '__main__':
    main()
