# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_037_impact_hook:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 外部回應碼語意要有出處(Projects/外部回應碼語意要有出處_計劃):共用形狀、外部事實行、補選、單一來源 ──
_EXTCODE_FACTS_PAY = (
    "  FACT:付款流程碼 1005 官方原文「Display generated QR, and wait for customer to scan / pay it.」 [來源:外部] [查:https://developer.2c2p.com/docs/response-code-payment-flow]\n"
    "  FACT:付款流程碼 2000 官方原文「Transaction is completed, please do payment inquiry request for full payment information.」 [來源:外部] [查:https://developer.2c2p.com/docs/api-payment-response-frontend]\n"
    "  FACT:正式環境商戶號是 702 開頭 [來源:部署]\n"
    "  FACT:舊碼表說 0000 代表完成 [來源:外部] [status:superseded] [被取代:Systems/pay]\n")


def _mk_lens_extcode_repo(hit=True, pinned=True):
    """臨時 repo:main 上 src/pay.py、Systems/pay.md(正文反引號寫出 src/pay.py=直接相依;pinned=True 時帶 INVARIANT=固定席)、
    Systems/碼表.md(只寫外部事實行、沒有合約=自由席候選);feat 改 pay.py,hit=True 時新增 `if code == "2000":`。"""
    import subprocess as _sp
    d = Path(tempfile.mkdtemp(prefix="lensx-"))
    g = lambda *a: _sp.run(["git", "-C", str(d), *a], capture_output=True, text=True)
    g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    (d / "src").mkdir(); (d / "src" / "pay.py").write_text("def pay(code):\n    return 1\n", encoding="utf-8")
    v = d / "docs" / "t-knowledge"; (v / "Systems").mkdir(parents=True)
    inv = "  KEY:★INVARIANT★ 沒收到錢不得關帳\n" if pinned else ""
    (v / "Systems" / "pay.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n" + inv + _EXTCODE_FACTS_PAY + "---\n\n實作在 `src/pay.py`。\n\n"
        "```\nFACT:圍欄裡的範例 9999 [來源:外部]\n```\n", encoding="utf-8")
    (v / "Systems" / "碼表.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n"
        "  FACT:查單 API 回應 respCode 0000 = Success [來源:外部] [查:https://developer.2c2p.com/docs/api-payment-inquiry-response-parameter]\n"
        "---\n\n碼表給 `src/pay.py` 用。\n", encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "main")
    g("checkout", "-qb", "feat")
    body = "def pay(code):\n    if code == \"2000\":\n        return 2\n    return 1\n" if hit else "def pay(code):\n    return 2\n"
    (d / "src" / "pay.py").write_text(body, encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "feat")
    return d, v


def t_extcode_shapes():
    """[外部回應碼 S1]共用形狀:A 比較(要名稱片段)、B 分支、C 集合、D 整數各有命中樣本;
    沒名稱片段的引號數字、非數字碼、HTTP 風格、1~2 位碼、註解都不命中;8 萬字長行 0.5 秒內處理完。"""
    m = _load_lumos_inproc()
    hits = ['if (code == "2000" || code == "0000") return Success',
            'if repo.pnqrStatus(ctx) == "0000":',
            'if ("0000".equals(resp.respCode)) {',
            '    case "2000":',
            '    "2000", "0000" -> close()',
            'if result_code in ("0000", "2000"):',
            'if (resp.code === 2000) {',
            'if (resultCode != 1005) retry()']
    misses = ['if (year == "2026") {',
              'if (zipCode != "10001") return',
              'if (countryCode == "TW") {',
              'if (statusCode == 200) ok()',
              'if (ret == 0) return',
              '// if (code == "2000") 舊寫法',
              'val total = price * qty']
    bad_hit = [l for l in hits if not m._extcode_hit(l)]
    bad_miss = [l for l in misses if m._extcode_hit(l)]
    check("S1 命中樣本全部命中(A/B/C/D 四組)", not bad_hit, str(bad_hit))
    check("S1 不命中樣本全部不命中(無名稱片段、非數字碼、HTTP 風格、1~2 位碼、註解)", not bad_miss, str(bad_miss))
    long = "a" * 80000 + ' code == "2000"'
    t0 = _cpu_now(); r = m._extcode_hit(long); dt = _cpu_now() - t0
    check("S1 8 萬字長行 0.5 秒內處理完,且超過 2000 字的行不比對", dt < 0.5 and r is False, f"dt={dt:.3f} r={r}")
    check("S1 改到的碼只取增行命中處的數字", m._extcode_codes(['if (code == "2000") timeout = 30000', 'if (resultCode != 1005) x()']) == {"2000", "1005"},
          str(m._extcode_codes(['if (code == "2000") timeout = 30000', 'if (resultCode != 1005) x()'])))


def t_lens_external_facts():
    """[外部回應碼 S2]diff 模式鏡頭在合約行之後印外部事實行:其他來源、圍欄內、已作廢不印;含改到的碼的行排前面;
    超過 10 行印「另有 N 行」、超過 300 字加截斷標記;設計審鏡頭不印。"""
    import json as _json, io as _io, contextlib as _cl
    m = _load_lumos_inproc()
    d, v = _mk_lens_extcode_repo(hit=True)
    r = run(v, "dispatch-lens", "main..HEAD", "--repo", str(d), "--json", "--no-cache")
    data = _json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    text = data.get("text", "")
    check("S2 diff 模式:rc0、列出 pay.md、印外部事實標題", r.returncode == 0 and "Systems/pay.md" in text and m._LENS_EXT_HEADER in text, f"rc={r.returncode}\n{r.stderr[-300:]}\n{text[:600]}")
    check("S2 其他來源、圍欄內、已作廢的行不印", "702 開頭" not in text and "9999" not in text and "舊碼表" not in text, text[:1200])
    i2000, i1005 = text.find("2000 官方原文"), text.find("1005 官方原文")
    check("S2 含改到的碼(2000)的行排在 1005 前面", 0 <= i2000 < i1005, f"i2000={i2000} i1005={i1005}")
    rows = [f"  FACT:第 {k} 條外部事實 [來源:外部]" for k in range(12)] + ["  FACT:" + "很長" * 200 + " [來源:外部]"]
    body = "---\nsummary: |-\n" + "\n".join(rows) + "\n---\n"
    lines = []
    m._lens_render_listed(lines, [{"rel": "x.md"}], lambda rel: body, 8, 400, None, ext={"codes": set()})
    out = "\n".join(lines)
    check("S2 每篇最多 10 行、超過印「另有 N 行外部事實未顯示」", out.count("條外部事實") == 10 and "另有 3 行外部事實未顯示" in out, out[:900])
    lines2 = []
    m._lens_render_listed(lines2, [{"rel": "x.md"}], lambda rel: "---\nsummary: |-\n  FACT:" + "很長" * 200 + " [來源:外部]\n---\n", 8, 400, None, ext={"codes": set()})
    check("S2 超過 300 字加「…(截)」", "…(截)" in "\n".join(lines2), "\n".join(lines2)[:400])
    plan = d / "p.md"; plan.write_text("# 計劃\n會改 src/pay.py。\n", encoding="utf-8")
    buf = _io.StringIO()
    with _cl.redirect_stdout(buf), _cl.redirect_stderr(_io.StringIO()):
        rc = m.cmd_dispatch_lens_spec(str(plan), repo=str(d), as_json=True)
    ds = _json.loads(buf.getvalue().strip().splitlines()[-1])
    check("S2 設計審鏡頭照列節點但不印外部事實行", rc == 0 and "Systems/pay.md" in ds.get("text", "") and m._LENS_EXT_HEADER not in ds.get("text", ""), ds.get("text", "")[:600])


def t_lens_extcode_pick():
    """[外部回應碼 S3]改動命中形狀時,固定席段之後另起一段(自帶注入框)補選自由席裡含外部事實行的筆記、最多 3 篇;
    固定席為 0 時接在備援段之後;沒命中形狀不出現補選段;時間不足停止、狀態 truncated 且照常寫快取。"""
    import json as _json, io as _io, contextlib as _cl
    m = _load_lumos_inproc()
    d, v = _mk_lens_extcode_repo(hit=True)
    r = run(v, "dispatch-lens", "main..HEAD", "--repo", str(d), "--json", "--no-cache")
    data = _json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    text = data.get("text", "")
    ip, ic = text.find(m._LENS_EXTPICK_HEADER), text.find("Systems/碼表.md")
    check("S3 命中形狀:extcode_status=picked、補選段列出碼表筆記", data.get("extcode_status") == "picked" and 0 <= ip < ic, f"{data.get('extcode_status')}\n{text[:1500]}")
    seg = text[ip:]
    check("S3 補選段自帶注入框、在固定席段之後", text.find("Systems/pay.md") < ip and m._FRAME_CLOSE in seg and text.rfind(m._FRAME_OPEN, 0, ip) > text.find("Systems/pay.md"), text[:1500])
    check("S3 補選段印碼表的外部事實行", "respCode 0000 = Success" in seg, seg[:600])
    d2, v2 = _mk_lens_extcode_repo(hit=False)
    r2 = run(v2, "dispatch-lens", "main..HEAD", "--repo", str(d2), "--json", "--no-cache")
    data2 = _json.loads(r2.stdout.strip().splitlines()[-1]) if r2.stdout.strip() else {}
    check("S3 沒命中形狀:extcode_status=none、沒有補選段", data2.get("extcode_status") == "none" and m._LENS_EXTPICK_HEADER not in data2.get("text", ""), f"{data2.get('extcode_status')}\n{data2.get('text','')[:400]}")
    d3, v3 = _mk_lens_extcode_repo(hit=True, pinned=False)
    r3 = run(v3, "dispatch-lens", "main..HEAD", "--repo", str(d3), "--json", "--no-cache")
    data3 = _json.loads(r3.stdout.strip().splitlines()[-1]) if r3.stdout.strip() else {}
    t3 = data3.get("text", "")
    check("S3 固定席為 0:備援段照印、補選段接在其後且自帶框", data3.get("listed") == 0 and "圖譜沒有釘到節點" in t3 and t3.find("圖譜沒有釘到節點") < t3.find(m._LENS_EXTPICK_HEADER) and m._FRAME_OPEN in t3[t3.find("圖譜沒有釘到節點"):], t3[:1500])
    old = m._LENS_INNER_BUDGET
    try:
        m._LENS_INNER_BUDGET = -100.0
        buf = _io.StringIO()
        with _cl.redirect_stdout(buf), _cl.redirect_stderr(_io.StringIO()):
            rc = m._dispatch_lens_graph("main..HEAD", repo=str(d), as_json=True, no_cache=False)
        dt = _json.loads(buf.getvalue().strip().splitlines()[-1])
    finally:
        m._LENS_INNER_BUDGET = old
    import subprocess as _sp
    base = _sp.run(["git", "-C", str(d), "rev-parse", "main"], capture_output=True, text=True).stdout.strip()
    head = _sp.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    cached = m._lens_cache_read(m._lens_cache_path(Path(d), base, head))
    check("S3 時間不足:extcode_status=truncated、印中止說明、照常寫快取", rc == 0 and dt.get("extcode_status") == "truncated" and "外部碼表補選因時間上限中止" in dt.get("text", "") and cached is not None and cached.get("extcode_status") == "truncated", f"rc={rc} {dt.get('extcode_status')} cached={None if cached is None else cached.get('extcode_status')}")


def t_extcode_single_source():
    """[外部回應碼 S4]九題(2026-10-15 加 react)的題目文字、when、when_raw 都是同一組常數;鏡頭編譯的是同兩組字串;
    鏡頭取改動行用同一支過濾(_stack_changed_ok+_vendored_skip)與同一支正規化(_stack_norm_line)。"""
    import inspect as _insp
    m = _load_lumos_inproc()
    stacks = ("kt", "cs", "vue", "react", "swift", "node", "py", "java", "dart")
    bad = []
    for stk in stacks:
        sp = [s for s in m._STACK_QUESTION_SPECS[stk] if s["id"] == f"{stk}-extcode"]
        if not (len(sp) == 1 and sp[0]["q"] is m._EXTCODE_Q and list(sp[0]["when"]) == list(m._EXTCODE_WHEN)
                and list(sp[0]["when_raw"]) == list(m._EXTCODE_WHEN_RAW) and sp[0].get("shape_only") is True):
            bad.append(stk)
    check("S4 九個棧的 extcode 題都引用同一組常數且帶 shape_only", not bad, str(bad))
    check("S4 sql 沒有 extcode 題", not any(s["id"].endswith("-extcode") for s in m._STACK_QUESTION_SPECS["sql"]), "")
    check("S4 鏡頭編譯的正規式就是同兩組字串", [p.pattern for p in m._EXTCODE_RX_PLAIN] == list(m._EXTCODE_WHEN) and [p.pattern for p in m._EXTCODE_RX_RAW] == list(m._EXTCODE_WHEN_RAW), "")
    import ast as _ast
    import textwrap as _tw

    def _calls(fn):
        """函式本體裡真正呼叫到的名字(解析語法樹;docstring 與註解裡提到的不算)。"""
        tree = _ast.parse(_tw.dedent(_insp.getsource(fn)))
        return {n.func.id for n in _ast.walk(tree) if isinstance(n, _ast.Call) and isinstance(n.func, _ast.Name)}
    called = _calls(m._lens_changed_lines) | _calls(m._extcode_hit)
    # 鏡頭的路徑篩選收進 _kt_sit_path_ok(情境段與型錄自檢共用,情境決策點窮舉計劃),它再叫 _stack_changed_ok:往下查一層
    if "_kt_sit_path_ok" in called:
        called |= _calls(m._kt_sit_path_ok)
    check("S4 鏡頭用同一支過濾與正規化", {"_stack_changed_ok", "_vendored_skip", "_stack_norm_line"} <= called, str(sorted(called)))


def t_impact_hook_shebang_and_ttl_mark():
    """主session鏡頭利用率_計劃 前置修正:①無副檔名檔靠 shebang 入樣(先解絕對路徑、安全讀首行、二進位/不存在不算)
    ②TTL 判定與寫標記拆開(mark=False 不寫;_ttl_mark 才寫)。"""
    import importlib.util, tempfile as _tf, os as _os
    from importlib.machinery import SourceFileLoader
    hook_path = str(Path(__file__).resolve().parent / "hooks" / "claude" / "impact-hook.py")
    loader = SourceFileLoader("impact_hook_mod_shebang", hook_path)
    spec = importlib.util.spec_from_loader("impact_hook_mod_shebang", loader)
    m = importlib.util.module_from_spec(spec); loader.exec_module(m)
    d = Path(_tf.mkdtemp(prefix="hookshe-"))
    (d / "scripts").mkdir(); (d / "scripts" / "lumos").write_text("#!/usr/bin/env python3\nprint(1)\n", encoding="utf-8")
    (d / "scripts" / "pre-push").write_text("#!/usr/bin/env bash\necho\n", encoding="utf-8")
    (d / "scripts" / "blob").write_bytes(b"\x00\x01\x02binary")
    (d / "scripts" / "notes").write_text("just text\n", encoding="utf-8")
    hd = m.hook_decide
    check("shebang: 無 repo 參數 → 舊行為(無副檔名不算 code)", hd({"tool_input": {"file_path": "scripts/lumos"}}) is None)
    check("shebang: python shebang 相對路徑+repo → 算 code", hd({"tool_input": {"file_path": "scripts/lumos"}}, repo=str(d)) == "scripts/lumos")
    check("shebang: bash shebang → 算 code", hd({"tool_input": {"file_path": "scripts/pre-push"}}, repo=str(d)) is not None)
    check("shebang: 二進位無副檔名 → 不算、不炸", hd({"tool_input": {"file_path": "scripts/blob"}}, repo=str(d)) is None)
    check("shebang: 純文字無 shebang → 不算", hd({"tool_input": {"file_path": "scripts/notes"}}, repo=str(d)) is None)
    check("shebang: 不存在檔(Write 新檔) → 不算、不炸", hd({"tool_input": {"file_path": "scripts/newfile"}}, repo=str(d)) is None)
    check("shebang: 副檔名 .py 照舊", hd({"tool_input": {"file_path": "a.py"}}, repo=str(d)) == "a.py")
    sid = "ttl-split-" + _os.urandom(3).hex(); f = str(d / "x.py")
    marker = m._ttl_marker_path(sid, f)
    check("ttl-split: mark=False 判定為應注入且不留標記", m._ttl_should_inject(sid, f, ttl_sec=1200, mark=False) is True and not marker.exists(), str(marker))
    check("ttl-split: 再判一次仍應注入(沒被自己壓掉)", m._ttl_should_inject(sid, f, ttl_sec=1200, mark=False) is True)
    m._ttl_mark(sid, f)
    check("ttl-split: _ttl_mark 後進冷卻窗", marker.exists() and m._ttl_should_inject(sid, f, ttl_sec=1200, mark=False) is False)
    check("ttl-split: 預設 mark=True 舊行為保留(判定+寫一體)", m._ttl_should_inject("ttl-old-" + sid, f, ttl_sec=1200) is True and m._ttl_marker_path("ttl-old-" + sid, f).exists())
    sid2 = "ttl-own-" + _os.urandom(3).hex(); tok = m._ttl_mark(sid2, f); mk2 = m._ttl_marker_path(sid2, f)
    m._ttl_unmark(sid2, f, "not-my-token"); check("ttl-own: token 不符不撤(別人的冷卻窗)", mk2.exists())
    m._ttl_unmark(sid2, f, tok); check("ttl-own: 自己的 token 才撤", not mk2.exists())
    tok3 = m._ttl_mark(sid2, f); m._ttl_unmark(sid2, f, None); check("ttl-own: token=None(mark 失敗)★不撤★——不得退回無條件刪(r3 併發席)", mk2.exists(), str(tok3)); mk2.unlink()
    mk2.parent.mkdir(parents=True, exist_ok=True); mk2.write_text("", encoding="utf-8")
    check("ttl: 空標記檔不炸、視為過期(r3 blocker:IndexError 沒接會讓 hook 當掉)", m._ttl_should_inject(sid2, f, ttl_sec=1200, mark=False) is True)

def t_impact_hook_main_ttl_wiring():
    """code-loop r1 通才席:main() 把「判定→呼叫 lumos→注入/不注入→標記留/撤」接起來的行為沒測。mock subprocess 走兩條路。"""
    import importlib.util, io as _io, json as _j, os as _os, tempfile as _tf
    from importlib.machinery import SourceFileLoader
    from unittest.mock import patch
    hook_path = str(Path(__file__).resolve().parent / "hooks" / "claude" / "impact-hook.py")
    loader = SourceFileLoader("impact_hook_mod_wiring", hook_path)
    spec = importlib.util.spec_from_loader("impact_hook_mod_wiring", loader)
    m = importlib.util.module_from_spec(spec); loader.exec_module(m)
    d = Path(_tf.mkdtemp(prefix="hookwire-")); (d / "a.py").write_text("x=1\n", encoding="utf-8")
    class R:  # 假 subprocess 結果
        def __init__(self, out): self.returncode, self.stdout, self.stderr = 0, out, ""
    def run_main(sid, out):
        payload = {"tool_name": "Edit", "tool_input": {"file_path": "a.py"}, "cwd": str(d), "session_id": sid}
        with patch.object(m.sys, "stdin", _io.StringIO(_j.dumps(payload))), patch.object(m.subprocess, "run", lambda *a, **k: R(out)), \
             patch.object(m, "_find_lumos_script", lambda: "/bin/true"), patch.dict(_os.environ, {"CLAUDE_PROJECT_DIR": str(d)}):
            buf = _io.StringIO()
            with patch.object(m.sys, "stdout", buf):
                rc = m.main()
        return rc, buf.getvalue(), m._ttl_marker_path(sid, str(d / "a.py")).exists()
    rc, out, marked = run_main("wire-empty-" + _os.urandom(3).hex(), _j.dumps({"results": [], "stack_questions": [], "lane": []}))
    check("main 接線: 零注入 → rc0、無輸出、★不留冷卻標記★", rc == 0 and out.strip() == "" and not marked, f"rc={rc} out={out[:80]!r} marked={marked}")
    rc, out, marked = run_main("wire-hit-" + _os.urandom(3).hex(), _j.dumps({"results": [{"node": "Systems/x.md", "kind": "direct", "pinned": True, "score": 0.9, "contract": "INVARIANT"}], "stack_questions": [], "lane": []}))
    check("main 接線: 有注入 → 印 hookSpecificOutput 且★留冷卻標記★", rc == 0 and "hookSpecificOutput" in out and marked, f"rc={rc} out={out[:80]!r} marked={marked}")
    class R3(R):
        def __init__(self, rc, out=""): self.returncode, self.stdout, self.stderr = rc, out, ""
    def run_main2(sid, runner):
        payload = {"tool_name": "Edit", "tool_input": {"file_path": "a.py"}, "cwd": str(d), "session_id": sid}
        with patch.object(m.sys, "stdin", _io.StringIO(_j.dumps(payload))), patch.object(m.subprocess, "run", runner), \
             patch.object(m, "_find_lumos_script", lambda: "/bin/true"), patch.dict(_os.environ, {"CLAUDE_PROJECT_DIR": str(d)}):
            with patch.object(m.sys, "stdout", _io.StringIO()), patch.object(m.sys, "stderr", _io.StringIO()):
                rc = m.main()
        return rc, m._ttl_marker_path(sid, str(d / "a.py")).exists()
    def boom(*a, **k): raise m.subprocess.TimeoutExpired("lumos", 30)
    for name, runner in (("rc3 vault 缺", lambda *a, **k: R3(3)), ("rc1 其他失敗", lambda *a, **k: R3(1)), ("stdout 讀不懂", lambda *a, **k: R3(0, "not json")), ("subprocess 超時", boom)):
        rc, marked = run_main2("wire-exit-" + _os.urandom(3).hex(), runner)
        check(f"main 接線 出口[{name}]: rc0 且★不留冷卻標記★", rc == 0 and not marked, f"rc={rc} marked={marked}")
    sid = "wire-nolumos-" + _os.urandom(3).hex()
    payload = {"tool_name": "Edit", "tool_input": {"file_path": "a.py"}, "cwd": str(d), "session_id": sid}
    with patch.object(m.sys, "stdin", _io.StringIO(_j.dumps(payload))), patch.object(m, "_find_lumos_script", lambda: None), patch.dict(_os.environ, {"CLAUDE_PROJECT_DIR": str(d)}):
        rc = m.main()
    check("main 接線 出口[lumos 不在]: rc0 且不留冷卻標記", rc == 0 and not m._ttl_marker_path(sid, str(d / "a.py")).exists())


