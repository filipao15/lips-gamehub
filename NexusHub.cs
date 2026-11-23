using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;

namespace NexusHub
{
    public class GameItem
    {
        public string Id { get; set; }
        public string Title { get; set; }
        public string Type { get; set; } // "game" or "emulator"
        public string Source { get; set; } // "steam", "epic", "emulator", "local"
        public string Platform { get; set; }
        public string Badge { get; set; }
        public string LaunchTarget { get; set; }
        public string ExePath { get; set; }
        public string WorkingDir { get; set; }
        public string Arguments { get; set; }
        public string CoverPath { get; set; }
        public string HeroPath { get; set; }
        public bool Featured { get; set; }
        public bool Favorite { get; set; }
        public int PlayCount { get; set; }
        public string AccentHex { get; set; }
    }

    public static class ShortcutResolver
    {
        public static void ResolveLnk(string lnkPath, out string targetPath, out string workingDir, out string arguments, out string iconLocation)
        {
            targetPath = "";
            workingDir = "";
            arguments = "";
            iconLocation = "";
            try
            {
                Type shellType = Type.GetTypeFromProgID("WScript.Shell");
                if (shellType == null) return;
                object shell = Activator.CreateInstance(shellType);
                object shortcut = shellType.InvokeMember("CreateShortcut", System.Reflection.BindingFlags.InvokeMethod, null, shell, new object[] { lnkPath });
                if (shortcut != null)
                {
                    Type scType = shortcut.GetType();
                    targetPath = Convert.ToString(scType.InvokeMember("TargetPath", System.Reflection.BindingFlags.GetProperty, null, shortcut, null) ?? "");
                    workingDir = Convert.ToString(scType.InvokeMember("WorkingDirectory", System.Reflection.BindingFlags.GetProperty, null, shortcut, null) ?? "");
                    arguments = Convert.ToString(scType.InvokeMember("Arguments", System.Reflection.BindingFlags.GetProperty, null, shortcut, null) ?? "");
                    iconLocation = Convert.ToString(scType.InvokeMember("IconLocation", System.Reflection.BindingFlags.GetProperty, null, shortcut, null) ?? "");
                    Marshal.FinalReleaseComObject(shortcut);
                }
                Marshal.FinalReleaseComObject(shell);
            }
            catch { }
        }
    }

    public static class LibraryScanner
    {
        private static readonly string[] EmulatorKeywords = new string[]
        {
            "astrohybrid", "lichii", "sms launcher", "hookshot", "ryujinx",
            "kyty", "recomplauncher", "ldplayer", "ldmultiplayer", "gameloop",
            "bluestacks", "hd-player", "dega", "yuzu", "cemu", "rpcs3", "pcsx2",
            "dolphin", "retroarch", "duckstation", "ppsspp", "xenia", "shadps4"
        };

        private static readonly HashSet<string> SkipShortcuts = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "capcut", "codeblocks", "crystaldiskinfo", "gemini", "bot.py - atalho",
            "painel do meu clone", "artcraft launcher", "luatools", "paradox launcher v2",
            "ea", "nexus hub", "nexushub"
        };

        public static List<GameItem> ScanAll()
        {
            Dictionary<string, GameItem> map = new Dictionary<string, GameItem>(StringComparer.OrdinalIgnoreCase);

            ScanFeaturedAndDesktopShortcuts(map);
            ScanSteam(map);
            ScanEpic(map);
            ScanUrlShortcuts(map);

            List<GameItem> list = map.Values.ToList();
            list.Sort((a, b) =>
            {
                if (a.Featured != b.Featured) return a.Featured ? -1 : 1;
                if (a.Favorite != b.Favorite) return a.Favorite ? -1 : 1;
                return string.Compare(a.Title, b.Title, StringComparison.OrdinalIgnoreCase);
            });
            return list;
        }

        private static void ScanFeaturedAndDesktopShortcuts(Dictionary<string, GameItem> map)
        {
            string desktop = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
            string jogosDir = Path.Combine(desktop, "JOGOS");
            string recompCovers = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "com.recomplauncher.app", "covers");

            var featuredDefs = new[]
            {
                new { File = "Mario Kart World.lnk", Type = "game", Platform = "Switch 2 / Recomp", Badge = "Switch 2 / Recomp", Accent = "#E60012" },
                new { File = "Donkey Kong Bananza.lnk", Type = "game", Platform = "Switch 2 / PC", Badge = "Switch 2", Accent = "#F59E0B" },
                new { File = "AstroHybrid.lnk", Type = "emulator", Platform = "Emulador PS5 (AstroBot)", Badge = "Emulador PS5", Accent = "#3B82F6" },
                new { File = "Lichii Switch 2.lnk", Type = "emulator", Platform = "Emulador Nintendo Switch 2", Badge = "Emulador Switch 2", Accent = "#EC4899" },
                new { File = "SMS Launcher.lnk", Type = "emulator", Platform = "SMS Launcher", Badge = "Launcher / Emulador", Accent = "#10B981" },
                new { File = "Hookshot.lnk", Type = "emulator", Platform = "N64 / Zelda Recomp", Badge = "Emulador Recomp", Accent = "#8B5CF6" }
            };

            Dictionary<string, dynamic> featLookup = new Dictionary<string, dynamic>(StringComparer.OrdinalIgnoreCase);
            List<string> lnkFiles = new List<string>();

            foreach (var f in featuredDefs)
            {
                string full = Path.Combine(desktop, f.File);
                featLookup[full] = f;
                if (File.Exists(full)) lnkFiles.Add(full);
            }

            if (Directory.Exists(desktop))
            {
                foreach (string f in Directory.GetFiles(desktop, "*.lnk"))
                {
                    if (!lnkFiles.Contains(f, StringComparer.OrdinalIgnoreCase))
                        lnkFiles.Add(f);
                }
            }
            if (Directory.Exists(jogosDir))
            {
                foreach (string f in Directory.GetFiles(jogosDir, "*.lnk"))
                {
                    if (!lnkFiles.Contains(f, StringComparer.OrdinalIgnoreCase))
                        lnkFiles.Add(f);
                }
            }

            HashSet<string> seenTargets = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

