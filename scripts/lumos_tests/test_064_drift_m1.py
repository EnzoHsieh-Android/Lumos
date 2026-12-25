# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_064_drift_m1:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ═══ 舊句檢查 m1 代碼審 r1 折入(每支對一組發現;家 Systems/存量漂移守衛)═══

def _m1_git_b(root, *args, stdin=None):
    """git 呼叫,參數可以是位元組(造非 UTF-8 檔名用)。"""
    import subprocess as sp
    return sp.run([b"git", b"-C", str(root).encode(), *[a if isinstance(a, bytes) else a.encode() for a in args]],
                  input=stdin, capture_output=True)


def _m1_index_add(root, path_bytes, content_bytes):
    """不經磁碟,直接把一支檔(檔名是任意位元組)放進索引。"""
    oid = _m1_git_b(root, "hash-object", "-w", "--stdin", stdin=content_bytes).stdout.decode().strip()
    _m1_git_b(root, "update-index", "--add", "--cacheinfo", b"100644," + oid.encode() + b"," + path_bytes)


def t_drift_m1_review_r1_non_utf8_and_guard():
    """代碼審 r1 正確性-F1:檔名不是 UTF-8 時寫帳與印出照 _nodehome_show 轉義、不丟例外(warn 回 0);
    m1 裡任何沒預料到的例外兜底成判不了(state error):warn 回 0、block 回 1;連印出記帳都出錯時也只印一行。

    翻紅釘:帳的路徑不轉義 → ①紅(UnicodeEncodeError、rc 1);拿掉兜底 → ③紅(例外丟出去)。
    """
    print("t_drift_m1_review_r1_non_utf8_and_guard")
    import contextlib, io
    m = _load_lumos_inproc()
    root = _nh_repo()
    _nh_file(root, "src/a.py", "def old_func_x():\n    pass\n")
    _m1_note(root, "Systems/A.md", "# A\n只是說明")
    _nh_git(root, "add", "-A")
    _m1_index_add(root, b"legacy/se\xf1or.py", b"print 'py2 syntax'\n")
    _m1_index_add(root, b"docs/kg-knowledge/Systems/se\xf1or.md",
                  "---\ntype: system\n---\n# N\n呼叫 old_func_x。\n".encode())
    _nh_git(root, "commit", "-qm", "base", "--no-verify")
    base = _na_head(root)
    _nh_file(root, "src/a.py", "x = 1\n")
    _nh_git(root, "add", "src/a.py")
    _nh_git(root, "commit", "-qm", "del", "--no-verify")
    tip = _na_head(root)
    ls = _m1_git_b(root, "ls-tree", "-r", "--name-only", "-z", tip).stdout
    check("①前置:樹上真的有非 UTF-8 檔名的程式檔與筆記", b"se\xf1or.py" in ls and b"se\xf1or.md" in ls, str(ls[:300]))
    rc, out = _m1_run(root, f"{base}..{tip}")
    ev = _m1_events(root)
    e = ev[-1] if ev else {}
    check("①warn:不當掉、rc 0、記一筆帳", rc == 0 and "Traceback" not in out and len(ev) == 1 and e.get("state") == "done", out[-800:])
    check("①帳裡非 UTF-8 的路徑照 _nodehome_show 換成替代字元(剖不動的終點檔、只列出那一行的筆記)",
          "legacy/se�or.py" in (e.get("text_defs_paths") or [])
          and any(r["path"] == "Systems/se�or.md" for r in (e.get("rows") or [])), str(e)[:600])
    vault_rel = _M1_VAULT

    def guarded(mode):
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf), _M1Home():
            rc_ = m._drift_m1_guarded(Path(root), mode, base, tip, vault_rel)
        return rc_, buf.getvalue()
    orig = m._drift_old_sentence_check
    m._drift_old_sentence_check = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom-x"))
    try:
        ev0 = _m1_events(root)
        rc_w, out_w = guarded("warn")
        new_w = _gov_since(_m1_events(root), ev0)     # 同一秒寫進兩本的事件合讀後先後不固定,不取 [-1]
        e_w = new_w[-1] if new_w else {}
        rc_b, out_b = guarded("block")
    finally:
        m._drift_old_sentence_check = orig
    check("②判定丟例外:warn 印判不了、rc 0、帳 state error", rc_w == 0 and "工具內部出錯" in out_w and "boom-x" in out_w
          and len(new_w) == 1 and len(_gov_since(_m1_events(root), ev0)) == 2
          and e_w.get("state") == "error" and e_w.get("kind") == "warned", out_w + str(e_w))
    check("②block 照判不了的規矩擋、接略過指令", rc_b == 1 and "擋下:舊句檢查:工具內部出錯" in out_b
          and "LUMOS_SKIP_DRIFT_CHECK=1 git push" in out_b, out_b)
    orig_rep = m._drift_m1_report
    m._drift_m1_report = lambda *a, **k: (_ for _ in ()).throw(ValueError("rep-x"))
    try:
        rc_w, out_w = guarded("warn")
        rc_b, out_b = guarded("block")
    finally:
        m._drift_m1_report = orig_rep
    check("③連印出記帳都出錯:只印一行,warn 0、block 1", rc_w == 0 and rc_b == 1 and "帳也沒記" in out_w, out_w)


def t_drift_m1_review_r1_scan_budget():
    """代碼審 r1 資安-F1、邊界-F1:3 萬個名稱加超長行、同一行大量命中,都在 m1 的時間上限內結束;超過單行上限的行不掃、
    計數進結論行與帳;逐行只拿可能命中的名稱跑比對,結果跟整條正則相同;句內字眼的預先計算跟原本逐次算的相同。

    翻紅釘:拿掉單行上限 → ①紅(時間爆掉或沒計數);逐行候選漏掉某類名稱 → ②紅;預先計算的切句位置偏一格 → ③紅。
    """
    print("t_drift_m1_review_r1_scan_budget")
    import random, time as _t
    m = _load_lumos_inproc()
    root = _nh_repo()
    names = [f"gen_func_{i:06d}" for i in range(30000)]
    _nh_file(root, "src/gen.py", "".join(f"def {n}(): pass\n" for n in names))
    _m1_note(root, "Systems/A.md", "# A", about=["src/gen.py"])
    base = _m1_commit(root, "base")
    (root / "src" / "gen.py").unlink()
    dense = "現況 " + " ".join(names[i % 900] for i in range(1150))          # 單行 1 萬 9 千多字、同一行 1150 次命中
    body = ["# A", "(已移除 " + " ".join(names) + ")", " ".join(f"abc{i}" for i in range(30000)), dense]
    body += [f"呼叫 {n}" for n in names[:2000]]
    _m1_note(root, "Systems/A.md", "\n".join(body), about=["src/gen.py"])
    tip = _m1_commit(root, "del")
    check("①前置:dense 那行在上限內、另兩行超過", len(dense) <= m._DRIFT_M1_LINE_MAX < len(body[1]), str(len(dense)))
    t0 = _t.monotonic()
    _rc, out = _m1_run(root, f"{base}..{tip}")
    dt = _t.monotonic() - t0
    e = (_m1_events(root) or [{}])[-1]
    check("①3 萬個名稱加超長行:在 m1 的時間上限內結束、判完", dt < m._DRIFT_M1_BUDGET_SEC and e.get("state") == "done"
          and e.get("candidates") == 30002, f"{dt:.1f}s {str(e)[:300]}")
    check("①超過單行上限的行不掃、計數進結論行與帳(代碼審 r3 起分兩種:含消失名稱的 1 行算判不了,無關的 1 行只計數)",
          e.get("long_lines") == 1 and e.get("long_lines_other") == 1
          and f"有 1 行太長沒看(超過 {m._DRIFT_M1_LINE_MAX} 字)" in out.split("\n")[0], out[:600])
    check("①同一行大量命中照判(dense 那行列出、2000 行各一筆)", e.get("handle") == 2001, str(e.get("handle")))
    rnd = random.Random(11)
    pool = ["foo_bar", "foo_bar_x", "計算_總額", "tools/匯出報表.py", "run_all", "run_all.sh", "--restore", "--dry-run",
            "Tool_x-v2", "a/b", "中文名", "x.py"]
    toks = [*pool, "呼叫", " ", "(", ")", "。", "曾", "_", "-", "/", ".", "zz", "原本"]
    bad = []
    for _i in range(3000):
        sub = rnd.sample(pool, rnd.randint(1, len(pool)))
        ln = "".join(rnd.choice(toks) for _j in range(rnd.randint(1, 30)))
        rx = m._drift_m1_name_rx(sub)
        full = sorted({x.group(0) for x in rx.finditer(ln) if not m._drift_m1_clause_hist(ln, x.start())})
        if m._drift_m1_line_hits(m._drift_m1_name_index(sub), ln) != full:
            bad.append((sub, ln))
    check("②逐行只拿可能命中的名稱:結果跟整條正則加逐次句內判定逐字相同(3000 組隨機)", not bad, str(bad[:3]))
    alpha = [*"()（）。;；!?！？ab 曾x", "原本", "removed", "Removed"]
    bad = []
    for _i in range(3000):
        ln = "".join(rnd.choice(alpha) for _j in range(rnd.randint(0, 40)))
        cl = m._DriftM1Clauses(ln)
        bad += [(ln, p) for p in range(len(ln) + 1) if cl.hist(p) != m._drift_m1_clause_hist(ln, p)]
    check("③句內字眼的預先計算跟原本逐次算的逐位置相同", not bad, str(bad[:3]))


def t_drift_m1_review_r1_shebang_either_side():
    """代碼審 r1 外家否決-F1、外家 finder-F1、spec 對照-F4:沒副檔名的 Python 腳本拿掉 #! 或改成 shell,起點版的定義照樣抽;
    起點版或終點版任一邊是 Python 就算 Python 檔;沒副檔名的 Python 檔端到端照判。

    翻紅釘:分類只看終點首行 → ①②紅;不是 Python 的那一版照剖 → ③紅(shell 版剖不動、整支不抽)。
    """
    print("t_drift_m1_review_r1_shebang_either_side")
    root = _nh_repo()
    py = "#!/usr/bin/env python3\ndef {0}():\n    pass\n\ndef keep_{1}():\n    pass\n"
    _nh_file(root, "scripts/tool", py.format("old_helper_x", "a"))
    _nh_file(root, "scripts/tool2", py.format("old_helper_y", "b"))
    _nh_file(root, "scripts/tool3", py.format("old_helper_z", "c"))
    _m1_note(root, "Systems/A.md", "# A\n呼叫 old_helper_x\n呼叫 old_helper_y\n呼叫 old_helper_z\n呼叫 keep_c")
    base = _m1_commit(root, "base")
    _nh_file(root, "scripts/tool", "#!/bin/bash\necho old\n")
    _nh_file(root, "scripts/tool2", "just some text now\n")
    _nh_file(root, "scripts/tool3", "#!/usr/bin/env python3\ndef keep_c():\n    pass\n")
    tip = _m1_commit(root, "reformat")
    res = _m1_check(root, base, tip)
    got = {n for f in res["handle"] + res["listed"] for n in f["names"]}
    check("①前置:判完、三支沒副檔名的檔都算改到的程式檔", res["state"] == "done" and res["code_files"] == 3, str(res))
    check("①Python 腳本改成 shell:起點版的定義照樣抽、消失的列出", "old_helper_x" in got, str(got))
    check("②Python 腳本拿掉 #! 變成純文字:照樣抽、列出", "old_helper_y" in got, str(got))
    check("③兩邊都是 Python 的沒副檔名檔端到端照判;還定義著的不列", "old_helper_z" in got and "keep_c" not in got
          and not res["unparsable"], str(res["unparsable"]))


