import re

path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Add DrawImageWithOpacity and DrawGlow to GraphicsUtils
glow_utils = '''        public static void DrawImageWithOpacity(Graphics g, Image img, Rectangle dest, float opacity)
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
        }
'''

if "public static void DrawGlow" not in text:
    marker_gu = "public static void DrawShadow("
    text = text.replace(marker_gu, glow_utils + "\n        " + marker_gu)
    print("Added DrawImageWithOpacity and DrawGlow to GraphicsUtils!")

# 2. Add recentPlayButtonRect field to SteamBigPictureHomeCanvas
if "private Rectangle recentPlayButtonRect" not in text:
    marker_btn = "private TabConfig tabConfig = new TabConfig();"
    text = text.replace(marker_btn, marker_btn + "\n        private Rectangle recentPlayButtonRect = Rectangle.Empty;")
    print("Added recentPlayButtonRect field!")

# 3. Update SteamBigPictureHomeCanvas.OnPaint for smooth hero crossfade, vignette & ambient particles
old_hero_paint = '''            GameItem curGame = GetCurrentSelectedGame();
            Image heroImg = null;
            if (curGame != null && !string.IsNullOrEmpty(curGame.HeroPath) && File.Exists(curGame.HeroPath))
            {
                try
                {
                    using (var fs = new FileStream(curGame.HeroPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
                        heroImg = Image.FromStream(fs);
                }
                catch { }
            }

            if (heroImg != null)
            {
                Rectangle heroRect = new Rectangle(0, 0, this.Width, (int)(this.Height * 0.70f));
                g.DrawImage(heroImg, heroRect);

                using (LinearGradientBrush darkGrad = new LinearGradientBrush(
                    this.ClientRectangle,
                    Color.FromArgb((int)(160 * introAlpha), 8, 11, 16),
                    Color.FromArgb((int)(250 * introAlpha), 7, 9, 14),
                    LinearGradientMode.Vertical))
                {
                    g.FillRectangle(darkGrad, this.ClientRectangle);
                }
            }
            else
            {
                using (LinearGradientBrush bgBrush = new LinearGradientBrush(
                    this.ClientRectangle,
                    Color.FromArgb(14, 18, 26),
                    Color.FromArgb(8, 10, 15),
                    LinearGradientMode.Vertical))
                {
                    g.FillRectangle(bgBrush, this.ClientRectangle);
                }
            }'''

new_hero_paint = '''            GameItem curGame = GetCurrentSelectedGame();
            string curHeroPath = (curGame != null) ? curGame.HeroPath : null;
            if (curHeroPath != lastHeroPathLoaded)
            {
                if (curHeroImg != null)
                {
                    if (prevHeroImg != null) prevHeroImg.Dispose();
                    prevHeroImg = curHeroImg;
                    curHeroImg = null;
                }
                if (!string.IsNullOrEmpty(curHeroPath) && File.Exists(curHeroPath))
                {
                    try
                    {
                        using (var fs = new FileStream(curHeroPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
                            curHeroImg = Image.FromStream(fs);
                    }
                    catch { }
                }
                heroFadeAlpha = (prevHeroImg != null) ? 0f : 1f;
                lastHeroPathLoaded = curHeroPath;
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

            // Floating Ambient Particles (Steam Deck / Console dynamic dust)
            for (int pi = 0; pi < particles.Count; pi++)
            {
                var pt = particles[pi];
                int pAlpha = (int)(pt.Alpha * 255 * introAlpha);
                if (pAlpha > 255) pAlpha = 255;
                if (pAlpha < 0) pAlpha = 0;
                using (SolidBrush pb = new SolidBrush(Color.FromArgb(pAlpha, 147, 197, 253)))
                    g.FillEllipse(pb, pt.X, pt.Y, pt.Size, pt.Size);
            }'''

if old_hero_paint in text:
    text = text.replace(old_hero_paint, new_hero_paint)
    print("Replaced OnPaint hero background rendering with smooth crossfade and particles!")

# 4. Enhance DrawRecentCarousel with Title drop shadow, platform tag, and glowing [ A ] JOGAR button
old_carousel_text = '''            GameItem focusedItem = GetCurrentSelectedGame();
            if (focusedItem != null)
            {
                int textY = startY + (int)(CardH * 1.15f) + 4;
                int focusedCardCenterX = LeftMargin + (int)animatedScrollX + selectedRecentIndex * cardStep + CardW / 2;
                int textCenterX = Math.Max(260, Math.Min(this.Width - 260, focusedCardCenterX));

                using (Font tf = new Font("Segoe UI", 13.5f, FontStyle.Bold))
                using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                    g.DrawString(focusedItem.Title, tf, Brushes.White, new RectangleF(textCenterX - 350, textY, 700, 24), sf);

                string playInfo = !string.IsNullOrEmpty(focusedItem.PlayTimeDisplay)
                    ? focusedItem.PlayTimeDisplay
                    : (focusedItem.PlayCount > 0 ? string.Format("TEMPO DE JOGO: {0} MIN", focusedItem.PlayCount * 15) : "PRONTO PARA JOGAR");
                using (Font pf = new Font("Segoe UI", 8.5f, FontStyle.Bold))
                using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center })
                    g.DrawString("⏳ " + playInfo, pf, Brushes.LightSteelBlue, new RectangleF(textCenterX - 350, textY + 24, 700, 18), sf);
            }'''

