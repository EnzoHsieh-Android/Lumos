# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_secret_scan_guard:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
"""Lumos 自己打開秘密掃描(Projects/Lumos自己打開秘密掃描_計劃;家 Systems/secret-scan)。

假工具、測試專案與推送參數的寫法沿用 test_123_secret_scan(_ss_*)。假金鑰一律執行當下才組出來,不寫進檔案。
S29(改壞一項就要紅)是這支檔的核心:_ssg_contract 把「沒掃就擋、放行面夠窄」寫成一組行為,健康的主程式要全過,拆掉任何一項接線都要不過。"""

_SSG_PREFIXES = ("CANARY", "SPEC", "ESC", "EXP", "FR", "DACK", "FCHK", "CHOICE")      # 計劃〈範圍〉1 登記的八個


def _ssg_mod():
    """規則與探針的模組(每次重新載入一份,改它不會影響別的測試)。"""
    import importlib.util as _iu
    _need_src("scripts/leak_scan_guard.py")
    spec = _iu.spec_from_file_location("_ssg_mod", Path(GRAPHCTL).parent / "leak_scan_guard.py")
    mod = _iu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ssg_own(m):
    """給主程式模組 m 一份自己的規則與探針模組(平常是整個程序共用一份:一支測試改了,後面每一支都會用到改過的)→ 那一份。"""
    sys.modules.pop("leak_scan_guard", None)
    g = m._ss_guard()
    sys.modules.pop("leak_scan_guard", None)
    m._ss_guard = lambda: g
    return g


def _ssg_batches(g, rules_for=None, found=None):
    """開一個真的一次性倉庫、放一個批次物件進去 → Batches。rules_for(路徑, 內容文字) → 假工具在那支檔上報的規則;None 用真 gitleaks。
    found 沒給時丟掉命中。它借用的原倉庫是空的。"""
    import json as _j
    import os as _os
    import subprocess as sp
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ssg-box-"))
    (tmp / "home").mkdir()
    g.make_box(str(tmp / "box"), [], str(tmp / "none"), False)
    add, drop = g.box_env(str(tmp / "box"), str(tmp / "home"), _os.environ)
    env = {k: v for k, v in {**_os.environ, **add}.items() if k not in drop}

    def git(args, data=b""):
        if isinstance(data, str):
            data = Path(data).read_bytes()
        got = sp.run(["git", *args], input=data, capture_output=True, env=env, cwd=str(tmp))
        return got.returncode, got.stdout

    def scan(commits):
        if rules_for is None:
            (tmp / "rules.toml").write_text(g.rules_text(), encoding="utf-8")
            sp.run([_ss_real(), "git", "--no-banner", "-c", str(tmp / "rules.toml"), "--log-opts", "--no-walk=unsorted " + " ".join(commits), "--report-format", "json",
                    "--report-path", str(tmp / "r.json"), str(tmp / "home")], capture_output=True, env=env, cwd=str(tmp / "home"))
            return [{"commit": h["Commit"], "file": h["File"], "rule": h["RuleID"]} for h in _j.loads((tmp / "r.json").read_text(encoding="utf-8"))]
        out = []
        for row in git(["ls-tree", "-r", "-z", commits[0]])[1].split(b"\0")[:-1]:
            meta, path = row.split(b"\t", 1)
            rel, text = _os.fsdecode(path), git(["cat-file", "blob", meta.split()[2].decode()])[1].decode("utf-8", "replace")
            out += [{"commit": commits[0], "file": rel, "rule": x} for x in rules_for(rel, text)]
        return out
    return g.Batches(git, str(tmp), lambda: False, scan, found or (lambda *_a: None))


def _ssg_good_tool(rel, text):
    """假工具:假權杖都報、多一個字的編號都報、正常編號不報。"""
    return ["github-pat"] if "gh" + "p_" in text else ["generic-api-key"] if rel.startswith("z/near") else []


def _ssg_hex(n):
    import secrets
    return "".join(secrets.choice("0123456789abcdef") for _ in range(n))


def _ssg_real_lines(text, rules, rel="a.jsonl"):
    """真 gitleaks 用資料夾模式掃一支檔 → 被報的 {(行號, 規則)}。rules:規則檔內容;None 是工具內建規則。"""
    import json as _j
    import subprocess as sp
    d = Path(tempfile.mkdtemp(prefix="gctl-ssg-real-"))
    p = d / "src" / rel
    p.parent.mkdir(parents=True)
    p.write_text(text, encoding="utf-8")
    cfg = []
    if rules is not None:
        (d / "rules.toml").write_text(rules, encoding="utf-8")
        cfg = ["-c", str(d / "rules.toml")]
    r = sp.run([_ss_real(), "dir", "--no-banner", "--redact", "--exit-code", "7", *cfg, "--report-format", "json", "--report-path", str(d / "r.json"), "src"],
               cwd=str(d), capture_output=True, text=True, env=_ss_env(real=True))
    assert r.returncode in (0, 7), r.stderr
    return {(h["StartLine"], h["RuleID"]) for h in _j.loads((d / "r.json").read_text(encoding="utf-8") or "[]")}


def _ssg_row(field, value, extra=""):
    return '{"ts": "2026-12-26T10:00:00+08:00", "' + field + '": "' + value + '"' + extra + "}\n"


def t_secret_scan_own_ids_quiet():
    """[S1] token 欄位放八種登記過的前綴、各 40 個「前綴加 8 個小寫十六進位字」→ 帶窄規則 0 筆;同一份不帶規則時工具報得出一部分(不然是空測)。
    應抓到的錯:窄規則沒生效、漏掉某個前綴。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    text = "".join(_ssg_row("token", f"{p}-{_ssg_hex(8)}") for p in _SSG_PREFIXES for _ in range(40))
    bare = _ssg_real_lines(text, None)
    check("★前置★ S1 不帶窄規則時工具會把其中一部分報成金鑰", len(bare) > 20, str(len(bare)))
    got = _ssg_real_lines(text, _ssg_mod().rules_text())
    check("S1 帶窄規則 → 0 筆", got == set(), str(sorted(got)[:5]))


def t_secret_scan_id_disguise_caught():
    """[S2] 真金鑰裝成編號:位數不同、大寫、前後多字、沒登記的前綴、欄位名不同 → 帶窄規則報的跟不帶時一模一樣;同一行先正常編號、後面一把假權杖 → 照報那一把。
    每種 8 個前綴各 12 個值,拿工具自己不帶規則的結果當標準答案。工具對隨機值只報一部分(沒有前綴的約 3%、大寫的約 10%),
    所以這兩種多抽:只抽 96 個時約 28 次有一次整種都沒被報,前置會假紅(2026-12-28 碰到)。應抓到的錯:窄規則放寬到編號以外的任何寫法。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    rules, n, more = _ssg_mod().rules_text(), 12, {"沒有前綴": 100, "大寫": 30}
    shapes = {
        "9 個字": lambda p: ("token", f"{p}-{_ssg_hex(9)}"), "7 個字": lambda p: ("token", f"{p}-{_ssg_hex(7)}"),
        "32 個字": lambda p: ("token", f"{p}-{_ssg_hex(32)}"), "大寫": lambda p: ("token", f"{p}-{_ssg_hex(8).upper()}"),
        "前面多字": lambda p: ("token", f"x{p}-{_ssg_hex(8)}"), "後面多一段": lambda p: ("token", f"{p}-{_ssg_hex(8)}-{_ssg_hex(8)}"),
        "沒登記的前綴": lambda p: ("token", f"Q{p[1:]}Z-{_ssg_hex(8)}"), "小寫前綴": lambda p: ("token", f"{p.lower()}-{_ssg_hex(8)}"),
        "沒有前綴": lambda p: ("token", _ssg_hex(16)), "欄位名 api_key": lambda p: ("api_key", f"{p}-{_ssg_hex(8)}"),
        "欄位名 access_token": lambda p: ("access_token", f"{p}-{_ssg_hex(8)}"),
    }
    keys, text = [], ""
    for what, make in shapes.items():
        for p in _SSG_PREFIXES:
            for _ in range(more.get(what, n)):
                f, v = make(p)
                if what == "大寫" and v == v.lower().replace(p.lower(), p):      # 剛好全是數字:那就是正常編號
                    continue
                keys.append(what)
                text += _ssg_row(f, v)
    bare, got = _ssg_real_lines(text, None), _ssg_real_lines(text, rules)
    for what in shapes:
        lines = {i + 1 for i, k in enumerate(keys) if k == what}
        a, b = {x for x in bare if x[0] in lines}, {x for x in got if x[0] in lines}
        check(f"★前置★ S2 {what}:不帶窄規則時工具報得出來", len(a) > 0, str(len(a)))
        check(f"S2 {what}:帶窄規則一筆都沒少", a == b, f"少了 {sorted(a - b)[:4]}")
    line = _ssg_row("token", f"CANARY-{_ssg_hex(8)}", f', "note": "{_ss_tok()}"')
    check("S2 同一行先正常編號、後面一把假的 GitHub 權杖 → 報那一把", _ssg_real_lines(line, rules) == {(1, "github-pat")}, "")


