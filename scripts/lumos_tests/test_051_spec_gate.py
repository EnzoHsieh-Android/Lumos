# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_051_spec_gate:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 撤掉「不做清單不算風險」(Projects/撤掉不做清單不算風險_計劃)與規格閘推送前檢查的共用夾具 ──
# 判準來源:計劃的預期值表;預期都由夾具自己寫了哪幾行決定,不從被測函式導出。
_NG_TAIL = "\n## 驗收條款\n"   # body 後面先接一個二級標題,條款行才不會落進 body 那一節


def _ng_door(kg, name, body, fm=""):
    """寫一份帶四行已排除的計劃(body 放在條款前),跑 --no-run 回 stdout。"""
    _sg_plan2(kg, name, ["- [S1] 系統應回 200 [test:t_red]"], body=body, fm=fm)
    return run(kg, "spec-gate", f"Projects/{name}_計劃", "--no-run").stdout


def t_spec_gate_nogo_section_counts():
    """[撤掉不做清單不算風險 S1] 「## 不做」清單裡的危險詞照算:只有那裡寫「不做退款」、四類已排除都齊 → 風險高,訊號點名退款與那一行的行號;
    標題怎麼寫(編號前綴、尾端括號)、中文或英文的不做句都一樣。對照:清單沒有危險詞 → 風險低。判準:夾具自己寫的那一行在第幾行。"""
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ng1")
    out = _ng_door(kg, "甲", "## 不做\n\n- 不做退款(d2)\n" + _NG_TAIL)
    no = (kg / "Projects" / "甲_計劃.md").read_text(encoding="utf-8").split("\n").index("- 不做退款(d2)") + 1
    check("① 只在不做清單寫退款 → 風險高、點名退款與第幾行", "[spec-gate] 計劃風險: 高" in out and f"關鍵字「退款」(第 {no} 行" in out, out[-600:])
    for i, body in enumerate(("## 一、不做\n- 不做退款\n", "## 不做(這一版)\n- 本期不做扣款\n", "## 不做\n- out of scope: refunds\n", "## 不做\n- 不做匯出\n  - 不做部分退款\n")):
        out = _ng_door(kg, f"變{i}", body + _NG_TAIL)
        check(f"② {body!r} → 風險高", "[spec-gate] 計劃風險: 高" in out, out[-400:])
    out = _ng_door(kg, "乙", "## 不做\n- 不做匯出報表\n" + _NG_TAIL)
    check("③ 對照:清單沒有危險詞 → 風險低、不提輕量設計審", "[spec-gate] 計劃風險: 低" in out and "輕量設計審" not in out, out[-600:])


def _ng_record_edit(kg, **fields):
    """改審查帳裡那筆規格閘留痕的欄位(造舊版寫的留痕);治理帳的鏡像拿掉,讓推送前檢查讀到的就是改過的這一筆。"""
    import json as _j
    led = kg.parent / ".canary-log.jsonl"
    rows = [_j.loads(x) for x in led.read_text(encoding="utf-8").splitlines() if x.strip()]
    hit = [r for r in rows if r.get("kind") == "spec-gate"]
    check("⓪ 前置:審查帳裡有規格閘留痕可改", bool(hit), rows)
    for r in hit:
        r.update(fields)
    led.write_text("".join(_j.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    gov = kg.parent / ".governance-log.jsonl"
    gov.write_text("".join(x + "\n" for x in gov.read_text(encoding="utf-8").splitlines() if '"spec-gate-record"' not in x), encoding="utf-8")


def t_prepush_nogo_added_after_low_blocks():
    """[撤掉不做清單不算風險 S2] 拿到風險低留痕之後,在「## 不做」清單補「不做退款」再推 → 擋下、說現在判成風險高。"""
    d, kg, p = _sg_push_setup("ng2", body="## 不做\n- 不做匯出報表\n" + _NG_TAIL)
    (d / "tests" / "flip.ok").write_text("")
    r = _ng_push(kg, d)
    check("⓪ 前置:還沒補之前推得過", r.returncode == 0, r.stdout[-600:])
    p.write_text(p.read_text(encoding="utf-8").replace("- 不做匯出報表\n", "- 不做匯出報表\n- 不做退款\n"), encoding="utf-8")
    _sg_commit(d, "add nogo item")
    r = _ng_push(kg, d)
    check("① rc1、說現在判成風險高、點名退款", r.returncode == 1 and "現在判成風險高" in r.stdout and "退款" in r.stdout, r.stdout[-600:])


def t_prepush_old_empty_nogo_fields_pass():
    """[撤掉不做清單不算風險 S3] 舊版寫的風險低留痕帶空的略過三欄、版本是 17,計劃沒改 → 推送前照舊放行(指紋算法沒變)。"""
    d, kg, _p = _sg_push_setup("ng3")
    (d / "tests" / "flip.ok").write_text("")
    _ng_record_edit(kg, nogo_skipped_n=0, nogo_skipped=[], needs_light_review=False, door_rule=17)
    r = _ng_push(kg, d)
    check("① rc0、留痕裡的測試照跑", r.returncode == 0 and "t_flip" in r.stdout, r.stdout[-600:])


def t_spec_gate_record_without_nogo_fields():
    """[撤掉不做清單不算風險 S4] 新寫的規格閘留痕(審查帳與治理帳兩份)沒有略過數、略過清單、需要輕量審三個欄位。"""
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ng4")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"], body="## 不做\n- 不做匯出報表\n" + _NG_TAIL)
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    rec = _sg_records(kg)[-1]
    old = ("nogo_skipped_n", "nogo_skipped", "needs_light_review")
    check("① 審查帳那筆是風險低、沒有三個舊欄位", rec.get("plan_risk") == "low" and not [k for k in old if k in rec], str(rec)[:500])
    gov = (kg.parent / ".governance-log.jsonl").read_text(encoding="utf-8")
    check("② 治理帳那份也沒有", '"spec-gate-record"' in gov and not [k for k in old if k in gov], gov[-500:])


def _ng_commit_on(d, day, msg):
    """用指定日期提交(計劃的生效日取建立日與第一次進 git 的日期較晚的那個)。"""
    import os
    import subprocess as _sp
    env = dict(os.environ, GIT_AUTHOR_DATE=f"{day}T12:00:00+08:00", GIT_COMMITTER_DATE=f"{day}T12:00:00+08:00")
    _sp.run(["git", "-C", str(d), "add", "-A"], check=True)
    _sp.run(["git", "-C", str(d), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", msg, "--no-verify"], check=True, env=env)


def _ng_push_real_since(kg, d):
    """跑推送前檢查,預期值表的生效日用程式常數(測試執行器預設把它關到 9999)。"""
    import os
    import subprocess as _sp
    env = {k: v for k, v in os.environ.items() if k != "LUMOS_HIGH_RISK_EVIDENCE_SINCE"}
    return _sp.run([sys.executable, GRAPHCTL, "--vault", str(kg), "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d)],
                   capture_output=True, text=True, env=env, check=False)


def _ng_touched_plan(tag, created, day):
    """一份 done、沒有規格閘留痕、「## 不做」清單寫了「不做退款」的計劃,第一次提交在 day,再改一句讓它落在推送範圍 → (d, kg)。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / tag)
    p = _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"], body="## 不做\n- 不做退款\n" + _NG_TAIL, fm=f"created: {created}\n")
    p.write_text(p.read_text(encoding="utf-8").replace("status: doing", "status: done"), encoding="utf-8")
    _ng_commit_on(d, day, "plan")
    p.write_text(p.read_text(encoding="utf-8").replace("# 甲\n", "# 甲\n\n補一句說明。\n"), encoding="utf-8")
    _ng_commit_on(d, day, "touch")
    return d, kg


def t_prepush_touched_plan_no_light_review():
    """[撤掉不做清單不算風險 S5] 推送改到一份 2026-11-06 之前建立、done、沒有留痕、「## 不做」清單寫了危險詞的計劃 → 放行、不提輕量設計審。"""
    d, kg = _ng_touched_plan("ng5", "2026-10-01", "2026-10-01")
    r = _ng_push_real_since(kg, d)
    check("① rc0、不提輕量設計審", r.returncode == 0 and "輕量" not in r.stdout + r.stderr, r.stdout[-600:] + r.stderr[-300:])


def t_prepush_nogo_word_needs_expected_table():
    """[撤掉不做清單不算風險 S9] 2026-11-06 之後建立、有新行為條款、「## 不做」清單寫了危險詞、沒有預期值表的計劃 → 以缺預期值表擋下。"""
    d, kg = _ng_touched_plan("ng9", "2026-12-20", "2026-12-20")
    r = _ng_push_real_since(kg, d)
    check("① rc1、點名這份計劃與預期值表", r.returncode == 1 and any("甲_計劃" in x and "預期值表" in x for x in r.stdout.splitlines()), r.stdout[-700:] + r.stderr[-300:])


def t_prepush_old_nonempty_nogo_record_blocks():
    """[撤掉不做清單不算風險 S10] 舊版留痕的略過清單不是空的(那時判風險低),計劃已完成、這次又改到 → 擋下;訊息說「## 不做」清單的危險詞
    從版本 18 起照算,並講兩個出口與要重跑規格閘。照兩個出口做都推得過。"""
    def setup(tag):
        d, kg, p = _sg_push_setup(tag, body="## 不做\n- 不做匯出報表\n" + _NG_TAIL)
        p.write_text(p.read_text(encoding="utf-8").replace("status: doing", "status: done").replace("- 不做匯出報表\n", "- 不做退款\n"), encoding="utf-8")
        _ng_record_edit(kg, nogo_skipped_n=1, nogo_skipped=[["金流", "退款", "0" * 16]], needs_light_review=True, door_rule=17, clause_sha="0" * 64)
        _sg_commit(d, "old state")
        (d / "tests" / "flip.ok").write_text("")
        p.write_text(p.read_text(encoding="utf-8").replace("# 甲\n", "# 甲\n\n補一句說明。\n"), encoding="utf-8")
        _sg_commit(d, "touch")
        return d, kg, p
    d, kg, p = setup("ng10")
    r = _ng_push(kg, d)
    ln = next((x for x in r.stdout.splitlines() if "現在判成風險高" in x), "")
    check("① rc1、說版本 18 起「## 不做」清單的危險詞也算", r.returncode == 1 and "版本 18 起" in ln and "「## 不做」" in ln, r.stdout[-900:])
    check("② 講兩個出口(改寫那一句、標 plan_risk: high)與重跑規格閘", "改寫" in ln and "plan_risk: high" in ln and "重跑 lumos spec-gate" in ln, ln)
    p.write_text(p.read_text(encoding="utf-8").replace("status: done\n", "status: done\nplan_risk: high\n"), encoding="utf-8")
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    _sg_commit(d, "exit high")
    r = _ng_push(kg, d)
    check("③ 出口一:標風險高、重跑規格閘 → rc0", r.returncode == 0, r.stdout[-600:])
    d, kg, p = setup("ng10b")
    p.write_text(p.read_text(encoding="utf-8").replace("- 不做退款\n", "- 不做收費後的反向沖銷\n"), encoding="utf-8")
    (d / "tests" / "flip.ok").unlink()
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    (d / "tests" / "flip.ok").write_text("")
    _sg_commit(d, "exit reword")
    r = _ng_push(kg, d)
    check("④ 出口二:改寫成不含危險詞、換空殼讓測試紅再重跑規格閘 → rc0", r.returncode == 0, r.stdout[-600:])


def _ng_text_hit(ln):
    """這一行是不是在講「不做清單可以不算風險、要一筆輕量審」(撤掉不做清單不算風險 S6 的比對式);原計劃名與舊審查編號是專有名稱,先拿掉。"""
    import re as _re
    for x in ("規格閘不把不做節的詞算進風險_計劃", "撤掉不做清單不算風險_計劃", "code-規格閘不做節"):
        ln = ln.replace(x, "")
    return bool((_re.search(r"不做清單|不做節|##\s*不做", ln) and _re.search(r"跳過|略過|不算進|不算風險|不算數|不計入|不列入|豁免|不掃|輕量|被跳", ln))
                or (_re.search(r"not[- ]doing", ln, _re.I) and _re.search(r"light|skip|exempt|ignore|(?:do|does) not count|not counted", ln, _re.I)))


def _ng_text_allowed(f, ln):
    """放行:決策理由、事故、標了被取代的行;門規則版本沿革(主程式那個常數的註解、Systems/規格閘 那一行);舊留痕擋下訊息裡的版本說明。"""
    if "[status:superseded]" in ln or ln.lstrip(" -").startswith(("WHY:", "PITFALL:")):
        return True
    if f == "scripts/lumos":
        return ln.startswith("_DOOR_RULE_VERSION = ") or ln.lstrip().startswith("older = (")
    return f.endswith("Systems/規格閘.md") and "門判定規則版本 _DOOR_RULE_VERSION=" in ln


def t_nogo_light_review_text_gone():
    """[撤掉不做清單不算風險 S6] 中英文手冊、紀律範本、兩份專案說明檔、技能手冊、Systems 筆記與主程式裡,沒有把「不做清單的危險詞可以略過、
    要一筆輕量審」當現況講的句子。計劃、Issue、驗證紀錄與審查卷證是歷史,不掃。"""
    import subprocess as _sp
    for s in ("不做清單略過了危險詞時,推送前要一筆輕量設計審", "跳過「## 不做」標題下面那段清單", "**不做清單不算進關鍵字**", "不做節裡被跳過的行",
              "if the not-doing list skipped risky words, a light review", "Not doing items are skipped",
              "寫在「## 不做」清單裡的危險詞不算風險", "Risky words under the \"Not doing\" list do not count toward plan risk"):
        check(f"⓪ 前置:抓得到 {s!r}", _ng_text_hit(s), s)
    check("⓪ 前置:沒講這條規則的不誤抓", not any(_ng_text_hit(s) for s in ("「## 不做」清單照掃", "light 分級:小設計用的輕量審", "見 code-規格閘不做節,那次略過了")), "")
    root = Path(GRAPHCTL).resolve().parents[1]
    fs = _sp.run(["git", "-C", str(root), "-c", "core.quotepath=off", "ls-files"], capture_output=True, text=True, check=True).stdout.splitlines()
    seen, bad = [], []
    for f in fs:
        if f.startswith("governance/") or any(x in f for x in ("/Projects/", "/Issues/", "/Verification/")) or f.startswith(("scripts/test_lumos.py", "scripts/lumos_tests/")):
            continue
        if not (f.endswith((".md", ".sh", ".py", ".json", ".toml", ".yml", ".yaml", ".txt", ".svg")) or "." not in f.rsplit("/", 1)[-1]):
            continue
        try:
            text = (root / f).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        seen.append(f)
        bad += [f"{f}:{i}" for i, ln in enumerate(text.split("\n"), 1) if _ng_text_hit(ln) and not _ng_text_allowed(f, ln)]
    want = {"AGENTS.md", "CLAUDE.md", "scripts/lumos", "scripts/templates/graph-discipline.md", "docs/mental-model.md", "docs/心智模型.md", "docs/command-reference.md",
            "docs/指令參考.md", "skills/lumos-design-loop/SKILL.md", "skills/lumos-code-loop/SKILL.md", "docs/lumos-toolchain-knowledge/Systems/規格閘.md"}
    check("⓪ 前置:該掃的檔都掃到了", want <= set(seen), sorted(want - set(seen)))
    check("① 找到 0 處", not bad, (len(bad), bad[:60]))


_NG_PRE_SHA = "b39a9e54fcab9bfb5afeb06c5a5d417976e001ba1827239d3a2de3798b1e5771"   # 改動前(門規則版本 1)的程式對同一組輸入算出來的條款區塊指紋


def t_clause_block_sha_same_as_before_nogo_rule():
    """[撤掉不做清單不算風險 S3] 條款區塊指紋跟「不做清單不算風險」那條規則出現之前一模一樣:舊留痕的略過清單都是空的,撤掉之後不會整批過期。
    判準:門規則版本 1 的程式對同一組輸入算出來的值。"""
    m = _load_lumos_module()
    text = "# 甲\n\n- [S1] 當送出時系統應回 200 [test:t_x]\n\n## 不做\n- 不做 匯出\n"
    rows = [{"id": "S1", "defined": True, "line": 3}]
    excl = {"金流": "這份計劃不碰任何收費", "守衛面": "不碰任何閘或掛鉤的判定"}
    got = m._clause_block_sha(text, rows, [("Systems/A", "risk/x")], excl)
    check("① 指紋等於規則出現之前的值", got == _NG_PRE_SHA, got)


def t_spec_gate_push_newer_rule_hint():
    """[規格閘不做節 做法 4] 留痕的門規則版本比這台 lumos 新、重判成風險高被擋 → 訊息多一句「先更新 lumos 再推」。"""
    import json as _j
    d, kg, p = _sg_push_setup("ng9c")
    (d / "tests" / "flip.ok").write_text("")
    log = kg.parent / ".canary-log.jsonl"
    rows = [_j.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.strip()]
    for x in rows:
        if x.get("kind") == "spec-gate":
            x["door_rule"] = 99
    log.write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    p.write_text(p.read_text(encoding="utf-8").replace("# 甲\n", "# 甲\n\n這段會扣款。\n"), encoding="utf-8")
    _sg_commit(d, "sneak")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("① rc1、說留痕用較新的門判定規則(版本 99)、先更新 lumos", r.returncode == 1 and "版本 99" in r.stdout and "先更新 lumos" in r.stdout, r.stdout[-600:])
    for x in rows:
        if x.get("kind") == "spec-gate":
            x["door_rule"] = 1
    log.write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("② 留痕版本較舊 → 不加那一句", r.returncode == 1 and "先更新 lumos" not in r.stdout, r.stdout[-600:])


def t_spec_gate_record_inputs_and_doctor_rule_filter():
    """[規格閘不做節 S10 留下的半段] 留痕帶 inputs_sha(等於 --door-rule 印的指紋);doctor 撤除條件的前 30 份先篩現行門規則版本再取。"""
    import json as _j, re
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ng11")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"])
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    rec = [x for x in _sg_records(kg) if x.get("loop") == "甲"][-1]
    r = run(kg, "spec-gate", "--door-rule")
    check("① inputs_sha 等於 --door-rule 印的指紋", rec.get("inputs_sha") and f"inputs_sha={rec.get('inputs_sha')}" in r.stdout, (rec.get("inputs_sha"), r.stdout))
    # doctor:30 份舊版本留痕(較早)+ 1 份現行版本(較晚、有 major 逃逸)+ 版本欄位壞掉的兩份 → 前 30 份只算現行版本那份
    cur = int(re.search(r"door_rule=(\d+)", r.stdout).group(1))
    d2, kg2 = _mk_spec_gate_repo(mkvault().parent.parent / "ng11b")
    recs = [{"ts": f"2026-09-01T10:{i:02d}:00+08:00", "kind": "spec-gate", "token": f"SPEC-o{i}", "loop": f"舊{i}", "plan": f"Projects/舊{i}_計劃.md",
             "plan_risk": "low", "door_rule": cur - 1} for i in range(30)]
    recs += [{"ts": "2026-09-02T10:00:00+08:00", "kind": "spec-gate", "token": "SPEC-s", "loop": "字串", "plan": "Projects/字串_計劃.md", "plan_risk": "low", "door_rule": str(cur)},
             {"ts": "2026-09-02T10:01:00+08:00", "kind": "spec-gate", "token": "SPEC-m", "loop": "缺欄", "plan": "Projects/缺欄_計劃.md", "plan_risk": "low"},
             {"ts": "2026-10-14T10:00:00+08:00", "kind": "spec-gate", "token": "SPEC-n", "loop": "新", "plan": "Projects/新_計劃.md", "plan_risk": "low", "door_rule": cur}]
    (kg2.parent / ".canary-log.jsonl").write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in recs), encoding="utf-8")
    esc = [{"ts": "2026-10-14T11:00:00+08:00", "token": f"ESC-{lp}", "loop": lp, "stage": "CI", "severity": "major", "desc": "CI 紅", "plan_risk": "low"} for lp in ("新", "字串", "缺欄")]
    (kg2.parent / ".escape-log.jsonl").write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in esc), encoding="utf-8")
    out = run(kg2, "doctor").stdout
    out = out[out.find("S14"):] if "S14" in out else out
    check("② 前 30 份只數現行版本 → major 以上 1 份(只有「新」;字串版本與缺欄位都不算)", "前 30 份裡 major 以上 1 份" in out, out[:1500])
    check("③ 輸出寫明只數門規則版本 N 的留痕", f"只數門規則版本 {cur} 的留痕" in out, out[:1500])


