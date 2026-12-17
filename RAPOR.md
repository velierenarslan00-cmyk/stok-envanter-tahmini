# Stok ve Envanter İhtiyacı Tahmini: Proje Raporu

**Hazırlayan:** Veli Eren Arslan, 363425028
**Ders:** Veri Bilimi ve Uygulamalı Makine Öğrenmesi

---

## 1. Amaç ve Problem Tanımı

Bir perakendeci her ürün için iki soruyu cevaplamak zorundadır:
1. **Bir sonraki sipariş gelene kadar ne kadar stok gerekecek?**
2. **Elimdeki stokla bu ihtiyacı karşılamak için kaç adet sipariş vermeliyim?**

Az stok satış kaybına, fazla stok ise bağlanan sermayeye ve depolama maliyetine yol açar. Bu projede tedarik süresi,
mevsimsellik ve geçmiş tüketim hızı kullanılarak ürün bazında stok ihtiyacı tahmin edilmiş ve sonuç bir API ile web arayüzüne dönüştürülmüştür.

**Hedef değişken:**

> `stok_ihtiyacı(t)` = (t+1) haftasından (t + tedarik süresi + 1) haftasına kadar gerçekleşen **toplam talep**

Buradaki "+1 hafta", stoğun her hafta gözden geçirildiği **periyodik gözden geçirme** politikasını ifade eder: verilen sipariş,
tedarik süresi ile bir sonraki kontrol gününe kadar olan süreyi karşılamalıdır.

**Sipariş önerisi:**

```
güvenlik stoğu  = z × σ_haftalık × √(ufuk)          (z: %90 → 1.28, %95 → 1.65, %99 → 2.33)
hedef stok      = tahmini stok ihtiyacı + güvenlik stoğu
sipariş miktarı = max(0, hedef stok − eldeki stok − yoldaki sipariş)
```

## 2. Veri Seti

**UCI Online Retail II** veri seti, İngiltere merkezli çevrimiçi bir hediyelik eşya toptancısının 01.12.2009 ile 09.12.2011 arasındaki
tüm satış işlemlerini içerir.

| Özellik | Değer |
|---|---|
| İşlem satırı | 1.067.371 |
| Farklı ürün | 5.305 |
| Fatura | 53.628 |
| Ülke | 43 |
| Sütunlar | Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country |

**Veri setinde olmayan ve projede üretilen bilgiler:**
- **Ürün grubu:** Ürün açıklamalarındaki anahtar kelimelerden 8 grup çıkarıldı (Mutfak & Sofra, Çanta & Saklama, Yılbaşı & Sezonluk vb.).
- **Tedarik süresi:** Veri setinde bulunmadığı için grup bazında makul bir varsayım yapıldı (1–4 hafta). Ürün koduna göre sabit ±1 hafta
  sapma eklendi, böylece aynı gruptaki ürünler de farklı tedarik sürelerine sahip oldu.
- **Stok seviyesi:** Stok devir hızını hesaplamak için stok simülasyonu yapıldı (bkz. 4.2).

### 2.1 Türkiye pazarına uyarlama
Veri, Türkiye pazarına uyarlanmıştır. Bu bir **yerelleştirme** işlemidir; **satış adetleri ve satışların zamanlaması değiştirilmemiştir**:

| Dönüşüm | Yöntem |
|---|---|
| Tarihler | Tüm tarihler **783 hafta (~15 yıl)** ileri kaydırıldı: 2009-12 → 2024-12, 2011-12 → 2026-12. Tam hafta kaydırıldığı için haftanın günleri ve yılbaşı sezonu korunur. |
| Ürün adları | 600 ürünün İngilizce açıklaması Türkçeleştirildi ([urun_adlari_tr.csv](Asama2_Veri_Hazirlama/urun_adlari_tr.csv)). İngiltere'ye özgü temalar uyarlandı (Union Jack → bayrak desenli, London → İstanbul, Christmas → Yılbaşı). Ürün grupları orijinal İngilizce adlardan belirlenir. |
| Fiyatlar | £ fiyatları **× 100** ile TL'ye çevrildi (yaklaşık 57 TL/£ kur × 1,75 fiyat artışı ve perakende marjı) ve 41,90 / 129,90 gibi mağaza fiyatlarına yuvarlandı. Ürünler arasındaki fiyat oranları korunur. |