new_carousel_text = '''            GameItem focusedItem = GetCurrentSelectedGame();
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
            }'''

if old_carousel_text in text:
    text = text.replace(old_carousel_text, new_carousel_text)
    print("Enhanced DrawRecentCarousel game spotlight title & status!")

# 5. Enhance DrawRecentCard with ambient glow, smooth selection frame and badges
old_card_code = '''        private void DrawRecentCard(Graphics g, Rectangle r, GameItem item, bool isSelected, bool isFocus, bool isHovered, float normDist)
        {
            int radius = isSelected ? 12 : 9;
            using (GraphicsPath cardPath = GraphicsUtils.CreateRoundedRectangle(r, radius))
            {
                GraphicsUtils.DrawShadow(g, r, radius, isSelected ? 120 : 50);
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

                    Rectangle tagR = new Rectangle(r.X + 12, r.Bottom - 38, r.Width - 24, 22);
                    using (SolidBrush tb = new SolidBrush(Color.FromArgb(180, 0, 0, 0)))
                        g.FillRectangle(tb, tagR);
                    using (Font tf = new Font("Segoe UI", 7.5f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString(item.Badge, tf, Brushes.LightCyan, tagR, sf);
                }

                if (item.Featured)
                {
                    Rectangle badgeR = new Rectangle(r.X + 6, r.Y + 6, 46, 17);
                    using (SolidBrush bb = new SolidBrush(Color.FromArgb(210, 14, 165, 233)))
                        g.FillRectangle(bb, badgeR);
                    using (Font bf = new Font("Segoe UI", 6.5f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString("NOVO", bf, Brushes.White, badgeR, sf);
                }

                if (isSelected)
                {
                    Rectangle padRect = new Rectangle(r.Right - 34, r.Bottom - 30, 26, 22);
                    using (SolidBrush pb = new SolidBrush(Color.FromArgb(220, 12, 16, 22)))
                        g.FillRectangle(pb, padRect);
                    using (Pen pp = new Pen(Color.FromArgb(90, 255, 255, 255), 1f))
                        g.DrawRectangle(pp, padRect);
                    using (Font cf = new Font("Segoe UI Emoji", 10.5f))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString("🎮", cf, Brushes.White, padRect, sf);
                }

                g.ResetClip();

                if (isFocus)
                {
                    using (Pen focusPen = new Pen(Color.FromArgb(56, 189, 248), 3.5f))
                        g.DrawPath(focusPen, cardPath);
                }
                else if (isSelected)
                {
                    using (Pen selectPen = new Pen(Color.White, 3f))
                        g.DrawPath(selectPen, cardPath);
                }
                else
                {
                    int dimAlpha = (int)(50 + normDist * 60);
                    using (SolidBrush dim = new SolidBrush(Color.FromArgb(dimAlpha, 0, 0, 0)))
                        g.FillPath(dim, cardPath);

                    using (Pen borderPen = new Pen(Color.FromArgb(30, 255, 255, 255), 1f))
                        g.DrawPath(borderPen, cardPath);
                }
            }
        }'''

new_card_code = '''        private void DrawRecentCard(Graphics g, Rectangle r, GameItem item, bool isSelected, bool isFocus, bool isHovered, float normDist)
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
                Rectangle padRect = new Rectangle(r.Right - 34, r.Bottom - 26, 28, 20);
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
        }'''

if old_card_code in text:
    text = text.replace(old_card_code, new_card_code)
    print("Enhanced DrawRecentCard with console multi-layer glow and neon border!")

