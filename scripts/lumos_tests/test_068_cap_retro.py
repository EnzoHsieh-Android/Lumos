# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_068_cap_retro:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 審查跑滿回顧(Projects/審查跑滿回顧_計劃)──
_CR_SPEC_TEXT = "規則甲:回放要決定論,十個字以上。\n"
_CR_REPORT = "severity: minor\n## f1\nseverity: minor\n引句:「回放要決定論,十個字以上」\n"


def _cr_repo():
    """git repo + docs/kg vault(帳檔落在 docs/,同真實佈局);回 dict。迴圈用 _cr_loop 加。"""
    import subprocess as _sp, hashlib as _h
    root = Path(tempfile.mkdtemp(prefix="gctl-capretro-")).resolve()
    docs = root / "docs"
    vault = docs / "kg"
    for sub in ("Systems", "Verification", "Projects", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_text("---\ntype: moc\n---\n# idx\n", encoding="utf-8")
    (docs / ".governance-log.jsonl").write_text("", encoding="utf-8")
    (docs / ".canary-log.jsonl").write_text("", encoding="utf-8")
    spec = root / "cr-spec.md"
    spec.write_text(_CR_SPEC_TEXT, encoding="utf-8")
    for _c in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"],
               ["commit", "-qm", "init", "--allow-empty"]):
        _sp.run(["git", "-C", str(root), *_c], capture_output=True)
    return {"root": root, "docs": docs, "vault": vault, "spec": spec,
            "hsp": _h.sha256(spec.read_bytes()).hexdigest(), "loops": {}}


