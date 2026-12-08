# -*- coding: utf-8 -*-
"""教师篇数据清理脚本。
从《国社科结项报告核心数据》中的教师原始数据（04 汉语、05 英语）出发，
按《教师篇工作蓝图》第四部分的规则清理，输出到上一级目录。
运行：python3 clean_teacher.py   （在本目录下运行）
"""
import os, re, csv, unicodedata, warnings
import pandas as pd
warnings.filterwarnings('ignore')
from lemminflect import getAllLemmas
from wordfreq import zipf_frequency

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(OUT, '..', '..', '..'))
RAW = os.path.join(ROOT, '国社科结项报告核心数据', '01_原始与预处理数据')
SHEETS = ['30-40', '41-50', '51-60', '61-70']
GROUP = {'30-40': '青年', '41-50': '中青年', '51-60': '中年', '61-70': '老年'}
GROUP_FIX = {'P23': '中青年', 'P31': '青年'}          # 结项预处理（07）按年龄段调整的两人
# 汉、英答卷按行号对应，但经核查并非同一人（见 教师篇分析/09_汉英配对核查.py），剔除只针对出问题的那份答卷
EXCLUDE = {'P12': '英语反应与P17完全相同（重复录入），剔除英语答卷；汉语答卷保留'}
EXCLUDE_LANG = {'P12': '英语'}
VOICE = {'P69', 'P72', 'P91', 'P107'}                # 汉语反应大量以“。”结尾，疑似语音输入
CUE_PAIRS = [('计算机','computer','n.'),('睡','sleep','v.'),('特定的','specific','adj.'),('爱','love','n.'),('老的','old','adj.'),
    ('暗指','imply','v.'),('厨房','kitchen','n.'),('吸引','attract','v.'),('适当的','proper','adj.'),('树','tree','n.'),('干的','dry','adj.'),
    ('实现','realize','v.'),('尝试','attempt','n.'),('柔软的','soft','adj.'),('假设','suppose','v.'),('狗','dog','n.'),('心智的','mental','adj.'),
    ('偏向','prefer','v.'),('河流','river','n.'),('白色的','white','adj.'),('复杂的','complex','adj.'),('微笑','smile','v.'),('和平','peace','n.'),
    ('喝','drink','v.'),('必需的','essential','adj.'),('攀爬','climb','v.'),('价值','value','n.'),('热的','hot','adj.'),('扔','throw','v.'),('信念','faith','n.')]
UK2US = {'colour':'color','colourful':'colorful','favourite':'favorite','centre':'center','theatre':'theater','behaviour':'behavior','neighbour':'neighbor',
    'honour':'honor','flavour':'flavor','labour':'labor','humour':'humor','harbour':'harbor','rumour':'rumor','realise':'realize','realised':'realized',
    'organise':'organize','analyse':'analyze','travelling':'traveling','traveller':'traveler','grey':'gray','programme':'program','defence':'defense',
    'licence':'license','jewellery':'jewelry','metre':'meter','litre':'liter','fibre':'fiber','apologise':'apologize','recognise':'recognize',
    'memorise':'memorize','civilisation':'civilization','organisation':'organization','modernisation':'modernization','cosy':'cozy','mould':'mold',
    'sceptical':'skeptical','tyre':'tire','pyjamas':'pajamas','aeroplane':'airplane','calibre':'caliber','dialogue':'dialog','catalogue':'catalog'}
NOUN_FIX = {'leaves': 'leaf', 'lives': 'life', 'wolves': 'wolf', 'knives': 'knife', 'shelves': 'shelf', 'thieves': 'thief', 'halves': 'half'}
PUNCT = '.,;:!?。，、；：！？…"\'“”‘’()（）[]【】·~～-—_/\\ '
CJK = re.compile(r'[一-鿿]')

def cue_of(col): return re.sub(r'\s*_联想\d$', '', str(col)).strip()

def load(fn):
    x = pd.ExcelFile(os.path.join(RAW, fn)); out = []
    for s in SHEETS:
        df = x.parse(s, dtype=str)
        df = df.loc[:, ~df.columns.astype(str).str.startswith('Unnamed')].dropna(how='all').reset_index(drop=True)
        out.append((s, df))
    return out

