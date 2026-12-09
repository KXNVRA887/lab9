import csv
from collections import Counter
from datetime import datetime
from pathlib import Path

FMT = "%Y-%m-%d %H:%M:%S"
LEVELS = {"INFO", "WARNING", "ERROR"}
TARGET = {"WARNING", "ERROR"}


def parse_event(line: str, levels=LEVELS) -> tuple[str, str, str, str]:
    parts = line.split("|", 3)
    if len(parts) != 4:
        raise ValueError("не хватает полей")
    stamp, level, well, message = (x.strip() for x in parts)
    level = level.upper()
    try:
        dt = datetime.strptime(stamp, FMT)
    except ValueError:
        raise ValueError("неверное время") from None
    if dt.isoformat(sep=" ") != stamp:
        raise ValueError("неверное время")
    if level not in levels:
        raise ValueError("неизвестный уровень")
    digits = well[2:]
    if not (well.startswith("W-") and len(digits) == 2
            and digits.isascii() and digits.isdigit()):
        raise ValueError("неверный код")
    if not message:
        raise ValueError("пустое сообщение")
    return stamp, level, well, message


def process(path: Path, target=TARGET, levels=LEVELS, wells=None,
            events_name="events.csv", rejects_name="rejects.csv") -> Counter:
    """Потоковая обработка журнала.

    target  - уровни, попадающие в отчёт;
    levels  - допустимые уровни при проверке;
    wells   - если задано, в отчёт попадают только эти скважины.
    """
    counts = Counter(total=0, blank=0, bad=0, skipped=0, saved=0)
    with (
        Path(path).open("r", encoding="utf-8-sig") as source,
        open(events_name, "w", encoding="utf-8-sig", newline="") as out,
        open(rejects_name, "w", encoding="utf-8-sig", newline="") as err,
    ):
        good = csv.writer(out, delimiter=";")
        bad = csv.writer(err, delimiter=";")
        good.writerow(["line", "time", "level", "well", "message"])
        bad.writerow(["line", "reason", "raw"])
        for number, raw in enumerate(source, start=1):
            counts["total"] += 1
            line = raw.rstrip("\r\n")
            if not line.strip():
                counts["blank"] += 1
                continue
            try:
                event = parse_event(line, levels)
            except ValueError as exc:
                bad.writerow([number, str(exc), line])
                counts["bad"] += 1
                continue
            if event[1] not in target or (wells is not None and event[2] not in wells):
                counts["skipped"] += 1
                continue
            good.writerow([number, *event])
            counts["saved"] += 1
    return counts


if __name__ == "__main__":
    print(dict(process(Path("events.log"))))
