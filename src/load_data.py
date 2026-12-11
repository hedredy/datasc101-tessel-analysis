"""Загрузка и валидация data/source.csv с помощью стандартного модуля csv."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_CSV_PATH = PROJECT_DIR / "data" / "source.csv"
REQUIRED_COLUMNS = ("date", "category", "group_type", "price_rub", "offers_count")


def _parse_date(raw_date: str) -> datetime:
    """Проверяет формат даты YYYY-MM-DD HH:MM:SS или YYYY-MM-DD."""
    text = (raw_date or "").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError(f"Некорректный формат даты: {raw_date!r}")


def load_records(csv_path: Path = DEFAULT_CSV_PATH) -> tuple[list[dict], int]:
    """Читает data/source.csv через csv.DictReader, валидирует и приводит типы.

    Возвращает кортеж (records, skipped_count).
    """
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Файл с данными не найден: {path}")

    records: list[dict] = []
    skipped = 0

    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV-файл пуст или не содержит заголовков.")

        missing = [col for col in REQUIRED_COLUMNS if col not in reader.fieldnames]
        if missing:
            raise ValueError(f"Отсутствуют обязательные колонки: {', '.join(missing)}")

        for row in reader:
            try:
                dt = _parse_date(row.get("date", ""))
                category = (row.get("category") or "").strip()
                group_type = (row.get("group_type") or "").strip()
                price_rub = float(row.get("price_rub", ""))
                offers_count = int(float(row.get("offers_count", "")))

                if not category or not group_type or price_rub < 0:
                    skipped += 1
                    continue

                records.append(
                    {
                        "date": dt.strftime("%Y-%m-%d %H:%M:%S"),
                        "date_day": dt.strftime("%Y-%m-%d"),
                        "date_hour": dt.strftime("%Y-%m-%d %H:00"),
                        "dt": dt,
                        "category": category,
                        "group_type": group_type,
                        "price_rub": price_rub,
                        "offers_count": offers_count,
                        "item_name": (row.get("item_name") or "").strip(),
                        "source": (row.get("source") or "").strip(),
                    }
                )
            except (TypeError, ValueError):
                skipped += 1

    return records, skipped


if __name__ == "__main__":
    data, bad = load_records()
    print(f"Загружено валидных записей: {len(data)}, пропущено: {bad}")
    if data:
        sample = {k: v for k, v in data[0].items() if k != "dt"}
        print("Пример первой записи:", sample)