def to_long(frames, lang):
    rows, pid = [], 0
    for s, df in frames:
        rc = [c for c in df.columns if '联想' in str(c)]
        for i in range(len(df)):
            pid += 1
            for c in rc:
                v = df.at[i, c]
                rows.append({'被试编号': f'P{pid}', '原始表组别': s, '刺激词_原表': cue_of(c), '反应位置': int(str(c).strip()[-1]),
                             '原始反应': '' if pd.isna(v) else str(v)})
    d = pd.DataFrame(rows); d.insert(2, '语言', lang); return d

# ---------- 提取 ----------
cn_f = load('04_中老年教师汉语WA原始数据.xlsx'); en_f = load('05_中老年教师英语WA原始数据.xlsx')
cn, en = to_long(cn_f, '汉语'), to_long(en_f, '英语')
cue_cn = {c: e for c, e, p in CUE_PAIRS}
def en_cue(s): return re.sub(r'\s*\(?(n|v|adj)\.\)?$', '', s).strip().lower()
cn['刺激词_英'] = cn['刺激词_原表'].map(cue_cn); cn['刺激词_汉'] = cn['刺激词_原表']
en['刺激词_英'] = en['刺激词_原表'].map(en_cue); en['刺激词_汉'] = en['刺激词_英'].map({e: c for c, e, p in CUE_PAIRS})
assert cn['刺激词_英'].notna().all() and en['刺激词_汉'].notna().all()

bg, pid = [], 0
for s, df in en_f:
    for i in range(len(df)):
        pid += 1
        ab = str(df.iat[i, 8])
        bg.append({'被试编号': f'P{pid}', '原始表组别': s, '性别': df.iat[i, 1], '职称': df.iat[i, 2], '自评英语水平': df.iat[i, 3],
                   '出生年份': int(float(df.iat[i, 4])), '年龄': int(float(df.iat[i, 5])), '最高学历': str(df.iat[i, 6]).replace('研究生', '硕士'),
                   '开始学英语阶段': df.iat[i, 7], '留学经历': '是' if ab.startswith('是') else '否'})
bg = pd.DataFrame(bg)
bg.insert(2, '组别', bg['原始表组别'].map(GROUP)); bg['组别'] = [GROUP_FIX.get(p, g) for p, g in zip(bg['被试编号'], bg['组别'])]
bg['纳入分析'] = [('仅' + ('汉语' if EXCLUDE_LANG[p] == '英语' else '英语')) if p in EXCLUDE_LANG else ('否' if p in EXCLUDE else '是') for p in bg['被试编号']]
bg['备注'] = [EXCLUDE.get(p, '') + ('；' if p in EXCLUDE and p in VOICE else '') + ('汉语疑似语音输入' if p in VOICE else '') for p in bg['被试编号']]

# ---------- 校对表 ----------
fix = pd.read_csv(os.path.join(HERE, '拼写与特殊形式校对表.csv'), dtype=str).fillna('')


def base_clean(s):
    s = unicodedata.normalize('NFKC', s).replace(' ', ' ')
    s = re.sub(r'\s+', ' ', s).strip().lower()
    return s.strip(PUNCT).strip()

FIX = {(r['语言'], base_clean(r['原始形式'])): r for _, r in fix.iterrows()}

def lemma_en(w):
    """只还原名词复数和动词第三人称单数（-s）。-ing、-ed、不规则过去式、比较级等一律保留原样。"""
    if not re.fullmatch(r"[a-z]+", w): return w
    L = getAllLemmas(w)
    nouns, verbs = L.get('NOUN', ()), L.get('VERB', ())
    if w in nouns: return w                      # 本身就是名词原形（如 glasses、news）
    n = [x for x in nouns if x != w]
    if w in NOUN_FIX: return NOUN_FIX[w]
    if len(n) == 1: return n[0]                  # 名词复数，含不规则复数（women→woman）
    if w.endswith('s') and not w.endswith('ss'):
        v = [x for x in verbs if x != w and w in (x + 's', x + 'es', x[:-1] + 'ies')]
        if len(v) == 1: return v[0]              # 动词第三人称单数
    return w

