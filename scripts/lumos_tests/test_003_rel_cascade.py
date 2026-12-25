# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_003_rel_cascade:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ══ M1/P2 決策穩定 ID(關係層主網 M1 第一刀) ══

def t_decision_id_assignment():
    v = mkvault()
    p = write(v, "Systems/S.md", "type: system\nstatus: done")  # 無 decisions
    r = run(v, "decision-add", "S", "第一條決策", "--decided", "2026-07-15")
    check("M1 add 無 decisions → rc=0", r.returncode == 0, r.stderr)
    check("M1 首條指派 id: d1", "id: d1" in read(p), read(p))
    check("M1 輸出帶 id", "編號 d1" in r.stdout, r.stdout)
    r = run(v, "decision-add", "S", "第二條決策", "--decided", "2026-07-15")
    check("M1 第二條接續 d2(單調計數)", "id: d2" in read(p) and r.returncode == 0, read(p))


def t_decision_supersede_gid_and_id_verify():
    v = mkvault()
    p = write(v, "Systems/S.md", "type: system\nstatus: done")
    run(v, "decision-add", "S", "甲方案", "--decided", "2026-07-15", expect_rc=0)
    run(v, "decision-add", "S", "乙方案", "--decided", "2026-07-15", expect_rc=0)
    r = run(v, "decision-supersede", "S", "甲方案", "--by", "改用乙")
    check("M1 supersede rc=0", r.returncode == 0, r.stderr)
    check("M1 supersede 輸出帶全域 id [<rel>#d1]", "[Systems/S.md#d1]" in r.stdout, r.stdout)
    txt = read(p)
    check("M1 d1 翻案且保留原 id(不刪不換號)",
          "id: d1" in txt and txt.count("valid: false") == 1 and "superseded_by: 改用乙" in txt, txt)
    check("M1 d2 未被動", "id: d2" in txt and "乙方案" in txt, txt)


def t_decision_supersede_multimatch_rc2():
    v = mkvault()
    p = write(v, "Systems/S.md", "type: system\nstatus: done")
    run(v, "decision-add", "S", "快取策略用 LRU", "--decided", "2026-07-15", expect_rc=0)
    run(v, "decision-add", "S", "快取策略改 TTL", "--decided", "2026-07-15", expect_rc=0)
    before = read(p)
    r = run(v, "decision-supersede", "S", "快取策略", "--by", "X")
    check("M1 多重命中 → rc=2 拒 first-match", r.returncode == 2, f"rc={r.returncode}")
    check("M1 rc=2 列候選+提示 #dN", "命中 2 條" in r.stderr and "#dN" in r.stderr, r.stderr)
    check("M1 多重命中未動檔", read(p) == before, "檔案被改了")


def t_decision_supersede_dN_addressing():
    v = mkvault()
    p = write(v, "Systems/S.md", "type: system\nstatus: done")
    run(v, "decision-add", "S", "快取策略用 LRU", "--decided", "2026-07-15", expect_rc=0)
    run(v, "decision-add", "S", "快取策略改 TTL", "--decided", "2026-07-15", expect_rc=0)
    r = run(v, "decision-supersede", "S", "#d2", "--by", "改 ARC")
    check("M1 #d2 精確定址 rc=0", r.returncode == 0, r.stderr)
    txt = read(p)
    check("M1 #d2 翻的是第二條(TTL),第一條未動",
          "[Systems/S.md#d2]" in r.stdout and txt.count("valid: false") == 1
          and "superseded_by: 改 ARC" in txt, txt + r.stdout)
    # 未 reindex 節點(決策無 id)以 #dN 查無 → rc=2 提示 reindex
    write(v, "Systems/Old.md", "type: system\nstatus: done\ndecisions:\n"
          "  - content: 舊決策無id\n    decided: 2026-01-01\n    valid: true")
    r = run(v, "decision-supersede", "Old", "#d1", "--by", "Y")
    check("M1 無 id 節點 #dN 查無 → rc=2 提示 reindex",
          r.returncode == 2 and "decision-reindex" in r.stderr, r.stderr)


def t_decision_reindex():
    v = mkvault()
    # 混合狀態:第一條已有 id: d3(手寫/歷史),第二三條無 id → 必須從 d4 接續、絕不撞 d3/不重排
    p = write(v, "Systems/Mix.md",
              "type: system\nstatus: done\n"
              "decisions:\n"
              "  - content: 甲(已有id)\n    id: d3\n    decided: 2026-01-01\n    valid: true\n"
              "  - content: 乙(無id)\n    decided: 2026-01-02\n    valid: true\n"
              "  - content: 丙(無id)\n    decided: 2026-01-03\n    valid: true")
    r = run(v, "decision-reindex", "Mix")
    check("reindex rc=0", r.returncode == 0, r.stderr)
    txt = read(p)
    check("reindex 混合狀態從 max+1 接續(乙=d4 丙=d5,甲 d3 未動)",
          "id: d3" in txt and "id: d4" in txt and "id: d5" in txt, txt)
    check("reindex 依文件順序(乙先於丙)",
          txt.index("id: d4") < txt.index("id: d5") and txt.index("乙") < txt.index("id: d4"), txt)
    before = read(p)
    r = run(v, "decision-reindex", "Mix")
    check("reindex 冪等(二跑無變動)", r.returncode == 0 and read(p) == before and "冪等" in r.stdout, r.stdout)
    # 回填後 #dN 定址立即可用
    r = run(v, "decision-supersede", "Mix", "#d4", "--by", "改丁")
    check("reindex 後 #d4 可定址翻案", r.returncode == 0 and "[Systems/Mix.md#d4]" in r.stdout, r.stdout)
    # 無 decisions 節點 → rc=2 明確拒絕
    write(v, "Systems/None.md", "type: system\nstatus: done")
    r = run(v, "decision-reindex", "None")
    check("reindex 無 decisions → rc=2", r.returncode == 2, r.stderr)


# ══ M3/S5b rel-cascade ledger ══

def _lm():
    from importlib.machinery import SourceFileLoader
    return SourceFileLoader("lumos_m3", GRAPHCTL).load_module()


def t_rel_cascade_create_and_fold():
    v = mkvault()
    write(v, "Projects/決策源.md", "type: project\nstatus: done")
    write(v, "Systems/鄰居甲.md", "type: system\nstatus: done\nverified_by:\n  - \"[[Projects/決策源]]\"")
    lm = _lm(); env = lm.Env(v)
    gid = "Projects/決策源.md#d1"
    cid = lm.rel_cascade_create(env, gid, "Projects/決策源.md")
    check("M3 中文 root 生成 cascade-id 合 pattern(D5 生成側)",
          bool(__import__("re").fullmatch(r"c-\d{14}-[0-9a-f]{8}", cid)), cid)
    p = v / "governance" / "rel-cascade" / (cid + ".jsonl")
    check("M3 O_EXCL 建檔+首行 header(root 全域格式存檔內)",
          p.exists() and '"event": "header"' in p.read_text().splitlines()[0]
          and gid in p.read_text().splitlines()[0], p.read_text())
    # confirm → prune 同粒度鍵:折疊取物理序最後一筆
    run(v, "rel-cascade", "confirm", "鄰居甲", "--cascade-id", cid, "--from", gid,
        "--edge", "verified_by", "--by", "ai", expect_rc=0)
    run(v, "rel-cascade", "prune", "鄰居甲", "--cascade-id", cid, "--from", gid,
        "--edge", "verified_by", "--by", "human", expect_rc=0)
    _, trans = lm._ledger_read(p)
    st = lm._ledger_fold(trans)
    k = ("Systems/鄰居甲.md", "verified_by", gid)
    check("M3 折疊=最後一筆(confirm 後 prune → pruned)",
          st.get(k, {}).get("state") == "pruned" and len(trans) == 2, str(st))
    # torn 尾行:手動 append 半行 → 重放跳過不炸
    with open(p, "a", encoding="utf-8") as f:
        f.write('{"event":"transition","ts":"2026-')
    _, trans2 = lm._ledger_read(p)
    check("M3 torn 尾行跳過不炸(未提交=丟棄)", len(trans2) == 2, str(len(trans2)))
    # 4KB 寫前拒
    try:
        lm._ledger_append(p, {"event": "transition", "pad": "x" * 5000})
        check("M3 4KB 寫前拒", False, "未拒")
    except ValueError as e:
        check("M3 4KB 寫前拒(不截斷)", "4KB" in str(e), str(e))


def t_rel_cascade_prewrite_validation():
    v = mkvault()
    write(v, "Projects/D.md", "type: project\nstatus: done")
    write(v, "Systems/A.md", "type: system\nstatus: done\nverified_by:\n  - \"[[Projects/D]]\"")
    lm = _lm(); env = lm.Env(v)
    gid = "Projects/D.md#d1"
    cid = lm.rel_cascade_create(env, gid, "Projects/D.md")
    # ①檔不存在
    r = run(v, "rel-cascade", "confirm", "A", "--cascade-id", "c-19990101000000-deadbeef",
            "--from", gid, "--edge", "verified_by", "--by", "ai")
    check("M3 檔不存在 rc=2(confirm 永不建檔)", r.returncode == 2 and "不會自己建" in r.stderr, r.stderr)
    # ②裸 dN
    r = run(v, "rel-cascade", "confirm", "A", "--cascade-id", cid, "--from", "d1",
            "--edge", "verified_by", "--by", "ai")
    check("M3 裸 dN 拒收 rc=2", r.returncode == 2 and "裸" in r.stderr, r.stderr)
    # ③--from 不屬本 cascade
    r = run(v, "rel-cascade", "confirm", "A", "--cascade-id", cid, "--from", "Projects/D.md#d9",
            "--edge", "verified_by", "--by", "ai")
    check("M3 --from≠header root rc=2", r.returncode == 2 and "不屬本 cascade" in r.stderr, r.stderr)
    # ④path 安全
    r = run(v, "rel-cascade", "confirm", "A", "--cascade-id", "../evil",
            "--from", gid, "--edge", "verified_by", "--by", "ai")
    check("M3 path 擋 ../ rc=2", r.returncode == 2, r.stderr)
    # ⑤torn header → 寫指令 rc=2(與 resume rc=1 按指令類別分流)
    tp = v / "governance" / "rel-cascade" / "c-20260101000000-aaaaaaaa.jsonl"
    tp.write_text('{"event":"header","ts":"2026-', encoding="utf-8")
    r = run(v, "rel-cascade", "confirm", "A", "--cascade-id", "c-20260101000000-aaaaaaaa",
            "--from", gid, "--edge", "verified_by", "--by", "ai")
    check("M3 torn header 寫前拒 rc=2", r.returncode == 2 and "開頭壞了" in r.stderr, r.stderr)
    r = run(v, "rel-cascade", "resume", "c-20260101000000-aaaaaaaa")
    check("M3 torn header resume rc=1(救不回信號)", r.returncode == 1 and "不可恢復" in r.stderr, r.stderr)


