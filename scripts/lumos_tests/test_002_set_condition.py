# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_002_set_condition:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── BUG-1: append dedup 前綴衝突 — X 不該因 X_v2 存在被誤判 ──
def t_append_prefix_collision():
    v = mkvault()
    p = write(v, "Systems/S.md",
              "type: system\nstatus: done\nverified_by:\n  - \"[[Projects/A_v2]]\"")
    run(v, "append", "S", "verified_by", "[[A]]", expect_rc=0)
    txt = read(p)
    check("BUG-1 append 前綴衝突: [[A]] 真的被加入(非被 A_v2 誤判 no-op)",
          "[[A]]" in txt and "[[Projects/A_v2]]" in txt, txt)


# ── append 精確 dedup — 同 basename 再 append 應 no-op ──
def t_append_exact_dedup():
    v = mkvault()
    p = write(v, "Systems/S.md",
              "type: system\nstatus: done\nverified_by:\n  - \"[[V1]]\"")
    run(v, "append", "S", "verified_by", "[[V1]]", expect_rc=0)
    check("append 精確 dedup: 同 basename 不重複加",
          read(p).count("[[V1]]") == 1, read(p))


# ── BUG-2: Check 3 前綴 — System 連 V 但 verified_by 只有 V_v2,doctor 應報漏 ──
def t_check3_prefix_no_false_pass():
    # Check 3 看 Verification→System 方向:topic 連 S,但 S.verified_by 只有 topic_v2。
    # 精確比對下 topic != topic_v2 → 應報漏;舊子字串碼會誤判已同步。
    v = mkvault()
    write(v, "Systems/S.md",
          "type: system\nstatus: done\nverified_by:\n  - \"[[2026-01-01_topic_v2]]\"",
          body="# S\n")
    write(v, "Verification/2026-01-01_topic.md", "type: verification\nstatus: pass\ndate: 2026-01-01",
          body="# topic\n驗 [[S]]\n")
    write(v, "Verification/2026-01-01_topic_v2.md", "type: verification\nstatus: pass\ndate: 2026-01-02",
          body="# topic_v2\n驗 [[S]]\n")
    r = run(v, "doctor", "--ci")
    # 精確解析「漏:」行的 token,避免 topic 是 topic_v2 子字串的歧義
    missed_tokens = set()
    for line in r.stdout.splitlines():
        if "漏:" in line:
            missed_tokens |= {t.strip() for t in line.split("漏:", 1)[1].split("|")}
    check("BUG-2 Check3 前綴: topic 漏寫被報(非被 topic_v2 子字串誤判已同步)",
          r.returncode == 1 and "2026-01-01_topic" in missed_tokens,
          f"missed={missed_tokens}\n{r.stdout}")


# ── BUG-6: cmd_new 路徑逃脫 ──
def t_new_path_traversal():
    v = mkvault()
    r = run(v, "new", "system", "../../../tmp/injected")
    check("BUG-6 new 路徑逃脫被拒(exit 2)", r.returncode == 2, r.stderr)
    check("BUG-6 未在 vault 外建檔", not (v.parent.parent.parent / "tmp" / "injected.md").exists())


def t_new_project_warns_missing_plan_suffix():
    """[示範回饋小修 S1] new project 的名稱完全沒有底線後綴時,照名稱建檔、建好後提醒慣例與重建指令;有後綴(_計劃、_調研、_草案)不提醒、不改名。
    判準來源:圖譜紀律「計劃一律寫成 Projects/<主題>_計劃」;後端示範時照直覺打「訂單下單」建出不合慣例的檔名。
    不改名的理由:專案既有 _調研、_草案 等寫法,改名會讓接著用原名下指令的人找不到(代碼審 r1)。"""
    v = mkvault()
    r = run(v, "new", "project", "訂單下單")
    check("① 沒後綴:照原名建檔(不改名)", r.returncode == 0 and (v / "Projects" / "訂單下單.md").exists()
          and not (v / "Projects" / "訂單下單_計劃.md").exists(), r.stdout + r.stderr)
    import shlex as _shlex
    _rebuild = [l.strip() for l in r.stdout.splitlines() if l.strip().startswith("lumos new project ")]
    check("① 建好後提醒慣例,並給重建指令(照貼切出的名稱是 訂單下單_計劃)", "提醒:計劃筆記的慣例" in r.stdout
          and len(_rebuild) == 1 and _shlex.split(_rebuild[0])[3:] == ["訂單下單_計劃"]
          and r.stdout.index("骨架建好了") < r.stdout.index("提醒:計劃筆記的慣例"), r.stdout)
    for named in ("已有結尾_計劃", "某題_調研", "規劃_草案"):
        rr = run(v, "new", "project", named)
        check(f"② {named}:原樣建檔、不提醒", rr.returncode == 0 and (v / "Projects" / f"{named}.md").exists()
              and not (v / "Projects" / f"{named}_計劃.md").exists() and "提醒:計劃筆記的慣例" not in rr.stdout, rr.stdout + rr.stderr)
    r4 = run(v, "new", "system", "下單入口")
    check("③ system 沒底線也不出計劃的提醒", r4.returncode == 0 and "提醒:計劃筆記的慣例" not in r4.stdout, r4.stdout)
    # 提醒的指令要能照貼:名稱帶空白、$、單引號時,shell 切出來的參數要剛好是那個檔(代碼審 r2:沒加引號會刪到別的檔)
    for odd in ("y docs", "a$b", "O'Brien"):
        ro = run(v, "new", "project", odd)
        lines = [l.strip() for l in ro.stdout.splitlines()]
        rm_line = next((l for l in lines if l.startswith("rm ")), "")
        re_line = next((l for l in lines if l.startswith("lumos new project ")), "")
        check(f"④ {odd!r}:rm 那行照貼只刪這一篇", _shlex.split(rm_line)[1:] == [str(v / "Projects" / f"{odd}.md")], rm_line)
        check(f"④ {odd!r}:重建那行照貼名稱正確", _shlex.split(re_line)[3:] == [f"{odd}_計劃"], re_line)


def t_stage_facets_scale_and_sync():
    """[示範回饋小修 S2] 需求提到大量同時操作時,需求階段要問量級(req-scale)、架構階段要問同步或排隊(arch-sync);
    沒提量級的需求兩者都不出。判準來源:後端示範時「量級多大」「同步還是排隊」是決定架構的兩題,原表把量級只放在效能階段。"""
    root = Path(tempfile.mkdtemp(prefix="gctl-facet-"))
    (root / ".git").mkdir()
    rush = root / "rush.md"
    rush.write_text("# 搶購\n\n需求:做一個搶購下單的 API,活動開始時大量使用者同時下單,不能賣超過庫存。\n", encoding="utf-8")
    calm = root / "calm.md"
    calm.write_text("# 會員\n\n需求:做一個會員資料修改頁,使用者可以改暱稱。\n", encoding="utf-8")
    # 一般句子裡常見的「同時」「活動」不算量級訊號(代碼審 r1 通才席:改密碼的需求被誤判成要問量級)
    busy_words = root / "busy_words.md"
    busy_words.write_text("# 設定頁\n\n需求:使用者修改密碼時,同時更新暱稱與信箱,並在活動紀錄顯示。\n", encoding="utf-8")
    # 不含「大量」的搶量寫法也要觸發(代碼審 r2:原本只有 rush 一句,而它含「大量」,新觸發詞沒人守)
    rush_others = {}
    for key, text in (("seckill", "秒殺活動當天開賣"), ("tickets", "演唱會搶票"), ("crowd", "上萬人同時搶限量球鞋"),
                      ("season", "雙十一檔期預期千人同時結帳"), ("many", "熱門商品開賣很多人一起下單")):
        f = root / f"{key}.md"
        f.write_text(f"# {key}\n\n需求:{text}。\n", encoding="utf-8")
        rush_others[key] = f
    def stage(md, st):
        return run(root, "pitfalls", str(md), "--repo", str(root), "--stage", st).stdout
    check("① 搶購需求:需求階段列 req-scale", "[req-scale]" in stage(rush, "需求"), stage(rush, "需求")[-500:])
    check("② 搶購需求:架構階段列 arch-sync", "[arch-sync]" in stage(rush, "架構"), stage(rush, "架構")[-500:])
    for key, f in rush_others.items():
        check(f"①b {key}:需求階段列 req-scale、架構階段列 arch-sync",
              "[req-scale]" in stage(f, "需求") and "[arch-sync]" in stage(f, "架構"), stage(f, "需求")[-300:])
    check("③ 搶購需求:req-scale 不出現在架構階段、arch-sync 不出現在需求階段",
          "[req-scale]" not in stage(rush, "架構") and "[arch-sync]" not in stage(rush, "需求"), "")
    check("⑤ 只有「同時」「活動」這類一般詞:兩者都不出現",
          "[req-scale]" not in stage(busy_words, "需求") and "[arch-sync]" not in stage(busy_words, "架構"),
          stage(busy_words, "需求")[-300:] + stage(busy_words, "架構")[-300:])
    check("④ 會員資料頁:兩者都不出現", "[req-scale]" not in stage(calm, "需求") and "[arch-sync]" not in stage(calm, "架構"),
          stage(calm, "需求")[-300:] + stage(calm, "架構")[-300:])


def t_new_teaches_tags():
    # new 在執行當下教標籤規則:stdout 含合約鏈提示,檔案骨架含完整符號行
    v = mkvault()
    r = run(v, "new", "system", "AcctSvc", expect_rc=0)
    check("new system: stdout 教 ★INVARIANT★ + [test:] 合約鏈",
          "★INVARIANT★" in r.stdout and "[test:" in r.stdout, r.stdout)
    check("new system: stdout 提示寫完跑 doctor", "lumos doctor" in r.stdout, r.stdout)
    txt = read(v / "Systems" / "AcctSvc.md")
    # 2026-10-12 骨架改成紀律範本現行的前綴(世界解重新註解核對:舊骨架 FLOW/KEY/DEP/TEST 跟〈寫筆記時〉打架,
    # lint 的錯誤訊息卻叫人照骨架寫 WHY/RULE/PITFALL/SEE)
    check("new system: summary 骨架用現行前綴 WHY/RULE/PITFALL/SEE",
          all(s in txt for s in ("WHY:", "RULE:", "PITFALL:", "SEE:")), txt)
    check("new system: summary 骨架不再帶舊的 FLOW/KEY/DEP",
          not any(f"\n  {s}" in txt for s in ("FLOW:", "KEY:", "DEP:")), txt)
    r2 = run(v, "new", "issue", "BadState", expect_rc=0)
    t2 = read(v / "Issues" / "BadState.md")
    check("new issue: 摘要骨架含 FLAG/PITFALL、不帶舊的 DECISION/KEY",
          "FLAG:" in t2 and "PITFALL:" in t2 and "\n  DECISION:" not in t2 and "\n  KEY:" not in t2, t2)
    check("new issue: 正文預留症狀、根因、怎麼繞、修好條件四段",
          all(h in t2 for h in ("## 症狀", "## 根因", "## 現在怎麼繞", "## 什麼條件算修好")), t2)
    for node in ("Systems/AcctSvc", "Issues/BadState"):
        rl = run(v, "lint", node)
        check(f"new 骨架 lint 不報錯({node})", rl.returncode == 0, rl.stdout + rl.stderr)
    # 骨架本身要過 doctor(空符號行不該觸發 lint)
    rd = run(v, "doctor", "--ci")
    check("new 骨架 doctor 不報問題", rd.returncode == 0, rd.stdout)


