script_path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(script_path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Add using System.Text.RegularExpressions;
if "using System.Text.RegularExpressions;" not in text:
    text = text.replace("using System.Text;", "using System.Text;\nusing System.Text.RegularExpressions;")
    print("Added using System.Text.RegularExpressions;")

# 2. Fix PlayTime = playTimeStr -> PlayTimeDisplay = playTimeStr
text = text.replace("PlayTime = playTimeStr,\n", "")
text = text.replace('PlayTime = "TEMPO DE JOGO: 16 MIN",\n', "")

with open(script_path, "w", encoding="utf-8") as f:
    f.write(text)

print("Fixed build_hub.py!")
