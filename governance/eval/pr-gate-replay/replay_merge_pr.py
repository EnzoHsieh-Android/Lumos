"""拿已經合併的合併請求重放合併指令的試算:會紅的擋不擋得到、綠的有沒有誤擋、各花多久。

用法:python3.14 replay_merge_pr.py <輸出.jsonl> <同時幾個> <主線合併提交,...>
在本專案裡跑;每個重放各用一間自己的暫存,跑完就刪,不動工作區與參照。
"""
import json
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import merge_pr

OUT, JOBS, SPECS = sys.argv[1:4]
merge_pr.clean_env()
# 舊流程檔的準備工作才有的步驟(後來都收進裝工具的共用動作)。真的在用時流程檔跟指令一起改,重放舊合併才需要補認
merge_pr.PREP_STEPS |= {f"裝釘版本的 {x}" for x in ("ast-grep", "detekt", "compose-rules detekt 外掛", "gitleaks", "oasdiff")}


def replay(merged):
    base, head = merge_pr._line(merge_pr.git(ROOT, "show", "-s", "--format=%P", merged)).split()
    rec, start, steps = {"merge": merged, "base": base[:9], "head": head[:9]}, time.time(), []
    with tempfile.TemporaryDirectory(prefix="merge-pr-replay-", ignore_cleanup_errors=True) as d:
        try:
            room = merge_pr.Room(Path(d) / "room", ROOT)
            merge_pr.git(room.origin, "update-ref", "refs/heads/pr", head)
            missing, both = merge_pr.lagging(room.origin, base, head)
            tree, red = merge_pr.simulate(room, base, head, "main", 0, steps.append)
            rec |= {"behind": len(missing), "both": len(both), "same_tree": tree == merge_pr._line(merge_pr.git(ROOT, "rev-parse", f"{merged}^{{tree}}")),
                    "red": red and red[0], "why": red and red[1][-600:]}
        except (merge_pr.Stop, merge_pr.Refuse) as e:
            rec["undecided"] = f"{type(e).__name__}: {e}"[:600]
    return rec | {"sec": round(time.time() - start), "steps": steps}


def one(merged):
    line = json.dumps(replay(merged), ensure_ascii=False)
    with Path(OUT).open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    print(line[:300], flush=True)


with ThreadPoolExecutor(int(JOBS)) as ex:
    list(ex.map(one, SPECS.split(",")))
