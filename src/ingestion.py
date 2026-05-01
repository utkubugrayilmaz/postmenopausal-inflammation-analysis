"""
ingestion.py
------------
Excel'den okur, KVKK uyumlu şekilde anonimleştirir, ham snapshot kaydeder.
"""
import hashlib
import logging
from pathlib import Path
from typing import Tuple

import pandas as pd

from . import config as cfg

logger = logging.getLogger(__name__)


def _generate_anon_id(tc: str, salt: str = "menopause_study_2026") -> str:
    """
    TC kimlik numarasından geri döndürülemez anonim ID üretir.
    SHA-256 + salt → ilk 10 karakter.
    Aynı hasta tekrar gelirse aynı ID'yi alır (longitudinal eşleşme için).
    """
    if pd.isna(tc) or str(tc).strip() == "":
        # TC yoksa rastgele ama deterministik bir şey üret
        return "UNK_" + hashlib.sha256(str(tc).encode()).hexdigest()[:6]
    digest = hashlib.sha256(f"{salt}_{str(tc).strip()}".encode()).hexdigest()
    return f"P_{digest[:10].upper()}"



def anonymize(df: pd.DataFrame) -> pd.DataFrame:
    """
    KVKK: PII sütunlarını siler, hash tabanlı anonim hasta ID'si ekler.
    """
    df = df.copy()

    # Anon ID üret (TC varsa hash'le, yoksa sıralı UNK)
    if "tc kimlik no" in df.columns:
        df["patient_id"] = df["tc kimlik no"].apply(_generate_anon_id)
    else:
        df["patient_id"] = [f"P_{i:04d}" for i in range(len(df))]

    # PII sil
    dropped = [c for c in cfg.PII_COLUMNS if c in df.columns]
    df = df.drop(columns=dropped)
    logger.info(f"🔒 KVKK: {len(dropped)} PII sütunu silindi → {dropped}")

    # patient_id'yi başa al
    cols = ["patient_id"] + [c for c in df.columns if c != "patient_id"]
    df = df[cols]

    return df



def load_raw(path: Path = None) -> pd.DataFrame:
    """Ham Excel'i okur. Hiçbir tip dönüşümü yapmaz — her şey string."""
    path = Path(path) if path else cfg.RAW_DATA

    if not path.exists():
        raise FileNotFoundError(
            f"\n❌ Veri dosyası bulunamadı: {path}\n\n"
            f"Çözüm seçenekleri:\n"
            f"  1) Excel dosyasını şuraya koy: {cfg.RAW_DATA}\n"
            f"  2) Komut satırından yol ver:\n"
            f"     python main.py --data \"C:\\path\\to\\veri.xlsx\"\n"
            f"  3) Çevre değişkeni kullan:\n"
            f"     $env:RAW_DATA_PATH = \"C:\\path\\to\\veri.xlsx\"; python main.py\n"
        )

    logger.info(f"📂 Veri okunuyor: {path}")
    df = pd.read_excel(
        path,
        dtype=str,
        engine="openpyxl",
        keep_default_na=False,
    )

    df.columns = [c.rstrip() if c != c.strip() and c.startswith(" ") else c
                  for c in df.columns]

    logger.info(f"   → {len(df)} satır, {len(df.columns)} sütun yüklendi.")
    return df


def ingest(path: Path = None) -> pd.DataFrame:
    """Pipeline: yükle → anonimleştir → snapshot kaydet."""
    df = load_raw(path)
    df = anonymize(df)

    snapshot = cfg.PROCESSED_DIR / "01_anonymized_raw.parquet"
    df.to_parquet(snapshot, index=False)
    logger.info(f"💾 Anonim ham snapshot: {snapshot}")

    return df