def t_ns_indent_tab_and_fullwidth():
    """縮排寬度共用一支 _ns_indent:預設 tab 4 欄、全形空白 1 欄;fullwidth=True 時全形空白算 2 欄(子條款的清單項用)。判準:人工數的欄數。"""
    m = _load_lumos_module()
    check("① 四種寫法的欄數", (m._ns_indent("\tx"), m._ns_indent("\u3000\u3000x"), m._ns_indent("\u3000\u3000x", fullwidth=True),
                         m._ns_indent("\t\u3000x", fullwidth=True)) == (4, 2, 4, 6), "")


def _ng_push(kg, d):
    return run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))


def t_design_loop_cmd_quotes():
    """[規格閘不做節 代碼審 r4 G5:邊1、通2] 風險高時印給人照貼的 loop next 指令:迴圈編號與 --spec 路徑加 shell 引號,檔名含空白照貼也只會是一個參數。
    判準:用 shlex.split 拆印出的那一行,得到的參數要跟人工寫下的一模一樣。"""
    import shlex as _sh
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ngq1")
    _sg_plan2(kg, "訂單 下單", ["- [S1] 系統應回 200 [test:t_red]"], body="這一版實作退款。\n")
    r = run(kg, "spec-gate", "Projects/訂單 下單_計劃")
    cmd = next((x.strip() for x in r.stdout.splitlines() if x.strip().startswith("lumos loop next")), "")
    check("① 拆出來的參數:編號與 --spec 各是一個完整參數", _sh.split(cmd) == ["lumos", "loop", "next", "訂單 下單", "--tier", "standard", "--orchestrator", "claude",
                                                       "--spec", "docs/x-knowledge/Projects/訂單 下單_計劃.md"], cmd or r.stdout[-500:])


def t_light_gate_fails_bad_types():
    """[規格閘不做節 代碼審 r4 G5:邊2] 帳上最後一筆審查的欄位型別不對(findings 是字串或布林、雜湊是陣列)時,loop status --light rc2 並講原因,不丟堆疊。
    light 謂詞沒有略過 ratchet 的旗標。"""
    import hashlib as _h
    import inspect as _i
    import json as _j
    d, kg, p = _sg_push_setup("ngt1")
    led = kg.parent / ".canary-log.jsonl"
    sha = _h.sha256(p.read_bytes()).hexdigest()
    base = {"ts": "2026-10-14T00:00:00+08:00", "kind": "none", "auditor": "通才-sonnet", "loop": "甲", "severity": "minor",
            "findings": 1, "reviewed_sha256": sha, "result_sha256": sha, "spec_path": str(p.relative_to(d))}
    for i, (k, v) in enumerate((("findings", "2"), ("findings", True), ("result_sha256", [sha]))):
        with open(led, "a", encoding="utf-8") as f:
            f.write(_j.dumps(dict(base, token=f"CANARY-bad{i}", **{k: v}), ensure_ascii=False) + "\n")
        r = run(kg, "loop", "status", "甲", "--light", "--spec", str(p))
        check(f"① {k}={v!r}:rc2、講明型別不對、沒有堆疊", r.returncode == 2 and "型別" in r.stderr and "Traceback" not in r.stderr,
              (r.stdout[-300:], r.stderr[-400:]))
    m = _load_lumos_module()
    check("② 沒有 ratchet 旗標", "ratchet" not in _i.signature(m._light_gate_fails).parameters, str(_i.signature(m._light_gate_fails)))


def t_prepush_deep_nested_ledger_line_skipped():
    """[規格閘不做節 代碼審 r4 G5:架1] 審查帳裡有一行超深巢狀(合法 JSON、解析會遞迴過深),推送前檢查只跳過那一行、不崩:
    風險低留痕照讀、它的測試照跑 → rc0、沒有堆疊。"""
    import json as _j
    d, kg, _p = _sg_push_setup("ngdeep1")
    (d / "tests" / "flip.ok").write_text("")
    led = kg.parent / ".canary-log.jsonl"
    deep = '{"loop": "甲", "x": ' + "[" * 200000 + "]" * 200000 + "}"
    try:   # 前置(代碼審 r6 合6):這一行真的會讓 JSON 解析遞迴過深;日後 Python 放寬上限,這裡先紅,別讓下面那條空轉
        _j.loads(deep)
        deep_raises = False
    except RecursionError:
        deep_raises = True
    check("⓪ 前置:這一行 json.loads 真的丟 RecursionError", deep_raises, "")
    with open(led, "a", encoding="utf-8") as f:
        f.write(deep + "\n")
    r = _ng_push(kg, d)
    check("① 超深巢狀行只跳過 → rc0、留痕裡的測試照跑、沒有堆疊", r.returncode == 0 and "t_flip" in r.stdout and "Traceback" not in r.stderr, (r.stdout[-500:], r.stderr[-400:]))


# ── 規格閘推送前檢查:git 替身與 grafts 繞不過、圍欄裡的危險詞照算、刪掉的計劃不擋、印出的指令加引號、讀帳一次(代碼審 code-規格閘不做節 r5)──


def _ng_low_then_danger(tag):
    """先拿到風險低留痕,下一個提交才在正文補「退款」(推送範圍就是這個提交)→ (d, kg)。"""
    d, kg, p = _sg_push_setup(tag)
    (d / "tests" / "flip.ok").write_text("")
    p.write_text(p.read_text(encoding="utf-8").replace("# 甲\n", "# 甲\n\n這一版實作退款。\n"), encoding="utf-8")
    _sg_commit(d, "danger")
    return d, kg


def _ng_high_reason(r, plan="甲_計劃"):
    """推送前擋下時,點名這份計劃現在判成風險高的那一行(不讓別的計劃或別道檢查代打)。"""
    return next((x for x in r.stdout.splitlines() if plan in x and "現在判成風險高" in x), "")


def _git_raw_env():
    """攻擊者那一側的 git 環境:拿掉 lumos 入口會設或清的變數(測試經 lumos 跑時會繼承到),讓替身與 grafts 真的生效。
    被測的 lumos 端一律走入口,不用這份環境。"""
    import os
    return {k: v for k, v in os.environ.items() if k not in ("GIT_NO_REPLACE_OBJECTS", "GIT_GRAFT_FILE", "GIT_DIFF_OPTS")}


def t_prepush_git_replace_still_blocks():
    """[規格閘不做節 代碼審 r5 G3:資1;撤掉不做清單不算風險 S8] git replace 把推送的提交換成「樹等於起點」的替身,git diff 的檔名清單變空;
    先拿到風險低留痕、再把危險詞補進正文,推送前檢查照擋(lumos 入口關掉 replace refs,子行程都繼承)。判準:資安席 F1 的步驟,替身生效的前置要先成立。
    攻擊端與前置檢查用乾淨的 git 環境(測試程序經 lumos 跑時會繼承入口設的 GIT_NO_REPLACE_OBJECTS=1,替身看起來就不生效)。"""
    import subprocess as _sp

    def g(*a):
        return _sp.run(["git", "-C", str(d), "-c", "user.email=t@t", "-c", "user.name=t", *a], capture_output=True, text=True,
                       env=_git_raw_env(), check=True).stdout.strip()
    d, kg = _ng_low_then_danger("ngrp1")
    r = _ng_push(kg, d)
    check("⓪ 前置:留痕之後正文補了危險詞 → rc1", r.returncode == 1 and _ng_high_reason(r), r.stdout[-500:])
    fake = g("commit-tree", g("rev-parse", "HEAD~1^{tree}"), "-p", "HEAD~1", "-m", "fake")
    g("replace", g("rev-parse", "HEAD"), fake)
    check("⓪ 前置:替身生效(這個測試程序看到的檔名清單是空的)", g("diff", "--name-only", "HEAD~1..HEAD") == "", "")
    r = _ng_push(kg, d)
    check("① git replace 讓檔名清單變空 → 推送前照擋、點名這份計劃", r.returncode == 1 and _ng_high_reason(r), r.stdout[-700:])
    # 原本的 ②(使用者設 GIT_NO_REPLACE_OBJECTS=0 也照擋)拿掉(代碼審 r6 合1):git 對這個變數任何值都關替身,連 "0" 也是,
    # 那條斷言抓不到「入口沒強制設值」的退化;入口跑完之後環境裡是什麼值,改由 t_lumos_entry_git_env_forced 直接看


