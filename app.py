import os
import sys
import json
import time
import uuid
import glob
import re
import shutil
import socket
import urllib.parse
import subprocess
import webbrowser
import winreg
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler
from socketserver import ThreadingMixIn

BASE_DIR = Path(__file__).parent.resolve()
DATA_DIR = BASE_DIR / "data"
CACHE_DIR = BASE_DIR / "cache"
ICONS_DIR = CACHE_DIR / "icons"
COVERS_DIR = CACHE_DIR / "covers"
STATIC_DIR = BASE_DIR / "static"

for d in (DATA_DIR, CACHE_DIR, ICONS_DIR, COVERS_DIR, STATIC_DIR):
    d.mkdir(parents=True, exist_ok=True)

DB_FILE = DATA_DIR / "library.json"

# Featured 6 shortcuts requested by the user
FEATURED_SHORTCUTS = [
    {
        "path": r"c:\Users\Filipe\Desktop\Mario Kart World.lnk",
        "default_type": "game",
        "platform": "Switch 2 / Recomp",
        "category": "Jogos em Destaque",
        "featured": True,
        "badge": "Recomp / Switch 2",
        "accent": "#e60012",
    },
    {
        "path": r"c:\Users\Filipe\Desktop\Donkey Kong Bananza.lnk",
        "default_type": "game",
        "platform": "Switch 2 / PC",
        "category": "Jogos em Destaque",
        "featured": True,
        "badge": "Switch 2",
        "accent": "#f59e0b",
    },
    {
        "path": r"c:\Users\Filipe\Desktop\AstroHybrid.lnk",
        "default_type": "emulator",
        "platform": "Emulador PS5 (AstroBot)",
        "category": "Emuladores",
        "featured": True,
        "badge": "Emulador PS5",
        "accent": "#3b82f6",
    },
    {
        "path": r"c:\Users\Filipe\Desktop\Lichii Switch 2.lnk",
        "default_type": "emulator",
        "platform": "Emulador Nintendo Switch 2",
        "category": "Emuladores",
        "featured": True,
        "badge": "Emulador Switch 2",
        "accent": "#ec4899",
    },
    {
        "path": r"c:\Users\Filipe\Desktop\SMS Launcher.lnk",
        "default_type": "emulator",
        "platform": "SMS Launcher",
        "category": "Emuladores",
        "featured": True,
        "badge": "Launcher / Emulador",
        "accent": "#10b981",
    },
    {
        "path": r"c:\Users\Filipe\Desktop\Hookshot.lnk",
        "default_type": "emulator",
        "platform": "N64 / Zelda Recomp",
        "category": "Emuladores",
        "featured": True,
        "badge": "Emulador / Recomp",
        "accent": "#8b5cf6",
    },
]

EMULATOR_KEYWORDS = [
    "astrohybrid", "lichii", "sms launcher", "hookshot", "ryujinx",
    "kyty", "recomplauncher", "ldplayer", "ldmultiplayer", "gameloop",
    "bluestacks", "hd-player", "dega", "yuzu", "cemu", "rpcs3", "pcsx2",
    "dolphin", "retroarch", "duckstation", "ppsspp", "xenia", "shadps4",
    "citra", "eden", "sudachi", "suyu"
]

SKIP_SHORTCUT_NAMES = {
    "capcut", "codeblocks", "crystaldiskinfo", "gemini", "bot.py - atalho",
    "painel do meu clone", "artcraft launcher", "luatools", "paradox launcher v2",
    "ea"
}

STEAM_SKIP_APPIDS = {"228980", "480"}


def get_steam_path():
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        val, _ = winreg.QueryValueEx(key, "SteamPath")
        winreg.CloseKey(key)
        if val and os.path.exists(val):
            return Path(val)
    except Exception:
        pass
    default = Path(r"C:\Program Files (x86)\Steam")
    return default if default.exists() else None


