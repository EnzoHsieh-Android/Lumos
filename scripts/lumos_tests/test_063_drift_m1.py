# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_063_drift_m1:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ═══ 舊句檢查 m1(Projects/舊句檢查_計劃;條款 [S1] 到 [S18] 一條一支)═══

_M1_VAULT = "docs/kg-knowledge"


class _M1Home:
    """把 HOME 換成一個乾淨的暫存目錄(定義快取與漏記痕跡都在 ~/.cache/lumos 底下,測試不碰真的家目錄)。"""

    def __init__(self, home=None):
        self.home = Path(home) if home else Path(tempfile.mkdtemp(prefix="gctl-m1home-"))

    def __enter__(self):
        import os as _o
        self.old = _o.environ.get("HOME")
        _o.environ["HOME"] = str(self.home)
        return self.home

    def __exit__(self, *a):
        import os as _o
        if self.old is None:
            _o.environ.pop("HOME", None)
        else:
            _o.environ["HOME"] = self.old


def _m1_note(root, rel, body, about=(), summary=None, typ="system", raw=None):
    """直接寫一篇筆記(圖譜內路徑 rel);raw 給了就整篇照寫(位元組或文字)。"""
    p = root / _M1_VAULT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if raw is not None:
        (p.write_bytes if isinstance(raw, bytes) else lambda t: p.write_text(t, encoding="utf-8"))(raw)
        return p
    fm = [f"type: {typ}", "status: doing"]
    if about:
        fm += ["about_code:"] + [f"  - {a}" for a in about]
    if summary is not None:
        fm += ["summary: |-"] + ["  " + x for x in summary.split("\n")]
    p.write_text("---\n" + "\n".join(fm) + "\n---\n" + body + "\n", encoding="utf-8")
    return p


def _m1_lno(root, rel, needle):
    lines = (root / _M1_VAULT / rel).read_text(encoding="utf-8-sig").split("\n")
    return next(i + 1 for i, ln in enumerate(lines) if needle in ln)


def _m1_commit(root, msg="c"):
    _nh_commit(root, msg)
    return _na_head(root)


def _m1_check(root, base, tip, home=None, now=None, deadline=None):
    """在行程內跑判定本體(HOME 換掉;列檔的行程內記憶清掉,每次都像新的推送)。"""
    import time as _t
    m = _load_lumos_inproc()
    m._DRIFT_LS_CACHE.clear()
    m._DRIFT_OID_CACHE.clear()
    kw = {} if now is None else {"now": now}
    with _M1Home(home):
        return m._drift_old_sentence_check(Path(root), base, tip, _M1_VAULT,
                                           deadline if deadline is not None else _t.monotonic() + 600, **kw)


def _m1_hits(res):
    return {(f["path"], f["line"], f["layer"], tuple(f["names"])) for f in res["handle"] + res["listed"]}


def _m1_run(root, rng, home=None, env=None):
    e = {"HOME": str(home or tempfile.mkdtemp(prefix="gctl-m1home-"))}
    e.update(env or {})
    out = _dr(root, "check", "--diff", rng, env=e)
    _m1_events(root)      # 每跑一次就看一次,記下先後
    return out


def _gov_events_all(docs_dir):
    """版控帳與本機帳(例行觀察,治理帳例行紀錄分流_計劃)合起來、依時間排序的事件——
    驗「這筆有沒有記下來」用;驗「記在哪一本」的是 t_gov_split_* 那幾支。排序照 lumos 的 _gov_ledger_rows_by_time。"""
    return _load_lumos()._gov_ledger_rows_by_time(Path(docs_dir))


def _gov_since(after, before):
    """after 比 before 多出來的事件(多重集合差,保留 after 的順序)。兩本帳依時間合併後,同一秒寫進不同本的事件
    先後不固定,不能用「先數筆數、再取第 N 筆以後」抓新事件。"""
    import json as _j
    left = {}
    for e in before:
        k = _j.dumps(e, sort_keys=True, ensure_ascii=False)
        left[k] = left.get(k, 0) + 1
    out = []
    for e in after:
        k = _j.dumps(e, sort_keys=True, ensure_ascii=False)
        if left.get(k):
            left[k] -= 1
        else:
            out.append(e)
    return out


_M1_SEEN = {}


def _m1_events(root):
    """舊句檢查的事件,照寫進去的先後。帳上的時間只到秒,同一秒寫進不同本的兩筆合讀後先後不固定(2026-12-27 線上紅過:取最後一筆卻拿到前一次的),
    所以上次看過的照上次的順序,新出現的排後面。兩次看之間同一秒寫了兩筆的,仍分不出先後:
    _m1_run 與 _m1_report 會自動看一次,繞過它們直接寫帳的,寫完自己叫一次。"""
    now, prev = [d for d in _gov_events_all(Path(root) / "docs") if d.get("check") == "old-sentence"], _M1_SEEN.get(str(root), [])
    _M1_SEEN[str(root)] = _gov_since(prev, _gov_since(prev, now)) + _gov_since(now, prev)
    return list(_M1_SEEN[str(root)])


def t_drift_m1_events_in_write_order():
    """_m1_events 的最後一筆就是最後寫進去的那筆,同一秒、不論先寫哪一本。翻紅釘:只照時間排 → 先寫本機帳那組紅;看過的不記 → 同一組紅;
    已經不在帳上的還留著 → ③紅。"""
    import json as _j
    m = _load_lumos()
    books = {"版控帳": ".governance-log.jsonl", "本機帳": m.GOV_LOCAL_LOG_NAME}
    for first, second in (("本機帳", "版控帳"), ("版控帳", "本機帳")):
        docs = Path(tempfile.mkdtemp(prefix="gctl-m1order-")) / "docs"
        docs.mkdir()
        for i, book in enumerate((first, second)):
            with open(m._docs_ledger_path(docs, books[book]), "a", encoding="utf-8") as f:
                f.write(_j.dumps({"ts": "2026-12-27T14:33:41+00:00", "check": "old-sentence", "n": i}) + "\n")
            got = [e["n"] for e in _m1_events(docs.parent)]
            check(f"先寫{first}、同一秒再寫{second}:寫完第 {i + 1} 筆,最後一筆就是它", got == list(range(i + 1)), got)
        m._docs_ledger_path(docs, books[first]).unlink()
        check("③帳上已經沒有的不留", [e["n"] for e in _m1_events(docs.parent)] == [1], str(_m1_events(docs.parent)))


def _m1_res(state="done", cand=3, handle=(), listed=(), **kw):
    r = {"state": state, "handle": list(handle), "listed": list(listed), "unparsable": [], "text_defs": [],
         "bad_notes": 0, "bad_touched": 0, "code_files": 2, "other_files": 0, "candidates": cand, "too_long": 0,
         "parsed": 0, "cache_hits": 0, "gone": {}, "long_lines": 0, "error": None}
    r.update(kw)
    return r


def _m1_f(path, line, names, layer="handle", text=None):
    return {"kind": "m1", "path": path, "line": line, "text": text or ("呼叫 " + " 與 ".join(names)),
            "why": "消失的名稱:" + "、".join(f"`{n}`(原本在 src/a.py)" for n in names), "names": list(names), "layer": layer}


def _m1_report(res, mode, root=None, base="a" * 40, tip="b" * 40):
    """行程內跑 _drift_m1_report,回 (rc, stderr)。root 不給就用一個沒有 docs/ 的空 git 專案(不寫帳;不是 git 專案的話讀表態檔會失敗,多印一句沒查成)。"""
    import contextlib, io
    m = _load_lumos_inproc()
    buf = io.StringIO()
    where = Path(root or tempfile.mkdtemp(prefix="gctl-m1rep-"))
    if not root:
        subprocess.run(["git", "init", "-q", str(where)], check=True, capture_output=True)
    with contextlib.redirect_stderr(buf), _M1Home():
        rc = m._drift_m1_report(where, mode, base, tip, _M1_VAULT, res)
    if root:
        _m1_events(root)
    return rc, buf.getvalue()


def t_drift_m1_disappeared_names():
    """[S1] 起點有、終點語料(排除清單照參考實作、含測試檔)的所有 Python 檔都沒定義 → 消失。
    搬到別支檔、搬進 tests/ 都不算;只剩 governance/ 或 build/ 還定義著算;只改 governance/ 底下的檔不抽候選。

    翻紅釘:終點語料拿掉 tests/(照 probe 的只看產品碼)→ ③紅;不查終點語料(只比同一支檔)→ ②紅;
    governance/ 算進語料 → ④紅。
    """
    print("t_drift_m1_disappeared_names")
    root = _nh_repo()
    names = ["foo_bar", "moved_to_test", "only_in_gov", "only_in_build", "truly_gone_x"]
    _nh_file(root, "src/a.py", "".join(f"def {n}():\n    pass\n\n" for n in names))
    _nh_file(root, "src/b.py", "x = 1\n")
    _nh_file(root, "tests/test_x.py", "def t_ok():\n    pass\n")
    _nh_file(root, "governance/eval/x.py", "def gov_only_def():\n    pass\n")
    _m1_note(root, "Systems/A.md", "# A\n" + "\n".join(f"用 {n} 做事" for n in [*names, "gov_only_def"]))
    base = _m1_commit(root, "base")
    _nh_file(root, "src/a.py", "y = 2\n")
    _nh_file(root, "src/b.py", "def foo_bar():\n    pass\n")
    _nh_file(root, "tests/test_x.py", "def t_ok():\n    pass\n\ndef moved_to_test():\n    pass\n")
    _nh_file(root, "governance/eval/x.py", "def gov_only_def():\n    pass\n\ndef only_in_gov():\n    pass\n")
    _nh_file(root, "build/x.py", "def only_in_build():\n    pass\n")
    tip = _m1_commit(root, "move")
    res = _m1_check(root, base, tip)
    check("①前置:判完、改到的程式檔算到 3 支(build/、governance/ 不算)", res["state"] == "done" and res["code_files"] == 3,
          str(res))
    gone = set(res["gone"])
    check("②搬到 b.py 不算消失", "foo_bar" not in gone, str(gone))
    check("③搬進 tests/test_x.py 定義也不算(終點語料含測試檔)", "moved_to_test" not in gone, str(gone))
    check("④只剩 governance/eval/x.py 或 build/x.py 還定義著 → 算消失", {"only_in_gov", "only_in_build", "truly_gone_x"} <= gone,
          str(gone))
    listed = {n for f in res["handle"] + res["listed"] for n in f["names"]}
    check("④筆記提到的消失名稱都列出、沒消失的不列", listed == {"only_in_gov", "only_in_build", "truly_gone_x"}, str(listed))
    _nh_file(root, "governance/eval/x.py", "def only_in_gov():\n    pass\n")
    tip2 = _m1_commit(root, "gov only")
    res2 = _m1_check(root, tip, tip2)
    check("⑤改到的只有 governance/ 底下的檔:不抽候選、不印不記(state 是 None)", res2["state"] is None
          and res2["candidates"] is None and not res2["gone"], str(res2))


