# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_132_test_tools:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 每席 token 統計(Projects/每席token統計_計劃 S1–S5):gov --stats 的「每席 token 與折入數」段 ──
_STK_SINCE = "2026-06-01T00:00:00+08:00"   # 切點固定在過去(LUMOS_REVIEW_BASIS_SINCE 覆寫),不依賴今天日期


def _stk_ts(days, secs=0):
    """切點往後 days 天(負數往前)再加 secs 秒的 ISO 時間。"""
    import datetime as _dt
    return (_dt.datetime.fromisoformat(_STK_SINCE) + _dt.timedelta(days=days, seconds=secs)).isoformat()


def _stk_row(loop, rnd, auditor, days, secs=0, **kw):
    """一筆審查帳(原始 JSON 物件):預設 kind none、findings 1、報告 sha256 由迴圈、輪、席名算;kw 覆寫或補欄位(tokens、evidence_path…)。"""
    import hashlib as _h
    import secrets as _s
    d = {"ts": _stk_ts(days, secs), "kind": "none", "token": "CANARY-" + _s.token_hex(4), "loop": loop, "round": rnd,
         "auditor": auditor, "severity": "minor", "findings": 1,
         "report_sha256": _h.sha256(f"{loop}|{rnd}|{auditor}".encode()).hexdigest()}
    d.update(kw)
    return d


def _stk_carrier(loop, rnd, auditor, days, folded, secs=0, **kw):
    """載體列:同席同報告(sha256 跟 _stk_row 同算法),findings_set 與 folded_set 各 folded 條。"""
    ids = [f"c{i}" for i in range(1, folded + 1)]
    return _stk_row(loop, rnd, auditor, days, secs, findings_set=ids, folded_set=ids, refuted_set=[], accepted_set=[], **kw)


def _stk_write(ledger, rows):
    import json as _j
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with open(ledger, "a", encoding="utf-8") as f:
        f.writelines(_j.dumps(d, ensure_ascii=False) + "\n" for d in rows)


def _stk_seg(out, name):
    """統計段「上線前」或「上線後」那一行 → (token 中位數, 席帳筆數, 折入數中位數, 輪數) 字串四元組;找不到回 None。"""
    import re as _re
    ln = next((x for x in out.splitlines() if x.strip().startswith(name + "(")), "")
    mm = _re.search(r"每席 token 中位數 (\S+?)\(席帳 (\d+) 筆\);每輪折入數中位數 (\S+?)\((\d+) 輪\)", ln)
    return mm.groups() if mm else None


def _stk_render(m, rows, root):
    """函式層直接叫 _render_gov_seat_tokens(rows 已是 gov 映射後的形狀)→ 印出的字。"""
    import contextlib as _cl
    import io as _io
    buf = _io.StringIO()
    with _cl.redirect_stdout(buf):
        m._render_gov_seat_tokens(rows, root)
    return buf.getvalue()


def _stk_mapped(rows):
    """原始帳列 → gov 讀帳映射後的形狀(只補這一段用得到的 gate,其餘欄位同名)。函式層測試用。"""
    return [dict(d, gate="canary") for d in rows]


def t_gov_canary_mapper_tokens():
    """[每席token統計 S1] gov 讀審查帳的映射多帶 tokens 與 evidence_path:帶值的帳原值帶出、沒這兩欄的舊帳是 None;
    tokens 是字串("x")的那列不因型別被整列跳過,照樣算進「審查有沒有用」段的輪數。預期值:計劃〈預期值表〉S1。
    應抓到的錯:映射漏帶任一欄、把 tokens 登記進 _GOV_FIELD_TYPES 讓型別錯的整列被跳過(審查有沒有用段少算一輪)。"""
    import contextlib as _cl
    import datetime as _dt
    import io as _io
    import shutil as _sh
    m = _lng_module()
    v = mkvault()
    now = _dt.datetime.now().astimezone().isoformat()
    evp = "governance/review-reports/x/r1-evidence.json"
    rows = [_stk_row("code-s1", "r1", "甲-sonnet", 0, ts=now, reported=1, tokens=1200, evidence_path=evp),
            _stk_row("code-s1", "r2", "乙-sonnet", 0, ts=now, reported=1, tokens="x"),
            _stk_row("code-s1", "r3", "丙-sonnet", 0, ts=now, reported=1)]
    try:
        _stk_write(v.parent / ".canary-log.jsonl", rows)
        cap = []
        m._render_gov_seat_tokens = lambda canary_rows, repo_root, node=None: cap.extend(canary_rows)
        with _cl.redirect_stdout(_io.StringIO()):
            rc = m.cmd_gov(m.Env(v), stats=True)
        by = {r.get("auditor"): r for r in cap}
        check("★前置★ S1 三筆帳都進了這一段的列", rc == 0 and set(by) >= {"甲-sonnet", "乙-sonnet", "丙-sonnet"}, repr(cap)[:400])
        a = by.get("甲-sonnet", {})
        check("S1 映射後 tokens==1200、evidence_path 同值", a.get("tokens") == 1200 and a.get("evidence_path") == evp, repr(a)[:300])
        c = by.get("丙-sonnet", {})
        check("S1 沒這兩欄的舊帳:tokens 與 evidence_path 都是 None", "tokens" in c and c.get("tokens") is None
              and "evidence_path" in c and c.get("evidence_path") is None, repr(c)[:300])
        check("S1 tokens 是字串的那列原值帶出(不在讀帳時改型別)", by.get("乙-sonnet", {}).get("tokens") == "x", repr(by.get("乙-sonnet"))[:300])
        g = run(v, "gov", "--stats", "--since", "90")
        check("S1 tokens 是 \"x\" 的那列照樣算進「審查有沒有用」段(3 輪都算)", g.returncode == 0 and "只算有 reported 欄的 3 輪" in g.stdout,
              g.stdout[-1500:] + g.stderr[-300:])
    finally:
        _sh.rmtree(v.parent, ignore_errors=True)


def t_seat_tokens_ignores_since():
    """[每席token統計 S2] 統計段不吃 gov --stats 的 --since:切點前 60 天一輪 tokens 800、--since 30 窗口內沒有任何帳,
    上線前那格仍算到這一輪(中位數 800、樣本 1);帶節點縮限(gov <節點> --stats)時這段不算,只印一行不印的說明。
    預期值:計劃〈預期值表〉S2。應抓到的錯:把 --since 篩過的列傳進來(上線前被裁掉)、節點縮限時照算全庫數字。"""
    import shutil as _sh
    v = mkvault()
    try:
        _stk_write(v.parent / ".canary-log.jsonl", [_stk_row("code-s2", "r1", "甲-sonnet", -60, tokens=800)])
        with _rbj_since(_STK_SINCE):
            g = run(v, "gov", "--stats", "--since", "30")
            gn = run(v, "gov", "MOC/idx", "--stats", "--since", "30")
        check("★前置★ S2 --since 30 窗口內沒有帳(統計段提早印窗口內無資料)", g.returncode == 0 and "窗口內無資料" in g.stdout, g.stdout[-800:])
        check("S2 上線前仍算到 60 天前那輪:中位數 800、樣本 1", _stk_seg(g.stdout, "上線前") == ("800", "1", "—", "0"),
              repr(_stk_seg(g.stdout, "上線前")) + g.stdout[-800:] + g.stderr[-300:])
        check("S2 節點縮限:只印一行不印的說明、不算數字", gn.returncode == 0 and "每席 token 段是全庫數字,縮限到單篇時不印" in gn.stdout
              and "每席 token 中位數" not in gn.stdout, gn.stdout[-800:] + gn.stderr[-300:])
    finally:
        _sh.rmtree(v.parent, ignore_errors=True)


def t_seat_tokens_after_needs_evidence():
    """[每席token統計 S3] 分段:切點(含)起的輪要至少一筆帶非空 evidence_path 才算上線後;切點後第 120 天的有證據包輪照算(上線後不設 90 天尾);
    一輪的時間取這輪讀得出時間的最早一筆、整輪只歸一段。預期值:計劃〈預期值表〉S3(上線後 500 與 700 → 中位數 600、樣本 2;rD 歸上線前)。
    另補三個邊界(範圍 3 的字面):剛好在切點前 90 天的輪算上線前、再早一秒不算;切點前 200 天的有證據包輪不算上線後;
    日期在今天之後的有證據包輪不算(「到今天為止」);讀不出任何時間的輪不算。
    應抓到的錯:不看 evidence_path、空字串當有、上線後只算 90 天、一輪的時間取最晚一筆、切點那一刻歸錯段、上下界差一。"""
    import shutil as _sh
    v = mkvault()
    evp = "governance/review-reports/code-s3/r1-evidence.json"
    rows = [_stk_row("code-s3", "rA", "甲-sonnet", 0, tokens=500, evidence_path=evp),            # 剛好在切點那一刻
            _stk_row("code-s3", "rB", "甲-sonnet", 2, tokens=9000, evidence_path=""),
            _stk_row("code-s3", "rC", "甲-sonnet", 120, tokens=700, evidence_path=evp),
            _stk_row("code-s3", "rD", "甲-sonnet", -1, tokens=300),
            _stk_carrier("code-s3", "rD", "甲-sonnet", 1, 2, evidence_path=evp),
            _stk_row("code-s3", "rE", "甲-sonnet", -90, tokens=100),                              # 剛好切點前 90 天:算
            _stk_row("code-s3", "rF", "甲-sonnet", -90, secs=-1, tokens=77777),                    # 再早一秒:不算
            _stk_row("code-s3", "rG", "甲-sonnet", -200, tokens=88888, evidence_path=evp),         # 太舊:兩段都不算
            _stk_row("code-s3", "rH", "甲-sonnet", 0, ts="2999-01-01T00:00:00+08:00", tokens=99999, evidence_path=evp),   # 今天之後
            _stk_row("code-s3", "rI", "甲-sonnet", 0, ts="看不懂", tokens=66666, evidence_path=evp)]
    try:
        _stk_write(v.parent / ".canary-log.jsonl", rows)
        with _rbj_since(_STK_SINCE):
            g = run(v, "gov", "--stats")
        post, pre = _stk_seg(g.stdout, "上線後"), _stk_seg(g.stdout, "上線前")
        check("S3 上線後只算 rA(切點那一刻)與 rC(第 120 天):中位數 600、樣本 2;rB、太舊、今天之後、讀不出時間的都不算",
              post is not None and post[:2] == ("600", "2"), repr(post) + g.stdout[-800:] + g.stderr[-300:])
        check("S3 rD 席帳在切點前一天、載體在切點後一天 → 整輪歸上線前(300);切點前 90 天整的 rE(100)算、再早一秒的不算",
              pre is not None and pre[:2] == ("200", "2") and pre[2:] == ("2", "1"), repr(pre) + g.stdout[-800:])
        m = _lng_module()
        since = m._loop_ts_key(_STK_SINCE)
        mixed = _stk_mapped([_stk_row("code-s3", "rJ", "甲-sonnet", 3, tokens=42),
                             _stk_carrier("code-s3", "rJ", "甲-sonnet", 3, 1, secs=60, evidence_path=evp)])
        seg = m._seat_tokens_segments(mixed, since, since + 10 * 86400)
        check("S3 一輪裡只有載體那筆帶 evidence_path(席帳沒帶)也算上線後(至少一筆就算)", seg["post"] == ([42], [1]) and seg["pre"] == ([], []),
              repr(seg))
    finally:
        _sh.rmtree(v.parent, ignore_errors=True)


def t_seat_tokens_dedupe_key():
    """[每席token統計 S4] 去重與有效 tokens:一輪內照 (席名, report_sha256) 併筆,同鍵取帳上順序第一筆有效的;同席同輪兩筆都沒有 sha 併成一筆;
    不同輪的同一份報告各算一筆;tokens 是 true、-1、2000000000 的不算;迴圈名 codestage 與設計審迴圈的帳不算。
    預期值:計劃〈預期值表〉S4(席帳樣本 3:1000、400、600)。另補(範圍 3、4 字面):round 不是非空字串、沒有迴圈的列不算;
    有效值的上下界(0 算、10 億算、多 1 不算、浮點與字串不算);同鍵兩筆有效取第一筆;同席不同報告、不同席都沒 sha 各算一筆。
    應抓到的錯:去重鍵少一半、取最後一筆、先去重再挑有效值("500" 佔掉那一席)、布林當整數、上下界差一、設計審或 codestage 混進來。"""
    import shutil as _sh
    m = _lng_module()
    v = mkvault()
    sha = "a" * 64
    rows = [_stk_row("code-s4", "r1", "甲-sonnet", -10, tokens="500", report_sha256=sha),
            _stk_row("code-s4", "r1", "甲-sonnet", -10, secs=1, tokens=1000, report_sha256=sha),
            _stk_row("code-s4", "r1", "乙-sonnet", -10, tokens=400, report_sha256=None),
            _stk_row("code-s4", "r1", "乙-sonnet", -10, secs=1, tokens=400, report_sha256=None),
            _stk_row("code-s4", "r2", "甲-sonnet", -9, tokens=600, report_sha256=sha),
            _stk_row("code-s4", "r1", "丙-sonnet", -10, tokens=True),
            _stk_row("code-s4", "r1", "丁-sonnet", -10, tokens=-1),
            _stk_row("code-s4", "r1", "戊-sonnet", -10, tokens=2000000000),
            _stk_row("codestage", "r1", "甲-sonnet", -10, tokens=5000),
            _stk_row("設計審-x", "r1", "甲-sonnet", -10, tokens=7000),
            _stk_row("code-s4", 3, "己-sonnet", -10, tokens=8100),
            _stk_row("code-s4", "", "庚-sonnet", -10, tokens=8200),
            _stk_row(None, "r1", "辛-sonnet", -10, tokens=8300)]
    try:
        _stk_write(v.parent / ".canary-log.jsonl", rows)
        with _rbj_since(_STK_SINCE):
            g = run(v, "gov", "--stats")
        pre = _stk_seg(g.stdout, "上線前")
        check("S4 席帳樣本 3(1000、400、600)→ 中位數 600;沒有載體也不是乾淨輪的輪不算折入數",
              pre == ("600", "3", "—", "0"), repr(pre) + g.stdout[-800:] + g.stderr[-300:])
        V = m._seat_tokens_valid
        check("S4 有效值上下界:0 與 10 億算,10 億加 1、-1、true、false、1.0、\"5\"、None 不算",
              V(0) == 0 and V(10 ** 9) == 10 ** 9 and all(V(x) is None for x in (10 ** 9 + 1, -1, True, False, 1.0, "5", None)),
              repr([V(x) for x in (0, 10 ** 9, 10 ** 9 + 1, -1, True, 1.0, "5")]))
        S = m._seat_tokens_round_seats

        def mr(**kw):
            return dict({"auditor": "甲", "report_sha256": "s1"}, **kw)
        check("S4 同鍵兩筆都有效:取帳上順序第一筆(1000,不是 3000)", S([mr(tokens=1000), mr(tokens=3000)]) == [1000],
              repr(S([mr(tokens=1000), mr(tokens=3000)])))
        check("S4 同席不同報告各算一筆", sorted(S([mr(tokens=1), mr(tokens=2, report_sha256="s2")])) == [1, 2],
              repr(S([mr(tokens=1), mr(tokens=2, report_sha256="s2")])))
        check("S4 不同席都沒有 sha 各算一筆", sorted(S([mr(tokens=1, report_sha256=None), mr(tokens=2, auditor="乙", report_sha256=None)])) == [1, 2],
              repr(S([mr(tokens=1, report_sha256=None), mr(tokens=2, auditor="乙", report_sha256=None)])))
    finally:
        _sh.rmtree(v.parent, ignore_errors=True)


