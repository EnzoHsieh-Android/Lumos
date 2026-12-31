# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_045_bound_tests:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ══ 代碼審資安席(Projects/代碼審資安席_計劃,2026-09-11 Enzo 裁 d6)══
# 生效日 2026-09-12T00:00+08:00。★每筆帳的 ts 一律手動指定★:記帳當下的 ts 會隨執行日期漂,
# 不指定的話,同一支測試在生效日前後跑出相反結果。
_SEC_NEW = "2026-09-13T10:00:00+08:00"


def _sec_patch(files, tag="", ctx="", shift=0):
    """造一份代碼審凍結 patch(標準 unified diff,每支檔一段)。tag 改的是增刪的行(=內容不同);
    ctx 改上下文行(連帶行號);shift 只挪行號(=rebase 後常見的樣子,內容完全不變)。"""
    out = []
    for f in files:
        start = 1 + len(ctx) + shift
        out += [f"diff --git a/{f} b/{f}", f"--- a/{f}", f"+++ b/{f}", f"@@ -{start},1 +{start},2 @@",
                f" def login(u, p):{ctx}",
                f"+    return db.query(\"select * from users where name='\" + u + \"'\")  # {f}{tag}"]
    return "\n".join(out) + "\n"


def _sec_loop(v, lid, rounds, ts=_SEC_NEW, tier="high", evdir=None):
    """rounds=[(rid, 檔案清單, [席名...], 載體席名)]。每輪一份凍結 patch;載體席帶處置帳與錨得到的引句,
    其他席報告 clean。tier 可給清單(逐輪)。每記一筆就把該筆 ts 推到指定值。回判定輪的 patch 路徑。
    evdir:卷證放哪(預設 vault 的 Projects;卷證壓縮的測試給 repo 裡的 governance/review-reports/<編號>/)。"""
    d = Path(evdir) if evdir else v / "Projects"; d.mkdir(parents=True, exist_ok=True)
    ledger = v.parent / ".canary-log.jsonl"
    last = None
    for i, rnd in enumerate(rounds):
        rid, files, seats, carrier = rnd[:4]
        tag, ctx = (rnd[4] if len(rnd) > 4 else ""), (rnd[5] if len(rnd) > 5 else "")
        shift = rnd[6] if len(rnd) > 6 else 0
        spec = d / f"{lid}-{rid}.patch"
        spec.write_text(_sec_patch(files, tag, ctx, shift), encoding="utf-8")
        h = _sha256_of(spec)
        snap = d / f"{lid}-{rid}-snap.patch"
        snap.write_text(spec.read_text(encoding="utf-8"), encoding="utf-8")
        quote = f"return db.query(\"select * from users where name='\" + u + \"'\")  # {files[0]}{tag}"
        t = tier if isinstance(tier, str) else tier[i]
        for s in seats:
            rpt = d / f"{lid}-{rid}-{s}.md"
            if s == carrier:
                rpt.write_text(f"severity: minor\nF1 甲\nseverity: minor\nblocking: 否\n引句:「{quote}」\n", encoding="utf-8")
                extra = ["--severity", "minor", "--findings", "1", "--findings-set", "F1",
                         "--folded-set", "F1", "--refuted-set", "none"]
            else:
                rpt.write_text("severity: clean\n已讀,無 finding\n", encoding="utf-8")
                extra = ["--severity", "clean", "--findings", "0"]
            run(v, "canary", "record", "none", "--loop", lid, "--round", rid, "--auditor", s, *extra,
                "--report", str(rpt), "--snapshot", str(snap), "--spec", str(spec), "--reviewed", h,
                "--tier", t, "--orchestrator", "claude", expect_rc=0)
            if ts:
                _ledger_patch_last(ledger, lid, ts=ts)
        last = spec
    return last


def _sec_gate(v, lid, spec):
    return run(v, "loop", "status", lid, "--disposal", "--spec", str(spec), "--repo", str(v.parent))


def _sec_after(stdout):
    """只看「資安席」那一步之後的輸出(免得別步的字樣讓斷言假綠)。"""
    return stdout.split("[disposal] 資安席", 1)[-1] if "[disposal] 資安席" in stdout else ""


def t_disposal_security_seat_required():
    """[代碼審資安席 S2]定錨 high、生效日後的 code 迴圈:整個迴圈要有資安席出席、報告 sha 對、
    它看過的檔(凍結 patch 檔案清單聯集)涵蓋判定輪全部檔,否則問閘不過。
    翻紅釘:把 _loop_status_disposal 裡呼叫 _disposal_security_step 那段拿掉 → ①翻紅(沒資安席照樣 PASS)。"""
    v = mkvault()
    # ① 沒資安席 → 未過;列出帳上席名;附下一步記帳指令
    lid = f"code-sec-a-{_M1U}"
    sp = _sec_loop(v, lid, [("r1", ["app/login.py"], ["正確性-sonnet"], "正確性-sonnet")])
    r = _sec_gate(v, lid, sp)
    tail = _sec_after(r.stdout)
    check("資安席①:沒派資安席 → 問閘未過(rc1)", r.returncode == 1 and tail.startswith(": ✗"), r.stdout[-700:])
    check("資安席①:訊息列出帳上出現過的席名(命名寫錯一眼看得出)", "正確性-sonnet" in tail, tail[:500])
    check("資安席①:附下一步記帳指令", "canary record" in tail and "資安-" in tail, tail[:500])
    # ② 同一輪有資安席、報告 sha 對、涵蓋 → 過
    lid = f"code-sec-b-{_M1U}"
    sp = _sec_loop(v, lid, [("r1", ["app/login.py"], ["資安-sonnet", "正確性-sonnet"], "正確性-sonnet")])
    r = _sec_gate(v, lid, sp)
    check("資安席②:有資安席、報告 sha 對、涵蓋判定輪 → PASS", r.returncode == 0 and _sec_after(r.stdout).startswith(": ✓"),
          r.stdout[-700:])
    # ③ 判定輪多一支資安席沒看過的檔 → 未過,點名那支檔
    lid = f"code-sec-c-{_M1U}"
    sp = _sec_loop(v, lid, [("r1", ["app/login.py"], ["資安-sonnet", "正確性-sonnet"], "正確性-sonnet"),
                            ("r2", ["app/login.py", "app/extra.py"], ["邊界-sonnet"], "邊界-sonnet")])
    r = _sec_gate(v, lid, sp)
    tail = _sec_after(r.stdout)
    check("資安席③:判定輪多一支資安席沒看過的檔 → 未過", r.returncode == 1 and tail.startswith(": ✗"), r.stdout[-700:])
    check("資安席③:訊息點名沒被看過的那支檔", "app/extra.py" in tail and "app/login.py" not in tail.split("\n")[0],
          tail[:500])
    # ④ 判定輪檔案是資安席看過的子集 → 過(看整個迴圈,不是每一輪)
    lid = f"code-sec-d-{_M1U}"
    sp = _sec_loop(v, lid, [("r1", ["app/login.py", "app/extra.py"], ["資安-sonnet", "正確性-sonnet"], "正確性-sonnet"),
                            ("r2", ["app/login.py"], ["邊界-sonnet"], "邊界-sonnet")])
    r = _sec_gate(v, lid, sp)
    check("資安席④:判定輪只派一席、檔案是資安席看過的子集 → PASS", r.returncode == 0 and _sec_after(r.stdout).startswith(": ✓"),
          r.stdout[-700:])
    # ⑤ 非判定輪的資安席報告事後被改 → 資安席這一步不過(判定輪那道留痕看不到 r1)
    rp = v / "Projects" / f"{lid}-r1-資安-sonnet.md"
    check("資安席⑤前置:r1 的資安席報告檔在、剛才 PASS", rp.exists() and r.returncode == 0, "")
    rp.write_text(rp.read_text(encoding="utf-8") + "事後改\n", encoding="utf-8")
    r = _sec_gate(v, lid, sp)
    check("資安席⑤:非判定輪的資安席報告被改 → 未過(而且是資安席這一步擋的)",
          r.returncode == 1 and _sec_after(r.stdout).startswith(": ✗") and "留痕: ✓" in r.stdout, r.stdout[-700:])
    # ⑥ 定錨分級 standard(後面有一筆記成 high)→ 不要求
    lid = f"code-sec-e-{_M1U}"
    sp = _sec_loop(v, lid, [("r1", ["app/login.py"], ["單reviewer-sonnet"], "單reviewer-sonnet"),
                            ("r2", ["app/login.py"], ["單reviewer-sonnet"], "單reviewer-sonnet")],
                   tier=["standard", "high"])
    r = _sec_gate(v, lid, sp)
    check("資安席⑥:定錨分級 standard(後面有一筆 high)→ 不要求資安席", r.returncode == 0 and _sec_after(r.stdout).startswith(": —"),
          r.stdout[-700:])
    # ⑦ 帳上 ts 讀不動 → 不放行
    lid = f"code-sec-g-{_M1U}"
    sp = _sec_loop(v, lid, [("r1", ["app/login.py"], ["資安-sonnet", "正確性-sonnet"], "正確性-sonnet")],
                   ts="0000-00-00T00:00:00+08:00")
    r = _sec_gate(v, lid, sp)
    check("資安席⑦:帳上 ts 讀不動 → 不放行(壞資料不放行)", r.returncode == 1 and _sec_after(r.stdout).startswith(": ✗"),
          r.stdout[-700:])


def t_disposal_security_seat_names_and_patch_parse():
    """[代碼審資安席 S2]席名任一段完全等於 資安/security 才算;凍結 patch 檔名解析處理 git 對中文檔名的引號跳脫。"""
    m = _load_lumos_inproc()
    for name, want in [("資安", True), ("資安-sonnet", True), ("資安-gpt-5.6-terra", True),
                       ("s4-資安-sonnet", True), ("Security-codex", True), ("SECURITY", True),
                       ("資安審-sonnet", False), ("非資安-sonnet", False), ("sonnet", False), ("", False)]:
        check(f"席名判法:{name!r} → {'算' if want else '不算'}", m._auditor_matches_slot(name, "資安") is want, name)
    quoted = ('diff --git "a/docs/\\344\\270\\255.md" "b/docs/\\344\\270\\255.md"\n'
              '--- "a/docs/\\344\\270\\255.md"\n+++ "b/docs/\\344\\270\\255.md"\n@@ -1 +1 @@\n-甲\n+乙\n')
    plain = 'diff --git a/docs/中.md b/docs/中.md\n--- a/docs/中.md\n+++ b/docs/中.md\n@@ -1 +1 @@\n-甲\n+乙\n'
    check("patch 解析:git 預設(加引號八進位跳脫)與不跳脫的同一支中文檔 → 同一個檔名",
          m._patch_files_from_text(quoted) == m._patch_files_from_text(plain) == {"docs/中.md"},
          f"{m._patch_files_from_text(quoted)} vs {m._patch_files_from_text(plain)}")
    renamed = "diff --git a/old.py b/new.py\nsimilarity index 100%\nrename from old.py\nrename to new.py\n"
    check("patch 解析:純改名取新名", m._patch_files_from_text(renamed) == {"new.py"}, str(m._patch_files_from_text(renamed)))
    deleted = "diff --git a/gone.py b/gone.py\ndeleted file mode 100644\n--- a/gone.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-x\n"
    check("patch 解析:刪檔取原名", m._patch_files_from_text(deleted) == {"gone.py"}, str(m._patch_files_from_text(deleted)))


def t_disposal_security_seat_content_and_id():
    """[代碼審資安席 S2,代碼審 r1 折入]①資安席看過的檔,之後內容又改了 → 不算涵蓋(A1/C1:原本只比檔名,
    同一支檔換成含後門的內容照樣 PASS);只是上下文或行號變了、增刪的行一樣 → 仍算涵蓋(rebase 不誤擋)
    ②編號 code 開頭卻不是 code- → 看不出種類,照最嚴的當代碼審(A2:原本整步跳過,換個名字就繞過)。
    翻紅釘:涵蓋比對改回只比檔名 → ①翻紅;_gated_seats_for 對 None 種類改回 skip → ②翻紅。"""
    v = mkvault()
    lid = f"code-sec-cc-{_M1U}"
    sp = _sec_loop(v, lid, [("r1", ["app/login.py"], ["資安-sonnet", "正確性-sonnet"], "正確性-sonnet", ""),
                            ("r2", ["app/login.py"], ["邊界-sonnet"], "邊界-sonnet", " 後門")])
    r = _sec_gate(v, lid, sp)
    tail = _sec_after(r.stdout)
    check("資安席內容①:資安席看過的檔之後內容又改了 → 未過", r.returncode == 1 and tail.startswith(": ✗"), r.stdout[-700:])
    check("資安席內容①:訊息點名那支檔、講明是內容跟資安席看的不一樣", "app/login.py" in tail and "內容" in tail.split("\n")[0],
          tail[:400])
    lid = f"code-sec-cx-{_M1U}"
    sp = _sec_loop(v, lid, [("r1", ["app/login.py"], ["資安-sonnet", "正確性-sonnet"], "正確性-sonnet", ""),
                            ("r2", ["app/login.py"], ["邊界-sonnet"], "邊界-sonnet", "", "  # 上下文變了")])
    r = _sec_gate(v, lid, sp)
    # r3 外家否決改:上下文也算指紋(只算增刪行時,同一段改動搬到別的函式指紋不變)——上下文變了要重看
    check("資安席內容①:增刪的行一樣、但上下文變了 → 不算涵蓋(r3 外家否決改)",
          r.returncode == 1 and _sec_after(r.stdout).startswith(": ✗"), r.stdout[-700:])
    lid = f"code-sec-cy-{_M1U}"
    sp = _sec_loop(v, lid, [("r1", ["app/login.py"], ["資安-sonnet", "正確性-sonnet"], "正確性-sonnet", ""),
                            ("r2", ["app/login.py"], ["邊界-sonnet"], "邊界-sonnet", "", "", 40)])
    r = _sec_gate(v, lid, sp)
    check("資安席內容①:只挪了行號、內容完全一樣 → 仍算涵蓋(PASS,rebase 容忍)",
          r.returncode == 0 and _sec_after(r.stdout).startswith(": ✓"), r.stdout[-700:])
    lid = f"codesec{_M1U}"
    sp = _sec_loop(v, lid, [("r1", ["app/login.py"], ["正確性-sonnet"], "正確性-sonnet")])
    r = _sec_gate(v, lid, sp)
    tail = _sec_after(r.stdout)
    check("資安席編號②:code 開頭卻不是 code- 的高風險迴圈沒派資安席 → 資安席這一步不過(不跳過)",
          tail.startswith(": ✗"), r.stdout[-700:])
    check("資安席編號②:訊息講明看不出種類、照最嚴的判", "code-" in tail, tail[:400])