def t_drift_m1_history_filters():
    """[S2] 撤除節(①節開頭撤除行;②節內 > 開頭、同一行含撤除字樣與範圍宣告字)與名稱所在那一句的 54 個歷史字眼 → 不列。

    翻紅釘:②不要求範圍宣告字(P4r2)→ ③golden 那節紅;拿掉 NOT_YET → ④紅;括號外不先遮括號對 → ⑤第一句紅;
    英文句點也切 → ⑥紅;字眼表少一個 → ⑨紅。
    """
    print("t_drift_m1_history_filters")
    m = _load_lumos_inproc()
    root = _nh_repo()
    gone = ["gone_alpha", "gone_beta", "gone_gamma", "gone_delta", "gone_eps", "gone_zeta", "gone_eta", "gone_theta",
            "gone_iota", "gone_kappa", "gone_lambda", "gone_mu"]
    _nh_file(root, "src/a.py", "".join(f"def {n}():\n    pass\n" for n in gone))
    body = "\n".join([
        "# A", "", "## 寫檔版", "說明", "> 下面凡是講 --restore 的段落都是寫檔版的歷史紀錄", "呼叫 gone_alpha 做事", "",
        "## golden", "說明", "> golden 已凍結,別改它", "呼叫 gone_beta 做事", "",
        "## 還沒", "說明", "> 尚未撤除,下面照舊", "呼叫 gone_gamma 做事", "",
        "## 開頭撤除", "(本節已作廢)", "呼叫 gone_delta 做事", "",
        "## 句子", "現況:gone_eps 還在用(含 (內) 曾改過)", "gone_zeta 還在用。原本叫 x", "現況(原本叫 x。gone_eta 還在用)",
        "(說明 gone_theta 還在 (x", "Removed in v2: gone_iota", "呼叫 gone_kappa 算錢", "old style removed. gone_lambda is used now",
        "gone_mu 還在"])
    _m1_note(root, "Systems/A.md", body)
    base = _m1_commit(root, "base")
    _nh_file(root, "src/a.py", "z = 1\n")
    tip = _m1_commit(root, "del")
    res = _m1_check(root, base, tip)
    got = {n for f in res["handle"] + res["listed"] for n in f["names"]}
    check("①前置:判完、12 個名稱都是候選", res["state"] == "done" and res["candidates"] == 12, str(res))
    check("②> 下面…歷史紀錄 之後的行不列", "gone_alpha" not in got, str(got))
    check("③> golden 已凍結(沒有範圍宣告字)之後照列", "gone_beta" in got, str(got))
    check("④> 尚未撤除 不算撤除行", "gone_gamma" in got, str(got))
    check("④節開頭的撤除行(括號)整節不看", "gone_delta" not in got, str(got))
    check("⑤外層括號的「曾」跟名稱同一段 → 不列", "gone_eps" not in got, str(got))
    check("⑤句號切開 → 照列;括號裡也照句號切 → 照列", {"gone_zeta", "gone_eta"} <= got, str(got))
    check("⑤沒關上的 ( 在名稱後面 → 當括號外、照列", "gone_theta" in got, str(got))
    check("⑥ASCII 字眼大小寫敏感(Removed)→ 照列;英文句點不切(removed 同一句)→ 不列", "gone_iota" in got
          and "gone_lambda" not in got, str(got))
    check("⑦含「呼叫」的句子不因此被放過", "gone_kappa" in got and "gone_mu" in got, str(got))
    want = ("零命中", "已移除", "不存在", "查無", "已刪", "從未", "已退役", "移除", "無此", "原記", "舊名", "改名", "已改", "棄用",
            "不使用", "廢棄", "停用", "未使用", "dead", "removed", "deleted", "no longer", "renamed", "deprecated", "unused",
            "obsolete", "撤除", "撤掉", "拿掉", "原寫", "原本", "原先", "不再", "舊版", "舊的", "刪除", "刪掉", "取代", "搬到",
            "搬去", "改為", "改叫", "改成", "曾", "前身", "撤", "刪", "拔掉", "去掉", "不帶", "沒有", "當時叫", "擴成", "改名為")
    check("⑧字眼表逐字 54 個,不引用 NEG_LEXICONS", m._DRIFT_M1_HIST_WORDS == want and len(set(want)) == 54, "")
    bad = [w for w in want if not m._drift_m1_clause_hist(f"x {w} gone_q", len(f"x {w} "))]
    check("⑨54 個字眼逐項:跟名稱同一句就不列", not bad, str(bad))
    check("⑨「呼叫」「叫」不是字眼", not m._drift_m1_clause_hist("呼叫 gone_q", 3) and not m._drift_m1_clause_hist("叫 gone_q", 2),
          "")
    # 代碼審 r1 spec 對照席 F5:六個範圍宣告字各一節;②從那行到節尾含子節;①節開頭撤除行含子節
    r2 = _nh_repo()
    words = ["下面", "以下", "本節", "這一節", "整篇", "之後"]
    nm = [f"scope_{i}_x" for i in range(6)] + ["sub_two_x", "after_two_x", "sub_one_x", "after_one_x"]
    _nh_file(r2, "src/a.py", "".join(f"def {n}():\n    pass\n" for n in nm))
    parts = ["# A"]
    for i, w in enumerate(words):
        parts += [f"## 節{i}", "說明", f"> {w}都是歷史紀錄", f"呼叫 scope_{i}_x"]
    parts += ["## 二", "說明", "> 以下是歷史紀錄", "### 子節", "呼叫 sub_two_x", "## 三", "呼叫 after_two_x",
              "## 四", "(本節已作廢)", "### 子節", "呼叫 sub_one_x", "## 五", "呼叫 after_one_x"]
    _m1_note(r2, "Systems/A.md", "\n".join(parts))
    b2 = _m1_commit(r2, "base")
    _nh_file(r2, "src/a.py", "z = 1\n")
    t2 = _m1_commit(r2, "del")
    res2 = _m1_check(r2, b2, t2)
    got2 = {n for f in res2["handle"] + res2["listed"] for n in f["names"]}
    check("⑩前置:10 個名稱都是候選", res2["state"] == "done" and res2["candidates"] == 10, str(res2["candidates"]))
    check("⑩六個範圍宣告字都觸發②;②與①都含子節、到同層標題為止", got2 == {"after_two_x", "after_one_x"}, str(got2))


def t_drift_m1_layers_and_mode():
    """[S3] 家筆記(起點或終點 about_code 列了改到的檔)或摘要 → 要處理,其他只列出;rc_m1 只看 old_sentence,
    整支回 max(既有那段, rc_m1);兩個開關各自解析。

    翻紅釘:rc_m1 看 gate → ②④紅;回傳改成只看 rc_core → ③紅;摘要行不進要處理 → ①紅;old_sentence 在 gate 壞值時一起退回 → ⑥紅。
    """
    print("t_drift_m1_layers_and_mode")
    import json as _j
    m = _load_lumos_inproc()
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    vault = root / _DR_VAULT
    _nh_file(root, "src/pay.py", "def refund_amount_x():\n    pass\n\ndef second_name_y():\n    pass\n")
    _nh_node(root, "Pay", about=["src/pay.py"], summary="FLOW:a", body="呼叫 refund_amount_x 與 second_name_y。")
    _m1_note(root, "Systems/Other.md", "# O\n也呼叫 refund_amount_x。", summary="KEY:用 refund_amount_x")
    (vault / "Verification" / "G.md").write_text(_dr_guard_text("pending"), encoding="utf-8")
    base = _m1_commit(root, "base")
    g = vault / "Verification" / "G.md"
    g.write_text(g.read_text(encoding="utf-8").replace("status: pending", "status: pass").replace("status/pending", "status/pass"),
                 encoding="utf-8")
    _nh_file(root, "src/pay.py", "def second_name_y():\n    pass\n")
    x = _m1_commit(root, "flip + remove")
    res = _m1_check(root, base, x)
    lay = {(f["path"], f["layer"]) for f in res["handle"] + res["listed"]}
    check("①家筆記 → 要處理;別篇正文 → 只列出;別篇摘要 → 要處理", ("Systems/Pay.md", "handle") in lay
          and ("Systems/Other.md", "list") in lay and ("Systems/Other.md", "handle") in lay, str(lay))

    def cfg(gate, osm):
        dc = {"gate": gate}
        if osm is not None:
            dc["old_sentence"] = osm
        (root / ".lumos" / "config.json").write_text(_j.dumps({"drift_check": dc}), encoding="utf-8")
        _m1_commit(root, f"cfg {gate} {osm}")
        return _m1_run(root, f"{base}..HEAD")
    rc, out = cfg("block", "warn")
    check("②前置:c1 要處理、m1 要處理都在(gate=block、old_sentence=warn)", "[c1 " in out and "[m1 " in out, out[-1500:])
    check("②gate=block、old_sentence=warn → 1(來自 c1),m1 只提醒", rc == 1 and "提醒:舊句檢查" in out, out[-800:])
    rc, out = cfg("off", "warn")
    check("③gate=off、old_sentence=warn → 0,m1 照跑", rc == 0 and "舊句檢查" in out and "[c1 " not in out, out[-800:])
    rc, out = cfg("off", "block")
    check("④gate=off、old_sentence=block → 1(來自 m1)", rc == 1 and "擋下:舊句檢查" in out, out[-800:])
    rc, out = cfg("block", "off")
    check("⑤gate=block、old_sentence=off → 1 而且 m1 沒跑", rc == 1 and "舊句檢查" not in out and "[c1 " in out, out[-800:])
    (root / ".lumos" / "config.json").write_text(_j.dumps({"drift_check": {"gate": "block", "old_sentence": "block"}}),
                                                 encoding="utf-8")
    y0 = _m1_commit(root, "cfg both block")
    _nh_file(root, "src/pay.py", "z = 1\n")
    _m1_commit(root, "remove second")
    rc, out = _m1_run(root, f"{y0}..HEAD")
    check("⑥c1 到 c5 乾淨、m1 要處理 1 筆、old_sentence=block → 1", rc == 1 and "[c1 " not in out
          and "擋下:舊句檢查" in out and "second_name_y" in out, out[-800:])
    got = [m._drift_config(t) for t in (b'{"drift_check": {"old_sentence": "block"}}',
                                        b'{"drift_check": {"gate": "blcok", "old_sentence": "block"}}',
                                        b'{"drift_check": {"old_sentence": "on"}}', None, b"{bad")]
    check("⑦只寫 old_sentence=block → gate 照它的預設 block、old_sentence block", got[0][0] == "block" and got[0][3] == "block", str(got[0]))
    check("⑦gate 寫壞、old_sentence=block → gate 照預設加提醒,old_sentence 照樣 block", got[1][0] == "block"
          and any("blcok" in w for w in got[1][1]) and got[1][3] == "block", str(got[1]))
    check("⑦old_sentence 寫壞值 → 照總開關(這裡沒寫 gate 是 block)並提醒", got[2][3] == "block"
          and any("drift_check.old_sentence 只能是 block/warn/off,你寫的是 'on',照總開關 block" == w for w in got[2][1]), str(got[2]))
    check("⑦沒設定檔、設定檔壞掉 → block(預設照總開關/照預設)", got[3][3] == "block" and got[4][3] == "block", str(got[3:]))
    check("⑦設定檔壞掉:gate 與 old_sentence 都照預設 block,兩句各講各的", got[4][0] == "block"
          and any("讀不成 JSON" in w for w in got[4][1])
          and any("舊句檢查(drift_check.old_sentence)照預設 block" in w for w in got[4][1]),
          str(got[4]))
    # 代碼審 r1 spec 對照席 F1:同一個提交刪名稱、也把家筆記 about_code 裡那支檔拿掉 → 起點樹還列著,仍是家
    r3 = _nh_repo()
    _nh_file(r3, "src/two.py", "def gone_two_x():\n    pass\n")
    _m1_note(r3, "Systems/Two.md", "# T\n呼叫 gone_two_x。", about=["src/two.py"])
    b3 = _m1_commit(r3, "b")
    _nh_file(r3, "src/two.py", "z = 1\n")
    _m1_note(r3, "Systems/Two.md", "# T\n呼叫 gone_two_x。")
    t3 = _m1_commit(r3, "t")
    res3 = _m1_check(r3, b3, t3)
    check("⑧前置:終點樹的 Two 已經沒列 src/two.py", "src/two.py" not in (r3 / _M1_VAULT / "Systems" / "Two.md").read_text(encoding="utf-8"),
          "")
    check("⑧只在起點樹當家也算家 → 要處理", [(f["path"], f["layer"]) for f in res3["handle"] + res3["listed"]]
          == [("Systems/Two.md", "handle")], str(res3["handle"] + res3["listed"]))


