# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_109_choice_compile:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──



# ── 選擇點存活回指條款第二段(Projects/選擇點存活回指條款_計劃 範圍 1、2 ① ⑤ ⑥、4、5、6、10):合批編譯檢查、換候選、跳過集合、覆蓋抽查 ──
# 判準來源:計劃〈預期值表〉S17、S19、S22、S24 各列(輸入照抄、預期照抄,檔名與條款號換成臨時 repo 的)。假 Gradle(_CKM_GRADLE)的編譯任務段照 CK_COMPILE
# 指的 JSON(或 beh.json 的 __compile__)讀樹上的壞法印 Kotlin 形狀的編譯錯誤;換候選那幾案用改版型錄(_ckcc_cat:C-7 的候選改成 !==、==、!=)。
# 預期的 new_sha 獨立算:old 是那一行本身(唯一),new 是那一行換運算子,new_sha 是 new 的 sha256 前 16 碼(〈用詞〉壞法身分)。
def _ckcc_cat(tmp):
    """改版型錄(C-7 `$A === $B` 的候選壞法改成 `$A !== $B`、`$A == $B`、`$A != $B`,三個都是同一列;其餘照真型錄)→ 路徑。"""
    cat = _choice_real_cat().read_text(encoding="utf-8")
    old = "| C-7 | ROR | `ror.yml` `$A === $B` | 運算子 | `$A !== $B` |"
    assert old in cat, "真型錄 C-7 那一列變了,改版型錄要跟著改"
    out = Path(tmp) / "checks-catalog.md"
    out.write_text(cat.replace(old, "| C-7 | ROR | `ror.yml` `$A === $B` | 運算子 | `$A !== $B`、`$A == $B`、`$A != $B` |"), encoding="utf-8")
    return out


def _ckcc_sha(i, op):
    import hashlib
    return hashlib.sha256(f"        val k{i} = a{i} {op} b{i}".encode("utf-8")).hexdigest()[:16]


def _ckcc_points(root, fake, cat=None):
    """choice-points → (結果, {定位: 那一行}, {定位: 挑到的運算子})。"""
    env = _ck_env(fake, **({"LUMOS_KT_CATALOG": str(cat)} if cat else {}))
    cp = subprocess.run([sys.executable, GRAPHCTL, "choice-points", "--diff", "main..HEAD", "--repo", str(root)], cwd=root, capture_output=True,
                        text=True, env=env, stdin=subprocess.DEVNULL)
    lines = {ln.split()[0]: ln for ln in cp.stdout.splitlines() if ln.startswith("  " + _CHOICE_MAIN)}
    ops = {}
    for loc, ln in lines.items():
        m = _ckm_re.search(r"→ val k(\d+) = a\1 (\S+) b\1", ln)
        ops[loc] = m.group(2) if m else None
    return cp, lines, ops


def _ckcc_compiles(log):
    """假 Gradle 的編譯紀錄 → [(狀態, 這次樹上的運算子串)](依序;沒有壞法的那次運算子串是空的)。"""
    return [(x[1], x[3] if len(x) > 3 else "") for x in _ck_log(log) if len(x) > 2 and x[2] == "compile"]


def _ckcc_git(root, *a):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True).stdout.strip()


def _ckcc_commit(root, files=None, msg="改"):
    for rel, text in (files or {}).items():
        (Path(root) / rel).write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
    subprocess.run(["git", "commit", "-qm", msg, "--allow-empty"], cwd=root, capture_output=True)


def _ckcc_more_src(fake, src2):
    """假 ast-grep 多認一份內容 src2(只在檔尾加行,命中的位移跟原版相同):照抄原版那一份命中。"""
    import hashlib
    import json as _j
    hp = Path(fake) / "hits.json"
    t = _j.loads(hp.read_text(encoding="utf-8"))
    first = next(v for k, v in t.items() if k != "bad")
    t[hashlib.sha256(src2.encode("utf-8")).hexdigest()] = first
    hp.write_text(_j.dumps(t), encoding="utf-8")


def t_choice_compile_batch():
    """[選擇點存活回指 S17] 合批編譯檢查時某行候選 1 編不過(錯誤落在那個壞法的行、單獨編也紅)→ 記一筆 invalid、換候選 2 再合批編一次、交給 guard-kill 的是候選 2、
    帳上壞法事件的 new_sha 是候選 2 的;choice-points 與 situation-rule --point(_choice_kill_scan)挑到同一個(第 2 個)候選;再跑一次直接從候選 2 開始(跳過集合累積);
    那支檔改了之後重新從候選 1 驗。全部候選都編不過 → 那一行 exhausted、推送閘不擋、choice-points 印「沒有可用壞法」。判準來源:計劃預期值表 S17 三列。
    翻紅釘:不換候選 → 帳上 new_sha 是候選 1 而紅;跳過集合不看 blob → 改檔後仍挑候選 2 而紅;exhausted 照舊交測試 → 壞法事件出現而紅。"""
    import json as _j
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    roots = []
    try:
        cat = _ckcc_cat(tmp)
        root, fake = _ckc_repo(1, {}, cov=False)
        roots += [root, fake]
        _cp, _ln, ops = _ckcc_points(root, fake, cat)
        op1 = ops.get(_ck_loc(1))
        check("S17 ★前置★ choice-points 挑到改版型錄 C-7 的某個候選", op1 in ("!==", "==", "!="), f"{ops}\n{_cp.stdout[-400:]}{_cp.stderr[-300:]}")
        cc = tmp / "cc.json"
        cc.write_text(_j.dumps({"bad": [f"a1 {op1} b1"]}), encoding="utf-8")
        log = tmp / "a.log"
        r = _ck_run(root, fake, runlog=log, LUMOS_KT_CATALOG=str(cat), CK_COMPILE=str(cc))
        inv = _ck_gov(root, kind="invalid")
        evs = _ck_gov(root, kind="choice-kill")
        run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
        head, blob = _ckcc_git(root, "rev-parse", "HEAD"), _ckcc_git(root, "rev-parse", f"HEAD:{_CHOICE_MAIN}")
        check("S17 記一筆 invalid:new_sha 是候選 1、列號 C-7、帶 at_sha 與那支檔的 blob、不是補償",
              len(inv) == 1 and inv[0].get("new_sha") == _ckcc_sha(1, op1) and inv[0].get("row") == "C-7" and inv[0].get("at_sha") == head
              and inv[0].get("blob") == blob and "cleared" not in inv[0] and inv[0].get("fp") == _ck_fp(1, 1), f"{inv}\n{r.stdout[-500:]}{r.stderr[-500:]}")
        _cp2, _ln2, ops2 = _ckcc_points(root, fake, cat)
        op2 = ops2.get(_ck_loc(1))
        check("S17 choice-points 改挑候選 2(不是候選 1)", op2 in ("!==", "==", "!=") and op2 != op1, f"{op1} {ops2}")
        check("S17 帳上壞法事件的 new_sha 是候選 2 的", len(evs) == 1 and evs[0].get("new_sha") == _ckcc_sha(1, op2), str(evs))
        comp = _ckcc_compiles(log)
        check("S17 編譯順序:原樹對照組 → 合批(候選 1)→ 單獨確認(候選 1)→ 換候選再合批(候選 2)",
              comp == [("base", ""), ("1", f"1:{op1}"), ("1", f"1:{op1}"), ("1", f"1:{op2}")], str(comp))
        check("S17 交給 guard-kill 的是候選 2:壞法階段有呼叫", bool(_ckm_phase(_ckm_calls(log)).get("1")), str(_ckm_calls(log)))
        check("S17 run 那筆 compile on、compile_batches 2、invalid_n 1、exhausted_n 0",
              (run_ev.get("compile"), run_ev.get("compile_batches"), run_ev.get("invalid_n"), run_ev.get("exhausted_n")) == ("on", 2, 1, 0), str(run_ev))
        m = _load_lumos_inproc()

        def scan(mm):
            rng, at, _w = mm._choice_range(Path(root), "main..HEAD", None)
            return mm._choice_kill_scan(Path(root), rng, at, None)
        got, _o, _e = _ckm_inproc(root, fake, scan, LUMOS_KT_CATALOG=str(cat))
        x = next((y for y in (got["lines"] if isinstance(got, dict) else []) if y["line"] == 5), None)
        check("S17 situation-rule --point 那一條路(_choice_kill_scan)挑到同一個(第 2 個)候選",
              x is not None and x["mutant"]["identity"]["new_sha"] == _ckcc_sha(1, op2), f"{got if not isinstance(got, dict) else x}\n{_e[-300:]}")
        log.unlink(missing_ok=True)
        r = _ck_run(root, fake, "--only", _ck_loc(1), runlog=log, LUMOS_KT_CATALOG=str(cat), CK_COMPILE=str(cc))
        comp = _ckcc_compiles(log)
        check("S17 再跑一次直接從候選 2 開始(沒有再編候選 1、沒有新 invalid)", comp == [("base", ""), ("1", f"1:{op2}")] and len(_ck_gov(root, kind="invalid")) == 1,
              f"{comp}\n{r.stderr[-400:]}")
        src2 = (Path(root) / _CHOICE_MAIN).read_text(encoding="utf-8") + "fun extra() = 1\n"
        _ckcc_more_src(fake, src2)
        _ckcc_commit(root, {_CHOICE_MAIN: src2}, "改了 Vm.kt")
        _cp3, _ln3, ops3 = _ckcc_points(root, fake, cat)
        check("S17 那支檔改了(blob 不同)→ choice-points 重新挑候選 1", ops3.get(_ck_loc(1)) == op1, f"{ops3}\n{_cp3.stdout[-400:]}")
        # 全部候選都編不過
        root2, fake2 = _ckc_repo(1, {}, cov=False)
        roots += [root2, fake2]
        p0 = _ckp_push(root2, fake2, LUMOS_KT_CATALOG=str(cat))
        check("S17 ★對照★ 還沒跑 choice-kill 時推送閘擋這一行(帳不在)", p0.returncode != 0 and "[選擇點]" in p0.stdout + p0.stderr, (p0.stdout + p0.stderr)[-500:])
        cc.write_text(_j.dumps({"bad": ["a1 !== b1", "a1 == b1", "a1 != b1"]}), encoding="utf-8")
        log2 = tmp / "b.log"
        r = _ck_run(root2, fake2, runlog=log2, LUMOS_KT_CATALOG=str(cat), CK_COMPILE=str(cc))
        run2 = (_ck_gov(root2, kind="run") or [{}])[-1]
        inv2 = _ck_gov(root2, kind="invalid")
        check("S17 全部候選都編不過:3 筆 invalid(三個候選各一)、沒有壞法事件、沒有壞法階段的呼叫",
              len(inv2) == 3 and len({e.get("new_sha") for e in inv2}) == 3 and not _ck_gov(root2, kind="choice-kill") and not _ckm_phase(_ckm_calls(log2)),
              f"{inv2}\n{r.stdout[-400:]}{r.stderr[-400:]}")
        check("S17 run 那筆 exhausted_n 1、compile_batches 3、ran 0、rc 0", (run2.get("exhausted_n"), run2.get("compile_batches"), run2.get("ran")) == (1, 3, 0)
              and r.returncode == 0 and "沒有可用壞法" in r.stdout, f"rc={r.returncode} {run2}\n{r.stdout[-400:]}")
        _cp4, ln4, _o4 = _ckcc_points(root2, fake2, cat)
        check("S17 choice-points 印「沒有可用壞法」", "沒有可用壞法" in ln4.get(_ck_loc(1), ""), _cp4.stdout[-400:])
        _ckp_commit(root2, [])
        p1 = _ckp_push(root2, fake2, LUMOS_KT_CATALOG=str(cat))
        check("S17 推送閘不擋沒有可用壞法的行", p1.returncode == 0 and "[選擇點]" not in p1.stdout + p1.stderr, (p1.stdout + p1.stderr)[-500:])
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_compile_probe():
    """[選擇點存活回指〈用詞〉跳過集合 探針] 某行候選 1 先前記過 invalid,之後那支檔沒變、別支檔改了(at_sha 不同、blob 相同)→ 這次準備物件把候選 1 放進合批編譯當探針
    (不跑測試),能編了就記一筆補償 invalid(cleared true),choice-points 下一次挑回候選 1;探針編不過就不記。判準來源:計劃〈用詞〉跳過集合。
    翻紅釘:不做探針 → 沒有 cleared 而紅;cleared 不從跳過集合拿掉 → choice-points 仍挑候選 2 而紅;探針紅也記 → 對照組那條紅。"""
    import json as _j
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    roots = []
    try:
        cat = _ckcc_cat(tmp)
        root, fake = _ckc_repo(1, {}, cov=False)
        roots += [root, fake]
        op1 = _ckcc_points(root, fake, cat)[2].get(_ck_loc(1))
        cc = tmp / "cc.json"
        cc.write_text(_j.dumps({"bad": [f"a1 {op1} b1"]}), encoding="utf-8")
        _ck_run(root, fake, LUMOS_KT_CATALOG=str(cat), CK_COMPILE=str(cc))
        op2 = _ckcc_points(root, fake, cat)[2].get(_ck_loc(1))
        check("S17 ★前置★ 候選 1 記了 invalid、choice-points 挑候選 2", len(_ck_gov(root, kind="invalid")) == 1 and op2 not in (None, op1), f"{op1} {op2}")
        _ckcc_commit(root, {"docs/other.txt": "別支檔\n"}, "改別支檔")
        log = tmp / "a.log"
        r = _ck_run(root, fake, "--only", _ck_loc(1), runlog=log, LUMOS_KT_CATALOG=str(cat), CK_COMPILE=str(cc))
        check("探針 ★對照★ 還是編不過 → 不記補償、choice-points 照挑候選 2", len(_ck_gov(root, kind="invalid")) == 1
              and _ckcc_points(root, fake, cat)[2].get(_ck_loc(1)) == op2 and ("1", f"1:{op1}") in _ckcc_compiles(log), f"{_ckcc_compiles(log)}\n{r.stderr[-300:]}")
        cc.write_text(_j.dumps({}), encoding="utf-8")
        _ckcc_commit(root, {"docs/other.txt": "別支檔又改\n"}, "再改別支檔")
        log.unlink(missing_ok=True)
        r = _ck_run(root, fake, "--only", _ck_loc(1), runlog=log, LUMOS_KT_CATALOG=str(cat), CK_COMPILE=str(cc))
        inv = _ck_gov(root, kind="invalid")
        comp = _ckcc_compiles(log)
        check("探針 能編了 → 記一筆補償 invalid(new_sha 候選 1、cleared true)", len(inv) == 2 and inv[-1].get("cleared") is True
              and inv[-1].get("new_sha") == _ckcc_sha(1, op1), f"{inv}\n{comp}\n{r.stderr[-300:]}")
        check("探針 不跑測試:壞法階段跑的是候選 2(探針只在編譯紀錄裡)", ("1", f"1:{op1}") in comp and ("1", f"1:{op2}") in comp
              and (_ck_gov(root, kind="choice-kill") or [{}])[-1].get("new_sha") == _ckcc_sha(1, op2), str(comp))
        check("探針 choice-points 下一次挑回候選 1", _ckcc_points(root, fake, cat)[2].get(_ck_loc(1)) == op1, "")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_compile_env_failopen():
    """[選擇點存活回指 S22] 沒套壞法的原樹本身編不過、或編譯輸出被截斷而且中段的 e: 行沒留全(第三段議題第 13 條:留全了照判,見
    t_choice_compile_truncated_keeps_errors)、或錯誤對不回任何壞法、或嫌疑壞法單獨編是綠的 → 合批編譯檢查一筆 invalid 都不記、
    run 事件 compile 為 env(原樹紅)、那些壞法照現在交給測試階段;推送閘對那些行的判定跟沒有合批編譯檢查時(--no-compile-check)相同。判準來源:計劃預期值表 S22 兩列、
    〈用詞〉合批編譯檢查(對不回、截斷不記)。翻紅釘:原樹紅不跳過 → 記 invalid 或 compile 不是 env 而紅;截斷照讀 → 記 invalid 而紅;不單獨確認 → 單獨綠那案記 invalid 而紅。"""
    import json as _j
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    roots = []
    try:
        cases = [("原樹紅", 1, {"base_red": True}), ("截斷", 1, {"bad": ["a1 !== b1"], "trunc": True}), ("對不回", 1, {"stray": True}),
                 ("單獨綠", 2, {"batch_only": [1]}), ("對照", 1, {})]
        jobs, info = [], []
        for name, n, cfg in cases:
            root, fake = _ckc_repo(n, {}, cov=False)
            roots += [root, fake]
            cc, log = tmp / f"{name}.json", tmp / f"{name}.log"
            cc.write_text(_j.dumps(cfg), encoding="utf-8")
            args = ["--no-compile-check"] if name == "對照" else []
            jobs.append((root, fake, args, log, "3", {"CK_COMPILE": str(cc)}))
            info.append((name, root, fake, log))
        outs = _ckm_run_many(jobs)
        got = {}
        for (name, root, fake, log), r in zip(info, outs):
            got[name] = (r, _ck_gov(root, kind="invalid"), (_ck_gov(root, kind="run") or [{}])[-1], _ck_gov(root, kind="choice-kill"), log)
        for name in ("原樹紅", "截斷", "對不回", "單獨綠"):
            r, inv, run_ev, evs, log = got[name]
            want = "env" if name == "原樹紅" else "on"
            check(f"S22 {name}:一筆 invalid 都不記、run compile {want}", not inv and run_ev.get("compile") == want and run_ev.get("invalid_n") == 0,
                  f"{inv} {run_ev}\n{r.stderr[-500:]}")
            check(f"S22 {name}:壞法照現在交給測試階段(有壞法階段的呼叫、每行都有判定)", bool(_ckm_phase(_ckm_calls(log)))
                  and len(evs) == (2 if name == "單獨綠" else 1) and all(e.get("verdict") == "survived" for e in evs), f"{evs}\n{_ckm_calls(log)}")
        comp = _ckcc_compiles(got["單獨綠"][4])
        check("S22 單獨綠:合批紅之後同一支檔的兩個壞法都當嫌疑、各單獨編一次(第三段 C:錯誤所在檔有壞法就都算嫌疑),都綠所以都不記",
              ("1", "1:!==,2:!==") in comp and comp.count(("1", "1:!==")) == 1 and comp.count(("2", "2:!==")) == 1, str(comp))
        check("S22 原樹紅:只編了原樹那一次(沒有套壞法的編譯)", _ckcc_compiles(got["原樹紅"][4]) == [("base", "")], str(_ckcc_compiles(got["原樹紅"][4])))
        check("S22 ★對照★ --no-compile-check:run compile off、沒有編譯呼叫", got["對照"][2].get("compile") == "off" and not _ckcc_compiles(got["對照"][4]),
              str(got["對照"][2]))
        pushed = {}
        for name, root, fake, _log in info:
            if name in ("原樹紅", "對照"):
                _ckp_commit(root, [])
                pr = _ckp_push(root, fake)
                pushed[name] = (pr.returncode, [ln for ln in (pr.stdout + pr.stderr).splitlines() if "[選擇點]" in ln])
        check("S22 推送閘判定跟沒有合批編譯檢查時相同(rc 與擋下的原因行)", pushed["原樹紅"] == pushed["對照"] and pushed["對照"][0] != 0, str(pushed))
    finally:
        _ck_cleanup(*roots, tmp)


