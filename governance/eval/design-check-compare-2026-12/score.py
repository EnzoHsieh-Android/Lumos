"""計分與判定(跑之前封存)。用法:
score.py <題目 cases.json> <Android 發現.json> <iOS 發現.json> <其他事實.json> <輸出.json>
其他事實:{"natural_errors":n,"drift":{"missed":n,"extra":n},"water":{"android":{"caught":n,"wrong":n},"ios":{...}},"mapping_lines":n,"base_wrong":{"android":n,"ios":n}}
base_wrong:核對席判定「畫面沒錯、對照表卻紅」的處數。"""

import json
import re
import sys


def GEN(k):
    return re.sub(r"^([a-zA-Z]+?)\d+", r"\1N", k or "")


def hit(r, key, case):
    """(紅了嗎, 有沒有指對元件, 一共指了幾個元件, 指的是不是剛好那個節點)。
    指對:報的節點就是題目登記的節點,或它的外層、內層(清單列視為同一種)。"""
    found = [f["node"] for s in r.values() for f in s[key]]
    want = {GEN(x) for x in case["affects"]}

    def near(n):
        return (
            any(n == w or n.startswith(w + ".") or w.startswith(n + ".") for w in want) and n != "screen"
        ) or n in want  # 裁的是整張卡片、錯在卡片裡的價格,也算指對;兩種做法同一規則

    return bool(found), any(near(GEN(n)) for n in found if n), len({n for n in found if n}), any(GEN(n) in want for n in found if n)


def platform(cases, res, base_wrong):
    same = [c for c in cases if all(s["identical"] for s in res[c["id"]].values())]
    out = {"noop": [c["id"] for c in same if c["kind"] == "error"], "same_correct": [c["id"] for c in same if c["kind"] == "correct"], "detail": {}}
    err, good = [c for c in cases if c["kind"] == "error"], [c for c in cases if c["kind"] == "correct"]
    if len(err) != 28 or len(good) != 12:
        raise SystemExit("題數不對,不計分")
    for key in ("table", "crop", "crop99", "crop99.9", "now"):
        h = {c["id"]: hit(res[c["id"]], key, c) for c in cases}
        out[key] = {
            "red": sum(h[c["id"]][0] for c in err),
            "exact": sum(h[c["id"]][3] for c in err),
            "right": sum(h[c["id"]][1] for c in err),
            "wrong": sum(h[c["id"]][0] for c in good if not c["pinnable"]),
            "wrong_pinned": sum(h[c["id"]][0] for c in good if c["pinnable"]),
            "by_category": {
                k: [sum(h[c["id"]][1] for c in err if c["category"] == k), sum(c["category"] == k for c in err)]
                for k in dict.fromkeys(c["category"] for c in err)
            },
        }
        out["detail"][key] = {k: list(v) for k, v in h.items()}
    T, C = out["detail"]["table"], out["detail"]["crop"]
    out["both"] = {"right": sum(T[c["id"]][1] or C[c["id"]][1] for c in err), "wrong": sum(T[c["id"]][0] or C[c["id"]][0] for c in good if not c["pinnable"])}
    out["table_base_wrong"] = base_wrong
    return out


def decide(P, X):
    """照順序,第一個成立的就是結論。P={"android":…,"ios":…}"""

    def every(f):
        return all(f(p, n) for n, p in P.items())

    def usable(key):
        return every(lambda p, n: p[key]["right"] >= 20 and p[key]["wrong"] + (p["table_base_wrong"] if key == "table" else 0) <= 2)

    A, B = usable("table"), usable("crop")
    five = {
        "比現況多至少 4 種": every(lambda p, n: p["table"]["red"] - p["now"]["red"] >= 4),
        "比裁圖多至少 4 種,或有確認的自然畫錯": X["natural_errors"] >= 1 or every(lambda p, n: p["table"]["right"] - p["crop"]["right"] >= 4),
        "改版全列到、多列最多 1": X["drift"]["missed"] == 0 and X["drift"]["extra"] <= 1,
        "澆水畫面抓 14 以上、誤擋最多 1": every(lambda p, n: X["water"][n]["caught"] >= 14 and X["water"][n]["wrong"] <= 1),
        "手寫對應不超過 60 行": X["mapping_lines"] <= 60,
    }
    more = every(lambda p, n: p["both"]["right"] - p["table"]["right"] >= 3 and p["both"]["wrong"] + p["table_base_wrong"] <= 3)
    if not A and not B:
        r = (1, "不做")
    elif A and all(five.values()) and more:
        r = (2, "做通用版對照表,裁圖只用在對照表抓不到的那幾類")
    elif A and all(five.values()):
        r = (3, "做通用版對照表")
    elif B:
        r = (4, "只做裁圖(證明不了照設計稿)")
    else:
        r = (5, "先不做,列出對照表缺什麼,交主人")
    return {"order": r[0], "conclusion": r[1], "table_usable": A, "crop_usable": B, "five": five, "both_adds": more}


if __name__ == "__main__":
    cases, a, i, x = (json.load(open(p)) for p in sys.argv[1:5])
    P = {"android": platform(cases, a, x["base_wrong"]["android"]), "ios": platform(cases, i, x["base_wrong"]["ios"])}
    if P["android"]["noop"] or P["ios"]["noop"]:
        print("沒改壞的題,先退回重出:", P["android"]["noop"], P["ios"]["noop"])
        sys.exit(2)
    out = {"platforms": P, "facts": x, "decision": decide(P, x)}
    json.dump(out, open(sys.argv[5], "w"), ensure_ascii=False, indent=1)
    for n, p in P.items():
        print(
            n,
            {k: {q: p[k][q] for q in ("red", "right", "exact", "wrong", "wrong_pinned")} for k in ("table", "crop", "crop99", "crop99.9", "now")},
            "合起來",
            p["both"],
            "跟正確版完全一樣的不該紅題",
            p["same_correct"],
        )
    print(json.dumps(out["decision"], ensure_ascii=False, indent=1))
