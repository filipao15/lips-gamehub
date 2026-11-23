import re

path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Add DisplayHelper and timeBeginPeriod P/Invoke in GraphicsUtils
display_helper = '''    #region Display Refresh Rate Helper
    public static class DisplayHelper
    {
        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Ansi)]
        public struct DEVMODE
        {
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)]
            public string dmDeviceName;
            public short dmSpecVersion;
            public short dmDriverVersion;
            public short dmSize;
            public short dmDriverExtra;
            public int dmFields;
            public int dmPositionX;
            public int dmPositionY;
            public int dmDisplayOrientation;
            public int dmDisplayFixedOutput;
            public short dmColor;
            public short dmDuplex;
            public short dmYResolution;
            public short dmTTOption;
            public short dmCollate;
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)]
            public string dmFormName;
            public short dmLogPixels;
            public int dmBitsPerPel;
            public int dmPelsWidth;
            public int dmPelsHeight;
            public int dmDisplayFlags;
            public int dmDisplayFrequency;
            public int dmICMMethod;
            public int dmICMIntent;
            public int dmMediaType;
            public int dmDitherType;
            public int dmReserved1;
            public int dmReserved2;
            public int dmPanningWidth;
            public int dmPanningHeight;
        }

        [DllImport("user32.dll")]
        public static extern bool EnumDisplaySettings(string deviceName, int modeNum, ref DEVMODE devMode);

        [DllImport("winmm.dll", EntryPoint = "timeBeginPeriod")]
        public static extern uint timeBeginPeriod(uint uMilliseconds);

        [DllImport("winmm.dll", EntryPoint = "timeEndPeriod")]
        public static extern uint timeEndPeriod(uint uMilliseconds);

        public static int GetMonitorRefreshRate()
        {
            try
            {
                DEVMODE dm = new DEVMODE();
                dm.dmSize = (short)Marshal.SizeOf(dm);
                if (EnumDisplaySettings(null, -1, ref dm))
                {
                    if (dm.dmDisplayFrequency >= 60) return dm.dmDisplayFrequency;
                }
            }
            catch { }
            return 240; // Default to user's 240Hz monitor
        }
    }
    #endregion
'''

if "public static class DisplayHelper" not in text:
    marker = "public static class GraphicsUtils"
    text = text.replace(marker, display_helper + "\n    " + marker)
    print("Added DisplayHelper!")

