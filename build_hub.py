import os

part1 = r'''using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using System.Windows.Forms;

namespace LipsGamehub
{
    #region Data Models
    public class GameItem
    {
        public string Id { get; set; }
        public string Title { get; set; }
        public string CleanTitle { get; set; }
        public string Type { get; set; }        // "pc", "steam", "epic", "emulator", "app", "recomp"
        public string Source { get; set; }      // "steam", "epic", "desktop", "app", "recomp"
        public string Hub { get; set; }         // "pc", "snes", "mastersystem", "virtuanes", "apps", "recomp"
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

    public class RecompEntry
    {
        public string Id;
        public string Title;
        public string Category;
        public string LnkPath;
        public string ExePath;
        public string WorkingDir;
        public string Args;
        public string IconEmoji;
        public string Badge;
        public Color ColorStart;
        public Color ColorEnd;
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
        public List<string> Order = new List<string> { "NOVIDADES •", "PROGRAMAS", "RECOMENDADOS", "EMULADORES", "RECOMP NATIVA" };
        public Dictionary<string, bool> Visibility = new Dictionary<string, bool>(StringComparer.OrdinalIgnoreCase)
        {
            { "NOVIDADES •", true },
            { "PROGRAMAS", true },
            { "RECOMENDADOS", true },
            { "EMULADORES", true },
            { "RECOMP NATIVA", true }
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
                    bw.Write((short)1);
                    bw.Write((short)1);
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

                private static byte[] tickWavBytes = null;

        public static void InitNavTick()
        {
            try
            {
                int sampleRate = 44100;
                double duration = 0.035; // 35ms crisp tick
                int totalSamples = (int)(sampleRate * duration);
                short[] samples = new short[totalSamples];
                for (int i = 0; i < totalSamples; i++)
                {
                    double t = (double)i / sampleRate;
                    double decay = Math.Exp(-t * 120.0);
                    double tone = Math.Sin(2.0 * Math.PI * 880.0 * t) * 0.6 + Math.Sin(2.0 * Math.PI * 1760.0 * t) * 0.3;
                    samples[i] = (short)(tone * decay * 22000);
                }
                using (MemoryStream ms = new MemoryStream())
                using (BinaryWriter bw = new BinaryWriter(ms))
                {
                    bw.Write(Encoding.ASCII.GetBytes("RIFF"));
                    bw.Write(36 + totalSamples * 2);
                    bw.Write(Encoding.ASCII.GetBytes("WAVE"));
                    bw.Write(Encoding.ASCII.GetBytes("fmt "));
                    bw.Write(16);
                    bw.Write((short)1);
                    bw.Write((short)1);
                    bw.Write(sampleRate);
                    bw.Write(sampleRate * 2);
                    bw.Write((short)2);
                    bw.Write((short)16);
                    bw.Write(Encoding.ASCII.GetBytes("data"));
                    bw.Write(totalSamples * 2);
                    for (int i = 0; i < totalSamples; i++) bw.Write(samples[i]);
                    tickWavBytes = ms.ToArray();
                }
            }
            catch { }
        }

        public static void PlayNavTick()
        {
            if (tickWavBytes == null) InitNavTick();
            if (tickWavBytes == null) return;
            try
            {
                System.Threading.ThreadPool.QueueUserWorkItem(delegate
                {
                    try
                    {
                        using (MemoryStream ms = new MemoryStream(tickWavBytes))
                        using (System.Media.SoundPlayer sp = new System.Media.SoundPlayer(ms))
                            sp.Play();
                    }
                    catch { }
                });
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
        #region HDR Display Toggler (Windows 10/11 Win+Alt+B)
    public static class HdrToggler
    {
        [DllImport("user32.dll")]
        private static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, int dwExtraInfo);

        private const byte VK_LWIN = 0x5B;
        private const byte VK_MENU = 0x12; // Alt
        private const byte VK_B = 0x42;
        private const uint KEYEVENTF_KEYUP = 0x0002;

        public static bool IsHdrActive { get; set; }

        public static void ToggleHdr()
        {
            try
            {
                // Dispara o atalho nativo do Windows 10/11 para ligar/desligar HDR (Win + Alt + B)
                keybd_event(VK_LWIN, 0, 0, 0);
                keybd_event(VK_MENU, 0, 0, 0);
                keybd_event(VK_B, 0, 0, 0);

                keybd_event(VK_B, 0, KEYEVENTF_KEYUP, 0);
                keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0);
                keybd_event(VK_LWIN, 0, KEYEVENTF_KEYUP, 0);

                IsHdrActive = !IsHdrActive;
            }
            catch { }
        }

        public static void OpenHdrSettings()
        {
            try
            {
                Process.Start(new ProcessStartInfo("ms-settings:display-advancedgraphicshdr") { UseShellExecute = true });
            }
            catch
            {
                try { Process.Start(new ProcessStartInfo("ms-settings:display") { UseShellExecute = true }); } catch { }
            }
        }
    }
    #endregion

        #region Display Refresh Rate Helper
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
        [DllImport("dwmapi.dll")]
        public static extern int DwmFlush();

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

    public static class GraphicsUtils
    {
        public static void DrawImageAspectFill(Graphics g, Image img, Rectangle dest)
        {
            if (img == null || dest.Width <= 0 || dest.Height <= 0) return;
            try
            {
                float imgRatio = (float)img.Width / (float)img.Height;
                float destRatio = (float)dest.Width / (float)dest.Height;
                int srcX = 0, srcY = 0, srcW = img.Width, srcH = img.Height;

                if (imgRatio > destRatio)
                {
                    srcW = (int)(img.Height * destRatio);
                    srcX = (img.Width - srcW) / 2;
                }
                else
                {
                    srcH = (int)(img.Width / destRatio);
                    srcY = (img.Height - srcH) / 2;
                }

                g.DrawImage(img, dest, new Rectangle(srcX, srcY, srcW, srcH), GraphicsUnit.Pixel);
            }
            catch
            {
                g.DrawImage(img, dest);
            }
        }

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

                public static void DrawImageWithOpacity(Graphics g, Image img, Rectangle dest, float opacity)
        {
            if (img == null || opacity <= 0.001f || dest.Width <= 0 || dest.Height <= 0) return;
            try
            {
                if (opacity >= 0.999f)
                {
                    DrawImageAspectFill(g, img, dest);
                    return;
                }
                using (ImageAttributes ia = new ImageAttributes())
                {
                    ColorMatrix cm = new ColorMatrix();
                    cm.Matrix33 = Math.Max(0f, Math.Min(1f, opacity));
                    ia.SetColorMatrix(cm, ColorMatrixFlag.Default, ColorAdjustType.Bitmap);

                    float imgRatio = (float)img.Width / (float)img.Height;
                    float destRatio = (float)dest.Width / (float)dest.Height;
                    int srcX = 0, srcY = 0, srcW = img.Width, srcH = img.Height;
                    if (imgRatio > destRatio)
                    {
                        srcW = (int)(img.Height * destRatio);
                        srcX = (img.Width - srcW) / 2;
                    }
                    else
                    {
                        srcH = (int)(img.Width / destRatio);
                        srcY = (img.Height - srcH) / 2;
                    }
                    g.DrawImage(img, dest, srcX, srcY, srcW, srcH, GraphicsUnit.Pixel, ia);
                }
            }
            catch
            {
                DrawImageAspectFill(g, img, dest);
            }
        }

        public static void DrawGlow(Graphics g, Rectangle r, int radius, Color glowColor, int spread)
        {
            Rectangle gr = new Rectangle(r.X - 3, r.Y - 3, r.Width + 6, r.Height + 6);
            using (GraphicsPath gp = CreateRoundedRectangle(gr, radius + 3))
            using (Pen pen = new Pen(Color.FromArgb(Math.Min(120, (int)glowColor.A), glowColor.R, glowColor.G, glowColor.B), 4f))
            {
                g.DrawPath(pen, gp);
            }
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

    #region Library Scanner (PC Games, Taskbar Apps, Emulators & Native Recomps)
    public static class LibraryScanner
    {
        public const string MasterSystemDesktopRoot = @"C:\Users\Filipe\Desktop\JOGOS\mastersystem_roms+emulador\ALL MASTER SYSTEM ROMS + EMULADOR";
        public const string NintendoRoot = @"D:\HD DE 500GB WD + covers + clone hero + mario\Games\Games da Nintendo";

        public static string SnesEmulatorExe = Path.Combine(NintendoRoot, @"Super Nintendo\Super Nintendo\SNES9X\snes9x-x64.exe");
        public static string VirtuaNesEmulatorExe = Path.Combine(NintendoRoot, @"VirtuaNes\VirtuaNes\VirtuaNES.exe");
        public static string DegaEmulatorExe = Path.Combine(MasterSystemDesktopRoot, @"EMULADOR (DEGA)\dega.exe");

        public static List<RecompEntry> ScanNativeRecomps()
        {
            List<RecompEntry> list = new List<RecompEntry>();
            string desktop = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);

            var recompDefs = new[]
            {
                new { File = "AstroHybrid.lnk", Title = "AstroHybrid", Cat = "Astro Bot PC Port • 60+ FPS", Emoji = "⭐", Badge = "Recomp Nativa", C1 = Color.FromArgb(14, 165, 233), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "Lichii Switch 2.lnk", Title = "Lichii Switch 2", Cat = "Switch 2 Recomp & Tools", Emoji = "🍓", Badge = "Recomp Nativa", C1 = Color.FromArgb(236, 72, 153), C2 = Color.FromArgb(30, 58, 138) },
                new { File = "SMS Launcher.lnk", Title = "SMS Launcher", Cat = "Super Mario Sunshine Recomp", Emoji = "🌅", Badge = "Recomp Nativa", C1 = Color.FromArgb(249, 115, 22), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "Hookshot.lnk", Title = "Hookshot", Cat = "Zelda Recomp Engine", Emoji = "🚀", Badge = "Recomp Nativa", C1 = Color.FromArgb(59, 130, 246), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "Mario Kart World.lnk", Title = "Mario Kart World", Cat = "MKW Recompilation • PC Nativo", Emoji = "🍄", Badge = "Recomp Nativa", C1 = Color.FromArgb(239, 68, 68), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "Donkey Kong Bananza.lnk", Title = "Donkey Kong Bananza", Cat = "DK Recompilation • PC Nativo", Emoji = "🍌", Badge = "Recomp Nativa", C1 = Color.FromArgb(234, 179, 8), C2 = Color.FromArgb(15, 23, 42) },
                new { File = "RecompLauncher.lnk", Title = "RecompLauncher", Cat = "N64 Zelda Recomp Launcher", Emoji = "⚔️", Badge = "Launcher", C1 = Color.FromArgb(16, 185, 129), C2 = Color.FromArgb(15, 23, 42) }
            };

            foreach (var rd in recompDefs)
            {
                string p = Path.Combine(desktop, rd.File);
                if (File.Exists(p))
                {
                    list.Add(new RecompEntry
                    {
                        Id = rd.File.ToLowerInvariant().Replace(" ", "_"),
                        Title = rd.Title,
                        Category = rd.Cat,
                        LnkPath = p,
                        ExePath = p,
                        WorkingDir = desktop,
                        IconEmoji = rd.Emoji,
                        Badge = rd.Badge,
                        ColorStart = rd.C1,
                        ColorEnd = rd.C2
                    });
                }
            }

            return list;
        }

                        public static List<GameItem> ScanPurePCGamesWithCoverOnly()
        {
            List<GameItem> list = new List<GameItem>();
            string appDataCovers = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "LipsGamehub", "covers");
            if (!Directory.Exists(appDataCovers)) Directory.CreateDirectory(appDataCovers);

            string steamBase = @"C:\Program Files (x86)\Steam";
            string vdfPath = Path.Combine(steamBase, "steamapps", "libraryfolders.vdf");
            string hydraExe = @"C:\Users\Filipe\AppData\Local\Programs\Hydra\Hydra.exe";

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
                    MatchCollection matches = Regex.Matches(vdfContent, @"""path""\s+""([^""]+)""");
                    foreach (Match m in matches)
                    {
                        if (m.Groups.Count > 1)
                        {
                            string p = m.Groups[1].Value.Replace(@"\\", @"\");
                            if (Directory.Exists(p)) libraryRoots.Add(p);
                        }
                    }
                }
                catch { }
            }

            if (libraryRoots.Count == 0)
            {
                string[] defaults = new string[] { @"C:\Program Files (x86)\Steam", @"D:\SteamLibrary", @"E:\SteamLibrary", @"F:\SteamLibrary" };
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
                        Match appidMatch = Regex.Match(content, @"""appid""\s+""([^""]+)""");
                        Match nameMatch = Regex.Match(content, @"""name""\s+""([^""]+)""");
                        Match dirMatch = Regex.Match(content, @"""installdir""\s+""([^""]+)""");
                        Match playedMatch = Regex.Match(content, @"""LastPlayed""\s+""([^""]+)""");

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
            string epicManifestsDir = @"C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests";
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
                            Match nameM = Regex.Match(json, @"""DisplayName""\s*:\s*""([^""]+)""");
                            Match appM = Regex.Match(json, @"""AppName""\s*:\s*""([^""]+)""");
                            Match locM = Regex.Match(json, @"""InstallLocation""\s*:\s*""([^""]+)""");
                            Match exeM = Regex.Match(json, @"""LaunchExecutable""\s*:\s*""([^""]+)""");

                            if (!nameM.Success || !locM.Success) continue;

                            string dispName = nameM.Groups[1].Value.Trim();
                            string appName = appM.Success ? appM.Groups[1].Value.Trim() : dispName;
                            string installLoc = locM.Groups[1].Value.Replace(@"\\", @"\").Trim();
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
            this.Size = new Size(440, 360);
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
                Size = new Size(375, 190),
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
                Location = new Point(255, 262),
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
                Location = new Point(145, 262),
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
'''

