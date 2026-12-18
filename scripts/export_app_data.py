"""
Streamlit uygulamasının kullandığı küçük veri dosyalarını dbt tablolarından üretir.

Uygulama Streamlit Cloud'da çalıştığı için DuckDB veritabanına (nova.duckdb) erişemez.
Bu yüzden dashboard sekmesindeki göstergeler ve segment grafikleri için gereken iki dbt
tablosu CSV olarak app/data/ klasörüne kaydedilir.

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
con.close()