# 6. Enhance DrawFilterPills with animated sliding capsule indicator, console bumpers [ LB ] / [ RB ], and tab counts
old_pills_code = '''        private void DrawFilterPills(Graphics g)
        {
            int focusedCardH = (int)(CardH * 1.15f);
            int pillY = 104 + focusedCardH + 48;
            int pillStartX = LeftMargin;

            using (Font pillFont = new Font("Segoe UI", 9f, FontStyle.Bold))
            {
                for (int i = 0; i < activeTabs.Count; i++)
                {
                    SizeF sz = g.MeasureString(activeTabs[i], pillFont);
                    int pw = (int)sz.Width + 28;
                    Rectangle pr = new Rectangle(pillStartX, pillY, pw, 34);

                    bool isSelected = (i == selectedPillIndex);
                    bool isFocused = (isSelected && currentFocusLevel == 1);
                    bool isHovered = (i == hoveredPillIndex);

                    Color bg = isSelected ? Color.FromArgb(42, 52, 72) : (isHovered ? Color.FromArgb(28, 36, 50) : Color.FromArgb(16, 22, 32));
                    Color fg = isSelected ? Color.White : (isHovered ? Color.White : Color.FromArgb(148, 163, 184));

                    using (GraphicsPath pp = GraphicsUtils.CreateRoundedRectangle(pr, 17))
                    {
                        using (SolidBrush pb = new SolidBrush(bg))
                            g.FillPath(pb, pp);

                        if (isFocused)
                        {
                            using (Pen p = new Pen(Color.FromArgb(56, 189, 248), 2.5f))
                                g.DrawPath(p, pp);
                        }
                        else if (isSelected)
                        {
                            using (Pen p = new Pen(Color.FromArgb(129, 140, 248), 1.5f))
                                g.DrawPath(p, pp);
                        }
                        else
                        {
                            using (Pen p = new Pen(Color.FromArgb(25, 255, 255, 255), 1f))
                                g.DrawPath(p, pp);
                        }

                        using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        using (SolidBrush fb = new SolidBrush(fg))
                            g.DrawString(activeTabs[i], pillFont, fb, pr, sf);
                    }

                    pillStartX += pw + 12;
                }
            }

            Rectangle cfgRect = new Rectangle(this.Width - 170, pillY, 130, 34);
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
        }'''

new_pills_code = '''        private string GetTabDisplayLabel(string tab)
        {
            if (tab == "NOVIDADES") return string.Format("NOVIDADES ({0})", recentItems.Count);
            if (tab == "PROGRAMAS") return string.Format("PROGRAMAS ({0})", taskbarApps.Count);
            if (tab == "RECOMENDADOS") return string.Format("RECOMENDADOS ({0})", recommendedItems.Count);
            if (tab == "EMULADORES") return string.Format("EMULADORES ({0})", emulatorCards.Count);
            if (tab == "RECOMP NATIVA") return string.Format("RECOMP NATIVA ({0})", recompCards.Count);
            return tab;
        }

        private void DrawFilterPills(Graphics g)
        {
            int focusedCardH = (int)(CardH * 1.15f);
            int pillY = 104 + focusedCardH + 54;
            int pillStartX = LeftMargin;

            // Draw LB console bumper prompt
            using (Font bmpFont = new Font("Segoe UI", 7.5f, FontStyle.Bold))
            {
                Rectangle lbRect = new Rectangle(pillStartX, pillY + 6, 28, 22);
                using (GraphicsPath lbp = GraphicsUtils.CreateRoundedRectangle(lbRect, 5))
                {
                    using (SolidBrush lbb = new SolidBrush(Color.FromArgb(25, 34, 48))) g.FillPath(lbb, lbp);
                    using (Pen lbPen = new Pen(Color.FromArgb(60, 255, 255, 255), 1f)) g.DrawPath(lbPen, lbp);
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                        g.DrawString("LB", bmpFont, Brushes.LightSlateGray, lbRect, sf);
                }
            }
            pillStartX += 36;

            using (Font pillFont = new Font("Segoe UI", 9f, FontStyle.Bold))
            {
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
        }'''

if old_pills_code in text:
    text = text.replace(old_pills_code, new_pills_code)
    print("Enhanced DrawFilterPills with animated sliding capsule and console LB/RB bumpers!")

# 7. Update pillY and shelfY spacing across OnMouseMove, OnMouseDown, and DrawActiveTabContent
# Changing 104 + focusedCardH + 48 to 104 + focusedCardH + 54 so it aligns perfectly
text = text.replace("int pillY = 104 + focusedCardH + 48;", "int pillY = 104 + focusedCardH + 54;")
print("Updated pillY spacing!")

# 8. Add click handler for glowing play button and nav tick on pill click
old_mouse_down = '''            if (hoveredPillIndex >= 0 && hoveredPillIndex < activeTabs.Count)
            {
                currentFocusLevel = 1;
                selectedPillIndex = hoveredPillIndex;
                selectedBottomCardIndex = 0;
                Invalidate();
                return;
            }'''

new_mouse_down = '''            if (hoveredPillIndex >= 0 && hoveredPillIndex < activeTabs.Count)
            {
                currentFocusLevel = 1;
                selectedPillIndex = hoveredPillIndex;
                selectedBottomCardIndex = 0;
                SoundFX.PlayNavTick();
                Invalidate();
                return;
            }'''

if old_mouse_down in text:
    text = text.replace(old_mouse_down, new_mouse_down)
    print("Added SoundFX.PlayNavTick to pill mouse click!")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Saved build_hub.py successfully!")
