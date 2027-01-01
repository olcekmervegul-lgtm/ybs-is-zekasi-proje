-- İş kuralı: İade oranı (return_rate) bir orandır, 0 ile 1 arasında olmalı.

select customer_id, return_rate
from {{ ref('ml_customer_features') }}
where return_rate < 0 or return_rate > 1
