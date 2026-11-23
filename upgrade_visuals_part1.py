import re

path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Add SoundFX.PlayNavTick() synthesizer for tactile console clicks
soundfx_marker = "public static void PlayLaunchChime()"
nav_tick_code = '''        private static byte[] tickWavBytes = null;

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

        public static void PlayLaunchChime()'''

if "public static void PlayNavTick()" not in text:
    text = text.replace(soundfx_marker, nav_tick_code)
    print("Added PlayNavTick to SoundFX!")

# 2. Add Ambient Particle System & Smooth Hero Crossfade fields to SteamBigPictureHomeCanvas
particle_fields = '''        // Console Ambient Particle System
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

        // Animated Tab Indicator
        private float animatedPillX = 40f;
        private float animatedPillW = 100f;
        private float targetPillX = 40f;
        private float targetPillW = 100f;
'''

if "AmbientParticle" not in text:
    marker_fields = "private TabConfig tabConfig = new TabConfig();"
    text = text.replace(marker_fields, marker_fields + "\n" + particle_fields)
    print("Added particle, crossfade, and animated tab indicator fields!")

# 3. Initialize particles in constructor
init_particles = '''            // Init ambient particles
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
'''

if "Init ambient particles" not in text:
    marker_ctor = "emulatorCards = LibraryScanner.GetEmulatorHubs();"
    text = text.replace(marker_ctor, init_particles + "\n            " + marker_ctor)
    print("Initialized ambient particles in constructor!")

# 4. Update On240FpsTick to update particles, crossfade, and tab slider
particle_tick_code = '''            // Update Ambient Particles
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
                heroFadeAlpha += 0.08f;
                if (heroFadeAlpha >= 1f) heroFadeAlpha = 1f;
                needRedraw = true;
            }

            // Update Animated Tab Slider
            float pillDiffX = targetPillX - animatedPillX;
            float pillDiffW = targetPillW - animatedPillW;
            if (Math.Abs(pillDiffX) > 0.5f || Math.Abs(pillDiffW) > 0.5f)
            {
                float pLerp = 1f - (float)Math.Exp(-18.0 * dt);
                animatedPillX += pillDiffX * Math.Min(1f, pLerp);
                animatedPillW += pillDiffW * Math.Min(1f, pLerp);
                needRedraw = true;
            }
            else
            {
                animatedPillX = targetPillX;
                animatedPillW = targetPillW;
            }
'''

if "Update Ambient Particles" not in text:
    marker_tick = "if (toastAlpha > 0f)"
    text = text.replace(marker_tick, particle_tick_code + "\n            " + marker_tick)
    print("Added particle and crossfade update in On240FpsTick!")

# 5. PlayNavTick on navigation
if "SoundFX.PlayNavTick();" not in text:
    text = text.replace("selectedRecentIndex = next;\n                    RecalcTargetScroll();", "selectedRecentIndex = next;\n                    RecalcTargetScroll();\n                    SoundFX.PlayNavTick();")
    text = text.replace("selectedPillIndex--;", "selectedPillIndex--;\n                    SoundFX.PlayNavTick();")
    text = text.replace("selectedPillIndex++;", "selectedPillIndex++;\n                    SoundFX.PlayNavTick();")
    print("Added SoundFX.PlayNavTick to horizontal/pill navigation!")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("First pass applied!")