def _cr_loop(c, loop="crx", n_rounds=3, tier="standard", folder=True, ts="2026-09-20T10:00:00+08:00", with_round=True):
    """加一個迴圈:每輪一席載體(全折),報告與快照放卷證資料夾(folder=False 時放 scratch/)。"""
    import json as _j, hashlib as _h
    root = c["root"]
    rdir = (root / "governance" / "review-reports" / loop) if folder else (root / "scratch" / loop)
    rdir.mkdir(parents=True, exist_ok=True)
    snap = rdir / "snapshot.md"
    snap.write_text(_CR_SPEC_TEXT, encoding="utf-8")
    rows = []
    for i in range(1, n_rounds + 1):
        rpt = rdir / f"r{i}-s1.md"
        rpt.write_text(_CR_REPORT, encoding="utf-8")
        row = {"ts": ts, "kind": "none", "loop": loop, "auditor": "s1-sonnet", "token": f"{loop}-T{i}",
               "severity": "minor", "findings": 1, "tier": tier,
               "findings_set": [f"r{i}-f1"], "folded_set": [f"r{i}-f1"], "accepted_set": [], "refuted_set": [],
               "result_sha256": c["hsp"], "reviewed_sha256": c["hsp"],
               "report_path": str(rpt.relative_to(root)), "report_sha256": _h.sha256(rpt.read_bytes()).hexdigest(),
               "snapshot_path": str(snap.relative_to(root)), "snapshot_sha256": _h.sha256(snap.read_bytes()).hexdigest()}
        if with_round:
            row["round"] = f"r{i}"
        rows.append(row)
    with open(c["docs"] / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        for r in rows:
            f.write(_j.dumps(r, ensure_ascii=False) + "\n")
    c["loops"][loop] = {"rdir": rdir, "rows": rows}
    return rdir


def _cr_gov(c, gate=None):
    import json as _j
    out = []
    p = c["docs"] / ".governance-log.jsonl"
    if not p.is_file():
        return out
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            d = _j.loads(ln)
        except ValueError:
            continue
        if isinstance(d, dict) and (gate is None or d.get("gate") == gate):
            out.append(d)
    return out


def _cr_canary_n(c):
    return (c["docs"] / ".canary-log.jsonl").read_bytes().count(b"\n")


def _cr_decide(c, loop="crx", decision="extra-round", note="人裁決定破例再開一輪看最後修正"):
    return run(c["vault"], "loop", "cap-decision", loop, "--decision", decision, "--note", note, "--repo", str(c["root"]))


def _cr_retro_doc(c, loop="crx", rounds=None):
    return {"version": 2, "loop": loop, "rounds": rounds or ["r1", "r2", "r3"],
            "drafted_by": "起草-乾淨代理", "completed_by": "編排者-claude",
            "families": [{"family": "same-family-unswept", "rounds": ["r2", "r3"],
                          "evidence": [f"governance/review-reports/{loop}/r2-s1.md"], "note": ""}],
            "why_cap": "同一族的出口沒有一次掃完,每輪都從另一個出口冒出來",
            "avoid": "第一輪折入時就該把同族的所有出口一次列出來掃完",
            "changes": [{"target": "dispatch", "ref": "skills/lumos-design-loop/templates.md",
                         "change": "派工詞要求列出同族所有出口"}],
            "world_check": {"queries": ["同族 一次掃完 出口"], "verdict": "direction-ok",
                            "sources": [{"url": "https://example.com/sweep", "point": "同一族的出口要一次列完再修"},
                                        {"url": "https://example.org/family", "point": "修補前先數這形狀還有幾處"}],
                            "note": "世界做法是修之前先把同族出口一次列完,這條路方向對"}}


def _cr_write_retro(c, doc=None, loop="crx", raw=None):
    import json as _j
    p = c["loops"][loop]["rdir"] / "cap-retro.json"
    if raw is not None:
        p.write_bytes(raw)
    else:
        p.write_text(_j.dumps(doc if doc is not None else _cr_retro_doc(c, loop), ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def _cr_retro(c, *args, loop="crx"):
    return run(c["vault"], "loop", "retro", loop, *args, "--repo", str(c["root"]))


def _cr_record(c, round_id, loop="crx", auditor="s9-sonnet"):
    rdir = c["loops"][loop]["rdir"]
    rep = _sevrep(rdir)
    return run(c["vault"], "canary", "record", "none", "--loop", loop, "--round", round_id, "--auditor", auditor,
               "--severity", "clean", "--findings", "0", "--report", rep, "--snapshot", str(rdir / "snapshot.md"))


def _cr_gate(c, loop="crx"):
    return run(c["vault"], "loop", "status", loop, "--disposal", "--spec", str(c["spec"]), "--repo", str(c["root"]))


def _cr_step8(out):
    return next((ln for ln in out.splitlines() if ln.startswith("[disposal] 跑滿回顧")), "")


def _cr_blocked(c, code):
    return [e for e in _cr_gov(c, "canary") if e.get("kind") == "blocked" and str(e.get("note", "")).startswith(code)]


# ── 跑滿後查世界方向(Projects/跑滿後查世界方向_計劃):回顧檔的世界查證欄 ──
_CR_TS_REQ = "2026-12-01T10:00:00+08:00"   # 晚於生效常數:extra-round 要求 world_check
_CR_TS_OLD = "2026-10-05T10:00:00+08:00"   # 早於生效常數:不管


def _cr_decide_at(c, ts, loop="crx", decision="extra-round", rounds=("r1", "r2", "r3")):
    """直接往治理帳寫一筆帶明確 ts 的人裁(不靠真實時鐘;同 t_cap_retro_printed_cmd_escaped 的寫法)。ts 可以不是字串。"""
    import json as _j
    with open(c["docs"] / ".governance-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps({"ts": ts, "commit": "x", "gate": "loop-retro", "kind": "cap-decision", "hard": False, "nodes": [],
                          "note": "人裁決定破例再開一輪看最後修正", "loop": loop, "decision": decision,
                          "rounds": list(rounds), "tier": "standard", "cap": 3}, ensure_ascii=False) + "\n")


def _cr_world(verdict="direction-ok"):
    """一份合格的 world_check(undetermined 時沒有來源)。"""
    src = [] if verdict == "undetermined" else [
        {"url": "https://example.com/fail-to-pass", "point": "以測試函式為單位挑要重播的測試"},
        {"url": "https://example.org/robot-sf", "point": "改過的測試在舊程式上就綠只提醒不擋"}]
    return {"queries": ["fail-to-pass 選測試 粒度"], "sources": src, "verdict": verdict,
            "note": "世界做法都以測試函式為單位挑,這條路方向對但粒度要換"}


def _cr_wc_doc(c, wc=..., version=2, loop="crx"):
    import copy as _cp
    d = _cp.deepcopy(_cr_retro_doc(c, loop))
    d["version"] = version
    if wc is ...:
        d.pop("world_check", None)
    else:
        d["world_check"] = wc
    return d


def _cr_wc_check(c, doc, loop="crx"):
    _cr_write_retro(c, doc, loop=loop)
    return _cr_retro(c, "--check", loop=loop)


@_cap_real_cutoff
def t_retro_template_world_check():
    """[S1] --template 骨架 version 是 2,帶 world_check 空殼(queries、sources、verdict、note);stderr 提示要填 world_check。"""
    import json as _j
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide_at(c, _CR_TS_REQ)
    r = _cr_retro(c, "--template")
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = {}
    check("S1 骨架 version 是 2", r.returncode == 0 and d.get("version") == 2, r.stdout[-300:] + r.stderr[-200:])
    wc = d.get("world_check")
    check("S1 骨架帶 world_check 空殼", wc == {"queries": [""], "sources": [{"url": "", "point": ""}], "verdict": "", "note": ""}, repr(wc))
    check("S1 stderr 提示編排者填 world_check", "world_check" in r.stderr, r.stderr[-400:])
    _cr_write_retro(c, raw=r.stdout.encode("utf-8"))
    r = _cr_retro(c, "--check")
    check("S1 原封不動的骨架在要求時判不過、點名 world_check", r.returncode == 1 and "world_check" in r.stdout, r.stdout[-400:])


@_cap_real_cutoff
def t_retro_check_world_check():
    """[S2] 要求(extra-round、ts 不早於生效時間)時 world_check 每種缺陷都判不過、逐欄列出、不丟例外;
    合格的(含產生器那份)判過;網址不解析,怪埠號也不丟例外。"""
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide_at(c, _CR_TS_REQ)
    r = _cr_wc_check(c, _cr_retro_doc(c))
    check("S2 前置:產生器那份(version 2、合格 world_check)在要求時判過", r.returncode == 0, r.stdout[-400:] + r.stderr[-200:])
    w = _cr_world()
    ok_port = dict(w, sources=[{"url": "https://a.com:abc/x", "point": "埠號寫怪的網址也只看開頭與空白"}, w["sources"][1]])
    r = _cr_wc_check(c, _cr_wc_doc(c, ok_port))
    check("S2 網址不解析:怪埠號照收、不丟例外", r.returncode == 0 and "Traceback" not in r.stderr, r.stdout[-300:] + r.stderr[-300:])

    def src(url, point="這個來源說的是這條路的做法"):
        return {"url": url, "point": point}
    cases = [
        ("world_check 缺少", ..., "必填"),
        ("world_check 不是物件", "已查,方向對", "world_check"),
        ("queries 是空清單", dict(w, queries=[]), "queries"),
        ("queries 某條不到 4 字", dict(w, queries=["fail-to-pass 選測試", "短"]), "queries[2]"),
        ("queries 不是字串清單", dict(w, queries=[1]), "queries"),
        ("verdict 不在三個值裡", dict(w, verdict="ok"), "verdict"),
        ("verdict 前後有空白也不收", dict(w, verdict=" direction-ok"), "verdict"),
        ("note 不到 20 字", dict(w, note="方向對"), "note"),
        ("direction-ok 只有一個來源", dict(w, sources=w["sources"][:1]), "sources"),
        ("change-direction 只有一個來源", dict(w, verdict="change-direction", sources=w["sources"][:1]), "sources"),
        ("網址不是 http 或 https", dict(w, sources=[src("ftp://a.com/x"), w["sources"][1]]), "sources[1].url"),
        ("網址開頭後沒有字", dict(w, sources=[src("https://"), w["sources"][1]]), "sources[1].url"),
        ("網址含空白", dict(w, sources=[src("https://a.com/x y"), w["sources"][1]]), "sources[1].url"),
        ("網址含 tab", dict(w, sources=[src("https://a.com/\tx"), w["sources"][1]]), "sources[1].url"),
        ("網址含全形空白", dict(w, sources=[src("https://a.com/　x"), w["sources"][1]]), "sources[1].url"),
        ("point 不到 10 字", dict(w, sources=[src("https://a.com/x", "短"), w["sources"][1]]), "sources[1].point"),
        ("兩項網址去頭尾空白後相同", dict(w, sources=[src(" https://a.com/x "), src("https://a.com/x")]), "sources[2].url"),
        ("sources 不是物件清單", dict(w, sources=["https://a.com/x", "https://b.com/y"]), "sources"),
    ]
    for label, wc, kw in cases:
        r = _cr_wc_check(c, _cr_wc_doc(c, wc))
        check(f"S2 {label} → 回 1 並點名 {kw}", r.returncode == 1 and kw in r.stdout and "Traceback" not in r.stderr,
              f"rc={r.returncode} {r.stdout[-400:]} {r.stderr[-200:]}")
    r = _cr_wc_check(c, _cr_wc_doc(c, dict(w, verdict="ok", note="短", queries=[])))
    _bad = [ln for ln in r.stdout.splitlines() if ln.strip().startswith("✗") and "world_check" in ln]
    check("S2 多個缺陷逐欄列出", r.returncode == 1 and len(_bad) >= 3, r.stdout[-500:])


@_cap_real_cutoff
def t_retro_check_world_check_undetermined():
    """[S3] verdict 是 undetermined、sources 是空的、note 夠 20 字 → 判過;骨架那項空殼來源沒刪 → 判不過並講改成 []。"""
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide_at(c, _CR_TS_REQ)
    u = _cr_world("undetermined")
    r = _cr_wc_check(c, _cr_wc_doc(c, u))
    check("S3 undetermined 沒有來源 → 判過", r.returncode == 0, r.stdout[-400:])
    r = _cr_wc_check(c, _cr_wc_doc(c, dict(u, sources=[{"url": "", "point": ""}])))
    check("S3 骨架空殼來源沒刪 → 判不過、講改成 []", r.returncode == 1 and "sources 改成 []" in r.stdout, r.stdout[-400:])


@_cap_real_cutoff
def t_retro_check_world_check_accept_risk():
    """[S4] accept-risk:world_check 省略、null、{}、空骨架照過;填一半、空清單、空字串、false、0、多鍵都判不過。"""
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide_at(c, _CR_TS_REQ, decision="accept-risk")
    skel = {"queries": [""], "sources": [{"url": "", "point": ""}], "verdict": "", "note": ""}
    for label, wc in (("省略", ...), ("null", None), ("空物件", {}), ("空骨架", skel),
                      ("空骨架(清單是空的)", {"queries": [], "sources": [], "verdict": "", "note": ""}),
                      ("填完整", _cr_world())):
        r = _cr_wc_check(c, _cr_wc_doc(c, wc))
        check(f"S4 accept-risk、world_check {label} → 判過", r.returncode == 0, r.stdout[-300:])
    for label, wc in (("填一半", {"queries": ["查了某某方向"], "sources": [], "verdict": "", "note": ""}),
                      ("空清單", []), ("空字串", ""), ("false", False), ("0", 0),
                      ("骨架多一個鍵", dict(skel, extra="")), ("骨架缺一個鍵", {"queries": [""], "sources": [], "verdict": ""}),
                      ("骨架的格子是 null", dict(skel, note=None))):
        r = _cr_wc_check(c, _cr_wc_doc(c, wc))
        check(f"S4 accept-risk、world_check {label} → 判不過", r.returncode == 1 and "world_check" in r.stdout and "Traceback" not in r.stderr,
              f"rc={r.returncode} {r.stdout[-300:]} {r.stderr[-200:]}")


@_cap_real_cutoff
def t_retro_check_world_check_legacy():
    """[S5] 生效前的 extra-round:version 1 或 2、world_check 填什麼都照過;ts 等於生效時間、跨時區同一刻、不是字串、解不開都算要求;
    要求時 version 1 判不過並給修法;version 是 "2"、2.0、true 不論情況都判不過。"""
    m = _load_lumos()
    since = m._CAP_WORLD_CHECK_SINCE
    import datetime as _dt
    utc_same = _dt.datetime.fromisoformat(since).astimezone(_dt.timezone.utc).isoformat().replace("+00:00", "Z")
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide_at(c, _CR_TS_OLD)
    for label, doc in (("version 1、沒有 world_check", _cr_wc_doc(c, ..., version=1)),
                       ("version 2、world_check 是字串", _cr_wc_doc(c, "x", version=2)),
                       ("version 1、world_check 是數字", _cr_wc_doc(c, 5, version=1))):
        r = _cr_wc_check(c, doc)
        check(f"S5 生效前 {label} → 照過", r.returncode == 0, r.stdout[-300:])
    for label, v in (('"2"', "2"), ("2.0", 2.0), ("true", True), ("3", 3)):
        r = _cr_wc_check(c, _cr_wc_doc(c, _cr_world(), version=v))
        check(f"S5 version {label} → 判不過", r.returncode == 1 and "version" in r.stdout, r.stdout[-300:])
    for label, ts in (("等於生效時間", since), ("跨時區同一刻", utc_same), ("不是字串", 12345), ("解不開", "昨天下午"),
                      ("沒帶時區", since[:19])):
        c2 = _cr_repo()
        _cr_loop(c2)
        _cr_decide_at(c2, ts)
        r = _cr_wc_check(c2, _cr_wc_doc(c2, ..., version=1))
        check(f"S5 ts {label} → 算要求:version 1 判不過並給修法",
              r.returncode == 1 and "version" in r.stdout and "world_check" in r.stdout and "--template" in r.stdout
              and "Traceback" not in r.stderr, f"{ts!r} rc={r.returncode} {r.stdout[-400:]} {r.stderr[-200:]}")
    check("S5 _cap_world_case 直接判:沒有人裁紀錄 → ignored", m._cap_world_case(None) == "ignored" and m._cap_world_case({"rounds": []}) == "ignored")


@_cap_real_cutoff
def t_retro_record_world_verdict():
    """[S6] --record 依人裁與結論印提醒、不擋;retro-stats 只數要求而且已記回顧的迴圈,不管的舊迴圈不進統計、不丟例外,重記只算一次。"""
    import json as _j
    c = _cr_repo()
    plan = [("la", "extra-round", "direction-ok", None),
            ("lb", "extra-round", "change-direction", "下一輪派工前先跟人確認新方向"),
            ("lc", "accept-risk", "change-direction", "收尾說明要講這一點"),
            ("ld", "extra-round", "undetermined", "判不準方向"),
            ("le", "extra-round", "direction-ok", None)]
    for lp, dec, verdict, want in plan:
        _cr_loop(c, loop=lp)
        _cr_decide_at(c, _CR_TS_REQ, loop=lp, decision=dec)
        _cr_write_retro(c, _cr_wc_doc(c, _cr_world(verdict), loop=lp), loop=lp)
        r = _cr_retro(c, "--record", loop=lp)
        if want:
            check(f"S6 {lp} {dec}+{verdict} → 記下並印提醒", r.returncode == 0 and want in r.stderr, r.stdout[-200:] + r.stderr[-400:])
        else:
            check(f"S6 {lp} {dec}+{verdict} → 記下、不印提醒", r.returncode == 0 and "[retro]" not in r.stderr, r.stderr[-400:])
    _cr_retro(c, "--record", loop="le")      # 同一迴圈重記
    _cr_loop(c, loop="lold")                 # 不管的舊迴圈:world_check 填非物件
    _cr_decide_at(c, _CR_TS_OLD, loop="lold")
    _cr_write_retro(c, _cr_wc_doc(c, "已查,方向對", loop="lold"), loop="lold")
    r = _cr_retro(c, "--record", loop="lold")
    check("S6 前置:舊迴圈 world_check 是字串也記得下", r.returncode == 0, r.stdout[-300:] + r.stderr[-300:])
    r = run(c["vault"], "loop", "retro-stats", "--json", "--repo", str(c["root"]))
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = {}
    check("S6 retro-stats 不丟例外、舊迴圈照算已記回顧", r.returncode == 0 and (d.get("totals") or {}).get("recorded") == 6
          and (d.get("totals") or {}).get("error") == 0, r.stdout[-500:] + r.stderr[-300:])
    check("S6 world_verdicts 只數要求的迴圈、重記只算一次",
          d.get("world_verdicts") == {"direction-ok": 2, "change-direction": 1, "undetermined": 1}, repr(d.get("world_verdicts")))
    r = run(c["vault"], "loop", "retro-stats", "--repo", str(c["root"]))
    check("S6 文字輸出印三種次數", "方向對 2" in r.stdout and "要換方向 1" in r.stdout and "判不準 1" in r.stdout, r.stdout[-600:])


@_cap_real_cutoff
def t_cap_hint_world_check_first():
    """[S7] 還沒人裁、提示不是可以停 → 記人裁之前先講上網查方向;可以停(ask=False)不印;
    要求情況的已有人裁、canary record 擋下、處置閘第八步都提醒寫 world_check;accept-risk 與不管的不印;
    cap-decision 記成 extra-round 後依記下那一刻是不是要求決定印不印。"""
    import datetime as _dt
    m = _load_lumos()
    c = _cr_repo()
    _cr_loop(c)
    env = m.Env(c["vault"])
    asked = "\n".join(m._cap_retro_next_lines(env, "crx", repo=str(c["root"]), ask=True))
    i_hint, i_ask = asked.find("上網查這條路的方向"), asked.find("先記人裁")
    check("S7 還沒人裁:先講上網查方向,再叫人記人裁", 0 <= i_hint < i_ask, asked)
    quiet = "\n".join(m._cap_retro_next_lines(env, "crx", repo=str(c["root"]), ask=False))
    check("S7 可以停(ask=False)時不印查方向那句", "上網查" not in quiet, quiet)
    fill = "寫進回顧的 world_check"
    _cr_decide_at(c, _CR_TS_REQ)
    env = m.Env(c["vault"])
    got = "\n".join(m._cap_retro_next_lines(env, "crx", repo=str(c["root"]), ask=True))
    check("S7 要求情況的已有人裁 → 提醒寫 world_check", fill in got, got)
    r = _cr_record(c, "r4")
    check("S7 canary record 被跑滿回顧擋下 → 提醒寫 world_check", r.returncode == 2 and fill in r.stderr, r.stderr[-500:])
    g = _cr_gate(c)
    check("S7 處置閘第八步 → 提醒寫 world_check", fill in g.stdout, g.stdout[-600:])
    for label, ts, dec in (("accept-risk", _CR_TS_REQ, "accept-risk"), ("生效前的 extra-round", _CR_TS_OLD, "extra-round")):
        c2 = _cr_repo()
        _cr_loop(c2)
        _cr_decide_at(c2, ts, decision=dec)
        got = "\n".join(m._cap_retro_next_lines(m.Env(c2["vault"]), "crx", repo=str(c2["root"]), ask=True))
        g = _cr_gate(c2)
        check(f"S7 {label} → 不提醒寫 world_check", fill not in got and fill not in g.stdout, got + g.stdout[-400:])
    c3 = _cr_repo()
    _cr_loop(c3)
    r = _cr_decide(c3)
    now_req = _dt.datetime.now().astimezone() >= _dt.datetime.fromisoformat(m._CAP_WORLD_CHECK_SINCE)
    check(f"S7 cap-decision extra-round 記下後{'提醒' if now_req else '不提醒'}寫 world_check(現在{'晚於' if now_req else '早於'}生效時間)",
          r.returncode == 0 and ((fill in r.stdout) == now_req), r.stdout[-400:])
    r = _cr_decide(c3, decision="accept-risk", note="人裁接受剩下的風險不再開一輪")
    check("S7 cap-decision accept-risk 記下後不提醒寫 world_check", r.returncode == 0 and fill not in r.stdout, r.stdout[-400:])


@_cap_real_cutoff
def t_cap_decision_world_fill_reads_ledger():
    """[代碼審 r1 正確性 F1、架構 A4] cap-decision 記完 extra-round 後,提醒補 world_check 與否照帳上那筆人裁判(不另讀時鐘);
    生效常數在過去 → 提醒、在未來 → 不提醒、accept-risk 不提醒。同一個程序裡改常數,不靠今天是幾號。"""
    import io, contextlib
    m = _load_lumos()
    fill = "寫進回顧的 world_check"
    saved = m._CAP_WORLD_CHECK_SINCE
    seen = []
    orig_case = m._cap_world_case

    def spy(dec):
        seen.append(dec)
        return orig_case(dec)
    try:
        for label, since, dec, want in (("生效後的 extra-round", "2000-01-01T00:00:00+08:00", "extra-round", True),
                                        ("生效前的 extra-round", "2999-01-01T00:00:00+08:00", "extra-round", False),
                                        ("accept-risk", "2000-01-01T00:00:00+08:00", "accept-risk", False)):
            c = _cr_repo()
            _cr_loop(c)
            m._CAP_WORLD_CHECK_SINCE = since
            m._cap_world_case = spy
            seen.clear()
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = m.cmd_loop_cap_decision(m.Env(c["vault"]), "crx", dec, "人裁決定破例再開一輪看最後修正", repo=str(c["root"]))
            m._cap_world_case = orig_case
            out = buf.getvalue()
            check(f"F1 {label} → {'提醒' if want else '不提醒'}補 world_check", rc == 0 and ((fill in out) == want), out[-400:])
            ev = [e for e in _cr_gov(c, "loop-retro") if e.get("kind") == "cap-decision"]
            check(f"F1 {label} → 判情況用的是帳上那筆人裁(同一個 ts)",
                  bool(ev) and any(isinstance(d, dict) and d.get("gate") == "loop-retro" and d.get("kind") == "cap-decision"
                      and d.get("ts") == ev[-1].get("ts") and d.get("decision") == dec for d in seen),
                  repr(seen)[:300])
    finally:
        m._CAP_WORLD_CHECK_SINCE = saved
        m._cap_world_case = orig_case


@_cap_real_cutoff
def t_cap_retro_template_write_world_fill():
    """[代碼審 r2 正確性 F1] --template --write 被擋(回顧檔已存在)時,要求情況的迴圈修法行也提醒補 world_check;生效前的不提醒。"""
    fill = "寫進回顧的 world_check"
    for label, ts, want in (("生效後的 extra-round", _CR_TS_REQ, True), ("生效前的 extra-round", _CR_TS_OLD, False)):
        c = _cr_repo()
        _cr_loop(c)
        _cr_decide_at(c, ts)
        _cr_write_retro(c)
        r = _cr_retro(c, "--template", "--write")
        check(f"F1 {label}:回顧檔已存在 → 回 2、{'提醒' if want else '不提醒'}補 world_check",
              r.returncode == 2 and "已經存在" in r.stderr and ((fill in r.stderr) == want), r.stderr[-400:])


@_cap_real_cutoff
def t_cap_decision_ledger_unreadable_says_why():
    """[小缺口第一批 S5] 記完人裁、讀回治理帳失敗 → 印讀不動的原因、修帳的做法、「已經記進去」,再照給寫回顧的下一步。
    判準來源:Systems/loop-convergence-recording 的回頭條件;不用再敲一次是設計審 r1 整合 F2(再敲會多一筆人裁)。"""
    import contextlib
    import io
    m = _load_lumos()
    for bad in (True, False):
        c = _cr_repo()
        _cr_loop(c)
        orig = m._retro_gov_events
        if bad:
            m._retro_gov_events = lambda root, loop_id=None: ([], "治理帳讀不動(測試模擬)")
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = m.cmd_loop_cap_decision(m.Env(c["vault"]), "crx", "extra-round", "人裁決定破例再開一輪看最後修正", repo=str(c["root"]))
        finally:
            m._retro_gov_events = orig
        out = buf.getvalue()
        check(f"S5 {'讀不動' if bad else '對照:讀得動'}:記到了、寫回顧的指令照給", rc == 0 and "✓ 已記人裁" in out and "--template --write" in out, f"{rc}\n{out}")
        if bad:
            spots = [out.find(w) for w in ("治理帳讀不動(測試模擬)", "已經記進去", m._cap_retro_fix_cmd(c["root"], "crx", "gov-bad"), "--template --write")]
            check("S5 依序印:原因、已經記進去不用再敲、修帳的做法、寫回顧的指令", -1 not in spots and spots == sorted(spots), f"{spots}\n{out}")
        else:
            check("S5 對照:讀得動就不印這幾句", "已經記進去" not in out and "換回 repo 裡的一般檔" not in out, out)


@_cap_real_cutoff
def t_cap_decision_world_fill_ledger_unreadable():
    """[代碼審 r2 架構 A1] 記完人裁後讀回帳失敗:不當成沒有人裁(_retro_gov_events 說明要求),照偏嚴的那邊提醒補 world_check。"""
    import io, contextlib
    m = _load_lumos()
    c = _cr_repo()
    _cr_loop(c)
    orig = m._retro_gov_events
    calls = []

    def flaky(root, loop_id=None):
        calls.append(loop_id)
        return [], "治理帳讀不動(測試模擬)"
    m._retro_gov_events = flaky
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = m.cmd_loop_cap_decision(m.Env(c["vault"]), "crx", "extra-round", "人裁決定破例再開一輪看最後修正", repo=str(c["root"]))
    finally:
        m._retro_gov_events = orig
    out = buf.getvalue()
    check("A1 前置:讀帳那一步真的模擬成讀不動", len(calls) >= 1, repr(calls))
    check("A1 記完人裁後讀帳失敗 → 照樣提醒補 world_check", rc == 0 and "寫進回顧的 world_check" in out, out[-400:])


def _cap_fetch_history(rr, path):
    """部分複製(雲端跑全套的機器、git clone --filter)裡,把 path 歷史上本機還沒有的版本一次抓齊;完整複製什麼都不抓。
    只支援不抓檔案內容的那種(blob:none,雲端用的);連目錄都不抓的(tree:0)會丟例外。    不先抓的話,git 查歷史時會一個提交連一次網,主程式有上千版,2026-12-27 從 5 秒變成 150 秒以上。抓不到就丟例外講原因。"""
    import subprocess as _sp
    env = {**_os_mod.environ, "GIT_NO_LAZY_FETCH": "1"}

    def git(*args, data=None):
        r = _sp.run(["git", "-C", str(rr), "-c", "fetch.negotiationAlgorithm=noop", *args], input=data, capture_output=True, text=True, env=env)
        if r.returncode:
            raise RuntimeError(f"查不了 {path} 的歷史,這支沒驗到:git {args[0]} 失敗:{r.stderr.strip()[-300:]}")
        return r.stdout
    raw = git("log", "--no-show-signature", "--raw", "--no-abbrev", "--no-renames", "--format=", "--", path)
    blobs = sorted({x for ln in raw.splitlines() for x in ln.split()[2:4] if x.strip("0")})
    missing = [ln.split()[0] for ln in git("cat-file", "--batch-check", data="".join(x + "\n" for x in blobs)).splitlines() if ln.endswith(" missing")]
    if missing:
        conf = [e.partition("\n") for e in git("config", "-z", "--type=bool", "--get-regexp", r"^remote\..*\.promisor$").split("\0")]
        remote = next((k.removeprefix("remote.").removesuffix(".promisor") for k, _nl, v in conf if v == "true"), "")
        git("fetch", "-q", remote, "--no-tags", "--no-write-fetch-head",
            "--recurse-submodules=no", "--filter=blob:none", "--stdin", data="".join(x + "\n" for x in missing))
    return git


def _cap_since_last_change_day(rr, const="_CAP_WORLD_CHECK_SINCE"):
    """最後一次改到生效常數 const 那一行(含只改值)的提交日;-G 看得到改值(-S 只看字串出現次數,改值看不到;代碼審 r1 F2)。
    沒有那筆提交(還沒提交)回 None;git 查不動或舊版本抓不到丟例外,不能回 None——呼叫端會當成還沒提交而略過比對。
    高風險測試證據加嚴的 _HIGH_RISK_EVIDENCE_SINCE 也用這支(同一種守衛,不另寫一套)。"""
    git = _cap_fetch_history(rr, "scripts/lumos")
    return git("log", "-1", "--no-show-signature", "-G", rf"^{const} = ", "--format=%cs", "--", "scripts/lumos").strip() or None


def t_cap_since_last_change_sees_value_edit():
    """[代碼審 r1 F2] 新鮮度守衛看得到「只改常數的值」那次提交;常數日當天的提交不算新鮮(要早於常數日)。"""
    import subprocess as _sp
    d = Path(tempfile.mkdtemp(prefix="gctl-capsince-")).resolve()
    (d / "scripts").mkdir()

    def commit(val, date):
        (d / "scripts" / "lumos").write_text(f'x = 1\n_CAP_WORLD_CHECK_SINCE = "{val}"\ny = 2\n', encoding="utf-8")
        env = dict(_os_mod.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
        _sp.run(["git", "-C", str(d), "add", "-A"], capture_output=True)
        _sp.run(["git", "-C", str(d), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "c", "--no-verify"], capture_output=True, env=env)
    _sp.run(["git", "init", "-q", str(d)], capture_output=True)
    commit("2026-11-05T00:00:00+08:00", "2026-11-04T10:00:00+08:00")
    commit("2026-11-06T00:00:00+08:00", "2026-11-10T10:00:00+08:00")
    check("F2 只改值的提交也看得到", _cap_since_last_change_day(d) == "2026-11-10", _cap_since_last_change_day(d))
    check("F2 守衛的比法:提交日要早於常數日(同日不算)", not _cap_since_fresh("2026-11-05", "2026-11-05T00:00:00+08:00")
          and _cap_since_fresh("2026-11-04", "2026-11-05T00:00:00+08:00"))


def t_cap_since_partial_clone_fetches_once():
    """部分複製(舊版檔案內容用到才連網抓)裡查生效常數的歷史:缺的版本一次抓齊、不逐版連網;遠端連不上要丟例外講原因,不能回 None 被當成「還沒提交」。
    翻紅釘:拿掉先抓齊那一步 → ①紅;失敗時回 None → ③紅。"""
    import subprocess as _sp
    d = Path(tempfile.mkdtemp(prefix="gctl-cappart-")).resolve()
    src = d / "src"
    (src / "scripts").mkdir(parents=True)

    def git(root, *args, **env):
        r = _sp.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", *args], capture_output=True, text=True, env={**_os_mod.environ, **env})
        check(f"★前置★ git {args[0]} 成功", r.returncode == 0, r.stderr[-300:])
    git(d, "init", "-q", str(src))
    key = d / "key"         # 真的簽章:設了「記錄預設顯示簽章」時,git log 會多印一行驗章結果
    kg = _sp.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "t", "-f", str(key)], capture_output=True, text=True)
    check("★前置★ 簽章用的金鑰做得出來", kg.returncode == 0, kg.stderr[-300:])
    (d / "signers").write_text("t@t " + key.with_suffix(".pub").read_text(encoding="utf-8"), encoding="utf-8")
    for i in range(6):      # 常數只在第一版改過,往回查要翻完六版
        (src / "scripts" / "lumos").write_text(f'x = {i}\n_CAP_WORLD_CHECK_SINCE = "2026-11-05"\n', encoding="utf-8")
        date = f"2026-11-0{i + 1}T10:00:00+08:00"
        git(src, "add", "-A")
        git(src, "-c", "gpg.format=ssh", "-c", f"user.signingkey={key}", "commit", "-S", "-qm", "c", "--no-verify", GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    git(src, "config", "uploadpack.allowFilter", "true")
    git(src, "config", "uploadpack.allowAnySHA1InWant", "true")

    def clone(name):
        git(d, "clone", "-q", "--filter=blob:none", "-o", "my.remote", src.as_uri(), str(d / name))
        return d / name, lambda: len(list((d / name / ".git/objects/pack").glob("*.promisor")))
    c, packs = clone("a")
    conf = c / ".git" / "config"      # 前面多一個不是補抓來源的遠端;記錄預設顯示簽章
    conf.write_text('[remote "a b"]\n\tpromisor = false\n[log]\n\tshowSignature = true\n'
                    f'[gpg "ssh"]\n\tallowedSignersFile = {d / "signers"}\n' + conf.read_text(encoding="utf-8"), encoding="utf-8")
    before = packs()
    day = _cap_since_last_change_day(c)
    check("①缺的五個舊版本一次抓齊,只多一個包", day == "2026-11-01" and packs() == before + 1, (day, before, packs()))
    check("②抓齊之後再查不連網", _cap_since_last_change_day(c) == day and packs() == before + 1, packs())
    check("②常數沒出現過 → None(還沒提交)", _cap_since_last_change_day(c, "_NO_SUCH_CONST") is None)
    c, _ = clone("b")
    git(c, "remote", "set-url", "my.remote", (d / "gone").as_uri())
    try:
        got = _cap_since_last_change_day(c)
    except RuntimeError as e:
        got = str(e)
    check("③遠端連不上 → 丟例外,講明沒驗到與 git 的原因", "這支沒驗到" in str(got) and "fetch 失敗" in str(got) and "gone" in str(got), got)


def _cap_since_fresh(day, since):
    return day < since[:10]


@_cap_real_cutoff
def t_cap_retro_fix_cmd_world_fill_everywhere():
    """[代碼審 r1 架構 A3] 要求情況而回顧沒有時,doctor、retro-stats 的修法行也提醒補 world_check(跟擋下訊息、處置閘同一句)。"""
    import json as _j
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide_at(c, _CR_TS_REQ)
    fill = "寫進回顧的 world_check"
    r = run(c["vault"], "loop", "retro-stats", "--json", "--repo", str(c["root"]))
    d = _j.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
    cmds = [x.get("cmd", "") for x in (d.get("names") or {}).get("none") or []]
    check("A3 retro-stats 的修法行提醒補 world_check", any(fill in x for x in cmds), repr(cmds)[:300])
    r = run(c["vault"], "doctor", "--verbose")
    check("A3 doctor I2 的修法行提醒補 world_check", fill in r.stdout, r.stdout[-800:])


def t_cap_world_since_parseable_and_fresh():
    """[做法 7] 生效常數帶時區、解得開;最後一次改到常數那一行的提交日期早於常數日期(同日不算)
    (實作拖到常數之後才合併、或 rebase 改了提交日,這支會紅,逼人把常數改成新的合併日隔天;淺複製或讀不到歷史時跳過)。"""
    import subprocess as _sp
    m = _load_lumos()
    since = m._CAP_WORLD_CHECK_SINCE
    check("常數用 _loop_ts_key 解得開(帶時區)", m._loop_ts_key(since) is not None, since)
    rr = Path(__file__).resolve().parent.parent
    sh = _sp.run(["git", "-C", str(rr), "rev-parse", "--is-shallow-repository"], capture_output=True, text=True)
    if sh.returncode != 0 or sh.stdout.strip() != "false":
        return
    day = _cap_since_last_change_day(rr)
    if not day:
        return      # 還沒提交(工作目錄裡剛加)時沒有那筆提交
    check("最後一次改到生效常數的提交日早於常數日期", _cap_since_fresh(day, since), f"提交日 {day}、常數 {since}")


def t_high_risk_since_fresh():
    """[高風險測試證據加嚴 生效日] 生效常數是純日期;最後一次改到常數那一行的提交日早於常數日(同日不算)
    (實作拖到常數之後才合併、或 rebase 改了提交日,這支會紅,逼人把常數改成新的合併日隔天;淺複製或讀不到歷史時跳過;同 t_cap_world_since_parseable_and_fresh)。"""
    import subprocess as _sp
    m = _load_lumos()
    since = m._HIGH_RISK_EVIDENCE_SINCE
    check("常數是 YYYY-MM-DD 純日期", m._DAY_RE.fullmatch(since) is not None, since)
    rr = Path(__file__).resolve().parent.parent
    sh = _sp.run(["git", "-C", str(rr), "rev-parse", "--is-shallow-repository"], capture_output=True, text=True)
    if sh.returncode != 0 or sh.stdout.strip() != "false":
        return
    day = _cap_since_last_change_day(rr, "_HIGH_RISK_EVIDENCE_SINCE")
    if not day:
        return      # 還沒提交(工作目錄裡剛加)時沒有那筆提交
    check("最後一次改到生效常數的提交日早於常數日期", _cap_since_fresh(day, since), f"提交日 {day}、常數 {since}")


def t_manuals_world_direction_sync():
    """[S8] 到頂流程的每一個同步點(逐處比對,同一個檔兩處就兩處都要)都含先查方向;〈修前先查世界〉含同類連兩輪查方向;
    §9 派工詞的不要填清單含 world_check。"""
    rr = Path(__file__).resolve().parent.parent
    sk = rr / "skills"
    points = [
        (sk / "lumos-design-loop" / "SKILL.md", "到頂沒過 → 停", "先查方向"),
        (sk / "lumos-design-loop" / "reference.md", "到頂仍未收斂", "先查方向"),
        (sk / "lumos-code-loop" / "SKILL.md", "到頂沒過 → 停", "先查方向"),
        (sk / "lumos-code-loop" / "reference.md", "到頂還沒收斂", "先查方向"),
        (sk / "lumos-project-notes" / "commands" / "05-設計審查迴圈.md", "跑滿上限沒過,人裁決定", "先查方向"),
        (sk / "lumos-project-notes" / "commands" / "05-設計審查迴圈.md", "記了人裁,要寫跑滿回顧", "world_check"),
        (sk / "lumos-project-notes" / "commands" / "05-設計審查迴圈.md", "跑滿上限還沒過", "先查方向"),
        (sk / "lumos-project-notes" / "commands" / "06-代碼審與推送.md", "lumos loop retro-stats --json", "world_verdicts"),
        (rr / "README.en.md", "lumos loop cap-decision", "check the direction"),
        (rr / "docs" / "指令參考.md", "lumos loop cap-decision", "先查方向"),
        (rr / "docs" / "command-reference.md", "lumos loop cap-decision", "check the direction"),
        (rr / "docs" / "心智模型.md", "沒過:再開一輪", "先查方向"),
    ]
    for p, anchor, needle in points:
        lines = [ln for ln in _skill_doc_text(rr, p.relative_to(rr).as_posix()).splitlines() if anchor in ln]
        check(f"S8 {p.name}「{anchor}」至少一處", bool(lines), str(p))
        for ln in lines:
            check(f"S8 {p.name}「{anchor}」那一處含「{needle}」", needle in ln, ln[:300])
    for name in ("lumos-design-loop", "lumos-code-loop"):
        t = _skill_doc_text(rr, f"skills/{name}/SKILL.md")
        ln = next((x for x in t.splitlines() if "**修前先查世界**" in x), "")
        check(f"S8 {name}〈修前先查世界〉含同類連兩輪查方向", "連續兩輪" in ln and "方向:對|要換|判不準" in ln, ln[:400])
    t = (sk / "lumos-design-loop" / "templates.md").read_text(encoding="utf-8")
    ln = next((x for x in t.splitlines() if x.startswith("不要填:")), "")
    check("S8 §9 派工詞的不要填清單含 world_check", "world_check" in ln, ln)
    code_step4 = next((x for x in _skill_doc_text(rr, "skills/lumos-code-loop/SKILL.md").splitlines()
                       if "同類第二次被打穿就換形狀" in x), "")
    check("S8 代碼審第 4 步換形狀前先查方向", "先查方向" in code_step4 or "查方向" in code_step4, code_step4[:300])


@_cap_real_cutoff
def t_cap_retro_record_blocks_new_round():
    """[S1] extra-round 而回顧不合格 → 新一輪第一席回 2、不寫帳、落 cap-retro-missing;合格或跳過照常;同輪後續席與沒人裁的迴圈不擋。"""
    c = _cr_repo()
    _cr_loop(c)
    _cr_loop(c, loop="cry")
    r = _cr_decide(c)
    check("S1 前置:人裁記得進去", r.returncode == 0, r.stdout + r.stderr)
    n0 = _cr_canary_n(c)
    r = _cr_record(c, "r4")
    check("S1 新一輪第一席回 2", r.returncode == 2, f"rc={r.returncode} {r.stdout} {r.stderr}")
    check("S1 不寫帳", _cr_canary_n(c) == n0, "")
    check("S1 落一筆 cap-retro-missing 的 canary blocked", len(_cr_blocked(c, "cap-retro-missing")) == 1, str(_cr_gov(c, "canary")))
    check("S1 印 --template 指令", "--template" in r.stderr, r.stderr)
    check("S1 不丟堆疊", "Traceback" not in r.stderr, r.stderr[-300:])
    r = _cr_record(c, "r3")
    check("S1 同一輪(已在帳上)的後續席不擋", r.returncode == 0, r.stderr[-400:])
    r = _cr_record(c, "r4", loop="cry")
    check("S1 沒有人裁紀錄的迴圈不擋", r.returncode == 0, r.stderr[-400:])
    _cr_write_retro(c)
    r = _cr_retro(c, "--record")
    check("S1 前置:回顧記得進去", r.returncode == 0, r.stdout + r.stderr)
    r = _cr_record(c, "r4")
    check("S1 回顧合格 → 照常寫帳", r.returncode == 0, r.stderr[-400:])
    r = _cr_record(c, "r4", auditor="s8-sonnet")
    check("S1 同一輪第二席不擋", r.returncode == 0, r.stderr[-400:])
    c2 = _cr_repo()
    _cr_loop(c2)
    _cr_decide(c2)
    r = _cr_retro(c2, "--skip", "--note", "人裁說這次不寫回顧直接再開一輪")
    check("S1 前置:跳過記得進去", r.returncode == 0, r.stdout + r.stderr)
    r = _cr_record(c2, "r4")
    check("S1 已跳過 → 照常寫帳", r.returncode == 0, r.stderr[-400:])


@_cap_real_cutoff
def t_cap_retro_accept_risk_blocks_new_round():
    """[S2] 最新人裁是 accept-risk → 新一輪回 2、落 cap-accept-risk、叫人先記 extra-round;--skip 解不了。"""
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide(c, decision="accept-risk", note="人裁接受剩下的風險不再開一輪")
    n0 = _cr_canary_n(c)
    r = _cr_record(c, "r4")
    check("S2 接受風險後再開一輪回 2", r.returncode == 2, f"rc={r.returncode} {r.stderr}")
    check("S2 不寫帳", _cr_canary_n(c) == n0, "")
    check("S2 落 cap-accept-risk", len(_cr_blocked(c, "cap-accept-risk")) == 1, str(_cr_gov(c, "canary")))
    check("S2 叫人先記 extra-round", "extra-round" in r.stderr, r.stderr)
    _cr_retro(c, "--skip", "--note", "人裁說這次不寫回顧直接結束")
    r = _cr_record(c, "r4")
    check("S2 --skip 解不了接受風險的擋下", r.returncode == 2 and len(_cr_blocked(c, "cap-accept-risk")) == 2, r.stderr)
    _cr_decide(c, decision="extra-round", note="人裁改成破例再開一輪看最後修正")
    r = _cr_record(c, "r4")
    check("S2 改記 extra-round 後,舊的跳過不算 → 回顧不合格擋", r.returncode == 2 and len(_cr_blocked(c, "cap-retro-missing")) == 1, r.stderr)
    _cr_retro(c, "--skip", "--note", "人裁說這次不寫回顧直接再開一輪")
    r = _cr_record(c, "r4")
    check("S2 對最新人裁跳過後照常寫帳", r.returncode == 0, r.stderr[-400:])


def _cr_disposal_lines(out):
    return [ln for ln in out.splitlines() if ln.startswith("[disposal] ") and "跑滿回顧" not in ln]


@_cap_real_cutoff
def t_cap_retro_gate_fails_without_retro():
    """[S3] 要回顧的迴圈回顧不合格 → 第八步 ✗(分沒有與過期)、整體 FAIL、印 --template;其餘七步判定不變。"""
    c = _cr_repo()
    _cr_loop(c)
    base = _cr_gate(c)
    check("S3 前置:沒人裁時處置閘過", base.returncode == 0 and "DISPOSAL GATE PASS" in base.stdout, base.stdout[-600:] + base.stderr[-300:])
    _cr_decide(c)
    r = _cr_gate(c)
    s8 = _cr_step8(r.stdout)
    check("S3 第八步 ✗ 並說沒有", "✗" in s8 and "沒有" in s8, s8 or r.stdout[-600:])
    check("S3 整體 FAIL、退出碼 1、原因列出跑滿回顧", r.returncode == 1 and "DISPOSAL GATE FAIL" in r.stdout and "跑滿回顧" in r.stdout.split("DISPOSAL GATE FAIL")[-1], r.stdout[-400:])
    check("S3 印 --template 指令", "--template" in r.stdout, r.stdout[-400:])
    check("S3 其餘七步的判定行不變", _cr_disposal_lines(r.stdout) == _cr_disposal_lines(base.stdout),
          "\n".join(_cr_disposal_lines(r.stdout)) + "\n---\n" + "\n".join(_cr_disposal_lines(base.stdout)))
    p = _cr_write_retro(c)
    _cr_retro(c, "--record")
    p.write_text(p.read_text(encoding="utf-8").replace("同一族的出口", "同一族出口"), encoding="utf-8")
    r = _cr_gate(c)
    s8 = _cr_step8(r.stdout)
    check("S3 記了之後回顧檔被改 → 第八步 ✗ 並說過期", "✗" in s8 and "過期" in s8 and r.returncode == 1, s8 or r.stdout[-400:])


@_cap_real_cutoff
def t_cap_retro_gate_binds_latest_decision():
    """[S4] 最新人裁之後最新一筆是指紋相符的 recorded 或 skipped → ✓;recorded 後檔被改 → ✗ 叫重新 --record;早於最新人裁的不算。"""
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide(c)
    p = _cr_write_retro(c)
    r = _cr_retro(c, "--record")
    check("S4 前置:回顧記得進去", r.returncode == 0, r.stdout + r.stderr)
    r = _cr_gate(c)
    s8 = _cr_step8(r.stdout)
    check("S4 recorded 指紋相符 → ✓ 已記回顧,整體過", "✓" in s8 and "已記回顧" in s8 and r.returncode == 0, s8 or r.stdout[-500:])
    p.write_text(p.read_text(encoding="utf-8").replace("同一族的出口", "同一族出口"), encoding="utf-8")
    r = _cr_gate(c)
    s8 = _cr_step8(r.stdout)
    check("S4 recorded 之後檔被改 → ✗ 並叫人重新 --record", "✗" in s8 and "--record" in r.stdout and r.returncode == 1, s8 + r.stdout[-300:])
    _cr_retro(c, "--skip", "--note", "人裁說這次不寫回顧直接再開一輪")
    r = _cr_gate(c)
    s8 = _cr_step8(r.stdout)
    check("S4 最新一筆是 skipped → ✓ 已跳過", "✓" in s8 and "已跳過" in s8 and r.returncode == 0, s8)
    _cr_decide(c, note="人裁第二次決定再破例開一輪")
    r = _cr_gate(c)
    s8 = _cr_step8(r.stdout)
    check("S4 早於最新人裁的跳過與回顧不算 → ✗", "✗" in s8 and r.returncode == 1, s8)
    p.write_text(__import__("json").dumps(_cr_retro_doc(c), ensure_ascii=False), encoding="utf-8")
    _cr_retro(c, "--record")
    r = _cr_gate(c)
    check("S4 對最新人裁重新 --record → ✓", "✓" in _cr_step8(r.stdout) and r.returncode == 0, _cr_step8(r.stdout))


@_cap_real_cutoff
def t_cap_retro_out_of_scope_not_checked():
    """[S5] 沒人裁、沒卷證資料夾、回放或凍結任一趟 → 第八步印 — 附原因,不讀回顧檔。"""
    import json as _j, subprocess as _sp, io, contextlib
    c = _cr_repo()
    _cr_loop(c)
    r = _cr_gate(c)
    s8 = _cr_step8(r.stdout)
    check("S5 沒有人裁紀錄 → — 附原因", "—" in s8 and "沒有人裁紀錄" in s8, s8 or r.stdout[-400:])
    c2 = _cr_repo()
    _cr_loop(c2, folder=False)
    r = _cr_decide(c2)
    check("S5 沒卷證資料夾照記人裁、印不需要回顧", r.returncode == 0 and "不需要回顧" in r.stdout, r.stdout + r.stderr)
    check("S5 不代建卷證資料夾(記人裁後)", not (c2["root"] / "governance" / "review-reports" / "crx").exists(), "")
    r = _cr_gate(c2)
    s8 = _cr_step8(r.stdout)
    check("S5 沒有卷證資料夾 → — 附原因", "—" in s8 and "卷證資料夾" in s8, s8 or r.stdout[-400:])
    # 實作期發現:處置閘 roster 尾端會自己 mkdir 卷證資料夾;空資料夾(沒有帳上的席報告)仍算沒有卷證資料夾
    (c2["root"] / "governance" / "review-reports" / "crx").mkdir(parents=True, exist_ok=True)
    r = _cr_gate(c2)
    s8 = _cr_step8(r.stdout)
    check("S5 只有空資料夾(被代建)→ 仍是 — 附原因", "—" in s8 and "卷證資料夾" in s8, s8 or r.stdout[-400:])
    # 回放/凍結:不讀回顧檔(判定函式被換成會炸的,仍印 —)
    _cr_decide(c)
    m = _load_lumos()
    m._cap_retro_status = lambda *a, **k: (_ for _ in ()).throw(AssertionError("不該讀"))
    rows = c["loops"]["crx"]["rows"]
    for label, kw in (("回放/凍結第二趟(spec_sha_override)", {"spec_sha_override": c["hsp"]}),
                      ("凍結第一趟(多帶的參數)", {"retro_skip": True})):
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                rc = m._loop_status_disposal(rows, "crx", str(c["spec"]), 0, c["root"], readonly=True, **kw)
        except Exception as e:
            rc = f"例外 {e!r}"
        s8 = _cr_step8(buf.getvalue())
        check(f"S5 {label} → — 不讀回顧檔", "—" in s8 and rc in (0, 1), f"rc={rc} {s8 or buf.getvalue()[-300:]}")
    # 真跑一次凍結 + 回放:沒回顧也不讓凍結判定帶第八步
    for _c in (["add", "-A"], ["commit", "-qm", "evidence"]):
        _sp.run(["git", "-C", str(c["root"]), *_c], capture_output=True)
    r = run(c["vault"], "loop", "replay", "crx", "--freeze", "--spec", str(c["spec"]), "--repo", str(c["root"]))
    vf = c["root"] / "governance" / "replay" / "crx" / "verdict.json"
    v = _j.loads(vf.read_text(encoding="utf-8")) if vf.exists() else {}
    check("S5 凍結判定不涵蓋第八步(沒回顧仍凍成 rc0、fails 不含跑滿回顧)",
          r.returncode == 0 and v.get("verdict", {}).get("rc") == 0 and "跑滿回顧" not in str(v.get("verdict")), r.stdout[-400:] + r.stderr[-300:])
    r = run(c["vault"], "loop", "replay", "crx", "--golden", str(vf), "--repo", str(c["root"]))
    check("S5 回放一致(第八步不重判)", r.returncode == 0, r.stdout[-400:] + r.stderr[-300:])
    # 帳上沒有 result_sha256 時凍結第二趟的 spec_sha_override 是空的,只靠它擋不住第八步(代碼審 r1 合約席)
    c3 = _cr_repo()
    _cr_loop(c3)
    _lg = c3["docs"] / ".canary-log.jsonl"
    _rows3 = [_j.loads(x) for x in _lg.read_text(encoding="utf-8").splitlines() if x.strip()]
    for _r3 in _rows3:
        _r3.pop("result_sha256", None)
        _r3.pop("reviewed_sha256", None)
    _lg.write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in _rows3), encoding="utf-8")
    _cr_decide(c3)
    for _c in (["add", "-A"], ["commit", "-qm", "evidence"]):
        _sp.run(["git", "-C", str(c3["root"])] + _c, capture_output=True)
    r = run(c3["vault"], "loop", "replay", "crx", "--freeze", "--spec", str(c3["spec"]), "--repo", str(c3["root"]))
    vf3 = c3["root"] / "governance" / "replay" / "crx" / "verdict.json"
    v3 = _j.loads(vf3.read_text(encoding="utf-8")) if vf3.exists() else {}
    check("S5 帳上沒有 result_sha256 時凍結判定也不帶第八步",
          r.returncode == 0 and v3.get("verdict") is not None and "跑滿回顧" not in str(v3.get("verdict")), r.stdout[-400:] + r.stderr[-300:] + str(v3.get("verdict")))