def t_rel_cascade_resume_chain():
    v = mkvault()
    # 圖:A --verified_by--> D;B --plan_refs--> D;C --verified_by--> A(hop-2)
    write(v, "Projects/D.md", "type: project\nstatus: done")
    write(v, "Systems/A.md", "type: system\nstatus: done\nverified_by:\n  - \"[[Projects/D]]\"")
    write(v, "Verification/B.md", "type: verification\nstatus: pass\ndate: 2026-01-01\nplan_refs:\n  - \"[[Projects/D]]\"")
    write(v, "Systems/C.md", "type: system\nstatus: done\nverified_by:\n  - \"[[Systems/A]]\"")
    lm = _lm(); env = lm.Env(v)
    gid = "Projects/D.md#d1"
    cid = lm.rel_cascade_create(env, gid, "Projects/D.md")
    r = run(v, "rel-cascade", "resume", cid)
    check("M3 resume 首行 CASCADE 行(含 root,跨 session 免讀檔)",
          r.stdout.splitlines()[0] == f"CASCADE {cid} ROOT {gid}", r.stdout)
    check("M3 初始 pending=hop-1(A,B),hop-2 C 未展",
          "NEIGHBOR Systems/A.md EDGE verified_by" in r.stdout
          and "NEIGHBOR Verification/B.md EDGE plan_refs" in r.stdout
          and "Systems/C.md" not in r.stdout, r.stdout)
    # confirm A → 展下一跳:C 出現、A 不再 pending
    run(v, "rel-cascade", "confirm", "A", "--cascade-id", cid, "--from", gid,
        "--edge", "verified_by", "--by", "ai", expect_rc=0)
    r = run(v, "rel-cascade", "resume", cid)
    check("M3 confirm A 後重展:C 進待判、A 出清單",
          "NEIGHBOR Systems/C.md EDGE verified_by" in r.stdout
          and "NEIGHBOR Systems/A.md" not in r.stdout, r.stdout)
    # prune A(最終態變 pruned)→ C 不再展(只展最終態 confirmed)
    run(v, "rel-cascade", "prune", "A", "--cascade-id", cid, "--from", gid,
        "--edge", "verified_by", "--by", "human", expect_rc=0)
    r = run(v, "rel-cascade", "resume", cid)
    check("M3 最終態 pruned → 不重展下游(歷史 confirmed 不算)",
          "Systems/C.md" not in r.stdout, r.stdout)
    # 誤 prune 翻案:重 confirm → resume 補跑下游(E2E 第二鏈)
    run(v, "rel-cascade", "confirm", "A", "--cascade-id", cid, "--from", gid,
        "--edge", "verified_by", "--by", "human", expect_rc=0)
    r = run(v, "rel-cascade", "resume", cid)
    check("M3 誤 prune 翻案(重 confirm)→ 下游 C 補跑進待判",
          "NEIGHBOR Systems/C.md EDGE verified_by" in r.stdout, r.stdout)
    # list 活動齡
    r = run(v, "rel-cascade", "list")
    check("M3 list 列出 cascade+折疊統計", cid in r.stdout and "confirmed=1" in r.stdout, r.stdout)
    r = run(v, "rel-cascade", "list", "--stale", "1")
    check("M3 list --stale 1:剛動過的不列(活動齡)", cid not in r.stdout, r.stdout)


def t_check_e2_ledger_suppress():
    v = mkvault()
    write(v, "Projects/D.md",
          "type: project\nstatus: done\n"
          "decisions:\n"
          "  - content: 被翻的\n    id: d1\n    decided: 2026-05-01\n    valid: false\n"
          "    superseded_by: 新\n    ended: 2026-06-10", body="# D\n")
    write(v, "Systems/A.md",
          "type: system\nstatus: done\nupdated: 2026-06-01\nverified_by:\n  - \"[[Projects/D]]\"", body="# A\n")
    r = run(v, "doctor")
    check("M3 抑制前:E2 標 A(落後邊)", "有 1 處可能建在被推翻的決策上" in r.stdout, r.stdout)
    # 主網判過:cascade + prune A(terminal ts=今>=ended)→ 補網不重報
    lm = _lm(); env = lm.Env(v)
    gid = "Projects/D.md#d1"
    cid = lm.rel_cascade_create(env, gid, "Projects/D.md")
    run(v, "rel-cascade", "prune", "A", "--cascade-id", cid, "--from", gid,
        "--edge", "verified_by", "--by", "human", expect_rc=0)
    r = run(v, "doctor")
    check("M3 抑制後:主/補網不重報(pruned terminal ts>=ended → E2 跳過)",
          "沒有筆記建在被推翻的決策上" in r.stdout, r.stdout)


# ══ M4/S1-S4 觸發+typed hop-1+連鎖 ══

def t_supersede_triggers_cascade():
    v = mkvault()
    p = write(v, "Projects/D.md", "type: project\nstatus: done")
    run(v, "decision-add", "D", "舊路線", "--decided", "2026-07-01", expect_rc=0)  # id=d1
    write(v, "Systems/A.md",
          "type: system\nstatus: done\nupdated: 2026-07-02\n"
          "summary: |-\n  KEY:★INVARIANT★ 假合約 [test:t_x]\n"
          "verified_by:\n  - \"[[Projects/D]]\"")
    r = run(v, "decision-supersede", "D", "舊路線", "--by", "新路線")
    check("M4 觸發:supersede rc=0", r.returncode == 0, r.stderr)
    check("M4 stdout 首行=既有成功行逐字保留(不破壞腳本假設)",
          r.stdout.splitlines()[0].startswith("✓ supersede "), r.stdout)
    gid = "Projects/D.md#d1"
    slines = r.stderr.splitlines()
    cas = [l for l in slines if l.startswith("CASCADE ")]
    check("M4 stderr CASCADE 行(dispatcher 印,含 mint id+root)",
          len(cas) == 1 and cas[0].endswith(f"ROOT {gid}")
          and __import__("re").search(r"CASCADE c-\d{14}-[0-9a-f]{8}", cas[0]), r.stderr)
    check("M4 stderr NEIGHBOR 行當場點名 A(含 INVARIANT_COUNT)",
          any(l == "NEIGHBOR Systems/A.md EDGE verified_by INVARIANT_COUNT 1" for l in slines), r.stderr)
    cid = cas[0].split()[1]
    lp = v / "governance" / "rel-cascade" / (cid + ".jsonl")
    check("M4 觸發端建檔+header(root 全域格式)", lp.exists() and gid in lp.read_text(), str(lp))
    # E2E ①收尾:主網判過(prune)→補網 E2 不重報(觸發真建的帳,非手造)
    run(v, "rel-cascade", "prune", "A", "--cascade-id", cid, "--from", gid,
        "--edge", "verified_by", "--by", "ai", expect_rc=0)
    r = run(v, "doctor")
    check("M4 E2E:觸發建帳→prune→補網 E2 不重報",
          "沒有筆記建在被推翻的決策上" in r.stdout, r.stdout)


def t_supersede_trigger_skip_and_failopen():
    v = mkvault()
    # 未 reindex 節點(決策無 id)→ CASCADE-SKIP、不建檔、rc=0
    write(v, "Projects/Old.md",
          "type: project\nstatus: done\ndecisions:\n"
          "  - content: 無id舊決策\n    decided: 2026-01-01\n    valid: true")
    r = run(v, "decision-supersede", "Old", "無id舊決策", "--by", "X")
    check("M4 無 id → CASCADE-SKIP+rc=0", r.returncode == 0 and "CASCADE-SKIP" in r.stderr, r.stderr)
    check("M4 SKIP 不建檔", not (v / "governance" / "rel-cascade").exists(), "")
    # fail-open:governance 落點被檔案佔住 → 建檔炸 → CASCADE-ERROR、supersede 仍 rc=0
    write(v, "Projects/D.md", "type: project\nstatus: done")
    run(v, "decision-add", "D", "要翻的", "--decided", "2026-07-01", expect_rc=0)
    (v / "governance").write_text("occupied", encoding="utf-8")
    r = run(v, "decision-supersede", "D", "要翻的", "--by", "Y")
    check("M4 建檔失敗 fail-open:CASCADE-ERROR+supersede 仍 rc=0(決策已 atomic 寫入不回滾)",
          r.returncode == 0 and "CASCADE-ERROR" in r.stderr, f"rc={r.returncode} {r.stderr}")
    check("M4 fail-open 決策確實已翻", "valid: false" in read(v / "Projects/D.md"), "")


