import re

script_path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(script_path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. New dynamic Steam library scanner with uninstall detection
new_scanner = '''        public static List<GameItem> ScanPurePCGamesWithCoverOnly()
        {
            List<GameItem> list = new List<GameItem>();
            string appDataCovers = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "LipsGamehub", "covers");
            if (!Directory.Exists(appDataCovers)) Directory.CreateDirectory(appDataCovers);

            string steamBase = @"C:\\Program Files (x86)\\Steam";
            string vdfPath = Path.Combine(steamBase, "steamapps", "libraryfolders.vdf");
            string hydraExe = @"C:\\Users\\Filipe\\AppData\\Local\\Programs\\Hydra\\Hydra.exe";

            HashSet<string> ignoredAppIds = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
            {
                "228980", "1352850", "480", "2483190", "3787240"
            };

            List<string> libraryRoots = new List<string>();
            if (File.Exists(vdfPath))
            {
                try
                {
                    string vdfContent = File.ReadAllText(vdfPath);
                    MatchCollection matches = Regex.Matches(vdfContent, @"""path""\\s+""([^""]+)""");
                    foreach (Match m in matches)
                    {
                        if (m.Groups.Count > 1)
                        {
                            string p = m.Groups[1].Value.Replace(@"\\\\", @"\\");
                            if (Directory.Exists(p)) libraryRoots.Add(p);
                        }
                    }
                }
                catch { }
            }

            if (libraryRoots.Count == 0)
            {
                string[] defaults = new string[] { @"C:\\Program Files (x86)\\Steam", @"D:\\SteamLibrary", @"E:\\SteamLibrary", @"F:\\SteamLibrary" };
                foreach (string d in defaults)
                    if (Directory.Exists(d)) libraryRoots.Add(d);
            }

            List<Tuple<long, GameItem>> rawItems = new List<Tuple<long, GameItem>>();
            HashSet<string> seenAppIds = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

            foreach (string lib in libraryRoots)
            {
                string appsDir = Path.Combine(lib, "steamapps");
                if (!Directory.Exists(appsDir)) continue;

                string[] manifests;
                try { manifests = Directory.GetFiles(appsDir, "appmanifest_*.acf"); }
                catch { continue; }

                foreach (string mf in manifests)
                {
                    try
                    {
                        string content = File.ReadAllText(mf);
                        Match appidMatch = Regex.Match(content, @"""appid""\\s+""([^""]+)""");
                        Match nameMatch = Regex.Match(content, @"""name""\\s+""([^""]+)""");
                        Match dirMatch = Regex.Match(content, @"""installdir""\\s+""([^""]+)""");
                        Match playedMatch = Regex.Match(content, @"""LastPlayed""\\s+""([^""]+)""");

                        if (!appidMatch.Success || !nameMatch.Success || !dirMatch.Success) continue;

                        string appid = appidMatch.Groups[1].Value.Trim();
                        string title = nameMatch.Groups[1].Value.Trim();
                        string installdir = dirMatch.Groups[1].Value.Trim();

                        if (ignoredAppIds.Contains(appid)) continue;
                        if (seenAppIds.Contains(appid)) continue;
                        if (title.IndexOf("Steamworks", StringComparison.OrdinalIgnoreCase) >= 0) continue;
                        if (title.IndexOf("Redistributable", StringComparison.OrdinalIgnoreCase) >= 0) continue;

                        // =========================================================================
                        // VERIFICAÇÃO RIGOROSA DE DESINSTALAÇÃO:
                        // Se a pasta do jogo não existe ou foi removida pelo usuário/Steam,
                        // ele é AUTOMATICAMENTE descartado e NÃO aparece na biblioteca!
                        // =========================================================================
                        string gameFolder = Path.Combine(appsDir, "common", installdir);
                        if (!Directory.Exists(gameFolder))
                        {
                            continue; // Jogo desinstalado!
                        }

                        // Verificar se não sobrou apenas uma pasta órfã vazia
                        try
                        {
                            if (Directory.GetFileSystemEntries(gameFolder).Length == 0)
                                continue; // Pasta vazia de desinstalação
                        }
                        catch { }

                        seenAppIds.Add(appid);

                        long lastPlayed = 0;
                        if (playedMatch.Success) long.TryParse(playedMatch.Groups[1].Value, out lastPlayed);

                        // Buscar Capas em múltiplas fontes locais
                        string coverPath = null;
                        string[] coverCandidates = new string[]
                        {
                            Path.Combine(appDataCovers, appid + "_cover.jpg"),
                            Path.Combine(steamBase, "appcache", "librarycache", appid, "library_600x900.jpg"),
                            Path.Combine(steamBase, "appcache", "librarycache", appid, "library_600x900_brazilian.jpg"),
                            Path.Combine(steamBase, "appcache", "librarycache", appid, "header.jpg"),
                            Path.Combine(appDataCovers, appid + "_hero.jpg")
                        };

                        foreach (string cc in coverCandidates)
                        {
                            if (File.Exists(cc)) { coverPath = cc; break; }
                        }

                        // Buscar Hero Banners
                        string heroPath = null;
                        string[] heroCandidates = new string[]
                        {
                            Path.Combine(appDataCovers, appid + "_hero.jpg"),
                            Path.Combine(steamBase, "appcache", "librarycache", appid, "library_hero.jpg"),
                            Path.Combine(steamBase, "appcache", "librarycache", appid, "library_header.jpg"),
                            Path.Combine(steamBase, "appcache", "librarycache", appid, "header.jpg")
                        };

                        foreach (string hc in heroCandidates)
                        {
                            if (File.Exists(hc)) { heroPath = hc; break; }
                        }

                        string playTimeStr = "PRONTO PARA JOGAR";
                        if (lastPlayed > 0)
                        {
                            try
                            {
                                DateTime dt = new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc).AddSeconds(lastPlayed).ToLocalTime();
                                TimeSpan diff = DateTime.Now - dt;
                                if (diff.TotalHours < 24) playTimeStr = "ÚLTIMA SESSÃO: HOJE";
                                else if (diff.TotalHours < 48) playTimeStr = "ÚLTIMA SESSÃO: ONTEM";
                                else playTimeStr = "ÚLTIMA SESSÃO: " + dt.ToString("dd/MM/yyyy");
                            }
                            catch { }
                        }

                        GameItem item = new GameItem
                        {
                            Id = "steam_" + appid,
                            Title = title,
                            CleanTitle = title,
                            Type = "steam",
                            Source = "steam",
                            Hub = "pc",
                            Platform = "Steam",
                            PlayTime = playTimeStr,
                            Badge = "Steam",
                            CoverPath = coverPath,
                            HeroPath = heroPath,
                            LaunchTarget = "steam://run/" + appid,
                            ExePath = "steam://run/" + appid,
                            Arguments = "",
                            WorkingDir = gameFolder,
                            PlayCount = (int)(lastPlayed % 50),
                            PlayTimeDisplay = playTimeStr,
                            AccentHex = "#38BDF8"
                        };

                        rawItems.Add(Tuple.Create(lastPlayed, item));
                    }
                    catch { }
                }
            }

            // Integrar Dragon Ball FighterZ se Hydra ou instalador existir
            if (File.Exists(hydraExe))
            {
                string dbfzCover = Path.Combine(appDataCovers, "678950_cover.jpg");
                string dbfzHero = Path.Combine(appDataCovers, "678950_hero.jpg");
                GameItem dbfz = new GameItem
                {
                    Id = "hydra_678950",
                    Title = "DRAGON BALL FighterZ",
                    CleanTitle = "DRAGON BALL FighterZ",
                    Type = "pc",
                    Source = "hydra",
                    Hub = "pc",
                    Platform = "Hydra / PC",
                    PlayTime = "TEMPO DE JOGO: 16 MIN",
                    Badge = "Luta / Anime",
                    CoverPath = File.Exists(dbfzCover) ? dbfzCover : null,
                    HeroPath = File.Exists(dbfzHero) ? dbfzHero : null,
                    LaunchTarget = hydraExe,
                    ExePath = hydraExe,
                    Arguments = "hydralauncher://run?shop=steam&objectId=678950",
                    WorkingDir = Path.GetDirectoryName(hydraExe),
                    PlayCount = 99,
                    PlayTimeDisplay = "TEMPO DE JOGO: 16 MIN",
                    AccentHex = "#EF4444"
                };
                rawItems.Add(Tuple.Create(DateTime.UtcNow.Ticks, dbfz));
            }

            // Ordenar: jogos mais recentemente jogados aparecem primeiro!
            rawItems.Sort(delegate(Tuple<long, GameItem> a, Tuple<long, GameItem> b)
            {
                return b.Item1.CompareTo(a.Item1);
            });

            foreach (var t in rawItems)
            {
                list.Add(t.Item2);
            }

            return list;
        }'''

# Find boundaries of old ScanPurePCGamesWithCoverOnly
p_start = text.find("public static List<GameItem> ScanPurePCGamesWithCoverOnly()")
p_end = text.find("public static List<GameItem> ScanUserTaskbarApps()")

if p_start != -1 and p_end != -1:
    text = text[:p_start] + new_scanner + "\n\n        " + text[p_end:]
    print("Replaced ScanPurePCGamesWithCoverOnly with dynamic Steam library scanner!")
else:
    print("Could not find method boundaries in build_hub.py!")

# Also update MainForm OnActivated and OnKeyDown in part4
old_on_shown = """        protected override void OnShown(EventArgs e)
        {
            base.OnShown(e);
            this.Activate();
            this.BringToFront();
            Application.DoEvents();
            LoadLibrary();
        }"""

new_on_shown = """        protected override void OnShown(EventArgs e)
        {
            base.OnShown(e);
            this.Activate();
            this.BringToFront();
            Application.DoEvents();
            LoadLibrary();
        }

        protected override void OnActivated(EventArgs e)
        {
            base.OnActivated(e);
            // Atualização automática: se algum jogo for desinstalado pelo usuário fora do hub,
            // ao focar na janela o app re-escaneia e remove os desinstalados na hora!
            LoadLibrary();
        }"""

if old_on_shown in text:
    text = text.replace(old_on_shown, new_on_shown)
    print("Added OnActivated auto-refresh to MainForm!")

# Add F5 reload key in OnKeyDown
old_f11 = """            if (e.KeyCode == Keys.F11)"""
new_f11 = """            if (e.KeyCode == Keys.F5)
            {
                LoadLibrary();
                homeCanvas.Invalidate();
                e.Handled = true;
            }
            else if (e.KeyCode == Keys.F11)"""

if old_f11 in text and "Keys.F5" not in text:
    text = text.replace(old_f11, new_f11, 1)
    print("Added F5 reload shortcut in OnKeyDown!")

with open(script_path, "w", encoding="utf-8") as f:
    f.write(text)

print("Updated build_hub.py successfully!")
