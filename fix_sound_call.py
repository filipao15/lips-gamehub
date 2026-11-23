path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

text = text.replace("SoundFX.PlayLaunchSound();", "SoundFX.PlayLaunchChime();")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Replaced PlayLaunchSound with PlayLaunchChime!")
