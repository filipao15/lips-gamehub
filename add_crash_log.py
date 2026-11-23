with open(r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py', 'r', encoding='utf-8') as f:
    text = f.read()

old_prog = """    #region Program Entry Point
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

new_prog = """    #region Program Entry Point
    static class Program
    {
        [STAThread]
        static void Main()
        {
            string crashLog = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "crash_report.txt");
            Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
            Application.ThreadException += delegate(object s, System.Threading.ThreadExceptionEventArgs args)
            {
                File.WriteAllText(crashLog, "THREAD EXCEPTION:\\n" + args.Exception.ToString());
            };
            AppDomain.CurrentDomain.UnhandledException += delegate(object s, UnhandledExceptionEventArgs args)
            {
                File.WriteAllText(crashLog, "DOMAIN EXCEPTION:\\n" + args.ExceptionObject.ToString());
            };

            try
            {
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.Run(new MainForm());
            }
            catch (Exception ex)
            {
                File.WriteAllText(crashLog, "MAIN CATCH:\\n" + ex.ToString());
            }
        }
    }
    #endregion"""

text = text.replace(old_prog, new_prog)
with open(r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("Added robust crash logger to build_hub.py!")
