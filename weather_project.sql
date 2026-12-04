

CREATE TABLE raw_weather_data (
    raw_id          INT IDENTITY(1,1) PRIMARY KEY,
    city            NVARCHAR(50)    NOT NULL,
    latitude        DECIMAL(9,6) ,
    longitude       DECIMAL(9,6) ,
    forecast_date   DATE  NOT NULL,
    temp_max        DECIMAL(5,2)    ,
    temp_min        DECIMAL(5,2)    ,
    precipitation   DECIMAL(6,2)    ,
    windspeed_max   DECIMAL(6,2)    ,
    weathercode     SMALLINT        ,
    loaded_at       DATETIME2       NOT NULL DEFAULT SYSDATETIME(),
    source_system   NVARCHAR(50)    ,
    raw_json        NVARCHAR(MAX)   ,
    CONSTRAINT uq_city_date UNIQUE (city, forecast_date),
    CONSTRAINT chk_raw_json CHECK (raw_json IS NULL OR ISJSON(raw_json) = 1)
);
select * from raw_weather_data
select * from clean_weather_data

CREATE TABLE clean_weather_data (
    clean_id          INT IDENTITY(1,1) PRIMARY KEY,
    city              NVARCHAR(50)  NOT NULL,
    forecast_date     DATE          NOT NULL,
    temp_max          DECIMAL(5,2)  ,
    temp_min          DECIMAL(5,2)  ,
    temp_avg          DECIMAL(5,2)  ,
    temp_range        DECIMAL(5,2)  ,
    precipitation     DECIMAL(6,2)  ,
    windspeed_max     DECIMAL(6,2)  ,
    weather_category  NVARCHAR(30)  ,
    comfort_level     NVARCHAR(20)  ,
    is_rainy          BIT           ,
    is_hot_day        BIT           ,
    loaded_at         DATETIME2     NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT uq_clean_city_date UNIQUE (city, forecast_date)
);


