import glob, os
from PIL import Image, ImageDraw
b = os.path.dirname(os.path.abspath(__file__)); fs = sorted(glob.glob(os.path.join(b, 'prev', '*.png'))); print(len(fs))
for pg in range(0, len(fs), 24):
    im = Image.new('RGB', (6 * 320, 4 * 240), (70, 100, 140)); dr = ImageDraw.Draw(im)
    for i, f in enumerate(fs[pg:pg + 24]):
        a = Image.open(f).convert('RGBA'); im.paste(a, (i % 6 * 320, i // 6 * 240), a); dr.text((i % 6 * 320 + 5, i // 6 * 240 + 5), os.path.basename(f)[:-4], fill='white')
    im.save(os.path.join(b, 'sheet%d.jpg' % (pg // 24)))