def t_impact_node_mode():
    v = mkvault()
    write(v, "Projects/D.md", "type: project\nstatus: done")
    write(v, "Systems/A.md", "type: system\nstatus: done\nverified_by:\n  - \"[[Projects/D]]\"")
    write(v, "Systems/B.md", "type: system\nstatus: done\nrelated:\n  - \"[[Projects/D]]\"")  # related 恆不展
    r = run(v, "impact", "--node", "D", "--repo", str(v))
    check("M4 impact --node 列 typed hop-1(A in, related B 不展)",
          r.returncode == 0 and "NEIGHBOR Systems/A.md EDGE verified_by" in r.stdout
          and "Systems/B.md" not in r.stdout, r.stdout)
    r = run(v, "impact", "--node", "D", "--json", "--repo", str(v))
    import json as _json
    d = _json.loads(r.stdout)
    check("M4 impact --node --json 機器可讀",
          d["node"] == "Projects/D.md" and d["neighbors"][0]["edge"] == "verified_by", r.stdout)
    r = run(v, "impact", "--node", "D", "--depth", "2", "--repo", str(v))
    check("M4 --node×--depth 互斥 rc=2", r.returncode == 2, r.stderr)
    r = run(v, "impact", "--node", "D", "--file", "x.py", "--repo", str(v))
    check("M4 --node×--file 互斥 rc=2", r.returncode == 2, r.stderr)


def t_check3_skips_stale_verification():
    """E1↔Check3 矛盾修(LandmarkMember 實驗場實錘):stale/fail 驗證內文連 Systems 不再構成
    雙向義務——照 E1 拔死背書後 Check 3 不得反過來報漏寫。pass 驗證仍照常強索(反例)。"""
    v = mkvault()
    write(v, "Systems/S.md", "type: system\nstatus: done")           # 無 verified_by
    write(v, "Verification/VStale.md", "type: verification\nstatus: stale\ndate: 2026-01-01",
          body="# VStale\n驗 [[Systems/S]]\n")                        # stale 連 S → 不索回掛
    write(v, "Verification/VPass.md", "type: verification\nstatus: pass\ndate: 2026-01-02",
          body="# VPass\n驗 [[Systems/S]]\n")                         # pass 連 S → 照常索
    r = run(v, "doctor")
    check("Check3 跳過 stale 驗證(拔死背書後不反咬漏寫)",
          "VStale" not in r.stdout.split("[3/4]")[1].split("[4/4]")[0], r.stdout)
    check("Check3 對 pass 驗證仍強索回掛(不過度豁免)",
          "S.md 漏: VPass" in r.stdout, r.stdout)


def t_decision_reindex_all():
    v = mkvault()
    write(v, "Systems/A.md", "type: system\nstatus: done\ndecisions:\n"
          "  - content: 甲\n    decided: 2026-01-01\n    valid: true")
    write(v, "Systems/B.md", "type: system\nstatus: done\ndecisions:\n"
          "  - content: 乙\n    decided: 2026-01-01\n    valid: true\n"
          "  - content: 丙\n    decided: 2026-01-02\n    valid: true")
    write(v, "Systems/NoDec.md", "type: system\nstatus: done")   # 無 decisions → 不碰
    r = run(v, "decision-reindex", "--all")
    check("reindex --all rc=0", r.returncode == 0, r.stderr)
    check("reindex --all 涵蓋 A(d1)+B(d1,d2),NoDec 不碰",
          "id: d1" in read(v / "Systems/A.md")
          and read(v / "Systems/B.md").count("id: d") == 2
          and "id:" not in read(v / "Systems/NoDec.md"), "")
    before = read(v / "Systems/B.md")
    r = run(v, "decision-reindex", "--all")
    check("reindex --all 冪等(二跑無變動)", read(v / "Systems/B.md") == before, "")
    r = run(v, "decision-reindex")   # 無 node 無 --all
    check("reindex 無參數 → rc=2", r.returncode == 2, r.stderr)


def t_t1_confirm_writes_decision_ref():
    """decision_refs 自動養成 T1:confirm 回寫 + 不對稱信任雙欄(by ai→_ai/human→正欄)。"""
    v = mkvault()
    write(v, "Projects/D.md", "type: project\nstatus: done")
    run(v, "decision-add", "D", "決策甲", "--decided", "2026-07-01", expect_rc=0)  # d1
    write(v, "Systems/A.md", "type: system\nstatus: done\nverified_by:\n  - \"[[Projects/D]]\"")
    write(v, "Verification/B.md", "type: verification\nstatus: pass\ndate: 2026-01-01\nplan_refs:\n  - \"[[Projects/D]]\"")
    lm = _lm(); env = lm.Env(v)
    gid = "Projects/D.md#d1"
    cid = lm.rel_cascade_create(env, gid, "Projects/D.md")
    # by ai → decision_refs_ai(抑制碰不到)
    run(v, "rel-cascade", "confirm", "A", "--cascade-id", cid, "--from", gid,
        "--edge", "verified_by", "--by", "ai", expect_rc=0)
    ta = read(v / "Systems/A.md")
    check("T1 by ai 回寫 decision_refs_ai(含引號、精確 #d1)",
          "decision_refs_ai:" in ta and '"Projects/D.md#d1"' in ta and "decision_refs:" not in ta.replace("decision_refs_ai", ""), ta)
    # by human → decision_refs(可抑制)
    run(v, "rel-cascade", "confirm", "B", "--cascade-id", cid, "--from", gid,
        "--edge", "plan_refs", "--by", "human", expect_rc=0)
    tb = read(v / "Verification/B.md")
    check("T1 by human 回寫 decision_refs(正欄)",
          "decision_refs:" in tb and '"Projects/D.md#d1"' in tb, tb)
    # prune 不回寫
    write(v, "Systems/C.md", "type: system\nstatus: done\nverified_by:\n  - \"[[Projects/D]]\"")
    run(v, "rel-cascade", "prune", "C", "--cascade-id", cid, "--from", gid,
        "--edge", "verified_by", "--by", "ai", expect_rc=0)
    check("T1 prune 不回寫(判無關=不記依賴)", "decision_refs" not in read(v / "Systems/C.md"), "")
    # 精確 dedup:同節點不同決策不誤合(link_target 會 strip #dN 的 bug 防護)
    run(v, "decision-add", "D", "決策乙", "--decided", "2026-07-02", expect_rc=0)  # d2
    env2 = lm.Env(v); gid2 = "Projects/D.md#d2"
    cid2 = lm.rel_cascade_create(env2, gid2, "Projects/D.md")
    run(v, "rel-cascade", "confirm", "A", "--cascade-id", cid2, "--from", gid2,
        "--edge", "verified_by", "--by", "ai", expect_rc=0)
    ta2 = read(v / "Systems/A.md")
    check("T1 精確 dedup:A.decision_refs_ai 同時有 #d1 和 #d2(不誤合)",
          '"Projects/D.md#d1"' in ta2 and '"Projects/D.md#d2"' in ta2, ta2)
    # 冪等:重 confirm 同一條不重複
    run(v, "rel-cascade", "confirm", "A", "--cascade-id", cid2, "--from", gid2,
        "--edge", "verified_by", "--by", "ai", expect_rc=0)
    check("T1 回寫冪等(重 confirm 不重複)", read(v / "Systems/A.md").count('"Projects/D.md#d2"') == 1, "")


def t_e3_reads_ai_field_e2_does_not():
    """不對稱信任接線:E3 firing 讀聯集(ai 也觸發)、E2 抑制只讀 decision_refs(ai 碰不到)。"""
    v = mkvault()
    write(v, "Projects/D.md",
          "type: project\nstatus: done\n"
          "decisions:\n"
          "  - content: 被翻\n    id: d1\n    decided: 2026-05-01\n    valid: false\n"
          "    superseded_by: 新\n    ended: 2026-06-10\n"
          "  - content: 別條\n    id: d2\n    decided: 2026-05-01\n    valid: true", body="# D\n")
    # E3:ai 欄指向翻案 d1 → firing 生效(放寬)
    write(v, "Verification/Vai.md",
          "type: verification\nstatus: pass\ndate: 2026-05-02\ndecision_refs_ai:\n  - \"Projects/D.md#d1\"", body="# Vai\n")
    r = run(v, "doctor")
    check("E3 firing 讀 decision_refs_ai(ai 填的也提醒)",
          "有 1 份驗證紀錄引用的決策已經被翻案" in r.stdout and "Vai" in r.stdout, r.stdout)
    # E2 抑制:A 只有 ai 欄指向「別條 d2」→ 不得抑制(ai 碰不到抑制)→ A 仍被節點級標
    write(v, "Systems/A.md",
          "type: system\nstatus: done\nupdated: 2026-06-01\nverified_by:\n  - \"[[Projects/D]]\"\n"
          "decision_refs_ai:\n  - \"Projects/D.md#d2\"", body="# A\n")
    r = run(v, "doctor")
    check("E2 抑制不讀 ai 欄:A 有 ai-ref 指別條仍被標(誤 ai-ref 抑制不了真落後邊)",
          "Systems/A.md --" in r.stdout, r.stdout)


