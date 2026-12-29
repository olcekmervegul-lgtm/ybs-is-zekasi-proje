"""
Modeli ve ayarlar dosyasını sıfırdan yükleyip örnek müşterilerle dener.

Ne kontrol eder?
1. models/segment_model.joblib ve models/model_config.json dosyaları açılıyor mu?
2. Ayarlar dosyasındaki değerler (sütunlar, ölçekleyici, küme sayısı, küme merkezleri) modelle aynı mı?
3. Örnek müşteriler beklenen segmente düşüyor mu?
4. Yalnızca ayarlar dosyasındaki sayılarla yapılan tahmin, modelin tahminiyle aynı mı?

Çalıştırma (repo ana klasöründen):
    python scripts/model_yukle_test.py
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "segment_model.joblib"
CONFIG_PATH = ROOT / "models" / "model_config.json"

# Örnek müşteriler ve beklenen segmentleri
ORNEKLER = [
    ({"recency_days": 30, "frequency": 9, "monetary": 25000}, "Sadık Yüksek Harcayanlar"),
    ({"recency_days": 700, "frequency": 3, "monetary": 8000}, "Uzun Süredir Pasif"),
    ({"recency_days": 150, "frequency": 3, "monetary": 8000}, "Düşük Harcamalı Müşteriler"),
    ({"recency_days": 150, "frequency": 6, "monetary": 16000}, "Düzenli Orta Segment"),
]

hatalar = []


def kontrol(kosul, mesaj):
    print(("  [OK]   " if kosul else "  [HATA] ") + mesaj)
    if not kosul:
        hatalar.append(mesaj)


print("1) Dosyalar yükleniyor")
bundle = joblib.load(MODEL_PATH)
with open(CONFIG_PATH, encoding="utf-8") as f:
    cfg = json.load(f)
pipeline = bundle["pipeline"]
scaler = pipeline.named_steps["scaler"]
kmeans = pipeline.named_steps["kmeans"]
kontrol(True, f"{MODEL_PATH.name} ve {CONFIG_PATH.name} açıldı")
kontrol(bundle["sklearn_version"] == sklearn.__version__,
        f"scikit-learn sürümü aynı (model: {bundle['sklearn_version']}, bu bilgisayar: {sklearn.__version__})")

print("2) Ayarlar dosyası modelle tutarlı mı?")
kontrol(cfg["features"] == bundle["features"], f"Sütunlar ve sırası aynı: {cfg['features']}")
kontrol(cfg["kmeans"]["n_clusters"] == kmeans.n_clusters, f"Küme sayısı aynı: {kmeans.n_clusters}")
mean = np.array([cfg["scaler"]["mean"][c] for c in cfg["features"]])
scale = np.array([cfg["scaler"]["scale"][c] for c in cfg["features"]])
centers = np.array(cfg["kmeans"]["cluster_centers_scaled"])
kontrol(np.allclose(mean, scaler.mean_, rtol=1e-5), "Ölçekleyici ortalamaları aynı")
kontrol(np.allclose(scale, scaler.scale_, rtol=1e-5), "Ölçekleyici standart sapmaları aynı")
kontrol(np.allclose(centers, kmeans.cluster_centers_, atol=1e-5), "Küme merkezleri aynı")
kontrol({int(k): v for k, v in cfg["segment_names"].items()} == bundle["segment_names"], "Segment isimleri aynı")

print("3) Örnek müşteriler")
df = pd.DataFrame([o for o, _ in ORNEKLER])
tahmin = pipeline.predict(df[bundle["features"]])
for (ornek, beklenen), kume in zip(ORNEKLER, tahmin):
    sonuc = bundle["segment_names"][int(kume)]
    kontrol(sonuc == beklenen, f"{ornek} -> {sonuc}")

print("4) Yalnızca ayarlar dosyasıyla tahmin")
z = (df[cfg["features"]].values - mean) / scale
tahmin_cfg = np.argmin(((z[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2), axis=1)
kontrol((tahmin_cfg == tahmin).all(), "Ayarlar dosyasıyla yapılan tahmin modelin tahminiyle aynı")

print()
if hatalar:
    print(f"SONUÇ: {len(hatalar)} kontrol başarısız.")
    sys.exit(1)
print("SONUÇ: Tüm kontroller geçti. Model ve ayarlar dosyası sıfırdan yüklenip kullanılabiliyor.")
