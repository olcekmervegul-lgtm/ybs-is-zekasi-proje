"""Dokümanlardaki eski 'model/' dosya yollarını yeni klasör yapısına göre günceller."""
from pathlib import Path
DEGISIKLIKLER = {
    "README.md": [
        ("├── model/                     # Bölüm 2: segmentasyon modeli\n│   ├── segmentation.ipynb     # özellikler, k seçimi, algoritma karşılaştırması, final model\n│   ├── segment_model.joblib   # kaydedilmiş model (ölçekleyici + K-Means)\n│   ├── segment_profiles.csv   # segment özetleri ve önerilen aksiyonlar\n│   ├── customer_segments.csv  # her müşterinin segmenti\n│   └── figures/               # grafikler",
         "├── models/                    # Bölüm 2: eğitilmiş model\n│   ├── segment_model.joblib   # kaydedilmiş model (ölçekleyici + K-Means)\n│   └── model_config.json      # ayarlar dosyası: sütunlar, ölçekleyici, küme sayısı, merkezler\n├── results/                   # Bölüm 2: sonuç tabloları ve grafikler\n│   ├── segment_profiles.csv   # segment özetleri ve önerilen aksiyonlar\n│   ├── customer_segments.csv  # her müşterinin segmenti\n│   ├── k_selection.csv        # elbow ve silhouette sonuçları\n│   ├── algorithm_comparison.csv\n│   ├── stability.csv          # kararlılık testi\n│   └── figures/               # grafikler"),
        ("│   └── analiz.ipynb           # Bölüm 1 analiz notebook'u",
         "│   ├── analiz.ipynb                    # Bölüm 1 analiz notebook'u\n│   ├── 02_segmentasyon_analizi.ipynb   # Bölüm 2: churn denemesi, k seçimi, algoritma karşılaştırması\n│   └── 03_model_egitimi.ipynb          # Bölüm 2: final model, kararlılık testi, kaydetme"),
        ("4. Segmentasyon modelini yeniden eğitmek için `model/segmentation.ipynb` notebook'unu baştan sona çalıştırın.",
         "4. Segmentasyon modelini yeniden eğitmek için sırayla `notebook/02_segmentasyon_analizi.ipynb` ve `notebook/03_model_egitimi.ipynb` notebook'larını çalıştırın. Ardından `python scripts/model_yukle_test.py` ile modeli ve ayarlar dosyasını sıfırdan yükleyip test edin."),
    ],
    "nova_dbt/README.md": [
        ("model/segmentation.ipynb", "notebook/03_model_egitimi.ipynb"),
        ("(`model/customer_segments.csv`)", "(`results/customer_segments.csv`)"),
    ],
    "nova_dbt/VERI_SOZLUGU.md": [
        ("(`model/segmentation.ipynb`)", "(`notebook/03_model_egitimi.ipynb`)"),
    ],
}
for dosya, ciftler in DEGISIKLIKLER.items():
    p = Path(dosya)
    s = p.read_text(encoding="utf-8")
    for eski, yeni in ciftler:
        if eski in s:
            s = s.replace(eski, yeni)
            print(f"[OK]    {dosya}: güncellendi")
        else:
            print(f"[YOK]   {dosya}: aranan metin bulunamadı -> {eski[:50]}...")
    p.write_text(s, encoding="utf-8")