def t_dref_codeloop_hardening():
    """code-loop r1 五修回歸:FIX2 fail-safe 選欄/FIX3 E3 去重/FIX4 拒不可序列化字元/
    FIX1 reindex --all OSError(以 code 錨)。canary 3/3 已由主 loop 記錄。"""
    v = mkvault()
    lm = _lm()
    src = open(GRAPHCTL, encoding="utf-8").read()
    # FIX1: reindex --all 內外層 except 含 OSError
    check("FIX1 reindex --all 內層含 OSError",
          "except (ValueError, RuntimeError, OSError) as e:   # [code-loop r1 A]" in src, "")
    # FIX2: fail-safe 選欄(未知 by → 不可信 ai 欄)
    write(v, "Projects/D.md", "type: project\nstatus: done")
    run(v, "decision-add", "D", "甲", "--decided", "2026-07-01", expect_rc=0)
    write(v, "Systems/A.md", "type: system\nstatus: done\nverified_by:\n  - \"[[Projects/D]]\"")
    env = lm.Env(v); gid = "Projects/D.md#d1"; cid = lm.rel_cascade_create(env, gid, "Projects/D.md")
    # 直接呼 cmd 以非 ai/human 的 by(繞 argparse choices,驗守門本身)
    env2 = lm.Env(v)
    lm.cmd_rel_cascade_write(env2, "confirm", "Systems/A.md", cid, gid, "verified_by", "robot")
    ta = read(v / "Systems/A.md")
    check("FIX2 fail-safe:未知 by=robot → 落不可信 decision_refs_ai(非可抑制正欄)",
          "decision_refs_ai:" in ta and "decision_refs:\n" not in ta, ta)
    # FIX4: 拒不可序列化字元
    try:
        lm.cmd_rel_cascade_write(lm.Env(v), "confirm", "Systems/A.md", cid, 'Projects/a"b.md#d1',
                                 "verified_by", "human")
        # from_id 驗證會先攔(格式),改直接測 helper
    except Exception:
        pass
    for bad, tag in (('Bad"Ref#d1', '雙引號'), ('Bad\\Ref#d1', '反斜線'),
                     ('Bad\rRef#d1', '裸CR'), ('Bad\nRef#d1', '換行')):
        try:
            lm._append_decision_ref(lm.Env(v), "Systems/A.md", "decision_refs", bad)
            check(f"FIX4 拒不可序列化字元({tag})", False, "未 raise")
        except ValueError as e:
            check(f"FIX4 拒不可序列化字元({tag})", "不能用的字元" in str(e), str(e))
    # FIX3: E3 同 ref 兩欄不重複計
    write(v, "Projects/E.md",
          "type: project\nstatus: done\ndecisions:\n"
          "  - content: 翻\n    id: d1\n    decided: 2026-05-01\n    valid: false\n    superseded_by: x\n    ended: 2026-06-01", body="# E\n")
    write(v, "Verification/Vdup.md",
          "type: verification\nstatus: pass\ndate: 2026-05-02\n"
          "decision_refs:\n  - \"Projects/E.md#d1\"\ndecision_refs_ai:\n  - \"Projects/E.md#d1\"", body="# Vdup\n")
    r = run(v, "doctor")
    e3seg = r.stdout.split("[E3]")[1].split("[H]")[0] if "[E3]" in r.stdout else r.stdout
    check("FIX3 E3 同 ref 兩欄只計一次(去重)",
          e3seg.count("Vdup") == 1, e3seg)


def t_rel_cascade_hardening():
    """code-loop r1 六修回歸:畸形行 fold 防禦閘(MUT1)/空殼 header(CX2)/尾端換行(A3)/
    symlink 拒斥(CX1)/OSError→rc=2(B3);短寫驗證(B1)為 os.write 合約、以 code 檢查存在性錨。"""
    v = mkvault()
    write(v, "Projects/D.md", "type: project\nstatus: done")
    write(v, "Systems/A.md", "type: system\nstatus: done\nverified_by:\n  - \"[[Projects/D]]\"")
    lm = _lm(); env = lm.Env(v)
    gid = "Projects/D.md#d1"
    cid = lm.rel_cascade_create(env, gid, "Projects/D.md")
    p = v / "governance" / "rel-cascade" / (cid + ".jsonl")
    # MUT1:畸形 transition(缺 edge_type)→ fold 防禦閘 all(k) 必須跳過
    import json as _json
    with open(p, "a", encoding="utf-8") as f:
        f.write(_json.dumps({"event": "transition", "ts": "2026-07-15T00:00:00+00:00",
                             "neighbor": "Systems/A.md", "from_decision_id": gid,
                             "state": "confirmed", "by": "ai"}) + "\n")  # 無 edge_type
    _, trans = lm._ledger_read(p)
    st = lm._ledger_fold(trans)
    check("硬化 MUT1:畸形行(缺 edge_type)不進折疊", len(st) == 0 and len(trans) == 1, str(st))
    # CX2:空殼 header {"event":"header"} → 非法 header:confirm rc=2、resume rc=1
    sp = v / "governance" / "rel-cascade" / "c-20260101000000-bbbbbbbb.jsonl"
    sp.write_text('{"event": "header", "ts": "2026-01-01T00:00:00+00:00"}\n', encoding="utf-8")
    r = run(v, "rel-cascade", "confirm", "A", "--cascade-id", "c-20260101000000-bbbbbbbb",
            "--from", gid, "--edge", "verified_by", "--by", "ai")
    check("硬化 CX2:空殼 header confirm rc=2(缺 root/node=不合法)", r.returncode == 2, r.stderr)
    r = run(v, "rel-cascade", "resume", "c-20260101000000-bbbbbbbb")
    check("硬化 CX2:空殼 header resume rc=1(不可恢復,不裝成功)", r.returncode == 1, r.stderr)
    # A3:尾端換行 cascade-id → fullmatch 拒 rc=2
    r = run(v, "rel-cascade", "resume", cid + "\n")
    check("硬化 A3:尾端換行 id 被 fullmatch 拒 rc=2", r.returncode == 2, r.stderr)
    # CX1:symlink 終點 → O_NOFOLLOW 拒(OSError→dispatcher rc=2,兼證 B3)
    import os as _os
    victim = v / "victim.txt"; victim.write_text("勿附加", encoding="utf-8")
    link = v / "governance" / "rel-cascade" / "c-20260101000000-cccccccc.jsonl"
    _os.symlink(victim, link)
    # 給 symlink 檔一個合法 header 內容繞前置驗證?——symlink 指向的 victim 無 header,寫前驗證先拒;
    # 直接測 _ledger_append 對 symlink 的 O_NOFOLLOW(底層合約)
    try:
        lm._ledger_append(link, {"event": "transition", "x": 1})
        check("硬化 CX1:symlink 被 O_NOFOLLOW 拒", False, "未拒")
    except OSError:
        check("硬化 CX1:symlink 被 O_NOFOLLOW 拒(OSError)", True, "")
    check("硬化 CX1:victim 未被污染", victim.read_text(encoding="utf-8") == "勿附加", "")
    # B1 行為測試(r2 折入:取代文字錨——錨會被無害重構誤翻紅、也擋不住邏輯被搬進死碼):
    #   monkeypatch os.write 模擬 ENOSPC 短寫 → 必須 RuntimeError、不得靜默成功
    _real_write = lm.os.write
    try:
        lm.os.write = lambda fd, data: len(data) - 1
        try:
            lm._ledger_append(p, {"event": "transition", "t": 1})
            check("硬化 B1:短寫→RuntimeError(行為)", False, "未 raise")
        except RuntimeError as e:
            check("硬化 B1:短寫→RuntimeError(行為)", "短寫" in str(e), str(e))
    finally:
        lm.os.write = _real_write


# ══ M2/P0 typed-edge 反向索引 ══

def t_typed_index_contracts():
    v = mkvault()
    write(v, "Systems/A.md",
          "type: system\nstatus: done\n"
          "verified_by:\n  - \"[[Verification/V1]]\"\n  - \"[[Verification/V1]]\"\n"   # 重複→去重
          "plan_refs:\n  - \"[[Projects/P1]]\"\n"
          "related:\n  - \"[[Ghost不存在]]\"\n  - \"殘留scalar非wikilink\"")
    write(v, "Verification/V1.md", "type: verification\nstatus: pass\ndate: 2026-01-01")
    write(v, "Projects/P1.md", "type: project\nstatus: done")
    # 同名歧義:兩篇都叫 Dup,B 用無路徑 [[Dup]] 指
    write(v, "Systems/Dup.md", "type: system\nstatus: done")
    write(v, "Projects/Dup.md", "type: project\nstatus: done")
    write(v, "Systems/B.md", "type: system\nstatus: done\nrelated:\n  - \"[[Dup]]\"")
    from importlib.machinery import SourceFileLoader
    lm = SourceFileLoader("lumos_m2", GRAPHCTL).load_module()
    env = lm.Env(v)
    idx = lm.build_typed_index(env)
    rv = idx["rev"]
    check("M2 反向:V1 ← A(verified_by) 且去重成 1 筆",
          rv.get("Verification/V1.md") == [("Systems/A.md", "verified_by")], str(dict(rv)))
    check("M2 反向:P1 ← A(plan_refs)",
          rv.get("Projects/P1.md") == [("Systems/A.md", "plan_refs")], str(dict(rv)))
    check("M2 正反向對稱", idx["fwd"]["Systems/A.md"]["verified_by"] == ["Verification/V1.md"]
          and idx["fwd"]["Systems/A.md"]["plan_refs"] == ["Projects/P1.md"], str(dict(idx["fwd"])))
    check("M2 ghost 不靜默丟(標進 ghosts)",
          ("Systems/A.md", "Ghost不存在", "related") in idx["ghosts"], str(idx["ghosts"]))
    check("M2 scalar 拒斥進 warnings 不進索引",
          ("Systems/A.md", "related", "殘留scalar非wikilink") in idx["scalars"]
          and not any("殘留" in t for t in rv), str(idx["scalars"]))
    amb = idx["ambiguous"]
    check("M2 同名歧義不靜默指第一篇(記候選清單)",
          len(amb) == 1 and amb[0][0] == "Systems/B.md" and amb[0][1] == "Dup"
          and sorted(amb[0][3]) == ["Projects/Dup.md", "Systems/Dup.md"]
          and not any(p == ("Systems/B.md", "related") for pairs in rv.values() for p in pairs),
          str(amb))
    # 投影比較:每條 resolved typed edge 必存在於 Env.edges(超集,不做集合等價)
    out_e, _ = env.edges
    proj_ok = all(t in out_e.get(s, []) for t, pairs in rv.items() for (s, _e) in pairs)
    check("M2 投影比較:resolved typed edge ⊆ Env.edges", proj_ok, str(dict(rv)))


