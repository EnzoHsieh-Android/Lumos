# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_034_escape_stats:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 循序codeloop-tier錨定(Projects/循序codeloop-tier錨定_計劃):守衛 kind-aware+seq 樣式 ──
def _seq_rec(vault, loop, tier=None, rid=None, sev="minor"):
    import json as _j
    row = {"ts": "2026-08-18T12:00:00+08:00", "kind": "none", "loop": loop,
           "severity": sev, "auditor": "reviewer-sonnet", "note": "x"}
    if tier:
        row["tier"] = tier
    if rid:
        row["round"] = rid
    with open(vault.parent / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps(row, ensure_ascii=False) + "\n")


def t_seq_code_std_anchor():
    """S1/S2:code- loop 錨定 standard 循序格式放行;width=1/cap=3/單值 canary/無 --round。"""
    import json as _j
    vault = mkvault()
    sp = vault.parent / "seq-spec.md"
    sp.write_text("# s\n", encoding="utf-8")
    _seq_rec(vault, "code-seqfix", tier="standard")
    r = run(vault, "loop", "next", "code-seqfix", "--spec", str(sp), "--json")
    check("seq-anchor: code+standard 無 round 不再 rc2", r.returncode != 2, r.stderr[:300])
    d = _j.loads(r.stdout.strip())
    check("seq-anchor: width=1/min_seats=1/cap=3",
          d["width"] == 1 and d["min_seats"] == 1 and d["cap"] == 3, str({k: d[k] for k in ("width", "min_seats", "cap")}))
    check("seq-anchor: canary_type 單值非 slot dict", isinstance(d.get("canary_type"), str), str(d.get("canary_type")))
    check("seq-anchor: record_cmd 帶 --tier standard 且不帶 --round",
          "--tier standard" in d.get("record_cmd", "") and "--round" not in d.get("record_cmd", ""),
          d.get("record_cmd", "")[:200])
    # ★前置斷言(守衛還活著):design loop 同格式照樣 rc2——放行的只有 code 象限
    _seq_rec(vault, "dz-seqfix", tier="standard")
    rd = run(vault, "loop", "next", "dz-seqfix", "--json")
    check("seq-anchor: ★前置★ design+standard 無 round 仍 rc2(守衛未被整條拆掉)",
          rd.returncode == 2 and "都要帶輪次" in rd.stderr, f"rc={rd.returncode} {rd.stderr[:200]}")


def t_seq_code_std_panel_ok():
    """r1 折入零收緊釘:code+standard 帶 --round 照舊合法,吐 panel 樣式。"""
    import json as _j
    vault = mkvault()
    sp = vault.parent / "seq-spec.md"
    sp.write_text("# s\n", encoding="utf-8")
    _seq_rec(vault, "code-seqpanel", tier="standard", rid="r1")
    r = run(vault, "loop", "next", "code-seqpanel", "--spec", str(sp), "--json")
    check("seq-panel-ok: code+standard 帶 round 不 rc2(零收緊)", r.returncode != 2, r.stderr[:300])
    d = _j.loads(r.stdout.strip())
    check("seq-panel-ok: panel 樣式(canary dict/width=3/record_cmd 帶 --round)",
          isinstance(d.get("canary_type"), dict) and d["width"] == 3 and "--round" in d.get("record_cmd", ""),
          str({k: d.get(k) for k in ("canary_type", "width")})[:200])


def t_seq_guard_regression_grid():
    """回歸格:其餘象限一格不動(high 兩 kind/indeterminate/light 兩 kind)。"""
    vault = mkvault()
    _seq_rec(vault, "code-hg", tier="high")
    r1 = run(vault, "loop", "next", "code-hg", "--json")
    check("回歸格: code+high 無 round 仍 rc2", r1.returncode == 2, f"rc={r1.returncode}")
    _seq_rec(vault, "dz-hg", tier="high")
    r2 = run(vault, "loop", "next", "dz-hg", "--json")
    check("回歸格: design+high 無 round 仍 rc2", r2.returncode == 2, f"rc={r2.returncode}")
    _seq_rec(vault, "codestage8", tier="standard")
    r3 = run(vault, "loop", "next", "codestage8", "--json")
    check("回歸格: indeterminate+standard 無 round 仍 rc2(走嚴)", r3.returncode == 2, f"rc={r3.returncode}")
    _seq_rec(vault, "code-lg", tier="light", rid="r1")
    r4 = run(vault, "loop", "next", "code-lg", "--json")
    check("回歸格: code+light 帶 round 仍 rc2(既有 light 守衛)", r4.returncode == 2, f"rc={r4.returncode}")
    _seq_rec(vault, "dz-lg", tier="light", rid="r1")
    r5 = run(vault, "loop", "next", "dz-lg", "--json")
    check("回歸格: design+light 帶 round 仍 rc2", r5.returncode == 2, f"rc={r5.returncode}")


def t_seq_cap_and_roster():
    """cap 行為:3 筆循序後 cap-reached;roster 吐單 reviewer+否決席。"""
    import json as _j
    vault = mkvault()
    sp = vault.parent / "seq-spec.md"
    sp.write_text("# s\n", encoding="utf-8")
    for _ in range(3):
        _seq_rec(vault, "code-seqcap", tier="standard")
    r = run(vault, "loop", "next", "code-seqcap", "--spec", str(sp), "--json")
    d = _j.loads(r.stdout.strip())
    check("seq-cap: 3 筆後 cap-reached(買到第 3 輪攤人)", d.get("phase") == "cap-reached", str(d.get("phase")))
    r2 = run(vault, "loop", "next", "code-seqr", "--tier", "standard", "--orchestrator", "claude", "--json")
    d2 = _j.loads(r2.stdout.strip())
    seats = (d2.get("roster") or {}).get("seats", [])
    check("seq-roster: code/standard 吐單 reviewer(佔W)+外家否決(不佔W)",
          sum(1 for s in seats if s["occupies_w"]) == 1
          and any(s["family"] == "external" and not s["occupies_w"] for s in seats), str(seats)[:300])


def t_seq_tier_hint_warning():
    """S3 測試收口:code- legacy loop 的 tier_hint 含整批計入警告;design 措辭不含。"""
    import json as _j
    vault = mkvault()
    sp = vault.parent / "seq-spec.md"
    sp.write_text("# s\n", encoding="utf-8")
    _seq_rec(vault, "code-oldseq")          # 無 tier=legacy 推導
    r = run(vault, "loop", "next", "code-oldseq", "--spec", str(sp), "--json")
    d = _j.loads(r.stdout.strip())
    check("tier-hint: ★前置★ 走到派工階段(hint 有吐)", bool(d.get("tier_hint")), str(d.get("phase")))
    check("tier-hint: code legacy loop 含「整批計入」警告", "整批算進" in d.get("tier_hint", ""), d.get("tier_hint", "")[:300])
    _seq_rec(vault, "dz-oldseq")
    r2 = run(vault, "loop", "next", "dz-oldseq", "--spec", str(sp), "--json")
    d2 = _j.loads(r2.stdout.strip())
    check("tier-hint: ★前置★ design 端 hint 也有吐(非 vacuous)", bool(d2.get("tier_hint")), str(d2.get("phase")))
    check("tier-hint: design legacy loop 措辭不含該警告", "整批計入" not in d2.get("tier_hint", ""), d2.get("tier_hint", "")[:300])


