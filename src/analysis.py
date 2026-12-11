"""Анализ реальных рыночных данных проекта «Tessel» (курс DataSc101)."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np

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


def aggregate_by_day(records: list[dict]) -> list[dict]:
    """Считает суточную динамику по дате (YYYY-MM-DD)."""
    by_day: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        by_day[rec["date_day"]].append(rec)

    daily: list[dict] = []
    for day in sorted(by_day.keys()):
        items = by_day[day]
        total_price = sum(r["price_rub"] for r in items)
        avg_price = total_price / len(items)
        total_volume = sum(
            r["price_rub"] * r["offers_count"] if r["offers_count"] > 0 else 0.0
            for r in items
        )
        daily.append(
            {
                "day": day,
                "count": len(items),
                "total_price": total_price,
                "avg_price": avg_price,
                "total_volume": total_volume,
            }
        )
    return daily


def compute_market_volume(records: list[dict]) -> dict:
    """Рассчитывает вычисляемый показатель market_volume = price_rub * offers_count.

    При offers_count <= 0 значение market_volume принимается равным 0.0.
    """
    volumes: list[float] = []
    max_item: dict | None = None
    max_vol = -1.0

    for rec in records:
        vol = rec["price_rub"] * rec["offers_count"] if rec["offers_count"] > 0 else 0.0
        rec["market_volume"] = round(vol, 2)
        volumes.append(vol)
        if vol > max_vol:
            max_vol = vol
            max_item = rec

    total_vol = sum(volumes)
    mean_vol = (total_vol / len(volumes)) if volumes else 0.0
    median_vol = median(volumes) if volumes else 0.0
    return {
        "total_volume": total_vol,
        "mean_volume": mean_vol,
        "median_volume": median_vol,
        "max_volume": max_vol if max_vol >= 0 else 0.0,
        "max_item": max_item,
    }


def run_numpy_analysis(records: list[dict]) -> dict:
    """Выполняет расчёты на 1D и 2D массивах NumPy по price_rub и offers_count."""
    values = np.array([r["price_rub"] for r in records], dtype=float)
    mean_val = float(values.mean())
    max_val = float(values.max())
    above_average = values[values > values.mean()]

    matrix = np.array(
        [[r["price_rub"], float(r["offers_count"])] for r in records],
        dtype=float,
    )
    return {
        "values_shape": values.shape,
        "values_mean": mean_val,
        "values_max": max_val,
        "above_average_count": int(len(above_average)),
        "above_average_share_pct": (len(above_average) / len(values) * 100.0) if len(values) else 0.0,
        "matrix_shape": matrix.shape,
        "matrix_slice_3x2": matrix[:3, :2],
    }


def format_answers_report(
    total_rows: int,
    skipped_rows: int,
    price_stats: tuple[float, float, float],
    cat_summary: list[dict],
    top_cat: dict | None,
    daily_series: list[dict],
    hourly_series: list[dict],
    group_cmp: dict,
    volume_stats: dict,
    np_stats: dict,
) -> str:
    """Формирует текстовый отчёт для вывода в консоль и сохранения в results/answers.txt."""
    total_price, mean_price, median_price = price_stats
    lines: list[str] = [
        "========================================================================",
        "ОТЧЁТ ПО АНАЛИЗУ РЕАЛЬНЫХ ДАННЫХ ПРОЕКТА «TESSEL» (DataSc101)",
        "Источник данных: data/source.csv (SQLite-база и кэши парсера Tessel)",
        "========================================================================",
        "",
        "1. ОБЩЕЕ ЧИСЛО СТРОК В ФАЙЛЕ",
        f"   Валидных записей: {total_rows}",
        f"   Пропущено при валидации: {skipped_rows}",
        "",
        "2. СУММА И СРЕДНЕЕ СТОЛБЦА price_rub",
        f"   Сумма price_rub:   {total_price:,.2f} ₽",
        f"   Среднее price_rub: {mean_price:,.2f} ₽",
        f"   Медиана price_rub: {median_price:,.2f} ₽",
        "",
        "3. КАТЕГОРИЯ С НАИБОЛЬШИМ ЗНАЧЕНИЕМ",
    ]
    if top_cat:
        lines.append(
            f"   Лидер по суммарной стоимости price_rub: {top_cat['category']} "
            f"({top_cat['total_price']:,.2f} ₽; {top_cat['count']} записей; "
            f"средняя цена {top_cat['avg_price']:,.2f} ₽; "
            f"совокупный market_volume {top_cat['total_volume']:,.2f} ₽)"
        )
    lines.append("   Сводка по всем категориям:")
    for item in cat_summary:
        lines.append(
            f"   - {item['category']:<20} | записей: {item['count']:>5} | "
            f"сумма price_rub: {item['total_price']:>12,.2f} ₽ | "
            f"средняя: {item['avg_price']:>8,.2f} ₽ | "
            f"market_volume: {item['total_volume']:>14,.2f} ₽"
        )

    lines.extend(
        [
            "",
            "4. ЗНАЧЕНИЯ ПО ДАТАМ И ВРЕМЕННЫМ ПЕРИОДАМ (ХРОНОЛОГИЧЕСКИЙ ПОРЯДОК)",
            "   По суткам (YYYY-MM-DD):",
        ]
    )
    for d in daily_series:
        lines.append(
            f"   - {d['day']} | записей: {d['count']:>5} | "
            f"средняя цена: {d['avg_price']:>8,.2f} ₽ | "
            f"сумма price_rub: {d['total_price']:>12,.2f} ₽ | "
            f"market_volume: {d['total_volume']:>14,.2f} ₽"
        )
    lines.append(f"   Всего уникальных часовых периодов наблюдения: {len(hourly_series)}")
    lines.append("   Первые 5 и последние 5 часовых периодов:")
    preview_hours = hourly_series[:5] + (hourly_series[-5:] if len(hourly_series) > 5 else [])
    for h in preview_hours:
        lines.append(
            f"   - {h['period']} | записей: {h['count']:>5} | "
            f"средняя цена: {h['avg_price']:>8,.2f} ₽ | "
            f"market_volume: {h['total_volume']:>14,.2f} ₽"
        )

    sa = group_cmp["stats_a"]
    sb = group_cmp["stats_b"]
    lines.extend(
        [
            "",
            f"5. СРАВНЕНИЕ ДВУХ ГРУПП ИЗ group_type ({group_cmp['group_a']} vs {group_cmp['group_b']})",
            f"   Группа '{group_cmp['group_a']}': записей = {sa['count']}, "
            f"средняя цена = {sa['avg_price']:,.2f} ₽, медиана = {sa['median_price']:,.2f} ₽, "
            f"сумма price_rub = {sa['total_price']:,.2f} ₽, "
            f"среднее предложений = {sa['avg_offers']:.2f}, "
            f"market_volume = {sa['total_volume']:,.2f} ₽",
            f"   Группа '{group_cmp['group_b']}': записей = {sb['count']}, "
            f"средняя цена = {sb['avg_price']:,.2f} ₽, медиана = {sb['median_price']:,.2f} ₽, "
            f"сумма price_rub = {sb['total_price']:,.2f} ₽, "
            f"среднее предложений = {sb['avg_offers']:.2f}, "
            f"market_volume = {sb['total_volume']:,.2f} ₽",
            f"   Разница средней цены ({group_cmp['group_a']} - {group_cmp['group_b']}): "
            f"{group_cmp['avg_price_diff']:+,.2f} ₽ (в {group_cmp['avg_price_ratio']:.2f} раза дороже)",
            "",
            "6. ВЫЧИСЛЯЕМЫЙ ПОКАЗАТЕЛЬ market_volume = price_rub * offers_count",
            f"   Суммарный market_volume: {volume_stats['total_volume']:,.2f} ₽",
            f"   Средний market_volume:   {volume_stats['mean_volume']:,.2f} ₽",
            f"   Медианный market_volume: {volume_stats['median_volume']:,.2f} ₽",
        ]
    )
    if volume_stats["max_item"]:
        mi = volume_stats["max_item"]
        lines.append(
            f"   Максимум market_volume:  {volume_stats['max_volume']:,.2f} ₽ "
            f"({mi['category']} / {mi['group_type']} — {mi['item_name']}, "
            f"price_rub={mi['price_rub']:,.2f} ₽, offers_count={mi['offers_count']})"
        )

    slice_repr = np.array2string(np_stats["matrix_slice_3x2"], precision=2, suppress_small=True)
    lines.extend(
        [
            "",
            "7. БЛОК NUMPY (1D И 2D МАССИВЫ)",
            f"   values.shape:               {np_stats['values_shape']}",
            f"   values.mean():              {np_stats['values_mean']:,.2f} ₽",
            f"   values.max():               {np_stats['values_max']:,.2f} ₽",
            f"   len(above_average):         {np_stats['above_average_count']} "
            f"({np_stats['above_average_share_pct']:.2f}% от всех записей)",
            f"   2D matrix.shape:            {np_stats['matrix_shape']}",
            "   2D matrix[:3, :2] ([price_rub, offers_count]):",
            *[f"      {row_line}" for row_line in slice_repr.splitlines()],
            "",
        ]
    )
    return "\n".join(lines)
