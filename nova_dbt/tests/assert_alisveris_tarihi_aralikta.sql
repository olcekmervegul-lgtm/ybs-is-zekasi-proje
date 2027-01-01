-- İş kuralı: Alışveriş tarihleri veri setinin kapsadığı dönemde olmalı
-- (1 Ocak 2020 – 15 Eylül 2023) ve son alışverişten geçen gün negatif olamaz.

select 'fct_customer_churn' as tablo, purchase_id as kayit, cast(purchase_date as varchar) as deger
from {{ ref('fct_customer_churn') }}
where purchase_date < date '2020-01-01'
   or purchase_date > date '2023-09-15'
   or purchase_date is null

union all

select 'ml_customer_features', customer_id, cast(recency_days as varchar)
from {{ ref('ml_customer_features') }}
where recency_days < 0