def clean(lang, raw, cue_cn_, cue_en_):
    rules, status = [], '有效'
    s = base_clean(raw)
    if s != raw.strip(): rules.append('形式规范（标点、空格、大小写）')
    key = (lang, s)
    if key in FIX:
        r = FIX[key]
        if r['确定性'] == '高':
            if r['更正为'] == '':
                return '', '无效：非目标语言', rules + [r['类型']], ''
            if r['更正为'] != s: rules.append(r['类型'])
            s = r['更正为']
        else:
            return s, status, rules, '待判定：' + r['说明']
    if s in ('', '无', '0', 'nan', 'none', 'no'):
        return '', '无效：空缺', rules, ''
    if lang == '英语':
        if '-' in s or '_' in s:
            s2 = re.sub(r'(?<=[a-z])[-_](?=[a-z])', ' ', s)
            if s2 != s: rules.append('连字符改为空格'); s = s2
        toks = s.split(' ')
        t2 = [UK2US.get(t, t) for t in toks]
        if t2 != toks: rules.append('英式拼写改为美式'); toks = t2
        if len(toks) == 1:
            l = lemma_en(toks[0])
            if l != toks[0]: rules.append('名词复数／第三人称单数还原'); toks = [l]
        s = ' '.join(toks)
        if CJK.search(s): return s, '无效：非目标语言', rules, ''
        if s == cue_en_ or lemma_en(s) == cue_en_: return s, '无效：重复刺激词', rules, ''
    else:
        if len(s) >= 3 and s.endswith('的') and re.fullmatch(r'[\u4e00-\u9fff]+', s):
            s = s[:-1]; rules.append('去掉形容词词尾“的”')
        if not CJK.search(s) and s not in ('ai', 'cpu', 'gpt'): return s, '无效：非目标语言', rules, ''
        if s == re.sub('的$', '', cue_cn_): return s, '无效：重复刺激词', rules, ''
    return s, status, rules, ''

def is_phrase(lang, s):
    if not s: return False
    if lang == '英语': return ' ' in s
    return bool(re.search(r'.[的地得].', s)) or len(s) >= 5 or bool(re.search(r'[，,\s]', s))

def process(d):
    out = []
    for _, r in d.iterrows():
        s, st, rules, pend = clean(r['语言'], r['原始反应'], r['刺激词_汉'], r['刺激词_英'])
        out.append((s, st, '；'.join(dict.fromkeys(rules)), pend))
    d = d.copy()
    d['清理后反应'], d['反应状态'], d['所用规则'], d['待人工判定'] = zip(*out)
    d['短语型反应'] = [('是' if is_phrase(l, s) else '否') for l, s in zip(d['语言'], d['清理后反应'])]
    return d

allraw = pd.concat([cn, en], ignore_index=True)
cols_raw = ['被试编号', '原始表组别', '语言', '刺激词_汉', '刺激词_英', '反应位置', '原始反应']
allraw = allraw[cols_raw]
cl = process(allraw)
cl = cl.merge(bg[['被试编号', '组别', '年龄']], on='被试编号')
# 同一被试、同一刺激词内的重复反应
k = cl[cl['反应状态'] == '有效'].groupby(['被试编号', '语言', '刺激词_英'])['清理后反应']
dup = k.transform(lambda s: s.duplicated(keep='first'))
cl['同题重复'] = '否'; cl.loc[dup[dup].index, '同题重复'] = '是'
cl['疑似语音输入被试'] = ['是' if (p in VOICE and l == '汉语') else '否' for p, l in zip(cl['被试编号'], cl['语言'])]
drop = [(p in EXCLUDE and (p not in EXCLUDE_LANG or EXCLUDE_LANG[p] == l)) for p, l in zip(cl['被试编号'], cl['语言'])]
analysis = cl[~pd.Series(drop, index=cl.index)].copy()
order = ['被试编号', '组别', '年龄', '语言', '刺激词_汉', '刺激词_英', '反应位置', '原始反应', '清理后反应', '反应状态', '短语型反应', '同题重复', '所用规则', '待人工判定', '疑似语音输入被试']
analysis = analysis[order].sort_values(['语言', '被试编号', '刺激词_英', '反应位置'], key=lambda c: c.str.extract(r'(\d+)')[0].astype(float) if c.name == '被试编号' else c).reset_index(drop=True)

