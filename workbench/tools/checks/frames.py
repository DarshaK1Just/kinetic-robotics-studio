# Frame-level checks on a rendered image sequence, plus a contact sheet of every frame.
#   python3 workbench/tools/checks/frames.py <frame_dir> <report.json> <sheet.jpg>
import glob, json, sys
from PIL import Image, ImageChops, ImageStat, ImageDraw
files = sorted(glob.glob(sys.argv[1] + '/[0-9]*.png'))
rows, prev = [], None
sheet = Image.new('RGB', (240 * 8, 135 * ((len(files) + 7) // 8)))
for i, f in enumerate(files):
    im = Image.open(f).convert('RGB')
    g = im.convert('L')
    h, n = g.histogram(), im.width * im.height
    rows.append(dict(frame=i, mean=round(ImageStat.Stat(g).mean[0], 2), black_pct=round(100 * sum(h[:4]) / n, 2),
                     clipped_pct=round(100 * sum(h[252:]) / n, 3),
                     change=None if prev is None else round(ImageStat.Stat(ImageChops.difference(g, prev)).mean[0], 2)))
    prev = g
    t = im.resize((240, 135)); ImageDraw.Draw(t).text((4, 2), str(i), fill=(255, 255, 0)); sheet.paste(t, (i % 8 * 240, i // 8 * 135))
sheet.save(sys.argv[3], quality=88)
jumps = [(b['frame'], round(b['mean'] - a['mean'], 2)) for a, b in zip(rows, rows[1:]) if abs(b['mean'] - a['mean']) > 4]
out = dict(frames=len(rows), black_frames=[r['frame'] for r in rows if r['black_pct'] > 60], frozen=[r['frame'] for r in rows[1:] if r['change'] < .05],
           brightness_jumps=jumps, max_clipped_pct=max(r['clipped_pct'] for r in rows), mean_range=[min(r['mean'] for r in rows), max(r['mean'] for r in rows)], per_frame=rows)
json.dump(out, open(sys.argv[2], 'w'), indent=1)
print({k: v for k, v in out.items() if k != 'per_frame'})
