"""
cleaning.py
-----------
Tıbbi veri için sağlam (defensive) temizleme katmanı.
Hiçbir değer sessizce silinmez — her dönüşüm loglanır.
"""
import logging
import re
from typing import Optional

import numpy as np
import pandas as pd

from . import config as cfg

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------
# 1) Atomik temizleyici: tek bir hücreyi sayıya çevirir
# --------------------------------------------------------------------
_NUMERIC_PATTERN = re.compile(r"[-+]?\d*[.,]?\d+(?:[eE][-+]?\d+)?")


def clean_numeric_cell(value, col_name: str = "") -> Optional[float]:
    """
    Tek bir hücreyi güvenli şekilde float'a çevirir.

    LOD/2 yöntemi (left-censored data, biyoistatistik standardı):
      - '<7'    → 3.5    (limit altı, LOD/2)
      - '<0.5'  → 0.25
      - '>1500' → 1500   (right-censored için limitin kendisi)
      - '>250'  → 250
    """
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return np.nan

    s = str(value).strip().lower()
    if s in cfg.MISSING_TOKENS:
        return np.nan

    # --- Censored value detection ---
    is_left_censored = s.startswith("<") or s.endswith("<")
    is_right_censored = s.startswith(">") or s.endswith(">")

    s_clean = (s.replace("<", "").replace(">", "")
               .replace("≤", "").replace("≥", ""))

    if s_clean.count(".") > 1:
        logger.warning(
            f"⚠️  [{col_name}] Şüpheli değer (çoklu nokta): '{value}' → NaN"
        )
        return np.nan

    s_clean = s_clean.replace(",", ".")
    match = _NUMERIC_PATTERN.search(s_clean)
    if not match:
        logger.warning(f"⚠️  [{col_name}] Parse edilemedi: '{value}' → NaN")
        return np.nan

    try:
        result = float(match.group())
    except ValueError:
        logger.warning(f"⚠️  [{col_name}] Float'a çevrilemedi: '{value}' → NaN")
        return np.nan

    # --- LOD/2 uygulaması ---
    if is_left_censored:
        original = result
        result = result / 2.0
        logger.info(f"   ⓘ [{col_name}] LOD/2 uygulandı: '<{original}' → {result}")
    elif is_right_censored:
        logger.info(f"   ⓘ [{col_name}] Right-censored: '>{result}' → {result} (limit)")

    return result


# --------------------------------------------------------------------
# 2) Kategorik temizleyici
# --------------------------------------------------------------------
def clean_categorical_cell(value) -> Optional[str]:
    """Kategorik değeri normalize eder: küçük harf, trim, missing token kontrolü."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return np.nan
    s = str(value).strip().lower()
    if s in cfg.MISSING_TOKENS:
        return np.nan
    return s


# --------------------------------------------------------------------
# 3) Sütun-bazlı uygulayıcı
# --------------------------------------------------------------------
def coerce_numeric_columns(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Verilen sütunları numeric'e zorlar; dönüşüm istatistiği loglar."""
    df = df.copy()
    report = []

    for col in cols:
        if col not in df.columns:
            logger.warning(f"⚠️  Sütun bulunamadı, atlanıyor: '{col}'")
            continue

        before_nan = df[col].isna().sum() + (df[col].astype(str).str.strip() == "").sum()
        df[col] = df[col].apply(lambda x: clean_numeric_cell(x, col))
        after_nan = df[col].isna().sum()
        new_nans = after_nan - before_nan

        report.append({
            "column": col,
            "missing_before": before_nan,
            "missing_after": after_nan,
            "newly_invalid": max(0, new_nans),
            "valid_count": df[col].notna().sum(),
        })

    rep_df = pd.DataFrame(report)
    logger.info(f"🧹 Numeric coercion özeti:\n{rep_df.to_string(index=False)}")
    return df


