"""
analysis.py
-----------
İstatistiksel analizler: descriptive table, korelasyon, grup karşılaştırması.
Tüm sonuçlar CSV olarak outputs/reports/'a kaydedilir.
"""
import logging
from typing import List

import numpy as np
import pandas as pd
from scipy import stats

from . import config as cfg

logger = logging.getLogger(__name__)

INFLAMMATORY_INDICES = ["nlr", "plr", "mlr", "sii", "siri"]
PRIMARY_OUTCOMES = ["mrs_total", "bdi_total"]
MRS_SUBSCALES = [
    "mrs_hot_flushes", "mrs_sleep_problems",
    "mrs_depressive_mood", "mrs_anxiety",
    "mrs_joint_muscle_discomfort",
]


# --------------------------------------------------------------------
# 1) TABLE 1: DESCRIPTIVE STATISTICS (medical paper style)
# --------------------------------------------------------------------
def descriptive_table(df: pd.DataFrame) -> pd.DataFrame:
    """Tıbbi yayın formatında 'Table 1' üretir."""
    cols = [
        "age", "bmi", "waist_cm", "hip_cm",
        "menarche_age", "menopause_age",
        "mrs_total", "bdi_total",
        "wbc", "neu", "lymp", "mono", "plt", "hgb",
        "glucose", "hba1c", "ldl", "hdl", "triglycerides",
        "tsh", "vit_d",
        "nlr", "plr", "mlr", "sii", "siri",
    ]
    cols = [c for c in cols if c in df.columns]

    rows = []
    for c in cols:
        s = df[c].dropna()
        if len(s) == 0:
            continue
        rows.append({
            "Variable": cfg.DISPLAY_LABELS.get(c, c),
            "n": len(s),
            "Mean": round(s.mean(), 2),
            "SD": round(s.std(), 2),
            "Median": round(s.median(), 2),
            "IQR": f"{round(s.quantile(0.25), 2)}–{round(s.quantile(0.75), 2)}",
            "Min": round(s.min(), 2),
            "Max": round(s.max(), 2),
            "Missing %": round((1 - len(s) / len(df)) * 100, 1),
        })

    table = pd.DataFrame(rows)
    out = cfg.REPORTS_DIR / "table1_descriptive.csv"
    table.to_csv(out, index=False, encoding="utf-8-sig")
    logger.info(f"📋 Table 1: {out}")
    return table


# --------------------------------------------------------------------
# 2) SPEARMAN KORELASYON MATRİSİ + p-DEĞERLERİ
# --------------------------------------------------------------------
def spearman_matrix(df: pd.DataFrame, x_cols: List[str], y_cols: List[str]) -> tuple:
    """X ve Y sütun grupları arasında Spearman ρ + p-değeri matrisi üretir."""
    rho_mat = pd.DataFrame(index=x_cols, columns=y_cols, dtype=float)
    pval_mat = pd.DataFrame(index=x_cols, columns=y_cols, dtype=float)
    n_mat = pd.DataFrame(index=x_cols, columns=y_cols, dtype=int)

    for x in x_cols:
        for y in y_cols:
            if x not in df.columns or y not in df.columns:
                continue
            pair = df[[x, y]].dropna()
            if len(pair) < 5:
                rho_mat.loc[x, y] = np.nan
                pval_mat.loc[x, y] = np.nan
                n_mat.loc[x, y] = len(pair)
                continue
            rho, pval = stats.spearmanr(pair[x], pair[y])
            rho_mat.loc[x, y] = round(rho, 3)
            pval_mat.loc[x, y] = round(pval, 4)
            n_mat.loc[x, y] = len(pair)

    return rho_mat, pval_mat, n_mat


def correlation_report(df: pd.DataFrame) -> dict:
    """
    İnflamatuar indeksler ile MRS/BDI ve lab değerleri arasında
    korelasyon analizi yapar.
    """
    logger.info("📈 Spearman korelasyon analizi...")

    clinical_targets = [
        "mrs_total", "bdi_total", *MRS_SUBSCALES,
        "bmi", "age", "vit_d", "hba1c", "ldl", "hdl",
        "triglycerides", "tsh", "ferritin",
    ]
    clinical_targets = [c for c in clinical_targets if c in df.columns]

    rho, pval, n = spearman_matrix(df, INFLAMMATORY_INDICES, clinical_targets)

    rho.to_csv(cfg.REPORTS_DIR / "corr_spearman_rho.csv", encoding="utf-8-sig")
    pval.to_csv(cfg.REPORTS_DIR / "corr_spearman_pval.csv", encoding="utf-8-sig")
    n.to_csv(cfg.REPORTS_DIR / "corr_spearman_n.csv", encoding="utf-8-sig")

    # Anlamlı bulgular özet tablosu
    sig_findings = []
    for x in rho.index:
        for y in rho.columns:
            r = rho.loc[x, y]
            p = pval.loc[x, y]
            if pd.notna(p) and p < 0.05:
                sig_findings.append({
                    "Index": cfg.DISPLAY_LABELS.get(x, x),
                    "Variable": cfg.DISPLAY_LABELS.get(y, y),
                    "Spearman ρ": r,
                    "p-value": p,
                    "n": int(n.loc[x, y]),
                    "Significance": "***" if p < 0.001 else "**" if p < 0.01 else "*",
                })
    sig_df = pd.DataFrame(sig_findings).sort_values("p-value") if sig_findings else pd.DataFrame()
    sig_df.to_csv(cfg.REPORTS_DIR / "significant_correlations.csv",
                  index=False, encoding="utf-8-sig")
    logger.info(f"   → {len(sig_df)} anlamlı korelasyon (p<0.05) bulundu.")

    return {"rho": rho, "pval": pval, "n": n, "significant": sig_df}


