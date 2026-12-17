"""Aşama 2: Veri hazırlama.  Çalıştırma: python Asama2_Veri_Hazirlama/hazirlama.py

1) Hatalı / eksik stok hareketlerinin temizlenmesi
2) İşlem verisinin ürün-hafta bazında talebe dönüştürülmesi (satış olmayan haftalar = 0)
3) Ürün gruplarının açıklamalardan çıkarılması, tedarik süresi atanması
4) Geçmiş dönem tüketim ortalaması özellikleri + hedef değişken (stok ihtiyacı)
5) Stok simülasyonu ile ürün bazında stok devir hızı
6) Yerelleştirme: tarihler 783 hafta ileri kaydırılır, ürün adları Türkçeleştirilir, fiyatlar TL'ye çevrilir
"""
import json
import zlib

import numpy as np
import pandas as pd

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import (FIYAT_CARPANI, GOZDEN_GECIRME_HAFTA, HAFTALIK_PKL, ISLENMIS,  # noqa: E402
                    OZELLIK_PKL, SON_DURUM_PKL, SERVIS_SEVIYESI_Z, TARIH_KAYDIRMA_HAFTA,
                    TEDARIK_SURESI_HAFTA, TEMIZLIK_JSON, URUN_ADLARI_CSV, URUN_PKL)
from veri_yukle import oku  # Aşama 1  # noqa: E402

MIN_HAFTA_ORANI = 0.6   # Haftaların en az %60'ında satılan ürünler modele alınır
MAX_URUN = 600          # En çok satan 600 ürün
GECMIS_PENCERE = 12     # Özellikler için gereken en az geçmiş (hafta)

# Sıra önemli: ilk eşleşen grup atanır
GRUP_ANAHTARLARI = [
    ("Yılbaşı & Sezonluk", ["CHRISTMAS", "XMAS", "ADVENT", "SNOWFLAKE", "REINDEER", "SANTA", "EASTER", "BAUBLE", "SLEIGH"]),
    ("Aydınlatma & Mum", ["CANDLE", "T-LIGHT", "TLIGHT", "LIGHT", "LANTERN", "NIGHT LIGHT", "INCENSE"]),
    ("Mutfak & Sofra", ["MUG", "CUP", "PLATE", "BOWL", "TEA", "CAKE", "KITCHEN", "LUNCH", "JAR", "BOTTLE",
                         "CUTLERY", "SPOON", "NAPKIN", "BAKING", "JUG", "TRAY", "COASTER", "RECIPE",
                         "CHOPSTICK", "TUMBLER", "GLASS", "TEATIME", "BISCUIT", "PANTRY", "APRON", "OVEN", "COOKIE", "PEGS", "POPCORN"]),
    ("Çanta & Saklama", ["BAG", "BOX", "BASKET", "STORAGE", "CASE", "TIN", "PURSE", "WALLET", "HOLDALL", "SHOPPER"]),
    ("Kırtasiye & Hediye Paketi", ["CARD", "PAPER", "WRAP", "NOTEBOOK", "PEN", "PENCIL", "STICKER", "TAPE",
                                   "ENVELOPE", "NOTE", "CRAYON", "RIBBON", "GIFT", "CHALK", "TISSUE",
                                   "BUNTING", "PARTY", "BALLOON", "ERASER", "COLOURING", "CLAY", "SLATE", "PATCHES", "SEWING"]),
    ("Oyuncak & Çocuk", ["TOY", "GAME", "DOLL", "DOLLY", "CHILDREN", "CHILDS", "SPACEBOY", "PLAYHOUSE",
                         "SKIPPING", "JIGSAW", "TEDDY", "PUPPET", "KIDS", "BABY", "PAINT SET", "BLOCK", "SPINNING TOP", "INFLATABLE", "DINOSAUR", "MAGIC"]),
    ("Ev Dekorasyonu", ["FRAME", "CLOCK", "SIGN", "MIRROR", "CUSHION", "DOORMAT", "HANGING", "HEART",
                        "DECORATION", "WREATH", "VASE", "GARLAND", "ORNAMENT", "HOOK", "DOORSTOP",
                        "PLAQUE", "CHIME", "WALL", "SHELF", "DRAWER", "CABINET", "BIRD", "FLOWER"]),
]


