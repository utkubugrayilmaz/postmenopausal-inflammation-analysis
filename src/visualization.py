# """
# visualization.py
# ----------------
# Yayın kalitesinde grafikler. Tüm grafikler outputs/figures/'a 300 DPI kaydedilir.
# """
# import logging
#
# import matplotlib.pyplot as plt
# import matplotlib as mpl
# import numpy as np
# import pandas as pd
# import seaborn as sns
# from scipy import stats
#
# from . import config as cfg
#
# logger = logging.getLogger(__name__)
#
# # --------- Global stil ---------
# sns.set_theme(style="whitegrid", context="talk", font_scale=0.85)
# mpl.rcParams.update({
#     "figure.dpi": 110,
#     "savefig.dpi": 300,
#     "savefig.bbox": "tight",
#     "font.family": "DejaVu Sans",  # Türkçe karakter güvenli
#     "axes.titleweight": "bold",
#     "axes.spines.top": False,
#     "axes.spines.right": False,
# })
#
# INFLAMMATORY_INDICES = ["nlr", "plr", "mlr", "sii", "siri"]
#
#
# def _label(col: str) -> str:
#     """DISPLAY_LABELS lookup."""
#     return cfg.DISPLAY_LABELS.get(col, col)
#
#
# # --------------------------------------------------------------------
# # 1) KORELASYON HEATMAP
# # --------------------------------------------------------------------
# def plot_correlation_heatmap(rho: pd.DataFrame, pval: pd.DataFrame,
#                               filename: str = "01_correlation_heatmap.png"):
#     """İnflamatuar indeksler vs klinik değişkenler heatmap'i."""
#     rho_disp = rho.copy()
#     rho_disp.index = [_label(c) for c in rho.index]
#     rho_disp.columns = [_label(c) for c in rho.columns]
#
#     annot = rho_disp.copy().astype(str)
#     for i, ridx in enumerate(rho.index):
#         for j, cidx in enumerate(rho.columns):
#             r = rho.loc[ridx, cidx]
#             p = pval.loc[ridx, cidx]
#             if pd.isna(r):
#                 annot.iloc[i, j] = ""
#                 continue
#             stars = ""
#             if pd.notna(p):
#                 if p < 0.001: stars = "***"
#                 elif p < 0.01: stars = "**"
#                 elif p < 0.05: stars = "*"
#             annot.iloc[i, j] = f"{r:.2f}{stars}"
#
#     fig, ax = plt.subplots(figsize=(max(10, len(rho.columns) * 0.9), 5))
#     sns.heatmap(
#         rho_disp.astype(float),
#         annot=annot.values, fmt="",
#         cmap="RdBu_r", center=0, vmin=-1, vmax=1,
#         cbar_kws={"label": "Spearman ρ"},
#         linewidths=0.5, linecolor="white",
#         ax=ax,
#     )
#     ax.set_title(
#         "İnflamatuar İndeksler ile Klinik Değişkenler Arasındaki Korelasyon\n"
#         "(*p<0.05, **p<0.01, ***p<0.001)",
#         pad=15,
#     )
#     ax.set_xlabel("")
#     ax.set_ylabel("")
#     plt.xticks(rotation=35, ha="right")
#     plt.yticks(rotation=0)
#
#     out = cfg.FIGURES_DIR / filename
#     plt.savefig(out)
#     plt.close()
#     logger.info(f"🖼️  {out}")
#
#
# # --------------------------------------------------------------------
# # 2) SCATTER + REGRESSION (panel)
# # --------------------------------------------------------------------
# def plot_index_vs_outcome_grid(df: pd.DataFrame,
#                                 indices: list = ("nlr", "sii"),
#                                 outcomes: list = ("mrs_total", "bdi_total"),
#                                 filename: str = "02_scatter_regression.png"):
#     """Inflamatuar indeks vs MRS/BDI scatter + regresyon eğrisi."""
#     indices = list(indices)
#     outcomes = list(outcomes)
#
#     fig, axes = plt.subplots(len(indices), len(outcomes),
#                              figsize=(6 * len(outcomes), 5 * len(indices)))
#     # Tek satır/tek sütun durumlarında axes'i 2D yap
#     if len(indices) == 1 and len(outcomes) == 1:
#         axes = np.array([[axes]])
#     elif len(indices) == 1:
#         axes = np.array([axes])
#     elif len(outcomes) == 1:
#         axes = axes.reshape(-1, 1)
#
#     for i, idx in enumerate(indices):
#         for j, out_col in enumerate(outcomes):
#             ax = axes[i, j]
#             if idx not in df.columns or out_col not in df.columns:
#                 ax.set_visible(False)
#                 continue
#             sub = df[[idx, out_col]].dropna()
#             if len(sub) < 5:
#                 ax.text(0.5, 0.5, f"Yetersiz veri (n={len(sub)})",
#                         ha="center", va="center", transform=ax.transAxes)
#                 ax.set_xlabel(_label(idx))
#                 ax.set_ylabel(_label(out_col))
#                 continue
#
#             rho, pval = stats.spearmanr(sub[idx], sub[out_col])
#
#             sns.regplot(
#                 data=sub, x=idx, y=out_col, ax=ax,
#                 scatter_kws={"alpha": 0.6, "s": 60, "edgecolor": "white",
#                              "color": "#2c3e50"},
#                 line_kws={"color": "#c0392b", "lw": 2},
#                 ci=95,
#             )
#             ax.set_xlabel(_label(idx))
#             ax.set_ylabel(_label(out_col))
#
#             sig = "***" if pval < 0.001 else "**" if pval < 0.01 else "*" if pval < 0.05 else "ns"
#             ax.set_title(f"ρ = {rho:.2f}   (p = {pval:.3f} {sig})   n = {len(sub)}",
#                          fontsize=11)
#
#     fig.suptitle("İnflamatuar İndeksler ile Menopozal & Depresif Belirtiler",
#                  fontsize=14, y=1.00)
#     plt.tight_layout()
#
#     out = cfg.FIGURES_DIR / filename
#     plt.savefig(out)
#     plt.close()
#     logger.info(f"🖼️  {out}")
#
#
# # --------------------------------------------------------------------
# # 3) BMI-STRATIFIED BOX PLOTS (radar yerine, daha stabil)
# # --------------------------------------------------------------------
# def plot_bmi_stratified_boxes(df: pd.DataFrame,
#                                 filename: str = "03_bmi_stratified_boxplot.png"):
#     """BMI kategorilerine göre inflamatuar indeks dağılımı."""
#     if "bmi_category" not in df.columns:
#         logger.warning("bmi_category yok, atlanıyor.")
#         return
#
#     indices = [c for c in INFLAMMATORY_INDICES if c in df.columns]
#     if not indices:
#         logger.warning("Çizilecek inflamatuar indeks yok.")
#         return
#
#     fig, axes = plt.subplots(1, len(indices), figsize=(4.2 * len(indices), 5.2),
#                              sharey=False)
#     if len(indices) == 1:
#         axes = [axes]
#
#     palette = {"Zayıf": "#3498db", "Normal": "#2ecc71",
#                "Fazla Kilolu": "#f39c12", "Obez": "#e74c3c"}
#
#     # BMI sıralaması
#     cat_order = ["Zayıf", "Normal", "Fazla Kilolu", "Obez"]
#     present_cats = [c for c in cat_order if c in df["bmi_category"].cat.categories]
#
#     for ax, idx in zip(axes, indices):
#         sub = df[["bmi_category", idx]].dropna()
#         if sub.empty:
#             ax.set_visible(False)
#             continue
#
#         sns.boxplot(
#             data=sub, x="bmi_category", y=idx, ax=ax,
#             order=present_cats,
#             hue="bmi_category",  # ← EKLENDİ
#             palette=palette,
#             legend=False,  # ← EKLENDİ
#             width=0.55, fliersize=0,
#         )
#         sns.stripplot(
#             data=sub, x="bmi_category", y=idx, ax=ax,
#             order=present_cats,
#             color="black", alpha=0.45, size=4, jitter=0.18,
#         )
#
#         # Kruskal-Wallis p-değeri
#         groups = [g[idx].dropna().values for _, g in sub.groupby("bmi_category", observed=True)]
#         groups = [g for g in groups if len(g) >= 3]
#         if len(groups) >= 2:
#             try:
#                 _, p = stats.kruskal(*groups)
#                 sig = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "ns"
#                 ax.set_title(f"{_label(idx)}\nKruskal-Wallis p={p:.3f} {sig}",
#                              fontsize=11)
#             except ValueError:
#                 ax.set_title(_label(idx), fontsize=11)
#         else:
#             ax.set_title(_label(idx), fontsize=11)
#
#         ax.set_xlabel("")
#         ax.set_ylabel(_label(idx))
#         ax.tick_params(axis="x", rotation=20)
#
#     fig.suptitle("VKİ Kategorilerine Göre İnflamatuar İndeks Dağılımı",
#                  fontsize=14, y=1.02)
#     plt.tight_layout()
#
#     out = cfg.FIGURES_DIR / filename
#     plt.savefig(out)
#     plt.close()
#     logger.info(f"🖼️  {out}")
#
#
# # --------------------------------------------------------------------
# # 4) DAĞILIM PROFİLİ (histogram + KDE)
# # --------------------------------------------------------------------
# def plot_index_distributions(df: pd.DataFrame,
#                               filename: str = "04_index_distributions.png"):
#     """İnflamatuar indekslerin dağılımı + medyan referans çizgisi."""
#     indices = [c for c in INFLAMMATORY_INDICES if c in df.columns]
#     if not indices:
#         return
#
#     n = len(indices)
#     cols = min(3, n)
#     rows = int(np.ceil(n / cols))
#     fig, axes = plt.subplots(rows, cols, figsize=(5 * cols, 4 * rows))
#     axes = np.atleast_1d(axes).flatten()
#
#     for ax, idx in zip(axes, indices):
#         s = df[idx].dropna()
#         if len(s) < 3:
#             ax.set_visible(False)
#             continue
#         sns.histplot(s, kde=True, ax=ax, color="#2980b9",
#                      bins=min(20, max(8, len(s) // 4)),
#                      edgecolor="white")
#         med = s.median()
#         ax.axvline(med, color="#c0392b", linestyle="--", lw=1.8,
#                    label=f"Medyan = {med:.2f}")
#         ax.set_xlabel(_label(idx))
#         ax.set_ylabel("Frekans")
#         ax.set_title(f"{_label(idx)}  (n={len(s)})", fontsize=11)
#         ax.legend(fontsize=9)
#
#     # Boş axes'leri gizle
#     for ax in axes[len(indices):]:
#         ax.set_visible(False)
#
#     fig.suptitle("İnflamatuar İndekslerin Dağılımları", fontsize=14, y=1.00)
#     plt.tight_layout()
#
#     out = cfg.FIGURES_DIR / filename
#     plt.savefig(out)
#     plt.close()
#     logger.info(f"🖼️  {out}")
#
#
# # --------------------------------------------------------------------
# # 5) TÜM MRS ALT BOYUTLARI vs SII (Lollipop chart)
# # --------------------------------------------------------------------
# def plot_mrs_subscale_correlations(df: pd.DataFrame,
#                                      index_col: str = "sii",
#                                      filename: str = "05_mrs_subscales_lollipop.png"):
#     """SII (veya başka bir indeks) ile tüm MRS alt boyutları arasındaki korelasyon."""
#     if index_col not in df.columns:
#         return
#
#     mrs_items = [c for c in df.columns if c.startswith("mrs_") and c != "mrs_total"]
#     mrs_items = [c for c in mrs_items if df[c].notna().sum() >= 5]
#     if not mrs_items:
#         return
#
#     rows = []
#     for item in mrs_items:
#         sub = df[[index_col, item]].dropna()
#         if len(sub) < 5:
#             continue
#         rho, pval = stats.spearmanr(sub[index_col], sub[item])
#         rows.append({"item": item, "rho": rho, "pval": pval, "n": len(sub)})
#
#     res = pd.DataFrame(rows).sort_values("rho")
#     if res.empty:
#         return
#
#     res["label"] = res["item"].map(lambda c: _label(c))
#     res["color"] = res["rho"].apply(lambda r: "#c0392b" if r > 0 else "#2980b9")
#     res["sig"] = res["pval"].apply(
#         lambda p: "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""
#     )
#
#     fig, ax = plt.subplots(figsize=(9, max(4, 0.45 * len(res))))
#     ax.hlines(y=res["label"], xmin=0, xmax=res["rho"],
#               color=res["color"], lw=2.5, alpha=0.8)
#     ax.scatter(res["rho"], res["label"], color=res["color"], s=120, zorder=3,
#                edgecolor="white", lw=1.5)
#     ax.axvline(0, color="black", lw=0.8)
#
#     # Anlamlılık yıldızı + n değeri
#     for _, row in res.iterrows():
#         offset = 0.02 if row["rho"] >= 0 else -0.02
#         ha = "left" if row["rho"] >= 0 else "right"
#         ax.text(row["rho"] + offset, row["label"],
#                 f" {row['sig']} (n={row['n']})",
#                 va="center", ha=ha, fontsize=9)
#
#     ax.set_xlabel(f"Spearman ρ  ({_label(index_col)} ile)")
#     ax.set_ylabel("")
#     ax.set_title(f"MRS Alt Boyutları ↔ {_label(index_col)}\n"
#                  f"(*p<0.05, **p<0.01, ***p<0.001)", pad=12)
#     ax.set_xlim(-1, 1)
#
#     plt.tight_layout()
#     out = cfg.FIGURES_DIR / filename
#     plt.savefig(out)
#     plt.close()
#     logger.info(f"🖼️  {out}")
#
#
# # --------------------------------------------------------------------
# # 6) MASTER PIPELINE
# # --------------------------------------------------------------------
# def generate_all_figures(df: pd.DataFrame, corr_results: dict):
#     """Tüm görselleştirmeleri sırayla üretir."""
#     logger.info("=" * 60)
#     logger.info("🎨 GÖRSELLEŞTİRME BAŞLIYOR")
#     logger.info("=" * 60)
#
#     plot_correlation_heatmap(corr_results["rho"], corr_results["pval"])
#     plot_index_vs_outcome_grid(df, indices=("nlr", "sii"),
#                                  outcomes=("mrs_total", "bdi_total"))
#     plot_bmi_stratified_boxes(df)
#     plot_index_distributions(df)
#     plot_mrs_subscale_correlations(df, index_col="sii")
#     # Bonus: NLR için de aynı lollipop'u üret
#     plot_mrs_subscale_correlations(df, index_col="nlr",
#                                      filename="06_mrs_subscales_nlr_lollipop.png")
#
#     logger.info(f"✅ Tüm grafikler: {cfg.FIGURES_DIR}")


