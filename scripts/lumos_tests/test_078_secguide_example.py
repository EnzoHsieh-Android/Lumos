# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_078_secguide_example:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──



# ── lumos security list(資安護欄唯讀盤點;Projects/資安護欄唯讀盤點_計劃 S1 到 S13)──────────────
# 判準來源一律是那篇計劃的〈CLI契約〉〈資料位置與單一來源〉〈讀取、證據與狀態算法〉〈輸出契約〉;
# 預期值照條文手寫,不呼叫被測函式產生。fixture 只用 json.dumps 組登記塊(登記格式本來就是 JSON)。

def _seclist_ctrl(cid, **over):
    """一條欄位齊全、引用都指得到的安全護欄(預設:active、verified、behavior 證據指到 pass 紀錄)。"""
    c = {"id": cid, "revision": "r1", "concerns": ["security"],
         "source": {"kind": "requirement", "claim": f"{cid} 的獨立安全要求", "decision_ref": "Systems/SlPay#d1"},
         "lifecycle": "active", "assets": ["A1"], "surfaces": ["S-pay"],
         "scope": "付款 API", "trust_boundary": "外部使用者到服務端", "enforcement": "服務端授權中介層",
         "legitimate_control": "擁有者付款成功", "abuse_case": "別人的訂單付款被拒",
         "required_evidence": ["behavior"],
         "evidence_refs": [{"kind": "behavior", "node": "Verification/SlPass.md"}],
         "reported_status": "verified", "status_reason": "作者說測過", "owner": "enzo",
         "revalidate_when": "改授權時", "exception": None}
    c.update(over)
    return c


def _seclist_block(controls=None, inventory=None, version=1):
    import json as _j
    obj = {"schema_version": version, "controls": controls if controls is not None else []}
    if inventory is not None:
        obj["inventory"] = inventory
    return "```lumos-security-v1\n" + _j.dumps(obj, ensure_ascii=False, indent=1) + "\n```\n"


def _seclist_inventory(surfaces=("S-pay", "S-refund")):
    return {"revision": "inv1", "decision_ref": "Systems/SlPay#d1",
            "assets": [{"id": "A1", "description": "訂單資料"}],
            "surfaces": [{"id": s, "asset_ids": ["A1"], "description": f"{s} 外部入口,信任邊界在 API"} for s in surfaces]}


_SECLIST_PAY_FM = ("type: system\nstatus: done\nsummary: |-\n"
              "  KEY:★INVARIANT★ 只有訂單擁有者能付款 [test:t_sl_fake]\n"
              "  KEY:★INVARIANT★ 訂單金額不得為負 [test:t_sl_fake2]\n"
              "decisions:\n"
              "  - content: 付款要擁有者\n    id: d1\n    decided: 2026-10-01\n    valid: true\n"
              "  - content: 舊的放行規則\n    id: d2\n    decided: 2026-09-01\n    valid: false\n")


def _seclist_vault(pay_body="# SlPay\n", inventory=True):
    """固定隔離樣本:付款節點(兩條合約、d1 有效、d2 作廢)、盤點節點、各種狀態的驗收紀錄。"""
    v = mkvault()
    write(v, "Systems/SlPay.md", _SECLIST_PAY_FM.rstrip("\n"), body=pay_body)
    if inventory:
        write(v, "Systems/SlInv.md", "type: system\nstatus: done", body="# 入口盤點\n" + _seclist_block([], _seclist_inventory()))
    for name, extra in (("SlPass", "status: pass\nvalid_under: 本機 sqlite\nrevalidate_when: 改授權時"),
                        ("SlPassNoPremise", "status: pass"),
                        ("SlStale", "status: stale\nvalid_under: x\nrevalidate_when: y"),
                        ("SlSuperseded", "status: superseded\nvalid_under: x\nrevalidate_when: y"),
                        ("SlPending", "status: pending\nvalid_under: x\nrevalidate_when: y"),
                        ("SlAbandoned", "status: abandoned\nvalid_under: x\nrevalidate_when: y"),
                        ("SlWeird", "status: greenish\nvalid_under: x\nrevalidate_when: y")):
        write(v, f"Verification/{name}.md", "type: verification\n" + extra, body=f"# {name}\n")
    return v


def _seclist_json(v):
    import json as _j
    r = run(v, "security", "list", "--json")
    try:
        return r, _j.loads(r.stdout)
    except ValueError:
        return r, None


def _seclist_inproc(v, as_json=True, today=None):
    """同一行程跑指令(要換掉讀檔原語、凍結日期時用)。回 (rc, JSON 物件或文字, stderr)。"""
    import contextlib as _cl, io as _io, json as _j
    mod = _load_lumos_inproc()
    out, err = _io.StringIO(), _io.StringIO()
    old_today = mod._secinv_today
    if today is not None:
        mod._secinv_today = lambda: today
    try:
        with _cl.redirect_stdout(out), _cl.redirect_stderr(err):
            rc = mod.cmd_security_list(Path(v), as_json=as_json)
    finally:
        mod._secinv_today = old_today
    s = out.getvalue()
    if as_json:
        try:
            return rc, _j.loads(s), err.getvalue()
        except ValueError:
            return rc, None, err.getvalue() + "\n[stdout 不是單一 JSON]\n" + s[:2000]
    return rc, s, err.getvalue()


def _seclist_ids(rows):
    return sorted(r.get("id") for r in (rows or []))


def _seclist_err(doc, kind, node=None):
    return [e for e in (doc or {}).get("errors", []) if e.get("kind") == kind and (node is None or e.get("node") == node)]


def _seclist_rec(doc, cid):
    for sec in ("records", "retired", "excluded_business"):
        for r in (doc or {}).get(sec, []):
            if r.get("id") == cid:
                return r
    return {}


_SECGUIDE_REL = "skills/lumos-project-notes/commands/10-資安護欄.md"
_SECGUIDE_EXAMPLE_ID = "EXAMPLE-PAY-01"


def t_secguide_example_id_not_copied():
    """資安護欄手冊 [S7]:欄位表寫明 id 要唯一、先跑 security list 看已用的、不要照抄範例的編號。判準來源:2026-10-21 乾淨 AI 探針照抄範例的
    OD-01,跟真實 order-demo 主線的 OD-01 撞號。範例編號本身是不是範例專用,由 [S2] 用盤點自己的讀法斷言(不另寫圍欄解析)。"""
    guide = _secguide_read(_SECGUIDE_REL)
    check("★前置★ 範例編號常數是範例專用的樣子", _SECGUIDE_EXAMPLE_ID.startswith("EXAMPLE-"), _SECGUIDE_EXAMPLE_ID)
    row = [ln for ln in guide.splitlines() if ln.startswith("| `id` |")]
    check("[S7] 欄位表有 id 一列", len(row) == 1, str(row))
    r = row[0] if row else ""
    check("[S7] 那一列寫明唯一、先跑 security list、不要照抄範例", all(w in r for w in ("唯一", "lumos security list", "不要照抄", _SECGUIDE_EXAMPLE_ID)), r)


def _secguide_read(rel):
    return (_repo_root_for_discipline() / rel).read_text(encoding="utf-8")


def t_secguide_template_row():
    """資安護欄手冊 [S1]:注入 CLAUDE.md／AGENTS.md 的守則範本要有一列講「碰到登入、權限、付款要登記護欄」並指到手冊,
    兩份產出帶著同一列。判準來源:使用者 2026-10-21 裁「補進工作守則與 skill 首頁」。"""
    check("★前置★ 手冊檔存在", (_repo_root_for_discipline() / _SECGUIDE_REL).is_file(), _SECGUIDE_REL)
    name = Path(_SECGUIDE_REL).name
    rows = [ln for ln in _secguide_read("scripts/templates/graph-discipline.md").splitlines() if name in ln]
    check("[S1] 守則範本恰好一列指到手冊", len(rows) == 1, str(rows))
    row = rows[0] if rows else "\0"
    check("[S1] 那一列講到觸發情境與盤點指令", all(w in row for w in ("登入", "權限", "付款", "lumos security list")), row)
    for f in ("CLAUDE.md", "AGENTS.md"):
        check(f"[S1] {f} 帶著同一列(範本改了要同步)", row in _secguide_read(f).splitlines(), f)


def t_secguide_skill_home():
    """資安護欄手冊 [S3]:skill 首頁有一行講觸發情境並指到手冊(AI 進場讀的是首頁,不一定開索引)。"""
    name = Path(_SECGUIDE_REL).name
    hit = [ln for ln in _secguide_read("skills/lumos-project-notes/SKILL.md").splitlines() if f"commands/{name}" in ln]
    check("[S3] skill 首頁恰好一行指到手冊", len(hit) == 1, str(hit))
    check("[S3] 那一行講到登入與付款", bool(hit) and "登入" in hit[0] and "付款" in hit[0], str(hit))


def t_secguide_index():
    """資安護欄手冊 [S4]:指令索引的子檔表列了手冊,並講到觸發情境與人審簽章。"""
    name = Path(_SECGUIDE_REL).name
    lines = [ln for ln in _secguide_read("skills/lumos-project-notes/commands/INDEX.md").splitlines() if f"commands/{name}" in ln]
    check("[S4] 索引恰好一列指到手冊", len(lines) == 1, str(lines))
    check("[S4] 那一列講到登入與人審", bool(lines) and "登入" in lines[0] and "人審" in lines[0], str(lines))


def _secguide_tools_problems(guide, m):
    """手冊〈四〉跟程式的工具清單與證據項規格對不對得上 → 問題清單(空 = 對得上)。判準來源是程式的常數(手冊照程式寫):
    工具清單的必填鍵 _SECEV_TOOL_NEED 與選填鍵、類別代號 _SECEV_TOOL_CATS、覆蓋證明類型 _SECEV_COVERAGE_PROOFS 都要用反引號點名;
    〈四〉恰好一段工具清單的 json 範例,餵讀清單那一層讀得進來、鍵恰好是必填加 coverage_proof、沒被標成覆蓋沒證明;
    證據項的每一個鍵 _SECEV_ITEM_KEYS 在手冊裡都有用反引號點名。
    [[Issues/資安護欄手冊的工具清單欄位漏列兩個必填鍵]]:手冊原本只用中文列六項,漏了 verify、decision_ref,類別代號與覆蓋證明都沒寫。"""
    import json as _json
    probs = []
    sec = _cssec_md_section(guide, "## 四、收證據（要改成 active 之前）") or ""
    if not sec:
        return ["找不到〈四〉"]
    para = next((ln for ln in sec.splitlines() if ln.startswith("**先登記工具**")), "")
    for k in sorted(m._SECEV_TOOL_KEYS):
        if f"`{k}`" not in para:
            probs.append(f"先登記工具那一段沒點名鍵 {k}")
    for c in list(m._SECEV_TOOL_CATS) + list(m._SECEV_COVERAGE_PROOFS):
        if f"`{c}`" not in sec:
            probs.append(f"〈四〉沒列代號 {c}")
    js = [b for b in _csperf_fences(sec, "json") if '"tools"' in b]
    if len(js) != 1:
        return probs + [f"〈四〉工具清單的 json 範例要恰好一段(現在 {len(js)} 段)"]
    try:
        row = (_json.loads(js[0]).get("tools") or [{}])[0]
    except (ValueError, AttributeError):
        return probs + ["工具清單範例不是合法 JSON"]
    if set(row) != set(m._SECEV_TOOL_NEED) | {"coverage_proof"}:
        probs.append(f"工具清單範例的鍵不是必填加 coverage_proof:{sorted(row)}")
    tools, problem = m._secev_tools_load(js[0].encode("utf-8"), None, {})
    if problem or len(tools) != 1 or any(t.get("_coverage_unproven") for t in tools.values()):
        probs.append(f"工具清單範例餵讀清單那一層讀不進來或被標覆蓋沒證明:{problem}")
    for k in m._SECEV_ITEM_KEYS:
        if f"`{k}`" not in guide:
            probs.append(f"手冊沒點名證據項的鍵 {k}")
    return probs


def t_secguide_tool_list_matches_code():
    """資安護欄手冊〈四〉的工具清單與證據項鍵跟程式的常數不漂移(見 _secguide_tools_problems)。
    翻紅釘:拿掉 verify 那一個鍵名、拿掉一個類別代號、範例刪掉 decision_ref、範例類別寫中文、程式多一個必填鍵,各自要報。"""
    m = _load_lumos_inproc()
    guide = _secguide_read(_SECGUIDE_REL)
    got = _secguide_tools_problems(guide, m)
    check("[工具清單] 真手冊跟程式對得上", got == [], str(got)[:700])
    for label, bad, want in (("拿掉 `verify` 鍵名", lambda g: g.replace("`verify`", "verify"), "沒點名鍵 verify"),
                             ("拿掉 `dependency_scan` 代號", lambda g: g.replace("`dependency_scan`", "dependency_scan"), "沒列代號 dependency_scan"),
                             ("範例刪掉 decision_ref", lambda g: g.replace('"decision_ref": "<核可它', '"x_decision_ref": "<核可它', 1), "工具清單範例"),
                             ("範例類別寫中文", lambda g: g.replace('"category": "dependency_scan"', '"category": "相依掃描"', 1), "讀不進來"),
                             ("拿掉 `exit_codes` 鍵名", lambda g: g.replace("`exit_codes`", "exit_codes"), "證據項的鍵 exit_codes")):
        g2 = bad(guide)
        got = _secguide_tools_problems(g2, m)
        check(f"★改壞★ {label} → 報", g2 != guide and any(want in p for p in got), str(got)[:300])
    real = m._SECEV_TOOL_NEED
    try:
        m._SECEV_TOOL_NEED = real | {"owner"}
        m._SECEV_TOOL_KEYS = m._SECEV_TOOL_KEYS | {"owner"}
        got = _secguide_tools_problems(guide, m)
        check("★改壞★ 程式多一個必填鍵 owner → 報手冊沒點名", any("owner" in p for p in got), str(got)[:300])
    finally:
        m._SECEV_TOOL_NEED = real
        m._SECEV_TOOL_KEYS = m._SECEV_TOOL_KEYS - {"owner"}


