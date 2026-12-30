# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_142_secgap_diff:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 沒登記資安護欄時明講「這次沒有判」([[Projects/資安檢查補三個缺口_計劃]] S1-S5)──
_SGAP_SAY = "提醒:資安證據檢查這次沒有判"
_SGAP_HOWTO = "commands/10-資安護欄.md"


def _sgap_env():
    """子程序的環境:拿掉掛鉤傳下來的 git 變數,免得臨時儲存庫的指令落到別的 repo。"""
    e = {k: v for k, v in _os_mod.environ.items() if not k.startswith("GIT_")}
    return {**e, **_SG_ENV}


def _sgap_run(*args, cwd):
    return subprocess.run([str(a) for a in args], capture_output=True, text=True, cwd=str(cwd), env=_sgap_env())


def _sgap_git(root, *a):
    r = _sgap_run("git", *a, cwd=root)
    if r.returncode != 0:
        raise AssertionError(f"git {a} 失敗:{r.stderr}")
    return r.stdout.strip()


def _sgap_put(root, files):
    for rel, text in files.items():
        f = Path(root) / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))


def _sgap_node(lifecycle, about):
    """登記一條護欄的節點;lifecycle=candidate、active…,broken=JSON 寫壞。"""
    import json as _j
    ctl = _seclist_ctrl("C1", lifecycle=lifecycle, evidence_refs=[], source={"kind": "requirement", "claim": "只有本人看得到", "decision_ref": "Systems/Home#d1"},
                        **({"retirement_reason": "入口拿掉", "replacement_id": None} if lifecycle == "retired" else {}))
    body = "{壞" if lifecycle == "broken" else _j.dumps({"schema_version": 1, "controls": [ctl]}, ensure_ascii=False)
    return ("---\ntype: system\nstatus: doing\nabout_code:\n" + "".join(f"  - {a}\n" for a in about)
            + "decisions:\n  - id: d1\n    content: 定案\n    status: active\n    decided_on: 2026-09-01\n---\n# Home\n\n```lumos-security-v1\n" + body + "\n```\n")


def _sgap_repo(files=None):
    """main 一筆:兩支 C# 檔、一篇沒登記的節點;files 蓋上去或多加。"""
    root = Path(tempfile.mkdtemp(prefix="gctl-secgap-")).resolve()
    _sgap_git(root, "init", "-q", "-b", "main")
    _sgap_put(root, {"src/A.cs": "class A {\n  [Authorize]\n  void M() {}\n}\n", "src/B.cs": "class B {\n  void M() {}\n}\n",
                     "docs/x-knowledge/Systems/Plain.md": "---\ntype: system\nstatus: doing\n---\n# Plain\n",
                     "docs/x-knowledge/MOC/i.md": "---\ntype: moc\n---\n# i\n", **(files or {})})
    _sgap_git(root, "add", "-A")
    _sgap_git(root, "commit", "-qm", "base")
    return root


def _sgap_commit(root, files, msg="改"):
    """一筆改動 → 範圍字串(這一筆的前後)。"""
    _sgap_put(root, files)
    _sgap_git(root, "add", "-A")
    _sgap_git(root, "commit", "-qm", msg)
    return "HEAD~1..HEAD"


def _sgap_cap(fn, *a, **k):
    """同一行程呼叫、收 stdout(每次開子程序要 1 到 3 秒);git 環境變數同樣先拿掉 → (回傳值, 印的字)。"""
    import contextlib
    import io
    old = {k2: v for k2, v in _os_mod.environ.items() if k2.startswith("GIT_")}
    for k2 in old:
        del _os_mod.environ[k2]
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rv = fn(*a, **k)
    finally:
        _os_mod.environ.update(old)
    return rv, buf.getvalue()


def _sgap_diff(root, rng="HEAD~1..HEAD", human=False):
    """→ (--json 的 security_gap, 人讀輸出(human=True 才跑,每跑一次一百多道 git), 分級, 離開碼)"""
    import json as _j
    mod = _load_lumos_inproc()
    rcj, j = _sgap_cap(mod._pitfall_diff_mode, rng, root, True, no_lint=True)
    rch, h = _sgap_cap(mod._pitfall_diff_mode, rng, root, False, no_lint=True) if human else (rcj, "")
    d = _j.loads(next(ln for ln in j.splitlines() if ln.startswith("{")))
    return d.get("security_gap"), h, d["tier"], (rcj, rch)


def _sgap_gap(root, rng):
    """只問提醒那一支(整套風險掃描一次要 4 秒、一百多道 git;案例多的表用這支,整條路由 _sgap_diff 顧)→ security_gap 或 None。"""
    r = _sgap_git(root, "-c", "core.quotePath=false", "diff", "--no-renames", "--name-only", "-z", rng)
    lines = {f: [ln[1:] for ln in _sgap_git(root, "diff", "--no-renames", "-U0", rng, "--", f).splitlines()
                 if ln[:1] in "+-" and not ln.startswith(("+++", "---"))] for f in r.split("\0") if f and not f.endswith(".md")}   # 筆記不是產品程式檔,而且有一案故意不是 UTF-8
    return _sgap_cap(_load_lumos_inproc()._secgap_diff, root, rng, lines, ())[0]


def t_secgap_diff_unregistered():
    """S1:碰到敏感寫法而專案沒登記 → pitfalls --diff 與 code-loop check(放行、擋下都要)印沒有判、哪一組、怎麼登記;離開碼與分級不變。"""
    import re as _re
    import json as _j
    root = _sgap_repo()
    try:
        plain = _sgap_commit(root, {"src/B.cs": "class B {\n  int n;\n  void M() {}\n}\n"})
        gap0, _o, tier0, _rc = _sgap_diff(root, plain)
        check("S1 對照:沒碰到敏感寫法不印", gap0 is None, str(gap0))
        for label, files in (("加 [AllowAnonymous]", {"src/B.cs": "class B {\n  int n;\n  [AllowAnonymous]\n  void M() {}\n}\n"}),
                             ("刪掉 [Authorize]", {"src/A.cs": "class A {\n  void M() {}\n}\n"})):
            gap, out, tier, rcs = _sgap_diff(root, _sgap_commit(root, files, label), human=label.startswith("加"))
            check(f"S1 {label}:scope=project、組名對、點名那支檔", gap == {"scope": "project", "kinds": ["登入或權限"], "files": list(files)}, str(gap))
            check(f"S1 {label}:離開碼 0、分級跟沒碰到時一樣", rcs == (0, 0) and tier == tier0, f"{rcs} {tier} {tier0}")
            if label.startswith("刪掉"):
                continue        # 印的句子與 code-loop check 走同一條路,真的跑一次就夠
            check(f"S1 {label}:人讀輸出印沒有判、組名、怎麼登記", _SGAP_SAY in out and "登入或權限" in out and _SGAP_HOWTO in out, out[-600:])
            c = _sgap_run(sys.executable, GRAPHCTL, "code-loop", "check", "--diff", "HEAD~1..HEAD", "--repo", root, cwd=root)
            check(f"S1 {label}:code-loop check 放行小結也印", c.returncode == 0 and _SGAP_SAY in c.stdout and _SGAP_HOWTO in c.stdout, c.stdout + c.stderr)
            hook = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
            fwd = _re.search(r"_cl_ok_forward_re='([^']+)'", hook).group(1)
            said = [ln for ln in c.stdout.splitlines() if _SGAP_SAY in ln or _SGAP_HOWTO in ln]
            check(f"S1 {label}:兩行都過得了掛鉤的放行轉印樣式", len(said) == 2 and all(_re.search(fwd, ln) for ln in said), f"{fwd}\n{said}")
            cj = _sgap_run(sys.executable, GRAPHCTL, "code-loop", "check", "--diff", "HEAD~1..HEAD", "--json", "--repo", root, cwd=root)
            check(f"S1 {label}:code-loop check --json 帶 security_gap", _j.loads(cj.stdout.strip().splitlines()[-1]).get("security_gap") == gap, cj.stdout[-400:])
        mod = _load_lumos_inproc()
        esc = "\n".join(mod._secgap_say({"scope": "project", "kinds": ["付款"], "files": ["a\u202eb.cs"]}))
        check("S1 檔名的控制字元要跳脫", "\u202e" not in esc and "\\u202e" in esc, esc)
        # 真的被別的檢查擋下(改到付款、寫資料庫的題沒有表態):一樣要印、照樣擋
        _sgap_commit(root, {"src/Pay.cs": "class Pay {\n  void M() { orders.refund(id); db.Execute(\"DELETE FROM t\"); }\n}\n"})
        c = _sgap_run(sys.executable, GRAPHCTL, "code-loop", "check", "--diff", "HEAD~1..HEAD", "--repo", root, cwd=root)
        out = c.stdout + c.stderr
        check("S1 前置:這筆真的被別的檢查(風險題沒表態)擋下", c.returncode == 1 and "擋下:" in out, f"{c.returncode} {out[-600:]}")
        check("S1 被別的檢查擋下時也印", _SGAP_SAY in out and "付款" in out and _SGAP_HOWTO in out, out[-600:])
        # 登記狀態算不出來:只印一行,分級與離開碼不變
        real = mod._secev_vault_report

        def boom(*_a, **_k):
            raise OSError("讀不到")
        for where in ("讀登記出錯",):
            mod._secev_vault_report = boom
            try:
                gap, out, tier, rcs = _sgap_diff(root, "HEAD~2..HEAD~1", human=True)
            finally:
                mod._secev_vault_report = real
            check(f"S1 {where} → 只說算不出來,分級與離開碼照舊", (gap or {}).get("scope") == "unknown" and "提醒:" in out and "算不出來" in out
                  and _SGAP_SAY not in out and rcs == (0, 0) and tier == tier0, f"{gap} {rcs} {tier} {out[-300:]}")
        # 資安證據那一道有判(主線或起點還有生效護欄)時,不能又說沒有判;「檔沒蓋到」跟它不衝突
        for scope, sec, shown in (("project", {"status": "blocked", "blocked": True, "controls": []}, False), ("inactive", {"status": "pass", "blocked": False, "controls": [{}]}, False),
                                  ("inactive", {"status": "pass", "blocked": False, "controls": []}, True), ("project", {"status": "no_registration"}, True),
                                  ("files", {"status": "pass", "blocked": False, "controls": [{}]}, True)):
            got = mod._secgap_unless_judged({"scope": scope, "kinds": ["付款"], "files": ["a.cs"]}, sec)
            check(f"S2 {scope}、資安證據{'有' if sec.get('controls') or sec.get('blocked') else '沒'}判 → {'印' if shown else '不印'}", bool(got) is shown, str(got))
    finally:
        shutil.rmtree(root)


def t_secgap_diff_registered_elsewhere():
    """S2:有登記時分三種——沒有一條生效(inactive)、生效但檔不在節點裡(files,只點名那幾支)、都蓋到(不印);寫壞與被這個分支刪掉也不印。"""
    home = "docs/x-knowledge/Systems/Home.md"
    gone, fence = "---\ntype: system\nstatus: doing\n---\n# Home\n", _sgap_node("active", ["src/A.cs"])
    chg = {"src/A.cs": "class A {\n  void M() {}\n}\n"}
    chg_b = {"src/B.cs": "class B {\n  [AllowAnonymous]\n  void M() {}\n}\n"}
    for label, life, files, want in (
            ("只改有蓋到的 A", "active", chg, None), ("只改沒蓋到的 B", "active", chg_b, ("files", ["src/B.cs"])),
            ("A、B 一起改", "active", {**chg, **chg_b}, ("files", ["src/B.cs"])), ("只有候選", "candidate", chg, ("inactive", ["src/A.cs"])),
            ("已退役", "retired", chg, ("inactive", ["src/A.cs"])), ("登記寫壞", "broken", chg, None),
            ("這個分支把生效登記刪了", "active", {**chg, home: gone}, None), ("這個分支把候選登記刪了", "candidate", {**chg, home: gone}, ("project", ["src/A.cs"])),
            ("這個分支把生效降成候選", "active", {**chg, home: _sgap_node("candidate", ["src/A.cs"])}, None),
            ("這個分支把生效退役", "active", {**chg, home: _sgap_node("retired", ["src/A.cs"])}, None),
            ("用途欄型別不對", _sgap_node("active", ["src/A.cs"]).replace('["security"]', "5"), chg, None),
            ("登記放錯資料夾", None, {**chg, "docs/x-knowledge/Projects/P.md": fence}, None),
            ("一篇兩塊", fence + fence[fence.index("```lumos"):], chg, None),
            ("筆記庫外的範例圍欄", None, {**chg, "README.md": fence, "docs/manual.md": fence}, ("project", ["src/A.cs"])),
            ("沒登記、另有一篇標籤寫法不對的無關筆記", None, {**chg, "docs/x-knowledge/Systems/T.md": "---\ntype: system\nstatus: doing\ntags: [flag/security-relevant]\n---\n# T\n"}, ("project", ["src/A.cs"])),
            ("沒登記、另有一篇不是 UTF-8 的無關筆記", None, {**chg, "docs/x-knowledge/Systems/L.md": b"---\ntype: system\n---\n\xe9\n"}, ("project", ["src/A.cs"])),
            ("沒登記、起點就有一篇不是 UTF-8 的筆記", {"docs/x-knowledge/Systems/L.md": b"---\ntype: system\n---\n\xe9\n"}, chg, ("project", ["src/A.cs"])),
            ("有登記的那篇變成不是 UTF-8(登記讀不出來,不能說成沒登記)", {home: fence.encode("utf-8") + b"\xe9\n"}, chg, ("unknown", [])),
            ("沒登記、有兩個筆記庫", {"docs/y-knowledge/Systems/Y.md": "---\ntype: system\n---\n# Y\n"}, chg, ("project", ["src/A.cs"])),
            ("兩個筆記庫、其中一個有登記", {"docs/y-knowledge/Systems/Home.md": fence}, chg, None),
            ("庫外有範例、庫裡有生效的", "active", {**chg_b, "README.md": _sgap_node("active", ["src/B.cs"])}, ("files", ["src/B.cs"]))):
        note = life if life is None or not isinstance(life, str) or life.startswith("---") else _sgap_node(life, ["src/A.cs"])
        root = _sgap_repo(note if isinstance(note, dict) else {home: note} if note else {})
        try:
            rng = _sgap_commit(root, files)
            gap = _sgap_gap(root, rng)
            got = (gap["scope"], gap["files"]) if gap else None
            check(f"S2 {label}", got == want, f"{got} 要 {want}")
            if label == "A、B 一起改":
                check("S2 對照:整套風險掃描交出來的跟只問這一支一樣", _sgap_diff(root, rng)[0] == gap, str(gap))
        finally:
            shutil.rmtree(root)


def t_secgap_diff_quiet():
    """S3:測試檔(含 C# 測試專案)、整行註解、文件、沒碰到五組寫法、超長行 → 不印、--json 不帶鍵。"""
    root = _sgap_repo()
    try:
        _sgap_commit(root, {"src/A.Tests/LoginTests.cs": "class LoginTests {\n  [Authorize]\n  void M() {}\n}\n",
                            "src/A.TestUtilities/Fake.cs": "class Fake {\n  [Authorize]\n}\n",
                            "src/B.cs": "class B {\n  // signIn(user) 之後再說\n  /* [Authorize] */\n  string birthday;\n  int[] login = null;\n  void M() {}\n}\n",
                            "docs/readme.md": "[Authorize] signIn(\n",
                            "web/min.js": "a" * 1990 + ";signIn(x);\n"})
        gap, _o, _t, _r = _sgap_diff(root)
        check("S3 都不提醒", gap is None, f"{gap}")
        gap, _o, _t, _r = _sgap_diff(root, _sgap_commit(root, {"web/app.js": "function f() { signIn(x); }\n", "web/P.razor": "@attribute [Authorize]\n"}))
        check("S3 對照:同一種寫法在產品程式、正常行長會提醒", gap and gap["files"] == ["web/P.razor", "web/app.js"], str(gap))
    finally:
        shutil.rmtree(root)
    mod = _load_lumos_inproc()
    for kind, yes, no in (
            ("登入或權限", ["await HttpContext.SignInAsync(p)", "_m.PasswordSignInAsync(u, p)", "x.CheckPasswordAsync(u)", "h.HashPassword(u, p)",
                      "auth.signInWithEmailAndPassword(e, p)", '[HttpDelete, Authorize(Roles="Admin")]', "@attribute [Authorize]", "jwt.verify(t, k)",
                      "check_password(p)", "def reset_password(u):", "sign_in(user)", "[AuthorizeAttribute]"],
             ["int[] design = signing;", "loginButton.text = x", "authorize = 1"]),
            ("付款", ["orders.refund(id)", "StripeClient.create()", "stripe.charges.create(x)", "_stripe.Refunds(x)", "create_payment(o)",
                    "const p = loadStripe(key)", "const s = useStripe();", "await getStripe().checkout", "initStripe({ key })",
                    "createStripeClient()", "newStripe(key)"],
             ["refundable = true", "// 退款", "StripedTable<Row>", "stripes.map(x)", "drawStripe(canvas)", "zebraStripe(x)", "new StripedList()", "createStripedRow(x)"]),
            ("個資", ["user.nationalId", "passport_no = x", "creditCardNumber"], ["birthday", "userId", "cardNumbers"]),
            ("檔案上傳或下載", ["IFormFile file", "await DownloadImageAsync(url)", 'consumes = "multipart/form-data"', "def upload_file(x):", "download_attachment(u)"], ["upload = 1", "downloaded"]),
            ("對外通知", ["var webhookUrl = x", "client.sendSms(p)", "send_mail(s, b)", "def send_email(to):"], ["send(x)", "notification"])):
        rx = mod._SECGAP_KINDS[kind]
        check(f"S3 {kind} 該中的都中", all(rx.search(s) for s in yes), str([s for s in yes if not rx.search(s)]))
        check(f"S3 {kind} 不該中的都不中", not any(rx.search(s) for s in no), str([s for s in no if rx.search(s)]))
    check("S3 PHP 的 #[…] 是屬性不是註解;# 開頭的註解照樣不看",
          (mod._secgap_lines_hit(["#[IsGranted('X')] function login($u) {"]), mod._secgap_lines_hit(["# login(u) 之後再說"])) == ({"登入或權限"}, set()), "")
    t0 = _cpu_now()
    for s in ("a" * 2000, "refund" * 333, "stripe" * 333, "send_" * 400, "[a" * 1000, "signInWith" * 200, "sendMail " * 222):
        mod._secgap_lines_hit([s] * 20)
    check("S3 上限長度的行 100 行 3 秒內比完(沒有平方時間)", _cpu_now() - t0 < 3, str(_cpu_now() - t0))