def _ckcc_keep(m, kept):
    """行程內把 cmd_guard_kill 的隔離工作樹留下來(keep=True),樹的路徑收進 kept;回原函式(收尾還原用)。"""
    orig = m._isolated_worktree

    def keep(*a, **k):
        k = dict(k, keep=True, on_keep=lambda pth: kept.append(pth))
        return orig(*a, **k)
    m._isolated_worktree = keep
    return orig


def _ckcc_drop_kept(root, kept):
    import shutil
    for pth in kept:
        if pth:
            subprocess.run(["git", "-C", str(root), "worktree", "remove", "--force", pth], capture_output=True)
            shutil.rmtree(str(Path(pth).parent), ignore_errors=True)


def t_choice_compile_restore():
    """[選擇點存活回指 S24] 合批編譯檢查在套上壞法後被中斷或拋例外 → 樹上還原回原版(內容比對相同)、之後量的覆蓋基準是原版的(假 Gradle 記的狀態是 base);
    合批編譯中途送 SIGINT → 當場收掉那次編譯(不等 60 秒)、沒有 reach 事件、rc 2。判準來源:計劃預期值表 S24 列、〈範圍〉2 中斷。
    翻紅釘:還原不在 finally → 拋例外那案樹上留著壞法而紅;編譯呼叫不帶當場收的標記 → SIGINT 那案等滿 60 秒而紅。"""
    import signal as _sig
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    roots = []
    try:
        m = _load_lumos_inproc()
        orig_src = _choice_wrap(_ck_body(1))
        # 拋例外:解析錯誤時程式出錯
        root, fake = _ckc_repo(1, {"__compile__": {"bad": ["a1 !== b1"]}, "__cov__": {"pass": {"alphaCase": [1]}}})
        roots += [root, fake]
        log, kept = tmp / "a.log", []
        o_keep, o_err = _ckcc_keep(m, kept), m._choice_compile_errors

        def boom(*_a, **_k):
            raise RuntimeError("解析時出錯")
        m._choice_compile_errors = boom
        try:
            rc, _o, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD"), log=log)
        finally:
            m._isolated_worktree, m._choice_compile_errors = o_keep, o_err
        tree = (Path(kept[0]) / _CHOICE_MAIN).read_text(encoding="utf-8") if kept and kept[0] else None
        _ckcc_drop_kept(root, kept)
        cov = [x for x in _ck_log(log) if len(x) > 2 and x[2] == "cov"]
        run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
        check("S24 拋例外:樹上還原回原版(內容比對相同)", tree == orig_src, f"{tree!r}\n{err[-400:]}")
        check("S24 拋例外:之後量的覆蓋基準是原版的(每次掛覆蓋的呼叫狀態都是 base)", cov and all(x[1] == "base" for x in cov), str(cov))
        check("S24 拋例外:不記 invalid、run compile env、壞法照常判", not _ck_gov(root, kind="invalid") and run_ev.get("compile") == "env"
              and len(_ck_gov(root, kind="choice-kill")) == 1, f"{run_ev}\n{err[-400:]}")
        # 中斷(行程內):合批那次編譯跑完時第一個訊號剛好來(準備物件的 interrupted 設起來)
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}})
        roots += [root, fake]
        log, kept = tmp / "b.log", []
        o_keep, o_run = _ckcc_keep(m, kept), m._kill_run

        def run_sig(cmd, cwd, timeout, keep_re=None, started=None, merge=None, **kw):
            got = o_run(cmd, cwd, timeout, keep_re=keep_re, started=started, merge=merge, **kw)
            vm = Path(cwd) / _CHOICE_MAIN
            if "compileDebugUnitTestKotlin" in cmd and merge is not None and vm.is_file() and "!==" in vm.read_text(encoding="utf-8"):
                merge.interrupted = True
            return got
        m._kill_run = run_sig
        try:
            rc, _o, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD"), log=log)
        finally:
            m._isolated_worktree, m._kill_run = o_keep, o_run
        tree = (Path(kept[0]) / _CHOICE_MAIN).read_text(encoding="utf-8") if kept and kept[0] else None
        _ckcc_drop_kept(root, kept)
        check("S24 中斷:樹上還原回原版、沒有 reach 事件、沒有覆蓋基準、rc 2", tree == orig_src and not _ckc_reach(root)
              and not [x for x in _ck_log(log) if len(x) > 2 and x[2] == "cov"] and rc == 2, f"rc={rc} {tree!r}\n{err[-400:]}")
        if _os_mod.name != "nt":
            root, fake = _ckc_repo(1, {"__compile__": {"mark": True}, "__cov__": {"pass": {"alphaCase": [1]}}})
            roots += [root, fake]
            log, mark = tmp / "c.log", tmp / "mark"
            rc, secs, err = _ckc_signal_run(root, fake, log, mark, _sig.SIGINT)
            # wall-ok 逾時 正常3 壞了60:沒當場收掉會等編譯掛滿 60 秒
            check("S24 合批編譯中途送 SIGINT → 當場收掉(不等 60 秒)、沒有 reach 事件、沒有壞法事件、rc 2", secs < 30 and rc == 2 and not _ckc_reach(root)
                  and not _ck_gov(root, kind="choice-kill") and mark.exists(), f"{secs:.1f}s rc={rc}\n{err[-400:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_cov_audit():
    """[選擇點存活回指 S19] 抽查的 none 行照跑全部測試時被殺掉 → 記 cov-audit killed true、那一行改記殺掉、印「覆蓋判錯」、這次 run 其餘 none 的行改成照跑(沒有任何
    via cov 事件);沒被殺掉 → cov-audit killed false、其餘 none 行照覆蓋記存活,而且 via cov 的事件寫在抽查判完之後;另從 clause 的行抽 1 行跑全部守的測試;
    --cov-audit 0 不抽;帳上這個 at_sha 有抽查判錯過 → 再跑都不判 none。判準來源:計劃預期值表 S19 列、〈範圍〉2 ⑤、5。
    翻紅釘:不抽查 → 沒有 cov-audit 而紅;判錯不改照跑 → 其餘 none 行記 via cov 而紅;抽查在 via cov 之後才決定 → 事件順序那條紅;不看判錯的 at_sha → 最後一案紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    roots = []
    try:
        cov = {"__cov__": {"pass": {"alphaCase": [4]}}}
        # A:都殺不掉
        root, fake = _ckc_repo(4, cov)
        roots += [root, fake]
        log = tmp / "a.log"
        r = _ck_run(root, fake, runlog=log)
        rows = _ck_gov(root)
        aud = [e for e in rows if e.get("kind") == "cov-audit"]
        evs = _ck_by_file([e for e in rows if e.get("kind") == "choice-kill"])
        fps = {i: _ck_fp(i, 4) for i in range(1, 5)}
        an = {e.get("fp") for e in aud if e.get("reach") == "none"}
        ac = {e.get("fp") for e in aud if e.get("reach") == "clause"}
        check("S19 預設抽 2 行 none、1 行 clause,都沒被殺掉(killed false、wrong false)", len(an) == 2 and an <= {fps[1], fps[2], fps[3]} and ac == {fps[4]}
              and all(e.get("killed") is False and e.get("wrong") is False and e.get("killing_test") == "" for e in aud), f"{aud}\n{r.stderr[-500:]}")
        rest = ({fps[1], fps[2], fps[3]} - an)
        ph = _ckm_phase(_ckm_calls(log))
        check("S19 抽到的 none 行照跑全部守的測試、via run;沒抽到的照覆蓋記存活(via cov)",
              all(evs.get(f, {}).get("via") == "run" for f in an) and all(evs.get(f, {}).get("via") == "cov" for f in rest) and len(rest) == 1, str(evs))
        check("S19 clause 那行抽到 → 跑全部守的測試(甲乙都跑,不只經過的甲)", _ckc_names(ph.get("4", [])) == {"alphaCase", "bravoCase"}, str(ph))
        ia = max(i for i, e in enumerate(rows) if e.get("kind") == "cov-audit" and e.get("reach") == "none")
        ic = [i for i, e in enumerate(rows) if e.get("kind") == "choice-kill" and e.get("via") == "cov"]
        check("S19 via cov 的事件寫在 none 抽查判完之後", ic and min(ic) > ia, f"{ia} {ic}")
        # B:三行 none 都會被 alpha 殺掉(覆蓋判錯)
        root, fake = _ckc_repo(4, dict(cov, alphaCase={"kill": [1, 2, 3]}))
        roots += [root, fake]
        r = _ck_run(root, fake)
        rows = _ck_gov(root)
        aud = [e for e in rows if e.get("kind") == "cov-audit" and e.get("reach") == "none"]
        evs = [e for e in rows if e.get("kind") == "choice-kill"]
        check("S19 抽到的 none 行被殺掉 → cov-audit killed true、wrong true、killing_test 是 alphaCase", len(aud) == 2
              and all(e.get("killed") is True and e.get("wrong") is True and "alphaCase" in e.get("killing_test", "") for e in aud), f"{aud}\n{r.stderr[-400:]}")
        check("S19 印「覆蓋判錯」、其餘 none 行改成照跑:沒有任何 via cov 事件、三行都記殺掉", "覆蓋判錯" in r.stdout and not [e for e in evs if e.get("via") == "cov"]
              and sorted(e.get("verdict") for e in evs if e.get("fp") != _ck_fp(4, 4)) == ["killed"] * 3, f"{evs}\n{r.stdout[-500:]}")
        # C:--cov-audit 0 不抽查
        root, fake = _ckc_repo(4, cov)
        roots += [root, fake]
        r = _ck_run(root, fake, "--cov-audit", "0")
        evs = _ck_gov(root, kind="choice-kill")
        check("S19 --cov-audit 0:沒有 cov-audit、三行 none 都照覆蓋記存活", not _ck_gov(root, kind="cov-audit")
              and len([e for e in evs if e.get("via") == "cov"]) == 3, f"{evs}\n{r.stderr[-300:]}")
        # D:帳上這個 at_sha 抽查判錯過 → 不判 none
        root, fake = _ckc_repo(4, cov)
        roots += [root, fake]
        head = _ckcc_git(root, "rev-parse", "HEAD")
        _ckc_append(root, {"ts": "2026-11-27T10:00:00", "commit": "c", "gate": "choice-kill", "kind": "cov-audit", "hard": False, "nodes": [], "note": "x",
                           "head_sha": head, "file": _CHOICE_MAIN, "fp": "0" * 16, "new_sha": "0" * 16, "killed": True, "killing_test": "t",
                           "reach": "none", "wrong": True, "run_id": "r", "token": "a" * 16})
        r = _ck_run(root, fake, "--cov-audit", "0")
        evs = _ck_gov(root, kind="choice-kill")
        run_ev = (_ck_gov(root, kind="run") or [{}])[-1]
        check("S19 帳上這個 at_sha 抽查判錯過 → 再跑不判 none(沒有 via cov、cov_judged 0)", len(evs) == 4 and not [e for e in evs if e.get("via") == "cov"]
              and run_ev.get("cov_judged") == 0, f"{evs} {run_ev}\n{r.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots, tmp)
    m = _load_lumos_inproc()
    ev = {"file": _CHOICE_MAIN, "fp": "f1", "verdict": "survived", "via": "cov", "cov_sha": "c" * 16, "tests_sha": "cov:t", "head_sha": "h1"}
    x = {"file": _CHOICE_MAIN, "line": 5, "fp": "f1", "status": "mutant", "mutant": {"identity": {"new_sha": "n"}}}
    keep = m._choice_kill_pick({"lines": [x]}, {(_CHOICE_MAIN, "f1"): [ev]}, set(), set(), "t", None, cov_sha_of=lambda _x: "c" * 16)
    drop = m._choice_kill_pick({"lines": [x]}, {(_CHOICE_MAIN, "f1"): [ev]}, set(), set(), "t", None, cov_sha_of=lambda _x: "c" * 16, cov_wrong={"h1"})
    check("範圍 6 帶過去規則:via cov 的存活記的 at_sha 有抽查判錯 → 重跑、不帶過去;沒有 → 帶過去", keep[1] and not keep[0] and drop[0] == [x] and not drop[1],
          f"{keep} {drop}")


def t_choice_compile_units():
    """[選擇點存活回指 範圍 1、2 ①、6 單元] 平台設定 compile_check 鍵(預設 Android 平台 true、其他 false、型別不對 ValueError、舊單平台 test 節同樣讀)、
    choice-kill 登記 --no-compile-check 與 --cov-audit、編譯指令從 test<變體>UnitTest 推、Kotlin 兩種錯誤形狀與截斷、多個壞法套同一支檔的行範圍、
    跳過集合只認 blob 相同而且最後一筆不是補償、_choice_pick 不帶 skip 時跟原本挑法相同。判準來源:計劃〈範圍〉1、〈用詞〉合批編譯檢查、跳過集合。
    翻紅釘:預設全開 → 非 Android 那條紅;不比 blob → 改檔那條紅;補償不拿掉 → cleared 那條紅;行範圍不算前面壞法多出的行 → 第二個壞法行號那條紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    try:
        A = "./gradlew :app:testDebugUnitTest --tests '*{method}'"
        multi = m.load_platforms(tmp, cfg={"platforms": {"a": {"profile": "kotlin-junit", "root": ".", "run_cmd": A},
                                                         "b": {"profile": "kotlin-junit", "root": ".", "run_cmd": "./gradlew :lib:test --tests '*{method}'"},
                                                         "c": {"profile": "kotlin-junit", "root": ".", "run_cmd": A, "compile_check": False},
                                                         "d": {"profile": "node-jest", "root": ".", "run_cmd": "npx jest {method}"}}, "default_platform": "a"})
        got = {k: v["compile_check"] for k, v in multi["platforms"].items()}
        check("範圍 1 compile_check 預設:Android(test<變體>UnitTest)true、JVM 模組與其他 profile false、明寫 false 照寫", got == {"a": True, "b": False, "c": False, "d": False},
              str(got))
        one = m.load_platforms(tmp, cfg={"test_profile": "kotlin-junit", "test": {"run_cmd": A, "compile_check": False}})
        check("範圍 1 舊單平台 test 節同樣讀", one["platforms"]["kotlin-junit"]["compile_check"] is False, str(one))
        bad = []
        for cfg in ({"platforms": {"a": {"profile": "kotlin-junit", "compile_check": "yes"}}}, {"test_profile": "kotlin-junit", "test": {"compile_check": 1}}):
            try:
                m.load_platforms(tmp, cfg=cfg)
                bad.append(False)
            except ValueError as e:
                bad.append("compile_check" in str(e))
        check("範圍 1 compile_check 型別不對丟 ValueError(多平台與單平台)", bad == [True, True], str(bad))
    finally:
        _ck_cleanup(tmp)
    h = subprocess.run([sys.executable, GRAPHCTL, "choice-kill", "--help"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    check("範圍 1 choice-kill 說明登記 --no-compile-check 與 --cov-audit", "--no-compile-check" in h.stdout and "--cov-audit" in h.stdout, h.stdout[-600:])
    check("範圍 1 編譯指令:test<變體>UnitTest → compile<變體>UnitTestKotlin、拿掉 --tests;--tests= 形狀同;推不出 → None",
          m._choice_compile_cmd("./gradlew :app:testDebugUnitTest --tests '*{method}' --info") == "./gradlew :app:compileDebugUnitTestKotlin --info"
          and m._choice_compile_cmd("./gradlew -p android :core:data:testFreeDebugUnitTest --tests='*{method}'") == "./gradlew -p android :core:data:compileFreeDebugUnitTestKotlin"
          and m._choice_compile_cmd("./gradlew :lib:test --tests '*{method}'") is None and m._choice_compile_cmd("python run.py {method}") is None,
          str([m._choice_compile_cmd(c) for c in ("./gradlew :app:testDebugUnitTest --tests '*{method}' --info", "./gradlew -p android :core:data:testFreeDebugUnitTest --tests='*{method}'")]))
    wt = _os_mod.path.realpath(tempfile.gettempdir())
    out = (f"e: file://{wt}/app/src/main/java/x/Vm.kt:12:5 Unresolved reference: foo\n"
           f"e: {wt}/app/src/main/java/x/Old.kt: (7, 3): Type mismatch\n"
           "e: file:///elsewhere/Other.kt:3:1 boom\nw: warning only\n")
    errs = m._choice_compile_errors(out, wt)
    check("〈用詞〉合批編譯檢查 錯誤兩種形狀都認、工作樹外的算對不回", errs == ({("app/src/main/java/x/Vm.kt", 12), ("app/src/main/java/x/Old.kt", 7)}, 1), str(errs))
    check("〈用詞〉合批編譯檢查 輸出被截斷 → None(一個都不記)", m._choice_compile_errors(m._kill_cap("x\n" * 200000 + out), wt) is None, "")
    src = "a\nb = 1\nc = 2\nd\n"
    txt, rg, later = m._choice_compile_apply(src, [("g2", "c = 2", "c = 3"), ("g1", "b = 1", "b = 1\nextra"), ("gx", "zz", "q"), ("go", "b = 1\nc", "x")])
    check("〈用詞〉合批編譯檢查 同一支檔套好幾個壞法:行範圍算進前面壞法多出的行、對不到與重疊的留到下一批",
          txt == "a\nb = 1\nextra\nc = 3\nd\n" and rg == {"g1": (2, 3), "g2": (4, 4)} and sorted(later) == ["go", "gx"], f"{txt!r} {rg} {later}")
    def inv(new_sha, blob, cleared=None, at="h"):
        return {"gate": "choice-kill", "kind": "invalid", "file": "F.kt", "fp": "fp", "new_sha": new_sha, "row": "C-7", "at_sha": at, "blob": blob,
                **({"cleared": cleared} if cleared is not None else {})}
    aux = m._choice_ledger_aux([inv("n1", "b1"), inv("n2", "old"), inv("n3", "b1"), inv("n3", "b1", True), inv("n4", "b1", True), inv("n4", "b1"),
                                inv("n5", "b1", "壞"), {"gate": "choice-kill", "kind": "invalid", "file": "F.kt", "fp": "fp", "new_sha": 3}])
    live = m._choice_invalid_live(aux, {"F.kt": "b1"})
    check("〈用詞〉跳過集合:blob 相同、同一候選最後一筆不是補償的才算(n1、n4);blob 不同(n2)、最後一筆補償(n3)、型別不對的略過",
          set(live.get(("F.kt", "fp"), {})) == {"n1", "n4"}, str(live))
    m2, tables = _choice_tables_ip()
    srcx = _choice_wrap("        val k1 = a1 > b1\n")
    hits = [_choice_hit(srcx, "C-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]
    got = m2._choice_file_points(_CHOICE_MAIN, srcx, [5], {"choice": hits, "arid": [], "error": []}, tables)
    first = got[0]["mutant"]["identity"]["new_sha"]
    skip1 = m2._choice_file_points(_CHOICE_MAIN, srcx, [5], {"choice": hits, "arid": [], "error": []}, tables, skip={(_CHOICE_MAIN, got[0]["fp"]): {first}})
    check("範圍 6 _choice_pick 加 skip:第一個在跳過集合裡 → 挑下一個(新的 new_sha);第一個就是不帶 skip 挑到的那個", skip1[0]["status"] == "mutant"
          and skip1[0]["mutant"]["identity"]["new_sha"] != first and got[0]["more"](skip=set())["identity"]["new_sha"] == first
          and got[0]["more"](skip={first})["identity"]["new_sha"] == skip1[0]["mutant"]["identity"]["new_sha"], str(skip1)[:400])
    seen, n = set(), 0
    while True:
        mu = got[0]["more"](skip=seen)
        if mu is None:
            break
        seen.add(mu["identity"]["new_sha"])
        n += 1
    ex = m2._choice_file_points(_CHOICE_MAIN, srcx, [5], {"choice": hits, "arid": [], "error": []}, tables, skip={(_CHOICE_MAIN, got[0]["fp"]): seen})
    check("範圍 6 全部候選都在跳過集合 → 行狀態 exhausted、沒有壞法;choice-points 字樣「沒有可用壞法」", n == 5 and ex[0]["status"] == "exhausted" and ex[0]["mutant"] is None
          and m2._CHOICE_STATUS_TEXT["exhausted"] == "沒有可用壞法" and "  沒有可用壞法" in m2._choice_points_lines(ex[0], {})[0],
          f"{n} {[{k: v for k, v in e.items() if k != 'more'} for e in ex]}")


def t_choice_compile_gov():
    """[選擇點存活回指 範圍 4、6、10] 帳上有 invalid、cov-audit 事件與 run 的合批編譯欄位時:_choice_ledger_index 跟沒有時相同(只收 kind choice-kill)、
    gov --stats 選擇點段多印「無效壞法 N 個(依列號)」「沒有可用壞法 N 行」「覆蓋抽查 N 次、判錯 M 次」;補償過的無效不算;型別不對的那一行略過而不中斷;
    兩個新 kind 登記成不關門的陳述。判準來源:計劃〈範圍〉4、10。翻紅釘:補償照算 → 無效數那條紅;沒登記 kind → 關門分類那條紅。"""
    import json as _j
    import shutil
    m = _load_lumos_inproc()

    def ev(kind, **kw):
        return {"ts": "2026-11-27T10:00:00", "commit": "c", "gate": "choice-kill", "kind": kind, "hard": False, "nodes": [], "note": "x",
                "token": _os_mod.urandom(8).hex(), **kw}
    base = [ev("choice-kill", file=_CHOICE_MAIN, fp="a1", row="C-7", verdict="survived", attempt=1, via="run", killing_test="", reason="", tests_sha="t", new_sha="n" * 16)]
    extra = [ev("invalid", file=_CHOICE_MAIN, fp="a1", new_sha="1" * 16, row="C-7", at_sha="h", blob="b", run_id="r"),
             ev("invalid", file=_CHOICE_MAIN, fp="a1", new_sha="2" * 16, row="C-1", at_sha="h", blob="b", run_id="r"),
             ev("invalid", file=_CHOICE_MAIN, fp="a1", new_sha="2" * 16, row="C-1", at_sha="h2", blob="b", run_id="r", cleared=True),
             ev("invalid", file=_CHOICE_MAIN, fp="a2", new_sha="3" * 16, row="C-7", at_sha="h", blob="b", run_id="r"),
             ev("cov-audit", file=_CHOICE_MAIN, fp="a1", new_sha="n" * 16, killed=True, killing_test="t", reach="none", wrong=True, run_id="r"),
             ev("cov-audit", file=_CHOICE_MAIN, fp="a2", new_sha="n" * 16, killed=False, killing_test="", reach="none", wrong=False, run_id="r"),
             ev("run", changed=3, mutant_lines=2, secs=5, compile="on", compile_batches=2, invalid_n=2, exhausted_n=1)]
    bad = ['{"gate": "choice-kill", "kind": "invalid", "file": 1, "cleared": "x"}\n', '{"gate": "choice-kill", "kind": "cov-audit", "killed": "yes"}\n']
    check("範圍 6 _choice_ledger_index 有沒有 invalid、cov-audit 事件結果相同", m._choice_ledger_index(base) == m._choice_ledger_index(base + extra), "")
    check("範圍 4 invalid、cov-audit 登記成不關門的陳述", ("choice-kill", "invalid") in m.LOOP_NOT_CLOSE_EVENTS and ("choice-kill", "cov-audit") in m.LOOP_NOT_CLOSE_EVENTS, "")
    rows = [_j.dumps(x, ensure_ascii=False) + "\n" for x in base + extra] + bad
    root, vault = _stats_fixture("gctl-ckcc-st-", rows)
    try:
        out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
    finally:
        shutil.rmtree(root, ignore_errors=True)
    seg = out[out.find("改動選擇點"):]
    check("範圍 10 gov --stats:無效壞法 2 個(C-7 2;C-1 補償過不算)、沒有可用壞法 1 行", "無效壞法 2 個(C-7 2);沒有可用壞法 1 行" in seg, seg[:900])
    check("範圍 10 gov --stats:覆蓋抽查 2 次、判錯 1 次", "覆蓋抽查 2 次、判錯 1 次" in seg, seg[:900])



# ── 選擇點存活回指第二段代碼審 r1 補修(卷證 governance/review-reports/code-選擇點存活回指第二段/r1-*):依根因分組 A–F,每組替同族每處各一案 ──
def t_choice_exhausted_status_readers():
    """[第二段 r1 A(正確性 #1、邊界 #2、通才 #1)] 依行狀態查表或分支的讀者都認 exhausted:situation-rule --point(_situation_rule_point_target)
    對 exhausted 行印「沒有可用壞法」、rc 2、計劃沒動(原本丟 KeyError);lint-waive choice:(_choice_waive_target)說「沒有可用壞法」,不說「沒有壞法」。
    翻紅釘:point_target 的錯誤表拿掉 exhausted → KeyError;waive 照舊說沒有壞法 → 第二條紅。"""
    import contextlib
    import io
    m = _load_lumos_inproc()
    line = {"file": "a.kt", "line": 3, "fp": "f", "decl": "", "status": "exhausted", "mutant": None}
    names = ("_vault_repo_root", "_lens_full_sha", "_choice_range", "_choice_kill_scan", "_choice_tables", "_choice_compute")
    saved = {k: getattr(m, k) for k in names}
    try:
        m._vault_repo_root = lambda env: "/nonexistent"
        m._lens_full_sha = lambda rr, ref, **_k: "a" * 40
        m._choice_range = lambda rr, diff, branch, rerun=None: ("b" * 40 + ".." + "a" * 40, "a" * 40, None)
        m._choice_kill_scan = lambda rr, rng, at, only, skip=None: {"lines": [line], "unverified": []}
        m._choice_tables = lambda path=None: ({"choice": [], "arid": [], "categories": []}, None, False)
        m._choice_compute = lambda *a, **k: {"lines": [line], "unverified": []}
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            try:
                rc = m._situation_rule_point_target(None, "a.kt:3", None, None)
            except KeyError as e:
                rc = f"KeyError {e}"
        check("r1 A situation-rule --point 對 exhausted 行:rc 2、印「沒有可用壞法」、計劃沒動", rc == 2 and "沒有可用壞法" in err.getvalue()
              and "計劃沒動" in err.getvalue(), f"{rc!r} {err.getvalue()[-300:]}")
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            rc = m._choice_waive_target("/nonexistent", "a.kt:3", "不適用:這一行的候選都編不過所以不用放行")
        check("r1 A lint-waive choice: 對 exhausted 行說「沒有可用壞法」、rc 2", rc == 2 and "沒有可用壞法" in err.getvalue(), f"{rc!r} {err.getvalue()[-300:]}")
    finally:
        for k, v in saved.items():
            setattr(m, k, v)


def _ckcc_unit(m, tmp, files, plist, probes=None, cmd_bad="BAD", shift=0):
    """_KillCompile 的單元現場:tmp 是假工作樹(檔照 files 寫、git 不用),編譯指令是一支小腳本:每支 .kt 有含 cmd_bad 的行就印 Kotlin 形狀的錯誤、rc 1,
    每次呼叫記一行到 calls.log(那時每支檔的內容)→ (_KillCompile, 記下的 on_invalid 呼叫, calls.log 路徑)。"""
    import json as _j
    import types
    wt = Path(tmp) / "wt"
    wt.mkdir(parents=True, exist_ok=True)
    for rel, text in files.items():
        (wt / rel).parent.mkdir(parents=True, exist_ok=True)
        (wt / rel).write_text(text, encoding="utf-8")
    log = Path(tmp) / "calls.log"
    chk = Path(tmp) / "chk.py"
    chk.write_text(f"import os, sys, json\nSHIFT = {int(shift)}\nroot = sys.argv[1]\nbad = sys.argv[2]\nerr = []\nsnap = {{}}\n"
                   "for d, _s, fs in os.walk(root):\n    for f in fs:\n        if f.endswith('.kt'):\n            p = os.path.join(d, f)\n"
                   "            t = open(p, encoding='utf-8').read()\n            snap[os.path.relpath(p, root)] = t\n"
                   "            for no, ln in enumerate(t.split('\\n'), 1):\n                if bad in ln:\n                    err.append(f'e: file://{p}:{no + SHIFT}:1 boom')\n"
                   f"open({str(log)!r}, 'a').write(json.dumps(snap) + '\\n')\nprint('\\n'.join(err))\nsys.exit(1 if err else 0)\n", encoding="utf-8")
    calls = []
    prep = m._KillPrep(_ckm_time.monotonic() + 600, set(), {}, None, compile={("p", None)}, cbudget=300.0,
                       on_invalid=lambda g, ident, cleared: calls.append((g, cleared)), on_swap=lambda plat, g, bad: [], recipes_of=None, probes=probes or {})
    c = types.SimpleNamespace(plat="p", gkey=("p", None), module=None, plist=list(plist), wt=str(wt), wt_real=_os_mod.path.realpath(str(wt)), run_dir=str(wt), floor=20.0,
                              mstate={"w": 0, "r": 0, "unsure": set()}, run_cmd="x", results=[])
    kc = m._KillCompile(prep, c)
    import shlex as _shlex
    kc.cmd = f"{_shlex.quote(sys.executable)} {_shlex.quote(str(chk))} {_shlex.quote(c.wt_real)} {cmd_bad}"
    kc.t0 = _ckm_time.monotonic()
    return kc, calls, log


def t_choice_compile_probe_split():
    """[第二段 r1 B(正確性 #2、邊界 #1)] 探針:兩行舊候選同批,一行永久編不過、一行能編 → 整批紅時逐個單獨編,能編的那一行記補償(cleared)、
    編不過的不記;寫入後修改時間沒錯開或 mstate["unsure"] 非空 → 當成這次沒驗:探針不記補償、合批不記無效、也不跑單獨確認。
    翻紅釘:整批紅就全不補 → 第一條紅;沒驗當全綠 → 補償那條紅;合批沒驗當綠以外的路徑記無效 → 合批那條紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    o_aw = m._kill_after_write
    try:
        files = {"A.kt": "val a = 1\n", "B.kt": "val b = 1\n"}
        plist = [{"group": "A:1", "file": "A.kt", "old": "val a = 1", "new": "val a = 2", "test": "t"},
                 {"group": "B:1", "file": "B.kt", "old": "val b = 1", "new": "val b = 2", "test": "t"}]
        probes = {"A:1": [{"old": "val a = 1", "new": "val a = BAD", "new_sha": "pa", "row": "C-7"}],
                  "B:1": [{"old": "val b = 1", "new": "val b = 3", "new_sha": "pb", "row": "C-7"}]}
        kc, calls, log = _ckcc_unit(m, tmp / "1", files, plist, probes)
        kc.probe()
        check("r1 B 兩行探針同批、A 永久紅 B 能編 → 只有 B 記補償(cleared)", calls == [("B:1", True)], str(calls))
        check("r1 B 探針後樹上還原回原版", all((Path(kc.c.wt) / f).read_text(encoding="utf-8") == t for f, t in files.items()), "")
        m._kill_after_write = lambda path, state: False
        kc, calls, log = _ckcc_unit(m, tmp / "2", files, plist, {"B:1": probes["B:1"]})
        kc.probe()
        check("r1 B 寫入後修改時間沒錯開 → 探針不記補償、也不編", calls == [] and not log.exists(), f"{calls} {log.exists()}")
        bad_plist = [dict(plist[0], new="val a = BAD")]
        kc, calls, log = _ckcc_unit(m, tmp / "3", files, bad_plist)
        kc.batches(kc.units())
        check("r1 B 寫入後修改時間沒錯開 → 合批不記無效、不跑單獨確認", calls == [] and not log.exists(), f"{calls} {log.exists()}")
        m._kill_after_write = o_aw
        kc, calls, log = _ckcc_unit(m, tmp / "4", files, bad_plist)
        kc.c.mstate["unsure"].add("/elsewhere")
        kc.batches(kc.units())
        kc.probe()
        check("r1 B mstate unsure 非空 → 合批不記無效、探針不記補償", calls == [] and not log.exists(), f"{calls}")
        kc, calls, log = _ckcc_unit(m, tmp / "5", files, bad_plist)
        kc.batches(kc.units())
        check("r1 B ★對照★ 修改時間正常 → 合批確認 A 編不過、記無效", calls == [("A:1", False)], str(calls))
        n = [0]

        def aw3(path, state):   # 合批那次寫入與還原都正常,單獨確認那次寫入修改時間沒錯開
            n[0] += 1
            return False if n[0] == 3 else o_aw(path, state)
        m._kill_after_write = aw3
        kc, calls, log = _ckcc_unit(m, tmp / "6", files, bad_plist)
        kc.batches(kc.units())
        m._kill_after_write = o_aw
        check("r1 B 合批紅、單獨確認那次沒驗 → 不記無效(只編了合批那一次)", calls == [] and len(log.read_text(encoding="utf-8").splitlines()) == 1,
              f"{calls} {log.read_text(encoding='utf-8') if log.exists() else ''}")
    finally:
        m._kill_after_write = o_aw
        _ck_cleanup(tmp)


def t_choice_compile_units_guards():
    """[第二段 r1 C ②、F ①(架構對齊 #2、資安 #1)] 合批前的過濾:配方 new 寫不成 UTF-8(替身字元)或 old 不是字串(_kill_old_issue/_kill_new_issue,同 _kill_merge_apply)
    不進合批;套壞法的真實路徑落在工作樹的 .git 底下不進合批;一般的照收。翻紅釘:拿掉其中一道 → 那一案被收進合批而紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    try:
        files = {"A.kt": "val a = 1\n", "B.kt": "val b = 1\n", ".git/hooks/x.kt": "val g = 1\n", "C.kt": "val c = 1\n", "sub/.GIT/y.kt": "val h = 1\n"}
        plist = [{"group": "A", "file": "A.kt", "old": "val a = 1", "new": "val a = 2"},
                 {"group": "B", "file": "B.kt", "old": "val b = 1", "new": "val b = \ud800"},
                 {"group": "G", "file": ".git/hooks/x.kt", "old": "val g = 1", "new": "val g = 2"},
                 {"group": "C", "file": "C.kt", "old": 3, "new": "val c = 2"},
                 {"group": "H", "file": "sub/.GIT/y.kt", "old": "val h = 1", "new": "val h = 2"}]
        kc, _calls, _log = _ckcc_unit(m, tmp, files, plist)
        got = sorted(kc.units())
        check("r1 C② F① r2 合批只收一般的 A;替身字元、old 不是字串、.git 底下(含 .GIT 大小寫變體)的都不收", got == ["A"], str(got))
    finally:
        _ck_cleanup(tmp)


def t_choice_compile_flag_same_source():
    """[第二段 r1 C ①、#4(架構對齊 #1、#4)] compile_check 預設跟「組不組得出編譯指令」同源:run_cmd 有 test<變體>UnitTest 字樣、但組不出指令
    (沒有 {method}、兩段 Gradle)→ 預設 false;組得出 → true。覆蓋的分析指令與 exec 路徑跟編譯指令共用同一支取變體的函式,輸出不變。
    翻紅釘:預設照另寫的正規式 → 前兩案 true 而紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    try:
        cmds = {"nomethod": "./gradlew :app:testDebugUnitTest", "two": "./gradlew :app:testDebugUnitTest --tests '*{method}' && ./gradlew :b:testDebugUnitTest",
                "ok": "./gradlew :app:testDebugUnitTest --tests '*{method}'"}
        pd = m.load_platforms(tmp, cfg={"platforms": {k: {"profile": "kotlin-junit", "root": ".", "run_cmd": v} for k, v in cmds.items()}, "default_platform": "ok"})
        got = {k: v["compile_check"] for k, v in pd["platforms"].items()}
        check("r1 C① compile_check 預設 = 組得出編譯指令(沒 {method}、兩段 Gradle → false;組得出 → true)", got == {"nomethod": False, "two": False, "ok": True}, str(got))
    finally:
        _ck_cleanup(tmp)
    sh = m._choice_merge_shape("./gradlew -p android :core:data:testFreeDebugUnitTest --tests='*{method}' --info")
    a = m._choice_cov_analyze_cmd("./gradlew -p android :core:data:testFreeDebugUnitTest --tests='*{method}' --info", sh, "/i.gradle", "/m.json")
    check("r1 #4 分析指令照舊:任務換 lumosCovAnalyze、帶變體 FreeDebug、--tests 拿掉",
          a == "./gradlew -p android :core:data:lumosCovAnalyze --init-script /i.gradle -PlumosCovManifest=/m.json -PlumosCovVariant=FreeDebug --info", a)


def t_choice_cov_pkg_comments():
    """[第二段 r1 D(通才 #2、資源 #1)] 套件讀法:行註解裡的 /*(例 `// 見 src/main/*`)不會被當成區塊註解開頭、一路蓋到檔尾;真的區塊註解照蓋;
    壞法行那邊(_choice_cov_req)跟掃主程式一樣只讀檔頭 _CHOICE_COV_SRC_HEAD:package 在檔頭之後就讀不到(兩邊一致)。
    翻紅釘:照舊用區塊註解正規式 → 第一條回空字串;壞法行讀整份 → 長檔頭那條讀到套件而紅。"""
    m = _load_lumos_inproc()
    check("r1 D 行註解帶 /* 不吃掉 package", m._choice_cov_pkg_of("// 見 src/main/*\npackage com.example.app\n\nclass A\n") == "com/example/app",
          repr(m._choice_cov_pkg_of("// 見 src/main/*\npackage com.example.app\n")))
    check("r1 D ★對照★ 區塊註解裡的 package 不算", m._choice_cov_pkg_of("/* package wrong.one */\npackage right.one\n") == "right/one", "")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    try:
        body = "        val k1 = a1 === b1\n"
        long_head = "/*\n" + ("授權" * 20000) + "\n*/\n"
        src = long_head + "package far.away\n\nclass Vm {\n    fun load() {\n" + body + "    }\n}\n"
        (tmp / "Vm.kt").write_text(src, encoding="utf-8")
        ln = src.split("\n").index(body.rstrip("\n")) + 1
        x = {"file": "Vm.kt", "line": ln, "decl": "fun load() {", "mutant": {"identity": {"old": body.rstrip("\n"), "new": body.rstrip("\n").replace("===", "!==")}}}
        req = m._choice_cov_req(tmp, x, 0)
        (tmp / "src" / "main").mkdir(parents=True)
        (tmp / "src" / "main" / "Vm.kt").write_text(src, encoding="utf-8")
        check("r1 D 長檔頭:壞法行跟掃主程式一樣只讀檔頭 → 兩邊都讀不到 package(一致)", req["pkg"] == "" and m._choice_cov_src_pkgs(tmp) == {""}
              and req["first"] == ln, f"{req} {m._choice_cov_src_pkgs(tmp)}")
    finally:
        _ck_cleanup(tmp)


def t_choice_cov_audit_noresult():
    """[第二段 r1 E(通才 #3)] 抽到的 none 行照跑全部測試卻跑不出結果(no_result)→ 不算抽查完成:不記 cov-audit killed、不記 wrong,
    其餘等著的 none 行改照跑(沒有任何 via cov 事件)。翻紅釘:no_result 當成覆蓋判對了 → 其餘 none 行記 via cov 而紅。"""
    roots = []
    try:
        root, fake = _ckc_repo(4, {"__cov__": {"pass": {"alphaCase": [4]}}, "alphaCase": {"compile": [1, 2, 3]}})
        roots += [root, fake]
        r = _ck_run(root, fake)
        evs = _ck_gov(root, kind="choice-kill")
        aud = [e for e in _ck_gov(root, kind="cov-audit") if e.get("reach") == "none"]
        check("r1 E 抽查跑不出結果 → 不記 none 的 cov-audit(沒有 killed、wrong)", not aud, f"{aud}\n{r.stdout[-400:]}")
        check("r1 E 其餘 none 行改照跑:沒有任何 via cov 事件、三行 none 都記跑不出結果", not [e for e in evs if e.get("via") == "cov"]
              and sorted(e.get("verdict") for e in evs if e.get("fp") != _ck_fp(4, 4)) == ["no_result"] * 3, f"{evs}\n{r.stdout[-400:]}{r.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots)


# ── 選擇點存活回指第三段開工:議題第 13、14 條(Issues/選擇點存活回指第一段末輪小問題第二段先修)──

def t_choice_compile_swap_keeps_other_plat():
    """[議題第 13 條,第二段代碼審 r1 正確性 #4] 多平台同一行:平台 A 組已跑出列、平台 B 組合批編譯換候選 → 只清 B 這組的列,A 的列留著,
    那一行湊得齊列、判得出來(不落成缺結果)。判準來源:議題第 13 條「換候選只清這個平台組的列」。翻紅釘:照舊整個 rows 清空 → A 的列不見而紅。"""
    import io
    import types
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    try:
        subprocess.run(["git", "init", "-q", str(tmp)], check=True)
        subprocess.run(["git", "-C", str(tmp), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "a"], check=True)
        loc = f"{_CHOICE_MAIN}:5"
        ident = {"file": _CHOICE_MAIN, "fp": "f" * 16, "row": "C-7", "old": "o", "new": "n", "new_sha": "a" * 16}
        ident2 = dict(ident, new="n2", new_sha="b" * 16)
        names = (("app", "aCase"), ("lib", "kCase"))
        tests = [{"plat": q, "name": n, "ref": f"{q}:{n}", "clauses": [f"Projects/選擇_計劃#S{i}"], "plans": ["Projects/選擇_計劃.md"],
                  "keys": [("Projects/選擇_計劃.md", i)]} for i, (q, n) in enumerate(names, 1)]
        guard = {"tests": tests, "live": ["Projects/選擇_計劃.md"], "pdata": {"platforms": {"app": {"root": str(tmp)}, "lib": {"root": str(tmp)}}}}
        kr = m._ChoiceKillRun(types.SimpleNamespace(find=lambda _n: "Projects/選擇_計劃.md"), tmp, "d" * 40, guard, {}, "s" * 16, 60)
        kr.out, kr.rel = io.StringIO(), "Projects/選擇_計劃.md"
        x = {"file": _CHOICE_MAIN, "line": 5, "fp": "f" * 16, "mutant": {"row": "C-7", "identity": ident},
             "more": lambda skip=(): {"row": "C-7", "identity": ident2} if "b" * 16 not in skip else None}
        kr.plan_of[loc] = {"x": x, "order": list(names), "tests": {(t["plat"], t["name"]): t for t in tests}, "rows": {}, "done": False,
                           "plats": {("app", None), ("lib", None)}, "cov": {}, "full_n": 2}
        kr.plan_of[loc]["rows"][("app", "aCase")] = {"verdict": "survived", "weak": False, "compile_error": False}
        new = kr.on_swap(("lib", None), loc, {"a" * 16})
        rows = kr.plan_of[loc]["rows"]
        check("議題 13 B 組換候選:A 組已跑的列留著、B 拿到新候選的配方", ("app", "aCase") in rows and [r["test"] for r in new] == ["kCase"]
              and kr.plan_of[loc]["x"]["mutant"]["identity"]["new_sha"] == "b" * 16, f"{rows} {new}")
        kr.plan_of[loc]["rows"][("lib", "kCase")] = {"verdict": "survived", "weak": False, "compile_error": False}
        check("議題 13 ★對照★ B 交了列 → 兩支都有列,湊得齊", len(kr.plan_of[loc]["rows"]) == len(kr.plan_of[loc]["order"]), str(kr.plan_of[loc]["rows"]))
    finally:
        _ck_cleanup(tmp)


def t_choice_compile_truncated_keeps_errors():
    """[議題第 13 條,第二段代碼審 r1 資源 #2] 編譯輸出超過 256KB 被截斷時,中段的 `e:` 行另外留下,錯誤仍對得回壞法、照判嫌疑;留下的 `e:` 行超過上限
    (真的有錯誤看不到)才整批不判。`_CHOICE_COMPILE_UNVERIFIED` 是 object() 哨兵(第 14 條;不是 tuple,不會被當成 (rc, 輸出, 逾時) 拆開)。
    判準來源:議題第 13 條「截斷時只留 e: 行」。翻紅釘:_choice_compile_errors 一看到截斷就回 None → 第一條紅;不看「留下的行被砍」→ 第二條紅。"""
    m = _load_lumos_inproc()
    wt = _os_mod.path.realpath(tempfile.gettempdir())
    err = f"e: file://{wt}/app/src/main/java/x/Vm.kt:12:5 Unresolved reference: foo\n"
    big = "x" * 100 + "\n"
    out = big * 2000 + err + big * 2000
    capped = m._kill_cap(out, m._CHOICE_COMPILE_KEEP_RE, m._CHOICE_COMPILE_KEEP_MAX)
    got = m._choice_compile_errors(capped, wt, kept=True)
    check("議題 13 截斷但中段的 e: 行留下 → 照樣對得回(檔、行)", "...[truncated " in capped and got == ({("app/src/main/java/x/Vm.kt", 12)}, 0), str(got))
    many = big * 2000 + err * (m._CHOICE_COMPILE_KEEP_MAX + 5) + big * 2000
    got2 = m._choice_compile_errors(m._kill_cap(many, m._CHOICE_COMPILE_KEEP_RE, m._CHOICE_COMPILE_KEEP_MAX), wt, kept=True)
    check("議題 13 中段的 e: 行超過留存上限 → None(真的有錯誤看不到,一個都不記)", got2 is None, str(got2)[:200])
    check("議題 13 ★對照★ 沒帶留存樣式截的輸出 → None(照舊)", m._choice_compile_errors(m._kill_cap(out), wt) is None, "")
    check("議題 14 這次沒驗的哨兵是 object(),不是 tuple", type(m._CHOICE_COMPILE_UNVERIFIED) is object, repr(m._CHOICE_COMPILE_UNVERIFIED))


def t_kill_revert_shared():
    """[議題第 13 條,第二段代碼審 r1 架構對齊 #4] 還原一支檔的「等新一秒、git checkout、讀回修改時間」只有一份(_kill_revert):合併快篩的
    _kill_merge_restore、合批編譯的 _KillCompile.restore、逐支流程三處都走它。判準:把 _kill_revert 換成會記錄的替身 → 三處各記到一次。
    翻紅釘:任一處改回自己寫 checkout → 那一處沒記到而紅。"""
    import types
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    seen = []
    orig = m._kill_revert

    def spy(wt, wt_real, target, mstate, wait=True):
        seen.append(Path(target).name)
        return orig(wt, wt_real, target, mstate, wait=wait)
    try:
        subprocess.run(["git", "init", "-q", str(tmp)], check=True)
        (tmp / "A.kt").write_text("val a = 1\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(tmp), "add", "A.kt"], check=True)
        subprocess.run(["git", "-C", str(tmp), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "a"], check=True)
        m._kill_revert = spy
        c = types.SimpleNamespace(wt=str(tmp), wt_real=_os_mod.path.realpath(str(tmp)), mstate={"w": 0, "r": 0, "unsure": set()}, results=[], plat="p", gkey=("p", None), module=None)
        (tmp / "A.kt").write_text("val a = 2\n", encoding="utf-8")
        m._kill_merge_restore(c, _os_mod.path.realpath(str(tmp / "A.kt")), {})
        merge_ok = seen == ["A.kt"] and (tmp / "A.kt").read_text(encoding="utf-8") == "val a = 1\n"
        seen.clear()
        prep = m._KillPrep(_ckm_time.monotonic() + 600, set(), {}, None)
        kc = m._KillCompile(prep, types.SimpleNamespace(**vars(c), run_cmd="x", floor=20.0, run_dir=str(tmp), plist=[]))
        t = _os_mod.path.realpath(str(tmp / "A.kt"))
        (tmp / "A.kt").write_text("val a = 3\n", encoding="utf-8")
        kc.restore([t], {t: "val a = 1\n"})
        comp_ok = seen == ["A.kt"] and (tmp / "A.kt").read_text(encoding="utf-8") == "val a = 1\n"
        check("議題 13 合併快篩與合批編譯的還原都走 _kill_revert", merge_ok and comp_ok, f"{merge_ok} {comp_ok} {seen}")
    finally:
        m._kill_revert = orig
        _ck_cleanup(tmp)
    seen.clear()
    root, fake = _ckm_repo(1, {})
    try:
        m2 = _load_lumos_inproc()
        o2 = m2._kill_revert

        def spy2(wt, wt_real, target, mstate, wait=True):
            seen.append(Path(target).name)
            return o2(wt, wt_real, target, mstate, wait=wait)
        m2._kill_revert = spy2
        try:
            _rc, _o, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_guard_kill(mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃",
                                                                               recipes_override=_ckm_recipes([1], tests=("alphaCase",)), source="choice-kill"))
        finally:
            m2._kill_revert = o2
        check("議題 13 逐支流程的還原也走 _kill_revert", seen == [Path(_CHOICE_MAIN).name], f"{seen} {err[-300:]}")
    finally:
        _ck_cleanup(root, fake)


def t_choice_compile_probe_rotate():
    """[議題第 14 條,第二段代碼審 r2 資源 #1] 探針整批紅改逐個單獨編時,順序依這次的 seed 輪替(不固定由同一個永久紅的候選先吃預算),
    而且一次最多單獨編 _CHOICE_PROBE_SOLO_MAX 個(其餘留到下一次)。判準來源:議題第 14 條「輪替或限次」。
    翻紅釘:不限次 → 5 個探針單獨編 5 次而紅;不輪替(照 group 字面順序)→ 兩個 seed 第一個單獨編的都是 A 而紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    try:
        gs = ["A", "B", "C", "D", "E"]
        files = {f"{g}.kt": f"val {g.lower()} = 1\n" for g in gs}
        plist = [{"group": f"{g}:1", "file": f"{g}.kt", "old": f"val {g.lower()} = 1", "new": f"val {g.lower()} = 2", "test": "t"} for g in gs]
        probes = {f"{g}:1": [{"old": f"val {g.lower()} = 1", "new": f"val {g.lower()} = BAD", "new_sha": f"p{g}", "row": "C-7"}] for g in gs}
        firsts = []
        for k, seed in enumerate(("seed-one", "seed-two", "seed-three", "seed-four")):
            kc, calls, log = _ckcc_unit(m, tmp / str(k), files, plist, probes)
            kc.prep.seed = seed
            kc.probe()
            snaps = [_json_mod_t().loads(ln) for ln in log.read_text(encoding="utf-8").splitlines()]
            solo = snaps[1:]
            firsts.append(next((f for f, t in solo[0].items() if "BAD" in t), None) if solo else None)
            if k == 0:
                check("議題 14 五個永久紅的探針:整批 1 次 + 單獨最多 _CHOICE_PROBE_SOLO_MAX 次", len(snaps) == 1 + m._CHOICE_PROBE_SOLO_MAX and calls == [],
                      f"{len(snaps)} {calls}")
        check("議題 14 單獨編的順序依 seed 輪替(四個 seed 第一個不全一樣)", len(set(firsts)) > 1, str(firsts))
    finally:
        _ck_cleanup(tmp)


def _json_mod_t():
    import json
    return json


def t_choice_cov_head_cut():
    """[議題第 14 條,第二段代碼審 r2 邊界 #2、資源 #2] 檔頭(_CHOICE_COV_SRC_HEAD)剛好切在 package 宣告中間時,掃主程式與壞法行兩邊都不讀半截的套件
    (截斷時切到最後一個換行);兩邊結果一致。判準來源:議題第 14 條。翻紅釘:不切到換行 → 讀到半截套件 com/exa 而紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    try:
        pad = "// " + "x" * (m._CHOICE_COV_SRC_HEAD - 3 - len("\npackage com.exa")) + "\n"
        src = pad + "package com.example.app\n\nclass Vm {\n    fun load() {\n        val k1 = a1 === b1\n    }\n}\n"
        assert src.encode("utf-8")[:m._CHOICE_COV_SRC_HEAD].decode("utf-8").endswith("package com.exa")
        (tmp / "src" / "main").mkdir(parents=True)
        (tmp / "src" / "main" / "Vm.kt").write_text(src, encoding="utf-8")
        (tmp / "Vm.kt").write_text(src, encoding="utf-8")
        ln = src.split("\n").index("        val k1 = a1 === b1") + 1
        x = {"file": "Vm.kt", "line": ln, "decl": "fun load() {", "mutant": {"identity": {"old": "        val k1 = a1 === b1", "new": "        val k1 = a1 !== b1"}}}
        req = m._choice_cov_req(tmp, x, 0)
        scan = m._choice_cov_src_pkgs(tmp)
        check("議題 14 檔頭切在 package 中間 → 兩邊都不讀半截(一致)", req["pkg"] == "" and scan == {""}, f"{req['pkg']!r} {scan}")
        short = "package com.example.app\n\nclass Vm\n"
        (tmp / "src" / "main" / "Vm.kt").write_text(short, encoding="utf-8")
        (tmp / "Vm.kt").write_text(short, encoding="utf-8")
        check("議題 14 ★對照★ 短檔照讀", m._choice_cov_src_pkgs(tmp) == {"com/example/app"}, str(m._choice_cov_src_pkgs(tmp)))
    finally:
        _ck_cleanup(tmp)


def t_choice_cov_pkg_java():
    """[議題第 14 條,第二段代碼審 r2 通才 #1] .java 的區塊註解不巢狀:檔頭註解裡有落單的 /* 時,Java 在第一個 */ 就收尾、後面的 package 照讀;
    .kt 照 Kotlin 巢狀剝法。掃主程式與壞法行兩邊都依副檔名選剝法。判準來源:Java 語言規格 3.7(區塊註解不巢狀)。
    翻紅釘:.java 也用 Kotlin 剝法 → package 被當成註解、讀成 "" 而紅。"""
    m = _load_lumos_inproc()
    head = "/* 授權 /* 見 LICENSE */\npackage com.example.app;\n\nclass Vm {}\n"
    check("議題 14 .java 區塊註解不巢狀 → 讀得到 package", m._choice_cov_pkg_of(head, kotlin=False) == "com/example/app", repr(m._choice_cov_pkg_of(head, kotlin=False)))
    check("議題 14 ★對照★ .kt 照 Kotlin 巢狀剝法(同一段讀不到)", m._choice_cov_pkg_of(head) == "", repr(m._choice_cov_pkg_of(head)))
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    try:
        (tmp / "src" / "main").mkdir(parents=True)
        (tmp / "src" / "main" / "Vm.java").write_text(head, encoding="utf-8")
        (tmp / "Vm.java").write_text(head + "class W { void f() { int k1 = 1; } }\n", encoding="utf-8")
        x = {"file": "Vm.java", "line": 5, "decl": None, "mutant": {"identity": {"old": "int k1 = 1", "new": "int k1 = 2"}}}
        check("議題 14 掃主程式與壞法行兩邊的 .java 都照 Java 剝法", m._choice_cov_src_pkgs(tmp) == {"com/example/app"} and m._choice_cov_req(tmp, x, 0)["pkg"] == "com/example/app",
              f"{m._choice_cov_src_pkgs(tmp)} {m._choice_cov_req(tmp, x, 0)['pkg']}")
    finally:
        _ck_cleanup(tmp)


def t_kill_target_git_shared():
    """[議題第 14 條,第二段代碼審 r2 架構對齊 #1] 擋 .git 是共用判法(_kill_target):合批編譯、合併快篩、逐支流程三處寫檔路徑都不寫進工作樹的 .git
    (含 .GIT 大小寫變體);逃逸工作樹照擋。判準來源:議題第 14 條。翻紅釘:合併快篩或逐支流程拿掉 .git 那道 → 那一案寫進 .git 而紅。"""
    import types
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    try:
        wt = tmp / "wt"
        (wt / ".git").mkdir(parents=True)
        (wt / ".git" / "x.kt").write_text("val g = 1\n", encoding="utf-8")
        (wt / "A.kt").write_text("val a = 1\n", encoding="utf-8")
        real = _os_mod.path.realpath(str(wt))
        check("議題 14 _kill_target:.git 底下、.GIT 變體、逃逸都擋;一般的照收",
              m._kill_target(str(wt), real, ".git/x.kt")[0] is None and m._kill_target(str(wt), real, "sub/.GIT/y.kt")[0] is None
              and m._kill_target(str(wt), real, "../out.kt")[0] is None and m._kill_target(str(wt), real, "A.kt")[0] == _os_mod.path.join(real, "A.kt"), "")
        c = types.SimpleNamespace(wt=str(wt), wt_real=real, mstate={"w": 0, "r": 0, "unsure": set()}, results=[], plat="p", gkey=("p", None), module=None, override=True,
                                  baselines={}, run_cmd="x {method}")
        got = m._kill_merge_apply(c, {"file": ".git/x.kt", "old": "val g = 1", "new": "val g = 2"}, [], "ident")
        check("議題 14 合併快篩套壞法不寫進 .git(回 single、檔沒變)", got == (None, "single") and (wt / ".git" / "x.kt").read_text(encoding="utf-8") == "val g = 1\n", str(got))
    finally:
        _ck_cleanup(tmp)
    root, fake = _ckm_repo(1, {})
    try:
        rows = []
        rec = [{"invariant": "gx|alphaCase", "test": "alphaCase", "file": ".git", "old": "gitdir:", "new": "gitdxr:", "group": "gx"}]
        _rc, _o, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_guard_kill(mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=rec,
                                                                          source="choice-kill", on_row=rows.append))
        check("議題 14 逐支流程不寫進 .git(那一列 error、說明 .git)", [r["verdict"] for r in rows] == ["error"] and ".git" in str(rows[0].get("detail")),
              f"{rows} {err[-300:]}")
    finally:
        _ck_cleanup(root, fake)


def t_choice_compile_suspect_same_file():
    """[第三段 C,2026-11-27 實驗專案實跑] Kotlin 型別錯誤常報在壞法改的行之外(呼叫端、函式簽章那行):錯誤所在檔有壞法,那支檔的壞法都列成嫌疑、
    逐個單獨確認,單獨也紅才記無效。①錯誤報在壞法上一行、同一支檔 → 記 invalid;②同一支檔兩個壞法、只有一個真的編不過 → 只記那一個;
    ③錯誤落在沒有壞法的檔 → 不記(對不回)。判準來源:實驗專案 FakeServer.kt:184(錯誤在 186)、:215(錯誤在 200)兩例。
    翻紅釘:嫌疑照舊只認行範圍 → ①②沒記而紅;同檔不逐個單獨確認 → ②兩個都記而紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    try:
        files = {"A.kt": "fun f(): Int {\n    val a = 1\n    return 0\n}\n"}
        plist = [{"group": "A:2", "file": "A.kt", "old": "val a = 1", "new": "val a = BAD", "test": "t"}]
        kc, calls, _log = _ckcc_unit(m, tmp / "1", files, plist, shift=-1)
        kc.batches(kc.units())
        check("C① 錯誤報在壞法上一行(同檔)→ 單獨確認紅、記 invalid", calls == [("A:2", False)], str(calls))
        files2 = {"A.kt": "val a = 1\nval b = 1\n"}
        plist2 = [{"group": "A:1", "file": "A.kt", "old": "val a = 1", "new": "val a = BAD", "test": "t"},
                  {"group": "A:2", "file": "A.kt", "old": "val b = 1", "new": "val b = 2", "test": "t"}]
        kc, calls, _log = _ckcc_unit(m, tmp / "2", files2, plist2, shift=5)
        kc.batches(kc.units())
        check("C② 同檔兩個壞法、錯誤報在範圍外 → 兩個都當嫌疑、只有真的編不過的那個記 invalid", calls == [("A:1", False)], str(calls))
        files3 = {"A.kt": "val a = 1\n", "B.kt": "val q = BAD\n"}
        kc, calls, _log = _ckcc_unit(m, tmp / "3", files3, [{"group": "A:1", "file": "A.kt", "old": "val a = 1", "new": "val a = 2", "test": "t"}])
        kc.batches(kc.units())
        check("C③ ★對照★ 錯誤落在沒有壞法的檔 → 不記", calls == [], str(calls))
    finally:
        _ck_cleanup(tmp)


# ── 選擇點存活回指第三段:判讀分層(Projects/選擇點存活回指條款_計劃 範圍 8 到 11)──
_CKL_PLAN_REL = "Projects/選擇_計劃.md"
_CKL_CLAUSES = ("- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:alphaCase]\n"
                "- [S2] 當沒有結果,系統 應 顯示空狀態 [test:bravoCase]\n"
                "- [S3] 當人工檢查畫面,系統 應 顯示標題 [manual:看畫面確認標題]\n"
                "\n## 預期值表\n\n| 條款 | 輸入 | 預期 | 來源 |\n|---|---|---|---|\n| S1 | 開頁 | 顯示輸入框而且游標停在框裡 | 範圍 1 |\n"
                "\n## 範圍\n\n1. 比較用全等:兩個物件內容一樣但不是同一個實例時,要判成不同。\n2. 空清單時顯示提示文字而不是空白畫面。\n3. 補充:當沒有結果,系統 應 顯示空狀態。\n")
_CKL_ANS = {
    1: {"layer": 1, "before": "判成相同", "after": "判成不同", "basis": [], "question": "當兩個值相等時,要顯示相同還是不同,現在程式是哪個", "reason": ""},
    2: {"layer": 2, "before": "同一個實例才算相同", "after": "內容一樣就算相同", "question": "", "reason": "",
        "basis": [{"plan": _CKL_PLAN_REL, "where": "〈範圍〉", "quote": "兩個物件內容一樣但不是同一個實例時,要判成不同"}]},
    3: {"layer": 3, "before": "顯示輸入框", "after": "不顯示輸入框", "question": "", "reason": "",
        "basis": [{"plan": _CKL_PLAN_REL, "where": "S1", "quote": "當使用者開啟頁面,系統 應 顯示輸入框"}]},
    4: {"layer": 4, "before": "回 true", "after": "回 true", "basis": [], "question": "", "reason": "兩種寫法在這裡結果一樣,因為輸入一定是同一個實例"},
}


def _re_t():
    import re
    return re


def _ckl_cmd(root, fake, *args):
    return subprocess.run([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "choice-layer", *args], cwd=root, capture_output=True, text=True, check=False,
                          env=_ck_env(fake), stdin=subprocess.DEVNULL, timeout=300)


def _ckl_lid(r):
    import re as _re
    m = _re.search(r"清單 ([0-9a-f]{12})", r.stderr)
    return m.group(1) if m else ""


def _ckl_ans(n, layers):
    """第 2 行起每行一筆答案:layers {行號: 層} → 結果清單。"""
    return [dict(_CKL_ANS[lv], file=_CHOICE_MAIN, fp=_ck_fp(i, n)) for i, lv in layers.items()]


def _ckl_write(root, items, name="ans.json"):
    import json as _j
    p = Path(root).parent / f"{Path(root).name}-{name}"
    p.write_text(_j.dumps(items, ensure_ascii=False), encoding="utf-8")
    return p


def _ckl_setup(n, layers, record=True, beh=None, extra=None):
    """判讀現場:n 行壞法、第 1 行被殺掉、其餘存活(沒開覆蓋);跑 choice-kill、choice-layer --template,layers 有給就記判讀 →
    (root, fake, 清單編號, template 結果, 記錄結果, 結果檔)。beh、extra:換掉行為檔與加檔(寫回測試要一支沒綁條款、殺得掉存活行的測試)。"""
    root, fake = _ck_repo(n, beh or {"alphaCase": {"kill": [1]}}, clauses=_CKL_CLAUSES, extra=extra)
    _ck_run(root, fake)
    t = _ckl_cmd(root, fake, "--template", "--diff", "main..HEAD")
    lid, rec, ans = _ckl_lid(t), None, None
    if record and layers:
        ans = _ckl_write(root, _ckl_ans(n, layers))
        rec = _ckl_cmd(root, fake, str(ans), "--list", lid)
    return root, fake, lid, t, rec, ans


def _ckl_points(root, fake):
    return _ckc_points(root, fake)[1]


def _ckl_plan_edit(root, old, new):
    p = Path(root) / _KSP_V / _CKL_PLAN_REL
    t = p.read_text(encoding="utf-8")
    assert old in t, old
    p.write_text(t.replace(old, new, 1), encoding="utf-8")
    _ckcc_commit(root, msg="改計劃")


def t_choice_layer_template():
    """[選擇點存活回指 S13] choice-layer --template:寫一份清單、stdout 印第 1 份;材料含條款(標有綁測試)、預期值表、分段正文、壞法前後與包住那一行的宣告,
    不含任何已記的層、處置提示或放行理由;--part n --list 從清單取、記下判讀之後照樣取到原本那一份;沒有要判讀的存活 → 一行、rc0。分份:P 22、Q 3、未歸 2
    → P 20、P 2、Q 3、未歸 2;材料超過位元組上限時存活數減半,減到 1 個仍超過改附段名清單。判準來源:計劃預期值表 S13 列、〈範圍〉8。
    翻紅釘:分組不照主計劃 → 四份那條紅;材料帶處置字樣 → 不含那條紅;--part 重算 → 記下判讀後那條紅(已有效的那一行不再出)。"""
    m = _load_lumos_inproc()
    roots = []
    try:
        root, fake, lid, t, _rec, _a = _ckl_setup(3, {}, record=False)
        roots += [root, fake]
        out = t.stdout
        check("S13 --template rc0、印清單編號與份數、stdout 是第 1 份材料", t.returncode == 0 and lid and "分成 1 份" in t.stderr
              and f"存活 1:{_CHOICE_MAIN}:{4 + 2}" in out and f"存活 2:{_CHOICE_MAIN}:{4 + 3}" in out, f"{t.returncode}\n{t.stderr[-400:]}\n{out[:400]}")
        check("S13 材料含條款(S1 標有綁測試、S3 標人工驗;2026-12-13 起人工驗條款收進第 3 層,Projects/選擇點判讀誤報修補_計劃)、預期值表、分段正文〈範圍〉、壞法前後、包住那一行的程式、作答格式",
              "- S1(有綁測試):" in out and "- S3(人工驗):" in out and "游標停在框裡" in out and "##### 〈範圍〉" in out and "不是同一個實例時" in out
              and "a2 !== b2" in out and "fun load()" in out and "## 作答格式" in out, out[:3000])
        check("S13 材料不含已記的層、處置提示或放行理由", not any(w in out for w in ("lint-waive", "situation-rule", "choice-kill", "放行", "待複核", "第 1 層 規格沒寫:")),
              out[-1500:])
        p1 = _ckl_cmd(root, fake, "--part", "1", "--list", lid)
        check("S13 --part 1 --list 取到的跟第一次印的一模一樣", p1.returncode == 0 and p1.stdout == out, p1.stderr[-300:])
        ans = _ckl_write(root, _ckl_ans(3, {2: 3}))
        rec = _ckl_cmd(root, fake, str(ans), "--list", lid)
        p2 = _ckl_cmd(root, fake, "--part", "1", "--list", lid)
        t2 = _ckl_cmd(root, fake, "--template", "--diff", "main..HEAD")
        check("S13 記下判讀之後 --part 1 仍是原本那一份(從清單取,不重算);再出材料只剩沒判讀的那一行", rec.returncode == 0 and p2.stdout == out
              and f"{_CHOICE_MAIN}:{4 + 3}" in t2.stdout and f"{_CHOICE_MAIN}:{4 + 2}\n" not in t2.stdout and "存活 2:" not in t2.stdout,
              f"{rec.stderr[-400:]}\n{t2.stdout[:600]}")
        gone, none = _ckl_cmd(root, fake, "--part", "2", "--list", lid), _ckl_cmd(root, fake, "--part", "1", "--list", "0" * 12)
        check("S13 --part 2(沒有那一份)→ rc2", gone.returncode == 2, "")
        check("S13 沒有那一份、清單不在都講原因,並講要重跑哪一句", "(共 1 份);重跑 `lumos choice-layer --template`" in gone.stderr and none.returncode == 2 and "清單不在了,重跑 `lumos choice-layer --template`" in none.stderr, gone.stderr + none.stderr)
        root2, fake2 = _ck_repo(1, {"alphaCase": {"kill": [1]}}, clauses=_CKL_CLAUSES)
        roots += [root2, fake2]
        _ck_run(root2, fake2)
        t3 = _ckl_cmd(root2, fake2, "--template", "--diff", "main..HEAD")
        check("S13 沒有要判讀的存活 → 印一行、rc0", t3.returncode == 0 and t3.stdout.strip() == "沒有要判讀的存活", t3.stdout + t3.stderr[-300:])
    finally:
        _ck_cleanup(*roots)

    def x(i):
        return {"file": f"F{i:02d}.kt", "fp": f"f{i}", "line": i}
    live = ["Projects/P.md", "Projects/Q.md"]
    segs = {}
    xs = [x(i) for i in range(27)]
    for i, it in enumerate(xs):
        cl = ["Projects/P#S1"] if i < 22 else ["Projects/Q#S2"] if i < 25 else []
        segs[(it["file"], it["fp"])] = (None, {"reach": "clause" if cl else "none", "reach_clauses": cl}, True)
    groups = m._choice_layer_groups(xs, segs, live)
    parts = m._choice_layer_split(groups, lambda its: 10 * len(its))
    check("S13 分份:P 22、Q 3、未歸 2 → P 20、P 2、Q 3、未歸 2", [len(p[0]) for p in parts] == [20, 2, 3, 2]
          and [g[0] for g in groups] == ["Projects/P.md", "Projects/Q.md", None], str([len(p[0]) for p in parts]))
    check("S13 未歸計劃那組的材料涉及碰到的全部計劃;有經過條款的只涉及那份計劃", m._choice_layer_plans(xs[26], segs[("F26.kt", "f26")], live) == (None, live)
          and m._choice_layer_plans(xs[0], segs[("F00.kt", "f0")], live) == ("Projects/P.md", ["Projects/P.md"]), "")
    big = m._CHOICE_LAYER_PART_BYTES
    parts = m._choice_layer_split([("P", xs[:8])], lambda its: (big + 1) if len(its) > 4 else 10)
    check("S13 存活自己的材料加總超過上限 → 存活數減半再切(r2 N3 起只拿存活材料比,另見 t_choice_layer_split_shared_plan)",
          [len(p[0]) for p in parts] == [4, 4] and not any(p[1] for p in parts), str([len(p[0]) for p in parts]))


def t_choice_layer_record_validate():
    """[選擇點存活回指 S14] choice-layer <結果.json> --list:有一筆不合(鍵不在清單、同鍵重複、layer 不在 1–4、引句少於 10 實字、第 3 層引句不在那條條款
    或那條沒綁測試也沒標人工驗(2026-12-13 起人工驗條款收進第 3 層,Projects/選擇點判讀誤報修補_計劃)、第 2 層引句不在那一段或也在某條條款、第 1 層問題缺四字樣之一、第 4 層理由不足 10 實字、欄位超過長度上限)→ 那一筆不收(每案只送一筆,所以整份沒寫、rc2;多筆時其餘照記由 t_choice_layer_partial_record 守)、
    逐筆印不合處、治理帳不寫、判讀檔不寫;全部合格 → 每筆一份判讀檔、一個 layer 事件(單筆 ≤ 4096 位元組、deps_sha 與判讀檔雜湊都在)。
    判準來源:計劃預期值表 S14 五列、〈範圍〉9。翻紅釘:拿掉任一道檢查 → 那一案被收而紅。"""
    roots = []
    try:
        root, fake, lid, _t, _rec, _a = _ckl_setup(4, {}, record=False, extra={f"{_KSP_V}/{_CKL_PLAN_REL}": _CK_PLAN.format(status="doing", clauses=_CKLM_CLAUSES)})
        roots += [root, fake]
        good = _ckl_ans(4, {2: 1, 3: 2, 4: 3})

        def one(i, **kw):
            return dict(good[i], **kw)
        q = lambda w, quote: [{"plan": _CKL_PLAN_REL, "where": w, "quote": quote}]
        bad = {
            "鍵不在清單": [one(0, fp="nope")],
            "同鍵重複": [good[0], good[0]],
            "layer 不在 1–4": [one(0, layer=5)],
            "引句少於 10 實字": [one(2, basis=q("S1", "顯示輸入框"))],
            "第 3 層那條沒綁測試也沒標人工驗": [one(2, basis=q("S4", "當網路斷線,系統 應 顯示離線提示"))],
            "第 3 層引句不在那條條款": [one(2, basis=q("S1", "當沒有結果,系統 應 顯示空狀態"))],
            "第 2 層引句不在那一段": [one(1, basis=q("〈範圍〉", "當使用者開啟頁面,系統 應 顯示輸入框"))],
            "第 2 層引句也在條款": [one(1, basis=q("〈範圍〉", "當沒有結果,系統 應 顯示空狀態"))],
            "第 1 層問題缺字樣": [one(0, question="要不要顯示說明,現在是哪個")],
            "第 4 層理由不足": [one(0, layer=4, reason="一樣")],
            "欄位超過長度上限": [one(0, before="長" * 301)],
            "不認得的欄位": [one(0, extra="x")],
        }
        res = {}
        for name, items in bad.items():
            p = _ckl_write(root, items, name="bad.json")
            res[name] = _ckl_cmd(root, fake, str(p), "--list", lid)
        layers_dir = Path(root) / "governance" / "choice-layers"
        ok = {n: r.returncode == 2 and "整份沒寫" in r.stderr and bool(_re_t().search(r"第 [12] 筆", r.stderr)) for n, r in res.items()}
        check("S14 每一種不合都整份拒收 rc2、逐筆印不合處", all(ok.values()), {n: res[n].stderr[-200:] for n, v in ok.items() if not v})
        check("S14 拒收時治理帳沒有 layer 事件、沒有判讀檔", not _ck_gov(root, kind="layer") and not (layers_dir.exists() and any(layers_dir.iterdir())), "")
        r = _ckl_cmd(root, fake, str(_ckl_write(root, good)), "--list", lid)
        evs = _ck_gov(root, kind="layer")
        files = sorted(layers_dir.glob("*.json")) if layers_dir.exists() else []
        sizes = [len(ln.encode("utf-8")) for ln in (Path(root) / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines() if '"kind": "layer"' in ln]
        check("S14 三筆都合格(第 1、2、3 層)→ 3 份判讀檔、3 個 layer 事件,每筆 ≤ 4096 位元組",
              r.returncode == 0 and len(files) == 3 and sorted(e["layer"] for e in evs) == [1, 2, 3] and len(sizes) == 3 and max(sizes) <= 4096
              and all(e.get("deps_sha") and e.get("judgment", "").startswith("governance/choice-layers/") for e in evs), f"{r.stdout}\n{r.stderr[-400:]}\n{evs}")
        import hashlib
        check("S14 判讀檔名是內容雜湊、事件的 judgment_sha 對得上", all(hashlib.sha256(f.read_bytes()).hexdigest() == f.stem for f in files)
              and {e["judgment_sha"] for e in evs} == {f.stem for f in files}, "")
        check("S14 清單不在 → rc2、印「清單不在了」", "清單不在了" in _ckl_cmd(root, fake, str(_ckl_write(root, good)), "--list", "0" * 12).stderr, "")
    finally:
        _ck_cleanup(*roots)


def t_choice_layer_validity():
    """[選擇點存活回指 S15] 第 3 層判讀引 P#S1:之後改別的條款 S2 → 照舊第 3 層;改 S1 → 第 3 層標待複核;第 1 層判讀在 P 加一條新條款之後 → 第 1 層標待複核、
    不會變成未判讀;只改 frontmatter 的 updated → 兩筆照舊。判準來源:計劃預期值表 S15 四列、〈範圍〉9 判讀狀態的表。
    翻紅釘:deps_sha 用整份計劃 → 改 S2 那案第 3 層也標待複核而紅;依據變了當成沒判讀 → 待複核那案變未判讀而紅;沒剝 frontmatter → updated 那案紅。"""
    roots = []
    try:
        root, fake, _lid, _t, rec, _a = _ckl_setup(3, {2: 3, 3: 1})
        roots += [root, fake]
        l3, l1 = _ck_loc(2), _ck_loc(3)
        at = _ckl_points(root, fake)
        check("S15 前置:記了第 3 層與第 1 層", rec.returncode == 0 and at.get(l3, "").endswith("第 3 層 條款寫了、測試沒驗到:Projects/選擇_計劃#S1")
              and "第 1 層 規格沒寫:當兩個值相等時" in at.get(l1, ""), f"{rec.stderr[-300:]}\n{at}")
        _ckl_plan_edit(root, "status: doing", "status: doing\nupdated: 2026-11-27")
        at = _ckl_points(root, fake)
        check("S15 只改 frontmatter → 兩筆照舊(沒有待複核)", "待複核" not in at.get(l3, "") + at.get(l1, "") and "第 3 層" in at.get(l3, "") and "第 1 層" in at.get(l1, ""), str(at))
        _ckl_plan_edit(root, "系統 應 顯示空狀態", "系統 應 顯示空狀態與重試按鈕")
        at = _ckl_points(root, fake)
        check("S15 改別的條款 S2 → 第 3 層照舊", at.get(l3, "").endswith("第 3 層 條款寫了、測試沒驗到:Projects/選擇_計劃#S1") and "待複核" not in at.get(l3, ""), at.get(l3))
        check("S15 第 1 層在條款改了之後 → 標待複核、照樣顯示第 1 層(不是未判讀)", "⚠ 計劃改過、待複核:第 1 層 規格沒寫" in at.get(l1, ""), at.get(l1))
        _ckl_plan_edit(root, "系統 應 顯示輸入框 [test:alphaCase]", "系統 應 顯示輸入框與標題 [test:alphaCase]")
        at = _ckl_points(root, fake)
        check("S15 改了引的 S1 → 第 3 層標待複核", "⚠ 計劃改過、待複核:第 3 層 條款寫了、測試沒驗到" in at.get(l3, ""), at.get(l3))
        root2, fake2, _l, _t2, _r2, _a2 = _ckl_setup(2, {2: 1})
        roots += [root2, fake2]
        _ckl_plan_edit(root2, "- [S3] 當人工檢查畫面", "- [S4] 當網路斷線,系統 應 顯示離線提示 [test:bravoCase]\n- [S3] 當人工檢查畫面")
        at2 = _ckl_points(root2, fake2)
        check("S15 第 1 層判讀,P 加一條新條款 → 第 1 層標待複核、不會變未判讀", "⚠ 計劃改過、待複核:第 1 層" in at2.get(_ck_loc(2), ""), str(at2))
    finally:
        _ck_cleanup(*roots)


def t_choice_layer_withdraw():
    """[選擇點存活回指 S20] choice-layer --withdraw <檔>:<行> --reason 撤回一筆第 2 層判讀 → choice-points 改印未判讀(沒開覆蓋時是未分類)、下一次 --template 出那一行;
    --redo <檔>:<行> 對已有有效判讀的行照樣出材料;理由不足 10 實字、那一行沒有判讀 → rc2。判準來源:計劃預期值表 S20 列、〈範圍〉9 撤回。
    翻紅釘:撤回不寫 layer 0 → choice-points 照印第 2 層而紅;--redo 不看 → 有效判讀那行沒出而紅。"""
    roots = []
    try:
        root, fake, _lid, _t, rec, _a = _ckl_setup(3, {2: 2, 3: 3})
        roots += [root, fake]
        l2, l3 = _ck_loc(2), _ck_loc(3)
        at = _ckl_points(root, fake)
        check("S20 前置:第 2 層與第 3 層", rec.returncode == 0 and "第 2 層 正文寫了、條款沒收:Projects/選擇_計劃〈範圍〉「" in at.get(l2, "") and "第 3 層" in at.get(l3, ""),
              f"{rec.stderr[-300:]}\n{at}")
        short = _ckl_cmd(root, fake, "--withdraw", l2, "--reason", "錯了", "--diff", "main..HEAD")
        none = _ckl_cmd(root, fake, "--withdraw", _ck_loc(1), "--reason", "判讀讀錯了引句的意思要重判", "--diff", "main..HEAD")
        check("S20 理由不足 10 實字、那一行沒有判讀 → rc2", short.returncode == 2 and none.returncode == 2, short.stderr + none.stderr)
        w = _ckl_cmd(root, fake, "--withdraw", l2, "--reason", "判讀讀錯了引句的意思要重判", "--diff", "main..HEAD")
        at = _ckl_points(root, fake)
        ev = _ck_gov(root, kind="layer")[-1]
        check("S20 撤回 → 寫 layer 0、judgment 空字串、帶 reason;choice-points 改印未分類(沒開覆蓋),第 3 層那行照舊", w.returncode == 0 and ev["layer"] == 0
              and ev["judgment"] == "" and ev.get("reason") and at.get(l2, "").endswith("存活  未分類") and "第 3 層" in at.get(l3, ""), f"{w.stderr}\n{at}")
        t = _ckl_cmd(root, fake, "--template", "--diff", "main..HEAD")
        check("S20 下一次 --template 出撤回的那一行、不出有效判讀那一行", f"{_CHOICE_MAIN}:{4 + 2}" in t.stdout and f"{_CHOICE_MAIN}:{4 + 3}" not in t.stdout, t.stdout[:800])
        t2 = _ckl_cmd(root, fake, "--template", "--diff", "main..HEAD", "--redo", l3)
        check("S20 --redo 對已有有效判讀的行照樣出材料", f"{_CHOICE_MAIN}:{4 + 3}" in t2.stdout and f"{_CHOICE_MAIN}:{4 + 2}" in t2.stdout, t2.stdout[:800] + t2.stderr[-300:])
        ev3 = next(e for e in _ck_gov(root, kind="layer") if e["layer"] == 3)
        jf = Path(root) / ev3["judgment"]
        jf.write_text(jf.read_text(encoding="utf-8").replace("不顯示輸入框", "不顯示輸入匡"), encoding="utf-8")
        at = _ckl_points(root, fake)
        check("〈範圍〉9 判讀檔內容被改(雜湊對不上)→ 當成沒有判讀", at.get(l3, "").endswith("存活  未分類"), at.get(l3))
    finally:
        _ck_cleanup(*roots)


_CKLM_CLAUSES = _CKL_CLAUSES.replace("- [S3] 當人工檢查畫面", "- [S4] 當網路斷線,系統 應 顯示離線提示\n"
                                     "- [S5] 當逾時,系統 應 顯示重試按鈕 [manual:已撤除,見別處]\n"
                                     "- [S6] 當列印收據,系統 應 顯示預覽 [manual:看預覽畫面] [keeps]\n"
                                     "- [S7] 當匯出報表,系統 應 顯示下載連結 [manual:已撤除,舊做法] [manual:看下載連結]\n- [S3] 當人工檢查畫面")


def _cklm_judgments(root):
    """判讀檔依 fp 對照(choice-layers 底下每份 json)。"""
    import json as _j
    d = Path(root) / "governance" / "choice-layers"
    out = {}
    for f in sorted(d.glob("*.json")) if d.exists() else []:
        doc = _j.loads(f.read_text(encoding="utf-8"))
        out[doc["fp"]] = doc
    return out


def t_choice_layer_manual_clause():
    """[選擇點判讀誤報修補 S1] 人工驗條款收進第 3 層:第 3 層引人工驗條款 S3 → 收件、判讀檔 cite_manual 為真、choice-points 那行印第 3 層與
    「人工驗條款:補自動測試或放行」;引有綁測試的 S1 → cite_manual 為假、那行不含「人工驗條款」;引沒綁也沒標的 S4、或「已撤除」的 S5 → 整份拒收 rc2;
    材料裡 S3 標「(人工驗)」、S5 不標,作答格式提到人工驗。判準來源:Projects/選擇點判讀誤報修補_計劃 預期值表 S1 列、〈範圍〉1、2。
    翻紅釘:讀端不收人工驗 → ①rc2 而紅;已撤除沒排除 → ④被收而紅;cite_manual 恆真 → ②那行含「人工驗條款」而紅。"""
    roots = []
    try:
        n = 4
        root, fake = _ck_repo(n, {"alphaCase": {"kill": [1]}}, clauses=_CKLM_CLAUSES)
        roots += [root, fake]
        _ck_run(root, fake)
        t = _ckl_cmd(root, fake, "--template", "--diff", "main..HEAD")
        lid, out = _ckl_lid(t), t.stdout
        check("S1 (代碼審 r2 測試席 #4)S7 兩個 [manual:] 一個已撤除、一個有效 → 照樣標(人工驗)(全部以已撤除起頭才不算)", "- S7(人工驗):" in out, out[:2500])
        check("S1 材料:S3 標(人工驗)、S5(已撤除)不標、作答格式提到人工驗", t.returncode == 0 and "- S3(人工驗):" in out and "- S5(人工驗)" not in out
              and "人工驗" in out.split("## 作答格式", 1)[-1], f"{t.returncode}\n{t.stderr[-300:]}\n{out[:2500]}")
        q = lambda w, quote: [{"plan": _CKL_PLAN_REL, "where": w, "quote": quote}]
        base = dict(_CKL_ANS[3], file=_CHOICE_MAIN)
        a_s4 = dict(base, fp=_ck_fp(4, n), basis=q("S4", "當網路斷線,系統 應 顯示離線提示"))
        a_s5 = dict(base, fp=_ck_fp(4, n), basis=q("S5", "當逾時,系統 應 顯示重試按鈕"))
        r4 = _ckl_cmd(root, fake, str(_ckl_write(root, [a_s4], name="s4.json")), "--list", lid)
        r5 = _ckl_cmd(root, fake, str(_ckl_write(root, [a_s5], name="s5.json")), "--list", lid)
        a_s6 = dict(base, fp=_ck_fp(4, n), basis=q("S6", "當列印收據,系統 應 顯示預覽"))
        r6 = _ckl_cmd(root, fake, str(_ckl_write(root, [a_s6], name="s6.json")), "--list", lid)
        check("S1 (代碼審 r1 測試席 #6)同時標 [manual:] 與 [keeps] 的 S6:材料不標(人工驗)、第 3 層引它整份拒收 rc2",
              "- S6(人工驗)" not in out and r6.returncode == 2 and "整份沒寫" in r6.stderr, f"{r6.returncode} {r6.stderr[-300:]}")
        check("S1 第 3 層引沒綁也沒標的 S4、或已撤除的 S5 → 整份拒收 rc2", r4.returncode == 2 and "整份沒寫" in r4.stderr and r5.returncode == 2 and "整份沒寫" in r5.stderr,
              f"{r4.returncode} {r4.stderr[-300:]}\n{r5.returncode} {r5.stderr[-300:]}")
        a_s3 = dict(base, fp=_ck_fp(2, n), basis=q("S3", "當人工檢查畫面,系統 應 顯示標題"))
        a_s1 = dict(base, fp=_ck_fp(3, n), basis=q("S1", "當使用者開啟頁面,系統 應 顯示輸入框"))
        r = _ckl_cmd(root, fake, str(_ckl_write(root, [a_s3, a_s1])), "--list", lid)
        js = _cklm_judgments(root)
        check("S1 第 3 層引 S3(人工驗)與 S1(有綁測試)→ 收件 rc0;cite_manual 各為真、假", r.returncode == 0
              and js.get(_ck_fp(2, n), {}).get("cite_manual") is True and js.get(_ck_fp(3, n), {}).get("cite_manual") is False,
              f"{r.returncode}\n{r.stderr[-400:]}\n{ {k: v.get('cite_manual') for k, v in js.items()} }")
        at = _ckl_points(root, fake)
        check("S1 choice-points:S3 那行印第 3 層與「人工驗條款:補自動測試或放行」、S1 那行不含「人工驗條款」",
              "第 3 層 條款寫了、測試沒驗到" in at.get(_ck_loc(2), "") and "人工驗條款:補自動測試或放行" in at.get(_ck_loc(2), "")
              and "第 3 層 條款寫了、測試沒驗到" in at.get(_ck_loc(3), "") and "人工驗條款" not in at.get(_ck_loc(3), ""), str(at))
    finally:
        _ck_cleanup(*roots)


def t_situation_rule_test_name_shared_rule_point():
    """[選擇點判讀誤報修補 S7] 寫回指令(--point 與 --seg 兩條路)的 --test 走共用測試名規則(_bind_name_problem),只另擋「拆完是空的」:
    含空白的句子名、反引號包住的名稱、含半形直線、中間夾反引號的名稱不因名稱擋;含方括號、半形逗號、空的 → 擋下、訊息帶共用規則白話;
    一對空反引號 → 訊息講「反引號」;擋下時計劃不動;頭尾帶空白的名稱去空白後認到既有條款、不插第二條;共用那支對半形直線照舊放行(guard bind 不退步)。
    判準來源:Projects/選擇點判讀誤報修補_計劃 預期值表 S7 列、〈範圍〉6。
    這支跑 --point 那條路(--seg 那條路在 t_situation_rule_test_name_shared_rule_seg;拆兩支是因為合在一起單支約 170 秒、貼近 180 秒上限;名字刻意不互為前綴:-k 是子字串比對,前綴名會把另一支一起選進同一次指令,逾時上限算的是整次指令)。
    翻紅釘:照舊用自訂字元表 → 句子名被擋而紅;沒補「拆完是空的」→ 空反引號被收而紅;只改一條路 → 另一條路那幾案紅;入口沒去空白 → 插第二條而紅。"""
    _srtn_shared("--point")


def t_situation_rule_test_name_shared_rule_seg():
    """[選擇點判讀誤報修補 S7] 同 t_situation_rule_test_name_shared_rule_point,跑 --seg 那條路(情境段寫回):句子名、反引號包住、半形直線、中間夾反引號不因名稱擋;
    方括號、半形逗號、空的、一對空反引號擋下、計劃不動;頭尾帶空白去空白後寫回、人裁事件記去空白後的名稱。判準來源同那一支。"""
    _srtn_shared("--seg")


def _srtn_shared(which):
    m = _load_lumos_inproc()
    roots = []
    try:
        if which == "--point":
            root, fake = _ck_repo(2, {"alphaCase": {"kill": [1, 2]}})
            roots += [root, fake]
            point_args = ["--point", _ck_loc(1), "--gap", "spec-missing", "--parent", "none"]
            run, state = (lambda name: _sub_sr(root, fake, *point_args, test=name)), (lambda: _sub_state(root))
        else:
            cat = _srl_cat()
            sroot, splan, ssha = _srl_repo()
            roots.append(sroot)
            seg = _srl_segs(sroot, cat, ssha)[0]["seg"]
            run, state = (lambda name: _srl_run(sroot, cat, *_srl_args(seg, **{"--test": name}))), (lambda: splan.read_bytes())
        rr = str(roots[0])
        name_msgs = (m._TEST_NAME_RULE_ZH, "要是一個測試名", "反引號")
        for ok_name in ("顯示 空狀態", "`顯示空狀態`", "a|b", "a`b"):
            if ok_name in ("顯示 空狀態", "a|b"):   # 整條指令只跑兩個代表(含空白=試用出事那種、含直線);四個都直接驗參數檢查。全跑單支在修正關卡裡固定超過 180 秒
                r = run(ok_name)
                check(f"S7 {which} --test {ok_name!r} 不因名稱擋", not any(w in r.stderr for w in name_msgs) and "Traceback" not in r.stderr,
                      f"rc={r.returncode} out={r.stdout[-300:]!r} err={r.stderr[-300:]!r}")
            why = m._situation_rule_args_problem(_sub_clause_n(1), ok_name, "a.kt", "x", "y", "好", repo_root=rr)
            check(f"S7 {which} (代碼審 r2 測試席 #3)參數檢查對 {ok_name!r} 回沒問題(不是換一句訊息擋)", why is None, repr(why))
        before = state()
        cases = [("a[1]", m._TEST_NAME_RULE_ZH), ("a,b", m._TEST_NAME_RULE_ZH), ("", m._TEST_NAME_RULE_ZH), ("``", "反引號")]
        for bad, want in cases:
            r = run(bad)
            check(f"S7 {which} --test {bad!r} → rc2、訊息含「{want[:12]}」、計劃不動", r.returncode == 2 and want in r.stderr
                  and state() == before and "Traceback" not in r.stderr, f"rc={r.returncode} out={r.stdout[-300:]!r} err={r.stderr[-300:]!r}")
        if which == "--point":
            check("S7 共用名稱檢查對半形直線照舊放行(guard bind、guard settle 不退步)", m._bind_name_problem(rr, "a|b", None)[1] is None, "")
            root2, fake2 = _ck_repo(2, {"alphaCase": {"kill": [1, 2]}})
            roots += [root2, fake2]
            pa = lambda i, name: _sub_sr(root2, fake2, "--point", _ck_loc(i), "--gap", "spec-missing", "--parent", "none", test=name)
            r1 = pa(1, "alphaCase")
            _ckcc_commit(root2, msg="寫回")
            r2 = pa(2, " alphaCase ")
            plan = _sub_plan(root2)
            check("S7 頭尾帶空白的名稱去空白後認到既有條款、不插第二條、不留空白", r1.returncode == 0 and r2.returncode == 0
                  and plan.count(_SUB_C) == 1 and "[test: alphaCase" not in plan, f"{r1.returncode} {r2.returncode} {r2.stderr[-400:]}\n{plan[-600:]}")
            ev = _sub_last(root2)
            check("S7 頭尾帶空白那次:人裁事件記的測試名是去空白後的(入口去一次、之後全程用它)",
                  ev.get("test_name") == "alphaCase", f"{ev.get('test_name')!r}")
        else:
            sroot2, _splan2, ssha2 = _srl_repo()
            roots.append(sroot2)
            r3 = _srl_run(sroot2, cat, *_srl_args(_srl_segs(sroot2, cat, ssha2)[0]["seg"], **{"--test": " test_latest "}))
            g = _srl_gov(sroot2)
            check("S7 --seg 頭尾帶空白:寫回成功、人裁事件記的測試名是去空白後的", r3.returncode == 0 and g
                  and g[-1].get("test_name") == "test_latest", f"rc={r3.returncode} {r3.stderr[-300:]!r} {g[-1:]}")
    finally:
        _ck_cleanup(*roots)
