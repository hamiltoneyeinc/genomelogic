#!/usr/bin/env python3
"""Generate tightly cropped true vector PDF figures + 1280x720 social proof card for GenomeLogic."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Liberation Sans", "DejaVu Sans"],
    "font.size": 8.5,
    "axes.titlesize": 9.2,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 8.0,
    "ytick.labelsize": 8.0,
    "legend.fontsize": 7.6,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

BASE = "/root/publication-kits/20261217-mega-breakthroughs/genomelogic"
REC = json.load(open(f"{BASE}/receipts/genomelogic_master_receipts.json"))
FIGDIR = f"{BASE}/figures"
os.makedirs(FIGDIR, exist_ok=True)

# Okabe-Ito colorblind-safe palette
C_BLUE   = "#0072B2"
C_ORANGE = "#E69F00"
C_RED    = "#D55E00"
C_GREEN  = "#009E73"
C_PURPLE = "#CC79A7"
C_GRAY   = "#7F8C8D"
C_DARK   = "#2C3E50"

# ---------------------------------------------------------------------------
# FIGURE 1: CSpec Registry Structural Defects + Live pointRules Inversion Map
# ---------------------------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.8, 3.3), gridspec_kw={"width_ratios": [1.0, 1.15]})

# Panel A: Horizontal stacked bars (before vs after repair)
cats = [
    "mainRules\n(n = 90)",
    "mainRules\nrepaired",
    "pointRules\n(n = 54)",
    "pointRules\nrepaired",
]
y = np.arange(len(cats))
# Counts normalized to % for clean comparison with exact count annotations
# mainRules: 60 P->VUS, 15 LP->VUS, 15 monotone
# pointRules: 15 operator-inverted, 39 clean
p_vus = np.array([60/90*100, 0, 0, 0])
lp_vus = np.array([15/90*100, 0, 0, 0])
inv_pr = np.array([0, 0, 15/54*100, 0])
clean  = np.array([15/90*100, 100, 39/54*100, 100])

h = 0.56
ax1.barh(y, p_vus, height=h, color=C_RED, label="P -> VUS drop")
ax1.barh(y, lp_vus, left=p_vus, height=h, color=C_ORANGE, label="LP -> VUS drop")
ax1.barh(y, inv_pr, left=p_vus+lp_vus, height=h, color=C_PURPLE, label=">= inversion bug")
ax1.barh(y, clean, left=p_vus+lp_vus+inv_pr, height=h, color=C_GREEN, label="Sound & monotone")

ax1.text(33, 0, "60 (66.7%)", ha="center", va="center", color="white", fontweight="bold", fontsize=7.5)
ax1.text(75, 0, "15", ha="center", va="center", color=C_DARK, fontweight="bold", fontsize=7.5)
ax1.text(91.7, 0, "15", ha="center", va="center", color="white", fontweight="bold", fontsize=7.2)
ax1.text(50, 1, "90 / 90 (100%)", ha="center", va="center", color="white", fontweight="bold", fontsize=7.6)
ax1.text(13.9, 2, "15 (27.8%)", ha="center", va="center", color="white", fontweight="bold", fontsize=7.3)
ax1.text(63.9, 2, "39 / 54 (72.2%)", ha="center", va="center", color="white", fontweight="bold", fontsize=7.5)
ax1.text(50, 3, "54 / 54 (100%)", ha="center", va="center", color="white", fontweight="bold", fontsize=7.6)

ax1.set_yticks(y)
ax1.set_yticklabels(cats)
ax1.invert_yaxis()
ax1.set_xlim(0, 100)
ax1.set_xticks([0, 25, 50, 75, 100])
ax1.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
ax1.set_xlabel("Share of Published ClinGen CSpec RuleSets")
ax1.set_title("A. Registry JSON Defects Before & After Repair", loc="left", fontweight="bold")
ax1.legend(loc="lower center", bbox_to_anchor=(0.48, -0.45), ncol=2, frameon=False, handlelength=1.1, columnspacing=0.9)

# Panel B: Live pointRules integer score classification map (-10 to +13)
scores = np.arange(-10, 14)
specs = [
    ("GN001\n(ACMG base)", "clean"),
    ("TP53, Glaucoma (2)\n(6 specs, >=-2)", "neg2"),
    ("X-IRD, LGMD\n(9 specs, >=-1)", "neg1"),
]
# Map each cell to status code: 0=Benign, 1=LB, 2=VUS, 3=LP, 4=P, 5=DEAD ZONE, 6=COLLISION (LB + VUS/LP/P)
status_colors = {
    0: "#4E79A7",  # Benign
    1: "#76B7B2",  # LB
    2: "#D3D3D3",  # VUS
    3: "#F28E2B",  # LP
    4: "#E15759",  # P
    5: "#1A1A1A",  # Dead zone (0 rules fire!)
    6: "#B03A2E",  # Dual-class collision (LB + P/LP/VUS!)
}
for row_i, (_, kind) in enumerate(specs):
    for s in scores:
        if kind == "clean":
            if s <= -7: st = 0
            elif s <= -1: st = 1
            elif s <= 5: st = 2
            elif s <= 9: st = 3
            else: st = 4
        elif kind == "neg2":
            if s <= -7: st = 0
            elif -6 <= s <= -3: st = 5  # DEAD ZONE!
            elif s == -2: st = 1        # LB only
            else: st = 6                # COLLISION: LB & (VUS/LP/P)!
        else:
            if s <= -7: st = 0
            elif -6 <= s <= -2: st = 5  # DEAD ZONE!
            elif s == -1: st = 1        # LB only
            else: st = 6                # COLLISION: LB & (VUS/LP/P)!
        rect = mpatches.Rectangle((s - 0.45, row_i - 0.34), 0.90, 0.68,
                                  facecolor=status_colors[st], edgecolor="white", linewidth=0.5)
        ax2.add_patch(rect)
        if st == 5:
            ax2.text(s, row_i, "0", ha="center", va="center", color="white", fontsize=6.4, fontweight="bold")
        elif st == 6 and s in (0, 6, 10):
            ax2.text(s, row_i, "!", ha="center", va="center", color="#FFEB3B", fontsize=7.0, fontweight="bold")

ax2.set_xlim(-10.6, 13.6)
ax2.set_ylim(-0.6, 2.6)
ax2.invert_yaxis()
ax2.set_xticks([-10, -6, -2, 0, 6, 10, 13])
ax2.set_yticks([0, 1, 2])
ax2.set_yticklabels([s[0] for s in specs], fontsize=7.4)
ax2.set_xlabel("Tavtigian Point Score")
ax2.set_title("B. pointRules Rule 4 Operator-Inversion Map", loc="left", fontweight="bold")
# Custom legend below panel B
leg_b = [
    mpatches.Patch(color="#4E79A7", label="B"),
    mpatches.Patch(color="#76B7B2", label="LB"),
    mpatches.Patch(color="#D3D3D3", label="VUS"),
    mpatches.Patch(color="#F28E2B", label="LP"),
    mpatches.Patch(color="#E15759", label="P"),
    mpatches.Patch(color="#1A1A1A", label="Dead zone (0 rules)"),
    mpatches.Patch(color="#B03A2E", label="Multi-match (LB + VUS/LP/P)"),
]
ax2.legend(handles=leg_b, loc="lower center", bbox_to_anchor=(0.46, -0.45), ncol=4, frameon=False,
           fontsize=7.0, handlelength=0.9, columnspacing=0.6)

plt.tight_layout()
plt.subplots_adjust(bottom=0.31, wspace=0.58)
fig.savefig(f"{FIGDIR}/fig1_cspec_defects.pdf", bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------------------
# FIGURE 2: Holdout Proxy-Labelled Kappa_1/Kappa_0 + Within-Gene Stratification + Pejaver Cap
# ---------------------------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.8, 2.95), gridspec_kw={"width_ratios": [1.18, 1.0]})

kdata = REC["holdout_proxy_kappa"]
strat = REC["stratified_sensitivity_pp3_pm1"]["missense_within_gene_stratified"]
pairs = ["PP3xPM1", "PP3xPM2", "PM1xPM2", "PP3xPP2"]
pair_lbls = ["PP3 x PM1\n(in silico + hotspot)", "PP3 x PM2\n(in silico + rare)", "PM1 x PM2\n(hotspot + rare)", "PP3 x PP2\n(in silico + missense)"]
y = np.arange(len(pairs))

for idx, (tk, col, off, lbl) in enumerate([
    ("t_func", C_BLUE, -0.18, "Functional proxy (PS3 vs BS3)"),
    ("t_hold", C_RED,   0.18, "Holdout-criteria proxy"),
]):
    vals, lo, hi = [], [], []
    for p in pairs:
        row = [x for x in kdata if x["truth"] == tk and x["pair"] == p][0]
        v = row["ratio_k1_over_k0"]
        vals.append(v)
        lo.append(v - row["ratio_ci95"][0])
        hi.append(row["ratio_ci95"][1] - v)
    ax1.errorbar(vals, y + off, xerr=[lo, hi], fmt="o", color=col, markersize=4.6,
                 elinewidth=1.4, capsize=2.6, label=lbl)

# Overlay within-gene stratified missense sensitivity check on PP3 x PM1
vs = strat["ratio_k1_over_k0"]
ax1.errorbar([vs], [0.0], xerr=[[vs - strat["ratio_ci95"][0]], [strat["ratio_ci95"][1] - vs]],
             fmt="D", color=C_GREEN, markersize=5.2, elinewidth=1.5, capsize=2.8,
             label="Within-gene missense (32 genes)")

ax1.axvline(1.0, color=C_DARK, linestyle="--", linewidth=1.0, label=r"Exact naive LR ($\kappa_1/\kappa_0 = 1$)")
ax1.set_yticks(y)
ax1.set_yticklabels(pair_lbls, fontsize=7.6)
ax1.invert_yaxis()
ax1.set_xlim(0.0, 2.7)
ax1.set_xticks([0.0, 0.5, 1.0, 1.5, 2.0, 2.5])
ax1.set_xlabel(r"Class-Conditional Ratio $\kappa_1 / \kappa_0$ (< 1 = Naive Overstatement)")
ax1.set_title("A. Proxy-Labelled Dependence Ratios", loc="left", fontweight="bold")
ax1.legend(loc="upper right", frameon=True, framealpha=0.95, edgecolor="#D5D8DC", fontsize=6.5)

# Panel B: Pejaver 2022 cap blind spot across 1,070 eRepo PP3+PM1 curations
combos = REC["erepo"]["pejaver_pp3_pm1_combos"]
order_c = [("P+M", "P+M\n(3 pts)", 3),
           ("P+P", "P+P\n(2 pts)", 2),
           ("M+M", "M+M\n(4 pts)", 4),
           ("P+S", "P+S\n(5 pts)", 5),
           ("M+P", "M+P\n(3 pts)", 3),
           ("S+M", "S+M\n(6 pts)", 6),
           ("S+P", "S+P\n(5 pts)", 5)]
xs = np.arange(len(order_c))
cnts = [combos.get(k, 0) for k, _, _ in order_c]
cols = [C_RED if pts <= 4 else C_GREEN for _, _, pts in order_c]
bars = ax2.bar(xs, cnts, color=cols, width=0.68)
for b, c in zip(bars, cnts):
    if c > 0:
        ax2.text(b.get_x() + b.get_width()/2, c + 12, str(c), ha="center", va="bottom", fontsize=7.4, fontweight="bold")
ax2.set_xticks(xs)
ax2.set_xticklabels([lbl for _, lbl, _ in order_c], fontsize=7.2)
ax2.set_xlabel("PP3 + PM1 Strength (P=Sup, M=Mod, S=Str)")
ax2.set_ylim(0, 500)
ax2.set_yticks([0, 100, 200, 300, 400, 500])
ax2.set_ylabel("Live 3-Star eRepo Curations")
ax2.set_title("B. Pejaver 2022 4-Pt Cap Blind Spot (n = 1,070)", loc="left", fontweight="bold")
leg_p = [
    mpatches.Patch(color=C_RED, label="<= 4 pts: Cap inactive (984, 92.0%)"),
    mpatches.Patch(color=C_GREEN, label="> 4 pts: Cap active (86, 8.0%)"),
]
ax2.legend(handles=leg_p, loc="upper right", frameon=True, framealpha=0.9, edgecolor="none", fontsize=7.0)

plt.tight_layout()
fig.savefig(f"{FIGDIR}/fig2_collider_free_kappa.pdf", bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------------------
# FIGURE 3: ClinVar Pure-Code Unreproducible Stratification + Ophthalmology IRD Genes
# ---------------------------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.8, 2.85), gridspec_kw={"width_ratios": [1.2, 1.0]})

dirs = REC["clinvar"]["top_directions"][:8]
d_lbls = [d["direction"].replace("Likely Pathogenic", "LP").replace("Likely Benign", "LB").replace("Pathogenic", "P").replace("Benign", "B").replace(" | ", "\n(") + ")" for d in dirs]
d_cnts = [d["count"] for d in dirs]
y1 = np.arange(len(dirs))
ax1.barh(y1, d_cnts, color=C_BLUE, height=0.64)
for i, c in enumerate(d_cnts):
    ax1.text(c + 8, i, str(c), va="center", ha="left", fontsize=7.4, fontweight="bold")
ax1.set_yticks(y1)
ax1.set_yticklabels(d_lbls, fontsize=6.9)
ax1.invert_yaxis()
ax1.set_xlim(0, 560)
ax1.set_xticks([0, 100, 200, 300, 400, 500])
ax1.set_xlabel("Unreproducible ClinVar SCVs (Total = 1,741)")
ax1.set_title("A. Reported vs Framework Classification Mismatches", loc="left", fontweight="bold")

# Panel B: Ophthalmology IRD unreproducible genes
ird = list(REC["clinvar"]["ophth_ird_unreproducible_by_gene"].items())
g_names = [x[0] for x in ird]
g_cnts = [x[1] for x in ird]
y2 = np.arange(len(ird))
ax2.barh(y2, g_cnts, color=C_ORANGE, height=0.64)
for i, c in enumerate(g_cnts):
    ax2.text(c + 0.12, i, str(c), va="center", ha="left", fontsize=7.6, fontweight="bold")
ax2.set_yticks(y2)
ax2.set_yticklabels(g_names, fontsize=7.8, style="italic")
ax2.invert_yaxis()
ax2.set_xlim(0, 5.0)
ax2.set_xticks([0, 1, 2, 3, 4, 5])
ax2.set_xlabel("Unreproducible SCVs (21 / 345 in 39-Gene Panel)")
ax2.set_title("B. Ophthalmic Mendelian Disease Genes", loc="left", fontweight="bold")

plt.tight_layout()
fig.savefig(f"{FIGDIR}/fig3_clinvar_stratification.pdf", bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------------------
# SOCIAL VISUAL PROOF CARD (1280x720 PNG)
# ---------------------------------------------------------------------------
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#0B192C")
ax = fig.add_axes([0, 0, 1, 1], facecolor="#0B192C")
ax.axis("off")

# Title banner
ax.text(0.05, 0.90, "GENOMELOGIC  |  FORMAL VERIFICATION OF NIH / CLINGEN VARIANT CLASSIFICATION",
        color="#5DADE2", fontsize=14, fontweight="bold")
ax.text(0.05, 0.81, "83.3% of ClinGen mainRules Fail Monotonicity — and 27.8% of\npointRules Invert ≤ to ≥, Colliding Pathogenic with Likely Benign",
        color="white", fontsize=23, fontweight="bold", va="top")

# 4 Big Metric Tiles
tiles = [
    ("75 / 90", "83.3% of CSpec mainRules\nfail admissible monotonicity\n(19/23 templates; 28 live)", C_RED),
    ("15 / 54", "27.8% of CSpec pointRules\ninvert <= to >= (TP53,\nGlaucoma, X-linked IRD)", C_PURPLE),
    ("92.0%", "984 / 1,070 live PP3+PM1\ncurations sit <= 4-pt cap\n(within-gene +1.09 pts)", C_ORANGE),
    ("0 / 90", "Lean 4.33.1 proven repair\n+ cspec-lint eliminates\n100% of JSON syntax bugs", C_GREEN),
]
for i, (big, sub, col) in enumerate(tiles):
    x0 = 0.05 + i * 0.232
    rect = mpatches.FancyBboxPatch((x0, 0.36), 0.198, 0.31, boxstyle="round,pad=0.008,rounding_size=0.02",
                                   facecolor="#13294B", edgecolor=col, linewidth=2.6)
    ax.add_patch(rect)
    ax.text(x0 + 0.099, 0.565, big, color=col, fontsize=30, fontweight="bold", ha="center", va="center")
    ax.text(x0 + 0.099, 0.435, sub, color="#E5E8E8", fontsize=11.2, ha="center", va="center", linespacing=1.35)

# Concrete code/json proof strip at bottom
strip = mpatches.FancyBboxPatch((0.05, 0.11), 0.90, 0.19, boxstyle="round,pad=0.01,rounding_size=0.015",
                                facecolor="#0F223D", edgecolor="#34495E", linewidth=1.5)
ax.add_patch(strip)
ax.text(0.07, 0.255, "LIVE REGISTRY EVIDENCE (PINNED DEC 2026 SNAPSHOTS  |  LEAN 4.33.1 KERNEL + LEANCHECKER EXIT 0)",
        color="#85C1E9", fontsize=11, fontweight="bold")
ax.text(0.07, 0.19, "• GFAP ClinVar 2132009 (GN157 v1.0, Aug 2026): adding PM1 drops Likely Pathogenic → VUS; dropping PM1 restores LP.",
        color="white", fontsize=11.4)
ax.text(0.07, 0.135, "• TP53 (GN009), Glaucoma (GN019/GN104), X-linked IRD (GN165, Dec 4 2026): Rule 4 ≥-2/≥-1 creates [-6,-3] dead zone & collides +10 P with LB.",
        color="white", fontsize=11.2)

ax.text(0.05, 0.045, "Christopher Hamilton, O.D. (ORCID 0009-0007-5367-8615)  |  32 Lean 4.33.1 Theorems  |  0 Independent Verifier Discrepancies",
        color="#ABB2B9", fontsize=11)

fig.savefig(f"{FIGDIR}/visual_proof_card.png", dpi=100)
plt.close(fig)
print("Generated GenomeLogic vector PDF figures + visual_proof_card.png successfully.")