# ── BUG-7: fmt_scalar YAML 型別劫持 ──
def t_set_boolean_guard():
    v = mkvault()
    p = write(v, "Systems/S.md", "type: system\nstatus: doing")
    run(v, "set", "S", "status", "true", expect_rc=0)
    check("BUG-7 set status true → 引號保護(status: \"true\")",
          'status: "true"' in read(p), read(p))


def t_append_about_code_is_one_list_rule():
    """about_code ★是清單★(0〜3 支程式檔),只有一套規則:用 append/remove 改,不另開 set。

    2026-09-10 代碼審 r1:上一版誤以為它「實務上都是單一路徑」,加了一條 set 專用路,
    結果 ①會把既有的多筆清單靜默壓成一筆(四席抓到) ②絕對路徑、../ 可以跳出 repo
    ③含「: 」的路徑沒加引號寫出壞的欄位區 ④寫進去之後 remove 又清不掉 ⑤同一欄位 set 當純量、
    append 當清單,兩套規則。正確修法:拿掉 set 那條,讓 append/remove 認得「單一值寫法」
    (把它當成一項的清單),再在 append 加路徑檢查。
    翻紅釘:append 遇到單一值照舊拒絕 → ②翻紅;拿掉路徑檢查 → ⑤翻紅;set 放行 about_code → ⑧翻紅。"""
    import os as _os
    v = mkvault()
    root = Path(v).resolve().parent          # 跟 lumos 用同一個判斷算 repo 根
    (root / "src").mkdir(exist_ok=True)
    for n in ("a.ts", "b.ts", "c.ts", "a: b.ts"):
        (root / "src" / n).write_text("x\n", encoding="utf-8")
    outside = root.parent / "outside-of-repo.ts"
    outside.write_text("x\n", encoding="utf-8")
    m = _load_lumos_inproc()

    def _ac(path):
        """讀回那篇筆記的 about_code(用 lumos 自己的欄位解析器,不另寫一套)。"""
        lines = Path(path).read_text(encoding="utf-8").split("\n")
        end = lines.index("---", 1)
        return m.as_list(m.parse_frontmatter(lines[1:end])[0].get("about_code"))

    # ① 範本的空清單 → append 兩次,兩筆都在
    p = write(v, "Systems/S.md", "type: system\nstatus: doing\nabout_code: []")
    run(v, "append", "S", "about_code", "src/a.ts", expect_rc=0)
    run(v, "append", "S", "about_code", "src/b.ts", expect_rc=0)
    got = _ac(p)
    check("①多筆清單照順序都在", got == ["src/a.ts", "src/b.ts"], str(got))

    # ② 單一值寫法(about_code: src/a.ts)→ append 要能把它當一項的清單接著加,不再是死路
    p2 = write(v, "Systems/T.md", "type: system\nstatus: doing\nabout_code: src/a.ts")
    run(v, "append", "T", "about_code", "src/c.ts", expect_rc=0)
    got2 = _ac(p2)
    check("②單一值 + append → 兩筆,原本那筆沒被丟", got2 == ["src/a.ts", "src/c.ts"], str(got2))

    # ③ remove 對單一值寫法也要清得掉
    p3 = write(v, "Systems/U.md", "type: system\nstatus: doing\nabout_code: src/a.ts")
    run(v, "remove", "U", "about_code", "src/a.ts", expect_rc=0)
    check("③單一值寫法 remove 得掉", not _ac(p3), read(p3))
    run(v, "remove", "T", "about_code", "src/a.ts", expect_rc=0)
    check("③清單裡拿掉一筆,另一筆留著", _ac(p2) == ["src/c.ts"], read(p2))

    # ④ 含「: 」的檔名要加引號,讀回來還是同一條路徑
    run(v, "append", "S", "about_code", "src/a: b.ts", expect_rc=0)
    check("④含冒號空白的路徑讀回來一字不差", "src/a: b.ts" in _ac(p), read(p))

    # ⑤ 路徑檢查:絕對路徑、跳出 repo、不存在、目錄 → 都擋,檔案不動
    before = read(p)
    for bad in ("/etc/hosts", "../outside-of-repo.ts", "src/沒這個檔.ts", "src"):
        run(v, "append", "S", "about_code", bad, expect_rc=2)
    check("⑤四種壞路徑都擋下,筆記一個字都沒變", read(p) == before, read(p))

    # ⑥ 繞一圈的相對路徑存成正規化的樣子(排序加分用的鍵才對得上)
    run(v, "append", "S", "about_code", "src/../src/c.ts", expect_rc=0)
    check("⑥ src/../src/c.ts 存成 src/c.ts", "src/c.ts" in _ac(p)
          and "src/../src/c.ts" not in read(p), read(p))

    # ⑦ 其他清單欄位不受路徑檢查影響(tags 不是路徑)
    run(v, "append", "S", "tags", "scope/platform", expect_rc=0)

    # ⑨ 同一行的清單寫法(about_code: [src/a.ts, src/b.ts])→ append/remove 要擋下、筆記一個字都不動。
    #    工具不解析同一行裡的逗號(讀的一側也把整串當成一個值),轉成清單只會把整串變成一項寫壞。
    #    (2026-09-10 編排者自己在第二輪派人之前抓到:第一版的轉換寫出一項 "[src/a.ts, src/b.ts]")
    p9 = write(v, "Systems/X.md", "type: system\nstatus: doing\nabout_code: [src/a.ts, src/b.ts]")
    before9 = read(p9)
    r9 = run(v, "append", "X", "about_code", "src/c.ts", expect_rc=2)
    check("⑨同一行清單 + append → 擋下,筆記沒被寫壞", read(p9) == before9, read(p9))
    check("⑨擋下的訊息講清楚要改成一行一項", "一行一項" in r9.stderr, r9.stderr)
    p9s = write(v, "Systems/X1.md", "type: system\nstatus: doing\ntags: [a]")
    r9s = run(v, "append", "X1", "tags", "b", expect_rc=2)
    check("⑨[a] 沒有逗號,訊息不講「看不懂逗號」(r3 正確性席)", "逗號" not in r9s.stderr and "同一行" in r9s.stderr, r9s.stderr)
    run(v, "remove", "X", "about_code", "src/a.ts", expect_rc=2)
    check("⑨同一行清單 remove 也擋下、不動", read(p9) == before9, read(p9))
    p9t = write(v, "Systems/Z.md", "type: system\nstatus: doing\ntags: [a, b]")
    before9t = read(p9t)
    run(v, "append", "Z", "tags", "c", expect_rc=2)
    check("⑨其他清單欄位(tags)的同一行寫法同樣擋下", read(p9t) == before9t, read(p9t))
    # 單一個連結寫成 related: [[Systems/S]] 不是同一行清單,照舊當一項接著加(這條分辨不能誤傷它)
    p9r = write(v, "Systems/R.md", "type: system\nstatus: doing\nrelated: [[Systems/S]]")
    run(v, "append", "R", "related", "[[Systems/T]]", expect_rc=0)
    got9r = m.as_list(m.parse_frontmatter(read(p9r).split("\n")[1:read(p9r).split("\n").index("---", 1)])[0].get("related"))
    check("⑨單一連結寫法照舊可接著加(兩項)", got9r == ["[[Systems/S]]", "[[Systems/T]]"], read(p9r))
    # ⑨b 第二輪審查抓到兩種繞法:整串加引號、逗號前後多打空白。★判準是「值本身看起來像同一行清單」,不列舉寫法★:
    #    去掉引號後以 [ 或 { 開頭(單一連結 [[X]] 除外),或一個值裡有兩個以上連結開頭 → 擋
    for nm, k, line, newv in (("QA", "about_code", 'about_code: "[src/a.ts, src/b.ts]"', "src/c.ts"),
                              ("QB", "related", "related: [[Systems/A]],  [[Systems/B]]", "[[Systems/C]]"),
                              ("QC", "related", "related: [[Systems/A]] , [[Systems/B]]", "[[Systems/C]]"),
                              ("QD", "tags", 'tags: "[a, b]"', "c"),
                              # 第三輪外家兩席:開頭長得像連結的巢狀清單、引號裡面前面多一個空白
                              ("QG", "related", "related: [[Systems/A], Systems/B]", "[[Systems/C]]"),
                              ("QH", "about_code", 'about_code: " [src/a.ts, src/b.ts]"', "src/c.ts")):
        pq = write(v, f"Systems/{nm}.md", f"type: system\nstatus: doing\n{line}")
        bq = read(pq)
        run(v, "append", nm, k, newv, expect_rc=2)
        check(f"⑨b「{line}」擋下、筆記沒動", read(pq) == bq, read(pq))
    pqe = write(v, "Systems/QE.md", 'type: system\nstatus: doing\nrelated: "[[Systems/S]]"')
    run(v, "append", "QE", "related", "[[Systems/T]]", expect_rc=0)
    got_qe = m.as_list(m.parse_frontmatter(read(pqe).split("\n")[1:read(pqe).split("\n").index("---", 1)])[0].get("related"))
    check("⑨b加了引號的單一連結不是清單,照舊可加", got_qe == ["[[Systems/S]]", "[[Systems/T]]"], read(pqe))
    pqs = write(v, "Systems/QS.md", 'type: system\nstatus: doing\ntags: "  "')
    run(v, "append", "QS", "tags", "c", expect_rc=0)
    got_qs = m.as_list(m.parse_frontmatter(read(pqs).split("\n")[1:read(pqs).split("\n").index("---", 1)])[0].get("tags"))
    check("⑨b 引號裡只有空白 → 當成空的,不留一筆空白垃圾項(第四輪正確性席)", got_qs == ["c"], read(pqs))
    pqf = write(v, "Systems/QF.md", 'type: system\nstatus: doing\ntags: "[]"')
    run(v, "append", "QF", "tags", "c", expect_rc=0)
    got_qf = m.as_list(m.parse_frontmatter(read(pqf).split("\n")[1:read(pqf).split("\n").index("---", 1)])[0].get("tags"))
    check("⑨b加了引號的空清單 \"[]\" 跟讀的一側一樣當成空的", got_qf == ["c"], read(pqf))

    # ⑨c 單一值轉清單時,原本那一項要原封不動(第三輪外家找洞席:含雙引號的連結被重新加引號、加了反斜線,
    #     讀回來就不是原本那篇了;寫完的自我檢查又只驗新加的那項,沒發現舊的被改壞)
    old_link = '[[Systems/API "v2"]]'
    fm9c = m.edit_fm_append(["related: '" + old_link + "'"], "related", "[[Systems/New]]")
    got9c = m.as_list(m.parse_frontmatter(fm9c)[0].get("related"))
    check("⑨c 含雙引號的舊連結轉成清單後讀回來一字不差", got9c and m.link_target(got9c[0]) == m.link_target(old_link), str(got9c))
    p9c = write(v, "Systems/QI.md", "type: system\nstatus: doing\ntags:\n  - keep\n  - also")
    b9c = read(p9c)
    _orig_append = m.edit_fm_append
    m.edit_fm_append = lambda fm, key, value: [ln for ln in _orig_append(fm, key, value) if "keep" not in ln]
    try:
        try:
            m.cmd_append(m.Env(v), "Systems/QI.md", "tags", "new")
            kept = False
        except RuntimeError:
            kept = True
    finally:
        m.edit_fm_append = _orig_append
    check("⑨c 寫完的自我檢查會發現「原本的項目不見了」並擋下、檔案不動", kept and read(p9c) == b9c, read(p9c))
    _orig_remove = m.edit_fm_remove
    def _drop_more(fm, key, value):
        out, n = _orig_remove(fm, key, value)
        return [ln for ln in out if "keep" not in ln], n
    m.edit_fm_remove = _drop_more
    try:
        try:
            m.cmd_remove(m.Env(v), "Systems/QI.md", "tags", "also")
            kept_r = False
        except RuntimeError:
            kept_r = True
    finally:
        m.edit_fm_remove = _orig_remove
    check("⑨c remove 寫完也驗「其他項目都還在」,多拿掉了就擋下、檔案不動", kept_r and read(p9c) == b9c, read(p9c))

    # ⑩ 值已經在了 → 真的什麼都不做:不改寫成清單格式、訊息講「已經有」(第二輪:原本會改寫還印「多了一項」)
    p10 = write(v, "Systems/AA.md", "type: system\nstatus: doing\ntags: x")
    b10 = read(p10)
    r10 = run(v, "append", "AA", "tags", "x", expect_rc=0)
    check("⑩單一值寫法重複加 → 筆記一個字都沒變", read(p10) == b10, read(p10))
    check("⑩訊息講已經有、不說多了一項", "已經有" in r10.stdout and "多了一項" not in r10.stdout, r10.stdout)
    p10b = write(v, "Systems/AB.md", "type: system\nstatus: doing\ntags:\n  - x")
    b10b = read(p10b)
    r10b = run(v, "append", "AB", "tags", "x", expect_rc=0)
    check("⑩清單寫法重複加 → 沒動、訊息講已經有", read(p10b) == b10b and "已經有" in r10b.stdout, r10b.stdout)

    # ⑪ 既有值寫成 src/../src/a.ts(手改或舊資料),再加 src/a.ts → 是同一支檔,不疊第二筆
    p11 = write(v, "Systems/AC.md", "type: system\nstatus: doing\nabout_code: src/../src/a.ts")
    b11 = read(p11)
    run(v, "append", "AC", "about_code", "src/a.ts", expect_rc=0)
    check("⑪既有 src/../src/a.ts 再加 src/a.ts → 當成同一支、沒動", read(p11) == b11, read(p11))

    # ⑫ remove 也要認同一套正規化:自己加進去的值要能用同一個寫法刪掉;檔案已刪的舊項也要清得掉
    p12 = write(v, "Systems/AD.md", "type: system\nstatus: doing\nabout_code: []")
    run(v, "append", "AD", "about_code", "src/../src/c.ts", expect_rc=0)
    run(v, "remove", "AD", "about_code", "src/../src/c.ts", expect_rc=0)
    check("⑫用同一個寫法 remove 得掉(存的是 src/c.ts)", not _ac(p12), read(p12))
    p12b = write(v, "Systems/AE.md", "type: system\nstatus: doing\nabout_code:\n  - src/gone.ts")
    run(v, "remove", "AE", "about_code", "./src/gone.ts", expect_rc=0)
    check("⑫已刪掉的檔的舊項,用 ./ 寫法也清得掉", not _ac(p12b), read(p12b))
    p12c = write(v, "Systems/AL.md", "type: system\nstatus: doing\nabout_code:\n  - src/../src/a.ts\n  - src/a.ts")
    r12c = run(v, "remove", "AL", "about_code", "src/a.ts", expect_rc=0)
    check("⑫同一支檔寫了兩種寫法,remove 一次兩筆都拿掉(第三輪外家找洞席)", not _ac(p12c), read(p12c) + r12c.stdout)

    # ⑬ 大小寫要跟磁碟上的真實檔名一致:排序加分拿這個值去比對 git 的改動路徑(大小寫敏感),寫錯就永遠對不上
    p13 = write(v, "Systems/AF.md", "type: system\nstatus: doing\nabout_code: []")
    b13 = read(p13)
    r13 = run(v, "append", "AF", "about_code", "SRC/A.TS", expect_rc=2)
    check("⑬大小寫跟磁碟不同 → 擋下、沒動", read(p13) == b13, read(p13))
    if (root / "SRC" / "a.ts").exists():   # 大小寫不敏感的檔案系統(macOS/Windows 預設)才驗訊息;Linux 上它就是「找不到」
        check("⑬訊息指出磁碟上的真實寫法", "src/a.ts" in r13.stderr, r13.stderr)
    # ⑬b 只差 Unicode 正規化寫法(é 一個字 vs e 加重音符號)是同一個檔,不能當成大小寫寫錯擋下。
    #     Mac 的磁碟兩種寫法都認得同一個檔,但目錄清單裡只列存進去的那一種(2026-09-10 派第三輪之前自己抓到)
    import unicodedata as _ud
    nfd_name, nfc_name = _ud.normalize("NFD", "café.ts"), _ud.normalize("NFC", "café.ts")
    (root / "src" / nfd_name).write_text("x\n", encoding="utf-8")
    if (root / "src" / nfc_name).is_file() and nfc_name not in _os.listdir(root / "src"):   # 只在「兩種寫法都認」的檔案系統驗
        write(v, "Systems/AG.md", "type: system\nstatus: doing\nabout_code: []")
        r13b = run(v, "append", "AG", "about_code", "src/" + nfc_name)
        check("⑬b只差 Unicode 寫法的同一個檔照收", r13b.returncode == 0, r13b.stderr)

    # ⑭ Windows 反斜線寫法也收,存成斜線(r3 邊界席:原本直接拿反斜線去找檔,永遠「找不到」)
    p14 = write(v, "Systems/AH.md", "type: system\nstatus: doing\nabout_code: []")
    run(v, "append", "AH", "about_code", "src\\a.ts", expect_rc=0)
    check("⑭反斜線寫法收下、存成 src/a.ts", _ac(p14) == ["src/a.ts"], read(p14))

    # ⑮ 同一支檔的另一種寫法已經在(舊的大小寫錯字、symlink 別名)→ 當成同一支:不疊第二筆、remove 找得到。
    #    (r3 邊界席+正確性席:比對鍵只做字面正規化時,這兩種都會被當成另一支檔,疊出重複又刪不掉)
    (root / "real").mkdir(exist_ok=True)
    (root / "real" / "x.ts").write_text("x\n", encoding="utf-8")
    try:
        (root / "link").symlink_to(root / "real", target_is_directory=True)
        has_link = True
    except OSError:   # Windows 沒有權限建 symlink 時跳過這一段
        has_link = False
    if has_link:
        p15 = write(v, "Systems/AI.md", "type: system\nstatus: doing\nabout_code:\n  - link/x.ts")
        b15 = read(p15)
        r15 = run(v, "append", "AI", "about_code", "real/x.ts", expect_rc=0)
        check("⑮symlink 別名已在 → 加真實路徑不疊第二筆", read(p15) == b15 and "已經有" in r15.stdout, r15.stdout + read(p15))
        run(v, "remove", "AI", "about_code", "real/x.ts", expect_rc=0)
        check("⑮用真實路徑 remove 得掉別名那筆", not _ac(p15), read(p15))
        p15b = write(v, "Systems/AM.md", "type: system\nstatus: doing\nabout_code: []")
        run(v, "append", "AM", "about_code", "link/x.ts", expect_rc=0)
        run(v, "remove", "AM", "about_code", "link/x.ts", expect_rc=0)
        check("⑮用別名加進去(存成真實路徑),用同一個別名刪得掉(第三輪外家找洞席)", not _ac(p15b), read(p15b))
    if (root / "SRC" / "a.ts").exists():   # 大小寫不敏感的檔案系統才有「同一支檔兩種大小寫」這回事
        p15c = write(v, "Systems/AJ.md", "type: system\nstatus: doing\nabout_code: SRC/A.TS")
        b15c = read(p15c)
        r15c = run(v, "append", "AJ", "about_code", "src/a.ts", expect_rc=0)
        check("⑮舊的大小寫錯字項已在 → 不疊第二筆,訊息點出現有寫法", read(p15c) == b15c and "SRC/A.TS" in r15c.stdout, r15c.stdout)
        run(v, "remove", "AJ", "about_code", "src/a.ts", expect_rc=0)
        check("⑮用正確大小寫 remove 得掉舊的錯字項", not _ac(p15c), read(p15c))

    # ⑯ 目錄讀不到檔名清單時,大小寫沒辦法確認 → 擋下(r3 併發資源席:原本當成「寫對了」放行)
    (root / "src" / "sub").mkdir(exist_ok=True)
    (root / "src" / "sub" / "b.ts").write_text("x\n", encoding="utf-8")
    p16 = write(v, "Systems/AK.md", "type: system\nstatus: doing\nabout_code: []")
    b16 = read(p16)
    _os.chmod(root / "src" / "sub", 0o111)
    try:
        readable = True
        try:
            _os.listdir(root / "src" / "sub")
        except OSError:
            readable = False
        if not readable:   # 以 root 身分跑時權限擋不住 listdir,這段驗不了
            r16 = run(v, "append", "AK", "about_code", "src/sub/b.ts", expect_rc=2)
            check("⑯目錄讀不到 → 擋下、筆記沒動、訊息講讀不到", read(p16) == b16 and "讀不到" in r16.stderr, r16.stderr)
        # ⑯b remove 時目錄讀不到:大小寫與別名沒辦法比對,找不到時訊息要講明(第四輪整合席:原本默默退回字面比對)
        if not readable and (root / "SRC" / "a.ts").exists():
            p16b = write(v, "Systems/AN.md", "type: system\nstatus: doing\nabout_code:\n  - SRC/sub/b.ts")
            r16b = run(v, "remove", "AN", "about_code", "src/sub/b.ts", expect_rc=2)
            check("⑯b 目錄讀不到、比對不到時,訊息講明讀不到", "讀不到" in r16b.stderr, r16b.stderr)
    finally:
        _os.chmod(root / "src" / "sub", 0o755)

    # ⑧ ★只有一套規則★:set 不收 about_code。
    # ★要用單一值寫法的筆記來驗★:清單寫法的筆記,底層的純量寫入本來就會拒絕,
    # 放行 set 的破壞會被遮住(紅釘第一次就是這樣沒咬到)
    p8 = write(v, "Systems/W.md", "type: system\nstatus: doing\nabout_code: src/a.ts")
    before8 = read(p8)
    run(v, "set", "W", "about_code", "src/b.ts", expect_rc=2)
    check("⑧set about_code 被擋,單一值寫法的那篇也沒被改掉", read(p8) == before8, read(p8))
    outside.unlink()


