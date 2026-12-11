from __future__ import annotations

import csv
import json
import re
import sqlite3
from collections import Counter
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
TESSEL_ROOT = PROJECT_DIR.parent
DEFAULT_DB_PATH = TESSEL_ROOT / "funpay_refs.db"
DEFAULT_RUST_CACHE_PATH = TESSEL_ROOT / "rust_sent_cache.json"
DEFAULT_RUST_LISSKINS_PATH = TESSEL_ROOT / "rust_lisskins_cache.json"
OUTPUT_CSV_PATH = PROJECT_DIR / "data" / "source.csv"

CSV_COLUMNS = [
    "date",
    "category",
    "group_type",
    "price_rub",
    "offers_count",
    "item_name",
    "source",
]

_CLEAN_RUST_RE = re.compile(r"[^a-z0-9\s]")


def _format_ts(ts: float | int | None) -> str:
    if not ts or float(ts) <= 0:
        return ""
    return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M:%S")


def _clean_text(value: str | None, fallback: str = "unknown") -> str:
    text = " ".join(str(value or "").replace("\n", " ").replace("\r", " ").split())
    return text if text else fallback


def _normalize_rust_name(name: str) -> str:
    s = _CLEAN_RUST_RE.sub(" ", (name or "").lower())
    return " ".join(s.split())


def extract_adopt_me(conn: sqlite3.Connection) -> list[dict]:
    rows: list[dict] = []
    cur = conn.cursor()
    query = """
        SELECT name, rarity, min_price_rub, avg_price_rub, offers_count, updated_at
        FROM starpets_items
        WHERE (min_price_rub > 0 OR avg_price_rub > 0) AND updated_at > 0
    """
    for name, rarity, min_price, avg_price, offers_count, updated_at in cur.execute(query):
        price = float(min_price) if (min_price and float(min_price) > 0) else float(avg_price or 0.0)
        if price <= 0:
            continue
        date_str = _format_ts(updated_at)
        if not date_str:
            continue
        offers = max(0, int(offers_count or 0))
        rows.append(
            {
                "date": date_str,
                "category": "Adopt Me",
                "group_type": _clean_text(rarity, "unknown").lower(),
                "price_rub": round(price, 2),
                "offers_count": offers,
                "item_name": _clean_text(name, "Adopt Me Item"),
                "source": "starpets_adopt_me",
            }
        )
    return rows


def extract_brainrot(conn: sqlite3.Connection) -> list[dict]:
    rows: list[dict] = []
    cur = conn.cursor()
    query = """
        SELECT name, rarity, min_price_rub, avg_price_rub, offers_count, updated_at
        FROM brainrot_items
        WHERE (min_price_rub > 0 OR avg_price_rub > 0) AND updated_at > 0
    """
    for name, rarity, min_price, avg_price, offers_count, updated_at in cur.execute(query):
        price = float(min_price) if (min_price and float(min_price) > 0) else float(avg_price or 0.0)
        if price <= 0:
            continue
        date_str = _format_ts(updated_at)
        if not date_str:
            continue
        offers = max(0, int(offers_count or 0))
        rows.append(
            {
                "date": date_str,
                "category": "Brainrot",
                "group_type": _clean_text(rarity, "unknown").lower(),
                "price_rub": round(price, 2),
                "offers_count": offers,
                "item_name": _clean_text(name, "Brainrot Item"),
                "source": "starpets_brainrot",
            }
        )
    return rows


def extract_arbitrage_deals(conn: sqlite3.Connection) -> list[dict]:
    rows: list[dict] = []
    cur = conn.cursor()
    query = """
        SELECT module_id, funpay_price, starpets_item_name, created_at
        FROM arbitrage_deals
        WHERE funpay_price > 0 AND created_at > 0
    """
    module_map = {
        "roblox": "Adopt Me",
        "brainrot": "Brainrot",
        "rust": "Rust",
    }
    for module_id, funpay_price, item_name, created_at in cur.execute(query):
        date_str = _format_ts(created_at)
        if not date_str:
            continue
        category = module_map.get(str(module_id or "").lower(), "Other")
        rows.append(
            {
                "date": date_str,
                "category": category,
                "group_type": "arbitrage_deal",
                "price_rub": round(float(funpay_price), 2),
                "offers_count": 1,
                "item_name": _clean_text(item_name, "Matched FunPay Lot"),
                "source": "funpay_arbitrage",
            }
        )
    return rows


