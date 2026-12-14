"""Aşama 4: Modelleme. Doğrusal, Polinomsal ve KNN Regresyon ile stok ihtiyacı tahmini.

Hedef: stok_ihtiyaci = önümüzdeki (tedarik süresi + 1 hafta) toplam talep.
Modeller "haftalık talep hızını" öğrenir, tahmin ufuk (hafta sayısı) ile çarpılarak stok ihtiyacına çevrilir.

Bu aşamada modeller varsayılan (temel) parametrelerle kurulur, zamana göre ayrılmış test verisinde ölçülür
ve basit bir kuralla (son 8 hafta ortalaması x ufuk) karşılaştırılır.
Cross-validation, hiperparametre ayarı ve iyileştirmeler Aşama 5'tedir.

Çalıştırma: python Asama4_Modelleme/modeller.py
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.base import BaseEstimator, RegressorMixin, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, PolynomialFeatures, StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import GOZDEN_GECIRME_HAFTA, OZELLIK_PKL, TEMEL_GRAFIK, TEMEL_JSON  # noqa: E402

HACIM = ["onceki_hafta", "ort_4h", "ort_8h", "ort_12h", "std_8h", "gecen_yil_ayni_donem", "birim_fiyat"]
DIGER = ["satis_sikligi_12h", "trend", "gecen_yil_var", "tedarik_suresi_hafta", "hafta_sin", "hafta_cos"]
KATEGORIK = ["urun_grubu"]
OZELLIKLER = HACIM + DIGER + KATEGORIK
MODEL_ADLARI = ["Doğrusal Regresyon", "Polinomsal Regresyon", "KNN Regresyon"]
TEST_ORANI = 0.2


# ---------------------------------------------------------------- yardımcılar
def ufuk(X: pd.DataFrame) -> np.ndarray:
    """Planlama ufku (hafta) = tedarik süresi + gözden geçirme periyodu."""
    return (X["tedarik_suresi_hafta"] + GOZDEN_GECIRME_HAFTA).to_numpy(dtype=float)


def metrikler(y, t) -> dict:
    return {"RMSE": float(np.sqrt(mean_squared_error(y, t))), "MAE": float(mean_absolute_error(y, t)),
            "R2": float(r2_score(y, t)), "WAPE": float(np.abs(y - t).sum() / np.abs(y).sum() * 100)}


def veri_bol():
    """Zamana göre bölme: son %20 hafta test. Eğitim hedefleri test dönemine taşmasın diye
    aradaki 'bosluk' kadar hafta (en uzun hedef penceresi) atılır. Rastgele bölme geleceği sızdırırdı."""
    v = pd.read_pickle(OZELLIK_PKL).sort_values("hafta").reset_index(drop=True)
    bosluk = int(v["tedarik_suresi_hafta"].max() + GOZDEN_GECIRME_HAFTA)
    haftalar = np.sort(v["hafta"].unique())
    test_bas = haftalar[int(len(haftalar) * (1 - TEST_ORANI))]
    egitim = v[v["hafta"] < test_bas - np.timedelta64(7 * bosluk, "D")].reset_index(drop=True)
    test = v[v["hafta"] >= test_bas].reset_index(drop=True)
    return egitim, test, bosluk


# ---------------------------------------------------------------- model bileşenleri
class AykiriKirpici(TransformerMixin, BaseEstimator):
    """Özellikleri eğitim verisinin %0.5 - %99.5 yüzdelikleri arasına kırpar.
    Polinomsal terimlerin uç değerlerde patlamasını (dışdeğerleme) engeller. Aşama 5'te kullanılır."""

    def __init__(self, alt=0.005, ust=0.995):
        self.alt, self.ust = alt, ust

    def fit(self, X, y=None):
        X = np.asarray(X, dtype=float)
        self.alt_, self.ust_ = np.nanquantile(X, self.alt, axis=0), np.nanquantile(X, self.ust, axis=0)
        return self

    def transform(self, X):
        return np.clip(np.asarray(X, dtype=float), self.alt_, self.ust_)

    def get_feature_names_out(self, input_features=None):
        return np.asarray(input_features, dtype=object)


def on_isleyici(kirpma: bool = False):
    """Sayısal özelliklere ölçekleme (StandardScaler), ürün grubuna One-Hot Encoding."""
    sayisal = ([("kirp", AykiriKirpici())] if kirpma else []) + [("olcek", StandardScaler())]
    return ColumnTransformer([
        ("sayisal", Pipeline(sayisal), HACIM + DIGER),
        ("grup", OneHotEncoder(handle_unknown="ignore", sparse_output=False), KATEGORIK),
    ])


