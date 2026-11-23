cs_file = r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\LipsGamehub.cs'
with open(cs_file, 'r', encoding='utf-8') as f:
    text = f.read()

target = """            try
            {
                this.Text = "Lip's Gamehub";
            this.Size = new Size(1600, 960);
            this.MinimumSize = new Size(1100, 700);
            this.StartPosition = FormStartPosition.CenterScreen;
            this.BackColor = Color.FromArgb(8, 11, 16);
            this.ForeColor = Color.White;
            this.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);
            this.KeyPreview = true;
            this.DoubleBuffered = true;

            this.FormBorderStyle = FormBorderStyle.None;
            this.WindowState = FormWindowState.Maximized;

            try { this.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

            File.AppendAllText(logPath, "MainForm ctor: before SoundFX\\n");"""

replacement = """            try
            {
                File.AppendAllText(logPath, "a1\\n");
                this.Text = "Lip's Gamehub";
                File.AppendAllText(logPath, "a2\\n");
                this.Size = new Size(1600, 960);
                File.AppendAllText(logPath, "a3\\n");
                this.MinimumSize = new Size(1100, 700);
                File.AppendAllText(logPath, "a4\\n");
                this.StartPosition = FormStartPosition.CenterScreen;
                File.AppendAllText(logPath, "a5\\n");
                this.BackColor = Color.FromArgb(8, 11, 16);
                File.AppendAllText(logPath, "a6\\n");
                this.ForeColor = Color.White;
                File.AppendAllText(logPath, "a7\\n");
                this.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);
                File.AppendAllText(logPath, "a8\\n");
                this.KeyPreview = true;
                File.AppendAllText(logPath, "a9\\n");
                this.DoubleBuffered = true;
                File.AppendAllText(logPath, "a10\\n");
                this.FormBorderStyle = FormBorderStyle.None;
                File.AppendAllText(logPath, "a11\\n");
                this.WindowState = FormWindowState.Maximized;
                File.AppendAllText(logPath, "a12\\n");
                try { this.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
                File.AppendAllText(logPath, "a13\\n");

            File.AppendAllText(logPath, "MainForm ctor: before SoundFX\\n");"""

if target in text:
    text = text.replace(target, replacement)
    with open(cs_file, 'w', encoding='utf-8') as f:
        f.write(text)
    print("Replaced successfully!")
else:
    print("Target not found!")
