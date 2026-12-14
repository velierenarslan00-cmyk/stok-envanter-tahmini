"""Tüm hattı sırayla çalıştırır: Aşama 1 → 5. Ardından web arayüzü (Aşama 6-7) başlatılabilir.

Çalıştırma: python run_all.py
"""
import time

import config  # noqa: F401  (aşama klasörlerini arama yoluna ekler)
import veri_yukle      # Asama1_Veri_Yukleme
import hazirlama       # Asama2_Veri_Hazirlama
import eda             # Asama3_EDA
import modeller        # Asama4_Modelleme
import degerlendirme   # Asama5_Degerlendirme

ADIMLAR = [
    ("Aşama 1 · Veri yükleme", veri_yukle.calistir),
    ("Aşama 2 · Veri hazırlama", hazirlama.calistir),
    ("Aşama 3 · İstatistik ve EDA", eda.calistir),
    ("Aşama 4 · Temel modeller", modeller.calistir),
    ("Aşama 5 · Değerlendirme ve iyileştirme", degerlendirme.calistir),
]

if __name__ == "__main__":
    for ad, adim in ADIMLAR:
        t = time.time()
        print(f"\n=== {ad} ===")
        adim()
        print(f"({time.time() - t:.0f} sn)")
    print("\nBitti. Web arayüzü için: python -m uvicorn Asama6_API.main:app --reload")
