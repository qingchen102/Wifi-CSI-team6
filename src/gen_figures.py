# -*- coding: utf-8 -*-
"""生成测试报告用的三张图：超参数网格热力图、基线对比、分场景对比。"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(ROOT, "data", "model")
OUT = os.path.join(ROOT, "交付物", "03_测试报告", "figs")
os.makedirs(OUT, exist_ok=True)


def load(name):
    with open(os.path.join(MODEL_DIR, name), encoding="utf-8") as f:
        return json.load(f)


# ---------- 图 1：C × γ 网格热力图 ----------
probe = load("report_gridprobe.json")
grid = probe["grid"]                       # [[C, G, acc], ...]
Cs = sorted({g[0] for g in grid})
Gs = sorted({g[1] for g in grid})
M = np.full((len(Cs), len(Gs)), np.nan)
for c, g, acc in grid:
    M[Cs.index(c), Gs.index(g)] = acc

fig, ax = plt.subplots(figsize=(8.6, 4.2), dpi=200)
im = ax.imshow(M, cmap="RdYlGn", vmin=70, vmax=98, aspect="auto")
for i in range(len(Cs)):
    for j in range(len(Gs)):
        v = M[i, j]
        ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=8,
                color="white" if v < 85 else "black")
ax.set_xticks(range(len(Gs)))
ax.set_xticklabels([f"{g:g}" for g in Gs])
ax.set_yticks(range(len(Cs)))
ax.set_yticklabels([f"{c:g}" for c in Cs])
ax.set_xlabel("RBF 核参数 γ")
ax.set_ylabel("惩罚系数 C")
ax.set_title("C × γ 网格搜索：验证集准确率（%）", fontsize=11)
fig.colorbar(im, ax=ax, label="准确率 (%)", fraction=0.035)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig1_hyperparam_grid.png"))
plt.close(fig)

# ---------- 图 2：基线 vs 调优 vs 表决 ----------
base = load("report_baseline_rand.json")
g01 = load("report_rand_g01.json")
g1 = load("report_rand_g1.json")
FA_VOTE = 0.085   # 75 窗表决后误报率，来自误报专项

labels = ["课件基线\n(γ=2)", "调优\n(C=10, γ=0.1)", "调优\n(C=10, γ=1)"]
accs = [base["acc"], g01["acc"], g1["acc"]]
fprs = [base["fpr"] * 100, g01["fpr"] * 100, g1["fpr"] * 100]

fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.8), dpi=200)
colors = ["#9aa5b1", "#4c9be8", "#2e7d32"]

ax = axes[0]
bars = ax.bar(labels, accs, color=colors, width=0.55)
ax.set_ylim(88, 100)
ax.set_ylabel("准确率 (%)")
ax.set_title("准确率：基线 → 调优", fontsize=10)
for b, v in zip(bars, accs):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.25, f"{v:.2f}%",
            ha="center", fontsize=9, fontweight="bold")

ax = axes[1]
fpr_labels = ["课件基线", "调优后\n(单窗口)", "调优 + 表决\n(75 窗)"]
fpr_vals = [fprs[0], fprs[2], FA_VOTE]
bars = ax.bar(fpr_labels, fpr_vals, color=["#9aa5b1", "#4c9be8", "#2e7d32"], width=0.55)
ax.set_ylabel("误报率 (%)")
ax.set_title("误报率：7.07% → 1.32% → 0.085%", fontsize=10)
ax.set_ylim(0, 8.2)
for b, v in zip(bars, fpr_vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.15, f"{v:.3f}%",
            ha="center", fontsize=9, fontweight="bold")
ax.annotate("", xy=(2, 0.35), xytext=(0, 6.8),
            arrowprops=dict(arrowstyle="->", color="#c62828", lw=1.2,
                            connectionstyle="arc3,rad=-0.25"))
ax.text(1.0, 5.2, "↓ 98.8%", color="#c62828", fontsize=10, fontweight="bold", ha="center")

fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig2_baseline_vs_ours.png"))
plt.close(fig)

# ---------- 图 3：分场景对比 ----------
scenes = ["穿墙场景", "公寓场景", "小会议室场景"]
ours = [load(f"report_scene_{s}.json")["acc"] for s in scenes]
bases = [load(f"report_baseline_{s}.json")["acc"] for s in scenes]

x = np.arange(len(scenes))
w = 0.34
fig, ax = plt.subplots(figsize=(7.6, 3.8), dpi=200)
b1 = ax.bar(x - w / 2, bases, w, label="课件基线", color="#9aa5b1")
b2 = ax.bar(x + w / 2, ours, w, label="本方案（分场景独立训练）", color="#2e7d32")
for bars in (b1, b2):
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.3,
                f"{b.get_height():.2f}", ha="center", fontsize=8.5)
ax.set_xticks(x)
ax.set_xticklabels(scenes)
ax.set_ylim(80, 104)
ax.set_ylabel("准确率 (%)")
ax.set_title("分场景独立评估：三个场景全部超过 95% 验收线", fontsize=10.5)
ax.legend(frameon=False, fontsize=8.5, loc="upper left", ncol=2)
ax.grid(axis="y", ls=":", alpha=0.4)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig3_scene_compare.png"))
plt.close(fig)

print("figs written to", OUT)
for f in sorted(os.listdir(OUT)):
    print(" ", f, f"{os.path.getsize(os.path.join(OUT, f))/1024:.0f} KB")
