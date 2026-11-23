path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Replace 5-pass DrawGlow with single fast glow pen
old_glow = '''        public static void DrawGlow(Graphics g, Rectangle r, int radius, Color glowColor, int spread)
        {
            for (int s = spread; s >= 1; s -= 2)
            {
                int a = (int)(glowColor.A * (1.0f - (float)s / (spread + 1)));
                if (a <= 0) continue;
                Rectangle gr = new Rectangle(r.X - s, r.Y - s, r.Width + s * 2, r.Height + s * 2);
                using (GraphicsPath gp = CreateRoundedRectangle(gr, radius + s))
                using (Pen pen = new Pen(Color.FromArgb(a, glowColor.R, glowColor.G, glowColor.B), 2f))
                {
                    g.DrawPath(pen, gp);
                }
            }
        }'''

new_glow = '''        public static void DrawGlow(Graphics g, Rectangle r, int radius, Color glowColor, int spread)
        {
            Rectangle gr = new Rectangle(r.X - 3, r.Y - 3, r.Width + 6, r.Height + 6);
            using (GraphicsPath gp = CreateRoundedRectangle(gr, radius + 3))
            using (Pen pen = new Pen(Color.FromArgb(Math.Min(120, (int)glowColor.A), glowColor.R, glowColor.G, glowColor.B), 4f))
            {
                g.DrawPath(pen, gp);
            }
        }'''

if old_glow in text:
    text = text.replace(old_glow, new_glow)
    print("Optimized DrawGlow to single pass!")

# 2. Optimize OnPaint graphics settings
text = text.replace("g.SmoothingMode = SmoothingMode.HighQuality;", "g.SmoothingMode = SmoothingMode.AntiAlias;\n            g.CompositingQuality = CompositingQuality.HighSpeed;")
print("Optimized Graphics CompositingQuality!")

# 3. Remove per-frame AmbientParticle drawing to avoid 240Hz full-screen redraw overhead
old_particles_draw = '''            // Floating Ambient Particles (Steam Deck / Console dynamic dust)
            for (int pi = 0; pi < particles.Count; pi++)
            {
                var pt = particles[pi];
                int pAlpha = (int)(pt.Alpha * 255 * introAlpha);
                if (pAlpha > 255) pAlpha = 255;
                if (pAlpha < 0) pAlpha = 0;
                using (SolidBrush pb = new SolidBrush(Color.FromArgb(pAlpha, 147, 197, 253)))
                    g.FillEllipse(pb, pt.X, pt.Y, pt.Size, pt.Size);
            }'''

if old_particles_draw in text:
    text = text.replace(old_particles_draw, "")
    print("Removed per-frame particle drawing!")

# 4. Downscale hero images to 1280x720 in PreloadAllAssetsAsync for 2.25x faster blitting
old_hero_bmp = '''                                    Bitmap fastBmp = new Bitmap(raw.Width, raw.Height, System.Drawing.Imaging.PixelFormat.Format32bppPArgb);
                                    using (Graphics g2 = Graphics.FromImage(fastBmp))
                                        g2.DrawImage(raw, 0, 0, raw.Width, raw.Height);'''

new_hero_bmp = '''                                    int hw = Math.Min(1280, raw.Width);
                                    int hh = (int)(raw.Height * ((float)hw / raw.Width));
                                    Bitmap fastBmp = new Bitmap(hw, hh, System.Drawing.Imaging.PixelFormat.Format32bppPArgb);
                                    using (Graphics g2 = Graphics.FromImage(fastBmp))
                                    {
                                        g2.InterpolationMode = InterpolationMode.Bilinear;
                                        g2.DrawImage(raw, 0, 0, hw, hh);
                                    }'''

if old_hero_bmp in text:
    text = text.replace(old_hero_bmp, new_hero_bmp)
    print("Optimized hero bitmap size to 1280w!")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Saved build_hub.py!")
