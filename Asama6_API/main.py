"""Aşama 6: Rafta API'si (FastAPI). Stok ihtiyacı tahmini ve sipariş planlama servisi.

Çalıştırma:  python -m uvicorn Asama6_API.main:app --reload
Arayüz:      http://127.0.0.1:8000      API dokümantasyonu: http://127.0.0.1:8000/docs
"""
import json
import sys
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Literal, Optional

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
from config import (ASAMA4, ASAMA7, ASAMA8, EDA_GRAFIK, EDA_JSON, GOZDEN_GECIRME_HAFTA,  # noqa: E402
                    HAFTALIK_PKL, HAM_OZET_JSON, METRIK_JSON, MODEL_DOSYA, MODEL_GRAFIK,
                    SON_DURUM_PKL, TEDARIK_SURESI_HAFTA, TEMEL_JSON, TEMIZLIK_JSON, URUN_PKL)
import modeller  # Aşama 4: kayıtlı modeldeki sınıflar (HizModeli vb.) için  # noqa: E402,F401

# ------------------------------------------------------------------ yükleme
PAKET = joblib.load(MODEL_DOSYA)
MODEL, OZELLIKLER = PAKET["model"], PAKET["ozellikler"]
URUNLER = pd.read_pickle(URUN_PKL).set_index("StockCode")
SON = pd.read_pickle(SON_DURUM_PKL).set_index("StockCode").loc[URUNLER.index]
HAFTALIK = pd.read_pickle(HAFTALIK_PKL)
GRUP_VARSAYILAN = SON.groupby("urun_grubu").agg(
    siklik=("satis_sikligi_12h", "median"), fiyat=("birim_fiyat", "median"))
GRUP_CV = URUNLER.groupby("urun_grubu")["talep_degiskenligi"].median()
SON_VERI_HAFTASI = HAFTALIK["hafta"].max()
Z = {"0.90": 1.28, "0.95": 1.65, "0.99": 2.33}
DURUM_ETIKET = {"acil": "ACİL SİPARİŞ", "siparis": "SİPARİŞ VER", "yeterli": "STOK YETERLİ"}
Servis = Literal["0.90", "0.95", "0.99"]


TR_HARF = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def sadelestir(metin) -> str:
    """Aramada Türkçe büyük/küçük harf ve şapkalı harf farkını yok sayar: 'IŞIK', 'ışık', 'isik' aynı sonucu verir."""
    s = str(metin).replace("İ", "i").replace("I", "ı").lower().replace("i̇", "i")
    return s.translate(TR_HARF)


# Arama metni: ürün kodu + Türkçe ad + orijinal ad + kategori
ARAMA_METNI = (URUNLER.index.to_series() + " " + URUNLER["aciklama"] + " " +
               URUNLER.get("aciklama_orijinal", URUNLER["aciklama"]) + " " + URUNLER["urun_grubu"]).map(sadelestir)


def rapor(yol):
    return json.loads(yol.read_text(encoding="utf-8"))


app = FastAPI(
    title="Rafta API",
    description="Rafta: akıllı stok ve sipariş planlama. Geçmiş satış hızı, mevsimsellik ve tedarik süresine göre "
                "ürün bazında stok ihtiyacını tahmin eder ve sipariş edilmesi gereken miktarı döndürür.",
    version="2.0")
app.mount("/static", StaticFiles(directory=ASAMA8 / "static"), name="static")


# ------------------------------------------------------------------ şemalar
class TahminIstegi(BaseModel):
    urun_kodu: Optional[str] = Field(None, description="Katalogdaki ürün kodu. Verilirse ürünün geçmiş satış özellikleri kullanılır.")
    urun_grubu: Optional[str] = Field(None, description="Ürün kodu yoksa zorunlu.", examples=["Mutfak & Sofra"])
    mevcut_stok: float = Field(..., ge=0, description="Eldeki stok (adet)", examples=[300])
    haftalik_satis_hizi: Optional[float] = Field(None, ge=0, description="Haftalık ortalama satış (adet). Ürün kodu yoksa zorunlu.", examples=[120])
    tedarik_suresi_hafta: Optional[int] = Field(None, ge=1, le=12, description="Siparişin gelme süresi (hafta)")
    yoldaki_siparis: float = Field(0, ge=0, description="Verilmiş ama henüz gelmemiş sipariş (adet)")
    satis_std: Optional[float] = Field(None, ge=0, description="Haftalık satışın standart sapması (bilinmiyorsa tahmin edilir)")
    gecen_yil_haftalik: Optional[float] = Field(None, ge=0, description="Geçen yıl aynı dönemin haftalık ortalama satışı")
    birim_fiyat: Optional[float] = Field(None, gt=0, description="Birim fiyat (₺)")
    servis_seviyesi: Servis = Field("0.95", description="Stoksuz kalmama olasılığı hedefi")
    tarih: Optional[date] = Field(None, description="Planlama tarihi (varsayılan: bugün). Mevsimsellik için kullanılır.")


