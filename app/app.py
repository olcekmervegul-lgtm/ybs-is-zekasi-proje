"""
E-Ticaret Müşteri Segmentasyonu - Streamlit uygulaması
YBS305 İş Zekâsı ve Veri Madenciliği, Dönem Projesi Bölüm 2

Dashboard (Looker Studio), segmentasyon modeli ve modelin başarısını tek bir üründe birleştirir.
Çalıştırmak için (repo ana klasöründen):  streamlit run app/app.py
"""

import json
from pathlib import Path

import altair as alt
import joblib
import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# Ayarlar ve dosya yolları
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent          # repo ana klasörü
MODEL_PATH = ROOT / "models" / "segment_model.joblib"
CONFIG_PATH = ROOT / "models" / "model_config.json"
DATA_DIR = ROOT / "app" / "data"
RESULTS_DIR = ROOT / "results"

LOOKER_REPORT_ID = "6a04596f-32f7-4332-a4a5-c3d2792313ce"
LOOKER_URL = f"https://lookerstudio.google.com/reporting/{LOOKER_REPORT_ID}"
LOOKER_EMBED_URL = f"https://lookerstudio.google.com/embed/reporting/{LOOKER_REPORT_ID}"
REPO_URL = "https://github.com/olcekmervegul-lgtm/ybs-is-zekasi-proje"

# Renk paleti: her segment her grafikte aynı renkte görünür
SEGMENT_ORDER = [
    "Sadık Yüksek Harcayanlar",
    "Düzenli Orta Segment",
    "Düşük Harcamalı Müşteriler",
    "Uzun Süredir Pasif",
]
SEGMENT_COLORS = ["#0F9D7A", "#3B6FD8", "#E8A33C", "#D9534F"]
SEGMENT_ICONS = ["💎", "🔁", "🛒", "💤"]
PRIMARY = "#4338CA"
PRIMARY_LIGHT = "#EEF0FF"
MUTED = "#6B7280"
CATEGORY_TR = {"Books": "Kitap", "Clothing": "Giyim", "Electronics": "Elektronik", "Home": "Ev"}

st.set_page_config(page_title="Müşteri Segmentasyonu", page_icon="🛍️", layout="wide")

