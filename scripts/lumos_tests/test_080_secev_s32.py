# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_080_secev_s32:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_secev_cli_subcommands_parse():
    """security 族四個子命令各自進得了自己的 parser(main 裡頂層 parser 的變數名被子命令 parser 蓋掉時,全部都被當成同一支解析)。
    子命令跑真今天:證據日期改相對今天(use_relative_dates),否則凍結的 2026-12-01 審查到期後安全證據改印擋下、判不到解析(2026-12-02 主線 CI 紅)。"""
    r = _SgRepo()
    r.use_relative_dates()
    r.commit()
    for args, want in ((["security", "list", "--json"], '"purpose": "inventory"'),
                       (["security", "evidence", "--json", "--repo", str(r.root)], '"purpose": "evidence"'),
                       (["security", "approvals", "verify", "--repo", str(r.root)], "核可鏈"),
                       (["code-loop", "check", "--security-only", "--repo", str(r.root)], "安全證據")):
        p = subprocess.run([sys.executable, GRAPHCTL, *(["--vault", str(r.root / r.vault)] if args[1] == "list" else []), *args],
                           capture_output=True, text=True)
        check(f"CLI {' '.join(args[:3])} 進了自己的子命令", want in p.stdout, (p.stdout + p.stderr)[:400])



def t_secev_s27_keep_going_and_message():
    """S27:安全證據那一道與其他道同時擋而帶 --keep-going → 各道各自出訊息、LUMOS-BLOCKS 列出 security_evidence;
    lumos 的種類句子表 _CL_KIND_SAY 認得它(t_cl_kind_say_covers_reason_kinds 雙向比);擋下訊息是三段式(發生什麼、為什麼在意、指令獨立一行)。
    合成 repo 讓安全證據(缺 review)擋下;多道同時擋時各記一筆的掛鉤行為由 t_prepush_block_kinds_each_recorded 驗。"""
    r = _SgRepo()
    r.items = [r.behavior_item(), r.tq_item()]
    r.commit()
    p = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--keep-going", "--repo", str(r.root)],
                       capture_output=True, text=True)
    bl = [ln for ln in p.stdout.splitlines() if ln.startswith("LUMOS-BLOCKS:")]
    check("S27 --keep-going 的 LUMOS-BLOCKS 列出 security_evidence", bl and "security_evidence" in bl[-1], p.stdout[-500:] + p.stderr[-500:])
    err = p.stderr
    check("S27 發生什麼:護欄、種類、原因代碼", "安全證據 擋下:C1 [review] missing:review_record_missing" in err, err[-800:])
    check("S27 為什麼在意:一句白話", "在意的原因:" in err and "審查紀錄" in err, err[-800:])
    check("S27 怎麼修:指令獨立一行", any(ln.strip().startswith("lumos security evidence --commit") for ln in err.splitlines()), err[-800:])
    check("S27 退出 1", p.returncode == 1)
    import json as _j
    pj = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--keep-going", "--json", "--repo", str(r.root)],
                        capture_output=True, text=True)
    try:
        d = _j.loads(pj.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        d = {}
    check("S27 --json 的 blocks 帶 security_evidence、明細鍵也在", any(b.get("reason_kind") == "security_evidence" for b in d.get("blocks", []))
          and "security_evidence" in d, str(d.get("blocks")))


def t_secev_s28_local_equals_ci():
    """S28:本機推送前與 CI 對同一提交、同一主線 tip、同一 UTC 日期跑 code-loop check,安全證據判定完全相同,含核可鏈驗證結果
    (一份有核可的例外、一份沒核可的例外)。推送前掛鉤帶 --diff 遠端舊值..頂端 --at-sha --branch;CI 帶 --diff before..sha --at-sha --branch。"""
    import json as _j
    for label, kw in (("有核可的例外", {}), ("沒核可的例外", {"sign": False})):
        r = _sg_exc_repo(**kw)
        r.commit()
        base = _sg_git(r.root, "rev-parse", "HEAD~1")
        head = _sg_git(r.root, "rev-parse", "HEAD")
        def sec(args):
            p = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", *args, "--json", "--repo", str(r.root)],
                               capture_output=True, text=True)
            try:
                d = _j.loads(p.stdout.strip().splitlines()[-1]).get("security_evidence") or {}
            except (ValueError, IndexError):
                d = {}
            return {"controls": d.get("controls"), "approvals": d.get("approvals"), "blocked": d.get("blocked"), "gate": d.get("gate_code")}
        local = sec(["--diff", f"{base}..{head}", "--at-sha", head, "--branch", "main", "--keep-going"])
        ci = sec(["--diff", f"{base}..{head}", "--at-sha", head, "--branch", "main"])
        check(f"S28 {label}:本機與 CI 的安全證據判定完全相同", local["controls"] is not None and local == ci, f"{local}\n{ci}")


def _sg_branch(r, name="feat"):
    _sg_git(r.root, "checkout", "-q", "-b", name)


def t_secev_s29_freeze_shrink():
    """S29:推送版跟 merge-base 版或主線 tip 版比,資安條目被刪、降成 candidate 或 retired、或拿掉 security,而核可鏈上沒有有效的
    revision 核可 → 照舊當必驗並擋;有有效核可 → 放行並列前後版本;核可過期 → 照擋;整篇節點刪掉加核可 → 讀得到、放行;
    同一次推送搬圖譜目錄又削弱一條 → 擋。"""
    import datetime as _dt
    today = _dt.date(2026, 10, 20)
    def shrink(mut):
        r = _SgRepo()
        r.commit()
        _sg_branch(r)
        mut(r)
        r.commit("縮小")
        return r, _sg_eval(r, pushed_branch="feat", today=today)
    for label, mut in (("降成 candidate", lambda r: r.ctl.update(lifecycle="candidate")),
                       ("退成 retired", lambda r: r.ctl.update(lifecycle="retired", retirement_reason="不用了", replacement_id=None)),
                       ("拿掉 security", lambda r: r.ctl.update(concerns=["business"]))):
        r, rep = shrink(mut)
        check(f"S29 {label}、沒核可 → 照必驗、control_removed_unapproved、擋",
              "missing:control_removed_unapproved" in _sg_ctl(rep).get("control_codes", []) and rep["blocked"],
              str(_sg_ctl(rep).get("control_codes")) + str(rep["freeze"]))
    # 有核可的降級:before=主線版(revision, inputs),after=推送版
    r = _SgRepo()
    r.commit()
    before = {"revision": "r1", "inputs_sha256": _sg_inputs_sha(r.ctl)}
    _sg_branch(r)
    r.ctl["lifecycle"] = "candidate"
    after = {"revision": "r1", "inputs_sha256": _sg_inputs_sha(r.ctl)}
    r.add_entry("revision", "C1|Systems/SgHome#d1", {"control_id": "C1", "before": before, "after": after,
                                                     "decision_ref": "Systems/SgHome#d1"}, approved_on="2026-10-15", expires_on="2026-11-10")
    r.commit("有核可的降級")
    rep = _sg_eval(r, pushed_branch="feat", today=today)
    check("S29 有有效 revision 核可 → 不當必驗、放行、列出", not rep["blocked"] and rep["freeze"]["approved_revisions"]
          and rep["freeze"]["approved_revisions"][0]["id"] == "C1", str(rep["freeze"]) + str(rep["blocking"]))
    rep = _sg_eval(r, pushed_branch="feat", today=_dt.date(2026, 11, 11))
    check("S29 核可已過期 → 照擋", rep["blocked"] and "missing:control_removed_unapproved" in _sg_ctl(rep).get("control_codes", []),
          str(rep["freeze"]))
    # 整篇節點刪掉 + removed 核可
    r = _SgRepo()
    r.commit()
    before = {"revision": "r1", "inputs_sha256": _sg_inputs_sha(r.ctl)}
    _sg_branch(r)
    r.add_entry("revision", "C1|Systems/SgHome#d1", {"control_id": "C1", "before": before, "removed": True,
                                                     "decision_ref": "Systems/SgHome#d1"}, approved_on="2026-10-15", expires_on="2026-11-10")
    r.commit("先寫核可")
    (r.root / r.vault / "Systems/SgHome.md").write_text("---\ntype: system\nstatus: doing\ndecisions:\n  - content: 付款只認擁有者\n"
                                                        "    id: d1\n    decided: 2026-10-01\n    valid: true\n---\n# 拆了\n")
    _sg_git(r.root, "commit", "-qam", "刪整塊")
    rep = _sg_eval(r, pushed_branch="feat", today=today)
    check("S29 刪整篇登記加 removed 核可 → 放行", not rep["blocked"] and rep["freeze"]["approved_revisions"], str(rep["freeze"]) + str(rep["blocking"]))
    # 搬圖譜目錄又削弱一條
    r = _SgRepo()
    r.commit()
    _sg_branch(r)
    _sg_git(r.root, "mv", "docs/sg-knowledge", "docs/sg2-knowledge")
    r.vault = "docs/sg2-knowledge"
    r.ctl["required_evidence"] = ["behavior", "review"]
    r.ctl["evidence_refs"] = [x for x in r.ctl["evidence_refs"] if x["kind"] != "fault_sensitivity"]
    for it in r.items:
        if it.get("path") == "docs/sg-knowledge/Verification/SgEv.md":
            it["path"] = "docs/sg2-knowledge/Verification/SgEv.md"
    r.commit("搬家又削弱")
    rep = _sg_eval(r, pushed_branch="feat", today=today)
    w = [x for x in rep["freeze"]["weakened"] if x["id"] == "C1"]
    check("S29 搬圖譜目錄 + 削弱 → 照 id 對齊、判變弱、照嚴的擋(fault_sensitivity 照必要)",
          w and "required_evidence" in w[0]["fields"] and rep["blocked"]
          and _sg_kind(rep, "fault_sensitivity").get("verdict") == "missing", str(rep["freeze"]) + str(rep["blocking"]))


def t_secev_s30_early_exits_and_bases():
    """S30:取不到 HEAD、merge-base 等於 HEAD、算不出 merge-base 或 pitfalls 失敗這些既有放行早退時,有登記的專案照判;
    起點算不出、淺層 clone、取不到提交而有登記 → 擋,淺層 clone 的訊息給 git fetch --unshallow;沒登記的淺層 clone 照舊放行;
    沒有 remote 也沒有本機 main/master → 空樹當起點照判。"""
    import tempfile
    r = _SgRepo()
    r.ctl["required_evidence"] = ["behavior"]       # 最低種類不夠 → 一定 unsound
    r.ctl["evidence_refs"] = [{"kind": "behavior", "node": "Verification/SgEv"}]
    r.items = [r.behavior_item()]
    r.commit()
    p = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--repo", str(r.root)], capture_output=True, text=True)
    check("S30 在主線上(merge-base 等於 HEAD 的早退路)照判、擋", p.returncode == 1 and "insufficient_required_evidence" in p.stderr,
          p.stdout[-300:] + p.stderr[-500:])
    # 淺層 clone
    sh = Path(tempfile.mkdtemp(prefix="gctl-sgsh-")) / "sh"
    _sg_git(r.root.parent, "clone", "-q", "--depth", "1", "file://" + str(r.root), str(sh))
    rep = _sg_eval(sh)
    check("S30 有登記的淺層 clone → shallow_clone 擋、訊息給 git fetch --unshallow",
          rep["gate_code"] == "shallow_clone" and rep["blocked"] and "git fetch --unshallow" in (rep["gate_detail"] or ""), str(rep["gate_code"]))
    plain = Path(tempfile.mkdtemp(prefix="gctl-sgpl-")) / "p"
    plain.mkdir()
    _sg_git(plain, "init", "-q", "-b", "main")
    (plain / "a.txt").write_text("a\n")
    _sg_git(plain, "add", "-A")
    _sg_git(plain, "commit", "-qm", "a")
    (plain / "b.txt").write_text("b\n")
    _sg_git(plain, "add", "-A")
    _sg_git(plain, "commit", "-qm", "b")
    sh2 = Path(tempfile.mkdtemp(prefix="gctl-sgsh2-")) / "sh"
    _sg_git(plain.parent, "clone", "-q", "--depth", "1", "file://" + str(plain), str(sh2))
    rep = _sg_eval(sh2)
    check("S30 沒登記的淺層 clone → 照舊放行", rep["status"] == "no_registration" and not rep["blocked"], str(rep["status"]))
    # 取不到提交而工作目錄有登記
    rep = _sg_eval(r, sha="0" * 40)
    check("S30 取不到要推的提交、工作目錄有登記 → commit_unavailable 擋", rep["gate_code"] == "commit_unavailable" and rep["blocked"],
          str(rep["gate_code"]))
    # 沒有 remote、沒有 main/master:分支叫 trunk 的新 repo
    nr = _SgRepo()
    _sg_git(nr.root, "branch", "-m", "main", "trunk")
    nr.commit()
    rep = _sg_eval(nr, pushed_branch="trunk")
    check("S30 沒有 remote 也沒有 main/master → 空樹起點照判(不是 mainline_unknown)",
          rep["gate_code"] is None and rep["mainline"]["sha"] is None and rep["controls"], str(rep["mainline"]) + str(rep["gate_code"]))
    # 有 remote 但沒有追蹤 ref → mainline_unknown(S52 另測完整)
    _sg_git(nr.root, "remote", "add", "origin", "file:///nonexistent")
    rep = _sg_eval(nr, pushed_branch="trunk")
    check("S30 有 remote 但認不出主線 → mainline_unknown,不退成空樹", rep["gate_code"] == "mainline_unknown" and rep["blocked"],
          str(rep["gate_code"]))


def t_secev_s31_inputs_weakened():
    """S31:required_evidence、threat_categories、assets、surfaces 少了值,evidence_refs 少了一種或列數變少,而核可鏈沒有 revision 核可
    → 照嚴的那版判並列出變弱的欄位;同一種類換指另一篇 Verification 不算變弱,例外與人審核可也不因此作廢。"""
    import json as _j
    def weaken(mut, label, field):
        r = _SgRepo()
        r.ctl["threat_categories"] = ["authz-object", "data-exposure"]
        r.ctl["assets"] = ["A1", "A2"]
        r.commit()
        _sg_branch(r)
        mut(r)
        r.commit("削弱")
        rep = _sg_eval(r, pushed_branch="feat")
        w = [x for x in rep["freeze"]["weakened"] if x["id"] == "C1"]
        check(f"S31 {label} → 列出變弱欄位 {field}", w and field in w[0]["fields"], str(rep["freeze"]))
        return rep
    rep = weaken(lambda r: (r.ctl.update(required_evidence=["behavior", "review"]),
                            r.ctl.update(evidence_refs=[x for x in r.ctl["evidence_refs"] if x["kind"] != "fault_sensitivity"])),
                 "required_evidence 少一種", "required_evidence")
    check("S31 照嚴的判:fault_sensitivity 照樣必要 → missing 並擋", _sg_kind(rep, "fault_sensitivity").get("verdict") == "missing"
          and rep["blocked"], str(_sg_kind(rep, "fault_sensitivity")))
    weaken(lambda r: r.ctl.update(threat_categories=["authz-object"]), "threat_categories 少一類", "threat_categories")
    weaken(lambda r: r.ctl.update(assets=["A1"]), "assets 少一個", "assets")
    rep = weaken(lambda r: r.ctl.update(evidence_refs=[x for x in r.ctl["evidence_refs"] if x["kind"] != "review"]),
                 "evidence_refs 少了 review 那種", "evidence_refs.kinds")
    r = _SgRepo()
    r.ctl["evidence_refs"] = r.ctl["evidence_refs"] + [{"kind": "behavior", "node": "Verification/SgEv2"}]
    r.extra_md = {"Verification/SgEv2.md": "---\ntype: verification\nstatus: pass\nvalid_under: x\nrevalidate_when: y\n---\n# 2\n"}
    r.commit()
    _sg_branch(r)
    r.ctl["evidence_refs"] = [x for x in r.ctl["evidence_refs"] if x["node"] != "Verification/SgEv2"]
    r.commit("少一列")
    rep = _sg_eval(r, pushed_branch="feat")
    check("S31 某種類列數變少 → evidence_refs.count 變弱、缺的列判 missing:evidence_ref_removed",
          any("evidence_refs.count" in x["fields"] for x in rep["freeze"]["weakened"])
          and "missing:evidence_ref_removed" in _sg_kind(rep, "behavior").get("codes", []), str(rep["freeze"]) + str(_sg_kind(rep, "behavior")))
    # 同一種類換指另一篇:不算變弱,例外與人審核可不作廢
    r = _sg_exc_repo(exp="2026-10-30", approved="2026-10-15")
    r.commit()
    _sg_branch(r)
    fence_old = (r.root / r.vault / "Verification/SgEv.md").read_text()
    r.extra_md = {"Verification/SgEvNew.md": fence_old.replace("# SgEv", "# SgEvNew")}
    r.ctl["evidence_refs"] = [dict(x, node="Verification/SgEvNew") for x in r.ctl["evidence_refs"]]
    r.commit("換節點")
    rep = _sg_eval(r, pushed_branch="feat")
    check("S31 同種類換指另一篇 → 不算變弱", not [x for x in rep["freeze"]["weakened"] if x["id"] == "C1"], str(rep["freeze"]))
    check("S31 換節點後例外照樣有效(判定輸入雜湊不含節點名)", (_sg_ctl(rep).get("exception") or {}).get("status") == "valid"
          and not rep["blocked"], str(_sg_ctl(rep).get("exception")) + str(rep["blocking"]))


