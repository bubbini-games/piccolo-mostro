# aggiunge un'ombra morbida a terra sotto il mostro (sfondo resta trasparente)
import sys; from PIL import Image, ImageDraw, ImageFilter
im = Image.open(sys.argv[1]).convert("RGBA"); W, H = im.size
a = im.split()[3]; box = a.point(lambda v: 255 if v > 40 else 0).getbbox()
x0, y0, x1, y1 = box; cx = (x0 + x1) / 2; w = (x1 - x0) * 0.78
sh = Image.new("L", (W, H), 0); d = ImageDraw.Draw(sh)
d.ellipse([cx - w / 2, y1 - H * 0.035, cx + w / 2, y1 + H * 0.03], fill=120)
sh = sh.filter(ImageFilter.GaussianBlur(H * 0.022))
shadow = Image.new("RGBA", (W, H), (60, 30, 20, 0)); shadow.putalpha(sh)
out = Image.alpha_composite(shadow, im); out.save(sys.argv[2])