# ---------------------------------------------------------------------------
# Görünüm (CSS): varsayılan Streamlit görünümünden çıkmak için
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"], .stMarkdown, .stText, button, input {{ font-family: 'Inter', sans-serif; }}
    #MainMenu, footer, [data-testid="stToolbar"] {{ visibility: hidden; }}
    [data-testid="stHeader"] {{ background: transparent; }}
    .block-container {{ padding-top: 1.6rem; max-width: 1250px; }}

    .hero {{
        background: linear-gradient(120deg, #312E81 0%, #4338CA 45%, #0F9D7A 100%);
        border-radius: 22px; padding: 30px 36px; color: white; margin-bottom: 18px;
        box-shadow: 0 12px 30px rgba(67, 56, 202, .18);
    }}
    .hero h1 {{ color: white; font-size: 2.15rem; font-weight: 800; margin: 0 0 6px 0; letter-spacing: -.5px; }}
    .hero p {{ color: rgba(255,255,255,.88); font-size: 1.02rem; margin: 0 0 18px 0; max-width: 820px; }}
    .chips {{ display: flex; flex-wrap: wrap; gap: 10px; }}
    .chip {{ background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.25);
             border-radius: 999px; padding: 6px 14px; font-size: .86rem; font-weight: 600; color: white; }}

    .kpi {{ background: white; border: 1px solid #E6E8F0; border-radius: 16px; padding: 16px 18px;
            box-shadow: 0 2px 6px rgba(17, 24, 39, .04); height: 100%; }}
    .kpi .label {{ color: {MUTED}; font-size: .82rem; font-weight: 600; text-transform: uppercase; letter-spacing: .4px; }}
    .kpi .value {{ color: #111827; font-size: 1.65rem; font-weight: 800; margin-top: 4px; }}
    .kpi .note {{ color: {MUTED}; font-size: .8rem; margin-top: 2px; }}

    .seg-card {{ background: white; border-radius: 16px; padding: 18px; border: 1px solid #E6E8F0;
                 border-top: 6px solid var(--c); height: 100%; box-shadow: 0 2px 6px rgba(17,24,39,.04); }}
    .seg-card h4 {{ margin: 0 0 6px 0; color: var(--c); font-size: 1.05rem; font-weight: 800; }}
    .seg-card .big {{ font-size: 1.5rem; font-weight: 800; color: #111827; }}
    .seg-card .small {{ color: {MUTED}; font-size: .84rem; }}
    .seg-card .action {{ margin-top: 10px; font-size: .86rem; color: #374151; background: #F8F9FC;
                         border-radius: 10px; padding: 8px 10px; }}

    .result {{ border-radius: 18px; padding: 22px 26px; color: white; margin: 8px 0 14px 0; }}
    .result .t {{ font-size: .85rem; opacity: .85; font-weight: 600; text-transform: uppercase; letter-spacing: .5px; }}
    .result .n {{ font-size: 1.9rem; font-weight: 800; margin: 2px 0 6px 0; }}
    .result .a {{ font-size: 1rem; opacity: .95; }}

    .explain {{ background: {PRIMARY_LIGHT}; border-left: 5px solid {PRIMARY}; border-radius: 10px;
                padding: 12px 16px; color: #1F2937; font-size: .95rem; margin: 6px 0 12px 0; }}
    .section-title {{ font-size: 1.25rem; font-weight: 800; color: #111827; margin: 18px 0 4px 0; }}
    .section-sub {{ color: {MUTED}; font-size: .92rem; margin-bottom: 8px; }}

    .stTabs [data-baseweb="tab-list"] {{ gap: 6px; background: white; padding: 6px; border-radius: 14px;
                                          border: 1px solid #E6E8F0; }}
    .stTabs [data-baseweb="tab"] {{ height: 44px; border-radius: 10px; padding: 0 18px; font-weight: 600; }}
    .stTabs [aria-selected="true"] {{ background: {PRIMARY}; color: white !important; }}
    .stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}
    [data-testid="stSidebar"] {{ background: #1E1B4B; }}
    [data-testid="stSidebar"] * {{ color: #E5E7FF !important; }}
    [data-testid="stSidebar"] a {{ color: #A5B4FC !important; }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Model ve verileri yükleme (bir kez yüklenir, sonra önbellekten gelir)
# ---------------------------------------------------------------------------
@st.cache_resource
def load_model():
    return joblib.load(MODEL_PATH)


@st.cache_data
def load_data():
    with open(CONFIG_PATH, encoding="utf-8") as f:
        config = json.load(f)
    summary = pd.read_csv(DATA_DIR / "segment_summary.csv")
    category = pd.read_csv(DATA_DIR / "segment_category.csv")
    category["kategori"] = category["product_category"].map(CATEGORY_TR)
    sample = pd.read_csv(DATA_DIR / "customer_sample.csv")
    results = {
        "k": pd.read_csv(RESULTS_DIR / "k_selection.csv"),
        "algo": pd.read_csv(RESULTS_DIR / "algorithm_comparison.csv"),
        "churn": pd.read_csv(RESULTS_DIR / "churn_baseline_results.csv"),
        "stability": pd.read_csv(RESULTS_DIR / "stability.csv"),
    }
    return config, summary, category, sample, results


def tr(value, decimals=0):
    """Sayıyı Türkçe biçimde yazar: 1.234.567,89"""
    text = f"{value:,.{decimals}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def kpi(col, label, value, note=""):
    col.markdown(f"<div class='kpi'><div class='label'>{label}</div><div class='value'>{value}</div>"
                 f"<div class='note'>{note}</div></div>", unsafe_allow_html=True)


def section(title, sub=""):
    st.markdown(f"<div class='section-title'>{title}</div>"
                + (f"<div class='section-sub'>{sub}</div>" if sub else ""), unsafe_allow_html=True)


def explain(text):
    st.markdown(f"<div class='explain'>{text}</div>", unsafe_allow_html=True)


bundle = load_model()
pipeline = bundle["pipeline"]
FEATURES = bundle["features"]
SEGMENT_NAMES = bundle["segment_names"]
SEGMENT_ACTIONS = bundle["segment_actions"]
config, summary, category, sample, results = load_data()
by_name = summary.set_index("segment_name")
color_of = dict(zip(SEGMENT_ORDER, SEGMENT_COLORS))
icon_of = dict(zip(SEGMENT_ORDER, SEGMENT_ICONS))
seg_scale = alt.Scale(domain=SEGMENT_ORDER, range=SEGMENT_COLORS)
m = config["metrics"]
algo = results["algo"].rename(columns={"silhouette (↑)": "silhouette", "davies_bouldin (↓)": "davies_bouldin",
                                       "calinski_harabasz (↑)": "calinski_harabasz"})
stab = results["stability"]

# ---------------------------------------------------------------------------
# Kenar çubuğu
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🛍️ Proje hakkında")
    st.write("E-ticaret müşterilerini satın alma davranışlarına göre dört segmente ayıran "
             "kümeleme modeli, proje dashboard'u ve modelin başarı ölçümleri.")
    st.markdown("**Veri hattı**  \nHam CSV → DuckDB → dbt → Looker Studio + K-Means → Streamlit")
    st.markdown(f"**Model**  \nStandardScaler + K-Means, k = {config['kmeans']['n_clusters']}  \n"
                f"Özellikler: {', '.join(FEATURES)}")
    st.markdown(f"[GitHub reposu]({REPO_URL})  \n[Model kartı]({REPO_URL}/blob/main/MODEL_CARD.md)  \n"
                f"[Looker Studio raporu]({LOOKER_URL})")
    st.caption("Veri sentetiktir (Kaggle, Faker ile üretilmiş). Uygulama kişisel veri istemez ve saklamaz.")
    st.caption("YBS305 İş Zekâsı ve Veri Madenciliği · Dönem Projesi")

# ---------------------------------------------------------------------------
# Başlık (ilk bakışta modelin başarısı görünsün)
# ---------------------------------------------------------------------------
stab_mean = config.get("stability_ari_mean", stab["ari"].mean())
st.markdown(
    f"""
    <div class="hero">
      <h1>🛍️ E-Ticaret Müşteri Segmentasyonu</h1>
      <p>Müşterileri <b>son alışveriş zamanı</b>, <b>alışveriş sıklığı</b> ve <b>toplam harcama</b> (RFM) bilgilerine göre
      dört segmente ayırıyor, her segment için bir pazarlama aksiyonu öneriyoruz.</p>
      <div class="chips">
        <span class="chip">Model: K-Means · k = {config['kmeans']['n_clusters']}</span>
        <span class="chip">Silhouette: {tr(m['silhouette'], 3)}</span>
        <span class="chip">Davies-Bouldin: {tr(m['davies_bouldin'], 3)}</span>
        <span class="chip">Kararlılık (ARI): {tr(stab_mean, 3)}</span>
        <span class="chip">{tr(config['training_data']['n_customers'])} müşteri</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_overview, tab_predict, tab_success, tab_profiles = st.tabs(
    ["🏠 Genel Bakış", "🎯 Segment Tahmini", "📈 Model Başarısı", "👥 Segment Profilleri"]
)

# ---------------------------------------------------------------------------
# Sekme 1: Genel bakış (dashboard)
# ---------------------------------------------------------------------------
with tab_overview:
    total_customers = int(summary["customer_count"].sum())
    total_revenue = summary["total_monetary"].sum()
    total_purchases = int(category["purchase_count"].sum())
    churn_rate = (summary["churn_rate_pct"] * summary["customer_count"]).sum() / total_customers
    best, passive = by_name.loc["Sadık Yüksek Harcayanlar"], by_name.loc["Uzun Süredir Pasif"]

    c = st.columns(4)
    kpi(c[0], "Müşteri", tr(total_customers), "dbt: ml_customer_features")
    kpi(c[1], "Alışveriş", tr(total_purchases), "Ocak 2020 – Eylül 2023")
    kpi(c[2], "Toplam harcama", tr(total_revenue), "tüm alışverişler")
    kpi(c[3], "Ortalama sepet", tr(total_revenue / total_purchases, 2), "harcama ÷ alışveriş")
    st.write("")
    c = st.columns(4)
    kpi(c[0], "Churn oranı", f"%{tr(churn_rate, 1)}", "her segmentte ≈ %20 → tahmin edilemiyor")
    kpi(c[1], "Segment sayısı", "4", "elbow + silhouette ile seçildi")
    kpi(c[2], "Sadıkların gelir payı", f"%{tr(best['revenue_share_pct'], 1)}",
        f"müşterilerin yalnızca %{tr(best['customer_share_pct'], 1)}'sı")
    kpi(c[3], "Pasif müşteri", tr(passive["customer_count"]),
        f"ortalama {tr(passive['avg_recency_days'])} gündür alışveriş yok")

    section("Looker Studio raporu", "Dört sayfa: Müşteri ve Churn Analizi, Enflasyon Etkisi, Satın Alma Davranışı, "
                                    "Müşteri Segmentleri. Sayfalar arasında raporun alt kısmından geçebilirsiniz.")
    st.iframe(LOOKER_EMBED_URL, height=720)
    st.link_button("Rapor görünmüyorsa yeni sekmede açın ↗", LOOKER_URL)

# ---------------------------------------------------------------------------
# Sekme 2: Segment tahmini
# ---------------------------------------------------------------------------
with tab_predict:
    section("Bir müşterinin segmentini tahmin edin",
            "Müşterinin üç bilgisini girin; model müşteriyi en yakın segment merkezine atar ve aksiyon önerir.")
    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        recency = c1.number_input("Son alışverişten bu yana geçen gün", 0, 1500, 60, 10,
                                  help="Veri setinde 0 ile yaklaşık 1.350 gün arasında.")
        frequency = c2.number_input("Toplam alışveriş sayısı", 1, 30, 5, 1,
                                    help="Veri setinde 1 ile 17 arasında, ortalama yaklaşık 5.")
        monetary = c3.number_input("Toplam harcama", 0, 100_000, 12_000, 500,
                                   help="Veri setinde ortalama yaklaşık 13.700.")
        clicked = st.button("Segmenti tahmin et", type="primary", width="stretch")

    if clicked:
        customer = pd.DataFrame([{"recency_days": recency, "frequency": frequency, "monetary": monetary}])
        segment = SEGMENT_NAMES[int(pipeline.predict(customer[FEATURES])[0])]
        seg = by_name.loc[segment]
        st.markdown(
            f"<div class='result' style='background:{color_of[segment]}'>"
            f"<div class='t'>Tahmin edilen segment</div><div class='n'>{icon_of[segment]} {segment}</div>"
            f"<div class='a'><b>Önerilen aksiyon:</b> {SEGMENT_ACTIONS[segment]}</div></div>",
            unsafe_allow_html=True,
        )
        st.markdown("**Bu müşteri, segmentinin ortalamasıyla karşılaştırıldığında:**")
        k1, k2, k3 = st.columns(3)
        k1.metric("Son alışverişten bu yana (gün)", tr(recency), border=True,
                  delta=f"{tr(recency - seg['avg_recency_days'])} gün", delta_color="inverse",
                  help=f"Segment ortalaması: {tr(seg['avg_recency_days'])} gün")
        k2.metric("Alışveriş sayısı", tr(frequency), border=True, delta=tr(frequency - seg["avg_frequency"], 1),
                  help=f"Segment ortalaması: {tr(seg['avg_frequency'], 1)}")
        k3.metric("Toplam harcama", tr(monetary), border=True, delta=tr(monetary - seg["avg_monetary"]),
                  help=f"Segment ortalaması: {tr(seg['avg_monetary'])}")

        # Müşterinin segment haritasındaki yeri
        point = pd.DataFrame([{"recency_days": recency, "monetary": monetary}])
        base = alt.Chart(sample).mark_circle(size=18, opacity=0.35).encode(
            x=alt.X("recency_days:Q", title="Son alışverişten bu yana geçen gün"),
            y=alt.Y("monetary:Q", title="Toplam harcama"),
            color=alt.Color("segment_name:N", scale=seg_scale, title="Segment"),
        )
        star = alt.Chart(point).mark_point(shape="diamond", size=420, filled=True, color="#111827",
                                           stroke="white", strokeWidth=2).encode(x="recency_days:Q", y="monetary:Q")
        st.altair_chart((base + star).properties(height=360, title="Girilen müşterinin segment haritasındaki yeri (◆)"),
                        width="stretch")
    st.info("Model yalnızca üç davranış bilgisini kullanır; isim, yaş veya cinsiyet istemez. Segmentler pazarlama "
            "önerisi içindir, bir müşteri hakkında tek başına olumsuz karar vermek için kullanılmamalıdır.", icon="ℹ️")

# ---------------------------------------------------------------------------
# Sekme 3: Model başarısı
# ---------------------------------------------------------------------------
with tab_success:
    section("Modelin başarısını nasıl ölçtük?",
            "Kümelemede 'doğru cevap' (etiket) olmadığı için doğruluk ve karmaşıklık matrisi kullanılamaz. "
            "Başarıyı kümeleme metrikleri, segmentlerin ayrışması ve kararlılık testiyle ölçtük.")
    c = st.columns(4)
    kpi(c[0], "Silhouette ↑", tr(m["silhouette"], 3), "−1 ile 1 arası · orta düzey ayrışma")
    kpi(c[1], "Davies-Bouldin ↓", tr(m["davies_bouldin"], 3), "düşük = kümeler daha az karışık")
    kpi(c[2], "Calinski-Harabasz ↑", tr(m["calinski_harabasz"]), "yüksek = sıkı ve ayrık kümeler")
    kpi(c[3], "Kararlılık (ARI) ↑", tr(stab_mean, 3), "1 = her denemede aynı segmentler")

    # 1. Neden kümeleme?
    section("1. Neden churn tahmini değil de kümeleme?")
    left, right = st.columns([1, 1.2])
    with left:
        churn = results["churn"].rename(columns={"model": "Model", "accuracy": "Accuracy", "f1": "F1", "roc_auc": "ROC-AUC"})
        st.dataframe(churn, hide_index=True, width="stretch")
    with right:
        explain("Veri setindeki hazır <b>Churn</b> etiketini Logistic Regression ve Random Forest ile tahmin etmeyi "
                "denedik. Modellerin <b>ROC-AUC değeri ≈ 0,50</b>: yazı-tura atmaktan farksız. Hiçbir şey öğrenmeyen "
                "Dummy model bile %80 doğruluk alıyor, çünkü müşterilerin %80'i churn etmemiş. Churn etiketi müşteri "
                "davranışıyla ilişkili olmadığı için iş kararı üretebilecek problem olarak <b>müşteri segmentasyonunu</b> seçtik.")

    # 2. Neden 4 küme? Elbow
    section("2. Neden 4 küme? Elbow (dirsek) yöntemi",
            "K-Means'i k = 2…8 için eğittik; her k için kümelerin içindeki toplam uzaklığı (inertia) ve silhouette skorunu ölçtük.")
    kdf = results["k"].copy()
    kdf["seçilen"] = kdf["k"].eq(config["kmeans"]["n_clusters"])
    left, right = st.columns(2)
    with left:
        line = alt.Chart(kdf).mark_line(color=PRIMARY, strokeWidth=3).encode(
            x=alt.X("k:O", title="Küme sayısı (k)", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("inertia:Q", title="Inertia (küme içi toplam uzaklık)"))
        pts = alt.Chart(kdf).mark_circle(size=120).encode(
            x="k:O", y="inertia:Q",
            color=alt.condition("datum['seçilen']", alt.value("#0F9D7A"), alt.value(PRIMARY)),
            size=alt.condition("datum['seçilen']", alt.value(380), alt.value(110)),
            tooltip=["k", "inertia"])
        st.altair_chart((line + pts).properties(height=300, title="Elbow grafiği"), width="stretch")
    with right:
        bar = alt.Chart(kdf).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
            x=alt.X("k:O", title="Küme sayısı (k)", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("silhouette:Q", title="Silhouette (yüksek daha iyi)", scale=alt.Scale(domain=[0, 0.45])),
            color=alt.condition("datum['seçilen']", alt.value("#0F9D7A"), alt.value("#C7CBF5")),
            tooltip=["k", "silhouette", "davies_bouldin"])
        st.altair_chart(bar.properties(height=300, title="Silhouette skoru"), width="stretch")
    explain("<b>Karar: k = 4.</b> Elbow eğrisi k = 3–4 civarında kırılıyor: k = 2'den 4'e inertia yarıya düşüyor, "
            "sonrasında her yeni küme çok az kazanç sağlıyor. Silhouette k = 2–3'te biraz daha yüksek, ama 2–3 segment "
            "pazarlama için fazla kaba; k = 5'teki fark ise çok küçük ve yeni bir iş aksiyonu getirmiyor. "
            "k = 4'te metrikler makul ve her segment farklı bir aksiyona karşılık geliyor.")
    with st.expander("Tüm k değerlerinin tablosu"):
        st.dataframe(results["k"].rename(columns={"inertia": "inertia (elbow)", "silhouette": "silhouette ↑",
                                                   "davies_bouldin": "davies_bouldin ↓"}),
                     hide_index=True, width="stretch")

    # 3. Neden K-Means?
    section("3. Neden K-Means? Üç algoritmanın karşılaştırması",
            "Aynı veri, aynı k = 4 ve aynı 10.000 müşterilik örneklemle üç algoritma denendi.")
    left, right = st.columns([1.2, 1])
    with left:
        a1, a2 = st.columns(2)
        for col, field, title in [(a1, "silhouette", "Silhouette (↑ iyi)"), (a2, "davies_bouldin", "Davies-Bouldin (↓ iyi)")]:
            ch = alt.Chart(algo).mark_bar(cornerRadiusEnd=5).encode(
                y=alt.Y("algoritma:N", title=None, sort=["K-Means", "Agglomerative", "Gaussian Mixture"]),
                x=alt.X(f"{field}:Q", title=None),
                color=alt.condition("datum.algoritma == 'K-Means'", alt.value("#0F9D7A"), alt.value("#C7CBF5")),
                tooltip=["algoritma", alt.Tooltip(f"{field}:Q", format=".3f")])
            col.altair_chart(ch.properties(height=150, title=title), width="stretch")
        st.dataframe(algo.rename(columns={"silhouette": "Silhouette ↑", "davies_bouldin": "Davies-Bouldin ↓",
                                          "calinski_harabasz": "Calinski-Harabasz ↑", "algoritma": "Algoritma"}),
                     hide_index=True, width="stretch")
    with right:
        explain("<b>K-Means seçildi:</b> üç metriğin üçünde de en iyi sonucu verdi. Ayrıca<br>"
                "• 49.673 müşteride hızlı çalışıyor (Agglomerative bellek yetersizliği nedeniyle yalnızca örneklemde çalışabildi),<br>"
                "• yeni bir müşteriyi anında bir segmente atayabiliyor (bu uygulamadaki tahmin ekranı için gerekli),<br>"
                "• her segment bir küme merkeziyle tanımlandığı için sonuç kolay yorumlanıyor.")

    # 4. Segmentler ayrışıyor mu?
    section("4. Segmentler gerçekten ayrışıyor mu?",
            "Model doğru kümelediyse segmentlerin ortalama değerleri birbirinden belirgin şekilde farklı olmalı.")
    comp = summary.set_index("segment_name").loc[SEGMENT_ORDER, ["customer_count", "avg_recency_days",
                                                                 "avg_frequency", "avg_monetary"]].reset_index()
    show = comp.rename(columns={"segment_name": "Segment", "customer_count": "Müşteri",
                                "avg_recency_days": "Ort. son alışveriş (gün)", "avg_frequency": "Ort. alışveriş sayısı",
                                "avg_monetary": "Ort. harcama"})
    st.dataframe(show, hide_index=True, width="stretch",
                 column_config={"Ort. harcama": st.column_config.NumberColumn(format="%.0f"),
                                "Ort. son alışveriş (gün)": st.column_config.NumberColumn(format="%.0f"),
                                "Ort. alışveriş sayısı": st.column_config.NumberColumn(format="%.1f")})
    cols = st.columns(3)
    for col, field, title in zip(cols, ["avg_recency_days", "avg_frequency", "avg_monetary"],
                                 ["Ort. son alışveriş (gün)", "Ort. alışveriş sayısı", "Ort. harcama"]):
        ch = alt.Chart(comp).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
            x=alt.X("segment_name:N", sort=SEGMENT_ORDER, title=None, axis=alt.Axis(labels=False, ticks=False)),
            y=alt.Y(f"{field}:Q", title=None),
            color=alt.Color("segment_name:N", scale=seg_scale, legend=None),
            tooltip=["segment_name", alt.Tooltip(f"{field}:Q", format=",.1f")])
        col.altair_chart(ch.properties(height=220, title=title), width="stretch")
    st.caption("Renkler: 💎 Sadık Yüksek Harcayanlar · 🔁 Düzenli Orta Segment · 🛒 Düşük Harcamalı Müşteriler · 💤 Uzun Süredir Pasif")
    box_img = RESULTS_DIR / "figures" / "segment_ayrisma.png"
    if box_img.exists():
        st.image(str(box_img), caption="Segmentlerin RFM dağılımları (kutular örtüşmüyorsa segmentler ayrışmış demektir)")
    explain("'Uzun Süredir Pasif' segmenti ortalama ~720 gündür alışveriş yapmamışken diğerleri 135–195 gün aralığında. "
            "Diğer üç segment alışveriş sayısı (3,4 → 5,7 → 8,5) ve harcamada (≈8.350 → 15.700 → 24.580) "
            "basamak basamak ayrışıyor.")

    # 5. Kararlılık
    section("5. Model kararlı mı?",
            "Modeli 10 farklı başlangıç değeriyle ve müşterilerin rastgele %80'iyle 10 kez yeniden eğittik; "
            "yeni segmentleri asıl modelle Adjusted Rand Index (ARI) ile karşılaştırdık.")
    left, right = st.columns([1.2, 1])
    with left:
        sc = alt.Chart(stab).mark_circle(size=140, opacity=0.85).encode(
            x=alt.X("deneme:O", title="Deneme", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("ari:Q", title="ARI (1 = birebir aynı)", scale=alt.Scale(domain=[0.9, 1.0])),
            color=alt.Color("test:N", title=None, scale=alt.Scale(range=[PRIMARY, "#0F9D7A"]),
                            legend=alt.Legend(orient="bottom")),
            tooltip=["test", "deneme", "ari"])
        st.altair_chart(sc.properties(height=260), width="stretch")
    with right:
        s = stab.groupby("test")["ari"].agg(["mean", "min", "max"]).round(3).reset_index()
        st.dataframe(s.rename(columns={"test": "Test", "mean": "Ortalama", "min": "En düşük", "max": "En yüksek"}),
                     hide_index=True, width="stretch")
        explain("ARI değerleri 1'e çok yakın: model farklı başlangıçlarda ve farklı veri alt kümelerinde "
                "neredeyse aynı segmentleri buluyor. Segmentler tesadüfi değil, verideki yapıdan geliyor.")

    # 6. Ayarlar
    section("6. Model ayarları", "Modeli başka bir veride kullanmak için gereken ayarlar "
                                 "(models/model_config.json). Sütunlar bu sırayla verilmelidir.")
    sc_mean, sc_scale = config["scaler"]["mean"], config["scaler"]["scale"]
    settings = pd.DataFrame({"Sıra": range(1, len(FEATURES) + 1), "Sütun": FEATURES,
                             "Açıklama": [config["feature_descriptions"][f] for f in FEATURES],
                             "Ölçekleyici ortalaması": [round(sc_mean[f], 2) for f in FEATURES],
                             "Ölçekleyici std. sapması": [round(sc_scale[f], 2) for f in FEATURES]})
    st.dataframe(settings, hide_index=True, width="stretch")
    km = config["kmeans"]
    st.markdown(f"**K-Means:** n_clusters = {km['n_clusters']} · n_init = {km['n_init']} · random_state = {km['random_state']} "
                f"· scikit-learn {config['versions']['scikit-learn']}")
    d1, d2, _ = st.columns([1, 1, 2])
    d1.download_button("⬇️ Ayarlar dosyası (JSON)", CONFIG_PATH.read_bytes(), "model_config.json", "application/json",
                       width="stretch")
    d2.download_button("⬇️ Model dosyası (joblib)", MODEL_PATH.read_bytes(), "segment_model.joblib",
                       "application/octet-stream", width="stretch")

# ---------------------------------------------------------------------------
# Sekme 4: Segment profilleri
# ---------------------------------------------------------------------------
with tab_profiles:
    section("Dört segment ve önerilen aksiyonlar")
    cols = st.columns(4)
    for col, name in zip(cols, SEGMENT_ORDER):
        r = by_name.loc[name]
        col.markdown(
            f"<div class='seg-card' style='--c:{color_of[name]}'><h4>{icon_of[name]} {name}</h4>"
            f"<div class='big'>{tr(r['customer_count'])}</div>"
            f"<div class='small'>müşteri · %{tr(r['customer_share_pct'], 1)} · gelir payı %{tr(r['revenue_share_pct'], 1)}</div>"
            f"<div class='action'>{SEGMENT_ACTIONS[name]}</div></div>",
            unsafe_allow_html=True,
        )

    section("Segment dağılımı", "Müşterilerin segmentlere dağılımı ve her segmentin toplam harcamadan aldığı pay.")
    share = summary.set_index("segment_name").loc[SEGMENT_ORDER].reset_index()
    share["sira"] = range(len(share))
    left, right = st.columns([1, 1.3])
    with left:
        st.markdown("**Müşteri payı (%)**")
        share["etiket"] = "%" + share["customer_share_pct"].map(lambda v: tr(v, 1))
        arc = alt.Chart(share).encode(
            theta=alt.Theta("customer_count:Q", stack=True),
            order=alt.Order("sira:Q"),
            color=alt.Color("segment_name:N", scale=seg_scale, legend=None),
            tooltip=[alt.Tooltip("segment_name:N", title="Segment"), alt.Tooltip("customer_count:Q", title="Müşteri"),
                     alt.Tooltip("etiket:N", title="Pay")])
        donut = arc.mark_arc(innerRadius=62, outerRadius=115, cornerRadius=4, padAngle=0.012)
        labels = arc.mark_text(radius=140, fontSize=14, fontWeight="bold").encode(text="etiket:N")
        st.altair_chart((donut + labels).properties(height=330), width="stretch")
    with right:
        sl = share.melt(id_vars="segment_name", value_vars=["customer_share_pct", "revenue_share_pct"],
                        var_name="ölçü", value_name="yüzde")
        sl["ölçü"] = sl["ölçü"].map({"customer_share_pct": "Müşteri payı", "revenue_share_pct": "Gelir payı"})
        bars = alt.Chart(sl).mark_bar(cornerRadiusEnd=5).encode(
            y=alt.Y("segment_name:N", sort=SEGMENT_ORDER, title=None, axis=alt.Axis(labelLimit=220)),
            x=alt.X("yüzde:Q", title="%"),
            yOffset=alt.YOffset("ölçü:N", sort=["Müşteri payı", "Gelir payı"]),
            color=alt.Color("ölçü:N", title=None, scale=alt.Scale(range=["#C7CBF5", PRIMARY]),
                            legend=alt.Legend(orient="bottom")),
            tooltip=["segment_name", "ölçü", "yüzde"])
        text = bars.mark_text(align="left", dx=4, fontSize=11).encode(text=alt.Text("yüzde:Q", format=".1f"),
                                                                       color=alt.value("#374151"))
        st.markdown("**Müşteri payı ve gelir payı (%)**")
        st.altair_chart((bars + text).properties(height=330), width="stretch")
    explain(f"💎 Sadık Yüksek Harcayanlar müşterilerin yalnızca <b>%{tr(by_name.loc['Sadık Yüksek Harcayanlar', 'customer_share_pct'], 1)}</b>'sı, "
            f"ama toplam harcamanın <b>%{tr(by_name.loc['Sadık Yüksek Harcayanlar', 'revenue_share_pct'], 1)}</b>'unu yapıyor. "
            f"💤 Uzun Süredir Pasif segmenti ise müşterilerin %{tr(by_name.loc['Uzun Süredir Pasif', 'customer_share_pct'], 1)}'i "
            f"olmasına rağmen harcamanın yalnızca %{tr(by_name.loc['Uzun Süredir Pasif', 'revenue_share_pct'], 1)}'ini yapıyor.")

    section("Segment haritası", "3.000 müşterilik rastgele örneklem. Her nokta bir müşteri, büyük noktalar segment merkezleri.")
    centers = pd.DataFrame([{"segment_name": n, **v} for n, v in config["kmeans"]["cluster_centers_original"].items()])
    pts = alt.Chart(sample).mark_circle(size=22, opacity=0.45).encode(
        x=alt.X("recency_days:Q", title="Son alışverişten bu yana geçen gün"),
        y=alt.Y("monetary:Q", title="Toplam harcama"),
        color=alt.Color("segment_name:N", scale=seg_scale, title=None, legend=alt.Legend(orient="bottom")),
        tooltip=["segment_name", "recency_days", "frequency", "monetary"])
    ctr = alt.Chart(centers).mark_circle(size=900, opacity=1, stroke="white", strokeWidth=3).encode(
        x="recency_days:Q", y="monetary:Q", color=alt.Color("segment_name:N", scale=seg_scale, legend=None),
        tooltip=["segment_name", "recency_days", "frequency", "monetary"])
    st.altair_chart((pts + ctr).properties(height=420), width="stretch")

    section("Segmentlerin kategori tercihleri", "Segmentlerin harcamasının ürün kategorilerine dağılımı.")
    st.altair_chart(
        alt.Chart(category).mark_bar().encode(
            y=alt.Y("segment_name:N", sort=SEGMENT_ORDER, title=None, axis=alt.Axis(labelLimit=220)),
            x=alt.X("category_share_in_segment_pct:Q", stack="normalize", title="Segment harcamasındaki pay",
                    axis=alt.Axis(format="%")),
            color=alt.Color("kategori:N", title="Kategori",
                            scale=alt.Scale(range=["#6366F1", "#14B8A6", "#F59E0B", "#EC4899"])),
            tooltip=["segment_name", "kategori", "category_share_in_segment_pct", "total_amount"],
        ).properties(height=220),
        width="stretch",
    )
    st.caption("Kategori dağılımı segmentler arasında çok benzer: segmentler ne aldığına değil, "
               "ne sıklıkta ve ne kadar harcadığına göre ayrışıyor.")
