import os, re

vdf_path = r"C:\Program Files (x86)\Steam\steamapps\libraryfolders.vdf"
with open(vdf_path, "r", encoding="utf-8", errors="ignore") as f:
    text = f.read()

# Match library paths
paths = re.findall(r'"path"\s+"([^"]+)"', text)
print("Detected library paths from VDF:", paths)

# Test C# manifest reader logic
IGNORED = {"228980", "1352850", "480", "2483190", "3787240"}

valid_games = []
for p in paths:
    p = p.replace("\\\\", "\\")
    steamapps = os.path.join(p, "steamapps")
    if os.path.exists(steamapps):
        for fname in os.listdir(steamapps):
            if fname.startswith("appmanifest_") and fname.endswith(".acf"):
                manifest_path = os.path.join(steamapps, fname)
                try:
                    with open(manifest_path, "r", encoding="utf-8", errors="ignore") as f:
                        c = f.read()
                    appid_m = re.search(r'"appid"\s+"([^"]+)"', c)
                    name_m = re.search(r'"name"\s+"([^"]+)"', c)
                    installdir_m = re.search(r'"installdir"\s+"([^"]+)"', c)
                    lastplayed_m = re.search(r'"LastPlayed"\s+"([^"]+)"', c)
                    if not (appid_m and name_m and installdir_m):
                        continue
                    appid = appid_m.group(1)
                    name = name_m.group(1)
                    installdir = installdir_m.group(1)
                    lastplayed = int(lastplayed_m.group(1)) if lastplayed_m and lastplayed_m.group(1).isdigit() else 0
                    if appid in IGNORED or "Steamworks" in name or "Redistributable" in name:
                        continue
                    install_folder = os.path.join(steamapps, "common", installdir)
                    # UNINSTALL CHECK:
                    if not os.path.exists(install_folder):
                        print(f"Skipping UNINSTALLED game: {name} ({appid}) -> missing {install_folder}")
                        continue
                    valid_games.append((lastplayed, appid, name, install_folder))
                except Exception as ex:
                    pass

valid_games.sort(key=lambda x: x[0], reverse=True)
print(f"\nTotal Valid Installed Games: {len(valid_games)}")
for lp, aid, nm, fol in valid_games:
    print(f"[{aid}] {nm} (Played: {lp})")
