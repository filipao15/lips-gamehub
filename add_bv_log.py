cs_file = r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\LipsGamehub.cs'
with open(cs_file, 'r', encoding='utf-8') as f:
    text = f.read()

target = """        private void BuildViews()
        {
            homeCanvas = new SteamBigPictureHomeCanvas(GetItemImage)"""

replacement = """        private void BuildViews()
        {
            string logPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "gamehub_log.txt");
            File.AppendAllText(logPath, "BuildViews: before homeCanvas\\n");
            homeCanvas = new SteamBigPictureHomeCanvas(GetItemImage)"""

text = text.replace(target, replacement)

target2 = """            this.Controls.Add(homeCanvas);
            this.Controls.Add(searchView);
        }"""

replacement2 = """            File.AppendAllText(logPath, "BuildViews: adding controls\\n");
            this.Controls.Add(homeCanvas);
            this.Controls.Add(searchView);
            File.AppendAllText(logPath, "BuildViews: controls added\\n");
        }"""

text = text.replace(target2, replacement2)

with open(cs_file, 'w', encoding='utf-8') as f:
    f.write(text)
print("Added BuildViews logging!")