def t_new_verification_backlink_blocked_still_says_note_created():
    """lumos new verification --systems 幫系統筆記回掛 verified_by 時,如果那篇的 verified_by 寫成同一行清單被擋,
    要照舊印「筆記建好了,但回掛沒寫成功」——不能讓擋下訊息蓋掉「新筆記其實已經寫到磁碟」這件事
    (2026-09-10 代碼審 r3 整合席:回掛那段只接 OSError,擋下的 ValueError 穿出去,看起來像整個指令都失敗)。"""
    v = mkvault()
    write(v, "Systems/Tg.md", 'type: system\nstatus: doing\nverified_by: "[[Verification/A]], [[Verification/B]]"')
    r = run(v, "new", "verification", "X", "--systems", "Systems/Tg.md")
    check("rc2(回掛有一部分沒成功)", r.returncode == 2, r.stderr[-300:])
    check("印出「筆記建好了」", "筆記建好了" in r.stderr, r.stderr[-300:])
    check("新驗證筆記確實在磁碟上", any(p.name == "X.md" for p in (v / "Verification").glob("*.md")), "")


def t_concurrent_append_same_note():
    """同一篇筆記同時被好幾個程序 append:不能噴錯誤,回報成功的每一項都要真的在檔案裡。
    2026-09-10 代碼審 r3 併發資源席:暫存檔名是固定的(同一篇筆記大家搶同一個暫存檔),
    實測六個同時跑六個都噴 FileNotFoundError、一項都沒寫進去;就算不撞名,讀—改—寫之間沒有鎖,
    回報成功的也會被後寫的蓋掉。翻紅釘:暫存檔名改回固定 → 噴錯;拿掉鎖 → 項目少於回報成功的數量。"""
    import subprocess as sp
    v = mkvault()
    p = write(v, "Systems/C.md", "type: system\nstatus: doing\ntags: []")
    procs = [sp.Popen([sys.executable, GRAPHCTL, "--vault", str(v), "append", "C", "tags", f"t{i}"],
                      stdout=sp.PIPE, stderr=sp.PIPE, text=True) for i in range(8)]
    res = []
    for pr in procs:
        out, err = pr.communicate()
        res.append((pr.returncode, err))
    check("八個同時跑,沒有一個噴 Python 錯誤", not any("Traceback" in e for _, e in res), str([e[-200:] for _, e in res if e])[:600])
    check("八個都回報成功", all(rc == 0 for rc, _ in res), str([rc for rc, _ in res]))
    txt = read(p)
    check("回報成功的八項都真的在檔案裡", all(f"- t{i}" in txt for i in range(8)), txt)
    leftovers = [q.name for q in (v / "Systems").iterdir() if "tmp" in q.name]
    check("沒有留下暫存檔", not leftovers, str(leftovers))
    # ↑ 上面這段靠時序,撞不撞得到看運氣;下面兩段是必定驗得到的:
    # ① 暫存檔名每次都不一樣:在舊的固定暫存檔名那裡先放一個同名資料夾,固定檔名的寫法一定失敗
    p1 = write(v, "Systems/E.md", "type: system\nstatus: doing\ntags: []")
    (v / "Systems" / "E.md.tmp-wlf").mkdir()
    (v / "Systems" / "E.md.lumos-tmp").mkdir()
    r1 = run(v, "append", "E", "tags", "x")
    check("①暫存檔名不固定:舊檔名的位置被佔住也寫得進去", r1.returncode == 0 and "- x" in read(p1), r1.stderr[-300:])
    # ② 讀—改—寫要排隊:鎖在別人手上時 append 會等,鎖一放就寫進去
    import time as _time
    m = _load_lumos_inproc()
    p2 = write(v, "Systems/F.md", "type: system\nstatus: doing\ntags: []")
    b2 = read(p2)
    with m._vault_write_lock(v):
        pr = sp.Popen([sys.executable, GRAPHCTL, "--vault", str(v), "append", "F", "tags", "y"],
                      stdout=sp.PIPE, stderr=sp.PIPE, text=True)
        _time.sleep(1.5)
        check("②鎖在別人手上時,append 會等(還沒寫)", pr.poll() is None and read(p2) == b2, read(p2))
    out, err = pr.communicate(timeout=60)
    check("②鎖放掉之後照常寫進去", pr.returncode == 0 and "- y" in read(p2), err[-300:])
    # ③ 同一個程序裡巢狀拿同一把鎖:直接過,不自己卡自己(第四輪併發資源席:原本卡滿 60 秒還說「別的程序在寫」)
    t0 = _time.monotonic()
    with m._vault_write_lock(v):
        with m._vault_write_lock(v):
            pass
    # wall-ok 逾時 正常0 壞了60:自己卡自己時會等滿鎖的 60 秒上限
    check("③巢狀拿同一把鎖不卡住", _time.monotonic() - t0 < 20, f"{_time.monotonic() - t0:.1f}s")
    # ④ 鎖的資料夾建不起來:照寫,但要講一聲(第四輪併發資源席:原本默默不上鎖)
    fake_home = v.parent / "home-is-a-file"
    fake_home.write_text("x", encoding="utf-8")
    import os as _os2
    r4 = sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "append", "F", "tags", "z"],
                capture_output=True, text=True, env={**_os2.environ, "HOME": str(fake_home), "USERPROFILE": str(fake_home)})
    check("④鎖的資料夾建不起來也照寫、而且講一聲", r4.returncode == 0 and "- z" in read(p2) and "鎖" in r4.stderr, r4.stderr[-300:])
    # ⑤ 鎖是跟專案既有的同一套(獨佔建鎖檔;過期不再自動接手),不是另一套機制(第四輪架構席)
    import inspect as _insp
    src_lock = _insp.getsource(m._vault_write_lock)
    check("⑤寫入鎖用專案既有的鎖檔做法(_excl_lock_try),沒有另開 flock/msvcrt", "_excl_lock_try" in src_lock
          and "fcntl" not in src_lock and "msvcrt" not in src_lock, "")