def t_secret_scan_no_folder_exemption():
    """[S3] 審查證據資料夾裡一支檔,一行正常編號、一行假的 GitHub 權杖 → 推送前擋、只報那一把。應抓到的錯:整個資料夾略過。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    root = _ss_repo("block")
    rel = "governance/review-reports/code-x/r1-a.md"
    _ss_commit(root, {rel: _ssg_row("token", "CANARY-" + "53d9c263") + f'k = "{_ss_tok()}"\n'}, "evidence")
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    hl = _ss_hit_lines(out)
    check("S3 離開碼 1、剛好 1 筆、在第 2 行", rc == 1 and len(hl) == 1 and rel in hl[0] and "第 2 行" in hl[0] and "github-pat" in hl[0], f"rc={rc} {out[-500:]}")


def _ssg_token_writers(src):
    """主程式原文裡不走 _event_id 的編號寫法 → [(行號, 什麼)]。收:字典的 token 欄當場拼(字串以「-」接後面一段、或直接叫亂數);
    以及亂數產生函式出現在登記過的用途以外。"""
    import ast
    out, tree = [], ast.parse(src)

    def rand(n):
        return isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("token_hex", "token_urlsafe", "token_bytes", "uuid4", "uuid1")
    for d in ast.walk(tree):
        if isinstance(d, ast.Dict):
            for k, v in zip(d.keys, d.values, strict=True):
                if isinstance(k, ast.Constant) and k.value == "token":
                    dash = [n for n in ast.walk(v) if isinstance(n, ast.JoinedStr) and any(isinstance(x, ast.Constant) and str(x.value).endswith("-") for x in n.values)]
                    if dash or any(rand(n) for n in ast.walk(v)):
                        out.append((v.lineno, "token 欄當場拼編號"))
        elif isinstance(d, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ("token", "tok") for t in d.targets) and any(rand(n) for n in ast.walk(d.value)):
            out.append((d.lineno, "token 變數直接拿亂數"))
        elif isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id == "_event_id":
            if not (len(d.args) == 1 and isinstance(d.args[0], ast.Constant) and d.args[0].value in _SSG_PREFIXES):
                out.append((d.lineno, "_event_id 的前綴不是寫死的登記值"))
    return out


def t_secret_scan_id_prefix_single_source():
    """[S4] 主程式寫編號都走 _event_id、前綴都在表裡;新模組的放行表跟主程式那張完全相同。改壞:直接拼編號、只加一邊的表 → 都抓得到。
    應抓到的錯:新的寫入點自己拼格式(窄規則認不得、又開始誤報),或放行表偷偷比實際用到的多。"""
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    m, g = _load_lumos_module(), _ssg_mod()
    found = _ssg_token_writers(src)     # 解析整支主程式很貴,只做這一次
    check("S4 沒有不走 _event_id 的寫入點", found == [], str(found))
    check("S4 兩張前綴表完全相同(含順序),而且就是登記的那八個", m._EVENT_ID_PREFIXES == g.ID_PREFIXES == _SSG_PREFIXES, f"{m._EVENT_ID_PREFIXES} {g.ID_PREFIXES}")
    for p in _SSG_PREFIXES:
        check(f"S4 _event_id({p}) 的格式", re.fullmatch(p + "-[0-9a-f]{8}", m._event_id(p)) is not None, "")
    kind, _e = _ss_mut_raises(lambda: m._event_id("NEW"))
    check("S4 沒登記的前綴 → 丟例外,不產生編號", kind == "ValueError", str(kind))
    for what, bad in (("直接拼", 'x = {"token": f"NEW-{secrets.token_hex(4)}"}\n'), ("拿亂數當編號", 'token = secrets.token_hex(16)\n'),
                      ("沒登記的前綴", 'x = {"token": _event_id("NEW")}\n')):
        # 逐個語法節點看、跟前後文無關,而且上面整支是 0 筆:接在主程式後面掃跟單獨掃這一段結果相同
        check(f"★改壞★ S4 多一處{what} → 抓得到", len(_ssg_token_writers(bad)) == 1, what)


def t_record_id_new_format():
    """[S5] 真的記一筆修正檢查、一筆選擇點 → 帳上的編號是 FCHK-、CHOICE- 各加 8 個小寫十六進位字。應抓到的錯:照舊寫 32 個或 16 個沒前綴的字(會被掃描當成金鑰)。"""
    root, v, _base, _head = _fc_env()
    r = _fc_check(root, v, env_extra={"LUMOS_SKIP_FIX_CHECK": "1"})
    evs = _fc_events(root)
    check("★前置★ S5 記到一筆修正檢查", r.returncode == 0 and len(evs) == 1, r.stdout[-300:])
    check("S5 修正檢查的編號", bool(evs) and re.fullmatch("FCHK-[0-9a-f]{8}", evs[0]["token"]) is not None, str(evs))
    m = _load_lumos_module()
    m._choice_push_event(root, "a" * 40, "blocked", [("survived", 1)], "note")
    ch = [e for e in m._gov_vc_gate_events(root, "choice-kill")[0]]
    check("S5 選擇點的編號", len(ch) == 1 and re.fullmatch("CHOICE-[0-9a-f]{8}", ch[0]["token"]) is not None, str(ch))


def t_record_id_old_and_new_readable():
    """[S6] 同一批事件,一本帳全用舊格式(修正檢查 32 字、選擇點 16 字)、一本新舊混用 → 讀取端看到的完全相同(去掉編號本身)、統計筆數相同;
    再記一筆新的,舊的那幾行一個位元組都沒變。讀取端:修正檢查的事件、選擇點的事件與去重、治理帳統計(拿編號當去重鍵)。
    應抓到的錯:讀的那一側認死其中一種長度,舊帳或新帳有一邊被吞掉;同一提交兩筆同結果被折成一筆。"""
    import json as _j
    m = _load_lumos_module()

    def book(new):
        root, v, _b, head = _fc_env()
        rows = []
        for i in range(3):
            tok = f"FCHK-{_ssg_hex(8)}" if new and i else _ssg_hex(32)
            rows.append({"ts": "2026-12-01T10:00:00+08:00", "commit": head[:9], "head_sha": head, "gate": "fix-check", "kind": "passed", "hard": False, "nodes": [],
                         "note": "code-fx r1 ok", "loop": "code-fx", "round": "r1", "secs": 1.0, "failed_items": [], "token": tok})
        for i in range(3):
            tok = f"CHOICE-{_ssg_hex(8)}" if new and i else _ssg_hex(16)
            rows.append({"ts": "2026-12-01T10:00:00+08:00", "commit": head[:9], "head_sha": head, "gate": "choice-kill", "kind": "blocked", "hard": True, "nodes": [],
                         "note": "n", "reasons": [{"reason": "survived", "lines": i + 1}], "token": tok})
        p = root / "docs" / ".governance-log.jsonl"
        p.parent.mkdir(exist_ok=True)
        p.write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
        return root, v, p, head

    def view(root, v, head):
        def bare(evs):
            return [{k: x for k, x in e.items() if k not in ("token", "commit", "head_sha")} for e in evs]
        g = _fc_lum(root, v, "gov", "--full", "--since", "9999")
        before = len(m._gov_vc_gate_events(root, "choice-kill")[0])
        m._choice_push_event(root, head, "blocked", [("survived", 1)], "n")      # 同一個提交、同一組原因記過了 → 不重記
        return {"修正檢查": bare(m._fix_check_events(root, "code-fx", "r1")), "選擇點": bare(m._gov_vc_gate_events(root, "choice-kill")[0]),
                "去重": len(m._gov_vc_gate_events(root, "choice-kill")[0]) - before,
                "統計筆數": (g.stdout.count("fix-check/passed"), g.stdout.count("choice-kill/blocked"))}
    old_root, old_v, _p, old_head = book(False)
    root, v, p, head = book(True)
    raw = p.read_bytes()
    a, b = view(old_root, old_v, old_head), view(root, v, head)
    check("★前置★ S6 舊格式那本三筆都讀得到、統計沒有折掉", len(a["修正檢查"]) == 3 and a["統計筆數"] == (3, 3) and a["去重"] == 0, str(a)[:400])
    for k in a:
        check(f"S6 {k}:新舊混用跟全舊相同", a[k] == b[k], f"{str(a[k])[:200]} / {str(b[k])[:200]}")
    m._choice_push_event(root, "b" * 40, "blocked", [("survived", 1)], "new")
    check("S6 再記一筆 → 舊的那幾行一個位元組都沒變", p.read_bytes().startswith(raw) and len(p.read_bytes()) > len(raw), "")


def _ssg_cfg(gate="block", require=True, **kw):
    return {"secret_scan": {"gate": gate, **({} if require is None else {"require_tool": require}), **kw}}


def t_secret_scan_require_tool_blocks():
    """[S7] 三版設定任一版要求工具在場、閘是 block:工具沒裝、太舊、叫不起來 → 離開碼 1、講裝哪一版;閘是 warn → 照舊 3;off → 0。
    應抓到的錯:分支上把 require_tool 改成 false 就能偷關;沒裝工具照舊放行。"""
    helper = _ss_helper()
    root = _ss_repo(_ssg_cfg())
    _ss_leak(root)
    rc, out = _ss_run(root, *_ss_push(root))
    check("S7 工具沒裝 → 1、「擋下:」、講實跑過的版本與工具一定要在", rc == 1 and "擋下:" in out and "8.30.1" in out and "掃描工具一定要在" in out, f"{rc} {out[-600:]}")
    ev = [e for _b, e in _ss_gov(root, "not-scanned", "repo")]
    check("S7 治理帳記一筆硬擋的沒掃", len(ev) == 1 and ev[0]["hard"] is True, str(ev))
    _ss_plan(helper, version="8.18.0")
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S7 工具太舊 → 1", rc == 1 and "8.30.1" in out, f"{rc} {out[-300:]}")
    _ss_commit(root, {"z.txt": "z\n"}, "turn off", cfg=_ssg_cfg(require=False))
    rc, out = _ss_run(root, *_ss_push(root))
    check("S7 只有主線那一版要求、分支改成 false → 照樣 1", rc == 1 and "掃描工具一定要在" in out, f"{rc} {out[-300:]}")
    for gate, want in (("warn", 3), ("off", 0)):
        root = _ss_repo(_ssg_cfg(gate))
        _ss_leak(root)
        rc, out = _ss_run(root, *_ss_push(root))
        check(f"S7 閘是 {gate} → {want}", rc == want and "擋下:" not in out, f"{rc} {out[-300:]}")
    # 設定還沒算出來就出錯:主線要求工具的照樣擋,沒要求的照舊沒檢查
    for require, want in ((True, 1), (None, 3)):
        root = _ss_repo(_ssg_cfg(require=require))
        _ss_leak(root)
        m = _load_lumos_module()

        def boom(*_a, **_k):
            raise RuntimeError("x")
        m._ss_settings = boom
        a = _ss_push(root)
        rc, out = _ss_inproc(m, root, helper=helper, diff_range=a[1], push_remote="origin", pushed_ref="refs/heads/feat")
        check(f"S7 讀設定時內部出錯、主線{'有' if require else '沒'}要求工具 → {want}", rc == want, f"{rc} {out[-300:]}")


def t_secret_scan_require_tool_default_same():
    """[S8] 沒有任何一版設 require_tool → 工具沒裝照舊回 3、講「不擋」、只進本機帳。應抓到的錯:別的專案一更新就因為沒裝工具推不出去。"""
    root = _ss_repo("block")
    _ss_leak(root)
    rc, out = _ss_run(root, *_ss_push(root))
    check("S8 離開碼 3、訊息是既有那一句", rc == 3 and "秘密掃描:沒檢查——這台機器找不到可用的 gitleaks" in out and "這次沒有掃秘密,不擋。" in out
          and "擋下" not in out, f"{rc} {out}")
    check("S8 只記進本機帳", [(b, e["kind"]) for b, e in _ss_gov(root)] == [("local", "skipped")], str(_ss_gov(root)))


def t_secret_scan_require_tool_bad_key():
    """[S9] 鍵名打成 require_tools → 提醒正確的鍵名、當成沒設;值不是 true/false → 設定讀不懂(閘開著就擋)。應抓到的錯:打錯字安靜變成沒開。"""
    m = _load_lumos_module()
    root = _ss_repo({"secret_scan": {"gate": "block", "require_tools": True}})
    _ss_leak(root)
    rc, out = _ss_run(root, *_ss_push(root))
    check("S9 近名 → 印提醒、寫出 require_tool、照沒設處理(3)", rc == 3 and "require_tools" in out and re.search(r"require_tool\b", out) is not None, f"{rc} {out[-400:]}")
    for bad in ("1", '"true"', "null", "[]"):
        r = m._ss_cfg_parse(('{"secret_scan": {"gate": "block", "require_tool": %s}}' % bad).encode())
        check(f"S9 值是 {bad} → 設定讀不懂、原因點名那個鍵", r[0] is None and "require_tool" in str(r[2]), str(r))
    check("★對照★ S9 true、false、沒寫", [m._ss_cfg_parse(b)[4] for b in (b'{"secret_scan": {"gate": "block", "require_tool": true}}',
          b'{"secret_scan": {"gate": "block", "require_tool": false}}', b'{"secret_scan": {"gate": "block"}}')] == [True, False, False], "")
    for blk in ('"require_tool": "no"', '"require_tool": true', '"require": true'):       # 別的閘共用這支讀法,但沒有這個鍵
        r = m._ss_cfg_parse(('{"review_evidence": {"gate": "block", %s}}' % blk).encode(), "review_evidence", "證據大小上限")
        check(f"S9 別的閘的段裡寫 {blk} → 不管它:照開、不提醒、不當成設了", r == ("block", None, None, None, False), str(r))


def t_secret_scan_probe_broken_tool():
    """[S10] 工具自稱掃完、0 筆、離開碼 0,但抓不到對照或貼邊探針 → 判沒掃:block 回 1、warn 回 0 只提醒;訊息講檢查本身壞了、不是找到金鑰。
    應抓到的錯:把壞掉的工具當成乾淨;漏看貼邊那一種(窄規則寫太寬就安靜漏掉)。"""
    helper = _ss_helper()
    for gate, want in (("block", 1), ("warn", 0)):
        root = _ss_repo(gate)
        _ss_commit(root, {"a.txt": "a\n"}, "a")
        for what, dp in (("一律說乾淨", {"probe_miss": ["control", "near", "n", "own"]}), ("只漏對照", {"probe_miss": ["control"]}), ("只漏貼邊", {"probe_miss": ["near"]})):
            _ss_plan(helper, scanned=1, second=dp)
            rc, out = _ss_run(root, *_ss_push(root), helper=helper)
            check(f"S10 {gate}、{what} → {want}、講檢查本身壞了、不說乾淨", rc == want and "檢查本身壞了,不是找到金鑰" in out and "秘密掃描:乾淨" not in out, f"{rc} {out[-400:]}")


def t_secret_scan_probe_self_failure():
    """[S11] 一次性倉庫開不起來、寫不進去、放內容時逾時 → 判沒掃、block 回 1。應抓到的錯:探針放失敗就當沒這回事、照說乾淨。"""
    root, helper = _ss_repo("block"), _ss_helper()
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    a = _ss_push(root)
    hit = [_ss_hit(_ss_sha(root, "HEAD"), "a.txt", 1)]
    full, late = (lambda _g: OSError(28, "No space left on device")), (lambda g: g.OutOfTime())
    for what, where, exc, word, hits in (("開不起來", "make_box", full, "一次性倉庫開不起來", None), ("寫不進去", "Batches", full, "寫不進一次性倉庫", None),
                                         ("時間用完", "Batches", late, "放探針時時間用完了", None), ("已有命中、時間用完", "Batches", late, "放探針時時間用完了", hit)):
        m = _load_lumos_module()
        g = m._ss_guard()
        real = getattr(g, where)

        def fail(*_a, _exc=exc(g), **_k):
            raise _exc
        setattr(g, where, fail)
        try:
            _ss_plan(helper, scanned=1, hits=hits)
            rc, out = _ss_inproc(m, root, helper=helper, diff_range=a[1], push_remote="origin", pushed_ref="refs/heads/feat")
        finally:
            setattr(g, where, real)
        if hits:
            check("S11 已有命中、時間用完 → 命中照列、另外講沒掃完", "a.txt" in out and "1 筆命中" in out and "另外沒掃完" in out, out[-600:])
        check(f"S11 {what} → 1、講原因、不說乾淨", rc == 1 and word in out and "秘密掃描:乾淨" not in out, f"{rc} {out[-400:]}")


def t_secret_scan_hit_survives_probe_failure():
    """[S10] 已經抓到金鑰、探針那一步又失敗 → 命中照列(位置與種類),另外講一句沒掃完。
    應抓到的錯:後面那一步失敗把前面抓到的蓋掉,使用者只看到「檢查本身壞了」、不知道真的有金鑰要處理。"""
    root, helper = _ss_repo("block"), _ss_helper()
    c, tok = _ss_leak(root)
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)], second={"probe_miss": ["control"]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S10 命中加探針失敗 → 1、列出命中、講另外沒掃完", rc == 1 and "conf/app.env" in out and tok not in out and "1 筆命中還沒放行" in out and "這次另外沒掃完" in out, f"{rc} {out[-600:]}")
    d = _ss_json_obj(_ss_run(root, "--diff", "main..HEAD", "--json", helper=helper)[1])
    check("S10 機讀結果也帶沒掃完(不然證據包會記成有檢查)", d.get("status") == "scanned" and d["unseen"]["unfinished"] == 1, str(d))
    wrc, wout = _ss_waive(root, _ss_fps(out)[0])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S10 唯一的命中已放行、探針失敗 → 照擋、講檢查本身壞了", wrc == 0 and rc == 1 and "檢查本身壞了,不是找到金鑰" in out, f"{wrc} {rc} {wout[-200:]} {out[-400:]}")


def t_secret_scan_skipped_names_once():
    """[S12] 工具會照檔名略過的檔 → 一行提醒(前 3 個檔名、總數),--json 記進 skipped_name;同一次推送兩個分支只印一次;沒問到的另外講。
    判定與離開碼不變。應抓到的錯:金鑰放在 .svg、node_modules 裡工具不看也不講;每個分支都重印一次。"""
    helper = _ss_helper()
    root = _ss_repo("block")
    _ss_commit(root, {f"img/{i}.svg": "<svg/>\n" for i in range(5)}, "svgs")
    _nh_git(root, "branch", "feat2")
    _nh_git(root, "checkout", "-q", "-b", "feat3", "main")
    _ss_commit(root, {f"pic/{i}.svg": "<svg/>\n" for i in range(5)}, "svgs 2")
    state = Path(tempfile.mkdtemp(prefix="gctl-ssg-st-")) / "s.json"
    _ss_plan(helper, scanned=1, second={"skip_names": [".svg"]})
    outs = [_ss_run(root, *_ss_push(root, ref=f"refs/heads/{b}", tip=b, state=state), helper=helper) for b in ("feat", "feat3")]
    said = [ln for _rc, o in outs for ln in o.splitlines() if "略過" in ln]
    check("S12 兩個分支共一行提醒、列 3 個檔名與「共 5 支」", len(said) == 1 and "共 5 支" in said[0] and said[0].count(".svg") == 3 and [r for r, _o in outs] == [0, 0],
          str(said) + outs[1][1][-300:])
    g = _ssg_mod()
    g.NAME_MAX = 2
    svg = [(n, n.encode()) for n in ("a.svg", "b.svg", "c.svg")]
    got = _ssg_batches(g, lambda rel, text: [] if rel.endswith(".svg") else _ssg_good_tool(rel, text)).finish(svg)
    check("S12 超過上限的算沒問到", got == (["a.svg", "b.svg"], 1), str(got))
    m = _load_lumos_module()
    check("S12 沒問到的在同一行講", "另有 7 支沒查會不會被略過" in m._ss_skipped_line([], 7, {}) and "另有 7 支" in m._ss_skipped_line(["x"], 7, {}), "")
    g.NAME_MAX = 5000
    same = [(n, n.encode()) for n in ("control", "near", "own", "near0/a.txt")]
    got = _ssg_batches(g, lambda rel, text: [] if rel == "z/n1/near" else _ssg_good_tool(rel, text)).finish(same)
    check("S12 專案裡真的有一支檔叫 control、near、own → 不跟探針自己的種類混在一起", got == (["near"], 0), str(got))
    kind, _e = _ss_mut_raises(lambda: _ssg_batches(g, lambda rel, text: [] if rel.startswith("z/control") else _ssg_good_tool(rel, text)).finish(same))
    check("S12 對照沒抓到、只有專案那支叫 control 的抓到 → 照樣算檢查壞了", kind == "ProbeFailed", str(kind))
    if _ss_real():
        root = _ss_repo("block")
        _ss_commit(root, {"node_modules/p/i.js": "x = 1\n"}, "nm")
        _rc, out = _ss_run(root, "--diff", "main..HEAD", "--json", real=True)
        d = _ss_json_obj(out)
        check("S12 真工具:node_modules 裡一支 → skipped_name 是 1", d.get("status") == "scanned" and d["unseen"]["skipped_name"] == 1, out[-300:])
        root = _ss_repo("block")
        _ss_commit(root, {"p.zip": _ssa_zip([("in/a.svg", b"<svg/>\n"), ("in/b.txt", b"b\n")])}, "zip")
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        check("S12 真工具:壓縮檔裡會被略過的檔也點名", rc == 0 and "略過 1 支檔" in out and "p.zip!in/a.svg" in out, out[-300:])


def t_secret_scan_probe_isolated():
    """[S13] 檔名只差大小寫時各自判(真工具:只有 A.svg 被列成略過);環境帶著掛鉤的倉庫位置變數、指到使用者另一個倉庫時,那個倉庫的分支頂端與物件都沒變;
    叫工具不連網路(模組不匯入任何連線或開程序的東西)。應抓到的錯:只差大小寫的探針檔互蓋、判錯是哪一支;掃描寫進使用者的倉庫。"""
    import ast
    src = (Path(GRAPHCTL).parent / "leak_scan_guard.py").read_text(encoding="utf-8")
    names = {a.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names} | \
            {n.module for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)}
    check("S13 模組只用到讀檔、解壓與算雜湊的標準庫:不開程序、不連網路", names == {"collections", "contextlib", "errno", "hashlib", "io", "os", "struct", "tarfile", "zipfile", "zlib"}, str(names))
    other, helper = _ss_repo("block"), _ss_helper()
    root = _ss_repo("block")
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    before = (_nh_git(other, "rev-parse", "HEAD").stdout, _nh_git(other, "count-objects", "-v").stdout, _nh_git(other, "for-each-ref").stdout)
    _ss_plan(helper, scanned=1)
    _ss_run(root, *_ss_push(root), helper=helper, env={"GIT_DIR": str(other / ".git"), "GIT_INDEX_FILE": str(other / ".git" / "index")})
    after = (_nh_git(other, "rev-parse", "HEAD").stdout, _nh_git(other, "count-objects", "-v").stdout, _nh_git(other, "for-each-ref").stdout)
    check("S13 環境裡的 GIT_DIR 指到的倉庫沒變", before == after, "")
    if _ss_real():
        got = _ssg_batches(_ssg_mod()).finish([(n, n.encode()) for n in ("A.svg", "A.txt", "a.txt")])
        check("S13 真工具:A.svg、A.txt、a.txt 各自判,只有 A.svg 被略過", got == (["A.svg"], 0), str(got))


def _ssg_stale():
    """遠端主線有 5 筆、feat 推過又在遠端被刪、本機還留著它的參照;feat 上再多一筆新的 → (root, 全零舊值)。"""
    root = _ss_repo("block")
    for i in range(3):
        _ss_commit(root, {f"h{i}.txt": f"{i}\n"}, f"h{i}")
    _nh_git(root, "push", "-q", "origin", "feat", "feat:main")
    _ss_commit(root, {"gone.txt": "g\n"}, "gone")
    _nh_git(root, "push", "-q", "origin", "feat", "feat:main")
    bare = _nh_git(root, "remote", "get-url", "origin").stdout.strip()
    _nh_git(bare, "update-ref", "-d", "refs/heads/feat")
    _ss_commit(root, {"new.txt": "n\n"}, "new")
    return root


def t_secret_scan_stale_ref_uses_remote_main():
    """[S19] 遠端分支已被刪、本機還留著它的參照 → 重推只掃遠端主線還沒有的那 1 筆;本機的主線參照也是舊的(別人推過、沒抓)也一樣。
    應抓到的錯:整條歷史重掃,舊格式編號把推送擋死。"""
    helper, root = _ss_helper(), _ssg_stale()
    _nh_git(root, "update-ref", "refs/remotes/origin/main", _ss_sha(root, "HEAD~4"))
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root, old="0" * 40), helper=helper)
    lo = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
    check("S19 只掃 1 筆、離開碼 0", rc == 0 and _ss_n(out) == 1 and _ss_sha(root, "HEAD~1") in lo, f"{rc} {out[-500:]}")
    # 同一次推送只問一次:問到的記在狀態檔
    m, asked = _load_lumos_module(), []
    real = m._ss_ask_mains
    m._ss_ask_mains = lambda *a: asked.append(1) or real(*a)
    state = Path(tempfile.mkdtemp(prefix="gctl-ssg-st-")) / "s.json"
    a = _ss_push(root, old="0" * 40)
    for _ in range(2):
        _ss_inproc(m, root, helper=helper, diff_range=a[1], push_remote="origin", pushed_ref="refs/heads/feat", push_state=str(state))
    check("S19 同一次推送的第二個 ref 不再問", len(asked) == 1, str(asked))


def t_secret_scan_stale_ref_fallback_wide():
    """[S20] 推送位置換成沒有這些提交的空倉庫、或問不到遠端主線 → 多掃(全部 6 筆)而不是少掃;遠端卡住不回(像在等輸入密碼)→ 上限內結束、多掃、
    不留下還在跑的程序,而且詢問用的各種管道都關掉了。應抓到的錯:信了過期的參照而少掃;推送停在那裡等人輸入。"""
    import os as _os
    import time as _t
    helper = _ss_helper()
    root = _ssg_stale()
    n_all = int(_nh_git(root, "rev-list", "--count", "HEAD").stdout)
    _nh_git(root, "remote", "set-url", "origin", str(_ss_bare()))
    _ss_plan(helper, scanned=n_all)
    rc, out = _ss_run(root, *_ss_push(root, old="0" * 40), helper=helper)
    check("S20 推送位置換成空倉庫 → 整段都掃、提示 git fetch --prune", _ss_n(out) == n_all == 6 and "git fetch --prune" in out, f"{n_all} {rc} {out[-400:]}")
    d = Path(tempfile.mkdtemp(prefix="gctl-ssg-ssh-"))
    ssh = d / "ssh.sh"
    ssh.write_text(f'#!/bin/sh\necho $$ > "{d}/pid"\necho "$@" > "{d}/args"\nenv > "{d}/env"\nexec sleep 300\n', encoding="utf-8")
    _os.chmod(ssh, 0o755)
    _nh_git(root, "remote", "set-url", "origin", "ssh://git@h.invalid/r.git")
    m = _load_lumos_module()
    check("S20 問遠端的上限是 10 秒", m._SS_REMOTE_TIMEOUT == 10, str(m._SS_REMOTE_TIMEOUT))
    m._SS_REMOTE_TIMEOUT = 2
    a = _ss_push(root, old="0" * 40)
    _ss_plan(helper, scanned=n_all)
    t0 = _t.monotonic()
    rc, out = _ss_inproc(m, root, helper=helper, env={"GIT_SSH_COMMAND": str(ssh)}, diff_range=a[1], push_remote="origin", pushed_ref="refs/heads/feat")
    took = _t.monotonic() - t0
    pid = int((d / "pid").read_text()) if (d / "pid").is_file() else 0
    check("★前置★ S20 真的去問了、連線程式卡住", pid > 0, out[-300:])
    # wall-ok 逾時 正常5 壞了300:連線程式的替身睡 300 秒,問遠端的上限在這支測試裡是 2 秒
    check("S20 卡住 → 收掉、整段都掃", _ss_n(out) == n_all and took < 60, f"{took:.1f} {out[-300:]}")
    for _ in range(50):
        try:
            _os.kill(pid, 0)
        except ProcessLookupError:
            pid = 0
            break
        _t.sleep(0.1)
    check("S20 沒有留下還在跑的連線程式", pid == 0, str(pid))
    env = (d / "env").read_text(encoding="utf-8", errors="replace")
    check("S20 SSH 用批次模式、終端機與圖形詢問都關掉", "BatchMode=yes" in (d / "args").read_text() and "GIT_TERMINAL_PROMPT=0" in env and "SSH_ASKPASS_REQUIRE=never" in env, "")


def t_secret_scan_stale_ref_timeout_says_why():
    """[S30] 本機參照過期、又問不到遠端主線、時間上限 1 秒 → 離開碼 1,講是本機參照過期才多掃、先跑 git fetch --prune。
    對照:參照沒過期的逾時不講這一句。應抓到的錯:只說逾時、叫人調高上限,治不到原因。"""
    helper, root = _ss_helper(), _ssg_stale()
    _ss_commit(root, {"k.txt": "k\n"}, "cfg", cfg=_ssg_cfg(require=None, budget_sec=1))
    _nh_git(root, "remote", "set-url", "origin", str(_ss_bare() / "nope"))
    _ss_plan(helper, scanned=7, sleep=20)
    rc, out = _ss_run(root, *_ss_push(root, old="0" * 40), helper=helper)
    check("S30 離開碼 1、講本機參照過期與怎麼解", rc == 1 and "逾時" in out and "本機參照過期" in out and "git fetch --prune" in out, f"{rc} {out[-600:]}")
    root = _ss_repo(_ssg_cfg(require=None, budget_sec=1))
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("★對照★ S30 參照沒過期 → 逾時、不講過期", rc == 1 and "逾時" in out and "本機參照過期" not in out, f"{rc} {out[-300:]}")


def t_secret_scan_stop_leaves_nothing():
    """[S40] 推送中途收到停止訊號(問遠端主線時、工具跑到一半時各一次)→ 沒有留下還在跑的查詢或掃描程序,也沒有暫存資料夾。
    應抓到的錯:先開程序才登記收尾,停在那一刻就留下孤兒。"""
    import os as _os
    import signal as _sig
    import subprocess as sp
    import time as _t
    helper = _ss_helper()

    def stop_at(root, args, env, pidfile):
        tmpd = Path(tempfile.mkdtemp(prefix="gctl-ssg-tmp-"))
        p = sp.Popen([sys.executable, GRAPHCTL, "secret-scan", *args, "--repo", str(root)], stdout=sp.DEVNULL, stderr=sp.DEVNULL,
                     env=_ss_env(helper, {**env, "TMPDIR": str(tmpd)}), cwd=str(root))
        for _ in range(600):
            got = pidfile()
            if got or p.poll() is not None:
                break
            _t.sleep(0.05)
        p.send_signal(_sig.SIGTERM)
        p.wait(timeout=60)
        alive = True
        for _ in range(100):
            try:
                _os.kill(got or -1, 0)
            except (ProcessLookupError, PermissionError):
                alive = False
                break
            _t.sleep(0.1)
        return bool(got), p.returncode, alive, [x.name for x in tmpd.iterdir() if x.name.startswith("lumos-secret-scan-")]
    root = _ssg_stale()
    d = Path(tempfile.mkdtemp(prefix="gctl-ssg-ssh-"))
    ssh = d / "ssh.sh"
    ssh.write_text(f'#!/bin/sh\necho $$ > "{d}/pid.tmp"\nmv "{d}/pid.tmp" "{d}/pid"\nexec sleep 300\n', encoding="utf-8")
    _os.chmod(ssh, 0o755)
    _nh_git(root, "remote", "set-url", "origin", "ssh://git@h.invalid/r.git")
    got, rc, alive, left = stop_at(root, _ss_push(root, old="0" * 40), {"GIT_SSH_COMMAND": str(ssh)}, lambda: (d / "pid").is_file() and int((d / "pid").read_text()))
    check("S40 問遠端主線時停 → 離開碼是被停止、沒有殘留程序與暫存", got and rc != 0 and not alive and left == [], f"{got} {rc} {alive} {left}")
    root = _ss_repo("block")
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _ss_plan(helper, scanned=1, sleep=120)
    got, rc, alive, left = stop_at(root, _ss_push(root), {}, lambda: next((c["pid"] for c in _ss_calls(helper)), 0))
    check("S40 工具跑到一半時停 → 同上", got and rc != 0 and not alive and left == [], f"{got} {rc} {alive} {left}")


def t_secret_scan_env_not_leaked():
    """[S46] 問遠端主線與一次性倉庫用的環境只給那幾次:問完、掃完之後自己的程序環境跟掃描前完全相同,叫工具的環境沒有多出詢問用的那幾個變數;
    範圍裡有手寫內容的合併與壓縮檔,家目錄帶外部差異程式、屬性檔、換行轉換、掛鉤路徑的設定時,命中清單跟空的家目錄相同(真工具)。
    應抓到的錯:把關掉詢問的設定寫進自己的環境,後面跑的使用者測試與其他閘跟著變。"""
    import os as _os
    helper, root = _ss_helper(), _ssg_stale()
    a = _ss_push(root, old="0" * 40)
    m, seen = _load_lumos_module(), {}
    real = m._ss_ask_mains

    def spy(*args):
        before = dict(_os.environ)
        out = real(*args)
        seen["same"] = before == dict(_os.environ)
        return out
    m._ss_ask_mains = spy
    _ss_plan(helper, scanned=1)
    real_main = m._ss_main

    def around(*args):
        before = dict(_os.environ)
        got = real_main(*args)
        seen["whole"] = before == dict(_os.environ)
        return got
    m._ss_main = around
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=a[1], push_remote="origin", pushed_ref="refs/heads/feat")
    leaked = [k for c in _ss_calls(helper, None) for k in ("GIT_ASKPASS", "GCM_INTERACTIVE", "SSH_ASKPASS_REQUIRE", "GIT_SSH_COMMAND")
              if c["env"].get(k) != _ss_env(helper).get(k)]
    check("S46 問完之後自己的環境沒變、叫工具的環境沒有多", rc == 0 and seen == {"same": True, "whole": True} and leaked == [], f"{rc} {seen} {leaked} {out[-200:]}")
    if not _ss_real():
        print(f"  ⚠ {_SS_NO_REAL}")
        return
    root = _ss_repo("block")
    _ss_commit(root, {"a.env": f'k = "{_ss_tok()}"\r\n', "k.pem": "x\n"}, "leak")
    _ss_commit(root, {"k.pem": _ss_pem(20), "in.tar": _ssa_tar([("a", f'k = "{_ss_tok()}"\n'.encode())])}, "pem")
    _nh_git(root, "checkout", "-q", "-b", "side", "main")
    _ss_commit(root, {"a.env": "other\n"}, "side")
    _nh_git(root, "checkout", "-q", "feat")
    _ssm_merge(root, {"hand.txt": f'k = "{_ss_tok()}"\n'})
    got = []
    for cfg in ("", "[diff]\n\texternal = /usr/bin/false\n[core]\n\tattributesFile = ATTR\n\tautocrlf = true\n\thooksPath = /nonexistent\n"
                    "[commit]\n\tgpgsign = true\n[merge]\n\tdefault = bogus\n[color]\n\tui = always\n[alias]\n\tlog = !false\n"):
        home = Path(tempfile.mkdtemp(prefix="gctl-ssg-home-"))
        (home / "attr").write_text("* -diff\n", encoding="utf-8")
        (home / ".gitconfig").write_text(cfg.replace("ATTR", str(home / "attr")), encoding="utf-8")
        rc, out = _ss_run(root, *_ss_push(root), real=True, env={"HOME": str(home), "XDG_CONFIG_HOME": str(home)})
        got.append((rc, _ss_hit_lines(out)))
    check("★前置★ S46 空的家目錄:擋、一般提交與合併與壓縮檔裡的都有", got[0][0] == 1 and all(any(w in ln for ln in got[0][1]) for w in ("a.env", "k.pem", "hand.txt", "in.tar!a")), str(got[0]))
    check("S46 家目錄設了各種常見設定 → 命中清單相同", got[0] == got[1], str(got))


def t_secret_scan_ci_redacted():
    """[S22] --ci 有命中(同時有一筆 AI 放行還沒人看過)→ 離開碼 1;輸出有檔案、行號、規則名、提交前 8 碼,沒有假權杖、指紋、放行指令;
    先叫人換金鑰;最後一行是本機重跑的指令、終點是請求的分支名。沒掃時不帶工具的原始錯誤行。跟 --json、--push-remote 併用回 2。
    應抓到的錯:雲端紀錄是公開的,指紋與工具原文跟著公開;重跑指令寫雲端才有的提交編號。"""
    root, helper = _ss_repo("block"), _ss_helper()
    c, tok = _ss_leak(root)
    rc, out = _ss_waive(root, "secret:" + "0" * 16)
    check("★前置★ S22 放了一筆 AI 放行", rc == 0, out[-200:])
    base = _ss_sha(root, "main")
    args = ("--ci", "--diff", f"{base}..{_ss_sha(root)}")
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, out = _ss_run(root, *args, helper=helper, env={"GITHUB_HEAD_REF": "me/my branch"})
    last = out.strip().splitlines()[-1]
    check("S22 離開碼 1、有檔案、行號、規則名、提交前 8 碼", rc == 1 and all(x in out for x in ("conf/app.env", "第 1 行", "github-pat", c[:8])) and c not in out, f"{rc} {out}")
    check("S22 沒有權杖、指紋、放行指令、單次略過的寫法", not any(x in out for x in (tok, "secret:", "lint-waive", "LUMOS_SKIP_SECRET_SCAN")), out)
    check("S22 講先換掉金鑰;AI 放行只講筆數", "內容已經公開,先換掉這把金鑰" in out and "1 筆秘密掃描的放行是 AI 放的" in out, out)
    check("S22 最後一行是本機重跑、終點是請求的分支名(加了引號)", last.endswith(f"lumos secret-scan --diff '{base}..me/my branch'"), last)
    _ss_plan(helper, rc=2, stderr=["12:07PM FTL " + "raw-tool-text"])
    rc, out = _ss_run(root, *args, helper=helper, env={"GITHUB_HEAD_REF": ""})
    check("S22 沒掃 → 1、不帶工具原文、讀不到分支名時寫「你的分支」、不叫人換金鑰", rc == 1 and "raw-tool-text" not in out and "你的分支" in out and "先換掉" not in out, f"{rc} {out}")
    rc, out = _ss_run(root, *args, helper=helper)
    for bad in (("--json",), ("--push-remote", "origin", "--pushed-ref", "refs/heads/feat")):
        rc, out = _ss_run(root, *args, *bad, helper=helper)
        check(f"S22 --ci 跟 {bad[0]} 併用 → 2", rc == 2 and "--ci" in out, f"{rc} {out}")
    rc, out = _ss_run(root, "--diff", args[2], helper=helper)
    check("★對照★ S22 不帶 --ci → 工具原文照印", "raw-tool-text" in out, out[-300:])


def t_secret_scan_ci_never_silent():
    """[S23] --ci、閘是 block:範圍沒有提交、工具沒裝、沒掃完、帶略過用的環境變數 → 都是 1;只有刪檔 → 0;三版都 off → 0 並講這次沒掃;
    只有分支想關、主線還開著 → 照掃。時間上限至少 300 秒。應抓到的錯:雲端那道在沒掃的時候亮綠燈。"""
    root, helper = _ss_repo("block"), _ss_helper()
    c = _ss_leak(root)[0]
    base = _ss_sha(root, "main")
    rng = f"{base}..{c}"
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, "--ci", "--diff", f"{c}..{c}", helper=helper)
    check("S23 起點等於終點 → 1", rc == 1 and "一筆提交都沒有" in out, f"{rc} {out}")
    rc, out = _ss_run(root, "--ci", "--diff", rng)
    check("S23 工具沒裝(專案沒設 require_tool)→ 1", rc == 1 and "雲端這道不能沒掃就過" in out, f"{rc} {out}")
    rc, out = _ss_run(root, "--ci", "--diff", rng, helper=helper, env={"LUMOS_SKIP_SECRET_SCAN": "1"})
    check("S23 帶略過用的環境變數 → 1", rc == 1 and "不認單次略過" in out, f"{rc} {out}")
    _ss_plan(helper, scanned=0)
    rc, out = _ss_run(root, "--ci", "--diff", rng, helper=helper)
    check("S23 工具說掃了 0 筆 → 1", rc == 1 and "沒掃" in out, f"{rc} {out}")
    d = _ss_commit(root, rm=["conf/app.env"], msg="rm only")
    rc, out = _ss_run(root, "--ci", "--diff", f"{c}..{d}", helper=helper)
    check("S23 只有一筆刪檔 → 0", rc == 0, f"{rc} {out}")
    off = _ss_commit(root, {"x.txt": "x\n"}, "off", cfg="off")
    _ss_plan(helper, scanned=2, hits=[_ss_hit(c, "conf/app.env", 1)])
    rc, out = _ss_run(root, "--ci", "--diff", f"{base}..{off}", helper=helper)
    check("S23 只有分支改成 off → 照掃照擋", rc == 1 and "命中" in out, f"{rc} {out}")
    root2 = _ss_repo("off")
    c2 = _ss_leak(root2)[0]
    rc, out = _ss_run(root2, "--ci", "--diff", f"main..{c2}", helper=helper)
    check("S23 三版都 off → 0、講這次沒掃", rc == 0 and "這次沒掃" in out, f"{rc} {out}")
    m, got = _load_lumos_module(), {}
    m._ss_scan = lambda _r, ctx, cfg, *_a: got.update(b=cfg["budget"]) or 0
    _ss_inproc(m, root, helper=helper, ci=True, diff_range=rng)
    check("S23 時間上限至少 300 秒;離開後遮蔽旗標設回去", got.get("b") == 300 and m._SS_PUBLIC is False, str(got))


def _ssg_ci_problems(ci):
    """後盾工作的秘密掃描那一步 → 問題清單(空=全過)。"""
    jobs = _ci_job_steps(ci)
    steps, order = jobs["gates"], jobs["gates#order"]
    name, tools, out = "secret scan (合進主線的提交不准帶金鑰)", "裝測試要用的外部工具", []
    body = steps.get(name, "")
    if 'run: python scripts/lumos secret-scan --ci --diff "$BEFORE..$SHA" --repo .' not in [ln.strip() for ln in body.splitlines()]:
        out.append("沒有那一步,或指令不對(要原樣一行、不接 ||)")
    if "\n        if:" in body or "continue-on-error" in body:
        out.append("那一步有條件,或失敗也算過")
    if "BEFORE: ${{ steps.range.outputs.before }}" not in body or "SHA: ${{ steps.range.outputs.sha }}" not in body:
        out.append("範圍不是共用那一步算的")
    if tools not in order or name not in order or order.index(tools) > order.index(name) or "\n        if:" in steps.get(tools, ""):
        out.append("掃描工具沒裝在掃描之前")
    if "LUMOS_SKIP_SECRET_SCAN" in ci:
        out.append("流程裡帶了略過用的環境變數")
    need = re.search(r"(?m)^  all-green:\n(?:    .*\n|\n)*?    needs: \[([^\]]*)\]", ci)
    if not need or "gates" not in [x.strip() for x in need.group(1).split(",")]:
        out.append("總結工作沒有等後盾工作")
    return out


def t_ci_secret_scan_wired():
    """[S24] 後盾工作在合併請求與推主線都跑這一步(沒有條件)、用共用的範圍輸出、任何非零都紅、先裝工具、不帶略過用的環境變數。
    應抓到的錯:只在其中一種事件跑、把非零吞掉、沒裝工具。"""
    _need_src(".github/workflows/ci.yml")
    ci = (Path(GRAPHCTL).resolve().parent.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    check("S24 真的檔沒問題", _ssg_ci_problems(ci) == [], str(_ssg_ci_problems(ci)))
    head = "      - name: secret scan (合進主線的提交不准帶金鑰)\n"
    cmd = 'secret-scan --ci --diff "$BEFORE..$SHA" --repo .'
    i = ci.index(head)
    for what, bad in (("只在推主線時跑", ci.replace(head, head + "        if: github.event_name == 'push'\n")), ("吞掉非零", ci.replace(cmd, cmd + " || true")),
                      ("失敗也算過", ci.replace(head, head + "        continue-on-error: true\n")), ("整步拿掉", ci[:i] + ci[ci.index("      - name: note-shape gate"):]),
                      ("自己換起點", ci[:i] + ci[i:].replace("steps.range.outputs.before", "github.event.before", 1)),
                      ("帶略過用的環境變數", ci.replace(head, head + '        # x\n        env: {LUMOS_SKIP_SECRET_SCAN: "1"}\n'))):
        check(f"★改壞★ S24 {what} → 抓得到", bad != ci and _ssg_ci_problems(bad) != [], what)


def t_ci_gitleaks_digest_checked():
    """[S25] 安裝動作裡裝 gitleaks 那一步:下載到的檔跟寫死的指紋不符 → 那一步失敗、沒有把它放進 PATH。真的跑那段指令,下載換成給假檔。
    應抓到的錯:核對那行被拿掉或失敗不停,換過的工具照樣拿來掃。"""
    import hashlib
    import os as _os
    import subprocess as sp
    import shutil as _sh
    _need_src(".github/actions/test-tools/action.yml")
    if not _sh.which("sha256sum"):
        raise _SrcOnly("這台沒有 sha256sum")
    _text, steps, _order = _ci_test_tools_steps()
    body = next(b for n, b in steps.items() if "gitleaks" in n)
    script = "\n".join(ln[10:] for ln in body.split("run: |\n", 1)[1].splitlines())
    pinned = re.search(r'GITLEAKS_SHA256: "([0-9a-f]{64})"', body).group(1)
    check("S25 指紋是主人同意的那一個", pinned == "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb", pinned)

    def go(sha):
        d = Path(tempfile.mkdtemp(prefix="gctl-ssg-inst-"))
        (d / "fake").mkdir()
        (d / "temp").mkdir()
        (d / "gitleaks").write_text("#!/bin/sh\necho 8.30.1\n", encoding="utf-8")
        _os.chmod(d / "gitleaks", 0o755)
        sp.run(["tar", "-czf", str(d / "t.tgz"), "-C", str(d), "gitleaks"], check=True)
        gh = d / "fake" / "gh"
        gh.write_text(f'#!/bin/sh\nwhile [ $# -gt 0 ]; do [ "$1" = -O ] && cp "{d}/t.tgz" "$2"; shift; done\n', encoding="utf-8")
        _os.chmod(gh, 0o755)
        sha = sha or hashlib.sha256((d / "t.tgz").read_bytes()).hexdigest()
        (d / "path").write_text("", encoding="utf-8")
        r = sp.run(["bash", "-c", script], capture_output=True, text=True, env={**_os.environ, "PATH": f"{d}/fake:{_os.environ['PATH']}", "RUNNER_TEMP": str(d / "temp"),
                   "GITHUB_PATH": str(d / "path"), "GITLEAKS_VERSION": "8.30.1", "GITLEAKS_SHA256": sha, "GH_TOKEN": "x"})
        return r.returncode, (d / "path").read_text(encoding="utf-8")
    rc, path = go(None)
    check("★前置★ S25 指紋相符 → 裝得起來", rc == 0 and path.strip() != "", f"{rc} {path}")
    rc, path = go(pinned)
    check("S25 指紋不符 → 失敗、沒放進 PATH", rc != 0 and path == "", f"{rc} {path}")


def t_secret_scan_loosening_is_high():
    """[S26] 這個 repo 的敏感路徑清單:六支檔一次只改一支 → 六次都是高風險;清單外的一支照舊。應抓到的錯:清單漏列,調鬆掃描的改動不必完整審查就能合。"""
    import json as _j
    _need_src(".lumos/risk-paths.json")
    decl = (Path(GRAPHCTL).resolve().parent.parent / ".lumos" / "risk-paths.json").read_text(encoding="utf-8")
    six = (".lumos/config.json", ".lumos/lint-waivers.json", ".github/workflows/ci.yml", ".github/actions/test-tools/action.yml",
           "scripts/leak_scan_guard.py", "scripts/hooks/pre-push")
    check("S26 清單就是這六支", sorted(_j.loads(decl)["paths"]) == sorted(six), decl)
    d, g, w, c, base = _rkp_repo(decl, extra={**dict.fromkeys(six, "x\n"), ".lumos/config.json": "{}\n", ".lumos/lint-waivers.json": "{}\n"})
    for rel in six:
        g("checkout", "-qf", "-B", "one", base)
        w(rel, "{ }\n" if rel.endswith(".json") else "y\n")
        c(f"edit {rel}")
        r = _rkp_quick(d, f"{base}..HEAD", [rel])
        check(f"S26 只改 {rel} → high", r["tier"] == "high" and rel in r["tier_reason"], str(r["tier_reason"]))
    g("checkout", "-qf", "-B", "one", base)
    _rkp_edit(w, _RKP_CAT)
    c("other")
    check("★對照★ S26 改清單外的 → 不是 high", _rkp_quick(d, f"{base}..HEAD")["tier"] != "high", "")


def t_repo_secret_scan_on():
    """[S27] 這個 repo 的設定:擋人、要求工具在場;主程式讀得懂。應抓到的錯:有人把自己的閘關掉或打錯鍵名。"""
    _need_src(".lumos/config.json")
    raw = (Path(GRAPHCTL).resolve().parent.parent / ".lumos" / "config.json").read_bytes()
    got = _load_lumos_module()._ss_cfg_parse(raw)
    check("S27 block、require_tool 是 true、沒有任何提醒", got[0] == "block" and got[4] is True and got[2] is None and got[3] is None, str(got))


def t_secret_scan_manual_current():
    """[S28] 手冊寫明工具一定要在的設定、雲端會跑、合併提交與壓縮檔會看、漏出金鑰怎麼處理;沒有相反的舊句子。
    應抓到的錯:手冊說「CI 不接」「合併還沒看」這種跟程式對不上的話。"""
    top = Path(GRAPHCTL).resolve().parent.parent
    docs = {"skills/lumos-project-notes/commands/06-代碼審與推送.md": ("require_tool", "secret-scan --ci", "合併提交", "壓縮檔", "先換掉"),
            "skills/csharp-idioms/security-scans.md": ("require_tool", "secret-scan --ci", "壓縮檔"), "README.en.md": ("require_tool",)}
    _need_src(*docs)
    for rel, words in docs.items():
        text = (top / rel).read_text(encoding="utf-8")
        check(f"S28 {rel} 有新說法", all(x in text for x in words), str([x for x in words if x not in text]))
        check(f"S28 {rel} 沒有舊句子", not any(x in text for x in ("CI 不接", "線上檢查不跑這一道", "CI 不跑秘密掃描", "還沒看", "合併提交看不到")), rel)
    check("S28 推送掛鉤的註解沒有舊句子", "CI 不接。" not in (top / "scripts/hooks/pre-push").read_text(encoding="utf-8").split("secret-scan --diff")[0][-2500:], "")


_SSG_MUTANTS = (      # (說明, 哪一支檔, 原文, 改成)——每一項都是「把閘調鬆」的一種寫法
    ("拿掉窄規則的接線:不帶規則檔", "lumos", '"-c", os.path.join(tmp, "rules.toml"),\n            "--log-opts"', '"--log-opts"'),
    ("拿掉探針:不判讀結果", "guard", "        _judge(seen)\n", ""),
    ("拿掉第二次掃描", "lumos", "                    second.run(exe, ver)\n", "                    pass\n"),
    ("拿掉合併內容的接線", "lumos", "                    real = _ss_redo(guard, box, merges, files, deadline, repo_root)\n", ""),
    ("拿掉壓縮檔的接線", "lumos", "            inner, more = self._archives(batches)\n", "            inner, more = set(), 0\n"),
    ("打不開的壓縮檔不算命中", "lumos", 'self.hits += [{"rule": _SS_ARC_RULE', '_gone = [{"rule": _SS_ARC_RULE'),
    ("第二次掃描的筆數不核對", "lumos", "_ss_judge(rc, scanned, errs, last, len(commits), False)", "_ss_judge(rc, scanned, errs, last, 0, False)"),
    ("「沒檢查」改成放行", "lumos", "    must = ctx is not None and", "    must = False and"),
    ("雲端的空範圍當成過", "lumos", '    if n == 0 and _SS_PUBLIC and mode == "block":\n', "    if False:\n"),
    ("窄規則放寬成 8 個以上", "guard", "[0-9a-f]{8}", "[0-9a-f]{8,}"),
    ("窄規則不要求後面的引號與結尾", "guard", '-[0-9a-f]{8}\\"$', '-[0-9a-f]{8}'),
    ("窄規則放寬成任何大寫前綴", "guard", '(?:" + ids + ")', "[A-Z]+"),
    ("放行表多一個前綴", "guard", '"CHOICE")', '"CHOICE", "X")'),
    ("探針不要求貼邊", "guard", '    if ID_RULE not in seen.get("near", ()):', "    if False:"),
)


def _ssg_contract(where, helper):
    """where 底下那份 lumos 與模組守不守得住「沒掃就擋、放行面夠窄」→ 逐項產出沒守住的(一項都沒有=健康)。
    是產生器:每一項要啟動主程式一次、很貴,改壞的版本取到第一項就能停。模組內容改了、主程式的指紋沒跟著改時,本來就該擋。"""
    import subprocess as sp
    root = _ss_repo(_ssg_cfg())
    _ss_commit(root, {"a.txt": "a\n"}, "a")

    def go(*args, tool=True, at=root):
        r = sp.run([sys.executable, str(where / "lumos"), "secret-scan", *args, "--repo", str(at)], capture_output=True, text=True, errors="replace",
                   env=_ss_env(helper if tool else None), cwd=str(at), timeout=300)
        return r.returncode, r.stdout + r.stderr
    _ss_plan(helper, scanned=1)
    rc, out = go(*_ss_push(root))
    if rc != 0 or "乾淨" not in out:
        yield f"正常的推送過不了:{out[-200:]}"
    want = ('regexes = [' + "'''" + '^token"[ \\t]*:[ \\t]*"(?:' + "|".join(_SSG_PREFIXES) + ')-[0-9a-f]{8}"$' + "'''" + "]")
    if any(want not in (c["rules"] or "") for c in _ss_calls(helper) + _ss_calls(helper, "second")):
        yield "工具拿到的窄規則不是說好的那一條"
    for miss in ("control", "near"):
        _ss_plan(helper, scanned=1, second={"probe_miss": [miss]})
        if go(*_ss_push(root))[0] != 1:
            yield f"工具漏抓 {miss} 探針也放行"
    _ss_plan(helper, scanned=1, second={"off": -1})
    if go(*_ss_push(root))[0] != 1:
        yield "第二次掃描少報一筆也放行"
    if go(*_ss_push(root), tool=False)[0] != 1:
        yield "工具不在也放行"
    import gzip
    good = gzip.compress(b"inside\n")
    for what, body, want in (("完整", good, 0), ("截斷", good[:-6], 1)):
        arc = _ss_repo(_ssg_cfg())
        _ss_commit(arc, {"p.bin": body}, "arc")
        _ss_plan(helper, scanned=1)
        rc, out = go(*_ss_push(arc), at=arc)
        if rc != want or (want == 0 and ["0/p.bin"] != [f for c in _ss_calls(helper, "second") for f in c["files"]]):
            yield f"{what}的壓縮檔沒有照說好的處理:{rc} {out[-200:]}"
    merged, _tok, _ok = _ss_merge_repo(True)
    _ss_plan(helper, scanned=0)
    go(*_ss_push(merged), at=merged)
    if [c["replaced"] for c in _ss_calls(helper, "second")] != [[["conf.txt"]]]:
        yield "合併手寫的內容沒有交給工具"
    head = _ss_sha(root)
    if go("--ci", "--diff", f"{head}..{head}")[0] != 1:
        yield "雲端空範圍也放行"


def t_secret_scan_guard_mutations():
    """[S29] 拿掉窄規則、探針、合併提交、壓縮檔的接線,把「沒檢查」改成放行,把窄規則放寬 → 每一種各改壞一次,這組行為都要抓得到;沒改壞的全過。
    改模組的那幾種連主程式記的指紋一起改(存心調鬆的人會這樣做),所以靠的不是指紋對不上。應抓到的錯:守門的接線被拿掉、測試還是綠的。"""
    import hashlib
    from concurrent.futures import ThreadPoolExecutor
    here = Path(GRAPHCTL).parent
    lumos, guard = Path(GRAPHCTL).read_text(encoding="utf-8"), (here / "leak_scan_guard.py").read_text(encoding="utf-8")
    pin = hashlib.sha256(guard.encode()).hexdigest()
    check("★前置★ S29 主程式記的指紋就是這支模組的", lumos.count(pin) == 1, pin)

    def one(spec):
        what, which, old, new = spec
        a, b = lumos, guard
        if which == "lumos":
            a = a.replace(old, new)
        elif which == "guard":
            b = b.replace(old, new)
            a = a.replace(pin, hashlib.sha256(b.encode()).hexdigest())
        d = Path(tempfile.mkdtemp(prefix="gctl-ssg-mut-"))
        (d / "lumos").write_text(a, encoding="utf-8")
        (d / "leak_scan_guard.py").write_text(b, encoding="utf-8")
        broken = _ssg_contract(d, _ss_helper())
        # 沒改的要整組都守住;改壞的有一項沒守住就算抓到,不必把剩下的跑完
        return what, (a, b) != (lumos, guard), [x for x in (next(broken, None),) if x] if which else list(broken)
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, (("沒改", "", "", ""), *_SSG_MUTANTS)))
    check("S29 沒改的 → 全過", rows[0][2] == [], str(rows[0][2]))
    for what, hit, bad in rows[1:]:
        check(f"★前置★ S29 {what}:有改到", hit, what)
        check(f"S29 {what} → 抓得到", bad != [], what)


def t_secret_scan_new_check_message():
    """[S31] 因為探針、合併內容、壓縮檔擋下時,第一行就講是新增的哪一種檢查,訊息裡講為什麼以前會過、怎麼處理;一般命中不提。
    應抓到的錯:別的專案一更新就被擋,訊息只說「沒掃」或「有命中」、不知道是新檢查。"""
    import gzip
    helper = _ss_helper()

    def go(root, **plan):
        _ss_plan(helper, **plan)
        rc, out = _ss_run(root, *_ss_push(root), helper=helper)
        return rc, out, next((ln for ln in out.splitlines() if "擋下" in ln), "")
    root = _ss_repo("block")
    c = _ss_commit(root, {"a.txt": "a\n"}, "a")
    rc, out, first = go(root, scanned=1, second={"probe_miss": ["control"]})
    check("S31 第一行講是探針檢查、不是找到金鑰", rc == 1 and "探針檢查" in first and "不是找到金鑰" in first, first)
    check("S31 講這是新加的、以前為什麼會過、怎麼處理", "以前" in out and "gitleaks" in first and "8.30.1" in out, out[-600:])
    rc, out, first = go(root, scanned=1, hits=[_ss_hit(c, "a.txt", 1)])
    check("S31 ★對照★ 一般命中 → 不提新增的檢查", rc == 1 and "新增的檢查" not in out, first)
    merged, _tok, _ok = _ss_merge_repo(True)
    rc, out, first = go(merged, scanned=0, second={"merge_hits": [_ss_hit("", "conf.txt", 1)]})
    check("S31 合併內容 → 第一行講是合併內容檢查、以前不看", rc == 1 and "合併內容檢查" in first and "新增的檢查" in first and "以前不看" in first, first)
    for what, body, word in (("裡面有命中", gzip.compress(b"k\n"), "在壓縮檔裡面"), ("打不開", gzip.compress(b"k\n")[:-5], "沒找到金鑰,是打不開")):
        root = _ss_repo("block")
        _ss_commit(root, {"p.gz": body}, "p")
        rc, out, first = go(root, scanned=1, second={"hits": [_ss_hit("", "p", 1)]})
        check(f"S31 壓縮檔{what} → 第一行講是壓縮檔檢查、哪一種", rc == 1 and "壓縮檔檢查" in first and word in first and "以前不看" in first, first)
        if what == "打不開":
            check("S31 打不開的出路講明要改寫那筆提交、只再加一筆沒有用", "改寫成放完整" in first and "再加一筆" in first, first)


def t_secret_scan_old_tool_blocks():
    """[S32] 工具抓得到對照與貼邊,但把 8 個字的正常編號也報出來(認不得窄規則)→ 1、講要升級、實跑過的是 8.30.1。
    應抓到的錯:舊版工具不認得規則,每個人的帳本都被當成金鑰、卻叫人去放行。"""
    root, helper = _ss_repo("block"), _ss_helper()
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _ss_plan(helper, scanned=1, second={"probe_old": True})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S32 離開碼 1、講工具太舊、升級、8.30.1", rc == 1 and "工具太舊" in out and "升級" in out and "8.30.1" in out, f"{rc} {out[-400:]}")


def t_secret_scan_module_missing():
    """[S34] 新模組不在或內容對不上:開了閘的專案推送離開碼 1、講再跑一次 lumos update;沒開閘的專案照過;記一筆事件照常。
    應抓到的錯:模組壞掉變成放行,或連記帳都記不了。"""
    import subprocess as sp
    helper = _ss_helper()
    for what, body in (("不在", None), ("內容對不上", "x = 1\n")):
        d = Path(tempfile.mkdtemp(prefix="gctl-ssg-miss-"))
        (d / "lumos").write_bytes(Path(GRAPHCTL).read_bytes())
        if body:
            (d / "leak_scan_guard.py").write_text(body, encoding="utf-8")
        for gate, want in (("block", 1), ("off", 0)):
            root = _ss_repo(gate)
            _ss_commit(root, {"a.txt": "a\n"}, "a")
            _ss_plan(helper, scanned=1)
            r = sp.run([sys.executable, str(d / "lumos"), "secret-scan", *_ss_push(root), "--repo", str(root)], capture_output=True, text=True,
                       env=_ss_env(helper), cwd=str(root))
            out = r.stdout + r.stderr
            check(f"S34 模組{what}、閘 {gate} → {want}", r.returncode == want and ("lumos update" in out) == (want == 1), f"{r.returncode} {out[-300:]}")
        r = sp.run([sys.executable, "-c", "import importlib.util as u, importlib.machinery as k, sys\n"
                    "l = k.SourceFileLoader('m', sys.argv[1]); m = u.module_from_spec(u.spec_from_loader('m', l)); l.exec_module(m)\nprint(m._event_id('FCHK'))",
                    str(d / "lumos")], capture_output=True, text=True)
        check(f"S34 模組{what} → 產生編號照常", re.fullmatch("FCHK-[0-9a-f]{8}\n", r.stdout) is not None, r.stderr[-300:])


def t_record_id_legacy_waived_once():
    """[S35] 5 MiB 的帳本(超過單檔讀取上限)裡兩筆舊格式編號被報:兩筆都算得出指紋;只放行一筆 → 還剩 1 筆、照擋;兩筆都放行 → 0。
    同一行內容在小檔裡算出來的指紋相同(算法沒變,舊的放行照樣有效)。應抓到的錯:大檔算不出指紋、放行不了,那條分支永遠推不出去。"""
    m = _load_lumos_module()
    old = [_ssg_row("token", _ssg_hex(32)) for _ in range(2)]
    pad = _ssg_row("note", "x" * 1000)
    n = 5 * 1024 * 1024 // len(pad)
    fps = {}
    for what, k in (("大檔", n), ("小檔", 1)):
        root, helper = _ss_repo("block"), _ss_helper()
        c = _ss_commit(root, {"led.jsonl": pad * k + old[0] + pad * k + old[1]}, "ledger")
        size = (root / "led.jsonl").stat().st_size
        check(f"★前置★ S35 {what}的大小", (size > m._SS_FILE_MAX) == (what == "大檔"), str(size))
        _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "led.jsonl", k + 1, rule="generic-api-key"), _ss_hit(c, "led.jsonl", 2 * k + 2, rule="generic-api-key")])
        rc, out = _ss_run(root, *_ss_push(root), helper=helper)
        fps[what] = _ss_fps(out)
        check(f"S35 {what}:擋、兩筆都有指紋", rc == 1 and len(fps[what]) == 2 and "算不出指紋" not in out, f"{rc} {out[-400:]}")
        for i, want in ((0, 1), (1, 0)):
            wrc, wout = _ss_waive(root, fps[what][i], rule="generic-api-key", file_rel="led.jsonl", note="上線前的舊格式審查編號")
            check(f"★前置★ S35 {what}:第 {i + 1} 筆放行成功", wrc == 0, wout[-300:])
            rc, out = _ss_run(root, *_ss_push(root), helper=helper)
            check(f"S35 {what}:放行 {i + 1} 筆 → {'還有 1 筆、照擋' if want else '過'}", rc == want and ("有 1 筆命中" in out) == bool(want), f"{rc} {out[-300:]}")
    check("S35 大檔與小檔同一行的指紋相同", fps["大檔"] == fps["小檔"], str(fps))


def t_cloud_run_skipped_names_ok():
    """[S36] 雲端試跑:改動只有一支乾淨的 svg(工具會照檔名略過)→ 照送,因為另有一份中性檔名的照樣掃過;svg 裡有假金鑰 → 擋;看不到的其他種類照舊不送。
    應抓到的錯:多了檔名探針之後,任何含圖片或鎖定檔的改動都送不出去。"""
    import json as _j
    m = _cr_mod()
    base = {"status": "scanned", "hits": [], "waived_hits": []}
    m.judge_scan(_j.dumps({**base, "unseen": {"utf16": 0, "skipped_name": 3}}), {})
    kind, e = _ss_mut_raises(lambda: m.judge_scan(_j.dumps({**base, "unseen": {"utf16": 1, "skipped_name": 3}}), {}))
    check("S36 有別種看不到的 → 照舊不送、筆數不含照檔名略過的", kind == "Stop" and "1 處" in str(e), f"{kind} {e}")
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    for what, body, sent in (("乾淨的 svg", "<svg/>\n", True), ("svg 裡有假金鑰", f"<svg>{_ss_tok()}</svg>\n", False)):
        w = _CrWorld(real_scan=True)
        w.write("a.svg", body)
        rc, say = w.run("send", "--test", "t_add", "--diff", "--include", "a.svg")
        check(f"S36 {what} → {'送' if sent else '不送'}", bool(w.sent()) == sent, f"{rc} {say}")


def t_secret_scan_binary_header_seen():
    """[S37] 檔案開頭像 PDF、執行檔、SQLite、gz、zip,而假的私鑰跨好幾行、只換掉中間一行 → 照報,行號不偏。真工具。
    應抓到的錯:工具看資料夾時照開頭的位元組整支跳過、又不出聲;墊了一行之後行號多 1。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    key = _ss_pem(20)
    lines = key.splitlines(keepends=True)
    before = "".join([lines[0], "PLACEHOLDER\n", lines[-1]])
    for what, head in (("PDF", b"%PDF-1.7\n"), ("執行檔", b"\x7fELF\x02\x01\x01\n"), ("SQLite", b"SQLite format 3\x00\n"), ("gz", b"\x1f\x8b\x08\n"), ("zip", b"PK\x03\x04\n")):
        root = _ss_repo("block")
        pre = head + b"a\nb\nc\n"
        _ss_commit(root, {"doc": pre + before.encode()}, "placeholder")
        _nh_git(root, "push", "-q", "origin", "feat")
        _ss_commit(root, {"doc": pre + key.encode()}, "swap body")
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        hl = [ln for ln in _ss_hit_lines(out) if "private-key" in ln]
        check(f"S37 {what} 開頭 → 擋、行號從第 5 行開始", rc == 1 and len(hl) == 1 and "第 5 到 " in hl[0], f"{rc} {out[-400:]}")


