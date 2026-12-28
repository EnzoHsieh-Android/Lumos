"""離線判定:拿蒐集到的證據,用三種做法各自判。只用設計對照表與正確版的圖,不讀題目。
甲 table_check:設計對照表。乙 crop_check:重要元件裁圖。現況 now_check:文字流程加整張截圖。
每個發現是 {"node","field","msg"};判不出的另外列在 unknown,不當成通過、也不當成抓到。"""

import json
import math
import re

from PIL import Image, ImageChops

FAR = (0.1 * (255**2 * 3) ** 0.5) ** 2  # Lumos 現行比圖算法:逐點色差容許 10%
RED = 99.5


def load(path):
    e = json.load(open(f"{path}/nodes.json"))
    e["img"] = Image.open(f"{path}/shot.png").convert("RGB")
    return e


def same(a, b):
    """相同度(百分比)與最大尺寸差;尺寸不同回 None(工具也是直接失敗)。"""
    if a.size != b.size:
        return None
    n = sum(x * x + y * y + z * z > FAR for x, y, z in zip(*[c.tobytes() for c in ImageChops.difference(a, b).split()]))
    return 100 - 100 * n / (a.width * a.height)


def cut(e, f, m=0):
    s, i = e["scale"], e["img"]

    def q(v, hi):
        return min(hi, max(0, round(v * s)))

    box = (q(f[0] - m, i.width), q(f[1] - m, i.height), q(f[0] + f[2] + m, i.width), q(f[1] + f[3] + m, i.height))
    return i.crop(box) if box[2] > box[0] and box[3] > box[1] else None


# ---------- 乙 ----------
def crop_check(e, base, plan, th=RED):
    out = []
    for k, m in plan.items():
        if e["platform"] == "android":  # Roborazzi 自己判的結果
            r = e["crops"].get(k)
            key = {99: "0.01", 99.5: "0.005", 99.9: "0.001"}[th]
            if r in ("缺", "看不到"):
                v = None if base["crops"].get(k) == r else r
            elif r == "沒標準圖" and base["crops"].get(k) in ("缺", "看不到"):
                v = None  # 正確版在這個情境看不到它,本來就不會有標準圖
            elif r == "新存" and e is base:
                v = None  # 正確版第一次存圖
            elif not isinstance(r, dict) or r[key].startswith("error"):
                raise SystemExit(f"裁圖比沒有可信的結果,不判: {k} {r}(正確版 {base['crops'].get(k)})")
            else:
                v = "不同" if r[key] == "red" else None
        else:
            a, b = (x["nodes"].get(k) for x in (base, e))
            if not a:
                continue
            A, B = cut(base, a["frame"], m), b and cut(e, b["frame"], m)
            if A is None:
                continue
            q = same(A, B) if B else None
            v = None if q is not None and q >= th else "缺" if not b else "看不到" if not B else "尺寸不同" if q is None else f"相同度 {q:.2f}"
        if v:
            out.append({"node": k, "field": "crop", "msg": v})
    return out


# ---------- 現況 ----------
def visible_texts(e):
    return [t for n in e["nodes"].values() for t in (n.get("text"), n.get("label")) if t]


def now_check(e, base, table, cfg, state):
    out, (frame, _) = [], cfg["states"][state]
    T = visible_texts(e)
    F = table["frames"]
    N = F[frame]
    _W, H = N["screen"]["box"][2:]
    must = {c["text"] for c in N.values() if c.get("text") and not c["sample"] and c["box"][1] < H}
    ban = {c["text"] for f in F.values() for c in f.values() if c.get("text") and not c["sample"]} - {c["text"] for c in N.values() if c.get("text")}
    out += [{"node": None, "field": "flow", "msg": f"少了「{x}」"} for x in sorted(must) if x not in T]
    out += [{"node": None, "field": "flow", "msg": f"不該出現「{x}」"} for x in sorted(ban) if x in T]
    out += expect_check(e, cfg, state)
    A, B = ("screen" in x["nodes"] and cut(x, x["nodes"]["screen"]["frame"]) for x in (base, e))
    q = same(A, B) if A and B else None
    if q is None or q < RED:
        out.append({"node": None, "field": "shot", "msg": f"整張相同度 {q if q is None else round(q, 2)}"})
    return out


