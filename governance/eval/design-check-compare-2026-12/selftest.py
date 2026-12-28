"""檢查程式自己的考題:每道檢查至少一個該紅的、一個不能紅的。不需要模擬器與 Android。用法: selftest.py"""

import copy
import itertools
import sys

import drift
import judge
import score
from PIL import Image, ImageDraw


def C(t, light, d=None):
    return {"token": t, "light": [*light, 1], "dark": (d or light) + [1]}


INK, BG, GREEN = C("ink", [20, 20, 20]), C("bg", [255, 255, 255]), C("green", [27, 110, 60])


def text(p, box, t, **k):
    return {
        "figma": "1:9",
        "type": "TEXT",
        "parent": p,
        "box": box,
        "sample": False,
        "text": t,
        "fontSize": 16,
        "fontWeight": 400,
        "lineHeight": 24,
        "strike": False,
        "align": "LEFT",
        "color": INK,
    } | k


FRAME = {
    "screen": {"figma": "1:1", "type": "FRAME", "parent": None, "box": [0, 0, 200, 200], "sample": False, "bg": BG},
    "title": text("screen", [16, 16, 100, 24], "標題"),
    "price": text("screen", [16, 48, 100, 24], "NT$1,280", sample=True),
    "button": {
        "figma": "1:4",
        "type": "FRAME",
        "parent": "screen",
        "box": [16, 88, 168, 48],
        "sample": False,
        "bg": GREEN,
        "radius": 12,
        "minTap": 48,
        "label": "買 {title}",
        "tap": True,
        "enabled": True,
    },
}
TABLE = {"frames": {"content": FRAME, "empty": {"screen": FRAME["screen"], "none": text("screen", [16, 16, 100, 24], "沒有")}}}
CFG = {"frames": ["content", "empty"], "states": {"content": ["content", "light"]}}


def evidence(**over):
    n = {"screen": {"frame": [0, 0, 200, 200]}}
    for k, t in (("title", "標題"), ("price", "NT$1,280")):
        n[k] = {
            "frame": list(FRAME[k]["box"]),
            "text": t,
            "fontSize": 16,
            "fontWeight": 400,
            "lineHeight": 24,
            "strike": False,
            "color": [20, 20, 20, 255],
            "lines": 1,
            "truncated": False,
        }
    n["button"] = {"frame": list(FRAME["button"]["box"]), "label": "買 標題", "enabled": True}
    r, fill = over.pop("radius", 12), over.pop("fill", (27, 110, 60))
    for k, v in over.items():
        if v is None:
            del n[k]
        else:
            n[k] = n.get(k, {}) | v
    im = Image.new("RGB", (600, 600), "white")
    d = ImageDraw.Draw(im)
    for k in ("title", "price"):
        if k in n:
            x, y, w, h = n[k]["frame"]
            d.rectangle([x * 3, y * 3 + 20, x * 3 + 90, y * 3 + 50], fill=tuple(n[k]["color"][:3]))
    if "button" in n:
        x, y, w, h = n["button"]["frame"]
        d.rounded_rectangle([x * 3, y * 3, (x + w) * 3 - 1, (y + h) * 3 - 1], r * 3, fill=fill)
    return {"platform": "android", "scale": 3, "fontScale": 1, "nodes": n, "crops": {}, "img": im}


BAD = {
    "少元件": (dict(price=None), "missing"),
    "多元件": (dict(none={"frame": [16, 150, 50, 24], "text": "沒有"}), "extra"),
    "固定文字": (dict(title={"text": "標提"}), "text"),
    "金額沒有千分位": (dict(price={"text": "NT$1280"}), "text"),
    "金額少幣別": (dict(price={"text": "1,280"}), "text"),
    "字級": (dict(title={"fontSize": 15}), "fontSize"),
    "字重": (dict(title={"fontWeight": 500}), "fontWeight"),
    "行高": (dict(title={"lineHeight": 20}), "lineHeight"),
    "刪除線": (dict(price={"strike": True}), "strike"),
    "文字色": (dict(title={"color": [90, 90, 90, 255]}), "color"),
    "底色": (dict(fill=(46, 125, 79)), "bg"),
    "圓角": (dict(radius=4), "radius"),
    "點擊區": (dict(button={"frame": [16, 88, 168, 40]}), "tap"),
    "讀屏名稱": (dict(button={"label": "買"}), "label"),
    "上間距": (dict(price={"frame": [16, 52, 100, 24]}), "gapTop"),
    "左間距": (dict(title={"frame": [12, 16, 100, 24]}), "padLeft"),
    "被截": (dict(title={"truncated": True}), "truncated"),
    "停用": (dict(button={"enabled": False}), "enabled"),
    "疊在一起": (dict(price={"frame": [16, 24, 100, 24]}), "overlap"),
}
GOOD = {
    "正確版": {},
    "資料換一批": dict(price={"text": "NT$980"}),
    "資料變大": dict(price={"text": "NT$12,345"}),
    "差半點": dict(price={"frame": [16, 48.5, 100, 24]}),
    "顏色差 1": dict(fill=(28, 111, 61)),
    "文字框較窄": dict(title={"frame": [16, 16, 33, 24]}),
}