def t_secret_scan_probe_values_real_tool():
    """[S38] 真 gitleaks 跑全部探針值:對照與五個貼邊有沒有窄規則都報;正常編號沒有窄規則時報、有就不報。編號只用 CANARY 前綴。
    應抓到的錯:選到工具本來就不報的值(SPEC 開頭的從不報),每次推送都被擋,或正常編號那支探針永遠驗不到東西。"""
    g = _ssg_mod()
    probes = list(g._probes())
    check("S38 編號類的探針都是 CANARY", all('"CANARY-' in body for _p, k, body in probes if k in ("near", "own")), "")
    check("S38 種類與數量:對照 1、正常編號 1、貼邊 5", sorted(k for _p, k, _b in probes) == ["control"] + ["near"] * 5 + ["own"], "")
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    for rules, own in ((None, True), (g.rules_text(), False)):
        for rel, k, body in probes:
            got = bool(_ssg_real_lines(body, rules, rel=rel))
            check(f"S38 {rel}({'有' if rules else '沒有'}窄規則)→ {'報' if (k != 'own' or own) else '不報'}", got == (k != "own" or own), "")
    src = (Path(GRAPHCTL).parent / "leak_scan_guard.py").read_text(encoding="utf-8")
    check("S38 模組自己的原始碼不會被報成金鑰", _ssg_real_lines(src, None, rel="g.py") == set(), "")