# 2. Update ScanPurePCGamesWithCoverOnly to include EPIC GAMES + STEAM GAMES
new_pc_scanner = '''        public static List<GameItem> ScanPurePCGamesWithCoverOnly()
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

            List<Tuple<long, GameItem>> rawItems = new List<Tuple<long, GameItem>>();
            HashSet<string> seenIds = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

            // =========================================================================
            // 1. ESCANEAMENTO DINÂMICO DE BIBLIOTECAS STEAM
            // =========================================================================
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
                        if (seenIds.Contains("steam_" + appid)) continue;
                        if (title.IndexOf("Steamworks", StringComparison.OrdinalIgnoreCase) >= 0) continue;
                        if (title.IndexOf("Redistributable", StringComparison.OrdinalIgnoreCase) >= 0) continue;

                        // VERIFICAÇÃO RIGOROSA DE DESINSTALAÇÃO:
                        string gameFolder = Path.Combine(appsDir, "common", installdir);
                        if (!Directory.Exists(gameFolder)) continue; // Jogo desinstalado!
                        try
                        {
                            if (Directory.GetFileSystemEntries(gameFolder).Length == 0) continue;
                        }
                        catch { }

                        seenIds.Add("steam_" + appid);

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

            // =========================================================================
            // 2. ESCANEAMENTO DINÂMICO DE JOGOS EPIC GAMES
            // =========================================================================
            string epicManifestsDir = @"C:\\ProgramData\\Epic\\EpicGamesLauncher\\Data\\Manifests";
            if (Directory.Exists(epicManifestsDir))
            {
                try
                {
                    string[] items = Directory.GetFiles(epicManifestsDir, "*.item");
                    foreach (string itemFile in items)
                    {
                        try
                        {
                            string json = File.ReadAllText(itemFile);
                            Match nameM = Regex.Match(json, @"""DisplayName""\\s*:\\s*""([^""]+)""");
                            Match appM = Regex.Match(json, @"""AppName""\\s*:\\s*""([^""]+)""");
                            Match locM = Regex.Match(json, @"""InstallLocation""\\s*:\\s*""([^""]+)""");
                            Match exeM = Regex.Match(json, @"""LaunchExecutable""\\s*:\\s*""([^""]+)""");

                            if (!nameM.Success || !locM.Success) continue;

                            string dispName = nameM.Groups[1].Value.Trim();
                            string appName = appM.Success ? appM.Groups[1].Value.Trim() : dispName;
                            string installLoc = locM.Groups[1].Value.Replace(@"\\\\", @"\\").Trim();
                            string launchExe = exeM.Success ? exeM.Groups[1].Value.Trim() : "";

                            if (dispName.IndexOf("Conteúdo", StringComparison.OrdinalIgnoreCase) >= 0) continue;
                            if (dispName.IndexOf("Redistributable", StringComparison.OrdinalIgnoreCase) >= 0) continue;

                            // VERIFICAÇÃO RIGOROSA DE DESINSTALAÇÃO EPIC:
                            if (!Directory.Exists(installLoc)) continue; // Jogo desinstalado!
                            try
                            {
                                if (Directory.GetFileSystemEntries(installLoc).Length == 0) continue;
                            }
                            catch { }

                            if (seenIds.Contains("epic_" + appName)) continue;
                            seenIds.Add("epic_" + appName);

                            string coverPath = null;
                            string heroPath = null;

                            string[] epicCoverCandidates = new string[]
                            {
                                Path.Combine(appDataCovers, "epic_" + appName + "_cover.jpg"),
                                Path.Combine(appDataCovers, "epic_" + dispName.Replace(" ", "") + "_cover.jpg"),
                                Path.Combine(appDataCovers, appName + "_cover.jpg")
                            };
                            foreach (string ec in epicCoverCandidates)
                            {
                                if (File.Exists(ec)) { coverPath = ec; break; }
                            }

                            string[] epicHeroCandidates = new string[]
                            {
                                Path.Combine(appDataCovers, "epic_" + appName + "_hero.jpg"),
                                Path.Combine(appDataCovers, "epic_" + dispName.Replace(" ", "") + "_hero.jpg"),
                                Path.Combine(appDataCovers, appName + "_hero.jpg")
                            };
                            foreach (string eh in epicHeroCandidates)
                            {
                                if (File.Exists(eh)) { heroPath = eh; break; }
                            }

                            string launchTarget = "com.epicgames.launcher://apps/" + appName + "?action=launch&silent=true";
                            string fullExe = !string.IsNullOrEmpty(launchExe) ? Path.Combine(installLoc, launchExe) : installLoc;

                            GameItem epicItem = new GameItem
                            {
                                Id = "epic_" + appName,
                                Title = dispName,
                                CleanTitle = dispName,
                                Type = "epic",
                                Source = "epic",
                                Hub = "pc",
                                Platform = "Epic Games",
                                Badge = "Epic Games",
                                CoverPath = coverPath,
                                HeroPath = heroPath,
                                LaunchTarget = launchTarget,
                                ExePath = fullExe,
                                Arguments = "",
                                WorkingDir = installLoc,
                                PlayCount = 10,
                                PlayTimeDisplay = "PRONTO PARA JOGAR",
                                AccentHex = "#10B981"
                            };

                            // Colocar jogos Epic com peso recente para aparecerem no carrossel
                            rawItems.Add(Tuple.Create(DateTime.UtcNow.Ticks / 10000000L - 10000L, epicItem));
                        }
                        catch { }
                    }
                }
                catch { }
            }

            // =========================================================================
            // 3. JOGOS HYDRA / PC
            // =========================================================================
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

            // Ordenar: mais recentes primeiro!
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

# Replace ScanPurePCGamesWithCoverOnly in build_hub.py
p_start = text.find("public static List<GameItem> ScanPurePCGamesWithCoverOnly()")
p_end = text.find("public static List<GameItem> ScanUserTaskbarApps()")
if p_start != -1 and p_end != -1:
    text = text[:p_start] + new_pc_scanner + "\n\n        " + text[p_end:]
    print("Replaced ScanPurePCGamesWithCoverOnly!")

# 3. Update SetRecentGames so it does NOT filter out games without local covers
old_set_recent = """        public void SetRecentGames(List<GameItem> items)
        {
            List<GameItem> validList = new List<GameItem>();
            if (items != null)
            {
                foreach (var g in items)
                {
                    if (!string.IsNullOrEmpty(g.CoverPath) && File.Exists(g.CoverPath))
                        validList.Add(g);
                }
            }

            recentItems = validList;"""

new_set_recent = """        public void SetRecentGames(List<GameItem> items)
        {
            // Inclui TODOS os jogos instalados (Steam + Epic + Hydra)!
            recentItems = (items != null) ? new List<GameItem>(items) : new List<GameItem>();"""

if old_set_recent in text:
    text = text.replace(old_set_recent, new_set_recent)
    print("Updated SetRecentGames to include 100% of games!")

# 4. Enhance DrawRecentCard when img is null
old_null_img = """                else
                {
                    using (SolidBrush b = new SolidBrush(Color.FromArgb(24, 32, 47)))
                        g.FillRectangle(b, r);
                }"""

new_null_img = """                else
                {
                    using (LinearGradientBrush gb = new LinearGradientBrush(r, Color.FromArgb(30, 41, 59), Color.FromArgb(15, 23, 42), LinearGradientMode.ForwardDiagonal))
                        g.FillRectangle(gb, r);

                    using (Font logoFont = new Font("Segoe UI Emoji", 28f))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString(item.Source == "epic" ? "⚡" : "🎮", logoFont, Brushes.White, new Rectangle(r.X, r.Y + 30, r.Width, 50), sf);

                    using (Font nf = new Font("Segoe UI", 10.5f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString(item.Title, nf, Brushes.White, new Rectangle(r.X + 8, r.Y + 90, r.Width - 16, 70), sf);

                    Rectangle tagR = new Rectangle(r.X + 12, r.Bottom - 38, r.Width - 24, 22);
                    using (SolidBrush tb = new SolidBrush(Color.FromArgb(180, 0, 0, 0)))
                        g.FillRectangle(tb, tagR);
                    using (Font tf = new Font("Segoe UI", 7.5f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString(item.Badge, tf, Brushes.LightCyan, tagR, sf);
                }"""

if old_null_img in text:
    text = text.replace(old_null_img, new_null_img)
    print("Enhanced fallback card rendering!")

# 5. Add Mouse Wheel and High-Refresh Scrolling to SteamBigPictureHomeCanvas
old_timer_init = """            main240Timer = new Timer { Interval = 4 };
            main240Timer.Tick += On240FpsTick;
            main240Timer.Start();"""

new_timer_init = """            int refreshRate = DisplayHelper.GetMonitorRefreshRate();
            DisplayHelper.timeBeginPeriod(1);
            int timerInterval = Math.Max(1, 1000 / refreshRate); // 240Hz -> 4ms
            main240Timer = new Timer { Interval = timerInterval };
            main240Timer.Tick += On240FpsTick;
            main240Timer.Start();
            fpsStopwatch.Start();"""

if old_timer_init in text:
    text = text.replace(old_timer_init, new_timer_init)
    print("Updated timer initialization for monitor refresh rate!")

# Add fpsStopwatch field
if "private Stopwatch fpsStopwatch = new Stopwatch();" not in text:
    marker = "private Timer main240Timer;"
    text = text.replace(marker, "private System.Diagnostics.Stopwatch fpsStopwatch = new System.Diagnostics.Stopwatch();\n        " + marker)
    print("Added fpsStopwatch field!")

# Update On240FpsTick to use smooth delta-time interpolation matching monitor Hz
old_tick_diff = """            float diff = targetScrollX - animatedScrollX;
            if (Math.Abs(diff) > 0.5f)
            {
                animatedScrollX += diff * 0.08f;
                needRedraw = true;
            }
            else
            {
                animatedScrollX = targetScrollX;
            }"""

new_tick_diff = """            float dt = (float)fpsStopwatch.Elapsed.TotalSeconds;
            fpsStopwatch.Restart();
            if (dt > 0.05f) dt = 0.05f; // Clamp in case of pause

            float diff = targetScrollX - animatedScrollX;
            if (Math.Abs(diff) > 0.05f)
            {
                float lerpFactor = 1f - (float)Math.Exp(-16.0 * dt);
                animatedScrollX += diff * Math.Min(1f, lerpFactor);
                needRedraw = true;
            }
            else
            {
                animatedScrollX = targetScrollX;
            }"""

if old_tick_diff in text:
    text = text.replace(old_tick_diff, new_tick_diff)
    print("Updated delta-time scrolling in On240FpsTick!")

# Add OnMouseWheel handler to SteamBigPictureHomeCanvas
mouse_wheel_code = '''        protected override void OnMouseWheel(MouseEventArgs e)
        {
            base.OnMouseWheel(e);
            if (e.Delta < 0)
            {
                NavigateHorizontal(1);
            }
            else if (e.Delta > 0)
            {
                NavigateHorizontal(-1);
            }
        }
'''

if "protected override void OnMouseWheel" not in text:
    marker = "protected override void OnMouseDown(MouseEventArgs e)"
    text = text.replace(marker, mouse_wheel_code + "\n        " + marker)
    print("Added OnMouseWheel handler!")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Patching complete!")