def expect_check(e, cfg, state):
    out = []
    for k, want in cfg.get("expect", {}).get(state, {}).items():
        n = e["nodes"].get(k)
        for f, v in want.items():
            if not n or n.get(f) != v:
                out.append({"node": k, "field": f, "msg": f"{f} 應為 {v},實際 {n and n.get(f)}"})
    return out


# ---------- 甲 ----------
TOL, TOLC = 1.34, 3  # 1 點加 3 倍螢幕的 1 個像素(取整);顏色每色 3/255


def table_check(e, table, cfg, state):
    frame, mode = cfg["states"][state]
    D = table["frames"][frame]
    E = e["nodes"]
    big = e["fontScale"] > 1.3
    out, unk = [], []
    img, s = e["img"], e["scale"]
    other = {k for f in table["frames"].values() for k in f}

    def red(k, f, m):
        return out.append({"node": k, "field": f, "msg": f"{m}(設計節點 {D[k]['figma']})" if k in D else m})

    def dunno(k, f, m):
        return unk.append({"node": k, "field": f, "msg": m})

    def px(x, y):
        return img.getpixel((min(img.width - 1, max(0, int(x * s))), min(img.height - 1, max(0, int(y * s)))))

    def near(a, b, t=TOLC):
        return all(abs(p - q) <= t for p, q in zip(a, b))

    if "screen" not in E:
        return [{"node": "screen", "field": "missing", "msg": "找不到畫面"}], []
    SX, SY, SW, SH = E["screen"]["frame"]
    inset = cfg.get("insetTop", {}).get(e["platform"], 0)
    SY += inset
    SH -= inset  # 舊畫面的背景延伸到安全區
    DW, _DH = D["screen"]["box"][2:]
    wide = abs(SW - DW) > 0.5  # 換寬度:只看邊距,不看寬

    def shown(k, src, get):  # 被每一層容器裁過之後還看得到的框
        x0, y0, x1, y1 = -1e9, -1e9, 1e9, 1e9
        q = k
        while q:
            if q in src:
                a, b, w, h = get(q)
                x0, y0, x1, y1 = max(x0, a), max(y0, b), min(x1, a + w), min(y1, b + h)
            q = D[q]["parent"]
        return [x0, y0, max(0, x1 - x0), max(0, y1 - y0)]

    dbox, ebox = lambda k: D[k]["box"], lambda k: E[k]["frame"]
    dv = {k: shown(k, D, dbox) for k in D}

    def area(b):
        return b[2] * b[3]

    full = {k: area(dv[k]) >= 0.98 * area(dbox(k)) for k in D}

    def row(k):
        return re.match(r"[a-zA-Z]+\d+", k)

    present = [k for k in D if k in E and k != "screen"]
    # 有沒有
    for k in D:
        if k in E or k == "screen":
            continue
        if area(dv[k]) < 0.5 * area(dbox(k)):
            continue  # 設計稿裡被捲出去的不要求
        if big and row(k):
            continue  # 字放大後清單會往下推
        if D[k]["parent"] and D[k]["parent"] not in E and D[k]["parent"] != "screen":
            continue  # 父層已經報了
        tap = next(
            (q for q in [D[k]["parent"], D.get(D[k]["parent"], {}).get("parent")] if (q and D[q].get("tap") is not None) or (q and "enabled" in D[q])), None
        )
        if e["platform"] == "ios" and tap in E:
            dunno(k, "missing", "系統把按鈕裡的東西併掉,讀不到")
            continue
        red(k, "missing", "少了這個元件")
    for k in E:
        if k not in D and k in other and not (row(k) and any(row(x) and x.split(".")[-1] == k.split(".")[-1] for x in D)):
            red(k, "extra", "這個情境不該有這個元件")
        if E[k].get("dup"):
            red(k, "extra", "出現兩次")

    # 文字
    def money(t):
        return re.sub(r"\d+", "", re.sub(r"(?<!\d)\d{1,3}(,\d{3})*(?![\d,])", "#", t))

    for k in present:
        c, v = D[k], E[k]
        if c["type"] != "TEXT":
            continue
        got, want = v.get("text"), c["text"]
        if not c["sample"]:
            if got != want:
                red(k, "text", f"文字「{got}」應為「{want}」")
        elif got is None:
            red(k, "text", "沒有文字")
        elif re.search(r"[$¥€]\s?\d", want) and money(got) != money(want):
            red(k, "text", f"金額格式「{got}」跟「{want}」不同")
        lim = c.get("maxLines")
        if "truncated" in v:
            t = v["truncated"]
        elif "wrapHeight" in v:
            t = not (v["frame"][3] < 1.6 * v["one"][1] and v["frame"][2] >= v["one"][0] - slack(v)) and v["wrapHeight"] > v["frame"][3] + max(
                3, 0.25 * v["one"][1]
            )
        else:
            t = False
        if t and not (lim and (v.get("lines") or round(v["frame"][3] / v["one"][1])) >= min(lim, 99)):
            red(k, "truncated", "文字被截")
        if (
            big
            and not v.get("synth")
            and "one" not in v
            and v["frame"][3] < 1.3 * c["lineHeight"] * (v.get("lines", 1) / max(1, round(c["box"][3] / c["lineHeight"])))
        ):
            red(k, "scale", "使用者放大字級時這行沒有跟著放大")
        if big and "one" in v and v["frame"][3] < 0.8 * v["one"][1]:
            red(k, "scale", "使用者放大字級時這行沒有跟著放大")
    # 字級、字重、行高、刪除線
    lines = {}
    for k in present:
        c, v = D[k], E[k]
        if c["type"] != "TEXT":
            continue
        dl = max(1, round(c["box"][3] / c["lineHeight"]))
        el = v.get("lines") or (max(1, round(v["frame"][3] / max(1, v["one"][1]))) if "one" in v else dl)
        lines[k] = (dl, el)
        if "fontSize" in v:
            if abs(v["fontSize"] - c["fontSize"]) > 0.1:
                red(k, "fontSize", f"字級 {v['fontSize']} 應為 {c['fontSize']}")
            if v["fontWeight"] != c["fontWeight"]:
                red(k, "fontWeight", f"字重 {v['fontWeight']} 應為 {c['fontWeight']}")
            if "lineHeight" not in v:
                dunno(k, "lineHeight", "行高沒有寫明")
            elif abs(v["lineHeight"] - c["lineHeight"]) > 0.1:
                red(k, "lineHeight", f"行高 {v['lineHeight']} 應為 {c['lineHeight']}")
        elif "one" in v and not big:
            if el == 1 and v["frame"][2] < v["one"][0] - slack(v) and not v.get("synth"):
                red(k, "fontSize", f"文字寬 {v['frame'][2]:.1f} 應為 {v['one'][0]:.1f}(字級或字重不同)")
            elif el == 1 and not v.get("synth"):
                ink_width(k, c, v, e, red, dunno)
            if el > 1 and abs(v["frame"][3] - el * c["lineHeight"]) > 2 + el * 0.5:
                dunno(k, "lineHeight", f"多行高 {v['frame'][3]:.1f},推不出行高")
        elif v.get("synth") and not big:
            ink_width(k, c, v, e, red, dunno)
        if c["strike"] != v.get("strike", c["strike"]):
            red(k, "strike", f"刪除線應為{'有' if c['strike'] else '沒有'}")
        elif "strike" not in v and area(dv[k]) and not big:
            has = struck(e, v["frame"])
            if has != c["strike"] and not v.get("synth"):
                red(k, "strike", f"刪除線應為{'有' if c['strike'] else '沒有'}")
    # 顏色、外框、圓角
    kids = {k: [q for q in present if D[q]["parent"] == k] for k in ["screen", *present]}

    def under(k):  # 底下最近一層單色背景
        q = D[k]["parent"]
        while q and "bg" not in D[q] and not D[q].get("picture"):
            q = D[q]["parent"]
        return q

    def solid(k):  # 疊過透明度後的底色;判不出回 None
        c = D[k]
        if c.get("picture"):
            return None
        q = under(k)
        base = solid(q) if q else [255, 255, 255]
        if "bg" not in c:
            return base
        a = c["bg"][mode][3] * c.get("opacity", 1)
        return c["bg"][mode][:3] if a >= 0.999 else base and [round(x * a + y * (1 - a)) for x, y in zip(c["bg"][mode], base)]

    for k in ["screen", *present]:
        c, v = D[k], E[k]
        vis = shown(k, E, ebox)
        x, y, w, h = vis
        if c.get("minTap") and full[k]:
            fw, fh = v["frame"][2:]
            if min(c["box"][2:]) < c["minTap"]:
                dunno(k, "tap", "設計稿的框本來就小於最小點擊區,外擴的點擊範圍量不到")
            elif min(fw, fh) < c["minTap"] - 0.1:
                red(k, "tap", f"點擊區 {fw:.0f}x{fh:.0f} 小於 {c['minTap']}")
        if "label" in c:
            want = re.sub(r"\{(.+?)\}", lambda m: str(E.get(m[1], {}).get("text") or E.get(m[1], {}).get("label")), c["label"])
            if (v.get("label") or v.get("text")) != want:
                red(k, "label", f"讀屏名稱「{v.get('label')}」應為「{want}」")
        if "enabled" in c and "enabled" in v and v["enabled"] != c["enabled"]:
            red(k, "enabled", "應該停用" if not c["enabled"] else "應該按得下去")
        if w < 3 or h < 3:
            continue
        for ic in c.get("icons", []) if full[k] and not big else []:
            q = k if "bg" in c else under(k)
            bg = solid(q) if q else None
            r0 = ic["rel"]
            want = ic["color"][mode][:3]
            if bg is None or c.get("opacity", 1) < 1:
                dunno(k, "icon", "圖示的底不是單色,量不到顏色")
                continue
            r = ink(e, [v["frame"][0] + r0[0], v["frame"][1] + r0[1], r0[2], r0[3]], bg, want)
            if r is not True:
                red(k, "icon", f"圖示顏色 {'看不到' if r == 'none' else r} 應為 {want}({ic['color']['token']})")
        if c["type"] == "TEXT" and not (full[k] and area(vis) >= 0.9 * area(v["frame"])):
            continue  # 只露出一截的字量不到顏色
        if c["type"] == "TEXT" and "color" in c:
            q = under(k) if "bg" not in c else k
            bg = solid(q) if q else None
            a = c["color"][mode][3] * c.get("opacity", 1)
            if a >= 0.999 and "color" in v:
                if not near(v["color"][:3], c["color"][mode][:3]) or v["color"][3] < 250:
                    red(k, "color", f"文字色 {v['color']} 應為 {c['color'][mode]}({c['color']['token']})")
            if bg is None:
                dunno(k, "color", "背景不是單色,取不到文字色") if "color" not in v else None
            else:
                want = [round(p * a + z * (1 - a)) for p, z in zip(c["color"][mode], bg)]
                r = ink(e, vis, bg, want)
                if r == "none":
                    red(k, "color", f"看不到文字(應為 {want})")
                elif r is not True and "color" not in v:
                    red(k, "color", f"文字色約 {r} 應為 {want}({c['color']['token']})")
                elif r is not True and max(abs(p - z) for p, z in zip(r, want)) > 60:
                    red(k, "color", f"畫出來的文字色約 {r} 應為 {want}")
        elif "bg" in c or c.get("stroke"):
            free = [(x + w * i / 24, y + h * j / 24) for i in range(1, 24) for j in range(1, 24)]
            holes = [ebox(q) for q in E if q != k and q in D and inside(q, k, D)]
            over = [ebox(q) for q in present if D[q]["parent"] == c["parent"] and q != k and list(D).index(q) > list(D).index(k)]
            m = min(4, w / 6, h / 6)
            free = [
                p
                for p in free
                if x + m < p[0] < x + w - m
                and y + m < p[1] < y + h - m
                and not any(a - 1 <= p[0] <= a + W + 1 and b - 1 <= p[1] <= b + H + 1 for a, b, W, H in holes + over)
            ]
            if "bg" in c:
                want = solid(k)
                if not free:
                    dunno(k, "bg", "沒有露出來的底")
                elif want:
                    cnt = {}
                    for p in free:
                        q = px(*p)
                        cnt[q] = cnt.get(q, 0) + 1
                    got = max(cnt, key=cnt.get)
                    if not near(got, want):
                        red(k, "bg", f"底色 {got} 應為 {want}({c['bg']['token']})")
            if c.get("stroke") and full[k]:
                got = [px(x + min(c["stroke"]["width"], 9) / 2, y + h / 2), px(x + w / 2, y + min(c["stroke"]["width"], 9) / 2)]
                if not any(near(g, c["stroke"][mode], 12) for g in got):
                    red(k, "stroke", f"外框 {got[0]} 應為 {c['stroke'][mode][:3]}")
        if c.get("radius") and full[k] and k != "screen" and abs(w - v["frame"][2]) < 1 and abs(h - v["frame"][3]) < 1:
            want = min(c["radius"], dbox(k)[2] / 2, dbox(k)[3] / 2)
            lim = min(w, h) / 2
            got = corner(px, x, y, w, h, s, c)
            if got is None:
                dunno(k, "radius", "角落內外同色,量不到圓角")
            elif abs(got - min(want, lim)) > max(2, 0.2 * want):
                red(k, "radius", f"圓角約 {got:.0f} 應為 {want:.0f}")
    # 位置與間距:跟同一層的左鄰、上鄰比;沒有鄰居就跟父層的邊比
    if abs(e["fontScale"] - 1) < 0.01:  # 字級被放大過就不比絕對位置與大小

        def same_lines(k):
            return all(lines[q][0] == lines[q][1] for q in lines if q == k or inside(q, k, D))

        def norm(k, src):  # 單行文字上下對中心,免得字型行框不同被當成差異
            b = list((dbox if src == "d" else ebox)(k))
            if src == "e" and k in lines and lines[k][0] == lines[k][1]:
                b[1] += (b[3] - dbox(k)[3]) / 2
                b[3] = dbox(k)[3]
            return b

        def synth(k):
            return E[k].get("synth")

        for k in present:
            if synth(k) or not full[k]:
                continue
            p = D[k]["parent"]
            sib = [q for q in D if D[q]["parent"] == p and q != k and q in E and not synth(q)]
            c = D[k]
            dk, ek, dp, ep = norm(k, "d"), norm(k, "e"), dbox(p), ebox(p)
            if p == "screen":
                ep = [SX, SY, SW, SH]

            def ov(a, b, i):
                return min(a[i] + a[i + 2], b[i] + b[i + 2]) - max(a[i], b[i]) > 1

            up = [q for q in sib if ov(norm(q, "d"), dk, 0) and norm(q, "d")[1] + norm(q, "d")[3] <= dk[1] + 1]
            dn = [q for q in sib if ov(norm(q, "d"), dk, 0) and norm(q, "d")[1] >= dk[1] + dk[3] - 1]
            lf = [q for q in sib if ov(norm(q, "d"), dk, 1) and norm(q, "d")[0] + norm(q, "d")[2] <= dk[0] + 1]
            rt = [q for q in sib if ov(norm(q, "d"), dk, 1) and norm(q, "d")[0] >= dk[0] + dk[2] - 1]
            text = c["type"] == "TEXT"
            # 上下
            if up:
                q = max(up, key=lambda q: norm(q, "d")[1] + norm(q, "d")[3])
                a = dk[1] - norm(q, "d")[1] - norm(q, "d")[3]
                b = ek[1] - norm(q, "e")[1] - norm(q, "e")[3]
                if (same_lines(q) and same_lines(k)) or abs(a - b) <= TOL:
                    if abs(a - b) > TOL:
                        red(k, "gapTop", f"跟上面 {q} 的距離 {b:.1f} 應為 {a:.1f}")
                else:
                    dunno(k, "gapTop", "行數跟設計稿不同,不比間距")
            elif full[k] and dk[1] >= dp[1] and (not dn or dk[1] - dp[1] < dp[1] + dp[3] - dk[1] - dk[3]) and same_lines(p):
                a, b = dk[1] - dp[1], ek[1] - ep[1]
                if abs(a - b) > TOL:
                    red(k, "padTop", f"離 {p} 上緣 {b:.1f} 應為 {a:.1f}")
            if not dn and full[p] and same_lines(p) and p != "screen":
                a, b = dp[1] + dp[3] - dk[1] - dk[3], ep[1] + ep[3] - ek[1] - ek[3]
                if abs(a - b) > TOL and abs(dk[1] - dp[1] - (ek[1] - ep[1])) > TOL:
                    red(k, "padBottom", f"離 {p} 下緣 {b:.1f} 應為 {a:.1f}")
            # 左右:文字框寬度各平台不同,只看對齊的那一側;元件看兩側
            dl, el = dk[0] - dp[0], ek[0] - ep[0]
            dr, er = dp[0] + dp[2] - dk[0] - dk[2], ep[0] + ep[2] - ek[0] - ek[2]

            def bad(a, b):
                return abs(a - b) > TOL

            if lf:
                q = max(lf, key=lambda q: norm(q, "d")[0] + norm(q, "d")[2])
                a = dk[0] - norm(q, "d")[0] - norm(q, "d")[2]
                b = ek[0] - norm(q, "e")[0] - norm(q, "e")[2]
                if bad(a, b) and (D[q]["type"] != "TEXT" or bad(dr, er)) and (not text or c["align"] == "LEFT" or bad(dr, er)):
                    red(k, "gapLeft", f"跟左邊 {q} 的距離 {b:.1f} 應為 {a:.1f}")
            elif text and c["align"] == "CENTER":
                if not wide and abs(dl + dk[2] / 2 - el - ek[2] / 2) > TOL + 0.5:
                    red(k, "padLeft", f"水平置中偏了 {el + ek[2] / 2 - dl - dk[2] / 2:.1f}")
            elif text and c["align"] == "RIGHT":
                if bad(dr, er):
                    red(k, "padRight", f"離 {p} 右緣 {er:.1f} 應為 {dr:.1f}")
            elif bad(dl, el) and not (wide and not bad(dr, er)):
                red(k, "padLeft", f"離 {p} 左緣 {el:.1f} 應為 {dl:.1f}")
            if not text and not rt and bad(dr, er) and not has_text(k, D):
                red(k, "padRight", f"離 {p} 右緣 {er:.1f} 應為 {dr:.1f}") if not (wide and not bad(dl, el) and not bad(dk[2], ek[2])) else None
            if not text and not rt and has_text(k, D) and bad(dr, er) and bad(dl, el):
                red(k, "padRight", f"離 {p} 右緣 {er:.1f} 應為 {dr:.1f}")
            # 大小
            if not text:
                if bad(dk[3], ek[3]) and same_lines(k):
                    red(k, "height", f"高 {ek[3]:.1f} 應為 {dk[3]:.1f}")
                fill = abs(dl + dr + dk[2] - dp[2]) < 0.1 and not lf and not rt
                if bad(dk[2], ek[2]) and not wide and (not has_text(k, D) or fill):
                    red(k, "width", f"寬 {ek[2]:.1f} 應為 {dk[2]:.1f}")
    # 重疊、跑出畫面
    leaf = [k for k in present if not kids[k] and not E[k].get("synth") and area(shown(k, E, ebox)) > 4]

    def lap(a, b):
        return min(min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]), min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))

    for i, a in enumerate(leaf):
        A = shown(a, E, ebox)
        for b in leaf[i + 1 :]:
            if lap(A, shown(b, E, ebox)) > max(2, 0.2 * min(A[3], shown(b, E, ebox)[3])) and lap(dbox(a), dbox(b)) <= 1:
                red(b, "overlap", f"跟 {a} 疊在一起")
        f = ebox(a)
        if f[0] < SX - 1 or f[0] + f[2] > SX + SW + 1:
            red(a, "offscreen", "超出畫面左右")
    out += expect_check(e, cfg, state)
    return out, unk


