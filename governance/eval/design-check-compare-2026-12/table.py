"""設計稿 → 設計對照表。用法: table.py <設計稿資料夾> <畫面設定.json> <輸出.json>
每個節點記下程式量得到的標準值與設計節點編號;量不到的(陰影、漸層、圖片)列在 uncovered,不安靜略過。"""

import hashlib
import json
import re
import sys


def tokens(path):
    out, raw = {}, json.load(open(path))

    def walk(o, pre):
        for k, v in o.items():
            if k.startswith("$") or not isinstance(v, dict):
                continue
            if "$value" in v:
                out["/".join([*pre, k])] = v["$value"]
            else:
                walk(v, [*pre, k])

    walk(raw, [])

    def deref(v, hop=0):
        m = re.fullmatch(r"\{(.+)\}", v) if isinstance(v, str) else None
        if not m:
            return v
        if hop > 9:
            raise SystemExit(f"變數引用繞圈: {v}")
        return deref(out[m[1].replace(".", "/")], hop + 1)

    return {k: deref(v) for k, v in out.items()}


def rgb(v):
    return [round(c * 255) for c in v["components"]] + [v.get("alpha", 1)]


NOTES = {
    "讀屏": ("label", r"(.+)", str),
    "最小點擊區": ("minTap", r"(\d+)", int),
    "大字級": ("maxLines", r"可截成 (\d+) 行|不可截斷", int),
}


def note(c, t):
    """設計節點上的一條註記 → 標準值。冒號全形半形都收;開頭像標準卻看不懂就停,不默默少一條標準。"""
    for head, (field, form, kind) in NOTES.items():
        if t.startswith(head):
            m = re.fullmatch(form, t[len(head) + 1 :]) if t[len(head) : len(head) + 1] in (":", "\uff1a") else None
            if not m:
                raise SystemExit(f"註記看不懂: {t}")
            if m[1]:  # 「不可截斷」是預設,不用記
                c[field] = kind(m[1])


def frame_nodes(state, F, color, out):
    """一個情境的 FRAME → 節點標準值;字級、按鈕文字與量不到的項目記進 out。"""
    ox, oy, nodes = F["absoluteBoundingBox"]["x"], F["absoluteBoundingBox"]["y"], {}

    def walk(n, parent, button, faded):
        if n.get("visible") is False:
            return
        name = n["name"]
        faded = faded * n.get("opacity", 1)
        real = not name.startswith("_") and n is not F
        if real or n is F:
            if n is F:
                name = "screen"
            b = n["absoluteBoundingBox"]
            c = {"figma": n["id"], "type": n["type"], "parent": parent, "box": [b["x"] - ox, b["y"] - oy, b["width"], b["height"]]}
            if faded != 1:
                c["opacity"] = faded
            notes = [a["label"] for a in n.get("annotations", [])]
            c["sample"] = "範例資料" in notes
            for t in notes:
                note(c, t)
            if n["type"] == "TEXT":
                s = n["style"]
                c |= {
                    "text": n["characters"],
                    "fontSize": s["fontSize"],
                    "fontWeight": s["fontWeight"],
                    "lineHeight": s.get("lineHeightPx"),
                    "strike": s.get("textDecoration") == "STRIKETHROUGH",
                    "align": s.get("textAlignHorizontal", "LEFT"),
                }
                if n.get("fills"):
                    c["color"] = color(n["fills"][0])
                out["fonts"][name] = {"size": s["fontSize"], "weight": s["fontWeight"]}
                if button:
                    out["buttonText"][name] = button if "label" not in nodes[button] else None
            else:
                for p in n.get("fills", []):
                    if p.get("visible") is False:
                        continue
                    if p["type"] == "SOLID" and c.get("picture"):
                        c["icons"] = [{"rel": [0, 0, b["width"], b["height"]], "color": color(p)}]
                    elif p["type"] == "SOLID":
                        c["bg"] = color(p)
                    else:
                        c["picture"] = True
                        out["uncovered"].append(f"{state} {name} {'漸層' if 'GRADIENT' in p['type'] else '圖片'}")
                for p in n.get("strokes", []):
                    if p["type"] == "SOLID" and n.get("strokeWeight"):
                        c["stroke"] = color(p) | {"width": n["strokeWeight"]}
                if n.get("cornerRadius"):
                    c["radius"] = n["cornerRadius"]
            if n.get("effects"):
                c["effects"] = True
                out["uncovered"].append(f"{state} {name} 陰影")
            if n.get("interactions"):
                c["tap"] = True
            if name in nodes:
                raise SystemExit(f"{state} 節點重名 {name}")
            nodes[name] = c
            parent = name
            if c.get("tap"):
                button = name
        elif parent in nodes:  # 不必驗收的圖示:染色記在外層有名字的元件上
            t = [p for p in n.get("fills", []) if p["type"] == "SOLID"]
            if t and any(p["type"] == "IMAGE" for p in n["fills"]):
                b, q = n["absoluteBoundingBox"], nodes[parent]["box"]
                nodes[parent].setdefault("icons", []).append({"rel": [b["x"] - ox - q[0], b["y"] - oy - q[1], b["width"], b["height"]], "color": color(t[0])})
                out["uncovered"].append(f"{state} {parent} 圖示形狀")
        for k in n.get("children", []):
            walk(k, parent, button, faded)

    walk(F, None, None, 1)
    return nodes


def build(folder, cfg):
    raw = open(f"{folder}/design.json", "rb").read()
    d = json.loads(raw)
    L, K = tokens(f"{folder}/tokens.light.json"), tokens(f"{folder}/tokens.dark.json")

    def color(p):
        ref = p.get("boundVariables", {}).get("color")
        if not ref:
            raise SystemExit(f"顏色沒有綁變數: {p}")
        name = ref["id"].removeprefix("VariableID:")
        o = p.get("opacity", 1)
        a, b = rgb(L[name]), rgb(K[name])
        a[3] *= o
        b[3] *= o
        return {"token": name, "light": a, "dark": b}

    frames = {}

    def grab(n):
        if n["type"] == "FRAME" and n["name"] in cfg["frames"]:
            frames[n["name"]] = n
        else:
            [grab(k) for k in n.get("children", [])]

    grab(d["document"])
    miss = set(cfg["frames"]) - set(frames)
    if miss:
        raise SystemExit(f"設計稿缺情境 {sorted(miss)}")
    out = {"version": d["version"], "sha256": hashlib.sha256(raw).hexdigest(), "frames": {}, "fonts": {}, "buttonText": {}, "uncovered": []}
    for state, F in frames.items():
        out["frames"][state] = frame_nodes(state, F, color, out)
    taps = {k for N in out["frames"].values() for k, c in N.items() if c.get("tap")}
    for N in out["frames"].values():
        for k in taps & set(N):
            N[k]["enabled"] = bool(N[k].get("tap"))  # 別的情境按得下去、這個情境沒有互動=停用
    out["buttonText"] = {k: v for k, v in out["buttonText"].items() if v}
    return out


if __name__ == "__main__":
    t = build(sys.argv[1], json.load(open(sys.argv[2])))
    json.dump(t, open(sys.argv[3], "w"), ensure_ascii=False, indent=1)
    print({k: len(v) for k, v in t["frames"].items()}, "量不到的", len(t["uncovered"]))
