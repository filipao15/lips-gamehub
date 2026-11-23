path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# Replace any hardcoded hdrRect / hdrBox coordinates with GetHdrButtonRect()
# 1. Add GetHdrButtonRect() helper in SteamBigPictureHomeCanvas
helper = '''        private Rectangle GetHdrButtonRect()
        {
            return new Rectangle(this.Width - 365, 12, 82, 30);
        }
'''

if "private Rectangle GetHdrButtonRect()" not in text:
    marker = "public void ShowToast("
    text = text.replace(marker, helper + "\n        " + marker)
    print("Added GetHdrButtonRect helper!")

# 2. In DrawExactTopBar, use GetHdrButtonRect()
old_draw = "Rectangle hdrRect = new Rectangle(this.Width - 235, 11, 80, 32);"
new_draw = "Rectangle hdrRect = GetHdrButtonRect();"
text = text.replace(old_draw, new_draw)

# 3. In OnMouseDown, use GetHdrButtonRect()
old_down = "Rectangle hdrBox = new Rectangle(this.Width - 235, 11, 80, 32);"
new_down = "Rectangle hdrBox = GetHdrButtonRect();"
text = text.replace(old_down, new_down)

# 4. In OnMouseMove, use GetHdrButtonRect()
old_move = "isHoverHdr = new Rectangle(this.Width - 235, 11, 80, 32).Contains(p);"
new_move = "isHoverHdr = GetHdrButtonRect().Contains(p);"
text = text.replace(old_move, new_move)

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Updated build_hub.py with GetHdrButtonRect!")