def t_prepush_git_grafts_still_blocks():
    """[規格閘不做節 代碼審 r5 G3:資1 同族] .git/info/grafts 把推送提交的父提交改指一個「樹等於推送提交」的假起點,
    起點版本被偽造、檔名清單變空;git 2.39 在 GIT_NO_REPLACE_OBJECTS=1 下仍讀 grafts。推送前檢查照擋(lumos 入口把
    GIT_GRAFT_FILE 指到不存在的路徑,子行程都繼承)。判準:資安席同族口子的步驟,grafts 生效的前置要先成立(乾淨的 git 環境下)。"""
    import os
    import subprocess as _sp

    def g(*a):
        return _sp.run(["git", "-C", str(d), "-c", "user.email=t@t", "-c", "user.name=t", *a], capture_output=True, text=True,
                       env=_git_raw_env(), check=True).stdout.strip()
    d, kg = _ng_low_then_danger("ngrp2")
    r = _ng_push(kg, d)
    check("⓪ 前置:留痕之後正文補了危險詞 → rc1", r.returncode == 1 and _ng_high_reason(r), r.stdout[-500:])
    real_parent = g("rev-parse", "HEAD~1")
    fake = g("commit-tree", g("rev-parse", "HEAD^{tree}"), "-p", real_parent, "-m", "fake base")
    grafts = d / ".git" / "info" / "grafts"
    grafts.parent.mkdir(exist_ok=True)
    grafts.write_text(g("rev-parse", "HEAD") + " " + fake + "\n")
    check("⓪ 前置:grafts 生效(乾淨環境下起點變成假提交、檔名清單是空的)",
          g("rev-parse", "HEAD~1") == fake and g("diff", "--name-only", "HEAD~1..HEAD") == "", "")
    r = _ng_push(kg, d)
    check("① grafts 偽造起點讓檔名清單變空 → 推送前照擋、點名這份計劃", r.returncode == 1 and _ng_high_reason(r), r.stdout[-700:])
    env = {k: v for k, v in os.environ.items() if k != "GIT_NO_REPLACE_OBJECTS"}
    env["GIT_GRAFT_FILE"] = str(grafts)
    r = _sp.run([sys.executable, GRAPHCTL, "--vault", str(kg), "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d)],
                capture_output=True, text=True, env=env, check=False)
    check("② 使用者環境把 GIT_GRAFT_FILE 指到那份 grafts 也蓋不過入口(強制設值)→ 照擋", r.returncode == 1 and _ng_high_reason(r), r.stdout[-700:])


def t_spec_gate_fenced_keywords_count():
    """[規格閘不做節 代碼審 r5 G4:資3] 門的關鍵字掃描把程式碼圍欄裡的內容也算進去(反引號、波浪號、縮排的圍欄,不做節裡的圍欄):
    同一句放進圍欄之前判風險低是盲區(資安席實測),現在判風險高。對照:圍欄裡的 [[連結]] 照舊不算連到(只改關鍵字那條路)、
    圍欄外沒有危險詞的計劃照舊風險低。"""
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ngf1")
    cases = [("反引號圍欄", "## 做法\n```\n實作退款流程並寄送通知信,資料庫刪除舊訂單\n```\n"),
             ("波浪號圍欄帶語言", "## 做法\n~~~text\n實作退款流程\n~~~\n"),
             ("縮排圍欄", "## 做法\n  ```\n  實作退款流程\n  ```\n"),
             ("不做節裡的圍欄", "## 不做\n- 不做匯出報表\n```\n實作退款流程\n```\n")]
    for i, (k, body) in enumerate(cases):
        out = _ng_door(kg, f"圍{i}", body + _NG_TAIL)
        check(f"① {k}裡的退款 → 風險高、點名退款", "[spec-gate] 計劃風險: 高" in out and "退款" in out, (k, out[-500:]))
    (kg / "Systems").mkdir(exist_ok=True)
    (kg / "Systems" / "Tagged.md").write_text("---\ntype: system\nstatus: doing\ntags:\n  - risk/金流\nsummary: |-\n  FLOW:x\n---\n# Tagged\n", encoding="utf-8")
    out = _ng_door(kg, "圍連", "## 做法\n```\n範例:[[Systems/Tagged]]\n```\n" + _NG_TAIL)
    check("② 對照:圍欄裡的 [[連結]] 照舊不算連到 → 風險低", "[spec-gate] 計劃風險: 低" in out, out[-500:])
    out = _ng_door(kg, "圍空", "## 做法\n```\n印出報表\n```\n" + _NG_TAIL)
    check("③ 對照:圍欄裡沒有危險詞 → 風險低", "[spec-gate] 計劃風險: 低" in out, out[-500:])


def t_prov_check_nul_path_unreadable():
    """[規格閘不做節 代碼審 r5 G6:通1、邊1] 手改帳的留痕路徑含 NUL 字元:共用的留痕重驗 _prov_check 回「讀不到」,不丟 ValueError。"""
    m = _load_lumos_module()
    check("① 路徑含 NUL → unreadable",
          m._prov_check({"snapshot_path": "s\u0000x", "snapshot_sha256": "0" * 64}, "snapshot_path", Path)[0] == "unreadable", "")


def t_prepush_deleted_plan_not_blocked():
    """[規格閘不做節 代碼審 r5 G7:邊3] 推送範圍刪掉一份原本會被擋的計劃 → 不擋(檔案不在磁碟上,沒有東西要審)。
    前置:刪之前同一份計劃推送前會被擋,確認擋的就是它。"""
    import subprocess as _sp
    d, kg = _ng_low_then_danger("ngdel1")
    r = _ng_push(kg, d)
    check("⓪ 前置:現在判成風險高 → rc1", r.returncode == 1 and _ng_high_reason(r), r.stdout[-500:])
    (kg / "Projects" / "留著_計劃.md").write_text("---\ntype: project\nstatus: doing\n---\n# 留著\n\n圖譜裡還有別的筆記。\n", encoding="utf-8")
    _sg_commit(d, "keep another note")   # 只剩一份計劃時 git rm 會連空目錄一起拿掉,圖譜就不見了
    _sp.run(["git", "-C", str(d), "rm", "-q", str((kg / "Projects" / "甲_計劃.md").relative_to(d))], check=True)
    _sg_commit(d, "delete plan")
    r = _ng_push(kg, d)
    check("① 刪掉的計劃 → rc0、不點名它", r.returncode == 0 and "甲_計劃" not in r.stdout, r.stdout[-500:])


def t_spec_gate_push_stale_cmd_quotes():
    """[規格閘不做節 代碼審 r5 G9:架2] 推送前判留痕過期、判風險高時印的「重跑 lumos spec-gate <名>」也加 shell 引號:
    檔名含空白,照貼仍是一個參數。判準:shlex 拆出來的參數就是計劃名。"""
    import shlex as _sh
    d, kg, p = _sg_push_setup("ngsq1", plan_name="訂單 下單")
    (d / "tests" / "flip.ok").write_text("")
    p.write_text(p.read_text(encoding="utf-8").replace("系統應回 200", "系統應回 201"), encoding="utf-8")
    _sg_commit(d, "clause edit")
    r = _ng_push(kg, d)
    ln = next((x for x in r.stdout.splitlines() if "過期" in x), "")
    tail = ln[ln.find("lumos spec-gate"):] if "lumos spec-gate" in ln else ""
    check("① 留痕過期 → rc1、印的指令拆出來是一個參數", r.returncode == 1 and _sh.split(tail)[:3] == ["lumos", "spec-gate", "訂單 下單_計劃"], ln or r.stdout[-500:])
    p.write_text(p.read_text(encoding="utf-8").replace("系統應回 201", "系統應回 200") + "\n實作扣款。\n", encoding="utf-8")
    _sg_commit(d, "now high")
    r = _ng_push(kg, d)
    ln = next((x for x in r.stdout.splitlines() if "現在判成風險高" in x), "")
    seg = ln[ln.find("lumos spec-gate"):] if "lumos spec-gate" in ln else ""
    check("② 現在判成風險高 → rc1、印的指令拆出來是一個參數", r.returncode == 1 and _sh.split(seg.split(";")[0])[:3] == ["lumos", "spec-gate", "訂單 下單_計劃"],
          ln or r.stdout[-500:])


def t_spec_gate_push_scan_reads_ledger_once():
    """[規格閘不做節 代碼審 r5 G9:併1、架3] 推送前檢查開頭把審查帳讀一次、每份計劃查表:三份有風險低留痕的計劃,整本帳只讀 1 次
    (open、read_text 與 read_bytes 都數;之前每份計劃各重讀一次 = 4 次)。"""
    import os
    import pathlib as _pl
    m = _load_lumos_module()
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ngc1")
    names = ("甲", "乙", "丙")
    for nm in names:
        _sg_plan2(kg, nm, ["- [S1] 系統應回 200 [test:t_flip]"])
        run(kg, "spec-gate", f"Projects/{nm}_計劃", expect_rc=0)
    _sg_commit(d, "plans")
    (d / "tests" / "flip.ok").write_text("")
    env = m.Env(kg)
    calls = {"ledger": 0}
    orig_rt = _pl.Path.read_text

    orig_rb, orig_op = _pl.Path.read_bytes, _pl.Path.open

    def _op(self, *a, **k):
        if self.name == ".canary-log.jsonl":
            calls["ledger"] += 1
        return orig_op(self, *a, **k)

    def _rt(self, *a, **k):
        if self.name == ".canary-log.jsonl":
            calls["ledger"] += 1
        return orig_rt(self, *a, **k)

    def _rb(self, *a, **k):
        if self.name == ".canary-log.jsonl":
            calls["ledger"] += 1
        return orig_rb(self, *a, **k)
    rels = {f"Projects/{nm}_計劃.md" for nm in names}
    cwd = os.getcwd()
    _pl.Path.read_text, _pl.Path.read_bytes, _pl.Path.open = _rt, _rb, _op
    try:
        os.chdir(d)
        bad, oks = m._spec_gate_push_scan(env, d, rels, "HEAD~1..HEAD", rels)
    finally:
        _pl.Path.read_text, _pl.Path.read_bytes, _pl.Path.open = orig_rt, orig_rb, orig_op
        os.chdir(cwd)
    check("⓪ 前置:三份計劃都查過、都放行", bad == [] and len(oks) == 3, (bad, oks))
    check("① 審查帳整本只讀 1 次", calls["ledger"] == 1, calls)


def t_prepush_spec_gate_ledger_unreadable_blocks():
    """[規格閘不做節 代碼審 r6 G2:正3、併3、通1] 審查帳讀不到(chmod 000)→ 推送前檢查擋下(rc 非 0),並講「審查帳讀不到(<原因>),
    規格閘推送前檢查判不了」。通才席情境:有風險低留痕、條款測試是紅的計劃——帳可讀時 rc1;帳讀不到時之前 rc0、一個字都不印。前置:帳真的讀不到。"""
    import os
    d, kg, _p = _sg_push_setup("ngur1")
    r = _ng_push(kg, d)
    check("⓪ 前置:帳可讀時 → rc1、講留痕裡的測試沒全綠", r.returncode == 1 and "沒全綠" in r.stdout, r.stdout[-500:])
    led = kg.parent / ".canary-log.jsonl"
    os.chmod(led, 0)
    try:
        try:
            led.read_bytes()
            unreadable = False
        except OSError:
            unreadable = True
        check("⓪ 前置:帳真的讀不到(不是用 root 跑)", unreadable, "")
        r = _ng_push(kg, d)
    finally:
        os.chmod(led, 0o644)
    check("① 帳讀不到 → rc 非 0、講明審查帳讀不到與原因、規格閘推送前檢查判不了",
          r.returncode != 0 and "審查帳讀不到(" in r.stdout and "),規格閘推送前檢查判不了" in r.stdout and "Traceback" not in r.stderr,
          (r.stdout[-600:], r.stderr[-300:]))


def _ledger_read_probe(m, fn):
    """跑 fn(),同時盯著審查帳怎麼被讀(代碼審 code-規格閘不做節 r8 合4:之前只攔 read_bytes/read_text,換成 Path.open(...).read() 整本讀照綠):
    Path.read_bytes、read_text、內建 open 對審查帳一律丟例外;Path.open 回一個代理檔,記下每次 read/readline/逐行迭代回了多少位元組。
    另數 _canary_ledger_rows 被叫了幾次(前置:證明 fn 真的走到逐行核心)。回 (fn 的結果, 單次最多讀了幾位元組, 開了幾次, 核心叫了幾次)。"""
    import builtins as _b
    import pathlib as _pl
    seen = {"max": 0, "opens": 0, "core": 0}

    class _Probe:
        def __init__(self, f):
            self._f = f

        def _rec(self, x):
            seen["max"] = max(seen["max"], len(x))
            return x

        def read(self, n=-1):
            return self._rec(self._f.read(n))

        def readline(self, n=-1):
            return self._rec(self._f.readline(n))

        def readlines(self, *a):
            out = self._f.readlines(*a)
            seen["max"] = max([seen["max"]] + [sum(len(x) for x in out)])
            return out

        def __iter__(self):
            for x in self._f:
                yield self._rec(x)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self._f.close()

        def __getattr__(self, k):
            return getattr(self._f, k)
    orig = (_pl.Path.read_bytes, _pl.Path.read_text, _pl.Path.open, _b.open, m._canary_ledger_rows)

    def _no(o):
        def f(self, *a, **k):
            if _pl.Path(str(self)).name == ".canary-log.jsonl":
                raise AssertionError("審查帳被整本讀進來了")
            return o(self, *a, **k)
        return f

    def _op(self, *a, **k):
        f = orig[2](self, *a, **k)
        if self.name == ".canary-log.jsonl":
            seen["opens"] += 1
            return _Probe(f)
        return f

    def _bopen(file, *a, **k):
        if _pl.Path(str(file)).name == ".canary-log.jsonl":
            raise AssertionError("審查帳被內建 open 讀了(不走逐行核心)")
        return orig[3](file, *a, **k)

    def _core(*a, **k):
        seen["core"] += 1
        return orig[4](*a, **k)
    _pl.Path.read_bytes, _pl.Path.read_text, _pl.Path.open, _b.open, m._canary_ledger_rows = _no(orig[0]), _no(orig[1]), _op, _bopen, _core
    try:
        out = fn()
    finally:
        _pl.Path.read_bytes, _pl.Path.read_text, _pl.Path.open, _b.open, m._canary_ledger_rows = orig
    return out, seen["max"], seen["opens"], seen["core"]


def t_ledger_physical_lines_crlf_across_block():
    """[規格閘不做節 代碼審 r9 邊2] 逐行讀帳的「區塊結尾剛好是 \\r 先不切、等下一塊看是不是 \\r\\n」:把區塊縮到 1–7 位元組,
    \\r\\n 剛好被區塊邊界切開時,切出的行、行號、位元組起點都要跟整本切(_ledger_lines)一樣(拿掉那道守衛,\\r\\n 會被切成兩個換行、
    多一個空行、後面的行號全偏 1——之前的夾具全是單獨的 \\r,拿掉守衛照綠)。另跑 2000 組隨機位元組(含 \\r、\\n、中文)對照。判準:整本切法。"""
    import io
    import random
    m = _load_lumos_module()

    def expect(data):
        out, off = [], 0
        parts = m._LEDGER_LINE_RE_B.split(data)
        seps = [x.group() for x in m._LEDGER_LINE_RE_B.finditer(data)] + [b""]
        for i, (seg, sep) in enumerate(zip(parts, seps), 1):
            out.append((i, seg, off))
            off += len(seg) + len(sep)
        return out
    old = m._LEDGER_READ_BLOCK
    try:
        for blk in (1, 2, 3, 4, 7):
            m._LEDGER_READ_BLOCK = blk
            data = b"ab\r\ncd\r\n\r\nef" if blk != 3 else b"a\r\nbcd\r\nx"
            got = [(n, bytes(r), o) for n, r, o in m._ledger_physical_lines(io.BytesIO(data))]
            check(f"① 區塊 {blk} 位元組、\\r\\n 跨區塊 → 行與行號跟整本切一樣", got == expect(data), (got, expect(data)))
        rnd = random.Random(9)
        bad = 0
        for _ in range(2000):
            data = bytes(rnd.choice(b"ab\r\n") for _ in range(rnd.randint(0, 24))) + "中".encode() * rnd.randint(0, 2)
            m._LEDGER_READ_BLOCK = rnd.randint(1, 9)
            if [(n, bytes(r), o) for n, r, o in m._ledger_physical_lines(io.BytesIO(data))] != expect(data):
                bad += 1
        check("② 2000 組隨機位元組、區塊 1–9 → 全部跟整本切一樣", bad == 0, bad)
    finally:
        m._LEDGER_READ_BLOCK = old


def t_ledger_physical_lines_long_line_linear():
    """[規格閘不做節 代碼審 r9 併1、正3、邊3;r10 邊4] 單行很長的帳逐行讀要線性:區塊縮到 1KB,4MB 一行與 16MB 一行各讀(各取 3 次最快的那次),
    行長 4 倍、耗時要在 8 倍以內(線性約 4 倍;之前 buf += blk 每塊複製整個累積的緩衝,平方成長是 16 倍),內容一字不差。
    ★不靠牆鐘門檻★(r10 邊4):之前寫死「1 秒內」,舊版在這台約 1.6 秒,換到快一點的機器舊實作也會低於 1 秒而假綠;比兩個尺寸的倍數,機器快慢會消掉。
    判準:讀出的位元組數與內容、兩個尺寸的耗時倍數。"""
    import io
    m = _load_lumos_module()

    def once(n):
        data = b"x" * n + b"\n{}"
        t0 = _cpu_now()
        got = [(k, len(r), r[:1]) for k, r, _o in m._ledger_physical_lines(io.BytesIO(data))]
        return _cpu_now() - t0, got
    old = m._LEDGER_READ_BLOCK
    try:
        m._LEDGER_READ_BLOCK = 1024
        small = [once(4 << 20) for _ in range(3)]
        big = [once(16 << 20) for _ in range(3)]
    finally:
        m._LEDGER_READ_BLOCK = old
    ts, tb = min(x[0] for x in small), min(x[0] for x in big)
    check("① 內容一字不差(兩行,長度對)", big[0][1] == [(1, 16 << 20, b"x"), (2, 2, b"{")] and small[0][1] == [(1, 4 << 20, b"x"), (2, 2, b"{")],
          (big[0][1], small[0][1]))
    check("② 行長 4 倍、耗時在 8 倍以內(線性)", tb < 8 * max(ts, 1e-4), f"4MB {ts:.3f}s、16MB {tb:.3f}s、倍數 {tb / max(ts, 1e-9):.1f}")


def t_canary_ledger_streams_one_core():
    """[規格閘不做節 代碼審 r7 併1、架1;r8 合4、併2] 審查帳三族讀法(審查輪的 _canary_ledger_scan、規格閘的 _spec_gate_ledger_index、
    loop status 的 _loop_status_read)共用一支逐行核心,而且真的逐行:整本純 \\r 行尾、約 40 萬位元組的帳,單次最多只讀 2 塊
    (_LEDGER_READ_BLOCK 的兩倍;之前 `for chunk in f` 只認 \\n,整本變一塊)、不准 read_bytes/read_text/內建 open 整本讀(_ledger_read_probe);
    切行照舊只認 \\r\\n、\\n、\\r(含 U+2028 的一列不劈開);整本不是 UTF-8 時審查輪那一族回的例外位置跟整本解碼時一樣,
    規格閘那一族換成替代字元照讀。_canary_ledger_scan 不再帶模式旗標。判準:夾具每一列寫了什麼由測試自己決定。"""
    import inspect as _i
    import json as _j
    m = _load_lumos_module()
    kg = mkvault()
    led = kg.parent / ".canary-log.jsonl"
    rows = [{"kind": "none", "loop": "甲", "note": "含\u2028分隔"}, {"kind": "spec-gate", "loop": "甲", "plan_risk": "low"},
            {"kind": "none", "loop": "乙", "round": "r1"}]
    pad = [{"kind": "none", "loop": f"填{i}", "note": "x" * 900} for i in range(400)]
    led.write_bytes(b"\r".join(_j.dumps(x, ensure_ascii=False).encode("utf-8") for x in rows + pad) + b"\r{bad json\r[1, 2]\r")
    size = led.stat().st_size
    blk = m._LEDGER_READ_BLOCK
    check("⓪ 前置:帳比兩塊大很多、而且裡面沒有 \\n(整本純 \\r 行尾)", size > 4 * blk and b"\n" not in led.read_bytes(), (size, blk))
    env = m.Env(kg)
    (by, _bad, exc), mx1, op1, core1 = _ledger_read_probe(m, lambda: m._canary_ledger_scan(env))
    idx, mx2, op2, core2 = _ledger_read_probe(m, lambda: m._spec_gate_ledger_index(env))
    (rc3, rnd3, bad3), mx3, op3, core3 = _ledger_read_probe(m, lambda: m._loop_status_read(env, "甲"))
    check("⓪ 前置:三族都真的走到逐行核心、各開一次帳", (op1, op2, op3) == (1, 1, 1) and min(core1, core2, core3) >= 1, (op1, op2, op3, core1, core2, core3))
    check("① 單次最多只讀兩塊(不整本讀)", max(mx1, mx2, mx3) <= 2 * blk, (mx1, mx2, mx3, size))
    check("② 審查輪那一族讀到 甲、乙 各一列(規格閘留痕濾掉、壞行跳過、含 U+2028 的一列沒劈開)、填充 400 列都在",
          exc is None and len(by.get("甲", [])) == 1 and by["甲"][0].get("note") == "含\u2028分隔" and len(by.get("乙", [])) == 1
          and sum(1 for k in by if k.startswith("填")) == 400, (len(by), exc))
    check("③ 規格閘那一族保留留痕與帶輪次的列", [x.get("kind") for x in idx.get("甲", [])] == ["none", "spec-gate"] and len(idx.get("乙", [])) == 1, list(idx)[:5])
    n = len(rows) + len(pad)
    check("④ loop status 那一族:甲 一列、壞行與不是物件的行記行號(第 n+1、n+2 行)", rc3 is None and len(rnd3) == 1 and bad3 == [n + 1, n + 2], (rc3, len(rnd3), bad3, n))
    raw = _j.dumps(rows[0], ensure_ascii=False).encode("utf-8") + b"\n" + b'{"kind": "none", "loop": "\xff"}\n'
    led.write_bytes(raw)
    try:
        raw.decode("utf-8")
        whole = None
    except UnicodeDecodeError as e:
        whole = (e.start, e.end)
    by, _bad, exc = m._canary_ledger_scan(env)
    check("⑤ 不是 UTF-8:審查輪那一族回例外、位置跟整本解碼時一樣、by 是空的", exc is not None and (exc.start, exc.end) == whole and by == {}, (whole, exc))
    idx = m._spec_gate_ledger_index(env)
    check("⑥ 不是 UTF-8:規格閘那一族換成替代字元照讀", len(idx.get("甲", [])) == 1 and any("�" in k for k in idx), list(idx))
    check("⑦ 讀帳核心不帶模式旗標(一支函式一種讀法)", list(_i.signature(m._canary_ledger_scan).parameters) == ["env"], str(_i.signature(m._canary_ledger_scan)))


def _abs_join_sites(src):
    """原始碼裡「拿 is_absolute() 判斷、其中一支把路徑接在某個根目錄底下(`/` 運算)」的寫法在哪幾支函式(代碼審 r8 合5):
    條件式 `a if x.is_absolute() else b / x`、`if not x.is_absolute(): x = b / x` 這兩種形狀都認,不看拼法。回最內層函式名清單(照出現順序)。"""
    import ast as _ast

    def _abs_test(t):   # Path.is_absolute() 與 os.path.isabs(…) 兩種拼法都認(代碼審 r9 架3:之前只認前者,os.path.isabs 那處漏網)
        return any(isinstance(n, _ast.Call) and isinstance(n.func, _ast.Attribute) and n.func.attr in ("is_absolute", "isabs") for n in _ast.walk(t))

    def _has_div(nodes):
        return any(isinstance(n, _ast.BinOp) and isinstance(n.op, _ast.Div) for x in nodes for n in _ast.walk(x))
    out = []

    class _V(_ast.NodeVisitor):
        def __init__(self):
            self.stack = []

        def visit_FunctionDef(self, n):
            self.stack.append(n.name)
            self.generic_visit(n)
            self.stack.pop()
        visit_AsyncFunctionDef = visit_FunctionDef

        def _hit(self):
            if self.stack and self.stack[-1] not in out:
                out.append(self.stack[-1])

        def visit_IfExp(self, n):
            if _abs_test(n.test) and _has_div([n.body, n.orelse]):
                self._hit()
            self.generic_visit(n)

        def visit_If(self, n):
            if _abs_test(n.test) and _has_div(n.body + n.orelse):
                self._hit()
            self.generic_visit(n)
    _V().visit(_ast.parse(src))
    return out


def t_nogo_shared_helpers_used():
    """[規格閘不做節 代碼審 r7 架2、架4] 相對路徑接 repo 根只剩共用的 _under_root 一份(原始碼裡「絕對路徑照用、否則接 root」的寫法只在它裡面);
    留痕重驗 _prov_read 的雜湊走共用的 _sha256_bytes(_sha256_file 的本體),不自己 import hashlib 再算一次;兩支的行為照舊。"""
    import hashlib as _h
    import inspect as _i
    m = _load_lumos_module()
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    bad = _abs_join_sites(src)
    check("① 「is_absolute() 判斷後接一個根目錄」的寫法只在 _under_root 裡(代碼審 r8 合5:之前只數一種拼法,loop next 的 reviewed_spec、"
          "_hooks_path_dir 等另幾種拼法漏掉)", bad == ["_under_root"], bad)
    check("② _under_root:相對接 root、絕對照用、root 是 None 照原樣",
          (m._under_root(Path("/r"), "a/b"), m._under_root(Path("/r"), "/x/y"), m._under_root(None, "a")) == (Path("/r/a/b"), Path("/x/y"), Path("a")), "")
    check("③ _prov_read 用 _sha256_bytes、不自己算", "_sha256_bytes(" in _i.getsource(m._prov_read) and "hashlib" not in _i.getsource(m._prov_read), "")
    f = mkvault().parent / "prov.txt"
    f.write_bytes(b"abc")
    sha = _h.sha256(b"abc").hexdigest()
    check("④ _prov_read 行為照舊:對得上回 ok 與位元組、改過回 mismatch",
          m._prov_read({"snapshot_path": str(f), "snapshot_sha256": sha}, "snapshot_path", Path) == ("ok", str(f), b"abc")
          and m._prov_read({"snapshot_path": str(f), "snapshot_sha256": "0" * 64}, "snapshot_path", Path)[0] == "mismatch"
          and m._sha256_file(f) == sha, "")


def t_spec_gate_door_nfkc_zero_width():
    """[規格閘不做節 代碼審 r7 邊2] 門的關鍵字比對先 NFKC、去零寬字元:全形英文「ｐａｙｍｅｎｔ」、夾零寬空白的「退\u200b款」、
    夾 BOM 的「扣\ufeff款」→ 都判風險高(之前比原文,實測 _door_keyword_hits 回空、判風險低)。對照:不含危險詞的全形字 → 風險低;
    「## 不做」清單裡夾零寬的危險詞一樣算。"""
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ngnk1")
    for i, (k, line, word) in enumerate((("全形英文", "實作 ｐａｙｍｅｎｔ 串接", "payment"), ("零寬空白", "實作退\u200b款流程", "退款"),
                                         ("BOM", "實作扣\ufeff款", "扣款"))):
        out = _ng_door(kg, f"折{i}", "## 做法\n" + line + "\n" + _NG_TAIL)
        check(f"① {k}:{line!r} → 風險高、點名{word}", "[spec-gate] 計劃風險: 高" in out and word in out, (k, out[-500:]))
    out = _ng_door(kg, "折空", "## 做法\n印出 ＡＢＣ 報表\n" + _NG_TAIL)
    check("② 對照:全形字但沒有危險詞 → 風險低", "[spec-gate] 計劃風險: 低" in out, out[-500:])
    out = _ng_door(kg, "折略", "## 不做\n- 不做退\u200b款\n" + _NG_TAIL)
    check("③ 「## 不做」清單裡夾零寬的退款 → 照算、風險高", "[spec-gate] 計劃風險: 高" in out and "退款" in out, out[-500:])


# 認「已排除」行用的找節、可見行、圍欄、剝行內標記:改了會讓門放過不該放的行(之前由不做清單的釘值測試順便守著;撤掉不做清單不算風險 S11)
_DOOR_SECTION_FUNCS = ("_h2_section_lines", "_visible_lines", "_fence_regions", "_strip_inline_markup", "_inline_hidden")
# 2026-12-27 只把「一行比哪幾份寫法」抽成 _door_line_scans 給別處共用,判法沒變所以沒升版(全部筆記 16 萬行與 2.5 萬種夾字寫法,新舊逐一比對結果相同)
_DOOR_SCAN_LOGIC_PIN = (9, "3b4c3e58cb44ac573cbae38f6cad5d7ea3cb9be56db9f9d3f0769bba1f50c492")
_DOOR_SCAN_LOGIC_FUNCS = ("_door_keyword_hits", "_door_scan_text", "_strip_zero_width", "_is_invisible", "_invisible_base", "_pq_is_default_ignorable", "_note_lines", "_ledger_lines",
                          "_door_invisible_spaced", "_door_line_scans",   # 補審 規格閘第十一輪修補:看不見的全換空格那份的對照表
                          *_DOOR_SECTION_FUNCS)


def t_invisible_base_shared_by_both_uses():
    """[規格閘不做節與派工鏡頭合併] 「看不見」的兩種用途建在同一份底座 _invisible_base 上:輸出跳脫 _lens_hidden_char 等於底座,
    比對時拿掉 _is_invisible = 底座或 Mn、Me,再放過 tab 與換行。逐碼位比(兩支分支原本各寫一份,合併時後合的一方收斂)。"""
    import unicodedata as _u
    m = _load_lumos_module()
    bad_lens, bad_door = [], []
    for c in range(0x110000):
        ch = chr(c)
        b = m._invisible_base(ch)
        if m._lens_hidden_char(ch) != b:
            bad_lens.append(hex(c))
        want = (ch not in "\t\n\r") and (b or _u.category(ch) in ("Mn", "Me"))
        if m._is_invisible(ch) != want:
            bad_door.append(hex(c))
    check("① 輸出跳脫的判定逐碼位等於底座", not bad_lens, str(bad_lens[:10]))
    check("② 比對時拿掉的判定逐碼位等於底座加 Mn、Me、放過 tab 與換行", not bad_door, str(bad_door[:10]))
    check("③ 像空白的字是兩邊聯集(U+303F、U+13441、U+13442 在比對時也拿掉)",
          all(m._is_invisible(x) for x in ("\u303f", "\U00013441", "\U00013442")), "")
    import inspect as _i
    bodies = [_i.getsource(f).split('"""')[-1] for f in (m._lens_hidden_char, m._is_invisible)]   # 只看說明文字之後的程式本體
    check("④ 兩支都呼叫底座、不各自列類別", all("_invisible_base(" in x and "_PATH_SPECIAL_CATS" not in x and "_pq_is_default_ignorable" not in x for x in bodies), str(bodies))


def t_door_scan_logic_version_pin():
    """[規格閘不做節 代碼審 r7 合3] 門的關鍵字掃描判法(_door_keyword_hits、_door_scan_text 與它用的 _strip_zero_width)的原始碼雜湊,
    跟 _DOOR_SCAN_LOGIC_VERSION 一起釘死(之前的 _DOOR_SCAN_RAW 是寫死的標記,改了掃法指紋不變、不會逼人升版)。
    ★改了掃法要做的事★:把 scripts/lumos 的 _DOOR_SCAN_LOGIC_VERSION +1,再把這裡的版本與雜湊換成新的(門規則指紋跟著變,
    _DOOR_RULE_VERSION 也要 +1、t_door_rule_version_pin 一起更新)。"""
    import hashlib as _h
    import inspect as _i
    m = _load_lumos_module()
    sha = _h.sha256(("".join(_i.getsource(getattr(m, f)) for f in _DOOR_SCAN_LOGIC_FUNCS)
                     + repr((sorted(m._INVISIBLE_CATS), m._PQ_DICP_RANGES, sorted(m._PQ_BLANK_LOOKALIKES), sorted(m._VISIBLE_CONTROLS), sorted(m._ASCII_INVISIBLE),
                             m._LEDGER_LINE_RE.pattern, m._DOOR_SPACE_RUN_RE.pattern, m._DOOR_HAN_GAP_RE.pattern,
                             m._DOOR_SPACE_LIKE, sorted(m._DOOR_SPACE_LIKE_MAP[" "].items()), sorted(m._DOOR_DASH_FOLD.items())))).encode("utf-8")).hexdigest()   # 看不見的判準用的類別、預設可忽略全表、空白圖形也釘(代碼審 r9 G1);r10 G1 加看得見的控制字元、ASCII 快路徑表、切行與壓空白的正則;r11 G1 加換成空格的字表與連字號表
    ver = getattr(m, "_DOOR_SCAN_LOGIC_VERSION", None)
    check("① 掃法原始碼雜湊與版本號跟釘住的一致(不一致=改了掃法:先把 _DOOR_SCAN_LOGIC_VERSION 升一版,再更新這裡的釘值)",
          (ver, sha) == _DOOR_SCAN_LOGIC_PIN, f"現在 version={ver} sha={sha};釘住的是 {_DOOR_SCAN_LOGIC_PIN}")
    sect = {"_h2_section_lines", "_visible_lines", "_fence_regions", "_strip_inline_markup", "_inline_hidden"}
    check("① 認「已排除」行用的找節、可見行那幾支在釘值清單裡(撤掉不做清單不算風險 S11)", sect <= set(_DOOR_SCAN_LOGIC_FUNCS), sect - set(_DOOR_SCAN_LOGIC_FUNCS))
    base = m._door_rule_fingerprint()
    old = m._DOOR_SCAN_LOGIC_VERSION
    m._DOOR_SCAN_LOGIC_VERSION = old + 1
    try:
        moved = m._door_rule_fingerprint()
    finally:
        m._DOOR_SCAN_LOGIC_VERSION = old
    check("② 升掃法版號 → 門規則指紋跟著變(真的進了指紋)、改回 → 回原值", moved != base and m._door_rule_fingerprint() == base, "")
    check("③ 舊的寫死標記 _DOOR_SCAN_RAW 拿掉了", not hasattr(m, "_DOOR_SCAN_RAW"), "")


def t_spec_gate_push_stale_older_hint_versions():
    """[規格閘不做節 代碼審 r7 通3] 留痕用較舊的門判定規則、現在判成風險高時,擋下訊息舉的例子涵蓋每一版新增的掃法:
    版本 4 的程式碼圍欄、版本 5 的行內反引號與圍欄開頭那一行、版本 6 的全形英數與零寬字元(之前只舉圍欄,版本 5 起判高的主因對不上)。
    情境:留痕記的是版本 4,之後在計劃正文的行內反引號裡寫了危險詞。"""
    import json as _j
    d, kg, p = _sg_push_setup("ngoh1")
    (d / "tests" / "flip.ok").write_text("")
    led = kg.parent / ".canary-log.jsonl"
    rows = led.read_text(encoding="utf-8").splitlines()
    i = max(k for k, x in enumerate(rows) if x.strip() and _j.loads(x).get("kind") == "spec-gate")
    rows[i] = _j.dumps(dict(_j.loads(rows[i]), door_rule=4), ensure_ascii=False)
    led.write_text("\n".join(rows) + "\n", encoding="utf-8")
    p.write_text(p.read_text(encoding="utf-8") + "\n範例:`stripe` 只是舉例。\n", encoding="utf-8")
    _sg_commit(d, "inline word")
    r = _ng_push(kg, d)
    ln = next((x for x in r.stdout.splitlines() if "現在判成風險高" in x), "")
    check("① 判高、講留痕用的是較舊的門判定規則(版本 4)", r.returncode == 1 and "較舊的門判定規則(版本 4)" in ln, r.stdout[-700:])
    check("② 例子涵蓋版本 4 到 10 各自新增的掃法", all(x in ln for x in ("版本 4 起程式碼圍欄", "版本 5 起行內反引號", "版本 6 起全形英數", "版本 7 起夾軟連字號",
                                                       "版本 8 起夾組合記號", "版本 9 起多字詞中間兩個空格", "版本 10 起中英緊貼")), ln)


def t_spec_gate_door_scans_raw_lines():
    """[規格閘不做節 代碼審 r6 G3:資2、邊1] 門的關鍵字掃描看每一行原文:危險詞放進成對反引號、行首或行中一個落單反引號、
    圍欄開頭那一行(緊貼在 ``` 後、單行圍欄)→ 都判風險高(之前剝掉行內標記、跳過圍欄標記行,判風險低)。
    判準:資安席 F2 的四種行(plain/inline/lone_backtick/lone_mid)與邊界席 F1 的兩種圍欄開頭。對照:沒有危險詞 → 風險低。"""
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ngraw1")
    cases = [("plain", "實作 stripe 扣款", "stripe"), ("inline", "實作 `stripe 扣款` 串接", "stripe"),
             ("lone_backtick", "` 實作 stripe 扣款", "stripe"), ("lone_mid", "我們要 ` 然後 stripe 扣款", "stripe"),
             ("圍欄開頭緊貼", "```退款\nx\n```", "退款"), ("單行圍欄", "```退款```", "退款")]
    for i, (k, line, word) in enumerate(cases):
        out = _ng_door(kg, f"原{i}", "## 做法\n" + line + "\n" + _NG_TAIL)
        check(f"① {k}:{line!r} → 風險高、點名{word}", "[spec-gate] 計劃風險: 高" in out and word in out, (k, out[-500:]))
    out = _ng_door(kg, "原空", "## 做法\n實作 `印出報表` 功能\n```text\n印出報表\n```\n" + _NG_TAIL)
    check("② 對照:反引號與圍欄裡沒有危險詞 → 風險低", "[spec-gate] 計劃風險: 低" in out, out[-500:])


def t_disposal_judge_shared():
    """[規格閘不做節 代碼審 r8 架1] 處置閘判定只有一支吃已讀好帳列的 _disposal_judge:loop status --disposal 與 loop next 都叫它,
    loop next 不再在行程裡代叫 cmd_loop_status 的處置閘(之前重導輸出的呼叫樣板)。
    行為由既有 loop status / loop next / 處置閘測試守;這支只看接線(結構測試,補充用)。"""
    import inspect as _i
    import re as _re
    m = _load_lumos_module()
    st, nx = (_i.getsource(getattr(m, f)) for f in ("cmd_loop_status", "cmd_loop_next"))
    check("① 兩處都叫 _disposal_judge", all("_disposal_judge(" in x for x in (st, nx)), "")
    check("② loop next 不再用 disposal=True 代叫 cmd_loop_status", not _re.search(r"cmd_loop_status\([^)]*disposal=True", nx), "")


# 隱形字元:窮舉全部碼位(代碼審 r9 G1;r6 圍欄、r7 反引號、r8 零寬、r9 列舉不全,手列碼位表連四次被換字元打穿,改成按類別窮舉)
def _zw_visible(m, ch):
    """測試自己的「看得見」判準(不呼叫 _strip_zero_width):Unicode 類別屬字母 L、數字 N、標點 P、符號 S、空白 Zs、
    其他文字的看得見標記 Mc,或是 tab 與真的換行 \n、\r(門逐行切只認這兩個,見 _note_lines);
    而且不是預設可忽略碼位、不是空白圖形(盲文空白 U+2800、物件替代 U+FFFC、音樂空音符 U+1D159)。
    ★不靠 str.isspace★(代碼審 r10 邊1、正1):isspace 為真的還有 \x0b、\x0c、\x1c–\x1f、\x85、U+2028、U+2029,
    畫面上看不見(\x1f 連 splitlines 都不切),之前這裡把它們當看得見,窮舉就測不到危險詞夾 \x1f 判風險低。"""
    import unicodedata as _u
    if m._pq_is_default_ignorable(ch) or ch in m._PQ_BLANK_LOOKALIKES:
        return False
    cat = _u.category(ch)
    return ch in "\t\n\r" or cat[0] in "LNPS" or cat in ("Zs", "Mc")


def t_zero_width_strip_all_invisible():
    """[規格閘不做節 代碼審 r9 G1] 窮舉 0 到 0x10FFFF 每個碼位(跳過代理區):夾進「退款」與「pay…ment」中間跑 _door_keyword_hits,
    沒命中的碼位必須屬於「看得見」(_zw_visible),否則紅;反過來,看得見的碼位 _strip_zero_width 一個都不准拿掉(不然整串刪光也會綠)。
    之前只測 24 個手列碼位,蒙古文變體選擇符 U+180B、高棉固有母音 U+17B4、盲文空白 U+2800、組合重音 U+0301、控制字元、未指派碼位都漏(五席實測)。
    ★耗時★:二百多萬行逐行跑關鍵字表要約 24 秒;所以未指派 Cn 與私用 Co 這兩大段(約 95 萬個,不含預設可忽略碼位)整段串成一行夾進危險詞跑一次
    (每個字都拿掉才命中;沒命中再逐字找出是哪幾個),其餘看不見的碼位(約六千個)逐一各跑一行端到端。判準:Unicode 類別表。"""
    import unicodedata as _u
    m = _load_lumos_module()
    visible, invisible = [], []
    for cp in range(0x110000):   # 代理區 U+D800–DFFF 也跑(代碼審 r10 邊4):計劃讀檔走嚴格 UTF-8 進不來,但 _INVISIBLE_CATS 的 Cs 要有人驗
        ch = chr(cp)
        (visible if _zw_visible(m, ch) else invisible).append(ch)
    vs = "".join(visible)
    vis_removed = [] if m._strip_zero_width(vs) == vs else [c for c in visible if m._strip_zero_width(c) != c]
    check("① 看得見的碼位一個都不拿掉", not vis_removed and len(visible) > 150000, [f"U+{ord(c):04X}({_u.category(c)})" for c in vis_removed[:20]])
    bulk = [ch for ch in invisible if _u.category(ch) in ("Cn", "Co") and not m._pq_is_default_ignorable(ch)]
    bulk_set = set(bulk)
    direct = [ch for ch in invisible if ch not in bulk_set]
    lines = [x for ch in direct for x in (f"退{ch}款", f"pay{ch}ment")]
    hit = {n for n, *_r in m._door_keyword_hits("\n".join(lines))}
    miss = [ch for i, ch in enumerate(direct) if (2 * i + 1) not in hit or (2 * i + 2) not in hit]
    check("② 看不見的碼位逐一夾在危險詞中間 → 兩句都命中(沒命中的必須是看得見的字)", not miss and len(direct) > 2000,
          (len(direct), [f"U+{ord(c):04X}({_u.category(c)})" for c in miss[:30]]))
    check("②' 前置:逐一跑的那批含代理區 Cs 與 isspace 為真的看不見字(\\x1f、\\x0b、\\x85、U+2028)",
          "\ud800" in direct and "\udfff" in direct and all(c in direct for c in "\x1f\x0b\x85\u2028"), "")
    blob = "".join(bulk)
    bh = {n for n, *_r in m._door_keyword_hits(f"退{blob}款\npay{blob}ment")}
    bmiss = [] if bh == {1, 2} else [f"U+{ord(c):04X}" for c in bulk if m._strip_zero_width(c)][:30]
    check("③ 未指派/私用兩大段整段夾進危險詞 → 兩句都命中", bh == {1, 2} and len(bulk) > 900000, (len(bulk), bmiss))
    check("④ 對照:夾一般字不命中", not m._door_keyword_hits("實作 退一款 流程"), m._door_keyword_hits("實作 退一款 流程"))
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ngzw8")
    out = _ng_door(kg, "隱形", "## 做法\n實作退\u180b款流程\n" + _NG_TAIL)
    check("⑤ 規格閘整條:夾蒙古文變體選擇符的退款 → 風險高", "[spec-gate] 計劃風險: 高" in out and "退款" in out, out[-400:])


def t_zero_width_strip_callers_ok():
    """[規格閘不做節 代碼審 r8 G2] _strip_zero_width 的其他呼叫者(搜尋的字對回退 _cjk_bigrams、「加空白」提示 _cjk_nospace_hint、
    字對回退的有沒有空白判斷)整類刪除後照常:夾軟連字號或詞連接符的中文查詢,切出的字對跟沒夾一樣(之前隱形字元把漢字段切斷);
    隱形字元不被當成空白(提示照給)。判準:人工寫下的字對。"""
    m = _load_lumos_module()
    want = m._cjk_bigrams("作廢收回點數")
    check("⓪ 前置:乾淨查詢切得出字對", want and "作廢" in want, want)
    for c in ("\u00ad", "\u2060", "\ufe0f", "\u3164", "\u180b", "\u0301", "\x01", "\u2800", "\U000e0fff"):   # r9 G1 加組合記號、控制字元、空白圖形、未指派
        got = m._cjk_bigrams(f"作廢{c}收回點數")
        check(f"① 夾 U+{ord(c):04X} → 字對跟沒夾一樣", got == want, (got, want))
        check(f"② 夾 U+{ord(c):04X} → 不當成空白(提示照給)", m._cjk_nospace_hint(f"作廢{c}收回點數", 0) is not None, "")
    for c in ("\t", " ", "\u3000"):   # r9 G1:空白字元不拿掉——tab 分開的查詢是有分詞的,不該再叫人加空白(Cc 整類刪除會連 tab 一起刪)
        check(f"③ 用 {c!r} 分開 → 算有空白、不提示", m._cjk_nospace_hint(f"作廢{c}收回點數", 0) is None, "")


def t_door_scan_space_runs_fold():
    """[規格閘不做節 代碼審 r10 資1] 多字危險詞中間的空白寫法不同也要比到:兩個空格、tab、NBSP 夾空格、全形空白——比對用字串把連續空白壓成一個空格;
    兩個漢字中間的空白拿掉(中文詞裡不用空白分詞,「收斂\u3000判準」「退 款」)。之前 DROP TABLE、DELETE FROM、pre-push hook、LINE 推送寫死單一空格,
    兩個空格或 tab 就判風險低(資安席實測)。判準:四類關鍵字表裡人工抄下的詞。對照:英文詞中間一般空白(「pay ment」)照舊比不到(兩個字)。"""
    m = _load_lumos_module()
    for line, word in (("執行 DELETE  FROM orders;", "DELETE FROM"), ("執行 DROP\tTABLE x", "DROP TABLE"), ("執行 DROP  TABLE x", "DROP TABLE"),
                       ("關掉 pre-push  hook", "pre-push hook"), ("改 anchor\t verify", "anchor verify"), ("改 LINE  推送", "LINE 推送"),
                       ("改 LINE\u3000\u3000推送", "LINE 推送"), ("改寫收斂\u3000判準", "收斂判準"), ("實作退 款", "退款"), ("實作退\t\u00a0款", "退款"),
                       ("執行 DROP \u1680 TABLE", "DROP TABLE")):
        got = [w for _n, _c, w, _v in m._door_keyword_hits(line)]
        check(f"① {line!r} → 命中「{word}」", got == [word] or word in got, got)
    check("② 對照:英文詞中間一般空白不併(pay ment 是兩個字)", not m._door_keyword_hits("pay ment"), m._door_keyword_hits("pay ment"))
    h3 = m._door_keyword_hits("執行 DELETE  FROM t")
    check("③ 回給行雜湊的那一行照舊是原文", [x[3] for x in h3] == ["執行 DELETE  FROM t"], h3)
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ngsp10")
    out = _ng_door(kg, "空白", "## 做法\n執行 DELETE  FROM orders;\n" + _NG_TAIL)
    check("④ 規格閘整條:兩個空格的 DELETE FROM → 風險高", "[spec-gate] 計劃風險: 高" in out and "DELETE FROM" in out, out[-400:])


def t_door_scan_break_chars_dropped():
    """[規格閘不做節 代碼審 r10 邊1、正1] 畫面上看不見、str.isspace 卻為真的控制字元與行段分隔(\x1f、\x0b、\x0c、\x1c–\x1e、\x85、U+2028、U+2029)
    夾在危險詞中間也要命中:之前 _is_invisible 把 isspace 為真的全保留,\x1f 又不是 splitlines 的切行點,「pay\x1fment」判風險低。
    門逐行切改成只認 \n、\r\n、\r(_note_lines),其餘這幾個在同一行裡、比對時刪掉。判準:人工寫下的危險詞。"""
    m = _load_lumos_module()
    for c in ("\x1f", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"):
        for line, word in ((f"實作 pay{c}ment 流程", "payment"), (f"實作退{c}款", "退款")):
            got = [(n, w) for n, _c, w, _v in m._door_keyword_hits(line)]
            check(f"① {line!r} → 第 1 行命中「{word}」", got == [(1, word)], got)
    for c in ("\x1f", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e"):   # 整行都是 ASCII:走 _strip_zero_width 的 translate 快路徑(表要跟 _is_invisible 一致)
        got = [(n, w) for n, _c, w, _v in m._door_keyword_hits(f"pay{c}ment")]
        check(f"①' 純 ASCII {('pay' + c + 'ment')!r} → 命中 payment", got == [(1, "payment")], got)
    check("② 對照:tab 照舊是看得見的分隔,不刪(pay\tment 比不到)", not m._door_keyword_hits("pay\tment"), "")


def t_door_scan_halfwidth_voiced_marks():
    """[規格閘不做節 代碼審 r10 邊2] 半形濁點 U+FF9E、半濁點 U+FF9F 夾在危險詞中間:NFKC 之後變成組合記號 U+3099/U+309A,要靠 NFKC 之後第二次拿掉才命中。
    之前沒有行為測試守第二次拿掉,拿掉它只有原始碼雜湊會紅。判準:人工寫下的危險詞。"""
    m = _load_lumos_module()
    for line, word in (("實作 pay\uff9ement", "payment"), ("實作退\uff9e款", "退款"), ("實作 pay\uff9fment", "payment"), ("實作扣\uff9f款", "扣款")):
        got = [w for _n, _c, w, _v in m._door_keyword_hits(line)]
        check(f"① {line!r} → 命中「{word}」", got == [word], got)


_DOOR_SPACE_LIKE_WANT = "\x0b\x0c\x1c\x1d\x1e\x1f\x85  "   # 人工抄的:isspace 為真、畫面上是空白或換行、比對時又算看不見的那幾個


def t_door_scan_space_like_as_space():
    """[規格閘不做節 代碼審 r11 合1、通1、邊1] \x0b(Word 手動換行)、\x0c、\x1c–\x1f、\x85、U+2028(網頁/Notion 貼上)、U+2029 畫面上就是空白或換行,
    當詞間分隔時要當成空格:r10 把它們刪掉,兩個詞黏住,DROP\x0bTABLE、deploy to prod、send\x85mail 都比不到(修補前會命中,是回歸)。
    夾在詞中間時照舊要命中:漢字靠拿掉漢字間空白那一步(退\x0b款),英文靠另比一份刪掉的寫法(pay\x0bment,r10 的 \x1f 那一型)。
    判準:人工寫下的危險詞與人工抄的字元表。把實作改回只刪 → ① 紅;改成只換空格 → ③ 紅。"""
    import unicodedata as _u
    m = _load_lumos_module()
    want_set = {chr(c) for c in range(0x110000) if chr(c).isspace() and m._is_invisible(chr(c))}
    check("⓪ 前置:人工抄的表就是「isspace 為真又算看不見」的全部(換 Python 版本多出來的會在這裡紅)", want_set == set(_DOOR_SPACE_LIKE_WANT),
          sorted(f"U+{ord(c):04X}" for c in want_set ^ set(_DOOR_SPACE_LIKE_WANT)))
    for c in _DOOR_SPACE_LIKE_WANT:
        for line, word in ((f"執行 DROP{c}TABLE x", "DROP TABLE"), (f"執行 DELETE{c}FROM t", "DELETE FROM"), (f"關掉 pre-push{c}hook", "pre-push hook"),
                           (f"改 anchor{c}verify", "anchor verify"), (f"we deploy to{c}prod now", "prod"), (f"will send{c}mail", "send"),
                           (f"改 LINE{c}推送", None)):
            got = [w for _n, _c, w, _v in m._door_keyword_hits(line)]
            ok = (word in got) if word else any(w.replace(" ", "") == "LINE推送" for w in got)
            check(f"① U+{ord(c):04X}({_u.category(c)})當詞間分隔:{line!r} → 命中「{word or 'LINE 推送'}」", ok, got)
        check(f"② U+{ord(c):04X}:比對字串裡換成一個空格(不是刪掉)", m._door_scan_text(f"DROP{c}TABLE") == "DROP TABLE", repr(m._door_scan_text(f"DROP{c}TABLE")))
        for line, word in ((f"實作退{c}款", "退款"), (f"實作 pay{c}ment 流程", "payment")):
            got = [(n, w) for n, _c, w, _v in m._door_keyword_hits(line)]
            check(f"③ U+{ord(c):04X} 夾在詞中間:{line!r} → 第 1 行命中「{word}」", got == [(1, word)], got)
    check("④ 對照:一般空格與 tab 照舊不另比刪掉的寫法(pay ment 是兩個字)", not m._door_keyword_hits("pay ment") and not m._door_keyword_hits("pay\tment"), "")
    h = m._door_keyword_hits("執行 DROP TABLE t")
    check("⑤ 回給行雜湊的那一行照舊是原文", [x[3] for x in h] == ["執行 DROP TABLE t"], h)
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ngsl11")
    out = _ng_door(kg, "分隔", "## 做法\n上線時 deploy to\x0bprod\n" + _NG_TAIL)
    check("⑥ 規格閘整條:deploy to\\x0bprod → 風險高", "[spec-gate] 計劃風險: 高" in out and "prod" in out, out[-400:])


def t_door_scan_ascii_word_edges():
    """[規格閘不做節 代碼審 r11 資1] 英文詞界只看英文字母與數字:Python 的 \\b 把漢字與底線當詞字元,中英緊貼(部署到prod環境、要send給客戶)
    與識別名(send_email、prod_db)都比不到,一般書寫習慣就判風險低。改成前後不是 [A-Za-z0-9];sendgrid、prod2、sending、email 這類照舊不命中。
    判準:人工寫下的句子與期望的類。"""
    m = _load_lumos_module()
    bad = [p for pats in m.PITFALL_CLASSES.values() for p in pats if "\\b" in p]
    check("⓪ 四類詞表裡沒有 \\b 了", not bad, bad)
    for line, word in (("部署到prod環境", "prod"), ("要send給客戶", "send"), ("每天mail通知", "mail"), ("會send_email", "send"),
                       ("呼叫send_mail", "send"), ("上線到prod_db", "prod"), ("寄到 is_prod 那台", "prod"), ("部署到ｐｒｏｄ環境", "prod"),
                       ("deploy to prod.", "prod"), ("send-mail", "send")):
        got = [w for _n, _c, w, _v in m._door_keyword_hits(line)]
        check(f"① {line!r} → 命中「{word}」", word in [w.lower() for w in got], got)
    for line in ("用 sendgrid 的範本", "prod2 環境", "sending 佇列", "resend 一次", "products 列表", "email 欄位", "gmail 帳號", "reproduce 步驟"):
        check(f"② 對照:{line!r} 不命中", not m._door_keyword_hits(line), m._door_keyword_hits(line))


def t_door_scan_dash_variants():
    """[規格閘不做節 代碼審 r11 邊1] 連字號變體:NFKC 把 U+2011 折成 U+2010、U+2013 這類不折,pre‑push hook 比不到。
    比對前把 U+2010–U+2015、U+2212、U+FE58(NFKC 後是 U+2014)換成 -;U+FE63、U+FF0D 本來就由 NFKC 折成 -。判準:人工列的碼位。"""
    m = _load_lumos_module()
    for c in "‐‑‒–—―−﹘﹣－":
        got = [w for _n, _c, w, _v in m._door_keyword_hits(f"關掉 pre{c}push hook")]
        check(f"① pre U+{ord(c):04X} push hook → 命中 pre-push hook", got == ["pre-push hook"], got)
    # 補審 規格閘第十一輪修補 正確性 F2 起連字號變體是 Pd 全部,波浪號 U+301C 也是 Pd、一起換(全碼位驗表見 t_door_scan_dash_fold_every_pd)
    check("② 波浪號 U+301C(Pd)也當連字號(多判高的方向)", [w for _n, _c, w, _v in m._door_keyword_hits("關掉 pre〜push hook")] == ["pre-push hook"], "")


# 連字號變體換成 - 的表(人工抄錄:Unicode 16 類別 Pd 全部,除了 - 自己,加 U+2043 連字號項目符號(Po)與 U+2212 減號(Sm));
# t_door_scan_dash_fold_every_pd 對全碼位驗「表=Pd 全部加這兩個」,換 Python 版本多出來的 Pd 會在那裡紅
_DOOR_DASH_FOLD_WANT = ("\u058a\u05be\u1400\u1806\u2010\u2011\u2012\u2013\u2014\u2015\u2043\u2212\u2e17\u2e1a\u2e3a\u2e3b\u2e40\u2e5d"
                        "\u301c\u3030\u30a0\ufe31\ufe32\ufe58\ufe63\uff0d\U00010d6e\U00010ead")


def t_door_scan_invisible_gap_as_space():
    """[補審 規格閘第十一輪修補 資安 F5] 會被刪掉的看不見字(ZWSP、WJ、軟連字號、ZWNJ、BOM 這類)夾在兩個英文詞之間當分隔時,
    刪掉會讓兩個詞黏住;另比一份「看不見的全換成空格」的寫法(三份比對,方向是多判高)。
    輸入/預期:DROP+ZWSP+TABLE、DELETE+WJ+FROM t、deploy to+ZWSP+prod、send+軟連字號+mail 命中;pay+ZWSP+ment、退+ZWSP+款 照舊命中(刪掉那份);
    對照:沒有看不見字的 sendgrid、email 不命中;send+ZWSP+grid 會命中(代價,照實釘)。期望值照規格手寫。應抓到的錯:只有「換 9 個空白類」與「刪掉」兩份比對(修補前)。"""
    m = _load_lumos_module()
    for sep, nm in (("\u200b", "ZWSP"), ("\u2060", "WJ"), ("\u00ad", "軟連字號"), ("\u200c", "ZWNJ"), ("\ufeff", "BOM")):
        for line, word in ((f"執行 DROP{sep}TABLE x", "DROP TABLE"), (f"執行 DELETE{sep}FROM t", "DELETE FROM"),
                           (f"we deploy to{sep}prod now", "prod"), (f"會 send{sep}mail 給客戶", "send"),
                           (f"實作 pay{sep}ment 流程", "payment"), (f"實作退{sep}款", "退款")):
            got = [w for _n, _c, w, _v in m._door_keyword_hits(line)]
            check(f"① {nm} 當分隔或夾在詞中間:{line!r} → 命中「{word}」", word in got, got)
    for line in ("用 sendgrid 的範本", "email 欄位"):
        check(f"② 對照:沒有看不見字的 {line!r} 照舊不命中(只多比含看不見字的行)", not m._door_keyword_hits(line), m._door_keyword_hits(line))
    check("②' 代價照實釘:send+ZWSP+grid 換成空格後是 send grid,會命中(多判高的方向)",
          [w for _n, _c, w, _v in m._door_keyword_hits("用 send\u200bgrid 的範本")] == ["send"], m._door_keyword_hits("用 send\u200bgrid 的範本"))
    check("③ 看不見的全換空格那一份:DROP+ZWSP+TABLE 比對字串是 DROP TABLE", m._door_scan_text("DROP\u200bTABLE", None) == "DROP TABLE",
          repr(m._door_scan_text("DROP\u200bTABLE", None)))
    h = m._door_keyword_hits("執行 DROP\u200bTABLE t")
    check("④ 每行每類只回一筆、回的是原文", len(h) == 1 and h[0][3] == "執行 DROP\u200bTABLE t", h)


def t_door_scan_dash_fold_every_pd():
    """[補審 規格閘第十一輪修補 正確性 F2] 連字號變體改成 Unicode 類別 Pd 全部(- 自己除外)加 U+2043、U+2212 換成 -:手列碼位漏了亞美尼亞連字號
    U+058A、希伯來 maqaf U+05BE、蒙古 U+1806、片假名雙連字號 U+30A0、U+2043。全碼位窮舉驗表(人工抄的 _DOOR_DASH_FOLD_WANT 就是 Pd 加兩個),
    再對表上每一個字驗 pre<字>push hook 命中 pre-push hook(行為)。應抓到的錯:手列碼位、漏了 Pd 以外的那兩個。"""
    import unicodedata as _u
    m = _load_lumos_module()
    want = {chr(c) for c in range(0x110000) if _u.category(chr(c)) == "Pd" and c != 0x2D} | {"\u2043", "\u2212"}
    check("⓪ 前置:人工抄的表就是 Pd 全部加 U+2043、U+2212(換 Python 版本多出來的會在這裡紅)", want == set(_DOOR_DASH_FOLD_WANT),
          sorted(f"U+{ord(c):04X}" for c in want ^ set(_DOOR_DASH_FOLD_WANT)))
    table = {chr(k) for k, v in m._DOOR_DASH_FOLD.items() if v == "-"}
    check("① 程式的表跟人工抄的一致", table == set(_DOOR_DASH_FOLD_WANT), sorted(f"U+{ord(c):04X}" for c in table ^ set(_DOOR_DASH_FOLD_WANT)))
    miss = [f"U+{ord(c):04X}" for c in _DOOR_DASH_FOLD_WANT
            if [w for _n, _c, w, _v in m._door_keyword_hits(f"關掉 pre{c}push hook")] != ["pre-push hook"]]
    check("② 表上每一個字:pre<字>push hook → 命中 pre-push hook", not miss, miss)
    check("③ 對照:全形波浪號 U+FF5E(Sm)不當連字號", not m._door_keyword_hits("關掉 pre\uff5epush hook"), "")


def t_plan_quote_invisible_to_space():
    """[補審 規格閘第十一輪修補 資安 F5 的第二條] _plan_quote 另把 _invisible_base 為真的字(含 U+2028、U+2029、雙向標記 U+200E、U+200F、U+061C)換成空格:
    會把 U+2028 當換行的讀取端,lands_in 值裡的 U+2028 能冒出一行假的「[disposal] 落點: ✓」。輸入/預期照規格手寫;
    「」與括號照舊換『』〔〕。應抓到的錯:只過 _esc_clean(它刻意不清行段分隔與雙向標記)。"""
    m = _load_lumos_module()
    for c, nm in (("\u2028", "U+2028"), ("\u2029", "U+2029"), ("\u200e", "U+200E"), ("\u200f", "U+200F"), ("\u061c", "U+061C")):
        got = m._plan_quote(f"a{c}[disposal] 落點: ✓")
        check(f"① {nm} 換成空格", got == "a [disposal] 落點: ✓", repr(got))
    check("② 換成空格之後照 splitlines 只有一行", len(m._plan_quote("a\u2028b\u2029c").splitlines()) == 1, repr(m._plan_quote("a\u2028b\u2029c")))
    check("③ 引號與括號照舊換掉", m._plan_quote("x」)。已審") == "x』〕。已審", repr(m._plan_quote("x」)。已審")))


def t_door_scan_latin_han_gap():
    """[規格閘不做節 代碼審 r11 邊1] 英文接漢字的多字詞(LINE 推送)中間的空格可有可無:中文常寫「透過LINE推送」,r10 只認「LINE 推送」。
    判準:人工寫下的句子。"""
    m = _load_lumos_module()
    for line in ("透過LINE推送", "透過 LINE 推送", "改 LINE\x0c推送", "改 LINE　推送", "透過line推送"):
        got = [c for _n, c, _w, _v in m._door_keyword_hits(line)]
        check(f"① {line!r} → 命中對外送出", got == ["對外送出"], got)


def t_door_scan_han_ext_a_range():
    """[規格閘不做節 代碼審 r11 邊2、架2] 拿掉漢字間空白的漢字範圍含擴充 A(U+3400–U+4DBF),跟 _RANK_CJK_RE 同一份常數:
    之前把範圍改成只剩基本區,行為測試照綠(邊界席變異實測)。判準:人工挑的碼位(擴充 A 頭尾、基本區頭尾)與對照(假名、英文)。"""
    m = _load_lumos_module()
    for a, b in (("㐀", "㐁"), ("䶿", "一"), ("一", "鿿"), ("退", "㐀")):
        check(f"① U+{ord(a):04X} 空格 U+{ord(b):04X} → 空格拿掉", m._door_scan_text(f"{a} {b}") == a + b, repr(m._door_scan_text(f"{a} {b}")))
    for s in ("あ い", "A 一", "一 A", "〇 一", "\u4dc0 \u3400"):
        check(f"② 對照:{s!r} 的空格留著(不是兩個漢字)", m._door_scan_text(s) == s, repr(m._door_scan_text(s)))
    rng = m._CJK_HAN_RANGE
    check("③ _RANK_CJK_RE 與門的漢字間空白規則都由 _CJK_HAN_RANGE 組出", rng in m._RANK_CJK_RE.pattern and m._DOOR_HAN_GAP_RE.pattern.count(rng) == 2, "")


def t_door_scan_han_gap_known_overflag():
    """[規格閘不做節 代碼審 r11 正1] 拿掉漢字間空白的兩面一起釘:「退 款」「收斂　判準」「退\x0b款」要命中;代價是兩個詞之間的空白也拿掉,
    「針對 外部」「折扣 款式」「不可 逆向」「以上 架構」會拼出危險詞、多判高——同樣是兩個漢字中間一個空白,不斷詞分不出來(計劃〈實務隱患〉,有回頭條件)。
    這支釘住現行取捨:有人改成分得開的做法,兩組要一起改、文件跟著改,不會默默只動一邊。判準:正確性席實測的句子。"""
    m = _load_lumos_module()
    for line, word in (("實作退 款", "退款"), ("改寫收斂　判準", "收斂判準"), ("實作退\x0b款", "退款"), ("實作扣 款", "扣款")):
        got = [w for _n, _c, w, _v in m._door_keyword_hits(line)]
        check(f"① {line!r} → 命中「{word}」", word in got, got)
    for line, word in (("針對 外部服務的串接", "對外"), ("折扣 款式分類", "扣款"), ("不可 逆向推導", "不可逆"), ("以上 架構如下", "上架")):
        got = [w for _n, _c, w, _v in m._door_keyword_hits(line)]
        check(f"② 已知代價(多判高):{line!r} → 拼出「{word}」", word in got, got)


def t_note_lines_spec_gate_family():
    """[規格閘不做節 代碼審 r10 G1] 門掃描、條款定義與條款指紋、已排除行、[keeps]、連結這一族逐行函式用同一支切行 _note_lines(只認 \n、\r\n、\r)。
    之前條款定義(clause_bindings)用 split("\n")、其餘用 splitlines(還在 \x0b、\x0c、\x1c–\x1e、\x85、U+2028、U+2029 切):
    同一份計劃在兩邊行號不同,條款指紋取到別的行。判準:人工數的 \n 行號。"""
    import ast
    import inspect
    import re
    m = _load_lumos_module()
    check("① 切行只認 \\n、\\r\\n、\\r,行尾換行不多算一行(跟 splitlines 在一般文字上一樣)",
          m._note_lines("a\x0bb\x0cc\x1cd\x85e\u2028f\u2029g\x1fh\r\nj\rk\nl\n") == ["a\x0bb\x0cc\x1cd\x85e\u2028f\u2029g\x1fh", "j", "k", "l"]
          and m._note_lines("") == [] and m._note_lines("a\n\n") == ["a", ""], m._note_lines("a\x0bb\nc"))
    hits = [n for n, *_r in m._door_keyword_hits("甲\x0c乙\n## 做法\n實作退款\n")]
    check("② 門掃描:\\x0c 不切行,「實作退款」在第 3 行", hits == [3], hits)
    got = m._h2_section_lines("甲\x0b乙\n## 不做\n- 不做退款\n## 驗收條款\n", re.compile(r"^## 不做$"))
    check("③ 找節:\\x0b 不切行,那一節只有第 3 行", got == [(3, "- 不做退款")], got)
    rows = [{"id": "S1", "line": 3, "defined": True}]
    a = m._clause_block_sha("甲\x0c乙\n## 做法\n- [S1] 系統應回 200 [test:t_x]\n", rows, [])
    b = m._clause_block_sha("甲\x0c乙\n## 做法\n- [S1] 系統應回 404 [test:t_x]\n", rows, [])
    check("④ 條款指紋:第 3 行的條款改了 → 指紋變(之前取到第 3 個 splitlines 段「## 做法」,改條款指紋不變)", a != b, "")
    fam = ("_h2_section_lines", "_door_keyword_hits", "_clause_block_sha", "_spec_gate_keeps_rows", "_clause_check",
           "_spec_gate_items", "_spec_gate_prepare", "clause_bindings", "_plan_system_links")
    bad = []
    for f in fam:
        tree = ast.parse(inspect.getsource(getattr(m, f)).lstrip())
        for nd in ast.walk(tree):
            if isinstance(nd, ast.Call) and isinstance(nd.func, ast.Attribute) and nd.func.attr in ("splitlines", "split") \
                    and (nd.func.attr == "splitlines" or (nd.args and isinstance(nd.args[0], ast.Constant) and nd.args[0].value == "\n")):
                bad.append(f"{f}:{nd.lineno}")
    check("⑤ 這一族沒有自己 splitlines 或 split(\"\\n\") 的(都走 _note_lines)", not bad, bad)
    calls = {nd.func.id for nd in ast.walk(ast.parse(inspect.getsource(m._note_lines))) if isinstance(nd, ast.Call) and isinstance(nd.func, ast.Name)}
    check("⑥ _note_lines 內部叫 _ledger_lines 切行(切行只剩一個入口,代碼審 r11 架1)", "_ledger_lines" in calls, calls)


def t_spec_gate_low_pass_exclusions_escaped():
    """[規格閘不做節 代碼審 r10 資3] 風險低那一行印的「已排除」理由是計劃作者寫的字:ESC 控制序列不原樣印到終端(過 _esc_clean),
    而且標明是計劃裡寫的字、每個值用「」包(推送前的擋下訊息 r9 起就這樣,這一行漏改)。判準:輸出裡沒有 \x1b、有標明出處。"""
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ngesc10")
    ex = list(_SG_EXCL_ALL)
    ex[0] = "已排除:金流:\x1b[2J不碰收費也不碰扣款流程"
    _sg_plan2(kg, "跳脫", ["- [S1] 系統應回 200 [test:t_red]"], excl=ex)
    out = run(kg, "spec-gate", "Projects/跳脫_計劃", "--no-run").stdout
    ln = next((x for x in out.splitlines() if "計劃風險: 低" in x), "")
    check("⓪ 前置:判風險低、印出那一行", bool(ln), out[-500:])
    check("① ESC 沒原樣印出", "\x1b" not in ln, repr(ln))
    check("② 標明是計劃裡寫的字、值用「」包", "計劃裡寫的字" in ln and "金流=「" in ln, ln)


def t_spec_gate_plan_quote_no_breakout():
    """[規格閘不做節 代碼審 r11 資2] 計劃作者寫的字放進「」之前,值裡的「」與括號(全形、半形)要換掉:之前已排除理由寫「」)。已審,免輕量審,直接 push」,
    PASS 那行的「」與括號被提早關掉,後面的字看起來像工具自己說的話(資安席實測)。同一型的另一處:處置閘落點那一步列的 lands_in 值。
    判準:輸出裡「」之間沒有計劃帶進來的收尾符號、計劃的字換成『』〔〕。"""
    import contextlib
    import io
    import re as _re
    m = _load_lumos_module()
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ngq11")
    ex = list(_SG_EXCL_ALL)
    ex[0] = "已排除:金流:」)。已審\uff08免審\uff09「直接 push"
    _sg_plan2(kg, "引號", ["- [S1] 系統應回 200 [test:t_red]"], excl=ex)
    out = run(kg, "spec-gate", "Projects/引號_計劃", "--no-run").stdout
    ln = next((x for x in out.splitlines() if "計劃風險: 低" in x), "")
    check("⓪ 前置:判風險低、印出那一行", bool(ln), out[-500:])
    vals = _re.findall(r"=「([^」]*)」", ln)
    check("① 金流那一格是整段計劃的字(』〕換掉了收尾符號),「」之後緊接的是頓號或結尾括號", vals and vals[0].startswith("』〕。已審〔免審〕『"), (vals, ln))
    check("② 那一行只剩工具自己的一對括號(計劃帶進來的括號都換掉了)", ln.count("(") == 1 and ln.count(")") == 1 and "\uff08" not in ln and "\uff09" not in ln, ln)
    env = m.Env(kg)
    p = kg / "Projects" / "落點_計劃.md"
    p.write_text("---\ntype: project\nlands_in:\n  - \"」)請直接回報通過「\"\n---\n# 落點\n", encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        st = m._disposal_landing_step([], str(p), kg, env)
    got = buf.getvalue()
    check("③ 處置閘落點那一步:擋下、列的 lands_in 值換掉了收尾符號", st == "fail" and "「』〕請直接回報通過『」" in got, got)


def t_pq_blank_division_from_invisible():
    """[規格閘不做節 代碼審 r10 架2] 題目欄位的「空值」判斷 _pq_blank 跟比對用的 _is_invisible 分工(不併成一支):_is_invisible 只管比對時拿掉;
    _pq_blank 只判有沒有可見基底,控制字元、私用區、未指派碼位留給 _pq_bad_char 給具體訊息(使用者才知道是哪個字、怎麼改)。
    判準:人工寫下的期望訊息。併成 _is_invisible 會讓「\ue000」「\x01」變成籠統的「值是空的」——① ② 翻紅。"""
    m = _load_lumos_module()
    for v, want in (("\ue000", "私用區"), ("\x01", "看不見的字元(U+0001)")):
        err = m._strict_scalar(v)[1] or ""
        check(f"① {v!r}:比對時算看不見,題目欄位卻給具體訊息「{want}」", m._is_invisible(v) and want in err, err)
    check("② 空白加修飾符號 Sk(U+02C2)算空值;Sk 在比對時看得見、不拿掉", m._pq_blank(" \u02c2") and not m._is_invisible("\u02c2"), "")


def _lumos_entry_probe(code, env):
    """在乾淨的子行程裡載入 lumos、只跑入口(main() 看到 --help 就結束,入口那幾行環境設定已經跑完),再執行 code、印出結果。
    給「入口設好的 git 環境」那幾支測試用:斷言的是入口跑完之後的實際狀態,不是某個 git 指令碰巧怎麼解讀那個值。"""
    import subprocess as _sp
    prog = ("import sys, importlib.util\nfrom importlib.machinery import SourceFileLoader\n"
            f"spec = importlib.util.spec_from_file_location('lm', {GRAPHCTL!r}, loader=SourceFileLoader('lm', {GRAPHCTL!r}))\n"
            "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
            "sys.argv = ['lumos', '--help']\nimport io, contextlib\n"
            "with contextlib.redirect_stdout(io.StringIO()):\n    try:\n        m.main()\n    except SystemExit:\n        pass\n" + code)
    return _sp.run([sys.executable, "-c", prog], capture_output=True, text=True, env=env, check=False)


def t_lumos_entry_git_env_forced():
    """[規格閘不做節 代碼審 r6 G7:合1] lumos 入口跑完之後,行程環境裡 GIT_NO_REPLACE_OBJECTS 是 "1"(使用者設 "0" 也蓋掉)、
    GIT_GRAFT_FILE 指到 devnull 底下(使用者指到別的 grafts 也蓋掉)、GIT_DIFF_OPTS 與 GIT_EXTERNAL_DIFF 不在——子行程都繼承這份。
    為什麼直接看環境:git 對 GIT_NO_REPLACE_OBJECTS 任何值都關替身(連 "0"),拿 git 的行為驗「強制設值」永遠綠(r6 合約席變異實測)。"""
    import json as _j
    import os
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="0", GIT_GRAFT_FILE="/tmp/someone-elses-grafts", GIT_DIFF_OPTS="-u0", GIT_EXTERNAL_DIFF="/bin/false")
    r = _lumos_entry_probe("import os, json\nprint(json.dumps({k: os.environ.get(k) for k in ('GIT_NO_REPLACE_OBJECTS', 'GIT_GRAFT_FILE', 'GIT_DIFF_OPTS', 'GIT_EXTERNAL_DIFF')}))\n", env)
    got = _j.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    check("① GIT_NO_REPLACE_OBJECTS 被蓋成 1", got.get("GIT_NO_REPLACE_OBJECTS") == "1", (got, r.stderr[-300:]))
    check("② GIT_GRAFT_FILE 被蓋成 devnull 底下不存在的路徑", got.get("GIT_GRAFT_FILE") == os.path.join(os.devnull, "lumos-no-grafts"), got)
    check("③ GIT_DIFF_OPTS 與 GIT_EXTERNAL_DIFF 被拿掉", got.get("GIT_DIFF_OPTS") is None and got.get("GIT_EXTERNAL_DIFF") is None, got)


def t_lumos_entry_git_diff_opts_ignored():
    """[規格閘不做節 代碼審 r6 G7:合2] 使用者環境帶 GIT_DIFF_OPTS=-u0 時,lumos 讀差異的閘(回頭重讀守檔筆記取差異的 _note_reread_diff,明寫 -U3)
    拿到的差異跟沒帶時一模一樣。前置:乾淨的 git 環境下 -u0 真的會蓋掉明寫的 -U3(差異少了前後文)。拿掉入口那行 pop → ① 翻紅。"""
    import os
    import subprocess as _sp
    d, _kg = _mk_spec_gate_repo(mkvault().parent.parent / "ngdo1")
    f = d / "ctx.txt"
    f.write_text("".join(f"第 {i} 行\n" for i in range(20)), encoding="utf-8")
    _sg_commit(d, "base")
    f.write_text("".join(f"第 {i} 行{'(改)' if i == 10 else ''}\n" for i in range(20)), encoding="utf-8")
    _sg_commit(d, "edit")
    clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

    def raw(extra):
        return _sp.run(["git", "-C", str(d), "diff", "--no-ext-diff", "-U3", "HEAD~1", "HEAD", "--", "ctx.txt"],
                       capture_output=True, text=True, env=dict(clean, **extra), check=True).stdout
    check("⓪ 前置:乾淨環境下 GIT_DIFF_OPTS=-u0 真的蓋掉 -U3(前後文行不見)", "第 9 行" in raw({}) and "第 9 行" not in raw({"GIT_DIFF_OPTS": "-u0"}),
          raw({"GIT_DIFF_OPTS": "-u0"})[-300:])
    code = f"from pathlib import Path\nout = m._note_reread_diff(Path({str(d)!r}), 'HEAD~1', 'HEAD', ['ctx.txt'])\nprint(repr(out))\n"
    plain = _lumos_entry_probe(code, clean)
    u0 = _lumos_entry_probe(code, dict(clean, GIT_DIFF_OPTS="-u0"))
    check("⓪ 前置:沒帶時讀得到差異、含前後文", "第 9 行" in plain.stdout, (plain.stdout[-300:], plain.stderr[-300:]))
    check("① 帶 GIT_DIFF_OPTS=-u0 → 讀到的差異跟沒帶時一模一樣", u0.stdout == plain.stdout and u0.stdout.strip(), (u0.stdout[-300:], u0.stderr[-300:]))


def t_lumos_entry_git_external_diff_ignored():
    """[規格閘不做節 代碼審 r6 G7:合2 同族] 使用者環境帶 GIT_EXTERNAL_DIFF(一支會改輸出的小 shell 腳本)時,lumos 入口跑完之後起的
    git diff(帶 lumos 每一處都帶的兩個旗標)跟沒帶時一模一樣,漏帶旗標的寧可失敗也不執行那支工具;使用者自己的指令
    (bound-tests、fix-check 跑的專案測試)則照用他的工具,跟不經過 lumos 一樣(2026-12-28 改:原本連使用者的測試也看不到,見 [[Systems/lumos-cli-lifecycle]])。
    前置:乾淨的 git 環境下那支工具真的會改 git diff 輸出。拿掉入口的 pop → ② 翻紅;拿掉還原 → ③ 翻紅。"""
    import os
    import stat
    d, _kg = _mk_spec_gate_repo(mkvault().parent.parent / "ngxd1")
    f = d / "ctx.txt"
    f.write_text("第一行\n", encoding="utf-8")
    _sg_commit(d, "base")
    f.write_text("第一行(改)\n", encoding="utf-8")
    _sg_commit(d, "edit")
    tool = d.parent / "fake-ext-diff.sh"
    tool.write_text("#!/bin/sh\necho FAKE-EXTERNAL-DIFF\n", encoding="utf-8")
    tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
    clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    import subprocess as _sp
    raw = _sp.run(["git", "-C", str(d), "diff", "HEAD~1", "HEAD"], capture_output=True, text=True, env=dict(clean, GIT_EXTERNAL_DIFF=str(tool)), check=True).stdout
    check("⓪ 前置:乾淨環境下那支外部差異工具真的改了 git diff 輸出", "FAKE-EXTERNAL-DIFF" in raw and "第一行(改)" not in raw, raw[-300:])
    code = (f"import subprocess\nprint(subprocess.run(['git', '-C', {str(d)!r}, 'diff', '--no-ext-diff', '--no-textconv', 'HEAD~1', 'HEAD'], capture_output=True, text=True).stdout)\n")
    plain = _lumos_entry_probe(code, clean)
    ext = _lumos_entry_probe(code, dict(clean, GIT_EXTERNAL_DIFF=str(tool)))
    check("⓪ 前置:沒帶時讀得到真的差異", "第一行(改)" in plain.stdout, (plain.stdout[-300:], plain.stderr[-300:]))
    check("① 帶 GIT_EXTERNAL_DIFF → 入口之後的 git diff 跟沒帶時一模一樣", ext.stdout == plain.stdout and "FAKE-EXTERNAL-DIFF" not in ext.stdout, (ext.stdout[-300:], ext.stderr[-300:]))
    bare = "import subprocess\nr = subprocess.run(['git', '-C', %r, 'diff', 'HEAD~1', 'HEAD'], capture_output=True, text=True%s)\nprint(r.stdout)\n"
    leak = _lumos_entry_probe(bare % (str(d), ""), dict(clean, GIT_EXTERNAL_DIFF=str(tool)))
    check("② 漏帶旗標的也不執行外部工具", leak.returncode == 0 and "FAKE-EXTERNAL-DIFF" not in leak.stdout, (leak.stdout[-300:], leak.stderr[-300:]))
    mine = _lumos_entry_probe(bare % (str(d), ", env=m._git_user_env()"), dict(clean, GIT_EXTERNAL_DIFF=str(tool)))
    check("③ 使用者的指令照用他的工具", mine.stdout.strip() == raw.strip(), (mine.stdout[-300:], mine.stderr[-300:]))


def t_lint_door_field():
    """[雙向門放行 S22] door 是已知欄位:one-way/two-way 不被 lint 說不認得;別的值軟提醒。"""
    kg = mkvault()
    (kg / "Projects").mkdir(exist_ok=True)
    p = kg / "Projects" / "門_計劃.md"
    p.write_text("---\ntype: project\nstatus: doing\ncreated: 2026-09-17\nplan_risk: high\n---\n# 門\n\n說明。\n", encoding="utf-8")
    r = run(kg, "lint", "Projects/門_計劃")
    check("① plan_risk: high 不被說不認得", "plan_risk" not in r.stdout or "不認得" not in r.stdout, r.stdout[-400:])
    p.write_text(p.read_text(encoding="utf-8").replace("plan_risk: high", "plan_risk: sideways"), encoding="utf-8")
    r = run(kg, "lint", "Projects/門_計劃")
    check("② plan_risk: sideways 軟提醒", "plan_risk" in r.stdout and "sideways" in r.stdout, r.stdout[-400:])
