# Aşama 6: API

Mevcut stok ve satış hızı verileriyle **sipariş edilmesi gereken miktarı** döndüren FastAPI servisi.

## Hesaplama
```
stok ihtiyacı    = model tahmini (önümüzdeki tedarik süresi + 1 hafta için)
güvenlik stoğu   = z × σ_haftalık × √(ufuk)        z: %90 → 1.28, %95 → 1.65, %99 → 2.33
hedef stok       = stok ihtiyacı + güvenlik stoğu
sipariş miktarı  = max(0, hedef stok − eldeki stok − yoldaki sipariş)
```
**Durum:** Eldeki stok tedarik süresince yetmiyorsa → `ACİL SİPARİŞ`, sipariş gerekiyorsa → `SİPARİŞ VER`, aksi halde → `STOK YETERLİ`.

## Uç noktalar
| Uç nokta | Açıklama |
|---|---|
| `POST /api/tahmin` | Sipariş miktarı, güvenlik stoğu, stok yetme süresi, durum |
| `GET /api/siparis-listesi` | 600 ürün için önceliklendirilmiş sipariş listesi |
| `GET /api/urunler?q=` | Ürün arama |
| `GET /api/urun/{kod}` | Ürünün güncel durumu ve 52 haftalık satış geçmişi |
| `GET /api/ozet` | Temizlik, EDA ve model sonuçları |
| `GET /docs` | Swagger dokümantasyonu |

İki kullanım modu vardır:
- **Ürün kodu ile:** Ürünün gerçek geçmiş özellikleri kullanılır.
- **Manuel giriş:** Ürün grubu ve haftalık satış hızı girilir, diğer özellikler grup ortalamalarından türetilir.

Girdiler Pydantic ile doğrulanır. Negatif stok veya eksik alan girildiğinde anlamlı bir hata mesajı döner.

## Örnek
```bash
curl -X POST http://127.0.0.1:8000/api/tahmin -H "Content-Type: application/json" \
  -d '{"urun_grubu": "Mutfak & Sofra", "mevcut_stok": 300, "haftalik_satis_hizi": 120, "tedarik_suresi_hafta": 3}'
```
```json
{"ufuk_hafta": 4, "tahmini_haftalik_talep": 134.8, "stok_ihtiyaci": 539.1, "guvenlik_stogu": 382.6,
 "hedef_stok": 921.7, "siparis_miktari": 622, "stok_yetme_suresi_gun": 15.6, "durum": "ACİL SİPARİŞ", "...": "..."}
```

## Çalıştırma
```bash
python -m uvicorn Asama6_API.main:app --reload
```
API dokümantasyonu: http://127.0.0.1:8000/docs