"""
visualization.py
----------------
Yayın kalitesinde grafikler. Tüm grafikler outputs/figures/'a 300 DPI kaydedilir.
"""
import logging

import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

from . import config as cfg

logger = logging.getLogger(__name__)

# --------- Global stil ---------
sns.set_theme(style="whitegrid", context="talk", font_scale=0.85)
mpl.rcParams.update({
    "figure.dpi": 110,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "font.family": "DejaVu Sans",
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
})

INFLAMMATORY_INDICES = ["nlr", "plr", "mlr", "sii", "siri"]


def _label(col: str) -> str:
    """DISPLAY_LABELS lookup."""
    return cfg.DISPLAY_LABELS.get(col, col)


def _stars(p: float) -> str:
    """p değerine göre yıldız döndürür."""
    if pd.isna(p):
        return ""
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return ""


# --------------------------------------------------------------------
# 1) KORELASYON HEATMAP
# --------------------------------------------------------------------
def plot_correlation_heatmap(rho: pd.DataFrame, pval: pd.DataFrame,
                              filename: str = "01_correlation_heatmap.png"):
    """İnflamatuar indeksler vs klinik değişkenler heatmap'i."""
    rho_disp = rho.copy()
    rho_disp.index = [_label(c) for c in rho.index]
    rho_disp.columns = [_label(c) for c in rho.columns]

    annot = rho_disp.copy().astype(str)
    for i, ridx in enumerate(rho.index):
        for j, cidx in enumerate(rho.columns):
            r = rho.loc[ridx, cidx]
            p = pval.loc[ridx, cidx]
            if pd.isna(r):
                annot.iloc[i, j] = ""
                continue
            annot.iloc[i, j] = f"{r:.2f}{_stars(p)}"

    fig, ax = plt.subplots(figsize=(max(10, len(rho.columns) * 0.9), 5))
    sns.heatmap(
        rho_disp.astype(float),
        annot=annot.values, fmt="",
        cmap="RdBu_r", center=0, vmin=-1, vmax=1,
        cbar_kws={"label": "Spearman ρ"},
        linewidths=0.5, linecolor="white",
        ax=ax,
    )
    ax.set_title(
        "İnflamatuar İndeksler ile Klinik Değişkenler Arasındaki Korelasyon\n"
        "(*p<0.05, **p<0.01, ***p<0.001)",
        pad=15,
    )
    ax.set_xlabel("")
    ax.set_ylabel("")
    plt.xticks(rotation=35, ha="right")
    plt.yticks(rotation=0)

    out = cfg.FIGURES_DIR / filename
    plt.savefig(out)
    plt.close()
    logger.info(f"🖼️  {out}")