def resolve_lnk_batch(lnk_paths):
    """Resolve multiple .lnk files in one fast PowerShell call and extract icons to PNG."""
    valid_paths = [str(p) for p in lnk_paths if os.path.exists(p)]
    if not valid_paths:
        return {}

    paths_json = json.dumps(valid_paths)
    icons_dir_str = str(ICONS_DIR).replace("\\", "\\\\")

    ps_script = f"""
    Add-Type -AssemblyName System.Drawing
    $sh = New-Object -ComObject WScript.Shell
    $paths = ConvertFrom-Json '{paths_json.replace("'", "''")}'
    $out = @()
    foreach ($p in $paths) {{
        if (Test-Path $p) {{
            try {{
                $sc = $sh.CreateShortcut($p)
                $target = $sc.TargetPath
                $args = $sc.Arguments
                $workDir = $sc.WorkingDirectory
                $iconLoc = $sc.IconLocation
                $iconFile = ""
                if ($iconLoc -and $iconLoc -ne ",0") {{
                    $parts = $iconLoc -split ","
                    if ($parts[0] -and (Test-Path $parts[0])) {{
                        $iconFile = $parts[0]
                    }}
                }}
                $safeName = [System.BitConverter]::ToString([System.Security.Cryptography.MD5]::Create().ComputeHash([System.Text.Encoding]::UTF8.GetBytes($p.ToLower()))).Replace("-","").ToLower()
                $pngOut = Join-Path "{icons_dir_str}" ($safeName + ".png")
                if (-not (Test-Path $pngOut)) {{
                    $srcForIcon = if ($iconFile -and (Test-Path $iconFile)) {{ $iconFile }} elseif ($target -and (Test-Path $target)) {{ $target }} else {{ $p }}
                    try {{
                        $ico = [System.Drawing.Icon]::ExtractAssociatedIcon($srcForIcon)
                        if ($ico) {{
                            $bmp = $ico.ToBitmap()
                            $bmp.Save($pngOut, [System.Drawing.Imaging.ImageFormat]::Png)
                            $bmp.Dispose()
                            $ico.Dispose()
                        }}
                    }} catch {{}}
                }}
                $out += [PSCustomObject]@{{
                    LnkPath = $p
                    TargetPath = $target
                    Arguments = $args
                    WorkingDirectory = $workDir
                    IconLocation = $iconLoc
                    ExtractedIcon = if (Test-Path $pngOut) {{ ($safeName + ".png") }} else {{ "" }}
                }}
            }} catch {{}}
        }}
    }}
    ConvertTo-Json @($out) -Compress
    """
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            capture_output=True, text=True, timeout=20, encoding="utf-8", errors="replace"
        )
        if res.returncode == 0 and res.stdout.strip():
            data = json.loads(res.stdout.strip())
            if isinstance(data, dict):
                data = [data]
            return {item["LnkPath"].lower(): item for item in data if "LnkPath" in item}
    except Exception as e:
        print(f"Warning resolving lnks: {e}")
    return {}


def extract_exe_icons_batch(exe_paths):
    """Extract icons for arbitrary .exe files to ICONS_DIR."""
    valid_paths = [str(p) for p in set(exe_paths) if p and os.path.exists(p)]
    if not valid_paths:
        return {}
    paths_json = json.dumps(valid_paths)
    icons_dir_str = str(ICONS_DIR).replace("\\", "\\\\")
    ps_script = f"""
    Add-Type -AssemblyName System.Drawing
    $paths = ConvertFrom-Json '{paths_json.replace("'", "''")}'
    $out = @()
    foreach ($p in $paths) {{
        if (Test-Path $p) {{
            $safeName = [System.BitConverter]::ToString([System.Security.Cryptography.MD5]::Create().ComputeHash([System.Text.Encoding]::UTF8.GetBytes($p.ToLower()))).Replace("-","").ToLower()
            $pngOut = Join-Path "{icons_dir_str}" ($safeName + ".png")
            if (-not (Test-Path $pngOut)) {{
                try {{
                    $ico = [System.Drawing.Icon]::ExtractAssociatedIcon($p)
                    if ($ico) {{
                        $bmp = $ico.ToBitmap()
                        $bmp.Save($pngOut, [System.Drawing.Imaging.ImageFormat]::Png)
                        $bmp.Dispose()
                        $ico.Dispose()
                    }}
                }} catch {{}}
            }}
            if (Test-Path $pngOut) {{
                $out += [PSCustomObject]@{{ ExePath = $p; IconPng = ($safeName + ".png") }}
            }}
        }}
    }}
    ConvertTo-Json @($out) -Compress
    """
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            capture_output=True, text=True, timeout=15, encoding="utf-8", errors="replace"
        )
        if res.returncode == 0 and res.stdout.strip():
            data = json.loads(res.stdout.strip())
            if isinstance(data, dict):
                data = [data]
            return {item["ExePath"].lower(): item["IconPng"] for item in data if "ExePath" in item}
    except Exception:
        pass
    return {}


def find_steam_artwork(steam_path: Path, appid: str):
    """Find local Steam cached images for an AppID, with CDN fallback URLs."""
    result = {
        "cover": f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900.jpg",
        "header": f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg",
        "hero": f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/library_hero.jpg",
        "logo": f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/logo.png",
    }
    if not steam_path:
        return result

    cache_dir = steam_path / "appcache" / "librarycache" / str(appid)
    if not cache_dir.exists():
        return result

    # Search inside cache_dir and 1 level of hash subdirectories
    candidates = list(cache_dir.glob("*"))
    for sub in list(candidates):
        if sub.is_dir():
            candidates.extend(sub.glob("*"))

    for f in candidates:
        if not f.is_file():
            continue
        name = f.name.lower()
        rel_url = f"/api/local-image?path={urllib.parse.quote(str(f))}"
        if name in ("library_600x900.jpg", "library_capsule.jpg", "library_600x900_2x.jpg"):
            result["cover"] = rel_url
        elif name in ("library_header.jpg", "header.jpg"):
            result["header"] = rel_url
        elif name == "library_hero.jpg":
            result["hero"] = rel_url
        elif name == "logo.png":
            result["logo"] = rel_url

    return result


