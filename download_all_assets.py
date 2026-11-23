import os, urllib.request

covers_dir = r"C:\Users\Filipe\AppData\Roaming\LipsGamehub\covers"
os.makedirs(covers_dir, exist_ok=True)

# Epic games to Steam AppIDs (for high res covers) or direct image URLs
epic_covers = {
    "Fortnite": [
        "https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/1091500/header.jpg", # fallback
        "https://cdn2.unrealengine.com/blade-2560x1440-2560x1440-d65757d55986.jpg"
    ],
    "SonicMania": "584400",
    "AlexKiddMWDX": "1333470",
    "HyperEchelon6vYY3": "1492540"
}

# Download Steam covers for Epic games
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

for app_name, steam_id in [("SonicMania", "584400"), ("AlexKiddMWDX", "1333470"), ("HyperEchelon6vYY3", "1492540"), ("Fortnite", None)]:
    cov_path = os.path.join(covers_dir, f"epic_{app_name}_cover.jpg")
    hero_path = os.path.join(covers_dir, f"epic_{app_name}_hero.jpg")
    if not os.path.exists(cov_path) and steam_id:
        url = f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{steam_id}/library_600x900.jpg"
        hero_url = f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{steam_id}/library_hero.jpg"
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=5) as resp:
                with open(cov_path, "wb") as f:
                    f.write(resp.read())
            print(f"Downloaded cover for Epic {app_name}")
            req_h = urllib.request.Request(hero_url, headers=headers)
            with urllib.request.urlopen(req_h, timeout=5) as resp:
                with open(hero_path, "wb") as f:
                    f.write(resp.read())
        except Exception as e:
            print(f"Error {app_name}: {e}")

# Download Fortnite cover from reliable CDN
fn_cov = os.path.join(covers_dir, "epic_Fortnite_cover.jpg")
fn_hero = os.path.join(covers_dir, "epic_Fortnite_hero.jpg")
if not os.path.exists(fn_cov):
    fn_urls = [
        "https://cdn1.epicgames.com/offer/fn/29BR_Launch_EGS_1200x1600_1200x1600-618d348a5814be0c4e7fb2fbdfb57262",
        "https://cdn1.epicgames.com/offer/fn/FNBR_28-00_C5S1_EGS_Launcher_Blade_2560x1440_2560x1440-a32057390a36",
        "https://cdn2.unrealengine.com/26br-battle-royale-egs-launcher-pdp-2560x1440-2560x1440-281b333a3627.jpg"
    ]
    for u in fn_urls:
        try:
            req = urllib.request.Request(u, headers=headers)
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = resp.read()
                if len(data) > 5000:
                    with open(fn_cov, "wb") as f:
                        f.write(data)
                    with open(fn_hero, "wb") as f:
                        f.write(data)
                    print("Downloaded Fortnite cover!")
                    break
        except Exception as e:
            pass

# Also check any missing Steam covers from the 30 games:
from audit_all_games import steam_games
for sg in steam_games:
    appid = sg["appid"]
    cov_path = os.path.join(covers_dir, f"{appid}_cover.jpg")
    hero_path = os.path.join(covers_dir, f"{appid}_hero.jpg")
    if not os.path.exists(cov_path):
        for u in [
            f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900.jpg",
            f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900_brazilian.jpg",
            f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg"
        ]:
            try:
                req = urllib.request.Request(u, headers=headers)
                with urllib.request.urlopen(req, timeout=4) as resp:
                    with open(cov_path, "wb") as f:
                        f.write(resp.read())
                    print(f"Downloaded cover for {sg['name']} ({appid})")
                    break
            except:
                pass

print("Asset downloads completed!")
