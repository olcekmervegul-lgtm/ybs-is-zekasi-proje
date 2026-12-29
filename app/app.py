"""
E-Ticaret Müşteri Segmentasyonu - Streamlit uygulaması
YBS305 İş Zekâsı ve Veri Madenciliği, Dönem Projesi Bölüm 2

Dashboard (Looker Studio) ve segmentasyon modelini tek bir üründe birleştirir.
Çalıştırmak için (repo ana klasöründen):  streamlit run app/app.py
"""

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
SUMMARY_PATH = ROOT / "app" / "data" / "segment_summary.csv"
CATEGORY_PATH = ROOT / "app" / "data" / "segment_category.csv"

LOOKER_REPORT_ID = "6a04596f-32f7-4332-a4a5-c3d2792313ce"
LOOKER_URL = f"https://lookerstudio.google.com/reporting/{LOOKER_REPORT_ID}"
LOOKER_EMBED_URL = f"https://lookerstudio.google.com/embed/reporting/{LOOKER_REPORT_ID}"
REPO_URL = "https://github.com/olcekmervegul-lgtm/ybs-is-zekasi-proje"

# Segmentlerin grafiklerde hep aynı sırada ve aynı renkte görünmesi için
SEGMENT_ORDER = [
    "Sadık Yüksek Harcayanlar",
    "Düzenli Orta Segment",
    "Düşük Harcamalı Müşteriler",
    "Uzun Süredir Pasif",
]
SEGMENT_COLORS = ["#2a9d8f", "#457b9d", "#e9c46a", "#e76f51"]
CATEGORY_TR = {"Books": "Kitap", "Clothing": "Giyim", "Electronics": "Elektronik", "Home": "Ev"}

st.set_page_config(page_title="Müşteri Segmentasyonu", page_icon="🛍️", layout="wide")


# ---------------------------------------------------------------------------
# Model ve verileri yükleme (bir kez yüklenir, sonra önbellekten gelir)
# ---------------------------------------------------------------------------
@st.cache_resource
def load_model():
    return joblib.load(MODEL_PATH)


@st.cache_data
def load_data():
    summary = pd.read_csv(SUMMARY_PATH)
    category = pd.read_csv(CATEGORY_PATH)
    category["kategori"] = category["product_category"].map(CATEGORY_TR)
    return summary, category


def tr_number(value, decimals=0):
    """Sayıyı Türkçe biçimde yazar: 1.234.567,89"""
    text = f"{value:,.{decimals}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


model_bundle = load_model()
pipeline = model_bundle["pipeline"]
FEATURES = model_bundle["features"]                      # recency_days, frequency, monetary
SEGMENT_NAMES = model_bundle["segment_names"]            # {küme numarası: segment adı}
SEGMENT_ACTIONS = model_bundle["segment_actions"]        # {segment adı: önerilen aksiyon}
summary, category = load_data()
summary_by_name = summary.set_index("segment_name")

segment_color_scale = alt.Scale(domain=SEGMENT_ORDER, range=SEGMENT_COLORS)

# ---------------------------------------------------------------------------
# Kenar çubuğu
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Proje hakkında")
    st.write(
        "Bu uygulama, e-ticaret müşterilerini satın alma davranışlarına göre "
        "dört segmente ayıran modeli ve proje dashboard'unu bir araya getirir."
    )
    st.markdown(
        "**Veri hattı:** Ham CSV → DuckDB → dbt → Looker Studio + K-Means modeli → Streamlit"
    )
    st.markdown(
        "**Model:** RFM özellikleri (recency, frequency, monetary) ile K-Means, k = 4. "
        "Gaussian Mixture ve Agglomerative ile karşılaştırıldı; üç metrikte de en iyi sonuç K-Means'te."
    )
    st.link_button("GitHub reposu", REPO_URL)
    st.link_button("Model kartı", f"{REPO_URL}/blob/main/MODEL_CARD.md")
    st.caption(
        "Veri sentetiktir (Kaggle, Faker ile üretilmiş). Uygulama kişisel veri istemez ve saklamaz."
    )
    st.caption("YBS305 İş Zekâsı ve Veri Madenciliği · Dönem Projesi")

# ---------------------------------------------------------------------------
# Başlık
# ---------------------------------------------------------------------------
st.title("🛍️ E-Ticaret Müşteri Segmentasyonu")
st.write(
    "Müşterileri **son alışveriş zamanı**, **alışveriş sıklığı** ve **toplam harcama** "
    "bilgilerine göre dört segmente ayırıyor ve her segment için bir pazarlama aksiyonu öneriyoruz."
)