def t_secret_scan_archive_kinds():
    """[S17] 認壓縮檔看開頭的位元組,不看副檔名:gz、zip、空的 zip、xz、tar 都認得,一般內容不算;範圍裡有合併與壓縮檔、都乾淨 → 說乾淨、講各看了幾個。
    應抓到的錯:只憑副檔名認,改個名字就不打開;或打開看過了,畫面還說沒看。"""
    import gzip
    helper, root = _ss_helper(), _ss_repo("block")
    _ss_commit(root, {"a.gz": gzip.compress(b"x\n"), "b.dat": gzip.compress(b"y\n"), "c.txt": "c\n"}, "archives")
    _nh_git(root, "checkout", "-q", "-b", "side", "main")
    _ss_commit(root, {"s.txt": "s\n"}, "side")
    _nh_git(root, "checkout", "-q", "feat")
    _nh_git(root, "merge", "-q", "--no-ff", "-m", "m", "side")
    for args in (_ss_push(root), ["--ci", "--diff", "main..HEAD"], ["--diff", "main..HEAD"]):
        _ss_plan(helper, scanned=2)
        rc, out = _ss_run(root, *args, helper=helper)
        two = _ss_calls(helper, "second")
        check(f"S17 {args[0] if args[0] == '--ci' else args[2] if len(args) > 2 else '手動'}:0、乾淨、講看了 1 筆合併與 2 支壓縮檔、裡面的都交給工具",
              rc == 0 and "秘密掃描:乾淨" in out and "1 筆合併手寫的內容也看了" in out and "2 支壓縮檔也打開看了" in out and "還沒看" not in out
              and len(two) == 1 and len(two[0]["files"]) == 2, f"{rc} {two and two[0]['files']} {out}")
    g = _ssg_mod()
    tar = b"a.txt".ljust(257, b"\0") + b"ustar\x0000"
    check("S17 認得 gz、zip、空的 zip、xz、tar;一般內容不算", all(g.is_archive(h) for h in (gzip.compress(b""), b"PK\x03\x04x", b"PK\x05\x06", b"\xfd7zXZ\x00", tar))
          and not any(g.is_archive(h) for h in (b"", b"PK", b"%PDF", b"hello", b"\x89PNG", b"x" * 300)) and len(tar[:g.HEAD_LEN]) == g.HEAD_LEN, "")


