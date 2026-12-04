SET NOCOUNT ON;

-- Biznes qoidalari: transform_to_clean.py dagi bilan BIR XIL bo'lsin
DECLARE @hot_threshold  FLOAT = 30.0;   -- is_hot_day: temp_max >= 30
DECLARE @rain_threshold FLOAT = 1.0;    -- is_rainy: precipitation >= 1 mm

WITH raw_valid AS (   -- raw'dan "tozalash qoidalari" qo'llangan holat
    SELECT DISTINCT city, forecast_date,
           temp_max AS t_max,
           temp_min AS t_min,
           ISNULL(precipitation, 0) AS precip
    FROM dbo.raw_weather_data
    WHERE temp_max IS NOT NULL
      AND temp_min IS NOT NULL
)

-- ========== 1-QISM: KPI'lar (computed vs expected) ==========

-- total_days
SELECT 'total_days' AS kpi_name, 'computed' AS source,
       CAST(COUNT(*) AS FLOAT) AS value FROM dbo.clean_weather_data
UNION ALL
SELECT 'total_days', 'expected', CAST(COUNT(*) AS FLOAT) FROM raw_valid

-- avg_temp
UNION ALL
SELECT 'avg_temp', 'computed', CAST(AVG(temp_avg) AS FLOAT) FROM dbo.clean_weather_data
UNION ALL
SELECT 'avg_temp', 'expected', CAST(AVG((t_max + t_min) / 2.0) AS FLOAT) FROM raw_valid

-- max_temp
UNION ALL
SELECT 'max_temp', 'computed', CAST(MAX(temp_max) AS FLOAT) FROM dbo.clean_weather_data
UNION ALL
SELECT 'max_temp', 'expected', CAST(MAX(t_max) AS FLOAT) FROM raw_valid

-- hot_days
UNION ALL
SELECT 'hot_days', 'computed', CAST(SUM(CAST(is_hot_day AS INT)) AS FLOAT)
FROM dbo.clean_weather_data
UNION ALL
SELECT 'hot_days', 'expected',
       CAST(SUM(CASE WHEN t_max >= @hot_threshold THEN 1 ELSE 0 END) AS FLOAT)
FROM raw_valid

-- rainy_days
UNION ALL
SELECT 'rainy_days', 'computed', CAST(SUM(CAST(is_rainy AS INT)) AS FLOAT)
FROM dbo.clean_weather_data
UNION ALL
SELECT 'rainy_days', 'expected',
       CAST(SUM(CASE WHEN precip >= @rain_threshold THEN 1 ELSE 0 END) AS FLOAT)
FROM raw_valid

-- total_precipitation
UNION ALL
SELECT 'total_precipitation', 'computed', CAST(SUM(precipitation) AS FLOAT)
FROM dbo.clean_weather_data
UNION ALL
SELECT 'total_precipitation', 'expected', CAST(SUM(precip) AS FLOAT) FROM raw_valid

-- ========== 2-QISM: Data integrity (computed = xatolar soni, expected = 0) ==========

-- temp_avg formulasi: (max + min) / 2
UNION ALL
SELECT 'temp_avg_errors', 'computed', CAST(COUNT(*) AS FLOAT)
FROM dbo.clean_weather_data
WHERE ABS(temp_avg - (temp_max + temp_min) / 2.0) > 0.01
UNION ALL SELECT 'temp_avg_errors', 'expected', 0

-- temp_range formulasi: max - min
UNION ALL
SELECT 'temp_range_errors', 'computed', CAST(COUNT(*) AS FLOAT)
FROM dbo.clean_weather_data
WHERE ABS(temp_range - (temp_max - temp_min)) > 0.01
UNION ALL SELECT 'temp_range_errors', 'expected', 0

-- is_hot_day flagi temp_max ga mos kelishi
UNION ALL
SELECT 'hot_flag_errors', 'computed', CAST(COUNT(*) AS FLOAT)
FROM dbo.clean_weather_data
WHERE CAST(is_hot_day AS INT) <> CASE WHEN temp_max >= @hot_threshold THEN 1 ELSE 0 END
UNION ALL SELECT 'hot_flag_errors', 'expected', 0

-- is_rainy flagi precipitation ga mos kelishi
UNION ALL
SELECT 'rain_flag_errors', 'computed', CAST(COUNT(*) AS FLOAT)
FROM dbo.clean_weather_data
WHERE CAST(is_rainy AS INT) <> CASE WHEN precipitation >= @rain_threshold THEN 1 ELSE 0 END
UNION ALL SELECT 'rain_flag_errors', 'expected', 0

-- Kalit ustunlarda NULL yo'qligi
UNION ALL
SELECT 'null_key_columns', 'computed', CAST(COUNT(*) AS FLOAT)
FROM dbo.clean_weather_data
WHERE city IS NULL OR forecast_date IS NULL OR temp_max IS NULL OR temp_min IS NULL
   OR temp_avg IS NULL OR temp_range IS NULL OR precipitation IS NULL
   OR is_hot_day IS NULL OR is_rainy IS NULL
UNION ALL SELECT 'null_key_columns', 'expected', 0

-- (city, forecast_date) takrorlanmasligi
UNION ALL
SELECT 'duplicate_city_date', 'computed', CAST(COUNT(*) AS FLOAT)
FROM (SELECT city, forecast_date FROM dbo.clean_weather_data
      GROUP BY city, forecast_date HAVING COUNT(*) > 1) d
UNION ALL SELECT 'duplicate_city_date', 'expected', 0;