def t_secguide_example_registers():
    """資安護欄手冊 [S2]:整份手冊原文當成功能筆記正文,盤點用自己的嚴格圍欄讀法認得裡面的範例、零登記錯誤、是候選(不擋推送)。
    判準來源是盤點本身(security list 的 errors 與 records),不是手冊自己的說法;範例改壞一個欄位名要翻紅。"""
    guide = _secguide_read(_SECGUIDE_REL)
    check("★前置★ 手冊裡有範例圍欄", "```lumos-security-v1\n" in guide, guide[:300])

    def vault_with(body):
        v = mkvault()
        write(v, "Projects/訂單下單_計劃.md", "type: project\nstatus: doing\ndecisions:\n"
              "  - content: 付款要擁有者\n    id: d13\n    decided: 2026-10-20\n    valid: true", body="# 訂單下單\n")
        write(v, "Systems/訂單生命週期.md", "type: system\nstatus: done", body=body)
        write(v, "Verification/2026-10-20_所有權安全證據閘收證.md",
              "type: verification\nstatus: pass\nvalid_under: 本機\nrevalidate_when: 改授權時", body="# 收證\n")
        return v

    r, doc = _seclist_json(vault_with(guide))
    check("[S2] 盤點讀得懂範例:JSON 可解析且退出 0", doc is not None and r.returncode == 0, r.stdout[:800] + r.stderr[:800])
    doc = doc or {}
    check("[S2] 零登記錯誤", doc.get("errors") == [], str(doc.get("errors"))[:600])
    rec = _seclist_rec(doc, _SECGUIDE_EXAMPLE_ID)
    check("[S2] 範例護欄進主清單", _seclist_ids(doc.get("records")) == [_SECGUIDE_EXAMPLE_ID], str(_seclist_ids(doc.get("records"))))
    check("[S2] 範例是候選,不讓推送被擋", rec.get("lifecycle") == "candidate", str(rec.get("lifecycle")))
    bad = guide.replace('"abuse_case"', '"abuse_cases"', 1)
    check("★前置★ 改壞那一下真的套上", bad != guide)
    r2, doc2 = _seclist_json(vault_with(bad))
    check("[S2] 對照:欄位名打錯一個字就列登記錯誤、退出 2", r2.returncode == 2 and bool((doc2 or {}).get("errors")),
          f"rc={r2.returncode} " + str((doc2 or {}).get("errors"))[:400])


def t_seclist_s01_concern_sections():
    """S1:security 與 unclassified 進主清單;雙關注面同一來源只列一次;純業務進 excluded_business、不進安全覆蓋。"""
    pay = "# SlPay\n" + _seclist_block([
        _seclist_ctrl("SEC-INV", source={"kind": "invariant", "node": "Systems/SlPay",
                                    "exact_claim": "只有訂單擁有者能付款", "decision_ref": "Systems/SlPay#d1"}),
        _seclist_ctrl("BIZ-1", concerns=["business"], surfaces=["S-refund"]),
        _seclist_ctrl("DUAL-1", concerns=["business", "security"]),
        _seclist_ctrl("UNC-1", concerns=["unclassified"], lifecycle="candidate", reported_status="untested",
                 evidence_refs=[]),
    ])
    v = _seclist_vault(pay)
    write(v, "Systems/SlPolicy.md", "type: system\nstatus: done", body="# 政策\n" + _seclist_block([_seclist_ctrl("POL-1")]))
    r, doc = _seclist_json(v)
    check("S1 JSON 可解析且退出 0", doc is not None and r.returncode == 0, r.stdout[:800] + r.stderr[:800])
    doc = doc or {}
    check("S1 主清單只有 security 與 unclassified", _seclist_ids(doc.get("records")) == ["DUAL-1", "POL-1", "SEC-INV", "UNC-1"],
          str(_seclist_ids(doc.get("records"))))
    check("S1 純業務只在 excluded_business", _seclist_ids(doc.get("excluded_business")) == ["BIZ-1"], str(doc.get("excluded_business"))[:300])
    every = [x.get("id") for s in ("records", "retired", "excluded_business") for x in doc.get(s, [])]
    check("S1 雙關注面只出現一次", every.count("DUAL-1") == 1, str(every))
    dual = _seclist_rec(doc, "DUAL-1")
    check("S1 雙關注面兩種關注都顯示", dual.get("concerns") == ["business", "security"], str(dual.get("concerns")))
    sec = _seclist_rec(doc, "SEC-INV")
    check("S1 Invariant 來源保留節點與宣稱", sec.get("source", {}).get("node") == "Systems/SlPay"
          and sec.get("source", {}).get("exact_claim") == "只有訂單擁有者能付款", str(sec.get("source")))
    biz = _seclist_rec(doc, "BIZ-1")
    check("S1 純業務列出來源與排除分類", biz.get("node") == "Systems/SlPay.md" and biz.get("concerns") == ["business"], str(biz)[:300])
    surf = {s.get("surface_id"): s for s in doc.get("coverage", {}).get("surfaces", [])}
    check("S1 純業務不算安全映射:S-refund 仍是 unmapped", "S-refund" in doc.get("coverage", {}).get("unmapped", [])
          and surf.get("S-refund", {}).get("mapped_control_ids") == [], str(doc.get("coverage"))[:600])
    check("S1 雙關注面算進安全映射", "DUAL-1" in surf.get("S-pay", {}).get("mapped_control_ids", []), str(surf.get("S-pay")))
    check("S1 unclassified 不充當安全映射、另列", "UNC-1" not in surf.get("S-pay", {}).get("mapped_control_ids", [])
          and surf.get("S-pay", {}).get("unclassified_control_ids") == ["UNC-1"], str(surf.get("S-pay")))
    uc = [(u.get("node"), u.get("claim")) for u in doc.get("unclassified_contracts", [])]
    check("S1 沒被登記引用的合約列待分類、被引用的不列",
          ("Systems/SlPay.md", "訂單金額不得為負") in uc and ("Systems/SlPay.md", "只有訂單擁有者能付款") not in uc, str(uc))
    check("S1 固定 not_assessed 與 inventory", doc.get("security_verdict") == "not_assessed" and doc.get("purpose") == "inventory")
    rt = run(v, "security", "list")
    main_part = rt.stdout.split("== 純業務")[0]
    check("S1 文字版:主清單段落不含純業務", "[BIZ-1]" not in main_part and "[DUAL-1]" in main_part, rt.stdout[:1500])
    check("S1 文字版:純業務段落有 BIZ-1", "[BIZ-1]" in rt.stdout.split("== 純業務")[-1] if "== 純業務" in rt.stdout else False,
          rt.stdout[:1500])
    # 同一來源被兩個 ID 登記:列 duplicate_source,兩條都留,不任選
    v2 = _seclist_vault("# SlPay\n" + _seclist_block([
        _seclist_ctrl("DUP-A", source={"kind": "requirement", "claim": "同一句要求", "decision_ref": "Systems/SlPay#d1"}),
        _seclist_ctrl("DUP-B", source={"kind": "requirement", "claim": "同一句要求", "decision_ref": "Systems/SlPay#d1"})]))
    r2, d2 = _seclist_json(v2)
    ds = _seclist_err(d2, "duplicate_source")
    check("S1 同來源重複登記列 duplicate_source 並退出 2", r2.returncode == 2 and ds
          and set(ds[0].get("ids", [])) == {"DUP-A", "DUP-B"}, r2.stdout[:800])
    check("S1 重複來源兩條都保留", _seclist_ids((d2 or {}).get("records")) == ["DUP-A", "DUP-B"])


def t_seclist_s02_registration_errors():
    """S2:壞 JSON、重複鍵、未知 schema、含標記的未閉合圍欄、錯資料夾、重複 ID 都列錯誤並退出 2;正常項保留;
    沒有專用標記的舊筆記有未閉合圍欄不報安全登記錯誤。"""
    import json as _j
    v = _seclist_vault()
    write(v, "Systems/SlGood.md", "type: system\nstatus: done", body="# good\n" + _seclist_block([_seclist_ctrl("GOOD-1")]))
    write(v, "Systems/SlBadJson.md", "type: system\nstatus: done", body="# b\n```lumos-security-v1\n{ not json\n```\n")
    write(v, "Systems/SlDupKey.md", "type: system\nstatus: done",
          body='# b\n```lumos-security-v1\n{"schema_version": 1, "schema_version": 1, "controls": []}\n```\n')
    # schema v2 已是合法版本(Projects/安全主張驗收閘_計劃〈一〉的 v1/v2 雙讀);未知版本改用 3 驗
    write(v, "Systems/SlVer2.md", "type: system\nstatus: done", body="# b\n" + _seclist_block([_seclist_ctrl("V2-1")], version=3))
    write(v, "Systems/SlNaN.md", "type: system\nstatus: done",
          body='# b\n```lumos-security-v1\n{"schema_version": 1, "controls": [], "inventory": NaN}\n```\n')
    write(v, "Systems/SlUnclosed.md", "type: system\nstatus: done",
          body="# b\n```lumos-security-v1\n" + _j.dumps({"schema_version": 1, "controls": [_seclist_ctrl("UNCL-1")]}) + "\n")
    write(v, "Projects/SlMisplaced.md", "type: project\nstatus: doing", body="# p\n" + _seclist_block([_seclist_ctrl("MIS-1")]))
    write(v, "Systems/SlDupId.md", "type: system\nstatus: done", body="# d\n" + _seclist_block([_seclist_ctrl("GOOD-1")]))
    write(v, "Systems/SlExtra.md", "type: system\nstatus: done", body="# e\n" + _seclist_block([_seclist_ctrl("EXTRA-1", surprise=1)]))
    write(v, "Systems/SlTwo.md", "type: system\nstatus: done",
          body="# t\n" + _seclist_block([_seclist_ctrl("TWO-1")]) + "\n中間\n" + _seclist_block([_seclist_ctrl("TWO-2")]))
    write(v, "Systems/SlLegacy.md", "type: system\nstatus: done", body="# 舊筆記\n```python\nprint(1)\n沒關的圍欄\n")
    r, doc = _seclist_json(v)
    check("S2 有登記錯誤時退出 2", r.returncode == 2, f"rc={r.returncode} {r.stderr[:500]}")
    check("S2 stdout 仍是單一可解析 JSON", doc is not None, r.stdout[:500])
    doc = doc or {}
    for kind, node in (("json_invalid", "Systems/SlBadJson.md"), ("duplicate_key", "Systems/SlDupKey.md"),
                       ("unknown_schema_version", "Systems/SlVer2.md"), ("json_invalid", "Systems/SlNaN.md"),
                       ("unclosed_block", "Systems/SlUnclosed.md"), ("misplaced_block", "Projects/SlMisplaced.md"),
                       ("invalid_record", "Systems/SlExtra.md"), ("multiple_blocks", "Systems/SlTwo.md")):
        check(f"S2 {node} 列 {kind}", bool(_seclist_err(doc, kind, node)), str(doc.get("errors"))[:1500])
    dup = _seclist_err(doc, "duplicate_id")
    check("S2 重複 ID 列錯誤且保留兩個出處", dup and set(dup[0].get("nodes", [])) == {"Systems/SlGood.md", "Systems/SlDupId.md"},
          str(dup))
    check("S2 正常護欄仍列出", "GOOD-1" in _seclist_ids(doc.get("records")))
    for bad in ("V2-1", "UNCL-1", "MIS-1", "TWO-1", "TWO-2"):
        check(f"S2 壞登記 {bad} 不被當成有效項", bad not in _seclist_ids(doc.get("records")))
    ex = _seclist_err(doc, "invalid_record", "Systems/SlExtra.md")
    check("S2 invalid_record 保留可安全抽取的 id", ex and ex[0].get("id") == "EXTRA-1", str(ex))
    check("S2 沒有專用標記的舊筆記不報登記錯誤",
          not [e for e in doc.get("errors", []) if e.get("node") == "Systems/SlLegacy.md"], str(doc.get("errors"))[:800])
    check("S2 有錯誤時 registration_complete=false、read_complete=true",
          doc.get("registration_complete") is False and doc.get("read_complete") is True)
    check("S2 錯誤訊息不整份貼出壞 JSON", "{ not json" not in r.stdout, r.stdout[:300])


