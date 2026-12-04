# %%
import json
import logging
import requests
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# ---------- Log fayl ----------
logging.basicConfig(
    filename="weather_load.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8",
)

# ---------- SQL Server ulanishi ----------
SERVER_NAME = "ZUMRAD2555"   # <- SHU YERGA o'z server nomingizni yozing (oldingi kodingizdagi SERVER= qiymati)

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

# Ulanishni avval tekshirish
try:
    with engine.connect() as conn:
        print("Ulandi:", conn.execute(text("SELECT @@SERVERNAME, DB_NAME()")).fetchone())
except Exception as e:
    logging.error("SQL Server ga ulanib bo'lmadi: %s", e)
    raise SystemExit(f"Ulanish xatosi: {e}")

# ---------- Sozlamalar ----------
CITIES = {
    "Tashkent":  (41.2995, 69.2401),
    "Samarkand": (39.6542, 66.9597),
    "Bukhara":   (39.7747, 64.4286),
    "Namangan":  (40.9983, 71.6726),
    "Andijan":   (40.7821, 72.3442),
    "Nukus":     (42.4531, 59.6103),
}

API_URL = "https://api.open-meteo.com/v1/forecast"
FORECAST_DAYS = 7

# API o'zgaruvchisi -> jadvaldagi ustun
DAILY_MAP = {
    "temperature_2m_max": "temp_max",
    "temperature_2m_min": "temp_min",
    "precipitation_sum":  "precipitation",
    "windspeed_10m_max":  "windspeed_max",
    "weathercode":        "weathercode",
}


def fetch_city(city, lat, lon):
    """Bitta shahar uchun 7 kunlik prognozni qatorlar ro'yxati sifatida qaytaradi."""
    resp = requests.get(
        API_URL,
        params={
            "latitude": lat,
            "longitude": lon,
            "daily": ",".join(DAILY_MAP.keys()),
            "timezone": "auto",
            "forecast_days": FORECAST_DAYS,
        },
        timeout=30,
    )
    resp.raise_for_status()

    data = resp.json()
    if "daily" not in data:
        raise ValueError(f"javobda 'daily' yo'q: {str(data)[:200]}")

    daily = data["daily"]
    missing = [k for k in ["time", *DAILY_MAP] if k not in daily]
    if missing:
        raise ValueError(f"'daily' ichida yo'q kalitlar: {missing}")

    rows = []
    for i, day in enumerate(daily["time"]):
        row = {
            "city": city,
            "latitude": lat,
            "longitude": lon,
            "forecast_date": day,
            "source_system": "open-meteo",
            "raw_json": json.dumps({k: daily[k][i] for k in ["time", *DAILY_MAP]}),
        }
        for api_name, col in DAILY_MAP.items():
            row[col] = daily[api_name][i]
        rows.append(row)
    return rows


# ---------- Hamma shaharlar ----------
all_rows = []
for city, (lat, lon) in CITIES.items():
    try:
        rows = fetch_city(city, lat, lon)
        all_rows.extend(rows)
        logging.info("%s: %d qator olindi", city, len(rows))
        print(f"OK: {city} ({len(rows)} qator)")
    except requests.RequestException as e:
        logging.error("%s: HTTP/ulanish xatosi: %s", city, e)
        print(f"XATO: {city} (log faylga qarang)")
    except (ValueError, KeyError, IndexError) as e:
        logging.error("%s: javob strukturasi xatosi: %s", city, e)
        print(f"XATO: {city} (log faylga qarang)")

expected = len(CITIES) * FORECAST_DAYS
if len(all_rows) != expected:
    logging.warning("Kutilgan %d qator, olingani %d", expected, len(all_rows))

# Hech narsa olinmasa, bazadagi eski ma'lumotni o'chirmaymiz
if not all_rows:
    logging.error("Hech qanday ma'lumot olinmadi, yuklash to'xtatildi")
    raise SystemExit("Ma'lumot yo'q")

df_raw = pd.DataFrame(all_rows)
df_raw["loaded_at"] = pd.Timestamp.now()   # har ishga tushganda yangi vaqt

# ---------- Eskisini o'chirib, yangisini yozish ----------
try:
    with engine.begin() as conn:   # bitta tranzaksiya: xato bo'lsa DELETE ham bekor bo'ladi
        conn.execute(text("DELETE FROM raw_weather_data"))
        df_raw.to_sql("raw_weather_data", conn, if_exists="append", index=False)
    logging.info("raw_weather_data yangilandi: %d qator", len(df_raw))
    print(f"{len(df_raw)} ta qator yozildi (eskilari o'chirildi)")
except Exception as e:
    logging.error("SQL ga yozishda xato: %s", e)
    raise


