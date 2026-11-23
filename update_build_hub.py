with open(r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py', 'r', encoding='utf-8') as f:
    text = f.read()

# In part4, check MainForm constructor:
old_mf = """        public MainForm()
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

            SoundFX.Init();
            BuildViews();
        }"""

new_mf = """        public MainForm()
        {
            this.Text = "Lip's Gamehub";
            this.Size = new Size(1600, 960);
            this.MinimumSize = new Size(1100, 700);
            this.StartPosition = FormStartPosition.CenterScreen;
            this.BackColor = Color.FromArgb(8, 11, 16);
            this.ForeColor = Color.White;
            this.KeyPreview = true;
            this.DoubleBuffered = true;

            this.FormBorderStyle = FormBorderStyle.None;
            this.WindowState = FormWindowState.Maximized;

            SoundFX.Init();
            BuildViews();
        }"""

text = text.replace(old_mf, new_mf)

old_prog = """    #region Program Entry Point
    static class Program
    {
        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new MainForm());
        }
    }
    #endregion"""

new_prog = """    #region Program Entry Point
    static class Program
    {
        [STAThread]
        static void Main()
        {
            try
            {
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.Run(new MainForm());
            }
            catch (Exception ex)
            {
                MessageBox.Show("Erro ao inicializar o Lip's Gamehub:\\n\\n" + ex.ToString(), "Lip's Gamehub", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }
    }
    #endregion"""

text = text.replace(old_prog, new_prog)

with open(r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("Updated build_hub.py with clean constructor and Program.Main!")
