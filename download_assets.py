import os, urllib.request, time

covers_dir = r"C:\Users\Filipe\AppData\Roaming\LipsGamehub\covers"
os.makedirs(covers_dir, exist_ok=True)

from scan_steam import games

# Filter only games that actually exist on disk!
installed_games = [g for g in games if g["exists"]]
print(f"Total installed games to process: {len(installed_games)}")

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

for g in installed_games:
    appid = g["appid"]
    cover_dest = os.path.join(covers_dir, f"{appid}_cover.jpg")
    hero_dest = os.path.join(covers_dir, f"{appid}_hero.jpg")

    # 1. Download Cover if not already present
    if not os.path.exists(cover_dest) or os.path.getsize(cover_dest) < 1000:
        url = f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900.jpg"
        alt_url = f"https://cdn.akamai.steamstatic.com/steam/apps/{appid}/library_600x900.jpg"
        header_url = f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg"
        success = False
        for u in [url, alt_url, header_url]:
            try:
                req = urllib.request.Request(u, headers=headers)
                with urllib.request.urlopen(req, timeout=5) as resp:
                    if resp.status == 200:
                        data = resp.read()
                        if len(data) > 1000:
                            with open(cover_dest, "wb") as f:
                                f.write(data)
                            print(f"[OK] Downloaded cover for {g['name']} ({appid}) [{len(data)} bytes]")
                            success = True
                            break
            except Exception as e:
                pass
        if not success:
            print(f"[WARN] Could not find cover for {g['name']} ({appid})")

    # 2. Download Hero if not already present
    if not os.path.exists(hero_dest) or os.path.getsize(hero_dest) < 1000:
        url = f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{appid}/library_hero.jpg"
        alt_url = f"https://cdn.akamai.steamstatic.com/steam/apps/{appid}/library_hero.jpg"
        for u in [url, alt_url]:
            try:
                req = urllib.request.Request(u, headers=headers)
                with urllib.request.urlopen(req, timeout=5) as resp:
                    if resp.status == 200:
                        data = resp.read()
                        if len(data) > 1000:
                            with open(hero_dest, "wb") as f:
                                f.write(data)
                            print(f"[OK] Downloaded hero for {g['name']} ({appid}) [{len(data)} bytes]")
                            break
            except Exception as e:
                pass

print("Finished downloading game assets!")
