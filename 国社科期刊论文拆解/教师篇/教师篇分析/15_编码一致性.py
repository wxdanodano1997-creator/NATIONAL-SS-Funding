"""译词判定的编码一致性（完成规划第 1.2 项）。

复判者填好编码表后运行：python3 15_编码一致性.py 返回的编码表.xlsx
（不给路径时读 `译词复判/编码员返回/译词判定编码表_已编.xlsx`）
与首判（资源/译词复判_首判答案.csv）比较，报告一致率与 Cohen's kappa；
复判填"?"的行不计入 kappa，单独列出。输出：结果/核查_译词编码一致性.csv、结果/核查_译词编码分歧.csv
"""
import sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / '译词复判' / '编码员返回' / '译词判定编码表_已编.xlsx'
sheet = pd.read_excel(src)
key = pd.read_csv(HERE / '资源' / '译词复判_首判答案.csv')
col = [c for c in sheet.columns if str(c).startswith('判定')][0]
m = sheet.merge(key, on='编号')
m['复判'] = m[col].fillna('').astype(str).str.strip()
blank = m[m['复判'].isin(['nan', ''])]
if len(blank):
    print(f'注意：有 {len(blank)} 行未填（编号 {blank["编号"].tolist()[:20]}…），按存疑处理')
unsure = m[~m['复判'].isin(['0', '1', '0.0', '1.0'])]
ok = m[m['复判'].isin(['0', '1', '0.0', '1.0'])].copy()
ok['复判'] = ok['复判'].astype(float).astype(int)
a, b = ok['判定'], ok['复判']
po = (a == b).mean()
pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
kappa = (po - pe) / (1 - pe)
rows = [{'范围': '全部', 'n': len(ok), '一致率': po, 'kappa': kappa, '复判存疑': len(unsure)}]
for src, g in ok.groupby('来源'):
    p = (g['判定'] == g['复判']).mean()
    e = g['判定'].mean() * g['复判'].mean() + (1 - g['判定'].mean()) * (1 - g['复判'].mean())
    rows.append({'范围': src, 'n': len(g), '一致率': p, 'kappa': (p - e) / (1 - e) if e < 1 else float('nan'),
                 '复判存疑': int((unsure['来源'] == src).sum())})
pd.DataFrame(rows).round(3).to_csv(HERE / '结果' / '核查_译词编码一致性.csv', index=False, encoding='utf-8-sig')
dis = pd.concat([ok[ok['判定'] != ok['复判']], unsure])
dis[['编号', '刺激词_汉', '刺激词_英', '汉语反应', '英语反应', '来源', '判定', '复判', '说明', '备注']].to_csv(
    HERE / '结果' / '核查_译词编码分歧.csv', index=False, encoding='utf-8-sig')
print(pd.DataFrame(rows).round(3).to_string(index=False))