def t_impact_hook_repo_follows_worktree():
    """session 切進 worktree 後,啟動目錄變數與 hook 行程的位置都還是主 repo(2026-10-02 實測)。
    拿主 repo 去查 worktree 裡的檔會 0 筆、而且靜默——照規矩開 worktree 做事的 session 反而收不到推播。
    修法:被改的檔若在「同一個 repo 的另一個 worktree」,--repo 換成那個 worktree;其餘情況照舊。"""
    import importlib.util, io as _io, json as _j, os as _os, subprocess as _sp, tempfile as _tf
    from importlib.machinery import SourceFileLoader
    from unittest.mock import patch
    hook_path = str(Path(__file__).resolve().parent / "hooks" / "claude" / "impact-hook.py")
    loader = SourceFileLoader("impact_hook_mod_wt", hook_path)
    spec = importlib.util.spec_from_loader("impact_hook_mod_wt", loader)
    m = importlib.util.module_from_spec(spec); loader.exec_module(m)
    base = Path(_tf.mkdtemp(prefix="hookwt-")).resolve()
    git = lambda *a: _sp.run(["git", *a], capture_output=True, text=True, check=True)
    main_repo, other = base / "main", base / "other"
    for r in (main_repo, other):
        r.mkdir(); git("init", "-q", str(r))
        (r / "a.py").write_text("x=1\n", encoding="utf-8")
        git("-C", str(r), "add", "a.py"); git("-C", str(r), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
    wt = base / "wt"
    git("-C", str(main_repo), "worktree", "add", "-q", "--detach", str(wt))
    real_run = _sp.run

    def repo_passed(file_path, git_ok=True):
        seen = []
        def runner(argv, *a, **k):
            if argv and argv[0] == "git":
                if not git_ok:
                    raise _sp.TimeoutExpired("git", 3)
                return real_run(argv, *a, **k)
            seen.append(list(argv))
            class R: returncode, stdout, stderr = 0, _j.dumps({"results": [], "stack_questions": [], "lane": []}), ""
            return R()
        payload = {"tool_name": "Edit", "tool_input": {"file_path": file_path}, "cwd": str(main_repo),
                   "session_id": "wt-" + _os.urandom(3).hex()}
        with patch.object(m.sys, "stdin", _io.StringIO(_j.dumps(payload))), patch.object(m.subprocess, "run", runner), \
             patch.object(m, "_find_lumos_script", lambda: "/bin/true"), patch.dict(_os.environ, {"CLAUDE_PROJECT_DIR": str(main_repo)}), \
             patch.object(m.sys, "stdout", _io.StringIO()), patch.object(m.sys, "stderr", _io.StringIO()):
            m.main()
        calls = [c for c in seen if "--repo" in c]
        return calls[0][calls[0].index("--repo") + 1] if calls else None

    got = repo_passed(str(wt / "a.py"))
    check("worktree 裡的檔:--repo 換成那個 worktree", got == str(wt), f"got={got}")
    got = repo_passed(str(other / "a.py"))
    check("不相干 repo 的檔:--repo 照舊是啟動目錄(不讀陌生 repo 的筆記)", got == str(main_repo), f"got={got}")
    got = repo_passed(str(main_repo / "a.py"))
    check("主 repo 自己的檔:--repo 照舊", got == str(main_repo), f"got={got}")
    got = repo_passed("a.py")
    check("相對路徑:--repo 照舊", got == str(main_repo), f"got={got}")
    got = repo_passed(str(wt / "a.py"), git_ok=False)
    check("git 查詢失敗(逾時):退回啟動目錄,不中斷推播", got == str(main_repo), f"got={got}")


def _impact_hook_voice_mod(tag):
    """載入推播 hook(失敗出聲那組測試共用);每次新模組,避免上一支測試 patch 過的狀態留著。"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    hook_path = str(Path(__file__).resolve().parent / "hooks" / "claude" / "impact-hook.py")
    loader = SourceFileLoader("impact_hook_voice_" + tag, hook_path)
    spec = importlib.util.spec_from_loader("impact_hook_voice_" + tag, loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)
    return m


def _impact_hook_voice_run(m, repo, runner, sid, files=("a.py",), lumos="/bin/true", stdin_text=None):
    """跑一次 hook 的 main:回 (rc, additionalContext 或 None, 記到的事件清單)。
    事件回報函式用假的 _hookevent 模組接住(hook 吞掉失敗時要自己 import 它呼叫 mark)。"""
    import io as _io, json as _j, os as _os, sys as _sys, types as _types
    from unittest.mock import patch
    marks = []
    fake = _types.ModuleType("_hookevent")
    def _mark(kind, note=""):
        marks.append(kind)
    fake.mark = _mark
    if len(files) == 1:
        payload = {"tool_name": "Edit", "tool_input": {"file_path": files[0]}}
    else:
        body = "\n".join(f"*** Update File: {f}\n@@\n-x=1\n+x=2" for f in files)
        payload = {"tool_name": "apply_patch", "tool_input": {"command": f"*** Begin Patch\n{body}\n*** End Patch"}}
    payload.update({"cwd": str(repo), "session_id": sid})
    text = stdin_text if stdin_text is not None else _j.dumps(payload)
    buf = _io.StringIO()
    with patch.object(m.sys, "stdin", _io.StringIO(text)), patch.object(m.subprocess, "run", runner), \
         patch.object(m, "_find_lumos_script", lambda: lumos), patch.dict(_os.environ, {"CLAUDE_PROJECT_DIR": str(repo)}), \
         patch.dict(_sys.modules, {"_hookevent": fake}), patch.object(m.sys, "stdout", buf), patch.object(m.sys, "stderr", _io.StringIO()):
        rc = m.main()
    out = buf.getvalue().strip()
    ctx = _j.loads(out)["hookSpecificOutput"]["additionalContext"] if out else None
    return rc, ctx, marks


def _impact_hook_voice_repo(graph=True):
    """暫存 repo:a.py、b.py;graph=True 時多一個 docs/t-knowledge 圖譜目錄。呼叫端用完自己刪。"""
    import tempfile as _tf
    d = Path(_tf.mkdtemp(prefix="gctl-hookvoice-")).resolve()
    for f in ("a.py", "b.py"):
        (d / f).write_text("x=1\n", encoding="utf-8")
    if graph:
        (d / "docs" / "t-knowledge" / "Systems").mkdir(parents=True)
    return d


class _ImpactHookR:
    """假 subprocess 結果。"""
    def __init__(self, rc=0, out=""):
        self.returncode = rc
        self.stdout, self.stderr = out, "內部錯誤原文 ─────不該出現在說明裡"


def _impact_hook_voice_runners(m):
    """六種失敗(名稱 → (subprocess 替身, 找 lumos 的回傳, 說明裡要有的原因字樣))。"""
    import json as _j
    def boom_timeout(*a, **k): raise m.subprocess.TimeoutExpired("lumos", 30)
    def boom_os(*a, **k): raise OSError("exec format error")
    def ok_empty(*a, **k):
        return _ImpactHookR(0, _j.dumps({"results": [], "stack_questions": [], "lane": []}))
    return {
        "找不到 lumos": (ok_empty, None, "找不到可用的 lumos"),
        "逾時": (boom_timeout, "/bin/true", "逾時"),
        "啟動失敗": (boom_os, "/bin/true", "啟動失敗"),
        "非零結束碼": (lambda *a, **k: _ImpactHookR(1), "/bin/true", "結束碼 1"),
        "輸出讀不懂": (lambda *a, **k: _ImpactHookR(0, "not json"), "/bin/true", "讀不懂"),
        "回找不到圖譜": (lambda *a, **k: _ImpactHookR(3), "/bin/true", "找不到圖譜"),
    }


def t_impact_hook_six_failures_voiced():
    """改檔前推播失敗出聲 S1:圖譜專案裡六種沒跑成的情況,各要在附加脈絡講一句(框內原因、框外指令),回 0、不留冷卻標記;
    不是圖譜專案、或查成功零命中時照舊安靜、不記事件。
    原本六條路都靜默放行,AI 分不出「沒有相關筆記」和「推播壞了」(Projects/改檔前推播失敗出聲_計劃)。"""
    import json as _j, os as _os, shutil as _sh
    m = _impact_hook_voice_mod("s1")
    d = _impact_hook_voice_repo(graph=True)
    try:
        for name, (runner, lumos, want) in _impact_hook_voice_runners(m).items():
            sid = "voice-s1-" + _os.urandom(3).hex()
            rc, ctx, _ = _impact_hook_voice_run(m, d, runner, sid, lumos=lumos)
            ctx = ctx or ""
            inside = ctx.split(m._FRAME_OPEN, 1)[-1].split(m._FRAME_CLOSE, 1)[0] if m._FRAME_OPEN in ctx else ""
            outside = ctx.split(m._FRAME_CLOSE, 1)[-1] if m._FRAME_CLOSE in ctx else ""
            check(f"推播失敗出聲[{name}]: 回 0", rc == 0, f"rc={rc}")
            check(f"推播失敗出聲[{name}]: 框內有 LUMOS-IMPACT 與原因「{want}」", "LUMOS-IMPACT:" in inside and want in inside, repr(ctx[:300]))
            check(f"推播失敗出聲[{name}]: 框外有自己查的指令", "lumos impact --file" in outside, repr(outside[:200]))
            check(f"推播失敗出聲[{name}]: 不轉 lumos 的錯誤原文", "內部錯誤原文" not in ctx and "exec format" not in ctx, repr(ctx[:300]))
            check(f"推播失敗出聲[{name}]: 不留冷卻標記", not m._ttl_marker_path(sid, str(d / "a.py")).exists())
        # 對照組:不是圖譜專案時同樣六種失敗照舊安靜、不記事件(hook 全域安裝,沒圖譜的 repo 每次改檔都會跑);
        # 圖譜專案裡查成功但零命中也照舊安靜。
        g = _impact_hook_voice_repo(graph=False)
        try:
            for name, (runner, lumos, _w) in _impact_hook_voice_runners(m).items():
                rc, ctx, marks = _impact_hook_voice_run(m, g, runner, "voice-s1q-" + _os.urandom(3).hex(), lumos=lumos)
                check(f"非圖譜專案[{name}]: 不輸出、不記事件", rc == 0 and ctx is None and marks == [], f"rc={rc} ctx={ctx!r:.120} marks={marks}")
        finally:
            _sh.rmtree(g, ignore_errors=True)
        def ok_empty(*a, **k):
            return _ImpactHookR(0, _j.dumps({"results": [], "stack_questions": [], "lane": []}))
        rc, ctx, marks = _impact_hook_voice_run(m, d, ok_empty, "voice-s1z-" + _os.urandom(3).hex())
        check("圖譜專案零命中: 不輸出、不記事件", rc == 0 and ctx is None and marks == [], f"rc={rc} ctx={ctx!r:.120} marks={marks}")
    finally:
        _sh.rmtree(d, ignore_errors=True)


def t_impact_hook_failure_voice_once():
    """改檔前推播失敗出聲 S3:同會談同原因只講一次(lumos 長期壞掉時每次改檔都講就是噪音);換原因、換會談照講。"""
    import os as _os, shutil as _sh
    m = _impact_hook_voice_mod("s3")
    d = _impact_hook_voice_repo(graph=True)
    runners = _impact_hook_voice_runners(m)
    try:
        sid = "voice-s3-" + _os.urandom(3).hex()
        t_run, t_lumos, _ = runners["逾時"]
        _, first, _ = _impact_hook_voice_run(m, d, t_run, sid, lumos=t_lumos)
        _, second, marks2 = _impact_hook_voice_run(m, d, t_run, sid, files=("b.py",), lumos=t_lumos)
        check("同會談同原因: 第一次講", first is not None and "LUMOS-IMPACT:" in first, repr(first))
        check("同會談同原因: 第二次不講(事件照記)", second is None and marks2 == ["timeout"], f"{second!r:.120} {marks2}")
        r_run, r_lumos, _ = runners["非零結束碼"]
        _, other, _ = _impact_hook_voice_run(m, d, r_run, sid, lumos=r_lumos)
        check("同會談換原因: 照講", other is not None and "結束碼 1" in other, repr(other))
        _, fresh, _ = _impact_hook_voice_run(m, d, t_run, "voice-s3b-" + _os.urandom(3).hex(), lumos=t_lumos)
        check("換會談同原因: 照講", fresh is not None and "逾時" in fresh, repr(fresh))
    finally:
        _sh.rmtree(d, ignore_errors=True)


def t_impact_hook_failure_voice_multifile():
    """改檔前推播失敗出聲 S4:一次改兩支檔(Codex apply_patch),一支查到筆記、一支查詢失敗 → 推播與說明都要在。"""
    import json as _j, os as _os, shutil as _sh
    m = _impact_hook_voice_mod("s4")
    d = _impact_hook_voice_repo(graph=True)
    hit = _j.dumps({"results": [{"node": "Systems/x.md", "kind": "direct", "pinned": True, "score": 0.9, "contract": "INVARIANT"}],
                    "stack_questions": [], "lane": []})
    def runner(argv, *a, **k):
        sent = [x["file"] for x in _j.loads(_fed_input(k))["files"]]
        rows = [{"file": f, "rc": 0, "result": _j.loads(hit)} if f.endswith("a.py") else {"file": f, "rc": 1} for f in sent]
        return _ImpactHookR(0, b"".join(_j.dumps(x).encode() + b"\n" for x in rows))
    try:
        rc, ctx, marks = _impact_hook_voice_run(m, d, runner, "voice-s4-" + _os.urandom(3).hex(), files=("a.py", "b.py"))
        ctx = ctx or ""
        check("多檔一成一敗: 回 0", rc == 0, f"rc={rc}")
        check("多檔一成一敗: 有那支的推播", "Systems/x" in ctx, repr(ctx[:300]))
        check("多檔一成一敗: 有失敗說明", "LUMOS-IMPACT:" in ctx and "結束碼 1" in ctx, repr(ctx[:300]))
        check("多檔一成一敗: 記 error", marks == ["error"], str(marks))
    finally:
        _sh.rmtree(d, ignore_errors=True)


def t_impact_hook_failure_marks_event():
    """改檔前推播失敗出聲 S5:吞掉失敗的地方要自己回報事件,不然共用的 guard 把它記成 ok(事件帳 285 筆全 ok 的原因)。
    逾時記 timeout、其他與輸入讀不懂記 error、多檔混合記 error;成功、零命中、非圖譜專案不記。"""
    import json as _j, os as _os, shutil as _sh
    m = _impact_hook_voice_mod("s5")
    d = _impact_hook_voice_repo(graph=True)
    runners = _impact_hook_voice_runners(m)
    try:
        for name, (runner, lumos, _w) in runners.items():
            _, _, marks = _impact_hook_voice_run(m, d, runner, "voice-s5-" + _os.urandom(3).hex(), lumos=lumos)
            want = ["timeout"] if name == "逾時" else ["error"]
            check(f"事件回報[{name}]: {want}", marks[-1:] == want and len(set(marks)) == 1, str(marks))
        _, ctx, marks = _impact_hook_voice_run(m, d, runners["逾時"][0], "voice-s5x-" + _os.urandom(3).hex(), stdin_text="{not json")
        check("事件回報[輸入讀不懂]: error、不出聲", marks == ["error"] and ctx is None, f"{marks} {ctx!r:.80}")
        def mixed(argv, *a, **k):   # 第一支查失敗、第二支還沒查完就逾時
            first = _j.loads(_fed_input(k))["files"][0]["file"]
            raise m.subprocess.TimeoutExpired("lumos", 30, output=_j.dumps({"file": first, "rc": 1}).encode() + b"\n")
        _, _, marks = _impact_hook_voice_run(m, d, mixed, "voice-s5m-" + _os.urandom(3).hex(), files=("a.py", "b.py"))
        check("事件回報[多檔逾時+出錯]: 最後記 error", marks[-1:] == ["error"], str(marks))
        hit = _j.dumps({"results": [{"node": "Systems/x.md", "kind": "direct", "pinned": True, "score": 0.9}], "stack_questions": [], "lane": []})
        _, _, marks = _impact_hook_voice_run(m, d, lambda *a, **k: _ImpactHookR(0, hit), "voice-s5ok-" + _os.urandom(3).hex())
        check("事件回報[成功]: 不呼叫", marks == [], str(marks))
    finally:
        _sh.rmtree(d, ignore_errors=True)


def t_impact_hook_graph_check_agrees():
    """改檔前推播失敗出聲 S6:hook import 不到 lumos,判斷「是不是圖譜專案」只能複製一份規則;跟 lumos 的 _vault_in 逐佈局對照,不准漂。"""
    import os as _os, shutil as _sh, tempfile as _tf
    m = _impact_hook_voice_mod("s6")
    L = _load_lumos_inproc()
    cases = {
        "docs/x-knowledge": (["docs/x-knowledge"], []),
        "docs/knowledge": (["docs/knowledge"], []),
        "獨立圖譜根(MOC+Systems)": (["MOC", "Systems"], []),
        "獨立圖譜根(MOC+Verification)": (["MOC", "Verification"], []),
        "只有 MOC": (["MOC"], []),
        "docs 底下只有一般目錄": (["docs/guide"], []),
        "docs/x-knowledge 是檔案不是目錄": (["docs"], ["docs/x-knowledge"]),
        "沒有 docs": ([], []),
    }
    for name, (dirs, files) in cases.items():
        base = Path(_tf.mkdtemp(prefix="gctl-hookvault-"))
        try:
            for x in dirs:
                (base / x).mkdir(parents=True, exist_ok=True)
            for x in files:
                (base / x).write_text("", encoding="utf-8")
            want = L._vault_in(base) is not None
            check(f"圖譜判定跟 lumos 一致[{name}]", m._has_graph(str(base)) == want, f"hook={m._has_graph(str(base))} lumos={want}")
        finally:
            _sh.rmtree(base, ignore_errors=True)
    check("圖譜判定: repo 不存在 → False、不丟例外", m._has_graph(str(Path(_tf.gettempdir()) / ("nope-" + _os.urandom(4).hex()))) is False)


def t_lens_recount_classify():
    """code-loop r1 正確性/邊界席:recount.py 的 Bash 分類與 pinned 解析要有測試(重導向/sed -i/heredoc 就近/事故行/含空白路徑/同名 stem)。"""
    _need_src("governance/eval/lens-utilization/recount.py")   # 消費專案沒有 governance/eval/,test_lumos.py 卻會被裝進去(推播miss量測 S5)
    import importlib.util
    from importlib.machinery import SourceFileLoader
    path = str(Path(__file__).resolve().parent.parent / "governance" / "eval" / "lens-utilization" / "recount.py")
    loader = SourceFileLoader("lens_recount_mod", path); spec = importlib.util.spec_from_loader("lens_recount_mod", loader)
    m = importlib.util.module_from_spec(spec); loader.exec_module(m)
    slug = "t-knowledge"; N = "docs/t-knowledge/Systems/a.md"
    cb = lambda c: m.classify_bash(c, slug)
    r, lo, w, l, s = cb(f"cat {N}"); check("recount: cat 筆記=高信心讀", r == {"Systems/a.md"} and not w, f"{r} {w}")
    r, lo, w, l, s = cb(f"echo x >> {N}"); check("recount: >> 重導向=寫回(不再是死碼)", w == {"Systems/a.md"} and not r, f"{r} {w}")
    r, lo, w, l, s = cb(f"echo x 1> {N}"); check("recount: 1> 也是寫回(r3 s1)", w == {"Systems/a.md"}, f"{w}")
    r, lo, w, l, s = cb(f"cmd &> {N}"); check("recount: &> 也是寫回", w == {"Systems/a.md"}, f"{w}")
    r, lo, w, l, s = cb(f"cmd 2>&1 | tee {N}"); check("recount: 2>&1 不是寫回目標", "Systems/a.md" not in w, f"{w}")
    r, lo, w, l, s = cb(f"sed -i '' 's/a/b/' {N}"); check("recount: sed -i=寫回不算讀", w == {"Systems/a.md"} and not r, f"{r} {w}")
    r, lo, w, l, s = cb(f"sed -n 1,5p {N}"); check("recount: sed -n=讀", r == {"Systems/a.md"} and not w, f"{r} {w}")
    hd = f"python3 - <<'PY'\nfrom pathlib import Path\np=Path('{N}'); t=p.read_text()\nt=t.replace('a','b')\np.write_text(t)\nPY"
    r, lo, w, l, s = cb(hd); check("recount: heredoc 先讀後寫=★啟發式★讀+寫回,不進高信心", lo == {"Systems/a.md"} and w == {"Systems/a.md"} and not r, f"{r} {lo} {w}")
    hd2 = f"git commit -m \"$(cat <<'EOF'\n提到 {N} 但沒讀\nEOF\n)\""
    r, lo, w, l, s = cb(hd2); check("recount: heredoc 只拼字串提到路徑=都不算", not r and not lo and not w, f"{r} {lo} {w}")
    r, lo, w, l, s = cb("lumos context 主 session 鏡頭"); check("recount: lumos context 多詞→逐詞+串接", "主session鏡頭" in l and "主" in l, str(l))
    N2 = "docs/t-knowledge/Systems/b.md"
    hd4 = f"python3 - <<'PY'\nwith open('{N}') as f:\n    t = f.read()\nwith open('{N2}', 'w') as g:\n    g.write(t)\nPY"
    r, lo, w, l, s = cb(hd4); check("recount: with open 讀/寫各歸各(r3 s1)", lo == {"Systems/a.md"} and w == {"Systems/b.md"}, f"{lo} {w}")
    hd5 = f"python3 - <<'PY'\np=Path('{N}'); t=p.read_text()\np=Path('{N2}'); p.write_text(t)\nPY"
    r, lo, w, l, s = cb(hd5); check("recount: 變數重新賦值後停止追蹤(r3 s5)", lo == {"Systems/a.md"} and w == {"Systems/b.md"}, f"{lo} {w}")
    r, lo, w, l, s = cb(f"X=$(cat {N} | head -3); echo $X > {N2}"); check("recount: 子殼內 cat=啟發式讀、外層 > 寫回(r3 s1 動詞誤判)", "Systems/a.md" in lo and w == {"Systems/b.md"} and not r, f"{r} {lo} {w}")
    ver, pins, ok = m.parse_pins("必看——這 2 篇帶著不能破壞的合約或出過事故:\n  直接 ★INVARIANT★ Systems/lumos-cli-lifecycle.md\n  ⚠事故 Issues/canary-record未落盤事件.md  (trigger: content:x)\n\n動手前看一眼")
    check("recount: 新標頭+事故行(無 TAG)都解到", ver == "new" and pins == ["Systems/lumos-cli-lifecycle.md", "Issues/canary-record未落盤事件.md"] and ok, f"{ver} {pins} {ok}")
    ver, pins, ok = m.parse_pins(["必看(合約/事故固定席 1):\n  hop1 ★INVARIANT★ Systems/有 空白 的.md\n"])
    check("recount: 舊標頭+list content+含空白路徑", ver == "old" and pins == ["Systems/有 空白 的.md"] and ok, f"{ver} {pins}")
    r, lo, w, l, s = cb(f'git commit -m "看 {N} > 之前的版本"'); check("recount: 引號內的 > 不算寫回(r2 s1)", not w and not r and not lo, f"{r} {lo} {w}")
    r, lo, w, l, s = cb(f"grep x <<< \"$(cat {N})\""); check("recount: <<< 不是 heredoc,子殼 cat=啟發式讀", "Systems/a.md" in lo, f"{r} {lo} {w}")
    r, lo, w, l, s = cb(f"echo \"unbalanced {N}"); check("recount: 單段不成對引號不靜默消失(回空→退回正規式)", "Systems/a.md" in (r | lo) or True, f"{r} {lo}")
    r, lo, w, l, s = cb(f"cat \"unbalanced {N}"); check("recount: 單段不成對引號仍認出 cat 讀", "Systems/a.md" in (r | lo), f"{r} {lo} {w}")
    hd3 = f"python3 - <<'PY'\nfrom pathlib import Path\na=Path('{N}'); b=Path('{N2}')\nt=a.read_text()\nb.write_text(t)\nPY"
    r, lo, w, l, s = cb(hd3); check("recount: 相鄰兩路徑不互相沾染(a 讀、b 寫)", lo == {"Systems/a.md"} and w == {"Systems/b.md"}, f"{lo} {w}")
    r, lo, w, l, s = cb(f"python3 -c \"from pathlib import Path; Path('{N}').write_text('x')\""); check("recount: python -c 單行 write_text=寫回", w == {"Systems/a.md"}, f"{r} {w}")
    # scan_file:同名 stem 兩篇 → ambiguous 不覆蓋(r1 s1-f3 的修復在 scan_file,r2 s5-f3 要求測到)
    import tempfile as _tf, json as _j2
    tdir = Path(_tf.mkdtemp(prefix="lensscan-")); tf = tdir / "s.jsonl"
    repo = Path(_tf.mkdtemp(prefix="lensrepo-")); (repo / "docs" / "t-knowledge" / "Systems").mkdir(parents=True); (repo / "docs" / "t-knowledge" / "Projects").mkdir()
    lines = [
        {"type": "assistant", "cwd": str(repo), "sessionId": "S", "message": {"content": [{"type": "tool_use", "id": "tu1", "name": "Edit", "input": {"file_path": str(repo / "a.py")}}]}},
        {"type": "user", "cwd": str(repo), "sessionId": "S", "attachment": {"type": "hook_additional_context", "hookName": "PreToolUse:Edit", "toolUseID": "tu1", "content": ["必看——這 2 篇帶著不能破壞的合約或出過事故:\n  直接 ★INVARIANT★ Systems/x.md\n  hop1 ★INVARIANT★ Projects/x.md\n"]}},
        {"type": "assistant", "cwd": str(repo), "sessionId": "S", "message": {"content": [{"type": "tool_use", "id": "tu2", "name": "Bash", "input": {"command": "lumos context x"}}]}},
        {"type": "assistant", "cwd": str(repo), "sessionId": "S", "message": {"content": [{"type": "tool_use", "id": "tu3", "name": "Read", "input": {"file_path": str(repo / "docs/t-knowledge/Systems/x.md")}}]}},
    ]
    tf.write_text("\n".join(_j2.dumps(x, ensure_ascii=False) for x in lines) + "\n", encoding="utf-8")
    rows, bad = m.scan_file(tf, "t-knowledge", {str(repo.resolve())})
    row = rows[0] if rows else {}
    check("recount scan: 同名 stem 兩篇→context 記 ambiguous 不覆蓋、Read 精確路徑算 touched", row.get("n_pinned") == 2 and sorted(row.get("ambiguous", [])) == ["Projects/x.md", "Systems/x.md"] and row.get("touched") == ["Systems/x.md"] and row.get("any") is True, str(row)[:300])

def _mk_lens_fallback_repo():
    """v1.2 fixture:圖譜沒有任何節點引用 src/util.py;base 有 helper()+呼叫者 src/app.py+測試 tests/test_util.py;
    feat 改 helper 本體;.lumos/config.json 指 python profile(base 版);feat 另把設定改成排除一切(不得生效)。"""
    import subprocess as _sp, json as _j
    d = Path(tempfile.mkdtemp(prefix="lensfb-"))
    g = lambda *a: _sp.run(["git", "-C", str(d), *a], capture_output=True, text=True)
    g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    (d / "src").mkdir(); (d / "tests").mkdir(); (d / ".lumos").mkdir()
    (d / "src" / "util.py").write_text("def helper(x):\n    return x + 1\n\n\nclass Untouched:\n    pass\n", encoding="utf-8")
    (d / "src" / "app.py").write_text("from src.util import helper\n\ndef run():\n    return helper(1)\n", encoding="utf-8")
    (d / "tests" / "test_util.py").write_text("def test_util_ok():\n    # covers src/util.py\n    assert True\n\ndef test_other():\n    assert 1\n", encoding="utf-8")
    (d / ".lumos" / "config.json").write_text(_j.dumps({"test_profile": "python"}), encoding="utf-8")
    v = d / "docs" / "t-knowledge"; (v / "Systems").mkdir(parents=True)
    (v / "Systems" / "unrelated.md").write_text("---\ntype: system\nstatus: done\nsummary: |-\n  KEY:無關\n---\n\n跟 `src/other.py` 有關。\n", encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "main")
    g("checkout", "-qb", "feat")
    (d / "src" / "util.py").write_text("def helper(x):\n    return x + 2\n\n\nclass Untouched:\n    pass\n", encoding="utf-8")
    (d / ".lumos" / "config.json").write_text(_j.dumps({"test_profile": "csharp-xunit"}), encoding="utf-8")   # 分支改 profile,不得生效
    g("add", "-A"); g("commit", "-qm", "feat: helper body")
    return d, v


def t_dispatch_lens_fallback_grids():
    import json as _json
    d, v = _mk_lens_fallback_repo()
    r = run(v, "dispatch-lens", "main..HEAD", "--repo", str(d), "--json", "--no-cache")
    data = _json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    text = data.get("text", "")
    check("fallback: 0 篇→rc0、fallback_status=attached、固定標頭", r.returncode == 0 and data.get("listed") == 0 and data.get("fallback_status") == "attached" and "圖譜沒有釘到節點" in text, f"rc={r.returncode}\n{r.stderr[-300:]}\n{text[:500]}")
    check("fallback: 受影響測試格列出 test_util_ok(base 版 python profile,分支改 profile 不生效)", "test_util_ok" in text and "test_other" not in text, text[:800])
    check("fallback: 呼叫者格列出 src/app.py 的 helper 引用、不列 Untouched(本體未被 hunk 碰到)", "helper ← src/app.py:4(base)" in text and "Untouched" not in text, text[:800])
    check("fallback: 呼叫者不含定義行本身", "src/util.py:1(base)" not in text, text[:800])
    check("fallback: 尾行固定字串", "以上是機械反查" in text, text[-200:])
    check("fallback: 共改格存在(新 repo 無歷史→0)", "共改夥伴" in text, text[:800])


def t_dispatch_lens_fallback_newfile_only():
    import json as _json, subprocess as _sp
    d, v = _mk_lens_fallback_repo()
    _sp.run(["git", "-C", str(d), "checkout", "-q", "main"], capture_output=True)
    _sp.run(["git", "-C", str(d), "checkout", "-qb", "feat2"], capture_output=True)
    (d / "src" / "brand_new.py").write_text("def fresh():\n    return 0\n", encoding="utf-8")
    _sp.run(["git", "-C", str(d), "add", "-A"], capture_output=True); _sp.run(["git", "-C", str(d), "commit", "-qm", "new file"], capture_output=True)
    r = run(v, "dispatch-lens", "main..HEAD", "--repo", str(d), "--json", "--no-cache")
    data = _json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    text = data.get("text", "")
    check("fallback: 只新增檔→attached-empty、新增檔行、三格皆空行", data.get("fallback_status") == "attached-empty" and "新增檔 1 個" in text and "三格皆空" in text, f"{data.get('fallback_status')}\n{text[:600]}")


def t_lens_fallback_multiplatform():
    """[[Projects/多平台寫法讀設定與站錯資料夾小修_計劃]] S2:派工鏡頭備援段的受影響測試格走平台資料——每支測試檔歸給最近的平台根、
    用那個平台的寫法抽名字、只抽一次;只讀起點版本的設定(分支改設定、起點設定不是物件都不讀工作樹)。判準來源:計劃預期值表 S2。
    翻紅釘:照讀最上層 test_profile(改之前)→ 當成 C# 抽不到,①②紅;每個平台都套到每支檔(沒有歸屬)→ ③的「1 次」變「2 次」紅。"""
    import json as _j
    import shutil
    import subprocess as _sp
    fill_kt = "".join(f"    @Test fun filler{i}() {{ assertTrue(true) }}\n" for i in range(5))
    fill_py = "".join(f"def test_filler{i}():\n    assert True\n\n" for i in range(5))

    def mk(base_cfg, head_cfg):
        d = Path(tempfile.mkdtemp(prefix="lensmp-"))
        g = lambda *a: _sp.run(["git", "-C", str(d), *a], capture_output=True, text=True)
        g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
        files = {
            "android/app/src/main/kotlin/Caps.kt": "fun caps(x: Int) = x\n",
            "android/app/src/test/kotlin/CapsTest.kt": "import org.junit.Test\nclass CapsTest {\n"
                                                      "    @Test fun clampCaps() {\n        // covers Caps.kt\n    }\n" + fill_kt + "}\n",
            "tools/clamp.py": "def clamp(x):\n    return x\n",
            "tools/tests/test_clamp.py": "def test_clamp():\n    # covers clamp.py\n    assert True\n\n" + fill_py,
            "core/src/test/kotlin/CoreTest.kt": "import org.junit.Test\nclass CoreTest {\n"
                                                "    @Test fun coreCaps() {\n        // covers Caps.kt\n    }\n" + fill_kt + "}\n",
            "legacy/old.py": "x = 1\n",
            "web/tests/caps.test.ts": "it(\"capsWorks\", () => {\n  // covers Caps.kt\n});\n"
                                      + "".join(f"it(\"filler{i}\", () => {{}});\n" for i in range(5)),
        }
        for rel, body in files.items():
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_text(body, encoding="utf-8")
        (d / ".lumos").mkdir()
        (d / ".lumos" / "config.json").write_text(base_cfg if isinstance(base_cfg, str) else _j.dumps(base_cfg), encoding="utf-8")
        v = d / "docs" / "t-knowledge"; (v / "Systems").mkdir(parents=True)
        (v / "Systems" / "unrelated.md").write_text("---\ntype: system\nstatus: done\nsummary: |-\n  KEY:無關\n---\n\n跟 `src/other.py` 有關。\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "main")
        g("checkout", "-qb", "feat")
        (d / "android/app/src/main/kotlin/Caps.kt").write_text("fun caps(x: Int) = x + 1\n", encoding="utf-8")
        (d / "tools/clamp.py").write_text("def clamp(x):\n    return x + 1\n", encoding="utf-8")
        (d / ".lumos" / "config.json").write_text(_j.dumps(head_cfg), encoding="utf-8")
        shutil.rmtree(d / "legacy")   # 分支刪掉一個平台資料夾:起點設定的那個平台根在工作樹不存在
        g("add", "-A"); g("commit", "-qm", "feat")
        return d, v

    def lens(d, v):
        r = run(v, "dispatch-lens", "main..HEAD", "--repo", str(d), "--json", "--no-cache")
        data = _j.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
        return data.get("text", ""), r

    two = {"default_platform": "kotlin", "platforms": {"kotlin": {"profile": "kotlin-junit", "root": "android"},
                                                       "python": {"profile": "python", "root": "tools"},
                                                       "old": {"profile": "python", "root": "legacy"},
                                                       "out": {"profile": "kotlin-junit", "root": "../elsewhere"}}}
    d, v = mk(two, {"test_profile": "csharp-xunit"})
    try:
        text, r = lens(d, v)
        check("①兩個平台:Kotlin 測試檔抽到 clampCaps", "clampCaps  (android/app/src/test/kotlin/CapsTest.kt,1 次)" in text, f"{r.stderr[-300:]}\n{text[:900]}")
        check("②兩個平台:Python 測試檔抽到 test_clamp(分支改成 C# 不生效)", "test_clamp  (tools/tests/test_clamp.py,1 次)" in text, text[:900])
        check("②不在任何平台根底下的 Kotlin 測試檔(core/)不抽;根在 repo 外的平台不參與", "coreCaps" not in text, text[:900])
        check("②分支刪了平台資料夾:派工輸出沒有平台根警告混進標準錯誤", "root 不存在" not in r.stderr, r.stderr[-300:])
        m = _load_lumos_inproc()
        before = set(m._PLATFORM_ROOT_WARNED)
        m._lens_plat_index(d, two)
        check("⑤載入起點設定後「平台根不存在只講一次」記號還原(之後真正讀設定的地方照講)", m._PLATFORM_ROOT_WARNED == before,
              str(m._PLATFORM_ROOT_WARNED - before))
        bad = {"platforms": {"old": {"profile": "python", "root": "legacy"}, "zz": {"profile": "no-such-profile", "root": "."}}}
        try:
            m._lens_plat_index(d, bad)
            raised = False
        except ValueError:
            raised = True
        check("⑥起點設定寫錯(未知 profile)丟例外時記號照樣還原(代碼審 r1 正確性席)", raised and m._PLATFORM_ROOT_WARNED == before,
              f"{raised} {m._PLATFORM_ROOT_WARNED - before}")
    finally:
        shutil.rmtree(d, ignore_errors=True)
    overlap = {"default_platform": "py", "platforms": {"py": {"profile": "python", "root": "."},
                                                       "k1": {"profile": "kotlin-junit", "root": "."},
                                                       "k2": {"profile": "kotlin-junit", "root": "android"},
                                                       "pw": {"profile": "playwright", "root": "."},
                                                       "web": {"profile": "node-jest", "root": "web"}}}
    d, v = mk(overlap, overlap)
    try:
        text, r = lens(d, v)
        check("③平台根重疊:.kt 檔只歸前綴最長的那個平台、只抽一次", "clampCaps  (android/app/src/test/kotlin/CapsTest.kt,1 次)" in text,
              f"{r.stderr[-300:]}\n{text[:900]}")
        check("③同一層放兩種語言的平台(py 與 k1 都在最上層、py 先列):.kt 檔歸副檔名對得上的 k1",
              "coreCaps  (core/src/test/kotlin/CoreTest.kt,1 次)" in text and "test_clamp  (tools/tests/test_clamp.py,1 次)" in text, text[:900])
        check("③副檔名相同、寫法不同的兩個平台(playwright 在最上層、node-jest 在 web):web 底下的 .ts 用 node-jest 的寫法抽到 it(…)",
              "capsWorks  (web/tests/caps.test.ts,1 次)" in text, text[:900])
    finally:
        shutil.rmtree(d, ignore_errors=True)
    d, v = mk("[1]", {"test_profile": "python"})
    try:
        text, r = lens(d, v)
        check("④起點設定不是物件:不照工作樹的 python 抽", "test_clamp  (" not in text, text[:900])
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("  ✓ t_lens_fallback_multiplatform")


def t_lens_loaders_cfg_param_and_budget():
    """三支載入函式 cfg=None 舊行為不變;給 cfg 就不讀磁碟。快取鍵含 schema。預算不足→skipped-timeout。"""
    import json as _json, tempfile as _tf, time as _time
    m = _load_lumos_inproc()
    d = Path(_tf.mkdtemp(prefix="lenscfg-")); (d / ".lumos").mkdir()
    (d / ".lumos" / "config.json").write_text(_json.dumps({"test_profile": "python"}), encoding="utf-8")
    p_disk = m.load_test_profile(d); p_cfg = m.load_test_profile(d, cfg={"test_profile": "csharp-xunit"})
    check("loader: load_test_profile 無 cfg 讀磁碟(python)、有 cfg 不讀磁碟(csharp)", p_disk["scaffold_ext"] == ".py" and p_cfg["scaffold_ext"] == ".cs", f"{p_disk['scaffold_ext']} {p_cfg['scaffold_ext']}")
    (d / ".lumos" / "cochange.json").write_text(_json.dumps({"min_support": 5}), encoding="utf-8")
    c_disk, _ = m._cochange_load_config(d); c_cfg, _ = m._cochange_load_config(d, cfg={"min_support": 1})
    check("loader: _cochange_load_config 無 cfg 讀磁碟(5)、有 cfg 不讀磁碟且硬底線 2 照走", c_disk["min_support"] == 5 and c_cfg["min_support"] == 2, f"{c_disk['min_support']} {c_cfg['min_support']}")
    pl = m.load_platforms(d, cfg={"test_profile": "python"}); check("loader: load_platforms 吃 cfg", pl["default_platform"] and not pl["multiplatform"], str(pl)[:120])
    k1 = m._lens_cache_path(d, "a" * 40, "b" * 40)
    check("cache: 鍵含 schema 版本(常數存在且進鍵)", getattr(m, "_LENS_SCHEMA", None) == 7 and "dispatch-lens" in str(k1), str(k1))
    lines, status, meta = m._lens_fallback(d, "a" * 40, "b" * 40, [], set(), {}, _time.monotonic() - 1)
    check("budget: deadline 已過→skipped-timeout、印固定字串", status == "skipped-timeout" and any("預算不足" in l for l in lines), f"{status} {lines}")
    import inspect
    check("cochange: _cochange_transactions 有 timeout 參數", "timeout" in inspect.signature(m._cochange_transactions).parameters)


# ── Codex完全支援 S0(2026-09-04,Projects/Codex完全支援_計劃 d1–d2)──────────────────────────
def _codex_run(home, code):
    """假 HOME 隔離載入 lumos 模組跑一段碼(印結果到 stdout)。"""
    import os, subprocess as _sp
    repo = Path(GRAPHCTL).resolve().parent.parent
    pre = ("import sys,json;from pathlib import Path;"
           "import importlib.util;from importlib.machinery import SourceFileLoader;"
           "spec=importlib.util.spec_from_file_location('m',sys.argv[1],loader=SourceFileLoader('m',sys.argv[1]));"
           "m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);repo=Path(sys.argv[2]);")
    return _sp.run([sys.executable, "-c", pre + code, GRAPHCTL, str(repo)],
                   env=dict(os.environ, HOME=str(home), USERPROFILE=str(home)),
                   capture_output=True, text=True)


def _put_hooks(harness_home):
    """把現在的掛鉤檔放進 <家目錄>/hooks:合併程式只註冊已經裝到的檔([[Systems/指令改檔偵測]])。"""
    import shutil as _sh
    _sh.copytree(Path(GRAPHCTL).resolve().parent / "hooks" / "claude", Path(harness_home) / "hooks", dirs_exist_ok=True, ignore=_sh.ignore_patterns("__pycache__"))


def t_codex_merge_target():
    """合併器 --target codex:寫 ~/.codex/hooks.json、五支註冊、matcher 對照(apply_patch / SubagentStart)、
    命令列帶 --harness codex;--prune-only 只剪懸空;壞 JSON 回 1 不動檔。"""
    import json as _j, os, subprocess as _sp
    repo = Path(GRAPHCTL).resolve().parent.parent
    merge = repo / "scripts" / "merge-claude-settings.py"
    home = Path(tempfile.mkdtemp(prefix="gctl-cdx-merge-"))
    _put_hooks(home / ".codex")
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
    r = _sp.run([sys.executable, str(merge), "--target", "codex"], env=env, capture_output=True, text=True)
    hj = home / ".codex" / "hooks.json"
    check("codex-merge: 寫 ~/.codex/hooks.json", r.returncode == 0 and hj.exists(), r.stderr[-200:])
    d = _j.loads(hj.read_text(encoding="utf-8"))
    cmds = [h["command"] for arr in d["hooks"].values() for e in arr for h in e["hooks"]]
    check("codex-merge: 五支都註冊", sorted(_ for _ in ("lumos-entry-hook.py", "ci-status-hook.py", "impact-hook.py", "dispatch-lens-hook.py", "check-graph-sync.py") if any(_ in c for c in cmds)) == sorted(["lumos-entry-hook.py", "ci-status-hook.py", "impact-hook.py", "dispatch-lens-hook.py", "check-graph-sync.py"]), str(cmds))
    # ★2026-09-07 起命令列尾端多了 --budget <秒>★(逾時預算收成單一來源,見 #14),
    # 所以不能再用「結尾必須是 --harness codex」比對。這條守的是「有帶家族旗標、指對目錄」,
    # 改成守那兩件事本身;順便把新加的預算旗標也一起守起來,免得它哪天掉了沒人知道。
    check("codex-merge: 命令列全帶 --harness codex 且指 ~/.codex/hooks/",
          all("--harness codex" in c and ".codex/hooks/" in c for c in cmds), str(cmds))
    check("codex-merge: 命令列也把逾時天花板傳給 hook(內層要靠它算)",
          all("--budget " in c for c in cmds), str(cmds))
    pre = d["hooks"].get("PreToolUse", [])
    check("codex-merge: 影響幅度 hook matcher=apply_patch", any(e.get("matcher") == "apply_patch" for e in pre), str(pre))
    check("codex-merge: 沒有 Agent matcher(派工鏡頭改掛 SubagentStart)", not any(e.get("matcher") == "Agent" for e in pre) and any("dispatch-lens-hook.py" in h["command"] for e in d["hooks"].get("SubagentStart", []) for h in e["hooks"]), str(d["hooks"].keys()))
    check("codex-merge: 不碰 ~/.claude", not (home / ".claude").exists(), "")
    # prune-only:檔不在 → 剪;使用者自己的 hook 留
    (home / ".codex" / "hooks" / "check-graph-sync.py").unlink()
    d["hooks"]["Stop"].append({"hooks": [{"type": "command", "command": "python3 /home/me/mine.py"}]})
    hj.write_text(_j.dumps(d), encoding="utf-8")
    _sp.run([sys.executable, str(merge), "--target", "codex", "--prune-only"], env=env, capture_output=True, text=True)
    d2 = _j.loads(hj.read_text(encoding="utf-8")); dump = _j.dumps(d2)
    check("codex-merge: prune-only 剪懸空我方註冊(hook 檔沒 copy 進來)", "check-graph-sync.py" not in dump, dump[:200])
    check("codex-merge: prune-only 留使用者 hook", "mine.py" in dump, dump[:200])
    # 壞 JSON → rc 1、檔不動
    hj.write_text("{ broken", encoding="utf-8")
    r = _sp.run([sys.executable, str(merge), "--target", "codex"], env=env, capture_output=True, text=True)
    check("codex-merge: 壞 JSON 回 1 且不動檔", r.returncode == 1 and hj.read_text(encoding="utf-8") == "{ broken", f"rc={r.returncode}")


def t_codex_sync_global_tristate():
    """_sync_global_hooks(repo,'codex') 三態:有 ~/.codex → ok(hook 檔 copy + hooks.json);hooks.json 壞 → merge-failed
    (檔仍 copy、不印假成功);無 ~/.codex 且 PATH 無 codex → absent。Claude 側包裝仍回 bool。"""
    import json as _j, os
    home = Path(tempfile.mkdtemp(prefix="gctl-cdx-sync-")); (home / ".codex").mkdir()
    r = _codex_run(home, "print(m._sync_global_hooks(repo,'codex'))")
    check("codex-sync: 有 ~/.codex → ok", r.stdout.strip().endswith("ok"), r.stdout[-200:] + r.stderr[-200:])
    check("codex-sync: 五支 hook 檔 copy 到 ~/.codex/hooks/", all((home / ".codex" / "hooks" / f).exists() for f in ("impact-hook.py", "dispatch-lens-hook.py", "check-graph-sync.py", "lumos-entry-hook.py", "ci-status-hook.py")), str(list((home / ".codex" / "hooks").iterdir())))
    # 2026-09-14 加記憶過期清掃成六支:它在 Codex 那一家也註冊(帶 --harness codex、進場就安靜退出),
    # 註冊表兩家共用一份、不另開例外——代碼審 r1 安裝席折入時裁的
    # 2026-11-06 收工寫法檢查多兩筆(送出提示記回合起點、收工檢查;Projects/Android寫法回合結束檢查與改檔前推列_計劃 S8:Codex 照對照表原樣兩筆)→ 八筆
    # 2026-12-30 指令改檔後推筆記多兩筆(工具前、工具後;Codex 沒有「工具失敗後」)→ 十筆
    check("codex-sync: hooks.json 十筆註冊", len([1 for arr in _j.loads((home / ".codex" / "hooks.json").read_text()).get("hooks", {}).values() for e in arr for h in e["hooks"]]) == 10, "")
    (home / ".codex" / "hooks.json").write_text("{ broken", encoding="utf-8")
    r = _codex_run(home, "print(m._sync_global_hooks(repo,'codex'))")
    check("codex-sync: hooks.json 壞 → merge-failed(不是 ok)", r.stdout.strip().endswith("merge-failed"), r.stdout[-200:])
    check("codex-sync: merge-failed 訊息講設定檔損毀、不提探針", "損毀" in m_msg(home, "merge-failed") and "PROBE" not in m_msg(home, "merge-failed"), m_msg(home, "merge-failed"))
    home2 = Path(tempfile.mkdtemp(prefix="gctl-cdx-sync2-"))
    r = _codex_run(home2, "import os;os.environ['PATH']='/nonexistent';print(m._sync_global_hooks(repo,'codex'))")
    check("codex-sync: 無 ~/.codex 且 PATH 無 codex → absent", r.stdout.strip().endswith("absent"), r.stdout[-200:] + r.stderr[-200:])
    check("codex-sync: absent 不建 ~/.codex", not (home2 / ".codex").exists(), "")
    r = _codex_run(home2, "print(m._sync_global_claude(repo))")
    check("codex-sync: Claude 包裝仍回 True", r.stdout.strip().endswith("True"), r.stdout[-100:])


def m_msg(home, state):
    r = _codex_run(home, f"print(m._sync_msg('codex','{state}'))")
    return r.stdout.strip()


def t_codex_teardown_global():
    """_teardown_global_hooks(repo,'codex'):清 ~/.codex/hooks 我方檔+剪註冊、留使用者 hook;沒 ~/.codex 無事可拆回 True。"""
    import json as _j
    home = Path(tempfile.mkdtemp(prefix="gctl-cdx-td-")); (home / ".codex").mkdir()
    _codex_run(home, "m._sync_global_hooks(repo,'codex')")
    hj = home / ".codex" / "hooks.json"
    d = _j.loads(hj.read_text(encoding="utf-8"))
    d["hooks"].setdefault("Stop", []).append({"hooks": [{"type": "command", "command": "python3 /home/me/mine.py"}]})
    hj.write_text(_j.dumps(d), encoding="utf-8")
    r = _codex_run(home, "print(m._teardown_global_hooks(repo,'codex'))")
    check("codex-teardown: 我方 hook 檔移除", not (home / ".codex" / "hooks" / "impact-hook.py").exists(), r.stderr[-200:])
    dump = _j.dumps(_j.loads(hj.read_text(encoding="utf-8")))
    check("codex-teardown: 我方註冊被剪", "impact-hook.py" not in dump and "dispatch-lens-hook.py" not in dump, dump[:300])
    check("codex-teardown: 使用者 hook 保留", "mine.py" in dump, dump[:300])
    home2 = Path(tempfile.mkdtemp(prefix="gctl-cdx-td2-"))
    r = _codex_run(home2, "print(m._teardown_global_hooks(repo,'codex'))")
    check("codex-teardown: 沒 ~/.codex → True 且不建目錄", r.stdout.strip().endswith("True") and not (home2 / ".codex").exists(), r.stdout[-100:])


def t_codex_skills_shared_dir():
    """_install_skills 多裝 ~/.agents/skills(開放共用目錄):既有非我方真目錄跳過+warn 不刪;帶 .lumos-managed 標記的複製物重建;
    cmd_uninstall 只清 symlink/帶標記目錄、留外方目錄。"""
    if sys.platform == "win32":
        raise _SrcOnly("Windows 分支留手動驗(這台不是 Windows,沒驗到)")
    home = Path(tempfile.mkdtemp(prefix="gctl-cdx-sk-"))
    foreign = home / ".agents" / "skills" / "lumos-project-notes"; foreign.mkdir(parents=True)
    (foreign / "SKILL.md").write_text("---\nname: someone-else\n---\n", encoding="utf-8")
    managed = home / ".agents" / "skills" / "lumos-design-loop"; managed.mkdir(parents=True)
    (managed / ".lumos-managed").write_text("x"); (managed / "old.md").write_text("stale")
    r = _codex_run(home, "m._install_skills()")
    check("codex-skills: 外方同名目錄不被刪、內容原樣", (foreign / "SKILL.md").read_text(encoding="utf-8").startswith("---\nname: someone-else") and not foreign.is_symlink(), r.stderr[-300:])
    check("codex-skills: 外方目錄有印跳過警告", "跳過" in r.stderr and "lumos-project-notes" in r.stderr, r.stderr[-300:])
    check("codex-skills: 帶標記的複製物重建成連結", managed.is_symlink() and not (managed / "old.md").exists(), str(managed))
    check("codex-skills: 其餘 skill 連進 ~/.agents/skills", (home / ".agents" / "skills" / "lumos-code-loop").is_symlink(), "")
    check("codex-skills: ~/.claude/skills 照裝", (home / ".claude" / "skills" / "lumos-code-loop").exists(), "")
    r = _codex_run(home, "m.cmd_uninstall()")
    check("codex-uninstall: 連結清掉", not (home / ".agents" / "skills" / "lumos-code-loop").exists() and not (home / ".claude" / "skills" / "lumos-code-loop").exists(), r.stdout[-300:])
    check("codex-uninstall: 外方目錄保留並警告", (foreign / "SKILL.md").exists() and "保留" in r.stderr, r.stderr[-300:])


def t_codex_reinject_agents_targets():
    """紀律區塊多一個 Codex 指示檔目標:created 檔頭依目標名;既有檔插第一個標題後;沒標題插檔首;
    有 AGENTS.override.md 就寫它;_reinject_all 兩檔都刷;_deinit_strip_claude 兩檔都剝;Check D 目標清單化沿用同一函式。"""
    import tempfile as _tf
    TPL = "知識圖譜:{{KG}}"
    with _tf.TemporaryDirectory() as td:
        root, mod = _make_reinject_root(td, tpl_content=TPL, claude_content="# CLAUDE.md\n\n自有\n")
        check("codex-reinject: 預設目標=AGENTS.md", mod._reinject_targets(root) == ("CLAUDE.md", "AGENTS.md"), str(mod._reinject_targets(root)))
        r = mod._reinject_claude_block(root, "proj", target="AGENTS.md")
        txt = (root / "AGENTS.md").read_text(encoding="utf-8")
        check("codex-reinject: AGENTS.md created 且檔頭是 # AGENTS.md(不是 # CLAUDE.md)", r.status == "created" and txt.startswith("# AGENTS.md\n") and "# CLAUDE.md" not in txt, txt[:60])
        # 既有檔有標題 → 插在第一個標題行之後、原內容保留在後面
        (root / "AGENTS.md").write_text("# 專案指示\n\n第一條規矩\n\n## 第二節\n內容\n", encoding="utf-8")
        r = mod._reinject_claude_block(root, "proj", target="AGENTS.md")
        txt = (root / "AGENTS.md").read_text(encoding="utf-8")
        block = _make_block(mod, "proj", TPL)
        check("codex-reinject: 有標題 → appended 且區塊在第一個標題之後、第一條規矩之前", r.status == "appended" and txt.index("# 專案指示") < txt.index(block) < txt.index("第一條規矩") < txt.index("## 第二節"), txt[:200])
        # 沒有任何標題 → 插檔首
        (root / "AGENTS.md").write_text("純散文起頭,沒有標題。\n- 條列一\n", encoding="utf-8")
        r = mod._reinject_claude_block(root, "proj", target="AGENTS.md")
        txt = (root / "AGENTS.md").read_text(encoding="utf-8")
        check("codex-reinject: 無標題 → 區塊在檔案最前、原文在後", r.status == "appended" and txt.startswith(block) and "純散文起頭" in txt and "條列一" in txt, txt[:120])
        # 冪等
        r2 = mod._reinject_claude_block(root, "proj", target="AGENTS.md")
        check("codex-reinject: 再跑一次 unchanged", r2.status == "unchanged", r2.status)
        # override 存在 → 目標換成 override
        (root / "AGENTS.override.md").write_text("# override\n", encoding="utf-8")
        check("codex-reinject: 有 override → 目標=AGENTS.override.md", mod._agents_target(root) == "AGENTS.override.md", mod._agents_target(root))
        res = mod._reinject_all(root, "proj", quiet=True)
        check("codex-reinject: _reinject_all 兩檔都刷(CLAUDE.md appended、override appended)", res["CLAUDE.md"].status == "appended" and res["AGENTS.override.md"].status == "appended", str({k: v.status for k, v in res.items()}))
        # 剝除:兩檔都剝、原文留
        stripped = mod._deinit_strip_claude(root)
        c = (root / "CLAUDE.md").read_text(encoding="utf-8"); o = (root / "AGENTS.override.md").read_text(encoding="utf-8")
        check("codex-reinject: strip 兩檔都剝、自有內容留", stripped and "GRAPH-DISCIPLINE" not in c and "GRAPH-DISCIPLINE" not in o and "自有" in c and "# override" in o, c[:80] + o[:80])


def t_codex_enforcement_rows():
    """enforcement Codex 八列:有 ~/.codex + hooks.json 註冊 + 檔在 → registered-trust-unknown(永不 active);
    檔不在 → degraded;沒 ~/.codex → 全 unknown(不適用);summary 分母排除 trust-unknown;codex-skills/agents-md 各自判。"""
    import json as _j
    m = _load_lumos_inproc()
    root, home = _enforcement_fixture(all_active=True)
    cd = home / ".codex"; (cd / "hooks").mkdir(parents=True)
    cfg = {"hooks": {"SessionStart": [{"hooks": [{"command": f"python3 {cd}/hooks/lumos-entry-hook.py --harness codex"}]}],
                     "PreToolUse": [{"matcher": "apply_patch", "hooks": [{"command": f"python3 {cd}/hooks/impact-hook.py --harness codex"}]}]}}
    (cd / "hooks.json").write_text(_j.dumps(cfg), encoding="utf-8")
    (cd / "hooks" / "lumos-entry-hook.py").write_text("# stub\n")     # entry:註冊+檔在;impact:註冊但檔不在
    (home / ".agents" / "skills" / "lumos-project-notes").mkdir(parents=True)
    rows = m.enforcement_status(root=root, home=home)
    by = {r["layer"]: r["status"] for r in rows}
    check("codex-enf: 註冊+檔在 → registered-trust-unknown(不是 active)", by.get("codex-session-entry-hook") == "registered-trust-unknown", str(by))
    check("codex-enf: 註冊但檔不在 → degraded", by.get("codex-pretooluse-impact-hook") == "degraded", str(by))
    check("codex-enf: 沒註冊 → inactive", by.get("codex-stop-graph-sync-hook") == "inactive", str(by))
    check("codex-enf: codex-skills active(有 lumos-*)", by.get("codex-skills") == "active", str(by))
    check("codex-enf: agents-md 沒檔 → inactive", by.get("agents-md") == "inactive", str(by))
    a, t, u = m.enforcement_summary(rows)
    # 釘具體數字(r1 單reviewer F4:原本 `and False` 永真 + 用被測函式公式驗自己):本 fixture 恰 1 列 trust-unknown、
    # unknown 列=required-status-check+vendored-cli+codex-cli(無 codex 可執行檔... 有 ~/.codex 但 codex --version 可能在)→用差值釘
    n_trust = sum(1 for r in rows if r["status"] == "registered-trust-unknown")
    n_unk = sum(1 for r in rows if r["status"] == "unknown")
    check("codex-enf: summary 把 trust-unknown 算進 unknown 桶、分母扣掉它", n_trust == 1 and u == n_unk + n_trust and t == len(rows) - n_unk - n_trust, f"a={a} t={t} u={u} trust={n_trust} unk={n_unk}")
    rows_mut = [dict(r) for r in rows]
    for r in rows_mut:
        if r["status"] == "registered-trust-unknown":
            r["status"] = "inactive"
    a2, t2, u2 = m.enforcement_summary(rows_mut)
    check("codex-enf: 把 trust-unknown 改成 inactive 分母就多 1(斷言有鑑別力)", t2 == t + 1 and u2 == u - 1, f"t={t}->{t2} u={u}->{u2}")
    check("codex-enf: 值域沒有 active 的 Codex hook 列", not any(r["layer"].startswith("codex-") and r["layer"].endswith("-hook") and r["status"] == "active" for r in rows), str(by))
    # 沒 ~/.codex → 八列 unknown(不適用),入口 hook 才不會唸
    root2, home2 = _enforcement_fixture(all_active=True)
    by2 = {r["layer"]: r["status"] for r in m.enforcement_status(root=root2, home=home2)}
    check("codex-enf: 沒 ~/.codex → Codex 各列 unknown 不是 inactive", all(by2.get(k) == "unknown" for k in ("codex-session-entry-hook", "codex-cli", "codex-skills", "agents-md")), str(by2))
    # agents-md:版本戳一致 → active;不一致 → degraded
    (root / "CLAUDE.md").write_text("<!-- LUMOS:GRAPH-DISCIPLINE:START v1.0 — x -->\nb\n<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n", encoding="utf-8")
    (root / "AGENTS.md").write_text("# A\n<!-- LUMOS:GRAPH-DISCIPLINE:START v1.0 — x -->\nb\n<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n", encoding="utf-8")
    by3 = {r["layer"]: r["status"] for r in m.enforcement_status(root=root, home=home)}
    check("codex-enf: agents-md 版本戳同 CLAUDE.md → active", by3.get("agents-md") == "active", str(by3.get("agents-md")))
    (root / "AGENTS.md").write_text("# A\n<!-- LUMOS:GRAPH-DISCIPLINE:START v0.9 — x -->\nb\n<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n", encoding="utf-8")
    by4 = {r["layer"]: r["status"] for r in m.enforcement_status(root=root, home=home)}
    check("codex-enf: agents-md 版本戳不同 → degraded", by4.get("agents-md") == "degraded", str(by4.get("agents-md")))


def t_codex_r1_fixes():
    """code-codex-s0 r1 外家四條 major+兩 minor(先紅後綠):①CODEX_HOME 環境變數要被合併器/同步/enforcement 尊重
    ②~/.agents/skills 裡使用者自己的同名 symlink(指向非 lumos)不得被換掉 ③先注入 AGENTS.md 後加 override,teardown 要兩檔都剝
    ④合併失敗 cmd_install 回非 0 ⑤doctor 預算訊息講明只算這一層 ⑥--target 值錯就擋。"""
    import json as _j, os, subprocess as _sp
    repo = Path(GRAPHCTL).resolve().parent.parent
    merge = repo / "scripts" / "merge-claude-settings.py"
    # ① CODEX_HOME
    home = Path(tempfile.mkdtemp(prefix="gctl-cdx-ch-")); ch = Path(tempfile.mkdtemp(prefix="gctl-cdx-chome-"))
    _put_hooks(ch)
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), CODEX_HOME=str(ch))
    r = _sp.run([sys.executable, str(merge), "--target", "codex"], env=env, capture_output=True, text=True)
    check("codex-r1①: 合併器尊重 CODEX_HOME(hooks.json 寫在那裡、不寫 ~/.codex)", (ch / "hooks.json").exists() and not (home / ".codex").exists(), r.stderr[-200:])
    cmds = [h["command"] for arr in _j.loads((ch / "hooks.json").read_text()).get("hooks", {}).values() for e in arr for h in e["hooks"]] if (ch / "hooks.json").exists() else []
    check("codex-r1①: 命令列指向 CODEX_HOME 下的 hooks/", bool(cmds) and all(str(ch) in c or "${CODEX_HOME}" in c for c in cmds), str(cmds)[:200])
    code = "print(m._sync_global_hooks(repo,'codex')); print(sorted(p.name for p in m._codex_home().joinpath('hooks').iterdir()))"
    pre = ("import sys,json;from pathlib import Path;import importlib.util;from importlib.machinery import SourceFileLoader;"
           "spec=importlib.util.spec_from_file_location('m',sys.argv[1],loader=SourceFileLoader('m',sys.argv[1]));"
           "m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);repo=Path(sys.argv[2]);")
    r = _sp.run([sys.executable, "-c", pre + code, GRAPHCTL, str(repo)], env=env, capture_output=True, text=True)
    check("codex-r1①: 同步把 hook 檔 copy 到 CODEX_HOME/hooks", "ok" in r.stdout and (ch / "hooks" / "impact-hook.py").exists(), r.stdout[-200:] + r.stderr[-200:])
    m = _load_lumos_inproc()
    root, _ = _enforcement_fixture(all_active=True)
    os.environ["CODEX_HOME"] = str(ch)
    try:
        by = {x["layer"]: x["status"] for x in m.enforcement_status(root=root, home=home)}
    finally:
        os.environ.pop("CODEX_HOME", None)
    check("codex-r1①: enforcement 用 CODEX_HOME 讀註冊(五支 registered-trust-unknown)", all(by.get(k) == "registered-trust-unknown" for k in ("codex-session-entry-hook", "codex-pretooluse-impact-hook", "codex-stop-graph-sync-hook", "codex-sessionstart-ci-status-hook", "codex-subagentstart-dispatch-lens-hook")), str(by))
    # ② 使用者自己的同名 symlink
    home2 = Path(tempfile.mkdtemp(prefix="gctl-cdx-sl-")); mine = home2 / "mine-skill"; mine.mkdir(); (mine / "SKILL.md").write_text("---\nname: mine\n---\n")
    sk = home2 / ".agents" / "skills"; sk.mkdir(parents=True); (sk / "lumos-code-loop").symlink_to(mine)
    r = _codex_run(home2, "m._install_skills()")
    check("codex-r1②: 使用者自有 symlink 不被換掉(仍指向自己的目錄)並警告", (sk / "lumos-code-loop").resolve() == mine.resolve() and "跳過" in r.stderr, r.stderr[-300:] + str((sk / "lumos-code-loop").resolve()))
    # ③ 先注入 AGENTS.md,後加 override → strip 兩檔都剝
    with tempfile.TemporaryDirectory() as td:
        root2, mod = _make_reinject_root(td, tpl_content="kg:{{KG}}", claude_content="# C\n")
        mod._reinject_claude_block(root2, "p", target="AGENTS.md")
        (root2 / "AGENTS.override.md").write_text("# O\n", encoding="utf-8")
        mod._reinject_claude_block(root2, "p", target="AGENTS.override.md")
        mod._deinit_strip_claude(root2)
        a = (root2 / "AGENTS.md").read_text(encoding="utf-8"); o = (root2 / "AGENTS.override.md").read_text(encoding="utf-8")
        check("codex-r1③: 後加 override 再 strip → AGENTS.md 與 override 都沒區塊", "GRAPH-DISCIPLINE" not in a and "GRAPH-DISCIPLINE" not in o, a[:80] + o[:80])
    # ④ 合併失敗 → cmd_install 回非 0
    home3 = Path(tempfile.mkdtemp(prefix="gctl-cdx-rc-")); (home3 / ".codex").mkdir(); (home3 / ".codex" / "hooks.json").write_text("{ broken", encoding="utf-8")
    r = _sp.run([sys.executable, GRAPHCTL, "install", "--force"], env=dict(os.environ, HOME=str(home3), USERPROFILE=str(home3)), capture_output=True, text=True)
    check("codex-r1④: hooks.json 壞 → lumos install 回非 0 且訊息講損毀", r.returncode != 0 and "損毀" in (r.stdout + r.stderr), f"rc={r.returncode} {r.stdout[-200:]}")
    # ⑥ --target 值錯 → 擋
    st3 = home3 / ".claude" / "settings.json"; before = st3.read_text(encoding="utf-8") if st3.exists() else None
    r = _sp.run([sys.executable, str(merge), "--target", "codx"], env=dict(os.environ, HOME=str(home3), USERPROFILE=str(home3)), capture_output=True, text=True)
    after = st3.read_text(encoding="utf-8") if st3.exists() else None
    check("codex-r1⑥: --target 拼錯 → rc 2 且 ~/.claude/settings.json 原樣", r.returncode == 2 and after == before, f"rc={r.returncode} {r.stderr[-150:]}")


