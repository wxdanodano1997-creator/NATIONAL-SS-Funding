"""第四稿图1：个体层面两项跨语言一致性指标 × 年龄组 × 词类（配对样本 94 人）。

输入：结果/个体_指标_配对x刺激词.csv（07 号脚本输出）
输出：结果/主图_个体层面.png、.pdf
误差线：同组被试（各人该词类 10 个刺激词的平均）的标准误。
（第三稿的组层面主图仍由 12_主图.py 生成。）
本机没有宋体，中文暂用文泉驿正黑、西文用 Liberation Serif（与 Times New Roman 等宽）；
有 SimSun 和 Times New Roman 时自动使用（投稿要求）；没有时退回开源字体。
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

HERE = Path(__file__).resolve().parent
_have = {f.name for f in fm.fontManager.ttflist}
ZH_FONT = next((f for f in ['SimSun', 'NSimSun', 'Songti SC', 'STSong', 'WenQuanYi Zen Hei'] if f in _have), 'WenQuanYi Zen Hei')
EN_FONT = next((f for f in ['Times New Roman', 'Liberation Serif'] if f in _have), 'Liberation Serif')
print('图字体：', ZH_FONT, EN_FONT)
plt.rcParams.update({'font.family': [EN_FONT, ZH_FONT], 'font.size': 10.5,
                     'axes.linewidth': 0.8, 'axes.edgecolor': 'black',
                     'axes.unicode_minus': True})

GROUPS = ['青年', '中青年', '中年', '老年']
CLASSES = [('名词', 'o', '-'), ('动词', 's', '--'), ('形容词', '^', ':')]
PANELS = [('词汇_指标', 'A  跨语言词汇一致性'), ('语义_指标', 'B  跨语言语义一致性')]

d = pd.read_csv(HERE / '结果' / '个体_指标_配对x刺激词.csv')
d = d.groupby(['被试编号', '组别', '词性'], as_index=False)[['词汇_指标', '语义_指标']].mean()
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.5))
x = np.arange(len(GROUPS))
for ax, (col, title) in zip(axes, PANELS):
    ax.axhline(0, color='black', lw=0.6)
    for k, (cls, mk, ls) in enumerate(CLASSES):
        s = d[d['词性'] == cls].groupby('组别')[col]
        m = s.mean().reindex(GROUPS)
        se = (s.std(ddof=1) / np.sqrt(s.count())).reindex(GROUPS)
        off = (k - 1) * 0.08
        ax.errorbar(x + off, m, yerr=se, color='black', marker=mk, ms=5,
                    mfc='white' if cls == '形容词' else 'black', ls=ls, lw=1,
                    capsize=2, elinewidth=0.6, label=cls)
    ax.set_xticks(x, GROUPS)
    ax.set_title(title, loc='left', fontsize=10.5)
    ax.spines[['top', 'right']].set_visible(False)
    ax.tick_params(direction='out', length=3, width=0.6)
axes[0].set_ylabel('指标（自身得分 − 他人基线）')
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, loc='lower center', ncol=3, fontsize=9.5)
fig.tight_layout(rect=(0, 0.08, 1, 1))
for ext in ('png', 'pdf'):
    fig.savefig(HERE / '结果' / f'主图_个体层面.{ext}', dpi=300)
print('saved')
