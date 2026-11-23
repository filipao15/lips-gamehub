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
            Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
            AppDomain.CurrentDomain.UnhandledException += delegate(object sender, UnhandledExceptionEventArgs args)
            {
                File.AppendAllText(logPath, "Domain crash:\\n" + (args.ExceptionObject != null ? args.ExceptionObject.ToString() : "null") + "\\n");
            };
            Application.ThreadException += delegate(object sender, System.Threading.ThreadExceptionEventArgs args)
            {
                File.AppendAllText(logPath, "Thread crash:\\n" + (args.Exception != null ? args.Exception.ToString() : "null") + "\\n");
            };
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
                File.AppendAllText(logPath, "Main Catch Crash:\\n" + ex.ToString() + "\\n");
            }
        }
    }
    #endregion
}
"""

text = text[:prog_idx] + correct_program
with open(cs_file, 'w', encoding='utf-8') as f:
    f.write(text)
print("Updated Program with detailed logging!")
