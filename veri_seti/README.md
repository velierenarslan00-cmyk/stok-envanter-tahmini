# Veri Seti: Online Retail II

| | |
|---|---|
| **Kaynak** | [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii) |
| **Dosya** | `online_retail_II.xlsx` (~45 MB, iki sayfa: 2009-2010 ve 2010-2011) |
| **İçerik** | İngiltere merkezli çevrimiçi bir hediyelik eşya toptancısının tüm satış işlemleri |
| **Dönem** | 01.12.2009 – 09.12.2011 |
| **Boyut** | 1.067.371 satır, 8 sütun, 5.305 ürün, 43 ülke |
| **Lisans** | CC BY 4.0 |

## Sütunlar
| Sütun | Açıklama |
|---|---|
| Invoice | Fatura numarası ("C" ile başlıyorsa iptal) |
| StockCode | Ürün kodu |
| Description | Ürün adı |
| Quantity | Adet (negatifse iade/düzeltme) |
| InvoiceDate | İşlem tarihi ve saati |
| Price | Birim fiyat (£) |
| Customer ID | Müşteri numarası |
| Country | Ülke |

## Neden bu veri seti?
- **Gerçek veri.** Sentetik değil, gerçek bir işletmenin iki yıllık satış hareketleri.
- **Gerçek hatalar içeriyor.** Tekrar eden kayıtlar, iptaller, negatif miktarlar, sıfır fiyatlar ve eksik değerler sayesinde
  veri temizleme adımı gerçekten anlamlı oluyor.
- **Mevsimsellik içeriyor.** Noel öncesinde belirgin bir talep zirvesi var.
- İki yıllık veri, "geçen yılın aynı dönemi" özelliğinin kullanılmasına imkân veriyor.

Excel dosyası büyük olduğu için depoya eklenmedi. `python Asama1_Veri_Yukleme/veri_yukle.py` komutu dosyayı bu klasöre otomatik indirir.

**Atıf:** Chen, D. (2019). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D

## Projede uyarlama
Ham veri orijinal hâliyle kullanılır. Aşama 2'de veri Türkiye pazarına uyarlanır: tarihler 783 hafta (~15 yıl) ileri kaydırılır,
ürün adları Türkçeleştirilir, fiyatlar TL'ye çevrilir. Satış adetleri değişmez. Ayrıntılar: [RAPOR.md §2.1](../RAPOR.md).
