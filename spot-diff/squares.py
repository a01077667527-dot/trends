"""정사각형 개수 세기 롱폼 (1920x1080)

구성: 인사(7초) → [ROUND 카드 1.5초 → 세기 N초 → 정답 풀이 16초] × 문제 수 → 마무리(8초)
그림은 격자점 위의 선분 집합. 정사각형 수는 프로그램이 직접 셈 (네 변이 모두 그려진 것만).
도형 기호: ("g",x0,y0,x1,y1,step) 격자 / ("r",x0,y0,x1,y1) 테두리만 / ("c",[(x,y),...]) 칸 모음
사용법: python3 squares.py out/sq1 [--time 35]
"""
import math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw
from shorts import music, tone, SR
from longform import F, W, H, FPS, BLUE, YELLOW, RED, GREEN, INK, TOP, header, round_card, mascot

SIZE_COL = ["#e53935", "#1e88e5", "#43a047", "#fb8c00", "#8e24aa", "#00897b"]

PUZZLES = [  # 쉬운 것 → 조금 어려운 것
    [("g", 0, 0, 2, 2, 1)],
    [("g", 1, 1, 3, 3, 1), ("r", 0, 0, 4, 4)],
    [("c", [(0, 2), (0, 1), (1, 2), (0, 0), (1, 1), (2, 2)])],
    [("g", 0, 0, 3, 2, 1)],
    [("r", 0, 0, 2, 2), ("r", 1, 1, 3, 3), ("r", 2, 2, 4, 4), ("g", 1, 1, 3, 3, 1)],
    [("c", [(x, y) for x in range(3) for y in range(3) if (x, y) != (2, 0)])],
    [("g", 0, 0, 4, 4, 2), ("r", 1, 1, 3, 3)],
    [("g", 0, 0, 3, 3, 1)],
    [("g", 0, 0, 4, 3, 1)],
    [("g", 0, 0, 4, 4, 1)],
]


def segments(fig):
    H_, V_ = set(), set()          # 단위 선분: 가로 (x,y)->(x+1,y), 세로 (x,y)->(x,y+1)
    def rect(x0, y0, x1, y1):
        for x in range(x0, x1): H_.add((x, y0)); H_.add((x, y1))
        for y in range(y0, y1): V_.add((x0, y)); V_.add((x1, y))
    for p in fig:
        if p[0] == "r": rect(*p[1:5])
        elif p[0] == "g":
            _, x0, y0, x1, y1, st = p
            for x in range(x0, x1, st):
                for y in range(y0, y1, st): rect(x, y, x + st, y + st)
        else:
            for x, y in p[1]: rect(x, y, x + 1, y + 1)
    return H_, V_


def count(fig):
    H_, V_ = segments(fig)
    pts = [p for p in H_] + [(x + 1, y) for x, y in H_] + list(V_) + [(x, y + 1) for x, y in V_]
    mx, my = max(p[0] for p in pts), max(p[1] for p in pts)
    sq = []
    for k in range(1, max(mx, my) + 1):
        for x in range(0, mx - k + 1):
            for y in range(0, my - k + 1):
                if all((x + i, y) in H_ and (x + i, y + k) in H_ and (x, y + i) in V_ and (x + k, y + i) in V_
                       for i in range(k)):
                    sq.append((x, y, k))
    return sq, (H_, V_, mx, my)


def draw_fig(d, geo, cx, cy, box, lw=12):
    H_, V_, mx, my = geo
    u = box / max(mx, my)
    ox, oy = cx - mx * u / 2, cy - my * u / 2
    P = lambda x, y: (ox + x * u, oy + y * u)
    for x, y in H_: d.line([P(x, y), P(x + 1, y)], fill=INK, width=lw)
    for x, y in V_: d.line([P(x, y), P(x, y + 1)], fill=INK, width=lw)
    for x, y in set(H_) | {(x + 1, y) for x, y in H_} | set(V_) | {(x, y + 1) for x, y in V_}:
        X, Y = P(x, y); d.rectangle((X - lw / 2, Y - lw / 2, X + lw / 2 - 1, Y + lw / 2 - 1), fill=INK)
    return P


def size_name(sizes, si):
    if sizes == list(range(1, len(sizes) + 1)) and len(sizes) > 3:
        return f"{sizes[si]}×{sizes[si]} 크기"
    return {2: ["작은 사각형", "큰 사각형"], 3: ["작은 사각형", "중간 사각형", "큰 사각형"]}.get(
        len(sizes), [f"{k}×{k} 크기" for k in sizes])[si]