# --------------------------------------------------------------------
# 2) SCATTER + REGRESSION (anlamlı çiftler)
# --------------------------------------------------------------------
def plot_significant_scatter_grid(df: pd.DataFrame,
                                  filename: str = "02_scatter_significant.png"):
    """
    Anlamlı korelasyon bulgularını scatter + LOWESS eğrisi ile gösterir.

    Robust tasarım:
      - X-axis: %1-99 percentile'a clip (outlier'lar görsel olarak kırpılır)
      - Y-axis: veri aralığına sınırlı (fizyolojik olarak negatif olamaz)
      - CI yerine LOWESS smoother (rank-based Spearman ile tutarlı)
    """
    # (index, target, klinik açıklama)
    pairs = [
        ("nlr", "hdl", "NLR ↔ HDL — Anti-inflamatuar lipoprotein hipotezi"),
        ("siri", "hdl", "SIRI ↔ HDL — Sistemik inflamasyon ile HDL ilişkisi"),
        ("mlr", "bmi", "MLR ↔ VKİ — Metabolik inflamasyon"),
        ("sii", "age", "SII ↔ Yaş — İmmünosenescence hipotezi"),
    ]
    pairs = [(i, t, lbl) for i, t, lbl in pairs
             if i in df.columns and t in df.columns]
    if not pairs:
        return

    n = len(pairs)
    cols = 2
    rows = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(7 * cols, 5.5 * rows))
    axes = np.atleast_1d(axes).flatten()

    for ax, (idx, tgt, header) in zip(axes, pairs):
        sub = df[[idx, tgt]].dropna()
        if len(sub) < 5:
            ax.text(0.5, 0.5, f"Yetersiz veri (n={len(sub)})",
                    ha="center", va="center", transform=ax.transAxes)
            continue

        # Spearman (orijinal — tüm veriyle)
        rho, pval = stats.spearmanr(sub[idx], sub[tgt])

        # Görsel için x-axis'i %1-99 percentile'a clip et
        x_lo, x_hi = sub[idx].quantile([0.01, 0.99])
        y_lo, y_hi = sub[tgt].quantile([0.01, 0.99])
        # Margin ekle (görsel rahatlık)
        x_margin = (x_hi - x_lo) * 0.08
        y_margin = (y_hi - y_lo) * 0.08

        # Scatter — tüm veriyi göster (kırpılmamış)
        ax.scatter(
            sub[idx], sub[tgt],
            alpha=0.65, s=70, edgecolor="white", color="#2c3e50",
            zorder=3,
        )

        # LOWESS smoother (rank-based, outlier'a dayanıklı)
        try:
            from statsmodels.nonparametric.smoothers_lowess import lowess
            smoothed = lowess(sub[tgt], sub[idx], frac=0.6, return_sorted=True)
            ax.plot(smoothed[:, 0], smoothed[:, 1],
                    color="#c0392b", lw=2.5, zorder=4, label="LOWESS")
        except ImportError:
            # statsmodels yoksa basit lineer regresyon kullan
            sns.regplot(
                data=sub, x=idx, y=tgt, ax=ax,
                scatter=False,
                line_kws={"color": "#c0392b", "lw": 2.2},
                ci=None,
            )

        ax.set_xlabel(_label(idx))
        ax.set_ylabel(_label(tgt))

        # Robust axis limits (outlier'lar görsel olarak kırpılır)
        ax.set_xlim(max(0, x_lo - x_margin), x_hi + x_margin)
        # Y-axis: fizyolojik olarak negatif olamayan değerler için 0 alt sınır
        ax.set_ylim(max(0, y_lo - y_margin), y_hi + y_margin)

        sig = _stars(pval) or "ns"
        ax.set_title(
            f"{header}\nρ = {rho:.2f}   (p = {pval:.4f} {sig})   n = {len(sub)}",
            fontsize=10,
        )

        # Eğer outlier kırpıldıysa not ekle
        n_clipped = ((sub[idx] > x_hi + x_margin) | (sub[idx] < x_lo - x_margin)
                     | (sub[tgt] > y_hi + y_margin) | (sub[tgt] < y_lo - y_margin)).sum()
        if n_clipped > 0:
            ax.text(0.98, 0.03, f"görsel kırpma: {n_clipped} outlier",
                    transform=ax.transAxes, fontsize=8, ha="right", va="bottom",
                    color="gray", style="italic")

    for ax in axes[n:]:
        ax.set_visible(False)

    fig.suptitle("Anlamlı Korelasyon Bulguları — İnflamatuar İndeksler\n"
                 "(LOWESS smoother; ρ değerleri tüm veriyle hesaplandı)",
                 fontsize=13, y=1.00)
    plt.tight_layout()

    out = cfg.FIGURES_DIR / filename
    plt.savefig(out)
    plt.close()
    logger.info(f"🖼️  {out}")