class TahminYaniti(BaseModel):
    model: str
    urun: dict
    ufuk_hafta: int
    tahmini_haftalik_talep: float
    stok_ihtiyaci: float
    guvenlik_stogu: float
    hedef_stok: float
    eldeki_ve_yoldaki: float
    siparis_miktari: int
    tahmini_siparis_tutari: Optional[float]
    stok_yetme_suresi_gun: Optional[float]
    durum: str
    durum_kodu: str
    aciklama: str
    etkenler: list[dict]


# ------------------------------------------------------------------ hesaplama
def karar(ihtiyac, std, ufuk, tedarik, eldeki, mevcut, servis):
    """Vektörel sipariş kararı: tek ürün için de, tüm katalog için de aynı formül kullanılır."""
    haftalik = ihtiyac / ufuk
    guvenlik = Z[servis] * std * np.sqrt(ufuk)
    hedef = ihtiyac + guvenlik
    siparis = np.ceil(np.maximum(0.0, hedef - eldeki))
    gun = np.where(haftalik > 0, mevcut / np.maximum(haftalik, 1e-9) * 7, np.nan)
    durum = np.where(eldeki < haftalik * tedarik, "acil", np.where(siparis > 0, "siparis", "yeterli"))
    return haftalik, guvenlik, hedef, siparis, gun, durum


def etkenler(r: pd.Series) -> list[dict]:
    """Tahmini etkileyen başlıca faktörleri sade cümlelerle açıklar."""
    e = []
    if r["ort_12h"] > 0:
        trend = r["ort_4h"] / r["ort_12h"] - 1
        if abs(trend) >= 0.1:
            e.append({"tip": "yukari" if trend > 0 else "asagi", "baslik": "Son haftaların eğilimi",
                      "metin": f"Son 4 haftanın satışı, 12 haftalık ortalamadan %{abs(trend) * 100:.0f} "
                               f"{'yüksek' if trend > 0 else 'düşük'}."})
        else:
            e.append({"tip": "notr", "baslik": "Son haftaların eğilimi", "metin": "Satışlar son 12 haftada dengeli seyrediyor."})
    if r.get("gecen_yil_var", 0) and r["ort_12h"] > 0:
        mevsim = r["gecen_yil_ayni_donem"] / r["ort_12h"] - 1
        if abs(mevsim) >= 0.1:
            e.append({"tip": "yukari" if mevsim > 0 else "asagi", "baslik": "Mevsimsellik",
                      "metin": f"Geçen yıl aynı dönemde satışlar ortalamanın %{abs(mevsim) * 100:.0f} "
                               f"{'üzerindeydi' if mevsim > 0 else 'altındaydı'}."})
    if r["ort_8h"] > 0:
        cv = r["std_8h"] / r["ort_8h"]
        e.append({"tip": "uyari" if cv > 0.8 else "notr", "baslik": "Talep belirsizliği",
                  "metin": ("Satışlar haftadan haftaya çok dalgalı; güvenlik stoğu bu yüzden yüksek." if cv > 0.8
                            else "Satışlar görece düzenli; güvenlik stoğu ılımlı.")})
    e.append({"tip": "notr", "baslik": "Tedarik süresi",
              "metin": f"Sipariş {int(r['tedarik_suresi_hafta'])} haftada geliyor; plan {int(r['tedarik_suresi_hafta']) + GOZDEN_GECIRME_HAFTA} haftalık ihtiyaca göre yapıldı."})
    return e


