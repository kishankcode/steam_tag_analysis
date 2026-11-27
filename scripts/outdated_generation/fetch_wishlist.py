'''

import csv
import difflib
import re
import time
import requests

# Raw list of titles
RAW_INPUT = """
1.Deadlock
2.Light No Fire
3.Fable
4.Dear Passengers
5.Blight: Survival
6.Phantom Blade Zero
7.Total War: WARHAMMER 40,000
8.Kingmakers
9.The Blood of Dawnwalker
10.Resident Evil Veronica
11.ILL
12.Witchbrook
13.ARK 2
15.Unrecord
16.Soulframe
17.WARDOGS
18.Persona 4 Revival
19.Warhammer 40,000: Dawn of War IV
20.Onimusha: Way of the Sword
21.METRO 2039
22.over the hill
23.Tomb Raider: Legacy of Atlantis
24.Tides of Annihilation
25.The Expanse: Osiris Reborn
26.Chrono Odyssey
27.CONTROL Resonant
28.Warhammer 40,000: Dark Heresy
29.Vindictus: Defying Fate
30.Nivalis Nights
31.NAKWON: LAST PARADISE
32.State of Decay 3
33.PUBG: Black Budget
34.Chronicles: Medieval
35.Rooted
36.BOMBANANA!
37.Rules of Engagement: The Grey State
38.Alkahest
39.Aniimo
40.Railborn
41.Falling Frontier
42.Graveyard Keeper 2
43.ACE COMBAT 8: WINGS OF THEVE
44.Showa American Story
45.The Bustling World
46.Gears of War: E-Day
47.Operation Lovecraft: Fallen Doll
48.Beautiful Light
49.PVKK: Planetenverteidigungskanonenkommandant
50.Valor Mortis
51.Guild Wars 3™
52.Ardem
53.P.O.N.
54.Grave Seasons
55.Clockwork Revolution
56.Haunted Paws
57.Persona 6
58.NO LAW
59.Dust Front RTS
60.KARLSON
62.Castlevania: Belmont's Curse
63.Neverway
64.AION 2
65.Hela: of Mice & Magic
66.KYORA
67.The Lost Wild
68.HUNGER
69.God Save Birmingham
70.Anvil Empires
71.STAR WARS: Galactic Racer™
72.STRANGER THAN HEAVEN
73.Car Mechanic Simulator 2026
75.BLACKFROST: The Long Dark 2
76.EXODUS
77.Paradise
79.Drakantos
80.Fourteen Years of Flames
82.Don't Starve Elsewhere
83.Threads of Time
84.Wanderburg
85.Stronghold 4
86.Outward 2
87.Den of Wolves
88.Active Matter
89.Atomic Heart 2
90.Palworld: Palfarm
91.Transport Fever 3
92.Streets of Rogue 2
93.Prison Architect 2
94.Frostrail
95.Crowsworn
96.Holstin
97.Emberville
98.beta decay
99.THE LIFT: Supernatural Handyman Simulator
100.Drunken Goddess Reflux
101.ONTOS
102.Enginefall
103.Hawthorn
104.Guardians of the Wild Sky
105.FINAL FANTASY VII REVELATION
"""

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def clean_title(title):
    """Normalize text string for strict comparison."""
    title = re.sub(r'[™®©]', '', title)
    title = re.sub(r'[^a-zA-Z0-9 ]', ' ', title)
    return ' '.join(title.lower().split())

def fetch_steam_app_database():
    """Fetch official Steam App IDs from Valve's Web API with error handling."""
    print("--- STEP 1: Attempting to Load Master Steam App Catalog ---")
    url = "https://api.steampowered.com/ISteamApps/GetAppList/v2/"

    try:
        res = requests.get(url, headers=HEADERS, timeout=15)
        res.raise_for_status()
        
        data = res.json()
        app_list = data.get("applist", {}).get("apps", [])
        
        if not app_list:
            raise ValueError("Steam API returned an empty list.")
            
        print(f"Successfully loaded {len(app_list)} official Steam apps.\n")
        
        # Build dictionary map: {cleaned_title: (app_id, official_name)}
        clean_map = {}
        for app in app_list:
            c_name = clean_title(app["name"])
            if c_name and c_name not in clean_map:
                clean_map[c_name] = (str(app["appid"]), app["name"])
                
        return clean_map

    except (requests.exceptions.RequestException, ValueError, Exception) as e:
        print(f"Warning: Could not fetch master catalog ({e}).")
        print("Switching to live direct Store API search for matching...\n")
        return None

def search_steam_store_direct(title):
    """Fallback function: Perform search directly on Steam store API."""
    clean = title.replace("™", "").replace("®", "")
    url = f"https://store.steampowered.com/api/storesearch/?term={requests.utils.quote(clean)}&l=english&cc=US"
    try:
        res = requests.get(url, headers=HEADERS, timeout=5)
        if res.status_code == 200:
            data = res.json()
            items = data.get("items", [])
            if items:
                return str(items[0]["id"]), items[0].get("name", title)
    except Exception:
        pass
    return "Not Found / Unlisted", "N/A"

def find_exact_app_ids():
    """Matches games against Steam's database."""
    steam_db = fetch_steam_app_database()
    matches = re.findall(r'(\d+)\.(.+)', RAW_INPUT)
    
    steam_keys = list(steam_db.keys()) if steam_db else []
    matched_games = []

    print("--- STEP 2: Matching App IDs ---")
    for rank, raw_name in matches:
        title = raw_name.strip()
        cleaned = clean_title(title)
        
        app_id = "Not Found / Unlisted"
        official_name = "N/A"
        match_type = "Unlisted / Speculative"
        
        # Option A: Master Catalog Match
        if steam_db:
            if cleaned in steam_db:
                app_id, official_name = steam_db[cleaned]
                match_type = "Exact Match"
            else:
                close_matches = difflib.get_close_matches(cleaned, steam_keys, n=1, cutoff=0.85)
                if close_matches:
                    best_match = close_matches[0]
                    app_id, official_name = steam_db[best_match]
                    match_type = "Fuzzy Match"

        # Option B: Store API Fallback
        if app_id == "Not Found / Unlisted":
            app_id, official_name = search_steam_store_direct(title)
            if app_id != "Not Found / Unlisted":
                match_type = "Direct Search Match"

        print(f"[{rank}] '{title}' -> App ID: {app_id} ({match_type})")
        matched_games.append({
            "rank": rank,
            "input_title": title,
            "app_id": app_id,
        })
        time.sleep(0.2)

    return matched_games


if __name__ == "__main__":
    # Run full workflow
    matched_data = find_exact_app_ids()
    # Export to final CSV
    output_filename = "accurate_steam_appids.csv"
    with open(output_filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["rank", "input_title", "app_id"])
        writer.writeheader()
        writer.writerows(matched_data)

    print(f"\nPipeline finished! File saved to '{output_filename}'")

'''