def scan_steam_games():
    steam_path = get_steam_path()
    games = {}
    if not steam_path:
        return games

    lib_folders = [steam_path]
    vdf_file = steam_path / "steamapps" / "libraryfolders.vdf"
    if vdf_file.exists():
        try:
            content = vdf_file.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(r'"path"\s+"([^"]+)"', content):
                raw_p = m.group(1).replace("\\\\", "\\")
                p = Path(raw_p)
                if p not in lib_folders:
                    lib_folders.append(p)
        except Exception:
            pass

    for lib in lib_folders:
        sa = lib / "steamapps"
        if not sa.exists():
            continue
        for acf in sa.glob("appmanifest_*.acf"):
            try:
                txt = acf.read_text(encoding="utf-8", errors="ignore")
                appid_m = re.search(r'"appid"\s+"(\d+)"', txt)
                name_m = re.search(r'"name"\s+"([^"]+)"', txt)
                installdir_m = re.search(r'"installdir"\s+"([^"]+)"', txt)
                size_m = re.search(r'"SizeOnDisk"\s+"(\d+)"', txt)
                if not appid_m or not name_m:
                    continue
                appid = appid_m.group(1)
                if appid in STEAM_SKIP_APPIDS:
                    continue
                name = name_m.group(1)
                install_dir = str(sa / "common" / installdir_m.group(1)) if installdir_m else str(sa)
                size_bytes = int(size_m.group(1)) if size_m else 0
                art = find_steam_artwork(steam_path, appid)

                item_id = f"steam_{appid}"
                games[item_id] = {
                    "id": item_id,
                    "title": name,
                    "type": "game",
                    "source": "steam",
                    "platform": "Steam",
                    "category": "Steam",
                    "appid": appid,
                    "launch_type": "uri",
                    "launch_target": f"steam://rungameid/{appid}",
                    "working_dir": install_dir,
                    "install_dir": install_dir,
                    "size_bytes": size_bytes,
                    "installed": True,
                    "featured": False,
                    "favorite": False,
                    "cover": art["cover"],
                    "header": art["header"],
                    "hero": art["hero"],
                    "logo": art["logo"],
                    "icon": art["cover"],
                    "badge": "Steam",
                    "accent": "#1b2838",
                    "play_count": 0,
                    "last_played": None,
                }
            except Exception:
                pass

    return games


def scan_epic_games():
    games = {}
    manifests_dir = Path(r"C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests")
    exe_list = []
    raw_items = []

    if manifests_dir.exists():
        for mf in manifests_dir.glob("*.item"):
            try:
                data = json.loads(mf.read_text(encoding="utf-8", errors="ignore"))
                launch_exe = data.get("LaunchExecutable", "").strip()
                if not launch_exe:
                    # Skip DLC/add-on content items without an executable
                    continue
                display_name = data.get("DisplayName", mf.stem)
                install_loc = data.get("InstallLocation", "")
                app_name = data.get("AppName", "")
                cat_ns = data.get("CatalogNamespace", "")
                cat_id = data.get("CatalogItemId", "")
                full_exe = str(Path(install_loc) / launch_exe) if install_loc else ""
                if full_exe and os.path.exists(full_exe):
                    exe_list.append(full_exe)

                if cat_ns and cat_id and app_name:
                    uri = f"com.epicgames.launcher://apps/{cat_ns}%3A{cat_id}%3A{app_name}?action=launch&silent=true"
                elif app_name:
                    uri = f"com.epicgames.launcher://apps/{app_name}?action=launch&silent=true"
                else:
                    uri = full_exe

                raw_items.append({
                    "app_name": app_name or display_name,
                    "title": display_name,
                    "install_dir": install_loc,
                    "full_exe": full_exe,
                    "uri": uri,
                    "size_bytes": int(data.get("InstallSize", 0) or 0),
                })
            except Exception:
                pass

    exe_icons = extract_exe_icons_batch(exe_list)
    for it in raw_items:
        item_id = f"epic_{re.sub(r'[^a-zA-Z0-9_]', '_', it['app_name']).lower()}"
        icon_png = exe_icons.get(it["full_exe"].lower(), "")
        icon_url = f"/api/icon/{icon_png}" if icon_png else ""
        games[item_id] = {
            "id": item_id,
            "title": it["title"],
            "type": "game",
            "source": "epic",
            "platform": "Epic Games",
            "category": "Epic Games",
            "launch_type": "uri" if it["uri"].startswith("com.epicgames") else "exe",
            "launch_target": it["uri"],
            "exe_path": it["full_exe"],
            "working_dir": it["install_dir"],
            "install_dir": it["install_dir"],
            "size_bytes": it["size_bytes"],
            "installed": True,
            "featured": False,
            "favorite": False,
            "cover": icon_url,
            "header": icon_url,
            "hero": "",
            "icon": icon_url,
            "badge": "Epic Games",
            "accent": "#2a2a2a",
            "play_count": 0,
            "last_played": None,
        }

    return games


