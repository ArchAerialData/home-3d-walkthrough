"""Create review JPEGs from read-only patio HEIC references (pillow-heif)."""
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw
import pillow_heif

ROOT = Path(__file__).resolve().parents[2]
pillow_heif.register_heif_opener()
out = ROOT / 'build/patio/review'
out.mkdir(parents=True, exist_ok=True)
sheet = Image.new('RGB', (1600, 1000), '#222222')
draw = ImageDraw.Draw(sheet)
for i, path in enumerate(sorted((ROOT / 'reference/patio-reference-add-on').glob('*.HEIC'))):
    with Image.open(path) as source:
        im = ImageOps.exif_transpose(source).convert('RGB')
        im.thumbnail((1600,1600))
        im.save(out / (path.stem + '.jpg'), quality=92)
        im.thumbnail((390,460))
        sheet.paste(im, ((i % 4)*400, (i // 4)*500+30))
        draw.text(((i % 4)*400+8, (i // 4)*500+8), path.name, fill='white')
sheet.save(out / 'contact.jpg')