def grup_bul(aciklama: str) -> str:
    a = str(aciklama).upper()
    for grup, kelimeler in GRUP_ANAHTARLARI:
        if any(k in a for k in kelimeler):
            return grup
    return "Diğer"


def temizle(df: pd.DataFrame):
    log = []

    def adim(ad, aciklama, once, veri):
        log.append({"adim": ad, "aciklama": aciklama, "once": int(once), "sonra": int(len(veri)),
                    "etkilenen": int(once - len(veri))})

    n = len(df)
    df = df.drop_duplicates()
    adim("Tekrar eden kayıtlar", "Birebir aynı olan işlem satırları silindi", n, df)

    n = len(df)
    df = df[~df["Invoice"].str.startswith("C")]
    adim("İptal / iade faturaları", "'C' ile başlayan iptal faturaları tüketim sayılmaz, çıkarıldı", n, df)

    n = len(df)
    df = df[df["Quantity"] > 0]
    adim("Negatif / sıfır miktar", "Hasar, kayıp, sayım düzeltmesi gibi stok düzeltme hareketleri çıkarıldı", n, df)

    n = len(df)
    df = df[df["Price"] > 0]
    adim("Sıfır / negatif fiyat", "Fiyatı 0 veya negatif olan hatalı girişler çıkarıldı", n, df)

    n = len(df)
    df = df[df["StockCode"].str.match(r"^\d{5}", na=False)]
    adim("Ürün olmayan kodlar", "Kargo (POST), banka ücreti, manuel düzeltme (M), test, hediye çeki vb. çıkarıldı", n, df)

    # Eksik açıklama: aynı ürün kodunun en sık açıklamasıyla doldurulur
    eksik = int(df["Description"].isna().sum())
    en_sik = (df.dropna(subset=["Description"]).groupby("StockCode")["Description"]
              .agg(lambda s: s.value_counts().index[0]))
    df = df.copy()
    df["Description"] = df["Description"].fillna(df["StockCode"].map(en_sik))
    n = len(df)
    df = df.dropna(subset=["Description"])
    log.append({"adim": "Eksik ürün açıklaması", "aciklama":
                f"{eksik} eksik açıklama aynı ürün kodunun en sık açıklamasıyla dolduruldu, doldurulamayanlar silindi",
                "once": n + eksik - eksik, "sonra": int(len(df)), "etkilenen": eksik})
    # Ürün başına tek, standart açıklama
    df["Description"] = df["StockCode"].map(df.groupby("StockCode")["Description"]
                                            .agg(lambda s: s.value_counts().index[0])).str.strip()
    return df, log