def t_seclist_s03_read_boundary():
    """S3:缺失或作廢來源、跨 vault 路徑、符號連結(檔案與父目錄,含列舉後開檔前置換)一律拒絕;repo 外哨兵零讀取。"""
    import os as _os
    v = _seclist_vault()
    outside = v.parent / "outside"
    outside.mkdir()
    secret = outside / "secret.md"
    secret.write_text("---\ntype: system\n---\nSENTINEL-SECRET\n" + _seclist_block([_seclist_ctrl("OUTSIDE-1")]), encoding="utf-8")
    _os.symlink(str(secret), str(v / "Systems" / "SlLink.md"))
    _os.symlink(str(outside), str(v / "Systems" / "LinkDir"))
    write(v, "Systems/SlOld.md", "type: system\nstatus: superseded\nsummary: |-\n  KEY:★INVARIANT★ 舊合約 [test:t_x]")
    write(v, "Systems/SlRefs.md", "type: system\nstatus: done", body="# r\n" + _seclist_block([
        _seclist_ctrl("OK-1"),
        _seclist_ctrl("ESC-1", evidence_refs=[{"kind": "behavior", "node": "../outside/secret.md"}]),
        _seclist_ctrl("ABS-1", evidence_refs=[{"kind": "behavior", "node": str(secret)}]),
        _seclist_ctrl("MISS-1", source={"kind": "invariant", "node": "Systems/SlNope", "exact_claim": "不存在",
                                   "decision_ref": "Systems/SlPay#d1"}),
        _seclist_ctrl("OLD-1", source={"kind": "invariant", "node": "Systems/SlOld", "exact_claim": "舊合約",
                                  "decision_ref": "Systems/SlPay#d1"}),
    ]))
    r, doc = _seclist_json(v)
    doc = doc or {}
    check("S3 有越界或連結時退出 2", r.returncode == 2, f"rc={r.returncode}")
    check("S3 檔案捷徑列 symlink_rejected", bool(_seclist_err(doc, "symlink_rejected", "Systems/SlLink.md")), str(doc.get("errors"))[:900])
    check("S3 目錄捷徑列 symlink_rejected", bool(_seclist_err(doc, "symlink_rejected", "Systems/LinkDir")), str(doc.get("errors"))[:900])
    check("S3 哨兵內容零外洩", "SENTINEL-SECRET" not in r.stdout + r.stderr and "OUTSIDE-1" not in r.stdout)
    refs = {(e.get("id"), e.get("field")) for e in _seclist_err(doc, "reference_error")}
    for cid, field in (("ESC-1", "evidence_refs"), ("ABS-1", "evidence_refs"), ("MISS-1", "source"), ("OLD-1", "source")):
        check(f"S3 {cid} 的 {field} 被拒為 reference_error", (cid, field) in refs, str(refs))
    why = {e.get("id"): e.get("detail", "") for e in _seclist_err(doc, "reference_error") if e.get("field") == "evidence_refs"}
    check("S3 跳脫與絕對路徑是被「不在圖譜內」擋下,不是被找不到代打",
          "不在圖譜內" in why.get("ESC-1", "") and "不在圖譜內" in why.get("ABS-1", ""), str(why))
    check("S3 跳脫引用的證據判 missing", _seclist_rec(doc, "ESC-1").get("evidence_check") == "missing", str(_seclist_rec(doc, "ESC-1"))[:300])
    check("S3 正常項保留", _seclist_rec(doc, "OK-1").get("evidence_check") == "declared_only")
    check("S3 讀取不完整", doc.get("read_complete") is False)
    # 列舉之後、開檔之前把一般檔換成指向外面的捷徑:要被 O_NOFOLLOW 擋下,不讀到哨兵
    v2 = _seclist_vault()
    swap = v2 / "Systems" / "SlSwap.md"
    swap.write_text("---\ntype: system\n---\n# swap\n", encoding="utf-8")
    sec2 = v2.parent / "secret2.md"
    sec2.write_text("SENTINEL-TWO\n", encoding="utf-8")
    secret_ino = sec2.stat().st_ino
    mod = _load_lumos_inproc()
    orig_read, orig_os = mod._vault_safe_read_rel, mod.os
    opened_inodes = []

    class _OsSpy:
        def __getattr__(self, k):
            return getattr(orig_os, k)

        def open(self, *a, **kw):
            fd = orig_os.open(*a, **kw)
            try:
                opened_inodes.append(orig_os.fstat(fd).st_ino)
            except OSError:
                pass
            return fd

    def swapping(root_fd, rel, remaining):
        if rel == "Systems/SlSwap.md" and not swap.is_symlink():
            swap.unlink()
            _os.symlink(str(sec2), str(swap))
        return orig_read(root_fd, rel, remaining)
    mod._vault_safe_read_rel, mod.os = swapping, _OsSpy()
    try:
        rc2, d2, e2 = _seclist_inproc(v2)
    finally:
        mod._vault_safe_read_rel, mod.os = orig_read, orig_os
    check("S3 開檔前置換成捷徑:退出 2 且列錯誤", rc2 == 2 and any(e.get("node") == "Systems/SlSwap.md" for e in (d2 or {}).get("errors", [])),
          str((d2 or {}).get("errors"))[:600] + e2[:300])
    check("S3 開檔前置換:從沒開到外部哨兵", secret_ino not in opened_inodes and "SENTINEL-TWO" not in str(d2))


def t_seclist_s04_never_verified():
    """S4:reported_status 原樣保留;evidence_check 最多 declared_only;有 pass 紀錄也不變成通過;不給總分。"""
    v = _seclist_vault("# SlPay\n" + _seclist_block([
        _seclist_ctrl("U-1", reported_status="untested", status_reason="還沒測", evidence_refs=[]),
        _seclist_ctrl("D-1", reported_status="defect", status_reason="已知漏洞未修"),
        _seclist_ctrl("ST-1", evidence_refs=[{"kind": "behavior", "node": "Verification/SlStale.md"}]),
        _seclist_ctrl("SS-1", evidence_refs=[{"kind": "behavior", "node": "Verification/SlSuperseded.md"}]),
        _seclist_ctrl("PE-1", evidence_refs=[{"kind": "behavior", "node": "Verification/SlPending.md"}]),
        _seclist_ctrl("AB-1", evidence_refs=[{"kind": "behavior", "node": "Verification/SlAbandoned.md"}]),
        _seclist_ctrl("NP-1", evidence_refs=[{"kind": "behavior", "node": "Verification/SlPassNoPremise.md"}]),
        _seclist_ctrl("P-1"),
        _seclist_ctrl("MIX-1", evidence_refs=[{"kind": "behavior", "node": "Verification/SlPass.md"},
                                         {"kind": "behavior", "node": "Verification/SlStale.md"}]),
    ]))
    r, doc = _seclist_json(v)
    doc = doc or {}
    check("S4 合法完整盤點退出 0", r.returncode == 0, r.stdout[:600] + r.stderr[:400])
    want = {"U-1": "missing", "D-1": "declared_only", "ST-1": "stale", "SS-1": "stale", "PE-1": "incomplete",
            "AB-1": "incomplete", "NP-1": "incomplete", "P-1": "declared_only", "MIX-1": "stale"}
    for cid, ev in want.items():
        check(f"S4 {cid} evidence_check={ev}", _seclist_rec(doc, cid).get("evidence_check") == ev, str(_seclist_rec(doc, cid).get("evidence_check")))
    check("S4 reported_status 原樣保留(verified 不被改、defect 不被蓋)",
          _seclist_rec(doc, "P-1").get("reported_status") == "verified" and _seclist_rec(doc, "D-1").get("reported_status") == "defect"
          and _seclist_rec(doc, "D-1").get("status_reason") == "已知漏洞未修")
    check("S4 沒有任何 evidence_check=verified", all(x.get("evidence_check") != "verified" for x in doc.get("records", [])))
    check("S4 security_verdict 固定 not_assessed", doc.get("security_verdict") == "not_assessed")
    flat = r.stdout
    check("S4 沒有 overall_pass 或安全分數", "overall_pass" not in flat and "score" not in flat and "percent" not in flat)
    per = _seclist_rec(doc, "MIX-1").get("evidence", [])
    check("S4 逐引用保留 kind 與來源 status", sorted((e.get("kind"), e.get("status"), e.get("check")) for e in per)
          == [("behavior", "pass", "declared_only"), ("behavior", "stale", "stale")], str(per))
    # 未知 status 是 schema 錯誤
    v2 = _seclist_vault("# SlPay\n" + _seclist_block([_seclist_ctrl("W-1", evidence_refs=[{"kind": "behavior", "node": "Verification/SlWeird.md"}])]))
    r2, d2 = _seclist_json(v2)
    check("S4 驗收紀錄未知 status 列錯誤且退出 2", r2.returncode == 2 and bool(_seclist_err(d2, "unknown_evidence_status")), r2.stdout[:600])
    check("S4 未知 status 的證據判 incomplete", _seclist_rec(d2, "W-1").get("evidence_check") == "incomplete")


def t_seclist_s05_coverage_gaps():
    """S5:零條目=未登記;缺 inventory=覆蓋未知;未映射入口列缺口;完整映射也只是登記關係;沒有百分比。"""
    v0 = mkvault()
    r0, d0 = _seclist_json(v0)
    d0 = d0 or {}
    check("S5 零條目:records 空、registration_complete=false、退出 0",
          r0.returncode == 0 and d0.get("records") == [] and d0.get("registration_complete") is False, r0.stdout[:500])
    t0 = run(v0, "security", "list").stdout
    check("S5 零條目文字版講明未登記/無法判定", "未登記" in t0 and "無法判定" in t0, t0[:800])
    v1 = _seclist_vault("# SlPay\n" + _seclist_block([_seclist_ctrl("C-1")]), inventory=False)
    _r1, d1 = _seclist_json(v1)
    cov1 = (d1 or {}).get("coverage", {})
    check("S5 缺 inventory:coverage.status=unknown", cov1.get("status") == "unknown" and cov1.get("inventory") is None, str(cov1)[:400])
    v2 = _seclist_vault("# SlPay\n" + _seclist_block([_seclist_ctrl("C-1", surfaces=["S-pay"])]))
    _r2, d2 = _seclist_json(v2)
    cov2 = (d2 or {}).get("coverage", {})
    check("S5 已知盤點:status=known_inventory", cov2.get("status") == "known_inventory", str(cov2)[:300])
    check("S5 沒有護欄的入口列 unmapped", cov2.get("unmapped") == ["S-refund"], str(cov2.get("unmapped")))
    surf = {s.get("surface_id"): s for s in cov2.get("surfaces", [])}
    check("S5 未映射入口的 IDs 空集合", surf.get("S-refund", {}).get("mapped_control_ids") == [])
    # 完整映射:沒有 unmapped,但每個入口仍列未驗,並附限制說明
    v3 = _seclist_vault("# SlPay\n" + _seclist_block([_seclist_ctrl("C-1", surfaces=["S-pay", "S-refund"])]))
    r3, d3 = _seclist_json(v3)
    cov3 = (d3 or {}).get("coverage", {})
    s3 = {s.get("surface_id"): s for s in cov3.get("surfaces", [])}
    check("S5 完整映射:unmapped 空", cov3.get("unmapped") == [], str(cov3)[:400])
    check("S5 完整映射仍逐入口列未驗", all(s3.get(x, {}).get("unverified_control_ids") == ["C-1"] for x in ("S-pay", "S-refund")),
          str(s3)[:500])
    check("S5 覆蓋附「只是登記關係」的限制", any("登記關係" in x for x in cov3.get("limitations", [])), str(cov3.get("limitations")))
    t3 = run(v3, "security", "list").stdout
    check("S5 不輸出安全百分比", "%" not in t3 and "%" not in r3.stdout, t3[:500])
    # 候選但沒有 active:candidate_only
    v4 = _seclist_vault("# SlPay\n" + _seclist_block([_seclist_ctrl("C-1", lifecycle="candidate", surfaces=["S-pay"])]))
    _r4, d4 = _seclist_json(v4)
    cov4 = (d4 or {}).get("coverage", {})
    check("S5 只有候選的入口列 candidate_only", cov4.get("candidate_only") == ["S-pay"] and "S-pay" in cov4.get("unmapped", []),
          str(cov4)[:400])


def t_seclist_s06_text_json_parity():
    """S6:文字與 JSON 身份、狀態一致;撤除與例外不抹去缺陷;過期核可列問題(凍結 UTC 日期:到期前、當日、過期)。"""
    import datetime as _dt, re as _re
    today = _dt.date(2026, 10, 19)
    v = _seclist_vault("# SlPay\n" + _seclist_block([
        _seclist_ctrl("EX-PAST", reported_status="defect",
                 exception={"decision_ref": "Systems/SlPay#d1", "reason": "下版修", "expires_on": "2026-10-18"}),
        _seclist_ctrl("EX-TODAY", exception={"decision_ref": "Systems/SlPay#d1", "reason": "今天到期", "expires_on": "2026-10-19"}),
        _seclist_ctrl("EX-FUTURE", reported_status="defect",
                 exception={"decision_ref": "Systems/SlPay#d1", "reason": "接受風險", "expires_on": "2026-12-31"}),
        _seclist_ctrl("RET-1", lifecycle="retired", reported_status="defect", retirement_reason="入口拿掉", replacement_id="EX-FUTURE"),
        _seclist_ctrl("BIZ-R", concerns=["business"], lifecycle="retired", retirement_reason="不再用", replacement_id=None),
    ]))
    rcj, doc, _e = _seclist_inproc(v, as_json=True, today=today)
    rct, txt, _e2 = _seclist_inproc(v, as_json=False, today=today)
    doc = doc or {}
    check("S6 兩模式退出碼一致(0)", rcj == rct == 0, f"{rcj} {rct} {_e}{_e2}")
    jset = {(x["id"], x.get("lifecycle"), x.get("reported_status"), x.get("evidence_check"))
            for s in ("records", "retired", "excluded_business") for x in doc.get(s, [])}
    tset = set(_re.findall(r"^- \[([^\]]+)\] \S+ lifecycle=(\S+) reported_status=(\S+) evidence_check=(\S+)", txt or "", _re.M))
    check("S6 文字與 JSON 的身份與狀態集合相同", jset == tset and len(jset) == 5, f"{sorted(jset)}\n{sorted(tset)}")
    check("S6 撤除項在 retired 區且缺陷保留", _seclist_ids(doc.get("retired")) == ["RET-1"]
          and _seclist_rec(doc, "RET-1").get("reported_status") == "defect")
    check("S6 純業務撤除項留在 excluded_business 並顯示 lifecycle",
          _seclist_ids(doc.get("excluded_business")) == ["BIZ-R"] and _seclist_rec(doc, "BIZ-R").get("lifecycle") == "retired")
    def iss(cid):
        return [i.get("kind") for i in _seclist_rec(doc, cid).get("issues", [])]
    check("S6 過期例外列 exception_expired", "exception_expired" in iss("EX-PAST"), str(iss("EX-PAST")))
    check("S6 當日到期列 exception_expires_today 而不算過期", "exception_expires_today" in iss("EX-TODAY")
          and "exception_expired" not in iss("EX-TODAY"), str(iss("EX-TODAY")))
    check("S6 未到期例外不列到期問題", not [k for k in iss("EX-FUTURE") if k.startswith("exception_exp")], str(iss("EX-FUTURE")))
    check("S6 例外不覆蓋 reported_status", _seclist_rec(doc, "EX-FUTURE").get("reported_status") == "defect")
    surf = {s.get("surface_id"): s for s in doc.get("coverage", {}).get("surfaces", [])}
    check("S6 有例外的缺陷仍在入口的 defect 欄", set(surf.get("S-pay", {}).get("defect_control_ids", [])) == {"EX-PAST", "EX-FUTURE"},
          str(surf.get("S-pay")))
    check("S6 文字版也顯示過期問題", "exception_expired" in (txt or ""))
    # 例外的核可決策作廢:無效例外 + 引用錯誤
    v2 = _seclist_vault("# SlPay\n" + _seclist_block([
        _seclist_ctrl("EX-BAD", exception={"decision_ref": "Systems/SlPay#d2", "reason": "舊核可", "expires_on": "2026-12-31"})]))
    rc2, d2, _e3 = _seclist_inproc(v2, today=today)
    check("S6 作廢核可列 invalid_exception 並退出 2",
          rc2 == 2 and "invalid_exception" in [i.get("kind") for i in _seclist_rec(d2, "EX-BAD").get("issues", [])], str(d2)[:800])