def t_secret_scan_tool_manifest_quiet():
    """安裝清單記的「工具檔名: 內容雜湊」每一行,真的掃描工具都不當成金鑰。每個接入的專案更新 lumos 都會提交這支清單,
    檔名帶到 secret、token、key 這類字就會被推送前這道閘自己擋下(2026-12-26 接主線時真的發生過)。
    應抓到的錯:新的工具檔取了帶這類字的名字。"""
    import hashlib
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    m, root = _load_lumos(), _ss_repo("block")
    rows = "\n".join(f' "{r}": "{hashlib.sha256(f"{r}{i}".encode()).hexdigest()}",' for i in range(20) for r in sorted(m._VENDORED_ALL))
    _ss_commit(root, {".lumos/vendored.json": rows + "\n"}, "tools")
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    check("安裝清單每支工具檔各 20 個雜湊 → 一筆都不報", rc == 0 and "乾淨" in out, f"rc={rc} {out[-600:]}")
    _ss_commit(root, {".lumos/other.json": rows.replace("leak_scan_guard", "secret_scan_guard")}, "bad name")
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    check("★對照★ 同一份清單把檔名換回帶 secret 的 → 報得出來(證明這支真的會紅)", rc == 1 and ".lumos/other.json" in out, f"rc={rc} {out[-300:]}")