def haftalik_talep(df: pd.DataFrame, log: list):
    df = df.assign(hafta=df["InvoiceDate"].dt.to_period("W-SUN").dt.start_time)
    tum_haftalar = pd.date_range(df["hafta"].min(), df["hafta"].max(), freq="7D")
    hafta_sayisi = len(tum_haftalar)

    # Yeterli geçmişi olan, düzenli satılan ürünler
    urun_hafta = df.groupby("StockCode")["hafta"].nunique()
    toplam = df.groupby("StockCode")["Quantity"].sum()
    adaylar = urun_hafta[urun_hafta >= MIN_HAFTA_ORANI * hafta_sayisi].index
    secilen = toplam.loc[adaylar].sort_values(ascending=False).head(MAX_URUN).index
    df = df[df["StockCode"].isin(secilen)]

    h = df.groupby(["StockCode", "hafta"])["Quantity"].sum()
    # Eksik stok hareketleri: satış kaydı olmayan haftalar 0 talep olarak tamamlanır
    tam = pd.MultiIndex.from_product([secilen, tum_haftalar], names=["StockCode", "hafta"])
    eksik_hafta = len(tam) - len(h)
    h = h.reindex(tam, fill_value=0).rename("talep").reset_index()
    log.append({"adim": "Eksik haftalık hareketler", "aciklama":
                f"{len(secilen)} ürün x {hafta_sayisi} hafta tablosunda satış kaydı olmayan haftalar 0 ile tamamlandı",
                "once": int(len(tam) - eksik_hafta), "sonra": int(len(tam)), "etkilenen": int(eksik_hafta)})

    # Aykırı değerler: ürün bazında Q3 + 3*IQR üst sınırına kırpma (tek seferlik dev siparişler)
    q1 = h.groupby("StockCode")["talep"].transform(lambda s: s.quantile(0.25))
    q3 = h.groupby("StockCode")["talep"].transform(lambda s: s.quantile(0.75))
    ust = q3 + 3 * (q3 - q1)
    kirpilan = int((h["talep"] > ust).sum())
    h["talep"] = np.minimum(h["talep"], ust).round().astype(int)
    log.append({"adim": "Aykırı talep değerleri", "aciklama":
                "Ürün bazında Q3 + 3·IQR üst sınırını aşan haftalık talepler sınıra kırpıldı",
                "once": int(len(h)), "sonra": int(len(h)), "etkilenen": kirpilan})

    urunler = (df.groupby("StockCode").agg(aciklama=("Description", "first"), birim_fiyat=("Price", "median"))
               .loc[secilen].reset_index())
    urunler["urun_grubu"] = urunler["aciklama"].map(grup_bul)
    # Tedarik süresi varsayımı: grup ortalaması ± 1 hafta (ürün koduna göre sabit, tekrarlanabilir)
    sapma = urunler["StockCode"].map(lambda k: zlib.crc32(k.encode()) % 3 - 1)
    urunler["tedarik_suresi_hafta"] = (urunler["urun_grubu"].map(TEDARIK_SURESI_HAFTA) + sapma).clip(lower=1)
    return h, urunler


def tl_fiyat(gbp: float) -> float:
    """£ fiyatı TL'ye çevirip mağaza fiyatına yuvarlar (ör. 41,90 / 129,90 / 1.249,90)."""
    p = gbp * FIYAT_CARPANI
    adim = 1 if p < 100 else 10 if p < 1000 else 50
    return round(np.ceil(p / adim) * adim - 0.10, 2)


def yerellestir(h: pd.DataFrame, urunler: pd.DataFrame, log: list):
    """Veriyi Türkiye pazarına uyarlar. Satış adetleri değişmez; model sonuçları bu adımdan etkilenmez."""
    once = (h["hafta"].min(), h["hafta"].max())
    h = h.assign(hafta=h["hafta"] + pd.Timedelta(weeks=TARIH_KAYDIRMA_HAFTA))
    adlar = pd.read_csv(URUN_ADLARI_CSV, sep=";", dtype=str).set_index("kod")["ad"]
    urunler = urunler.assign(
        aciklama_orijinal=urunler["aciklama"],
        aciklama=urunler["StockCode"].map(adlar).fillna(urunler["aciklama"].str.title()),
        birim_fiyat_gbp=urunler["birim_fiyat"],
        birim_fiyat=urunler["birim_fiyat"].map(tl_fiyat))
    log.append({"adim": "Yerelleştirme", "aciklama":
                f"Tarihler {TARIH_KAYDIRMA_HAFTA} hafta ileri kaydırıldı, ürün adları Türkçeleştirildi, "
                f"fiyatlar £ × {FIYAT_CARPANI} ile TL'ye çevrildi (satış adetleri değişmedi)",
                "once": int(len(urunler)), "sonra": int(len(urunler)), "etkilenen": int(len(urunler))})
    bilgi = {"kaynak": "UCI Online Retail II", "tarih_kaydirma_hafta": TARIH_KAYDIRMA_HAFTA,
             "fiyat_carpani": FIYAT_CARPANI, "para_birimi": "TRY",
             "orijinal_donem": [f"{once[0]:%Y-%m-%d}", f"{once[1]:%Y-%m-%d}"],
             "uyarlanmis_donem": [f"{h['hafta'].min():%Y-%m-%d}", f"{h['hafta'].max() + pd.Timedelta(days=6):%Y-%m-%d}"],
             "cevrilen_urun_adi": int(urunler["StockCode"].isin(adlar.index).sum())}
    return h, urunler, bilgi


