{{ config(materialized='table') }}

-- Segmentasyon modeli için müşteri düzeyinde özellik tablosu
-- Her satır = bir müşteri
-- Kişisel veri (isim) ve cinsiyet bilerek kullanılmadı (KVKK ve adalet)

with customers as (
    select * from {{ ref('dim_customers') }}
),

purchases as (
    select * from {{ ref('fct_customer_churn') }}
),

category_shares as (
    -- Müşterinin alışverişlerinin yüzde kaçı hangi kategoride
    select
        customer_id,
        round(avg(case when product_category = 'Books'       then 1 else 0 end), 3) as share_books,
        round(avg(case when product_category = 'Clothing'    then 1 else 0 end), 3) as share_clothing,
        round(avg(case when product_category = 'Electronics' then 1 else 0 end), 3) as share_electronics,
        round(avg(case when product_category = 'Home'        then 1 else 0 end), 3) as share_home
    from purchases
    group by customer_id
)

select
    c.customer_id,
    c.customer_age,
    c.recency_days,
    c.frequency,
    c.monetary,
    round(c.monetary / c.frequency, 2)            as avg_basket,
    round(c.total_returns * 1.0 / c.frequency, 3) as return_rate,
    s.share_books,
    s.share_clothing,
    s.share_electronics,
    s.share_home
from customers c
left join category_shares s
    on c.customer_id = s.customer_id