def inside(q, k, D):
    q = D[q]["parent"]
    while q:
        if q == k:
            return True
        q = D[q]["parent"]
    return False


def slack(v):
    return max(1, 0.025 * v["one"][0])  # iOS 中文夾數字量到的寬跟算的會差到 1.8%;字級差 1 至少差 4%


def has_text(k, D):
    return any(D[q]["type"] == "TEXT" and inside(q, k, D) for q in D)


def pixels(e, f):
    c = cut(e, f)
    return (c, c.load()) if c else (None, None)


def ink(e, f, bg, want):
    """文字色:細字邊緣會跟底色混,所以離底色最遠的那些點只要落在 底色→標準色 的線上、而且夠靠近標準色就算對。回 True、'none' 或量到的顏色。"""
    c, _ = pixels(e, f)
    if not c:
        return "none"
    cols = sorted((sum((a - b) ** 2 for a, b in zip(p, bg)), p) for _, p in (c.getcolors(1 << 24) or []))
    if not cols or cols[-1][0] < 300:
        return "none"
    [p for q, p in cols if q >= 0.9 * cols[-1][0]]
    got = cols[-1][1]
    v = [w - b for w, b in zip(want, bg)]
    L = sum(x * x for x in v)
    if L < 300:
        return True
    t = sum((p - b) * x for p, b, x in zip(got, bg, v)) / L
    off = max(abs(p - b - t * x) for p, b, x in zip(got, bg, v))
    return True if 0.85 <= t <= 1.03 and off <= 6 else got


