{{ config(materialized='table') }}

-- Segment x ürün kategorisi kırılımı (dashboard için)
-- Her satır = bir segment ve bir kategori

with segments as (
    select * from {{ ref('customer_segments') }}
),

purchases as (
    select * from {{ ref('fct_customer_churn') }}
)

select
    s.segment_name,
    p.product_category,
    count(*)                                  as purchase_count,
    round(sum(p.total_purchase_amount), 2)    as total_amount,
    round(sum(p.total_purchase_amount) * 100.0
          / sum(sum(p.total_purchase_amount)) over (partition by s.segment_name), 1) as category_share_in_segment_pct
from purchases p
join segments s on p.customer_id = s.customer_id
group by s.segment_name, p.product_category
order by s.segment_name, total_amount desc