def t_secev_s32_s60_hook_tag_path():
    """S32/S60:推 tag 時 pre-push 對 tag 指的提交跑 code-loop check --security-only 並照擋;--security-only 回任何非 0(含 2)都擋,
    不 fail-open;回 0 放行。(CI 那半在 t_secev_s32_ci_tag_job)"""
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ppc_repo()
    try:
        stdin = f"refs/tags/release-1 {head} refs/tags/release-1 {'0' * 40}\n"
        for rc_fake, want_block in (("1", True), ("2", True), (None, False)):
            env = {}
            if rc_fake:
                env["FAKE_RCS"] = f"code-loop:{rc_fake}"
            rc, lines, out = _ppc_run(root, stdin, **env)
            called = [ln for ln in lines if "code-loop" in ln and "--security-only" in ln]
            check(f"S32 推 tag → 叫 code-loop check --security-only --at-sha <tag 的提交>(假 lumos 回 {rc_fake or 0})",
                  called and f"--at-sha {head}" in called[0], "\n".join(lines)[-600:])
            if want_block:
                check(f"S60 --security-only 回 {rc_fake} → 擋下、記一筆安全證據原因",
                      rc == 1 and _PPC_KIND_SENTENCES["security_evidence"] in out, f"rc={rc} {out[-600:]}")
            else:
                check("S32 --security-only 回 0 → 不因這道擋", _PPC_KIND_SENTENCES["security_evidence"] not in out, out[-600:])
    finally:
        _ppc_cleanup(root)


