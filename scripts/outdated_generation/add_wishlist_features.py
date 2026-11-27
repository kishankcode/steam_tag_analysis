import asyncio
import re
import aiohttp
import pandas as pd
from bs4 import BeautifulSoup


def extract_system_req_val(text: str, target: str) -> float | None:
    """Helper to extract and normalize storage or RAM from requirement HTML strings."""
    if not text:
        return None

    clean_text = re.sub(r"<[^>]+>", " ", text)
    pattern = rf"(?:{target})\s*:\s*[^\d]*(\d+(?:\.\d+)?)\s*([KMGT]?B)\b"
    match = re.search(pattern, clean_text, re.IGNORECASE)

    if match:
        number, unit = match.groups()
        return normalize_size(float(number), unit)
    return None


def normalize_size(value: float, unit: str) -> float:
    """Converts memory/storage size to GB."""
    unit = unit.upper()
    if "TB" in unit:
        value *= 1024.0
    elif "MB" in unit:
        value /= 1024.0
    elif "KB" in unit:
        value /= 1024.0 * 1024.0
    return float(round(value))  # Standard GB


async def fetch_steam_tags(
    session: aiohttp.ClientSession, app_id: str, headers: dict
) -> list[str]:
    """Scrapes top user tags directly from the Steam Store page for an app."""
    url = f"https://store.steampowered.com/app/{app_id}/"
    # Cookies added to bypass age gate redirects on mature titles
    cookies = {"birthtime": "0", "lastagecheckage": "1-0-1990"}

    try:
        async with session.get(
            url, headers=headers, cookies=cookies, timeout=10
        ) as response:
            if response.status == 200:
                html = await response.text()
                soup = BeautifulSoup(html, "html.parser")
                tag_elements = soup.select("a.app_tag")
                tags = [
                    tag.text.strip()
                    for tag in tag_elements
                    if tag.text.strip() and tag.text.strip() != "+"
                ]
                return tags[:5]  # Return top 5
    except Exception as e:
        print(f"Error scraping tags for appid {app_id}: {e}")
    return []


async def fetch_app_details(
    session: aiohttp.ClientSession, semaphore: asyncio.Semaphore, app_id: str
) -> dict:
    """Fetches details for a single Steam App ID with concurrency limits."""
    url = f"https://store.steampowered.com/api/appdetails?appids={app_id}&cc=us&l=english"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    result = {
        "appid": app_id,
        "developers": None,
        "publishers": None,
        "categories": None,
        "genres": None,
        "Tags": None,
        "Storage (GB)": None,
        "Memory (GB)": None,
    }

    VALID_CATEGORIES = {
        "Single-player",
        "Multi-player",
        "Co-op",
        "Online Co-op",
        "PvP",
        "Online PvP",
    }

    async with semaphore:
        try:
            async with session.get(
                url, headers=headers, timeout=10
            ) as response:
                if response.status == 200:
                    json_data = await response.json()
                    app_info = json_data.get(str(app_id), {})

                    if app_info.get("success") and "data" in app_info:
                        data = app_info["data"]

                        # Extract Developers & Publishers
                        result["developers"] = repr(data.get("developers", []))
                        result["publishers"] = repr(data.get("publishers", []))

                        # Extract Categories (e.g., Single-player, Multi-player)
                        categories = [
                            category["description"]
                            for category in data.get("categories", [])
                            if category.get("description") in VALID_CATEGORIES
                        ]
                        result["categories"] = repr(categories)

                        # Extract Genres (e.g., Action, RPG)
                        genres = [
                            g["description"] for g in data.get("genres", [])
                        ]
                        result["genres"] = repr(genres)

                        # Extract Requirements
                        pc_reqs = data.get("pc_requirements", {})
                        if isinstance(pc_reqs, dict) and "minimum" in pc_reqs:
                            minimum = pc_reqs["minimum"] or ""
                            result["Storage (GB)"] = extract_system_req_val(
                                minimum, "Storage|Hard Drive|Disk Space"
                            )
                            result["Memory (GB)"] = extract_system_req_val(
                                minimum, "Memory|RAM"
                            )

            # Scrape top 5 store tags
            top_tags = await fetch_steam_tags(session, app_id, headers)
            result["Tags"] = repr(top_tags)

        except Exception as e:
            print(f"Error fetching appid {app_id}: {e}")

        # Basic rate control per task
        await asyncio.sleep(0.5)
        return result


async def get_steam_metadata(
    df_data: pd.DataFrame, max_concurrent: int = 5
) -> pd.DataFrame:
    """Orchestrates async fetching for all app IDs in the DataFrame."""
    semaphore = asyncio.Semaphore(max_concurrent)
    app_ids = df_data["appid"].astype(int).astype(str).tolist()

    async with aiohttp.ClientSession() as session:
        tasks = [
            fetch_app_details(session, semaphore, app_id) for app_id in app_ids
        ]
        results = await asyncio.gather(*tasks)

    fetched_df = pd.DataFrame(results)

    # Remove metadata from previous runs before merging the refreshed values
    metadata_columns = [
        "developers",
        "publishers",
        "categories",
        "genres",
        "Tags",
        "tags",
        "Storage (GB)",
        "Memory (GB)",
        "Developers",
        "Publishers",
        "Categories",
        "Genres",
    ]
    old_metadata_columns = [
        column
        for column in df_data.columns
        if column in metadata_columns
        or any(
            column.startswith(f"{metadata}_") for metadata in metadata_columns
        )
    ]
    df_data = df_data.drop(columns=old_metadata_columns)

    # Merge fetched metadata back into original DataFrame on appid
    df_data["appid"] = df_data["appid"].astype(int).astype(str)
    out_df = pd.merge(df_data, fetched_df, on="appid", how="left")

    # Rename existing columns to standardized target names if present
    col_mapping = {}
    for col in out_df.columns:
        if col.lower() == "rank":
            col_mapping[col] = "rank"
        elif col.lower() in ["input_title", "title", "name", "game_name"]:
            col_mapping[col] = "title"

    if col_mapping:
        out_df = out_df.rename(columns=col_mapping)

    # Reorder columns with title directly after appid
    desired_order = [
        "rank",
        "appid",
        "title",
        "developers",
        "publishers",
        "categories",
        "genres",
        "Tags",
        "Storage (GB)",
        "Memory (GB)",
    ]

    existing_desired = [c for c in desired_order if c in out_df.columns]
    remaining_cols = [c for c in out_df.columns if c not in existing_desired]

    out_df = out_df[existing_desired + remaining_cols]
    return out_df


def main():
    file_path = "data/steam_wishlists.csv"
    df_data = pd.read_csv(file_path)

    # Run the async pipeline
    updated_df = asyncio.run(get_steam_metadata(df_data))
    updated_df.to_csv(file_path, index=False)
    print(f"Successfully processed {len(updated_df)} items.")


if __name__ == "__main__":
    main()