@_cap_real_cutoff
def t_cap_retro_loop_next_hint():
    """[S6] loop next 判到 cap-reached → 多印記人裁指令;已有人裁而回顧不合格印 --template;合格印已記;階段與退出碼不變。"""
    import json as _j
    c = _cr_repo()
    _cr_loop(c)
    c["spec"].write_text(_CR_SPEC_TEXT + "審後又改了一行。\n", encoding="utf-8")   # G3 不過 → 處置閘沒過 → cap-reached

    def nxt(*extra):
        return run(c["vault"], "loop", "next", "crx", "--spec", str(c["spec"]), "--repo", str(c["root"]), *extra)
    r = nxt()
    check("S6 前置:階段 cap-reached、退出碼 1", "現在狀態 cap-reached" in r.stdout and r.returncode == 1, r.stdout[-500:] + r.stderr[-300:])
    check("S6 多印記人裁的指令", "cap-decision" in r.stdout and "extra-round" in r.stdout and "accept-risk" in r.stdout, r.stdout[-600:])
    _cr_decide(c)
    r = nxt()
    check("S6 已有人裁、回顧不合格 → 印 --template", "--template" in r.stdout and "現在狀態 cap-reached" in r.stdout and r.returncode == 1, r.stdout[-600:])
    rj = nxt("--json")
    d = _j.loads(rj.stdout) if rj.stdout.strip().startswith("{") else {}
    check("S6 --json 階段不變且帶 cap_retro", d.get("phase") == "cap-reached" and d.get("cap_retro"), rj.stdout[-400:])
    _cr_retro(c, "--skip", "--note", "人裁說這次不寫回顧直接再開一輪")
    r = nxt()
    check("S6 回顧合格 → 印回顧已記", "回顧已記" in r.stdout and r.returncode == 1, r.stdout[-600:])


