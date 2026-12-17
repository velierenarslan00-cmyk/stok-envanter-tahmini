# Aşama 3: İstatistik ve Keşifçi Veri Analizi (EDA)

## Ürün gruplarına göre stok devir hızı
| Ürün grubu | Ürün | Ortalama | Std | Medyan | Stokta kalma (gün) | Haftalık talep ort. |
|---|---:|---:|---:|---:|---:|---:|
| Kırtasiye & Hediye Paketi | 124 | 14.79 | 3.67 | 14.48 | 26.4 | 83.8 |
| Aydınlatma & Mum | 39 | 13.49 | 4.36 | 13.13 | 30.3 | 142.7 |
| Ev Dekorasyonu | 99 | 12.79 | 4.07 | 12.15 | 32.1 | 92.7 |
| Çanta & Saklama | 97 | 11.76 | 4.02 | 11.28 | 35.0 | 126.0 |
| Diğer | 59 | 11.48 | 3.47 | 11.51 | 35.5 | 52.5 |
| Mutfak & Sofra | 147 | 11.37 | 3.95 | 10.77 | 36.5 | 104.0 |
| Oyuncak & Çocuk | 24 | 10.23 | 4.78 | 8.81 | 42.8 | 73.2 |
| Yılbaşı & Sezonluk | 11 | 5.18 | 1.36 | 5.01 | 75.8 | 96.0 |

Tablonun tamamı (min, max, karşılama oranı vb.) `stok_devir_hizi_istatistikleri.csv` dosyasındadır.

**Stok devir hızı = yıllık satış / ortalama stok.** Veri setinde stok seviyesi olmadığından, Aşama 2'deki haftalık gözden geçirmeli
hedef stok simülasyonundan hesaplanmıştır.

## Bulgular
- **Yılbaşı & Sezonluk** ürünler yılın çoğunda az satıldığı için en yavaş dönen gruptur (5.2, ~76 gün stokta kalma).
- **Kırtasiye & Hediye Paketi** en hızlı dönen gruptur (14.8).
- **Mevsimsellik:** Eylül–Kasım arasında tüm gruplarda talep artar, Aralık sonu ve Ocak'ta sert bir düşüş yaşanır.
- **Korelasyon:** Stok ihtiyacıyla en güçlü ilişkili özellikler son 8 hafta ortalaması (0.75), son 4 hafta ortalaması (0.75),
  son 12 hafta ortalaması (0.74) ve geçen yılın aynı dönemi (0.72).
- **Dağılım:** Talep sağa çarpıktır (stok ihtiyacı medyanı 173, ortalaması 322, en yüksek değeri 15.215).
- **ABC analizi:** Cironun %80'ini 249 ürün (A), sonraki %15'ini 184 ürün (B), kalan %5'ini 167 ürün (C) oluşturur.

## Grafikler
| | |
|---|---|
| ![](grafikler/devir_hizi_boxplot.png) | ![](grafikler/korelasyon.png) |
| ![](grafikler/mevsimsellik.png) | ![](grafikler/aylik_talep.png) |
| ![](grafikler/dagilim.png) | ![](grafikler/tuketim_vs_ihtiyac.png) |
| ![](grafikler/tedarik_vs_ihtiyac.png) | ![](grafikler/abc_pareto.png) |

## Çalıştırma
```bash
python Asama3_EDA/eda.py
```
