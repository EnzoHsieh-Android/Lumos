# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_124_secret_scan:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_secret_scan_utf16_reminder():
    """[S76] 要掃的提交加了一支開頭是 UTF-16 位元組順序記號的檔 → 多印一行提醒並列出那支檔,判定與離開碼不變、不多記帳;
    有 8 支時列 5 支並印總數。預期值表 S76 兩列。應抓到的錯:不講(工具對 UTF-16 的檔掃不到、看起來像掃過)、因為這一行改了判定或記帳。"""
    root, helper = _ss_repo("block"), _ss_helper()
    _ss_commit(root, {"out.txt": b"\xff\xfe" + 'k = "x"\n'.encode("utf-16-le"), "a.py": "x = 1\n"}, "u16")
    _ss_plan(helper, scanned=1)
    before = _ss_book_size(root)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    u = [ln for ln in out.splitlines() if "UTF-16" in ln]
    check("S76 離開碼 0、照樣判乾淨", rc == 0 and "秘密掃描:乾淨" in out, f"rc={rc} {out[-400:]}")
    check("S76 有一行含 UTF-16 與 out.txt、不含 a.py", len(u) == 1 and "out.txt" in u[0] and "a.py" not in u[0], str(u))
    check("S76 兩本治理帳沒有因這一行多記(只有一筆 passed 在本機帳)", _ss_book_size(root) == before and len(_ss_gov(root)) == 1
          and len(_ss_gov(root, "passed", "local")) == 1, str(_ss_gov(root)))
    _ss_commit(root, {f"be{i}.txt": b"\xfe\xff" + "k".encode("utf-16-be") for i in range(7)}, "seven more")
    _ss_plan(helper, scanned=2)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    u = [ln for ln in out.splitlines() if "UTF-16" in ln]
    listed = sum(1 for n in ["out.txt"] + [f"be{i}.txt" for i in range(7)] if u and n in u[0])
    check("S76 共 8 支 → 提醒那一行列 5 支檔名並含「8」", rc == 0 and len(u) == 1 and listed == 5 and "8" in u[0], f"{listed} {u}")

    # 剛好 5 支不印總數、6 支才印
    root = _ss_repo("block")
    _ss_commit(root, {f"le{i}.txt": b"\xff\xfe" + "k".encode("utf-16-le") for i in range(5)}, "five")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    u = [ln for ln in out.splitlines() if "UTF-16" in ln]
    check("S76 剛好 5 支 → 5 支檔名都列、沒有「共」", rc == 0 and len(u) == 1 and all(f"le{i}.txt" in u[0] for i in range(5)) and "共" not in u[0], str(u))
    _ss_commit(root, {"le5.txt": b"\xff\xfe" + "k".encode("utf-16-le")}, "sixth")
    _ss_plan(helper, scanned=2)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    u = [ln for ln in out.splitlines() if "UTF-16" in ln]
    check("S76 共 6 支 → 列 5 支並印「共 6 支」", rc == 0 and len(u) == 1 and sum(1 for i in range(6) if f"le{i}.txt" in u[0]) == 5
          and "共 6 支" in u[0], str(u))

    # 沒有命中、讀檔拖過時間上限 → 沒掃(2026-12-26 改:每次都要放探針證明工具有在抓,時間用完就證明不了,不能說乾淨)
    # 固定觸發點(代碼審 r2 c3 同族):讀檔那一步做完之後,截止時間一律算「已經過了」;不靠機器快慢(原本睡 2 秒、上限 1 秒,機器忙時先在問版本就逾時)
    root = _ss_repo("block")
    _ss_commit(root, {"out.txt": b"\xff\xfe" + "k".encode("utf-16-le")}, "u16")
    args = _ss_push(root)
    m = _load_lumos_module()
    real_read, real_late = m._nodehome_cat_blobs_capped, m._ss_late
    flag = {"read": False}

    def read_then_late(*a, **k):
        got = real_read(*a, **k)
        flag["read"] = True
        return got
    m._nodehome_cat_blobs_capped = read_then_late
    m._ss_late = lambda dl: flag["read"] or real_late(dl)
    _ss_plan(helper, scanned=1)
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
    check("★前置★ S76 讀檔那一步有走到", flag["read"], "")
    u = [ln for ln in out.splitlines() if "UTF-16" in ln]
    check("S76 沒有命中而讀完之後時間上限已過 → 沒掃、離開碼 1、講逾時、不說乾淨",
          rc == 1 and "沒掃" in out and "逾時" in out and "乾淨" not in out and u == [], f"rc={rc} {out[-400:]}")
    # 讀到一半時間就用完(讀法回「沒讀到」)→ 照樣乾淨;那支檔改列進「沒看內容」那一行,不無聲少印
    m._nodehome_cat_blobs_capped = lambda _r, order, *a, **k: [None] * len(order)
    m._ss_late = real_late
    _ss_plan(helper, scanned=1)
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
    nv = [ln for ln in out.splitlines() if "沒看內容" in ln]
    check("S76 讀不到內容 → 判乾淨、離開碼 0;沒有 UTF-16 那一行,out.txt 列進「沒看內容」那一行",
          rc == 0 and "秘密掃描:乾淨" in out and "UTF-16 編碼" not in out and len(nv) == 1 and "out.txt" in nv[0], f"rc={rc} {out[-400:]}")


def t_secret_scan_ledger_routing():
    """[S77] 沒檢查、乾淨、沒有要掃的 → 事件寫進本機帳(skipped、passed、passed)、版本控制的那一本沒有新行;命中、沒掃 → 寫進版本控制的那一本
    (blocked、not-scanned)、本機帳沒有新行。預期值表 S77 兩列。
    應抓到的錯:例行通過與「這台機器沒裝工具」每推一次就弄髒一支追蹤中的檔、沒掃記成 blocked(事後分不出是命中還是沒證明掃完)。"""
    helper = _ss_helper()
    root = _ss_repo("block")
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    rc, _o = _ss_run(root, *_ss_push(root))
    check("S77 沒裝工具 → 本機帳一筆 skipped、版本控制的那一本沒有新行", rc == 3 and [e["kind"] for _b, e in _ss_gov(root)] == ["skipped"]
          and _ss_gov(root)[0][0] == "local" and _ss_book_size(root) == 0, str(_ss_gov(root)))
    _ss_plan(helper, scanned=1)
    rc, _o = _ss_run(root, *_ss_push(root), helper=helper)
    check("S77 乾淨 → 本機帳多一筆 passed、版本控制的那一本沒有新行", rc == 0 and [(b, e["kind"]) for b, e in _ss_gov(root)]
          == [("local", "skipped"), ("local", "passed")] and _ss_book_size(root) == 0, str(_ss_gov(root)))
    root = _ss_repo("block")
    _ss_commit(root, msg="empty", empty=True)
    rc, _o = _ss_run(root, *_ss_push(root), helper=helper)
    check("S77 沒有要掃的(只有一筆空提交)→ 本機帳一筆 passed、版本控制的那一本沒有新行",
          rc == 0 and [(b, e["kind"]) for b, e in _ss_gov(root)] == [("local", "passed")] and _ss_book_size(root) == 0, str(_ss_gov(root)))
    check("S77 進本機帳的事件不標成硬擋", all(e.get("hard") is not True for _b, e in _ss_gov(root)), str(_ss_gov(root)))
    root = _ss_repo("block")
    c = _ss_leak(root)[0]
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, _o = _ss_run(root, *_ss_push(root), helper=helper)
    check("S77 命中 → 版本控制的那一本多一筆 blocked、本機帳沒有新行", rc == 1 and [(b, e["kind"]) for b, e in _ss_gov(root)] == [("repo", "blocked")],
          str(_ss_gov(root)))
    _ss_plan(helper, stderr=["12:07PM INF 0 commits scanned."])
    rc, _o = _ss_run(root, *_ss_push(root), helper=helper)
    check("S77 沒掃 → 版本控制的那一本多一筆 not-scanned、本機帳沒有新行",
          rc == 1 and [(b, e["kind"]) for b, e in _ss_gov(root)] == [("repo", "blocked"), ("repo", "not-scanned")], str(_ss_gov(root)))

    check("S77 擋下的兩筆(blocked、not-scanned)都標成硬擋", [e.get("hard") for _b, e in _ss_gov(root)] == [True, True], str(_ss_gov(root)))


def _ss_excluded(out):
    import re
    m = re.search(r"排除了 (\d+) 筆", out)
    return int(m.group(1)) if m else None