def t_seclist_s07_read_only_no_exec():
    """S7:唯讀、無網路、無程序執行;筆記裡的命令與控制字元不會變成操作,文字輸出跳脫、JSON 保留字面。"""
    import hashlib as _h, json as _j, socket as _sock, subprocess as _sp
    v = _seclist_vault()
    pwn = v.parent / "PWNED"
    bait = f"$(touch {pwn}) `touch {pwn}` ; touch {pwn}"
    write(v, "Systems/SlBait.md", "type: system\nstatus: done", body="# bait\n" + _seclist_block([
        _seclist_ctrl("BAIT-1", scope=bait, abuse_case="\x1b[31mRED\x1b[0m ‮evil‬ \x07",
                 enforcement="http://127.0.0.1:9/should-not-open",
                 evidence_refs=[{"kind": "behavior", "node": f"Verification/x; touch {pwn}"}])]))

    def fingerprint():
        out = {}
        for p in sorted(v.rglob("*")):
            if p.is_file():
                st = p.stat()
                out[str(p)] = (_h.sha256(p.read_bytes()).hexdigest(), st.st_mtime_ns, st.st_size)
        return out
    before = fingerprint()
    mod = _load_lumos_inproc()
    blocked = []

    def _deny(*a, **kw):
        blocked.append(a[:1])
        raise RuntimeError("盤點不准開網路或子程序")
    old = (_sock.socket, _sp.Popen, mod.subprocess.run if hasattr(mod, "subprocess") else None)
    _sock.socket, _sp.Popen = _deny, _deny
    try:
        _rcj, doc, _ej = _seclist_inproc(v, as_json=True)
        _rct, txt, _et = _seclist_inproc(v, as_json=False)
    finally:
        _sock.socket, _sp.Popen = old[0], old[1]
    check("S7 沒開網路、沒起子程序", not blocked, str(blocked))
    check("S7 誘餌命令沒有產物", not pwn.exists())
    check("S7 檔案指紋前後一致", fingerprint() == before)
    check("S7 文字輸出沒有原生 ESC、BEL、雙向覆寫字元", txt is not None and "\x1b" not in txt and "‮" not in txt and "\x07" not in txt,
          repr((txt or "")[:300]))
    check("S7 文字輸出把控制字元顯示成可見跳脫", "\\u001b" in (txt or "") and "\\u202e" in (txt or ""), repr((txt or "")[:300]))
    check("S7 JSON 保留原字面值", _seclist_rec(doc, "BAIT-1").get("abuse_case") == "\x1b[31mRED\x1b[0m ‮evil‬ \x07",
          repr(_seclist_rec(doc, "BAIT-1").get("abuse_case")))
    check("S7 誘餌證據路徑只當資料判 missing", _seclist_rec(doc, "BAIT-1").get("evidence_check") == "missing")
    r = run(v, "security", "list", "--help")
    check("S7 命令說明標示唯讀盤點,不是安全驗收", "唯讀盤點" in r.stdout and "不是安全驗收" in r.stdout, r.stdout[:600])
    check("S7 每份輸出標示唯讀盤點,不是安全驗收", "唯讀盤點,不是安全驗收" in (txt or "")
          and "唯讀盤點,不是安全驗收" in _j.dumps(doc, ensure_ascii=False))


def t_seclist_s08_incomplete_read_exit():
    """S8:讀取或列舉失敗 → read_complete=false、退出 2、JSON 仍可解析、正常項保留;合法未驗 → 退出 0 仍 not_assessed。"""
    v = _seclist_vault("# SlPay\n" + _seclist_block([_seclist_ctrl("KEEP-1")]))
    write(v, "Systems/SlBroken.md", "type: system\nstatus: done", body="# broken\n" + _seclist_block([_seclist_ctrl("LOST-1")]))
    (v / "Projects" / "deep").mkdir()
    write(v, "Projects/deep/SlHidden.md", "type: project\nstatus: doing", body="# h\n")
    mod = _load_lumos_inproc()
    orig_read, orig_list = mod._vault_safe_read_rel, mod._vault_safe_list_dir

    def failing_read(root_fd, rel, remaining):
        if rel == "Systems/SlBroken.md":
            raise OSError(5, "模擬讀取失敗")
        return orig_read(root_fd, rel, remaining)
    mod._vault_safe_read_rel = failing_read
    try:
        rc, doc, err = _seclist_inproc(v)
    finally:
        mod._vault_safe_read_rel = orig_read
    check("S8 讀取失敗:退出 2 且 JSON 可解析", rc == 2 and doc is not None, err[:500])
    doc = doc or {}
    check("S8 讀取失敗:read_complete=false", doc.get("read_complete") is False)
    check("S8 讀取失敗列 read_error 指名路徑", bool(_seclist_err(doc, "read_error", "Systems/SlBroken.md")), str(doc.get("errors"))[:500])
    check("S8 讀取失敗不冒充完整:其他項保留", "KEEP-1" in _seclist_ids(doc.get("records")) and "LOST-1" not in _seclist_ids(doc.get("records")))
    calls = []

    def failing_list(fd, rel, *rest):
        calls.append(rel)
        if rel == "Projects/deep":
            raise OSError(13, "模擬列舉失敗")
        return orig_list(fd, rel, *rest)
    mod._vault_safe_list_dir = failing_list
    try:
        rc2, d2, err2 = _seclist_inproc(v)
    finally:
        mod._vault_safe_list_dir = orig_list
    check("S8 列舉失敗:退出 2、read_complete=false、列 enumeration_failed",
          rc2 == 2 and (d2 or {}).get("read_complete") is False and bool(_seclist_err(d2, "enumeration_failed", "Projects/deep")),
          str((d2 or {}).get("errors"))[:500] + err2[:300])
    check("S8 列舉失敗仍保留已讀項", "KEEP-1" in _seclist_ids((d2 or {}).get("records")))
    # 沒有唯一選定圖譜:不猜(find_vault 會取排序第一個,這裡要報錯)
    import tempfile as _tf
    proj = Path(_tf.mkdtemp(prefix="gctl-test-sl-proj-"))
    (proj / ".git").mkdir()
    for nm in ("a-knowledge", "b-knowledge"):
        (proj / "docs" / nm / "Systems").mkdir(parents=True)
    ra = subprocess.run([sys.executable, GRAPHCTL, "security", "list", "--json"], cwd=str(proj), capture_output=True, text=True)
    check("S8 兩個圖譜並存又沒給 --vault:退出 2 並說不猜", ra.returncode == 2 and "不猜" in ra.stderr, ra.stderr[:300])
    (proj / "docs" / "b-knowledge" / "Systems").rmdir()
    (proj / "docs" / "b-knowledge").rmdir()
    rb = subprocess.run([sys.executable, GRAPHCTL, "security", "list", "--json"], cwd=str(proj), capture_output=True, text=True)
    check("S8 只有一個圖譜時自動選它", rb.returncode == 0 and '"purpose": "inventory"' in rb.stdout, rb.stderr[:300])
    v3 = _seclist_vault("# SlPay\n" + _seclist_block([_seclist_ctrl("UNT-1", reported_status="untested", evidence_refs=[])]))
    r3, d3 = _seclist_json(v3)
    check("S8 合法未驗:退出 0、read_complete=true、not_assessed",
          r3.returncode == 0 and (d3 or {}).get("read_complete") is True and (d3 or {}).get("security_verdict") == "not_assessed",
          r3.stdout[:400] + r3.stderr[:300])


def t_seclist_s09_nfc_collision():
    """S9:兩個 Unicode 等價路徑(記憶體列舉樣本)→ 列 normalized_path_collision 與兩個原始出處、退出 2;正常項保留。"""
    import unicodedata as _u
    mod = _load_lumos_inproc()
    v = mkvault()
    a, b = "Systems/Café.md", "Systems/Café.md"
    check("S9 前置:兩個路徑字面不同但 NFC 相同", a != b and _u.normalize("NFC", a) == _u.normalize("NFC", b))
    fm = "---\ntype: system\nstatus: done\n---\n# c\n"
    snap = {"texts": [(a, fm + _seclist_block([_seclist_ctrl("C-A", evidence_refs=[])])),
                      (b, fm + _seclist_block([_seclist_ctrl("C-B", evidence_refs=[])])),
                      ("Systems/SlNormal.md", fm + _seclist_block([_seclist_ctrl("N-1", evidence_refs=[])]))],
            "unreadable": [], "errors": [], "stats": {"files": 3, "bytes": 0}}
    rep = mod._secinv_build(v, snap)
    col = [e for e in rep.get("errors", []) if e.get("kind") == "normalized_path_collision"]
    check("S9 列碰撞錯誤並帶兩個原始出處", col and sorted(col[0].get("paths", [])) == sorted([a, b]), str(rep.get("errors")))
    check("S9 碰撞使 read_complete=false 且退出 2", rep.get("read_complete") is False and mod._secinv_exit_code(rep) == 2)
    ids = _seclist_ids(rep.get("records"))
    check("S9 正常項保留", "N-1" in ids, str(ids))
    check("S9 碰撞的兩篇都不被靜默覆蓋成其中一篇", "C-A" not in ids and "C-B" not in ids, str(ids))


