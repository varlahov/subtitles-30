#!/usr/bin/env python3
"""Субтитры Ильи Варлахова: 30 стилей + лёгкая ретушь + мягкий фон. Mac и Windows, вертикальное и горизонтальное видео.
python render.py --video in.mp4 --style 1..30 --out out.mp4 [--words words.json] [--no-retouch] [--no-bokeh] [--vertical]
python render.py --list   (все стили с номерами)
Вертикаль 1080x1920: текст строго в сейф-зоне Instagram и YouTube, x 90-950, y 285-1440. Горизонталь 1920x1080: x 100-1820, y 60-1010.
Схема: чёрный градиент снизу, блок из 2 строк по 2-3 слова, говорящая строка жирная, соседняя тонкая."""
import os, subprocess, sys
if __name__ == "__main__":      # первый запуск сам ставит всё нужное рядом со скиллом и дальше работает оттуда
    import setup
    if os.path.normcase(os.path.realpath(sys.prefix)) != os.path.normcase(os.path.realpath(setup.ENV)):
        for st in (sys.stdout, sys.stderr): st.reconfigure(encoding="utf-8", errors="replace")
        if not os.path.exists(setup.DONE): setup.install()
        sys.exit(subprocess.call([setup.PY, "-X", "utf8", os.path.abspath(__file__), *sys.argv[1:]]))
    os.environ["PATH"] = setup.BIN + os.pathsep + os.environ.get("PATH", ""); os.environ["PYTHONUTF8"] = "1"; os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
import argparse, io, json, re, tempfile, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from styles import STYLES, ACID
W, H = 1080, 1920
SAFE = (90, 285, 950, 1440)
BOTTOM, LEFT, TEXT_W, SCALE = 1400, 130, 760, 1.0
def horizontal():
    global W, H, SAFE, BOTTOM, LEFT, TEXT_W, SCALE
    W, H = 1920, 1080; SAFE = (100, 60, 1820, 1010); BOTTOM, LEFT, TEXT_W, SCALE = 960, 140, 1200, 1.1
D = "/System/Library/Fonts/"; SU = D + "Supplemental/"
TT = {"hn": (D+"HelveticaNeue.ttc", 0), "hnb": (D+"HelveticaNeue.ttc", 1), "hnl": (D+"HelveticaNeue.ttc", 7), "hnm": (D+"HelveticaNeue.ttc", 10),
 "hnc": (D+"HelveticaNeue.ttc", 9), "hncb": (D+"HelveticaNeue.ttc", 4), "avb": (D+"Avenir Next.ttc", 0), "avr": (D+"Avenir Next.ttc", 7),
 "avd": (D+"Avenir Next.ttc", 2), "fu": (SU+"Futura.ttc", 2), "se": (SU+"PTSerif.ttc", 0), "seb": (SU+"PTSerif.ttc", 3),
 "bk": (SU+"Baskerville.ttc", 0), "bkb": (SU+"Baskerville.ttc", 4), "ch": (SU+"Charter.ttc", 0), "chb": (SU+"Charter.ttc", 3),
 "ioi": (SU+"Iowan Old Style.ttc", 2), "ge": (SU+"Georgia.ttf", 0), "gei": (SU+"Georgia Italic.ttf", 0),
 "din": (SU+"DIN Condensed Bold.ttf", 0), "dina": (SU+"DIN Alternate Bold.ttf", 0)}
# Windows: этих шрифтов там нет, берём самые близкие из тех, что есть в системе
BH = "bahnschrift.ttf"
TW = {"hn": "arial.ttf", "hnb": "arialbd.ttf", "hnl": "segoeuil.ttf", "hnm": "seguisb.ttf", "hnc": (BH, "Bold Condensed"), "hncb": (BH, "Bold Condensed"),
 "avb": "segoeuib.ttf", "avr": "segoeui.ttf", "avd": "seguisb.ttf", "fu": "m700", "se": "cambria.ttc", "seb": "cambriab.ttf", "bk": "pala.ttf", "bkb": "palab.ttf",
 "ch": "constan.ttf", "chb": "constanb.ttf", "ioi": "palai.ttf", "ge": "georgia.ttf", "gei": "georgiai.ttf", "din": (BH, "Bold Condensed"), "dina": (BH, "Bold")}
