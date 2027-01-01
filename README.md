# E-Ticaret Müşteri Analizi: Churn, Enflasyon ve Müşteri Segmentasyonu

YBS305 İş Zekâsı ve Veri Madenciliği dersi dönem projesi.

Bu proje bir e-ticaret şirketinin müşteri alışveriş geçmişini FRED enflasyon beklentisi verisiyle birleştirir ve beş aşamalı bir veri hattı kurar:

1. veri toplama
2. dbt ile ETL
3. dashboard
4. model geliştirme
5. canlı uygulama

**Bölüm 1**'de müşteri kaybının (churn), harcamanın ve satın alma davranışının enflasyonla ve müşteri özellikleriyle ilişkisi incelendi.

**Bölüm 2**'de müşteriler satın alma davranışlarına göre dört segmente ayrıldı ve her segment için bir pazarlama aksiyonu önerildi. Model, kullanıcının değer girip segment tahmini alabildiği bir uygulama olarak canlıya alındı.

| | Link |
|---|---|
| **Dashboard (Looker Studio)** | [Raporu aç](https://datastudio.google.com/reporting/6a04596f-32f7-4332-a4a5-c3d2792313ce) |
| **Canlı uygulama (Streamlit)** | [ybs-musteri-segmentasyonu.streamlit.app](https://ybs-musteri-segmentasyonu.streamlit.app) |
| **Model (Hugging Face)** | [aynurcakiroglu/ybs-musteri-segmentasyonu](https://huggingface.co/aynurcakiroglu/ybs-musteri-segmentasyonu) |
| **Model kartı** | [MODEL_CARD.md](MODEL_CARD.md) |
| **Veri sözlüğü** | [nova_dbt/VERI_SOZLUGU.md](nova_dbt/VERI_SOZLUGU.md) |
| **dbt dokümantasyonu** | [docs/dbt_docs.html](docs/dbt_docs.html) |

> Dashboard'u açmak için Google hesabıyla giriş yapmak gerekebilir.

> **Uygulama açılmazsa:** Streamlit Cloud, birkaç gün ziyaret edilmeyen uygulamaları uyku moduna alır. Sayfada *"This app has gone to sleep"* yazısı görünürse **Yes, get this app back up!** düğmesine basıp 1–2 dakika bekleyin. Uygulama kendiliğinden yeniden açılır.

## İş problemi

- **Bölüm 1 (analiz):** Müşteri kaybı, harcama ve satın alma davranışı enflasyon dönemleriyle ve müşteri özellikleriyle nasıl ilişkili?
- **Bölüm 2 (model):** Müşterileri satın alma davranışına göre hangi gruplara ayırabiliriz ve her gruba hangi pazarlama aksiyonunu önermeliyiz?

### Modelleme problemi neden churn değil, segmentasyon?

Veri setinde hazır bir `Churn` etiketi var. Bu etiketi tahmin etmek için önce Logistic Regression ve Random Forest denendi. İki modelin de ROC-AUC değeri **0,50** çıktı, yani tahminler şans düzeyinde kaldı. Herkese "churn etmez" diyen bir taban model bile %80 doğruluk alıyor. Bölüm 1'deki dashboard da churn oranının her müşteri grubunda yaklaşık %20 olduğunu göstermişti.

Churn etiketi müşteri davranışıyla ilişkili olmadığı için iş kararına bağlanabilecek bir problem olarak **müşteri segmentasyonu (kümeleme)** seçildi. Ayrıntılar [MODEL_CARD.md](MODEL_CARD.md) dosyasında.

## Veri kaynakları

| Kaynak | İçerik | Dosya |
|---|---|---|
| [E-commerce Customer Data For Behavior Analysis](https://www.kaggle.com/datasets/shriyashjagtap/e-commerce-customer-for-behavior-analysis) (Kaggle) | 250.000 alışveriş, 49.673 müşteri, Ocak 2020 – 15 Eylül 2023 | `data/ecomerce verisi.csv` |
| [FRED T10YIE](https://fred.stlouisfed.org/series/T10YIE) (St. Louis Fed) | Günlük 10 yıllık enflasyon beklentisi (%) | `data/fred enflasyon verisi.csv` |

**E-ticaret verisi:** Kaynağa göre Python Faker kütüphanesiyle üretilmiş **sentetik** bir veridir. Gerçek kişilere ait değildir. Ham alışveriş verisi 13 sütundan oluşur: müşteri, alışveriş tarihi, ürün kategorisi, fiyat, adet, toplam tutar, ödeme yöntemi, yaş, iade, isim, cinsiyet ve churn.

**Enflasyon verisi:** Dosyada 2.045 günlük satır vardır. 84 günün değeri boştur ve staging aşamasında ayıklanır.

## Veri hattı

```mermaid
flowchart LR
    A[(Ham CSV)] --> B[DuckDB]
    B --> C[dbt staging]
    C --> D[dbt marts]
    D --> E[Looker Studio dashboard]
    D --> F[ml_customer_features]
    F --> G[Segmentasyon modeli<br/>K-Means]
    G --> H[customer_segments<br/>dbt seed]
    H --> I[fct_segment_summary<br/>fct_segment_category]
    I --> E
    G --> J[Streamlit uygulaması]
    E --> J
```

## Klasör yapısı

```text
.
├── data/                      # ham veri dosyaları (CSV)
├── scripts/
│   └── init_duckdb.py         # CSV dosyalarını DuckDB'ye yükler
├── nova_dbt/                  # dbt projesi
│   ├── models/staging/        # temizleme modelleri (stg_)
│   ├── models/marts/          # analiz tabloları (fct_, dim_, ml_) ve testler
│   ├── seeds/                 # segmentasyon modelinin çıktısı (customer_segments)
│   ├── tests/                 # iş kuralı testleri (SQL)
│   ├── VERI_SOZLUGU.md        # veri sözlüğü
│   └── README.md              # dbt projesinin ayrıntılı açıklaması
├── models/                    # Bölüm 2: eğitilmiş model
│   ├── segment_model.joblib   # kaydedilmiş model (ölçekleyici + K-Means)
│   └── model_config.json      # ayarlar dosyası: sütunlar, ölçekleyici, küme sayısı, merkezler
├── results/                   # Bölüm 2: sonuç tabloları ve grafikler
│   ├── segment_profiles.csv   # segment özetleri ve önerilen aksiyonlar
│   ├── customer_segments.csv  # her müşterinin segmenti
│   ├── k_selection.csv        # elbow ve silhouette sonuçları
│   ├── algorithm_comparison.csv
│   ├── stability.csv          # kararlılık testi
│   └── figures/               # grafikler
├── app/                       # Streamlit uygulaması (Bölüm 2)
├── tests/
│   └── test_model.py          # modelin otomatik testleri (pytest)
├── huggingface/
│   └── README.md              # Hugging Face model sayfasının açıklaması
├── notebook/
│   ├── analiz.ipynb                    # Bölüm 1 analiz notebook'u
│   ├── 02_segmentasyon_analizi.ipynb   # Bölüm 2: churn denemesi, k seçimi, algoritma karşılaştırması
│   └── 03_model_egitimi.ipynb          # Bölüm 2: final model, kararlılık testi, kaydetme
├── docs/
│   └── dbt_docs.html          # üretilmiş dbt dokümantasyonu
├── dashboard/                 # dashboard ekran görüntüleri
├── MODEL_CARD.md              # model kartı
└── README.md
```

`nova.duckdb` veritabanı dosyası repoda tutulmaz. Herkes kendi bilgisayarında aşağıdaki adımlarla üretir.

## Nasıl çalıştırılır

Gereken paketler: `dbt-duckdb`, `duckdb`, `pandas`, `scikit-learn`, `matplotlib`, `seaborn`, `joblib`, `ipykernel`, `streamlit`, `altair`, `pytest`. Python 3.11 veya daha yeni bir sürüm önerilir.

```bash
pip install dbt-duckdb duckdb pandas scikit-learn matplotlib seaborn joblib ipykernel streamlit altair pytest

# 1. Ham CSV dosyalarını DuckDB'ye yükle (repo ana klasöründen)
python scripts/init_duckdb.py

# 2. dbt: segment seed'ini yükle, modelleri çalıştır ve test et (39 test)
cd nova_dbt
dbt seed
dbt run
dbt test

# 3. dbt dokümantasyonunu üret ve aç
dbt docs generate
dbt docs serve
cd ..
```

4. Segmentasyon modelini yeniden eğitmek için sırayla `notebook/02_segmentasyon_analizi.ipynb` ve `notebook/03_model_egitimi.ipynb` notebook'larını çalıştırın. Ardından `python scripts/model_yukle_test.py` ile modeli ve ayarlar dosyasını sıfırdan yükleyip test edin. Modelin otomatik testleri için repo ana klasöründe `pytest -v` komutunu çalıştırın (19 test).
5. Streamlit uygulamasını yerelde çalıştırmak için önce `python scripts/export_app_data.py` ile uygulamanın veri dosyalarını üretin, sonra `streamlit run app/app.py` komutunu çalıştırın. Uygulama tarayıcıda `http://localhost:8501` adresinde açılır. Canlı sürüm: https://ybs-musteri-segmentasyonu.streamlit.app

## dbt projesi

Projede **9 model, 1 seed ve 39 veri testi** (33 sütun testi + 6 iş kuralı testi) vardır, testlerin hepsi geçer.

| Katman | Model | Ne yapar |
|---|---|---|
| staging | `stg_ecom_customers` | Ham alışveriş verisini okur, sütunları yeniden adlandırır ve doğru türlere çevirir. Müşteri adı (KVKK) burada çıkarılır |
| staging | `stg_daily_inflation` | Günlük enflasyon verisini tarihe çevirir, boş değerleri ayıklar, ay bilgisini üretir |
| staging | `stg_ecom_orders` | Ham veriden sipariş bilgilerini seçer, `fct_customer_summary` tablosunu besler |
| marts | `fct_customer_churn` | Her satır bir alışveriş. Alışverişin yapıldığı ayın ortalama enflasyon beklentisiyle birleştirilir |
| marts | `dim_customers` | Her satır bir müşteri. Recency, frequency, monetary (RFM) metrikleri ve churn bilgisi |
| marts | `fct_customer_summary` | Müşteri başına sipariş sayısı, toplam harcama ve ortalama sepet |
| marts | `ml_customer_features` | Segmentasyon modeli için müşteri düzeyinde özellik tablosu |
| seed | `customer_segments` | Segmentasyon modelinin çıktısı: her müşterinin segmenti |
| marts | `fct_segment_summary` | Segment başına müşteri sayısı, ortalama RFM, gelir payı, churn oranı |
| marts | `fct_segment_category` | Segment ve ürün kategorisi kırılımı |

Temel hazırlık kararları:

- Sütun adları küçük harfli ve alt çizgili hale getirildi (`Customer ID` → `customer_id`).
- 47.596 alışverişin `Returns` değeri boştur. Bunlar iade edilmemiş (`is_returned = 0`) kabul edildi.
- Ham veride `Age` ve `Customer Age` sütunları aynı değerleri içerir. Yalnızca `Customer Age` kullanılır.
- Enflasyon günlük olduğundan, alışverişlerle birleştirilmeden önce aylık ortalamaya çevrildi.
- Churn bilgisi kaynakta müşteri düzeyindedir, yani bir müşterinin tüm alışverişlerinde aynı değeri taşır. Bu yüzden churn oranı farklı müşteri sayısı üzerinden hesaplanır.
- **KVKK:** Müşteri adı staging katmanında çıkarıldı. Sonraki tablolarda müşteriler yalnızca anonim `customer_id` ile temsil edilir.

## Testler

Projede iki tür otomatik test vardır. Hepsi geçer.

**1. dbt veri testleri (39 test).** `dbt test` ile çalışır.
- **Sütun testleri (33):** anahtarların tekil ve dolu olması, tablolar arası ilişkiler, izin verilen değerler.
- **İş kuralı testleri (6):** verinin iş açısından anlamlı olup olmadığını kontrol eder. Her biri `nova_dbt/tests/` klasöründe bir SQL dosyasıdır.

| İş kuralı | Test dosyası |
|---|---|
| Harcama tutarı negatif olamaz | `assert_harcama_negatif_degil.sql` |
| Her müşteri en az 1 alışveriş yapmış olmalı | `assert_frequency_en_az_1.sql` |
| İade oranı 0 ile 1 arasında olmalı | `assert_iade_orani_0_ile_1_arasinda.sql` |
| Bir müşterinin kategori payları toplamı 1 olmalı | `assert_kategori_paylari_toplami_1.sql` |
| Segment payları (müşteri, gelir, kategori) toplamı %100 olmalı | `assert_segment_paylari_toplami_100.sql` |
| Alışveriş tarihi 1 Ocak 2020 – 15 Eylül 2023 arasında olmalı | `assert_alisveris_tarihi_aralikta.sql` |

**2. Model testleri (19 test).** `pytest -v` ile çalışır, `tests/test_model.py` dosyasındadır. Kontrol edilenler:
- Model ve ayarlar dosyası açılıyor, içerikleri eksiksiz ve birbiriyle tutarlı.
- Model 3 sütunu doğru sırayla bekliyor ve her zaman 4 segmentten birini veriyor.
- Dört örnek müşteri beklenen segmente düşüyor.
- Uç değerlerde (0 gün, çok yüksek harcama) ve 1.000 rastgele müşteride hata vermiyor.
- Aynı müşteri için her seferinde aynı sonucu veriyor, eksik sütun verilirse hata veriyor.
- Uygulamadaki 3.000 müşterilik örneklemde model, kayıtlı segmentlerle %100 aynı sonucu veriyor.
- Uygulamanın kullandığı segment özetinde paylar toplamı %100.

Ayrıca `python scripts/model_yukle_test.py` modeli sıfırdan yükleyip 14 kontrol yapar.

Model, sütun ve test ayrıntıları [dbt README](nova_dbt/README.md) ve [veri sözlüğü](nova_dbt/VERI_SOZLUGU.md) dosyalarındadır.

## Dashboard

### Araç seçimi: neden Power BI değil, Looker Studio?
El kitabında ana araç olarak Power BI Desktop öneriliyor, alternatif olarak da Looker Studio gösteriliyor. Biz Looker Studio'yu seçtik:
- Ekibin dört üyesinden üçü Mac kullanıyor. Power BI Desktop yalnızca Windows'ta çalışıyor, Looker Studio ise tarayıcıdan her bilgisayarda açılıyor.
- Rapor tek bir bağlantıyla paylaşılabiliyor ve ücretsiz.
- Rapor Streamlit uygulamasına gömülebiliyor. Bu sayede dashboard ve model tek bir ürün hâline geliyor. Power BI'da web'e yayımlamak kurumsal hesap gerektiriyor.

### Sayfalar
Looker Studio raporu dört sayfadan oluşur. Ekran görüntüleri `dashboard/` klasöründedir.

**Sayfa 1: Müşteri ve Churn Analizi.** Churn oranı, toplam müşteri, toplam harcama, kategoriye göre aylık harcama, cinsiyete ve yaş grubuna göre churn oranı.

![Sayfa 1](dashboard/sayfa1_musteri_churn.png)

**Sayfa 2: Enflasyon Etkisi.** Ortalama ve en yüksek aylık enflasyon, aylık ortalama enflasyon, aylık toplam harcama ve enflasyon grubuna göre churn oranı. Enflasyon grupları, alışverişin yapıldığı aydaki enflasyona göre oluşturulur: 2,0 altı, 2,0-2,3, 2,3-2,6, 2,6 ve üstü.

![Sayfa 2](dashboard/sayfa2_enflasyon_etkisi.png)

**Sayfa 3: Satın Alma Davranışı.** Alışveriş sayısı, ortalama sepet ve iade oranı, ödeme yöntemine ve kategoriye göre harcama payı, kategori ve ödeme yöntemi kırılımı.

![Sayfa 3](dashboard/sayfa3_satin_alma.png)

**Sayfa 4: Müşteri Segmentleri (Bölüm 2).** Segment büyüklükleri, segment başına harcama ve recency, segment-kategori kırılımı ve segment filtresi. Veri kaynağı: `fct_segment_summary` ve `fct_segment_category`.

![Sayfa 4](dashboard/sayfa4_musteri_segmentleri.png)

### Ana göstergeler
Göstergeler dbt tablolarıyla doğrulanmıştır.

| Gösterge | Değer |
|---|---|
| Müşteri sayısı | 49.673 |
| Alışveriş sayısı | 250.000 |
| Churn oranı | %20,01 (9.942 müşteri) |
| Toplam harcama | 681.342.683 |
| Ortalama sepet | 2.725,37 |
| İade oranı | %40,31 |

## Model: müşteri segmentasyonu

| | |
|---|---|
| **Özellikler** | RFM: `recency_days` (son alışverişten bu yana gün), `frequency` (alışveriş sayısı), `monetary` (toplam harcama) |
| **Karşılaştırılan algoritmalar** | K-Means, Gaussian Mixture, Agglomerative (k = 4) |
| **Seçilen model** | K-Means (k = 4), ölçekleyiciyle birlikte tek Pipeline |
| **Değerlendirme** | Silhouette, Davies-Bouldin, Calinski-Harabasz. K-Means üç ölçütte de en iyi sonucu verdi |

| Segment | Müşteri payı | Özelliği | Önerilen aksiyon |
|---|---|---|---|
| Sadık Yüksek Harcayanlar | %16,6 | Sık alışveriş yapar, en çok harcar | Sadakat programı: VIP avantajları, erken erişim, ücretsiz kargo |
| Düzenli Orta Segment | %37,5 | Orta sıklıkta ve tutarda alışveriş | Çapraz satış: farklı kategorilerden kişisel öneriler |
| Düşük Harcamalı Müşteriler | %30,4 | Az alışveriş yapar, az harcar | Sepet büyütme: tamamlayıcı ürünler, tutar üzeri kampanyalar |
| Uzun Süredir Pasif | %15,5 | Ortalama yaklaşık 2 yıldır alışveriş yapmamış | Geri kazanım: kişiye özel kupon, "sizi özledik" e-postası |

Metrikler, k seçimi, sınırlılıklar ve etik değerlendirme [MODEL_CARD.md](MODEL_CARD.md) dosyasındadır. Modelin başarısı (metrikler, elbow grafiği, algoritma karşılaştırması, segmentlerin ayrışması, kararlılık testi) canlı uygulamanın **📈 Model Başarısı** sekmesinde grafiklerle gösterilir.

Eğitilmiş model ve ayarlar dosyası **Hugging Face**'te yayımlanmıştır: [aynurcakiroglu/ybs-musteri-segmentasyonu](https://huggingface.co/aynurcakiroglu/ybs-musteri-segmentasyonu). Model oradan şöyle indirilip kullanılabilir:

```python
import joblib, pandas as pd
from huggingface_hub import hf_hub_download

bundle = joblib.load(hf_hub_download("aynurcakiroglu/ybs-musteri-segmentasyonu", "segment_model.joblib"))
musteri = pd.DataFrame([{"recency_days": 30, "frequency": 9, "monetary": 25000}])
print(bundle["segment_names"][int(bundle["pipeline"].predict(musteri[bundle["features"]])[0])])
```

## Bulgular

**Bölüm 1:**
- Churn cinsiyete göre neredeyse sabittir: kadınlarda %19,74, erkeklerde %20,30.
- Yaş gruplarında churn oranı %19,7 ile %21,0 arasında kalır. En yüksek grup 18-24 yaştır.
- Churn, enflasyonla belirgin biçimde değişmez. Alışveriş ayının enflasyon düzeyine göre gruplanan müşterilerde churn oranı %19,9 ile %20,0 arasındadır.
- Aylık ortalama enflasyon 0,99 ile 2,88 arasında değişir (ortalama 2,16). Aylık harcamayla ilişkisi çok zayıftır (korelasyon yaklaşık -0,08).
- Ödeme yöntemine göre harcama payı: Credit Card %40,2, PayPal %29,9, Cash %19,9, Crypto %9,9.
- Kategoriye göre harcama payı: Books %30,1, Clothing %30,0, Electronics %20,0, Home %19,9.

**Bölüm 2:**
- Hazır churn etiketi tahmin edilemiyor (ROC-AUC ≈ 0,50).
- Müşterilerin %16,6'sı olan "Sadık Yüksek Harcayanlar" segmenti toplam harcamanın yaklaşık %30'unu yapıyor.
- "Uzun Süredir Pasif" segmenti (%15,5) ortalama 718 gündür alışveriş yapmamış. Geri kazanım kampanyası için en net hedef grup bu.

## Sınırlılıklar

- Bulgular ilişkiyi gösterir, nedensellik kanıtlamaz.
- E-ticaret verisi sentetiktir. Segmentlerin gerçek müşteri davranışını ne kadar yansıttığı gerçek veriyle doğrulanmalıdır.
- Segmentasyonda silhouette skoru yaklaşık 0,33'tür. Bu orta düzey bir ayrışmadır, segmentler arasında keskin sınırlar yoktur.
- FRED T10YIE piyasa temelli bir enflasyon beklentisidir, tüketici fiyat endeksi değildir.
- Eylül 2023 verisi ayın 15'ine kadardır, bu yüzden aylık toplamlarda son ay eksik görünür.
- Kaynaktaki `Total Purchase Amount`, `Product Price × Quantity` ile eşleşmez (yalnızca çok az satırda eşleşir). Dashboard `Total Purchase Amount` değerini olduğu gibi kullanır.
- Boş `Returns` değerleri "iade edilmedi" sayıldığından iade oranı olduğundan düşük kalmış olabilir.
- Dashboard, Looker Studio'ya yüklenen CSV dosyalarından beslenir. Veri yenilenirse dosyaların yeniden yüklenmesi gerekir.

## Ekip: kim ne yaptı?

Her üye kendi kısmını kendi GitHub hesabından commit etmiştir. Katkı geçmişi repodaki commit ve pull request kayıtlarında görülebilir.

| Üye | Bölüm 1 | Bölüm 2 |
|---|---|---|
| Mervegül Ölçek | DuckDB altyapısı, dbt projesinin kurulumu, analiz notebook | Streamlit uygulaması, dashboard entegrasyonu, canlıya alma, Model Başarısı sekmesi ve arayüz tasarımı |
| Aynur Çakıroğlu | Staging modelleri, veri temizleme, analiz notebook | `ml_customer_features`, KVKK düzenlemesi, segment seed'i ve özet modelleri, dbt iş kuralı testleri, model testleri, Hugging Face, README |
| Ayşegül Esma Demircan | Mart modelleri, dbt testleri, dbt dokümantasyonu, veri sözlüğü | Dashboard segment sayfası, veri sözlüğü güncellemesi, dbt docs, proje raporu |
| Esma Handan Tamer | Looker Studio dashboard, README dosyaları | Segmentasyon modeli, algoritma karşılaştırması, eğitim notebook'u, ayarlar dosyası, kararlılık testi, model kartı |

### Ayrıntılı görev dağılımı

**Mervegül Ölçek**
- Projenin DuckDB altyapısını kurdu: ham CSV dosyalarını veritabanına yükleyen `scripts/init_duckdb.py`.
- dbt projesini (`nova_dbt`) başlattı ve bağlantı ayarlarını yaptı.
- Streamlit uygulamasını (`app/app.py`) geliştirdi: segment tahmini ekranı, segment profilleri, Looker Studio raporunun uygulamaya gömülmesi.
- Uygulamayı Streamlit Cloud'da canlıya aldı.
- Hocanın geri bildiriminden sonra **📈 Model Başarısı** sekmesini ekledi (metrikler, elbow grafiği, algoritma karşılaştırması, segment ayrışması, kararlılık), uygulamaya özel tema ve yeni segment grafikleri (halka grafik, segment haritası) ekledi.

**Aynur Çakıroğlu**
- Staging modellerini yazdı ve veri temizleme kararlarını uyguladı (sütun adları, veri türleri, boş iade değerleri).
- Bölüm 2 için modele girecek özellik tablosu `ml_customer_features`'ı hazırladı.
- KVKK düzenlemesi: müşteri adını staging katmanında çıkardı.
- Segmentasyon sonuçlarını dbt'ye seed (`customer_segments`) olarak ekledi, dashboard'u besleyen `fct_segment_summary` ve `fct_segment_category` modellerini yazdı.
- Hocanın geri bildiriminden sonra 6 **dbt iş kuralı testi** (`nova_dbt/tests/`) ve 19 **model testi** (`tests/test_model.py`) yazdı.
- Modeli ve ayarlar dosyasını **Hugging Face**'e yükledi ve model sayfasını hazırladı.
- Bölüm 2 için README güncellemelerini yaptı ve "Kim ne yaptı" bölümünü yazdı.

**Ayşegül Esma Demircan**
- Mart modellerini (`fct_customer_churn`, `dim_customers`, `fct_customer_summary`) ve sütun testlerini yazdı.
- Veri sözlüğünü (`nova_dbt/VERI_SOZLUGU.md`) ve dbt dokümantasyonunu (`docs/dbt_docs.html`) hazırladı.
- Looker Studio raporuna Bölüm 2'nin segment sayfasını ekledi.
- Proje raporunu (`docs/`) hazırladı, veri sözlüğünün test bölümünü ve dbt dokümantasyonunu güncelledi.

**Esma Handan Tamer**
- Bölüm 1'de Looker Studio dashboard'unu (müşteri ve churn, enflasyon, satın alma davranışı sayfaları) ve README dosyalarını hazırladı.
- Churn tahmin denemesini yaptı ve segmentasyona geçiş kararını belgeledi.
- RFM özellikleriyle K-Means segmentasyon modelini geliştirdi, k seçimini (elbow, silhouette) ve üç algoritmanın karşılaştırmasını yaptı.
- Hocanın geri bildiriminden sonra eğitimi ayrı bir notebook'a (`notebook/03_model_egitimi.ipynb`) taşıdı; modeli `models/` klasörüne, sonuçları `results/` klasörüne ayırdı; ayarlar dosyası (`model_config.json`), kararlılık testi ve model yükleme testi (`scripts/model_yukle_test.py`) ekledi.
- Model kartını (`MODEL_CARD.md`) yazdı ve güncelledi.