part2 = r'''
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

                protected override void OnMouseWheel(MouseEventArgs e)
        {
            base.OnMouseWheel(e);
            if (vScrollGames.Visible)
            {
                int val = vScrollGames.Value - (e.Delta / 120) * 80;
                vScrollGames.Value = Math.Max(0, Math.Min(vScrollGames.Maximum, val));
                scrollGamesY = vScrollGames.Value;
                Invalidate();
            }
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
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.CompositingQuality = CompositingQuality.HighSpeed;
            g.InterpolationMode = InterpolationMode.Bilinear;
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
                        GraphicsUtils.DrawImageAspectFill(g, img, gr);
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
'''

part3 = r'''
    #region Unified 240-FPS Steam Deck Big Picture Canvas
    public class SteamBigPictureHomeCanvas : Control
    {
        private List<GameItem> recentItems = new List<GameItem>();
        private List<GameItem> taskbarApps = new List<GameItem>();
        private List<EmulatorHubCard> emulatorCards = new List<EmulatorHubCard>();
        private List<RecompEntry> recompCards = new List<RecompEntry>();
        private List<NewsBannerCard> newsBanners = new List<NewsBannerCard>();
        private List<GameItem> recommendedGames = new List<GameItem>();
        private Func<GameItem, Image> imageProvider;

        private float animatedScrollX = 0f;
        private float targetScrollX = 0f;
        private float introAlpha = 0f;
        private float launchOverlayAlpha = 0f;
        private object launchingItem = null;
        private float launchPulse = 0f;

        private const int CardW = 195;
        private const int CardH = 285;
        private const int Gap = 18;
        private const int LeftMargin = 40;
        private const int TopBarHeight = 56;

        private int currentFocusLevel = 0;
        private int selectedRecentIndex = 0;
        private int hoveredRecentIndex = -1;

        private int selectedPillIndex = 0;
        private int hoveredPillIndex = -1;

        private int selectedBottomCardIndex = 0;
        private int hoveredBottomCardIndex = -1;

        private TabConfig tabConfig = new TabConfig();
        private Rectangle recentPlayButtonRect = Rectangle.Empty;
        // Console Ambient Particle System
        private class AmbientParticle
        {
            public float X, Y, Vx, Vy, Alpha, Size;
        }
        private List<AmbientParticle> particles = new List<AmbientParticle>();
        private Random rnd = new Random();

        // Hero Background Smooth Crossfade
        private Image curHeroImg = null;
        private Image prevHeroImg = null;
        private float heroFadeAlpha = 1f;
        private string lastHeroPathLoaded = null;
        private Dictionary<string, Image> heroCache = new Dictionary<string, Image>();
        private HashSet<string> heroLoading = new HashSet<string>();
        private object heroLock = new object();

        private void PreloadAllAssetsAsync()
        {
            var itemsCopy = new List<GameItem>(recentItems);
            System.Threading.ThreadPool.QueueUserWorkItem(delegate
            {
                foreach (var item in itemsCopy)
                {
                    if (isDisposing) break;
                    try
                    {
                        if (imageProvider != null) imageProvider(item);
                    }
                    catch { }

                    if (!string.IsNullOrEmpty(item.HeroPath) && File.Exists(item.HeroPath))
                    {
                        bool alreadyCached = false;
                        lock (heroLock) { alreadyCached = heroCache.ContainsKey(item.HeroPath); }
                        if (!alreadyCached)
                        {
                            try
                            {
                                using (var fs = new FileStream(item.HeroPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
                                using (var raw = Image.FromStream(fs))
                                {
                                    // Pre-create a fast 32bppPArgb bitmap for ultra-fast GDI+ blitting
                                    int hw = Math.Min(1280, raw.Width);
                                    int hh = (int)(raw.Height * ((float)hw / raw.Width));
                                    Bitmap fastBmp = new Bitmap(hw, hh, System.Drawing.Imaging.PixelFormat.Format32bppPArgb);
                                    using (Graphics g2 = Graphics.FromImage(fastBmp))
                                    {
                                        g2.InterpolationMode = InterpolationMode.Bilinear;
                                        g2.DrawImage(raw, 0, 0, hw, hh);
                                    }
                                    lock (heroLock)
                                    {
                                        heroCache[item.HeroPath] = fastBmp;
                                    }
                                }
                            }
                            catch { }
                        }
                    }
                }
            });
        }

        // Animated Tab Indicator
        private float animatedPillX = 40f;
        private float animatedPillW = 100f;
        private float targetPillX = 40f;
        private float targetPillW = 100f;

        private List<string> activeTabs = new List<string>();
        private string tabConfigPath;

        private bool isHoverClose = false;
        private bool isHoverMax = false;
        private bool isHoverMin = false;
        private bool isHoverConfig = false;
        private string toastMessage = null;
        private float toastAlpha = 0f;
        private bool isHoverHdr = false;


        private System.Diagnostics.Stopwatch fpsStopwatch = new System.Diagnostics.Stopwatch();
        private Timer main240Timer;
        private System.Threading.Thread vsyncThread;
        private volatile bool isDisposing = false;
        private int pendingFrame = 0;
        private Dictionary<string, Image> appIconCache = new Dictionary<string, Image>(StringComparer.OrdinalIgnoreCase);

        public event Action<object> ItemLaunched;
        public event Action SearchRequested;

        public SteamBigPictureHomeCanvas(Func<GameItem, Image> imgProvider)
        {
            this.imageProvider = imgProvider;
            this.DoubleBuffered = true;
            this.SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.Selectable, true);
            this.BackColor = Color.FromArgb(8, 11, 16);

            string appData = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "LipsGamehub");
            tabConfigPath = Path.Combine(appData, "tab_config_v5.json");
            LoadTabConfig();

                        // Init ambient particles
            for (int pIdx = 0; pIdx < 22; pIdx++)
            {
                particles.Add(new AmbientParticle
                {
                    X = (float)(rnd.NextDouble() * 1920),
                    Y = (float)(rnd.NextDouble() * 1080),
                    Vx = (float)(rnd.NextDouble() * 0.3 - 0.15),
                    Vy = (float)(-0.2 - rnd.NextDouble() * 0.4),
                    Alpha = (float)(0.15 + rnd.NextDouble() * 0.4),
                    Size = (float)(2.0 + rnd.NextDouble() * 3.5)
                });
            }

            emulatorCards = LibraryScanner.GetEmulatorHubs();
            recompCards = LibraryScanner.ScanNativeRecomps();
            newsBanners = LibraryScanner.GetNewsBanners();

            DisplayHelper.timeBeginPeriod(1);
            fpsStopwatch.Start();
            main240Timer = new Timer { Interval = 4 };
            main240Timer.Tick += On240FpsTick;
            main240Timer.Start();
        }

        private void LoadTabConfig()
        {
            try
            {
                if (File.Exists(tabConfigPath))
                {
                    var ser = new JavaScriptSerializer();
                    var loaded = ser.Deserialize<TabConfig>(File.ReadAllText(tabConfigPath, Encoding.UTF8));
                    if (loaded != null && loaded.Order != null && loaded.Order.Count > 0)
                    {
                        tabConfig = loaded;
                    }
                }
            }
            catch { }
            // Ensure RECOMP NATIVA exists in Order if not already present
            if (!tabConfig.Order.Contains("RECOMP NATIVA"))
            {
                tabConfig.Order.Add("RECOMP NATIVA");
                tabConfig.Visibility["RECOMP NATIVA"] = true;
            }
            RefreshActiveTabs();
        }

        private void SaveTabConfig()
        {
            try
            {
                var ser = new JavaScriptSerializer();
                File.WriteAllText(tabConfigPath, ser.Serialize(tabConfig), Encoding.UTF8);
            }
            catch { }
            RefreshActiveTabs();
        }

        public void RefreshActiveTabs()
        {
            activeTabs = new List<string>();
            foreach (string t in tabConfig.Order)
            {
                bool vis = true;
                if (tabConfig.Visibility.ContainsKey(t)) vis = tabConfig.Visibility[t];
                if (vis) activeTabs.Add(t);
            }
            if (activeTabs.Count == 0) activeTabs.Add("EMULADORES");
            if (selectedPillIndex >= activeTabs.Count) selectedPillIndex = 0;
            this.Invalidate();
        }

        public void OpenTabCustomizeModal()
        {
            using (var dlg = new TabCustomizeDialog(tabConfig))
            {
                if (dlg.ShowDialog(this.FindForm()) == DialogResult.OK)
                {
                    SaveTabConfig();
                }
            }
        }

        public void SetRecentGames(List<GameItem> items)
        {
            // Inclui TODOS os jogos instalados (Steam + Epic + Hydra)!
            recentItems = (items != null) ? new List<GameItem>(items) : new List<GameItem>();
            recommendedGames = new List<GameItem>();
            for (int i = 0; i < Math.Min(6, recentItems.Count); i++)
            {
                recommendedGames.Add(recentItems[i]);
            }
            selectedRecentIndex = 0;
            RecalcTargetScroll();
            animatedScrollX = targetScrollX;
            PreloadAllAssetsAsync();
            this.Invalidate();
        }

                        private Rectangle GetHdrButtonRect()
        {
            return new Rectangle(this.Width - 365, 12, 82, 30);
        }

        public void ShowToast(string msg)
        {
            toastMessage = msg;
            toastAlpha = 1f;
            Invalidate();
        }

        public void SetTaskbarApps(List<GameItem> apps)
        {
            taskbarApps = apps ?? new List<GameItem>();
            this.Invalidate();
        }

        private void On240FpsTick(object sender, EventArgs e)
        {
            double dt = fpsStopwatch.Elapsed.TotalSeconds;
            fpsStopwatch.Restart();
            if (dt <= 0.0) dt = 1.0 / 240.0;
            if (dt > 0.05) dt = 0.05;
            bool needRedraw = false;

                                    // Update Ambient Particles
            for (int pi = 0; pi < particles.Count; pi++)
            {
                var pt = particles[pi];
                pt.X += pt.Vx;
                pt.Y += pt.Vy;
                if (pt.Y < -10) { pt.Y = this.Height + 10; pt.X = (float)(rnd.NextDouble() * this.Width); }
                if (pt.X < -10) pt.X = this.Width + 10;
                if (pt.X > this.Width + 10) pt.X = -10;
            }

            // Update Hero Crossfade
            if (heroFadeAlpha < 1f)
            {
                heroFadeAlpha += (float)(4.0 * dt);
                if (heroFadeAlpha >= 1f) heroFadeAlpha = 1f;
                needRedraw = true;
            }

            // Update Animated Tab Slider
            float pillDiffX = targetPillX - animatedPillX;
            float pillDiffW = targetPillW - animatedPillW;
            if (Math.Abs(pillDiffX) > 0.5f || Math.Abs(pillDiffW) > 0.5f)
            {
                float pLerp = 1f - (float)Math.Exp(-22.0 * dt);
                animatedPillX += pillDiffX * Math.Min(1f, pLerp);
                animatedPillW += pillDiffW * Math.Min(1f, pLerp);
                needRedraw = true;
            }
            else
            {
                animatedPillX = targetPillX;
                animatedPillW = targetPillW;
            }

            if (toastAlpha > 0f)
            {
                toastAlpha -= 0.015f;
                if (toastAlpha <= 0f) { toastAlpha = 0f; toastMessage = null; }
                needRedraw = true;
            }

            if (introAlpha < 1f)
            {
                introAlpha += 0.05f;
                if (introAlpha > 1f) introAlpha = 1f;
                needRedraw = true;
            }

            ushort buttons; short thumbX; short thumbY;
            if (XboxController.GetState(0, out buttons, out thumbX, out thumbY))
            {
                bool thumbLeft = thumbX < -16000;
                bool thumbRight = thumbX > 16000;
                bool thumbUp = thumbY > 16000;
                bool thumbDown = thumbY < -16000;

                if ((buttons & XboxController.LEFT_SHOULDER) != 0)
                {
                    if (selectedPillIndex > 0) selectedPillIndex--;
                    else selectedPillIndex = activeTabs.Count - 1;
                    SoundFX.PlayNavTick();
                    selectedBottomCardIndex = 0;
                    needRedraw = true;
                }
                else if ((buttons & XboxController.RIGHT_SHOULDER) != 0)
                {
                    if (selectedPillIndex < activeTabs.Count - 1) selectedPillIndex++;
                    else selectedPillIndex = 0;
                    SoundFX.PlayNavTick();
                    selectedBottomCardIndex = 0;
                    needRedraw = true;
                }

                if ((buttons & XboxController.DPAD_LEFT) != 0 || thumbLeft)
                {
                    NavigateHorizontal(-1);
                    needRedraw = true;
                }
                else if ((buttons & XboxController.DPAD_RIGHT) != 0 || thumbRight)
                {
                    NavigateHorizontal(1);
                    needRedraw = true;
                }
                else if ((buttons & XboxController.DPAD_UP) != 0 || thumbUp)
                {
                    NavigateVertical(-1);
                    needRedraw = true;
                }
                else if ((buttons & XboxController.DPAD_DOWN) != 0 || thumbDown)
                {
                    NavigateVertical(1);
                    needRedraw = true;
                }

                if ((buttons & XboxController.A) != 0)
                {
                    LaunchCurrentSelection();
                }
            }

            float diff = targetScrollX - animatedScrollX;
            if (Math.Abs(diff) > 0.2f)
            {
                animatedScrollX += diff * (1f - (float)Math.Exp(-20.0 * dt));
                needRedraw = true;
            }
            else
            {
                animatedScrollX = targetScrollX;
            PreloadAllAssetsAsync();
            }

            if (launchingItem != null)
            {
                if (launchOverlayAlpha < 1f)
                {
                    launchOverlayAlpha += 0.05f;
                    if (launchOverlayAlpha > 1f) launchOverlayAlpha = 1f;
                }
                launchPulse += 0.05f;
                needRedraw = true;
            }
            else if (launchOverlayAlpha > 0f)
            {
                launchOverlayAlpha -= 0.04f;
                if (launchOverlayAlpha < 0f) launchOverlayAlpha = 0f;
                needRedraw = true;
            }

            if (needRedraw) this.Invalidate(new Rectangle(0, 0, this.Width, 535));
        }

        private void RecalcTargetScroll()
        {
            int cardStep = CardW + Gap;
            int focusedBaseX = LeftMargin + selectedRecentIndex * cardStep;
            int screenCenter = this.Width / 2 - (int)(CardW * 1.15f) / 2;

            if (focusedBaseX <= screenCenter)
            {
                targetScrollX = 0f;
            }
            else
            {
                targetScrollX = screenCenter - focusedBaseX;
                int totalW = LeftMargin + recentItems.Count * cardStep + 60;
                float minScroll = this.Width - totalW;
                if (targetScrollX < minScroll && totalW > this.Width)
                    targetScrollX = minScroll;
            }
        }

        protected override void OnResize(EventArgs e)
        {
            base.OnResize(e);
            RecalcTargetScroll();
            animatedScrollX = targetScrollX;
            PreloadAllAssetsAsync();
            Invalidate();
        }

        public GameItem GetCurrentSelectedGame()
        {
            if (recentItems.Count == 0) return null;
            if (selectedRecentIndex >= 0 && selectedRecentIndex < recentItems.Count)
                return recentItems[selectedRecentIndex];
            return recentItems[0];
        }

        private void NavigateHorizontal(int delta)
        {
            if (currentFocusLevel == 0)
            {
                int next = selectedRecentIndex + delta;
                if (next >= 0 && next < recentItems.Count)
                {
                    selectedRecentIndex = next;
                    RecalcTargetScroll();
                    SoundFX.PlayNavTick();
                    Invalidate();
                }
            }
            else if (currentFocusLevel == 1)
            {
                int next = selectedPillIndex + delta;
                if (next >= 0 && next < activeTabs.Count)
                {
                    selectedPillIndex = next;
                    selectedBottomCardIndex = 0;
                    Invalidate();
                }
            }
            else if (currentFocusLevel == 2)
            {
                int maxCount = GetActiveTabItemCount();
                int next = selectedBottomCardIndex + delta;
                if (next >= 0 && next < maxCount)
                {
                    selectedBottomCardIndex = next;
                    Invalidate();
                }
            }
        }

        private void NavigateVertical(int delta)
        {
            if (delta > 0)
            {
                if (currentFocusLevel == 0) currentFocusLevel = 1;
                else if (currentFocusLevel == 1) currentFocusLevel = 2;
                Invalidate();
            }
            else
            {
                if (currentFocusLevel == 2) currentFocusLevel = 1;
                else if (currentFocusLevel == 1) currentFocusLevel = 0;
                Invalidate();
            }
        }

        private int GetActiveTabItemCount()
        {
            if (activeTabs.Count == 0) return 0;
            string tab = activeTabs[selectedPillIndex];
            if (tab.Contains("RECOMP")) return recompCards.Count;
            if (tab.Contains("EMULADORES")) return emulatorCards.Count;
            if (tab.Contains("PROGRAMAS")) return taskbarApps.Count;
            if (tab.Contains("RECOMENDADOS")) return recommendedGames.Count;
            return newsBanners.Count;
        }

        private void LaunchCurrentSelection()
        {
            if (currentFocusLevel == 0)
            {
                GameItem g = GetCurrentSelectedGame();
                if (g != null) TriggerLaunchAnimation(g, delegate { if (ItemLaunched != null) ItemLaunched(g); });
            }
            else if (currentFocusLevel == 2 && activeTabs.Count > 0)
            {
                string tab = activeTabs[selectedPillIndex];
                if (tab.Contains("RECOMP") && selectedBottomCardIndex >= 0 && selectedBottomCardIndex < recompCards.Count)
                {
                    var rec = recompCards[selectedBottomCardIndex];
                    TriggerLaunchAnimation(rec, delegate { if (ItemLaunched != null) ItemLaunched(rec); });
                }
                else if (tab.Contains("EMULADORES") && selectedBottomCardIndex >= 0 && selectedBottomCardIndex < emulatorCards.Count)
                {
                    var emu = emulatorCards[selectedBottomCardIndex];
                    TriggerLaunchAnimation(emu, delegate { if (ItemLaunched != null) ItemLaunched(emu); });
                }
                else if (tab.Contains("PROGRAMAS") && selectedBottomCardIndex >= 0 && selectedBottomCardIndex < taskbarApps.Count)
                {
                    var app = taskbarApps[selectedBottomCardIndex];
                    TriggerLaunchAnimation(app, delegate { if (ItemLaunched != null) ItemLaunched(app); });
                }
                else if (tab.Contains("RECOMENDADOS") && selectedBottomCardIndex >= 0 && selectedBottomCardIndex < recommendedGames.Count)
                {
                    var g = recommendedGames[selectedBottomCardIndex];
                    TriggerLaunchAnimation(g, delegate { if (ItemLaunched != null) ItemLaunched(g); });
                }
                else if (selectedBottomCardIndex >= 0 && selectedBottomCardIndex < newsBanners.Count)
                {
                    var news = newsBanners[selectedBottomCardIndex];
                    TriggerLaunchAnimation(news, delegate { if (ItemLaunched != null) ItemLaunched(news); });
                }
            }
        }

        public void TriggerLaunchAnimation(object item, Action onComplete)
        {
            launchingItem = item;
            launchOverlayAlpha = 0.05f;
            launchPulse = 0f;
            SoundFX.PlayLaunchChime();
            this.Invalidate();

            System.Threading.ThreadPool.QueueUserWorkItem(delegate
            {
                System.Threading.Thread.Sleep(450);
                if (!this.IsDisposed && this.IsHandleCreated)
                {
                    try
                    {
                        this.BeginInvoke((Action)delegate
                        {
                            if (onComplete != null) onComplete();
                            launchingItem = null;
                            this.Invalidate();
                        });
                    }
                    catch { }
                }
            });
        }

        #region Keyboard & Mouse Handlers
        protected override bool IsInputKey(Keys keyData)
        {
            if (keyData == Keys.Left || keyData == Keys.Right || keyData == Keys.Up || keyData == Keys.Down ||
                keyData == Keys.Enter || keyData == Keys.Escape || keyData == Keys.F1 || keyData == Keys.F11 ||
                keyData == Keys.Q || keyData == Keys.E)
                return true;
            return base.IsInputKey(keyData);
        }

        protected override void OnKeyDown(KeyEventArgs e)
        {
            base.OnKeyDown(e);
            if (e.KeyCode == Keys.Left) { NavigateHorizontal(-1); e.Handled = true; }
            else if (e.KeyCode == Keys.Right) { NavigateHorizontal(1); e.Handled = true; }
            else if (e.KeyCode == Keys.Up) { NavigateVertical(-1); e.Handled = true; }
            else if (e.KeyCode == Keys.Down) { NavigateVertical(1); e.Handled = true; }
            else if (e.KeyCode == Keys.Q) { MoveTabLeft(selectedPillIndex); e.Handled = true; }
            else if (e.KeyCode == Keys.E) { MoveTabRight(selectedPillIndex); e.Handled = true; }
            else if (e.KeyCode == Keys.Enter) { LaunchCurrentSelection(); e.Handled = true; }
            else if (e.KeyCode == Keys.F1) { if (SearchRequested != null) SearchRequested(); e.Handled = true; }
            else if (e.KeyCode == Keys.Escape)
            {
                if (currentFocusLevel > 0)
                {
                    currentFocusLevel = 0;
                    Invalidate();
                    e.Handled = true;
                }
            }
        }

        private void MoveTabLeft(int idx)
        {
            if (idx > 0 && idx < activeTabs.Count)
            {
                string tab = activeTabs[idx];
                int orderIdx = tabConfig.Order.IndexOf(tab);
                if (orderIdx > 0)
                {
                    tabConfig.Order.RemoveAt(orderIdx);
                    tabConfig.Order.Insert(orderIdx - 1, tab);
                    SaveTabConfig();
                    selectedPillIndex = idx - 1;
                    Invalidate();
                }
            }
        }

        private void MoveTabRight(int idx)
        {
            if (idx >= 0 && idx < activeTabs.Count - 1)
            {
                string tab = activeTabs[idx];
                int orderIdx = tabConfig.Order.IndexOf(tab);
                if (orderIdx >= 0 && orderIdx < tabConfig.Order.Count - 1)
                {
                    tabConfig.Order.RemoveAt(orderIdx);
                    tabConfig.Order.Insert(orderIdx + 1, tab);
                    SaveTabConfig();
                    selectedPillIndex = idx + 1;
                    Invalidate();
                }
            }
        }

        protected override void OnMouseMove(MouseEventArgs e)
        {
            base.OnMouseMove(e);
            Point p = e.Location;

            bool oldClose = isHoverClose, oldMax = isHoverMax, oldMin = isHoverMin, oldCfg = isHoverConfig;
                        isHoverHdr = GetHdrButtonRect().Contains(p);
            isHoverClose = new Rectangle(this.Width - 40, 10, 32, 32).Contains(p);
            isHoverMax = new Rectangle(this.Width - 76, 10, 32, 32).Contains(p);
            isHoverMin = new Rectangle(this.Width - 112, 10, 32, 32).Contains(p);

            int focusedCardH = (int)(CardH * 1.15f);
            int pillY = 104 + focusedCardH + 54;
            isHoverConfig = new Rectangle(this.Width - 170, pillY, 130, 34).Contains(p);

            if (oldClose != isHoverClose || oldMax != isHoverMax || oldMin != isHoverMin || oldCfg != isHoverConfig)
                Invalidate();

            int oldHoverPill = hoveredPillIndex;
            hoveredPillIndex = -1;
            int pillX = LeftMargin + 36;
            using (Font pf = new Font("Segoe UI", 9f, FontStyle.Bold))
            using (Graphics g = this.CreateGraphics())
            {
                for (int i = 0; i < activeTabs.Count; i++)
                {
                    string dLabel = GetTabDisplayLabel(activeTabs[i]);
                    SizeF sz = g.MeasureString(dLabel, pf);
                    int pw = (int)sz.Width + 24;
                    Rectangle pr = new Rectangle(pillX, pillY, pw, 34);
                    if (pr.Contains(p)) { hoveredPillIndex = i; break; }
                    pillX += pw + 10;
                }
            }

            int oldHoverRecent = hoveredRecentIndex;
            hoveredRecentIndex = -1;
            int cardStep = CardW + Gap;
            for (int i = 0; i < recentItems.Count; i++)
            {
                int cardBaseX = LeftMargin + (int)animatedScrollX + i * cardStep;
                Rectangle r = new Rectangle(cardBaseX, 104, CardW, CardH);
                if (r.Contains(p)) { hoveredRecentIndex = i; break; }
            }

            int oldHoverBottom = hoveredBottomCardIndex;
            hoveredBottomCardIndex = -1;
            int shelfY = pillY + 76;
            int availableH = this.Height - 42 - shelfY - 10;
            if (activeTabs.Count > 0)
            {
                string tab = activeTabs[selectedPillIndex];
                if (tab.Contains("RECOMP"))
                {
                    int cols = Math.Max(1, recompCards.Count);
                    int cardW = Math.Max(220, (this.Width - 80 - (cols - 1) * 16) / cols);
                    int cardH = Math.Min(300, Math.Max(180, availableH - 24));
                    for (int i = 0; i < recompCards.Count; i++)
                    {
                        Rectangle rr = new Rectangle(LeftMargin + i * (cardW + 16), shelfY + 24, cardW, cardH);
                        if (rr.Contains(p)) { hoveredBottomCardIndex = i; break; }
                    }
                }
                else if (tab.Contains("EMULADORES"))
                {
                    int cardW = (this.Width - 80 - 3 * 18) / 4;
                    int cardH = Math.Min(300, Math.Max(180, availableH - 24));
                    for (int i = 0; i < emulatorCards.Count; i++)
                    {
                        Rectangle er = new Rectangle(LeftMargin + i * (cardW + 18), shelfY + 24, cardW, cardH);
                        if (er.Contains(p)) { hoveredBottomCardIndex = i; break; }
                    }
                }
                else if (tab.Contains("PROGRAMAS"))
                {
                    int cols = 7;
                    int cardW = Math.Max(180, (this.Width - 80 - (cols - 1) * 14) / cols);
                    int cardH = Math.Min(145, (availableH - 24) / 2);
                    for (int i = 0; i < taskbarApps.Count; i++)
                    {
                        int row = i / cols;
                        int col = i % cols;
                        Rectangle ar = new Rectangle(LeftMargin + col * (cardW + 14), shelfY + 20 + row * (cardH + 14), cardW, cardH);
                        if (ar.Contains(p)) { hoveredBottomCardIndex = i; break; }
                    }
                }
                else if (tab.Contains("NOVIDADES •"))
                {
                    int cardW = (this.Width - 80 - 3 * 18) / 4;
                    int cardH = Math.Min(280, Math.Max(180, availableH - 24));
                    for (int i = 0; i < newsBanners.Count; i++)
                    {
                        Rectangle nr = new Rectangle(LeftMargin + i * (cardW + 18), shelfY + 24, cardW, cardH);
                        if (nr.Contains(p)) { hoveredBottomCardIndex = i; break; }
                    }
                }
                else if (tab.Contains("RECOMENDADOS"))
                {
                    int cols = Math.Min(6, recommendedGames.Count);
                    int cardW = (this.Width - 80 - (cols - 1) * 16) / Math.Max(1, cols);
                    int cardH = Math.Min(280, Math.Max(180, availableH - 24));
                    for (int i = 0; i < cols; i++)
                    {
                        Rectangle rr = new Rectangle(LeftMargin + i * (cardW + 16), shelfY + 24, cardW, cardH);
                        if (rr.Contains(p)) { hoveredBottomCardIndex = i; break; }
                    }
                }
            }

            if (oldHoverRecent != hoveredRecentIndex || oldHoverPill != hoveredPillIndex || oldHoverBottom != hoveredBottomCardIndex)
                Invalidate();
        }

                protected override void OnMouseWheel(MouseEventArgs e)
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

        protected override void OnMouseDown(MouseEventArgs e)
        {
            base.OnMouseDown(e);
            Point p = e.Location;

                        Rectangle hdrBox = GetHdrButtonRect();
            if (hdrBox.Contains(p))
            {
                if (e.Button == MouseButtons.Right)
                {
                    HdrToggler.OpenHdrSettings();
                }
                else
                {
                    HdrToggler.ToggleHdr();
                    SoundFX.PlayLaunchChime();
                    ShowToast(HdrToggler.IsHdrActive ? "HDR Ativado (Win+Alt+B)" : "HDR Desativado (Win+Alt+B)");
                }
                Invalidate();
                return;
            }

            if (new Rectangle(this.Width - 40, 10, 32, 32).Contains(p)) { Application.Exit(); return; }
            if (new Rectangle(this.Width - 76, 10, 32, 32).Contains(p))
            {
                Form f = this.FindForm();
                if (f != null) f.WindowState = (f.WindowState == FormWindowState.Maximized) ? FormWindowState.Normal : FormWindowState.Maximized;
                return;
            }
            if (new Rectangle(this.Width - 112, 10, 32, 32).Contains(p))
            {
                Form f = this.FindForm();
                if (f != null) f.WindowState = FormWindowState.Minimized;
                return;
            }

            if (p.Y <= TopBarHeight && p.X > 340 && p.X < this.Width - 160)
            {
                Form f = this.FindForm();
                if (f != null && e.Button == MouseButtons.Left)
                {
                    GraphicsUtils.ReleaseCapture();
                    GraphicsUtils.SendMessage(f.Handle, GraphicsUtils.WM_NCLBUTTONDOWN, GraphicsUtils.HTCAPTION, 0);
                    return;
                }
            }

            if (new Rectangle(20, 10, 310, 36).Contains(p))
            {
                if (SearchRequested != null) SearchRequested();
                return;
            }

            int focusedCardH = (int)(CardH * 1.15f);
            int pillY = 104 + focusedCardH + 54;
            if (new Rectangle(this.Width - 170, pillY, 130, 34).Contains(p))
            {
                OpenTabCustomizeModal();
                return;
            }

            if (hoveredRecentIndex >= 0 && hoveredRecentIndex < recentItems.Count)
            {
                currentFocusLevel = 0;
                if (selectedRecentIndex == hoveredRecentIndex)
                {
                    GameItem it = recentItems[selectedRecentIndex];
                    TriggerLaunchAnimation(it, delegate { if (ItemLaunched != null) ItemLaunched(it); });
                }
                else
                {
                    selectedRecentIndex = hoveredRecentIndex;
                    RecalcTargetScroll();
                    Invalidate();
                }
                return;
            }

            if (hoveredPillIndex >= 0 && hoveredPillIndex < activeTabs.Count)
            {
                currentFocusLevel = 1;
                selectedPillIndex = hoveredPillIndex;
                selectedBottomCardIndex = 0;
                SoundFX.PlayNavTick();
                Invalidate();
                return;
            }

            if (hoveredBottomCardIndex >= 0)
            {
                currentFocusLevel = 2;
                selectedBottomCardIndex = hoveredBottomCardIndex;
                LaunchCurrentSelection();
                return;
            }
        }
        #endregion

        #region Paint Pipeline
        protected override void OnPaint(PaintEventArgs e)
        {
            Graphics g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.CompositingQuality = CompositingQuality.HighSpeed;
            g.InterpolationMode = InterpolationMode.Bilinear;
            g.TextRenderingHint = TextRenderingHint.ClearTypeGridFit;

            GameItem curGame = GetCurrentSelectedGame();
            string curHeroPath = (curGame != null) ? curGame.HeroPath : null;
            if (curHeroPath != lastHeroPathLoaded)
            {
                if (curHeroImg != null)
                {
                    prevHeroImg = curHeroImg;
                    curHeroImg = null;
                }
                if (!string.IsNullOrEmpty(curHeroPath))
                {
                    lock (heroLock)
                    {
                        heroCache.TryGetValue(curHeroPath, out curHeroImg);
                    }
                }
                heroFadeAlpha = (prevHeroImg != null) ? 0f : 1f;
                lastHeroPathLoaded = curHeroPath;
            }
            else if (curHeroImg == null && !string.IsNullOrEmpty(curHeroPath))
            {
                // Pick up once background thread finishes loading it
                lock (heroLock)
                {
                    heroCache.TryGetValue(curHeroPath, out curHeroImg);
                }
            }

            // Dark foundation background
            using (SolidBrush baseBg = new SolidBrush(Color.FromArgb(7, 9, 14)))
                g.FillRectangle(baseBg, this.ClientRectangle);

            Rectangle heroRect = new Rectangle(0, 0, this.Width, (int)(this.Height * 0.72f));
            if (prevHeroImg != null && heroFadeAlpha < 1f)
            {
                GraphicsUtils.DrawImageWithOpacity(g, prevHeroImg, heroRect, (1f - heroFadeAlpha) * 0.85f * introAlpha);
            }
            if (curHeroImg != null)
            {
                GraphicsUtils.DrawImageWithOpacity(g, curHeroImg, heroRect, heroFadeAlpha * 0.85f * introAlpha);
            }

            // Cinematic Vignette and Console Radial Spotlight
            using (LinearGradientBrush darkGrad = new LinearGradientBrush(
                this.ClientRectangle,
                Color.FromArgb((int)(110 * introAlpha), 7, 9, 14),
                Color.FromArgb((int)(250 * introAlpha), 7, 9, 14),
                LinearGradientMode.Vertical))
            {
                g.FillRectangle(darkGrad, this.ClientRectangle);
            }



            DrawExactTopBar(g);

            using (Font titleF = new Font("Segoe UI", 15.5f, FontStyle.Bold))
            using (SolidBrush tb = new SolidBrush(Color.FromArgb((int)(255 * introAlpha), 255, 255, 255)))
            {
                g.DrawString("Jogos recentes", titleF, tb, LeftMargin, 66);
            }

            DrawRecentCarousel(g);
            DrawFilterPills(g);
            if (e.ClipRectangle.Bottom > 535)
            {
                DrawActiveTabContent(g);
                DrawBottomBar(g);
            }

            if (launchOverlayAlpha > 0.01f && launchingItem != null)
            {
                DrawLaunchOverlay(g);
            }
        }

        private void DrawExactTopBar(Graphics g)
        {
            Rectangle topBarRect = new Rectangle(0, 0, this.Width, TopBarHeight);
            using (SolidBrush tb = new SolidBrush(Color.FromArgb(90, 8, 11, 16)))
                g.FillRectangle(tb, topBarRect);

            Rectangle searchBoxRect = new Rectangle(20, 10, 310, 36);
            using (GraphicsPath sbp = GraphicsUtils.CreateRoundedRectangle(searchBoxRect, 8))
            {
                using (SolidBrush sbg = new SolidBrush(Color.FromArgb(220, 255, 255, 255)))
                    g.FillPath(sbg, sbp);

                using (Font iconF = new Font("Segoe UI Emoji", 11f))
                    g.DrawString("🔍", iconF, Brushes.DimGray, 28, 19);

                using (Font textF = new Font("Segoe UI", 9.5f))
                    g.DrawString("Busque jogos Steam & Emuladores...", textF, Brushes.DimGray, 52, 18);
            }

                        // Botão HDR (Win + Alt + B)
            Rectangle hdrRect = GetHdrButtonRect();
            using (GraphicsPath hp = GraphicsUtils.CreateRoundedRectangle(hdrRect, 7))
            {
                Color hdrBg = isHoverHdr ? Color.FromArgb(230, 245, 158, 11) : (HdrToggler.IsHdrActive ? Color.FromArgb(210, 217, 119, 6) : Color.FromArgb(170, 30, 41, 59));
                using (SolidBrush hb = new SolidBrush(hdrBg))
                    g.FillPath(hb, hp);

                using (Pen hpen = new Pen(isHoverHdr ? Color.White : (HdrToggler.IsHdrActive ? Color.Gold : Color.FromArgb(80, 255, 255, 255)), 1.2f))
                    g.DrawPath(hpen, hp);

                using (Font hf = new Font("Segoe UI", 9f, FontStyle.Bold))
                using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                {
                    string hdrTxt = HdrToggler.IsHdrActive ? "☀ HDR ON" : "☼ HDR";
                    Color txtCol = (isHoverHdr || HdrToggler.IsHdrActive) ? Color.Black : Color.White;
                    using (SolidBrush tb = new SolidBrush(txtCol))
                        g.DrawString(hdrTxt, hf, tb, hdrRect, sf);
                }
            }

            int winBtnX = this.Width - 40;
            DrawWindowButton(g, winBtnX, 12, 28, 28, "✕", isHoverClose ? Color.FromArgb(220, 38, 38) : Color.Transparent);
            winBtnX -= 34;
            DrawWindowButton(g, winBtnX, 12, 28, 28, "□", isHoverMax ? Color.FromArgb(40, 50, 70) : Color.Transparent);
            winBtnX -= 34;
            DrawWindowButton(g, winBtnX, 12, 28, 28, "─", isHoverMin ? Color.FromArgb(40, 50, 70) : Color.Transparent);

            winBtnX -= 44;
            Rectangle avRect = new Rectangle(winBtnX, 10, 34, 34);
            using (GraphicsPath ap = GraphicsUtils.CreateRoundedRectangle(avRect, 6))
            {
                using (SolidBrush ab = new SolidBrush(Color.FromArgb(147, 51, 234)))
                    g.FillPath(ab, ap);
                using (Pen app = new Pen(Color.FromArgb(192, 132, 252), 1.5f))
                    g.DrawPath(app, ap);
                using (Font af = new Font("Segoe UI", 12f, FontStyle.Bold))
                using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                    g.DrawString("L", af, Brushes.White, avRect, sf);
            }

            winBtnX -= 55;
            using (Font cf = new Font("Segoe UI", 10.5f, FontStyle.Bold))
                g.DrawString(DateTime.Now.ToString("H:mm"), cf, Brushes.White, winBtnX, 18);

            if (XboxController.IsConnected)
            {
                winBtnX -= 34;
                using (Font xf = new Font("Segoe UI Emoji", 12f))
                    g.DrawString("🎮", xf, Brushes.LimeGreen, winBtnX, 17);
            }

            winBtnX -= 26;
            using (Font gf = new Font("Segoe UI Emoji", 12f))
                g.DrawString("🌐", gf, Brushes.LightSlateGray, winBtnX, 17);

            winBtnX -= 30;
            using (Font bf = new Font("Segoe UI Emoji", 12f))
                g.DrawString("🔔", bf, Brushes.LightSlateGray, winBtnX, 17);
        }

        private void DrawWindowButton(Graphics g, int x, int y, int w, int h, string text, Color bg)
        {
            Rectangle r = new Rectangle(x, y, w, h);
            if (bg != Color.Transparent)
            {
                using (GraphicsPath p = GraphicsUtils.CreateRoundedRectangle(r, 4))
                using (SolidBrush b = new SolidBrush(bg))
                    g.FillPath(b, p);
            }
            using (Font f = new Font("Segoe UI", 9.5f, FontStyle.Bold))
            using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                g.DrawString(text, f, Brushes.White, r, sf);
        }

        private void DrawRecentCarousel(Graphics g)
        {
            if (recentItems.Count == 0) return;

            int startY = 104;
            int screenCenterX = this.Width / 2;
            int cardStep = CardW + Gap;

            for (int i = 0; i < recentItems.Count; i++)
            {
                int cardBaseX = LeftMargin + (int)animatedScrollX + i * cardStep;
                int cardCenterX = cardBaseX + CardW / 2;
                float distFromCenter = Math.Abs(cardCenterX - screenCenterX);
                float normDist = Math.Min(1f, distFromCenter / 450f);

                bool isFocus = (i == selectedRecentIndex && currentFocusLevel == 0);
                bool isSelected = (i == selectedRecentIndex);

                float scale = isSelected ? 1.15f : (1.0f - (normDist * 0.12f));
                int w = (int)(CardW * scale);
                int h = (int)(CardH * scale);
                int x = cardCenterX - w / 2;
                int y = startY + (CardH - h) / 2;
                if (isSelected) y -= 6;

                Rectangle r = new Rectangle(x, y, w, h);
                if (r.Right < -40 || r.Left > this.Width + 40) continue;

                DrawRecentCard(g, r, recentItems[i], isSelected, isFocus, i == hoveredRecentIndex, normDist);
            }

            GameItem focusedItem = GetCurrentSelectedGame();
            if (focusedItem != null)
            {
                int textY = startY + (int)(CardH * 1.15f) + 4;
                int focusedCardCenterX = LeftMargin + (int)animatedScrollX + selectedRecentIndex * cardStep + CardW / 2;
                int textCenterX = Math.Max(280, Math.Min(this.Width - 280, focusedCardCenterX));

                // 1. Game Title with Drop Shadow
                using (Font tf = new Font("Segoe UI", 16.5f, FontStyle.Bold))
                using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                {
                    using (SolidBrush shadowB = new SolidBrush(Color.FromArgb(180, 0, 0, 0)))
                        g.DrawString(focusedItem.Title, tf, shadowB, new RectangleF(textCenterX - 349, textY + 2, 700, 26), sf);
                    g.DrawString(focusedItem.Title, tf, Brushes.White, new RectangleF(textCenterX - 350, textY, 700, 26), sf);
                }

                // 2. Platform Pill and Playtime
                string srcLabel = (focusedItem.Source != null) ? focusedItem.Source.ToUpper() : "PC";
                if (srcLabel == "EPIC") srcLabel = "EPIC GAMES";
                else if (srcLabel == "STEAM") srcLabel = "STEAM";
                else if (srcLabel == "HYDRA") srcLabel = "PC RECOMP";

                string playInfo = !string.IsNullOrEmpty(focusedItem.PlayTimeDisplay)
                    ? focusedItem.PlayTimeDisplay
                    : (focusedItem.PlayCount > 0 ? string.Format("TEMPO DE JOGO: {0} MIN", focusedItem.PlayCount * 15) : "INSTALADO");

                int infoY = textY + 28;
                using (Font pf = new Font("Segoe UI", 9f, FontStyle.Bold))
                using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                {
                    string fullInfo = string.Format("🎮 {0}   •   ⏳ {1}", srcLabel, playInfo);
                    g.DrawString(fullInfo, pf, Brushes.LightSkyBlue, new RectangleF(textCenterX - 350, infoY, 700, 20), sf);
                }
            }
        }

        private void DrawRecentCard(Graphics g, Rectangle r, GameItem item, bool isSelected, bool isFocus, bool isHovered, float normDist)
        {
            int radius = isSelected ? 12 : 9;

            if (isSelected)
            {
                // Multi-layered console ambient glow behind selected card
                GraphicsUtils.DrawGlow(g, r, radius, Color.FromArgb(120, 56, 189, 248), 10);
            }

            using (GraphicsPath cardPath = GraphicsUtils.CreateRoundedRectangle(r, radius))
            {
                GraphicsUtils.DrawShadow(g, r, radius, isSelected ? 160 : 60);
                g.SetClip(cardPath);

                Image img = imageProvider(item);
                if (img != null)
                {
                    GraphicsUtils.DrawImageAspectFill(g, img, r);
                }
                else
                {
                    using (LinearGradientBrush gb = new LinearGradientBrush(r, Color.FromArgb(30, 41, 59), Color.FromArgb(15, 23, 42), LinearGradientMode.ForwardDiagonal))
                        g.FillRectangle(gb, r);

                    using (Font logoFont = new Font("Segoe UI Emoji", 28f))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString(item.Source == "epic" ? "⚡" : "🎮", logoFont, Brushes.White, new Rectangle(r.X, r.Y + 30, r.Width, 50), sf);

                    using (Font nf = new Font("Segoe UI", 10.5f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString(item.Title, nf, Brushes.White, new Rectangle(r.X + 8, r.Y + 90, r.Width - 16, 70), sf);
                }

                // Inactive cards receive glass dimming to make active card pop
                if (!isSelected)
                {
                    int dimAlpha = (int)(40 + normDist * 75);
                    using (SolidBrush dim = new SolidBrush(Color.FromArgb(dimAlpha, 7, 9, 14)))
                        g.FillRectangle(dim, r);
                }
                else
                {
                    // Delicate top glass reflection on active card
                    Rectangle shineRect = new Rectangle(r.X, r.Y, r.Width, r.Height / 3);
                    using (LinearGradientBrush shineBrush = new LinearGradientBrush(shineRect, Color.FromArgb(50, 255, 255, 255), Color.FromArgb(0, 255, 255, 255), LinearGradientMode.Vertical))
                        g.FillRectangle(shineBrush, shineRect);
                }

                // Platform tag in bottom corner
                Rectangle padRect = new Rectangle(r.Right - 46, r.Bottom - 26, 40, 20);
                using (SolidBrush pb = new SolidBrush(Color.FromArgb(200, 10, 14, 20)))
                    g.FillRectangle(pb, padRect);
                using (Font cf = new Font("Segoe UI", 6.5f, FontStyle.Bold))
                using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                {
                    string src = (item.Source == "epic") ? "EPIC" : (item.Source == "steam" ? "STEAM" : "PC");
                    g.DrawString(src, cf, Brushes.LightSkyBlue, padRect, sf);
                }

                g.ResetClip();

                if (isSelected)
                {
                    using (Pen selectPen = new Pen(Color.FromArgb(56, 189, 248), 3.5f))
                        g.DrawPath(selectPen, cardPath);
                    using (Pen innerPen = new Pen(Color.FromArgb(100, 255, 255, 255), 1f))
                    {
                        Rectangle innerR = new Rectangle(r.X + 1, r.Y + 1, r.Width - 2, r.Height - 2);
                        using (GraphicsPath ip = GraphicsUtils.CreateRoundedRectangle(innerR, radius - 1))
                            g.DrawPath(innerPen, ip);
                    }
                }
                else
                {
                    using (Pen borderPen = new Pen(Color.FromArgb(35, 255, 255, 255), 1f))
                        g.DrawPath(borderPen, cardPath);
                }
            }
        }

                private string GetTabDisplayLabel(string tab)
        {
            if (tab == "NOVIDADES") return string.Format("NOVIDADES ({0})", recentItems.Count);
            if (tab == "PROGRAMAS") return string.Format("PROGRAMAS ({0})", taskbarApps.Count);
            if (tab == "RECOMENDADOS") return string.Format("RECOMENDADOS ({0})", recommendedGames.Count);
            if (tab == "EMULADORES") return string.Format("EMULADORES ({0})", emulatorCards.Count);
            if (tab == "RECOMP NATIVA") return string.Format("RECOMP NATIVA ({0})", recompCards.Count);
            return tab;
        }

        private void DrawFilterPills(Graphics g)
        {
            int focusedCardH = (int)(CardH * 1.15f);
            int pillY = 104 + focusedCardH + 54;
            int pillStartX = LeftMargin;

            using (Font bmpFont = new Font("Segoe UI", 7.5f, FontStyle.Bold))
            using (Font pillFont = new Font("Segoe UI", 9f, FontStyle.Bold))
            {
                // Draw LB console bumper prompt
                Rectangle lbRect = new Rectangle(pillStartX, pillY + 6, 28, 22);
                using (GraphicsPath lbp = GraphicsUtils.CreateRoundedRectangle(lbRect, 5))
                {
                    using (SolidBrush lbb = new SolidBrush(Color.FromArgb(25, 34, 48))) g.FillPath(lbb, lbp);
                    using (Pen lbPen = new Pen(Color.FromArgb(60, 255, 255, 255), 1f)) g.DrawPath(lbPen, lbp);
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString("LB", bmpFont, Brushes.LightSlateGray, lbRect, sf);
                }
                pillStartX += 36;
                // Measure tabs and find target animated pill coordinates
                List<Rectangle> pillRects = new List<Rectangle>();
                int curX = pillStartX;
                for (int i = 0; i < activeTabs.Count; i++)
                {
                    string label = GetTabDisplayLabel(activeTabs[i]);
                    SizeF sz = g.MeasureString(label, pillFont);
                    int pw = (int)sz.Width + 24;
                    Rectangle pr = new Rectangle(curX, pillY, pw, 34);
                    pillRects.Add(pr);
                    if (i == selectedPillIndex)
                    {
                        targetPillX = pr.X;
                        targetPillW = pr.Width;
                    }
                    curX += pw + 10;
                }

                // Draw Animated Sliding Capsule Indicator
                if (animatedPillW > 10)
                {
                    Rectangle animRect = new Rectangle((int)animatedPillX, pillY, (int)animatedPillW, 34);
                    GraphicsUtils.DrawGlow(g, animRect, 17, Color.FromArgb(80, 56, 189, 248), 6);
                    using (GraphicsPath apPath = GraphicsUtils.CreateRoundedRectangle(animRect, 17))
                    using (LinearGradientBrush apBrush = new LinearGradientBrush(animRect, Color.FromArgb(56, 189, 248), Color.FromArgb(37, 99, 235), LinearGradientMode.ForwardDiagonal))
                    {
                        g.FillPath(apBrush, apPath);
                        using (Pen apPen = new Pen(Color.FromArgb(180, 255, 255, 255), 1.5f))
                            g.DrawPath(apPen, apPath);
                    }
                }

                // Draw each tab
                for (int i = 0; i < activeTabs.Count; i++)
                {
                    Rectangle pr = pillRects[i];
                    bool isSelected = (i == selectedPillIndex);
                    bool isHovered = (i == hoveredPillIndex);

                    if (!isSelected)
                    {
                        using (GraphicsPath pp = GraphicsUtils.CreateRoundedRectangle(pr, 17))
                        {
                            Color bg = isHovered ? Color.FromArgb(28, 38, 54) : Color.FromArgb(16, 22, 32);
                            using (SolidBrush pb = new SolidBrush(bg)) g.FillPath(pb, pp);
                            using (Pen p = new Pen(Color.FromArgb(25, 255, 255, 255), 1f)) g.DrawPath(p, pp);
                        }
                    }

                    string displayLabel = GetTabDisplayLabel(activeTabs[i]);
                    Color fg = isSelected ? Color.White : (isHovered ? Color.White : Color.FromArgb(148, 163, 184));
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                    using (SolidBrush fb = new SolidBrush(fg))
                    {
                        if (isSelected)
                        {
                            using (SolidBrush sb = new SolidBrush(Color.FromArgb(160, 0, 0, 0)))
                                g.DrawString(displayLabel, pillFont, sb, new Rectangle(pr.X + 1, pr.Y + 1, pr.Width, pr.Height), sf);
                        }
                        g.DrawString(displayLabel, pillFont, fb, pr, sf);
                    }
                }

                // Draw RB console bumper prompt after pills
                Rectangle rbRect = new Rectangle(curX + 2, pillY + 6, 28, 22);
                using (GraphicsPath rbp = GraphicsUtils.CreateRoundedRectangle(rbRect, 5))
                {
                    using (SolidBrush rbb = new SolidBrush(Color.FromArgb(25, 34, 48))) g.FillPath(rbb, rbp);
                    using (Pen rbPen = new Pen(Color.FromArgb(60, 255, 255, 255), 1f)) g.DrawPath(rbPen, rbp);
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString("RB", bmpFont, Brushes.LightSlateGray, rbRect, sf);
                }
            }

            Rectangle cfgRect = new Rectangle(this.Width - 175, pillY, 135, 34);
            using (GraphicsPath cp = GraphicsUtils.CreateRoundedRectangle(cfgRect, 8))
            {
                Color cbg = isHoverConfig ? Color.FromArgb(40, 52, 74) : Color.FromArgb(20, 26, 38);
                using (SolidBrush cb = new SolidBrush(cbg))
                    g.FillPath(cb, cp);

                using (Pen cpPen = new Pen(isHoverConfig ? Color.FromArgb(56, 189, 248) : Color.FromArgb(30, 255, 255, 255), 1f))
                    g.DrawPath(cpPen, cp);

                using (Font cfgFont = new Font("Segoe UI", 7.5f, FontStyle.Bold))
                using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                using (SolidBrush fb = new SolidBrush(isHoverConfig ? Color.White : Color.FromArgb(148, 163, 184)))
                    g.DrawString("⚙  PERSONALIZAR", cfgFont, fb, cfgRect, sf);
            }
        }

        private void DrawActiveTabContent(Graphics g)
        {
            if (activeTabs.Count == 0) return;

            int focusedCardH = (int)(CardH * 1.15f);
            int pillY = 104 + focusedCardH + 54;
            int shelfY = pillY + 76;
            int bottomBarY = this.Height - 42;
            int availableH = bottomBarY - shelfY - 10;
            if (availableH < 120) availableH = 120;

            string currentTab = (selectedPillIndex >= 0 && selectedPillIndex < activeTabs.Count)
                ? activeTabs[selectedPillIndex]
                : activeTabs[0];

            if (currentTab.Contains("RECOMP"))
            {
                DrawRecompShelf(g, shelfY, availableH);
            }
            else if (currentTab.Contains("EMULADORES"))
            {
                DrawEmulatorsShelf(g, shelfY, availableH);
            }
            else if (currentTab.Contains("PROGRAMAS"))
            {
                DrawProgramsShelf(g, shelfY, availableH);
            }
            else if (currentTab.Contains("RECOMENDADOS"))
            {
                DrawRecommendedShelf(g, shelfY, availableH);
            }
            else
            {
                DrawNewsShelf(g, shelfY, availableH);
            }
        }

        private void DrawRecompShelf(Graphics g, int shelfY, int availableH)
        {
            int cols = Math.Max(1, recompCards.Count);
            int cardW = Math.Max(200, (this.Width - 80 - (cols - 1) * 16) / cols);
            int cardH = Math.Min(300, Math.Max(180, availableH - 24));

            for (int i = 0; i < recompCards.Count; i++)
            {
                var card = recompCards[i];
                Rectangle cr = new Rectangle(LeftMargin + i * (cardW + 16), shelfY + 24, cardW, cardH);
                bool isFocus = (currentFocusLevel == 2 && selectedBottomCardIndex == i);
                bool isHover = (hoveredBottomCardIndex == i);

                using (GraphicsPath cp = GraphicsUtils.CreateRoundedRectangle(cr, 12))
                {
                    GraphicsUtils.DrawShadow(g, cr, 12, isFocus ? 110 : 50);
                    g.SetClip(cp);

                    using (LinearGradientBrush b = new LinearGradientBrush(cr, card.ColorStart, card.ColorEnd, LinearGradientMode.ForwardDiagonal))
                        g.FillRectangle(b, cr);

                    // Category Pill
                    Rectangle topBadge = new Rectangle(cr.X + 10, cr.Y + 12, cr.Width - 20, 22);
                    using (SolidBrush bb = new SolidBrush(Color.FromArgb(160, 0, 0, 0)))
                        g.FillRectangle(bb, topBadge);
                    using (Font bf = new Font("Segoe UI", 7.5f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString("RECOMP NATIVA • PC", bf, Brushes.LightCyan, topBadge, sf);

                    // Real Shortcut Icon
                    Image icoImg = null;
                    if (!appIconCache.TryGetValue(card.LnkPath, out icoImg))
                    {
                        try
                        {
                            using (Icon ico = Icon.ExtractAssociatedIcon(card.LnkPath))
                            {
                                if (ico != null)
                                {
                                    icoImg = ico.ToBitmap();
                                    appIconCache[card.LnkPath] = icoImg;
                                }
                            }
                        }
                        catch { }
                    }

                    if (icoImg != null)
                    {
                        Rectangle iconRect = new Rectangle(cr.X + (cr.Width - 48) / 2, cr.Y + 44, 48, 48);
                        g.DrawImage(icoImg, iconRect);
                    }
                    else
                    {
                        using (Font ef = new Font("Segoe UI Emoji", 30f))
                        using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                            g.DrawString(card.IconEmoji, ef, Brushes.White, new RectangleF(cr.X, cr.Y + 44, cr.Width, 48), sf);
                    }

                    // Title
                    using (Font tf = new Font("Segoe UI", 11f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, Trimming = StringTrimming.EllipsisCharacter })
                        g.DrawString(card.Title, tf, Brushes.White, new RectangleF(cr.X + 8, cr.Y + 102, cr.Width - 16, 24), sf);

                    // Category / Description
                    using (Font df = new Font("Segoe UI", 8f))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                        g.DrawString(card.Category, df, Brushes.LightSlateGray, new RectangleF(cr.X + 10, cr.Y + 128, cr.Width - 20, 42), sf);

                    // Launch Button Strip
                    Rectangle btnStrip = new Rectangle(cr.X, cr.Bottom - 38, cr.Width, 38);
                    Color stripBg = isFocus ? Color.FromArgb(230, 56, 189, 248) : Color.FromArgb(200, 15, 23, 42);
                    Color stripFg = isFocus ? Color.Black : Color.White;
                    using (SolidBrush sb = new SolidBrush(stripBg))
                        g.FillRectangle(sb, btnStrip);

                    using (Font bfont = new Font("Segoe UI", 8.5f, FontStyle.Bold))
                    using (SolidBrush sbf = new SolidBrush(stripFg))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString("▶ JOGAR RECOMP", bfont, sbf, btnStrip, sf);

                    g.ResetClip();

                    using (Pen p = new Pen(isFocus ? Color.FromArgb(56, 189, 248) : (isHover ? Color.White : Color.FromArgb(35, 255, 255, 255)), isFocus ? 3f : 1f))
                        g.DrawPath(p, cp);
                }
            }
        }

        private void DrawEmulatorsShelf(Graphics g, int shelfY, int availableH)
        {
            int cardW = (this.Width - 80 - 3 * 18) / 4;
            int cardH = Math.Min(300, Math.Max(180, availableH - 24));

            for (int i = 0; i < emulatorCards.Count; i++)
            {
                var card = emulatorCards[i];
                Rectangle cr = new Rectangle(LeftMargin + i * (cardW + 18), shelfY + 24, cardW, cardH);
                bool isFocus = (currentFocusLevel == 2 && selectedBottomCardIndex == i);
                bool isHover = (hoveredBottomCardIndex == i);

                using (GraphicsPath cp = GraphicsUtils.CreateRoundedRectangle(cr, 12))
                {
                    GraphicsUtils.DrawShadow(g, cr, 12, isFocus ? 110 : 50);
                    g.SetClip(cp);

                    using (LinearGradientBrush b = new LinearGradientBrush(cr, card.ColorStart, card.ColorEnd, LinearGradientMode.ForwardDiagonal))
                        g.FillRectangle(b, cr);

                    Rectangle topBadge = new Rectangle(cr.X + 12, cr.Y + 12, cr.Width - 24, 22);
                    using (SolidBrush bb = new SolidBrush(Color.FromArgb(160, 0, 0, 0)))
                        g.FillRectangle(bb, topBadge);
                    using (Font bf = new Font("Segoe UI", 7.5f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString(card.Badge, bf, Brushes.LightCyan, topBadge, sf);

                    using (Font ef = new Font("Segoe UI Emoji", 32f))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                        g.DrawString(card.IconEmoji, ef, Brushes.White, new RectangleF(cr.X, cr.Y + 44, cr.Width, 52), sf);

                    using (Font tf = new Font("Segoe UI", 11.5f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                        g.DrawString(card.Title, tf, Brushes.White, new RectangleF(cr.X + 8, cr.Y + 104, cr.Width - 16, 24), sf);

                    using (Font rf = new Font("Segoe UI", 9f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                        g.DrawString(card.RomsBadge, rf, Brushes.Gold, new RectangleF(cr.X + 8, cr.Y + 130, cr.Width - 16, 20), sf);

                    using (Font df = new Font("Segoe UI", 8f))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                        g.DrawString(card.Description, df, Brushes.LightSlateGray, new RectangleF(cr.X + 12, cr.Y + 154, cr.Width - 24, 46), sf);

                    Rectangle btnStrip = new Rectangle(cr.X, cr.Bottom - 38, cr.Width, 38);
                    Color stripBg = isFocus ? Color.FromArgb(230, 56, 189, 248) : Color.FromArgb(200, 15, 23, 42);
                    Color stripFg = isFocus ? Color.Black : Color.White;
                    using (SolidBrush sb = new SolidBrush(stripBg))
                        g.FillRectangle(sb, btnStrip);

                    using (Font bfont = new Font("Segoe UI", 8.5f, FontStyle.Bold))
                    using (SolidBrush sbf = new SolidBrush(stripFg))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString("▶ ABRIR EMULADOR / JOGAR", bfont, sbf, btnStrip, sf);

                    g.ResetClip();

                    using (Pen p = new Pen(isFocus ? Color.FromArgb(56, 189, 248) : (isHover ? Color.White : Color.FromArgb(35, 255, 255, 255)), isFocus ? 3f : 1f))
                        g.DrawPath(p, cp);
                }
            }
        }

        private void DrawProgramsShelf(Graphics g, int shelfY, int availableH)
        {
            int cols = 7;
            int cardW = Math.Max(180, (this.Width - 80 - (cols - 1) * 14) / cols);
            int cardH = Math.Min(145, (availableH - 24) / 2);

            for (int i = 0; i < taskbarApps.Count; i++)
            {
                var app = taskbarApps[i];
                int row = i / cols;
                int col = i % cols;
                Rectangle ar = new Rectangle(LeftMargin + col * (cardW + 14), shelfY + 20 + row * (cardH + 14), cardW, cardH);
                if (ar.Bottom > this.Height - 42) break;

                bool isFocus = (currentFocusLevel == 2 && selectedBottomCardIndex == i);
                bool isHover = (hoveredBottomCardIndex == i);

                using (GraphicsPath ap = GraphicsUtils.CreateRoundedRectangle(ar, 10))
                {
                    GraphicsUtils.DrawShadow(g, ar, 10, isFocus ? 90 : 40);
                    g.SetClip(ap);

                    Color bg1 = isFocus ? Color.FromArgb(28, 44, 68) : (isHover ? Color.FromArgb(24, 34, 52) : Color.FromArgb(16, 23, 34));
                    using (LinearGradientBrush b = new LinearGradientBrush(ar, bg1, Color.FromArgb(11, 15, 22), LinearGradientMode.Vertical))
                        g.FillRectangle(b, ar);

                    Image appIcon = null;
                    if (!appIconCache.TryGetValue(app.ExePath, out appIcon))
                    {
                        try
                        {
                            using (Icon ico = Icon.ExtractAssociatedIcon(app.ExePath))
                            {
                                if (ico != null)
                                {
                                    appIcon = ico.ToBitmap();
                                    appIconCache[app.ExePath] = appIcon;
                                }
                            }
                        }
                        catch { }
                    }

                    if (appIcon != null)
                    {
                        Rectangle iconRect = new Rectangle(ar.X + (ar.Width - 40) / 2, ar.Y + 14, 40, 40);
                        g.DrawImage(appIcon, iconRect);
                    }
                    else
                    {
                        using (Font ef = new Font("Segoe UI Emoji", 24f))
                        using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                            g.DrawString("💻", ef, Brushes.LightCyan, new RectangleF(ar.X, ar.Y + 12, ar.Width, 40), sf);
                    }

                    using (Font tf = new Font("Segoe UI", 9f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, Trimming = StringTrimming.EllipsisCharacter })
                        g.DrawString(app.Title, tf, Brushes.White, new RectangleF(ar.X + 6, ar.Y + 62, ar.Width - 12, 34), sf);

                    using (Font tagFont = new Font("Segoe UI", 7.5f))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                        g.DrawString("Fixado na Barra", tagFont, Brushes.SlateGray, new RectangleF(ar.X + 6, ar.Y + 98, ar.Width - 12, 16), sf);

                    Rectangle botStrip = new Rectangle(ar.X, ar.Bottom - 24, ar.Width, 24);
                    Color stripBg = isFocus ? Color.FromArgb(220, 56, 189, 248) : Color.FromArgb(160, 10, 14, 20);
                    Color stripFg = isFocus ? Color.Black : Color.LightSteelBlue;
                    using (SolidBrush sb = new SolidBrush(stripBg))
                        g.FillRectangle(sb, botStrip);
                    using (Font bf = new Font("Segoe UI", 7.5f, FontStyle.Bold))
                    using (SolidBrush sbf = new SolidBrush(stripFg))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString("▶ ABRIR", bf, sbf, botStrip, sf);

                    g.ResetClip();

                    using (Pen p = new Pen(isFocus ? Color.FromArgb(56, 189, 248) : (isHover ? Color.White : Color.FromArgb(30, 255, 255, 255)), isFocus ? 2.5f : 1f))
                        g.DrawPath(p, ap);
                }
            }
        }

        private void DrawNewsShelf(Graphics g, int shelfY, int availableH)
        {
            int cardW = (this.Width - 80 - 3 * 18) / 4;
            int cardH = Math.Min(280, Math.Max(180, availableH - 24));

            for (int i = 0; i < newsBanners.Count; i++)
            {
                var banner = newsBanners[i];
                Rectangle br = new Rectangle(LeftMargin + i * (cardW + 18), shelfY + 24, cardW, cardH);
                bool isFocus = (currentFocusLevel == 2 && selectedBottomCardIndex == i);
                bool isHover = (hoveredBottomCardIndex == i);

                using (Font df = new Font("Segoe UI", 8.5f, FontStyle.Bold))
                    g.DrawString(banner.TimeLabel, df, Brushes.SlateGray, br.X + 2, shelfY + 4);

                using (GraphicsPath bp = GraphicsUtils.CreateRoundedRectangle(br, 10))
                {
                    GraphicsUtils.DrawShadow(g, br, 10, isFocus ? 90 : 40);
                    g.SetClip(bp);

                    using (LinearGradientBrush bb = new LinearGradientBrush(br, banner.ColorStart, banner.ColorEnd, LinearGradientMode.ForwardDiagonal))
                        g.FillRectangle(bb, br);

                    Rectangle badgeR = new Rectangle(br.Right - 94, br.Y + 10, 84, 20);
                    using (SolidBrush bgb = new SolidBrush(Color.FromArgb(180, 0, 0, 0)))
                        g.FillRectangle(bgb, badgeR);
                    using (Font bf = new Font("Segoe UI", 7f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString(banner.Category, bf, Brushes.LightCyan, badgeR, sf);

                    Rectangle bottomStrip = new Rectangle(br.X, br.Bottom - 58, br.Width, 58);
                    using (SolidBrush sb = new SolidBrush(Color.FromArgb(235, 10, 14, 20)))
                        g.FillRectangle(sb, bottomStrip);

                    using (Font tf = new Font("Segoe UI", 9.5f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Trimming = StringTrimming.EllipsisCharacter })
                        g.DrawString(banner.Title, tf, Brushes.White, new RectangleF(br.X + 10, bottomStrip.Y + 6, br.Width - 20, 20), sf);

                    using (Font sfFont = new Font("Segoe UI", 8f))
                    using (StringFormat sf = new StringFormat { Trimming = StringTrimming.EllipsisCharacter })
                        g.DrawString(banner.Subtitle, sfFont, Brushes.LightSlateGray, new RectangleF(br.X + 10, bottomStrip.Y + 28, br.Width - 20, 20), sf);

                    g.ResetClip();

                    using (Pen p = new Pen(isFocus ? Color.FromArgb(56, 189, 248) : (isHover ? Color.White : Color.FromArgb(35, 255, 255, 255)), isFocus ? 2.5f : 1f))
                        g.DrawPath(p, bp);
                }
            }
        }

        private void DrawRecommendedShelf(Graphics g, int shelfY, int availableH)
        {
            int cols = Math.Min(6, recommendedGames.Count);
            if (cols == 0) return;
            int cardH = Math.Min(310, Math.Max(220, availableH - 28));
            int cardW = (int)(cardH * 0.68f);
            int totalShelfW = cols * cardW + (cols - 1) * 16;
            int shelfStartX = Math.Max(LeftMargin, (this.Width - totalShelfW) / 2);

            for (int i = 0; i < cols; i++)
            {
                var game = recommendedGames[i];
                Rectangle gr = new Rectangle(shelfStartX + i * (cardW + 16), shelfY + 24, cardW, cardH);
                bool isFocus = (currentFocusLevel == 2 && selectedBottomCardIndex == i);
                bool isHover = (hoveredBottomCardIndex == i);

                using (GraphicsPath gp = GraphicsUtils.CreateRoundedRectangle(gr, 10))
                {
                    GraphicsUtils.DrawShadow(g, gr, 10, isFocus ? 90 : 40);
                    g.SetClip(gp);

                    Image img = imageProvider(game);
                    if (img != null)
                    {
                        GraphicsUtils.DrawImageAspectFill(g, img, gr);
                    }
                    else
                    {
                        using (LinearGradientBrush gb = new LinearGradientBrush(gr, Color.FromArgb(30, 40, 58), Color.FromArgb(12, 16, 24), LinearGradientMode.Vertical))
                            g.FillRectangle(gb, gr);
                    }

                    Rectangle botStrip = new Rectangle(gr.X, gr.Bottom - 44, gr.Width, 44);
                    using (SolidBrush sb = new SolidBrush(Color.FromArgb(220, 10, 14, 20)))
                        g.FillRectangle(sb, botStrip);

                    using (Font tf = new Font("Segoe UI", 8.5f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Trimming = StringTrimming.EllipsisCharacter })
                        g.DrawString(game.Title, tf, Brushes.White, new RectangleF(gr.X + 6, botStrip.Y + 4, gr.Width - 12, 18), sf);

                    using (Font pf = new Font("Segoe UI", 7.5f))
                        g.DrawString(game.Platform, pf, Brushes.LightSteelBlue, gr.X + 6, botStrip.Y + 22);

                    g.ResetClip();

                    using (Pen p = new Pen(isFocus ? Color.FromArgb(56, 189, 248) : (isHover ? Color.White : Color.FromArgb(30, 255, 255, 255)), isFocus ? 2.5f : 1f))
                        g.DrawPath(p, gp);
                }
            }
        }

        private void DrawBottomBar(Graphics g)
        {
            Rectangle botRect = new Rectangle(0, this.Height - 40, this.Width, 40);
            using (SolidBrush bb = new SolidBrush(Color.FromArgb(250, 7, 9, 13)))
                g.FillRectangle(bb, botRect);

            DrawKeycapButton(g, 18, this.Height - 32, "F1", "BUSCA");
            DrawKeycapButton(g, 100, this.Height - 32, "F8", "HDR ON/OFF");
            DrawKeycapButton(g, 215, this.Height - 32, "F5", "ATUALIZAR");

            int rx = this.Width - 20;
            rx = DrawKeycapRight(g, rx, this.Height - 32, XboxController.IsConnected ? "B" : "Esc", "VOLTAR");
            rx = DrawKeycapRight(g, rx, this.Height - 32, XboxController.IsConnected ? "A" : "Enter", "SELECIONAR / JOGAR");
            rx = DrawKeycapRight(g, rx, this.Height - 32, XboxController.IsConnected ? "LB / RB" : "Q / E", "MOVER ABAS");
            rx = DrawKeycapRight(g, rx, this.Height - 32, XboxController.IsConnected ? "D-PAD" : "← → ↑ ↓", "NAVEGAR");
        }

        private void DrawKeycapButton(Graphics g, int x, int y, string key, string label)
        {
            using (Font kf = new Font("Segoe UI", 7.5f, FontStyle.Bold))
            using (Font lf = new Font("Segoe UI", 8f, FontStyle.Bold))
            {
                SizeF ksz = g.MeasureString(key, kf);
                int kw = Math.Max(26, (int)ksz.Width + 10);
                Rectangle kr = new Rectangle(x, y, kw, 20);

                using (GraphicsPath kp = GraphicsUtils.CreateRoundedRectangle(kr, 4))
                {
                    using (SolidBrush kb = new SolidBrush(Color.FromArgb(240, 240, 245)))
                        g.FillPath(kb, kp);
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString(key, kf, Brushes.Black, kr, sf);
                }

                g.DrawString(label, lf, Brushes.LightSlateGray, x + kw + 8, y + 2);
            }
        }

        private int DrawKeycapRight(Graphics g, int rightX, int y, string key, string label)
        {
            using (Font kf = new Font("Segoe UI", 7.5f, FontStyle.Bold))
            using (Font lf = new Font("Segoe UI", 8f, FontStyle.Bold))
            {
                SizeF lsz = g.MeasureString(label, lf);
                SizeF ksz = g.MeasureString(key, kf);
                int kw = Math.Max(24, (int)ksz.Width + 8);
                int totalW = kw + 6 + (int)lsz.Width;
                int startX = rightX - totalW;

                Rectangle kr = new Rectangle(startX, y, kw, 20);
                using (GraphicsPath kp = GraphicsUtils.CreateRoundedRectangle(kr, 4))
                {
                    using (SolidBrush kb = new SolidBrush(Color.FromArgb(240, 240, 245)))
                        g.FillPath(kb, kp);
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString(key, kf, Brushes.Black, kr, sf);
                }

                g.DrawString(label, lf, Brushes.LightSlateGray, startX + kw + 6, y + 2);
                return startX - 22;
            }
        }

        private void DrawLaunchOverlay(Graphics g)
        {
            int alpha = (int)(230 * launchOverlayAlpha);
            if (alpha > 255) alpha = 255;

            using (SolidBrush ob = new SolidBrush(Color.FromArgb(alpha, 6, 8, 12)))
                g.FillRectangle(ob, this.ClientRectangle);

            string itemName = "Jogo";
            if (launchingItem is GameItem) itemName = ((GameItem)launchingItem).Title;
            else if (launchingItem is RecompEntry) itemName = ((RecompEntry)launchingItem).Title;
            else if (launchingItem is EmulatorHubCard) itemName = ((EmulatorHubCard)launchingItem).Title;
            else if (launchingItem is EmulatorEntry) itemName = ((EmulatorEntry)launchingItem).Name;
            else if (launchingItem is NewsBannerCard) itemName = ((NewsBannerCard)launchingItem).Title;

            float pulseScale = 1f + (float)Math.Sin(launchPulse * 4f) * 0.04f;
            int boxW = (int)(180 * pulseScale);
            int boxH = (int)(180 * pulseScale);
            Rectangle centerBox = new Rectangle(this.Width / 2 - boxW / 2, this.Height / 2 - boxH / 2 - 30, boxW, boxH);

            using (GraphicsPath cp = GraphicsUtils.CreateRoundedRectangle(centerBox, 20))
            {
                using (LinearGradientBrush b = new LinearGradientBrush(centerBox, Color.FromArgb(56, 189, 248), Color.FromArgb(147, 51, 234), LinearGradientMode.ForwardDiagonal))
                    g.FillPath(b, cp);

                using (Font ef = new Font("Segoe UI Emoji", 44f))
                using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                    g.DrawString("🚀", ef, Brushes.White, centerBox, sf);
            }

            using (Font tf = new Font("Segoe UI", 18f, FontStyle.Bold))
            using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                g.DrawString("Iniciando " + itemName + "...", tf, Brushes.White, new RectangleF(this.Width / 2 - 400, this.Height / 2 + 80, 800, 36), sf);

            using (Font sfFont = new Font("Segoe UI", 10.5f))
            using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                g.DrawString("Aproveite a jogatina!", sfFont, Brushes.LightSlateGray, new RectangleF(this.Width / 2 - 400, this.Height / 2 + 120, 800, 26), sf);
        }
        #endregion
    }
    #endregion
'''