# если системного шрифта не нашлось - шрифты из папки fonts/
SPARE = {"hn": "os4", "hnl": "m300", "hnm": "m600", "avr": "m400", "avb": "m700", "avd": "m600", "fu": "m700", "se": "os4", "bk": "os4", "ch": "os4", "ge": "os4"}
MAC = sys.platform == "darwin" and not os.environ.get("SUBS_PORTABLE")
def system_font(k, size):
    if MAC: return ImageFont.truetype(TT[k][0], size, index=TT[k][1])
    t = TW[k]; name, var = t if isinstance(t, tuple) else (t, None)
    if re.fullmatch(r"m\d+", name): return font(name, size)
    for d in (os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts")):
        p = os.path.join(d, name)
        if os.path.exists(p):
            f = ImageFont.truetype(p, size)
            if var:
                names = [n.decode() if isinstance(n, bytes) else n for n in f.get_variation_names()]
                same = [n for n in names if sorted(n.split()) == sorted(var.split())]
                if not same: continue
                f.set_variation_by_name(same[0])
            return f
    return font(SPARE.get(k, "os7"), size)
def rgb(c, a=255): c = c.lstrip("#"); return tuple(int(c[i:i+2], 16) for i in (0, 2, 4)) + (a,)
_fc = {}
def font(k, size):
    if (k, size) in _fc: return _fc[(k, size)]
    if k in ("os7", "os4"):
        f = ImageFont.truetype(HERE+"/fonts/OpenSans-Variable.ttf", size); f.set_variation_by_name("Bold" if k == "os7" else "Regular")
    elif k.startswith("m") and k[1:].isdigit():
        f = ImageFont.truetype(HERE+"/fonts/Montserrat-Variable.ttf", size); f.set_variation_by_axes([int(k[1:])])
    else:
        f = system_font(k, size)
    _fc[(k, size)] = f; return f

def gradient_png(path, color=(0, 0, 0), amax=.80):
    top = round(H*.55); a = (np.linspace(0, amax, H-top)*255).astype(np.uint8)
    arr = np.zeros((H, W, 4), np.uint8); arr[..., :3] = color; arr[top:, :, 3] = a[:, None]
    Image.fromarray(arr).save(path)

def accent_word(words):
    c = [w for w in words if len(w) >= 5]; return max(c, key=len) if c else words[-1]

def draw_block(lines, active, o):
    """lines: 1-2 строки (списки слов); active: индекс говорящей строки. -> RGBA 1080x1920 (только текст и плашки)."""
    lines = [[w.upper() for w in l] if o.get("upper") else l for l in lines]
    size = round(o.get("size", 56)*SCALE); tr = o.get("track", 0); fa, fb = o["a"], o.get("b", o["a"]); dimb = o.get("dimb", 1.0)
    def fnt(i, s): return font(fa if i == active else fb, s)
    def wd(f, s): return f.getlength(s) + tr*(len(s)-1)
    while True:
        if max(wd(fnt(i, size), " ".join(l)) for i, l in enumerate(lines)) <= TEXT_W or size <= 16: break
        size -= 2
    lh = int(size*o.get("lh", 1.25)); bottom = BOTTOM; base1 = bottom - lh*(len(lines)-1)
    left = o.get("align") == "left"
    layer = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(layer)
    mask = Image.new("L", (W, H)); md = ImageDraw.Draw(mask); txt = Image.new("RGBA", (W, H)); td = ImageDraw.Draw(txt)
    pos = []
    for n, l in enumerate(lines):
        f = fnt(n, size); x = LEFT if left else W/2 - wd(f, " ".join(l))/2; y = base1 + n*lh
        for wi, w in enumerate(l):
            ww = f.getlength(w) + tr*(len(w)-1); pos.append((n, wi, w, x, y, ww, f)); x += ww + f.getlength(" ") + 2*tr
    px, py = int(size*.34), int(size*.2)
    if o.get("oval"):
        ov = Image.new("RGBA", (W, H)); ImageDraw.Draw(ov).ellipse((W/2-400, base1-size*1.4, W/2+400, bottom+size*.6), fill=(0, 0, 0, 150))
        layer.alpha_composite(ov.filter(ImageFilter.GaussianBlur(60)))
    if o.get("box"):
        fill, al, r = o["box"]
        for n in range(len(lines)):
            p = [q for q in pos if q[0] == n]; a = al if n == active else int(al*dimb*.7)
            d.rounded_rectangle((p[0][3]-px, p[0][4]-size*.92-py, p[-1][3]+p[-1][5]+px, p[-1][4]+size*.25+py), r, fill=rgb(fill, a))
    acc = accent_word(lines[active]) if (o.get("hl") or o.get("under")) else None
    if o.get("hlbox") and acc:
        q = [q for q in pos if q[0] == active and q[2] == acc][0]; p2 = int(size*.2)
        d.rounded_rectangle((q[3]-p2, q[4]-size*.92, q[3]+q[5]+p2, q[4]+size*.25), 14, fill=rgb(o["hlbox"]))
    if o.get("under") and acc:
        q = [q for q in pos if q[0] == active and q[2] == acc][0]; d.rectangle((q[3], q[4]+size*.2, q[3]+q[5], q[4]+size*.2+6), fill=rgb(ACID))
    for n, wi, w, x, y, ww, f in pos:
        a = 255 if n == active else int(255*dimb); col = rgb(o.get("color", "#FFFFFF"), a)
        if n == active and acc and w == acc and o.get("hl"): col = rgb("#0E0E0E") if o.get("hlbox") else rgb(ACID)
        if o.get("hlf") and n == active and w == acc: f = font(o["hlf"], size)
        cx = x
        for ch in (w if tr else [w]):
            td.text((cx, y), ch, font=f, fill=col, anchor="ls"); md.text((cx, y), ch, font=f, fill=a, anchor="ls"); cx += f.getlength(ch) + tr
    if o.get("tg"):
        bb = mask.getbbox(); c1, c2 = rgb(o["tg"][0]), rgb(o["tg"][1]); g = Image.new("RGBA", (1, H))
        for k in range(H):
            t = min(1, max(0, (k-bb[1])/(bb[3]-bb[1]))); g.putpixel((0, k), tuple(int(p+(q-p)*t) for p, q in zip(c1, c2)))
        txt = g.resize((W, H)); txt.putalpha(mask)
    sh = o.get("sh", 110)
    if sh:
        s = Image.new("RGBA", (W, H), (0, 0, 0, 0)); s.paste((0, 0, 0, sh), (0, 3), mask); layer.alpha_composite(s.filter(ImageFilter.GaussianBlur(8)))
    layer.alpha_composite(txt)
    bb = layer.getchannel("A").point(lambda a: 255 if a > 150 else 0).getbbox()
    if bb: assert SAFE[0] <= bb[0] and bb[2] <= SAFE[2] and SAFE[1] <= bb[1] and bb[3] <= SAFE[3], ("вышло за сейф-зону", bb)
    return layer

def get_words(video, words_json, tmp):
    if words_json: data = json.load(open(words_json, encoding="utf-8"))
    else:
        subprocess.run([sys.executable, "-m", "whisper", video, "--model", "small", "--language", "ru", "--word_timestamps", "True", "--output_format", "json", "--output_dir", tmp], check=True)
        data = json.load(open(os.path.join(tmp, os.path.splitext(os.path.basename(video))[0]+".json"), encoding="utf-8"))
    out = []
    if isinstance(data, dict) and "segments" in data:
        for s in data["segments"]:
            for w in s.get("words", []): out.append({"t": w["word"].strip(), "s": float(w["start"]), "e": float(w["end"])})
    else:
        for w in data: out.append({"t": (w.get("word") or w.get("t")).strip(), "s": float(w.get("start", w.get("s"))), "e": float(w.get("end", w.get("e")))})
    out = [w for w in out if re.search(r"\w", w["t"])]     # одинокие тире и знаки не показываем
    for i in range(len(out)-1): out[i]["e"] = min(out[i]["e"], out[i+1]["s"])
    return out

def build_lines(words, maxw=3, pause=.35, chars=24):
    lines, cur, prev = [], [], None
    for w in words:
        long = len(" ".join(x["t"] for x in cur+[w])) > chars      # длинные слова переносим, чтобы шрифт не мельчал
        if cur and (len(cur) >= maxw or w["s"]-prev > pause or cur[-1]["t"][-1] in ".!?" or long): lines.append(cur); cur = []
        cur.append(w); prev = w["e"]
    if cur: lines.append(cur)
    return lines

def retouch_bokeh(video, tmp, bokeh, retouch):
    """Приводим видео к 1080x1920, ровняем кожу и размываем фон (retouch.py, всё внутри скилла)."""
    base = os.path.join(tmp, "base.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", video, "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30", "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", base], check=True)
    if not (bokeh or retouch): return base
    out = os.path.join(tmp, "graded.mp4"); process(base, out, W, H, 30, retouch, bokeh)
    return out

