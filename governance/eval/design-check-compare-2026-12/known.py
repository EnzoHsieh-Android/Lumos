"""封存後加的一步:核對席判定「畫面沒錯」的紅,不改檢查來吸收,已經各算一處誤擋(facts 的 base_wrong)。
計分時把正確版本來就有的同一情境、同一節點、同一種紅從每個版本扣掉,不然每一題都會因為它而「紅了」。
用法: known.py <發現.json> <正確版名稱> <輸出.json>"""

import json
import sys


def strip(r, name):
    """回(扣掉幾條, 扣完的發現)。基準先另存:正確版自己也會被扣,用同一份的話後面的版本就沒東西可扣。"""
    base, n = json.loads(json.dumps(r[name])), 0
    for c in r.values():
        for s, v in c.items():
            have = {(x["node"], x["field"]) for x in base[s]["table"]}
            keep = [x for x in v["table"] if (x["node"], x["field"]) not in have]
            n += len(v["table"]) - len(keep)
            v["table"] = keep
    return n, r


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        found = json.load(f)
    own = {s: [(x["node"], x["field"]) for x in v["table"]] for s, v in found[sys.argv[2]].items() if v["table"]}
    n, found = strip(found, sys.argv[2])
    with open(sys.argv[3], "w") as f:
        json.dump(found, f, ensure_ascii=False, indent=1)
    print("扣掉", n, "條;正確版本來就有", own)