def ozellik_satiri(ist: TahminIstegi) -> tuple[pd.DataFrame, dict]:
    tarih = pd.Timestamp(ist.tarih or date.today())
    if ist.urun_kodu:
        if ist.urun_kodu not in SON.index:
            raise HTTPException(404, f"Ürün bulunamadı: {ist.urun_kodu}")
        s = SON.loc[ist.urun_kodu].copy()
        if ist.haftalik_satis_hizi is not None:  # kullanıcı güncel satış hızını girdiyse geçmişi ona göre ölçekle
            oran = ist.haftalik_satis_hizi / max(s["ort_4h"], 1e-9)
            for c in ["onceki_hafta", "ort_4h", "ort_8h", "ort_12h", "std_8h", "gecen_yil_ayni_donem"]:
                s[c] = s[c] * oran if s["ort_4h"] > 0 else ist.haftalik_satis_hizi
        bilgi = {"kod": ist.urun_kodu, "aciklama": URUNLER.loc[ist.urun_kodu, "aciklama"], "grup": s["urun_grubu"]}
    else:
        if not ist.urun_grubu or ist.haftalik_satis_hizi is None:
            raise HTTPException(422, "Ürün kodu verilmediğinde ürün grubu ve haftalık satış hızı zorunludur.")
        if ist.urun_grubu not in TEDARIK_SURESI_HAFTA:
            raise HTTPException(422, f"Geçersiz ürün grubu. Seçenekler: {list(TEDARIK_SURESI_HAFTA)}")
        g, hiz = ist.urun_grubu, ist.haftalik_satis_hizi
        s = pd.Series({
            "onceki_hafta": hiz, "ort_4h": hiz, "ort_8h": hiz, "ort_12h": hiz,
            "std_8h": ist.satis_std if ist.satis_std is not None else hiz * GRUP_CV[g],
            "gecen_yil_ayni_donem": ist.gecen_yil_haftalik if ist.gecen_yil_haftalik is not None else hiz,
            "gecen_yil_var": int(ist.gecen_yil_haftalik is not None),
            "birim_fiyat": ist.birim_fiyat or GRUP_VARSAYILAN.loc[g, "fiyat"],
            "satis_sikligi_12h": GRUP_VARSAYILAN.loc[g, "siklik"] if hiz > 0 else 0, "trend": 1.0,
            "tedarik_suresi_hafta": TEDARIK_SURESI_HAFTA[g], "urun_grubu": g})
        bilgi = {"kod": None, "aciklama": "Manuel giriş", "grup": g}
    if ist.tedarik_suresi_hafta:
        s["tedarik_suresi_hafta"] = ist.tedarik_suresi_hafta
    if ist.satis_std is not None:
        s["std_8h"] = ist.satis_std
    if ist.birim_fiyat:
        s["birim_fiyat"] = ist.birim_fiyat
    hafta = tarih.isocalendar().week
    s["hafta_sin"], s["hafta_cos"] = np.sin(2 * np.pi * hafta / 52), np.cos(2 * np.pi * hafta / 52)
    return pd.DataFrame([s])[OZELLIKLER], bilgi


def tahmin_et(ist: TahminIstegi) -> TahminYaniti:
    X, bilgi = ozellik_satiri(ist)
    r = X.iloc[0]
    ufuk = int(r["tedarik_suresi_hafta"] + GOZDEN_GECIRME_HAFTA)
    ihtiyac = float(MODEL.predict(X)[0])
    eldeki = ist.mevcut_stok + ist.yoldaki_siparis
    haftalik, guvenlik, hedef, siparis, gun, durum = (
        np.asarray(v).item() for v in karar(ihtiyac, float(r["std_8h"]), ufuk, float(r["tedarik_suresi_hafta"]),
                                            eldeki, ist.mevcut_stok, ist.servis_seviyesi))
    tedarik_ihtiyaci = haftalik * r["tedarik_suresi_hafta"]
    aciklama = {
        "acil": f"Eldeki ve yoldaki stok ({eldeki:.0f}), sipariş gelene kadar beklenen satışı ({tedarik_ihtiyaci:.0f}) "
                f"karşılamıyor. Sipariş hemen verilmeli; gelene kadar stok tükenebilir.",
        "siparis": f"Hedef stok seviyesine ({hedef:.0f}) ulaşmak için {int(siparis)} adet sipariş önerilir.",
        "yeterli": f"Mevcut stok önümüzdeki {ufuk} haftalık ihtiyacı ve güvenlik stoğunu karşılıyor.",
    }[durum]
    return TahminYaniti(
        model=PAKET["model_adi"], urun=bilgi, ufuk_hafta=ufuk, tahmini_haftalik_talep=round(haftalik, 1),
        stok_ihtiyaci=round(ihtiyac, 1), guvenlik_stogu=round(guvenlik, 1), hedef_stok=round(hedef, 1),
        eldeki_ve_yoldaki=eldeki, siparis_miktari=int(siparis),
        tahmini_siparis_tutari=round(siparis * float(r["birim_fiyat"]), 2),
        stok_yetme_suresi_gun=None if np.isnan(gun) else round(gun, 1),
        durum=DURUM_ETIKET[durum], durum_kodu=durum, aciklama=aciklama, etkenler=etkenler(r))


