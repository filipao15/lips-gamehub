path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Fix the inserted SoundFX.PlayNavTick inside if/else in controller handling
bad_lb = '''                if ((buttons & XboxController.LEFT_SHOULDER) != 0)
                {
                    if (selectedPillIndex > 0) selectedPillIndex--;
                    SoundFX.PlayNavTick();
                    else selectedPillIndex = activeTabs.Count - 1;'''

good_lb = '''                if ((buttons & XboxController.LEFT_SHOULDER) != 0)
                {
                    if (selectedPillIndex > 0) selectedPillIndex--;
                    else selectedPillIndex = activeTabs.Count - 1;
                    SoundFX.PlayNavTick();'''

bad_rb = '''                else if ((buttons & XboxController.RIGHT_SHOULDER) != 0)
                {
                    if (selectedPillIndex < activeTabs.Count - 1) selectedPillIndex++;
                    SoundFX.PlayNavTick();
                    else selectedPillIndex = 0;'''

good_rb = '''                else if ((buttons & XboxController.RIGHT_SHOULDER) != 0)
                {
                    if (selectedPillIndex < activeTabs.Count - 1) selectedPillIndex++;
                    else selectedPillIndex = 0;
                    SoundFX.PlayNavTick();'''

text = text.replace(bad_lb, good_lb)
text = text.replace(bad_rb, good_rb)

# 2. Fix recommendedGames in GetTabDisplayLabel
text = text.replace('recommendedItems.Count', 'recommendedGames.Count')

# 3. Fix bmpFont scope in DrawFilterPills
old_pills_bmp = '''            // Draw LB console bumper prompt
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
            {'''

new_pills_bmp = '''            using (Font bmpFont = new Font("Segoe UI", 7.5f, FontStyle.Bold))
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
                pillStartX += 36;'''

text = text.replace(old_pills_bmp, new_pills_bmp)

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Fixed build_hub.py!")
