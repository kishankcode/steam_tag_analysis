import argparse
import csv
import json
from pathlib import Path


OUTPUT_FIELDS = [
    "appid",
    "name",
    "developers",
    "publishers",
    "price",
    "discount",
    "true_price",
    "release_date",
    "positive",
    "negative",
    "required_age",
    "categories",
    "genres",
    "tags",
    "windows",
    "mac",
    "linux",
]
VALID_CATEGORIES = {
    "Single-player",
    "Multi-player",
    "Co-op",
    "Online Co-op",
    "PvP",
    "Online PvP",
}
ARRAY_FIELDS = {"developers", "categories", "genres", "publishers", "tags"}
EXCLUDED_APP_IDS = {"366842", "388520", "52003", "659", "50100"}


def parse_args() -> argparse.Namespace:
    script_dir = Path(__file__).parent
    project_dir = script_dir.parent
    data_dir = project_dir / "data"
    
    parser = argparse.ArgumentParser(
        description="Export Steam games with at least a given number of reviews."
    )
    parser.add_argument(
        "input_file",
        nargs="?",
        type=Path,
        default=data_dir / "games.json",
        help="Input JSON file (default: ../data/games.json)",
    )
    parser.add_argument(
        "output_file",
        nargs="?",
        type=Path,
        default=data_dir / "game_info.csv",
        help="Output CSV file (default: ../data/game_info.csv)",
    )
    parser.add_argument(
        "--minimum-reviews",
        type=int,
        default=50_000,
        help="Minimum review count, inclusive (default: 50000)",
    )
    return parser.parse_args()


def serialise_value(field: str, value: object) -> object:
    """Convert structured fields to readable Python-style values for CSV."""
    if field in ARRAY_FIELDS and isinstance(value, list):
        return repr(value)
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value


def filter_categories(game: dict) -> list:
    source_categories = game.get("categories", [])
    return [
        category for category in source_categories if category in VALID_CATEGORIES
    ]


def first_five_tags(game: dict) -> list:
    source_tags = game.get("tags", {})
    if isinstance(source_tags, dict):
        return list(source_tags.keys())[:5]
    return []


def has_excluded_tag(game: dict) -> bool:
    source_tags = game.get("tags", {})
    excluded_tags = {"hentai", "software"}
    return isinstance(source_tags, dict) and any(
        str(tag).casefold() in excluded_tags for tag in source_tags
    )


def calculate_true_price(price: float, discount: float) -> float:
    """Calculate original price before discount using the rounding method.
    
    Process:
    1. Round current price to nearest 0.05
    2. Undo the discount: price / (1 - discount/100)
    3. If result is whole number, subtract 0.01
    
    Example: 4.99 at 75% off -> 5.00 -> 20.00 -> 19.99
    """
    if not isinstance(discount, (int, float)) or discount <= 0:
        return price
    
    # Round to nearest 0.05
    rounded_price = round(price * 20) / 20
    
    # Undo the discount
    true_price = rounded_price / (1 - discount / 100)
    
    # Round to 2 decimals first
    true_price = round(true_price, 2)
    
    # If whole number, subtract 0.01
    if true_price == round(true_price):
        true_price = true_price - 0.01
    
    return true_price


def main() -> None:
    args = parse_args()

    with args.input_file.open("r", encoding="utf-8") as input_file:
        games = json.load(input_file)

    records = []
    for app_id, game in games.items() if isinstance(games, dict) else enumerate(games):
        if not isinstance(game, dict):
            continue
        if str(app_id) in EXCLUDED_APP_IDS or has_excluded_tag(game):
            continue

        price = game.get("price", 0)
        if not isinstance(price, (int, float)) or price <= 0:
            continue

        positive_reviews = game.get("positive", 0)
        negative_reviews = game.get("negative", 0)
        if not isinstance(positive_reviews, (int, float)) or not isinstance(
            negative_reviews, (int, float)
        ):
            continue

        total_reviews = positive_reviews + negative_reviews
        if total_reviews >= args.minimum_reviews:
            discount_raw = game.get("discount", 0)
            if isinstance(discount_raw, str):
                try:
                    discount = float(discount_raw)
                except (ValueError, TypeError):
                    discount = 0
            elif isinstance(discount_raw, (int, float)):
                discount = float(discount_raw)
            else:
                discount = 0
            true_price = calculate_true_price(price, discount)
            records.append(
                {
                    "appid": app_id,
                    "name": game.get("name", ""),
                    **game,
                    "categories": filter_categories(game),
                    "tags": first_five_tags(game),
                    "discount": discount,
                    "true_price": true_price,
                }
            )

    with args.output_file.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        for record in records:
            writer.writerow(
                {
                    field: serialise_value(field, record.get(field, ""))
                    for field in OUTPUT_FIELDS
                }
            )

    print(f"Wrote {len(records)} games to {args.output_file}")


if __name__ == "__main__":
    main()