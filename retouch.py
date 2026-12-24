"""Ретушь лица и мягкий фон. Всё внутри скилла: на Mac человека и лицо находит система (Apple Vision), на Windows - модели из папки models.
Ретушь: кожа лица чуть ровнее, поры и щетина остаются, глаза, брови, губы, борода и волосы не трогаются.
Фон: лёгкое размытие за человеком, без ореола вокруг волос."""
import os
import subprocess
import sys
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
MAC = sys.platform == "darwin" and not os.environ.get("SUBS_PORTABLE")
if MAC:
    import objc
    import Quartz
    import Vision
MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")

SKIN = .62      # сила ретуши: 0 нет, 1 максимум
BLUR = 7        # размытие фона, пиксели
FEATURES = ("leftEye", "rightEye", "leftEyebrow", "rightEyebrow", "outerLips")


def cgimage(bgr):
    h, w = bgr.shape[:2]
    data = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA).tobytes()
    provider = Quartz.CGDataProviderCreateWithCFData(data)
    info = Quartz.kCGImageAlphaNoneSkipFirst | Quartz.kCGBitmapByteOrder32Little
    return Quartz.CGImageCreate(w, h, 8, 32, w*4, Quartz.CGColorSpaceCreateWithName(Quartz.kCGColorSpaceSRGB), info, provider, None, False,
                                Quartz.kCGRenderingIntentDefault)


