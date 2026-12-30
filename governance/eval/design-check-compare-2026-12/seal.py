"""封存與核對。只印檔數與指紋,不印內容。
seal.py write <資料夾> <指紋檔>;seal.py check <資料夾> <指紋檔>;seal.py shape <封存資料夾>(只核對題目欄位與題數,印過或不過);
seal.py print <檔或資料夾>…(印一行總指紋);seal.py same-input <證據輸出> <檔、資料夾或 名稱=值>…(同一批輸入才准寫進同一個輸出資料夾)
check 收兩種指紋檔:路徑對指紋的(要完全相同);只列指紋、不寫檔名的(封存時先不透露檔名,核對資料夾裡每一檔都在清單上)。"""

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


def match(saved, now):
    if isinstance(saved.get("sha256"), list):
        return bool(now) and set(now.values()) <= set(saved["sha256"])
    return now == saved


def total(paths):
    """檔、資料夾內容或「名稱=值」合成一個指紋。路徑不存在就停,不當成別的東西。"""
    out = []
    for p in paths:
        if os.path.isdir(p):
            out.append(prints(p))
        elif os.path.isfile(p):
            with open(p, "rb") as f:
                out.append(hashlib.sha256(f.read()).hexdigest())
        elif "=" in p and "/" not in p.split("=")[0]:
            out.append(p)
        else:
            raise SystemExit(f"找不到 {p}")
    return hashlib.sha256(json.dumps(out, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def same_input(dst, *paths):
    """證據綁輸入:換了畫面、對照表、清單或按鈕,就不准沿用同一個輸出資料夾裡的舊證據。"""
    now, mark = total(paths), dst + "/input.sha"
    if os.path.exists(mark):
        with open(mark) as f:
            if f.read() != now:
                raise SystemExit(f"{dst} 裡的證據是用別的輸入跑的,請換一個新的輸出資料夾")
        return
    if os.path.isdir(dst) and os.listdir(dst):
        raise SystemExit(f"{dst} 裡有舊證據,但沒記是用什麼輸入跑的,請換一個新的輸出資料夾")
    os.makedirs(dst, exist_ok=True)
    with open(mark, "w") as f:
        f.write(now)


def shape(d):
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
    return all(r.values())


def main(op, d, *a):
    if op == "print":
        print(total([d, *a]))
    elif op == "same-input":
        same_input(d, *a)
    elif op == "shape":
        return not shape(d)
    elif op == "write":
        now = prints(d)
        with open(a[0], "w") as f:
            json.dump(now, f, indent=0, sort_keys=True)
        print("封存", len(now), "檔")
    elif op == "check":
        now = prints(d)
        with open(a[0]) as f:
            saved = json.load(f)
        ok = match(saved, now)
        partial = "都在封存清單上(只列指紋的清單看不出少了哪一檔,檔數自己對)" if isinstance(saved.get("sha256"), list) else "相同"
        print("指紋" + partial if ok else "指紋不同", f"(封存 {len(saved.get('sha256', saved))} 檔,這個資料夾 {len(now)} 檔)")
        return not ok
    else:
        raise SystemExit(f"沒有 {op} 這個用法")


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
