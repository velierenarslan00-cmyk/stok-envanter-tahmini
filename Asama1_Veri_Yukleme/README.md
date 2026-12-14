# Aşama 1: Veri Yükleme ve İlk İnceleme

## Ne yapıldı?
- UCI Online Retail II veri seti indirildi ve iki Excel sayfası tek bir tabloda birleştirildi.
- Excel'in her seferinde okunması 1-2 dakika sürdüğü için veri hızlı okunan bir formata (`veri_seti/ara/ham_veri.pkl`) kaydedildi.
- Ham verinin kalitesi incelendi ve özeti çıkarıldı.

## Dosyalar
| Dosya | Açıklama |
|---|---|
| `veri_yukle.py` | İndirme, okuma ve özet çıkarma kodu |
| `ham_veri_ozeti.json` | Ham verinin özeti |

## Ham veride tespit edilen sorunlar
| Sorun | Satır sayısı |
|---|---:|
| Toplam satır | 1.067.371 |
| Tekrar eden satır | 34.335 |
| Negatif / sıfır miktar | 22.950 |
| İptal faturası ("C" ile başlayan) | 19.494 |
| Sıfır / negatif fiyat | 6.207 |
| Eksik ürün açıklaması | 4.382 |
| Eksik müşteri numarası | 243.007 |

Bu sorunlar Aşama 2'de temizlenir.

## Çalıştırma
```bash
python Asama1_Veri_Yukleme/veri_yukle.py
```
