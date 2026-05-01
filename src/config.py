"""
config.py
---------
Tüm sütun isimleri, sabitler ve referans aralıklar tek bir yerde.
Sütun ismi değişirse SADECE buradan güncellenir.
"""
from pathlib import Path

# --------- PATHS ---------
ROOT = Path(__file__).resolve().parent.parent
RAW_DATA = ROOT / "data" / "raw" / "veri.xlsx"
PROCESSED_DIR = ROOT / "data" / "processed"
OUTPUT_DIR = ROOT / "outputs"
FIGURES_DIR = OUTPUT_DIR / "figures"
REPORTS_DIR = OUTPUT_DIR / "reports"

for d in [PROCESSED_DIR, FIGURES_DIR, REPORTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# --------- KVKK: SİLİNECEK SÜTUNLAR ---------
PII_COLUMNS = [
    "hasta adı soyadı",
    "tc kimlik no",
]

# --------- SÜTUN GRUPLARI (Excel'deki birebir isimler) ---------
DEMOGRAPHIC_COLS = [
    "yaş", "boy (cm)", "kilo (kg)", "VKİ",
    "Bel çevresi", "Kalça çevresi",
]

CATEGORICAL_COLS = [
    "Eğitim Durumu", "Medeni Hali", "Yaşanılan yer",
    "Çalışma durumu", "Eşinin Eğitim Durumu", "Eşinizin mesleği",
    "Aile Tipi", "Ailenizin Gelir seviyesi",
    "Sigara", "Alkol", " Fiizksel Egzersiz",  # not: başında boşluk var, dikkat
    "Kronik hastalık Öyküsü", "Düzenli İlaç Kullanımı",
    "Menapoza yönelik  bilgi aldımı",  # iki boşluk
    "Menapoz Süresi", "Hangi yolla menapoza girdiniz",
    "HRT alıyor mu", "Osteoporoz  açısından değerlendirildi mi",
    "Ruh sağlığı  etikilendi mi",
]

COMORBIDITY_COLS = [
    "DM", "HT", "HL", "KOAH", "Tiroid", "KBH",
    "kanser", "kronik karaciğer hastalığı",
    "psikiyatrik", "Koroner Arter hastalığı",
]

OBSTETRIC_COLS = [
    "Gebelik sayısı", "Yaşayan çocuk sayısı",
    "Birlikte yaşadığı çocuk sayısı",
    "İlk menarş yaşı", "Menapoz Yaşı",
]

MENOPAUSE_SYMPTOM_ITEMS = [
    "sıcak basması,terlemeler", "kalp rahatsızlıkları",
    "uyku sorunları", "keyifsizlik hali", "sinirlilik",
    "endişe/kaygı", "Fiziksel ve zihinsel yorgunluk",
    "Cinsel sorunlar", "İdrar sorunları",
    "Haznede ( vajinada) kuruluk",
    "Eklem ve kas rahatsızlıkları",
]

SCORE_COLS = [
    "menapoz semptom toplam puan",
    "BECK DEPRESYON ÖLÇEĞİ TOPLAM PUAN",
]

# Hemogram (CBC)
HEMOGRAM_COLS = [
    "hgb", "plt", "wbc", "neu", "lymp",
    "mono", "eos", "baso",
]

# Biyokimya
BIOCHEM_COLS = [
    "Glu", "hba1c", "üre", "kre", "Na", "K", "eGFR",
    "Ürik asit", "ferritin", "b12", "folat", "d vit",
    "magnezyum", "kalsiyum", "albumin",
    "total kolesterol", "ldl", "hdl", "trigliserit",
    "tsh", "FT4",
]

# Tüm sayısal sütunlar (cleaning sırasında numeric'e zorlanacak)
ALL_NUMERIC_COLS = (
    DEMOGRAPHIC_COLS + COMORBIDITY_COLS + OBSTETRIC_COLS
    + MENOPAUSE_SYMPTOM_ITEMS + SCORE_COLS
    + HEMOGRAM_COLS + BIOCHEM_COLS
)

# --------- MISSING VALUE TOKENS ---------
# Tıp öğrencilerinin "boş" yerine yazdığı her şey
MISSING_TOKENS = {
    "?", "-", "--", "—", "bilinmiyor", "bilinmiyo", "bilmiyorum",
    "yok bilgi", "n/a", "na", "null", "none", ".", "",
    "boş", "bos", "x",
}

# --------- LAB REFERENCE RANGES (sanity check için) ---------
# Bu aralıkların DIŞINDAKİ değerler "şüpheli" olarak işaretlenir
# (silinmez, sadece raporda gösterilir; klinisyen karar versin)
LAB_PLAUSIBLE_RANGES = {
    # (min, max) - fizyolojik olarak mümkün uç sınırlar
    "wbc":   (1.0, 50.0),       # 10^3/uL
    "neu":   (0.1, 40.0),
    "lymp":  (0.1, 20.0),
    "mono":  (0.0, 5.0),
    "eos":   (0.0, 5.0),
    "baso":  (0.0, 2.0),
    "hgb":   (5.0, 20.0),       # g/dL
    "plt":   (20.0, 1000.0),    # 10^3/uL
    "Glu":   (40.0, 600.0),     # mg/dL
    "hba1c": (3.0, 20.0),       # %
    "kre":   (0.2, 15.0),       # mg/dL
    "eGFR":  (5.0, 200.0),
    "tsh":   (0.001, 100.0),    # mIU/L
    "FT4":   (0.1, 10.0),
    "ldl":   (20.0, 400.0),
    "hdl":   (10.0, 150.0),
    "trigliserit": (20.0, 2000.0),
    "d vit": (1.0, 200.0),      # ng/mL
    "ferritin": (1.0, 2000.0),
    "b12":   (50.0, 5000.0),
    "VKİ":   (12.0, 70.0),
    "İlk menarş yaşı": (8, 18),    # Türk popülasyonunda menarş 8-18 yaş
    "Menapoz Yaşı": (30, 65),      # Erken menopoz min 30, geç max 65
}

# --------- ANALİZ SABİTLERİ ---------
RANDOM_SEED = 42


# ============================================================
# COLUMN RENAME MAP — Excel sütunları → Pythonic snake_case
# ============================================================
# Analiz/kod içinde sağdaki isimler kullanılır.
# Görselleştirmede DISPLAY_LABELS ile orijinal Türkçe isimler gösterilir.
COLUMN_RENAME_MAP = {
    # Demografik
    "yaş": "age",
    "boy (cm)": "height_cm",
    "kilo (kg)": "weight_kg",
    "VKİ": "bmi",
    "Bel çevresi": "waist_cm",
    "Kalça çevresi": "hip_cm",
    "Eğitim Durumu": "education",
    "Medeni Hali": "marital_status",
    "Yaşanılan yer": "residence",
    "Çalışma durumu": "employment",
    "Eşinin Eğitim Durumu": "spouse_education",
    "Eşinizin mesleği": "spouse_occupation",
    "Aile Tipi": "family_type",
    "Ailenizin Gelir seviyesi": "income_level",
    "Sigara": "smoking",
    "Alkol": "alcohol",
    " Fiizksel Egzersiz": "physical_exercise",
    "Kronik hastalık Öyküsü": "chronic_disease_history",
    # Komorbidite
    "DM": "dm", "HT": "ht", "HL": "hl", "KOAH": "copd",
    "Tiroid": "thyroid", "KBH": "ckd", "kanser": "cancer",
    "kronik karaciğer hastalığı": "chronic_liver_disease",
    "psikiyatrik": "psychiatric",
    "Koroner Arter hastalığı": "cad",
    "Düzenli İlaç Kullanımı": "regular_medication",
    # Obstetrik / Menopoz
    "Gebelik sayısı": "pregnancy_count",
    "Yaşayan çocuk sayısı": "living_children",
    "Birlikte yaşadığı çocuk sayısı": "cohabiting_children",
    "İlk menarş yaşı": "menarche_age",
    "Menapoza yönelik  bilgi aldımı": "received_menopause_info",
    "Menapoz Yaşı": "menopause_age",
    "Menapoz Süresi": "menopause_duration",
    "Hangi yolla menapoza girdiniz": "menopause_type",
    "HRT alıyor mu": "hrt_use",
    "Osteoporoz  açısından değerlendirildi mi": "osteoporosis_evaluated",
    "Ruh sağlığı  etikilendi mi": "mental_health_affected",
    # MRS (Menopause Rating Scale)
    "menapoz semptom toplam puan": "mrs_total",
    "sıcak basması,terlemeler": "mrs_hot_flushes",
    "kalp rahatsızlıkları": "mrs_heart_complaints",
    "uyku sorunları": "mrs_sleep_problems",
    "keyifsizlik hali": "mrs_depressive_mood",
    "sinirlilik": "mrs_irritability",
    "endişe/kaygı": "mrs_anxiety",
    "Fiziksel ve zihinsel yorgunluk": "mrs_physical_mental_exhaustion",
    "Cinsel sorunlar": "mrs_sexual_problems",
    "İdrar sorunları": "mrs_urinary_problems",
    "Haznede ( vajinada) kuruluk": "mrs_vaginal_dryness",
    "Eklem ve kas rahatsızlıkları": "mrs_joint_muscle_discomfort",
    # Beck
    "BECK DEPRESYON ÖLÇEĞİ TOPLAM PUAN": "bdi_total",
    # Biyokimya
    "Glu": "glucose", "hba1c": "hba1c", "üre": "urea",
    "kre": "creatinine", "Na": "na", "K": "k", "eGFR": "egfr",
    "Ürik asit": "uric_acid", "ferritin": "ferritin",
    "b12": "b12", "folat": "folate", "d vit": "vit_d",
    "magnezyum": "magnesium", "kalsiyum": "calcium",
    "albumin": "albumin",
    "total kolesterol": "total_cholesterol",
    "ldl": "ldl", "hdl": "hdl", "trigliserit": "triglycerides",
    "tsh": "tsh", "FT4": "ft4",
    # Hemogram
    "hgb": "hgb", "plt": "plt", "wbc": "wbc",
    "neu": "neu", "lymp": "lymp", "mono": "mono",
    "eos": "eos", "baso": "baso",
}

# Görselleştirmede kullanılacak okunabilir Türkçe etiketler
DISPLAY_LABELS = {
    "menarche_age": "İlk Menarş Yaşı",
    "menopause_age": "Menopoz Yaşı",

    "mrs_sexual_problems": "Cinsel Sorunlar",
    "mrs_heart_complaints": "Kalp Şikayetleri",
    "mrs_irritability": "Sinirlilik",
    "mrs_physical_mental_exhaustion": "Fiziksel/Zihinsel Yorgunluk",
    "mrs_urinary_problems": "İdrar Sorunları",
    "mrs_vaginal_dryness": "Vajinal Kuruluk",

    # Trigliserit Türkçe
    "triglycerides": "Trigliserit",
    "age": "Yaş", "bmi": "VKİ (kg/m²)",
    "waist_cm": "Bel Çevresi (cm)", "hip_cm": "Kalça Çevresi (cm)",
    "menopause_age": "Menopoz Yaşı",
    "mrs_total": "Menopoz Semptom Puanı (MRS)",
    "bdi_total": "Beck Depresyon Puanı (BDI)",
    "mrs_hot_flushes": "Sıcak Basması",
    "mrs_sleep_problems": "Uyku Sorunları",
    "mrs_depressive_mood": "Keyifsizlik",
    "mrs_anxiety": "Anksiyete",
    "mrs_joint_muscle_discomfort": "Eklem/Kas Şikayeti",
    # İnflamatuar indeksler (Step 3'te oluşacak)
    "nlr": "NLR (Nötrofil/Lenfosit)",
    "plr": "PLR (Trombosit/Lenfosit)",
    "mlr": "MLR (Monosit/Lenfosit)",
    "sii": "SII (Sistemik İmmün-İnflamasyon İndeksi)",
    "siri": "SIRI (Sistemik İnflamasyon Yanıt İndeksi)",
    # Lab
    "wbc": "WBC", "neu": "Nötrofil", "lymp": "Lenfosit",
    "mono": "Monosit", "plt": "Trombosit",
    "hgb": "Hemoglobin", "vit_d": "Vitamin D",
    "ldl": "LDL", "hdl": "HDL", "hba1c": "HbA1c",
    "tsh": "TSH", "glucose": "Glukoz",
}

# CBC birim tespiti için eşik
CBC_PERCENT_SUM_RANGE = (85, 115)  # neu+lymp+mono+eos+baso bu aralıktaysa %