def ozellik_uret(h: pd.DataFrame, urunler: pd.DataFrame) -> pd.DataFrame:
    h = h.merge(urunler[["StockCode", "urun_grubu", "tedarik_suresi_hafta", "birim_fiyat"]], on="StockCode")
    h = h.sort_values(["StockCode", "hafta"]).reset_index(drop=True)
    g = h.groupby("StockCode")["talep"]
    h["onceki_hafta"] = g.shift(1)
    for p in (4, 8, 12):
        h[f"ort_{p}h"] = g.transform(lambda s, p=p: s.rolling(p).mean())
    h["std_8h"] = g.transform(lambda s: s.rolling(8).std())
    h["satis_sikligi_12h"] = g.transform(lambda s: (s > 0).rolling(12).mean())
    h["trend"] = (h["ort_4h"] + 1) / (h["ort_12h"] + 1)

    # Hedef: önümüzdeki (tedarik süresi + gözden geçirme) haftalık toplam talep = stok ihtiyacı
    ufuk = h["tedarik_suresi_hafta"] + GOZDEN_GECIRME_HAFTA
    max_ufuk = int(ufuk.max())
    gelecek = {k: g.shift(-k) for k in range(1, max_ufuk + 1)}
    gecmis_yil = {k: g.shift(52 - k) for k in range(1, max_ufuk + 1)}
    hedef = np.zeros(len(h))
    gy = np.zeros(len(h))
    for k in range(1, max_ufuk + 1):
        aktif = (ufuk >= k).to_numpy()
        hedef = hedef + np.where(aktif, gelecek[k].to_numpy(dtype=float), 0)
        gy = gy + np.where(aktif, gecmis_yil[k].to_numpy(dtype=float), 0)
    h["gecen_yil_ayni_donem"] = gy / ufuk  # geçen yıl aynı dönemin haftalık ortalaması
    h["gecen_yil_var"] = h["gecen_yil_ayni_donem"].notna().astype(int)
    h["gecen_yil_ayni_donem"] = h["gecen_yil_ayni_donem"].fillna(h["ort_12h"])
    h["stok_ihtiyaci"] = hedef  # gelecekte veri yoksa NaN kalır

    hf = h["hafta"].dt.isocalendar().week.astype(int)
    h["hafta_sin"] = np.sin(2 * np.pi * hf / 52)
    h["hafta_cos"] = np.cos(2 * np.pi * hf / 52)
    h["ay"] = h["hafta"].dt.month
    return h


