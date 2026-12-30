from datetime import datetime, timedelta
from math import ceil
from zoneinfo import ZoneInfo

MONTHS = [
    "Fima ☀️",
    "Sexa ☀️",
    "Sjasta ☀️",
    "Ochaust 🍂",
    "Nohaust 🍂",
    "Decaust 🍂",
    "Ellehiems ❄️",
    "Tólhiems ❄️",
    "Einhiems ❄️",
    "Duvár 🌻",
    "Trévár 🌻",
    "Quavár 🌻",
]
# jakarta_time = datetime.now(ZoneInfo("Asia/Jakarta"))
jakarta_time = datetime(2026, 12, 30, tzinfo=ZoneInfo("Asia/Jakarta"))
# print(jakarta_time)  
def get_session_code(current_time: datetime) -> str:
    date_diff = current_time - datetime(2027, 1, 2, tzinfo=ZoneInfo("Asia/Jakarta"))
    week = ceil(date_diff.days / 7)
    day = date_diff.days
    return f"{week:02}.{day:02}"
def get_month_index(current_time: datetime) -> str:
    date_diff = current_time - datetime(2027, 1, 2, tzinfo=ZoneInfo("Asia/Jakarta"))
    # Each week of 7 real days covers two months: days 1-4 are the first, days 5-7 the second
    week, day_of_week = divmod(date_diff.days - 1, 7)
    month_index = (3 + 2 * week + (day_of_week >= 4)) % 12
    
    return month_index

def get_date(current_time: datetime) -> str:
    date_diff = current_time - datetime(2027, 1, 2, tzinfo=ZoneInfo("Asia/Jakarta"))
    day = date_diff.days
    month_index = get_month_index(current_time)
    month_name = MONTHS[month_index]
    datestring = ""
    match day % 7:
        case 1:
            datestring = f"1-8 {month_name}"
        case 2:
            datestring = f"9-16 {month_name}"
        case 3:
            datestring = f"17-24 {month_name}"
        case 4:
            datestring = f"25 {MONTHS[month_index]} - 4 {MONTHS[(month_index + 1) % 12]}"
        case 5:
            datestring = f"5-12 {month_name}"
        case 6:
            datestring = f"13-20 {month_name}"
        case 0:
            datestring = f"21-28 {month_name}"
    return datestring

print(get_session_code(jakarta_time))
# print(get_month(jakarta_time))
print(get_date(jakarta_time))

