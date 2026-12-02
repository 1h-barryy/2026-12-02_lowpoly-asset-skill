"""Make a clean RGBA matte from a reference crop on a dark sheet background.
Flood-fills background from the crop border by colour distance, keeps the largest-connected
foreground; optionally erases rows below a cut. Prints the width profile (10 bands).
  python tools/make_matte.py in.png out.png [tol=22] [keep_bottom_rows_cut=0]"""
import sys
from collections import deque
from PIL import Image


def main(src, dst, tol=22.0, cut=0):
    im = Image.open(src).convert("RGB")
    W, H = im.size
    px = im.load()
    bg = [[False] * W for _ in range(H)]
    q = deque()
    for x in range(W):
        q.append((x, 0)); q.append((x, H - 1))
    for y in range(H):
        q.append((0, y)); q.append((W - 1, y))
    seedc = px[1, 1]
    while q:
        x, y = q.popleft()
        if x < 0 or y < 0 or x >= W or y >= H or bg[y][x]:
            continue
        c = px[x, y]
        # background is the dark navy of the sheet; compare against the local seed colour
        d = sum((c[i] - seedc[i]) ** 2 for i in range(3)) ** 0.5
        if d > tol:
            continue
        bg[y][x] = True
        q.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    # largest 4-connected foreground component only
    lab = [[-1] * W for _ in range(H)]
    best, best_n, k = -1, 0, 0
    for y0 in range(H - cut):
        for x0 in range(W):
            if bg[y0][x0] or lab[y0][x0] >= 0:
                continue
            n = 0
            q = deque([(x0, y0)])
            lab[y0][x0] = k
            while q:
                x, y = q.popleft()
                n += 1
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < W and 0 <= ny < H - cut and not bg[ny][nx] and lab[ny][nx] < 0:
                        lab[ny][nx] = k
                        q.append((nx, ny))
            if n > best_n:
                best, best_n = k, n
            k += 1
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    o = out.load()
    for y in range(H - cut):
        for x in range(W):
            if lab[y][x] == best:
                r, g, b = px[x, y]
                o[x, y] = (r, g, b, 255)
    out.save(dst)
    rows = [y for y in range(H) if any(o[x, y][3] for x in range(W))]
    cols = [x for x in range(W) if any(o[x, y][3] for y in range(H))]
    t, b, l, r = rows[0], rows[-1], cols[0], cols[-1]
    w, h = r - l + 1, b - t + 1
    print("bbox", (l, t, r, b), "w", w, "h", h, "h/w %.3f" % (h / w))
    for i in range(10):
        y = t + int((i + 0.5) * h / 10)
        xs = [x for x in range(W) if o[x, y][3]]
        if xs:
            print("band %d  y%.2f  left %.2f right %.2f width %.2f" % (
                i, 1 - (y - t) / h, (xs[0] - l) / w, (xs[-1] - l) / w, (xs[-1] - xs[0] + 1) / w))


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], float(a[2]) if len(a) > 2 else 22.0, int(a[3]) if len(a) > 3 else 0)
