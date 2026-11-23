path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

old_launch = '''            Timer launchDelay = new Timer { Interval = 600 };
            launchDelay.Tick += delegate
            {
                launchDelay.Stop();
                launchDelay.Dispose();
                if (onComplete != null) onComplete();
                launchingItem = null;
                this.Invalidate();
            };
            launchDelay.Start();'''

new_launch = '''            System.Threading.ThreadPool.QueueUserWorkItem(delegate
            {
                System.Threading.Thread.Sleep(450);
                if (!this.IsDisposed && this.IsHandleCreated)
                {
                    try
                    {
                        this.BeginInvoke((Action)delegate
                        {
                            if (onComplete != null) onComplete();
                            launchingItem = null;
                            this.Invalidate();
                        });
                    }
                    catch { }
                }
            });'''

if old_launch in text:
    text = text.replace(old_launch, new_launch)
    print("Replaced WM_TIMER in TriggerLaunchAnimation with reliable ThreadPool + BeginInvoke!")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
