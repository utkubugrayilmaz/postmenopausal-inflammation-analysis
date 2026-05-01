# """
# main.py
# -------
# Pipeline orkestratörü. 4 adımı sırayla çalıştırır.
# """
# import argparse
# import logging
# import sys
# from pathlib import Path
#
# from src import ingestion, cleaning, features, analysis, visualization
#
#
# def setup_logging():
#     Path("outputs/reports").mkdir(parents=True, exist_ok=True)
#     logging.basicConfig(
#         level=logging.INFO,
#         format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
#         handlers=[
#             logging.StreamHandler(sys.stdout),
#             logging.FileHandler("outputs/reports/pipeline.log",
#                                 mode="w", encoding="utf-8"),
#         ],
#     )
#
#
# def parse_args():
#     p = argparse.ArgumentParser(
#         description="Postmenopozal İnflamasyon Analizi Pipeline"
#     )
#     p.add_argument("--data", type=Path, default=None,
#                    help="Excel veri dosyası yolu (varsayılan: data/raw/veri.xlsx)")
#     return p.parse_args()
#
#
# def main():
#     args = parse_args()
#     setup_logging()
#     log = logging.getLogger("main")
#
#     log.info("🚀 Pipeline başlıyor")
#
#     # STEP 1
#     df = ingestion.ingest(path=args.data)
#     log.info(f"Step 1 ✅  shape={df.shape}")
#
#     # STEP 2
#     df = cleaning.clean(df)
#     log.info(f"Step 2 ✅  shape={df.shape}")
#
#     # STEP 3
#     df = features.build_features(df)
#     log.info(f"Step 3 ✅  shape={df.shape}")
#
#     # STEP 4 — Statistics
#     results = analysis.run_analysis(df)
#     log.info(f"Step 4a ✅  Tablo 1, korelasyon, BMI grup karşılaştırması üretildi")
#
#     # STEP 4 — Visualization
#     visualization.generate_all_figures(df, results["correlation"])
#     log.info(f"Step 4b ✅  Tüm grafikler outputs/figures/'a kaydedildi")
#
#     log.info("🎉 Pipeline tamamlandı")
#
#
# if __name__ == "__main__":
#     main()


"""
main.py
-------
Pipeline orkestratörü. 5 adımı sırayla çalıştırır.
"""
import argparse
import logging
import sys
from pathlib import Path

from src import ingestion, cleaning, features, analysis, visualization, report


def setup_logging():
    Path("outputs/reports").mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("outputs/reports/pipeline.log",
                                mode="w", encoding="utf-8"),
        ],
    )


def parse_args():
    p = argparse.ArgumentParser(
        description="Postmenopozal İnflamasyon Analizi Pipeline"
    )
    p.add_argument("--data", type=Path, default=None,
                   help="Excel veri dosyası yolu")
    p.add_argument("--no-pdf", action="store_true",
                   help="PDF rapor üretimini atla")
    return p.parse_args()


def main():
    args = parse_args()
    setup_logging()
    log = logging.getLogger("main")

    log.info("🚀 Pipeline başlıyor")

    # STEP 1
    df = ingestion.ingest(path=args.data)
    log.info(f"Step 1 ✅  shape={df.shape}")

    # STEP 2
    df = cleaning.clean(df)
    log.info(f"Step 2 ✅  shape={df.shape}")

    # STEP 3
    df = features.build_features(df)
    log.info(f"Step 3 ✅  shape={df.shape}")

    # STEP 4
    results = analysis.run_analysis(df)
    log.info(f"Step 4a ✅")

    visualization.generate_all_figures(df, results["correlation"])
    log.info(f"Step 4b ✅")

    # STEP 5: PDF Report
    if not args.no_pdf:
        try:
            pdf_path = report.build_pdf_report(df)
            log.info(f"Step 5 ✅  PDF: {pdf_path.name}")
        except Exception as e:
            log.error(f"PDF üretiminde hata: {e}", exc_info=True)
            log.warning("Pipeline diğer çıktılar başarılı, sadece PDF atlandı.")

    log.info("🎉 Pipeline tamamlandı")


if __name__ == "__main__":
    main()