def t_seclist_s10_size_caps():
    """S10:單檔 2MiB、總量 64MiB、10000 檔的上限在解碼與解析前執行;超限退出 2、JSON 仍可解析;讀取請求長度有界。"""
    import json as _j
    MiB = 1024 * 1024
    mod = _load_lumos_inproc()
    v = _seclist_vault()

    def sized(rel, n, cid=None):
        head = "---\ntype: system\nstatus: done\n---\n# big\n" + (_seclist_block([_seclist_ctrl(cid, evidence_refs=[])]) if cid else "")
        pad = n - len(head.encode("utf-8"))
        p = v / rel
        p.write_bytes(head.encode("utf-8") + (("x" * 999 + "\n") * (pad // 1000)).encode() + b"y" * (pad % 1000))
        check(f"S10 前置:{rel} 大小 {n}", p.stat().st_size == n)
    sized("Systems/SlBig.md", 2 * MiB, "BIG-OK")
    sized("Systems/SlBig1.md", 2 * MiB + 1, "BIG-OVER")
    orig_os, orig_from = mod.os, mod.Env.from_texts
    reads, parsed = [], []

    class _OsSpy:
        def __getattr__(self, k):
            return getattr(orig_os, k)

        def read(self, fd, n):
            reads.append(n)
            return orig_os.read(fd, n)

    def spy_from(cls, vault, texts, unreadable=()):
        parsed.extend(texts)
        return orig_from.__func__(cls, vault, texts, unreadable)
    mod.os, mod.Env.from_texts = _OsSpy(), classmethod(spy_from)
    try:
        rc, doc, err = _seclist_inproc(v)
    finally:
        mod.os, mod.Env.from_texts = orig_os, orig_from
    check("S10 單檔超限退出 2、JSON 可解析", rc == 2 and doc is not None, err[:400])
    check("S10 2MiB+1 列 file_too_large", bool(_seclist_err(doc, "file_too_large", "Systems/SlBig1.md")), str((doc or {}).get("errors"))[:400])
    check("S10 剛好 2MiB 照讀", "BIG-OK" in _seclist_ids((doc or {}).get("records")))
    check("S10 超限檔不進解析器", "Systems/SlBig1.md" not in parsed and "Systems/SlBig.md" in parsed, str(parsed)[:300])
    check("S10 每次讀取請求不超過 2MiB+1", reads and max(reads) <= 2 * MiB + 1, str(max(reads) if reads else None))
    # 總量:剛好 64MiB 照讀,多 1 位元組就超限
    (v / "Systems" / "SlBig1.md").unlink()
    have = sum(p.stat().st_size for p in v.rglob("*.md"))
    k = 0
    while have + 2 * MiB <= 64 * MiB:
        sized(f"Projects/F{k:02d}.md", 2 * MiB)
        have += 2 * MiB
        k += 1
    if 64 * MiB - have > 0:
        sized("Projects/Ffill.md", 64 * MiB - have)
    check("S10 前置:總量剛好 64MiB", sum(p.stat().st_size for p in v.rglob("*.md")) == 64 * MiB)
    r1, d1 = _seclist_json(v)
    check("S10 總量剛好 64MiB:退出 0、讀完整", r1.returncode == 0 and (d1 or {}).get("read_complete") is True, r1.stderr[:400])
    (v / "Verification" / "SlZ.md").write_bytes(b"z")
    reads.clear()
    mod.os = _OsSpy()
    try:
        rc2, d2, err2 = _seclist_inproc(v)
    finally:
        mod.os = orig_os
    check("S10 總量 64MiB+1:退出 2、列 total_size_exceeded", rc2 == 2 and bool(_seclist_err(d2, "total_size_exceeded")),
          str((d2 or {}).get("errors"))[:400] + err2[:300])
    check("S10 總量超限仍保留已讀項", "BIG-OK" in _seclist_ids((d2 or {}).get("records")))
    check("S10 總量超限時每次讀取請求仍不超過 2MiB+1(剩餘額度那一半見 t_seclist_g8_read_request_bound)", reads and max(reads) <= 2 * MiB + 1)
    # 檔數:10000 照讀,10001 停
    v2 = mkvault()
    have_n = sum(1 for _ in v2.rglob("*.md"))
    bulk = v2 / "Projects" / "bulk"
    bulk.mkdir()
    for i in range(10000 - have_n):
        (bulk / f"n{i:05d}.md").write_bytes(b"---\ntype: project\n---\n")
    r3, d3 = _seclist_json(v2)
    check("S10 剛好 10000 檔:退出 0", r3.returncode == 0 and (d3 or {}).get("read_complete") is True, r3.stderr[:300])
    (bulk / "n99999.md").write_bytes(b"x")
    r4, d4 = _seclist_json(v2)
    check("S10 第 10001 檔:退出 2、列 too_many_files、JSON 可解析",
          r4.returncode == 2 and bool(_seclist_err(d4, "too_many_files")), r4.stdout[:300] + r4.stderr[:300])
    check("S10 錯誤輸出仍是單一 JSON", d4 is not None and isinstance(_j.loads(r4.stdout), dict))


def t_seclist_s11_change_during_read():
    """S11:讀 A 之後改寫已讀 A、改寫未讀 B、新增檔、刪除檔 → 列不完整並退出 2;沒有變動的對照退出 0。"""
    import os as _os
    mod = _load_lumos_inproc()
    orig_read = mod._vault_safe_read_rel

    def scenario(mutate):
        v = _seclist_vault()
        write(v, "Systems/SlA.md", "type: system\nstatus: done", body="# A\n")
        write(v, "Systems/SlB.md", "type: system\nstatus: done", body="# B\n")
        fired = []

        def hooked(root_fd, rel, remaining):
            res = orig_read(root_fd, rel, remaining)
            if rel == "Systems/SlA.md" and not fired:
                fired.append(1)
                mutate(v)
            return res
        mod._vault_safe_read_rel = hooked
        try:
            rc, doc, _err = _seclist_inproc(v)
        finally:
            mod._vault_safe_read_rel = orig_read
        return rc, doc or {}, fired

    def rewrite(rel, text):
        def f(v):
            p = v / rel
            st = p.stat()
            p.write_text(text, encoding="utf-8")
            _os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 5_000_000_000))
        return f
    rc0, d0, f0 = scenario(lambda v: None)
    check("S11 對照:沒有變動退出 0、read_complete=true", f0 and rc0 == 0 and d0.get("read_complete") is True, str(d0.get("errors"))[:400])
    cases = (("改寫已讀 A", rewrite("Systems/SlA.md", "---\ntype: system\n---\n# A2\n"), "Systems/SlA.md"),
             ("改寫未讀 B", rewrite("Systems/SlB.md", "---\ntype: system\n---\n# B2\n" + _seclist_block([_seclist_ctrl("B-NEW")])),
              "Systems/SlB.md"),
             ("新增檔", lambda v: (v / "Systems" / "SlNew.md").write_text("# new\n", encoding="utf-8"), "Systems/SlNew.md"),
             ("刪除未讀檔", lambda v: (v / "Systems" / "SlB.md").unlink(), "Systems/SlB.md"))
    for label, mut, path in cases:
        rc, d, fired = scenario(mut)
        hits = [e for e in d.get("errors", []) if e.get("kind") == "changed_during_read" and e.get("node") == path]
        check(f"S11 {label}:退出 2、read_complete=false、指名 {path}",
              fired and rc == 2 and d.get("read_complete") is False and bool(hits), str(d.get("errors"))[:600])
        if label == "改寫未讀 B":
            check("S11 讀取中被改的內容不當成有效登記", "B-NEW" not in _seclist_ids(d.get("records")), str(_seclist_ids(d.get("records"))))
    check("S11 輸出附變動偵測的限制說明", any("原子" in x for x in d0.get("limitations", [])), str(d0.get("limitations")))


def t_seclist_s12_fence_refactor():
    """S12:共用圍欄原語抽出後 _visible_lines 原輸出不變(四反引號包範例、波浪號、縮排、未閉合寬鬆回退);
    專用入口嚴格拒絕含標記的未閉合篇章與變體,但不擋沒有標記的舊筆記。預期值照 CommonMark 與 _visible_lines 說明手算。"""
    mod = _load_lumos_inproc()
    def vl(lines, keep=False):
        return list(mod._visible_lines(lines, keep_fenced=keep))
    four = ["a", "````md", "```lumos-security-v1", "{}", "```", "````", "b"]
    check("S12 釘:四反引號包住的範例整段隱藏", vl(four) == [(1, "a"), (7, "b")], str(vl(four)))
    check("S12 釘:keep_fenced 保留內文、跳過外層標記",
          vl(four, True) == [(1, "a"), (3, "```lumos-security-v1"), (4, "{}"), (5, "```"), (7, "b")], str(vl(four, True)))
    check("S12 釘:波浪號圍欄", vl(["x", "~~~", "```", "~~~", "y"]) == [(1, "x"), (5, "y")])
    check("S12 釘:縮排四格不是圍欄", vl(["p", "    ```", "q"]) == [(1, "p"), (2, "    ```"), (3, "q")])
    check("S12 釘:縮排三格仍是圍欄", vl(["p", "   ```", "q", "```", "r"]) == [(1, "p"), (5, "r")])
    check("S12 釘:嚴格讀不完時退回寬鬆", vl(["s", "```py", "t", "```py", "u"]) == [(1, "s"), (5, "u")])
    check("S12 釘:整份未閉合隱藏到檔尾", vl(["a", "```", "b"]) == [(1, "a")])
    regions, unterminated = mod._fence_regions(["s", "```py", "t", "```py", "u"], True)
    check("S12 共用原語回報嚴格讀法的未閉合狀態", unterminated is True and regions == [(1, None)], str((regions, unterminated)))
    regions2, un2 = mod._fence_regions(four, True)
    check("S12 共用原語回報區段", un2 is False and regions2 == [(1, 5)], str(regions2))
    v = _seclist_vault()
    good = _seclist_block([_seclist_ctrl("FENCE-OK")])
    write(v, "Systems/SlMixed.md", "type: system\nstatus: done",
          body="# m\n````markdown\n" + _seclist_block([_seclist_ctrl("EXAMPLE-1")]) + "````\n~~~\n```lumos-security-v1\n~~~\n" + good)
    write(v, "Systems/SlIndent.md", "type: system\nstatus: done", body="# i\n  " + _seclist_block([_seclist_ctrl("IND-1")]))
    write(v, "Systems/SlQuote.md", "type: system\nstatus: done", body="# q\n> ```lumos-security-v1\n> {}\n> ```\n")
    write(v, "Systems/SlTrail.md", "type: system\nstatus: done", body="# t\n" + _seclist_block([_seclist_ctrl("TR-1")]).replace("v1\n", "v1 \n", 1))
    write(v, "Systems/SlCrlf.md", "type: system\nstatus: done", body=_seclist_block([_seclist_ctrl("CRLF-1")]).replace("\n", "\r\n"))
    write(v, "Systems/SlMarkUnclosed.md", "type: system\nstatus: done", body="# u\n提到 lumos-security-v1\n```python\nx\n")
    write(v, "Systems/SlOldUnclosed.md", "type: system\nstatus: done", body="# old\n```python\nx\n")
    write(v, "Systems/SlStrictOnly.md", "type: system\nstatus: done",
          body="# s\n" + _seclist_block([_seclist_ctrl("STRICT-1")]) + "```py\nx\n```py\n")
    _r, doc = _seclist_json(v)
    doc = doc or {}
    ids = _seclist_ids(doc.get("records"))
    check("S12 合法登記與範例混在同篇:只認頂層那塊", "FENCE-OK" in ids and "EXAMPLE-1" not in ids, str(ids))
    check("S12 範例篇不報錯", not [e for e in doc.get("errors", []) if e.get("node") == "Systems/SlMixed.md"], str(doc.get("errors"))[:600])
    for node in ("Systems/SlIndent.md", "Systems/SlQuote.md", "Systems/SlTrail.md"):
        check(f"S12 變體 {node} 列 malformed_block", bool(_seclist_err(doc, "malformed_block", node)), str(doc.get("errors"))[:900])
    check("S12 變體不登記", not ({"IND-1", "TR-1"} & set(ids)), str(ids))
    check("S12 CRLF 行尾照常認", "CRLF-1" in ids, str(ids))
    check("S12 含標記的未閉合篇章列 unclosed_block", bool(_seclist_err(doc, "unclosed_block", "Systems/SlMarkUnclosed.md")))
    check("S12 嚴格讀法未閉合(寬鬆讀法會閉合)也列 unclosed_block、不登記",
          bool(_seclist_err(doc, "unclosed_block", "Systems/SlStrictOnly.md")) and "STRICT-1" not in ids, str(doc.get("errors"))[:600])
    check("S12 沒標記的舊筆記未閉合不報", not [e for e in doc.get("errors", []) if e.get("node") == "Systems/SlOldUnclosed.md"])


def t_seclist_s13_missing_kind_unverified():
    """S13:必要證據缺種類 → missing,補齊也只到 declared_only;已映射的不適用與 verified 入口仍列未驗。"""
    v = _seclist_vault("# SlPay\n" + _seclist_block([
        _seclist_ctrl("K-HALF", required_evidence=["behavior", "review"]),
        _seclist_ctrl("K-FULL", required_evidence=["behavior", "review"],
                 evidence_refs=[{"kind": "behavior", "node": "Verification/SlPass.md"},
                                {"kind": "review", "node": "Verification/SlPass.md"}]),
        _seclist_ctrl("K-NONE", required_evidence=[]),
        _seclist_ctrl("NA-1", reported_status="not_applicable", status_reason="這入口不收卡號"),
        _seclist_ctrl("DEF-1", reported_status="defect", status_reason="漏驗擁有者"),
    ]))
    r, doc = _seclist_json(v)
    doc = doc or {}
    check("S13 退出 0(缺口不是讀取錯誤)", r.returncode == 0, r.stdout[:500] + r.stderr[:300])
    half = _seclist_rec(doc, "K-HALF")
    check("S13 缺 review 種類 → missing", half.get("evidence_check") == "missing", str(half.get("evidence_check")))
    check("S13 缺種類列 missing_kind:review",
          any(i.get("kind") == "missing_kind" and i.get("evidence_kind") == "review" for i in half.get("issues", [])), str(half.get("issues")))
    check("S13 補齊兩種也只到 declared_only", _seclist_rec(doc, "K-FULL").get("evidence_check") == "declared_only")
    check("S13 沒宣告必要證據至少 incomplete", _seclist_rec(doc, "K-NONE").get("evidence_check") == "incomplete")
    check("S13 每項都顯示 kind 只核對宣告對應的限制",
          all(any("宣告" in x for x in rec.get("limitations", [])) for rec in doc.get("records", [])))
    surf = {s.get("surface_id"): s for s in doc.get("coverage", {}).get("surfaces", [])}
    sp = surf.get("S-pay", {})
    check("S13 不適用列 applicability_pending", sp.get("applicability_pending_control_ids") == ["NA-1"], str(sp))
    check("S13 所有映射(含 verified、不適用)都列未驗",
          sorted(sp.get("unverified_control_ids", [])) == ["DEF-1", "K-FULL", "K-HALF", "K-NONE", "NA-1"], str(sp))
    check("S13 缺陷子集另列", sp.get("defect_control_ids") == ["DEF-1"], str(sp))
    check("S13 S-pay 有 active 映射所以不算 unmapped", "S-pay" not in doc.get("coverage", {}).get("unmapped", []))


def t_seclist_integration_gaps():
    """母計劃〈證據交接與首案整合驗收〉六項整合控制在盤點層的預期:都只列缺口、保持 not_assessed,不判通過。
    盤點層做不到的(判準是否獨立、拒絕原因是否正確、執行是否真的到目標)只驗「不升格」,判定屬 P1 人工對照與收證工具,不在本測試宣稱範圍。
    「缺少權限答案」這種待決狀態在登記 schema 沒有對應欄位,不在盤點層。"""
    import datetime as _dt
    today = _dt.date(2026, 10, 19)
    v = _seclist_vault("# SlPay\n" + _seclist_block([
        # ① 權限來源決策被撤銷 / 不存在:列引用錯誤,且不算入口映射
        _seclist_ctrl("I-REVOKED", surfaces=["S-refund"],
                 source={"kind": "requirement", "claim": "撤銷的權限答案", "decision_ref": "Systems/SlPay#d2"}),
        _seclist_ctrl("I-NODEC", surfaces=["S-refund"], source={"kind": "requirement", "claim": "沒有決策", "decision_ref": "Systems/SlPay#d9"}),
        # ② 測試重抄錯的 oracle、故障也翻紅:紀錄自稱 pass 且前提齊全
        _seclist_ctrl("I-ORACLE", evidence_refs=[{"kind": "behavior", "node": "Verification/SlOracleCopy.md"},
                                            {"kind": "fault_sensitivity", "node": "Verification/SlOracleCopy.md"}],
                 required_evidence=["behavior", "fault_sensitivity"]),
        # ③ 缺身分或資源不存在的假拒絕:有 A 合法成功(pass)與 B 被拒(情境無效、pending)成對
        _seclist_ctrl("I-PAIR", evidence_refs=[{"kind": "behavior", "node": "Verification/SlPass.md"},
                                          {"kind": "fault_sensitivity", "node": "Verification/SlPending.md"}],
                 required_evidence=["behavior", "fault_sensitivity"]),
        #    只有 B 被拒、沒有 A 合法對照
        _seclist_ctrl("I-NOPAIR", evidence_refs=[{"kind": "fault_sensitivity", "node": "Verification/SlPending.md"}],
                 required_evidence=["behavior", "fault_sensitivity"]),
        # ④ 編譯錯/零案例/非目標失敗 = 執行無效(紀錄 abandoned),作者仍報 verified
        _seclist_ctrl("I-INVALIDRUN", evidence_refs=[{"kind": "fault_sensitivity", "node": "Verification/SlAbandoned.md"}],
                 required_evidence=["fault_sensitivity"]),
        # ⑤ 換版本或環境後套舊證據:紀錄 stale
        _seclist_ctrl("I-OLDENV", evidence_refs=[{"kind": "behavior", "node": "Verification/SlStale.md"}]),
        # ⑤' 需求修訂改了、作者沒更新紀錄,紀錄仍是 pass:盤點分不出來,只能不升格並列限制
        _seclist_ctrl("I-SRCCHANGED", revision="r2-改過需求"),
    ]))
    write(v, "Verification/SlOracleCopy.md", "type: verification\nstatus: pass\nvalid_under: 本機\nrevalidate_when: 改判準時",
          body="# 預期值是照實作算出來的(判準不獨立),故障版仍翻紅\n")
    rc, doc, _err = _seclist_inproc(v, today=today)
    doc = doc or {}
    refs = {e.get("id") for e in _seclist_err(doc, "reference_error") if e.get("field") == "source"}
    check("整合① 撤銷或不存在的決策列引用錯誤、退出 2", rc == 2 and {"I-REVOKED", "I-NODEC"} <= refs, str(doc.get("errors"))[:600])
    check("整合① 撤銷的項仍列出,不悄悄消失", {"I-REVOKED", "I-NODEC"} <= set(_seclist_ids(doc.get("records"))))
    surf = {s.get("surface_id"): s for s in doc.get("coverage", {}).get("surfaces", [])}
    check("整合① 撤銷決策的護欄不算入口映射", "S-refund" in doc.get("coverage", {}).get("unmapped", [])
          and surf.get("S-refund", {}).get("mapped_control_ids") == [], str(surf.get("S-refund")))
    ora = _seclist_rec(doc, "I-ORACLE")
    # ②與⑤之二 盤點層分不出「判準重抄」「來源改了」與正常的 pass(fixture 只差 id 或 revision),這兩條只驗不升格,不宣稱偵測得到
    check("整合② 只驗不升格:pass 證據一律只到 declared_only、reported_status 照原樣、列「不核對報告內容」的限制",
          ora.get("evidence_check") == "declared_only" and ora.get("reported_status") == "verified"
          and any("不核對報告內容" in x for x in ora.get("limitations", [])), str(ora.get("limitations")))
    check("整合③ 有 A 合法對照、B 拒絕情境無效:incomplete", _seclist_rec(doc, "I-PAIR").get("evidence_check") == "incomplete")
    nop = _seclist_rec(doc, "I-NOPAIR")
    check("整合③ 沒有 A 合法對照:缺 behavior 種類、missing", nop.get("evidence_check") == "missing"
          and any(i.get("kind") == "missing_kind" and i.get("evidence_kind") == "behavior" for i in nop.get("issues", [])), str(nop.get("issues")))
    inv_run = _seclist_rec(doc, "I-INVALIDRUN")
    check("整合④ 執行無效:那筆證據判 incomplete(來源 status=abandoned),作者的 verified 照原樣保留但不升格",
          inv_run.get("evidence_check") == "incomplete" and inv_run.get("reported_status") == "verified"
          and [(e.get("status"), e.get("check")) for e in inv_run.get("evidence", [])] == [("abandoned", "incomplete")],
          str(inv_run.get("evidence")))
    check("整合⑤ 舊證據 stale", _seclist_rec(doc, "I-OLDENV").get("evidence_check") == "stale")
    chg = _seclist_rec(doc, "I-SRCCHANGED")
    check("整合⑤之二 只驗不升格:來源改了但紀錄仍 pass 時盤點分不出,只到 declared_only 並列「來源修訂與證據適用性未核對」",
          chg.get("evidence_check") == "declared_only" and any("來源修訂與證據適用性未核對" in x for x in chg.get("limitations", [])),
          str(chg.get("limitations")))
    # ⑥ 清單完整(所有入口都有引用有效的 active 護欄、沒有任何錯誤),但仍有未驗與過期例外
    v6 = _seclist_vault("# SlPay\n" + _seclist_block([
        _seclist_ctrl("F-PAY", surfaces=["S-pay"]),
        _seclist_ctrl("F-REF", surfaces=["S-refund"], reported_status="untested", evidence_refs=[],
                 exception={"decision_ref": "Systems/SlPay#d1", "reason": "暫時接受", "expires_on": "2026-01-01"}),
    ]))
    rc6, d6, _e6 = _seclist_inproc(v6, today=today)
    d6 = d6 or {}
    cov6 = d6.get("coverage", {})
    check("整合⑥ 前置:清單完整——沒有錯誤、讀取完整、登記完整、入口盤點已知且沒有未映射",
          rc6 == 0 and d6.get("errors") == [] and d6.get("read_complete") is True and d6.get("registration_complete") is True
          and cov6.get("status") == "known_inventory" and cov6.get("unmapped") == [], str(d6.get("errors"))[:400] + str(cov6)[:300])
    s6 = {s.get("surface_id"): s for s in cov6.get("surfaces", [])}
    check("整合⑥ 完整清單也照列未驗(盤點層的 unverified 恆列全部映射;這條只釘「清單完整不會讓未驗消失」)", s6.get("S-pay", {}).get("unverified_control_ids") == ["F-PAY"]
          and s6.get("S-refund", {}).get("unverified_control_ids") == ["F-REF"], str(s6)[:400])
    fref = _seclist_rec(d6, "F-REF")
    check("整合⑥ 未驗與過期例外照列、證據 missing、仍 not_assessed",
          fref.get("evidence_check") == "missing" and "exception_expired" in [i.get("kind") for i in fref.get("issues", [])]
          and d6.get("security_verdict") == "not_assessed", str(fref.get("issues")))



def t_infra_before_react_stack_key():
    """[前端框架從vue分出 交界條款,跟 Projects/前端知識與風險詞_計劃 的順序約定]_stack_key_for_file 先判 infra 再判 React/vue:
    React 專案裡 e2e/ 資料夾下的 .ts/.tsx 判 infra、不判 react;src/ 底下的 .tsx 判 react。翻紅:把 infra 規則移到前端判斷之後 → 前兩條紅。"""
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-infrareact-"))
    (d / "package.json").write_text('{"dependencies": {"react": "^19"}}', encoding="utf-8")
    m._WORKTREE_TEXT_CACHE.clear()
    k = lambda f: m._stack_key_for_file(f, str(d))  # noqa: E731
    check("交界:e2e/ 底下的 .ts → infra", k("e2e/order.spec.ts") == "infra" and k("e2e/helpers/db.ts") == "infra", f"{k('e2e/order.spec.ts')} {k('e2e/helpers/db.ts')}")
    check("交界:e2e/ 底下的 .tsx → infra(不判 react)", k("e2e/fixtures/Page.tsx") == "infra", str(k("e2e/fixtures/Page.tsx")))
    check("交界:src/ 底下的 .tsx → react", k("src/App.tsx") == "react" and k("src/api/orders.ts") == "react", f"{k('src/App.tsx')} {k('src/api/orders.ts')}")
    check("交界 對照:src/ 底下的 e2e 資料夾是產品程式,照判 react", k("src/e2e/cipher.ts") == "react", str(k("src/e2e/cipher.ts")))


# ── security list 代碼審 r1 修正(governance/review-reports/code-資安護欄唯讀盤點/r1-intake.md G1 到 G8)──────────
# 預期值照子計劃〈鍵的必填規則〉〈CLI契約〉〈輸出契約〉與 intake 的裁定手寫。

_SECLIST_WEIRD = ([], {}, 0, 1.5, True, None, "\ud800", "a\ud800", [[]], [{}], ["\ud800"], [1])
_SECLIST_NULLABLE = ("scope", "trust_boundary", "enforcement", "legitimate_control", "abuse_case",
                "status_reason", "owner", "revalidate_when")


def _seclist_set_path(obj, path, value):
    cur = obj
    for k in path[:-1]:
        cur = cur[k]
    cur[path[-1]] = value


def _seclist_fuzz_legal(path, value):
    """子計劃〈鍵的必填規則〉:哪些(欄位, 值)本身合法。合法的不該退出 2;其餘都是 schema 或引用錯誤。"""
    head = path[0]
    if value is None and len(path) == 2 and path[0] in ("c", "r") and path[1] in (*_SECLIST_NULLABLE, "exception", "replacement_id"):
        return True
    if value == [] and type(value) is list and path in (("c", "assets"), ("c", "surfaces"), ("c", "required_evidence"),
                                                        ("c", "evidence_refs"), ("top", "controls"),
                                                        ("inv", "surfaces", 0, "asset_ids")):
        return True
    return head == "never"


def t_seclist_g1_field_type_fuzz():
    """G1:控制項、inventory、頂層每個欄位依序換成容器、數字、布林、null、代理字元:不得崩潰;
    JSON 可解析且能編成 UTF-8;不合法的退出 2;同庫正常控制項照列。"""
    import copy as _cp, json as _j
    v = _seclist_vault()
    write(v, "Systems/SlGood.md", "type: system\nstatus: done", body="# g\n" + _seclist_block([_seclist_ctrl("GOOD-1")]))
    base_c = _seclist_ctrl("FZ-1", exception={"decision_ref": "Systems/SlPay#d1", "reason": "r", "expires_on": "2026-12-31"})
    base_ret = _seclist_ctrl("FZ-R", lifecycle="retired", retirement_reason="拿掉", replacement_id="GOOD-1")
    paths = [("c", k) for k in base_c] + [("c", "source", k) for k in ("kind", "claim", "decision_ref")] \
        + [("c", "evidence_refs", 0, k) for k in ("kind", "node")] + [("c", "exception", k) for k in base_c["exception"]] \
        + [("r", "retirement_reason"), ("r", "replacement_id")] \
        + [("inv", k) for k in ("revision", "decision_ref", "assets", "surfaces")] \
        + [("inv", "assets", 0, "id"), ("inv", "assets", 0, "description"), ("inv", "surfaces", 0, "id"),
           ("inv", "surfaces", 0, "asset_ids"), ("inv", "surfaces", 0, "description"), ("inv", "surfaces", 0, "asset_ids", 0)] \
        + [("top", "schema_version"), ("top", "controls"), ("top", "inventory")]
    crashes, wrong_rc, lost_good, bad_json = [], [], [], []
    inv_note = v / "Systems" / "SlInv.md"
    for path in paths:
        for val in _SECLIST_WEIRD:
            c, ret, inv = _cp.deepcopy(base_c), _cp.deepcopy(base_ret), _seclist_inventory()
            top = {"schema_version": 1, "controls": [c, ret]}
            target = {"c": c, "r": ret, "inv": inv, "top": top}[path[0]]
            _seclist_set_path(target, path[1:], _cp.deepcopy(val))
            if path[0] == "top" and path[1] == "controls":
                top["controls"] = _cp.deepcopy(val)
            (v / "Systems" / "SlFz.md").write_text("---\ntype: system\nstatus: done\n---\n# fz\n```lumos-security-v1\n"
                                                    + _j.dumps(top, ensure_ascii=True) + "\n```\n", encoding="utf-8")
            inv_note.write_text("---\ntype: system\nstatus: done\n---\n# inv\n```lumos-security-v1\n"
                                + _j.dumps({"schema_version": 1, "controls": [], "inventory": inv}, ensure_ascii=True)
                                + "\n```\n", encoding="utf-8")
            label = f"{'.'.join(map(str, path))}={val!r}"
            try:
                rc, doc, _err = _seclist_inproc(v)
            except Exception as e:      # 指令自己崩潰:就是本題要抓的
                crashes.append(f"{label}: {type(e).__name__}")
                continue
            if doc is None:
                bad_json.append(label)
                continue
            want = 0 if _seclist_fuzz_legal(path, val) else 2
            if rc != want:
                wrong_rc.append(f"{label}: rc={rc} 預期 {want}")
            if "GOOD-1" not in _seclist_ids(doc.get("records")):
                lost_good.append(label)
    total = len(paths) * len(_SECLIST_WEIRD)
    check(f"G1 前置:{total} 種替換都跑到", total > 400, str(total))
    check("G1 沒有任何替換讓指令崩潰", not crashes, "; ".join(crashes[:15]) + f"(共 {len(crashes)})")
    check("G1 每次都輸出單一可解析 JSON", not bad_json, "; ".join(bad_json[:10]))
    check("G1 不合法的值都退出 2、合法的退出 0", not wrong_rc, "; ".join(wrong_rc[:15]) + f"(共 {len(wrong_rc)})")
    check("G1 同庫正常控制項照列", not lost_good, "; ".join(lost_good[:10]))


def t_seclist_g2_output_contract():
    """G2:JSON 模式恆為單一合法 UTF-8 JSON(代理字元、雙向控制、行段分隔一律跳脫,讀回值不變);
    選圖譜失敗在 --json 也輸出 JSON 並退出 2;文字模式自由欄位有長度上限並標明是登記內容、不是指令。"""
    import json as _j
    r = subprocess.run([sys.executable, GRAPHCTL, "--vault", "/definitely-not-a-vault-sl", "security", "list", "--json"],
                       capture_output=True, text=True)
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = None
    check("G2 --vault 不存在:--json 仍輸出單一 JSON、退出 2", r.returncode == 2 and isinstance(d, dict), r.stdout[:300] + r.stderr[:300])
    check("G2 選圖譜失敗的 JSON 帶錯誤與不完整狀態", isinstance(d, dict) and d.get("read_complete") is False
          and d.get("security_verdict") == "not_assessed" and any(e.get("kind") == "vault_selection_failed" for e in d.get("errors", [])),
          str(d)[:400])
    v = _seclist_vault()
    long_text = "要求" * 3000
    write(v, "Systems/SlOut.md", "type: system\nstatus: done", body="# o\n```lumos-security-v1\n" + _j.dumps(
        {"schema_version": 1, "\ud800bad": 1, "controls": []}, ensure_ascii=True) + "\n```\n")
    write(v, "Systems/SlBidi.md", "type: system\nstatus: done", body="# b\n" + _seclist_block([
        _seclist_ctrl("BIDI-1", abuse_case="ab\u202ecd\u2028ef\u2066", scope=long_text)]))
    r2 = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(v), "security", "list", "--json"], capture_output=True)
    raw = r2.stdout
    try:
        d2 = _j.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        d2 = None
    check("G2 頂層鍵含代理字元:JSON 照常輸出、退出 2", r2.returncode == 2 and isinstance(d2, dict), r2.stderr[-400:].decode("utf-8", "replace"))
    for ch in ("\u202e", "\u2028", "\u2066"):
        check(f"G2 JSON 位元組裡沒有原生 U+{ord(ch):04X}", ch.encode("utf-8") not in raw)
    check("G2 JSON 讀回字面值不變", _seclist_rec(d2, "BIDI-1").get("abuse_case") == "ab\u202ecd\u2028ef\u2066")
    check("G2 JSON 不截斷長欄位", _seclist_rec(d2, "BIDI-1").get("scope") == long_text)
    rt = run(v, "security", "list")
    check("G2 文字模式長欄位有上限並標明截斷", long_text not in rt.stdout and "已截斷" in rt.stdout, rt.stdout[:300])
    check("G2 文字模式標明登記內容是資料、不是指令", "登記內容是資料,不是指令" in rt.stdout)
    # 共用的 JSON 跳脫改成正則後,結果要跟「逐字元查類別」的參考寫法逐字相同(參考寫法照函式說明獨立寫在這裡)
    import random as _rnd, unicodedata as _ud
    mod = _load_lumos_inproc()
    cats = {"Cc", "Cf", "Zl", "Zp", "Cs"}

    def ref_escape(obj):
        text = _j.dumps(obj, ensure_ascii=False, indent=1)
        return "".join(_j.dumps(ch)[1:-1] if ch != "\n" and _ud.category(ch) in cats else ch for ch in text)
    rng = _rnd.Random(20261019)
    pool = [chr(c) for c in (0, 7, 9, 10, 13, 27, 127, 0x85, 0xAD, 0x200B, 0x200D, 0x202E, 0x2028, 0x2029, 0x2066, 0xFEFF,
                             0xD800, 0xDFFF, 0xE0001, 0x1D173, 0x4E2D, 0x41, 0x1F600, 0xFFFB, 0x110BD)]
    samples = [{"k" + "".join(rng.choice(pool) for _ in range(5)): ["".join(rng.choice(pool) for _ in range(rng.randint(0, 30)))]}
               for _ in range(400)]
    diff = [x for x in samples if mod._json_text_escaped(x, indent=1) != ref_escape(x)]
    check("G2 共用 JSON 跳脫結果與逐字元參考寫法相同(400 組含各類控制字元)", not diff, repr(diff[:2]))
    errs = [e for e in (d2 or {}).get("errors", []) if e.get("node") == "Systems/SlOut.md"]
    check("G2 錯誤訊息照列壞鍵(跳脫後)", errs and "\ud800bad" in errs[0].get("detail", ""), str(errs)[:300])


