import os
import math
import openpyxl

# ============ НАСТРОЙКИ ============
INPUT_FILE = "Рабочая ведомость - Гуманитарные науки в цифровую эпоху.xlsx"
SHEET_NAME = "1 группа"
OUTPUT_DIR = "гумнауки2"

ROUND_MODE = "up"          # "up" — в пользу студента, "math" — обычное округление

PROJECT_COL = 18           # колонка R (1-based)

# ============ ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ============

def to_float(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", ".")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None

def max_score(values):
    nums = [v for v in values if v is not None]
    return max(nums) if nums else None

def round_student(x):
    if x is None:
        return None
    if ROUND_MODE == "up":
        return math.ceil(x - 1e-9)
    return round(x)

def fmt(v):
    # Отсутствующая оценка = 0, а не прочерк
    return f"{0 if v is None else v:g}"

# ============ ЧТЕНИЕ EXCEL ============

wb = openpyxl.load_workbook(INPUT_FILE, data_only=True)
ws = wb[SHEET_NAME]

# 1) Строка заголовка с "ФИО"
header_row = None
for r in range(1, ws.max_row + 1):
    if ws.cell(row=r, column=2).value and "ФИО" in str(ws.cell(row=r, column=2).value).upper():
        header_row = r
        break
if header_row is None:
    raise RuntimeError("Не найдена строка заголовка с 'ФИО' в колонке B")

# 2) Строка с датами — ищем "блиц"/"статья"/"семинар" между заголовком и данными
dates_row = None
for r in range(header_row + 1, ws.max_row + 1):
    row_text = " ".join(str(ws.cell(row=r, column=c).value or "")
                        for c in range(1, ws.max_column + 1)).lower()
    if "блиц" in row_text or "статья" in row_text or "семинар" in row_text:
        dates_row = r
        break
if dates_row is None:
    raise RuntimeError("Не найдена строка с датами (блиц/статья/семинар)")

# 3) Раскладываем колонки по ключевым словам (1-based!)
COLS_SEMINAR, COLS_ARTICLE, COLS_BLITZ = [], [], []
for c in range(1, ws.max_column + 1):
    h = str(ws.cell(row=dates_row, column=c).value or "").lower()
    if "семинар" in h:
        COLS_SEMINAR.append(c)
    elif "статья" in h:
        COLS_ARTICLE.append(c)
    elif "блиц" in h:
        COLS_BLITZ.append(c)

print("Колонки семинаров:", COLS_SEMINAR)
print("Колонки статей:  ", COLS_ARTICLE)
print("Колонки блицев:  ", COLS_BLITZ)
print("Колонка проекта: ", PROJECT_COL)

# 4) Первая строка с данными (номер п/п + ФИО)
data_start = None
for r in range(dates_row + 1, ws.max_row + 1):
    a_val = ws.cell(row=r, column=1).value
    b_val = ws.cell(row=r, column=2).value
    if a_val is not None and b_val is not None:
        try:
            float(str(a_val).replace(",", "."))
            data_start = r
            break
        except ValueError:
            continue
if data_start is None:
    raise RuntimeError("Не найдена первая строка с данными студентов")

# 5) Собираем студентов
students = []
for r in range(data_start, ws.max_row + 1):
    num = ws.cell(row=r, column=1).value
    fio = ws.cell(row=r, column=2).value
    email = ws.cell(row=r, column=3).value
    if fio is None or str(fio).strip() == "":
        if num is None:
            break
        continue
    try:
        float(str(num).replace(",", "."))
    except (ValueError, TypeError):
        continue
    students.append({
        "row": r,
        "fio": str(fio).strip(),
        "email": str(email).strip() if email else "",
    })

# ============ РАСЧЁТ И ЗАПИСЬ ============

os.makedirs(OUTPUT_DIR, exist_ok=True)

def safe_filename(name):
    """Убирает недопустимые символы из имени файла."""
    bad = '<>:"/\\|?*'
    for ch in bad:
        name = name.replace(ch, "_")
    return name.strip()

summary_lines = []

for st in students:
    r = st["row"]
    fio = st["fio"]

    seminar = max_score([to_float(ws.cell(row=r, column=c).value) for c in COLS_SEMINAR])
    article = max_score([to_float(ws.cell(row=r, column=c).value) for c in COLS_ARTICLE])
    blitz   = max_score([to_float(ws.cell(row=r, column=c).value) for c in COLS_BLITZ])
    project = to_float(ws.cell(row=r, column=PROJECT_COL).value)

    s = seminar if seminar is not None else 0.0
    a = article if article is not None else 0.0
    b = blitz   if blitz   is not None else 0.0
    p = project if project is not None else 0.0

    forecast_raw = min(s * 0.2 + a * 0.2 + b * 0.2 + p * 0.4, 10.0)
    forecast = round_student(forecast_raw)

    surname = fio.split()[0] if fio.split() else fio
    filename = "".join(ch for ch in surname if ch not in '<>:"/\\|?*').strip() + ".txt"
    filepath = os.path.join(OUTPUT_DIR, filename)
    if os.path.exists(filepath):
        parts = fio.split()
        if len(parts) >= 2:
            filename = f"{parts[0]}_{parts[1][0]}.txt"
            filepath = os.path.join(OUTPUT_DIR, filename)

    text = [
        "Текущие оценки по элементам контроля (без коэффициентов):",
        f"  • Активность на семинарах: {fmt(seminar)}",
        f"  • Презентация с разбором кейса (статья): {fmt(article)}",
        f"  • Устный блиц-опрос: {fmt(blitz)}",
        f"  • Проект: {fmt(project)}",
        "",
        "Итоговая оценка:",
        "  Формула: семинары×0,2 + статья×0,2 + блиц×0,2 + проект×0,4",
        f"  Расчёт: {fmt(s)}×0,2 + {fmt(a)}×0,2 + {fmt(b)}×0,2 + {fmt(p)}×0,4 = {forecast_raw:.2f}",
        f"  Итог: {forecast}",
        "",
        "Не забудьте прислать презентацию, с которой вы представляли проект.",
    ]
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(line for line in text if line is not None))

    summary_lines.append(f"{fio}")

# Сводка в консоль
print(f"Обработано студентов: {len(students)}")
print(f"Файлы сохранены в папку: {os.path.abspath(OUTPUT_DIR)}")
print("-" * 60)
for line in summary_lines:
    print(line)
