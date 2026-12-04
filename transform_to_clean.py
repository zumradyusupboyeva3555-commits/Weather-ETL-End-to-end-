# %%
import logging
import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

logging.basicConfig(
    filename="weather_clean.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8",
)

# ---------- Ulanish ----------
SERVER_NAME = "ZUMRAD2555"  

connection_url = URL.create(
    "mssql+pyodbc",
    query={
        "odbc_connect": (
            "DRIVER=ODBC Driver 17 for SQL Server;"
            f"SERVER=ZUMRAD2555;"
            "DATABASE=weather_project;"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )
    },
)
engine = create_engine(connection_url, fast_executemany=True)

# ---------- 1) Raw dan o'qish ----------
df = pd.read_sql(
    """
    SELECT city, forecast_date, temp_max, temp_min,
           precipitation, windspeed_max, weathercode
    FROM raw_weather_data
    """,
    engine,
)
print("Raw dan o'qildi:", len(df), "qator")
logging.info("Raw dan %d qator o'qildi", len(df))

if df.empty:
    logging.error("raw_weather_data bo'sh, to'xtatildi")
    raise SystemExit("Raw jadval bo'sh. Avval 1_load_raw.py ni ishga tushiring.")

# ---------- 2) Tozalash ----------
for c in ["temp_max", "temp_min", "precipitation", "windspeed_max", "weathercode"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")

df["city"] = df["city"].astype(str).str.strip()
df["forecast_date"] = pd.to_datetime(df["forecast_date"], errors="coerce").dt.date

# sana yoki shahar yo'q qatorlarni tashlash
before = len(df)
df = df.dropna(subset=["city", "forecast_date"])
if len(df) != before:
    logging.warning("%d ta qator city/forecast_date yo'qligi uchun tashlandi", before - len(df))

df = df.drop_duplicates(subset=["city", "forecast_date"], keep="last")

# ---------- 3) Hisoblanadigan ustunlar ----------
df["temp_avg"]   = ((df["temp_max"] + df["temp_min"]) / 2).round(2)
df["temp_range"] = (df["temp_max"] - df["temp_min"]).round(2)

wc = df["weathercode"]
df["weather_category"] = np.select(
    [wc == 0, wc.isin([1, 2, 3]), wc.isin([45, 48]),
     wc.between(51, 67), wc.between(71, 77), wc.between(80, 99)],
    ["Clear", "Partly Cloudy", "Fog", "Rain", "Snow", "Showers/Thunderstorm"],
    default="Other",
)
df.loc[wc.isna(), "weather_category"] = None

t = df["temp_avg"]
df["comfort_level"] = np.select(
    [t < 0, t < 15, t < 25, t <= 32, t > 32],
    ["Very Cold", "Cold", "Comfortable", "Warm", "Hot"],
    default="",
)
df.loc[t.isna(), "comfort_level"] = None

df["is_rainy"]   = (df["precipitation"] > 0).astype("boolean").where(df["precipitation"].notna())
df["is_hot_day"] = (df["temp_avg"] > 32).astype("boolean").where(df["temp_avg"].notna())

df["loaded_at"] = pd.Timestamp.now()   # har ishga tushganda yangi vaqt

cols = ["city", "forecast_date", "temp_max", "temp_min", "temp_avg", "temp_range",
        "precipitation", "windspeed_max", "weather_category",
        "comfort_level", "is_rainy", "is_hot_day", "loaded_at"]
df = df[cols]

# ---------- 4) Eskisini o'chirib, yangisini yozish ----------
try:
    with engine.begin() as conn:   # bitta tranzaksiya: xato bo'lsa DELETE ham bekor bo'ladi
        conn.execute(text("DELETE FROM clean_weather_data"))
        df.to_sql("clean_weather_data", conn, if_exists="append", index=False)
    logging.info("clean_weather_data yangilandi: %d qator", len(df))
    print(f"{len(df)} ta qator yozildi (eskilari o'chirildi)")
except Exception as e:
    logging.error("Clean ga yozishda xato: %s", e)
    raise

# ---------- 5) Tekshiruv ----------
print(pd.read_sql(
    "SELECT TOP 10 * FROM clean_weather_data ORDER BY city, forecast_date", engine
))


