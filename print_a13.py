with open(r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\LipsGamehub.cs', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'a13' in l:
        for j in range(max(0, i - 2), min(len(lines), i + 25)):
            print(f'{j+1}: {lines[j]}', end='')
        break
