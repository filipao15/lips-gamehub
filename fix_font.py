cs_file = r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\LipsGamehub.cs'
with open(cs_file, 'r', encoding='utf-8') as f:
    text = f.read()

target = """                File.AppendAllText(logPath, "a7\\n");
                this.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);
                File.AppendAllText(logPath, "a8\\n");"""

replacement = """                File.AppendAllText(logPath, "a7\\n");
                // this.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);
                File.AppendAllText(logPath, "a8\\n");"""

text = text.replace(target, replacement)

with open(cs_file, 'w', encoding='utf-8') as f:
    f.write(text)
print("Commented this.Font!")