def t_secev_s32_ci_tag_job():
    """S32 的 CI 那半:工具鏈 CI 的 push 觸發含 tags、有一個只在 tag 推送跑的工作呼叫 code-loop check --security-only --at-sha,
    其他工作(prep 起頭的那一串)只在分支或 PR 跑。"""
    _need_src(".github/workflows/ci.yml")
    import re as _re
    y = (Path(GRAPHCTL).resolve().parent.parent / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    check("S32 CI push 觸發含 tags", _re.search(r"(?m)^on:\n  push:\n    branches: \[main\]\n(?:    #.*\n)*    tags: \['\*'\]", y) is not None, y[:400])
    m = _re.search(r"(?ms)^  security_tag:\n(.*?)(?=^  [a-z_]+:\n)", y)
    blk = m.group(1) if m else ""
    check("S32 security_tag 工作只在 tag 推送跑、呼叫 --security-only --at-sha \"$SHA\"",
          "github.ref_type == 'tag'" in blk and 'code-loop check --security-only --at-sha "$SHA"' in blk, blk[:600])
    check("S32 prep 只在分支或 PR 跑(shards、gates 跟著它)", "  prep:\n    if: github.event_name == 'pull_request' || github.ref_type == 'branch'" in y)



def t_secev_s33_kind_format_tool():
    """S33:kind 與 format 不在允許表同一列、工具類別產生不了該種類、或 targets 該種類要的鍵是空陣列
    → invalid:kind_format_mismatch、tool_kind_mismatch、targets_empty。"""
    r, rep = _sg_with_kind("secret_scan", dict(_SgRepo.behavior_item(None), kind="secret_scan"), req=["secret_scan"])
    check("S33 secret_scan 配 junit → kind_format_mismatch", "invalid:kind_format_mismatch" in _sg_codes(rep, "secret_scan", "C2"),
          str(_sg_codes(rep, "secret_scan", "C2")))
    it = _sg_sarif_item(tool="k6", tool_version="2.3.0")
    r, rep = _sg_with_kind("static_analysis", it, tools=[_SG_K6_TOOL], files=_sg_sarif_files())
    check("S33 static_analysis 配壓測工具 → tool_kind_mismatch", "invalid:tool_kind_mismatch" in _sg_codes(rep, "static_analysis", "C2"),
          str(_sg_codes(rep, "static_analysis", "C2")))
    r = _SgRepo()
    r.items[0] = r.behavior_item(targets={"tests": [], "legit_controls": ["t::legit"], "preconditions": ["t::pre"]})
    r.commit()
    rep = _sg_eval(r)
    check("S33 behavior 的 tests 是空陣列 → targets_empty", "invalid:targets_empty" in _sg_codes(rep, "behavior"), str(_sg_codes(rep, "behavior")))


def _sg_fence_raw(r, text):
    """直接把 Verification 的證據圍欄換成一段原文(壞圍欄樣本用)。"""
    full = r.commit
    def commit(msg="c"):
        sha = full(msg)
        p = r.root / r.vault / "Verification/SgEv.md"
        t = p.read_text()
        a = t.index("```lumos-evidence-v1")
        p.write_text(t[:a] + text)
        _sg_git(r.root, "commit", "-qam", "壞圍欄")
        return sha
    r.commit = commit


def t_secev_s34_fence_invalid():
    """S34:證據圍欄是壞 JSON、有未列的鍵、缺必填或型別錯 → 引用它的護欄的所有證據 invalid:evidence_fence_invalid;
    沒有讀法的 format → invalid:unsupported_format。"""
    import json as _j
    r0 = _SgRepo()
    r0.commit()
    good = r0.fence_items()
    for label, text in (("壞 JSON", "```lumos-evidence-v1\n{壞\n```\n"),
                        ("未列的鍵", "```lumos-evidence-v1\n" + _j.dumps({"schema_version": 1, "items": [dict(good[0], surprise=1)]}) + "\n```\n"),
                        ("缺必填", "```lumos-evidence-v1\n" + _j.dumps({"schema_version": 1, "items": [{k: v for k, v in good[0].items()
                                                                                                       if k != "observed_at"}]}) + "\n```\n"),
                        ("型別錯", "```lumos-evidence-v1\n" + _j.dumps({"schema_version": 1, "items": [dict(good[0], bindings="x")]}) + "\n```\n"),
                        ("巢狀過深", "```lumos-evidence-v1\n" + "[" * 5000 + "]" * 5000 + "\n```\n")):
        r = _SgRepo()
        _sg_fence_raw(r, text)
        r.commit()
        rep = _sg_eval(r)
        ok = all("invalid:evidence_fence_invalid" in _sg_codes(rep, k) for k in ("behavior", "fault_sensitivity", "review"))
        check(f"S34 {label} → 三個種類都 invalid:evidence_fence_invalid、不整道擋", ok and rep["gate_code"] is None,
              str([_sg_codes(rep, k) for k in ("behavior", "review")]) + str(rep["gate_code"]))
    r = _SgRepo()
    r.items[0] = r.behavior_item(format="zap_json")
    r.commit()
    rep = _sg_eval(r)
    check("S34 沒有讀法的 format → invalid:unsupported_format", "invalid:unsupported_format" in _sg_codes(rep, "behavior"),
          str(_sg_codes(rep, "behavior")))


def t_secev_s35_kind_mismatch_and_stale_node():
    """S35:圍欄項的 kind 不等於引用這篇的 evidence_refs 那一列的 kind → invalid:evidence_kind_mismatch;
    Verification 節點的 status 是 superseded 或 stale → stale:verification_node_stale;正常對照 qualified。"""
    r = _SgRepo()
    r.ctl["required_evidence"] = ["behavior", "review"]
    r.ctl["evidence_refs"] = [x for x in r.ctl["evidence_refs"] if x["kind"] != "fault_sensitivity"]
    r.commit()      # 這篇還有一項 fault_sensitivity,但引用這篇的列沒有這個種類
    rep = _sg_eval(r)
    check("S35 項的 kind 對不到引用它的列 → evidence_kind_mismatch", "invalid:evidence_kind_mismatch" in _sg_codes(rep, "behavior"),
          str(_sg_codes(rep, "behavior")))
    for st in ("stale", "superseded"):
        r = _SgRepo()
        r.verification_status = st
        r.commit()
        rep = _sg_eval(r)
        check(f"S35 Verification 是 {st} → stale:verification_node_stale", "stale:verification_node_stale" in _sg_codes(rep, "behavior")
              and _sg_kind(rep, "behavior").get("verdict") == "stale", str(_sg_codes(rep, "behavior")))
    r = _SgRepo()
    r.commit()
    check("S35 正常對照 → qualified", _sg_kind(_sg_eval(r), "behavior").get("verdict") == "qualified")


_SG_OSV = {"name": "osv-scanner", "category": "dependency_scan", "version": "2.7.0", "install_source": "release", "verify": "sha256:x",
           "decision_ref": "Systems/SgHome#d1", "budget": {"single_sec": 120}, "allowed_targets": ["loopback"], "coverage_proof": "osv_packages"}


def t_secev_s36_vulndb():
    """S36:dependency_scan 的 vulndb_fetched_at 距今超過 14 天(d14:第 14 天有效、第 15 天起)→ stale:vulndb_stale;晚於 observed_at
    → invalid:vulndb_after_observed;填版本號不是 ISO 8601 → invalid:evidence_fence_invalid。"""
    import datetime as _dt
    files = {"reports/sast.sarif": _sg_sarif([], driver=("osv-scanner", "2.7.0")),
             "reports/calib.sarif": _sg_sarif([_sg_hit("r.sqli")], driver=("osv-scanner", "2.7.0")),
             "reports/semgrep.json": b'{"results": [{"packages": [{"package": {"name": "x"}}]}]}'}
    def run(fetched, observed="2026-10-05T00:00:00+00:00", today=_dt.date(2026, 10, 20)):
        # 結束碼三道都記(0、0、1):沒記的話 0 筆結果的報告證明不了真的查過漏洞庫,判 scan_exit_unrecorded(見 t_secev_osv_exit_codes)
        it = _sg_sarif_item(kind="dependency_scan", tool="osv-scanner", tool_version="2.7.0", vulndb_fetched_at=fetched, observed_at=observed,
                            exit_codes=dict(_SG_OSV_EXIT_OK))
        r, _rep = _sg_with_kind("dependency_scan", it, tools=[_SG_OSV], files=files)
        return _sg_eval(r, today=today)
    for label, fetched, want in (("第 14 天", "2026-10-06T00:00:00+00:00", None), ("第 15 天", "2026-10-05T00:00:00+00:00", "stale:vulndb_stale")):
        rep = run(fetched, observed="2026-10-06T01:00:00+00:00")
        codes = _sg_codes(rep, "dependency_scan", "C2")
        check(f"S36 漏洞庫{label} → {want or '有效'}", (want in codes) if want else ("stale:vulndb_stale" not in codes
                                                                                     and _sg_kind(rep, "dependency_scan", "C2").get("verdict") == "qualified"),
              str(codes))
    rep = run("2026-10-10T00:00:00+00:00", observed="2026-10-05T00:00:00+00:00")
    check("S36 抓取晚於觀察 → vulndb_after_observed", "invalid:vulndb_after_observed" in _sg_codes(rep, "dependency_scan", "C2"))
    rep = run("osv-db 2026.10")
    check("S36 填版本號 → evidence_fence_invalid", "invalid:evidence_fence_invalid" in _sg_codes(rep, "dependency_scan", "C2"),
          str(_sg_codes(rep, "dependency_scan", "C2")))


_SG_OSV_EXIT_OK = {"report": 0, "coverage": 0, "calibration": 1}


def _sg_osv_files(main=None):
    """OSV 掃描的三份檔:SARIF 報告(預設 0 筆結果,跟連線失敗時寫出來的那份同形)、--all-packages 的 JSON(列得出套件)、校準 SARIF。"""
    return {"reports/sast.sarif": main if main is not None else _sg_sarif([], driver=("osv-scanner", "2.7.0")),
            "reports/calib.sarif": _sg_sarif([_sg_hit("r.sqli")], driver=("osv-scanner", "2.7.0")),
            "reports/semgrep.json": b'{"results": [{"packages": [{"package": {"name": "x"}}]}]}'}


def _sg_osv_eval(exit_codes="@absent", **over):
    it = _sg_sarif_item(kind="dependency_scan", tool="osv-scanner", tool_version="2.7.0", vulndb_fetched_at="2026-10-10T00:00:00+00:00",
                        observed_at="2026-10-10T00:00:00+00:00", **over)
    if exit_codes != "@absent":
        it["exit_codes"] = exit_codes
    _r, rep = _sg_with_kind("dependency_scan", it, tools=[_SG_OSV], files=_sg_osv_files())
    return rep


def t_secev_osv_exit_codes():
    """[[Issues/資安證據閘收了連線失敗的OSV報告]]:OSV-Scanner 連不上漏洞庫時結束碼 127、報告照寫、0 筆結果,覆蓋證明的 JSON 照樣列出鎖檔裡的套件
    ——報告內容跟「掃完、乾淨」分不出來(官方輸出文件:SARIF 沒有 invocations、JSON 沒有查庫成功的欄位;結束碼 0 乾淨、1 有發現、127 一般錯誤、
    128 沒套件、129 以上非結果錯誤)。所以覆蓋證明是 osv_packages 的證據要帶 exit_codes(報告、覆蓋證明、校準三道),
    沒帶 → invalid:scan_exit_unrecorded;報告或覆蓋證明不是 0/1、校準不是 1 → invalid:scan_exit_failed。原則:沒能證明真的掃過不准判合格。"""
    def v(rep):
        return _sg_kind(rep, "dependency_scan", "C2").get("verdict"), _sg_codes(rep, "dependency_scan", "C2")
    verdict, codes = v(_sg_osv_eval(dict(_SG_OSV_EXIT_OK)))
    check("OSV 結束碼 前置:三道都記、報告 0、覆蓋 0、校準 1 → qualified", verdict == "qualified", str(codes))
    verdict, codes = v(_sg_osv_eval(dict(_SG_OSV_EXIT_OK, report=1)))
    check("OSV 結束碼 前置:報告 1(有發現也算掃完)→ 不判結束碼問題", not any(c.startswith("invalid:scan_exit") for c in codes), str(codes))
    verdict, codes = v(_sg_osv_eval())
    check("OSV 結束碼 沒帶 exit_codes(單上那份連線失敗報告的形狀)→ invalid:scan_exit_unrecorded、不判合格",
          verdict == "invalid" and "invalid:scan_exit_unrecorded" in codes, str(codes))
    for miss in ("report", "coverage", "calibration"):
        ec = {k: x for k, x in _SG_OSV_EXIT_OK.items() if k != miss}
        verdict, codes = v(_sg_osv_eval(ec))
        check(f"OSV 結束碼 少記 {miss} 那一道 → invalid:scan_exit_unrecorded", "invalid:scan_exit_unrecorded" in codes, str(codes))
    verdict, codes = v(_sg_osv_eval({"report": 0, "coverage": 0}, calibration_path=None))
    check("OSV 結束碼 沒有校準檔時不要求校準那一道(照舊判 uncalibrated,不多報結束碼)",
          not any(c.startswith("invalid:scan_exit") for c in codes) and "uncalibrated:calibration_missing" in codes, str(codes))
    for label, ec in (("報告 127(連不上漏洞庫)", dict(_SG_OSV_EXIT_OK, report=127)),
                      ("覆蓋證明 127", dict(_SG_OSV_EXIT_OK, coverage=127)),
                      ("報告 128(沒套件)", dict(_SG_OSV_EXIT_OK, report=128)),
                      ("報告 2", dict(_SG_OSV_EXIT_OK, report=2)),
                      ("報告 -1", dict(_SG_OSV_EXIT_OK, report=-1)),
                      ("覆蓋證明 1(--all-packages 那道有發現也算掃完,反面:這筆不該紅)", None),
                      ("校準 0(校準樣本沒報出那一則)", dict(_SG_OSV_EXIT_OK, calibration=0)),
                      ("校準 127", dict(_SG_OSV_EXIT_OK, calibration=127))):
        if ec is None:
            verdict, codes = v(_sg_osv_eval(dict(_SG_OSV_EXIT_OK, coverage=1)))
            check(f"OSV 結束碼 {label}", verdict == "qualified", str(codes))
            continue
        verdict, codes = v(_sg_osv_eval(ec))
        check(f"OSV 結束碼 {label} → invalid:scan_exit_failed、不判合格", verdict == "invalid" and "invalid:scan_exit_failed" in codes,
              str(codes))
    for label, ec in (("值是字串", dict(_SG_OSV_EXIT_OK, report="0")), ("值是布林", dict(_SG_OSV_EXIT_OK, report=False)),
                      ("未列的鍵", dict(_SG_OSV_EXIT_OK, extra=0)), ("不是物件", [0, 0, 1]), ("空物件", {})):
        verdict, codes = v(_sg_osv_eval(ec))
        check(f"OSV 結束碼 形狀不對({label})→ invalid:evidence_fence_invalid", "invalid:evidence_fence_invalid" in codes, str(codes))
    # 範圍:結束碼只在覆蓋證明證明不了「查過漏洞庫」的工具(osv_packages)才必填;別的掃描工具沒帶照舊判
    _r, rep = _sg_with_kind("static_analysis", _sg_sarif_item(), tools=[_SG_SEMGREP], files=_sg_sarif_files())
    check("OSV 結束碼 範圍:semgrep 沒帶 exit_codes → 照舊 qualified", _sg_kind(rep, "static_analysis", "C2").get("verdict") == "qualified",
          str(_sg_codes(rep, "static_analysis", "C2")))
    it = dict(_SgRepo.behavior_item(None), exit_codes={"report": 0})
    r = _SgRepo()
    r.items[0] = it
    r.commit()
    check("OSV 結束碼 非 sarif 的證據寫 exit_codes → evidence_fence_invalid", "invalid:evidence_fence_invalid" in _sg_codes(_sg_eval(r), "behavior"),
          str(_sg_codes(_sg_eval(r), "behavior")))


def _sg_backing_line(r, head, groups, **over):
    import json as _j
    d = {"control_id": "C1", "control_revision": "r1", "kind": "fault_sensitivity", "head_sha": head, "groups": groups,
         "ts": "2026-10-01T00:00:00+00:00"}
    d.update(over)
    return _j.dumps(d, ensure_ascii=False, sort_keys=True)


def _sg_gk_item(r, **over):
    it = r.tq_item(format="guard_kill", targets={"recipe_ids": ["rcp1"]})
    it.pop("path")
    it.update(over)
    return it


def t_secev_same_second_takes_the_worse():
    """[S8] 兩條分支各寫一筆、同一秒:合併後不論哪筆排前面,只要有一筆沒咬住就擋;重跑一次(時間較新)就採用新的。
    兩筆都沒問題照樣合格;時間不同時照舊採用新的那筆,不看好壞。"""
    def mk(*rows):
        r = _SgRepo()
        r.items[1] = _sg_gk_item(r)
        r.commit()
        head = _sg_git(r.root, "rev-parse", "HEAD")
        lines = [_sg_backing_line(r, head, [{"recipe_id": "rcp1", "files": ["src/app.py"], "verdicts": [{"verdict": v, "weak": False, "head_sha": head}]}],
                                  ts="2026-10-01T00:00:%02d+00:00" % sec, control_revision=rev) for v, sec, rev in rows]
        r.files["docs/.security-backing.jsonl"] = ("\n".join(lines) + "\n").encode()
        saved = r.fence_items()
        r.fence_items = lambda: saved
        r.commit("背書")
        k = _sg_kind(_sg_eval(r), "fault_sensitivity")
        return k.get("verdict"), k.get("codes")
    good, bad = "killed", "survived"
    for other in ("killed_unattributed", "abort"):
        a, b = mk((other, 0, "r1"), (bad, 0, "r1")), mk((bad, 0, "r1"), (other, 0, "r1"))
        check("★同一秒兩筆都有問題(沒咬住、%s):判定跟先後無關,講最嚴重的那個★" % other, a == b and a[0] == "failed" and "failed:survived" in a[1], (a, b))
    for name, rows, ok in (("先咬住後沒咬住", ((good, 0, "r1"), (bad, 0, "r1")), False), ("先沒咬住後咬住", ((bad, 0, "r1"), (good, 0, "r1")), False),
                           ("三筆、壞的夾中間", ((good, 0, "r1"), (bad, 0, "r1"), (good, 0, "r2")), False),
                           ("兩筆都咬住", ((good, 0, "r1"), (good, 0, "r2")), True), ("平手之後重跑一次", ((good, 0, "r1"), (bad, 0, "r1"), (good, 1, "r1")), True),
                           ("新的那筆沒咬住", ((good, 0, "r1"), (bad, 1, "r1")), False), ("舊的那筆沒咬住", ((bad, 0, "r1"), (good, 1, "r1")), True)):
        v, detail = mk(*rows)
        check("★同一秒的背書:%s → %s★" % (name, "合格" if ok else "擋下"), (v == "qualified") == ok, detail)


def t_secev_s37_guard_kill_backing():
    """S37:guard kill 的配方改到的檔不在 bindings → kill_recipe_unbound;提交樹裡沒有背書(含寫了沒提交)→ missing:backing_missing;
    背書之後改程式 → stale;被截斷的行 → invalid:backing_truncated;只有 killed_unattributed → invalid:kill_unattributed;正常對照 qualified。"""
    def mk(groups=None, write=True, files_over=None, mutate_after=False, raw_line=None):
        r = _SgRepo()
        r.items[1] = _sg_gk_item(r)
        r.commit()
        head = _sg_git(r.root, "rev-parse", "HEAD")
        g = groups if groups is not None else [{"recipe_id": "rcp1", "files": ["src/app.py"],
                                               "verdicts": [{"verdict": "killed", "weak": False, "head_sha": head}]}]
        line = raw_line if raw_line is not None else _sg_backing_line(r, head, g)
        if write:
            r.files["docs/.security-backing.jsonl"] = (line + "\n").encode()
        saved = r.fence_items()
        r.fence_items = lambda: saved
        if write:
            r.commit("背書")
        if mutate_after:
            (r.root / "src/app.py").write_text("changed = 1\n")
            _sg_git(r.root, "commit", "-qam", "背書之後改程式")
        return r, _sg_eval(r)
    r, rep = mk()
    check("S37 正常對照(背書已提交、配方綁了)→ qualified", _sg_kind(rep, "fault_sensitivity").get("verdict") == "qualified",
          str(_sg_codes(rep, "fault_sensitivity")))
    r, rep = mk(groups=[{"recipe_id": "rcp1", "files": ["src/other.py"], "verdicts": [{"verdict": "killed", "weak": False}]}])
    check("S37 配方改到的檔沒綁 → kill_recipe_unbound", "invalid:kill_recipe_unbound" in _sg_codes(rep, "fault_sensitivity"),
          str(_sg_codes(rep, "fault_sensitivity")))
    r, rep = mk(write=False)
    check("S37 沒寫背書 → missing:backing_missing", "missing:backing_missing" in _sg_codes(rep, "fault_sensitivity"),
          str(_sg_codes(rep, "fault_sensitivity")))
    r = _SgRepo()
    r.items[1] = _sg_gk_item(r)
    r.commit()
    (r.root / "docs/.security-backing.jsonl").write_text(_sg_backing_line(r, _sg_git(r.root, "rev-parse", "HEAD"),
                                                                           [{"recipe_id": "rcp1", "files": ["src/app.py"],
                                                                             "verdicts": [{"verdict": "killed", "weak": False}]}]) + "\n")
    rep = _sg_eval(r)
    check("S37 寫了沒提交 → missing:backing_missing(閘門只讀提交樹)", "missing:backing_missing" in _sg_codes(rep, "fault_sensitivity"),
          str(_sg_codes(rep, "fault_sensitivity")))
    r, rep = mk(mutate_after=True)
    check("S37 背書之後改程式 → stale", _sg_kind(rep, "fault_sensitivity").get("verdict") == "stale", str(_sg_codes(rep, "fault_sensitivity")))
    r, rep = mk(raw_line='{"_truncated": true, "control_id": "C1"}')
    check("S37 截斷的行 → invalid:backing_truncated", "invalid:backing_truncated" in _sg_codes(rep, "fault_sensitivity"),
          str(_sg_codes(rep, "fault_sensitivity")))
    r, rep = mk(groups=[{"recipe_id": "rcp1", "files": ["src/app.py"], "verdicts": [{"verdict": "killed_unattributed", "weak": True}]}])
    check("S37 只有 killed_unattributed → invalid:kill_unattributed(不是籠統的沒有強證據)",
          "invalid:kill_unattributed" in _sg_codes(rep, "fault_sensitivity"), str(_sg_codes(rep, "fault_sensitivity")))
    r, rep = mk(groups=[{"recipe_id": "rcp1", "files": ["src/app.py"], "verdicts": [{"verdict": "survived", "weak": False}]}])
    check("S37 有 survived → failed:survived", "failed:survived" in _sg_codes(rep, "fault_sensitivity"))


def _sg_backing_cmd_repo():
    """security-backing 指令用的 fixture(S38 與捷徑寫入測試共用):guard kill 證據項指到家節點的真配方、本機 kill-log 有一筆 killed
    → (repo, run(*參數) 跑 code-loop security-backing C1)。"""
    import json as _j
    mod = _load_lumos_inproc()
    r = _SgRepo()
    r.items[1] = _sg_gk_item(r)
    rec = {"invariant": "他人不能付款", "test": "t_x", "file": "src/app.py", "old": "return order.owner == user", "new": "return True",
           "note": "拿掉擁有者檢查"}
    r.home_fm_extra = "kill_recipes: |-\n  " + _j.dumps([rec], ensure_ascii=False) + "\n"
    r.commit()
    rid = mod._kill_recipe_key("Systems/SgHome.md", rec["invariant"], rec["file"], rec["old"])
    # 圍欄的 recipe_ids 指到真的配方 id
    saved = [dict(it, targets={"recipe_ids": [rid]}) if it["format"] == "guard_kill" else it for it in r.fence_items()]
    r.fence_items = lambda: saved
    r.commit("圍欄指配方")
    head = _sg_git(r.root, "rev-parse", "HEAD")
    (r.root / "docs/.kill-log.jsonl").write_text(_j.dumps({"ts": "2026-10-01T00:00:00", "node": "Systems/SgHome.md", "commit": head[:8],
                                                            "invariant": rec["invariant"], "test": "t_x", "platform": "python",
                                                            "verdict": "killed", "note": "", "covers": [], "recipe_id": rid,
                                                            "head_sha": head, "weak": False}) + "\n")
    run = lambda *a: subprocess.run([sys.executable, GRAPHCTL, "code-loop", "security-backing", "C1", *a, "--repo", str(r.root)],
                                    capture_output=True, text=True)
    return r, run


def t_secev_s38_security_backing_command():
    """S38:code-loop security-backing 對同一護欄、種類與 head_sha 跑兩次 → 背書檔只多一筆;--supersede → 多一筆帶 supersedes 的更正,
    閘門跳過被更正那筆;閘門讀到多筆時取 head_sha 相符、沒被更正的最新一筆。"""
    import json as _j
    r, run = _sg_backing_cmd_repo()
    a, b = run(), run()
    bf = r.root / "docs/.security-backing.jsonl"
    rows = [ln for ln in bf.read_text().splitlines() if ln.strip()] if bf.exists() else []
    check("S38 同護欄同版本跑兩次 → 只多一筆", a.returncode == 0 and len(rows) == 1, a.stdout + a.stderr + b.stdout)
    c = run("--supersede")
    rows = [_j.loads(ln) for ln in bf.read_text().splitlines() if ln.strip()]
    check("S38 --supersede → 多一筆帶 supersedes(=被更正那一行的 sha256)", c.returncode == 0 and len(rows) == 2
          and rows[1].get("supersedes") == _sg_sha(bf.read_text().splitlines()[0].encode()), str(rows)[:500])
    _sg_git(r.root, "add", "docs/.security-backing.jsonl")
    _sg_git(r.root, "commit", "-qm", "背書")
    rep = _sg_eval(r)
    check("S38 寫入並提交後 → guard_kill 證據 qualified", _sg_kind(rep, "fault_sensitivity").get("verdict") == "qualified",
          str(_sg_codes(rep, "fault_sensitivity")))
    lines = bf.read_text().splitlines()
    newer = _j.loads(lines[1])
    newer_bad = dict(newer, groups=[dict(newer["groups"][0], verdicts=[{"verdict": "survived", "weak": False}])])
    newer_bad.pop("supersedes", None)
    newer_bad["ts"] = "2026-10-02T00:00:00+00:00"
    lines.append(_j.dumps(dict(newer_bad, head_sha="f" * 40), sort_keys=True))     # 不是祖先的 head_sha:不取
    bf.write_text("\n".join(lines) + "\n")
    _sg_git(r.root, "commit", "-qam", "多一筆別的版本")
    rep = _sg_eval(r)
    check("S38 多筆時取 head_sha 是祖先、沒被更正的那筆(不是祖先的那筆不取)", _sg_kind(rep, "fault_sensitivity").get("verdict") == "qualified",
          str(_sg_codes(rep, "fault_sensitivity")))


def t_secev_s39_review_independence_and_dates():
    """S39:審查人正規化後(大小寫、空白、全形半形)等於任一作者 → invalid:review_not_independent;到期日已過 → stale:review_expired;
    到期日晚於 observed_at 加 90 天 → invalid:review_expiry_too_long;正常對照 qualified。"""
    for label, over, want in (("大小寫與空白、全形不同的同名", {"reviewer": "  ＣＬＡＵＤＥ ", "author": ["someone", "claude"]},
                               "invalid:review_not_independent"),
                              ("過期", {"expires_on": "2026-10-19"}, "stale:review_expired"),
                              ("到期日太遠", {"expires_on": "2026-12-31"}, "invalid:review_expiry_too_long")):
        r = _SgRepo()
        r.items[2] = r.review_item(**over)
        r.commit()
        rep = _sg_eval(r)
        check(f"S39 {label} → {want}", want in _sg_codes(rep, "review"), str(_sg_codes(rep, "review")))
    r = _SgRepo()
    r.items[2] = r.review_item(expires_on="2026-12-30")       # 觀察 10-01 + 90 天 = 12-30 當天有效
    r.commit()
    check("S39 到期日恰為 observed_at + 90 天 → 有效", _sg_kind(_sg_eval(r), "review").get("verdict") == "qualified")


def t_secev_s40_s62_reviewer_kind():
    """S40/S62:要人的判斷只有 ai 紀錄蓋到、標 human 卻沒有對得上的 human_review 核可、人審核可後 bindings 或 kind 被改
    → missing:human_review_missing;不要人的判斷由 ai 紀錄蓋到算數;人審沒蓋 legit_control_real → human_review_missing。"""
    human_j = ["independent_oracle", "legit_control_real", "threshold_meaningful", "calibration_representative",
               "not_applicable_sound", "report_provenance"]
    cases = []
    r = _SgRepo()
    r.items[2] = r.review_item(reviewer_kind="ai")
    cases.append(("ai 紀錄蓋 independent_oracle 等要人的", r, "missing:human_review_missing"))
    r = _SgRepo()
    r.items[2] = r.review_item(_no_approval=True)
    cases.append(("標 human 但核可鏈上沒有", r, "missing:human_review_missing"))
    r = _SgRepo()
    r.items[2] = r.review_item(judgments=[j for j in _SG_JUDG if j != "legit_control_real"])
    cases.append(("人審沒蓋 legit_control_real", r, "missing:human_review_missing"))
    for label, r, want in cases:
        r.commit()
        rep = _sg_eval(r)
        check(f"S40 {label} → {want}", want in _sg_codes(rep, "review"), str(_sg_codes(rep, "review")))
    # 核可後刷新 bindings:人簽的是舊內容
    r = _SgRepo()
    r.commit()
    (r.root / "src/app.py").write_text("v2 = 1\n")
    r.files["src/app.py"] = b"v2 = 1\n"
    r.human_review = False                              # 不重簽
    r.commit("改程式並刷新 bindings")
    rep = _sg_eval(r)
    check("S40 人審核可之後刷新 bindings → human_review_missing(雜湊對不上,當成 ai)", "missing:human_review_missing" in _sg_codes(rep, "review"),
          str(_sg_codes(rep, "review")))
    # 核可後複製一份改成 deployment
    r = _SgRepo()
    r.ctl["required_evidence"] = r.ctl["required_evidence"] + ["deployment"]
    r.ctl["evidence_refs"] = r.ctl["evidence_refs"] + [{"kind": "deployment", "node": "Verification/SgEv"}]
    r.commit()
    r.extra_fence_items = [dict(r.review_item(), kind="deployment")]
    r.human_review = False
    saved = r.fence_items()
    r.fence_items = lambda: saved
    r.commit("複製成 deployment")
    rep = _sg_eval(r)
    check("S40 核可後複製一份改成 deployment → deployment human_review_missing", "missing:human_review_missing" in _sg_codes(rep, "deployment"),
          str(_sg_codes(rep, "deployment")))
    # 要人的由人審、不要人的由 ai 審 → 算數
    r = _SgRepo()
    r.items[2] = r.review_item(judgments=human_j)
    r.extra_fence_items = [r.review_item(reviewer="另一個 AI 會談", reviewer_kind="ai", judgments=["category_sufficient", "inventory_complete"])]
    r.commit()
    rep = _sg_eval(r)
    check("S40 不要人的判斷由 ai 紀錄蓋到 → 算數(review qualified)", _sg_kind(rep, "review").get("verdict") == "qualified",
          str(_sg_codes(rep, "review")))


def t_secev_s62_conditional_judgments():
    """S62:門檻只出現在壓測類證據、校準只出現在掃描類證據(種類 × 格式允許表裡有 k6_summary／sarif 的種類)。
    護欄沒有這兩類種類時不用蓋 threshold_meaningful、calibration_representative;report_provenance 與 not_applicable_sound
    由 ai 紀錄蓋到就算數;有 concurrency 而門檻只有 ai 蓋到、有掃描類而校準只有 ai 蓋到 → missing:human_review_missing。"""
    must_h = ["independent_oracle", "legit_control_real"]
    ai_j = ["not_applicable_sound", "report_provenance", "category_sufficient", "inventory_complete"]
    # ① 授權類護欄(behavior、fault_sensitivity、review):人只蓋必要人審的兩項,門檻與校準誰都沒蓋
    r = _SgRepo()
    check("S62 前置:預設護欄沒有壓測或掃描類種類", not ({"concurrency", "static_analysis", "dependency_scan", "secret_scan",
          "dynamic_scan", "config_scan"} & set(r.ctl["required_evidence"])), str(r.ctl["required_evidence"]))
    r.items[2] = r.review_item(judgments=must_h)
    r.extra_fence_items = [r.review_item(reviewer="另一個 AI 會談", reviewer_kind="ai", judgments=ai_j)]
    r.commit()
    rep = _sg_eval(r)
    check("S62 ① 沒有門檻與校準的護欄:人審不用蓋那兩項、報告來源與不適用由 ai 蓋 → review qualified",
          _sg_kind(rep, "review").get("verdict") == "qualified", str(_sg_codes(rep, "review")))
    # ② 同一條護欄,報告來源與不適用連 ai 都沒蓋 → 缺紀錄(不要人,但仍要有人或 AI 審過)
    r = _SgRepo()
    r.items[2] = r.review_item(judgments=must_h)
    r.extra_fence_items = [r.review_item(reviewer="另一個 AI 會談", reviewer_kind="ai", judgments=["category_sufficient", "inventory_complete"])]
    r.commit()
    rep = _sg_eval(r)
    check("S62 ② 報告來源與不適用誰都沒蓋 → missing:review_record_missing", "missing:review_record_missing" in _sg_codes(rep, "review"),
          str(_sg_codes(rep, "review")))
    # ③ 有壓測類種類:門檻只有 ai 蓋到 → 要人
    for extra_kind, judg in (("concurrency", "threshold_meaningful"), ("static_analysis", "calibration_representative"),
                             ("dynamic_scan", "calibration_representative")):
        r = _SgRepo()
        r.ctl["required_evidence"] = r.ctl["required_evidence"] + [extra_kind]
        other = [j for j in ("threshold_meaningful", "calibration_representative") if j != judg]
        r.items[2] = r.review_item(judgments=must_h + other)
        r.extra_fence_items = [r.review_item(reviewer="另一個 AI 會談", reviewer_kind="ai", judgments=ai_j + [judg])]
        r.commit()
        rep = _sg_eval(r)
        check(f"S62 ③ 護欄有 {extra_kind}、{judg} 只有 ai 蓋到 → missing:human_review_missing",
              "missing:human_review_missing" in _sg_codes(rep, "review"), str(_sg_codes(rep, "review")))
        # 對照:人也蓋了那一項 → review 不再缺人審
        r = _SgRepo()
        r.ctl["required_evidence"] = r.ctl["required_evidence"] + [extra_kind]
        r.items[2] = r.review_item(judgments=must_h + ["threshold_meaningful", "calibration_representative"])
        r.extra_fence_items = [r.review_item(reviewer="另一個 AI 會談", reviewer_kind="ai", judgments=ai_j)]
        r.commit()
        rep = _sg_eval(r)
        check(f"S62 ③ 對照:護欄有 {extra_kind}、人審蓋了 {judg} → review qualified",
              _sg_kind(rep, "review").get("verdict") == "qualified", str(_sg_codes(rep, "review")))


def t_secev_s68_review_no_expiry():
    """S68(d21,使用者 2026-10-21 裁「只在相關程式碼改動之後過期就好」):review 種類的審查紀錄與核可鏈上的 human_review
    expires_on 寫 null → 半年後照樣有效、不判 review_expired/approval_expired;綁定的檔一改照樣 stale:binding_changed。
    deployment 審查紀錄與 exception 核可寫 null → 照舊看不懂(不准順手放寬到別的種類與型別)。"""
    import datetime as _dt
    later = _dt.date(2027, 6, 1)
    # 對照:寫日期的人審,半年後過期(證明「半年後」這個時間點真的會讓有日期的紀錄失效)
    r = _SgRepo()
    r.commit()
    rep = _sg_eval(r, today=later)
    check("★前置★ 寫日期的審查紀錄半年後判 stale:review_expired", "stale:review_expired" in _sg_codes(rep, "review"),
          str(_sg_codes(rep, "review")))
    # ① 審查紀錄與人審核可都寫 null → 半年後仍 qualified,核可鏈那一筆仍 ok
    r = _SgRepo()
    r.review_expires = None
    r.hr_expires = None
    r.items[2] = r.review_item()
    r.commit()
    rep = _sg_eval(r, today=later)
    check("[S68] ① 不設期限的人審半年後仍 qualified", _sg_kind(rep, "review").get("verdict") == "qualified", str(_sg_codes(rep, "review")))
    st = [s for s in _sg_chain_status(rep) if "human_review" in str(s)]
    check("[S68] ① 核可鏈上不設期限的人審那一筆是 ok", bool(st) and all("ok" in str(s) for s in st), str(_sg_chain_status(rep)))
    # ② 同一份,改了綁定的程式檔、紀錄沿用舊綁定(真實 repo 沒重收時就是這樣)→ stale:binding_changed
    old = r.fence_items()
    r.items = [dict(it, bindings=old[k]["bindings"]) for k, it in enumerate(r.items)]
    r.files["src/app.py"] = r.files["src/app.py"] + b"\n# changed\n"
    r.commit()
    rep = _sg_eval(r, today=later)
    check("★前置★ ② 人審核可的內容沒變(差別只在程式檔)", ("human_review" in str(_sg_chain_status(rep)))
          and "approval_signer" not in str(_sg_chain_status(rep)), str(_sg_chain_status(rep)))
    check("[S68] ② 不設期限的人審:綁定的程式一改就 stale:binding_changed", "stale:binding_changed" in _sg_codes(rep, "review"),
          str(_sg_codes(rep, "review")))
    # ②' 簽這份人審的金鑰後來被撤銷 → 不設期限的人審一併失效;寫日期的照舊有效到自己的到期日(對照)
    for exp, want_revoked in ((None, True), ("2026-12-01", False)):
        r = _SgRepo(keys=2)
        r.review_expires = exp
        r.hr_expires = exp
        r.items[2] = r.review_item()
        r.commit()
        r.add_entry("approvers_revoke", r.keys[0]["principal"], {"principal": r.keys[0]["principal"]}, approved_on="2026-10-19",
                    expires_on="2027-10-01", key=1)
        r.commit()
        st = [x for x in _sg_chain_status(_sg_eval(r)) if "human_review" in str(x)]
        if want_revoked:
            check("[S68] ②' 不設期限的人審:簽章金鑰撤銷後判 approval_signer_revoked", bool(st) and "approval_signer_revoked" in str(st), str(st))
        else:
            check("[S68] ②' 對照:寫日期的人審,金鑰撤銷前簽的照舊 ok", bool(st) and all(str(x).endswith("'ok')") for x in st), str(st))
    # ①' payload:human_review 不帶 --expires-on → 要簽的那一筆 expires_on 是 null;exception 不帶 → 擋下 rc2
    import json as _j
    import subprocess as _sp
    r2 = _SgRepo()
    r2.review_expires = None
    r2.items[2] = r2.review_item()
    r2.commit()
    out = _sp.run([sys.executable, GRAPHCTL, "security", "approvals", "payload", "human_review", "C1#review", "--signer",
                   r2.keys[0]["principal"], "--repo", str(r2.root)], capture_output=True, text=True)
    body = next((_j.loads(ln) for ln in out.stdout.splitlines() if ln.startswith("{")), {})
    check("[S68] ①' human_review 不帶 --expires-on:payload 的 expires_on 是 null", out.returncode == 0 and "expires_on" in body
          and body["expires_on"] is None, out.stdout[-400:] + out.stderr[-400:])
    for typ in ("exception", "gate_setting", "revision", "consideration", "suppression", "tool_list_change", "threat_table_change",
                "approvers_add", "approvers_revoke"):
        out = _sp.run([sys.executable, GRAPHCTL, "security", "approvals", "payload", typ, "C1#behavior", "--signer",
                       r2.keys[0]["principal"], "--repo", str(r2.root)], capture_output=True, text=True)
        check(f"[S68] ①' {typ} 不帶 --expires-on 照舊擋下 rc2", out.returncode == 2 and "--expires-on" in out.stderr, out.stderr[-300:])
    # ③ deployment 審查紀錄寫 null → 照舊看不懂
    r = _SgRepo()
    r.ctl["required_evidence"] = r.ctl["required_evidence"] + ["deployment"]
    r.ctl["evidence_refs"] = r.ctl["evidence_refs"] + [{"kind": "deployment", "node": "Verification/SgEv.md"}]
    r.extra_fence_items = [r.review_item(kind="deployment", expires_on=None)]
    r.commit()
    rep = _sg_eval(r)
    check("[S68] ③ deployment 審查紀錄不准寫 null:判 evidence_fence_invalid", "invalid:evidence_fence_invalid" in _sg_codes(rep, "deployment"),
          str(_sg_codes(rep, "deployment")))
    # ④ 其他每一種核可型別寫 null → 形狀檢查判 approval_fields_missing;同一筆寫日期就過(對照,證明擋下的原因是 null)
    mod = _load_lumos_inproc()
    ks = ["enzo ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAINi5XJ+buAMDgD/TZmEnbMGByPgyDJrYV/tznhvwbVJR"]
    others = [t for t in mod._SECAPR_TYPES if t not in mod._SECAPR_NO_EXPIRY_TYPES]
    check("★前置★ ④ 其他核可型別一個都沒漏(至少十種)", len(others) >= 10, str(others))
    for typ in others:
        e = {"seq": 1, "prev_sha256": "", "project_id": "p", "type": typ, "target": "t", "content_sha256": "c",
             "approved_on": "2026-10-01", "expires_on": "2026-10-20", "signer": "enzo", "signature": "s"}
        if typ in ("approvers_init", "approvers_add"):
            e.update(keys=ks, content_sha256=mod._sha256_bytes(mod._secev_canon(ks)))
        check(f"★前置★ ④ {typ} 寫日期時形狀合格", mod._secapr_entry_shape(e) is None, str(mod._secapr_entry_shape(e)))
        check(f"[S68] ④ {typ} 不准寫 null:approval_fields_missing", mod._secapr_entry_shape(dict(e, expires_on=None)) == "approval_fields_missing",
              str(mod._secapr_entry_shape(dict(e, expires_on=None))))
    hr = {"seq": 1, "prev_sha256": "", "project_id": "p", "type": "human_review", "target": "C1#review", "content_sha256": "c",
          "approved_on": "2026-10-01", "expires_on": None, "signer": "enzo", "signature": "s"}
    check("[S68] ④ 對照:human_review 寫 null 形狀合格", mod._secapr_entry_shape(hr) is None, str(mod._secapr_entry_shape(hr)))


def t_secev_s69_not_applicable_conditional():
    """S69(d21):not_applicable_sound 只在護欄自己標 not_applicable、或推送版盤點有 outcome=not_applicable 的格子落在它的入口上時才要蓋;
    要蓋時 ai 蓋就算數、沒人蓋判 missing:review_record_missing。"""
    no_na = [j for j in _SG_JUDG if j != "not_applicable_sound"]
    # ① 沒有任何判不適用 → 不必蓋
    r = _SgRepo()
    r.items[2] = r.review_item(judgments=no_na)
    r.commit()
    rep = _sg_eval(r)
    check("[S69] ① 沒有判不適用的項目:沒人蓋 not_applicable_sound 也 qualified", _sg_kind(rep, "review").get("verdict") == "qualified",
          str(_sg_codes(rep, "review")))
    # ② 護欄自己標 not_applicable → 要蓋
    r = _SgRepo()
    r.ctl["reported_status"] = "not_applicable"
    r.items[2] = r.review_item(judgments=no_na)
    r.commit()
    rep = _sg_eval(r)
    check("[S69] ② 護欄自己標 not_applicable、沒人蓋 → missing:review_record_missing",
          "missing:review_record_missing" in _sg_codes(rep, "review"), str(_sg_codes(rep, "review")))
    # ③ 入口上有一格 outcome=not_applicable → 要蓋;ai 蓋到就算數
    na = {"surface": "S1", "asset": "A2", "category": "data-exposure", "outcome": "not_applicable", "threat_table_version": 1,
          "decision_ref": "Systems/SgHome#d1", "reason": "付款紀錄不外露"}
    r = _SgRepo()
    r.considerations = [na]
    r.items[2] = r.review_item(judgments=no_na)
    r.commit()
    rep = _sg_eval(r)
    check("[S69] ③ 判不適用的格子沒經核可(不算數)→ 不必蓋", "missing:review_record_missing" not in _sg_codes(rep, "review"),
          str(_sg_codes(rep, "review")))
    r.add_entry("consideration", "S1/A2/data-exposure", na, approved_on="2026-10-15", expires_on="2027-01-01", extra={"outcome": "not_applicable"})
    r.commit()
    rep = _sg_eval(r)
    cell = next((c for c in (rep.get("cells") or {}).get("cells", []) if c["id"] == "S1/A2/data-exposure"), {})
    check("★前置★ ③ 核可後那一格是 not_applicable", cell.get("state") == "not_applicable", str(cell))
    check("[S69] ③ 入口上有判不適用的格子、沒人蓋 → missing:review_record_missing",
          "missing:review_record_missing" in _sg_codes(rep, "review"), str(_sg_codes(rep, "review")))
    r.extra_fence_items = [r.review_item(reviewer="另一個 AI 會談", reviewer_kind="ai", judgments=["not_applicable_sound"])]
    r.commit()
    rep = _sg_eval(r)
    check("[S69] ③ 對照:ai 蓋了 not_applicable_sound → review qualified", _sg_kind(rep, "review").get("verdict") == "qualified",
          str(_sg_codes(rep, "review")))
    # ③' 同一入口上是核可過的 risk_accepted 格子(不是判不適用)→ 不必蓋(r2 正確性席 F1:只認 not_applicable)
    ra = dict(na, outcome="risk_accepted", compensating="付款紀錄只在內網可讀", expires_on="2026-11-10", reason="先接受")
    r = _SgRepo()
    r.considerations = [ra]
    r.items[2] = r.review_item(judgments=no_na)
    r.add_entry("consideration", "S1/A2/data-exposure", ra, approved_on="2026-10-15", expires_on="2026-11-10", extra={"outcome": "risk_accepted"})
    r.commit()
    rep = _sg_eval(r)
    cell = next((c for c in (rep.get("cells") or {}).get("cells", []) if c["id"] == "S1/A2/data-exposure"), {})
    check("★前置★ ③' 核可後那一格是 risk_accepted", cell.get("state") == "risk_accepted", str(cell))
    check("[S69] ③' 入口上只有接受風險的格子 → 不必蓋 not_applicable_sound", "missing:review_record_missing" not in _sg_codes(rep, "review"),
          str(_sg_codes(rep, "review")))
    # ④ 判不適用的格子在別的入口 → 不必蓋
    r = _SgRepo()
    r.considerations = [dict(na, surface="S9")]
    r.items[2] = r.review_item(judgments=no_na)
    r.commit()
    rep = _sg_eval(r)
    check("[S69] ④ 判不適用的格子不在這條護欄的入口上 → 不必蓋", "missing:review_record_missing" not in _sg_codes(rep, "review"),
          str(_sg_codes(rep, "review")))


def t_secev_s41_s43_limits_and_cache():
    """S41/S43:單一證據檔超過上限、不同證據 blob 總量超過上限、或證據項超過上限 → 只把超限的那幾項照固定排序判 invalid:evidence_too_large,
    同一份檔被多條護欄引用只算一次額度,其他護欄不受影響;同一份證據檔被很多條護欄引用時只解析一次、讀 blob 是批次。
    上限用測試接縫縮小(不在測試裡造幾百 MB 的檔);兩次跑超限的是同一批。"""
    import datetime as _dt
    mod = _load_lumos_inproc()
    keep = (mod._SECEV_FILE_MAX, mod._SECEV_TOTAL_MAX, mod._SECEV_ITEMS_MAX)
    try:
        r = _SgRepo()
        r.files["reports/big.xml"] = _sg_junit([("t::illegal", "passed"), ("t::legit", "passed"), ("t::pre", "passed")]) + b"<!--" + b"x" * 5000 + b"-->"
        r.extra_ctls = [dict(r.ctl, id="C2", source={"kind": "requirement", "claim": "C2", "decision_ref": "Systems/SgHome#d1"})]
        r.extra_fence_items = [dict(it, control_id="C2") for it in [r.behavior_item(path="reports/big.xml"), r.tq_item(), r.review_item()]]
        r.commit()
        mod._SECEV_FILE_MAX = 4000
        rep = mod._secev_evaluate(r.root, "HEAD", today=_dt.date(2026, 10, 20))
        check("S41 單檔超過上限 → 只有引用它的那項 evidence_too_large", "invalid:evidence_too_large" in _sg_codes(rep, "behavior", "C2")
              and _sg_kind(rep, "behavior", "C1").get("verdict") == "qualified", str(_sg_codes(rep, "behavior", "C2")))
        mod._SECEV_FILE_MAX = keep[0]
        mod._SECEV_TOTAL_MAX = len(r.files["reports/behavior.xml"]) + 10
        a = mod._secev_evaluate(r.root, "HEAD", today=_dt.date(2026, 10, 20))
        b = mod._secev_evaluate(r.root, "HEAD", today=_dt.date(2026, 10, 20))
        over = lambda rep: sorted((j["id"], k["kind"]) for j in rep["controls"] for k in j["kinds"] if any(
            "invalid:evidence_too_large" in it.get("codes", []) for it in k["items"]))
        check("S41 總量超限 → 照(路徑、blob)排序累加,超過的那幾份判 evidence_too_large", over(a) and over(a) == over(b), f"{over(a)} {over(b)}")
        mod._SECEV_TOTAL_MAX = keep[1]
        mod._SECEV_ITEMS_MAX = 4
        c = mod._secev_evaluate(r.root, "HEAD", today=_dt.date(2026, 10, 20))
        n_over = sum(1 for j in c["controls"] for k in j["kinds"] for it in k["items"] if "invalid:evidence_too_large" in it.get("codes", []))
        check("S41 證據項超過上限 → 第 5 項起判 evidence_too_large(共 6 項 → 2 項)", n_over == 2, str(n_over))
    finally:
        mod._SECEV_FILE_MAX, mod._SECEV_TOTAL_MAX, mod._SECEV_ITEMS_MAX = keep
    # S43:一千條護欄引用同一份 JUnit:只解析一次
    import json as _j
    r = _SgRepo()
    r.extra_ctls = [dict(r.ctl, id=f"M{i}", source={"kind": "requirement", "claim": f"M{i}", "decision_ref": "Systems/SgHome#d1"},
                         required_evidence=["behavior"], evidence_refs=[{"kind": "behavior", "node": "Verification/SgEv"}],
                         threat_categories=["data-exposure"]) for i in range(1000)]
    beh = r.behavior_item()
    r.extra_fence_items = [dict(beh, control_id=f"M{i}") for i in range(1000)]
    r.commit()
    import subprocess as _sp
    calls = {"n": 0}
    real = _sp.run
    def counting(*a, **k):
        calls["n"] += 1
        return real(*a, **k)
    _sp.run = counting
    try:
        t0 = _cpu_now()
        rep = mod._secev_evaluate(r.root, "HEAD", today=_dt.date(2026, 10, 20))
        dt = _cpu_now() - t0
    finally:
        _sp.run = real
    check("S43 一千條護欄引用同一份 JUnit → 判定只解析一次(解析計數遠小於護欄數)", rep.get("parse_count", 9999) <= 10,
          f"parse_count={rep.get('parse_count')} gate={rep.get('gate_code')} {rep.get('gate_detail')}")
    check("S43 讀 blob 是批次(git 子程序數不隨護欄數線性長)", calls["n"] < 200, f"git/子程序 {calls['n']} 次,{dt:.1f} 秒")
    check("S43 一千條在時間預算內判完", rep.get("gate_code") is None and dt < 60, f"{dt:.1f}s {rep.get('gate_code')}")


def t_secev_s42_deep_and_errors():
    """S42:證據檔是巢狀過深的 JSON 或 XML → 只讓引用它的那幾項 invalid:report_too_deep、其他照判;判定時拋出未預期例外 → evaluation_error 擋;
    兩者都不放行、不印 traceback。"""
    r, rep = _sg_with_kind("static_analysis", _sg_sarif_item(), tools=[_SG_SEMGREP],
                           files=_sg_sarif_files(main=b'{"version": "2.1.0", "runs": ' + b"[" * 100000 + b"]" * 100000 + b"}"))
    check("S42 深度 10 萬的 SARIF → report_too_deep,其他護欄照判", "invalid:report_too_deep" in _sg_codes(rep, "static_analysis", "C2")
          and _sg_ctl(rep, "C1").get("verdict") == "sound", str(_sg_codes(rep, "static_analysis", "C2")))
    r = _SgRepo()
    r.files["reports/behavior.xml"] = b"<testsuite>" + b"<a>" * 1000 + b"</a>" * 1000 + b"</testsuite>"
    r.commit()
    rep = _sg_eval(r)
    check("S42 深度 1000 的 XML → report_too_deep", "invalid:report_too_deep" in _sg_codes(rep, "behavior"), str(_sg_codes(rep, "behavior")))
    mod = _load_lumos_inproc()
    r = _SgRepo()
    r.commit()
    # 判定碼自己的錯(KeyError、IndexError、AttributeError…)跟外來資料型別錯同一種例外類別,最容易被兜底誤收成單項
    # report_malformed(代碼審 r2 規格對照席 Y2);每個證據格式的判法各注入一次,都要整道 evaluation_error
    for fn, exc in (("_secev_judge_junit", KeyError("注入的程式內部錯誤")), ("_secev_judge_tq", IndexError("注入")),
                    ("_secev_judge_review", AttributeError("注入")), ("_secev_judge_junit", RuntimeError("注入的判定錯誤"))):
        real = getattr(mod, fn)
        def boom(*a, _e=exc, **k):
            raise _e
        setattr(mod, fn, boom)
        try:
            rep = _sg_eval(r)
        finally:
            setattr(mod, fn, real)
        check(f"S42 {fn} 拋出程式內部的 {exc.__class__.__name__} → evaluation_error 擋、指出在判哪條(不收成單項 report_malformed)",
              rep["gate_code"] == "evaluation_error" and rep["blocked"] and "C1" in (rep["gate_detail"] or ""),
              str(rep["gate_code"]) + str(rep["gate_detail"]) + str(_sg_codes(rep, "behavior")))
    # 對照:外來證據欄位型別錯由讀法判成單項代碼(讀法回代碼、不丟例外;r3 起沒有專用例外類別),講出哪一列哪一欄
    bad = _sg_sarif([dict(_sg_hit("r.sqli"), level=["error"])])
    _r, rep = _sg_with_kind("static_analysis", _sg_sarif_item(), tools=[_SG_SEMGREP], files=_sg_sarif_files(main=bad))
    check("S42 對照:讀進來那一層判出的外來資料型別錯(results[0].level 是陣列)→ 只那一項 report_malformed、帶哪一欄、整道照判",
          rep["gate_code"] is None and "invalid:report_malformed" in _sg_codes(rep, "static_analysis", "C2")
          and "results[0].level" in str(_sg_kind(rep, "static_analysis", "C2").get("items", [{}])[0].get("detail")),
          str(rep["gate_code"]) + str(_sg_codes(rep, "static_analysis", "C2")))


def t_secev_s44_observed_in_future():
    """S44:observed_at 晚於要推的提交的 committer date → invalid:observed_in_future;晚於 author date 但早於 committer date(先跑測試再
    --amend 補進舊提交)→ 不判。"""
    r = _SgRepo()
    r.items[0] = r.behavior_item(observed_at="2099-01-01T00:00:00+00:00")
    r.commit()
    check("S44 晚於提交時間 → observed_in_future", "invalid:observed_in_future" in _sg_codes(_sg_eval(r), "behavior"))
    r = _SgRepo()
    r.items[0] = r.behavior_item(observed_at="2026-10-03T00:00:00+00:00")
    import os as _o
    full = r.commit
    _o.environ["GIT_AUTHOR_DATE"] = "2026-10-02T00:00:00+00:00"
    try:
        full()
    finally:
        _o.environ.pop("GIT_AUTHOR_DATE", None)
    rep = _sg_eval(r)
    check("S44 author date 早於觀察、committer date 晚於觀察 → 不判 observed_in_future",
          "invalid:observed_in_future" not in _sg_codes(rep, "behavior"), str(_sg_codes(rep, "behavior")))


def t_secev_s45_gate_setting():
    """S45:security_evidence.gate=warn 而核可鏈上有有效 gate_setting → 照算照印不擋;沒有核可、第 31 天、值寫 off 或亂碼、
    把歷史上已過期的那一筆貼回來 → 當 block 並印原因。"""
    import datetime as _dt
    import json as _j
    today = _dt.date(2026, 10, 20)
    def mk(gate="warn", approve=True, approved="2026-10-15", exp="2026-11-10"):
        r = _SgRepo()
        r.items = [r.behavior_item(), r.tq_item()]          # 缺 review → 平常會擋
        r.config = {"security_evidence": {"gate": gate}}
        if approve:
            r.add_entry("gate_setting", "security_evidence.gate", {"value": "warn"}, approved_on=approved, expires_on=exp)
        r.commit()
        return r
    rep = _sg_eval(mk(), today=today)
    check("S45 warn + 有效核可 → 照算照印、不擋", not rep["blocked"] and rep["warned_only"] and rep["blocking"], str(rep["gate_setting"]))
    for label, kw in (("沒有核可", dict(approve=False)), ("值寫 off", dict(gate="off")), ("值寫亂碼", dict(gate="wran"))):
        rep = _sg_eval(mk(**kw), today=today)
        check(f"S45 {label} → 當 block、印原因", rep["blocked"] and (rep["gate_setting"]["reason"] or any("看不懂" in w for w in rep["warnings"])),
              str(rep["gate_setting"]) + str(rep["warnings"]))
    rep = _sg_eval(mk(approved="2026-10-15", exp="2026-11-15"), today=today)
    check("S45 核可到期日減核可日 31 天 → 那一筆不算數、照 block", rep["blocked"], str(rep["gate_setting"]))
    r = mk(approved="2026-09-01", exp="2026-09-30")          # 已過期的舊核可
    old = r.chain_lines[-1]
    r.chain_lines.append(old)                                 # 原樣貼回來:seq 與前一筆雜湊接不上
    r.commit("貼回舊核可")
    rep = _sg_eval(r, today=today)
    check("S45 把歷史上已過期的那一筆貼回來 → 接不上鏈、照 block", rep["blocked"]
          and any(e["status"] == "approval:approval_chain_broken" for e in rep["approvals"]["entries"]), str(rep["approvals"]["entries"]))


def t_secev_s46_v1_v2_mixed():
    """S46:庫裡同時有 schema_version 1 與 2 的圍欄 → 兩種都讀;v1 塊缺 v2 欄位照預設(盤點列 missing_field、閘門判 threat_categories_missing);
    v1 塊出現 v2 鍵 → 未列出的欄位錯誤。"""
    import json as _j
    r = _SgRepo()
    v1 = {k: v for k, v in r.ctl.items() if k not in ("threat_categories", "threat_table_version")}
    v1 = dict(v1, id="V1C", source={"kind": "requirement", "claim": "v1 要求", "decision_ref": "Systems/SgHome#d1"},
              required_evidence=["behavior"], evidence_refs=[{"kind": "behavior", "node": "Verification/SgEv"}])
    r.extra_md = {"Systems/Old.md": "---\ntype: system\nstatus: doing\n---\n# Old\n```lumos-security-v1\n"
                  + _j.dumps({"schema_version": 1, "controls": [v1]}, ensure_ascii=False) + "\n```\n"}
    r.commit()
    rep = _sg_eval(r)
    inv = rep.get("inventory_report") or {}
    v1rec = [x for x in inv.get("records", []) if x["id"] == "V1C"]
    check("S46 v1 與 v2 兩種都讀到", v1rec and any(x["id"] == "C1" for x in inv.get("records", [])), str([x["id"] for x in inv.get("records", [])]))
    check("S46 v1 缺 threat_categories → 盤點列 missing_field", v1rec and {"kind": "missing_field", "field": "threat_categories"} in v1rec[0]["issues"],
          str(v1rec[0]["issues"] if v1rec else None))
    check("S46 閘門判 v1 護欄 threat_categories_missing", "threat_categories_missing" in _sg_ctl(rep, "V1C").get("control_codes", []),
          str(_sg_ctl(rep, "V1C")))
    r = _SgRepo()
    bad = dict(v1, threat_categories=["authz-object"])
    r.extra_md = {"Systems/Old.md": "---\ntype: system\nstatus: doing\n---\n# Old\n```lumos-security-v1\n"
                  + _j.dumps({"schema_version": 1, "controls": [bad]}, ensure_ascii=False) + "\n```\n"}
    r.commit()
    inv = _sg_eval(r).get("inventory_report") or {}
    errs = [e for e in (inv.get("errors") or []) if e.get("kind") == "invalid_record" and "threat_categories" in e.get("detail", "")]
    check("S46 v1 塊夾帶 threat_categories → 未列出的欄位錯誤", bool(errs), str(inv.get("errors"))[:400])


def t_secev_s47_toolchain_incomplete():
    """S47:test-quality 配套缺檔而專案有資安登記痕跡 → 整道擋 toolchain_incomplete(合成部署拿掉 test_quality.py 再跑)。"""
    import tempfile, shutil, json as _j
    r = _SgRepo()
    r.commit()
    d = Path(tempfile.mkdtemp(prefix="gctl-sgdep-"))
    shutil.copy2(GRAPHCTL, d / "lumos")
    for f in ("test_quality_scan.py", "test_quality_semgrep.py"):
        shutil.copy2(Path(GRAPHCTL).with_name(f), d / f)
    p = subprocess.run([sys.executable, str(d / "lumos"), "security", "evidence", "--json", "--repo", str(r.root)], capture_output=True, text=True,
                       cwd=r.root)      # 不站在真專案裡:那裡可能沒取出證據,少了補取模組會先被那一道擋下
    try:
        rep = _j.loads(p.stdout)
    except ValueError:
        rep = {}
    check("S47 配套缺 test_quality.py + 有登記 → toolchain_incomplete 擋", rep.get("gate_code") == "toolchain_incomplete" and p.returncode == 1,
          p.stdout[-300:] + p.stderr[-300:])



def _sg_chain_status(rep):
    return [(e["seq"], e["type"], e["status"]) for e in rep["approvals"]["entries"]]


def t_secev_s48_chain_attacks():
    """S48:核可鏈上重放舊的一筆、刪掉中間一筆、調換兩筆順序、用已撤金鑰簽、從別的專案貼一筆、某一筆已過期 → 那一筆與受影響的後續筆
    不算數、各列 approval 代碼,它核可的東西照沒有核可判;完整有效的鏈是對照。"""
    import datetime as _dt
    import json as _j
    today = _dt.date(2026, 10, 20)
    def base():
        r = _sg_exc_repo(exp="2026-10-30", approved="2026-10-15")
        return r
    r = base()
    r.commit()
    rep = _sg_eval(r, today=today)
    check("S48 完整有效鏈 → 每筆 ok、例外有效", all(st == "ok" for _s, _t, st in _sg_chain_status(rep)) and not rep["blocked"],
          str(_sg_chain_status(rep)))
    r = base()
    r.chain_lines.append(r.chain_lines[-1])
    r.commit()
    rep = _sg_eval(r, today=today)
    check("S48 重放舊的一筆(原樣再貼一次)→ 那一筆 approval_chain_broken、原本那筆照算",
          _sg_chain_status(rep)[-1][2] == "approval:approval_chain_broken" and _sg_chain_status(rep)[-2][2] == "ok", str(_sg_chain_status(rep)))
    r = base()
    r.add_entry("gate_setting", "security_evidence.gate", {"value": "warn"}, approved_on="2026-10-15", expires_on="2026-11-10")
    del r.chain_lines[1]           # 刪掉中間一筆(human_review 還沒加;刪的是例外那筆)
    r.commit()
    rep = _sg_eval(r, today=today)
    sts = _sg_chain_status(rep)
    check("S48 刪掉中間一筆 → 斷點之後每一筆 approval_chain_broken、例外無效", sts[0][2] == "ok"
          and all(st == "approval:approval_chain_broken" for _s, _t, st in sts[1:]) and rep["blocked"], str(sts))
    r = base()
    r.add_entry("gate_setting", "security_evidence.gate", {"value": "warn"}, approved_on="2026-10-15", expires_on="2026-11-10")
    r.chain_lines[1], r.chain_lines[2] = r.chain_lines[2], r.chain_lines[1]
    r.commit()
    sts = _sg_chain_status(_sg_eval(r, today=today))
    check("S48 調換兩筆順序 → 從調換處起 approval_chain_broken", sts[1][2] == "approval:approval_chain_broken", str(sts))
    r = base()
    r.chain_lines.pop()
    keep_pid = r.project_id
    r.project_id = "e" * 40
    r.add_entry("exception", "C1#review", {"control_id": "C1"}, approved_on="2026-10-15", expires_on="2026-10-30")
    r.project_id = keep_pid
    r.commit()
    sts = _sg_chain_status(_sg_eval(r, today=today))
    check("S48 從別的專案貼一筆 → approval_project_mismatch", any(st == "approval:approval_project_mismatch" for _s, _t, st in sts), str(sts))
    r = _sg_exc_repo(exp="2026-10-18", approved="2026-10-01")
    r.commit()
    sts = _sg_chain_status(_sg_eval(r, today=today))
    check("S48 某一筆已過期 → approval_expired", any(st == "approval:approval_expired" for _s, _t, st in sts), str(sts))


def t_secev_s49_chain_prefix():
    """S49:主線 tip 的核可鏈不是推送版鏈的開頭一段 → 整道 approvals_diverged、提示先接上主線;接上主線之後(主線撤了某把金鑰),
    分支用那把金鑰簽的新核可不算數。"""
    import datetime as _dt
    today = _dt.date(2026, 10, 20)
    r = _SgRepo(keys=2)
    r.add_entry("gate_setting", "security_evidence.gate", {"value": "warn"}, approved_on="2026-10-15", expires_on="2026-11-10")
    r.commit()
    _sg_branch(r)
    del r.chain_lines[1]              # 刪 gate_setting(主線已有)
    r.commit("分支刪掉主線已有的一筆")
    rep = _sg_eval(r, pushed_branch="feat", today=today)
    check("S49 分支刪掉主線已有的一筆 → approvals_diverged 擋、提示接上主線", rep["gate_code"] == "approvals_diverged" and rep["blocked"]
          and "接上主線" in (rep["gate_detail"] or ""), str(rep["gate_code"]))
    # 主線撤掉 key1;分支接上主線後仍用 key1 簽例外
    r = _SgRepo(keys=2)
    r.commit()
    r.add_entry("approvers_revoke", r.keys[1]["principal"], {"principal": r.keys[1]["principal"]}, approved_on="2026-10-10",
                expires_on="2027-10-01", key=0)
    r.commit("主線撤 key1")
    _sg_branch(r)
    r.items = [r.behavior_item(), r.tq_item()]
    ex = {"decision_ref": "Systems/SgHome#d1", "reason": "x", "compensating": "y", "expires_on": "2026-10-30", "covers_kinds": ["review"]}
    r.ctl["exception"] = ex
    r.add_entry("exception", "C1#review", {"control_id": "C1", "control_revision": "r1", "inputs_sha256": _sg_inputs_sha(r.ctl),
                                           "exception": ex}, approved_on="2026-10-15", expires_on="2026-10-30", key=1)
    r.commit("分支用被撤的金鑰簽例外")
    rep = _sg_eval(r, pushed_branch="feat", today=today)
    check("S49 主線撤掉的金鑰,分支接上主線後簽的核可 → approval_signer_revoked、例外無效",
          rep["gate_code"] is None and any(st == "approval:approval_signer_revoked" for _s, _t, st in _sg_chain_status(rep))
          and (_sg_ctl(rep).get("exception") or {}).get("status") == "exception:exception_unapproved",
          str(_sg_chain_status(rep)) + str(rep["gate_code"]) + str(_sg_ctl(rep).get("exception")))


def t_secev_s50_first_key():
    """S50:用 code-loop security-approval-add 寫第一筆 approvers_init 而內容打錯一字、貼成私鑰、金鑰類型不收、自簽驗不過 → 拒寫並說原因;
    驗得過 → 寫入;之後分支改第一筆 → 跟主線分岔。"""
    import json as _j, tempfile
    r = _SgRepo(keys=1)
    r.chain_lines = []
    r.human_review = False            # 空鏈:不要讓 fixture 自動補人審核可
    r.commit()
    k = r.keys[0]
    def payload(keys, signer=None):
        body = {"seq": 1, "prev_sha256": "", "project_id": r.project_id, "type": "approvers_init", "target": "approvers",
                "content_sha256": _sg_sha(_sg_canon(keys)), "approved_on": "2026-10-20", "expires_on": "2027-10-01",
                "signer": signer or k["principal"], "keys": keys}
        d = Path(tempfile.mkdtemp(prefix="gctl-sgp-"))
        f = d / "p.json"
        f.write_bytes(_sg_canon(body))
        subprocess.run(["ssh-keygen", "-Y", "sign", "-n", "lumos-security", "-f", str(k["priv"]), str(f)], check=True, capture_output=True)
        return f
    class _P:
        def __init__(self, rc, out):
            self.returncode, self.stdout, self.stderr = rc, out, out
    def add(f):       # 寫入要互動終端加手打確認碼(人機區分):在偽終端跑、照抄確認碼
        return _P(*_sg_pty_run([sys.executable, GRAPHCTL, "code-loop", "security-approval-add", str(f), "--repo", str(r.root)],
                               lambda code: code))
    chain = r.root / ".lumos/security-approvals.jsonl"
    good = f"{k['principal']} {k['type']} {k['pub']}"
    priv = (Path(str(k["priv"]))).read_text().splitlines()[1]
    for label, keys in (("打錯一字", [good[:-3] + ("A" if good[-3] != "A" else "B") + good[-2:]]),
                        ("貼成私鑰", [f"{k['principal']} ssh-ed25519 {priv}"]),
                        ("類型不收", [f"{k['principal']} ssh-dss {k['pub']}"])):
        p = add(payload(keys))
        check(f"S50 init {label} → 拒寫並說原因", p.returncode != 0 and (not chain.exists() or not chain.read_text().strip())
              and "驗不過" in p.stderr, p.stdout + p.stderr)
    other = _SgRepo(keys=1).keys[0]
    p = add(payload([f"{other['principal']} {other['type']} {other['pub']}"], signer=other["principal"]))
    check("S50 自簽驗不過(簽的金鑰不在自己 keys 裡)→ 拒寫", p.returncode != 0 and (not chain.exists() or not chain.read_text().strip()),
          p.stdout + p.stderr)
    p = add(payload([good]))
    check("S50 正確的 init → 寫入、印出金鑰指紋", p.returncode == 0 and chain.exists() and len(chain.read_text().splitlines()) == 1
          and "SHA256:" in p.stdout, p.stdout + p.stderr)
    _sg_git(r.root, "add", "-A")
    _sg_git(r.root, "commit", "-qm", "釘金鑰")
    _sg_branch(r)
    other2 = _SgRepo(keys=1).keys[0]
    r.keys = [other2]
    r.chain_lines = []
    r.init_chain()
    r.commit("分支換掉第一筆")
    rep = _sg_eval(r, pushed_branch="feat")
    check("S50 分支改第一筆 → approvals_diverged", rep["gate_code"] == "approvals_diverged", str(rep["gate_code"]))


def t_secev_s51_warn_applicability():
    """S51:整道擋下時 gate_setting=warn 有沒有效照〈哪些整道擋下可以降級〉:讀取不完整、登記錯誤、起點沒有共同祖先、配套缺檔 → warn 生效;
    主線認不出、鏈分岔 → warn 無效並印原因。"""
    import datetime as _dt
    import json as _j
    today = _dt.date(2026, 10, 20)
    def warned(r):
        r.config = {"security_evidence": {"gate": "warn"}}
        r.add_entry("gate_setting", "security_evidence.gate", {"value": "warn"}, approved_on="2026-10-15", expires_on="2026-11-10")
        return r
    r = warned(_SgRepo())
    r.extra_md = {"Systems/Bad.md": "---\ntype: system\nstatus: doing\n---\n# B\n```lumos-security-v1\n{壞\n```\n"}
    r.commit()
    rep = _sg_eval(r, today=today)
    check("S51 registration_error + 有效 warn → 不擋(只提醒)", rep["gate_code"] == "registration_error" and not rep["blocked"]
          and rep["warned_only"], str(rep["gate_code"]) + str(rep["gate_setting"]))
    r = warned(_SgRepo())
    r.extra_md = {"Systems/Huge.md": "---\ntype: system\nstatus: doing\n---\n# H\n" + "字" * (1024 * 1024)}
    r.commit()
    rep = _sg_eval(r, today=today)
    check("S51 read_incomplete + 有效 warn → 不擋", rep["gate_code"] == "read_incomplete" and not rep["blocked"], str(rep["gate_code"]))
    # 起點沒有共同祖先:主線與分支是兩段不相干的歷史
    r = warned(_SgRepo())
    r.commit()
    _sg_git(r.root, "checkout", "-q", "--orphan", "feat")
    r.project_id = r.project_id
    r.commit("孤兒分支")
    rep = _sg_eval(r, pushed_branch="feat", today=today)
    check("S51 freeze_base_unavailable → 擋,(這條鏈不是主線鏈的延伸時照鏈分岔判)", rep["gate_code"] in ("freeze_base_unavailable", "approvals_diverged")
          and rep["blocked"] == (rep["gate_code"] == "approvals_diverged"), str(rep["gate_code"]) + str(rep["gate_setting"]))
    r = warned(_SgRepo())
    r.commit()
    _sg_git(r.root, "remote", "add", "origin", "file:///nonexistent")
    _sg_git(r.root, "branch", "-m", "main", "trunk")
    rep = _sg_eval(r, pushed_branch="trunk", today=today)
    check("S51 mainline_unknown + warn → warn 無效、照擋", rep["gate_code"] == "mainline_unknown" and rep["blocked"], str(rep["gate_code"]))
    r = warned(_SgRepo())
    r.commit()
    _sg_branch(r)
    del r.chain_lines[1]
    r.config = {"security_evidence": {"gate": "warn"}}
    r.commit("刪")
    rep = _sg_eval(r, pushed_branch="feat", today=today)
    check("S51 approvals_diverged + warn → warn 無效、照擋", rep["gate_code"] == "approvals_diverged" and rep["blocked"], str(rep["gate_code"]))
    mod = _load_lumos_inproc()
    real = mod._secev_tq
    mod._secev_tq = lambda: None
    try:
        r = warned(_SgRepo())
        r.commit()
        rep = _sg_eval(r, today=today)
    finally:
        mod._secev_tq = real
    check("S51 toolchain_incomplete + 有效 warn → 不擋", rep["gate_code"] == "toolchain_incomplete" and not rep["blocked"], str(rep["gate_code"]))


def t_secev_s52_mainline():
    """S52:有登記而主線認不出(有 remote 但沒有追蹤 ref)→ mainline_unknown、不退成空樹;沒有 remote 但有本機 main → 主線是本機 main;
    remote 叫 upstream → 照候選找得到;設了 security_evidence.mainline → 只用它。"""
    import tempfile
    r = _SgRepo()
    r.commit()
    _sg_branch(r)
    r.commit("feat")
    rep = _sg_eval(r, pushed_branch="feat")
    check("S52 沒有 remote、有本機 main → 主線是 main", rep["mainline"]["sha"] == _sg_git(r.root, "rev-parse", "main"), str(rep["mainline"]))
    bare = Path(tempfile.mkdtemp(prefix="gctl-sgbare-")) / "up.git"
    _sg_git(r.root.parent, "init", "-q", "--bare", str(bare))
    _sg_git(r.root, "remote", "add", "upstream", str(bare))
    _sg_git(r.root, "-c", "core.hooksPath=/dev/null", "push", "-q", "upstream", "main")
    _sg_git(r.root, "fetch", "-q", "upstream")
    rep = _sg_eval(r, pushed_branch="feat")
    check("S52 remote 叫 upstream → 主線找得到", rep["mainline"]["sha"] == _sg_git(r.root, "rev-parse", "refs/remotes/upstream/main")
          and rep["gate_code"] is None, str(rep["mainline"]) + str(rep["gate_code"]))
    for val, label in (("refs/remotes/upstream/main", "設了"), ("refs/remotes/nope/main", "設錯")):
        _sg_git(r.root, "checkout", "-q", "main")       # 主線設定只從主線 tip 版讀(被推的提交自己的不採用)
        r.config = {"security_evidence": {"mainline": val}}
        r.commit(f"主線{label}")
        _sg_git(r.root, "checkout", "-q", "feat")
        _sg_git(r.root, "merge", "-q", "--no-edit", "main")
        rep = _sg_eval(r, pushed_branch="feat")
        if label == "設了":
            check("S52 主線 tip 版設了 security_evidence.mainline → 只用它", "設定指定" in rep["mainline"]["how"], str(rep["mainline"]))
            # 但書「被推的提交自己設的不採用」:推送版改成一個不存在的 ref,主線 tip 版照舊是好的 → 照主線 tip 版的判
            # (改壞成讀推送版的設定會變成 mainline_unknown;代碼審 r2 規格對照席 Y4:原本兩版設定一模一樣分不出來)
            r.config = {"security_evidence": {"mainline": "refs/remotes/nope/main"}}
            r.commit("推送版自己改主線設定")
            rep = _sg_eval(r, pushed_branch="feat")
            check("S52 推送版自己設的主線不採用、照主線 tip 版", "upstream/main" in rep["mainline"]["how"] and rep["gate_code"] is None
                  and any("不採用" in w for w in rep["warnings"]), str(rep["mainline"]) + str(rep["gate_code"]))
            _sg_git(r.root, "reset", "-q", "--hard", "HEAD~1")
        else:
            check("S52 設的 ref 不存在 → mainline_unknown", rep["gate_code"] == "mainline_unknown", str(rep["gate_code"]))


def t_secev_s53_mainline_new_control():
    """S53:分支從主線分岔之後,主線新增一條 active 資安護欄而分支沒有它 → 推分支(或對它打 tag)被擋、提示先接上主線;接上主線之後放行。"""
    r = _SgRepo()
    r.commit()
    _sg_git(r.root, "branch", "feat")
    c = dict(r.ctl, id="CNEW", source={"kind": "requirement", "claim": "主線新加", "decision_ref": "Systems/SgHome#d1"})
    r.extra_ctls = [c]
    r.extra_fence_items = [dict(it, control_id="CNEW") for it in (r.behavior_item(), r.tq_item(), r.review_item())]
    r.human_review = False            # 主線的核可鏈不多一筆(否則先判成鏈分岔,測不到必驗集合)
    r.commit("主線加 CNEW")
    _sg_git(r.root, "checkout", "-q", "feat")
    (r.root / "f.txt").write_text("f\n")
    _sg_git(r.root, "add", "-A")
    _sg_git(r.root, "commit", "-qm", "分支")
    rep = _sg_eval(r, pushed_branch="feat")
    j = _sg_ctl(rep, "CNEW")
    check("S53 主線新增、分支沒有 → 擋、提示先接上主線", rep["blocked"] and "missing:control_removed_unapproved" in j.get("control_codes", [])
          and any("先接上主線" in n for n in j.get("notes", [])), str(j.get("control_codes")) + str(j.get("notes")))
    _sg_git(r.root, "tag", "release-1")
    rep_t = _sg_eval(r, sha="release-1")
    check("S53 對分支打的 tag 也擋(同一支判定)", rep_t["blocked"], str(rep_t["blocking"])[:300])
    _sg_git(r.root, "merge", "-q", "--no-edit", "main")
    r.human_review = True
    r.commit("接上主線後補 CNEW 的人審核可")
    rep = _sg_eval(r, pushed_branch="feat")
    check("S53 接上主線之後 → 放行", not rep["blocked"], str(rep["blocking"])[:400] + str(rep["gate_code"]))


def t_secev_s54_frozen_items():
    """S54:主線 tip 版的證據圍欄有某一項、推送版刪掉而沒有同 control、同 kind、同 targets 且 observed_at 更新的項取代 → 被刪的照算;
    有更新的取代 → 只判新的;換了 targets 再刪 → 被刪的照算。"""
    def mk():
        r = _SgRepo()
        r.capture(fault_cases=[("t::illegal", "error"), ("t::other", "passed")], tag="tqbad")
        r.items.append(r.tq_item(path="evidence/tqbad"))
        r.commit()                 # 主線:一壞一好
        _sg_branch(r)
        return r
    r = mk()
    r.items = [it for it in r.items if it.get("path") != "evidence/tqbad"]
    r.commit("刪壞的")
    rep = _sg_eval(r, pushed_branch="feat")
    check("S54 一壞一好、刪壞的 → 被刪的照算(種類仍 invalid、標主線版被刪的項)", _sg_kind(rep, "fault_sensitivity").get("verdict") == "invalid"
          and any(it.get("frozen_from_mainline") for it in _sg_kind(rep, "fault_sensitivity").get("items", [])), str(_sg_kind(rep, "fault_sensitivity"))[:500])
    r = mk()
    r.items = [it for it in r.items if it.get("path") != "evidence/tqbad"]
    r.items[1] = r.tq_item(observed_at="2026-10-02T00:00:00+00:00")
    r.commit("刪了又補一份更新的")
    rep = _sg_eval(r, pushed_branch="feat")
    check("S54 刪了又補一份同 targets、更新的 → 只判新的(放行)", _sg_kind(rep, "fault_sensitivity").get("verdict") == "qualified",
          str(_sg_codes(rep, "fault_sensitivity")))
    r = mk()
    r.items = [it for it in r.items if it.get("path") != "evidence/tqbad"]
    r.items[1] = r.tq_item(observed_at="2026-10-02T00:00:00+00:00", targets={"tests": ["t::illegal", "t::other"]})
    r.commit("換了 targets 再刪")
    rep = _sg_eval(r, pushed_branch="feat")
    check("S54 換了 targets 再刪 → 被刪的照算", any(it.get("frozen_from_mainline") for it in _sg_kind(rep, "fault_sensitivity").get("items", [])),
          str(_sg_kind(rep, "fault_sensitivity"))[:400])


def t_secev_s55_tool_list_frozen():
    """S55:工具清單跟主線 tip 版比調低 min_requests、換覆蓋證明、放寬允許目標、刪掉某工具類別的最後一個工具,而沒有有效的 tool_list_change
    → 照主線那一列判;有核可 → 放行對照;只新增工具不算變弱。"""
    import datetime as _dt
    today = _dt.date(2026, 10, 20)
    def mk(mut, approve=False):
        r = _SgRepo()
        r.tools.append(_SG_SEMGREP)
        r.tools.append(_SG_K6_TOOL)
        r.commit()
        _sg_branch(r)
        mut(r)
        if approve:
            t = [x for x in r.tools if x["name"] == approve][0]
            r.add_entry("tool_list_change", approve, t, approved_on="2026-10-15", expires_on="2026-11-10")
        r.commit("改清單")
        return _sg_eval(r, pushed_branch="feat", today=today)
    def setk6(r, **kw):
        r.tools[-1] = dict(r.tools[-1], **kw)
    for label, mut, want in (("調低 min_requests", lambda r: setk6(r, min_requests={"load/od04.js": 1}), "min_requests 調低"),
                             ("放寬允許目標", lambda r: setk6(r, allowed_targets=["loopback", "shop.example.com"]), "允許目標放寬"),
                             ("換覆蓋證明", lambda r: r.tools.__setitem__(2, dict(r.tools[2], coverage_proof="sarif_invocation")), "覆蓋證明換了"),
                             ("刪掉某類最後一個工具", lambda r: r.tools.pop(2), "刪掉某工具類別的最後一個工具")):
        rep = mk(mut)
        notes = rep["freeze"]["tool_list"]
        check(f"S55 {label} → 列出變弱、沒核可、照主線那一列判", any(want in n["weakened"] and not n["approved"] for n in notes), str(notes))
    rep = mk(lambda r: setk6(r, min_requests={"load/od04.js": 1}), approve="k6")
    check("S55 有 tool_list_change 核可 → 照推送版那一列(有核可)", any(n["approved"] for n in rep["freeze"]["tool_list"]), str(rep["freeze"]["tool_list"]))
    rep = mk(lambda r: r.tools.append(dict(_SG_SEMGREP, name="codeql", version="2.27.2")))
    check("S55 只新增工具 → 不算變弱", rep["freeze"]["tool_list"] == [], str(rep["freeze"]["tool_list"]))


def t_secev_s56_tree_snapshot():
    """S56:從提交樹產快照遇到 NFC 碰撞、符號連結、單檔超過 2 MiB 或檔數超過上限 → 照盤點的錯誤代碼判,跟從工作目錄讀的結果相同;
    Verification 節點超過 2 MiB → 只讓引用它的護欄判 invalid:evidence_node_too_large。"""
    import os as _o, unicodedata, json as _j
    mod = _load_lumos_inproc()
    for label, setup, kind in (
            ("符號連結", lambda r: _o.symlink("SgHome.md", r.root / r.vault / "Systems/Link.md"), "symlink_rejected"),
            ("單檔超過 2 MiB", lambda r: r.write(f"{r.vault}/Systems/Huge.md", "---\ntype: system\n---\n" + "x" * (2 * 1024 * 1024 + 10)),
             "file_too_large")):
        r = _SgRepo()
        r.commit()
        setup(r)
        _sg_git(r.root, "add", "-A")
        _sg_git(r.root, "commit", "-qm", label)
        snap = mod._secinv_snapshot_tree(r.root, _sg_git(r.root, "rev-parse", "HEAD"), r.vault)
        tree_rep = mod._secinv_build(r.root / r.vault, snap)
        disk_rep = mod._secinv_build(r.root / r.vault, mod.load_vault_safe(r.root / r.vault))
        tk = sorted({e["kind"] for e in tree_rep["errors"]})
        dk = sorted({e["kind"] for e in disk_rep["errors"]})
        check(f"S56 {label} → 提交樹判 {kind}、跟工作目錄讀的錯誤種類相同", kind in tk and tk == dk, f"樹 {tk} 工作目錄 {dk}")
    # NFC 碰撞:macOS 的檔案系統不分 NFC/NFD,工作目錄造不出兩篇;直接在提交樹放兩個路徑(只驗提交樹這條路徑)
    r = _SgRepo()
    r.commit()
    blob = subprocess.run(["git", "-C", str(r.root), "hash-object", "-w", "--stdin"], input=b"---\ntype: system\n---\n# a\n",
                          capture_output=True).stdout.decode().strip()
    for form in ("NFC", "NFD"):
        _sg_git(r.root, "-c", "core.precomposeUnicode=false", "update-index", "--add", "--cacheinfo",
                f"100644,{blob},{r.vault}/Systems/" + unicodedata.normalize(form, "é") + ".md")
    _sg_git(r.root, "commit", "-qm", "NFC 碰撞")
    snap = mod._secinv_snapshot_tree(r.root, _sg_git(r.root, "rev-parse", "HEAD"), r.vault)
    tree_rep = mod._secinv_build(r.root / r.vault, snap)
    check("S56 NFC 碰撞(提交樹)→ normalized_path_collision", any(e["kind"] == "normalized_path_collision" for e in tree_rep["errors"]),
          str(tree_rep["errors"])[:300])
    keep = mod._VAULT_SAFE_FILES_MAX
    mod._VAULT_SAFE_FILES_MAX = 2
    try:
        r = _SgRepo()
        r.commit()
        snap = mod._secinv_snapshot_tree(r.root, _sg_git(r.root, "rev-parse", "HEAD"), r.vault)
    finally:
        mod._VAULT_SAFE_FILES_MAX = keep
    check("S56 檔數超過上限(測試接縫調成 2 篇)→ too_many_files", any(e["kind"] == "too_many_files" for e in snap["errors"]), str(snap["errors"]))
    r = _SgRepo()
    r.ctl["evidence_refs"] = r.ctl["evidence_refs"] + [{"kind": "behavior", "node": "Verification/Big"}]
    r.extra_md = {"Verification/Big.md": "---\ntype: verification\nstatus: pass\nvalid_under: x\nrevalidate_when: y\n---\n# B\n" + "x" * (2 * 1024 * 1024 + 10)}
    r.commit()
    rep = _sg_eval(r)
    check("S56 Verification 超過 2 MiB → 只讓引用它的那個種類 evidence_node_too_large、不整道擋",
          "invalid:evidence_node_too_large" in _sg_codes(rep, "behavior") and rep["gate_code"] is None
          and _sg_kind(rep, "review").get("verdict") == "qualified", str(_sg_codes(rep, "behavior")) + str(rep["gate_code"]))


def t_secev_s57_control_layer():
    """S57:active 資安護欄 required_evidence 為空、threat_categories 為空、含表裡沒有的類別 id、或記了工具不認得的表版號 → 護欄層 unsound、
    例外蓋不掉;威脅類別表還沒核可時(測試接縫拿掉核可版號)最低種類與未知類別只印「表未核可、未比對」不擋,空陣列照擋。"""
    mod = _load_lumos_inproc()
    for approved in (True, False):
        keep = mod._SECTT_APPROVED
        if not approved:
            mod._SECTT_APPROVED = frozenset()
        try:
            for label, over, code in (("required_evidence 為空", {"required_evidence": [], "evidence_refs": []}, "required_evidence_empty"),
                                      ("threat_categories 為空", {"threat_categories": []}, "threat_categories_missing"),
                                      ("表裡沒有的類別", {"threat_categories": ["secrets-crypto"]}, "threat_category_unknown"),
                                      ("不認得的表版號", {"threat_table_version": 99}, "threat_table_version_unknown")):
                r = _SgRepo()
                r.ctl.update(over)
                ex = {"decision_ref": "Systems/SgHome#d1", "reason": "x", "compensating": "y", "expires_on": "2026-10-30",
                      "covers_kinds": ["behavior", "fault_sensitivity", "review"]}
                r.ctl["exception"] = ex
                r.add_entry("exception", "C1#behavior,fault_sensitivity,review",
                            {"control_id": "C1", "control_revision": "r1", "inputs_sha256": _sg_inputs_sha(r.ctl), "exception": ex},
                            approved_on="2026-10-15", expires_on="2026-10-30")
                r.commit()
                rep = _sg_eval(r)
                j = _sg_ctl(rep)
                needs_table = code == "threat_category_unknown"
                if approved or not needs_table:
                    check(f"S57 {'有' if approved else '沒有'}核可表:{label} → {code}、例外蓋不掉", code in j.get("control_codes", [])
                          and j.get("verdict") == "unsound" and rep["blocked"], str(j.get("control_codes")) + str(j.get("verdict")))
                else:
                    check(f"S57 沒有核可表:{label} → 只印未比對、不擋", code not in j.get("control_codes", [])
                          and any("未核可" in n for n in j.get("notes", [])), str(j.get("control_codes")) + str(j.get("notes")))
        finally:
            mod._SECTT_APPROVED = keep


def t_secev_s58_sarif_findings():
    """S58:SARIF 對宣告規則有 level=error/warning 或 kind=fail → failed:finding_unresolved;帶 suppressions(含 inSource)或
    baselineState 而核可鏈上沒有 suppression 核可 → 照判 failed;有核可 → 算已處置;level=note 或 kind=pass → 不算命中。"""
    import datetime as _dt
    for label, res, want in (("level error", [_sg_hit("r.sqli")], "failed"), ("level warning", [_sg_hit("r.sqli", level="warning")], "failed"),
                             ("kind fail(沒寫 level)", [{"ruleId": "r.sqli", "kind": "fail"}], "failed"),
                             ("inSource 抑制無核可", [_sg_hit("r.sqli", suppressions=[{"kind": "inSource"}])], "failed"),
                             ("baselineState unchanged", [_sg_hit("r.sqli", baselineState="unchanged")], "failed"),
                             ("level note", [_sg_hit("r.sqli", level="note")], "qualified"),
                             ("kind pass", [dict(_sg_hit("r.sqli"), level="none", kind="pass")], "qualified")):
        r, rep = _sg_with_kind("static_analysis", _sg_sarif_item(), tools=[_SG_SEMGREP], files=_sg_sarif_files(main=_sg_sarif(res)))
        check(f"S58 {label} → {want}", _sg_kind(rep, "static_analysis", "C2").get("verdict") == want, str(_sg_codes(rep, "static_analysis", "C2")))
    # 有核可的抑制
    r = _SgRepo()
    r.tools.append(_SG_SEMGREP)
    r.files.update(_sg_sarif_files(main=_sg_sarif([_sg_hit("r.sqli", suppressions=[{"kind": "inSource"}])])))
    c2 = dict(r.ctl, id="C2", source={"kind": "requirement", "claim": "C2", "decision_ref": "Systems/SgHome#d1"},
              required_evidence=["static_analysis"], evidence_refs=[{"kind": "static_analysis", "node": "Verification/SgEv"}])
    r.extra_ctls = [c2]
    r.extra_fence_items = [_sg_sarif_item()]
    loc = _sg_sha(_sg_canon({"uri": "src/app.py", "startLine": 1, "partialFingerprints": {}}))
    r.add_entry("suppression", f"r.sqli#{loc}", {"rule": "r.sqli", "location_sha256": loc, "reason": "誤報"}, approved_on="2026-10-15",
                expires_on="2026-12-01")
    r.commit()
    rep = _sg_eval(r)
    check("S58 有 suppression 核可蓋住的命中 → 算已處置(qualified)", _sg_kind(rep, "static_analysis", "C2").get("verdict") == "qualified",
          str(_sg_codes(rep, "static_analysis", "C2")))


def t_secev_s59_junit_rejections_unchanged():
    """S59:JUnit 超過 64 層、XML 語法錯、含 DTD、testcase 沒有 name、有重複身份、有 error 元素 → 閘門判對應 report_ 代碼或 suite_error;
    test-quality 的 junit() 對同一批輸入的拒收訊息跟改動前逐字相同(固定的 golden,同 S1)。"""
    _need_src("scripts/test_quality.py")
    g = _sg_golden()
    new = _load_lumos_inproc()._secev_tq()
    wants = {"syntax": "invalid:report_unparseable", "dtd": "invalid:report_unparseable", "noname": "invalid:report_malformed",
             "dup": "invalid:report_duplicate_identity", "error": "invalid:suite_error"}
    for name, xml in _SG_JUNIT_SAMPLES.items():
        check(f"S59 {name}:拒收訊息跟改動前(golden)逐字相同", _sg_junit_msg(new, xml) == g["s59"][name],
              f"golden {g['s59'][name]} 新 {_sg_junit_msg(new, xml)}")
        r = _SgRepo()
        r.files["reports/behavior.xml"] = xml
        r.commit()
        codes = _sg_codes(_sg_eval(r), "behavior")
        check(f"S59 {name} → 閘門判 {wants[name]}", wants[name] in codes, str(codes))
    deep = b"<testsuites>" + b"<testsuite>" * 70 + b"</testsuite>" * 70 + b"</testsuites>"
    r = _SgRepo()
    r.files["reports/behavior.xml"] = deep
    r.commit()
    check("S59 超過 64 層 → report_too_deep", "invalid:report_too_deep" in _sg_codes(_sg_eval(r), "behavior"))
    ok = _sg_junit([("t::a", "passed"), ("t::b", "failure")])
    check("S59 合格輸入的案例清單跟改動前(golden)逐字相同", new.junit(ok) == g["s59_ok"], str(new.junit(ok)))


def t_secev_s61_doctor_ci_template():
    """S61:有資安登記的消費專案,CI 檔裡沒有 code-loop check --security-only 或 tag 觸發 → doctor 印一段可貼的 CI 步驟範本、不擋;有了就不印。"""
    for label, yml, want in (("缺步驟", "on:\n  push:\n    branches: [main]\n    tags: ['*']\njobs:\n  a:\n    steps:\n      - run: echo\n", True),
                             ("缺 tag 觸發", "on:\n  push:\n    branches: [main]\njobs:\n  a:\n    steps:\n      - run: python3 scripts/lumos code-loop check --security-only --at-sha x\n", True),
                             ("兩者都有", "on:\n  push:\n    branches: [main]\n    tags: ['*']\njobs:\n  a:\n    steps:\n      - run: python3 scripts/lumos code-loop check --security-only --at-sha x\n", False)):
        r = _SgRepo()
        r.files[".github/workflows/ci.yml"] = yml.encode()
        r.commit()
        p = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(r.root / r.vault), "doctor"], capture_output=True, text=True, cwd=str(r.root))
        has = "security_tag:" in p.stdout and "登記了資安護欄" in p.stdout
        check(f"S61 {label} → {'印' if want else '不印'}範本", has == want, p.stdout[-1200:])
        check(f"S61 {label} → doctor 不因這段擋(只提醒,退出 0)", p.returncode == 0, str(p.returncode) + p.stderr[-300:])