def t_secgap_plan():
    """S4:計劃提到敏感面而連到的節點沒登記 → pitfalls、--stage 需求與驗證、spec-gate 都印同一句;連到有登記的(候選也算)就不印。"""
    import json as _j
    plan = "docs/x-knowledge/Projects/P_計劃.md"
    pad = "這份計劃說明整體流程與畫面安排,逐步列出每一個步驟要做的事情與順序。" * 8

    def body(link, text):
        link = f'"{link}"' if link.startswith("[") else "Systems/" + link
        return (f"---\ntype: project\nstatus: doing\ncreated: 2026-10-01\nlands_in:\n  - {link}\n---\n# P\n\n## 為什麼\n\n{text}\n{pad}\n\n"
                "## 驗收條款\n\n- [S1] 當使用者按下按鈕時,系統應顯示結果。[manual:人工看畫面]\n\n## 回退\n\n還原提交。\n")
    auth = "使用者登入後依權限看到自己的資料。"
    reg = {"docs/x-knowledge/Systems/Home.md": _sgap_node("candidate", ["src/A.cs"])}
    prose = "---\ntype: system\nstatus: doing\n---\n# Home\n\n登記寫在 `lumos-security-v1` 區塊,這篇還沒寫。\n"

    mod = _load_lumos_inproc()

    def outs(root):
        f, got = str(root / plan), {}
        for label, stage in (("計劃", None), ("需求", "需求"), ("驗證", "驗證"), ("架構", "架構")):
            got[label] = _sgap_cap(mod.cmd_pitfalls, f, repo=str(root), stage=stage)[1]
        env = mod.Env(root / "docs/x-knowledge")
        got["規格閘"] = _sgap_cap(mod._spec_gate_security_line, env, "Projects/P_計劃.md")[1]
        return got
    for label, files, link, text, scope in (
            ("整個專案沒登記", {}, "Plain", auth, "project"), ("連到的沒登記、別篇有", reg, "Plain", auth, "plan"), ("連到有登記的", reg, "Home", auth, None),
            ("沒提到敏感面", {}, "Plain", "畫面多一個排序按鈕。", None), ("只提一次付款", {}, "Plain", "付款完成後回到首頁,退款另案。", None),
            ("付款提三次", {}, "Plain", "退款要能查。退款失敗要重試。退款完成要通知。", "project"),
            ("只寫在實務隱患的已排除行", {}, "Plain", "多一個按鈕。\n\n## 實務隱患\n\n- 已排除:登入與權限:這次不動\n", None),
            ("別節一句話帶到已排除、正文照樣碰", {}, "Plain", "舊寫法已排除,使用者登入後依權限看到自己的資料。", "project"),
            ("連到的只在散文提到登記", {"docs/x-knowledge/Systems/Home.md": prose}, "Home", auth, "project"),
            ("沒登記、另有一篇不是 UTF-8 的筆記", {"docs/x-knowledge/Systems/L.md": b"---\ntype: system\n---\n\xe9\n"}, "Plain", auth, "project"),
            ("連結不寫資料夾、連到有登記的", reg, "[[Home]]", auth, None),
            ("只寫在不做那節", {}, "Plain", "多一個按鈕。\n\n## 不做\n\n- 不改登入與權限\n\n## 別的\n", None)):
        root = _sgap_repo({**files, plan: body(link, text)})
        try:
            got = outs(root)
            hits = {k: _SGAP_SAY in v for k, v in got.items()}
            want = scope is not None
            check(f"S4 {label}:四個入口一致", hits == {"計劃": want, "需求": want, "驗證": want, "規格閘": want, "架構": False}, f"{hits}\n{got['規格閘'][-500:]}")
            j = _sgap_cap(mod.cmd_pitfalls, str(root / plan), repo=str(root), as_json=True)[1]
            sj = _sgap_cap(mod.cmd_pitfalls, str(root / plan), stage="需求", as_json=True)[1]
            jd, sd = _j.loads(j[j.index("{"):]), _j.loads(sj)
            check(f"S4 {label}:--json 的 scope", [(d.get("security_gap") or {}).get("scope") for d in (jd, sd)] == [scope, scope], f"{jd.get('security_gap')} {sd.get('security_gap')}")
        finally:
            shutil.rmtree(root)
    outside = Path(tempfile.mkdtemp(prefix="gctl-secgap-")).resolve()
    try:
        _sgap_put(outside, {"p.md": body("Plain", auth)})
        r = _sgap_run(sys.executable, GRAPHCTL, "pitfalls", "p.md", "--stage", "需求", cwd=outside)
        check("S4 計劃不在筆記庫裡 → 不印", r.returncode == 0 and _SGAP_SAY not in r.stdout, r.stdout + r.stderr)
    finally:
        shutil.rmtree(outside)


def t_secgap_evidence_howto():
    """S5:沒登記的專案跑 security evidence → 多一行怎麼登記;離開碼與判定不變。"""
    import json as _j
    root = _sgap_repo()
    try:
        r = _sgap_run(sys.executable, GRAPHCTL, "security", "evidence", cwd=root)
        check("S5 印怎麼登記、離開碼 0", r.returncode == 0 and _SGAP_HOWTO in r.stdout and "這一道不判" in r.stdout, r.stdout + r.stderr)
        j = _j.loads(_sgap_run(sys.executable, GRAPHCTL, "security", "evidence", "--json", cwd=root).stdout)
        check("S5 --json 判定不變", j["status"] == "no_registration" and j["blocked"] is False, str(j["status"]))
    finally:
        shutil.rmtree(root)


# 範圍 2:Android 四列(預期值來自計劃預期值表 S6 與官方文件的範例寫法,不從型錄或樣本檔抄)
_SGAP_KT = (
    # (說明, 程式, 要叫得出的列, 主寫對得上的列)
    ("綁加密物件", "class U(private val p: BiometricPrompt) {\n    fun open(c: Cipher) = p.authenticate(info, BiometricPrompt.CryptoObject(c))\n}\n",
     {"D-61"}, {"D-61"}),
    ("拿掉加密物件後剩下的那一行", "class U {\n    fun open() {\n        prompt.authenticate(info)\n    }\n}\n", {"D-61"}, set()),
    ("加密物件用變數傳、換行寫", "class U {\n    fun open() {\n        prompt.authenticate(\n            info,\n            cryptoObject,\n        )\n    }\n}\n", {"D-61"}, {"D-61"}),
    ("具名引數、換行寫", "class U {\n    fun open(c: Cipher) {\n        prompt.authenticate(\n            info = info,\n            crypto = BiometricPrompt.CryptoObject(c),\n        )\n    }\n}\n", {"D-61"}, {"D-61"}),
    ("加密物件存進欄位卻沒傳進去", "class U {\n    fun open(c: Cipher) {\n        cryptoObject = BiometricPrompt.CryptoObject(c)\n        saved = cryptoObject\n        prompt.authenticate(info)\n    }\n}\n", {"D-61"}, set()),
    ("建了加密物件卻沒傳進去", "class U {\n    fun open(c: Cipher) {\n        val co = BiometricPrompt.CryptoObject(c)\n        prompt.authenticate(info)\n    }\n}\n", {"D-61"}, set()),
    ("加密物件傳 null", "class U {\n    fun open() = prompt.authenticate(info, crypto = null)\n}\n", {"D-61"}, set()),
    ("用呼叫擋被蓋住的觸控", "fun guard(v: View) {\n    v.setFilterTouchesWhenObscured(true)\n}\n", {"D-62"}, {"D-62"}),
    ("擋被蓋住的觸控", "fun guard(v: View) {\n    v.filterTouchesWhenObscured = true\n}\n", {"D-62"}, {"D-62"}),
    ("把擋觸控關掉", "fun relax(v: View) {\n    v.filterTouchesWhenObscured = false\n}\n", {"D-62"}, set()),
    ("把藏覆蓋層關掉", "fun relax(w: Window) {\n    w.setHideOverlayWindows(false)\n}\n", {"D-62"}, set()),
    ("密碼欄什麼都沒防", "@Composable\nfun Login(pw: String) {\n    TextField(pw, {}, visualTransformation = PasswordVisualTransformation())\n}\n",
     {"D-62", "D-63"}, set()),
    ("整個視窗防截圖", "fun hide(w: Window) {\n    w.addFlags(WindowManager.LayoutParams.FLAG_SECURE)\n}\n", {"D-63"}, {"D-63"}),
    ("把防截圖清掉", "fun show(w: Window) {\n    w.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)\n}\n", {"D-63"}, set()),
    ("換行寫的清掉防截圖", "fun show(w: Window) {\n    w.clearFlags(\n        WindowManager.LayoutParams.FLAG_SECURE,\n    )\n}\n", {"D-63"}, set()),
    ("用 setFlags 清掉防截圖", "fun show(w: Window) {\n    w.setFlags(0, WindowManager.LayoutParams.FLAG_SECURE)\n}\n", {"D-63"}, set()),
    ("用反遮罩清掉防截圖", "fun show(p: WindowManager.LayoutParams) {\n    p.flags = p.flags and WindowManager.LayoutParams.FLAG_SECURE.inv()\n}\n", {"D-63"}, set()),
    ("用 or 加上防截圖", "fun hide(p: WindowManager.LayoutParams) {\n    p.flags = p.flags or WindowManager.LayoutParams.FLAG_SECURE\n}\n", {"D-63"}, {"D-63"}),
    ("在 apply 裡綁挑戰值", "fun spec(c: ByteArray) = KeyGenParameterSpec.Builder(\"d\", 4).apply {\n    setAttestationChallenge(c)\n}.build()\n", {"D-64"}, {"D-64"}),
    ("挑戰值給 null", "fun spec() = KeyGenParameterSpec.Builder(\"d\", 4).setAttestationChallenge( null).build()\n", {"D-64"}, set()),
    ("權杖綁這次請求", "fun req(hash: String) = StandardIntegrityTokenRequest.builder()\n    .setRequestHash(hash)\n    .build()\n", {"D-64"}, {"D-64"}),
    ("沒綁請求", "fun req() = IntegrityTokenRequest.builder().build()\n", {"D-64"}, set()),
    ("App 裡自己判 root", "fun check(c: Context) {\n    if (RootBeer(c).isRooted) finish()\n}\n", {"D-64"}, set()),
)
_SGAP_KT_ROWS = {"D-61", "D-62", "D-63", "D-64"}


def _sgap_kt_problems(m, kp, rows):
    """每段程式當成新檔送進推送前的情境題:叫得出哪幾列、主寫的證據樣式對不對得上 → 跟預期不同的清單。"""
    by_id = {r["id"]: r for r in rows}
    if not _SGAP_KT_ROWS <= set(by_id):
        return [f"決策表少了 {sorted(_SGAP_KT_ROWS - set(by_id))}"]
    out = []
    for what, code, want, ok in _SGAP_KT:
        segs = m._kt_sit_text_segments("a/b/X.kt", code, rows)
        got = {rid for sg in segs for rid in sg["rows"]} & _SGAP_KT_ROWS
        if got != want:
            out.append(f"{what}:叫出 {sorted(got)},預期 {sorted(want)}")
        passed = {rid for rid in got if kp._sit_first_pass(m, [sg for sg in segs if rid in sg["rows"]], by_id[rid], "main")[0] is not None}
        if passed != ok:
            out.append(f"{what}:主寫對得上 {sorted(passed)},預期 {sorted(ok)}")
    return out


def t_kt_security_situation_rows():
    """[S6] D-61 到 D-64:改動碰到生物辨識、密碼欄遮罩、防截圖、裝置真偽的寫法時叫得出對應的列;標準寫法對得上主寫、把防護關掉的寫法對不上。
    翻紅釘:觸發字拿掉 authenticate( → 「拿掉加密物件後剩下的那一行」叫不出;證據樣式改成只認名字 → 「把擋觸控關掉」「把防截圖清掉」變成對得上。"""
    print("t_kt_security_situation_rows")
    m, kp = _lng_module(), _ktpack()
    rows, probs = kp.dt_table(kp.CATALOG.read_text(encoding="utf-8"))
    check("S6 前置:決策表讀得懂", probs == [], str(probs[:3]))
    got = _sgap_kt_problems(m, kp, rows)
    check("S6 每段寫法叫得出的列與主寫對不對得上,都跟預期一樣", got == [], str(got)[:800])
    code = "class U {\n    fun open() {\n        prompt.authenticate(info)\n    }\n}\n"
    adds, dels = [(3, "        prompt.authenticate(info)")], ["        prompt.authenticate(info, BiometricPrompt.CryptoObject(c))"]
    rx = m._kt_sit_rows_rx(rows)
    hits = m._kt_sit_hits((adds, dels), code.split("\n"), rx)
    check("S6 把加密物件從呼叫裡拿掉的改動,新增的那一行叫得出 D-61", [(ln, "D-61" in g) for ln, g in hits] == [(3, True)], str(hits))
    check("已知限制:整行刪掉防護、沒有新增行的改動問不到(寫在型錄與 kotlin規則包;情境題改成也看刪行時這條要跟著改)",
          m._kt_sit_hits(([], ["    w.addFlags(WindowManager.LayoutParams.FLAG_SECURE)"]), code.split("\n"), rx) == [], "")
    text = kp.CATALOG.read_text(encoding="utf-8")
    for rid, old, new, what in (("D-61", "CryptoObject、authenticate(", "CryptoObject", "拿掉加密物件後剩下的那一行"),
                                ("D-62", r"\bfilterTouchesWhenObscured\s*=\s*true", r"\bfilterTouchesWhenObscured\b", "把擋觸控關掉"),
                                ("D-63", r"\baddFlags\s*\(.*\bFLAG_SECURE\b", r"\bFLAG_SECURE\b", "把防截圖清掉"),
                                ("D-64", r"(?!\s*null\b)", "", "挑戰值給 null")):
        line = next((x for x in text.split("\n") if x.startswith(f"| {rid} |")), "")
        bad_rows, _p = kp.dt_table(text.replace(line, line.replace(old, new), 1))
        got = _sgap_kt_problems(m, kp, bad_rows)
        check(f"★改壞★ {rid} 改成抓不到或只認名字 → 點名「{what}」", old in line and any(p.startswith(what) for p in got), str(got)[:300])
    note = (_cspack_repo() / _KTPACK_REL / "rules-unwired" / "architecture.yml").read_text(encoding="utf-8")
    check("生物辨識規則仍在不接閘那一級,而且寫明改由 D-61 問", "id: kt-biometric-no-crypto" in note and "D-61" in note, "")


_SGAP_CSRULE = "cs-auth-unsigned-token-accepted"


