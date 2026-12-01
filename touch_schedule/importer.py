"""Import the college timetable layout into a JSON-ready weekly schedule."""
import io
import re
from datetime import date, timedelta
from openpyxl import load_workbook

DATE_PATTERN = re.compile(r"(\d{2})\.(\d{2})\.(\d{4})")
DAY_COLUMNS = (5, 10, 15, 20, 25, 30)

def clean(value):
    return str(value).replace("_x000D_", " ").replace("\r", " ").strip() if value is not None else ""

def parse_workbook(raw):
    try:
        book = load_workbook(io.BytesIO(raw), read_only=False, data_only=True)
    except Exception as exc:
        raise ValueError("Файл должен быть формата XLSX. Старые бинарные XLS пересохраните как XLSX.") from exc
    sheet = book["Текущее расписание"] if "Текущее расписание" in book else book.active
    dates = DATE_PATTERN.findall(clean(sheet.cell(2, 1).value))
    if len(dates) < 2:
        raise ValueError("Не найдены даты недели в строке 2.")
    def dt(parts):
        day, month, year = parts
        return date(int(year), int(month), int(day))
    first, last = dt(dates[0]), dt(dates[1])
    if first > last or (last-first).days > 7:
        raise ValueError("Неверный диапазон недели.")
    groups = {}
    group_name = ""
    for row in range(9, sheet.max_row+1, 2):
        name = clean(sheet.cell(row, 1).value)
        pair = clean(sheet.cell(row, 2).value)
        if name and pair == "1":
            group_name = name
        if not group_name or not pair.isdigit() or not 1 <= int(pair) <= 12:
            continue
        schedule = groups.setdefault(group_name, {})
        for day, col in enumerate(DAY_COLUMNS):
            if first+timedelta(days=day) > last:
                continue
            subjects = [clean(sheet.cell(row,col+i).value) for i in (0,2)]
            rooms = [clean(sheet.cell(row,col+i).value) for i in (1,3)]
            teachers = [clean(sheet.cell(row+1,col+i).value) for i in (0,2)]
            if not any(subjects):
                continue
            if all(subjects):
                parts = [
                    {"part":i+1,"subject":subjects[i],"room":rooms[i],"teacher":teachers[i]}
                    for i in (0,1)
                ]
            else:
                i=0 if subjects[0] else 1
                parts=[{"part":0,"subject":subjects[i],"room":rooms[1] or rooms[0],"teacher":teachers[i]}]
            schedule.setdefault(str(day),[]).append({
                "number":int(pair), "time":clean(sheet.cell(row,3).value), "slots":parts
            })
    if not groups:
        raise ValueError("Не найдены группы и занятия. Проверьте структуру Excel.")
    return {"start":first.isoformat(),"end":last.isoformat(),"groups":groups}