def _sg_pushable():
    """可以真推送的合成消費 repo:先不裝掛鉤把工具與家推上本機裸 repo(當成遠端既有狀態),再提交完整的登記與證據;
    回 (repo, 推送函式)。推送函式用真的 scripts/hooks/pre-push(全套測試換成假的一行,其餘每道閘照真的跑)。"""
    import shutil
    r = _SgRepo()
    r.use_relative_dates()
    root = r.root
    src = Path(GRAPHCTL).resolve().parent
    (root / "scripts").mkdir(exist_ok=True)
    for f in ("lumos", "test_quality.py", "test_quality_scan.py", "test_quality_semgrep.py"):
        shutil.copy2(src / f, root / "scripts" / f)
    (root / "scripts/test_lumos.py").write_text("print('1 passed, 0 failed')\n")
    (root / "governance").mkdir(exist_ok=True)
    (root / "governance/anchor-baseline.json").write_text("{}\n")
    v = root / r.vault
    for d in ("Systems", "MOC", "Verification", "Projects"):
        (v / d).mkdir(parents=True, exist_ok=True)
    (v / "MOC/idx.md").write_text("---\ntype: moc\n---\n# idx\n")
    tools = ["scripts/lumos", "scripts/test_quality.py", "scripts/test_quality_scan.py", "scripts/test_quality_semgrep.py", "scripts/test_lumos.py"]
    (v / "Systems/Tooling.md").write_text("---\ntype: system\nstatus: doing\nresponsibility: 工具自裝檔,不管產品程式\nabout_code:\n"
                                          + "".join(f"  - {t}\n" for t in tools) + "---\n# Tooling\n管 " + "、".join(f"`{t}`" for t in tools) + "。\n")
    _sg_git(root, "add", "-A")
    _sg_git(root, "commit", "-qm", "tooling")
    bare = root.parent / "remote.git"
    _sg_git(root.parent, "init", "-q", "--bare", str(bare))
    _sg_git(root, "remote", "add", "origin", str(bare))
    _sg_git(root, "-c", "core.hooksPath=/dev/null", "push", "-q", "origin", "main")
    r.home_about = ["src/app.py", "tests/test_app.py"]
    r.config = {"note_reread": {"gate": "warn"}}
    hooks = root.parent / "hooks"
    hooks.mkdir(exist_ok=True)
    shutil.copy2(src / "hooks" / "pre-push", hooks / "pre-push")
    _os_mod.chmod(hooks / "pre-push", 0o755)

    def push():
        p = subprocess.run(["git", "-C", str(root), "-c", "core.hooksPath=" + str(hooks), "push", "origin", "HEAD:main"],
                           capture_output=True, text=True, env={**_os_mod.environ, **_SG_ENV}, timeout=600)
        return p.returncode, p.stdout + p.stderr
    return r, push