def t_drift_m1_review_r1_name_canon():
    """代碼審 r1 外家否決-F2、外家 finder-F2、邊界-F2、資安-F2:候選名稱與 --name 用同一支正規化;頭尾空白、U+2028/2029、
    方向覆寫、非 UTF-8 的名稱不列(計入 too_long)也不收表態;照貼提示印的指令一定表態得掉那一行。

    翻紅釘:候選端改回只擋控制字元 → ①②紅;表態端寫入前去空白 → ④紅。
    """
    print("t_drift_m1_review_r1_name_canon")
    import shlex
    m = _load_lumos_inproc()
    bad_names = ["--trail ", " lead_x", "a\u2028b_x", "a\u2029b_x", "x\u202eb_y", "se\udcf1or.py", "", "a" * 201, "a\tb_x"]
    check("①這些名稱正規化後不能用", all(m._drift_m1_name_canon(x) is None for x in bad_names),
          str([x for x in bad_names if m._drift_m1_name_canon(x) is not None]))
    check("①表態端用同一支:每個都 rc 2 那種錯誤、合格的收", all(m._drift_ack_names_err("m1", [x]) for x in bad_names)
          and m._drift_ack_names_err("m1", ["ok_name_x", "--restore"]) is None, "")
    root = _nh_repo(cfg={"drift_check": {"old_sentence": "block"}})
    vault = root / _M1_VAULT
    _nh_file(root, "src/x.py", "import argparse\np = argparse.ArgumentParser()\np.add_argument('--trail ')\n"
             "p.add_argument('--old-flag')\n")
    _nh_file(root, "src/line\u2028break.py", "z = 1\n")
    _m1_note(root, "Systems/N.md", "# N\n用 --trail  與 --old-flag", about=["src/x.py"])
    base = _m1_commit(root, "base")
    _nh_file(root, "src/x.py", "x = 1\n")
    (root / "src" / "line\u2028break.py").unlink()
    _m1_commit(root, "del")
    rc, out = _m1_run(root, f"{base}..HEAD")
    e = _m1_events(root)[-1]
    lno = _m1_lno(root, "Systems/N.md", "--old-flag")
    check("②頭尾空白的旗標、帶 U+2028 的路徑與檔名不列、計入 too_long", e["too_long"] == 3 and "'--name=--trail '" not in out
          and f"Systems/N.md:{lno}" in out and rc == 1, out[-1000:])
    hint = next((x.split("確定照留就 ", 1)[1] for x in out.splitlines() if f"N {lno} --kind m1" in x), None)
    check("③前置:提示只帶合格名稱", hint is not None and "--name=--old-flag" in hint and "trail" not in hint, str(hint))
    if hint:
        r = run(vault, *shlex.split(hint.replace("<為什麼照留>", "舊旗標的說明照留"))[1:])
        _m1_commit(root, "ack")
        rc, out = _m1_run(root, f"{base}..HEAD")
        check("④照貼提示表態後,那一行不再列、block 放行", r.returncode == 0 and f"Systems/N.md:{lno}" not in out and rc == 0,
              r.stderr + out[-600:])


def t_drift_m1_review_r1_shared_parsers():
    """代碼審 r1 架構對齊-F1:改到哪些檔用共用的 _nodehome_name_status 解析,不另手刻;行為照舊。

    翻紅釘:改回手刻 split → ①紅。
    """
    print("t_drift_m1_review_r1_shared_parsers")
    import inspect
    m = _load_lumos_inproc()
    src = inspect.getsource(m._drift_m1_changes)
    check("①用共用解析、沒有手刻的 NUL 切分", "_nodehome_name_status(" in src and 'split(b"\\0")' not in src, src)
    root = _nh_repo()
    _nh_file(root, "src/a.py", "a_x = 1\n")
    _nh_file(root, "src/b.py", "b_x = 1\n")
    base = _m1_commit(root, "b")
    _nh_file(root, "src/a.py", "a_x = 2\n")
    (root / "src" / "b.py").unlink()
    _nh_file(root, "src/c.py", "c_x = 1\n")
    tip = _m1_commit(root, "t")
    run_ = m._DriftM1Run(Path(root), base, tip, _M1_VAULT, 10 ** 12, lambda: 0)
    check("②狀態與路徑照舊", m._drift_m1_changes(run_) == [("M", "src/a.py"), ("D", "src/b.py"), ("A", "src/c.py")],
          str(run_.changes))


def t_drift_m1_review_r1_ledger_kinds_and_umask():
    """代碼審 r1 併發回滾-F1/F2/F3:umask 002 也建得起快取與留痕(新建的層明給 0700;代碼審 r2 起判準不放寬,既有的 0775 照樣不信);
    沒有起點記 range-unavailable,gov --stats 不算成被跳過;gov 去重把 check 欄算進去,同一次推送 c 類與 m1 兩筆都看得到。

    翻紅釘:新建的層不明給 0700 → ①紅;no-base 記 skipped → ②紅;去重鍵不帶 check → ③紅。
    """
    print("t_drift_m1_review_r1_ledger_kinds_and_umask")
    import json as _j, os as _o, stat as _st
    m = _load_lumos_inproc()
    h = Path(tempfile.mkdtemp())
    old = _o.umask(0o002)
    try:
        with _M1Home(h):
            d = m._drift_m1_cache_dir()
            ok_miss = m._drift_m1_ledger_miss(h, "a" * 40, "done")
        h2 = Path(tempfile.mkdtemp())
        (h2 / ".cache").mkdir(mode=0o775)
        _o.chmod(h2 / ".cache", 0o775)
        with _M1Home(h2):
            d2 = m._drift_m1_cache_dir()
    finally:
        _o.umask(old)
    modes = [(h / ".cache" / x).stat().st_mode for x in ("", "lumos", "lumos/drift-defs")] if d else []
    check("①umask 002:快取目錄建得起來、新建的層別人不可寫,留痕也寫得進去", d is not None and ok_miss
          and all(not (x & _st.S_IWOTH) for x in modes), str([oct(x) for x in modes]))
    check("①既有的 ~/.cache 是 0775(別人建的、group 可寫):判準不放寬,不用快取(代碼審 r2 架構對齊席)", d2 is None, "")
    h3 = Path(tempfile.mkdtemp())
    (h3 / ".cache").mkdir()
    _o.chmod(h3 / ".cache", 0o777)
    with _M1Home(h3):
        check("①別人可寫(0777)照樣不信", m._drift_m1_cache_dir() is None, "")
    root = _nh_repo()
    vault = root / _M1_VAULT
    _nh_file(root, "src/a.py", "def gone_x():\n    pass\n")
    tip = _m1_commit(root, "b")
    res = _m1_check(root, None, tip)
    _m1_report(res, "warn", root=root, base=None, tip=tip)
    e = _m1_events(root)[-1]
    r = run(vault, "gov", "--stats")
    check("②沒有起點記 range-unavailable;gov --stats 的「被跳過」不含 drift-check",
          e["state"] == "no-base" and e["kind"] == "range-unavailable" and "被跳過" not in r.stdout, r.stdout[-600:])
    log = root / "docs" / ".governance-log.jsonl"
    ev = {"ts": "2026-09-30T09:00:00+08:00", "commit": "abc1234", "gate": "drift-check", "kind": "warned", "hard": False,
          "nodes": ["Systems/A"], "note": "c類那筆", "detail": "c類那筆"}
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(_j.dumps(ev, ensure_ascii=False) + "\n")
        fh.write(_j.dumps(dict(ev, note="m1那筆", detail="m1那筆", check="old-sentence"), ensure_ascii=False) + "\n")
    r = run(vault, "gov", "--since", "9999", "--full")   # 紀錄時間寫死,預設只看近 90 天
    check("③同提交、同筆記、同 kind 的 c 類與 m1 兩筆,gov 去重後都在", "c類那筆" in r.stdout and "m1那筆" in r.stdout, r.stdout[-800:])


def t_drift_m1_review_r1_spec_gaps():
    """代碼審 r1 spec 對照-F4、F6 與合約圖譜-F1:〈做法〉寫了、原本沒有測試碰到的行為。

    翻紅釘:other_files 那行不印 → ①紅;時間到不印「以下只是已找到的部分」→ ②紅;起點算不出來不判 git-failed → ③紅;
    rows 的名稱不排序 → ④紅;略過時 m1 照跑 → ⑤紅;終點語料的大檔略過 → ⑥紅;快取寫不進去就當掉 → ⑦紅;
    drift check --help 沒提 old_sentence → ⑧紅。
    """
    print("t_drift_m1_review_r1_spec_gaps")
    import subprocess as _sp
    m = _load_lumos_inproc()
    root = _nh_repo()
    _nh_file(root, "src/a.py", "def zeta_name_x():\n    pass\n\ndef alpha_name_x():\n    pass\n\ndef still_here_x():\n    pass\n")
    _nh_file(root, "tools/run.sh", "#!/bin/bash\necho hi\n")
    big = "def still_here_x():\n    pass\n" + "".join(f"def g_{i}(): pass\n" for i in range(240000))
    _nh_file(root, "src/big.py", big)
    _m1_note(root, "Systems/A.md", "# A\n呼叫 zeta_name_x 與 alpha_name_x 與 still_here_x")
    base = _m1_commit(root, "base")
    _nh_file(root, "src/a.py", "x = 1\n")
    (root / "tools" / "run.sh").unlink()
    tip = _m1_commit(root, "del")
    res = _m1_check(root, base, tip)
    rc, out = _m1_report(res, "warn", root=root, base=base, tip=tip)
    check("①這次有 1 支非 Python 程式檔改動(只看路徑)", "這次有 1 支非 Python 程式檔改動(只看路徑)" in out, out)
    check("⑥終點語料裡沒改到的大檔用文字抽,還定義著的不算消失", "still_here_x" not in res["gone"] and "zeta_name_x" in res["gone"]
          and "src/big.py" in res["text_defs"], str(res["gone"]))
    e = _m1_events(root)[-1]
    check("④帳 rows 的名稱排序", e["rows"] and e["rows"][0]["names"] == ["alpha_name_x", "zeta_name_x"]
          and m._drift_m1_rows([_m1_f("Systems/A.md", 3, ["zeta_q", "alpha_q"])], 1)[0]["names"] == ["alpha_q", "zeta_q"],
          str(e.get("rows")))
    part = _m1_res(state="timeout", cand=None, handle=[_m1_f("Systems/A.md", 3, ["foo_bar"])])
    rc, out = _m1_report(part, "warn")
    check("②時間到而有已找到的:印「以下只是已找到的部分」與那幾筆", "以下只是已找到的部分" in out and "Systems/A.md:3" in out, out)
    r_t = _m1_check(root, ("unknown", "起點算不出來"), tip)
    check("③推送起點算不出來 → git-failed、改到的程式檔數是 null", r_t["state"] == "git-failed" and r_t["code_files"] is None, str(r_t))
    n0 = len(_m1_events(root))
    rc, out = _m1_run(root, f"{base}..{tip}", env={"LUMOS_SKIP_DRIFT_CHECK": "1"})
    check("⑤LUMOS_SKIP_DRIFT_CHECK=1:m1 不跑、不另記帳", rc == 0 and "舊句檢查" not in out and len(_m1_events(root)) == n0, out)
    check("⑤drift fix --keep 走 cmd_drift_ack 寫 c2 時名稱是 None、不擋", m._drift_ack_names_err("c2", None) is None, "")
    h = Path(tempfile.mkdtemp())
    with _M1Home(h):
        d = m._drift_m1_cache_dir()
    orig_mk = tempfile.mkstemp

    def no_space(*a, **k):
        raise OSError(28, "No space left on device")
    tempfile.mkstemp = no_space
    try:
        r_ro = _m1_check(root, base, tip, home=h)
    finally:
        tempfile.mkstemp = orig_mk
    check("⑦快取寫不進去(磁碟滿):照常判完、沒有快取檔", r_ro["state"] == "done" and r_ro["parsed"] > 0 and not list(d.glob("*")),
          f"{r_ro['state']} parsed={r_ro['parsed']} files={list(d.glob('*'))[:3]}")
    (root / ".lumos").mkdir(exist_ok=True)
    (root / ".lumos" / "config.json").write_text('{"drift_check": {"gate": "warn", "old_sentence": "off"}}', encoding="utf-8")
    lines = m._drift_gate_doctor_lines(root)
    check("⑧doctor 講 old_sentence 的值(代碼審 r2 起自己一行)", any("把舊句檢查關掉了(drift_check.old_sentence=off)" in x
                                                                  for x in lines), str(lines))
    r = _sp.run([sys.executable, GRAPHCTL, "drift", "check", "--help"], capture_output=True, text=True)
    check("⑧drift check --help 講到舊句檢查與 old_sentence 開關", "舊句檢查" in r.stdout and "drift_check.old_sentence" in r.stdout,
          r.stdout[:600])


# ═══ 舊句檢查 m1 代碼審 r2 折入(家 Systems/存量漂移守衛)═══

