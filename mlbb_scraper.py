import requests
from bs4 import BeautifulSoup
import json
import time
import os
from urllib.parse import quote

# 1. LOAD YOUR JSON FILE
INPUT_FILE = "heroes.json" # Make sure your file is named exactly this
OUTPUT_FILE = "scraped_heroes_data.json"

def format_hero_name(name):
    # Handles Chang'e, X.Borg, etc.
    return quote(name.replace(" ", "_"))

def scrape_mlbb_hero(hero_info):
    hero_name = hero_info["name"]
    formatted_name = format_hero_name(hero_name)
    
    liquipedia_url = f"https://liquipedia.net/mobilelegends/{formatted_name}"
    fandom_url = f"https://mobile-legends.fandom.com/wiki/{formatted_name}"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

    # --- SCRAPE LIQUIPEDIA ---
    req_liq = requests.get(liquipedia_url, headers=headers)
    if req_liq.status_code == 404: return None
    soup_liq = BeautifulSoup(req_liq.text, 'html.parser')

    def get_infobox_data(label_name):
        label_div = soup_liq.find('div', string=lambda t: t and label_name in t)
        if label_div:
            value_div = label_div.find_next_sibling('div')
            if value_div: return [text.strip() for text in value_div.stripped_strings if text.strip()]
        return []

    roles = get_infobox_data('Role:')
    lanes = get_infobox_data('Lane:')
    
    skills = []
    for table in soup_liq.find_all('table', class_='wikitable'):
        headers_text = [th.get_text(strip=True) for th in table.find_all('th')]
        if 'Level 1' in headers_text:
            attr_map = {}
            for row in table.find_all('tr')[1:]:
                cols = row.find_all(['td', 'th'])
                if len(cols) > 1:
                    attr_map[cols[0].get_text(strip=True)] = [c.get_text(strip=True) for c in cols[1:]]
            skills.append({"type": f"Skill {len(skills)+1}", "attributes": attr_map, "max_levels": len(headers_text)-1})

    for i, s in enumerate(skills):
        if i == len(skills)-1 and hero_name.lower() != "julian": s['type'] = "Ultimate"

    # --- SCRAPE FANDOM (Ratings & Growth) ---
    req_fan = requests.get(fandom_url, headers=headers)
    ratings = {}
    growth = {}
    
    if req_fan.status_code != 404:
        soup_fan = BeautifulSoup(req_fan.text, 'html.parser')
        
        # Grab all 4 Ratings
        for r_type in ['durability', 'offense', 'control effect', 'difficulty']:
            r_div = soup_fan.find('div', {'data-source': r_type})
            if r_div and r_div.find('span', class_='bar'):
                ratings[r_type.replace(' ', '_')] = r_div.find('span', class_='bar').get_text(strip=True)

        # Grab Growth Stats
        stat_table = soup_fan.find(lambda t: t.name == 'table' and 'Hero stats' in t.get_text())
        if stat_table:
            for row in stat_table.find_all('tr'):
                cols = row.find_all('td')
                if len(cols) == 4: growth[cols[0].get_text(strip=True)] = cols[3].get_text(strip=True)

    return {
        "id": hero_info.get("id"),
        "key": hero_info.get("key"),
        "hero_name": hero_name,
        "main_role": roles[0] if roles else None,
        "all_roles": roles,
        "main_lane": lanes[0] if lanes else None,
        "ratings": ratings,
        "base_stats": {
            "hp": get_infobox_data('HP:')[0] if get_infobox_data('HP:') else None,
            "physical_attack": get_infobox_data('Physical Attack:')[0] if get_infobox_data('Physical Attack:') else None,
            "physical_defense": get_infobox_data('Physical Defense:')[0] if get_infobox_data('Physical Defense:') else None,
            "magic_defense": get_infobox_data('Magic Defense:')[0] if get_infobox_data('Magic Defense:') else None,
            "movement_speed": get_infobox_data('Movement Speed:')[0] if get_infobox_data('Movement Speed:') else None,
            "attack_speed": get_infobox_data('Attack Speed:')[0] if get_infobox_data('Attack Speed:') else None,
        },
        "stat_growth": growth,
        "skills": skills
    }

if __name__ == "__main__":
    if not os.path.exists(INPUT_FILE):
        print(f"Error: Could not find '{INPUT_FILE}' in this folder.")
    else:
        with open(INPUT_FILE, "r") as f:
            heroes_to_load = json.load(f)

        print(f"Starting scrape for {len(heroes_to_load)} heroes...")
        results = []
        for hero in heroes_to_load:
            print(f"Scraping {hero['name']}...", end=" ", flush=True)
            data = scrape_mlbb_hero(hero)
            if data:
                results.append(data)
                print("Done!")
            else:
                print("Skipped (404)")
            time.sleep(1.2) # Friendly delay

        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"\n✅ Success! Data saved to '{OUTPUT_FILE}'")