tab_dashboard, tab_predict, tab_profiles = st.tabs(
    ["📊 Dashboard", "🎯 Segment Tahmini", "👥 Segment Profilleri"]
)

# ---------------------------------------------------------------------------
# Sekme 1: Dashboard
# ---------------------------------------------------------------------------
with tab_dashboard:
    total_customers = int(summary["customer_count"].sum())
    total_revenue = summary["total_monetary"].sum()
    total_purchases = int(category["purchase_count"].sum())
    churn_rate = (summary["churn_rate_pct"] * summary["customer_count"]).sum() / total_customers

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Müşteri", tr_number(total_customers), border=True)
    c2.metric("Alışveriş", tr_number(total_purchases), border=True)
    c3.metric("Toplam harcama", tr_number(total_revenue), border=True)
    c4.metric("Ortalama sepet", tr_number(total_revenue / total_purchases, 2), border=True)

    c5, c6, c7, c8 = st.columns(4)
    best = summary_by_name.loc["Sadık Yüksek Harcayanlar"]
    passive = summary_by_name.loc["Uzun Süredir Pasif"]
    c5.metric("Churn oranı", f"%{tr_number(churn_rate, 1)}", border=True,
              help="Churn oranı her segmentte yaklaşık %20; bu yüzden model churn yerine segmentasyon yapar.")
    c6.metric("Segment sayısı", "4", border=True)
    c7.metric("Sadık müşterilerin gelir payı", f"%{tr_number(best['revenue_share_pct'], 1)}", border=True,
              help=f"Müşterilerin %{tr_number(best['customer_share_pct'], 1)}'i")
    c8.metric("Uzun süredir pasif müşteri", tr_number(passive["customer_count"]), border=True,
              help=f"Ortalama {tr_number(passive['avg_recency_days'])} gündür alışveriş yapmamış")

    st.subheader("Looker Studio raporu")
    st.caption(
        "Raporun dört sayfası var: Müşteri ve Churn Analizi, Enflasyon Etkisi, "
        "Satın Alma Davranışı ve Müşteri Segmentleri. Sayfalar arasında raporun alt kısmından geçebilirsiniz."
    )
    st.iframe(LOOKER_EMBED_URL, height=720)
    st.link_button("Rapor görünmüyorsa yeni sekmede açın ↗", LOOKER_URL)

# ---------------------------------------------------------------------------
# Sekme 2: Segment tahmini
# ---------------------------------------------------------------------------
with tab_predict:
    st.subheader("Bir müşterinin segmentini tahmin edin")
    st.write("Müşterinin üç bilgisini girin; model müşteriyi bir segmente atar ve aksiyon önerir.")

    col_in1, col_in2, col_in3 = st.columns(3)
    recency = col_in1.number_input(
        "Son alışverişten bu yana geçen gün", min_value=0, max_value=1500, value=60, step=10,
        help="Veri setinde 0 ile yaklaşık 1.350 gün arasında.",
    )
    frequency = col_in2.number_input(
        "Toplam alışveriş sayısı", min_value=1, max_value=30, value=5, step=1,
        help="Veri setinde 1 ile 20 arasında, ortalama yaklaşık 5.",
    )
    monetary = col_in3.number_input(
        "Toplam harcama", min_value=0, max_value=100_000, value=12_000, step=500,
        help="Veri setinde ortalama yaklaşık 13.700.",
    )

    if st.button("Segmenti tahmin et", type="primary"):
        customer = pd.DataFrame([{"recency_days": recency, "frequency": frequency, "monetary": monetary}])
        cluster = int(pipeline.predict(customer[FEATURES])[0])
        segment = SEGMENT_NAMES[cluster]
        seg = summary_by_name.loc[segment]

        st.success(f"### {segment}")
        st.markdown(f"**Önerilen aksiyon:** {SEGMENT_ACTIONS[segment]}")

        st.markdown("**Bu müşteri, segmentinin ortalamasıyla karşılaştırıldığında:**")
        k1, k2, k3 = st.columns(3)
        k1.metric("Son alışverişten bu yana (gün)", tr_number(recency),
                  delta=f"{tr_number(recency - seg['avg_recency_days'])} gün", delta_color="inverse",
                  help=f"Segment ortalaması: {tr_number(seg['avg_recency_days'])} gün")
        k2.metric("Alışveriş sayısı", tr_number(frequency),
                  delta=tr_number(frequency - seg["avg_frequency"], 1),
                  help=f"Segment ortalaması: {tr_number(seg['avg_frequency'], 1)}")
        k3.metric("Toplam harcama", tr_number(monetary),
                  delta=tr_number(monetary - seg["avg_monetary"]),
                  help=f"Segment ortalaması: {tr_number(seg['avg_monetary'])}")
        st.caption(
            f"Bu segmentte {tr_number(seg['customer_count'])} müşteri var "
            f"(tüm müşterilerin %{tr_number(seg['customer_share_pct'], 1)}'i)."
        )

    st.info(
        "Model yalnızca bu üç davranış bilgisini kullanır; isim, yaş veya cinsiyet istemez. "
        "Segmentler pazarlama önerisi içindir, bir müşteri hakkında tek başına olumsuz karar vermek için kullanılmamalıdır.",
        icon="ℹ️",
    )