# ---------- 输出 ----------
enc = 'utf-8-sig'
bg.to_csv(os.path.join(OUT, '01_被试信息.csv'), index=False, encoding=enc)
pd.DataFrame(CUE_PAIRS, columns=['刺激词_汉', '刺激词_英', '词性']).to_csv(os.path.join(OUT, '02_刺激词对照表.csv'), index=False, encoding=enc)
allraw.to_csv(os.path.join(OUT, '03_反应数据_原始提取.csv'), index=False, encoding=enc)
analysis.to_csv(os.path.join(OUT, '04_反应数据_清理后.csv'), index=False, encoding=enc)
chg = analysis[(analysis['所用规则'] != '') | (analysis['反应状态'] != '有效')]
chg[['被试编号', '语言', '刺激词_英', '反应位置', '原始反应', '清理后反应', '反应状态', '所用规则']].to_csv(os.path.join(OUT, '05_清理变更记录.csv'), index=False, encoding=enc)
# 待人工判定：校对表中的不确定项 + 词频库查不到的词 + 疑似语音输入者的汉语反应
pend = analysis[analysis['待人工判定'] != ''][['被试编号', '语言', '刺激词_英', '反应位置', '原始反应', '清理后反应', '待人工判定']].assign(类别='拼写不确定')
v = analysis[analysis['反应状态'] == '有效']
def unknown(row):
    toks = row['清理后反应'].split(' ') if row['语言'] == '英语' else [row['清理后反应']]
    lang = 'en' if row['语言'] == '英语' else 'zh'
    return any(zipf_frequency(t, lang) == 0 for t in toks if t)
unk = v[v.apply(unknown, axis=1)]
known_ok = set(fix['更正为'][fix['类型'].str.contains('保留')])
unk = unk[~unk['清理后反应'].isin(known_ok)]
unk = unk[~unk.index.isin(analysis.index[analysis['待人工判定'] != ''])]
unk = unk[['被试编号', '语言', '刺激词_英', '反应位置', '原始反应', '清理后反应']].assign(待人工判定='词频库中查不到，请确认是否为拼写错误', 类别='词频库未收录')
voice = analysis[analysis['疑似语音输入被试'] == '是'][['被试编号', '语言', '刺激词_英', '反应位置', '原始反应', '清理后反应']].assign(待人工判定='请检查是否有语音识别造成的同音错字', 类别='语音输入核查')
pd.concat([pend, unk, voice], ignore_index=True).to_csv(os.path.join(OUT, '06_待人工判定清单.csv'), index=False, encoding=enc)

# 汇总
summ = analysis.groupby(['语言', '反应状态']).size().unstack(fill_value=0)
print(summ); print('被试数', analysis['被试编号'].nunique(), analysis.groupby('组别')['被试编号'].nunique().to_dict())
print('变更', len(chg), '待判定', len(pend), '未收录', len(unk), '语音核查', len(voice))
print('短语型', analysis.groupby(['语言'])['短语型反应'].apply(lambda s: (s == '是').mean()).round(3).to_dict(), '同题重复', (analysis['同题重复'] == '是').sum())
with pd.ExcelWriter(os.path.join(OUT, '教师篇数据_清理后.xlsx')) as w:
    bg.to_excel(w, sheet_name='被试信息', index=False)
    pd.DataFrame(CUE_PAIRS, columns=['刺激词_汉', '刺激词_英', '词性']).to_excel(w, sheet_name='刺激词对照', index=False)
    for lang in ['汉语', '英语']:
        analysis[analysis['语言'] == lang].to_excel(w, sheet_name=f'{lang}_清理后', index=False)
