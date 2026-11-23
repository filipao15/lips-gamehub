import re

path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Add DrawImageAspectFill to GraphicsUtils
aspect_fill_method = '''        public static void DrawImageAspectFill(Graphics g, Image img, Rectangle dest)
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
'''

marker = "public static class GraphicsUtils\n    {"
if marker in text:
    text = text.replace(marker, marker + "\n" + aspect_fill_method)
    print("Added DrawImageAspectFill to GraphicsUtils in build_hub.py")

# 2. Replace g.DrawImage(img, gr); in Search view
text = text.replace("g.DrawImage(img, gr);", "GraphicsUtils.DrawImageAspectFill(g, img, gr);")

# 3. Replace g.DrawImage(img, r); in DrawRecentCard
text = text.replace("g.DrawImage(img, r);", "GraphicsUtils.DrawImageAspectFill(g, img, r);")

# 4. Fix DrawRecommendedShelf dimensions so cards aren't squashed horizontally
old_shelf = """            int cols = Math.Min(6, recommendedGames.Count);
            if (cols == 0) return;
            int cardW = (this.Width - 80 - (cols - 1) * 16) / cols;
            int cardH = Math.Min(280, Math.Max(180, availableH - 24));"""

new_shelf = """            int cols = Math.Min(6, recommendedGames.Count);
            if (cols == 0) return;
            int cardH = Math.Min(310, Math.Max(220, availableH - 28));
            int cardW = (int)(cardH * 0.68f);
            int totalShelfW = cols * cardW + (cols - 1) * 16;
            int shelfStartX = Math.Max(LeftMargin, (this.Width - totalShelfW) / 2);"""

if old_shelf in text:
    text = text.replace(old_shelf, new_shelf)
    print("Updated shelf card sizing!")

old_gr = "Rectangle gr = new Rectangle(LeftMargin + i * (cardW + 16), shelfY + 24, cardW, cardH);"
new_gr = "Rectangle gr = new Rectangle(shelfStartX + i * (cardW + 16), shelfY + 24, cardW, cardH);"
if old_gr in text:
    text = text.replace(old_gr, new_gr)

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("build_hub.py patched!")
