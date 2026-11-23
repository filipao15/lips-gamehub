using System;
using System.IO;
using System.Net.Sockets;
using System.Diagnostics;
using System.Threading;
using System.Windows.Forms;

namespace NexusHub
{
    static class Program
    {
        static bool IsPortOpen(string host, int port)
        {
            try
            {
                using (var client = new TcpClient())
                {
                    var result = client.BeginConnect(host, port, null, null);
                    var success = result.AsyncWaitHandle.WaitOne(TimeSpan.FromMilliseconds(250));
                    if (!success) return false;
                    client.EndConnect(result);
                    return true;
                }
            }
            catch
            {
                return false;
            }
        }

        static void OpenAppWindow(string url)
        {
            string[] browsers = new string[]
            {
                @"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                @"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                @"C:\Program Files\Google\Chrome\Application\chrome.exe"
            };

            foreach (string b in browsers)
            {
                if (File.Exists(b))
                {
                    Process.Start(new ProcessStartInfo
                    {
                        FileName = b,
                        Arguments = "--app=" + url + " --window-size=1440,900 --disable-extensions",
                        UseShellExecute = false
                    });
                    return;
                }
            }

            Process.Start(new ProcessStartInfo
            {
                FileName = url,
                UseShellExecute = true
            });
        }

        [STAThread]
        static void Main()
        {
            string defaultDir = @"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer";
            string exeDir = AppDomain.CurrentDomain.BaseDirectory;
            string appPy = Path.Combine(exeDir, "app.py");
            string workDir = exeDir;

            if (!File.Exists(appPy))
            {
                appPy = Path.Combine(defaultDir, "app.py");
                workDir = defaultDir;
            }

            if (!File.Exists(appPy))
            {
                MessageBox.Show("Arquivo app.py não encontrado em:\n" + appPy, "Nexus Hub", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return;
            }

            string url = "http://127.0.0.1:8765";

            if (IsPortOpen("127.0.0.1", 8765))
            {
                OpenAppWindow(url);
                return;
            }

            // Start backend silently and let app.py open the window
            ProcessStartInfo psi = new ProcessStartInfo
            {
                FileName = "python.exe",
                Arguments = "\"" + appPy + "\"",
                WorkingDirectory = workDir,
                CreateNoWindow = true,
                UseShellExecute = false,
                WindowStyle = ProcessWindowStyle.Hidden
            };

            try
            {
                Process.Start(psi);
            }
            catch (Exception ex)
            {
                MessageBox.Show("Erro ao iniciar o Python:\n" + ex.Message, "Nexus Hub", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }
    }
}