@_cap_real_cutoff
def t_cap_retro_decision_preconditions():
    """[S7] cap-decision 的前提:範圍、到上限、編號、理由;合格寫帶 loop/decision/rounds 的人裁紀錄;寫不進去回 1。"""
    import os as _o, stat as _st
    c = _cr_repo()
    _cr_loop(c, loop="lite", tier="light")
    _cr_loop(c, loop="seq", with_round=False)
    _cr_loop(c, loop="old", ts="2026-08-20T10:00:00+08:00")
    _cr_loop(c, loop="short", n_rounds=2)
    _cr_loop(c)
    for lp, why in (("lite", "light"), ("seq", "循序"), ("old", "2026-08-26 前開"), ("short", "還沒到上限")):
        r = _cr_decide(c, loop=lp)
        check(f"S7 {why} → 回 2 不寫帳", r.returncode == 2 and not _cr_gov(c, "loop-retro"), f"rc={r.returncode} {r.stderr[-200:]}")
    for bad in ("", "   ", ".", "a/b", "x..y", "a\\b"):
        r = run(c["vault"], "loop", "cap-decision", bad, "--decision", "extra-round", "--note", "人裁決定破例再開一輪看最後修正",
                "--repo", str(c["root"]))
        check(f"S7 編號 {bad!r} 不合格 → 回 2", r.returncode == 2 and "Traceback" not in r.stderr, f"rc={r.returncode} {r.stderr[-200:]}")
    r = _cr_decide(c, note="太短了")
    check("S7 理由不足 10 字 → 回 2", r.returncode == 2 and not _cr_gov(c, "loop-retro"), r.stderr[-200:])
    r = _cr_decide(c)
    ev = _cr_gov(c, "loop-retro")
    check("S7 合格 → 回 0 並寫一筆人裁紀錄", r.returncode == 0 and len(ev) == 1 and ev[0].get("kind") == "cap-decision", r.stdout + r.stderr)
    check("S7 人裁紀錄帶 loop/decision/rounds 結構化欄位",
          ev and ev[0].get("loop") == "crx" and ev[0].get("decision") == "extra-round" and ev[0].get("rounds") == ["r1", "r2", "r3"], str(ev))
    c2 = _cr_repo()
    _cr_loop(c2, folder=False)
    r = _cr_decide(c2)
    check("S7 卷證資料夾不存在 → 照記並印不需要回顧", r.returncode == 0 and "不需要回顧" in r.stdout and len(_cr_gov(c2, "loop-retro")) == 1, r.stdout)
    gl = c["docs"] / ".governance-log.jsonl"
    _o.chmod(gl, _st.S_IRUSR)
    try:
        if _o.access(gl, _o.W_OK):
            check("S7 寫不進去(環境是 root,唯讀模擬不了,略過)", True)
        else:
            r = _cr_decide(c)
            check("S7 寫不進去 → 回 1 並說沒記到", r.returncode == 1 and "沒記到" in r.stderr, f"rc={r.returncode} {r.stderr}")
    finally:
        _o.chmod(gl, _st.S_IRUSR | _st.S_IWUSR)