def t_seat_tokens_render():
    """[每席token統計 S5] 印什麼:上線前三輪各一席 tokens 100、200、900(一輪乾淨、兩輪載體各折 2 與 4),上線後沒資料、evidence_pack.gate off
    → 上線前 token 中位數 200、樣本 3,折入數中位數 2、樣本 3(乾淨輪算 0);上線後印「—」;多一行「目前 evidence_pack 關著」。
    另一份帳兩席 tokens 各 10 億、一席 10 的 400 次方 → 照常印完、中位數 1000000000 樣本 2、回傳碼 0。預期值:計劃〈預期值表〉S5。
    另補(範圍 5 字面):review_basis.gate off 也印一行關著;設定看不懂時開關的 warnings 一行一則照印、先消毒;偶數筆中位數取中間兩個相加整除 2。
    應抓到的錯:乾淨輪不算 0、中位數印成小數或科學記號、日期照本機時區印、沒資料印 0 或空白、開關關著不說、大整數讓 gov 當掉。"""
    import shutil as _sh
    m = _lng_module()
    root = _nh_repo({"evidence_pack": {"gate": "off"}})
    v = root / "docs" / "kg-knowledge"
    led = root / "docs" / ".canary-log.jsonl"
    rows = [_stk_row("code-s5", "r1", "甲-sonnet", -30, tokens=100, findings=0),
            _stk_row("code-s5", "r2", "甲-sonnet", -20, tokens=200),
            _stk_carrier("code-s5", "r2", "甲-sonnet", -20, 2, secs=60),
            _stk_row("code-s5", "r3", "甲-sonnet", -10, tokens=900),
            _stk_carrier("code-s5", "r3", "甲-sonnet", -10, 4, secs=60)]
    big = [_stk_row("code-s5b", "r1", "甲-sonnet", -5, tokens=10 ** 9),
           _stk_row("code-s5b", "r1", "乙-sonnet", -5, tokens=10 ** 9),
           _stk_row("code-s5b", "r1", "丙-sonnet", -5, tokens=10 ** 400)]
    try:
        _nh_commit(root, "base")
        _nh_git(root, "branch", "-M", "main")
        _stk_write(led, rows)
        with _rbj_since(_STK_SINCE):
            g = run(v, "gov", "--stats")
        check("S5 上線前:token 中位數 200、樣本 3;折入數中位數 2、樣本 3(乾淨輪算 0)", _stk_seg(g.stdout, "上線前") == ("200", "3", "2", "3"),
              repr(_stk_seg(g.stdout, "上線前")) + g.stdout[-800:] + g.stderr[-300:])
        check("S5 上線後沒資料:兩格都印「—」、樣本 0", _stk_seg(g.stdout, "上線後") == ("—", "0", "—", "0"), repr(_stk_seg(g.stdout, "上線後")))
        check("S5 evidence_pack.gate off:多一行目前 evidence_pack 關著;review_basis 沒關不印", "目前 evidence_pack 關著" in g.stdout
              and "目前 review_basis 關著" not in g.stdout and g.returncode == 0, g.stdout[-800:])
        led.unlink()
        _stk_write(led, big)
        with _rbj_since(_STK_SINCE):
            g = run(v, "gov", "--stats")
        check("S5 兩席各 10 億、一席 10 的 400 次方:照常印完、中位數 1000000000 樣本 2、回傳碼 0",
              g.returncode == 0 and "Traceback" not in g.stderr and _stk_seg(g.stdout, "上線前") == ("1000000000", "2", "—", "0")
              and "近 90 天共" in g.stdout, repr(_stk_seg(g.stdout, "上線前")) + g.stdout[-600:] + g.stderr[-600:])
        (root / ".lumos" / "config.json").write_text('{"evidence_pack": {"gate": "off"}, "review_basis": {"gate": "off"}}', encoding="utf-8")
        with _rbj_since(_STK_SINCE):
            out = _stk_render(m, _stk_mapped(big[:2]), root)
        check("S5 review_basis.gate off(讀工作目錄):多一行目前 review_basis 關著", "目前 review_basis 關著" in out, out)
        (root / ".lumos" / "config.json").write_text('{"evidence_pack": {"gate": "off"}, "review_basis": {"gate": "maybe"}}', encoding="utf-8")
        with _rbj_since(_STK_SINCE):
            out = _stk_render(m, _stk_mapped(big[:2]), root)
        check("S5 review_basis.gate 看不懂:warnings 照印一行;模式當 on 不印關著",
              "review_basis.gate" in out and "看不懂" in out and "目前 review_basis 關著" not in out, repr(out))
        real = m._review_basis_config
        m._review_basis_config = lambda r: {"mode": "on", "warnings": ["甲\x1b[2J\n乙"]}   # 開關讀法日後改了、警告帶控制字元時也不打穿終端
        try:
            with _rbj_since(_STK_SINCE):
                out = _stk_render(m, _stk_mapped(big[:2]), root)
        finally:
            m._review_basis_config = real
        check("S5 開關警告印出前消毒:沒有 ESC、換行沒把一則拆成兩行", "\x1b" not in out and any("甲" in x and "乙" in x for x in out.splitlines()), repr(out))
        even = _stk_mapped([_stk_row("code-s5c", "r1", "甲-sonnet", -5, tokens=3), _stk_row("code-s5c", "r1", "乙-sonnet", -5, tokens=8),
                            _stk_row("code-s5c", "r1", "丙-sonnet", -5, tokens=4), _stk_row("code-s5c", "r1", "丁-sonnet", -5, tokens=1)])
        with _rbj_since(_STK_SINCE):
            out = _stk_render(m, even, root)
        check("S5 偶數筆中位數:1、3、4、8 → (3+4)//2 = 3", _stk_seg(out, "上線前") == ("3", "4", "—", "0"), repr(_stk_seg(out, "上線前")) + out)
        import os as _os
        import time as _tm
        old_tz = _os.environ.get("TZ")
        _os.environ["TZ"] = "UTC"      # 機器不在台北時區:切點是台北 00:00,用本機時區換日期會印成前一天
        _tm.tzset()
        try:
            with _rbj_since("2026-06-01"):
                out = _stk_render(m, [], root)
        finally:
            if old_tz is None:
                _os.environ.pop("TZ", None)
            else:
                _os.environ["TZ"] = old_tz
            _tm.tzset()
        check("S5 日期一律照台北時間印(機器在 UTC 也一樣):切點 2026-06-01、上線前從 2026-03-03 起,並標明台北時間",
              "切點 2026-06-01" in out and "上線前(2026-03-03 到 2026-06-01" in out and "台北時間" in out, out)
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_basis_since_and_off():
    """[記帳依據判讀 S13] 生效日與開關:首筆帳早於生效日、review_basis.gate off、帳上的列全部讀不出時間 → 七個新欄位一個都不寫、不印提示;
    新迴圈第一筆在生效後照判;gate 看不懂(maybe)照判並多一行警告;生效後 off 記帳、環境變數把生效日推遲,各留一筆 canary warned 事件;
    evidence_pack.gate off 時不印「依據沒判」與「密鑰去向沒核完」。預期值:計劃〈預期值表〉S13。
    應抓到的錯:首筆取錯(取最後一筆或本筆)、壞時間當生效後、off 沒擋寫欄位、繞過沒留事件、證據包關掉還印沒判。"""
    import json as _j
    import shutil as _sh
    ctx = _rbj_repo()
    root = ctx["root"]
    led = root / "docs" / ".canary-log.jsonl"
    cfgp = root / ".lumos" / "config.json"
    rpt = _rbj_report([("minor", "依據: E000000000000\n"), ("major", "只有描述\n")])

    def none_written(lid):
        return not any(k in _rbj_last(ctx, lid) for k in _RBJ_FIELDS)
    try:
        _rbj_rec(ctx, "code-rb-s13a", rpt, "major")
        _ledger_patch_last(led, "code-rb-s13a", ts="2020-01-01T09:00:00+08:00")
        _rbj_rec(ctx, "code-rb-s13a", rpt, "major", auditor="通才-sonnet")   # 第二筆是現在(生效後):首筆要取最早那筆,不是最晚
        e0 = len(_rbj_events(ctx, "review-basis-since-overridden"))
        with _rbj_since("2025-01-01T00:00:00+08:00"):
            r, _p = _rbj_rec(ctx, "code-rb-s13a", rpt, "major", auditor="邊界-sonnet")
        check("S13 首筆帳早於生效日:rc0、不寫新欄位、不印提示", r.returncode == 0 and none_written("code-rb-s13a") and not _rbj_lines(r.stderr, "沒依據"),
              r.stderr[-300:])
        check("S13 首筆早於常數生效日:不算推遲、不留事件", len(_rbj_events(ctx, "review-basis-since-overridden")) == e0
              and not _rbj_lines(r.stderr, "LUMOS_REVIEW_BASIS_SINCE"), r.stderr[-300:])
        with _rbj_since(_RBJ_ON):
            cfgp.parent.mkdir(exist_ok=True)
            cfgp.write_text(_j.dumps({"review_basis": {"gate": "off"}}), encoding="utf-8")
            e0 = len(_rbj_events(ctx, "review-basis-off"))
            ev = "governance/review-reports/x/none.json#" + "0" * 64
            r, _p = _rbj_rec(ctx, "code-rb-s13b", rpt, "major", ev=ev)
            check("S13 gate off:rc0、不寫新欄位(連 evidence_path 也不記)、不印提示", r.returncode == 0 and none_written("code-rb-s13b")
                  and not _rbj_lines(r.stderr, "沒依據") and not _rbj_lines(r.stderr, "證據包判不了"), r.stderr[-300:])
            check("S13 生效後 off 記帳留一筆 review-basis-off 事件", len(_rbj_events(ctx, "review-basis-off")) == e0 + 1)
            cfgp.write_text(_j.dumps({"review_basis": {"gate": "maybe"}}), encoding="utf-8")
            r, _p = _rbj_rec(ctx, "code-rb-s13e", rpt, "major")
            check("S13 gate maybe:照判(寫 basis_items)並印一行警告", r.returncode == 0 and "basis_items" in _rbj_last(ctx, "code-rb-s13e")
                  and len(_rbj_lines(r.stderr, "review_basis.gate")) == 1, r.stderr[-400:])
            cfgp.unlink()
            r, _p = _rbj_rec(ctx, "code-rb-s13d", rpt, "major")
            row = _rbj_last(ctx, "code-rb-s13d")
            check("S13 新迴圈第一筆在生效後:照判", r.returncode == 0 and isinstance(row.get("basis_items"), list) and row.get("basis_total") == 2
                  and _rbj_lines(r.stderr, "沒依據的 major"), r.stderr[-300:])
            check("S13 照判的帳記判法版本 basis_rev=basis-v1", row.get("basis_rev") == "basis-v1", str(row.get("basis_rev")))
            # 代碼審 r3 邊界席:設定檔讀不了的四種(捷徑檔指向 off 的檔、review_basis 不是物件、JSON 壞、整份不是物件)→ 各印一行警告、當成 on 照判
            outside = Path(tempfile.mkdtemp(prefix="gctl-rb-s13cfg-"))
            try:
                (outside / "real.json").write_text(_j.dumps({"review_basis": {"gate": "off"}}), encoding="utf-8")
                cfg_cases = ((None, "是捷徑檔"), ('{"review_basis": "off"}', "review_basis 不是物件"), ("{壞", "讀不了"), ("[]", "整份不是物件"))
                for i, (body, word) in enumerate(cfg_cases):
                    if body is None:
                        _os_mod.symlink(str(outside / "real.json"), cfgp)
                    else:
                        cfgp.write_text(body, encoding="utf-8")
                    try:
                        r, _p = _rbj_rec(ctx, f"code-rb-s13cfg{i}", rpt, "major")
                    finally:
                        cfgp.unlink()
                    warn = [ln for ln in _rbj_lines(r.stderr, "依據判讀開關用預設 on") if word in ln]
                    check(f"S13 設定檔{word}:印一行警告、當成 on 照判(寫 basis_items)", r.returncode == 0 and len(warn) == 1
                          and "basis_items" in _rbj_last(ctx, f"code-rb-s13cfg{i}"), r.stderr[-400:])
            finally:
                _sh.rmtree(outside, ignore_errors=True)
            # 代碼審 r3 邊界席:結局帳(--outcome)不判讀——它不帶報告,守衛拿掉會在判讀入口碰到沒讀過的報告文字、多印一行「依據判讀這次沒跑成」
            r = run(ctx["v"], "canary", "record", "none", "--loop", "code-rb-s13o", "--auditor", "結局-sonnet", "--outcome", "converged")
            row = _rbj_last(ctx, "code-rb-s13o")
            check("S13 結局帳:rc0、不寫七個新欄位、不印依據判讀的提醒", r.returncode == 0 and row.get("outcome") == "converged"
                  and none_written("code-rb-s13o") and not _rbj_lines(r.stderr, "依據判讀"), r.stderr[-300:] + str(sorted(row)))
        _rbj_rec(ctx, "code-rb-s13c", rpt, "major")
        _ledger_patch_last(led, "code-rb-s13c", ts="不是時間")
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, "code-rb-s13c", rpt, "major", auditor="邊界-sonnet")
        check("S13 帳上的列全部讀不出時間:當生效前,不寫新欄位、不印提示", r.returncode == 0 and none_written("code-rb-s13c")
              and not _rbj_lines(r.stderr, "沒依據"), r.stderr[-300:])
        _rbj_rec(ctx, "code-rb-s13h", rpt, "major")
        _ledger_patch_last(led, "code-rb-s13h", ts="2030-01-01T09:00:00+08:00")
        with _rbj_since("2030-01-01T09:00:00+08:00"):
            r, _p = _rbj_rec(ctx, "code-rb-s13h", rpt, "major", auditor="邊界-sonnet")
        check("S13 首筆帳剛好等於生效日:照判(不早於就判)", r.returncode == 0 and "basis_items" in _rbj_last(ctx, "code-rb-s13h"), r.stderr[-300:])
        _rbj_rec(ctx, "code-rb-s13i", rpt, "major")
        _ledger_patch_last(led, "code-rb-s13i", ts="2030-01-01T09:00:00+08:00")
        with _rbj_since("看不懂的值"):
            r, _p = _rbj_rec(ctx, "code-rb-s13i", rpt, "major", auditor="邊界-sonnet")
        check("S13 環境變數看不懂:退回常數生效日,首筆在常數之後照判", r.returncode == 0 and "basis_items" in _rbj_last(ctx, "code-rb-s13i"), r.stderr[-300:])
        _rbj_rec(ctx, "code-rb-s13f", rpt, "major")
        _ledger_patch_last(led, "code-rb-s13f", ts="2030-01-01T09:00:00+08:00")
        e0 = len(_rbj_events(ctx, "review-basis-since-overridden"))
        with _rbj_since("2999-01-01"):
            r, _p = _rbj_rec(ctx, "code-rb-s13f", rpt, "major", auditor="邊界-sonnet")
        check("S13 環境變數推遲:不寫新欄位、印一行提醒、留一筆事件", r.returncode == 0 and none_written("code-rb-s13f")
              and _rbj_lines(r.stderr, "LUMOS_REVIEW_BASIS_SINCE") and len(_rbj_events(ctx, "review-basis-since-overridden")) == e0 + 1, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    car = _rbj_report([("minor", "依據: E000000000000\n")], head=_MR_Q)
    for gate in ("off", "on"):
        ctx = _rbj_repo(cfg={"evidence_pack": {"gate": gate}})
        try:
            lid = "code-rb-s13g"
            _rbj_dispatch(ctx, lid, "r1")
            with _rbj_since(_RBJ_ON):
                r, _p = _rbj_rec(ctx, lid, car, "minor", auditor="載體-sonnet", carrier="c1")
            row = _rbj_last(ctx, lid)
            check(f"S13 evidence_pack.gate {gate}、不帶 --evidence:照判、條目記判不了", r.returncode == 0
                  and _rbj_items(row).get(1, {}).get("state") == "undetermined", r.stderr[-300:] + str(row.get("basis_items")))
            if gate == "off":
                check("S13 evidence_pack.gate off:不印依據沒判、不印證據包說明、不印密鑰去向沒核完", not _rbj_lines(r.stderr, "依據沒判")
                      and not _rbj_lines(r.stderr, "證據包判不了")
                      and not _rbj_lines(r.stderr, "密鑰去向沒核完") and not _rbj_events(ctx, "review-basis-secret-unresolved"), r.stderr[-400:])
            else:
                check("★對照★ S13 evidence_pack.gate on:三行都印、留事件", _rbj_lines(r.stderr, "依據沒判") and _rbj_lines(r.stderr, "密鑰去向沒核完")
                      and _rbj_lines(r.stderr, "證據包判不了")
                      and _rbj_events(ctx, "review-basis-secret-unresolved"), r.stderr[-400:])
        finally:
            _sh.rmtree(ctx["root"], ignore_errors=True)


def t_basis_budget_and_cache():
    """[記帳依據判讀 S14] 3000 條各指不同的既有檔(head 樹裡真的有)的 file: 依據、每次 git 慢 0.1 秒:判讀在預算內收尾、超出的記判不了(budget)、
    記帳照寫;★預算用完之後不再叫 git★(用呼叫時點對判讀的截止時間數,不量掛鐘秒數:機器忙時不假紅);1000 條指同一支檔時 git ls-tree 只跑一次。
    預算常數是 60 秒;測試把它調成 3 秒量(不讓整支測試跑一分鐘)。
    預期值:計劃〈預期值表〉S14。應抓到的錯:沒有預算(逐條跑到完)、預算用完還繼續叫 git、預算用完記成沒依據或擋記帳、沒有快取(同檔重複跑 git)。"""
    import shutil as _sh
    import time as _t
    m = _lng_module()
    ctx = _rbj_repo(base_files={f"f/f{i:04d}.py": f"x = {i}\n" for i in range(3000)})   # 內容各不同:物件編號不同,讀內容不會被快取併掉
    real_git, real_budget, real_sizes, real_ctx, real_max = (m._lens_git, m._REVIEW_BASIS_BUDGET_SECS, m._nodehome_cat_sizes, m._ReviewBasisCtx,
                                                             m._REVIEW_BASIS_ITEMS_MAX)
    real_judge = m._review_basis_judge
    try:
        check("S14 判讀預算常數是 60 秒", m._REVIEW_BASIS_BUDGET_SECS == 60, str(m._REVIEW_BASIS_BUDGET_SECS))
        bctx = m._ReviewBasisCtx(ctx["root"], 0.3)
        try:
            got = bctx.run(lambda r, *a, timeout=None: _t.sleep(0.5))   # git 包裝跑到預算過了才失敗(回 None)
        except m._ReviewBasisBudget:
            got = "budget"
        check("S14 git 失敗時剛好預算用完:算預算(budget),不算 git 失敗", got == "budget", repr(got))
        seen_to = []
        m._lens_git = lambda *a, **k: (seen_to.append(k.get("timeout")) if "diff" in a else None) or real_git(*a, **k)
        try:
            m._review_basis_changed(m._ReviewBasisCtx(ctx["root"], 2), ctx["base"], ctx["head"])
        finally:
            m._lens_git = real_git
        check("S14 取改動差異的單次逾時也夾進剩餘預算(預算 2 秒 → 逾時不到 2 秒)", len(seen_to) == 1 and seen_to[0] is not None and seen_to[0] <= 2,
              str(seen_to))
        lid = "code-rb-s14"
        _rbj_dispatch(ctx, lid, "r1")
        ev, _doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r1-evidence.json")
        calls, late, made, judging = [], [], [], [False]
        t0 = [_t.monotonic()]

        def judge(*a, **k):   # 只數判讀期間的 git:判讀結束後印提示讀證據包開關(_evidence_pack_config)不吃判讀預算
            judging[0] = True
            try:
                return real_judge(*a, **k)
            finally:
                judging[0] = False

        class _Spy(real_ctx):
            def __init__(self, *a, **k):
                super().__init__(*a, **k)
                made.append(self)

        def slow(*a, **k):
            if _t.monotonic() - t0[0] > 30:
                raise RuntimeError("沒有預算:判讀跑超過 30 秒")
            if judging[0] and made and _t.monotonic() > made[-1].deadline + 1:   # 截止時間過了一秒以上才開始的 git(寬限一秒:算完剩餘時間到真的叫 git 之間被排程搶走的時間)
                late.append(a[1:])
            calls.append(a[1:])
            _t.sleep(0.1)
            return real_git(*a, **k)
        m._lens_git = slow
        m._ReviewBasisCtx, m._review_basis_judge = _Spy, judge
        m._REVIEW_BASIS_BUDGET_SECS = 3
        m._REVIEW_BASIS_ITEMS_MAX = 5000   # 帳上全記(預設 200 筆上限會先留判不了的,看不到判完的那幾條)
        text = _rbj_report([("minor", f"依據: file: `f/f{i:04d}.py:1`\n") for i in range(3000)])
        n0 = _mr_ledger_n(ctx["root"])
        try:   # 換掉的三樣不論成敗都還原(代碼審 r3 邊界席:原本只在正常路徑還原)
            with _rbj_since(_RBJ_ON):
                t0[0] = _t.monotonic()
                rc, _o, err = _rbj_inproc(m, ctx, lid, text, "minor", ev=ev, auditor="慢-sonnet")
        finally:
            m._ReviewBasisCtx, m._REVIEW_BASIS_ITEMS_MAX, m._review_basis_judge = real_ctx, real_max, real_judge
        row = _rbj_last(ctx, lid)
        its = row.get("basis_items") or []
        check("S14 記帳照寫 rc0、basis_total 3000", rc == 0 and _mr_ledger_n(ctx["root"]) == n0 + 1 and row.get("basis_total") == 3000, err[-300:])
        check("★前置★ S14 判讀真的建了一個判讀環境(截止時間量得到)", len(made) == 1, str(len(made)))
        check("S14 預算用完之後判讀不再叫 git(判讀期間、截止時間過後開始的 git 是 0 次)", made and not late, str(late[:5]))
        check("S14 預算內判完的記有、超出的記判不了 budget", any(x.get("state") == "has" for x in its)
              and any(x.get("state") == "undetermined" and x.get("why") == "budget" for x in its), str(its[:3]) + str(its[-2:]))
        blobs = sum(1 for a in calls if "cat-file" in a and "blob" in a)
        check("S14 預算用完不是逐條都讀檔(讀內容次數遠少於 3000)、樹只列一次", 0 < blobs < 100 and sum(1 for a in calls if "ls-tree" in a) == 1,
              f"讀內容 {blobs} 次、ls-tree {sum(1 for a in calls if 'ls-tree' in a)} 次")
        check("S14 印依據沒判(budget)那行", any("budget" in ln for ln in _rbj_lines(err, "依據沒判")), err[-400:])
        m._lens_git = lambda *a, **k: calls.append(a[1:]) or real_git(*a, **k)
        sizes = []
        m._nodehome_cat_sizes = lambda r, specs, **k: sizes.append(tuple(specs)) or real_sizes(r, specs, **k)   # 問大小走批次 cat-file,不經 _lens_git
        m._REVIEW_BASIS_BUDGET_SECS = real_budget
        calls.clear()
        with _rbj_since(_RBJ_ON):
            rc, _o, err = _rbj_inproc(m, ctx, lid, _rbj_report([("minor", f"依據: file: `{_RBJ_OLD}:3`\n")] * 1000), "minor", ev=ev, auditor="快取-sonnet")
        row = _rbj_last(ctx, lid)
        check("S14 1000 條指同一支檔:git ls-tree 只跑一次", rc == 0 and sum(1 for a in calls if "ls-tree" in a) == 1,
              str([a for a in calls if "ls-tree" in a])[:300])
        check("S14 同一支檔:問大小、讀內容各只跑一次、改動差異只取一次", len(sizes) == 1
              and sum(1 for a in calls if "blob" in a and "cat-file" in a) == 1 and sum(1 for a in calls if "diff" in a) == 1, str(sizes) + str(calls)[:400])
        check("S14 1000 條都判有", all(x.get("state") == "has" for x in row.get("basis_items") or []) and row.get("basis_total") == 1000, err[-300:])
    finally:
        m._lens_git, m._REVIEW_BASIS_BUDGET_SECS, m._nodehome_cat_sizes, m._ReviewBasisCtx = real_git, real_budget, real_sizes, real_ctx
        m._REVIEW_BASIS_ITEMS_MAX, m._review_basis_judge = real_max, real_judge
        _sh.rmtree(ctx["root"], ignore_errors=True)


# ── C# 實跑查到的老實話小毛病(Issues/CSharp實跑查到的三個小毛病、CSharp測試被動手腳新增告警閘回乾淨也不講沒比過、
#    推送輸出被健檢全列洗版、新增告警閘兩版都建置失敗時只說沒檢查到)──
def t_lintcheck_undeclared_says_so():
    """[Issues/CSharp實跑查到的三個小毛病 第 1 項] 沒宣告任何檢查工具時 lint-check 一般模式要印一行講「沒宣告、所以沒檢查」,
    結束碼照舊 0(沒宣告=刻意不查);--json 照舊只有一行 JSON、declared 為假。判準來源:單子〈什麼條件算修好〉第 1 條(重現:零輸出、rc 0)。
    翻紅釘:沒宣告那條不印 → 第一條紅;印到 --json 裡 → JSON 那條紅。"""
    import json as _j
    td = Path(tempfile.mkdtemp(prefix="gctl-lcu-"))
    subprocess.run(["git", "init", "-q", str(td)], check=True)
    r = subprocess.run([sys.executable, GRAPHCTL, "lint-check", "--repo", str(td)], capture_output=True, text=True, timeout=60)
    check("沒宣告:一般模式印一行「沒宣告」、點名兩支宣告檔、rc 0",
          r.returncode == 0 and "沒宣告" in r.stdout and ".lumos/lint.json" in r.stdout and ".lumos/lint-project.json" in r.stdout,
          f"rc={r.returncode} out={r.stdout!r} err={r.stderr[-300:]}")
    rj = subprocess.run([sys.executable, GRAPHCTL, "lint-check", "--repo", str(td), "--json"], capture_output=True, text=True, timeout=60)
    lines = [ln for ln in rj.stdout.splitlines() if ln.strip()]
    check("沒宣告:--json 照舊只有一行 JSON、declared 為假、rc 0",
          rj.returncode == 0 and len(lines) == 1 and _j.loads(lines[0]).get("declared") is False, rj.stdout)


def t_lintcheck_undeclared_say_shared():
    """[代碼審 code-CSharp問題單輸出批 r1 G4] 「沒宣告檢查工具、這次沒檢查」那句只有一個出處(具名常數 _LINT_UNDECLARED_SAY):
    lint-check 一般模式與放行小結(_cl_say_lint_ok 遇 no-config)印的都是那個常數的整句,常數點名兩支宣告檔。
    翻紅釘:任一處改回自己內嵌一句(說法跟常數不同)→ 那一處紅。"""
    m = _load_lumos_inproc()
    say_const = getattr(m, "_LINT_UNDECLARED_SAY", "")
    check("★前置★ 具名常數存在、點名兩支宣告檔", ".lumos/lint.json" in say_const and ".lumos/lint-project.json" in say_const, say_const)
    td = Path(tempfile.mkdtemp(prefix="gctl-lcs-"))
    subprocess.run(["git", "init", "-q", str(td)], check=True)
    r = subprocess.run([sys.executable, GRAPHCTL, "lint-check", "--repo", str(td)], capture_output=True, text=True, timeout=60)
    check("lint-check 一般模式印的是那個常數整句", bool(say_const) and say_const in r.stdout, r.stdout)
    say = _tqg_say(m._cl_say_lint_ok, {"status": "no-config", "reason": "沒宣告"})
    check("放行小結 no-config 印的是那個常數整句", bool(say_const) and say_const in say, say)


def t_init_scaffold_reported_once():
    """[Issues/CSharp實跑查到的三個小毛病 第 2 項] lumos init 建新圖譜:只印一次建骨架,不再接著印「vault 已存在,跳過」;
    --force 在既有圖譜上重跑:「已存在,跳過」只印一次。HOME 指到臨時目錄,不碰本機家目錄。判準來源:單子〈什麼條件算修好〉第 2 條
    (輸出裡同一個圖譜只提到一次)。翻紅釘:第 4 步照舊無條件建骨架 → 兩條都紅;來源不可用(沒建到)時不補建 → 第三條紅。"""
    src = Path(GRAPHCTL).resolve().parent.parent
    home = Path(tempfile.mkdtemp(prefix="gctl-init1-home-"))
    proj = Path(tempfile.mkdtemp(prefix="gctl-init1-proj-"))
    subprocess.run(["git", "init", "-q", str(proj)], check=True)
    env = dict(_os_mod.environ, HOME=str(home), USERPROFILE=str(home), LUMOS_HOME=str(src))

    def init(*extra, environ=env):
        r = subprocess.run([sys.executable, GRAPHCTL, "init", "--no-pull", *extra], cwd=str(proj), capture_output=True, text=True,
                           env=environ, stdin=subprocess.DEVNULL, timeout=300)
        return r.returncode, r.stdout + r.stderr
    rc, out = init()
    check("新圖譜:建骨架那行只印一次、不印「已存在,跳過」、圖譜建成",
          rc == 0 and out.count("✓ scaffold") == 1 and "跳過 scaffold" not in out and len(list(proj.glob("docs/*-knowledge/MOC"))) == 1,
          f"rc={rc}\n{out[-1500:]}")
    rc2, out2 = init("--force")
    check("--force 在既有圖譜上:「已存在,跳過」只印一次、不印建骨架", rc2 == 0 and out2.count("跳過 scaffold") == 1 and "✓ scaffold" not in out2,
          f"rc={rc2}\n{out2[-1500:]}")
    proj3 = Path(tempfile.mkdtemp(prefix="gctl-init1-proj3-"))
    subprocess.run(["git", "init", "-q", str(proj3)], check=True)
    r3 = subprocess.run([sys.executable, GRAPHCTL, "init", "--no-pull"], cwd=str(proj3), capture_output=True, text=True, stdin=subprocess.DEVNULL,
                        env=dict(env, LUMOS_HOME=str(home / "no-such-src")), timeout=300)
    out3 = r3.stdout + r3.stderr
    check("來源不可用(vendor 沒跑到建骨架):照樣建好圖譜、建骨架那行印一次",
          len(list(proj3.glob("docs/*-knowledge/MOC"))) == 1 and out3.count("✓ scaffold") == 1, f"rc={r3.returncode}\n{out3[-1500:]}")


_DNT_FAKE = r'''#!{py}
import json, os, sys, tempfile
t = os.environ.get("TMPDIR", "")
leak = tempfile.mkdtemp()                     # 照真的 dotnet test 在暫存區留一個空目錄
rec = {{"argv": sys.argv[1:], "TMPDIR": t, "TMP": os.environ.get("TMP"), "TEMP": os.environ.get("TEMP"), "leak": leak,
        "MSBUILDDISABLENODEREUSE": os.environ.get("MSBUILDDISABLENODEREUSE"), "UseSharedCompilation": os.environ.get("UseSharedCompilation")}}
rec["pid"] = os.getpid()
with open({rec!r}, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(rec) + "\n")
if os.environ.get("FAKE_DNT_SLEEP"):              # 逾時、中斷案例:記完紀錄就睡著不走
    import time
    time.sleep(float(os.environ["FAKE_DNT_SLEEP"]))
for a in sys.argv:
    if a.startswith("-p:LumosSarifDir="):
        d = a.split("=", 1)[1]
        open(os.path.join(d, "P__1.sarif"), "w").write('{{"version":"2.1.0","runs":[{{"tool":{{"driver":{{"name":"csc"}}}},"results":[]}}]}}')
sys.exit(0)
'''


def _dnt_setup():
    """假 dotnet(放進 PATH 最前面)與它的紀錄檔、lumos 自己的暫存區 → (bin 目錄, 紀錄檔, 暫存區)。"""
    work = Path(tempfile.mkdtemp(prefix="gctl-dnt-"))
    (work / "bin").mkdir()
    rec = work / "rec.jsonl"
    fake = work / "bin" / "dotnet"
    fake.write_text(_DNT_FAKE.format(py=sys.executable, rec=str(rec)), encoding="utf-8")
    fake.chmod(0o755)
    priv = work / "tmp"
    priv.mkdir()
    return work / "bin", rec, priv


def _dnt_recs(rec):
    import json as _j
    return [_j.loads(ln) for ln in rec.read_text(encoding="utf-8").splitlines() if ln.strip()] if rec.exists() else []


def t_dotnet_child_tmpdir_cleaned():
    """[Issues/CSharp實跑查到的三個小毛病 第 3 項] lumos 跑會叫 dotnet 的建置或測試命令時,子程序的暫存目錄(TMPDIR、TMP、TEMP)指到工具自己開的
    臨時資料夾、跑完整個刪;同時關掉常駐的建置節點與編譯伺服器(MSBUILDDISABLENODEREUSE=1、UseSharedCompilation=false;使用者自己設了就照他的)。
    三個開程序的出口都要:測試與整專案命令走的 _kill_run、檔案命令走的 _lint_run_and_parse、dotnet-sarif 轉接指令自己開的 dotnet build。
    不叫 dotnet 的命令暫存目錄照舊(不動 Gradle、Xcode 這些常駐程序靠暫存目錄找彼此的工具)。
    判準來源:dotnet 官方文件(Linux/macOS 上暫存目錄取 TMPDIR,沒有才用 /tmp)與 2026-12-15 實跑 .NET 9 dotnet test:TMPDIR 指到新資料夾後,
    留下的 GUID 空目錄、MSBuildTemp、NuGetScratch 都落在那裡;沒關編譯伺服器時 VBCSCompiler 帶著那個 TMPDIR 常駐。
    翻紅釘:不改 TMPDIR → 「指到別處」紅;不刪 → 「留下的目錄不在了」紅;判斷寫成一律改 → 「不叫 dotnet 照舊」紅;蓋掉使用者的設定 → 「照使用者的」紅;
    三個出口少接一個 → 那一段紅。"""
    m = _lng_module()
    bindir, rec, priv = _dnt_setup()
    saved_path, saved_td, saved_env = _os_mod.environ.get("PATH", ""), tempfile.tempdir, _os_mod.environ.get("TMPDIR")
    _os_mod.environ["PATH"] = f"{bindir}{_os_mod.pathsep}{saved_path}"
    _os_mod.environ["TMPDIR"] = str(priv)
    tempfile.tempdir = str(priv)
    try:
        rc, _tail, _el, _to = m._kill_run("dotnet test --filter X", str(priv), 60)
        r1 = _dnt_recs(rec)[-1]
        check("★前置★ 假 dotnet 有被叫到、rc 0", rc == 0 and r1["argv"][:1] == ["test"], (rc, r1))
        check("_kill_run:dotnet 子程序的 TMPDIR、TMP、TEMP 指到別處(不是 lumos 自己的暫存區)",
              r1["TMPDIR"] and Path(r1["TMPDIR"]).resolve() != priv.resolve() and r1["TMP"] == r1["TMPDIR"] == r1["TEMP"], r1)
        check("_kill_run:跑完那個資料夾連同 dotnet 留下的空目錄整個不在了", not Path(r1["TMPDIR"]).exists() and not Path(r1["leak"]).exists(), r1)
        check("_kill_run:lumos 自己的暫存區沒留下東西", sorted(_os_mod.listdir(priv)) == [], sorted(_os_mod.listdir(priv)))
        check("_kill_run:關掉常駐建置節點與編譯伺服器", r1["MSBUILDDISABLENODEREUSE"] == "1" and r1["UseSharedCompilation"] == "false", r1)

        m._kill_run("cd . && dotnet build App.sln", str(priv), 60)
        r2 = _dnt_recs(rec)[-1]
        check("_kill_run:命令前面接 cd 也認得出是 dotnet", Path(r2["TMPDIR"]).resolve() != priv.resolve() and not Path(r2["TMPDIR"]).exists(), r2)

        _os_mod.environ["UseSharedCompilation"] = "true"
        try:
            m._kill_run("dotnet test", str(priv), 60)
        finally:
            _os_mod.environ.pop("UseSharedCompilation", None)
        check("_kill_run:使用者自己設了 UseSharedCompilation 就照他的", _dnt_recs(rec)[-1]["UseSharedCompilation"] == "true", _dnt_recs(rec)[-1])

        n0 = len(_dnt_recs(rec))
        m._kill_run(f"{sys.executable} -c \"import os,json;open({str(rec)!r},'a').write(json.dumps(dict(argv=['py'],TMPDIR=os.environ.get('TMPDIR'),"
                    f"MSBUILDDISABLENODEREUSE=os.environ.get('MSBUILDDISABLENODEREUSE')))+chr(10))\"", str(priv), 60)
        r3 = _dnt_recs(rec)[-1]
        check("_kill_run:不叫 dotnet 的命令暫存目錄照舊、不加 dotnet 的變數",
              len(_dnt_recs(rec)) == n0 + 1 and r3["TMPDIR"] == str(priv) and r3["MSBUILDDISABLENODEREUSE"] is None, r3)
        check("helper 判斷:dotnet-sarif、mydotnet、dotnet.cs 都不算;dotnet、dotnet.exe、./x && dotnet 算",
              [bool(m._dotnet_cmd_hit(x)) for x in ("{LUMOS} dotnet-sarif --project a", "mydotnet test", "cat dotnet.cs", "dotnet test", "dotnet.exe build", "./x && dotnet test")]
              == [False, False, False, True, True, True], "")

        got = m._lint_run_and_parse("dotnet format --report {LINT_SARIF_OUT}", str(priv))
        r4 = _dnt_recs(rec)[-1]
        check("_lint_run_and_parse:檔案命令叫 dotnet 也指到別處、跑完刪掉", r4["argv"][:1] == ["format"] and Path(r4["TMPDIR"]).resolve() != priv.resolve()
              and not Path(r4["TMPDIR"]).exists() and not Path(r4["leak"]).exists(), (got, r4))

        out_dir = Path(tempfile.mkdtemp(prefix="gctl-dnt-out-", dir=str(bindir.parent)))
        r5p = subprocess.run([sys.executable, GRAPHCTL, "dotnet-sarif", "--project", "App.sln", "--out-dir", str(out_dir)], cwd=str(priv),
                             capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120,
                             env=dict(_os_mod.environ, PATH=_os_mod.environ["PATH"], TMPDIR=str(priv)))
        said5 = r5p.stdout + r5p.stderr
        r5 = _dnt_recs(rec)[-1]
        check("dotnet-sarif:自己開的 dotnet build 也指到別處、跑完刪掉", r5["argv"][:1] == ["build"] and Path(r5["TMPDIR"]).resolve() != priv.resolve()
              and not Path(r5["TMPDIR"]).exists() and not Path(r5["leak"]).exists(), (said5[-300:], r5))
        check("跑完三個出口,lumos 自己的暫存區沒留下東西", sorted(_os_mod.listdir(priv)) == [], sorted(_os_mod.listdir(priv)))
    finally:
        _os_mod.environ["PATH"] = saved_path
        tempfile.tempdir = saved_td
        if saved_env is None:
            _os_mod.environ.pop("TMPDIR", None)
        else:
            _os_mod.environ["TMPDIR"] = saved_env


def t_dotnet_child_tmpdir_cleaned_on_abort():
    """[代碼審 code-CSharp問題單輸出批 r1 G1、G2] dotnet 子程序的專屬暫存目錄在不正常結束的路上也要刪:
    _kill_run 逾時、_kill_run 開不了程序(Popen 丟例外)、lint-new 檔案命令(_lint_run_and_parse)逾時、dotnet-sarif 的 dotnet build 被中斷(KeyboardInterrupt;
    這支轉接指令本身沒有逾時,中斷是它唯一的不正常出口)與開不了(OSError)——每條路跑完那個資料夾都不在。
    工作樹模式(收工鉤子的 lint-new --worktree)收到 SIGTERM 時處理器 os._exit、不跑 finally:暫存目錄要登記在登記表的 borrowed_dirs 格,處理器照那格刪;
    _kill_run 那條(整專案命令)開出來時也要登記在同一格、刪完拿掉。
    判準來源:席位實證——逾時分支 return 前把變數設成 None,原本那支測試照樣全過。
    翻紅釘:逾時分支 return 前 dn_tmp=None → _kill_run 逾時紅;finally 改成只在正常路徑末尾刪 → 各出口的逾時/例外紅;不登記 → SIGTERM 與登記那兩條紅。"""
    import contextlib
    import io
    import signal as _sig
    import time as _t
    m = _lng_module()
    bindir, rec, priv = _dnt_setup()
    saved_path, saved_td, saved_env = _os_mod.environ.get("PATH", ""), tempfile.tempdir, _os_mod.environ.get("TMPDIR")
    _os_mod.environ["PATH"] = f"{bindir}{_os_mod.pathsep}{saved_path}"
    _os_mod.environ["TMPDIR"] = str(priv)
    tempfile.tempdir = str(priv)
    pids = []
    try:
        _os_mod.environ["FAKE_DNT_SLEEP"] = "30"
        try:
            rc, _tail, _el, to = m._kill_run("dotnet test", str(priv), 2)
            r1 = _dnt_recs(rec)[-1]
            pids.append(r1["pid"])
            check("★前置★ _kill_run 逾時:假 dotnet 開起來了、回逾時", to is True and r1["argv"][:1] == ["test"], (rc, to, r1))
            check("_kill_run 逾時:專屬暫存目錄跑完不在", not Path(r1["TMPDIR"]).exists(), r1)

            got = m._lint_run_and_parse("dotnet format --report {LINT_SARIF_OUT}", str(priv), timeout=2)
            r3 = _dnt_recs(rec)[-1]
            pids.append(r3["pid"])
            check("★前置★ _lint_run_and_parse 逾時:假 dotnet 開起來了、回沒跑", got == ([], False) and r3["argv"][:1] == ["format"], (got, r3))
            check("_lint_run_and_parse 逾時:專屬暫存目錄跑完不在", not Path(r3["TMPDIR"]).exists(), r3)
        finally:
            _os_mod.environ.pop("FAKE_DNT_SLEEP", None)

        real_popen, real_run = subprocess.Popen, subprocess.run
        seen = {}

        def boom_popen(*a, **k):
            seen["tmp"] = (k.get("env") or {}).get("TMPDIR")
            seen["reg"] = set(m._LINT_WT_REG["borrowed_dirs"]) if m._LINT_WT_REG is not None else None
            raise OSError("no fork")
        subprocess.Popen = boom_popen
        raised = None
        try:
            m._kill_run("dotnet test", str(priv), 60)
        except OSError as e:
            raised = e
        finally:
            subprocess.Popen = real_popen
        check("★前置★ _kill_run 開不了程序:例外往外丟、看得到專屬暫存目錄", raised is not None and seen.get("tmp") and Path(seen["tmp"]).resolve() != priv.resolve(), seen)
        check("_kill_run 開不了程序:專屬暫存目錄不在", seen.get("tmp") and not Path(seen["tmp"]).exists(), seen)

        out_dir = Path(tempfile.mkdtemp(prefix="gctl-dnt-out-", dir=str(bindir.parent)))
        for exc, label in ((KeyboardInterrupt, "被中斷"), (OSError, "開不了")):
            seen.clear()

            def boom_run(*a, _exc=exc, **k):
                seen["tmp"] = (k.get("env") or {}).get("TMPDIR")
                raise _exc()
            subprocess.run = boom_run
            caught = None
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    rc5 = m.cmd_dotnet_sarif(project="App.sln", out_dir=str(out_dir))
            except KeyboardInterrupt:
                caught, rc5 = "kbi", None
            finally:
                subprocess.run = real_run
            check(f"★前置★ dotnet-sarif {label}:dotnet build 那一步真的走到、看得到專屬暫存目錄",
                  seen.get("tmp") and Path(seen["tmp"]).resolve() != priv.resolve() and (caught == "kbi" if exc is KeyboardInterrupt else rc5 == 2), (seen, caught, rc5))
            check(f"dotnet-sarif {label}:專屬暫存目錄不在", seen.get("tmp") and not Path(seen["tmp"]).exists(), seen)

        # 工作樹模式的登記:_kill_run 開出來時專屬暫存目錄在 borrowed_dirs 格、刪完拿掉(不裝處理器,只建登記)
        m._lint_wt_begin(None, handler=False)
        try:
            seen.clear()
            subprocess.Popen = boom_popen
            try:
                m._kill_run("dotnet build", str(priv), 60)
            except OSError:
                pass
            finally:
                subprocess.Popen = real_popen
            check("工作樹模式:_kill_run 的專屬暫存目錄開程序時登記在 borrowed_dirs 格", seen.get("reg") is not None and seen.get("tmp") in seen["reg"], seen)
            check("工作樹模式:刪完從 borrowed_dirs 格拿掉", m._LINT_WT_REG is not None and seen.get("tmp") not in m._LINT_WT_REG["borrowed_dirs"],
                  m._LINT_WT_REG and m._LINT_WT_REG["borrowed_dirs"])
        finally:
            m._lint_wt_end(handler=False)

        # 工作樹模式真收到 SIGTERM:處理器 os._exit 前照登記刪掉專屬暫存目錄
        n0 = len(_dnt_recs(rec))
        child = f"""
import sys
from importlib.machinery import SourceFileLoader
import importlib.util as U
spec = U.spec_from_file_location("lng", {GRAPHCTL!r}, loader=SourceFileLoader("lng", {GRAPHCTL!r}))
m = U.module_from_spec(spec); spec.loader.exec_module(m)
m._lint_wt_begin(None)
m._lint_run_and_parse("dotnet format --report {{LINT_SARIF_OUT}}", {str(priv)!r}, timeout=60)
print("NOT-INTERRUPTED")
"""
        p = subprocess.Popen([sys.executable, "-c", child], cwd=str(priv), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             env=dict(_os_mod.environ, FAKE_DNT_SLEEP="30", TMPDIR=str(priv)))
        t0 = _t.monotonic()
        while _t.monotonic() - t0 < 60 and len(_dnt_recs(rec)) <= n0:
            _t.sleep(0.05)
        r6 = _dnt_recs(rec)[-1] if len(_dnt_recs(rec)) > n0 else {}
        if r6:
            pids.append(r6["pid"])
        p.send_signal(_sig.SIGTERM)
        try:
            so, se = p.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            p.kill()
            so, se = p.communicate()
        check("★前置★ 工作樹模式 SIGTERM:假 dotnet 開起來了、子程序 rc3 被中止", bool(r6) and p.returncode == 3 and "被中止" in (so + se),
              f"rc={p.returncode} {(so + se)[-400:]} {r6}")
        check("工作樹模式 SIGTERM:處理器 os._exit 前刪掉專屬暫存目錄", bool(r6) and not Path(r6["TMPDIR"]).exists(), r6)
    finally:
        for pid in pids:
            for kill in (_os_mod.killpg, _os_mod.kill):
                try:
                    kill(pid, 9)
                except OSError:
                    pass
        _os_mod.environ["PATH"] = saved_path
        tempfile.tempdir = saved_td
        if saved_env is None:
            _os_mod.environ.pop("TMPDIR", None)
        else:
            _os_mod.environ["TMPDIR"] = saved_env


def t_dotnet_child_tmpdir_sarif_outer_timeout():
    """[代碼審 code-CSharp問題單輸出批 r2 H2] dotnet-sarif 被外層 _kill_run 逾時(整個群組 SIGKILL)時,它自己的 finally 不跑;
    外層要認得 dotnet-sarif 命令、一樣給專屬暫存目錄並在收尾整棵刪,裡面 dotnet-sarif 再開的暫存目錄就落在那棵底下一起刪掉。
    走真的 _kill_run 逾時路徑:假 dotnet 睡 30 秒、TMPDIR 指私有目錄,4 秒後外層逾時。判準:私有目錄裡不剩 lumos-dotnet-tmp-*。
    翻紅釘:外層不認 dotnet-sarif → 留下 dotnet-sarif 開的那個目錄、紅;helper 判斷照舊不把 dotnet-sarif 當成會叫 dotnet 的命令本身(上一支測試守)。"""
    import shlex
    import time as _t
    m = _lng_module()
    bindir, rec, priv = _dnt_setup()
    saved_path, saved_td, saved_env = _os_mod.environ.get("PATH", ""), tempfile.tempdir, _os_mod.environ.get("TMPDIR")
    _os_mod.environ["PATH"] = f"{bindir}{_os_mod.pathsep}{saved_path}"
    _os_mod.environ["TMPDIR"] = str(priv)
    _os_mod.environ["FAKE_DNT_SLEEP"] = "30"
    tempfile.tempdir = str(priv)
    out_dir = Path(tempfile.mkdtemp(prefix="gctl-dnt-out-", dir=str(bindir.parent)))
    pid = None
    try:
        cmd = f"( {shlex.quote(sys.executable)} {shlex.quote(GRAPHCTL)} dotnet-sarif --project App.sln --out-dir {shlex.quote(str(out_dir))} ) </dev/null"
        rc, _tail, _el, to = m._kill_run(cmd, str(priv), 8, nowatch=False)
        rows = _dnt_recs(rec)
        if rows:
            pid = rows[-1]["pid"]
        check("★前置★ 外層逾時、裡面的假 dotnet build 有被叫到", rc is None and to is True and rows and rows[-1]["argv"][:1] == ["build"], (rc, to, rows[-1:]))
        _t.sleep(0.3)
        left = sorted(x for x in _os_mod.listdir(priv) if x.startswith("lumos-dotnet-tmp-"))
        check("外層逾時後私有暫存區不剩 lumos-dotnet-tmp-*(含 dotnet-sarif 自己開的那個)", left == [], (left, rows[-1:]))
        got = {}
        for x in ("py lumos dotnet-sarif --project a", "lumos dotnet-sarif", "dotnet-sarifx", "my-dotnet-sarif", "cat dotnet-sarif.txt", "echo hi"):
            t = m._dotnet_child_tmp(x)
            got[x] = t is not None
            m._dotnet_child_tmp_drop(t)
        check("判斷:整詞 dotnet-sarif 算;dotnet-sarifx、my-dotnet-sarif、dotnet-sarif.txt、不相干的命令不算",
              got == {"py lumos dotnet-sarif --project a": True, "lumos dotnet-sarif": True, "dotnet-sarifx": False, "my-dotnet-sarif": False,
                      "cat dotnet-sarif.txt": False, "echo hi": False}, got)
    finally:
        _os_mod.environ.pop("FAKE_DNT_SLEEP", None)
        if pid:
            for kill in (_os_mod.killpg, _os_mod.kill):
                try:
                    kill(pid, 9)
                except OSError:
                    pass
        _os_mod.environ["PATH"] = saved_path
        tempfile.tempdir = saved_td
        if saved_env is None:
            _os_mod.environ.pop("TMPDIR", None)
        else:
            _os_mod.environ["TMPDIR"] = saved_env


def t_evidence_pack_force_kills_before_reap():
    """[代碼審 code-CSharp問題單輸出批 r2 H3] 第二個中斷訊號強制結束(_situation_rule_force_exit 加證據包的 on_force 回呼):
    要先收掉 _KILL_RUN_LIVE 裡還在跑的程序群組(整專案命令的建置),再刪 borrowed_dirs 的暫存資料夾——照 _lint_wt_reap 寫明的「先收工具、再刪暫存」;
    程序還活著時先刪,它可能接著往裡面寫。新增告警閘登記表裡的工具群組一樣先收。判準:記下收群組與刪暫存的先後,刪暫存在所有收群組之後。
    翻紅釘:照舊先叫回呼(回呼裡刪暫存)、之後才收 _KILL_RUN_LIVE → 紅。"""
    import types as _ty
    m = _lng_module()
    log = []
    live = _ty.SimpleNamespace(pid=999991, name="kill-run")
    tool = _ty.SimpleNamespace(pid=999992, name="lint-tool")
    saved = (m._kill_proc_group, m._lint_wt_reap_borrowed, m.os._exit, m._situation_rule_stderr)
    m._kill_proc_group = lambda proc: log.append(("kill", proc.name))
    real_reap = saved[1]
    m._lint_wt_reap_borrowed = lambda reg: (log.append(("reap", None)), real_reap(reg))

    class _Exit(BaseException):
        pass

    def _fake_exit(rc):
        raise _Exit(rc)
    m.os._exit = _fake_exit
    m._situation_rule_stderr = lambda s: None
    d = Path(tempfile.mkdtemp(prefix="gctl-epf-"))
    m._lint_wt_begin(None, handler=False)
    m._LINT_WT_REG["procs"][tool.pid] = tool
    m._LINT_WT_REG["borrowed_dirs"].add(str(d))
    m._KILL_RUN_LIVE[live.pid] = live
    try:
        st = _ty.SimpleNamespace(on_force=m._evidence_pack_on_force, lock=None, force_msg="x", force_rc=2)
        try:
            m._situation_rule_force_exit(st)
        except _Exit:
            pass
    finally:
        m._KILL_RUN_LIVE.pop(live.pid, None)
        m._kill_proc_group, m._lint_wt_reap_borrowed, m.os._exit, m._situation_rule_stderr = saved
        m._LINT_WT_REG["procs"].clear()
        m._lint_wt_end(handler=False)
    reap_at = [i for i, e in enumerate(log) if e[0] == "reap"]
    kills = [i for i, e in enumerate(log) if e[0] == "kill"]
    check("★前置★ 兩種程序群組都收了、暫存刪了一次、資料夾不在", ("kill", "kill-run") in log and ("kill", "lint-tool") in log and len(reap_at) == 1 and not d.exists(), log)
    check("刪暫存在收掉所有程序群組之後(_KILL_RUN_LIVE 先收)", reap_at and kills and max(kills) < reap_at[0], log)


def _hon2_lint_new(root, rng):
    r = subprocess.run([sys.executable, GRAPHCTL, "lint-new", "--diff", rng, "--repo", str(root)], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=300)
    return r.returncode, r.stdout + r.stderr


def t_lint_new_says_cs_tests_not_compared():
    """[Issues/CSharp測試被動手腳新增告警閘回乾淨也不講沒比過] 新增告警閘把作弊比對算在裡面,但作弊比對只認 Kotlin/Java:
    只改 C# 測試檔的範圍跑 lint-new,不論是乾淨(有整專案宣告、全部涵蓋)還是沒宣告檢查工具,輸出都要有「作弊比對只看 Kotlin/Java 與有測試屬性的 C# 測試檔,沒比過它們」那句並列出檔名(那支 .cs 用自訂屬性,不是測試屬性);
    rc 照舊(乾淨 0、沒宣告 0)。只改 .kt 測試檔的 Kotlin 專案不唸。判準來源:單子〈什麼條件算修好〉(重現:回「沒有新增的告警」rc 0、沒有那句)。
    翻紅釘:lint-new 不叫共用判斷 → 前兩條紅;判斷寫成恆唸 → Kotlin 那條紅。"""
    tfile = "X.Tests/FooTests.cs"
    root, base, head, _cmd, _log = _csg_case({".lumos/config.json": '{"test_profile": "csharp-xunit"}', tfile: _HONEST_T0},
                                             {tfile: _HONEST_T1.replace("[Fact]", "[Fact(Skip = \"x\")]")})
    rc, out = _hon2_lint_new(root, f"{base}..{head}")
    ln = _honest_line(out, "作弊比對只看")
    check("★前置★ 整專案宣告涵蓋了那支檔,新增告警閘乾淨、rc 0", rc == 0 and "狀態 clean" in out, f"rc={rc}\n{out[-800:]}")
    check("乾淨出口:印「提醒:」開頭、含「1 支 .cs 測試檔」與「作弊比對只看 Kotlin/Java 與有測試屬性的 C# 測試檔」,下面列出那支檔",
          ln.startswith("提醒:") and "1 支 .cs 測試檔" in ln and "作弊比對只看 Kotlin/Java 與有測試屬性的 C# 測試檔" in ln and f"  {tfile}(測試檔)" in out.splitlines(), out[-800:])
    root2 = _sit_repo({tfile: _HONEST_T0, "X/Calc.cs": "public class Calc {}\n"}, {tfile: _HONEST_T1}, config=_HONEST_CSX)
    rc2, out2 = _hon2_lint_new(root2, "HEAD~1..HEAD")
    check("沒宣告檢查工具(no-config):照樣唸「作弊比對只看 Kotlin/Java 與有測試屬性的 C# 測試檔」、rc 照舊 0",
          rc2 == 0 and "no-config" in out2 and "作弊比對只看 Kotlin/Java 與有測試屬性的 C# 測試檔" in _honest_line(out2, "作弊比對只看"), f"rc={rc2}\n{out2[-800:]}")
    root3 = _sit_repo({_TQG_T: _tqg_kt("    @Test\n    fun a() { assertEquals(1, f()) }\n")},
                      {_TQG_T: _tqg_kt("    @Test\n    fun a() { assertEquals(2, f()) }\n")}, config={"test_profile": "kotlin-junit"})
    rc3, out3 = _hon2_lint_new(root3, "HEAD~1..HEAD")
    check("只改 .kt 測試檔的 Kotlin 專案:不出現「沒比過」", "沒比過" not in out3, f"rc={rc3}\n{out3[-800:]}")


def t_code_loop_block_still_says_unseen():
    """[Issues/CSharp測試被動手腳新增告警閘回乾淨也不講沒比過] 推送判定被別的閘擋下時,「這個分支改到、沒被看過的檔」那行照樣印(原本只有放行時算、
    放行時印,擋下那條路整段不印);放行小結裡新增告警閘沒宣告檢查工具(no-config)時補一行「提醒:」開頭的說明(原本整行不印),
    而且那行穿得過推送前掛鉤放行時的轉印樣式。判準來源:單子〈什麼條件算修好〉後兩條。
    翻紅釘:收尾只在放行時算 → 擋下那條紅;擋下訊息後不印 → 擋下那條紅;no-config 照舊不印 → 小結那條紅。"""
    import re as _re
    m = _load_lumos_inproc()
    root, commit, mb = _honest_gate()
    h = commit({_HONEST_T: _HONEST_T0})
    real = m._codeloop_pitfalls_tier
    m._codeloop_pitfalls_tier = lambda *a, **k: ({"tier": "high", "findings": []}, "high", None)
    try:
        out = _tqg_say(lambda: m.cmd_code_loop("check", repo=str(root), diff_range=f"{mb}..{h}", at_sha=h, marker_branch="feat"))
        v = getattr(m._codeloop_guard_verdict, "last_unseen", None)
    finally:
        m._codeloop_pitfalls_tier = real
    check("★前置★ 高風險、沒有審查留痕 → 擋下", "BLOCKED" in out or "擋下" in out, out[-800:])
    ln = _honest_line(out, "沒被看過")
    check("擋下那條路也算、也印沒看提醒行(含作弊比對 .cs)", v and v.get("cells", {}).get("guard") and ln.startswith("提醒:") and "作弊比對 1 支 .cs" in ln,
          (v, out[-800:]))
    say = _tqg_say(m._cl_say_lint_ok, {"status": "no-config", "reason": "沒宣告"})
    hook = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    fwd = _re.search(r"^_cl_ok_forward_re='([^']*)'", hook, _re.M)
    check("★前置★ 從掛鉤檔讀到放行轉印樣式", fwd is not None, "")
    lines = [x for x in say.splitlines() if x.strip()]
    check("放行小結:沒宣告檢查工具時印一行「提醒:」開頭、講沒宣告所以沒檢查,穿得過掛鉤的轉印樣式",
          len(lines) == 1 and lines[0].strip().startswith("提醒:") and "沒宣告" in lines[0] and _re.search(fwd.group(1), lines[0]) is not None, say)


def t_doctor_ci_capped_for_prepush():
    """[Issues/推送輸出被健檢全列洗版] 「結束碼照 CI」與「要不要全列」拆開:doctor --ci --capped 每個軟段只列前三條加一行「另 N 條」,
    結束碼與 doctor --ci 一樣;doctor --ci 不帶 --capped 照舊全列(CI 日誌要完整,ci.yml 跑的就是這條);推送前掛鉤帶 --capped,
    一律帶(不再讀 lumos 原文探旗標,Projects/拆掉推送掛鉤配舊版lumos的相容_計劃〈範圍〉4)。判準來源:單子〈什麼條件算修好〉(健檢段的行數有上限)。
    翻紅釘:--capped 沒接到收斂 → 第一條紅;把 --ci 改成不全列 → 第二條紅;掛鉤沒帶 → 掛鉤那條紅。"""
    import re as _re
    v = mkvault()
    for i in range(6):
        write(v, f"Systems/S{i}.md", "type: system\nstatus: doing\nsummary: |-\n  KEY:x", body=f"# S{i}\n")
    sect = lambda out: out[out.index("[S]"):out.index("[E1]")] if "[S]" in out and "[E1]" in out else out
    rc = subprocess.run([sys.executable, GRAPHCTL, "doctor", "--ci", "--capped"], cwd=str(v), capture_output=True, text=True, timeout=300)
    rf = subprocess.run([sys.executable, GRAPHCTL, "doctor", "--ci"], cwd=str(v), capture_output=True, text=True, timeout=300)
    check("--ci --capped:軟段只列 3 條、印「另 3 條」", sect(rc.stdout).count("• Systems/S") == 3 and "另 3 條" in sect(rc.stdout), sect(rc.stdout)[-800:])
    check("--ci 不帶 --capped:照舊全列 6 條(CI 日誌要完整)", sect(rf.stdout).count("• Systems/S") == 6, sect(rf.stdout)[-800:])
    check("兩種的結束碼一樣(收斂只動印法、不動判定)", rc.returncode == rf.returncode, (rc.returncode, rf.returncode))
    hook = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    check("推送前掛鉤:健檢參數一律帶 --capped、沒有讀 lumos 原文的探針",
          "_DOCTOR_ARGS=(doctor --ci --capped)" in hook and not _re.search(r"grep[^\n]*--capped", hook), "")


def t_lint_new_both_sides_build_failed_says_so():
    """[Issues/新增告警閘兩版都建置失敗時只說沒檢查到] 改動前、現在兩版都帶同一個還原錯誤(建置失敗,錯誤互相抵掉),改到的檔沒被涵蓋:
    沒檢查那行要講出是建置失敗、帶那條建置錯誤(規則代號與訊息)與命令輸出的最後一行;--json 的 unchecked_kind 是 failed(沒能檢查),不是 deliberate(刻意不查)。
    對照:兩邊都沒有建置錯誤、只是編法沒涵蓋那支檔 → 照舊 deliberate、不講建置失敗;只有改動前那版建置失敗 → 不講「現在那一版建置失敗」。
    判準來源:單子〈什麼條件算修好〉與 2026-12-15 用 .NET 9 重現(前一提交加不存在的套件 → NU1101、rc 3、deliberate)。
    翻紅釘:不看建置錯誤 → 第一、二條紅;一律標 failed → 對照那條紅;看錯邊 → 只有改動前那條紅。"""
    import json as _j
    cs = "App/Class1.cs"
    err = {"file": "App/App.csproj", "rule": "NU1101", "level": "error", "message": "Unable to find package No.Such.Pkg \x1b[31m"}

    def case(both=None, base=None):
        return _csg_case({cs: "class A {}\n", "App/App.csproj": "<Project/>\n"}, {cs: "class A { }\n"},
                         both=dict({"uncover": [cs], "stderr": "error NU1101: restore failed"}, **(both or {})), base=base or {})

    def run(root, base, head):
        r = subprocess.run([sys.executable, GRAPHCTL, "lint-new", "--diff", f"{base}..{head}", "--repo", str(root), "--json"],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
        lines = r.stdout.splitlines()
        return r.returncode, "\n".join(lines[:-1]) + r.stderr, (_j.loads(lines[-1]) if lines and lines[-1].startswith("{") else {})
    root, base, head, _c, _l = case(both={"extra": [err]})
    rc, text, js = run(root, base, head)
    unc = js.get("uncovered") or [{}]
    check("★前置★ 兩版同一條建置錯誤抵掉、改到的檔沒被涵蓋 → rc 3 not-checked", rc == 3 and js.get("status") == "not-checked", f"rc={rc}\n{text[-800:]}")
    check("沒檢查那行講出現在那一版建置失敗、帶 NU1101 與訊息、帶命令輸出最後一行,控制字元經跳脫",
          "建置失敗" in text and "NU1101" in text and "Unable to find package" in text and "restore failed" in text and "\x1b" not in text,
          text[-1200:])
    check("--json:unchecked_kind 是 failed、uncovered 的原因帶建置錯誤、控制字元已跳脫", js.get("unchecked_kind") == "failed" and "NU1101" in str(unc[0].get("why"))
          and "\x1b" not in str(unc[0].get("why")), js)
    root2, base2, head2, _c2, _l2 = case(both={"extra": [dict(err, level="warning", rule="NU1603", noloc=True)]})
    rc2, text2, js2 = run(root2, base2, head2)
    check("對照:兩邊只有 warning 級(不是建置錯誤)、只是沒涵蓋 → 照舊 deliberate、不講建置失敗",
          rc2 == 3 and js2.get("unchecked_kind") == "deliberate" and "建置失敗" not in text2, f"rc={rc2}\n{text2[-800:]}\n{js2}")
    root3, base3, head3, _c3, _l3 = case(base={"extra": [err]})
    rc3, text3, js3 = run(root3, base3, head3)
    check("只有改動前那版建置失敗:不講「現在那一版建置失敗」", "現在那一版建置失敗" not in text3, f"rc={rc3}\n{text3[-800:]}\n{js3}")


# ── 寫不出測試時跳出工具建議(Projects/寫不出測試時跳出工具建議_計劃)──
_TIH_DATA_REL = "scripts/templates/test-tools.md"
_TIH_NOTE_REL = "docs/lumos-toolchain-knowledge/Projects/寫不出測試時的測試基礎設施工具_調研.md"
_TIH_MIN = """# SPDX-License-Identifier: MIT
<!-- 說明 -->
=== meta
checked: 2026-12-14
note: Projects/某_調研

=== stack kotlin
label: Kotlin/Android
exts: .kt
build: build.gradle.kts

=== situation kotlin ui
label: 畫面層沒有測試
when: @Composable | setContent

=== tool kotlin ui robo
name: 羅伯
have: org.robolectric:robolectric
solves: 解畫面
cost: 兩個相依
pitfall: 有坑
avoid: 別亂用
doc: https://example.com/robo

=== tool kotlin ui hand
name: 手寫
solves: 解別的
cost: 不用裝
pitfall: 沒有
avoid: 無
doc: https://example.com/hand
"""


def _tih_real():
    return (Path(GRAPHCTL).resolve().parents[1] / _TIH_DATA_REL).read_text(encoding="utf-8")


def _tih_repo(files):
    """臨時 git repo:files({路徑: 內容})全部提交 → 根目錄。"""
    root = Path(tempfile.mkdtemp(prefix="gctl-tih-"))
    _git_init_commit(root)
    for rel, txt in files.items():
        q = root / rel
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_bytes(txt if isinstance(txt, bytes) else txt.encode("utf-8"))
    subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "files"], cwd=root, capture_output=True)
    return root