# --------------------------------------------------------------------
# 3) BMI-STRATIFIED BOX PLOTS
# --------------------------------------------------------------------
def plot_bmi_stratified_boxes(df: pd.DataFrame,
                                filename: str = "03_bmi_stratified_boxplot.png"):
    """BMI kategorilerine göre inflamatuar indeks dağılımı."""
    if "bmi_category" not in df.columns:
        logger.warning("bmi_category yok, atlanıyor.")
        return

    indices = [c for c in INFLAMMATORY_INDICES if c in df.columns]
    if not indices:
        logger.warning("Çizilecek inflamatuar indeks yok.")
        return

    fig, axes = plt.subplots(1, len(indices), figsize=(4.2 * len(indices), 5.2),
                             sharey=False)
    if len(indices) == 1:
        axes = [axes]

    palette = {"Zayıf": "#3498db", "Normal": "#2ecc71",
               "Fazla Kilolu": "#f39c12", "Obez": "#e74c3c"}

    cat_order = ["Zayıf", "Normal", "Fazla Kilolu", "Obez"]
    present_cats = [c for c in cat_order if c in df["bmi_category"].cat.categories]

    for ax, idx in zip(axes, indices):
        sub = df[["bmi_category", idx]].dropna()
        if sub.empty:
            ax.set_visible(False)
            continue

        sns.boxplot(
            data=sub, x="bmi_category", y=idx, ax=ax,
            order=present_cats,
            hue="bmi_category",
            palette=palette,
            legend=False,
            width=0.55, fliersize=0,
        )
        sns.stripplot(
            data=sub, x="bmi_category", y=idx, ax=ax,
            order=present_cats,
            color="black", alpha=0.45, size=4, jitter=0.18,
        )

        # Outlier'lardan kurtulmak için y-ekseni IQR-bazlı kırpma
        q1, q3 = sub[idx].quantile([0.25, 0.75])
        iqr = q3 - q1
        upper = q3 + 3 * iqr
        lower = max(0, q1 - 1.5 * iqr)
        if sub[idx].max() > upper and iqr > 0:
            ax.set_ylim(lower, upper)
            ax.text(0.98, 0.97, "y-ekseni 3×IQR ile kırpıldı",
                    transform=ax.transAxes, fontsize=8, ha="right", va="top",
                    color="gray", style="italic")

        # Kruskal-Wallis p-değeri
        groups = [g[idx].dropna().values for _, g in sub.groupby("bmi_category", observed=True)]
        groups = [g for g in groups if len(g) >= 3]
        if len(groups) >= 2:
            try:
                _, p = stats.kruskal(*groups)
                sig = _stars(p) or "ns"
                ax.set_title(f"{_label(idx)}\nKruskal-Wallis p={p:.3f} {sig}",
                             fontsize=11)
            except ValueError:
                ax.set_title(_label(idx), fontsize=11)
        else:
            ax.set_title(_label(idx), fontsize=11)

        ax.set_xlabel("")
        ax.set_ylabel(_label(idx))
        ax.tick_params(axis="x", rotation=20)

    fig.suptitle("VKİ Kategorilerine Göre İnflamatuar İndeks Dağılımı",
                 fontsize=14, y=1.02)
    plt.tight_layout()

    out = cfg.FIGURES_DIR / filename
    plt.savefig(out)
    plt.close()
    logger.info(f"🖼️  {out}")


