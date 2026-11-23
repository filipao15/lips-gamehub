import os, re

libs = [
    r'C:\Program Files (x86)\Steam\steamapps',
    r'D:\SteamLibrary\steamapps',
    r'E:\SteamLibrary\steamapps',
    r'F:\SteamLibrary\steamapps'
]

# Tools or runtimes to ignore
IGNORED_APPIDS = {"228980", "1352850", "480", "2483190", "3787240"} # Steamworks Common Redistributables, etc.

games = []
for lib in libs:
    if os.path.exists(lib):
        print(f"=== Checking {lib} ===")
        for fname in os.listdir(lib):
            if fname.startswith("appmanifest_") and fname.endswith(".acf"):
                path = os.path.join(lib, fname)
                try:
                    with open(path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    name_m = re.search(r'"name"\s+"([^"]+)"', content)
                    appid_m = re.search(r'"appid"\s+"([^"]+)"', content)
                    installdir_m = re.search(r'"installdir"\s+"([^"]+)"', content)
                    lastplayed_m = re.search(r'"LastPlayed"\s+"([^"]+)"', content)
                    bytes_m = re.search(r'"SizeOnDisk"\s+"([^"]+)"', content)
                    
                    name = name_m.group(1) if name_m else "Unknown"
                    appid = appid_m.group(1) if appid_m else "Unknown"
                    installdir = installdir_m.group(1) if installdir_m else ""
                    lastplayed = int(lastplayed_m.group(1)) if lastplayed_m and lastplayed_m.group(1).isdigit() else 0
                    size_bytes = int(bytes_m.group(1)) if bytes_m and bytes_m.group(1).isdigit() else 0

                    if appid in IGNORED_APPIDS or "Redistributable" in name or "Steamworks" in name:
                        continue

                    full_install = os.path.join(lib, "common", installdir)
                    exists = os.path.exists(full_install)
                    games.append({
                        "appid": appid,
                        "name": name,
                        "installdir": installdir,
                        "full_install": full_install,
                        "exists": exists,
                        "manifest_path": path,
                        "lastplayed": lastplayed,
                        "size_gb": round(size_bytes / (1024**3), 2)
                    })
                except Exception as e:
                    print(f"Error reading {fname}: {e}")

# Sort by last played descending
games.sort(key=lambda x: x["lastplayed"], reverse=True)

print(f"\nTotal games found: {len(games)}")
for g in games:
    print(f"AppID: {g['appid']:<8} | LastPlayed: {g['lastplayed']} | Exists: {g['exists']} | {g['size_gb']}GB | {g['name']}")
