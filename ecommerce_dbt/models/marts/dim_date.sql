{{ config(materialized='table') }}

select
    d::date as date_day,
    extract(year from d)::int as year,
    extract(month from d)::int as month,
    extract(day from d)::int as day,
    to_char(d, 'YYYY-MM') as year_month,
    trim(to_char(d, 'Day')) as day_name,
    extract(isodow from d)::int as day_of_week
from generate_series('2016-01-01'::date, '2018-12-31'::date, interval '1 day') as d
