{{ config(materialized='table') }}

-- Segment düzeyinde özet tablo (dashboard'daki segment sayfası için)
-- Her satır = bir segment

with segments as (
    select * from {{ ref('customer_segments') }}
),

features as (
    select * from {{ ref('ml_customer_features') }}
),

customers as (
    select customer_id, is_churn from {{ ref('dim_customers') }}
),

joined as (
    select
        s.segment_id,
        s.segment_name,
        f.recency_days,
        f.frequency,
        f.monetary,
        f.avg_basket,
        f.return_rate,
        c.is_churn
    from segments s
    join features f on s.customer_id = f.customer_id
    join customers c on s.customer_id = c.customer_id
)

select
    segment_id,
    segment_name,
    count(*)                                              as customer_count,
    round(count(*) * 100.0 / sum(count(*)) over (), 1)    as customer_share_pct,
    round(avg(recency_days), 1)                           as avg_recency_days,
    round(avg(frequency), 2)                              as avg_frequency,
    round(avg(monetary), 2)                               as avg_monetary,
    round(sum(monetary), 2)                               as total_monetary,
    round(sum(monetary) * 100.0 / sum(sum(monetary)) over (), 1) as revenue_share_pct,
    round(avg(avg_basket), 2)                             as avg_basket,
    round(avg(return_rate), 3)                            as avg_return_rate,
    round(avg(is_churn) * 100, 1)                         as churn_rate_pct
from joined
group by segment_id, segment_name
order by avg_monetary desc
