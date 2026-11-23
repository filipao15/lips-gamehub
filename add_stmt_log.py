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

                try { this.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }"""

replacement = """            try
            {
                File.AppendAllText(logPath, "L1: Text\\n");
                this.Text = "Lip's Gamehub";
                File.AppendAllText(logPath, "L2: Size\\n");
                this.Size = new Size(1600, 960);
                File.AppendAllText(logPath, "L3: MinSize\\n");
                this.MinimumSize = new Size(1100, 700);
                File.AppendAllText(logPath, "L4: StartPosition\\n");
                this.StartPosition = FormStartPosition.CenterScreen;
                File.AppendAllText(logPath, "L5: BackColor\\n");
                this.BackColor = Color.FromArgb(8, 11, 16);
                File.AppendAllText(logPath, "L6: ForeColor\\n");
                this.ForeColor = Color.White;
                File.AppendAllText(logPath, "L7: Font\\n");
                this.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);
                File.AppendAllText(logPath, "L8: KeyPreview\\n");
                this.KeyPreview = true;
                File.AppendAllText(logPath, "L9: DoubleBuffered\\n");
                this.DoubleBuffered = true;
                File.AppendAllText(logPath, "L10: FormBorderStyle\\n");
                this.FormBorderStyle = FormBorderStyle.None;
                File.AppendAllText(logPath, "L11: WindowState\\n");
                this.WindowState = FormWindowState.Maximized;
                File.AppendAllText(logPath, "L12: Icon\\n");"""

text = text.replace(target, replacement)

with open(cs_file, 'w', encoding='utf-8') as f:
    f.write(text)
print("Added statement logging!")