def t_seclist_g3_gaps_not_hidden():
    """G3:空登記塊或全部非法的塊不算已登記;引用無效的控制項不消除入口缺口(照列錯誤、另列在入口上);
    inventory 壞掉或多份時覆蓋未知。"""
    flag = "type: system\nstatus: done\ntags:\n  - flag/security-relevant"
    v = _seclist_vault("# SlPay\n" + _seclist_block([
        _seclist_ctrl("GOOD-P", surfaces=["S-pay"]),
        _seclist_ctrl("BADREF-R", surfaces=["S-refund"],
                 source={"kind": "requirement", "claim": "退款要擁有者", "decision_ref": "Systems/SlPay#d9"}),
        _seclist_ctrl("BADEV-R", surfaces=["S-refund"], evidence_refs=[{"kind": "behavior", "node": "Verification/SlNope.md"}]),
    ]))
    write(v, "Systems/SlEmpty.md", flag, body="# e\n" + _seclist_block([]))
    write(v, "Systems/SlAllBad.md", flag, body="# a\n" + _seclist_block([{"id": "x"}]))
    write(v, "Systems/SlNoBlock.md", flag, body="# n\n")
    write(v, "Systems/SlFlagGood.md", flag, body="# fg\n" + _seclist_block([_seclist_ctrl("FLAG-OK", source={
        "kind": "requirement", "claim": "另一句要求", "decision_ref": "Systems/SlPay#d1"})]))
    _r, doc = _seclist_json(v)
    doc = doc or {}
    un = doc.get("unregistered_nodes", [])
    check("G3 空登記塊不算已登記", "Systems/SlEmpty.md" in un, str(un))
    check("G3 全部非法的塊不算已登記", "Systems/SlAllBad.md" in un, str(un))
    check("G3 有標籤沒塊列出", "Systems/SlNoBlock.md" in un, str(un))
    check("G3 有合法條目的標籤節點不列", "Systems/SlFlagGood.md" not in un, str(un))
    surf = {s.get("surface_id"): s for s in doc.get("coverage", {}).get("surfaces", [])}
    check("G3 引用無效的控制項不消除缺口:S-refund 仍 unmapped", "S-refund" in doc.get("coverage", {}).get("unmapped", [])
          and surf.get("S-refund", {}).get("mapped_control_ids") == [], str(surf.get("S-refund")))
    check("G3 引用無效的控制項另列在入口上", sorted(surf.get("S-refund", {}).get("invalid_reference_control_ids", []))
          == ["BADEV-R", "BADREF-R"], str(surf.get("S-refund")))
    check("G3 引用無效的控制項照列在主清單並標明", _seclist_rec(doc, "BADREF-R").get("references_valid") is False
          and _seclist_rec(doc, "GOOD-P").get("references_valid") is True)
    check("G3 合法映射照算", surf.get("S-pay", {}).get("mapped_control_ids") == ["FLAG-OK", "GOOD-P"], str(surf.get("S-pay")))
    # 只有空登記塊:registration_complete 不得為 true
    v0 = mkvault()
    write(v0, "Systems/SlOnlyEmpty.md", "type: system\nstatus: done", body="# e\n" + _seclist_block([]))
    _r0, d0 = _seclist_json(v0)
    check("G3 只有空登記塊:registration_complete=false", (d0 or {}).get("registration_complete") is False)
    # inventory 核可依據失效、多份 inventory
    vb = _seclist_vault("# SlPay\n" + _seclist_block([_seclist_ctrl("C-1")]), inventory=False)
    bad_inv = _seclist_inventory()
    bad_inv["decision_ref"] = "Systems/SlPay#d9"
    write(vb, "Systems/SlInv.md", "type: system\nstatus: done", body="# inv\n" + _seclist_block([], bad_inv))
    rb, db = _seclist_json(vb)
    check("G3 inventory 核可依據失效:inventory_error、覆蓋未知、退出 2",
          rb.returncode == 2 and bool(_seclist_err(db, "inventory_error", "Systems/SlInv.md"))
          and (db or {}).get("coverage", {}).get("status") == "unknown", str((db or {}).get("errors"))[:400])
    vm = _seclist_vault("# SlPay\n" + _seclist_block([_seclist_ctrl("C-1")]))
    write(vm, "Systems/SlInv2.md", "type: system\nstatus: done", body="# inv2\n" + _seclist_block([], _seclist_inventory()))
    rm_, dm = _seclist_json(vm)
    check("G3 兩份 inventory:列錯誤、不任選、覆蓋未知", rm_.returncode == 2 and bool(_seclist_err(dm, "inventory_error"))
          and (dm or {}).get("coverage", {}).get("status") == "unknown", str((dm or {}).get("errors"))[:400])


