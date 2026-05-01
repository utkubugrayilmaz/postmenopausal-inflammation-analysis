"""
features.py
-----------
Feature engineering: CBC birim tespiti + lab outlier maskeleme +
türetilmiş inflamatuar indeksler.

Hesaplanan İndeksler:
    NLR  = Neutrophil / Lymphocyte
    PLR  = Platelet / Lymphocyte
    MLR  = Monocyte / Lymphocyte
    SII  = Platelet × Neutrophil / Lymphocyte
    SIRI = Neutrophil × Monocyte / Lymphocyte
"""
import logging

import numpy as np
import pandas as pd

from . import config as cfg

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------
# 1) CBC BİRİM TESPİTİ & DÖNÜŞÜMÜ (geliştirilmiş)
# --------------------------------------------------------------------
def detect_and_normalize_cbc_units(df: pd.DataFrame) -> pd.DataFrame:
    """
    CBC değerlerinin (neu, lymp, mono, eos, baso) ABSOLUTE COUNT veya
    PERCENTAGE olarak girilip girilmediğini satır-bazlı tespit eder.

    İki katmanlı heuristik:
        Primary:   sum(diff) ≈ 100 (±15)             → percentage
        Secondary: HERHANGİ bir değer fizyolojik
                   absolute üst sınırı aşıyorsa      → percentage
    """
    df = df.copy()
    cbc_diff = ["neu", "lymp", "mono", "eos", "baso"]

    if not all(c in df.columns for c in cbc_diff + ["wbc"]):
        logger.warning("⚠️  CBC sütunları eksik, birim normalizasyonu atlanıyor.")
        return df

    cbc_sum = df[cbc_diff].sum(axis=1, skipna=False)
    lo, hi = cfg.CBC_PERCENT_SUM_RANGE

    # Primary heuristic
    is_percent_primary = cbc_sum.between(lo, hi)

    # Secondary heuristic: her bir değerin fizyolojik üst sınırı
    # (absolute count olarak imkansız → demek ki yüzde)
    is_percent_secondary = (
        (df["neu"] > 20)
        | (df["lymp"] > 15)
        | (df["mono"] > 4)
        | (df["eos"] > 3)
        | (df["baso"] > 2)
    )

    is_percent = is_percent_primary | is_percent_secondary

    n_pct = is_percent.sum()
    n_abs = (~is_percent & cbc_sum.notna()).sum()
    n_unk = cbc_sum.isna().sum()
    logger.info(
        f"🔬 CBC birim tespiti: {n_abs} absolute, {n_pct} percentage, "
        f"{n_unk} belirsiz "
        f"(primary={is_percent_primary.sum()}, secondary={is_percent_secondary.sum()})"
    )

    # Audit trail için orijinal değerleri sakla, sonra dönüştür
    for col in cbc_diff:
        df[f"{col}_original"] = df[col]
        mask = is_percent & df[col].notna() & df["wbc"].notna()
        df.loc[mask, col] = df.loc[mask, "wbc"] * df.loc[mask, col] / 100.0

    df["cbc_unit_was_percent"] = is_percent

    # Dönüşüm sonrası kontrol
    for col in cbc_diff:
        ref_max = {"neu": 15, "lymp": 10, "mono": 3, "eos": 2, "baso": 1}[col]
        n_still_high = (df[col] > ref_max).sum()
        if n_still_high > 0:
            outliers = df.loc[df[col] > ref_max, col].round(2).tolist()
            logger.warning(
                f"   ⚠️  [{col}] dönüşüm sonrası hâlâ {n_still_high} değer > {ref_max}: "
                f"{outliers}"
            )

    return df