def t_csharp_unsigned_token_rule():
    """[S7] cs-auth-unsigned-token-accepted:壞例每處都報、已知漏三支與一般好例不報(行號另由 _CSSEC_BAD_HITS 那支逐行釘);
    拿掉任何一個排除條件,都有一支好例變成誤報;把量完後放掉的兩個排除條件加回去,對應的壞例就漏掉。預期值:計劃預期值表 S7 與 2026-12-24 實跑。"""
    print("t_csharp_unsigned_token_rule")
    import shutil as _sh
    m, sg = _ktpack(), _cssec_need_sg()
    root = _cspack_copy()
    try:
        pack = root / _CSPACK_REL
        yml = pack / "rules-unwired" / f"{_SGAP_CSRULE}.yml"
        orig = yml.read_text(encoding="utf-8")

        def names():
            got = {}
            for kind in ("bad", "good"):
                hits = _cssec_scan(m, sg, pack, "sgconfig-unwired.yml", pack / "samples" / kind / _SGAP_CSRULE)
                got[kind] = None if hits is None else {n: sum(1 for r, x, _ln in hits if x == n and r == _SGAP_CSRULE) for n in {h[1] for h in hits}}
            return got

        base = names()
        want_bad = {"UnsignedTokenAccepted.cs": 2, "DecryptionKeyStillUnsigned.cs": 1, "SamlAndJwtSameFile.cs": 1, "SamlAndJwtOptionsSameFile.cs": 2, "SignatureValidatorNull.cs": 1}
        check("S7 壞例每處都報,三支 known-miss- 不報", base["bad"] == want_bad, str(base["bad"]))
        check("S7 好例只有已知誤報那支會中", base["good"] == {"review-fp-OwnMiddleware.cs": 1}, str(base["good"]))
        miss = sorted(f.name for f in (pack / "samples" / "bad" / _SGAP_CSRULE).glob("known-miss-*.cs"))
        check("S7 前置:三支已知漏樣本在", miss == ["known-miss-AssignedLater.cs", "known-miss-CommentTricks.cs", "known-miss-NotLiteral.cs"], str(miss))
        sig = "    not: { has: { kind: assignment_expression, regex: '^SignatureValidator\\w*\\s*=', not: { regex: '=\\s*null$' } } }\n"
        jwt = "      not: { regex: 'AddJwtBearer|JwtBearerOptions|JwtSecurityToken|JsonWebTokenHandler' }\n"
        saml = orig[orig.index("  not:\n    inside:\n      kind: compilation_unit"):]
        for what, old, new, side, name, flagged in (
                ("拿掉「另給 SignatureValidator 就不報」", sig, "", "good", "CustomSignatureValidator.cs", True),
                ("拿掉「只用 SAML 的檔不報」", saml, "", "good", "SamlEnvelope.cs", True),
                ("SAML 那條不管檔裡有沒有 JWT", jwt, "", "bad", "SamlAndJwtSameFile.cs", False),
                ("加回「有解密金鑰就不報」", "SignatureValidator\\w*", "(SignatureValidator|TokenDecryptionKey)\\w*", "bad", "DecryptionKeyStillUnsigned.cs", False),
                ("SignatureValidator 給 null 也當成另有驗證", ", not: { regex: '=\\s*null$' }", "", "bad", "SignatureValidatorNull.cs", False),
                ("JWT 字樣少了 JwtBearerOptions 與 JwtSecurityToken", "JwtBearerOptions|JwtSecurityToken|", "", "bad", "SamlAndJwtOptionsSameFile.cs", False),
                ("改成連 true 也抓", r"=\s*false$", r"=\s*(true|false)$", "good", "SignedTokensRequired.cs", True),
                ("改成也抓 ValidateIssuerSigningKey", "'^RequireSignedTokens", "'^(RequireSignedTokens|ValidateIssuerSigningKey)", "good",
                 "SignedTokensRequired.cs", True)):
            yml.write_text(orig.replace(old, new, 1), encoding="utf-8")
            got = names()[side]
            check(f"★改壞★ {what} → {name} {'被誤報' if flagged else '漏掉'}", orig.count(old) == 1 and got is not None and (name in got) is flagged, str(got))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def _sgap_signing_doc_problems(cat, sec):
    """[S8] 型錄與技能文件講簽章驗證的字 → 問題清單。"""
    out = []
    row = next((x for x in cat.split("\n") if x.startswith("| SGC-26 |")), "")
    if f"`{_SGAP_CSRULE}`" not in row or "| 停放 |" not in row:
        out.append("〈告警型錄〉沒有 SGC-26 那一列,或級別不是停放")
    cover = _ktpack()._section(cat, "資安涵蓋") or ""
    cells = [x for x in cover.split("\n") if x.startswith("| ")]
    if not any(x.split("|")[1].count("`RequireSignedTokens`") and "SGC-26" in x and "停放(不擋)" in x for x in cells):
        out.append("〈資安涵蓋〉沒寫 RequireSignedTokens 由停放級的 SGC-26 認、不擋")
    for name, text in (("型錄", cat), ("技能文件", sec)):
        if not any("ValidateIssuerSigningKey" in x and "預設值" in x and "不等於關簽章驗證" in x for x in text.split("\n")):
            out.append(f"{name}沒寫明 ValidateIssuerSigningKey = false 是預設值、不等於關簽章驗證")
        if "`RequireSignedTokens = false`、`ValidateIssuerSigningKey = false`" in text or "`RequireSignedTokens`、`ValidateIssuerSigningKey` 設成 `false`)" in text:
            out.append(f"{name}還把兩個屬性並列成關簽章驗證")
    if not any("RequireSignedTokens = false" in x and "沒有會擋的機檢" in x and f"`{_SGAP_CSRULE}`" in x for x in sec.split("\n")):
        out.append("技能文件沒寫明 RequireSignedTokens = false 沒有會擋的機檢、只有停放級那條規則認得")
    return out


def t_csharp_signing_docs_correct():
    """[S8] 型錄與技能文件:RequireSignedTokens = false 只有停放級規則認得、不擋;ValidateIssuerSigningKey = false 是預設值、不等於關簽章驗證。
    翻紅釘:兩個屬性寫回並列、拿掉「不等於」那句、把級別寫成接閘,各報一條。"""
    print("t_csharp_signing_docs_correct")
    repo = _cspack_repo()
    cat, sec = (repo / _CSCAT_REL).read_text(encoding="utf-8"), (repo / _CSSKILL_SEC_REL).read_text(encoding="utf-8")
    got = _sgap_signing_doc_problems(cat, sec)
    check("S8 真文件 0 個問題", got == [], str(got))
    row = next((x for x in cat.split("\n") if x.startswith("| SGC-26 |")), "")
    for what, c2, s2, key in (
            ("技能文件兩個屬性又並列", cat, sec + "\n- 關簽章驗證(`RequireSignedTokens = false`、`ValidateIssuerSigningKey = false`)\n", "技能文件還把兩個屬性並列"),
            ("技能文件拿掉「不等於關簽章驗證」", cat, sec.replace("不等於關簽章驗證", "也算關簽章驗證"), "技能文件沒寫明 ValidateIssuerSigningKey"),
            ("SGC-26 寫成接閘", cat.replace(row, row.replace("| 停放 |", "| 接閘 |"), 1), sec, "級別不是停放"),
            ("技能文件說有會擋的機檢", cat, sec.replace("沒有會擋的機檢", "有機檢"), "沒有會擋的機檢")):
        got = _sgap_signing_doc_problems(c2, s2)
        check(f"★改壞★ {what} → 報那一條", len(got) == 1 and key in got[0], str(got))


# ═══ 測試總檔拆成分檔、簽章一檔一份(Projects/拆測試總檔_計劃)═══
_TS_ENTRY_TEXT = None


def _ts_split_mod():
    """切檔程式當模組載入;消費專案沒有就跳過。"""
    _need_src("scripts/suite_split.py")
    import importlib.util
    spec = importlib.util.spec_from_file_location("_suite_split_t", Path(GRAPHCTL).resolve().parent / "suite_split.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ts_entry():
    """不含任何測試的入口原文:拆過了就是入口本身;還沒拆(或單檔包)就照界線表把入口那幾段挑出來。"""
    global _TS_ENTRY_TEXT
    if _TS_ENTRY_TEXT is None:
        text = Path(__file__).resolve().read_bytes().decode("utf-8")
        if "\ndef t_" in text:
            sp = _ts_split_mod()
            us = sp.units(text)
            owner = sp.assign(us, *sp.load_plan(Path(GRAPHCTL).resolve().parents[1]))
            text = "".join(u.text for u, f in zip(us, owner) if f == sp.ENTRY)
        _TS_ENTRY_TEXT = text
    return _TS_ENTRY_TEXT


def _ts_box(parts):
    """沙盒:scripts/lumos、不含測試的入口、分檔 parts({檔名: 原文})→ (根目錄, 跑執行器的函式)。"""
    import os as _os, shutil as _sh
    box = Path(tempfile.mkdtemp(prefix="gctl-tsplit-"))
    (box / "scripts").mkdir()
    _sh.copy(GRAPHCTL, box / "scripts" / "lumos")
    (box / "scripts" / "test_lumos.py").write_text(_ts_entry(), encoding="utf-8")
    if parts:      # 入口開跑時要用、但定義在別的分檔裡的那個常數
        parts = {"test_000_stub.py": _TS_STUB, **parts}
    for name, text in parts.items():
        (box / "scripts" / "lumos_tests").mkdir(exist_ok=True)
        (box / "scripts" / "lumos_tests" / name).write_text(text, encoding="utf-8")

    def go(*a):
        return subprocess.run([sys.executable, str(box / "scripts" / "test_lumos.py"), *a], capture_output=True, text=True,
                              timeout=180, env=dict(_os.environ, TMPDIR=tempfile.gettempdir()))
    return box, go


def _ts_git(root, *a, ok=True):
    r = subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t.t", "-c", "core.hooksPath=/dev/null", *a],
                       capture_output=True, text=True)
    if ok and r.returncode != 0:
        raise AssertionError(f"git {a} rc={r.returncode}\n{r.stdout}{r.stderr}")
    return r


def _ts_put(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


_TS_A, _TS_B = "scripts/lumos_tests/test_001_a.py", "scripts/lumos_tests/test_002_b.py"
_TS_SIG = "governance/anchors/"


def _ts_repo(switch=True):
    """臨時工具鏈 repo:5 支假的該簽檔、2 個測試分檔,換成一檔一份簽章並提交 → (根目錄, 圖譜, 跑 lumos 的函式)。"""
    root, vault = _mk_anchor_repo()
    if switch:      # 單檔清單配分檔不是合法的組合,見 t_tsplit_parts_force_split
        _ts_put(root, _TS_A, "def t_a():\n    assert 1 == 1\n\n\ndef t_a2():\n    assert True\n")
        _ts_put(root, _TS_B, "def t_only_in_b():\n    assert 2 == 2\n")

    def go(*a):
        return run_inproc("anchor", *a, "--repo", str(root), vault=vault, cwd=root)
    r = go("approve", "--note", "初始", *(["--per-file"] if switch else []))
    if r.returncode != 0:
        raise AssertionError(r.stdout + r.stderr)
    _ts_git(root, "add", "-A")
    _ts_git(root, "commit", "-qm", "簽好")
    return root, vault, go


def t_tsplit_two_branches_merge_clean():
    """[S1] 兩條分支各改不同分檔的測試、各自重簽,互相合併零衝突,合完直接驗得過。
    輸入:甲改分檔 a、乙改分檔 b;再一輪甲、乙各開一個新的主題分檔。預期:合併 rc0、驗簽 rc0。判準來源:任務要求 1。
    對照組:同一件事用單檔清單做,合併會撞(證明這支測試分得出兩種簽法)。
    翻紅釘:簽章寫回同一個檔 → 紅。"""
    for label, edits in (("各改各的分檔", ((_TS_A, "\n\ndef t_new_a():\n    assert 3\n"), (_TS_B, "\n\ndef t_new_b():\n    assert 4\n"))),
                         ("各開新的主題分檔", (("scripts/lumos_tests/test_pay.py", "def t_p():\n    pass\n"),
                                       ("scripts/lumos_tests/test_ship.py", "def t_s():\n    pass\n")))):
        for split in (True, False):
            root, _v, go = _ts_repo(switch=split)
            main = _ts_git(root, "rev-parse", "HEAD").stdout.strip()
            for name, (rel, text) in zip(("one", "two"), edits):
                _ts_git(root, "checkout", "-q", "-b", name, main)
                p = root / (rel if split else "scripts/test_lumos.py")      # 對照組:單檔清單只有總檔,用改總檔代表「加一支測試」
                _ts_put(root, p.relative_to(root), (p.read_text(encoding="utf-8") if p.exists() else "") + (text if split else f"# {name}\n"))
                if go("approve", "--note", name).returncode != 0:
                    raise AssertionError("核可失敗")
                _ts_git(root, "add", "scripts", "governance")
                _ts_git(root, "commit", "-qm", name)
            r = _ts_git(root, "merge", "--no-edit", "one", ok=False)
            if split:
                v = go("verify")
                check(f"S1 {label}:合併沒有衝突", r.returncode == 0, r.stdout + r.stderr)
                check(f"S1 {label}:合完不用重簽就驗得過", v.returncode == 0, v.stdout + v.stderr)
            else:
                check(f"S1 {label}:對照組——單檔清單撞在清單上", r.returncode != 0 and "anchor-baseline.json" in r.stdout, r.stdout + r.stderr)


def t_tsplit_loader_runs_parts():
    """[S2] 入口照舊用 -k、--list、--shard、--suite 時,找得到也跑得到分檔裡的每一支。
    輸入:兩個分檔各一支測試,第二個用到第一個的輔助函式,入口沒有任何測試。
    預期:--list 照函式名列 2 支;-k 跑 2 支全過;兩片合起來剛好 2 支;關鍵字子集挑得到;紅的測試讓離開碼非 0。
    翻紅釘:拿掉載入那一行 → 全紅。"""
    box, go = _ts_box({"test_001_x.py": "def _zz_help():\n    return 3\n\n\ndef t_zz_b():\n    check('b', True, '')\n",
                       "test_002_y.py": "def t_zz_a():\n    check('a', _zz_help() == 3 and Path(__file__).name == 'test_lumos.py', __file__)\n"})
    names = lambda r: [x for x in r.stdout.splitlines() if x.startswith("t_")]   # noqa: E731
    r = go("--list")
    check("S2 --list 照函式名列出 2 支", r.returncode == 0 and names(r) == ["t_zz_a", "t_zz_b"], r.stdout + r.stderr)
    r = go("-k", "t_zz_")
    check("S2 -k 兩支都跑到、都過;分檔看到的 __file__ 是入口", r.returncode == 0 and "2 passed, 0 failed" in r.stdout, r.stdout + r.stderr)
    import json as _json
    _ts_put(box, "scripts/lumos_tests/test_003_z.py", "def t_zz_c():\n    check('c1', True, '')\n    check('c2', True, '')\n    check('c3', False, '')\n\n\n"
                                                       "def t_zz_d():\n    raise _SrcOnly('這台不跑')\n")
    go("-k", "t_zz_", "--json-summary", str(box / "sum.json"))
    got = _json.loads((box / "sum.json").read_text(encoding="utf-8"))
    check("S19 機讀摘要帶每支過幾條、紅幾條(搬移前後靠它逐支比)", got.get("per_test") == {"t_zz_a": [1, 0], "t_zz_b": [1, 0], "t_zz_c": [2, 1], "t_zz_d": [0, 0]}
          and got["skipped_names"] == ["t_zz_d"], str(got))
    (box / "scripts/lumos_tests/test_003_z.py").unlink()
    got = [names(go("--shard", f"{i}/2", "--list")) for i in (1, 2)]
    check("S2 兩片合起來剛好是全部", sorted(got[0] + got[1]) == ["t_zz_a", "t_zz_b"] and all(got), str(got))
    r = go("--suite", "keys", "--keys", "t_zz_a", "--list")
    check("S2 關鍵字子集挑得到分檔裡的測試", "t_zz_a" in names(r), r.stdout + r.stderr)
    _ts_put(box, "scripts/lumos_tests/test_002_y.py", "def t_zz_a():\n    check('a', False, '')\n")
    r = go("-k", "t_zz_a")
    check("S2 分檔裡的測試紅了,離開碼非 0", r.returncode == 1 and "1 failed" in r.stdout, r.stdout + r.stderr)


def t_tsplit_loader_refuses():
    """[S3] 分檔資料夾裡有不認得的東西、或最外層同名,就停下並講是哪個檔。入口與主程式各有一份收檔規則,拿同一組資料夾餵兩邊,判得要一樣。
    翻紅釘:任一邊的檔名規則放寬(例如收大寫)→ 紅;同名檢查拿掉 → 紅。"""
    m = _load_lumos_inproc()
    body = "def t_zz_ok():\n    pass\n"

    def both(make):
        root = Path(tempfile.mkdtemp(prefix="gctl-tsload-"))
        d = root / "scripts" / "lumos_tests"
        d.mkdir(parents=True)
        make(d)
        got = []
        for f in (lambda: _load_suite_parts(d, {"__name__": "zz"}), lambda: m._suite_part_rels(root)):
            try:
                f()
                got.append("")
            except (SystemExit, m.SuitePartsError) as e:
                got.append(str(e))
        return got
    good = {"一般分檔": lambda d: (d / "test_a1_b.py").write_text(body, encoding="utf-8"),
            "位元組碼快取與 .DS_Store 略過": lambda d: ((d / "__pycache__").mkdir(), (d / ".DS_Store").write_bytes(b"x"))}
    bad = {"helper.txt": lambda d: (d / "helper.txt").write_text("x", encoding="utf-8"),
           "sub": lambda d: (d / "sub").mkdir(),
           "test_Up.py": lambda d: (d / "test_Up.py").write_text(body, encoding="utf-8"),
           "conftest.py": lambda d: (d / "conftest.py").write_text(body, encoding="utf-8"),
           "test_a.py.bak": lambda d: (d / "test_a.py.bak").write_text(body, encoding="utf-8"),
           "test_link.py": lambda d: ((d.parent / "real.py").write_text(body, encoding="utf-8"), (d / "test_link.py").symlink_to(d.parent / "real.py"))}
    for k, f in good.items():
        check(f"S3 兩邊都收:{k}", both(f) == ["", ""], str(both(f)))
    for k, f in bad.items():
        got = both(f)
        check(f"S3 兩邊都擋並講出 {k}", all(k in x for x in got), str(got))
    outside = Path(tempfile.mkdtemp(prefix="gctl-tsload-out-"))
    root = Path(tempfile.mkdtemp(prefix="gctl-tsload-"))
    (root / "scripts").mkdir()
    (root / "scripts" / "lumos_tests").symlink_to(outside)
    got = []
    for f in (lambda: _load_suite_parts(root / "scripts" / "lumos_tests", {"__name__": "zz"}), lambda: m._suite_part_rels(root)):
        try:
            f()
            got.append(False)
        except (SystemExit, m.SuitePartsError):
            got.append(True)
    check("S3 整個資料夾是捷徑,兩邊都擋", got == [True, True], str(got))
    _box, go = _ts_box({"test_a.py": body, "test_b.py": body})
    r = go("--list")
    check("S3 兩個分檔有同名測試:停下並講出兩個檔", r.returncode != 0 and all(x in r.stderr for x in ("t_zz_ok", "test_a.py", "test_b.py")), r.stderr)
    _box, go = _ts_box({"test_a.py": "def check():\n    pass\n"})
    r = go("--list")
    check("S3 分檔蓋掉入口的輔助函式:停下並講出來", r.returncode != 0 and "check" in r.stderr and "test_a.py" in r.stderr, r.stderr)


def t_tsplit_entry_without_parts():
    """[S4] 入口一支測試都找不到(舊版工具只抄到入口、或資料夾被刪):離開碼 2 並叫人再更新一次,不能印「0 支」就算過。"""
    _box, go = _ts_box({})
    for a in (("-k", "t_x"), ("--list",), ("--suite", "docs")):
        r = go(*a)
        check(f"S4 {a}:離開碼 2、講要再跑 lumos update", r.returncode == 2 and "lumos update" in r.stderr, f"{r.returncode} {r.stderr}")


_TS_SELF_READERS = ("_ts_entry", "t_tsplit_growth_reminders")      # 准許直接讀 __file__ 原文的函式:它們要的就是入口那一支


def t_tsplit_suite_text_sees_all():
    """[S5] 要讀測試總檔原文的守衛,拿到的要是全部分檔;有人直接讀 __file__ 就紅。
    輸入:入口加兩個分檔,第一個結尾沒換行。預期:單檔包裡兩個分檔的測試都在行首、編得過、標記不在了。
    翻紅釘:拿掉補換行 → 第二檔第一支不見;任一支守衛改回直接讀 __file__ → 掃描紅。"""
    import re as _re
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-tsbundle-"))
    mark = "\n# >>> 載入測試分檔\n_load(1)\n# <<< 載入測試分檔\n"
    _ts_put(root, "scripts/test_lumos.py", "X = 1\n" + mark + "\nif 1:\n    pass\n")
    check("S5 沒有分檔時就是入口原樣", m._suite_bundle(root) == (root / "scripts/test_lumos.py").read_bytes(), "")
    _ts_put(root, _TS_A, "def t_a():\n    pass")
    _ts_put(root, _TS_B, "def t_only_in_b():\n    pass\n")
    got = m._suite_bundle(root).decode("utf-8")
    ns = {}
    exec(compile(got, "bundle", "exec"), ns)
    check("S5 兩個分檔的測試都在,載入那行拿掉了", {"t_a", "t_only_in_b", "X"} <= set(ns) and "_load(1)" not in got, got)
    for label, text in (("沒有標記", "X = 1\n"), ("標記兩組", mark + mark), ("標記顛倒", "\n# <<< 載入測試分檔\n\n# >>> 載入測試分檔\n")):
        _ts_put(root, "scripts/test_lumos.py", text)
        try:
            m._suite_bundle(root)
            ok = False
        except m.SuitePartsError:
            ok = True
        check(f"S5 入口{label}而有分檔:擋下,不給半份", ok, "")
    src = _suite_text()
    check("S5 這個 repo 的單檔包看得到每一支測試", {n for n in globals() if n.startswith("t_")} <= set(_re.findall(r"(?m)^def (t_\w+)", src)), "")
    me = r"__file__\)*(?:\.resolve\(\))?\)*"
    bad = []
    for piece in _re.split(r"(?m)^(?=def )", src)[1:]:
        name = _re.match(r"def (\w+)", piece).group(1)
        if name not in _TS_SELF_READERS and (_reads_whole_file(piece, r"(?<!m\.)" + me, me) or _re.search(r"\bcopy\w*\((?:\w+\.)?Path\(__file__\)(?:\.resolve\(\))?,", piece)):
            bad.append(name)
    check("S5 沒有測試直接讀或複製 __file__ 的原文(改用 _suite_text())", not bad, "、".join(bad))
    fake = "def t_x():\n    src = Path(__file__).read_" + "text()\n"
    check("S5 ★改壞★ 直接讀的寫法抓得到", _reads_whole_file(fake, r"(?<!m\.)" + me, me), fake)


def t_tsplit_vendor_bundle():
    """[S6] 安裝與更新消費專案:專案裡只有一個測試檔,含全部測試;第二次更新不再說要換新;來源組不起來時一個檔都不動。
    翻紅釘:改回逐檔照抄 → 專案的測試檔是空殼而紅;比對新舊沒用單檔包 → 第二次照樣說要換新而紅。"""
    m = _load_lumos_mod("lumos_tsplit_vendor")
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        src, root = _mk_vendor_src(a), Path(b)
        subprocess.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
        _ts_put(src, "scripts/test_lumos.py", _ts_entry())
        _ts_put(src, _TS_A, _TS_STUB + "\n\ndef t_zz_1():\n    check('1', True, '')")      # 結尾故意沒換行:下一檔的第一行不能黏上來
        _ts_put(src, _TS_B, "def t_zz_2():\n    check('2', True, '')\n")
        check("S6 前置:安裝成功", _run_vendor(src, root) == 0, "")
        check("S6 全新安裝不放測試檔(Projects/開新專案一次帶齊檢查_計劃 S7)", not list(root.rglob("*test*.py")), "")
        _ts_put(root, "scripts/test_lumos.py", "# 舊版\n")      # 舊專案本來就有的:照樣換成單檔包
        check("S6 前置:有舊版的更新成功", _run_vendor(src, root) == 0, "")
        have = sorted(p.relative_to(root).as_posix() for p in root.rglob("*test*.py") if ".git/" not in p.as_posix())
        check("S6 專案裡只有一個測試檔", have == ["scripts/test_lumos.py"], str(have))
        import shutil as _sh
        _sh.copy(GRAPHCTL, root / "scripts" / "lumos")      # 夾具的來源放的是假 lumos,執行器要真的那支
        r = subprocess.run([sys.executable, str(root / "scripts" / "test_lumos.py"), "--list"], capture_output=True, text=True, timeout=180)
        check("S6 單檔裡有全部測試", [x for x in r.stdout.splitlines() if x.startswith("t_")] == ["t_zz_1", "t_zz_2"], r.stdout + r.stderr)
        check("S6 第二次更新不再說測試檔要換新", "scripts/test_lumos.py" not in m._vendored_pending(src, root), str(m._vendored_pending(src, root)))
        _ts_put(src, _TS_B, "def t_zz_3():\n    pass\n")
        check("S6 來源的分檔變了就要換新", "scripts/test_lumos.py" in m._vendored_pending(src, root), "")
        _ts_put(src, "scripts/lumos_tests/oops.txt", "x")
        before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file() and ".git/" not in p.as_posix()}
        check("S6 來源組不起來:擋下", _run_vendor(src, root) is None, "")
        check("S6 來源組不起來:專案一個檔都沒動", before == {p: p.read_bytes() for p in root.rglob("*") if p.is_file() and ".git/" not in p.as_posix()}, "")


