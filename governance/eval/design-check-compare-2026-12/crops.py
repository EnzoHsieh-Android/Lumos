"""裁圖清單:畫面設定裡的重要元件 → 每個情境各裁哪幾張、外留幾點(設計稿有陰影的留 12,其餘 0)。用法: crops.py <對照表> <畫面設定> <輸出>
content 以外的情境只裁那個情境才有、或會因情境改變的元件:全部照列,由情境對應的 FRAME 決定。"""

import json
import sys


def seen(b, W, H):
    """框有沒有落在畫面範圍裡。"""
    return b[0] < W and b[1] < H and b[0] + b[2] > 0 and b[1] + b[3] > 0


def plan(table, cfg):
    out = {}
    typo = [k for k in cfg["crops"] if not any(k in table["frames"][f] for f, _ in cfg["states"].values())]
    if typo:
        raise SystemExit(f"要裁的元件在每個情境都找不到,名字打錯了嗎: {typo}")
    for state, (frame, _) in cfg["states"].items():
        N = table["frames"][frame]
        W, H = N["screen"]["box"][2:]

        out[state] = {k: 12 if N[k].get("effects") else 0 for k in cfg["crops"] if k in N and seen(N[k]["box"], W, H)}
    return out


if __name__ == "__main__":
    p = plan(json.load(open(sys.argv[1])), json.load(open(sys.argv[2])))
    json.dump(p, open(sys.argv[3], "w"), ensure_ascii=False, indent=1)
    print({k: len(v) for k, v in p.items()})
