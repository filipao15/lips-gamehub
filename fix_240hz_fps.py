path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Add DwmFlush to DisplayHelper
if "DwmFlush" not in text:
    marker_dh = 'public static extern uint timeBeginPeriod(uint uMilliseconds);'
    dwm_decl = '''public static extern uint timeBeginPeriod(uint uMilliseconds);
        [DllImport("dwmapi.dll")]
        public static extern int DwmFlush();'''
    text = text.replace(marker_dh, dwm_decl)
    print("Added DwmFlush to DisplayHelper!")

# 2. Add vsyncThread and pendingFrame fields
if "pendingFrame" not in text:
    marker_timer = "private Timer main240Timer;"
    vsync_fields = '''private Timer main240Timer;
        private System.Threading.Thread vsyncThread;
        private volatile bool isDisposing = false;
        private int pendingFrame = 0;'''
    text = text.replace(marker_timer, vsync_fields)
    print("Added vsyncThread fields!")

# 3. Replace main240Timer.Start() with true DwmFlush VSync loop
old_timer_init = '''            int refreshRate = DisplayHelper.GetMonitorRefreshRate();
            DisplayHelper.timeBeginPeriod(1);
            int timerInterval = Math.Max(1, 1000 / refreshRate); // 240Hz -> 4ms
            main240Timer = new Timer { Interval = timerInterval };
            main240Timer.Tick += On240FpsTick;
            main240Timer.Start();
            fpsStopwatch.Start();'''

new_timer_init = '''            DisplayHelper.timeBeginPeriod(1);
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

if old_timer_init in text:
    text = text.replace(old_timer_init, new_timer_init)
    print("Replaced WM_TIMER with true DwmFlush VSync 240Hz loop!")

# 4. Use real Stopwatch dt in On240FpsTick for frame-rate independent 240Hz smoothness
old_tick_start = '''        private void On240FpsTick(object sender, EventArgs e)
        {
            bool needRedraw = false;'''

new_tick_start = '''        private void On240FpsTick(object sender, EventArgs e)
        {
            double dt = fpsStopwatch.Elapsed.TotalSeconds;
            fpsStopwatch.Restart();
            if (dt <= 0.0) dt = 1.0 / 240.0;
            if (dt > 0.05) dt = 0.05;
            bool needRedraw = false;'''

if old_tick_start in text:
    text = text.replace(old_tick_start, new_tick_start)
    print("Added real Stopwatch dt to On240FpsTick!")

# Update scroll lerp to use dt
old_scroll_lerp = "animatedScrollX += diff * 0.08f;"
new_scroll_lerp = "animatedScrollX += diff * (1f - (float)Math.Exp(-20.0 * dt));"
if old_scroll_lerp in text:
    text = text.replace(old_scroll_lerp, new_scroll_lerp)
    print("Updated animatedScrollX to time-accurate exponential lerp!")

# Update heroFadeAlpha to use dt
old_fade = "heroFadeAlpha += 0.08f;"
new_fade = "heroFadeAlpha += (float)(4.0 * dt);"
if old_fade in text:
    text = text.replace(old_fade, new_fade)
    print("Updated heroFadeAlpha to use dt!")

# Update pLerp to use dt
old_plerp = "float pLerp = 0.16f;"
new_plerp = "float pLerp = 1f - (float)Math.Exp(-22.0 * dt);"
if old_plerp in text:
    text = text.replace(old_plerp, new_plerp)
    print("Updated pLerp to use dt!")

# 5. Speed up GDI+ rendering in OnPaint (Bilinear instead of HighQualityBicubic)
text = text.replace("g.InterpolationMode = InterpolationMode.HighQualityBicubic;", "g.InterpolationMode = InterpolationMode.Bilinear;")
print("Switched InterpolationMode to Bilinear for 240Hz frame times!")

# 6. Fix STEAM badge width so it doesn't wrap to STEA / M
old_badge = "Rectangle padRect = new Rectangle(r.Right - 34, r.Bottom - 26, 28, 20);"
new_badge = "Rectangle padRect = new Rectangle(r.Right - 46, r.Bottom - 26, 40, 20);"
if old_badge in text:
    text = text.replace(old_badge, new_badge)
    print("Fixed STEAM badge width!")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Saved build_hub.py!")
