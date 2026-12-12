# -*- coding: utf-8 -*-
"""教师篇 个体层面 步骤1：汉英个体配对与排除（见《教师篇研究设计_个体层面修订_20261212》第三部分）。

做法
  1. 读四组汉、英原始采集文件（老年数据/老年四组原始采集数据/），取每行的姓名、任教学校和全部反应。
  2. 按答卷内容把分析数据（04_反应数据_清理后.csv）中每个被试编号对应到原始文件的一行：
     同一刺激词、同一反应位置上规范化后相同的反应所占比例最高的那一行（在该语言全部四个文件中找）。
  3. 配对规则（只用身份信息，不看汉英答卷是否一致）：
     a. 姓名相同且任教单位相同 → 同一人；单位名称去标点，简称与全称视为同一单位（UNIT 表）。
     b. 同一单位、同一组、姓名读音完全相同的同音字 → 录入差异，同一人。
     c. 姓名相同但单位不同 → 不配，双方都不纳入。
  4. 同一人的多条汉语答卷：保留第一次（老年组按提交时间，其余按原始文件行序；老年组导出顺序与提交时间一致）。
输出：../教师篇数据/07_汉英个体配对表.csv（只有编号，不含姓名和学校）
依赖：openpyxl、pandas、pypinyin
运行：python3 18_汉英个体配对.py
"""
import os, re
import openpyxl, pandas as pd
from pypinyin import lazy_pinyin

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', '教师篇数据')
RAW = os.path.join(HERE, '..', '..', '..', '老年数据', '老年四组原始采集数据')
G = ['青年', '中青年', '中年', '老年']
# 汉语：文件、工作表、表头行数、姓名列、学校列、提交时间列
ZH = {'青年': ('30岁段/30-40岁汉语原始数据.xlsx', 0, 1, 1, 3, None),
      '中青年': ('40岁段/汉语-40-49岁原始数据.xlsx', 0, 1, 1, 3, None),
      '中年': ('50岁段/汉语-50-59岁原始数据.xlsx', 0, 0, 1, 3, None),     # 无表头，列位置同 30 岁段
      '老年': ('老年组/汉语-老年人原始数据.xlsx', '数据', 1, 13, 15, 10)}
EN = {'青年': ('30岁段/30-40岁英语原始数据.xlsx', 2, 4),
      '中青年': ('40岁段/40-50岁中年人英语刺激词基本数据.xlsx', 1, 3),
      '中年': ('50岁段/50-60岁中年人英语刺激词原始数据.xlsx', 1, 3),
      '老年': ('老年组/60-80岁老年人英语刺激词原始数据.xlsx', 1, 3)}
# 同一单位的不同写法（去标点后）
UNIT = {'无锡职院': '无锡职业技术学院', '太湖学院': '无锡太湖学院', '南师大外院': '南京师范大学',
        '南通大学外国语学院': '南通大学', '无锡商院': '无锡商业职业技术学院'}

def nz(s):
    return re.sub(r'[^0-9a-zA-Z一-鿿]', '', str(s if s is not None else '')).lower()

def unit(s):
    s = nz(s)
    return UNIT.get(s, s)

def sheet(f, sh):
    wb = openpyxl.load_workbook(os.path.join(RAW, f), read_only=True, data_only=True)
    ws = wb.worksheets[sh] if isinstance(sh, int) else wb[sh]
    return [r for r in ws.iter_rows(values_only=True)]

def responses(hdr, row, cues):
    """返回 {(刺激词, 位置): 规范化反应}；英语表头的刺激词按已知刺激词前缀识别。"""
    out = {}
    for j, h in enumerate(hdr):
        m = re.match(r'(.+?)_联想(\d)$', re.sub(r'\s', '', str(h or '')))
        if not m or j >= len(row) or row[j] in (None, ''):
            continue
        cue = m.group(1)
        if cues is not None:
            cue = next((c for c in cues if cue.lower().startswith(c.replace(' ', ''))), cue)
        out[(cue, int(m.group(2)))] = nz(row[j])
    return out

def read_raw(en_cues):
    recs = []
    hdr30 = sheet(ZH['青年'][0], 0)[0]
    for g, (f, sh, skip, nc, sc, tc) in ZH.items():
        R = sheet(f, sh)
        hdr = hdr30 if skip == 0 else R[0]
        for i, r in enumerate(R[skip:]):
            if not any(r):
                continue
            recs.append(dict(语言='汉语', 文件=g, 行=i, name=nz(r[nc]), unit=unit(r[sc]),
                             时间=str(r[tc]) if tc is not None else None, resp=responses(hdr, r, None)))
    cues = sorted(en_cues, key=len, reverse=True)
    for g, (f, nc, sc) in EN.items():
        R = sheet(f, 0)
        for i, r in enumerate(R[1:]):
            if not any(x not in (None, '') for x in r[:5]):
                continue
            recs.append(dict(语言='英语', 文件=g, 行=i, name=nz(r[nc]), unit=unit(r[sc]), 时间=None,
                             resp=responses(R[0], r, cues)))
    return recs