def t_drift_m1_review_r2_entry_guard():
    """代碼審 r2 spec 對照-F1:從 cmd_drift_check 入口走進去、m1 內部丟例外:warn 回 0、block 回 1,帳 state error;
    m1 擋下時自己印的逃生提示講 drift_check.old_sentence(正確性-F3)。

    翻紅釘:入口改回不經 _drift_m1_guarded → ①紅(例外丟出去);逃生提示拿掉 → ③紅。
    """
    print("t_drift_m1_review_r2_entry_guard")
    import contextlib, io, json as _j
    m = _load_lumos_inproc()
    root = _nh_repo(cfg={"drift_check": {"gate": "warn", "old_sentence": "warn"}})
    _nh_file(root, "src/a.py", "def gone_x():\n    pass\n")
    _m1_note(root, "Systems/A.md", "# A\n呼叫 gone_x。", about=["src/a.py"])
    base = _m1_commit(root, "base")
    _nh_file(root, "src/a.py", "x = 1\n")
    tip = _m1_commit(root, "del")

    def entry():
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf), _M1Home():
            m._DRIFT_LS_CACHE.clear()
            m._DRIFT_OID_CACHE.clear()
            rc_ = m.cmd_drift_check(repo=str(root), diff_range=f"{base}..{tip}")
        return rc_, buf.getvalue()
    orig = m._drift_old_sentence_check
    m._drift_old_sentence_check = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("entry-boom"))
    try:
        rc_w, out_w = entry()
        e_w = _m1_events(root)[-1]
        (root / ".lumos" / "config.json").write_text(_j.dumps({"drift_check": {"gate": "warn", "old_sentence": "block"}}),
                                                     encoding="utf-8")
        _nh_commit(root, "block")
        tip = _na_head(root)
        rc_b, out_b = entry()
    finally:
        m._drift_old_sentence_check = orig
    check("①入口 warn:m1 丟例外 → 回 0、印判不了、帳 state error", rc_w == 0 and "工具內部出錯" in out_w and "entry-boom" in out_w
          and e_w.get("state") == "error", out_w[-600:])
    check("②入口 block:m1 丟例外 → 回 1", rc_b == 1 and "擋下:舊句檢查:工具內部出錯" in out_b, out_b[-600:])
    check("③m1 擋下時的逃生提示講 drift_check.old_sentence", "drift_check.old_sentence 設成 warn" in out_b, out_b[-600:])
    hook = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    ci = Path(GRAPHCTL).resolve().parent.parent / ".github" / "workflows" / "ci.yml"
    check("④推送前掛鉤與 CI 的逃生句都提到舊句檢查擋下時改 drift_check.old_sentence",
          "擋下:舊句檢查" in hook and "drift_check.old_sentence" in hook
          and (not ci.is_file() or "drift_check.old_sentence" in ci.read_text(encoding="utf-8")), "")


def t_drift_m1_review_r2_long_lines_count_as_unknown():
    """代碼審 r2 資安-F1:有超長行沒看時,block 照判不了擋(講明原因)、warn 只印;結論行不說「沒有還在講的」,講「有 N 行太長沒看」。

    翻紅釘:「有東西」不算超長行 → ①紅;結論行照舊說「沒有還在講的」→ ②紅。
    """
    print("t_drift_m1_review_r2_long_lines_count_as_unknown")
    import json as _j
    root = _nh_repo(cfg={"drift_check": {"old_sentence": "block"}})
    _nh_file(root, "src/a.py", "def old_func_x():\n    pass\n")
    _m1_note(root, "Systems/B.md", "# B\n這裡呼叫 `old_func_x` 做事。" + " " * 20000, about=["src/a.py"])
    base = _m1_commit(root, "base")
    _nh_file(root, "src/a.py", "x = 1\n")
    tip = _m1_commit(root, "del")
    rc, out = _m1_run(root, f"{base}..{tip}")
    e = _m1_events(root)[-1]
    first = out.split("\n")[0] if out else ""
    check("①前置:那一行真的超過上限、是唯一提到的地方", e.get("long_lines") == 1 and e.get("handle") == 0, str(e)[:400])
    check("①block:有超長行沒看 → 擋下、講原因、帳記 blocked", rc == 1 and first.startswith("擋下:")
          and "行超過 20000 字沒看" in out and e["kind"] == "blocked", out[-800:])
    check("②結論行講「有 1 行太長沒看」、不說「沒有還在講的」", "有 1 行太長沒看(超過 20000 字)" in first
          and "沒有還在講的" not in first, first)
    (root / ".lumos" / "config.json").write_text(_j.dumps({"drift_check": {"old_sentence": "warn"}}), encoding="utf-8")
    _nh_commit(root, "warn")
    rc, out = _m1_run(root, f"{base}..HEAD")
    check("③warn:只印、rc 0", rc == 0 and out.startswith("提醒:舊句檢查") and "有 1 行太長沒看" in out, out[-400:])


def t_drift_m1_review_r2_bidi_paths():
    """代碼審 r2 資安-F3:m1 印到終端的路徑與名稱來源的方向控制、零寬字元照 c4 證據頁那支(_drift_c4_show_name)換成 \\uXXXX;
    路徑帶這種字元的筆記不印可照貼的表態指令。

    翻紅釘:印出不經 _drift_c4_show_name → ①紅;改法照印指令 → ②紅。
    """
    print("t_drift_m1_review_r2_bidi_paths")
    root = _nh_repo()
    _nh_file(root, "src/zw\u200bx.py", "def gone_zw_x():\n    pass\n")
    _m1_note(root, "Systems/bidi\u202eevil.md", "# B\n呼叫 gone_zw_x。")
    base = _m1_commit(root, "base")
    (root / "src" / "zw\u200bx.py").unlink()
    tip = _m1_commit(root, "del")
    _rc, out = _m1_run(root, f"{base}..{tip}")
    check("①前置:有列出那一行", "gone_zw_x" in out, out[-600:])
    check("①路徑與說明裡的方向控制、零寬字元印成 \\uXXXX,終端上沒有原字元", "\u202e" not in out and "\u200b" not in out
          and "bidi\\u202eevil" in out and "zw\\u200bx.py" in out, out[-800:])
    check("②那篇筆記不印照貼的表態指令", "--kind m1 --name=gone_zw_x" not in out and "請手動表態" in out, out[-600:])


def _m1_bulk_paths_repo(n):
    """起點樹有 n 支 src/pkg_<i>/file.py(同一個內容,用 git 底層指令放進去,不寫磁碟)、終點全刪;
    Systems/Z.md 的開頭欄位藏著全部路徑(名稱先篩不剔除),Systems/A.md 有一行快 2 萬字、帶 src。"""
    root = _nh_repo()
    paths = [f"src/pkg_{i}/file.py" for i in range(n)]
    _m1_note(root, "Systems/A.md", "# A\n" + ("用 src 裡的東西 " * 2400)[:19000])
    _m1_note(root, "Systems/Z.md", "", raw="---\ntype: system\nhidden_list: " + " ".join(paths) + "\n---\n# Z\n")
    _nh_git(root, "add", "-A")
    oid = _m1_git_b(root, "hash-object", "-w", "--stdin", stdin=b"x = 1\n").stdout.decode().strip()
    _m1_git_b(root, "update-index", "--index-info", stdin="".join(f"100644 {oid}\t{p}\n" for p in paths).encode())
    _nh_git(root, "commit", "-qm", "base", "--no-verify")
    base = _na_head(root)
    _nh_git(root, "rm", "-r", "--cached", "-q", "src")
    _nh_git(root, "commit", "-qm", "del", "--no-verify")
    return root, base, _na_head(root)


def t_drift_m1_review_r2_budget_in_loops():
    """代碼審 r2 外家否決-F1:大量名稱共用第一段(src/…)時,逐行比對的桶裡與建名稱索引的迴圈都看截止時間,時間到走既有
    timeout 路徑,不會一整桶跑完才停。最壞輸入:幾千個被刪的 src/… 路徑、一行快 2 萬字帶 src。

    翻紅釘:桶裡不看時間 → ①紅;建索引不看時間 → ②紅。
    """
    print("t_drift_m1_review_r2_budget_in_loops")
    m = _load_lumos_inproc()
    root, base, tip = _m1_bulk_paths_repo(3000)
    orig = m._drift_m1_line_names
    state = {"in": False, "raised_inside": False, "calls": 0}

    def wrapped(idx, ln, tick=None):
        state["in"] = True
        try:
            return orig(idx, ln, tick)
        except m._DriftM1Stop:
            state["raised_inside"] = True
            raise
        finally:
            state["in"] = False

    def now():
        if state["in"]:
            state["calls"] += 1
        return 10 ** 9 if state["calls"] > 3 else 0
    m._drift_m1_line_names = wrapped
    try:
        r = _m1_check(root, base, tip, now=now, deadline=100)
    finally:
        m._drift_m1_line_names = orig
    check("①前置:候選是幾千個共用 src 第一段的路徑", r["candidates"] and r["candidates"] >= 3000, str(r["candidates"]))
    check("①同一桶裡跑到一半時間到 → timeout,從逐行比對裡面停下", r["state"] == "timeout" and state["raised_inside"],
          f"{r['state']} {state}")
    ticks = [0]
    m._drift_m1_name_index([f"src/p{i}/f.py" for i in range(3000)], tick=lambda: ticks.__setitem__(0, ticks[0] + 1))
    check("②建名稱索引的迴圈也看時間(3000 個名稱至少看 10 次)", ticks[0] >= 10, str(ticks[0]))


def t_drift_m1_review_r2_doctor_old_sentence():
    """代碼審 r2 正確性-F1、架構對齊-F2:doctor 對 old_sentence 自己講一行(寫了 off、寫錯值、寫了 block),不接在 gate 那行;
    gate 的提醒不靠文字過濾拆,gate 寫成 "old_sentence" 這種值也照講。

    翻紅釘:old_sentence 那行拿掉 → ①紅;改回用子字串濾警告 → ②紅。
    """
    print("t_drift_m1_review_r2_doctor_old_sentence")
    import json as _j
    m = _load_lumos_inproc()
    root = _nh_repo()
    (root / ".lumos").mkdir(exist_ok=True)

    def lines(cfg):
        (root / ".lumos" / "config.json").write_text(_j.dumps(cfg) if not isinstance(cfg, str) else cfg, encoding="utf-8")
        return m._drift_gate_doctor_lines(root)
    off = lines({"drift_check": {"old_sentence": "off"}})
    bad = lines({"drift_check": {"old_sentence": "Block"}})
    blk = lines({"drift_check": {"old_sentence": "block"}})
    wrn = lines({"drift_check": {"old_sentence": "warn"}})
    check("①只寫 old_sentence=off:doctor 自己一行講關掉了", len(off) == 1 and "關掉了(drift_check.old_sentence=off)" in off[0], str(off))
    check("①寫錯值:講沒讀懂、照總開關(這裡是 block,推送時會擋)", len(bad) == 1 and "舊句檢查的設定沒讀懂" in bad[0]
          and "'Block'" in bad[0] and "推送時會擋" in bad[0], str(bad))
    check("①寫 block(等於預設)不唸;明寫 warn 比總開關(預設 block)鬆,要唸(轉擋後跟 RULE 撤除條件那行同一個原則)",
          blk == [] and len(wrn) == 1 and "舊句檢查是 warn(drift_check.old_sentence)" in wrn[0] and "不會擋" in wrn[0], str((blk, wrn)))
    gw = lines({"drift_check": {"gate": "warn"}})
    go = lines({"drift_check": {"gate": "off"}})
    gwb = lines({"drift_check": {"gate": "warn", "old_sentence": "block"}})
    check("①沒寫 old_sentence 而 gate=warn/off:只有 gate 那一行,舊句檢查不另唸;gate=warn 明寫 block(比總開關嚴)不唸",
          len(gw) == 1 and "存量漂移檢查是 warn" in gw[0] and len(go) == 1 and "存量漂移檢查是 off" in go[0]
          and len(gwb) == 1 and "存量漂移檢查是 warn" in gwb[0], str((gw, go, gwb)))
    g = lines({"drift_check": {"gate": "old_sentence"}})
    check("②gate 寫成 \"old_sentence\":gate 那句照講、不被誤吞", any("存量漂移檢查的設定沒讀懂" in x and "'old_sentence'" in x for x in g),
          str(g))
    both = lines({"drift_check": {"gate": "warn", "old_sentence": "off"}})
    check("③gate 與 old_sentence 各自一行", len(both) == 2 and "存量漂移檢查是 warn" in both[0] and "舊句檢查關掉了" in both[1],
          str(both))


