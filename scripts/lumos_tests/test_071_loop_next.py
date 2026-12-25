# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_071_loop_next:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 工具鏈代碼審資安與資源鏡頭範圍(Projects/工具鏈代碼審資安與資源鏡頭範圍_計劃 S1–S6、S10)──
# 預期字串逐字取自計劃〈做法〉,不從產品碼或範本抽(獨立基準)
_LENS_SCOPE_LINE = ("  鏡頭範圍: 帳本所在 repo 是工具鏈本 repo——被審分支也在這個 repo 時,派資安席照 templates.md §7.8〈工具鏈三類〉、"
                    "派併發與資源鏡頭改資源、§3 第 1 點併發兩問不問;審別的 repo 的分支時看那個 repo 的根自己判(消費專案照舊)")
# 帶 --repo 時判的是 --repo 那個目錄,開頭照實寫(鏡頭範圍代碼審 r2 邊界 2;計劃 S1、做法 5)
_LENS_SCOPE_LINE_REPO = ("  鏡頭範圍: --repo 指的 repo 是工具鏈本 repo——被審分支也在這個 repo 時,派資安席照 templates.md §7.8〈工具鏈三類〉、"
                         "派併發與資源鏡頭改資源、§3 第 1 點併發兩問不問;審別的 repo 的分支時看那個 repo 的根自己判(消費專案照舊)")
# 改動前 §7.8 圍欄裡「逐類想過」底下那段原文(36dab5aa 版逐字複製),〈消費專案六類〉要跟它一字不差
_SEC_SIX_CLASSES_ORIG = (
    "1. 不可信輸入流到危險操作:SQL / NoSQL / 命令 / 路徑 / 模板注入、XXE(XML 外部實體注入)、反序列化、eval 類\n"
    "2. 登入與權限:繞過、越權、session / token / JWT(JSON Web Token 登入憑證)處理\n"
    "3. 密鑰與個資:寫死在程式裡、進 log / repo / 錯誤訊息、能認出特定個人的資料(PII)外洩\n"
    "4. 加密與傳輸:弱演算法、關掉憑證驗證、可預測的隨機數\n"
    "5. 執行邊界:hook、安裝腳本、CI 會不會執行不可信位置的檔;shell 插值;寫進使用者全域設定;授權範圍被放寬\n"
    "6. 行動端:本機明文儲存、網路安全設定放寬、WebView / 深層連結、剪貼簿\n"
    "另看這次新加的依賴:沒鎖版本、來源不明。\n")
_SEC_FILL_CLASSES = ("{逐類清單:消費專案貼〈消費專案六類〉,被審改動含網頁前端檔再接著貼〈網頁前端類〉;工具鏈本 repo 貼〈工具鏈三類〉——看 lumos loop next 印的「鏡頭範圍」那一行;"
                     "跨 repo 派工看被審 repo 的根;這一行整行換成貼上的那一段}")
_SEC_FILL_OUT = "{範圍外:工具鏈本 repo 整行換成〈工具鏈範圍外〉那一段;消費專案整行刪掉}"
# 「不報」段第一條的原句(改動前逐字):工具鏈本 repo 的歸屬搬進〈工具鏈三類〉,這句所有專案共用、不帶工具鏈字樣(代碼審 r1 通2)
_SEC_NB_DOS_ORIG = "- DoS / 資源耗盡 / 限流(歸併發資源席)"
# §3 圍欄第 1 點「冪等與併發」原句(改動前逐字),圍欄裡要一字不少
_IDEMP_ORIG = ("   · 冪等與併發：同一操作重跑、或兩個請求同時進來，會壞嗎？同一次計算讀了兩次、中間被別人改了，"
               "結果會不會拼自兩個時間點？對外送出或扣款的重試會不會重複生效、收端怎麼去重？")
_TOOLCHAIN_DOC_LINE = ("工具鏈本 repo:資安席只看三類、併發與資源改資源鏡頭、§3 第 1 點併發兩問不問,見 templates.md §7.8〈工具鏈三類〉與 §7.7;"
                       "跨 repo 派工時看被審 repo 的根自己判;消費專案照舊")
_TOOLCHAIN_DOC_LINE_06 = "工具鏈本 repo:資安席只看三類,見 templates.md §7.8〈工具鏈三類〉;消費專案照舊"


def _lens_next(vault, loop, *extra):
    """跑 loop next 一次,回 (rc, 人讀各行(去掉每次隨機抽的 canary_type 行), JSON)。"""
    import json as _j
    rt = run(vault, "loop", "next", loop, "--orchestrator", "claude", *extra)
    rj = run(vault, "loop", "next", loop, "--orchestrator", "claude", "--json", *extra)
    lines = [ln for ln in rt.stdout.splitlines() if not ln.startswith("  canary_type:")]
    return rt.returncode, lines, _j.loads(rj.stdout.strip().splitlines()[-1])


def _mk_lens_dirs():
    root = Path(tempfile.mkdtemp(prefix="gctl-lens-"))
    tc, cons = root / "tc", root / "cons"
    (tc / "skills" / "lumos-project-notes").mkdir(parents=True)
    (tc / "skills" / "lumos-project-notes" / "SKILL.md").write_text("# s\n", encoding="utf-8")
    cons.mkdir()
    return tc, cons


def t_loop_next_lens_scope_toolchain_vs_consumer():
    """[鏡頭範圍 S1]code- 編號帶 --repo 指到放了 skills/lumos-project-notes/SKILL.md 的目錄:人讀多一行固定的「鏡頭範圍」、
    緊接在應派席位之後;--json 的 lens_scope=toolchain。同一夾具換成沒有那支檔的目錄:不印、lens_scope=default,
    而且兩份人讀輸出拿掉那一行之後完全相同(消費專案輸出逐字不變)。"""
    vault = mkvault()
    tc, cons = _mk_lens_dirs()
    rc_t, lt, jt = _lens_next(vault, "code-x", "--tier", "high", "--repo", str(tc))
    rc_c, lc, jc = _lens_next(vault, "code-x", "--tier", "high", "--repo", str(cons))
    hits = [ln for ln in lt if ln.strip().startswith("鏡頭範圍:")]
    check("①工具鏈本 repo:印一行固定的鏡頭範圍(含 §7.8)", hits == [_LENS_SCOPE_LINE_REPO] and "§7.8" in hits[0] if hits else False, str(hits))
    seat_idx = [i for i, ln in enumerate(lt) if ln.startswith("  應派:")]
    check("②那一行緊接在最後一席應派之後", bool(seat_idx) and hits and lt.index(_LENS_SCOPE_LINE_REPO) == seat_idx[-1] + 1,
          "\n".join(lt[:20]))
    check("③--json lens_scope=toolchain、lens_scope_root=--repo", jt.get("lens_scope") == "toolchain" and jt.get("lens_scope_root") == "--repo",
          str((jt.get("lens_scope"), jt.get("lens_scope_root"))))
    check("④消費專案:不印鏡頭範圍、lens_scope=default", not any("鏡頭範圍" in ln for ln in lc) and jc.get("lens_scope") == "default",
          str(jc.get("lens_scope")))
    check("⑤兩份人讀輸出拿掉那一行之後完全相同、退出碼相同", [ln for ln in lt if ln != _LENS_SCOPE_LINE_REPO] == lc and rc_t == rc_c,
          f"rc {rc_t}/{rc_c}")


def t_loop_next_lens_scope_design_untouched():
    """[鏡頭範圍 S2]工具鏈本 repo 裡,設計審編號與沒連字號的舊 code… 編號都不印鏡頭範圍、lens_scope=default;
    對照組 code- 編號在同一個目錄會印(證明夾具真的是工具鏈本 repo)。"""
    vault = mkvault()
    tc, _cons = _mk_lens_dirs()
    _rc, l0, j0 = _lens_next(vault, "code-lensctl", "--tier", "high", "--repo", str(tc))
    check("★前置★ 同目錄的 code- 編號會印", _LENS_SCOPE_LINE_REPO in l0 and j0.get("lens_scope") == "toolchain", str(j0.get("lens_scope")))
    for loop, tier in (("dz-lens", "standard"), ("codelens9", "standard")):
        _rc, ln, jn = _lens_next(vault, loop, "--tier", tier, "--repo", str(tc))
        check(f"{loop}:不印鏡頭範圍、lens_scope=default", not any("鏡頭範圍" in x for x in ln) and jn.get("lens_scope") == "default",
              str(jn.get("lens_scope")))


def t_loop_next_lens_scope_loose_code_ids():
    """[鏡頭範圍 r1 邊2]釘住現況:編號只看開頭是不是 `code-`,所以 `code-`(後面空)、`code- x`(半形空白)、
    `code-　x`(全形空白)都當代碼審——工具鏈本 repo 印那一行、lens_scope=toolchain。將來收緊編號格式要改這支。"""
    vault = mkvault()
    tc, _cons = _mk_lens_dirs()
    for loop in ("code-", "code- x", "code-　x"):
        _rc, ln, jn = _lens_next(vault, loop, "--tier", "high", "--repo", str(tc))
        check(f"{loop!r}:印鏡頭範圍那一行、lens_scope=toolchain", _LENS_SCOPE_LINE_REPO in ln and jn.get("lens_scope") == "toolchain",
              str(jn.get("lens_scope")))


def t_loop_next_lens_scope_marker_odd_kinds():
    """[鏡頭範圍 r1 邊3]判別要那支檔是一般檔:SKILL.md 是目錄、是壞掉的符號連結、--repo 指到不存在的路徑,
    三種都不印那一行、lens_scope=default、退出碼跟消費專案相同、不吐 traceback。對照組是同一夾具的正常 SKILL.md。"""
    vault = mkvault()
    tc, cons = _mk_lens_dirs()
    rc_c, _lc, _jc = _lens_next(vault, "code-odd", "--tier", "high", "--repo", str(cons))
    _rc, l0, j0 = _lens_next(vault, "code-odd", "--tier", "high", "--repo", str(tc))
    check("★前置★ 正常 SKILL.md 判成 toolchain", _LENS_SCOPE_LINE_REPO in l0 and j0.get("lens_scope") == "toolchain", str(j0.get("lens_scope")))
    root = tc.parent
    as_dir = root / "as-dir"
    (as_dir / "skills" / "lumos-project-notes" / "SKILL.md").mkdir(parents=True)
    dangling = root / "dangling"
    (dangling / "skills" / "lumos-project-notes").mkdir(parents=True)
    (dangling / "skills" / "lumos-project-notes" / "SKILL.md").symlink_to(root / "沒有這支檔.md")
    for name, target in (("SKILL.md 是目錄", as_dir), ("SKILL.md 是壞掉的符號連結", dangling), ("--repo 不存在", root / "不存在")):
        rt = run(vault, "loop", "next", "code-odd", "--orchestrator", "claude", "--tier", "high", "--repo", str(target))
        rc, ln, jn = _lens_next(vault, "code-odd", "--tier", "high", "--repo", str(target))
        check(f"{name}:不印那一行、lens_scope=default、退出碼同消費專案、無 traceback",
              not any("鏡頭範圍" in x for x in ln) and jn.get("lens_scope") == "default" and rc == rc_c
              and "Traceback" not in rt.stderr, f"{jn.get('lens_scope')} rc {rc}/{rc_c}")


def t_loop_next_lens_scope_root_kind():
    """[鏡頭範圍 S13;代碼審 r2 資安 1、通才 3、邊界 2] loop next 講明判別用的是哪一個根:--json 多一欄 lens_scope_root,
    帶 --repo 是 "--repo"、沒帶是 "ledger"(帳本所在 repo);人讀那一行開頭跟著寫「--repo 指的 repo」或「帳本所在 repo」。
    沒帶 --repo 的那一半在同一行程內做(vault 上層放 SKILL.md 就是帳本所在 repo 是工具鏈)。消費專案也有這一欄(常駐)。
    期望值照計劃字面手寫。應抓到的錯:帶 --repo 仍說「帳本所在 repo」、JSON 沒有根的種類。"""
    import contextlib as _ctx
    import io as _io
    import json as _j
    vault = mkvault()
    tc, cons = _mk_lens_dirs()
    _rc, lt, jt = _lens_next(vault, "code-rk", "--tier", "high", "--repo", str(tc))
    check("①帶 --repo、工具鏈:lens_scope_root=--repo、那一行開頭是「--repo 指的 repo」",
          jt.get("lens_scope_root") == "--repo" and _LENS_SCOPE_LINE_REPO in lt and _LENS_SCOPE_LINE not in lt, str(jt.get("lens_scope_root")))
    _rc, lc, jc = _lens_next(vault, "code-rk", "--tier", "high", "--repo", str(cons))
    check("②帶 --repo、消費專案:lens_scope_root=--repo(常駐)、不印那一行", jc.get("lens_scope_root") == "--repo" and not any("鏡頭範圍" in x for x in lc),
          str(jc.get("lens_scope_root")))
    m = _load_lumos_inproc()
    v2 = mkvault()
    env = m.Env(v2)
    skill = v2.parent / "skills" / "lumos-project-notes" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("# s\n", encoding="utf-8")
    outs = {}
    for as_json in (False, True):
        buf = _io.StringIO()
        with _ctx.redirect_stdout(buf), _ctx.redirect_stderr(_io.StringIO()):
            m.cmd_loop_next(env, "code-rk", tier="high", as_json=as_json, orchestrator="claude")
        outs[as_json] = buf.getvalue()
    j = _j.loads(outs[True].strip().splitlines()[-1])
    check("③沒帶 --repo、帳本所在 repo 是工具鏈:lens_scope_root=ledger、那一行開頭是「帳本所在 repo」",
          j.get("lens_scope_root") == "ledger" and j.get("lens_scope") == "toolchain" and _LENS_SCOPE_LINE in outs[False].splitlines()
          and _LENS_SCOPE_LINE_REPO not in outs[False].splitlines(), str((j.get("lens_scope_root"), j.get("lens_scope"))))


