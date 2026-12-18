from pathlib import Path
import sys
sys.path.insert(0, "/private/tmp/english-promo-python")
import qrcode
from PIL import Image, ImageDraw, ImageFont

SOURCE = Path("/Users/bytedance/Desktop/未命名文件夹 2")
OUT = Path(__file__).resolve().parent
FONT = "/System/Library/AssetsV2/com_apple_MobileAsset_Font8/86ba2c91f017a3749571a82f2c6d890ac7ffb2fb.asset/AssetData/PingFang.ttc"
URL = "https://lifeyoume.icu/ai-english/#guided"
W, H = 1400, 2600
def font(size):
    return ImageFont.truetype(FONT, size, index=0)

cards = [
    ("ChatGPT Image Nov 24, 2026, 09_50_55 PM.png", "01-生活场景英语.png",
     ["每天一个场景，", "练习生活英语。"], "点咖啡、问路、住酒店，选一个场景开始练。"),
    ("ChatGPT Image Nov 24, 2026, 09_51_15 PM.png", "02-从一杯咖啡开始.png",
     ["从一杯咖啡开始，", "练习开口说英语。"], "先看懂对话，再跟读，最后试着自己说出来。"),
    ("download.png", "03-听一句跟读一句.png",
     ["听一句，", "自己跟着读一句。"], "正常速度听示范，慢速跟读，反复练习。"),
]
qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=4)
qr.add_data(URL)
qr.make(fit=True)
qr_image = qr.make_image(fill_color="black", back_color="white").convert("RGB")
for source, output, heading, description in cards:
    canvas = Image.new("RGB", (W, H), "#F4F6F8")
    draw = ImageDraw.Draw(canvas)
    draw.text((64, 44), "英语练习", font=font(30), fill="#58636E")
    for i, text in enumerate(heading):
        draw.text((60, 108 + i * 90), text, font=font(70), fill="#20272D")
    draw.text((64, 300), description, font=font(34), fill="#58636E")
    picture = Image.open(SOURCE / source).convert("RGB")
    # Keep the complete user image, preserve aspect ratio, no content replacement.
    scale = min(1272 / picture.width, 1900 / picture.height)
    picture = picture.resize((round(picture.width * scale), round(picture.height * scale)), Image.Resampling.LANCZOS)
    x, y = (W - picture.width) // 2, 390
    canvas.paste(picture, (x, y))
    draw.rectangle((x-1, y-1, x+picture.width, y+picture.height), outline="#DDE2E6", width=1)
    draw.line((64, 2350, W-64, 2350), fill="#DDE2E6", width=2)
    draw.text((64, 2390), "长按识别二维码，打开试试", font=font(36), fill="#2458A6")
    draw.text((64, 2454), "lifeyoume.icu/ai-english/", font=font(38), fill="#20272D")
    draw.text((64, 2518), "无需下载 App，无需登录", font=font(30), fill="#58636E")
    canvas.paste(qr_image.resize((204,204), Image.Resampling.NEAREST), (1132,2378))
    canvas.save(OUT / output)

preview = Image.new("RGB", (1400, 867), "white")
for index, (_, output, *_) in enumerate(cards):
    tile = Image.open(OUT / output)
    tile.thumbnail((466, 867), Image.Resampling.LANCZOS)
    preview.paste(tile, (index * 466, 0))
preview.save(OUT / "排列预览.jpg", quality=95)
print("Created three 1400×2600 PNGs using only the user's images.")
