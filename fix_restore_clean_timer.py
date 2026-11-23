path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

old_vsync = '''            DisplayHelper.timeBeginPeriod(1);
            fpsStopwatch.Start();
            vsyncThread = new System.Threading.Thread(delegate()
            {
                while (!isDisposing)
                {
                    try
                    {
                        int hr = DisplayHelper.DwmFlush();
                        if (hr != 0) System.Threading.Thread.Sleep(4);
                    }
                    catch { System.Threading.Thread.Sleep(4); }

                    if (isDisposing) break;
                    if (this.IsHandleCreated && !this.IsDisposed && System.Threading.Interlocked.CompareExchange(ref pendingFrame, 1, 0) == 0)
                    {
                        try
                        {
                            this.BeginInvoke((Action)delegate
                            {
                                try { On240FpsTick(null, EventArgs.Empty); }
                                finally { System.Threading.Interlocked.Exchange(ref pendingFrame, 0); }
                            });
                        }
                        catch { System.Threading.Interlocked.Exchange(ref pendingFrame, 0); }
                    }
                }
            });
            vsyncThread.IsBackground = true;
            vsyncThread.Priority = System.Threading.ThreadPriority.AboveNormal;
            vsyncThread.Start();'''

new_timer = '''            DisplayHelper.timeBeginPeriod(1);
            fpsStopwatch.Start();
            main240Timer = new Timer { Interval = 4 };
            main240Timer.Tick += On240FpsTick;
            main240Timer.Start();'''

if old_vsync in text:
    text = text.replace(old_vsync, new_timer)
    print("Replaced vsyncThread flood with clean 4ms Timer!")
else:
    print("WARNING: old_vsync not found!")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