def t_secret_scan_push_excludes_remote_commits():
    """[S19] 別人已經推上這個遠端的分支帶著一筆舊秘密、合併進自己的分支後推送 → 不擋、訊息有排除了幾筆;那個分支只在本機、或只在另一個遠端 → 擋。
    預期值表 S19 三列。應抓到的錯:掃「跟主線的差」(合進別人的分支就要替別人的舊秘密負責)、拿所有遠端一起排除(推去新的遠端時整段歷史不掃)。"""
    helper = _ss_helper()

    def repo(push_other):
        r = _ss_repo("block")
        _nh_git(r, "checkout", "-q", "-b", "other", "main")
        c = _ss_leak(r, "other.env")[0]
        if push_other:
            _nh_git(r, "push", "-q", "origin", "other")
        _nh_git(r, "checkout", "-q", "feat")
        _ss_commit(r, {"mine.txt": "mine\n"}, "mine")
        m = _nh_git(r, "merge", "-q", "--no-ff", "other", "-m", "merge other")
        assert m.returncode == 0, m.stderr
        return r, c
    root, c = repo(True)
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    lo = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
    check("S19 別人的分支已在這個遠端 → 不擋、要掃 2 筆(自己那一筆與合併)、訊息有排除了幾筆",
          rc == 0 and _ss_n(out) == 2 and (_ss_excluded(out) or 0) >= 1 and lo.endswith(" --not --remotes=origin"),
          f"rc={rc} {lo} {out[-400:]}")
    if _ss_real():
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        check("S19 真 gitleaks:已在這個遠端的那一把不報、只剩那筆合併還沒看", rc == 0 and "沒找到金鑰;還沒看:合併提交 1 筆" in out, f"rc={rc} {out[-400:]}")
    root, c = repo(False)
    _ss_plan(helper, scanned=2, hits=[_ss_hit(c, "other.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S19 那個分支只在本機 → 要掃 3 筆(含別人那一筆)、擋", rc == 1 and _ss_n(out) == 3 and "命中" in out, f"rc={rc} {out[:400]}")
    if _ss_real():
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        check("S19 真 gitleaks:只在本機的那一把報出來、擋", rc == 1 and any("other.env" in ln for ln in _ss_hit_lines(out)), f"rc={rc} {out[-400:]}")
    root = _ss_repo("block", branch=None)
    c = _ss_leak(root, "main.env")[0]
    _nh_git(root, "push", "-q", "origin", "main")
    _nh_git(root, "checkout", "-q", "-b", "feat")
    _ss_commit(root, {"mine.txt": "mine\n"}, "mine")
    _nh_git(root, "remote", "add", "mirror", str(_ss_bare()))
    total = int(_nh_git(root, "rev-list", "--count", "HEAD").stdout.strip())
    _ss_plan(helper, scanned=total, hits=[_ss_hit(c, "main.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, remote="mirror"), helper=helper)
    lo = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
    check("S19 新分支第一次推去另一個空的遠端 mirror → 整段都掃(3 筆)、擋、只排除 mirror 的追蹤分支",
          rc == 1 and _ss_n(out) == total == 3 and lo.endswith(" --not --remotes=mirror") and "--remotes=origin" not in lo,
          f"rc={rc} {lo} {out[:300]}")
    if _ss_real():
        rc, out = _ss_run(root, *_ss_push(root, remote="mirror"), real=True)
        check("S19 真 gitleaks:主線歷史裡那一把報出來、擋", rc == 1 and any("main.env" in ln for ln in _ss_hit_lines(out)), f"rc={rc} {out[-400:]}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")


def _ss_ppc_repo(cfg=None):
    """推送前掛鉤的測試專案(_ppc_repo)→ (root, 遠端舊值, 本地頂端)。cfg:另加一筆提交寫進 .lumos/config.json 的內容(被推那一版的設定)。"""
    root, base, head = _ppc_repo()
    if cfg is not None:
        _nh_file(root, ".lumos/config.json", cfg)
        _nh_git(root, "add", ".lumos/config.json")
        _nh_git(root, "commit", "-qm", "cfg", "--no-verify")
        head = _na_head(root)
    return root, base, head


def _ss_ppc_calls(lines):
    return [ln for ln in lines if ln.startswith("secret-scan")]


def t_secret_scan_push_range_shapes():
    """[S26] 新分支首推 → 掃這個遠端還沒有的 3 筆、排除的筆數大於 0;改寫最後兩筆後強推 → 掃改寫出來的 2 筆;推指到新提交的附註 tag → 掃那一筆;
    遠端參數是一個網址 → 整段走得到的歷史、訊息含「整段歷史」;刪除遠端分支 → 掛鉤不呼叫秘密掃描。預期值表 S26 五列。
    應抓到的錯:強推時拿遠端舊值當起點(舊值可能不在本機)、tag 物件沒解到提交、網址遠端當成有追蹤分支。"""
    root, helper = _ss_repo("block"), _ss_helper()
    for i in range(3):
        _ss_commit(root, {f"n{i}.txt": f"{i}\n"}, f"n{i}")
    _ss_plan(helper, scanned=3)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S26 新分支首推 → 要掃 3 筆、排除的筆數大於 0", rc == 0 and _ss_n(out) == 3 and (_ss_excluded(out) or 0) > 0, f"rc={rc} {out[-400:]}")
    _nh_git(root, "push", "-q", "origin", "feat")
    old = _ss_sha(root)
    _nh_git(root, "reset", "-q", "--hard", "HEAD~2")
    _ss_commit(root, {"r1.txt": "r1\n"}, "r1")
    _ss_commit(root, {"r2.txt": "r2\n"}, "r2")
    _ss_plan(helper, scanned=2)
    rc, out = _ss_run(root, *_ss_push(root, old=old), helper=helper)
    check("S26 改寫最後兩筆之後強推 → 要掃改寫出來的 2 筆", rc == 0 and _ss_n(out) == 2, f"rc={rc} {out[-400:]}")
    _nh_git(root, "push", "-q", "-f", "origin", "feat")
    tip = _ss_commit(root, {"tagged.txt": "t\n"}, "tagged")
    _nh_git(root, "tag", "-a", "v1", "-m", "v1")
    tag_obj = _ss_sha(root, "v1")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/tags/v1", tip="v1"), helper=helper)
    lo = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
    check("★前置★ S26 附註 tag 是一個 tag 物件、不是提交", tag_obj != tip and _nh_git(root, "cat-file", "-t", "v1").stdout.strip() == "tag", tag_obj)
    check("S26 推一個指到新提交的附註 tag → 要掃那一筆(交給工具的是提交編號)", rc == 0 and _ss_n(out) == 1 and tip in lo, f"rc={rc} {lo} {out[-300:]}")
    total = int(_nh_git(root, "rev-list", "--count", "HEAD").stdout.strip())
    _ss_plan(helper, scanned=total)
    rc, out = _ss_run(root, *_ss_push(root, remote="https://example.invalid/x/y.git"), helper=helper)
    lo = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
    check("S26 遠端參數是一個網址 → 要掃的筆數等於整段走得到的提交數、訊息含「整段歷史」",
          rc == 0 and _ss_n(out) == total and "整段歷史" in out and "--remotes" not in lo, f"rc={rc} n={_ss_n(out)}/{total} {out[-400:]}")
    proot, base, head = _ss_ppc_repo()
    rc, lines, out = _ppc_run(proot, f"(delete) {'0' * 40} refs/heads/gone {base}\n")
    check("S26 刪除遠端分支 → 假 lumos 沒有收到 secret-scan", _ss_ppc_calls(lines) == [], str(lines))
    rc, lines, out = _ppc_run(proot, f"refs/heads/main {head} refs/heads/main {base}\n")
    check("S26 ★對照★ 一般推送有收到 secret-scan", len(_ss_ppc_calls(lines)) == 1, str(lines))
    _ppc_cleanup(proot)


def t_prepush_secret_scan_rc_mapping():
    """[S41] 掛鉤叫秘密掃描:回 1 → 推送被擋、彙總有一筆 secret-scan、出路段有環境變數與 secret_scan.gate 而沒有 --no-verify;回 3 → 照常進行並印
    一行沒檢查;被訊號結束(143、129)→ 掛鉤以那個離開碼停下、後面的閘不跑;推 tag 與推分支都一樣。預期值表 S41 四列。
    應抓到的錯:tag 那條路沒接(推 tag 不掃)、3 也擋(沒裝工具的機器推不出去)、被中斷當成沒檢查而放行。"""
    import re
    _need_src("scripts/hooks/pre-push")
    txt = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    check("S41 中斷就停清單有 secret-scan 那一列", re.search(r"^# 中斷就停:secret-scan\|", txt, flags=re.M) is not None, "")
    i_rg, i_ss, i_rr = txt.find('"$GRAPHCTL" room-guard'), txt.find('"$GRAPHCTL" secret-scan'), txt.find("note-audit reread-check")
    check("S41 排在 Room 守衛之後、回頭重讀之前", 0 < i_rg < i_ss < i_rr, f"{i_rg} {i_ss} {i_rr}")
    root, base, head = _ss_ppc_repo()
    refs = (("分支", f"refs/heads/main {head} refs/heads/main {base}\n", "refs/heads/main", f"{base}..{head}"),
            ("tag", f"refs/tags/v1 {head} refs/tags/v1 {'0' * 40}\n", "refs/tags/v1", f"{'0' * 40}..{head}"))
    for label, stdin, ref, rng in refs:
        rc, lines, out = _ppc_run(root, stdin, hook_argv=("origin", "https://example.invalid/r.git"), FAKE_RCS="secret-scan:1")
        calls = _ss_ppc_calls(lines)
        check(f"S41 推{label}:叫了一次 secret-scan,帶遠端舊值..頂端(原樣)、--push-remote、--pushed-ref、--push-state",
              len(calls) == 1 and f"--diff {rng}" in calls[0] and "--push-remote origin" in calls[0] and f"--pushed-ref {ref}" in calls[0]
              and "--push-state " in calls[0], str(calls))
        check(f"S41 推{label}:回 1 → 掛鉤回非零、全套沒跑", rc != 0 and "SUITE" not in lines, f"rc={rc} {out[-300:]}")
        rows = _ppc_rows(out) or []
        check(f"S41 推{label}:彙總有一筆閘名 secret-scan 的擋下", any(g == "secret-scan" for g, _r in rows), str(rows))
        esc = [ln for ln in out.splitlines() if "LUMOS_SKIP_SECRET_SCAN=1 git push" in ln]
        check(f"S41 推{label}:出路段有 LUMOS_SKIP_SECRET_SCAN=1 git push 與 secret_scan.gate、沒有 --no-verify",
              bool(esc) and any("secret_scan.gate" in ln for ln in esc) and not any("--no-verify" in ln for ln in esc), out[-600:])
        if label == "分支":
            check("S41 推分支:擋下只是記下,後面的閘照樣跑(回頭重讀有被呼叫)", any(ln.startswith("note-audit") for ln in lines), str(lines[-5:]))
        rc, lines, out = _ppc_run(root, stdin, hook_argv=("origin", "https://example.invalid/r.git"), FAKE_RCS="secret-scan:3")
        check(f"S41 推{label}:回 3 → 沒有因這道被擋(彙總沒有 secret-scan)", not any(g == "secret-scan" for g, _r in (_ppc_rows(out) or [])),
              f"rc={rc} {out[-300:]}")
        check(f"S41 推{label}:回 3 → 印一行含「秘密掃描」與「沒檢查」", any("秘密掃描" in ln and "沒檢查" in ln for ln in out.splitlines()), out[-400:])
    stdin = refs[0][1]
    for sig_rc in (143, 129):
        rc, lines, out = _ppc_run(root, stdin, hook_argv=("origin", "https://example.invalid/r.git"),
                                  FAKE_RCS=f"secret-scan:{sig_rc}")
        check(f"S41 被訊號結束({sig_rc})→ 掛鉤以同一個離開碼結束、印「被中斷」", rc == sig_rc and "被中斷" in out, f"rc={rc} {out[-300:]}")
        check(f"S41 被訊號結束({sig_rc})→ 後面的閘沒有被呼叫", not any(ln.startswith("note-audit") for ln in lines) and "SUITE" not in lines,
              str(lines[-5:]))
    rc, lines, out = _ppc_run(root, stdin, hook_argv=("origin", "https://example.invalid/r.git"))
    check("S41 ★對照★ 回 0 → 不擋、不印秘密掃描的出路段", "LUMOS_SKIP_SECRET_SCAN" not in out and len(_ss_ppc_calls(lines)) == 1
          and not any(g == "secret-scan" for g, _r in (_ppc_rows(out) or [])), out[-300:])
    _ppc_cleanup(root)


def t_prepush_secret_scan_shares_state():
    """[S84] 掛鉤一次推兩個 ref → 兩次呼叫秘密掃描帶同一支狀態檔,那支檔在掛鉤自己的暫存資料夾裡、推送結束後已經不在。預期值表 S84。
    應抓到的錯:每個 ref 各給一支(時間上限變成每個 ref 各算)、狀態檔放在專案裡或固定路徑(留到下一次推送、被別的推送讀到)。"""
    import os as _os
    import re
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ss_ppc_repo()
    stdin = f"refs/heads/main {head} refs/heads/main {base}\nrefs/heads/other {head} refs/heads/other {'0' * 40}\n"
    rc, lines, out = _ppc_run(root, stdin)
    calls = _ss_ppc_calls(lines)
    vals = [(re.search(r"--push-state (\S+)", c) or [None, None])[1] for c in calls]
    check("S84 兩個 ref 各叫一次 secret-scan、都有 --push-state、值相同", len(calls) == 2 and bool(vals[0]) and vals[0] == vals[1], str(calls))
    tmp = _os.path.realpath(str(root.with_name(root.name + "-tmp")))
    st = vals[0] if vals and vals[0] else "/nonexistent/x"
    check("S84 那支檔在掛鉤自己這次推送的暫存資料夾底下", _os.path.realpath(_os.path.dirname(st)).startswith(tmp + _os.sep)
          and "lumos-prepush-" in st, st)
    check("S84 掛鉤結束後那支檔(與它的資料夾)不存在", not _os.path.exists(st) and not _os.path.exists(_os.path.dirname(st)), st)
    _ppc_cleanup(root)


def t_lint_spawn_stderr_and_env_optional():
    """[S49] 開程序的函式多兩個選用參數:給了錯誤輸出檔與環境增減 → 子程序的錯誤輸出寫進那支檔、環境照增減;不給 → 錯誤輸出照舊丟掉、
    環境跟現在相同、工作目錄照舊是第二個參數。預期值表 S49 兩列。
    應抓到的錯:加參數時改到既有呼叫端的行為(新增告警閘與選擇點掃描的工具輸出跑出來、環境多了或少了東西)。"""
    import json as _j
    import os as _os
    m = _load_lumos_module()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ss-spawn-"))
    probe = ("import sys, os, json\nsys.stderr.write('E1\\n')\n"
             "print(json.dumps({'add': os.environ.get('K_ADD'), 'del': os.environ.get('K_DEL'), 'cwd': os.getcwd()}))\n")
    saved = {k: _os.environ.get(k) for k in ("K_ADD", "K_DEL")}
    _os.environ["K_DEL"] = "1"
    _os.environ.pop("K_ADD", None)
    try:
        p = m._lint_spawn(None, str(tmp), out_path=str(tmp / "o1.txt"), argv=[sys.executable, "-c", probe], err_path=str(tmp / "e1.txt"),
                          env_edit=({"K_ADD": "1"}, ["K_DEL"]))
        rc1 = p.wait(timeout=60) if p is not None else None
        got = _j.loads((tmp / "o1.txt").read_text(encoding="utf-8")) if rc1 == 0 else {}
        check("S49 給了錯誤輸出檔 → 檔的內容含 E1", rc1 == 0 and (tmp / "e1.txt").is_file() and "E1" in (tmp / "e1.txt").read_text(encoding="utf-8"),
              f"rc={rc1}")
        check("S49 環境照增減:看到 K_ADD=1、看不到 K_DEL", got.get("add") == "1" and got.get("del") is None and "add" in got, str(got))
        check("S49 環境增減不動呼叫端自己的環境", _os.environ.get("K_DEL") == "1" and "K_ADD" not in _os.environ, "")
        work = tmp / "second"
        work.mkdir()
        p = m._lint_spawn(None, str(work), out_path=str(tmp / "o2.txt"), argv=[sys.executable, "-c", probe])
        rc2 = p.wait(timeout=60) if p is not None else None
        got = _j.loads((tmp / "o2.txt").read_text(encoding="utf-8")) if rc2 == 0 else {}
        leaked = [f.name for f in list(tmp.iterdir()) + list(work.iterdir()) if f.is_file() and f.name not in ("e1.txt",)
                  and "E1" in f.read_text(encoding="utf-8", errors="replace")]
        check("S49 兩個都不給 → 沒有任何檔收到 E1(錯誤輸出照舊丟掉)", rc2 == 0 and leaked == [], f"rc={rc2} {leaked}")
        check("S49 兩個都不給 → 環境跟呼叫端相同:看到 K_DEL=1、看不到 K_ADD", got.get("del") == "1" and got.get("add") is None and "del" in got, str(got))
        check("S49 工作目錄照舊是第二個參數", _os.path.realpath(got.get("cwd") or "/nonexistent") == _os.path.realpath(str(work)), str(got.get("cwd")))
    finally:
        for k, v in saved.items():
            if v is None:
                _os.environ.pop(k, None)
            else:
                _os.environ[k] = v


def _ss_wf_write(root, items):
    """直接寫放行檔:items 是 [(指紋, origin)] → 放行檔路徑。"""
    import json as _j
    wf = Path(root) / ".lumos" / "lint-waivers.json"
    wf.parent.mkdir(exist_ok=True)
    wf.write_text(_j.dumps({"waivers": [{"key": k, "rule": "r", "file": "f", "reason": "測試用的放行理由夠十個字", "by": "t",
                                         "ts": "2026-12-09T00:00:00", "origin": o} for k, o in items]}, ensure_ascii=False), encoding="utf-8")
    return wf


def _ss_wf_recs(root):
    import json as _j
    wf = Path(root) / ".lumos" / "lint-waivers.json"
    return {w["key"]: w for w in _j.loads(wf.read_text(encoding="utf-8"))["waivers"]} if wf.is_file() else {}


def _ss_lw_pty(root, answer, *a):
    """用假終端跑 lumos lint-waive → (離開碼, 標準輸出加錯誤輸出, 終端上看到的問句)。"""
    import os as _os
    import select as _sel
    import subprocess as sp
    master, slave = _os.openpty()
    try:
        _os.write(master, answer)
        r = sp.run([sys.executable, GRAPHCTL, "lint-waive", *a, "--repo", str(root)], capture_output=True, text=True, cwd=str(root),
                   stdin=sp.DEVNULL, env=_ss_env(env={"LUMOS_TTY": _os.ttyname(slave)}))
        shown = b""
        while _sel.select([master], [], [], 0.2)[0]:
            shown += _os.read(master, 4096)
    finally:
        _os.close(master)
        _os.close(slave)
    return r.returncode, r.stdout + r.stderr, shown.decode("utf-8", "replace")


def t_secret_scan_waiver_bucket():
    """[S44] 放行檔裡 secret: 開頭的條目自成一類:健檢的條數與「AI 放的還沒人看過」跟新增告警分開數;放行前在終端問的那一句講明是秘密掃描命中;
    放行事件帶 scope;有 AI 放而沒人看過的條目時秘密掃描印一行提醒並列出指紋(逐筆 --ack、不是 --ack --all);代碼審檢查的推送前小結
    數的新增告警放行不含它。預期值表 S44 兩列。
    應抓到的錯:混進新增告警那一類(照小結的提示跑 --ack --all,那一行永遠不消失)、問句照舊寫「這條新增告警」。"""
    import json as _j
    import os as _os
    if not hasattr(_os, "openpty"):
        raise _SrcOnly("非 POSIX(要 os.openpty 模擬終端機),這段沒驗到")
    m = _load_lumos_module()
    fp = "secret:" + "a1" * 8
    waivers = {fp: {"key": fp, "origin": "ai"}, "lintkey1": {"key": "lintkey1", "origin": "ai"}}
    parts = m._lint_waivers_split(waivers)
    check("S44 放行檔分類回五份(第五份是介面契約)、第四份是 secret: 開頭的", len(parts) == 5 and list(parts[3]) == [fp] and list(parts[0]) == ["lintkey1"],
          str([list(p) for p in parts]))
    front, back = m._lint_waivers_doctor_bits(waivers)
    f_lint, f_sec = [s for s in front if s.startswith("放行清單裡")], [s for s in front if "秘密掃描" in s]
    check("S44 健檢「AI 放的還沒人看過」分開數:新增告警 1 條、秘密掃描 1 條", len(front) == 2 and len(f_lint) == 1 and "1 條" in f_lint[0]
          and len(f_sec) == 1 and "1 條" in f_sec[0], str(front))
    check("S44 秘密掃描那一句提示逐筆 --ack、不是 --ack --all", bool(f_sec) and "--ack" in f_sec[0] and "--ack --all" not in f_sec[0], str(f_sec))
    check("S44 健檢的條數分開數:放行清單有 1 條、另有秘密掃描放行 1 條", len(back) == 2 and back[0] == "放行清單有 1 條"
          and "秘密掃描" in back[1] and "1 條" in back[1], str(back))

    root, helper = _ss_repo("block"), _ss_helper()
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _ss_wf_write(root, [(fp, "ai"), ("lintkey1", "ai")])
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    note = [ln for ln in out.splitlines() if "AI 放的" in ln]
    check("S44 秘密掃描執行時印一行含「AI 放的」與那一條的指紋(不列新增告警那一條)", rc == 0 and len(note) == 1 and fp in note[0]
          and "lintkey1" not in note[0] and "1 筆" in note[0], f"rc={rc} {out[-400:]}")
    check("S44 那一行含 --ack 而且沒有 --ack --all", bool(note) and "--ack" in note[0] and "--ack --all" not in note[0], str(note))
    _ss_wf_write(root, [(fp, "human"), ("lintkey1", "ai")])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S44 ★對照★ secret: 那一條是人放的 → 不印那一行", rc == 0 and "AI 放的" not in out, out[-300:])

    fp2 = "secret:" + "b2" * 8
    rc, out, shown = _ss_lw_pty(root, b"y\n", fp2, "--rule", "github-pat", "--file", "conf/app.env", "--note", "測試資料裡的假金鑰不是真的秘密")
    check("S44 用假終端放行 secret: 指紋:問句含「秘密掃描」、不寫「這條新增告警」", rc == 0 and "秘密掃描" in shown and "這條新增告警" not in shown, shown[-300:])
    evs = []
    for name in (".governance-log.jsonl", ".governance-local.jsonl"):
        p = root / "docs" / name
        if p.exists():
            evs += [_j.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    wv = [e for e in evs if e.get("kind") == "waived"]
    check("S44 放行事件記在新增告警閘名下、scope 是 secret-scan", len(wv) == 1 and wv[0].get("gate") == "lint-new" and wv[0].get("scope") == "secret-scan",
          str(wv))
    rc, out, shown = _ss_lw_pty(root, b"y\n", "plainkey9", "--note", "測試資料裡的寫法是規則誤判了")
    check("S44 ★對照★ 一般指紋的問句照舊是「這條新增告警」", rc == 0 and "這條新增告警" in shown and "秘密掃描" not in shown, shown[-300:])

    root = _ss_repo("block")
    _ss_wf_write(root, [(fp, "ai")])
    check("S44 只有一條 AI 放的 secret: 條目:_lint_waivers_ai_pending 不帶參數回 0、帶 secret=True 回 1",
          m._lint_waivers_ai_pending(str(root)) == 0 and m._lint_waivers_ai_pending(str(root), secret=True) == 1,
          f"{m._lint_waivers_ai_pending(str(root))}")
    check("S44 情境段與選擇點那兩個選項也不數它", m._lint_waivers_ai_pending(str(root), situation=True) == 0
          and m._lint_waivers_ai_pending(str(root), choice=True) == 0, "")
    m._codeloop_guard_verdict.last_lint_new = {"ai_pending": m._lint_waivers_ai_pending(str(root))}
    say = _tqg_say(m._cl_say_lint_waive_notes)
    check("S44 代碼審檢查的推送前小結沒有「新增告警閘有」開頭的那一行", "新增告警閘有" not in say, say)
    _ss_wf_write(root, [(fp, "ai"), ("lintkey1", "ai")])
    m._codeloop_guard_verdict.last_lint_new = {"ai_pending": m._lint_waivers_ai_pending(str(root))}
    say = _tqg_say(m._cl_say_lint_waive_notes)
    check("S44 ★對照★ 另有一條新增告警的 AI 放行 → 小結那一行數的是 1(不含 secret:)", "新增告警閘有 1 筆 AI 放行還沒人看過" in say, say)


def t_lint_waive_ack_all_skips_secret():
    """[S78] 放行檔有 3 筆 AI 放的新增告警放行與 2 筆 AI 放的 secret: 放行,人在終端跑 lumos lint-waive --ack --all 並答應 → 前 3 筆標成看過、
    2 筆 secret: 的沒變、輸出有一行說還有 2 筆要逐筆標;逐筆 --ack 一筆 secret: → 那一筆標成看過、問句講明是秘密掃描。預期值表 S78 兩列。
    應抓到的錯:--all 不分前綴整批標掉(秘密放行防的事不可逆,不可以跟著一句話整批過)。"""
    import os as _os
    if not hasattr(_os, "openpty"):
        raise _SrcOnly("非 POSIX(要 os.openpty 模擬終端機),這段沒驗到")
    root = _ss_repo("block")
    s1, s2 = "secret:" + "c3" * 8, "secret:" + "d4" * 8
    _ss_wf_write(root, [("k1", "ai"), ("k2", "ai"), (s1, "ai"), ("k3", "ai"), (s2, "ai")])
    rc, out, shown = _ss_lw_pty(root, b"y\n", "--ack", "--all")
    recs = _ss_wf_recs(root)
    check("S78 --ack --all 答應之後:3 筆新增告警放行標成看過", rc == 0 and all(recs[k].get("acked") is True for k in ("k1", "k2", "k3")),
          f"rc={rc} {out} {recs}")
    check("S78 2 筆 secret: 的沒變(沒有標成看過)", all(recs[k].get("acked") is not True and "acked_by" not in recs[k] for k in (s1, s2)), str(recs))
    check("S78 問句數的是 3 條(不含 secret:)", "3 條" in shown, shown[-200:])
    left = [ln for ln in out.splitlines() if "秘密掃描" in ln and "--ack" in ln]
    check("S78 輸出有一行含「2」與 --ack(另有幾筆秘密掃描的放行要逐筆標)", len(left) == 1 and "2 筆" in left[0] and "--ack --all" not in left[0], out)
    rc, out, shown = _ss_lw_pty(root, b"y\n", s1, "--ack")
    recs = _ss_wf_recs(root)
    check("S78 逐筆 --ack 一筆 secret: → 那一筆標成看過、另一筆沒動", rc == 0 and recs[s1].get("acked") is True and recs[s2].get("acked") is not True,
          f"rc={rc} {out} {recs}")
    check("S78 逐筆標時終端的問句含「秘密掃描」", "秘密掃描" in shown, shown[-200:])
    _ss_wf_write(root, [(s1, "ai"), (s2, "ai")])
    rc, out, shown = _ss_lw_pty(root, b"y\n", "--ack", "--all")
    recs = _ss_wf_recs(root)
    check("S78 只剩 secret: 條目時 --ack --all 一筆都不標、照樣講還有 2 筆", all(recs[k].get("acked") is not True for k in (s1, s2))
          and any("2 筆" in ln and "--ack" in ln for ln in out.splitlines()), f"rc={rc} {out}")


def _ss_merge_repo(push_mine):
    """main 上 conf.txt 已在遠端;side 分支改它、也推上去;feat 也改同一支檔,合併 side 時衝突,解衝突時把一把假權杖寫進去 →
    (root, 那把假權杖, 前置成立嗎)。push_mine:feat 合併前那一筆先推上去(這次只剩合併提交要推)。"""
    root = _ss_repo("block", branch=None)
    _ss_commit(root, {"conf.txt": "a = 1\n"}, "conf")
    _nh_git(root, "push", "-q", "origin", "main")
    _nh_git(root, "checkout", "-q", "-b", "side")
    _ss_commit(root, {"conf.txt": "a = 2\n"}, "side")
    _nh_git(root, "push", "-q", "origin", "side")
    _nh_git(root, "checkout", "-q", "-b", "feat", "main")
    _ss_commit(root, {"conf.txt": "a = 3\n"}, "mine")
    if push_mine:
        _nh_git(root, "push", "-q", "origin", "feat")
    conflict = _nh_git(root, "merge", "-q", "side", "-m", "m").returncode != 0
    tok = _ss_tok()
    (root / "conf.txt").write_text(f'k = "{tok}"\n', encoding="utf-8")
    _nh_git(root, "add", "conf.txt")
    done = _nh_git(root, "commit", "-qm", "merge side", "--no-verify").returncode == 0
    merges = _nh_git(root, "rev-list", "--count", "--merges", "HEAD", "--not", "--remotes=origin").stdout.strip()
    return root, tok, conflict and done and merges == "1"


def _ss_merge_line(out):
    return [ln for ln in out.splitlines() if "合併提交" in ln and "沒掃" in ln]


def t_secret_scan_merge_commits_said():
    """[S95] 只有合併提交要推(解衝突時寫進一把假權杖)→ 不說「沒有要掃的」、不叫工具、離開碼 0,有一行講「1 筆合併提交」解衝突寫進去的內容沒掃;
    合併跟一般提交一起推 → 離開碼 0、不說乾淨、講合併還沒看(2026-12-26 起),多印同一行;沒有合併 → 沒有那一行。預期值表 S95 三列。
    應抓到的錯:畫面說「沒有要掃的」或只說「乾淨」,合併帶進的秘密照樣上遠端(代碼審 r1 q1、s2)。"""
    helper = _ss_helper()
    root, _tok, ok = _ss_merge_repo(True)
    _ss_plan(helper, scanned=0)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    ml = _ss_merge_line(out)
    check("★前置★ S95 合併時衝突、解衝突寫進假權杖、這次只剩合併那一筆", ok and _ss_n(out) == 1, f"{ok} {out[-300:]}")
    check("S95 只有合併提交 → 不說「沒有要掃的」、離開碼 0、不叫工具", rc == 0 and "沒有要掃的" not in out and _ss_calls(helper, None) == [],
          f"rc={rc} {out[-400:]}")
    check("S95 只有合併提交 → 有一行講「1 筆合併提交」沒掃", len(ml) == 1 and "1 筆合併提交" in ml[0], out[-400:])
    ev = [e for _b, e in _ss_gov(root, "passed", "local")]
    check("S95 只有合併提交 → 本機帳一筆 passed、記了合併筆數", len(ev) == 1 and ev[0].get("merges") == 1, str(ev))
    root, _tok, ok = _ss_merge_repo(False)
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    ml = _ss_merge_line(out)
    check("★前置★ S95 合併前那一筆沒推:要推 2 筆", ok and _ss_n(out) == 2, f"{ok} {out[-300:]}")
    check("S95 合併跟一般提交一起推 → 不說乾淨、講還沒看合併提交 1 筆、多一行講「1 筆合併提交」沒掃", rc == 0 and "乾淨" not in out
          and "還沒看:合併提交 1 筆" in out and len(ml) == 1
          and "1 筆合併提交" in ml[0], f"rc={rc} {out[-400:]}")
    root = _ss_repo("block")
    _ss_commit(root, {"a.txt": "1\n"}, "plain")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S95 ★對照★ 沒有合併 → 乾淨、沒有講合併的那一行", rc == 0 and "秘密掃描:乾淨" in out and _ss_merge_line(out) == [], out[-300:])
    if _ss_real():
        for push_mine in (True, False):
            root, _tok, ok = _ss_merge_repo(push_mine)
            rc, out = _ss_run(root, *_ss_push(root), real=True)
            check(f"S95 真 gitleaks({'只有合併' if push_mine else '合併加一般提交'})→ 離開碼 0、有講合併沒掃的那一行、沒有「沒有要掃的」",
                  ok and rc == 0 and len(_ss_merge_line(out)) == 1 and "沒有要掃的" not in out, f"rc={rc} {out[-400:]}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")


def t_secret_scan_nul_file_reminder():
    """[S96] 要掃的提交加了含 NUL 位元組的檔(二進位檔、不帶記號的 UTF-16)→ 多印一行提醒列出那幾支檔,判定與離開碼不變、不多記帳;帶記號的 UTF-16
    只在 UTF-16 那一行;一般文字檔不列。預期值表 S96 兩列。應抓到的錯:lumos 已經讀進內容、看得出裡面有 NUL,畫面卻只說乾淨(代碼審 r1 q3)。"""
    root, helper = _ss_repo("block"), _ss_helper()
    tok = _ss_tok()
    _ss_commit(root, {"blob.bin": b"\0\0" + f'k = "{tok}"\n'.encode() + b"\0", "u16.txt": b"\xff\xfe" + "k".encode("utf-16-le"),
                      "nobom.txt": 'k = "x"\n'.encode("utf-16-le"), "a.py": "x = 1\n"}, "bin")
    _ss_plan(helper, scanned=1)
    before = _ss_book_size(root)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    nl = [ln for ln in out.splitlines() if "NUL" in ln]
    check("S96 離開碼 0、照樣判乾淨", rc == 0 and "秘密掃描:乾淨" in out, f"rc={rc} {out[-400:]}")
    check("S96 有一行含 NUL、列出 blob.bin 與 nobom.txt、不列 u16.txt 與 a.py", len(nl) == 1 and "blob.bin" in nl[0] and "nobom.txt" in nl[0]
          and "u16.txt" not in nl[0] and "a.py" not in nl[0], str(nl))
    check("S96 兩本治理帳沒有因這一行多記", _ss_book_size(root) == before and len(_ss_gov(root)) == 1, str(_ss_gov(root)))
    c = _ss_sha(root)
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "blob.bin", 1)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    nl = [ln for ln in out.splitlines() if "NUL" in ln]
    check("★前置★ S96 工具在 blob.bin 報了命中、擋", rc == 1 and any("blob.bin" in ln for ln in _ss_hit_lines(out)), f"rc={rc} {out[-400:]}")
    check("S96 已有命中的含 NUL 檔不列進「看不到裡面的字」那一行(nobom.txt 照列;代碼審 r4 q4)", len(nl) == 1 and "nobom.txt" in nl[0]
          and "blob.bin" not in nl[0], str(nl))
    root = _ss_repo("block")
    _ss_commit(root, {"a.py": "x = 1\n"}, "text")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S96 ★對照★ 只有一般文字檔 → 沒有 NUL 那一行", rc == 0 and "NUL" not in out, out[-300:])
    if _ss_real():
        root = _ss_repo("block")
        _ss_commit(root, {"blob.bin": b"\0\0" + f'k = "{_ss_tok()}"\n'.encode() + b"\0"}, "bin")
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        nl = [ln for ln in out.splitlines() if "NUL" in ln]
        check("S96 真 gitleaks:含 NUL 的檔裡的假權杖沒報、離開碼 0,有一行 NUL 提醒列出 blob.bin", rc == 0 and len(nl) == 1 and "blob.bin" in nl[0],
              f"rc={rc} {out[-400:]}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")


# 假私鑰的頭尾行拆開寫:連在一起的話,推送前掃秘密會把測試檔自己當成私鑰(中間那幾行一動就擋)
_SS_PEM_BEG, _SS_PEM_END = "-----BEGIN RSA PRIVATE" + " KEY-----", "-----END RSA PRIVATE" + " KEY-----"
_SS_PGP_BEG, _SS_PGP_END = "-----BEGIN PGP PRIVATE" + " KEY BLOCK-----", "-----END PGP PRIVATE" + " KEY BLOCK-----"


def _ss_pem(n=20, end=True, nl=True):
    """一把亂數的假私鑰:BEGIN 行、n 行 64 字的亂數、END 行(end=False 不寫)、檔尾換行(nl=False 不寫)。"""
    import base64
    import os as _os
    body = base64.b64encode(_os.urandom(48 * n)).decode()
    rows = [_SS_PEM_BEG] + [body[i:i + 64] for i in range(0, len(body), 64)] + ([_SS_PEM_END] if end else [])
    return "\n".join(rows) + ("\n" if nl else "")


def t_secret_scan_multiline_body_swapped():
    """[S97] 檔裡原本有 BEGIN/END 兩行、這次只把中間換成一把私鑰(頭尾兩行沒動)→ 補掃改到的檔、報出那一筆並擋;只改了私鑰範圍外的一行 → 不重報那把
    沒動的私鑰;提交模式已經報過的同一筆不重複;補掃工具出錯 → 沒掃;只新增檔(沒有改到的檔)→ 不替它做片段,補掃那一次只有探針。預期值表 S97 五列。
    應抓到的錯:工具的提交模式只看新增的行、多行規則看不到沒改的頭尾行,原地換掉私鑰本體時回乾淨(代碼審 r1 s1)。"""
    helper = _ss_helper()
    root = _ss_repo("block")
    _ss_commit(root, {"id_rsa": _SS_PEM_BEG + "\nPLACEHOLDER\n" + _SS_PEM_END + "\n"}, "placeholder")
    _nh_git(root, "push", "-q", "origin", "feat")
    key = _ss_pem(20)
    c = _ss_commit(root, {"id_rsa": key}, "swap body")
    n_lines = key.count("\n")
    _ss_plan(helper, scanned=1, dir={"hits": [_ss_hit(c, "id_rsa", 1, n_lines, rule="private-key")]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    dc = _ss_calls(helper, "dir")
    hl = _ss_hit_lines(out)
    check("★前置★ S97 提交模式那一次沒有命中、補掃被叫了一次、交給它的只有 id_rsa", len(_ss_calls(helper)) == 1 and len(dc) == 1
          and [f.split("/", 1)[1] for f in dc[0].get("files", [])] == ["id_rsa"], str(dc and dc[0].get("files")))
    check("S97 只換私鑰本體 → 擋、報 id_rsa 第 1 到最後一行 [private-key]、有指紋", rc == 1 and len(hl) == 1 and "id_rsa" in hl[0]
          and f"第 1 到 {n_lines} 行" in hl[0] and "private-key" in hl[0] and len(_ss_fps(out)) == 1, f"rc={rc} {out[-500:]}")
    argv = dc[0]["argv"] if dc else []
    check("S97 補掃的叫法:dir 子指令、--redact、--ignore-gitleaks-allow、-i 在暫存資料夾、專屬離開碼 7、-c 在暫存資料夾、來源不在專案裡",
          argv[:1] == ["dir"] and "--redact" in argv and "--ignore-gitleaks-allow" in argv and str(root) not in (_ss_arg(dc[0], "-c") or str(root)) and _ss_arg(dc[0], "--exit-code") == "7"
          and str(root) not in (_ss_arg(dc[0], "-i") or str(root)) and str(root) not in dc[0].get("src", str(root)), str(argv))
    # 只改私鑰範圍外的一行:補掃照樣報那把沒動的私鑰,但它不碰這次新增的行 → 不算
    root = _ss_repo("block")
    _ss_commit(root, {"both.txt": "x = 1\n" + key}, "key already there")
    _nh_git(root, "push", "-q", "origin", "feat")
    c = _ss_commit(root, {"both.txt": "x = 2\n" + key}, "edit line 1")
    _ss_plan(helper, scanned=1, dir={"hits": [_ss_hit(c, "both.txt", 2, n_lines + 1, rule="private-key")]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S97 只改私鑰範圍外的第 1 行 → 補掃報的那把沒動的不算、乾淨", rc == 0 and "秘密掃描:乾淨" in out and len(_ss_calls(helper, "dir")) == 1,
          f"rc={rc} {out[-400:]}")
    # 提交模式已經報了同一筆:補掃不重複
    root = _ss_repo("block")
    _ss_commit(root, {"k.pem": "x\n"}, "file")
    _nh_git(root, "push", "-q", "origin", "feat")
    c = _ss_commit(root, {"k.pem": key}, "whole key")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "k.pem", 1, n_lines, rule="private-key")],
             dir={"hits": [_ss_hit(c, "k.pem", 1, n_lines, rule="private-key")]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S97 提交模式與補掃報同一筆 → 只列一筆", rc == 1 and len(_ss_hit_lines(out)) == 1 and "有 1 筆命中" in out, f"rc={rc} {out[-400:]}")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "k.pem", 2, n_lines, rule="private-key")],
             dir={"hits": [_ss_hit(c, "k.pem", 1, n_lines, rule="private-key")]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S97 提交模式報第 2 到最後一行、補掃報第 1 到最後一行(範圍重疊、指紋不同)→ 只列提交模式那一筆",
          rc == 1 and len(_ss_hit_lines(out)) == 1 and f"第 2 到 {n_lines} 行" in _ss_hit_lines(out)[0], f"rc={rc} {out[-400:]}")
    # 補掃工具的輸出有錯誤行(離開碼照樣 0)→ 沒掃
    _ss_plan(helper, scanned=1, dir={"rc": 0, "stderr": ["9:05AM ERR boom"]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S97 補掃的輸出有錯誤行、離開碼 0 → 沒掃、離開碼 1、不說乾淨", rc == 1 and "沒掃" in out and "乾淨" not in out, f"rc={rc} {out[-400:]}")
    _ss_plan(helper, scanned=1, dir={"rc": 2})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S97 補掃以離開碼 2 結束、沒有錯誤行 → 沒掃、離開碼 1、不說乾淨", rc == 1 and "沒掃" in out and "乾淨" not in out, f"rc={rc} {out[-400:]}")
    # 補掃工具出錯 → 沒掃
    _ss_plan(helper, scanned=1, dir={"rc": 2, "stderr": ["12:07PM FTL boom"]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S97 補掃工具以離開碼 2 結束 → 沒掃、離開碼 1、不說乾淨", rc == 1 and "沒掃" in out and "乾淨" not in out, f"rc={rc} {out[-400:]}")
    # 只新增檔 → 沒有片段,只放探針
    root = _ss_repo("block")
    _ss_commit(root, {"new.txt": "n\n"}, "add only")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    dc = _ss_calls(helper, "dir")
    check("S97 ★對照★ 只新增檔 → 乾淨、補掃那一次沒有片段、只有探針", rc == 0 and "秘密掃描:乾淨" in out and len(dc) == 1 and dc[0]["files"] == []
          and len(dc[0]["probes"]) > 1, f"rc={rc} {out[-300:]}")
    if _ss_real():
        root = _ss_repo("block")
        _ss_commit(root, {"id_rsa": _SS_PEM_BEG + "\nPLACEHOLDER\n" + _SS_PEM_END + "\n"}, "placeholder")
        _nh_git(root, "push", "-q", "origin", "feat")
        _ss_commit(root, {"id_rsa": _ss_pem(20)}, "swap body")
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        hl = _ss_hit_lines(out)
        check("S97 真 gitleaks:只換私鑰本體 → 擋、報 id_rsa [private-key]", rc == 1 and len(hl) == 1 and "id_rsa" in hl[0] and "private-key" in hl[0],
              f"rc={rc} {out[-500:]}")
        root = _ss_repo("block")
        _ss_commit(root, {"both.txt": "x = 1\n" + key}, "key already there")
        _nh_git(root, "push", "-q", "origin", "feat")
        _ss_commit(root, {"both.txt": "x = 2\n" + key}, "edit line 1")
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        check("S97 真 gitleaks:只改私鑰範圍外的一行 → 乾淨(沒動的那把不重報)", rc == 0 and "秘密掃描:乾淨" in out, f"rc={rc} {out[-400:]}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")


def t_secret_scan_pem_single_line_extended():
    """[S98] 工具把多行私鑰報成只有第 1 行(檔尾沒換行時實測如此)→ 指紋範圍延伸到對應的 END 行:同一路徑先後兩把不同的私鑰指紋不同、訊息寫到 END 那一行;
    找不到 END → 取到檔尾(最後一行換掉指紋就變);不是 PEM 開頭的單行命中照舊只算那一行。預期值表 S98 三列。
    應抓到的錯:只雜湊 BEGIN 那一行,兩把不同的鑰匙同一個指紋、放行假的就放過真的(代碼審 r1 b1)。"""
    helper = _ss_helper()
    root = _ss_repo("block")
    ka_body, kb_body = _ss_pem(13, nl=False), _ss_pem(13, nl=False)
    ka = _ss_commit(root, {"k.pem": ka_body}, "key a")
    _ss_commit(root, rm=["k.pem"], msg="drop")
    kb = _ss_commit(root, {"k.pem": kb_body}, "key b")
    n = ka_body.count("\n") + 1
    _ss_plan(helper, scanned=3, hits=[_ss_hit(ka, "k.pem", 1, rule="private-key"), _ss_hit(kb, "k.pem", 1, rule="private-key")])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    hl = _ss_hit_lines(out)
    check("S98 兩把檔尾沒換行的私鑰、工具都報第 1 行 → 兩個不同的指紋", rc == 1 and len(_ss_fps(out)) == 2, f"rc={rc} {_ss_fps(out)} {out[-300:]}")
    check(f"S98 訊息寫成第 1 到 {n} 行", len(hl) == 2 and all(f"第 1 到 {n} 行" in ln for ln in hl), str(hl))
    check("S98 命中清單後面講放行檔會進版控、秘密要先撤銷或換掉(代碼審 r1 s4)", "放行檔會提交進版控" in out and "撤銷或換掉" in out, out[-400:])
    root = _ss_repo("block")
    head = _SS_PEM_BEG + "\n" + "".join(f"row{i}\n" for i in range(5))
    c1 = _ss_commit(root, {"half.pem": head + "tail-one\n"}, "no end")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c1, "half.pem", 1, rule="private-key")])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    f1 = _ss_fps(out)
    c2 = _ss_commit(root, {"half.pem": head + "tail-two\n"}, "no end 2")
    _ss_plan(helper, scanned=2, hits=[_ss_hit(c2, "half.pem", 1, rule="private-key")])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S98 找不到 END → 取到檔尾:只換最後一行,指紋就變", len(f1) == 1 and len(_ss_fps(out)) == 1 and f1 != _ss_fps(out)
          and "第 1 到 7 行" in "\n".join(_ss_hit_lines(out)), f"{f1} {_ss_fps(out)} {_ss_hit_lines(out)}")
    root = _ss_repo("block")
    c = _ss_commit(root, {"a.env": f'k = "{_ss_tok()}"\nother\n'}, "one line")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "a.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S98 ★對照★ 不是 PEM 開頭的單行命中 → 照舊寫第 1 行", rc == 1 and "第 1 行" in "\n".join(_ss_hit_lines(out)), out[-300:])
    root = _ss_repo("block")
    one = _SS_PEM_BEG + " abc " + _SS_PEM_END + "\nmid\n" + _ss_pem(5)
    c = _ss_commit(root, {"one.pem": one}, "one-line key then a full key")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "one.pem", 1, rule="private-key")])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    hl = _ss_hit_lines(out)
    check("S98 ★對照★ BEGIN 與 END 在同一行 → 不往下延伸到後面那把的 END,照舊寫第 1 行",
          rc == 1 and len(hl) == 1 and "第 1 行" in hl[0] and "第 1 到" not in hl[0], str(hl))
    if _ss_real():
        root = _ss_repo("block")
        _ss_commit(root, {"k.pem": _ss_pem(13, nl=False)}, "key a")
        _ss_commit(root, rm=["k.pem"], msg="drop")
        _ss_commit(root, {"k.pem": _ss_pem(13, nl=False)}, "key b")
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        check("S98 真 gitleaks:兩把檔尾沒換行的私鑰 → 兩個不同的指紋", rc == 1 and len(_ss_fps(out)) == 2, f"rc={rc} {_ss_fps(out)} {out[-400:]}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")


def _ss_remote_cfg(root, name, url):
    """直接寫設定建一個遠端(不走 git remote add):新版 git(實測 2.56.1)的 remote add 會拒絕跟既有遠端名互為「名稱加斜線」前綴的名字
    (fatal: remote name 'team' is a superset of existing remote 'team/old'),舊版 git 建的或手改設定的專案照樣會有這種狀態。"""
    for k, v in ((f"remote.{name}.url", str(url)), (f"remote.{name}.fetch", f"+refs/heads/*:refs/remotes/{name}/*")):
        r = _nh_git(root, "config", k, v)
        if r.returncode != 0:
            raise AssertionError(f"git config {k} 失敗:{r.stderr[:200]}")


def t_secret_scan_remote_name_with_slash():
    """[S99] 遠端名互為「名稱加斜線」的前綴(team 與 team/old,兩個方向都算)→ 不信遠端追蹤分支、改走只排除遠端舊值那一條、訊息點名另一個遠端名:
    推去 team 時 team/old 已有的提交照掃、擋;推去 team/old 時、帶權杖的提交只在 team 的 old/x 分支上 → 照掃、擋;遠端名只是字首相同、
    不帶斜線(team 與 team-old)→ 照常信追蹤分支,log 參數是 `--not --remotes=team`。預期值表 S99 三列。
    應抓到的錯:只剔掉一個方向(第 1 輪只修了推去較短名的那一邊,推去 team/old 時 team 的 old/x 被當成 team/old 已有、無聲少掃;代碼審 r2 s1、q2);
    用 --remotes=team 吃到 team/old 的追蹤分支(代碼審 r1 q2)。"""
    helper = _ss_helper()
    root = _ss_repo("block")
    _ss_remote_cfg(root, "team/old", _ss_bare())
    _ss_remote_cfg(root, "team", _ss_bare())
    _nh_git(root, "push", "-q", "team", "main")
    _nh_git(root, "fetch", "-q", "team")
    c, _tok = _ss_leak(root, "leak.env")
    _nh_git(root, "push", "-q", "team/old", "feat")
    _nh_git(root, "fetch", "-q", "team/old")
    check("★前置★ S99 兩個遠端都建起來了(git remote 列得出 team 與 team/old)",
          {"team", "team/old"} <= set(_nh_git(root, "remote").stdout.split()), _nh_git(root, "remote").stdout)
    pat = _nh_git(root, "rev-list", "--count", "HEAD", "--not", "--remotes=team").stdout.strip()
    check("★前置★ S99 git 的 --remotes=team 把 team/old 的追蹤分支也算進去(數到 0 筆)", pat == "0"
          and _ss_sha(root, "refs/remotes/team/old/feat") == c, pat)
    _ss_plan(helper, scanned=2, hits=[_ss_hit(c, "leak.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, remote="team"), helper=helper)
    lo = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
    check("S99 推去 team(另有 team/old)→ 擋、報 leak.env、訊息點名 team/old 互為前綴、沒拿追蹤分支排除",
          rc == 1 and any("leak.env" in ln for ln in _ss_hit_lines(out)) and "team/old" in out and "互為" in out and "沒拿遠端追蹤分支排除" in out,
          f"rc={rc} {out[:500]}")
    check("S99 推去 team 的 log 參數沒有 --remotes", bool(lo) and "--remotes" not in lo, lo)

    root = _ss_repo("block")
    _ss_remote_cfg(root, "team", _ss_bare())
    _ss_remote_cfg(root, "team/old", _ss_bare())
    for r in ("team", "team/old"):
        _nh_git(root, "push", "-q", r, "main")
    c, _tok = _ss_leak(root, "leak.env")
    _nh_git(root, "push", "-q", "team", "feat:refs/heads/old/x")      # 帶權杖的提交只上了 team 的 old/x 分支
    for r in ("team", "team/old"):
        _nh_git(root, "fetch", "-q", r)
    pat = _nh_git(root, "rev-list", "--count", "HEAD", "--not", "--remotes=team/old").stdout.strip()
    check("★前置★ S99 反方向:team 的 old/x 落在 refs/remotes/team/old/x,--remotes=team/old 把它算成 team/old 已有(數到 0 筆)",
          pat == "0" and _ss_sha(root, "refs/remotes/team/old/x") == c, pat)
    _ss_plan(helper, scanned=2, hits=[_ss_hit(c, "leak.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, remote="team/old"), helper=helper)
    check("S99 推去 team/old、權杖只在 team 的 old/x → 照掃、擋、訊息點名 team 互為前綴",
          rc == 1 and any("leak.env" in ln for ln in _ss_hit_lines(out)) and "遠端叫 team," in out and "互為" in out, f"rc={rc} {out[:500]}")
    if _ss_real():
        rc, out = _ss_run(root, *_ss_push(root, remote="team/old"), real=True)
        check("S99 真 gitleaks:推去 team/old、權杖只在 team 的 old/x → 擋、報 leak.env", rc == 1 and any("leak.env" in ln for ln in _ss_hit_lines(out)),
              f"rc={rc} {out[-400:]}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")

    root = _ss_repo("block")
    _nh_git(root, "remote", "add", "team", str(_ss_bare()))
    _nh_git(root, "remote", "add", "team-old", str(_ss_bare()))
    _nh_git(root, "push", "-q", "team", "main")
    c, _tok = _ss_leak(root, "leak.env")
    _nh_git(root, "push", "-q", "team-old", "feat")
    for r in ("team", "team-old"):
        _nh_git(root, "fetch", "-q", r)
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "leak.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, remote="team"), helper=helper)
    lo = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
    check("S99 ★對照★ team 與 team-old(字首相同、不帶斜線)→ 照常信追蹤分支:要掃 1 筆、擋、log 參數以 --not --remotes=team 排除",
          rc == 1 and _ss_n(out) == 1 and lo.endswith(f"{c} --not --remotes=team") and "互為" not in out, f"rc={rc} {lo} {out[:300]}")


def t_secret_scan_fingerprint_linear():
    """[S100] 算指紋的工作量跟命中數成線性:每一筆命中的檔名只轉一次位元組、每一支檔只切一次行;算指紋的途中超過時間上限 → 沒掃(逾時)。
    預期值表 S100 三列。應抓到的錯:每筆命中都從頭掃那筆提交的整份檔案清單、每筆命中都把整支檔重切一次(一筆提交四萬支檔要九十秒,
    超過上限照算不停;代碼審 r1 r1)。"""
    import time as _t
    m = _load_lumos_module()
    calls = {"enc": 0, "split": 0}

    class _S(str):
        def encode(self, *a, **k):
            calls["enc"] += 1
            return str.encode(self, *a, **k)

    class _B(bytes):
        def split(self, *a, **k):
            calls["split"] += 1
            return bytes.split(self, *a, **k)
    n = 3000
    commit = "c" * 40
    files = {commit: [(f"f{i:05d}.txt".encode(), f"{i:040x}", b"100644", "0" * 40) for i in range(n)]}
    hits = [{"rule": "r", "file": _S(f"f{i:05d}.txt"), "start": 1, "end": 1, "commit": commit} for i in range(n)]
    big = _B(b"".join(b"k%d = x\n" % j for j in range(n)))
    hits += [{"rule": "r", "file": _S("f00000.txt"), "start": j + 1, "end": j + 1, "commit": commit} for j in range(n)]
    real = m._nodehome_cat_blobs_capped

    def fake(_root, specs, *a, **k):
        return [big if s == f"{0:040x}" else _B(b"k = x\n") for s in specs]
    m._nodehome_cat_blobs_capped = fake
    try:
        blobs = m._ss_read_blobs("/nonexistent", hits, files, _t.monotonic() + 600)
        m._ss_fingerprints(hits, blobs, {}, _t.monotonic() + 600)
    finally:
        m._nodehome_cat_blobs_capped = real
    check("S100 6000 筆命中、3000 支檔:檔名轉位元組的次數不超過命中數的兩倍", calls["enc"] <= 2 * len(hits), str(calls))
    check("S100 切行的次數不超過被命中的檔數(3000 支)", calls["split"] <= n, str(calls))
    check("S100 每一筆都有指紋", all(h.get("key") for h in hits), str([h for h in hits if not h.get("key")][:2]))
    real_fp = m._ss_fp

    def slow_fp(*a, **k):
        _t.sleep(0.01)
        return real_fp(*a, **k)
    m._ss_fp = slow_fp
    m._nodehome_cat_blobs_capped = fake
    few = [dict(h) for h in hits[:300]]
    try:
        dl = _t.monotonic() + 0.5
        blobs = m._ss_read_blobs("/nonexistent", few, files, dl)
        try:
            m._ss_fingerprints(few, blobs, {}, dl)
            got = None
        except m._SsNotScanned as e:
            got = e
    finally:
        m._ss_fp = real_fp
        m._nodehome_cat_blobs_capped = real
    check("S100 算指紋途中超過時間上限(300 筆各 10 毫秒、上限 0.5 秒)→ 沒掃、標成逾時", got is not None and got.timed_out, repr(got))


def t_secret_scan_scope_timeout_is_timeout():
    """[S102] 算要掃哪些提交的每一個 git 查詢(列遠端、問網址、查追蹤分支、問淺層邊界檔、解遠端舊值)都不帶共用預算的截止時間(各自用交給它的上限 each),
    失敗時沒掃、不標逾時;一次推送前面用掉的秒數只剩不到一毫秒、這個 ref 又要叫工具時,訊息講「逾時」與上限、狀態檔記逾時、治理帳的原因是 timeout。
    預期值表 S102 三列。應抓到的錯:算範圍的 git 查詢吃共用預算(沒東西要掃的 ref 被時間用完擋下;代碼審 r3 乙組);
    要叫工具時時間用完被說成 git 壞掉、狀態檔不記逾時,後面的 ref 照樣各試一次(代碼審 r1 g1)。"""
    import json as _j
    m = _load_lumos_module()
    root = _ss_repo("block")
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    tip = _ss_sha(root)
    real = m._lens_git
    seen = []

    def spy(repo_root, *args, timeout=20, **kw):
        seen.append((args[:2], timeout))
        return real(repo_root, *args, timeout=timeout, **kw)
    m._lens_git = spy
    try:
        m._ss_scope(str(root), tip, remote="origin", pushed_ref="refs/heads/feat", old="0" * 40, each=31)
        _nh_git(root, "config", "remote.origin.pushurl", str(root / "elsewhere"))     # 推送網址跟抓取的不同 → 不信追蹤分支、去解遠端舊值
        m._ss_scope(str(root), tip, remote="origin", pushed_ref="refs/heads/feat", old=_ss_sha(root, "main"), each=31)
    finally:
        m._lens_git = real
        _nh_git(root, "config", "--unset", "remote.origin.pushurl")
    check("★前置★ S102 算範圍時問了遠端、網址、追蹤分支、淺層邊界檔、遠端舊值", {a[:1] for a, _d in seen} >= {("remote",), ("rev-parse",)}
          and ("rev-parse", "--verify") in {a for a, _d in seen} and len(seen) >= 8, str(seen))
    check("S102 算範圍的每一個 git 查詢都拿交給它的上限(不是共用預算剩下的秒數)", all(d == 31 for _a, d in seen), str(seen))
    for key in (("remote",), ("remote", "get-url"), ("rev-parse", "-q"), ("rev-parse", "--git-path")):
        def fake(repo_root, *args, timeout=20, _key=key, **kw):
            if tuple(args[:len(_key)]) == _key and (len(_key) > 1 or len(args) == 1 or _key[0] != "remote"):
                return None
            return real(repo_root, *args, timeout=timeout, **kw)
        m._lens_git = fake
        try:
            m._ss_scope(str(root), tip, remote="origin", pushed_ref="refs/heads/feat", old="0" * 40)
            got = None
        except m._SsNotScanned as e:
            got = e
        finally:
            m._lens_git = real
        check(f"S102 {' '.join(key)} 失敗 → 沒掃、不標逾時", got is not None and got.timed_out is False, repr(got and (got.why, got.timed_out)))
    budget = 6
    _ss_cfg_write(root, {"secret_scan": {"gate": "block", "budget_sec": budget}})
    _ss_commit(root, {"b.txt": "b\n"}, "cfg")
    sd = Path(tempfile.mkdtemp(prefix="gctl-ss-state-"))
    st = sd / "st.json"
    st.write_text(_j.dumps({"tips": [], "used": budget - 0.0005, "timed_out": False}), encoding="utf-8")
    helper = _ss_helper()
    rc, out = _ss_run(root, *_ss_push(root, state=st), helper=helper)
    d = _j.loads(st.read_text(encoding="utf-8")) if st.is_file() else {}
    ev = [e for _b, e in _ss_gov(root, "not-scanned", "repo")]
    check("S102 只剩不到一毫秒 → 沒掃、離開碼 1、訊息含「逾時」與「上限」", rc == 1 and "沒掃" in out and "逾時" in out and "上限" in out,
          f"rc={rc} {out[:400]}")
    check("S102 狀態檔記下逾時", d.get("timed_out") is True, str(d))
    check("S102 治理帳那一筆的原因是 timeout", len(ev) == 1 and ev[0].get("reason") == "timeout", str(ev))


def t_secret_scan_budget_hint_only_when_slow():
    """[S103] 沒掃的原因跟時間無關(工具輸出有錯誤行、工具以離開碼 2 結束)→ 出路不提 budget_sec;逾時、同一次推送的時間已經用完 → 才提。
    預期值表 S103 兩列。應抓到的錯:不管什麼原因都叫人把上限調高(調了也沒用;代碼審 r1 k4)。"""
    import json as _j
    root, helper = _ss_repo("block"), _ss_helper()
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _ss_plan(helper, stderr=["9:05AM ERR boom"] + _ss_err(1), rc=0)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("★前置★ S103 錯誤行 → 沒掃", rc == 1 and "沒掃" in out and "錯誤行" in out, f"rc={rc} {out[:300]}")
    check("S103 工具輸出有錯誤行 → 出路沒有 budget_sec", "budget_sec" not in out, out[-500:])
    _ss_plan(helper, scanned=1, rc=2)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S103 工具以離開碼 2 結束 → 沒掃、出路沒有 budget_sec", rc == 1 and "沒掃" in out and "budget_sec" not in out, f"rc={rc} {out[-500:]}")
    root = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": 1}})
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _ss_plan(helper, scanned=1, sleep=30)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S103 ★對照★ 逾時 → 出路有 budget_sec", rc == 1 and "逾時" in out and "budget_sec" in out, f"rc={rc} {out[-500:]}")
    st = Path(tempfile.mkdtemp(prefix="gctl-ss-state-")) / "st.json"
    st.write_text(_j.dumps({"tips": [], "used": 0.0, "timed_out": True}), encoding="utf-8")
    rc, out = _ss_run(root, *_ss_push(root, state=st), helper=helper)
    check("S103 同一次推送的時間已經用完 → 出路有 budget_sec", rc == 1 and "時間已經用完" in out and "budget_sec" in out, f"rc={rc} {out[-500:]}")


def t_secret_scan_budget_sec_upper_bound():
    """[S104] budget_sec 超過一天(86400 秒)→ 設定讀不懂、訊息講上限,不是 lumos 內部錯誤;剛好 86400 → 照常掃。預期值表 S104 兩列。
    應抓到的錯:很大的整數一路傳到等待程序那一步才溢位,訊息指錯方向(代碼審 r1 b2)。"""
    helper = _ss_helper()
    for big in (86401, 99999999999, 10 ** 400):
        root = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": big}})
        _ss_commit(root, {"a.txt": "a\n"}, "a")
        _ss_plan(helper, scanned=1)
        rc, out = _ss_run(root, *_ss_push(root), helper=helper)
        check(f"S104 budget_sec 是 {str(big)[:12]}… → 沒掃(設定讀不懂)、訊息有 budget_sec 與 86400、沒有「內部錯誤」",
              rc == 1 and "budget_sec" in out and "86400" in out and "內部錯誤" not in out and _ss_calls(helper, None) == [], f"rc={rc} {out[:400]}")
    root = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": 86400}})
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S104 ★對照★ budget_sec 是 86400 → 乾淨", rc == 0 and "秘密掃描:乾淨" in out, f"rc={rc} {out[-300:]}")


def t_secret_scan_tool_memory_cap():
    """[S105] 工具的常駐記憶體超過上限 → 收掉工具、沒掃、離開碼 1、訊息講記憶體,不等到時間上限;補掃那一次叫工具(資料夾模式)也一樣。
    預期值表 S105 兩列。應抓到的錯:秘密掃描沒接等待迴圈的記憶體輪詢,大檔讓工具吃掉幾 GB(代碼審 r1 r3);
    補掃那一次的記憶體上限拿掉、測試照綠(代碼審 r2 g2、k1)。"""
    import time as _t
    m = _load_lumos_module()
    root, helper = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": 60}}), _ss_helper()
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _ss_plan(helper, scanned=1, sleep=45)
    m._SS_RSS_MAX = 1
    args = _ss_push(root)
    t0 = _t.monotonic()
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
    took = _t.monotonic() - t0
    pids = [c["pid"] for c in _ss_calls(helper)]
    check("S105 記憶體上限 1 位元組 → 沒掃、離開碼 1、訊息含「記憶體」", rc == 1 and "沒掃" in out and "記憶體" in out, f"rc={rc} {out[:400]}")
    # wall-ok 逾時 正常3 壞了45:工具睡 45 秒
    check("S105 沒等到工具睡完(45 秒)", took < 25, f"{took:.1f}s")
    check("S105 工具的程序已不在", bool(pids) and all(_ss_pid_reaped_gone(p) for p in pids), str(pids))
    # 補掃那一次:只對資料夾模式的程序量記憶體(提交模式那一次照常跑完),上限 1 位元組
    m = _load_lumos_module()
    root = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": 60}})
    _ss_commit(root, {"id_rsa": _SS_PEM_BEG + "\nPLACEHOLDER\n" + _SS_PEM_END + "\n"}, "placeholder")
    _nh_git(root, "push", "-q", "origin", "feat")
    _ss_commit(root, {"id_rsa": _ss_pem(20)}, "swap body")
    _ss_plan(helper, scanned=1, dir={"sleep": 45})
    m._SS_RSS_MAX = 1
    real_over = m._ss_rss_over
    m._ss_rss_over = lambda proc: list(proc.args)[1:2] == ["dir"] and real_over(proc)
    args = _ss_push(root)
    t0 = _t.monotonic()
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
    took = _t.monotonic() - t0
    dpids = [c["pid"] for c in _ss_calls(helper, "dir")]
    check("★前置★ S105 補掃:提交模式那一次跑完了、補掃被叫了一次", len(_ss_calls(helper)) == 1 and len(dpids) == 1, str(_ss_calls(helper, None)))
    check("S105 補掃那一次記憶體超過 → 沒掃、離開碼 1、訊息含「補掃」與「記憶體」、沒等到它睡完",
          # wall-ok 逾時 正常5 壞了45:補掃那一次工具睡 45 秒
          rc == 1 and "沒掃" in out and "補掃" in out and "記憶體" in out and took < 25, f"rc={rc} {took:.1f}s {out[:400]}")
    check("S105 補掃的程序已不在", bool(dpids) and all(_ss_pid_reaped_gone(p) for p in dpids), str(dpids))


def t_ss_pid_gone_reaps_zombie():
    """_ss_pid_gone 對「這個測試程序自己開、Popen 物件已丟、被殺掉」的子程序判消失(先收殭屍);還活著的子程序照判還在。
    應抓到的錯:拿掉 waitpid 那一步——殭屍讓 kill(pid, 0) 成功,等滿 wait 判成還在(證據包測試在機器忙時偶發紅)。"""
    import os as _os
    import signal as _sig
    p = subprocess.Popen(["sleep", "30"], start_new_session=True)
    pid = p.pid
    del p                                   # 還活著時丟掉 Popen,進 subprocess._active,不會自己被收
    try:
        check("★前置★ 子程序還活著時判還在", not _ss_pid_gone(pid, wait=0.3), str(pid))
        _os.killpg(pid, _sig.SIGKILL)
        check("被殺掉、沒人收的子程序判消失", _ss_pid_gone(pid, wait=3.0), str(pid))
    finally:
        try:
            _os.killpg(pid, _sig.SIGKILL)
        except OSError:
            pass
        try:
            _os.waitpid(pid, 0)
        except ChildProcessError:
            pass


def _ss_pid_reaped_gone(pid, wait=5.0):
    """同 _ss_pid_gone(先收殭屍再看在不在);保留這個名字給既有呼叫點。"""
    return _ss_pid_gone(pid, wait)


def t_secret_scan_interrupt_kills_tool():
    """[S106] 等工具的期間被 Ctrl-C 打斷(等待迴圈裡丟 KeyboardInterrupt)→ 工具的程序被收掉、暫存資料夾已刪、例外照樣往外丟。預期值表 S106。
    應抓到的錯:等待迴圈的例外分支沒收工具(收尾時它已經從登記表拿掉,外層收不到,變成沒人管的程序;代碼審 r1 c1)。"""
    import os as _os
    import time as _t
    m = _load_lumos_module()
    root, helper = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": 60}}), _ss_helper()
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _ss_plan(helper, scanned=1, sleep=30)
    real_spawn = m._lint_spawn

    def spawn(*a, **k):
        p = real_spawn(*a, **k)
        argv = k.get("argv") or []
        if p is not None and len(argv) > 1 and argv[1] == "git":
            real_wait = p.wait
            once = []

            def wait(timeout=None):
                if timeout is not None and not once:
                    once.append(1)
                    t0 = _t.monotonic()
                    while not _ss_calls(helper) and _t.monotonic() - t0 < 20:
                        _t.sleep(0.05)
                    raise KeyboardInterrupt
                return real_wait() if timeout is None else real_wait(timeout=timeout)
            p.wait = wait
        return p
    m._lint_spawn = spawn
    args = _ss_push(root)
    try:
        _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
        got = None
    except KeyboardInterrupt:
        got = "kbd"
    finally:
        m._lint_spawn = real_spawn
    calls = _ss_calls(helper)
    rep = (calls or [{}])[0].get("report") or ""
    check("★前置★ S106 假工具開起來了、Ctrl-C 往外丟", bool(calls) and got == "kbd", f"{got} {len(calls)}")
    check("S106 假工具的程序已不在", bool(calls) and all(_ss_pid_reaped_gone(c["pid"]) for c in calls), str([c["pid"] for c in calls]))
    check("S106 暫存資料夾已刪", bool(rep) and not _os.path.exists(_os.path.dirname(rep)), rep)


def t_secret_scan_sighup_restored():
    """[S107] 工具階段結束後 SIGHUP 還原成進來之前的樣子(自訂的處理器、預設動作);進來時是忽略(用 nohup 起的)→ 不接管、出去時照樣是忽略;
    用 nohup 起的 lumos 在掃描中收到 SIGHUP → 照常掃完。預期值表 S107 三列。
    應抓到的錯:收尾沒還原(之後的列印階段收到 SIGHUP 變成離開碼 3、掛鉤當成沒檢查而放行)、nohup 也接管(斷線就被殺;代碼審 r1 c2、c3)。"""
    import signal as _sig
    import subprocess as sp
    import time as _t
    if not hasattr(_sig, "SIGHUP"):
        raise _SrcOnly("沒有 SIGHUP 的平台,這段沒驗到")
    m = _load_lumos_module()
    saved = _sig.getsignal(_sig.SIGHUP)

    def mine(_s, _f):
        pass
    try:
        for label, before in (("自訂的處理器", mine), ("預設動作", _sig.SIG_DFL), ("忽略", _sig.SIG_IGN)):
            _sig.signal(_sig.SIGHUP, before)
            m._lint_wt_begin(abort_msg="中止")
            during = _sig.getsignal(_sig.SIGHUP)
            m._lint_wt_end()
            after = _sig.getsignal(_sig.SIGHUP)
            want_during = _sig.SIG_IGN if before is _sig.SIG_IGN else m._lint_wt_on_term
            check(f"S107 進來時是{label} → 工具階段{'不接管' if before is _sig.SIG_IGN else '接管'}、出去時還原成{label}",
                  during == want_during and after == before, f"{during} {after}")
    finally:
        _sig.signal(_sig.SIGHUP, saved)
    root, helper = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": 60}}), _ss_helper()
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _ss_plan(helper, scanned=1, sleep=2)
    p = sp.Popen([sys.executable, GRAPHCTL, "secret-scan", *_ss_push(root), "--repo", str(root)], cwd=str(root), stdout=sp.PIPE, stderr=sp.PIPE,
                 text=True, env=_ss_env(helper), preexec_fn=lambda: _sig.signal(_sig.SIGHUP, _sig.SIG_IGN))
    t0 = _t.monotonic()
    while _t.monotonic() - t0 < 60 and not _ss_calls(helper) and p.poll() is None:
        _t.sleep(0.05)
    check("★前置★ S107 假工具開起來了", bool(_ss_calls(helper)) and p.poll() is None, f"poll={p.poll()}")
    p.send_signal(_sig.SIGHUP)
    try:
        so, se = p.communicate(timeout=30)
    except sp.TimeoutExpired:
        p.kill()
        so, se = p.communicate()
    check("S107 用 nohup 起的 lumos 收到 SIGHUP → 照常掃完、乾淨、離開碼 0", p.returncode == 0 and "秘密掃描:乾淨" in (so + se),
          f"rc={p.returncode} {(so + se)[-300:]}")


def t_secret_scan_line_out_of_range_no_key():
    """[S108] 工具報的行號超出那支檔的行數 → 那一筆照擋、寫「算不出指紋:行號超出檔案」、不給放行指令。預期值表 S108。
    應抓到的錯:不檢查行號範圍,拿空的那幾行算出一個指紋、印出放行指令(放行了一個什麼都沒綁的指紋;代碼審 r1 c4)。"""
    root, helper = _ss_repo("block"), _ss_helper()
    c = _ss_commit(root, {"one.env": f'k = "{_ss_tok()}"\n'}, "one line")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "one.env", 99)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S108 行號 99、檔只有 1 行 → 擋、寫「行號超出檔案」、沒有放行指令、沒有指紋", rc == 1 and "行號超出檔案" in out
          and "lumos lint-waive" not in out and _ss_fps(out) == [], f"rc={rc} {out[-400:]}")


def _ss_fast_import(root, text):
    """git fast-import 一次造大量提交(大輸入案例用;比逐筆 git commit 快兩個數量級)。"""
    import subprocess as sp
    r = sp.run(["git", "-C", str(root), "fast-import", "--quiet"], input=text.encode("utf-8"), capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")[-400:]


def _ss_fi_commit(ref, msg, frm=None, files=()):
    """fast-import 的一筆提交:ref、訊息、上一筆(提交編號或 None)、[(路徑, 內容)]。"""
    body = "".join(f"M 100644 inline {p}\ndata {len(c.encode())}\n{c}\n" for p, c in files)
    return (f"commit {ref}\ncommitter t <t@t.t> 1700000000 +0000\ndata {len(msg.encode())}\n{msg}\n"
            + (f"from {frm}\n" if frm else "") + body + "\n")


def t_secret_scan_tracking_refs_constant_args():
    """[S109] 要推去的遠端在本機有 30000 條各指到不同提交的追蹤分支時,推一筆乾淨的新提交 → 照常判乾淨、離開碼 0(不被參數長度擋成沒掃);
    交給工具的 log 參數跟只有 1 條追蹤分支時一字不差(以 --not --remotes=origin 排除,不逐條列編號)。預期值表 S109 兩列。
    應抓到的錯:逐條列追蹤分支的編號,參數長度跟分支數成正比,macOS 約兩萬條、Linux 約三千條就超過系統上限,每次推送都被擋成沒掃
    (代碼審 r2 r1、c1、b1、q3、g3、k3;第 1 輪 q2 的修法)。"""
    helper = _ss_helper()
    root = _ss_repo("block")
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    lo1 = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
    check("★前置★ S109 只有 1 條追蹤分支時:乾淨、離開碼 0、log 參數以 --not --remotes=origin 排除", rc == 0 and "秘密掃描:乾淨" in out
          and lo1.endswith("--not --remotes=origin"), f"rc={rc} {lo1} {out[-300:]}")
    _ss_fast_import(root, "".join(_ss_fi_commit(f"refs/remotes/origin/b{i}", f"b{i}") for i in range(30000)))
    n_refs = len(_nh_git(root, "for-each-ref", "refs/remotes/origin/").stdout.splitlines())
    check("★前置★ S109 造好 30000 條以上各指到不同提交的追蹤分支", n_refs >= 30000, str(n_refs))
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    lo2 = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
    check("S109 30000 條追蹤分支 → 照常判乾淨、離開碼 0", rc == 0 and "秘密掃描:乾淨" in out and "沒掃" not in out, f"rc={rc} {out[:400]}")
    check("S109 log 參數跟只有 1 條時一字不差(長度不隨追蹤分支數成長)", lo2 == lo1, f"{len(lo1)} / {len(lo2)}")


def t_secret_scan_too_long_not_timeout():
    """[S110] 列要掃的提交、算每筆改了哪些檔的 git 各帶 git 查詢的固定上限;還沒到上限就沒有回結果(開不起來,例如參數太長)→ 沒掃,訊息講開不起來與
    「參數太長」、寫明「不是逾時」、不標逾時;超過固定上限才沒回結果 → 沒掃、講超過幾秒、不標逾時(這一步不吃共用預算);開工具時系統說參數太長 → 沒掃,訊息講參數太長、不講逾時。
    預期值表 S110 三列。應抓到的錯:參數太長被說成「逾時或跑不起來」,人照出路去調 budget_sec 也沒用(代碼審 r2 c1)。"""
    import time as _t
    m = _load_lumos_module()
    root = _ss_repo("block")
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    tip = _ss_sha(root)
    real = m._lens_git
    m._SS_GIT_EACH = 0.4
    for sub in ("rev-list", "diff-tree"):
        for late in (False, True):
            given = []

            def fake(repo_root, *args, _sub=sub, _late=late, timeout=None, **kw):
                if args[:1] == (_sub,):
                    given.append(timeout)
                    t_end = _t.monotonic() + 0.45
                    while _late and _t.monotonic() < t_end:
                        _t.sleep(0.01)
                    return None
                return real(repo_root, *args, timeout=timeout, **kw)
            m._lens_git = fake
            try:
                m._ss_count(str(root), [tip], 0.4)
                got = None
            except m._SsNotScanned as e:
                got = e
            finally:
                m._lens_git = real
            check(f"S110 {sub} 拿到的上限是交給它的上限", given == [0.4], str(given))
            if late:
                check(f"S110 {sub} 超過上限才沒回結果 → 沒掃、不標逾時(不吃共用預算)、講超過幾秒與調高 budget_sec", got is not None and not got.timed_out
                      and "超過 0.4 秒" in got.why and "budget_sec" in got.why and got.slow, repr(got and (got.why, got.timed_out)))
            else:
                check(f"S110 {sub} 還沒到上限就沒回結果 → 沒掃、不標逾時、講參數太長與「不是逾時」、不提 budget_sec", got is not None and not got.timed_out
                      and "參數太長" in got.why and "不是逾時" in got.why and not got.slow and "budget_sec" not in got.why,
                      repr(got and (got.why, got.timed_out)))
    helper = _ss_helper()
    _ss_plan(helper, scanned=1)
    m = _load_lumos_module()

    real_spawn = m._lint_spawn

    def too_long(*a, fail_info=None, **k):
        if (k.get("argv") or [None, None])[1] != "git":         # 問版本照常開;只有掃描那一次被系統拒絕
            return real_spawn(*a, fail_info=fail_info, **k)
        if fail_info is not None:
            fail_info["too_long"] = True
        return None
    m._lint_spawn = too_long
    args = _ss_push(root)
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
    check("S110 開工具時系統說參數太長 → 沒掃、離開碼 1、訊息講參數太長與「不是逾時」、不判成逾時", rc == 1 and "沒掃" in out and "參數太長" in out
          and "不是逾時" in out and "沒掃:逾時" not in out and "budget_sec" not in out, f"rc={rc} {out[:400]}")


def t_secret_scan_extra_exclusions_capped():
    """[S111] 同一次推送前面已經掃完 600 個頂端(狀態檔帶著)時,另外排除的提交最多拿 512 筆,其餘照掃,另印一行講只拿了前 512 筆;
    不到上限時照舊全部拿來排除、不印那一行。預期值表 S111 兩列。
    應抓到的錯:另外排除的提交全塞進交給工具的那一個 --log-opts 參數,推幾千個 tag 時長度超過系統單一參數上限(代碼審 r2 甲組:參數長度不可以隨數量成長)。"""
    import json as _j
    helper = _ss_helper()
    root = _ss_repo("block")
    base = _ss_sha(root, "main")
    _ss_fast_import(root, "".join(_ss_fi_commit(f"refs/heads/junk{i}", f"j{i}", base) for i in range(600)))
    tips = _nh_git(root, "for-each-ref", "--format=%(objectname)", "refs/heads/junk*").stdout.split()
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    sd = Path(tempfile.mkdtemp(prefix="gctl-ss-state-"))
    st = sd / "st.json"
    check("★前置★ S111 造好 600 個不同的頂端", len(set(tips)) == 600, str(len(tips)))
    for n, capped in ((600, True), (5, False)):
        st.write_text(_j.dumps({"tips": tips[:n], "used": 0.0, "timed_out": False}), encoding="utf-8")
        _ss_plan(helper, scanned=1)
        rc, out = _ss_run(root, *_ss_push(root, state=st), helper=helper)
        lo = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
        excl = [t for t in lo.split(" --not ", 1)[-1].split() if t in set(tips)]
        if capped:
            check("S111 前面掃完 600 個頂端 → 乾淨;log 參數裡只排除其中 512 筆;印一行講只拿前 512 筆", rc == 0 and "秘密掃描:乾淨" in out
                  and len(excl) == 512 and "只拿前 512 筆" in out, f"rc={rc} {len(excl)} {out[-400:]}")
        else:
            check("S111 ★對照★ 只有 5 個 → 5 筆全拿來排除、沒有那一行", rc == 0 and len(excl) == 5 and "只拿前" not in out, f"rc={rc} {len(excl)} {out[-300:]}")


def t_secret_scan_unread_files_said():
    """[S112] 要掃的提交加了或改了內容讀不到的一般檔(超過單檔讀取上限、整批總量上限,或 git 讀不出)時,秘密掃描 照樣判定,另印一行列出那些檔、
    講明多行補掃、UTF-16、NUL 判斷都沒做;讀得到的檔不列。預期值表 S112 四列。
    應抓到的錯:太大的檔從 NUL、UTF-16 提醒與私鑰補掃裡無聲消失,畫面只說乾淨(代碼審 r2 q1、g1、b3)。"""
    big_key = "x" * 64 + "\n"
    helper = _ss_helper()
    root = _ss_repo("block")
    key = _ss_pem(20)
    filler = "".join(f"line {i} {big_key}" for i in range(30000))       # 約 2.3MB,超過單檔上限 2MB
    _ss_commit(root, {"big.txt": filler + key, "small.txt": "s\n"}, "big with key")
    _nh_git(root, "push", "-q", "origin", "feat")
    rows = key.split("\n")
    rows[5] = rows[5][::-1]
    _ss_commit(root, {"big.txt": filler + "\n".join(rows), "blob3.bin": b"\0" + b"\1" * 3_000_000,
                      "u16big.txt": b"\xff\xfe" + ("k" * 1_500_000).encode("utf-16-le"), "small.txt": "t\n"}, "change big")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    ul = [ln for ln in out.splitlines() if "沒看內容" in ln]
    check("S112 太大的檔 → 照樣判乾淨、離開碼 0", rc == 0 and "秘密掃描:乾淨" in out, f"rc={rc} {out[-400:]}")
    check("S112 一行列出 big.txt、blob3.bin、u16big.txt,講明補掃、UTF-16、NUL 都沒做;不列 small.txt", len(ul) == 1 and "3 支檔" in ul[0]
          and all(n in ul[0] for n in ("big.txt", "blob3.bin", "u16big.txt")) and "small.txt" not in ul[0]
          and "補掃" in ul[0] and "UTF-16" in ul[0] and "NUL" in ul[0], str(ul))
    check("S112 沒有誤列成 NUL 或 UTF-16 的那兩行(沒讀到內容就判不了)", not any("NUL 位元組" in ln or "是 UTF-16 編碼" in ln for ln in out.splitlines()),
          out[-400:])
    m = _load_lumos_module()
    m._SS_READ_TOTAL = 1
    args = _ss_push(root)
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
    ul = [ln for ln in out.splitlines() if "沒看內容" in ln]
    check("S112 整批總量上限用光(上限 1 位元組)→ 連 small.txt 也列進沒看內容那一行", rc == 0 and len(ul) == 1 and "small.txt" in ul[0], str(ul))
    m = _load_lumos_module()
    m._nodehome_cat_blobs_capped = lambda *a, **k: None
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
    ul = [ln for ln in out.splitlines() if "沒看內容" in ln]
    check("S112 git 讀不出內容 → 四支檔都列進沒看內容那一行", rc == 0 and len(ul) == 1 and "4 支檔" in ul[0], str(ul))
    root2 = _ss_repo("block")
    _ss_commit(root2, {"a.py": "x = 1\n"}, "small")
    rc, out = _ss_run(root2, *_ss_push(root2), helper=helper)
    check("S112 ★對照★ 只有讀得到的小檔 → 沒有沒看內容那一行", rc == 0 and "沒看內容" not in out, out[-300:])
    if _ss_real():
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        ul = [ln for ln in out.splitlines() if "沒看內容" in ln]
        check("S112 真 gitleaks:超過 2MB 的檔只換私鑰中間一行 → 乾淨,但有一行列出 big.txt 沒看內容", rc == 0 and len(ul) == 1 and "big.txt" in ul[0],
              f"rc={rc} {out[-500:]}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")


def t_secret_scan_multiline_dedupe():
    """[S113] 補掃不另做字面預篩:改到的一般檔不論內容有沒有 PEM 字樣都寫暫存、交給工具;同一個「物件編號加路徑」只寫一份——兩支檔在 300 筆提交裡
    各自在兩種內容之間來回切換 → 暫存只寫 4 份(每支檔兩種內容各一份)、工具只叫 1 次,命中照樣對回每一筆用到它的提交。預期值表 S113 兩列。
    應抓到的錯:每個(提交, 路徑)各寫一份完整內容(大歷史上慢 7 倍、暫存寫到幾百 MB;代碼審 r2 r2);外層再加只認 PEM 字樣的預篩,
    工具內建的非私鑰跨行規則整支被篩掉(代碼審 r3 g1、q1、r1)。"""
    helper = _ss_helper()
    root = _ss_repo("block")
    ka, kb = _ss_pem(20), _ss_pem(20)
    _ss_commit(root, {"f.pem": ka, "plain.txt": "p0\n"}, "start")
    _nh_git(root, "push", "-q", "origin", "feat")
    tip = _ss_sha(root)
    text = ""
    for i in range(300):
        text += _ss_fi_commit("refs/heads/feat", f"t{i}", tip if i == 0 else None,
                              [("f.pem", kb if i % 2 == 0 else ka), ("plain.txt", "p1\n" if i % 2 == 0 else "p0\n")])
    _ss_fast_import(root, text)
    _nh_git(root, "reset", "-q", "--hard", "feat")
    n_lines = kb.count("\n")
    _ss_plan(helper, scanned=300, dir={"hits": [_ss_hit("", "f.pem", 1, n_lines, rule="private-key")]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    dc = _ss_calls(helper, "dir")
    files = [f for f in (dc[0].get("files", []) if dc else [])]
    check("★前置★ S113 300 筆提交、每筆都改了 f.pem 與 plain.txt", _ss_n(out) == 300, out[:300])
    check("S113 補掃只叫 1 次、暫存只寫 4 份(f.pem 與 plain.txt 各兩種內容各一份)", len(dc) == 1 and len(files) == 4
          and sum(f.endswith("f.pem") for f in files) == 2 and sum(f.endswith("plain.txt") for f in files) == 2, str(files[:6]) + f" 共 {len(files)}")
    hl = _ss_hit_lines(out)
    check("S113 命中照樣報、擋:兩種內容各一筆、各對回用到它的 150 筆提交", rc == 1 and len(hl) == 2 and all("f.pem" in ln and "等 150 筆" in ln for ln in hl),
          f"rc={rc} {hl}")
    root = _ss_repo("block")
    _ss_commit(root, {"a.txt": "a\n"}, "start")
    _nh_git(root, "push", "-q", "origin", "feat")
    _ss_commit(root, {"a.txt": "b\n"}, "plain change")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    dc = _ss_calls(helper, "dir")
    check("S113 改到的檔沒有任何 PEM 字樣 → 照樣寫進暫存、補掃被叫 1 次、乾淨", rc == 0 and len(dc) == 1
          and [f.split("/", 1)[1] for f in dc[0].get("files", [])] == ["a.txt"], f"rc={rc} {dc and dc[0].get('files')} {out[-300:]}")


def _ss_ml_fake_blobs(n, body):
    """直接叫 _ss_multiline 用的假輸入:n 支改到的檔(同一筆提交、各一個物件)→ (files, blobs)。"""
    c = "c" * 40
    files = {c: [(f"k{i}.pem".encode(), f"{i + 1:040x}", b"100644", "a" * 40) for i in range(n)]}
    got = {f"{i + 1:040x}": body for i in range(n)}
    return c, files, {"got": got, "order": list(got), "names": {}, "late": False}


def t_secret_scan_multiline_write_deadline():
    """[S114] 補掃寫暫存的途中超過時間上限 → 停止寫檔、判沒掃並標逾時,不叫工具。預期值表 S114。
    應抓到的錯:寫檔迴圈不看截止時間,時間用完還一直寫(大歷史上寫幾百 MB、實際用的時間超過上限;代碼審 r2 r2、b2)。"""
    import os
    import time as _t
    m = _load_lumos_module()
    _c, files, blobs = _ss_ml_fake_blobs(50, _SS_PEM_BEG.encode() + b"\nabc\n" + _SS_PEM_END.encode() + b"\n")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ss-ml-"))
    calls = {"late": 0, "spawn": 0}
    real_late = m._ss_late

    def late(dl):
        calls["late"] += 1
        return calls["late"] >= 3 or real_late(dl)

    def spawn(*a, **k):
        calls["spawn"] += 1
        return 0, "", str(tmp / "none")
    m._ss_late, m._ss_spawn_wait = late, spawn
    m._ss_touched = lambda *a, **k: {}
    try:
        m._ss_multiline("/nonexistent", "gitleaks", str(tmp), files, blobs, [], _t.monotonic() + 600, ({}, ()), {})
        got = None
    except m._SsNotScanned as e:
        got = e
    written = sum(len(fs) for _d, _s, fs in os.walk(tmp / "ml")) if (tmp / "ml").exists() else 0
    check("S114 第 3 次看時間就過了 → 沒掃、標逾時、沒叫工具", got is not None and got.timed_out and calls["spawn"] == 0, repr(got) + str(calls))
    check("S114 50 份只寫了不到 3 份就停", written < 3, str(written))


class _SsCountDict(dict):
    """數被讀了幾次欄位的命中(驗補掃的比對是不是逐筆線性掃)。"""
    reads = 0

    def __getitem__(self, k):
        _SsCountDict.reads += 1
        return dict.__getitem__(self, k)


class _SsCountList(list):
    """數被走訪了幾個元素的區間清單。"""
    steps = 0

    def __iter__(self):
        for x in list.__iter__(self):
            _SsCountList.steps += 1
            yield x


def t_secret_scan_multiline_index_linear():
    """[S115] 補掃報 2000 筆多行命中、提交模式同一支檔同一條規則也有 2000 筆、這筆提交新增了 2000 段時,比對「是不是同一筆」與「有沒有碰到新增行」
    讀提交模式命中的欄位次數、走訪新增區段的次數都不超過筆數的 10 倍,查索引時讀索引的元素總數不超過筆數的 40 倍。預期值表 S115。
    應抓到的錯:每筆補掃命中都線性掃一遍提交模式的命中與新增區段(平方級,八千把私鑰時六千多萬次比較;代碼審 r2 r3);
    索引建好了、查詢卻改回逐筆線性掃(計數只放在輸入容器時量不到;代碼審 r3 k1)。"""
    import time as _t
    m = _load_lumos_module()
    n = 2000
    body = _SS_PEM_BEG.encode() + b"\n" + b"x\n" * (10 * n + 10)
    c, files, blobs = _ss_ml_fake_blobs(1, body)
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ss-ml-"))
    err = tmp / "e.err"
    err.write_text("", encoding="utf-8")
    m._ss_spawn_wait = lambda *a, **k: (7, "", str(err))
    rep = [{"rule": "private-key", "file": str(tmp / "ml" / "0" / "k0.pem"), "start": 5 * i + 2, "end": 5 * i + 3, "commit": None} for i in range(n)]
    m._ss_report = lambda *a, **k: [dict(h) for h in rep]
    added = _SsCountList((5 * i + 4, 5 * i + 4) for i in range(n))      # 新增的行都碰不到命中範圍
    m._ss_touched = lambda *a, **k: {}
    m._ss_touched_at = lambda *a, **k: added
    hits = [_SsCountDict(commit=c, file="k0.pem", rule="private-key", start=10 * n + 5 + i, end=10 * n + 5 + i) for i in range(n)]
    real_spans = m._ss_spans
    m._ss_spans = lambda ranges: tuple(_SsCountSeq(x) for x in real_spans(ranges))      # 索引本身會數被讀了幾個元素(代碼審 r3 k1)
    _SsCountDict.reads, _SsCountList.steps, _SsCountSeq.n = 0, 0, 0
    got = m._ss_multiline("/nonexistent", "gitleaks", str(tmp), files, blobs, hits, _t.monotonic() + 600, ({}, ()), {})[0]
    check("★前置★ S115 比對真的做了(沒有命中重複、也沒有碰到新增行 → 補不進任何一筆;兩種比對都查了索引)", got == [] and _SsCountList.steps > 0
          and _SsCountSeq.n > 0, f"{len(got)} {_SsCountSeq.n}")
    check(f"S115 讀提交模式命中的欄位次數不超過 {10 * n}", _SsCountDict.reads <= 10 * n, str(_SsCountDict.reads))
    check(f"S115 走訪新增區段的次數不超過 {10 * n}", _SsCountList.steps <= 10 * n, str(_SsCountList.steps))
    check(f"S115 {2 * n} 次索引查詢讀索引的元素總數不超過 {40 * n}(每次約對數次;逐筆線性掃是幾百萬次)", _SsCountSeq.n <= 40 * n, str(_SsCountSeq.n))


def t_secret_scan_split_released():
    """[S116] 算指紋與補掃時每支檔切好的行用完就放掉:10 支各 30 萬位元組短行的檔各一筆命中,峰值記憶體不到 1 支時的 3 倍。預期值表 S116 兩列。
    應抓到的錯:切好的行清單全部留到最後,峰值隨命中的檔數成長(實測 30 支 2MB 的檔峰值翻倍;代碼審 r2 r5)。"""
    import time as _t
    import tracemalloc
    m = _load_lumos_module()
    body = _SS_PEM_BEG.encode() + b"\n" + b"ab\n" * 100000

    def fp_peak(n):
        _c, files, blobs = _ss_ml_fake_blobs(n, body)
        hits = [{"rule": "r", "file": f"k{i}.pem", "start": 2, "end": 2, "commit": _c, "oid": f"{i + 1:040x}"} for i in range(n)]
        tracemalloc.start()
        m._ss_fingerprints(hits, blobs, {}, _t.monotonic() + 600)
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        return peak, all(h["key"] for h in hits)

    def ml_peak(n):
        _c, files, blobs = _ss_ml_fake_blobs(n, body)
        tmp = Path(tempfile.mkdtemp(prefix="gctl-ss-ml-"))
        err = tmp / "e.err"
        err.write_text("", encoding="utf-8")
        m._ss_spawn_wait = lambda *a, **k: (7, "", str(err))
        m._ss_report = lambda *a, **k: [{"rule": "private-key", "file": str(tmp / "ml" / str(i) / f"k{i}.pem"), "start": 2, "end": 6, "commit": None}
                                        for i in range(n)]
        m._ss_touched = lambda *a, **k: {}
        m._ss_touched_at = lambda *a, **k: [(1, 1)]
        tracemalloc.start()
        got = m._ss_multiline("/nonexistent", "gitleaks", str(tmp), files, blobs, [], _t.monotonic() + 600, ({}, ()), {})[0]
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        return peak, len(got) == n
    for label, fn in (("算指紋", fp_peak), ("補掃", ml_peak)):
        p1, ok1 = fn(1)
        p10, ok10 = fn(10)
        check(f"★前置★ S116 {label}:每一支都處理到了", ok1 and ok10, f"{ok1} {ok10}")
        check(f"S116 {label}:10 支的峰值記憶體不到 1 支的 3 倍", p10 < 3 * p1, f"1 支 {p1 // 1024}KB / 10 支 {p10 // 1024}KB")


def t_secret_scan_multiline_report_paths():
    """[S117] 補掃在暫存資料夾裡用相對路徑 ml 叫工具(工作目錄是暫存資料夾、最後一個參數是 ml);工具報的檔名對不回寫出去的任何一份 → 沒掃;
    工具報成絕對路徑時照樣對得回去;暫存區的路徑含 node_modules 時,真 gitleaks 照樣報出只換了中間的私鑰。預期值表 S117 四列。
    應抓到的錯:補掃用絕對路徑叫工具,暫存路徑碰到工具內建放行的字樣就整批無聲乾淨(代碼審 r2 c2);報的檔名對不回去時默默略過、測試照綠(代碼審 r2 k2)。"""
    import os
    helper = _ss_helper()
    root = _ss_repo("block")
    _ss_commit(root, {"id_rsa": _SS_PEM_BEG + "\nPLACEHOLDER\n" + _SS_PEM_END + "\n"}, "placeholder")
    _nh_git(root, "push", "-q", "origin", "feat")
    key = _ss_pem(20)
    c = _ss_commit(root, {"id_rsa": key}, "swap body")
    n_lines = key.count("\n")
    _ss_plan(helper, scanned=1, dir={"hits": [_ss_hit(c, "id_rsa", 1, n_lines, rule="private-key")]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    dc = _ss_calls(helper, "dir")
    rep = _ss_arg(dc[0], "--report-path") if dc else ""
    check("★前置★ S117 補掃被叫了一次、擋下", len(dc) == 1 and rc == 1, f"rc={rc} {out[-300:]}")
    check("S117 補掃的最後一個參數是相對路徑 ml、工作目錄是放報告的暫存資料夾", bool(dc) and dc[0]["argv"][-1] == "ml"
          and os.path.realpath(dc[0]["cwd"]) == os.path.realpath(os.path.dirname(rep or "/x")), str(dc and (dc[0]["argv"][-1], dc[0]["cwd"], rep)))
    _ss_plan(helper, scanned=1, dir={"raw_hits": [_ss_hit("", "ml/9/elsewhere.pem", 1, n_lines, rule="private-key")]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S117 工具報的檔名對不回去 → 沒掃、離開碼 1、訊息講對不回去", rc == 1 and "沒掃" in out and "對不回去" in out and "乾淨" not in out,
          f"rc={rc} {out[:400]}")
    _ss_plan(helper, scanned=1, dir={"abs": True, "hits": [_ss_hit(c, "id_rsa", 1, n_lines, rule="private-key")]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S117 工具報成絕對路徑 → 照樣對回 id_rsa、擋", rc == 1 and any("id_rsa" in ln for ln in _ss_hit_lines(out)), f"rc={rc} {out[-400:]}")
    if _ss_real():
        nm = Path(tempfile.mkdtemp(prefix="gctl-ss-nm-")) / "node_modules" / "t"
        nm.mkdir(parents=True)
        rc, out = _ss_run(root, *_ss_push(root), real=True, env={"TMPDIR": str(nm)})
        check("S117 真 gitleaks:暫存區路徑含 node_modules → 照樣擋、報 id_rsa", rc == 1 and any("id_rsa" in ln for ln in _ss_hit_lines(out)),
              f"rc={rc} {out[-400:]}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")


def t_secret_scan_multiline_hunk_pins():
    """[S118] 版本庫設了 diff.interHunkContext=10 時,補掃算「這筆提交新增了哪幾行」照樣只算真的新增的行(兩處改動中間沒動的行不算);
    兩處改動夾著一把沒動的私鑰、補掃報了它 → 判乾淨、不重報。預期值表 S118 兩列。
    應抓到的錯:補掃自己釘一串 git diff 旗標、漏了 --inter-hunk-context=0,本機設定把靠近的區塊併成一塊,沒動的既有私鑰被當成新增而多報(代碼審 r2 a1)。"""
    import time as _t
    helper = _ss_helper()
    root = _ss_repo("block")
    key = _ss_pem(3)
    k_rows = key.count("\n")
    _ss_commit(root, {"f.txt": "a1\na2\n" + key + "b1\nb2\n"}, "start")
    _nh_git(root, "push", "-q", "origin", "feat")
    old = _nh_git(root, "rev-parse", "HEAD:f.txt").stdout.strip()
    _ss_commit(root, {"f.txt": "a1\nA2\n" + key + "B1\nb2\n"}, "two edits around the key")
    new = _nh_git(root, "rev-parse", "HEAD:f.txt").stdout.strip()
    _nh_git(root, "config", "diff.interHunkContext", "10")
    merged = _nh_git(root, "diff", "-U0", old, new).stdout
    check("★前置★ S118 這個版本庫的設定真的會把兩處改動併成一塊", merged.count("@@ -") == 1, merged[:300])
    m = _load_lumos_module()
    got = m._ss_touched(str(root), tempfile.mkdtemp(prefix="gctl-ss-touch-"), [_ss_sha(root)], _t.monotonic() + 60, {(old, new)}).get((old, new))
    check("S118 只算真的新增的兩行(第 2 行與私鑰後面那一行)", got == [(2, 2), (3 + k_rows, 3 + k_rows)], str(got))
    _ss_plan(helper, scanned=1, dir={"hits": [_ss_hit("", "f.txt", 3, 2 + k_rows, rule="private-key")]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S118 補掃報了那把沒動的私鑰 → 不碰新增行、判乾淨", rc == 0 and "秘密掃描:乾淨" in out and len(_ss_calls(helper, "dir")) == 1,
          f"rc={rc} {out[-400:]}")


def t_secret_scan_config_key_hint():
    """[S119] 被推那一版的設定鍵名跟 secret_scan 近名、有 secret_scan 段卻缺 gate、或段裡的鍵跟 gate、budget_sec 近名時,秘密掃描 印一行提醒
    (不擋、不記帳);設定寫對、只有別的閘的設定、或不相干的鍵名(security_scan、scan_secret、timeout)時不印。
    近名:兩邊先轉小寫、拿掉底線與連字號,再判「相同、只差一個字(lint 開頭欄位鍵打錯那一支 _levenshtein_le1)、或一方是另一方開頭而且較短的一方
    至少 5 個字」(secretScan、secret-scan、secretscan、secret_scanning、secrets-scan、secretscanning、gat、Gate、gates、budget、budgetSec)。
    預期值表 S119 五列。應抓到的錯:鍵名打錯的設定被無聲當成沒開,以為開了的人把秘密推上去(代碼審 r2 s2);近名判準另開第三套、不相關的鍵也出聲
    (代碼審 r3 a1、g3);只認「只差一個字」時 GitHub 的功能名 secret_scanning、少寫一截的 budget 無聲(代碼審 r4 q2、b2)。"""
    helper = _ss_helper()
    for label, cfg, must in (("頂層寫成 secretScan", {"secretScan": {"gate": "block"}}, ("secretScan", "是不是要寫 secret_scan")),
                             ("頂層寫成 secret-scan", {"secret-scan": {"gate": "block"}}, ("secret-scan", "是不是要寫 secret_scan")),
                             ("頂層寫成 secretscan", {"secretscan": {"gate": "block"}}, ("secretscan", "是不是要寫 secret_scan")),
                             ("頂層寫成 secret_scanning(GitHub 的功能名)", {"secret_scanning": {"gate": "block"}}, ("secret_scanning", "是不是要寫 secret_scan")),
                             ("頂層寫成 secrets-scan", {"secrets-scan": {"gate": "block"}}, ("secrets-scan", "是不是要寫 secret_scan")),
                             ("段裡寫成 gat", {"secret_scan": {"gat": "block"}}, ("沒有 gate", "gat(是不是要寫 gate?)")),
                             ("段裡寫成 Gate", {"secret_scan": {"Gate": "block"}}, ("沒有 gate", "Gate(是不是要寫 gate?)")),
                             ("段裡寫成 enabled", {"secret_scan": {"enabled": True}}, ("沒有 gate",))):
        root = _ss_repo(cfg)
        _ss_leak(root)
        _ss_plan(helper, scanned=1)
        rc, out = _ss_run(root, *_ss_push(root), helper=helper)
        lines = [ln for ln in out.splitlines() if ln.strip()]
        check(f"S119 {label} → 只印一行提醒、離開碼 0、不叫工具、不記帳", rc == 0 and len(lines) == 1 and all(w in lines[0] for w in must)
              and _ss_calls(helper, None) == [] and _ss_gov(root) == [], f"rc={rc} {out}")
    root = _ss_repo({"secret_scan": {"gate": "block", "budgetsec": 5}})
    c, _tok = _ss_leak(root)
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S119 開著、段裡多一個 budgetsec → 照擋,另有一行問是不是要寫 budget_sec", rc == 1 and "budgetsec(是不是要寫 budget_sec?)" in out, f"rc={rc} {out[:400]}")
    for label, cfg in (("寫對了", "block"), ("只有別的閘的設定", {"lint_new": {"mode": "block"}}),
                       ("段裡另有不相關的 timeout", {"secret_scan": {"gate": "block", "timeout": 5}})):
        root = _ss_repo(cfg)
        c, _tok = _ss_leak(root)
        _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
        rc, out = _ss_run(root, *_ss_push(root), helper=helper)
        check(f"S119 ★對照★ {label} → 沒有「是不是要寫」也沒有「沒有 gate」", "是不是要寫" not in out and "沒有 gate" not in out, out[:300])
    m = _ss_mut_mod()
    for label, d in (("頂層 security_scan", {"security_scan": {"gate": "block"}}), ("頂層 scan_secret", {"scan_secret": {}}),
                     ("段裡 timeout", {"secret_scan": {"gate": "block", "timeout": 5}}), ("頂層 secr(開頭只有 4 個字)", {"secr": {}}),
                     ("段裡 budg(開頭只有 4 個字)", {"secret_scan": {"gate": "block", "budg": 5}}),
                     ("段裡 gatekeeper(gate 是開頭但只有 4 個字)", {"secret_scan": {"gate": "block", "gatekeeper": 5}}),
                     ("頂層 secret(比本名短;頂層只認使用者的鍵比較長的開頭比對,代碼審 r5 g2、b3)", {"secret": 1}),
                     ("頂層 secrets(比本名短)", {"secrets": {}}),
                     ("頂層 secre(比本名短)", {"secre": {}})):
        check(f"S119 ★對照★ {label}(不相干)→ 不出聲", m._ss_cfg_hint(d) is None, str(m._ss_cfg_hint(d)))
    for label, d, want in (("頂層 Secret_Scan(只差大小寫)", {"Secret_Scan": {"gate": "block"}}, "Secret_Scan"),
                           ("段裡 GATE(只差大小寫,不轉小寫時差四個字)", {"secret_scan": {"GATE": "block"}}, "GATE(是不是要寫 gate?)"),
                           ("頂層 secretscanning(開頭比對)", {"secretscanning": {"gate": "block"}}, "secretscanning"),
                           ("頂層 secret_scan_v2(本名是它的開頭)", {"secret_scan_v2": {"gate": "block"}}, "secret_scan_v2"),
                           ("頂層 secretscanner(使用者的鍵比較長)", {"secretscanner": {}}, "secretscanner"),
                           ("頂層 Secret-Scan(拿掉連字號、轉小寫後相同)", {"Secret-Scan": {}}, "Secret-Scan"),
                           ("段裡 budget(少寫一截,代碼審 r4 b2)", {"secret_scan": {"gate": "block", "budget": 5}}, "budget(是不是要寫 budget_sec?)"),
                           ("段裡 budgetSec", {"secret_scan": {"gate": "block", "budgetSec": 5}}, "budgetSec(是不是要寫 budget_sec?)"),
                           ("段裡 budge(開頭剛好 5 個字)", {"secret_scan": {"gate": "block", "budge": 5}}, "budge(是不是要寫 budget_sec?)"),
                           ("段裡 gates(只差一個字)", {"secret_scan": {"gate": "block", "gates": 5}}, "gates(是不是要寫 gate?)"),
                           ("段裡 budget_seconds(段裡兩個方向都比)", {"secret_scan": {"gate": "block", "budget_seconds": 5}},
                            "budget_seconds(是不是要寫 budget_sec?)"),
                           ("段裡 budget_sec_max", {"secret_scan": {"gate": "block", "budget_sec_max": 5}}, "budget_sec_max(是不是要寫 budget_sec?)")):
        got = m._ss_cfg_hint(d) or ""
        check(f"S119 {label} → 出聲", want in got and "是不是要寫" in got, got)


def _ss_mut_mod():
    """秘密掃描判斷函式的同程序單元測試共用:每次重新載入(換掉 git 呼叫與時鐘只影響這一份)。"""
    return _load_lumos_module()


def _ss_mut_raises(fn):
    """跑 fn → (例外類別名, 例外本身或 None)。不是 _SsNotScanned 的例外也照實回(改壞之後丟錯類別要算紅)。"""
    try:
        fn()
    except Exception as e:  # noqa: BLE001 — 要分得出丟的是哪一類
        return type(e).__name__, e
    return None, None


def t_secret_scan_helpers_edges():
    """秘密掃描的幾個小判斷在邊界上的值:截止時間剛好到、秒數小於 1 或是負的、設定提醒有兩個近似鍵時講哪一個、空的設定檔、
    兩個字的主機名、排除清單去重與剛好到上限。應抓到的錯:截止時間剛好到時沒算逾時;0.4 秒被印成 1 秒;提醒點錯鍵;
    空設定檔被當成讀不懂;「ab:repo」被當成本機路徑;排除清單收進不是提交編號的字、重複的編號,或剛好 512 筆就說超過上限。"""
    import types
    m = _ss_mut_mod()
    real_time = m.time
    m.time = types.SimpleNamespace(monotonic=lambda: 50.0)
    try:
        check("截止時間剛好到 → 算過了", m._ss_late(50.0) is True, "")
        check("★對照★ 截止時間還差 0.1 秒 → 沒過", m._ss_late(50.1) is False, "")
    finally:
        m.time = real_time
    check("秒數 0.4 印 0.4、負的印 0、60.0 印 60", (m._ss_secs(0.4), m._ss_secs(-3), m._ss_secs(60.0)) == ("0.4", "0", "60"),
          str((m._ss_secs(0.4), m._ss_secs(-3), m._ss_secs(60.0))))
    two = {"secret_scan": {"gate": "block", "gat": 1, "budgetsec": 2}}
    h = m._ss_cfg_hint(two)
    check("★前置★ 兩個近似鍵都認得出來(lint 那一支判準)", m._levenshtein_le1("gat", "gate") and m._levenshtein_le1("budgetsec", "budget_sec"), "")
    check("有 gate、兩個近似鍵 → 提醒講排序第一個(budgetsec)", bool(h) and "budgetsec(是不是要寫 budget_sec?)" in h and "gat(" not in h, str(h))
    h = m._ss_cfg_hint({"secret_scan": {"gat": 1, "budgetsec": 2}})
    check("沒有 gate、兩個近似鍵 → 「沒有 gate」後面接排序第一個", bool(h) and "沒有 gate" in h and "段裡有 budgetsec" in h and "gat(" not in h, str(h))
    check("空白的設定檔 → 沒開,不是讀不懂", m._ss_cfg_parse(b"  \n") == ("off", None, None, None, False), str(m._ss_cfg_parse(b"  \n")))
    check("兩個字的主機「ab:repo」→ 遠端;一個字「c:repo」→ 本機路徑",
          m._ss_url_norm("ab:repo") == ("remote", "ab/repo") and m._ss_url_norm("c:repo")[0] == "local",
          f"{m._ss_url_norm('ab:repo')} {m._ss_url_norm('c:repo')}")
    a, b = "a" * 40, "b" * 40
    out, notes = m._ss_extra([a, a, "zz"], [b, a])
    check("排除清單:去重、丟掉不是提交編號的、淺層在前", out == [a, b] and notes == [], f"{out} {notes}")
    cap = m._SS_EXCL_MAX
    many = [f"{i:040x}" for i in range(cap + 1)]
    out, notes = m._ss_extra(many[:cap], [])
    check(f"剛好 {cap} 筆 → 全收、不印提醒", len(out) == cap and notes == [], f"{len(out)} {notes}")
    out, notes = m._ss_extra(many, [])
    check(f"★對照★ {cap + 1} 筆 → 只收前 {cap} 筆、印一行提醒", out == many[:cap] and len(notes) == 1 and str(cap + 1) in notes[0], f"{len(out)} {notes}")


def t_secret_scan_settings_merge_edges():
    """三版設定(被推的、遠端舊值、遠端主線)合併時的提醒內容、放寬判斷與時間上限,直接餵 _ss_settings 各版讀到的結果。
    應抓到的錯:讀不懂的提醒印錯欄位(印出 None、印成提醒而不是原因);主線候選查詢失敗沒提醒;設定讀得懂也印「被推那一版讀不懂」;
    放寬的前後值取錯欄位;被推那一版另外有鍵名提醒時把它寫的時間上限丟掉。"""
    m = _ss_mut_mod()
    cfg = {}
    m._ss_cfg_at = lambda root, sha, *_: cfg[sha]
    ok = ("block", None, None, None, False)
    cfg.update(tip=ok, base=(None, None, "BASEWHY", "BASEHINT", False), m1=(None, None, "MAINWHY", "MAINHINT", False))
    r = m._ss_settings("/nonexistent", "tip", "base", [("origin/main", "m1")], None)
    joined = "\n".join(r["notes"])
    check("遠端舊值那一版讀不懂 → 提醒寫出原因", "BASEWHY" in joined and "BASEHINT" not in joined, joined)
    check("遠端主線那一版讀不懂 → 提醒寫出主線名與原因", "origin/main" in joined and "MAINWHY" in joined and "MAINHINT" not in joined, joined)
    check("★前置★ 這兩版讀不懂不影響判定:照被推那一版 block", r["mode"] == "block" and r["pushed_bad"] is None, str(r))
    cfg.update(base=ok)
    r = m._ss_settings("/nonexistent", "tip", "base", [], "MLERR")
    check("找主線候選時 git 失敗 → 一行提醒帶原因", len(r["notes"]) == 1 and "MLERR" in r["notes"][0], str(r["notes"]))
    r = m._ss_settings("/nonexistent", "tip", "base", [], None)
    check("★對照★ 三版都讀得懂、都是 block → 沒有提醒、沒有放寬", r["notes"] == [] and r["relax"] is None and r["mode"] == "block", str(r))
    cfg.update(tip=("warn", None, None, None, False))
    r = m._ss_settings("/nonexistent", "tip", "base", [], None)
    check("遠端舊值 block、被推的 warn → 放寬 (block, warn)", r["relax"] == ("block", "warn"), str(r))
    cfg.update(tip=("block", 30, None, "TIPHINT", False))
    r = m._ss_settings("/nonexistent", "tip", "base", [], None)
    check("被推那一版另有鍵名提醒、寫了 budget_sec 30 → 時間上限照 30,提醒照印", r["budget"] == 30 and r["notes"] == ["TIPHINT"], str(r))


def t_secret_scan_remote_git_fail():
    """遠端網址、淺層邊界檔查詢失敗與幾種形狀,換掉 git 呼叫直接餵 _ss_remote_trust 與 _ss_shallow_tips。
    應抓到的錯:抓取網址或推送網址其中一個問不出來時照常信追蹤分支(或丟錯類別的例外崩掉);推送網址有兩個時印的不是第一個、印成種類;
    git 回失敗卻有輸出時照用;淺層邊界檔回相對路徑時去目前目錄找(找不到就當成不是淺層,少排除也少講);邊界檔讀不了時當成沒有。"""
    import types, tempfile, shutil as _sh
    m = _ss_mut_mod()
    ns = types.SimpleNamespace
    ans = {}

    seen_t = []

    def fake(root, *args, timeout=20, **kw):
        seen_t.append(timeout)
        return ans.get(args[-1] if args[:2] == ("remote", "get-url") and "--push" not in args else "push" if "--push" in args else args)
    m._lens_git = fake           # 叫工具之前的 git 查詢走 _lens_git、帶上限 each(代碼審 r4 c1)
    good = ns(returncode=0, stdout="https://h.invalid/A\n")
    for label, f, p in (("推送網址問不出(git 沒回)", good, None), ("推送網址 git 失敗", good, ns(returncode=2, stdout="")),
                        ("抓取網址 git 失敗", ns(returncode=2, stdout=""), good)):
        ans.clear()
        ans.update({"origin": f, "push": p})
        kind, e = _ss_mut_raises(lambda: m._ss_remote_trust("/nonexistent", "origin", "1" * 40, "refs/heads/x", ["origin"], 37))
        check(f"{label} → 沒掃(_SsNotScanned),不信也不崩", kind == "_SsNotScanned" and "網址" in str(e), f"{kind} {e}")
    ans.clear()
    ans.update({"origin": good, "push": ns(returncode=0, stdout="https://h.invalid/B\nhttps://h.invalid/C\n")})
    t, why, shown, _stale = m._ss_remote_trust("/nonexistent", "origin", "1" * 40, "refs/heads/x", ["origin"], 37)
    check("推送網址兩個、都跟抓取的不同 → 不信,印第一個推送網址化完的樣子", t is False and "推送網址" in why and shown == "h.invalid/B", f"{t} {shown}")

    tmp = Path(tempfile.mkdtemp(prefix="ss-mut-"))
    try:
        sha = "c" * 40
        (tmp / ".git").mkdir()
        (tmp / ".git" / "shallow").write_text(sha + "\n", encoding="ascii")
        (tmp / ".git" / "adir").mkdir()
        check("★前置★ 目前目錄不是那個版本庫(相對路徑要接在版本庫根目錄後面才找得到)", Path.cwd().resolve() != tmp.resolve(), str(Path.cwd()))
        key = ("rev-parse", "--git-path", "shallow")
        ans.clear()
        ans[key] = ns(returncode=0, stdout=".git/shallow\n")
        check("git 回相對路徑 → 接在版本庫根目錄後面讀到邊界", m._ss_shallow_tips(str(tmp), 37) == [sha], str(m._ss_shallow_tips(str(tmp), 37)))
        ans[key] = ns(returncode=0, stdout=str(tmp / ".git" / "shallow") + "\n")
        check("★對照★ git 回絕對路徑 → 照讀", m._ss_shallow_tips(str(tmp), 37) == [sha], "")
        ans[key] = ns(returncode=128, stdout=".git/shallow\n")
        kind, e = _ss_mut_raises(lambda: m._ss_shallow_tips(str(tmp), 37))
        check("git 回失敗但有輸出 → 沒掃,不照用", kind == "_SsNotScanned", f"{kind} {e}")
        ans[key] = ns(returncode=0, stdout=str(tmp / ".git" / "adir") + "\n")
        kind, e = _ss_mut_raises(lambda: m._ss_shallow_tips(str(tmp), 37))
        check("邊界檔讀不了(是資料夾)→ 沒掃,不當成不是淺層", kind == "_SsNotScanned" and "讀不了" in str(e), f"{kind} {e}")
        ans[key] = ns(returncode=0, stdout=str(tmp / ".git" / "nope") + "\n")
        check("★對照★ 邊界檔不存在 → 不是淺層、空清單", m._ss_shallow_tips(str(tmp), 37) == [], "")
        check("每一次 git 查詢的上限都是傳進來的 each(37 秒)", seen_t and set(seen_t) == {37}, str(sorted(set(seen_t))))
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


def t_secret_scan_count_git_fail():
    """_ss_count(lumos 自己數要掃幾筆)的上限與 git 失敗分支,換掉 git 呼叫直接餵。
    應抓到的錯:交給 git 的逾時秒數不是交給它的上限(沒有上限,或吃共用預算剩下的秒數);git 列提交或列改動失敗時當成 0 筆(整段沒掃卻放行);
    沒有要掃的提交時還去叫第二道 git;git 回的改動行欄位不夠時崩掉而不是講讀不懂。"""
    import types
    m = _ss_mut_mod()
    ns = types.SimpleNamespace
    calls, ans = [], {}

    def fake(root, *args, timeout=20, data=None, **kw):
        calls.append((args[0], timeout))
        return ans[args[0]]
    m._lens_git = fake
    ans["rev-list"] = ns(returncode=0, stdout="")
    calls.clear()
    got = m._ss_count("/nonexistent", ["HEAD"], 33)
    check("沒有要掃的提交 → (0, 0, {}, 0),只叫一次 git", got == (0, 0, {}, 0) and [c[0] for c in calls] == ["rev-list"], f"{got} {calls}")
    check("交給 git 的逾時是交給它的上限(_ss_git_each 算的;不是共用預算剩下的秒數)", all(c[1] == 33 for c in calls) and m._SS_GIT_EACH == 20,
          str(calls))
    ans["rev-list"] = ns(returncode=128, stdout="")
    kind, e = _ss_mut_raises(lambda: m._ss_count("/nonexistent", ["HEAD"], 33))
    check("git 列提交失敗 → 沒掃(講本機找不到的提交),不是 0 筆", kind == "_SsNotScanned" and "找不到" in str(e), f"{kind} {e}")
    sha = "d" * 40
    ans["rev-list"] = ns(returncode=0, stdout=sha + "\n")
    ans["diff-tree"] = ns(returncode=128, stdout=b"")
    kind, e = _ss_mut_raises(lambda: m._ss_count("/nonexistent", ["HEAD"], 33))
    check("git 列改動失敗 → 沒掃", kind == "_SsNotScanned" and "改了哪些檔" in str(e), f"{kind} {e}")
    ans["diff-tree"] = ns(returncode=0, stdout=sha.encode() + b"\0:100644 100644 " + b"1" * 40 + b" " + b"2" * 40 + b"\0p.txt\0")
    kind, e = _ss_mut_raises(lambda: m._ss_count("/nonexistent", ["HEAD"], 33))
    check("改動行少一欄(沒有狀態字)→ 沒掃、講讀不懂,不崩", kind == "_SsNotScanned" and "讀不懂" in str(e), f"{kind} {e}")
    ans["diff-tree"] = ns(returncode=0, stdout=sha.encode() + b"\0:100644 100644 " + b"1" * 40 + b" " + b"2" * 40 + b" M\0p.txt\0")
    got = m._ss_count("/nonexistent", ["HEAD"], 33)
    check("★對照★ 欄位齊 → 1 筆要掃、1 筆有內容、檔名照位元組", got[0] == 1 and got[1] == 1 and got[2][sha][0][0] == b"p.txt", str(got))

def t_secret_scan_report_parse_edges():
    """讀工具報告、算指紋的雜湊、讀工具錯誤輸出、讀 git 改動清單的邊界,直接餵函式。
    應抓到的錯:報告超過上限照讀、剛好等於上限卻說太大;報告不是 JSON 時崩掉;規則名或檔名是空字串時照收;行號 -1、行號是布林時照收;
    指紋各欄之間不加分隔(「ab」加「c」跟「a」加「bc」同一個指紋);工具輸出結尾的空白行蓋掉最後一行;git 改動清單被截斷時崩掉。"""
    import json as _j, tempfile, shutil as _sh
    m = _ss_mut_mod()
    tmp = Path(tempfile.mkdtemp(prefix="ss-mut2-"))
    try:
        ok_item = {"RuleID": "r", "File": "a.env", "StartLine": 1, "EndLine": 1, "Commit": "e" * 40}

        def rep(items, raw=None):
            p = tmp / "r.json"
            p.write_bytes(raw if raw is not None else _j.dumps(items).encode())
            return _ss_mut_raises(lambda: m._ss_report(str(p)))
        body = _j.dumps([ok_item]).encode()
        m._SS_REPORT_MAX = len(body)
        kind, e = rep(None, body)
        check("報告剛好等於上限 → 照讀", kind is None, f"{kind} {e}")
        m._SS_REPORT_MAX = len(body) - 1
        kind, e = rep(None, body)
        check("報告超過上限 1 位元組 → 沒掃、講太大", kind == "_SsNotScanned" and "太大" in str(e), f"{kind} {e}")
        m._SS_REPORT_MAX = 10 ** 9
        kind, e = rep(None, b"{not json")
        check("報告不是 JSON → 沒掃、講不是合法的 JSON(不崩)", kind == "_SsNotScanned" and "JSON" in str(e), f"{kind} {e}")
        for label, patch in (("規則名是空字串", {"RuleID": ""}), ("檔名是空字串", {"File": ""}), ("規則名不是字串", {"RuleID": 3}),
                             ("檔名不是字串", {"File": 3}), ("結束行 -1", {"EndLine": -1}), ("起始行 -1", {"StartLine": -1}),
                             ("起始行是布林", {"StartLine": True}), ("結束行是布林", {"EndLine": True})):
            kind, e = rep([dict(ok_item, **patch)])
            check(f"報告裡一筆{label} → 沒掃", kind == "_SsNotScanned", f"{kind} {e}")
        kind, e = rep([dict(ok_item, StartLine=0, EndLine=0)])
        check("★對照★ 行號 0(只照路徑報)→ 照收", kind is None, f"{kind} {e}")
    finally:
        _sh.rmtree(tmp, ignore_errors=True)
    check("指紋各欄之間有分隔:「ab」+「c」跟「a」+「bc」不同", m._ss_fp("ab", "c", b"x") != m._ss_fp("a", "bc", b"x"), "")
    sc, errs, last = m._ss_tool_lines("INF 3 commits scanned\n\n   \n")
    check("工具輸出結尾有空白行 → 最後一行還是有字的那一行", last == "INF 3 commits scanned" and sc == 3, repr(last))
    import types
    ns = types.SimpleNamespace
    sha = "d" * 40
    m._lens_git = lambda root, *a, **kw: ns(returncode=0, stdout=sha + "\n") if a[0] == "rev-list" else ans
    meta = b":100644 100644 " + b"1" * 40 + b" " + b"2" * 40
    for label, out in (("改名那一筆只剩舊檔名", sha.encode() + b"\0" + meta + b" R100\0old.txt"),
                       ("最後一筆沒有檔名", sha.encode() + b"\0" + meta + b" M")):
        ans = ns(returncode=0, stdout=out)
        kind, e = _ss_mut_raises(lambda: m._ss_count("/nonexistent", ["HEAD"], 33))
        check(f"git 改動清單被截斷({label})→ 不崩", kind is None, f"{kind} {e}")


def t_secret_scan_fingerprint_edges():
    """讀命中檔的順序、算指紋的截止時間與讀不到的分支、多行私鑰往下延伸,直接餵函式(讀檔換成記錄要讀什麼)。
    應抓到的錯:命中的檔沒排在最前面(整批上限先用掉就讀不到它、放行不了);同一個物件讀兩次;符號連結也去讀;截止時間到了還在算、
    或沒記成逾時;工具報的檔名對不上、讀不到內容時沒寫原因;只有一邊行號是 0 時被當成只照路徑報;私鑰找得到 END 卻延伸到檔尾、
    檔尾沒換行時少算一行。"""
    import time
    m = _ss_mut_mod()
    c = "f" * 40
    o_hit, o_other, o_link = "1" * 40, "2" * 40, "3" * 40
    files = {c: [(b"other.txt", o_other, b"100644", "0" * 40), (b"hit.env", o_hit, b"100644", "0" * 40),
                 (b"link", o_link, b"120000", "0" * 40), (b"dup.env", o_hit, b"100644", "0" * 40)]}
    seen = {}

    def cat(root, order, *a, **kw):
        seen["order"] = list(order)
        return [b"x"] * len(order)
    m._nodehome_cat_blobs_capped = cat
    hits = [{"rule": "r", "file": "hit.env", "start": 1, "end": 1, "commit": c}]
    b = m._ss_read_blobs("/nonexistent", hits, files, time.monotonic() + 600)
    check("命中的檔排第一個、每個物件只讀一次、符號連結不讀", seen["order"] == [o_hit, o_other], str(seen["order"]))
    check("命中填上物件編號、一個物件記下它的每一個路徑", hits[0]["oid"] == o_hit and b["names"][o_hit] == {"hit.env", "dup.env"}, str(b["names"]))
    o_same = "4" * 40
    files2 = {c: files[c] + [(b"same1.txt", o_same, b"100644", "0" * 40), (b"same2.txt", o_same, b"100644", "0" * 40),
                             (b"half.txt", "5" * 40, b"100644", "0" * 40)]}
    hits2 = [dict(hits[0]), dict(hits[0]), {"rule": "r", "file": "nope.env", "start": 1, "end": 1, "commit": c},
             {"rule": "r", "file": "half.txt", "start": 0, "end": 3, "commit": c}]
    m._ss_read_blobs("/nonexistent", hits2, files2, time.monotonic() + 600)
    check("同一檔兩筆命中、檔名對不上的命中、只有一邊行號是 0 的命中、兩支內容相同的檔 → 命中的照序排前面、不重複、沒有空編號",
          seen["order"] == [o_hit, "5" * 40, o_other, o_same] and hits2[2]["oid"] is None, str(seen["order"]))
    real_late = m._ss_late
    m._ss_late = lambda dl: True
    kind, e = _ss_mut_raises(lambda: m._ss_fingerprints([dict(hits[0], oid=o_hit, start=0, end=0)], {"got": {}, "order": [], "names": {}, "late": False}, {}, 0.0))
    check("命中全是只照路徑報的、截止時間已過 → 第一圈就沒掃、記成逾時", kind == "_SsNotScanned" and e.timed_out is True, f"{kind} {e}")
    kind, e = _ss_mut_raises(lambda: m._ss_read_blobs("/nonexistent", [dict(hits[0])], files, 0.0))
    check("讀命中檔時截止時間已過 → 沒掃、記成逾時", kind == "_SsNotScanned" and e.timed_out is True, f"{kind} {e}")
    kind, e = _ss_mut_raises(lambda: m._ss_fingerprints([dict(hits[0], oid=o_hit)], {"got": {o_hit: b"x\n"}, "order": [], "names": {}, "late": False}, {}, 0.0))
    check("算指紋時截止時間已過 → 沒掃、記成逾時", kind == "_SsNotScanned" and e.timed_out is True, f"{kind} {e}")
    kind, e = _ss_mut_raises(lambda: m._ss_fingerprints([dict(hits[0], oid=o_hit)], {"got": {o_hit: b"x\n"}, "order": [], "names": {}, "late": True}, {}, None))
    check("讀檔時已經逾時、又有命中 → 沒掃、記成逾時", kind == "_SsNotScanned" and e.timed_out is True, f"{kind} {e}")
    calls = {"n": 0}

    def late_after_first(dl):
        calls["n"] += 1
        return calls["n"] > 1
    m._ss_late = late_after_first
    kind, e = _ss_mut_raises(lambda: m._ss_fingerprints([dict(hits[0], oid=o_hit)], {"got": {o_hit: b"x\n"}, "order": [], "names": {}, "late": False}, {}, 0.0))
    check("逐支檔算的那一圈,第一筆就看截止時間", kind == "_SsNotScanned" and e.timed_out is True and calls["n"] == 2, f"{kind} {e} {calls}")
    m._ss_late = real_late
    hs = [dict(hits[0], oid=None), dict(hits[0], oid=o_other), dict(hits[0], oid=o_hit, start=0, end=2)]
    m._ss_fingerprints(hs, {"got": {o_hit: b"a\nb\n", o_other: None}, "order": [], "names": {}, "late": False}, {}, time.monotonic() + 600)
    check("檔名對不上 → 沒有指紋、寫原因", hs[0]["key"] is None and "對不上" in (hs[0]["no_key"] or ""), str(hs[0]))
    check("讀不到內容 → 沒有指紋、寫原因", hs[1]["key"] is None and "讀不到" in (hs[1]["no_key"] or ""), str(hs[1]))
    check("只有起始行是 0 → 不當成只照路徑報(行號超出)", hs[2]["key"] is None and "超出" in (hs[2]["no_key"] or ""), str(hs[2]))
    beg, end = _SS_PEM_BEG.encode(), _SS_PEM_END.encode()
    for label, text, want in (("找得到 END", [beg, b"AAA", end, b"after", b""], 3), ("沒有 END、檔尾有換行", [beg, b"AAA", b"BBB", b""], 3),
                              ("沒有 END、檔尾沒換行", [beg, b"AAA"], 2)):
        h = {"start": 1, "end": 1}
        m._ss_pem_extend(h, text)
        check(f"私鑰開頭行往下延伸:{label} → 到第 {want} 行", h["end"] == want, str(h))

def t_secret_scan_multiline_unit_edges():
    """多行補掃的小判斷直接餵:重疊索引、暫存相對路徑、候選篩選、工具回 0(乾淨)。
    應抓到的錯:只照路徑報的命中(行號 0)被當成跟第 1 行起的範圍重疊而吞掉補掃的命中;
    重疊查詢查錯清單;路徑帶「..」時照原樣寫出暫存資料夾;符號連結或新增的檔也拿去補掃;補掃工具回 0 時被當成沒掃或崩掉。"""
    import time, tempfile, shutil as _sh
    m = _ss_mut_mod()
    # 算碰到的位置時 git 失敗 → 沒掃:改由 S130(t_secret_scan_touched_window_edges,真 git)守
    sp = m._ss_spans([(1, 10), (20, 30)])
    check("重疊:第 5 行碰到 1–10;12–15 落在兩段中間 → 不重疊", m._ss_overlaps(sp, 5, 5) is True and m._ss_overlaps(sp, 12, 15) is False, str(sp))
    check("只照路徑報的命中(0,0)不跟第 1 行起的範圍重疊", m._ss_overlaps(m._ss_spans([(0, 0)]), 1, 3) is False, "")
    check("暫存相對路徑:一般路徑照留;帶「..」或絕對路徑退成 <k>/blob",
          (m._ss_ml_rel(0, b"a/b.pem"), m._ss_ml_rel(1, b"a/../b"), m._ss_ml_rel(2, b"/etc/x")) == ("0/a/b.pem", "1/blob", "2/blob"),
          str((m._ss_ml_rel(0, b"a/b.pem"), m._ss_ml_rel(1, b"a/../b"), m._ss_ml_rel(2, b"/etc/x"))))
    pem = _SS_PEM_BEG.encode() + b"\nAAA\n" + _SS_PEM_END.encode() + b"\n"
    c, old = "c" * 40, "9" * 40
    files = {c: [(b"k.pem", "1" * 40, b"100644", old), (b"link.pem", "2" * 40, b"120000", old), (b"new.pem", "3" * 40, b"100644", "0" * 40),
                 (b"big.pem", "4" * 40, b"100644", old)]}
    blobs = {"got": {"1" * 40: pem, "2" * 40: pem, "3" * 40: pem, "4" * 40: None}, "order": [], "names": {}, "late": False}
    cands = m._ss_ml_cands(files, blobs)
    check("候選只收改到的一般檔、讀得到內容的(符號連結、新增的檔、太大讀不到的 big.pem 不收)", [x[0] for x in cands] == [b"k.pem"], str(cands))
    tmp = Path(tempfile.mkdtemp(prefix="ss-mut3-"))
    try:
        err = tmp / "err.txt"
        err.write_text("", encoding="utf-8")
        m._ss_spawn_wait = lambda *a, **kw: (0, None, str(err))
        m._ss_touched = lambda *a, **kw: {}
        box = {}
        kind, e = _ss_mut_raises(lambda: box.update(got=m._ss_multiline("/nonexistent", "gitleaks", str(tmp), files, blobs, [],
                                                                       time.monotonic() + 600, None, {})))
        got = box.get("got", ("",))[0]
        check("補掃工具回 0(沒有多行命中)→ 照常、回空清單", kind is None and got == [], f"{kind} {e} {got}")
    finally:
        _sh.rmtree(tmp, ignore_errors=True)

def t_secret_scan_module_constants_edges():
    """秘密掃描模組層的正則與常數直接餵:工具輸出的時間戳、色碼、錯誤等級、掃了幾筆;補掃候選與 PEM 開頭行;空檔物件;可執行檔;
    時間上限與排除上限(計劃條款寫死的數字)。應抓到的錯:一位數小時或下午的時間戳沒剝掉、色碼沒剝掉,錯誤行認不出來(工具出錯卻判乾淨);
    行中間出現 ERR 字樣被當成錯誤行;FTL 沒當成錯誤;「1 commit scanned」讀不出筆數、別的數字被當成掃了幾筆;
    補掃候選又加回只認 PEM 字樣的預篩;小寫標籤被當成私鑰開頭;新增空檔被算成有內容;可執行檔不補掃;上限數字跟計劃不一樣。"""
    import types
    m = _ss_mut_mod()
    for label, line in (("一位數小時、下午", "9:05PM ERR boom"), ("上午", "10:05AM FTL dead"), ("有色碼", "\x1b[31mERR\x1b[0m boom")):
        sc, errs, last = m._ss_tool_lines(line + "\n")
        check(f"工具輸出:{label} → 認成錯誤行", len(errs) == 1, f"{errs!r} {last!r}")
    sc, errs, last = m._ss_tool_lines("9:05PM INF nothing ERR here\n")
    check("★對照★ 行中間有 ERR 字樣 → 不是錯誤行", errs == [], repr(errs))
    for text, want in (("9:05PM INF 1 commit scanned.\n", 1), ("9:05PM INF 12 commits in 3 batches; 7 commits scanned.\n", 7)):
        sc, errs, last = m._ss_tool_lines(text)
        check(f"掃了幾筆:{text.strip()} → {want}", sc == want, repr(sc))
    c, old = "c" * 40, "9" * 40
    pem = _SS_PEM_BEG.encode() + b"\nAAA\n" + _SS_PEM_END.encode() + b"\n"
    files = {c: [(b"a.txt", "1" * 40, b"100644", old), (b"run.sh", "2" * 40, b"100755", old)]}
    blobs = {"got": {"1" * 40: b"---\nnot a key ---\n", "2" * 40: pem}, "order": [], "names": {}, "late": False}
    check("補掃候選:不另做字面預篩(沒有 PEM 字樣的也收)、可執行檔照收", [x[0] for x in m._ss_ml_cands(files, blobs)] == [b"a.txt", b"run.sh"], "")
    h = {"start": 1, "end": 1}
    m._ss_pem_extend(h, [b"-----BEGIN not-a-key-----", b"AAA", b""])
    check("小寫或帶連字號的標籤 → 不是私鑰開頭、不延伸", h["end"] == 1, str(h))
    ns = types.SimpleNamespace
    sha, empty = "d" * 40, "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"
    m._lens_git = lambda root, *a, **kw: (ns(returncode=0, stdout=sha + "\n") if a[0] == "rev-list" else
                                          ns(returncode=0, stdout=sha.encode() + b"\0:000000 100644 " + b"0" * 40 + b" " + empty.encode() + b" A\0e.txt\0"))
    got = m._ss_count("/nonexistent", ["HEAD"], 33)
    check("只新增一支空檔 → 1 筆要掃、0 筆有內容", got[0] == 1 and got[1] == 0, str(got[:2]))
    check("排除上限 512 筆(計劃 S111)、時間上限最多 86400 秒(計劃 budget_sec 的範圍)", m._SS_EXCL_MAX == 512 and m._SS_BUDGET_MAX == 86400,
          f"{m._SS_EXCL_MAX} {m._SS_BUDGET_MAX}")
    for v, ok in ((86400, True), (86401, False)):
        r = m._ss_cfg_parse(('{"secret_scan": {"gate": "block", "budget_sec": %d}}' % v).encode())
        check(f"budget_sec {v} → {'收' if ok else '讀不懂'}", (r[2] is None) == ok, str(r))

def t_secret_scan_tool_state_edges():
    """叫工具與狀態檔那一層的小判斷直接餵:工具逾時、讀錯誤輸出、問版本、剩餘時間剛好用完、判工具結果、記憶體上限、狀態檔讀寫的上下限。
    應抓到的錯:工具逾時沒丟沒掃;讀不到錯誤輸出時回 None 讓後面崩;問到版本卻回 None;版本太舊時沒說要安裝;剩 0 秒還叫工具、剩 0.5 秒卻說用完;
    離開碼 126 沒說要安裝;被訊號 1 結束說成離開碼 -1;有還沒放行的命中時又因錯誤行判沒掃;錯誤行沒附去看 git 設定的提示;
    記憶體剛好等於上限就停掉、讀不到記憶體時當成超過;等待秒數是負的或被墊到 1 秒;沒給工作目錄時沒用 src;
    狀態檔的已用秒數 0 被拒、10 億被收、型別不對照收、超過 1MB 照讀、整個不是物件照收;第一次寫狀態檔時已用秒數不是從 0 起算;花掉的秒數算不出來、沒叫工具也記秒數。"""
    import time, types, tempfile, shutil as _sh, json as _j
    m = _ss_mut_mod()
    ns = types.SimpleNamespace
    kind, e = _ss_mut_raises(lambda: m._ss_tool_rc(None))
    check("工具逾時 → 沒掃、記成逾時", kind == "_SsNotScanned" and e.timed_out is True, f"{kind} {e}")
    check("讀不到錯誤輸出 → 空字串", m._ss_read_text("/nonexistent/x.err", 100) == "", "")
    tmp = Path(tempfile.mkdtemp(prefix="ss-mut5-"))
    try:
        out = tmp / "version.out"
        seq = []

        def spawn(argv, t, name, timeout, env_edit, rss=False, cwd=None):
            seq.append(name)
            return (None if len(seq) == 1 else 0), str(out), str(tmp / "e")
        m._ss_spawn_wait = spawn
        out.write_text("8.30.1\n", encoding="utf-8")
        check("問版本第一次逾時、第二次回 8.30.1 → 回版本字串", m._ss_tool_version("gitleaks", str(tmp), None) == "8.30.1" and len(seq) == 2, str(seq))
        seq.clear()
        out.write_text("8.18.0\n", encoding="utf-8")
        kind, e = _ss_mut_raises(lambda: m._ss_tool_version("gitleaks", str(tmp), None))
        check("版本 8.18.0 太舊 → 沒檢查、要印怎麼裝", kind == "_SsUnchecked" and e.install is True, f"{kind} {e}")
        (tmp / "scan.err").write_text("", encoding="utf-8")
        called = []
        m._ss_tool_version = lambda *a: "8.30.1"
        m._ss_spawn_wait = lambda argv, t, name, left, *a, **kw: (called.append(left) or 0, None, str(tmp / "scan.err"))
        real_time = m.time
        m.time = ns(monotonic=lambda: 100.0)
        try:
            kind, e = _ss_mut_raises(lambda: m._ss_run_tool("/nonexistent", "gitleaks", str(tmp), [], 100.0, "/g"))
            check("問完版本剩 0 秒 → 沒掃、記成逾時、不叫工具", kind == "_SsNotScanned" and e.timed_out is True and called == [], f"{kind} {e} {called}")
            kind, e = _ss_mut_raises(lambda: m._ss_run_tool("/nonexistent", "gitleaks", str(tmp), [], 100.5, "/g"))
            check("★對照★ 剩 0.5 秒 → 照叫工具、給它 0.5 秒", kind is None and called == [0.5], f"{kind} {e} {called}")
        finally:
            m.time = real_time
    finally:
        _sh.rmtree(tmp, ignore_errors=True)
    kind, e = _ss_mut_raises(lambda: m._ss_judge(126, 1, [], "", 1, []))
    check("離開碼 126 → 沒檢查、要印怎麼裝", kind == "_SsUnchecked" and e.install is True, f"{kind} {e}")
    kind, e = _ss_mut_raises(lambda: m._ss_judge(-1, 1, [], "", 1, []))
    check("被訊號 1 結束 → 訊息講訊號", kind == "_SsNotScanned" and "被訊號 1" in str(e), f"{kind} {e}")
    kind, e = _ss_mut_raises(lambda: m._ss_judge(m._SS_EXIT_HIT, 1, ["ERR x"], "", 1, [{"x": 1}]))
    check("有還沒放行的命中 → 照擋的路走,不因錯誤行改判沒掃", kind is None, f"{kind} {e}")
    kind, e = _ss_mut_raises(lambda: m._ss_judge(0, 1, ["ERR x"], "", 1, []))
    check("沒有命中、有錯誤行 → 沒掃、附去看 git 設定的提示", kind == "_SsNotScanned" and e.hint_git is True, f"{kind} {e}")
    cap = m._SS_RSS_MAX
    for rss, want in ((None, False), (cap, False), (cap + 1, True), (3 * 1024 ** 3, True)):
        m._choice_sg_rss = lambda pid, v=rss: v
        check(f"記憶體 {rss} → 超過上限:{want}", m._ss_rss_over(ns(pid=1)) is want, "")
    seen = {}
    m = _ss_mut_mod()                  # 上面換掉了 _ss_spawn_wait,這段要原版
    m._lint_spawn = lambda _n, cwd, **kw: seen.update(cwd=cwd) or ns(pid=1)
    m._lint_wait = lambda proc, timeout, **kw: seen.update(timeout=timeout) or (0, False)
    m._ss_spawn_wait(["x"], "/t", "n", -5, None)
    check("等待秒數不是負的、不被墊高;沒給工作目錄時用 src", seen == {"cwd": "/t/src", "timeout": 0.0}, str(seen))
    tmp = Path(tempfile.mkdtemp(prefix="ss-mut5b-"))
    try:
        p = tmp / "st.json"
        sha = "a" * 40

        def load(obj=None, raw=None):
            p.write_bytes(raw if raw is not None else _j.dumps(obj).encode())
            return m._ss_state_load(str(p))
        base = {"tips": [sha], "used": 0, "timed_out": False}
        check("已用 0 秒 → 收", load(base) == {"tips": [sha], "used": 0.0, "timed_out": False, "mains": None, "said_skip": False}, str(load(base)))
        extra = dict(base, mains=[sha], said_skip=True)
        check("問到的遠端主線、略過提醒印過了沒 → 照讀;形狀不對當沒有、其他格照收", (load(extra)["mains"], load(extra)["said_skip"]) == ([sha], True)
              and all((load(dict(base, mains=bad, said_skip=1)) or {}).get("mains", 0) is None and load(dict(base, said_skip=1))["said_skip"] is False for bad in ("x", ["zz"], [1], {})), "")
        check("已用 999999999 秒 → 收;10 億 → 當成沒有", load(dict(base, used=999999999)) is not None and load(dict(base, used=1e9)) is None, "")
        check("已用 -0.5 秒 → 當成沒有", load(dict(base, used=-0.5)) is None, "")
        for label, bad in (("已用秒數是字串", dict(base, used="1")), ("已用秒數是布林", dict(base, used=True)), ("逾時不是布林", dict(base, timed_out=1)),
                           ("頂端不是編號", dict(base, tips=["zz"])), ("頂端不是清單", dict(base, tips=sha)), ("整個不是物件", [base])):
            check(f"狀態檔{label} → 當成沒有", load(bad) is None, str(load(bad)))
        head = _j.dumps(base).encode()[:-1]          # 少了結尾的 }:結尾那個 } 落在第幾個位元組決定讀不讀得完
        exact = head + b" " * (1024 * 1024 - 1 - len(head)) + b"}"
        over = head + b" " * (1024 * 1024 - len(head)) + b"}"
        check("★前置★ 兩份都是合法 JSON、長度是 1MB 與 1MB+1", len(exact) == 1024 * 1024 and len(over) == 1024 * 1024 + 1
              and _j.loads(exact) == _j.loads(over), "")
        check("狀態檔剛好 1MB → 照讀;1MB+1 → 讀不完、當成沒有", load(raw=exact) is not None and load(raw=over) is None, "")
        m._write_bytes_atomic = lambda path, data: seen.update(saved=_j.loads(data))
        m._ss_state_save(str(p), None, 2.5, tip=sha)
        check("第一次寫狀態檔 → 已用秒數從 0 起算、沒逾時", seen["saved"] == {"tips": [sha], "used": 2.5, "timed_out": False}, str(seen["saved"]))
    finally:
        _sh.rmtree(tmp, ignore_errors=True)
    t0 = time.monotonic() - 1.0
    check("要叫工具的 ref 花掉的秒數 → 從開始叫工具那一刻起算的正小數;沒走到叫工具 → 0", isinstance(m._ss_spent({"t_tool": t0}), float)
          and m._ss_spent({"t_tool": t0}) >= 1.0 and m._ss_spent({}) == 0.0 and m._ss_spent({"t_tool": None}) == 0.0, "")
    # _ss_main 的四個出口(乾淨、沒掃、沒檢查、內部例外)都要把「叫工具這一段」的秒數記進狀態檔:叫工具之後才發現的問題也花了共用預算
    sha = "a" * 40
    m._lens_full_sha = lambda root, rev: sha
    m._lens_git = lambda *a, **kw: None
    m._push_mainlines = lambda *a, **kw: ([], None)
    m._ss_settings = lambda *a, **kw: {"mode": "block", "pushed_bad": None, "budget": 60, "notes": [], "relax": None, "by_main": False, "require": False}
    m._ss_ai_note = lambda root: None
    m._ss_state_load = lambda path: {"tips": [], "used": 0.0, "timed_out": False}
    m._ss_unchecked = lambda root, e, ctx: 3
    m._ss_not_scanned = lambda root, ctx, e: 1
    saved = []
    m._ss_state_save = lambda path, prev, elapsed, tip=None, timed_out=False, carry=None: saved.append((elapsed, tip, timed_out))
    for label, exc in (("乾淨", None), ("沒掃(逾時)", m._SsNotScanned("逾時", timed_out=True)), ("沒檢查", m._SsUnchecked("工具太舊")),
                       ("內部例外", RuntimeError("boom"))):
        def scan(root, ctx, *a, exc=exc):
            ctx["t_tool"], ctx["avail"] = time.monotonic() - 2.0, 60
            if exc is not None:
                raise exc
            return 0
        m._ss_scan = scan
        saved.clear()
        kind, e = _ss_mut_raises(lambda: m._ss_main("/nonexistent", ("0" * 40, sha), "origin", "refs/heads/x", "st.json", {}))
        check(f"_ss_main {label}:叫工具這一段的 2 秒記進狀態檔(只記一次)", len(saved) == 1 and saved[0][0] >= 2.0
              and (kind == "RuntimeError") == (label == "內部例外"), f"{kind} {e} {saved}")

def t_secret_scan_multiline_report_edges():
    """補掃工具報了命中之後那一圈直接餵(工具換成寫好報告的假程序):私鑰開頭單行要延伸到 END 才算多行、單行命中不重複報、
    這一圈也看截止時間。應抓到的錯:補掃的命中沒延伸、被當成單行丟掉(檔裡頭尾沒動、只換中間的私鑰無聲放過);單行命中被補掃重報一次;
    讀報告那一圈截止時間過了還在算、或沒記成逾時。"""
    import time, json as _j, tempfile, shutil as _sh
    pem = _SS_PEM_BEG.encode() + b"\nAAA\n" + _SS_PEM_END.encode() + b"\nx\nTOKEN=1\n"
    c, old, o = "c" * 40, "9" * 40, "1" * 40
    files = {c: [(b"k.pem", o, b"100644", old)]}
    blobs = {"got": {o: pem}, "order": [], "names": {}, "late": False}

    def run(late_after=None):
        m = _ss_mut_mod()
        tmp = Path(tempfile.mkdtemp(prefix="ss-mut6-"))
        try:
            (tmp / "err").write_text("", encoding="utf-8")
            rep = [{"RuleID": "private-key", "File": "ml/0/k.pem", "StartLine": 2, "EndLine": 2, "Commit": ""},
                   {"RuleID": "generic", "File": "ml/0/k.pem", "StartLine": 6, "EndLine": 6, "Commit": ""}]

            def spawn(argv, t, name, timeout, env_edit, rss=False, cwd=None):
                (tmp / "ml-report.json").write_text(_j.dumps(rep), encoding="utf-8")
                return m._SS_EXIT_HIT, None, str(tmp / "err")
            m._ss_spawn_wait = spawn
            m._ss_touched = lambda *a: {(old, o): [(2, 2), (5, 5)]}
            if late_after is not None:
                n = {"i": 0}

                def late(dl):
                    n["i"] += 1
                    return n["i"] > late_after
                m._ss_late = late
            box = {}
            kind, e = _ss_mut_raises(lambda: box.update(out=m._ss_multiline("/nonexistent", "gitleaks", str(tmp), files, blobs, [],
                                                                            time.monotonic() + 600, None, {})))
            return kind, e, box.get("out", (None,))[0]
        finally:
            _sh.rmtree(tmp, ignore_errors=True)
    kind, e, out = run()
    got = [(h["rule"], h["start"], h["end"]) for h in out or []]
    check("私鑰開頭單行 → 延伸到第 3 行、算進補掃命中;第 5 行的單行命中不重報", kind is None and got == [("private-key", 1, 3)], f"{kind} {e} {got}")
    kind, e, out = run(late_after=1)
    check("寫完暫存、讀報告那一圈截止時間已過 → 沒掃、記成逾時", kind == "_SsNotScanned" and e.timed_out is True, f"{kind} {e} {out}")
    # 檔名超過系統上限(單段 255 位元組)→ 寫暫存失敗,退成 <k>/blob;工具照 ml/0/blob 報回來要對得上、內容要真的寫進去
    long_name = b"d/" + b"x" * 300 + b".pem"
    m = _ss_mut_mod()
    tmp = Path(tempfile.mkdtemp(prefix="ss-mut6b-"))
    try:
        (tmp / "err").write_text("", encoding="utf-8")

        def spawn2(argv, t, name, timeout, env_edit, rss=False, cwd=None):
            wrote = (tmp / "ml" / "0" / "blob").read_bytes() if (tmp / "ml" / "0" / "blob").exists() else b""
            rep = [{"RuleID": "private-key", "File": "ml/0/blob", "StartLine": 2, "EndLine": 2, "Commit": ""}] if wrote == b"\n" + pem else []
            (tmp / "ml-report.json").write_text(_j.dumps(rep), encoding="utf-8")
            return (m._SS_EXIT_HIT if rep else 0), None, str(tmp / "err")
        m._ss_spawn_wait = spawn2
        m._ss_touched = lambda *a: {(old, o): [(2, 2)]}
        box = {}
        kind, e = _ss_mut_raises(lambda: box.update(out=m._ss_multiline("/nonexistent", "gitleaks", str(tmp), {c: [(long_name, o, b"100644", old)]},
                                                                        blobs, [], time.monotonic() + 600, None, {})))
        got = [(h["file"], h["start"], h["end"]) for h in box.get("out", ((),))[0]]
        check("檔名太長寫不出暫存 → 退成 0/blob、內容照寫、命中對得回原檔名", kind is None and got == [(long_name.decode(), 1, 3)], f"{kind} {e} {got}")
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


def t_secret_scan_even_if_off():
    """[雲端試跑 S14] 專案沒開秘密掃描(沒有設定檔、明寫 off 兩種):手動帶 --even-if-off 照掃、有假金鑰就命中,設了略過變數照略過;
    不帶照舊是沒開、工具一次都沒叫;推送前模式帶它是用法錯。判準來源:Projects/雲端試跑_計劃 預期值表 S14。翻紅釘:帶了旗標仍回沒開。"""
    import json as _j
    for what, cfg in (("沒有設定檔", None), ("明寫 off", "off")):
        root, helper = _ss_repo(cfg=cfg), _ss_helper()
        c, _tok = _ss_leak(root)
        _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env")])
        args = ("--diff", "main..feat", "--json")
        rc, out = _ss_run(root, *args, helper=helper)
        check(f"{what}、不帶旗標 → 沒開、沒叫工具", rc == 0 and '"off"' in out and not _ss_calls(helper), out)
        rc, out = _ss_run(root, *args, "--even-if-off", helper=helper)
        got = _j.loads(out)
        check(f"{what}、帶旗標 → 掃完、1 筆命中", rc == 0 and got["status"] == "scanned" and [h["file"] for h in got["hits"]] == ["conf/app.env"], out)
        rc, out = _ss_run(root, *args, "--even-if-off", helper=helper, env={"LUMOS_SKIP_SECRET_SCAN": "1"})
        check(f"{what}、帶旗標又設略過變數 → 照講是略過,不當成掃過", rc == 0 and _j.loads(out)["status"] == "skipped-env", out)
        rc, out = _ss_run(root, *args[:2], "--even-if-off", helper=helper)
        check(f"{what}、人讀模式帶旗標 → 有命中就回 1", rc == 1 and len(_ss_fps(out)) == 1, f"{rc} {out}")
        _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env")])
        rc, out = _ss_run(root, *_ss_push(root), "--even-if-off", helper=helper)
        check(f"{what}、推送前模式帶它 → 用法錯、沒叫工具", rc == 2 and "--even-if-off" in out and not _ss_calls(helper), f"{rc} {out}")