Dönüşüm ayarları `config.py` dosyasındadır (`TARIH_KAYDIRMA_HAFTA`, `FIYAT_CARPANI`). Ham veri ve Aşama 1 özeti orijinal hâliyle kalır.

## 3. Veri Hazırlama ([Asama2_Veri_Hazirlama](Asama2_Veri_Hazirlama/))

### 3.1 Hatalı ve eksik stok hareketlerinin temizlenmesi

| Adım | İşlem | Etkilenen |
|---|---|---:|
| Tekrar eden kayıtlar | Birebir aynı işlem satırları silindi | 34.335 |
| İptal / iade faturaları | "C" ile başlayan iptal faturaları tüketim sayılmadı | 19.104 |
| Negatif / sıfır miktar | Hasar, kayıp, sayım düzeltmesi gibi stok düzeltme hareketleri | 3.393 |
| Sıfır / negatif fiyat | Hatalı fiyat girişleri | 2.626 |
| Ürün olmayan kodlar | Kargo (POST), banka ücreti, manuel düzeltme (M), test kodları, hediye çekleri | 4.699 |
| Eksik ürün açıklaması | 4.382 eksik açıklamanın tamamı fiyatı 0 olan hatalı satırlardaydı ve önceki adımda temizlendi | – |
| Eksik haftalık hareketler | Satış kaydı olmayan ürün-hafta kombinasyonları 0 talep olarak tamamlandı | 8.227 |
| Aykırı talep değerleri | Ürün bazında Q3 + 3·IQR üstündeki haftalık talepler sınıra kırpıldı | 1.924 |
| Yerelleştirme | Tarihler 783 hafta kaydırıldı, ürün adları Türkçeleştirildi, fiyatlar TL'ye çevrildi (bkz. 2.1) | 600 ürün |
| Yetersiz geçmiş / gelecek | İlk 12 hafta (geçmiş ortalaması yok) ve son haftalar (hedef hesaplanamaz) | 8.583 |

Temizlik sonrasında **1.003.214** işlem satırı kaldı. Bu satırlar **haftalık ürün talebine** dönüştürüldü. Haftaların en az %60'ında
satılan ürünler arasından en çok satan **600 ürün** seçildi (106 hafta). Sonuçta **55.017** ürün-hafta gözlemi elde edildi.

Müşteri numarasındaki eksiklikler (243.007 satır) stok hesabını etkilemediği için bu satırlar silinmedi.

### 3.2 Özellik mühendisliği (geçmiş dönem tüketim ortalamaları)

| Özellik | Açıklama | Neyi temsil ediyor |
|---|---|---|
| `onceki_hafta` | İçinde bulunulan haftanın satışı | en güncel hız |
| `ort_4h`, `ort_8h`, `ort_12h` | Son 4, 8, 12 haftanın ortalama tüketimi | tüketim hızı |
| `std_8h` | Son 8 haftanın standart sapması | belirsizlik |
| `satis_sikligi_12h` | Son 12 haftada satış olan haftaların oranı | düzenlilik |
| `trend` | (ort_4h+1)/(ort_12h+1) | artış/azalış eğilimi |
| `gecen_yil_ayni_donem` | Geçen yıl aynı haftalardaki ortalama satış | mevsimsellik |
| `hafta_sin`, `hafta_cos` | Yılın haftasının döngüsel kodlaması | mevsimsellik |
| `tedarik_suresi_hafta` | Siparişin gelme süresi | tedarik süresi |
| `birim_fiyat`, `urun_grubu` | Medyan fiyat ve ürün grubu (one-hot) | ürün özellikleri |

Bütün özellikler yalnızca **t haftası ve öncesindeki** veriden hesaplanmıştır, bu sayede gelecek bilgisi modele sızmaz.

