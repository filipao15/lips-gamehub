cs_file = r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\LipsGamehub.cs'
with open(cs_file, 'r', encoding='utf-8') as f:
    text = f.read()

target = """                File.AppendAllText(logPath, "a12\\n");
                try { this.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
                File.AppendAllText(logPath, "a13\\n");"""

replacement = """                File.AppendAllText(logPath, "a12\\n");
                // Removed redundant this.Icon
                File.AppendAllText(logPath, "a13\\n");"""

text = text.replace(target, replacement)

with open(cs_file, 'w', encoding='utf-8') as f:
    f.write(text)
print("Removed this.Icon successfully!")
