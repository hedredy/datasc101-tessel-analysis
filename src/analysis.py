"""Анализ реальных рыночных данных проекта «Tessel» (курс DataSc101)."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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


def plot_line_by_time(hourly_series: list[dict], out_path: Path) -> None:
    """Строит линейный график средней цены по часовым периодам наблюдения."""
    periods = [item["period"] for item in hourly_series]
    avg_prices = [item["avg_price"] for item in hourly_series]

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(range(len(periods)), avg_prices, marker="o", linewidth=2, markersize=4, color="#2563eb")
    ax.fill_between(range(len(periods)), avg_prices, alpha=0.12, color="#2563eb")
    ax.set_title("Динамика средней цены (price_rub) по часовым периодам (Tessel)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Период наблюдения (дата и час)", fontsize=10)
    ax.set_ylabel("Средняя цена, ₽", fontsize=10)
    ax.set_ylim(bottom=0)
    ax.grid(True, linestyle="--", alpha=0.4)

    step = max(1, len(periods) // 10)
    tick_indices = list(range(0, len(periods), step))
    if tick_indices and tick_indices[-1] != len(periods) - 1:
        tick_indices.append(len(periods) - 1)
    ax.set_xticks(tick_indices)
    ax.set_xticklabels([periods[i][5:] for i in tick_indices], rotation=35, ha="right", fontsize=8)

    fig.savefig(out_path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_bar_by_category(cat_summary: list[dict], out_path: Path) -> None:
    """Строит столбчатую диаграмму суммарного market_volume по категориям (ось Y с нуля)."""
    categories = [item["category"] for item in cat_summary]
    volumes_k = [item["total_volume"] / 1000.0 for item in cat_summary]
    colors = ["#2563eb", "#7c3aed", "#059669", "#d97706"][: len(categories)]

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(categories, volumes_k, color=colors, width=0.55, edgecolor="#1e293b", linewidth=0.6)
    ax.set_title("Совокупный объём предложения (market_volume) по категориям", fontsize=12, fontweight="bold")
    ax.set_xlabel("Категория / игровой рынок", fontsize=10)
    ax.set_ylabel("Суммарный market_volume, тыс. ₽", fontsize=10)
    ax.set_ylim(bottom=0)
    ax.grid(True, axis="y", linestyle="--", alpha=0.4)

    max_v = max(volumes_k) if volumes_k else 1.0
    ax.set_ylim(bottom=0, top=max_v * 1.15)
    for bar, val in zip(bars, volumes_k):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + max_v * 0.02,
            f"{val:,.1f} тыс. ₽",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )

    fig.savefig(out_path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_hist_price(records: list[dict], out_path: Path) -> None:
    """Строит гистограмму распределения price_rub (основной диапазон до 95-го перцентиля)."""
    prices = np.array([r["price_rub"] for r in records], dtype=float)
    p95 = float(np.percentile(prices, 95))
    main_prices = prices[prices <= p95]
    tail_count = int(np.sum(prices > p95))
    mean_all = float(prices.mean())
    median_all = float(np.median(prices))

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(main_prices, bins=40, color="#0ea5e9", edgecolor="#0f172a", alpha=0.82)
    ax.axvline(median_all, color="#16a34a", linestyle="--", linewidth=1.8, label=f"Медиана (все данные): {median_all:,.1f} ₽")
    if mean_all <= p95:
        ax.axvline(mean_all, color="#dc2626", linestyle="-.", linewidth=1.8, label=f"Среднее (все данные): {mean_all:,.1f} ₽")

    ax.set_title(
        f"Распределение цен price_rub (до 95-го перцентиля = {p95:,.0f} ₽; хвост > P95: {tail_count} позиций)",
        fontsize=11,
        fontweight="bold",
    )
    ax.set_xlabel("Цена позиции (price_rub), ₽", fontsize=10)
    ax.set_ylabel("Количество позиций", fontsize=10)
    ax.set_ylim(bottom=0)
    ax.grid(True, axis="y", linestyle="--", alpha=0.4)
    ax.legend(fontsize=9)

    fig.savefig(out_path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_scatter_price_offers(records: list[dict], out_path: Path) -> None:
    """Строит точечный график (scatter) зависимости price_rub от offers_count."""
    palette = {
        "Adopt Me": "#2563eb",
        "Brainrot": "#7c3aed",
        "Atlanta (Referrals)": "#059669",
        "Rust": "#d97706",
    }
    by_cat: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        by_cat[rec["category"]].append(rec)

    fig, ax = plt.subplots(figsize=(10, 5))
    for cat, items in by_cat.items():
        xs = [r["offers_count"] for r in items]
        ys = [r["price_rub"] for r in items]
        ax.scatter(
            xs,
            ys,
            alpha=0.5,
            s=22,
            color=palette.get(cat, "#475569"),
            label=f"{cat} ({len(items)})",
            edgecolors="none",
        )

    ax.set_title("Зависимость цены (price_rub) от числа предложений (offers_count)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Количество предложений (offers_count), шт.", fontsize=10)
    ax.set_ylabel("Цена (price_rub), ₽ (логарифмическая шкала)", fontsize=10)
    ax.set_yscale("log")
    ax.grid(True, which="both", linestyle="--", alpha=0.35)
    ax.legend(fontsize=9, loc="upper right")

    fig.savefig(out_path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    records, skipped = load_records()
    total_rows = count_rows(records)
    price_stats = sum_and_mean_price(records)
    cat_summary = summarize_by_category(records)
    top_cat = find_top_category(cat_summary)
    daily_series = aggregate_by_day(records)
    hourly_series = aggregate_by_time(records)
    group_cmp = compare_two_groups(records, group_a="legendary", group_b="ultra_rare")
    volume_stats = compute_market_volume(records)
    np_stats = run_numpy_analysis(records)

    report_text = format_answers_report(
        total_rows=total_rows,
        skipped_rows=skipped,
        price_stats=price_stats,
        cat_summary=cat_summary,
        top_cat=top_cat,
        daily_series=daily_series,
        hourly_series=hourly_series,
        group_cmp=group_cmp,
        volume_stats=volume_stats,
        np_stats=np_stats,
    )

    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(report_text, encoding="utf-8")
    print(report_text)

    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    plot_line_by_time(hourly_series, CHARTS_DIR / "line_by_time.png")
    plot_bar_by_category(cat_summary, CHARTS_DIR / "bar_by_category.png")
    plot_hist_price(records, CHARTS_DIR / "hist_price.png")
    plot_scatter_price_offers(records, CHARTS_DIR / "scatter_price_offers.png")
    print(f"Графики сохранены в {CHARTS_DIR}")


if __name__ == "__main__":
    main()