def t_tsplit_tamper_each_blocked():
    """[S7] 防竄改不比單檔時弱:刪一支測試、弱化斷言、刪整個分檔、刪一份簽章、加沒簽的分檔、連簽章一起刪(改完另開提交也算),
    逐種做一次,驗簽都要回 1 並指名那個檔。判準來源:任務要求 4。
    翻紅釘:拿掉任一條判斷 → 對應那一種紅。"""
    root, _v, go = _ts_repo()
    base = _ts_git(root, "rev-parse", "HEAD").stdout.strip()
    check("S7 前置:沒動過時驗得過", go("verify").returncode == 0, go("verify").stdout)
    a, b = root / _TS_A, root / _TS_B
    sig_b = root / f"{_TS_SIG}{_TS_B}.json"
    import json as _json
    cases = (
        ("刪一支測試", _TS_A, lambda: a.write_text("def t_a():\n    assert 1 == 1\n", encoding="utf-8")),
        ("弱化一條斷言", _TS_A, lambda: a.write_text(a.read_text(encoding="utf-8").replace("1 == 1", "True"), encoding="utf-8")),
        ("刪整個分檔", _TS_B, lambda: b.unlink()),
        ("刪一份簽章", _TS_B, lambda: sig_b.unlink()),
        ("加沒簽的分檔", "test_new.py", lambda: _ts_put(root, "scripts/lumos_tests/test_new.py", "def t_n():\n    pass\n")),
        ("分檔連簽章一起刪", _TS_B, lambda: (b.unlink(), sig_b.unlink())),
        ("簽章改成墓碑但檔還在", _TS_B, lambda: sig_b.write_text(_json.dumps({"file": _TS_B, "sha256": None}), encoding="utf-8")),
        ("簽章寫別的檔名", _TS_B, lambda: sig_b.write_text(sig_b.read_text(encoding="utf-8").replace("test_002_b", "test_001_a"), encoding="utf-8")),
        ("簽章留著合併衝突標記", _TS_B, lambda: sig_b.write_text("<<<<<<< HEAD\n" + sig_b.read_text(encoding="utf-8"), encoding="utf-8")),
        ("簽章的指紋寫成數字", _TS_B, lambda: sig_b.write_text(_json.dumps({"file": _TS_B, "sha256": 5}), encoding="utf-8")),
        ("簽章是捷徑", _TS_B, lambda: (sig_b.rename(root / "x.json"), sig_b.symlink_to(root / "x.json"))),
        ("整個簽章資料夾刪掉", "governance/anchors", lambda: __import__("shutil").rmtree(root / "governance" / "anchors")),
        ("指路檔被改", "anchor-baseline.json", lambda: (root / "governance" / "anchor-baseline.json").write_text("{}\n", encoding="utf-8")),
        ("分檔資料夾裡有不認得的東西", "helper.txt", lambda: _ts_put(root, "scripts/lumos_tests/helper.txt", "x")),
        ("多一支沒登記的 git 掛鉤", "scripts/hooks/post-merge", lambda: _ts_put(root, "scripts/hooks/post-merge", "x\n")),
        ("多一支沒登記的會談掛鉤", "scripts/hooks/claude/extra.py", lambda: _ts_put(root, "scripts/hooks/claude/extra.py", "x = 1\n")),
    )
    for label, name, do in cases:
        for commit in (False, True):
            do()
            if commit:
                _ts_git(root, "add", "-A")
                _ts_git(root, "commit", "-qm", label)
            r = go("verify")
            check(f"S7 {label}{'(已提交)' if commit else ''}:驗簽回 1 並指名 {name}", r.returncode == 1 and name in r.stdout, f"{r.returncode}\n{r.stdout}{r.stderr}")
            _ts_git(root, "reset", "-q", "--hard", base)
            _ts_git(root, "clean", "-qfd")
    b.unlink()
    sig_b.unlink()
    r = go("verify")
    check("S7 不見的檔:先印怎麼從舊提交取回檔與簽章,再印核可的完整指令",
          f"git checkout {base[:12]} -- {_TS_B} {_TS_SIG}{_TS_B}.json" in r.stdout and 'python3.14 scripts/lumos anchor approve --note "' in r.stdout
          and r.stdout.index("git checkout " + base[:12]) < r.stdout.index("anchor approve --note"), r.stdout)
    _ts_git(root, "checkout", base[:12], "--", _TS_B, f"{_TS_SIG}{_TS_B}.json")
    check("S7 照印的指令取回就驗得過", go("verify").returncode == 0, go("verify").stdout)


def t_tsplit_known_hook_message():
    """[S7] 早就登記的掛鉤只是簽章撞衝突或不見:照擋,但不說它「沒登記」、不叫人去改名單;真的多一支才說。
    處置提示只印給人看,不混進機讀輸出的原因清單。翻紅釘:名單只拿「簽章合格的」來比 → 紅。"""
    import json as _json
    root, _v, go = _ts_repo()
    sig = root / f"{_TS_SIG}scripts/hooks/pre-push.json"
    good = sig.read_text(encoding="utf-8")
    for label, do in (("撞衝突", lambda: sig.write_text("<<<<<<< HEAD\n" + good, encoding="utf-8")), ("不見", lambda: sig.unlink())):
        do()
        r = go("verify")
        check(f"S7 掛鉤簽章{label}:擋下、指名,不說沒登記", r.returncode == 1 and "scripts/hooks/pre-push" in r.stdout and "沒登記" not in r.stdout and "ANCHOR_FILES" not in r.stdout, r.stdout)
    sig.write_text(good, encoding="utf-8")
    _ts_put(root, "scripts/hooks/extra", "x\n")
    r, j = go("verify"), go("verify", "--json")
    check("S7 真的多一支:說沒登記、教怎麼處理", "沒登記" in r.stdout and "ANCHOR_FILES" in r.stdout, r.stdout)
    check("S7 機讀輸出只有原因,沒有處置提示", len(_json.loads(j.stdout)["roster"]) == 1, j.stdout)


def t_tsplit_parts_force_split():
    """[S7] 有測試分檔就一定照一檔一份驗:把清單檔換回單檔版、簽章資料夾刪掉,分檔就沒人簽,要擋下;再核可一次補得回來。
    翻紅釘:判模式只看簽章資料夾與清單版本 → 紅。"""
    root, _v, go = _ts_repo(switch=False)
    single = (root / "governance/anchor-baseline.json").read_bytes()
    check("S7 前置:沒有分檔時單檔清單照舊驗得過", go("verify").returncode == 0, go("verify").stdout)
    _ts_put(root, "scripts/lumos_tests/.DS_Store", "x")
    check("S7 分檔資料夾是空殼(只有雜檔):不算有分檔", go("verify").returncode == 0, go("verify").stdout)
    _ts_put(root, "scripts/lumos_tests/sub/x.py", "x\n")
    check("S7 資料夾裡有不認得的東西:照一檔一份擋下", go("verify").returncode == 1, go("verify").stdout)
    __import__("shutil").rmtree(root / "scripts/lumos_tests")
    _ts_put(root, _TS_A, "def t_a():\n    assert True\n")
    r = go("verify")
    check("S7 單檔清單配分檔:擋下並指名分檔", r.returncode == 1 and _TS_A in r.stdout, r.stdout)
    check("S7 核可一次就換成一檔一份、驗得過", go("approve", "--note", "補").returncode == 0 and go("verify").returncode == 0
          and (root / "governance/anchor-baseline.json").read_bytes() != single, go("verify").stdout)


def t_tsplit_small_change_judge():
    """[S7] 判小改動時,測試分檔跟掛鉤一樣算裁判檔:改到、刪掉(刪了就不在簽章名單裡)、改名搬走都點名。
    翻紅釘:拿掉分檔那個前綴 → 刪掉與搬走兩條紅。"""
    m = _load_lumos_inproc()
    root, _v, _go = _ts_repo()
    gone = "scripts/lumos_tests/test_gone.py"
    for label, f in (("改到", (_TS_A, 1, 0, "M", _TS_A)), ("刪掉", (gone, 0, 9, "D", gone)), ("改名搬走", ("x.py", 0, 0, "R", gone))):
        got = m._sc_judge(root, [f])
        check(f"S7 {label}分檔:點名", len(got) == 1 and "lumos_tests/" in got[0], str(got))
    check("S7 對照:不相干的檔不點名", m._sc_judge(root, [("x.py", 1, 0, "M", "x.py")]) == [], "")