def coerce_categorical_columns(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Kategorik sütunları normalize eder."""
    df = df.copy()
    for col in cols:
        if col in df.columns:
            df[col] = df[col].apply(clean_categorical_cell)
    return df


# --------------------------------------------------------------------
# 4) Range validation (sanity check)
# --------------------------------------------------------------------
def flag_implausible_values(df: pd.DataFrame) -> pd.DataFrame:
    """
    Lab değerleri için fizyolojik aralık kontrolü yapar.
    Aralık dışı değerleri SİLMEZ; bunun yerine `_flag` sütunu ekler ve raporlar.
    """
    df = df.copy()
    flagged_report = []

    for col, (lo, hi) in cfg.LAB_PLAUSIBLE_RANGES.items():
        if col not in df.columns:
            continue
        mask_oob = df[col].notna() & ((df[col] < lo) | (df[col] > hi))
        n_oob = mask_oob.sum()
        if n_oob > 0:
            flag_col = f"{col}_implausible"
            df[flag_col] = mask_oob
            outlier_vals = df.loc[mask_oob, col].tolist()
            flagged_report.append({
                "column": col,
                "range": f"[{lo}, {hi}]",
                "n_flagged": n_oob,
                "values": outlier_vals,
            })
            logger.warning(
                f"🚩 [{col}] {n_oob} değer fizyolojik aralık dışında "
                f"({lo}–{hi}): {outlier_vals}"
            )

    if flagged_report:
        rep_df = pd.DataFrame(flagged_report)
        rep_df.to_csv(cfg.REPORTS_DIR / "implausible_values.csv", index=False)
        logger.info(f"📋 Şüpheli değerler raporu: outputs/reports/implausible_values.csv")

    return df


# --------------------------------------------------------------------
# 5) Ana temizleme pipeline
# --------------------------------------------------------------------
def standardize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """
    Türkçe/boşluklu/typolu sütun isimlerini snake_case'e çevirir.
    config.COLUMN_RENAME_MAP'te tanımlı olmayan sütunları
    olduğu gibi bırakır ama uyarı verir.
    """
    df = df.copy()
    rename_dict = {}
    unmapped = []

    for col in df.columns:
        if col in cfg.COLUMN_RENAME_MAP:
            rename_dict[col] = cfg.COLUMN_RENAME_MAP[col]
        elif col == "patient_id" or col.endswith("_implausible"):
            pass  # zaten standart
        else:
            unmapped.append(col)

    if unmapped:
        logger.warning(f"⚠️  Rename map'te olmayan sütunlar: {unmapped}")

    df = df.rename(columns=rename_dict)
    logger.info(f"🏷️  {len(rename_dict)} sütun snake_case'e çevrildi.")
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """
    Tüm temizleme adımlarını sırayla uygular:
      1. Numeric coercion (LOD/2 dahil)
      2. Categorical normalization
      3. Range validation (flag, silme)
      4. Column rename (snake_case)
    """
    logger.info("=" * 60)
    logger.info("🧼 VERİ TEMİZLEME BAŞLIYOR")
    logger.info("=" * 60)

    df = coerce_numeric_columns(df, cfg.ALL_NUMERIC_COLS)
    df = coerce_categorical_columns(df, cfg.CATEGORICAL_COLS)
    df = flag_implausible_values(df)
    df = standardize_column_names(df)  # ← YENİ ADIM

    out = cfg.PROCESSED_DIR / "02_cleaned.parquet"
    df.to_parquet(out, index=False)
    logger.info(f"💾 Temiz snapshot: {out}")

    missing_pct = (df.isna().sum() / len(df) * 100).round(1)
    missing_report = missing_pct[missing_pct > 0].sort_values(ascending=False)
    missing_report.to_csv(cfg.REPORTS_DIR / "missing_data_pct.csv", header=["pct_missing"])
    logger.info(f"📋 Eksik veri raporu: outputs/reports/missing_data_pct.csv")

    return df