def t_seclist_g4_read_guards():
    """G4:中間目錄在列舉後或列舉中被換成捷徑都不跟;JSON 與目錄巢狀過深都退出 2 且輸出 JSON;
    圖譜根或自動找到的 docs/*-knowledge 是捷徑時拒讀;--vault 指到不像圖譜的目錄是輸入錯誤。"""
    mod = _load_lumos_inproc()
    _seclist_g4_swap_checks(mod)
    _seclist_g4_deep_checks(mod)
    _seclist_g4_vault_checks(mod)


def _seclist_g4_spy_run(mod, v, hook_name, hook):
    """換掉 mod 的一支讀取原語(hook 包住原本那支),同時記下每次 os.open 開到的 inode;回 (rc, JSON, 開過的 inode)。"""
    orig_hook, orig_os = getattr(mod, hook_name), mod.os
    opened = []

    class _OsSpy:
        def __getattr__(self, k):
            return getattr(orig_os, k)

        def open(self, *a, **kw):
            fd = orig_os.open(*a, **kw)
            try:
                opened.append(orig_os.fstat(fd).st_ino)
            except OSError:
                pass
            return fd
    setattr(mod, hook_name, hook(orig_hook))
    mod.os = _OsSpy()
    try:
        rc, doc, _err = _seclist_inproc(v)
    finally:
        setattr(mod, hook_name, orig_hook)
        mod.os = orig_os
    return rc, doc or {}, opened


def _seclist_g4_swap_case():
    """圖譜裡有 Systems/Sub/N.md,圖譜外有同名哨兵目錄 → (圖譜, 外部目錄, 外部兩個 inode)。"""
    v = _seclist_vault()
    (v / "Systems" / "Sub").mkdir()
    (v / "Systems" / "Sub" / "N.md").write_text("---\ntype: system\n---\n# n\n", encoding="utf-8")
    out = v.parent / "outside-sub"
    out.mkdir()
    (out / "N.md").write_text("SENTINEL-DIR\n", encoding="utf-8")
    return v, out, {out.stat().st_ino, (out / "N.md").stat().st_ino}


def _seclist_g4_do_swap(v, out):
    """把 Systems/Sub 換成指向圖譜外的捷徑(只換一次)。"""
    import os as _os
    sub = v / "Systems" / "Sub"
    if not sub.is_symlink():
        (sub / "N.md").unlink()
        sub.rmdir()
        _os.symlink(str(out), str(sub))


def _seclist_g4_swap_checks(mod):
    """G4 (a)(b):列舉後、列舉中把中間目錄換成捷徑。"""
    # (a) 列舉後、讀檔前把中間目錄換成捷徑
    v, out, out_inos = _seclist_g4_swap_case()

    def after_enum(orig):
        def h(root_fd, rel, remaining):
            if rel == "Systems/Sub/N.md":
                _seclist_g4_do_swap(v, out)
            return orig(root_fd, rel, remaining)
        return h
    rc, doc, opened = _seclist_g4_spy_run(mod, v, "_vault_safe_read_rel", after_enum)
    check("G4 讀檔前中間目錄換成捷徑:外部目錄與檔從沒被開", not (out_inos & set(opened)), str(out_inos & set(opened)))
    check("G4 讀檔前中間目錄換成捷徑:列錯誤、退出 2", rc == 2 and any(e.get("node") == "Systems/Sub/N.md" for e in doc.get("errors", [])),
          str(doc.get("errors"))[:400])
    check("G4 外部哨兵內容零外洩", "SENTINEL-DIR" not in str(doc))
    # (b) 列舉中:列完 Systems 這層、還沒進 Sub 之前換掉
    v2, out2, out2_inos = _seclist_g4_swap_case()

    def during_enum(orig):
        def h(fd, rel, *rest):
            res = orig(fd, rel, *rest)
            if rel == "Systems":
                _seclist_g4_do_swap(v2, out2)
            return res
        return h
    rc2, doc2, opened2 = _seclist_g4_spy_run(mod, v2, "_vault_safe_list_dir", during_enum)
    check("G4 列舉中子目錄換成捷徑:外部目錄從沒被開", not (out2_inos & set(opened2)), str(out2_inos & set(opened2)))
    check("G4 列舉中子目錄換成捷徑:退出 2", rc2 == 2, str(doc2.get("errors"))[:400])


def _seclist_g4_deep_checks(mod):
    """G4 (c)(d):JSON 與目錄巢狀過深。"""
    import os as _os, sys as _sys
    # (c) 200000 層巢狀 JSON
    v3 = _seclist_vault()
    write(v3, "Systems/SlDeep.md", "type: system\nstatus: done",
          body="# d\n```lumos-security-v1\n" + "[" * 200000 + "]" * 200000 + "\n```\n")
    rc3, d3, e3 = _seclist_inproc(v3)
    check("G4 200000 層 JSON:json_invalid、退出 2、JSON 照出", rc3 == 2 and bool(_seclist_err(d3, "json_invalid", "Systems/SlDeep.md")), e3[:300])
    # (d) 目錄巢狀過深(把遞迴上限壓低,讓目錄深度確實超過它)
    v4 = _seclist_vault()
    here = _os.getcwd()
    _os.chdir(v4 / "Projects")
    try:
        for i in range(300):
            _os.mkdir(f"d{i}")
            _os.chdir(f"d{i}")
    finally:
        _os.chdir(here)
    old_lim = _sys.getrecursionlimit()
    import inspect as _insp
    _sys.setrecursionlimit(len(_insp.stack()) + 250)
    try:
        rc4, d4, e4 = _seclist_inproc(v4)
    except RecursionError as e:
        rc4, d4, e4 = None, None, f"RecursionError 沒被接住: {e}"
    finally:
        _sys.setrecursionlimit(old_lim)
    check("G4 目錄巢狀過深:enumeration_failed、退出 2", rc4 == 2 and any(
        e.get("kind") == "enumeration_failed" and "巢狀太深" in e.get("detail", "") for e in (d4 or {}).get("errors", [])),
          str(e4)[:300] + str((d4 or {}).get("errors"))[:300])


