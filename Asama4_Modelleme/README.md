# Aşama 4: Modelleme

Doğrusal Regresyon, Polinomsal Regresyon ve KNN Regresyon ile stok ihtiyacı tahmini.

## Kurulum
- **Zamana göre bölme:** Son %20 hafta test verisi olarak ayrıldı (20.07.2026 – 23.11.2026, 10.617 satır).
  Eğitim hedefleri test dönemine taşmasın diye aradaki 5 hafta atıldı (eğitim: 40.800 satır).
  Rastgele bölme, geleceğin bilgisini geçmişe sızdıracağı için kullanılmadı.
- **Hız modeli:** Modeller doğrudan stok ihtiyacını değil, **haftalık talep hızını** (ihtiyaç / ufuk) öğrenir.
  Tahmin ufukla (tedarik süresi + 1 hafta) çarpılarak stok ihtiyacına çevrilir.
- **Ön işleme:** Sayısal özelliklere StandardScaler, ürün grubuna One-Hot Encoding uygulandı (Pipeline + ColumnTransformer).

## Modeller
| Model | Açıklama |
|---|---|
| Doğrusal Regresyon | Özellikler ile hedef arasında doğrusal ilişki varsayar |
| Polinomsal Regresyon | 2. derece polinom terimleri (etkileşimler, kareler) + Ridge |
| KNN Regresyon | En benzer k ürün-haftanın ortalaması (k=5) |
| *Basit kural* | Son 8 hafta ortalaması × ufuk (kıyas noktası) |

## Temel sonuçlar (varsayılan parametreler, test verisi)
| Model | RMSE | MAE | R² | WAPE |
|---|---:|---:|---:|---:|
| Basit kural | 313.8 | 142.7 | 0.685 | %43.3 |
| Doğrusal Regresyon | 288.0 | 143.5 | 0.735 | %43.5 |
| Polinomsal Regresyon | 303.2 | 151.3 | 0.706 | %45.9 |
| KNN Regresyon | 331.2 | 161.9 | 0.649 | %49.1 |

![](temel_modeller.png)

Cross-validation, hiperparametre ayarı ve iyileştirmeler **Aşama 5**'tedir.

## Dosyalar
| Dosya | Açıklama |
|---|---|
| `modeller.py` | Model tanımları (Aşama 5 ve API de bu dosyayı kullanır) ve temel eğitim |
| `temel_model_sonuclari.json` | Temel modellerin test sonuçları |
| `temel_modeller.png` | Karşılaştırma grafiği |

## Çalıştırma
```bash
python Asama4_Modelleme/modeller.py
```