            foreach (string lnk in lnkFiles)
            {
                bool isFeat = featLookup.ContainsKey(lnk);
                string rawTitle = Path.GetFileNameWithoutExtension(lnk).Replace(" - Atalho", "").Trim();
                if (!isFeat && SkipShortcuts.Contains(rawTitle)) continue;

                string target, workDir, args, iconLoc;
                ShortcutResolver.ResolveLnk(lnk, out target, out workDir, out args, out iconLoc);

                if (string.IsNullOrEmpty(target) && !isFeat) continue;
                if (!isFeat && !string.IsNullOrEmpty(target))
                {
                    if (seenTargets.Contains(target)) continue;
                    if (target.IndexOf("hydra.exe", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        target.IndexOf("teste.exe", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        target.IndexOf("NexusHub.exe", StringComparison.OrdinalIgnoreCase) >= 0)
                        continue;
                }
                if (!string.IsNullOrEmpty(target)) seenTargets.Add(target);

                string combined = (rawTitle + " " + target).ToLowerInvariant();
                bool isEmu = isFeat ? (featLookup[lnk].Type == "emulator") : EmulatorKeywords.Any(k => combined.Contains(k));

                if (rawTitle.IndexOf("mario kart", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    rawTitle.IndexOf("zelda", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    rawTitle.IndexOf("donkey kong", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    rawTitle.IndexOf("astrobot", StringComparison.OrdinalIgnoreCase) >= 0 ||
                    rawTitle.IndexOf("free fire", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    isEmu = false;
                }

                string coverPath = "";
                if (rawTitle.IndexOf("mario kart", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    string c = Path.Combine(recompCovers, "mkw-recomp-icon-list.png");
                    if (File.Exists(c)) coverPath = c;
                }
                else if (rawTitle.IndexOf("hookshot", StringComparison.OrdinalIgnoreCase) >= 0 || rawTitle.IndexOf("zelda", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    string c = Path.Combine(recompCovers, "hookshot-icon-list.png");
                    if (File.Exists(c)) coverPath = c;
                }

                string id = "lnk_" + Regex.Replace(rawTitle.ToLowerInvariant(), @"[^a-z0-9]+", "_");
                map[id] = new GameItem
                {
                    Id = id,
                    Title = rawTitle,
                    Type = isEmu ? "emulator" : "game",
                    Source = isEmu ? "emulator" : "local",
                    Platform = isFeat ? featLookup[lnk].Platform : (isEmu ? "Emulador" : "PC / Atalho"),
                    Badge = isFeat ? featLookup[lnk].Badge : (isEmu ? "Emulador" : "PC Local"),
                    LaunchTarget = lnk,
                    ExePath = !string.IsNullOrEmpty(target) ? target : lnk,
                    WorkingDir = !string.IsNullOrEmpty(workDir) ? workDir : (!string.IsNullOrEmpty(target) ? Path.GetDirectoryName(target) : ""),
                    Arguments = args,
                    CoverPath = coverPath,
                    HeroPath = coverPath,
                    Featured = isFeat,
                    Favorite = isFeat,
                    AccentHex = isFeat ? featLookup[lnk].Accent : (isEmu ? "#8B5CF6" : "#3B82F6")
                };
            }

            // Check Dega Master System Emulator folder
            string degaExe = Path.Combine(jogosDir, "mastersystem_roms+emulador", "ALL MASTER SYSTEM ROMS + EMULADOR", "EMULADOR (DEGA)", "dega.exe");
            if (File.Exists(degaExe))
            {
                map["emu_dega_sms"] = new GameItem
                {
                    Id = "emu_dega_sms",
                    Title = "Dega (Master System + ROMs)",
                    Type = "emulator",
                    Source = "emulator",
                    Platform = "Sega Master System",
                    Badge = "Master System",
                    LaunchTarget = degaExe,
                    ExePath = degaExe,
                    WorkingDir = Path.GetDirectoryName(degaExe),
                    Featured = false,
                    Favorite = false,
                    AccentHex = "#EF4444"
                };
            }
        }

        private static string GetSteamPath()
        {
            try
            {
                using (RegistryKey key = Registry.CurrentUser.OpenSubKey(@"Software\Valve\Steam"))
                {
                    if (key != null)
                    {
                        string p = Convert.ToString(key.GetValue("SteamPath") ?? "");
                        if (!string.IsNullOrEmpty(p))
                        {
                            p = p.Replace("/", "\\");
                            if (Directory.Exists(p)) return p;
                        }
                    }
                }
            }
            catch { }
            string def = @"C:\Program Files (x86)\Steam";
            return Directory.Exists(def) ? def : null;
        }

        private static void FindSteamArt(string steamPath, string appId, out string cover, out string hero)
        {
            cover = "";
            hero = "";
            if (string.IsNullOrEmpty(steamPath)) return;
            string cacheDir = Path.Combine(steamPath, "appcache", "librarycache", appId);
            if (!Directory.Exists(cacheDir)) return;

            try
            {
                string[] allFiles = Directory.GetFiles(cacheDir, "*.*", SearchOption.AllDirectories);
                foreach (string f in allFiles)
                {
                    string name = Path.GetFileName(f).ToLowerInvariant();
                    if (name == "library_600x900.jpg" || name == "library_capsule.jpg" || name == "library_600x900_2x.jpg")
                    {
                        cover = f;
                    }
                    else if ((name == "library_header.jpg" || name == "header.jpg") && string.IsNullOrEmpty(cover))
                    {
                        cover = f;
                    }
                    else if (name == "library_hero.jpg" || name == "library_header.jpg")
                    {
                        if (string.IsNullOrEmpty(hero) || name == "library_hero.jpg")
                            hero = f;
                    }
                }
            }
            catch { }
        }

        private static void ScanSteam(Dictionary<string, GameItem> map)
        {
            string steamPath = GetSteamPath();
            if (string.IsNullOrEmpty(steamPath)) return;

            List<string> libs = new List<string> { steamPath };
            string vdf = Path.Combine(steamPath, "steamapps", "libraryfolders.vdf");
            if (File.Exists(vdf))
            {
                try
                {
                    string content = File.ReadAllText(vdf, Encoding.UTF8);
                    foreach (Match m in Regex.Matches(content, "\"path\"\\s+\"([^\"]+)\""))
                    {
                        string p = m.Groups[1].Value.Replace("\\\\", "\\");
                        if (Directory.Exists(p) && !libs.Contains(p, StringComparer.OrdinalIgnoreCase))
                            libs.Add(p);
                    }
                }
                catch { }
            }

            foreach (string lib in libs)
            {
                string sa = Path.Combine(lib, "steamapps");
                if (!Directory.Exists(sa)) continue;
                foreach (string acf in Directory.GetFiles(sa, "appmanifest_*.acf"))
                {
                    try
                    {
                        string txt = File.ReadAllText(acf, Encoding.UTF8);
                        Match idM = Regex.Match(txt, "\"appid\"\\s+\"(\\d+)\"");
                        Match nameM = Regex.Match(txt, "\"name\"\\s+\"([^\"]+)\"");
                        Match dirM = Regex.Match(txt, "\"installdir\"\\s+\"([^\"]+)\"");
                        if (!idM.Success || !nameM.Success) continue;

                        string appId = idM.Groups[1].Value;
                        if (appId == "228980" || appId == "480") continue;

                        string name = nameM.Groups[1].Value;
                        string installDir = dirM.Success ? Path.Combine(sa, "common", dirM.Groups[1].Value) : sa;
                        string cover, hero;
                        FindSteamArt(steamPath, appId, out cover, out hero);

                        string id = "steam_" + appId;
                        map[id] = new GameItem
                        {
                            Id = id,
                            Title = name,
                            Type = "game",
                            Source = "steam",
                            Platform = "Steam",
                            Badge = "Steam",
                            LaunchTarget = "steam://rungameid/" + appId,
                            ExePath = installDir,
                            WorkingDir = installDir,
                            CoverPath = cover,
                            HeroPath = !string.IsNullOrEmpty(hero) ? hero : cover,
                            Featured = false,
                            Favorite = false,
                            AccentHex = "#0EA5E9"
                        };
                    }
                    catch { }
                }
            }
        }

        private static void ScanEpic(Dictionary<string, GameItem> map)
        {
            string manifestsDir = @"C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests";
            if (!Directory.Exists(manifestsDir)) return;

            JavaScriptSerializer serializer = new JavaScriptSerializer();
            foreach (string itemFile in Directory.GetFiles(manifestsDir, "*.item"))
            {
                try
                {
                    string json = File.ReadAllText(itemFile, Encoding.UTF8);
                    var dict = serializer.Deserialize<Dictionary<string, object>>(json);
                    if (dict == null) continue;

                    string launchExe = dict.ContainsKey("LaunchExecutable") ? Convert.ToString(dict["LaunchExecutable"] ?? "").Trim() : "";
                    if (string.IsNullOrEmpty(launchExe)) continue; // Skip DLC/add-on items

                    string displayName = dict.ContainsKey("DisplayName") ? Convert.ToString(dict["DisplayName"] ?? "") : Path.GetFileNameWithoutExtension(itemFile);
                    string installLoc = dict.ContainsKey("InstallLocation") ? Convert.ToString(dict["InstallLocation"] ?? "") : "";
                    string appName = dict.ContainsKey("AppName") ? Convert.ToString(dict["AppName"] ?? "") : "";
                    string catNs = dict.ContainsKey("CatalogNamespace") ? Convert.ToString(dict["CatalogNamespace"] ?? "") : "";
                    string catId = dict.ContainsKey("CatalogItemId") ? Convert.ToString(dict["CatalogItemId"] ?? "") : "";

                    string fullExe = !string.IsNullOrEmpty(installLoc) ? Path.Combine(installLoc, launchExe.Replace("/", "\\")) : "";
                    string uri = (!string.IsNullOrEmpty(catNs) && !string.IsNullOrEmpty(catId) && !string.IsNullOrEmpty(appName))
                        ? string.Format("com.epicgames.launcher://apps/{0}%3A{1}%3A{2}?action=launch&silent=true", catNs, catId, appName)
                        : fullExe;

                    string id = "epic_" + Regex.Replace((!string.IsNullOrEmpty(appName) ? appName : displayName).ToLowerInvariant(), @"[^a-z0-9]+", "_");
                    map[id] = new GameItem
                    {
                        Id = id,
                        Title = displayName,
                        Type = "game",
                        Source = "epic",
                        Platform = "Epic Games",
                        Badge = "Epic Games",
                        LaunchTarget = uri,
                        ExePath = fullExe,
                        WorkingDir = installLoc,
                        Featured = false,
                        Favorite = false,
                        AccentHex = "#F59E0B"
                    };
                }
                catch { }
            }
        }

        private static void ScanUrlShortcuts(Dictionary<string, GameItem> map)
        {
            string steamPath = GetSteamPath();
            string desktop = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
            string[] dirs = new string[] { desktop, Path.Combine(desktop, "JOGOS") };

            foreach (string d in dirs)
            {
                if (!Directory.Exists(d)) continue;
                foreach (string urlFile in Directory.GetFiles(d, "*.url"))
                {
                    try
                    {
                        string txt = File.ReadAllText(urlFile, Encoding.UTF8);
                        Match uM = Regex.Match(txt, @"^URL=(.+)$", RegexOptions.Multiline);
                        Match iM = Regex.Match(txt, @"^IconFile=(.+)$", RegexOptions.Multiline);
                        if (!uM.Success) continue;

                        string url = uM.Groups[1].Value.Trim();
                        string iconFile = iM.Success ? iM.Groups[1].Value.Trim() : "";
                        string title = Path.GetFileNameWithoutExtension(urlFile);

                        if (url.StartsWith("steam://rungameid/", StringComparison.OrdinalIgnoreCase))
                        {
                            string appId = url.Substring("steam://rungameid/".Length).Trim();
                            string id = "steam_" + appId;
                            if (map.ContainsKey(id)) continue;

                            string cover, hero;
                            FindSteamArt(steamPath, appId, out cover, out hero);
                            map[id] = new GameItem
                            {
                                Id = id,
                                Title = title,
                                Type = "game",
                                Source = "steam",
                                Platform = "Steam",
                                Badge = "Steam",
                                LaunchTarget = url,
                                ExePath = iconFile,
                                WorkingDir = d,
                                CoverPath = cover,
                                HeroPath = !string.IsNullOrEmpty(hero) ? hero : cover,
                                AccentHex = "#0EA5E9"
                            };
                        }
                        else if (url.StartsWith("com.epicgames.launcher://", StringComparison.OrdinalIgnoreCase))
                        {
                            string normTitle = Regex.Replace(title.ToLowerInvariant(), @"[^a-z0-9]+", "");
                            bool exists = map.Values.Any(x => x.Source == "epic" && Regex.Replace(x.Title.ToLowerInvariant(), @"[^a-z0-9]+", "") == normTitle);
                            if (exists) continue;

                            string id = "epic_" + normTitle;
                            map[id] = new GameItem
                            {
                                Id = id,
                                Title = title,
                                Type = "game",
                                Source = "epic",
                                Platform = "Epic Games",
                                Badge = "Epic Games",
                                LaunchTarget = url,
                                ExePath = iconFile,
                                WorkingDir = !string.IsNullOrEmpty(iconFile) && File.Exists(iconFile) ? Path.GetDirectoryName(iconFile) : d,
                                AccentHex = "#F59E0B"
                            };
                        }
                    }
                    catch { }
                }
            }
        }
    }

    public class MainForm : Form
    {
        private List<GameItem> library = new List<GameItem>();
        private Dictionary<string, Image> imageCache = new Dictionary<string, Image>(StringComparer.OrdinalIgnoreCase);
        private string currentCategory = "all";
        private string currentChip = "all";
        private string searchQuery = "";
        private GameItem selectedItem = null;

        private Panel sidebarPanel;
        private Panel navContainer;
        private Panel mainPanel;
        private Panel topBarPanel;
        private TextBox searchBox;
        private Panel spotlightPanel;
        private FlowLayoutPanel chipsPanel;
        private FlowLayoutPanel gridPanel;
        private Label statusCountLabel;

        private string appDataDir;
        private string dbFilePath;

        public MainForm()
        {
            appDataDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "NexusGameHub");
            if (!Directory.Exists(appDataDir)) Directory.CreateDirectory(appDataDir);
            dbFilePath = Path.Combine(appDataDir, "library.json");

            this.Text = "Nexus Hub — Organizador de Jogos & Emuladores (Steam, Epic Games & Emuladores)";
            this.Size = new Size(1420, 880);
            this.MinimumSize = new Size(1060, 680);
            this.StartPosition = FormStartPosition.CenterScreen;
            this.BackColor = Color.FromArgb(10, 12, 18);
            this.ForeColor = Color.White;
            this.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);
            this.DoubleBuffered = true;

            try
            {
                this.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            }
            catch { }

            BuildLayout();
        }

        protected override void OnShown(EventArgs e)
        {
            base.OnShown(e);
            this.Activate();
            this.BringToFront();
            Application.DoEvents();
            LoadOrScanLibrary(false);
        }

        private void BuildLayout()
        {
            // Sidebar
            sidebarPanel = new Panel
            {
                Dock = DockStyle.Left,
                Width = 265,
                BackColor = Color.FromArgb(14, 17, 26),
                Padding = new Padding(12)
            };

            Label brandTitle = new Label
            {
                Text = "🎮 NEXUS HUB",
                Font = new Font("Segoe UI", 14f, FontStyle.Bold),
                ForeColor = Color.White,
                Location = new Point(16, 18),
                AutoSize = true
            };
            Label brandSub = new Label
            {
                Text = "Jogos, Emuladores, Steam & Epic",
                Font = new Font("Segoe UI", 8.5f, FontStyle.Regular),
                ForeColor = Color.FromArgb(148, 163, 184),
                Location = new Point(18, 44),
                AutoSize = true
            };
            sidebarPanel.Controls.Add(brandTitle);
            sidebarPanel.Controls.Add(brandSub);

            navContainer = new Panel
            {
                Location = new Point(10, 76),
                Size = new Size(245, 580),
                Anchor = AnchorStyles.Top | AnchorStyles.Bottom | AnchorStyles.Left | AnchorStyles.Right,
                AutoScroll = true
            };
            sidebarPanel.Controls.Add(navContainer);

            Button btnAdd = CreateStyledButton("➕ Adicionar Jogo / Emulador", Color.FromArgb(99, 102, 241), Color.White);
            btnAdd.Dock = DockStyle.Bottom;
            btnAdd.Height = 38;
            btnAdd.Click += (s, e) => OpenAddDialog();

            Panel spacerBottom = new Panel { Dock = DockStyle.Bottom, Height = 8, BackColor = Color.Transparent };

            Button btnSync = CreateStyledButton("🔄 Sincronizar Steam, Epic & PC", Color.FromArgb(26, 33, 48), Color.FromArgb(226, 232, 240));
            btnSync.Dock = DockStyle.Bottom;
            btnSync.Height = 36;
            btnSync.Click += (s, e) =>
            {
                btnSync.Text = "⏳ Escaneando...";
                btnSync.Enabled = false;
                Application.DoEvents();
                LoadOrScanLibrary(true);
                btnSync.Text = "🔄 Sincronizar Steam, Epic & PC";
                btnSync.Enabled = true;
            };

            sidebarPanel.Controls.Add(btnSync);
            sidebarPanel.Controls.Add(spacerBottom);
            sidebarPanel.Controls.Add(btnAdd);

            // Main Panel
            mainPanel = new Panel
            {
                Dock = DockStyle.Fill,
                BackColor = Color.FromArgb(10, 12, 18)
            };

            // TopBar
            topBarPanel = new Panel
            {
                Dock = DockStyle.Top,
                Height = 62,
                BackColor = Color.FromArgb(15, 19, 29),
                Padding = new Padding(20, 14, 20, 12)
            };

            Label searchIcon = new Label
            {
                Text = "🔍 Buscar:",
                Font = new Font("Segoe UI", 9.5f, FontStyle.Bold),
                ForeColor = Color.FromArgb(148, 163, 184),
                Location = new Point(20, 20),
                AutoSize = true
            };

            searchBox = new TextBox
            {
                Location = new Point(96, 17),
                Width = 380,
                BackColor = Color.FromArgb(24, 30, 46),
                ForeColor = Color.White,
                BorderStyle = BorderStyle.FixedSingle,
                Font = new Font("Segoe UI", 10.5f)
            };
            searchBox.TextChanged += (s, e) =>
            {
                searchQuery = searchBox.Text.Trim();
                RenderGrid();
            };

            statusCountLabel = new Label
            {
                Text = "0 itens",
                Font = new Font("Segoe UI", 9.5f, FontStyle.Bold),
                ForeColor = Color.FromArgb(148, 163, 184),
                AutoSize = true,
                Location = new Point(500, 20)
            };

            topBarPanel.Controls.Add(searchIcon);
            topBarPanel.Controls.Add(searchBox);
            topBarPanel.Controls.Add(statusCountLabel);

            // Spotlight Banner
            spotlightPanel = new Panel
            {
                Dock = DockStyle.Top,
                Height = 195,
                BackColor = Color.FromArgb(18, 23, 35)
            };
            spotlightPanel.Paint += SpotlightPanel_Paint;

            // Filter Chips Bar
            chipsPanel = new FlowLayoutPanel
            {
                Dock = DockStyle.Top,
                Height = 46,
                BackColor = Color.FromArgb(12, 15, 23),
                Padding = new Padding(16, 7, 16, 5),
                WrapContents = false,
                AutoScroll = true
            };
            BuildFilterChips();

            // Cards Grid
            gridPanel = new FlowLayoutPanel
            {
                Dock = DockStyle.Fill,
                BackColor = Color.FromArgb(10, 12, 18),
                AutoScroll = true,
                Padding = new Padding(18, 14, 18, 30)
            };

            mainPanel.Controls.Add(gridPanel);
            mainPanel.Controls.Add(chipsPanel);
            mainPanel.Controls.Add(spotlightPanel);
            mainPanel.Controls.Add(topBarPanel);

            this.Controls.Add(mainPanel);
            this.Controls.Add(sidebarPanel);
        }

        private void BuildFilterChips()
        {
            chipsPanel.Controls.Clear();
            var chips = new[]
            {
                new { Key = "all", Label = "Todos" },
                new { Key = "featured", Label = "⭐ Seus 6 Principais" },
                new { Key = "game", Label = "🎮 Apenas Jogos" },
                new { Key = "emulator", Label = "🕹️ Apenas Emuladores" },
                new { Key = "switch", Label = "🔴 Switch / Switch 2" },
                new { Key = "ps5", Label = "🔵 PS5 / AstroBot" },
                new { Key = "recomp", Label = "🟣 N64 / Recomp" },
                new { Key = "steam", Label = "Steam" },
                new { Key = "epic", Label = "Epic Games" }
            };

            foreach (var c in chips)
            {
                string key = c.Key;
                bool active = (currentChip == key);
                Button b = new Button
                {
                    Text = c.Label,
                    AutoSize = true,
                    FlatStyle = FlatStyle.Flat,
                    BackColor = active ? Color.FromArgb(99, 102, 241) : Color.FromArgb(23, 29, 44),
                    ForeColor = active ? Color.White : Color.FromArgb(203, 213, 225),
                    Font = new Font("Segoe UI", 8.75f, FontStyle.Bold),
                    Padding = new Padding(6, 2, 6, 2),
                    Margin = new Padding(0, 0, 8, 0),
                    Cursor = Cursors.Hand
                };
                b.FlatAppearance.BorderSize = 1;
                b.FlatAppearance.BorderColor = active ? Color.FromArgb(129, 140, 248) : Color.FromArgb(45, 55, 72);
                b.Click += (s, e) =>
                {
                    currentChip = key;
                    BuildFilterChips();
                    RenderGrid();
                };
                chipsPanel.Controls.Add(b);
            }
        }

        private Button CreateStyledButton(string text, Color bg, Color fg)
        {
            Button b = new Button
            {
                Text = text,
                FlatStyle = FlatStyle.Flat,
                BackColor = bg,
                ForeColor = fg,
                Font = new Font("Segoe UI", 9.25f, FontStyle.Bold),
                Cursor = Cursors.Hand
            };
            b.FlatAppearance.BorderSize = 1;
            b.FlatAppearance.BorderColor = Color.FromArgb(55, 65, 81);
            return b;
        }

        private void LoadOrScanLibrary(bool forceRescan)
        {
            JavaScriptSerializer ser = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
            Dictionary<string, GameItem> existing = new Dictionary<string, GameItem>(StringComparer.OrdinalIgnoreCase);

            if (File.Exists(dbFilePath))
            {
                try
                {
                    var saved = ser.Deserialize<List<GameItem>>(File.ReadAllText(dbFilePath, Encoding.UTF8));
                    if (saved != null && saved.Count > 0)
                    {
                        if (!forceRescan)
                        {
                            library = saved;
                            if (selectedItem == null && library.Count > 0)
                                selectedItem = library.FirstOrDefault(x => x.Featured) ?? library[0];
                            RebuildSidebarNav();
                            RebuildSpotlight();
                            RenderGrid();
                            return;
                        }
                        foreach (var it in saved)
                        {
                            if (!string.IsNullOrEmpty(it.Id)) existing[it.Id] = it;
                        }
                    }
                }
                catch { }
            }

            List<GameItem> scanned = LibraryScanner.ScanAll();
            foreach (var it in scanned)
            {
                if (existing.ContainsKey(it.Id))
                {
                    var old = existing[it.Id];
                    it.Favorite = old.Favorite;
                    it.PlayCount = old.PlayCount;
                    if (!string.IsNullOrEmpty(old.CoverPath) && File.Exists(old.CoverPath))
                        it.CoverPath = old.CoverPath;
                }
            }
            foreach (var kv in existing)
            {
                if (kv.Key.StartsWith("custom_") && !scanned.Any(x => x.Id == kv.Key))
                    scanned.Insert(0, kv.Value);
            }

            library = scanned;
            SaveLibrary();

            if (selectedItem == null && library.Count > 0)
                selectedItem = library.FirstOrDefault(x => x.Featured) ?? library[0];

            RebuildSidebarNav();
            RebuildSpotlight();
            RenderGrid();
        }

        private void SaveLibrary()
        {
            try
            {
                JavaScriptSerializer ser = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
                File.WriteAllText(dbFilePath, ser.Serialize(library), Encoding.UTF8);
            }
            catch { }
        }

        private void RebuildSidebarNav()
        {
            navContainer.Controls.Clear();
            int y = 0;

            var navItems = new[]
            {
                new { Key = "all", Label = "📚 Todos os Itens", Count = library.Count },
                new { Key = "featured", Label = "🌟 Seus 6 Destaques", Count = library.Count(x => x.Featured) },
                new { Key = "emulator", Label = "🕹️ Emuladores", Count = library.Count(x => x.Type == "emulator") },
                new { Key = "steam", Label = "🔵 Steam", Count = library.Count(x => x.Source == "steam") },
                new { Key = "epic", Label = "⚡ Epic Games", Count = library.Count(x => x.Source == "epic") },
                new { Key = "local", Label = "💻 Jogos PC / Locais", Count = library.Count(x => x.Source == "local") },
                new { Key = "favorites", Label = "❤️ Favoritos", Count = library.Count(x => x.Favorite) }
            };

            foreach (var nav in navItems)
            {
                string key = nav.Key;
                bool active = (currentCategory == key);
                Button b = new Button
                {
                    Text = string.Format("{0}   ({1})", nav.Label, nav.Count),
                    TextAlign = ContentAlignment.MiddleLeft,
                    Location = new Point(0, y),
                    Size = new Size(225, 36),
                    FlatStyle = FlatStyle.Flat,
                    BackColor = active ? Color.FromArgb(49, 46, 129) : Color.Transparent,
                    ForeColor = active ? Color.White : Color.FromArgb(203, 213, 225),
                    Font = new Font("Segoe UI", 9.5f, active ? FontStyle.Bold : FontStyle.Regular),
                    Cursor = Cursors.Hand
                };
                b.FlatAppearance.BorderSize = 0;
                b.Click += (s, e) =>
                {
                    currentCategory = key;
                    RebuildSidebarNav();
                    RenderGrid();
                };
                navContainer.Controls.Add(b);
                y += 39;
            }

            y += 10;
            Label quickHeader = new Label
            {
                Text = "ACESSO RÁPIDO (SEUS ATALHOS)",
                Font = new Font("Segoe UI", 7.75f, FontStyle.Bold),
                ForeColor = Color.FromArgb(100, 116, 139),
                Location = new Point(4, y),
                AutoSize = true
            };
            navContainer.Controls.Add(quickHeader);
            y += 22;

            foreach (var feat in library.Where(x => x.Featured))
            {
                GameItem itemRef = feat;
                Button qb = new Button
                {
                    Text = "▶  " + itemRef.Title,
                    TextAlign = ContentAlignment.MiddleLeft,
                    Location = new Point(0, y),
                    Size = new Size(225, 31),
                    FlatStyle = FlatStyle.Flat,
                    BackColor = Color.FromArgb(20, 26, 40),
                    ForeColor = Color.FromArgb(226, 232, 240),
                    Font = new Font("Segoe UI", 8.75f, FontStyle.Bold),
                    Cursor = Cursors.Hand
                };
                qb.FlatAppearance.BorderSize = 1;
                qb.FlatAppearance.BorderColor = Color.FromArgb(35, 45, 65);
                qb.Click += (s, e) =>
                {
                    selectedItem = itemRef;
                    RebuildSpotlight();
                    LaunchGame(itemRef);
                };
                navContainer.Controls.Add(qb);
                y += 35;
            }
        }

        private Image GetItemImage(GameItem item)
        {
            if (item == null) return null;
            string key = item.Id + "|" + (item.CoverPath ?? "");
            if (imageCache.ContainsKey(key)) return imageCache[key];

            Image result = null;
            try
            {
                if (!string.IsNullOrEmpty(item.CoverPath) && File.Exists(item.CoverPath))
                {
                    using (var fs = new FileStream(item.CoverPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
                    {
                        result = Image.FromStream(fs);
                    }
                }
                else
                {
                    string srcExe = !string.IsNullOrEmpty(item.ExePath) && File.Exists(item.ExePath)
                        ? item.ExePath
                        : (!string.IsNullOrEmpty(item.LaunchTarget) && File.Exists(item.LaunchTarget) ? item.LaunchTarget : "");

                    if (!string.IsNullOrEmpty(srcExe))
                    {
                        Icon ico = Icon.ExtractAssociatedIcon(srcExe);
                        if (ico != null)
                        {
                            result = ico.ToBitmap();
                        }
                    }
                }
            }
            catch { }

            imageCache[key] = result;
            return result;
        }

        private void RebuildSpotlight()
        {
            spotlightPanel.Controls.Clear();
            if (selectedItem == null)
            {
                spotlightPanel.Invalidate();
                return;
            }

            int leftX = 165;
            Label badgeLbl = new Label
            {
                Text = (selectedItem.Type == "emulator" ? "🕹️ EMULADOR" : "🎮 JOGO") + "  •  " + (selectedItem.Platform ?? "PC").ToUpperInvariant(),
                Font = new Font("Segoe UI", 8.5f, FontStyle.Bold),
                ForeColor = Color.FromArgb(165, 180, 252),
                BackColor = Color.Transparent,
                Location = new Point(leftX, 22),
                AutoSize = true
            };

            Label titleLbl = new Label
            {
                Text = selectedItem.Title,
                Font = new Font("Segoe UI", 20f, FontStyle.Bold),
                ForeColor = Color.White,
                BackColor = Color.Transparent,
                Location = new Point(leftX - 2, 44),
                AutoSize = true
            };

            string targetInfo = !string.IsNullOrEmpty(selectedItem.ExePath) ? selectedItem.ExePath : selectedItem.LaunchTarget;
            Label pathLbl = new Label
            {
                Text = "📁 " + targetInfo + (selectedItem.PlayCount > 0 ? string.Format("   •   🔥 Iniciado {0}x", selectedItem.PlayCount) : ""),
                Font = new Font("Segoe UI", 9f, FontStyle.Regular),
                ForeColor = Color.FromArgb(148, 163, 184),
                BackColor = Color.Transparent,
                Location = new Point(leftX, 88),
                AutoSize = true
            };

            Button btnPlay = CreateStyledButton(
                selectedItem.Type == "emulator" ? "▶  ABRIR EMULADOR AGORA" : "▶  JOGAR AGORA",
                Color.FromArgb(16, 185, 129),
                Color.White
            );
            btnPlay.Font = new Font("Segoe UI", 10.5f, FontStyle.Bold);
            btnPlay.Location = new Point(leftX, 124);
            btnPlay.Size = new Size(235, 44);
            btnPlay.FlatAppearance.BorderSize = 0;
            btnPlay.Click += (s, e) => LaunchGame(selectedItem);

            Button btnFav = CreateStyledButton(
                selectedItem.Favorite ? "❤️ Favorito" : "🤍 Favoritar",
                selectedItem.Favorite ? Color.FromArgb(136, 19, 55) : Color.FromArgb(30, 41, 59),
                Color.White
            );
            btnFav.Location = new Point(leftX + 245, 124);
            btnFav.Size = new Size(125, 44);
            btnFav.Click += (s, e) =>
            {
                selectedItem.Favorite = !selectedItem.Favorite;
                SaveLibrary();
                RebuildSidebarNav();
                RebuildSpotlight();
                RenderGrid();
            };

            Button btnFolder = CreateStyledButton("📂 Abrir Pasta", Color.FromArgb(30, 41, 59), Color.White);
            btnFolder.Location = new Point(leftX + 380, 124);
            btnFolder.Size = new Size(135, 44);
            btnFolder.Click += (s, e) => OpenItemFolder(selectedItem);

            Button btnCover = CreateStyledButton("🖼️ Trocar Capa", Color.FromArgb(30, 41, 59), Color.White);
            btnCover.Location = new Point(leftX + 525, 124);
            btnCover.Size = new Size(135, 44);
            btnCover.Click += (s, e) => PickCustomCover(selectedItem);

            spotlightPanel.Controls.Add(badgeLbl);
            spotlightPanel.Controls.Add(titleLbl);
            spotlightPanel.Controls.Add(pathLbl);
            spotlightPanel.Controls.Add(btnPlay);
            spotlightPanel.Controls.Add(btnFav);
            spotlightPanel.Controls.Add(btnFolder);
            spotlightPanel.Controls.Add(btnCover);
            spotlightPanel.Invalidate();
        }

        private void SpotlightPanel_Paint(object sender, PaintEventArgs e)
        {
            Graphics g = e.Graphics;
            g.SmoothingMode = SmoothingMode.HighQuality;

            using (LinearGradientBrush bgBrush = new LinearGradientBrush(
                spotlightPanel.ClientRectangle,
                Color.FromArgb(24, 30, 52),
                Color.FromArgb(12, 15, 24),
                LinearGradientMode.Horizontal))
            {
                g.FillRectangle(bgBrush, spotlightPanel.ClientRectangle);
            }

            if (selectedItem == null) return;

            Rectangle posterRect = new Rectangle(24, 18, 120, 158);
            using (SolidBrush cardBg = new SolidBrush(Color.FromArgb(15, 20, 32)))
            {
                g.FillRectangle(cardBg, posterRect);
            }

            Image img = GetItemImage(selectedItem);
            if (img != null)
            {
                bool isFullCover = !string.IsNullOrEmpty(selectedItem.CoverPath) && File.Exists(selectedItem.CoverPath);
                if (isFullCover)
                    g.DrawImage(img, posterRect);
                else
                    g.DrawImage(img, new Rectangle(posterRect.X + 28, posterRect.Y + 46, 64, 64));
            }

            using (Pen borderPen = new Pen(Color.FromArgb(70, 99, 102, 241), 2))
            {
                g.DrawRectangle(borderPen, posterRect);
            }
        }

        private List<GameItem> GetFilteredItems()
        {
            return library.Where(item =>
            {
                if (currentCategory == "featured" && !item.Featured) return false;
                if (currentCategory == "emulator" && item.Type != "emulator") return false;
                if (currentCategory == "steam" && item.Source != "steam") return false;
                if (currentCategory == "epic" && item.Source != "epic") return false;
                if (currentCategory == "local" && item.Source != "local") return false;
                if (currentCategory == "favorites" && !item.Favorite) return false;

                if (currentChip == "featured" && !item.Featured) return false;
                if (currentChip == "game" && item.Type != "game") return false;
                if (currentChip == "emulator" && item.Type != "emulator") return false;
                if (currentChip == "steam" && item.Source != "steam") return false;
                if (currentChip == "epic" && item.Source != "epic") return false;
                if (currentChip == "switch")
                {
                    string h = (item.Title + " " + item.Platform + " " + item.Badge).ToLowerInvariant();
                    if (!h.Contains("switch") && !h.Contains("lichii") && !h.Contains("ryujinx") && !h.Contains("mario") && !h.Contains("donkey"))
                        return false;
                }
                if (currentChip == "ps5")
                {
                    string h = (item.Title + " " + item.Platform + " " + item.Badge).ToLowerInvariant();
                    if (!h.Contains("ps5") && !h.Contains("astro") && !h.Contains("kyty"))
                        return false;
                }
                if (currentChip == "recomp")
                {
                    string h = (item.Title + " " + item.Platform + " " + item.Badge).ToLowerInvariant();
                    if (!h.Contains("recomp") && !h.Contains("hookshot") && !h.Contains("zelda") && !h.Contains("mario kart"))
                        return false;
                }

                if (!string.IsNullOrEmpty(searchQuery))
                {
                    string h = (item.Title + " " + item.Platform + " " + item.Badge + " " + item.Source).ToLowerInvariant();
                    if (!h.Contains(searchQuery.ToLowerInvariant()))
                        return false;
                }
                return true;
            }).ToList();
        }

        private void RenderGrid()
        {
            gridPanel.SuspendLayout();
            foreach (Control c in gridPanel.Controls) c.Dispose();
            gridPanel.Controls.Clear();

            var items = GetFilteredItems();
            statusCountLabel.Text = string.Format("{0} itens exibidos", items.Count);

            foreach (var item in items)
            {
                GameCardControl card = new GameCardControl(item, GetItemImage(item), item == selectedItem);
                card.CardClicked += (s, e) =>
                {
                    selectedItem = item;
                    RebuildSpotlight();
                    foreach (Control ctrl in gridPanel.Controls)
                    {
                        var gc = ctrl as GameCardControl;
                        if (gc != null) gc.SetSelected(gc.Item == selectedItem);
                    }
                };
                card.PlayClicked += (s, e) =>
                {
                    selectedItem = item;
                    RebuildSpotlight();
                    LaunchGame(item);
                };
                gridPanel.Controls.Add(card);
            }

            gridPanel.ResumeLayout();
        }

        public void LaunchGame(GameItem item)
        {
            if (item == null) return;
            try
            {
                string target = item.LaunchTarget;
                if (string.IsNullOrEmpty(target)) target = item.ExePath;

                if (target.StartsWith("steam://", StringComparison.OrdinalIgnoreCase) ||
                    target.StartsWith("com.epicgames.launcher://", StringComparison.OrdinalIgnoreCase) ||
                    target.StartsWith("uplay://", StringComparison.OrdinalIgnoreCase) ||
                    target.EndsWith(".lnk", StringComparison.OrdinalIgnoreCase))
                {
                    Process.Start(new ProcessStartInfo
                    {
                        FileName = target,
                        UseShellExecute = true
                    });
                }
                else
                {
                    string exe = File.Exists(target) ? target : item.ExePath;
                    if (!File.Exists(exe))
                    {
                        MessageBox.Show("Arquivo executável não encontrado:\n" + exe, "Nexus Hub", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                        return;
                    }
                    ProcessStartInfo psi = new ProcessStartInfo
                    {
                        FileName = exe,
                        Arguments = item.Arguments ?? "",
                        WorkingDirectory = !string.IsNullOrEmpty(item.WorkingDir) && Directory.Exists(item.WorkingDir)
                            ? item.WorkingDir
                            : Path.GetDirectoryName(exe),
                        UseShellExecute = true
                    };
                    Process.Start(psi);
                }

                item.PlayCount++;
                SaveLibrary();
                RebuildSpotlight();
            }
            catch (Exception ex)
            {
                MessageBox.Show("Erro ao iniciar " + item.Title + ":\n" + ex.Message, "Nexus Hub", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private void OpenItemFolder(GameItem item)
        {
            if (item == null) return;
            try
            {
                if (!string.IsNullOrEmpty(item.ExePath) && File.Exists(item.ExePath))
                {
                    Process.Start("explorer.exe", "/select,\"" + item.ExePath + "\"");
                    return;
                }
                if (!string.IsNullOrEmpty(item.WorkingDir) && Directory.Exists(item.WorkingDir))
                {
                    Process.Start("explorer.exe", "\"" + item.WorkingDir + "\"");
                    return;
                }
                if (!string.IsNullOrEmpty(item.LaunchTarget) && File.Exists(item.LaunchTarget))
                {
                    Process.Start("explorer.exe", "/select,\"" + item.LaunchTarget + "\"");
                    return;
                }
            }
            catch { }
        }

        private void PickCustomCover(GameItem item)
        {
            using (OpenFileDialog ofd = new OpenFileDialog())
            {
                ofd.Title = "Selecionar Capa para " + item.Title;
                ofd.Filter = "Imagens (*.png;*.jpg;*.jpeg;*.bmp)|*.png;*.jpg;*.jpeg;*.bmp";
                if (ofd.ShowDialog() == DialogResult.OK)
                {
                    item.CoverPath = ofd.FileName;
                    SaveLibrary();
                    RebuildSpotlight();
                    RenderGrid();
                }
            }
        }

        private void OpenAddDialog()
        {
            using (OpenFileDialog ofd = new OpenFileDialog())
            {
                ofd.Title = "Selecionar Jogo, Emulador ou Atalho (.exe, .lnk, .url)";
                ofd.Filter = "Jogos, Emuladores e Atalhos (*.exe;*.lnk;*.url;*.bat)|*.exe;*.lnk;*.url;*.bat|Todos os arquivos (*.*)|*.*";
                ofd.InitialDirectory = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
                if (ofd.ShowDialog() == DialogResult.OK)
                {
                    string file = ofd.FileName;
                    string title = Path.GetFileNameWithoutExtension(file).Replace(" - Atalho", "").Trim();
                    DialogResult isEmuRes = MessageBox.Show(
                        "Este item (\"" + title + "\") é um EMULADOR?\n\nClique em 'Sim' para Emulador ou 'Não' para Jogo.",
                        "Classificar Item",
                        MessageBoxButtons.YesNo,
                        MessageBoxIcon.Question
                    );
                    bool isEmu = (isEmuRes == DialogResult.Yes);
                    GameItem newItem = new GameItem
                    {
                        Id = "custom_" + Guid.NewGuid().ToString("N").Substring(0, 8),
                        Title = title,
                        Type = isEmu ? "emulator" : "game",
                        Source = isEmu ? "emulator" : "local",
                        Platform = isEmu ? "Emulador" : "PC Local",
                        Badge = isEmu ? "Emulador" : "PC",
                        LaunchTarget = file,
                        ExePath = file,
                        WorkingDir = Path.GetDirectoryName(file),
                        Featured = true,
                        Favorite = true,
                        AccentHex = isEmu ? "#8B5CF6" : "#3B82F6"
                    };
                    library.Insert(0, newItem);
                    selectedItem = newItem;
                    SaveLibrary();
                    RebuildSidebarNav();
                    RebuildSpotlight();
                    RenderGrid();
                }
            }
        }
    }

    public class GameCardControl : Control
    {
        public GameItem Item { get; private set; }
        private Image itemImg;
        private bool isHovered = false;
        private bool isPlayBtnHovered = false;
        private bool isSelected = false;
        private Rectangle playBtnRect;

        public event EventHandler CardClicked;
        public event EventHandler PlayClicked;

        public GameCardControl(GameItem item, Image img, bool selected)
        {
            this.Item = item;
            this.itemImg = img;
            this.isSelected = selected;
            this.Size = new Size(176, 260);
            this.Margin = new Padding(0, 0, 16, 16);
            this.Cursor = Cursors.Hand;
            this.DoubleBuffered = true;
            this.playBtnRect = new Rectangle(14, 166, 148, 34);
        }

        public void SetSelected(bool sel)
        {
            if (isSelected != sel)
            {
                isSelected = sel;
                Invalidate();
            }
        }

        protected override void OnMouseEnter(EventArgs e)
        {
            base.OnMouseEnter(e);
            isHovered = true;
            Invalidate();
        }

        protected override void OnMouseLeave(EventArgs e)
        {
            base.OnMouseLeave(e);
            isHovered = false;
            isPlayBtnHovered = false;
            Invalidate();
        }

        protected override void OnMouseMove(MouseEventArgs e)
        {
            base.OnMouseMove(e);
            bool overBtn = playBtnRect.Contains(e.Location);
            if (overBtn != isPlayBtnHovered)
            {
                isPlayBtnHovered = overBtn;
                Invalidate();
            }
        }

        protected override void OnMouseClick(MouseEventArgs e)
        {
            base.OnMouseClick(e);
            if (isHovered && playBtnRect.Contains(e.Location))
            {
                if (PlayClicked != null) PlayClicked(this, EventArgs.Empty);
            }
            else
            {
                if (CardClicked != null) CardClicked(this, EventArgs.Empty);
            }
        }

        protected override void OnDoubleClick(EventArgs e)
        {
            base.OnDoubleClick(e);
            if (PlayClicked != null) PlayClicked(this, EventArgs.Empty);
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            Graphics g = e.Graphics;
            g.SmoothingMode = SmoothingMode.HighQuality;
            g.InterpolationMode = InterpolationMode.HighQualityBicubic;

            Rectangle fullRect = new Rectangle(0, 0, Width - 1, Height - 1);
            Rectangle artRect = new Rectangle(1, 1, Width - 2, 206);
            Rectangle footerRect = new Rectangle(1, 207, Width - 2, Height - 208);

            // Background art area
            bool hasFullCover = itemImg != null && !string.IsNullOrEmpty(Item.CoverPath) && File.Exists(Item.CoverPath);
            if (hasFullCover)
            {
                g.DrawImage(itemImg, artRect);
            }
            else
            {
                Color topCol = Item.Type == "emulator" ? Color.FromArgb(46, 26, 71) : (Item.Source == "epic" ? Color.FromArgb(45, 35, 20) : Color.FromArgb(22, 34, 56));
                using (LinearGradientBrush b = new LinearGradientBrush(artRect, topCol, Color.FromArgb(14, 18, 28), LinearGradientMode.Vertical))
                {
                    g.FillRectangle(b, artRect);
                }

                // Icon halo
                Rectangle haloRect = new Rectangle((Width - 76) / 2, 42, 76, 76);
                using (SolidBrush hb = new SolidBrush(Color.FromArgb(35, 255, 255, 255)))
                {
                    g.FillEllipse(hb, haloRect);
                }
                if (itemImg != null)
                {
                    g.DrawImage(itemImg, new Rectangle((Width - 48) / 2, 56, 48, 48));
                }
                else
                {
                    string initial = !string.IsNullOrEmpty(Item.Title) ? Item.Title.Substring(0, 1).ToUpperInvariant() : "?";
                    using (Font f = new Font("Segoe UI", 20f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                    {
                        g.DrawString(initial, f, Brushes.White, haloRect, sf);
                    }
                }

                using (Font tf = new Font("Segoe UI", 9.5f, FontStyle.Bold))
                using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                {
                    g.DrawString(Item.Title, tf, Brushes.White, new RectangleF(10, 128, Width - 20, 44), sf);
                }
            }

            // Badge top-left
            string badgeText = (Item.Badge ?? Item.Platform ?? "PC");
            Color badgeBg = Item.Type == "emulator"
                ? Color.FromArgb(220, 109, 40, 217)
                : (Item.Source == "steam" ? Color.FromArgb(220, 14, 116, 144) : (Item.Source == "epic" ? Color.FromArgb(220, 180, 83, 9) : Color.FromArgb(210, 30, 41, 59)));
            using (Font bf = new Font("Segoe UI", 7.5f, FontStyle.Bold))
            {
                SizeF bSize = g.MeasureString(badgeText, bf);
                Rectangle bRect = new Rectangle(8, 8, (int)bSize.Width + 10, 20);
                using (SolidBrush bb = new SolidBrush(badgeBg))
                {
                    g.FillRectangle(bb, bRect);
                }
                g.DrawString(badgeText, bf, Brushes.White, 13, 11);
            }

            if (Item.Featured || Item.Favorite)
            {
                using (Font ff = new Font("Segoe UI", 9f, FontStyle.Bold))
                {
                    g.DrawString(Item.Featured ? "⭐" : "❤️", ff, Brushes.Gold, Width - 28, 8);
                }
            }

            // Hover Play Button
            if (isHovered)
            {
                using (SolidBrush overlay = new SolidBrush(Color.FromArgb(150, 9, 11, 16)))
                {
                    g.FillRectangle(overlay, new Rectangle(1, 150, Width - 2, 57));
                }
                Color btnColor = isPlayBtnHovered ? Color.FromArgb(5, 150, 105) : Color.FromArgb(16, 185, 129);
                using (SolidBrush pb = new SolidBrush(btnColor))
                {
                    g.FillRectangle(pb, playBtnRect);
                }
                string playTxt = Item.Type == "emulator" ? "▶ ABRIR" : "▶ JOGAR";
                using (Font pf = new Font("Segoe UI", 9.25f, FontStyle.Bold))
                using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                {
                    g.DrawString(playTxt, pf, Brushes.White, playBtnRect, sf);
                }
            }

            // Footer
            using (SolidBrush fb = new SolidBrush(Color.FromArgb(22, 27, 40)))
            {
                g.FillRectangle(fb, footerRect);
            }

            using (Font titleF = new Font("Segoe UI", 9.25f, FontStyle.Bold))
            using (StringFormat sf = new StringFormat { Trimming = StringTrimming.EllipsisCharacter, FormatFlags = StringFormatFlags.NoWrap })
            {
                g.DrawString(Item.Title, titleF, Brushes.White, new RectangleF(8, 212, Width - 16, 20), sf);
            }

            string subTxt = (Item.Platform ?? "PC") + (Item.Type == "emulator" ? " • Emulador" : " • Jogo");
            using (Font subF = new Font("Segoe UI", 7.75f, FontStyle.Regular))
            using (SolidBrush sb = new SolidBrush(Color.FromArgb(148, 163, 184)))
            using (StringFormat sf = new StringFormat { Trimming = StringTrimming.EllipsisCharacter, FormatFlags = StringFormatFlags.NoWrap })
            {
                g.DrawString(subTxt, subF, sb, new RectangleF(8, 234, Width - 16, 18), sf);
            }

            // Border
            Color borderCol = isSelected
                ? Color.FromArgb(99, 102, 241)
                : (isHovered ? Color.FromArgb(148, 163, 184) : Color.FromArgb(35, 43, 62));
            using (Pen p = new Pen(borderCol, isSelected ? 2f : 1f))
            {
                g.DrawRectangle(p, fullRect);
            }
        }
    }

    static class Program
    {
        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new MainForm());
        }
    }
}