def t_secret_scan_require_tool_from_base():
    """[S7] 分支在遠端的上一版要求工具在場、這一推改成 false、主線沒設 → 照樣算要求;上一版也沒有才不算。應抓到的錯:只看被推那一版與主線,分兩次推就偷關。"""
    m, root = _load_lumos_module(), _ss_repo("block")
    old = _ss_commit(root, {"a.txt": "a\n"}, "on", cfg=_ssg_cfg())
    new = _ss_commit(root, {"b.txt": "b\n"}, "off", cfg=_ssg_cfg(require=False))
    check("S7 上一版要求 → 算要求", m._ss_settings(str(root), new, old, [], None)["require"] is True, "")
    check("S7 ★對照★ 沒有上一版 → 不算", m._ss_settings(str(root), new, None, [], None)["require"] is False, "")


def t_secret_scan_ask_remote_untrusted():
    """[S20] 問遠端主線:指令失敗時印出來的東西不採用;遠端說的提交本機沒有就不採用;失敗以外、本機也有的才拿來排除。
    應抓到的錯:拿本機沒有的提交去排除(git 直接失敗、每次推送都被擋),或採用失敗指令吐的半截內容。"""
    m, root = _load_lumos_module(), _ss_repo("block")
    head, gone = _ss_sha(root, "HEAD"), "1" * 40

    def ask(rc, text):
        def fake(_argv, tmp, name, _limit, _env):
            f = Path(tmp) / f"{name}.txt"
            f.write_text(text, encoding="utf-8")
            return rc, str(f), str(f)
        m._ss_spawn_wait = fake
        return m._ss_ask_mains(str(root), "origin", 20)
    both = f"{gone}\tHEAD\n{head}\trefs/heads/main\n"
    check("S20 ★對照★ 成功 → 只留本機也有的那一筆", ask(0, both) == [head], "")
    check("S20 失敗 → 什麼都不採用", ask(128, both) == [], "")


def t_secret_scan_unchecked_keeps_answer():
    """[S19] 第一個 ref 因為沒裝工具而沒檢查,問到的遠端主線照樣記進這次推送的狀態;第二個 ref 不再連線問一次。"""
    m, root, asked = _load_lumos_module(), _ssg_stale(), []
    real = m._ss_ask_mains
    m._ss_ask_mains = lambda *a: asked.append(1) or real(*a)
    state = Path(tempfile.mkdtemp(prefix="gctl-ssg-st-")) / "s.json"
    a = _ss_push(root, old="0" * 40)
    rcs = [_ss_inproc(m, root, diff_range=a[1], push_remote="origin", pushed_ref="refs/heads/feat", push_state=str(state))[0] for _ in range(2)]
    check("S19 沒裝工具:兩個 ref 都是沒檢查、只問一次", rcs == [3, 3] and len(asked) == 1, f"{rcs} {asked}")


def t_secret_scan_big_archive_opened():
    """[S17] 超過單檔讀取上限的壓縮檔也打開看:裡面的內容照樣交給工具。應抓到的錯:只看讀進來的小檔,大的壓縮檔沒看也說乾淨。"""
    import gzip
    import os as _os
    m, helper, root = _load_lumos_module(), _ss_helper(), _ss_repo("block")
    body = gzip.compress(_os.urandom(m._SS_FILE_MAX + 100000))
    _ss_commit(root, {"big.gz": body}, "big")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("★前置★ S17 壓縮檔比單檔上限大", len(body) > m._SS_FILE_MAX, str(len(body)))
    check("S17 大壓縮檔 → 打開看了、裡面那一份交給工具", rc == 0 and "1 支壓縮檔也打開看了" in out and [len(c["files"]) for c in _ss_calls(helper, "second")] == [1], f"{rc} {out[-400:]}")


def t_secret_scan_fingerprint_exact_lines():
    """多行命中的指紋只含命中的那幾行:命中後面那一行改了,放行照樣有效;命中的最後一行改了就失效。應抓到的錯:多算或少算一行。"""
    m = _load_lumos_module()

    def key(lines):
        h = {"rule": "r", "file": "f", "start": 2, "end": 3}
        m._ss_key_from_lines(h, lines)
        return h["key"]
    base = key([b"a", b"b", b"c", b"d"])
    check("後面一行改了 → 指紋不變", key([b"a", b"b", b"c", b"X"]) == base, "")
    check("命中的頭一行、最後一行改了 → 指紋變", key([b"a", b"X", b"c", b"d"]) != base and key([b"a", b"b", b"X", b"d"]) != base, "")
    check("前面一行改了 → 指紋不變", key([b"X", b"b", b"c", b"d"]) == base, "")


