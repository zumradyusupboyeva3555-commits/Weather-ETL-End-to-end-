# Weather ETL Project

O'zbekistonning 6 ta shahri uchun ob-havo prognozini avtomatik yig'adigan, tozalaydigan, tekshiradigan va Power BI dashboardda ko'rsatadigan ETL loyiha.

## 1. Loyiha maqsadi

Open-Meteo API'dan 7 kunlik ob-havo prognozini olib, SQL Server'da saqlash, tahlilga tayyor holga keltirish va natija sifatini avtomatik tekshirish.

Loyiha quyidagilarni ko'rsatadi:

- API'dan ma'lumot olish (**Extract**)
- Ma'lumotni tozalash va yangi ustunlar hisoblash (**Transform**)
- Natijani SQL Server'ga yuklash (**Load**)
- Hisoblangan natija to'g'riligini mustaqil yo'l bilan tekshirish (**KPI verification**)
- Hammasini bitta buyruq bilan va jadval bo'yicha avtomatik ishga tushirish
- Natijani Power BI dashboardda ko'rsatish

**Shaharlar:** Tashkent, Samarkand, Bukhara, Namangan, Andijan, Nukus (har biri uchun 7 kun, jami 42 qator).

## 2. Ishlatilgan texnologiyalar

| Texnologiya | Nima uchun |
|---|---|
| **Python** | Extract, transform, KPI verification va pipeline boshqaruvi |
| **pandas** | Ma'lumotni tozalash va hisoblash |
| **requests** | Open-Meteo API'ga murojaat |
| **pyodbc** | Python'dan SQL Server'ga ulanish |
| **SQL Server** | `raw_weather_data` va `clean_weather_data` jadvallari |
| **T-SQL** | KPI hisoblash so'rovlari (`kpi_queries.sql`) |
| **Open-Meteo API** | Ob-havo ma'lumoti manbai (bepul, kalit talab qilmaydi) |
| **Power BI** | Dashboard (KPI kartalar, grafiklar, xarita, jadval, slicer) |
| **Windows Task Scheduler** | Pipeline'ni har kuni avtomatik ishga tushirish |
| **logging** | Jarayon yozuvlari (`logs/etl_log.txt`) |

## 3. Loyiha tuzilmasi

```
weather_project/
├── config.py                # SQL Server ulanish sozlamasi
├── logger.py                # Log yozish
├── extract_to_raw.py        # 1-bosqich: API -> raw_weather_data
├── transform_to_clean.py    # 2-bosqich: raw -> clean_weather_data
├── kpi_queries.sql          # KPI hisoblaydigan SQL so'rov
├── kpi_verification.py      # 3-bosqich: PASS/FAIL tekshiruv
├── run_pipeline.py          # Hamma bosqichni ketma-ket ishga tushiradi
├── requirements.txt         # Python kutubxonalari
├── README.md
└── logs/
    ├── etl_log.txt          # Pipeline jarayon logi
    └── kpi_results.csv      # Oxirgi KPI natijalari
```

## 4. Pipeline qanday ishlaydi

```
Open-Meteo API
      |
      v
extract_to_raw.py        -->  SQL: raw_weather_data     (xom ma'lumot)
      |
      v
transform_to_clean.py    -->  SQL: clean_weather_data   (tozalangan, hisoblangan)
      |
      v
kpi_verification.py      -->  logs/kpi_results.csv      (PASS / FAIL)
      |
      v
Power BI dashboard (clean_weather_data dan o'qiydi)
```

Hamma bosqichni `run_pipeline.py` ketma-ket ishga tushiradi. Biror bosqich xato bersa, pipeline to'xtaydi va exit code `1` bilan tugaydi. Bu Task Scheduler muvaffaqiyatsizlikni bilishi uchun kerak.

### 4.1. Extract (`extract_to_raw.py`)

- 6 shahar uchun Open-Meteo'dan 7 kunlik prognozni oladi.
- Ma'lumotni o'zgartirmasdan `raw_weather_data` jadvaliga yozadi.
- Har ishga tushganda eski qatorlar o'chiriladi va yangilari yoziladi, shuning uchun qatorlar takrorlanmaydi.

### 4.2. Transform (`transform_to_clean.py`)

- `raw_weather_data` dan o'qiydi.
- Hisoblaydi: `temp_avg`, `temp_range`, `comfort_level`, `is_rainy`, `is_hot_day`.
- Natijani `clean_weather_data` jadvaliga yozadi (eski qatorlar almashtiriladi).
- Dashboard shu jadvaldan o'qiydi.

### 4.3. KPI verification (`kpi_verification.py`)

Har bir KPI ikki mustaqil yo'l bilan hisoblanadi:

