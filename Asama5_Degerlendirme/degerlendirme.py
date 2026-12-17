"""Aşama 5: Değerlendirme ve iyileştirme.

- RMSE, MAE, R², WAPE skorlarının karşılaştırılması
- Zaman serisine uygun 5 katlı Cross-Validation ile genelleme başarısının doğrulanması
- İyileştirme: GridSearchCV ile hiperparametre ayarı + aykırı özellik kırpma + iş kuralı ile tahmin sınırı
  (Hedefte log dönüşümü de denendi; ortalama yerine medyanı tahmin ettiği için hatayı artırdı, kullanılmadı.)
- 6 aday (3 model × temel/iyileştirilmiş) arasından CV RMSE'ye göre en iyi modelin seçilip kaydedilmesi

Çalıştırma: python Asama5_Degerlendirme/degerlendirme.py
"""
import json
import sys
import time
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.model_selection import GridSearchCV, cross_validate

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import METRIK_JSON, MODEL_DOSYA, MODEL_GRAFIK  # noqa: E402
from modeller import (MODEL_ADLARI, OZELLIKLER, metrikler, model_kur,  # Aşama 4  # noqa: E402
                      ufuk, veri_bol)

sns.set_theme(style="whitegrid", palette="Set2")
plt.rcParams.update({"figure.dpi": 110, "savefig.bbox": "tight"})
CV_KAT = 5

IZGARA = {  # iyileştirme aşamasında GridSearchCV ile denenen hiperparametreler
    "Doğrusal Regresyon": {"tahminci__model__alpha": [0.1, 1, 10, 100]},
    "Polinomsal Regresyon": {"tahminci__model__ridge__alpha": [1, 10, 100, 1000, 3000]},
    "KNN Regresyon": {"tahminci__model__n_neighbors": [5, 10, 20, 30, 50],
                      "tahminci__model__weights": ["uniform", "distance"]},
}