def extract_atlanta_referrals(conn: sqlite3.Connection) -> list[dict]:
    rows: list[dict] = []
    cur = conn.cursor()
    query = """
        SELECT price, buy_count, updated_at
        FROM sellers
        WHERE price > 0 AND updated_at > 0
    """
    for price, buy_count, updated_at in cur.execute(query):
        date_str = _format_ts(updated_at)
        if not date_str:
            continue
        offers = max(1, int(buy_count or 1))
        rows.append(
            {
                "date": date_str,
                "category": "Atlanta (Referrals)",
                "group_type": "referral",
                "price_rub": round(float(price), 2),
                "offers_count": offers,
                "item_name": "FunPay Referral Offer",
                "source": "funpay_atlanta",
            }
        )
    return rows


def extract_rust_lisskins(lisskins_path: Path) -> list[dict]:
    rows: list[dict] = []
    if not lisskins_path.exists():
        return rows
    try:
        payload = json.loads(lisskins_path.read_text(encoding="utf-8"))
    except Exception:
        return rows
    if not isinstance(payload, dict):
        return rows

    items = payload.get("items") or []
    usd_to_rub = float(payload.get("usd_to_rub") or 92.0)
    date_str = _format_ts(payload.get("synced_at") or lisskins_path.stat().st_mtime)
    if not date_str:
        return rows

    for entry in items:
        if not isinstance(entry, dict):
            continue
        name = _clean_text(entry.get("name"), "")
        if not name or len(_normalize_rust_name(name)) < 4:
            continue
        try:
            price_usd = float(entry.get("unlocked_price") or entry.get("price") or 0.0)
        except (TypeError, ValueError):
            continue
        if price_usd <= 0:
            continue
        price_rub = round(price_usd * usd_to_rub, 2)
        offers = max(0, int(entry.get("count") or 0))
        rows.append(
            {
                "date": date_str,
                "category": "Rust",
                "group_type": "rust_skin",
                "price_rub": price_rub,
                "offers_count": offers,
                "item_name": name,
                "source": "lisskins_rust",
            }
        )
    return rows


def extract_rust_cache(cache_path: Path) -> list[dict]:
    rows: list[dict] = []
    if not cache_path.exists():
        return rows
    try:
        raw = json.loads(cache_path.read_text(encoding="utf-8"))
    except Exception:
        return rows
    if not isinstance(raw, dict):
        return rows

    date_str = _format_ts(cache_path.stat().st_mtime)
    for key, price_val in raw.items():
        try:
            price = float(price_val)
        except (TypeError, ValueError):
            continue
        if price <= 0:
            continue
        rows.append(
            {
                "date": date_str,
                "category": "Rust",
                "group_type": "rust_skin",
                "price_rub": round(price, 2),
                "offers_count": 1,
                "item_name": f"Rust Skin Lot ({_clean_text(key)})",
                "source": "rust_lisskins_cache",
            }
        )
    return rows


def export_dataset(
    db_path: Path = DEFAULT_DB_PATH,
    rust_cache_path: Path = DEFAULT_RUST_CACHE_PATH,
    rust_lisskins_path: Path = DEFAULT_RUST_LISSKINS_PATH,
    output_path: Path = OUTPUT_CSV_PATH,
) -> int:
    if not db_path.exists():
        raise FileNotFoundError(f"Локальная БД не найдена: {db_path}")

    all_rows: list[dict] = []
    conn = sqlite3.connect(str(db_path))
    try:
        existing_tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        if "starpets_items" in existing_tables:
            all_rows.extend(extract_adopt_me(conn))
        if "brainrot_items" in existing_tables:
            all_rows.extend(extract_brainrot(conn))
        if "arbitrage_deals" in existing_tables:
            all_rows.extend(extract_arbitrage_deals(conn))
        if "sellers" in existing_tables:
            all_rows.extend(extract_atlanta_referrals(conn))
    finally:
        conn.close()

    all_rows.extend(extract_rust_lisskins(rust_lisskins_path))
    all_rows.extend(extract_rust_cache(rust_cache_path))
    all_rows.sort(key=lambda r: (r["date"], r["category"], r["group_type"], r["item_name"]))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(all_rows)

    by_category = Counter(r["category"] for r in all_rows)
    by_source = Counter(r["source"] for r in all_rows)
    print(f"Успешно выгружено {len(all_rows)} реальных строк в {output_path}")
    print("Распределение по категориям:")
    for cat, cnt in by_category.most_common():
        print(f"  - {cat}: {cnt}")
    print("Распределение по источникам:")
    for src, cnt in by_source.most_common():
        print(f"  - {src}: {cnt}")
    return len(all_rows)


if __name__ == "__main__":
    export_dataset()