@lru_cache(maxsize=3)
def plan(servis: str) -> pd.DataFrame:
    """Tüm katalog için tek seferde (vektörel) sipariş planı. Güncel stok, stok simülasyonunun son haftasından gelir."""
    X = SON[OZELLIKLER]
    ufuk = (X["tedarik_suresi_hafta"] + GOZDEN_GECIRME_HAFTA).to_numpy(float)
    ihtiyac = MODEL.predict(X)
    mevcut = URUNLER["son_stok"].to_numpy(float)
    eldeki = mevcut + URUNLER["yoldaki_siparis"].to_numpy(float)
    haftalik, guvenlik, hedef, siparis, gun, durum = karar(
        ihtiyac, X["std_8h"].to_numpy(float), ufuk, X["tedarik_suresi_hafta"].to_numpy(float), eldeki, mevcut, servis)
    df = pd.DataFrame({
        "kod": URUNLER.index, "aciklama": URUNLER["aciklama"].to_numpy(), "grup": URUNLER["urun_grubu"].to_numpy(),
        "abc": URUNLER["abc_sinifi"].to_numpy(), "fiyat": URUNLER["birim_fiyat"].round(2).to_numpy(),
        "tedarik": X["tedarik_suresi_hafta"].astype(int).to_numpy(), "mevcut_stok": mevcut, "yoldaki": eldeki - mevcut,
        "haftalik_talep": np.round(haftalik, 1), "stok_ihtiyaci": np.round(ihtiyac, 1),
        "guvenlik_stogu": np.round(guvenlik, 1), "hedef_stok": np.round(hedef, 1),
        "siparis": siparis.astype(int), "tutar": np.round(siparis * URUNLER["birim_fiyat"].to_numpy(), 2),
        "yetme_gun": np.round(gun, 1), "durum": durum,
        "devir_hizi": URUNLER["stok_devir_hizi"].round(2).to_numpy()})
    oncelik = df["durum"].map({"acil": 0, "siparis": 1, "yeterli": 2})
    return df.assign(_o=oncelik).sort_values(["_o", "tutar"], ascending=[True, False]).drop(columns="_o")


