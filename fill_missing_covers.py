import os
from PIL import Image, ImageFilter

covers_dir = r"C:\Users\Filipe\AppData\Roaming\LipsGamehub\covers"

# Link alias covers
aliases = {
    "3405690": "2195250", # EA FC 26
    "3595270": "1938090", # CoD MW3
}

for target, src in aliases.items():
    src_cover = os.path.join(covers_dir, f"{src}_cover.jpg")
    src_hero = os.path.join(covers_dir, f"{src}_hero.jpg")
    tgt_cover = os.path.join(covers_dir, f"{target}_cover.jpg")
    tgt_hero = os.path.join(covers_dir, f"{target}_hero.jpg")
    if os.path.exists(src_cover) and not os.path.exists(tgt_cover):
        with open(src_cover, "rb") as f_in, open(tgt_cover, "wb") as f_out:
            f_out.write(f_in.read())
        print(f"Copied {src_cover} -> {tgt_cover}")
    if os.path.exists(src_hero) and not os.path.exists(tgt_hero):
        with open(src_hero, "rb") as f_in, open(tgt_hero, "wb") as f_out:
            f_out.write(f_in.read())

# For any hero that doesn't have a cover, generate a nice 600x900 cover from hero
for fname in os.listdir(covers_dir):
    if fname.endswith("_hero.jpg"):
        appid = fname.replace("_hero.jpg", "")
        cover_path = os.path.join(covers_dir, f"{appid}_cover.jpg")
        if not os.path.exists(cover_path):
            hero_path = os.path.join(covers_dir, fname)
            try:
                with Image.open(hero_path) as hero:
                    # Create 600x900 canvas with blurred background and centered hero
                    cw, ch = 600, 900
                    bg = hero.resize((cw, ch)).filter(ImageFilter.GaussianBlur(15))
                    # Resize hero maintaining aspect ratio to fit width
                    hw = cw
                    hh = int(hero.height * (cw / hero.width))
                    hero_fit = hero.resize((hw, hh), Image.Resampling.LANCZOS)
                    # Paste in middle
                    y = (ch - hh) // 2
                    bg.paste(hero_fit, (0, y))
                    bg.save(cover_path, "JPEG", quality=90)
                    print(f"Generated stylish vertical cover for {appid} from hero!")
            except Exception as e:
                print(f"Error for {appid}: {e}")

print("All covers processed!")
