"""Aşama 6: Stok ihtiyacı tahmin API'si (FastAPI) + web arayüzü.

Çalıştırma:  python -m uvicorn Asama6_API.main:app --reload
Arayüz:      http://127.0.0.1:8000      API dokümantasyonu: http://127.0.0.1:8000/docs
"""
import json
import sys
from datetime import date
from pathlib import Path
from typing import Literal, Optional

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
from config import (ASAMA7, EDA_GRAFIK, EDA_JSON, GOZDEN_GECIRME_HAFTA, HAFTALIK_PKL,  # noqa: E402
                    HAM_OZET_JSON, METRIK_JSON, MODEL_DOSYA, MODEL_GRAFIK, SON_DURUM_PKL,
                    TEDARIK_SURESI_HAFTA, TEMIZLIK_JSON, URUN_PKL)
import modeller  # Aşama 4: kayıtlı modeldeki sınıflar (HizModeli vb.) için  # noqa: E402,F401

PAKET = joblib.load(MODEL_DOSYA)
MODEL, OZELLIKLER = PAKET["model"], PAKET["ozellikler"]
URUNLER = pd.read_pickle(URUN_PKL).set_index("StockCode")
SON = pd.read_pickle(SON_DURUM_PKL).set_index("StockCode")
HAFTALIK = pd.read_pickle(HAFTALIK_PKL)
GRUP_VARSAYILAN = SON.groupby("urun_grubu").agg(
    sıklık=("satis_sikligi_12h", "median"), fiyat=("birim_fiyat", "median"))
GRUP_CV = URUNLER.groupby("urun_grubu")["talep_degiskenligi"].median()
Z = {"0.90": 1.28, "0.95": 1.65, "0.99": 2.33}


def rapor(yol):
    return json.loads(yol.read_text(encoding="utf-8"))


app = FastAPI(title="Stok ve Envanter İhtiyacı Tahmini API",
              description="Mevcut stok ve satış hızına göre sipariş edilmesi gereken miktarı döndürür.",
              version="1.0")


# ------------------------------------------------------------------ şemalar
class TahminIstegi(BaseModel):
    urun_kodu: Optional[str] = Field(None, description="Veri setindeki ürün kodu. Verilirse ürünün geçmiş satış özellikleri kullanılır.")
    urun_grubu: Optional[str] = Field(None, description="Ürün kodu yoksa zorunlu.", examples=["Mutfak & Sofra"])
    mevcut_stok: float = Field(..., ge=0, description="Eldeki stok (adet)", examples=[300])
    haftalik_satis_hizi: Optional[float] = Field(None, ge=0, description="Haftalık ortalama satış (adet). Ürün kodu yoksa zorunlu.", examples=[120])
    tedarik_suresi_hafta: Optional[int] = Field(None, ge=1, le=12, description="Siparişin gelme süresi (hafta)")
    yoldaki_siparis: float = Field(0, ge=0, description="Verilmiş ama henüz gelmemiş sipariş (adet)")
    satis_std: Optional[float] = Field(None, ge=0, description="Haftalık satışın standart sapması (bilinmiyorsa tahmin edilir)")
    gecen_yil_haftalik: Optional[float] = Field(None, ge=0, description="Geçen yıl aynı dönemin haftalık ortalama satışı")
    birim_fiyat: Optional[float] = Field(None, gt=0, description="Birim fiyat (£)")
    servis_seviyesi: Literal["0.90", "0.95", "0.99"] = Field("0.95", description="Stoksuz kalmama olasılığı hedefi")
    tarih: Optional[date] = Field(None, description="Tahmin tarihi (varsayılan: bugün). Mevsimsellik için kullanılır.")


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
    aciklama: str


