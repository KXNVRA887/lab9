from pathlib import Path
from statistics import median
from time import perf_counter
import tracemalloc

path = Path("repeat.log")
block = Path("events.log").read_text(encoding="utf-8") + "\n"


def measure(mode):
    tracemalloc.start()
    start = perf_counter()
    with path.open(encoding="utf-8") as src:
        lines = src if mode == "stream" else src.readlines()
        count = sum(1 for line in lines if line.strip())
    seconds = perf_counter() - start
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return count, round(seconds, 4), round(peak / 1024**2, 3)


def run(verbose=True):
    """Возвращает список строк (copies, mode, trial, count, seconds, peak)."""
    out = []
    for copies in (100, 1000, 5000):
        with path.open("w", encoding="utf-8") as dst:
            for _ in range(copies):
                dst.write(block)
        for mode in ("stream", "list"):
            for trial in range(1, 4):
                row = (copies, mode, trial, *measure(mode))
                out.append(row)
                if verbose:
                    print(*row)
    return out


def summarize(rows):
    """Медиана времени и пика памяти для каждого режима и размера."""
    table = []
    for copies in (100, 1000, 5000):
        for mode in ("stream", "list"):
            part = [r for r in rows if r[0] == copies and r[1] == mode]
            assert len({r[3] for r in part}) == 1
            table.append((copies, mode, part[0][3],
                          median(r[4] for r in part),
                          median(r[5] for r in part)))
    return table


if __name__ == "__main__":
    summarize(run())
