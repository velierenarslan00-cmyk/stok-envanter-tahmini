# 📦 Rafta: Stok ve Envanter İhtiyacı Tahmini

**Veli Eren Arslan, 363425028**
Veri Bilimi ve Uygulamalı Makine Öğrenmesi dersi projesi

**Hedef:** Tedarik süresi, mevsimsellik ve geçmiş tüketim hızına göre her ürünün optimum stok/envanter ihtiyacını tahmin etmek ve
kaç adet sipariş verilmesi gerektiğini bir API ve web arayüzü üzerinden göstermek.

Proje, **Rafta** adlı bir stok ve sipariş planlama uygulamasına dönüştürülmüştür (Aşama 8).

> **Veri hakkında:** UCI Online Retail II verisi Türkiye pazarına uyarlanmıştır. Tarihler 15 yıl ileri kaydırılmış (2024–2026),
> ürün adları Türkçeleştirilmiş ve fiyatlar TL'ye çevrilmiştir. Satış adetleri değiştirilmemiştir. Ayrıntılar: [RAPOR.md §2.1](RAPOR.md).

## Proje Aşamaları
Her aşama kendi klasöründedir. Klasörlerde o aşamanın kodu, çıktıları ve ne yapıldığını anlatan bir README bulunur.

| Klasör | Aşama | İçerik |
|---|---|---|
| [`veri_seti/`](veri_seti/) | Veri seti | UCI Online Retail II: 1.067.371 gerçek satış işlemi (2009–2011, uygulamada 2024–2026 olarak uyarlandı) |
| [`Asama1_Veri_Yukleme/`](Asama1_Veri_Yukleme/) | 1. Veri yükleme | İndirme, okuma, ham veri kalite özeti |
| [`Asama2_Veri_Hazirlama/`](Asama2_Veri_Hazirlama/) | 2. Veri hazırlama | Hatalı/eksik stok hareketlerinin temizlenmesi, geçmiş tüketim ortalaması özellikleri |
| [`Asama3_EDA/`](Asama3_EDA/) | 3. İstatistik & EDA | Ürün gruplarına göre stok devir hızı, korelasyon ve dağılım grafikleri |
| [`Asama4_Modelleme/`](Asama4_Modelleme/) | 4. Modelleme | Doğrusal, Polinomsal ve KNN Regresyon |
| [`Asama5_Degerlendirme/`](Asama5_Degerlendirme/) | 5. Değerlendirme & iyileştirme | RMSE, MAE, R², zaman serisi cross-validation, GridSearch |
| [`Asama6_API/`](Asama6_API/) | 6. API | Sipariş miktarı döndüren FastAPI servisi |
| [`Asama7_Web_Demo/`](Asama7_Web_Demo/) | 7. Web demo | İlk demo arayüz (`/v1`) |
| [`Asama8_Rafta_Uygulamasi/`](Asama8_Rafta_Uygulamasi/) | 8. Rafta uygulaması | Panel, sipariş planı, ürün kartı, kategori ve model sayfaları olan web uygulaması |

Ayrıntılı yöntem ve sonuçlar **[RAPOR.md](RAPOR.md)** dosyasındadır.

## Sonuç Özeti (test dönemi: Temmuz–Kasım 2026)

| Model | Sürüm | RMSE | MAE | R² | CV R² (ort ± std) |
|---|---|---:|---:|---:|---:|
| Basit kural (8 hf ort. × ufuk) | Referans | 313.8 | 142.7 | 0.685 | – |
| Doğrusal Regresyon | Temel | 288.0 | 143.5 | 0.735 | 0.505 ± 0.296 |
| Doğrusal Regresyon (Ridge) | İyileştirilmiş | 288.0 | 143.2 | 0.735 | 0.507 ± 0.298 |
| Polinomsal Regresyon | Temel | 303.2 | 151.3 | 0.706 | −7.777 ± 13.019 |
| Polinomsal Regresyon | İyileştirilmiş | 308.9 | 141.7 | 0.695 | 0.495 ± 0.263 |
| KNN Regresyon | Temel | 331.2 | 161.9 | 0.649 | 0.446 ± 0.309 |
| **KNN Regresyon** | **İyileştirilmiş (seçilen)** | 311.4 | 149.7 | 0.690 | **0.544 ± 0.208** |

Model seçimi test verisine bakılmadan, en düşük CV RMSE değerine göre yapılmıştır.

![Model karşılaştırması](Asama5_Degerlendirme/grafikler/model_karsilastirma.png)

## Kurulum ve Çalıştırma

```bash
pip install -r requirements.txt
python run_all.py                                  # Aşama 1-5 (veri indirme dahil ~1-2 dk)
python -m uvicorn Asama6_API.main:app --reload     # Aşama 6-8: API + Rafta uygulaması
```
- Rafta uygulaması: http://127.0.0.1:8000
- İlk demo arayüz: http://127.0.0.1:8000/v1
- API dokümantasyonu: http://127.0.0.1:8000/docs

Eğitilmiş model ve işlenmiş veri depoda bulunduğu için web arayüzü `run_all.py` çalıştırılmadan da açılabilir.
Aşamalar tek tek de çalıştırılabilir (her klasörün README dosyasına bakın).
