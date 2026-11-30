"""블록 개수 맞히기 쇼츠 (1080x1920) – 쌓인 정육면체가 360도 돌아가는 퀴즈.

구성: 회전하며 보여주기(찾기 시간) → 정답 공개(위에서 본 칸별 개수 + 총 개수) → 댓글 유도
사용법: python3 cube_count.py out/cube/q1.mp4 [--seed 3] [--size 4] [--time 15] [--max 3]
"""
import math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shorts import music, tone, SR

W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf"
F = lambda s: ImageFont.truetype(FONT, s)
INK, RED, GREEN = "#1a1a1a", "#ff4d4d", "#3f8f6a"
BG, TXT, YEL, SUB = "#000000", "#ffffff", "#ffd43b", "#9aa0a6"
BASE = np.array([232, 178, 110.0])       # 나무 블록 색

FACES = [  # (법선, 꼭짓점 4개 – 단위 정육면체 기준)
    ((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]),
    ((0, 0, -1), [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]),
    ((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]),
    ((-1, 0, 0), [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)]),
    ((0, 1, 0), [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)]),
    ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]),
]


def make_heights(n, mx, rnd):
    """뒤쪽이 높고 앞쪽이 낮은 계단 모양 + 무작위. 빈칸도 조금."""
    h = np.zeros((n, n), int)
    for i in range(n):
        for j in range(n):
            lim = max(0, mx - (i + j) // 2)
            h[i, j] = rnd.randint(max(0, lim - 1), lim) if lim else rnd.randint(0, 1)
    h[0, 0] = mx
    return h


def render_frame(heights, theta, phi, scale, cx, cy):
    n = heights.shape[0]
    cubes = {(i, j, k) for i in range(n) for j in range(n) for k in range(heights[i, j])}
    ct, st = math.cos(theta), math.sin(theta)
    cp, sp = math.cos(phi), math.sin(phi)
    off = n / 2
    view = np.array([0, -cp, sp])
    light = np.array([0.4, -0.5, 0.8]); light /= np.linalg.norm(light)
    polys = []
    for (i, j, k) in cubes:
        for nrm, verts in FACES:
            if (i + nrm[0], j + nrm[1], k + nrm[2]) in cubes:
                continue                         # 붙어 있는 면은 안 그림
            nx, ny, nz = nrm
            rn = np.array([nx * ct - ny * st, nx * st + ny * ct, nz])
            if rn @ view <= 0:
                continue
            pts, dsum = [], 0
            for vx, vy, vz in verts:
                x, y, z = i + vx - off, j + vy - off, k + vz
                xr, yr = x * ct - y * st, x * st + y * ct
                pts.append((cx + xr * scale, cy - (z * cp + yr * sp) * scale))
                dsum += -yr * cp + z * sp
            shade = 0.55 + 0.45 * max(0, rn @ light)
            col = tuple(int(c) for c in np.clip(BASE * shade, 0, 255))
            polys.append((dsum / 4, pts, col))
    polys.sort(key=lambda p: p[0])
    im = Image.new("RGB", (W, 1000), BG)
    d = ImageDraw.Draw(im)
    for _, pts, col in polys:
        d.polygon(pts, fill=col, outline="#1a1a1a", width=4)
    return im


def topview(heights, size=520):
    n = heights.shape[0]
    cell = size // n
    im = Image.new("RGB", (cell * n + 8, cell * n + 8), BG)
    d = ImageDraw.Draw(im)
    for i in range(n):
        for j in range(n):
            x, y = 4 + j * cell, 4 + (n - 1 - i) * cell
            h = heights[i, j]
            d.rectangle((x, y, x + cell, y + cell), fill="#f3d2a2" if h else "#333333", outline="#ffffff", width=4)
            if h:
                d.text((x + cell / 2, y + cell / 2), str(h), font=F(int(cell * .5)), fill=RED, anchor="mm")
    return im


def render(out, seed=3, n=4, find=15, mx=3):
    rnd = random.Random(seed)
    heights = make_heights(n, mx, rnd)
    total = int(heights.sum())
    rev, end = 5.0, 2.0          # rev: 좋아요·댓글 유도 구간, end: 마지막 정답 공개(2초)
    T = find + rev + end
    # 모든 회전 각도에서 블록이 차지하는 범위를 미리 재서, 정해진 영역(타이머 아래 ~ 화면 1110px) 안에 딱 맞게
    pts = []
    off = n / 2
    for deg in range(0, 360, 10):
        th = math.radians(deg); ct, st = math.cos(th), math.sin(th)
        for i in range(n):
            for j in range(n):
                for z in (0, heights[i, j]):
                    for dx in (0, 1):
                        for dy in (0, 1):
                            x, y = i + dx - off, j + dy - off
                            xr, yr = x * ct - y * st, x * st + y * ct
                            pts.append((xr, -(z * math.cos(math.radians(35)) + yr * math.sin(math.radians(35)))))
    pts = np.array(pts)
    bw, bh = pts[:, 0].max() - pts[:, 0].min(), pts[:, 1].max() - pts[:, 1].min()
    REG_X0, REG_X1, REG_Y0, REG_Y1 = 30, 910, 540, 1320   # 세어 보는 동안은 크게      # 블록 영역(화면 좌표). 위: 타이머, 오른쪽: 버튼
    scale = min((REG_X1 - REG_X0) / bw, (REG_Y1 - REG_Y0) / bh) * 1.0
    cxs = (REG_X0 + REG_X1) / 2 - (pts[:, 0].max() + pts[:, 0].min()) / 2 * scale
    cys = (REG_Y0 + REG_Y1) / 2 - (pts[:, 1].max() + pts[:, 1].min()) / 2 * scale - 470
    phi = math.radians(35)

    # 소리
    a = np.zeros(int(SR * (T + 1)))
    def put(at, sig):
        i = int(at * SR); j = min(len(a), i + len(sig))
        if j > i: a[i:j] += sig[: j - i]
    put(.05, np.concatenate([tone([1047, 2094], .25, .15), tone([1319, 2638], .6, .3)]))
    for s in range(find - 5, find):
        put(s, tone([1200 if s < find - 1 else 1600], .08, .03, .35))
    for i, f in enumerate([523, 659, 784, 1047]):
        put(find + rev + .05 + i * .12, tone([f, f * 2], .5, .25, .4))
    m = music(T, "pluck"); a[: len(m)] += m / np.abs(m).max() * np.abs(a).max() * .3
    wav = out + ".wav"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((a / np.abs(a).max() * .7 * 32767).astype(np.int16).tobytes())

    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264",
                           "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac",
                           "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    tv = topview(heights)
    for f in range(int(T * FPS)):
        t = f / FPS
        fr = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(fr)
        d.text((W // 2, 190), "블록은 모두", font=F(80), fill=TXT, anchor="mm", stroke_width=5, stroke_fill="#000")
        d.text((W // 2, 295), "몇 개일까요?", font=F(100), fill=YEL, anchor="mm", stroke_width=6, stroke_fill="#000")
        d.text((W // 2, 390), "안 보이는 블록도 세어 보세요!", font=F(42), fill=SUB, anchor="mm")
        theta = 2 * math.pi * (t / find) + math.radians(30)    # 찾는 동안 한 바퀴, 정답 때도 천천히 계속
        ans_at = find + rev
        if t >= find:
            theta = 2 * math.pi + math.radians(30) + (t - find) * 0.35
        cubes_im = render_frame(heights, theta, phi, scale, cxs, cys)
        # 블록 영역 중심(화면 470, 930) = 캔버스(470, 460). 단계마다 크기와 위치만 바꿔 붙임
        def place(sc_, px, py):
            ci = cubes_im if sc_ == 1 else cubes_im.resize((int(W * sc_), int(1000 * sc_)))
            fr.paste(ci, (int(px - 470 * sc_), int(py - 460 * sc_)))
        ease = lambda x: 1 - (1 - max(0, min(1, x))) ** 3
        if t < find:                       # 세어 보기: 가운데 크게
            place(1, 515, 930)
        elif t < ans_at:                   # 문구 뜰 때: 작게 줄이며 위로
            k = ease((t - find) / .5)
            place(1 - .3 * k, 515 - 45 * k, 930 - 110 * k)
        else:                              # 정답: 더 작게 왼쪽, 오른쪽에 칸별 개수
            k = ease((t - ans_at) / .3)
            place(.7 - .1 * k, 470 - 110 * k, 820 - 10 * k)
        by = 1130   # 아래 채널명·제목 자리(약 1350 이하)를 비워 둠
        if t < find:
            remain = find - t
            col = RED if remain <= 5 else YEL
            # 타이머는 제목 바로 아래(위쪽)로
            ty = 450
            d.text((90, ty), "세어 보기", font=F(44), fill=TXT, anchor="lm")
            d.text((W - 90, ty), f"{math.ceil(remain)}초", font=F(56), fill=col, anchor="rm")
            d.rounded_rectangle((90, ty + 40, W - 90, ty + 66), 13, fill="#333333")
            d.rounded_rectangle((90, ty + 40, 90 + max(26, (W - 180) * remain / find), ty + 66), 13, fill=col)
        elif t < ans_at:   # 좋아요·댓글 유도
            s_ = 1 + .05 * math.sin((t - find) * 2 * math.pi * 1.5)
            d.rounded_rectangle((60, by - 20, 880, by + 90), 55, fill=YEL)
            d.text((470, by + 35), "몇 개라고 생각하세요? 댓글로!", font=F(46), fill="#000", anchor="mm")
            d.rounded_rectangle((470 - 330 * s_, by + 115, 470 + 330 * s_, by + 215), 50 * s_, fill=RED)
            d.text((470, by + 165), "정답이 궁금하면 좋아요 꾹!", font=F(int(46 * s_)), fill="#fff", anchor="mm")
        else:              # 마지막 2초만 정답
            p = min(1, (t - ans_at) / .3)
            d.rounded_rectangle((140, by - 10, 800, by + 130), 70, fill=RED)
            d.text((470, by + 60), f"정답: {total}개", font=F(int(76 + 18 * (1 - p))), fill="#fff", anchor="mm")
            small = tv.resize((300, 300))
            fr.paste(small, (W - 340, 500))
            d.text((W - 190, 825), "위에서 본 칸별 개수", font=F(30), fill=SUB, anchor="mm")
        ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()
    os.remove(wav)
    print(f"완료: {out}  정답 {total}개\n{heights[::-1]}")


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, dft: type(dft)(a[a.index(k) + 1]) if k in a else dft
    render(a[0], opt("--seed", 3), opt("--size", 4), opt("--time", 15), opt("--max", 3))