class Retoucher:
    """Общее для всех систем: как ровняем кожу и размываем фон. Где лицо и человек, говорит look() ниже."""
    def __init__(self, skin=True, bokeh=True):
        self.skin, self.bokeh, self.prev = skin, bokeh, []

    def steady(self, faces):
        """Сглаживаем дрожание точек между кадрами; при склейке кадра начинаем заново."""
        for f in faces:
            for p in self.prev:
                if np.abs(f["box"]-p["box"]).max() < f["box"][2]*.12:
                    for k in f:
                        if f[k].shape == p[k].shape: f[k] = f[k]*.6+p[k]*.4
                    break
        self.prev = faces
        return faces

    def smooth_face(self, frame, f):
        H, W = frame.shape[:2]; x, y, w, h = f["box"]
        x0, y0, x1, y1 = int(max(0, x-w*.15)), int(max(0, y-h*.35)), int(min(W, x+w*1.15)), int(min(H, y+h*1.12))
        roi = frame[y0:y1, x0:x1]
        if roi.size == 0: return
        off = np.array([x0, y0], np.float32)
        zone = np.zeros(roi.shape[:2], np.float32)
        cv2.ellipse(zone, (int(x+w/2-x0), int(y+h*.46-y0)), (int(w*.54), int(h*.68)), 0, 0, 360, 1, -1)
        eyes = [f[n].mean(0)-off for n in ("leftEye", "rightEye") if len(f[n])]
        if len(eyes) < 2: return
        # цвет кожи берём со щёк, под глазами
        lab = cv2.cvtColor(roi, cv2.COLOR_BGR2YCrCb).astype(np.float32); r = max(3, int(w*.05)); s = []
        for ex, ey in eyes:
            cx, cy = int(ex), int(ey+h*.2); patch = lab[max(0, cy-r):cy+r, max(0, cx-r):cx+r]
            if patch.size: s.append(np.median(patch.reshape(-1, 3), 0))
        if not s: return
        s = np.array(s); lo, hi = s[:, 0].min(), s[:, 0].max(); c = s.mean(0)
        dl = np.maximum(np.maximum(lo*.72-lab[..., 0], lab[..., 0]-hi*1.45), 0)/(hi*.14+1)
        dc = np.hypot(lab[..., 1]-c[1], lab[..., 2]-c[2])/15
        m = zone*np.exp(-dl**2)*np.exp(-np.maximum(dc-.6, 0)**2)
        keep = np.zeros_like(zone)
        for n in FEATURES:
            if len(f[n]) > 2: cv2.fillConvexPoly(keep, cv2.convexHull((f[n]-off).astype(np.int32)), 1)
        g = max(3, int(w*.045))|1
        keep = cv2.GaussianBlur(cv2.dilate(keep, np.ones((g, g), np.uint8)), (0, 0), g*.35)
        m = cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3), np.uint8)), (0, 0), max(1.5, w*.012))*(1-keep)
        # ровняем кожу, мелкую фактуру возвращаем назад
        soft = cv2.bilateralFilter(roi, 0, 24, max(2., w*.014)).astype(np.float32)
        src = roi.astype(np.float32); fine = src-cv2.GaussianBlur(src, (0, 0), max(.8, w*.0026))
        soft += fine*.55
        m = (m*SKIN)[..., None]
        frame[y0:y1, x0:x1] = np.clip(src*(1-m)+soft*m, 0, 255).astype(np.uint8)

    def blur_back(self, frame, mask):
        H, W = frame.shape[:2]; k = 2
        small = cv2.resize(frame, (W//k, H//k), interpolation=cv2.INTER_AREA).astype(np.float32)
        a = cv2.resize(mask, (W//k, H//k), interpolation=cv2.INTER_AREA)
        free = np.clip(1-a*1.15, 0, 1)+1e-3     # человек не подмешивается в размытый фон: нет ореола
        num = cv2.GaussianBlur(small*free[..., None], (0, 0), BLUR/k); den = cv2.GaussianBlur(free, (0, 0), BLUR/k)
        back = cv2.resize(num/den[..., None], (W, H), interpolation=cv2.INTER_LINEAR)
        a = np.clip((cv2.GaussianBlur(mask, (0, 0), 1.6)-.08)/.8, 0, 1)[..., None]
        return np.clip(frame*a+back*(1-a), 0, 255).astype(np.uint8)

    def finish(self, frame, mask, faces):
        for f in faces: self.smooth_face(frame, f)
        if mask is not None and mask.max() > .5: frame = self.blur_back(frame, mask)
        return frame


class MacRetoucher(Retoucher):
    def __init__(self, skin=True, bokeh=True):
        super().__init__(skin, bokeh)
        self.person = Vision.VNGeneratePersonSegmentationRequest.alloc().initWithCompletionHandler_(None)
        self.person.setQualityLevel_(Vision.VNGeneratePersonSegmentationRequestQualityLevelBalanced)
        self.person.setOutputPixelFormat_(Quartz.kCVPixelFormatType_OneComponent8)
        self.face = Vision.VNDetectFaceLandmarksRequest.alloc().initWithCompletionHandler_(None)

    def analyse(self, frame):
        h, w = frame.shape[:2]
        reqs = ([self.person] if self.bokeh else []) + ([self.face] if self.skin else [])
        handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(cgimage(cv2.resize(frame, (w//2, h//2), interpolation=cv2.INTER_AREA)), {})
        ok, err = handler.performRequests_error_(reqs, None)
        if not ok: raise RuntimeError(f"Apple Vision: {err}")
        mask = None
        if self.bokeh:
            mask = np.zeros((h, w), np.float32)
            if self.person.results():
                pb = self.person.results()[0].pixelBuffer()
                Quartz.CVPixelBufferLockBaseAddress(pb, 1)
                mh, mw, row = Quartz.CVPixelBufferGetHeight(pb), Quartz.CVPixelBufferGetWidth(pb), Quartz.CVPixelBufferGetBytesPerRow(pb)
                raw = np.frombuffer(Quartz.CVPixelBufferGetBaseAddress(pb).as_buffer(row*mh), np.uint8).reshape(mh, row)[:, :mw].copy()
                Quartz.CVPixelBufferUnlockBaseAddress(pb, 1)
                mask = cv2.resize(raw, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32)/255
        faces = []
        if self.skin:
            for f in self.face.results() or []:
                b = f.boundingBox(); bx, by, bw, bh = b.origin.x*w, b.origin.y*h, b.size.width*w, b.size.height*h
                if bw < w*.04 or f.landmarks() is None: continue
                def pts(name):
                    r = getattr(f.landmarks(), name)()
                    if r is None: return np.zeros((0, 2), np.float32)
                    p = r.normalizedPoints()
                    return np.array([(bx+p[i].x*bw, h-(by+p[i].y*bh)) for i in range(r.pointCount())], np.float32)
                faces.append({"box": np.array([bx, h-by-bh, bw, bh], np.float32), **{n: pts(n) for n in FEATURES+("faceContour",)}})
        return mask, self.steady(faces)

    def look(self, frame):
        with objc.autorelease_pool(): return self.analyse(frame)


def model(name):
    with open(os.path.join(MODELS, name), "rb") as f: return np.frombuffer(f.read(), np.uint8)


def oval(x, y, rx, ry):
    return np.array([(x+rx*np.cos(t), y+ry*np.sin(t)) for t in np.linspace(0, 2*np.pi, 16, endpoint=False)], np.float32)


def follow_edges(mask, guide, r, eps=4e-4):
    """Подгоняем грубую маску к настоящему контуру волос и плеч (guided filter)."""
    box = lambda x: cv2.boxFilter(x, -1, (2*r+1, 2*r+1))
    mi, mp = box(guide), box(mask); a = (box(guide*mask)-mi*mp)/(box(guide*guide)-mi*mi+eps); b = mp-a*mi
    return np.clip(box(a)*guide+box(b), 0, 1)


class PortableRetoucher(Retoucher):
    """Windows и всё остальное: две маленькие модели из папки models, считает OpenCV."""
    def __init__(self, skin=True, bokeh=True):
        super().__init__(skin, bokeh); self.last, self.det, self.size = None, None, None
        self.person = cv2.dnn.readNetFromTFLite(model("person.tflite"))

    def look(self, frame):
        h, w = frame.shape[:2]; k = 640/max(h, w); small = cv2.resize(frame, (round(w*k), round(h*k)), interpolation=cv2.INTER_AREA); mask, faces = None, []
        if self.bokeh:
            self.person.setInput(cv2.dnn.blobFromImage(small, 1/255, (256, 256), swapRB=True)); m = self.person.forward().squeeze().astype(np.float32)
            cut = self.last is None or np.abs(m-self.last).mean() > .08
            m = m if cut else m*.65+self.last*.35; self.last = m
            m = cv2.resize(m, (w//2, h//2), interpolation=cv2.INTER_CUBIC)
            g = cv2.cvtColor(cv2.resize(frame, (w//2, h//2), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)/255
            m = follow_edges(np.clip(m, 0, 1), g, max(4, min(w, h)//120)); m = np.clip((m-.2)/.6, 0, 1)
            mask = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
        if self.skin:
            sh, sw = small.shape[:2]
            if self.size != (sw, sh):
                self.size = (sw, sh); self.det = cv2.FaceDetectorYN.create("onnx", model("face.onnx"), np.zeros(0, np.uint8), self.size, .7)
            for d in ([] if (found := self.det.detect(small)[1]) is None else found)[:3]:
                x, y, fw, fh, *p = d[:14]/k; p = np.array(p).reshape(5, 2)
                if fw < w*.03: continue
                (e1, e2, _, m1, m2) = p; mouth = (m1+m2)/2; mw = np.hypot(*(m1-m2))
                faces.append({"box": np.array([x, y+fh*.12, fw, fh*.88], np.float32),
                              "leftEye": oval(*e1, fw*.12, fh*.045), "rightEye": oval(*e2, fw*.12, fh*.045),
                              "leftEyebrow": oval(e1[0], e1[1]-fh*.1, fw*.16, fh*.04), "rightEyebrow": oval(e2[0], e2[1]-fh*.1, fw*.16, fh*.04),
                              "outerLips": oval(*mouth, mw*.62, fh*.075)})
        return mask, self.steady(faces)


def process(src, dst, w, h, fps=30, skin=True, bokeh=True):
    """Прогоняет видео через ретушь и мягкий фон, звук остаётся как был."""
    r = (MacRetoucher if MAC else PortableRetoucher)(skin, bokeh); size = w*h*3; n = 0
    rd = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=size)
    wr = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-i", src,
                           "-map", "0:v", "-map", "1:a?", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                           "-color_trc", "bt709", "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-c:a", "copy", dst], stdin=subprocess.PIPE)
    queue = deque()
    def flush(limit):
        nonlocal n
        while len(queue) > limit:
            wr.stdin.write(queue.popleft().result().tobytes()); n += 1
            if n % 150 == 0: print(f"  ретушь: {n/fps:.0f} с видео готово", flush=True)
    with ThreadPoolExecutor(4) as pool:     # кадры идут по порядку, отделка нескольких кадров считается сразу
        while True:
            buf = rd.stdout.read(size)
            if len(buf) < size: break
            frame = np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy()
            queue.append(pool.submit(r.finish, frame, *r.look(frame))); flush(6)
        flush(0)
    wr.stdin.close()
    if rd.wait() or wr.wait() or not n: raise RuntimeError("ffmpeg не смог обработать видео")
