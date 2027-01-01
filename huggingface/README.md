---
language:
- tr
library_name: sklearn
pipeline_tag: tabular-classification
tags:
- sklearn
- kmeans
- clustering
- customer-segmentation
- rfm
- e-commerce
---

# E-Ticaret Müşteri Segmentasyonu (RFM + K-Means)

Bu model, e-ticaret müşterilerini satın alma davranışlarına göre **dört segmente** ayırır ve her segment için bir pazarlama aksiyonu önerir.

YBS305 İş Zekâsı ve Veri Madenciliği dersi dönem projesi kapsamında geliştirildi.

| | Link |
|---|---|
| **Canlı uygulama** | [ybs-musteri-segmentasyonu.streamlit.app](https://ybs-musteri-segmentasyonu.streamlit.app) |
| **GitHub reposu** | [olcekmervegul-lgtm/ybs-is-zekasi-proje](https://github.com/olcekmervegul-lgtm/ybs-is-zekasi-proje) |
| **Ayrıntılı model kartı** | [MODEL_CARD.md](https://github.com/olcekmervegul-lgtm/ybs-is-zekasi-proje/blob/main/MODEL_CARD.md) |

## Dosyalar

| Dosya | İçerik |
|---|---|
| `segment_model.joblib` | Eğitilmiş model: `StandardScaler` + `KMeans(n_clusters=4)` tek bir scikit-learn Pipeline içinde, ayrıca segment isimleri ve önerilen aksiyonlar |
| `model_config.json` | Ayarlar dosyası: sütunlar ve sırası, ölçekleyici ortalama ve standart sapmaları, küme merkezleri, segment isimleri, metrikler, sürümler |

## Girdi

Model üç sütunu **bu sırayla** bekler:

| Sütun | Açıklama |
|---|---|
| `recency_days` | Son alışverişten referans tarihine (15 Eylül 2023) kadar geçen gün |
| `frequency` | Toplam alışveriş sayısı |
| `monetary` | Toplam harcama tutarı |

## Segmentler

| Segment | Müşteri payı | Gelir payı | Önerilen aksiyon |
|---|---|---|---|
| Sadık Yüksek Harcayanlar | %16,6 | %29,7 | Sadakat programı: VIP avantajları, erken erişim, ücretsiz kargo |
| Düzenli Orta Segment | %37,5 | %43,0 | Çapraz satış: farklı kategorilerden kişisel öneriler |
| Düşük Harcamalı Müşteriler | %30,4 | %18,5 | Sepet büyütme: tamamlayıcı ürünler, tutar üzeri kampanyalar |
| Uzun Süredir Pasif | %15,5 | %8,8 | Geri kazanım: kişiye özel kupon, "sizi özledik" e-postası |

## Kullanım

```python
# pip install huggingface_hub scikit-learn==1.10.0 joblib pandas
import joblib
import pandas as pd
from huggingface_hub import hf_hub_download

path = hf_hub_download(repo_id="aynurcakiroglu/ybs-musteri-segmentasyonu", filename="segment_model.joblib")
bundle = joblib.load(path)

musteri = pd.DataFrame([{"recency_days": 30, "frequency": 9, "monetary": 25000}])
kume = bundle["pipeline"].predict(musteri[bundle["features"]])[0]
segment = bundle["segment_names"][int(kume)]

print(segment)                              # Sadık Yüksek Harcayanlar
print(bundle["segment_actions"][segment])   # önerilen pazarlama aksiyonu
```

Model scikit-learn **1.10.0** ile kaydedildi. Farklı bir sürümle yüklemek uyarı verebilir. `.joblib` dosyaları açılırken kod çalıştırabildiği için yalnızca güvendiğiniz kaynaklardan model yükleyin.

## Eğitim verisi ve başarı

- **Veri:** [Kaggle E-commerce Customer Data For Behavior Analysis](https://www.kaggle.com/datasets/shriyashjagtap/e-commerce-customer-for-behavior-analysis). 250.000 alışveriş, 49.673 müşteri (Ocak 2020 – Eylül 2023). Veri Python Faker ile üretilmiş **sentetik** bir veridir, gerçek kişilere ait değildir.
- **Özellikler** dbt ile hazırlanan `ml_customer_features` tablosundan alındı. İsim, cinsiyet ve yaş modele girmez.

| Metrik | Değer |
|---|---|
| Silhouette (↑) | 0,331 |
| Davies-Bouldin (↓) | 0,952 |
| Calinski-Harabasz (↑) | 8.280 |
| Kararlılık, ortalama ARI (↑) | 0,986 |

K-Means; Gaussian Mixture ve Agglomerative Clustering ile karşılaştırıldı ve üç metrikte de en iyi sonucu verdi. k = 4 elbow yöntemi ve silhouette skoruyla seçildi.

## Sınırlılıklar

- Silhouette ≈ 0,33: orta düzey ayrışma. Segmentler arasında keskin sınırlar yoktur.
- Sentetik veriyle eğitildi. Gerçek müşteri verisine uygulanmadan önce yeniden eğitilmeli ve doğrulanmalıdır.
- Segmentler pazarlama önerisi içindir. Bir müşteri hakkında tek başına olumsuz karar (kredi, fiyat ayrımı vb.) vermek için kullanılmamalıdır.

## Ekip

Aynur Çakıroğlu, Esma Handan Tamer, Mervegül Ölçek, Ayşegül Esma Demircan
