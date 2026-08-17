import cv2, numpy as np

def load(path):
    c = cv2.VideoCapture(path)
    fr = []
    while True:
        ok, f = c.read()
        if not ok: break
        fr.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32))
    c.release()
    return np.stack(fr)  # (T,H,W)

A = load("/home/nikitalisin/comfyui/ComfyUI/output/curly60_eminem_00001-audio.mp4")  # denoise 0.7
B = load("/home/nikitalisin/comfyui/ComfyUI/output/curly_d05_00001-audio.mp4")        # denoise 0.5
n = min(len(A), len(B)); A, B = A[:n], B[:n]

# общий масштаб яркости для честного сравнения
stdA, stdB = A.std(0), B.std(0)
vmax = max(stdA.max(), stdB.max())

def heat(std, label):
    u8 = np.clip(std / vmax * 255, 0, 255).astype(np.uint8)
    h = cv2.applyColorMap(u8, cv2.COLORMAP_TURBO)
    # контур маски цели
    m = cv2.imread("curly60/mask_00040.png", 0)
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(h, cnts, -1, (255, 255, 255), 2)
    cv2.putText(h, label, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
    return h

hA, hB = heat(stdA, "denoise 0.7"), heat(stdB, "denoise 0.5")
out = np.hstack([hA, hB])
cv2.imwrite("/mnt/c/Users/NikitaLisin/Downloads/motionmap_07_vs_05.png", out)

# средняя «энергия движения» вне маски цели
m = cv2.imread("curly60/mask_00040.png", 0) > 127
outside = ~m
print(f"движение ВНЕ маски (ср.std):  0.7={stdA[outside].mean():.2f}   0.5={stdB[outside].mean():.2f}")
print(f"движение ВНУТРИ маски (цель):  0.7={stdA[m].mean():.2f}   0.5={stdB[m].mean():.2f}")
print("saved motionmap_07_vs_05.png")