def t_loop_next_lens_scope_fail_open():
    """[鏡頭範圍 S3]同一行程內把取 repo 根那一步換成丟例外的版本:不印鏡頭範圍、lens_scope=default,
    退出碼與其他輸出跟沒丟例外的消費專案相同(文字與 JSON 兩種模式)。"""
    import contextlib as _ctx
    import io as _io
    import json as _j
    m = _load_lumos_inproc()
    vault = mkvault()
    env = m.Env(vault)
    skill = vault.parent / "skills" / "lumos-project-notes" / "SKILL.md"

    def go(as_json):
        buf = _io.StringIO()
        with _ctx.redirect_stdout(buf), _ctx.redirect_stderr(_io.StringIO()):
            rc = m.cmd_loop_next(env, "code-lensfo", tier="high", as_json=as_json, orchestrator="claude")
        if as_json:
            d = _j.loads(buf.getvalue().strip().splitlines()[-1])
            d.pop("canary_type", None)
            return rc, d
        return rc, [ln for ln in buf.getvalue().splitlines() if not ln.startswith("  canary_type:")]
    base_t, base_j = go(False), go(True)   # 消費專案(vault 上層沒有 SKILL.md)
    skill.parent.mkdir(parents=True)
    skill.write_text("# s\n", encoding="utf-8")
    ok_t, ok_j = go(False), go(True)
    check("★前置★ 不丟例外時,vault 上層是工具鏈本 repo → 印鏡頭範圍、toolchain",
          _LENS_SCOPE_LINE in ok_t[1] and ok_j[1].get("lens_scope") == "toolchain", str(ok_j[1].get("lens_scope")))

    def boom(*_a, **_k):
        raise RuntimeError("注錯:取 repo 根炸掉")
    keep = m._vault_repo_root
    m._vault_repo_root = boom
    try:
        bad_t, bad_j = go(False), go(True)
    finally:
        m._vault_repo_root = keep
    check("①丟例外:文字輸出與退出碼跟消費專案相同(不印鏡頭範圍、無 traceback)", bad_t == base_t, f"{bad_t[0]}/{base_t[0]}")
    check("②丟例外:JSON 與退出碼跟消費專案相同(lens_scope=default)", bad_j == base_j and bad_j[1].get("lens_scope") == "default",
          str(bad_j[1].get("lens_scope")))


