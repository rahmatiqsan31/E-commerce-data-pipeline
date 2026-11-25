select
    geolocation_zip_code_prefix as zip_code_prefix,
    cast(geolocation_lat as double precision) as lat,
    cast(geolocation_lng as double precision) as lng,
    geolocation_city as city,
    geolocation_state as state
from {{ source('raw', 'geolocation') }}