def t_drift_m1_review_r2_strict_home_dirs():
    """代碼審 r2 架構對齊-F1、資安-F2、邊界-F1:家目錄私有目錄只有一套判準(group 可寫不信);新建的層一律明給 0700,umask 002
    也建得起,m1 以外的鄰居(bound-filter、dispatch-lens、vault-lock)一樣;留痕檔是 FIFO 時不卡住、拒絕寫。

    翻紅釘:新建層只給 m1 明給 0700 → ②紅;留痕開檔不帶 O_NONBLOCK → ③紅(卡住,alarm 殺掉);group 可寫又放行 → ①紅。
    """
    print("t_drift_m1_review_r2_strict_home_dirs")
    import inspect, os as _o, stat as _st
    m = _load_lumos_inproc()
    check("①_trusted_private_dir 只有一套判準(沒有放寬的參數)", "group_ok" not in inspect.signature(m._trusted_private_dir).parameters
          and "group_ok" not in inspect.signature(m._mkdir_trusted_under_home).parameters, "")
    h = Path(tempfile.mkdtemp())
    (h / ".cache" / "lumos" / "drift-defs").mkdir(parents=True)
    for x in ("", "lumos", "lumos/drift-defs"):
        _o.chmod(h / ".cache" / x, 0o700)
    _o.chmod(h / ".cache" / "lumos" / "drift-defs", 0o770)
    with _M1Home(h):
        check("①group 可寫的快取目錄不信(同群組的人能改名換掉快取檔)", m._drift_m1_cache_dir() is None, "")
    old = _o.umask(0o002)
    try:
        h2 = Path(tempfile.mkdtemp())
        with _M1Home(h2):
            got = {sub: m._mkdir_trusted_under_home(".cache", "lumos", sub) for sub in ("bound-filter", "dispatch-lens", "vault-lock")}
    finally:
        _o.umask(old)
    modes = [(h2 / ".cache" / x).stat().st_mode & 0o777 for x in ("", "lumos", "lumos/bound-filter")]
    check("②umask 002:鄰居的目錄也建得起、新建的層都是 0700", all(got.values()) and all(x == 0o700 for x in modes),
          f"{got} {[oct(x) for x in modes]}")
    h3 = Path(tempfile.mkdtemp())
    with _M1Home(h3):
        m._mkdir_trusted_under_home(".cache", "lumos", "drift-m1")
        _o.mkfifo(h3 / ".cache" / "lumos" / "drift-m1" / "ledger-miss.jsonl")

        # 借鬧鐘走 _guard_hang:卡住丟的不是 OSError(不會被留痕那支的 except OSError 吃掉),用完還原原本的處理器與執行器剩下的逾時鬧鐘(代碼審 r4 F2)
        ok = None
        with _guard_hang(5) as hung_box:
            ok = m._drift_m1_ledger_miss(h3, "a" * 40, "done")
        hung = bool(hung_box)
    check("③留痕檔是 FIFO:不卡住、拒絕寫", not hung and ok is False,
          f"hung={hung} ok={ok} fifo={_st.S_ISFIFO((h3 / '.cache' / 'lumos' / 'drift-m1' / 'ledger-miss.jsonl').stat().st_mode)}")


# ═══ 舊句檢查 m1 代碼審 r3 折入(家 Systems/存量漂移守衛)═══

def t_drift_m1_review_r3_long_lines_narrowed():
    """代碼審 r3 正確性-F1、外家否決-F1、邊界-F2、資安-F1、正確性-F4、spec 對照-F1:超長行只有「行內以子字串出現任一候選名稱」
    才算判不了(block 擋、warn 印、帳 long_lines);跟消失名稱無關的超長行只計數(帳 long_lines_other)、在結論行下面印位置,不擋;
    時間到等判不了狀態也印超長行計數。

    翻紅釘:無關的超長行也算判不了 → ①紅;不印位置 → ②紅;判不了狀態不印計數 → ④紅。
    """
    print("t_drift_m1_review_r3_long_lines_narrowed")
    root = _nh_repo(cfg={"drift_check": {"old_sentence": "block"}})
    _nh_file(root, "src/a.py", "def old_func_x():\n    pass\n\ndef keep_y_x():\n    pass\n")
    _m1_note(root, "Systems/Table.md", "# T\n" + "| 資料 | 值 |" * 3000)
    _m1_note(root, "Systems/A.md", "# A\n講別的事")
    base = _m1_commit(root, "base")
    _nh_file(root, "src/a.py", "def keep_y_x():\n    pass\n")
    tip = _m1_commit(root, "del")
    tlno = _m1_lno(root, "Systems/Table.md", "| 資料 |")
    rc, out = _m1_run(root, f"{base}..{tip}")
    e = _m1_events(root)[-1]
    check("①前置:有一行超過上限、跟消失的名稱無關", e.get("long_lines_other") == 1 and e.get("candidates") == 1, str(e)[:400])
    check("①無關的超長行不擋、不算判不了:rc 0、帳 passed、long_lines 0", rc == 0 and e["kind"] == "passed" and e["long_lines"] == 0
          and not out.startswith("擋下"), out[-600:])
    check("②結論行下面印出位置(筆記:行號)讓人找得到", f"1 行超過 20000 字沒看(跟這次消失的名稱無關、不影響判定):Systems/Table.md:{tlno}"
          in out, out[-600:])
    _m1_note(root, "Systems/B.md", "# B\n呼叫 `old_func_x` 做事。" + " " * 20000)
    _m1_commit(root, "related long")
    before = _m1_events(root)
    rc, out = _m1_run(root, f"{base}..HEAD")
    # 不取 [-1]:第一次放行記本機帳、這次擋下記版控帳,同一秒寫的兩筆依時間合併後版控帳在前,[-1] 會拿到上一次的放行
    e = _gov_since(_m1_events(root), before)[-1]
    blno = _m1_lno(root, "Systems/B.md", "old_func_x")
    check("③行內有消失的名稱:照判不了擋、帳 long_lines 1、印位置", rc == 1 and e["kind"] == "blocked" and e["long_lines"] == 1
          and e["long_lines_other"] == 1 and f"(行裡有這次消失的名稱、算判不了):Systems/B.md:{blno}" in out, out[-900:])
    res = _m1_res(state="timeout", cand=None, long_lines=1, long_where=["Systems/B.md:3"], long_other=2,
                  long_other_where=["Systems/T.md:9", "Systems/U.md:4"])
    rc, out = _m1_report(res, "warn")
    check("④時間到也印兩種超長行計數與位置", "1 行超過 20000 字沒看(行裡有這次消失的名稱、算判不了):Systems/B.md:3" in out
          and "2 行超過 20000 字沒看(跟這次消失的名稱無關、不影響判定):Systems/T.md:9、Systems/U.md:4" in out, out)


def t_drift_m1_long_line_whole_word():
    """Issues/舊句檢查超長行判準偏寬與留痕殘行 第一條(舊句兩道轉擋代碼審 r1 併修):超長行判「跟消失的名稱有關」改用跟整字規則
    同一個先篩(_drift_m1_line_names),消失的名稱只是那一行較長識別字的一段時算無關、不擋;整字出現照舊算判不了。
    old_sentence 沒寫照總開關、預設 block 之後,這種誤擋不用專案自己設也會發生,所以這次一起修。

    翻紅釘:超長行改回純子字串比 → ①紅。
    """
    print("t_drift_m1_long_line_whole_word")
    root = _nh_repo(cfg={"drift_check": {"old_sentence": "block"}})
    _nh_file(root, "src/a.py", "def get_user():\n    pass\n\ndef keep_y_x():\n    pass\n")
    _m1_note(root, "Systems/Table.md", "# T\n" + "| get_user_id | 值 |" * 1500)
    _m1_note(root, "Systems/A.md", "# A\n講別的事")
    base = _m1_commit(root, "base")
    _nh_file(root, "src/a.py", "def keep_y_x():\n    pass\n")
    tip = _m1_commit(root, "del")
    rc, out = _m1_run(root, f"{base}..{tip}")
    e = _m1_events(root)[-1]
    check("①前置:有一行超過上限、行裡以子字串出現 get_user(只是 get_user_id 的一段)",
          len(("| get_user_id | 值 |" * 1500)) > 20000 and e.get("candidates") == 1, str(e)[:400])
    check("①消失的名稱只是較長識別字的一段:算無關、不擋(rc 0、long_lines 0、long_lines_other 1)",
          rc == 0 and e["kind"] == "passed" and e["long_lines"] == 0 and e["long_lines_other"] == 1, out[-600:])
    _m1_note(root, "Systems/B.md", "# B\n" + "| get_user | 舊的 |" * 1500)
    _m1_commit(root, "whole word long")
    before = _m1_events(root)
    rc, out = _m1_run(root, f"{base}..HEAD")
    e = _gov_since(_m1_events(root), before)[-1]
    check("②對照組:整字出現 get_user 的超長行照判不了擋", rc == 1 and e["kind"] == "blocked" and e["long_lines"] == 1, out[-600:])


def t_drift_m1_review_r3_paste_special_chars():
    """代碼審 r3 外家否決-F2、外家 finder-F2、邊界-F1、正確性-F2:筆記路徑或名稱只要含 Unicode 類別 Cc、Cf、Zl、Zp 的字元或不是 UTF-8,
    就不印照貼指令,改說「路徑含特殊字元,請手動表態」;逐類各一例,一般路徑照印。

    翻紅釘:判準改回只看 _drift_c4_show_name 會不會改路徑 → ①的 Cc、Zl、Zp 紅。
    """
    print("t_drift_m1_review_r3_paste_special_chars")
    m = _load_lumos_inproc()
    cases = {"Cc tab": "Systems/a\tb.md", "Cc 換行": "Systems/a\nb.md", "Cc ESC": "Systems/a\x1bb.md", "Cc U+0085": "Systems/a\x85b.md",
             "Cf 方向覆寫": "Systems/a\u202eb.md", "Cf 零寬": "Systems/a\u200bb.md", "Zl": "Systems/a\u2028b.md",
             "Zp": "Systems/a\u2029b.md", "非 UTF-8": "Systems/a\udcf1b.md"}
    bad = []
    for label, path in cases.items():
        h = m._drift_fix_hint("m1", path, 3, names=["gone_x"])[0]
        if "lumos drift ack" in h or "請手動表態" not in h or "路徑含特殊字元" not in h:
            bad.append((label, h))
    check("①路徑含 Cc/Cf/Zl/Zp 或不是 UTF-8:逐類都不印照貼指令、說請手動表態", not bad, str(bad)[:600])
    h = m._drift_fix_hint("m1", "Systems/A.md", 3, names=["a\u2028b"])[0]
    check("①名稱含特殊字元也一樣", "lumos drift ack" not in h and "請手動表態" in h, h)
    h = m._drift_fix_hint("m1", "Systems/正常 筆記.md", 3, names=["gone_x"])[0]
    check("②一般路徑(含空白、中文)照印照貼指令", "lumos drift ack 'Systems/正常 筆記' 3 --kind m1 --name=gone_x" in h, h)
    root = _nh_repo()
    _nh_file(root, "src/a.py", "def gone_tab_x():\n    pass\n")
    _m1_note(root, "Systems/a\tb.md", "# N\n呼叫 gone_tab_x。")
    base = _m1_commit(root, "base")
    _nh_file(root, "src/a.py", "x = 1\n")
    _m1_commit(root, "del")
    _rc, out = _m1_run(root, f"{base}..HEAD")
    check("③端到端:檔名帶 tab 的筆記不印照貼指令", "gone_tab_x" in out and "--name=gone_tab_x" not in out and "請手動表態" in out,
          out[-600:])


def t_drift_m1_review_r3_terminal_escapes():
    """代碼審 r3 資安-F2、正確性-F3:「剖不動、用文字比對」那行的程式檔路徑、工具出錯那句的例外訊息也走 _drift_c4_show_name。

    翻紅釘:那行改回 _drift_m1_show → ①紅;error 結論改回 _drift_m1_show → ②紅。
    """
    print("t_drift_m1_review_r3_terminal_escapes")
    _rc, out = _m1_report(_m1_res(cand=0, unparsable=["src/\u202eyp.py"], text_defs=["src/z\u200bw.py"]), "warn")
    check("①剖不動、文字比對那行的路徑:方向控制與零寬印成 \\uXXXX", "\u202e" not in out and "\u200b" not in out
          and "src/\\u202eyp.py" in out and "src/z\\u200bw.py" in out, ascii(out))
    _rc, out = _m1_report(_m1_res(state="error", cand=None, error="ValueError: bad \u202epath"), "warn")
    check("②工具出錯那句的例外訊息也換", "\u202e" not in out and "bad \\u202epath" in out, ascii(out))