def _tih_cli(root, *args, env=None):
    e = dict(_os_mod.environ)
    e.update(env or {})
    return subprocess.run([sys.executable, GRAPHCTL, "test-tools", *args], cwd=root, capture_output=True, text=True, env=e, stdin=subprocess.DEVNULL, timeout=60)


def t_test_tools_data_format():
    """[S1] 建議表的讀法:塊頭看不懂、工具少必有鍵、代號重複、工具指到沒宣告的情境、網址不是 https、查證日期不是日期 → 回原因、不給資料;
    隨工具附的那一份讀得起來、每個工具必有鍵齊、列在隨工具複製的清單裡。判準來源:計劃〈範圍〉1 與建議表檔頭的格式說明。
    翻紅釘:拿掉必有鍵檢查 → 少 cost 那條紅;拿掉重複檢查 → 重複那條紅;不驗網址 → http 那條紅;沒登記複製清單 → 最後一條紅。"""
    m = _load_lumos_inproc()
    data, why = m._test_tools_parse(_TIH_MIN)
    check("S1 ★對照★ 最小的一份讀得起來", why is None and data is not None and list(data["stacks"]) == ["kotlin"]
          and [x["id"] for x in data["stacks"]["kotlin"]["situations"]["ui"]["tools"]] == ["robo", "hand"], str(why))
    check("S1 欄位照表:when 與 have 用直線切開、不用裝的工具 have 是空的",
          data is not None and data["stacks"]["kotlin"]["situations"]["ui"]["when"] == ["@Composable", "setContent"]
          and data["stacks"]["kotlin"]["situations"]["ui"]["tools"][0]["have"] == ["org.robolectric:robolectric"]
          and data["stacks"]["kotlin"]["situations"]["ui"]["tools"][1]["have"] == [] and data["checked"] == "2026-12-14"
          and data["note"] == "Projects/某_調研", str(data)[:300])
    bad = (("塊頭看不懂", _TIH_MIN.replace("=== tool kotlin ui hand", "=== tools kotlin ui hand"), "塊頭"),
           ("工具少 cost", _TIH_MIN.replace("cost: 兩個相依\n", ""), "cost"),
           ("工具代號重複", _TIH_MIN.replace("=== tool kotlin ui hand", "=== tool kotlin ui robo"), "重複"),
           ("工具指到沒宣告的情境", _TIH_MIN.replace("=== tool kotlin ui hand", "=== tool kotlin db hand"), "db"),
           ("工具指到沒宣告的棧", _TIH_MIN.replace("=== tool kotlin ui hand", "=== tool swift ui hand"), "swift"),
           ("網址不是 https", _TIH_MIN.replace("https://example.com/hand", "http://example.com/hand"), "https"),
           ("查證日期不是日期", _TIH_MIN.replace("checked: 2026-12-14", "checked: 去年"), "checked"),
           ("查證日期是不存在的日子", _TIH_MIN.replace("checked: 2026-12-14", "checked: 2026-02-30"), "checked"),
           ("沒有 meta", _TIH_MIN.replace("=== meta\nchecked: 2026-12-14\nnote: Projects/某_調研\n", ""), "meta"),
           ("情境沒有 when", _TIH_MIN.replace("when: @Composable | setContent\n", ""), "when"),
           ("情境底下沒有工具", _TIH_MIN.split("=== tool")[0], "沒有工具"),
           ("同一個鍵寫兩次", _TIH_MIN.replace("solves: 解畫面\n", "solves: 解畫面\nsolves: 再一次\n"), "solves"),
           ("不認得的鍵", _TIH_MIN.replace("solves: 解畫面\n", "solves: 解畫面\nprice: 貴\n"), "price"),
           ("代號有大寫", _TIH_MIN.replace("=== tool kotlin ui hand", "=== tool kotlin ui Hand"), "代號"),
           ("情境的 when 只有分隔線", _TIH_MIN.replace("when: @Composable | setContent\n", "when: |\n"), "when 是空的"),
           ("棧宣告兩次", _TIH_MIN + "\n=== stack kotlin\nlabel: 又一個\nexts: .kt\nbuild: build.gradle\n", "棧代號重複"),
           ("情境宣告兩次", _TIH_MIN + "\n=== situation kotlin ui\nlabel: 又一個\nwhen: x\n", "情境代號重複"),
           ("meta 有兩塊", _TIH_MIN + "\n=== meta\nchecked: 2026-12-14\nnote: Projects/某_調研\n", "剛好一個 meta"),
           ("只有 meta、沒有任何棧", _TIH_MIN.split("=== stack")[0], "沒有任何 stack"),
           ("have 跟 install 都寫", _TIH_MIN.replace("have: org.robolectric:robolectric\n", "have: org.robolectric:robolectric\ninstall: 另外裝\n"), "擇一"),
           ("空的一份", "", "meta"))
    for label, text, word in bad:
        d2, w2 = m._test_tools_parse(text)
        check(f"S1 {label} → 回原因(提到 {word})、不給資料", d2 is None and isinstance(w2, str) and word in w2, f"{d2 is None} {w2}")
    real, why = m._test_tools_parse(_tih_real())
    check("S1 隨工具附的那一份讀得起來", why is None and real is not None, str(why))
    if real is not None:
        tools = [(s, q, x) for s, st in real["stacks"].items() for q, sit in st["situations"].items() for x in sit["tools"]]
        check("S1 隨附的那一份:Kotlin 與 C# 兩個棧、每個情境至少一個工具", sorted(real["stacks"]) == ["csharp", "kotlin"] and len(tools) >= 15, str(len(tools)))
        check("S1 隨附的那一份:每個工具必有鍵都有字、網址是 https",
              all(all(x[k].strip() for k in ("name", "solves", "cost", "pitfall", "avoid")) and x["doc"].startswith("https://") for _s, _q, x in tools), "")
        check("S1 隨附的那一份:每個情境至少一個要裝的工具(不然「缺這類工具」永遠不成立)",
              all(any(x["have"] for x in sit["tools"]) for st in real["stacks"].values() for sit in st["situations"].values()), "")
    check("S1 建議表列在隨工具複製的清單裡", _TIH_DATA_REL in list(getattr(m, "_VENDORED_ALL", [])), "")
    if real is not None:
        by = {(s, q, x["id"]): x for s, st in real["stacks"].items() for q, sit in st["situations"].items() for x in sit["tools"]}
        check("S1 隨附的那一份:Maestro 標成要另外裝(不寫 have,建置檔認不到)、Room 記憶體資料庫是不用裝的做法",
              by[("kotlin", "ui", "maestro")]["install"] and not by[("kotlin", "ui", "maestro")]["have"]
              and not by[("kotlin", "db", "room-inmemory")]["have"] and not by[("kotlin", "db", "room-inmemory")]["install"], "")
    loaded, why = m._test_tools_load()
    check("S1 不給路徑時讀的是 lumos 旁邊 templates 裡那一份", why is None and loaded == real, str(why))
    tmp = Path(tempfile.mkdtemp(prefix="gctl-tih-"))
    try:
        d3, w3 = m._test_tools_load(tmp / "nope.md")
        check("S1 檔不在 → 回原因、不給資料", d3 is None and isinstance(w3, str) and w3, str(w3))
        (tmp / "bad.md").write_bytes(b"\xff\xfe=== meta\n")
        d4, w4 = m._test_tools_load(tmp / "bad.md")
        check("S1 不是 UTF-8 → 回原因、不給資料", d4 is None and isinstance(w4, str) and w4, str(w4))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("  ✓ t_test_tools_data_format")