def main():
    fail = []

    def ok(name, c):
        return fail.append(name) if not c else None

    for k, (o, f) in BAD.items():
        ok(f"該紅沒紅:{k}", f in [x["field"] for x in judge.table_check(evidence(**copy.deepcopy(o)), TABLE, CFG, "content")[0]])
    for k, o in GOOD.items():
        r = judge.table_check(evidence(**copy.deepcopy(o)), TABLE, CFG, "content")[0]
        ok(f"不該紅:{k} {r}", not r)
    b = evidence()
    b["platform"] = "ios"
    for k, o, red in (("一樣", {}, 0), ("少元件", dict(button=None), 1), ("換色", dict(fill=(200, 110, 60)), 1), ("差 1/255", dict(fill=(28, 110, 60)), 0)):
        e = evidence(**o)
        e["platform"] = "ios"
        ok(f"裁圖:{k}", bool(judge.crop_check(e, b, {"button": 0})) == bool(red))
    v2 = copy.deepcopy(TABLE)
    v2["frames"]["content"]["title"]["fontSize"] = 18
    v2["frames"]["content"]["price"]["text"] = "NT$5"
    ok("改版", [(d["node"], d["field"]) for d in drift.drift(TABLE, v2)] == [("title", "fontSize")])
    G = drift.group(drift.drift(TABLE, v2))

    def ans(n, f):
        return {"changes": [{"nodes": [n], "field": f}]}

    ok("改版計分對", drift.score(G, ans("title", "fontSize")) == {"changes": 1, "missed": [], "extra": []})
    r = drift.score(G, ans("price", "radius"))
    ok("改版計分:漏列與多列要算", len(r["missed"]) == 1 and len(r["extra"]) == 1)
    ok("沒改版", not drift.drift(TABLE, TABLE))
    # 判定表:每種組合剛好一個結論,而且造假的「通過」會被擋
    seen = set()
    for a, b_, n, wa, wb, bw, both, f in itertools.product((17, 20, 24), (17, 20, 24), (14, 20), (0, 2, 3), (0, 3), (0, 1), (0, 3), (True, False)):
        p = {
            "table": {"red": a, "right": a, "wrong": wa},
            "crop": {"red": b_, "right": b_, "wrong": wb},
            "now": {"red": n},
            "both": {"right": max(a, b_) + both, "wrong": max(wa, wb)},
            "table_base_wrong": bw,
        }
        x = {
            "natural_errors": int(f),
            "drift": {"missed": 0, "extra": 0},
            "water": {q: {"caught": 15, "wrong": 0} for q in ("android", "ios")},
            "mapping_lines": 40,
        }
        r = score.decide({"android": p, "ios": p}, x)
        seen.add(r["order"])
        ok(f"對照表不可用卻要做 {a, wa, bw}", not (r["order"] in (2, 3) and (a < 20 or wa + bw > 2)))
        one = score.decide({"android": p, "ios": p | {"table": {"red": 10, "right": 10, "wrong": 0}, "crop": {"red": 10, "right": 10, "wrong": 0}}}, x)
        ok("一個平台沒過卻通過", one["order"] == 1)
    ok(f"五種結論都走得到 {seen}", seen == {1, 2, 3, 4, 5})
    print("全過" if not fail else "\n".join(fail))
    return bool(fail)


if __name__ == "__main__":
    sys.exit(main())