def t_drift_m1_review_r3_doctor_parent_and_block():
    """代碼審 r3 正確性-F5、外家 finder-F3:old_sentence 寫 block(等於預設)不唸;drift_check 本身型別錯(字串、null、陣列)時
    doctor 也講舊句檢查照預設 block。

    翻紅釘:父層型別錯時不講 → ①紅;block 又唸 → ②紅。
    """
    print("t_drift_m1_review_r3_doctor_parent_and_block")
    import json as _j
    m = _load_lumos_inproc()
    root = _nh_repo()
    (root / ".lumos").mkdir(exist_ok=True)

    def lines(cfg):
        (root / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")
        return m._drift_gate_doctor_lines(root)
    bad = {}
    for label, cfg in (("字串", {"drift_check": "off"}), ("null", {"drift_check": None}), ("陣列", {"drift_check": ["block"]})):
        ls = lines(cfg)
        if not (any("drift_check 不是物件" in x and "存量漂移檢查的設定沒讀懂" in x for x in ls)
                and any(x.startswith("舊句檢查的設定沒讀懂") and "照預設 block" in x for x in ls)):
            bad[label] = ls
    check("①drift_check 型別錯:gate 那句與舊句檢查那句都講", not bad, str(bad)[:600])
    check("②old_sentence=block 不唸(等於預設)", lines({"drift_check": {"old_sentence": "block"}}) == [], "")
    check("③_drift_config 也把舊句檢查那句給推送時印", any("舊句檢查(drift_check.old_sentence)照預設 block" in w
                                                   for w in m._drift_config(b'{"drift_check": "off"}')[1]), "")


def t_drift_m1_review_r3_chmod_unsupported():
    """代碼審 r3 外家 finder-F1、併發回滾-F1:新建私有目錄時收權限的 chmod 在不支援的平台(Windows:開不了目錄、沒有 fchmod)
    丟例外或失敗,不當錯,照舊建得起;用替身讓 _chmod_no_follow 丟 NotImplementedError、OSError、AttributeError 或回 False。

    翻紅釘:收權限失敗當錯 → ①紅。
    """
    print("t_drift_m1_review_r3_chmod_unsupported")
    m = _load_lumos_inproc()
    orig = m._chmod_no_follow
    got = {}

    def raiser(ex):
        def f(*_a, **_k):
            raise ex
        return f
    try:
        for label, fake in (("NotImplementedError", raiser(NotImplementedError("no fchmod"))), ("OSError", raiser(OSError(13, "denied"))),
                            ("AttributeError", raiser(AttributeError("fchmod"))), ("回 False", lambda *_a, **_k: False)):
            m._chmod_no_follow = fake
            h = Path(tempfile.mkdtemp())
            with _M1Home(h):
                ok = m._mkdir_trusted_under_home(".cache", "lumos", "drift-m1")
            got[label] = ok and (h / ".cache" / "lumos" / "drift-m1").is_dir()
    finally:
        m._chmod_no_follow = orig
    check("①chmod 丟例外或失敗:目錄照舊建得起、回 True", all(got.values()), str(got))
    h = Path(tempfile.mkdtemp())
    (h / ".cache").symlink_to(tempfile.mkdtemp())
    with _M1Home(h):
        check("②被換成連結的層照樣擋(檢查在 chmod 之後照做)", m._mkdir_trusted_under_home(".cache", "lumos", "drift-m1") is False, "")


def t_drift_m1_review_r3_ledger_miss_short_write():
    """代碼審 r3 架構對齊-F1:留痕檔追加比照 _ledger_append 驗整行寫完,短寫(磁碟滿)回 False、不當成寫成。

    翻紅釘:不驗 os.write 的回傳長度 → ①紅。
    """
    print("t_drift_m1_review_r3_ledger_miss_short_write")
    import os as _o
    m = _load_lumos_inproc()
    h = Path(tempfile.mkdtemp())
    with _M1Home(h):
        check("①前置:正常時寫得進去", m._drift_m1_ledger_miss(h, "a" * 40, "done") is True, "")
        orig = _o.write
        _o.write = lambda fd, data: orig(fd, data[: max(1, len(data) // 2)])
        try:
            ok = m._drift_m1_ledger_miss(h, "b" * 40, "done")
        finally:
            _o.write = orig
    check("①短寫:回 False", ok is False, str(ok))


# ── 否定現況句提醒(Projects/否定現況句配回頭條件_計劃 [S1] 到 [S10])──
_NEG_S1_CASES = (
    ("getMetrics 尚未實作,是下一個增量", True),
    ("TODO: 補測試", True),
    ("not yet wired", True),
    ("X is not implemented yet", True),
    ("It isn't wired yet.", False),
    ("目前沒有對應的節點管這支檔", True),
    ("目前沒有前端頁面", True),
    ("現在沒有時間戳欄位", True),
    ("目前沒有任何一個節點管理時間", True),
    ("這條目前沒有機械守衛,只能記得:派了評審就不要動圖譜", True),
    ("A 還沒改成新格式", True),
    ("還沒有測試,另外特別注意 X", True),
    ("TODO-list 在右邊", False),
    ("todo: 補", False),
    ("還沒提交的帳本檔會列成一行", False),
    ("消費專案還沒建圖譜時才拿得到卡", False),
    ("「目前沒有/還沒」這種句型", False),
    ("當時還沒有模型段", False),
    ("不准還沒審就推", False),
    ("未來再補", False),
    ("沒有問題", False),
    ("這不會擋", False),
    ("RULE:[retire:改成 block 時撤掉]還沒接線", True),
    ("1. RETIRE-IF:還沒有人用就撤", False),
    ("「還沒」這種句型之外,功能還沒做", True),
)


def _neg_inproc(root, staged=True, diff_range=None, **patch):
    """在同一個行程裡跑 cmd_note_shape(替身要換模組裡的函式,子行程注不進去)→ (rc, 輸出)。"""
    import io, contextlib, os as _o
    m = _load_lumos_inproc()
    saved = {k: getattr(m, k) for k in patch}
    env = _o.environ.pop("LUMOS_SKIP_NOTE_SHAPE", None)
    buf = io.StringIO()
    try:
        for k, v in patch.items():
            setattr(m, k, v)
        with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
            rc = m.cmd_note_shape(repo=str(root), staged=staged, diff_range=diff_range)
    finally:
        for k, v in saved.items():
            setattr(m, k, v)
        if env is not None:
            _o.environ["LUMOS_SKIP_NOTE_SHAPE"] = env
    return rc, buf.getvalue()


def _neg_events(root, kind=None):
    ev = [e for e in _ns_gov(root) if e.get("gate") == "note-shape"]
    return [e for e in ev if kind is None or e.get("kind") == kind]


def _neg_cfg(root, obj=None, raw=None):
    import json as _j
    (root / ".lumos").mkdir(exist_ok=True)
    (root / ".lumos" / "config.json").write_text(raw if raw is not None else _j.dumps(obj), encoding="utf-8")


_NEG_HEAD = "提醒:這次提交新寫了"


# ── 結案時摘要跟正文只改一邊(Projects/結案時摘要跟正文只改一邊_計劃)──

def _c3_issue(root, name, status, summary_lines, body="正文。\n"):
    p = root / "docs" / "kg-knowledge" / "Issues" / f"{name}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    fm = f"---\ntype: issue\nstatus: {status}\nsummary: |-\n" + "".join(f"  {ln}\n" for ln in summary_lines) + "---\n"
    p.write_text(fm + f"# {name}\n\n" + body, encoding="utf-8")
    return p


def t_note_shape_close_summary_untouched():
    """[摘要只改一邊 S1] 一次提交把筆記狀態改成收尾值、摘要逐字沒變 → 提交前的筆記形狀檢查印提醒、列出摘要行(含待定詞的排前面)
    與 lumos summary-line 形狀,rc 不變;摘要有改、狀態沒改成收尾值、新建的筆記 → 不印。
    翻紅釘:不比摘要 → ③紅;新建的也提醒 → ⑤紅;含待定詞不排前面 → ②紅。"""
    print("t_note_shape_close_summary_untouched")
    root = _ns_repo()
    lines = ["KEY:2026-09-25 圖譜健檢發現", "DECISION:尚未裁定要補做還是撤掉"]
    _c3_issue(root, "Receipt", "open", lines)
    _c3_issue(root, "Other", "open", ["KEY:別的事"])
    _nh_commit(root, "issues")
    rc0, _out0 = _ns(root)
    _c3_issue(root, "Receipt", "resolved", lines, body="> 已結案:撤掉。\n\n正文。\n")
    _ns_stage(root)
    rc, out = _ns(root)
    check("①狀態改成收尾值、摘要沒動 → 印提醒、rc 不變", rc == rc0 == 0 and "摘要沒跟著改" in out and "Issues/Receipt" in out
          and "lumos summary-line" in out, out[-1500:])
    seg = out[out.find("摘要沒跟著改"):]
    check("②含待定詞的那行排在前面", "尚未裁定" in seg and seg.find("尚未裁定") < seg.find("圖譜健檢發現"), seg[:600])
    _ns_reset(root)
    _c3_issue(root, "Receipt", "resolved", ["KEY:2026-09-25 圖譜健檢發現", "DECISION:2026-10-03 裁定撤掉"])
    _ns_stage(root)
    rc, out = _ns(root)
    check("③摘要也改了 → 不印", rc == 0 and "摘要沒跟著改" not in out, out[-800:])
    _ns_reset(root)
    _c3_issue(root, "Other", "doing", ["KEY:別的事"], body="改正文。\n")
    _ns_stage(root)
    rc, out = _ns(root)
    check("④狀態沒改成收尾值 → 不印", rc == 0 and "摘要沒跟著改" not in out, out[-800:])
    _ns_reset(root)
    _c3_issue(root, "Fresh", "resolved", ["DECISION:尚未裁定"])
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑤新建的筆記 → 不印", rc == 0 and "摘要沒跟著改" not in out, out[-800:])
    _ns_reset(root)
    p = _c3_issue(root, "Other", "open", ["KEY:別的事"])
    p.write_text(p.read_text(encoding="utf-8").replace("status: open", 'status: "resolved"'), encoding="utf-8")
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑥狀態值帶引號也認得是收尾值", "摘要沒跟著改" in out and "Issues/Other" in out, out[-800:])
    _ns_reset(root)
    _nh_git(root, "mv", "docs/kg-knowledge/Issues/Other.md", "docs/kg-knowledge/Issues/Other2.md")
    p = root / "docs" / "kg-knowledge" / "Issues" / "Other2.md"
    p.write_text(p.read_text(encoding="utf-8").replace("status: open", "status: resolved"), encoding="utf-8")
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑦改名同時結案 → 照樣提醒", "摘要沒跟著改" in out and "Issues/Other2" in out, out[-800:])
    gov = [e for e in _ns_gov(root) if e.get("kind") == "hinted" and (e.get("extra") or e).get("check") == "close-summary"]
    check("⑧記一筆 note-shape hinted(check=close-summary)", bool(gov), str(_ns_gov(root)[-3:])[:600])
    _ns_reset(root)
    cfgp = root / ".lumos" / "config.json"
    import json as _j
    cfg = _j.loads(cfgp.read_text(encoding="utf-8")) if cfgp.exists() else {}
    cfg.setdefault("note_shape", {})["close_summary"] = "off"
    cfgp.parent.mkdir(exist_ok=True)
    cfgp.write_text(_j.dumps(cfg), encoding="utf-8")
    _c3_issue(root, "Other", "resolved", ["KEY:別的事"])
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑨note_shape.close_summary=off → 不印", "摘要沒跟著改" not in out, out[-800:])
    m = _load_lumos_inproc()
    dl = m._note_shape_doctor_lines(root, root / "docs" / "kg-knowledge")
    check("⑩開關關掉 → doctor 那一行講", any("close_summary=off" in x for x in dl), str(dl)[:600])
    _ns_reset(root)
    cfg["note_shape"]["close_summary"] = "OFF"
    cfgp.parent.mkdir(exist_ok=True)
    cfgp.write_text(_j.dumps(cfg), encoding="utf-8")
    _nh_commit(root, "bad cfg")
    _c3_issue(root, "Other", "resolved", ["KEY:別的事"])
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑪開關值寫錯 → 照 warn 提醒、並講一句看不懂", "摘要沒跟著改" in out and "close_summary" in out and "看不懂" in out,
          out[-1000:])
    _ns_reset(root)
    one = root / "docs" / "kg-knowledge" / "Issues" / "One.md"
    one.write_text("---\ntype: issue\nstatus: open\nsummary: KEY:尚未裁定\n---\n# One\n", encoding="utf-8")
    _nh_commit(root, "one")
    one.write_text(one.read_text(encoding="utf-8").replace("status: open", "status: resolved"), encoding="utf-8")
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑫單行摘要的筆記結案、摘要沒動 → 照樣提醒(跟 c7 同一套摘要切法)", "Issues/One" in out and "摘要沒跟著改" in out, out[-800:])
    print("  ✓ t_note_shape_close_summary_untouched")


def t_drift_c7_settled_summary_pending():
    """[摘要只改一邊 S2] 已收尾的筆記摘要有一行含待定詞 → 存量漂移列一筆 c7(那一行、修法指 lumos summary-line);
    有已裁定括號、待定詞只在雙括號連結裡、或筆記沒收尾 → 不列。
    翻紅釘:不看狀態 → ④紅;不遮已裁定括號 → ②紅;不遮連結 → ③紅。"""
    print("t_drift_c7_settled_summary_pending")
    m = _load_lumos_inproc()
    root = _ns_repo()
    _c3_issue(root, "Closed", "resolved", ["KEY:發現經過", "DECISION:尚未裁定要補做還是撤掉"])
    _c3_issue(root, "Settled", "resolved", ["DECISION:原本尚未裁定(已裁定:2026-10-03 撤掉)"])
    _c3_issue(root, "Linked", "resolved", ["KEY:見 [[Issues/某篇還沒做]]"])
    _c3_issue(root, "Open", "open", ["DECISION:尚未裁定"])
    env = m.Env(root / "docs" / "kg-knowledge")
    c7 = [f for f in m._drift_state_findings(env) if f["kind"] == "c7"]
    paths = {f["path"] for f in c7}
    hit = [f for f in c7 if f["path"] == "Issues/Closed.md"]
    check("①已收尾、摘要那行含待定詞 → 列一筆 c7(那一行)", len(hit) == 1 and "尚未裁定" in hit[0]["text"]
          and "summary-line" in m._drift_fix_hint("c7", hit[0]["path"], hit[0]["line"])[0], str(c7))
    check("②有已裁定括號 → 不列", "Issues/Settled.md" not in paths, str(c7))
    check("③待定詞只在雙括號連結裡 → 不列", "Issues/Linked.md" not in paths, str(c7))
    check("④沒收尾 → 不列", "Issues/Open.md" not in paths, str(c7))
    check("⑤種類表有 c7 的名字", "c7" in m._DRIFT_KINDS and "c7" in m._DRIFT_KIND_NAMES, "")
    _c3_issue(root, "Why", "resolved", ["WHY:當時還沒做所以先放著 [出處:x] [因:y]", "PITFALL:尚未裁定前會誤判 [出處:x] [根因:y] [test:t_x]"])
    env = m.Env(root / "docs" / "kg-knowledge")
    c7b = [f for f in m._drift_state_findings(env) if f["kind"] == "c7" and f["path"] == "Issues/Why.md"]
    check("⑥WHY、PITFALL 行是決策與事故紀錄,不列", not c7b, str(c7b))
    r = run(root / "docs" / "kg-knowledge", "drift", "fix", "Issues/Closed", "2", "--kind", "c7")
    check("⑦drift fix --kind c7 → 指向 lumos summary-line", r.returncode != 0 and "summary-line" in r.stdout + r.stderr,
          r.stdout + r.stderr)
    print("  ✓ t_drift_c7_settled_summary_pending")


def t_note_shape_negation_detect():
    """[S1] 一行新寫的正文有窄表字眼時,_ns_negation_hits 照〈做法〉1 第 2 到 6 點判算不算(計劃列的例句逐句)。

    翻紅釘:拿掉固定組合遮罩 → ⑤「目前沒有問題」「目前無法重現」紅;「時/前」改看視窗尾端 → ②「目前沒有任何一個節點管理時間」紅;
    不遮行內欄位 → ②RULE:[retire:改成…] 那句、⑤[retire:還沒想好] 紅。
    """
    print("t_note_shape_negation_detect")
    m = _load_lumos_inproc()
    check("①前置:正式判定函式在", callable(getattr(m, "_ns_negation_hits", None)), "")
    if not callable(getattr(m, "_ns_negation_hits", None)):
        return
    bad = [(s, w) for s, w in _NEG_S1_CASES if bool(m._ns_negation_hits(s)[1]) != w]
    check("②計劃 S1 例句逐句判對", not bad, str(bad))
    s = "「還沒」這種句型之外,功能還沒做"
    vis, hits = m._ns_negation_hits(s)
    check("③引號裡的不算,回的位置是後面那個「還沒」", [p for _t, p in hits] == [vis.rindex("還沒")], str(hits))
    vis, hits = m._ns_negation_hits("  前面 `code 還沒` 後面功能還沒做")
    more = (("目前沒有問題", False), ("目前無法重現", False), ("RULE:[since:2026-09-28][retire:還沒想好]照留", False))
    bad = [(s, w) for s, w in more if bool(m._ns_negation_hits(s)[1]) != w]
    check("⑤固定組合遮掉重疊的窄表字眼、行內欄位裡的字不算", not bad, str(bad))
    check("④位置落在剝掉行內程式碼、去頭尾空白後的可見文字", vis == "前面  後面功能還沒做" and vis[hits[0][1]:].startswith("還沒"),
          repr((vis, hits)))


def t_note_shape_negation_scope():
    """[S2] REVISIT 行(三種)、RETIRE-IF、三種工具樣板、圍欄、行內程式碼、decisions、開頭欄位其他欄不列;
    舊行不列、摘要新行照列、行中夾 REVISIT: 照列;形狀判成 table/heading/prose。

    翻紅釘:_ns_negation_hints 不濾區塊 → ②紅(decisions、其他欄被列);不濾圍欄 → ②紅;REVISIT 只排 cond/date → ②紅(壞格式被列)。
    """
    print("t_note_shape_negation_scope")
    m = _load_lumos_inproc()
    text = "\n".join([
        "---", "type: system", "summary: |-", "  KEY:摘要裡還沒接線", "decisions:", "  - id: D1",
        "    context: 決策裡還沒做", "other_field: 其他欄還沒做", "---", "# A",
        "REVISIT:2026-12-31 日期式還沒做",
        "REVISIT:[when-file:x.py][by:2026-12-31] 條件式還沒做",
        "REVISIT:壞的格式還沒做",
        "RETIRE-IF: 還沒有人用就撤",
        "- TEST:還沒有測試在守這條 樣板一",
        "- [S1]預告這條合約但還沒做:樣板二",
        "為什麼還不做:樣板三還沒排",
        "```", "圍欄裡還沒做", "```",
        "行內 `還沒做` 的程式碼",
        "中間夾著 REVISIT: 功能還沒做",
        "| 前端 | 還沒做 |",
        "## 前端頁面還沒做",
        "正文功能還沒做",
    ])
    regs = m._notelines_regions(text)
    rows = [(i, ln, regs[i - 1]) for i, ln in enumerate(text.split("\n"), 1) if ln.strip()]
    check("①前置:區塊判得出 summary、decisions、other", {"summary", "decisions", "other"} <= set(regs), str(regs[:9]))
    got = {(n, sh) for _p, n, _f, sh in m._ns_negation_hints("x.md", text, rows)}
    want = {(4, "prose"), (22, "prose"), (23, "table"), (24, "heading"), (25, "prose")}
    check("②只列摘要、行中夾 REVISIT、表格、標題、正文;形狀對", got == want, str(sorted(got)))
    root = _ns_repo()
    _ns_note(root, body="舊行功能還沒做")
    _nh_commit(root, "old")
    _ns_note(root, body="舊行功能還沒做\n新行功能還沒做", summary="KEY:x\nKEY:摘要功能還沒接線")
    _ns_stage(root)
    rc, out = _ns(root)
    check("③提交前:新行與摘要新行照列、rc0", rc == 0 and "新行功能還沒做" in out and "摘要功能還沒接線" in out, out[-800:])
    check("④同一篇沒改到的舊行不列", "舊行功能還沒做" not in out, out[-800:])


def t_note_shape_negation_pairing():
    """[S3] 照建議改法把那一句搬成獨立一行回頭條件後不再提醒;否定句照留、旁邊另一行條件式照樣提醒。

    翻紅釘:改成「前後 3 行內有條件式就算配了」→ ⑥紅;REVISIT 行本身不排除 → ②④⑤紅。
    """
    print("t_note_shape_negation_pairing")
    root = _ns_repo()
    cases = [
        ("①正文多句長段:提醒", "A 做完了;前端頁面還沒做,下一個增量補。", "KEY:x", True),
        ("②搬成條件式獨立一行:兩行都不提醒",
         "A 做完了。\nREVISIT:[when-file:web/x.tsx][by:2026-12-31] 前端頁面還沒做", "KEY:x", False),
        ("③摘要 RULE 行:提醒", "", "RULE:[since:2026-09-28][retire:x]還沒接線,沒寫設定時預設 warn", True),
        ("④RULE 留前綴、搬出一行 when-status:都不提醒", "",
         "RULE:[since:2026-09-28][retire:x]沒寫設定時預設 warn\n"
         "REVISIT:[when-status:Projects/a_計劃=done|superseded][by:2026-12-31] 還沒接線", False),
        ("⑤整行改成日期式:不提醒", "REVISIT:2026-12-31 前端頁面還沒做", "KEY:x", False),
        ("⑥否定句照留、下一行另有條件式:照樣提醒",
         "前端頁面還沒做\nREVISIT:[when-file:web/x.tsx][by:2026-12-31] 做了改寫上一行", "KEY:x", True),
    ]
    for label, body, summ, want in cases:
        _ns_note(root, body=body, summary=summ)
        _ns_stage(root)
        rc, out = _ns(root)
        check(f"{label}(rc0、沒有別的違規)", rc == 0 and ("程式碼推得出來的形狀" not in out), out[-600:])
        check(f"{label}", (_NEG_HEAD in out) == want, out[-600:])
        _ns_reset(root)


def t_note_shape_negation_never_blocks():
    """[S4] 只提醒:不進違規、不改 rc、只記 hinted;--diff 與 doctor 不算;off 不呼叫;設定壞照 warn;四種替身都不拖垮閘。

    翻紅釘:只有提醒時不印(早退照舊)→ ①⑥⑦⑧等 11 項紅;只有提醒時走 warned → ①紅;設定的提醒每次都印(不看 seen)→ ⑬紅;
    拿掉 _ns_negation_prepare 或 _ns_negation_collect 的例外防護 → ⑩或⑨的替身直接炸出測試。
    """
    print("t_note_shape_negation_never_blocks")
    m = _load_lumos_inproc()
    for gate in ("block", "warn"):
        root = _ns_repo(cfg={"note_shape": {"gate": gate}})
        _ns_note(root, body="前端頁面還沒做")
        _ns_stage(root)
        rc, out = _ns(root)
        ev = _neg_events(root)
        check(f"①gate={gate}:只有提醒 → 印、rc0、只記一筆 hinted",
              rc == 0 and _NEG_HEAD in out and [e["kind"] for e in ev] == ["hinted"], out[-500:] + str(ev))
    # ②同時有一條行號引用:rc1、順序、blocked 條數不含提醒
    root = _ns_repo()
    _ns_note(root, body="新寫 `src/a.py:5`\n前端頁面還沒做")
    _ns_stage(root)
    rc, out = _ns(root)
    ev = _neg_events(root)
    idx = [out.find(x) for x in ("擋下", "內容還在工作目錄", _NEG_HEAD)]
    check("②有違規:rc1;違規段 → 尾句 → 提醒段", rc == 1 and -1 not in idx and idx == sorted(idx), str(idx) + out[-800:])
    check("②帳:blocked 在 hinted 前,blocked 條數不含提醒", [e["kind"] for e in ev] == ["blocked", "hinted"]
          and "新違規 1 條" in ev[0]["note"], str(ev))
    # ③--diff 與事後掃描不算、不印、不記
    root = _ns_repo()
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _ns_note(root, body="前端頁面還沒做")
    _nh_commit(root, "neg")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    calls = []
    orig_hints = m._ns_negation_hints

    def _count(*a, **k):
        calls.append(1)
        return orig_hints(*a, **k)
    rc, out = _neg_inproc(root, staged=False, diff_range=f"{base}..{tip}", _ns_negation_hints=_count)
    check("③--diff:不呼叫、不印、不記", rc == 0 and not calls and _NEG_HEAD not in out and not _neg_events(root, "hinted"),
          out[-400:])
    res = m._note_shape_eval(root, False, base, tip, "docs/kg-knowledge")
    check("③不傳 hints 時回傳照舊兩個值", isinstance(res, tuple) and len(res) == 2, str(res))
    # ④negation=off:不呼叫、不印、不記
    root = _ns_repo(cfg={"note_shape": {"negation": "off"}})
    _ns_note(root, body="前端頁面還沒做")
    _ns_stage(root)
    calls.clear()
    rc, out = _neg_inproc(root, _ns_negation_hints=_count)
    check("④negation=off:_ns_negation_hints 不被呼叫、不印不記", rc == 0 and not calls and _NEG_HEAD not in out
          and not _neg_events(root, "hinted"), out[-400:])
    # ⑤gate=off:整道不跑
    root = _ns_repo(cfg={"note_shape": {"gate": "off"}})
    _ns_note(root, body="前端頁面還沒做")
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑤gate=off:整道不跑", rc == 0 and _NEG_HEAD not in out and "gate=off" in out, out[-400:])
    # ⑥到⑧設定值
    for label, cfg, raw, warn_txt in (
            ("⑥null 照 warn、不另印", {"note_shape": {"negation": None}}, None, None),
            ("⑦block 看不懂", {"note_shape": {"negation": "block"}}, None, "看不懂"),
            ("⑦false 看不懂", {"note_shape": {"negation": False}}, None, "看不懂"),
            ("⑦\"OFF\" 看不懂", {"note_shape": {"negation": "OFF"}}, None, "看不懂"),
            ("⑧壞 JSON 照預設 warn", None, "{壞掉", "否定現況句提醒照預設 warn")):
        root = _ns_repo()
        _neg_cfg(root, cfg, raw)
        _ns_note(root, body="前端頁面還沒做")
        _ns_stage(root)
        rc, out = _ns(root)
        ok = _NEG_HEAD in out and (warn_txt in out if warn_txt else ("看不懂" not in out and "照預設 warn" not in out))
        check(f"{label}(照樣提醒)", ok and rc in (0, 1), out[-600:])
    # ⑬設定寫錯的提醒只在這次提交有要判的新筆記行時印(代碼審 r1 正確性席 F3)
    root = _ns_repo(cfg={"note_shape": {"negation": "OFF"}})
    _nh_file(root, "src/a.py", "x1 = 2\n")
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑬只改程式檔:不印看不懂", rc == 0 and "看不懂" not in out and _NEG_HEAD not in out, out[-400:])
    _ns_reset(root)
    _ns_note(root, extra="valid_under: 前提改了")
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑬只改開頭欄位其他欄:不印看不懂", rc == 0 and "看不懂" not in out, out[-400:])
    _ns_reset(root)
    _ns_note(root, body="乾淨的一行")
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑬改到正文(沒有提醒):照印看不懂", rc == 0 and "看不懂" in out and _NEG_HEAD not in out, out[-400:])
    # ⑨到⑪三個替身丟例外:印「沒跑完」、不印提醒、不記 hinted、rc 跟沒有提醒時一樣
    def _boom(*a, **k):
        raise RuntimeError("boom")
    for label, name in (("⑨判定", "_ns_negation_hints"), ("⑩讀設定", "_note_shape_negation_config"),
                        ("⑪組字樣", "_ns_negation_format")):
        for with_viol, want_rc in ((False, 0), (True, 1)):
            root = _ns_repo()
            _ns_note(root, body=("新寫 `src/a.py:5`\n" if with_viol else "") + "前端頁面還沒做")
            _ns_stage(root)
            rc, out = _neg_inproc(root, **{name: _boom})
            check(f"{label}丟例外({'有' if with_viol else '沒有'}違規):只印沒跑完、rc{want_rc}、不記 hinted",
                  rc == want_rc and "否定現況句提醒這次沒跑完(RuntimeError)" in out and _NEG_HEAD not in out
                  and not _neg_events(root, "hinted"), out[-500:])
    # ⑫寫帳失敗:印 telemetry-write-failed、rc 不變
    root = _ns_repo()
    _ns_note(root, body="前端頁面還沒做")
    _ns_stage(root)
    rc, out = _neg_inproc(root, _gate_event=lambda *a, **k: False)
    check("⑫_gate_event 回 False:印 telemetry-write-failed、rc0", rc == 0 and "telemetry-write-failed" in out
          and _NEG_HEAD in out, out[-500:])


def t_note_shape_negation_output():
    """[S5] 12 行提醒全部印、按路徑行號排序、repo 相對完整路徑、長行片段兩端加「…」、行內程式碼剝掉、
    表格加「(表格)」、有表格才印表格那一行、最後一行講這次之後不再提醒;不印「另有」。

    翻紅釘:印出設上限 10 → ①紅;片段兩端不加… → ③紅;片段取原行 → ④紅;表格那行每次都印 → ⑦紅。
    """
    print("t_note_shape_negation_output")
    m = _load_lumos_inproc()
    root = _ns_repo()
    long_line = "甲" * 80 + "還沒做" + "乙" * 40
    code_line = "前面 `code 還沒` 後面功能還沒做"
    b_lines = ["| 前端 | 還沒做 |", long_line, code_line] + [f"第{i}項功能還沒做" for i in range(4)]
    _nh_node(root, "B", body="\n".join(b_lines))
    _ns_note(root, body="\n".join(f"A 的第{i}項還沒做" for i in range(5)))
    _ns_stage(root)
    rc, out = _ns(root)
    rows = [ln for ln in out.split("\n") if ln.startswith("  docs/")]
    check("①前置與全部印:rc0、12 行", rc == 0 and len(rows) == 12, out[-1500:])
    keys = [(r.split(":", 1)[0].strip(), int(r.split(":", 2)[1].split()[0])) for r in rows]
    check("②按路徑、行號排序,路徑是 repo 相對完整路徑", keys == sorted(keys)
          and all(k[0].startswith("docs/kg-knowledge/Systems/") for k in keys), str(keys))
    want_long = "…" + long_line[60:120] + "…"
    check("③長行:否定字眼前 20 字起取 60 字、兩端加…", any(r.endswith("  " + want_long) for r in rows), "\n".join(rows))
    check("④行內程式碼:片段取自剝掉之後的可見文字", any(r.endswith("  前面  後面功能還沒做") for r in rows), "\n".join(rows))
    check("⑤表格列句尾加(表格)", any(r.endswith("  | 前端 | 還沒做 |(表格)") for r in rows), "\n".join(rows))
    check("⑥有表格才印表格那一行、最後一行講不再提醒、不印另有", "表格的格子與標題不能寫成回頭條件" in out
          and "這次提交之後這幾行不會再提醒" in out.strip().split("\n")[-1] and "另有" not in out, out[-800:])
    one = m._ns_negation_format([("docs/x.md", 3, "功能還沒做", "prose")], "warn")
    check("⑦只有 1 行正文提醒:不印表格那一行", "表格的格子" not in one and "1 行" in one
          and "(note_shape.negation=warn,不擋)" in one, one)


def t_note_shape_negation_doctor_line():
    """[S6] note_shape.negation=off 時 doctor 印一行(ci 也印);值看不懂時印看不懂;warn 或沒寫不印。

    翻紅釘:那行只在 ci=False 時印(放到 if ci: return 之後)→ ②③紅;doctor 改回比對提醒字樣「看不懂」→ ⓪紅。
    """
    print("t_note_shape_negation_doctor_line")
    m = _load_lumos_inproc()
    off_line = "這個專案把否定現況句提醒關掉了(note_shape.negation=off)"
    # 代碼審 r1 架構對齊席 F1:doctor 看結構化欄位,不比對提醒字樣——把字樣換掉也照唸
    orig = m._note_shape_negation_parse
    m._note_shape_negation_parse = lambda text: {"mode": "warn", "warns": ["無法辨識 X"], "bad_value": True}
    try:
        got = m._ns_negation_doctor_lines(b"{}")
    finally:
        m._note_shape_negation_parse = orig
    check("⓪值不合法看旗標、不看字樣", len(got) == 1 and "無法辨識 X" in got[0], str(got))
    for label, cfg, ci, want in (("①off", {"note_shape": {"negation": "off"}}, False, off_line),
                                 ("②off、ci=True", {"note_shape": {"negation": "off"}}, True, off_line),
                                 ("③\"OFF\" 看不懂", {"note_shape": {"negation": "OFF"}}, True, "看不懂"),
                                 ("④warn 不印", {"note_shape": {"negation": "warn"}}, True, None),
                                 ("⑤沒寫不印", {"note_shape": {"gate": "block"}}, True, None)):
        root = _ns_repo(cfg=cfg)
        lines = m._note_shape_doctor_lines(root, root / "docs" / "kg-knowledge", ci=ci)
        txt = "\n".join(lines)
        ok = (want in txt) if want else ("negation" not in txt)
        check(label, ok, txt)


def t_graph_discipline_negation_revisit():
    """[S7] 紀律範本鐵則 4 是計劃〈做法〉6 那一條(全形標點照範本慣例,比對時把全形標點換成半形)、LUMOS_VERSION 已 bump。
    範本會 vendor 進消費專案,這支在消費端照跑;讀 skill 與本 repo 注入區塊的斷言在 t_graph_discipline_negation_revisit_source。

    翻紅釘:範本改回原文 → ①②紅;版本沒 bump → ③紅。
    """
    print("t_graph_discipline_negation_revisit")
    m = _load_lumos_inproc()
    root = _repo_root_for_discipline()
    tpl = (root / "scripts" / "templates" / "graph-discipline.md").read_text(encoding="utf-8")
    want = ("4. **承認風險要附回頭看的條件**:寫「沒機械守衛 / 只提醒不擋 / 單次量測 / 還沒有 X」這種會過期的話,把那一句本身搬成"
            "獨立一行回頭條件、原行刪掉那一句;寫不出來就是該處理不該承認。帶日期的寫 `REVISIT:YYYY-MM-DD 一句要做什麼`"
            "(doctor 到期會唸),綁事件的寫 `REVISIT:[when-file:路徑][by:YYYY-MM-DD] 一句要做什麼`(事件發生那次推送會被點名、"
            "預設擋下;寫法見 lumos-project-notes skill)——純散文的回頭條件沒人會回頭。")
    half = str.maketrans({"：": ":", "，": ",", "；": ";", "（": "(", "）": ")"})
    rule4 = [ln for ln in tpl.split("\n") if ln.startswith("4. **承認風險")]
    check("①前置:範本裡恰好一條鐵則 4", len(rule4) == 1, str(rule4))
    check("②鐵則 4 逐字(標點全半形不計)、不含緊鄰原句", bool(rule4) and rule4[0].translate(half) == want
          and "緊鄰原句" not in tpl, rule4[0] if rule4 else "")
    old = subprocess.run(["git", "-C", str(root), "show", "e6213559:scripts/lumos"], capture_output=True, text=True)
    if old.returncode == 0:
        import re as _re
        ov = _re.search(r'^LUMOS_VERSION = "([^"]+)"', old.stdout, _re.M)
        check("③LUMOS_VERSION 跟改之前不同", ov is not None and ov.group(1) != m.LUMOS_VERSION, m.LUMOS_VERSION)
    else:
        check("③LUMOS_VERSION 跟改之前不同(拿不到改之前那版,只釘不是 v1.0)", m.LUMOS_VERSION != "v1.0", m.LUMOS_VERSION)


def t_graph_discipline_negation_revisit_source():
    """[S7] 來源 repo 專用:本 repo 的 CLAUDE.md 與 AGENTS.md 注入區塊跟範本一致;skill 主檔與寫回圖譜那頁照改。
    skills/ 不會 vendor 進消費專案,消費端的 CLAUDE.md 注入的是它自己的 slug——所以掛 _need_src(代碼審 r1 外家否決席 F1)。

    翻紅釘:不重注入 → ①紅;skill 改回舊寫法 → ②③紅;拿掉 _need_src → t_negation_hint_consumer_sim 紅。
    """
    print("t_graph_discipline_negation_revisit_source")
    _need_src("skills/lumos-project-notes/SKILL.md", "skills/lumos-project-notes/commands/03-寫回圖譜.md",
              "docs/lumos-toolchain-knowledge")
    m = _load_lumos_inproc()
    root = _repo_root_for_discipline()
    body = m._expected_claude_body(root, "lumos-toolchain")
    for t in ("CLAUDE.md", "AGENTS.md"):
        st, span = m._extract_claude_block_span((root / t).read_text(encoding="utf-8"))
        check(f"①{t} 注入區塊跟範本一致", st == "found" and span.body == body, st)
    sk = (root / "skills" / "lumos-project-notes" / "SKILL.md").read_text(encoding="utf-8")
    check("②skill 主檔:不含緊鄰原句、含新寫法", "緊鄰原句" not in sk and "把那一句本身搬成獨立一行回頭條件" in sk, "")
    wb = (root / "skills" / "lumos-project-notes" / "commands" / "03-寫回圖譜.md").read_text(encoding="utf-8")
    check("③寫回圖譜那頁:兩句都在", "把會過期的那一句本身搬成獨立一行回頭條件" in wb and "when-symbol 只認 Python 定義" in wb, "")


_NEG_MEASURE_REL = "governance/eval/negation-revisit/neg_revisit_measure.py"


def t_note_shape_negation_lexicon_pinned():
    """[S9] 正式工具的字眼表逐字釘;量測程式在 repo 裡時,兩邊常數逐一相同、同一批例句判定逐句相同;消費端沒有就跳過比對。

    翻紅釘:正式工具的窄表少一個字 → ①②紅;規則字眼加回「別」→ ①②紅;判定跟量測程式分岔 → ③紅:修飾語視窗 9 字改 8 字
    (「功能還沒做完整支援新版本的」)、規則字眼只看否定字眼前面(「還沒審不准推」)、拿掉「還沒」接「有」算講有沒有
    (「還沒有對應的節點管這支檔」)、拿掉遇到停止字元就停(「功能還沒做 的部分另談」)、拿掉「的時候」(「目前沒有的時候先跳過」)。
    """
    print("t_note_shape_negation_lexicon_pinned")
    m = _load_lumos_inproc()
    want = {
        "_NS_NEG_NARROW_ZH": ("還沒", "尚未", "仍未", "尚無", "暫無", "待補", "目前沒有", "現在沒有", "目前無", "目前還不",
                              "現在還不", "未實作", "未上線", "未接", "未做", "未支援", "未完成", "未定義", "未補"),
        "_NS_NEG_NARROW_EN_CS": ("TODO", "TBD", "Todo"),
        "_NS_NEG_NARROW_EN_CI": ("not yet", "yet to"),
        "_NS_NEG_NOT_LACK": ("未來", "有沒有", "未必", "無論", "無法", "並無", "沒問題", "沒有問題", "無誤", "無關", "無妨",
                             "毫無", "無效", "無窮", "未知", "未曾", "未經", "no-verify", "no longer"),
        "_NS_NEG_HIST": ("當時", "原本", "原先", "曾", "之前", "以前", "那時", "起初", "後來", "已補", "已修", "修掉",
                         "改成", "改為", "已經有", "現在有了", "已上線", "已做完"),
        "_NS_NEG_RULE": ("不准", "不要", "禁止", "不得", "勿", "一律不", "不應"),
        "_NS_NEG_EXIST": ("目前沒有", "現在沒有", "尚無", "暫無", "目前無"),
        "_NS_NEG_FIELD_KEYS": ("since", "retire", "until", "confirmed", "status", "applies", "test", "audit", "kill",
                               "rollback", "guard", "src", "git", "manual", "by", "來源"),
    }
    sizes = {"_NS_NEG_NARROW_ZH": 19, "_NS_NEG_NARROW_EN_CS": 3, "_NS_NEG_NARROW_EN_CI": 2, "_NS_NEG_NOT_LACK": 19,
             "_NS_NEG_HIST": 18, "_NS_NEG_RULE": 7, "_NS_NEG_EXIST": 5}
    bad = [k for k, v in want.items() if getattr(m, k, None) != v]
    check("①正式工具字眼表逐字(含個數)", not bad and all(len(set(want[k])) == n for k, n in sizes.items()), str(bad))
    check("①行內欄位含 when-[a-z]+", "|when-[a-z]+):" in m._NS_NEG_FIELD_RE.pattern, m._NS_NEG_FIELD_RE.pattern)
    mp = Path(GRAPHCTL).resolve().parent.parent / _NEG_MEASURE_REL
    if not mp.is_file():
        check("②③量測程式不在(消費端):跳過比對", True, "")
        return
    import importlib.machinery, importlib.util
    loader = importlib.machinery.SourceFileLoader("_neg_measure_ref", str(mp))
    spec = importlib.util.spec_from_loader("_neg_measure_ref", loader)
    ref = importlib.util.module_from_spec(spec)
    loader.exec_module(ref)
    pairs = [("NARROW_ZH", "_NS_NEG_NARROW_ZH"), ("NARROW_V3_EN_CS", "_NS_NEG_NARROW_EN_CS"),
             ("NARROW_V3_EN_CI", "_NS_NEG_NARROW_EN_CI"), ("NOT_LACK", "_NS_NEG_NOT_LACK"), ("HIST_MARK", "_NS_NEG_HIST"),
             ("RULE_MARK_V3", "_NS_NEG_RULE"), ("EXIST_TOKENS", "_NS_NEG_EXIST"), ("TEMPLATE_V3", "_NS_NEG_TEMPLATES"),
             ("QUOTE_PAIRS", "_NS_NEG_QUOTES"), ("MOD_BREAK", "_NS_NEG_MOD_BREAK"), ("MOD_STOP", "_NS_NEG_MOD_STOP"),
             ("CLOSE_V4", "_NS_NEG_CLOSE"), ("MODAL_V4", "_NS_NEG_MODAL"), ("COND_OPEN_V4", "_NS_NEG_COND_OPEN"),
             ("COND_STOP_V4", "_TRIGGER_STOPWORDS"), ("NOT_CLAUSE_V4", "_NS_NEG_NOT_CLAUSE"), ("COND_PAIRED_V4", "_NS_NEG_COND_PAIRED")]
    rx = [("FIELD_RX", "_NS_NEG_FIELD_RE"), ("RX_NARROW_V3", "_NS_NEG_NARROW_RE"), ("SEG_CUT_V3", "_NS_NEG_SEG_CUT_RE"),
          ("RX_HIST_V3", "_NS_NEG_HIST_RE"), ("RX_RULE_V3", "_NS_NEG_RULE_RE"), ("RX_NOTLACK", "_NS_NEG_NOTLACK_RE"),
          ("SENT_END_V4", "_NS_NEG_SENT_END_RE")]
    diff = [a for a, b in pairs if getattr(ref, a) != getattr(m, b)]
    diff += [a for a, b in rx if (getattr(ref, a).pattern, getattr(ref, a).flags) != (getattr(m, b).pattern, getattr(m, b).flags)]
    check("②量測程式在:兩邊常數與正則逐一相同", not diff, str(diff))

    def _ref(line):
        probe = m._strip_inline_markup(line)[0]
        if not probe.strip() or m._revisit_split(probe)[0] is not None or ref.excluded_v3(probe, "body"):
            return []
        c = ref.classify_v4(probe)      # 正式工具照第四版(Projects/筆記指令健檢與規格閘小修_計劃〈做法〉4)
        return c["kept"] if c else []
    extra = ("尚未實作的部分是 X", "使用者未接受條款", "資料庫還沒升級→結束代碼 3", "還沒量", "設計還沒做。當時還沒有模型段",
             "★還沒查根因★——找的時候", "- 為什麼還不做:還沒排", "REVISIT:壞的還沒做", "TBD", "Todo 清單", "yet to land",
             "no tests yet", "\"還沒\" 在引號裡", "『尚未』與功能尚未接", "之前還沒有,現在還沒有", "暫無的欄位",
             "前端還沒做前就", "not   yet", "`還沒` 只在程式碼裡", "功能 TODO_x", "x-TODO", "改成 X;功能還沒做",
             "這裡 (還沒做) 括號", "目前還不支援 Y", "未補的測試", "[來源:人工]還沒核可", "[when-file:x]還沒做",
             "目前沒有問題", "目前無法重現", "RULE:[since:2026-09-28][retire:還沒想好]照留", "尚未經過審查",
             # 代碼審 r1 正確性席 F1、F2:修飾語視窗第 9 字剛好是「的」、規則字眼在否定字眼後面、「還沒」接「有」、
             # 遇到空白就停、「的時候」——各守一個判定分支
             "功能還沒做完整支援新版本的", "還沒審不准推", "還沒有對應的節點管這支檔", "功能還沒做 的部分另談",
             "目前沒有的時候先跳過")
    split = [s for s in [c for c, _w in _NEG_S1_CASES] + list(extra)
             if sorted({t for t, _p in m._ns_negation_hits(s)[1]}) != sorted(_ref(s))]
    check("③同一批例句(含 S1 全部)判定逐句相同", not split, str(split))


def t_note_shape_negation_ledger_event():
    """[S10] 一次提交 12 行、分在 5 篇的提醒:hinted 只有一筆,extra 只有 check/lines/notes,沒有片段、行雜湊、路徑,
    head_sha 是提交前的 HEAD。

    翻紅釘:逐篇各記一筆 → ①紅;把片段寫進 note 或 nodes → ③紅。
    """
    print("t_note_shape_negation_ledger_event")
    import json as _j
    root = _ns_repo()
    head = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    per = (4, 2, 2, 2, 2)
    for k, n in enumerate(per):
        _nh_node(root, f"N{k}", body="\n".join(f"第{k}篇第{i}項功能還沒做" for i in range(n)))
    _ns_stage(root)
    rc, out = _ns(root)
    ev = _neg_events(root, "hinted")
    check("①前置與一筆:rc0、12 行提醒只記一筆 hinted", rc == 0 and out.count("  docs/kg-knowledge/") == 12 and len(ev) == 1,
          out[-400:] + str(ev))
    if len(ev) != 1:
        return
    e = ev[0]
    check("②extra 是 check/lines/notes", (e.get("check"), e.get("lines"), e.get("notes")) == ("negation", 12, 5), str(e))
    raw = _j.dumps(e, ensure_ascii=False)
    check("③沒有片段、行雜湊或路徑清單", e.get("nodes") == [] and "還沒做" not in raw and "Systems/" not in raw
          and not ({"frags", "hashes", "paths", "lines_hash"} & set(e)), raw)
    check("④head_sha 是提交前的 HEAD", e.get("head_sha") == head, str(e.get("head_sha")) + " vs " + head)


def t_negation_hint_consumer_sim():
    """代碼審 r1 外家否決席 F1:這次新加的測試照消費專案實際拿到的檔(_VENDORED_TOOLKIT 加 hooks、templates 兩夾,
    沒有 skills/、沒有 docs/lumos-toolchain-knowledge、沒有量測程式)跑,要零 ✗、rc0;讀來源 repo 專用檔的那支記成 skip。

    翻紅釘:skill 斷言沒掛 _need_src(拆回同一支)→ ①② 紅(FileNotFoundError)。
    """
    print("t_negation_hint_consumer_sim")
    import shutil as _sh, os as _o
    if _o.environ.get("LUMOS_NEG_CONSUMER_SIM") == "1":      # 模擬環境裡不再遞迴自己(零斷言分支照規矩 raise _SrcOnly,不直接 return)
        raise _SrcOnly("模擬消費專案裡不遞迴跑自己")
    m = _load_lumos_inproc()
    src = Path(GRAPHCTL).resolve().parent.parent
    root = Path(tempfile.mkdtemp(prefix="gctl-neg-consumer-"))
    for rel in m._VENDORED_TOOLKIT:
        if (src / rel).is_file():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            _sh.copy(src / rel, root / rel)
    (root / "scripts" / "test_lumos.py").write_text(_suite_text(), encoding="utf-8")   # 消費專案裝的是單檔包
    for d in m._VENDORED_TREE_DIRS:
        if (src / d).is_dir():
            _sh.copytree(src / d, root / d)
    check("①前置:模擬環境有工具與範本、沒有 skill 與量測程式", (root / "scripts" / "test_lumos.py").is_file()
          and (root / "scripts" / "templates" / "graph-discipline.md").is_file() and not (root / "skills").exists()
          and not (root / _NEG_MEASURE_REL).exists(), str(root))
    env = dict(_o.environ, LUMOS_NEG_CONSUMER_SIM="1")
    for kw in ("graph_discipline_negation", "note_shape_negation"):
        r = subprocess.run([sys.executable, str(root / "scripts" / "test_lumos.py"), "-k", kw], capture_output=True,
                           text=True, env=env)
        check(f"②消費端模擬 -k {kw}:rc0、零 ✗", r.returncode == 0 and "✗" not in r.stdout, (r.stdout + r.stderr)[-900:])
        if kw == "graph_discipline_negation":
            check("③讀 skill 的那支記成 skip,範本與版本那支照測", "skip t_graph_discipline_negation_revisit_source" in r.stdout
                  and "鐵則 4 逐字" in r.stdout, r.stdout[-900:])