@_cap_real_cutoff
def t_cap_retro_check_rejects_each_defect():
    """[S8] --check 逐項擋:族別、輪次、族輪次、證據、起草者、other 說明、none 理由、型別;逐條列出。"""
    import copy as _cp, os as _o
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide(c)
    _cr_write_retro(c)
    r = _cr_retro(c, "--check")
    check("S8 前置:合格的回顧 --check 回 0", r.returncode == 0, r.stdout + r.stderr)
    rdir = c["loops"]["crx"]["rdir"]
    (rdir / "not-a-report.md").write_text("x", encoding="utf-8")
    base = _cr_retro_doc(c)

    def mut(fn):
        d = _cp.deepcopy(base)
        fn(d)
        return d
    cases = [
        ("family 不在固定清單", lambda d: d["families"][0].__setitem__("family", "bogus"), "family"),
        ("rounds 不等於最新人裁", lambda d: d.__setitem__("rounds", ["r1", "r2"]), "rounds"),
        ("rounds 順序不同也不行", lambda d: d.__setitem__("rounds", ["r3", "r2", "r1"]), "rounds"),
        ("families[].rounds 不在回顧輪次內", lambda d: d["families"][0].__setitem__("rounds", ["r9"]), "r9"),
        ("evidence 不是這個編號帳上的報告", lambda d: d["families"][0].__setitem__("evidence", ["governance/review-reports/crx/not-a-report.md"]), "evidence"),
        ("drafted_by 等於 completed_by", lambda d: d.__setitem__("completed_by", d["drafted_by"]), "drafted_by"),
        ("drafted_by 是這個編號的審查席", lambda d: d.__setitem__("drafted_by", "s1-sonnet"), "審查席"),
        ("other 沒附說明", lambda d: d["families"][0].update({"family": "other", "note": "短"}), "other"),
        ("changes 的 none 沒附理由", lambda d: d.__setitem__("changes", [{"target": "none"}]), "reason"),
        ("欄位型別不對(why_cap 是數字)", lambda d: d.__setitem__("why_cap", 123), "why_cap"),
        ("欄位型別不對(families 不是清單)", lambda d: d.__setitem__("families", "x"), "families"),
        ("why_cap 不足 20 字", lambda d: d.__setitem__("why_cap", "太短"), "why_cap"),
        ("changes 的 change 不足 10 字", lambda d: d["changes"][0].__setitem__("change", "短"), "change"),
        ("loop 不等於指令給的編號", lambda d: d.__setitem__("loop", "CRX"), "loop"),
    ]
    for label, fn, kw in cases:
        _cr_write_retro(c, mut(fn))
        r = _cr_retro(c, "--check")
        check(f"S8 {label} → 回 1 並點名 {kw}", r.returncode == 1 and kw in r.stdout and "Traceback" not in r.stderr,
              f"rc={r.returncode} {r.stdout[-300:]} {r.stderr[-200:]}")
    _o.remove(rdir / "r1-s1.md")
    _cr_write_retro(c, mut(lambda d: d["families"][0].update({"rounds": ["r1"], "evidence": ["governance/review-reports/crx/r1-s1.md"]})))
    r = _cr_retro(c, "--check")
    check("S8 evidence 是帳上報告但檔已不存在 → 回 1", r.returncode == 1 and "evidence" in r.stdout, r.stdout[-300:])
    _cr_write_retro(c, mut(lambda d: (d["families"][0].__setitem__("family", "bogus"), d.__setitem__("completed_by", d["drafted_by"]))))
    r = _cr_retro(c, "--check")
    _bad = [ln for ln in r.stdout.splitlines() if ln.strip().startswith("✗")]
    check("S8 多個缺陷逐條列出", r.returncode == 1 and len(_bad) >= 2, r.stdout[-400:])
    _cr_write_retro(c, mut(lambda d: d["families"][0].__setitem__("evidence", [
        "./governance/review-reports/crx//r2-s1.md", str(c["root"] / "governance" / "review-reports" / "crx" / "r3-s1.md")])))
    r = _cr_retro(c, "--check")
    check("S8 證據路徑正規化(./、重複斜線、repo 內絕對路徑)後收", r.returncode == 0, r.stdout[-400:])