def scan_url_shortcuts(existing_steam, existing_epic):
    """Scan .url files on Desktop and Desktop\\JOGOS for Steam, Epic, and Ubisoft shortcuts."""
    steam_path = get_steam_path()
    desktop = Path(r"c:\Users\Filipe\Desktop")
    search_dirs = [desktop, desktop / "JOGOS"]
    extra_items = {}
    exe_to_extract = []
    pending_epic_urls = []

    for d in search_dirs:
        if not d.exists():
            continue
        for url_file in d.glob("*.url"):
            try:
                txt = url_file.read_text(encoding="utf-8", errors="ignore")
                url_m = re.search(r"^URL=(.+)$", txt, re.MULTILINE)
                icon_m = re.search(r"^IconFile=(.+)$", txt, re.MULTILINE)
                if not url_m:
                    continue
                url_val = url_m.group(1).strip()
                icon_file = icon_m.group(1).strip() if icon_m else ""
                title = url_file.stem

                if url_val.startswith("steam://rungameid/"):
                    appid = url_val.split("/")[-1].strip()
                    item_id = f"steam_{appid}"
                    if item_id in existing_steam or item_id in extra_items:
                        continue
                    art = find_steam_artwork(steam_path, appid)
                    extra_items[item_id] = {
                        "id": item_id,
                        "title": title,
                        "type": "game",
                        "source": "steam",
                        "platform": "Steam",
                        "category": "Steam",
                        "appid": appid,
                        "launch_type": "uri",
                        "launch_target": url_val,
                        "working_dir": str(url_file.parent),
                        "install_dir": "",
                        "size_bytes": 0,
                        "installed": True,
                        "featured": False,
                        "favorite": False,
                        "cover": art["cover"],
                        "header": art["header"],
                        "hero": art["hero"],
                        "logo": art["logo"],
                        "icon": art["cover"],
                        "badge": "Steam",
                        "accent": "#1b2838",
                        "play_count": 0,
                        "last_played": None,
                    }
                elif url_val.startswith("com.epicgames.launcher://"):
                    # Check if already in existing_epic by title
                    norm_title = re.sub(r"[^a-z0-9]", "", title.lower())
                    if any(re.sub(r"[^a-z0-9]", "", g["title"].lower()) == norm_title for g in existing_epic.values()):
                        continue
                    if icon_file and os.path.exists(icon_file):
                        exe_to_extract.append(icon_file)
                    pending_epic_urls.append((title, url_val, icon_file, str(url_file.parent)))
                elif url_val.startswith("uplay://"):
                    if "map editor" in title.lower():
                        continue
                    item_id = f"ubisoft_{re.sub(r'[^a-z0-9]', '_', title.lower())}"
                    if icon_file and os.path.exists(icon_file):
                        exe_to_extract.append(icon_file)
                    pending_epic_urls.append((title, url_val, icon_file, str(url_file.parent)))
            except Exception:
                pass

    exe_icons = extract_exe_icons_batch(exe_to_extract)
    for title, url_val, icon_file, parent_dir in pending_epic_urls:
        is_ubi = url_val.startswith("uplay://")
        prefix = "ubisoft" if is_ubi else "epic"
        item_id = f"{prefix}_{re.sub(r'[^a-z0-9]', '_', title.lower())}"
        if item_id in extra_items:
            continue
        icon_png = exe_icons.get(icon_file.lower(), "") if icon_file else ""
        icon_url = f"/api/icon/{icon_png}" if icon_png else ""
        extra_items[item_id] = {
            "id": item_id,
            "title": title,
            "type": "game",
            "source": "ubisoft" if is_ubi else "epic",
            "platform": "Ubisoft Connect" if is_ubi else "Epic Games",
            "category": "Jogos PC" if is_ubi else "Epic Games",
            "launch_type": "uri",
            "launch_target": url_val,
            "exe_path": icon_file,
            "working_dir": parent_dir,
            "install_dir": str(Path(icon_file).parent) if icon_file else "",
            "size_bytes": 0,
            "installed": True,
            "featured": False,
            "favorite": False,
            "cover": icon_url,
            "header": icon_url,
            "hero": "",
            "icon": icon_url,
            "badge": "Ubisoft" if is_ubi else "Epic Games",
            "accent": "#0070ff" if is_ubi else "#2a2a2a",
            "play_count": 0,
            "last_played": None,
        }

    return extra_items


def find_custom_cover(target_path: str, icon_loc: str, title: str):
    """Check if RecompLauncher covers or local folder covers exist."""
    recomp_covers = Path(r"C:\Users\Filipe\AppData\Roaming\com.recomplauncher.app\covers")
    t_lower = title.lower()
    if "mario kart world" in t_lower and (recomp_covers / "mkw-recomp-icon-list.png").exists():
        return f"/api/local-image?path={urllib.parse.quote(str(recomp_covers / 'mkw-recomp-icon-list.png'))}"
    if ("hookshot" in t_lower or "zelda" in t_lower) and (recomp_covers / "hookshot-icon-list.png").exists():
        return f"/api/local-image?path={urllib.parse.quote(str(recomp_covers / 'hookshot-icon-list.png'))}"
    if icon_loc:
        ico_file = icon_loc.split(",")[0].strip()
        if ico_file.lower().endswith(".png") and os.path.exists(ico_file):
            return f"/api/local-image?path={urllib.parse.quote(ico_file)}"
    return ""