_TIH_SCREEN = "package x\n\nimport androidx.compose.runtime.Composable\n\n@Composable\nfun Setting() {\n}\n"
_TIH_GRADLE_BARE = 'dependencies {\n    testImplementation("junit:junit:4.13.2")\n}\n'
_TIH_GRADLE_ROBO = 'dependencies {\n    testImplementation("junit:junit:4.13.2")\n    testImplementation("org.robolectric:robolectric:4.18.1")\n}\n'


def t_test_tools_cmd_file():
    """[S2] lumos test-tools --file:Kotlin 檔內文有 Compose 畫面字樣、建置檔沒有 Robolectric → 印畫面層情境與那個工具的名稱、解什麼、成本、坑、
    不該用、文件網址、標「專案還沒有」;建置檔有 → 標「專案已經有」;不用裝的工具標「不用裝」。判準來源:計劃〈範圍〉2 與隨附建議表 kotlin ui 那幾塊的原文。
    翻紅釘:不讀建置檔 → 「已經有」那條紅;--file 不篩情境(印全部)→ 「沒有 C# 情境」那條紅;漏印任一欄 → 第二條紅。"""
    m = _load_lumos_inproc()
    real, _w = m._test_tools_parse(_tih_real())
    robo = next(x for x in real["stacks"]["kotlin"]["situations"]["ui"]["tools"] if x["id"] == "robolectric-compose")
    roots = []
    try:
        root = _tih_repo({"app/src/main/java/x/Setting.kt": _TIH_SCREEN, "app/build.gradle.kts": _TIH_GRADLE_BARE})
        roots.append(root)
        r = _tih_cli(root, "--file", "app/src/main/java/x/Setting.kt")
        out = r.stdout
        check("S2 rc 0、印棧與畫面層情境", r.returncode == 0 and "Kotlin/Android" in out and real["stacks"]["kotlin"]["situations"]["ui"]["label"] in out,
              f"{r.returncode}\n{out[-600:]}\n{r.stderr[-300:]}")
        check("S2 Robolectric 那個工具的名稱、解什麼、成本、坑、不該用、文件網址都印了",
              all(robo[k] in out for k in ("name", "solves", "cost", "pitfall", "avoid", "doc")), out[:1200])
        blk = out.split(robo["name"], 1)[1].split("\n")[0] if robo["name"] in out else ""
        check("S2 建置檔沒有 Robolectric → 那一行標「專案還沒有」", "專案還沒有" in blk and "專案已經有" not in blk, blk)
        check("S2 只印這支檔認到的情境:沒有 C# 的、沒有 Kotlin 資料庫那個情境",
              "C#/.NET" not in out and real["stacks"]["kotlin"]["situations"]["db"]["label"] not in out, out[:600])
        check("S2 結尾印查證日期與調研筆記節點", real["checked"] in out and real["note"] in out, out[-400:])
        check("S2 完整說明也講要裝先讓人同意", "先列出來、人同意才裝" in out, out[-400:])
        root2 = _tih_repo({"app/src/main/java/x/Setting.kt": _TIH_SCREEN, "app/build.gradle.kts": _TIH_GRADLE_ROBO})
        roots.append(root2)
        r2 = _tih_cli(root2, "--file", "app/src/main/java/x/Setting.kt")
        blk2 = r2.stdout.split(robo["name"], 1)[1].split("\n")[0] if robo["name"] in r2.stdout else ""
        check("S2 建置檔有 Robolectric → 標「專案已經有」", r2.returncode == 0 and "專案已經有" in blk2 and "專案還沒有" not in blk2, blk2 + r2.stderr[-200:])
        r3 = _tih_cli(root, "--stack", "kotlin", "--situation", "fake-data")
        hand = next(x for x in real["stacks"]["kotlin"]["situations"]["fake-data"]["tools"] if x["id"] == "hand-fake")
        blk3 = r3.stdout.split(hand["name"], 1)[1].split("\n")[0] if hand["name"] in r3.stdout else ""
        check("S2 --stack 與 --situation 直接指定;不用裝的工具標「不用裝」", r3.returncode == 0 and "不用裝" in blk3, r3.stdout[:500] + r3.stderr[-200:])
        r4 = _tih_cli(root)
        check("S2 不帶參數:認到專案有 Kotlin、印它的每個情境,不印專案沒有的 C#",
              r4.returncode == 0 and all(s["label"] in r4.stdout for s in real["stacks"]["kotlin"]["situations"].values()) and "C#/.NET" not in r4.stdout,
              r4.stdout[:400] + r4.stderr[-200:])
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)
    print("  ✓ t_test_tools_cmd_file")