def t_secret_scan_skipped_line_edges():
    """[S12] 剛好 3 支不講總數、4 支講;符號連結沒有內容可掃,不算進「工具會略過」。"""
    m = _load_lumos_module()
    names = ["a.svg", "b.svg", "c.svg", "d.svg"]
    three, four = m._ss_skipped_line(names[:3], 0, {}), m._ss_skipped_line(names, 0, {})
    check("S12 3 支全列、不講總數;4 支列 3 支、講共 4 支", "共" not in three and three.count(".svg") == 3 and "共 4 支" in four and four.count(".svg") == 3, f"{three} {four}")
    helper, root = _ss_helper(), _ss_repo("block")
    (root / "link.svg").symlink_to("a.txt")
    _nh_git(root, "add", "link.svg")
    _nh_git(root, "commit", "-q", "-m", "link")
    _ss_plan(helper, scanned=1, second={"skip_names": [".svg"]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S12 只有一個符號連結 → 不提醒略過", rc == 0 and "略過" not in out, f"{rc} {out[-300:]}")


def t_secret_scan_ci_internal_error_red():
    """[S23] --ci 時 lumos 自己出錯、又帶了單次略過用的環境變數 → 不是 0(本機那條「出錯就照略過」不適用雲端)。
    專案的時間上限比 300 秒長時照專案的。"""
    m, root, helper = _load_lumos_module(), _ss_repo(_ssg_cfg(budget_sec=900)), _ss_helper()
    c, got = _ss_leak(root)[0], {}
    real = m._ss_scan
    m._ss_scan = lambda _r, ctx, cfg, *_a: got.update(b=cfg["budget"]) or 0
    _ss_inproc(m, root, helper=helper, ci=True, diff_range=f"main..{c}")
    check("S23 專案設 900 秒 → 照 900", got.get("b") == 900, str(got))
    m._ss_scan = real

    def boom(*_a, **_k):
        raise RuntimeError("x")
    m._ss_settings = boom
    skip = {"LUMOS_SKIP_SECRET_SCAN": "1"}
    rc, out = _ss_inproc(m, root, helper=helper, env=skip, ci=True, diff_range=f"main..{c}")
    check("S23 內部出錯加略過 → 雲端不是 0", rc != 0, f"{rc} {out[-300:]}")
    rc, out = _ss_inproc(m, root, helper=helper, env=skip, diff_range=f"main..{c}")
    check("★對照★ S23 同樣情形在本機 → 照略過、0", rc == 0, f"{rc} {out[-300:]}")


def t_secret_scan_unseen_counts():
    """[S12] 檔名太多、沒問到會不會被略過的,也算進「沒看到內容」;已放行的命中不算進帳上那一格(那是看過、放行的,不是沒看)。"""
    import contextlib
    import io
    import json as _j
    m, helper, root = _load_lumos_module(), _ss_helper(), _ss_repo("block")
    c, _tok = _ss_leak(root)
    _ss_commit(root, {f"n{i}.txt": "n\n" for i in range(3)}, "names")
    _ss_plan(helper, scanned=2, hits=[_ss_hit(c, "conf/app.env", 1)])
    push = _ss_push(root)
    fp = _ss_fps(_ss_run(root, *push, helper=helper)[1])[0]
    check("★前置★ 放行成功", _ss_waive(root, fp)[0] == 0, "")
    _ssg_own(m).NAME_MAX = 1
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _ss_inproc(m, root, helper=helper, diff_range=push[1], push_remote="origin", pushed_ref="refs/heads/feat")
    ev = [e for _b, e in _ss_gov(root) if e.get("kind") == "passed"][-1]
    check("S12 4 個檔名只問 1 個 → 帳上 3 項沒看到、放行的 1 筆不算", ev.get("undecided") == 3 and ev.get("waived") == 1, _j.dumps(ev, ensure_ascii=False))


def t_secret_scan_big_file_same_fingerprint():
    """[S35] 超過單檔上限的檔改用一段一段讀,算出的指紋要跟整份讀時一模一樣:檔尾沒換行、只報開頭一行的私鑰、沒有結尾行的私鑰、兩段交錯、段落從任何地方切開都一樣。
    應抓到的錯:少留幾行,兩把不同的鑰匙算出同一個指紋——放行假的就放過真的。"""
    import contextlib
    import io
    m = _load_lumos_module()
    beg, end = _SS_PEM_BEG.encode(), _SS_PEM_END.encode()
    beg2, end2 = beg.replace(b"RSA", b"EC"), end.replace(b"RSA", b"EC")
    check("★前置★ 兩種標頭真的不同", beg != beg2 and end != end2, f"{beg} {beg2}")
    cases = {"檔尾沒換行": (b"a\nb\nc", [(3, 3)]), "跨行": (b"a\nb\nc\nd\n", [(2, 3)]), "私鑰只報開頭": (b"x\n" + beg + b"\nk1\nk2\n" + end + b"\nz\n", [(2, 2)]),
             "私鑰沒有結尾": (beg + b"\nk1\nk2", [(1, 1)]), "同一行收尾": (beg + b" k " + end + b"\nz\n", [(1, 1)]),
             "兩段交錯": (b"\n".join([beg, b"k1", beg2, b"k2", end, b"k3", end2, b"z", b""]), [(1, 1), (3, 3)]),
             "一段包一段": (b"\n".join([beg, b"k1", beg2, b"k2", end2, b"k3", end, b"z", b""]), [(1, 1), (3, 3)])}
    for what, (body, spans) in cases.items():
        want = {i for s, e in spans for i in range(s, e + 1)}
        got = []
        for size in (1, 7, len(body)):
            pick = m._SsPick(want, {s for s, e in spans if s == e})
            for i in range(0, len(body), size):
                pick.feed(body[i:i + size])
            pick.finish()
            got.append(pick.lines)
        if "z" in body.decode().split("\n"):
            check(f"S35 {what} → 段落收尾之後的行不留(大檔不會整份進記憶體)", all(b"z" not in lines for lines in got), str(got[0])[-80:])
        for s, e in spans:
            keys = set()
            for lines in [body.split(b"\n"), *got]:
                h = {"rule": "r", "file": "f", "start": s, "end": e}
                m._ss_key_from_lines(h, lines)
                keys.add(h.get("key"))
            check(f"S35 {what}(第 {s} 行起)→ 四種讀法同一個指紋", len(keys) == 1 and None not in keys, str(keys))
    oid = "1" * 40

    def read(raw):
        @contextlib.contextmanager
        def stream(*_a, **_k):
            yield io.BytesIO(oid.encode() + raw)
        m._ss_git_stream = stream
        return m._ss_read_big(".", tempfile.mkdtemp(prefix="gctl-ssg-cut-"), [{"oid": oid, "start": 2, "end": 2}], {"order": [oid], "got": {oid: None}}, 9e18)
    got = read(b" blob 3\na\nb\n")
    check("S35 ★對照★ 整支讀完、檔尾沒換行 → 最後一行也在", got[oid].lines == [b"", b"b"], str(got[oid].lines))
    check("S35 讀到一半就斷 → 那支檔當成沒讀到", read(b" blob 100\nshort") == {}, "")
    m._SS_READ_TOTAL = 5
    pick = m._SsPick({1}, set())
    pick.feed(b"123456\n")
    pick.finish()
    check("S35 要留的內容超過總量上限 → 不給行(算不出指紋、照擋)", pick.lines is None, str(pick.lines))


def t_secret_scan_hit_survives_timeout():
    """[S10] 工具已經抓到金鑰,之後任何一步時間用完(讀檔、讀大檔、算指紋)→ 命中照列(block 擋、warn 也印得出來)、講另外沒掃完;
    這次推送的狀態檔記著逾時、不把這一筆當成掃完。應抓到的錯:畫面只剩「逾時」與「整道略過」,照做就把已經抓到的金鑰推上去。"""
    import json as _j
    for gate, want in (("block", 1), ("warn", 0)):
        for what in ("_ss_read_blobs", "_ss_read_big", "_ss_fingerprints"):
            m, helper, root = _load_lumos_module(), _ss_helper(), _ss_repo(gate)
            c, tok = _ss_leak(root)

            def late(*_a, **_k):
                raise m._SsNotScanned("這一步逾時", timed_out=True)
            setattr(m, what, late)
            state = Path(tempfile.mkdtemp(prefix="gctl-ssg-st-")) / "s.json"
            _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
            rc, out = _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat", push_state=str(state))
            check(f"S10 {gate}、{what} 逾時 → {want}、列出命中、不印本體、講另外沒掃完",
                  rc == want and "conf/app.env" in out and tok not in out and "另外沒掃完" in out and "這一步逾時" in out, f"{rc} {out[-700:]}")
            check(f"S10 {gate}、{what} 逾時 → 講用了幾秒、上限幾秒,出路有調高 budget_sec", "上限 60 秒" in out and "budget_sec 調高" in out, out[-700:])
            st = _j.loads(state.read_text(encoding="utf-8"))
            check(f"S10 {gate}、{what} 逾時 → 狀態檔記著逾時、沒把這一筆當掃完", st["timed_out"] is True and st["tips"] == [], str(st))


def t_secret_scan_odd_file_names():
    """[S12] 檔名不是合法 UTF-8 時工具報告裡的檔名會變樣(用假工具照真的樣子報)→ 照序號對回去:乾淨的照過、會被略過的照列;真的跨行命中也對得回哪一支。
    檔名裡有「..」「.」「.git」或空段的整理成 git 收得下的路徑、照問。應抓到的錯:Linux 上一支舊編碼檔名就讓每次推送都判沒掃;蓋掉使用者的檔。"""
    helper, root = _ss_helper(), _ss_repo("block")
    _ss_commit(root, {"café.txt": "a\n"}, "name")
    _ss_plan(helper, scanned=1, second={"lossy": True})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S12 檔名變樣、內容乾淨 → 0、乾淨", rc == 0 and "秘密掃描:乾淨" in out, f"{rc} {out[-400:]}")
    _ss_plan(helper, scanned=1, second={"lossy": True, "skip_names": [".txt"]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S12 檔名變樣、會被略過 → 照列那一支", rc == 0 and "略過 1 支檔" in out and "caf" in out, f"{rc} {out[-400:]}")
    root = _ss_repo("block")
    _ss_commit(root, {"café.txt": "a\nb\nc\n"}, "one")
    _ss_commit(root, {"café.txt": "a\nB\nc\n"}, "two")
    _ss_plan(helper, scanned=2, second={"lossy": True, "hits": [_ss_hit("", "café.txt", 1, 3, rule="private-key")]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S12 檔名變樣的跨行命中 → 列得出是哪一支、有指紋", rc == 1 and "café.txt" in out and len(_ss_fps(out)) == 1, f"{rc} {out[-600:]}")
    g = _ssg_mod()
    odd = {b"../../../../out.txt": b"_/_/_/_/out.txt", b"./x": b"x", b"a//b": b"a/b", b"/abs.txt": b"abs.txt", b"dots..txt": b"dots..txt", b"a/.git/c": b"a/_/c",
           b"a/.GIT": b"a/_", b"": b"_", b"./": b"_"}
    check("S12 奇怪的檔名 → 整理成收得下的路徑", {k: g.tree_path(k) for k in odd} == odd, str({k: g.tree_path(k) for k in odd}))
    long = b"d/" * 600 + b"x.svg"
    check("S12 太長的留後面那一段(副檔名還在)", len(g.tree_path(long)) <= g.PATH_MAX and g.tree_path(long).endswith(b"/x.svg"), "")
    names = [(repr(k), k) for k in (*odd, long, b'q"uo\\te\n.txt', b"caf\xe9.txt")]
    got = _ssg_batches(g, _ssg_good_tool).finish(names)
    check("S12 真的 git 每一個都收得下、都問到", got == ([], 0), str(got))


def t_secret_scan_hit_survives_any_error():
    """[S10] 工具已經抓到金鑰,之後丟的是作業系統或記憶體的錯(例:磁碟滿)→ 命中照列、講另外沒掃完、block 照擋;一筆命中都沒有 → 判沒掃。
    應抓到的錯:只接自己丟的那一種例外,別的走到最外層,畫面只剩「內部錯誤」與「整道略過」。"""
    for exc in (OSError(28, "No space left on device"), MemoryError()):
        for hit in (True, False):
            m, helper, root = _load_lumos_module(), _ss_helper(), _ss_repo("block")
            c, tok = _ss_leak(root)

            def broken(*_a, _exc=exc, **_k):
                raise _exc
            m._ss_read_big = broken
            _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)] if hit else None)
            rc, out = _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
            name = type(exc).__name__
            check(f"S10 {name}、{'有' if hit else '沒有'}命中 → 1、講內部錯誤、不印本體、不說乾淨",
                  rc == 1 and f"內部錯誤({name})" in out and tok not in out and "秘密掃描:乾淨" not in out, f"{rc} {out[-600:]}")
            check(f"S10 {name} → 有命中才列得出那一筆", ("conf/app.env" in out and "另外沒掃完" in out) is hit, out[-600:])


def t_secret_scan_multiline_bad_flag():
    """[S10] 掃提交那一次跑得好好的,補掃那一次工具才回「不認得旗標」(離開碼 126)→ 一律當沒掃完擋下,不當成沒檢查放行:
    有命中照列而且有指紋;沒有命中、或抓到的都放行過,也擋。應抓到的錯:後面那一步的離開碼把整道變成「沒檢查、不擋」。"""
    for case in ("有命中", "沒有命中", "都放行過"):
        m, helper, root = _load_lumos_module(), _ss_helper(), _ss_repo("block")
        c, tok = _ss_leak(root)
        _ss_plan(helper, scanned=1, hits=None if case == "沒有命中" else [_ss_hit(c, "conf/app.env", 1)])
        real, seen = m._ss_spawn_wait, []

        def spawn(argv, tmp, name, *a, _real=real, _seen=seen, **k):
            if name == "second":
                got = _real(argv, tmp, name, *a, **k)
                _seen.append(got[0])
                return (126, *got[1:])
            return _real(argv, tmp, name, *a, **k)

        def go():
            return _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
        if case == "都放行過":
            key = _ss_fps(go()[1])[0]
            m._lint_waivers_load = lambda _r, k=key: ({k: {}}, None)
            check("S10 ★對照★ 放行過、補掃正常 → 0", go()[0] == 0, "")
        m._ss_spawn_wait = spawn
        rc, out = go()
        check(f"S10 {case}、補掃回 126 → 1、講出離開碼、有命中才列而且有指紋", seen and rc == 1 and "離開碼 126" in out and tok not in out
              and len(_ss_fps(out)) == (case == "有命中") and ("還沒放行" in out) is (case == "有命中"), f"{seen} {rc} {out[-600:]}")


def t_secret_scan_hits_sorted():
    """[S10] 工具回報命中的先後會變(它同時掃好幾筆提交)→ 印出來的清單照檔名、行號排,兩種先後印得一樣。
    應抓到的錯:照工具給的順序印,超過列出上限時每次看到的是不同幾筆。"""
    m, helper, root = _load_lumos_module(), _ss_helper(), _ss_repo("block")
    c = _ss_commit(root, {"b.env": f'k = "{_ss_tok()}"\n', "a.env": f'x\nk = "{_ss_tok()}"\nk = "{_ss_tok()}"\n'}, "leak")
    hits, seen = [_ss_hit(c, "b.env", 1), _ss_hit(c, "a.env", 3), _ss_hit(c, "a.env", 2)], []
    for order in (hits, hits[::-1]):
        _ss_plan(helper, scanned=1, hits=order)
        rc, out = _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
        seen.append(_ss_hit_lines(out))
    check("S10 兩種先後 → 清單相同,照檔名、行號排", seen[0] == seen[1] and [x.split(" 行")[0].split("- ")[1] for x in seen[0]]
          == ["a.env 第 2", "a.env 第 3", "b.env 第 1"], str(seen))
    # 同一檔同一行:兩筆提交各放不同的值(兩個指紋);第三筆把第一個值搬到第 2 行(同一個指紋、兩筆提交、行號不同)
    root, one, two = _ss_repo("block"), _ss_tok(), _ss_tok()
    cs = [_ss_commit(root, {"a.env": t}, f"v{i}") for i, t in enumerate((f'k = "{one}"\n', f'k = "{two}"\n', f'x\nk = "{one}"\n'))]
    hits, seen = [_ss_hit(x, "a.env", n) for x, n in zip(cs, (1, 1, 2))], []
    for order in (hits, hits[::-1], [hits[1], hits[2], hits[0]]):
        _ss_plan(helper, scanned=3, hits=order)
        rc, out = _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
        seen.append(_ss_hit_lines(out))
    check("S10 同檔同行兩個值、其中一個跨兩筆提交 → 三種先後印得一字不差", len(seen[0]) == 2 and seen[0] == seen[1] == seen[2], str(seen))


def t_secret_scan_mixed_keys_exits():
    """[S10] 兩筆命中,一筆算得出指紋、一筆檔名對不上 → 出路照講「照底下的指令放行」,對不上的那筆講不能逐筆放行、不講再推一次就認得。
    應抓到的錯:只要有一筆算不出指紋就說沒有指令可照;或把真的算不出的說成再推一次就好。"""
    m, helper, root = _load_lumos_module(), _ss_helper(), _ss_repo("block")
    c, _tok = _ss_leak(root)
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1), _ss_hit(c, "no/such.file", 1)])
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
    check("S10 一筆有指紋、一筆沒有 → 照講照指令放行、另一筆講不能逐筆放行", rc == 1 and len(_ss_fps(out)) == 1 and "底下的指令放行" in out
          and "不能逐筆放行" in out and "再推一次就認得" not in out, f"{rc} {out[-800:]}")


