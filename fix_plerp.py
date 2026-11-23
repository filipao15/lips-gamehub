path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

text = text.replace("float pLerp = 1f - (float)Math.Exp(-18.0 * dt);", "float pLerp = 0.16f;")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Fixed pLerp in build_hub.py!")