def link(D, recs):
    """分析数据的被试编号 → 原始行（内容重合比例最高者）。"""
    out = {}
    for L in ['汉语', '英语']:
        cand = [r for r in recs if r['语言'] == L]
        sub = D[D['语言'] == L]
        cue = '刺激词_汉' if L == '汉语' else '刺激词_英'
        for p, x in sub.groupby('被试编号'):
            ps = {(c.replace(' ', '') if L == '英语' else c, k): nz(v)
                  for c, k, v in zip(x[cue], x['反应位置'], x['原始反应'])}
            def score(r):
                rr = {(c.replace(' ', '') if L == '英语' else c, k): v for (c, k), v in r['resp'].items()}
                return sum(rr.get(k) == v for k, v in ps.items()) / len(ps)
            # 内容完全相同的两行（汉语 P90 与 P102）按汉语原始工作表的编号范围区分
            sheet_g = G[min((int(p[1:]) - 1) // 30, 3)] if L == '汉语' else None
            sc = sorted(((score(r), r['文件'] == sheet_g, n) for n, r in enumerate(cand)), reverse=True)
            assert sc[0][0] >= 0.9 and (sc[1][0] < 0.5 or sc[1][0] == sc[0][0] and not sc[1][1]), (L, p, sc[:2])
            out[(L, p)] = cand[sc[0][2]]
    return out

def main():
    D = pd.read_csv(os.path.join(DATA, '04_反应数据_清理后.csv'))
    info = pd.read_csv(os.path.join(DATA, '01_被试信息.csv')).set_index('被试编号')
    recs = read_raw(set(D['刺激词_英']))
    lk = link(D, recs)
    zh = pd.DataFrame([dict(P=p, name=r['name'], unit=r['unit'], 文件=r['文件'], 行=r['行'], 时间=r['时间'])
                       for (L, p), r in lk.items() if L == '汉语'])
    en = pd.DataFrame([dict(P=p, name=r['name'], unit=r['unit'], 组别=info.loc[p, '组别'])
                       for (L, p), r in lk.items() if L == '英语'])
    py = lambda s: ' '.join(lazy_pinyin(s))

    rows, zh_done, en_used = [], set(), set()
    # 同一人的多条汉语答卷（姓名、单位都相同）：按提交先后排序
    zh['序'] = zh.apply(lambda r: (G.index(r['文件']), r['时间'] or '', r['行']), axis=1)
    for (nm, un), grp in zh.groupby(['name', 'unit']):
        grp = grp.sort_values('序')
        e_same = en[(en['name'] == nm) & (en['unit'] == un)]
        e_name = en[en['name'] == nm]
        if len(e_same) == 0 and len(e_name):                       # 规则 c：同名不同单位
            for p in grp['P']:
                rows.append(dict(汉语编号=p, 英语编号=';'.join(e_name['P']), 纳入='否', 原因='同名但任教单位不同'))
            en_used |= set(e_name['P']); zh_done |= set(grp['P']); continue
        if len(e_same) == 0:
            continue
        assert len(e_same) == 1, nm
        e = e_same.iloc[0]['P']; en_used.add(e)
        first, *rest = list(grp['P'])
        rows.append(dict(汉语编号=first, 英语编号=e, 纳入='是', 原因='姓名、单位相同'))
        for p in rest:
            rows.append(dict(汉语编号=p, 英语编号=e, 纳入='否', 原因=f'同一人的第二次汉语答卷（保留 {first}）'))
        zh_done |= set(grp['P'])
    # 规则 b：同音字
    for _, z in zh[~zh['P'].isin(zh_done)].iterrows():
        c = en[~en['P'].isin(en_used) & (en['unit'] == z['unit']) & (en['组别'] == info.loc[z['P'], '组别'])
               & (en['name'].map(py) == py(z['name']))]
        if len(c) == 1:
            rows.append(dict(汉语编号=z['P'], 英语编号=c.iloc[0]['P'], 纳入='是', 原因='同一单位、同组，姓名同音（录入差异）'))
            zh_done.add(z['P']); en_used.add(c.iloc[0]['P'])
    for p in zh[~zh['P'].isin(zh_done)]['P']:
        rows.append(dict(汉语编号=p, 英语编号='', 纳入='否', 原因='找不到对应的英语答卷'))
    for p in en[~en['P'].isin(en_used)]['P']:
        rows.append(dict(汉语编号='', 英语编号=p, 纳入='否', 原因='找不到对应的汉语答卷'))

    T = pd.DataFrame(rows)
    T['组别'] = T['英语编号'].map(lambda e: info.loc[e, '组别'] if e in info.index and ';' not in e else '')
    T['年龄'] = T['英语编号'].map(lambda e: info.loc[e, '年龄'] if e in info.index and ';' not in e else '')
    num = lambda p: int(p[1:]) if p else 999
    T = T.sort_values(['纳入', '英语编号', '汉语编号'], key=lambda s: s.map(lambda v: num(v.split(';')[0]) if s.name != '纳入' else v != '是'))
    inc = T['纳入'] == '是'
    T.loc[inc, '配对编号'] = [f'T{i:03d}' for i in range(1, inc.sum() + 1)]
    T = T[['配对编号', '汉语编号', '英语编号', '组别', '年龄', '纳入', '原因']]
    T.to_csv(os.path.join(DATA, '07_汉英个体配对表.csv'), index=False, encoding='utf-8-sig')
    print('纳入', inc.sum(), '人'); print(T[inc].groupby('组别').size().reindex(G))
    print(T[~inc]['原因'].value_counts())
    print(T[~inc & (T['原因'] != '找不到对应的英语答卷') & (T['原因'] != '找不到对应的汉语答卷')].to_string(index=False))

if __name__ == '__main__':
    main()