# --------------------------------------------------------------------
# 3) BMI GRUP KARŞILAŞTIRMASI (Kruskal-Wallis)
# --------------------------------------------------------------------
def compare_by_bmi(df: pd.DataFrame) -> pd.DataFrame:
    """BMI kategorileri arasında inflamatuar indeksleri karşılaştırır."""
    if "bmi_category" not in df.columns:
        logger.warning("bmi_category yok, atlanıyor.")
        return pd.DataFrame()

    rows = []
    for idx in INFLAMMATORY_INDICES:
        if idx not in df.columns:
            continue
        groups = [g[idx].dropna().values
                  for _, g in df.groupby("bmi_category", observed=True)]
        groups = [g for g in groups if len(g) >= 3]
        if len(groups) < 2:
            continue
        h_stat, p = stats.kruskal(*groups)
        rows.append({
            "Index": cfg.DISPLAY_LABELS.get(idx, idx),
            "H-statistic": round(h_stat, 3),
            "p-value": round(p, 4),
            "Significant": "Evet" if p < 0.05 else "Hayır",
        })

    out_df = pd.DataFrame(rows)
    out_df.to_csv(cfg.REPORTS_DIR / "bmi_group_comparison.csv",
                  index=False, encoding="utf-8-sig")
    logger.info(f"📊 BMI grup karşılaştırması:\n{out_df.to_string(index=False)}")
    return out_df


def run_analysis(df: pd.DataFrame) -> dict:
    logger.info("=" * 60)
    logger.info("📊 İSTATİSTİKSEL ANALİZ BAŞLIYOR")
    logger.info("=" * 60)

    return {
        "table1": descriptive_table(df),
        "correlation": correlation_report(df),
        "bmi_comparison": compare_by_bmi(df),
        "sensitivity": sensitivity_analysis(df),   # ← YENİ
    }




def sensitivity_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Robust sensitivity analysis: aykırı değerleri winsorize edip
    korelasyonların stabilitesini kontrol eder.

    Her inflamatuar indeks için %5-%95 winsorization (alt/üst %5'i baskıla).
    Sonuçlar orijinal Spearman ρ ile yan yana raporlanır.
    """
    from scipy.stats import spearmanr
    from scipy.stats.mstats import winsorize

    logger.info("🔬 Sensitivity analizi (winsorized correlations)...")

    indices = ["nlr", "plr", "mlr", "sii", "siri"]
    targets = ["mrs_total", "bdi_total", "bmi", "vit_d", "hdl", "ldl", "hba1c", "age"]
    indices = [c for c in indices if c in df.columns]
    targets = [c for c in targets if c in df.columns]

    rows = []
    for idx in indices:
        for tgt in targets:
            pair = df[[idx, tgt]].dropna()
            if len(pair) < 10:
                continue
            # Original
            rho_orig, p_orig = spearmanr(pair[idx], pair[tgt])
            # Winsorized
            x_w = winsorize(pair[idx].values, limits=[0.05, 0.05])
            y_w = winsorize(pair[tgt].values, limits=[0.05, 0.05])
            rho_w, p_w = spearmanr(x_w, y_w)

            rows.append({
                "Index": cfg.DISPLAY_LABELS.get(idx, idx),
                "Target": cfg.DISPLAY_LABELS.get(tgt, tgt),
                "n": len(pair),
                "ρ_original": round(rho_orig, 3),
                "p_original": round(p_orig, 4),
                "ρ_winsorized": round(rho_w, 3),
                "p_winsorized": round(p_w, 4),
                "Stable": "✓" if (
                    (p_orig < 0.05) == (p_w < 0.05)
                    and np.sign(rho_orig) == np.sign(rho_w)
                ) else "✗",
            })

    out_df = pd.DataFrame(rows)
    out_df.to_csv(cfg.REPORTS_DIR / "sensitivity_analysis.csv",
                   index=False, encoding="utf-8-sig")
    logger.info(f"📋 Sensitivity raporu: outputs/reports/sensitivity_analysis.csv")
    return out_df