# --------------------------------------------------------------------
# 2) IMPLAUSIBLE LAB MASKELEME (yeni)
# --------------------------------------------------------------------
def mask_implausible_lab_values(df: pd.DataFrame) -> pd.DataFrame:
    """
    Fizyolojik olarak imkansız değerleri NaN'a çevirir.
    Bu, türetilmiş indekslerin (NLR/SII/PLR) bozulmaması için şart.

    Klinik gerekçeler:
      - PLT < 20: spontan kanama riski; ayakta gezen hastada görülmez → giriş hatası
      - PLT > 1000: trombositoz krizi; nadir, kontrolsüz hastalarda bile çok nadir
      - B12 < 50 pg/mL: nadiren görülür; çoğunlukla ondalık kayması
      - WBC < 1: agranülositoz; hastane yatışı gerektirir
      - HGB < 5 / > 20: aşırı uçlar
    """
    df = df.copy()

    rules = {
        "plt": (20, 1000),
        "b12": (50, 5000),
        "wbc": (1.0, 50.0),
        "hgb": (5.0, 20.0),
        "neu": (0.1, 30.0),
        "lymp": (0.1, 15.0),
        "mono": (0.0, 4.0),
        "menarche_age": (8, 18),  # ← YENİ: 2013 gibi hatalı girişler
        "menopause_age": (30, 65),  # ← YENİ
    }

    masked_report = []
    for col, (lo, hi) in rules.items():
        if col not in df.columns:
            continue
        mask = df[col].notna() & ((df[col] < lo) | (df[col] > hi))
        n = mask.sum()
        if n > 0:
            bad_vals = df.loc[mask, col].round(3).tolist()
            logger.warning(
                f"🩺 [{col}] {n} değer maskelendi (range [{lo},{hi}]): {bad_vals}"
            )
            masked_report.append({
                "column": col, "range": f"[{lo}, {hi}]",
                "n_masked": n, "values": str(bad_vals),
            })
            df.loc[mask, col] = np.nan

    if masked_report:
        rep_df = pd.DataFrame(masked_report)
        rep_df.to_csv(cfg.REPORTS_DIR / "masked_lab_values.csv",
                       index=False, encoding="utf-8-sig")
        logger.info(f"📋 Maskeleme raporu: outputs/reports/masked_lab_values.csv")

    return df


# --------------------------------------------------------------------
# 3) İNFLAMATUAR İNDEKSLER
# --------------------------------------------------------------------
def _safe_divide(num: pd.Series, den: pd.Series, min_den: float = 1e-6) -> pd.Series:
    """Sıfıra bölmeye karşı güvenli bölme."""
    den_safe = den.where(den > min_den, np.nan)
    return num / den_safe


def compute_inflammatory_indices(df: pd.DataFrame) -> pd.DataFrame:
    """Türetilmiş inflamatuar indeksleri hesaplar."""
    df = df.copy()
    required = ["neu", "lymp", "mono", "plt"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise KeyError(f"İndeks hesabı için eksik sütun(lar): {missing}")

    df["nlr"] = _safe_divide(df["neu"], df["lymp"])
    df["plr"] = _safe_divide(df["plt"], df["lymp"])
    df["mlr"] = _safe_divide(df["mono"], df["lymp"])
    df["sii"] = _safe_divide(df["plt"] * df["neu"], df["lymp"])
    df["siri"] = _safe_divide(df["neu"] * df["mono"], df["lymp"])

    for c in ["nlr", "plr", "mlr", "sii", "siri"]:
        df[c] = df[c].round(3)

    summary = df[["nlr", "plr", "mlr", "sii", "siri"]].describe().round(2)
    logger.info(f"📊 İnflamatuar indeks özeti:\n{summary.T.to_string()}")

    return df


# --------------------------------------------------------------------
# 4) DERIVED CATEGORICAL FEATURES
# --------------------------------------------------------------------
def add_clinical_categories(df: pd.DataFrame) -> pd.DataFrame:
    """BMI ve yaş kategorileri."""
    df = df.copy()

    if "bmi" in df.columns:
        df["bmi_category"] = pd.cut(
            df["bmi"],
            bins=[0, 18.5, 25, 30, 100],
            labels=["Zayıf", "Normal", "Fazla Kilolu", "Obez"],
            right=False,
        )

    if "age" in df.columns:
        df["age_group"] = pd.cut(
            df["age"],
            bins=[0, 55, 65, 200],
            labels=["≤55", "56-65", ">65"],
            right=True,
        )

    return df


# --------------------------------------------------------------------
# 5) PIPELINE ENTRY
# --------------------------------------------------------------------
def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Step 3 ana pipeline:
      1. CBC birim tespiti & dönüşümü (% → absolute)
      2. Implausible lab değerlerini maskele
      3. İnflamatuar indeksleri hesapla
      4. Klinik kategoriler ekle
    """
    logger.info("=" * 60)
    logger.info("🧪 FEATURE ENGINEERING BAŞLIYOR")
    logger.info("=" * 60)

    df = detect_and_normalize_cbc_units(df)
    df = mask_implausible_lab_values(df)
    df = compute_inflammatory_indices(df)
    df = add_clinical_categories(df)

    out = cfg.PROCESSED_DIR / "03_features.parquet"
    df.to_parquet(out, index=False)
    logger.info(f"💾 Feature snapshot: {out}")

    return df