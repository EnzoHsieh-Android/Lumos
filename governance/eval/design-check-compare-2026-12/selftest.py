"""檢查程式自己的考題:每道檢查至少一個該紅的、一個不能紅的。不需要模擬器與 Android。用法: selftest.py"""

import copy
import itertools
import json
import os
import sys
import tempfile

import crops
import drift
import evaluate
import judge
import known
import score
import seal
import table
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


# 第二張畫面:位置、大小、外框、圖示
def box(p, b, **k):
    return {"figma": "1:7", "type": "FRAME", "parent": p, "box": b, "sample": False} | k


GEO = {
    "screen": FRAME["screen"],
    "card": box("screen", [16, 16, 168, 80], bg=BG, stroke=GREEN | {"width": 2}),
    "bar": box("card", [24, 24, 60, 20], bg=GREEN),
    "dot": box("card", [100, 24, 20, 20], bg=GREEN),
    "mark": box("screen", [16, 120, 40, 40], bg=BG, icons=[{"rel": [12, 12, 16, 16], "color": GREEN}]),
}
GEO_TABLE = {"frames": {"content": GEO}}


def geo_evidence(frames=None, stroke=(27, 110, 60), icon=(27, 110, 60)):
    at = {k: list(c["box"]) for k, c in GEO.items()} | (frames or {})
    im = Image.new("RGB", (600, 600), "white")
    d = ImageDraw.Draw(im)

    def rect(b, **k):
        d.rectangle([b[0] * 3, b[1] * 3, (b[0] + b[2]) * 3 - 1, (b[1] + b[3]) * 3 - 1], **k)

    rect(at["card"], outline=stroke, width=6)
    rect(at["bar"], fill=(27, 110, 60))
    rect(at["dot"], fill=(27, 110, 60))
    x, y = at["mark"][:2]
    rect([x + 12, y + 12, 16, 16], fill=icon)
    return {"platform": "android", "scale": 3, "fontScale": 1, "nodes": {k: {"frame": b} for k, b in at.items()}, "crops": {}, "img": im}


GEO_BAD = {
    "外框色": (dict(stroke=(200, 0, 0)), "card", "stroke"),
    "圖示顏色": (dict(icon=(200, 0, 0)), "mark", "icon"),
    "離上緣": (dict(frames={"bar": [24, 28, 60, 20]}), "bar", "padTop"),
    "離下緣": (dict(frames={"bar": [24, 28, 60, 20]}), "bar", "padBottom"),
    "離右緣": (dict(frames={"dot": [100, 24, 26, 20]}), "dot", "padRight"),
    "跟左邊的距離": (dict(frames={"dot": [106, 24, 20, 20]}), "dot", "gapLeft"),
    "高": (dict(frames={"bar": [24, 24, 60, 26]}), "bar", "height"),
    "寬": (dict(frames={"bar": [24, 24, 52, 20]}), "bar", "width"),
    "超出畫面": (dict(frames={"mark": [170, 120, 40, 40]}), "mark", "offscreen"),
}


def stops(f, *a):
    """這個呼叫有沒有自己停下來(不是別種例外)。"""
    try:
        f(*a)
    except SystemExit as e:
        return bool(e.code)
    return False


