path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Add GetTabDisplayLabel
tab_display_func = '''        private string GetTabDisplayLabel(string tab)
        {
            if (tab == "NOVIDADES") return string.Format("NOVIDADES ({0})", recentItems.Count);
            if (tab == "PROGRAMAS") return string.Format("PROGRAMAS ({0})", taskbarApps.Count);
            if (tab == "RECOMENDADOS") return string.Format("RECOMENDADOS ({0})", recommendedItems.Count);
            if (tab == "EMULADORES") return string.Format("EMULADORES ({0})", emulatorCards.Count);
            if (tab == "RECOMP NATIVA") return string.Format("RECOMP NATIVA ({0})", recompCards.Count);
            return tab;
        }
'''

if "private string GetTabDisplayLabel" not in text:
    marker_pills = "private void DrawFilterPills(Graphics g)"
    text = text.replace(marker_pills, tab_display_func + "\n        " + marker_pills)
    print("Added GetTabDisplayLabel!")

# 2. Update OnMouseMove pill hit-testing
old_mouse_pill = '''            int pillX = LeftMargin;
            using (Font pf = new Font("Segoe UI", 9f, FontStyle.Bold))
            using (Graphics g = this.CreateGraphics())
            {
                for (int i = 0; i < activeTabs.Count; i++)
                {
                    SizeF sz = g.MeasureString(activeTabs[i], pf);
                    int pw = (int)sz.Width + 28;
                    Rectangle pr = new Rectangle(pillX, pillY, pw, 34);
                    if (pr.Contains(p)) { hoveredPillIndex = i; break; }
                    pillX += pw + 12;
                }
            }'''

new_mouse_pill = '''            int pillX = LeftMargin + 36;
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
            }'''

if old_mouse_pill in text:
    text = text.replace(old_mouse_pill, new_mouse_pill)
    print("Updated OnMouseMove pill hit-testing with display labels and bumper offset!")

# 3. Replace DrawFilterPills
# Find DrawFilterPills and replace until DrawActiveTabContent
start_marker = "private void DrawFilterPills(Graphics g)"
end_marker = "private void DrawActiveTabContent(Graphics g)"
start_idx = text.find(start_marker)
end_idx = text.find(end_marker)

if start_idx != -1 and end_idx != -1:
    new_draw_pills = '''private void DrawFilterPills(Graphics g)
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
        }

        '''
    text = text[:start_idx] + new_draw_pills + text[end_idx:]
    print("Replaced DrawFilterPills successfully!")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Saved build_hub.py!")
