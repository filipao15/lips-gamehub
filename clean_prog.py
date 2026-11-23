cs_file = r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\LipsGamehub.cs'
with open(cs_file, 'r', encoding='utf-8') as f:
    text = f.read()

prog_idx = text.find('#region Program Entry Point')
correct_program = """    #region Program Entry Point
    static class Program
    {
        [STAThread]
        static void Main()
        {
            string logPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "gamehub_log.txt");
            try
            {
                File.WriteAllText(logPath, "Step 1: Main started\\n");
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                File.AppendAllText(logPath, "Step 2: Creating MainForm\\n");
                MainForm form = new MainForm();
                File.AppendAllText(logPath, "Step 3: Running Application\\n");
                Application.Run(form);
                File.AppendAllText(logPath, "Step 4: Exited normally\\n");
            }
            catch (Exception ex)
            {
                File.AppendAllText(logPath, "Crash:\\n" + ex.ToString() + "\\n");
            }
        }
    }
    #endregion
}
"""

text = text[:prog_idx] + correct_program
with open(cs_file, 'w', encoding='utf-8') as f:
    f.write(text)
print("Cleaned Program block successfully!")