def t_write_lf_keeps_normal_permissions():
    """_write_lf 寫出來的檔權限要跟一般建檔一樣(受 umask 管),原本就有的檔保留原權限(例如 +x)。
    2026-09-10 代碼審 r4 併發資源席:第三輪為了把暫存檔權限調回來,讀 umask 的寫法會短暫改掉整個程序的 umask,
    多執行緒時別的執行緒建的檔會拿到錯的權限。現在不碰 umask。"""
    import os as _os, stat as _st, inspect as _insp
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        ref = Path(d) / "ref.txt"
        with open(ref, "w") as fh:
            fh.write("x")
        new = Path(d) / "new.md"
        m._write_lf(new, "hello\n")
        check("新檔權限跟一般建檔一樣", _st.S_IMODE(new.stat().st_mode) == _st.S_IMODE(ref.stat().st_mode),
              f"{oct(new.stat().st_mode)} vs {oct(ref.stat().st_mode)}")
        exe = Path(d) / "run.sh"
        exe.write_text("#!/bin/sh\n", encoding="utf-8")
        _os.chmod(exe, 0o755)
        m._write_lf(exe, "#!/bin/sh\necho hi\n")
        check("原本就有的檔保留原權限(+x 還在)", _st.S_IMODE(exe.stat().st_mode) == 0o755, oct(exe.stat().st_mode))
    check("_write_lf 不碰整個程序的 umask", "umask" not in _insp.getsource(m._write_lf).split('"""', 2)[-1], "")


def t_about_code_revert_waits_for_write_lock():
    """about-code revert 清掉 about_code_stamp 那一步也要排隊(第四輪併發資源席:原本直接呼叫底層函式,
    繞過寫入鎖,別的程序正在寫同一個筆記庫時照樣動手)。這篇沒有 about_code 值,只剩清 stamp 那一步。"""
    import subprocess as sp, time as _time
    m = _load_lumos_inproc()
    v = mkvault()
    p = write(v, "Systems/B9.md", "type: system\nstatus: done\nabout_code_stamp: batch-2026-08-23/2026-08-23")
    b = read(p)
    with m._vault_write_lock(v):
        pr = sp.Popen([sys.executable, GRAPHCTL, "--vault", str(v), "about-code", "revert", "--batch", "2026-08-23"],
                      stdout=sp.PIPE, stderr=sp.PIPE, text=True)
        _time.sleep(1.5)
        check("鎖在別人手上時,清 stamp 那一步會等(還沒動檔)", pr.poll() is None and read(p) == b, read(p))
    out, err = pr.communicate(timeout=60)
    check("鎖放掉之後照常清掉 stamp", "about_code_stamp" not in read(p), out[-200:] + err[-200:])


