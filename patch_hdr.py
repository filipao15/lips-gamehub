path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Add HdrToggler class
hdr_class = '''    #region HDR Display Toggler (Windows 10/11 Win+Alt+B)
    public static class HdrToggler
    {
        [DllImport("user32.dll")]
        private static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, int dwExtraInfo);

        private const byte VK_LWIN = 0x5B;
        private const byte VK_MENU = 0x12; // Alt
        private const byte VK_B = 0x42;
        private const uint KEYEVENTF_KEYUP = 0x0002;

        public static bool IsHdrActive { get; set; }

        public static void ToggleHdr()
        {
            try
            {
                // Dispara o atalho nativo do Windows 10/11 para ligar/desligar HDR (Win + Alt + B)
                keybd_event(VK_LWIN, 0, 0, 0);
                keybd_event(VK_MENU, 0, 0, 0);
                keybd_event(VK_B, 0, 0, 0);

                keybd_event(VK_B, 0, KEYEVENTF_KEYUP, 0);
                keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0);
                keybd_event(VK_LWIN, 0, KEYEVENTF_KEYUP, 0);

                IsHdrActive = !IsHdrActive;
            }
            catch { }
        }

        public static void OpenHdrSettings()
        {
            try
            {
                Process.Start(new ProcessStartInfo("ms-settings:display-advancedgraphicshdr") { UseShellExecute = true });
            }
            catch
            {
                try { Process.Start(new ProcessStartInfo("ms-settings:display") { UseShellExecute = true }); } catch { }
            }
        }
    }
    #endregion
'''

if "public static class HdrToggler" not in text:
    marker = "public static class GraphicsUtils"
    text = text.replace(marker, hdr_class + "\n    " + marker)
    print("Added HdrToggler class!")

# 2. Add toast notification fields to SteamBigPictureHomeCanvas
toast_fields = '''        private string toastMessage = null;
        private float toastAlpha = 0f;
        private bool isHoverHdr = false;
'''

if "private string toastMessage = null;" not in text:
    marker2 = "private bool isHoverConfig = false;"
    text = text.replace(marker2, marker2 + "\n" + toast_fields)
    print("Added toast fields to canvas!")

# 3. Add ShowToast method to SteamBigPictureHomeCanvas
show_toast_method = '''        public void ShowToast(string msg)
        {
            toastMessage = msg;
            toastAlpha = 1f;
            Invalidate();
        }
'''

if "public void ShowToast(" not in text:
    marker3 = "public void SetTaskbarApps("
    text = text.replace(marker3, show_toast_method + "\n        " + marker3)
    print("Added ShowToast method!")

# 4. Fade toast in On240FpsTick
tick_fade = '''            if (toastAlpha > 0f)
            {
                toastAlpha -= 0.015f;
                if (toastAlpha <= 0f) { toastAlpha = 0f; toastMessage = null; }
                needRedraw = true;
            }
'''

if "toastAlpha -= 0.015f;" not in text:
    marker4 = "if (introAlpha < 1f)"
    text = text.replace(marker4, tick_fade + "\n            " + marker4)
    print("Added toast fade in On240FpsTick!")

# 5. Draw HDR Button and Toast in DrawExactTopBar and OnPaint
draw_hdr_button = '''            // Botão HDR (Win + Alt + B)
            Rectangle hdrRect = new Rectangle(this.Width - 235, 11, 80, 32);
            using (GraphicsPath hp = GraphicsUtils.CreateRoundedRectangle(hdrRect, 7))
            {
                Color hdrBg = isHoverHdr ? Color.FromArgb(230, 245, 158, 11) : (HdrToggler.IsHdrActive ? Color.FromArgb(210, 217, 119, 6) : Color.FromArgb(170, 30, 41, 59));
                using (SolidBrush hb = new SolidBrush(hdrBg))
                    g.FillPath(hb, hp);

                using (Pen hpen = new Pen(isHoverHdr ? Color.White : (HdrToggler.IsHdrActive ? Color.Gold : Color.FromArgb(80, 255, 255, 255)), 1.2f))
                    g.DrawPath(hpen, hp);

                using (Font hf = new Font("Segoe UI", 9f, FontStyle.Bold))
                using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                {
                    string hdrTxt = HdrToggler.IsHdrActive ? "☀ HDR ON" : "☼ HDR";
                    Color txtCol = (isHoverHdr || HdrToggler.IsHdrActive) ? Color.Black : Color.White;
                    using (SolidBrush tb = new SolidBrush(txtCol))
                        g.DrawString(hdrTxt, hf, tb, hdrRect, sf);
                }
            }
'''