# ---------------------------------------------------------------------------
# Sekme 3: Segment profilleri
# ---------------------------------------------------------------------------
with tab_profiles:
    st.subheader("Dört segment ve önerilen aksiyonlar")

    cols = st.columns(4)
    for col, name, color in zip(cols, SEGMENT_ORDER, SEGMENT_COLORS):
        row = summary_by_name.loc[name]
        with col.container(border=True):
            st.markdown(f"<h4 style='color:{color};margin-bottom:0'>{name}</h4>", unsafe_allow_html=True)
            st.markdown(
                f"**{tr_number(row['customer_count'])}** müşteri · %{tr_number(row['customer_share_pct'], 1)}  \n"
                f"Gelir payı: **%{tr_number(row['revenue_share_pct'], 1)}**"
            )
            st.caption(SEGMENT_ACTIONS[name])

    chart_df = summary.copy()
    left, right = st.columns(2)
    with left:
        st.markdown("**Müşteri payı ve gelir payı (%)**")
        share = chart_df.melt(
            id_vars="segment_name", value_vars=["customer_share_pct", "revenue_share_pct"],
            var_name="ölçü", value_name="yüzde",
        )
        share["ölçü"] = share["ölçü"].map({"customer_share_pct": "Müşteri payı", "revenue_share_pct": "Gelir payı"})
        st.altair_chart(
            alt.Chart(share).mark_bar().encode(
                y=alt.Y("segment_name:N", sort=SEGMENT_ORDER, title=None, axis=alt.Axis(labelLimit=220)),
                x=alt.X("yüzde:Q", title="%"),
                yOffset="ölçü:N",
                color=alt.Color("ölçü:N", title=None, scale=alt.Scale(range=["#8ecae6", "#023047"])),
                tooltip=["segment_name", "ölçü", "yüzde"],
            ).properties(height=280),
            width="stretch",
        )
    with right:
        st.markdown("**Ortalama son alışverişten bu yana geçen gün**")
        st.altair_chart(
            alt.Chart(chart_df).mark_bar().encode(
                y=alt.Y("segment_name:N", sort=SEGMENT_ORDER, title=None, axis=alt.Axis(labelLimit=220)),
                x=alt.X("avg_recency_days:Q", title="gün"),
                color=alt.Color("segment_name:N", scale=segment_color_scale, legend=None),
                tooltip=["segment_name", "avg_recency_days"],
            ).properties(height=280),
            width="stretch",
        )

    st.markdown("**Segmentlerin harcamasının kategorilere dağılımı (%)**")
    st.altair_chart(
        alt.Chart(category).mark_bar().encode(
            y=alt.Y("segment_name:N", sort=SEGMENT_ORDER, title=None, axis=alt.Axis(labelLimit=220)),
            x=alt.X("category_share_in_segment_pct:Q", stack="normalize", title="Segment harcamasındaki pay",
                    axis=alt.Axis(format="%")),
            color=alt.Color("kategori:N", title="Kategori"),
            tooltip=["segment_name", "kategori", "category_share_in_segment_pct", "total_amount"],
        ).properties(height=240),
        width="stretch",
    )
    st.caption("Kategori dağılımı segmentler arasında çok benzer: segmentler ne aldığına değil, ne sıklıkta ve ne kadar harcadığına göre ayrışıyor.")

    st.markdown("**Segment özet tablosu**")
    table = summary.set_index("segment_name").loc[SEGMENT_ORDER, [
        "customer_count", "customer_share_pct", "avg_recency_days", "avg_frequency",
        "avg_monetary", "revenue_share_pct", "avg_basket", "avg_return_rate", "churn_rate_pct",
    ]]
    table.columns = [
        "Müşteri", "Müşteri payı %", "Ort. recency (gün)", "Ort. alışveriş",
        "Ort. harcama", "Gelir payı %", "Ort. sepet", "Ort. iade oranı", "Churn %",
    ]
    st.dataframe(table, width="stretch")
    st.caption("Kaynak: dbt modelleri fct_segment_summary ve fct_segment_category.")