def t_test_tools_cmd_edges():
    """[S3] 建議表讀不了 → rc 2 講原因;指定的檔認不到任何情境 → rc 0 講明沒有認到;查證日期超過 365 天 → 多印一行可能過期的提醒(剛好 365 天不印)。
    判準來源:計劃〈範圍〉2。翻紅釘:讀不了照樣回 0 → 第一條紅;過期判成 >= → 剛好 365 天那條紅;不印提醒 → 366 天那條紅。"""
    import io, contextlib
    import datetime as _dt
    m = _load_lumos_inproc()
    roots = []
    try:
        root = _tih_repo({"a/Plain.kt": "package x\n\nclass Plain\n", "a/Setting.kt": _TIH_SCREEN, "app/build.gradle.kts": _TIH_GRADLE_BARE,
                          "notes.txt": "x\n"})
        roots.append(root)
        r = _tih_cli(root, "--file", "a/Plain.kt")
        check("S3 檔認不到任何情境 → rc 0、講明沒有認到", r.returncode == 0 and "沒有認到" in r.stdout, r.stdout[-300:] + r.stderr[-200:])
        r = _tih_cli(root, "--file", "notes.txt")
        check("S3 副檔名不屬於任何棧 → rc 0、講明沒有認到", r.returncode == 0 and "沒有認到" in r.stdout, r.stdout[-300:] + r.stderr[-200:])
        r = _tih_cli(root, "--file", "a/Nope.kt")
        check("S3 檔不存在 → rc 2、講哪一支", r.returncode == 2 and "a/Nope.kt" in r.stderr, r.stdout[-200:] + r.stderr[-300:])
        r = _tih_cli(root, "--stack", "kotlin", "--situation", "nope")
        check("S3 指定的情境不在表裡 → rc 2、列出這個棧有哪些情境", r.returncode == 2 and "viewmodel" in r.stderr, r.stderr[-300:])
        r = _tih_cli(root, "--situation", "ui")
        check("S3 只給 --situation 不給 --stack → rc 2", r.returncode == 2 and "--stack" in r.stderr, r.stderr[-300:])
        r = _tih_cli(root, "--file", "a/Setting.kt", "--stack", "kotlin")
        check("S3 --file 跟 --stack 一起給 → rc 2、講擇一、不印建議", r.returncode == 2 and "擇一" in r.stderr and not r.stdout.strip(), r.stdout[-200:] + r.stderr[-300:])
        r = _tih_cli(root, "--stack", "swift")
        check("S3 指定的棧不在表裡 → rc 2、列出表裡有哪些棧", r.returncode == 2 and "kotlin" in r.stderr and "csharp" in r.stderr, r.stderr[-300:])
        # 讀不了與過期:在程序內把讀法換掉(產品碼沒有換資料檔路徑的開關)
        real_load = m._test_tools_load
        buf, err = io.StringIO(), io.StringIO()
        m._test_tools_load = lambda path=None: (None, "第 3 行:塊頭看不懂")
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
                rc = m.cmd_test_tools(files=["a/Setting.kt"], repo=str(root))
        finally:
            m._test_tools_load = real_load
        check("S3 建議表讀不了 → rc 2、講原因、標準輸出不印建議", rc == 2 and "塊頭看不懂" in err.getvalue() and not buf.getvalue().strip(),
              f"{rc} {err.getvalue()[-200:]} {buf.getvalue()[:100]}")
        data, _w = m._test_tools_parse(_tih_real())
        day = _dt.date.fromisoformat(data["checked"])
        for label, delta, want in (("剛好 365 天", 365, False), ("366 天", 366, True), ("當天", 0, False)):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                rc = m.cmd_test_tools(files=["a/Setting.kt"], repo=str(root), today=day + _dt.timedelta(days=delta))
            check(f"S3 查證後 {label} → {'印' if want else '不印'}可能過期的提醒", rc == 0 and ("可能過期" in buf.getvalue()) is want, buf.getvalue()[-300:])
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)
    print("  ✓ t_test_tools_cmd_edges")


