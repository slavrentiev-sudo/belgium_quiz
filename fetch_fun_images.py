import json
import subprocess
import time
import urllib.parse
from pathlib import Path

FUN_DIR = Path("static/fun")
DATA_DIR = Path("data")
FUN_DIR.mkdir(parents=True, exist_ok=True)

API_BASE = "https://" + "commons.wikimedia.org" + "/w/api.php"
UA = "OpenWayBelgiumTrivia/1.0 (https://openwaygroup.com; local-quiz)"

CARDS = [
    ("02_student_culture.yaml", "Mitraillette sandwich fries", "🥖 See a real Belgian Mitraillette"),
    ("03_world_records.yaml", "Kusttram Belgium coast tram", "🚋 See the 67-km Kusttram"),
    ("04_pop_culture_bd.yaml", "Tintin moon rocket Brussels", "🚀 See Tintin's Moon Rocket"),
    ("05_fashion_icons.yaml", "Manneken Pis costume Brussels", "👔 See Manneken Pis in costume"),
    ("06_history_geography.yaml", "Baarle-Hertog border crosses", "🗺️ See the border crosses in Baarle"),
    ("08_nature_animals.yaml", "Belgian Shepherd Malinois Groenendael", "🐕 See Belgian Shepherd varieties"),
    ("11_food_sweet_rivalry.yaml", "Gaufre de Liège waffle", "🧇 See a caramelized Liège waffle"),
    ("12_geography_local_pride.yaml", "Centre géographique de la Belgique Nil-Saint-Vincent", "📍 See the 3-pylon monument (5 min from OW)"),
    ("13_border_geopolitics.yaml", "Vaalserberg Viergrenzenpunt", "🧭 See the historic 4-border point"),
    ("15_StBasil.yaml", "Basilica of the Holy Blood Bruges", "🏰 See the Basilica of the Holy Blood"),
    ("16_trappist.yaml", "Belgian Trappist beer bottles", "🍺 See authentic Belgian Trappist beers"),
    ("17_westvleteren_plates.yaml", "Westvleteren 12 bottle", "🏷️ See a label-free Westvleteren 12"),
    ("18_st_bernardus_secret.yaml", "St. Bernardus Abt 12", "🍻 See St. Bernardus Abt 12"),
    ("19_belgian_blue_steak.yaml", "Belgian Blue bull", "🐂 See a muscular Belgian Blue bull"),
    ("21_brabanson_forest.yaml", "Belgian draft horse Brabant", "🐎 See a giant Brabant draft horse"),
    ("24_fritkot_wallonia.yaml", "Fritkot Belgium fries", "🍟 See a classic Belgian fritkot"),
    ("25_brussels_airlines_liveries.yaml", "Brussels Airlines OO-SNB Rackham", "✈️ See the Tintin 'Rackham' Airbus A320"),
]


def curl_get(url: str, out_file: Path | None = None) -> bytes:
    cmd = ["curl.exe", "-sS", "-L", "-A", UA, "--max-time", "20"]
    if out_file is not None:
        cmd += ["-o", str(out_file)]
    cmd.append(url)
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.decode("utf-8", errors="replace").strip())
    return res.stdout


def find_wikimedia_image(query: str) -> str | None:
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {query}",
        "gsrnamespace": "6",
        "gsrlimit": "5",
        "prop": "imageinfo",
        "iiprop": "url|size",
        "iiurlwidth": "1024",
    })
    raw = curl_get(f"{API_BASE}?{params}").decode("utf-8", errors="replace")
    data = json.loads(raw)

    pages = data.get("query", {}).get("pages", {})
    for page in sorted(pages.values(), key=lambda x: x.get("index", 999)):
        info_list = page.get("imageinfo") or []
        if not info_list:
            continue
        info = info_list[0]
        if info.get("width", 0) >= 500:
            return info.get("thumburl") or info.get("url")
    return None


def main():
    for yaml_name, query, btn_text in CARDS:
        yaml_path = DATA_DIR / yaml_name
        if not yaml_path.exists():
            print(f"SKIP: {yaml_name}")
            continue

        content = yaml_path.read_text(encoding="utf-8")
        if "fun_image:" in content:
            print(f"ALREADY HAS IMAGE: {yaml_name}")
            continue

        img_name = f"{yaml_path.stem}.jpg"
        dest_img = FUN_DIR / img_name

        try:
            img_url = find_wikimedia_image(query)
            if not img_url:
                print(f"NO RESULT: {yaml_name}")
                continue

            curl_get(img_url, out_file=dest_img)
            if not dest_img.exists() or dest_img.stat().st_size < 5000:
                print(f"BAD FILE: {yaml_name}")
                continue

            addition = (
                f"\nfun_image: /static/fun/{img_name}\n"
                f'fun_link_text: "{btn_text}"\n'
            )
            yaml_path.write_text(content.rstrip() + addition, encoding="utf-8")
            print(f"OK: {yaml_name} -> {dest_img} ({dest_img.stat().st_size // 1024} KB)")
        except Exception as exc:
            print(f"ERROR {yaml_name}: {exc}")

        time.sleep(0.5)


if __name__ == "__main__":
    main()