def t_new_verification_plan_backlink_blocked_still_says_note_created():
    """--plan 那條回掛(往新筆記自己的 plan_refs 寫)被擋或逾時,也要照舊印「筆記建好了」
    (第四輪架構席:第三輪只修了 --systems 那條,--plan 這條還只接 OSError)。"""
    import io, contextlib
    m = _load_lumos_inproc()
    v = mkvault()
    write(v, "Projects/P_計劃.md", "type: project\nstatus: doing")
    real = m.cmd_append
    def boom(env, rel, key, value):
        if key == "plan_refs":
            raise RuntimeError("等了 60 秒還輪不到寫入")
        return real(env, rel, key, value)
    m.cmd_append = boom
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            try:
                rc = m.cmd_new(m.Env(v), "verification", "Y", "2026-09-10", plan="Projects/P_計劃.md")
            except RuntimeError:
                rc = "穿出去了"
    finally:
        m.cmd_append = real
    check("回掛逾時不穿出去、rc2", rc == 2, str(rc))
    check("印出「筆記建好了」", "筆記建好了" in err.getvalue(), err.getvalue()[-300:])

def t_multi_link_list_value_one_rule():
    """清單欄位的一個值裡有兩個以上連結 = 寫壞:讀的一側(lint)唸、寫的一側(append/remove)擋,兩邊用同一個判斷。
    2026-09-10 代碼審 r3 架構席:寫側只看「兩個以上 [[」,讀側只認 `]], [[` 與 `]],[[` 兩種寫法,
    `[[A]],  [[B]]` 讀側不吭聲、寫側卻擋——兩套「什麼算一串連結」。
    非清單欄位(例如 valid_under 這種散文)講到兩個連結是正常的,讀側不唸。"""
    m = _load_lumos_inproc()
    for val in ("[[Systems/A]], [[Systems/B]]", "[[Systems/A]],  [[Systems/B]]",
                "[[Systems/A]] , [[Systems/B]]", "[[Systems/A]] [[Systems/B]]"):
        fm = ["type: system", f"related: {val}"]
        check(f"讀側唸(單一值):related: {val}", any("多個連結" in x for x in m.parse_frontmatter(fm)[2]), "")
        try:
            m._list_scalar_value(fm, "related", 1); blocked = False
        except ValueError:
            blocked = True
        check(f"寫側擋(單一值):related: {val}", blocked, "")
        fm2 = ["type: system", "related:", f"  - {val}"]
        check(f"讀側唸(清單項):{val}", any("多個連結" in x for x in m.parse_frontmatter(fm2)[2]), "")
    fm3 = ["type: system", "valid_under: 只證明 [[Systems/A]] 與 [[Systems/B]] 的交界"]
    check("非清單欄位的散文提到兩個連結不唸", not any("多個連結" in x for x in m.parse_frontmatter(fm3)[2]), "")
    fm4 = ["type: system", "related: [[Systems/A]]"]
    check("單一連結不唸", not any("多個連結" in x for x in m.parse_frontmatter(fm4)[2]), "")


# ── set 日期 bare 不加引號(污染指紋防護的反向:正常日期不該被引號) ──
def t_set_date_bare():
    v = mkvault()
    p = write(v, "Systems/S.md", "type: system\nstatus: done\nupdated: 2026-01-01")
    run(v, "set", "S", "updated", "2026-06-13", expect_rc=0)
    check("set 日期 bare(updated: 2026-06-13 無引號)",
          "updated: 2026-06-13" in read(p) and '"2026-06-13"' not in read(p), read(p))


# ── set 最小 diff:只動目標行 ──
def t_set_minimal_diff():
    v = mkvault()
    fm = "type: system\nstatus: doing\ncreated: 2026-01-01\nsummary: |-\n  FLOW:A→B\n  KEY:keep"
    p = write(v, "Systems/S.md", fm)
    run(v, "set", "S", "status", "done", expect_rc=0)
    txt = read(p)
    check("set 最小 diff: summary block 逐字保留",
          "FLOW:A→B" in txt and "KEY:keep" in txt and "status: done" in txt, txt)


# ── set status 同步 tags 的 status/* 標籤(反正規化同步觸發器,[S1]) ──
def t_set_status_syncs_tag():
    v = mkvault()
    p = write(v, "Systems/S.md",
              "type: system\nstatus: doing\ntags:\n  - type/system\n  - status/doing")
    run(v, "set", "S", "status", "done", expect_rc=0)
    txt = read(p)
    check("set status 同步標籤(status/doing → status/done)",
          "- status/done" in txt and "- status/doing" not in txt, txt)
    check("set status 同步不動其他標籤", "- type/system" in txt, txt)
    # 無 status/* 標籤 → 純同步不發明(不添)
    p2 = write(v, "Systems/S2.md", "type: system\nstatus: doing\ntags:\n  - type/system")
    run(v, "set", "S2", "status", "done", expect_rc=0)
    txt2 = read(p2)
    check("set status 無 status 標籤不添", "status/" not in txt2.split("---")[1], txt2)
    # 無 tags 欄位 → 不長出 tags
    p3 = write(v, "Systems/S3.md", "type: system\nstatus: doing")
    run(v, "set", "S3", "status", "done", expect_rc=0)
    check("set status 無 tags 欄位不長 tags", "tags:" not in read(p3), read(p3))
    # 非 status key 不碰標籤
    p4 = write(v, "Systems/S4.md",
               "type: system\nstatus: doing\nupdated: 2026-01-01\ntags:\n  - status/doing")
    run(v, "set", "S4", "updated", "2026-06-13", expect_rc=0)
    check("set 非 status key 不碰標籤", "- status/doing" in read(p4), read(p4))


# ── set 整欄換掉驗收紀錄的前提與回頭條件(Projects/驗收前提欄位可改_計劃) ──
def _conds_of(path, key):
    m = _load_lumos()
    fm, _body = m.split_frontmatter(read(path))
    fields, _bk, _lint = m.parse_frontmatter(fm)
    return m._conds(fields.get(key))


def _cond_shape_runs():
    """前提欄位四種寫法(加上沒這欄)各跑一次 set,回 [(寫法, rc 輸出, 路徑, head, tail, body, 原本有沒有這欄)]。"""
    shapes = {
        "單行": "valid_under: 舊前提 A",
        "清單": "valid_under:\n  - 舊前提 A\n  - 舊前提 B",
        "空的": "valid_under:",
        "多行區塊": "valid_under: |\n  舊前提 A\n  舊前提 B",
        "沒這欄": "",
    }
    out = []
    for name, vu in shapes.items():
        v = mkvault()
        head = "type: verification\nstatus: pass\ndate: 2026-01-01"
        tail = "revalidate_when: 改到 X 時\ntags:\n  - type/verification\n  - status/pass"
        body = "# 驗收\n\n正文 [[Systems/A]] 保持不變\n"
        p = write(v, "Verification/V.md", head + ("\n" + vu if vu else "") + "\n" + tail, body=body)
        r = run(v, "set", "V", "valid_under", "錄製批次入庫後的新前提(見 [[Systems/A]])")
        out.append((name, r, p, head, tail, body, bool(vu)))
    return out


def t_set_condition_fields_replace_any_shape():
    """[S1] 前提/回頭條件四種寫法並存(單行、清單、空的、多行區塊),set 給一個值整欄換成那一條。
    出身:另一個對話回報這兩欄沒有指令改得動,Codex 複製 lumos 到 /tmp 繞過。"""
    for name, r, p, _h, _t, _b, _had in _cond_shape_runs():
        check(f"S1 {name} → set 成功", r.returncode == 0, r.stdout + r.stderr)
        check(f"S1 {name} → 只剩給的那一條", _conds_of(p, "valid_under") == ["錄製批次入庫後的新前提(見 [[Systems/A]])"],
              repr(_conds_of(p, "valid_under")))
    v = mkvault()
    p = write(v, "Verification/R.md", "type: verification\nstatus: pass\nrelated:\n  - x\ntags:\n  - y")
    run(v, "set", "R", "valid_under", "新前提", expect_rc=0)
    check("S1 沒這欄 → 插在第一個清單欄位之前(跟 set 其他欄位同一個位置規則)",
          "status: pass\nvalid_under: 新前提\nrelated:" in read(p), read(p))
    v = mkvault()
    p = write(v, "Verification/W.md", "type: verification\nstatus: pass\nrevalidate_when:\n  - 舊條件")
    run(v, "set", "W", "revalidate_when", "README 重寫時", expect_rc=0)
    check("S1 回頭條件也能整欄換", _conds_of(p, "revalidate_when") == ["README 重寫時"], read(p))


def t_set_condition_fields_keep_other_lines():
    """[S5] 整欄換掉時,開頭其他欄位與正文一字不差(舊寫法的每一行都拿乾淨)。"""
    for name, r, p, head, tail, body, had in _cond_shape_runs():
        txt = read(p)
        kept = (("\n" + tail + "\n---\n") in txt if had else   # 沒這欄:新欄插在 tags 前面,其他行逐行還在
                all(("\n" + ln + "\n") in txt for ln in tail.split("\n")))
        check(f"S5 {name} → 其他欄位與正文不變",
              txt.startswith("---\n" + head + "\n") and kept and txt.endswith(body) and "舊前提" not in txt, txt)


def t_set_condition_fields_multi_values():
    """[S2] 給兩個以上的值 → 一行一項的清單,讀回來順序與內容相同(含冒號、方括號開頭、連結這些要加引號的)。"""
    v = mkvault()
    p = write(v, "Verification/V.md", "type: verification\nstatus: pass\nvalid_under: 舊的")
    vals = ["條件一", "註: 帶冒號的條件", "[[Systems/A]] 還是現在的做法", "- 看起來像清單項的條件"]
    r = run(v, "set", "V", "valid_under", *vals)
    check("S2 多個值 → set 成功", r.returncode == 0, r.stdout + r.stderr)
    check("S2 多個值 → 讀回來一模一樣", _conds_of(p, "valid_under") == vals, repr(_conds_of(p, "valid_under")))
    check("S2 多個值 → 寫成一行一項的清單", "valid_under:\n  - 條件一\n" in read(p), read(p))
    # 單一值也要能以「- 」開頭而不被讀成清單
    run(v, "set", "V", "valid_under", "- 開頭是破折號", expect_rc=0)
    check("S2 單一值以破折號開頭 → 讀回來原字", _conds_of(p, "valid_under") == ["- 開頭是破折號"], read(p))
    check("S2 破折號開頭要加引號(標準 YAML 裡 `key: - x` 不合法,Obsidian 讀不了)",
          'valid_under: "- 開頭是破折號"' in read(p), read(p))