def check_judge(ok):
    """對照表的位置大小、字級放大;現況做法;Android 裁圖比的每一種蒐集結果。"""
    r = judge.table_check(geo_evidence(), GEO_TABLE, CFG, "content")
    ok(f"不該紅:第二張畫面 {r}", r == ([], []))
    for k, (o, n, f) in GEO_BAD.items():
        ok(f"該紅沒紅:{k}", (n, f) in [(x["node"], x["field"]) for x in judge.table_check(geo_evidence(**o), GEO_TABLE, CFG, "content")[0]])
    small, large = evidence(), evidence(title={"frame": [16, 16, 100, 48]}, price={"frame": [16, 70, 100, 48]})
    for e, red in ((small, True), (large, False)):
        e["fontScale"] = 2
        ok(f"字級放大沒跟著放大 {red}", ("scale" in [x["field"] for x in judge.table_check(e, TABLE, CFG, "content")[0]]) == red)
    b = evidence()
    want = CFG | {"expect": {"content": {"button": {"enabled": True}}}}

    def now(e, cfg=CFG):
        return [x["field"] for x in judge.now_check(e, b, TABLE, cfg, "content")]

    ok("現況:正確版", now(evidence(), want) == [])
    ok("現況:少一句固定文字", now(evidence(title={"text": "標提"})) == ["flow"])
    ok("現況:不該出現的字", now(evidence(none={"frame": [16, 150, 50, 24], "text": "沒有"})) == ["flow"])
    ok("現況:整張截圖", now(evidence(fill=(200, 110, 60))) == ["shot"])
    ok("現況:按鈕狀態", now(evidence(button={"enabled": False}), want) == ["enabled"])
    ok("現況:沒有畫面要報紅,不是當掉", "shot" in now(evidence(screen=None)))

    def android(got, base):
        e, x = ({"platform": "android", "crops": {"button": v}} for v in (got, base))
        return judge.crop_check(e, x, {"button": 0})

    same, red = ({"0.01": v, "0.005": v, "0.001": v} for v in ("ok", "red"))
    ok("Android 裁圖:一樣", not android(same, same))
    ok("Android 裁圖:不同", android(red, same))
    ok("Android 裁圖:元件不見", android("缺", same) and android("看不到", same))
    ok("Android 裁圖:正確版也沒有", not android("缺", "缺"))
    ok("Android 裁圖:正確版看不到,所以沒有標準圖", not android("沒標準圖", "看不到") and not android("沒標準圖", "缺"))
    ok("Android 裁圖:標準圖不見要停", stops(android, "沒標準圖", same) and stops(android, "沒標準圖", "新存"))
    ok("Android 裁圖:別的版本不准自己存標準圖", stops(android, "新存", "新存") and stops(android, "新存", same))
    ok("Android 裁圖:工具出錯或沒有結果要停", stops(android, {"0.005": "error x"}, same) and stops(android, None, same))
    first = {"platform": "android", "crops": {"button": "新存"}}
    ok("Android 裁圖:正確版第一次存圖", judge.crop_check(first, first, {"button": 0}) == [])