def intro_frame(t, n):
    fr = Image.new("RGB", (W, H), "#fff3dc"); d = ImageDraw.Draw(fr)
    d.rectangle((0, 0, W, 300), fill=GREEN)
    d.text((W // 2, 110), "안녕하세요! 두뇌 건강 강화 프로젝트입니다", font=F(70), fill="#fff", anchor="mm")
    d.text((W // 2, 215), f"오늘은 정사각형 세기 {n}문제!", font=F(62), fill="#ffe3a3", anchor="mm")
    # 규칙 설명: 2x2 격자 → 작은 것 4 + 큰 것 1
    geo = count([("g", 0, 0, 2, 2, 1)])[1]
    P = draw_fig(d, geo, 430, 660, 360, 10)
    if t > 2.5:
        k = int((t - 2.5) / 0.6)
        if k < 4:
            x, y = k % 2, k // 2
            d.rectangle((*P(x, y), *P(x + 1, y + 1)), outline=RED, width=14)
        else:
            d.rectangle((*P(0, 0), *P(2, 2)), outline=BLUE, width=16)
    d.text((1230, 470), "작은 칸만 세면 안 돼요!", font=F(70), fill=INK, anchor="mm")
    d.text((1230, 580), "큰 정사각형도 모두 세어 보세요", font=F(60), fill=INK, anchor="mm")
    if t > 5:
        d.text((1230, 720), "4 + 1 = 5개", font=F(96), fill=RED, anchor="mm")
    d.text((W // 2, 990), "구독 · 좋아요 · 알림 설정 부탁드려요!", font=F(50), fill="#6b5a4a", anchor="mm")
    return fr


def ending_frame(t, n):
    fr = Image.new("RGB", (W, H), GREEN); d = ImageDraw.Draw(fr)
    m, mask = mascot(320); fr.paste(m, (W // 2 - 160, 90), mask)
    d.text((W // 2, 520), "오늘도 수고 많으셨어요!", font=F(96), fill="#fff", anchor="mm")
    d.text((W // 2, 650), f"{n}문제 중 몇 문제 맞히셨나요? 댓글로 알려주세요", font=F(58), fill="#ffe3a3", anchor="mm")
    s = 1 + 0.06 * math.sin(t * 2 * math.pi * 1.4); bw, bh = 700 * s, 130 * s
    d.rounded_rectangle((W / 2 - bw / 2, 800 - bh / 2, W / 2 + bw / 2, 800 + bh / 2), bh / 2, fill=RED)
    d.text((W / 2, 800), "구독하고 내일 또 만나요!", font=F(int(60 * s)), fill="#fff", anchor="mm")
    return fr


def thumb(out_dir, n):
    th = Image.new("RGB", (1280, 720), "#fff8e8"); d = ImageDraw.Draw(th)
    d.rectangle((0, 0, 1280, 150), fill="#8b1a1a")
    d.text((640, 75), "정사각형은 모두 몇 개?", font=F(86), fill=YELLOW, anchor="mm", stroke_width=7, stroke_fill="#000")
    geo = count([("g", 0, 0, 3, 3, 1)])[1]
    draw_fig(d, geo, 330, 440, 460, 14)
    d.text((900, 330), "9개라고", font=F(92), fill=INK, anchor="mm")
    d.text((900, 450), "하셨다면…", font=F(92), fill=INK, anchor="mm")
    d.text((900, 590), "틀렸어요!", font=F(110), fill=RED, anchor="mm", stroke_width=6, stroke_fill="#fff")
    d.rounded_rectangle((1090, 165, 1265, 235), 18, fill=BLUE)
    d.text((1177, 200), f"{n}문제", font=F(46), fill="#fff", anchor="mm")
    th.save(f"{out_dir}/thumbnail.png")


def render(out_dir, puzzles=PUZZLES, find=35, bgm="musicbox"):
    os.makedirs(out_dir, exist_ok=True)
    probs = [count(p) for p in puzzles]; n = len(probs)
    INTRO, CARD, ANS, END = 7.0, 1.5, 16.0, 8.0
    seg = CARD + find + ANS; total = INTRO + n * seg + END
    print("정답:", [len(s) for s, _ in probs], f"총 {total/60:.1f}분")

    plan = []  # 문제별 (각 사각형 표시 시각 목록)
    for sq, _ in probs:
        dt = min(0.8, 11.5 / len(sq)); plan.append([1.2 + k * dt for k in range(len(sq))])

    a = np.zeros(int(SR * (total + 1)))
    def put(at, sig):
        i = int(at * SR); j = min(len(a), i + len(sig))
        if j > i: a[i:j] += sig[: j - i]
    chime = lambda: np.concatenate([tone([1047, 2094], .25, .15), tone([1319, 2638], .6, .3)])
    put(0.3, chime())
    for i, (sq, _) in enumerate(probs):
        s0 = INTRO + i * seg
        put(s0, np.concatenate([tone([784, 1568], .15, .1, .4), tone([1047, 2094], .5, .25, .4)]))
        put(s0 + CARD, chime())
        for s in range(int(find) - 5, int(find)):
            put(s0 + CARD + s, tone([1200 if s < find - 1 else 1600], .08, .03, .35))
        ra = s0 + CARD + find
        for k, f in enumerate([523, 659, 784]): put(ra + k * .12, tone([f, f * 2], .4, .2, .35))
        for k, tt in enumerate(plan[i]):
            put(ra + tt, tone([880 + 40 * min(k, 20)], .12, .06, .25))
        put(ra + 13.3, np.concatenate([tone([1319, 2637], .3, .2, .45), tone([1568, 3136], .9, .4, .45)]))
    put(total - END, chime())
    m = music(total, bgm); a[: len(m)] += m / np.abs(m).max() * np.abs(a).max() * .3
    wav = f"{out_dir}/_a.wav"
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((a / np.abs(a).max() * .7 * 32767).astype(np.int16).tobytes())
    thumb(out_dir, n)

    out = f"{out_dir}/long.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264",
                           "-preset", "veryfast", "-crf", "22", "-tune", "stillimage", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    BG = "#fffdf6"
    finds, bases = [], []
    for sq, geo in probs:
        fr = Image.new("RGB", (W, H), BG); draw_fig(ImageDraw.Draw(fr), geo, W // 2, TOP + 457, 760); finds.append(fr)
        fr = Image.new("RGB", (W, H), BG); P = draw_fig(ImageDraw.Draw(fr), geo, 600, TOP + 457, 700); bases.append((fr, P))
    cards = [round_card(i + 1, n) for i in range(n)]
    for k in range(int(total * FPS)):
        t = k / FPS
        if t < INTRO: fr = intro_frame(t, n)
        elif t >= total - END: fr = ending_frame(t - (total - END), n)
        else:
            i = min(n - 1, int((t - INTRO) // seg)); tt = t - INTRO - i * seg
            sq, geo = probs[i]
            if tt < CARD: fr = cards[i]
            elif tt < CARD + find:
                fr = finds[i].copy(); header(ImageDraw.Draw(fr), i + 1, "정사각형은 모두 몇 개일까요?", CARD + find - tt, find)
            else:
                ta = tt - CARD - find
                base, P = bases[i]; fr = base.copy(); d = ImageDraw.Draw(fr, "RGBA")
                header(d, i + 1, "정답 풀이")
                shown = sum(1 for x in plan[i] if x <= ta)
                sizes = sorted({s[2] for s in sq})
                if 0 < shown and ta < 13.3:
                    x, y, kk = sq[shown - 1]; col = SIZE_COL[sizes.index(kk) % 6]
                    rgb = tuple(int(col[j:j + 2], 16) for j in (1, 3, 5))
                    d.rectangle((*P(x, y), *P(x + kk, y + kk)), fill=rgb + (60,))
                    d.rectangle((*P(x, y), *P(x + kk, y + kk)), outline=col, width=16)
                # 오른쪽 집계판
                d.rounded_rectangle((1110, 230, 1850, 1040), 30, fill="#fff3dc", outline="#e0cfa8", width=4)
                yy = 300
                for si, kk in enumerate(sizes):
                    c = sum(1 for s in sq[:shown] if s[2] == kk)
                    tot = sum(1 for s in sq if s[2] == kk)
                    col = SIZE_COL[si % 6]
                    d.rounded_rectangle((1160, yy - 38, 1236, yy + 38), 10, outline=col, width=8)
                    d.text((1270, yy), size_name(sizes, si), font=F(56), fill=INK, anchor="lm")
                    d.text((1800, yy), f"{c}개" if c else "", font=F(64), fill=col, anchor="rm")
                    yy += 110
                if ta >= 13.3:
                    parts = " + ".join(str(sum(1 for s in sq if s[2] == kk)) for kk in sizes)
                    d.text((1480, 820), parts + " =", font=F(64 if len(parts) < 14 else 52), fill=INK, anchor="mm")
                    pop = 1 + 0.25 * max(0.0, 1 - (ta - 13.3) / 0.3)
                    d.rounded_rectangle((1200, 880, 1760, 1000), 60, fill=RED)
                    d.text((1480, 940), f"정답 {len(sq)}개", font=F(int(76 * pop)), fill="#fff", anchor="mm")
        ff.stdin.write(fr.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print("완료:", out)


if __name__ == "__main__":
    a = sys.argv[1:]
    find = int(a[a.index("--time") + 1]) if "--time" in a else 35
    if a and a[0] == "--check":
        for p in PUZZLES: print(len(count(p)[0]))
    else:
        render(a[0], find=find)
