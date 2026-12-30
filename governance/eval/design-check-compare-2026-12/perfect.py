"""拿設計圖本身當成完美畫面餵給對照表,應該全綠;有紅就是檢查自己的錯。用法: perfect.py <設計稿資料夾> <對照表> <畫面設定>"""

import json
import re
import sys

import judge
from PIL import Image


def evidence(folder, table, cfg, state, platform):
    frame, mode = cfg["states"][state]
    D = table["frames"][frame]
    n = {}
    for k, c in D.items():
        v = {"frame": list(c["box"]), "enabled": c.get("enabled", True)}
        if c["type"] == "TEXT":
            v["text"] = c["text"]
            if platform == "android":
                v |= {
                    "fontSize": c["fontSize"],
                    "fontWeight": c["fontWeight"],
                    "lineHeight": c["lineHeight"],
                    "strike": c["strike"],
                    "color": [*c["color"][mode][:3], 255],
                    "lines": round(c["box"][3] / c["lineHeight"]),
                    "truncated": False,
                }
        n[k] = v
    for k, c in D.items():
        if "label" in c:
            n[k]["label"] = re.sub(r"\{(.+?)\}", lambda m: D[m[1]]["text"], c["label"])
    return {
        "platform": platform,
        "scale": 2,
        "fontScale": 1,
        "nodes": n,
        "crops": {},
        "img": Image.open(f"{folder}/{'dark' if mode == 'dark' else frame}.png").convert("RGB"),
    }


if __name__ == "__main__":
    t, cfg = json.load(open(sys.argv[2])), json.load(open(sys.argv[3]))
    bad = 0
    for p in ("android", "ios"):
        for s in cfg["states"]:
            if s == "font2":
                continue
            r, u = judge.table_check(evidence(sys.argv[1], t, cfg, s, p), t, cfg, s)
            bad += len(r)
            print(p, s, "紅", len(r), "判不出", len(u), *[f"\n   {x['node']} {x['field']} {x['msg']}" for x in r[:12]])
    sys.exit(bool(bad))
