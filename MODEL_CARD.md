# Model Kartı: Müşteri Segmentasyonu

YBS305 İş Zekâsı ve Veri Madenciliği · Dönem Projesi Bölüm 2

| | |
|---|---|
| **Model adı** | Müşteri segmentasyonu (RFM + K-Means) |
| **Model türü** | Kümeleme (gözetimsiz öğrenme) |
| **Model dosyası** | `models/segment_model.joblib` |
| **Ayarlar dosyası** | `models/model_config.json` |
| **Kod** | `notebook/02_segmentasyon_analizi.ipynb` (analiz ve model seçimi), `notebook/03_model_egitimi.ipynb` (eğitim, kararlılık testi, kaydetme) |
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
| Logistic Regression | 0,500 | 0,274 | 0,490 |
| Random Forest | 0,713 | 0,172 | 0,504 |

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

| k | Inertia (elbow) | Silhouette (↑) | Davies-Bouldin (↓) |
|---|---|---|---|
| 2 | 82.368 | 0,380 | 0,973 |
| 3 | 55.030 | 0,377 | 0,902 |
| **4** | **42.453** | **0,331** | **0,952** |
| 5 | 35.603 | 0,342 | 0,917 |
| 6 | 30.411 | 0,314 | 0,932 |
| 7 | 27.010 | 0,303 | 0,935 |
| 8 | 24.551 | 0,284 | 1,000 |