def check_inputs(ok):
    """蒐集前後的輸入:註記、裁圖清單、證據齊不齊、扣掉正確版的紅、指紋。"""
    for colon in (":", "\uff1a"):
        c = {}
        for t in ("讀屏", "最小點擊區", "大字級"):
            table.note(c, t + colon + {"讀屏": "買 {title}", "最小點擊區": "48", "大字級": "可截成 2 行"}[t])
        ok(f"註記 {colon}", c == {"label": "買 {title}", "minTap": 48, "maxLines": 2})
    ok("註記寫壞要停", stops(table.note, {}, "最小點擊區:四十八") and stops(table.note, {}, "讀屏 買"))
    c = {}
    table.note(c, "大字級:不可截斷")
    ok("不可截斷是預設", c == {})
    ok("不是標準的註記不理", table.note({}, "這裡之後會改") is None)
    cfg = CFG | {"crops": ["title", "button"]}
    ok("裁圖清單", crops.plan(TABLE, cfg) == {"content": {"title": 0, "button": 0}})
    ok("裁圖清單:名字打錯要停", stops(crops.plan, TABLE, cfg | {"crops": ["title", "buttom"]}))
    red = [{"node": "title", "field": "color"}]
    r = known.strip({"BASE": {"content": {"table": list(red)}}, "K1": {"content": {"table": [*red, {"node": "title", "field": "text"}]}}}, "BASE")
    ok("扣掉正確版的紅", r == (2, {"BASE": {"content": {"table": []}}, "K1": {"content": {"table": [{"node": "title", "field": "text"}]}}}))
    with tempfile.TemporaryDirectory() as d:

        def put(name, x):
            os.makedirs(os.path.dirname(f"{d}/{name}"), exist_ok=True)
            with open(f"{d}/{name}", "w") as f:
                json.dump(x, f)
            return f"{d}/{name}"

        t, c, p = put("t.json", TABLE), put("c.json", cfg), put("p.json", crops.plan(TABLE, cfg))
        for k in ("BASE", "K1"):
            e = evidence()
            e.pop("img").save(put(f"ev/{k}-content/nodes.json", e | {"platform": "ios"}).replace("nodes.json", "shot.png"))
            put(f"ev/{k}-content/tree.txt", "x")
        ok("判定跑得完", set(evaluate.main(f"{d}/ev", t, c, p, f"{d}/o.json")) == {"BASE", "K1"})
        ok("指定的版本沒有證據要停", stops(evaluate.main, f"{d}/ev", t, c, p, f"{d}/o.json", "BASE", "K1,K2"))
        ok("正確版沒有證據要停", stops(evaluate.main, f"{d}/ev", t, c, p, f"{d}/o.json", "BASE9", "K1"))
        ok("裁圖清單過期要停", stops(evaluate.main, f"{d}/ev", t, c, put("p2.json", {"content": {"title": 0}}), f"{d}/o.json"))
        now = seal.prints(f"{d}/ev")
        ok("指紋:相同", seal.match(dict(now), now) and seal.match({"sha256": [*now.values(), "別的檔"]}, now))
        bad = now | {"K1-content/nodes.json": "0"}
        ok("指紋:改過、空資料夾", not (seal.match(now, bad) or seal.match({"sha256": list(now.values())}, bad) or seal.match({"sha256": ["x"]}, {})))
        ok("同一批輸入可以續跑", not stops(seal.same_input, f"{d}/out", t, "tap=") and not stops(seal.same_input, f"{d}/out", t, "tap="))
        ok("按的按鈕換了要停", stops(seal.same_input, f"{d}/out", t, "tap=a:b"))
        put("t.json", {"frames": {}})
        ok("輸入改過要停", stops(seal.same_input, f"{d}/out", t, "tap="))
        ok("來路不明的舊證據要停", stops(seal.same_input, f"{d}/ev", t))
        ok("輸入路徑打錯要停", stops(seal.same_input, f"{d}/out2", f"{d}/沒有"))


def check_drift(ok):
    """判定會用到的標準,改版時每一種都要列得出來;連帶撐大的不列。"""
    old = {"frames": {"content": copy.deepcopy(GEO) | {"title": text("card", [24, 60, 60, 24], "標題"), "go": FRAME["button"]}}}

    def said(node, **new):
        b = copy.deepcopy(old)
        b["frames"]["content"][node] |= new
        return {(x["node"], x["field"]) for x in drift.drift(old, b)}

    red = C("red", [200, 0, 0])
    for node, field, new in (
        ("mark", "icons", dict(icons=[{"rel": [12, 12, 16, 16], "color": red}])),
        ("card", "stroke.width", dict(stroke=GREEN | {"width": 4})),
        ("card", "stroke", dict(stroke=red | {"width": 2})),
        ("card", "opacity", dict(opacity=0.4)),
        ("card", "effects", dict(effects=True)),
        ("go", "enabled", dict(enabled=False)),
        ("go", "label", dict(label="買")),
        ("go", "minTap", dict(minTap=40)),
        ("title", "align", dict(align="CENTER")),
        ("title", "maxLines", dict(maxLines=1)),
        ("title", "strike", dict(strike=True)),
        ("dot", "size", dict(box=[100, 24, 20, 18])),
        ("card", "width", dict(box=[16, 16, 160, 80])),
    ):
        ok(f"改版沒列出:{node} {field} {said(node, **new)}", said(node, **new) == {(node, field)})
    b = copy.deepcopy(old)
    b["frames"]["content"]["mark"]["icons"][0]["color"] = GREEN | {"light": [0, 0, 0, 1]}
    ok("改版:圖示用的變數改值", {(x["node"], x["field"], x.get("token")) for x in drift.drift(old, b)} == {("mark", "color.light", "green")})
    tag = copy.deepcopy(old)
    tag["frames"]["content"] |= {"tag": box("screen", [100, 120, 40, 24], bg=GREEN), "tag.t": text("tag", [104, 120, 32, 24], "缺貨")}
    wider = copy.deepcopy(tag)
    wider["frames"]["content"]["tag"]["box"][2] = 60
    ok("被文字撐大的容器不列寬度", drift.drift(tag, wider) == [])