def t_secret_scan_waived_hit_when_unfinished():
    """[S10] 放行過的命中,這次沒算到指紋就沒掃完 → 照擋,但講明可能是放行過的、處理好原因再推一次;不叫人照不存在的指令放行,也不叫人整道略過。
    ★對照★ 掃得完就認得放行。應抓到的錯:畫面叫人「照下面的指令放行」,下面一條指令都沒有。"""
    m, helper, root = _load_lumos_module(), _ss_helper(), _ss_repo("block")
    c, _tok = _ss_leak(root)

    def go():
        _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
        return _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
    rc, out = go()
    key = _ss_fps(out)[0]
    m._lint_waivers_load = lambda _r: ({key: {}}, None)
    rc, out = go()
    check("S10 ★對照★ 放行過、掃得完 → 0", rc == 0, f"{rc} {out[-500:]}")

    def late(*_a, **_k):
        raise m._SsNotScanned("這一步逾時", timed_out=True)
    m._ss_read_big = late
    rc, out = go()
    check("S10 放行過、沒掃完 → 1、講可能是放行過的、再推一次", rc == 1 and "放行過的" in out and "再推一次" in out, f"{rc} {out[-700:]}")
    check("S10 沒有指令可照時不說「照下面那一筆底下的指令」、那一筆也不叫人整道略過",
          "底下的指令放行" not in out and "出路是改寫掉或這一次整道略過" not in out, out[-700:])


def t_secret_scan_peek_after_fingerprint():
    """[S12] 看沒命中大檔的開頭排在算指紋後面:看開頭把剩下的時間用完,命中照樣有指紋,並照實講後面沒掃完。看開頭時 git 失敗(不是時間到)→ 判沒掃,不說成來不及。
    應抓到的錯:先看開頭,時間用完了命中就沒有放行指令;或把 git 壞掉當成來不及而放行。"""
    m, helper, root = _load_lumos_module(), _ss_helper(), _ss_repo("block")
    big = "x\n" * (m._SS_FILE_MAX // 2 + 10)
    c = _ss_commit(root, {"one.log": big, "two.log": f'k = "{_ss_tok()}"\n' + big}, "big")
    real, spent = m._ss_stream_picks, []

    def go(hits):
        _ss_plan(helper, scanned=1, hits=hits)
        return _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")

    def eats(*x):
        if len(x[2]) == 1 and spent:         # 第二次叫就是看開頭那一次:之後時間都算用完
            m._ss_late = lambda _d: True
            raise m._SsNotScanned("讀大檔時逾時", timed_out=True)
        spent.append(1)
        return real(*x)
    late, m._ss_stream_picks = m._ss_late, eats
    rc, out = go([_ss_hit(c, "two.log", 1)])
    m._ss_late = late
    check("S12 看開頭把時間用完 → 命中照樣有指紋、講另外沒掃完", rc == 1 and len(_ss_fps(out)) == 1 and "另外沒掃完" in out, f"{rc} {out[-600:]}")

    def broken(*x):
        if x[2]:                             # 沒有要讀的那一次照舊不出事:失敗只發生在看開頭
            raise m._SsNotScanned("讀大檔時 git 失敗")
    m._ss_stream_picks = broken
    rc, out = go(None)
    check("S12 看開頭時 git 失敗 → 1、講 git 失敗、不說來不及", rc == 1 and "git 失敗" in out and "來不及看" not in out, f"{rc} {out[-600:]}")


def t_secret_scan_big_heads_bounded():
    """[S12] 沒有命中的大檔只看開頭認不認得是壓縮檔,最多花幾秒:時間到就講「大檔 N 支還沒看」、不說乾淨、也不算逾時;有命中的大檔照樣讀完、算得出指紋。
    應抓到的錯:一次推很多版本的大檔,光為了認壓縮檔就把整次推送判成逾時。"""
    import json as _j
    m, helper, root = _load_lumos_module(), _ss_helper(), _ss_repo("block")
    big = "x\n" * (m._SS_FILE_MAX // 2 + 10)
    c = _ss_commit(root, {"one.log": big, "two.log": f'k = "{_ss_tok()}"\n' + big}, "big")
    m._SS_PEEK_SEC, m._SS_PEEK_SHARE = -1, 0
    state = Path(tempfile.mkdtemp(prefix="gctl-ssg-st-")) / "s.json"

    def go(hits):
        _ss_plan(helper, scanned=1, hits=hits)
        return _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat", push_state=str(state))
    rc, out = go(None)
    check("S12 來不及看開頭 → 0、講大檔 2 支還沒看、不說乾淨", rc == 0 and "大檔 2 支" in out and "秘密掃描:乾淨" not in out, f"{rc} {out[-500:]}")
    check("S12 不算逾時", _j.loads(state.read_text(encoding="utf-8"))["timed_out"] is False, "")
    state.unlink()
    rc, out = go([_ss_hit(c, "two.log", 1)])
    check("S12 有命中的大檔照樣算得出指紋", rc == 1 and len(_ss_fps(out)) == 1 and "另外沒掃完" not in out, f"{rc} {out[-500:]}")
    state.unlink()
    real, asked = m._ss_stream_picks, []
    m._ss_stream_picks = lambda *x: (asked.append(list(x[2])) if x[2] else None) or real(*x)
    go([_ss_hit(c, "two.log", 1)])
    m._ss_stream_picks = real
    check("S12 每支大檔只讀一次", len(asked) == 2 and [len(x) for x in asked] == [1, 1] and asked[0] != asked[1], str(asked))
    m._SS_PEEK_SEC = 60
    state.unlink()
    rc, out = go(None)
    check("S12 ★對照★ 來得及看 → 說乾淨", rc == 0 and "秘密掃描:乾淨" in out, f"{rc} {out[-500:]}")


def t_secret_scan_old_version_says_upgrade():
    """[S32] 比整套實跑過的那一版舊的工具,不管哪一種探針沒過都講「工具太舊、升級」(8.19 認不得規則時漏的是貼邊那一種);
    版本一樣或更新的照講檢查本身壞了。安裝說明不說 8.19.0 就夠。應抓到的錯:叫人重裝同一版,裝完還是擋。"""
    root, helper = _ss_repo("block"), _ss_helper()
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    for ver, old in (("8.19.3", True), ("8.30.0", True), ("8.30.1", False), ("8.31.0", False)):
        for miss in ("control", "near"):
            _ss_plan(helper, scanned=1, version=ver, second={"probe_miss": [miss]})
            rc, out = _ss_run(root, *_ss_push(root), helper=helper)
            check(f"S32 {ver} 漏抓 {miss} → 1、{'講太舊、升級' if old else '講檢查本身壞了'}",
                  rc == 1 and ("工具太舊" in out and "升級" in out and ver in out) == old and ("檢查本身壞了" in out) != old, f"{rc} {out[-400:]}")
    note = _load_lumos_module()._SS_INSTALL_NOTE
    check("S32 安裝說明講得出 8.21.0、不說最低 8.19.0", "8.21.0" in note and "8.19.0" not in note, note)


def t_secret_scan_wide_only_when_whole():
    """[S30] 本機參照過期、問不到遠端主線,但遠端這條分支的舊值本機有 → 只掃舊值之後的,逾時的原因不說「整段歷史都掃」。
    應抓到的錯:同一個畫面一句說只排除了頂端、一句說整段都掃。"""
    m, root = _load_lumos_module(), _ssg_stale()
    _nh_git(root, "remote", "set-url", "origin", str(_ss_bare() / "nope"))
    old = _ss_sha(root, "HEAD~2")
    for what, prev, want in (("舊值本機有", old, False), ("舊值全零", "0" * 40, True)):
        got = m._ss_scope(str(root), _ss_sha(root), remote="origin", pushed_ref="refs/heads/feat", old=prev)
        check(f"S30 {what} → wide 是 {want}", bool(got.get("wide")) is want and any("不拿遠端追蹤分支排除" in n for n in got["notes"]), str(got))
    got = m._ss_scope(str(root), _ss_sha(root), remote="origin", pushed_ref="refs/heads/feat", old="0" * 40, done_tips=[old])
    said = "\n".join(got["notes"])
    check("S30 同一次推送前面掃過一個頂端 → 排除它,而且不說整段歷史都掃、不說沒有東西可排除",
          old in got["args"] and "這次推送前面已經掃過的" in said and "整段歷史" not in said and "沒有東西可排除" not in said and "淺層" not in said and not got["wide"], str(got))
    m._ss_shallow_tips = lambda *_a: [old]
    got = m._ss_scope(str(root), _ss_sha(root), remote="origin", pushed_ref="refs/heads/feat", old="0" * 40)
    said = "\n".join(got["notes"])
    check("S30 只有淺層邊界可排除 → 講淺層邊界、不說前面掃過", "淺層版本庫的邊界" in said and "已經掃過的" not in said and "整段歷史" not in said, str(got))


def t_secret_scan_keeps_user_ssh():
    """[S20] 使用者用 GIT_SSH 指定連線程式(沒設另外兩種)→ 問遠端主線照用它;三種的先後跟 git 一樣:GIT_SSH_COMMAND、core.sshCommand、GIT_SSH。
    應抓到的錯:自己塞的設定蓋掉使用者的,推送連得上、這裡卻問不到,退成整段歷史掃。"""
    m, root, got = _load_lumos_module(), _ss_repo("block"), {}
    import os as _os

    def fake(_argv, tmp, name, _limit, env):
        got["set"] = env[0].get("GIT_SSH_COMMAND")
        return 1, str(Path(tmp) / name), str(Path(tmp) / name)
    m._ss_spawn_wait = fake

    def ask(cfg=None, **env):
        _nh_git(root, "config", "core.sshCommand", cfg) if cfg else _nh_git(root, "config", "--unset", "core.sshCommand")
        saved = {k: _os.environ.pop(k, None) for k in ("GIT_SSH", "GIT_SSH_COMMAND")}
        _os.environ.update(env)
        try:
            m._ss_ask_mains(str(root), "origin", 20)
        finally:
            for k, v in saved.items():
                _os.environ.pop(k, None)
                if v is not None:
                    _os.environ[k] = v
        return got["set"]
    check("S20 只有 GIT_SSH → 不塞自己的、讓 git 用它", ask(GIT_SSH="/x/wrap.sh") is None, str(got))
    check("S20 什麼都沒設 → ssh 加批次模式", ask() == "ssh -oBatchMode=yes", str(got))
    check("S20 core.sshCommand 排在 GIT_SSH 前面", ask("myssh -i k", GIT_SSH="/x/wrap.sh") == "myssh -i k -oBatchMode=yes", str(got))
    check("S20 GIT_SSH_COMMAND 最優先", ask("myssh", GIT_SSH="/x/w", GIT_SSH_COMMAND="top") == "top -oBatchMode=yes", str(got))


def t_secret_scan_ci_no_start():
    """[S23] 雲端那一步沒有可比的起點(起點全零、或主線被強推後本機沒有那一筆)→ 不是 0,訊息講是沒有起點、怎麼處理,不叫人猜範圍寫錯。"""
    root = _ss_repo("block")
    tip = _ss_commit(root, {"a.txt": "a\n"}, "a")
    for what, start in (("全零", "0" * 40), ("本機沒有", "1" * 40)):
        rc, out = _ss_run(root, "--ci", "--diff", f"{start}..{tip}")
        check(f"S23 起點{what} → 不是 0、講沒有可比的起點", rc not in (0, 3) and "沒有可比的起點" in out and "寫錯了" not in out, f"{rc} {out}")


def t_ci_gates_installs_only_gitleaks():
    """[S24] 後盾工作只裝 gitleaks 一支:共用動作的 only 沒給就五支全裝;給 gitleaks 時其他四支都略過。
    應抓到的錯:跟秘密掃描無關的工具下載失敗,把秘密掃描與後面的檢查一起弄紅。"""
    _need_src(".github/workflows/ci.yml", ".github/actions/test-tools/action.yml")
    text, steps, _order = _ci_test_tools_steps()
    for name, body in steps.items():
        want = "      if: inputs.only == ''" + (" || inputs.only == 'gitleaks'" if name.endswith("的 gitleaks") else "")
        check(f"S24 {name} 的條件", [ln[2:] for ln in body.splitlines() if ln.strip().startswith("if:")] == [want], body[:200])
    check("S24 only 沒給就是空字串(全裝)", re.search(r"(?m)^inputs:\n  only:\n(?:    .*\n)*?    default: ''$", text) is not None, text[:500])
    ci = (Path(GRAPHCTL).resolve().parent.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    jobs = _ci_job_steps(ci)
    check("S24 只有後盾工作帶 only: gitleaks", ["only: gitleaks" in jobs[j]["裝測試要用的外部工具"] for j in ("prep", "shards", "gates")] == [False, False, True], "")