def zaman_katlari(haftalar: pd.Series, kat: int, bosluk: int):
    """Haftalara göre genişleyen pencere CV. Eğitim verisinin ilk 1/3'ü yalnızca eğitimde kullanılır.
    Eğitim ile doğrulama arasında hedef penceresi kadar boşluk bırakılır (veri sızıntısı önlenir)."""
    u = np.sort(haftalar.unique())
    for p in np.array_split(u[len(u) // 3:], kat):
        egitim = np.where(haftalar < p[0] - np.timedelta64(7 * bosluk, "D"))[0]
        dogrulama = np.where(haftalar.isin(p))[0]
        yield egitim, dogrulama


def calistir():
    MODEL_GRAFIK.mkdir(parents=True, exist_ok=True)
    MODEL_DOSYA.parent.mkdir(parents=True, exist_ok=True)
    egitim, test, bosluk = veri_bol()
    Xe, ye, Xt, yt = egitim[OZELLIKLER], egitim["stok_ihtiyaci"], test[OZELLIKLER], test["stok_ihtiyaci"]
    katlar = list(zaman_katlari(egitim["hafta"], CV_KAT, bosluk))
    kat_donemleri = [f"{egitim.hafta[d].min():%Y-%m-%d} → {egitim.hafta[d].max():%Y-%m-%d}" for _, d in katlar]

    sonuclar = [{"model": "Basit Kural (8h ort. × ufuk)", "asama": "Referans",
                 **metrikler(yt, Xt["ort_8h"].to_numpy() * ufuk(Xt))}]
    cv_detay, adaylar = {}, {}
    for ad in MODEL_ADLARI:
        for iyi in (False, True):
            t0 = time.time()
            model, parametre = model_kur(ad, iyi), {}
            if iyi:
                arama = GridSearchCV(model, IZGARA[ad], cv=katlar, scoring="neg_root_mean_squared_error", n_jobs=-1)
                arama.fit(Xe, ye)
                model = arama.best_estimator_
                parametre = {k.split("__")[-1]: v for k, v in arama.best_params_.items()}
            cv = cross_validate(model, Xe, ye, cv=katlar, n_jobs=-1,
                                scoring={"RMSE": "neg_root_mean_squared_error", "MAE": "neg_mean_absolute_error", "R2": "r2"})
            model.fit(Xe, ye)
            tahmin = model.predict(Xt)
            asama = "İyileştirilmiş" if iyi else "Temel"
            kayit = {"model": ad, "asama": asama, **metrikler(yt, tahmin),
                     "CV_RMSE_ort": float(-cv["test_RMSE"].mean()), "CV_RMSE_std": float(cv["test_RMSE"].std()),
                     "CV_MAE_ort": float(-cv["test_MAE"].mean()),
                     "CV_R2_ort": float(cv["test_R2"].mean()), "CV_R2_std": float(cv["test_R2"].std()),
                     "parametreler": parametre, "sure_sn": round(time.time() - t0, 1)}
            sonuclar.append(kayit)
            cv_detay[f"{ad} ({asama})"] = [float(x) for x in cv["test_R2"]]
            adaylar[f"{ad} ({asama})"] = (model, tahmin, kayit)
            print(f"{ad:22s} {asama:15s} RMSE={kayit['RMSE']:8.1f} MAE={kayit['MAE']:7.1f} "
                  f"R2={kayit['R2']:.3f} | CV R2={kayit['CV_R2_ort']:.3f}±{kayit['CV_R2_std']:.3f} {parametre}")

    # En iyi model: 6 aday arasından CV RMSE ortalamasına göre (test verisi model seçiminde kullanılmaz)
    secilen = min(adaylar, key=lambda a: adaylar[a][2]["CV_RMSE_ort"])
    model, tahmin, kayit = adaylar[secilen]
    print(f"\nSeçilen model: {secilen}")

    grup_hata = (test.assign(tahmin=tahmin).groupby("urun_grubu")
                 .apply(lambda d: pd.Series(metrikler(d["stok_ihtiyaci"], d["tahmin"])), include_groups=False)
                 .round(3).reset_index())
    grafik_verisi = grafikler(pd.DataFrame(sonuclar), cv_detay, test, tahmin, secilen, adaylar, Xe, ye, katlar)

    joblib.dump({"model": model, "model_adi": secilen, "ozellikler": OZELLIKLER, "metrikler": kayit}, MODEL_DOSYA)
    rapor = {"egitim_satiri": len(Xe), "test_satiri": len(Xt), "test_baslangic": f"{test.hafta.min():%Y-%m-%d}",
             "cv_kat": CV_KAT, "cv_kat_donemleri": kat_donemleri, "secilen_model": secilen, "sonuclar": sonuclar,
             "cv_r2_katlar": cv_detay, "grup_hatalari": grup_hata.to_dict(orient="records"), "ozellikler": OZELLIKLER,
             "grafik_verisi": grafik_verisi}  # web arayüzündeki etkileşimli grafikler için
    METRIK_JSON.write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")


def kaydet(ad):
    plt.savefig(MODEL_GRAFIK / ad); plt.close()


def grafikler(df, cv_detay, test, tahmin, secilen, adaylar, Xe, ye, katlar):
    # Model karşılaştırma
    d = df[df["asama"] != "Referans"].copy()
    fig, ax = plt.subplots(1, 3, figsize=(14, 4))
    for i, m in enumerate(["RMSE", "MAE", "R2"]):
        sns.barplot(data=d, x="model", y=m, hue="asama", ax=ax[i], palette=["#a8dadc", "#1d3557"])
        ax[i].axhline(df.loc[df["asama"] == "Referans", m].iloc[0], ls="--", c="#e63946", label="Basit kural")
        ax[i].set(title=m, xlabel=""); ax[i].tick_params(axis="x", rotation=15)
        ax[i].legend(fontsize=7)
    fig.suptitle("Model Karşılaştırması (Test Verisi): Temel vs İyileştirilmiş")
    kaydet("model_karsilastirma.png")

    # CV kat bazında R2
    cv = pd.DataFrame(cv_detay)
    cv.index = [f"Kat {i + 1}" for i in range(len(cv))]
    plt.figure(figsize=(10, 4))
    sns.heatmap(cv.T.clip(lower=-1), annot=cv.T.round(3), fmt="", cmap="YlGn", vmin=-1, vmax=1)
    plt.title("Zaman Serisi Cross-Validation: Katlara Göre R²")
    kaydet("cv_katlar.png")

    # Gerçek vs tahmin
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.8))
    ax[0].scatter(test["stok_ihtiyaci"], tahmin, s=6, alpha=0.3, color="#1d3557")
    lim = [0, np.percentile(test["stok_ihtiyaci"], 99.5)]
    ax[0].plot(lim, lim, "r--")
    ax[0].set(xlim=lim, ylim=lim, xlabel="Gerçek stok ihtiyacı", ylabel="Tahmin", title=f"{secilen}: Gerçek vs Tahmin")
    hata = test["stok_ihtiyaci"] - tahmin
    sns.histplot(hata, bins=80, ax=ax[1], color="#457b9d")
    ax[1].set(xlim=np.percentile(hata, [1, 99]), title="Hata (Gerçek − Tahmin) Dağılımı", xlabel="Hata (adet)")
    kaydet("gercek_vs_tahmin.png")

    # Test dönemi boyunca toplam gerçek ve tahmin
    zt = test.groupby("hafta")["stok_ihtiyaci"].sum()
    plt.figure(figsize=(11, 4))
    plt.plot(zt.index, zt.values, label="Gerçek", lw=2)
    for ad, (_, t, _) in adaylar.items():
        if "İyileştirilmiş" in ad:
            plt.plot(zt.index, test.assign(t=t).groupby("hafta")["t"].sum(), label=ad, lw=1.3, ls="--")
    plt.title("Test Dönemi: Toplam Stok İhtiyacı (tüm ürünler)"); plt.legend(); plt.ylabel("Adet")
    kaydet("zaman_tahmin.png")

    # KNN: k değerine göre CV hatası (k seçiminin gerekçesi)
    k_list, rmse = [1, 3, 5, 10, 20, 30, 50, 80], []
    for k in k_list:
        m = model_kur("KNN Regresyon", True).set_params(tahminci__model__n_neighbors=k, tahminci__model__weights="distance")
        rmse.append(-cross_validate(m, Xe, ye, cv=katlar, scoring="neg_root_mean_squared_error", n_jobs=-1)["test_score"].mean())
    plt.figure(figsize=(7, 3.8))
    plt.plot(k_list, rmse, "o-", color="#2a9d8f")
    plt.title("KNN: Komşu Sayısına (k) Göre CV RMSE"); plt.xlabel("k"); plt.ylabel("CV RMSE")
    kaydet("knn_k_egrisi.png")

    # Web arayüzü için ham grafik verileri
    ornek = test.assign(tahmin=tahmin).sample(min(800, len(test)), random_state=42)
    hata = (test["stok_ihtiyaci"] - tahmin).clip(*np.percentile(test["stok_ihtiyaci"] - tahmin, [1, 99]))
    sayi, kenar = np.histogram(hata, bins=40)
    zaman = {"hafta": [f"{d:%Y-%m-%d}" for d in zt.index], "gercek": zt.round(0).tolist()}
    for ad, (_, t, _) in adaylar.items():
        if "İyileştirilmiş" in ad:
            zaman[ad] = test.assign(t=t).groupby("hafta")["t"].sum().round(0).tolist()
    return {"knn_k": {"k": k_list, "cv_rmse": [round(float(x), 1) for x in rmse]},
            "zaman": zaman,
            "dagilim": {"gercek": ornek["stok_ihtiyaci"].round(0).tolist(), "tahmin": ornek["tahmin"].round(0).tolist()},
            "hata_histogram": {"orta": [round(float((kenar[i] + kenar[i + 1]) / 2), 1) for i in range(len(sayi))],
                               "sayi": sayi.tolist()}}


if __name__ == "__main__":
    calistir()