**Seçim: k = 4.** Elbow eğrisi k = 3–4 civarında kırılıyor: k = 2'den 4'e inertia yarıya düşüyor, sonrasında her yeni küme çok az kazanç sağlıyor. Silhouette k = 2, 3 ve 5'te biraz daha yüksek, ancak 2–3 segment pazarlama için fazla kaba; k = 5'teki fark ise çok küçük (0,342'ye karşı 0,331) ve beşinci segment yeni bir iş aksiyonu getirmiyor. k = 4'te metrikler makul düzeyde ve her segment farklı bir aksiyona karşılık geliyor.

![Küme sayısı seçimi](results/figures/k_secimi.png)

### Algoritma karşılaştırması (k = 4, aynı 10.000 müşterilik örneklem)

| Algoritma | Silhouette (↑) | Davies-Bouldin (↓) | Calinski-Harabasz (↑) |
|---|---|---|---|
| **K-Means** | **0,331** | **0,952** | **8.280** |
| Gaussian Mixture | 0,118 | 1,719 | 3.339 |
| Agglomerative | 0,252 | 1,061 | 6.714 |

**K-Means seçildi.** Üç ölçütün üçünde de en iyi sonucu verdi. Agglomerative ikinci, Gaussian Mixture açık ara son sırada. Ayrıca K-Means'in iki pratik üstünlüğü var:
- Tüm veride hızlı çalışıyor. Agglomerative'in bellek ihtiyacı çok yüksek olduğu için yalnızca örneklemde çalıştırılabildi.
- Yeni bir müşteriyi `predict` ile anında bir segmente atayabiliyor. Bu, canlı uygulama için gerekli.

## 5. Segmentler ve önerilen aksiyonlar

| Segment | Müşteri | Pay | Ort. recency (gün) | Ort. alışveriş | Ort. harcama | Önerilen aksiyon |
|---|---|---|---|---|---|---|
| Sadık Yüksek Harcayanlar | 8.230 | %16,6 | 136 | 8,5 | 24.581 | Sadakat programı: VIP avantajları, erken erişim, ücretsiz kargo |
| Düzenli Orta Segment | 18.644 | %37,5 | 183 | 5,7 | 15.698 | Çapraz satış: farklı kategorilerden kişiselleştirilmiş öneriler |
| Düşük Harcamalı Müşteriler | 15.122 | %30,4 | 193 | 3,4 | 8.353 | Sepet büyütme: tamamlayıcı ürünler, tutar üzeri kampanyalar |
| Uzun Süredir Pasif | 7.677 | %15,5 | 718 | 2,9 | 7.824 | Geri kazanım: kişiye özel kupon, "sizi özledik" e-postası |

![Segmentler](results/figures/segmentler.png)

### Segmentler gerçekten ayrışıyor mu?

Kümelemede doğru cevap olmadığı için başarıyı iki şekilde gösteriyoruz: yukarıdaki kümeleme metrikleri ve segment profilleri.
Yukarıdaki tabloda "Uzun Süredir Pasif" segmenti ortalama ~718 gündür alışveriş yapmamışken diğer üç segment 135–195 gün aralığında;
diğer üç segment de alışveriş sayısı (3,4 – 8,5) ve harcamada (8.350 – 24.580) belirgin biçimde ayrışıyor.
Kutu grafiklerinde segmentlerin RFM dağılımları büyük ölçüde örtüşmüyor.

![Segment ayrışması](results/figures/segment_ayrisma.png)

### Kararlılık testi

Model, küçük değişikliklerde aynı segmentleri bulmalı. İki test yapıldı ve yeni segmentler asıl modelle
**Adjusted Rand Index (ARI)** ile karşılaştırıldı (1 = birebir aynı, 0 = rastgele):

| Test | Ne yapıldı | Sonuç |
|---|---|---|
| Farklı başlangıç değerleri | Model 10 farklı `random_state` ile yeniden eğitildi | ARI ortalama 0,985 (en düşük 0,973, en yüksek 0,996) |
| Farklı veri alt kümeleri | Model müşterilerin rastgele %80'iyle 10 kez yeniden eğitildi | ARI ortalama 0,987 (en düşük 0,972, en yüksek 0,995) |

ARI değerlerinin 1'e çok yakın olması, segmentlerin tesadüfi olmadığını ve verideki yapıdan geldiğini gösteriyor.
Ayrıntılı sonuçlar: `results/stability.csv`.

## 6. Sınırlılıklar

- **Orta düzey ayrışma.** Silhouette skoru yaklaşık 0,33. Segmentler arasında keskin sınırlar yok, sınıra yakın müşteriler komşu segmente de atanabilirdi.
- **Sentetik veri.** Veri seti, kaynağına göre Faker kütüphanesiyle üretilmiş sentetiktir. Churn etiketinin hiçbir davranışla ilişkili olmaması da bununla uyumlu. Segmentlerin gerçek müşteri davranışını ne kadar yansıttığı gerçek veriyle doğrulanmalı.
- **Zamana bağlılık.** Recency, veri setinin son gününe (15 Eylül 2023) göre hesaplandı. Model bugün kullanılacaksa recency güncel tarihe göre yeniden hesaplanmalı ve model yeniden eğitilmeli.
- **Sınırlı özellik seti.** Model yalnızca üç RFM özelliği kullanıyor. Ürün tercihleri, kanal veya kampanya tepkisi gibi bilgiler segmentleri zenginleştirebilir.
- **Örneklem üzerinde ölçüm.** Silhouette ve karşılaştırma metrikleri hesaplama süresi nedeniyle 10.000 müşterilik rastgele bir örneklemde hesaplandı.
- **Yeniden eğitimde küçük farklar.** Model yeniden eğitildiğinde ya da farklı bir işlemcide çalıştırıldığında, segment sınırına çok yakın müşterilerin küçük bir kısmı (yaklaşık %0,3) komşu segmente geçebilir. Kararlılık testi bu farkın sonuçları değiştirmediğini gösteriyor. Bu karttaki sayılar, dbt seed'i ve uygulama verisi repodaki `models/` ve `results/` çıktılarıyla birebir aynıdır.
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
# sonra sırayla notebook/02_segmentasyon_analizi.ipynb ve notebook/03_model_egitimi.ipynb notebook'larını çalıştır
python scripts/model_yukle_test.py   # modeli ve ayarlar dosyasını sıfırdan yükleyip dener
```

**Notebook'un ürettiği dosyalar:**
- `models/segment_model.joblib`: Pipeline (ölçekleyici + K-Means), özellik listesi, segment isimleri ve aksiyonları.
- `models/model_config.json`: **ayarlar dosyası** (aşağıya bakın).
- `results/segment_profiles.csv`: segment özetleri.
- `results/customer_segments.csv`: her müşterinin segmenti.
- `results/k_selection.csv`, `results/algorithm_comparison.csv`, `results/stability.csv`, `results/churn_baseline_results.csv`: sonuç tabloları.
- `results/figures/`: grafikler.

### Ayarlar dosyası (`models/model_config.json`)

Modeli başka bir veride kullanmak için eğitimdeki ayarların aynısı gerekir. Bu dosyada okunabilir biçimde şunlar var:

| Ayar | İçerik |
|---|---|
| `features` | Sütun adları ve **sırası**: `recency_days`, `frequency`, `monetary` |
| `scaler` | StandardScaler'ın her sütun için ortalaması (`mean`) ve standart sapması (`scale`) |
| `kmeans` | Küme sayısı (4), `n_init`, `random_state`, ölçekli ve orijinal birimlerde küme merkezleri |
| `segment_names`, `segment_actions` | Küme numarası → segment adı, segment adı → önerilen aksiyon |
| `metrics`, `stability_ari_mean` | Silhouette, Davies-Bouldin, Calinski-Harabasz, kararlılık testi sonucu |
| `versions` | Python, scikit-learn, numpy, pandas sürümleri |

Yeni bir müşteri için tahmin, yalnızca bu dosyayla da yapılabilir: her değer `(x - mean) / scale` ile ölçeklenir
ve müşteri en yakın küme merkezine atanır. `scripts/model_yukle_test.py` bu hesabın modelin tahminiyle birebir aynı sonucu verdiğini kontrol eder.

**Kullanım örneği:**

```python
import joblib, pandas as pd
bundle = joblib.load("models/segment_model.joblib")
musteri = pd.DataFrame([{"recency_days": 30, "frequency": 9, "monetary": 25000}])
kume = int(bundle["pipeline"].predict(musteri[bundle["features"]])[0])
print(bundle["segment_names"][kume], "->", bundle["segment_actions"][bundle["segment_names"][kume]])
```

Uygulamada modeli yüklerken scikit-learn **1.10.0** sürümü kullanılmalı. Farklı bir sürüm, kaydedilen modelin yüklenmesini engelleyebilir.
