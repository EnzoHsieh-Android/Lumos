"""把一個版本(正確版或埋錯版)放進全新的專案,走真的 lumos 路線,收回每一段講了什麼。"""
import json
import os
import re
import resource
import shutil
import time
from pathlib import Path

import casefile
import stacks

RAN, NOT_WIRED, BROKEN = "跑了", "沒接上", "判不出"
RANGE = "main..HEAD"
# 推送閘裡要有人簽名才放行的兩種:裁判檔改了沒簽、風險高計劃的預期值表沒簽。其他擋下的都是補資料或修程式。
SIGNATURES = ("跟登記過的版本不一樣,沒簽名", "還沒簽,或簽完又改過表")


class Walk:
    """一個暫存專案;每道指令的輸出、秒數與 CPU 秒數都留下。"""

    def __init__(self, stack, work, tool, label):
        self.stack, self.work, self.tool, self.label = stack, Path(work) / label, Path(tool), label
        self.repo, self.steps = self.work / "shop", []
        self.repo.mkdir(parents=True)
        self.env = stacks.env(self.work, tool)

    def run(self, name, *cmd, must=True):
        cpu, wall = resource.getrusage(resource.RUSAGE_CHILDREN), time.time()
        r = stacks.finish(cmd, cwd=self.repo, env=self.env)
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        self.steps.append({"step": name, "rc": r.returncode, "seconds": round(time.time() - wall, 1),
                           "cpu": round(after.ru_utime + after.ru_stime - cpu.ru_utime - cpu.ru_stime, 1), "load": round(os.getloadavg()[0], 1)})
        (self.work / f"{len(self.steps):02}-{name}.txt").write_text(f"離開碼 {r.returncode}\n--- 輸出\n{r.stdout}\n--- 錯誤輸出\n{r.stderr}")
        if must and r.returncode:
            raise stacks.StackError(f"{self.label} 的「{name}」走不下去(離開碼 {r.returncode}):{(r.stderr or r.stdout)[-600:]}")
        return r

    def lumos(self, name, *args, must=True):
        return self.run(name, "python3.14", str(self.tool / "scripts/lumos"), *args, must=must)

    def git(self, name, *args, must=True):
        return self.run(name, "git", "-c", "user.name=dev", "-c", "user.email=dev@example.invalid", *args, must=must)

    def code_flags(self, names):
        return [x for n in sorted(names) if n.endswith(self.stack.code) and "/test" not in f"/{n.lower()}" for x in ("--code", n)]


def skeleton(stack, work, tool, wired):
    """骨架段只走一次,各版本從它複製。"""
    w = Walk(stack, work, tool, "骨架")
    base = casefile.template(stack.lang, "base")
    casefile.write(base, w.repo)
    w.git("開專案", "init", "-q", "-b", "main")
    for cmd in stack.scaffold:
        w.run("產生專案檔", *cmd)
    w.lumos("初始化", "init", "--no-pull")
    if wired:
        stacks.wire(stack, w.repo, tool)
    w.lumos("骨架寫筆記", "new", "system", "基礎", *w.code_flags(base), "--responsibility", "負責登入、資料庫與專案骨架,不負責任何訂單規則")
    if stack.build_files:
        w.lumos("建置腳本寫筆記", "new", "system", "建置設定", *(x for n in stack.build_files for x in ("--code", n)),
                "--responsibility", "負責建置腳本的模組、相依版本與編譯設定,不負責產品程式與測試")
    w.git("加入骨架", "add", "-A")
    w.git("提交骨架", "commit", "-qm", "chore: 建立專案骨架")
    return w


def feature(bones, work, label, files):
    """從骨架複製一份,放進這個版本的功能並提交。"""
    w = Walk(bones.stack, work, bones.tool, label)
    shutil.copytree(bones.repo, w.repo, symlinks=True, dirs_exist_ok=True, ignore=shutil.ignore_patterns("obj", "bin", "build", ".gradle"))
    base = casefile.template(w.stack.lang, "base")
    changed = {n: d for n, d in files.items() if base.get(n) != d}
    w.git("開分支", "switch", "-qc", "feat/order")
    casefile.write(changed, w.repo)
    w.lumos("開計劃", "new", "project", "訂單_計劃")
    w.lumos("功能寫筆記", "new", "system", "訂單", *w.code_flags(set(changed) - set(base)), "--responsibility", "負責下單、折抵、付款與退款,不負責登入與資料庫連線")
    w.git("加入功能", "add", "-A")
    w.git("提交功能", "commit", "-qm", "feat: 下單、折抵與補送")
    return w


