path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# In part2 (SearchAndEmulatorsView), replace OnMouseWheel
old_search_wheel = """        protected override void OnMouseWheel(MouseEventArgs e)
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
        }"""

new_search_wheel = """        protected override void OnMouseWheel(MouseEventArgs e)
        {
            base.OnMouseWheel(e);
            if (vScrollGames.Visible)
            {
                int val = vScrollGames.Value - (e.Delta / 120) * 80;
                vScrollGames.Value = Math.Max(0, Math.Min(vScrollGames.Maximum, val));
                scrollGamesY = vScrollGames.Value;
                Invalidate();
            }
        }"""

# Since part2 and part3 are strings in build_hub.py, let's replace the first occurrence (which is in SearchAndEmulatorsView)
idx_first = text.find(old_search_wheel)
if idx_first != -1:
    text = text[:idx_first] + new_search_wheel + text[idx_first + len(old_search_wheel):]
    print("Replaced SearchAndEmulatorsView OnMouseWheel!")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Updated build_hub.py successfully!")
