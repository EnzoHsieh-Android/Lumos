"""封存與核對。只印檔數與指紋,不印內容。
seal.py write <資料夾> <指紋檔>;seal.py check <資料夾> <指紋檔>;seal.py shape <封存資料夾>(只核對題目欄位與題數,印過或不過)"""

import collections
import hashlib
import json
import os
import sys


def prints(d):
    return {
        os.path.relpath(os.path.join(r, f), d): hashlib.sha256(open(os.path.join(r, f), "rb").read()).hexdigest()
        for r, _, fs in os.walk(d)
        for f in fs
        if f != ".DS_Store"
    }


op, d = sys.argv[1:3]
if op == "shape":
    c = json.load(open(d + "/cases.json"))
    a = json.load(open(d + "/drift-answers.json"))
    k = collections.Counter(x["kind"] for x in c)
    cat = sorted(collections.Counter(x["category"] for x in c if x["kind"] == "error").values())
    r = {
        "40 題且編號不重複": len({x["id"] for x in c}) == 40 == len(c),
        "28 錯 12 對": k == {"error": 28, "correct": 12},
        "類別配額": cat == sorted([3, 3, 3, 3, 3, 4, 3, 4, 2]),
        "正確變化 8 加 4": sum(not x["pinnable"] for x in c if x["kind"] == "correct") == 8,
        "每題有出錯位置與情境": all(x["affects"] and x["states"] for x in c if x["kind"] == "error"),
        "改版 8 處": len(a["changes"]) == 8,
        "干擾至少 5 處": len(a["decoys"]) >= 5,
        "改版欄位認得": {x["field"] for x in a["changes"]} <= {"fontSize", "color", "spacing", "text", "radius", "removed", "added"},
    }
    print(r)
    sys.exit(not all(r.values()))
now = prints(d)
if op == "write":
    json.dump(now, open(sys.argv[3], "w"), indent=0, sort_keys=True)
    print("封存", len(now), "檔")
else:
    same = json.load(open(sys.argv[3])) == now
    print("指紋相同" if same else "指紋不同")
    sys.exit(not same)