_TIH_VM_IMPORT = "import androidx.lifecycle.viewModelScope\n"
_TIH_VM_LOC = _CHOICE_MAIN + ":6"   # 多一行 import,改動的那一行從第 5 行變第 6 行
_TIH_GRADLE_CORO = 'dependencies {\n    testImplementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.11.0")\n}\n'


def t_test_tools_choice_kill_hint():
    """[S4] choice-kill 結尾:有存活、存活的檔內文有 ViewModel 與協程的字樣、建置檔沒有協程測試工具 → 存活清單之後印那個情境的短建議(情境名、
    優先建議的工具名、看完整說明的指令、調研筆記節點),rc 跟關掉時相同;建置檔已經有 → 不印;LUMOS_TEST_TOOLS_HINT=0 → 不印(其他值照印)。
    判準來源:計劃〈範圍〉3 與隨附建議表 kotlin viewmodel 那幾塊的原文。
    翻紅釘:不看建置檔(一律印)→ 「已經有不印」紅;不認環境變數 → 關掉那條紅;印在存活清單之前 → 順序那條紅;建議段影響 rc → rc 那條紅。"""
    m = _load_lumos_inproc()
    real, _w = m._test_tools_parse(_tih_real())
    sit = real["stacks"]["kotlin"]["situations"]["viewmodel"]
    head = "寫不出會紅的測試時可以考慮的工具"
    roots = []

    def run(gradle, **env):
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}}, imports=_TIH_VM_IMPORT, extra={"app/build.gradle.kts": gradle})
        roots.extend([root, fake])
        return _ckc_run(root, fake, **env)
    try:
        r = run(_TIH_GRADLE_BARE)
        out = r.stdout
        check("S4 前置:這次有存活、印了存活清單", "存活與分類(" in out and ("    " + _TIH_VM_LOC) in out, f"{r.returncode}\n{out[-800:]}\n{r.stderr[-400:]}")
        check("S4 存活清單之後印短建議:標題、棧、情境名", head in out and "Kotlin/Android" in out and sit["label"] in out
              and out.index(head) > out.index("存活與分類("), out[-900:])
        tail = out.split(head, 1)[1] if head in out else ""
        check("S4 優先建議是第一個專案還沒有的工具(名稱與解什麼),其他選項列名稱",
              sit["tools"][0]["name"] in tail and sit["tools"][0]["solves"] in tail and sit["tools"][1]["name"] in tail, tail[:700])
        check("S4 講存活幾行與一個例子、看完整說明的指令、調研筆記節點、查證日期",
              "存活 1 行" in tail and _TIH_VM_LOC in tail and f"lumos test-tools --file {_CHOICE_MAIN}" in tail and real["note"] in tail and real["checked"] in tail,
              tail[:900])
        check("S4 明講只是建議、不擋不裝,要裝先讓人同意", "只是建議" in tail and "不擋" in tail and "先列出來、人同意才裝" in tail, tail[:200])
        off = run(_TIH_GRADLE_BARE, LUMOS_TEST_TOOLS_HINT="0")
        check("S4 LUMOS_TEST_TOOLS_HINT=0 → 不印,存活清單照印", head not in off.stdout and "存活與分類(" in off.stdout, off.stdout[-500:])
        check("S4 rc 跟關掉時相同(建議不影響判定;有存活是 1)", r.returncode == off.returncode == 1, f"{r.returncode} {off.returncode}")
        other = run(_TIH_GRADLE_BARE, LUMOS_TEST_TOOLS_HINT="off")
        check("S4 環境變數不是恰好 0 → 照印", head in other.stdout, other.stdout[-300:])
        have = run(_TIH_GRADLE_CORO)
        check("S4 建置檔已經有協程測試工具 → 不印,存活清單照印", head not in have.stdout and "存活與分類(" in have.stdout and have.returncode == 1,
              have.stdout[-500:] + have.stderr[-200:])
    finally:
        _ck_cleanup(*roots)
    print("  ✓ t_test_tools_choice_kill_hint")


