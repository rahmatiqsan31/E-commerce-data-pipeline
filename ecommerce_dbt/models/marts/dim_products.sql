{{ config(materialized='table') }}

select
    p.product_id,
    p.category_name,
    t.category_name_english,
    p.weight_g,
    p.length_cm,
    p.height_cm,
    p.width_cm
from {{ ref('stg_products') }} p
left join {{ ref('stg_product_category_translation') }} t
    on p.category_name = t.product_category_name
