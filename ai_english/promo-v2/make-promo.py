from pathlib import Path
import sys
sys.path.insert(0, "/private/tmp/english-promo-python")
import qrcode
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
URL = "https://lifeyoume.icu/ai-english/#guided"
FONT = "/System/Library/AssetsV2/com_apple_MobileAsset_Font8/86ba2c91f017a3749571a82f2c6d890ac7ffb2fb.asset/AssetData/PingFang.ttc"
def font(size):
    return ImageFont.truetype(FONT, size, index=0)

cards = [
    ("01-真实首页", "01-从真实场景开始.png", "做了个小工具，", "陪你练生活英语。",
     "点咖啡、问路、住酒店。选一课，就能开始练。"),
    ("02-真实跟读页", "02-听一句跟读一句.png", "听一句，", "自己跟着读一句。",
     "英文、中文、发音提示都在。想再听一遍，点一下。"),
    ("03-真实自测页", "03-试着自己说出来.png", "遮住英文，", "试着自己说出来。",
     "先看中文回忆，再翻答案；还不熟，就再练一次。"),
]
qr = qrcode.make(URL).convert("RGB")
for source, filename, heading1, heading2, subtitle in cards:
    canvas = Image.new("RGB", (1200, 1600), "#F4F6F8")
    draw = ImageDraw.Draw(canvas)
    draw.text((52, 36), "英语练习 · 网站实拍", font=font(24), fill="#58636E")
    draw.text((48, 88), heading1, font=font(60), fill="#20272D")
    draw.text((48, 166), heading2, font=font(60), fill="#20272D")
    draw.text((52, 254), subtitle, font=font(28), fill="#58636E")
    screenshot = Image.open(BASE / "screenshots" / f"{source}.png").convert("RGB")
    # Fit the whole captured UI; no clipping, content replacement, or stretching.
    screenshot.thumbnail((1096, 1020), Image.Resampling.LANCZOS)
    x = (1200 - screenshot.width) // 2
    y = 336
    draw.rectangle((x-1,y-1,x+screenshot.width,y+screenshot.height), outline="#DDE2E6", width=1)
    canvas.paste(screenshot, (x, y))
    draw.line((52, 1390, 1148, 1390), fill="#DDE2E6", width=2)
    draw.text((52, 1414), "长按识别二维码，打开试试", font=font(30), fill="#2458A6")
    draw.text((52, 1474), "lifeyoume.icu/ai-english/", font=font(32), fill="#20272D")
    draw.text((52, 1530), "无需下载 App，无需登录", font=font(24), fill="#58636E")
    canvas.paste(qr.resize((160,160), Image.Resampling.NEAREST), (988, 1414))
    canvas.save(BASE / filename)

montage = Image.new("RGB", (1200, 534), "white")
for index, (_, filename, *_) in enumerate(cards):
    im = Image.open(BASE / filename)
    im.thumbnail((400, 534), Image.Resampling.LANCZOS)
    montage.paste(im, (index * 400, 0))
montage.save(BASE / "三张整体预览.jpg", quality=95)
print("Created 3 complete 1200×1600 promotional images and contact sheet.")
