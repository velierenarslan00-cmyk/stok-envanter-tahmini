"""Aşama 3: İstatistik ve keşifçi veri analizi (EDA).  Çalıştırma: python Asama3_EDA/eda.py

- Ürün gruplarına göre stok devir hızı istatistikleri (ortalama, standart sapma, ...)
- ABC analizi (ciroya göre ürün sınıflandırması)
- Korelasyon ısı haritası, dağılım grafikleri, mevsimsellik
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import EDA_GRAFIK, EDA_JSON, HAFTALIK_PKL, ISTATISTIK_CSV, OZELLIK_PKL, URUN_PKL  # noqa: E402

sns.set_theme(style="whitegrid", palette="Set2")
plt.rcParams.update({"figure.dpi": 110, "savefig.bbox": "tight"})

SAYISAL = ["onceki_hafta", "ort_4h", "ort_8h", "ort_12h", "std_8h", "satis_sikligi_12h", "trend",
           "gecen_yil_ayni_donem", "tedarik_suresi_hafta", "birim_fiyat", "hafta_sin", "hafta_cos", "stok_ihtiyaci"]


def kaydet(ad):
    plt.savefig(EDA_GRAFIK / ad)
    plt.close()


def grup_istatistikleri(u: pd.DataFrame) -> pd.DataFrame:
    t = u.groupby("urun_grubu").agg(
        urun_sayisi=("StockCode", "count"),
        devir_hizi_ort=("stok_devir_hizi", "mean"),
        devir_hizi_std=("stok_devir_hizi", "std"),
        devir_hizi_min=("stok_devir_hizi", "min"),
        devir_hizi_medyan=("stok_devir_hizi", "median"),
        devir_hizi_max=("stok_devir_hizi", "max"),
        stokta_kalma_gun_ort=("stokta_kalma_gun", "mean"),
        haftalik_talep_ort=("ort_haftalik_talep", "mean"),
        haftalik_talep_std=("ort_haftalik_talep", "std"),
        talep_degiskenligi_ort=("talep_degiskenligi", "mean"),
        karsilama_orani_ort=("karsilama_orani", "mean"),
        tedarik_suresi_ort=("tedarik_suresi_hafta", "mean"),
    ).round(2).sort_values("devir_hizi_ort", ascending=False)
    return t.reset_index()


def abc_analizi(u: pd.DataFrame, h: pd.DataFrame) -> pd.DataFrame:
    ciro = h.groupby("StockCode")["talep"].sum() * u.set_index("StockCode")["birim_fiyat"]
    ciro = ciro.sort_values(ascending=False)
    pay = ciro.cumsum() / ciro.sum()
    sinif = pd.Series(np.where(pay <= 0.8, "A", np.where(pay <= 0.95, "B", "C")), index=ciro.index)
    u = u.copy()
    u["ciro"] = u["StockCode"].map(ciro)
    u["abc_sinifi"] = u["StockCode"].map(sinif)

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(np.arange(1, len(pay) + 1) / len(pay) * 100, pay.values * 100, color="#2a9d8f", lw=2)
    ax.axhline(80, ls="--", c="gray"); ax.axhline(95, ls="--", c="gray")
    ax.set(xlabel="Ürünlerin yüzdesi (ciroya göre sıralı)", ylabel="Kümülatif ciro payı (%)",
           title="ABC Analizi (Pareto Eğrisi)")
    kaydet("abc_pareto.png")
    return u


def grafikler(v: pd.DataFrame, u: pd.DataFrame, h: pd.DataFrame):
    # 1) Korelasyon ısı haritası
    kor = v[SAYISAL].corr()
    plt.figure(figsize=(10, 8))
    sns.heatmap(kor, annot=True, fmt=".2f", cmap="RdBu_r", center=0, annot_kws={"size": 7})
    plt.title("Özellikler ve Stok İhtiyacı Arasındaki Korelasyon")
    kaydet("korelasyon.png")

    # 2) Dağılımlar
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    sns.histplot(h["talep"], bins=60, ax=ax[0], color="#264653")
    ax[0].set(yscale="log", title="Haftalık Talep Dağılımı", xlabel="Haftalık satış adedi", ylabel="Frekans (log)")
    sns.histplot(np.log1p(v["stok_ihtiyaci"]), bins=60, ax=ax[1], color="#e76f51", kde=True)
    ax[1].set(title="Stok İhtiyacı Dağılımı (log1p)", xlabel="log(1 + stok ihtiyacı)", ylabel="Frekans")
    kaydet("dagilim.png")

    # 3) Gruplara göre stok devir hızı
    sira = u.groupby("urun_grubu")["stok_devir_hizi"].median().sort_values(ascending=False).index
    plt.figure(figsize=(10, 4.5))
    sns.boxplot(data=u, y="urun_grubu", x="stok_devir_hizi", order=sira, hue="urun_grubu", legend=False)
    plt.title("Ürün Gruplarına Göre Yıllık Stok Devir Hızı"); plt.xlabel("Stok devir hızı (yıllık)"); plt.ylabel("")
    kaydet("devir_hizi_boxplot.png")

    # 4) Mevsimsellik: grupların haftalık toplam talebi
    hg = h.merge(u[["StockCode", "urun_grubu"]], on="StockCode")
    zaman = hg.groupby(["hafta", "urun_grubu"])["talep"].sum().unstack()
    zaman = zaman / zaman.mean()  # grupları karşılaştırılabilir yapmak için ortalamaya göre endeks
    plt.figure(figsize=(11, 4.5))
    for c in zaman.columns:
        plt.plot(zaman.index, zaman[c].rolling(3, center=True).mean(), label=c, lw=1.6)
    plt.title("Mevsimsellik: Haftalık Talep Endeksi (1 = grup ortalaması, 3 haftalık hareketli ort.)")
    plt.ylabel("Talep endeksi"); plt.legend(fontsize=7, ncol=2)
    kaydet("mevsimsellik.png")

    # 5) Aylık toplam talep
    aylik = h.assign(ay=h["hafta"].dt.to_period("M")).groupby("ay")["talep"].sum()
    plt.figure(figsize=(11, 3.8))
    aylik.plot(kind="bar", color="#2a9d8f")
    plt.title("Aylık Toplam Satış Adedi"); plt.xlabel(""); plt.ylabel("Adet")
    kaydet("aylik_talep.png")

    # 6) Geçmiş tüketim hızı - stok ihtiyacı ilişkisi
    ornek = v.sample(min(6000, len(v)), random_state=42)
    plt.figure(figsize=(8, 5.5))
    sns.scatterplot(data=ornek, x="ort_4h", y="stok_ihtiyaci", hue="urun_grubu", s=12, alpha=0.6)
    plt.xscale("symlog"); plt.yscale("symlog")
    plt.title("Son 4 Hafta Ortalama Tüketim vs Stok İhtiyacı"); plt.xlabel("Son 4 hafta ort. talep")
    plt.ylabel("Stok ihtiyacı (tedarik + gözden geçirme dönemi)"); plt.legend(fontsize=7)
    kaydet("tuketim_vs_ihtiyac.png")

    # 7) Tedarik süresine göre stok ihtiyacı
    plt.figure(figsize=(7, 4))
    sns.boxplot(data=v, x="tedarik_suresi_hafta", y="stok_ihtiyaci", showfliers=False, color="#e9c46a")
    plt.title("Tedarik Süresine Göre Stok İhtiyacı"); plt.xlabel("Tedarik süresi (hafta)"); plt.ylabel("Stok ihtiyacı")
    kaydet("tedarik_vs_ihtiyac.png")
    return kor


def calistir():
    EDA_GRAFIK.mkdir(parents=True, exist_ok=True)
    v = pd.read_pickle(OZELLIK_PKL)
    u = pd.read_pickle(URUN_PKL)
    h = pd.read_pickle(HAFTALIK_PKL)

    u = abc_analizi(u, h)
    u.to_pickle(URUN_PKL)
    ist = grup_istatistikleri(u)
    ist.to_csv(ISTATISTIK_CSV, index=False, encoding="utf-8-sig")
    kor = grafikler(v, u, h)

    hedef_kor = kor["stok_ihtiyaci"].drop("stok_ihtiyaci").sort_values(key=abs, ascending=False).round(3)
    ozet = {
        "grup_istatistikleri": ist.to_dict(orient="records"),
        "hedefle_korelasyon": hedef_kor.to_dict(),
        "abc_dagilimi": u["abc_sinifi"].value_counts().sort_index().to_dict(),
        "hedef_ozet": v["stok_ihtiyaci"].describe().round(2).to_dict(),
        "grafikler": sorted(p.name for p in EDA_GRAFIK.glob("*.png")),
    }
    EDA_JSON.write_text(json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")
    print(ist.to_string(index=False))
    print("\nHedefle korelasyon:\n", hedef_kor.to_string())
    print("ABC:", ozet["abc_dagilimi"])


if __name__ == "__main__":
    calistir()