def scan_lnk_shortcuts():
    desktop = Path(r"c:\Users\Filipe\Desktop")
    jogos_dir = desktop / "JOGOS"

    featured_map = {it["path"].lower(): it for it in FEATURED_SHORTCUTS}
    all_lnk_paths = [it["path"] for it in FEATURED_SHORTCUTS]

    for folder in (desktop, jogos_dir):
        if folder.exists():
            for f in folder.glob("*.lnk"):
                if str(f).lower() not in [p.lower() for p in all_lnk_paths]:
                    all_lnk_paths.append(str(f))

    resolved = resolve_lnk_batch(all_lnk_paths)
    items = {}
    seen_targets = set()

    for lnk_str in all_lnk_paths:
        key = lnk_str.lower()
        info = resolved.get(key)
        if not info:
            continue
        p = Path(lnk_str)
        raw_title = p.stem.replace(" - Atalho", "").strip()
        if raw_title.lower() in SKIP_SHORTCUT_NAMES and key not in featured_map:
            continue

        target = info.get("TargetPath", "")
        if not target and key not in featured_map:
            continue

        # Avoid duplicate targets (except featured shortcuts which always stay)
        target_norm = target.lower() if target else key
        if key not in featured_map:
            if target_norm in seen_targets:
                continue
            if "hydra.exe" in target_norm or "teste.exe" in target_norm:
                continue
        seen_targets.add(target_norm)

        feat = featured_map.get(key)
        combined_check = f"{raw_title} {target}".lower()
        is_emulator = feat["default_type"] == "emulator" if feat else any(k in combined_check for k in EMULATOR_KEYWORDS)

        # Special case: Mario Kart World, Zelda Ocarina of Time, Donkey Kong Bananza, AstroBot, and Free Fire are games
        if any(g in raw_title.lower() for g in ("mario kart", "zelda", "donkey kong", "astrobot", "free fire")):
            is_emulator = False

        item_type = feat["default_type"] if feat else ("emulator" if is_emulator else "game")
        source = "emulator" if item_type == "emulator" else "local"

        icon_png = info.get("ExtractedIcon", "")
        icon_url = f"/api/icon/{icon_png}" if icon_png else ""
        custom_cover = find_custom_cover(target, info.get("IconLocation", ""), raw_title)
        cover_url = custom_cover or icon_url

        item_id = f"lnk_{re.sub(r'[^a-z0-9]', '_', raw_title.lower())}"
        items[item_id] = {
            "id": item_id,
            "title": raw_title,
            "type": item_type,
            "source": source,
            "platform": feat["platform"] if feat else ("Emulador" if is_emulator else "PC / Atalho"),
            "category": feat["category"] if feat else ("Emuladores" if is_emulator else "Jogos PC"),
            "launch_type": "lnk",
            "launch_target": str(p),
            "exe_path": target,
            "arguments": info.get("Arguments", ""),
            "working_dir": info.get("WorkingDirectory", "") or (str(Path(target).parent) if target else ""),
            "install_dir": str(Path(target).parent) if target else "",
            "size_bytes": 0,
            "installed": os.path.exists(target) if target else os.path.exists(str(p)),
            "featured": bool(feat and feat.get("featured")),
            "favorite": bool(feat and feat.get("featured")),
            "cover": cover_url,
            "header": cover_url,
            "hero": "",
            "icon": icon_url or cover_url,
            "badge": feat["badge"] if feat else ("Emulador" if is_emulator else "PC Local"),
            "accent": feat["accent"] if feat else ("#8b5cf6" if is_emulator else "#3b82f6"),
            "play_count": 0,
            "last_played": None,
        }

    # Also check Dega Master System Emulator folder inside Desktop\JOGOS if present
    dega_exe = desktop / "JOGOS" / "mastersystem_roms+emulador" / "ALL MASTER SYSTEM ROMS + EMULADOR" / "EMULADOR (DEGA)" / "dega.exe"
    if dega_exe.exists():
        exe_icons = extract_exe_icons_batch([str(dega_exe)])
        icon_png = exe_icons.get(str(dega_exe).lower(), "")
        icon_url = f"/api/icon/{icon_png}" if icon_png else ""
        items["emu_dega_sms"] = {
            "id": "emu_dega_sms",
            "title": "Dega (Master System + ROMs)",
            "type": "emulator",
            "source": "emulator",
            "platform": "Sega Master System",
            "category": "Emuladores",
            "launch_type": "exe",
            "launch_target": str(dega_exe),
            "exe_path": str(dega_exe),
            "arguments": "",
            "working_dir": str(dega_exe.parent),
            "install_dir": str(dega_exe.parent),
            "size_bytes": 0,
            "installed": True,
            "featured": False,
            "favorite": False,
            "cover": icon_url,
            "header": icon_url,
            "hero": "",
            "icon": icon_url,
            "badge": "Master System",
            "accent": "#ef4444",
            "play_count": 0,
            "last_played": None,
        }

    return items