- **computed:** `clean_weather_data` dan (dashboard ko'rsatadigan son)
- **expected:** `raw_weather_data` dan, biznes qoidasi bilan qayta hisoblangan son

Ikkalasi teng bo'lsa **PASS**, aks holda **FAIL**.

| KPI | Tekshiradi |
|---|---|
| `total_days` | Qatorlar soni |
| `avg_temp` | O'rtacha harorat |
| `max_temp` | Eng yuqori harorat |
| `hot_days` | Issiq kunlar soni |
| `rainy_days` | Yomg'irli kunlar soni |
| `total_precipitation` | Yog'ingarchilik yig'indisi |

Qo'shimcha data integrity tekshiruvlari (kutilgan qiymat `0`):

| Tekshiruv | Ma'nosi |
|---|---|
| `temp_avg_errors` | `temp_avg` formulasi to'g'ri hisoblanganmi |
| `temp_range_errors` | `temp_range` formulasi to'g'rimi |
| `hot_flag_errors` | `is_hot_day` flagi `temp_max` ga mosmi |
| `rain_flag_errors` | `is_rainy` flagi `precipitation` ga mosmi |
| `null_key_columns` | Kalit ustunlarda NULL yo'qmi |
| `duplicate_city_date` | `(city, forecast_date)` takrorlanmaganmi |

Natija jadval ko'rinishida konsolga chiqadi va `logs/kpi_results.csv` ga yoziladi. Bitta KPI FAIL bo'lsa, umumiy natija FAIL va exit code `1`.

### 4.4. Orkestratsiya (`run_pipeline.py`)

`STEPS` ro'yxatidagi tartib bo'yicha uchta skriptni ishga tushiradi, har birining chiqishini `logs/etl_log.txt` ga yozadi. Har bir keyingi bosqich faqat oldingisi muvaffaqiyatli tugasa ishga tushadi.

## 5. O'rnatish va ishga tushirish

### Talablar

- Python 3.10+
- SQL Server (va unda `weather_project` bazasi)
- ODBC Driver for SQL Server (17 yoki 18)

### O'rnatish

```bash
python -m venv env
env\Scripts\activate
pip install -r requirements.txt
```

### Sozlash

`config.py` ichida `SERVER`, `DATABASE` va `DRIVER` qiymatlarini o'z muhitingizga moslang.

### Ishga tushirish

Butun pipeline:

```bash
python run_pipeline.py
```

Yoki bosqichma-bosqich:

```bash
python extract_to_raw.py
python transform_to_clean.py
python kpi_verification.py
```

Oxirgi bosqich tugagach natija `logs/etl_log.txt` da ko'rinadi:

```
PIPELINE MUVAFFAQIYATLI TUGADI
```

## 6. Avtomatik ishga tushirish (Windows Task Scheduler)

Har kuni soat 07:00 da ishga tushirish uchun (PowerShell):

```powershell
schtasks /Create /TN "Weather ETL Pipeline" /SC DAILY /ST 07:00 /TR "cmd /c cd /d C:\Users\1\Desktop\python\weather_project && C:\Users\1\Desktop\python\env\Scripts\python.exe run_pipeline.py" /F
```

Qo'lda sinash:

```powershell
schtasks /Run /TN "Weather ETL Pipeline"
```

Natija kodi:

```powershell
schtasks /Query /TN "Weather ETL Pipeline" /V /FO LIST | findstr "Last Result"
```

`Last Result: 0` muvaffaqiyatli tugaganini bildiradi.

Eslatma: Windows Authentication ishlatilgani uchun vazifa foydalanuvchi tizimga kirgan holatda ishlaydi, SQL Server xizmati yoqilgan bo'lishi kerak.

## 7. Dashboard (Power BI)

Power BI `clean_weather_data` jadvaliga ulanadi. Dashboardda:

- KPI kartalar (jami shaharlar, eng issiq kun, oxirgi yangilanish sanasi va boshqalar)
- 7 kunlik harorat trendi (chiziqli grafik)
- Shaharlar bo'yicha o'rtacha harorat (bar chart)
- Batafsil jadval
- O'zbekiston xaritasi (Shape map)
- Slicer'lar

Pipeline SQL'dagi ma'lumotni yangilaydi, dashboardda yangi ma'lumotni ko'rish uchun Power BI'da **Refresh** bosiladi.

## 8. Muammolarni hal qilish

| Muammo | Sabab / yechim |
|---|---|
| `ModuleNotFoundError` | Kutubxona o'rnatilmagan: `pip install <nomi>` |
| `Data source name not found` | `config.py` dagi `DRIVER` nomi noto'g'ri |
| `Login failed` / `Cannot open database` | `SERVER` yoki `DATABASE` xato |
| KPI `FAIL` | Qaysi KPI ekanini `logs/kpi_results.csv` dan ko'ring; transform formulasi yoki flag chegarasini tekshiring |
| Log `BOSHLANDI` da to'xtab turibdi | Normal: bosqich tugaguncha chiqish yozilmaydi (extract ~13 soniya) |
