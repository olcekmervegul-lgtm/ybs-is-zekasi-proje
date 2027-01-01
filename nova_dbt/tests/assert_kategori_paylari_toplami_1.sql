-- İş kuralı: Bir müşterinin dört kategorideki alışveriş payları toplamı 1 olmalı.
-- Paylar 3 basamağa yuvarlandığı için 0,01'lik sapmaya izin verilir.

select
    customer_id,
    share_books + share_clothing + share_electronics + share_home as toplam_pay
from {{ ref('ml_customer_features') }}
where abs(share_books + share_clothing + share_electronics + share_home - 1) > 0.01