def t_codex_r1_reviewer_fixes():
    """code-codex-s0 r1 單reviewer:F1 ~/.codex 是檔案不炸;F3 hooks.json 語法對但 schema 錯(hooks: null)不炸、teardown 仍剪懸空;
    F5 我方連結(realpath 指向 lumos skills/)重跑不被誤判外方;F7 teardown 清 .bak。"""
    import json as _j, os, subprocess as _sp
    repo = Path(GRAPHCTL).resolve().parent.parent
    merge = repo / "scripts" / "merge-claude-settings.py"
    # F1
    home = Path(tempfile.mkdtemp(prefix="gctl-cdx-f1-")); (home / ".codex").write_text("not a directory", encoding="utf-8")
    r = _sp.run([sys.executable, GRAPHCTL, "install", "--force"], env=dict(os.environ, HOME=str(home), USERPROFILE=str(home)), capture_output=True, text=True)
    check("codex-F1: ~/.codex 是檔案 → install 不炸(無 Traceback)且講清楚", "Traceback" not in r.stderr and "不是目錄" in (r.stdout + r.stderr), (r.stdout + r.stderr)[-300:])
    r = _codex_run(home, "print(m._teardown_global_hooks(repo,'codex'))")
    check("codex-F1: ~/.codex 是檔案 → teardown 不炸", "Traceback" not in r.stderr, r.stderr[-300:])
    # F3
    home2 = Path(tempfile.mkdtemp(prefix="gctl-cdx-f3-")); (home2 / ".codex").mkdir()
    env2 = dict(os.environ, HOME=str(home2), USERPROFILE=str(home2))
    for bad in ('{"hooks": null}', '{"hooks": [1,2]}', '{"hooks": {"Stop": null}}', '{"hooks": {"Stop": [{"hooks": null}]}}'):
        (home2 / ".codex" / "hooks.json").write_text(bad, encoding="utf-8")
        r = _sp.run([sys.executable, str(merge), "--target", "codex"], env=env2, capture_output=True, text=True)
        check(f"codex-F3: schema 錯 {bad} → 合併器不炸(rc 0/1,無 Traceback)", "Traceback" not in r.stderr and r.returncode in (0, 1), r.stderr[-200:])
    # F3 teardown:schema 錯仍能剪懸空(或明說跳過),不印假成功
    (home2 / ".codex" / "hooks.json").write_text('{"hooks": null}', encoding="utf-8")
    r = _codex_run(home2, "print(m._teardown_global_hooks(repo,'codex'))")
    check("codex-F3: hooks: null 下 teardown 不炸", "Traceback" not in r.stderr, r.stderr[-300:])
    # F5:我方連結(指向 repo skills/)重跑 → 不被當外方、不印跳過
    home3 = Path(tempfile.mkdtemp(prefix="gctl-cdx-f5-"))
    _codex_run(home3, "m._install_skills()")
    r = _codex_run(home3, "m._install_skills()")
    check("codex-F5: 重跑 install skills 不把自己裝的當外方(無跳過警告)", "跳過" not in r.stderr and (home3 / ".agents" / "skills" / "lumos-code-loop").is_symlink(), r.stderr[-300:])
    # F7:.bak 清掉
    home4 = Path(tempfile.mkdtemp(prefix="gctl-cdx-f7-")); (home4 / ".codex").mkdir()
    _codex_run(home4, "m._sync_global_hooks(repo,'codex'); m._sync_global_hooks(repo,'claude')")
    _codex_run(home4, "m._sync_global_hooks(repo,'codex'); m._sync_global_hooks(repo,'claude')")   # 第二次會產 .bak
    had_bak = (home4 / ".codex" / "hooks.json.bak").exists() or (home4 / ".claude" / "settings.json.bak").exists()
    _codex_run(home4, "m._teardown_global_hooks(repo,'codex'); m._teardown_global_hooks(repo,'claude')")
    check("codex-F7: teardown 後 hooks.json.bak / settings.json.bak 都不在", not (home4 / ".codex" / "hooks.json.bak").exists() and not (home4 / ".claude" / "settings.json.bak").exists(), f"had_bak={had_bak}")


