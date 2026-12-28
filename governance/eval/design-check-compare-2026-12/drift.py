"""設計稿改版:比兩版對照表,列出哪些驗收標準過時、牽連哪幾張裁圖。用法: drift.py <舊表> <新表> [改版答案,計分時才給]
只列會影響標準的:範例資料、整個 FRAME 搬位置、備註、沒人用的變數都不列。
位置用「跟鄰居的距離」比,所以上面的東西變高而被推下去的不會各報一次。"""

import json
import sys


def has_text(k, N):
    return N[k]["type"] == "TEXT" or any(has_text(q, N) for q in N if N[q]["parent"] == k)


def anchors(N):
    """每個節點跟左鄰、上鄰或父層邊的距離。"""
    out = {}
    for k, c in N.items():
        if k == "screen":
            out[k] = {"size": c["box"][2:]}
            continue
        x, y, w, h = c["box"]
        P = N[c["parent"]]["box"]
        sib = [q for q in N if N[q]["parent"] == c["parent"] and q != k]
        up = [q for q in sib if N[q]["box"][1] + N[q]["box"][3] <= y + 0.5 and min(x + w, N[q]["box"][0] + N[q]["box"][2]) - max(x, N[q]["box"][0]) > 1]
        lf = [q for q in sib if N[q]["box"][0] + N[q]["box"][2] <= x + 0.5 and min(y + h, N[q]["box"][1] + N[q]["box"][3]) - max(y, N[q]["box"][1]) > 1]
        u = max(up, key=lambda q: N[q]["box"][1] + N[q]["box"][3], default=None)
        left = max(lf, key=lambda q: N[q]["box"][0] + N[q]["box"][2], default=None)
        kids = [q for q in N if N[q]["parent"] == k]
        a = {
            "top": (u, round(y - (N[u]["box"][1] + N[u]["box"][3] if u else P[1]), 1)),
            "left": (left, round(x - (N[left]["box"][0] + N[left]["box"][2] if left else P[0]), 1)),
            "right": round(P[0] + P[2] - x - w, 1),
        }
        if kids:
            b = max(N[q]["box"][1] + N[q]["box"][3] for q in kids)
            a["bottomPad"] = round(y + h - b, 1)
            beside = lf or any(N[q]["box"][0] >= x + w - 0.5 and min(y + h, N[q]["box"][1] + N[q]["box"][3]) - max(y, N[q]["box"][1]) > 1 for q in sib)
            if not beside or not has_text(k, N):
                a["fixed"] = True  # 跟判定程式同一條規則:裡面有字、旁邊又有別的元件的容器,寬度跟著字走,不算標準
        elif c["type"] != "TEXT":
            a["size"] = [w, h]
        out[k] = a
    return out


FIELDS = ("fontSize", "fontWeight", "lineHeight", "strike", "align", "radius", "label", "minTap", "maxLines", "opacity", "enabled", "effects")