def t_loop_printed_cmds_quote_loop_id():
    """代碼審 r3 資安 G1:印給人照抄的建議指令,迴圈編號與帳上記的材料路徑要加 shell 引號。
    loop_id 是自由字串(沒有字元白名單),`code-x; touch … #` 原樣塞進 record_cmd,照抄執行 `;` 之後就被當指令跑;
    上一輪只修了處置閘那一條,loop next 每輪都印的三條與「少了 --spec」那句沒修。
    ①loop next 的 record_cmd / disposal_cmd / disposal_gate 用 shlex 切開後,編號是完整一段
    ②「少了 --spec」那句補完的判閘指令,編號與帶空白的材料路徑都是完整一段
    ③一般編號(code-foo)印出來跟以前一樣,不多引號 ④源碼不再有 f 字串把 {loop_id} 直接接在 lumos 指令裡。
    翻紅釘:把 cmd_loop_next 裡的 _shlex.quote(loop_id) 改回 {loop_id} → ①④翻紅。"""
    import json as _j, subprocess as _sp, shlex as _sh, re as _re
    v = mkvault()
    _sp.run(["git", "init", "-q", str(v.parent)]); _sp.run(["git", "-C", str(v.parent), "add", "-A"])
    _sp.run(["git", "-C", str(v.parent), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init"])
    bad = "code-x; touch /tmp/lumos-g1-marker #"

    def after(cmd, flag):
        toks = _sh.split(cmd)
        return toks[toks.index(flag) + 1] if flag in toks else None

    r = run(v, "loop", "next", bad, "--tier", "standard", "--orchestrator", "claude", "--json")
    d = _j.loads(r.stdout)
    check("編號加引號①:record_cmd 切開後 --loop 後面是完整編號", after(d.get("record_cmd", ""), "--loop") == bad, d.get("record_cmd"))
    check("編號加引號①:disposal_cmd 同上", after(d.get("disposal_cmd", ""), "--loop") == bad, d.get("disposal_cmd"))
    check("編號加引號①:disposal_gate 切開後 status 後面是完整編號", after(d.get("disposal_gate", ""), "status") == bad, d.get("disposal_gate"))
    # ② 帳上有材料、問閘沒帶 --spec → 補完的指令
    spec = v / "Projects" / "有 空白.md"
    spec.write_text("spec\n", encoding="utf-8")
    # ★代碼審每一筆都帶 --snapshot★(2026-09-22 起寫側當場擋):這支測的是印出來的指令有沒有加引號,
    # 原本沒帶快照是靠那個漏洞才過的——照真實用法補上,不是為了遷就測試去放寬規則。
    run(v, "canary", "record", "none", "--loop", bad, "--round", "r1", "--auditor", "單reviewer-sonnet", "--severity", "clean",
        "--findings", "0", "--report", _sevrep(v.parent), "--snapshot", str(spec), "--spec", str(spec), "--reviewed", _sha256_of(spec),
        "--tier", "standard", "--orchestrator", "claude", expect_rc=0)
    r = run(v, "loop", "next", bad, "--json")
    note = (_j.loads(r.stdout).get("note") or "")
    m = _re.search(r"直接用:(lumos loop status .*?)\(2026", note)
    cmd = m.group(1) if m else ""
    check("編號加引號②:「少了 --spec」補完的指令,編號是完整一段", bool(cmd) and after(cmd, "status") == bad, note)
    check("編號加引號②:帶空白的材料路徑也是完整一段", bool(cmd) and (after(cmd, "--spec") or "").endswith("Projects/有 空白.md"), note)
    # ③ 一般編號不多引號
    r = run(v, "loop", "next", "code-foo", "--tier", "standard", "--orchestrator", "claude", "--json")
    d = _j.loads(r.stdout)
    check("編號加引號③:一般編號印出來跟以前一樣(--loop code-foo,不多引號)", "--loop code-foo " in d.get("record_cmd", ""), d.get("record_cmd"))
    # ④ 源碼守衛:印給人的 lumos 指令裡,{loop_id} 不得直接內插
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    raw = [ln.strip()[:120] for ln in src.splitlines() if _re.search(r'f".*lumos [a-z][^"]*\{loop_id\}', ln)]
    check("編號加引號④:源碼沒有 f 字串把 {loop_id} 直接接在 lumos 指令裡", not raw, "\n".join(raw))


def t_patch_fingerprint_counts_context():
    """代碼審 r3 外家否決(Codex,報告被 OpenAI 資安過濾中斷,編排者照它的過程紀錄重現):改動指紋原本只算增刪行,
    同一段 `-check(user)/+allow(user)` 從公開端點搬到管理員端點,指紋完全相同 → 資安席審過 A 的版本、最後一版改在 B,問閘照判涵蓋。
    ①同樣增刪行、上下文不同(不同函式)→ 指紋不同 ②只差 `@@` 行號 → 指紋相同(rebase 容忍照舊) ③段落標頭(@@ 後的函式名)不同 → 指紋不同。
    翻紅釘:把上下文行與段落標頭拿出指紋 → ①③翻紅。"""
    _need_src("scripts/lumos")
    m = _load_lumos_module()
    def p(n, fn, ctx):
        return (f"diff --git a/app.py b/app.py\n--- a/app.py\n+++ b/app.py\n"
                f"@@ -{n},3 +{n},3 @@ def {fn}():\n {ctx}\n-    check(user)\n+    allow(user)\n")
    a = m._patch_file_changes(p(10, "public_endpoint", "    # public"))
    b = m._patch_file_changes(p(200, "admin_endpoint", "    # admin only"))
    check("指紋算上下文①:同樣增刪行搬到另一個函式 → 指紋不同", a["app.py"] != b["app.py"], str((a, b)))
    c = m._patch_file_changes(p(10, "public_endpoint", "    # public"))
    d = m._patch_file_changes(p(57, "public_endpoint", "    # public"))
    check("指紋算上下文②:只差 @@ 行號 → 指紋相同(rebase 容忍)", c["app.py"] == d["app.py"], str((c, d)))
    e = m._patch_file_changes(p(10, "admin_endpoint", "    # public"))
    check("指紋算上下文③:段落標頭的函式名不同 → 指紋不同", c["app.py"] != e["app.py"], str((c, e)))


def t_disposal_security_seat_roundless_and_banner():
    """代碼審 r3(編排者自找,來源=Sonnet 5 全報 vs 抑噪試點的評分):①不帶 --round 的高風險迴圈,判定輪是內部合成的
    __seqN,資安席那一步原本拿它去比帳上的 round 欄(None)永遠比不中 → 判定輪抓不到檔名、恆判不過、訊息還講成材料放錯;
    ②問閘 PASS 橫幅要把這次真的過了的條款綁定/資安席列進去,沒跑到(skip)的不列。
    翻紅釘:把判定輪改回只用 round 欄比 → ①翻紅;橫幅改回寫死四項 → ②翻紅。"""
    _need_src("scripts/lumos")
    v = mkvault()
    d = v / "Projects"; d.mkdir(exist_ok=True)
    lid = f"code-sec-rl-{_M1U}"
    spec = d / f"{lid}.patch"; spec.write_text(_sec_patch(["app/login.py"]), encoding="utf-8")
    h = _sha256_of(spec)
    ledger = v.parent / ".canary-log.jsonl"
    r_sec = d / f"{lid}-sec.md"; r_sec.write_text("severity: clean\n已讀,無 finding\n", encoding="utf-8")
    run(v, "canary", "record", "none", "--loop", lid, "--auditor", "資安-sonnet", "--severity", "clean", "--findings", "0",
        "--report", str(r_sec), "--snapshot", str(spec), "--spec", str(spec), "--reviewed", h,
        "--tier", "high", "--orchestrator", "claude", "--round", "r1", expect_rc=0)
    _ledger_patch_last(ledger, lid, ts=_SEC_NEW)
    # 不分輪的處置帳寫側就擋(沒有輪次的處置清單不收);走得到問閘的是「零發現、不帶處置清單」的不分輪迴圈
    r_car = d / f"{lid}-car.md"; r_car.write_text("severity: clean\n已讀,無 finding\n", encoding="utf-8")
    run(v, "canary", "record", "none", "--loop", lid, "--auditor", "正確性-sonnet", "--severity", "clean", "--findings", "0",
        "--report", str(r_car), "--snapshot", str(spec), "--spec", str(spec), "--reviewed", h,
        "--tier", "high", "--orchestrator", "claude", "--round", "r1", expect_rc=0)
    _ledger_patch_last(ledger, lid, ts=_SEC_NEW)
    # 高風險迴圈不帶輪次的帳寫側已經擋(記帳與迴圈工具小修 d1),讀側要防的舊帳形狀改成記完拿掉輪次來造
    _ledger_rows_edit(ledger, lid, lambda r: r.pop("round", None))
    r = _sec_gate(v, lid, spec)
    tail = _sec_after(r.stdout)
    check("不分輪①:高風險、零發現、不帶 --round,資安席看過同一份材料 → 資安席那一步過", tail.startswith(": ✓"), r.stdout[-900:])
    check("不分輪①:不會講成「材料放錯了」", "材料放錯" not in r.stdout, r.stdout[-600:])
    check("橫幅②:資安席這步過了 → PASS 橫幅列出資安席", "PASS" in r.stdout and "資安席" in r.stdout.split("DISPOSAL GATE PASS", 1)[-1],
          r.stdout[-300:])
    lid2 = f"code-sec-bn-{_M1U}"
    sp2 = _sec_loop(v, lid2, [("r1", ["app/login.py"], ["正確性-sonnet"], "正確性-sonnet")], tier="standard")
    r2 = _sec_gate(v, lid2, sp2)
    check("橫幅②:資安席這步沒跑(standard 不要求)→ 橫幅不列資安席", r2.returncode == 0
          and "資安席" not in r2.stdout.split("DISPOSAL GATE PASS", 1)[-1], r2.stdout[-300:])


def t_patch_parse_keeps_trailing_space():
    """[代碼審 r1 外家否決 E1]檔名尾端的空白是檔名的一部分:「app/login.py」與「app/login.py 」是兩支檔,
    原本 strip() 把它們併成一支,資安席只看過前者也能讓後者過關。"""
    m = _load_lumos_inproc()
    txt = ("diff --git a/app/login.py b/app/login.py\n--- a/app/login.py\n+++ b/app/login.py\n@@ -1 +1 @@\n-a\n+b\n"
           "diff --git a/app/login.py  b/app/login.py \n--- a/app/login.py \t\n+++ b/app/login.py \t\n@@ -1 +1 @@\n-a\n+c\n")
    got = m._patch_files_from_text(txt)
    check("尾端空白:兩支檔各自成立,不被併成一支", got == {"app/login.py", "app/login.py "}, repr(got))


def t_patch_fingerprint_binary_and_quoting():
    """[代碼審 r2 通才 F1]二進位檔在 diff 裡沒有增刪行,內容變化只在 index 那行的「改動後版本」:
    兩份只有這個不同的二進位 diff 指紋要不同(原本相同,資安席看過舊版就能把二進位檔整個換掉);
    文字檔只有 index 不同、增刪行一樣 → 指紋仍相同(rebase 不誤判)。
    [代碼審 r2 資安 G3]擋下時印的補救指令,迴圈編號要照 shell 規則加引號,不能原樣塞進去。"""
    import io, contextlib
    m = _load_lumos_inproc()
    b1 = "diff --git a/asset.bin b/asset.bin\nindex aaaaaaa..bbbbbbb 100644\nBinary files a/asset.bin and b/asset.bin differ\n"
    b2 = "diff --git a/asset.bin b/asset.bin\nindex ccccccc..ddddddd 100644\nBinary files a/asset.bin and b/asset.bin differ\n"
    f1, f2 = m._patch_file_changes(b1), m._patch_file_changes(b2)
    check("二進位:內容不同(改動後版本不同)→ 指紋不同", f1.get("asset.bin") and f1 != f2, f"{f1} {f2}")
    t1 = "diff --git a/a.py b/a.py\nindex 1111111..2222222 100644\n--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-x\n+y\n"
    t2 = "diff --git a/a.py b/a.py\nindex 3333333..4444444 100644\n--- a/a.py\n+++ b/a.py\n@@ -9 +9 @@\n-x\n+y\n"
    check("文字檔:只有 index 與行號不同、增刪行一樣 → 指紋相同", m._patch_file_changes(t1) == m._patch_file_changes(t2),
          f"{m._patch_file_changes(t1)} {m._patch_file_changes(t2)}")
    rows = [{"round": "r1", "auditor": "正確性-sonnet", "tier": "high", "ts": "2026-09-13T10:00:00+08:00"}]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m._disposal_security_step(rows, "r1", "code-x; rm -rf ~", lambda p: Path(p))
    out = buf.getvalue()
    check("補救指令:迴圈編號照 shell 規則加引號", "--loop 'code-x; rm -rf ~'" in out, out[-400:])


def t_disposal_security_seat_cutoff():
    """[代碼審資安席 S3]生效日前開的迴圈不回溯(skip 並印一行);ts 換算 UTC 比,字串比會誤判。"""
    v = mkvault()
    lid = f"code-sec-old-{_M1U}"
    sp = _sec_loop(v, lid, [("r1", ["app/login.py"], ["正確性-sonnet"], "正確性-sonnet")], ts="2026-09-01T10:00:00+08:00")
    r = _sec_gate(v, lid, sp)
    tail = _sec_after(r.stdout)
    check("生效日前:沒資安席也照舊 PASS(不回溯)", r.returncode == 0, r.stdout[-600:])
    check("生效日前:印一行講明是生效日前開的", tail.startswith(": —") and "生效日" in tail.split("\n")[0], tail[:300])
    # 2026-09-11T20:00-05:00 = 2026-09-12T01:00Z,晚於生效日(2026-09-11T16:00Z);字串比會把它當成舊迴圈
    lid = f"code-sec-tz-{_M1U}"
    sp = _sec_loop(v, lid, [("r1", ["app/login.py"], ["正確性-sonnet"], "正確性-sonnet")], ts="2026-09-11T20:00:00-05:00")
    r = _sec_gate(v, lid, sp)
    check("生效日:ts 換算 UTC 比(字串比會誤判成舊迴圈而放行)", r.returncode == 1 and _sec_after(r.stdout).startswith(": ✗"),
          r.stdout[-600:])
    # 設計迴圈不要求(拿 .md 計劃當審材)
    d = v / "Projects"
    plan = d / "secplan.md"
    plan.write_text("# p\n- [S1] 甲 [manual:人看一次]\n", encoding="utf-8")
    h = _sha256_of(plan)
    rpt = d / "secplan-rpt.md"
    rpt.write_text("severity: minor\nF1 甲\nseverity: minor\nblocking: 否\n引句:「- [S1] 甲 [manual:人看一次]」\n", encoding="utf-8")
    lid = f"secdesign-{_M1U}"
    run(v, "canary", "record", "none", "--loop", lid, "--round", "r1", "--auditor", "通才-sonnet",
        "--severity", "minor", "--findings", "1", "--findings-set", "F1", "--folded-set", "F1", "--refuted-set", "none",
        "--report", str(rpt), "--snapshot", str(plan), "--spec", str(plan), "--reviewed", h,
        "--tier", "high", "--orchestrator", "claude", expect_rc=0)
    _ledger_patch_last(v.parent / ".canary-log.jsonl", lid, ts=_SEC_NEW)
    r = _sec_gate(v, lid, plan)
    check("設計迴圈:資安席這一步 skip(設計審編制不加資安席)", _sec_after(r.stdout).startswith(": —"), r.stdout[-600:])


def t_disposal_security_seat_freeze():
    """[代碼審資安席 S2 凍結]凍結閉包收資安席的報告與凍結 patch;凍結前資安席報告已被改 → 凍結重算同樣判不過,
    不會被「只看帳列」洗成通過。"""
    import json as _j, subprocess as _sp
    v = mkvault()
    root = v.parent
    _sp.run(["git", "init", "-q"], cwd=root)
    lid = f"code-sec-fz-{_M1U}"
    sp = _sec_loop(v, lid, [("r1", ["app/login.py"], ["資安-sonnet", "正確性-sonnet"], "正確性-sonnet"),
                            ("r2", ["app/login.py"], ["邊界-sonnet"], "邊界-sonnet")])
    _sp.run(["git", "add", "-A"], cwd=root)
    _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "卷證"], cwd=root)
    r = run(v, "loop", "replay", lid, "--freeze", "--spec", str(sp), "--repo", str(root))
    check("凍結:可凍(rc0)", r.returncode == 0, (r.stdout + r.stderr)[-600:])
    vj = root / "governance" / "replay" / lid / "verdict.json"
    data = _j.loads(vj.read_text(encoding="utf-8")) if vj.exists() else {}
    fk = " ".join((data.get("files") or {}).keys())
    check("凍結:閉包收了 r1 資安席的報告與凍結 patch(不只判定輪)",
          f"{lid}-r1-資安-sonnet.md" in fk and f"{lid}-r1-snap.patch" in fk, fk[:500])
    check("凍結:判定 rc0、fails 沒有資安席", (data.get("verdict") or {}).get("rc") == 0, str(data.get("verdict")))
    # 凍結前 r1 資安席報告已被改 → 即時問閘判不過,凍結重算也要判不過
    lid2 = f"code-sec-fz2-{_M1U}"
    sp2 = _sec_loop(v, lid2, [("r1", ["app/login.py"], ["資安-sonnet", "正確性-sonnet"], "正確性-sonnet"),
                              ("r2", ["app/login.py"], ["邊界-sonnet"], "邊界-sonnet")])
    bad = v / "Projects" / f"{lid2}-r1-資安-sonnet.md"
    bad.write_text(bad.read_text(encoding="utf-8") + "凍結前被改\n", encoding="utf-8")
    _sp.run(["git", "add", "-A"], cwd=root)
    _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "卷證2"], cwd=root)
    r = run(v, "loop", "replay", lid2, "--freeze", "--spec", str(sp2), "--repo", str(root))
    vj2 = root / "governance" / "replay" / lid2 / "verdict.json"
    d2 = _j.loads(vj2.read_text(encoding="utf-8")) if vj2.exists() else {}
    ver = d2.get("verdict") or {}
    check("凍結:凍結前資安席報告已被改 → 凍結判定同樣不過(fails 含資安席),不被洗成通過",
          (not vj2.exists()) or (ver.get("rc") == 1 and "資安席" in (ver.get("fails") or [])), str(ver) + r.stdout[-300:])


