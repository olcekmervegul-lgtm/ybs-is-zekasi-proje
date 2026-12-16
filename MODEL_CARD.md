# Model Kartı: Müşteri Segmentasyonu

YBS305 İş Zekâsı ve Veri Madenciliği · Dönem Projesi Bölüm 2

| | |
|---|---|
| **Model adı** | Müşteri segmentasyonu (RFM + K-Means) |
| **Model türü** | Kümeleme (gözetimsiz öğrenme) |
| **Dosya** | `model/segment_model.joblib` |
| **Kod** | `model/segmentation.ipynb` |
| **Kütüphane** | Python 3.12, scikit-learn 1.10.0 |
| **Hazırlayan** | Esma Handan Tamer (modelleme), proje ekibi |

## 1. Amaç

**İş sorusu:** E-ticaret müşterilerini satın alma davranışlarına göre gruplara ayırmak ve her gruba uygun bir pazarlama aksiyonu önermek.

Model, bir müşterinin üç bilgisini alır: son alışverişinden bu yana geçen gün, toplam alışveriş sayısı ve toplam harcaması. Bu bilgilere göre müşteriyi dört segmentten birine atar. Her segmentin bir önerilen aksiyonu vardır. Model, Streamlit uygulamasında kullanıcının girdiği değerlerle anlık segment tahmini yapmak için kullanılır.

**Kullanım amacı:** Pazarlama ekibinin kampanyaları segment düzeyinde planlamasına yardımcı olmak.

**Kapsam dışı kullanım:** Bir kişi hakkında tek başına olumsuz karar vermek, örneğin kredi, fiyat ayrımı ya da hizmetten çıkarma (bkz. 6. Etik ve KVKK).

### Neden churn sınıflandırması değil?

Veri setinde hazır bir `Churn` etiketi bulunuyor. Önce bu etiket tahmin edilmeye çalışıldı:

| Model | Accuracy | F1 | ROC-AUC |
|---|---|---|---|
| Dummy (herkese "churn etmez" der) | 0,800 | 0,000 | 0,500 |
| Logistic Regression | 0,506 | 0,283 | 0,502 |
| Random Forest | 0,713 | 0,176 | 0,501 |

Hiçbir şey öğrenmeyen Dummy model bile %80 doğruluk alıyor. Gerçek modellerin ROC-AUC değeri ise 0,50, yani şans düzeyinde. Bölüm 1 dashboard'u da churn oranının her müşteri grubunda yaklaşık %20 olduğunu göstermişti. Churn etiketi müşteri davranışıyla ilişkili olmadığı için iş kararı üretebilecek bir problem olarak segmentasyon seçildi.

## 2. Veri

