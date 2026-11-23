import os
from PIL import Image

cache_dir = r"C:\Program Files (x86)\Steam\appcache\librarycache"

# Load the list of games from previous scan
from scan_steam import games

print(f"Checking images for {len(games)} games...")
for g in games:
    appid = g["appid"]
    app_dir = os.path.join(cache_dir, appid)
    covers = []
    heroes = []
    logos = []
    other_imgs = []
    if os.path.exists(app_dir):
        for f in os.listdir(app_dir):
            fp = os.path.join(app_dir, f)
            if not os.path.isfile(fp):
                continue
            fl = f.lower()
            if "600x900" in fl or "cover" in fl or "box" in fl or "p." in fl:
                covers.append(fp)
            elif "hero" in fl:
                heroes.append(fp)
            elif "logo" in fl:
                logos.append(fp)
            elif fl.endswith(".jpg") or fl.endswith(".png"):
                # Check dimensions
                try:
                    with Image.open(fp) as im:
                        w, h = im.size
                        ratio = h / w if w > 0 else 0
                        if ratio > 1.2: # Vertical poster / cover!
                            covers.append(fp)
                        elif ratio < 0.6: # Wide banner / hero!
                            heroes.append(fp)
                        else:
                            other_imgs.append((fp, w, h))
                except:
                    pass

    print(f"[{appid}] {g['name']:<35} | Covers: {len(covers)} | Heroes: {len(heroes)} | Exists: {g['exists']}")
    if covers:
        print(f"    Cover: {covers[0]}")
    if heroes:
        print(f"    Hero:  {heroes[0]}")
