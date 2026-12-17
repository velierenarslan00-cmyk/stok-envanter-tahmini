# Aşama 2: Veri Hazırlama

## Ne yapıldı?
1. **Hatalı ve eksik stok hareketleri temizlendi.**
2. İşlem verisi **ürün-hafta bazında talebe** dönüştürüldü.
3. Ürün açıklamalarından **8 ürün grubu** çıkarıldı ve **tedarik süresi** atandı.
4. **Geçmiş dönem tüketim ortalaması** özellikleri ve **hedef değişken** üretildi.
5. **Stok simülasyonu** ile her ürünün stok devir hızı hesaplandı (Aşama 3'te kullanılır).

## Temizlik adımları
| Adım | İşlem | Etkilenen |
|---|---|---:|
| Tekrar eden kayıtlar | Birebir aynı satırlar silindi | 34.335 |
| İptal / iade faturaları | "C" ile başlayan faturalar tüketim sayılmadı | 19.104 |
| Negatif / sıfır miktar | Hasar, kayıp, sayım düzeltmesi gibi hareketler çıkarıldı | 3.393 |
| Sıfır / negatif fiyat | Hatalı fiyat girişleri çıkarıldı | 2.626 |
| Ürün olmayan kodlar | Kargo (POST), banka ücreti, manuel düzeltme (M), test, hediye çeki | 4.699 |
| Eksik haftalık hareketler | Satış olmayan ürün-haftalar 0 talep olarak tamamlandı | 8.227 |
| Aykırı talep değerleri | Ürün bazında Q3 + 3·IQR üstü değerler sınıra kırpıldı | 1.924 |
| Yetersiz geçmiş / gelecek | İlk 12 hafta ve hedefi hesaplanamayan son haftalar | 8.583 |

Eksik ürün açıklamalarının tamamı fiyatı 0 olan satırlardaydı ve o adımda temizlendi.

Sonuç: haftaların en az %60'ında satılan ürünlerden en çok satan **600 ürün × 106 hafta**, toplam **55.017 model gözlemi**.

## Üretilen özellikler
| Özellik | Açıklama |
|---|---|
| `ort_4h`, `ort_8h`, `ort_12h` | Son 4, 8, 12 haftanın ortalama tüketimi (tüketim hızı) |
| `onceki_hafta` | İçinde bulunulan haftanın satışı |
| `std_8h` | Son 8 haftanın standart sapması |
| `satis_sikligi_12h` | Son 12 haftada satış olan haftaların oranı |
| `trend` | Kısa / uzun dönem ortalama oranı |
| `gecen_yil_ayni_donem` | Geçen yıl aynı haftaların ortalaması (mevsimsellik) |
| `hafta_sin`, `hafta_cos` | Yılın haftasının döngüsel kodlaması (mevsimsellik) |
| `tedarik_suresi_hafta` | Tedarik süresi |
| `urun_grubu`, `birim_fiyat` | Ürün grubu ve medyan fiyat |

**Hedef değişken:** `stok_ihtiyaci` = önümüzdeki (tedarik süresi + 1 hafta) dönemdeki toplam talep.

**Tedarik süresi varsayımı:** Veri setinde tedarik süresi yok. Grup bazında 1–4 hafta atandı ve ürün koduna göre sabit ±1 hafta sapma eklendi.

## Dosyalar
| Dosya | Açıklama |
|---|---|
| `hazirlama.py` | Hazırlama kodu |
| `temizlik_raporu.json` | Her temizlik adımının sayısal raporu |
| `islenmis_veri/haftalik_talep.pkl` | 600 ürün × 106 haftalık talep |
| `islenmis_veri/model_verisi.pkl` | Özellikler + hedef (modelleme verisi) |
| `islenmis_veri/urunler.pkl` | Ürün bilgileri, grup, tedarik süresi, stok devir hızı |
| `islenmis_veri/son_durum.pkl` | Her ürünün son haftadaki özellikleri (API için) |

## Çalıştırma
```bash
python Asama2_Veri_Hazirlama/hazirlama.py
```

## Yerelleştirme (Türkiye pazarına uyarlama)
Veri, Türkiye pazarına uyarlanmıştır. Bu bir **yerelleştirme** işlemidir; **satış adetleri ve satışların zamanlaması değiştirilmemiştir**:

| Dönüşüm | Yöntem |
|---|---|
| Tarihler | Tüm tarihler **783 hafta (~15 yıl)** ileri kaydırıldı: 2009-12 → 2024-12, 2011-12 → 2026-12. Tam hafta kaydırıldığı için haftanın günleri ve yılbaşı sezonu korunur. |
| Ürün adları | 600 ürünün İngilizce açıklaması Türkçeleştirildi ([urun_adlari_tr.csv](urun_adlari_tr.csv)). İngiltere'ye özgü temalar uyarlandı (Union Jack → bayrak desenli, London → İstanbul, Christmas → Yılbaşı). Ürün grupları orijinal İngilizce adlardan belirlenir. |
| Fiyatlar | £ fiyatları **× 100** ile TL'ye çevrildi (yaklaşık 57 TL/£ kur × 1,75 fiyat artışı ve perakende marjı) ve 41,90 / 129,90 gibi mağaza fiyatlarına yuvarlandı. Ürünler arasındaki fiyat oranları korunur. |

Dönüşüm ayarları `config.py` dosyasındadır (`TARIH_KAYDIRMA_HAFTA`, `FIYAT_CARPANI`). Ham veri ve Aşama 1 özeti orijinal hâliyle kalır.
