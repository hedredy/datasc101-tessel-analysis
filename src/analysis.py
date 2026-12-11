"""Анализ реальных рыночных данных проекта «Tessel» (курс DataSc101)."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from statistics import median

from load_data import load_records

PROJECT_DIR = Path(__file__).resolve().parents[1]
RESULTS_PATH = PROJECT_DIR / "results" / "answers.txt"
CHARTS_DIR = PROJECT_DIR / "charts"


def count_rows(records: list[dict]) -> int:
    """Подсчёт общего числа валидных строк в файле."""
    return len(records)


def sum_and_mean_price(records: list[dict]) -> tuple[float, float, float]:
    """Вычисляет сумму, среднее и медиану числового столбца price_rub."""
    if not records:
        return 0.0, 0.0, 0.0
    prices = [r["price_rub"] for r in records]
    total = sum(prices)
    mean_val = total / len(prices)
    median_val = median(prices)
    return total, mean_val, median_val


def summarize_by_category(records: list[dict]) -> list[dict]:
    """Агрегирует количество строк, сумму/среднее price_rub и объём по категориям."""
    buckets: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        buckets[rec["category"]].append(rec)

    summary: list[dict] = []
    for category, items in buckets.items():
        total_price = sum(r["price_rub"] for r in items)
        avg_price = total_price / len(items)
        total_offers = sum(max(0, r["offers_count"]) for r in items)
        total_volume = sum(
            r["price_rub"] * r["offers_count"] if r["offers_count"] > 0 else 0.0
            for r in items
        )
        summary.append(
            {
                "category": category,
                "count": len(items),
                "total_price": total_price,
                "avg_price": avg_price,
                "total_offers": total_offers,
                "total_volume": total_volume,
            }
        )
    summary.sort(key=lambda x: x["total_price"], reverse=True)
    return summary


def find_top_category(category_summary: list[dict]) -> dict | None:
    """Возвращает категорию с наибольшей суммарной стоимостью price_rub."""
    if not category_summary:
        return None
    return max(category_summary, key=lambda x: x["total_price"])


def aggregate_by_time(records: list[dict]) -> list[dict]:
    """Считает показатели в хронологическом порядке по часовым периодам и датам."""
    by_hour: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        by_hour[rec["date_hour"]].append(rec)

    series: list[dict] = []
    for period in sorted(by_hour.keys()):
        items = by_hour[period]
        total_price = sum(r["price_rub"] for r in items)
        avg_price = total_price / len(items)
        total_volume = sum(
            r["price_rub"] * r["offers_count"] if r["offers_count"] > 0 else 0.0
            for r in items
        )
        series.append(
            {
                "period": period,
                "count": len(items),
                "total_price": total_price,
                "avg_price": avg_price,
                "total_volume": total_volume,
            }
        )
    return series


def compare_two_groups(
    records: list[dict],
    group_a: str = "legendary",
    group_b: str = "ultra_rare",
) -> dict:
    """Сравнивает две конкретные группы из столбца group_type."""
    items_a = [r for r in records if r["group_type"] == group_a]
    items_b = [r for r in records if r["group_type"] == group_b]

    def _stats(items: list[dict]) -> dict:
        if not items:
            return {"count": 0, "total_price": 0.0, "avg_price": 0.0, "median_price": 0.0, "avg_offers": 0.0, "total_volume": 0.0}
        prices = [r["price_rub"] for r in items]
        offers = [max(0, r["offers_count"]) for r in items]
        volumes = [
            r["price_rub"] * r["offers_count"] if r["offers_count"] > 0 else 0.0
            for r in items
        ]
        return {
            "count": len(items),
            "total_price": sum(prices),
            "avg_price": sum(prices) / len(prices),
            "median_price": median(prices),
            "avg_offers": sum(offers) / len(offers),
            "total_volume": sum(volumes),
        }

    stats_a = _stats(items_a)
    stats_b = _stats(items_b)
    ratio = (stats_a["avg_price"] / stats_b["avg_price"]) if stats_b["avg_price"] > 0 else 0.0
    return {
        "group_a": group_a,
        "group_b": group_b,
        "stats_a": stats_a,
        "stats_b": stats_b,
        "avg_price_diff": stats_a["avg_price"] - stats_b["avg_price"],
        "avg_price_ratio": ratio,
    }