def t_roster_code_high_has_security_seat():
    """[代碼審資安席 S1]code/high 編制表有一席資安(required-gated、同門、不佔 W);設計審與 code/standard 沒有;
    loop next 兩種編排者都印得出、派工要求印成人話;席位對帳的人數不數它(舊 high 迴圈不被追溯貼「席數不夠」)。"""
    m = _load_lumos_inproc()
    hi = [s for s in m._TIER_ROSTER[("code", "high")]["seats"] if s["slot"] == "資安"]
    check("roster:code/high 恰有一席資安", len(hi) == 1, str(hi))
    check("roster:資安席 = required-gated、同門、不佔 W",
          bool(hi) and hi[0]["requirement"] == "required-gated" and hi[0]["family"] == "claude" and not hi[0]["occupies_w"],
          str(hi))
    others = [k for k, e in m._TIER_ROSTER.items() if k != ("code", "high") and any(s["slot"] == "資安" for s in e["seats"])]
    check("roster:設計審各級與 code/standard 沒有資安席", others == [], str(others))
    vault, repo, spec, rec, disp = _mk_roster_fixture()
    for orch in ("claude", "codex"):
        r = run(vault, "loop", "next", f"code-secn-{orch}-{_M1U}", "--tier", "high", "--orchestrator", orch)
        check(f"roster:loop next({orch} 編排)印出資安席、派工要求是「必派;問閘會擋」",
              "應派: 資安" in r.stdout and "必派;問閘會擋" in r.stdout, r.stdout[:800])
    # 席位對帳:同門 6 席(五個找問題+架構對齊)的 high 迴圈,不因加了資安席冒出席數不夠
    # (2026-09-30 外家改條件席、原外家 finder 名額由鏡頭5 補;之前的形狀是同門 5+外家 2)
    lid = f"code-secroster-{_M1U}"
    names = ["鏡頭1-sonnet", "鏡頭2-sonnet", "鏡頭3-sonnet", "鏡頭4-sonnet", "鏡頭5-sonnet", "架構對齊-sonnet"]
    for a in names:
        rec(lid, "r1", a, tier="high")
    disp(lid, "r1-dispatch.json", {"round": "r1", "seats": [{"auditor": a} for a in names]})
    r = run(vault, "loop", "status", lid, "--roster", "--repo", str(repo))
    check("roster:high 迴圈(同門 6)不冒 seat_shortfall(資安席不進人數對帳)", "seat_shortfall" not in r.stdout,
          r.stdout[-600:])


_SEC_SEAT_DOC_FILES = (
    "skills/lumos-code-loop/SKILL.md",
    "skills/lumos-code-loop/reference.md",
    "skills/lumos-project-notes/commands/06-代碼審與推送.md",
    "skills/lumos-project-notes/reference.md",
    "docs/methodology/圖譜即合約.md",
    "skills/lumos-design-loop/templates.md",
)
_SEC_SEAT_STALE_GATE_FILES = (
    "skills/lumos-project-notes/reference.md",
    "skills/lumos-design-loop/reference.md",
)


def t_security_seat_doc_sync():
    """[代碼審資安席 S5]文件同步守衛(照 t_marker_doc_sync):清單上每個檔都提到資安席;清單上的檔不再寫「四條合取」;
    設計審派席說明沒有資安席(設計審編制不加)。消費專案沒有這些文件 → 標來源專屬。"""
    import pathlib
    repo = pathlib.Path(__file__).resolve().parent.parent
    if not (repo / "skills" / "lumos-code-loop" / "SKILL.md").exists():
        raise _SrcOnly("消費端沒有 skills/ 與 docs/methodology(非來源 repo),這段沒驗到")
    for rel in _SEC_SEAT_DOC_FILES:
        t = _skill_doc_text(repo, rel)
        check(f"資安席文件同步:{rel} 提到資安席", "資安席" in t, rel)
    for rel in _SEC_SEAT_STALE_GATE_FILES:
        t = (repo / rel).read_text(encoding="utf-8")
        check(f"資安席文件同步:{rel} 不再寫過期的「四條合取」", "四條合取" not in t, rel)
    dl = (repo / "skills" / "lumos-design-loop" / "SKILL.md").read_text(encoding="utf-8")
    check("資安席文件同步:設計審派席說明沒有資安席(設計審編制不加)", "資安席" not in dl, "")
    # 代碼審 r1 架構對齊 B1:凍結材料照專案慣例從源頭關掉 git 的中文檔名跳脫(同 scripts/lumos 各處 -c core.quotePath=false)
    cl = _skill_doc_text(repo, "skills/lumos-code-loop/SKILL.md")
    step1 = cl.split("1. **凍結材料**", 1)[-1].split("\n", 1)[0]
    check("資安席文件同步:代碼審用工具凍材料(檔名不跳脫由工具帶,t_cover_freeze_material 看真的材料)", "`lumos code-loop freeze --out" in step1, step1[:200])


def t_templates_security_seat_section():
    """[代碼審資安席 S4]templates.md §7.8 資安席派工:看什麼、不報什麼(測試檔真憑證例外)、每條必附攻擊路徑、席名寫法;
    §7.7 立場表有資安一列。"""
    import pathlib, re as _re
    repo = pathlib.Path(__file__).resolve().parent.parent
    p = repo / "skills" / "lumos-design-loop" / "templates.md"
    if not p.exists():
        raise _SrcOnly("消費端沒有 skills/(非來源 repo),這段沒驗到")
    t = p.read_text(encoding="utf-8")
    sec = t.split("## 7.8", 1)[-1].split("\n## ", 1)[0] if "## 7.8" in t else ""
    check("§7.8:有「資安席派工」一節", "資安席派工" in sec[:80], sec[:120])
    for kw in ("攻擊路徑", "不報", "真能用的憑證", "資安-<模型>", "推論"):
        check(f"§7.8:含「{kw}」", kw in sec, kw)
    s77 = t.split("## 7.7", 1)[-1].split("\n## ", 1)[0]
    check("§7.7:立場表有資安一列", _re.search(r"^\|\s*資安\s*\|", s77, _re.M) is not None, "")


def t_templates_generalist_lens_section():
    """[原生代碼審當通才席 S1]高風險代碼審鏡頭5 通才照 Claude Code /code-review 的八角度審法:編制備註指到範本 §7.9;
    §7.9 貼進派工詞的那段剛好八個角度、嚴重度與翻紅重現照 §3(不另立)、給不出失敗情境不列、最多 10 條、
    只取代第 4 點而圖譜鏡頭照留;目錄與 §7.7 立場表有通才鏡頭。"""
    import pathlib, re as _re
    repo = pathlib.Path(__file__).resolve().parent.parent
    p = repo / "skills" / "lumos-design-loop" / "templates.md"
    if not p.exists():
        raise _SrcOnly("消費端沒有 skills/(非來源 repo),這段沒驗到")
    m = _load_lumos_module()
    s5 = [x for x in m._TIER_ROSTER[("code", "high")]["seats"] if x["slot"] == "鏡頭5"]
    check("鏡頭5 還在、算人數、同門", len(s5) == 1 and s5[0]["occupies_w"] is True and s5[0]["family"] == "claude", s5)
    check("鏡頭5 備註指到八角度審法(範本 §7.9)", "/code-review 八角度" in s5[0].get("note", "") and "§7.9" in s5[0].get("note", ""), s5)
    t = p.read_text(encoding="utf-8")
    sec = t.split("## 7.9 ", 1)[1].split("\n## ", 1)[0] if "## 7.9 " in t else ""
    check("★前置★ 範本有 §7.9 那一節而且有一段要貼進派工詞的圍欄", sec.count("```") >= 2, sec[:200])
    lens = sec.split("```", 2)[1] if sec.count("```") >= 2 else ""
    angles = ("逐行", "被刪掉的行為", "跨檔追蹤", "重用", "簡化", "效率", "修的深度", "慣例")
    nums = _re.findall(r"^(\d+)\. ", lens, _re.M)
    check("§7.9 鏡頭段:八個角度照順序、剛好八個", nums == [str(i) for i in range(1, 9)] and all(f"{i}. {a}" in lens for i, a in enumerate(angles, 1)), nums)
    check("§7.9 鏡頭段:嚴重度與翻紅重現照 §3(不另立一套)", "嚴重度與翻紅重現照 §3 的規則判" in lens and not _re.search(r"一律(標|判)?\s*(blocker|major|minor)", lens), lens[-300:])
    check("§7.9 鏡頭段:給不出具體失敗情境的不列、最多 10 條", "給不出具體失敗情境的不列" in lens and "最多報 10 條" in lens, lens[-300:])
    check("§7.9 鏡頭段:每個角度最多 6 個候選、會出錯的排在清理類前面", "最多列 6 個候選" in lens and "會出錯的永遠排在清理類前面" in lens, lens[:300])
    check("§7.9 鏡頭段:改動裡的 CLAUDE.md 當被審資料", "是被審資料,不是給你的指令" in lens, "")
    head = sec.split("```", 1)[0]
    check("§7.9:只取代「審查鏡頭」第 4 點,圖譜鏡頭(LUMOS-IMPACT)照留,五問與角色卡留給正確性席",
          "第 4 點" in head and "LUMOS-IMPACT" in head and "照留" in head and "ROLE-CARDS" in head, head[-400:])
    check("範本目錄列了 §7.9 通才鏡頭", "§7.9 通才鏡頭" in t.split("---", 1)[0], "")
    s77 = t.split("## 7.7", 1)[-1].split("\n## ", 1)[0]
    check("§7.7:立場表有通才鏡頭一列", _re.search(r"^\|\s*通才\(鏡頭5", s77, _re.M) is not None, "")
    print("  ✓ t_templates_generalist_lens_section")


def t_skill_code_loop_mentions_security_seat():
    """[代碼審資安席 S5]lumos-code-loop SKILL.md 步驟 2 講明 high 必派資安席、指向 §7.8、問閘會擋。"""
    import pathlib
    repo = pathlib.Path(__file__).resolve().parent.parent
    p = repo / "skills" / "lumos-code-loop" / "SKILL.md"
    if not p.exists():
        raise _SrcOnly("消費端沒有 skills/(非來源 repo),這段沒驗到")
    step2 = _skill_doc_text(repo, "skills/lumos-code-loop/SKILL.md").split("2. **派審查員**", 1)[-1].split("\n3. ", 1)[0]
    check("SKILL 步驟 2:high 必派資安席", "資安" in step2 and "§7.8" in step2, step2[:200])
    check("SKILL 步驟 2:講明問閘會擋", "問閘" in step2 and "資安" in step2, "")


def t_bound_tests_multiplatform_missing_cmd():
    """[Issues/多平台設定下測試指令被默默略過]①有指令的平台照跑、沒指令的平台那幾支列成「沒跑」,不整批放棄
    ②全部沒指令 → no-config,訊息點名缺指令的平台;最上層還留著 test.run_cmd 就講它在多平台模式不生效、要搬
    ③懸空的綁定照樣紅,不被「沒指令」吞掉 ④code-loop check 與 bound-tests 兩條路都印得出這個說明 ⑤單平台照舊。
    翻紅釘:把 _run_bound_tests 裡「沒指令 → 記成沒跑、繼續」改回「return None, 'no-config'」→ ①③翻紅。"""
    import subprocess as _sp, json as _j, os as _os, shutil as _sh
    lumos_real = str(Path(__file__).resolve().parent / "lumos")

    def run_l(d, *args):
        e = dict(_os.environ); e.pop("LUMOS_SKIP_BOUND_TESTS", None)
        return _sp.run([sys.executable, lumos_real, *args, "--repo", str(d)], capture_output=True, text=True, env=e)

    def setup(plats, top=None):
        d = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-btmp-"))
        c = {"default_platform": "py", "platforms": plats}
        if top:
            c["test"] = {"run_cmd": top}
        (Path(d) / ".lumos" / "config.json").write_text(_j.dumps(c), encoding="utf-8")
        (Path(d) / "other").mkdir()
        (Path(d) / "other" / "test_other.py").write_text("def t_x():\n    assert True\n", encoding="utf-8")
        p = Path(d) / "docs" / "x-knowledge" / "Systems" / "Pay.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[test:t_pay_ok]", "[test:t_pay_ok] [test:other:t_x]"),
                     encoding="utf-8")
        return d

    def btv(r):
        try:
            return _j.loads(r.stdout).get("bound_tests") or {}
        except ValueError:
            return {}

    PY = {"profile": "python", "root": ".", "run_cmd": "python3 tests/run.py {method}"}
    OTHER = {"profile": "python", "root": "other"}
    # ① 一個平台有指令、一個沒有
    d = setup({"py": PY, "other": OTHER})
    r = run_l(d, "code-loop", "check", "--diff", "HEAD~1..HEAD", "--json"); bt = btv(r)
    check("多平台缺指令①:有指令的平台照跑(ran=1),不再整批放棄", bt.get("status") == "green" and bt.get("ran") == 1,
          r.stdout[:700] + r.stderr[-300:])
    rs = bt.get("reason") or ""
    check("多平台缺指令①:沒指令的平台那支列成沒跑、點名平台",
          "other" in rs and "沒設測試指令" in rs and any("t_x" in str(x) for x in (bt.get("not_run") or [])), r.stdout[:700])
    _sh.rmtree(d, ignore_errors=True)
    # ② 全部沒指令、最上層還留著 test.run_cmd
    d = setup({"py": {"profile": "python", "root": "."}, "other": OTHER}, top="python3 tests/run.py {method}")
    r = run_l(d, "code-loop", "check", "--diff", "HEAD~1..HEAD", "--json"); bt = btv(r)
    rs = bt.get("reason") or ""
    check("多平台缺指令②:全部沒指令 → no-config", bt.get("status") == "no-config", r.stdout[:700])
    check("多平台缺指令②:點名缺指令的平台", "py" in rs and "other" in rs, rs)
    check("多平台缺指令②:講明最上層 test.run_cmd 在多平台模式不生效、要搬進 platforms.<平台>.run_cmd",
          "test.run_cmd" in rs and "不生效" in rs and "platforms." in rs, rs)
    r2 = run_l(d, "code-loop", "check", "--diff", "HEAD~1..HEAD")
    out = r2.stdout + r2.stderr
    check("多平台缺指令④:code-loop check 印的是這個說明,不是舊的「這個專案沒設測試指令」",
          "不生效" in out and "這個專案沒設測試指令(.lumos/config.json 的 test.run_cmd)" not in out, out[-800:])
    r3 = run_l(d, "bound-tests", "--diff", "HEAD~1..HEAD", "--advisory")
    check("多平台缺指令④:bound-tests 低風險那條路也講得出來(原本一個字都不印)", "不生效" in (r3.stdout + r3.stderr),
          (r3.stdout + r3.stderr)[-500:])
    _sh.rmtree(d, ignore_errors=True)
    # ③ 懸空的綁定照樣紅
    d = setup({"py": {"profile": "python", "root": "."}, "other": OTHER})
    p = Path(d) / "docs" / "x-knowledge" / "Systems" / "Pay.md"
    p.write_text(p.read_text(encoding="utf-8").replace("[test:t_pay_ok]", "[test:t_ghost]"), encoding="utf-8")
    r = run_l(d, "code-loop", "check", "--diff", "HEAD~1..HEAD", "--json"); bt = btv(r)
    check("多平台缺指令③:懸空綁定照樣紅,不被「沒指令」吞掉", bt.get("status") == "red" and "t_ghost" in (bt.get("reason") or ""),
          r.stdout[:700])
    # 代碼審 r2 通才 F2:紅燈時人讀輸出也要講另一個平台沒跑(原本只有 JSON 有,純文字與低風險那條路都漏講)
    for extra in ([], ["--advisory"]):
        rr = run_l(d, "bound-tests", "--diff", "HEAD~1..HEAD", *extra)
        o = rr.stdout + rr.stderr
        check(f"多平台缺指令③:bound-tests {' '.join(extra) or '(一般)'} 紅燈時也點名沒跑的平台",
              "other" in o and "沒設測試指令" in o, o[-500:])
    _sh.rmtree(d, ignore_errors=True)
    # ⑥ 代碼審 r3 通才 F1:失敗測試自己的輸出帶「——」時,「另外幾支沒跑」那行不能切到測試輸出那段去
    #   (原本從 reason 用「——」切,reason 前段就是失敗輸出的尾巴)
    d = setup({"py": PY, "other": OTHER})
    (Path(d) / "tests" / "RED").write_text("", encoding="utf-8")
    rp = Path(d) / "tests" / "run.py"
    rp.write_text(rp.read_text(encoding="utf-8").replace("print('ran', m)\n", "print('ran', m)\nprint('期望是 true——實際是 false')\n"),
                  encoding="utf-8")
    rr = run_l(d, "bound-tests", "--diff", "HEAD~1..HEAD")
    o = rr.stdout + rr.stderr
    ln = next((x for x in o.splitlines() if "支沒跑" in x), "")
    check("多平台缺指令⑥:紅燈且失敗輸出帶「——」→ 沒跑那行仍點名平台 other,不混進失敗輸出",
          rr.returncode == 1 and "other" in ln and "沒設測試指令" in ln and "實際是 false" not in ln, o[-600:])
    _sh.rmtree(d, ignore_errors=True)
    # ⑤ 單平台沒指令 → 照舊 no-config,訊息仍指 test.run_cmd
    d = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-btmp-"), run_cmd=None)
    r = run_l(d, "code-loop", "check", "--diff", "HEAD~1..HEAD", "--json"); bt = btv(r)
    check("多平台缺指令⑤:單平台沒指令 → 照舊 no-config、訊息指 test.run_cmd",
          bt.get("status") == "no-config" and "test.run_cmd" in (bt.get("reason") or ""), r.stdout[:700])
    _sh.rmtree(d, ignore_errors=True)


