# Aşama 8: Rafta, ürünleşmiş web uygulaması

Aşama 7'deki demo arayüz, gerçek bir ürün gibi kullanılabilecek bir uygulamaya dönüştürüldü.
Uygulamanın adı **Rafta**, sloganı *Akıllı stok ve sipariş planlama*.

Arayüz Aşama 6'daki API tarafından `/` adresinde sunulur. İlk demo `/v1` adresinde durmaya devam eder.

## Sayfalar
| Sayfa | Ne işe yarar |
|---|---|
| Genel Bakış | Özet göstergeler (acil sipariş, önerilen tutar, devir hızı), satış trendi, stok durumu dağılımı, kategori × durum grafiği, öncelikli ürünler |
| Sipariş Planı | 600 ürünün sipariş önerileri: arama, durum/kategori/ABC filtresi, sütuna göre sıralama, sayfalama, CSV dışa aktarma |
| Ürün Kartı | Ürünün son 52 haftalık satışı, tahmin ve belirsizlik aralığı, sipariş önerisi, "Neden bu öneri?" açıklamaları |
| Sipariş Hesapla | Katalogdan ürün seçerek ya da elle bilgi girerek sipariş hesabı ve hesabın adım adım dökümü |
| Kategori Analizi | Kategorilere göre stok devir hızı (ortalama ve std), aylık mevsimsellik, ciro payı, ABC/Pareto, korelasyon, sıralanabilir istatistik tablosu |
| Tahmin Modeli | Model karşılaştırması, zaman serisi CV, test döneminde gerçek ve tahmin, hata dağılımı, KNN k seçimi (Chart.js ile etkileşimli) |
| Hesaplama Geçmişi | Yapılan hesaplamalar tarayıcıda (localStorage) saklanır: tekrar açma, silme, CSV |
| Hakkında | Uygulamanın amacı, nasıl çalıştığı, formüller, veri, varsayımlar ve sınırlar |

## Özellikler
- Animasyonlu açılış introsu: logo çizilir, "Rafta" harf harf belirir, altında "Arslanlar gibi tahmin ederiz" sloganı (tarayıcı oturumu başına bir kez, tıklayınca ya da "Geç" ile atlanır)
- Koyu ve açık tema (tercih tarayıcıda hatırlanır)
- Üst çubukta her sayfadan ürün arama (klavye ile gezinme destekli)
- Servis seviyesi seçimi (%90 / %95 / %99): tüm sayfalar seçilen seviyeye göre yeniden hesaplanır
- Hash tabanlı sayfa yönlendirme (`#plan`, `#urun/85123A`): sayfalar bağlantıyla paylaşılabilir
- Sistem durumu göstergesi (`/api/saglik`)
- Dar ekranlarda açılır menü

## Dosyalar
| Dosya | İçerik |
|---|---|
| `static/index.html` | Sayfa iskeleti, menü, üst çubuk |
| `static/style.css` | Tema değişkenleri ve bileşen stilleri |
| `static/app.js` | Sayfalar, grafikler, arama, geçmiş |

Grafikler için Chart.js CDN üzerinden yüklenir, bu yüzden internet bağlantısı gerekir. Grafikler dışındaki her şey çevrimdışı da çalışır.

## Çalıştırma
```bash
python -m uvicorn Asama6_API.main:app --reload
```
Tarayıcıda **http://127.0.0.1:8000** adresini açın.