def _sg_stale_push(path, label):
    """真推送兩趟:完整有效的證據放行(對照)→ 改 path 後套用舊證據被擋、判 stale。"""
    _need_src("scripts/hooks/pre-push")
    r, push = _sg_pushable()
    r.commit("完整登記")
    rc, out = push()
    check("S18 對照:完整有效的證據 → 真推送放行", rc == 0 and "安全證據:必驗集合 1 條都 sound" in out, out[-1500:])
    saved = r.fence_items()
    r.fence_items = lambda: saved            # 證據圍欄留著舊 blob(不重收證據)
    r.files[path] = r.files[path] + b"# changed\n"
    r.commit(label)
    rc, out = push()
    check(f"S18 {label}後套用舊證據 → 真推送被擋、判 stale:binding_changed",
          rc != 0 and "stale:binding_changed" in out and "資安護欄的證據不合格" in out, out[-2500:])


def t_secev_s18_real_push_stale():
    """S18:需求修訂、實作或 environment_ref 指的環境描述檔改了之後套用舊證據 → 真實推送被擋下並判 stale(不只是報告列待重驗)。
    合成消費 repo 真推到本機裸 repo,拒收輸出保留在斷言訊息裡;完整有效的那次推送是對照。這支改實作,環境描述檔在下一支
    (原本同一支真推三趟,CI 三趟裡兩趟超過 180s 被砍)。"""
    _sg_stale_push("src/app.py", "改實作")