def t_test_tools_choice_kill_parallel():
    """[S4] choice-kill 分成兩份平行跑、有存活、專案缺協程測試工具 → 建議整次只印一次,由主程序印(那一行不帶「[k/N] 」前綴),
    講的存活行數是整次的(6 行裡第 1 行被殺、存活 5 行),不是某一份的。判準來源:計劃〈範圍〉3「分份跑時只由主程序印一次」。
    翻紅釘:各份子程序也印 → 標題出現三次、紅;主程序不印 → 零次、紅。"""
    head = "寫不出會紅的測試時可以考慮的工具"
    roots = []
    try:
        proot, pfake = _ckp_repo(6, {"alphaCase": {"kill": [1]}}, imports=_TIH_VM_IMPORT, extra={"app/build.gradle.kts": _TIH_GRADLE_BARE})
        roots.extend([proot, pfake])
        par = _ck_run(proot, pfake, PYTHON_CPU_COUNT="10")
        plines = par.stdout.splitlines()
        heads = [ln for ln in plines if head in ln]
        check("S4 前置:這次真的分成兩份跑", any(ln.startswith("[1/2] ") for ln in plines) and any(ln.startswith("[2/2] ") for ln in plines),
              par.stdout[:600] + par.stderr[-300:])
        check("S4 分份平行跑 → 建議整次只印一次、由主程序印(不帶份的前綴)、算的是整次的存活行數",
              len(heads) == 1 and not heads[0].startswith("[") and "存活 5 行" in par.stdout.split(head, 1)[-1], par.stdout[-1500:])
    finally:
        _ck_cleanup(*roots)
    print("  ✓ t_test_tools_choice_kill_parallel")


def t_test_tools_registered():
    """[S3] 新頂層指令 test-tools:--help 列得到、子指令說明有三個篩選旗標、說明表有「什麼時候用」、兩份文件的指令總數跟 --help 一樣、
    子命令全覽、架構文件的指令清單、06 與兩份 README 都寫到它。判準來源:計劃〈範圍〉2、5。
    守的錯:加了指令卻漏登記一處,讀文件的人找不到它、總數對不上。翻紅釘:拿掉 argparse 註冊、HELP_WHEN、任一份文件的那一處 → 紅。"""
    import re
    import subprocess as sp
    h = sp.run([sys.executable, GRAPHCTL, "--help"], capture_output=True, text=True).stdout
    cmds = set(re.search(r"\{([a-z0-9,\-]+)\}", h).group(1).split(","))
    check("--help 的指令清單有 test-tools", "test-tools" in cmds, h[-300:])
    sub = sp.run([sys.executable, GRAPHCTL, "test-tools", "--help"], capture_output=True, text=True).stdout
    check("test-tools --help 列出三個篩選旗標", all(w in sub for w in ("--file", "--stack", "--situation")), sub[:400])
    check("說明表 HELP_WHEN 有 test-tools", bool(_load_lumos_inproc().HELP_WHEN.get("test-tools")), "")
    root = Path(GRAPHCTL).resolve().parent.parent
    arch = (root / "ARCHITECTURE.md").read_text(encoding="utf-8")
    ref = (root / "skills" / "lumos-project-notes" / "reference.md").read_text(encoding="utf-8")
    n = len(cmds)
    check("ARCHITECTURE.md 的指令總數跟 --help 一樣", f"({n} 個頂層命令)" in arch, str(n))
    check("ARCHITECTURE.md 的指令清單有 test-tools", "· test-tools ·" in arch, "")
    check("reference.md 的指令總數跟 --help 一樣", f"子命令全覽（{n} 個頂層命令" in ref, str(n))
    full = ref[ref.find("子命令全覽"):]
    check("reference.md 子命令全覽歸類裡有 test-tools", "`test-tools`" in full.split("\n", 1)[0], "")
    base = root / "skills" / "lumos-project-notes" / "commands"
    check("06 有 lumos test-tools(總目錄有字數上限,不另外寫;指令索引完整性看的是整個目錄)",
          "lumos test-tools" in (base / "06-代碼審與推送.md").read_text(encoding="utf-8"), "")
    # 2026-12-21 中文 README 改寫成精簡版,不再逐條列指令;中文的登記由 06 與架構文件守。英文版還沒改寫,照舊守
    for f in ("README.en.md",):
        check(f"{f} 寫到 lumos test-tools", "lumos test-tools --file" in (root / f).read_text(encoding="utf-8"), f)
    print("  ✓ t_test_tools_registered")


def t_test_tools_situation_rule_hint():
    """[S5] situation-rule 的殺傷力判定是存活、基準不綠、跑不出結果 → 拒絕訊息之後(標準錯誤)印被改壞那支檔的短建議,rc 2;判定是壞法編不過、
    弱證據、killed → 不印;建議表讀不了 → 只印拒絕訊息、rc 2;沒有現場(env 是 None)→ 不印、不出錯。判準來源:計劃〈範圍〉4。
    翻紅釘:不分判定一律印 → 編不過那條紅;印在拒絕訊息之前 → 順序那條紅;讀不了時丟例外 → 讀不了那條紅。"""
    import io, contextlib
    import types as _types
    m = _load_lumos_inproc()
    real, _w = m._test_tools_parse(_tih_real())
    sit = real["stacks"]["kotlin"]["situations"]["ui"]
    head = "寫不出會紅的測試時可以考慮的工具"
    root = _tih_repo({"app/src/main/java/x/Setting.kt": _TIH_SCREEN, "app/build.gradle.kts": _TIH_GRADLE_BARE,
                      ".lumos/config.json": '{"test_profile": "kotlin-junit", "test": {"run_cmd": "true {method}"}}',
                      "docs/t-knowledge/Projects/x.md": "---\ntype: project\n---\n# x\n"})
    env = _types.SimpleNamespace(vault=root / "docs" / "t-knowledge")
    real_kill, real_load = m.cmd_guard_kill, m._test_tools_load

    def once(row, e=env):
        def fake(_env, _node, recipes_override=None, result_out=None, **kw):
            result_out["rows"] = [row] if row is not None else []
        m.cmd_guard_kill = fake
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                got = m._situation_rule_kill(e, "Projects/x.md", "S1", "tCase", "app/src/main/java/x/Setting.kt", "a", "b", 5.0)
        finally:
            m.cmd_guard_kill = real_kill
        return got, err.getvalue()
    try:
        for label, row in (("存活", {"verdict": "survived"}), ("基準不綠", {"verdict": "abort"}), ("跑不出結果", {"verdict": "error", "detail": "逾時"})):
            (r0, rc), err = once(row)
            check(f"S5 判定是{label} → rc 2、拒絕訊息之後印短建議(情境名與優先工具名)",
                  r0 is None and rc == 2 and head in err and sit["label"] in err and sit["tools"][0]["name"] in err
                  and err.index(head) > err.index("人裁只認沒有弱證據的 killed"), err[-700:])
        for label, row in (("壞法編不過", {"verdict": "killed_unattributed", "compile_error": True}),
                           ("弱證據", {"verdict": "killed", "weak": True, "weak_why": ["整組一起紅"]}),
                           ("存活但證據弱", {"verdict": "survived", "weak": True, "weak_why": ["一支都沒跑到"]}), ("沒有結果列", None)):
            (r0, rc), err = once(row)
            check(f"S5 判定是{label} → rc 2、不印短建議", r0 is None and rc == 2 and head not in err and "人裁只認沒有弱證據的 killed" in err, err[-400:])
        (r0, rc), err = once({"verdict": "killed"})
        check("S5 判定是 killed(沒有弱證據)→ 回那一列、不印", rc is None and r0 == {"verdict": "killed"} and head not in err, err[-300:])
        m._test_tools_load = lambda path=None: (None, "壞了")
        try:
            (r0, rc), err = once({"verdict": "survived"})
        finally:
            m._test_tools_load = real_load
        check("S5 建議表讀不了 → 照舊只印拒絕訊息、rc 2", r0 is None and rc == 2 and head not in err and "人裁只認沒有弱證據的 killed" in err, err[-300:])

        def boom(path=None):
            raise RuntimeError("炸")
        m._test_tools_load = boom
        try:
            (r0, rc), err = once({"verdict": "survived"})
        finally:
            m._test_tools_load = real_load
        check("S5 建議那一段自己出錯 → 不往外丟、照舊 rc 2", r0 is None and rc == 2 and head not in err, err[-300:])
        (r0, rc), err = once({"verdict": "survived"}, e=None)
        check("S5 沒有現場(env 是 None)→ 不印、不出錯、rc 2", r0 is None and rc == 2 and head not in err, err[-300:])
    finally:
        m.cmd_guard_kill, m._test_tools_load = real_kill, real_load
        shutil.rmtree(root, ignore_errors=True)
    print("  ✓ t_test_tools_situation_rule_hint")


def t_test_tools_bounds():
    """[S6] 檔名帶控制字元 → 短建議不把控制字元原樣印出;建置檔超過 200 支 → 只讀前 200 支(第 201 支裡的工具看不到);單檔超過 512 KiB → 整支不讀
    (這裡驗字樣在上限之後認不到;字樣在開頭也不認由 t_test_tools_read_limits 驗);路徑指到 repo 外或是目錄 → 不讀、不出錯。判準來源:計劃〈範圍〉3 與〈實務隱患〉的兩個上限。
    翻紅釘:不消毒 → 控制字元那條紅;不限檔數 → 第 201 支那條紅;超過上限照讀 → 512 KiB 那條紅。"""
    m = _load_lumos_inproc()
    data, _w = m._test_tools_parse(_tih_real())
    head = "寫不出會紅的測試時可以考慮的工具"
    roots = []
    try:
        evil = "app/Se\x1b[31mt\x07.kt"
        root = _tih_repo({evil: _TIH_SCREEN, "app/build.gradle.kts": _TIH_GRADLE_BARE})
        roots.append(root)
        lines = m._test_tools_brief(root, [(evil, 3)], data=data)
        text = "\n".join(lines)
        check("S6 前置:帶控制字元的檔名照樣認到畫面層", head in text and data["stacks"]["kotlin"]["situations"]["ui"]["label"] in text, text[:400])
        check("S6 短建議裡沒有原樣的控制字元", "\x1b" not in text and "\x07" not in text, repr(text[:400]))
        check("S6 上限的數字照計劃:建置檔 200 支、單檔 512 KiB", m._TEST_TOOLS_MAX_BUILD_FILES == 200 and m._TEST_TOOLS_MAX_BYTES == 512 * 1024, "")
        many = {f"m{i:03d}/build.gradle.kts": _TIH_GRADLE_BARE for i in range(200)}
        many["zz/build.gradle.kts"] = _TIH_GRADLE_ROBO   # 照路徑排序排在第 201 支
        many["app/Setting.kt"] = _TIH_SCREEN
        root2 = _tih_repo(many)
        roots.append(root2)
        text2 = "\n".join(m._test_tools_brief(root2, [("app/Setting.kt", 3)], data=data))
        check("S6 建置檔 201 支、工具只出現在第 201 支 → 看不到它(照樣當成缺、印建議),不出錯", head in text2, text2[:300])
        many.pop("m199/build.gradle.kts")
        root3 = _tih_repo(many)
        roots.append(root3)
        check("S6 ★對照★ 同一批少一支(那支變成第 200 支)→ 看得到、不印", m._test_tools_brief(root3, [("app/Setting.kt", 3)], data=data) == [], "")
        pad = "// " + "x" * 1021 + "\n"
        big = "package x\n" + pad * 512 + _TIH_SCREEN
        root4 = _tih_repo({"app/Big.kt": big, "app/Small.kt": _TIH_SCREEN, "app/build.gradle.kts": _TIH_GRADLE_BARE})
        roots.append(root4)
        check("S6 情境字樣在 512 KiB 之後 → 認不到、不印、不出錯", m._test_tools_brief(root4, [("app/Big.kt", 3)], data=data) == [], "")
        check("S6 路徑指到 repo 外、是目錄、不存在 → 不讀、不印、不出錯",
              m._test_tools_brief(root4, [("../../etc/passwd.kt", 1), ("app", 1), ("app/Nope.kt", 1), ("/etc/hosts.kt", 1)], data=data) == [], "")
        (Path(root4) / "app" / "Link.kt").symlink_to("/etc/hosts")
        check("S6 檔是指到 repo 外的連結 → 不讀", m._test_tools_brief(root4, [("app/Link.kt", 1)], data=data) == [], "")
        same = m._test_tools_brief(root4, [("app/Small.kt", 3), ("app/Small.kt", 9), ("app/Small.kt", 3)], data=data)
        check("S6 同一支檔好幾行存活 → 一個情境只印一段、行數照去重後算", "\n".join(same).count(data["stacks"]["kotlin"]["situations"]["ui"]["label"]) == 1
              and "存活 2 行" in "\n".join(same), "\n".join(same)[:400])
        check("S6 同一支檔好幾行存活 → 看完整說明的那句指令裡這支檔只寫一次", "\n".join(same).count("--file app/Small.kt") == 1, "\n".join(same)[-400:])
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)
    print("  ✓ t_test_tools_bounds")


_TIH_CS_SVC = "using Microsoft.Data.SqlClient;\n\nclass Svc {\n    void Run() {\n        using var c = new SqlConnection(\"x\");\n    }\n}\n"
_TIH_CSPROJ_BARE = '<Project Sdk="Microsoft.NET.Sdk">\n  <ItemGroup>\n    <PackageReference Include="xunit" Version="2.9.2" />\n  </ItemGroup>\n</Project>\n'
_TIH_CSPROJ_TC = _TIH_CSPROJ_BARE.replace('<PackageReference Include="xunit"', '<PackageReference Include="Testcontainers.MsSql" Version="4.17.0" />\n    <PackageReference Include="xunit"')
_TIH_CSPROJ_TC_OFF = _TIH_CSPROJ_BARE.replace('<PackageReference Include="xunit"', '<!-- <PackageReference Include="Testcontainers.MsSql" Version="4.17.0" /> -->\n    <PackageReference Include="xunit"')


