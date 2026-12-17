# Aşama 7: Web Demo

Projenin bütün aşamalarını ve canlı tahmini gösteren tek sayfalık web arayüzü (`index.html`, Aşama 6'daki API tarafından sunulur).

## Sekmeler
| Sekme | İçerik |
|---|---|
| Genel Bakış | Proje hedefi, özet göstergeler, aşamalar |
| 1 · Veri Hazırlama | Temizlik adımları, eksik değerler, üretilen özellikler |
| 2 · İstatistik & EDA | Stok devir hızı tablosu ve 8 grafik |
| 3-4 · Modeller & Değerlendirme | Metrik tablosu, RMSE ve CV grafikleri, grup bazında hata |
| 5 · Tahmin Demo | Ürün arama veya manuel giriş, sipariş önerisi, 52 haftalık satış grafiği |
| Sipariş Listesi | 600 ürün için acil / sipariş ver / yeterli listesi ve toplam tutar |
| API | Uç noktalar ve örnek istek |

## Çalıştırma
```bash
python -m uvicorn Asama6_API.main:app --reload
```
Tarayıcıda **http://127.0.0.1:8000/v1** adresini açın.

> Bu ilk demo, Aşama 8'de [Rafta uygulamasına](../Asama8_Rafta_Uygulamasi/) dönüştürüldü. Ana adres (`/`) artık Rafta'yı açar.