def kayitlar(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records", force_ascii=False))


# ------------------------------------------------------------------ sayfalar
@app.get("/", include_in_schema=False)
def ana_sayfa():
    return FileResponse(ASAMA8 / "static" / "index.html")


@app.get("/v1", include_in_schema=False)
def eski_arayuz():
    return FileResponse(ASAMA7 / "index.html")  # Aşama 7'deki ilk demo arayüzü


@app.get("/grafik/{ad}", include_in_schema=False)
def grafik(ad: str):
    for klasor in (EDA_GRAFIK, MODEL_GRAFIK, ASAMA4):
        yol = klasor / Path(ad).name
        if yol.suffix == ".png" and yol.exists():
            return FileResponse(yol)
    raise HTTPException(404, "Grafik bulunamadı")


# ------------------------------------------------------------------ API
@app.get("/api/saglik", summary="Servis durumu")
def saglik():
    return {"durum": "calisiyor", "model": PAKET["model_adi"], "urun_sayisi": int(len(URUNLER)),
            "son_veri_haftasi": f"{SON_VERI_HAFTASI:%Y-%m-%d}"}


@app.post("/api/tahmin", response_model=TahminYaniti, summary="Sipariş miktarı tahmini")
def tahmin(ist: TahminIstegi):
    return tahmin_et(ist)


@app.get("/api/panel", summary="Genel bakış paneli: özet göstergeler, satış trendi, kritik ürünler")
def panel(servis_seviyesi: Servis = "0.95"):
    p = plan(servis_seviyesi)
    say = p["durum"].value_counts()
    h = HAFTALIK.merge(URUNLER["birim_fiyat"], left_on="StockCode", right_index=True)
    trend = h.assign(ciro=h["talep"] * h["birim_fiyat"]).groupby("hafta")[["talep", "ciro"]].sum()
    grup_durum = p.pivot_table(index="grup", columns="durum", values="kod", aggfunc="count", fill_value=0)
    grup_durum = grup_durum.reindex(columns=["acil", "siparis", "yeterli"], fill_value=0)
    grup_durum = grup_durum.loc[grup_durum.sum(axis=1).sort_values(ascending=False).index]
    kritik = (p[p["durum"] != "yeterli"].assign(_o=lambda d: d["durum"].map({"acil": 0, "siparis": 1}))
              .sort_values(["_o", "yetme_gun"]).drop(columns="_o").head(6))
    return {
        "kpi": {"urun_sayisi": int(len(p)), "acil": int(say.get("acil", 0)), "siparis": int(say.get("siparis", 0)),
                "yeterli": int(say.get("yeterli", 0)), "toplam_tutar": round(float(p["tutar"].sum()), 2),
                "toplam_adet": int(p["siparis"].sum()),
                "devir_hizi": round(float(URUNLER["stok_devir_hizi"].median()), 1),
                "stokta_kalma_gun": round(float(URUNLER["stokta_kalma_gun"].median()), 1),
                "karsilama": round(float(URUNLER["karsilama_orani"].mean()) * 100, 1),
                "son_veri_haftasi": f"{SON_VERI_HAFTASI:%Y-%m-%d}"},
        "trend": {"hafta": [f"{d:%Y-%m-%d}" for d in trend.index], "adet": trend["talep"].astype(int).tolist(),
                  "ciro": trend["ciro"].round(0).tolist()},
        "grup_durum": {"grup": grup_durum.index.tolist(),
                       **{k: grup_durum[k].astype(int).tolist() for k in ["acil", "siparis", "yeterli"]}},
        "kritik": kayitlar(kritik),
        "abc": URUNLER["abc_sinifi"].value_counts().sort_index().to_dict(),
    }


@app.get("/api/siparis-plani", summary="Tüm katalog için sipariş planı")
def siparis_plani(servis_seviyesi: Servis = "0.95"):
    p = plan(servis_seviyesi)
    return {"servis_seviyesi": servis_seviyesi, "son_veri_haftasi": f"{SON_VERI_HAFTASI:%Y-%m-%d}",
            "ozet": {k: int(v) for k, v in p["durum"].value_counts().items()},
            "toplam_tutar": round(float(p["tutar"].sum()), 2), "liste": kayitlar(p)}


@app.get("/api/urunler", summary="Ürün arama (ad, kod veya kategori; Türkçe karakter duyarsız)")
def urunler(q: str = "", limit: int = Query(30, ge=1, le=600)):
    u = URUNLER.reset_index()
    if q.strip():
        kelimeler = sadelestir(q).split()
        eslesme = ARAMA_METNI.apply(lambda s: all(k in s for k in kelimeler)).to_numpy()
        u = u[eslesme]
        ad = u["aciklama"].map(sadelestir)
        # Sıralama: adı aranan kelimeyle başlayanlar, sonra adında geçenler, sonra kod/kategori eşleşmeleri
        oncelik = np.where(ad.str.startswith(kelimeler[0]), 0, np.where(ad.apply(lambda s: all(k in s for k in kelimeler)), 1, 2))
        u = u.assign(_o=oncelik).sort_values(["_o", "ciro"], ascending=[True, False])
    else:
        u = u.sort_values("ciro", ascending=False)
    return u.head(limit)[["StockCode", "aciklama", "urun_grubu", "abc_sinifi"]].to_dict(orient="records")


@app.get("/api/urun/{kod}", summary="Ürün kartı: güncel durum, satış geçmişi ve sipariş önerisi")
def urun(kod: str, servis_seviyesi: Servis = "0.95"):
    if kod not in URUNLER.index:
        raise HTTPException(404, "Ürün bulunamadı")
    u, s = URUNLER.loc[kod], SON.loc[kod]
    gecmis = HAFTALIK[HAFTALIK["StockCode"] == kod].tail(52)  # son bir yıl
    oneri = plan(servis_seviyesi).set_index("kod").loc[kod]
    grup_devir = URUNLER.loc[URUNLER["urun_grubu"] == u["urun_grubu"], "stok_devir_hizi"].median()
    return {"kod": kod, "aciklama": u["aciklama"], "grup": u["urun_grubu"], "abc": u["abc_sinifi"],
            "birim_fiyat": round(float(u["birim_fiyat"]), 2), "tedarik_suresi_hafta": int(u["tedarik_suresi_hafta"]),
            "mevcut_stok": float(u["son_stok"]), "yoldaki_siparis": float(u["yoldaki_siparis"]),
            "haftalik_satis_hizi": round(float(s["ort_4h"]), 1), "satis_std": round(float(s["std_8h"]), 1),
            "ort_12h": round(float(s["ort_12h"]), 1), "stok_devir_hizi": round(float(u["stok_devir_hizi"]), 2),
            "grup_devir_hizi": round(float(grup_devir), 2), "karsilama_orani": round(float(u["karsilama_orani"]) * 100, 1),
            "ciro": round(float(u["ciro"]), 2),
            "oneri": json.loads(oneri.to_json(force_ascii=False)), "etkenler": etkenler(s),
            "gecmis": {"hafta": gecmis["hafta"].dt.strftime("%Y-%m-%d").tolist(), "talep": gecmis["talep"].tolist()}}


@lru_cache(maxsize=1)
def _kategoriler():
    h = HAFTALIK.merge(URUNLER[["urun_grubu", "birim_fiyat"]], left_on="StockCode", right_index=True)
    h = h[h["hafta"] < SON_VERI_HAFTASI]  # son (eksik) haftayı mevsimsellikten çıkar
    aylik = h.assign(ay=h["hafta"].dt.month).groupby(["urun_grubu", "ay"])["talep"].mean().unstack(0)
    endeks = (aylik / aylik.mean()).round(3)
    ciro = h.assign(c=h["talep"] * h["birim_fiyat"]).groupby("urun_grubu")["c"].sum().round(0)
    sirali = URUNLER.sort_values("ciro", ascending=False)
    pay = (sirali["ciro"].cumsum() / sirali["ciro"].sum() * 100).to_numpy()
    eda = rapor(EDA_JSON)
    return {"istatistik": eda["grup_istatistikleri"], "korelasyon": eda["hedefle_korelasyon"],
            "mevsimsellik": {"ay": endeks.index.tolist(), **{g: endeks[g].tolist() for g in endeks.columns}},
            "ciro": ciro.sort_values(ascending=False).to_dict(),
            "pareto": {"urun_yuzde": [round((i + 1) / len(pay) * 100, 1) for i in range(0, len(pay), 6)],
                       "ciro_yuzde": [round(float(pay[i]), 1) for i in range(0, len(pay), 6)]},
            "abc": URUNLER["abc_sinifi"].value_counts().sort_index().to_dict(),
            "tedarik_varsayimi": TEDARIK_SURESI_HAFTA}


@app.get("/api/kategoriler", summary="Ürün grubu analizi: stok devir hızı, mevsimsellik, ciro, ABC")
def kategoriler():
    return _kategoriler()


@app.get("/api/model", summary="Model performansı ve değerlendirme sonuçları")
def model_bilgisi():
    return {"degerlendirme": rapor(METRIK_JSON), "temel": rapor(TEMEL_JSON), "temizlik": rapor(TEMIZLIK_JSON),
            "ham": rapor(HAM_OZET_JSON)}


# Aşama 7'deki ilk arayüzün kullandığı uç noktalar (geriye dönük uyumluluk)
@app.get("/api/ozet", include_in_schema=False)
def ozet():
    return {"ham": rapor(HAM_OZET_JSON), "temizlik": rapor(TEMIZLIK_JSON), "eda": rapor(EDA_JSON),
            "modeller": rapor(METRIK_JSON), "gruplar": list(TEDARIK_SURESI_HAFTA),
            "tedarik_varsayimi": TEDARIK_SURESI_HAFTA}


@app.get("/api/siparis-listesi", include_in_schema=False)
def siparis_listesi(servis_seviyesi: Servis = "0.95", limit: int = Query(50, le=600)):
    p = plan(servis_seviyesi)
    liste = [{"kod": r["kod"], "aciklama": r["aciklama"], "grup": r["grup"], "abc": r["abc"],
              "mevcut_stok": r["mevcut_stok"] + r["yoldaki"], "hedef_stok": r["hedef_stok"],
              "siparis_miktari": r["siparis"], "tutar": r["tutar"], "durum": DURUM_ETIKET[r["durum"]]}
             for r in kayitlar(p.head(limit))]
    return {"ozet": {DURUM_ETIKET[k]: int(v) for k, v in p["durum"].value_counts().items()},
            "toplam_tutar": round(float(p["tutar"].sum()), 2), "liste": liste}