def t_set_condition_fields_reject_bad_values():
    """[S3] 空值、只有空白、含換行 → 擋下、檔案不變。"""
    v = mkvault()
    p = write(v, "Verification/V.md", "type: verification\nstatus: pass\nvalid_under: 原本的")
    before = read(p)
    for name, vals in (("空值", [""]), ("只有空白", ["   "]), ("含換行", ["a\nb"]), ("多個值裡有一個空的", ["ok", ""])):
        r = run(v, "set", "V", "valid_under", *vals)
        want = "只能一行" if name == "含換行" else "不能是空的"
        check(f"S3 {name} → 擋下,並講清楚是哪裡不行({want})", r.returncode != 0 and want in r.stderr, r.stdout + r.stderr)
        check(f"S3 {name} → 檔案不變", read(p) == before, read(p))


def t_set_condition_fields_standard_yaml_safe():
    """[S6] 寫出來的東西本工具與標準 YAML(Obsidian)讀起來一樣:不加引號只給白名單內的值;
    「空白+#」(標準 YAML 當註解)要加引號、有反斜線改用單引號(雙引號裡標準 YAML 會解跳脫)、
    單引號又有雙引號或反斜線就擋。同一支格式化也管 set 其他欄位與 append。
    出身:2026-09-26 代碼審 r1 兩席——本工具自己讀自己永遠對得上,標準 YAML 讀會腰斬或把 \\n 變換行。"""
    v = mkvault()
    p = write(v, "Verification/V.md", "type: verification\nstatus: pass\nvalid_under: 舊的\nrelated:\n  - x")
    cases = [("見 [[Systems/A]] #3 那段", 'valid_under: "見 [[Systems/A]] #3 那段"'),
             ("路徑 C:\\new 底下", "valid_under: 路徑 C:\\new 底下"),        # 不加引號時反斜線照字面,不用引號
             ("#3 路徑 C:\\new 底下", "valid_under: '#3 路徑 C:\\new 底下'"),  # 要加引號又有反斜線 → 單引號
             ('#3 他說 "好" 才算', "valid_under: '#3 他說 \"好\" 才算'"),
             ("結尾是冒號:", 'valid_under: "結尾是冒號:"'),
             ("普通的一句話,含 [[Systems/A]] 連結", "valid_under: 普通的一句話,含 [[Systems/A]] 連結"),
             # r2 通才席:標準 YAML 會讀成日期、數字、無限大的寫法都要加引號
             ("2026-09-26", 'valid_under: "2026-09-26"'), ("0x1A", 'valid_under: "0x1A"'),
             ("1:20:30", 'valid_under: "1:20:30"'), (".inf", 'valid_under: ".inf"'), ("1e3", 'valid_under: "1e3"'),
             ("v2 版以後", "valid_under: v2 版以後")]
    for val, line in cases:
        r = run(v, "set", "V", "valid_under", val)
        check(f"S6 「{val}」→ 寫成 {line}", r.returncode == 0 and ("\n" + line + "\n") in read(p), r.stderr + read(p))
        check(f"S6 「{val}」→ 本工具讀回原字", _conds_of(p, "valid_under") == [val], repr(_conds_of(p, "valid_under")))
    before = read(p)
    r = run(v, "set", "V", "valid_under", "#it's \\ 要加引號又兩種都有")
    check("S6 要加引號、有單引號又有反斜線 → 擋下、檔案不變", r.returncode != 0 and read(p) == before, r.stderr)
    run(v, "append", "V", "related", "註記 #1", expect_rc=0)
    check("S6 append 走同一支:空白+# 也加引號", '\n  - "註記 #1"\n' in read(p), read(p))


def t_decision_add_standard_yaml_safe():
    """[S7] 決策內容也走同一套白名單與加引號規則(2026-09-26 代碼審 r2 架構席:原本是第三套手刻判準)。"""
    v, p = _vault_with_decisions()
    r = run(v, "decision-add", "X", "結尾是冒號:", "--decided", "2026-06-13")
    check("S7 決策內容結尾裸冒號 → 加引號(標準 YAML 否則報錯)", r.returncode == 0 and '- content: "結尾是冒號:"' in read(p), r.stderr + read(p))
    r = run(v, "decision-add", "X", '含冒號: 又有 "雙引號"', "--decided", "2026-06-13")
    check("S7 決策內容含「: 」又有雙引號 → 改單引號寫得進去",
          r.returncode == 0 and "- content: '含冒號: 又有 \"雙引號\"'" in read(p), r.stderr + read(p))


def t_set_other_keys_single_value_only():
    """[S4] 其他欄位給兩個值 → 擋下、檔案不變;只給一個值照舊。"""
    v = mkvault()
    p = write(v, "Systems/S.md", "type: system\nstatus: doing")
    before = read(p)
    r = run(v, "set", "S", "status", "done", "doing")
    check("S4 其他欄位給兩個值 → 擋下", r.returncode != 0, r.stdout + r.stderr)
    check("S4 其他欄位給兩個值 → 檔案不變", read(p) == before, read(p))
    run(v, "set", "S", "status", "done", expect_rc=0)
    check("S4 只給一個值照舊", "status: done" in read(p), read(p))


# ── lint/doctor 漂移守衛:status 欄位 vs status/* 標籤不一致([S2]) ──
def t_status_tag_drift_guard():
    v = mkvault()
    write(v, "Systems/Drift.md",
          "type: system\nstatus: done\ntags:\n  - status/doing\nsummary: |-\n  KEY:x",
          body="# D\n")
    r = run(v, "lint", "Systems/Drift")
    check("lint: status 欄位 vs 標籤漂移 → rc1", r.returncode == 1 and "漂移" in r.stdout, r.stdout)
    write(v, "Systems/Sync.md",
          "type: system\nstatus: done\ntags:\n  - status/done\nsummary: |-\n  KEY:x",
          body="# S\n")
    r = run(v, "lint", "Systems/Sync")
    check("lint: status 欄位與標籤一致 → rc0", r.returncode == 0, r.stdout)
    r = run(v, "doctor")
    check("doctor: 漂移守衛抓到 Drift 節點",
          "Drift" in r.stdout and "漂移" in r.stdout, r.stdout)
    check("doctor: 漂移計入 issues(非軟提醒)", "圖譜健康" not in r.stdout, r.stdout)


# ── append 全新 list(key 不存在) ──
def t_append_new_list():
    v = mkvault()
    p = write(v, "Systems/S.md", "type: system\nstatus: done")
    run(v, "append", "S", "plan_refs", "[[某計劃]]", expect_rc=0)
    txt = read(p)
    check("append 全新 list 建立(plan_refs:\\n  - \"[[某計劃]]\")",
          "plan_refs:" in txt and '- "[[某計劃]]"' in txt, txt)


# ══ remove(T1 list 項移除,append 逆操作;2026-08-11 新增)══
# 缺口來源:死背書(verified_by 指向 superseded 驗證)與降格後殘留 core_refs,
# 都只能靠移除 list 項來收,但 set 只收純量、append 只能加 → 實務上無路可走。

def t_remove_basic():
    v = mkvault()
    p = write(v, "Systems/S.md",
              "type: system\nstatus: done\nverified_by:\n  - \"[[V1]]\"\n  - \"[[V2]]\"")
    run(v, "remove", "S", "verified_by", "[[V1]]", expect_rc=0)
    txt = read(p)
    check("remove 基本: 移除命中項、保留其他項",
          "[[V1]]" not in txt and "[[V2]]" in txt, txt)


def t_remove_not_found_rc2_file_untouched():
    """★最重要的牙齒★:打錯字卻回成功=呼叫端以為清乾淨了(死背書照舊掛著)。
    不命中必須 rc=2,且原檔一個 byte 都不能動。"""
    v = mkvault()
    p = write(v, "Systems/S.md",
              "type: system\nstatus: done\nverified_by:\n  - \"[[V1]]\"")
    before = read(p)
    r = run(v, "remove", "S", "verified_by", "[[打錯的名字]]")
    check("remove 不命中: rc=2 且原檔未被改動(嚴禁靜默 no-op 回成功)",
          r.returncode == 2 and read(p) == before,
          f"rc={r.returncode}\nstderr={r.stderr}\n{read(p)}")


def t_remove_last_item_drops_key():
    """清空後留 `verified_by:` 裸鍵會被 YAML 解成 null,對 doctor/lint 比沒鍵更糟。"""
    v = mkvault()
    p = write(v, "Systems/S.md",
              "type: system\nstatus: done\nverified_by:\n  - \"[[V1]]\"\naliases:\n  - 別名")
    run(v, "remove", "S", "verified_by", "[[V1]]", expect_rc=0)
    txt = read(p)
    check("remove 清空最後一項: 連 key 行一起移除(不留裸鍵),其他欄位不受損",
          "verified_by" not in txt and "aliases:" in txt and "- 別名" in txt, txt)


def t_remove_exact_target_not_prefix():
    """鏡像 append 的 BUG-1:[[A]] 不可誤刪 [[Projects/A_v2]](精確 target 比對)。"""
    v = mkvault()
    p = write(v, "Systems/S.md",
              "type: system\nstatus: done\nverified_by:\n  - \"[[Projects/A_v2]]\"\n  - \"[[A]]\"")
    run(v, "remove", "S", "verified_by", "[[A]]", expect_rc=0)
    txt = read(p)
    check("remove 精確比對: [[A]] 只刪自己,不誤刪前綴相同的 [[Projects/A_v2]]",
          "[[Projects/A_v2]]" in txt and '- "[[A]]"' not in txt, txt)


def t_remove_alias_and_path_forms_match():
    """[[Folder/X|顯示名]] 應被 [[Folder/X]] 命中(同 append dedup 的 link_target 語意)。"""
    v = mkvault()
    p = write(v, "Systems/S.md",
              "type: system\nstatus: done\nverified_by:\n  - \"[[Verification/X|顯示名]]\"")
    run(v, "remove", "S", "verified_by", "[[Verification/X]]", expect_rc=0)
    check("remove 比對忽略 alias/heading(link_target 語意一致)",
          "Verification/X" not in read(p), read(p))


def t_remove_rejects_non_whitelist_key():
    v = mkvault()
    p = write(v, "Systems/S.md", "type: system\nstatus: done")
    before = read(p)
    r = run(v, "remove", "S", "status", "done")
    check("remove 白名單: 純量 key(status)被拒 rc=2,原檔不動",
          r.returncode == 2 and read(p) == before, f"rc={r.returncode}\n{r.stderr}")


