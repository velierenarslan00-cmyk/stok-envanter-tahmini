"""Projenin ortak ayarları: klasör yapısı, dosya yolları ve sabitler.

Her aşama kendi klasöründedir. Bu dosya içe aktarıldığında aşama klasörleri Python'un arama yoluna eklenir,
böylece bir aşama önceki aşamanın kodunu (ör. Aşama 5, Aşama 4'teki modelleri) kullanabilir.
"""
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent

# ---------------------------------------------------------------- klasörler
VERI_SETI = KOK / "veri_seti"
ASAMA1 = KOK / "Asama1_Veri_Yukleme"
ASAMA2 = KOK / "Asama2_Veri_Hazirlama"
ASAMA3 = KOK / "Asama3_EDA"
ASAMA4 = KOK / "Asama4_Modelleme"
ASAMA5 = KOK / "Asama5_Degerlendirme"
ASAMA6 = KOK / "Asama6_API"
ASAMA7 = KOK / "Asama7_Web_Demo"
ASAMA8 = KOK / "Asama8_Rafta_Uygulamasi"
for _k in (ASAMA1, ASAMA2, ASAMA3, ASAMA4, ASAMA5):
    if str(_k) not in sys.path:
        sys.path.insert(0, str(_k))

# ---------------------------------------------------------------- Aşama 1: veri seti
VERI_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
HAM_XLSX = VERI_SETI / "online_retail_II.xlsx"
HAM_PKL = VERI_SETI / "ara" / "ham_veri.pkl"          # Excel'in hızlı okunan kopyası
HAM_OZET_JSON = ASAMA1 / "ham_veri_ozeti.json"

# ---------------------------------------------------------------- Aşama 2: veri hazırlama
ISLENMIS = ASAMA2 / "islenmis_veri"
HAFTALIK_PKL = ISLENMIS / "haftalik_talep.pkl"
OZELLIK_PKL = ISLENMIS / "model_verisi.pkl"
URUN_PKL = ISLENMIS / "urunler.pkl"
SON_DURUM_PKL = ISLENMIS / "son_durum.pkl"
TEMIZLIK_JSON = ASAMA2 / "temizlik_raporu.json"

# ---------------------------------------------------------------- Aşama 3: EDA
EDA_GRAFIK = ASAMA3 / "grafikler"
ISTATISTIK_CSV = ASAMA3 / "stok_devir_hizi_istatistikleri.csv"
EDA_JSON = ASAMA3 / "eda_ozeti.json"

# ---------------------------------------------------------------- Aşama 4-5: modelleme ve değerlendirme
TEMEL_JSON = ASAMA4 / "temel_model_sonuclari.json"
TEMEL_GRAFIK = ASAMA4 / "temel_modeller.png"
MODEL_GRAFIK = ASAMA5 / "grafikler"
METRIK_JSON = ASAMA5 / "metrikler.json"
MODEL_DOSYA = ASAMA5 / "model" / "model.joblib"

# ---------------------------------------------------------------- sabitler
RASTGELE = 42

# Veri setinde tedarik süresi bulunmadığı için ürün grubuna göre varsayılan
# tedarik süreleri (hafta). Ürün bazında ±1 hafta sapma eklenir (bkz. Aşama 2).
TEDARIK_SURESI_HAFTA = {
    "Yılbaşı & Sezonluk": 4,
    "Mutfak & Sofra": 3,
    "Çanta & Saklama": 3,
    "Aydınlatma & Mum": 2,
    "Kırtasiye & Hediye Paketi": 1,
    "Ev Dekorasyonu": 2,
    "Oyuncak & Çocuk": 3,
    "Diğer": 2,
}
GOZDEN_GECIRME_HAFTA = 1  # Sipariş verme periyodu (her hafta stok kontrol edilir)
SERVIS_SEVIYESI_Z = 1.65  # %95 servis seviyesi

# Yerelleştirme (Aşama 2): UCI Online Retail II verisi Türkiye pazarına uyarlanır.
# Satış adetleri değişmez; yalnızca tarihler, ürün adları ve fiyatlar dönüştürülür.
TARIH_KAYDIRMA_HAFTA = 783   # 783 hafta (~15 yıl): 2009-12 → 2024-12; haftanın günleri ve mevsimler korunur
FIYAT_CARPANI = 100          # £ → ₺: ~57 TL/£ kur × ~1,75 (2011-2026 fiyat artışı ve perakende marjı), yaklaşık
URUN_ADLARI_CSV = ASAMA2 / "urun_adlari_tr.csv"