@_cap_real_cutoff
def t_cap_retro_bad_file_no_traceback():
    """[S9] 回顧檔讀不到、不是 UTF-8、不是 JSON、根不是物件、超過 256KB → --check 回 1 印原因不丟堆疊;retro-stats 與 doctor 只標那一個。"""
    import json as _j, hashlib as _h
    c = _cr_repo()
    _cr_loop(c)
    _cr_loop(c, loop="cry")
    _cr_decide(c)
    _cr_decide(c, loop="cry")
    r = _cr_retro(c, "--check")
    check("S9 讀不到 → 回 1 印原因", r.returncode == 1 and "讀不到" in r.stdout and "Traceback" not in r.stderr, r.stdout + r.stderr[-200:])
    for label, raw, kw in (("不是 UTF-8", b"\xff\xfe\x00bad", "UTF-8"), ("不是合法 JSON", b"{bad json", "JSON"),
                           ("根不是物件", b"[1, 2]", "物件"),
                           ("超過 256KB", _j.dumps({"x": "a" * 300000}).encode("utf-8"), "256KB")):
        _cr_write_retro(c, raw=raw)
        r = _cr_retro(c, "--check")
        check(f"S9 {label} → 回 1 印原因、不丟堆疊", r.returncode == 1 and kw in r.stdout and "Traceback" not in r.stderr,
              f"rc={r.returncode} {r.stdout[-200:]} {r.stderr[-200:]}")
    # crx 放一份壞檔、手造一筆指紋相符的 recorded(模擬記了之後才壞):統計與 doctor 只標它
    p = _cr_write_retro(c, raw=b"\xff\xfe\x00bad")
    with open(c["docs"] / ".governance-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps({"ts": "2026-10-05T10:00:00+08:00", "commit": "x", "gate": "loop-retro", "kind": "recorded", "hard": False,
                          "nodes": [], "loop": "crx", "path": str(p.relative_to(c["root"])),
                          "retro_sha256": _h.sha256(p.read_bytes()).hexdigest(), "rounds": ["r1", "r2", "r3"]}) + "\n")
    _cr_write_retro(c, loop="cry", doc=_cr_retro_doc(c, loop="cry"))
    _cr_retro(c, "--record", loop="cry")
    r = run(c["vault"], "loop", "retro-stats", "--json", "--repo", str(c["root"]))
    d = _j.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
    st = {x.get("loop"): x.get("state") for x in d.get("loops", [])}
    check("S9 retro-stats 不中斷:壞檔那個標過期、另一個照算", r.returncode == 0 and st.get("crx") == "stale" and st.get("cry") == "recorded"
          and "Traceback" not in r.stderr, r.stdout[-400:] + r.stderr[-300:])
    r = run(c["vault"], "doctor")
    check("S9 doctor 不中斷、列出壞檔那個迴圈", "Traceback" not in r.stderr and "crx" in r.stdout, r.stdout[-600:] + r.stderr[-300:])