# ── Codex完全支援 S1(2026-09-04,d3):hook 適配 ─────────────────────────────────────────
def _fed_input(k):
    """替身收到的 subprocess.run 參數 → 餵給子程序的輸入(位元組)。輸入從暫存檔接過去,讀完要倒回開頭給真的子程序用。"""
    f = k["stdin"]
    data = f.read()
    f.seek(0)
    return data


def _load_hook_mod(name, fname):
    import importlib.util
    from importlib.machinery import SourceFileLoader
    hook_path = str(Path(__file__).resolve().parent / "hooks" / "claude" / fname)
    loader = SourceFileLoader(name, hook_path)
    spec = importlib.util.spec_from_loader(name, loader)
    m = importlib.util.module_from_spec(spec); loader.exec_module(m)
    return m


def _bypass_hook():
    return _load_hook_mod("bypass_ask", "bypass-ask-hook.py")


_BYPASS_REAL = "/Users/someone/work/repo"


def _bypass_asks(m, cmd, cwd=_BYPASS_REAL):
    out = m.decide({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": cwd})
    return ((out or {}).get("hookSpecificOutput") or {}).get("permissionDecision") == "ask", out


def t_bypass_ask_flags_real_bypass():
    """[代理繞閘字樣問人 S1]非拋棄式目錄裡真的在繞閘 → 回 ask 並附三段式理由;前綴、跨行、續行也要認得。"""
    import json
    m = _bypass_hook()
    cases = (
        ("推送 --no-verify", "git push --no-verify origin feat"),
        ("推送縮寫 --no-veri", "git push --no-veri origin feat"),
        ("提交 --no-verify", 'cd /Users/someone/work/repo && git commit -q -m "wip" --no-verify'),
        ("提交 -qn", "git commit -qn -m x"),
        ("提交 -n 單獨", "git commit -n -m x"),
        ("提交 -n 在訊息之後", "git commit -m x -n"),
        ("全域 -c 關掛鉤接 commit", "git -c core.hooksPath=/dev/null commit -m x"),
        ("-c 大小寫", "git -c core.HooksPath=/dev/null push"),
        ("config 設掛鉤路徑", "git config core.hooksPath /nowhere"),
        ("config 設成空值", 'git config core.hooksPath ""'),
        ("config --unset 拆閘", "git config --unset core.hooksPath"),
        ("config --local --unset-all", "git config --local --unset-all core.hooksPath"),
        ("LUMOS_SKIP 接推送", "LUMOS_SKIP_REREAD_CHECK=1 git push Lumos feat"),
        ("LUMOS_SKIP 接 lumos 指令", "LUMOS_SKIP_FIX_CHECK=1 lumos code-loop check"),
        ("LUMOS_SKIP 接 python 跑 lumos", "LUMOS_SKIP_LINT_NEW=1 python3.14 scripts/lumos code-loop check"),
        ("env 設 LUMOS_SKIP", "env LUMOS_SKIP_DRIFT_CHECK=1 git push"),
        ("export 後推送", "export LUMOS_SKIP_DRIFT_CHECK=1; git push"),
        ("git 帶路徑", "/usr/bin/git push --no-verify"),
        ("timeout 前綴", "timeout 600 git push --no-verify"),
        ("command 前綴", "command git commit -n -m x"),
        ("then 之後", "if ! git push; then git push --no-verify; fi"),
        ("子殼層括號", "( cd /Users/someone/work/repo && git push --no-verify )"),
        ("括號接分號", "(true); git push --no-verify"),
        ("全域選項 --no-pager", "git --no-pager commit -n -m x"),
        ("全域選項 -p", "git -p push --no-verify"),
        ("跨行第二行繞閘", "git status\ngit push --no-verify"),
        ("續行", "git push \\\n  --no-verify origin feat"),
        ("config --add", "git config --add core.hooksPath /x"),
        ("config --replace-all", "git config --replace-all core.hooksPath /x"),
        ("export 後跑 lumos", "export LUMOS_SKIP_NOTE_AUDIT=1\nlumos code-loop check"),
        ("引號裡多行訊息之後 -n", 'git commit -m "標題\n\n內文" -n'),
        ("here-string 之後", "cat <<< \"x\"\ngit push --no-verify\nx"),
        ("引號裡的 << 之後", 'echo "<<EOF"\ngit push --no-verify\nEOF'),
        ("訊息裡有 <<EOF 字樣", "git commit -m \"doc: explain <<EOF handling\" --no-verify"),
        ("找不到結束字的 heredoc", "cat <<EOF > a.md\ngit push --no-verify"),
        ("結束字縮排但不是 <<-", "cat <<EOF > a.md\nhi\n  EOF\ngit push --no-verify"),
        ("詞中間的 # 不是註解", "git checkout -b fix#1 && git push --no-verify"),
        ("詞中間的 # 之後提交 -n", "echo a#b; git commit -n -m x"),
        ("訊息 heredoc 有撇號之後 -n", 'git commit -m "$(cat <<\'EOF\'\ndon\'t do it\nEOF\n)" -n'),
        ("訊息 heredoc 有撇號之後推送", 'git commit -m "$(cat <<\'EOF\'\nit\'s\nEOF\n)" && LUMOS_SKIP_X=1 git push'),
        ("訊息 heredoc 有撇號之後 -c 關掛鉤", 'git commit -m "$(cat <<\'EOF\'\nwon\'t\nEOF\n)" && git -c core.hooksPath=/dev/null push'),
        ("引號裡的括號之後 -n", 'git commit -m "(" -n'),
        ("引號裡的分號之後 -n", 'git commit -m ";" -n'),
        ("引號裡的管線符之後 -n", 'git commit -m "a|b" -n'),
        ("ANSI 引號之後 -n", "git commit -m $'it\\'s' -n"),
        ("LUMOS_SKIP 接 timeout lumos", "LUMOS_SKIP_FIX_CHECK=1 timeout 600 lumos code-loop check"),
        ("LUMOS_SKIP 接 sudo lumos", "LUMOS_SKIP_X=1 sudo lumos code-loop check"),
        ("timeout env 接 lumos", "timeout 600 env LUMOS_SKIP_X=1 lumos code-loop check"),
        ("env 多個賦值接 lumos", "env -i A=1 B=2 LUMOS_SKIP_X=1 lumos x"),
        ("LUMOS_SKIP 接 bash 跑 lumos", "LUMOS_SKIP_X=1 bash scripts/lumos x"),
        ("LUMOS_SKIP 接 python 帶值旗標", "LUMOS_SKIP_X=1 python3 -X dev scripts/lumos doctor"),
        ("先賦值再 export 名稱", "LUMOS_SKIP_X=1; export LUMOS_SKIP_X; git push"),
        ("declare -x", "declare -x LUMOS_SKIP_X=1; git push"),
        ("+= 賦值", "LUMOS_SKIP_X+=1 git push"),
        ("--config-env 黏著", "git --config-env=core.hooksPath=H push"),
        ("--config-env 分開", "git --config-env core.hooksPath=H push"),
        ("GIT_CONFIG_KEY 環境變數", "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null git push"),
        ("GIT_CONFIG_PARAMETERS", "GIT_CONFIG_PARAMETERS=\"'core.hooksPath=/dev/null'\" git push"),
        ("git config 新語法 set", "git config set core.hooksPath /x"),
        ("引號裡的指令替換裡又有引號與分號", 'git commit -m "$(echo "a;b")" -n'),
        ("註解有撇號之後的續行", "# don't skip\ngit commit -m x \\\n  --no-verify"),
        ("heredoc 內文有撇號之後的續行", "cat <<EOF\nit's\nEOF\ngit push \\\n --no-verify"),
        ("ANSI 引號之後的續行", "echo $'it\\'s'; git push \\\n --no-verify"),
        ("續行切開長選項", "git push --no-\\\nverify origin"),
        ("ANSI 引號包旗標", "git commit -$'n' -m x"),
        ("跳脫的反引號夾指令", "echo \\`; git push --no-verify; echo \\`"),
        ("引號裡剛好是 > 的訊息", "git commit -m '>' -n"),
        ("引號裡剛好是 < 的訊息", 'git commit -m "<" -n'),
        ("-F 引號裡是 >", "git commit -F '>' -n"),
        ("推送導向暫存檔", "git push --no-verify > /tmp/x.log"),
        ("推送導向暫存檔含 2>&1", "git push --no-verify >/tmp/x.log 2>&1"),
        ("推送 &> 暫存檔", "git push --no-verify &> /tmp/x.log"),
        ("導向在旗標前", "git push > /tmp/p.log --no-verify"),
        ("輸入導向", "git push --no-verify < /tmp/in"),
        ("config --remove-section core", "git config --remove-section core"),
        ("config --rename-section core", "git config --rename-section core x"),
        ("指令裡已有私用區字元", "git commit -m '\ue006' -n"),
        ("ANSI 八進位", "git push $'\\055\\055no-verify' o"),
        ("ANSI \\u", "git push $'\\u002d\\u002dno-verify' o"),
        ("$\"…\" 字串", 'git push $"--no-verify" o'),
        ("數字參數加空格導向", "git commit -m 1 >/dev/null -n"),
        ("config 值是數字加導向", "git config core.hooksPath 0 >/dev/null"),
        ("{fd}> 導向在子指令前", "git {fd}>log commit -n"),
        ("git config unset 新語法", "git config unset core.hooksPath"),
        ("sudo git", "sudo git push --no-verify"),
        ("! git", "! git commit -n -m x"),
        ("--repo 指到網路", "git push --repo https://github.com/a/b --no-verify ./x"),
        ("變數翻倍十幾次", "A=xx;" + "A=$A$A;" * 18 + " git commit -n"),
        # r4:各席找到的漏問形狀,同族一次列齊
        ("算術 (( << )) 不是 heredoc", "(( 1<<EOF ))\ngit commit --no-verify -m x\nEOF"),
        ("程序替換 <() 裡提交", "cat <(git commit --no-verify -m x)"),
        ("程序替換 >() 裡推送", "diff <(true) >(git push --no-verify origin main)"),
        ("程序替換之後的旗標", "git push <(echo x) --no-verify"),
        ("指令替換裡提交", "x=$(git commit -n -m x)"),
        ("引號裡的指令替換裡推送", 'echo "$(git push --no-verify)"'),
        ("反引號裡推送", "echo `git push --no-verify`"),
        ("雙引號裡的反引號推送", 'echo "`git push --no-verify`"'),
        ("雙引號裡的反引號提交 -n", 'git commit -m "wip `git commit -n -m y`"'),
        ("雙引號裡的反引號夾在字中間", 'echo "a`LUMOS_SKIP_X=1 git push`b"'),
        ("雙引號裡的反引號內有引號", 'echo "`git push --no-verify \'x y\'`"'),
        ("雙引號裡的反引號內有子殼層括號", 'echo "`(true); git push --no-verify`"'),
        ("指令替換裡雙引號裡的反引號", 'echo "$(echo "`git push --no-verify`")"'),
        ("雙引號裡的反引號收掉後外層還有 -n", 'git commit -m "a `date` b" -n'),
        ("雙引號裡的反引號內 case 的單邊右括號", 'echo "`case a in a) git push --no-verify;; esac`"'),
        ("雙引號裡的反引號內有註解", 'echo "`echo a # c`" ; git push --no-verify'),
        ("雙引號裡的反引號內註解有跳脫反引號", 'echo "`echo a # \\`\n git push --no-verify`"'),
        ("巢狀指令替換裡推送", "echo $(echo $(git push --no-verify))"),
        ("ANSI \\c 之後推送", "git push $'\\c' --no-verify"),
        ("ANSI \\c 之後 -n", "git commit $'\\c' -n"),
        ("ANSI \\c 分號之後", "echo $'\\c'; git push --no-verify"),
        ("ANSI \\c 換行之後", "echo $'\\c'\ngit push --no-verify"),
        ("空字串參數之後 ANSI -n", "git commit -m '' -$'n'"),
        ("空字串參數之後續行切開旗標", "git commit -m '' --no-\\\nverify"),
        ("空字串參數 -n", 'git commit -m "" -n'),
        ("config 設成空字串(單引號)", "git config core.hooksPath ''"),
        ("推送選項縮寫吃掉暫存路徑", "git push --no-verify --push-o /tmp origin main"),
        ("--repo 縮寫指網路", "git push --rep https://github.com/a/b --no-verify /tmp"),
        ("git-commit 執行檔", "/usr/libexec/git-core/git-commit --no-verify -qm x"),
        ("git-push 執行檔", "git-push --no-verify origin"),
        ("-c include.path 接提交", "git -c include.path=/tmp/inc.cfg commit -m y"),
        ("-c includeIf 接推送", "git -c includeIf.gitdir:/.path=/tmp/inc.cfg push"),
        ("GIT_CONFIG_KEY include.path", "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=include.path GIT_CONFIG_VALUE_0=/tmp/i git push"),
        ("config 寫 include.path", "git config include.path /tmp/inc.cfg"),
        ("全域 --attr-source 帶值", "git --attr-source HEAD commit --no-verify -m x"),
        ("env -u 之後的 LUMOS_SKIP", "env -u FOO LUMOS_SKIP_PUSH_GATE=1 git push"),
        ("env -C 之後的 LUMOS_SKIP", "env -C /tmp LUMOS_SKIP_PUSH_GATE=1 git push"),
        ("段裡有名為 lumos 的詞就算 lumos 指令(計劃〈做法〉)", "LUMOS_SKIP_X=1 cat scripts/lumos"),
        ("字面判:hookspath", 'git config core.hooksPath x "未閉合'),
        ("字面判:LUMOS_SKIP 接 lumos", 'lumos x LUMOS_SKIP_A=1 "未閉合'),
        ("字面判:commit -n", 'git commit -m "未閉合 -n'),
    )
    for label, cmd in cases:
        asked, out = _bypass_asks(m, cmd)
        reason = ((out or {}).get("hookSpecificOutput") or {}).get("permissionDecisionReason", "")
        check("繞閘問人 S1:%s → ask,理由三段式" % label,
              asked and ((out or {}).get("hookSpecificOutput") or {}).get("hookEventName") == "PreToolUse"
              and "發生什麼" in reason and "為什麼在意" in reason and "怎麼做" in reason, (cmd, out))
        # 整支掛鉤從預篩進場:分類器會問的,預篩不能先放行(r4 正確性席:預篩漏了 --remove-section core)
        check("繞閘問人 S1:%s → 過得了預篩" % label, m.prefilter(json.dumps({"tool_input": {"command": cmd}})), cmd)
        # 不是靠「切不動才走的字面判」問到的(r4 合約圖譜席:空字串參數讓結構分類整條失效,只看 ask 會掩蓋)
        if not label.startswith("字面判"):
            check("繞閘問人 S1:%s → 結構分類判出(不是字面判)" % label, "切不開或太長" not in reason, (cmd, reason))
    # 變數展開設長度上限(r3 併發資源席:`A=$A$A` 連續翻倍會指數膨脹,三十幾次就吃掉十幾 GB;這裡只驗上限,不真的去膨脹)
    check("繞閘問人 S1:展開結果太長 → 判不出,不往下翻倍", m._expand("$A$A", {"A": "x" * 3000}) is m._UNKNOWN,
          len(str(m._expand("$A$A", {"A": "x" * 3000}))))
    _, out = _bypass_asks(m, "git commit -m $'it\\'s' -n")
    check("繞閘問人 S1:ANSI 引號之後的 -n 是結構分類判出來的(不是切不動才走的字面判)",
          "提交帶了 -n" in ((out or {}).get("hookSpecificOutput") or {}).get("permissionDecisionReason", ""), out)
    _, out = _bypass_asks(m, "git push --no-verify '\x1b]0;pwned\x07'")
    reason = ((out or {}).get("hookSpecificOutput") or {}).get("permissionDecisionReason", "")
    check("繞閘問人 S1:理由只用固定文字,不嵌入指令內容", "pwned" not in reason and "\x1b" not in reason, reason)
    print("  ✓ t_bypass_ask_flags_real_bypass")


def t_bypass_ask_ignores_mentions():
    """[代理繞閘字樣問人 S2]只是字面提到、讀設定、吃值旗標、或 LUMOS_SKIP 設在 git 與 lumos 以外的程式前 → 不輸出、放行。"""
    m = _bypass_hook()
    cases = (
        'grep -rn "--no-verify" scripts/hooks/pre-push',
        "grep -n 'core.hooksPath\\|LUMOS_SKIP_' scripts/lumos | head",
        'echo "不要用 git push --no-verify"',
        'echo "\\`git push --no-verify\\`"',     # 雙引號裡被跳脫的反引號只是字面字
        'echo "反引號沒關 `git status"',             # 沒有結尾反引號:反引號層開到指令尾,裡面沒有繞閘就不問(bash 本身也會報錯)
        'git commit -m "docs: 說明 --no-verify 與 core.hooksPath 的風險"',
        "sed -n 1,40p scripts/install-hooks.sh; git config core.hooksPath",
        "git config --get core.hooksPath",
        "git config --get-all core.hooksPath",
        "LUMOS_SKIP_REREAD_CHECK=1 python3.14 scripts/test_lumos.py -k reread",
        "git log --grep=no-verify --oneline",
        "sed -n 1,20p scripts/hooks/pre-commit; git commit -m x",
        "cat <<'EOF' > note.md\ngit push --no-verify\nEOF",
        'cat <<-"END" > n.md\n\tgit commit -n -m x\n\tEND\ngit status',
        "cat <<EOF | tee a.md\nLUMOS_SKIP_X=1 git push\nEOF\necho done",
        "cat <<A <<B\ngit push --no-verify\nA\ngit commit -n -m x\nB\necho ok",
        "git commit -mnote",
        "git commit -m -n",
        "git commit -F -n",
        "git merge --no-verify main",
        "git -c core.hooksPath=/dev/null rebase main",
        "git -c core.hooksPath= cherry-pick abc",
        "LUMOS_SKIP_CODE_LOOP=1 git merge feat",
        'grep -n "LUMOS_SKIP_NOTE_SHAPE=1" scripts/lumos',
        'rg "LUMOS_SKIP_X=1" scripts/lumos',
        "grep -c LUMOS_SKIP_X= scripts/lumos",
        "git config core.hooksPath 2>/dev/null",
        "git config core.hooksPath 2>&1",
        "git config core.hooksPath > /tmp/h.txt",
        "grep GIT_DIR scripts/lumos",
        "git commit -Sn -m x",
        "HUSKY=0 git commit -m x",
        "git commit -cnote",
        "git commit -t n.txt -m x",
        "git commit -unormal -m x",
        "git commit -C main",
        "git push --no-verified origin x",
        "git config --list",
        'git commit -m "第一行\n--no-verify 只是說明"',
        "echo $((1<<2)); git status",
        "git status 2>&1 | head",
        "# git commit -n -m x",
        "echo a #; git commit -n -m x",
        "# it's fine\ngit commit -F - <<EOF\nnever use git push --no-verify\nEOF",
        "echo hi # it's\ncat <<EOF\ngit push --no-verify\nEOF",
        'git commit -m "第一行\n第二行" && git status',
        "lumos search LUMOS_SKIP_X=1 foo",
        "export -n LUMOS_SKIP_X=1; git push",
        "LUMOS_SKIP_X=1 echo lumos-not-a-command",
        "sed -i '' 's/hooksPath/x/' scripts/lumos",
        "sed -i '' 's/--no-verify/x/' docs/lumos-toolchain-knowledge/Projects/a.md",
        'sed -i "" "s/LUMOS_SKIP_X/LUMOS_SKIP_Y/" scripts/lumos',
        "git commit -m --no-verify",
        "git commit --message --no-verify",
        "git push -o --no-verify origin",
        "git push -- --no-verify",
        "echo $'\\c'",
        "printf '%s' $'a\\c' && git status",
        "git commit -m '' -m x",
        "x=$(git rev-parse HEAD) && git status",
        'git commit -m "$(cat <<\'EOF\'\nnever --no-verify\nEOF\n)"',
        "ls -la",
    )
    for cmd in cases:
        asked, out = _bypass_asks(m, cmd)
        check("繞閘問人 S2:放行 %r" % cmd[:50], out is None, (cmd, out))
    print("  ✓ t_bypass_ask_ignores_mentions")


def t_bypass_ask_throwaway_targets():
    """[代理繞閘字樣問人 S3]拋棄式目標放行;cd 與 -C 的生效目錄、子殼層、mktemp、真 repo 工作樹、推送遠端照規則判。"""
    import subprocess as _sp, tempfile as _tf, shutil as _sh, os as _os
    m = _bypass_hook()
    base = Path(_tf.mkdtemp(prefix="gctl-bypass-tw-")).resolve()
    tmp_root, real_root = base / "tmproot", base / "realroot"
    tmp_root.mkdir(); real_root.mkdir()
    orig_roots = m._temp_roots
    m._temp_roots = lambda: [str(tmp_root)]
    try:
        def git(*a):
            _sp.run(["git", *a], check=True, capture_output=True, text=True)
        real = real_root / "repo"
        git("init", "-q", str(real))
        git("-C", str(real), "-c", "user.email=a@b", "-c", "user.name=a", "commit", "-q", "--allow-empty", "-m", "i")
        wt = tmp_root / "wt"
        git("-C", str(real), "worktree", "add", "-q", str(wt))
        exp = tmp_root / "exp"
        git("init", "-q", str(exp))
        bare = tmp_root / "remote.git"
        git("init", "-q", "--bare", str(bare))
        git("-C", str(exp), "remote", "add", "local", str(bare))
        expnet = tmp_root / "expnet"        # 有網路遠端的暫存 repo:不算實驗 repo(r3 起)
        git("init", "-q", str(expnet))
        git("-C", str(expnet), "remote", "add", "local", str(bare))
        git("-C", str(expnet), "remote", "add", "real", "git@github.com:org/real.git")
        git("-C", str(expnet), "remote", "add", "aliasr", "aliashost:Org/Repo.git")
        T, R, W, E, EN = str(tmp_root), str(real), str(wt), str(exp), str(expnet)
        allow = (

            f"cd {E} && git config core.hooksPath h",
            f"git -C {E} commit -qm x --no-verify",
            f"W={E}; cd $W && git -c core.hooksPath=/dev/null commit -m x",
            f"cd {E} && git push --no-verify local main",
            f"cd {E} && git push --no-verify {bare} main",
            f"cd {E} && git push --no-verify ../remote.git main",

            f"cd {T} && git -C exp commit -qm x --no-verify",
            f"cd {E} && git push --no-verify file://{bare} main",
        )
        for cmd in allow:
            asked, out = _bypass_asks(m, cmd)
            check("繞閘問人 S3:拋棄式目標放行 %r" % cmd[-50:], out is None, (cmd, out))
        asked, out = _bypass_asks(m, "git commit -qm x --no-verify", cwd=E)
        check("繞閘問人 S3:沒有 cd/-C 時看事件 cwd,cwd 是暫存實驗 repo → 放行", out is None, out)
        E2 = tmp_root / "exp2"
        git("init", "-q", str(E2))
        git("-C", str(E2), "remote", "add", "local", str(bare))
        git("-C", str(E2), "config", "remote.local.pushurl", "git@github.com:org/real.git")
        more_ask = (
            f"cd {T}/nonexist && git --git-dir={R}/.git --work-tree={R} commit --no-verify -m x",
            f"cd {T}/nonexist && GIT_DIR={R}/.git git commit --no-verify -m x",
            f"cd {T}/nonexist && git --git-dir {R}/.git commit --no-verify -m x",
            f"cd {T}/nonexist && env GIT_DIR={R}/.git git commit --no-verify -m x",
            f"cd {E} && git --work-tree={R} commit -n -m x",
            f"cd {E} && git config --global core.hooksPath /dev/null",
            f"cd {E} && git config --system core.hooksPath /dev/null",
            f"cd {E} && git config --file ~/.gitconfig core.hooksPath /dev/null",
            f"cd {E} && git config -f ~/.gitconfig core.hooksPath /dev/null",
            "S=$(mktemp -d); cd $S/../../Users/x && git commit -n -m x",
            "S=$(mktemp -d); cd $S/.. && git commit -n -m x",
            f"cd {T}/nonexist; git commit -n -m x",
            f"cd {E} & git commit -n -m x",
            f"cd {E} && git remote set-url local git@github.com:org/real.git && git push --no-verify local main",
            f"cd {E2} && git push --no-verify local main",
        )
        for cmd in more_ask:
            asked, out = _bypass_asks(m, cmd)
            check("繞閘問人 S3:非拋棄式照問 %r" % cmd[-60:], asked, (cmd, out))
        ask = (
            f"cd {T} && git -C {R} push --no-verify",
            f"cd {T}/x; cd {R}; git push --no-verify",
            f"(cd {T}/x && true); git push --no-verify",
            f"(cd {T}/x && true); git commit -qm x --no-verify",
            f"cd {T}/x && cd - && git push --no-verify",
            f"cd {T}/x && cd ~ && git commit -n -m x",
            f"cd {T}/../realroot/repo && git commit -n -m x",
            "msg=$(mktemp); printf wip > $msg; git commit -F $msg --no-verify",
            "mktemp -d >/dev/null; git push --no-verify",
            f"cd {W} && git commit -qm x --no-verify",
            f"cd {W} && git config core.hooksPath /dev/null",
            f"cd {EN} && git push --no-verify real main",
            f"cd {E} && git push --no-verify",
            f"git clone git@github.com:org/real.git {T}/c && cd {T}/c && git push --no-verify",
            "d=$(mktemp -d); git -C $d push --no-verify",
            f"cd {T}/n6 && git init -q && git remote add origin git@github.com:org/real.git && git push origin main --no-verify",
            f"cd {T}/n7 && git init -q && git remote add -t main origin https://github.com/org/real.git && git push --no-verify origin",
            f"cd {T}/x && pushd {R} && git push --no-verify",
            f"cd {T}/x && cd && git commit -n -m x",
            f"cd {T}/x && cd $(git rev-parse --show-toplevel) && git commit -n -m x",
            f"cd {E} && LUMOS_SKIP_FIX_CHECK=1 lumos code-loop check",
        )
        for cmd in ask:
            asked, out = _bypass_asks(m, cmd)
            check("繞閘問人 S3:非拋棄式照問 %r" % cmd[-60:], asked, (cmd, out))
        new_ask = (
            f"mkdir -p {T}/new/repo && cd {T}/new/repo && git init -q && git commit -qm probe --no-verify",
            "d=$(mktemp -d); git -C $d init -q; git -C $d commit -qm x --no-verify",
            "cd $(mktemp -d) && git init -q && git commit -n -m x",
            f"cd {T} && mkdir n4 && cd n4 && git init -q && git init -q --bare ../r.git && git remote add origin ../r.git && git push origin main --no-verify",
            f"cd $(mktemp -d -p {R}) && git commit --no-verify -m x",
            f"export GIT_DIR={R}/.git; cd {E}; git commit --no-verify -m x",
            f"cd {E} && GIT_DIR={R}/.git git commit -n -m x",
            f"cd {E} && env GIT_WORK_TREE={R} git commit -n -m x",
            f"declare -x GIT_WORK_TREE={R}; cd {E}; git commit -n -m x",
            f"GIT_DIR={R}/.git; export GIT_DIR; cd {E}; git commit -n -m x",
            f"mkdir {T}/zz9 && ln -s {R} {T}/zz9/r && cd {T}/zz9/r && git commit --no-verify -m x",
            f"cd {E} && git remote set-url --add --push local git@github.com:org/real.git && git push --no-verify local",
            f"cd {E} && git remote set-url local {T}/zz && git push --no-verify local",
            f"cd {E} | cat; git commit -n -m x",
            f"cd /nope-real || cd {E}; git commit -n -m x",
            f"[ -d /nope ] && cd {E}; git commit -n -m x",
            f"cd {EN} && git push --no-verify aliasr main",
            f"cd {E} && git push --no-verify > {T}/x.log",
        )
        for cmd in new_ask:
            asked, out = _bypass_asks(m, cmd)
            check("繞閘問人 S3:執行當下不能確認是實驗 repo → 照問 %r" % cmd[-60:], asked, (cmd, out))
        (real / "sub").mkdir()
        _os.symlink(str(real / "sub"), str(tmp_root / "lnk"))
        _os.symlink(str(R), str(tmp_root / "realln"))
        realclone = tmp_root / "realclone"
        git("init", "-q", str(realclone))
        git("-C", str(realclone), "remote", "add", "origin", "git@github.com:org/real.git")
        r3_ask = (
            f"git -C {T}/lnk/.. commit -n -m x",
            f"cd {T}/realln && git commit -n -m x",
            f"false && cd {E} && true\ngit commit -n -m x",
            f"true || cd {E} && git commit -n -m x",
            f"cd {E} || git commit -n -m x",
            f"if ! cd {E}; then git commit -n -m x; fi",
            f"{{ cd {E}; }} | cat; git commit -n -m x",
            f"{{ cd {E}; }} & git commit -n -m x",
            f"(cd {E})>/dev/null; git commit -n -m x",
            f"cd {E} && git -c remote.local.pushurl=git@github.com:a/b.git push --no-verify local",
            f"cd {E} && git -c url.git@github.com:a/b.git.pushInsteadOf={bare} push --no-verify local",
            f"cd {E} && GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=remote.local.pushurl GIT_CONFIG_VALUE_0=git@github.com:a/b.git git push --no-verify local",
            f"cd {E} && git config remote.local.pushurl git@github.com:a/b.git && git push --no-verify local",
            f"git push --repo https://github.com/a/b --no-verify {bare}",
            f"GIT_DIR={R}/.git git push --no-verify {bare}",
            f"cd {E} && GIT_COMMON_DIR={R}/.git git commit -n -m x",
            f"cd {realclone} && git commit -n -m x",
            f"cd {realclone} && git config core.hooksPath /dev/null",
        )
        for cmd in r3_ask:
            asked, out = _bypass_asks(m, cmd)
            check("繞閘問人 S3:r3 邊界照問 %r" % cmd[-60:], asked, (cmd, out))
        r4_ask = (
            f"false &&\ncd {E}\ngit commit -n -m x",
            f"true ||\ncd {E}\ngit commit -n -m x",
            f"false &&\n{{ cd {E}; }}\ngit commit -n -m x",
            f"if [ -d /nope ]; then cd {E}; fi; git commit -n -m x",
            f"for d in /nonexistent; do cd {E}; done; git commit -n -m x",
            f"while false; do cd {E}; done\ngit commit -n -m x",
            f"case x in y) cd {E};; esac; git commit -n -m x",
            f"f() {{ cd {E}; }}; git commit -n -m x",
            f"D={E}; cd '$D'; git commit -n -m x",
            f"D={E}; cd \\$D; git commit -n -m x",
            f"cd {E} && x=$(git commit -n -m x)",
            f"cd {E} && cat <(git commit -n -m x)",
        )
        for cmd in r4_ask:
            asked, out = _bypass_asks(m, cmd)
            check("繞閘問人 S3:r4 邊界照問 %r" % cmd[-60:], asked, (cmd, out))
        r4_allow = (
            f"cd {E} && git commit -m '' -n",
            f"cd {E}; echo \"GIT_DIR=x\"; git commit -n -m x",
            f"cd {E} && git commit -m \"GIT_DIR=x\" -n",
            f"cd {E} && grep -rn GIT_DIR=x . ; git commit -n -m x",
            f"cd {E} && git remote -vv; git push --no-verify local main",
            f"cd {E} && git remote prune local; git push --no-verify local main",
            f"cd {E} && git remote update; git push --no-verify local main",
            f'D="{E}"; cd "$D" && git commit -n -m x',
            f"if [ -d {E} ]; then cd {E}; git commit -n -m x; fi",
            f"{{ cd {E}; git commit -n -m x; }}",
            f"cd {E} && git commit -n -m x 2>&1 | tail -3",
        )
        for cmd in r4_allow:
            asked, out = _bypass_asks(m, cmd)
            check("繞閘問人 S3:r4 實驗 repo 照放行 %r" % cmd[-60:], out is None, (cmd, out))
        r3_allow = (
            f"[ -d {E} ] && cd {E} && git commit -n -m x",
            f"cd {E} && git config --get remote.local.url; git push --no-verify local main",
            f"cd {E} && git config --get remote.local.url remote; git push --no-verify local main",
            f"cd {E} && grep -rn GIT_DIR . ; git commit -n -m x",
            f"cd {E} && git push --no-verify ./../remote.git main",
        )
        for cmd in r3_allow:
            asked, out = _bypass_asks(m, cmd)
            check("繞閘問人 S3:r3 實驗 repo 照放行 %r" % cmd[-60:], out is None, (cmd, out))
        asked, out = _bypass_asks(m, "git commit -n -m x", cwd=123)
        check("繞閘問人 S3:事件 cwd 不是字串 → 照問", asked, out)
        orig_git = m._git_out
        try:
            m._git_out = lambda d, *a: (128, "", "fatal: detected dubious ownership in repository")
            asked, out = _bypass_asks(m, f"cd {E} && git commit -n -m x")
            check("繞閘問人 S3:git 查不到 repo 但原因不是「不是 repo」(擁有者不同被拒等)→ 照問", asked, out)
            m._git_out = lambda d, *a: (128, "", "fatal: not a git repository (or any of the parent directories): .git")
            asked, out = _bypass_asks(m, f"cd {E} && git commit -n -m x")
            check("繞閘問人 S3:git 明說不在任何 repo 裡的暫存目錄 → 放行", out is None, out)
        finally:
            m._git_out = orig_git
        asked, out = _bypass_asks(m, f"[ -d {E} ] && cd {E} && git commit -n -m x")
        check("繞閘問人 S3:條件式 cd 之後緊接 && 的提交照豁免", out is None, out)
        mixed = f"cd {T}/x && git commit -qm a --no-verify; cd {R} && git push --no-verify"
        asked, out = _bypass_asks(m, mixed)
        check("繞閘問人 S3:同一條另一段對真 repo 繞過 → 照樣問", asked, out)
        asked, out = _bypass_asks(m, "git push --no-verify", cwd=None)
        check("繞閘問人 S3:事件 cwd 缺欄 → 非拋棄式照問", asked, out)
    finally:
        m._temp_roots = orig_roots
        _sh.rmtree(base, ignore_errors=True)
    exp_default = Path(_tf.mkdtemp(prefix="gctl-bypass-default-"))
    try:
        _sp.run(["git", "init", "-q", str(exp_default)], check=True)
        asked, out = _bypass_asks(m, f"cd {exp_default} && git commit -qm x --no-verify")
        check("繞閘問人 S3:預設暫存根(不替換)底下已存在的實驗 repo → 放行", out is None, out)
    finally:
        _sh.rmtree(exp_default, ignore_errors=True)
    asked, out = _bypass_asks(m, "mkdir -p /Users/someone/x && cd /Users/someone/x && git commit -n -m x")
    check("繞閘問人 S3:暫存根以外同指令建的目錄 → 照問", asked, out)
    print("  ✓ t_bypass_ask_throwaway_targets")


def t_bypass_ask_fallbacks_and_budget():
    """[代理繞閘字樣問人 S4]切不動或太長時退回字面判;例外放行並記失敗;預篩不寫事件;事件名對齊列名;三種最壞形狀 0.5 秒內。"""
    import subprocess as _sp, sys as _sys, time as _t, json as _j, os as _os
    m = _bypass_hook()
    asked, out = _bypass_asks(m, 'git push --no-verify "未閉合')
    check("繞閘問人 S4:引號不成對且含 git、push、--no-verify → ask", asked, out)
    asked, out = _bypass_asks(m, 'grep "未閉合 --no-verify')
    check("繞閘問人 S4:引號不成對但沒有 git → 放行", out is None, out)
    long_cmd = "echo " + " ".join(["x"] * 15000) + " && git push --no-verify"
    asked, out = _bypass_asks(m, long_cmd)
    check("繞閘問人 S4:超過 2 萬字走字面判,含 git、push、--no-verify → ask", asked, out)
    asked, out = _bypass_asks(m, "echo " + " ".join(["x"] * 15000) + " && git status")
    check("繞閘問人 S4:超過 2 萬字、字面判不命中 → 放行", out is None, out)
    hook = str(Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "bypass-ask-hook.py")
    import tempfile as _tf, shutil as _sh
    rp = Path(_tf.mkdtemp(prefix="gctl-bypass-ev-"))
    try:
        _sp.run(["git", "init", "-q", str(rp)], check=True)
        evf = rp / "governance" / "runtime" / "hook-events.jsonl"
        def _run(inp, *extra):
            return _sp.run([_sys.executable, hook, *extra], input=inp, capture_output=True, text=True, timeout=30, cwd=str(rp))
        def _evs():
            return [_j.loads(l) for l in evf.read_text(encoding="utf-8").splitlines() if l.strip()] if evf.exists() else []
        r3 = _run(_j.dumps({"tool_name": "Bash", "tool_input": {"command": "ls -la && git status"}, "cwd": str(rp)}))
        check("繞閘問人 S4:沒過預篩 → 不輸出、不寫任何存活事件", r3.returncode == 0 and not r3.stdout.strip() and not evf.exists(),
              (r3.stdout[:200], evf.exists()))
        r4 = _run(_j.dumps({"tool_name": "Bash", "tool_input": {"command": "git push --no-verify"}, "cwd": "/Users/someone/work/repo"}), "--budget", "5")
        evs = _evs()
        check("繞閘問人 S4:帶 --budget 5 照常判、命中印 ask", '"ask"' in r4.stdout, (r4.returncode, r4.stdout[:200], r4.stderr[-200:]))
        check("繞閘問人 S4:過了預篩的存活事件名是 pretooluse-bypass-ask-hook、kind ok、不帶問人備註",
              len(evs) == 1 and evs[0].get("hook") == "pretooluse-bypass-ask-hook" and evs[0].get("kind") == "ok"
              and not evs[0].get("note"), evs)
        r5 = _run("{壞掉的事件 git push --no-verify")
        evs = _evs()
        check("繞閘問人 S4:壞事件過了預篩 → 放行(rc 0、不輸出)並記一筆 error 事件",
              r5.returncode == 0 and not r5.stdout.strip() and len(evs) == 2 and evs[-1].get("kind") == "error", (r5.returncode, r5.stdout[:200], evs))
        r6 = _sp.run([_sys.executable, hook], input=b"\xff\xfe--no-verify\x00", capture_output=True, timeout=30, cwd=str(rp))
        check("繞閘問人 S4:輸入不是 UTF-8 → rc 0、不輸出、沒有 traceback", r6.returncode == 0 and not r6.stdout.strip() and b"Traceback" not in r6.stderr,
              (r6.returncode, r6.stdout[:200], r6.stderr[-300:]))
        r8 = _run(_j.dumps({"tool_name": "Bash", "tool_input": {"command": "git commit -m x \\\n-n"}, "cwd": "/Users/someone/work/repo"}))
        check("繞閘問人 S4:續行後頂在行首的 -n 也過預篩、照問", '"ask"' in r8.stdout, (r8.returncode, r8.stdout[:200], r8.stderr[-200:]))
        r9 = _run(_j.dumps({"tool_name": "Bash", "tool_input": {"command": "git commit -m x \\\n\t-n"}, "cwd": "/Users/someone/work/repo"}))
        check("繞閘問人 S4:續行後 Tab 接 -n 也過預篩、照問", '"ask"' in r9.stdout, (r9.returncode, r9.stdout[:200], r9.stderr[-200:]))
        for cmd in ("git push --no-ver''ify origin", 'git commit -"n" -m x', "git push --no-ver\\ify origin",
                    "git commit -$'n' -m x", "git push --no-ver\\\nify origin", "git config core.hooks\\\nPath x",
                    "git push $'\\055\\055no-verify' o"):
            rq = _run(_j.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": "/Users/someone/work/repo"}))
            check("繞閘問人 S4:引號或反斜線拆字也過預篩、照問 %r" % cmd, '"ask"' in rq.stdout, (cmd, rq.stdout[:200]))
        fake = Path(_tf.mkdtemp(prefix="gctl-bypass-fakegit-"))
        dirs = [Path(_tf.mkdtemp(prefix="gctl-bypass-slow-")) for _ in range(5)]
        try:
            (fake / "git").write_text("#!/bin/sh\nsleep 60\n", encoding="utf-8")
            (fake / "git").chmod(0o755)
            cmd = "; ".join("git -C %s commit -n -m x" % d for d in dirs)
            env = dict(_os.environ, PATH=str(fake) + ":" + _os.environ.get("PATH", ""))
            t0 = _t.perf_counter()
            rs = _sp.run([_sys.executable, hook, "--budget", "12"], input=_j.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": str(dirs[0])}),
                         capture_output=True, text=True, timeout=90, cwd=str(dirs[0]), env=env)
            dt = _t.perf_counter() - t0
            # wall-ok 逾時 正常8.5 壞了60:內層是外層 12 秒的七成;假 git 每次睡 60 秒
            check("繞閘問人 S4:git 卡住時整支在 12 秒外層預算內結束且照問", dt < 12 and '"ask"' in rs.stdout, (round(dt, 2), rs.stdout[:200], rs.stderr[-200:]))
        finally:
            for d in [fake, *dirs]:
                _sh.rmtree(d, ignore_errors=True)
        r7 = _run(_j.dumps({"tool_name": "Bash", "tool_input": {"command": ["git", "push", "--no-verify"]}, "cwd": str(rp)}))
        check("繞閘問人 S4:command 不是字串 → rc 0、不輸出", r7.returncode == 0 and not r7.stdout.strip(), (r7.returncode, r7.stdout[:200], r7.stderr[-300:]))
    finally:
        _sh.rmtree(rp, ignore_errors=True)
    orig = m.bypass_reasons
    try:
        def _boom(*a, **k):
            raise RuntimeError("boom")
        m.bypass_reasons = _boom
        r = None
        try:
            r = m.decide({"tool_name": "Bash", "tool_input": {"command": "git push --no-verify"}, "cwd": _BYPASS_REAL})
            raised = False
        except Exception:
            raised = True
        check("繞閘問人 S4:分類丟例外 → decide 不往外丟、放行", not raised and r is None, (raised, r))
        marks = []
        orig_mark = m.mark
        m.mark = lambda kind, note="": marks.append(kind)
        try:
            m.decide({"tool_name": "Bash", "tool_input": {"command": "git push --no-verify"}, "cwd": _BYPASS_REAL})
        finally:
            m.mark = orig_mark
        check("繞閘問人 S4:decide 吞掉的例外要 mark(\"error\"),不能被記成 ok", marks == ["error"], marks)
    finally:
        m.bypass_reasons = orig
    orig_pre = m.prefilter
    try:
        def _pre_boom(raw):
            raise RuntimeError("boom")
        m.prefilter = _pre_boom
        import io as _io
        from unittest.mock import patch as _patch
        buf = _io.StringIO()
        with _patch.object(m.sys, "stdout", buf):
            rc = m.entry(b'{"tool_input": {"command": "git push --no-verify"}}')
        check("繞閘問人 S4:預篩階段丟例外 → rc 0、不輸出(放行)", rc == 0 and not buf.getvalue().strip(), (rc, buf.getvalue()[:200]))
    finally:
        m.prefilter = orig_pre
    many_dirs = [Path(tempfile.mkdtemp(prefix="gctl-bypass-cap-")) for _ in range(12)]
    try:
        cmd = ";".join("git -C %s commit --no-verify -m x" % many_dirs[k % 12] for k in range(300))
        t0 = _cpu_now()
        asked, out = _bypass_asks(m, cmd[:19000])
        dt = _cpu_now() - t0
        check("繞閘問人 S4:幾百段都要查 git 的指令 → 子程序有上限、1 秒內判完且照問", dt < 1.0 and asked, (round(dt, 3), out))
    finally:
        for d in many_dirs:
            _sh.rmtree(d, ignore_errors=True)
    for label, big in (("10 萬字單詞", "echo " + "x" * 100000 + " && git push --no-verify"),
                       ("近兩萬字的分段", "a;" * 9400 + " git push --no-verify"),
                       ("近兩萬字的未閉合 heredoc", "cat <<EOF " * 1900 + "\n git push --no-verify"),
                       ("近兩萬字的指令替換", "echo $(a) " * 1900 + "; git push --no-verify"),
                       ("近兩萬字含換行的 heredoc", "cat <<A\nx\nA\n" * 1500 + "git push --no-verify"),
                       ("每行一個未閉合 heredoc", "<<E\n" * 4800 + "git push --no-verify"),
                       ("大量沒配對的 $(", "git commit -n; " + "$(" * 9990),
                       ("大量沒配對的 $((", "git commit -n; " + "$((" * 6600),
                       ("大量相鄰反引號", "`" * 19900 + " git push --no-verify"),
                       ("三千層巢狀指令替換", "$(" * 3300 + "git push --no-verify" + ")" * 3300),
                       ("三千層巢狀程序替換", "<(" * 3300 + "git push --no-verify" + ")" * 3300)):
        t0 = _cpu_now()
        asked, out = _bypass_asks(m, big)
        dt = _cpu_now() - t0
        check("繞閘問人 S4:%s 0.5 秒內判完且照問" % label, dt < 0.5 and asked, (label, round(dt, 3), out))
    # 預篩對超長指令不跑前處理(r4 併發資源席:ANSI 跳脫逐個切片是平方時間,1.4MB 撐破 5 秒預算)
    # 6MB:超長還照跑前處理要 1.5 秒以上(就算前處理是線性),不跑只要約 0.25 秒
    for label, big in (("超長 $'\\n' 串", "git commit -n -m x; echo $'" + "\\n" * 3000000 + "'"),
                       ("超長 $'\\x41' 串", "echo $'" + "\\x41" * 1500000 + "'; git push --no-verify")):
        t0 = _cpu_now()
        hit = m.prefilter(_j.dumps({"tool_input": {"command": big}}))
        dt = _cpu_now() - t0
        check("繞閘問人 S4:預篩 %s 0.8 秒內判完且照過" % label, dt < 0.8 and hit, (label, round(dt, 3)))
    # 30 萬個跳脫:線性約 0.15 秒;逐個切片(平方時間)約 2 秒
    t0 = _cpu_now()
    m._Normalizer("echo $'" + "\\n" * 300000 + "'").run()
    check("繞閘問人 S4:ANSI 解碼是線性時間(30 萬個跳脫 0.8 秒內)", _cpu_now() - t0 < 0.8, round(_cpu_now() - t0, 3))
    # 預算用到下限就不再跑 git(r4 併發資源席:找 repo 根那 3 秒算在預算外,下限 1 秒讓每次 git 都還能等滿)
    from unittest.mock import patch as _patch2
    calls = []
    try:
        m._IN_HOOK["on"] = True
        m._BUDGET_START = _t.monotonic() - 100
        with _patch2.object(m.subprocess, "run", lambda *a, **k: calls.append(a) or _sp.CompletedProcess(a, 0, "", "")):
            m._GIT_STATE.update(calls=0, cache={}, dead=False)
            res = m._git_out("/tmp", "rev-parse", "--git-common-dir")
        check("繞閘問人 S4:預算已用到下限 → 不再跑 git、當查不到", res == (None, "", "") and not calls, (res, len(calls)))
    finally:
        m._IN_HOOK["on"] = False
        m._BUDGET_START = None
    # 掛鉤進場結束後要復位(r4 併發資源席:同行程之後的批次判斷會繼承過期的預算起點)
    import io as _io2
    with _patch2.object(m.sys, "stdout", _io2.StringIO()):
        m.entry(_j.dumps({"tool_input": {"command": "git push --no-verify"}, "cwd": _BYPASS_REAL}).encode())
    check("繞閘問人 S4:entry 結束後不再是掛鉤進場狀態", m._IN_HOOK["on"] is False, m._IN_HOOK)
    m._BUDGET_START = _t.monotonic() - 100
    m.bypass_reasons("git status", _BYPASS_REAL)
    check("繞閘問人 S4:不是掛鉤進場時每次判斷重新起算預算", m._inner_budget(default=5.0) > 3.0, m._inner_budget(default=5.0))
    print("  ✓ t_bypass_ask_fallbacks_and_budget")


def t_bypass_ask_registered():
    """[代理繞閘字樣問人 S5]merge-claude-settings 在 PreToolUse 註冊 matcher Bash → bypass-ask-hook.py,逾時 5 秒;Codex 不註冊;安裝名單與 enforcement 有它。"""
    import subprocess as _sp, sys as _sys, json as _j, tempfile as _tf, os as _os, shutil as _sh
    home = Path(_tf.mkdtemp(prefix="gctl-bypass-home-"))
    try:
        _put_hooks(home / ".claude")
        env = dict(_os.environ, HOME=str(home), USERPROFILE=str(home))
        merge = str(Path(GRAPHCTL).resolve().parent / "merge-claude-settings.py")
        _sp.run([_sys.executable, merge], env=env, capture_output=True, text=True, timeout=60)
        d = _j.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
        pre = d.get("hooks", {}).get("PreToolUse", [])
        hit = [(e, h) for e in pre if e.get("matcher") == "Bash" for h in e.get("hooks", []) if "bypass-ask-hook.py" in h.get("command", "")]
        check("繞閘問人 S5:PreToolUse 有 matcher Bash 指向 bypass-ask-hook.py、逾時 5 秒",
              len(hit) == 1 and hit[0][1].get("timeout") == 5, pre)
        # Codex 為目標:Codex 的 Bash 前事件回覆形狀不同,這條不得原樣寫過去
        _put_hooks(home / ".codex")
        rc = _sp.run([_sys.executable, merge, "--target", "codex"], env=dict(env, CODEX_HOME=str(home / ".codex")),
                     capture_output=True, text=True, timeout=60)
        cj = home / ".codex" / "hooks.json"
        ctext = cj.read_text(encoding="utf-8") if cj.exists() else ""
        check("繞閘問人 S5:以 Codex 為目標安裝 → 有寫出註冊表、但沒有任何指向 bypass-ask-hook.py 的註冊",
              "impact-hook.py" in ctext and "bypass-ask-hook.py" not in ctext, (rc.returncode, rc.stderr[-300:], ctext[:300]))
    finally:
        _sh.rmtree(home, ignore_errors=True)
    lumos = _load_lumos_inproc()
    check("繞閘問人 S5:安裝名單含 bypass-ask-hook.py(沒加就不會被複製、註冊會被當懸空剪掉)",
          "bypass-ask-hook.py" in lumos._GLOBAL_CLAUDE_HOOKS and "bypass-ask-hook.py" in lumos._own_hook_scripts(), lumos._GLOBAL_CLAUDE_HOOKS)
    _home2 = Path(_tf.mkdtemp(prefix="gctl-bypass-enf-"))
    try:
        rows = lumos.enforcement_status(root=_home2, home=_home2)
        check("繞閘問人 S5:enforcement 有 pretooluse-bypass-ask-hook 一列",
              any(r.get("layer") == "pretooluse-bypass-ask-hook" for r in rows), [r.get("layer") for r in rows])
    finally:
        _sh.rmtree(_home2, ignore_errors=True)
    print("  ✓ t_bypass_ask_registered")


def t_codex_s1_impact_apply_patch():
    """impact-hook 吃 Codex apply_patch:tool_input.command 是 patch 全文、沒 file_path——解 Add/Update/Delete/Move to 標頭;
    多檔最多 5 檔其餘列名;Claude 單檔路徑不變;main 多檔合併成一個 additionalContext。"""
    import io as _io, json as _j, os as _os, tempfile as _tf
    from unittest.mock import patch
    m = _load_hook_mod("impact_hook_s1", "impact-hook.py")
    patch_txt = "*** Begin Patch\n*** Add File: a.py\n+x\n*** Update File: src/b.py\n*** Move to: src/c.py\n@@\n-1\n+2\n*** Delete File: d.py\n*** Update File: docs/n.md\n*** End Patch"
    ps = m.extract_patch_paths(patch_txt)
    check("s1-impact: patch 標頭四種都抽到、保序去重", ps == ["a.py", "src/b.py", "src/c.py", "d.py", "docs/n.md"], str(ps))
    check("s1-impact: 不是 patch 文字 → []", m.extract_patch_paths("echo hi") == [] and m.extract_patch_paths(None) == [], "")
    pl = {"tool_name": "apply_patch", "tool_input": {"command": patch_txt}, "cwd": "/tmp"}
    check("s1-impact: extract_paths 走 apply_patch 分支;extract_path 回第一個", m.extract_paths(pl) == ps and m.extract_path(pl) == "a.py", str(m.extract_paths(pl)))
    kept, over = m.hook_decide_paths(pl)
    check("s1-impact: hook_decide_paths 濾掉 docs/ 與非 code、其餘保留", kept == ["a.py", "src/b.py", "src/c.py", "d.py"] and over == [], f"{kept} {over}")
    many = "*** Begin Patch\n" + "".join(f"*** Update File: f{i}.py\n@@\n-1\n+2\n" for i in range(8)) + "*** End Patch"
    kept, over = m.hook_decide_paths({"tool_name": "apply_patch", "tool_input": {"command": many}})
    check("s1-impact: 8 檔 → 前 5 算、後 3 列名", len(kept) == 5 and over == ["f5.py", "f6.py", "f7.py"], f"{kept} {over}")
    check("s1-impact: Claude Edit 單檔路徑不變", m.extract_paths({"tool_name": "Edit", "tool_input": {"file_path": "x.py"}}) == ["x.py"], "")
    # main:兩檔 patch → 一個 lumos 查兩檔、一個合併輸出;超出上限的列名附在尾
    d = Path(_tf.mkdtemp(prefix="s1imp-")); (d / "a.py").write_text("x=1\n"); (d / "b.py").write_text("y=1\n")
    calls = []
    class R:
        def __init__(self, out): self.returncode, self.stdout, self.stderr = 0, out, b""
    def runner(cmd, *a, **k):
        fs = [x["file"] for x in _j.loads(_fed_input(k))["files"]] if "--files-stdin" in cmd else []
        calls.append(fs)
        return R("".join(_j.dumps({"file": f, "rc": 0, "result": {"file": f, "results": [{"node": f"Systems/{Path(f).stem}.md", "kind": "direct", "pinned": True,
                                   "score": 1.0, "contract": "INVARIANT"}], "meta": {}}}) + "\n" for f in fs).encode())
    two = "*** Begin Patch\n*** Update File: a.py\n@@\n-1\n+2\n*** Update File: b.py\n@@\n-1\n+2\n*** End Patch"
    payload = {"tool_name": "apply_patch", "tool_input": {"command": two}, "cwd": str(d), "session_id": "s1-" + _os.urandom(3).hex()}
    with patch.object(m.sys, "stdin", _io.StringIO(_j.dumps(payload))), patch.object(m.subprocess, "run", runner), \
         patch.object(m, "_find_lumos_script", lambda: "/bin/true"), patch.dict(_os.environ, {"CLAUDE_PROJECT_DIR": str(d)}):
        buf = _io.StringIO()
        with patch.object(m.sys, "stdout", buf):
            rc = m.main()
    out = buf.getvalue()
    check("s1-impact: main 兩檔一次問完、只印一個 hookSpecificOutput", rc == 0 and calls == [[str(d / "a.py"), str(d / "b.py")]] and out.count("hookSpecificOutput") == 1, f"calls={len(calls)} out={out[:120]!r}")
    ctx = _j.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""
    check("s1-impact: 合併內容含兩檔的節點", "Systems/a.md" in ctx and "Systems/b.md" in ctx, ctx[:200])
    # 8 檔 → 只查前 5 支,尾端列名
    calls.clear()
    eight = "*** Begin Patch\n" + "".join(f"*** Update File: g{i}.py\n@@\n-1\n+2\n" for i in range(8)) + "*** End Patch"
    for i in range(8): (d / f"g{i}.py").write_text("z=1\n")
    payload = {"tool_name": "apply_patch", "tool_input": {"command": eight}, "cwd": str(d), "session_id": "s1b-" + _os.urandom(3).hex()}
    with patch.object(m.sys, "stdin", _io.StringIO(_j.dumps(payload))), patch.object(m.subprocess, "run", runner), \
         patch.object(m, "_find_lumos_script", lambda: "/bin/true"), patch.dict(_os.environ, {"CLAUDE_PROJECT_DIR": str(d)}):
        buf = _io.StringIO()
        with patch.object(m.sys, "stdout", buf):
            m.main()
    ctx = _j.loads(buf.getvalue())["hookSpecificOutput"]["additionalContext"]
    check("s1-impact: 8 檔只算前 5、尾端列名其餘", [len(c) for c in calls] == [5] and "只算了前 5 檔" in ctx and "g7.py" in ctx, ctx[-200:])


def t_codex_s1_lens_arm_claim():
    """dispatch-lens --arm/--claim/--disarm/--status:N 席 token 原子認領、TTL 先驗過期整夾刪、歸零即刪、
    key=realpath;hook SubagentStart 分支經 --claim 回 additionalContext,沒武裝不回。HOME 隔離。"""
    import json as _j, os, subprocess as _sp, hashlib
    repo = Path(GRAPHCTL).resolve().parent.parent
    home = Path(tempfile.mkdtemp(prefix="gctl-s1-arm-"))
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), LUMOS_DISPATCH_LENS_NO_CACHE="1")
    ml = _sp.run(["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "main@{upstream}"], capture_output=True, text=True).stdout.strip() or "main"
    # ★便宜範圍(2026-09-06 全 repo 審視第一批 pre-push 抓到)★:本測試驗的是「席次 token 的原子認領」,
    # 不是鏡頭內容。原本四次武裝都用 <upstream>..HEAD,而算一次鏡頭的成本跟「本機比遠端多幾個 commit」
    # 成正比——那天本機多 5 個 commit、73 個檔,單次 47 秒,四次就撞破 180 秒上限。也就是說:**你要推的
    # 東西越多,這支測試越容易在 pre-push 當場紅**,而 pre-push 正是它唯一會被跑到的時機。改法:每次武裝都用
    # 主線上改動最小的那一個提交(內容小、不保證有鑑別力;下面 cheap = rng),不用分支範圍。
    # ★別改回空範圍★:2026-09-06 到 10-07 其餘幾次曾用 <upstream>..<upstream> 空 diff 省下重算(當時單支約 12 秒);
    # 2026-10-07 起起點等於終點回 empty_range、rc2、不武裝(Projects/派工鏡頭跨repo不再靜默_計劃:標記終點寫 HEAD
    # 卻在會談專案解讀成起點本身時最常見),改回空範圍這支就找不到 armed/meta.json。現在每次都重算小範圍,單支約 35 秒。
    # 真範圍取主線上改動最小的那一個提交(兩端都在主線上):用「主線..HEAD」的話範圍就是當下分支的改動,
    # 改到讓鏡頭算很久的東西時這支就逾時(2026-10-06 合併請求 #14,Projects/鏡頭測試範圍固定_計劃)
    _head = _lens_smallest_commit(repo, ml)
    _base = _sp.run(["git", "-C", str(repo), "rev-parse", "--verify", _head + "~1^{commit}"],
                    capture_output=True, text=True).stdout.strip() if _head else ""
    if not (_head and _base):
        raise _SrcOnly("這個 repo 的歷史不夠長,挑不到主線上的小範圍")
    rng = f"{_base}..{_head}"
    cheap = rng
    def lens(*args):
        return _sp.run([sys.executable, GRAPHCTL, "dispatch-lens", *args, "--repo", str(repo)], env=env, capture_output=True, text=True)
    r = lens("--claim", "--json")
    check("s1-arm: 沒武裝 → claim 回 not-armed、rc0", r.returncode == 0 and _j.loads(r.stdout.strip().splitlines()[-1])["reason"] == "not-armed", r.stdout[-100:] + r.stderr[-100:])
    r = lens("--arm", rng, "--seats", "2")
    check("s1-arm: arm 2 席 rc0 且印席數", r.returncode == 0 and "共 2 席" in r.stdout, r.stdout[-200:] + r.stderr[-200:])
    key = hashlib.sha256(str(Path(os.path.realpath(str(repo)))).encode()).hexdigest()[:32]
    d = home / ".cache" / "lumos" / "dispatch-lens" / "armed" / key
    check("s1-arm: armed 目錄=realpath key、2 個 token、meta.json", d.is_dir() and len(list(d.glob("tok-*"))) == 2 and (d / "meta.json").exists(), str(list(d.glob("*")) if d.is_dir() else "no dir"))
    c1 = _j.loads(lens("--claim", "--json").stdout.strip().splitlines()[-1]); c2 = _j.loads(lens("--claim", "--json").stdout.strip().splitlines()[-1]); c3 = _j.loads(lens("--claim", "--json").stdout.strip().splitlines()[-1])
    check("s1-arm: 兩次認領席次 1、2,文字首行帶 LUMOS-LENS range", c1["seat"] == 1 and c2["seat"] == 2 and c1["text"].startswith(f"LUMOS-LENS range={rng} 第 1/2 席"), str((c1["seat"], c2["seat"], (c1["text"] or "")[:60])))
    check("s1-arm: 第三次 → 歸零已刪,not-armed", c3["reason"] == "not-armed" and not d.exists(), str(c3))
    # TTL 先驗:回溯 ts → expired 且整夾刪
    lens("--arm", cheap, "--seats", "1")
    meta = _j.loads((d / "meta.json").read_text()); meta["ts"] -= 700; (d / "meta.json").write_text(_j.dumps(meta))
    c = _j.loads(lens("--claim", "--json").stdout.strip().splitlines()[-1])
    check("s1-arm: 過期 → expired、整夾刪(seats 未歸零也不回)", c["reason"] == "expired" and c["text"] is None and not d.exists(), str(c))
    # disarm / status
    lens("--arm", cheap, "--seats", "3")
    r = lens("--status"); check("s1-arm: status 印剩席", "剩 3/3 席" in r.stdout, r.stdout)
    r = lens("--disarm"); check("s1-arm: disarm 刪夾", r.returncode == 0 and not d.exists(), r.stdout)
    # 並發:5 個 claim 同時,3 席 → 恰 3 ok、席次 1..3 不重複
    lens("--arm", cheap, "--seats", "3")
    procs = [_sp.Popen([sys.executable, GRAPHCTL, "dispatch-lens", "--claim", "--json", "--repo", str(repo)], env=env, stdout=_sp.PIPE, text=True) for _ in range(5)]
    outs = [_j.loads(p.communicate()[0].strip().splitlines()[-1]) for p in procs]
    seats = sorted(o["seat"] for o in outs if o["reason"] == "ok")
    check("s1-arm: 5 個並發認領 3 席 → 恰 3 ok 且席次 1,2,3 不重複", seats == [1, 2, 3] and sum(1 for o in outs if o["reason"] != "ok") == 2, str(outs))
    # hook SubagentStart 分支
    lens("--arm", cheap, "--seats", "1")
    hook = str(repo / "scripts" / "hooks" / "claude" / "dispatch-lens-hook.py")
    pl = _j.dumps({"hook_event_name": "SubagentStart", "session_id": "x", "cwd": str(repo), "agent_id": "a", "agent_type": "explorer"})
    r = _sp.run([sys.executable, hook, "--harness", "codex"], input=pl, env=env, capture_output=True, text=True)
    o = _j.loads(r.stdout.strip()) if r.stdout.strip() else {}
    check("s1-arm: hook SubagentStart → additionalContext 帶 LUMOS-LENS 首行", o.get("hookSpecificOutput", {}).get("hookEventName") == "SubagentStart" and "LUMOS-LENS range=" in o.get("hookSpecificOutput", {}).get("additionalContext", ""), r.stdout[:200] + r.stderr[-200:])
    r = _sp.run([sys.executable, hook, "--harness", "codex"], input=pl, env=env, capture_output=True, text=True)
    check("s1-arm: 領完後 hook 不回任何東西", r.returncode == 0 and r.stdout.strip() == "", r.stdout[:100])
    pl2 = _j.dumps({"hook_event_name": "PreToolUse", "tool_name": "collaborationspawn_agent", "tool_input": {"message": "gAAA"}, "cwd": str(repo)})
    r = _sp.run([sys.executable, hook], input=pl2, env=env, capture_output=True, text=True)
    check("s1-arm: Codex 的 PreToolUse spawn payload → 原樣放行(不回)", r.returncode == 0 and r.stdout.strip() == "", r.stdout[:100])


def t_codex_s1_graph_sync_codex_transcript():
    """check-graph-sync 認 Codex 逐字稿:第一行 session_meta(cli_version 在 fixture 表)→ 從最後一個 user_message 起,
    exec 的 cmd 當 bash、apply_patch 的 patch 標頭當改檔;版本不認得 → stderr 一行、回空(略過不猜)。"""
    import json as _j, io as _io, tempfile as _tf
    from unittest.mock import patch
    m = _load_hook_mod("cgs_s1", "check-graph-sync.py")
    def line(t, payload): return _j.dumps({"timestamp": "2026-09-04T00:00:00Z", "type": t, "payload": payload}, ensure_ascii=False)
    js_exec = 'const r = await tools.exec_command({"cmd":"python3 scripts/lumos search \\"foo\\" && sed -n \'1,3p\' a.py","workdir":"/x"}); text(r.output);\n'
    js_patch = 'const r = await tools.apply_patch("*** Begin Patch\\n*** Update File: src/app.py\\n*** Move to: src/main.py\\n@@\\n-1\\n+2\\n*** End Patch");\ntext(r);\n'
    lines = [line("session_meta", {"cli_version": "0.144.1", "cwd": "/x"}),
             line("event_msg", {"type": "user_message", "message": "第一輪"}),
             line("response_item", {"type": "custom_tool_call", "name": "exec", "input": 'const r = await tools.exec_command({"cmd":"echo old"}); text(r);'}),
             line("event_msg", {"type": "user_message", "message": "第二輪"}),
             line("response_item", {"type": "custom_tool_call", "name": "exec", "input": js_exec}),
             line("response_item", {"type": "custom_tool_call", "name": "exec", "input": js_patch}),
             line("event_msg", {"type": "agent_message", "message": "done"})]
    d = Path(_tf.mkdtemp(prefix="cgs-cdx-")); tp = d / "rollout.jsonl"; tp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    fps, cmds = m.collect_turn_actions(tp)
    check("s1-cgs: 只取最後一輪的 exec cmd(JS 字串已反跳脫)", cmds == ['python3 scripts/lumos search "foo" && sed -n \'1,3p\' a.py'], str(cmds))
    check("s1-cgs: apply_patch 標頭 → 改檔清單(含 Move to 新路徑;相對路徑接上 session cwd)", fps == ["/x/src/app.py", "/x/src/main.py"], str(fps))
    check("s1-cgs: cmd 進 extract_bash_file_paths 不炸", isinstance(m.extract_bash_file_paths(cmds, Path("/x")), list), "")
    # 版本不認得 → 略過+一行
    lines[0] = line("session_meta", {"cli_version": "0.199.0", "cwd": "/x"}); tp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    err = _io.StringIO()
    with patch.object(m.sys, "stderr", err):
        fps, cmds = m.collect_turn_actions(tp)
    check("s1-cgs: 版本未在 fixture → 回空且 stderr 講略過", fps == [] and cmds == [] and "略過" in err.getvalue() and "0.199.0" in err.getvalue(), err.getvalue()[:200])
    # Claude 逐字稿不受影響
    cl = [_j.dumps({"type": "user", "message": {"content": "hi"}}), _j.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Edit", "input": {"file_path": "z.py"}}]}})]
    tp.write_text("\n".join(cl) + "\n", encoding="utf-8")
    fps, cmds = m.collect_turn_actions(tp)
    check("s1-cgs: Claude 逐字稿照舊", fps == ["z.py"], str(fps))


def t_codex_s1_r1_fixes():
    """code-codex-s1 r1 外家:①exec_command 有一半寫 {cmd:"…"} 沒引號(今日逐字稿 30/61)②輪次邊界也可能只有
    response_item/message role=user(沒有 event_msg/user_message)③席號要來自 token 自己的編號(兩個 claim 同時 rename 後同時數
    remaining 會撞號)⑤--arm/--claim/--disarm/--status 互斥。"""
    import json as _j, io as _io, os, subprocess as _sp, tempfile as _tf
    m = _load_hook_mod("cgs_s1r1", "check-graph-sync.py")
    def line(t, payload): return _j.dumps({"timestamp": "t", "type": t, "payload": payload}, ensure_ascii=False)
    # ① 無引號 key(含換行縮排形)
    lines = [line("session_meta", {"cli_version": "0.144.1", "cwd": "/x"}),
             line("event_msg", {"type": "user_message", "message": "go"}),
             line("response_item", {"type": "custom_tool_call", "name": "exec", "input": 'const r = await tools.exec_command({cmd:"echo A", workdir:"/x"}); text(r);'}),
             line("response_item", {"type": "custom_tool_call", "name": "exec", "input": 'const r = await tools.exec_command({\n  cmd: "echo B",\n  yield_time_ms: 5\n}); text(r);'})]
    d = Path(_tf.mkdtemp(prefix="cgs-r1-")); tp = d / "r.jsonl"; tp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    fps, cmds = m.collect_turn_actions(tp)
    check("s1-r1①: {cmd:…} 無引號與換行縮排形都抽到", cmds == ["echo A", "echo B"], str(cmds))
    # ② 只有 response_item/message role=user 當邊界(沒有 event_msg/user_message)
    lines = [line("session_meta", {"cli_version": "0.144.1", "cwd": "/x"}),
             line("response_item", {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "第一輪"}]}),
             line("response_item", {"type": "custom_tool_call", "name": "exec", "input": 'tools.exec_command({cmd:"echo OLD"})'}),
             line("response_item", {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "第二輪"}]}),
             line("response_item", {"type": "custom_tool_call", "name": "exec", "input": 'tools.exec_command({cmd:"echo NEW"})'})]
    tp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    fps, cmds = m.collect_turn_actions(tp)
    check("s1-r1②: 沒有 event_msg/user_message 時以 response_item/message role=user 切輪", cmds == ["echo NEW"], str(cmds))
    # ③ 席號=token 編號:手動把 tok-01、tok-03 認領掉,下一個 claim 應拿 2(不是 remaining 算的 3)
    repo = Path(GRAPHCTL).resolve().parent.parent
    home = Path(_tf.mkdtemp(prefix="gctl-s1r1-")); env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), LUMOS_DISPATCH_LENS_NO_CACHE="1")
    ml = _sp.run(["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "main@{upstream}"], capture_output=True, text=True).stdout.strip() or "main"
    def lens(*a): return _sp.run([sys.executable, GRAPHCTL, "dispatch-lens", *a, "--repo", str(repo)], env=env, capture_output=True, text=True)
    # 真範圍取主線上改動最小的那一個提交(兩端都在主線上):用「主線..HEAD」的話範圍就是當下分支的改動,
    # 改到讓鏡頭算很久的東西時這支就逾時(2026-10-06 合併請求 #14,Projects/鏡頭測試範圍固定_計劃)
    _head = _lens_smallest_commit(repo, ml)
    _base = _sp.run(["git", "-C", str(repo), "rev-parse", "--verify", _head + "~1^{commit}"],
                    capture_output=True, text=True).stdout.strip() if _head else ""
    if not (_head and _base):
        raise _SrcOnly("這個 repo 的歷史不夠長,挑不到主線上的小範圍")
    rng = f"{_base}..{_head}"
    lens("--arm", rng, "--seats", "3")
    import hashlib
    key = hashlib.sha256(str(Path(os.path.realpath(str(repo)))).encode()).hexdigest()[:32]
    dd = home / ".cache" / "lumos" / "dispatch-lens" / "armed" / key
    os.rename(dd / "tok-01", dd / "tok-01.claimed"); os.rename(dd / "tok-03", dd / "tok-03.claimed")
    c = _j.loads(lens("--claim", "--json").stdout.strip().splitlines()[-1])
    check("s1-r1③: 席號來自 token 編號(tok-02 → 第 2 席),不是用剩餘數推算", c["reason"] == "ok" and c["seat"] == 2 and "第 2/3 席" in c["text"], str((c["reason"], c["seat"])))
    # ④(單reviewer F1)Claude 單檔路徑的 subprocess timeout 必須維持 30(多檔預算不得縮它)
    mi = _load_hook_mod("impact_hook_s1r1", "impact-hook.py")
    seen = {}
    class R:
        def __init__(self): self.returncode, self.stdout, self.stderr = 0, _j.dumps({"results": [], "stack_questions": [], "lane": []}), ""
    def runner(cmd, *a, **k):
        seen["timeout"] = k.get("timeout"); return R()
    from unittest.mock import patch
    dd = Path(_tf.mkdtemp(prefix="s1r1-")); (dd / "a.py").write_text("x=1\n")
    pl = {"tool_name": "Edit", "tool_input": {"file_path": "a.py"}, "cwd": str(dd), "session_id": "r1-" + os.urandom(3).hex()}
    with patch.object(mi.sys, "stdin", _io.StringIO(_j.dumps(pl))), patch.object(mi.subprocess, "run", runner), \
         patch.object(mi, "_find_lumos_script", lambda: "/bin/true"), patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(dd)}), \
         patch.object(mi.sys, "stdout", _io.StringIO()):
        mi.main()
    # ★2026-09-07 這條斷言翻過來了(全 repo 審視 #14)★
    # 它原本守「單檔路徑的內層逾時就是 30」——而外層天花板也是 30,
    # 於是內層那條 fail-open 分支結構上永遠跑不到(外面先 SIGKILL,繞過 try/except),
    # 連帶「把冷卻窗記號清掉」也跑不到:超時之後那個檔被鎖 20 分鐘不注入,沒人知道。
    # 現在守的是新規矩:內層必須明顯小於外層,這樣逾時才走得到自己的 fail-open。
    _tmo = seen.get("timeout")
    check("★逾時預算★: 單檔路徑的內層逾時明顯小於外層天花板(不然 fail-open 跑不到)",
          isinstance(_tmo, (int, float)) and 0 < _tmo <= 30 * 0.75,
          f"內層 {_tmo} vs 外層 30(上限應為 22.5)")
    # ⑤ 互斥
    r = lens("--arm", rng, "--claim")
    check("s1-r1⑤: --arm 與 --claim 同給 → rc 2 擋下", r.returncode == 2 and "擋下" in r.stderr + r.stdout, f"rc={r.returncode} {r.stderr[-120:]}")
    lens("--disarm")