## 4. İstatistik ve Keşifçi Veri Analizi ([Asama3_EDA](Asama3_EDA/))

### 4.1 Ürün gruplarına göre stok devir hızı

| Ürün grubu | Ürün | Devir hızı ort. | Std | Medyan | Stokta kalma (gün) | Haftalık talep ort. |
|---|---:|---:|---:|---:|---:|---:|
| Kırtasiye & Hediye Paketi | 124 | 14.79 | 3.67 | 14.48 | 26.4 | 83.8 |
| Aydınlatma & Mum | 39 | 13.49 | 4.36 | 13.13 | 30.3 | 142.7 |
| Ev Dekorasyonu | 99 | 12.79 | 4.07 | 12.15 | 32.1 | 92.7 |
| Çanta & Saklama | 97 | 11.76 | 4.02 | 11.28 | 35.0 | 126.0 |
| Diğer | 59 | 11.48 | 3.47 | 11.51 | 35.5 | 52.5 |
| Mutfak & Sofra | 147 | 11.37 | 3.95 | 10.77 | 36.5 | 104.0 |
| Oyuncak & Çocuk | 24 | 10.23 | 4.78 | 8.81 | 42.8 | 73.2 |
| Yılbaşı & Sezonluk | 11 | 5.18 | 1.36 | 5.01 | 75.8 | 96.0 |

### 4.2 Stok devir hızı nasıl hesaplandı?
Veri setinde stok seviyesi bulunmadığı için 600 ürünün her biri için **haftalık gözden geçirmeli hedef stok (order-up-to) politikası**
simüle edildi. Her hafta hedef stok = son 4 hafta ortalaması × (tedarik + 1) + güvenlik stoğu olarak belirlendi, aradaki fark sipariş
edildi ve sipariş tedarik süresi sonunda stoğa eklendi.
**Stok devir hızı = yıllık satış / ortalama stok** formülüyle hesaplandı. Simülasyonda talebin ortalama %92–96'sı karşılandı.

### 4.3 Bulgular
- **Yılbaşı & Sezonluk** ürünler yılın büyük bölümünde az satıldığı için en düşük devir hızına (5.2) ve en uzun stokta kalma süresine (~76 gün) sahip.
- **Kırtasiye & Hediye Paketi** ürünleri en hızlı dönen gruptur (14.8). Tedarik süresi de kısa olduğu için düşük stokla yönetilebilir.
- **Mevsimsellik** belirgindir: Eylül–Kasım aylarında tüm gruplarda talep artar, Aralık sonu ve Ocak'ta sert bir düşüş yaşanır.
- **Korelasyon:** Stok ihtiyacıyla en güçlü ilişkili özellikler son 8 hafta ortalaması (0.75), son 4 hafta ortalaması (0.75),
  son 12 hafta ortalaması (0.74) ve geçen yılın aynı dönemi (0.72). Tedarik süresinin korelasyonu 0.20'dir, çünkü ufuk uzadıkça ihtiyaç artar.
- **Dağılım:** Talep ve stok ihtiyacı sağa çarpık dağılır (medyan 173, ortalama 322, maksimum 15.215).
- **ABC analizi:** Cironun %80'ini 249 ürün (A sınıfı), sonraki %15'ini 184 ürün (B), kalan %5'ini 167 ürün (C) oluşturur.

Grafikler [Asama3_EDA/grafikler](Asama3_EDA/grafikler/) klasöründe ve web arayüzünün "İstatistik & EDA" sekmesinde yer alır.

## 5. Modelleme ([Asama4_Modelleme](Asama4_Modelleme/))

### 5.1 Kurulum
- **Zamana göre bölme:** Son %20 hafta test verisi olarak ayrıldı (20.07.2026 – 23.11.2026, 10.617 satır). Eğitim verisinin hedefleri test
  dönemine taşmasın diye aradaki 5 hafta boşluk olarak bırakıldı (eğitim: 40.800 satır). Veriyi rastgele bölmek geleceğin bilgisini
  geçmişe sızdıracağından tercih edilmedi.
