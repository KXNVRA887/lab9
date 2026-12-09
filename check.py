import csv

with open("events.csv", encoding="utf-8-sig", newline="") as f:
    reader = csv.reader(f, delimiter=";")
    header = next(reader)
    last = None
    for row in reader:
        assert len(row) == 5
        if row[0] == "3":
            assert row[4] == "Нет связи | повтор через 5 с"
        if row[0] == "10":
            assert row[4] == 'Код 7; узел "А"'
        print(row[0], row[4])
        last = row[0]

assert last == "12", f"последняя запись: {last}"
print("Проверка пройдена. Номер последней записи:", last)
