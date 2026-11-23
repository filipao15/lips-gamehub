path = r"C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\build_hub.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Add heroCache and PreloadAllImagesAsync to SteamBigPictureHomeCanvas
if "heroCache" not in text:
    marker_hero = "private string lastHeroPathLoaded = null;"
    hero_cache_code = '''private string lastHeroPathLoaded = null;
        private Dictionary<string, Image> heroCache = new Dictionary<string, Image>();
        private HashSet<string> heroLoading = new HashSet<string>();
        private object heroLock = new object();

        private void PreloadAllAssetsAsync()
        {
            var itemsCopy = new List<GameItem>(recentItems);
            System.Threading.ThreadPool.QueueUserWorkItem(delegate
            {
                foreach (var item in itemsCopy)
                {
                    if (isDisposing) break;
                    try
                    {
                        if (imageProvider != null) imageProvider(item);
                    }
                    catch { }

                    if (!string.IsNullOrEmpty(item.HeroPath) && File.Exists(item.HeroPath))
                    {
                        bool alreadyCached = false;
                        lock (heroLock) { alreadyCached = heroCache.ContainsKey(item.HeroPath); }
                        if (!alreadyCached)
                        {
                            try
                            {
                                using (var fs = new FileStream(item.HeroPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
                                using (var raw = Image.FromStream(fs))
                                {
                                    // Pre-create a fast 32bppPArgb bitmap for ultra-fast GDI+ blitting
                                    Bitmap fastBmp = new Bitmap(raw.Width, raw.Height, System.Drawing.Imaging.PixelFormat.Format32bppPArgb);
                                    using (Graphics g2 = Graphics.FromImage(fastBmp))
                                        g2.DrawImage(raw, 0, 0, raw.Width, raw.Height);
                                    lock (heroLock)
                                    {
                                        heroCache[item.HeroPath] = fastBmp;
                                    }
                                }
                            }
                            catch { }
                        }
                    }
                }
            });
        }'''
    text = text.replace(marker_hero, hero_cache_code)
    print("Added heroCache and PreloadAllAssetsAsync!")

# 2. Call PreloadAllAssetsAsync in SetRecentGames / constructor
if "PreloadAllAssetsAsync();" not in text:
    marker_set = "animatedScrollX = targetScrollX;"
    text = text.replace(marker_set, marker_set + "\n            PreloadAllAssetsAsync();")
    print("Hooked PreloadAllAssetsAsync!")

# 3. Replace synchronous FileStream loading in OnPaint with non-blocking heroCache lookup
old_onpaint_hero = '''            if (curHeroPath != lastHeroPathLoaded)
            {
                if (curHeroImg != null)
                {
                    if (prevHeroImg != null) prevHeroImg.Dispose();
                    prevHeroImg = curHeroImg;
                    curHeroImg = null;
                }
                if (!string.IsNullOrEmpty(curHeroPath) && File.Exists(curHeroPath))
                {
                    try
                    {
                        using (var fs = new FileStream(curHeroPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
                            curHeroImg = Image.FromStream(fs);
                    }
                    catch { }
                }
                heroFadeAlpha = (prevHeroImg != null) ? 0f : 1f;
                lastHeroPathLoaded = curHeroPath;
            }'''

new_onpaint_hero = '''            if (curHeroPath != lastHeroPathLoaded)
            {
                if (curHeroImg != null)
                {
                    prevHeroImg = curHeroImg;
                    curHeroImg = null;
                }
                if (!string.IsNullOrEmpty(curHeroPath))
                {
                    lock (heroLock)
                    {
                        heroCache.TryGetValue(curHeroPath, out curHeroImg);
                    }
                }
                heroFadeAlpha = (prevHeroImg != null) ? 0f : 1f;
                lastHeroPathLoaded = curHeroPath;
            }
            else if (curHeroImg == null && !string.IsNullOrEmpty(curHeroPath))
            {
                // Pick up once background thread finishes loading it
                lock (heroLock)
                {
                    heroCache.TryGetValue(curHeroPath, out curHeroImg);
                }
            }'''

if old_onpaint_hero in text:
    text = text.replace(old_onpaint_hero, new_onpaint_hero)
    print("Replaced synchronous OnPaint hero loading with non-blocking heroCache!")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Saved build_hub.py!")