def _seclist_g4_vault_checks(mod):
    """G4 (e)(f):圖譜根或自動找到的圖譜是捷徑、--vault 不像圖譜。"""
    import os as _os
    # (e) 圖譜根本身是捷徑;自動找到的 docs/x-knowledge 是捷徑
    v5 = _seclist_vault("# SlPay\n" + _seclist_block([_seclist_ctrl("ROOT-1")]))
    link = v5.parent / "kg-link"
    _os.symlink(str(v5), str(link))
    r5 = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(link), "security", "list", "--json"], capture_output=True, text=True)
    check("G4 --vault 是捷徑:拒讀、退出 2、沒有登記內容", r5.returncode == 2 and "ROOT-1" not in r5.stdout and '"read_complete": false' in r5.stdout,
          r5.stdout[:300] + r5.stderr[:200])
    snap5 = mod.load_vault_safe(link)
    check("G4 讀取家族自己也拒讀捷徑根(不靠選圖譜那道)", snap5["texts"] == []
          and any(e.get("kind") == "symlink_rejected" and e.get("node") == "." for e in snap5["errors"]), str(snap5["errors"])[:300])
    sv5, serr5 = mod._secinv_select_vault(str(link), Path.cwd())
    check("G4 選圖譜自己也拒絕捷徑(不靠讀取那道)", sv5 is None and "捷徑" in (serr5 or ""), str(serr5))
    import tempfile as _tf
    proj = Path(_tf.mkdtemp(prefix="gctl-test-sl-link-"))
    (proj / ".git").mkdir()
    (proj / "docs").mkdir()
    _os.symlink(str(v5), str(proj / "docs" / "x-knowledge"))
    r6 = subprocess.run([sys.executable, GRAPHCTL, "security", "list", "--json"], cwd=str(proj), capture_output=True, text=True)
    check("G4 自動找到的 docs/*-knowledge 是捷徑:拒讀、退出 2", r6.returncode == 2 and "ROOT-1" not in r6.stdout, r6.stdout[:300] + r6.stderr[:200])
    # (f) --vault 指到不像圖譜的目錄
    plain = Path(_tf.mkdtemp(prefix="gctl-test-sl-plain-"))
    (plain / "notes.md").write_text("# hi\n", encoding="utf-8")
    r7 = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(plain), "security", "list", "--json"], capture_output=True, text=True)
    check("G4 --vault 不像圖譜:輸入錯誤、退出 2,不當零登記", r7.returncode == 2 and '"vault_selection_failed"' in r7.stdout, r7.stdout[:300])


def t_seclist_g7_scale():
    """G7:大量登記(12000 條、4000 個入口)與大量 Invariant 來源(2000 條)都在時間內完成;
    列舉的總項目數(含非 .md 與目錄)有上限,超過記 enumeration_failed。"""
    import time as _t
    MiB = 1024 * 1024
    v = _seclist_vault(inventory=False)
    n_s, per = 4000, 3
    inv = {"revision": "i", "decision_ref": "Systems/SlPay#d1", "assets": [{"id": "A1", "description": "d"}],
           "surfaces": [{"id": f"S{i}", "asset_ids": ["A1"], "description": "d"} for i in range(n_s)]}
    write(v, "Systems/SlInv.md", "type: system\nstatus: done", body="# inv\n" + _seclist_block([], inv))
    k = 0
    for part in range(8):
        ctrls = []
        for _ in range(n_s * per // 8):
            ctrls.append(_seclist_ctrl(f"C{k}", surfaces=[f"S{k % n_s}"], evidence_refs=[],
                                  source={"kind": "requirement", "claim": f"要求 {k}", "decision_ref": "Systems/SlPay#d1"}))
            k += 1
        write(v, f"Systems/SlBulk{part}.md", "type: system\nstatus: done", body="# b\n" + _seclist_block(ctrls))
    check("G7 前置:每篇不超過單檔上限", all((v / "Systems" / f"SlBulk{p}.md").stat().st_size < 2 * MiB for p in range(8)))
    t0 = _t.monotonic()
    rc, doc, _err = _seclist_inproc(v)
    dt = _t.monotonic() - t0
    check(f"G7 12000 條、4000 入口在 12 秒內(實測 {dt:.1f}s)", dt < 12 and rc == 0 and len((doc or {}).get("records", [])) == k,
          f"rc={rc} {_err[:200]}")
    # 3000 條 Invariant,每條各被一個控制項引用(分三篇放,每篇不超過單檔上限)
    v2 = _seclist_vault()
    claims = [f"合約第 {i} 條" for i in range(3000)]
    write(v2, "Systems/SlBigInv.md", "type: system\nstatus: done\nsummary: |-\n" + "\n".join(f"  KEY:★INVARIANT★ {c} [test:t_x]" for c in claims))
    for part in range(3):
        write(v2, f"Systems/SlRefs{part}.md", "type: system\nstatus: done", body="# r\n" + _seclist_block([
            _seclist_ctrl(f"I{i}", evidence_refs=[], source={"kind": "invariant", "node": "Systems/SlBigInv", "exact_claim": c,
                                                         "decision_ref": "Systems/SlPay#d1"})
            for i, c in enumerate(claims) if i % 3 == part]))
    t1 = _t.monotonic()
    rc2, d2, _e2 = _seclist_inproc(v2)
    dt2 = _t.monotonic() - t1
    check(f"G7 3000 條 Invariant 來源在 6 秒內(實測 {dt2:.1f}s)", dt2 < 6 and rc2 == 0 and len((d2 or {}).get("records", [])) == 3000,
          f"rc={rc2} {str((d2 or {}).get('errors'))[:200]}")
    # 總項目數上限
    v3 = mkvault()
    junk = v3 / "Projects" / "junk"
    junk.mkdir()
    mod = _load_lumos_inproc()
    cap = mod._VAULT_SAFE_ENTRIES_MAX
    check("G7 前置:項目上限是 50000", cap == 50000, str(cap))
    for i in range(cap + 1):
        (junk / f"x{i}.png").write_bytes(b"")
    r3, d3 = _seclist_json(v3)
    check("G7 總項目數超過上限:enumeration_failed、退出 2", r3.returncode == 2 and any(
        e.get("kind") == "enumeration_failed" and "項目" in e.get("detail", "") for e in (d3 or {}).get("errors", [])),
          str((d3 or {}).get("errors"))[:300])


def t_seclist_g8_key_rules():
    """G8:子計劃〈鍵的必填規則〉逐項反例:每個都要列錯誤並退出 2,同庫正常項照列。"""
    cases = [
        ("id 帶空白", _seclist_ctrl("a b"), "invalid_record"),
        ("id 中文", _seclist_ctrl("中文"), "invalid_record"),
        ("id 帶斜線", _seclist_ctrl("a/b"), "invalid_record"),
        ("unclassified 與 security 並存", _seclist_ctrl("K-UNC", concerns=["unclassified", "security"]), "invalid_record"),
        ("concerns 空", _seclist_ctrl("K-EMPTY", concerns=[]), "invalid_record"),
        ("concerns 重複", _seclist_ctrl("K-DUP", concerns=["security", "security"]), "invalid_record"),
        ("active 帶 retirement_reason", _seclist_ctrl("K-RR", retirement_reason="x"), "invalid_record"),
        ("active 帶 replacement_id", _seclist_ctrl("K-RI", replacement_id=None), "invalid_record"),
        ("retired 缺 retirement_reason", {k: v for k, v in _seclist_ctrl("K-NORR", lifecycle="retired", replacement_id=None).items()},
         "invalid_record"),
        ("retired 的 retirement_reason 空白", _seclist_ctrl("K-RB", lifecycle="retired", retirement_reason="  ", replacement_id=None),
         "invalid_record"),
        ("retired 的 replacement_id 是數字", _seclist_ctrl("K-RN", lifecycle="retired", retirement_reason="x", replacement_id=7),
         "invalid_record"),
        ("retired 的 replacement_id 指自己", _seclist_ctrl("K-SELF", lifecycle="retired", retirement_reason="x", replacement_id="K-SELF"),
         "reference_error"),
        ("retired 的 replacement_id 指不存在", _seclist_ctrl("K-GONE", lifecycle="retired", retirement_reason="x", replacement_id="NOPE"),
         "reference_error"),
        ("expires_on 月份 13", _seclist_ctrl("K-D13", exception={"decision_ref": "Systems/SlPay#d1", "reason": "r", "expires_on": "2026-13-01"}),
         "invalid_record"),
        ("expires_on 沒有連字號", _seclist_ctrl("K-DNH", exception={"decision_ref": "Systems/SlPay#d1", "reason": "r", "expires_on": "20261018"}),
         "invalid_record"),
        ("exception 理由空白", _seclist_ctrl("K-ER", exception={"decision_ref": "Systems/SlPay#d1", "reason": " ", "expires_on": "2026-12-01"}),
         "invalid_record"),
        ("assets 指到不存在", _seclist_ctrl("K-AS", assets=["NOPE"]), "reference_error"),
        ("surfaces 指到不存在", _seclist_ctrl("K-SU", surfaces=["NOPE"]), "reference_error"),
        ("evidence kind 不支援", _seclist_ctrl("K-EK", evidence_refs=[{"kind": "vibes", "node": "Verification/SlPass.md"}]), "invalid_record"),
        ("evidence 重複", _seclist_ctrl("K-ED", evidence_refs=[{"kind": "behavior", "node": "Verification/SlPass.md"}] * 2), "invalid_record"),
        ("required_evidence 不支援", _seclist_ctrl("K-RE", required_evidence=["pentest"]), "invalid_record"),
        ("reported_status 不支援", _seclist_ctrl("K-RS", reported_status="secure"), "invalid_record"),
        ("決策引用只寫 #dN", _seclist_ctrl("K-DR", source={"kind": "requirement", "claim": "短寫", "decision_ref": "#d1"}), "reference_error"),
    ]
    for label, ctrl, kind in cases:
        v = _seclist_vault()
        write(v, "Systems/SlGood.md", "type: system\nstatus: done", body="# g\n" + _seclist_block([_seclist_ctrl("GOOD-1")]))
        if label == "retired 缺 retirement_reason":
            ctrl.pop("retirement_reason", None)
        write(v, "Systems/SlCase.md", "type: system\nstatus: done", body="# c\n" + _seclist_block([ctrl]))
        r, doc = _seclist_json(v)
        hit = [e for e in (doc or {}).get("errors", []) if e.get("kind") == kind and e.get("node") == "Systems/SlCase.md"]
        check(f"G8 {label}:列 {kind}、退出 2、正常項照列", r.returncode == 2 and bool(hit) and "GOOD-1" in _seclist_ids((doc or {}).get("records")),
              f"rc={r.returncode} {str((doc or {}).get('errors'))[:300]}")
    for label, sv in (("schema_version 是 true", True), ("schema_version 是 1.0", 1.0), ("schema_version 是字串", "1")):
        import json as _j
        v = _seclist_vault()
        write(v, "Systems/SlGood.md", "type: system\nstatus: done", body="# g\n" + _seclist_block([_seclist_ctrl("GOOD-1")]))
        write(v, "Systems/SlSv.md", "type: system\nstatus: done",
              body="# s\n```lumos-security-v1\n" + _j.dumps({"schema_version": sv, "controls": [_seclist_ctrl("SV-1")]}) + "\n```\n")
        r, doc = _seclist_json(v)
        check(f"G8 {label}:列錯誤、不登記、退出 2", r.returncode == 2 and "SV-1" not in _seclist_ids((doc or {}).get("records"))
              and any(e.get("node") == "Systems/SlSv.md" for e in (doc or {}).get("errors", [])), str((doc or {}).get("errors"))[:300])


def t_seclist_g8_read_request_bound():
    """G8(S10 補):讀取請求真的不超過「剩餘總額度+1」;檔案在 fstat 之後長大也不多讀、不採用。"""
    import os as _os
    mod = _load_lumos_inproc()
    v = mkvault()
    p = v / "Systems" / "Grow.md"
    p.write_bytes(b"x" * 50)
    reads = []
    orig_os = mod.os

    class _OsSpy:
        def __getattr__(self, k):
            return getattr(orig_os, k)

        def read(self, fd, n):
            if not reads:
                with open(p, "ab") as f:      # fstat 之後、第一次讀之前長大
                    f.write(b"y" * 1000)
            reads.append(n)
            return orig_os.read(fd, n)
    root = _os.open(str(v), _os.O_RDONLY | _os.O_DIRECTORY)
    mod.os = _OsSpy()
    try:
        st0, _st1, data, why = mod._vault_safe_read_rel(root, "Systems/Grow.md", 100)
    finally:
        mod.os = orig_os
        _os.close(root)
    check("G8 前置:檔案在讀取前長大了", p.stat().st_size == 1050 and st0 is not None and st0.st_size == 50)
    check("G8 讀取請求不超過剩餘額度+1(101)", reads and max(reads) <= 101 and sum(reads) <= 101 + 101, str(reads))
    check("G8 長大的檔不回內容", data is None and why == "total_size_exceeded", f"{why} {None if data is None else len(data)}")