@_cap_real_cutoff
def t_cap_retro_record_and_skip_write_gov_log():
    """[S10] --record 合格寫帶 loop/path/retro_sha256/rounds 的 recorded,不合格回 1 不寫;--skip 理由與人裁前提;寫不進去回 1。"""
    import hashlib as _h, os as _o, stat as _st
    c = _cr_repo()
    _cr_loop(c)
    _cr_loop(c, loop="cry")
    r = _cr_retro(c, "--skip", "--note", "人裁說這次不寫回顧直接再開一輪")
    check("S10 沒有人裁紀錄 → --skip 回 2", r.returncode == 2, r.stderr[-200:])
    _cr_decide(c)
    r = _cr_retro(c, "--record")
    check("S10 沒回顧檔 → --record 回 1 不寫帳", r.returncode == 1 and not [e for e in _cr_gov(c, "loop-retro") if e.get("kind") == "recorded"], r.stdout[-300:])
    _cr_write_retro(c, dict(_cr_retro_doc(c), why_cap="太短"))
    r = _cr_retro(c, "--record")
    check("S10 不合格 → --record 回 1 不寫帳", r.returncode == 1 and not [e for e in _cr_gov(c, "loop-retro") if e.get("kind") == "recorded"], r.stdout[-300:])
    p = _cr_write_retro(c)
    r = _cr_retro(c, "--record")
    ev = [e for e in _cr_gov(c, "loop-retro") if e.get("kind") == "recorded"]
    check("S10 合格 → 回 0 寫一筆 recorded", r.returncode == 0 and len(ev) == 1, r.stdout + r.stderr)
    check("S10 recorded 帶 loop/path/retro_sha256/rounds",
          ev and ev[0].get("loop") == "crx" and ev[0].get("path") == "governance/review-reports/crx/cap-retro.json"
          and ev[0].get("retro_sha256") == _h.sha256(p.read_bytes()).hexdigest() and ev[0].get("rounds") == ["r1", "r2", "r3"], str(ev))
    r = _cr_retro(c, "--skip", "--note", "太短")
    check("S10 --skip 理由不足 10 字 → 回 2", r.returncode == 2 and not [e for e in _cr_gov(c, "loop-retro") if e.get("kind") == "skipped"], r.stderr[-200:])
    r = _cr_retro(c, "--skip", "--note", "人裁說這次不寫回顧直接再開一輪")
    ev = [e for e in _cr_gov(c, "loop-retro") if e.get("kind") == "skipped"]
    check("S10 --skip 合格 → 寫一筆帶 loop/rounds/note 的 skipped",
          r.returncode == 0 and len(ev) == 1 and ev[0].get("loop") == "crx" and ev[0].get("rounds") == ["r1", "r2", "r3"]
          and "不寫回顧" in str(ev[0].get("note")), str(ev))
    gl = c["docs"] / ".governance-log.jsonl"
    _o.chmod(gl, _st.S_IRUSR)
    try:
        if _o.access(gl, _o.W_OK):
            check("S10 寫不進去(環境是 root,唯讀模擬不了,略過)", True)
        else:
            r = _cr_retro(c, "--record")
            check("S10 --record 寫不進去 → 回 1 並說沒記到", r.returncode == 1 and "沒記到" in r.stderr, f"rc={r.returncode} {r.stderr}")
            r = _cr_retro(c, "--skip", "--note", "人裁說這次不寫回顧直接再開一輪")
            check("S10 --skip 寫不進去 → 回 1 並說沒記到", r.returncode == 1 and "沒記到" in r.stderr, f"rc={r.returncode} {r.stderr}")
    finally:
        _o.chmod(gl, _st.S_IRUSR | _st.S_IWUSR)


@_cap_real_cutoff
def t_cap_retro_template_prefills_rounds():
    """[S11] --template 骨架到標準輸出、路徑與下一步到標準錯誤、rounds 依最新人裁;context 帳壞印 null;沒人裁回 2。"""
    import json as _j
    c = _cr_repo()
    _cr_loop(c)
    r = _cr_retro(c, "--template")
    check("S11 沒有人裁紀錄 → 回 2", r.returncode == 2 and "cap-decision" in r.stderr, r.stderr[-300:])
    _cr_decide(c)
    r = _cr_retro(c, "--template")
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = None
    check("S11 標準輸出只有骨架 JSON", r.returncode == 0 and isinstance(d, dict), r.stdout[-300:] + r.stderr[-200:])
    d = d or {}
    check("S11 version/loop/rounds 已填好", d.get("version") == 2 and d.get("loop") == "crx" and d.get("rounds") == ["r1", "r2", "r3"], str(d)[:300])
    ctx = d.get("context") or {}
    check("S11 context 帶每輪折入與帳上報告", isinstance(ctx, dict) and len(ctx.get("rounds") or []) == 3
          and any("r2-s1.md" in str(x.get("report_path")) for x in ctx.get("reports") or []), str(ctx)[:300])
    check("S11 路徑與下一步印到標準錯誤", "cap-retro.json" in r.stderr and "--check" in r.stderr and "cap-retro.json" not in r.stdout, r.stderr)
    with open(c["docs"] / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps({"ts": "2026-09-20T11:00:00+08:00", "kind": "none", "loop": "crx", "round": 7, "auditor": "x", "token": "BAD"}) + "\n")
    r = _cr_retro(c, "--template")
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = {}
    check("S11 帳上欄位壞 → context 印 null、不丟堆疊", r.returncode == 0 and "context" in d and d["context"] is None
          and "Traceback" not in r.stderr, r.stdout[-300:] + r.stderr[-300:])