def build_or_sync_library(force_rescan=False):
    existing = {}
    if DB_FILE.exists() and not force_rescan:
        try:
            saved = json.loads(DB_FILE.read_text(encoding="utf-8"))
            if isinstance(saved, list) and len(saved) > 0:
                return saved
        except Exception:
            pass

    if DB_FILE.exists():
        try:
            for item in json.loads(DB_FILE.read_text(encoding="utf-8")):
                existing[item["id"]] = item
        except Exception:
            pass

    print("Escaneando biblioteca (Atalhos, Emuladores, Steam e Epic Games)...")
    lnk_items = scan_lnk_shortcuts()
    steam_items = scan_steam_games()
    epic_items = scan_epic_games()
    url_items = scan_url_shortcuts(steam_items, epic_items)

    merged = {}
    for collection in (lnk_items, steam_items, epic_items, url_items):
        for item_id, item in collection.items():
            if item_id in existing:
                old = existing[item_id]
                # Preserve user customizations
                for k in ("favorite", "featured", "play_count", "last_played", "title", "type", "category", "platform", "notes", "custom_cover"):
                    if k in old and old[k] is not None:
                        item[k] = old[k]
                if old.get("custom_cover"):
                    item["cover"] = old["custom_cover"]
            merged[item_id] = item

    # Keep manually added custom items
    for item_id, old in existing.items():
        if item_id.startswith("custom_") and item_id not in merged:
            merged[item_id] = old

    result_list = list(merged.values())
    # Sort: Featured first, then Favorites, then alphabetically
    result_list.sort(key=lambda x: (not x.get("featured", False), not x.get("favorite", False), x.get("title", "").lower()))
    save_library(result_list)
    return result_list


def save_library(items):
    DB_FILE.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")


def launch_item(item):
    ltype = item.get("launch_type", "exe")
    target = item.get("launch_target", "")
    work_dir = item.get("working_dir", "") or None
    args = item.get("arguments", "")

    if not target:
        return False, "Caminho de execução vazio."

    try:
        if ltype == "uri" or target.startswith(("steam://", "com.epicgames.launcher://", "uplay://")):
            os.startfile(target)
            return True, f"Iniciando {item.get('title')} via {item.get('platform')}..."
        elif ltype == "lnk" or target.lower().endswith(".lnk"):
            if os.path.exists(target):
                os.startfile(target)
                return True, f"Iniciando atalho: {item.get('title')}..."
            elif item.get("exe_path") and os.path.exists(item["exe_path"]):
                subprocess.Popen(
                    [item["exe_path"]] + ([args] if args else []),
                    cwd=work_dir if (work_dir and os.path.exists(work_dir)) else str(Path(item["exe_path"]).parent),
                    creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
                )
                return True, f"Iniciando executável: {item.get('title')}..."
            else:
                return False, f"Arquivo não encontrado: {target}"
        else:
            if not os.path.exists(target):
                return False, f"Executável não encontrado: {target}"
            cmd = [target]
            if args:
                cmd.extend(args.split())
            cwd = work_dir if (work_dir and os.path.exists(work_dir)) else str(Path(target).parent)
            subprocess.Popen(
                cmd,
                cwd=cwd,
                creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
            )
            return True, f"Executando {item.get('title')}..."
    except Exception as e:
        return False, f"Erro ao iniciar: {str(e)}"


def open_item_folder(item):
    exe_path = item.get("exe_path") or item.get("launch_target", "")
    install_dir = item.get("install_dir") or item.get("working_dir", "")
    if exe_path and os.path.exists(exe_path) and not exe_path.startswith(("steam://", "com.epicgames")):
        subprocess.Popen(["explorer.exe", f"/select,{os.path.normpath(exe_path)}"])
        return True, "Pasta aberta no Windows Explorer."
    elif install_dir and os.path.exists(install_dir):
        os.startfile(install_dir)
        return True, "Pasta aberta no Windows Explorer."
    return False, "Pasta local não encontrada para este item."


def pick_file_dialog(file_type="exe"):
    """Open native Windows File Dialog to pick an executable, shortcut, or image."""
    if file_type == "image":
        flt = "Imagens (*.png;*.jpg;*.jpeg;*.webp;*.ico)|*.png;*.jpg;*.jpeg;*.webp;*.ico|Todos os arquivos (*.*)|*.*"
        title = "Selecionar Capa ou Ícone"
    else:
        flt = "Jogos, Emuladores e Atalhos (*.exe;*.lnk;*.url;*.bat)|*.exe;*.lnk;*.url;*.bat|Todos os arquivos (*.*)|*.*"
        title = "Selecionar Jogo, Emulador ou Atalho"

    ps = f"""
    Add-Type -AssemblyName System.Windows.Forms
    $f = New-Object System.Windows.Forms.OpenFileDialog
    $f.Title = "{title}"
    $f.Filter = "{flt}"
    $f.InitialDirectory = [Environment]::GetFolderPath('Desktop')
    if ($f.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {{
        Write-Output $f.FileName
    }}
    """
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
            capture_output=True, text=True, timeout=120, encoding="utf-8"
        )
        return res.stdout.strip()
    except Exception:
        return ""