def t_check_e3_intent_chain():
    v = mkvault()
    # 目標節點 D:d1 已翻案、d2 有效
    write(v, "Projects/D.md",
          "type: project\nstatus: done\n"
          "decisions:\n"
          "  - content: 舊路線\n    id: d1\n    decided: 2026-05-01\n    valid: false\n"
          "    superseded_by: 新路線\n    ended: 2026-06-10\n"
          "  - content: 新路線\n    id: d2\n    decided: 2026-06-10\n    valid: true", body="# D\n")
    # 正例:指向已翻案的 d1 → 斷義
    write(v, "Verification/VA.md",
          "type: verification\nstatus: pass\ndate: 2026-05-02\ndecision_refs:\n  - \"Projects/D.md#d1\"", body="# VA\n")
    # 反例:指向有效的 d2 → 不報
    write(v, "Verification/VB.md",
          "type: verification\nstatus: pass\ndate: 2026-06-11\ndecision_refs:\n  - \"Projects/D.md#d2\"", body="# VB\n")
    # dangling:指向未指派的 d9 + 不存在節點
    write(v, "Verification/VC.md",
          "type: verification\nstatus: pass\ndate: 2026-06-11\ndecision_refs:\n"
          "  - \"Projects/D.md#d9\"\n  - \"Projects/Nope.md#d1\"", body="# VC\n")
    r = run(v, "doctor")
    check("E3 抓斷義 1 條(指 d1 翻案)", "有 1 份驗證紀錄引用的決策已經被翻案" in r.stdout and "Verification/VA" in r.stdout, r.stdout)
    check("E3 不報有效 d2", "Verification/VB.md → " not in r.stdout, r.stdout)
    check("E3 dangling 2 條浮出(未指派 id+節點不存在)", "有 2 個決策引用指向不存在的決策" in r.stdout, r.stdout)


def t_check_e2_decision_refs_refinement():
    v = mkvault()
    write(v, "Projects/D.md",
          "type: project\nstatus: done\n"
          "decisions:\n"
          "  - content: 被翻的\n    id: d1\n    decided: 2026-05-01\n    valid: false\n"
          "    superseded_by: 新\n    ended: 2026-06-10\n"
          "  - content: 別條有效\n    id: d2\n    decided: 2026-05-01\n    valid: true", body="# D\n")
    # A:有 decision_refs 且指到「那條」d1、updated 早於 ended → 標
    write(v, "Systems/A.md",
          "type: system\nstatus: done\nupdated: 2026-06-01\nverified_by:\n  - \"[[Projects/D]]\"\n"
          "decision_refs:\n  - \"Projects/D.md#d1\"", body="# A\n")
    # B:有 decision_refs 但指到別條 d2、updated 也早 → 精化不冤枉,不標
    write(v, "Systems/B.md",
          "type: system\nstatus: done\nupdated: 2026-06-01\nverified_by:\n  - \"[[Projects/D]]\"\n"
          "decision_refs:\n  - \"Projects/D.md#d2\"", body="# B\n")
    # C:無 decision_refs、updated 早 → 退回節點級,照標(相容不退化)
    write(v, "Systems/C.md",
          "type: system\nstatus: done\nupdated: 2026-06-01\nverified_by:\n  - \"[[Projects/D]]\"", body="# C\n")
    r = run(v, "doctor")
    check("E2 精化:A(指到那條)+C(無 refs)共 2 條,B(指別條)不冤枉",
          "有 2 處可能建在被推翻的決策上" in r.stdout, r.stdout)
    check("E2 精化點名 A 與 C", "Systems/A.md --" in r.stdout and "Systems/C.md --" in r.stdout, r.stdout)
    check("E2 精化不報 B", "Systems/B.md --" not in r.stdout, r.stdout)


# ══ 第二輪審計回歸 ══

# ── NEW-A: 跨資料夾同 basename append 不該誤 dedup / 不該 rc=2 ──
def t_append_cross_folder_same_basename():
    v = mkvault()
    write(v, "Systems/X.md", "type: system\nstatus: done")  # 另一篇,同 basename X
    p = write(v, "Systems/S.md",
              "type: system\nstatus: done\nverified_by:\n  - \"[[Verification/X]]\"")
    r = run(v, "append", "S", "verified_by", "[[Systems/X]]")
    check("NEW-A 跨資料夾同名 append 成功(非 rc=2 自驗失敗)", r.returncode == 0, r.stderr)
    check("NEW-A [[Systems/X]] 真的被加(與 [[Verification/X]] 並存)",
          "[[Systems/X]]" in read(p) and "[[Verification/X]]" in read(p), read(p))


# ── append path 式 vs basename 式同篇 → 視為重複(dedup) ──
def t_append_path_vs_basename_dedup():
    v = mkvault()
    p = write(v, "Systems/S.md",
              "type: system\nstatus: done\nverified_by:\n  - \"[[Verification/X]]\"")
    # 注意: link_target 保留路徑,故 [[X]] 與 [[Verification/X]] target 不同字串 →
    # 會新增(可接受的冗餘,非錯誤)。本案僅鎖定「完全相同 target 不重複」。
    run(v, "append", "S", "verified_by", "[[Verification/X]]", expect_rc=0)
    check("完全相同 target 不重複加", read(p).count("[[Verification/X]]") == 1, read(p))


# ── NEW-B: Check 3 跨資料夾同 basename 不該假通過 ──
def t_check3_cross_folder_no_false_pass():
    v = mkvault()
    write(v, "Systems/S.md",
          "type: system\nstatus: done\nverified_by:\n  - \"[[Projects/MyV]]\"")
    write(v, "Projects/MyV.md", "type: project\nstatus: done")  # 不同篇,同 basename
    write(v, "Verification/MyV.md", "type: verification\nstatus: pass\ndate: 2026-01-01",
          body="# MyV\n驗 [[S]]\n")
    r = run(v, "doctor", "--ci")
    missed = set()
    for line in r.stdout.splitlines():
        if "漏:" in line:
            missed |= {t.strip() for t in line.split("漏:", 1)[1].split("|")}
    check("NEW-B Check3 跨資料夾: Verification/MyV 漏寫被報(非被 Projects/MyV 同 basename 誤判)",
          r.returncode == 1 and "MyV" in missed, f"missed={missed}\n{r.stdout}")


# ── Check 3 path 式 vs basename 式同篇 → 視為已同步(不誤報漏) ──
def t_check3_path_basename_equiv():
    v = mkvault()
    # verified_by 用 path 式,Verification 也在 Verification/ → 同篇,不該報漏
    write(v, "Systems/S.md",
          "type: system\nstatus: done\nverified_by:\n  - \"[[Verification/MyV]]\"")
    write(v, "Verification/MyV.md", "type: verification\nstatus: pass\ndate: 2026-01-01",
          body="# MyV\n驗 [[S]]\n")
    r = run(v, "doctor", "--ci")
    check("Check3 path 式 verified_by 視為已同步(不誤報漏)", r.returncode == 0, r.stdout)


# ── archive CRLF 檔跳過 rewrite(不靜默正規化)──
def t_archive_crlf_skip():
    v = mkvault()
    write(v, "Verification/2020-01-01_Z.md", "type: verification\nstatus: pass\ncreated: 2020-01-01")
    # CRLF 檔,body 含 path 式連結
    p = v / "Systems/S.md"
    p.write_bytes("---\r\ntype: system\r\nstatus: done\r\n---\r\n連 [[Verification/2020-01-01_Z]]\r\n"
                  .encode("utf-8"))
    run(v, "archive", "--days", "30", "--apply", expect_rc=0)
    # Z 仍移檔,但 CRLF 檔的連結未被 rewrite(仍 path 式 + 仍 CRLF)
    txt = p.read_bytes()
    check("archive CRLF 檔跳過 rewrite(連結保留 path 式)",
          b"[[Verification/2020-01-01_Z]]" in txt and b"\r\n" in txt)