- **Hız modeli:** Modeller doğrudan stok ihtiyacını değil, **haftalık ortalama talep hızını** (ihtiyaç / ufuk) öğrenir. Tahmin ufukla
  çarpılarak stok ihtiyacına çevrilir. Böylece farklı tedarik sürelerine sahip ürünler aynı ölçekte öğrenilir.
- **Ön işleme:** Sayısal özelliklere StandardScaler, ürün grubuna One-Hot Encoding uygulandı (scikit-learn Pipeline + ColumnTransformer).

### 5.2 Modeller
| Model | Açıklama |
|---|---|
| **Doğrusal Regresyon** | Özellikler ile hedef arasında doğrusal ilişki varsayar. Hızlı ve yorumlanabilir. |
| **Polinomsal Regresyon** | 2. dereceden polinom terimleri (etkileşimler ve kareler) + Ridge düzenlileştirme. Doğrusal olmayan ilişkileri yakalar. |
| **KNN Regresyon** | Benzer geçmişe sahip k en yakın ürün-haftanın ortalamasını alır. Parametrik varsayımı yoktur. |
| *Basit kural (referans)* | Son 8 hafta ortalaması × ufuk. Modellerin anlamlı olup olmadığını görmek için kıyas noktası. |

## 6. Değerlendirme ve İyileştirme ([Asama5_Degerlendirme](Asama5_Degerlendirme/))

### 6.1 Metrikler
- **RMSE:** büyük hataları daha çok cezalandırır (adet)
- **MAE:** ortalama mutlak hata (adet)
- **R²:** açıklanan varyans oranı
- **WAPE:** toplam mutlak hata / toplam talep (%)

### 6.2 Cross-Validation
Zaman serisinde standart K-Fold kullanılamaz, çünkü geleceği kullanarak geçmişi tahmin etmiş olur. Bunun yerine **5 katlı,
genişleyen pencereli zaman serisi CV** uygulandı. Eğitim verisinin ilk 1/3'ü yalnızca eğitimde kullanıldı. Her katta model, doğrulama
haftalarından önceki tüm veriyle eğitildi ve aradaki 5 hafta boşluk bırakıldı.

### 6.3 İyileştirme adımları
1. **Hiperparametre ayarı (GridSearchCV, aynı zaman serisi katlarıyla):**
   Ridge alpha değerleri {0.1, 1, 10, 100} / {1, 10, 100, 1000, 3000}, KNN için k ∈ {5, 10, 20, 30, 50} ve ağırlık ∈ {uniform, distance} denendi.
2. **Aykırı özellik kırpma:** Polinomsal ve KNN modellerinde özellikler eğitim verisinin %0.5–%99.5 yüzdelikleri arasına kırpıldı.
3. **İş kuralı:** Tahmin edilen haftalık hız, ürünün bilinen en yüksek ortalamasının 3 katını aşamaz.
4. **Denenip reddedilen yöntem:** Hedefte log dönüşümü. Bu dönüşüm ortalama yerine medyana yakın tahmin ürettiği için stok ihtiyacını
   sistematik olarak düşük tahmin etti ve RMSE'yi artırdı (örneğin doğrusal model 288 → 416), bu yüzden kullanılmadı.
   Doğrusal modelde özellik kırpma da sezon zirvelerini bastırdığı için uygulanmadı.

### 6.4 Sonuçlar

| Model | Sürüm | RMSE | MAE | R² | WAPE | CV RMSE | CV R² (ort ± std) | Parametreler |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Basit kural | Referans | 313.8 | 142.7 | 0.685 | %43.3 | – | – | – |
| Doğrusal Regresyon | Temel | 288.0 | 143.5 | 0.735 | %43.5 | 312.3 | 0.505 ± 0.296 | – |
| Doğrusal (Ridge) | İyileştirilmiş | 288.0 | 143.2 | 0.735 | %43.4 | 311.6 | 0.507 ± 0.298 | alpha=100 |
| Polinomsal | Temel | 303.2 | 151.3 | 0.706 | %45.9 | 1036.4 | −7.777 ± 13.019 | – |
| Polinomsal | İyileştirilmiş | 308.9 | 141.7 | 0.695 | %43.0 | 317.8 | 0.495 ± 0.263 | alpha=3000 |
| KNN | Temel | 331.2 | 161.9 | 0.649 | %49.1 | 333.0 | 0.446 ± 0.309 | k=5 |
| **KNN** | **İyileştirilmiş** | 311.4 | 149.7 | 0.690 | %45.4 | **308.3** | **0.544 ± 0.208** | k=50, distance |