part4 = r'''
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
            this.KeyPreview = true;
            this.DoubleBuffered = true;

            this.FormBorderStyle = FormBorderStyle.None;
            this.WindowState = FormWindowState.Maximized;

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

        protected override void OnActivated(EventArgs e)
        {
            base.OnActivated(e);
            // Atualização automática: se algum jogo for desinstalado pelo usuário fora do hub,
            // ao focar na janela o app re-escaneia e remove os desinstalados na hora!
            LoadLibrary();
        }

        protected override void OnKeyDown(KeyEventArgs e)
        {
            base.OnKeyDown(e);
            if (e.KeyCode == Keys.F5)
            {
                LoadLibrary();
                homeCanvas.Invalidate();
                e.Handled = true;
            }
                        else if (e.KeyCode == Keys.F8 || (e.Control && e.KeyCode == Keys.H))
            {
                HdrToggler.ToggleHdr();
                SoundFX.PlayLaunchChime();
                homeCanvas.ShowToast(HdrToggler.IsHdrActive ? "HDR Ativado (Win+Alt+B)" : "HDR Desativado (Win+Alt+B)");
                homeCanvas.Invalidate();
                e.Handled = true;
            }
            else if (e.KeyCode == Keys.F11)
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
            else if (target is RecompEntry)
            {
                RecompEntry r = (RecompEntry)target;
                targetPath = r.LnkPath;
                targetArgs = r.Args;
                workDir = r.WorkingDir;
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
            string crashLog = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "crash_report.txt");
            Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
            Application.ThreadException += delegate(object s, System.Threading.ThreadExceptionEventArgs args)
            {
                File.WriteAllText(crashLog, "THREAD EXCEPTION:\n" + args.Exception.ToString());
            };
            AppDomain.CurrentDomain.UnhandledException += delegate(object s, UnhandledExceptionEventArgs args)
            {
                File.WriteAllText(crashLog, "DOMAIN EXCEPTION:\n" + args.ExceptionObject.ToString());
            };

            try
            {
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.Run(new MainForm());
            }
            catch (Exception ex)
            {
                File.WriteAllText(crashLog, "MAIN CATCH:\n" + ex.ToString());
            }
        }
    }
    #endregion
}
'''

target_path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\LipsGamehub.cs"
with open(target_path, "w", encoding="utf-8") as f:
    f.write(part1)
    f.write(part2)
    f.write(part3)
    f.write(part4)

print("Full LipsGamehub.cs written successfully with RECOMP NATIVA tab!")