def frame_size(video):
    """Размер кадра с учётом поворота телефона."""
    png = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], stdout=subprocess.PIPE, check=True).stdout
    return Image.open(io.BytesIO(png)).size

def duration(video):
    log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", video], stderr=subprocess.PIPE).stderr.decode("utf-8", "replace")
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", log).groups(); return int(h)*3600+int(m)*60+float(s)

def main():
    global process
    ap = argparse.ArgumentParser(); ap.add_argument("--video"); ap.add_argument("--style", type=int); ap.add_argument("--list", action="store_true")
    ap.add_argument("--out"); ap.add_argument("--words")
    ap.add_argument("--no-retouch", action="store_true"); ap.add_argument("--no-bokeh", action="store_true")
    ap.add_argument("--vertical", action="store_true", help="горизонтальное видео обрезать до вертикального"); a = ap.parse_args()
    if a.list:
        for n, s in enumerate(STYLES, 1): print(f"{n:2d}. {s['name']}")
        return
    if not (a.video and a.out and a.style): ap.error("нужны --video, --style и --out (список стилей: --list)")
    if not 1 <= a.style <= len(STYLES): ap.error(f"стиль от 1 до {len(STYLES)} (список: --list)")
    if not (a.no_retouch and a.no_bokeh): from retouch import process
    vw, vh = frame_size(a.video); wide = vw > vh*1.2 and not a.vertical
    if wide: horizontal()
    o = dict(STYLES[a.style-1]); print(f"Стиль {a.style}: {o['name']}, кадр {W}x{H}", flush=True)
    tmp = tempfile.mkdtemp(prefix="subs_")
    try:
        words = get_words(a.video, a.words, tmp); lines = build_lines(words, 4 if wide else 3, chars=36 if wide else 24)
        base = retouch_bokeh(a.video, tmp, not a.no_bokeh, not a.no_retouch)
        dur = duration(base)
        gradient_png(f"{tmp}/grad.png", amax=.80)
        blank = f"{tmp}/blank.png"; Image.new("RGBA", (W, H)).save(blank)
        segs, t0, n = [], 0.0, 0
        for i in range(0, len(lines), 2):
            blk = lines[i:i+2]; texts = [[w["t"].strip(".,!?;:«»\"") for w in l] for l in blk]
            for ai, l in enumerate(blk):
                s, e = l[0]["s"], l[-1]["e"]
                if ai == 0 and s > t0 + .001: segs.append((blank, s-t0))
                if s > t0 + .001 and ai: segs.append((blank, s-t0))
                p = f"{tmp}/s{n:04d}.png"; draw_block(texts, ai, o).save(p); n += 1
                segs.append((p, max(.02, e-s))); t0 = e
        if dur > t0: segs.append((blank, dur-t0))
        with open(f"{tmp}/c.txt", "w", encoding="utf-8") as f:
            for p, du in segs: f.write(f"file '{os.path.basename(p)}'\nduration {du:.4f}\n")
            f.write(f"file '{os.path.basename(segs[-1][0])}'\n")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", base, "-i", f"{tmp}/grad.png", "-f", "concat", "-safe", "0", "-i", f"{tmp}/c.txt",
            "-filter_complex", "[0:v][1:v]overlay=0:0,format=yuv420p[g];[g][2:v]overlay=0:0:shortest=1,format=yuv420p[v]", "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", a.out], check=True)
        print("Готово:", a.out)
    finally: shutil.rmtree(tmp, ignore_errors=True)
if __name__ == "__main__": main()