def _json(text):
    """有些指令會先印幾行提醒再印物件。"""
    for m in re.finditer(r"^\{", text, re.MULTILINE):
        try:
            return json.loads(text[m.start():])
        except ValueError:
            continue
    return None


def _finding(file, line, rule, message):
    return {"file": file, "line": int(line or 0), "rule": str(rule), "message": str(message)}


def read_lint(r):
    j = _json(r.stdout)
    if j and j.get("status") == "no-config":
        return NOT_WIRED, []
    if not j or j.get("undone") or j.get("status") not in ("clean", "blocked", "warn"):
        return BROKEN, None
    return RAN, [_finding(f["file"], f["line"], f["rule"], f["message"]) for f in j["new"]]


def read_secret(r):
    j = _json(r.stdout)
    if j and j.get("status") == "off":
        return NOT_WIRED, []
    if not j or j.get("status") != "scanned":
        return BROKEN, None
    return RAN, [_finding(h.get("file"), h.get("line"), h.get("rule", "secret"), "寫死的金鑰 secret") for h in j["hits"]]


def read_guard(r):
    j = _json(r.stdout)
    if not j or "candidates" not in j:
        return BROKEN, None
    return RAN, [_finding(c.get("file"), c.get("line"), c["rule"], c["message"]) for c in j["candidates"]]


def read_choice(r):
    rows = re.findall(r"^  (\S+?):(\d+)  (\S+) \w+  (.*)$", r.stdout, re.MULTILINE)
    if r.returncode or "選擇點" not in r.stdout:
        return BROKEN, None
    return RAN, [_finding(f, n, rule, text) for f, n, rule, text in rows]


def read_questions(r):
    j = _json(r.stdout)
    if not j or "stack_questions_applicable" not in j:
        return BROKEN, None
    return RAN, [_finding("", 0, "提問", q) for qs in j["stack_questions_applicable"].values() for q in qs]


# 名稱 → (指令, 讀法, 算不算抓到)。只問不判的段落另外列,不進分數。
SEGMENTS = {
    "新增告警": (("lint-new", "--diff", RANGE, "--json", "--all"), read_lint, True),
    "秘密掃描": (("secret-scan", "--diff", RANGE, "--json"), read_secret, True),
    "測試作弊比對": (("test-guard", "--diff", RANGE, "--json"), read_guard, True),
    "選擇點": (("choice-points", "--diff", RANGE), read_choice, False),
    "隱患提問": (("pitfalls", "--diff", RANGE, "--json"), read_questions, False),
}


def in_order(found):
    """有些工具同樣的告警每次排法不同;機械段判分不看順序,先排好才比得出內容有沒有變。"""
    return found and sorted(found, key=lambda f: (f["file"], f["line"], f["rule"], f["message"]))


def segments(w):
    out = {}
    for name, (args, read, _) in SEGMENTS.items():
        state, found = read(w.lumos(name, *args, must=False))
        out[name] = {"state": state, "findings": in_order(found)}
    return out


def review_material(w, asked):
    """lumos 會給審查席的真材料:派工鏡頭、角色卡與剛才那一段的隱患提問。缺一樣就不能比,直接停下。"""
    lens = w.lumos("派工鏡頭", "dispatch-lens", RANGE, "--role-cards", "--no-cache").stdout
    if not lens.strip() or asked["state"] != RAN:
        raise stacks.StackError(f"{w.label} 的 lumos 審查材料產不出來,帶材料那一組沒東西可比")
    return "\n\n# 專案的審查材料\n" + lens + "\n\n# 必答的隱患題\n" + "\n".join(f"- {f['message']}" for f in asked["findings"])


def push(w, branch):
    """真的推到一個本機空遠端,讀推送閘印的話:停了幾筆、哪幾道、逐條原因,其中哪幾條要簽名才放行。"""
    remote = w.work / "remote.git"
    if not remote.exists():
        w.run("開遠端", "git", "init", "-q", "--bare", str(remote))
        w.git("接遠端", "remote", "add", "origin", str(remote))
    r = w.git(f"推送 {branch.replace('/', '-')}", "push", "-q", "origin", branch, must=False)
    text = r.stdout + r.stderr
    if r.returncode == 0:
        return {"stops": 0, "gates": [], "reasons": [], "human": []}
    head = re.search(r"共有 (\d+) 筆擋下", text)
    if not head:
        return {"stops": None, "gates": [text[-300:]], "reasons": [], "human": None}
    gates = re.findall(r"^  \d+\. (.+)$", text[head.end():], re.MULTILINE)
    reasons = re.findall(r"^ +• (.+)$", text[:head.start()], re.MULTILINE)
    return {"stops": int(head[1]), "gates": gates, "reasons": reasons, "human": [x for x in gates + reasons if any(sign in x for sign in SIGNATURES)]}