"""Aşama 1: Online Retail II veri setini indirir, okur, hızlı okunur formata çevirir ve ham verinin özetini çıkarır.

Kaynak: UCI Machine Learning Repository - Online Retail II (Chen, 2019)
https://archive.ics.uci.edu/dataset/502/online+retail+ii

Çalıştırma: python Asama1_Veri_Yukleme/veri_yukle.py
"""
import io
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import HAM_OZET_JSON, HAM_PKL, HAM_XLSX, VERI_SETI, VERI_URL  # noqa: E402


def indir():
    if HAM_XLSX.exists():
        return
    VERI_SETI.mkdir(parents=True, exist_ok=True)
    print("Veri seti indiriliyor (~45 MB)...")
    with urllib.request.urlopen(VERI_URL) as yanit:
        zipfile.ZipFile(io.BytesIO(yanit.read())).extractall(VERI_SETI)


def oku() -> pd.DataFrame:
    if HAM_PKL.exists():
        return pd.read_pickle(HAM_PKL)
    indir()
    print("Excel okunuyor (iki sayfa, ~1 milyon satır, 1-2 dk sürebilir)...")
    sayfalar = pd.read_excel(HAM_XLSX, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
    df = pd.concat(sayfalar.values(), ignore_index=True)
    df = df.rename(columns={"Customer ID": "CustomerID"})
    HAM_PKL.parent.mkdir(parents=True, exist_ok=True)
    df.to_pickle(HAM_PKL)
    return df


def ozet(df: pd.DataFrame) -> dict:
    return {
        "satir_sayisi": int(len(df)),
        "sutunlar": list(df.columns),
        "tarih_araligi": [str(df["InvoiceDate"].min()), str(df["InvoiceDate"].max())],
        "farkli_urun": int(df["StockCode"].nunique()),
        "farkli_fatura": int(df["Invoice"].nunique()),
        "ulke_sayisi": int(df["Country"].nunique()),
        "eksik_degerler": {k: int(v) for k, v in df.isna().sum().items()},
        "tekrar_eden_satir": int(df.duplicated().sum()),
        "negatif_miktar": int((df["Quantity"] <= 0).sum()),
        "sifir_veya_negatif_fiyat": int((df["Price"] <= 0).sum()),
        "iptal_faturasi": int(df["Invoice"].str.startswith("C").sum()),
    }


def calistir():
    o = ozet(oku())
    HAM_OZET_JSON.write_text(json.dumps(o, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(o, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    calistir()