def check_drift_rules(ok):
    """寬度與左距的每個條件各一個會分出差別的形狀(第一版設計稿沒有這些形狀)。"""

    def said(nodes, **moved):
        a = {"screen": FRAME["screen"]} | nodes
        b = copy.deepcopy(a)
        for k, v in moved.items():
            b[k]["box"] = v
        return {(x["node"], x["field"]) for x in drift.drift({"frames": {"s": a}}, {"frames": {"s": b}})}

    chip = {"chip": box("screen", [16, 16, 60, 24]), "word": text("chip", [20, 16, 40, 24], "缺貨")}
    plain = {"chip": chip["chip"], "fill": box("chip", [20, 18, 20, 20])}
    wide = [16, 16, 70, 24]
    ok("有字、右邊有元件:寬度不列", said(chip | {"next": box("screen", [120, 16, 20, 24])}, chip=wide) == {("next", "spacing.left")})
    ok("有字、只有斜下方有元件:寬度要列", said(chip | {"next": box("screen", [120, 80, 20, 24])}, chip=wide) == {("chip", "width")})
    ok("沒字、右邊有元件:寬度要列", said(plain | {"next": box("screen", [120, 16, 20, 24])}, chip=wide) == {("chip", "width"), ("next", "spacing.left")})
    row = {"name": text("screen", [16, 16, 60, 24], "標題"), "go": box("screen", [100, 16, 20, 24])}
    ok("文字變寬、右邊的元件沒動:左距不列", said(row, name=[16, 16, 70, 24]) == set())
    row["go"]["sample"] = True
    ok("範例資料的元件:左距照列", said(row, name=[16, 16, 70, 24]) == {("go", "spacing.left")})


def check_drift_sweep(ok):
    """拿真的第一版設計稿,每個節點逐一搬動、改大小,改版清單都要列出它。唯一例外寫明在這裡。"""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(f"{here}/screen.json") as f:
        frames = table.build(f"{here}/design/v1", json.load(f))["frames"]
    missed = set()
    for N in frames.values():
        for k, c in N.items():
            for i, name in enumerate(("右移", "下移", "變寬", "變高")):
                if k == "screen" or (c["type"] == "TEXT" and i > 1):
                    continue  # 文字框的大小跟著字走,不是標準
                b = copy.deepcopy(N)
                for q in N:
                    if q == k or (i < 2 and judge.inside(q, k, N)):
                        b[q]["box"][i] += 6
                if k not in {x["node"] for x in drift.drift({"frames": {"s": N}}, {"frames": {"s": b}})}:
                    missed.add((name, k.split(".")[-1]))
    # 標籤、排序、主按鈕:裡面有字、左右又有別的元件,寬度不當標準(排序的右內距判定程式量得到,這裡列不出來)
    ok(f"改版:逐節點搬動 {sorted(missed)}", missed == {("變寬", "tag"), ("變寬", "sort"), ("變寬", "button")})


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
    check_judge(ok)
    check_inputs(ok)
    check_drift(ok)
    check_drift_rules(ok)
    check_drift_sweep(ok)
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