| | |
|---|---|
| **Kaynak** | [E-commerce Customer Data For Behavior Analysis](https://www.kaggle.com/datasets/shriyashjagtap/e-commerce-customer-for-behavior-analysis) (Kaggle). 250.000 alışveriş, Ocak 2020 – 15 Eylül 2023. Kaynağa göre Python Faker kütüphanesiyle üretilmiş sentetik veridir |
| **Dış kaynak** | FRED T10YIE günlük enflasyon beklentisi. Segmentasyon modelinde kullanılmadı, Bölüm 1 analizinde kullanıldı. |
| **Model tablosu** | dbt mart tablosu `ml_customer_features` (her satır bir müşteri, 49.673 müşteri) |
| **Veri hattı** | Ham CSV → DuckDB → dbt staging → dbt marts → `ml_customer_features` (dbt testleriyle doğrulanmış) |

**Kullanılan özellikler (RFM):**

| Özellik | Açıklama |
|---|---|
| `recency_days` | Son alışverişten veri setinin son gününe kadar geçen gün |
| `frequency` | Toplam alışveriş sayısı |
| `monetary` | Toplam harcama tutarı |

Ortalama sepet, iade oranı ve kategori payları da denendi. Bu özellikler segmentleri belirginleştirmediği, silhouette skorunu düşürdüğü için modele alınmadı. Yaş ve cinsiyet etik nedenlerle bilerek kullanılmadı.

**Ön işleme:** Özellikler farklı ölçeklerde (gün, adet, tutar) olduğu için `StandardScaler` ile ölçeklendi. Ölçekleyici ve model tek bir scikit-learn `Pipeline` içinde kaydedildi. Bu sayede uygulama ham değerleri doğrudan modele verebilir.

## 3. Yöntem

1. **Küme sayısı seçimi:** K-Means k = 2…8 için denendi, elbow (inertia) ve silhouette skorlarına bakıldı.
2. **Algoritma karşılaştırması:** Aynı veri ve k = 4 ile üç algoritma karşılaştırıldı: K-Means, Gaussian Mixture ve Agglomerative (hiyerarşik).
3. **Final model:** `StandardScaler` + `KMeans(n_clusters=4, n_init=10, random_state=42)`.
4. **Segment isimleri:** İsimler küme numarasına göre değil, segment profiline göre kuralla verildi:
   - Recency'si en yüksek küme: "Uzun Süredir Pasif".
   - Kalan kümelerden harcaması en yüksek olan: "Sadık Yüksek Harcayanlar".
   - Kalan kümelerden harcaması en düşük olan: "Düşük Harcamalı Müşteriler".
   - Geriye kalan küme: "Düzenli Orta Segment".

   Böylece model farklı bilgisayarlarda yeniden eğitilse de isimler doğru segmentlere atanır.

## 4. Metrikler

### Küme sayısı (K-Means)

| k | Silhouette |
|---|---|
| 2 | 0,381 |
| 3 | 0,376 |
| **4** | **0,334** |
| 5 | 0,338 |
| 6 | 0,311 |
| 7 | 0,301 |
| 8 | 0,281 |

**Seçim: k = 4.** k = 2 ve k = 3'te silhouette biraz daha yüksek, ancak 2–3 segment pazarlama için fazla kaba kalıyor. k = 4'te silhouette makul düzeyde, elbow eğrisi bu bölgede yatıklaşıyor ve her segment farklı bir aksiyona karşılık geliyor.

![Küme sayısı seçimi](model/figures/k_secimi.png)

### Algoritma karşılaştırması (k = 4, aynı 10.000 müşterilik örneklem)

| Algoritma | Silhouette (↑) | Davies-Bouldin (↓) | Calinski-Harabasz (↑) |
|---|---|---|---|
| **K-Means** | **0,334** | **0,946** | **8.451** |
| Gaussian Mixture | 0,122 | 1,752 | 3.417 |
| Agglomerative | 0,279 | 1,035 | 6.979 |

**K-Means seçildi.** Üç ölçütün üçünde de en iyi sonucu verdi. Agglomerative ikinci, Gaussian Mixture açık ara son sırada. Ayrıca K-Means'in iki pratik üstünlüğü var:
- Tüm veride hızlı çalışıyor. Agglomerative'in bellek ihtiyacı çok yüksek olduğu için yalnızca örneklemde çalıştırılabildi.
- Yeni bir müşteriyi `predict` ile anında bir segmente atayabiliyor. Bu, canlı uygulama için gerekli.

## 5. Segmentler ve önerilen aksiyonlar

| Segment | Müşteri | Pay | Ort. recency (gün) | Ort. alışveriş | Ort. harcama | Önerilen aksiyon |
|---|---|---|---|---|---|---|
| Sadık Yüksek Harcayanlar | 8.291 | %16,7 | 136 | 8,5 | 24.547 | Sadakat programı: VIP avantajları, erken erişim, ücretsiz kargo |
| Düzenli Orta Segment | 18.689 | %37,6 | 183 | 5,7 | 15.663 | Çapraz satış: farklı kategorilerden kişiselleştirilmiş öneriler |
| Düşük Harcamalı Müşteriler | 15.027 | %30,3 | 193 | 3,3 | 8.327 | Sepet büyütme: tamamlayıcı ürünler, tutar üzeri kampanyalar |
| Uzun Süredir Pasif | 7.666 | %15,4 | 719 | 2,9 | 7.823 | Geri kazanım: kişiye özel kupon, "sizi özledik" e-postası |

![Segmentler](model/figures/segmentler.png)

## 6. Sınırlılıklar

- **Orta düzey ayrışma.** Silhouette skoru yaklaşık 0,33. Segmentler arasında keskin sınırlar yok, sınıra yakın müşteriler komşu segmente de atanabilirdi.
- **Sentetik veri.** Veri seti, kaynağına göre Faker kütüphanesiyle üretilmiş sentetiktir. Churn etiketinin hiçbir davranışla ilişkili olmaması da bununla uyumlu. Segmentlerin gerçek müşteri davranışını ne kadar yansıttığı gerçek veriyle doğrulanmalı.
- **Zamana bağlılık.** Recency, veri setinin son gününe (15 Eylül 2023) göre hesaplandı. Model bugün kullanılacaksa recency güncel tarihe göre yeniden hesaplanmalı ve model yeniden eğitilmeli.
- **Sınırlı özellik seti.** Model yalnızca üç RFM özelliği kullanıyor. Ürün tercihleri, kanal veya kampanya tepkisi gibi bilgiler segmentleri zenginleştirebilir.
- **Örneklem üzerinde ölçüm.** Silhouette ve karşılaştırma metrikleri hesaplama süresi nedeniyle 10.000 müşterilik rastgele bir örneklemde hesaplandı.
- **Platforma bağlı küçük farklar.** K-Means farklı işlemcilerde (ör. Apple M2 ve Intel) çalıştırıldığında segment büyüklükleri birkaç on müşteri farklı çıkabilir. Bu karttaki sayılar repodaki `model/` çıktılarıyla aynıdır.
- **Nedensellik yok.** Önerilen aksiyonların etkisi test edilmedi. Uygulamaya almadan önce A/B testiyle ölçülmesi gerekir.

## 7. Etik ve KVKK

- **Kişisel veri:** Ham veride müşteri adı (`Customer Name`) bulunuyor. Bu sütun dbt staging katmanında (`stg_ecom_customers`) çıkarıldı ve modele hiç ulaşmıyor. Müşteriler yalnızca anonim `customer_id` ile temsil ediliyor. Veritabanı dosyası (`nova.duckdb`) repoya eklenmiyor.
- **Hassas özellikler:** Yaş ve cinsiyet modele bilerek alınmadı. Bu sayede segmentler demografik özelliklere göre değil, yalnızca satın alma davranışına göre oluşuyor ve belirli grupların ayrımcı kampanyalarla hedeflenmesi riski azalıyor.
- **Uygulamada kişisel veri yok:** Streamlit uygulaması kullanıcıdan isim veya kimlik bilgisi istemiyor. Yalnızca üç sayısal davranış değeri alıyor.
- **Kullanım sınırı:** Segmentler pazarlama önerisi içindir. Bir müşteriye fiyat ayrımı yapmak, hizmet vermemek veya başka olumsuz bir karar almak için tek başına kullanılmamalı. "Uzun Süredir Pasif" segmenti bir ceza değil, geri kazanım fırsatı olarak ele alınmalı.
- **Şeffaflık:** Segment isimleri ve kuralları açık. Hangi müşterinin neden hangi segmente düştüğü RFM değerleriyle açıklanabiliyor.

## 8. Yeniden üretme

```bash
python scripts/init_duckdb.py   # ham CSV'leri DuckDB'ye yükle
cd nova_dbt && dbt run && cd ..  # ml_customer_features tablosunu üret
# sonra model/segmentation.ipynb notebook'unu baştan sona çalıştır
```

**Notebook'un ürettiği dosyalar:**
- `model/segment_model.joblib`: Pipeline, özellik listesi, segment isimleri ve aksiyonları.
- `model/segment_profiles.csv`: segment özetleri.
- `model/customer_segments.csv`: her müşterinin segmenti.
- `model/algorithm_comparison.csv` ve `model/churn_baseline_results.csv`: sonuç tabloları.
- `model/figures/`: grafikler.

Uygulamada modeli yüklerken scikit-learn **1.10.0** sürümü kullanılmalı. Farklı bir sürüm, kaydedilen modelin yüklenmesini engelleyebilir.