if "Rectangle hdrRect = new Rectangle(this.Width - 235" not in text:
    marker5 = "int winBtnX = this.Width - 40;"
    text = text.replace(marker5, draw_hdr_button + "\n            " + marker5)
    print("Added HDR button drawing in DrawExactTopBar!")

# 6. Draw Toast in OnPaint
draw_toast = '''            if (toastAlpha > 0f && !string.IsNullOrEmpty(toastMessage))
            {
                int tw = 360, th = 42;
                Rectangle tr = new Rectangle((this.Width - tw) / 2, 70, tw, th);
                using (GraphicsPath tp = GraphicsUtils.CreateRoundedRectangle(tr, 8))
                {
                    using (SolidBrush tb = new SolidBrush(Color.FromArgb((int)(230 * toastAlpha), 15, 23, 42)))
                        g.FillPath(tb, tp);
                    using (Pen tpen = new Pen(Color.FromArgb((int)(200 * toastAlpha), 245, 158, 11), 1.5f))
                        g.DrawPath(tpen, tp);
                    using (Font tf = new Font("Segoe UI", 9.5f, FontStyle.Bold))
                    using (StringFormat sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                    using (SolidBrush fb = new SolidBrush(Color.FromArgb((int)(255 * toastAlpha), 255, 255, 255)))
                        g.DrawString("☀ " + toastMessage, tf, fb, tr, sf);
                }
            }
'''

if "if (toastAlpha > 0f" not in text:
    marker6 = "DrawBottomBar(g);"
    text = text.replace(marker6, marker6 + "\n\n" + draw_toast)
    print("Added toast drawing!")

# 7. Add click handler in OnMouseDown
hdr_click = '''            Rectangle hdrBox = new Rectangle(this.Width - 235, 11, 80, 32);
            if (hdrBox.Contains(p))
            {
                if (e.Button == MouseButtons.Right)
                {
                    HdrToggler.OpenHdrSettings();
                }
                else
                {
                    HdrToggler.ToggleHdr();
                    SoundFX.PlayLaunchSound();
                    ShowToast(HdrToggler.IsHdrActive ? "HDR Ativado (Win+Alt+B)" : "HDR Desativado (Win+Alt+B)");
                }
                Invalidate();
                return;
            }
'''

if "Rectangle hdrBox = new Rectangle(this.Width - 235" not in text:
    marker7 = "if (new Rectangle(this.Width - 40, 10, 32, 32).Contains(p)) { Application.Exit(); return; }"
    text = text.replace(marker7, hdr_click + "\n            " + marker7)
    print("Added HDR click in OnMouseDown!")

# 8. Add hover detection in OnMouseMove
hdr_hover = '''            isHoverHdr = new Rectangle(this.Width - 235, 11, 80, 32).Contains(p);'''
if "isHoverHdr = new Rectangle" not in text:
    marker8 = "isHoverClose = new Rectangle(this.Width - 40, 10, 32, 32).Contains(p);"
    text = text.replace(marker8, hdr_hover + "\n            " + marker8)
    print("Added HDR hover in OnMouseMove!")

# 9. Add F8 shortcut in MainForm.OnKeyDown
f8_shortcut = '''            else if (e.KeyCode == Keys.F8 || (e.Control && e.KeyCode == Keys.H))
            {
                HdrToggler.ToggleHdr();
                SoundFX.PlayLaunchSound();
                homeCanvas.ShowToast(HdrToggler.IsHdrActive ? "HDR Ativado (Win+Alt+B)" : "HDR Desativado (Win+Alt+B)");
                homeCanvas.Invalidate();
                e.Handled = true;
            }'''

if "Keys.F8" not in text:
    marker9 = "else if (e.KeyCode == Keys.F11)"
    text = text.replace(marker9, f8_shortcut + "\n            " + marker9)
    print("Added F8 HDR shortcut to MainForm!")

# 10. Update DrawBottomBar keycaps
old_bot = 'DrawKeycapButton(g, 18, this.Height - 32, "F1", "BUSCA & EMULADORES");'
new_bot = '''DrawKeycapButton(g, 18, this.Height - 32, "F1", "BUSCA");
            DrawKeycapButton(g, 100, this.Height - 32, "F8", "HDR ON/OFF");
            DrawKeycapButton(g, 215, this.Height - 32, "F5", "ATUALIZAR");'''

if old_bot in text:
    text = text.replace(old_bot, new_bot)
    print("Updated bottom bar with F8 HDR keycap!")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("build_hub.py patched with HDR support!")