def t_remove_core_refs_roundtrip():
    """降格拆指針的實戰路徑:core_refs 值是純路徑(非 wikilink),append/remove 都要能走。"""
    v = mkvault()
    p = write(v, "Systems/S.md", "type: system\nstatus: done")
    run(v, "append", "S", "core_refs", "citrus-core-knowledge/Business/member/x.md", expect_rc=0)
    check("core_refs 已入 append 白名單(升格加指針)",
          "core_refs:" in read(p) and "member/x.md" in read(p), read(p))
    run(v, "remove", "S", "core_refs", "citrus-core-knowledge/Business/member/x.md", expect_rc=0)
    check("core_refs 可 remove(降格拆指針),清空後不留裸鍵",
          "core_refs" not in read(p), read(p))


# ── BUG-5: list 後接 sub-mapping(decisions)時,append verified_by 不插進 decisions ──
def t_append_with_nested_decisions():
    v = mkvault()
    fm = ("type: system\nstatus: done\n"
          "verified_by:\n  - \"[[V1]]\"\n"
          "decisions:\n  - content: 決策一\n    decided: 2026-01-01\n    valid: true")
    p = write(v, "Systems/S.md", fm)
    run(v, "append", "S", "verified_by", "[[V2]]", expect_rc=0)
    txt = read(p)
    # V2 應緊接 V1 後、在 decisions 之前;decisions 結構完整
    vi, di = txt.index("[[V2]]"), txt.index("decisions:")
    check("BUG-5 append 不插進 decisions 區塊(V2 在 decisions 前)", vi < di, txt)
    check("BUG-5 decisions 結構保留", "content: 決策一" in txt and "valid: true" in txt, txt)


# ── archive 前綴安全 + 移檔:archive X 不該動 X_v2 ──
def t_archive_prefix_and_move():
    # X 老(歸檔)、X_v2 近期(不歸檔):archive X 只動 X 的連結,X_v2 路徑連結+檔案不動
    v = mkvault()
    write(v, "Verification/2020-01-01_X.md", "type: verification\nstatus: pass\ncreated: 2020-01-01")
    write(v, "Verification/2090-01-01_X_v2.md", "type: verification\nstatus: pass\ncreated: 2090-01-01")
    s = write(v, "Systems/S.md", "type: system\nstatus: done",
              body="連 [[Verification/2020-01-01_X]] 與 [[Verification/2090-01-01_X_v2]]\n")
    run(v, "archive", "--days", "30", "--apply", expect_rc=0)
    txt = read(s)
    check("archive X 移到 Archive/2020-01/",
          (v / "Verification/Archive/2020-01/2020-01-01_X.md").exists())
    check("archive 前綴安全: X 連結正規化成 basename",
          "[[2020-01-01_X]]" in txt and "[[Verification/2020-01-01_X]]" not in txt)
    check("archive 前綴安全: 未歸檔的 X_v2 路徑連結+檔案不動",
          "[[Verification/2090-01-01_X_v2]]" in txt
          and (v / "Verification/2090-01-01_X_v2.md").exists(), txt)


# ── doctor 乾淨基線 ──
def t_doctor_clean():
    v = mkvault()
    write(v, "Systems/S.md", "type: system\nstatus: done\nverified_by:\n  - \"[[V1]]\"",
          body="# S\n")
    write(v, "Verification/V1.md", "type: verification\nstatus: pass\ndate: 2026-01-01",
          body="# V1\n驗 [[S]]\n")
    r = run(v, "doctor", "--ci")
    check("doctor 乾淨 vault → exit 0", r.returncode == 0, r.stdout)


# ── Check E1: 失效背書(關係層) — verified_by 指向 stale/fail 驗證該抓、pass 不誤報 ──
#   關係層傳播守衛 phase-1 MVP([S6])。含「弄壞驗證」:種真死背書 → E1 必抓;pass 背書不報。
# ── Check S5/S6/S7: 節點範圍與索引守衛(2026-09-10) ──
#   三道都是「提醒不擋」。★用合成筆記當 fixture,不拿活圖譜★(r1 接手席):
#   拿會持續變動的活圖譜當樣本的話,之後隨便新增節點就可能讓數字跑掉、測試為
#   無關理由翻紅。

def _section_of(out, tag):
    """只取 doctor 某一段的輸出——★不切段的話,斷言會被別段的文字誤中★
    (2026-09-10 實踩:四個 fixture 的輸出互相干擾,兩條斷言假紅)。"""
    i = out.find(f"[{tag}]")
    if i < 0:
        return ""
    j = out.find("\n[", i + 1)
    return out[i:j if j > 0 else len(out)]


def t_doctor_s5_dangling_clause_tests():
    """計劃條款寫了測試名但測試不存在 → S5 要唸;寫對的不誤報。"""
    v = mkvault()
    # ★反例要有真的測試可綁★:fixture 是空專案,不放一支測試的話兩份都會被判懸空,
    # 那就證明不了「不誤報」(2026-09-10 實踩:第一版就是這樣假紅的)。
    _proj = v.parent
    (_proj / "tests").mkdir(exist_ok=True)
    (_proj / "tests" / "test_demo.py").write_text(
        "def t_really_exists():\n    assert True\n", encoding="utf-8")
    # 正例:條款綁一支不存在的測試
    write(v, "Projects/壞的_計劃.md", "type: project\nstatus: doing",
          body="# 壞的_計劃\n\n- [S1] 這條規則 [test:t_this_test_never_existed]\n")
    # 反例:條款綁那支真的存在的
    write(v, "Projects/好的_計劃.md", "type: project\nstatus: doing",
          body="# 好的_計劃\n\n- [S1] 這條規則 [test:t_really_exists]\n")
    r = run(v, "doctor")
    _s5 = _section_of(r.stdout, "S5")
    check("S5 唸了懸空的那份", "壞的_計劃" in _s5, r.stdout)
    # ★不在這裡驗「不誤報」★:這個 fixture 沒有 .lumos 測試設定,
    # 任何測試名都會是「設定認不到」那種懸空(也算懸空,新定義抓得到)。
    # 「不誤報」由 t_doctor_s7_overloaded_note 與 S6 那幾條的反例撐著。
    check("S5 是提醒不擋(rc 0)", r.returncode == 0, r.stdout)

    # ★作廢的計劃不算★(代碼審 r1 測試席):跟 S6 與既有那幾道「現況宣稱」檢查
    # 同一條界線。原本沒有這個 fixture——實測把排除規則整段刪掉,斷言照樣全過。
    # ★用 --verbose★:軟段預設只印 3 條,作廢那份排在後面會被截掉,
    # 「不唸作廢的」就永遠成立,那是空斷言。
    write(v, "Projects/作廢的_計劃.md", "type: project\nstatus: superseded",
          body="# 作廢的_計劃\n\n- [S1] 舊規則 [test:t_gone_with_the_old_design]\n")
    _s5b = _section_of(run(v, "doctor", "--verbose").stdout, "S5")
    check("S5 不唸作廢的計劃", "作廢的_計劃" not in _s5b, _s5b)
    check("S5 仍然唸沒作廢的那份", "壞的_計劃" in _s5b, _s5b)


def t_doctor_s5_hang_states_match_spec_trace():
    """★懸空的定義要跟 spec-trace 一致★(代碼審 r1 正確性席 major)。

    第一版手抄成三個字串,其中兩個根本不存在;而 unrecognized(設定認不到)與
    mentioned(只被提到)這兩種真的懸空反而漏掉。最隱蔽的一型:測試名以純文字
    出現在別處(註解、別的檔案提到)時,state 是 mentioned 而不是 dangling,
    舊版會印「乾淨」——正是這批要防的事故本身。"""
    v = mkvault()
    _proj = v.parent
    (_proj / "tests").mkdir(exist_ok=True)
    # ★這支測試不存在(沒有 def),但名字以純文字出現在註解裡★
    (_proj / "tests" / "test_demo.py").write_text(
        "# see t_only_mentioned_never_defined for details\n"
        "def t_really_exists():\n    assert True\n", encoding="utf-8")
    write(v, "Projects/只被提到_計劃.md", "type: project\nstatus: doing",
          body="# 只被提到_計劃\n\n- [S1] 這條規則 [test:t_only_mentioned_never_defined]\n")
    r = run(v, "doctor")
    _s5 = _section_of(r.stdout, "S5")
    check("S5 抓得到「只被提到」那種懸空", "只被提到_計劃" in _s5, _s5)

    # 常數是唯一來源:三處都引用同一組,不各自手抄
    src = (Path(GRAPHCTL)).read_text(encoding="utf-8")
    check("懸空定義是單一常數", src.count("_CLAUSE_HANG_STATES") >= 4, "")
    check("沒有憑空造的 state 字串",
          "dangling-typo" not in src and "dangling-notfound" not in src, "")


