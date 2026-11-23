import os

cs_file = r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\LipsGamehub.cs'
with open(cs_file, 'r', encoding='utf-8') as f:
    text = f.read()

# Let's inspect where Main is and add step logging:
idx = text.find('static void Main()')
print('Found Main at', idx)
new_main_block = """        static void Main()
        {
            string logPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "gamehub_log.txt");
            File.WriteAllText(logPath, "Step 1: Main started\\n");
            try
            {
                File.AppendAllText(logPath, "Step 2: EnableVisualStyles\\n");
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                File.AppendAllText(logPath, "Step 3: Creating MainForm\\n");
                MainForm form = new MainForm();
                File.AppendAllText(logPath, "Step 4: Running Application\\n");
                Application.Run(form);
                File.AppendAllText(logPath, "Step 5: Exited normally\\n");
            }
            catch (Exception ex)
            {
                File.AppendAllText(logPath, "Crash:\\n" + ex.ToString() + "\\n");
            }
        }"""

main_start = text.find('static void Main()')
main_end = text.find('}', text.find('Application.Run', main_start)) + 1
# Replace Main method
old_code = text[main_start:main_end]
text = text[:main_start] + new_main_block + text[main_end:]

with open(cs_file, 'w', encoding='utf-8') as f:
    f.write(text)
print("Replaced Main method successfully!")