def t_tsplit_old_list_bad_names():
    """[S7] 舊的單檔清單裡夾了指到外面的檔名(絕對路徑、往上跳、藏在中間往上跳、空字串、控制字元、不是字串):核可不寫到簽章資料夾外面、
    不當掉;正常的那支照樣留墓碑。印出來的檔名不帶控制字元。
    翻紅釘:拿掉檔名檢查 → 外面多出檔而紅。"""
    import json as _json
    root, _v, go = _ts_repo(switch=False)
    out = Path(tempfile.mkdtemp(prefix="gctl-tsout-"))
    victim = out / "victim.json"
    victim.write_text("原本的內容\n", encoding="utf-8")
    up = "/".join([".."] * 30) + str(victim)[:-5]
    bp = root / "governance/anchor-baseline.json"
    data = _json.loads(bp.read_text(encoding="utf-8"))
    sha = "a" * 64
    data["anchors"].update({str(victim)[:-5]: sha, up: sha, "scripts/../../../esc": sha, "": sha, "a\u0000b": sha, "scripts/\u001b[31mred.py": sha, "scripts/old.py": sha,
                            "scripts//two.py": sha, "./scripts/dot.py": sha, "\ud800": sha, "scripts/": sha, "scripts/" + "x" * 300: sha, "d/" * 600 + "x": sha})
    bp.write_text(_json.dumps(data), encoding="utf-8")
    _ts_git(root, "commit", "-qam", "舊清單")
    before = {p for p in root.parent.glob("*")}
    r = go("approve", "--per-file", "--note", "換")
    sigs = root / "governance/anchors"
    check("S7 外面的檔沒被動到", victim.read_text(encoding="utf-8") == "原本的內容\n" and {p for p in root.parent.glob("*")} == before, r.stdout + r.stderr)
    check("S7 正常的那支留墓碑", r.returncode == 0 and _json.loads((sigs / "scripts/old.py.json").read_text(encoding="utf-8"))["sha256"] is None, r.stdout + r.stderr)
    check("S7 核可印出來的字不帶控制字元", "\x1b" not in r.stdout + r.stderr and "red.py" in r.stdout, repr(r.stdout + r.stderr))
    r = go("verify")
    check("S7 核可一次之後驗得過(沒整理過的寫法不會一直說簽章不見了)", r.returncode == 0, r.stdout)
    m = _load_lumos_inproc()      # 寫檔前的最後一關,名單那道漏了也擋得住
    for label, bad in (("寫到外面", "../../../esc2"), ("寫法沒整理過", "scripts//three.py")):
        try:
            m._anchor_write_sig(root, bad, None, "now", "x")
            got = "沒擋"
        except m.SuitePartsError as e:
            got = str(e)
        check(f"S7 直接叫寫檔的那支{label}:擋下、沒有寫出檔", got != "沒擋" and not (sigs / f"{bad}.json").exists(), got)
    _ts_put(root, "scripts/lumos_tests/\u001b[31mevil.py", "x\n")
    r, r2 = go("verify"), go("approve", "--note", "x")
    check("S7 驗簽與擋下的訊息也不帶控制字元", r.returncode == 1 and r2.returncode == 2 and "\x1b" not in r.stdout + r.stderr + r2.stdout + r2.stderr
          and "evil.py" in r.stdout and "evil.py" in r2.stderr, repr(r.stdout + r2.stderr))
    root, _v, go = _ts_repo()      # 簽章資料夾裡有一支只叫 .json 的檔:寫任何一份之前就指名擋下,移走就好了
    a = root / _TS_A
    a.write_text(a.read_text(encoding="utf-8") + "# 改\n", encoding="utf-8")
    _ts_put(root, _TS_SIG + "scripts/.json", "x")
    was = _ts_git(root, "status", "--porcelain").stdout
    r = go("approve", "--note", "x")
    check("S7 名字不合格的簽章檔:指名那個檔、一份都沒寫", r.returncode == 2 and "governance/anchors/scripts/.json" in r.stderr and _ts_git(root, "status", "--porcelain").stdout == was, r.stdout + r.stderr)
    (root / _TS_SIG / "scripts/.json").unlink(missing_ok=True)
    check("S7 移走之後核可得過", go("approve", "--note", "x").returncode == 0 and go("verify").returncode == 0, "")


def t_tsplit_approve_touches_only_changed():
    """[S8] 核可只改寫有變的那一份簽章,其他檔一個位元組都不動;刪掉的檔留墓碑並印出檔名。
    翻紅釘:每次都整批重寫 → 改到的檔變多而紅。"""
    root, _v, go = _ts_repo()
    (root / _TS_A).write_text("def t_a():\n    assert 5\n", encoding="utf-8")
    r = go("approve", "--note", "改 a")
    st = sorted(x[3:] for x in _ts_git(root, "status", "--porcelain", "--", "governance").stdout.splitlines())
    check("S8 只多一份簽章的修改", r.returncode == 0 and st == [f"{_TS_SIG}{_TS_A}.json"], f"{st}\n{r.stdout}{r.stderr}")
    r = go("approve", "--note", "沒事再簽一次")
    check("S8 沒有東西變時再核可,一份都不改", "0 份有變" in r.stdout, r.stdout)
    (root / _TS_B).unlink()
    r = go("approve", "--note", "刪 b")
    import json as _json
    d = _json.loads((root / f"{_TS_SIG}{_TS_B}.json").read_text(encoding="utf-8"))
    check("S8 刪掉的檔:印出檔名、留墓碑與理由", _TS_B in r.stdout and d["sha256"] is None and d["note"] == "刪 b", f"{d}\n{r.stdout}")
    check("S8 留了墓碑就驗得過", go("verify").returncode == 0, go("verify").stdout)


def _ts_old_lumos():
    """改簽章格式之前那一版的 lumos(主線上的固定提交);這份複本沒有那段歷史就回 None。
    內容抓不到由 _old_version_bytes 判紅。"""
    body = _old_version_bytes(Path(GRAPHCTL).resolve().parents[1], "9cab01e4fc506cab7ec7e9d9f426da37cac10803", "scripts/lumos")
    if body is None:
        return None
    p = Path(tempfile.mkdtemp(prefix="gctl-oldlumos-")) / "lumos"
    p.write_bytes(body)
    return p


def t_tsplit_old_tool_told():
    """[S9] 舊版工具驗換過的專案:判不符並印出「要更新 lumos」;舊版重簽過之後,新版擋下,照印的指令跑一次就恢復。
    真的拿改動前那一版跑;線上淺層複本拿不到時,用它會寫出來的那份清單代替(只少了舊版驗簽那一條)。
    翻紅釘:指路檔改成空的 anchors → 舊版誤判通過而紅;新版不查指路檔內容 → 重簽過照樣放行而紅。"""
    root, vault, go = _ts_repo()
    old = _ts_old_lumos()
    if old:
        r = subprocess.run([sys.executable, str(old), "--vault", str(vault), "anchor", "verify", "--repo", str(root)], capture_output=True, text=True)
        check("S9 舊版驗簽:判不符,印得出要更新", r.returncode == 1 and "請先更新lumos" in r.stdout, r.stdout + r.stderr)
        r = subprocess.run([sys.executable, str(old), "--vault", str(vault), "anchor", "approve", "--repo", str(root), "--note", "舊版"], capture_output=True, text=True)
        check("S9 前置:舊版重簽真的改掉了指路檔", r.returncode == 0 and '"version": 1' in (root / "governance/anchor-baseline.json").read_text(encoding="utf-8"), r.stdout + r.stderr)
    else:
        _ts_put(root, "governance/anchor-baseline.json", '{"version": 1, "anchors": {}}\n')
    r = go("verify")
    check("S9 舊版重簽過:新版擋下並講指路檔", r.returncode == 1 and "anchor-baseline.json" in r.stdout, r.stdout)
    check("S9 照它印的指令核可一次就恢復", go("approve", "--note", "修回來").returncode == 0 and go("verify").returncode == 0, go("verify").stdout)


def t_tsplit_single_file_mode_unchanged():
    """[S10] 沒換成一檔一份的專案(消費專案都是):核可與驗簽的輸出、離開碼、檔案內容跟改動前那一版相同。
    消費專案剛好自己有 governance/anchors 資料夾時,也不能被當成換過。"""
    import json as _json
    import re as _re
    outs = []
    old = _ts_old_lumos()
    src = old.read_text(encoding="utf-8") if old else ""
    later = [x for x in _load_lumos_inproc().ANCHOR_FILES if old and f'"{x}"' not in src]      # 那一版之後才加進該簽名單的檔:只扣掉提醒裡的這幾個檔名,其他逐字比
    for tool in (Path(GRAPHCTL), old):
        if tool is None:
            continue
        root, vault = _mk_git_vault()
        for rel in ("scripts/test_lumos.py", "scripts/hooks/pre-commit", "scripts/hooks/pre-push", "governance/anchors/mine.json"):
            _ts_put(root, rel, "x\n")
        got = []
        for a in (("approve", "--note", "一"), ("verify",), ("verify", "--json"), None, ("verify",)):
            if a is None:
                _ts_put(root, "scripts/hooks/pre-push", "y\n")
                continue
            r = subprocess.run([sys.executable, str(tool), "--vault", str(vault), "anchor", *a, "--repo", str(root)], capture_output=True, text=True)
            out = (r.stdout + r.stderr).replace(str(root), "ROOT")
            for x in later:
                out = out.replace(f", {x}", "")
            got.append((r.returncode, out))
        text = (root / "governance/anchor-baseline.json").read_text(encoding="utf-8")
        got.append(_re.sub(r'"approved_at": "[^"]*"', "", text))
        outs.append(got)
        check("S10 清單仍是版本 1、沒有動到專案自己的資料夾", _json.loads(text)["version"] == 1 and sorted(p.name for p in (root / "governance/anchors").iterdir()) == ["mine.json"], text)
    check("S10 輸出、離開碼、檔案內容跟改動前相同", len(outs) == 1 or outs[0] == outs[1], str(outs))
    check("S10 前置:核可成功、改壞擋得下來", [x[0] for x in outs[0][:-1]] == [0, 0, 0, 1], str(outs[0]))


def t_tsplit_retired_file_has_exit():
    """[S22] 檔從該簽名單撤下、或連檔一起刪掉:核可後留墓碑,驗簽過得去;之後同一支檔又回來要重簽。
    翻紅釘:核可不替撤下的檔寫墓碑 → 永遠擋而紅。"""
    import json as _json
    m = _load_lumos_inproc()
    root, _v, go = _ts_repo()
    keep, rel = m.ANCHOR_FILES, "scripts/test_autonomous_loop.py"
    sig = root / f"{_TS_SIG}{rel}.json"
    try:
        m.ANCHOR_FILES = [x for x in keep if x != rel]
        r = go("verify")
        check("S22 撤下名單、檔還在:先擋", r.returncode == 1 and rel in r.stdout, r.stdout)
        check("S22 核可後留墓碑、驗得過", go("approve", "--note", "撤").returncode == 0 and _json.loads(sig.read_text(encoding="utf-8"))["sha256"] is None
              and go("verify").returncode == 0, go("verify").stdout)
        (root / rel).unlink()
        check("S22 連檔一起刪也過", go("verify").returncode == 0, go("verify").stdout)
        hook = "scripts/hooks/post-commit"      # 掛鉤資料夾裡的檔會自動跑:撤下名單但檔還在,照舊擋(單檔清單也是這樣)
        m.ANCHOR_FILES = [x for x in m.ANCHOR_FILES if x != hook]
        go("approve", "--note", "撤掛鉤")
        r = go("verify")
        check("S22 掛鉤撤下名單、檔還在:核可後照舊擋", r.returncode == 1 and hook in r.stdout, r.stdout)
        (root / hook).unlink()
        check("S22 掛鉤刪掉就過", go("verify").returncode == 0, go("verify").stdout)
    finally:
        m.ANCHOR_FILES = keep
    _ts_put(root, rel, "# 又回來了\n")
    r = go("verify")
    check("S22 又列回名單、檔也在:墓碑不算簽過", r.returncode == 1 and rel in r.stdout, r.stdout)


def t_tsplit_vanished_needs_base():
    """[S23] 簽章消失跟推送前的舊頂端比。輸入照預期值表:提交 1 有分檔與簽章,提交 2 兩個一起刪,提交 3 改別的。
    預期:不帶舊頂端比不出來(已知邊界,對照用);帶提交 1 → 擋,印的核可指令帶同一個 --base;照跑 → 留墓碑、再驗過得去。
    40 個 0 → 印「沒比到舊版」不擋;不存在的提交 → 擋並印出來,核可也擋;淺層複本 → 擋並講要完整歷史;舊版還是單檔清單 → 照樣比得出來。
    翻紅釘:--base 沒接進核可 → 墓碑補不出來而紅;讀不到就略過 → 紅。"""
    import json as _json
    root, _v, go = _ts_repo()
    one = _ts_git(root, "rev-parse", "HEAD").stdout.strip()
    sig = root / f"{_TS_SIG}{_TS_B}.json"
    (root / _TS_B).unlink()
    sig.unlink()
    _ts_git(root, "commit", "-qam", "二")
    _ts_put(root, "x.txt", "x")
    _ts_git(root, "add", "-A")
    _ts_git(root, "commit", "-qm", "三")
    _ts_git(root, "remote", "add", "origin", str(root))      # 沒登記遠端就找不到主線
    _ts_git(root, "update-ref", "refs/remotes/origin/main", one)      # 還在分支上:分岔點是提交 1
    r = go("verify")
    check("S23 分支上隔一個提交才驗:靠分岔點比得出來", r.returncode == 1 and _TS_B in r.stdout, r.stdout)
    _ts_git(root, "update-ref", "refs/remotes/origin/main", "HEAD")      # 已經推上主線:分岔點就是頂端自己
    check("S23 對照:不帶舊頂端比不出來", go("verify").returncode == 0, go("verify").stdout)
    r = go("verify", "--base", one)
    check("S23 帶舊頂端:擋下、指名、核可指令帶同一個 --base", r.returncode == 1 and _TS_B in r.stdout and f"--base {one}" in r.stdout, r.stdout)
    r = go("verify", "--base", "0" * 40)
    check("S23 40 個 0:印沒比到舊版、不擋", r.returncode == 0 and "沒比到舊版" in r.stdout, r.stdout)
    gone = "1234567890" * 4
    r, r2 = go("verify", "--base", gone), go("approve", "--note", "x", "--base", gone)
    check("S23 不存在的提交:驗簽擋下並印出那個提交;核可也擋", r.returncode == 1 and gone in r.stdout and r2.returncode == 2 and gone in r2.stderr, r.stdout + r2.stderr)
    r = go("approve", "--note", "真的要刪", "--base", one)
    check("S23 照指令核可:留墓碑,帶舊頂端再驗過得去", r.returncode == 0 and _json.loads(sig.read_text(encoding="utf-8"))["sha256"] is None
          and go("verify", "--base", one).returncode == 0, r.stdout + go("verify", "--base", one).stdout)
    shallow = Path(tempfile.mkdtemp(prefix="gctl-tsshallow-")) / "c"
    subprocess.run(["git", "clone", "-q", "--depth", "1", root.as_uri(), str(shallow)], capture_output=True)
    r = run_inproc("anchor", "verify", "--repo", str(shallow), cwd=shallow)
    check("S23 淺層複本:擋下並講要完整歷史", r.returncode == 1 and "完整歷史" in r.stdout, r.stdout + r.stderr)
    root, _v, go = _ts_repo(switch=False)      # 舊版本是單檔清單,換模式的同時刪掉一支該簽的檔
    (root / "scripts/hooks/post-commit").unlink()
    r = go("approve", "--per-file", "--note", "換")
    sig = root / f"{_TS_SIG}scripts/hooks/post-commit.json"
    check("S23 換模式那一次順手刪檔:留墓碑並印出來", "scripts/hooks/post-commit" in r.stdout and sig.is_file(), r.stdout + r.stderr)
    sig.unlink()
    r = go("verify")
    check("S23 舊版本是單檔清單,也比得出少了簽章", r.returncode == 1 and "scripts/hooks/post-commit" in r.stdout, r.stdout)


def t_tsplit_switch_interrupted_or_refused():
    """[S24] 換模式做到一半中斷(只有一半簽章、清單還是版本 1):驗簽擋,再核可一次就補齊。消費專案下換模式:擋下,一個檔都不動。"""
    root, _v, go = _ts_repo(switch=False)
    old = (root / "governance/anchor-baseline.json").read_bytes()
    go("approve", "--per-file", "--note", "換")
    for rel in ("scripts/test_lumos.py", "scripts/hooks/pre-push"):
        (root / f"{_TS_SIG}{rel}.json").unlink()
    (root / "governance/anchor-baseline.json").write_bytes(old)
    check("S24 做到一半:驗簽擋", go("verify").returncode == 1, go("verify").stdout)
    check("S24 再核可一次補齊", go("approve", "--note", "補").returncode == 0 and go("verify").returncode == 0, go("verify").stdout)
    root, vault = _mk_git_vault()
    _ts_put(root, "scripts/hooks/pre-commit", "x\n")
    before = _ts_git(root, "status", "--porcelain", "-uall").stdout
    r = run_inproc("anchor", "approve", "--per-file", "--note", "x", "--repo", str(root), vault=vault, cwd=root)
    check("S24 消費專案:擋下、一個檔都不動", r.returncode == 2 and _ts_git(root, "status", "--porcelain", "-uall").stdout == before, r.stdout + r.stderr)


