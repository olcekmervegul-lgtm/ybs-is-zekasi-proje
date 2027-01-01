-- İş kuralı: Tabloda yer alan her müşteri en az 1 alışveriş yapmış olmalı (frequency >= 1).

select customer_id, frequency
from {{ ref('ml_customer_features') }}
where frequency < 1 or frequency is null
