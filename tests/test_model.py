"""
Segmentasyon modeli için otomatik testler (pytest).

Ne test edilir?
- Model ve ayarlar dosyası açılıyor mu, içindekiler eksiksiz mi?
- Model 3 sütunu doğru sırayla bekliyor ve her zaman 4 segmentten birini veriyor mu?
- Örnek müşteriler beklenen segmente düşüyor mu?
- Uç değerlerde (0 gün, çok yüksek harcama vb.) hata vermeden çalışıyor mu?
- Aynı müşteri için her seferinde aynı sonucu veriyor mu?
- Eksik sütun verilirse hata veriyor mu?
- Uygulamadaki 3.000 müşterilik örneklemde model, kayıtlı segmentlerle aynı sonucu veriyor mu?
- Uygulamanın kullandığı segment özetinde paylar toplamı %100 mü?

Çalıştırma (repo ana klasöründen):
    pip install pytest
    pytest -v
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
import sklearn

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "segment_model.joblib"
CONFIG_PATH = ROOT / "models" / "model_config.json"
SAMPLE_PATH = ROOT / "app" / "data" / "customer_sample.csv"
SUMMARY_PATH = ROOT / "app" / "data" / "segment_summary.csv"

FEATURES = ["recency_days", "frequency", "monetary"]
SEGMENTS = {
    "Sadık Yüksek Harcayanlar",
    "Düzenli Orta Segment",
    "Düşük Harcamalı Müşteriler",
    "Uzun Süredir Pasif",
}


# ---------------------------------------------------------------------------
# Ortak hazırlık: model ve ayarlar dosyası bir kez yüklenir
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def bundle():
    return joblib.load(MODEL_PATH)


@pytest.fixture(scope="module")
def config():
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def predict_names(bundle, rows):
    """Müşteri listesini (sözlükler) alır, segment isimlerini döndürür."""
    df = pd.DataFrame(rows)[bundle["features"]]
    return [bundle["segment_names"][int(k)] for k in bundle["pipeline"].predict(df)]


# ---------------------------------------------------------------------------
# 1. Dosyalar ve içerik
# ---------------------------------------------------------------------------
def test_model_dosyalari_var():
    assert MODEL_PATH.exists(), "models/segment_model.joblib bulunamadı"
    assert CONFIG_PATH.exists(), "models/model_config.json bulunamadı"


def test_model_paketi_eksiksiz(bundle):
    for anahtar in ["pipeline", "features", "segment_names", "segment_actions", "sklearn_version"]:
        assert anahtar in bundle, f"Model paketinde '{anahtar}' eksik"


def test_sklearn_surumu_ayni(bundle):
    # Farklı sürümde kaydedilen model uyarı verebilir veya farklı sonuç üretebilir
    assert bundle["sklearn_version"] == sklearn.__version__


def test_sutunlar_ve_sirasi(bundle, config):
    assert bundle["features"] == FEATURES
    assert config["features"] == FEATURES


def test_dort_segment_ve_aksiyon(bundle, config):
    assert bundle["pipeline"].named_steps["kmeans"].n_clusters == 4
    assert config["kmeans"]["n_clusters"] == 4
    assert set(bundle["segment_names"].values()) == SEGMENTS
    # Her segmentin bir pazarlama aksiyonu olmalı
    assert set(bundle["segment_actions"].keys()) == SEGMENTS
    assert all(len(a) > 10 for a in bundle["segment_actions"].values())


def test_ayarlar_dosyasi_modelle_ayni(bundle, config):
    scaler = bundle["pipeline"].named_steps["scaler"]
    kmeans = bundle["pipeline"].named_steps["kmeans"]
    mean = [config["scaler"]["mean"][c] for c in FEATURES]
    scale = [config["scaler"]["scale"][c] for c in FEATURES]
    assert np.allclose(mean, scaler.mean_, rtol=1e-5)
    assert np.allclose(scale, scaler.scale_, rtol=1e-5)
    assert np.allclose(config["kmeans"]["cluster_centers_scaled"], kmeans.cluster_centers_, atol=1e-5)


# ---------------------------------------------------------------------------
# 2. Tahminler
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "musteri, beklenen",
    [
        ({"recency_days": 30, "frequency": 9, "monetary": 25000}, "Sadık Yüksek Harcayanlar"),
        ({"recency_days": 150, "frequency": 6, "monetary": 16000}, "Düzenli Orta Segment"),
        ({"recency_days": 150, "frequency": 3, "monetary": 8000}, "Düşük Harcamalı Müşteriler"),
        ({"recency_days": 700, "frequency": 3, "monetary": 8000}, "Uzun Süredir Pasif"),
    ],
    ids=["sadik", "duzenli", "dusuk_harcamali", "pasif"],
)
def test_ornek_musteriler(bundle, musteri, beklenen):
    assert predict_names(bundle, [musteri])[0] == beklenen


@pytest.mark.parametrize(
    "musteri",
    [
        {"recency_days": 0, "frequency": 1, "monetary": 0},          # en küçük değerler
        {"recency_days": 1500, "frequency": 30, "monetary": 100000},  # uygulamadaki en büyük değerler
        {"recency_days": 1350, "frequency": 1, "monetary": 110},      # verideki en uç pasif müşteri
    ],
    ids=["en_kucuk", "en_buyuk", "uc_pasif"],
)
def test_uc_degerlerde_calisir(bundle, musteri):
    sonuc = predict_names(bundle, [musteri])[0]
    assert sonuc in SEGMENTS


def test_her_zaman_gecerli_segment(bundle):
    # 1.000 rastgele müşteri: her biri 4 segmentten birine düşmeli
    rng = np.random.default_rng(42)
    rows = pd.DataFrame({
        "recency_days": rng.integers(0, 1500, 1000),
        "frequency": rng.integers(1, 30, 1000),
        "monetary": rng.uniform(0, 100000, 1000),
    })
    kumeler = bundle["pipeline"].predict(rows[FEATURES])
    assert set(np.unique(kumeler)) <= {0, 1, 2, 3}


def test_ayni_girdi_ayni_sonuc(bundle):
    musteri = {"recency_days": 90, "frequency": 5, "monetary": 12000}
    sonuclar = {predict_names(bundle, [musteri])[0] for _ in range(5)}
    assert len(sonuclar) == 1


def test_eksik_sutun_hata_verir(bundle):
    eksik = pd.DataFrame([{"recency_days": 30, "frequency": 9}])
    with pytest.raises(Exception):
        bundle["pipeline"].predict(eksik)


def test_harcama_artinca_pasif_olmayan_musteri_yukselir(bundle):
    # Aynı sıklık ve yakın tarihte, harcama arttıkça segment "daha değerli" hale gelmeli
    dusuk, yuksek = predict_names(bundle, [
        {"recency_days": 100, "frequency": 6, "monetary": 5000},
        {"recency_days": 100, "frequency": 6, "monetary": 30000},
    ])
    assert dusuk == "Düşük Harcamalı Müşteriler"
    assert yuksek == "Sadık Yüksek Harcayanlar"


# ---------------------------------------------------------------------------
# 3. Model ile kayıtlı veriler tutarlı mı?
# ---------------------------------------------------------------------------
def test_ornekleme_kayitli_segmentlerle_ayni(bundle):
    # Uygulamadaki 3.000 gerçek müşteri: model bugün de aynı segmenti vermeli
    sample = pd.read_csv(SAMPLE_PATH)
    tahmin = predict_names(bundle, sample[FEATURES].to_dict("records"))
    uyum = (pd.Series(tahmin) == sample["segment_name"]).mean()
    assert uyum == 1.0, f"Uyum oranı %{uyum * 100:.2f}"


def test_segment_ozeti_paylar_toplami_100():
    summary = pd.read_csv(SUMMARY_PATH)
    assert len(summary) == 4
    assert set(summary["segment_name"]) == SEGMENTS
    assert abs(summary["customer_share_pct"].sum() - 100) <= 0.5
    assert abs(summary["revenue_share_pct"].sum() - 100) <= 0.5
