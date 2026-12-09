"""Выполняет все упражнения лабораторной работы 9 (вариант Б) по порядку."""
import csv
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

from parse_log import LEVELS, TARGET, parse_event, process  # noqa: E402

BALANCE = ("blank", "bad", "skipped", "saved")


def balance(c):
    return c["total"] == sum(c[k] for k in BALANCE)


def read_numbers(name):
    with open(name, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f, delimiter=";"))
    return [int(r[0]) for r in rows[1:]]


def title(text):
    print("\n" + "=" * 60 + "\n" + text + "\n" + "=" * 60)


def main():
    results = {}

    title("Подготовка: генерация журнала")
    subprocess.run([sys.executable, "make_log.py"], check=True)

    title("№ 2. Проверка функции parse_event")
    base = "2026-03-15 08:01:00| warning |W-01| Рост "
    cases = [
        ("строка 2 (уровень с пробелами)", base),
        ("29 февраля 2024", "2024-02-29 08:01:00|WARNING|W-01|Рост"),
        ("29 февраля 2025", "2025-02-29 08:01:00|WARNING|W-01|Рост"),
        ("код W-1", "2026-03-15 08:01:00|WARNING|W-1|Рост"),
    ]
    results["ex2"] = []
    for label, line in cases:
        try:
            out = str(parse_event(line))
        except ValueError as exc:
            out = f"ValueError: {exc}"
        print(f"{label}: {out}")
        results["ex2"].append((label, line, out))

    title("№ 3. Основной запуск")
    counts = process(Path("events.log"))
    print(dict(counts), "баланс:", balance(counts))
    results["ex3"] = dict(counts)
    subprocess.run([sys.executable, "check.py"], check=True)
    control = ROOT / "control"
    control.mkdir(exist_ok=True)
    for name in ("events.csv", "rejects.csv", "parse_log.py"):
        shutil.copy(name, control / name)
    print("Копии сохранены в папке control")

    work = ROOT / "work"
    work.mkdir(exist_ok=True)

    title("№ 4. Настройка фильтра")
    results["ex4"] = []
    variants = [
        ("только ERROR", dict(target={"ERROR"})),
        ("ERROR и W-01", dict(target={"ERROR"}, wells={"W-01"})),
    ]
    for label, kw in variants:
        e, r = str(work / "ex4_events.csv"), str(work / "ex4_rejects.csv")
        c = process(Path("events.log"), events_name=e, rejects_name=r, **kw)
        nums = read_numbers(e)
        print(label, dict(c), "строки:", nums, "баланс:", balance(c))
        results["ex4"].append((label, dict(c), nums))

    title("№ 5. Граничные случаи")
    cases5 = {
        "пустой файл": "",
        "строка из пробелов": "   \n",
        "один ERROR без перевода строки": "2026-03-15 09:00:00|ERROR|W-05|Тест",
    }
    results["ex5"] = []
    for label, text in cases5.items():
        p = work / "edge.log"
        p.write_text(text, encoding="utf-8")
        e, r = str(work / "ex5_events.csv"), str(work / "ex5_rejects.csv")
        c = process(p, events_name=e, rejects_name=r)
        nums = read_numbers(e)
        print(label, dict(c), "записей в CSV:", len(nums), "баланс:", balance(c))
        results["ex5"].append((label, dict(c), nums))

    title("№ 6. Уровень CRITICAL")
    extra = work / "extra.log"
    shutil.copy("events.log", extra)
    with extra.open("a", encoding="utf-8") as f:
        f.write("\n2026-03-15 08:12:00| critical |W-03|Сбой питания\n"
                "2026-03-15 08:13:00|CRITICAL|W-3|Сбой питания")
    n_lines = len(extra.read_text(encoding="utf-8").split("\n"))
    print("Строк в extra.log:", n_lines)
    e, r = str(work / "ex6_events.csv"), str(work / "ex6_rejects.csv")
    c = process(extra, target=TARGET | {"CRITICAL"}, levels=LEVELS | {"CRITICAL"},
                events_name=e, rejects_name=r)
    nums = read_numbers(e)
    rejected = read_numbers(r)
    print(dict(c), "сохранены:", nums, "отклонены:", rejected, "баланс:", balance(c))
    results["ex6"] = dict(counts=dict(c), lines=n_lines, saved=nums, bad=rejected)

    title("№ 7Б. Расход памяти: stream и list")
    import bench
    rows_b = bench.run()
    table_b = bench.summarize(rows_b)
    print("Медианы (copies, mode, непустые, секунды, пик МиБ):")
    for r in table_b:
        print(*r)
    peaks = {(r[0], r[1]): r[4] for r in table_b}
    for copies in (100, 1000, 5000):
        print(f"{copies}: list/stream =", round(peaks[(copies, "list")] / peaks[(copies, "stream")], 1))
    for mode in ("stream", "list"):
        print(mode, "рост 5000/100 =", round(peaks[(5000, mode)] / peaks[(100, mode)], 2))
    results["ex7"] = dict(rows=rows_b, table=table_b)

    title("№ 8Б. Большой журнал repeat.log")
    big = Path("repeat.log")  # после bench.py в нём 5000 копий журнала
    cb = process(big, events_name=str(work / "big_events.csv"),
                 rejects_name=str(work / "big_rejects.csv"))
    print(dict(cb), "баланс:", balance(cb))
    expected = {k: v * 5000 for k, v in dict(counts).items()}
    expected["total"] = 60000
    print("ожидалось:", expected, "совпало:", dict(cb) == expected)
    last = read_numbers(work / "big_events.csv")[-1]
    nonblank = cb["total"] - cb["blank"]
    print("номер последнего сохранённого события:", last)
    print("непустых строк:", nonblank, "| записей в events.csv:", cb["saved"])
    results["ex8"] = dict(counts=dict(cb), expected=expected, last=last, nonblank=nonblank)

    # граница копий без добавленного перевода строки
    joined = work / "joined.log"
    joined.write_text(Path("events.log").read_text(encoding="utf-8") * 2, encoding="utf-8")
    cj = process(joined, events_name=str(work / "j_events.csv"),
                 rejects_name=str(work / "j_rejects.csv"))
    print("две копии без \\n на стыке:", dict(cj))
    results["join"] = dict(cj)
    import json
    (work / "results.json").write_text(json.dumps(results, ensure_ascii=False, default=list), encoding="utf-8")

    title("Готово")
    print("Результаты: events.csv, rejects.csv, папки control и work")
    return results


if __name__ == "__main__":
    main()