def t_tsplit_prepush_unsaved_signature():
    """[S11] 簽章改了沒提交、或新簽章還沒 git add:推送掛鉤擋下並印提交指令(不然線上才紅)。翻紅釘:改回只看 diff → 沒追蹤的那種漏掉。"""
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ppc_repo()
    try:
        _ts_put(root, _TS_SIG + "scripts/a.py.json", "{}\n")
        _ts_git(root, "add", "governance")
        _ts_git(root, "commit", "-qm", "簽章")
        head = _ts_git(root, "rev-parse", "HEAD").stdout.strip()
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        rc, _l, out = _ppc_run(root, stdin)
        check("S11 前置:簽章都提交了就不擋", rc == 0, out[-800:])
        for label, rel in (("改了沒提交", "scripts/a.py.json"), ("還沒追蹤", "scripts/b.py.json")):
            _ts_put(root, _TS_SIG + rel, '{"x": 1}\n')
            rc, _l, out = _ppc_run(root, stdin)
            check(f"S11 {label}:擋下,提交指令含 governance/anchors", rc == 1 and "git add governance/anchor-baseline.json governance/anchors" in out, out[-800:])
            _ts_git(root, "checkout", "-q", "--", "governance")
            _ts_git(root, "clean", "-qfd", "--", "governance")
        import shutil as _sh
        real, box = _sh.which("git"), Path(tempfile.mkdtemp(prefix="gctl-tsgit-"))
        _ts_put(box, "git", f'#!/bin/sh\ncase "$*" in *"status --porcelain --untracked-files=all -- governance"*) echo "壞了" >&2; exit 128;; esac\nexec "{real}" "$@"\n')
        (box / "git").chmod(0o755)
        path = f"{box}:{_os_mod.environ['PATH']}"
        rc, _l, out = _ppc_run(root, stdin, PATH=path)
        text = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
        check("S11 簽章狀態只問 git 一次(失敗後再問一次,原因可能已經不見)", text.count('status --porcelain --untracked-files=all -- $_BASELINE') == 1, "")
        check("S11 git 查不出有沒有提交:擋下並講查不出來(帶 git 的原話),不當成乾淨", rc == 1 and "查不出簽名檔" in out and "壞了" in out and "改過了但沒提交" not in out, out[-800:])
        a = text.index('_BASELINE_DIRTY=""\n')      # 同一道閘只記一筆:把那一段抽出來、兩支記帳函式換成印字
        part = text[text.index('_BASELINE="governance/anchor-baseline.json"\n'):text.index("# ══ 閘的順序", a)]
        fake = 'pp_record_block() { echo "記擋下 $1"; }\npp_record_gate() { echo "記 $1 $3"; }\n'
        r = subprocess.run(["/bin/bash", "-c", f'REPO_ROOT="{root}"\n{fake}{part}'], capture_output=True, text=True, env={**_os_mod.environ, "PATH": path})
        check("S11 查不出來時只記擋下,不再記一筆通過", [x for x in r.stdout.splitlines() if x.startswith("記")] == ["記擋下 anchor-baseline"], r.stdout + r.stderr)
        _ts_put(box, "git", f'#!/bin/sh\ncase "$*" in *"status --porcelain"*) echo "warning: 只是警告" >&2;; esac\nexec "{real}" "$@"\n')
        rc, _l, out = _ppc_run(root, stdin, PATH=path)
        check("S11 git 成功但印了警告:不當成有改動", rc == 0, out[-800:])
        _sh.rmtree(root / "skills" / "lumos-project-notes")      # 消費專案:剛好自己有 governance/anchors,指令照舊講單檔清單
        _ts_put(root, "governance/anchor-baseline.json", '{"x": 1}\n')
        _ts_put(root, _TS_SIG + "scripts/c.py.json", "{}\n")
        rc, _l, out = _ppc_run(root, stdin)
        check("S11 消費專案:提交指令只提清單檔", rc == 1 and "git add governance/anchor-baseline.json &&" in out, out[-800:])
    finally:
        _ppc_cleanup(root)


def t_tsplit_readers_follow():
    """[S12] 讀簽章名單的其他地方都認得一檔一份:小改動閘的裁判檔、簿記檔、純文件、各層防護狀態。"""
    import os as _os
    m = _load_lumos_inproc()
    root, _vault, go = _ts_repo()
    got = m._sc_judge(root, [(_TS_A, "M", 1, 1, "")])
    check("S12 小改動閘:改到有簽章的分檔算動到裁判", any(_TS_A in x for x in got), str(got))
    sig = f"{_TS_SIG}{_TS_A}.json"
    check("S12 簽章檔算簿記,不算程式改動", sig.startswith(m._BOOKKEEPING_DIRS), "")
    _ts_put(root, sig, "{}\n")
    _ts_git(root, "commit", "-qam", "只動簽章")
    r = m._test_suite_for_range(root, "HEAD~1..HEAD")
    check("S12 只推簽章檔:不算純文件推送,要全套", r["suite"] == "full" and _TS_SIG in r["reason"], str(r))
    row = lambda: next(x for x in m.enforcement_status(root, Path(_os.environ["HOME"])) if x["layer"] == "anchor-baseline")   # noqa: E731
    check("S12 防護狀態:簽章壞了 → degraded", row()["status"] == "degraded", str(row()))
    go("approve", "--note", "修")
    check("S12 防護狀態:修好 → active", row()["status"] == "active", str(row()))
    root, _vault, _go = _ts_repo(switch=False)
    for text in ("[]\n", '{"anchors": [1]}\n'):
        _ts_put(root, "governance/anchor-baseline.json", text)
        try:
            got = m._anchor_registered(root)
        except ValueError as e:
            got = str(e)
        check(f"S12 單檔清單的內容不是清單的樣子 {text.strip()}:講得出是哪個檔", "anchor-baseline.json" in str(got), str(got))


_TS_MINI = ('import sys\n\n\ndef mkvault():\n    return 1\n\n\n# ═══ 甲 ═══\ndef t_a():\n    x = 1\n    k = 0\n    z = 0\n    y = 1\n\n\n'
            '@deco\ndef t_b():\n    pass\n\n\nfor _k in "ab":\n    R[_k] = 1\n\n\n# ═══ 執行器 ═══\ndef _load_suite_parts(d, ns):\n    pass\n\n\ndef main():\n    return 0\n\n\n'
            '# ═══ 乙 ═══\ndef t_c():\n    v = 1\n\n\ndef t_d():\n    pass\n\n\n# >>> 載入測試分檔\n_load_suite_parts(1, globals())\n# <<< 載入測試分檔\n\n\n'
            'if __name__ == "__main__":\n    sys.exit(main())\n')


