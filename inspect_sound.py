cs_file = r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\LipsGamehub.cs'
with open(cs_file, 'r', encoding='utf-8') as f:
    text = f.read()

# Let's inspect SoundFX.Init()
sound_idx = text.find('class SoundFX')
print(text[sound_idx:sound_idx+1500])