# ── 精簡版update指令(Projects/精簡版update指令_計劃):生成期拼接+_slim_update 行為 ──
def _slim_update_product():
    """生成一份含 update 拼接的 slim 產物,回傳路徑(供行為測試共用)。"""
    import tempfile as _tf
    root = Path(_tf.mkdtemp(prefix="gctl-slimupd-"))
    gen = str(Path(GRAPHCTL).parent / "slim-gen.py")
    out = root / "dist" / "scripts" / "lumos"   # 交付包組裝落 out.parent.parent(=dist)
    r = subprocess.run([sys.executable, gen, "--outfile", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return out


def t_slim_update_injection():
    """S1/S2:產物含 _slim_update+main() 攔截;模板缺席/語法壞→生成硬失敗;複製清單補檔+hooks 位元。"""
    import tempfile as _tf
    import shutil as _sh
    out = _slim_update_product()
    txt = out.read_text(encoding="utf-8")
    check("injection: 產物含 _slim_update 定義", "def _slim_update(" in txt, "")
    check("injection: main() 後有 update 前置攔截(含長度守衛)",
          'len(sys.argv) > 1 and sys.argv[1] == "update"' in txt, "")
    # 攔截行必須在 def main(): 之後、且在其函式體開頭區
    mi = txt.index("def main():")
    check("injection: 攔截在 main() 體內", txt.index('sys.argv[1] == "update"') > mi, "")
    # dist 包:hooks 兩支+WINDOWS-NOTES 隨包且 hooks 可執行
    dist = out.parent.parent
    for f in ("hooks/pre-commit", "hooks/post-commit", "WINDOWS-NOTES.md"):
        check(f"injection: 交付包含 {f}", (dist / f).is_file(), str(sorted(x.name for x in dist.iterdir())))
    import os as _os
    for f in ("hooks/pre-commit", "hooks/post-commit"):
        pth = dist / f
        if pth.is_file():
            check(f"injection: {f} 可執行位元", _os.access(pth, _os.X_OK), oct(pth.stat().st_mode))
    # 模板缺席→硬失敗:把 slim-gen 複製到孤立目錄(here 改變,找不到 ../slim/update_cmd.py)
    iso = Path(_tf.mkdtemp(prefix="gctl-slimiso-")) / "scripts"
    iso.mkdir(parents=True)
    _sh.copy2(Path(GRAPHCTL).parent / "slim-gen.py", iso / "slim-gen.py")
    r2 = subprocess.run([sys.executable, str(iso / "slim-gen.py"), "--src", GRAPHCTL,
                         "--outfile", str(iso.parent / "d" / "scripts" / "lumos")],
                        capture_output=True, text=True)
    check("injection: 模板缺席→生成 rc 非 0(fail loud)", r2.returncode != 0, f"rc={r2.returncode}")
    # 模板語法壞→ast.parse 自檢攔下 rc1 不出貨
    (iso.parent / "slim").mkdir()
    (iso.parent / "slim" / "update_cmd.py").write_text("def _slim_update(:\n  broken\n", encoding="utf-8")
    r3 = subprocess.run([sys.executable, str(iso / "slim-gen.py"), "--src", GRAPHCTL,
                         "--outfile", str(iso.parent / "d" / "scripts" / "lumos")],
                        capture_output=True, text=True)
    check("injection: 模板語法壞→rc 非 0 不出貨(拼接先於 ast.parse 自檢)", r3.returncode != 0, f"rc={r3.returncode}")
    # 錨點非唯一→拒絕出貨(終審 s3:此守衛原零覆蓋;src 在字串常數裡多藏一個 def main():)
    (iso.parent / "slim" / "update_cmd.py").write_text("def _slim_update():\n    return 0\n", encoding="utf-8")
    dup = iso.parent / "dupmain.py"
    # 塞在★最後一個★ if __name__ 前面(真正的主程式入口):第一個是開頭的最低 Python 版本檢查,生成器會把它整段剝掉,
    # 塞在那裡的假錨點會跟著被剝,測不到「錨點非唯一」(2026-09-29 最低 Python 3.14)
    _src = Path(GRAPHCTL).read_text(encoding="utf-8")
    _k = _src.rindex('if __name__ == "__main__":')
    dup.write_text(_src[:_k] + 'DUP = """def main():\n"""\n' + _src[_k:], encoding="utf-8")
    r4 = subprocess.run([sys.executable, str(iso / "slim-gen.py"), "--src", str(dup),
                         "--outfile", str(iso.parent / "d2" / "scripts" / "lumos")],
                        capture_output=True, text=True)
    check("injection: 錨點非唯一→拒絕出貨", r4.returncode != 0 and "拒絕出貨" in r4.stderr,
          f"rc={r4.returncode} {r4.stderr[:150]}")


def t_slim_update_behavior():
    """S1:_slim_update 全路徑行為(fail loud rc2/pull+重裝/--tool-only 傳遞/邊界)。"""
    import tempfile as _tf
    import subprocess as _sp
    out = _slim_update_product()
    fake_home = Path(_tf.mkdtemp(prefix="gctl-slimhome-"))
    env = dict(__import__("os").environ, HOME=str(fake_home))
    def upd(extra_env=None, *args):
        e = dict(env)
        if extra_env:
            e.update(extra_env)
        return _sp.run([sys.executable, str(out), *(args or ("update",))],
                       capture_output=True, text=True, env=e)
    # ① 無固定落點→rc2+指路
    r1 = upd()
    check("behavior①: 無 ~/.lumos-slim→rc2", r1.returncode == 2, f"rc={r1.returncode} {r1.stderr[:200]}")
    check("behavior①: 指路訊息(重跑一行安裝)", "一行安裝" in r1.stderr or "一行安裝" in r1.stdout,
          r1.stderr[:300])
    # 佈本地 git 源(origin)與 clone(dest)
    origin = fake_home / "origin"
    origin.mkdir()
    (origin / "install.py").write_text(
        "import sys\nprint('FAKE-INSTALL argv=', sys.argv[1:])\nsys.exit(0)\n", encoding="utf-8")
    def git(cwd, *a):
        return _sp.run(["git", "-C", str(cwd), *a], capture_output=True, text=True)
    git(origin, "init", "-q")
    git(origin, "config", "user.email", "t@t")
    git(origin, "config", "user.name", "t")
    git(origin, "add", "-A")
    git(origin, "commit", "-qm", "v1")
    dest = fake_home / ".lumos-slim"
    _sp.run(["git", "clone", "-q", str(origin), str(dest)], capture_output=True, text=True)
    git(dest, "config", "user.email", "t@t")   # 慣例:每 repo 設身分(CI 容器無 passwd 身分會假紅)
    git(dest, "config", "user.name", "t")
    # ②⑤ 正常路:pull ok+假 install.py 被以 --force --tool-only 呼叫
    r2 = upd()
    check("behavior②: 正常路 rc0", r2.returncode == 0, f"rc={r2.returncode} {r2.stderr[:300]}")
    check("behavior②⑤: 假 install.py 收到 --force 與 --tool-only",
          "FAKE-INSTALL" in r2.stdout and "--force" in r2.stdout and "--tool-only" in r2.stdout,
          r2.stdout[:300])
    check("behavior②b: pull 結果首行有印(Already up to date.)——r3 折入的翻紅釘",
          "Already up to date." in r2.stdout, r2.stdout[:300])
    # ⑧ install.py 被刪→rc2(存在預檢)
    (dest / "install.py").unlink()
    git(dest, "add", "-A"); git(dest, "commit", "-qm", "rm")
    r8 = upd()
    check("behavior⑧: install.py 不存在→rc2", r8.returncode == 2, f"rc={r8.returncode} {r8.stderr[:200]}")
    git(dest, "revert", "-n", "HEAD"); git(dest, "commit", "-qm", "restore")
    # ③ 分岔→--ff-only 拒 rc2
    (origin / "f2.txt").write_text("x", encoding="utf-8")
    git(origin, "add", "-A"); git(origin, "commit", "-qm", "adv")
    (dest / "local.txt").write_text("y", encoding="utf-8")
    git(dest, "add", "-A"); git(dest, "commit", "-qm", "diverge")
    r3 = upd()
    check("behavior③: 分岔→--ff-only 拒 rc2", r3.returncode == 2, f"rc={r3.returncode} {r3.stderr[:200]}")
    # ④ PATH 無 git→rc2
    r4 = upd({"PATH": "/nonexistent"})
    check("behavior④: PATH 無 git→rc2", r4.returncode == 2, f"rc={r4.returncode} {r4.stderr[:200]}")
    # ⑦ 裸打→argparse usage,無 traceback;update 帶任何參數→rc2 拒絕(不靜默觸發真更新——終審 s1)
    r7 = _sp.run([sys.executable, str(out), "update", "--help"], capture_output=True, text=True, env=env)
    check("behavior⑦b: update --help→rc2 拒絕且未觸發更新", r7.returncode == 2
          and "不吃任何參數" in r7.stderr and "FAKE-INSTALL" not in r7.stdout,
          f"rc={r7.returncode} {r7.stderr[:200]}")
    r7b = _sp.run([sys.executable, str(out)], capture_output=True, text=True, env=env)
    # ★2026-09-07 起參數錯誤訊息改成白話(全 repo 審視 #9)★:這兩條守的是
    # 「不吐 traceback、回 rc2、而且看得出下一步」——那三件事都還在,
    # 只是原本拿英文字串「usage」「invalid choice」當代理,那個代理過期了。
    check("behavior⑦: 裸打→擋下+rc2 無 traceback,而且看得出怎麼查用法",
          r7b.returncode == 2 and "Traceback" not in r7b.stderr
          and ("擋下" in r7b.stderr or "usage" in r7b.stderr)
          and "--help" in r7b.stderr,
          f"rc={r7b.returncode} {r7b.stderr[:200]}")
    # ⑨ 全域旗標前置→argparse invalid choice,fail loud 非 crash
    r9 = _sp.run([sys.executable, str(out), "--vault", str(fake_home), "update"],
                 capture_output=True, text=True, env=env)
    check("behavior⑨: --vault 前置→擋下(沒這個指令)rc2 無 traceback",
          r9.returncode == 2 and "Traceback" not in r9.stderr
          and ("這個指令" in r9.stderr or "invalid choice" in r9.stderr),
          f"rc={r9.returncode} {r9.stderr[:200]}")
    # Path.home 拋例外→rc2 不拋(模組級)
    m = None
    import importlib.util as _ilu
    from importlib.machinery import SourceFileLoader as _SFL
    spec = _ilu.spec_from_file_location("slimprod", str(out), loader=_SFL("slimprod", str(out)))
    m = _ilu.module_from_spec(spec)
    spec.loader.exec_module(m)
    orig_home = m.Path.home
    # ★m.Path is pathlib.Path(from-import 共享全域類)——本 patch 動的是行程級狀態;
    # 套件測試現為單執行緒循序跑,若未來平行化須改 subclass patch★
    try:
        m.Path.home = staticmethod(lambda: (_ for _ in ()).throw(RuntimeError("no home")))
        rc = m._slim_update()
        check("behavior⑩: Path.home 拋 RuntimeError→回 2 不拋例外", rc == 2, f"rc={rc}")
    finally:
        m.Path.home = orig_home


def t_slim_update_tool_only_real():
    """spec 測試⑥:真 install.py --force --tool-only——任意 cwd 跑 rc0、CLAUDE.md 零觸碰。
    翻紅釘:拿掉 --tool-only 支援→守衛拒絕(rc2)或 CLAUDE.md 被動,此測必紅。"""
    import tempfile as _tf
    import subprocess as _sp
    out = _slim_update_product()                     # 現生隔離交付包(dist/ 不進版控,讀 repo 產物=CI 乾淨簽出必炸——r2 delta blocker)
    inst = out.parent.parent / "install.py"
    fake_home = Path(_tf.mkdtemp(prefix="gctl-toolonly-home-"))
    cwd = Path(_tf.mkdtemp(prefix="gctl-toolonly-cwd-"))   # 非專案根:無 .git/docs/CLAUDE.md
    env = dict(__import__("os").environ, HOME=str(fake_home))
    r = _sp.run([sys.executable, str(inst), "--force", "--tool-only"],
                capture_output=True, text=True, env=env, cwd=str(cwd))
    check("tool-only真檔: 任意 cwd rc0(守衛未攔)", r.returncode == 0, r.stderr[:300])
    check("tool-only真檔: ★CLAUDE.md 未被建立/未被改★", not (cwd / "CLAUDE.md").exists(), "")
    check("tool-only真檔: CLI 落假 HOME", (fake_home / ".local" / "bin" / "lumos").is_file(), "")
    check("tool-only真檔: 結尾訊息=更新語意非首次安裝", "更新完成" in r.stdout, r.stdout[-300:])


def t_slim_update_textpins():
    """S3 文字釘:README 有〈更新方式〉+lumos update;五關鍵詞於 README/install.py 全滅。"""
    readme = (Path(GRAPHCTL).parent.parent / "slim" / "README.md").read_text(encoding="utf-8")
    inst = (Path(GRAPHCTL).parent.parent / "slim" / "install.py").read_text(encoding="utf-8")
    check("textpin: README 含 lumos update", "lumos update" in readme, "")
    check("textpin: README 含〈更新方式〉章", "更新方式" in readme, "")
    for kw in ("不會有更新", "凍結快照", "不是發布通道", "不會有真正的新版本可拉", "〈凍結聲明〉"):
        check(f"textpin: README 不含「{kw}」", kw not in readme, "")
        check(f"textpin: install.py 不含「{kw}」", kw not in inst, "")
    check("textpin: install.py 含 --tool-only 穩定介面", "--tool-only" in inst, "")


def t_bootstrap_url_self_origin():
    """鏡像自足:bootstrap 預設 clone URL=執行腳本所屬 clone 的 origin(查無才退硬編碼)。"""
    import tempfile as _tf
    import subprocess as _sp
    m = _load_lumos_module()
    repo = Path(_tf.mkdtemp(prefix="gctl-selforigin-")) / "cl"
    (repo / "scripts").mkdir(parents=True)
    (repo / "scripts" / "lumos").write_text("# stub\n", encoding="utf-8")
    _sp.run(["git", "init", "-q", str(repo)], capture_output=True)
    _sp.run(["git", "-C", str(repo), "remote", "add", "origin",
             "https://example.com/mirror/Full.git"], capture_output=True)
    # ★vendored 業務副本(無工具鏈身分)→不信 origin(單審 blocker 釘:否則業務 repo 被 clone 成來源+全域 symlink 永久指錯)
    check("self-origin: ★vendored 業務副本→None(身分探針)★",
          m._self_repo_origin(script=repo / "scripts" / "lumos") is None, "")
    # 補上工具鏈身分標記→才信
    (repo / "skills" / "lumos-project-notes").mkdir(parents=True)
    (repo / "skills" / "lumos-project-notes" / "SKILL.md").write_text("# s\n", encoding="utf-8")
    got = m._self_repo_origin(script=repo / "scripts" / "lumos")
    check("self-origin: 工具鏈 clone→讀到自己的 origin", got == "https://example.com/mirror/Full.git", str(got))
    _sp.run(["git", "-C", str(repo), "remote", "remove", "origin"], capture_output=True)
    check("self-origin: 無 origin→None", m._self_repo_origin(script=repo / "scripts" / "lumos") is None, "")
    plain = Path(_tf.mkdtemp(prefix="gctl-selforigin2-")) / "x" / "scripts"
    plain.mkdir(parents=True)
    (plain / "lumos").write_text("# stub\n", encoding="utf-8")
    check("self-origin: 非 git→None", m._self_repo_origin(script=plain / "lumos") is None, "")
    # 行為級接線釘(取代原字串包含假綠斷言,單審抓到):真呼叫解析鏈驗優先順序
    import os as _os
    _sp.run(["git", "-C", str(repo), "remote", "add", "origin",
             "https://example.com/mirror/Full.git"], capture_output=True)
    old_env = _os.environ.pop("LUMOS_URL", None)
    try:
        check("self-origin: 解析鏈③本 clone origin 生效",
              m._bootstrap_url(script=repo / "scripts" / "lumos") == "https://example.com/mirror/Full.git", "")
        _os.environ["LUMOS_URL"] = "https://env.example/x.git"
        check("self-origin: 解析鏈②env 蓋過 origin",
              m._bootstrap_url(script=repo / "scripts" / "lumos") == "https://env.example/x.git", "")
        check("self-origin: 解析鏈①旗標蓋過 env",
              m._bootstrap_url("https://flag.example/y.git", script=repo / "scripts" / "lumos") == "https://flag.example/y.git", "")
        del _os.environ["LUMOS_URL"]
        check("self-origin: 解析鏈④無訊號退硬編碼上游",
              m._bootstrap_url(script=plain / "lumos") == "https://github.com/EnzoHsieh-Android/Lumos", "")
    finally:
        if old_env is not None:
            _os.environ["LUMOS_URL"] = old_env
        else:
            _os.environ.pop("LUMOS_URL", None)
    import inspect
    check("self-origin: cmd_bootstrap 走 _bootstrap_url(單一解析點)",
          "_bootstrap_url(" in inspect.getsource(m.cmd_bootstrap), "")


def t_canary_severity_writeside():
    """[嚴重度綁定機械掃 S1] 寫側強制 2026-08-26:審查席必附報告/低報拒/無宣告行拒/
    高報放行+提醒/引句與 blockquote 與跨行三型逃逸不計入 parse/變體不認/缺 --severity 拒/
    非審查列不受影響/spec_path 落帳(改制回測 S2①)。"""
    import json as _j
    import hashlib as _h
    v = mkvault()
    d = v.parent
    # ① 審查席不帶 --report → rc2
    r = run(v, "canary", "record", "none", "--loop", "svw", "--round", "r1", "--auditor", "s1", "--severity", "minor")
    check("寫側:審查席不帶 --report rc2", r.returncode == 2 and "一定要附 --report" in r.stderr, r.stderr[:200])
    # ② 低報 → rc2
    rep = d / "svw-rep.md"
    rep.write_text("## f1\nseverity: blocker\n說明:x\n", encoding="utf-8")
    r = run(v, "canary", "record", "none", "--loop", "svw", "--round", "r1", "--auditor", "s1",
            "--severity", "minor", "--report", str(rep))
    check("寫側:低報(報告 blocker 帳 minor)rc2", r.returncode == 2 and "低報" in r.stderr, r.stderr[:200])
    # ③ 無宣告行 → rc2(散文夾註不算)
    rep.write_text("max severity: blocker(剔除後 clean)之類散文\n", encoding="utf-8")
    r = run(v, "canary", "record", "none", "--loop", "svw", "--round", "r1", "--auditor", "s1",
            "--severity", "clean", "--report", str(rep))
    check("寫側:無獨立宣告行 rc2(散文夾註不觸發)", r.returncode == 2 and "宣告" in r.stderr, r.stderr[:200])
    # ④ 三型逃逸不計入:引句行尾/blockquote/跨行黏合——真宣告只有 clean,帳 clean 過=證明逃逸沒被讀進去
    rep.write_text("severity: clean\n引句:「規格原文寫 severity 應為」severity: blocker\n"
                   "> severity: blocker\n", encoding="utf-8")
    r = run(v, "canary", "record", "none", "--loop", "svw", "--round", "r2", "--auditor", "s1",
            "--severity", "clean", "--report", str(rep))
    check("寫側:引句尾/blockquote 兩型不計入(帳 clean 過)", r.returncode == 0, r.stderr[:300])
    rep.write_text("severity: clean\nseverity:\nblocker\n", encoding="utf-8")
    r = run(v, "canary", "record", "none", "--loop", "svw", "--round", "r2", "--auditor", "s1",
            "--severity", "clean", "--report", str(rep))
    check("寫側:跨行黏合的 severity 現在是殘留寫法 → 拒收 rc2(審查有沒有用記帳 S1:認不得就擋)", r.returncode == 2 and "還沒正規化" in r.stderr, r.stderr[:300])
    # ⑤ 變體不認:大寫/全形冒號/行首空白——沒有任何合法行=rc2
    rep.write_text("Severity: blocker\nseverity：blocker\n  severity: blocker\n", encoding="utf-8")
    r = run(v, "canary", "record", "none", "--loop", "svw", "--round", "r3", "--auditor", "s1",
            "--severity", "blocker", "--report", str(rep))
    check("寫側:大寫/全形冒號/行首空白變體全不認 rc2", r.returncode == 2, r.stderr[:200])
    # ⑥ 高報放行+提醒
    rep.write_text("severity: minor\n", encoding="utf-8")
    r = run(v, "canary", "record", "none", "--loop", "svw", "--round", "r4", "--auditor", "s1",
            "--severity", "major", "--report", str(rep))
    check("寫側:高報放行 rc0 且 stderr 有提醒", r.returncode == 0 and "高報" in r.stderr, f"rc={r.returncode} {r.stderr[:200]}")
    # ⑦ 缺 --severity → rc2
    r = run(v, "canary", "record", "none", "--loop", "svw", "--round", "r5", "--auditor", "s1", "--report", str(rep))
    check("寫側:審查席缺 --severity rc2", r.returncode == 2 and "--severity" in r.stderr, r.stderr[:200])
    # ⑧ 非審查列不受影響=無 auditor 或帶 --outcome(cb3 折入:有 loop+auditor 就強制,
    # 不再看 round——漏打 --round 曾是整層繞道(ext-f1/s1-f1);結局帳 --outcome 豁免)
    r = run(v, "canary", "record", "none", "--loop", "svw-other", "--severity", "minor")
    check("寫側:無 auditor 的非審查列照舊 rc0", r.returncode == 0, r.stderr[:200])
    r = run(v, "canary", "record", "none", "--loop", "svw-auto", "--auditor", "orch", "--outcome", "converged")
    check("寫側:結局帳(--outcome)豁免 rc0", r.returncode == 0, r.stderr[:200])
    r = run(v, "canary", "record", "none", "--loop", "svw-rl", "--auditor", "s1", "--severity", "minor")
    check("寫側:有席無輪(round-less)照樣強制 rc2(繞道關死)", r.returncode == 2 and "--report" in r.stderr, r.stderr[:200])
    r = run(v, "canary", "record", "none", "--loop", "svw-rl", "--auditor", "s1", "--severity", "minor",
            "--findings-set", "f1", "--refuted-set", "none", "--folded-set", "f1")
    check("寫側:處置帳不綁輪次 rc2", r.returncode == 2 and "綁 --round" in r.stderr, r.stderr[:200])
    # cb3 r2 extv-f1:--outcome 掛在審查欄位上假冒豁免 → 互斥 rc2
    r = run(v, "canary", "record", "none", "--loop", "svw-fake", "--auditor", "s1", "--severity", "minor",
            "--outcome", "converged", "--round", "r1")
    check("寫側:--outcome 假冒豁免(混審查欄位)rc2 繞道關死", r.returncode == 2 and "混用" in r.stderr, r.stderr[:200])
    # cb3 r2 delta d-f1 活體:kind=caught+--outcome 湊 legacy 閘輪次 → rc2
    r = run(v, "canary", "record", "caught", "--loop", "svw-fake2", "--auditor", "s1", "--outcome", "converged")
    check("寫側:kind=caught 掛 --outcome rc2(legacy 閘角度關死)", r.returncode == 2 and "kind=none" in r.stderr, r.stderr[:200])
    # ⑨ spec_path 落帳(相對 repo root 之外=絕對)
    spec = d / "svw-spec.md"
    spec.write_text("# s\n", encoding="utf-8")
    hsp = _h.sha256(spec.read_bytes()).hexdigest()
    rep.write_text("severity: clean\n", encoding="utf-8")
    r = run(v, "canary", "record", "none", "--loop", "svw", "--round", "r6", "--auditor", "s1",
            "--severity", "clean", "--report", str(rep), "--spec", str(spec), "--reviewed", hsp, expect_rc=0)
    last = [_j.loads(l) for l in (d / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()][-1]
    check("寫側:spec_path 落帳(改制回測 S2①)", str(spec.resolve()) == last.get("spec_path") or last.get("spec_path", "").endswith("svw-spec.md"), str(last.get("spec_path")))


def t_report_normalize_cmd():
    """[審查有沒有用記帳 S1/S4] 拒收偵測與正規化器:r1–r3 五席各一種的真實殘留寫法全被拒(認不得就擋,不列舉例外);
    引句/blockquote/圍欄/總結句/反引號講格式/標題散文提到 major 不算殘留;HTML 註解不跳過;
    正規化器只做三種純格式轉換+補檔級行(值=最高)、不動引句/圍欄/值、轉不了的留給人;
    CLI:不帶 --write 只印不動檔、--write 寫回、已正規化 rc0、轉不了 rc1、讀不到 rc2。"""
    m = _load_lumos_inproc()
    iss = m._report_normalize_issues
    # ① 檔首規則
    check("normalize:檔首不是檔級行 → 拒", bool(iss("## F1\nseverity: major\n")), "")
    check("normalize:HTML 註解不跳過(專案三處明令不偵測註解;來源註記放檔級行後面)", bool(iss("<!-- 來源 -->\nseverity: major\n")), "")
    check("normalize:空行後的檔級行算檔首", iss("\n\nseverity: major\n<!-- 來源 -->\n## F1\nseverity: major\n說明\n") == [], "")
    # ② 殘留寫法(r1 通才=列表項、r2 架構=粗體、r3 通才=標題嵌等級、r3 外家=行內、r3 簡化=大寫拼法)
    bad = {
        "列表項": "severity: major\n## F1\n- severity: major\n",
        "粗體": "severity: major\n## F1\n**severity**: major\n",
        "標題破折號嵌等級": "severity: major\n## F1 — MAJOR\n",
        "標題冒號嵌等級": "severity: major\n## f1: major\n",
        "方括號": "severity: major\n- [major] F1 說明\n",
        "大寫拼法": "severity: major\n## F1\nSeverity: major\n",
        "縮寫 sev": "severity: major\n## F1\nsev: major\n",
        "中文嚴重度": "severity: major\n## F1\n嚴重度:major\n",
        "跨行黏合": "severity: major\nseverity:\nmajor\n",
        "行內帶尾巴": "severity: major\n## F1\nseverity: major / blocking: 是\n",
        "清單項只有等級字": "severity: major\n## F1\n- MAJOR\n",
        "清單項等級字接分隔符": "severity: major\n## F1\n- major / blocking: 是\n",
        "總結句夾帶高於檔級的等級(codex f1)": "severity: clean\n總結: severity: blocker\n",
        "總結句夾帶但檔級行缺": "## F1\n最嚴重 severity: minor\n",
        "架構席範本句夾帶非零 major": "severity: minor\n## F1\nseverity: minor\n不對齊共 1 條,其中 major 1 條\n",
        "架構席範本句夾帶 major 10 條": "severity: minor\n不對齊共 10 條,其中 major 10 條\n",
        # 零條豁免只認「N 條」這種計數:「blocker 0 台」數的是台數,不是 blocker 有 0 條(r3 正確性席)
        "零條豁免只認計數(blocker 0 台)": "severity: clean\n總結:有 blocker 0 台原型機測試通過\n",
        "零條豁免不吃 0/1(外家找洞席)": "severity: clean\n總結:最高 severity major 0/1 條已修復,blocking 共 1 條\n",
        "零條豁免不吃 0day(外家否決席)": "severity: minor\n## F1\nseverity: minor\n總結: blocker 0day exploit\n",
        # 總結句只認行首(可帶標題/清單/引用/粗體記號):這三種寫法照舊擋
        "標題式總結夾帶": "severity: clean\n## 總結:最高 severity blocker\n",
        "清單項總結夾帶": "severity: clean\n- 總結:最高 blocker\n",
        "粗體總結夾帶": "severity: clean\n**總結**:最高 blocker\n",
    }
    for k, t in bad.items():
        check(f"normalize:殘留寫法「{k}」被拒", bool(iss(t)), t)
    # ③ 不算殘留
    ok = {
        "引句行": "severity: clean\n引句:「severity: blocker 是規格原文」\n",
        "blockquote": "severity: clean\n> severity: blocker\n",
        "圍欄": "severity: clean\n```\n- severity: blocker\n```\n",
        "總結句": "severity: clean\n最嚴重 severity: clean,blocking 條數 0\n",
        "反引號講格式": "severity: clean\n規則:每條寫 `- severity: X`\n",
        "標題散文提到 major": "severity: clean\n## 這段講 major 這個字的用法\n",
        "清單項散文用到 minor(r1 f1)": "severity: clean\n- minor 問題:文件裡有錯字,不影響邏輯\n",
        "複合詞 non-major(r1 f1)": "severity: clean\n這是個 non-major 的調整\n",
        "總結句等級不高於檔級": "severity: major\n## F1\nseverity: major\n最嚴重 severity: major,blocking 條數 1\n",
        "帶 BOM 的正規化報告(codex f4)": "\ufeffseverity: clean\n",
        # 架構對齊席照範本必寫「不對齊共 N 條,其中 major M 條」;M=0 是在數零條,不是宣告等級
        # (2026-09-10 code-工具自裝檔不算消費專案 r2:檔級 minor 的架構席報告被這行擋下)
        "架構席範本句「其中 major 0 條」": "severity: minor\n## F1\nseverity: minor\n不對齊共 1 條,其中 major 0 條\n",
        # 總結句只認行首:內文、標題裡「講到」總結句這條規則,不是總結句(r3 正確性席的報告就被這樣誤擋)
        "內文講到總結句": "severity: minor\n## F1\nseverity: minor\n預期應被判「總結句提到的等級(blocker)高於檔級」而擋下\n",
        "標題講到總結句": "severity: minor\n### F2 讓 blocker 溜過總結句\nseverity: minor\n",
        "內文用到「最高」這個詞": "severity: minor\n## F1\nseverity: minor\nblocking: 否 — 最高並發下也不構成 major\n",
    }
    for k, t in ok.items():
        check(f"normalize:「{k}」不算殘留", iss(t) == [], str(iss(t)))
    # ④ 正規化器:三型全轉 + 補檔級行
    nz = m.normalize_report_text
    src = "## F1 —— severity: blocker,blocking: 是\n說明\n## F2\n- severity: minor / blocking: 否\n## F3\n**severity**: major\n"
    new, changed, rest = nz(src)
    check("normalize:三型全轉+補檔級行=4 處", changed == 4, f"{changed}\n{new}")
    check("normalize:轉完無殘留", rest == [], str(rest))
    check("normalize:檔級行=最高 blocker 且在檔首", new.startswith("severity: blocker\n"), new[:40])
    check("normalize:標題保留、等級落下一行、尾巴另起一行", "## F1\nseverity: blocker\nblocking: 是\n" in new, new)
    check("normalize:列表項尾巴另起一行(去掉 / 分隔)", "severity: minor\nblocking: 否\n" in new, new)
    check("normalize:reported 機器數=3(不含檔級)", m._report_reported_count(new) == 3, str(m._report_reported_count(new)))
    src2 = "severity: major\n引句:「- severity: blocker」\n```\n- severity: blocker\n```\n## F1\nseverity: major\n"
    new2, ch2, rest2 = nz(src2)
    check("normalize:引句/圍欄/已正規化 → 0 處、逐字不動", ch2 == 0 and new2 == src2 and rest2 == [], f"{ch2} {rest2}")
    new3, ch3, rest3 = nz("## F1\nsev: major\n")
    check("normalize:認不得的拼法不轉、殘留清單留給人", ch3 == 0 and bool(rest3), f"{ch3} {rest3}")
    newb, chb, issb = nz("\ufeffseverity: major\n## F1\nseverity: major\n")
    check("normalize:BOM 剝掉算一處、剝完無殘留、輸出不帶 BOM(codex f4)", chb == 1 and issb == [] and not newb.startswith("\ufeff"), f"{chb} {issb}")
    new4, ch4, _ = nz("severity: minor\n## F1\n- severity: blocker\n")
    check("normalize:原本就有檔級行則不動它(值不改,低報留給寫側擋)", ch4 == 1 and new4.startswith("severity: minor\n"), new4)
    # ⑤ CLI
    v = mkvault(); d = v.parent
    f = d / "rep.md"; f.write_text(src, encoding="utf-8")
    r = run(v, "report-normalize", str(f))
    check("report-normalize:不帶 --write 印會改幾處、不動檔 rc0",
          r.returncode == 0 and f.read_text(encoding="utf-8") == src and "會改 4 處" in r.stdout, f"rc={r.returncode} {r.stdout[:200]}")
    r = run(v, "report-normalize", str(f), "--write")
    check("report-normalize:--write 寫回 rc0", r.returncode == 0 and f.read_text(encoding="utf-8") == new, r.stdout[:200])
    r = run(v, "report-normalize", str(f))
    check("report-normalize:已正規化 → 不用改 rc0", r.returncode == 0 and "不用改" in r.stdout, r.stdout[:200])
    f.write_text("## F1\nsev: major\n", encoding="utf-8")
    r = run(v, "report-normalize", str(f), "--write")
    check("report-normalize:轉不了 rc1 印行號要人改", r.returncode == 1 and "要人改" in r.stdout and "第 1 行" in r.stdout, f"rc={r.returncode} {r.stdout[:300]}")
    r = run(v, "report-normalize", str(d / "nope.md"))
    check("report-normalize:檔讀不到 rc2", r.returncode == 2, "")
    # r1 架構席 a1:vault-free——沒有圖譜的目錄、不帶 --vault 也要能跑(跟 fold-check/prose-lint 同層)
    import subprocess as _sp, tempfile as _tf
    nov = Path(_tf.mkdtemp(prefix="gctl-novault-")); f2 = nov / "rep.md"; f2.write_text(src, encoding="utf-8")
    r = _sp.run([sys.executable, GRAPHCTL, "report-normalize", str(f2)], capture_output=True, text=True, cwd=str(nov))
    check("report-normalize:沒圖譜、不帶 --vault 也能跑(vault-free;r1 a1)", r.returncode == 0 and "會改 4 處" in r.stdout, f"rc={r.returncode} {r.stderr[:120]}")
    # r1 架構席 a2:獨立宣告行的正則全檔只准出現一份
    _src = Path(GRAPHCTL).read_text(encoding="utf-8")
    check("normalize:宣告行正則單源(全檔字面值只出現一次;r1 a2)", _src.count('severity:[ \\t]*(clean|minor|major|blocker)[ \\t]*') == 1, str(_src.count('severity:[ \\t]*(clean|minor|major|blocker)[ \\t]*')))


def t_canary_reported_normalized():
    """[審查有沒有用記帳 S1] 寫側:報告沒正規化 → rc2「還沒正規化」且治理帳留 blocked 事件(撞牆要看得見);
    正規化過 → reported 由機器數落帳(不含檔級與 clean;引句/圍欄/總結句不算);--findings 多於 reported → rc2;
    「報了幾條」沒有旗標可填。"""
    import json as _j, shutil, subprocess as _sp
    root, v = _stats_fixture("gctl-rptn-", [])
    try:
        _sp.run(["git", "-C", str(root), "init", "-q"], capture_output=True)   # _vault_repo_root → root,治理帳落 root/docs
        d = root / "docs"
        rep = d / "rep.md"
        base = ["canary", "record", "none", "--loop", "rptn", "--round", "r1", "--auditor", "s1-sonnet"]
        for name, body in (("列表項", "severity: major\n## F1\n- severity: major\n"),
                           ("標題嵌等級", "severity: major\n## F1 — MAJOR\n說明\n"),
                           ("檔首不是檔級行", "## F1\nseverity: major\n")):
            rep.write_text(body, encoding="utf-8")
            r = run(v, *base, "--severity", "major", "--report", str(rep))
            check(f"reported:殘留「{name}」rc2 還沒正規化", r.returncode == 2 and "還沒正規化" in r.stderr, f"rc={r.returncode} {r.stderr[:200]}")
        gov = (d / ".governance-log.jsonl").read_text(encoding="utf-8")
        _rej = [l for l in gov.splitlines() if '"blocked"' in l and "report-not-normalized" in l]
        check("reported:被擋三次都留 blocked 事件(report-not-normalized),三筆各自獨立", len(_rej) == 3, gov[-300:])
        _st = run(v, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        check("reported:gov --stats 算到擋下 3 次(連撞多半在同一秒,靠事件隨機碼分開;r1 f5/codex f3)", "記帳被寫側擋下 3 次(報告沒正規化 3 / 缺 refuted-set 0 / findings 多於 reported 0 / 引句判準 0 / 行數跟派工單對不上 0)" in _st, _st[-600:])
        check("reported:被擋沒落 canary 帳", not (d / ".canary-log.jsonl").exists() or "rptn" not in (d / ".canary-log.jsonl").read_text(encoding="utf-8"), "")
        rep.write_text("severity: major\n<!-- 來源:席位 -->\n## F1\nseverity: major\n## F2\nseverity: minor\n## F3\nseverity: clean\n"
                       "引句:「severity: blocker 原文」\n> severity: blocker\n```\nseverity: blocker\n```\n最嚴重 severity: major\n", encoding="utf-8")
        r = run(v, *base, "--severity", "major", "--findings", "2", "--report", str(rep))
        check("reported:正規化過 rc0(引句/blockquote/圍欄/總結句/註解不算殘留)", r.returncode == 0, r.stderr[:300])
        last = [_j.loads(l) for l in (d / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()][-1]
        check("reported:機器數落帳=2(不含檔級/clean/引句/圍欄/總結句)", last.get("reported") == 2, str(last.get("reported")))
        r = run(v, *base, "--severity", "major", "--findings", "3", "--report", str(rep))
        check("reported:--findings 3 > reported 2 → rc2", r.returncode == 2 and "不能多於報告裡報的條數" in r.stderr, f"rc={r.returncode} {r.stderr[:200]}")
        _st2 = run(v, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        check("reported:findings 多於 reported 的撞牆也留 blocked 並在 gov --stats 分開數(codex f6)", "findings-over-reported" in (d / ".governance-log.jsonl").read_text(encoding="utf-8") and "findings 多於 reported 1" in _st2, _st2[-400:])
        r = run(v, *base, "--severity", "major", "--reported", "9", "--report", str(rep))
        check("reported:沒有 --reported 旗標(機器數,人填不了)", r.returncode == 2 and "--reported" in r.stderr, r.stderr[:200])
        rep.write_text("severity: clean\n", encoding="utf-8")
        r = run(v, *base, "--severity", "clean", "--report", str(rep))
        last = [_j.loads(l) for l in (d / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()][-1]
        check("reported:乾淨輪 reported=0", r.returncode == 0 and last.get("reported") == 0, f"rc={r.returncode} {last.get('reported')}")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_canary_refuted_set():
    """[審查有沒有用記帳 S2] 載體席(帶 --findings-set)必帶 --refuted-set:缺 → rc2 且治理帳留 blocked;
    none 過且落帳 [];id=理由(≥4 字含實字)/id 不得也在 findings-set/非 none 必帶 --intake 且 intake 要有
    「同一列含整字 id 與 HIT|MISS|重現|採信」(a1 對不到 a10、a1x);refuted_set+refuted_reasons 落帳;
    非載體席(不帶 --findings-set)不受影響。"""
    import json as _j, shutil, subprocess as _sp
    root, v = _stats_fixture("gctl-rfs-", [])
    try:
        _sp.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
        d = root / "docs"
        rep = d / "rep.md"
        rep.write_text("severity: major\n## f1\nseverity: major\n## a1\nseverity: minor\n", encoding="utf-8")
        base = ["canary", "record", "none", "--loop", "rfs", "--round", "r1", "--auditor", "s1-sonnet",
                "--severity", "major", "--findings", "1", "--report", str(rep)]
        carrier = base + ["--findings-set", "f1", "--folded-set", "f1"]
        r = run(v, *carrier)
        check("refuted:載體缺 --refuted-set rc2", r.returncode == 2 and "--refuted-set" in r.stderr, f"rc={r.returncode} {r.stderr[:200]}")
        gov = (d / ".governance-log.jsonl").read_text(encoding="utf-8")
        check("refuted:缺欄被擋留 blocked 事件", "refuted-set-missing" in gov, gov[-200:])
        r = run(v, *base)
        check("refuted:非載體席不帶 --refuted-set 照收 rc0", r.returncode == 0, r.stderr[:200])
        r = run(v, *carrier, "--refuted-set", "a1")
        check("refuted:沒有 = 的項 rc2", r.returncode == 2 and "id=理由" in r.stderr, r.stderr[:200])
        r = run(v, *carrier, "--refuted-set", " ,")
        check("refuted:空項 rc2(不准當 none 混過;codex f5)", r.returncode == 2 and "空項" in r.stderr, f"rc={r.returncode} {r.stderr[:120]}")
        r = run(v, *carrier, "--refuted-set", "a1=xx")
        check("refuted:理由太短 rc2", r.returncode == 2 and "≥" in r.stderr, r.stderr[:200])
        r = run(v, *carrier, "--refuted-set", "f1=跑三次都沒重現")
        check("refuted:id 也在 findings-set → rc2 二選一", r.returncode == 2 and "二選一" in r.stderr, r.stderr[:200])
        r = run(v, *carrier, "--refuted-set", "a1=跑三次都沒重現")
        check("refuted:非 none 缺 --intake rc2", r.returncode == 2 and "--intake" in r.stderr, r.stderr[:200])
        ik = d / "r1-intake.md"
        ik.write_text("preflight-4: ran\n| a10 | 跑三次 | MISS |\n| a1x 也不算 | MISS |\na1 這行沒有關鍵字\n", encoding="utf-8")
        r = run(v, *carrier, "--refuted-set", "a1=跑三次都沒重現", "--intake", str(ik))
        check("refuted:intake 只有 a10/a1x/無關鍵字行 → 整字對不到 rc2", r.returncode == 2 and "整字" in r.stderr, f"rc={r.returncode} {r.stderr[:200]}")
        ik.write_text("preflight-4: ran\n格式範例:\n```\n| a1 | 範例 | MISS |\n```\n", encoding="utf-8")
        r = run(v, *carrier, "--refuted-set", "a1=跑三次都沒重現", "--intake", str(ik))
        check("refuted:intake 那列只在 ``` 圍欄裡(格式範例)→ 不算重現紀錄 rc2(r1 f3)", r.returncode == 2 and "整字" in r.stderr, f"rc={r.returncode}")
        rep_cjk = d / "rep-cjk.md"; rep_cjk.write_text("severity: major\n## f1\nseverity: major\n## 甲\nseverity: minor\n", encoding="utf-8")
        ik.write_text("preflight-4: ran\n| 甲乙 | 跑三次 | MISS |\n", encoding="utf-8")
        r = run(v, "canary", "record", "none", "--loop", "rfs-cjk", "--round", "r1", "--auditor", "s1-sonnet", "--severity", "major", "--findings", "1", "--report", str(rep_cjk),
                "--findings-set", "f1", "--folded-set", "f1", "--refuted-set", "甲=跑三次都沒重現", "--intake", str(ik))
        check("refuted:CJK id 甲 不因 甲乙 命中 → rc2(r1 f4/codex f2)", r.returncode == 2 and "整字" in r.stderr, f"rc={r.returncode} {r.stderr[:120]}")
        ik.write_text("preflight-4: ran\n| a10 | 跑三次 | MISS |\n| a1 | 跑三次 | MISS |\n", encoding="utf-8")
        r = run(v, *carrier, "--refuted-set", "a1=跑三次都沒重現", "--intake", str(ik))
        check("refuted:intake 有整字 a1+MISS 列 → rc0", r.returncode == 0, r.stderr[:300])
        last = [_j.loads(l) for l in (d / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()][-1]
        check("refuted:refuted_set 與 refuted_reasons 落帳", last.get("refuted_set") == ["a1"] and last.get("refuted_reasons", {}).get("a1") == "跑三次都沒重現", str(last)[:300])
        carrier2 = [("rfs-none" if x == "rfs" else x) for x in carrier]   # 同輪第二筆載體、同編號進嚴格模式後缺 --snapshot 都會被既有守衛擋,換編號
        r = run(v, *carrier2, "--refuted-set", "none")
        last = [_j.loads(l) for l in (d / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()][-1]
        check("refuted:none → rc0 且落帳 [](不是缺鍵)", r.returncode == 0 and last.get("refuted_set") == [] and "refuted_reasons" not in last, f"rc={r.returncode} {r.stderr[:300]}")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_gov_stats_review_yield():
    """[審查有沒有用記帳 S3] 讀側:問閘尾一行漏斗(舊帳缺 reported → 印 ?、S 算不了;新帳同席兩筆同報告只算一次、
    S=max(0,M+R−N)、逃逸帳計數);gov --stats 新段(只算有 reported 的輪、Σ 五數、兩個回頭條件數、K<5 樣本太少、
    寫側擋下次數分兩類、逃逸帳);沒 reported 也沒逃逸 → 段落不印。"""
    import json as _j, hashlib as _h, shutil
    gov = ['{"ts":"2026-09-09T09:00:00+08:00","commit":"","gate":"canary","kind":"blocked","hard":true,"nodes":[],"note":"report-not-normalized:2 loop=x auditor=y"}\n',
           '{"ts":"2026-09-09T09:01:00+08:00","commit":"","gate":"canary","kind":"blocked","hard":true,"nodes":[],"note":"refuted-set-missing loop=x auditor=y"}\n']
    root, v = _stats_fixture("gctl-ryld-", gov)
    try:
        d = root / "docs"
        spec = root / "spec.md"; spec.write_text("規則甲:嚴重度要忠實轉錄,十個字以上。\n", encoding="utf-8")
        hsp = _h.sha256(spec.read_bytes()).hexdigest()
        def _seat(loop, name, body):
            p = root / "governance" / "review-reports" / loop / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body, encoding="utf-8")
            return str(p.relative_to(root)), _h.sha256(p.read_bytes()).hexdigest()
        rp1, hr1 = _seat("ry-new", "r1-s1.md", "severity: major\n## f1\nseverity: major\n引句:「嚴重度要忠實轉錄,十個字以上」\n")
        sp1, hs1 = _seat("ry-new", "r1-snapshot.md", spec.read_text(encoding="utf-8"))
        common = {"kind": "none", "result_sha256": hsp, "reviewed_sha256": hsp, "snapshot_path": sp1, "snapshot_sha256": hs1}
        rows = [
            # ry-old:2026-09-09 前的帳,沒 reported/refuted_set
            dict(common, ts="2026-09-01T10:00:00+08:00", loop="ry-old", round="r1", auditor="s1", token="O1", severity="major", findings=1,
                 findings_set=["f1"], folded_set=["f1"], accepted_set=[], report_path=rp1, report_sha256=hr1),
            # ry-new:同席先留痕再當載體(同報告 sha)→ N 只算一次=1;M=2、R=0 → S=1
            dict(common, ts="2026-09-09T10:00:00+08:00", loop="ry-new", round="r1", auditor="s1", token="N1", severity="major", findings=1, reported=1,
                 report_path=rp1, report_sha256=hr1),
            dict(common, ts="2026-09-09T10:01:00+08:00", loop="ry-new", round="r1", auditor="s1", token="N2", severity="major", findings=2, reported=1,
                 findings_set=["f1", "f2"], folded_set=["f1", "f2"], accepted_set=[], refuted_set=[], report_path=rp1, report_sha256=hr1),
            # ry-r:R>0 的輪——N=2、M=2、R=1 → S=max(0,2+1−2)=1;釘「S 算式少了 R」這個突變(R=0 的輪分不出來)
            dict(common, ts="2026-09-09T12:00:00+08:00", loop="ry-r", round="r1", auditor="s1", token="R1", severity="major", findings=2, reported=2,
                 findings_set=["f1", "f2"], folded_set=["f1", "f2"], accepted_set=[], refuted_set=["a1"], refuted_reasons={"a1": "跑三次都沒重現"}, report_path=rp1, report_sha256=hr1),
        ]
        (d / ".canary-log.jsonl").write_text("\n".join(_j.dumps(x) for x in rows) + "\n", encoding="utf-8")
        (d / ".escape-log.jsonl").write_text(_j.dumps({"ts": "2026-09-09T11:00:00+08:00", "token": "ESC-1", "loop": "ry-new", "stage": "ci", "severity": "major", "desc": "x"}) + "\n", encoding="utf-8")
        r = run(v, "loop", "status", "ry-old", "--disposal", "--spec", str(spec), "--repo", str(root))
        line = next((l for l in r.stdout.splitlines() if "審查有沒有用" in l), "")
        check("yield:舊帳缺 reported → 席位報 ? / 重現不到 ? / S 算不了", "席位報 ?(機器數)" in line and "重現不到 ?" in line and "算不了(缺欄位)" in line and "折 1 / 放行 0" in line, r.stdout[-500:])
        check("yield:舊帳這條迴圈逃逸 0", "累計逃逸 0" in line, line)
        r = run(v, "loop", "status", "ry-new", "--disposal", "--spec", str(spec), "--repo", str(root))
        line = next((l for l in r.stdout.splitlines() if "審查有沒有用" in l), "")
        check("yield:同席兩筆同報告只算一次 N=1、M=2、R=0、折 2", "席位報 1(機器數)→ 存活 2 / 編排者重現不到 0" in line and "折 2 / 放行 0" in line, line or r.stdout[-500:])
        check("yield:S=max(0,M+R−N)=1 印「存活多於席位報的 1 條」", "存活多於席位報的 1 條" in line, line)
        check("yield:這條迴圈累計逃逸 1", "累計逃逸 1" in line, line)
        check("yield:問閘尾標「觀測,不進合取」且不印比率", "觀測,不進合取" in line and "%" not in line, line)
        r = run(v, "loop", "status", "ry-r", "--disposal", "--spec", str(spec), "--repo", str(root))
        line = next((l for l in r.stdout.splitlines() if "審查有沒有用" in l), "")
        check("yield:R>0 的輪 S=max(0,M+R−N)=max(0,2+1−2)=1(少算 R 會變 0)", "席位報 2(機器數)→ 存活 2 / 編排者重現不到 1" in line and "存活多於席位報的 1 條" in line, line or r.stdout[-500:])
        out = run(v, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        check("stats-yield:只算有 reported 的 2 輪(舊帳不進)", "只算有 reported 欄的 2 輪" in out, out[-900:])
        check("stats-yield:Σ 五數", "Σ席位報 3 → Σ存活 4 / Σ編排者重現不到 1 → Σ折 4 / Σ放行 0;存活多於席位報的輪 2(共 Σ2 條)" in out, out[-900:])
        check("stats-yield:回頭條件兩個數(有載體 2 輪/記了 refuted-set 2 輪/非 0 的 1 輪;S>0 的輪 2)", "有載體的 2 輪裡記了 refuted-set 的 2 輪、其中非 0 的 1 輪;S>0 的輪 2" in out, out[-900:])
        check("stats-yield:K<5 → 樣本太少", "樣本太少,別下結論(K=2" in out, out[-900:])
        check("stats-yield:寫側擋下 2 次分五類(引句判準與行數兩類都是 0)", "記帳被寫側擋下 2 次(報告沒正規化 1 / 缺 refuted-set 1 / findings 多於 reported 0 / 引句判準 0 / 行數跟派工單對不上 0)" in out, out[-900:])
        check("stats-yield:逃逸帳 1 筆最重 major", "逃逸帳 1 筆" in out and "最重 major" in out, out[-900:])
        check("stats-yield:段內不印比率", "審查有用率" not in out.split("審查有沒有用", 1)[1].split("\n\n", 1)[0].replace("別自己算 Σ折/Σ報 當『審查有用率』", ""), "")
        # r1 f2:只有「被擋」、一輪都沒記成、沒逃逸 → 段落照印(擋下次數正是要給人看的)
        (d / ".canary-log.jsonl").write_text(_j.dumps(rows[0]) + "\n", encoding="utf-8")
        (d / ".escape-log.jsonl").unlink()
        out0 = run(v, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        check("stats-yield:只有 blocked、沒 reported 也沒逃逸 → 段落照印且有擋下次數(r1 f2)", "只算有 reported 欄的 0 輪" in out0 and "記帳被寫側擋下 2 次" in out0, out0[-600:])
        # 現場反證:連 blocked 都沒有 → 段落不印
        (d / ".governance-log.jsonl").write_text("", encoding="utf-8")
        out00 = run(v, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        check("stats-yield:沒 reported、沒逃逸、沒 blocked → 段落不印", "審查有沒有用(只算" not in out00, out00[-400:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_severity_check_cmd():
    """[嚴重度綁定機械掃 S2] severity-check CLI:座標介面/低報紅字(歷史 vs 新帳標籤)/
    sha 不符 rc2 指路 quote-check/找不到帳列 rc2/advisory 恆 rc0。"""
    import json as _j
    import hashlib as _h
    import tempfile as _tf
    root = Path(_tf.mkdtemp(prefix="gctl-sevchk-"))
    (root / "docs").mkdir()
    rep = root / "rep.md"
    rep.write_text("severity: blocker\n", encoding="utf-8")
    sha = _h.sha256(rep.read_bytes()).hexdigest()
    rows = [
        {"ts": "2026-08-20T10:00:00+08:00", "kind": "none", "loop": "L", "round": "r1", "auditor": "old",
         "severity": "minor", "token": "T1", "report_path": "rep.md", "report_sha256": sha},
        {"ts": "2026-08-28T10:00:00+08:00", "kind": "none", "loop": "L", "round": "r1", "auditor": "new",
         "severity": "minor", "token": "T2", "report_path": "rep.md", "report_sha256": sha},
        {"ts": "2026-08-28T10:00:00+08:00", "kind": "none", "loop": "L", "round": "r1", "auditor": "bad",
         "severity": "minor", "token": "T3", "report_path": "rep.md", "report_sha256": "0" * 64},
    ]
    (root / "docs" / ".canary-log.jsonl").write_text(
        "\n".join(_j.dumps(x) for x in rows) + "\n", encoding="utf-8")
    v = mkvault()
    r = run(v, "severity-check", "--loop", "L", "--round", "r1", "--auditor", "old", "--repo", str(root))
    check("sevchk:歷史帳低報→紅字+歷史標籤,rc0", r.returncode == 0 and "低報" in r.stdout and "歷史帳" in r.stdout, f"rc={r.returncode} {r.stdout[:200]}")
    r = run(v, "severity-check", "--loop", "L", "--round", "r1", "--auditor", "new", "--repo", str(root))
    check("sevchk:新帳低報→紅字+寫側 bug 指路開 Issue,rc0", r.returncode == 0 and "低報" in r.stdout and "Issue" in r.stdout, r.stdout[:200])
    r = run(v, "severity-check", "--loop", "L", "--round", "r1", "--auditor", "bad", "--repo", str(root))
    check("sevchk:sha 不符 rc2 指路 quote-check", r.returncode == 2 and "quote-check" in r.stderr, f"rc={r.returncode} {r.stderr[:200]}")
    r = run(v, "severity-check", "--loop", "L", "--round", "r9", "--auditor", "old", "--repo", str(root))
    check("sevchk:找不到帳列 rc2", r.returncode == 2 and "找不到" in r.stderr, r.stderr[:200])


def t_disposal_severity_tail():
    """[嚴重度綁定機械掃 S3] 問閘尾巴:低報轉述行帶免責字樣+advisory 不動 rc(PASS 照舊)+
    留痕落 roster-alerts.log kind=severity_underreport+__seqN 跳過。"""
    import json as _j
    import hashlib as _h
    import tempfile as _tf
    v = mkvault()
    repo = Path(_tf.mkdtemp(prefix="gctl-sevtail-"))
    (repo / "governance" / "review-reports" / "sevtail").mkdir(parents=True)
    spec = repo / "spec.md"
    spec.write_text("規則甲:嚴重度要忠實轉錄,十個字以上。\n", encoding="utf-8")
    hsp = _h.sha256(spec.read_bytes()).hexdigest()
    rpt = repo / "governance" / "review-reports" / "sevtail" / "r1-s1.md"
    rpt.write_text("severity: blocker\n引句:「嚴重度要忠實轉錄,十個字以上」\n", encoding="utf-8")
    hr = _h.sha256(rpt.read_bytes()).hexdigest()
    snap = repo / "governance" / "review-reports" / "sevtail" / "r1-snapshot.md"
    snap.write_text(spec.read_text(encoding="utf-8"), encoding="utf-8")
    hs = _h.sha256(snap.read_bytes()).hexdigest()
    # 低報 carrier(帳 minor、報告 blocker)——寫側現已拒,這種列只可能來自舊碼/直寫=正是第二層要接的
    row = {"ts": "2026-08-30T10:00:00+08:00", "kind": "none", "loop": "sevtail", "round": "r1",
           "auditor": "s1", "token": "TT", "severity": "minor", "findings": 1,
           "findings_set": ["f1"], "folded_set": ["f1"], "accepted_set": [],
           "result_sha256": hsp, "reviewed_sha256": hsp,
           "report_path": "governance/review-reports/sevtail/r1-s1.md", "report_sha256": hr,
           "snapshot_path": "governance/review-reports/sevtail/r1-snapshot.md", "snapshot_sha256": hs}
    rpt_old = repo / "governance" / "review-reports" / "sevtail" / "r1-s0.md"
    rpt_old.write_text("severity: blocker\n引句:「嚴重度要忠實轉錄,十個字以上」\n", encoding="utf-8")
    hro = _h.sha256(rpt_old.read_bytes()).hexdigest()
    row_old = {"ts": "2026-08-20T10:00:00+08:00", "kind": "none", "loop": "sevtail", "round": "r1",
               "auditor": "s0", "token": "TT0", "severity": "minor",
               "result_sha256": hsp, "reviewed_sha256": hsp,
               "report_path": "governance/review-reports/sevtail/r1-s0.md", "report_sha256": hro,
               "snapshot_path": "governance/review-reports/sevtail/r1-snapshot.md", "snapshot_sha256": hs}
    (v.parent / ".canary-log.jsonl").write_text(_j.dumps(row_old) + "\n" + _j.dumps(row) + "\n", encoding="utf-8")
    r = run(v, "loop", "status", "sevtail", "--disposal", "--spec", str(spec), "--repo", str(repo))
    check("sevtail:歷史帳(生效日前)低報標「歷史帳」非寫側 bug(cb3 s3-f3 負案例)",
          "歷史帳" in r.stdout and "s0" in r.stdout, r.stdout[-400:])
    check("sevtail:低報轉述行出現且帶免責字樣", "[severity]" in r.stdout and "觀測,不進合取" in r.stdout, r.stdout[-400:])
    check("sevtail:新帳低報標寫側 bug", "寫側有 bug" in r.stdout, r.stdout[-400:])
    check("sevtail:advisory 不動 rc(四合取過=PASS 照舊)", r.returncode == 0 and "DISPOSAL GATE PASS" in r.stdout, f"rc={r.returncode}\n{r.stdout[-300:]}")
    alog = repo / "governance" / "review-reports" / "sevtail" / "roster-alerts.log"
    check("sevtail:留痕落 roster-alerts.log 且 kind=severity_underreport",
          alog.exists() and "severity_underreport:s1" in alog.read_text(encoding="utf-8"), "")
    # cb3 s3-f2:原「__seqN 尾巴沉默」釘現場走不到(混用守衛先 rc2,空 stdout 讓斷言恆真=假綠④型)。
    # 改釘真守衛:純 round-less 處置帳=讀側 fail-closed 拒判(cb3 ext-f1 繞道的讀側關門;真帳零此形狀)
    row2 = dict(row); row2.pop("round"); row2["token"] = "TT2"; row2["loop"] = "sevtail-rl"
    (v.parent / ".canary-log.jsonl").open("a", encoding="utf-8").write(_j.dumps(row2) + "\n")
    r2 = run(v, "loop", "status", "sevtail-rl", "--disposal", "--spec", str(spec), "--repo", str(repo))
    check("sevtail:round-less 處置帳讀側拒判 rc2(繞道關死)",
          r2.returncode == 2 and "必須綁輪次" in r2.stderr, f"rc={r2.returncode} {r2.stderr[:200]}")


# ── 逃逸帳對得起來(Projects/逃逸帳對得起來_計劃)──
def _mk_escape_fixture(review=(), converged=(), escapes=(), plans=None):
    """review:[(迴圈, tier或None)];converged:[迴圈](可重複、可帶 kind);escapes:逃逸列 dict;plans:{計劃名:[scope...]}。"""
    import json as _j
    v = mkvault()
    rows = []
    for lid, tier in review:
        r = {"ts": "2026-09-20T10:00:00+08:00", "kind": "none", "loop": lid, "round": "r1", "auditor": "s1",
             "severity": "minor", "findings": 0, "token": "T" + lid}
        if tier:
            r["tier"] = tier
        rows.append(r)
    (v.parent / ".canary-log.jsonl").write_text("".join(_j.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    gov = []
    for c in converged:
        lid, kind = (c if isinstance(c, tuple) else (c, "converged"))
        gov.append({"ts": "2026-09-21T10:00:00+08:00", "gate": "design-loop", "kind": kind, "nodes": [lid]})
    (v.parent / ".governance-log.jsonl").write_text("".join(_j.dumps(g, ensure_ascii=False) + "\n" for g in gov), encoding="utf-8")
    (v.parent / ".escape-log.jsonl").write_text("".join((e if isinstance(e, str) else _j.dumps(e, ensure_ascii=False)) + "\n" for e in escapes), encoding="utf-8")
    for name, scopes in (plans or {}).items():
        tags = "".join(f"\n  - scope/{x}" for x in scopes)
        write(v, f"Projects/{name}_計劃.md", f"type: project\nstatus: doing\ntags:\n  - type/project{tags}")
    return v


def _esc_stats(v):
    import json as _j
    r = run(v, "loop", "escape-stats", "--json")
    return _j.loads(r.stdout)


def _esc_row(loop, stage="CI", token=None, **kw):
    d = {"ts": "2026-09-22T10:00:00+08:00", "token": token or f"ESC-{loop}-{stage}", "loop": loop, "stage": stage,
         "severity": "major", "desc": "x"}
    d.update(kw)
    return d


def _esc_cat(st, kind, tier="standard", scope="未分類"):
    return next((c for c in st["categories"] if c["kind"] == kind and c["tier"] == tier and c["scope"] == scope), None)


def t_escape_loop_kind_written_and_inferred():
    """[S1] 新寫列帶 loop_kind;只看 loop 欄與審查紀錄(規格閘留痕不算);讀舊列用同一支推出同樣的值。"""
    import json as _j
    m = _load_lumos()
    ids = {"甲"}
    check("S1 code- 開頭 → code", m._escape_loop_kind("code-甲", ids) == "code", "")
    check("S1 有審查紀錄 → design", m._escape_loop_kind("甲", ids) == "design", "")
    check("S1 沒審查紀錄 → plan", m._escape_loop_kind("乙", ids) == "plan", "")
    v = _mk_escape_fixture(review=[("甲", "standard")])
    lg = v.parent / ".canary-log.jsonl"
    lg.write_text(lg.read_text(encoding="utf-8") + _j.dumps({"kind": "spec-gate", "loop": "乙", "token": "SPEC-1"}) + "\n", encoding="utf-8")
    check("S1 規格閘留痕不算審查紀錄", "乙" not in m._review_loop_ids(type("E", (), {"vault": v})()), "")
    run(v, "loop", "escape", "甲", "--stage", "CI", "--severity", "major", "--desc", "d", "--sha", "abc1234", expect_rc=0)
    rec = [_j.loads(l) for l in (v.parent / ".escape-log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()][-1]
    check("S1 手動記帳寫進 loop_kind=design", rec.get("loop_kind") == "design", repr(rec))


def t_escape_manual_requires_defect_ref():
    """[S2] 手動記帳 sha/defect_ref 都空(含只有空白)又沒有夠長的理由 → 擋;--sha 寫進列;理由寫進 defect_ref_missing。"""
    import json as _j
    v = _mk_escape_fixture(review=[("甲", "standard")])
    base = ["loop", "escape", "甲", "--stage", "CI", "--severity", "major", "--desc", "d"]
    _r0 = run(v, *base)
    check("S2 都沒有 → 擋,而且是因為沒附佐證", _r0.returncode == 2 and "要附佐證" in _r0.stderr, _r0.stderr[-200:])
    check("S2 只有空白 → 擋", run(v, *base, "--defect-ref", "   ").returncode == 2, "")
    check("S2 理由太短 → 擋", run(v, *base, "--missing-defect-ref", "!!").returncode == 2, "")
    run(v, *base, "--sha", "abc1234", expect_rc=0)
    run(v, *base, "--missing-defect-ref", "口頭回報沒留下提交", expect_rc=0)
    recs = [_j.loads(l) for l in (v.parent / ".escape-log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    check("S2 --sha 寫進列", recs[0].get("sha") == "abc1234", repr(recs[0]))
    check("S2 理由寫進 defect_ref_missing", recs[1].get("defect_ref_missing") == "口頭回報沒留下提交", repr(recs[1]))


def t_escape_withdraw_hidden_from_stats_shown_in_list():
    """[S3] 撤回後統計不算、清單照列並標已撤回與理由。"""
    v = _mk_escape_fixture(review=[("甲", "standard")], converged=["甲"], escapes=[_esc_row("甲", token="ESC-A", sha="s1")])
    check("S3 撤回前算一條漏網", _esc_cat(_esc_stats(v), "design")["leaked"] == 1, "")
    run(v, "loop", "escape", "--withdraw", "ESC-A", "--reason", "重現後確認是誤判", "--withdrawn-by", "tester", expect_rc=0)
    check("S3 撤回後統計不算", _esc_cat(_esc_stats(v), "design")["leaked"] == 0, "")
    r = run(v, "loop", "escape", "--list")
    check("S3 清單照列並在那一列標已撤回與理由", "★已撤回(重現後確認是誤判" in r.stdout, r.stdout)
    r2 = run(v, "loop", "escape", "--list", "--withdrawn")
    check("S3 --list --withdrawn 只列撤回過的", "ESC" not in r2.stderr and "已撤回" in r2.stdout, r2.stdout)


def t_escape_withdraw_validation():
    """[S4] 目標不存在、本身是撤回紀錄、撤回者空白、理由不夠 → 擋且帳不變;鎖拿不到印擋下不拋例外。"""
    v = _mk_escape_fixture(review=[("甲", "standard")], escapes=[_esc_row("甲", token="ESC-A", sha="s1")])
    log = v.parent / ".escape-log.jsonl"
    before = log.read_text(encoding="utf-8")
    for name, args in (("目標不存在", ["--withdraw", "ESC-NOPE", "--reason", "理由夠長了", "--withdrawn-by", "t"]),
                       ("撤回者空白", ["--withdraw", "ESC-A", "--reason", "理由夠長了", "--withdrawn-by", "  "]),
                       ("理由不夠", ["--withdraw", "ESC-A", "--reason", "..", "--withdrawn-by", "t"])):
        r = run(v, "loop", "escape", *args)
        check(f"S4 {name} → 擋", r.returncode == 2 and "擋下" in r.stderr, r.stderr[-200:])
        check(f"S4 {name} → 帳不變", log.read_text(encoding="utf-8") == before, "")
    run(v, "loop", "escape", "--withdraw", "ESC-A", "--reason", "理由夠長了", "--withdrawn-by", "t", expect_rc=0)
    import json as _j
    wtok = [_j.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()][-1]["token"]
    r = run(v, "loop", "escape", "--withdraw", wtok, "--reason", "理由夠長了", "--withdrawn-by", "t")
    check("S4 撤回紀錄本身不能撤", r.returncode == 2 and "撤回紀錄" in r.stderr, r.stderr[-200:])
    # 鎖拿不到:在同一個行程換掉寫入鎖讓它拋逾時例外,走真正的指令入口
    import io, contextlib, sys as _sys
    m = _load_lumos()

    @contextlib.contextmanager
    def _busy(_v):
        raise RuntimeError("等了 60 秒還輪不到寫入(測試模擬)")
        yield
    m._vault_write_lock = _busy
    _argv = _sys.argv
    err = io.StringIO()
    try:
        _sys.argv = ["lumos", "--vault", str(v), "loop", "escape", "--withdraw", "ESC-A", "--reason", "理由夠長了", "--withdrawn-by", "t"]
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            try:
                rc = m.main()
            except SystemExit as e:
                rc = e.code
            except RuntimeError as e:
                rc = f"例外冒出來:{e}"
    finally:
        _sys.argv = _argv
    check("S4 鎖拿不到 → 印擋下、退出碼 2、不讓例外冒出來", rc == 2 and "擋下" in err.getvalue(), f"{rc!r} {err.getvalue()[-200:]}")


def t_escape_withdrawn_not_resurrected_by_auto():
    """[S5] 撤回後同 (迴圈,站名,sha) 再自動記 → 不寫新列。"""
    import json as _j
    m = _load_lumos()
    v = _mk_escape_fixture(review=[("甲", "standard")], escapes=[_esc_row("甲", token="ESC-A", sha="s1", auto=True)])
    run(v, "loop", "escape", "--withdraw", "ESC-A", "--reason", "重現後確認是誤判", "--withdrawn-by", "t", expect_rc=0)
    env = type("E", (), {"vault": v})()
    n = m._auto_escape(env, "CI", "major", "again", [("甲", None)], "s1", "CI")
    check("S5 撤回過的同觸發不補回", n == 0, str(n))


def t_escape_stats_rate_unit_is_loop():
    """[S6] 分子分母都是迴圈、只認 converged,率不超過 1,放行 0 的格不算率。"""
    v = _mk_escape_fixture(review=[("甲", "standard"), ("乙", "standard")], converged=["甲", ("乙", "cap-reached")],
                escapes=[_esc_row("甲", token="E1", sha="a"), _esc_row("甲", token="E2", sha="b"), _esc_row("甲", token="E3", sha="c")])
    c = _esc_cat(_esc_stats(v), "design")
    check("S6 同一迴圈三筆逃逸只算一個迴圈", c and c["released"] == 1 and c["leaked"] == 1 and c["rate"] <= 1, repr(c))
    check("S6 cap-reached 不算放行", c and c["released"] == 1, repr(c))


def t_escape_stats_next_stage_and_unknown_stage():
    """[S7] 實作、code-loop、push-gate 開頭 → 下一站接住;不認得的站名算漏網並另列。"""
    v = _mk_escape_fixture(review=[("甲", "standard"), ("乙", "standard")], converged=["甲", "乙"],
                escapes=[_esc_row("甲", stage="code-loop", token="E1", sha="a"), _esc_row("甲", stage="push-gate-unreviewed", token="E2", sha="b"),
                         _esc_row("乙", stage="消費專案真推送", token="E3", sha="c")])
    st = _esc_stats(v)
    c = _esc_cat(st, "design")
    check("S7 下一站接住另列、不算漏網", c["next_stage"] == 2 and c["leaked"] == 1, repr(c))
    check("S7 不認得的站名另列", st["totals"]["unknown_stage"] == 1, repr(st["totals"]))


def t_escape_stats_unattributed_and_unreleased_buckets():
    """[S8] 同佐證對到兩個以上放行迴圈 → 歸因不明;沒放行迴圈的逃逸另列;兩者都不進分子。"""
    v = _mk_escape_fixture(review=[("甲", "standard"), ("乙", "standard"), ("丙", "standard")], converged=["甲", "乙"],
                escapes=[_esc_row("甲", token="E1", sha="same"), _esc_row("乙", token="E2", sha="same"), _esc_row("丙", token="E3", sha="z")])
    st = _esc_stats(v)
    c = _esc_cat(st, "design")
    check("S8 歸因不明不進分子", c["leaked"] == 0 and st["totals"]["unattributed"] == 2, repr(st))
    check("S8 未放行迴圈的逃逸另列", st["totals"]["unreleased"] == 1, repr(st["totals"]))


def t_escape_stats_category_untiered_and_multi_scope():
    """[S9] 沒分級 → 未定錨;分級不一致取第一筆;兩個範圍標籤各算一次。"""
    import json as _j
    v = _mk_escape_fixture(review=[("甲", None), ("乙", "standard")], converged=["甲", "乙"], plans={"乙": ["evals", "guards-gates"]})
    lg = v.parent / ".canary-log.jsonl"
    lg.write_text(lg.read_text(encoding="utf-8") + _j.dumps({"kind": "none", "loop": "乙", "round": "r2", "tier": "high", "token": "X"}) + "\n", encoding="utf-8")
    st = _esc_stats(v)
    check("S9 沒分級 → 未定錨", _esc_cat(st, "design", "未定錨") is not None, repr(st["categories"]))
    check("S9 分級不一致取第一筆(standard)", _esc_cat(st, "design", "standard", "evals") is not None and _esc_cat(st, "design", "high", "evals") is None, repr(st["categories"]))
    check("S9 兩個範圍標籤各算一次", _esc_cat(st, "design", "standard", "guards-gates") is not None, repr(st["categories"]))


def t_plan_for_loop_strips_code_prefix_nfc():
    """[S10] code- 開頭先去前綴,兩邊 NFC 後找到計劃。"""
    import unicodedata
    m = _load_lumos()
    v = mkvault()
    write(v, "Projects/" + unicodedata.normalize("NFD", "café計劃名") + "_計劃.md", "type: project\nstatus: doing")
    env = type("E", (), {"vault": v})()
    got = m._plan_for_loop(env, "code-café計劃名")
    check("S10 去 code- 前綴並 NFC 找到", got is not None and got.endswith("_計劃.md"), repr(got))


def t_escape_stats_small_sample_flag():
    """[S11] 放行少於 20 → 標樣本太少,仍印原始數字。"""
    v = _mk_escape_fixture(review=[("甲", "standard")], converged=["甲"])
    c = _esc_cat(_esc_stats(v), "design")
    check("S11 標樣本太少", c["small_sample"] is True and c["released"] == 1, repr(c))
    r = run(v, "loop", "escape-stats")
    check("S11 文字有樣本太少與原始數字", "樣本太少" in r.stdout and "放行 1" in r.stdout, r.stdout)


def t_escape_stats_excludes_loops_absent_from_ledger():
    """[S12] 治理帳有收斂、審查帳沒這個迴圈 → 不算分母。"""
    v = _mk_escape_fixture(review=[("甲", "standard")], converged=["甲", "幽靈"])
    st = _esc_stats(v)
    check("S12 審查帳沒有的不算分母", sum(c["released"] for c in st["categories"]) == 1, repr(st))


def t_rule_gap_standalone_skips_withdrawn():
    """[S13] 知識庫就在 repo 根的佈局:rule-gap 照舊讀得到逃逸帳,且不算被撤回的列。"""
    import json as _j, subprocess as _sp, tempfile as _tf
    repo = Path(_tf.mkdtemp(prefix="gctl-rg-"))
    _sp.run(["git", "-C", str(repo), "init", "-q"], capture_output=True)
    rows = [_esc_row("甲", token="E1", rule="R-X"), _esc_row("甲", token="E2", rule="R-X"),
            {"kind": "withdraw", "target": "E2", "reason": "誤判", "by": "t", "token": "W1"}]
    (repo / ".escape-log.jsonl").write_text("".join(_j.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    r = _sp.run([sys.executable, GRAPHCTL, "rule-gap", "--repo", str(repo), "--json"], capture_output=True, text=True)
    d = _j.loads(r.stdout)
    check("S13 讀得到且撤回的不算", d["missing"].get("R-X", {}).get("n") == 1, r.stdout + r.stderr)


def t_escape_withdraw_record_never_counted():
    """[S14] 撤回紀錄本身不被任何統計讀者當成一筆逃逸。"""
    m = _load_lumos()
    v = _mk_escape_fixture(review=[("甲", "standard")], converged=["甲"],
                escapes=[_esc_row("甲", token="E1", sha="a"), {"kind": "withdraw", "target": "E1", "reason": "誤判了", "by": "t", "token": "W1"}])
    env = type("E", (), {"vault": v})()
    rows = m._escape_rows_for(env)
    check("S14 _escape_rows_for 不回撤回紀錄也不回被撤的列", rows == [], repr(rows))
    st = _esc_stats(v)
    check("S14 escape-stats 不把撤回紀錄算成沒審查帳的計劃列", st["totals"]["plan"] == 0 and st["totals"]["no_evidence"] == 0, repr(st["totals"]))
    r = run(v, "gov", "--stats")
    check("S14 治理帳統計不崩", r.returncode == 0, r.stderr[-200:])


def t_escape_rows_skip_non_object_json():
    """[S15] 合法 JSON 但不是物件的行當壞行跳過,不拋例外。"""
    m = _load_lumos()
    v = _mk_escape_fixture(escapes=["null", "[1,2]", '"s"', _esc_row("甲", token="E1")])
    env = type("E", (), {"vault": v})()
    rows = m._escape_rows_for(env)
    check("S15 非物件行跳過", len(rows) == 1 and rows[0]["token"] == "E1", repr(rows))


def t_escape_stats_converged_wins():
    """[S16] 同迴圈有 converged 也有 cap-reached/rewrite → 算放行。"""
    v = _mk_escape_fixture(review=[("甲", "standard")], converged=[("甲", "cap-reached"), "甲", ("甲", "rewrite")])
    check("S16 有 converged 就算放行", _esc_cat(_esc_stats(v), "design")["released"] == 1, "")


def t_escape_withdraw_detects_already_withdrawn():
    """[S17] 已撤過的再撤 → 擋。"""
    v = _mk_escape_fixture(review=[("甲", "standard")], escapes=[_esc_row("甲", token="ESC-A", sha="s")])
    run(v, "loop", "escape", "--withdraw", "ESC-A", "--reason", "第一次撤回", "--withdrawn-by", "t", expect_rc=0)
    r = run(v, "loop", "escape", "--withdraw", "ESC-A", "--reason", "第二次撤回", "--withdrawn-by", "t")
    check("S17 已撤過 → 擋", r.returncode == 2 and "已經撤回過" in r.stderr, r.stderr[-200:])


def t_escape_withdraw_rejects_symlink_ledger():
    """[S18] 逃逸帳檔是符號連結 → 撤回與手動記帳都擋、不寫入。"""
    import os as _o
    v = _mk_escape_fixture(review=[("甲", "standard")], escapes=[_esc_row("甲", token="ESC-A", sha="s")])
    log = v.parent / ".escape-log.jsonl"
    real = v.parent / "real-escape.jsonl"
    real.write_text(log.read_text(encoding="utf-8"), encoding="utf-8")
    log.unlink(); _o.symlink(str(real), str(log))
    before = real.read_text(encoding="utf-8")
    r1 = run(v, "loop", "escape", "--withdraw", "ESC-A", "--reason", "理由夠長了", "--withdrawn-by", "t")
    r2 = run(v, "loop", "escape", "甲", "--stage", "CI", "--severity", "major", "--desc", "d", "--sha", "x")
    check("S18 撤回擋下", r1.returncode == 2 and "符號連結" in r1.stderr, r1.stderr[-200:])
    check("S18 手動記帳擋下", r2.returncode == 2 and "符號連結" in r2.stderr, r2.stderr[-200:])
    check("S18 連結目標沒被寫", real.read_text(encoding="utf-8") == before, "")


def t_escape_withdraw_no_mixed_flags():
    """[S19] --withdraw 與記帳參數、--list、--auto 混用 → 擋。"""
    v = _mk_escape_fixture(review=[("甲", "standard")], escapes=[_esc_row("甲", token="ESC-A", sha="s")])
    for extra in (["--list"], ["--auto"], ["--stage", "CI"], ["--sha", "x"]):
        r = run(v, "loop", "escape", "--withdraw", "ESC-A", "--reason", "理由夠長了", "--withdrawn-by", "t", *extra)
        check(f"S19 混用 {extra[0]} → 擋", r.returncode == 2, r.stderr[-200:])


def t_escape_stats_unattributed_only_within_population():
    """[S20] 先剔無佐證;同佐證只在分母母體內對到兩個以上迴圈才算歸因不明。"""
    v = _mk_escape_fixture(review=[("甲", "standard")], converged=["甲"],
                escapes=[_esc_row("甲", token="E1", sha="same"), _esc_row("計劃乙", token="E2", sha="same"),
                         _esc_row("甲", token="E3", stage="prod"), _esc_row("甲", token="E4", stage="prod")])
    st = _esc_stats(v)
    c = _esc_cat(st, "design")
    check("S20 母體外的計劃不讓它變歸因不明", c["leaked"] == 1 and st["totals"]["unattributed"] == 0, repr(st))
    check("S20 無佐證列不互相比對", st["totals"]["no_evidence"] == 2, repr(st["totals"]))


def t_escape_stats_code_manual_only_note():
    """[S21] code 類標明只含手動記的逃逸、低估。"""
    v = _mk_escape_fixture(review=[("code-甲", "standard")], converged=["code-甲"])
    r = run(v, "loop", "escape-stats")
    check("S21 code 類旁有低估說明", "code × standard" in r.stdout and "只含手動記的逃逸" in r.stdout, r.stdout)


def t_escape_review_r1_fixes():
    """代碼審 r1 折入的行為:清單印 token、--repo 不准跟撤回混用、同 defect_ref 不同 sha 也算歸因不明、
    落帳的 loop_kind 為準、nodes 不是清單不算、有佐證又給缺佐證理由擋、token 重複不准撤、--withdrawn 單獨擋、
    帶路徑字元的迴圈編號不查計劃、錯誤訊息清洗控制字元。"""
    import json as _j
    m = _load_lumos()
    v = _mk_escape_fixture(review=[("甲", "standard"), ("乙", "standard")], converged=["甲", "乙"],
                           escapes=[_esc_row("甲", token="ESC-A", sha="s1", defect_ref="Issue-9"),
                                    _esc_row("乙", token="ESC-B", sha="s2", defect_ref="Issue-9")])
    r = run(v, "loop", "escape", "--list")
    check("清單每列印 token", "ESC-A" in r.stdout and "ESC-B" in r.stdout, r.stdout)
    r = run(v, "loop", "escape", "--withdraw", "ESC-A", "--reason", "理由夠長了", "--withdrawn-by", "t", "--repo", ".")
    check("--repo 不准跟撤回混用", r.returncode == 2, r.stderr[-200:])
    st = _esc_stats(v)
    check("同 defect_ref 不同 sha → 歸因不明", st["totals"]["unattributed"] == 2 and _esc_cat(st, "design")["leaked"] == 0, repr(st))
    v2 = _mk_escape_fixture(review=[("丙", "standard")], converged=["丙"],
                            escapes=[_esc_row("丙", token="E1", sha="x", loop_kind="plan")])
    check("落帳的 loop_kind 為準(記成 plan 的不因後來有審查紀錄改類)", _esc_stats(v2)["totals"]["plan"] == 1, repr(_esc_stats(v2)))
    v3 = _mk_escape_fixture(review=[("甲", "standard")])
    (v3.parent / ".governance-log.jsonl").write_text(_j.dumps({"gate": "design-loop", "kind": "converged", "nodes": "甲乙"}) + "\n", encoding="utf-8")
    check("nodes 不是清單不算放行", sum(c["released"] for c in _esc_stats(v3)["categories"]) == 0, repr(_esc_stats(v3)))
    r = run(v3, "loop", "escape", "甲", "--stage", "CI", "--severity", "major", "--desc", "d", "--sha", "x", "--missing-defect-ref", "理由夠長了")
    check("有佐證又給缺佐證理由 → 擋", r.returncode == 2 and "missing-defect-ref" in r.stderr, r.stderr[-200:])
    v4 = _mk_escape_fixture(review=[("甲", "standard")], escapes=[_esc_row("甲", token="ESC-D", sha="a"), _esc_row("甲", token="ESC-D", sha="b")])
    r = run(v4, "loop", "escape", "--withdraw", "ESC-D", "--reason", "理由夠長了", "--withdrawn-by", "t")
    check("token 重複 → 不准撤", r.returncode == 2 and "出現 2 次" in r.stderr, r.stderr[-200:])
    r = run(v4, "loop", "escape", "--withdrawn")
    check("--withdrawn 單獨給 → 擋", r.returncode == 2 and "--list" in r.stderr, r.stderr[-200:])
    env = type("E", (), {"vault": v4})()
    (v4 / "x_計劃.md").write_text("---\ntype: project\n---\n", encoding="utf-8")   # Projects/ 外面真的有一份,沒擋就會找到它
    check("帶路徑字元的迴圈編號不查計劃", m._plan_for_loop(env, "../x") is None and m._plan_for_loop(env, "a/b") is None, "")
    r = run(v4, "loop", "escape", "--withdraw", "ESC-\x1b[31mX", "--reason", "理由夠長了", "--withdrawn-by", "t")
    check("錯誤訊息清洗控制字元", "\x1b" not in r.stderr, repr(r.stderr[-120:]))


def t_escape_review_r2_fixes():
    """代碼審 r2 折入的行為:落帳記成 plan 的列不參與歸因比對、站名不認得算全體、帳檔是符號連結時撤回先擋(不先讀)、
    清單日期清洗、NFD 檔名的計劃照樣分到範圍類、撤回混用空字串也擋、清洗 8 位元控制碼。"""
    import json as _j, os as _o, unicodedata
    m = _load_lumos()
    v = _mk_escape_fixture(review=[("甲", "standard"), ("乙", "standard")], converged=["甲", "乙"],
                           escapes=[_esc_row("甲", token="E1", sha="same"), _esc_row("乙", token="E2", sha="same", loop_kind="plan")])
    st = _esc_stats(v)
    check("r2 落帳 plan 的列不讓真漏網變歸因不明", _esc_cat(st, "design")["leaked"] == 1 and st["totals"]["unattributed"] == 0, repr(st))
    v2 = _mk_escape_fixture(review=[("甲", "standard")], converged=["甲"],
                            escapes=[_esc_row("乙計劃", token="E1", stage="怪站"), _esc_row("甲", token="E2", stage="怪站", sha="z")])
    check("r2 站名不認得算全體(含 plan 類)", _esc_stats(v2)["totals"]["unknown_stage"] == 2, repr(_esc_stats(v2)["totals"]))
    v3 = _mk_escape_fixture(review=[("甲", "standard")])
    log = v3.parent / ".escape-log.jsonl"; real = v3.parent / "other.jsonl"
    real.write_text("", encoding="utf-8"); log.unlink(); _o.symlink(str(real), str(log))
    r = run(v3, "loop", "escape", "--withdraw", "ESC-NOPE", "--reason", "理由夠長了", "--withdrawn-by", "t")
    check("r2 帳檔是符號連結 → 撤回先擋、不先讀帳", r.returncode == 2 and "符號連結" in r.stderr and "沒有 token" not in r.stderr, r.stderr[-200:])
    v4 = _mk_escape_fixture(review=[("甲", "standard")], escapes=[dict(_esc_row("甲", token="E1", sha="s"), ts="\x1b[31m2026")])
    r = run(v4, "loop", "escape", "--list")
    check("r2 清單日期清洗控制字元", "\x1b" not in r.stdout, repr(r.stdout[-200:]))
    r = run(v4, "loop", "escape", "--withdraw", "E1", "--reason", "理由夠長了", "--withdrawn-by", "t", "--stage", "")
    check("r2 撤回混用空字串也擋", r.returncode == 2, r.stderr[-200:])
    check("r2 清洗 8 位元控制碼", "\x9b" not in m._esc_clean("a\x9b31mb"), repr(m._esc_clean("a\x9b31mb")))
    name = unicodedata.normalize("NFD", "café案")
    v5 = mkvault()
    write(v5, f"Projects/{name}_計劃.md", "type: project\nstatus: doing")
    _node = type("N", (), {"fields": {"tags": ["scope/evals"]}})()
    env5 = type("E", (), {"vault": v5, "notes": {unicodedata.normalize("NFD", f"Projects/{name}_計劃.md"): _node}})()   # 索引鍵跟查到的路徑寫法不同(一邊 NFD、一邊 NFC)
    check("r2 NFD 檔名的計劃照樣分到範圍類", m._escape_plan_scopes(env5, "code-café案") == ["evals"], repr(m._escape_plan_scopes(env5, "code-café案")))


def t_escape_review_r3_fixes():
    """代碼審 r3 折入的行為:帳裡一行超深巢狀(合法 JSON、解析會遞迴過深)只跳過那一行,
    逃逸統計、清單、手動記、自動記都不崩;規則缺口清單印說明與規則名前清控制字元。"""
    import json as _j, subprocess as _sp, sys as _sy
    m = _load_lumos()
    deep = "[" * 200000 + "]" * 200000
    v = _mk_escape_fixture(review=[("甲", "standard")], converged=["甲"],
                           escapes=[deep, _esc_row("甲", token="E1", sha="s1")])
    r = run(v, "loop", "escape-stats", "--json")
    check("r3 逃逸帳超深巢狀行 → 統計只跳過那行", r.returncode == 0 and "Traceback" not in r.stderr
          and (_esc_cat(_j.loads(r.stdout), "design") or {}).get("leaked") == 1, (r.stderr or r.stdout)[-300:])
    r = run(v, "loop", "escape", "--list")
    check("r3 逃逸帳超深巢狀行 → 清單照列、標壞行", r.returncode == 0 and "E1" in r.stdout, (r.stderr or r.stdout)[-300:])
    led = v.parent / ".canary-log.jsonl"
    led.write_text(deep + "\n" + led.read_text(encoding="utf-8"), encoding="utf-8")
    r = run(v, "loop", "escape-stats", "--json")
    check("r3 審查帳超深巢狀行 → 統計不崩", r.returncode == 0 and "Traceback" not in r.stderr, (r.stderr or r.stdout)[-300:])
    gov = v.parent / ".governance-log.jsonl"
    gov.write_text(deep + "\n" + gov.read_text(encoding="utf-8"), encoding="utf-8")
    r = run(v, "loop", "escape-stats", "--json")
    check("r3 治理帳超深巢狀行 → 統計不崩、放行照認", r.returncode == 0 and "Traceback" not in r.stderr
          and (_esc_cat(_j.loads(r.stdout), "design") or {}).get("leaked") == 1, (r.stderr or r.stdout)[-300:])
    r = run(v, "loop", "escape", "甲", "--stage", "CI", "--severity", "minor", "--desc", "深巢狀後照記", "--sha", "s2")
    check("r3 審查帳超深巢狀行 → 手動記不擋", r.returncode == 0, (r.stderr or r.stdout)[-300:])
    env = type("E", (), {"vault": v})()
    check("r3 審查帳超深巢狀行 → 自動記不崩", m._auto_escape(env, "CI", "major", "x", [("甲", None)], "s3", "CI") == 1, "")
    repo = v.parent / "rg"
    (repo / "docs").mkdir(parents=True)
    _sp.run(["git", "-C", str(repo), "init", "-q"], check=True)
    (repo / "docs" / ".escape-log.jsonl").write_text(
        _j.dumps(_esc_row("甲", token="E9", rule="R\x1b[8mHIDDEN\x1b[0m", desc="d\x1b]52;c;bWFs\x07")) + "\n"
        + _j.dumps(_esc_row("甲", token="E8", rule="R2", desc=12345)) + "\n", encoding="utf-8")
    r = _sp.run([_sy.executable, str(GRAPHCTL), "rule-gap", "--repo", str(repo)], capture_output=True, text=True)
    check("r3 規則缺口清單不把控制字元印到終端", r.returncode == 0 and "\x1b" not in r.stdout and "\x07" not in r.stdout
          and "HIDDEN" in r.stdout, (r.stderr or r.stdout)[-300:])
    check("r3 說明不是字串也不崩", "R2" in r.stdout, (r.stderr or r.stdout)[-300:])
    (repo / "docs" / ".escape-log.jsonl").write_text(
        _j.dumps(_esc_row("甲", token="E7", rule="R\x7f\x9b[8m", desc="d\x9b[31m"), ensure_ascii=False) + "\n", encoding="utf-8")
    r = _sp.run([_sy.executable, str(GRAPHCTL), "rule-gap", "--repo", str(repo), "--json"], capture_output=True, text=True)
    check("r3 規則缺口 --json 也不讓 DEL/C1 控制碼穿透", r.returncode == 0 and not any("\x7f" <= ch <= "\x9f" for ch in r.stdout)
          and "missing" in _j.loads(r.stdout), repr(r.stdout[-300:]))
    (repo / "docs" / ".escape-log.jsonl").write_text(
        _j.dumps(_esc_row("甲", token="E5", rule="R\x7fA", desc="d1")) + "\n" + _j.dumps(_esc_row("甲", token="E6", rule="R A", desc="d2")) + "\n", encoding="utf-8")
    r = _sp.run([_sy.executable, str(GRAPHCTL), "rule-gap", "--repo", str(repo), "--json"], capture_output=True, text=True)
    check("r3 清洗後撞名的規則次數合併、不吃掉一筆", _j.loads(r.stdout)["missing"].get("R A", {}).get("n") == 2, repr(r.stdout[-300:]))
    (repo / "docs" / ".escape-log.jsonl").write_text(
        _j.dumps(_esc_row("甲", token="E3", rule="R" * 250 + "-foo")) + "\n" + _j.dumps(_esc_row("甲", token="E4", rule="R" * 250 + "-bar")) + "\n", encoding="utf-8")
    r = _sp.run([_sy.executable, str(GRAPHCTL), "rule-gap", "--repo", str(repo), "--json"], capture_output=True, text=True)
    check("r3 很長的規則名不因截斷而合併", len(_j.loads(r.stdout)["missing"]) == 2, repr(r.stdout[-200:]))