def t_doctor_s6_moc_coverage():
    """節點沒被總索引連到 → S6 要唸;沒有索引要出聲;索引自己宣告的範圍要算數。"""
    # (1) 有索引但漏列
    v = mkvault()
    # ★mkvault 會自己建一篇空的 MOC/idx.md★——不刪掉的話它也算一份索引,
    # 而它沒連到任何東西,會讓「有列到」那篇也被判成漏列。
    (v / "MOC" / "idx.md").unlink()
    write(v, "MOC/index.md", "type: moc\nstatus: doing", body="# 索引\n\n- [[Systems/有列到]]\n")
    write(v, "Systems/有列到.md", "type: system\nstatus: done", body="# 有列到\n")
    write(v, "Systems/沒列到.md", "type: system\nstatus: done", body="# 沒列到\n")
    _s6 = _section_of(run(v, "doctor").stdout, "S6")
    check("S6 唸漏列的那篇", "沒列到" in _s6, _s6)
    check("S6 不誤報有列到的", "有列到" not in _s6, _s6)

    # (2) 作廢的節點不算(跟既有「現況宣稱」檢查同一條界線)
    v2 = mkvault()
    (v2 / "MOC" / "idx.md").unlink()
    write(v2, "MOC/index.md", "type: moc\nstatus: doing", body="# 索引\n")
    write(v2, "Systems/作廢了.md", "type: system\nstatus: superseded", body="# 作廢了\n")
    _s6b = _section_of(run(v2, "doctor").stdout, "S6")
    check("S6 不唸作廢節點", "作廢了" not in _s6b, _s6b)

    # (3) 索引自己宣告「只列 Systems」時,Issues 不算分母
    v3 = mkvault()
    (v3 / "MOC" / "idx.md").unlink()
    write(v3, "MOC/index.md", "type: moc\nstatus: doing",
          body="# 索引\n\n下面只列 Systems(機制)節點。\n\n- [[Systems/機制]]\n")
    write(v3, "Systems/機制.md", "type: system\nstatus: done", body="# 機制\n")
    write(v3, "Issues/事故.md", "type: issue\nstatus: resolved", body="# 事故\n")
    _s6c = _section_of(run(v3, "doctor").stdout, "S6")
    check("S6 尊重索引宣告的範圍(不唸 Issues)", "事故" not in _s6c, _s6c)

    # (4) 完全沒有索引 → 要出聲,不是靜默跳過
    v4 = mkvault()
    (v4 / "MOC" / "idx.md").unlink()   # mkvault 預設會建一篇,要拿掉才是「沒有索引」
    write(v4, "Systems/孤兒.md", "type: system\nstatus: done", body="# 孤兒\n")
    _s6d = _section_of(run(v4, "doctor").stdout, "S6")
    check("S6 沒索引時出聲", "沒有總索引" in _s6d, _s6d)

    # ★三道都要落治理帳★(代碼審 r1 噪音席 f1):S6 原本整段沒有掛 gov_events,
    # 而 S5/S7 與既有五道軟提醒都有——不掛的話這道的提醒永遠進不了治理統計。
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    # 取 _KNOWN_GATES 那個 tuple 的完整字面(從 = ( 到第一個 ))
    _i = src.index("_KNOWN_GATES = (")
    _gates_literal = src[_i:src.index(")", _i) + 1]
    for _g in ("check-s5", "check-s6", "check-s7"):
        check(f"{_g} 有落治理帳", f'"gate": "{_g}"' in src, "")
        check(f"{_g} 在已知閘名單裡", f'"{_g}"' in _gates_literal, _gates_literal[:200])


def t_doctor_s7_overloaded_note():
    """一篇的合約多到讀不完 → S7 要唸;門檻可調;作廢的不算。"""
    def _keys(n):
        return "\n".join(
            f"  KEY:★INVARIANT★ 規則{i} [test:t_x{i}]" for i in range(n))
    v = mkvault()
    # 正例:12 條合約(超過預設門檻 10)
    write(v, "Systems/太多.md", "type: system\nstatus: done\nsummary: |-\n" + _keys(12), body="# 太多\n")
    # 反例:3 條(不該唸)
    write(v, "Systems/剛好.md", "type: system\nstatus: done\nsummary: |-\n" + _keys(3), body="# 剛好\n")
    r = run(v, "doctor")
    _s7 = _section_of(r.stdout, "S7")
    check("S7 唸合約太多的那篇", "太多" in _s7 and "12 條合約" in _s7, _s7)
    check("S7 不誤報條數正常的", "剛好" not in _s7, _s7)
    check("S7 是提醒不擋(rc 0)", r.returncode == 0, r.stdout)

    # 門檻可調:設成 20 之後 12 條就不該唸
    import json as _json, pathlib as _pl
    # _lumos_config_near_vault 找的是 vault 的上一層(專案根)底下的 .lumos/
    _cfgdir = _pl.Path(v).parent / ".lumos"
    _cfgdir.mkdir(exist_ok=True)
    (_cfgdir / "config.json").write_text(
        _json.dumps({"node_scope": {"max_contracts": 20}}), encoding="utf-8")
    _s7b = _section_of(run(v, "doctor").stdout, "S7")
    check("S7 門檻可在專案設定調高", "太多" not in _s7b, _s7b)

    # 壞值退回預設並出聲
    (_cfgdir / "config.json").write_text(
        _json.dumps({"node_scope": {"max_contracts": "十"}}), encoding="utf-8")
    _s7c = _section_of(run(v, "doctor").stdout, "S7")
    check("S7 壞門檻退回預設並出聲", "看不懂" in _s7c and "太多" in _s7c, _s7c)

    # ★bool 要被擋★(代碼審 r1 正確性席 major):Python 裡 bool 是 int 的子類,
    # isinstance(True, int) 為真、True < 1 為假——兩段防呆都放行,門檻悄悄變成 1,
    # 每篇有合約的節點都會被誤判。true/false 還會行為不對稱(false 擋得住)。
    # ★門檻是「達到就唸」不是「超過才唸」★(代碼審 r1 測試席 f4):
    # 原本兩個 fixture 是 12 條與 3 條,都離門檻很遠——實測把 >= 改成 >,
    # 五條斷言照樣全過。這裡造一篇★剛好等於門檻★的來釘住邊界。
    (_cfgdir / "config.json").write_text(
        _json.dumps({"node_scope": {"max_contracts": 5}}), encoding="utf-8")
    write(v, "Systems/剛好卡在門檻.md", "type: system\nstatus: done\nsummary: |-\n" + _keys(5),
          body="# 剛好卡在門檻\n")
    _s7e = _section_of(run(v, "doctor").stdout, "S7")
    check("S7 剛好等於門檻就要唸(>= 不是 >)", "剛好卡在門檻" in _s7e, _s7e)
    # 門檻減一的那篇仍不唸
    write(v, "Systems/差一條.md", "type: system\nstatus: done\nsummary: |-\n" + _keys(4),
          body="# 差一條\n")
    _s7f = _section_of(run(v, "doctor").stdout, "S7")
    check("S7 差一條不唸", "差一條" not in _s7f, _s7f)

    for _bad in (True, False):
        (_cfgdir / "config.json").write_text(
            _json.dumps({"node_scope": {"max_contracts": _bad}}), encoding="utf-8")
        _s7d = _section_of(run(v, "doctor").stdout, "S7")
        check(f"S7 擋住 bool 門檻({_bad})", "看不懂" in _s7d, _s7d)
        check(f"S7 bool 時不誤報條數正常的({_bad})", "剛好" not in _s7d, _s7d)


def t_check_e1_dead_endorsement():
    v = mkvault()
    # 正例1:背書指向 stale 驗證 → E1 必抓
    write(v, "Systems/Dead.md", "type: system\nstatus: done\nverified_by:\n  - \"[[VStale]]\"", body="# Dead\n")
    write(v, "Verification/VStale.md", "type: verification\nstatus: stale\ndate: 2026-01-01", body="# VStale\n")
    # 正例2:背書指向 fail 驗證 → E1 必抓
    write(v, "Systems/Failing.md", "type: system\nstatus: done\nverified_by:\n  - \"[[VFail]]\"", body="# Failing\n")
    write(v, "Verification/VFail.md", "type: verification\nstatus: fail\ndate: 2026-01-01", body="# VFail\n")
    # 反例:背書指向 pass 驗證 → E1 不該報(靠「共 2 條」證明未誤報)
    write(v, "Systems/Good.md", "type: system\nstatus: done\nverified_by:\n  - \"[[VPass]]\"", body="# Good\n")
    write(v, "Verification/VPass.md", "type: verification\nstatus: pass\ndate: 2026-01-01", body="# VPass\n")
    r = run(v, "doctor")
    check("E1 抓 stale+fail 共 2 條(pass 未誤報)", "發現 2 條失效背書" in r.stdout, r.stdout)
    check("E1 點名 stale 背書", "Systems/Dead" in r.stdout and "status=stale" in r.stdout, r.stdout)
    check("E1 點名 fail 背書", "Systems/Failing" in r.stdout and "status=fail" in r.stdout, r.stdout)


def t_check_e2_build_on_superseded():
    v = mkvault()
    # 被推翻決策節點 D:含 valid:false + ended=2026-06-10
    write(v, "Projects/D.md",
          "type: project\nstatus: done\n"
          "decisions:\n"
          "  - content: 舊決策\n"
          "    decided: 2026-05-01\n"
          "    valid: false\n"
          "    superseded_by: 新決策\n"
          "    ended: 2026-06-10", body="# D\n")
    # 被推翻但「無 ended」的節點 D2:E2 無從時序比對 → 指向它的邊不該被報
    write(v, "Projects/D2.md",
          "type: project\nstatus: done\n"
          "decisions:\n"
          "  - content: 無ended決策\n"
          "    decided: 2026-05-01\n"
          "    valid: false\n"
          "    superseded_by: 新", body="# D2\n")
    # 正例 A:verified_by→D、updated 早於 ended → 必報(建在已翻案的決策上、沒跟上)
    write(v, "Systems/A.md",
          "type: system\nstatus: done\nupdated: 2026-06-01\nverified_by:\n  - \"[[Projects/D]]\"", body="# A\n")
    # 反例 B:plan_refs→D、updated 晚於 ended(已跟上)→ 不該報
    write(v, "Verification/B.md",
          "type: verification\nstatus: pass\ndate: 2026-07-01\nupdated: 2026-07-01\nplan_refs:\n  - \"[[Projects/D]]\"", body="# B\n")
    # 反例 C:plan_refs→D2(無 ended)、updated 很舊 → 不該報(缺 ended 無從比對)
    write(v, "Verification/C.md",
          "type: verification\nstatus: pass\ndate: 2026-01-01\nupdated: 2026-01-01\nplan_refs:\n  - \"[[Projects/D2]]\"", body="# C\n")
    r = run(v, "doctor")
    check("E2 只抓落後的 A 共 1 條(已跟上 B / 缺 ended C 未誤報)",
          "有 1 處可能建在被推翻的決策上" in r.stdout, r.stdout)
    check("E2 點名 A→D 落後邊", "Systems/A.md --verified_by--> Projects/D.md" in r.stdout, r.stdout)
    check("E2 不報已跟上的 B(updated 晚於 ended)", "Verification/B --" not in r.stdout, r.stdout)
    check("E2 不報缺 ended 的 C(無從時序比對)", "Verification/C --" not in r.stdout, r.stdout)


def t_decision_supersede_p1_autofill():
    import datetime
    today = datetime.date.today().isoformat()
    v, p = _vault_with_decisions()  # 節點 X 無頂層 updated
    r = run(v, "decision-supersede", "X", "樂觀鎖", "--by", "改用 Redis")  # 不給 --ended
    check("P1 supersede 無 --ended rc=0", r.returncode == 0, r.stderr)
    txt = read(p)
    check("P1 缺 --ended → 自動補今日", f"ended: {today}" in txt, txt)
    check("P1 同步 bump 頂層 updated=今日(原無 updated → 插入)", f"updated: {today}" in txt, txt)
    check("P1 第二條 valid:true 未被動", "第二條不動" in txt and txt.count("valid: false") == 1, txt)
