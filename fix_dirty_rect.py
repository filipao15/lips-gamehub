path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Skip drawing bottom shelf and bottom bar when clip rectangle is only top carousel area
old_paint_calls = '''            DrawRecentCarousel(g);
            DrawFilterPills(g);
            DrawActiveTabContent(g);
            DrawBottomBar(g);'''

new_paint_calls = '''            DrawRecentCarousel(g);
            DrawFilterPills(g);
            if (e.ClipRectangle.Bottom > 535)
            {
                DrawActiveTabContent(g);
                DrawBottomBar(g);
            }'''

if old_paint_calls in text:
    text = text.replace(old_paint_calls, new_paint_calls)
    print("Added ClipRectangle check to skip bottom shelf during carousel scroll!")

# 2. In On240FpsTick, invalidate only top 535px when scrolling/fading
old_inv = "if (needRedraw) this.Invalidate();"
new_inv = "if (needRedraw) this.Invalidate(new Rectangle(0, 0, this.Width, 535));"
if old_inv in text:
    text = text.replace(old_inv, new_inv)
    print("Scoped On240FpsTick Invalidate to top 535px!")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Saved build_hub.py!")
