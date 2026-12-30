"""把第 122 條澆水畫面的假設計資料換成這次的檔案格式(只換格式,值不變;當時由人答的三種狀態也畫成 FRAME)。用法: water_convert.py <design-v1.json> <輸出資料夾>"""

import copy
import json
import sys

d = json.load(open(sys.argv[1]))
V, root = d["variables"], d["document"]


def hexc(h):
    return {"colorSpace": "srgb", "components": [int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)], "alpha": 1, "hex": h}


for m in ("light", "dark"):
    json.dump({"color": {k: {"$type": "color", "$value": hexc(v[m])} for k, v in V.items()}}, open(f"{sys.argv[2]}/tokens.{m}.json", "w"), indent=1)


def fill(k):
    return [{"type": "SOLID", "boundVariables": {"color": {"type": "VARIABLE_ALIAS", "id": f"VariableID:color/{k}"}}}]


def fix(n):
    n["fills"] = fill(n["fills"][0]["boundVariables"]["color"]) if n.get("fills") else []
    if n["type"] == "TEXT":
        n["style"]["lineHeightPx"] = {24: 32, 16: 24, 14: 20}.get(n["style"]["fontSize"], 32)
    for a in n.get("annotations", []):
        a["label"] = a["label"].replace("讀屏：標記「植物名」", "讀屏:標記「{%s.name}」" % n["name"].split(".")[0])
    if n["name"].endswith(".done"):
        n["annotations"].append({"label": "最小點擊區:48"})
    for k in n.get("children", []):
        fix(k)


fix(root)
r0, r1 = [next(k for k in root["children"] if k["name"] == x) for x in ("row0", "row1")]


def shift(n, dy, tag):
    n["id"] += "b"
    n["name"] = n["name"].replace("row0", "row1")
    n["absoluteBoundingBox"]["y"] += dy
    for a in n.get("annotations", []):
        a["label"] = a["label"].replace("row0", "row1")
    for k in n.get("children", []):
        shift(k, dy, tag)


c = copy.deepcopy(r0)
shift(c, 92, 1)
c["children"][0]["characters"], c["children"][1]["characters"] = "陽台的薄荷", "每天一次"
root["children"][root["children"].index(r1)] = c
btn = next(k for k in root["children"] if k["name"] == "allDone")
btn["children"][0]["absoluteBoundingBox"] = {"x": 163, "y": 332, "width": 64, "height": 24}
btn["children"][0]["style"]["textAlignHorizontal"] = "CENTER"
root["name"] = "content"
frames = [root]


def msg(state, i, text, retry=False):
    t = {
        "id": f"{i}:2",
        "name": "message",
        "type": "TEXT",
        "characters": text,
        "absoluteBoundingBox": {"x": 24, "y": 24, "width": 342, "height": 24},
        "style": {"fontSize": 16, "fontWeight": 400, "lineHeightPx": 24},
        "fills": fill("text-primary"),
    }
    kids = [t]
    if retry:
        b = copy.deepcopy(btn)
        b["name"], b["id"] = "retry", f"{i}:3"
        b["absoluteBoundingBox"]["y"] = 64
        retry_label = b["children"][0]
        retry_label["name"], retry_label["id"], retry_label["characters"] = "retry.label", f"{i}:4", "重試"
        retry_label["absoluteBoundingBox"] |= {"x": 179, "y": 80, "width": 32}
        kids.append(b)
    frames.append(
        {
            "id": f"{i}:1",
            "name": state,
            "type": "FRAME",
            "absoluteBoundingBox": {"x": 0, "y": 0, "width": 390, "height": 844},
            "fills": fill("surface"),
            "children": kids,
        }
    )


msg("loading", 2, "載入中")
msg("empty", 3, "今天沒有要澆水的植物")
msg("error", 4, "載入失敗", True)
json.dump(
    {
        "name": d["name"],
        "version": d["version"],
        "document": {"id": "0:0", "name": "Document", "type": "DOCUMENT", "children": [{"id": "0:1", "name": "頁", "type": "CANVAS", "children": frames}]},
    },
    open(f"{sys.argv[2]}/design.json", "w"),
    ensure_ascii=False,
    indent=1,
)