def drift_state(state, A, B, out):
    """一個情境的差異,接到 out 後面。"""
    a, b = A["frames"].get(state, {}), B["frames"].get(state, {})
    pa, pb = anchors(a) if a else {}, anchors(b) if b else {}

    def add(k, f, o, n):
        return out.append({"state": state, "node": k, "field": f, "old": o, "new": n, "figma": (a.get(k) or b.get(k))["figma"]})

    def colour(k, f, x, y):
        if (x is None) != (y is None):
            add(k, f, x, y)
        elif x:
            for m in ("light", "dark"):
                if x["token"] == y["token"] and x[m] != y[m]:
                    out.append({"state": state, "node": k, "field": f"color.{m}", "old": x[m], "new": y[m], "figma": a[k]["figma"], "token": x["token"]})
            if x["token"] != y["token"]:
                add(k, f, x["token"], y["token"])

    for k in a:
        if k not in b:
            add(k, "removed", "有", "沒有")
    for k in b:
        if k not in a:
            add(k, "added", "沒有", "有")
    for k in (k for k in a if k in b):
        for f in FIELDS:
            if a[k].get(f) != b[k].get(f):
                add(k, f, a[k].get(f), b[k].get(f))
        if a[k].get("text") != b[k].get("text") and not (a[k]["sample"] and b[k]["sample"]):
            add(k, "text", a[k].get("text"), b[k].get("text"))
        for f in ("color", "bg", "stroke"):
            colour(k, f, a[k].get(f), b[k].get(f))
        if (a[k].get("stroke") or {}).get("width") != (b[k].get("stroke") or {}).get("width") and a[k].get("stroke") and b[k].get("stroke"):
            add(k, "stroke.width", a[k]["stroke"]["width"], b[k]["stroke"]["width"])
        x, y = (c[k].get("icons", []) for c in (a, b))
        if [i["rel"] for i in x] != [i["rel"] for i in y]:
            add(k, "icons", [i["rel"] for i in x], [i["rel"] for i in y])
        else:
            for i, j in zip(x, y):
                colour(k, "icons", i["color"], j["color"])
        x, y = pa[k], pb[k]
        for f in ("top", "left"):
            if f not in x:
                continue
            (qa, va), (qb, vb) = x[f], y[f]
            gone = (qa and qa not in b) or (qb and qb not in a)  # 鄰居被刪或新增:算在那一項
            if (
                abs(va - vb) > 0.5
                and not gone
                and qa == qb
                and not (f == "left" and a[k]["sample"] is False and qa and a[qa]["type"] == "TEXT" and abs(x["right"] - y["right"]) <= 0.5)
            ):
                add(k, "spacing." + f, va, vb)
        if "bottomPad" in x and abs(x["bottomPad"] - y.get("bottomPad", 0)) > 0.5:
            add(k, "spacing.bottom", x["bottomPad"], y.get("bottomPad"))
        if ("fixed" in x or "fixed" in y) and abs(a[k]["box"][2] - b[k]["box"][2]) > 0.5:
            add(k, "width", a[k]["box"][2], b[k]["box"][2])
        if "size" in x and x["size"] != y.get("size"):
            add(k, "size", x["size"], y.get("size"))


def drift(A, B):
    out = []
    for state in sorted(set(A["frames"]) | set(B["frames"])):
        drift_state(state, A, B, out)
    return out


def group(items):
    """同一條標準在很多列、很多情境重複出現,合成一條;變數改值以變數為單位,列出牽連的節點。"""
    import re

    g = {}
    for d in items:
        n = re.sub(r"^([a-zA-Z]+?)\d+", r"\1N", d["node"])
        key = ("變數 " + d["token"] if "token" in d else n, d["field"], json.dumps([d["old"], d["new"]], ensure_ascii=False))
        v = g.setdefault(key, {"nodes": set(), "states": set(), "figma": set()})
        v["nodes"].add(n)
        v["states"].add(d["state"])
        v["figma"].add(d["figma"])
    return [{"what": k[0], "field": k[1], "old": json.loads(k[2])[0], "new": json.loads(k[2])[1]} | {q: sorted(x) for q, x in v.items()} for k, v in g.items()]


KIND = {
    "fontSize": ("fontSize",),
    "color": ("color.", "bg", "stroke", "color"),
    "spacing": ("spacing.",),
    "text": ("text",),
    "radius": ("radius",),
    "removed": ("removed",),
    "added": ("added",),
}


def score(groups, answers):
    """跟封存的改版答案比:漏了哪幾處、多列了哪幾條。因改動而連帶移動的(答案裡的 moved)不算多列。"""
    import re

    def gen(n):
        return re.sub(r"^([a-zA-Z]+?)\d+", r"\1N", n)

    used, missed = set(), []
    for c in answers["changes"]:
        want = {gen(n) for n in c["nodes"]}
        got = [
            i
            for i, d in enumerate(groups)
            if want & set(d["nodes"])
            and any(d["field"].startswith(p) if p.endswith(".") else d["field"] == p for p in KIND[c["field"]])
            and not (c["field"] == "color" and c.get("mode") in ("light", "dark") and d["field"].startswith("color.") and not d["field"].endswith(c["mode"]))
        ]
        used |= set(got)
        missed += [] if got else [c]
    side = {gen(n) for c in answers["changes"] for n in c["nodes"] + c.get("moved", [])}
    extra = [
        d for i, d in enumerate(groups) if i not in used and not (set(d["nodes"]) <= side and d["field"].split(".")[0] in ("spacing", "size", "lineHeight"))
    ]
    return {"changes": len(answers["changes"]), "missed": missed, "extra": extra}


if __name__ == "__main__":
    A, B = (json.load(open(p)) for p in sys.argv[1:3])
    G = group(drift(A, B))
    for d in G:
        print(json.dumps(d, ensure_ascii=False))
    if len(sys.argv) > 3:
        r = score(G, json.load(open(sys.argv[3])))
        print(json.dumps(r, ensure_ascii=False, indent=1))