def stok_simulasyonu(h: pd.DataFrame, urunler: pd.DataFrame) -> pd.DataFrame:
    """Haftalık gözden geçirme + hedef stok (order-up-to) politikasıyla stok seviyesi simülasyonu.
    Veri setinde stok seviyesi olmadığı için stok devir hızı bu simülasyondan hesaplanır."""
    tablo = h.pivot(index="StockCode", columns="hafta", values="talep").loc[urunler["StockCode"]]
    D = tablo.to_numpy(dtype=float)
    ort4 = h.pivot(index="StockCode", columns="hafta", values="ort_4h").loc[tablo.index].to_numpy()
    std8 = h.pivot(index="StockCode", columns="hafta", values="std_8h").loc[tablo.index].to_numpy()
    LT = urunler.set_index("StockCode").loc[tablo.index, "tedarik_suresi_hafta"].to_numpy(dtype=int)
    P, W = D.shape
    bas = GECMIS_PENCERE
    S = ort4 * (LT[:, None] + 1) + SERVIS_SEVIYESI_Z * std8 * np.sqrt(LT[:, None] + 1)
    stok = S[:, bas].copy()
    gelecek_teslim = np.zeros((P, W + LT.max() + 1))
    yolda = np.zeros(P)
    satilan = np.zeros(P); talep_top = np.zeros(P); stok_top = np.zeros(P)
    satir = np.arange(P)
    for w in range(bas, W):
        stok += gelecek_teslim[:, w]; yolda -= gelecek_teslim[:, w]
        satis = np.minimum(stok, D[:, w])
        stok -= satis
        satilan += satis; talep_top += D[:, w]; stok_top += stok
        siparis = np.maximum(0, S[:, w] - stok - yolda)
        gelecek_teslim[satir, w + LT] += siparis; yolda += siparis
    hafta_say = W - bas
    ort_stok = stok_top / hafta_say
    sonuc = pd.DataFrame({
        "StockCode": tablo.index,
        "ort_haftalik_talep": D[:, bas:].mean(axis=1),
        "talep_degiskenligi": D[:, bas:].std(axis=1) / (D[:, bas:].mean(axis=1) + 1e-9),
        "ortalama_stok": ort_stok,
        "stok_devir_hizi": (satilan / hafta_say * 52) / np.maximum(ort_stok, 1e-9),
        "karsilama_orani": satilan / np.maximum(talep_top, 1e-9),
    })
    sonuc["stokta_kalma_gun"] = 365 / sonuc["stok_devir_hizi"]
    sonuc["son_stok"] = np.round(stok)       # simülasyon sonundaki eldeki stok (demo için)
    sonuc["yoldaki_siparis"] = np.round(yolda)
    return urunler.merge(sonuc, on="StockCode")


def calistir():
    ham = oku()
    temiz, log = temizle(ham)
    haftalik, urunler = haftalik_talep(temiz, log)
    haftalik, urunler, yerel = yerellestir(haftalik, urunler, log)
    veri = ozellik_uret(haftalik, urunler)
    urunler = stok_simulasyonu(veri, urunler)

    n = len(veri)
    model_verisi = veri.dropna(subset=["ort_12h", "std_8h", "onceki_hafta", "stok_ihtiyaci"]).reset_index(drop=True)
    log.append({"adim": "Yetersiz geçmiş / gelecek", "aciklama":
                f"İlk {GECMIS_PENCERE} hafta (geçmiş ortalaması yok) ve son haftalar (hedef hesaplanamaz) modelden çıkarıldı",
                "once": n, "sonra": int(len(model_verisi)), "etkilenen": int(n - len(model_verisi))})

    ISLENMIS.mkdir(parents=True, exist_ok=True)
    haftalik.to_pickle(HAFTALIK_PKL)
    # Her ürünün en son haftasındaki özellikler: demo/API'de "bugünkü durum" olarak kullanılır
    veri.groupby("StockCode").tail(1).reset_index(drop=True).to_pickle(SON_DURUM_PKL)
    model_verisi.to_pickle(OZELLIK_PKL)
    urunler.to_pickle(URUN_PKL)
    ozet = {"ham_satir": int(len(ham)), "temiz_satir": int(len(temiz)), "urun_sayisi": int(len(urunler)),
            "hafta_sayisi": int(haftalik["hafta"].nunique()), "model_satiri": int(len(model_verisi)),
            "adimlar": log, "yerellestirme": yerel}
    TEMIZLIK_JSON.write_text(json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")
    for a in log:
        print(f"- {a['adim']}: {a['etkilenen']:,} satır/kayıt etkilendi")
    print(f"Model verisi: {len(model_verisi):,} satır, {len(urunler)} ürün")
    print(urunler["urun_grubu"].value_counts())


if __name__ == "__main__":
    calistir()