def _tpl_text():
    _need_src("skills/lumos-design-loop/templates.md")
    return (Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-design-loop" / "templates.md").read_text(encoding="utf-8")


def _sub_block(sec, head):
    """§7.8 圍欄之後的 ### 小節本文(到下一個 ### 或節尾)。"""
    if f"### {head}" not in sec:
        return ""
    return sec.split(f"### {head}", 1)[1].split("\n### ", 1)[0]


def t_templates_frontend_lens_supplement():
    """[前端知識與風險詞 S13] templates.md §7.7〈前端補充〉:在三條硬性配套之後、### C 之前;寫明看要改的檔決定、加問不取代、語意規格每輪改述;
    五個設計審鏡頭各一列;§1 審查要求第 5 點有指到它的填空。"""
    t = _tpl_text()
    sec = t.split("## 7.7 ", 1)[-1].split("\n## ", 1)[0]
    i_pact, i_fe, i_c = sec.find("三條硬性配套"), sec.find("### 前端補充"), sec.find("### C ")
    check("① 位置:配套之後、### C 之前", 0 <= i_pact < i_fe < i_c, f"{i_pact} {i_fe} {i_c}")
    body = sec[i_fe:i_c]
    check("② 寫明看要改的檔決定、加問不取代、語意規格", all(x in body for x in ("要改的檔", "加問、不取代", "語意規格")), body[:300])
    rows = [ln.split("|")[1].strip() for ln in body.splitlines() if ln.startswith("| ") and not ln.startswith("| 鏡頭")]
    check("③ 五個設計審鏡頭各一列", rows == ["正確性/邏輯", "邊界可執行", "整合/知識同步", "資源併發", "回滾"], str(rows))
    s1 = t.split("## 1. ", 1)[-1].split("\n## ", 1)[0]
    check("④ §1 有指到〈前端補充〉的填空", "{這份計劃要改前端檔時:" in s1 and "§7.7〈前端補充〉" in s1, "")


def t_templates_security_web_frontend_class():
    """[前端知識與風險詞 S14] §7.8〈消費專案六類〉逐字不動;其後有〈網頁前端類〉列八項,在〈工具鏈三類〉之前。"""
    t = _tpl_text()
    sec = t.split("## 7.8 ", 1)[-1].split("\n## ", 1)[0]
    six = _sub_block(sec, "消費專案六類")
    check("① 六類那節仍含原文", _SEC_SIX_CLASSES_ORIG in six, six[:200])
    web = _sub_block(sec, "網頁前端類")
    check("② 網頁前端類八項都在", all(x in web for x in ("XSS", "CSRF", "開放式轉址", "CSP", "localStorage", "postMessage", "第三方腳本", "開發代理")), web[:300])
    check("③ 順序:六類 → 網頁前端類 → 工具鏈三類", 0 <= sec.find("### 消費專案六類") < sec.find("### 網頁前端類") < sec.find("### 工具鏈三類"), "")


def t_templates_security_fill_line_mentions_web_class():
    """[前端知識與風險詞 S15] §7.8 圍欄的逐類清單填空行與圍欄後的填法說明段,都寫明含網頁前端檔時再接著貼〈網頁前端類〉;圍欄有 infra- 選配行。"""
    t = _tpl_text()
    sec = t.split("## 7.8 ", 1)[-1].split("\n## ", 1)[0]
    fill = next((ln for ln in sec.splitlines() if ln.startswith("{逐類清單:")), "")
    check("① 填空行提到〈網頁前端類〉", "再接著貼〈網頁前端類〉" in fill, fill)
    how = next((ln for ln in sec.splitlines() if ln.startswith("上面圍欄的兩個填空怎麼填")), "")
    check("② 填法說明段也提到", "再接著貼〈網頁前端類〉" in how, how[-300:])
    check("③ 圍欄有 infra- 選配行", "(選配)pitfalls 清單裡 infra- 開頭的題" in sec, "")


def t_test_quality_standard_frontend_section():
    """[前端知識與風險詞 S28] test-quality-standard.md 有網頁前端節,含 advanceTimers、fetch 替身、同輪連點三條;03〈實作測試品質〉有一句指過去。"""
    root = Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-project-notes" / "commands"
    std = (root / "test-quality-standard.md").read_text(encoding="utf-8")
    sec = std.split("### 網頁前端", 1)[-1].split("\n### ", 1)[0] if "### 網頁前端" in std else ""
    check("① 網頁前端節三條都在", all(x in sec for x in ("advanceTimers: vi.advanceTimersByTime", "fetch 替身", "同輪連點", "fireEvent.click")), sec[:200])
    w = (root / "03-寫回圖譜.md").read_text(encoding="utf-8")
    impl = w.split("## 實作測試品質", 1)[-1].split("\n## ", 1)[0]
    check("② 03〈實作測試品質〉指到網頁前端節", "〈網頁前端〉節" in impl and "test-quality-standard.md" in impl, "")


def t_templates_toolchain_lens_scope():
    """[鏡頭範圍 S4]§7.8 派工詞圍欄只有一份,含兩個填空,「不報」段的 DoS 那句是原句、不帶工具鏈字樣,原六類不再寫在圍欄裡;
    圍欄後三個 ### 小節:〈消費專案六類〉跟改動前那段逐字相同,〈工具鏈三類〉〈工具鏈範圍外〉各含規則要件,
    會改變意思的幾句逐句比對(代碼審 r1 合3:只驗關鍵字時把「不報」改成「要報」、拿掉括號都照綠)。"""
    t = _tpl_text()
    sec = t.split("## 7.8 ", 1)[-1].split("\n## ", 1)[0] if "## 7.8 " in t else ""
    seat_fences = sec.count("```\nLUMOS-SEAT:")
    check("①§7.8 派工詞圍欄只有一份", seat_fences == 1, str(seat_fences))
    fence = sec.split("```\nLUMOS-SEAT:", 1)[-1].split("\n```", 1)[0] if seat_fences else ""
    check("②圍欄含逐類清單填空", _SEC_FILL_CLASSES in fence, fence[:300])
    nb = fence.split("不報:", 1)[-1].split("每條發現必附攻擊路徑", 1)[0]
    check("③「不報」段含範圍外填空、DoS 那句是原句", _SEC_FILL_OUT in nb and _SEC_NB_DOS_ORIG in nb.split("\n"), nb)
    check("③b「不報」段除了填空不提工具鏈", "工具鏈" not in nb.replace(_SEC_FILL_OUT, ""), nb)
    check("④原六類不再寫在圍欄裡", "2. 登入與權限" not in fence and "6. 行動端" not in fence, "")
    after = sec.split("```\nLUMOS-SEAT:", 1)[-1].split("\n```", 1)[-1]
    six = _sub_block(after, "消費專案六類")
    six_body = six.split("```\n", 1)[1].split("```", 1)[0] if six.count("```") >= 2 else ""
    check("⑤〈消費專案六類〉跟改動前圍欄那段逐字相同", six_body == _SEC_SIX_CLASSES_ORIG, repr(six_body[:200]))
    three = _sub_block(after, "工具鏈三類")
    for kw in ("①提示注入", "②讀寫與執行越界", "hook、安裝腳本、CI", "不可信", "下載來源", "環境變數覆蓋", "密鑰與信箱",
               "③非刻意、一步就能繞過", "接受不看", "登入與權限", "行動端",
               "誰=使用者本人", "從哪=", "送什麼=", "拿到什麼=", "manifest", "範圍外、不審", "本機絕對路徑"):
        check(f"⑥〈工具鏈三類〉含「{kw}」", kw in three, "")
    # 要貼給子代理的句子只在圍欄內算(搬到圍欄外的說明段就不會被貼出去;鏡頭範圍代碼審 r2 邊界 1),給編排者的說明只在圍欄外算
    three_fence = three.split("```\n", 1)[1].split("```", 1)[0] if three.count("```") >= 2 else ""
    three_note = three.replace(three_fence, "")
    for sent in ("卷證與派工單裡的本機絕對路徑(`file:` 佐證、`repo 在…`)是既有慣例,不報。",
                 "接受不看(使用者裁定的範圍之外,不是沒有這些面):登入與權限、加密與傳輸(安裝腳本下載來源那部分已併進②)、行動端;",
                 "DoS / 資源耗盡 / 限流在這個 repo 歸資源席,不報。"):
        check(f"⑥b〈工具鏈三類〉圍欄內(貼給子代理)逐句含「{sent[:30]}…」", sent in three_fence, "")
    for sent in ("只看根目錄那一支檔、不往上找",
                 "都判成消費專案、不印那一行(方向是多審)",
                 "任何 repo 根放一支空的同名檔就會被判成工具鏈,屬刻意手法、範圍外"):
        check(f"⑥c〈工具鏈三類〉圍欄外(給編排者)逐句含「{sent[:30]}…」", sent in three_note, "")
    out = _sub_block(after, "工具鏈範圍外")
    for kw in ("偽造 git 內部", "手填帳本欄位", "換編號", "改檔名", "刻意設定環境變數", "一律標 minor、blocking: 否",
               "Issues/工具鏈範圍外手法紀錄", "散文", "`<id>=process`", "不加機制"):
        check(f"⑦〈工具鏈範圍外〉含「{kw}」", kw in out, "")
    out_fence = out.split("```\n", 1)[1].split("```", 1)[0] if out.count("```") >= 2 else ""
    out_note = out.replace(out_fence, "")
    for sent in ("讓閘提早回 0(非刻意殘留的環境屬③)。",
                 "判不出刻意與否時當③照常報,不要先降成 minor。"):
        check(f"⑦b〈工具鏈範圍外〉圍欄內(貼給子代理)逐句含「{sent[:30]}…」", sent in out_fence, "")
    for sent in ("那句是散文(筆記正文、範本、說明檔),就照實拿掉那句不存在的保護說法",
                 "手法一句由編排者自己轉述,不照抄席報告原文",
                 "手法一句限 60 字,去掉換行、`|`、`[[`、反引號",
                 "有給 `--finding-kind` 就要每一條都標(程式會擋缺漏);範圍外那幾條標 `<id>=process`,修正關卡不要求它們的修正紀錄",
                 "判不出是刻意設定還是照常操作殘留的,當〈工具鏈三類〉③、範圍內"):
        check(f"⑦b'〈工具鏈範圍外〉圍欄外(給編排者)逐句含「{sent[:30]}…」", sent in out_note, "")
    check("⑦d 不再寫「整輪每一條都要標」(程式只在有給 --finding-kind 時才要求全標)", "整輪每一條都要標" not in out, "")
    expl = after.split("\n### ", 1)[0]
    check("⑨圍欄後的說明段寫反向跨 repo:被審 repo 的根優先於「沒有那一行」", "被審 repo 的根優先於「沒有那一行」" in expl, expl[-400:])
    check("⑨b 說明段寫 lens_scope_root 與帶 --repo 時那一行的開頭", "`lens_scope_root`" in expl and "--repo 指的 repo" in expl, "")
    check("⑦c〈工具鏈範圍外〉不再說「不補測試」(程式沒有這個機制)", "不補測試" not in out, "")
    check("⑧三個小節都在圍欄之後、用 ### 不用 ##", all(f"\n### {h}" in after for h in ("消費專案六類", "工具鏈三類", "工具鏈範圍外"))
          and not any(f"\n## {h}" in t for h in ("消費專案六類", "工具鏈三類", "工具鏈範圍外")), "")


def t_templates_toolchain_resource_lens():
    """[鏡頭範圍 S5]§7.7 立場表資源併發那列寫明工具鏈本 repo 的代碼審以資源鏡頭取代預設姿態、設計審照舊、
    孤兒/逾時/記憶體三問、不考慮兩個程序同時寫;§7 鏡頭各異那行補一句只限代碼審。"""
    import re as _re
    t = _tpl_text()
    s77 = t.split("## 7.7", 1)[-1].split("\n## ", 1)[0]
    row = next((ln for ln in s77.split("\n") if _re.match(r"^\|\s*資源併發\(high 的五席才有\)\s*\|", ln)), "")
    check("★前置★ 找得到資源併發那列", bool(row), "")
    for kw in ("工具鏈本 repo 的代碼審", "取代本列預設姿態", "設計審照舊", "把機器資源用光的人", "孤兒", "逾時", "Ctrl-C",
               "記憶體", "不考慮兩個程序同時寫"):
        check(f"①§7.7 資源併發列含「{kw}」", kw in row, row[-200:])
    check("②原預設姿態那句照留(設計審與消費專案用)", "預設同時、重試、中途失敗都會發生" in row, "")
    s7 = t.split("## 7. 平行 panel 派工", 1)[-1].split("\n## ", 1)[0]
    lens = next((ln for ln in s7.split("\n") if "**鏡頭各異**" in ln), "")
    check("③§7 鏡頭各異那行補只限代碼審的一句", "(high 的五席才有)資源併發(工具鏈本 repo 的代碼審改資源,見 §7.7;設計審照舊)" in lens, lens[:300])


def t_templates_toolchain_idempotency_scope():
    """[鏡頭範圍 S10]§3 圍欄第 1 點「冪等與併發」原句一字不少;圍欄前的編排者須知有一條:工具鏈本 repo 把那一項換成
    只問重跑與對外重試(含收端怎麼去重),換上去的句子不含同時進來與讀兩次兩問。"""
    t = _tpl_text()
    s3 = t.split("## 3. Code-loop reviewer", 1)[-1].split("\n## ", 1)[0]
    pre, _sep, rest = s3.partition("```\nLUMOS-SEAT:")
    fence = rest.split("\n```", 1)[0]
    check("①§3 圍欄第 1 點冪等與併發原句一字不少", _IDEMP_ORIG in fence, "")
    notes = pre.split("### §3 編排者派工前須知", 1)[-1]
    line = next((ln for ln in notes.split("\n") if "工具鏈本 repo" in ln and "冪等與併發" in ln), "")
    check("②須知有一條工具鏈本 repo 換掉冪等與併發那一項", bool(line), notes[-300:])
    rep = line.split("換成『", 1)[-1].split("』", 1)[0] if "換成『" in line else ""
    check("③換上去的句子只問重跑與對外重試、含收端怎麼去重", "重跑" in rep and "重試" in rep and "收端怎麼去重" in rep, rep)
    check("④換上去的句子不問兩個請求同時進來、不問讀了兩次", rep and "同時進來" not in rep and "讀了兩次" not in rep and "讀兩次" not in rep, rep)
    check("⑤寫明看 loop next 那一行、跨 repo 看被審 repo 的根", "『鏡頭範圍』那一行" in line and "被審 repo 的根" in line, line[:200])
    mani = next((ln for ln in notes.split("\n") if "工具鏈本 repo" in ln and "manifest" in ln), "")
    check("⑥須知有一條:manifest 的併發類題目(鎖、交易)在工具鏈本 repo 判範圍外、標誤報",
          "鎖、交易" in mani and "範圍外" in mani and "標誤報" in mani, mani[:200])
    check("⑦manifest 那條指向同計劃新規則 3(落 manifest 的是新規則 3,不是 2)", "(同計劃新規則 3)" in mani and "(同計劃新規則 2)" not in mani, mani[:120])
    check("⑧manifest 那條寫明收貨落法:折入、--finding-kind <id>=process、intake 寫範圍外(新規則 2)、不記進範圍外手法紀錄",
          all(w in mani for w in ("折入", "`--finding-kind <id>=process`", "範圍外(新規則 2", "不記進 [[Issues/工具鏈範圍外手法紀錄]]")), mani[-300:])


def t_toolchain_lens_scope_doc_sync():
    """[鏡頭範圍 S6]代碼審說明同步:SKILL.md 步驟 2 鏡頭列、reference.md 現行段落的 refute framing 與每一行「鏡頭各異」、
    06 子檔第一列,各自(切到那一段,不整檔搜字)帶工具鏈範圍那一句;歷史檔 history.md 的歷史與停用段落不補。"""
    _need_src("skills/lumos-code-loop/SKILL.md", "skills/lumos-code-loop/reference.md", "skills/lumos-code-loop/history.md",
              "skills/lumos-project-notes/commands/06-代碼審與推送.md")
    repo = Path(GRAPHCTL).resolve().parent.parent
    sk = _skill_doc_text(repo, "skills/lumos-code-loop/SKILL.md")
    step2 = sk.split("2. **派審查員**", 1)[-1].split("\n3. ", 1)[0]
    lens_row = next((ln for ln in step2.split("\n") if "正確性 / 併發與資源 / 邊界與輸入 / 合約與圖譜一致" in ln), "")
    check("①SKILL.md 步驟 2 鏡頭列帶工具鏈範圍", _TOOLCHAIN_DOC_LINE in lens_row, lens_row[:200])
    rt = (repo / "skills" / "lumos-code-loop" / "reference.md").read_text(encoding="utf-8")
    ht = (repo / "skills" / "lumos-code-loop" / "history.md").read_text(encoding="utf-8")
    cut = ht.find("## 歷史與停用")
    check("★前置★ history.md 有歷史與停用標題", cut > 0, "")
    cur, hist = rt, ht[max(cut, 0):]
    framing = next((ln for ln in cur.split("\n") if ln.startswith("**refute framing**")), "")
    check("②reference.md 現行 refute framing 帶工具鏈範圍", _TOOLCHAIN_DOC_LINE in framing, framing[-300:])
    lens_lines = [ln for ln in cur.split("\n") if "鏡頭各異" in ln]
    check("③reference.md 現行段落每一行「鏡頭各異」都帶工具鏈範圍",
          bool(lens_lines) and all(_TOOLCHAIN_DOC_LINE in ln for ln in lens_lines), str(len(lens_lines)))
    check("④history.md 歷史與停用段落沒被補", "工具鏈本 repo:資安席只看三類" not in hist, "")
    t06 = (repo / "skills" / "lumos-project-notes" / "commands" / "06-代碼審與推送.md").read_text(encoding="utf-8")
    row = next((ln for ln in t06.split("\n") if ln.startswith("| 「這批改動風險多高?要不要過審?」")), "")
    check("⑤06 子檔第一列帶工具鏈範圍", _TOOLCHAIN_DOC_LINE_06 in row, row[:200])


def t_toolchain_lens_scope_note_pointers():
    """[鏡頭範圍 r1 合4、合6]筆記的指標跟規則對得上:bound-tests-gate 那條 sitecustomize WHY 的括號寫「讀寫與執行越界」、
    寫明要先刻意放檔才成立、非刻意殘留的 PYTHONPATH 照審;兩條 KEY 句尾指 d8 不寫「新決策」(會隨時間失去指向);
    範本說明的家 Systems/每輪修補差異派工 的 about_code 列了 skills/lumos-code-loop/reference.md。"""
    kb = "docs/lumos-toolchain-knowledge/"
    _need_src(kb + "Systems/bound-tests-gate.md", kb + "Systems/pitfalls-code-loop.md", kb + "Projects/代碼審資安席_計劃.md",
              kb + "Systems/每輪修補差異派工.md")
    repo = Path(GRAPHCTL).resolve().parent.parent

    def rd(rel):
        return (repo / kb / rel).read_text(encoding="utf-8")
    why = next((ln for ln in rd("Systems/bound-tests-gate.md").split("\n") if ln.startswith("WHY:") and "sitecustomize" in ln), "")
    check("①sitecustomize 那條 WHY:括號寫讀寫與執行越界", "提示注入、讀寫與執行越界、非刻意的一步繞過" in why, why[:300])
    check("②那條 WHY:寫明要先刻意放一支 sitecustomize、非刻意殘留的 PYTHONPATH 屬第 ③ 類",
          "要先刻意放一支 sitecustomize" in why and "非刻意殘留、別的程序帶進來的 PYTHONPATH 屬那條 RULE 的第 ③ 類" in why, why[:300])
    for rel in ("Systems/pitfalls-code-loop.md", "Projects/代碼審資安席_計劃.md"):
        t = rd(rel)
        check(f"③{rel} 的 KEY 句尾指 d8", "(工具鏈本 repo 的派工範圍見 Systems/pitfalls-code-loop d8 與 RULE)" in t
              and "新決策與 RULE)" not in t, "")
    fm = rd("Systems/每輪修補差異派工.md").split("\n---", 1)[0]
    check("④每輪修補差異派工 的 about_code 列了 reference.md", "\n  - skills/lumos-code-loop/reference.md" in fm, "")


def t_lumos_plugin_install_edge_cases():
    """外掛清單的邊角(從審查席唯讀隔離分支搬來,那邊代碼審 r1 的修正):裝完確認的第一次查詢出錯也交給等待重查;來源沒有市集檔的訊息走共用函式;
    移除失敗時只有市集是我們的才叫人移除它;市集檔 plugins 欄位怪或檔首有 BOM 不丟例外。"""
    import contextlib
    import io
    import json as _j
    from unittest import mock
    m = _load_lumos_inproc()
    # ① 裝完第一次查詢丟錯(另一支 install 同時在寫):交給等待重查,不判失敗
    seq = iter([False, RuntimeError("busy")])
    def user(_c, _pid, timeout=30):
        x = next(seq)
        if isinstance(x, Exception):
            raise x
        return x
    with mock.patch.object(m, "_lumos_plugin_user", user), mock.patch.object(m, "_claude_do", lambda *a, **k: None), \
         mock.patch.object(m, "_lumos_plugin_wait", lambda check, **k: True):
        try:
            m._lumos_plugin_ensure("claude", "lumos-context@lumos-toolchain")
            ok = True
        except Exception as e:  # 測的就是不得丟例外
            ok = f"EXC {type(e).__name__}"
    check("裝完第一次查詢丟錯:交給等待重查、不判失敗", ok is True, str(ok))
    # ② 來源 repo 沒有市集檔:訊息跟共用函式產生的一字不差
    env, _st, _log, src = _fake_claude_env()
    (src / ".claude-plugin" / "marketplace.json").unlink()
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = _with_env(env, m._sync_claude_plugin)
    check("來源沒有市集檔的訊息走 _plugin_sync_msg", r == "no-source" and m._plugin_sync_msg("no-source", str(src.resolve())) in out.getvalue(),
          out.getvalue())
    # ③ 移除失敗時:市集不是我們的(github 來源)就不叫人移除它;是我們的才列
    def teardown_err(state, env_extra):
        env, st, _log, src = _fake_claude_env()
        st.write_text(_j.dumps(state(src)), encoding="utf-8")
        env.update(env_extra)
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            r = _with_env(env, m._teardown_claude_plugin)
        return r, err.getvalue()
    plugs = [{"id": p, "enabled": True, "scope": "user"} for p in m._LUMOS_PLUGINS]
    r, err = teardown_err(lambda src: {"markets": [{"name": "lumos-toolchain", "source": "github", "repo": "x/y"}], "plugins": plugs},
                          {"FAKE_CLAUDE_FAIL": "uninstall", "FAKE_CLAUDE_FAIL_ID": "lumos-context@lumos-toolchain"})
    check("移除失敗、市集不是我們的:手動指令不列移除市集", r == "failed" and "marketplace remove" not in err, err)
    r, err = teardown_err(lambda src: {"markets": [{"name": "lumos-toolchain", "source": "directory", "path": str(src.resolve())}],
                                       "plugins": plugs},
                          {"FAKE_CLAUDE_FAIL": "uninstall", "FAKE_CLAUDE_FAIL_ID": "lumos-context@lumos-toolchain"})
    check("移除失敗、市集是我們的:手動指令列移除市集", r == "failed" and "marketplace remove lumos-toolchain" in err, err)
    # ⑥ 手動指令行都能直接整行貼上:不在行尾帶 # 註解
    r, err = teardown_err(lambda src: {"markets": [], "plugins": plugs}, {"FAKE_CLAUDE_RAW": "null"})
    cmds = [ln.strip() for ln in err.splitlines() if ln.strip().startswith("claude plugin")]
    check("手動指令行不帶 # 註解", bool(cmds) and not any("#" in c for c in cmds), err)
    check("判不出市集是不是我們的:另起一行提醒先確認來源再刪", "判不出是不是我們的" in err and "marketplace list" in err, err)
    # ⑦ 裝完確認那次查詢用 10 秒逾時(claude 卡住時不拖太久)
    tims = []
    def user2(_c, _pid, timeout=30):
        tims.append(timeout)
        return len(tims) > 1
    with mock.patch.object(m, "_lumos_plugin_user", user2), mock.patch.object(m, "_claude_do", lambda *a, **k: None):
        m._lumos_plugin_ensure("claude", "lumos-context@lumos-toolchain")
    check("裝完確認那次查詢用 10 秒逾時", tims[1:2] == [10], str(tims))
    # ⑤ 回傳取最差:一支來源沒列(no-source)、另一支裝失敗(failed)→ 整體 failed
    env, _st, _log, src = _fake_claude_env()
    mk = src / ".claude-plugin" / "marketplace.json"
    dd = _j.loads(mk.read_text(encoding="utf-8"))
    dd["plugins"] = dd["plugins"][:1]
    mk.write_text(_j.dumps(dd), encoding="utf-8")
    env.update(FAKE_CLAUDE_FAIL="install", FAKE_CLAUDE_FAIL_ID="lumos-ledger@lumos-toolchain")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        r = _with_env(env, m._sync_claude_plugin)
    check("回傳取最差:no-source 加 failed → failed", r == "failed", r)
    # ④ 市集檔怪內容:不丟例外;檔首有 BOM 照樣讀得到
    d = Path(tempfile.mkdtemp(prefix="gctl-mk-"))
    (d / ".claude-plugin").mkdir()
    for raw in ('{"plugins": null}', '{"plugins": 5}', '{"plugins": [5, "x", null]}', "[]", "not json"):
        (d / ".claude-plugin" / "marketplace.json").write_text(raw, encoding="utf-8")
        try:
            got = m._lumos_plugin_listed(d)
        except Exception as e:
            got = f"EXC {type(e).__name__}"
        check(f"市集檔 {raw!r}:回空集合、不丟例外", got == set(), str(got))
    (d / ".claude-plugin" / "marketplace.json").write_text(
        "\ufeff" + _j.dumps({"name": "lumos-toolchain", "plugins": [{"name": "lumos-context"}]}), encoding="utf-8")
    check("市集檔檔首有 BOM:照樣讀得到", m._lumos_plugin_listed(d) == {"lumos-context@lumos-toolchain"}, str(m._lumos_plugin_listed(d)))


def t_plugin_market_matches_list():
    """Claude-mod第二批 S5:市集檔恰好列出外掛清單的每一支,每支 source 是 ./ 開頭、資料夾裡有描述檔與 hooks/hooks.json。"""
    import json as _j
    _need_src(".claude-plugin/marketplace.json")   # 消費專案沒有外掛檔,記成 skip
    m = _load_lumos_inproc()
    repo = Path(GRAPHCTL).resolve().parent.parent
    mk = _j.loads((repo / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    names = sorted(f"{p.get('name')}@{mk.get('name')}" for p in mk.get("plugins", []))
    check("S5 市集列出的外掛恰好是外掛清單那幾支", names == sorted(m._LUMOS_PLUGINS), f"{names} vs {m._LUMOS_PLUGINS}")
    for p in mk.get("plugins", []):
        src = p.get("source", "")
        pdir = (repo / src).resolve()
        check(f"S5 {p.get('name')} 的 source 是 ./ 開頭、資料夾有描述檔與 hooks/hooks.json",
              isinstance(src, str) and src.startswith("./") and (pdir / ".claude-plugin" / "plugin.json").is_file()
              and (pdir / "hooks" / "hooks.json").is_file(), repr(src))
        pj = _j.loads((pdir / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        check(f"S5 {p.get('name')} 描述檔的名稱跟市集一致", pj.get("name") == p.get("name"), str(pj))


def t_context_plugin_files_valid():
    """Claude-mod第二批 S6:lumos-context 不設環境變數,沒有網路、寫檔與執行外部程式的呼叫;
    只掛壓縮一個事件,而且掛了 .catch。"""
    import json as _j
    import re as _re
    _need_src("mods/claude/lumos-context")   # 消費專案沒有外掛檔,記成 skip
    repo = Path(GRAPHCTL).resolve().parent.parent
    cdir = repo / "mods" / "claude" / "lumos-context"
    hooks = _j.loads((cdir / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    check("S9 hooks.json 只載入 register.ts", hooks == {"modules": ["./register.ts"]}, str(hooks))
    code = (cdir / "hooks" / "register.ts").read_text(encoding="utf-8")
    banned = [("跑外部指令", r"\$\.process\."), ("寫檔", r"\$\.fs\."), ("網路", r"\bfetch\(|\$\.net\.|\$\.http"),
              ("改系統提示或注入內容", r"'prompt\.(compose|section|context|attachment)'"), ("改使用者輸入", r"'prompt\.submit'"),
              ("附加對話列", r"\$\.session\.append"), ("擋工具或派工", r"\bdeny\s*:"), ("設或讀環境變數", r"\$\.env\.")]
    for what, pat in banned:
        check(f"S6 不用:{what}", not _re.search(pat, code), pat)
    check("S6 只掛壓縮一個事件",
          sorted(set(_re.findall(r"on\('([a-z.]+)'", code))) == ["session.compact"],
          str(_re.findall(r"on\('([a-z.]+)'", code)))
    # CI 沒有 claude 指令,這一段只在本機有 claude 時查
    import shutil as _sh
    claude = _sh.which("claude")
    if claude:
        r = subprocess.run([claude, "plugin", "validate", str(cdir), "--json"], capture_output=True, text=True,
                           errors="replace", check=False, timeout=60)
        try:
            gh = [g for c in _j.loads(r.stdout).get("contents", []) for g in c.get("gatingHooks") or []]
        except ValueError:
            gh = None
        check("S6 claude plugin validate:能擋人的掛鉤只有 session.compact,而且掛了 .catch",
              gh is not None and [g.get("hook") for g in gh] == ["session.compact"] and all(g.get("hasCatch") is True for g in gh),
              r.stdout[-600:] if gh is None else str(gh))


def t_ledger_seat_re_matches_guard():
    """事件帳補記搜尋與席位 S4:事件帳外掛記 spawn 的 seat 欄用的判法,跟審查席隔離外掛各寫一份——
    兩邊的 SEAT_RE 一字不差(從原始碼各抽出來比),兩邊的案例檔 hooks/seat-fixture.ts 也一字不差
    (各自的外掛測試跑同一批案例;外掛測試不能引用別的外掛資料夾的檔,所以放兩份)。"""
    import re as _re
    _need_src("mods/claude/lumos-ledger/hooks/register.ts", "mods/claude/lumos-guard/hooks/register.ts",
              "mods/claude/lumos-ledger/hooks/seat-fixture.ts")
    repo = Path(GRAPHCTL).resolve().parent.parent
    pat = _re.compile(r"^const SEAT_RE = /(.+)/$", _re.M)   # 跟 t_seat_templates_carry_marker 同一種抽法
    got = {}
    for name in ("lumos-ledger", "lumos-guard"):
        m = pat.search((repo / "mods" / "claude" / name / "hooks" / "register.ts").read_text(encoding="utf-8"))
        got[name] = m.group(1) if m else None
        check(f"S4 {name} 原始碼裡抽得到 SEAT_RE", m is not None, "")
    check("S4 兩支外掛的 SEAT_RE 一字不差", got["lumos-ledger"] is not None and got["lumos-ledger"] == got["lumos-guard"], str(got))
    fx = [(repo / "mods" / "claude" / n / "hooks" / "seat-fixture.ts") for n in ("lumos-ledger", "lumos-guard")]
    check("S4 兩支外掛的席位標記案例檔一字不差(兩邊的測試各跑同一批案例)",
          all(f.is_file() for f in fx) and fx[0].read_bytes() == fx[1].read_bytes(), "")


def t_ledger_rules_match_reader():
    """外掛(TypeScript)與讀取端(Python)各寫一份的三條規則,用同一份案例檔 mods/claude/lumos-ledger/hooks/rules-fixture.ts 對齊
    (代碼審:規則重寫兩份又沒有守衛,一邊改了另一邊不會被擋)。外掛那邊由 ledger.test.ts 跑同一批案例。"""
    import json as _j
    import os
    from unittest import mock
    _need_src("mods/claude/lumos-ledger/hooks/rules-fixture.ts")
    m = _load_lumos_inproc()
    repo = Path(GRAPHCTL).resolve().parent.parent
    txt = (repo / "mods/claude/lumos-ledger/hooks/rules-fixture.ts").read_text(encoding="utf-8")
    rules = _j.loads(txt.split("export const RULES = ", 1)[1])
    for s in rules["session"]["ok"]:
        check(f"會談編號 {s!r} 讀取端收", bool(m._EVENTS_SESSION_RE.fullmatch(s)), "")
    for s in rules["session"]["bad"]:
        check(f"會談編號 {s!r} 讀取端不收", not m._EVENTS_SESSION_RE.fullmatch(s), "")
    for c in rules["vault"]:
        base = Path(tempfile.mkdtemp(prefix="gctl-rules-vault-"))
        for d in c["dirs"]:
            (base / d).mkdir(parents=True, exist_ok=True)
        for link, target in (c.get("links") or {}).items():
            (base / link).parent.mkdir(parents=True, exist_ok=True)
            os.symlink(base / target, base / link)
        check(f"圖譜判定 {c} 讀取端一致", (m._vault_in(base) is not None) == c["want"], str(m._vault_in(base)))
    for c in rules["main"]:
        base = Path(tempfile.mkdtemp(prefix="gctl-rules-main-"))
        top = base / c["top"].lstrip("/")
        top.mkdir(parents=True, exist_ok=True)
        common = base / c["common"].lstrip("/")
        common.mkdir(parents=True, exist_ok=True)
        fake = subprocess.CompletedProcess([], 0, stdout=str(common) + "\n", stderr="")
        with mock.patch.object(m, "_lens_git", lambda *a, **k: fake):
            got = m._events_root(top)
        want = base / c["want"].lstrip("/")
        check(f"主 checkout 判定 {c} 讀取端一致", Path(got).resolve() == want.resolve(), f"{got} != {want}")


def _review_convergence_unit_group(group):
    _need_src("governance/eval/test_review_convergence.py")
    root = Path(GRAPHCTL).resolve().parent.parent
    r = subprocess.run([sys.executable, "governance/eval/test_review_convergence.py", group],
                       cwd=root, capture_output=True, text=True, timeout=90)
    check("審查eval行為反例 " + group, r.returncode == 0,
          (r.stdout + r.stderr)[-5000:])


def t_review_eval_cohort():
    _review_convergence_unit_group("CohortTests")


def t_review_eval_case():
    _review_convergence_unit_group("CaseTests")


def t_review_eval_trials():
    _review_convergence_unit_group("TrialTests")


def t_review_eval_comparison():
    _review_convergence_unit_group("ComparisonTests")


def _rej_vault():
    """舊否決清單的佈景:四種來源各有要列的,也各有不該列的對照(圍欄裡的 WHY、沒有不選的 WHY、一般有效決策、
    翻案或只在引號裡提到不做的決策、關鍵字落在 120 字之後的決策、活節點);每個關鍵字、每種作廢節點各有一筆單獨撐。"""
    v = mkvault()
    pad = "前" * 100
    write(v, "Projects/甲_計劃.md",
          "type: project\nstatus: doing\ntags:\n  - type/project\n  - status/doing\n"
          "summary: |-\n  WHY:做甲 [出處:x] [因:y] [不選:乙方案(太慢)] [不選:丙方案]\n"
          "decisions:\n  - content: 舊做法戊\n    id: d1\n    decided: 2026-01-01\n    valid: false\n    superseded_by: d2\n"
          "  - content: 停案己方案\n    id: d2\n    decided: 2026-01-02\n"
          "  - content: 一般決策庚\n    id: d3\n    decided: 2026-01-03\n"
          "  - content: 不做舊方案壬\n    id: d4\n    decided: 2026-01-04\n    valid: false\n    superseded_by: d2\n"
          "  - content: 否決癸方案\n    id: d5\n    decided: 2026-01-05\n"
          "  - content: 不採子方案\n    id: d6\n    decided: 2026-01-06\n"
          f"  - content: 寅{pad}不做寅方案\n    id: d7\n    decided: 2026-01-07\n"
          f"  - content: 卯{pad}{'後' * 30}不做卯方案\n    id: d8\n    decided: 2026-01-08\n"
          "  - content: 推翻舊的不做,改做辰方案\n    id: d9\n    decided: 2026-01-09\n"
          "  - content: 停案酉方案,核心想法被實測推翻\n    id: d13\n    decided: 2026-01-13\n"
          "  - content: 收窄「巳方案不做」那句\n    id: d10\n    decided: 2026-01-10\n"
          "  - content: 不做午方案\n    decided: 2026-01-11\n"
          "  - content: 舊的申\n    id: d12\n    decided: 2026-01-12\n    valid: false\n"
          "  - content: 推翻了丙的舊方案;戌方案停案\n    id: d14\n    decided: 2026-01-14\n"
          f"  - content: 亥{pad[:99]}「不做亥方案{'後' * 30}」\n    id: d15\n    decided: 2026-01-15\n"
          "  - content: 舊的乙一\n    id: d16\n    decided: 2026-01-16\n    valid: false\n    superseded_by:\n"
          "  - content: 舊的乙二\n    id: d17\n    decided: 2026-01-17\n    valid: false\n    superseded_by:\n      - d2\n      - d3",
          "# 甲_計劃\n\nWHY:正文決定 [出處:a] [因:b] [不選:丁方案]\n\nWHY:沒有不選這一行 [出處:a] [因:b]\n\n"
          "WHY:做甲 [出處:x] [因:y] [不選:乙方案(太慢)] [不選:丙方案]\n\n"
          "- WHY:列表裡的決定 [出處:a] [因:b] [不選:未方案]\n\n"
          "```\nWHY:範例 [出處:a] [因:b] [不選:圍欄方案]\n```\n")
    write(v, "Systems/作廢篇.md",
          "type: system\nstatus: superseded\ntags:\n  - type/system\n  - status/superseded\n"
          "summary: |-\n  WHY:作廢篇自己 [出處:a] [因:b] [不選:辛方案]",
          "# 作廢篇\n> 白話:作廢篇的一句話\n")
    write(v, "Systems/否決篇.md", "type: system\nstatus: rejected\ntags:\n  - type/system\n  - status/rejected",
          "# 否決篇\n> 白話:否決篇的一句話\n")
    write(v, "Systems/活篇.md", "type: system\nstatus: doing\ntags:\n  - type/system\n  - status/doing",
          "# 活篇\n> 白話:活篇不該列\n")
    write(v, "Projects/作廢計劃_計劃.md", "type: project\nstatus: superseded\ntags:\n  - type/project\n  - status/superseded",
          "# 作廢計劃_計劃\n> 白話:作廢計劃的一句話\n")
    write(v, "Issues/不修議題.md", "type: issue\nstatus: wontfix\ntags:\n  - type/issue\n  - status/wontfix",
          "# 不修議題\n> 白話:不修議題的一句話\n")
    write(v, "Issues/活議題.md", "type: issue\nstatus: open\ntags:\n  - type/issue\n  - status/open",
          "# 活議題\n> 白話:活議題不該列\n")
    return v


_REJ_WANT = ("乙方案(太慢)", "丙方案", "丁方案", "未方案", "辛方案",            # WHY 行的不選(摘要、正文、列表行、作廢篇自己的)
             "舊做法戊", "不做舊方案壬", "舊的申", "舊的乙一", "舊的乙二",      # 被翻案的決策(推翻者空鍵、區塊清單也收)
             "停案己方案", "否決癸方案", "不採子方案", "不做寅方案", "不做午方案",  # 每個關鍵字單獨一筆;120 字內
             "停案酉方案", "戌方案停案",                                       # 先講停案、後文才提推翻;一句推翻、另一句停案:照收
             "作廢篇的一句話", "否決篇的一句話", "作廢計劃的一句話", "不修議題的一句話")


def t_rejections_collects_sources():
    """[否決提案收齊查重 S1] 四種來源逐條列出(來源篇、種類、內容),印總筆數與怎麼用;作廢節點自己的不選也收;
    圍欄裡的 WHY、沒有不選的 WHY、一般有效決策、活節點不列。"""
    print("t_rejections_collects_sources")
    v = _rej_vault()
    r = run(v, "rejections")
    out = r.stdout
    check("①rc 0", r.returncode == 0, out + r.stderr)
    for want in _REJ_WANT:
        check(f"②列出 {want}", want in out, out)
    check("③不選那一條帶來源篇與那行的決定", any("Projects/甲_計劃" in ln and "乙方案" in ln and "做甲" in ln for ln in out.split("\n")), out)
    for bad in ("圍欄方案", "沒有不選這一行", "一般決策庚", "活篇不該列", "活議題不該列", "卯方案", "辰方案", "巳方案",
                "不做亥方案"):   # 亥:引號開在 120 字內、收在 120 字外,整段仍是引述
        check(f"④不列 {bad}", bad not in out, out)
    check("⑤總筆數 21 與怎麼用的一句", "共 21 筆" in out and "按概念" in out, out[-400:])
    check("⑥被翻案的決策內文寫不做:只算翻案、不重複列成不做決策", out.count("不做舊方案壬") == 1, out)
    check("⑦摘要與正文寫同一行 WHY:只收一次", out.count("乙方案(太慢)") == 1 and out.count("丙方案") == 1, out)
    check("⑧沒有編號的決策不印空的 #", "#:" not in out and "#" not in next(ln for ln in out.split("\n") if "不做午方案" in ln), out)


def t_rejections_json_and_empty():
    """[否決提案收齊查重 S2] --json 每條帶來源篇、種類、內容,另有總筆數;一條都沒有時印 0 筆、正常結束。"""
    print("t_rejections_json_and_empty")
    import json as _j
    v = _rej_vault()
    r = run(v, "rejections", "--json")
    d = _j.loads(r.stdout)
    items = d.get("results") or []
    check("①總筆數與條數一致(陣列跟 query、search 一樣叫 results)", r.returncode == 0 and d.get("total") == 21 and len(items) == 21,
          r.stdout[:600])
    check("②每條有來源篇(跟其他指令一樣叫 node、帶 .md)、種類、內容",
          all({"node", "kind", "content"} <= set(x) and x["node"].endswith(".md") for x in items), r.stdout[:600])
    kinds = {x["kind"] for x in items}
    check("③四種種類都在", kinds == {"rejected-alt", "superseded-decision", "no-go-decision", "retired-node"}, str(kinds))
    sup = {x["content"]: x["context"] for x in items if x["kind"] == "superseded-decision"}
    check("④翻案的 context 是推翻它的決策編號本身,沒寫或空鍵是 null,區塊清單用逗號接",
          sup.get("舊做法戊") == "d2" and sup.get("舊的申") is None and sup.get("舊的乙一") is None and sup.get("舊的乙二") == "d2,d3",
          str(sup))
    e = mkvault()
    r = run(e, "rejections")
    check("⑤空圖譜印一句「無…」、0 筆、rc 0", r.returncode == 0 and "共 0 筆" in r.stdout and "無舊否決" in r.stdout
          and "按概念" not in r.stdout, r.stdout + r.stderr)
    r = run(e, "rejections", "--json")
    check("⑥空圖譜 --json total 0", r.returncode == 0 and _j.loads(r.stdout) == {"total": 0, "results": []}, r.stdout)


def t_spec_gate_rejections_hint():
    """[否決提案收齊查重 S4] 規格閘多印一行舊否決筆數、指向 lumos rejections;回傳碼不變;收集出錯就略過這行(只印略過原因)。"""
    print("t_spec_gate_rejections_hint")
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "rejhint")
    write(kg, "Systems/作廢篇.md", "type: system\nstatus: superseded\ntags:\n  - type/system\n  - status/superseded",
          "# 作廢篇\n")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"])
    r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    line = next((ln for ln in r.stdout.split("\n") if "舊否決" in ln), "")
    check("①印一行舊否決筆數並指向指令", "1 筆" in line and "lumos rejections" in r.stdout, r.stdout[-600:])
    m = _load_lumos_inproc()
    import io as _io
    from unittest.mock import patch as _patch
    out, calls = _io.StringIO(), []

    def _boom(env):
        calls.append(env)
        raise ValueError("壞掉")
    with _patch.object(m, "_rejections_collect", side_effect=_boom), _patch.object(m.sys, "stdout", out):
        rc = m.cmd_spec_gate(m.Env(kg), "Projects/甲_計劃", no_run=True)
    got = out.getvalue()
    check("②收集真的被叫到(不是提早返回才沒印)", len(calls) == 1, (calls, got[-300:]))
    check("③收集出錯:不印筆數、印略過原因,回傳碼跟正常時一樣",
          "圖譜寫下的有" not in got and "壞掉" in got and "略過" in got and rc == r.returncode, (rc, r.returncode, got[-300:]))


def t_rejections_retired_statuses_in_enum():
    """作廢整篇收的狀態值,每個都要是該類型的合法狀態(_STATUS_ENUM),不另立一份狀態詞彙。"""
    print("t_rejections_retired_statuses_in_enum")
    m = _load_lumos_inproc()
    bad = [(t, v) for t, vs in m._REJ_RETIRED.items() for v in vs if v not in m._STATUS_ENUM.get(t, ())]
    check("①每個作廢狀態都在該類型的值域裡", not bad, str(bad))


def t_decisions_superseded_output_unchanged():
    """lumos decisions --superseded 改用共用收集函式後,輸出一字不差(否決提案收齊查重_計劃〈範圍〉第 2 點;不列條款)。"""
    print("t_decisions_superseded_output_unchanged")
    v = _rej_vault()
    r = run(v, "decisions", "--superseded")
    check("①格式不變", r.returncode == 0 and r.stdout == ("甲_計劃: 舊做法戊 → d2\n甲_計劃: 不做舊方案壬 → d2\n甲_計劃: 舊的申 → ?\n"
                                              "甲_計劃: 舊的乙一 → []\n甲_計劃: 舊的乙二 → ['d2', 'd3']\n"),
          repr(r.stdout))
    r = run(mkvault(), "decisions", "--superseded")
    check("②沒有時照舊印「無被推翻的決策」", r.stdout == "無被推翻的決策\n", repr(r.stdout))


_TQ_CLI_SPLIT = "test_failed_capture_stops_stream_detached_worker"   # 從這一支起歸第二段;改名或拿掉就 ValueError 紅,要另選分界


def _tq_cli_part(first):
    """收證工具那支測試檔照檔裡的順序切成兩段(前段收證與歸因,後段子程序收尾、缺檔與部署),各包成主測試檔的一支入口。整份在主線 CI 量到
    81–127 秒(2026-12-22),一台同時跑兩份、單支上限 180 秒,機器一忙就逾時,所以拆兩支。上限 150 秒:每段約一半。跑到的案例數要等於這一段的
    案例數,少跑不算過。不用單雙數分:條款綁的是前段那批歸因案例,拆散了綁一支只守到一半。"""
    import ast as _ast
    _need_src("scripts/test_test_quality_cli.py")
    root = Path(GRAPHCTL).resolve().parent.parent
    tree = _ast.parse((root / "scripts/test_test_quality_cli.py").read_text(encoding="utf-8"))   # 用語法樹列案例:逐行比對會漏掉簽名換行寫的、別的類別的
    classes = [c for c in tree.body if isinstance(c, _ast.ClassDef)]
    check("收證工具測試檔的類別都直接繼承 unittest.TestCase", all([_ast.unparse(b) for b in c.bases] == ["unittest.TestCase"] for c in classes),
          "語法樹列不到繼承來的案例,會靜默少跑;要加變體類別就先改這裡列案例的方式")
    names = [f"{c.name}.{f.name}" for c in classes for f in c.body
             if isinstance(f, (_ast.FunctionDef, _ast.AsyncFunctionDef)) and f.name.startswith("test")]
    cut = [n.split(".")[1] for n in names].index(_TQ_CLI_SPLIT)
    part = names[:cut] if first else names[cut:]
    run = subprocess.run([sys.executable, "scripts/test_test_quality_cli.py", *part],
                         cwd=root, capture_output=True, text=True, timeout=150)
    check("測試品質收證、歸因與無效結果獨立控制", bool(part) and len(set(names)) == len(names) and run.returncode == 0 and f"Ran {len(part)} tests" in run.stderr,
          (run.stdout + run.stderr)[-4000:])


def t_test_quality_cli():
    """scripts/test_test_quality_cli.py 的前段:收證與歸因。檔名要寫在這裡:推送前按改到的檔名挑測試,只看 t_ 函式自己的原始碼,不看它叫的輔助函式。"""
    _tq_cli_part(True)


def t_tq_cli_process_and_deploy():
    """scripts/test_test_quality_cli.py 的後段:子程序收尾、缺檔與部署。名字不能含前段那支的全名:綁定用子字串挑測試,對到兩支會判撞名、證據不足。"""
    _tq_cli_part(False)


def t_qo_ablation_scorer_suite():
    """情境出題對照實驗計分器的整組單元測試(自主迴圈測試檔的 TestQoAblation),包成主測試檔的入口,
    讓修正紀錄與條款能綁(代碼審 code-後端情境出題 r1:最後統計方向、一致率重算、遮罩、壞檔)。"""
    _need_src("governance/eval/qo-ablation-2026-10/qo_ablation.py")
    root = Path(GRAPHCTL).resolve().parent.parent
    run = subprocess.run([sys.executable, "scripts/test_autonomous_loop.py", "TestQoAblation"],
                         cwd=root, capture_output=True, text=True, timeout=120)
    import re
    output = run.stdout + run.stderr
    check("計分器整組測試全綠", run.returncode == 0 and re.search(r"Ran [1-9][0-9]* tests", output) is not None, output[-4000:])


def t_scenario_probe_collect_only_and_answer_cap():
    """情境探針:只收回答的題省略判準欄位不崩、回答上限照參數傳到每一場(代碼審 code-後端情境出題 r1 外家席、正確性席、架構席)。"""
    root = Path(GRAPHCTL).resolve().parent.parent
    names = ["TestScenarioProbeAblation.test_collect_only_without_expect_key_grades_without_crash",
             "TestScenarioProbeAblation.test_answer_max_flows_as_argument_not_global",
             "TestScenarioProbeAblation.test_validate_scenario_collect_only_allows_empty_expect",
             "TestScenarioProbeAblation.test_answer_max_reaches_codex_runner_and_cli_wiring"]
    run = subprocess.run([sys.executable, "scripts/test_autonomous_loop.py", *names],
                         cwd=root, capture_output=True, text=True, timeout=120)
    output = run.stdout + run.stderr
    check("探針四支相關測試全綠", run.returncode == 0 and f"Ran {len(names)} tests" in output, output[-4000:])


def t_probe_attempt_ledger_clock():
    """用量帳的時鐘:拿到寫鎖之後才讀(兩方搶名額不誤判成時鐘回撥)、時鐘壞時不留空帳檔、鎖後讀到壞時鐘照樣停
    (代碼審 code-用量帳拿鎖後讀時鐘;主線 CI 自主迴圈測試時好時壞的根因)。包成主測試檔的入口,讓修正紀錄與筆記能綁。"""
    root = Path(GRAPHCTL).resolve().parent.parent
    names = ["TestScenarioProbeAblation.test_attempt_ledger_reads_clock_after_lock",
             "TestScenarioProbeAblation.test_attempt_ledger_bad_clock_leaves_no_ledger_file",
             "TestScenarioProbeAblation.test_attempt_ledger_bad_clock_after_lock_stops"]
    run = subprocess.run([sys.executable, "scripts/test_autonomous_loop.py", *names],
                         cwd=root, capture_output=True, text=True, timeout=120)
    output = run.stdout + run.stderr
    check("用量帳時鐘三支測試全綠", run.returncode == 0 and f"Ran {len(names)} tests" in output, output[-4000:])


def t_test_quality_scan_cli():
    _need_src("scripts/test_quality_scan.py")
    _need_src("scripts/test_test_quality_scan.py")
    root = Path(GRAPHCTL).resolve().parent.parent
    run = subprocess.run([sys.executable, "scripts/test_test_quality_scan.py"],
                         cwd=root, capture_output=True, text=True, timeout=60)
    import re
    output = run.stdout + run.stderr
    check("測試品質掃描的獨立反例與不完整狀態", run.returncode == 0 and
          re.search(r"Ran [1-9][0-9]* tests", output) is not None,
          output[-5000:])


def t_test_quality_handbook_controls():
    import re
    _need_src("governance/eval/test_test_quality_handbook.py")
    root = Path(GRAPHCTL).resolve().parent.parent
    run = subprocess.run([sys.executable, "governance/eval/test_test_quality_handbook.py"],
                         cwd=root, capture_output=True, text=True, timeout=60)
    output = run.stdout + run.stderr
    check("手冊實驗判讀與模型程序清理獨立控制", run.returncode == 0 and
          re.search(r"Ran [1-9][0-9]* tests", output) is not None,
          output[-5000:])


def t_skills_no_regression_selftest():
    _need_src("governance/eval/skills-no-regression/selftest.py")
    root = Path(GRAPHCTL).resolve().parent.parent
    run = subprocess.run([sys.executable, "-B", "governance/eval/skills-no-regression/selftest.py"],
                         cwd=root, capture_output=True, text=True, timeout=300)
    output = run.stdout + run.stderr
    check("技能檔改版評測的判定、判分、補跑與中斷收尾各有獨立反例",
          run.returncode == 0 and run.stdout.count("\nok t_") > 30 and "FAIL" not in output, output[-5000:])


# ── 測試名收自由字串(Projects/測試名收自由字串_計劃,2026-10-15)──
# 判準來源:計劃條款裡寫死的輸入與預期(人工確認的例子),以及 2026-10-15 在 Vitest 5.0.4、Playwright 1.64.1、
# Jest 30.5.2 實跑的篩選行為;expected 一律寫死字面,不呼叫被測函式產生。

def _fs_write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def _fs_discover(profile, files):
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-fsname-"))
    for rel, text in files.items():
        _fs_write(root, rel, text)
    return m.discover_test_methods(root, m._profile_copy(profile))


def t_js_free_string_test_names_discovered():
    """[S1][S26] Jest/Vitest 標題整串收(中文、空白、括號);.each、帶 ${ 的樣板不收;含半形逗號或方括號的標題不收。
    應抓到的錯:擷取群組退回識別字 → ①紅;名稱規則過濾拿掉 → ③紅;反引號樣板不排除 ${ → ②紅
    (.each 那半是結構性的:修飾詞清單本來就沒有 .each,收不進來)。"""
    got = _fs_discover("node-jest", {"src/a.test.ts": (
        "describe('訂單 表單', () => {\n"
        "  it('下單後 按鈕會停用', () => {})\n"
        "  test(\"shows error (500)\", () => {})\n"
        "  it.each([1, 2])('each %s', () => {})\n"
        "  it(`tpl ${x}`, () => {})\n"
        "  it('when offline, shows banner', () => {})\n"
        "  it('顯示 [草稿] 標籤', () => {})\n"
        "})\n")})
    check("①三個完整字串都收到", {"訂單 表單", "下單後 按鈕會停用", "shows error (500)"} <= got, repr(got))
    check("②.each 與帶 ${ 的樣板不收", not any(g.startswith(("each", "tpl")) for g in got), repr(got))
    check("③含半形逗號、方括號的標題不收", "when offline, shows banner" not in got and "顯示 [草稿] 標籤" not in got
          and not any("offline" in g or "草稿" in g for g in got), repr(got))
    check("④只收到這三支(沒有多收半截名字)", got == {"訂單 表單", "下單後 按鈕會停用", "shows error (500)"}, repr(got))


def t_js_comment_strip_keeps_strings():
    """[S29] 剝註解要認得字串:標題裡的 http:// 不被截斷、/* 不吞掉後面的測試;字串外的真註解照剝。
    應抓到的錯:node-jest 的 comment_strip 改回 c-style → ①②紅。"""
    got = _fs_discover("node-jest", {"src/b.test.ts": (
        "it('開啟 http://localhost:3000 首頁', () => {})\n"
        "it('GET /api/* 回 200', () => {})\n"
        "/** 說明 */\n"
        "it('結帳', () => {})\n"
        "// it('行註解裡的假測試', () => {})\n"
        "/* it('塊註解裡的假測試', () => {}) */\n")})
    check("①三支都收到", {"開啟 http://localhost:3000 首頁", "GET /api/* 回 200", "結帳"} <= got, repr(got))
    check("②註解裡的假測試照剝", not any("假測試" in g for g in got), repr(got))


def t_js_comment_strip_linear():
    """[S30] 8000 行各帶一個字串外、沒有結尾的 /*(舊的兩段式剝法是二次方,這個量要十秒以上)→ 1 秒內;
    另 8000 行標題裡帶 /* 的也一樣。應抓到的錯:剝法改回 /\\*.*?\\*/ → ①紅。"""
    import time as _t
    m = _load_lumos_inproc()
    mode = m.TEST_PROFILES["node-jest"].get("comment_strip", "c-style")   # 正式設定用的那種剝法
    bare = "".join(f"it('t{i}', () => {{}}) /* 沒結尾\n" for i in range(8000))
    t0 = _t.monotonic()
    m._strip_test_comments(bare, mode)
    d1 = _t.monotonic() - t0
    inlit = "".join(f"it('GET /api/v{i}/* x', () => {{}})\n" for i in range(8000))
    t0 = _t.monotonic()
    out = m._strip_test_comments(inlit, mode)
    d2 = _t.monotonic() - t0
    check("①字串外沒結尾的 /* × 8000 行 < 1 秒", d1 < 1.0, f"{d1:.2f}s")
    check("②標題裡的 /* × 8000 行 < 1 秒且原樣留下", d2 < 1.0 and out == inlit, f"{d2:.2f}s")


def t_js_title_partial_or_member_not_collected():
    """[S31][S32][S33] 只拿得到一部分的字面、別的物件的 .test(、沒還原的跳脫都不收;認得的三種跳脫照還原。
    應抓到的錯:拿掉「後面接逗號或右括號」→ ①紅;拿掉「前面不能是點號」→ ②紅;拿掉跳脫檢查 → ③紅。"""
    got = _fs_discover("node-jest", {"src/c.test.ts": (
        "it('下單' + suffix, () => {})\n"
        "expect(/\\d/.test('hello world')).toBe(false)\n"
        "it('a\\u4e2d', () => {})\n"
        "it('doesn\\'t double submit', () => {})\n")})
    check("①串接的字面不收『下單』", "下單" not in got, repr(got))
    check("②別的物件的 .test('hello world') 不收", "hello world" not in got, repr(got))
    check("③\\u 跳脫不收", not any(g.startswith("a") and len(g) <= 7 for g in got), repr(got))
    check("④\\' 還原成單引號", "doesn't double submit" in got, repr(got))


def t_playwright_free_string_names_discovered():
    """[S2][S47] Playwright:test、test.describe 標題整串收,test.step 不收;只掃 *.spec.* / *.test.*。
    應抓到的錯:擷取退回識別字 → ①紅;補的檔名錨拿掉 → ③紅。"""
    got = _fs_discover("playwright", {
        "e2e/login.spec.ts": ("import { test } from '@playwright/test'\n"
                              "test.describe(\"結帳 流程\", () => {\n"
                              "  test('登入後 看得到訂單', async ({ page }) => {\n"
                              "    await test.step('點開 選單', async () => {})\n"
                              "  })\n"
                              "})\n"),
        "src/app.ts": "export const x = test('不是測試檔', () => {})\n"})
    check("①兩個完整字串都收到", {"結帳 流程", "登入後 看得到訂單"} <= got, repr(got))
    check("②test.step 不收", "點開 選單" not in got, repr(got))
    check("③不是測試檔名的 src/app.ts 不掃", "不是測試檔" not in got, repr(got))


def t_dart_profile_discovery_titles():
    """[S3][S33] dart:test/testWidgets 標題整串收;$ 插值不收;註解照剝;非 *_test.dart 不掃。
    (原本同名的 t_dart_profile_discovery 有兩支,前一支被後一支蓋掉、從沒跑過;這支取代前一支,連 scaffold 檔名錨那條一起搬過來。)
    應抓到的錯:擷取退回識別字 → ①紅;Dart 字面不排除 $ → ②紅。"""
    got = _fs_discover("dart", {
        "test/order_test.dart": ("void main() {\n"
                                 "  test('alpha_check', () {});\n"
                                 "  testWidgets('下單 鈕 停用', (tester) async {});\n"
                                 "  test('$name 失敗', () {});\n"
                                 "  /* test('dead_commented', () {}); */\n"
                                 "  // test('line_commented', () {});\n"
                                 "}\n"),
        "test/helper.dart": "void main() { test('in_helper', () {}); }\n"})
    check("①識別字與句子名都收到", {"alpha_check", "下單 鈕 停用"} <= got, repr(got))
    check("②$ 插值不收", not any("失敗" in g for g in got), repr(got))
    check("③註解照剝", "dead_commented" not in got and "line_commented" not in got, repr(got))
    check("④非 *_test.dart 不掃", "in_helper" not in got, repr(got))
    import fnmatch as _fn
    m = _load_lumos_inproc()
    prof = m.TEST_PROFILES["dart"]
    fname = prof["scaffold_name"].format(m="pay_guard") + prof["scaffold_ext"]
    check("⑤scaffold 產物 pay_guard_test.dart 命中檔名錨", fname == "pay_guard_test.dart"
          and any(_fn.fnmatch(fname, g) for g in prof["file_name_match"]), fname)


def t_kotlin_backtick_comma_name_still_collected():
    """[S34] Kotlin 反引號名含逗號照收(名稱規則的過濾只套字串標題型)。應抓到的錯:過濾套到所有 profile → ①紅。"""
    got = _fs_discover("kotlin-junit", {"src/test/kotlin/A.kt": (
        "class A {\n  @Test fun `when offline, shows banner`() {}\n  @Test fun plainName() {}\n}\n")})
    check("①含逗號的反引號名照收、拆殼", "when offline, shows banner" in got, repr(got))
    check("②識別字名照收", "plainName" in got, repr(got))


def t_backtick_strip_only_full_wrap():
    """[S35] 標題開頭是反引號字(`useFoo` 回傳 x)時,掃描與 [test:] 解出的名稱一字不差;整串包住的 Kotlin 名才拆殼。
    應抓到的錯:discover 改回 .strip('`') → ①紅。"""
    m = _load_lumos_inproc()
    got = _fs_discover("node-jest", {"src/d.test.ts": "it('`useFoo` 回傳 x', () => {})\n"})
    check("①掃描收到原樣『`useFoo` 回傳 x』", "`useFoo` 回傳 x" in got, repr(got))
    check("②[test:] 解出同一個名稱", m.resolve_test_refs("[test:`useFoo` 回傳 x]", {}, "p") == [("p", "`useFoo` 回傳 x")], "")
    check("③整串包住才拆殼", m.resolve_test_refs("[test:`kotlin name`]", {}, "p") == [("p", "kotlin name")], "")


def t_test_ref_split_rules():
    """[S6][S7][S8][S9][S42][S43] 一格 [test:] → (平台, 名稱) 全庫一套:多平台冒號前是已定義平台才是前綴;
    長得像平台名的未定義前綴照擋;單平台整串;半形逗號切、全形逗號不切;全形冒號前綴限已定義平台。
    應抓到的錯:_test_names_of 留著自己的前綴切法 → ⑥紅;單平台也切冒號 → ⑤紅。"""
    m = _load_lumos_inproc()
    P = {"web": {}, "py": {}}
    check("①多平台:web:API: 逾時 顯示重試 → (web, 'API: 逾時 顯示重試')",
          m.resolve_test_refs("[test:web:API: 逾時 顯示重試]", P, "web") == [("web", "API: 逾時 顯示重試")], "")
    try:
        m.resolve_test_refs("[test:API: 逾時]", P, "web")
        ok, msg = False, ""
    except ValueError as e:
        ok, msg = True, str(e)
    check("②多平台:API 不是平台 → 壞名,訊息講要寫平台前綴", ok and "平台前綴" in msg and "[test:web:API: 逾時]" in msg, msg)
    check("③半形逗號切成兩支", m.resolve_test_refs("[test:甲 乙,丙]", {}, "p") == [("p", "甲 乙"), ("p", "丙")], "")
    check("④全形逗號是名稱的一部分", m.resolve_test_refs("[test:甲，乙]", {}, "p") == [("p", "甲，乙")], "")
    check("⑤單平台:API: 逾時 整串當名稱", m.resolve_test_refs("[test:API: 逾時]", {}, "p") == [("p", "API: 逾時")], "")
    def names(s):
        return m._test_names_of(m.slot_parse("x " + s))[0]
    check("⑥_test_names_of 不吃冒號後空白、只切半形逗號",
          names("[test:API: 逾時]") == ["API: 逾時"] and names("[test:甲 乙,丙]") == ["甲 乙", "丙"]
          and names("[test:甲，乙]") == ["甲，乙"], repr(names("[test:API: 逾時]")))
    check("⑦全形冒號前綴、py 是平台 → (py, test_alive)",
          m.resolve_test_refs("[test:py：test_alive]", P, "web") == [("py", "test_alive")], "")
    check("⑧全形冒號、前面不是平台 → 整串歸預設平台", m.resolve_test_refs("[test:說明：甲]", P, "web") == [("web", "說明：甲")], "")


def t_test_name_ok_rules():
    """[S10][S45] 名稱規則:200 字合法、201 字壞名、全空白壞名;方括號、半形逗號、控制字元、減號開頭壞名;
    中文、空白、括號、冒號、引號、全形標點合法。推送前合約測試閘(_classify_test_refs)照它判壞名。
    應抓到的錯:上限改成 <200 → ①紅;拿掉控制字元判斷 → ③紅。"""
    m = _load_lumos_inproc()
    check("①200 字合法、201 字壞名、全空白壞名",
          m._test_name_ok("字" * 200) and not m._test_name_ok("字" * 201) and not m._test_name_ok("   "), "")
    check("②中文、空白、括號、冒號、引號、全形標點合法",
          all(m._test_name_ok(x) for x in ["下單後 按鈕會停用", "shows error (500)", "API: 逾時", "doesn't", "送出，停用。"]), "")
    bad = ["a[b", "a]b", "a,b", "-x", "a\nb", "a‮b", "a\x07b"]
    check("③方括號、半形逗號、減號開頭、換行、雙向覆寫、控制字元都壞名", not any(m._test_name_ok(x) for x in bad),
          repr([x for x in bad if m._test_name_ok(x)]))
    rows = m._classify_test_refs("[test:-rf]", "n", {}, "p", lambda p: {"-rf"}, lambda p: "")
    check("④推送前合約測試閘:減號開頭判壞名(就算索引裡有)", rows and rows[0][3] == "bad-name", repr(rows))


def _fs_clause_rows(text, methods, hay=""):
    m = _load_lumos_inproc()
    return m.clause_bindings(text, {}, "p", lambda p: set(methods), lambda p: hay)


def t_clause_binds_free_string():
    """[S4][S5][S27][S46] 條款綁定整串比對:同名 → 綁了;只綁前半 → 懸空;一格有半形逗號被切開而都不是真測試 →
    懸空並印提示;句子名裡的點號不走「類別.方法」後綴比對。
    應抓到的錯:改成子字串比對 → ②紅;_dotted_ident 拿掉 → ④紅。"""
    m = _load_lumos_inproc()
    real = {"下單後 按鈕會停用", "when offline"}
    def st(t):
        return _fs_clause_rows(t, real)[0]["state"]
    check("①同名 → 綁了", st("- [S1] 當甲時,乙應丙。[test:下單後 按鈕會停用]\n") == "bound", "")
    check("②只綁前半 → 懸空", st("- [S1] 當甲時,乙應丙。[test:下單後]\n") in m._CLAUSE_HANG_STATES, "")
    text = "- [S1] 當甲時,乙應丙。[test:when offline, shows banner]\n"
    rows = _fs_clause_rows(text, {"下單後 按鈕會停用"})
    _st, lines = m._clause_check(text, rows, grammar=False, tag="spec-gate")
    out = "\n".join(lines)
    check("③逗號切開都不是真測試 → 懸空、印綁不了的提示",
          rows[0]["state"] in m._CLAUSE_HANG_STATES and "含逗號或方括號的測試名綁不了" in out, out)
    check("④購物車.下單後 按鈕會停用 → 懸空(不拿最後一段比)",
          m._classify_test_refs("[test:購物車.下單後 按鈕會停用]", "n", {}, "p", lambda p: real, lambda p: "")[0][3] != "real", "")
    check("⑤類別.方法 寫法照舊拿最後一段比",
          m._classify_test_refs("[test:OrderTests.Pays]", "n", {}, "p", lambda p: {"Pays"}, lambda p: "")[0][3] == "real", "")


def t_clause_check_marks_hanging():
    """[S11][S12] 有懸空時條款綁定那一行不印 ✓,印 ⚠ 與「懸空 k 只提醒不擋」並逐條列出;回傳狀態照舊 ok;
    規格閘與處置閘第五步共用 _clause_check(tag 不同)。全懸空時跑那一行講「綁了測試但全懸空」。
    應抓到的錯:懸空時照舊印 ✓ → ①紅;逐條列出拿掉 → ②紅;跑那一行改回舊句 → ⑤紅。"""
    import io, contextlib
    m = _load_lumos_inproc()
    text = "- [S1] 當甲時,乙應丙。[test:不存在的 測試]\n- [S2] 當丁時,戊應己。[test:有的]\n"
    rows = _fs_clause_rows(text, {"有的"})
    for tag in ("spec-gate", "disposal"):
        st, lines = m._clause_check(text, rows, grammar=False, tag=tag)
        out = "\n".join(lines)
        check(f"①[{tag}] 有懸空不印 ✓、印 ⚠ 與「懸空 1 只提醒不擋」",
              "✓" not in out and "⚠" in out and "懸空 1 只提醒不擋" in out, out)
        check(f"②[{tag}] 逐條列出懸空的編號與名稱", "S1(第 1 行)不存在的 測試" in out and "S2(" not in out, out)
        check(f"③[{tag}] 回傳狀態照舊 ok", st == "ok", st)
    rows2 = _fs_clause_rows("- [S1] 當甲時,乙應丙。[test:有的]\n", {"有的"})
    st2, lines2 = m._clause_check("- [S1] 當甲時,乙應丙。[test:有的]\n", rows2, grammar=False, tag="spec-gate")
    check("④沒懸空照舊印 ✓", st2 == "ok" and "✓" in "\n".join(lines2), "\n".join(lines2))
    allhang = _fs_clause_rows("- [S1] 當甲時,乙應丙。[test:不存在]\n", set())
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        r = m._spec_gate_runnable([], {}, allhang)
    check("⑤全懸空:跑那一行講「綁了測試但全懸空」", r is False and "1 條綁了測試但全懸空" in buf.getvalue(), buf.getvalue())


def t_run_cmd_name_filter_escape():
    """[S13][S14][S15][S39] 名字交給名稱篩選:regex 平台跳脫正規式字元與斜線,plain(dart)只加 shell 引號,
    含單引號、$、反引號、分號的名稱交給 shell 剛好一個引數。預期指令是手寫字面。
    應抓到的錯:跳脫拿掉 → ①紅;斜線不跳 → ④紅;改成先引號後跳脫 → ③紅。"""
    import shlex
    m = _load_lumos_inproc()
    nm = "shows error (500) + retry?"
    check("①node-jest:npx jest -t 'shows error \\(500\\) \\+ retry\\?'",
          m._run_cmd_expand("npx jest -t {method}", nm, name_filter="regex") == "npx jest -t 'shows error \\(500\\) \\+ retry\\?'",
          m._run_cmd_expand("npx jest -t {method}", nm, name_filter="regex"))
    check("②dart:只加 shell 引號",
          m._run_cmd_expand("flutter test --plain-name {method}", nm, name_filter="plain")
          == "flutter test --plain-name 'shows error (500) + retry?'", "")
    evil = "it's $(rm -rf x); `y` 下單"
    argv = shlex.split(m._run_cmd_expand("npx jest -t {method}", evil, name_filter="regex"))
    check("③含單引號、$、反引號、分號 → shell 切出剛好一個名稱引數", len(argv) == 4 and argv[:3] == ["npx", "jest", "-t"]
          and argv[3] == "it's \\$\\(rm -rf x\\); `y` 下單", repr(argv))
    check("④playwright:/api/ 的斜線被跳脫",
          m._run_cmd_expand("npx playwright test -g {method}", "/api/", name_filter="regex") == "npx playwright test -g '\\/api\\/'", "")


def t_name_filter_collision_not_green():
    """[S36][S37][S38] 撞名靠事前靜態檢查:node-jest 綁『登入』、另有『登入後 看得到訂單』→ 不跑、記證不出(推送前閘不判綠),
    規格閘判弱證據並列出撞到的標題;Login 與 login 也算撞名(Jest、Playwright 不分大小寫,2026-10-15 實測)。
    run_cmd 是一支會失敗的指令:真的被跑到就是紅,所以「證不出」只會來自事前檢查。
    應抓到的錯:撞名檢查拿掉 → ①紅(變成真跑→紅);改成分大小寫 → ③紅。"""
    import json as _j
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-fscoll-"))
    _fs_write(root, ".lumos/config.json", _j.dumps({"test_profile": "node-jest", "test": {"run_cmd": "false {method}"}}))
    _fs_write(root, "src/a.test.ts", "it('登入', () => {})\nit('登入後 看得到訂單', () => {})\nit('Login', () => {})\nit('login', () => {})\nit('結帳', () => {})\n")
    res, err = m._run_bound_tests(root, [("S1", "node-jest", "登入", "real")])
    check("①撞名:不跑、記證不出、原因列出撞到的標題",
          res and res[0][3] == "unproven" and "登入後 看得到訂單" in res[0][4], repr(res) + str(err))
    v, why = m._spec_gate_verdict(None, False, res[0][3], res[0][4])
    check("②規格閘判弱證據、原因是撞名", v == "weak" and "撞名" in why, f"{v} {why}")
    check("③Login 與 login 算撞名", m._name_filter_collisions("Login", {"Login", "login"}, "regex") == ["login"], "")
    res2, _ = m._run_bound_tests(root, [("S2", "node-jest", "結帳", "real")])
    check("④沒撞名的照常真跑(這支指令會失敗 → 紅)", res2 and res2[0][3] == "red", repr(res2))
    check("⑤ident 平台不查撞名", m._name_filter_collisions("t_pay", {"t_pay", "t_pay_extra"}, "ident") == [], "")


def t_multiplatform_method_regex_override():
    """[S16][S17] 多平台:平台設定(跟 run_cmd 同一層)寫 method_regex → 那個平台用它;巢狀量詞 → 帶平台名警告、沿用內建。
    應抓到的錯:load_platforms 不套覆蓋 → ①紅。"""
    import io, contextlib
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-fsmp-"))
    cfg = {"default_platform": "web", "platforms": {"web": {"profile": "node-jest", "root": ".",
                                                            "method_regex": r"spec\(\s*'([^']+)'"}}}
    pd = m.load_platforms(root, cfg=cfg)
    check("①平台的 method_regex 被採用", pd["platforms"]["web"]["profile"]["method_re"].pattern == r"spec\(\s*'([^']+)'", "")
    cfg["platforms"]["web"]["method_regex"] = "(a+)+$"
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        pd2 = m.load_platforms(root, cfg=cfg)
    check("②巢狀量詞:警告帶平台名、沿用內建", "platforms['web'].method_regex" in err.getvalue()
          and pd2["platforms"]["web"]["profile"]["method_re"] is m.JEST_TEST_RE, err.getvalue())


def _fs_bind_vault(cfg):
    import json as _j
    root = Path(tempfile.mkdtemp(prefix="gctl-fsbind-"))
    vault = root / "docs" / "kg"
    for sub in ("Systems", "Verification", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    _fs_write(root, ".lumos/config.json", _j.dumps(cfg))
    (vault / "Systems" / "S.md").write_bytes(
        ("---\ntype: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 下單鈕防連點ABC\n---\n# S\n").encode("utf-8"))
    _fs_write(root, "web/src/a.test.ts", "it('下單後 按鈕會停用', () => {})\n")
    return root, vault


def t_guard_bind_free_string_name():
    """[S18] guard bind 收句子名,原樣寫進 [test:web:…];多平台沒帶 --platform 而名稱有冒號 → 擋。
    應抓到的錯:bind 留著 IDENT_RE → ①紅。"""
    _root, vault = _fs_bind_vault({"default_platform": "web", "platforms": {"web": {"profile": "node-jest", "root": "web"}}})
    r = run(vault, "guard", "bind", "Systems/S", "下單鈕防連點ABC", "下單後 按鈕會停用", "--platform", "web")
    s = read(vault / "Systems" / "S.md")
    check("①寫出 [test:web:下單後 按鈕會停用]", "[test:web:下單後 按鈕會停用]" in s, s + r.stdout + r.stderr)
    r2 = run(vault, "guard", "bind", "Systems/S", "下單鈕防連點ABC", "API: 逾時")
    check("②多平台、名稱有冒號、沒帶 --platform → 擋", r2.returncode == 2 and "--platform" in r2.stderr, r2.stderr)
    r3 = run(vault, "guard", "list")
    check("③guard list 判真綁", "真綁 1" in r3.stdout, r3.stdout)


def t_guard_scaffold_rejects_free_string_name():
    """[S19] guard scaffold 拿名字產程式碼和檔名,句子名擋下並指去 guard bind。應抓到的錯:擋下訊息沒指路 → ①紅。"""
    _root, vault = _fs_bind_vault({"test_profile": "node-jest"})
    r = run(vault, "guard", "scaffold", "--node", "Systems/S", "--invariant", "下單鈕防連點ABC",
            "--method", "下單後 按鈕會停用", "--type", "behavioral", "--claim", "x")
    check("①擋下並指去 guard bind", r.returncode == 2 and "guard bind" in r.stderr and "'下單後 按鈕會停用'" in r.stderr, r.stderr)


def t_kill_free_string_name_paths():
    """[S20][S40][S44] 殺傷力配方:句子名過名稱規則(guard kill 不再判不合法)、照平台跳脫;多平台 test 欄 `API: 逾時 顯示重試`
    整串保留;不在合約清單時提醒印的 guard bind 指令,名稱經引號、shell 切得正確。
    應抓到的錯:_kill_method_name 改回見冒號就切 → ①紅;bind 指令名稱沒加引號 → ③紅。"""
    import shlex
    m = _load_lumos_inproc()
    pd = {"multiplatform": True, "default_platform": "web", "platforms": {"web": {}, "api": {}}}
    check("①多平台 API: 逾時 顯示重試 整串保留", m._kill_method_name("API: 逾時 顯示重試", pd) == "API: 逾時 顯示重試", "")
    check("②定義過的前綴照剝", m._kill_method_name("web:下單後 按鈕會停用", pd) == "下單後 按鈕會停用"
          and m._test_name_ok(m._kill_method_name("web:下單後 按鈕會停用", pd)), "")
    nm = "it's 下單 後"
    b = {"kind": "unbound", "plat": "web", "method": nm, "listed": [("web", "別支")]}
    msg = m._kill_binding_msg("Systems/S.md", {"invariant": "防連點", "test": nm}, b, pd)
    cmd = msg.split("lumos guard bind ", 1)[1].split("(", 1)[0]
    argv = shlex.split(cmd)
    check("③提醒印的 guard bind 指令:shell 切出 [節點, 片段, 名稱]", argv[1:3] == ["防連點", nm], repr(argv) + msg)


def t_dispositions_free_string_names():
    """[S41] 處置帳 test: 證據:單平台整串當名稱;單平台寫成 識別字:識別字 照舊講「沒開多平台」;名稱過名稱規則。
    應抓到的錯:單平台見冒號就拒 → ①紅;B11 提示拿掉 → ②紅。"""
    m = _load_lumos_inproc()
    check("①單平台 test:API: 逾時 顯示重試 → 整串", m._dispositions_split_test("test:API: 逾時 顯示重試", {}, "py") == ("py", "API: 逾時 顯示重試"), "")
    p, why = m._dispositions_split_test("test:app:test_scope_cancel", {}, "py")
    check("②單平台 app:test_scope_cancel → 沒開多平台", p is None and "沒開多平台" in why, why)
    p3, why3 = m._dispositions_split_test("test:a,b", {}, "py")
    check("③含半形逗號 → 不合法", p3 is None and "不合法" in why3, why3)
    check("④多平台 web:下單 後", m._dispositions_split_test("test:web:下單 後", {"web": {}}, "web") == ("web", "下單 後"), "")


def t_archive_and_trace_free_string_names():
    """[S21][S28] 歸檔與 guard trace 找測試名的邊界:中文頭尾的句子名也配得到,英數頭尾照舊有邊界(Pay 不配 Payment)。
    guard trace 實跑:驗證紀錄提到句子名 → 列出那篇。應抓到的錯:改回 ASCII \\b → ①紅、③紅。"""
    m = _load_lumos_inproc()
    rx = m._test_name_boundary_re(["下單後 按鈕會停用", "Pay"])
    check("①中文頭尾的句子名配得到(含緊貼中文)", bool(rx.search("驗了下單後 按鈕會停用這支")), "")
    check("②英數頭尾照舊有邊界:Payment 不算 Pay、守衛Pay跑算", not rx.search("Payment") and bool(rx.search("守衛Pay跑")), "")
    _root, vault = _fs_bind_vault({"test_profile": "node-jest"})
    (vault / "Systems" / "S.md").write_bytes(
        ("---\ntype: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 下單鈕防連點ABC [test:下單後 按鈕會停用]\n---\n# S\n").encode("utf-8"))
    (vault / "Verification" / "2026-10-15_v.md").write_bytes(
        ("---\ntype: verification\nstatus: pass\n---\n# v\n跑了下單後 按鈕會停用,綠。\n").encode("utf-8"))
    r = run(vault, "guard", "trace")
    check("③guard trace 列出提到句子名的驗證紀錄", "2026-10-15_v" in r.stdout, r.stdout + r.stderr)


def t_note_test_refs_free_string():
    """[S22][S23] 推送前的筆記測試綁定檢查(note-shape,跟 doctor S20 同一支判法):句子名指得到真測試 → 不列;找不到 → 列出。
    應抓到的錯:掃描退回識別字 → ①紅。"""
    root, base = _tr_repo(cfg_extra={"test_profile": "node-jest"}, tests=False)
    _nh_file(root, "src/a.test.ts", "it('下單後 按鈕會停用', () => {})\n")
    _nh_commit(root, "tests")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:下單後 按鈕會停用]")
    rc, out = _tr_push(root, base)
    check("①指得到真測試的句子名 → 放行", rc == 0, out[-600:])
    _tr_commit_note(root, summary="KEY:x\nWHY:一句 [test:下單後 按鈕不存在]")
    rc2, out2 = _tr_push(root, base)
    check("②找不到的句子名 → 列出並擋", rc2 == 1 and "下單後 按鈕不存在" in out2, out2[-600:])


def t_spec_gate_items_ignore_inline_code():
    """規格閘要跑的測試只取條款行「看得見」的 [test:](反引號裡的範例不算),跟條款綁定判狀態用同一份文字。
    2026-10-15 實作時抓到:條款寫「應寫出 `[test:web:下單後 按鈕會停用]`」時,規格閘把反引號裡的範例也拿去跑、判紅。
    應抓到的錯:_spec_gate_items 改回讀原行 → ①紅。"""
    m = _load_lumos_inproc()
    text = "- [S1] 當甲時,應寫出 `[test:範例 名稱]`。[test:t_real]\n"
    rows = _fs_clause_rows(text, {"t_real"})
    items = m._spec_gate_items(text, rows, {}, "p")
    check("①只跑看得見的那支", items == [("S1", "p", "t_real", "real")], repr(items))


def t_identifier_test_bindings_unchanged():
    """[S24] 既有識別字名(C# PayGuardTests.Rejects_Zero、Kotlin `rejects zero amount`、Python t_pay_guard)判定與展開指令照舊。
    預期值是改動前的行為(手寫字面)。應抓到的錯:ident 平台也跳脫 → ③紅;類別.方法 後綴比對被收窄過頭 → ①紅。"""
    m = _load_lumos_inproc()
    def cls(ref, ms):
        return m._classify_test_refs(f"[test:{ref}]", "n", {}, "p", lambda p: ms, lambda p: "")[0][3]
    check("①C# 類別.方法 → real", cls("PayGuardTests.Rejects_Zero", {"Rejects_Zero"}) == "real", "")
    check("②Kotlin 含空白的名稱(不帶反引號)→ real", cls("rejects zero amount", {"rejects zero amount"}) == "real", "")
    check("③python 展開不跳脫", m._run_cmd_expand("python3 -m pytest -k {method}", "t_pay_guard") == "python3 -m pytest -k t_pay_guard", "")
    check("④C# 展開不跳脫點號", m._run_cmd_expand("dotnet test --filter FullyQualifiedName~{method}", "A.B")
          == "dotnet test --filter FullyQualifiedName~A.B", "")
