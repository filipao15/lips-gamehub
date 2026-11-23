cs_file = r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\LipsGamehub.cs'
with open(cs_file, 'r', encoding='utf-8') as f:
    text = f.read()

target = """        public MainForm()
        {
            this.Text = "Lip's Gamehub";"""

replacement = """        public MainForm()
        {
            string logPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "gamehub_log.txt");
            File.AppendAllText(logPath, "MainForm ctor start\\n");
            try
            {
                this.Text = "Lip's Gamehub";"""

text = text.replace(target, replacement)

target2 = """            SoundFX.Init();
            BuildViews();
        }"""

replacement2 = """            File.AppendAllText(logPath, "MainForm ctor: before SoundFX\\n");
            SoundFX.Init();
            File.AppendAllText(logPath, "MainForm ctor: before BuildViews\\n");
            BuildViews();
            File.AppendAllText(logPath, "MainForm ctor: end\\n");
            }
            catch (Exception ex)
            {
                File.AppendAllText(logPath, "MainForm ctor CRASH:\\n" + ex.ToString() + "\\n");
            }
        }"""

text = text.replace(target2, replacement2)

with open(cs_file, 'w', encoding='utf-8') as f:
    f.write(text)
print("Added ctor logging!")
