# config.py
# SQL Server ulanish sozlamalari

SERVER   = "ZUMRAD2555"                    # o'zingizniki bilan almashtiring
DATABASE = "weather_project"                    # o'zingizniki bilan almashtiring
DRIVER   = "ODBC Driver 17 for SQL Server"

CONN_STR = (
    f"DRIVER={{{DRIVER}}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    "Trusted_Connection=yes;"
)