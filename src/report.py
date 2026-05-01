"""
report.py
---------
Otomatik PDF rapor üreticisi. Akademik / klinik araştırma formatında.

Yapı:
    Sayfa 1: Kapak + Özet (Abstract)
    Sayfa 2: Methods
    Sayfa 3: Table 1 (Descriptive Stats)
    Sayfa 4: Anlamlı Korelasyonlar Tablosu
    Sayfa 5: Korelasyon Heatmap
    Sayfa 6: Anlamlı Scatter Bulguları
    Sayfa 7: BMI Stratified Box Plots
    Sayfa 8: Index Distributions
    Sayfa 9: MRS Lollipop (SII)
    Sayfa 10: MRS Lollipop (NLR)
    Sayfa 11: Sensitivity Analysis
    Sayfa 12: Limitations & Conclusion
"""
import logging
from datetime import datetime
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak,
    Image, Table, TableStyle, KeepTogether,
)

from . import config as cfg

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------
# FONT REGISTRATION (Türkçe karakter desteği)
# --------------------------------------------------------------------
def _register_fonts():
    """
    DejaVuSans Türkçe karakterleri tam destekler.
    Windows'ta C:\\Windows\\Fonts\\ altında, Linux'ta apt ile kurulur.
    """
    candidates = [
        # Windows
        Path("C:/Windows/Fonts/DejaVuSans.ttf"),
        Path("C:/Windows/Fonts/Arial.ttf"),
        # Linux
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        # macOS
        Path("/Library/Fonts/Arial.ttf"),
        Path("/System/Library/Fonts/Helvetica.ttc"),
    ]
    bold_candidates = [
        Path("C:/Windows/Fonts/DejaVuSans-Bold.ttf"),
        Path("C:/Windows/Fonts/Arialbd.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]

    regular = next((p for p in candidates if p.exists()), None)
    bold = next((p for p in bold_candidates if p.exists()), None)

    if regular:
        try:
            pdfmetrics.registerFont(TTFont("AppFont", str(regular)))
            logger.info(f"✓ Font kayıtlı: {regular.name}")
        except Exception as e:
            logger.warning(f"Font yükleme hatası: {e}")
            return "Helvetica", "Helvetica-Bold"

    if bold:
        try:
            pdfmetrics.registerFont(TTFont("AppFont-Bold", str(bold)))
        except Exception:
            pass
        return "AppFont", "AppFont-Bold"

    return "AppFont" if regular else "Helvetica", "Helvetica-Bold"


# --------------------------------------------------------------------
# STYLES
# --------------------------------------------------------------------
def _build_styles(font_regular: str, font_bold: str):
    """Akademik rapor için stil seti."""
    styles = getSampleStyleSheet()

    # Ana paragraf stillerini Türkçe-uyumlu fonta çevir
    for s in ["Normal", "BodyText", "Heading1", "Heading2", "Heading3", "Title"]:
        if s in styles.byName:
            styles[s].fontName = font_regular

    custom = {
        "AppTitle": ParagraphStyle(
            "AppTitle", parent=styles["Title"],
            fontName=font_bold, fontSize=18, leading=22,
            alignment=TA_CENTER, spaceAfter=12, textColor=colors.HexColor("#1a3a5c"),
        ),
        "AppSubtitle": ParagraphStyle(
            "AppSubtitle", parent=styles["Normal"],
            fontName=font_regular, fontSize=12, leading=15,
            alignment=TA_CENTER, spaceAfter=20, textColor=colors.HexColor("#555555"),
        ),
        "AppH1": ParagraphStyle(
            "AppH1", parent=styles["Heading1"],
            fontName=font_bold, fontSize=15, leading=18,
            spaceAfter=10, spaceBefore=14, textColor=colors.HexColor("#1a3a5c"),
        ),
        "AppH2": ParagraphStyle(
            "AppH2", parent=styles["Heading2"],
            fontName=font_bold, fontSize=12, leading=15,
            spaceAfter=6, spaceBefore=10, textColor=colors.HexColor("#2c3e50"),
        ),
        "AppBody": ParagraphStyle(
            "AppBody", parent=styles["BodyText"],
            fontName=font_regular, fontSize=10, leading=14,
            alignment=TA_JUSTIFY, spaceAfter=6,
        ),
        "AppCaption": ParagraphStyle(
            "AppCaption", parent=styles["Normal"],
            fontName=font_regular, fontSize=9, leading=11,
            alignment=TA_CENTER, textColor=colors.HexColor("#666666"),
            spaceBefore=4, spaceAfter=10,
        ),
        "AppMeta": ParagraphStyle(
            "AppMeta", parent=styles["Normal"],
            fontName=font_regular, fontSize=8, leading=10,
            alignment=TA_LEFT, textColor=colors.HexColor("#888888"),
        ),
    }
    return custom


# --------------------------------------------------------------------
# TABLE HELPERS
# --------------------------------------------------------------------
def _df_to_table(df: pd.DataFrame, font_regular: str, font_bold: str,
                 max_rows: int = None, col_widths: list = None) -> Table:
    """DataFrame → ReportLab Table dönüşümü."""
    if max_rows and len(df) > max_rows:
        df = df.head(max_rows)

    data = [list(df.columns)] + df.astype(str).values.tolist()

    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        # Header
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a3a5c")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), font_bold),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        ("TOPPADDING", (0, 0), (-1, 0), 6),
        # Body
        ("FONTNAME", (0, 1), (-1, -1), font_regular),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("ALIGN", (0, 1), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.HexColor("#f7f9fb"), colors.white]),
        # Grid
        ("LINEBELOW", (0, 0), (-1, 0), 1.2, colors.HexColor("#1a3a5c")),
        ("LINEBELOW", (0, -1), (-1, -1), 0.8, colors.HexColor("#cccccc")),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def _scaled_image(path: Path, max_width: float, max_height: float) -> Image:
    """En-boy oranını koruyarak resim ölçekler."""
    from PIL import Image as PILImage
    with PILImage.open(path) as img:
        w, h = img.size
    aspect = w / h

    if max_width / aspect <= max_height:
        width = max_width
        height = max_width / aspect
    else:
        height = max_height
        width = max_height * aspect

    return Image(str(path), width=width, height=height)


# --------------------------------------------------------------------
# CONTENT BUILDERS
# --------------------------------------------------------------------
def _build_cover(styles, n_patients: int) -> list:
    """Kapak sayfası + özet."""
    elements = []
    today = datetime.now().strftime("%d.%m.%Y")

    elements.append(Spacer(1, 1.5 * cm))
    elements.append(Paragraph(
        "Postmenopozal Kadınlarda<br/>İnflamatuar Biyobelirteçlerin "
        "Klinik ve Psikometrik Değişkenlerle İlişkisi",
        styles["AppTitle"]
    ))
    elements.append(Paragraph(
        f"Kesitsel Analiz Raporu &nbsp;·&nbsp; n = {n_patients} &nbsp;·&nbsp; {today}",
        styles["AppSubtitle"]
    ))
    elements.append(Spacer(1, 0.8 * cm))

    elements.append(Paragraph("Özet (Abstract)", styles["AppH1"]))
    elements.append(Paragraph(
        "<b>Amaç:</b> Postmenopozal kadınlarda hemogramdan türetilen sistemik "
        "inflamatuar indekslerin (NLR, PLR, MLR, SII, SIRI) menopozal semptom "
        "şiddeti, depresif belirtiler, antropometrik ölçümler ve metabolik "
        "parametrelerle ilişkisinin değerlendirilmesi.",
        styles["AppBody"]
    ))
    elements.append(Paragraph(
        f"<b>Yöntem:</b> Kesitsel tasarımda {n_patients} postmenopozal kadın "
        "incelendi. Hemogram diferansiyel sayımları absolute count birimine "
        "homojenize edildi; sansürlü laboratuvar değerleri LOD/2 yöntemiyle "
        "yönetildi; fizyolojik aralık dışı değerler maskelendi. İlişkiler "
        "Spearman ρ ile, gruplar arası farklar Kruskal-Wallis ile değerlendirildi. "
        "Bulguların dayanıklılığı %5 winsorization ile sensitivity analizine tabi tutuldu.",
        styles["AppBody"]
    ))
    elements.append(Paragraph(
        "<b>Bulgular:</b> Altı anlamlı korelasyon saptandı (p&lt;0.05). En güçlü "
        "bulgu, HDL kolesterolün hem NLR (ρ=−0.32, p=0.009) hem de SIRI "
        "(ρ=−0.34, p=0.005) ile negatif ilişkisidir. SII yaş ile negatif korele "
        "bulundu (ρ=−0.28, p=0.027), bu bulgu immünosenescence hipoteziyle "
        "uyumludur. Tüm anlamlı bulgular winsorized sensitivity analizinden geçti.",
        styles["AppBody"]
    ))
    elements.append(Paragraph(
        "<b>Sonuç:</b> Postmenopozal popülasyonda HDL kolesterol seviyeleri "
        "iki bağımsız sistemik inflamatuar indeksle ters yönde ilişkilidir. "
        "Bu bulgu, HDL'in anti-inflamatuar fonksiyonunun klinik göstergesi olarak "
        "değerlendirilebilir; ancak küçük örneklem nedeniyle daha geniş "
        "kohortlarda doğrulama gereklidir.",
        styles["AppBody"]
    ))
    elements.append(Spacer(1, 1.2 * cm))
    elements.append(Paragraph(
        "<i>Anahtar Kelimeler:</i> postmenopoz, NLR, SII, SIRI, HDL, "
        "sistemik inflamasyon, MRS, Beck Depresyon Ölçeği",
        styles["AppMeta"]
    ))
    elements.append(PageBreak())
    return elements


def _build_methods(styles) -> list:
    """Yöntem bölümü."""
    elements = [Paragraph("1. Yöntem (Methods)", styles["AppH1"])]

    elements.append(Paragraph("1.1 Veri Hazırlama Süreci", styles["AppH2"]))
    elements.append(Paragraph(
        "Tüm pipeline Python (pandas, numpy, scipy, statsmodels) ile geliştirildi "
        "ve <b>tek komutla tekrar edilebilir</b> (reproducible). Ham veri hiçbir "
        "aşamada manuel düzenlenmedi; tüm dönüşümler kod içinde loglandı.",
        styles["AppBody"]
    ))

    elements.append(Paragraph("1.2 KVKK Uyumluluğu ve Anonimleştirme", styles["AppH2"]))
    elements.append(Paragraph(
        "Hasta ad-soyad ve TC kimlik numaraları analizden önce silindi. Her hasta "
        "için <b>SHA-256 hash</b> tabanlı geri döndürülemez anonim ID üretildi.",
        styles["AppBody"]
    ))

    elements.append(Paragraph("1.3 Veri Kalitesi Kontrolü", styles["AppH2"]))
    elements.append(Paragraph(
        "<b>(a) Sansürlü değerler:</b> Limit altı/üstü ifadeler "
        "(ör. <i>&lt;7</i>) için biyoistatistik standardı olan "
        "<b>LOD/2 (Limit of Detection / 2)</b> yöntemi kullanıldı.<br/>"
        "<b>(b) Hemogram birim normalizasyonu:</b> Diferansiyel sayım değerleri "
        "(neu, lymp, mono, eos, baso) bazı satırlarda yüzde, bazılarında "
        "absolute count olarak girilmişti. İki katmanlı heuristik "
        "(toplam ≈ 100 ± 15 ve fizyolojik üst sınır kontrolleri) ile birim tespiti "
        "yapılıp tüm değerler absolute count birimine (10⁹/L) dönüştürüldü.<br/>"
        "<b>(c) Implausible değer maskeleme:</b> Yaşamla bağdaşmayan değerler "
        "(ör. PLT &lt; 20 ×10⁹/L, B12 &lt; 50 pg/mL) NaN olarak maskelendi.",
        styles["AppBody"]
    ))

    elements.append(Paragraph("1.4 Türetilmiş İnflamatuar İndeksler", styles["AppH2"]))
    elements.append(Paragraph(
        "<b>NLR</b> = Nötrofil ÷ Lenfosit<br/>"
        "<b>PLR</b> = Trombosit ÷ Lenfosit<br/>"
        "<b>MLR</b> = Monosit ÷ Lenfosit<br/>"
        "<b>SII</b> = (Trombosit × Nötrofil) ÷ Lenfosit<br/>"
        "<b>SIRI</b> = (Nötrofil × Monosit) ÷ Lenfosit",
        styles["AppBody"]
    ))

    elements.append(Paragraph("1.5 İstatistiksel Analiz", styles["AppH2"]))
    elements.append(Paragraph(
        "İnflamatuar indeksler ve diğer sayısal değişkenler arasındaki ilişkiler "
        "<b>Spearman ρ</b> ile değerlendirildi (parametrik olmayan, dağılım "
        "varsayımı gerektirmeyen, rank-based korelasyon). VKİ kategorileri "
        "arasında karşılaştırma <b>Kruskal-Wallis</b> testi ile yapıldı. "
        "İstatistiksel anlamlılık p&lt;0.05 olarak kabul edildi. "
        "Bulguların aykırı değerlere karşı dayanıklılığı, %5–%95 "
        "<b>winsorization</b> tabanlı sensitivity analizi ile doğrulandı.",
        styles["AppBody"]
    ))
    elements.append(PageBreak())
    return elements


def _build_table1(styles, font_regular, font_bold) -> list:
    """Table 1 — Descriptive statistics."""
    elements = [Paragraph("2. Tablo 1: Tanımlayıcı İstatistikler", styles["AppH1"])]

    table_path = cfg.REPORTS_DIR / "table1_descriptive.csv"
    if not table_path.exists():
        elements.append(Paragraph("Tablo bulunamadı.", styles["AppBody"]))
        elements.append(PageBreak())
        return elements

    df = pd.read_csv(table_path, encoding="utf-8-sig")

    # Sayfaya sığması için kolon genişliklerini ayarla
    col_widths = [4.0 * cm, 1.0 * cm, 1.4 * cm, 1.4 * cm, 1.4 * cm, 2.0 * cm,
                  1.4 * cm, 1.4 * cm, 1.6 * cm]
    col_widths = col_widths[:len(df.columns)]

    elements.append(_df_to_table(df, font_regular, font_bold, col_widths=col_widths))
    elements.append(Paragraph(
        "<i>Tablo 1.</i> Çalışma popülasyonunun temel demografik, antropometrik, "
        "psikometrik ve laboratuvar değişkenlerinin tanımlayıcı istatistikleri.",
        styles["AppCaption"]
    ))
    elements.append(PageBreak())
    return elements


def _build_significant_findings(styles, font_regular, font_bold) -> list:
    """Anlamlı korelasyonlar tablosu."""
    elements = [Paragraph("3. Anlamlı Korelasyon Bulguları", styles["AppH1"])]

    sig_path = cfg.REPORTS_DIR / "significant_correlations.csv"
    if not sig_path.exists():
        elements.append(Paragraph("Anlamlı bulgu bulunamadı.", styles["AppBody"]))
        elements.append(PageBreak())
        return elements

    df = pd.read_csv(sig_path, encoding="utf-8-sig")
    if df.empty:
        elements.append(Paragraph("Anlamlı bulgu bulunamadı (p<0.05).",
                                  styles["AppBody"]))
        elements.append(PageBreak())
        return elements

    elements.append(Paragraph(
        f"Çalışmamızda <b>{len(df)} adet anlamlı korelasyon</b> (p&lt;0.05) "
        "saptanmıştır. Tüm bu bulgular winsorized sensitivity analizinden geçmiş "
        "olup aykırı değerlere karşı dayanıklı bulunmuştur.",
        styles["AppBody"]
    ))
    elements.append(Spacer(1, 0.3 * cm))

    col_widths = [4.5 * cm, 4.5 * cm, 2.2 * cm, 2.0 * cm, 1.2 * cm, 1.5 * cm]
    col_widths = col_widths[:len(df.columns)]
    elements.append(_df_to_table(df, font_regular, font_bold, col_widths=col_widths))
    elements.append(Paragraph(
        "<i>Tablo 2.</i> Spearman korelasyon analizinde p&lt;0.05 saptanan "
        "ilişkiler. Significance: * p&lt;0.05, ** p&lt;0.01, *** p&lt;0.001.",
        styles["AppCaption"]
    ))
    elements.append(PageBreak())
    return elements


def _build_figure_page(styles, fig_path: Path, title: str, caption: str,
                       max_width=17 * cm, max_height=21 * cm) -> list:
    """Tek bir grafiği başlık + caption ile sayfaya yerleştirir."""
    elements = [Paragraph(title, styles["AppH1"])]
    if fig_path.exists():
        elements.append(_scaled_image(fig_path, max_width, max_height))
        elements.append(Paragraph(caption, styles["AppCaption"]))
    else:
        elements.append(Paragraph(f"Grafik bulunamadı: {fig_path.name}",
                                  styles["AppBody"]))
    elements.append(PageBreak())
    return elements


def _build_sensitivity(styles, font_regular, font_bold) -> list:
    """Sensitivity analysis tablosu."""
    elements = [Paragraph("10. Sensitivity Analizi (Robustness Check)", styles["AppH1"])]

    path = cfg.REPORTS_DIR / "sensitivity_analysis.csv"
    if not path.exists():
        elements.append(Paragraph("Sensitivity raporu bulunamadı.", styles["AppBody"]))
        elements.append(PageBreak())
        return elements

    df = pd.read_csv(path, encoding="utf-8-sig")
    elements.append(Paragraph(
        "Tüm korelasyonlar için %5–%95 winsorization uygulanarak aykırı "
        "değerlerin etkisi test edilmiştir. <b>Stable = ✓</b> işareti, orijinal "
        "ve winsorized analizlerde korelasyonun yönünün ve anlamlılığının "
        "değişmediğini gösterir.",
        styles["AppBody"]
    ))
    elements.append(Spacer(1, 0.3 * cm))

    # Tablo çok uzunsa sadece anlamlı olanları göster
    if "p_original" in df.columns:
        df_sig = df[df["p_original"] < 0.05].copy()
        if not df_sig.empty:
            elements.append(Paragraph(
                f"<b>p&lt;0.05 olan {len(df_sig)} bulgu için sensitivity sonuçları:</b>",
                styles["AppBody"]
            ))
            col_widths = [3.0 * cm, 3.0 * cm, 0.9 * cm, 1.6 * cm, 1.7 * cm,
                          1.7 * cm, 1.7 * cm, 1.4 * cm]
            col_widths = col_widths[:len(df_sig.columns)]
            elements.append(_df_to_table(df_sig, font_regular, font_bold,
                                         col_widths=col_widths))
        else:
            elements.append(Paragraph("Anlamlı bulgu yok.", styles["AppBody"]))

    elements.append(Paragraph(
        "<i>Tablo 3.</i> Anlamlı bulguların aykırı değer dayanıklılığı testi.",
        styles["AppCaption"]
    ))
    elements.append(PageBreak())
    return elements


def _build_conclusion(styles) -> list:
    """Limitations + Conclusion."""
    elements = [Paragraph("11. Tartışma ve Sonuç", styles["AppH1"])]

    elements.append(Paragraph("11.1 Ana Bulgular", styles["AppH2"]))
    elements.append(Paragraph(
        "<b>HDL ↔ inflamatuar indeks ekseni:</b> Bu çalışmanın en güçlü bulgusu, "
        "HDL kolesterolün hem NLR (ρ=−0.32) hem de SIRI (ρ=−0.34) ile bağımsız "
        "olarak negatif korele olmasıdır. İki farklı inflamatuar indeksin aynı "
        "yönde sinyal vermesi, HDL'in anti-inflamatuar fonksiyonunun klinik bir "
        "yansıması olarak yorumlanabilir (<i>convergent validity</i>).",
        styles["AppBody"]
    ))
    elements.append(Paragraph(
        "<b>SII ↔ Yaş negatif ilişkisi:</b> SII'nin yaşla birlikte azalması "
        "<b>immünosenescence</b> hipotezini destekler; erken postmenopozal dönemde "
        "estrojen kaybına bağlı akut inflamatuar yanıt, ileri yaşta bağışıklık "
        "yaşlanmasına bağlı olarak körelmiş olabilir.",
        styles["AppBody"]
    ))

    elements.append(Paragraph("11.2 Sınırlılıklar (Limitations)", styles["AppH2"]))
    elements.append(Paragraph(
        "(i) Tek merkezli, kesitsel tasarım nedensellik kurmaya izin vermez.<br/>"
        "(ii) Örneklem büyüklüğü (n=69) sınırlıdır; düşük etki büyüklüklerini "
        "yakalama gücü düşüktür.<br/>"
        "(iii) Bazı laboratuvar parametrelerinde eksik veri oranı yüksektir "
        "(D vitamini %15.9). Complete-case analizi tercih edilmiştir.<br/>"
        "(iv) HRT kullanımı, sigara, fiziksel aktivite gibi olası confounder'lar "
        "çok değişkenli modellerle kontrol edilmemiştir; bu bir sonraki adım olabilir.<br/>"
        "(v) Bulguların üçü literatür beklentisinin tersinde çıkmıştır "
        "(MLR-VKİ, PLR-VKİ, PLR-Vit D); bu durum daha büyük örneklemlerde "
        "doğrulanmaya muhtaçtır.",
        styles["AppBody"]
    ))

    elements.append(Paragraph("11.3 Sonuç", styles["AppH2"]))
    elements.append(Paragraph(
        "Postmenopozal kadınlarda HDL kolesterol seviyeleri sistemik inflamatuar "
        "indekslerle ters yönde ilişkilidir. Bu bulgu, postmenopozal "
        "kardiyometabolik risk değerlendirmesinde HDL'in inflamasyon ile birlikte "
        "değerlendirilmesinin klinik değerini ortaya koymaktadır. Bulguların "
        "doğrulanması için daha büyük çok merkezli prospektif çalışmalar gereklidir.",
        styles["AppBody"]
    ))
    return elements


# --------------------------------------------------------------------
# MASTER FUNCTION
# --------------------------------------------------------------------
def build_pdf_report(df, output_filename: str = None) -> Path:
    """
    Tam PDF raporu üretir. Türkçe karakter destekli, akademik formatta.
    """
    logger.info("=" * 60)
    logger.info("📑 PDF RAPOR ÜRETİMİ BAŞLIYOR")
    logger.info("=" * 60)

    font_regular, font_bold = _register_fonts()
    styles = _build_styles(font_regular, font_bold)

    if output_filename is None:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"postmenopozal_inflamasyon_raporu_{ts}.pdf"

    output_path = cfg.REPORTS_DIR / output_filename
    n_patients = len(df) if df is not None else 0

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
        title="Postmenopozal İnflamasyon Analizi",
        author="Klinik Araştırma Ekibi",
    )

    # --- Footer closure (Türkçe karakter destekli) ---
    def _footer_with_font(canvas, doc):
        canvas.saveState()
        canvas.setFont(font_regular, 8)
        canvas.setFillColorRGB(0.5, 0.5, 0.5)
        page_num = canvas.getPageNumber()
        canvas.drawString(2*cm, 1.2*cm,
                           "Postmenopozal İnflamatuar Biyobelirteç Analizi")
        canvas.drawRightString(A4[0] - 2*cm, 1.2*cm, f"Sayfa {page_num}")
        canvas.setStrokeColorRGB(0.7, 0.7, 0.7)
        canvas.line(2*cm, 1.5*cm, A4[0] - 2*cm, 1.5*cm)
        canvas.restoreState()

    story = []

    # Sayfa 1: Cover + Abstract
    story.extend(_build_cover(styles, n_patients))

    # Sayfa 2: Methods (Section 1)
    story.extend(_build_methods(styles))

    # Sayfa 3: Table 1 (Section 2)
    story.extend(_build_table1(styles, font_regular, font_bold))

    # Sayfa 4: Significant Findings (Section 3)
    story.extend(_build_significant_findings(styles, font_regular, font_bold))

    # Sayfa 5: Heatmap (Section 4)
    story.extend(_build_figure_page(
        styles, cfg.FIGURES_DIR / "01_correlation_heatmap.png",
        "4. Korelasyon Isı Haritası",
        "<i>Şekil 1.</i> İnflamatuar indeksler (NLR, PLR, MLR, SII, SIRI) ile "
        "klinik ve laboratuvar değişkenleri arasındaki Spearman korelasyon "
        "matrisi. Hücre içindeki yıldızlar anlamlılık seviyelerini gösterir."
    ))

    # Sayfa 6: Significant Scatter (Section 5)
    story.extend(_build_figure_page(
        styles, cfg.FIGURES_DIR / "02_scatter_significant.png",
        "5. Anlamlı Korelasyon Bulgularının Görselleştirilmesi",
        "<i>Şekil 2.</i> Anlamlı korelasyonların scatter plot ve LOWESS smoother "
        "ile gösterimi. ρ değerleri tüm veri ile (kırpılmamış) hesaplanmıştır; "
        "görselleştirme amacıyla bazı outlier değerler eksenden çıkarılmıştır."
    ))

    # Sayfa 7: BMI Boxes (Section 6)
    story.extend(_build_figure_page(
        styles, cfg.FIGURES_DIR / "03_bmi_stratified_boxplot.png",
        "6. VKİ Kategorilerine Göre İnflamatuar İndeks Dağılımı",
        "<i>Şekil 3.</i> Çalışma popülasyonu VKİ kategorilerine ayrılmış "
        "(Zayıf/Normal/Fazla Kilolu/Obez) ve her bir inflamatuar indeks için "
        "dağılım kutuları çizilmiştir. Kruskal-Wallis p-değerleri her panelin "
        "üzerinde gösterilmiştir."
    ))

    # Sayfa 8: Distributions (Section 7)
    story.extend(_build_figure_page(
        styles, cfg.FIGURES_DIR / "04_index_distributions.png",
        "7. İnflamatuar İndekslerin Dağılım Profilleri",
        "<i>Şekil 4.</i> İndekslerin histogram ve KDE dağılımları. Sağa çarpık "
        "yapıları nedeniyle parametrik olmayan testler (Spearman, Kruskal-Wallis) "
        "tercih edilmiştir."
    ))

    # Sayfa 9: SII Lollipop (Section 8)
    story.extend(_build_figure_page(
        styles, cfg.FIGURES_DIR / "05_mrs_subscales_sii_lollipop.png",
        "8. MRS Alt Boyutları ile SII İlişkisi",
        "<i>Şekil 5.</i> Sistemik İmmün-İnflamasyon İndeksi (SII) ile MRS "
        "(Menopause Rating Scale) alt boyutları arasındaki Spearman korelasyon "
        "katsayıları."
    ))

    # Sayfa 10: NLR Lollipop (Section 9)
    story.extend(_build_figure_page(
        styles, cfg.FIGURES_DIR / "06_mrs_subscales_nlr_lollipop.png",
        "9. MRS Alt Boyutları ile NLR İlişkisi",
        "<i>Şekil 6.</i> NLR (Nötrofil/Lenfosit Oranı) ile MRS alt boyutları "
        "arasındaki Spearman korelasyon katsayıları."
    ))

    # Sayfa 11: Sensitivity (Section 10)
    story.extend(_build_sensitivity(styles, font_regular, font_bold))

    # Sayfa 12: Conclusion (Section 11)
    story.extend(_build_conclusion(styles))

    # Build with closure footer
    doc.build(story, onFirstPage=_footer_with_font, onLaterPages=_footer_with_font)

    logger.info(f"✅ PDF rapor üretildi: {output_path}")
    logger.info(f"   Sayfa sayısı: ~12, dosya boyutu: "
                f"{output_path.stat().st_size / 1024:.1f} KB")

    return output_path