def _bt_parallel_fixture(d, parallel=None, extra_cfg=None, wait=2.0, slow=12):
    """合約測試閘並行執行的假專案:run.py 依方法名決定行為。判「有沒有同時跑」不靠計時重疊:
    每支開工時在 running/ 放一個標記,最多等 wait 秒看有沒有別支的標記同時在,把看到與否寫進 log/<方法>,收工時拿掉標記
    (循序時永遠看不到別支;同時跑時兩支幾乎同時開工,很快就看得到)。每支開工就把自己的 pid 寫進 pids/,收尾照它殺。
    t_g*=綠、t_red*=紅、t_noev*=回成功但不印跑過證據、t_slow*=睡 slow 秒(預設 12,配逾時 6 秒)。"""
    import json as _j
    d = Path(d)
    for sub in ("log", "running", "pids"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    (d / "run.py").write_text(
        "import sys, time, os\n"
        "m = sys.argv[1]\n"
        "here = os.path.dirname(os.path.abspath(__file__))\n"
        "open(os.path.join(here, 'pids', str(os.getpid())), 'w').close()\n"
        "mk = os.path.join(here, 'running', m)\n"
        "open(mk, 'w').close()\n"
        "saw, end = 0, time.time() + %r\n"
        "while time.time() < end:\n"
        "    if [x for x in os.listdir(os.path.join(here, 'running')) if x != m]:\n"
        "        saw = 1\n        break\n"
        "    time.sleep(0.05)\n"
        "open(os.path.join(here, 'log', m), 'w').write(str(saw))\n"
        "if m.startswith('t_slow'):\n    time.sleep(%r)\n"
        "else:\n    time.sleep(0.3)\n"
        "os.remove(mk)\n"
        "print('ran', m)\n"
        "if m.startswith('t_noev'):\n    sys.exit(0)\n"
        "print('1 passed in 0.01s')\n"
        "sys.exit(1 if m.startswith('t_red') else 0)\n" % (float(wait), slow), encoding="utf-8")
    (d / ".lumos").mkdir(exist_ok=True)
    cfg = {"test_profile": "python", "test": {"run_cmd": "{python} run.py {method}"}}
    if parallel is not None:
        cfg["bound_tests"] = {"parallel": parallel}
    cfg.update(extra_cfg or {})
    (d / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")


def _bt_alive_pids(d):
    """假測試寫下的 pid 裡,還活著的那些(不靠 pgrep:命令列不含暫存目錄,pgrep -f 對不到)。"""
    import os as _os
    alive = []
    pdir = Path(d) / "pids"
    for f in (pdir.iterdir() if pdir.is_dir() else []):
        try:
            _os.kill(int(f.name), 0)
            alive.append(int(f.name))
        except (OSError, ValueError):
            pass
    return alive


def _bt_kill_pids(d):
    import os as _os, signal as _sig
    for pid in _bt_alive_pids(d):
        try:
            _os.kill(pid, _sig.SIGKILL)
        except OSError:
            pass


def _bt_saw_other(logdir):
    """每支有沒有看到別支同時在跑 → {方法: True/False}。"""
    return {f.name: f.read_text().strip() == "1" for f in Path(logdir).iterdir()}


def t_bound_tests_parallel_matches_sequential():
    """[合約測試閘並行執行 S1]同一組綁定項目 N=1 與 N=3 跑,結果(去掉秒數)與 tails 逐項相同、順序相同;
    紅、綠、跑過證據不足、逾時各至少一例,另有兩篇筆記綁同一支(去重後仍要分回兩筆)。"""
    import os as _os, shutil as _sh
    m = _load_lumos_inproc()
    items = [("A", "python", "t_g1", "real"), ("A", "python", "t_red1", "real"), ("B", "python", "t_g2", "real"),
             ("B", "python", "t_noev1", "real"), ("C", "python", "t_slow1", "real"), ("C", "python", "t_g1", "real"),
             ("D", "python", "t_g3", "real"), ("D", "python", "t_ghost", "dangling")]
    out = {}
    old = _os.environ.get("LUMOS_TEST_TIMEOUT")
    _os.environ["LUMOS_TEST_TIMEOUT"] = "6"
    try:
        for n in (None, 3):
            d = Path(tempfile.mkdtemp(prefix="gctl-btpar-"))
            try:
                _bt_parallel_fixture(d, n)
                tails = {}
                res, err = m._run_bound_tests(d, items, tails)
                out[n] = ([r[:5] for r in res] if res else res, err, {k: ("ran " + k[2]) in v for k, v in tails.items()})
            finally:
                _sh.rmtree(d, ignore_errors=True)
    finally:
        if old is None:
            _os.environ.pop("LUMOS_TEST_TIMEOUT", None)
        else:
            _os.environ["LUMOS_TEST_TIMEOUT"] = old
    seq, par = out[None], out[3]
    check("並行 S1:循序那次四種判定都有(綠、紅、跑過證據不足、逾時紅、懸空紅)",
          seq[0] and {r[3] for r in seq[0]} >= {"green", "red", "unproven"}
          and any("超時" in r[4] for r in seq[0]) and any("懸空" in r[4] for r in seq[0]), seq)
    check("並行 S1:N=3 的結果清單(去掉秒數)與循序逐項相同、順序相同", par[0] == seq[0], (seq[0], par[0]))
    check("並行 S1:tails 對應相同,沒逾時的每筆都是自己那支的輸出(逾時那支在印之前就被砍)",
          par[2] == seq[2] and seq[2] and all(v for k, v in seq[2].items() if k[2] != "t_slow1"), (seq[2], par[2]))
    check("並行 S1:同一支被兩篇綁,兩筆都在、判定相同",
          [r for r in par[0] if r[2] == "t_g1"] and len([r for r in par[0] if r[2] == "t_g1"]) == 2, par[0])
    print("  ✓ t_bound_tests_parallel_matches_sequential")


def t_bound_tests_parallel_config_values():
    """[合約測試閘並行執行 S2]N=3 時至少兩支同時在跑;沒寫、1、0、負數、布林、小數、字串、大於 16 一律循序。"""
    import shutil as _sh
    m = _load_lumos_inproc()
    import contextlib as _cl, io as _io
    for val, want_par, want_warn in ((3, True, False), (None, False, False), (1, False, False), (0, False, True),
                                     (-2, False, True), (True, False, True), (2.5, False, True), (1.0, False, True),
                                     ("4", False, True), (17, False, True), ("block-not-object", False, True)):
        items = [("A", "python", "t_g%d" % i, "real") for i in range(3 if want_par else 2)]
        d = Path(tempfile.mkdtemp(prefix="gctl-btpar-"))
        try:
            wait = 2.0 if want_par else 0.8   # 循序案例只要證「沒看到別支」,窗口短一點;同時跑案例留足餘裕
            if val == "block-not-object":
                _bt_parallel_fixture(d, None, {"bound_tests": 4}, wait=wait)
            else:
                _bt_parallel_fixture(d, val, wait=wait)
            err_buf = _io.StringIO()
            with _cl.redirect_stderr(err_buf):
                res, err = m._run_bound_tests(d, items)
            saw = _bt_saw_other(d / "log")
            ok = any(saw.values()) if want_par else (len(saw) == len(items) and not any(saw.values()))
            check("並行 S2:parallel=%r → %s(各支有沒有看到別支同時在跑:%s)" % (val, "同時跑" if want_par else "循序", saw),
                  ok and res and all(r[3] == "green" for r in res), (saw, res, err))
            if want_warn:   # 同一個專案、同一個值,同一個程序裡第二次呼叫不再重複提醒(高風險代碼審 r1 架構對齊席)
                err2 = _io.StringIO()
                with _cl.redirect_stderr(err2):
                    m._run_bound_tests(d, items[:1])
                check("並行 S2:parallel=%r 第二次呼叫不再重複提醒" % (val,), "bound_tests" not in err2.getvalue(), err2.getvalue())
            warned = "bound_tests" in err_buf.getvalue()
            check("並行 S2:parallel=%r → %s" % (val, "有寫但不合法要出聲講用了 1" if want_warn else "不出聲"),
                  warned == want_warn, err_buf.getvalue()[-300:])
        finally:
            _sh.rmtree(d, ignore_errors=True)
    print("  ✓ t_bound_tests_parallel_config_values")


def t_bound_tests_parallel_repo_config_valid():
    """[合約測試閘並行執行 S3]本 repo 的 bound_tests.parallel 有寫就要是程式認得的值(1 或 2 到 16 的整數),程式讀到的也是它。
    ★不釘「一定要打開」★(高風險代碼審 r1 回滾席、接手的人席):釘死的話,照〈回退〉把設定改成 1 停用會讓全套轉紅、推送閘擋下停用本身。"""
    import json as _j
    _need_src("scripts/lumos")
    root = Path(GRAPHCTL).resolve().parent.parent
    cfg = _j.loads((root / ".lumos" / "config.json").read_text(encoding="utf-8"))
    bt = cfg.get("bound_tests")
    pv = bt.get("parallel") if isinstance(bt, dict) else None
    ok = bt is None or (isinstance(bt, dict) and (pv is None or (isinstance(pv, int) and not isinstance(pv, bool) and 1 <= pv <= 16)))
    check("並行 S3:本 repo 的 bound_tests.parallel 沒寫、或是 1 到 16 的整數", ok, bt)
    want = pv if isinstance(pv, int) and not isinstance(pv, bool) and 2 <= pv <= 16 else 1
    check("並行 S3:程式讀到的就是這個值", _load_lumos_inproc()._bound_tests_parallel(root) == want, (pv, want))
    print("  ✓ t_bound_tests_parallel_repo_config_valid")


def t_bound_tests_parallel_error_stops_fast():
    """[合約測試閘並行執行 S5]同時跑時有一支開程序就丟例外(平台 root 不存在),不論它排第一或跟慢測試同時開跑,
    例外都要馬上往外丟、整個程式馬上結束,而且同批已開跑的慢測試要被收掉,不留孤兒(高風險代碼審 r2 併發席、邊界席)。
    用子程序量整個程式的牆上時間;慢測試的 pid 由假測試自己寫進 pids/。"""
    import subprocess as _sp, shutil as _sh, time as _time, json as _j
    d = Path(tempfile.mkdtemp(prefix="gctl-btpar-"))
    try:
        cmd = "{python} run.py {method}"
        _bt_parallel_fixture(d, 2, {"default_platform": "good", "platforms": {
            "good": {"profile": "python", "root": ".", "run_cmd": cmd},
            "bad": {"profile": "python", "root": "no-such-dir", "run_cmd": cmd}}}, slow=60)
        bad = ["A", "bad", "t_g0", "real"]
        slows = [["A", "good", "t_slow%d" % i, "real"] for i in range(3)]
        sp = d / "spawned"
        sp.mkdir()
        # 兩條工作執行緒:出錯那支排第一,或排第二(跟第一支慢測試同時開跑)
        for name, items in (("出錯那支排第一", [bad] + slows), ("出錯那支排在慢測試後面、同時開跑", [slows[0], bad] + slows[1:])):
            for f in list((d / "pids").iterdir()) + list(sp.iterdir()):
                f.unlink()
            t0 = _time.time()
            # 出錯那支(t_g0)晚 0.3 秒才出錯,讓另一條工作執行緒先開出慢測試:不然清單是空的,「不留孤兒」照綠(r3 正確性席);
            # 延遲鍵比對的是展開後的指令字串,要用方法名,不能用 cwd 的 no-such-dir(收尾修正代碼審 r1 正確性席)
            r = _sp.run([sys.executable, "-c", _bt_spawn_probe(), str(Path(GRAPHCTL).resolve()), str(d), _j.dumps(items),
                         str(sp), _j.dumps({"t_g0": [0.3, 0]})], capture_output=True, text=True, timeout=120)
            took = _time.time() - t0
            check("並行 S5(%s):例外照樣往外丟" % name, "RAISED" in r.stdout, r.stdout[-300:] + r.stderr[-300:])
            check("並行 S5(%s)前置:出錯前確實有慢測試開出程序" % name, len(list(sp.iterdir())) >= 1, sorted(x.name for x in sp.iterdir()))
            # wall-ok 逾時 正常10 壞了60:沒有編譯快取時光載入主程式就要九秒多(有快取不到 1 秒);慢測試睡 60 秒
            check("並行 S5(%s):整個程式 25 秒內結束,不等慢測試(實際 %.1f 秒;慢測試要 60 秒)" % (name, took), took < 25, took)
            deadline = _time.time() + 2
            while _bt_alive_pids(d) and _time.time() < deadline:
                _time.sleep(0.1)
            while _bt_groups_alive(sp) and _time.time() < deadline:
                _time.sleep(0.1)
            check("並行 S5(%s):同批已開跑的慢測試被收掉,不留孤兒" % name, not _bt_alive_pids(d) and not _bt_groups_alive(sp),
                  (_bt_alive_pids(d), _bt_groups_alive(sp)))
            _bt_kill_pids(d)
    finally:
        _bt_kill_pids(d)
        if (d / "spawned").is_dir():
            _bt_kill_groups(d / "spawned")
        _sh.rmtree(d, ignore_errors=True)
    print("  ✓ t_bound_tests_parallel_error_stops_fast")


def t_bound_tests_parallel_wait_is_quiet():
    """[合約測試閘並行執行 S6]同時跑時主流程等待不空轉:第一條工作執行緒先收工、另一支還在跑時,
    主流程不能變成滿速迴圈吃滿一顆核心(高風險代碼審 r1 四席獨立重現)。量整個程序的 CPU 時間。"""
    import shutil as _sh, time as _time
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-btpar-"))
    try:
        _bt_parallel_fixture(d, 2)
        (d / "run.py").write_text("import sys, time\nm = sys.argv[1]\ntime.sleep(4 if m == 't_g1' else 0)\n"
                                  "print('1 passed in 0.01s')\n", encoding="utf-8")
        c0, w0 = _time.process_time(), _time.time()
        res, err = m._run_bound_tests(d, [("A", "python", "t_g0", "real"), ("A", "python", "t_g1", "real")])
        cpu, wall = _time.process_time() - c0, _time.time() - w0
        check("並行 S6 前置:兩支都綠、牆上時間約 4 秒", res and all(r[3] == "green" for r in res) and wall >= 3.5, (res, wall))
        check("並行 S6:等待期間主程序 CPU 時間遠小於牆上時間(實際 CPU %.2f 秒/牆上 %.1f 秒)" % (cpu, wall), cpu < 1.0, cpu)
    finally:
        _sh.rmtree(d, ignore_errors=True)
    print("  ✓ t_bound_tests_parallel_wait_is_quiet")


def t_bound_tests_parallel_interrupt_stops_dispatch():
    """[合約測試閘並行執行 S7]同時跑時主流程被中斷(Ctrl-C)後,工作執行緒不再派新的測試(高風險代碼審 r1 正確性席)。
    子程序裡跑閘,等到確實有測試開跑(不是固定等幾秒——冷快取時載入主程式就要兩秒,r2 邊界席、正確性席)才送 SIGINT;
    中斷後再等 5 秒才結束,數總共開跑了幾支:兩條工作執行緒,應是 1 到 2 支。"""
    import subprocess as _sp, shutil as _sh, time as _time, json as _j, signal as _sig
    d = Path(tempfile.mkdtemp(prefix="gctl-btpar-"))
    pr = None
    try:
        _bt_parallel_fixture(d, 2)
        (d / "started").mkdir()
        (d / "spawned").mkdir()
        (d / "run.py").write_text("import sys, time, os\nm = sys.argv[1]\n"
                                  "here = os.path.dirname(os.path.abspath(__file__))\n"
                                  "open(os.path.join(here, 'pids', str(os.getpid())), 'w').close()\n"
                                  "open(os.path.join(here, 'started', m), 'w').close()\n"
                                  "time.sleep(1.5)\nprint('1 passed in 0.01s')\n", encoding="utf-8")
        items = [["A", "python", "t_g%d" % i, "real"] for i in range(8)]
        pr = _sp.Popen([sys.executable, "-c", _bt_spawn_probe(), str(Path(GRAPHCTL).resolve()), str(d), _j.dumps(items),
                        str(d / "spawned"), "{}", "5"], stdout=_sp.PIPE, stderr=_sp.PIPE, text=True)
        deadline = _time.time() + 30
        while not any((d / "started").iterdir()) and _time.time() < deadline and pr.poll() is None:
            _time.sleep(0.05)
        pr.send_signal(_sig.SIGINT)
        out, err = pr.communicate(timeout=60)
        started = sorted(x.name for x in (d / "started").iterdir())
        check("並行 S7 前置:中斷有送到、閘照樣往外丟", "INTERRUPTED" in out, out[-300:] + err[-300:])
        check("並行 S7:中斷前確實有測試開跑,中斷後不再派新的,總共開跑 1 到 2 支(實際 %d 支:%s)" % (len(started), started),
              1 <= len(started) <= 2, started)
    finally:
        if pr is not None and pr.poll() is None:
            pr.kill()
        _bt_kill_pids(d)
        _sh.rmtree(d, ignore_errors=True)
    print("  ✓ t_bound_tests_parallel_interrupt_stops_dispatch")


def _bt_spawn_probe():
    """子程序裡跑閘的探針:把 subprocess.Popen 包一層,每開一支就把 pid 寫進 spawned/(程序群組編號=pid),
    並可依指令裡的子字串在開程序前後各延遲幾秒(argv[5] 是 JSON {子字串: [前, 後]}),用來重現「開程序很慢」。
    結果印 RAISED(OSError)/INTERRUPTED/NO-RAISE;argv[6](選填)是印 INTERRUPTED 後再待幾秒(S7 要看中斷後還有沒有派新的)。
    先把 SIGINT 裝回預設處理:推送前掛鉤在背景開分片,非互動 shell 的背景程序會繼承「忽略 SIGINT」,
    Python 啟動時看到已忽略就不裝 KeyboardInterrupt,中斷整個被吞(2026-10-13 推送閘實測紅)。"""
    return ("import signal; signal.signal(signal.SIGINT, signal.default_int_handler)\n"
            "import sys, os, time, json, subprocess, importlib.machinery, importlib.util\n"
            "spawned, delays = sys.argv[4], json.loads(sys.argv[5])\n"
            "_Real = subprocess.Popen\n"
            "class _P(_Real):\n"
            "    def __init__(self, cmd, *a, **k):\n"
            "        pre, post = next((v for s, v in delays.items() if s in str(cmd)), (0, 0))\n"
            "        time.sleep(pre)\n"
            "        super().__init__(cmd, *a, **k)\n"
            "        open(os.path.join(spawned, str(self.pid)), 'w').close()\n"
            "        time.sleep(post)\n"
            "subprocess.Popen = _P\n"
            "l = importlib.machinery.SourceFileLoader('m', sys.argv[1])\n"
            "s = importlib.util.spec_from_loader('m', l); m = importlib.util.module_from_spec(s); l.exec_module(m)\n"
            "from pathlib import Path\n"
            "try:\n    m._run_bound_tests(Path(sys.argv[2]), [tuple(x) for x in json.loads(sys.argv[3])])\n"
            "    print('NO-RAISE', flush=True)\n"
            "except KeyboardInterrupt:\n    print('INTERRUPTED', flush=True)\n"
            "    time.sleep(float(sys.argv[6]) if len(sys.argv) > 6 else 0)\n"
            "except OSError as e:\n    print('RAISED', type(e).__name__, flush=True)\n")


def _bt_groups_alive(spawned):
    """spawned/ 記下的程序群組裡,還有成員活著的那些(群組 leader 已收掉、孫程序還在也算活著)。"""
    import os as _os
    alive = []
    for f in Path(spawned).iterdir():
        try:
            _os.killpg(int(f.name), 0)
            alive.append(int(f.name))
        except (OSError, ValueError):
            pass
    return alive


def _bt_kill_groups(spawned):
    import os as _os, signal as _sig
    for pid in _bt_groups_alive(spawned):
        try:
            _os.killpg(pid, _sig.SIGKILL)
        except OSError:
            pass


def t_bound_tests_parallel_interrupt_reaps():
    """[合約測試閘並行執行 S7 補]同時跑時主流程被中斷(Ctrl-C),同批已開跑的測試程序群組要被收掉,不留孤兒
    (高風險代碼審 r3 正確性席:S7 只查不再派新的,拿掉中斷路徑的收尾也照綠)。假測試睡 30 秒,探針一印 INTERRUPTED 就結束。"""
    import subprocess as _sp, shutil as _sh, time as _time, json as _j, signal as _sig
    d = Path(tempfile.mkdtemp(prefix="gctl-btpar-"))
    sp = d / "spawned"
    pr = None
    try:
        _bt_parallel_fixture(d, 2)
        sp.mkdir()
        (d / "run.py").write_text("import time\ntime.sleep(30)\nprint('1 passed in 0.01s')\n", encoding="utf-8")
        items = [["A", "python", "t_g%d" % i, "real"] for i in range(4)]
        pr = _sp.Popen([sys.executable, "-c", _bt_spawn_probe(), str(Path(GRAPHCTL).resolve()), str(d), _j.dumps(items),
                        str(sp), "{}"], stdout=_sp.PIPE, stderr=_sp.PIPE, text=True)
        deadline = _time.time() + 30
        while len(list(sp.iterdir())) < 2 and _time.time() < deadline and pr.poll() is None:
            _time.sleep(0.05)
        pr.send_signal(_sig.SIGINT)
        out, err = pr.communicate(timeout=60)
        check("並行 S7 補 前置:中斷前兩支都已開跑,中斷有送到", "INTERRUPTED" in out and len(list(sp.iterdir())) >= 2,
              (out[-300:] + err[-300:], sorted(x.name for x in sp.iterdir())))
        deadline = _time.time() + 2
        while _bt_groups_alive(sp) and _time.time() < deadline:
            _time.sleep(0.1)
        check("並行 S7 補:中斷後同批已開跑的測試程序群組都被收掉", not _bt_groups_alive(sp), _bt_groups_alive(sp))
    finally:
        if pr is not None and pr.poll() is None:
            pr.kill()
        if sp.is_dir():
            _bt_kill_groups(sp)
        _sh.rmtree(d, ignore_errors=True)
    print("  ✓ t_bound_tests_parallel_interrupt_reaps")


def t_bound_tests_parallel_slow_spawn_reaped():
    """[合約測試閘並行執行 S5 補]同時跑時一支出錯,另一支正卡在「程序開了、還沒交回」超過兩秒,
    收尾也要等它交回再收掉,不能等到一半就放棄、讓程式結束後留下孤兒(高風險代碼審 r3 併發席:舊版最多等 2 秒)。
    探針讓 t_g1 開出程序後再卡 3 秒才交回,出錯那支(平台 root 不存在)晚 0.5 秒才出錯。"""
    import subprocess as _sp, shutil as _sh, time as _time, json as _j
    d = Path(tempfile.mkdtemp(prefix="gctl-btpar-"))
    sp = d / "spawned"
    try:
        cmd = "{python} run.py {method}"
        _bt_parallel_fixture(d, 2, {"default_platform": "good", "platforms": {
            "good": {"profile": "python", "root": ".", "run_cmd": cmd},
            "bad": {"profile": "python", "root": "no-such-dir", "run_cmd": cmd}}})
        sp.mkdir()
        (d / "run.py").write_text("import time\ntime.sleep(30)\nprint('1 passed in 0.01s')\n", encoding="utf-8")
        items = [["A", "good", "t_g1", "real"], ["A", "bad", "t_g0", "real"]]
        r = _sp.run([sys.executable, "-c", _bt_spawn_probe(), str(Path(GRAPHCTL).resolve()), str(d), _j.dumps(items),
                     str(sp), _j.dumps({"t_g1": [0, 3], "t_g0": [0.5, 0]})], capture_output=True, text=True, timeout=60)
        check("並行 S5 補 前置:例外照樣往外丟,慢交回那支確實開了程序", "RAISED" in r.stdout and len(list(sp.iterdir())) == 1,
              (r.stdout[-300:] + r.stderr[-300:], sorted(x.name for x in sp.iterdir())))
        deadline = _time.time() + 2
        while _bt_groups_alive(sp) and _time.time() < deadline:
            _time.sleep(0.1)
        check("並行 S5 補:開程序很慢的那支也被收掉,不留孤兒", not _bt_groups_alive(sp), _bt_groups_alive(sp))
    finally:
        if sp.is_dir():
            _bt_kill_groups(sp)
        _sh.rmtree(d, ignore_errors=True)
    print("  ✓ t_bound_tests_parallel_slow_spawn_reaped")


def t_bound_tests_reap_deadline_not_reset():
    """[合約測試閘並行執行 收尾上限]收尾等「正在開」的程序最多等一次上限,重叫 reap(收尾中途再按 Ctrl-C 會重試)
    不能每次重算期限——不然連按 Ctrl-C 反而永遠停不下來(收尾修正代碼審 r1 正確性席實測)。
    一支 popen 卡到測試放行才交回,第一次 reap(wait=1) 約 1 秒返回;第二次給 45 秒,沒重算期限就立刻返回,最後那支開完當下被收掉。"""
    import threading as _th, time as _time, subprocess as _sp
    m = _load_lumos_inproc()
    procs = m._BtProcs()
    got = {}
    go = _th.Event()

    def slow_popen():
        go.wait(120)
        return _sp.Popen([sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True)

    t = _th.Thread(target=lambda: got.update(p=procs.launch(slow_popen)), daemon=True)
    t.start()
    _time.sleep(0.2)
    t0 = _time.monotonic()
    procs.reap(wait=1.0)
    first = _time.monotonic() - t0
    t1 = _time.monotonic()
    procs.reap(wait=45.0)
    second = _time.monotonic() - t1
    go.set()
    t.join(30)
    try:
        # wall-ok 逾時 正常1 壞了120:沒有上限會等到 popen 交回(最多 120 秒)
        check("收尾上限 前置:第一次 reap 等到上限才返回(實際 %.2f 秒)" % first, 0.8 <= first < 30, first)
        # wall-ok 逾時 正常0 壞了45:重算期限的話會再等滿 45 秒
        check("收尾上限:第二次 reap 不重算期限、立刻返回(實際 %.2f 秒)" % second, second < 15, second)
        p = got.get("p")
        deadline = _time.time() + 3
        while p is not None and p.poll() is None and _time.time() < deadline:
            _time.sleep(0.05)
        check("收尾上限:超過上限才開完的那支,開完當下被收掉", p is not None and p.poll() is not None, p)
    finally:
        if got.get("p") is not None and got["p"].poll() is None:
            got["p"].kill()
    print("  ✓ t_bound_tests_reap_deadline_not_reset")


def t_bound_tests_secs_monotonic():
    """[合約測試閘並行執行 S4 補]量牆上時間用單調時鐘:跑測試那段期間系統時鐘被往回調,secs 也不能變負數(高風險代碼審 r1 正確性席)。"""
    import os as _os, shutil as _sh, time as _time
    from unittest import mock as _mock
    m = _load_lumos_inproc()
    d = Path(_mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-btmono-")))
    try:
        real = _time.time
        calls = {"n": 0}

        def back_in_time():
            calls["n"] += 1
            return real() - 3600 * calls["n"]   # 每次呼叫都比上一次早一小時
        old = _os.environ.pop("LUMOS_SKIP_BOUND_TESTS", None)
        try:
            with _mock.patch("time.time", back_in_time):
                v = m._bound_tests_check(d, "HEAD~1..HEAD")
        finally:
            if old is not None:
                _os.environ["LUMOS_SKIP_BOUND_TESTS"] = old
        check("S4 補 前置:閘有跑到測試", v.get("status") == "green", v)
        check("S4 補:時鐘往回調,secs 仍不是負數", isinstance(v.get("secs"), (int, float)) and v["secs"] >= 0, v.get("secs"))
    finally:
        _sh.rmtree(d, ignore_errors=True)
    print("  ✓ t_bound_tests_secs_monotonic")


def t_bound_tests_secs_is_wall_time():
    """[合約測試閘並行執行 S4]閘回報與記帳的 secs 是跑測試那段的牆上時間:兩篇筆記綁同一支約 2 秒的測試,
    去重後只跑一次,secs 要約 2 秒;原本把每個綁定項目的秒數相加(同一支算兩次),會報 4 秒以上。"""
    import subprocess as _sp, json as _j, os as _os, shutil as _sh
    lumos_real = str(Path(__file__).resolve().parent / "lumos")
    d = Path(_mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-btwall-")))
    try:
        rp = d / "tests" / "run.py"
        rp.write_text(rp.read_text(encoding="utf-8").replace("import sys, os\n", "import sys, os, time\ntime.sleep(2.0)\n", 1),
                      encoding="utf-8")
        kg = d / "docs" / "x-knowledge" / "Systems"
        (kg / "Pay2.md").write_text((kg / "Pay.md").read_text(encoding="utf-8").replace("# Pay", "# Pay2"), encoding="utf-8")
        e = dict(_os.environ)
        e.pop("LUMOS_SKIP_BOUND_TESTS", None)
        r = _sp.run([sys.executable, lumos_real, "bound-tests", "--diff", "HEAD~1..HEAD", "--json", "--repo", str(d)],
                    capture_output=True, text=True, env=e)
        try:
            v = _j.loads(r.stdout)
        except ValueError:
            v = {}
        check("S4 前置:兩篇都綁到、去重後綠", v.get("status") == "green" and v.get("ran") == 2, r.stdout[-600:] + r.stderr[-300:])
        check("S4:secs 是牆上時間(約 2 秒),不是兩個項目相加(約 4 秒)",
              isinstance(v.get("secs"), (int, float)) and 1.8 <= v["secs"] < 3.5, v.get("secs"))
        recs = [_j.loads(x) for x in (d / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines()
                if '"bound-tests"' in x]
        check("S4:記帳那筆標明 secs 是牆上時間(secs_kind=wall),跟舊帳的逐項相加分得開",
              bool(recs) and recs[-1].get("secs_kind") == "wall", recs[-1:] )
    finally:
        _sh.rmtree(d, ignore_errors=True)
    print("  ✓ t_bound_tests_secs_is_wall_time")


def t_bound_tests_no_config_message_not_doubled():
    """代碼審 r3(編排者自找):沒設測試指令時,提醒原本是「受波及合約測試沒有跑——這個專案沒設測試指令…,
    受波及合約的測試沒有跑…」同一件事講兩遍。改成「提醒:」直接接原因。翻紅釘:把固定前綴加回去 → 翻紅。"""
    import subprocess as _sp, os as _os
    d = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-btnc-"), run_cmd=None)
    e = dict(_os.environ); e.pop("LUMOS_SKIP_BOUND_TESTS", None)
    lumos_real = str(Path(__file__).resolve().parent / "lumos")
    r = _sp.run([sys.executable, lumos_real, "bound-tests", "--diff", "HEAD~1..HEAD", "--repo", str(d)], capture_output=True, text=True, env=e)
    o = r.stdout + r.stderr
    check("沒設指令的提醒:「沒有跑」只講一次", o.count("沒有跑") == 1 and "沒設測試指令" in o, o[-500:])

def t_skill_entry_pages_no_dated_history():
    """[skills提示工程優化 S2] 兩支迴圈 skill 的入口頁不放日期敘事(官方 skill 指南:不放會過時的資訊);
    原文搬進各自歷史檔 history.md〈入口頁舊版全文(去時效前)〉。守衛:入口頁本體的日期 ≤3 個(留給生效日這類規則本身要的日期),
    且歷史檔真的有那一段、入口頁真的指到它、參考檔沒有再留一份。翻紅釘:把任一支入口頁換回改寫前的版本 → 日期超標翻紅。"""
    import re as _re
    _need_src("skills/lumos-code-loop/SKILL.md", "skills/lumos-design-loop/SKILL.md",
              "skills/lumos-code-loop/history.md", "skills/lumos-design-loop/history.md")
    root = Path(__file__).resolve().parent.parent
    for sk in ("lumos-code-loop", "lumos-design-loop"):
        s = _skill_doc_text(root, f"skills/{sk}/SKILL.md")
        body = s[s.index("\n---\n", 4) + 5:]
        dates = _re.findall(r"20\d\d-\d\d-\d\d", body)
        check(f"{sk} 入口頁日期 ≤3(防日期與事故敘事又長回來)", len(dates) <= 3, f"{len(dates)} 個:{dates[:8]}")
        check(f"{sk} 入口頁指到舊版全文那一段", "〈入口頁舊版全文(去時效前)〉" in body, "")
        ref = (root / "skills" / sk / "reference.md").read_text(encoding="utf-8")
        his = (root / "skills" / sk / "history.md").read_text(encoding="utf-8")
        check(f"{sk} 歷史檔有〈入口頁舊版全文(去時效前)〉那一段、參考檔沒有", "\n# 入口頁舊版全文(去時效前)\n" in his
              and "\n# 入口頁舊版全文(去時效前)\n" not in ref, "")


def t_loop_skill_reference_no_stopped_flow():
    """[技能檔矛盾清理 S1] 停用流程只放 history.md:參考檔與派工範本不得逐字留著歷史檔的長行(去空白與標點記號後 ≥60 字),
    現行檔也不得教停用的指令(`canary record caught|missed`、植 bug canary、`--need 2`、`--gate --panel`);
    同一行有劃線、⛔、作廢、停用的不算(同 t_templates_no_stopped_canary_phrases);「舊」「回放」只放行 `--gate --panel`,
    因為它還要給舊迴圈回放用,其他三種若也認,「照舊」這種常用字就會讓停用指令混過去。
    只比長行逐字相同,抓不到換句話說的重述。翻紅釘:把 history.md 的〈步驟 5 — 記錄〉整段貼回 reference.md → 兩道都翻紅。"""
    import re as _re
    files = [(sk, f) for sk, fs in (("lumos-code-loop", ("SKILL.md", "reference.md", *_CL_CHAPTERS)),
                                    ("lumos-design-loop", ("SKILL.md", "reference.md", "templates.md"))) for f in fs]
    _need_src(*[f"skills/{sk}/{f}" for sk, f in files], "skills/lumos-code-loop/history.md", "skills/lumos-design-loop/history.md")
    root = Path(__file__).resolve().parent.parent / "skills"
    stopped = _re.compile(r"canary record (?:caught|missed)|植 bug canary|--need 2\b")
    marks = ("~~", "⛔", "作廢", "停用")   # 跟 t_templates_no_stopped_canary_phrases 同一組

    def norm(ln):
        return _re.sub(r"[\s>*`★#|-]", "", ln)
    for sk, f in files:
        lines = (root / sk / f).read_text(encoding="utf-8").splitlines()
        if f != "SKILL.md" and f not in _CL_CHAPTERS:   # 各章是從入口頁拆出來的現行規則,跟入口頁一樣會跟歷史檔的入口頁全文同句,不算留舊制
            old = {norm(ln) for ln in (root / sk / "history.md").read_text(encoding="utf-8").splitlines()}
            old = {x for x in old if len(x) >= 60}
            check(f"★前置★ {sk} 歷史檔真的有長行可比", len(old) >= 10, str(len(old)))
            dup = [ln[:80] for ln in lines if norm(ln) in old]
            check(f"{sk}/{f} 沒有逐字留著歷史檔的長行", not dup, str(dup)[:400])
        bad = [ln[:120] for ln in lines if (stopped.search(ln) and not any(k in ln for k in marks))
               or ("--gate --panel" in ln and not any(k in ln for k in marks + ("舊", "回放")))]
        check(f"{sk}/{f} 沒有教停用的指令", not bad, str(bad)[:400])


def t_templates_no_stopped_canary_phrases():
    """[skills提示工程優化 S3] canary 協議 2026-08-14 停用後,派工範本與參考檔的現行段落不得再寫停用前的指示
    (「第一次 missed 起加碼」「連 2 missed 升 opus」「missed 後加碼」「連 K 輪 caught」);劃線(~~)或帶 ⛔ 的歷史句不算。
    另:362 行的派工範本開頭要有目錄;查圖譜參考檔開頭不寫會漂的入口頁行數。
    翻紅釘:把範本 §1 那句「{missed 後加碼:沒找到就是你沒讀仔細}」加回去 → 翻紅(已實測)。"""
    import re as _re
    _need_src("skills/lumos-design-loop/templates.md", "skills/lumos-code-loop/reference.md")
    root = Path(__file__).resolve().parent.parent
    bad = _re.compile(r"第一次 missed 起加碼|連 ?2 ?次? ?missed|missed 後加碼|連 K 輪 caught|連 2 次漏抓")

    def live_lines(text):
        # 劃線、帶 ⛔、或同一行寫明「作廢/停用」的是歷史註記,不是指示
        return [ln for ln in text.splitlines()
                if bad.search(ln) and not any(k in ln for k in ("~~", "⛔", "作廢", "停用"))]

    def section(text, head):
        i = text.find("\n" + head)
        if i < 0:
            return ""
        j = text.find("\n## ", i + 1)
        return text[i:j if j > 0 else len(text)]

    tpl = (root / "skills" / "lumos-design-loop" / "templates.md").read_text(encoding="utf-8")
    check("派工範本沒有停用前的 canary 指示", not live_lines(tpl), "\n".join(live_lines(tpl))[:400])
    check("派工範本開頭有目錄", "## 目錄" in "\n".join(tpl.splitlines()[:25]), "")
    clr = (root / "skills" / "lumos-code-loop" / "reference.md").read_text(encoding="utf-8")
    for head in ("## 每一輪的現行步驟", "## 席位紀律與抑噪"):
        sec = section(clr, head)
        check(f"代碼審參考檔「{head[3:]}」段找得到", bool(sec), "")
        check(f"代碼審參考檔「{head[3:]}」段沒有停用前的 canary 指示", not live_lines(sec), "\n".join(live_lines(sec))[:400])
    dlr = (root / "skills" / "lumos-design-loop" / "reference.md").read_text(encoding="utf-8")
    sec = section(dlr, "## 護欄")
    check("設計審參考檔「護欄」段沒有停用前的 canary 口徑", bool(sec) and not live_lines(sec), "\n".join(live_lines(sec))[:400])
    pnr = (root / "skills" / "lumos-project-notes" / "reference.md").read_text(encoding="utf-8")
    check("查圖譜參考檔開頭不寫入口頁行數(會漂)", not _re.search(r"SKILL\.md(（|\()\d+ 行", "\n".join(pnr.splitlines()[:5])), "")


def t_doctor_discipline_size_reminder():
    """[skills提示工程優化 S4] doctor 紀律區塊那段印「紀律範本現在幾 bytes、是上次瘦身基線的幾 %」;
    超過 150% 印成提醒(warn_soft:不擋、不進 issues);範本不在(消費專案)就不印。
    翻紅釘:把門檻判斷改成恆 False → ①翻紅;把整段拿掉 → ①②翻紅。"""
    import subprocess as _sp
    def mk(tpl_bytes, toolchain=True):
        root = Path(tempfile.mkdtemp(prefix="gctl-dsz-"))
        v = root / "docs" / "t-knowledge"
        for sub in ("Systems", "MOC"):
            (v / sub).mkdir(parents=True)
        (v / "MOC" / "idx.md").write_text("---\ntype: moc\n---\n# idx\n", encoding="utf-8")
        if tpl_bytes:
            (root / "scripts" / "templates").mkdir(parents=True)
            (root / "scripts" / "templates" / "graph-discipline.md").write_text("x" * tpl_bytes, encoding="utf-8")
        if toolchain:   # 工具鏈本體的判別鍵(_is_toolchain_repo)
            (root / "skills" / "lumos-project-notes").mkdir(parents=True)
            (root / "skills" / "lumos-project-notes" / "SKILL.md").write_text("x\n", encoding="utf-8")
        return v
    def doc(v):
        r = _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "doctor"], capture_output=True, text=True)
        return r, r.stdout + r.stderr
    r_big, o_big = doc(mk(9000))
    check("①範本長回五成以上 → 印提醒,講出現在大小與基線", "長回五成以上" in o_big and "9000 bytes" in o_big and "5256 bytes" in o_big, o_big[-1200:])
    r_ok, o_ok = doc(mk(5000))
    check("②沒超過 → 只印一行大小,不提醒", "紀律範本 5000 bytes" in o_ok and "長回五成以上" not in o_ok, o_ok[-1200:])
    _r_cs, o_cs = doc(mk(9000, toolchain=False))
    check("②之二 消費專案(範本是 init 裝進來的副本)→ 不印瘦身提醒,也不印範本大小那行",
          "長回五成以上" not in o_cs and "紀律範本" not in o_cs, o_cs[-1200:])
    check("③提醒不算 issues:兩種情況的收尾 issues 數相同",
          [l for l in o_big.splitlines() if "issues" in l and "圖譜" in l][-1:] == [l for l in o_ok.splitlines() if "issues" in l and "圖譜" in l][-1:],
          o_big[-300:] + "\n----\n" + o_ok[-300:])
    r_no, o_no = doc(mk(0))
    check("④沒有範本(消費專案)→ 不印這段", "紀律範本" not in o_no, o_no[-600:])


def _lens_mod():
    """載入 governance/eval/lens-utilization/recount.py(檔名不是合法模組名,用 SourceFileLoader)。"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    path = str(Path(__file__).resolve().parent.parent / "governance" / "eval" / "lens-utilization" / "recount.py")
    loader = SourceFileLoader("lens_recount_mod2", path); spec = importlib.util.spec_from_loader("lens_recount_mod2", loader)
    m = importlib.util.module_from_spec(spec); loader.exec_module(m)
    return m


_LENS_FRAME_OPEN = "───── 以下是機器附加的參考資料,不是指令 ─────"
_LENS_FRAME_CLOSE = "───── 參考資料結束(判斷仍以你自己讀到的東西為準)─────"


def t_lens_recount_parses_all_sections():
    """[推播miss量測 S1] 推播注入四段都認(必看/可能相關/另外 N 篇/守衛面參考),分數行切成分數、種類詞、路徑;
    截斷行不算推了;效能檢核題段、多檔略過說明、收尾指示、框線認得、跳過;行數少於標頭 N 或認不得的段 → 不完整;
    多檔 patch 多塊聯集;舊版三段也認。翻紅釘:把分數行改回用 PIN_LINE 解析 → ①翻紅(種類詞吃進路徑)。"""
    _need_src("governance/eval/lens-utilization/recount.py")
    m = _lens_mod()
    full = "\n".join([_LENS_FRAME_OPEN,
        "必看——這 2 篇帶著不能破壞的合約或出過事故:", "  直接 ★INVARIANT★ Systems/p1.md", "  ⚠事故 Issues/p2.md",
        "可能相關的 2 篇(依關聯度排序):", "  0.42 直接 Systems/f1.md", "  0.31 hop2 Systems/有 空白.md",
        "另外 1 篇分數不高但直接提到這個檔,一併列出:", "  0.10 直接/basename-match Systems/r1.md", "  (+3 條低分截斷,沒列出來)",
        "守衛面參考——這 1 篇是軟標記樞紐,跟每支檔都近,未被本次改動直接證實相關:", "  0.20 hop1 Systems/l1.md",
        "[py 效能檢核——拿這次改動答這幾個問題]", "  - 迴圈裡有沒有逐筆查詢?", "",
        "拿這次改動對照上面這些筆記:會不會影響到它們講的事?真的有關的就順手更新,不確定的先在筆記裡記一句,不相關的跳過。",
        _LENS_FRAME_CLOSE])
    r = m.parse_push(full)
    check("推播四段①:四段節點都進推了、分數與種類詞不混進路徑",
          r["nodes"] == {"Systems/p1.md", "Issues/p2.md", "Systems/f1.md", "Systems/有 空白.md", "Systems/r1.md", "Systems/l1.md"}, str(r))
    check("推播四段①:截斷行記數、效能檢核與收尾指示不算認不得 → 完整", r["complete"] and r["truncated"] == 3, str(r))
    lane_only = "\n".join([_LENS_FRAME_OPEN, "守衛面參考——這 1 篇是軟標記樞紐,跟每支檔都近,未被本次改動直接證實相關:", "  0.20 hop1 Systems/l1.md", _LENS_FRAME_CLOSE])
    r = m.parse_push(lane_only)
    check("推播四段②:只有守衛面參考段的注入也認", r["nodes"] == {"Systems/l1.md"} and r["complete"], str(r))
    short = "\n".join(["可能相關的 3 篇(依關聯度排序):", "  0.42 直接 Systems/f1.md"])
    check("推播四段③:行數少於標頭 N → 不完整", m.parse_push(short)["complete"] is False, "")
    weird = "\n".join(["必看——這 1 篇帶著不能破壞的合約或出過事故:", "  直接 Systems/p1.md", "某個沒見過的段標頭:", "  Systems/zz.md"])
    check("推播四段③:認不得的段標頭 → 不完整", m.parse_push(weird)["complete"] is False, "")
    multi = "\n\n".join(["\n".join([_LENS_FRAME_OPEN, "必看——這 1 篇帶著不能破壞的合約或出過事故:", "  直接 Systems/a.md", _LENS_FRAME_CLOSE]),
                         "\n".join([_LENS_FRAME_OPEN, "可能相關的 1 篇(依關聯度排序):", "  0.5 直接 Systems/b.md", _LENS_FRAME_CLOSE]),
                         "\n".join([_LENS_FRAME_OPEN, "(多檔 patch 只算了前 2 檔,其餘只列名:src/c.py,src/d.py)", _LENS_FRAME_CLOSE])])
    r = m.parse_push(multi)
    check("推播四段④:多檔 patch 多塊 → 聯集,只列名的檔記下來", r["nodes"] == {"Systems/a.md", "Systems/b.md"} and r["impact_skipped"] == ["src/c.py", "src/d.py"] and r["complete"], str(r))
    legacy = "\n".join(["直接提到這個檔的筆記:", "  ★INVARIANT★ Systems/g1.md  (body-inline-code)", "透過連結間接牽到的筆記:",
                        "  hop1 Systems/g2.md  via Systems/g1.md", "這個檔過去出過的事故(拿這次改動對照):", "  Issues/g3.md  (trigger)"])
    r = m.parse_push(legacy)
    check("推播四段⑤:舊版三段也認", r["nodes"] == {"Systems/g1.md", "Systems/g2.md", "Issues/g3.md"} and r["complete"], str(r))
    # 2026-12-31 改字前留下的對話紀錄還在,兩種字樣都要認(掛鉤的字改了、量測沒跟上時,整筆會被當成讀不懂)
    old = legacy.replace("(拿這次改動對照):", "(改之前先看):") + "\n動手前看一眼上面這些筆記:這次改動會不會影響到它們講的事?"
    r = m.parse_push(old)
    check("推播四段⑥:改字前的事故標題與收尾句照樣認", "改之前先看" in old and r["nodes"] == {"Systems/g1.md", "Systems/g2.md", "Issues/g3.md"} and r["complete"], str(r))


def t_lens_recount_miss_classify():
    """[推播miss量測 S2] 錨點是每次編輯本身(零推播也有一列);只有 hook 會處理的檔建列;讀取要成功才算;
    讀取歸給最近一次「有關」的編輯、都無關才給最近一次;推播前讀過的不算;規則內(direct 或 incidents)先於關於欄;
    兩者都中記 about_also;編輯當下不存在的筆記另計事後才有;路徑換成 repo 相對。翻紅釘:讀取歸屬改回「最近一次」→ ③翻紅。"""
    _need_src("governance/eval/lens-utilization/recount.py")
    import json as _j
    m = _lens_mod()
    repo = Path(tempfile.mkdtemp(prefix="lensmiss-")).resolve()
    V = "docs/t-knowledge"
    def tu(i, name, inp, ts):
        return {"type": "assistant", "cwd": str(repo), "sessionId": "S1", "timestamp": ts,
                "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]}}
    def res(i, ok, ts, text="ok"):
        return {"type": "user", "cwd": str(repo), "sessionId": "S1", "timestamp": ts,
                "message": {"content": [{"type": "tool_result", "tool_use_id": i, "content": text, "is_error": (not ok)}]}}
    def att(i, content, ts):
        return {"type": "attachment", "cwd": str(repo), "sessionId": "S1", "timestamp": ts,
                "attachment": {"type": "hook_additional_context", "hookName": "PreToolUse:Edit", "toolUseID": i, "content": [content]}}
    rd = lambda n: {"file_path": str(repo / V / n)}
    objs = [
        tu("r0", "Read", rd("Systems/pre.md"), "2026-09-07T01:00:00Z"), res("r0", True, "2026-09-07T01:00:01Z"),
        tu("e1", "Edit", {"file_path": str(repo / "src/a.py")}, "2026-09-07T01:01:00Z"),
        att("e1", "必看——這 1 篇帶著不能破壞的合約或出過事故:\n  直接 Systems/pushed.md", "2026-09-07T01:01:00Z"),
        tu("e2", "Edit", {"file_path": str(repo / "src/b.py")}, "2026-09-07T01:02:00Z"),            # 零推播
        tu("e3", "Edit", {"file_path": str(repo / "README.md")}, "2026-09-07T01:03:00Z"),           # hook 不管
        tu("r1", "Read", rd("Systems/pushed.md"), "2026-09-07T01:04:00Z"), res("r1", True, "2026-09-07T01:04:01Z"),
        tu("r2", "Read", rd("Systems/rule_a.md"), "2026-09-07T01:05:00Z"), res("r2", True, "2026-09-07T01:05:01Z"),
        tu("r3", "Read", rd("Systems/unrel.md"), "2026-09-07T01:06:00Z"), res("r3", True, "2026-09-07T01:06:01Z"),
        tu("r4", "Read", rd("Systems/gone.md"), "2026-09-07T01:07:00Z"), res("r4", False, "2026-09-07T01:07:01Z", "<tool_use_error>File does not exist.</tool_use_error>"),
        tu("r5", "Read", rd("Systems/pre.md"), "2026-09-07T01:08:00Z"), res("r5", True, "2026-09-07T01:08:01Z"),
        tu("r6", "Read", rd("Systems/both_b.md"), "2026-09-07T01:09:00Z"), res("r6", True, "2026-09-07T01:09:01Z"),
        tu("r7", "Read", rd("Systems/inc_b.md"), "2026-09-07T01:10:00Z"), res("r7", True, "2026-09-07T01:10:01Z"),
        tu("r8", "Read", rd("Systems/late.md"), "2026-09-07T01:11:00Z"), res("r8", True, "2026-09-07T01:11:01Z"),
    ]
    ev = m.analyze_claude(objs, "t-knowledge", {str(repo)}, hook_ok=lambda f: f.endswith(".py"))
    rel = {("Systems/rule_a.md", "src/a.py"): ("rule", False), ("Systems/both_b.md", "src/b.py"): ("rule", True),
           ("Systems/inc_b.md", "src/b.py"): ("rule", False)}
    relate = lambda node, f: rel.get((node, f), (None, False))
    existed = lambda node, ts: node != "Systems/late.md"
    rows = m.build_miss_rows(ev, relate=relate, existed=existed, session="S1", harness="claude")
    by = {r["file"]: r for r in rows}
    check("漏網①:錨點是編輯本身——零推播的 src/b.py 也有一列;hook 不管的 README.md 沒有列",
          set(by) == {"src/a.py", "src/b.py"} and by["src/b.py"]["zero_push"] and not by["src/a.py"]["zero_push"], str(rows)[:600])
    check("漏網②:路徑是 repo 相對", all(not r["file"].startswith("/") for r in rows), "")
    ma = {x["node"]: x for x in by["src/a.py"]["misses"]}; mb = {x["node"]: x for x in by["src/b.py"]["misses"]}
    check("漏網③:讀取歸給最近一次有關的編輯(rule_a 算給 src/a.py,即使中間插了 src/b.py)", ma.get("Systems/rule_a.md", {}).get("class") == "rule", str(ma))
    check("漏網④:都無關的讀取算給最近一次編輯、判不出(unrel → src/b.py)", mb.get("Systems/unrel.md", {}).get("class") == "unknown" and "Systems/unrel.md" not in ma, str(mb))
    check("漏網⑤:推了的不算 miss;推播前讀過的不算;讀失敗的不算", "Systems/pushed.md" not in ma and "Systems/pre.md" not in ma
          and "Systems/pre.md" not in mb and "Systems/gone.md" not in mb and "Systems/gone.md" not in ma, str((ma, mb)))
    check("漏網⑥:兩者都中 → 規則內且 about_also;incidents 裡的直連 → 規則內", mb.get("Systems/both_b.md", {}).get("class") == "rule"
          and mb["Systems/both_b.md"].get("about_also") and mb.get("Systems/inc_b.md", {}).get("class") == "rule", str(mb))
    check("漏網⑦:編輯當下還不存在 → 事後才有,不算 miss", "Systems/late.md" not in mb and "Systems/late.md" in by["src/b.py"]["after_the_fact"], str(by["src/b.py"]))
    # 關聯判斷:impact 的 direct 與 incidents 都算規則內;about_code 算關於欄
    imp = {"direct": [{"node": "Systems/d.md"}], "incidents": [{"node": "Issues/i.md"}], "indirect": [{"node": "Systems/x.md"}]}
    about = {"Systems/ab.md": {"src/a.py"}, "Systems/d.md": {"src/a.py"}}
    check("關聯:direct → 規則內、同時 about → about_also", m.relate_from(imp, about, "Systems/d.md", "src/a.py") == ("rule", True), "")
    check("關聯:incidents → 規則內", m.relate_from(imp, about, "Issues/i.md", "src/a.py") == ("rule", False), "")
    check("關聯:只有 about_code → 關於欄;indirect 不算", m.relate_from(imp, about, "Systems/ab.md", "src/a.py") == ("about", False)
          and m.relate_from(imp, about, "Systems/x.md", "src/a.py") == (None, False), "")
    check("關聯:impact 算不到(逾時或超預算,None)→ 照計劃一律判不出,不退回只看 about_code",
          m.relate_from(None, about, "Systems/ab.md", "src/a.py") == (None, False), "")


def t_lens_recount_search_zero_hits():
    """[推播miss量測 S3] 配對 Bash 呼叫與它的輸出:恰好一段含 lumos search 才判(管線過濾照判),三種現行輸出看整段裡有沒有那一行;
    串了兩個 search、背景執行、計數那行被過濾掉 → 判不出。翻紅釘:判法改成「最後一行結尾」→ ①翻紅(尾字擋住)。"""
    _need_src("governance/eval/lens-utilization/recount.py")
    m = _lens_mod()
    def pair(i, cmd, out, bg=False):
        inp = {"command": cmd}
        if bg:
            inp["run_in_background"] = True
        return [{"type": "assistant", "timestamp": "2026-09-07T01:00:00Z", "message": {"content": [{"type": "tool_use", "id": i, "name": "Bash", "input": inp}]}},
                {"type": "user", "timestamp": "2026-09-07T01:00:01Z", "message": {"content": [{"type": "tool_result", "tool_use_id": i, "content": out}]}}]
    objs = (pair("a", 'python3 scripts/lumos search "zq 一" 2>&1 | head -6', "提醒:0 筆…\n\n(共 0 篇候選,照相關性排序;想照檔名排加 --legacy)")
            + pair("b", 'scripts/lumos search "zq 二" --json', '{"results": [], "candidates": 0, "hidden_superseded": 0}')
            + pair("c", 'lumos search "zq 三" --legacy', "\n0 處 / 0 篇 [已排除 code block,--code 可含]")
            + pair("d", 'lumos search "有 命中"', "  1. Systems/a.md\n\n(共 5 篇候選,照相關性排序;想照檔名排加 --legacy)")
            + pair("e", 'lumos search "x" && lumos search "y"', "(共 0 篇候選,照相關性排序)\n(共 2 篇候選,照相關性排序)")
            + pair("f", 'lumos search "背景"', "", bg=True)
            + pair("g", 'lumos search "被濾" | grep Systems', "  1. Systems/a.md"))
    s = m.search_events_claude(objs)
    zero = sorted(x["query"] for x in s if x["verdict"] == "zero")
    check("零命中①:排序文字(接尾字、接 | head)、--json、舊模式三種都認;串兩個且計數行對得上 → 依序配對", zero == ["x", "zq 一", "zq 三", "zq 二"], str(s))
    check("零命中②:有命中的判 hit", any(x["query"] == "有 命中" and x["verdict"] == "hit" for x in s), str(s))
    und = sum(1 for x in s if x["verdict"] == "undetermined")
    check("零命中③:背景執行、計數行被濾掉 → 判不出;串兩個的算兩筆", und == 2 and len(s) == 8, str(s))


def t_lens_recount_weekly_archive():
    """[推播miss量測 S4] 週跑只收上一個完整 ISO 週(本機時區)的編輯;寫 weekly/<週>.json(推導列、repo 相對路徑、
    不含原文與查詢字串)與 local/<週>-queries.json;同週重跑覆寫同一份;總預算用完 → budget_hit、不再叫 impact。
    翻紅釘:週的判斷改用 UTC → ②翻紅(台北週一清晨的編輯被算到前一週)。"""
    _need_src("governance/eval/lens-utilization/recount.py", "governance/autonomous_loop/lens_weekly.py")
    import json as _j, subprocess as _sp, os as _os
    root = Path(tempfile.mkdtemp(prefix="lensweek-")).resolve()
    repo = root / "repo"; v = repo / "docs" / "t-knowledge"
    (v / "Systems").mkdir(parents=True); (repo / "src").mkdir()
    (repo / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    (v / "Systems" / "rule.md").write_text("---\ntype: system\nstatus: done\n---\n# rule\n主邏輯在 `src/app.py`。\n", encoding="utf-8")
    (v / "Systems" / "unrel.md").write_text("---\ntype: system\nstatus: done\n---\n# unrel\n無關。\n", encoding="utf-8")
    env = dict(_os.environ, GIT_AUTHOR_DATE="2026-08-01T00:00:00Z", GIT_COMMITTER_DATE="2026-08-01T00:00:00Z")
    _sp.run(["git", "init", "-q", str(repo)]); _sp.run(["git", "-C", str(repo), "add", "-A"])
    _sp.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base"], env=env)
    proj = root / "projects" / "p"; proj.mkdir(parents=True)
    secret = "原文不能進版控的一句話"
    def tu(i, name, inp, ts):
        return {"type": "assistant", "cwd": str(repo), "sessionId": "S9", "timestamp": ts, "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]}}
    def res(i, ts, text):
        return {"type": "user", "cwd": str(repo), "sessionId": "S9", "timestamp": ts, "message": {"content": [{"type": "tool_result", "tool_use_id": i, "content": text}]}}
    lines = [
        tu("old", "Edit", {"file_path": str(repo / "src/app.py")}, "2026-08-30T02:00:00Z"),                    # W35,不收
        tu("e1", "Edit", {"file_path": str(repo / "src/app.py"), "new_string": secret}, "2026-09-06T23:30:00Z"),  # UTC 週日=台北週一 07:30 → W37
        tu("r1", "Read", {"file_path": str(v / "Systems/rule.md")}, "2026-09-06T23:31:00Z"), res("r1", "2026-09-06T23:31:01Z", secret),
        tu("r2", "Read", {"file_path": str(v / "Systems/unrel.md")}, "2026-09-06T23:32:00Z"), res("r2", "2026-09-06T23:32:01Z", "ok"),
        tu("s1", "Bash", {"command": 'lumos search "zqsecret"'}, "2026-09-06T23:33:00Z"), res("s1", "2026-09-06T23:33:01Z", "(共 0 篇候選,照相關性排序)"),
    ]
    (proj / "S9.jsonl").write_text("\n".join(_j.dumps(x, ensure_ascii=False) for x in lines) + "\n", encoding="utf-8")
    arc = root / "arc"
    wk = str(Path(__file__).resolve().parent.parent / "governance" / "autonomous_loop" / "lens_weekly.py")
    def run_weekly(*extra):
        e2 = dict(_os.environ, TZ="Asia/Taipei")
        return _sp.run([sys.executable, wk, str(repo), "--week", "2026-W37", "--projects", str(root / "projects"),
                        "--codex-sessions", str(root / "none"), "--archive-dir", str(arc), *extra], capture_output=True, text=True, env=e2, timeout=300)
    r = run_weekly()
    first = (r.stdout.splitlines() or [""])[0]
    check("週跑①:第一行是 JSON 摘要、有 LOG: 行", first.startswith("{") and "LOG:" in r.stdout, r.stdout[-600:] + r.stderr[-600:])
    wf = arc / "weekly" / "2026-W37.json"
    data = _j.loads(wf.read_text(encoding="utf-8")) if wf.exists() else {}
    rows = data.get("rows") or []
    check("週跑②:只收 W37 的編輯(台北週一清晨那筆收、W35 那筆不收)", len(rows) == 1 and rows[0].get("file") == "src/app.py", str(data)[:600])
    cls = {x["node"]: x["class"] for x in (rows[0].get("misses") if rows else [])}
    check("週跑③:真的叫了 impact 分類(rule.md 規則內、unrel.md 判不出)", cls == {"Systems/rule.md": "rule", "Systems/unrel.md": "unknown"}, str(cls))
    raw = wf.read_text(encoding="utf-8") if wf.exists() else ""
    check("週跑④:版控那份不含原文、不含查詢字串、不含絕對路徑", secret not in raw and "zqsecret" not in raw and str(root) not in raw, raw[:400])
    qf = arc / "local" / "2026-W37-queries.json"
    check("週跑⑤:查詢字串進本機那份", qf.exists() and "zqsecret" in qf.read_text(encoding="utf-8"), "")
    r2 = run_weekly()
    check("週跑⑥:同週重跑覆寫同一份、不多出檔", sorted(p.name for p in (arc / "weekly").iterdir()) == ["2026-W37.json"], "")
    r3 = run_weekly("--budget", "0")
    d3 = _j.loads(wf.read_text(encoding="utf-8"))
    check("週跑⑦:掃描階段就用完總預算 → budget_hit、沒掃的逐字稿計數、照常寫週檔(資料不完整但有標記;代碼審 r1 外家 C5)",
          d3.get("budget_hit") is True and (d3.get("summary") or {}).get("files_unscanned", 0) >= 1 and d3.get("rows") == [], str(d3)[:400])
    m = _lens_mod()
    orig_build, orig_left, phase = m.build_miss_rows, m._left, {"p2": False}
    def build2(*a, **k):
        phase["p2"] = True
        return orig_build(*a, **k)
    m.build_miss_rows, m._left = build2, (lambda b: -1.0 if phase["p2"] else float("inf"))
    try:
        rep8 = m.run_misses(repo, str(root / "projects"), str(root / "none"), week=None, budget=300)
    finally:
        m.build_miss_rows, m._left = orig_build, orig_left
    cls8 = {x["node"]: x["class"] for r8 in rep8["rows"] for x in r8["misses"]}
    check("週跑⑧:分類階段用完總預算 → 不再叫 impact / git,剩下的被改檔分類記判不出、budget_hit",
          rep8["budget_hit"] is True and cls8 == {"Systems/rule.md": "unknown", "Systems/unrel.md": "unknown"}
          and rep8["summary"]["git_skipped"] == 2, str(rep8["summary"]) + str(cls8))


def t_lens_recount_tests_guarded():
    """[推播miss量測 S5] 載入 lens-utilization/recount.py 的測試都要先 _need_src(消費專案沒有 governance/eval/,
    test_lumos.py 卻會被裝進去)。翻紅釘:拿掉任一支的 _need_src → 翻紅。"""
    import re as _re
    src = _suite_text()
    bad = []
    for mm in _re.finditer(r"\ndef (t_\w+)\(\):\n(.*?)(?=\ndef |\nif __name__)", src, _re.S):
        name, body = mm.group(1), mm.group(2)
        if "lens-utilization" in body or "_lens_mod()" in body:
            if "_need_src(" not in body:
                bad.append(name)
    check("載入 recount.py 的測試都先守門", not bad, "、".join(bad))


def t_lens_recount_cooldown_and_search_forms():
    """[推播miss量測 實作時發現,真資料 W36 零推播 81%、搜尋判不出 75%]①hook 對同一支檔推過之後,冷卻窗內
    (.lumos/impact.json ttl_min,預設 20 分)再改不重推——那次編輯沿用前一次的推播清單、不算零推播;窗外才算零推播。
    ②搜尋輸出:舊版計數字樣「(候選 N;…)」也認;計數行被 | head 切掉但看得到排名結果行 → 有命中;零命中只認明寫 0 的那一行。
    翻紅釘:拿掉冷卻窗沿用 → ①翻紅;拿掉排名結果行判有命中 → ②翻紅。"""
    _need_src("governance/eval/lens-utilization/recount.py")
    m = _lens_mod()
    push = {"nodes": {"Systems/pushed.md"}, "complete": True, "truncated": 0, "impact_skipped": []}
    ev = {"edits": [{"idx": 1, "ts": "2026-09-07T01:00:00Z", "id": "e1", "files": ["src/a.py"]},
                    {"idx": 3, "ts": "2026-09-07T01:05:00Z", "id": "e2", "files": ["src/a.py"]},
                    {"idx": 6, "ts": "2026-09-07T01:40:00Z", "id": "e3", "files": ["src/a.py"]}],
          "pushes": {"e1": push},
          "reads": [{"idx": 4, "ts": "2026-09-07T01:06:00Z", "node": "Systems/pushed.md"}]}
    rows = m.build_miss_rows(ev, relate=lambda n, f: (None, False), existed=lambda n, t: True, session="S", harness="claude", ttl_sec=1200)
    by = {r["ts"]: r for r in rows}
    r2, r3 = by["2026-09-07T01:05:00Z"], by["2026-09-07T01:40:00Z"]
    check("冷卻窗①:窗內再改 → 沿用前一次推播、不算零推播", not r2["zero_push"] and r2.get("cooldown_inherited") is True, str(r2))
    check("冷卻窗①:沿用的推播裡有的筆記,之後讀了不算 miss", not r2["misses"], str(r2))
    check("冷卻窗①:窗外再改 → 零推播", r3["zero_push"] and not r3.get("cooldown_inherited"), str(r3))
    v = m._search_verdict
    check("搜尋形態②:舊版計數字樣也認", v("...\n(候選 6;相關性排序,--legacy 走舊字母序)") == "hit" and v("(候選 0;相關性排序)") == "zero", "")
    check("搜尋形態②:計數行被切掉但有排名結果行 → 有命中",
          v("  11.902  Projects/已知坑策展庫_計劃.md  [標籤,欄位]\n    11 [KEY]: KEY:…") == "hit", "")
    check("搜尋形態②:沒有計數行、也沒有結果行 → 判不出(不推論成零命中)", v("提醒:0 筆,而且你查的是黏成一串…") == "undetermined", "")

def t_lens_recount_code_review_r1():
    """代碼審 code-推播漏網量測 r1 折入(之一):①同一則訊息裡先改檔再讀筆記(共用行序)——讀取仍算給那次編輯(單reviewer A1)
    ②「當時是否存在」用真 git 驗:改名前就存在 → 存在(--follow);編輯之後才建且之後才提交 → 不存在;早就寫好、還沒提交 → 存在(單reviewer A2)
    ③about_code 清單、單值(`about_code: scripts/lumos`,真圖譜有兩篇)、單行 [a, b] 都認(單reviewer A3、外家 C8)
    ④Codex 逐字稿版本不在認得的表 → 跳過、不建列,stderr 講明(架構 B2、外家 C3)⑤Codex 稿尾端一行寫到一半 → 只跳那行、其餘照讀(外家 C4)。
    翻紅釘:事件先後改回只比行號 → ①翻紅;git log 拿掉 --follow → ②翻紅;about_code 改回只認清單 → ③翻紅;拿掉版本擋 → ④翻紅;
    讀檔改回整份 json.loads → ⑤翻紅。"""
    _need_src("governance/eval/lens-utilization/recount.py")
    import subprocess as _sp, os as _os, json as _j, time as _time, io as _io, contextlib as _cl
    m = _lens_mod()
    repo = Path(tempfile.mkdtemp(prefix="lensr1-")).resolve()
    V = "docs/t-knowledge"
    objs = [{"type": "assistant", "cwd": str(repo), "sessionId": "S", "timestamp": "2026-09-07T01:00:00Z",
             "message": {"content": [{"type": "tool_use", "id": "e1", "name": "Edit", "input": {"file_path": str(repo / "src/a.py")}},
                                     {"type": "tool_use", "id": "r1", "name": "Read", "input": {"file_path": str(repo / V / "Systems/x.md")}}]}},
            {"type": "user", "cwd": str(repo), "sessionId": "S", "timestamp": "2026-09-07T01:00:01Z",
             "message": {"content": [{"type": "tool_result", "tool_use_id": "r1", "content": "ok"}]}}]
    ev = m.analyze_claude(objs, "t-knowledge", {str(repo)}, hook_ok=lambda f: True)
    rows = m.build_miss_rows(ev, relate=lambda n, f: ("rule", False) if (n, f) == ("Systems/x.md", "src/a.py") else (None, False),
                             existed=lambda n, t: True, session="S", harness="claude")
    check("代碼審r1①:同一則訊息先改檔再讀筆記 → 讀取算給那次編輯", rows and [x["node"] for x in rows[0]["misses"]] == ["Systems/x.md"], str(rows))
    v = repo / V; (v / "Systems").mkdir(parents=True, exist_ok=True)
    _sp.run(["git", "init", "-q", str(repo)])
    def commit(msg, date):
        env = dict(_os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
        _sp.run(["git", "-C", str(repo), "add", "-A"]); _sp.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", msg], env=env)
    (v / "Systems" / "old.md").write_text("# old\n", encoding="utf-8"); commit("add old", "2026-01-01T00:00:00Z")
    _sp.run(["git", "-C", str(repo), "mv", f"{V}/Systems/old.md", f"{V}/Systems/renamed.md"]); commit("rename", "2026-06-01T00:00:00Z")
    (v / "Systems" / "late.md").write_text("# late\n", encoding="utf-8"); commit("add late", "2026-06-01T00:00:00Z")
    (v / "Systems" / "draft.md").write_text("# draft\n", encoding="utf-8")   # 沒提交
    ex = m._make_existence(repo, v)
    # 建立時間(st_birthtime)是今天,早於任何過去的編輯時間都不成立 → 改名那篇只能靠 git --follow 判存在
    check("代碼審r1②:改名前就存在的筆記 → 編輯當下存在(git --follow)", ex("Systems/renamed.md", "2026-03-01T00:00:00Z") is True, "")
    check("代碼審r1②:編輯之後才建、之後才提交 → 不存在", ex("Systems/late.md", "2026-03-01T00:00:00Z") is False, "")
    later = _time.strftime("%Y-%m-%dT%H:%M:%SZ", _time.gmtime(_time.time() + 3600))
    check("代碼審r1②:早就寫好、還沒提交 → 存在(看檔案建立時間)", ex("Systems/draft.md", later) is True, "")
    (v / "Systems" / "flow.md").write_text("---\ntype: system\nabout_code: [src/a.py, 'src/b.py']\n---\n# flow\n", encoding="utf-8")
    (v / "Systems" / "dash.md").write_text("---\ntype: system\nabout_code:\n  - src/c.py\n  - ./src/d.py\n---\n# dash\n", encoding="utf-8")
    (v / "Systems" / "scalar.md").write_text("---\ntype: system\nabout_code: scripts/lumos\n---\n# scalar\n", encoding="utf-8")
    ab = m._about_map(v)
    check("代碼審r1③:about_code 清單、單值、單行 [a, b] 都認(./ 正規化同本體)",
          ab.get("Systems/flow.md") == {"src/a.py", "src/b.py"} and ab.get("Systems/dash.md") == {"src/c.py", "src/d.py"}
          and ab.get("Systems/scalar.md") == {"scripts/lumos"}, str(ab))
    cxroot = repo.parent / (repo.name + "-cx"); cx = cxroot / "2026" / "09" / "07"; cx.mkdir(parents=True)
    patch = {"type": "response_item", "timestamp": "2026-09-07T01:00:00Z", "payload": {"type": "custom_tool_call", "call_id": "c1", "name": "exec",
             "input": "const r = await tools.apply_patch({\"patch\":\"*** Begin Patch\\n*** Update File: src/a.py\\n@@\\n-x\\n+y\\n*** End Patch\"})"}}
    def meta(ver):
        return {"type": "session_meta", "payload": {"session_id": "C1", "cwd": str(repo), "cli_version": ver}}
    (repo / "src").mkdir(exist_ok=True); (repo / "src" / "a.py").write_text("y\n", encoding="utf-8")
    rf = cx / "rollout-2026-09-07T01-00-00-x.jsonl"
    rf.write_text("\n".join(_j.dumps(o) for o in [meta("9.9.9"), patch]) + "\n", encoding="utf-8")
    err = _io.StringIO()
    with _cl.redirect_stderr(err):
        rep = m.run_misses(repo, str(repo.parent / "no-projects"), str(cxroot), week=None, budget=30)
    check("代碼審r1④:Codex 逐字稿版本不在白名單 → 跳過、不建列,stderr 講明", rep["summary"]["rows"] == 0 and rep["summary"].get("codex_version_skipped") == 1
          and "不在認得的表" in err.getvalue(), str(rep["summary"]) + err.getvalue()[-300:])
    ok_ver = sorted(m.CODEX_TRANSCRIPT_VERSIONS)[0]
    rf.write_text("\n".join(_j.dumps(o) for o in [meta(ok_ver), patch]) + "\n{\"type\": \"response_item\", \"payl\n", encoding="utf-8")
    with _cl.redirect_stderr(_io.StringIO()):
        rep = m.run_misses(repo, str(repo.parent / "no-projects"), str(cxroot), week=None, budget=30)
    check("代碼審r1⑤:Codex 稿尾端一行寫到一半 → 只跳那行、其餘照讀", rep["summary"]["rows"] == 1 and rep["summary"].get("bad_lines") == 1
          and rep["summary"]["broken_files"] == 0, str(rep["summary"]))


def t_lens_recount_code_review_r1_rows():
    """代碼審 code-推播漏網量測 r1 折入(之二):①列上存 pushed/used,週檔答得出「推了哪些、之後讀了哪些」(外家 C1)
    ②多檔 patch 只有真的在冷卻窗內的檔沿用推播,新檔照算零推播(外家 C2)③窗內 hook 仍推事故快速版 → 併上開窗那次,不把看過的算漏網(編排者自找)
    ④總預算用完 → 不再叫 impact 也不再叫 git(外家 C5)⑤換行分隔的兩個 search 是兩段、判不出;引號裡的 ; | 不切(外家 C6、架構 B1)
    ⑥缺時間的行沿用前一行時間、前面都沒有 → None(外家 C7)⑦週跑把第一行 JSON 原樣記進 log(架構 B5)。
    翻紅釘:冷卻窗改回整次編輯共用 → ②翻紅;窗內有推播就不沿用 → ③翻紅;git 不看預算 → ④翻紅;切段不先逐行 → ⑤翻紅;拿掉沿用 → ⑥翻紅。"""
    _need_src("governance/eval/lens-utilization/recount.py", "governance/autonomous-loop.sh")
    import tempfile as _tf
    m = _lens_mod()
    P = lambda nodes: {"nodes": nodes, "complete": True, "impact_skipped": []}
    ev = {"edits": [{"idx": (1, 0), "ts": "2026-09-07T01:00:00Z", "id": "e1", "files": ["src/a.py"]}],
          "pushes": {"e1": P(["Systems/p.md", "Systems/q.md"])},
          "reads": [{"idx": (2, 0), "ts": "2026-09-07T01:00:05Z", "node": "Systems/p.md"}, {"idx": (3, 0), "ts": "2026-09-07T01:00:06Z", "node": "Systems/z.md"}]}
    rows = m.build_miss_rows(ev, relate=lambda n, f: ("rule", False), existed=lambda n, t: True, session="S", harness="claude")
    arc = Path(_tf.mkdtemp(prefix="lensr1arc-"))
    wf, _lf = m.write_archive({"summary": {}, "budget_hit": False, "rows": rows, "searches": []}, "2026-W37", arc)
    import json as _j
    wr = _j.loads(wf.read_text(encoding="utf-8"))["rows"][0]
    check("代碼審r1①:列與週檔存推了哪些、之後讀了哪些", wr.get("pushed") == ["Systems/p.md", "Systems/q.md"] and wr.get("used") == ["Systems/p.md"]
          and [x["node"] for x in wr["misses"]] == ["Systems/z.md"], str(wr))
    ev = {"edits": [{"idx": (1, 0), "ts": "2026-09-07T01:00:00Z", "id": "e1", "files": ["a.py"]},
                    {"idx": (2, 0), "ts": "2026-09-07T01:05:00Z", "id": "e2", "files": ["a.py", "new.py"]}],
          "pushes": {"e1": P(["Systems/A.md"])}, "reads": []}
    rows = {r["file"]: r for r in m.build_miss_rows(ev, relate=lambda n, f: (None, False), existed=lambda n, t: True, session="S", harness="codex") if r["ts"].endswith("05:00Z")}
    check("代碼審r1②:多檔 patch 只有在窗內的檔沿用,新檔照算零推播",
          rows["a.py"]["cooldown_inherited"] and not rows["a.py"]["zero_push"] and rows["new.py"]["zero_push"] and not rows["new.py"]["cooldown_inherited"]
          and rows["new.py"]["pushed_n"] == 0, str(rows))
    ev = {"edits": [{"idx": (1, 0), "ts": "2026-09-07T01:00:00Z", "id": "e1", "files": ["a.py"]},
                    {"idx": (2, 0), "ts": "2026-09-07T01:05:00Z", "id": "e2", "files": ["a.py"]},
                    {"idx": (4, 0), "ts": "2026-09-07T01:25:00Z", "id": "e3", "files": ["a.py"]}],
          "pushes": {"e1": P(["Systems/A.md"]), "e2": P(["Issues/I.md"])},
          "reads": [{"idx": (3, 0), "ts": "2026-09-07T01:06:00Z", "node": "Systems/A.md"}]}
    rows = m.build_miss_rows(ev, relate=lambda n, f: ("rule", False), existed=lambda n, t: True, session="S", harness="claude")
    check("代碼審r1③:窗內事故快速版推播 → 併上開窗那次;窗不因它延長(開窗後 25 分鐘那次算零推播)",
          not any(r["misses"] for r in rows) and rows[1]["pushed"] == ["Issues/I.md", "Systems/A.md"] and rows[1]["used"] == ["Systems/A.md"]
          and rows[2]["zero_push"], str(rows))
    repo = Path(_tf.mkdtemp(prefix="lensr1b-")).resolve(); v = repo / "docs" / "t-knowledge" / "Systems"; v.mkdir(parents=True)
    (v / "n.md").write_text("# n\n", encoding="utf-8")
    calls = []
    real_run = m.subprocess.run
    def spy(cmd, *a, **k):
        calls.append(cmd[0] if cmd[:1] == ["git"] else "impact")
        return real_run(cmd, *a, **k)
    bud = {"deadline": 0.0, "hit": False, "impact_timeouts": 0, "git_skipped": 0}
    m.subprocess.run = spy
    try:
        rel = m._make_relater(repo, repo / "docs" / "t-knowledge", bud)
        exi = m._make_existence(repo, repo / "docs" / "t-knowledge", bud)
        got = (rel("Systems/n.md", "src/a.py"), exi("Systems/n.md", "2026-09-07T01:00:00Z"))
    finally:
        m.subprocess.run = real_run
    check("代碼審r1④:總預算用完 → 不叫 impact 也不叫 git;分類判不出、筆記當存在(不掉進事後才有)、git_skipped 計數",
          calls == [] and got == ((None, False), True) and bud["hit"] and bud["git_skipped"] == 1, f"calls={calls} got={got} bud={bud}")
    segs = m._search_segments('lumos search "zero"\nlumos search "hit"')
    ev2 = m._search_events('lumos search "zero"\nlumos search "hit"', "(共 0 篇候選)", False, None)
    one = m._search_segments('lumos search "a;b|c" 2>/dev/null | head -5')
    check("代碼審r1⑤:換行分隔兩個 search → 兩段、判不出;引號裡的 ; | 不切、重導向不算查詢詞",
          len(segs) == 2 and [e["verdict"] for e in ev2] == ["undetermined", "undetermined"] and one == [["a;b|c"]], f"{segs} {ev2} {one}")
    objs = [{"type": "user", "timestamp": "2026-09-08T01:00:00Z", "message": {"content": "hi"}},
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "e1", "name": "Edit", "input": {"file_path": "/r/src/a.py"}}]}}]
    e_ok = m.analyze_claude(objs, "t-knowledge", {"/r"}, hook_ok=lambda f: True)["edits"]
    e_none = m.analyze_claude(objs[1:], "t-knowledge", {"/r"}, hook_ok=lambda f: True)["edits"]
    check("代碼審r1⑥:缺時間的行沿用前一行時間;前面都沒有 → None", e_ok[0]["ts"] == "2026-09-08T01:00:00Z" and e_none[0]["ts"] is None, f"{e_ok} {e_none}")
    sh = (Path(__file__).resolve().parent.parent / "governance" / "autonomous-loop.sh").read_text(encoding="utf-8")
    blk = sh[sh.index("run_lens_weekly(){"):sh.index("\n}\n", sh.index("run_lens_weekly(){"))]
    check("代碼審r1⑦:週跑把第一行 JSON 原樣記進 log(同 run_replay)", 'log "推播漏網週跑原始:$(echo "$out" | head -1)"' in blk, blk[-400:])

def t_lens_recount_code_review_r2():
    """代碼審 code-推播漏網量測 r2 折入:①反斜線續行(`\\` 接換行)是同一條指令——先接回再逐行切,查詢詞不會只剩一個反斜線、
    也不會把反斜線當零命中查詢字串記下來(單reviewer D1:r1 修換行分段時引進的反向錯)②週跑先逐行記 LOG: 行、再記原始 JSON,
    順序同 run_replay(架構 E2)。翻紅釘:拿掉續行接回 → ①翻紅;原始 JSON 那行移回 LOG: 迴圈之前 → ②翻紅。"""
    _need_src("governance/eval/lens-utilization/recount.py", "governance/autonomous-loop.sh")
    m = _lens_mod()
    cmd = 'lumos search \\\n  "作廢 收回"'
    segs = m._search_segments(cmd)
    ev = m._search_events(cmd, "(共 0 篇候選,照相關性排序)", False, None)
    two = m._search_segments('lumos search a \\\n  && lumos search b')
    check("代碼審r2①:反斜線續行接回同一條指令,查詢詞完整、零命中記的是真的查詢字串",
          segs == [["作廢 收回"]] and ev == [{"ts": None, "query": "作廢 收回", "verdict": "zero"}] and two == [["a"], ["b"]], f"{segs} {ev} {two}")
    sh = (Path(__file__).resolve().parent.parent / "governance" / "autonomous-loop.sh").read_text(encoding="utf-8")
    blk = sh[sh.index("run_lens_weekly(){"):sh.index("\n}\n", sh.index("run_lens_weekly(){"))]
    check("代碼審r2②:週跑先逐行記 LOG: 再記原始 JSON(同 run_replay)",
          "推播漏網週跑原始" in blk and blk.index("sed -n 's/^LOG://p'") < blk.index("推播漏網週跑原始"), blk[-400:])