def t_secev_s18_real_push_stale_env():
    """S18:environment_ref 指的環境描述檔改了 → 同上。"""
    _sg_stale_push("Dockerfile", "改 Dockerfile")


def t_secev_s19_real_push_unverified():
    """S19:清單完整、引用都在但仍有未驗項或過期例外 → 真實推送被擋,盤點仍維持 not_assessed。"""
    _need_src("scripts/hooks/pre-push")
    import json as _j
    r, push = _sg_pushable()
    r.items = [r.behavior_item(), r.tq_item()]                 # review 沒有紀錄
    r.commit("缺審查紀錄")
    rc, out = push()
    check("S19 有未驗項(review 沒紀錄)→ 真推送被擋", rc != 0 and "C1 [review] missing:review_record_missing" in out, out[-2500:])
    import datetime as _dt
    t = _dt.datetime.now(_dt.timezone.utc).date()
    ap, exp = (t - _dt.timedelta(days=10)).isoformat(), (t - _dt.timedelta(days=5)).isoformat()
    ex = {"decision_ref": "Systems/SgHome#d1", "reason": "x", "compensating": "y", "expires_on": exp, "covers_kinds": ["review"]}
    r.ctl["exception"] = ex
    r.add_entry("exception", "C1#review", {"control_id": "C1", "control_revision": "r1", "inputs_sha256": _sg_inputs_sha(r.ctl),
                                           "exception": ex}, approved_on=ap, expires_on=exp)
    r.commit("例外已過期")
    rc, out = push()
    check("S19 例外過期 → 真推送照擋", rc != 0 and "C1 [review] missing:review_record_missing" in out, out[-2500:])
    p = subprocess.run([sys.executable, GRAPHCTL, "security", "evidence", "--json", "--repo", str(r.root)], capture_output=True, text=True)
    d = _j.loads(p.stdout)
    check("S19 盤點仍 not_assessed、例外判 exception_expired", d["security_verdict"] == "not_assessed"
          and d["inventory_report"]["security_verdict"] == "not_assessed"
          and (_sg_ctl(d).get("exception") or {}).get("status") == "exception:exception_expired", str(_sg_ctl(d).get("exception")))


def t_secev_s60_timeout_blocks():
    """S60:整道判定超過時間預算 → 擋下 evaluation_timeout、--security-only 回 1,不 fail-open(測試接縫把預算調成極小)。"""
    import contextlib as _cl, io as _io
    mod = _load_lumos_inproc()
    r = _SgRepo()
    r.commit()
    keep = mod._SECEV_BUDGET_SEC
    mod._SECEV_BUDGET_SEC = 0.000001
    try:
        err = _io.StringIO()
        with _cl.redirect_stderr(err), _cl.redirect_stdout(_io.StringIO()):
            rc = mod.cmd_codeloop_security_only(str(r.root))
        rep = mod._codeloop_guard_verdict.last_security
    finally:
        mod._SECEV_BUDGET_SEC = keep
    check("S60 超過時間預算 → evaluation_timeout、擋下、回 1", rep["gate_code"] == "evaluation_timeout" and rep["blocked"] and rc == 1,
          str(rep["gate_code"]) + str(rc) + err.getvalue()[-300:])
    check("S60 訊息指出判到哪一步", "判到「" in (rep["gate_detail"] or ""), str(rep["gate_detail"]))
