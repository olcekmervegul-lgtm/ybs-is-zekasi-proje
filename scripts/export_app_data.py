"""
Streamlit uygulamasının kullandığı küçük veri dosyalarını dbt tablolarından üretir.

Uygulama Streamlit Cloud'da çalıştığı için DuckDB veritabanına (nova.duckdb) erişemez.
Bu yüzden gereken tablolar CSV olarak app/data/ klasörüne kaydedilir:
- segment_summary.csv   : segment başına özet (dbt: fct_segment_summary)
- segment_category.csv  : segment x kategori kırılımı (dbt: fct_segment_category)
- customer_sample.csv   : segment haritası için 3.000 müşterilik örneklem (RFM + segment)

Çalıştırma (repo ana klasöründen, dbt seed ve dbt run sonrasında):
    python scripts/export_app_data.py
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "app" / "data"
OUT.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(ROOT / "nova.duckdb"), read_only=True)
for table, file_name in [("fct_segment_summary", "segment_summary.csv"),
                         ("fct_segment_category", "segment_category.csv")]:
    df = con.sql(f"select * from {table}").df()
    df.to_csv(OUT / file_name, index=False)
    print(f"{table}: {len(df)} satır -> app/data/{file_name}")

# Segment haritası için örneklem: her segmentten payı oranında, toplam 3.000 müşteri (kimlik bilgisi yok)
sample = con.sql("""
    select f.recency_days, f.frequency, f.monetary, s.segment_name
    from ml_customer_features f
    join customer_segments s using (customer_id)
    using sample 3000 rows (reservoir, 42)
""").df()
sample.to_csv(OUT / "customer_sample.csv", index=False)
print(f"customer_sample: {len(sample)} satır -> app/data/customer_sample.csv")
con.close()