class HizModeli(RegressorMixin, BaseEstimator):
    """Haftalık talep hızını tahmin eden modeli, stok ihtiyacı (hız × ufuk) tahminine saran sarmalayıcı.
    ust_sinir verilirse iş kuralı uygulanır: tahmin edilen hız, ürünün bilinen en yüksek
    ortalama hızının ust_sinir katını aşamaz."""

    def __init__(self, tahminci=None, ust_sinir=None):
        self.tahminci, self.ust_sinir = tahminci, ust_sinir

    def fit(self, X, y):
        self.tahminci.fit(X, np.asarray(y) / ufuk(X))
        return self

    def predict(self, X):
        hiz = np.maximum(self.tahminci.predict(X), 0)
        if self.ust_sinir:
            tavan = self.ust_sinir * np.maximum.reduce(
                [X["ort_4h"], X["ort_12h"], X["gecen_yil_ayni_donem"], np.ones(len(X))])
            hiz = np.minimum(hiz, tavan)
        return hiz * ufuk(X)


def model_kur(ad: str, iyilestirilmis: bool = False) -> HizModeli:
    """Temel: varsayılan parametreler. İyileştirilmiş (Aşama 5): Ridge düzenlileştirme, aykırı özellik
    kırpma (doğrusal hariç) ve iş kuralı ile tahmin sınırı."""
    if ad == "Doğrusal Regresyon":
        reg = Ridge(alpha=1.0) if iyilestirilmis else LinearRegression()
    elif ad == "Polinomsal Regresyon":
        reg = Pipeline([("poli", PolynomialFeatures(degree=2, include_bias=False)), ("ridge", Ridge(alpha=1.0))])
    elif ad == "KNN Regresyon":
        reg = KNeighborsRegressor(n_neighbors=5)
    else:
        raise ValueError(ad)
    kirpma = iyilestirilmis and ad != "Doğrusal Regresyon"  # doğrusal modelde kırpma sezon zirvelerini bastırıyor
    boru = Pipeline([("on_isleme", on_isleyici(kirpma=kirpma)), ("model", reg)])
    return HizModeli(boru, ust_sinir=3 if iyilestirilmis else None)


# ---------------------------------------------------------------- temel modellerin eğitimi
def calistir():
    egitim, test, _ = veri_bol()
    Xe, ye, Xt, yt = egitim[OZELLIKLER], egitim["stok_ihtiyaci"], test[OZELLIKLER], test["stok_ihtiyaci"]
    print(f"Eğitim: {len(Xe):,} satır ({egitim.hafta.min():%Y-%m-%d} → {egitim.hafta.max():%Y-%m-%d}) | "
          f"Test: {len(Xt):,} satır ({test.hafta.min():%Y-%m-%d} → {test.hafta.max():%Y-%m-%d})")

    sonuclar = [{"model": "Basit Kural (8h ort. × ufuk)", **metrikler(yt, Xt["ort_8h"].to_numpy() * ufuk(Xt))}]
    for ad in MODEL_ADLARI:
        tahmin = model_kur(ad).fit(Xe, ye).predict(Xt)
        sonuclar.append({"model": ad, **metrikler(yt, tahmin)})
    for s in sonuclar:
        print(f"{s['model']:30s} RMSE={s['RMSE']:7.1f}  MAE={s['MAE']:6.1f}  R2={s['R2']:.3f}  WAPE=%{s['WAPE']:.1f}")

    df = pd.DataFrame(sonuclar)
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    renk = ["#e63946"] + ["#457b9d"] * 3
    for i, m in enumerate(["RMSE", "R2"]):
        sns.barplot(data=df, y="model", x=m, ax=ax[i], palette=renk, hue="model", legend=False)
        ax[i].set(ylabel="", title=f"Test {m}")
    fig.suptitle("Aşama 4: Temel Modeller (varsayılan parametreler) ve Basit Kural")
    plt.savefig(TEMEL_GRAFIK, bbox_inches="tight", dpi=110); plt.close()
    rapor = {"egitim_satiri": len(Xe), "test_satiri": len(Xt), "ozellikler": OZELLIKLER, "sonuclar": sonuclar}
    TEMEL_JSON.write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    import modeller  # sınıfların "modeller" modülü adıyla kaydedilmesi için
    modeller.calistir()
