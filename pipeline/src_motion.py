import cv2, numpy as np

def load_crop(path):
    """читаем видео и приводим к геометрии движка 832x480 (resize по большей + center-crop)"""
    c = cv2.VideoCapture(path)
    fr = []
    MW, MH = 832, 480
    while True:
        ok, f = c.read()
        if not ok: break
        H, W = f.shape[:2]
        s = max(MW / W, MH / H)
        nw, nh = round(W * s), round(H * s)
        r = cv2.resize(f, (nw, nh))
        ox, oy = (nw - MW) // 2, (nh - MH) // 2
        crop = r[oy:oy + MH, ox:ox + MW]
        fr.append(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY).astype(np.float32))
    c.release()
    return np.stack(fr)

S = load_crop("curly_from60.mp4")   # ИСХОДНИК (обрезанный), в геометрии движка
std = S.std(0)

m = cv2.imread("curly60/mask_00040.png", 0) > 127
print(f"ИСХОДНИК движение ВНЕ маски: {std[~m].mean():.2f}   ВНУТРИ (цель): {std[m].mean():.2f}")

vmax = std.max()
u8 = np.clip(std / vmax * 255, 0, 255).astype(np.uint8)
h = cv2.applyColorMap(u8, cv2.COLORMAP_TURBO)
cnts, _ = cv2.findContours(cv2.imread("curly60/mask_00040.png", 0), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
cv2.drawContours(h, cnts, -1, (255, 255, 255), 2)
cv2.putText(h, "SOURCE (input) motion", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
cv2.imwrite("/mnt/c/Users/NikitaLisin/Downloads/motionmap_source.png", h)
print("saved motionmap_source.png")