### 6.5 Yorum
- **Model seçimi:** Test verisi model seçiminde kullanılmadı, seçim **CV RMSE** değerine göre yapıldı. En düşük CV RMSE (308.3) ve
  en kararlı CV R² (en düşük standart sapma) **İyileştirilmiş KNN Regresyon** modeline ait olduğu için bu model seçildi.
- **Test sonucu:** Doğrusal regresyon test döneminde biraz daha iyi sonuç verdi (R² 0.735). Test dönemi (Temmuz–Kasım) güçlü bir sezon
  artışı içerdiğinden doğrusal model bu dönemde avantaj sağladı. Farkın küçük olması iki modelin de kullanılabilir olduğunu gösteriyor.
  Doğru metodoloji gereği seçim CV'ye göre yapıldı.
- **İyileştirmenin etkisi:**
  - KNN: CV R² 0.440 → 0.544, test RMSE 331.2 → 311.4. k=5 gürültüye çok duyarlıydı, k=50 ve mesafe ağırlığı daha genelleyici oldu.
  - Polinomsal: Temel model bazı katlarda aşırı uç tahminler üretti (CV R² −7.7). Kırpma ve güçlü düzenlileştirme sonrasında CV R²
    0.49'a çıktı. Bu, polinom modellerin dışdeğerlemede ne kadar kararsız olabileceğini gösteriyor.
  - Doğrusal: Model zaten basit olduğu için düzenlileştirme kayda değer fark yaratmadı.
- **Basit kurala göre kazanç:** En iyi modeller RMSE'yi basit kurala göre %1–8 oranında düşürüyor.
- **CV 3. kat (Aralık 2025 – Ocak 2026):** Tüm modellerde R² sıfıra yakın çıktı. Yılbaşı sonrası talep aniden düştüğü için geçmiş
  ortalamaya dayanan tüm yöntemler bu dönemde fazla tahmin yapıyor. Bu, stok planlamasında sezon sonu dönemlerin özel ilgi gerektirdiğini gösteriyor.
- **Grup bazında hata:** En iyi tahmin Çanta & Saklama (R² 0.75) ve Mutfak & Sofra (0.69) gruplarında, en zayıf tahmin düzensiz satılan
  Kırtasiye (0.34) ve Diğer (0.37) gruplarında elde edildi.

## 7. API ve Web Uygulaması ([Asama6_API](Asama6_API/), [Asama7_Web_Demo](Asama7_Web_Demo/), [Asama8_Rafta_Uygulamasi](Asama8_Rafta_Uygulamasi/))

**FastAPI** ile geliştirilen servis şu uç noktaları sunar:

| Uç nokta | Açıklama |
|---|---|
| `POST /api/tahmin` | Mevcut stok ve satış hızına göre sipariş miktarı, güvenlik stoğu, stok yetme süresi, durum ve tahmini etkileyen faktörler |
| `GET /api/panel` | Özet göstergeler, haftalık satış trendi, kategori × durum dağılımı, öncelikli ürünler |
| `GET /api/siparis-plani` | 600 ürünün tamamı için sipariş planı (acil / sipariş ver / yeterli) |
| `GET /api/urunler?q=` | Ürün arama |
| `GET /api/urun/{kod}` | Ürün kartı: güncel durum, son 52 haftalık satış, sipariş önerisi |
| `GET /api/kategoriler` | Kategori istatistikleri, aylık mevsimsellik, ciro, ABC/Pareto |
| `GET /api/model` | Model değerlendirme sonuçları ve grafik verileri |
| `GET /api/saglik` | Servis durumu |
| `GET /docs` | Swagger dokümantasyonu |