def t_drift_m1_ack_binds_name():
    """[S4] drift ack --kind m1 --name=… 記名稱清單;同路徑同原文所有 m1 表態的名稱聯集涵蓋一筆發現的名稱集合才算已表態;
    沒 --name、空白、別種類帶 --name 回 2;照貼提示(名稱 --restore)換掉佔位字 rc 0,原樣帶佔位字 rc 2。

    翻紅釘:只看最新一筆表態(照 c2/c3)→ ③紅;不寫 names → ②③紅;提示寫成 --name --restore → ⑦紅。
    """
    print("t_drift_m1_ack_binds_name")
    import json as _j, shlex
    m = _load_lumos_inproc()
    root = _nh_repo(cfg={"drift_check": {"old_sentence": "block"}})
    vault = root / _M1_VAULT
    _nh_file(root, "src/x.py", "import argparse\np = argparse.ArgumentParser()\np.add_argument('--restore')\n"
             "def alpha_name_a():\n    pass\n\ndef beta_name_b():\n    pass\n\ndef gamma_name_c():\n    pass\n")
    _m1_note(root, "Systems/N.md", "# N\n呼叫 alpha_name_a 與 beta_name_b 與 gamma_name_c。\n用 --restore 還原。", about=["src/x.py"])
    b0 = _m1_commit(root, "b0")
    lno = _m1_lno(root, "Systems/N.md", "alpha_name_a")
    _nh_file(root, "src/x.py", "def gamma_name_c():\n    pass\n\nimport argparse\np = argparse.ArgumentParser()\np.add_argument('--restore')\n")
    _m1_commit(root, "b1")
    rc, out = _m1_run(root, f"{b0}..HEAD")
    check("①前置:那一行列在要處理,名稱 {alpha, beta}", rc == 1 and f"Systems/N.md:{lno}" in out and "alpha_name_a" in out, out[-800:])
    for n in ("alpha_name_a", "beta_name_b"):
        r = run(vault, "drift", "ack", "Systems/N", str(lno), "--kind", "m1", f"--name={n}", "--reason", "歷史說法照留給讀者")
    acks = [_j.loads(ln) for ln in (root / "governance" / "drift-acks.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    check("②表態記路徑、原文、種類與名稱清單", r.returncode == 0 and [a.get("names") for a in acks] == [["alpha_name_a"], ["beta_name_b"]]
          and acks[0]["kind"] == "m1" and acks[0]["path"] == f"{_M1_VAULT}/Systems/N.md", str(acks))
    _m1_commit(root, "acks")
    rc, out = _m1_run(root, f"{b0}..HEAD")
    check("③分兩次表態 A、B → {A,B} 已表態,不再列", rc == 0 and f"Systems/N.md:{lno}" not in out, out[-800:])
    _nh_file(root, "src/x.py", "import argparse\np = argparse.ArgumentParser()\np.add_argument('--restore')\n")
    _m1_commit(root, "remove c")
    rc, out = _m1_run(root, f"{b0}..HEAD")
    check("④新名稱 C 觸發同一行 → {A,B,C} 不是子集,照列", rc == 1 and f"Systems/N.md:{lno}" in out and "gamma_name_c" in out,
          out[-800:])
    f = _m1_f("Systems/N.md", lno, ["alpha_name_a"], text="呼叫 alpha_name_a 與 beta_name_b 與 gamma_name_c。")
    old = [{"path": f"{_M1_VAULT}/Systems/N.md", "text": f["text"], "kind": "m1", "reason": "舊的"},
           {"path": f"{_M1_VAULT}/Systems/N.md", "text": f["text"], "kind": "m1", "reason": "空", "names": []}]
    left, _done = m._drift_split_acked([f], old, _M1_VAULT)
    check("⑤沒有 names 欄或空清單的 m1 表態不涵蓋任何名稱", left == [f], str(left))
    for label, extra in (("不帶 --name", []), ("--name= 空白", ["--name=   "]), ("--name 超過 200 字", ["--name=" + "a" * 201])):
        r = run(vault, "drift", "ack", "Systems/N", str(lno), "--kind", "m1", *extra, "--reason", "歷史說法照留給讀者")
        check(f"⑥{label} → rc 2", r.returncode == 2, r.stdout + r.stderr)
    r = run(vault, "drift", "ack", "Systems/N", str(lno), "--kind", "c1", "--name=x_y", "--reason", "歷史說法照留給讀者")
    check("⑥別的種類帶 --name → rc 2", r.returncode == 2 and "--name" in r.stderr, r.stdout + r.stderr)
    _nh_file(root, "src/x.py", "x = 1\n")
    _m1_commit(root, "remove flag")
    rc, out = _m1_run(root, f"{b0}..HEAD")
    hint = next((ln.split("確定照留就 ", 1)[1] for ln in out.splitlines() if "--name=--restore" in ln), None)
    check("⑦前置:提示印 --name=--restore(等號寫法)", hint is not None and "--kind m1" in hint, out[-1200:])
    if hint:
        args = shlex.split(hint)
        r = run(vault, *args[1:])
        check("⑦原樣照貼(帶佔位字)→ 被佔位字檢查擋成 rc 2", r.returncode == 2 and "佔位字" in r.stderr, r.stdout + r.stderr)
        r = run(vault, *shlex.split(hint.replace("<為什麼照留>", "這句在講舊旗標的由來,照留"))[1:])
        check("⑦換成實際理由後照貼 → rc 0", r.returncode == 0, r.stdout + r.stderr)
    # 代碼審 r1 spec 對照席 F3:只列出層也走表態;表態檔的名稱排序去重
    _m1_note(root, "Systems/Other.md", "# O\n也呼叫 beta_name_b 與 alpha_name_a。")
    _m1_commit(root, "other")
    rc, out = _m1_run(root, f"{b0}..HEAD")
    olno = _m1_lno(root, "Systems/Other.md", "beta_name_b")
    check("⑧前置:Other 那行在只列出層", f"Systems/Other.md:{olno}" in out and "只列出(舊句檢查" in out, out[-800:])
    r = run(vault, "drift", "ack", "Systems/Other", str(olno), "--kind", "m1", "--name=beta_name_b", "--name=alpha_name_a",
            "--name=beta_name_b", "--reason", "這篇是對照說明,照留")
    last = _j.loads((root / "governance" / "drift-acks.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    check("⑧表態檔的名稱排序去重", r.returncode == 0 and last.get("names") == ["alpha_name_a", "beta_name_b"], str(last))
    _m1_commit(root, "ack other")
    rc, out = _m1_run(root, f"{b0}..HEAD")
    check("⑧只列出層的已表態也不再列", f"Systems/Other.md:{olno}" not in out, out[-800:])


def _m1_cache_repo(n=30, extra=None):
    """定義快取測試的專案:沒有沒副檔名的檔;src/m<k>.py 各定義兩個名稱,筆記提到其中一個。"""
    root = _nh_repo()
    for k in range(n):
        _nh_file(root, f"src/m{k}.py", f"def fn_{k}_x():\n    pass\n\nname_{k}_x = 1\n")
    for rel, txt in (extra or {}).items():
        _nh_file(root, rel, txt)
    _m1_note(root, "Systems/A.md", "# A\n" + "\n".join(f"用 fn_{k}_x" for k in range(n)))
    return root, _m1_commit(root, "base")


def _m1_cache_invalidation(m, root, base, c3, c30, h3):
    """t_drift_m1_defs_cache 的 ⑦ 到 ⑪:剖不動不寫、時間到之前剖好的留著、不可信與壞掉的快取、保鮮期清舊檔。"""
    import os as _o, time as _t
    _nh_file(root, "src/bad.py", "def ok_one_x():\n    pass\n")
    c_ok = _m1_commit(root, "bad ok")
    _nh_file(root, "src/bad.py", "def (\n")
    c_bad = _m1_commit(root, "bad broken")
    hb = Path(tempfile.mkdtemp())
    r = _m1_check(root, c_ok, c_bad, home=hb)
    d = hb / ".cache" / "lumos" / "drift-defs"
    bad_oid = _nh_git(root, "rev-parse", f"{c_bad}:src/bad.py").stdout.strip()
    ok_oid = _nh_git(root, "rev-parse", f"{c_ok}:src/bad.py").stdout.strip()
    with _M1Home(hb):
        check("⑦前置:剖不動那支記在 unparsable", r["unparsable"] == ["src/bad.py"], str(r))
        check("⑦剖不動的不寫快取,剖得動的那一版有寫", not m._drift_m1_cache_path(d, bad_oid).exists()
              and m._drift_m1_cache_path(d, ok_oid).exists(), str(sorted(x.name for x in d.iterdir())))
    ht = Path(tempfile.mkdtemp())
    orig_names = m._drift_py_names
    n_parse = [0]

    def counting(txt, m1=False):
        n_parse[0] += 1
        return orig_names(txt, m1)
    m._drift_py_names = counting
    try:
        r = _m1_check(root, base, c30, home=ht, now=lambda: 0 if n_parse[0] < 8 else 10 ** 9, deadline=100)
    finally:
        m._drift_py_names = orig_names
    dt = ht / ".cache" / "lumos" / "drift-defs"
    check("⑧時間到(假時鐘,剖到第 8 支)→ state timeout,之前剖好的已寫進快取", r["state"] == "timeout"
          and len(list(dt.glob("*.json"))) >= 7, f"{r['state']} {len(list(dt.glob('*.json')))}")
    d3 = h3 / ".cache" / "lumos" / "drift-defs"
    _o.chmod(d3, 0o777)
    try:
        r = _m1_check(root, base, c3, home=h3)
    finally:
        _o.chmod(d3, 0o700)
    check("⑨快取目錄不可信 → cache_hits 是 null,照常判完", r["state"] == "done" and r["cache_hits"] is None and r["parsed"] > 0, str(r))
    oid0 = _nh_git(root, "rev-parse", f"{base}:src/m0.py").stdout.strip()
    with _M1Home(h3):
        p0 = m._drift_m1_cache_path(d3, oid0)
    check("⑩前置:m0 起點版有快取檔", p0.is_file(), str(p0))
    _o.chmod(p0, 0o666)
    r = _m1_check(root, base, c3, home=h3)
    check("⑩快取檔 group/other 可寫 → 當沒命中、重剖", r["parsed"] >= 1 and r["state"] == "done", str(r))
    p0.write_text("{壞掉", encoding="utf-8")
    r = _m1_check(root, base, c3, home=h3)
    check("⑩快取檔壞掉 → 當沒命中、照剖", r["parsed"] >= 1 and r["state"] == "done", str(r))
    old = d3 / "old.json"
    old.write_text("{}", encoding="utf-8")
    past = _t.time() - m._DRIFT_M1_DEFS_TTL - 3600
    _o.utime(old, (past, past))
    _m1_check(root, base, c3, home=h3)
    check("⑪超過保鮮期的檔開跑前刪掉", not old.exists(), "")
    old.write_text("{}", encoding="utf-8")
    _o.utime(old, (past, past))
    _o.chmod(d3, 0o777)
    try:
        _m1_check(root, base, c3, home=h3)
    finally:
        _o.chmod(d3, 0o700)
    check("⑪目錄不可信時一支都不刪", old.exists(), "")


def _m1_cache_concurrency_and_pin(m):
    """t_drift_m1_defs_cache 的 ⑫⑬:兩個執行緒同寫同鍵;抽法輸出雜湊釘住。"""
    import hashlib, json as _j, threading
    hc = Path(tempfile.mkdtemp())
    oks = []
    with _M1Home(hc):
        dc = m._drift_m1_cache_dir()
        pc = m._drift_m1_cache_path(dc, "c" * 40)
        payload = {k: [f"n{i}" for i in range(300)] for k in "fcagt"}

        def writer():
            for _i in range(150):
                oks.append(m._home_cache_write("drift-defs", pc, payload))
        ths = [threading.Thread(target=writer) for _ in range(2)]
        for th in ths:
            th.start()
        for th in ths:
            th.join()
        back = _j.loads(pc.read_text(encoding="utf-8"))
    check("⑫兩個執行緒同寫同鍵:每次都寫成、讀回的是完整 JSON、沒有殘留暫存檔", all(oks) and len(oks) == 300 and back == payload
          and not list(dc.glob("*.tmp")), f"{sum(1 for x in oks if not x)} {list(dc.glob('*.tmp'))[:3]}")
    fixed = ("A_ONE, B_TWO = 1, 2\ntry:\n    MAX_RETRY = 3\nexcept ValueError:\n    MAX_RETRY = 4\n"
             "first_x, *rest_y = f()\nclass K:\n    field_x: int\n    def meth_x(self):\n        local_q = 1\n"
             "import argparse\np = argparse.ArgumentParser()\np.add_argument('--foo', dest='x')\nadd_argument('--bar')\n")
    got = m._drift_py_names(fixed, m1=True)
    digest = hashlib.sha256(_j.dumps([sorted(s) for s in got]).encode()).hexdigest()[:16]
    check("⑬抽法輸出雜湊釘住——這個雜湊變了就把 _DRIFT_M1_DEFS_SCHEMA 加一", digest == "ef2e1f3e18464d23", digest)


def t_drift_m1_defs_cache():
    """[S5] 定義快取 ~/.cache/lumos/drift-defs/:同一個 blob 第二次不重剖也不讀內容;schema、Python 版本換了不命中;
    剖不動的不寫;時間到之前剖好的留著;不可信的目錄、檔、壞檔當沒有快取;超過保鮮期的開跑前刪;git 呼叫次數不隨檔數長;
    兩個執行緒同寫同鍵不壞、不留暫存檔;抽法輸出雜湊釘住。

    翻紅釘:不查快取 → ④紅;鍵不帶 schema → ⑤紅;剖不動也寫 → ⑦紅;逐檔讀內容 → ②紅;
    _home_cache_write 的 mkstemp 換成固定檔名 → ⑫紅;抽法改了 → ⑬紅(同時把 _DRIFT_M1_DEFS_SCHEMA 加一)。
    """
    print("t_drift_m1_defs_cache")
    import subprocess as _sp
    m = _load_lumos_inproc()
    root, base = _m1_cache_repo(40)      # 另 10 支兩個範圍都沒改:兩次都要讀終點語料
    for k in range(3):
        _nh_file(root, f"src/m{k}.py", f"name_{k}_x = 1\n")
    c3 = _m1_commit(root, "3 files")
    for k in range(3, 30):
        _nh_file(root, f"src/m{k}.py", f"name_{k}_x = 1\n")
    c30 = _m1_commit(root, "30 files")
    orig_run, orig_cat = _sp.run, m._drift_m1_cat
    calls = {"git": 0, "cat": 0}

    def cnt_run(*a, **k):
        calls["git"] += 1
        return orig_run(*a, **k)

    def cnt_cat(*a, **k):
        calls["cat"] += 1
        return orig_cat(*a, **k)

    def measured(b, t, home):
        calls.update(git=0, cat=0)
        _sp.run, m._drift_m1_cat = cnt_run, cnt_cat
        try:
            return _m1_check(root, b, t, home=home), dict(calls)
        finally:
            _sp.run, m._drift_m1_cat = orig_run, orig_cat
    h3, h30 = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
    r3, n3 = measured(base, c3, h3)
    r30, n30 = measured(base, c30, h30)
    check("①前置:兩次都從冷快取、判完、有剖檔", r3["state"] == r30["state"] == "done" and r3["parsed"] > 0 and r30["parsed"] > 0
          and r3["cache_hits"] == 0 and r30["cache_hits"] == 0, f"{r3} {r30}")
    check("②改到 3 支與 30 支 .py:git 呼叫次數一樣", n3["git"] == n30["git"], f"{n3} {n30}")
    check("③程式檔批次讀最多 2 次", n3["cat"] <= 2 and n30["cat"] <= 2, f"{n3} {n30}")
    r3b, n3b = measured(base, c3, h3)
    check("④同一個範圍第二次跑:不重剖、全命中、程式檔批次讀 0 次", r3b["parsed"] == 0 and r3b["cache_hits"] > 0
          and n3b["cat"] == 0 and _m1_hits(r3b) == _m1_hits(r3), f"{r3b} {n3b}")
    orig_schema = m._DRIFT_M1_DEFS_SCHEMA
    m._DRIFT_M1_DEFS_SCHEMA = orig_schema + 1
    try:
        r = _m1_check(root, base, c3, home=h3)
    finally:
        m._DRIFT_M1_DEFS_SCHEMA = orig_schema
    check("⑤schema 常數改了 → 不命中、重剖", r["parsed"] > 0 and r["cache_hits"] == 0, str(r))
    orig_ver = m._drift_m1_pyver
    m._drift_m1_pyver = lambda: (3, 99)
    try:
        r = _m1_check(root, base, c3, home=h3)
    finally:
        m._drift_m1_pyver = orig_ver
    check("⑥Python 主次版本不同 → 不命中", r["parsed"] > 0 and r["cache_hits"] == 0, str(r))
    _m1_cache_invalidation(m, root, base, c3, c30, h3)
    _m1_cache_concurrency_and_pin(m)


def t_drift_m1_events_and_budget():
    """[S6] 範圍裡有改到的程式檔(或列不出)而 old_sentence 不是 off → 一定印一行結論、記一筆帳,欄位攤平在事件最外層;
    純文件推送不印不記;時間到、git 失敗、形狀過不了、rows 上限與 4 KB、帳寫不進去的留痕、空樹起點。

    翻紅釘:時間到落成 done/沒有候選 → ②紅;批次讀回 None 一律 git-failed → ③紅;rows 不設上限 → ⑤紅;
    量長度不含 _gate_event 補的欄位 → ⑥紅;帳寫不進去不留痕 → ⑦紅;空樹起點照判 → ⑧紅。
    """
    print("t_drift_m1_events_and_budget")
    import json as _j
    m = _load_lumos_inproc()
    root = _nh_repo(cfg={"drift_check": {"old_sentence": "block"}})
    _nh_file(root, "src/a.py", "def old_name_x():\n    pass\n\ndef resolve():\n    pass\n")
    _nh_file(root, "src/b.py", "def keep_b_x():\n    pass\n")
    _nh_file(root, "src/c.py", "def keep_c_x():\n    pass\n")
    _m1_note(root, "Systems/A.md", "# A\n呼叫 old_name_x。", about=["src/a.py"])
    base = _m1_commit(root, "base")
    _nh_file(root, "src/a.py", "def resolve():\n    pass\n")
    tip = _m1_commit(root, "del")
    rc, out = _m1_run(root, f"{base}..{tip}")
    ev = _m1_events(root)
    check("①前置:block、要處理 1 筆 → rc 1、記一筆", rc == 1 and len(ev) == 1, out[-600:])
    e = ev[-1] if ev else {}
    want = {"gate": "drift-check", "kind": "blocked", "hard": True, "head_sha": tip, "check": "old-sentence", "state": "done",
            "base_sha": base, "code_files": 1, "candidates": 1, "handle": 1, "listed": 0, "unparsable": 0, "text_defs": 0,
            "too_long": 0, "rows_truncated": False, "nodes": ["Systems/A"]}
    check("①欄位在事件最外層、值對", all(e.get(k) == v for k, v in want.items()) and "extra" not in e
          and isinstance(e.get("parsed"), int) and isinstance(e.get("cache_hits"), int)
          and e.get("rows") == [{"path": "Systems/A.md", "line": _m1_lno(root, "Systems/A.md", "old_name_x"), "layer": "handle",
                                 "names": ["old_name_x"], "text": "呼叫 old_name_x。"}], str(e))
    _nh_file(root, "src/a.py", "x = 1\n")
    tip2 = _m1_commit(root, "del resolve")
    rc, out = _m1_run(root, f"{tip}..{tip2}")
    e = _m1_events(root)[-1]
    check("④只刪了全小寫的 resolve(過不了形狀)→ done、candidates 0、passed、有帳", rc == 0 and e["state"] == "done"
          and e["candidates"] == 0 and e["kind"] == "passed" and e["head_sha"] == tip2, str(e))
    _m1_note(root, "Systems/Doc.md", "# D\n純文件")
    tip3 = _m1_commit(root, "docs only")
    n0 = len(_m1_events(root))
    rc, out = _m1_run(root, f"{tip2}..{tip3}")
    check("④純文件推送:不印不記", rc == 0 and "舊句檢查" not in out and len(_m1_events(root)) == n0, out[-400:])
    # ②時間到(冷快取剖終點語料到一半;候選還沒算出來)
    orig_names = m._drift_py_names
    n_parse = [0]

    def counting(txt, m1=False):
        n_parse[0] += 1
        return orig_names(txt, m1)
    m._drift_py_names = counting
    try:
        res = _m1_check(root, base, tip, now=lambda: 0 if n_parse[0] < 3 else 10 ** 9, deadline=100)
    finally:
        m._drift_py_names = orig_names
    check("②前置:冷快取剖到第 3 支時間到", res["state"] == "timeout" and res["candidates"] is None, str(res))
    rc, out = _m1_report(res, "block", root=root, base=base, tip=tip)
    e = _m1_events(root)[-1]
    check("②時間到 → block 回 1、帳 state timeout、candidates/handle/listed 是 null、沒有 rows", rc == 1 and e["state"] == "timeout"
          and e["candidates"] is None and e["handle"] is None and e["listed"] is None and "rows" not in e
          and e["kind"] == "blocked", str(e))
    flag = [0]
    orig_cat = m._drift_m1_cat
    m._drift_m1_cat = lambda *a, **k: (flag.__setitem__(0, 1), None)[1]
    try:
        r_over = _m1_check(root, base, tip, now=lambda: 10 ** 9 if flag[0] else 0, deadline=100)
        flag[0] = -1
        r_git = _m1_check(root, base, tip, now=lambda: 0, deadline=100)
    finally:
        m._drift_m1_cat = orig_cat
    check("③批次讀回 None 而已過截止時間 → timeout;還沒過 → git-failed", r_over["state"] == "timeout"
          and r_git["state"] == "git-failed", f"{r_over['state']} {r_git['state']}")
    # ⑤rows 上限
    many_h = [_m1_f(f"Systems/H{i}.md", 3, ["old_name_x"]) for i in range(12)]
    many_l = [_m1_f(f"Systems/L{i}.md", 3, ["old_name_x"], layer="list") for i in range(5)]
    m._drift_m1_ledger(root, "warn", base, tip, _m1_res(handle=many_h, listed=many_l), (many_h, many_l), "note")
    e = _m1_events(root)[-1]
    check("⑤要處理 12、只列出 5 → rows 各記 10、3", sum(1 for x in e["rows"] if x["layer"] == "handle") == 10
          and sum(1 for x in e["rows"] if x["layer"] == "list") == 3 and e["kind"] == "warned", str(e)[:400])
    # ⑥4 KB:長路徑讓 rows 撐過 4096 → 先丟 rows;nodes 多又長 → 丟光 rows 再截 nodes 到 20
    lp = "Systems/" + "長名" * 10
    lt = "呼叫 old_name_x " + "很長的句子" * 30
    big_h = [_m1_f(f"{lp}{i}.md", 3, ["old_name_x"], text=lt) for i in range(10)]
    big_l = [_m1_f(f"{lp}L{i}.md", 3, ["old_name_x"], layer="list", text=lt) for i in range(3)]
    ev0 = m._gate_event_build(root, "drift-check", "warned", "n", head_sha=tip, nodes=[f["path"][:-3] for f in big_h],
                              extra={"rows": m._drift_m1_rows(big_h, 10) + m._drift_m1_rows(big_l, 3)})
    check("⑥前置:不截的話一行超過 4096 位元組", len((_j.dumps(ev0, ensure_ascii=False) + "\n").encode()) > 4096, "")
    m._drift_m1_ledger(root, "warn", base, tip, _m1_res(handle=big_h, listed=big_l), (big_h, big_l), "note")
    last = (root / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines()[-1]
    e = _j.loads(last)
    check("⑥先從只列出丟 rows,整行壓在 4096 內、記 rows_truncated", len((last + "\n").encode()) <= 4096 and e["rows_truncated"]
          and not any(x["layer"] == "list" for x in e["rows"]) and len(e["nodes"]) == 10, f"{len(last)} {e.get('rows_truncated')}")
    huge = [_m1_f("Systems/" + "很長的筆記名稱" * 20 + f"{i}.md", 3, ["old_name_x"]) for i in range(50)]
    m._drift_m1_ledger(root, "warn", base, tip, _m1_res(handle=huge), (huge, []), "note")
    e = _m1_events(root)[-1]
    check("⑥rows 丟光還超過 → nodes 截到 20、rows_truncated true", e["rows"] == [] and len(e["nodes"]) == 20 and e["rows_truncated"],
          f"{len(e['nodes'])} {len(e['rows'])}")
    # ⑦帳寫不進去的留痕
    h = Path(tempfile.mkdtemp())
    orig_ge = m._gate_event
    m._gate_event = lambda *a, **k: False
    try:
        with _M1Home(h):
            import contextlib, io
            with contextlib.redirect_stderr(io.StringIO()):
                m._drift_m1_ledger(root, "warn", base, tip, _m1_res(), ([], []), "note")
    finally:
        m._gate_event = orig_ge
    miss = h / ".cache" / "lumos" / "drift-m1" / "ledger-miss.jsonl"
    rows = [_j.loads(ln) for ln in miss.read_text(encoding="utf-8").splitlines()] if miss.is_file() else []
    check("⑦_gate_event 回 False → ledger-miss.jsonl 多一行帶 repo、head_sha、state", len(rows) == 1
          and rows[0]["repo"] == str(Path(root).resolve()) and rows[0]["head_sha"] == tip and rows[0]["state"] == "done", str(rows))
    # ⑧空樹起點
    r_docs = _nh_repo()
    _m1_note(r_docs, "Systems/A.md", "# A")
    t_docs = _m1_commit(r_docs, "docs")
    rd = _m1_check(r_docs, None, t_docs)
    check("⑧空樹起點、終點沒有程式檔 → 不印不記", rd["state"] is None, str(rd))
    rn = _m1_check(root, None, tip)
    rc, out = _m1_report(rn, "block", root=root, base=None, tip=tip)
    e = _m1_events(root)[-1]
    check("⑧空樹起點、有程式檔 → no-base、印那一行、rc 0、帳 range-unavailable、base_sha 空字串、candidates null",
          rn["state"] == "no-base" and rc == 0 and "舊句檢查:這次沒有起點版可比,不判" in out
          and e["kind"] == "range-unavailable" and e["state"] == "no-base"
          and e["base_sha"] == "" and e["candidates"] is None, f"{rn} {e}")
    # 代碼審 r1 spec 對照席 F2:終點不是 HEAD(--diff A..B,B 後面還有提交)→ head_sha 是 B
    _nh_file(root, "src/b.py", "y = 2\n")
    xb = _m1_commit(root, "x")
    _nh_file(root, "src/c.py", "w = 3\n")
    head = _m1_commit(root, "after x")
    check("⑨前置:終點不是 HEAD", xb != head, "")
    _m1_run(root, f"{tip3}..{xb}")
    e = _m1_events(root)[-1]
    check("⑨帳的 head_sha 是被推送的終點,不是 HEAD", e["head_sha"] == xb and e["commit"] == xb[:7], str(e))


def t_drift_m1_hint_paste_safe():
    """[S7] m1 的改法:每個名稱寫成過了 _drift_sh 的 --name=<名稱>,去重鍵帶名稱集合,不截在 300 字,超過 4000 字改印
    「名稱太多,先改寫這一行」;名稱含分號、空白、$() 時照貼不會切參數或執行。

    翻紅釘:名稱不過 _drift_sh → ②紅;去重鍵不帶名稱 → ③紅;截在 300 字 → ④紅。
    """
    print("t_drift_m1_hint_paste_safe")
    import io, shlex, subprocess as _sp
    m = _load_lumos_inproc()
    work = Path(tempfile.mkdtemp(prefix="gctl-m1sh-"))
    names = ["src/x;y.py", "a b.py", "$(touch PWNED).py", "--restore"]
    h = m._drift_fix_hint("m1", "Systems/A.md", 7, names=names)[0]
    cmd = h.split("確定照留就 ", 1)[1].replace("<為什麼照留>", "理由")
    check("①提示帶改法說明與表態指令", h.startswith("改成歷史說法(例:「原本叫 <名稱>,已移除」)或刪掉這句;確定照留就 lumos drift ack"), h)
    r = _sp.run(["bash", "-c", 'lumos(){ printf "%s\\n" "$@"; }; ' + cmd], cwd=work, capture_output=True, text=True)
    args = r.stdout.split("\n")[:-1]
    check("②照貼進 shell:每個名稱一整段 --name=<名稱>、沒有切開也沒有執行", r.returncode == 0
          and [a for a in args if a.startswith("--name=")] == ["--name=" + n for n in names]
          and not (work / "PWNED").exists() and not (work / "PWNED).py").exists(), r.stdout + r.stderr)
    check("②shlex 切出來一樣", [a for a in shlex.split(cmd) if a.startswith("--name=")] == ["--name=" + n for n in names], cmd)
    rows = [_m1_f("Systems/A.md", 7, ["aa_x"]), _m1_f("Systems/A.md", 7, ["bb_x"]), _m1_f("Systems/A.md", 7, ["aa_x"])]
    buf = io.StringIO()
    m._drift_print_hints(rows, buf)
    check("③去重鍵帶名稱集合:同一行不同名稱兩條、相同的一條", buf.getvalue().count("--kind m1") == 2, buf.getvalue())
    long_names = [f"very_long_name_{i:02d}_" + "x" * 40 for i in range(12)]
    buf = io.StringIO()
    m._drift_print_hints([_m1_f("Systems/A.md", 7, long_names)], buf)
    check("④不截在 300 字", len(buf.getvalue()) > 700 and long_names[-1] in buf.getvalue() and "…" not in buf.getvalue(),
          buf.getvalue()[-200:])
    huge = [f"n_{i:03d}_" + "y" * 60 for i in range(80)]
    h2 = m._drift_fix_hint("m1", "Systems/A.md", 7, names=huge)[0]
    check("⑤超過 4000 字改印「名稱太多,先改寫這一行」", h2.startswith("名稱太多,先改寫這一行") and len(h2) < 200, h2[:200])


def t_drift_m1_extract_defs():
    """[S8] _drift_py_names(txt, m1=True) → 函式、類別、指派、旗標四個集合(指派與旗標照參考實作);m1=False 回傳跟改之前逐字相同。

    翻紅釘:拆包收巢狀 → ②紅;try 的 except/finally 不遞迴 → ③紅;收函式裡的區域指派 → ⑤紅;收 except* → ⑥紅。
    """
    print("t_drift_m1_extract_defs")
    m = _load_lumos_inproc()
    src = "\n".join([
        "A_ONE, B_TWO = 1, 2", "C_X, (D_NEST, E_NEST) = 1, (2, 3)", "first_x, *rest_y = f()",
        "if cond:", "    IF_BODY = 1", "else:", "    IF_ELSE = 2",
        "try:", "    MAX_RETRY = 3", "except ValueError:", "    EXC_VAL = 4", "else:", "    TRY_ELSE = 5", "finally:", "    FIN_VAL = 6",
        "try:", "    pass", "except* OSError:", "    STAR_VAL = 7",
        "type AliasT = int", "AUG_X = 0", "AUG_X += 1", "ann_no_value: int", "ann_val: int = 3",
        "class Outer:", "    field_x: int", "    cls_val = 1", "    class Inner:", "        inner_val = 2",
        "    def meth_x(self):", "        local_q = 1", "        return local_q",
        "async def co_fn():", "    pass",
        "def top_fn():", "    in_fn = 1", "    def nested_fn():", "        pass",
        "import argparse", "p = argparse.ArgumentParser()", "p.add_argument('--foo', dest='x')", "p.add_argument('-s', '--long-s')",
        "add_argument('--bare')", "p.add_argument(NAME)", "p.add_argument('pos')", "other('--nope')", ""])
    got = m._drift_py_names(src, m1=True)
    check("①回四個集合", isinstance(got, tuple) and len(got) == 4, str(got)[:200])
    if not (isinstance(got, tuple) and len(got) == 4):
        return
    f, c, a, g = got
    check("①函式、類別任何層(含 async、方法、巢狀)", {"co_fn", "top_fn", "nested_fn", "meth_x"} <= f and {"Outer", "Inner"} == c, str((f, c)))
    check("②拆包只收一層、只收直接是名稱的元素", {"A_ONE", "B_TWO", "C_X", "first_x"} <= a
          and not {"D_NEST", "E_NEST", "rest_y"} & a, str(a))
    check("③模組層 if/try(含 else、except、finally)遞迴收", {"IF_BODY", "IF_ELSE", "MAX_RETRY", "EXC_VAL", "TRY_ELSE", "FIN_VAL"} <= a,
          str(a))
    check("④型別標註有沒有值都算;類別層與巢狀類別層收", {"ann_no_value", "ann_val", "field_x", "cls_val", "inner_val", "AUG_X"} <= a,
          str(a))
    check("⑤函式裡的區域指派不收", not {"local_q", "in_fn"} & a, str(a))
    check("⑥except*、type X = …、X += 1 不額外收", "STAR_VAL" not in a and "AliasT" not in a, str(a))
    check("⑦旗標:add_argument 位置參數裡以 -- 開頭的字串常數", g == {"--foo", "--long-s", "--bare"}, str(g))
    probe = "def a_fn():\n    pass\nclass B_cls:\n    pass\nMOD_X = 1\nann_y: int = 2\nann_z: int\nq, r = 1, 2\n"
    check("⑧m1=False 回傳跟改之前逐字相同(三個集合,指定只算模組層、帶型別的要有值、不拆包)",
          m._drift_py_names(probe) == ({"a_fn"}, {"B_cls"}, {"MOD_X", "ann_y"}) and m._drift_py_names("def (") is None,
          str(m._drift_py_names(probe)))


def t_drift_m1_paths_and_shape():
    """[S9] 被刪的程式檔(含 --no-renames 下的改名)舊路徑算消失,檔名只在終點樹任何位置都沒有同名檔才算;候選過形狀過濾。

    翻紅釘:檔名不查終點樹 → ②紅;改名配對(-M)→ ④紅;拿掉形狀過濾 → ⑤紅。
    """
    print("t_drift_m1_paths_and_shape")
    m = _load_lumos_inproc()
    root = _nh_repo()
    _nh_file(root, "pkg_a/util.py", "x = 1\n")
    _nh_file(root, "pkg_b/util.py", "y = 1\n")
    _nh_file(root, "tools/run_all.sh", "#!/bin/bash\necho hi\n")
    _nh_file(root, "tools/old_mover.py", "z = 1\n")
    _m1_note(root, "Systems/A.md", "# A\n跑 pkg_a/util.py\n跑 tools/run_all.sh")
    base = _m1_commit(root, "base")
    for p in ("pkg_a/util.py", "tools/run_all.sh"):
        (root / p).unlink()
    (root / "tools" / "old_mover.py").rename(root / "tools" / "new_mover.py")
    tip = _m1_commit(root, "del")
    res = _m1_check(root, base, tip)
    gone = set(res["gone"])
    check("①前置:判完、改到 4 支程式檔(改名拆成一刪一加)", res["state"] == "done" and res["code_files"] == 4, str(res))
    check("②刪 pkg_a/util.py、終點還有 pkg_b/util.py → 路徑算、檔名不算", "pkg_a/util.py" in gone and "util.py" not in gone, str(gone))
    check("③刪 tools/run_all.sh、沒有別的同名檔 → 兩個都算", {"tools/run_all.sh", "run_all.sh"} <= gone, str(gone))
    check("④改名在 --no-renames 下也算刪", {"tools/old_mover.py", "old_mover.py"} <= gone, str(gone))
    ok = ["Result", "getUser", "old_name", "--restore", "a/b"]
    no = ["main", "FOO", "lumos", "pre-push", "resolve"]
    check("⑤形狀過濾(照參考實作 _shape_ok)", all(m._drift_m1_shape_ok(x) for x in ok) and not any(m._drift_m1_shape_ok(x) for x in no),
          str([(x, m._drift_m1_shape_ok(x)) for x in ok + no]))


def t_drift_m1_whole_word():
    """[S10] 整字比對照參考實作 _mk_rx(ASCII 識別字邊界,中文緊貼算提到);名稱先篩不改結果;每一行都看時間(代碼審 r1 起;原本每 200 行)。

    翻紅釘:邊界改成 \\b(含中文)→ ①「改了foo_bar函式」紅;先篩切詞含中文 → ③紅;逐篇才看時間 → ④紅。
    """
    print("t_drift_m1_whole_word")
    m = _load_lumos_inproc()
    rx = m._drift_m1_name_rx(["foo_bar", "--restore", "tools/匯出報表.py", "計算_總額", "get_user", "foo.py", "--dry-run",
                              "run_all", "run_all.sh"])
    def f(s):
        return [x.group(0) for x in rx.finditer(s)]
    check("①中文緊貼算提到", f("改了foo_bar函式") == ["foo_bar"] and f("加了--restore旗標") == ["--restore"]
          and f("見tools/匯出報表.py") == ["tools/匯出報表.py"] and f("呼叫 計算_總額 算錢") == ["計算_總額"], "")
    check("②整字:get_user_id 不算 get_user、other/foo.py 不算 foo.py、--dry-run-x 不算 --dry-run", f("get_user_id") == []
          and f("other/foo.py") == [] and f("--dry-run-x") == [], "")
    check("②同一個位置 run_all 先吃掉 run_all.sh", f("執行 run_all.sh") == ["run_all"], str(f("執行 run_all.sh")))
    root = _nh_repo()
    names = [f"cand_{i:03d}_x" for i in range(250)]
    _nh_file(root, "src/a.py", "".join(f"def {n}():\n    pass\n" for n in names) + "def 計算_總額():\n    pass\n")
    _nh_file(root, "tools/匯出報表.py", "x = 1\n")
    _m1_note(root, "Systems/A.md", "# A\n改了cand_001_x函式\n呼叫 計算_總額 算錢\n見 tools/匯出報表.py\n" + "\n".join(
        f"第 {i} 行 cand_{i:03d}_xyz 不算" for i in range(5)))
    base = _m1_commit(root, "base")
    _nh_file(root, "src/a.py", "z = 1\n")
    (root / "tools" / "匯出報表.py").unlink()
    tip = _m1_commit(root, "del")
    orig = m._DRIFT_M1_PREFILTER_MIN
    try:
        m._DRIFT_M1_PREFILTER_MIN = 0
        r0 = _m1_check(root, base, tip)
        m._DRIFT_M1_PREFILTER_MIN = 10 ** 9
        r1 = _m1_check(root, base, tip)
    finally:
        m._DRIFT_M1_PREFILTER_MIN = orig
    got = {n for f_ in r0["handle"] + r0["listed"] for n in f_["names"]}
    check("③前置:候選超過 200 個、中文函式名與中文路徑都列", r0["candidates"] > 200 and {"cand_001_x", "計算_總額", "tools/匯出報表.py"} <= got,
          str(got))
    check("③先篩開與不開,輸出逐字相同", r0["handle"] == r1["handle"] and r0["listed"] == r1["listed"], "")
    _m1_note(root, "Systems/Long.md", "# L\n" + "\n".join("cand_002_x 在這" if i == 10 else f"第 {i} 行" for i in range(1000)))
    tip2 = _m1_commit(root, "long")
    calls = [0]
    orig_ret = m._drift_m1_retired
    started = [False]

    def ret(lines, *a):
        started[0] = started[0] or len(lines) >= 1000      # 從那篇 1000 行的筆記開始數
        return orig_ret(lines, *a)

    def now():
        if started[0]:
            calls[0] += 1
        return 10 ** 9 if calls[0] > 500 else 0
    m._drift_m1_retired = ret
    try:
        r = _m1_check(root, base, tip2, now=now, deadline=100)
    finally:
        m._drift_m1_retired = orig_ret
    check("④每一行都看時間:1000 行那篇掃到第 500 行時間到 → timeout,那篇前面已找到的留著", r["state"] == "timeout"
          and calls[0] == 501 and any(f_["path"] == "Systems/Long.md" for f_ in r["handle"] + r["listed"]), f"{r['state']} {calls[0]}")


def t_drift_m1_no_base_and_unreadable():
    """[S11] 起點空樹 → 不判、印一行、rc_m1 0、帳 range-unavailable/no-base(代碼審 r1 起不記 skipped);範圍改到的筆記讀不出 → unreadable、block 回 1;
    沒改到的讀不出 → 只印「K 篇筆記讀不出沒掃」;開頭帶 BOM 的筆記照樣切得出開頭欄位(摘要行照算要處理)。

    翻紅釘:空樹照判 → ①紅;沒改到的讀不出也算判不了 → ③紅;讀筆記不去 BOM → ④紅。
    """
    print("t_drift_m1_no_base_and_unreadable")
    root = _nh_repo()
    _nh_file(root, "src/a.py", "def gone_one_x():\n    pass\n\ndef gone_two_x():\n    pass\n")
    _m1_note(root, "Systems/Plain.md", "# P\n呼叫 gone_one_x。")
    _m1_note(root, "Systems/Old.md", "", raw=b"---\ntype: system\n---\n# \xff\xfe bad\n")
    _m1_note(root, "Systems/Bom.md", "", raw="\ufeff---\ntype: system\nsummary: |-\n  KEY:用 gone_two_x\n---\n# B\n")
    base = _m1_commit(root, "base")
    rn = _m1_check(root, None, base)
    rc, out = _m1_report(rn, "block", root=root, base=None, tip=base)
    check("①空樹起點、有程式檔 → no-base、印那一行、rc_m1 0", rn["state"] == "no-base" and rc == 0
          and "舊句檢查:這次沒有起點版可比,不判" in out, f"{rn} {out}")
    e = _m1_events(root)[-1]
    check("①帳記 kind range-unavailable(不是 skipped,gov 不算成被跳過)、state no-base",
          e["kind"] == "range-unavailable" and e["state"] == "no-base", str(e))
    _nh_file(root, "src/a.py", "x = 1\n")
    t1 = _m1_commit(root, "del")
    r = _m1_check(root, base, t1)
    rc, out = _m1_report(r, "block", root=root, base=base, tip=t1)
    lay = {(f["path"], f["layer"]) for f in r["handle"] + r["listed"]}
    check("③前置:判完、Plain 只列出", r["state"] == "done" and ("Systems/Plain.md", "list") in lay, str(r))
    check("③沒改到的讀不出 → 只印「1 篇筆記讀不出沒掃」、不影響 rc", r["bad_notes"] == 1 and "1 篇筆記讀不出沒掃" in out, out)
    check("④開頭帶 BOM 的筆記照樣切得出開頭欄位:摘要行算要處理", ("Systems/Bom.md", "handle") in lay, str(lay))
    check("④(rc 來自 BOM 那篇的要處理)", rc == 1, out)
    _m1_note(root, "Systems/Touched.md", "", raw=b"---\ntype: system\n---\n# \xff new bad\n")
    _nh_file(root, "src/b.py", "def later_gone_x():\n    pass\n")
    t2 = _m1_commit(root, "add")
    _nh_file(root, "src/b.py", "y = 1\n")
    (root / _M1_VAULT / "Systems" / "Touched.md").write_bytes(b"---\ntype: system\n---\n# \xff changed bad\n")
    t3 = _m1_commit(root, "touch bad")
    r = _m1_check(root, t2, t3)
    rc, out = _m1_report(r, "block", root=root, base=t2, tip=t3)
    check("②範圍改到的筆記讀不出 → unreadable、判不了、block 回 1", r["state"] == "unreadable" and r["bad_touched"] == 1 and rc == 1
          and "擋下:舊句檢查:這次改到的筆記有 1 篇讀不出,這次沒判完" in out, f"{r} {out}")


def t_drift_m1_unparsable_files():
    """[S16] 改到的檔任一版剖不動 → 不抽候選、印「N 支剖不動」;超過 4194304 位元組 → 兩版文字抽定義、照樣判;
    終點語料剖不動或太大 → 文字抽,抽到的算還在;文字抽跟 _drift_py_def_re 判斷一致;latin-1 舊檔照剖;
    只改一支剖不動的檔 → 照樣印結論與「1 支剖不動」、記 done/candidates 0。

    翻紅釘:剖不動當全部消失 → ①紅;太大照樣 ast(或略過)→ ②紅;終點語料剖不動直接略過(參考實作)→ ③紅。
    """
    print("t_drift_m1_unparsable_files")
    import time as _t
    m = _load_lumos_inproc()
    root = _nh_repo(cfg={"drift_check": {"old_sentence": "block"}})
    big_base = "def old_helper_x():\n    pass\n" + "".join(f"def f_{i}(): pass\n" for i in range(240000))
    check("②前置:造出來的檔超過 4194304 位元組", len(big_base.encode()) > m._DRIFT_M1_PARSE_MAX_BYTES, str(len(big_base)))
    _nh_file(root, "src/big.py", big_base)
    _nh_file(root, "src/c.py", "import argparse\np = argparse.ArgumentParser()\np.add_argument('--foo')\n"
             "def old_name():\n    pass\n\ndef really_gone_x():\n    pass\n")
    _nh_file(root, "src/broken.py", "from typing import Callable\nold_name: Callable = h\np.add_argument('--foo')\ndef (\n")
    _nh_file(root, "src/half.py", "def half_gone_x():\n    pass\n")
    (root / "src" / "lat.py").write_bytes(b"# \xe9t\xe9\ndef lat_name_x():\n    pass\n")
    _nh_file(root, "src/only_bad.py", "def (\n")
    _m1_note(root, "Systems/A.md", "# A\n用 old_helper_x\n用 old_name\n用 --foo\n用 really_gone_x\n用 half_gone_x\n用 lat_name_x")
    base = _m1_commit(root, "base")
    _nh_file(root, "src/big.py", big_base.replace("def old_helper_x():\n    pass\n", ""))
    _nh_file(root, "src/c.py", "x = 1\n")
    _nh_file(root, "src/half.py", "def (\n")
    (root / "src" / "lat.py").write_bytes(b"# \xe9t\xe9\ny = 1\n")
    tip = _m1_commit(root, "change")
    t0 = _t.perf_counter()
    r = _m1_check(root, base, tip)
    got = {n for f in r["handle"] + r["listed"] for n in f["names"]}
    check("①前置:判完", r["state"] == "done", str({k: v for k, v in r.items() if k not in ("handle", "listed")}))
    check("①改到的檔一版剖不動 → 那支不抽候選、記剖不動", "half_gone_x" not in r["gone"] and r["unparsable"] == ["src/half.py"], str(r["gone"]))
    check("②超過 4 MB → 兩版文字抽定義、照樣判消失並列出", "old_helper_x" in got and "src/big.py" in r["text_defs"], str(got))
    check("③終點語料剖不動的檔用文字抽:old_name: Callable = h 與 add_argument('--foo') 算還在", "old_name" not in r["gone"]
          and "--foo" not in r["gone"] and "really_gone_x" in got, str(r["gone"]))
    check("⑤latin-1 位元組的舊檔照剖、不當掉", "lat_name_x" in got, str(got))
    rc, out = _m1_report(r, "warn", root=root, base=base, tip=tip)
    check("②④印「N 支剖不動、M 支用文字比對:路徑」、帳 text_defs", "1 支剖不動、" in out and "支用文字比對:src/half.py、src/big.py" in out
          and _m1_events(root)[-1]["text_defs"] == len(r["text_defs"]) and "src/big.py" in _m1_events(root)[-1]["text_defs_paths"],
          out + str(_t.perf_counter() - t0))
    txt = "def alpha_a():\n    pass\n  def ind_b(x):\nclass Cc_c(Base):\nmod_d = 1\nmod_e: int = 2\nmod_f: int\nmod_g == 3\n" \
          "    ind_h = 4\nasync def as_i():\n# def cm_j\nx.attr_k = 5\n"
    batch = ["alpha_a", "ind_b", "Cc_c", "mod_d", "mod_e", "mod_f", "mod_g", "ind_h", "as_i", "cm_j", "attr_k", "alpha", "mod"]
    td = m._drift_m1_text_defs(txt)
    diff = [n for n in batch if (n in td) != bool(m._drift_py_def_re(n, False).search(txt))]
    check("④_drift_m1_text_defs 對一批名稱的判斷跟 _drift_py_def_re 逐一相同", not diff, str(diff))
    _nh_file(root, "src/only_bad.py", "def ( changed\n")
    t2 = _m1_commit(root, "only bad")
    r2 = _m1_check(root, tip, t2)
    rc, out = _m1_report(r2, "block", root=root, base=tip, tip=t2)
    e = _m1_events(root)[-1]
    check("⑥只改一支剖不動的 .py → 結論行、「1 支剖不動」、帳 done/candidates 0", r2["state"] == "done" and r2["candidates"] == 0
          and "舊句檢查:這次改到 1 支程式檔,沒有名稱消失" in out and "1 支剖不動" in out and e["state"] == "done"
          and e["candidates"] == 0 and rc == 0, out + str(e))


def t_drift_m1_not_in_scan():
    """[S12] drift scan、doctor、drift exam 不跑 m1(scan 的計數與標頭沒有 m1);drift fix --kind m1 回 2 並列出能用的種類。

    翻紅釘:scan 改回用 _DRIFT_KINDS → ②紅;判定放進 _drift_check_core → ④紅。
    """
    print("t_drift_m1_not_in_scan")
    import inspect, json as _j
    m = _load_lumos_inproc()
    root = _nh_repo()
    vault = root / _M1_VAULT
    _nh_file(root, "src/a.py", "def gone_name_x():\n    pass\n")
    _m1_note(root, "Systems/A.md", "# A\n呼叫 gone_name_x。", about=["src/a.py"])
    base = _m1_commit(root, "base")
    _nh_file(root, "src/a.py", "x = 1\n")
    _m1_commit(root, "del")
    _rc, out = _m1_run(root, f"{base}..HEAD")
    check("①前置:drift check 列出 m1", "[m1 " in out, out[-400:])
    r = run(vault, "drift", "scan")
    head = r.stdout.split("\n")[0] if r.stdout else ""
    check("②scan 的標頭與計數沒有 m1、輸出不含 m1", r.returncode == 0 and "存量漂移健檢" in head and "m1" not in r.stdout
          and "舊東西" not in r.stdout, r.stdout[:400])
    r = run(vault, "drift", "scan", "--json")
    check("②scan --json 沒有 m1", r.returncode == 0 and not any(f["kind"] == "m1" for f in _j.loads(r.stdout)["findings"]), r.stdout[:300])
    r = run(vault, "doctor")
    check("③doctor 不含 m1 的發現", "[m1" not in r.stdout + r.stderr and "舊東西" not in r.stdout + r.stderr, "")
    r = run(vault, "drift", "fix", "Systems/A", "7", "--kind", "m1")
    check("③drift fix --kind m1 → rc 2 並列出能用的種類", r.returncode == 2 and "c1/c2/c3/c4/c5" in r.stderr, r.stdout + r.stderr)
    srcs = [inspect.getsource(getattr(m, n)) for n in ("_drift_check_core", "cmd_drift_exam", "_drift_exam_one",
                                                        "_drift_exam_history", "_drift_exam_replay", "cmd_drift_scan",
                                                        "_drift_doctor_lines")]
    check("④check core、考試(含 --history)、scan、doctor 都不呼叫舊句判定", not any("_drift_old_sentence_check" in s for s in srcs), "")


def t_drift_m1_output_text():
    """[S13] 有要處理或只列出時照〈做法〉3 的字樣印到 stderr:warn「提醒:…(drift_check.old_sentence=warn,不擋)」、block「擋下:…」;
    先要處理段、再只列出段;超過 20 筆那句不提 drift scan;不印借來的舊表態理由;要處理 0、只列出 2 沒有開頭詞、rc 0。

    翻紅釘:只列出段排在前面 → ②紅;超過 20 筆沿用「lumos drift scan 看全部」→ ④紅;m1 借 _drift_old_reason → ⑤紅。
    """
    print("t_drift_m1_output_text")
    h = [_m1_f("Systems/A.md", 7, ["foo_bar"])]
    l_ = [_m1_f("Systems/B.md", 9, ["baz_qux"], layer="list")]
    rc, out = _m1_report(_m1_res(handle=h, listed=l_), "warn")
    check("①warn 的結論行", rc == 0 and "提醒:舊句檢查:這次推送消失了 3 個名稱,筆記裡還在講的——要處理 1 筆、只列出 1 筆"
          "(drift_check.old_sentence=warn,不擋)" in out, out)
    rc, out = _m1_report(_m1_res(handle=h, listed=l_), "block")
    check("①block 的結論行、rc 1", rc == 1 and "擋下:舊句檢查:這次推送消失了 3 個名稱,筆記裡還在講的——要處理 1 筆、只列出 1 筆\n" in out, out)
    check("②先要處理段、再只列出段", 0 < out.index("Systems/A.md:7") < out.index("Systems/B.md:9"), out)
    check("③每筆一行 [m1 …] 路徑:行  原文,下一行消失的名稱與起點路徑;改法帶改成歷史說法",
          "  [m1 程式改了、筆記還在講舊東西] Systems/A.md:7  呼叫 foo_bar\n      消失的名稱:`foo_bar`(原本在 src/a.py)" in out
          and "改成歷史說法(例:「原本叫 <名稱>,已移除」)或刪掉這句" in out, out)
    many = [_m1_f(f"Systems/M{i}.md", 3, ["foo_bar"]) for i in range(25)]
    rc, out = _m1_report(_m1_res(handle=many), "warn")
    check("④超過 20 筆:「其餘 5 筆這裡沒印;改完這些再推會再列」、不提 drift scan",
          out.count("其餘 5 筆這裡沒印;改完這些再推會再列") == 2 and "drift scan" not in out, out[-600:])
    root = _nh_repo()
    _nh_file(root, "src/a.py", "def foo_bar_x():\n    pass\n")
    _m1_note(root, "Systems/A.md", "# A\n呼叫 foo_bar_x。")
    (root / "governance").mkdir(exist_ok=True)
    (root / "governance" / "drift-acks.jsonl").write_text(
        '{"id": "DACK-1", "path": "docs/kg-knowledge/Systems/Gone.md", "text": "呼叫 foo_bar_x。", "kind": "m1", '
        '"reason": "借來的理由XYZ", "names": ["zzz_q"], "seq": 1}\n', encoding="utf-8")
    base = _m1_commit(root, "base")
    _nh_file(root, "src/a.py", "x = 1\n")
    tip = _m1_commit(root, "del")
    rc, out = _m1_run(root, f"{base}..{tip}")
    check("⑤前置:那一行照列(舊表態名稱不涵蓋)", "Systems/A.md" in out and "foo_bar_x" in out, out)
    check("⑤不印借來的舊表態理由", "借來的理由XYZ" not in out and "舊理由" not in out, out)
    two = [_m1_f("Systems/B.md", 9, ["baz_qux"], layer="list"), _m1_f("Systems/C.md", 9, ["baz_qux"], layer="list")]
    for mode in ("warn", "block"):
        rc, out = _m1_report(_m1_res(listed=two), mode)
        first = out.split("\n")[0]
        check(f"⑥要處理 0、只列出 2({mode}):沒有開頭詞、rc 0", rc == 0
              and first == "舊句檢查:這次推送消失了 3 個名稱,筆記裡還在講的——要處理 0 筆、只列出 2 筆", out)


def t_drift_m1_gate_off_wording():
    """[S14] gate=off 而 old_sentence 明寫不是 off → 印「c1 到 c5(原文是 en dash)與回頭條件關掉了…舊句檢查另有明寫的開關…」,不印「關掉了…跳過」;兩個都 off 照原來那句。

    翻紅釘:gate=off 照舊直接回 → ①紅(m1 沒跑、原句還在)。
    """
    print("t_drift_m1_gate_off_wording")
    for osm, want, not_want in (
            ("warn", "存量漂移檢查:c1\u2013c5 與回頭條件關掉了(drift_check.gate=off);舊句檢查另有明寫的開關 drift_check.old_sentence,有改到程式檔時照跑",
             "這道檢查關掉了"),
            ("off", "存量漂移檢查:這個專案把這道檢查關掉了(drift_check.gate=off),跳過", "舊句檢查另有")):
        root = _nh_repo(cfg={"drift_check": {"gate": "off", "old_sentence": osm}})
        _nh_file(root, "src/a.py", "def gone_name_x():\n    pass\n")
        _m1_note(root, "Systems/A.md", "# A\n呼叫 gone_name_x。")
        base = _m1_commit(root, "base")
        _nh_file(root, "src/a.py", "x = 1\n")
        _m1_commit(root, "del")
        rc, out = _m1_run(root, f"{base}..HEAD")
        check(f"①old_sentence={osm}:那一句逐字", rc == 0 and want in out and not_want not in out, out)
        check(f"①old_sentence={osm}:m1 {'照跑' if osm != 'off' else '不跑'}", ("舊句檢查:" in out.replace(want, "")) == (osm != "off"), out)


def t_old_sentence_default_follows_gate():
    """[S1][S2][S3][S4][S26] drift_check.old_sentence 沒寫(含 null、值看不懂)→ 照總開關 drift_check.gate(總開關沒寫是 block;
    總開關 off 時沒寫的 m1 不跑);設定檔讀不成 JSON、drift_check 不是物件、整份設定不是物件 → block 並各講一句「照預設 block」;
    明寫的 warn/block/off 照原義、不受總開關影響(舊行為 gate=off 加 old_sentence=block 照跑照擋)。
    Projects/舊句兩道轉擋_計劃〈設計〉開關。

    翻紅釘:預設改回固定 warn → ①②紅;沒寫時不看總開關(只看 block)→ ③紅;gate=off 仍跑沒寫的 m1 → ⑤紅;
    明寫值也被總開關蓋掉 → ④⑥紅;壞設定仍照 warn → ⑦紅;掛鉤逃生句還說「改 gate 沒用」→ ⑨紅。
    """
    print("t_old_sentence_default_follows_gate")
    import json as _j
    m = _load_lumos_inproc()

    def run_case(cfg_text, label):
        root = _nh_repo()
        if cfg_text is not None:
            (root / ".lumos").mkdir(exist_ok=True)
            (root / ".lumos" / "config.json").write_text(cfg_text, encoding="utf-8")
        _nh_file(root, "src/a.py", "def gone_name_x():\n    pass\n")
        _m1_note(root, "Systems/A.md", "# A\n呼叫 gone_name_x。", about=("src/a.py",))
        base = _m1_commit(root, f"base {label}")
        _nh_file(root, "src/a.py", "x = 1\n")
        _m1_commit(root, f"del {label}")
        return _m1_run(root, f"{base}..HEAD")

    def dc(**kw):
        return _j.dumps({"drift_check": kw})
    # S1:什麼都沒寫(沒設定檔、設定檔沒有 drift_check、drift_check 空物件、old_sentence 寫 null)→ 預設 block
    for label, txt in (("沒設定檔", None), ("設定檔沒 drift_check", '{"other": 1}'), ("drift_check 空物件", dc()),
                       ("old_sentence null", dc(old_sentence=None)), ("old_sentence 寫壞值 gate 沒寫", dc(old_sentence="on"))):
        rc, out = run_case(txt, label)
        check(f"①S1 {label}:rc1 並印舊句清單", rc == 1 and "擋下:舊句檢查" in out and "gone_name_x" in out, out[-700:])
    # S2:gate=warn、old_sentence 沒寫 → 照 warn:只印清單、rc0
    for label, txt in (("沒寫", dc(gate="warn")), ("null", dc(gate="warn", old_sentence=None)),
                       ("壞值", dc(gate="warn", old_sentence="on"))):
        rc, out = run_case(txt, "gw " + label)
        check(f"②S2 gate=warn、old_sentence {label}:rc0 只提醒、清單還在", rc == 0 and "提醒:舊句檢查" in out
              and "擋下:舊句檢查" not in out and "gone_name_x" in out, out[-700:])
    rc, out = run_case(dc(gate="warn", old_sentence="on"), "gw bad")
    check("②壞值那句照講,並說照總開關 warn", "drift_check.old_sentence 只能是 block/warn/off,你寫的是 'on',照總開關 warn" in out, out[-700:])
    # gate 寫 block 明著寫、old_sentence 沒寫 → block
    rc, out = run_case(dc(gate="block"), "gb")
    check("③gate=block、old_sentence 沒寫:rc1", rc == 1 and "擋下:舊句檢查" in out, out[-700:])
    # S3 與明寫不受總開關影響
    rc, out = run_case(dc(gate="off", old_sentence="block"), "off+block")
    check("④S3 gate=off、old_sentence=block:rc1", rc == 1 and "擋下:舊句檢查" in out and "gone_name_x" in out, out[-700:])
    rc, out = run_case(dc(gate="warn", old_sentence="block"), "warn+block")
    check("④gate=warn、old_sentence=block:rc1(明寫照原義)", rc == 1 and "擋下:舊句檢查" in out, out[-700:])
    rc, out = run_case(dc(gate="block", old_sentence="warn"), "block+warn")
    check("⑥gate=block、old_sentence=warn:rc0 只提醒(明寫 warn 不被總開關蓋成擋)", rc == 0 and "提醒:舊句檢查" in out
          and "擋下:舊句檢查" not in out, out[-700:])
    rc, out = run_case(dc(gate="block", old_sentence="off"), "block+off")
    check("⑥gate=block、old_sentence=off:m1 不跑", rc == 0 and "舊句檢查" not in out and "gone_name_x" not in out, out[-700:])
    # S26:gate=off、old_sentence 沒寫 → m1 不跑
    for label, txt in (("沒寫", dc(gate="off")), ("null", dc(gate="off", old_sentence=None)), ("壞值", dc(gate="off", old_sentence="on"))):
        rc, out = run_case(txt, "goff " + label)
        check(f"⑤S26 gate=off、old_sentence {label}:rc0、m1 沒跑", rc == 0 and "舊句檢查:" not in out and "gone_name_x" not in out
              and "擋下" not in out, out[-700:])
    rc, out = run_case(dc(gate="off"), "goff wording")
    check("⑤gate=off 又沒寫 old_sentence:印的是整道關掉那句,不說舊句檢查照跑",
          "存量漂移檢查:這個專案把這道檢查關掉了(drift_check.gate=off),跳過" in out and "舊句檢查另有" not in out
          and "照跑" not in out, out[-700:])
    rc, out = run_case(dc(gate="off", old_sentence="warn"), "goff warn")
    check("⑤gate=off、old_sentence=warn 明寫:整句改成「明寫的舊句檢查照跑」", rc == 0 and "舊句檢查另有明寫的開關 drift_check.old_sentence" in out
          and "提醒:舊句檢查" in out, out[-700:])
    # S4:壞設定 → block 並講一句照預設 block
    for label, txt, hint in (("讀不成 JSON", "{bad", "讀不成 JSON,舊句檢查(drift_check.old_sentence)照預設 block"),
                             ("drift_check 是字串", '{"drift_check": "off"}', "drift_check 不是物件,舊句檢查(drift_check.old_sentence)照預設 block"),
                             ("drift_check 是 null", '{"drift_check": null}', "drift_check 不是物件,舊句檢查(drift_check.old_sentence)照預設 block"),
                             ("drift_check 是陣列", '{"drift_check": ["warn"]}', "drift_check 不是物件,舊句檢查(drift_check.old_sentence)照預設 block"),
                             ("整份設定是陣列", '["x"]', "舊句檢查(drift_check.old_sentence)照預設 block"),
                             ("整份設定是字串", '"x"', "舊句檢查(drift_check.old_sentence)照預設 block")):
        rc, out = run_case(txt, label)
        check(f"⑦S4 {label}:rc1、清單、另講一句照預設 block", rc == 1 and "擋下:舊句檢查" in out and "gone_name_x" in out and hint in out,
              out[-900:])
    # 解析本體(不經 git):回傳值與提醒
    f = m._drift_old_sentence_config
    check("⑧沒寫 → 照 gate(三種)", [f({"drift_check": {}}, False, g)[0] for g in ("block", "warn", "off")] == ["block", "warn", "off"], "")
    check("⑧null → 照 gate", f({"drift_check": {"old_sentence": None}}, False, "warn") == ("warn", []), "")
    check("⑧壞值 → 照 gate 並講一句", f({"drift_check": {"old_sentence": "on"}}, False, "off")
          == ("off", ["drift_check.old_sentence 只能是 block/warn/off,你寫的是 'on',照總開關 off"]), str(f({"drift_check": {"old_sentence": "on"}}, False, "off")))
    check("⑧明寫三值不看 gate", all(f({"drift_check": {"old_sentence": v}}, False, g)[0] == v
                                    for v in ("block", "warn", "off") for g in ("block", "warn", "off")), "")
    check("⑧壞設定一律 block(不管傳進來的 gate)", f(None, True, "off")[0] == "block" and f({"drift_check": 3}, False, "off")[0] == "block"
          and f([1], False, "off")[0] == "block" and f("x", False, "off")[0] == "block", "")
    check("⑧壞設定各講一句照預設 block", "照預設 block" in f(None, True)[1][0] and "照預設 block" in f({"drift_check": 3})[1][0]
          and "照預設 block" in f([1])[1][0], "")
    check("⑧沒設定檔(cfg 是 None、bad 假)→ 照 gate、不講話", f(None, False, "block") == ("block", []) and f(None, False, "off") == ("off", []), "")
    got = [m._drift_config(t) for t in (b'{"drift_check": {"gate": "warn"}}', b'{"drift_check": {"gate": "off"}}', None, b"{bad")]
    check("⑧_drift_config 第四個回傳值照 gate:warn→warn、off→off、沒設定→block、壞掉→block",
          [g[3] for g in got] == ["warn", "off", "block", "block"], str(got))
    # 掛鉤逃生句與 --help
    hook = (Path(__file__).parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    check("⑨掛鉤 drift 那段不再說「改 gate 沒用」", "改 gate 沒用" not in hook and "drift_check.old_sentence" in hook, "")
    r = subprocess.run([sys.executable, str(GRAPHCTL), "drift", "check", "--help"], capture_output=True, text=True)
    r2 = subprocess.run([sys.executable, str(GRAPHCTL), "drift", "--help"], capture_output=True, text=True)
    check("⑨drift check 的 --help 與命令表不再說舊句檢查沒寫是 warn",
          "沒寫是 warn" not in r.stdout + r2.stdout and "drift_check.old_sentence" in r.stdout, r.stdout[-600:])


def t_drift_m1_code_path_scope():
    """[S15] _drift_m1_code_path 對不是 .md 的路徑跟參考實作 not _excluded(p) 逐一相同;_drift_m1_code_kind 用既有程式檔清單
    (刻意差異第 1 條:src/OldPanel.tsx 是 other、config.json 與 legacy.PY 不是程式檔、#! python 的 scripts/lumos 是 py)。

    翻紅釘:不排除 governance/ → ①紅;改抄參考實作的 TEXT_EXTS → ②紅。
    """
    print("t_drift_m1_code_path_scope")
    m = _load_lumos_inproc()
    paths = ["docs/x.py", "governance/eval/x.py", "a/node_modules/x.py", "build/x.py", "x/package-lock.json", "src/a.py", "scripts/lumos"]
    got = [m._drift_m1_code_path(p) for p in paths]
    check("①前五個 False、後兩個 True", got == [False] * 5 + [True] * 2, str(got))
    ref = Path(GRAPHCTL).resolve().parent.parent / "governance" / "eval" / "drift-exam" / "old-sentence" / "old_sentence_exp.py"
    if ref.is_file():
        import importlib.machinery, importlib.util
        ld = importlib.machinery.SourceFileLoader("_m1_ref_exp", str(ref))
        spec = importlib.util.spec_from_loader("_m1_ref_exp", ld)
        mod = importlib.util.module_from_spec(spec)
        ld.exec_module(mod)
        check("①跟參考實作的 not _excluded(p) 逐一相同", got == [not mod._excluded(p) for p in paths], "")
    else:
        print("  (消費端沒有參考實作,跳過逐一比對)")
    check("②src/OldPanel.tsx → other;config.json、legacy.PY → None;#! python 的 scripts/lumos → py",
          m._drift_m1_code_kind("src/OldPanel.tsx", "") == "other" and m._drift_m1_code_kind("config.json", "{") is None
          and m._drift_m1_code_kind("legacy.PY", "") is None
          and m._drift_m1_code_kind("scripts/lumos", "#!/usr/bin/env python3") == "py"
          and m._drift_m1_code_kind("tools/run", "#!/bin/bash") == "other" and m._drift_m1_code_kind("Makefile", "all:") is None,
          "")


def t_drift_m1_conclusion_lines():
    """[S17] 沒有發現或判不了時逐字印〈做法〉3 那一句;判不了的三種 block 時「擋下:」並接 LUMOS_SKIP_DRIFT_CHECK=1 git push,
    warn 時「提醒:」加句尾。

    翻紅釘:要處理 0、只列出 2 印成「沒有還在講的」→ ③紅;判不了在 warn 也接略過指令 → ⑦紅。
    """
    print("t_drift_m1_conclusion_lines")
    lst2 = [_m1_f("Systems/B.md", 9, ["baz_qux"], layer="list"), _m1_f("Systems/C.md", 9, ["baz_qux"], layer="list")]
    cases = [("①done 候選 0", _m1_res(cand=0), "舊句檢查:這次改到 2 支程式檔,沒有名稱消失"),
             ("②done 候選 3、兩層都 0", _m1_res(cand=3), "舊句檢查:這次消失 3 個名稱,筆記裡沒有還在講的"),
             ("③done 候選 3、要處理 0、只列出 2", _m1_res(cand=3, listed=lst2),
              "舊句檢查:這次推送消失了 3 個名稱,筆記裡還在講的——要處理 0 筆、只列出 2 筆"),
             ("⑤no-base", _m1_res(state="no-base", cand=None), "舊句檢查:這次沒有起點版可比,不判")]
    for label, res, want in cases:
        for mode in ("warn", "block"):
            rc, out = _m1_report(res, mode)
            check(f"{label}({mode}):沒有開頭詞、rc 0", rc == 0 and out.split("\n")[0] == want, out)
    rc, out = _m1_report(_m1_res(cand=0, text_defs=["src/big.py"], too_long=1), "warn")
    check("④另印「0 支剖不動、1 支用文字比對:<路徑>」與「1 個名稱太長或帶控制字元、頭尾空白,沒列」",
          "0 支剖不動、1 支用文字比對:src/big.py" in out and "1 個名稱太長或帶控制字元、頭尾空白,沒列" in out, out)
    unk = [("timeout", _m1_res(state="timeout", cand=None), "舊句檢查:這次沒跑完(時間到,30 秒)"),
           ("git-failed", _m1_res(state="git-failed", cand=None), "舊句檢查:git 讀不出這次推送的範圍或內容,這次沒判"),
           ("unreadable", _m1_res(state="unreadable", bad_touched=1), "舊句檢查:這次改到的筆記有 1 篇讀不出,這次沒判完")]
    for st, res, want in unk:
        rc, out = _m1_report(res, "block")
        check(f"⑥{st}(block):擋下、接略過指令、rc 1", rc == 1 and out.split("\n")[0] == "擋下:" + want
              and "LUMOS_SKIP_DRIFT_CHECK=1 git push" in out, out)
        rc, out = _m1_report(res, "warn")
        check(f"⑦{st}(warn):提醒、句尾不擋、不接略過指令、rc 0", rc == 0
              and out.split("\n")[0] == "提醒:" + want + "(drift_check.old_sentence=warn,不擋)" and "LUMOS_SKIP" not in out, out)


def t_drift_m1_long_names():
    """[S18] 候選名稱超過 200 字或帶控制字元 → 不列、印「N 個名稱太長或帶控制字元、頭尾空白,沒列」、帳 too_long;
    200 字照列、照提示表態 rc 0。

    翻紅釘:拿掉長度上限 → ①紅;上限改成 199 → ②紅。
    """
    print("t_drift_m1_long_names")
    import shlex
    root = _nh_repo()
    vault = root / _M1_VAULT
    n200 = "a_" + "b" * 198
    n201 = "c_" + "d" * 199
    _nh_file(root, "src/a.py", f"def {n200}():\n    pass\n\ndef {n201}():\n    pass\n\ndef short_ok_x():\n    pass\n")
    tabp = "src/tab\there.py"
    _nh_file(root, tabp, "x = 1\n")
    _m1_note(root, "Systems/A.md", f"# A\n呼叫 {n201} 與 short_ok_x\n呼叫 {n200}")
    base = _m1_commit(root, "base")
    _nh_file(root, "src/a.py", "y = 1\n")
    (root / tabp).unlink()
    tip = _m1_commit(root, "del")
    r = _m1_check(root, base, tip)
    rows = {f["line"]: f["names"] for f in r["handle"] + r["listed"]}
    l1, l2 = _m1_lno(root, "Systems/A.md", n201), _m1_lno(root, "Systems/A.md", "呼叫 " + n200)
    check("①前置:201 字的與帶 tab 的路徑都是消失的候選", n201 in r["gone"] and tabp in r["gone"], str(list(r["gone"])[:6]))
    check("①201 字與帶控制字元的(路徑與檔名)不列、too_long 記 3", r["too_long"] == 3 and all(n201 not in v and tabp not in v for v in rows.values()),
          str(r["too_long"]))
    check("②同一行另有合格名稱時只列合格的", rows.get(l1) == ["short_ok_x"], str(rows))
    check("②200 字的照列", rows.get(l2) == [n200], str(rows))
    _rc, out = _m1_report(r, "warn", root=root, base=base, tip=tip)
    check("③結論行下面印「3 個名稱太長或帶控制字元、頭尾空白,沒列」、帳 too_long 3",
          "3 個名稱太長或帶控制字元、頭尾空白,沒列" in out and _m1_events(root)[-1]["too_long"] == 3, out)
    hint = next((x.split("確定照留就 ", 1)[1] for x in out.splitlines() if f"--name={n200}" in x), None)
    check("④前置:200 字名稱的表態提示有印", hint is not None, out[-600:])
    if hint:
        r2 = run(vault, *shlex.split(hint.replace("<為什麼照留>", "兩百字的名稱照留"))[1:])
        check("④照提示表態 rc 0", r2.returncode == 0, r2.stdout + r2.stderr)
