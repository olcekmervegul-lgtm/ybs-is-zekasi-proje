-- İş kuralı: Harcama tutarı negatif olamaz.
-- Bu sorgu kuralı bozan satırları döndürür; test, sonuç boşsa geçer.

select 'fct_customer_churn' as tablo, purchase_id as kayit, total_purchase_amount as deger
from {{ ref('fct_customer_churn') }}
where total_purchase_amount < 0

union all

select 'ml_customer_features', customer_id, monetary
from {{ ref('ml_customer_features') }}
where monetary < 0