# ── archive 活守衛護欄:綁定測試仍存在的 Verification 不按年齡歸檔 ──
def t_archive_live_guard_protected():
    # 需要 docs/ 父層(repo_root 偵測)+ 一個含 [Fact] 方法的 .cs(discover_test_methods)
    root = Path(tempfile.mkdtemp(prefix="gctl-repo-"))
    (root / "Tests").mkdir()
    (root / "Tests" / "GuardTests.cs").write_bytes(
        "public class GuardTests {\n  [Fact]\n  public void MyLiveGuard() { }\n}\n".encode("utf-8"))
    vault = root / "docs" / "kg"
    for sub in ("Systems", "Verification", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    # ★INVARIANT★ 綁定存活測試
    (vault / "Systems" / "S.md").write_bytes(
        ("---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 某載重宣稱 [test:MyLiveGuard]\n---\n# S\n").encode("utf-8"))
    # 老 Verification:提到存活測試 → 應保留
    (vault / "Verification" / "2020-01-01_guarded.md").write_bytes(
        ("---\ntype: verification\nstatus: pass\ncreated: 2020-01-01\n"
        "valid_under:\n  - MyLiveGuard\n---\n# guarded\n").encode("utf-8"))
    # 老 Verification:沒提到任何存活測試 → 應照舊歸檔
    (vault / "Verification" / "2020-01-01_plain.md").write_bytes(
        "---\ntype: verification\nstatus: pass\ncreated: 2020-01-01\n---\n# plain\n".encode("utf-8"))
    r = run(vault, "archive", "--days", "30", "--apply", expect_rc=0)
    check("活守衛護欄: 綁定測試仍存在的 Verification 保留不歸檔",
          (vault / "Verification/2020-01-01_guarded.md").exists()
          and not (vault / "Verification/Archive/2020-01/2020-01-01_guarded.md").exists(), r.stdout)
    check("活守衛護欄: 未提及存活測試的 Verification 照舊歸檔",
          (vault / "Verification/Archive/2020-01/2020-01-01_plain.md").exists(), r.stdout)


def t_archive_live_guard_multiplatform():
    """T4:活守衛護欄跨 repo。後端 C# 守衛(在 sibling repo)存活 → 提及它的老 Verification 保留。"""
    import shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-arcmp-"))
    main = root / "app"
    be = root / "backend"
    (be / "App.Tests").mkdir(parents=True)
    (be / "App.Tests" / "G.cs").write_bytes(
        "using Xunit;\npublic class G {\n  [Fact]\n  public void CsGuard() { }\n}\n".encode("utf-8"))
    vault = main / "docs" / "kg"
    for sub in ("Systems", "Verification", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    (main / ".lumos").mkdir(parents=True)
    (main / ".lumos" / "config.json").write_bytes(
        ('{"default_platform":"backend","platforms":{'
        '"backend":{"profile":"csharp-xunit","root":"../backend"}}}\n').encode("utf-8"))
    (vault / "Systems" / "S.md").write_bytes(
        ("---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 後端載重 [test:backend:CsGuard]\n---\n# S\n").encode("utf-8"))
    (vault / "Verification" / "2020-01-01_guarded.md").write_bytes(
        ("---\ntype: verification\nstatus: pass\ncreated: 2020-01-01\n"
        "valid_under:\n  - CsGuard\n---\n# guarded\n").encode("utf-8"))
    try:
        r = run(vault, "archive", "--days", "30", "--apply", expect_rc=0)
        check("活守衛護欄跨 repo: 後端 C# 守衛存活 → 提及它的 Verification 保留不歸檔",
              (vault / "Verification/2020-01-01_guarded.md").exists()
              and not (vault / "Verification/Archive/2020-01/2020-01-01_guarded.md").exists(), r.stdout)
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ── archive 守衛被刪(測試不在 code)→ 該 Verification 恢復可歸檔 ──
def t_archive_dead_guard_archivable():
    root = Path(tempfile.mkdtemp(prefix="gctl-repo-"))
    (root / "Tests").mkdir()  # 無任何 .cs 測試方法 → 綁定名不存在於 code
    vault = root / "docs" / "kg"
    for sub in ("Systems", "Verification", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    (vault / "Systems" / "S.md").write_bytes(
        ("---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 某載重宣稱 [test:GoneGuard]\n---\n# S\n").encode("utf-8"))
    (vault / "Verification" / "2020-01-01_g.md").write_bytes(
        ("---\ntype: verification\nstatus: pass\ncreated: 2020-01-01\n"
        "valid_under:\n  - GoneGuard\n---\n# g\n").encode("utf-8"))
    run(vault, "archive", "--days", "30", "--apply", expect_rc=0)
    check("守衛已死(測試不在 code): Verification 恢復按年齡可歸檔",
          (vault / "Verification/Archive/2020-01/2020-01-01_g.md").exists())


# ── negative: append 到 block key 應拒 ──
def t_append_block_key_rejected():
    v = mkvault()
    write(v, "Systems/S.md", "type: system\nstatus: done\nsummary: |-\n  FLOW:A")
    # summary 不在 append 白名單 → 應 rc=2
    r = run(v, "append", "S", "summary", "x")
    check("negative: append 非白名單 key(summary)被拒", r.returncode == 2, r.stderr)


# ── negative: set 非法日期應拒 ──
def t_set_bad_date_rejected():
    v = mkvault()
    write(v, "Systems/S.md", "type: system\nstatus: done\nupdated: 2026-01-01")
    r = run(v, "set", "S", "updated", "not-a-date")
    check("negative: set updated 非法日期被拒", r.returncode == 2, r.stderr)


# ══ 第三輪審計回歸 ══

# ── export 逸出節點名中的 " (R3 latent bug) ──
def t_export_quote_escape():
    if sys.platform == "win32":
        raise _SrcOnly("這台不是 Windows(NTFS 才禁這個字元),這段沒驗到")
    v = mkvault()
    write(v, 'Systems/A"B.md', "type: system\nstatus: done")
    rm = run(v, "export", "--format", "mermaid", "--folders", "Systems", expect_rc=0)
    check('export mermaid: " 逸出成 &quot;(不破語法)',
          '&quot;' in rm.stdout and 'A"B"]' not in rm.stdout, rm.stdout)
    rd = run(v, "export", "--format", "dot", "--folders", "Systems", expect_rc=0)
    check('export dot: " 逸出成 \\"(不破語法)',
          '\\"' in rd.stdout, rd.stdout)


# ── search 全文搜尋 ──
def t_search():
    v = mkvault()
    write(v, "Systems/A.md", "type: system\nstatus: done", body="# A\nServiceType 代碼說明\n")
    write(v, "Verification/B.md", "type: verification\nstatus: pass\ndate: 2026-01-01",
          body="# B\n無關內容\n")
    r = run(v, "search", "ServiceType", "--files-only", expect_rc=0)
    check("search 命中 A 不命中 B", "Systems/A.md" in r.stdout and "Verification/B.md" not in r.stdout, r.stdout)
    r2 = run(v, "search", "servicetype", "--files-only", expect_rc=0)
    check("search 大小寫不敏感", "Systems/A.md" in r2.stdout, r2.stdout)
    r3 = run(v, "search", "ServiceType", "--path", "Verification", "--files-only", expect_rc=0)
    check("search --path 限定資料夾(Systems 命中被排除)", "Systems/A.md" not in r3.stdout, r3.stdout)
    r4 = run(v, "search", "Service.*代碼", "--regex", "--files-only", expect_rc=0)
    check("search --regex", "Systems/A.md" in r4.stdout, r4.stdout)
    # ★圖譜先行注入(2026-08-14)★:有命中 → stderr 提醒「用 show 讀全文再下結論」。
    # 防的失效模式=search 命中卻只掃摘要就判「圖譜沒記」(金鑰事故實證)。
    r5 = run(v, "search", "ServiceType", expect_rc=0)
    check("search 有命中 → stderr 提醒 show 全文", "命中≠查完" in r5.stderr and "lumos show" in r5.stderr, r5.stderr)
    check("search 提醒走 stderr 不污染 stdout", "命中≠查完" not in r5.stdout, r5.stdout)
    r6 = run(v, "search", "ServiceType", "--files-only", expect_rc=0)
    check("search --files-only(機器消費端)不印提醒", "命中≠查完" not in r6.stderr, r6.stderr)
    r7 = run(v, "search", "zzz_不存在的詞", expect_rc=0)
    check("search 0 命中不印提醒(該走換詞重查而非 show)", "命中≠查完" not in r7.stderr, r7.stderr)
    r8 = run(v, "search", "ServiceType", "--legacy", expect_rc=0)
    check("search legacy 模式同樣提醒", "命中≠查完" in r8.stderr, r8.stderr)


# ── search 尊重標籤哲學: 排除 code block + 標記區域(option A) ──
def t_search_structure_aware():
    v = mkvault()
    write(v, "Systems/C.md",
          "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ widget 不可改",
          body="# C\n正文提到 widget\n```\nwidget in code block\n```\n")
    # 預設排除 code block: 只命中 frontmatter ★INVARIANT★ + body 正文,不含 code 那行
    r = run(v, "search", "widget", expect_rc=0)
    check("search 排除 code block(預設)", "widget in code block" not in r.stdout, r.stdout)
    check("search 區域標記 ★INVARIANT★", "[★INVARIANT★]" in r.stdout, r.stdout)
    check("search 區域標記 body", "[body]" in r.stdout, r.stdout)
    # --code 才含 code block 那行
    rc = run(v, "search", "widget", "--code", expect_rc=0)
    check("search --code 含 code block 內容", "widget in code block" in rc.stdout, rc.stdout)


# ── gov 去噪:同日同類 advisory 折疊+大群組摘要+--full 逃生(帳不動只動呈現) ──
def t_gov_denoise():
    import datetime
    import json as _j
    # gov 預設只看近 90 天:帳的日期寫死會隨日子過去掉出窗外(2026-10-23 同天翻紅),取今天往前幾天
    day = (datetime.date.today() - datetime.timedelta(days=5)).isoformat()
    # 私有巢狀結構(root/docs/x-knowledge):gov 讀 vault.parent 當帳目錄——
    # 不可用 mkvault()(standalone,parent=共用系統 tmp,寫帳會污染他測跨執行讀的同名檔)
    root = Path(tempfile.mkdtemp(prefix="gctl-gov-"))
    v = root / "docs" / "x-knowledge"
    for sub in ("Systems", "MOC"):
        (v / sub).mkdir(parents=True)
    (v / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    write(v, "Systems/A.md", "type: system\nstatus: done", body="# A\n")
    docs = v.parent
    rows = []
    # 3 次 doctor 各記同一批 10 節點的 check-s(不同 commit)→ 舊版 30 行噪音
    for c in ("c1", "c2", "c3"):
        for i in range(10):
            rows.append({"ts": f"{day}T10:00:00+08:00", "commit": c, "gate": "check-s",
                         "kind": "warned", "hard": False, "nodes": [f"node{i}"]})
    (docs / ".governance-log.jsonl").write_text(
        "\n".join(_j.dumps(r) for r in rows) + "\n", encoding="utf-8")
    (docs / ".canary-log.jsonl").write_text(_j.dumps(
        {"ts": f"{day}T11:00:00+08:00", "kind": "caught", "token": "tk1",
         "loop": "demo", "severity": "minor", "auditor": "sonnet", "note": "r1"}) + "\n",
        encoding="utf-8")
    r = run(v, "gov", expect_rc=0)
    body = [l for l in r.stdout.splitlines() if l.startswith(day[:5])]
    check("gov 去噪: 30 筆 advisory 折成 1 摘要行+1 canary", len(body) == 2, f"{len(body)} 行\n" + r.stdout[:400])
    check("gov 去噪: 摘要行含節點數與次數", "10 節點" in r.stdout and "×3" in r.stdout, r.stdout[:300])
    check("gov 去噪: canary 逐筆保留(不折)", "loop=demo" in r.stdout, r.stdout[:300])
    # --full 逃生:回完整帳(30 advisory+1 canary=31 行)
    rf = run(v, "gov", "--full", expect_rc=0)
    bodyf = [l for l in rf.stdout.splitlines() if l.startswith(day[:5])]
    check("gov --full: 完整帳 31 行", len(bodyf) == 31, f"{len(bodyf)} 行")
    # 少量同類(≤6 節點)不收摘要、但同日跨 commit 仍折 ×N
    (docs / ".governance-log.jsonl").write_text(
        "\n".join(_j.dumps({"ts": f"{day}T10:00:00+08:00", "commit": c, "gate": "check-s",
                            "kind": "warned", "hard": False, "nodes": ["only1"]})
                  for c in ("c1", "c2")) + "\n", encoding="utf-8")
    r2 = run(v, "gov", expect_rc=0)
    check("gov 去噪: 小群組逐節點列+×2 計次", "only1" in r2.stdout and "×2" in r2.stdout, r2.stdout[:300])


# ── 真遺忘第二刀:doctor 對 superseded 驗證三面一致(不索回掛/判死背書/不補回) ──
def t_doctor_superseded_verification_consistency():
    v = mkvault()
    write(v, "Systems/S.md", "type: system\nstatus: done", body="# S\n")
    # 作廢驗證連到 S,但 S.verified_by 沒掛它
    write(v, "Verification/VDead.md",
          "type: verification\nstatus: superseded\ndate: 2026-01-01",
          body="# VDead\n驗過 [[Systems/S]]\n")
    r = run(v, "doctor", expect_rc=0)
    check("超越②Check3: superseded 驗證不索回掛(無 missing 報)",
          "VDead" not in r.stdout.split("[E1]")[0], r.stdout[:600])
    rs = run(v, "sync-verified-by")
    check("超越③sync: 不提議補回 superseded 驗證", "VDead" not in rs.stdout, rs.stdout[:300])
    # S 真的掛著作廢驗證 → E1 判死背書
    write(v, "Systems/S2.md",
          "type: system\nstatus: done\nverified_by:\n  - \"[[Verification/VDead2]]\"",
          body="# S2\n")
    write(v, "Verification/VDead2.md",
          "type: verification\nstatus: superseded\ndate: 2026-01-01",
          body="# VDead2\n驗過 [[Systems/S2]]\n")
    r2 = run(v, "doctor", expect_rc=0)
    check("超越①E1: 掛著 superseded 驗證=死背書警告",
          "S2" in r2.stdout and "superseded" in r2.stdout, r2.stdout[-800:])
    # stale 迴歸:行為不變(Check3 跳過、E1 警)
    write(v, "Systems/S3.md",
          "type: system\nstatus: done\nverified_by:\n  - \"[[Verification/VStale]]\"",
          body="# S3\n")
    write(v, "Verification/VStale.md",
          "type: verification\nstatus: stale\ndate: 2026-01-01",
          body="# VStale\n驗過 [[Systems/S3]]\n")
    r3 = run(v, "doctor", expect_rc=0)
    check("stale 迴歸: E1 照警", "VStale" in r3.stdout, r3.stdout[-600:])


# ── gov 對抗層增量帳:折入缺陷計數(驗證層對自己的驗證;趨零=機關裝飾該砍) ──
def t_gov_adversarial_increment():
    import datetime
    import json as _j
    # gov 預設只看近 90 天:帳的日期寫死會隨日子過去掉出窗外(2026-10-23 同天翻紅),取今天往前幾天
    day = (datetime.date.today() - datetime.timedelta(days=5)).isoformat()
    root = Path(tempfile.mkdtemp(prefix="gctl-govinc-"))
    v = root / "docs" / "x-knowledge"
    (v / "MOC").mkdir(parents=True)
    (v / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    rows = [
        {"ts": f"{day}T10:00:00+08:00", "kind": "caught", "token": "t1", "loop": "a",
         "severity": "major", "findings": 4, "auditor": "sonnet", "note": "r1"},
        {"ts": f"{day}T11:00:00+08:00", "kind": "caught", "token": "t2", "loop": "a",
         "severity": "blocker", "findings": 2, "auditor": "codex", "note": "std"},
        {"ts": f"{day}T12:00:00+08:00", "kind": "missed", "token": "t3", "loop": "b",
         "severity": "major", "findings": 5, "auditor": "sonnet", "note": "r1"},  # missed 不計折入
        {"ts": f"{day}T13:00:00+08:00", "kind": "caught", "token": "t4", "loop": "b",
         "severity": "clean", "findings": 0, "auditor": "sonnet", "note": "r2"},
        {"ts": f"{day}T14:00:00+08:00", "kind": "caught", "token": "t5", "loop": "c",
         "auditor": "sonnet", "note": "舊輪無 findings 欄"},   # M1 前舊資料
    ]
    (root / "docs" / ".canary-log.jsonl").write_text(
        "\n".join(_j.dumps(r) for r in rows) + "\n", encoding="utf-8")
    r = run(v, "gov", expect_rc=0)
    check("增量帳: 折入總數=6(caught 之和,missed 不計)", "折入 6" in r.stdout, r.stdout[-500:])
    check("增量帳: severity 分佈", "blocker 2" in r.stdout and "major 4" in r.stdout, r.stdout[-500:])
    check("增量帳: 分審計員(codex 2/sonnet 4)",
          "codex 2" in r.stdout and "sonnet 4" in r.stdout, r.stdout[-500:])
    check("增量帳: 舊輪無欄誠實註記", "無 findings 欄" in r.stdout or "舊輪不計" in r.stdout, r.stdout[-500:])
    check("增量帳: 趨零判準語意在場", "趨零" in r.stdout, r.stdout[-500:])


# ── pre-commit 閘:vendored 工具白名單豁免(lumos update 例行更新不該撞圖譜閘) ──
def _precommit_run(root, staged_rel):
    """fixture repo 內 stage 指定檔後跑 pre-commit hook,回 subprocess result。"""
    import subprocess, os
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "pre-commit"
    subprocess.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
    (root / "docs" / "x-knowledge").mkdir(parents=True)   # Gate 0:有 vault 閘才啟用
    (root / "docs" / "x-knowledge" / ".keep").write_text("", encoding="utf-8")
    for rel in staged_rel:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    return subprocess.run(["bash", str(hook)], cwd=str(root), capture_output=True, text=True,
                          env=dict(os.environ, GIT_DIR=str(root / ".git")))


def t_precommit_vendored_exempt():
    """vendored 工具檔(_VENDORED_TOOLKIT+兩夾)豁免圖譜閘;使用者自有 code 仍照擋。"""
    import subprocess
    if not hasattr(__import__("os"), "setsid"):
        raise _SrcOnly("非 POSIX(要 os.setsid 起 pre-commit),這段沒驗到")
    # ① 只 stage vendored .py → 放行(rc0;lumos update 例行更新情境)
    r1 = Path(tempfile.mkdtemp(prefix="gctl-pcv1-"))
    res1 = _precommit_run(r1, ["scripts/test_lumos.py", "scripts/merge-claude-settings.py",
                               "scripts/hooks/claude/impact-hook.py"])
    check("precommit 豁免: vendored .py 更新放行", res1.returncode == 0,
          f"rc={res1.returncode} {res1.stderr[-150:]}{res1.stdout[-150:]}")
    # ② 使用者自有 code(scripts/ 下非白名單)無圖譜 → 仍擋(rc1;豁免不能過寬)
    r2 = Path(tempfile.mkdtemp(prefix="gctl-pcv2-"))
    res2 = _precommit_run(r2, ["scripts/my_tool.py"])
    check("precommit 豁免: 使用者 scripts/my_tool.py 仍被擋(不過寬)", res2.returncode != 0,
          f"rc={res2.returncode}")
    # ③ 一般 src code 無圖譜 → 仍擋(既有行為迴歸)
    r3 = Path(tempfile.mkdtemp(prefix="gctl-pcv3-"))
    res3 = _precommit_run(r3, ["app/Main.kt"])
    check("precommit 豁免: 一般 code 無圖譜仍擋(迴歸)", res3.returncode != 0, f"rc={res3.returncode}")
    # ④ ★源 repo 守門★:有 skills/lumos-project-notes(=Lumos 源)→ 豁免失效,vendored 檔仍擋
    #    (否則源 repo 自家改 scripts/lumos 不帶圖譜會靜默放行=弄弱自家閘)
    r4 = Path(tempfile.mkdtemp(prefix="gctl-pcv4-"))
    (r4 / "skills" / "lumos-project-notes").mkdir(parents=True)
    res4 = _precommit_run(r4, ["scripts/test_lumos.py"])
    check("precommit 豁免: 源 repo 內豁免失效、仍擋", res4.returncode != 0, f"rc={res4.returncode}")


def t_precommit_whitelist_drift_guard():
    """漂移守衛:pre-commit+post-commit 的豁免清單都必須涵蓋 _VENDORED_TOOLKIT 每項+兩夾+源守門
    (post-commit 是 bypass 記帳端,漏對齊=例行 update 被記假 bypass 灌水;2026-07-25 實測踩過)。
    [終審 fix I3]同源第三份清單:delguard 的 _DELGUARD_EXCLUDE_DIRS/lockfile 排除規則
    也要對齊 pre-commit should_exclude,免得兩處各自漂。"""
    # 尾段直讀來源 repo 圖譜節點(pitfalls-code-loop.md)——消費端沒有,整支轉 skip
    # ([[Issues/vendored自測3紅_來源repo專用測試漏標skip]] 2026-08-17 Landmark 實錘)
    _need_src("docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md")
    m = _load_lumos()
    hooks_dir = Path(GRAPHCTL).resolve().parent / "hooks"
    for hook in ("pre-commit", "post-commit"):
        txt = (hooks_dir / hook).read_text(encoding="utf-8")
        for rel in m._VENDORED_TOOLKIT:
            check(f"{hook} 漂移守衛: 豁免清單含 {rel}", rel in txt, rel)
        for d in ("scripts/hooks/", "scripts/templates/"):
            check(f"{hook} 漂移守衛: 豁免清單含 {d}*", f"{d}*" in txt, d)
        check(f"{hook} 漂移守衛: 含源 repo 守門", "skills/lumos-project-notes" in txt, hook)

    # delguard 排除域對齊 pre-commit should_exclude(第三份同源清單)
    precommit_txt = (hooks_dir / "pre-commit").read_text(encoding="utf-8")
    case_line = [l for l in precommit_txt.splitlines() if "node_modules" in l and "case" not in l][0]
    for d in m._DELGUARD_EXCLUDE_DIRS:
        check(f"delguard 漂移守衛: 排除域 {d} 對齊 pre-commit should_exclude",
              d.rstrip("/") in case_line, case_line)
    # ★跨檔斷言★:三個 lockfile 名都要出現在 pre-commit 的**那一行** lock 排除規則裡。
    # (code-loop r1 L:原本還有一條「lf 出現在 scripts/lumos 源碼」——lf 本來就是從
    #  scripts/lumos 讀出來的常數值,恆真、零鑑別力,已刪。)
    # ★同源第三份:post-commit★(2026-09-06 r1 架構對齊席)——post-commit 自己的檔頭明寫
    # 「判定邏輯與 pre-commit 完全對齊,兩邊不一致會產生幽靈 bypass 或漏記」,但這支漂移守衛
    # 一直只比對 pre-commit,post-commit 漏同步不會有任何測試翻紅。這次補上。
    postcommit_txt = (hooks_dir / "post-commit").read_text(encoding="utf-8")
    pre_case = [l for l in precommit_txt.splitlines() if "node_modules" in l and "case" not in l][0]
    post_case = [l for l in postcommit_txt.splitlines() if "node_modules" in l and "case" not in l][0]
    check("漂移守衛: post-commit 的 should_exclude 與 pre-commit 逐字相同(不一致=幽靈 bypass)",
          pre_case.strip() == post_case.strip(), f"pre={pre_case.strip()[:70]} / post={post_case.strip()[:70]}")
    lock_line = [l for l in precommit_txt.splitlines() if "package-lock.json" in l][0]
    for lf in m._DELGUARD_EXCLUDE_LOCKFILES:
        check(f"delguard 漂移守衛: lockfile {lf} 見於 pre-commit lock 排除行",
              lf in lock_line, lock_line)

    # delguard/UI 證據路徑同源(2026-08-11,Android UI 工作流 r2-F11):
    # pitfalls --diff 的排除規則與圖譜節點寫的路徑必須是同一個字串前綴
    lumos_src = Path(GRAPHCTL).read_text(encoding="utf-8")
    excl = "governance/review-reports/"
    check("delguard 證據路徑排除規則仍在 scripts/lumos", excl in lumos_src, excl)
    node = (Path(GRAPHCTL).resolve().parent.parent / "docs" / "lumos-toolchain-knowledge"
            / "Systems" / "pitfalls-code-loop.md").read_text(encoding="utf-8")
    # ★先切出「UI 層驗收慣例」那一行再驗★(2026-08-11 終審 F2:原寫法對整檔驗,
    # 正面被另一條無關 KEY 行滿足、負面只認逐字舊寫法 → 刪整行/換措辭都不會紅=近乎恆真)
    ui_lines = [l for l in node.splitlines() if "UI 層驗收慣例" in l]
    check("pitfalls-code-loop 仍有 UI 層驗收慣例那條 KEY(整行被刪要紅)", len(ui_lines) == 1,
          f"命中 {len(ui_lines)} 行")
    ui = ui_lines[0] if ui_lines else ""
    check("UI 驗收慣例的證據路徑帶 governance/ 前綴(換措辭掉前綴也要紅)",
          excl in ui and "review-reports/" not in ui.replace(excl, ""),
          ui[:160])
    check("UI 驗收慣例含 Android(maestro)通道", "maestro" in ui, ui[:160])


# ── Check T dart profile:test('id')/testWidgets('id') 字串名錨+檔名錨 *_test.dart ──
# 原本這裡有一支同名的 t_dart_profile_discovery,被後面同名那支蓋掉、從沒跑過;內容搬到 t_dart_profile_discovery_titles
# (Projects/測試名收自由字串_計劃,改成句子名收得到)。


# ── iOS/Node 補棧(2026-09-08,Projects/iOS與Node後端補棧_計劃;★尚無真專案,只有這裡的合成樣本★)──
def t_swift_profile_discovery():
    """swift-xctest profile:XCTest 靠 test 前綴、Swift Testing 靠 @Test 巨集,兩代並收;
    非 test 前綴的裸 func 不收;註解內剝掉;測試目錄=頂層 *Tests suffix、pure 排除 *UITests。
    翻紅釘:把 SWIFT_TEST_RE 的 @Test 分支拔掉 → ②③翻紅;把 lookahead 拔掉 → ④翻紅。"""
    m = _load_lumos()
    root = Path(tempfile.mkdtemp(prefix="gctl-swiftprof-"))
    (root / "AppTests").mkdir()
    (root / "AppUITests").mkdir()
    (root / "AppTests" / "CheckoutTests.swift").write_text(
        "import XCTest\n@testable import App\n"
        "final class CheckoutTests: XCTestCase {\n"
        "    func testTotalIncludesTax() { XCTAssertEqual(1, 1) }\n"
        "    private func makeSut() -> Int { 0 }\n"
        "    // func testCommentedOut() {}\n"
        "    /* func testInBlockComment() {} */\n"
        "}\n", encoding="utf-8")
    (root / "AppTests" / "CartTests.swift").write_text(
        "import Testing\n"
        "@Suite struct CartTests {\n"
        "    @Test func emptyCartHasZeroTotal() { #expect(true) }\n"
        "    @Test(\"顯示名可以是中文\") func addingItemIncrementsCount() { #expect(true) }\n"
        "    @Test\n    private static func nextLineAfterAttribute() { #expect(true) }\n"
        "    func helperNotATest() {}\n"
        "}\n", encoding="utf-8")
    prof = m._profile_copy("swift-xctest")
    got = m.discover_test_methods(root, prof)
    check("swift ①XCTest func test* 認得", "testTotalIncludesTax" in got, f"{got}")
    single = m.discover_test_methods(root, m.load_test_profile(root, {"test_profile": "swift-xctest"}))
    check("swift ①b 從單平台設定讀進來的也認得一樣多", single.keys() == got.keys() if isinstance(got, dict) else single == got, f"{single}")
    check("swift ②@Test func 任意名認得", "emptyCartHasZeroTotal" in got, f"{got}")
    check("swift ③@Test(\"顯示名\") 與 @Test 換行+修飾詞都認得",
          "addingItemIncrementsCount" in got and "nextLineAfterAttribute" in got, f"{got}")
    check("swift ④非 test 前綴的裸 func 不收", "makeSut" not in got and "helperNotATest" not in got, f"{got}")
    check("swift ⑤註解內的 test 被剝(c-style)", "testCommentedOut" not in got and "testInBlockComment" not in got, f"{got}")
    pure = m._detect_test_dir(root, "pure", prof)
    beh = m._detect_test_dir(root, "behavioral", prof)
    check("swift ⑥pure 測試目錄=AppTests(排除 UITests)", pure is not None and pure.name == "AppTests", str(pure))
    check("swift ⑦behavioral 先取 UITests", beh is not None and beh.name == "AppUITests", str(beh))


def t_node_jest_profile_discovery():
    """node-jest / node-vitest profile:test/it/describe('名') 含 .only/.skip;多字 title 收得到(2026-10-15 起,Projects/測試名收自由字串_計劃);
    檔名錨 *.test.* / *.spec.*(其他檔不掃);scaffold 產物命中檔名錨;node-vitest 是同一份設定。
    翻紅釘:JEST_TEST_RE 拔掉 it|describe → ②翻紅;file_name_match 拔掉 → ⑤翻紅。"""
    m = _load_lumos()
    root = Path(tempfile.mkdtemp(prefix="gctl-jestprof-"))
    (root / "src" / "orders").mkdir(parents=True)
    (root / "src" / "orders" / "total.test.ts").write_text(
        "import { describe, it, test, expect } from 'vitest';\n"
        "describe('orderTotal', () => {\n"
        "  it('includesTax', () => { expect(1).toBe(1); });\n"
        "  test.only('roundsToCents', () => {});\n"
        "  test.skip('skippedButStillDeclared', () => {});\n"
        "  it('has spaces so not bindable', () => {});\n"
        "  // it('lineCommented', () => {});\n"
        "  /* test('blockCommented', () => {}); */\n"
        "});\n", encoding="utf-8")
    (root / "src" / "orders" / "total.ts").write_text(   # 非測試檔:裡面的 test( 不算
        "export function total() { return 1; }\n// test('inSourceFile', () => {});\nconst x = test('notATestFile', 1);\n",
        encoding="utf-8")
    prof = dict(m.TEST_PROFILES["node-jest"])
    got = m.discover_test_methods(root, prof)
    check("node ①test('id') 含 .only/.skip 認得", {"roundsToCents", "skippedButStillDeclared"} <= got, f"{got}")
    check("node ②it('id') / describe('id') 認得", {"includesTax", "orderTotal"} <= got, f"{got}")
    check("node ③多字 title 整串收(句子名可綁)", "has spaces so not bindable" in got, f"{got}")
    check("node ④註解內剝掉", "lineCommented" not in got and "blockCommented" not in got, f"{got}")
    check("node ⑤非 *.test.*/*.spec.* 檔不掃(檔名錨)", "notATestFile" not in got and "inSourceFile" not in got, f"{got}")
    import fnmatch as _fn
    fname = prof["scaffold_name"].format(m="pay_guard") + prof["scaffold_ext"]
    check("node ⑥scaffold 產物 pay_guard.test.ts 命中檔名錨",
          any(_fn.fnmatch(fname, g) for g in prof["file_name_match"]), fname)
    check("node ⑦node-vitest 與 node-jest 同一份設定", m.TEST_PROFILES["node-vitest"] is m.TEST_PROFILES["node-jest"], "")