def create_desktop_shortcut():
    """Create a shortcut on the user's Desktop to launch Nexus Game Hub."""
    desktop = Path(r"c:\Users\Filipe\Desktop")
    lnk_path = desktop / "Nexus Hub.lnk"
    exe_path = BASE_DIR / "NexusHub.exe"
    ico_path = BASE_DIR / "nexus.ico"
    target = str(exe_path) if exe_path.exists() else "wscript.exe"
    args = "" if exe_path.exists() else f'"{str(BASE_DIR / "Iniciar_Nexus_Hub.vbs")}"'
    icon_loc = f"{str(ico_path)},0" if ico_path.exists() else "shell32.dll,13"
    ps = f"""
    $sh = New-Object -ComObject WScript.Shell
    $sc = $sh.CreateShortcut("{str(lnk_path)}")
    $sc.TargetPath = "{target}"
    $sc.Arguments = '{args}'
    $sc.WorkingDirectory = "{str(BASE_DIR)}"
    $sc.Description = "Organizador de Jogos e Emuladores (Steam, Epic Games e Emuladores)"
    $sc.IconLocation = "{icon_loc}"
    $sc.Save()
    """
    try:
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps], check=True, timeout=10)
        return True, f"Atalho criado na Área de Trabalho: {lnk_path.name}"
    except Exception as e:
        return False, str(e)


class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


class HubRequestHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # Keep console clean

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            index_file = STATIC_DIR / "index.html"
            if index_file.exists():
                content = index_file.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(content)))
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                self.wfile.write(content)
                return

        if path == "/api/library":
            force = qs.get("rescan", ["0"])[0] == "1"
            items = build_or_sync_library(force_rescan=force)
            self.send_json({"ok": True, "items": items})
            return

        if path.startswith("/api/icon/"):
            icon_name = os.path.basename(path[len("/api/icon/"):])
            icon_file = ICONS_DIR / icon_name
            if icon_file.exists():
                data = icon_file.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "public, max-age=86400")
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_error(404)
            return

        if path == "/api/local-image":
            img_path = qs.get("path", [""])[0]
            if img_path and os.path.exists(img_path) and os.path.isfile(img_path):
                ext = Path(img_path).suffix.lower()
                mime = {
                    ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg",
                    ".png": "image/png",
                    ".webp": "image/webp",
                    ".ico": "image/x-icon",
                    ".bmp": "image/bmp",
                }.get(ext, "application/octet-stream")
                try:
                    data = Path(img_path).read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", mime)
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Cache-Control", "public, max-age=3600")
                    self.end_headers()
                    self.wfile.write(data)
                    return
                except Exception:
                    pass
            self.send_error(404)
            return

        if path == "/api/pick-file":
            ftype = qs.get("type", ["exe"])[0]
            chosen = pick_file_dialog(ftype)
            info = {}
            if chosen and chosen.lower().endswith(".lnk"):
                res = resolve_lnk_batch([chosen]).get(chosen.lower(), {})
                info = res
            elif chosen and chosen.lower().endswith(".exe"):
                icons = extract_exe_icons_batch([chosen])
                icon_png = icons.get(chosen.lower(), "")
                if icon_png:
                    info["ExtractedIcon"] = icon_png
            self.send_json({"ok": True, "path": chosen, "info": info})
            return

        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}

        if path == "/api/launch":
            item_id = body.get("id")
            items = build_or_sync_library(False)
            target_item = next((x for x in items if x["id"] == item_id), None)
            if not target_item:
                self.send_json({"ok": False, "message": "Item não encontrado."}, 404)
                return
            ok, msg = launch_item(target_item)
            if ok:
                target_item["play_count"] = int(target_item.get("play_count", 0) or 0) + 1
                target_item["last_played"] = int(time.time())
                save_library(items)
            self.send_json({"ok": ok, "message": msg, "item": target_item})
            return

        if path == "/api/open-folder":
            item_id = body.get("id")
            items = build_or_sync_library(False)
            target_item = next((x for x in items if x["id"] == item_id), None)
            if not target_item:
                self.send_json({"ok": False, "message": "Item não encontrado."}, 404)
                return
            ok, msg = open_item_folder(target_item)
            self.send_json({"ok": ok, "message": msg})
            return

        if path == "/api/toggle-favorite":
            item_id = body.get("id")
            items = build_or_sync_library(False)
            target_item = next((x for x in items if x["id"] == item_id), None)
            if not target_item:
                self.send_json({"ok": False, "message": "Item não encontrado."}, 404)
                return
            target_item["favorite"] = not bool(target_item.get("favorite", False))
            save_library(items)
            self.send_json({"ok": True, "favorite": target_item["favorite"], "item": target_item})
            return

        if path == "/api/save-item":
            items = build_or_sync_library(False)
            item_data = body.get("item", {})
            item_id = item_data.get("id")

            # Resolve .lnk or .exe icon if needed
            target_p = item_data.get("launch_target", "")
            icon_url = item_data.get("icon", "")
            cover_url = item_data.get("cover", "")
            if item_data.get("custom_cover_path"):
                cpath = item_data["custom_cover_path"]
                if os.path.exists(cpath):
                    cover_url = f"/api/local-image?path={urllib.parse.quote(cpath)}"
                    item_data["custom_cover"] = cover_url

            if target_p and os.path.exists(target_p):
                if target_p.lower().endswith(".lnk"):
                    res = resolve_lnk_batch([target_p]).get(target_p.lower(), {})
                    if res.get("ExtractedIcon") and not icon_url:
                        icon_url = f"/api/icon/{res['ExtractedIcon']}"
                    if not item_data.get("exe_path"):
                        item_data["exe_path"] = res.get("TargetPath", "")
                    if not item_data.get("working_dir"):
                        item_data["working_dir"] = res.get("WorkingDirectory", "")
                elif target_p.lower().endswith(".exe") and not icon_url:
                    icons = extract_exe_icons_batch([target_p])
                    if icons.get(target_p.lower()):
                        icon_url = f"/api/icon/{icons[target_p.lower()]}"

            if not cover_url and icon_url:
                cover_url = icon_url

            existing_item = next((x for x in items if x["id"] == item_id), None)
            if existing_item:
                existing_item.update({
                    "title": item_data.get("title", existing_item["title"]),
                    "type": item_data.get("type", existing_item["type"]),
                    "platform": item_data.get("platform", existing_item.get("platform", "PC")),
                    "category": item_data.get("category", existing_item.get("category", "Jogos PC")),
                    "launch_target": target_p or existing_item["launch_target"],
                    "arguments": item_data.get("arguments", existing_item.get("arguments", "")),
                    "working_dir": item_data.get("working_dir", existing_item.get("working_dir", "")),
                    "featured": bool(item_data.get("featured", existing_item.get("featured", False))),
                    "favorite": bool(item_data.get("favorite", existing_item.get("favorite", False))),
                    "badge": item_data.get("badge", existing_item.get("badge", "PC")),
                    "cover": cover_url or existing_item.get("cover", ""),
                    "custom_cover": item_data.get("custom_cover", existing_item.get("custom_cover", "")),
                })
                save_library(items)
                self.send_json({"ok": True, "item": existing_item, "items": items})
            else:
                new_id = f"custom_{uuid.uuid4().hex[:8]}"
                is_emu = item_data.get("type") == "emulator"
                new_item = {
                    "id": new_id,
                    "title": item_data.get("title", "Novo Jogo / Emulador"),
                    "type": "emulator" if is_emu else "game",
                    "source": "emulator" if is_emu else "local",
                    "platform": item_data.get("platform", "Emulador" if is_emu else "PC Local"),
                    "category": item_data.get("category", "Emuladores" if is_emu else "Jogos PC"),
                    "launch_type": "lnk" if target_p.lower().endswith(".lnk") else ("uri" if "://" in target_p else "exe"),
                    "launch_target": target_p,
                    "exe_path": item_data.get("exe_path", target_p),
                    "arguments": item_data.get("arguments", ""),
                    "working_dir": item_data.get("working_dir", str(Path(target_p).parent) if target_p and os.path.exists(target_p) else ""),
                    "install_dir": str(Path(target_p).parent) if target_p and os.path.exists(target_p) else "",
                    "size_bytes": 0,
                    "installed": True,
                    "featured": bool(item_data.get("featured", False)),
                    "favorite": bool(item_data.get("favorite", False)),
                    "cover": cover_url,
                    "custom_cover": item_data.get("custom_cover", ""),
                    "header": cover_url,
                    "hero": "",
                    "icon": icon_url or cover_url,
                    "badge": item_data.get("badge", "Emulador" if is_emu else "Custom"),
                    "accent": "#8b5cf6" if is_emu else "#3b82f6",
                    "play_count": 0,
                    "last_played": None,
                }
                items.insert(0, new_item)
                save_library(items)
                self.send_json({"ok": True, "item": new_item, "items": items})
            return

        if path == "/api/delete-item":
            item_id = body.get("id")
            items = build_or_sync_library(False)
            items = [x for x in items if x["id"] != item_id]
            save_library(items)
            self.send_json({"ok": True, "items": items})
            return

        if path == "/api/create-shortcut":
            ok, msg = create_desktop_shortcut()
            self.send_json({"ok": ok, "message": msg})
            return

        self.send_json({"ok": False, "message": "Endpoint desconhecido"}, 404)


def find_free_port(preferred=8765):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def open_app_window(url: str):
    edge_candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for browser_exe in edge_candidates:
        if os.path.exists(browser_exe):
            try:
                subprocess.Popen([
                    browser_exe,
                    f"--app={url}",
                    "--window-size=1440,900",
                    "--disable-extensions",
                ])
                return
            except Exception:
                pass
    webbrowser.open(url)


def main():
    os.chdir(BASE_DIR)
    # Pre-warm library cache on first launch
    build_or_sync_library(force_rescan=False)

    port = find_free_port(8765)
    url = f"http://127.0.0.1:{port}"
    server = ThreadingHTTPServer(("127.0.0.1", port), HubRequestHandler)
    print(f"Nexus Game & Emulator Hub rodando em: {url}")

    if "--no-window" not in sys.argv:
        open_app_window(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando Nexus Hub...")
        server.server_close()


if __name__ == "__main__":
    main()
