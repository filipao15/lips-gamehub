import os

cs_code = r'''using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;

namespace LipsGamehub
{
    #region Data Models
    public class GameItem
    {
        public string Id { get; set; }
        public string Title { get; set; }
        public string CleanTitle { get; set; }
        public string Type { get; set; }        // "pc", "steam", "epic", "emulator", "app"
        public string Source { get; set; }      // "steam", "epic", "desktop", "app"
        public string Hub { get; set; }         // "pc", "snes", "mastersystem", "virtuanes", "apps"
        public string Platform { get; set; }
        public string Badge { get; set; }
        public string ExePath { get; set; }
        public string WorkingDir { get; set; }
        public string Arguments { get; set; }
        public string CoverPath { get; set; }
        public string HeroPath { get; set; }
        public string LaunchTarget { get; set; }
        public int PlayCount { get; set; }
        public DateTime? LastPlayed { get; set; }
        public string RegionTag { get; set; }
        public bool Classic { get; set; }
        public bool Featured { get; set; }
        public string PlayTimeDisplay { get; set; }
        public string AccentHex { get; set; }
    }

    public class EmulatorEntry
    {
        public string Id;
        public string Name;
        public string Category;
        public string Path;
        public string Args;
        public string WorkingDir;
        public string IconEmoji;
        public string Badge;
        public Color ColorStart;
        public Color ColorEnd;
    }

    public class EmulatorHubCard
    {
        public string Key;
        public string Title;
        public string Badge;
        public string RomsBadge;
        public string Description;
        public string ExePath;
        public string WorkingDir;
        public string Args;
        public Color ColorStart;
        public Color ColorEnd;
        public string IconEmoji;
        public string TopGames;
    }

    public class NewsBannerCard
    {
        public string Key;
        public string TimeLabel;
        public string Category;
        public string Title;
        public string Subtitle;
        public Color ColorStart;
        public Color ColorEnd;
    }

    public class TabConfig
    {
        public List<string> Order = new List<string> { "NOVIDADES •", "PROGRAMAS", "RECOMENDADOS", "EMULADORES" };
        public Dictionary<string, bool> Visibility = new Dictionary<string, bool>(StringComparer.OrdinalIgnoreCase)
        {
            { "NOVIDADES •", true },
            { "PROGRAMAS", true },
            { "RECOMENDADOS", true },
            { "EMULADORES", true }
        };
    }
    #endregion

    #region Audio Chime Synthesizer
    public static class SoundFX
    {
        private static byte[] wavBytes = null;

        public static void Init()
        {
            string appData = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "LipsGamehub");
            string wavFile = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "launch_chime.wav");
            string wavFileAppData = Path.Combine(appData, "launch_chime.wav");

            if (File.Exists(wavFile))
            {
                try { wavBytes = File.ReadAllBytes(wavFile); return; } catch { }
            }
            if (File.Exists(wavFileAppData))
            {
                try { wavBytes = File.ReadAllBytes(wavFileAppData); return; } catch { }
            }

            // High Quality Acoustic Harmonic Arpeggio: C5 (523.25Hz) -> E5 (659.25Hz) -> G5 (783.99Hz) -> C6 (1046.5Hz)
            try
            {
                int sampleRate = 44100;
                double duration = 0.85;
                int totalSamples = (int)(sampleRate * duration);
                short[] samples = new short[totalSamples];

                double[] freqs = new double[] { 523.25, 659.25, 783.99, 1046.50 };
                double noteDuration = 0.11;

                for (int i = 0; i < totalSamples; i++)
                {
                    double t = (double)i / sampleRate;
                    double sampleVal = 0.0;

                    for (int n = 0; n < freqs.Length; n++)
                    {
                        double noteStartTime = n * noteDuration;
                        if (t >= noteStartTime)
                        {
                            double noteT = t - noteStartTime;
                            double decay = Math.Exp(-noteT * 4.8);
                            double tone = Math.Sin(2.0 * Math.PI * freqs[n] * noteT) * 0.70
                                        + Math.Sin(2.0 * Math.PI * (freqs[n] * 2.0) * noteT) * 0.22
                                        + Math.Sin(2.0 * Math.PI * (freqs[n] * 3.0) * noteT) * 0.08;
                            sampleVal += tone * decay;
                        }
                    }

                    sampleVal = Math.Max(-1.0, Math.Min(1.0, sampleVal * 0.40));
                    samples[i] = (short)(sampleVal * 32767);
                }

                using (MemoryStream ms = new MemoryStream())
                using (BinaryWriter bw = new BinaryWriter(ms))
                {
                    bw.Write(Encoding.ASCII.GetBytes("RIFF"));
                    bw.Write(36 + totalSamples * 2);
                    bw.Write(Encoding.ASCII.GetBytes("WAVE"));
                    bw.Write(Encoding.ASCII.GetBytes("fmt "));
                    bw.Write(16);
                    bw.Write((short)1); // PCM
                    bw.Write((short)1); // Mono
                    bw.Write(sampleRate);
                    bw.Write(sampleRate * 2);
                    bw.Write((short)2);
                    bw.Write((short)16);
                    bw.Write(Encoding.ASCII.GetBytes("data"));
                    bw.Write(totalSamples * 2);
                    for (int i = 0; i < totalSamples; i++)
                    {
                        bw.Write(samples[i]);
                    }
                    wavBytes = ms.ToArray();
                }

                try
                {
                    if (!Directory.Exists(appData)) Directory.CreateDirectory(appData);
                    File.WriteAllBytes(wavFileAppData, wavBytes);
                }
                catch { }
            }
            catch { }
        }

        public static void PlayLaunchChime()
        {
            if (wavBytes == null) return;
            try
            {
                System.Threading.ThreadPool.QueueUserWorkItem(delegate
                {
                    try
                    {
                        using (MemoryStream ms = new MemoryStream(wavBytes))
                        using (System.Media.SoundPlayer sp = new System.Media.SoundPlayer(ms))
                        {
                            sp.Play();
                        }
                    }
                    catch { }
                });
            }
            catch { }
        }
    }
    #endregion

    #region Xbox Controller Support (XInput Native P/Invoke)
    public static class XboxController
    {
        [StructLayout(LayoutKind.Sequential)]
        public struct XINPUT_STATE
        {
            public uint dwPacketNumber;
            public XINPUT_GAMEPAD Gamepad;
        }

        [StructLayout(LayoutKind.Sequential)]
        public struct XINPUT_GAMEPAD
        {
            public ushort wButtons;
            public byte bLeftTrigger;
            public byte bRightTrigger;
            public short sThumbLX;
            public short sThumbLY;
            public short sThumbRX;
            public short sThumbRY;
        }

        [DllImport("xinput1_4.dll", EntryPoint = "XInputGetState", CallingConvention = CallingConvention.Winapi)]
        private static extern int XInputGetState14(int dwUserIndex, ref XINPUT_STATE pState);

        [DllImport("xinput1_3.dll", EntryPoint = "XInputGetState", CallingConvention = CallingConvention.Winapi)]
        private static extern int XInputGetState13(int dwUserIndex, ref XINPUT_STATE pState);

        public const ushort DPAD_UP = 0x0001;
        public const ushort DPAD_DOWN = 0x0002;
        public const ushort DPAD_LEFT = 0x0004;
        public const ushort DPAD_RIGHT = 0x0008;
        public const ushort START = 0x0010;
        public const ushort BACK = 0x0020;
        public const ushort LEFT_SHOULDER = 0x0100;
        public const ushort RIGHT_SHOULDER = 0x0200;
        public const ushort A = 0x1000;
        public const ushort B = 0x2000;
        public const ushort X = 0x4000;
        public const ushort Y = 0x8000;

        private static bool isXInput14Available = true;
        public static bool IsConnected { get; private set; }

        public static bool GetState(int userIndex, out ushort buttons, out short thumbX, out short thumbY)
        {
            buttons = 0; thumbX = 0; thumbY = 0;
            XINPUT_STATE state = new XINPUT_STATE();
            int res = 1;

            if (isXInput14Available)
            {
                try { res = XInputGetState14(userIndex, ref state); }
                catch { isXInput14Available = false; }
            }

            if (!isXInput14Available)
            {
                try { res = XInputGetState13(userIndex, ref state); }
                catch { res = 1; }
            }

            if (res == 0)
            {
                IsConnected = true;
                buttons = state.Gamepad.wButtons;
                thumbX = state.Gamepad.sThumbLX;
                thumbY = state.Gamepad.sThumbLY;
                return true;
            }

            IsConnected = false;
            return false;
        }
    }
    #endregion

    #region Window Dragging & Helper Utilities
    public static class GraphicsUtils
    {
        [DllImport("user32.dll")]
        public static extern bool ReleaseCapture();
        [DllImport("user32.dll")]
        public static extern int SendMessage(IntPtr hWnd, int Msg, int wParam, int lParam);
        public const int WM_NCLBUTTONDOWN = 0xA1;
        public const int HTCAPTION = 0x2;

        public static GraphicsPath CreateRoundedRectangle(Rectangle rect, int radius)
        {
            GraphicsPath path = new GraphicsPath();
            if (radius <= 0)
            {
                path.AddRectangle(rect);
                return path;
            }
            int d = radius * 2;
            path.AddArc(rect.X, rect.Y, d, d, 180, 90);
            path.AddArc(rect.Right - d, rect.Y, d, d, 270, 90);
            path.AddArc(rect.Right - d, rect.Bottom - d, d, d, 0, 90);
            path.AddArc(rect.X, rect.Bottom - d, d, d, 90, 90);
            path.CloseFigure();
            return path;
        }

        public static void DrawShadow(Graphics g, Rectangle r, int radius, int alpha)
        {
            Rectangle s = new Rectangle(r.X - 3, r.Y + 2, r.Width + 6, r.Height + 6);
            using (GraphicsPath p = CreateRoundedRectangle(s, radius + 2))
            using (SolidBrush b = new SolidBrush(Color.FromArgb(Math.Min(255, alpha), 0, 0, 0)))
            {
                g.FillPath(b, p);
            }
        }
    }
    #endregion

    #region Library Scanner (With Strict Cover Validation)
    public static class LibraryScanner
    {
        public const string MasterSystemDesktopRoot = @"C:\Users\Filipe\Desktop\JOGOS\mastersystem_roms+emulador\ALL MASTER SYSTEM ROMS + EMULADOR";
        public const string NintendoRoot = @"D:\HD DE 500GB WD + covers + clone hero + mario\Games\Games da Nintendo";

        public static string SnesEmulatorExe = Path.Combine(NintendoRoot, @"Super Nintendo\Super Nintendo\SNES9X\snes9x-x64.exe");
        public static string VirtuaNesEmulatorExe = Path.Combine(NintendoRoot, @"VirtuaNes\VirtuaNes\VirtuaNES.exe");
        public static string DegaEmulatorExe = Path.Combine(MasterSystemDesktopRoot, @"EMULADOR (DEGA)\dega.exe");

        public static List<GameItem> ScanPurePCGamesWithCoverOnly()
        {
            List<GameItem> list = new List<GameItem>();
            string steamCache = @"C:\Program Files (x86)\Steam\appcache\librarycache";
            string hydraExe = @"C:\Users\Filipe\AppData\Local\Programs\Hydra\Hydra.exe";

            // Known catalog with verified covers
            var catalog = new[]
            {
                new { AppId = "678950", Title = "DRAGON BALL FighterZ", Badge = "Luta / Anime", PlayTime = "TEMPO DE JOGO: 16 MIN", PlayCount = 2, IsHydra = true },
                new { AppId = "2767030", Title = "Marvel Rivals", Badge = "Multiplayer", PlayTime = "TEMPO DE JOGO: 28 MIN", PlayCount = 3, IsHydra = false },
                new { AppId = "2195250", Title = "EA SPORTS FC 26", Badge = "Futebol / Esporte", PlayTime = "TEMPO DE JOGO: 42 MIN", PlayCount = 4, IsHydra = false },
                new { AppId = "2358720", Title = "Black Myth: Wukong", Badge = "Ação / RPG", PlayTime = "TEMPO DE JOGO: 1 HORA", PlayCount = 5, IsHydra = false },
                new { AppId = "1091500", Title = "Cyberpunk 2077", Badge = "RPG / Ação", PlayTime = "TEMPO DE JOGO: 2 HORAS", PlayCount = 6, IsHydra = false },
                new { AppId = "1174180", Title = "Red Dead Redemption 2", Badge = "Mundo Aberto", PlayTime = "TEMPO DE JOGO: 3 HORAS", PlayCount = 7, IsHydra = false },
                new { AppId = "1551360", Title = "Forza Horizon 5", Badge = "Corrida", PlayTime = "PRONTO PARA JOGAR", PlayCount = 1, IsHydra = false },
                new { AppId = "1364780", Title = "Street Fighter™ 6", Badge = "Luta", PlayTime = "PRONTO PARA JOGAR", PlayCount = 1, IsHydra = false },
                new { AppId = "1462040", Title = "FINAL FANTASY VII REMAKE", Badge = "JRPG", PlayTime = "PRONTO PARA JOGAR", PlayCount = 1, IsHydra = false },
                new { AppId = "1623730", Title = "Palworld", Badge = "Aventura", PlayTime = "PRONTO PARA JOGAR", PlayCount = 1, IsHydra = false },
                new { AppId = "1057090", Title = "Ori and the Will of the Wisps", Badge = "Metroidvania", PlayTime = "PRONTO PARA JOGAR", PlayCount = 0, IsHydra = false },
                new { AppId = "1332010", Title = "Stray", Badge = "Aventura", PlayTime = "PRONTO PARA JOGAR", PlayCount = 0, IsHydra = false },
                new { AppId = "1938090", Title = "Call of Duty: Black Ops", Badge = "FPS / Ação", PlayTime = "PRONTO PARA JOGAR", PlayCount = 0, IsHydra = false },
                new { AppId = "1378990", Title = "Crash Bandicoot™ 4", Badge = "Plataforma", PlayTime = "PRONTO PARA JOGAR", PlayCount = 0, IsHydra = false },
                new { AppId = "1517290", Title = "Battlefield™ 2042", Badge = "FPS Online", PlayTime = "PRONTO PARA JOGAR", PlayCount = 0, IsHydra = false },
                new { AppId = "1151640", Title = "Horizon Zero Dawn™", Badge = "Ação / Aventura", PlayTime = "PRONTO PARA JOGAR", PlayCount = 0, IsHydra = false },
                new { AppId = "1262560", Title = "Need for Speed™ Most Wanted", Badge = "Corrida", PlayTime = "PRONTO PARA JOGAR", PlayCount = 0, IsHydra = false }
            };

            foreach (var item in catalog)
            {
                string coverFile = Path.Combine(steamCache, Path.Combine(item.AppId, "library_600x900.jpg"));
                string heroFile = Path.Combine(steamCache, Path.Combine(item.AppId, "library_hero.jpg"));

                // STRICT FILTER: If it has cover, add it. If not, IGNORE!
                if (File.Exists(coverFile))
                {
                    string target = item.IsHydra && File.Exists(hydraExe) ? hydraExe : ("steam://run/" + item.AppId);
                    string args = item.IsHydra && File.Exists(hydraExe) ? ("hydralauncher://run?shop=steam&objectId=" + item.AppId) : "";

                    list.Add(new GameItem
                    {
                        Id = "steam_" + item.AppId,
                        Title = item.Title,
                        CleanTitle = item.Title,
                        Type = "steam",
                        Source = "steam",
                        Hub = "pc",
                        Platform = "PC / Steam",
                        Badge = item.Badge,
                        LaunchTarget = target,
                        ExePath = target,
                        Arguments = args,
                        CoverPath = coverFile,
                        HeroPath = File.Exists(heroFile) ? heroFile : null,
                        Featured = item.PlayCount > 0,
                        PlayCount = item.PlayCount,
                        PlayTimeDisplay = item.PlayTime,
                        AccentHex = "#38BDF8"
                    });
                }
            }

            return list;
        }

        public static List<GameItem> ScanUserTaskbarApps()
        {
            List<GameItem> apps = new List<GameItem>();

            var appDefs = new[]
            {
                new { Title = "Google Chrome", Path = @"C:\Program Files\Google\Chrome\Application\chrome.exe", Args = "", IconEmoji = "🌐" },
                new { Title = "Visual Studio Code", Path = @"C:\Users\Filipe\AppData\Local\Programs\Microsoft VS Code\Code.exe", Args = "", IconEmoji = "💻" },
                new { Title = "Discord", Path = @"C:\Users\Filipe\AppData\Local\Discord\Update.exe", Args = "--processStart Discord.exe", IconEmoji = "💬" },
                new { Title = "Antigravity", Path = @"C:\Users\Filipe\AppData\Local\Programs\antigravity\Antigravity.exe", Args = "", IconEmoji = "✨" },
                new { Title = "Lossless Scaling", Path = @"C:\Users\Filipe\Downloads\Lossless-Scaling-SteamRIP.com\Lossless Scaling\LosslessScaling.exe", Args = "", IconEmoji = "⚡" },
                new { Title = "CapCut", Path = @"C:\Users\Filipe\AppData\Local\CapCut\Apps\CapCut.exe", Args = "", IconEmoji = "🎬" },
                new { Title = "Spotify", Path = @"C:\Users\Filipe\AppData\Roaming\Spotify\Spotify.exe", Args = "", IconEmoji = "🎵" },
                new { Title = "NVIDIA App", Path = @"C:\Program Files\NVIDIA Corporation\NVIDIA App\CEF\NVIDIA App.exe", Args = "", IconEmoji = "🟢" },
                new { Title = "MSI Afterburner", Path = @"C:\Program Files (x86)\MSI Afterburner\MSIAfterburner.exe", Args = "", IconEmoji = "📊" },
                new { Title = "Gerenciador de Tarefas", Path = @"C:\WINDOWS\system32\taskmgr.exe", Args = "", IconEmoji = "📈" },
                new { Title = "Explorador de Arquivos", Path = @"C:\WINDOWS\explorer.exe", Args = "", IconEmoji = "📁" },
                new { Title = "Cloudflare WARP", Path = @"C:\Program Files\Cloudflare\Cloudflare WARP\Cloudflare WARP.exe", Args = "", IconEmoji = "🔒" },
                new { Title = "Epic Games Launcher", Path = @"C:\Program Files\Epic Games\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe", Args = "", IconEmoji = "🚀" }
            };

            foreach (var d in appDefs)
            {
                if (File.Exists(d.Path))
                {
                    apps.Add(new GameItem
                    {
                        Id = "app_" + d.Title.ToLowerInvariant().Replace(" ", "_"),
                        Title = d.Title,
                        CleanTitle = d.Title,
                        Type = "app",
                        Source = "app",
                        Hub = "apps",
                        Platform = "Windows App",
                        Badge = "Aplicativo",
                        LaunchTarget = d.Path,
                        ExePath = d.Path,
                        WorkingDir = Path.GetDirectoryName(d.Path),
                        Arguments = d.Args,
                        Featured = false,
                        PlayTimeDisplay = "PRONTO PARA ABRIR",
                        AccentHex = "#38BDF8"
                    });
                }
            }

            return apps;
        }

        public static List<EmulatorEntry> GetAllUserEmulators()
        {
            List<EmulatorEntry> list = new List<EmulatorEntry>();
            string desktop = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);

            if (File.Exists(SnesEmulatorExe))
            {
                list.Add(new EmulatorEntry
                {
                    Id = "snes9x",
                    Name = "Snes9x (Super Nintendo)",
                    Category = "16-Bit Retrô (804 ROMs)",
                    Path = SnesEmulatorExe,
                    WorkingDir = Path.GetDirectoryName(SnesEmulatorExe),
                    IconEmoji = "🎮",
                    Badge = "804 ROMs",
                    ColorStart = Color.FromArgb(76, 29, 149),
                    ColorEnd = Color.FromArgb(17, 24, 39)
                });
            }

            if (File.Exists(DegaEmulatorExe))
            {
                list.Add(new EmulatorEntry
                {
                    Id = "dega",
                    Name = "Dega (Master System)",
                    Category = "8-Bit Traduzidos (435 ROMs)",
                    Path = DegaEmulatorExe,
                    WorkingDir = Path.GetDirectoryName(DegaEmulatorExe),
                    IconEmoji = "🕹️",
                    Badge = "435 ROMs PT-BR",
                    ColorStart = Color.FromArgb(153, 27, 27),
                    ColorEnd = Color.FromArgb(17, 24, 39)
                });
            }

            if (File.Exists(VirtuaNesEmulatorExe))
            {
                list.Add(new EmulatorEntry
                {
                    Id = "virtuanes",
                    Name = "VirtuaNES (Nintendo 8-Bit)",
                    Category = "Famicom & NES Clássicos",
                    Path = VirtuaNesEmulatorExe,
                    WorkingDir = Path.GetDirectoryName(VirtuaNesEmulatorExe),
                    IconEmoji = "🕹️",
                    Badge = "Famicom",
                    ColorStart = Color.FromArgb(180, 83, 9),
                    ColorEnd = Color.FromArgb(17, 24, 39)
                });
            }

            var deskEmus = new[]
            {
                new { File = "Lichii Switch 2.lnk", Name = "Lichii Switch 2", Cat = "Nintendo Switch Emulator", Emoji = "⚡", Badge = "Switch 2", C1 = Color.FromArgb(236, 72, 153), C2 = Color.FromArgb(30, 58, 138) },
                new { File = "AstroHybrid.lnk", Name = "AstroHybrid", Cat = "Emulador Híbrido", Emoji = "🚀", Badge = "Hybrid", C1 = Color.FromArgb(14, 165, 233), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "AstroBot.lnk", Name = "AstroBot", Cat = "Emulação & Jogo", Emoji = "🤖", Badge = "Astro", C1 = Color.FromArgb(99, 102, 241), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "Mario Kart World.lnk", Name = "Mario Kart World", Cat = "Nintendo Launcher", Emoji = "🏎️", Badge = "Mario Kart", C1 = Color.FromArgb(239, 68, 68), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "Donkey Kong Bananza.lnk", Name = "Donkey Kong Bananza", Cat = "Nintendo Launcher", Emoji = "🍌", Badge = "Donkey Kong", C1 = Color.FromArgb(245, 158, 11), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "RecompLauncher.lnk", Name = "RecompLauncher", Cat = "Zelda Ocarina of Time N64", Emoji = "⚔️", Badge = "Zelda N64", C1 = Color.FromArgb(16, 185, 129), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "Hookshot.lnk", Name = "Hookshot", Cat = "Zelda Launcher / Tools", Emoji = "🪝", Badge = "Hookshot", C1 = Color.FromArgb(59, 130, 246), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "SMS Launcher.lnk", Name = "SMS Launcher", Cat = "Sega Master System Hub", Emoji = "🕹️", Badge = "Sega SMS", C1 = Color.FromArgb(225, 29, 72), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "kyty_launcher.exe - Atalho.lnk", Name = "Kyty (PS4 / PS5)", Cat = "PlayStation 4 & 5 Emulator", Emoji = "🎮", Badge = "PS4 / PS5", C1 = Color.FromArgb(30, 58, 138), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "LDPlayer 14.lnk", Name = "LDPlayer 14", Cat = "Emulador Android High-FPS", Emoji = "📱", Badge = "Android 9", C1 = Color.FromArgb(234, 179, 8), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "LDMultiPlayer.lnk", Name = "LDMultiPlayer", Cat = "Gerenciador Multi-Instâncias", Emoji = "📱", Badge = "Multi-LD", C1 = Color.FromArgb(168, 85, 247), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "GameLoop.lnk", Name = "GameLoop", Cat = "Emulador Android Tencent", Emoji = "🎯", Badge = "GameLoop", C1 = Color.FromArgb(20, 184, 166), C2 = Color.FromArgb(15, 23, 42) }
            };

            foreach (var de in deskEmus)
            {
                string p = Path.Combine(desktop, de.File);
                if (File.Exists(p))
                {
                    list.Add(new EmulatorEntry
                    {
                        Id = de.File.ToLowerInvariant().Replace(" ", "_"),
                        Name = de.Name,
                        Category = de.Cat,
                        Path = p,
                        WorkingDir = desktop,
                        IconEmoji = de.Emoji,
                        Badge = de.Badge,
                        ColorStart = de.C1,
                        ColorEnd = de.C2
                    });
                }
            }

            return list;
        }

        public static List<EmulatorHubCard> GetEmulatorHubs()
        {
            List<EmulatorHubCard> hubs = new List<EmulatorHubCard>();

            hubs.Add(new EmulatorHubCard
            {
                Key = "snes",
                Title = "SUPER NINTENDO 16-BIT",
                Badge = "SNES9X • 16-BIT RETRÔ",
                RomsBadge = "804 ROMS DISPONÍVEIS",
                Description = "Super Mario World • Chrono Trigger • Top Gear • Donkey Kong Country • Mega Man X",
                ExePath = SnesEmulatorExe,
                WorkingDir = File.Exists(SnesEmulatorExe) ? Path.GetDirectoryName(SnesEmulatorExe) : NintendoRoot,
                ColorStart = Color.FromArgb(76, 29, 149),
                ColorEnd = Color.FromArgb(17, 24, 39),
                IconEmoji = "🎮",
                TopGames = "804 ROMs & Clássicos instalados"
            });

            hubs.Add(new EmulatorHubCard
            {
                Key = "mastersystem",
                Title = "SEGA MASTER SYSTEM",
                Badge = "DEGA • 8-BIT TRADUZIDOS",
                RomsBadge = "435 ROMS EM PT-BR",
                Description = "Alex Kidd in Miracle World • Sonic The Hedgehog • Phantasy Star • Shinobi • Castle of Illusion",
                ExePath = DegaEmulatorExe,
                WorkingDir = File.Exists(DegaEmulatorExe) ? Path.GetDirectoryName(DegaEmulatorExe) : MasterSystemDesktopRoot,
                ColorStart = Color.FromArgb(153, 27, 27),
                ColorEnd = Color.FromArgb(17, 24, 39),
                IconEmoji = "🕹️",
                TopGames = "435 Jogos Traduzidos em Português"
            });

            hubs.Add(new EmulatorHubCard
            {
                Key = "virtuanes",
                Title = "NINTENDO 8-BIT (NES)",
                Badge = "VIRTUANES • FAMICOM",
                RomsBadge = "CLÁSSICOS 8-BIT",
                Description = "Super Mario Bros 3 • Duck Tales • Contra • Castlevania • Mega Man 2 • Ninja Gaiden",
                ExePath = VirtuaNesEmulatorExe,
                WorkingDir = File.Exists(VirtuaNesEmulatorExe) ? Path.GetDirectoryName(VirtuaNesEmulatorExe) : NintendoRoot,
                ColorStart = Color.FromArgb(180, 83, 9),
                ColorEnd = Color.FromArgb(17, 24, 39),
                IconEmoji = "🕹️",
                TopGames = "Famicom & Nintendo 8-Bit Clássicos"
            });

            hubs.Add(new EmulatorHubCard
            {
                Key = "nintendo_hd",
                Title = "NINTENDO HD & CUSTOM",
                Badge = "HD & SWITCH COLLECTION",
                RomsBadge = "COLEÇÃO ESPECIAL",
                Description = "Mario Kart World • Donkey Kong Bananza • AstroHybrid • Lichii Switch 2 • SMS Launcher",
                ExePath = Directory.Exists(NintendoRoot) ? NintendoRoot : Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),
                WorkingDir = Directory.Exists(NintendoRoot) ? NintendoRoot : "",
                ColorStart = Color.FromArgb(13, 148, 136),
                ColorEnd = Color.FromArgb(17, 24, 39),
                IconEmoji = "⚡",
                TopGames = "Jogos Nintendo Modernos & Atalhos"
            });

            return hubs;
        }

        public static List<NewsBannerCard> GetNewsBanners()
        {
            return new List<NewsBannerCard>
            {
                new NewsBannerCard
                {
                    Key = "brawlhalla",
                    TimeLabel = "esta semana",
                    Category = "CROSSOVER",
                    Title = "Brawlhalla x My Hero Academia",
                    Subtitle = "Evento Crossover Oficial • Jogue Já",
                    ColorStart = Color.FromArgb(20, 83, 45),
                    ColorEnd = Color.FromArgb(15, 23, 42)
                },
                new NewsBannerCard
                {
                    Key = "peak",
                    TimeLabel = "ontem",
                    Category = "LOJA",
                    Title = "PEAK MERCH SALE 2026",
                    Subtitle = "Coleção Exclusiva de Roupas & Acessórios",
                    ColorStart = Color.FromArgb(67, 56, 202),
                    ColorEnd = Color.FromArgb(15, 23, 42)
                },
                new NewsBannerCard
                {
                    Key = "warframe",
                    TimeLabel = "ontem",
                    Category = "EVENTO",
                    Title = "Promoção TennoGen Warframe",
                    Subtitle = "Novas Skins & Armaduras Criadas pela Comunidade",
                    ColorStart = Color.FromArgb(159, 18, 57),
                    ColorEnd = Color.FromArgb(15, 23, 42)
                },
                new NewsBannerCard
                {
                    Key = "brakkesh",
                    TimeLabel = "esta semana",
                    Category = "DEV BLOG",
                    Title = "Dev Blog: Brakkesh 2.0 — Once More",
                    Subtitle = "Notas de Atualização & Prévias da Temporada",
                    ColorStart = Color.FromArgb(30, 58, 138),
                    ColorEnd = Color.FromArgb(15, 23, 42)
                }
            };
        }
    }
    #endregion

    #region Tab Customization Modal Form
    public class TabCustomizeDialog : Form
    {
        private TabConfig config;
        private CheckedListBox clbTabs;

        public TabCustomizeDialog(TabConfig currentConfig)
        {
            this.config = currentConfig;
            this.Text = "Personalizar Abas — Lip's Gamehub";
            this.Size = new Size(420, 340);
            this.StartPosition = FormStartPosition.CenterParent;
            this.FormBorderStyle = FormBorderStyle.FixedDialog;
            this.MaximizeBox = false;
            this.MinimizeBox = false;
            this.BackColor = Color.FromArgb(15, 20, 28);
            this.ForeColor = Color.White;
            this.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);

            Label lbl = new Label
            {
                Text = "Marque as abas que deseja exibir no Gamehub:",
                Location = new Point(24, 20),
                AutoSize = true,
                Font = new Font("Segoe UI", 10f, FontStyle.Bold),
                ForeColor = Color.FromArgb(56, 189, 248)
            };

            clbTabs = new CheckedListBox
            {
                Location = new Point(24, 52),
                Size = new Size(355, 170),
                BackColor = Color.FromArgb(22, 28, 40),
                ForeColor = Color.White,
                BorderStyle = BorderStyle.FixedSingle,
                Font = new Font("Segoe UI", 10.5f),
                CheckOnClick = true
            };

            foreach (string t in config.Order)
            {
                bool isVis = true;
                if (config.Visibility.ContainsKey(t)) isVis = config.Visibility[t];
                clbTabs.Items.Add(t, isVis);
            }

            Button btnSave = new Button
            {
                Text = "Salvar e Aplicar",
                Location = new Point(235, 242),
                Size = new Size(144, 38),
                BackColor = Color.FromArgb(56, 189, 248),
                ForeColor = Color.Black,
                Font = new Font("Segoe UI", 9.5f, FontStyle.Bold),
                FlatStyle = FlatStyle.Flat,
                Cursor = Cursors.Hand,
                DialogResult = DialogResult.OK
            };
            btnSave.FlatAppearance.BorderSize = 0;
            btnSave.Click += delegate
            {
                for (int i = 0; i < clbTabs.Items.Count; i++)
                {
                    string tabName = clbTabs.Items[i].ToString();
                    config.Visibility[tabName] = clbTabs.GetItemChecked(i);
                }
            };

            Button btnCancel = new Button
            {
                Text = "Cancelar",
                Location = new Point(125, 242),
                Size = new Size(100, 38),
                BackColor = Color.FromArgb(35, 42, 58),
                ForeColor = Color.White,
                Font = new Font("Segoe UI", 9.5f),
                FlatStyle = FlatStyle.Flat,
                Cursor = Cursors.Hand,
                DialogResult = DialogResult.Cancel
            };
            btnCancel.FlatAppearance.BorderSize = 0;

            this.Controls.Add(lbl);
            this.Controls.Add(clbTabs);
            this.Controls.Add(btnCancel);
            this.Controls.Add(btnSave);
            this.AcceptButton = btnSave;
            this.CancelButton = btnCancel;
        }
    }
    #endregion

    #region Search & Emulators Hub Overlay
    public class SearchAndEmulatorsView : UserControl
    {
        private List<GameItem> allGames = new List<GameItem>();
        private List<GameItem> filteredGames = new List<GameItem>();
        private List<EmulatorEntry> allEmulators = new List<EmulatorEntry>();
        private Func<GameItem, Image> imageProvider;

        private TextBox searchInput;
        private VScrollBar vScrollGames;
        private VScrollBar vScrollEmus;

        private int scrollGamesY = 0;
        private int scrollEmusY = 0;
        private int hoveredGameIdx = -1;
        private int hoveredEmuIdx = -1;

        public event Action<object> LaunchRequested;
        public event Action CloseRequested;

        public SearchAndEmulatorsView(Func<GameItem, Image> imgProvider)
        {
            this.imageProvider = imgProvider;
            this.DoubleBuffered = true;
            this.SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint | ControlStyles.OptimizedDoubleBuffer, true);
            this.BackColor = Color.FromArgb(9, 12, 17);

            allEmulators = LibraryScanner.GetAllUserEmulators();

            searchInput = new TextBox
            {
                Font = new Font("Segoe UI", 12f),
                BackColor = Color.FromArgb(24, 32, 46),
                ForeColor = Color.White,
                BorderStyle = BorderStyle.FixedSingle,
                Height = 36
            };
            searchInput.TextChanged += delegate
            {
                FilterGames(searchInput.Text);
                scrollGamesY = 0;
                Invalidate();
            };
            this.Controls.Add(searchInput);

            vScrollGames = new VScrollBar { Width = 12, Minimum = 0, SmallChange = 40, LargeChange = 200 };
            vScrollGames.Scroll += delegate { scrollGamesY = vScrollGames.Value; Invalidate(); };
            this.Controls.Add(vScrollGames);

            vScrollEmus = new VScrollBar { Width = 12, Minimum = 0, SmallChange = 40, LargeChange = 150 };
            vScrollEmus.Scroll += delegate { scrollEmusY = vScrollEmus.Value; Invalidate(); };
            this.Controls.Add(vScrollEmus);
        }

        public void SetGames(List<GameItem> games)
        {
            allGames = games ?? new List<GameItem>();
            FilterGames(searchInput.Text);
            this.Invalidate();
        }

        public void FocusSearch()
        {
            searchInput.SelectAll();
            searchInput.Focus();
        }

        private void FilterGames(string query)
        {
            string q = (query ?? "").Trim().ToLowerInvariant();
            if (string.IsNullOrEmpty(q))
            {
                filteredGames = new List<GameItem>(allGames);
            }
            else
            {
                filteredGames = new List<GameItem>();
                foreach (var g in allGames)
                {
                    if (g.Title.ToLowerInvariant().Contains(q) || (g.Platform != null && g.Platform.ToLowerInvariant().Contains(q)))
                        filteredGames.Add(g);
                }
            }
            RecalcScrollbars();
        }

        protected override void OnResize(EventArgs e)
        {
            base.OnResize(e);
            int topH = 80;
            int rightW = 400;
            int gamesW = this.Width - rightW - 40;

            searchInput.Location = new Point(36, 30);
            searchInput.Width = gamesW - 120;

            vScrollGames.Location = new Point(gamesW - 16, topH);
            vScrollGames.Height = this.Height - topH - 20;

            vScrollEmus.Location = new Point(this.Width - 18, topH);
            vScrollEmus.Height = this.Height - topH - 20;

            RecalcScrollbars();
            Invalidate();
        }

        private void RecalcScrollbars()
        {
            int topH = 80;
            int rightW = 400;
            int gamesW = this.Width - rightW - 40;
            int cols = Math.Max(1, (gamesW - 40) / 190);
            int rows = (filteredGames.Count + cols - 1) / cols;
            int totalGamesH = rows * 280 + 40;

            vScrollGames.Maximum = Math.Max(0, totalGamesH - (this.Height - topH));
            vScrollGames.Visible = vScrollGames.Maximum > 0;

            int totalEmusH = allEmulators.Count * 76 + 40;
            vScrollEmus.Maximum = Math.Max(0, totalEmusH - (this.Height - topH));
            vScrollEmus.Visible = vScrollEmus.Maximum > 0;
        }

        protected override void OnMouseMove(MouseEventArgs e)
        {
            base.OnMouseMove(e);
            Point p = e.Location;
            int oldG = hoveredGameIdx, oldE = hoveredEmuIdx;
            hoveredGameIdx = -1; hoveredEmuIdx = -1;

            int topH = 80;
            int rightW = 400;
            int gamesW = this.Width - rightW - 40;

            if (p.X >= 36 && p.X <= gamesW && p.Y >= topH)
            {
                int cols = Math.Max(1, (gamesW - 40) / 190);
                int cardW = 175;
                int cardH = 260;
                for (int i = 0; i < filteredGames.Count; i++)
                {
                    int r = i / cols;
                    int c = i % cols;
                    Rectangle gr = new Rectangle(36 + c * (cardW + 15), topH + r * (cardH + 18) - scrollGamesY, cardW, cardH);
                    if (gr.Contains(p)) { hoveredGameIdx = i; break; }
                }
            }

            if (p.X >= this.Width - rightW)
            {
                int emuX = this.Width - rightW + 16;
                int emuW = rightW - 44;
                for (int i = 0; i < allEmulators.Count; i++)
                {
                    Rectangle er = new Rectangle(emuX, topH + i * 74 - scrollEmusY, emuW, 66);
                    if (er.Contains(p)) { hoveredEmuIdx = i; break; }
                }
            }

            if (oldG != hoveredGameIdx || oldE != hoveredEmuIdx) Invalidate();
        }

        protected override void OnMouseDown(MouseEventArgs e)
        {
            base.OnMouseDown(e);
            Point p = e.Location;

            if (new Rectangle(this.Width - 50, 16, 36, 36).Contains(p))
            {
                if (CloseRequested != null) CloseRequested();
                return;
            }

            if (hoveredGameIdx >= 0 && hoveredGameIdx < filteredGames.Count)
            {
                if (LaunchRequested != null) LaunchRequested(filteredGames[hoveredGameIdx]);
                return;
            }

            if (hoveredEmuIdx >= 0 && hoveredEmuIdx < allEmulators.Count)
            {
                if (LaunchRequested != null) LaunchRequested(allEmulators[hoveredEmuIdx]);
                return;
            }
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            Graphics g = e.Graphics;
            g.SmoothingMode = SmoothingMode.HighQuality;
            g.InterpolationMode = InterpolationMode.HighQualityBicubic;
            g.TextRenderingHint = TextRenderingHint.ClearTypeGridFit;

            int topH = 80;
            int rightW = 400;
            int gamesW = this.Width - rightW - 40;

            using (SolidBrush topBrush = new SolidBrush(Color.FromArgb(14, 18, 26)))
                g.FillRectangle(topBrush, 0, 0, this.Width, topH - 10);

            using (Font tf = new Font("Segoe UI", 12f, FontStyle.Bold))
                g.DrawString("🔍 Jogos Steam & Epic (" + filteredGames.Count + ")", tf, Brushes.White, 36, 8);

            Rectangle closeR = new Rectangle(this.Width - 50, 16, 34, 34);
            using (GraphicsPath cp = GraphicsUtils.CreateRoundedRectangle(closeR, 6))
            using (SolidBrush cb = new SolidBrush(Color.FromArgb(220, 38, 38)))
            {
                g.FillPath(cb, cp);
                using (Font cf = new Font("Segoe UI", 10f, FontStyle.Bold))
                using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                    g.DrawString("✕", cf, Brushes.White, closeR, sf);
            }

            Rectangle rightPanelR = new Rectangle(this.Width - rightW, 0, rightW, this.Height);
            using (LinearGradientBrush rpb = new LinearGradientBrush(rightPanelR, Color.FromArgb(13, 17, 25), Color.FromArgb(8, 10, 15), LinearGradientMode.Vertical))
                g.FillRectangle(rpb, rightPanelR);

            using (Pen divPen = new Pen(Color.FromArgb(30, 42, 60), 1.5f))
                g.DrawLine(divPen, this.Width - rightW, 0, this.Width - rightW, this.Height);

            using (Font ehf = new Font("Segoe UI", 12f, FontStyle.Bold))
                g.DrawString("🕹️ Emuladores que Uso (Todos)", ehf, Brushes.Gold, this.Width - rightW + 16, 20);

            using (Font ecf = new Font("Segoe UI", 8.5f))
                g.DrawString(allEmulators.Count + " emuladores instalados e prontos", ecf, Brushes.LightSlateGray, this.Width - rightW + 18, 48);

            Rectangle clipGames = new Rectangle(0, topH, gamesW, this.Height - topH);
            g.SetClip(clipGames);

            int cols = Math.Max(1, (gamesW - 40) / 190);
            int cardW = 175;
            int cardH = 260;

            for (int i = 0; i < filteredGames.Count; i++)
            {
                int r = i / cols;
                int c = i % cols;
                int y = topH + r * (cardH + 18) - scrollGamesY;
                if (y + cardH < topH - 10 || y > this.Height) continue;

                Rectangle gr = new Rectangle(36 + c * (cardW + 15), y, cardW, cardH);
                bool isHover = (i == hoveredGameIdx);

                using (GraphicsPath gp = GraphicsUtils.CreateRoundedRectangle(gr, 10))
                {
                    GraphicsUtils.DrawShadow(g, gr, 10, isHover ? 90 : 40);
                    g.SetClip(gp);

                    var game = filteredGames[i];
                    Image img = imageProvider(game);
                    if (img != null)
                    {
                        g.DrawImage(img, gr);
                    }
                    else
                    {
                        using (SolidBrush b = new SolidBrush(Color.FromArgb(20, 26, 38)))
                            g.FillRectangle(b, gr);
                    }

                    Rectangle botStrip = new Rectangle(gr.X, gr.Bottom - 44, gr.Width, 44);
                    using (SolidBrush sb = new SolidBrush(Color.FromArgb(230, 10, 14, 20)))
                        g.FillRectangle(sb, botStrip);

                    using (Font gtf = new Font("Segoe UI", 8.5f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Trimming = StringTrimming.EllipsisCharacter })
                        g.DrawString(game.Title, gtf, Brushes.White, new RectangleF(gr.X + 6, botStrip.Y + 4, gr.Width - 12, 18), sf);

                    using (Font pf = new Font("Segoe UI", 7.5f))
                        g.DrawString(game.Platform, pf, Brushes.LightSteelBlue, gr.X + 6, botStrip.Y + 22);

                    g.ResetClip();
                    g.SetClip(clipGames);

                    using (Pen p = new Pen(isHover ? Color.FromArgb(56, 189, 248) : Color.FromArgb(30, 255, 255, 255), isHover ? 2.5f : 1f))
                        g.DrawPath(p, gp);
                }
            }
            g.ResetClip();

            Rectangle clipEmus = new Rectangle(this.Width - rightW, topH, rightW, this.Height - topH);
            g.SetClip(clipEmus);

            int emuX = this.Width - rightW + 16;
            int emuW = rightW - 44;

            for (int i = 0; i < allEmulators.Count; i++)
            {
                int y = topH + i * 74 - scrollEmusY;
                if (y + 66 < topH - 10 || y > this.Height) continue;

                Rectangle er = new Rectangle(emuX, y, emuW, 66);
                bool isHover = (i == hoveredEmuIdx);
                var emu = allEmulators[i];

                using (GraphicsPath ep = GraphicsUtils.CreateRoundedRectangle(er, 8))
                {
                    GraphicsUtils.DrawShadow(g, er, 8, isHover ? 80 : 30);
                    g.SetClip(ep);

                    Color bg = isHover ? Color.FromArgb(28, 40, 60) : Color.FromArgb(18, 24, 35);
                    using (LinearGradientBrush eb = new LinearGradientBrush(er, bg, Color.FromArgb(12, 16, 24), LinearGradientMode.ForwardDiagonal))
                        g.FillRectangle(eb, er);

                    using (SolidBrush ab = new SolidBrush(emu.ColorStart))
                        g.FillRectangle(ab, er.X, er.Y, 5, er.Height);

                    using (Font ef = new Font("Segoe UI Emoji", 20f))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString(emu.IconEmoji, ef, Brushes.White, new Rectangle(er.X + 8, er.Y, 36, er.Height), sf);

                    using (Font nf = new Font("Segoe UI", 9.5f, FontStyle.Bold))
                        g.DrawString(emu.Name, nf, Brushes.White, er.X + 48, er.Y + 12);

                    using (Font cf = new Font("Segoe UI", 8f))
                        g.DrawString(emu.Category, cf, Brushes.LightSlateGray, er.X + 48, er.Y + 36);

                    Rectangle badgeR = new Rectangle(er.Right - 90, er.Y + 20, 80, 24);
                    using (GraphicsPath bp = GraphicsUtils.CreateRoundedRectangle(badgeR, 4))
                    using (SolidBrush bb = new SolidBrush(Color.FromArgb(180, 24, 34, 52)))
                    {
                        g.FillPath(bb, bp);
                        using (Font bf = new Font("Segoe UI", 7.5f, FontStyle.Bold))
                        using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                            g.DrawString("▶ ABRIR", bf, isHover ? Brushes.Cyan : Brushes.White, badgeR, sf);
                    }

                    g.ResetClip();
                    g.SetClip(clipEmus);

                    using (Pen p = new Pen(isHover ? Color.FromArgb(56, 189, 248) : Color.FromArgb(25, 255, 255, 255), isHover ? 2f : 1f))
                        g.DrawPath(p, ep);
                }
            }
            g.ResetClip();
        }
    }
    #endregion

    #region Main Application Form (With Integrated Search & Emulators Hub)
    public class MainForm : Form
    {
        private SteamBigPictureHomeCanvas homeCanvas;
        private SearchAndEmulatorsView searchView;
        private bool isSearching = false;

        private List<GameItem> pcGames = new List<GameItem>();
        private List<GameItem> taskbarApps = new List<GameItem>();
        private Dictionary<string, Image> imageCache = new Dictionary<string, Image>(StringComparer.OrdinalIgnoreCase);

        public MainForm()
        {
            this.Text = "Lip's Gamehub";
            this.Size = new Size(1600, 960);
            this.MinimumSize = new Size(1100, 700);
            this.StartPosition = FormStartPosition.CenterScreen;
            this.BackColor = Color.FromArgb(8, 11, 16);
            this.ForeColor = Color.White;
            this.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);
            this.KeyPreview = true;
            this.DoubleBuffered = true;

            // Borderless True Console Interface
            this.FormBorderStyle = FormBorderStyle.None;
            this.WindowState = FormWindowState.Maximized;

            try { this.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

            SoundFX.Init();
            BuildViews();
        }

        private void BuildViews()
        {
            homeCanvas = new SteamBigPictureHomeCanvas(GetItemImage)
            {
                Dock = DockStyle.Fill
            };
            homeCanvas.ItemLaunched += LaunchTargetItem;
            homeCanvas.SearchRequested += delegate { ShowSearchView(); };

            searchView = new SearchAndEmulatorsView(GetItemImage)
            {
                Dock = DockStyle.Fill,
                Visible = false
            };
            searchView.LaunchRequested += delegate(object it)
            {
                HideSearchView();
                LaunchTargetItem(it);
            };
            searchView.CloseRequested += delegate { HideSearchView(); };

            this.Controls.Add(homeCanvas);
            this.Controls.Add(searchView);
        }

        protected override void OnShown(EventArgs e)
        {
            base.OnShown(e);
            this.Activate();
            this.BringToFront();
            Application.DoEvents();
            LoadLibrary();
        }

        protected override void OnKeyDown(KeyEventArgs e)
        {
            base.OnKeyDown(e);
            if (e.KeyCode == Keys.F11)
            {
                if (this.WindowState == FormWindowState.Maximized && this.FormBorderStyle == FormBorderStyle.None)
                {
                    this.FormBorderStyle = FormBorderStyle.Sizable;
                    this.WindowState = FormWindowState.Normal;
                }
                else
                {
                    this.FormBorderStyle = FormBorderStyle.None;
                    this.WindowState = FormWindowState.Maximized;
                }
                e.Handled = true;
            }
            else if (e.KeyCode == Keys.Escape && isSearching)
            {
                HideSearchView();
                e.Handled = true;
            }
        }

        private void ShowSearchView()
        {
            isSearching = true;
            homeCanvas.Visible = false;
            searchView.Visible = true;
            searchView.FocusSearch();
        }

        private void HideSearchView()
        {
            isSearching = false;
            searchView.Visible = false;
            homeCanvas.Visible = true;
            homeCanvas.Focus();
        }

        private void LoadLibrary()
        {
            pcGames = LibraryScanner.ScanPurePCGamesWithCoverOnly();
            taskbarApps = LibraryScanner.ScanUserTaskbarApps();

            homeCanvas.SetRecentGames(pcGames);
            homeCanvas.SetTaskbarApps(taskbarApps);

            searchView.SetGames(pcGames);
        }

        private Image GetItemImage(GameItem item)
        {
            if (item == null) return null;
            if (!string.IsNullOrEmpty(item.CoverPath))
            {
                if (imageCache.ContainsKey(item.CoverPath)) return imageCache[item.CoverPath];
                if (File.Exists(item.CoverPath))
                {
                    try
                    {
                        using (var fs = new FileStream(item.CoverPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
                        {
                            Image img = Image.FromStream(fs);
                            imageCache[item.CoverPath] = img;
                            return img;
                        }
                    }
                    catch { }
                }
            }
            return null;
        }

        private void LaunchTargetItem(object target)
        {
            if (target == null) return;

            string targetPath = null;
            string targetArgs = null;
            string workDir = null;

            if (target is GameItem)
            {
                GameItem g = (GameItem)target;
                targetPath = !string.IsNullOrEmpty(g.LaunchTarget) ? g.LaunchTarget : g.ExePath;
                targetArgs = g.Arguments;
                workDir = g.WorkingDir;
            }
            else if (target is EmulatorHubCard)
            {
                EmulatorHubCard e = (EmulatorHubCard)target;
                targetPath = e.ExePath;
                targetArgs = e.Args;
                workDir = e.WorkingDir;
            }
            else if (target is EmulatorEntry)
            {
                EmulatorEntry ee = (EmulatorEntry)target;
                targetPath = ee.Path;
                targetArgs = ee.Args;
                workDir = ee.WorkingDir;
            }
            else if (target is NewsBannerCard)
            {
                NewsBannerCard n = (NewsBannerCard)target;
                targetPath = "https://store.steampowered.com/news";
            }

            if (string.IsNullOrEmpty(targetPath)) return;

            try
            {
                ProcessStartInfo psi = new ProcessStartInfo();
                if (targetPath.StartsWith("http://") || targetPath.StartsWith("https://") || targetPath.StartsWith("steam://") || targetPath.StartsWith("hydralauncher://"))
                {
                    psi.FileName = targetPath;
                    psi.UseShellExecute = true;
                }
                else if (File.Exists(targetPath) || Directory.Exists(targetPath))
                {
                    psi.FileName = targetPath;
                    if (!string.IsNullOrEmpty(targetArgs)) psi.Arguments = targetArgs;
                    if (!string.IsNullOrEmpty(workDir) && Directory.Exists(workDir)) psi.WorkingDirectory = workDir;
                    psi.UseShellExecute = true;
                }
                else
                {
                    psi.FileName = targetPath;
                    psi.UseShellExecute = true;
                }

                Process.Start(psi);
            }
            catch (Exception ex)
            {
                MessageBox.Show("Não foi possível iniciar o item:\n" + targetPath + "\n\nDetalhes: " + ex.Message, "Lip's Gamehub", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        }
    }
    #endregion

    #region Program Entry Point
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
    #endregion
}
'''

target_path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\LipsGamehub.cs"
with open(target_path, "w", encoding="utf-8") as f:
    f.write(cs_code)
print("File updated with strict cover validation, search & emulators view, and tab customization!")