def ink_width(k, c, v, e, red, dunno):
    """iOS 量不到字級:畫面上墨跡的寬,跟同一段字用設計字級算出來的寬比(文字框可能比字寬)。"""
    if "one" not in v:
        dunno(k, "fontSize", "按鈕併掉的文字,量不到字級")
        return
    w, one = v["frame"][2], v["one"][0]
    if w <= one + 1:
        return
    im, p = pixels(e, v["frame"])
    if not im:
        return
    bg = p[0, 0]
    xs = [x for x in range(im.width) if any(sum((a - b) ** 2 for a, b in zip(p[x, y], bg)) > 2500 for y in range(im.height))]
    if not xs:
        return
    got = (xs[-1] - xs[0] + 1) / e["scale"]
    if got > one + slack(v) or got < one * 0.955 - 2:
        red(k, "fontSize", f"字的實際寬 {got:.1f} 應約 {one:.1f}(字級或字重不同)")


def struck(e, f):
    im, p = pixels(e, f)
    if not im or im.width < 12:
        return False
    bg = p[0, 0]

    def far(q):
        return sum((a - b) ** 2 for a, b in zip(q, bg)) > 900

    cols = [x for x in range(im.width) if any(far(p[x, y]) for y in range(im.height))]
    if not cols:
        return False
    a, b = cols[0], cols[-1] + 1
    return any(sum(far(p[x, y]) for x in range(a, b)) >= 0.97 * (b - a) for y in range(im.height // 4, im.height * 3 // 4))


def corner(px, x, y, w, h, s, c):
    """沿著離上緣 1 點的那一列,從左邊走到變成本體顏色為止,反推半徑。"""
    q = 0.5 if c.get("stroke") else 1.0  # 有外框時量外框那一列
    body, outer = px(x + min(w / 2, 2 * c["radius"] + 4), y + q), px(x + 0.2, y + 0.2)

    def D2(a, b):
        return sum((m - n) ** 2 for m, n in zip(a, b))

    if D2(body, outer) < 60:
        return 0 if D2(body, px(x - 1.5, y - 1.5)) >= 60 else None
    n = 0
    while n < w * s / 2 and D2(px(x + n / s, y + q), outer) < 0.3 * D2(body, outer):
        n += 1
    t = n / s  # t = r - sqrt(r²-(r-q)²)
    return min((abs(r / 4 - math.sqrt(max(0, (r / 4) ** 2 - (r / 4 - q) ** 2)) - t), r / 4) for r in range(4, 200))[1]
