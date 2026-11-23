import os, json, re

# 1. EPIC GAMES
epic_games = []
epic_manifests = r'C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests'
if os.path.exists(epic_manifests):
    for f in os.listdir(epic_manifests):
        if f.endswith('.item'):
            fp = os.path.join(epic_manifests, f)
            with open(fp, 'r', encoding='utf-8', errors='ignore') as jf:
                d = json.load(jf)
            name = d.get('DisplayName', '')
            app = d.get('AppName', '')
            loc = d.get('InstallLocation', '')
            exe = d.get('LaunchExecutable', '')
            if 'Conteúdo' in name:
                continue
            if loc and os.path.exists(loc):
                full_exe = os.path.join(loc, exe) if exe else loc
                epic_games.append({
                    'name': name,
                    'app': app,
                    'loc': loc,
                    'exe': full_exe
                })

print(f"=== EPIC GAMES INSTALLED ({len(epic_games)}) ===")
for eg in epic_games:
    print(f"  {eg['name']} [{eg['app']}] -> {eg['loc']}")

# 2. STEAM GAMES
steam_libs = [
    r'C:\Program Files (x86)\Steam\steamapps',
    r'D:\SteamLibrary\steamapps',
    r'E:\SteamLibrary\steamapps',
    r'F:\SteamLibrary\steamapps'
]
steam_games = []
IGNORED = {'228980', '1352850', '480', '2483190', '3787240'}
for sl in steam_libs:
    if os.path.exists(sl):
        for f in os.listdir(sl):
            if f.startswith('appmanifest_') and f.endswith('.acf'):
                fp = os.path.join(sl, f)
                with open(fp, 'r', encoding='utf-8', errors='ignore') as mf:
                    c = mf.read()
                aid = re.search(r'"appid"\s+"([^"]+)"', c)
                nm = re.search(r'"name"\s+"([^"]+)"', c)
                idir = re.search(r'"installdir"\s+"([^"]+)"', c)
                lp = re.search(r'"LastPlayed"\s+"([^"]+)"', c)
                if aid and nm and idir:
                    appid = aid.group(1)
                    name = nm.group(1)
                    installdir = idir.group(1)
                    lastplayed = int(lp.group(1)) if lp and lp.group(1).isdigit() else 0
                    if appid in IGNORED or 'Steamworks' in name or 'Redistributable' in name:
                        continue
                    full_dir = os.path.join(sl, 'common', installdir)
                    if os.path.exists(full_dir):
                        steam_games.append({
                            'appid': appid,
                            'name': name,
                            'dir': full_dir,
                            'lastplayed': lastplayed
                        })

print(f"\n=== STEAM GAMES INSTALLED ({len(steam_games)}) ===")
steam_games.sort(key=lambda x: x['lastplayed'], reverse=True)
for sg in steam_games:
    print(f"  [{sg['appid']}] {sg['name']} (lastplayed: {sg['lastplayed']})")

print(f"\nTOTAL ALL PC GAMES: {len(epic_games) + len(steam_games)}")