def t_test_tools_project_scan():
    """[S4][S6] 認「專案已經有」的每一條路:C# 專案檔用萬用字元(*.csproj)認、have 比對不分大小寫(表裡 C# 的值帶大寫);整行註解掉與 <!-- --> 包住的相依不算;
    建置檔淺層的先讀(版本目錄檔不會被兩百支深層模組擠掉);沒讀全時完整說明多一行提醒;要另外裝的工具標成它那一句、不標「不用裝」。
    判準來源:計劃〈範圍〉2、3 與建議表檔頭的格式說明(have 不分大小寫、整行註解不算、install)。
    翻紅釘:萬用字元改成只比全名 → C# 已經有那條紅;have 比對不轉小寫 → 同一條紅;不去註解 → 註解那兩條紅;照路徑排序不看深度 → 版本目錄檔那條紅。"""
    m = _load_lumos_inproc()
    data, _w = m._test_tools_parse(_tih_real())
    head = "寫不出會紅的測試時可以考慮的工具"
    db = data["stacks"]["csharp"]["situations"]["db"]
    roots = []

    def brief(files, loc):
        root = _tih_repo(files)
        roots.append(root)
        return root, "\n".join(m._test_tools_brief(root, [loc], data=data))
    try:
        check("前置:表裡 C# 資料庫情境的優先工具是靠帶大寫的字樣認的", any(h != h.lower() for h in db["tools"][0]["have"]), str(db["tools"][0]["have"]))
        _r, bare = brief({"src/Svc.cs": _TIH_CS_SVC, "tests/T/T.csproj": _TIH_CSPROJ_BARE}, ("src/Svc.cs", 5))
        check("S4 C# 專案、測試專案檔沒有資料庫測試工具 → 印資料庫情境與優先工具", head in bare and db["label"] in bare and db["tools"][0]["name"] in bare, bare[:500])
        root, have = brief({"src/Svc.cs": _TIH_CS_SVC, "tests/T/T.csproj": _TIH_CSPROJ_TC}, ("src/Svc.cs", 5))
        check("S4 C# 專案檔(*.csproj)已經有 Testcontainers(大小寫照 NuGet 寫法)→ 資料庫情境不印", db["label"] not in have, have[:500])
        full = _tih_cli(root, "--stack", "csharp", "--situation", "db").stdout
        check("S3 完整說明:那個工具標專案已經有", f"{db['tools'][0]['name']} [專案已經有" in full, full[:400])
        _r, off = brief({"src/Svc.cs": _TIH_CS_SVC, "tests/T/T.csproj": _TIH_CSPROJ_TC_OFF}, ("src/Svc.cs", 5))
        check("S4 專案檔裡那個相依被 <!-- --> 包住 → 不算已經有、照印", db["label"] in off, off[:500])
        _r, kt_off = brief({"app/Setting.kt": _TIH_SCREEN, "app/build.gradle.kts": _TIH_GRADLE_ROBO.replace("    testImplementation(\"org.robolectric", "    // testImplementation(\"org.robolectric")},
                           ("app/Setting.kt", 3))
        check("S4 Gradle 檔裡那個相依整行註解掉 → 不算已經有、照印", head in kt_off, kt_off[:300])
        cases = (("Gradle 區塊註解", "app/build.gradle.kts", _TIH_GRADLE_ROBO.replace('    testImplementation("org.robolectric', '    /* testImplementation("org.robolectric').replace('4.18.1")', '4.18.1") */')),
                 ("Gradle 檔尾另起一行的註解", "app/build.gradle.kts", _TIH_GRADLE_BARE + '// 之後再加 testImplementation("org.robolectric:robolectric:4.18.1")\n'),
                 ("Gradle 行尾註解(同一行前面是真的相依)", "app/build.gradle.kts", _TIH_GRADLE_BARE.replace('4.13.2")', '4.13.2") // 之後換 org.robolectric:robolectric')),
                 ("Groovy 建置檔(build.gradle)整行註解", "app/build.gradle", "dependencies {\n    // testImplementation 'org.robolectric:robolectric:4.18.1'\n}\n"),
                 ("版本目錄整行 # 註解", "gradle/libs.versions.toml", '[libraries]\n# robolectric = { module = "org.robolectric:robolectric", version = "4.18.1" }\n'),
                 ("版本目錄行尾 # 註解", "gradle/libs.versions.toml", '[libraries]\njunit = "4.13.2" # 之後換 org.robolectric:robolectric\n'))
        for label, name, body in cases:
            files = {"app/Setting.kt": _TIH_SCREEN, "app/build.gradle.kts": _TIH_GRADLE_BARE}
            files[name] = body
            _r, got = brief(files, ("app/Setting.kt", 3))
            check(f"S4 {label}裡提到那個相依 → 不算已經有、照印", head in got, got[:300])
        _r, toml_on = brief({"app/Setting.kt": _TIH_SCREEN, "app/build.gradle.kts": _TIH_GRADLE_BARE,
                             "gradle/libs.versions.toml": '[libraries]\nrobolectric = { module = "org.robolectric:robolectric", version = "4.18.1" } # 畫面測試\n'}, ("app/Setting.kt", 3))
        check("S4 ★對照★ 版本目錄裡沒註解掉的相依(行尾另有註解)→ 算已經有、不印", toml_on == "", toml_on[:300])
        _r, kts_on = brief({"app/Setting.kt": _TIH_SCREEN, "app/build.gradle.kts": _TIH_GRADLE_ROBO.replace('4.18.1")', '4.18.1") // 畫面測試')}, ("app/Setting.kt", 3))
        check("S4 ★對照★ Gradle 檔裡沒註解掉的相依(行尾另有註解)→ 算已經有、不印", kts_on == "", kts_on[:300])
        multi = _TIH_CSPROJ_BARE.replace('<PackageReference Include="xunit"', '<!--\n    <PackageReference Include="Testcontainers.MsSql" Version="4.17.0" />\n    -->\n    <PackageReference Include="xunit"')
        _r, off2 = brief({"src/Svc.cs": _TIH_CS_SVC, "tests/T/T.csproj": multi}, ("src/Svc.cs", 5))
        check("S4 專案檔裡跨好幾行的 <!-- --> 包住那個相依 → 不算已經有、照印", db["label"] in off2, off2[:300])
        t0 = time.monotonic()
        cleaned = m._test_tools_build_clean("A.csproj", "<!--" * 64000 + "Testcontainers.MsSql")
        check("S6 專案檔裡一大串沒收尾的 <!-- → 剝註解不會平方級變慢(256 KB 在 5 秒內)、沒收尾的當註解到檔尾",
              time.monotonic() - t0 < 5 and "testcontainers" not in cleaned, f"{time.monotonic() - t0:.1f}s")
        many = {f"a{i:03d}/src/build.gradle.kts": _TIH_GRADLE_BARE for i in range(200)}   # 照字母排在 gradle/ 前面:只照路徑排會把版本目錄檔擠出上限
        many["gradle/libs.versions.toml"] = '[libraries]\nrobolectric = { module = "org.robolectric:robolectric", version = "4.18.1" }\n'
        many["app/Setting.kt"] = _TIH_SCREEN
        root2, deep = brief(many, ("app/Setting.kt", 3))
        check("S6 兩百支深層模組的建置檔加一支 gradle/ 底下的版本目錄檔 → 淺層的先讀、認得到已經有、不印", deep == "", deep[:300])
        full2 = _tih_cli(root2, "--stack", "kotlin", "--situation", "ui").stdout
        check("S6 建置檔超過上限 → 完整說明多一行沒讀全的提醒", "建置檔沒讀全" in full2 and "不一定準" in full2, full2[-400:])
        check("S6 ★對照★ 建置檔沒超過上限、都讀得到 → 沒有那行提醒", "建置檔沒讀全" not in full, full[-300:])
        root3 = _tih_repo({"app/Setting.kt": _TIH_SCREEN, "app/build.gradle.kts": _TIH_GRADLE_BARE + ("// " + "x" * 1021 + "\n") * 513})
        roots.append(root3)
        full3 = _tih_cli(root3, "--stack", "kotlin", "--situation", "ui").stdout
        check("S6 有一支建置檔太大、沒讀 → 完整說明同樣多一行沒讀全的提醒", "建置檔沒讀全" in full3, full3[-400:])
        keep_names = m._test_tools_names
        try:
            m._test_tools_names = lambda rr: None
            scan = m._TestToolsScan(root, data)
            scan.build_text("csharp")
            check("S6 列不出提交裡的檔名 → 那個棧記成建置檔沒讀全", scan.partial == {"csharp"}, str(scan.partial))
        finally:
            m._test_tools_names = keep_names
        ui = _tih_cli(root, "--stack", "kotlin", "--situation", "ui").stdout
        ms = next((ln for ln in ui.splitlines() if "Maestro" in ln and "▸" in ln), "")
        check("S3 要另外裝的工具(Maestro)標成表裡那一句,不標不用裝、也不標專案還沒有", "要另外裝" in ms and "不用裝" not in ms and "專案還沒有" not in ms, ms)
        hand = next((ln for ln in _tih_cli(root, "--stack", "kotlin", "--situation", "fake-data").stdout.splitlines() if "▸" in ln), "")
        check("S3 ★對照★ 不用裝的做法照舊標不用裝", "[不用裝" in hand, hand)
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)
    print("  ✓ t_test_tools_project_scan")


def t_test_tools_read_limits():
    """[S6] 讀檔的上限是「不讀」不是「讀完再截」:超過 512 KiB 的檔整支不讀(字樣在開頭也認不到);被點名的檔不管幾支都一次批次讀(不逐支開 git);
    被點名的檔超過支數上限、整批超過總量上限 → 後面的當讀不到;一支跳出 repo 的路徑不拖累同批其他檔;建議表不見了 → 原因講怎麼補;
    印給人照抄的指令:最多三支檔、- 開頭的檔用 --file=、帶控制字元的檔不列。判準來源:計劃〈範圍〉3 與〈實務隱患〉的上限。
    翻紅釘:改成整檔讀進來再截 → 開頭有字樣那條紅;逐支讀 → 次數那條紅;拿掉支數或總量上限 → 各自那條紅;不擋壞路徑 → 同批那條紅。"""
    m = _load_lumos_inproc()
    data, _w = m._test_tools_parse(_tih_real())
    head = "寫不出會紅的測試時可以考慮的工具"
    roots, keep = [], (m._nodehome_cat_blobs_capped, m._TEST_TOOLS_MAX_LOC_FILES, m._TEST_TOOLS_MAX_TOTAL_BYTES)
    try:
        pad = "// " + "x" * 1021 + "\n"
        files = {"app/Big.kt": _TIH_SCREEN + pad * 512, "app/build.gradle.kts": _TIH_GRADLE_BARE, "-x.kt": _TIH_SCREEN, "app/Se\x1bt.kt": _TIH_SCREEN}
        files.update({f"app/S{i:02d}.kt": _TIH_SCREEN for i in range(12)})
        root = _tih_repo(files)
        roots.append(root)
        check("S6 前置:那支大檔真的超過上限、字樣在開頭", len(files["app/Big.kt"].encode()) > m._TEST_TOOLS_MAX_BYTES and files["app/Big.kt"].startswith("package x"), "")
        check("S6 超過 512 KiB 的檔整支不讀:字樣在開頭也認不到", m._test_tools_brief(root, [("app/Big.kt", 3)], data=data) == [], "")
        r = _tih_cli(root, "--file", "app/Big.kt")
        check("S3 --file 指到超過上限的檔 → rc 2、講它讀不到與上限", r.returncode == 2 and "app/Big.kt" in r.stderr and "512 KiB" in r.stderr, r.stderr[-300:])
        calls = []

        def spy(repo_root, specs, max_bytes, **kw):
            calls.append((len(specs), max_bytes, kw.get("max_total_bytes")))
            return keep[0](repo_root, specs, max_bytes, **kw)
        m._nodehome_cat_blobs_capped = spy
        twelve = [(f"app/S{i:02d}.kt", 3) for i in range(12)]
        text = "\n".join(m._test_tools_brief(root, twelve, data=data))
        check("S6 十二支被點名的檔 → 一次批次讀完(一批讀被點名的檔、一批讀建置檔),每批都帶單支與整批上限",
              len(calls) == 2 and calls[0][0] == 12 and all(c[1] == m._TEST_TOOLS_MAX_BYTES and c[2] == m._TEST_TOOLS_MAX_TOTAL_BYTES for c in calls), str(calls))
        check("S6 存活行數照全部算、照抄的指令最多列三支檔", "存活 12 行" in text and text.count("--file ") == 3, text[-500:])
        m._TEST_TOOLS_MAX_LOC_FILES = 2
        late = m._test_tools_brief(root, [("app/Nope1.kt", 1), ("app/Nope2.kt", 1), ("app/S00.kt", 3)], data=data)
        ok2 = m._test_tools_brief(root, [("app/Nope1.kt", 1), ("app/S00.kt", 3)], data=data)
        check("S6 被點名的檔超過支數上限 → 上限之後的不讀;★對照★ 上限之內照認", late == [] and head in "\n".join(ok2), f"{late[:1]} {ok2[:1]}")
        got, why = m._test_tools_picks(m._TestToolsScan(root, data), root, ["app/S00.kt", "app/S01.kt", "app/S02.kt"], None, None)
        check("S3 --file 給的檔超過支數上限 → 擋下、講上限(不是默默只看前幾支)", got is None and "app/S02.kt" in str(why) and "2 支" in str(why), str(why))
        m._TEST_TOOLS_MAX_LOC_FILES = keep[1]
        m._TEST_TOOLS_MAX_TOTAL_BYTES = len(_TIH_SCREEN.encode()) + 10
        tot = "\n".join(m._test_tools_brief(root, [("app/S00.kt", 3), ("app/S01.kt", 3)], data=data))
        check("S6 整批超過總量上限 → 超過的那支當讀不到(只算到第一支)", "存活 1 行" in tot and "app/S00.kt" in tot, tot[:400])
        m._TEST_TOOLS_MAX_TOTAL_BYTES = keep[2]
        mixed = "\n".join(m._test_tools_brief(root, [("../x.kt", 1), ("/etc/hosts.kt", 1), ("app/./S00.kt", 1), ("app/S01.kt", 3)], data=data))
        check("S6 同一批裡有跳出 repo 的路徑 → 那幾支不讀、其他檔照認", head in mixed and "app/S01.kt:3" in mixed and "存活 1 行" in mixed, mixed[:400])
        dash = "\n".join(m._test_tools_brief(root, [("-x.kt", 3)], data=data))
        check("S6 - 開頭的檔名 → 照抄的指令寫成 --file=<檔>", "lumos test-tools --file=-x.kt" in dash, dash[-300:])
        r = _tih_cli(root, "--file=-x.kt")
        check("S6 那句指令真的跑得起來", r.returncode == 0 and data["stacks"]["kotlin"]["situations"]["ui"]["label"] in r.stdout, r.stderr[-200:])
        esc = "\n".join(m._test_tools_brief(root, [("app/Se\x1bt.kt", 3), ("app/S00.kt", 3)], data=data))
        check("S6 帶控制字元的檔名不列進照抄的指令(換掉之後指不到那支檔),其他檔照列", "--file app/S00.kt" in esc and esc.count("--file") == 1, esc[-300:])
        only = "\n".join(m._test_tools_brief(root, [("app/Se\x1bt.kt", 3)], data=data))
        check("S6 只有帶控制字元的檔 → 指令用佔位字、不印空的旗標", "lumos test-tools --file <檔>" in only, only[-300:])
        d3, w3 = m._test_tools_load(Path(root) / "nope" / "test-tools.md")
        fat = Path(root) / "fat-test-tools.md"
        fat.write_text(_tih_real() + "\n" + "<!-- " + "x" * (m._TEST_TOOLS_MAX_BYTES + 10) + " -->\n", encoding="utf-8")
        d4, w4 = m._test_tools_load(fat)
        check("S1 建議表本身超過 512 KiB → 不讀、回原因", d4 is None and "超過 512 KiB" in str(w4), str(w4)[:200])
        keep_fill = m._note_template_fill
        try:
            m._note_template_fill = lambda *a, **k: None
            d5, w5 = m._test_tools_load(Path(root) / "app" / "S00.kt")
            check("S1 共用載入說找不到檔 → 原因同樣講怎麼補回來", d5 is None and "lumos update" in str(w5), str(w5))
        finally:
            m._note_template_fill = keep_fill
        nl = "\n".join(m._test_tools_brief(root, [("app/S0\n0.kt", 1), ("app/S01.kt", 3)], data=data))
        check("S6 同一批裡有帶換行的路徑 → 那支不讀、其他檔照認", "app/S01.kt:3" in nl and "存活 1 行" in nl, nl[:300])
        badp = Path(root) / "bad-test-tools.md"
        raw = _tih_real()
        badp.write_text(raw.replace("=== stack kotlin", "=== stak kotlin", 1), encoding="utf-8")
        d6, w6 = m._test_tools_load(badp)
        check("S1 隨附的表(有授權行與說明註解)塊頭寫錯 → 原因講行號從檔頭之後起算", d6 is None and "內文第 " in str(w6) and "之後起算" in str(w6), str(w6))
        badp.write_text(re.sub(r"(?m)^checked:.*$", "checked: 去年", raw, count=1), encoding="utf-8")
        d7, w7 = m._test_tools_load(badp)
        check("S1 ★對照★ 原因本身不帶行號(查證日期寫錯)→ 不加行號起算那一句", d7 is None and "checked" in str(w7) and "之後起算" not in str(w7), str(w7))
        check("S1 建議表不見了 → 原因講它隨工具附在哪、怎麼補回來", d3 is None and "lumos update" in str(w3) and _TIH_DATA_REL in str(w3), str(w3))
    finally:
        m._nodehome_cat_blobs_capped, m._TEST_TOOLS_MAX_LOC_FILES, m._TEST_TOOLS_MAX_TOTAL_BYTES = keep
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)
    print("  ✓ t_test_tools_read_limits")


def t_test_tools_note_in_sync():
    """[S7] 建議表的工具代號與調研筆記列的代號一致:表裡每個工具在調研筆記有一行「代號:<棧>/<情境>/<工具>」,調研筆記列的每個代號表裡都有;
    表頭的 note 指的就是那篇筆記、筆記檔在圖譜裡。判準來源:計劃〈範圍〉6(兩邊互相對得上)。只在工具鏈自己的 repo 驗(使用 lumos 的專案沒有那篇筆記)。
    翻紅釘:表多一個工具而筆記沒寫 → 第一條紅;筆記寫了表裡沒有的代號 → 第二條紅。"""
    import re as _re
    m = _load_lumos_inproc()
    data, why = m._test_tools_parse(_tih_real())
    check("S7 前置:建議表讀得起來", data is not None, str(why))
    note = Path(GRAPHCTL).resolve().parents[1] / _TIH_NOTE_REL
    check("S7 前置:調研筆記在圖譜裡", note.is_file(), str(note))
    if data is None or not note.is_file():
        return
    text = note.read_text(encoding="utf-8")
    in_note = set(_re.findall(r"代號:([a-z0-9-]+/[a-z0-9-]+/[a-z0-9-]+)(?![a-z0-9/-])", text))
    in_data = {f"{s}/{q}/{x['id']}" for s, st in data["stacks"].items() for q, sit in st["situations"].items() for x in sit["tools"]}
    check("S7 表裡每個工具在調研筆記都有一行代號", not (in_data - in_note), f"筆記缺:{sorted(in_data - in_note)}")
    check("S7 調研筆記列的每個代號表裡都有", not (in_note - in_data) and len(in_note) >= 15, f"表缺:{sorted(in_note - in_data)}")
    check("S7 表頭的 note 指的就是這篇", data["note"] == "Projects/" + note.stem, data["note"])
    print("  ✓ t_test_tools_note_in_sync")