@_cap_real_cutoff
def t_cap_retro_stats_aggregates_families():
    """[S12] retro-stats 以迴圈為單位:人裁數(分種類、分級)、四種狀態與不適用、族別、行動項;狀態跟處置閘第八步一致。"""
    import json as _j
    c = _cr_repo()
    _cr_loop(c, loop="la")
    _cr_loop(c, loop="lb", tier="high")
    _cr_loop(c, loop="lc")
    _cr_loop(c, loop="ld")
    _cr_loop(c, loop="le", folder=False)
    for lp in ("la", "lb", "lc", "le"):
        _cr_decide(c, loop=lp)
    _cr_decide(c, loop="ld", decision="accept-risk", note="人裁接受剩下的風險不再開一輪")
    doc = _cr_retro_doc(c, loop="la")
    doc["families"].append({"family": "fix-induced", "rounds": ["r3"], "evidence": ["governance/review-reports/la/r3-s1.md"], "note": ""})
    _cr_write_retro(c, doc, loop="la")
    _cr_retro(c, "--record", loop="la")
    _cr_retro(c, "--skip", "--note", "人裁說這次不寫回顧直接再開一輪", loop="lb")
    p = _cr_write_retro(c, _cr_retro_doc(c, loop="ld"), loop="ld")
    _cr_retro(c, "--record", loop="ld")
    p.write_text(p.read_text(encoding="utf-8").replace("同一族的出口", "同一族出口"), encoding="utf-8")
    r = run(c["vault"], "loop", "retro-stats", "--json", "--repo", str(c["root"]))
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = {}
    t = d.get("totals") or {}
    check("S12 有人裁紀錄的迴圈總數", r.returncode == 0 and t.get("loops") == 5, r.stdout[-500:] + r.stderr[-300:])
    check("S12 分人裁種類", (t.get("by_decision") or {}) == {"extra-round": 4, "accept-risk": 1}, str(t))
    check("S12 分級", (t.get("by_tier") or {}).get("high") == 1 and (t.get("by_tier") or {}).get("standard") == 4, str(t))
    check("S12 已記回顧/已跳過/過期/沒有/不適用各 1",
          [t.get(k) for k in ("recorded", "skipped", "stale", "none", "not_applicable")] == [1, 1, 1, 1, 1], str(t))
    names = d.get("names") or {}
    check("S12 名單:沒有的附 --template 指令", any("lc" in x.get("loop", "") and "--template" in x.get("cmd", "") for x in names.get("none") or []), str(names)[:400])
    fam = d.get("families") or {}
    check("S12 族別出現的迴圈數與名單(分級)",
          (fam.get("same-family-unswept") or {}).get("loops") == ["la"] and (fam.get("fix-induced") or {}).get("count") == 1
          and (fam.get("same-family-unswept") or {}).get("by_tier", {}).get("standard") == ["la"], str(fam)[:400])
    acts = d.get("actions") or []
    check("S12 所有行動項逐條列出(含所屬迴圈)", any(a.get("loop") == "la" and a.get("target") == "dispatch" and a.get("change") for a in acts), str(acts)[:300])
    st = {x.get("loop"): x.get("state") for x in d.get("loops", [])}
    for lp, want in (("la", "✓"), ("lc", "✗"), ("ld", "✗")):
        g = _cr_gate(c, loop=lp)
        check(f"S12 {lp} 的狀態({st.get(lp)})跟處置閘第八步一致", want in _cr_step8(g.stdout), _cr_step8(g.stdout))
    r = run(c["vault"], "loop", "retro-stats", "--repo", str(c["root"]))
    check("S12 文字輸出列出各狀態", r.returncode == 0 and all(k in r.stdout for k in ("已記回顧", "已跳過", "過期", "沒有", "不適用", "same-family-unswept")), r.stdout[-600:])


@_cap_real_cutoff
def t_cap_retro_doctor_lists_missing():
    """[S13] doctor 列出要回顧但回顧沒有或過期的迴圈,不計入 issues。"""
    import re as _re
    c = _cr_repo()
    _cr_loop(c, loop="la")
    _cr_loop(c, loop="lc")
    _cr_loop(c, loop="ld")
    r0 = run(c["vault"], "doctor")

    def issues(out):
        m = _re.search(r"發現 (\d+) 個 issue", out)
        return int(m.group(1)) if m else (0 if "0 issues" in out else None)
    for lp in ("la", "lc", "ld"):
        _cr_decide(c, loop=lp)
    _cr_write_retro(c, _cr_retro_doc(c, loop="la"), loop="la")
    _cr_retro(c, "--record", loop="la")
    p = _cr_write_retro(c, _cr_retro_doc(c, loop="ld"), loop="ld")
    _cr_retro(c, "--record", loop="ld")
    p.write_text(p.read_text(encoding="utf-8").replace("同一族的出口", "同一族出口"), encoding="utf-8")
    r = run(c["vault"], "doctor", "--verbose")
    seg = r.stdout[r.stdout.find("跑滿回顧"):] if "跑滿回顧" in r.stdout else ""
    check("S13 doctor 有跑滿回顧這一段", bool(seg), r.stdout[-800:])
    check("S13 列出沒有與過期的迴圈並附 --template", "lc" in seg and "ld" in seg and "--template" in seg, seg[:600])
    check("S13 合格的不列", "retro la " not in seg and "loop retro la" not in seg, seg[:600])
    check("S13 不計入 issues", issues(r.stdout) == issues(r0.stdout) and issues(r0.stdout) is not None, f"{issues(r0.stdout)} → {issues(r.stdout)}")


def t_cap_retro_existing_gate_steps_unchanged():
    """[S15] 第八步上線後,既有處置閘相關測試維持綠(沒有人裁紀錄的迴圈,其餘七步與判定不變)。"""
    before = FAIL
    # 挑不超過單測時限的幾支(條款綁定 t_disposal_clause_gate 與 t_loop_replay_freeze_and_golden 各自另跑,太久不在這裡重跑)
    for fn in (t_loop_status_disposal_gate, t_loop_disposal_zero_findings, t_disposal_gate_requires_landing,
               t_disposal_cap_hint_without_changing_verdict, t_disposal_cap_hint_fail_open,
               t_loop_replay_ignores_spec_gate_rows):
        try:
            fn()
        except Exception as e:
            check(f"S15 {fn.__name__} 沒有例外", False, repr(e))
    check("S15 既有處置閘測試全綠", FAIL == before, f"多了 {FAIL - before} 條紅")


@_cap_real_cutoff
def t_cap_retro_bad_ledger_fail_closed():
    """[S17] 有人裁紀錄的迴圈審查帳讀不動 → canary record 新一輪回 2、印帳壞在哪、落 cap-ledger-bad;處置閘第八步 ✗;不丟堆疊;
    沒人裁、這個編號自己也有壞列的迴圈改由輪次規則擋(不落 cap-ledger-bad;2026-10-15 記帳與迴圈工具小修 d1);
    「跑滿回顧只擋有人裁紀錄的迴圈」由 t_cap_retro_only_blocks_decided_loops 用健康的迴圈守。"""
    import json as _j
    c = _cr_repo()
    _cr_loop(c)
    _cr_loop(c, loop="cry")
    _cr_decide(c)
    with open(c["docs"] / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps({"ts": "2026-09-20T11:00:00+08:00", "kind": "none", "loop": "crx", "round": 5, "auditor": "x", "token": "BAD"}) + "\n")
        f.write(_j.dumps({"ts": "2026-09-20T11:00:00+08:00", "kind": "none", "loop": "cry", "round": 5, "auditor": "x", "token": "BAD2"}) + "\n")
    n0 = _cr_canary_n(c)
    r = _cr_record(c, "r4")
    check("S17 輪次不是字串 → 新一輪回 2、不寫帳", r.returncode == 2 and _cr_canary_n(c) == n0, f"rc={r.returncode} {r.stderr[-300:]}")
    check("S17 印帳壞在哪、不丟堆疊", "輪次" in r.stderr and "Traceback" not in r.stderr, r.stderr[-400:])
    check("S17 落 cap-ledger-bad", len(_cr_blocked(c, "cap-ledger-bad")) == 1, str(_cr_gov(c, "canary")))
    g = _cr_gate(c)
    s8 = _cr_step8(g.stdout)
    check("S17 處置閘第八步 ✗ 並印原因、不丟堆疊", "✗" in s8 and "Traceback" not in g.stderr and g.returncode != 0, s8 + g.stdout[-300:] + g.stderr[-300:])
    r = _cr_record(c, "r4", loop="cry")
    # ★有意改變(2026-10-15 記帳與迴圈工具小修 d1)★:cry 這個編號自己有一列輪次不是字串,輪次規則判不了它的格式也擋(跟跑滿回顧無關,
    # 所以不落 cap-ledger-bad)。「跑滿回顧只擋有人裁紀錄的迴圈」改由 t_cap_retro_only_blocks_decided_loops 用健康的迴圈守。
    # 出口那條也因此要先把壞列修好:壞列在,輪次規則就擋,跟 --skip 無關。
    check("S17 沒有人裁紀錄、這個編號自己有壞列的迴圈:被輪次規則擋(rc2、講讀不懂),不落 cap-ledger-bad",
          r.returncode == 2 and len(_cr_blocked(c, "cap-ledger-bad")) == 1 and "讀不懂" in r.stderr, r.stderr[-300:])
    _cr_retro(c, "--skip", "--note", "人裁說帳壞了先跳過回顧再開一輪")
    _ledger_rows_edit(c["docs"] / ".canary-log.jsonl", "crx", lambda d: d.update(round="r3") if d.get("token") == "BAD" else None)
    r = _cr_record(c, "r4")
    check("S17 出口:--skip、把壞的那一列修好之後照常寫帳", r.returncode == 0, r.stderr[-300:])
    c2 = _cr_repo()
    _cr_loop(c2)
    _cr_decide(c2)
    with open(c2["docs"] / ".canary-log.jsonl", "ab") as f:
        f.write(b"\xff\xfe broken line\n")
    r = _cr_record(c2, "r4")
    check("S17 帳不是 UTF-8 → 回 2、印帳壞在哪、落 cap-ledger-bad、不丟堆疊",
          r.returncode == 2 and "UTF-8" in r.stderr and "Traceback" not in r.stderr and len(_cr_blocked(c2, "cap-ledger-bad")) == 1,
          f"rc={r.returncode} {r.stderr[-300:]}")
    g = _cr_gate(c2)
    s8 = _cr_step8(g.stdout)
    check("S17 帳不是 UTF-8 → 處置閘第八步 ✗、不丟堆疊", "✗" in s8 and "Traceback" not in g.stderr and g.returncode != 0, s8 + g.stderr[-300:])
