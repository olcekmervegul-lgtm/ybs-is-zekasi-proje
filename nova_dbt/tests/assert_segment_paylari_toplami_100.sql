-- İş kuralı: Segmentlerin müşteri payları ve gelir payları toplamı %100 olmalı.
-- Ayrıca her segmentte kategori payları toplamı %100 olmalı.
-- Yüzdeler 1 basamağa yuvarlandığı için 0,5 puanlık sapmaya izin verilir.

with segment_toplam as (
    select
        sum(customer_share_pct) as musteri_payi_toplami,
        sum(revenue_share_pct)  as gelir_payi_toplami
    from {{ ref('fct_segment_summary') }}
),

kategori_toplam as (
    select segment_name, sum(category_share_in_segment_pct) as kategori_payi_toplami
    from {{ ref('fct_segment_category') }}
    group by segment_name
)

select 'müşteri payı' as kontrol, null as segment_name, musteri_payi_toplami as toplam
from segment_toplam where abs(musteri_payi_toplami - 100) > 0.5

union all

select 'gelir payı', null, gelir_payi_toplami
from segment_toplam where abs(gelir_payi_toplami - 100) > 0.5

union all

select 'kategori payı', segment_name, kategori_payi_toplami
from kategori_toplam where abs(kategori_payi_toplami - 100) > 0.5