# --------------------------------------------------------------------
# 4) DAĞILIM PROFİLİ
# --------------------------------------------------------------------
def plot_index_distributions(df: pd.DataFrame,
                              filename: str = "04_index_distributions.png"):
    """İnflamatuar indekslerin dağılımı + medyan referans çizgisi."""
    indices = [c for c in INFLAMMATORY_INDICES if c in df.columns]
    if not indices:
        return

    n = len(indices)
    cols = min(3, n)
    rows = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(5 * cols, 4 * rows))
    axes = np.atleast_1d(axes).flatten()

    for ax, idx in zip(axes, indices):
        s = df[idx].dropna()
        if len(s) < 3:
            ax.set_visible(False)
            continue
        sns.histplot(s, kde=True, ax=ax, color="#2980b9",
                     bins=min(20, max(8, len(s) // 4)),
                     edgecolor="white")
        med = s.median()
        ax.axvline(med, color="#c0392b", linestyle="--", lw=1.8,
                   label=f"Medyan = {med:.2f}")
        ax.set_xlabel(_label(idx))
        ax.set_ylabel("Frekans")
        ax.set_title(f"{_label(idx)}  (n={len(s)})", fontsize=11)
        ax.legend(fontsize=9)

    for ax in axes[len(indices):]:
        ax.set_visible(False)

    fig.suptitle("İnflamatuar İndekslerin Dağılımları", fontsize=14, y=1.00)
    plt.tight_layout()

    out = cfg.FIGURES_DIR / filename
    plt.savefig(out)
    plt.close()
    logger.info(f"🖼️  {out}")


# --------------------------------------------------------------------
# 5) MRS ALT BOYUTLARI vs İNDEKS (Lollipop chart)
# --------------------------------------------------------------------
def plot_mrs_subscale_correlations(df: pd.DataFrame,
                                     index_col: str = "sii",
                                     filename: str = "05_mrs_subscales_lollipop.png"):
    """Bir inflamatuar indeks ile tüm MRS alt boyutları arasındaki korelasyon."""
    if index_col not in df.columns:
        return

    mrs_items = [c for c in df.columns if c.startswith("mrs_") and c != "mrs_total"]
    mrs_items = [c for c in mrs_items if df[c].notna().sum() >= 5]
    if not mrs_items:
        return

    rows = []
    for item in mrs_items:
        sub = df[[index_col, item]].dropna()
        if len(sub) < 5:
            continue
        rho, pval = stats.spearmanr(sub[index_col], sub[item])
        rows.append({"item": item, "rho": rho, "pval": pval, "n": len(sub)})

    res = pd.DataFrame(rows).sort_values("rho")
    if res.empty:
        return

    res["label"] = res["item"].map(lambda c: _label(c))
    res["color"] = res["rho"].apply(lambda r: "#c0392b" if r > 0 else "#2980b9")
    res["sig"] = res["pval"].apply(_stars)

    fig, ax = plt.subplots(figsize=(9, max(4, 0.45 * len(res))))
    ax.hlines(y=res["label"], xmin=0, xmax=res["rho"],
              color=res["color"], lw=2.5, alpha=0.8)
    ax.scatter(res["rho"], res["label"], color=res["color"], s=120, zorder=3,
               edgecolor="white", lw=1.5)
    ax.axvline(0, color="black", lw=0.8)

    # x-axis range'i içeriğe adapte et (görsel rahatlık için)
    max_abs = max(abs(res["rho"].min()), abs(res["rho"].max()), 0.4)
    ax.set_xlim(-max_abs * 1.3, max_abs * 1.3)

    # Anlamlılık yıldızı + n değeri
    for _, row in res.iterrows():
        offset = max_abs * 0.03 if row["rho"] >= 0 else -max_abs * 0.03
        ha = "left" if row["rho"] >= 0 else "right"
        ax.text(row["rho"] + offset, row["label"],
                f" {row['sig']} (n={row['n']})",
                va="center", ha=ha, fontsize=9)

    ax.set_xlabel(f"Spearman ρ  ({_label(index_col)} ile)")
    ax.set_ylabel("")
    ax.set_title(f"MRS Alt Boyutları ↔ {_label(index_col)}\n"
                 f"(*p<0.05, **p<0.01, ***p<0.001)", pad=12)

    plt.tight_layout()
    out = cfg.FIGURES_DIR / filename
    plt.savefig(out)
    plt.close()
    logger.info(f"🖼️  {out}")


# --------------------------------------------------------------------
# 6) MASTER PIPELINE
# --------------------------------------------------------------------
def generate_all_figures(df: pd.DataFrame, corr_results: dict):
    """Tüm görselleştirmeleri sırayla üretir."""
    logger.info("=" * 60)
    logger.info("🎨 GÖRSELLEŞTİRME BAŞLIYOR")
    logger.info("=" * 60)

    plot_correlation_heatmap(corr_results["rho"], corr_results["pval"])
    plot_significant_scatter_grid(df)
    plot_bmi_stratified_boxes(df)
    plot_index_distributions(df)
    plot_mrs_subscale_correlations(df, index_col="sii",
                                     filename="05_mrs_subscales_sii_lollipop.png")
    plot_mrs_subscale_correlations(df, index_col="nlr",
                                     filename="06_mrs_subscales_nlr_lollipop.png")

    logger.info(f"✅ Tüm grafikler: {cfg.FIGURES_DIR}")