def _ts_mini_repo():
    """只有一支小總檔與界線表的 repo → (根目錄, 跑切檔程式的函式)。"""
    import json as _json
    _need_src("scripts/suite_split.py")
    root = Path(tempfile.mkdtemp(prefix="gctl-tsmini-"))
    _ts_git(root, "init", "-q", "-b", "main")
    _ts_put(root, "scripts/test_lumos.py", _TS_MINI)
    _ts_put(root, "governance/suite-split-plan.json", _json.dumps(
        {"entry": [["", "t_a"], ["_k", "t_c"]], "parts": [["test_001_a.py", "t_a"], ["test_002_c.py", "t_c"]]}))
    _ts_put(root, "governance/anchor-baseline.json", '{"a": 1}\n')
    _ts_git(root, "add", "-A")
    _ts_git(root, "commit", "-qm", "拆之前")

    def tool(*a):
        r = subprocess.run([sys.executable, str(Path(GRAPHCTL).resolve().parent / "suite_split.py"), "--root", str(root), *a], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr
    return root, tool


def _ts_sub(root, rel, a, b):
    p = Path(root) / rel
    s = p.read_text(encoding="utf-8")
    if s.count(a) != 1:
        raise AssertionError(f"{rel} 裡 {a!r} 有 {s.count(a)} 處")
    p.write_text(s.replace(a, b), encoding="utf-8")


def t_tsplit_split_and_verify():
    """[S13] 切檔程式:切完每個頂層單位的原文與語法樹、測試名單與先後都相同;改一個字元、少一支、換先後,驗證都要回 1 並列名。
    裝飾器跟著它的函式、沒有名字的迴圈跟著前一個單位、執行器夾在測試中間也留在入口。界線表對不上時擋下、不寫檔。
    翻紅釘:驗證改成只比名單 → 改斷言那條紅。"""
    sp = _ts_split_mod()
    root, tool = _ts_mini_repo()
    rc, out = tool("split")
    a, c, entry = (root / f for f in (_TS_A, "scripts/lumos_tests/test_002_c.py", "scripts/test_lumos.py"))
    body = a.read_text(encoding="utf-8")
    check("S13 切得開、驗得過", rc == 0 and tool("verify", "--before", "HEAD")[0] == 0, out + tool("verify", "--before", "HEAD")[1])
    check("S13 裝飾器與沒有名字的迴圈跟著走", "@deco\ndef t_b" in body and "R[_k] = 1" in body, body)
    check("S13 執行器、載入行、共用輔助函式留在入口,入口沒有測試",
          all(x in entry.read_text(encoding="utf-8") for x in ("def main", "def mkvault", "# >>> 載入測試分檔")) and "def t_" not in entry.read_text(encoding="utf-8"), "")
    head = body.split(sp.HEADER_END)[0]
    check("S13 檔頭只關掉「名字沒定義」這一種告警(名字在入口,單看分檔一定報),別種照樣報",
          "\n# ruff: noqa: F821\n" in head and head.count("noqa") == 1, head)
    moved = "".join(sp.strip_header(p.read_text(encoding="utf-8")) for p in (a, c))
    check("S13 逐位元組:分檔與入口的每一行加起來就是原本那份", sorted((moved + entry.read_text(encoding="utf-8")).split("\n")) == sorted(_TS_MINI.split("\n")), "")
    for label, name, do in (("改一個字元", "t_a", lambda: _ts_sub(root, _TS_A, "y = 1", "y = 2")),
                            ("少一支測試", "t_d", lambda: _ts_sub(root, "scripts/lumos_tests/test_002_c.py", "\n\ndef t_d():\n    pass\n", "")),
                            ("多一支測試", "t_zz", lambda: c.write_text(c.read_text(encoding="utf-8") + "\n\ndef t_zz():\n    pass\n", encoding="utf-8")),
                            ("只動註解", "t_c", lambda: _ts_sub(root, "scripts/lumos_tests/test_002_c.py", "# ═══ 乙 ═══", "# ═══ 丙 ═══"))):
        keep = {p: p.read_bytes() for p in (a, c)}
        do()
        rc, out = tool("verify", "--before", "HEAD")
        check(f"S13 ★改壞★ {label}:回 1 並列出 {name}", rc == 1 and name in out, out)
        for p, raw in keep.items():
            p.write_bytes(raw)
    keep = a.read_bytes(), c.read_bytes()
    a.write_bytes(keep[1])
    c.write_bytes(keep[0])
    check("S13 ★改壞★ 換了先後:回 1", tool("verify", "--before", "HEAD")[0] == 1, "")
    for label, plan in (("名字找不到", '{"entry": [["", "t_a"]], "parts": [["test_001_a.py", "t_nope"]]}'),
                        ("測試落在入口要留的範圍", '{"entry": [["", "t_c"]], "parts": [["test_001_a.py", "t_c"]]}'),
                        ("檔名排序跟先後不合", '{"entry": [["", "t_a"], ["_k", "t_c"]], "parts": [["test_002_a.py", "t_a"], ["test_001_c.py", "t_c"]]}')):
        root, tool = _ts_mini_repo()
        _ts_put(root, "governance/suite-split-plan.json", plan)
        rc, out = tool("split")
        check(f"S13 界線表{label}:擋下、不寫檔", rc == 2 and not (root / "scripts/lumos_tests").exists() and (root / "scripts/test_lumos.py").read_text(encoding="utf-8") == _TS_MINI, out)


def _ts_old_branch(main_edit=None):
    """拆檔前分出去的分支:改 t_a、刪 t_b、加 t_new、改共用輔助函式 mkvault 與執行器 main;主線拆檔(再做 main_edit)→ 接主線撞在總檔的現場。"""
    root, tool = _ts_mini_repo()
    _ts_git(root, "checkout", "-q", "-b", "old")
    for x, y in (("y = 1", "y = 2"), ("@deco\ndef t_b():\n    pass\n\n\n", ""), ("return 1\n", "return 7\n"), ("return 0\n", "return 5\n"),
                 ("def t_d():\n    pass\n", "def t_d():\n    pass\n\n\ndef t_new():\n    pass\n")):
        _ts_sub(root, "scripts/test_lumos.py", x, y)
    _ts_put(root, "governance/anchor-baseline.json", '{"a": 2}\n')
    _ts_git(root, "commit", "-qam", "分支的修改")
    _ts_git(root, "checkout", "-q", "main")
    if tool("split")[0] != 0:
        raise AssertionError("切檔失敗")
    _ts_put(root, "governance/anchor-baseline.json", '{"a": 3}\n')
    if main_edit:
        main_edit(root)
    _ts_git(root, "add", "-A")
    _ts_git(root, "commit", "-qm", "主線拆檔")
    _ts_git(root, "checkout", "-q", "old")
    if _ts_git(root, "merge", "main", ok=False).returncode == 0:
        raise AssertionError("這個現場應該要撞")
    return root, tool


def t_tsplit_carry_old_branch():
    """[S14] 拆檔前分出去的分支接主線:分支的改、加、刪、入口輔助函式與執行器的修改都搬到對的檔,主線的修改也在。
    ①主線另改別支 ②兩邊改同一支相隔幾行的兩處 → 自動合得起來、列名給人看 ③兩邊改同一行、同時別檔乾淨、新測試收進新檔 → 留衝突、回 1,
    而且 git merge --abort 之後工作目錄乾淨。預期值照計劃的預期值表 S14。
    翻紅釘:寫出的檔不登記進 git → ③放棄合併失敗而紅;入口不當歸屬目標 → mkvault 那條紅。"""
    c = "scripts/lumos_tests/test_002_c.py"
    root, tool = _ts_old_branch(lambda r: _ts_sub(r, c, "v = 1", "v = 9"))
    rc, out = tool("carry")
    a, cc, entry = ((root / f).read_text(encoding="utf-8") for f in (_TS_A, c, "scripts/test_lumos.py"))
    check("S14 ①搬成功:分支版的 t_a、沒有 t_b、有 t_new、主線版的 t_c",
          rc == 0 and "y = 2" in a and "t_b" not in a and "def t_new" in cc and "v = 9" in cc, out + a + cc)
    book = (Path(GRAPHCTL).resolve().parents[1] / "skills/lumos-project-notes/commands/04-自檢與健康.md").read_text(encoding="utf-8")
    check("S14 ①提示與手冊的提交指令都帶上核可寫的治理帳", all("git add governance docs/.ledger" in x for x in (out, book)), out)
    check("S14 ①分支改的共用輔助函式與執行器在入口裡", "return 7" in entry and "return 5" in entry and "<<<<<<<" not in entry, entry)
    check("S14 ①沒有沒解的衝突,清單檔取主線那版", not _ts_git(root, "ls-files", "-u").stdout and '"a": 3' in (root / "governance/anchor-baseline.json").read_text(encoding="utf-8"), out)
    root, tool = _ts_old_branch(lambda r: _ts_sub(r, _TS_A, "x = 1", "x = 9"))
    rc, out = tool("carry")
    a = (root / _TS_A).read_text(encoding="utf-8")
    check("S14 ②兩邊改同一支的不同行:兩處都在、列出那支", rc == 0 and "x = 9" in a and "y = 2" in a and "t_a" in out, out + a)
    root, tool = _ts_old_branch(lambda r: _ts_sub(r, _TS_A, "y = 1", "y = 8"))
    rc, out = tool("carry", "--new-file", "fresh")
    r = _ts_git(root, "merge", "--abort", ok=False)      # 中間不能先跑 git status:它會順手刷新索引,把問題蓋掉
    check("S14 ③搬完立刻放棄合併:離開碼 0、工作目錄乾淨", r.returncode == 0 and not _ts_git(root, "status", "--porcelain").stdout, r.stderr)
    _ts_git(root, "merge", "main", ok=False)
    rc, out = tool("carry", "--new-file", "fresh")
    st = _ts_git(root, "status", "--porcelain").stdout
    check("S14 ③同一行:留衝突標記、回 1、git status 看得到沒解", rc == 1 and "<<<<<<<" in (root / _TS_A).read_text(encoding="utf-8") and _TS_A in _ts_git(root, "ls-files", "-u").stdout, out + st)
    check("S14 ③分支新加的測試收進新的主題分檔", "def t_new" in (root / "scripts/lumos_tests/test_fresh.py").read_text(encoding="utf-8"), st)
    r = _ts_git(root, "merge", "--abort", ok=False)
    check("S14 ③放棄合併:離開碼 0、工作目錄乾淨、新檔不在", r.returncode == 0 and not _ts_git(root, "status", "--porcelain").stdout
          and not (root / "scripts/lumos_tests").exists(), r.stderr + _ts_git(root, "status", "--porcelain").stdout)
    rc, out = tool("carry")
    check("S14 不在合併途中:擋下並講要先 merge", rc == 2 and "git merge" in out, out)


def t_tsplit_carry_check_and_rerun():
    """[S25] 解衝突時選錯邊:carry --check 回 1 並列出只有分支改過的那支。接過之後再跑一次 carry:拒絕、所有檔不變。
    翻紅釘:--check 只比名單 → 整檔選主線版照樣過而紅。"""
    entry = "scripts/test_lumos.py"
    root, tool = _ts_old_branch(lambda r: _ts_sub(r, _TS_A, "y = 1", "y = 8"))
    tool("carry")
    snap = lambda: {p: p.read_bytes() for p in (root / "scripts").rglob("*.py")}   # noqa: E731
    before = snap()
    rc, out = tool("carry")
    check("S25 接過之後再跑 carry:拒絕、檔都沒變", rc == 2 and snap() == before, out)
    whole = (root / entry).read_bytes()
    (root / entry).write_bytes(whole + b"\n<<<<<<< x\n")      # 已經 git add 過,只是檔裡還留著標記:重跑會蓋掉人解到一半的內容
    before = snap()
    rc, out = tool("carry")
    check("S25 git add 過、還留著標記時再跑 carry:拒絕、檔都沒變", rc == 2 and snap() == before, out)
    (root / entry).write_bytes(whole)
    _ts_sub(root, _TS_A, "<<<<<<< 這條分支\n", "")
    text = (root / _TS_A).read_text(encoding="utf-8")
    good = text[:text.index("=======\n")] + text[text.index(">>>>>>> 主線\n") + len(">>>>>>> 主線\n"):]
    (root / _TS_A).write_text(good, encoding="utf-8")
    rc, out = tool("carry", "--check")
    check("S25 衝突選了分支版:過", rc == 0, out)
    _ts_sub(root, entry, "return 7", "return 1")
    rc, out = tool("carry", "--check")
    check("S25 弄丟分支改過的共用輔助函式:回 1 並列名", rc == 1 and "mkvault" in out, out)
    _ts_sub(root, entry, "    return 1\n", "    return 7\n")
    (root / "scripts/lumos_tests/test_002_c.py").write_text(
        _ts_git(root, "show", "MERGE_HEAD:scripts/lumos_tests/test_002_c.py").stdout, encoding="utf-8")
    rc, out = tool("carry", "--check")
    check("S25 整檔選主線版、弄丟分支加的測試:回 1 並列名", rc == 1 and "t_new" in out, out)


def _ts_no_change(root, tool, *a):
    """跑一次 carry → (離開碼, 輸出, 工作目錄與暫存區有沒有跟跑之前一樣)。"""
    snap = lambda: ({p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file() and ".git/" not in p.as_posix()},   # noqa: E731
                    _ts_git(root, "ls-files", "-s").stdout)
    before = snap()
    rc, out = tool(*a)
    return rc, out, snap() == before


def t_tsplit_carry_writes_checked():
    """[S14] 搬之前擋得下來的都擋,而且一個檔都不動:①會落在入口的新測試 ②同名的類別或輔助函式兩邊各加一份 ③中途寫不進去。
    另外:主線的分檔沒有開頭說明時,那個檔照原樣合,不會多出一份。翻紅釘:檔頭不分有沒有標記 → 內容重複而紅;先寫一半再登記 → ③紅。"""
    entry, c = "scripts/test_lumos.py", "scripts/lumos_tests/test_002_c.py"

    def branch_adds(text, main_edit=None):
        root, tool = _ts_old_branch(main_edit)
        _ts_git(root, "merge", "--abort")
        _ts_put(root, entry, (root / entry).read_text(encoding="utf-8").replace("# ═══ 執行器 ═══\n", text + "# ═══ 執行器 ═══\n", 1))
        _ts_git(root, "commit", "-qam", "再加")
        _ts_git(root, "merge", "main", ok=False)
        return root, tool
    # 沒有開頭說明的分檔
    root, tool = _ts_old_branch(lambda r: _ts_put(r, c, _ts_split_mod().strip_header((r / c).read_text(encoding="utf-8"))))
    rc, out = tool("carry")
    text = (root / c).read_text(encoding="utf-8")
    check("S14 主線的分檔沒有開頭說明:內容只有一份", rc == 0 and text.count("def t_c(") == 1 and text.count("def t_new(") == 1, out + text)
    # ① 分支把新測試加在入口要留的那段裡;別檔另外撞到時也一樣要擋
    for what, main_edit, rc_ok in (("別檔都乾淨", None, 0), ("別檔另外撞到", lambda r: _ts_sub(r, _TS_A, "y = 1", "y = 8"), 1),
                                   ("入口自己撞到", lambda r: _ts_sub(r, entry, "return 1\n", "return 3\n"), 1)):
        root, tool = _ts_old_branch(main_edit)
        _ts_git(root, "merge", "--abort")
        _ts_put(root, entry, (root / entry).read_text(encoding="utf-8").replace("def main():\n    return 5\n", "def main():\n    return 5\n\n\ndef t_stray():\n    pass\n", 1))
        _ts_git(root, "commit", "-qam", "加在執行器後面")
        _ts_git(root, "merge", "main", ok=False)
        rc, out, same = _ts_no_change(root, tool, "carry")
        check(f"S14 新測試會落在入口({what}):擋下、指名、叫人加 --new-file,一個檔都不動", rc != 0 and "t_stray" in out and "--new-file" in out and same, out)
        rc, out = tool("carry", "--new-file", "mine")
        check(f"S14 照提示加 --new-file 就搬得過去({what})", rc == rc_ok and "def t_stray" in (root / "scripts/lumos_tests/test_mine.py").read_text(encoding="utf-8"), out)
    side = _ts_split_mod()._branch_side("a\n=======\nb\n<<<<<<< 這條分支\nc\n||||||| 共同起點\nd\n=======\ne\n>>>>>>> 主線\nf\n")
    check("S14 衝突標記之間只留分支那側,平常的一行等號照留", side == "a\n=======\nb\nc\nf\n", side)
    got = _ts_split_mod()._entry_strays({entry: "x = 1\n"}, {entry: '<<<<<<< 這條分支\ns = """\n=======\n"""\n=======\ns = 3\n>>>>>>> 主線\n'})
    check("S14 分支那側也讀不懂:交給人解完之後的 --check,不整個停下", got == [], str(got))
    root, tool = _ts_old_branch()      # 入口的輔助函式裡有一段字串長得像測試:不是測試,不擋
    _ts_git(root, "merge", "--abort")
    _ts_put(root, entry, (root / entry).read_text(encoding="utf-8").replace("    return 7\n", '    s = """\ndef t_fixture():\n"""\n    return 7\n', 1))
    _ts_git(root, "commit", "-qam", "字串")
    _ts_git(root, "merge", "main", ok=False)
    rc, out = tool("carry")
    check("S14 字串裡的假測試不算落在入口", rc == 0 and "def t_fixture" in (root / entry).read_text(encoding="utf-8"), out)
    # ② 兩邊各加一份同名的(分在不同檔,逐檔合都是乾淨的)
    for kind in ("class Zz:\n    pass\n\n\n", "def _zz():\n    return 1\n\n\n"):
        root, tool = branch_adds(kind, lambda r, k=kind: _ts_put(r, c, (r / c).read_text(encoding="utf-8") + "\n\n" + k))
        rc, out, same = _ts_no_change(root, tool, "carry", "--new-file", "dup")
        check(f"S14 同名的 {kind.split(':')[0]} 兩邊各一份:擋下、不動檔", rc != 0 and "zz" in out.lower() and same, out)
    # ③ 寫到一半失敗:資料夾裡有一個同名的資料夾擋著
    root, tool = _ts_old_branch()
    (root / _TS_A).unlink(missing_ok=True)
    (root / _TS_A / "x").mkdir(parents=True)
    rc, out, same = _ts_no_change(root, tool, "carry")
    check("S14 寫不進去:離開碼 2,已經寫的還原、暫存區沒變", rc == 2 and same, out)
    # ④ 都登記好了、只差刷新時被中斷:工作目錄跟暫存區要是同一版,放棄合併退得回去
    root, _tool = _ts_old_branch()
    sp = _ts_split_mod()
    real = sp._git

    def stop(r, *a, **k):
        if "--refresh" in a:
            raise KeyboardInterrupt
        return real(r, *a, **k)
    import contextlib
    import io
    import unittest.mock as _mock
    said = io.StringIO()
    with _mock.patch.object(sp, "_git", stop), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(said):
        try:
            sp.cmd_carry(root, None)
        except KeyboardInterrupt:
            pass
    check("S14 登記完、刷新前被中斷:講明要先 git status 再放棄合併(這時直接放棄會被 git 拒絕)", "git status" in said.getvalue()
          and _ts_git(root, "merge", "--abort", ok=False).returncode != 0, said.getvalue())
    left = _ts_git(root, "status", "--porcelain").stdout
    r = _ts_git(root, "merge", "--abort", ok=False)
    check("S14 照它講的做:工作目錄跟暫存區是同一版,放棄合併退得回去", not [x for x in left.splitlines() if x[1] != " "] and r.returncode == 0, left + r.stderr)


def t_tsplit_carry_leftover_markers():
    """[S25] 衝突標記落在三引號字串裡時語法照樣讀得懂:--check 要自己找標記,不能當成解完。標籤不限這支工具印的那種。
    翻紅釘:拿掉找標記那條 → 紅。"""
    root, tool = _ts_old_branch(lambda r: _ts_sub(r, _TS_A, "x = 1", "x = 9"))
    check("S25 前置:搬得成", tool("carry")[0] == 0, "")
    p = root / _TS_A
    good = p.read_text(encoding="utf-8")
    for mark in ("<<<<<<< 這條分支", ">>>>>>> 主線", "<<<<<<< ours", ">>>>>>> theirs", "||||||| 共同起點"):
        p.write_text(good.replace("    y = 2\n", f'    y = 2\n    s = """\n{mark}\n"""\n'), encoding="utf-8")
        rc, out = tool("carry", "--check")
        check(f"S25 字串裡留著 {mark}:回 1 並指名檔", rc == 1 and "test_001_a.py" in out and "衝突標記" in out, out)
    p.write_text(good, encoding="utf-8")
    check("S25 對照:拿掉就過", tool("carry", "--check")[0] == 0, tool("carry", "--check")[1])
    import shutil as _sh
    box = Path(tempfile.mkdtemp(prefix="gctl-tsbox-"))
    _sh.copy(Path(GRAPHCTL).resolve().parent / "suite_split.py", box / "suite_split.py")
    (box / "lumos").write_text("<<<<<<< HEAD\nx = 1\n", encoding="utf-8")      # 主程式自己也撞到、還沒解
    r = subprocess.run([sys.executable, str(box / "suite_split.py"), "--root", str(root), "carry", "--check"], capture_output=True, text=True)
    check("S25 主程式還沒解完衝突:回 2 並指名主程式,不噴錯誤堆疊", r.returncode == 2 and "scripts/lumos" in r.stderr and "Traceback" not in r.stderr, r.stdout + r.stderr)


def t_tsplit_big_file_in_pieces():
    """[S13] 大檔分段解析:一次解析的行數有上限(耗時隨長度平方成長),接回來仍跟原文一樣。切點落在三引號字串裡時往後延。
    翻紅釘:改成整份一次解析 → 行數上限那條紅。"""
    sp = _ts_split_mod()
    text = "".join(f"def f{i}():\n    return {i}\n\n\n" for i in range(1500)) + 's = """\n' + "def g():\n" * 2500 + '"""\n' + "def t_end():\n    pass\n"
    sizes, real = [], sp.ast.parse

    def spy(src, *a, **k):
        sizes.append(src.count("\n"))
        return real(src, *a, **k)
    from unittest import mock as _mock
    with _mock.patch.object(sp.ast, "parse", spy):
        us = sp.units(text[:text.index('s = """')])
    check("S13 6,000 行分成三段以上解析,每段不超過 2,100 行", len(sizes) >= 3 and max(sizes) <= 2100, str(sizes))
    check("S13 分段讀得到每一支", [u.keys[0] for u in us if u.keys] == [f"f{i}" for i in range(1500)], str(len(us)))
    n = len(sizes)
    with _mock.patch.object(sp.ast, "parse", spy):
        sp.units(text[:text.index('s = """')])
    check("S13 同一份內容不解析第二次(接舊分支時整套會用到好幾次)", len(sizes) == n, str(len(sizes)))
    us = sp.units(text)
    check("S13 切點落在長字串裡:接得回原文,後面的測試還在", "".join(u.text for u in us) == text and us[-1].keys == ["t_end"], str(us[-1].keys))


def t_tsplit_bundle_compiles():
    """[S6] 分檔塞回入口之後的單檔包要編譯得過:逐檔載入時合法、塞到檔中間就不合法的寫法(檔頭的 BOM、from __future__)只有這樣看得到。
    翻紅釘:拿掉真 repo 那條編譯 → 分檔加一行 from __future__ 照樣綠,消費專案的測試檔卻壞掉。"""
    m = _load_lumos_inproc()

    def broken(root):
        """單檔包照各分檔的位置切開、每段前面墊一行再編:每段在檔中間都合法,接起來就合法。整份一次編的時間隨長度平方成長,本機要一百多秒。"""
        raw = [b if b.endswith(b"\n") else b + b"\n" for b in (p.read_bytes() for p in sorted((root / "scripts/lumos_tests").glob("test_*.py")))]
        head, sep, tail = m._suite_bundle(root).partition(b"".join(raw))
        if not sep:
            return "單檔包裡找不到照順序接起來的分檔"
        try:
            for i, seg in enumerate([head, *raw, tail]):
                compile(b"pass\n" * (i > 0) + seg, "bundle", "exec", dont_inherit=True)
            return ""
        except SyntaxError as e:
            return str(e)
    for label, raw, bad in (("一般分檔", b"def t_x():\n    pass\n", False), ("檔頭有 BOM", b"\xef\xbb\xbfdef t_x():\n    pass\n", True),
                            ("空的分檔", b"", False), ("只有一行、入口裡也有的字", b"X = 1\n", False),
                            ("有 from __future__", b"from __future__ import annotations\n\n\ndef t_x():\n    pass\n", True)):
        root, _tool = _ts_mini_repo()
        (root / "scripts/lumos_tests").mkdir()
        (root / _TS_A).write_bytes(raw)
        check(f"S6 {label}:{'編譯不過' if bad else '編譯得過'}", bool(broken(root)) is bad, broken(root))
    if any(_SUITE_DIR.glob("test_*.py")):      # 沒有分檔時單檔包就是正在跑的這個檔,已經編譯過
        check("S6 這個 repo 的單檔包編譯得過", not broken(Path(GRAPHCTL).resolve().parents[1]), broken(Path(GRAPHCTL).resolve().parents[1]))


def t_tsplit_replay_reads_names():
    """[S20] 重演腳本判「名字在哪個分檔」用語法樹:字串裡長得像函式定義的行不算。git 失敗要停下講原因,不能印出一排 0。
    翻紅釘:改回逐行比對 → 第一條紅。"""
    _need_src("governance/eval/merge_replay.py")
    import importlib.util
    spec = importlib.util.spec_from_file_location("_merge_replay_t", Path(GRAPHCTL).resolve().parents[1] / "governance/eval/merge_replay.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    root, _tool = _ts_mini_repo()
    _ts_put(root, _TS_A, 's = """\ndef t_b():\n"""\n')
    _ts_put(root, _TS_B, "def t_b():\n    pass\n")
    _ts_git(root, "add", "-A")
    _ts_git(root, "commit", "-qm", "分檔")
    mod.ROOT = root
    got = mod.owners("HEAD")
    check("S20 拆過之後入口自己的名字算入口的", got.get("main") == "scripts/test_lumos.py" and got.get("mkvault") == "scripts/test_lumos.py", str(got))
    check("S20 字串裡的假定義不算,名字歸真的那個分檔", got.get("t_b") == _TS_B, str(got))
    r = subprocess.run([sys.executable, str(Path(GRAPHCTL).resolve().parents[1] / "governance/eval/merge_replay.py"), "--tip", "沒有這個版本"], capture_output=True, text=True)
    check("S20 git 失敗:離開碼非 0、不印數字", r.returncode != 0 and "還會撞" not in r.stdout and "沒有這個版本" in r.stderr, r.stdout + r.stderr[-400:])


def t_tsplit_growth_reminders():
    """[S15] 編號分檔多了測試、分檔超過 5,000 行:核可時提醒。硬上限:分檔不得超過 8,000 行;有分檔時入口不得有測試。
    跟主線的分岔點比,所以先提交再核可也提醒得到。翻紅釘:改成跟頂端比 → 已提交那條紅。"""
    import re as _re
    root, _v, go = _ts_repo()
    _ts_git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    _ts_git(root, "checkout", "-q", "-b", "feat")
    a = root / _TS_A
    a.write_text(a.read_text(encoding="utf-8") + "\n\ndef t_a3():\n    pass\n", encoding="utf-8")
    _ts_git(root, "commit", "-qam", "先提交")
    r = go("approve", "--note", "x")
    check("S15 編號分檔多一支(先提交了也算):提醒開主題分檔", "t_a3" in r.stdout and "test_<主題>.py" in r.stdout, r.stdout)
    _ts_put(root, "scripts/lumos_tests/test_big.py", "def t_big():\n    pass\n" + "#\n" * 5000)
    r = go("approve", "--note", "x")
    check("S15 新的主題分檔不提醒搬,但超過 5,000 行提醒拆", "超過 5000 行" in r.stdout and "test_big.py 多了" not in r.stdout, r.stdout)
    parts = sorted(_SUITE_DIR.glob("test_*.py"))
    big = [f"{p.name}({n} 行)" for p in parts if (n := p.read_bytes().count(b"\n")) > 8000]
    check("S15 沒有分檔超過 8,000 行", not big, "、".join(big))
    if parts:
        stray = _re.findall(r"(?m)^def (t_\w+)", Path(__file__).resolve().read_text(encoding="utf-8"))
        check("S15 有分檔時入口不放測試", not stray, "、".join(stray[:5]))


def t_tsplit_keys_suite_part_changed():
    """[S16] 推送只改到一個分檔:挑得到改到的那支測試,也挑得到讀整套原文的守衛。
    翻紅釘:分檔的檔名不算測試總檔 → 守衛那條紅。"""
    m = _load_lumos_inproc()
    root, _v, _go = _ts_repo()
    _ts_sub(root, _TS_B, "2 == 2", "2 == 3")
    _ts_git(root, "commit", "-qam", "改 b")
    keys = m._affected_keys_for(root, "HEAD~1..HEAD", m._test_suite_for_range(root, "HEAD~1..HEAD"))[0]
    check("S16 關鍵字有改到的測試與那個分檔的檔名", {"t_only_in_b", "test_002_b"} <= set(keys), str(keys))
    _box, go = _ts_box({"test_002_b.py": "def t_only_in_b():\n    pass\n\n\ndef t_zz_reader():\n    src = _suite_text()\n    check('x', src, '')\n\n\n"
                                         "def t_zz_other():\n    pass\n"})
    r = go("--suite", "keys", "--keys", ",".join(keys), "--list")
    got = [x for x in r.stdout.splitlines() if x.startswith("t_")]
    check("S16 挑到改到的測試與讀整套原文的守衛,不相干的不挑", got == ["t_only_in_b", "t_zz_reader"], r.stdout + r.stderr)


def t_tsplit_keys_suite_part_guards():
    """[S16] 逐一讀分檔的守衛(沒定義的名稱、最外層撞名、單檔包編得過、讀舊版本走同一個入口)只有整套一起看才會紅:
    不管改到哪一個分檔,推送前都要挑到,不能等線上檢查。
    翻紅釘:拿掉「列出分檔資料夾」那個認法 → 兩條都紅。"""
    _need_src("scripts/lumos_tests")
    want = {t_tsplit_no_undefined_names, t_tsplit_module_names_once, t_tsplit_bundle_compiles, t_old_versions_read_through_one_door}
    parts = sorted(p.stem for p in _SUITE_DIR.glob("test_*.py"))
    miss = [k for k in parts if set(_keys_suite_select([*want, t_tsplit_docs], [k])[0]) - {t_tsplit_docs} != want]
    check(f"S16 {len(parts)} 個分檔,改到任何一個都挑到這四支", len(parts) > 100 and not miss, "、".join(miss[:5]))
    tests = [v for k, v in sorted(globals().items()) if k.startswith("t_")]
    got, info = _keys_suite_select(tests, ["test_142_secgap_diff", "lumos", "run"], table=_load_durations_table()[0])
    check("S16 跟整套測試一起挑、還有時間上限時也挑到", want <= set(got) and info["skipped"], str(sorted(t.__name__ for t in want - set(got))))
    own = [t.__name__ for t in tests if t not in want][:30]      # 改到的測試自己就超過上限(每支當 100 秒):守衛不准被擠掉
    got, info = _keys_suite_select(tests, ["test_142_secgap_diff", *own], table={**_load_durations_table()[0], **dict.fromkeys(own, 100.0)})
    check("S16 一次改很多測試、光它們就超過時間上限:守衛照樣挑到", want <= set(got) and set(own) & set(info["skipped"]),
          str(sorted(t.__name__ for t in want - set(got))))


def _ts_entry_path_conditions(vault):
    """圖譜裡帶著測試總檔路徑的回頭條件(測試會搬家,只寫測試名就好)→ 筆記清單。"""
    return sorted({p.relative_to(vault).as_posix() for p in Path(vault).rglob("*.md")
                   if "[when-test:scripts/test_lumos.py::" in p.read_text(encoding="utf-8", errors="replace")
                   or "[retire:when-test:scripts/test_lumos.py::" in p.read_text(encoding="utf-8", errors="replace")})


def t_tsplit_no_entry_path_conditions():
    """[S17] 圖譜的回頭條件不准寫「測試總檔路徑加測試名」:測試搬到分檔後,那個條件只看那一支檔,會誤判成測試不見了。"""
    _need_src("docs/lumos-toolchain-knowledge")
    bad = _ts_entry_path_conditions(Path(GRAPHCTL).resolve().parents[1] / "docs" / "lumos-toolchain-knowledge")
    check("S17 沒有筆記的回頭條件帶著測試總檔路徑(只寫測試名)", not bad, "、".join(bad))
    d = Path(tempfile.mkdtemp(prefix="gctl-tscond-"))
    _ts_put(d, "Issues/x.md", "REVISIT:[when-test:scripts/test_lumos.py::t_x][by:2027-01-01] 看\n")
    check("S17 ★改壞★ 抓得到並指名那篇", _ts_entry_path_conditions(d) == ["Issues/x.md"], "")


def _ts_undefined_names(texts, alive):
    """{檔名: 原文} 裡用到、卻沒有哪個檔在最外層定義的全域名稱 → 一行一個「哪個檔的哪支函式用到什麼」。
    alive 是載入後真的存在的名字:兩邊都有才算有定義(最外層刪掉的、別支測試跑的時候才塞進來的都不算)。
    ★看原文、不看載入後的函式★:裝飾過的函式外面包著標準函式庫的程式,看函式會把那一層用的名字算成這裡沒定義,真正的本體反而看不到。
    名稱範圍表自己看不出來的兩種(3.14 把串列推導式併進外層):最外層的推導式裡用海象綁的名字會被報,另外指定一次就好;
    函式裡的類別本體用串列推導式讀同一個類別的屬性,跑起來會找不到、這裡不會報。
    有檔解析不了就只講那幾個檔:少了它們的名字,其他檔會報一大串假的。"""
    import builtins
    import symtable
    tables, broken = {}, []
    for f, text in texts.items():
        try:
            tables[f] = symtable.symtable(text, f, "exec")
        except (SyntaxError, ValueError, RecursionError) as e:
            broken.append(f"{f} 解析不了,沒辦法查:{e}")
    if broken:
        return broken
    top = {y.get_name() for t in tables.values() for y in t.get_symbols() if y.is_assigned() or y.is_imported()}
    known, bad = ((top | {"__file__"}) & set(alive)) | set(dir(builtins)), []
    for f, t in tables.items():
        todo = [(x.get_name(), x, set()) for x in t.get_children()]
        while todo:
            where, x, cls = todo.pop()      # cls:這一層看得到的類別名字(類別本體自己,以及 3.14 起註記、型別參數自成的那一層;方法看不到)
            kind = str(x.get_type())
            if kind == "class":
                cls = {y.get_name() for y in x.get_symbols() if y.is_assigned() or y.is_imported()} | {"__module__", "__qualname__", "__firstlineno__", "__conditional_annotations__"}
            elif kind == "function":
                cls = set()
            todo += [(f"{where}.{y.get_name()}", y, cls) for y in x.get_children()]
            bad += [f"{f} 的 {where} 用到沒定義的 {y.get_name()}" for y in x.get_symbols()
                    if y.is_global() and y.get_name() not in known and y.get_name() not in cls]
    return sorted(bad)


# 正確寫法:一個都不准報。前兩題是合併請求 452、453 第一次線上檢查誤判的寫法。
_TS_NAMES_OK = {
    "452 的寫法:contextmanager 裝飾、帶參數": "import contextlib as _c\n\n\n@_c.contextmanager\ndef _wtc_tmp(*stale):\n    try:\n        yield stale\n    finally:\n        pass\n",
    "453 的寫法:contextmanager 裡用本檔的類別": "import contextlib as _c\n\n\nclass _Box:\n    def close(self):\n        pass\n\n\n@_c.contextmanager\ndef _ql_box(main=None):\n    b = _Box()\n    try:\n        yield b\n    finally:\n        b.close()\n",
    "內建函式與 __name__、__file__": "def f():\n    return len('a'), __name__, __file__\n",
    "函式裡指定最外層的變數": "_z = 0\n\n\ndef f():\n    global _z\n    _z += 1\n",
    "類別本體用自己的名字": "class A:\n    x = 1\n    y = x\n    n = __module__, __qualname__, __firstlineno__\n",
    "property 與 setter": "class A:\n    @property\n    def x(self):\n        return 1\n\n    @x.setter\n    def x(self, v):\n        pass\n",
    "super 與 __class__": "class A:\n    def f(self):\n        return super().f(), __class__\n",
    "外層函式的變數": "def f():\n    x = 1\n\n    def g():\n        nonlocal x\n        x = 2\n    g()\n",
    "推導式、海象、except as": "def f():\n    try:\n        return [i for i in range(3) if (n := i)], n\n    except OSError as e:\n        print(e)\n",
    "match 綁的名字": "def f(v):\n    match v:\n        case {'a': q, **r}:\n            return q, r\n        case [w, *z]:\n            return w, z\n",
    "類別裡的註記用同一個類別的名字": "class A:\n    class Inner:\n        pass\n    y = int\n    x: y = 1\n\n    def make(self) -> Inner:\n        return self.Inner()\n",
    "類別本體的 if 裡有註記": "class A:\n    if True:\n        x: int = 1\n",
    "型別參數": "def f[T](a: T) -> T:\n    return a\n",
    "函式裡 import 與屬性": "def f():\n    import os.path\n    return os.path.nothing_here\n",
}
# 真的用到沒定義的 _nope:每一題都要報。前三題是只看載入後的函式會漏掉的。
_TS_NAMES_BAD = {
    "裝飾過的函式本體(contextmanager)": "import contextlib\n\n\n@contextlib.contextmanager\ndef f():\n    yield _nope\n",
    "類別的方法": "class A:\n    def f(self):\n        return _nope\n",
    "字典裡的 lambda": "h = {'a': lambda: _nope}\n",
    "裝飾過的函式本體(自己寫的裝飾器)": "import functools\n\n\ndef d(f):\n    @functools.wraps(f)\n    def w(*a):\n        return f(*a)\n    return w\n\n\n@d\ndef g():\n    return _nope\n",
    "一般函式的推導式裡": "def f():\n    return [_nope for _ in range(3)]\n",
    "函式裡的類別本體": "def f():\n    class A:\n        x = _nope\n",
    "預設參數、裝飾器": "def f():\n    @_nope\n    def g():\n        pass\n",
    "類別的方法直接用類別裡的名字": "class A:\n    _nope = 1\n\n    def f(self):\n        return _nope\n",
    "類別裡的註記": "class A:\n    def f(self) -> _nope:\n        pass\n",
    "f 字串": "def f():\n    return f'{_nope!r}'\n",
    "只有別的函式裡刪過": "def f():\n    global _nope\n    del _nope\n\n\ndef g():\n    return _nope\n",
    "只有別的函式裡才指定": "def f():\n    global _nope\n    _nope = 1\n\n\ndef g():\n    return _nope\n",
    "最外層用完就刪掉": "_nope = 1\ndel _nope\n\n\ndef f():\n    return _nope\n",
}


def t_tsplit_no_undefined_names():
    """[S18] 名字分散在各分檔,逐檔看不出有沒有定義;載入完之後對整套原文查一次。
    翻紅釘:改回看載入後的函式 → 452、453 兩題誤報,類別的方法、字典裡的 lambda 等題漏報;解析失敗吞掉 → 「解析不了」那幾條紅。"""
    def ask(text):
        ns = {"__name__": "zz", "__file__": "zz.py"}
        exec(compile(text, "zz.py", "exec", dont_inherit=True), ns)      # 真的載入一次:考題自己要是能跑的寫法
        return _ts_undefined_names({"zz.py": text}, ns)
    for label, text in _TS_NAMES_OK.items():
        check(f"S18 正確寫法不誤報:{label}", ask(text) == [], str(ask(text)))
    for label, text in _TS_NAMES_BAD.items():
        got = ask(text)
        check(f"S18 ★改壞★ 沒定義的 _nope 抓得到:{label}", got and all("zz.py 的 " in x and "_nope" in x for x in got), str(got))
    got = _ts_undefined_names({"a.py": "def f():\n    return B\n", "b.py": "B = 1\n"}, {"f", "B"})
    check("S18 定義在別的分檔也算有定義", got == [], str(got))
    got = _ts_undefined_names({"a.py": "def f():\n    return X\n"}, {"f", "X"})
    check("S18 載入後有這個名字、但沒有哪個檔在最外層定義(別支測試塞進來的):照報", got == ["a.py 的 f 用到沒定義的 X"], str(got))
    for label, text in (("語法壞掉", "def ("), ("有空位元組", "a\0b"), ("不是 UTF-8", b"x = '\xff'\n")):
        got = _ts_undefined_names({"ok.py": "def f():\n    return X\n", "test_broken.py": text}, {"X"})
        check(f"S18 {label}:紅,而且只點名那個檔", len(got) == 1 and "test_broken.py 解析不了" in got[0], str(got))
    parts = sorted(_SUITE_DIR.glob("test_*.py"))
    if parts:      # 沒有分檔的是消費專案裝的單檔包:由這裡的分檔組成、已經查過,整份解析一次要四十幾秒
        bad = _ts_undefined_names({"test_lumos.py": _ts_entry(), **{p.name: p.read_bytes() for p in parts}}, globals())
        check("S18 整套測試沒有用到沒定義的名稱", not bad, f"共 {len(bad)} 處:" + ";".join(bad[:10]))


def _ts_module_names(text):
    """最外層會賦值的變數名(語法樹判,字串裡的行不算):含型別註記、累加、if/try/with 裡面的;不含迴圈變數、推導式與函式類別裡面的。"""
    import ast as _ast
    out, todo = set(), [_ast.parse(text)]
    while todo:
        n = todo.pop()
        if isinstance(n, (_ast.FunctionDef, _ast.AsyncFunctionDef, _ast.ClassDef, _ast.Lambda, _ast.ListComp, _ast.SetComp, _ast.DictComp, _ast.GeneratorExp)):
            continue
        if isinstance(n, _ast.Name) and isinstance(n.ctx, _ast.Store):
            out.add(n.id)
        todo += [*n.body, *n.orelse] if isinstance(n, (_ast.For, _ast.AsyncFor)) else _ast.iter_child_nodes(n)
    return out


def _ts_names_twice(texts):
    """{檔名: 原文} → 在兩個檔各賦值一次的變數。"""
    seen, bad = {}, []
    for f, text in texts.items():
        for n in _ts_module_names(text):
            if seen.setdefault(n, f) != f:
                bad.append(f"{n}:{seen[n]} 與 {f}")
    return sorted(bad)


def t_tsplit_module_names_once():
    """變數跨檔重複賦值就紅(範圍 1):後面的檔會安靜蓋掉前面的。同一個檔裡重複、最外層迴圈的變數、匯入同一個模組不算。
    翻紅釘:改回逐行看文字 → 字串裡的行誤報、型別註記與縮排賦值漏掉,兩邊都紅。"""
    for label, a, b, want in (("普通賦值", "X = 1\n", "X = 2\n", 1), ("型別註記", "X: int = 1\n", "X = 2\n", 1), ("縮排在 if 裡", "if 1:\n    X = 1\n", "X = 2\n", 1),
                              ("拆開賦值與累加", "X, Y = 1, 2\n", "Y += 1\n", 1), ("迴圈裡面的賦值", "for i in ():\n    X = 1\n", "X = 2\n", 1),
                              ("字串裡的行", 'S = """\nX = 1\n"""\n', "X = 2\n", 0), ("迴圈變數", "for X in ():\n    pass\n", "X = 2\n", 0),
                              ("推導式", "A = [X for X in ()]\n", "X = 2\n", 0), ("函式裡面", "def f():\n    X = 1\n", "X = 2\n", 0),
                              ("匯入同一個模組", "import os\n", "import os\n", 0), ("同一檔重複", "X = 1\nX = 2\n", "Y = 1\n", 0)):
        got = _ts_names_twice({"a": a, "b": b})
        check(f"範圍 1 {label}:{'抓到' if want else '不誤報'}", len(got) == want, str(got))
    parts = sorted(_SUITE_DIR.glob("test_*.py"))
    bad = _ts_names_twice({p.name: p.read_bytes().decode("utf-8") for p in [*parts, Path(__file__).resolve()]}) if parts else []      # 沒拆時只有一個檔,不會跨檔
    check("沒有變數在兩個檔各賦值一次", not bad, "、".join(bad[:10]))


def t_tsplit_docs():
    """[S21] 手冊找得到:新測試放哪、一檔一份簽章怎麼用、拆檔前的舊分支怎麼接、掃品質要帶分檔資料夾。"""
    _need_src("skills/lumos-project-notes/commands/03-寫回圖譜.md")
    root = Path(GRAPHCTL).resolve().parents[1] / "skills" / "lumos-project-notes" / "commands"
    w, h = ((root / f).read_text(encoding="utf-8") for f in ("03-寫回圖譜.md", "04-自檢與健康.md"))
    for what, text, needles in (("新測試放哪", w, ("scripts/lumos_tests/test_<主題>.py", "資料夾還不在")),
                                ("掃品質帶分檔", w, ("test-quality scan scripts/test_lumos.py scripts/lumos_tests",)),
                                ("一檔一份簽章", h, ("governance/anchors/", "anchor approve")),
                                ("舊分支怎麼接", h, ("suite_split.py carry", "carry --check", "git merge --abort"))):
        check(f"S21 手冊寫了{what}", all(n in text for n in needles), str([n for n in needles if n not in text]))
