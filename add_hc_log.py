cs_file = r'C:\Users\Filipe\.gemini\antigravity\scratch\game-organizer\LipsGamehub.cs'
with open(cs_file, 'r', encoding='utf-8') as f:
    text = f.read()

target = """        public SteamBigPictureHomeCanvas(Func<GameItem, Image> imgProvider)
        {
            this.imageProvider = imgProvider;"""

replacement = """        public SteamBigPictureHomeCanvas(Func<GameItem, Image> imgProvider)
        {
            string logPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "gamehub_log.txt");
            File.AppendAllText(logPath, "HomeCanvas: start\\n");
            this.imageProvider = imgProvider;"""

text = text.replace(target, replacement)

target2 = """            emulatorCards = LibraryScanner.GetEmulatorHubs();
            recompCards = LibraryScanner.ScanNativeRecomps();
            newsBanners = LibraryScanner.GetNewsBanners();

            main240Timer = new Timer { Interval = 4 };
            main240Timer.Tick += On240FpsTick;
            main240Timer.Start();
        }"""

replacement2 = """            File.AppendAllText(logPath, "HomeCanvas: before GetEmulatorHubs\\n");
            emulatorCards = LibraryScanner.GetEmulatorHubs();
            File.AppendAllText(logPath, "HomeCanvas: before ScanNativeRecomps\\n");
            recompCards = LibraryScanner.ScanNativeRecomps();
            File.AppendAllText(logPath, "HomeCanvas: before GetNewsBanners\\n");
            newsBanners = LibraryScanner.GetNewsBanners();
            File.AppendAllText(logPath, "HomeCanvas: before timer\\n");

            main240Timer = new Timer { Interval = 4 };
            main240Timer.Tick += On240FpsTick;
            main240Timer.Start();
            File.AppendAllText(logPath, "HomeCanvas: end\\n");
        }"""

text = text.replace(target2, replacement2)

with open(cs_file, 'w', encoding='utf-8') as f:
    f.write(text)
print("Added HomeCanvas logging!")
