import urllib.request
from pathlib import Path

BG_DIR = Path(__file__).resolve().parent / "static" / "bg"
BG_DIR.mkdir(parents=True, exist_ok=True)

IMAGES = {
    "01_grand_place.jpg": "https://wikimedia.org",
    "02_atomium.jpg": "https://wikimedia.org",
    "03_brugge_canal.jpg": "https://wikimedia.org",
    "04_dinant_meuse.jpg": "https://wikimedia.org",
    "05_ghent_graslei.jpg": "https://wikimedia.org",
    "06_manneken_pis.jpg": "https://wikimedia.org",
    "07_belgian_fries.jpg": "https://wikimedia.org",
    "08_brussels_waffle.jpg": "https://wikimedia.org",
}

headers = {"User-Agent": "BelgiumTriviaQuiz/1.0"}

for name, url in IMAGES.items():
    dest = BG_DIR / name
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            dest.write_bytes(resp.read())
        print(f"Downloaded {name}")
    except Exception as e:
        print(f"Skipped {name}: {e}")
