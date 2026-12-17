# Aşama 5: Değerlendirme ve İyileştirme

## Yöntem
- **Metrikler:** RMSE, MAE, R², WAPE (ağırlıklı mutlak yüzde hata)
- **Cross-Validation:** 5 katlı, **zamana göre genişleyen pencere**. Eğitim verisinin ilk 1/3'ü yalnızca eğitimde kullanılır.
  Her katta model, doğrulama haftalarından önceki veriyle eğitilir ve aradaki 5 hafta boşluk bırakılır.
  Standart K-Fold kullanılmadı, çünkü zaman serisinde geleceği kullanarak geçmişi tahmin etmiş olurdu.
- **İyileştirme:**
  1. GridSearchCV ile hiperparametre ayarı (Ridge alpha; KNN için k ve ağırlık)
  2. Aykırı özellik kırpma: eğitim verisinin %0.5–%99.5 yüzdelikleri (Polinomsal ve KNN)
  3. İş kuralı: Tahmin edilen hız, ürünün bilinen en yüksek ortalamasının 3 katını aşamaz
  4. *Denenip reddedilen yöntem:* hedefte log dönüşümü. Ortalama yerine medyanı tahmin ettiği için hatayı artırdı (RMSE 288 → 416).
- **Model seçimi:** 6 aday arasından **CV RMSE**'ye göre yapıldı. Test verisi seçimde kullanılmadı.

## Sonuçlar
| Model | Sürüm | RMSE | MAE | R² | CV RMSE | CV R² (ort ± std) | Parametreler |
|---|---|---:|---:|---:|---:|---:|---|
| Basit kural | Referans | 313.8 | 142.7 | 0.685 | – | – | – |
| Doğrusal | Temel | 288.0 | 143.5 | 0.735 | 312.3 | 0.505 ± 0.296 | – |
| Doğrusal (Ridge) | İyileştirilmiş | 288.0 | 143.2 | 0.735 | 311.6 | 0.507 ± 0.298 | alpha=100 |
| Polinomsal | Temel | 303.2 | 151.3 | 0.706 | 1036.4 | −7.777 ± 13.019 | – |
| Polinomsal | İyileştirilmiş | 308.9 | 141.7 | 0.695 | 317.8 | 0.495 ± 0.263 | alpha=3000 |
| KNN | Temel | 331.2 | 161.9 | 0.649 | 333.0 | 0.446 ± 0.309 | k=5 |
| **KNN** | **İyileştirilmiş ✅** | 311.4 | 149.7 | 0.690 | **308.3** | **0.544 ± 0.208** | k=50, distance |

## Yorum
- **Seçilen model: İyileştirilmiş KNN.** En düşük CV RMSE'ye ve en kararlı CV R² değerine (en düşük std) sahip.
- Doğrusal model test döneminde biraz daha iyi sonuç verdi (R² 0.735), ancak seçim doğru yöntem gereği CV'ye göre yapıldı. Fark küçük.
- **KNN'de iyileştirme:** CV R² 0.440 → 0.544. k=5 gürültüye çok duyarlıydı, k=50 ve mesafe ağırlığı daha iyi genelledi.
- **Polinomsalda iyileştirme:** Temel model bazı katlarda aşırı uç tahminler üretti (CV R² −7.7). Kırpma ve güçlü düzenlileştirme sonrasında 0.49'a çıktı.
- **CV 3. kat (Aralık 2025 – Ocak 2026):** Tüm modellerde R² sıfıra yakın. Yılbaşı sonrası talep aniden düştüğü için geçmiş ortalamalar bu dönemde fazla tahmin üretiyor.
- En iyi tahmin edilen gruplar Çanta & Saklama (R² 0.75) ve Mutfak & Sofra (0.69). En zayıf gruplar düzensiz satılan Kırtasiye (0.34) ve Diğer (0.37).

## Grafikler
| | |
|---|---|
| ![](grafikler/model_karsilastirma.png) | ![](grafikler/cv_katlar.png) |
| ![](grafikler/gercek_vs_tahmin.png) | ![](grafikler/zaman_tahmin.png) |
| ![](grafikler/knn_k_egrisi.png) | |

## Dosyalar
| Dosya | Açıklama |
|---|---|
| `degerlendirme.py` | CV, GridSearch, model seçimi ve grafikler |
| `metrikler.json` | Tüm sonuçlar, CV katları, grup bazında hatalar |
| `model/model.joblib` | Seçilen model (API bu dosyayı kullanır) |

## Çalıştırma
```bash
python Asama5_Degerlendirme/degerlendirme.py
```

`metrikler.json` ayrıca web uygulamasındaki etkileşimli grafikler için ham grafik verilerini (`grafik_verisi`) içerir.