# ------------------------------------------------------------------ hesaplama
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
            raise HTTPException(422, "Ürün kodu verilmediğinde urun_grubu ve haftalik_satis_hizi zorunludur.")
        if ist.urun_grubu not in TEDARIK_SURESI_HAFTA:
            raise HTTPException(422, f"Geçersiz ürün grubu. Seçenekler: {list(TEDARIK_SURESI_HAFTA)}")
        g, hiz = ist.urun_grubu, ist.haftalik_satis_hizi
        s = pd.Series({
            "onceki_hafta": hiz, "ort_4h": hiz, "ort_8h": hiz, "ort_12h": hiz,
            "std_8h": ist.satis_std if ist.satis_std is not None else hiz * GRUP_CV[g],
            "gecen_yil_ayni_donem": ist.gecen_yil_haftalik if ist.gecen_yil_haftalik is not None else hiz,
            "gecen_yil_var": int(ist.gecen_yil_haftalik is not None),
            "birim_fiyat": ist.birim_fiyat or GRUP_VARSAYILAN.loc[g, "fiyat"],
            "satis_sikligi_12h": GRUP_VARSAYILAN.loc[g, "sıklık"] if hiz > 0 else 0, "trend": 1.0,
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
    haftalik = ihtiyac / ufuk
    guvenlik = Z[ist.servis_seviyesi] * float(r["std_8h"]) * np.sqrt(ufuk)
    hedef = ihtiyac + guvenlik
    eldeki = ist.mevcut_stok + ist.yoldaki_siparis
    siparis = int(np.ceil(max(0.0, hedef - eldeki)))
    gun = round(ist.mevcut_stok / (haftalik / 7), 1) if haftalik > 0 else None
    tedarik_ihtiyaci = haftalik * r["tedarik_suresi_hafta"]
    if eldeki < tedarik_ihtiyaci:
        durum = "ACİL SİPARİŞ"
        aciklama = (f"Eldeki ve yoldaki stok ({eldeki:.0f}), tedarik süresi boyunca beklenen talebi "
                    f"({tedarik_ihtiyaci:.0f}) karşılamıyor. Sipariş hemen verilmeli; yine de gelene kadar stok bitebilir.")
    elif siparis > 0:
        durum = "SİPARİŞ VER"
        aciklama = f"Hedef stok seviyesine ({hedef:.0f}) ulaşmak için {siparis} adet sipariş önerilir."
    else:
        durum = "STOK YETERLİ"
        aciklama = f"Mevcut stok, önümüzdeki {ufuk} haftalık ihtiyacı ve güvenlik stoğunu karşılıyor."
    return TahminYaniti(
        model=PAKET["model_adi"], urun=bilgi, ufuk_hafta=ufuk, tahmini_haftalik_talep=round(haftalik, 1),
        stok_ihtiyaci=round(ihtiyac, 1), guvenlik_stogu=round(guvenlik, 1), hedef_stok=round(hedef, 1),
        eldeki_ve_yoldaki=eldeki, siparis_miktari=siparis,
        tahmini_siparis_tutari=round(siparis * float(r["birim_fiyat"]), 2), stok_yetme_suresi_gun=gun,
        durum=durum, aciklama=aciklama)


# ------------------------------------------------------------------ uç noktalar
@app.get("/", include_in_schema=False)
def ana_sayfa():
    return FileResponse(ASAMA7 / "index.html")  # Aşama 7: web arayüzü


@app.get("/grafik/{ad}", include_in_schema=False)
def grafik(ad: str):
    for klasor in (EDA_GRAFIK, MODEL_GRAFIK):  # Aşama 3 ve Aşama 5 grafikleri
        yol = klasor / Path(ad).name
        if yol.suffix == ".png" and yol.exists():
            return FileResponse(yol)
    raise HTTPException(404, "Grafik bulunamadı")


@app.post("/api/tahmin", response_model=TahminYaniti, summary="Sipariş miktarı tahmini")
def tahmin(ist: TahminIstegi):
    return tahmin_et(ist)


@app.get("/api/ozet", summary="Proje özeti: veri, temizlik, EDA ve model sonuçları")
def ozet():
    return {"ham": rapor(HAM_OZET_JSON), "temizlik": rapor(TEMIZLIK_JSON), "eda": rapor(EDA_JSON),
            "modeller": rapor(METRIK_JSON), "gruplar": list(TEDARIK_SURESI_HAFTA),
            "tedarik_varsayimi": TEDARIK_SURESI_HAFTA}


@app.get("/api/urunler", summary="Ürün arama")
def urunler(q: str = "", limit: int = Query(30, le=600)):
    u = URUNLER.reset_index()
    if q:
        m = u["StockCode"].str.contains(q, case=False) | u["aciklama"].str.contains(q, case=False, regex=False)
        u = u[m]
    u = u.sort_values("ciro", ascending=False).head(limit)
    return u[["StockCode", "aciklama", "urun_grubu", "abc_sinifi"]].to_dict(orient="records")


@app.get("/api/urun/{kod}", summary="Ürünün güncel durumu ve satış geçmişi")
def urun(kod: str):
    if kod not in URUNLER.index:
        raise HTTPException(404, "Ürün bulunamadı")
    u, s = URUNLER.loc[kod], SON.loc[kod]
    gecmis = HAFTALIK[HAFTALIK["StockCode"] == kod].tail(52)
    return {"kod": kod, "aciklama": u["aciklama"], "grup": u["urun_grubu"], "abc": u["abc_sinifi"],
            "birim_fiyat": round(float(u["birim_fiyat"]), 2), "tedarik_suresi_hafta": int(u["tedarik_suresi_hafta"]),
            "mevcut_stok": float(u["son_stok"]), "yoldaki_siparis": float(u["yoldaki_siparis"]),
            "haftalik_satis_hizi": round(float(s["ort_4h"]), 1), "satis_std": round(float(s["std_8h"]), 1),
            "stok_devir_hizi": round(float(u["stok_devir_hizi"]), 2),
            "gecmis": {"hafta": gecmis["hafta"].dt.strftime("%Y-%m-%d").tolist(), "talep": gecmis["talep"].tolist()}}


@app.get("/api/siparis-listesi", summary="Tüm ürünler için sipariş önerisi (simüle edilmiş güncel stokla)")
def siparis_listesi(servis_seviyesi: Literal["0.90", "0.95", "0.99"] = "0.95", limit: int = Query(50, le=600)):
    satirlar = []
    for kod, u in URUNLER.iterrows():
        y = tahmin_et(TahminIstegi(urun_kodu=kod, mevcut_stok=u["son_stok"], yoldaki_siparis=u["yoldaki_siparis"],
                                   servis_seviyesi=servis_seviyesi, tarih=SON.loc[kod, "hafta"].date()))
        satirlar.append({"kod": kod, "aciklama": u["aciklama"], "grup": u["urun_grubu"], "abc": u["abc_sinifi"],
                         "mevcut_stok": y.eldeki_ve_yoldaki, "hedef_stok": y.hedef_stok,
                         "siparis_miktari": y.siparis_miktari, "tutar": y.tahmini_siparis_tutari, "durum": y.durum})
    df = pd.DataFrame(satirlar)
    oncelik = {"ACİL SİPARİŞ": 0, "SİPARİŞ VER": 1, "STOK YETERLİ": 2}
    df = df.assign(o=df["durum"].map(oncelik)).sort_values(["o", "tutar"], ascending=[True, False]).drop(columns="o")
    return {"ozet": df["durum"].value_counts().to_dict(), "toplam_tutar": round(float(df["tutar"].sum()), 2),
            "liste": df.head(limit).to_dict(orient="records")}