İki kullanım modu vardır:
- **Ürün kodu ile:** Ürünün gerçek geçmiş özellikleri (4/8/12 hafta ortalamaları, geçen yıl aynı dönem vb.) kullanılır.
- **Manuel giriş:** Ürün grubu ve haftalık satış hızı girilir, diğer özellikler grup ortalamalarından türetilir.

Girdiler Pydantic ile doğrulanır. Örneğin negatif stok girildiğinde veya ürün grubu eksik olduğunda anlamlı bir hata mesajı döner.

**Örnek istek ve yanıt:**
```json
POST /api/tahmin
{"urun_grubu": "Mutfak & Sofra", "mevcut_stok": 300, "haftalik_satis_hizi": 120, "tedarik_suresi_hafta": 3}

→ {"ufuk_hafta": 4, "tahmini_haftalik_talep": 134.8, "stok_ihtiyaci": 539.1, "guvenlik_stogu": 382.6,
   "hedef_stok": 921.7, "siparis_miktari": 622, "stok_yetme_suresi_gun": 15.6, "durum": "ACİL SİPARİŞ", ...}
```

### 7.1 Rafta uygulaması
Aşama 7'deki ilk demo arayüzü (`/v1`), Aşama 8'de **Rafta** adlı, gerçek bir ürün gibi kullanılabilecek bir stok ve sipariş planlama
uygulamasına dönüştürüldü. Uygulamanın sayfaları:

| Sayfa | İçerik |
|---|---|
| Genel Bakış | Acil sipariş sayısı, önerilen sipariş tutarı, stok devir hızı, satış trendi, stok durumu dağılımı, öncelikli ürünler |
| Sipariş Planı | 600 ürün için filtrelenebilir ve sıralanabilir sipariş tablosu, CSV dışa aktarma |
| Ürün Kartı | Son 52 haftalık satış, tahmin ve belirsizlik aralığı, sipariş önerisi ve öneriyi açıklayan faktörler |
| Sipariş Hesapla | Katalogdan ya da elle girilen bilgilerle sipariş hesabı ve hesabın adım adım dökümü |
| Kategori Analizi | Stok devir hızı (ortalama, std), aylık mevsimsellik, ciro payı, ABC/Pareto, korelasyon |
| Tahmin Modeli | Model karşılaştırması, zaman serisi CV, gerçek ve tahmin, hata dağılımı, KNN k seçimi |
| Hesaplama Geçmişi | Tarayıcıda saklanan hesaplamalar, CSV dışa aktarma |
| Hakkında | Çalışma mantığı, formüller, veri, varsayımlar ve sınırlar |

Servis seviyesi (%90 / %95 / %99) üst çubuktan seçilir ve tüm sayfalar buna göre yeniden hesaplanır. 600 ürünün sipariş planı,
model tahminleri vektörel yapılarak tek seferde yaklaşık 0,2 saniyede hesaplanır.

## 8. Kısıtlar ve Geliştirme Önerileri
- Tedarik süresi ve stok seviyeleri veri setinde bulunmadığı için varsayım ve simülasyonla üretildi. Gerçek bir ERP verisiyle bu kısım daha gerçekçi hale gelir.
- Veri yalnızca 2 yıllık olduğu için mevsimsellik özelliği sınırlı ölçüde öğrenilebiliyor.
- Ek modeller (Random Forest, Gradient Boosting) ve tatil/kampanya takvimi gibi dış değişkenler doğruluğu artırabilir.
- Ürün grupları anahtar kelimeyle belirlendi. Metin sınıflandırma ile daha iyi gruplama yapılabilir.

## 9. Çalıştırma
```bash
pip install -r requirements.txt
python run_all.py
python -m uvicorn Asama6_API.main:app --reload    # Rafta: http://127.0.0.1:8000 · ilk demo: /v1
```

## Kaynak
Chen, D. (2019). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D
