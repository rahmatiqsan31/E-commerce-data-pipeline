{{ config(materialized='table') }}

select
    oi.order_id,
    oi.order_item_id,
    oi.product_id,
    oi.seller_id,
    o.customer_id,
    o.order_status,
    cast(o.purchased_at as date) as purchase_date,
    o.purchased_at,
    o.delivered_at,
    o.estimated_delivery_at,
    oi.price,
    oi.freight_value,
    oi.price + oi.freight_value as total_item_value,
    coalesce(o.delivered_at > o.estimated_delivery_at, false) as is_late
from {{ ref('stg_order_items') }} oi
join {{ ref('stg_orders') }} o
    on oi.order_id = o.order_id
