# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_042_update_dry:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_notelines_range_batches_git_calls():
    """筆記形狀擋逐提交抽「這個提交自己新寫的筆記行」時,問 git 的次數不隨提交數增加:每個提交跟上一版的改名清單與差異,
    整段各用一次批次呼叫問完(原本每個提交各開兩次 git;體檢的事後掃描一次看兩百個提交,就是四百多次)。
    批次拿到的內容要跟逐個問的一樣,而且批次問不成時退回逐個問、結果不變。
    翻紅釘:改回逐提交各問 → ①紅;批次結果少收最後一個提交、或把甲提交的差異算到乙提交 → ②③紅;
    改名不往後帶 → ④紅;批次問不成時不退回 → ⑤紅;提交重複或冒出沒問的編號還照收 → ⑥⑦紅;不驗編號形狀 → ⑧紅;改名清單只批次問第一個上一版 → ⑩紅;不查輸出結尾、不擋第一段前的雜訊、不看編號順序 → ⑪⑫⑭紅;
    沒動筆記的提交被當成批次沒問到 → ①紅。"""
    print("t_notelines_range_batches_git_calls")
    m = _load_lumos_inproc()
    vr = "docs/kg-knowledge"

    def run_range(root, base, tip):
        calls, o = [], m._lens_git

        def spy(r, *a, **k):
            calls.append(a[0])
            return o(r, *a, **k)
        m._lens_git = spy
        try:
            res = m._notelines_range_added(root, base, tip, vr, exclude_remote=False)
        finally:
            m._lens_git = o
        return len(calls), res

    def linear(n):
        root = _ns_repo()
        base = _na_head(root)
        for i in range(n):
            _ns_note(root, body="\n".join(f"第 {j} 句新寫的話" for j in range(i + 1)))
            _nh_commit(root, f"c{i}")
            # 夾一個沒動筆記的提交:它在批次的輸出裡沒有自己的一段,照樣算問過(不能因此退回逐個問)
            _nh_file(root, "src/a.py", f"x = {i}\n")
            _nh_commit(root, f"code{i}")
        return root, base, _na_head(root)
    c3, r3 = run_range(*linear(3))
    lin9 = linear(9)
    c9, r9 = run_range(*lin9)
    check("①問 git 的次數不隨提交數增加", c3 == c9, f"3 個提交 {c3} 次 / 9 個提交 {c9} 次")
    key = m.nfc(vr + "/Systems/A.md")
    check("②每個提交各自新寫的行都收到(含最後一個提交)", r9 is not None and {f"第 {j} 句新寫的話" for j in range(9)} <= r9[0].get(key, set()),
          r9 and sorted(r9[0].get(key, ())))
    check("③3 個提交那份沒有多收別的提交的行", r3 is not None and "第 3 句新寫的話" not in r3[0].get(key, set()), r3 and sorted(r3[0].get(key, ())))
    # 這段歷史夾著只改程式檔的提交:批次問也只能問圖譜資料夾底下的,不能把別的檔的差異帶進來
    check("㉑夾著只改程式檔的提交:收到的只有筆記的路徑", r9 is not None and set(r9[0]) == {key}, r9 and sorted(r9[0]))
    lin_commits = [ln.split() for ln in _nh_git(lin9[0], "rev-list", "--parents", f"{lin9[1]}..{lin9[2]}").stdout.splitlines()]
    lren, lpat = m._notelines_prefetch(lin9[0], lin_commits, vr)
    assert len(lpat) == len(lin_commits) == 18 and len(lren) == 18, (len(lpat), len(lren), len(lin_commits))   # ★前置★:每個提交都先問到了
    check("㉒先問好的兩張表,每一格都跟逐個問的位元組一樣(含只改程式檔的提交:那一格是空的)",
          all(v == m._ns_diff(lin9[0], pa, c, "--", vr) for (pa, c), v in lpat.items())
          and all(v == m._ns_git(lin9[0], "diff", *m._NS_RENAME_ARGS, pa, c, "--", vr) for (pa, c), v in lren.items())
          and sum(1 for v in lpat.values() if v == b"") == 9 and sum(1 for v in lren.values() if v == b"") == 9,
          {k: v[:60] for k, v in list(lpat.items())[:4]})
    # 複雜一點的歷史:改名、側分支合併、從第一個提交算起(沒有上一版)
    root = _ns_repo()
    base = _na_head(root)
    _ns_note(root, body="改名前寫的一句")
    _nh_commit(root, "before-rename")
    _nh_git(root, "mv", vr + "/Systems/A.md", vr + "/Systems/B.md")
    (root / vr / "Systems" / "B.md").write_text((root / vr / "Systems" / "B.md").read_text(encoding="utf-8") + "改名同一個提交加的一句\n", encoding="utf-8")
    _nh_commit(root, "rename")
    main_br = _nh_git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _nh_git(root, "checkout", "-q", "-b", "side")
    _nh_node(root, "C", body="側分支寫的一句")
    _nh_commit(root, "side")
    _nh_git(root, "checkout", "-q", main_br)
    _nh_node(root, "D", body="主線同時寫的一句")
    _nh_commit(root, "main")
    _nh_git(root, "merge", "-q", "--no-ff", "--no-verify", "-m", "merge", "side")
    tip = _na_head(root)
    cb, rb = run_range(root, base, tip)
    kb = m.nfc(vr + "/Systems/B.md")
    # 這段歷史有一個合併提交:它對第一個、第二個上一版的改名清單都該在批次裡問完,不該再有逐個問的改名清單
    solo, o_git = [], m._lens_git

    def spy_ren(r, *a, **k):
        if a and a[0] == "diff" and "--name-status" in a:
            solo.append(a)
        return o_git(r, *a, **k)
    m._lens_git = spy_ren
    try:
        r_again = m._notelines_range_added(root, base, tip, vr, exclude_remote=False)
    finally:
        m._lens_git = o_git
    check("⑩含合併提交的歷史:改名清單(對第一個、第二個上一版)都在批次裡問完,沒有逐個問的", r_again == rb and solo == [], solo)
    check("④改名前寫的行跟著帶到新檔名", rb is not None and {"改名前寫的一句", "改名同一個提交加的一句"} <= rb[0].get(kb, set()) and key not in rb[0],
          rb and {k: sorted(v) for k, v in rb[0].items()})
    o_batch = m._ns_batch_diffs
    m._ns_batch_diffs = lambda *a, **k: None
    try:
        cf, rf = run_range(root, base, tip)
        cf0, rf0 = run_range(root, None, tip)
    finally:
        m._ns_batch_diffs = o_batch
    cb0, rb0 = run_range(root, None, tip)
    check("⑤批次問不成時退回逐個問,結果一樣(含從第一個提交算起)", rb is not None and rb == rf and rb0 is not None and rb0 == rf0 and cf > cb,
          (cb, cf, rb == rf, rb0 == rf0))
    shas = [ln.split() for ln in _nh_git(root, "rev-list", "--parents", "--first-parent", f"{base}..{tip}").stdout.splitlines()]
    one = [(c[0], c[1]) for c in shas]
    args = ("--no-ext-diff", "--name-status", "-z", "-M", "--", vr)
    got = m._ns_batch_diffs(root, one, b"\0", *args)
    want = {c: _nh_git(root, "-c", "core.quotePath=false", "diff", *args[:4], pa, c, "--", vr).stdout.encode() for c, pa in one}
    check("⑥批次的每一段跟逐個問的位元組一樣(沒有差異的提交不在表裡)", got is not None and all(got.get(c, b"") == want[c] for c in want)
          and set(got) <= set(want), (got, want))
    pargs = (*m._NS_DIFF_ARGS, "--", vr)
    gotp = m._ns_batch_diffs(root, one, b"\n", "-p", *pargs)
    wantp = {c: m._ns_diff(root, pa, c, "--", vr) for c, pa in one}
    assert any(wantp.values()), wantp   # ★前置★:真的有補丁可比
    check("⑨補丁那一批也一樣:每一段跟逐個問的位元組一樣", gotp is not None and all(gotp.get(c, b"") == wantp[c] for c in wantp)
          and set(gotp) <= set(wantp), (gotp, wantp))
    check("⑦提交重複:整批不收", m._ns_batch_diffs(root, one + one[:1], b"\0", *args) is None)
    # 批次輸出的形狀對不上:直接餵假的 git 輸出(真的 git 不會這樣印,但守衛面的切段不能靠「不會發生」)
    assert len(one) >= 2, one
    (ca, pa_), (cb_, pb_) = one[0], one[1]
    ea, eb = ca.encode(), cb_.encode()
    other = b"f" * 40 if ca != "f" * 40 and cb_ != "f" * 40 else b"e" * 40

    def fake(out):
        o_ns = m._ns_git
        m._ns_git = lambda *a, **k: out
        try:
            return m._ns_batch_diffs(root, [one[0], one[1]], b"\n", "-p")
        finally:
            m._ns_git = o_ns
    check("⑪批次輸出不是以分隔字元結尾(被截斷):整批不收", fake(ea + b"\n+x") is None)
    check("⑫第一段前面沒有提交編號:整批不收", fake(b"+x\n" + ea + b"\n+y\n") is None)
    check("⑬正常兩段:各歸各的,結尾的分隔字元留著", fake(ea + b"\n+x\n" + eb + b"\n+y\n+z\n") == {ca: b"+x\n", cb_: b"+y\n+z\n"})
    check("⑭編號順序倒著來(乙的後面才冒出甲的編號):後面那行只當成乙的內容,不開新的一段",
          fake(eb + b"\n+y\n" + ea + b"\n+x\n") == {cb_: b"+y\n" + ea + b"\n+x\n"})
    check("⑮不在這批裡的完整編號只當成內容", fake(ea + b"\n" + other + b"\n") == {ca: other + b"\n"})
    check("⑯git 沒回東西(問不成):整批不收;回空的(都沒有差異):空表", fake(None) is None and fake(b"") == {})
    check("⑰只有編號行、後面沒有內容的一段:那個提交記成空的,不多出一個分隔字元", fake(ea + b"\n" + eb + b"\n+y\n") == {ca: b"", cb_: b"+y\n"})
    asked, o_ns0 = [], m._ns_git
    m._ns_git = lambda *a, **k: asked.append(a) or o_ns0(*a, **k)
    try:
        empty = m._ns_batch_diffs(root, [], b"\n", "-p")
    finally:
        m._ns_git = o_ns0
    check("⑱一組都沒有:不問 git,直接回空表", empty == {} and asked == [], (empty, asked))
    check("⑲同一個編號在自己那一段裡又出現一次:只當成內容,不重開一段把前面的蓋掉",
          fake(ea + b"\n+x\n" + ea + b"\n+y\n") == {ca: b"+x\n" + ea + b"\n+y\n"})
    # 先批次問好的那兩張表:補丁只替單一上一版的提交問(合併提交的補丁沒有人會來拿,問了是白問)
    full = [ln.split() for ln in _nh_git(root, "rev-list", "--parents", f"{base}..{tip}").stdout.splitlines()]
    merges = {c[0] for c in full if len(c) > 2}
    assert merges, full   # ★前置★:這段歷史真的有合併提交
    pren_, ppat_ = m._notelines_prefetch(root, full, vr)
    check("⑳先問好的補丁表只有單一上一版的提交;合併提交只在改名清單那張表裡(兩個上一版都有)",
          ppat_ and not any(c in merges for _pa, c in ppat_) and all(sum(1 for _pa, c in pren_ if c == mc) == 2 for mc in merges),
          (sorted(ppat_), sorted(pren_)))
    # 不是完整編號的(分支名、解碼壞掉的字、夾了換行想多塞一行的)整批不收,而且不能丟例外
    odd = [("HEAD", one[0][1]), ("\ufffd" * 40, one[0][1]), (one[0][0], one[0][1] + "\n" + one[0][0]), (one[0][0] + "0" * 24, one[0][1])]
    got = [m._ns_batch_diffs(root, [x], b"\0", *args) for x in odd]
    check("⑧編號不是 40 個十六進位字元:整批不收、不丟例外", got == [None] * len(odd), got)


def t_doctor_summary_admits_soft_reminders():
    """doctor 收尾行不得比正文樂觀(2026-09-06 全 repo 審視第二批;五個鏡頭各自撞到同一件事)。

    出身:實跑當天上面列了 5 件回訪逾期、5 份驗證引用被翻案的決策、1 張零判定的連鎖單、1 條失效
    路徑、沒接 linter,尾行仍印「✓ 圖譜健康 — 0 issues」,人和 AI 都會停在那一行。而且 9/1 起
    129 次 doctor 全部 issues=0,那幾件一件都沒被清掉。

    ★軟提醒不進 rc 是既有裁定,這裡不動它★——只要求結論行把「還有幾段沒算進來」講出來。
    計數放在 warn 與 warn_soft 的共用層:Check F 那種「沒有逐條、只有一句」的走 warn([]),
    issues 加 0,只數 warn_soft 會漏掉它。"""
    import subprocess as _sp
    root = Path(GRAPHCTL).resolve().parent.parent
    r = _sp.run([sys.executable, GRAPHCTL, "doctor"], capture_output=True, text=True, cwd=str(root))
    out = r.stdout
    check("doctor: 既有結論行 token 沒被動到(四處測試錨著)", "圖譜健康" in out or "個 issue" in out, out[-160:])
    check("doctor: 結論行帶「篇)」", "篇)" in out, out[-160:])
    import re as _re
    # ★只數分隔線之前的★:收尾那句自己也用 ⚠(跟該檔既有慣例一致),整份數會多算一
    body_out = out.split("─────")[0] if "─────" in out else out
    warn_printed = body_out.count("  ⚠ ")     # 硬問題與軟提醒印的是同一種行
    hard = _re.search(r"發現 (\d+) 個 issue", out)
    n_hard = int(hard.group(1)) if hard else 0
    tail_has = "提醒沒算進上面那個數字" in out
    check("doctor: 有軟提醒時,收尾行必須講還有幾段沒算進來",
          (warn_printed == 0) or tail_has, f"印了 {warn_printed} 段 ⚠,收尾行有交代={tail_has}")
    if tail_has:
        m = _re.search(r"另有 (\d+) 段", out)
        n_soft = int(m.group(1)) if m else -1
        # ★不能拿「所有 ⚠ 行」當軟提醒數★(代碼審 r1 通才席實測:repo 一有普通壞連結就會多一段
        # 硬 ⚠,測試會在產品沒壞的情況下翻紅)。硬問題已經算進「N 個 issue」,不該重複計。
        # 這裡只斷言關係:軟段數必須介於 0 與總 ⚠ 段數之間,且「軟 + 硬段」不超過總 ⚠ 段數。
        check("doctor: 收尾行的軟段數落在合理範圍(不重複計硬問題)",
              0 <= n_soft <= warn_printed, f"軟 {n_soft} / 總 ⚠ {warn_printed} / 硬 issue {n_hard}")
        if n_hard == 0:
            check("doctor: 沒有硬問題時,軟段數 = 印出的 ⚠ 段數(數字是算的不是手寫)",
                  n_soft == warn_printed, f"收尾說 {n_soft} / 實印 {warn_printed}")
    # 治理帳也要記得下這個數字。★不能對來源 repo 跑 doctor --ci 來驗★(r1 外家席:那會 append
    # 受版控的 docs/.governance-log.jsonl,每跑一次測試就在工作樹留一筆、帳本持續膨脹)。隔離
    # vault 也寫不出帳(寫者取不到可解析的 git HEAD 就靜默跳過)。所以退一步、★誠實標明證據層級★:
    # 這條只驗「欄位有接上」是原始碼事實,不驗執行期的值——值的正確性由上面那幾條斷言涵蓋,
    # 它們比對的是真的跑出來的畫面。
    main_src = (root / "scripts" / "lumos").read_text(encoding="utf-8")
    note_line = [l for l in main_src.splitlines() if "issues={issues}" in l]
    check("doctor: doctor-run 事件的 note 有接上 soft= 欄位(原始碼層;值的正確性由上面的畫面斷言涵蓋)",
          bool(note_line) and any("soft=" in l for l in note_line), str(note_line)[:160])
def t_autoloop_pause_only_stops_dispatch():
    """暫停派工不得把週期觀測一起關掉(2026-09-06 全 repo 審視 #4)。

    出身:2026-09-05 決定暫停派工時,開關寫在 daily-governance.sh 裡包住整支 autonomous-loop.sh,
    結果檢索考卷、情境探針、空轉提醒與 14 天升級鏈、回放週跑、backlog 每日衰減這五段一起停了
    ——而三處筆記白紙黑字寫著「便宜的日常段照跑」。★監看的東西和被監看的東西同命★:回訪到期
    的升級鏈因此沒有出口,那正是同一次審視裡「五件逾期沒人管」的上游原因。

    修法照世界解(feature toggle 只包真正要停的最小單元):開關搬進 autonomous-loop.sh、放在
    選 gap 之前;wrapper 無條件呼叫。這裡釘死那個相對位置——用位置而不是「跑一次看看」,是因為
    真跑會發 LINE、抽探針、燒配額,不適合放進單元測試。"""
    root = Path(GRAPHCTL).resolve().parent.parent
    loop = (root / "governance" / "autonomous-loop.sh").read_text(encoding="utf-8")
    wrap = (root / "governance" / "daily-governance.sh").read_text(encoding="utf-8")
    lines = loop.splitlines()
    def line_of(pat, start=0):
        return next((k for k, l in enumerate(lines) if k >= start and pat in l and not l.lstrip().startswith("#")), -1)
    # 五段週期觀測的「呼叫點」(不是函式定義):都在檔案後段、彼此相鄰
    calls = {}
    for name in ("run_exam", "run_probe", "run_nags", "run_replay"):
        k = next((i for i, l in enumerate(lines)
                  if l.strip().startswith(name + " ") or l.strip() == name
                  or (name in l and l.strip().startswith("[ -d"))), -1)
        calls[name] = k
        check(f"暫停開關: 找得到 {name} 的呼叫點", k > 0, str(k))
    decay = line_of("backlog 衰減")
    check("暫停開關: 找得到 backlog 每日衰減", decay > 0, str(decay))
    gate = next((i for i, l in enumerate(lines) if "LUMOS_AUTOLOOP_OFF" in l and l.strip().startswith("if ")), -1)
    check("暫停開關: autonomous-loop.sh 自己帶 LUMOS_AUTOLOOP_OFF 判斷", gate > 0, str(gate))
    if gate > 0:
        after = {k: v for k, v in list(calls.items()) + [("backlog衰減", decay)] if v > gate}
        check("暫停開關: ★所有週期觀測都排在開關之前(關掉派工不會連它們一起關)★", not after, str(after))
    # wrapper 那側不得再自己判一次(否則等於又把整支包起來)
    wrap_gate = [l for l in wrap.splitlines() if "LUMOS_AUTOLOOP_OFF" in l and l.strip().startswith("if ")]
    check("暫停開關: ★wrapper 不得再包一層判斷★(那正是 09-05 的錯法)", not wrap_gate, str(wrap_gate)[:120])
    check("暫停開關: wrapper 無條件呼叫 autonomous-loop.sh",
          any('"$DIR/autonomous-loop.sh"' in l and not l.lstrip().startswith("#") for l in wrap.splitlines()), "")
    # ★只釘位置會假綠★(r1 外家席):在第一個觀測之前插一行 exit 0,或把 gate 改成永遠不成立,
    # 位置斷言照樣過。這裡再加兩條:①開關之前不得有任何無條件的 exit;②gate 用的是真的環境
    # 變數判斷而不是寫死的常數。
    before = lines[:gate] if gate > 0 else []
    stray_exit = [(i + 1, l) for i, l in enumerate(before)
                  if l.strip() in ("exit 0", "exit") and not l.lstrip().startswith("#")]
    check("暫停開關: 開關之前沒有無條件的 exit(否則觀測根本走不到)", not stray_exit, str(stray_exit[:3]))
    gate_line = lines[gate] if gate > 0 else ""
    check("暫停開關: 判斷讀的是環境變數 LUMOS_AUTOLOOP_OFF(不是寫死的值)",
          "${LUMOS_AUTOLOOP_OFF" in gate_line, gate_line.strip()[:100])
    # ③ 首次執行不得立刻燒配額抽探針(r1 外家席:wrapper 改無條件之後,沒有歷史的機器會當天就抽 8 題)
    check("暫停開關: 探針對「沒有任何歷史」的機器先不抽(免得裝好當天燒配額)",
          "首次執行" in loop and "-s \"$hist\"" in loop, "")
    # ★④ gate 的身體裡必須真的離開★(r1 通才席實測:把 exit 0 拿掉、只留 if 和 log,
    #   暫停就變成什麼都不做、派工每天照跑,而上面所有位置斷言仍然全綠)
    if gate > 0:
        end = next((k for k in range(gate + 1, len(lines)) if lines[k].strip() == "fi"), -1)
        body = lines[gate + 1:end] if end > gate else []
        check("暫停開關: ★gate 的身體裡真的有離開動作★(不然暫停等於沒暫停)",
              any(l.strip() in ("exit 0", "exit", "return 0") for l in body), str([l.strip()[:40] for l in body]))
    # ★⑤ 行為面:真的跑一次,派工不得啟動★——用假的 gap 選擇器當金絲雀:只要派工段有跑到,
    #   它就會被呼叫並留下痕跡。避免真跑 claude(改 PATH 讓 claude 不可見,探針自然跳過)。
    import os as _os, subprocess as _sp, shutil as _sh, tempfile as _tf
    sand = Path(_tf.mkdtemp(prefix="gctl-autoloop-"))
    _sh.copytree(root / "governance", sand / "governance", dirs_exist_ok=True,
                 ignore=_sh.ignore_patterns("__pycache__", "logs", "review-reports", "replay", "eval", "reports"))
    (sand / "governance" / "logs").mkdir(parents=True, exist_ok=True)
    # 沒有日報的話腳本會在到達 gate 之前就結束,金絲雀會「因為根本沒跑到」而假過——
    # 補一份最小日報,讓它真的走到派工那一步(r1 通才席指出的同一種假綠,自查時撞到)
    (sand / "governance" / "reports").mkdir(parents=True, exist_ok=True)
    (sand / "governance" / "reports" / "governance-2026-01-01.json").write_text(
        '{"items": []}', encoding="utf-8")
    canary = sand / "governance" / ".dispatch-canary"
    sh = sand / "governance" / "autonomous-loop.sh"
    txt = sh.read_text(encoding="utf-8").replace(
        "SKIP_CAP=3; skip_n=0", f'touch "{canary}"\nSKIP_CAP=3; skip_n=0', 1)
    sh.write_text(txt, encoding="utf-8")
    env = dict(_os.environ, HOME=str(sand), PATH="/usr/bin:/bin", LUMOS_AUTOLOOP_OFF="1")
    r = _sp.run(["bash", str(sh), "--dry-run", "6"], cwd=str(root), env=env,
                capture_output=True, text=True, timeout=300)
    out = r.stdout + r.stderr
    # ★先確認它真的走到那一步★(不然金絲雀是「因為根本沒跑到」而過的,零鑑別力)
    check("暫停開關/行為: 腳本真的走到暫停判斷(不是提早結束)", "暫停中" in out, out[-260:])
    check("暫停開關/行為: ★OFF=1 真跑一次,派工段沒有被執行到★", not canary.exists(), out[-200:])
    # 反面:OFF=0 時派工段必須跑得到(證明金絲雀本身有鑑別力)
    env0 = dict(env, LUMOS_AUTOLOOP_OFF="0")
    _sp.run(["bash", str(sh), "--dry-run", "6"], cwd=str(root), env=env0,
            capture_output=True, text=True, timeout=300)
    check("暫停開關/行為: ★OFF=0 時派工段跑得到★(金絲雀有鑑別力,不是恆不存在)",
          canary.exists(), "canary 未出現=這條斷言本身沒有鑑別力")


def t_update_syncs_global_from_fresh_not_stale():
    """`lumos update` 同步全域 hooks 時,來源必須是★更新後★的檔(2026-09-06 全 repo 審視 #5)。

    出身:_vendor_toolchain 裡 _install_hooks_py(它同時做 core.hooksPath 與全域同步)排在
    filecmp 自癒迴圈★之前★,於是 update 會拿「更新前」的 vendored 舊副本去覆蓋整台機器的
    ~/.claude/hooks——實測把收工 hook 從 30912B 換成六月版的 15303B,訊息還印綠燈;舊版的
    settings merger 甚至會把已撤除的 hook 註冊加回去。修法:把那支拆成 _set_hooks_path(留在
    原位)與 _sync_global_from_project(搬到自癒之後)。

    這裡用反事實夾具驗:專案的 vendored hook 是舊的、來源是新的,update 完之後全域那份必須
    等於★來源★。

    ★為什麼開子行程,不用同檔既有的 in-process 路線★(r1 架構對齊席問的):這條要驗的是
    「全域同步發生在自癒之後」,而全域同步會寫 ~/.claude —— 必須靠 env 假造 HOME 隔離,
    in-process 直呼改不了子行程看到的 HOME。既有的 _mk_vendor_src/_run_vendor 是為
    「_vendor_toolchain 自己的行為」寫的,不涵蓋全域那一半。"""
    import os, subprocess as _sp, shutil
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).resolve().parent.parent
    base = _P(tempfile.mkdtemp(prefix="gctl-upd-fresh-"))
    src, proj, home = base / "src", base / "proj", base / "home"
    for d in (src / "scripts" / "hooks" / "claude", src / "docs", proj / "scripts" / "hooks" / "claude",
              proj / "docs" / "p-knowledge" / "Systems", home):
        d.mkdir(parents=True, exist_ok=True)
    for f in ("lumos", "install-graph-toolchain.sh"):
        shutil.copy2(repo / "scripts" / f, src / "scripts" / f)
    hook_rel = "scripts/hooks/claude/check-graph-sync.py"
    shutil.copy2(repo / hook_rel, src / hook_rel)
    _sp.run(["git", "init", "-q", "."], cwd=str(src))
    (proj / hook_rel).write_text("OLD-STALE-COPY\n", encoding="utf-8")
    shutil.copy2(repo / "scripts" / "lumos", proj / "scripts" / "lumos")
    _sp.run(["git", "init", "-q", "."], cwd=str(proj))
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
    env.pop("CODEX_HOME", None)
    r = _sp.run([sys.executable, "scripts/lumos", "update", "--source", str(src), "--no-pull"],
                cwd=str(proj), env=env, capture_output=True, text=True)
    glob_hook = home / ".claude" / "hooks" / "check-graph-sync.py"
    check("update: 全域 hook 有被同步出來", glob_hook.is_file(), r.stdout[-200:] + r.stderr[-200:])
    if glob_hook.is_file():
        got, want, stale = glob_hook.read_bytes(), (src / hook_rel).read_bytes(), b"OLD-STALE-COPY\n"
        check("update: ★全域 hook == 來源的新版★(不是更新前的舊副本)", got == want, f"len={len(got)} want={len(want)}")
        check("update: 全域 hook 不是那份舊副本", got != stale, "")
    check("update: 專案 vendored hook 也被自癒成新版",
          (proj / hook_rel).read_bytes() == (src / hook_rel).read_bytes(), "")


def _upd_dry_fixture(old_agents=None):
    """update --dry-run 測試共用:臨時工具來源(新範本、新 hook、本 repo 的 scripts/lumos)、
    消費專案(舊區塊、舊 hook)、隔離的家目錄。回 (src, proj, home, env, mod)。
    old_agents:None=沒有 AGENTS.md;字串=AGENTS.md 原內容(沒有區塊)。"""
    import os, subprocess as _sp, shutil
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).resolve().parent.parent
    base = _P(tempfile.mkdtemp(prefix="gctl-upd-dry-"))
    src, proj, home = base / "src", base / "proj", base / "home"
    for d in (src / "scripts" / "hooks" / "claude", src / "scripts" / "templates", proj / "scripts" / "hooks" / "claude",
              proj / "docs" / "p-knowledge" / "Systems", proj / "docs" / "p-knowledge" / "MOC", home):
        d.mkdir(parents=True, exist_ok=True)
    for f in ("lumos", "install-graph-toolchain.sh"):
        shutil.copy2(repo / "scripts" / f, src / "scripts" / f)
    hook_rel = "scripts/hooks/claude/check-graph-sync.py"
    shutil.copy2(repo / hook_rel, src / hook_rel)
    (src / "scripts" / "templates" / "graph-discipline.md").write_text("新版紀律:{{KG}}\n第二行\n", encoding="utf-8")
    _sp.run(["git", "init", "-q", "."], cwd=str(src))
    _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "add", "-A"], cwd=str(src))
    _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "src"], cwd=str(src))
    (proj / "docs" / "p-knowledge" / "MOC" / "index.md").write_text("---\ntype: moc\n---\n# i\n", encoding="utf-8")
    (proj / hook_rel).write_text("OLD-HOOK\n", encoding="utf-8")
    shutil.copy2(repo / "scripts" / "lumos", proj / "scripts" / "lumos")
    mod = _load_lumos()
    old_block = mod._CLAUDE_START_PREFIX + " -->\n舊版紀律:docs/p-knowledge/\n" + mod._CLAUDE_END
    (proj / "CLAUDE.md").write_text("# CLAUDE.md\n\n使用者規則\n\n" + old_block + "\n", encoding="utf-8")
    if old_agents is not None:
        (proj / "AGENTS.md").write_text(old_agents, encoding="utf-8")
    _sp.run(["git", "init", "-q", "."], cwd=str(proj))
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
    env.pop("CODEX_HOME", None)
    env.pop("LUMOS_HOME", None)
    return src, proj, home, env, mod


def _upd_tree(d, skip_git=True):
    """目錄底下 {相對路徑: 位元組}(不跟捷徑;skip_git 時略過 .git/)。"""
    out = {}
    for p in sorted(Path(d).rglob("*")):
        rel = p.relative_to(d).as_posix()
        if skip_git and (rel == ".git" or rel.startswith(".git/")):
            continue
        if p.is_file() and not p.is_symlink():
            out[rel] = p.read_bytes()
    return out


def _upd_run(proj, env, *args):
    import subprocess as _sp
    return _sp.run([sys.executable, "scripts/lumos", "update", *args], cwd=str(proj), env=env,
                   capture_output=True, text=True)


def t_update_dry_run_writes_nothing():
    """[update預覽規範檔變更 S1] update --dry-run:專案(不含 .git)、core.hooksPath、家目錄、工具來源提交編號全都不變。"""
    import subprocess as _sp
    src, proj, home, env, _m = _upd_dry_fixture()
    before = (_upd_tree(proj), _upd_tree(home, skip_git=False),
              _sp.run(["git", "-C", str(proj), "config", "core.hooksPath"], capture_output=True, text=True).stdout,
              _sp.run(["git", "-C", str(src), "rev-parse", "HEAD"], capture_output=True, text=True).stdout)
    r = _upd_run(proj, env, "--dry-run", "--source", str(src))
    after = (_upd_tree(proj), _upd_tree(home, skip_git=False),
             _sp.run(["git", "-C", str(proj), "config", "core.hooksPath"], capture_output=True, text=True).stdout,
             _sp.run(["git", "-C", str(src), "rev-parse", "HEAD"], capture_output=True, text=True).stdout)
    check("①前置:預覽跑完 rc0", r.returncode == 0, r.stdout[-300:] + r.stderr[-300:])
    check("①★專案檔案集合與位元組都不變(不新建 .lumos/vendored.json、docs/.gitignore)★", before[0] == after[0],
          str(sorted(set(after[0]) ^ set(before[0])))[:300])
    check("①hooks 路徑設定不變", before[2] == after[2], f"{before[2]!r} → {after[2]!r}")
    check("①★家目錄一個檔都不變(沒有同步全域 hooks)★", before[1] == after[1], str(sorted(after[1]))[:200])
    check("①工具來源提交編號不變(不拉)", before[3] == after[3], "")
    check("①開頭沿用既有預覽格式", "lumos update --dry-run(僅預演,不改動):" in r.stdout, r.stdout[:200])


def t_update_dry_run_rule_diff_matches_apply():
    """[update預覽規範檔變更 S2] 預覽算出的每個目標檔新內容,跟照它印的指令真的套用後位元組一模一樣;
    會更新、會新建、會接上三種都驗;會更新的檔印完整區塊差異。"""
    for label, agents in (("新建 AGENTS.md", None), ("接上既有 AGENTS.md", "# AGENTS\n\n我的規則\n")):
        src, proj, home, env, m = _upd_dry_fixture(old_agents=agents)
        plan = m._update_rule_plan(src, proj, "p")
        r = _upd_run(proj, env, "--dry-run", "--source", str(src))
        check(f"②[{label}] 前置:預覽 rc0", r.returncode == 0, r.stderr[-300:])
        r2 = _upd_run(proj, env, "--source", str(src), "--no-pull")
        check(f"②[{label}] 前置:真的套用 rc0", r2.returncode == 0, r2.stderr[-300:])
        for t, it in plan.items():
            got = (proj / t).read_bytes() if (proj / t).exists() else None
            want = it["new_text"].encode("utf-8") if it.get("new_text") is not None else None
            check(f"②[{label}] ★{t} 預覽算的新內容 == 套用後的位元組★", got == want,
                  f"status={it.get('status')} got={got[:120] if got else got!r} want={want[:120] if want else want!r}")
        lines = [ln.strip() for ln in r.stdout.splitlines()]
        check(f"②[{label}] ★會更新的 CLAUDE.md 印出完整區塊差異,刪與加各自一行(不黏在一起)★",
              "-舊版紀律:docs/p-knowledge/" in lines and "+新版紀律:docs/p-knowledge/" in lines and "+第二行" in lines,
              r.stdout[:600])
        if agents is None:
            check("②會新建時印出要寫入的內容", "會新建 AGENTS.md" in r.stdout and "新版紀律:docs/p-knowledge/" in r.stdout, r.stdout[:600])
        else:
            check("②會接上時印出位置與內容", "會接上 AGENTS.md" in r.stdout and "第一個 # 標題行之後" in r.stdout, r.stdout[:600])


def t_update_dry_run_lists_vendored_changes():
    """[update預覽規範檔變更 S3] 預覽列出的工具檔 == 接著真跑時「結尾自癒」補的檔。"""
    import re as _re
    src, proj, home, env, _m = _upd_dry_fixture()
    r = _upd_run(proj, env, "--dry-run", "--source", str(src))
    listed = set(_re.findall(r"^\s+(?:會換新|會新增):\s*(\S+)$", r.stdout, _re.M))
    r2 = _upd_run(proj, env, "--source", str(src), "--no-pull")
    healed = set()   # 真跑時「補齊缺的」與「換新」兩行合起來就是這次換掉的檔
    for m in _re.finditer(r"(?:補齊缺的|換新) \d+ 支工具檔 → (.+)$", r2.stdout, _re.M):
        healed |= set(x.strip() for x in m.group(1).split(","))
    check("③前置:預覽列出至少一支工具檔", bool(listed), r.stdout[:600])
    check("③★預覽清單 == 真跑自癒清單★", listed == healed, f"listed={sorted(listed)} healed={sorted(healed)}")


def t_vendor_message_first_init_vs_refill():
    """init 的工具檔訊息不能讓第一次跑的人以為安裝器壞了(Issues/init印installer漏檔讓人以為安裝出錯)。
    輸入:①全新 git repo 跑 init(專案裡一支工具檔都沒有)②既有專案:缺一支、一支內容舊,跑 update。
    預期:①說「裝入工具檔 N 支」,N = 來源有的工具檔數(fixture 來源裡在工具清單上的 3 支:lumos、一支 hook、紀律範本;安裝薄殼不在清單),不說漏、不說補齊;
    ②分開說「補齊缺的 1 支」(缺的那支)與「換新 1 支」(舊的那支),不說「裝入」。判準來源:Issue〈什麼條件算修好〉。"""
    import re as _re, subprocess as _sp
    src, proj, home, env, _m = _upd_dry_fixture()
    fresh = proj.parent / "fresh"
    fresh.mkdir()
    _sp.run(["git", "init", "-q", "."], cwd=str(fresh))
    r = _sp.run([sys.executable, str(src / "scripts" / "lumos"), "init", "--name", "fr", "--no-pull"], cwd=str(fresh),
                env=dict(env, LUMOS_HOME=str(src)), capture_output=True, text=True)
    check("★前置★ 全新 repo init rc0", r.returncode == 0, (r.stdout + r.stderr)[-600:])
    check("★前置★ 三支工具檔真的裝進去了", all((fresh / rel).is_file() for rel in
          ("scripts/lumos", "scripts/templates/graph-discipline.md", "scripts/hooks/claude/check-graph-sync.py")), str(fresh))
    check("第一次 init:說裝入工具檔 3 支", _re.search(r"裝入工具檔 3 支", r.stdout) is not None, r.stdout[-600:])
    check("第一次 init:不提 installer 漏、不說補齊", "installer 漏" not in r.stdout and "補齊" not in r.stdout, r.stdout[-600:])
    # 第一次裝、但專案自己剛好有一支同路徑的檔:照樣說裝入,另講蓋掉了哪一支(不說成補齊缺的)
    fresh2 = proj.parent / "fresh2"
    (fresh2 / "scripts" / "hooks" / "claude").mkdir(parents=True)
    (fresh2 / "scripts" / "hooks" / "claude" / "check-graph-sync.py").write_text("# 專案自己的\n", encoding="utf-8")
    _sp.run(["git", "init", "-q", "."], cwd=str(fresh2))
    rf = _sp.run([sys.executable, str(src / "scripts" / "lumos"), "init", "--name", "fr2", "--no-pull"], cwd=str(fresh2),
                 env=dict(env, LUMOS_HOME=str(src)), capture_output=True, text=True)
    check("第一次 init 撞到專案同路徑檔:說裝入工具檔 3 支、不說補齊",
          _re.search(r"裝入工具檔 3 支", rf.stdout) is not None and "補齊" not in rf.stdout, rf.stdout[-600:])
    check("第一次 init 撞到專案同路徑檔:講出蓋掉了哪一支",
          _re.search(r"其中 1 支蓋掉了專案原本的同名檔 → scripts/hooks/claude/check-graph-sync\.py$", rf.stdout, _re.M) is not None,
          rf.stdout[-600:])
    # 既有專案:proj 已有 scripts/lumos(相同)與舊 hook;缺紀律範本
    r2 = _upd_run(proj, env, "--source", str(src), "--no-pull")
    check("★前置★ 既有專案 update rc0", r2.returncode == 0, (r2.stdout + r2.stderr)[-600:])
    check("既有專案:缺的那支說補齊", _re.search(r"補齊缺的 1 支工具檔 → scripts/templates/graph-discipline\.md$", r2.stdout, _re.M) is not None,
          r2.stdout[-800:])
    check("既有專案:舊的那支說換新", _re.search(r"換新 1 支工具檔 → scripts/hooks/claude/check-graph-sync\.py$", r2.stdout, _re.M) is not None,
          r2.stdout[-800:])
    check("既有專案:不說裝入、不提 installer 漏", "裝入工具檔" not in r2.stdout and "installer 漏" not in r2.stdout, r2.stdout[-800:])


def t_update_dry_run_no_rule_change():
    """[update預覽規範檔變更 S4] 全部不變 → 「這次 update 不會改規範檔」;只差版本號 → 「只更新版本號」。"""
    src, proj, home, env, m = _upd_dry_fixture(old_agents=None)
    _upd_run(proj, env, "--source", str(src), "--no-pull")
    r = _upd_run(proj, env, "--dry-run", "--source", str(src))
    check("④套用過後再預覽:不會改規範檔", "這次 update 不會改規範檔" in r.stdout, r.stdout[:600])
    cm = proj / "CLAUDE.md"
    txt = cm.read_text(encoding="utf-8")
    start = m._START_TEMPLATE.format(version=m.LUMOS_VERSION)
    cm.write_text(txt.replace(start, m._START_TEMPLATE.format(version="0.0.0-old")), encoding="utf-8")
    r = _upd_run(proj, env, "--dry-run", "--source", str(src))
    check("④只差版本號:標「只更新版本號」,不說不會改", "只更新版本號" in r.stdout and "這次 update 不會改規範檔" not in r.stdout,
          r.stdout[:600])


def t_update_dry_run_source_repo():
    """[update預覽規範檔變更 S5] 在工具來源 repo 自身預覽:只預覽紀律區塊、不寫檔;標記壞掉回 2(跟真的套用一致)。"""
    import shutil
    src, proj, home, env, m = _upd_dry_fixture()
    (src / "docs" / "s-knowledge" / "MOC").mkdir(parents=True)
    (src / "docs" / "s-knowledge" / "MOC" / "index.md").write_text("---\ntype: moc\n---\n# i\n", encoding="utf-8")
    (src / "CLAUDE.md").write_text("# CLAUDE.md\n\n舊規則\n", encoding="utf-8")
    before = {t: (src / t).read_bytes() for t in ("CLAUDE.md",)}
    import subprocess as _sp
    r = _sp.run([sys.executable, "scripts/lumos", "update", "--dry-run", "--source", str(src)], cwd=str(src), env=env,
                capture_output=True, text=True)
    check("⑤來源 repo 預覽 rc0", r.returncode == 0, r.stdout[-300:] + r.stderr[-300:])
    check("⑤只預覽紀律區塊(沒有工具檔清單)", "會接上 CLAUDE.md" in r.stdout and "工具檔" not in r.stdout, r.stdout[:600])
    check("⑤★CLAUDE.md 不變、沒新建 AGENTS.md★", (src / "CLAUDE.md").read_bytes() == before["CLAUDE.md"]
          and not (src / "AGENTS.md").exists(), "")
    (src / "CLAUDE.md").write_text("# CLAUDE.md\n\n" + m._CLAUDE_START_PREFIX + " -->\n半壞\n", encoding="utf-8")
    r = _sp.run([sys.executable, "scripts/lumos", "update", "--dry-run", "--source", str(src)], cwd=str(src), env=env,
                capture_output=True, text=True)
    r_apply = _sp.run([sys.executable, "scripts/lumos", "update", "--source", str(src)], cwd=str(src), env=env,
                      capture_output=True, text=True)
    check("⑤★標記壞掉:預覽回 2,跟真的套用一致★", r.returncode == 2 and r_apply.returncode == 2,
          f"preview={r.returncode} apply={r_apply.returncode} {r.stdout[-200:]}")


def t_update_dry_run_edges():
    """[update預覽規範檔變更 S6] 目標檔不是 UTF-8:印「讀不了」、回 2、不崩潰;結尾套用指令帶 --source 絕對路徑與 --no-pull。"""
    src, proj, home, env, _m = _upd_dry_fixture()
    r = _upd_run(proj, env, "--dry-run", "--source", str(src))
    check("⑥★結尾的套用指令帶 --source 絕對路徑與 --no-pull★",
          f"--source {src.resolve()}" in r.stdout and "--no-pull" in r.stdout.split("套用")[-1], r.stdout[-400:])
    (proj / "CLAUDE.md").write_bytes("# CLAUDE\n\n".encode("utf-8") + "繁體".encode("big5"))
    r = _upd_run(proj, env, "--dry-run", "--source", str(src))
    check("⑥★非 UTF-8:印讀不了、回 2、不崩潰★", r.returncode == 2 and "讀不了" in r.stdout and "Traceback" not in r.stderr,
          f"rc={r.returncode} {r.stdout[-300:]} {r.stderr[-300:]}")


def t_update_unions_bookkeeping_instead_of_blocking():
    """來源 clone 只髒了工具自己寫的 append-only 帳時,update 不該被擋,也不該弄壞帳本。

    出身(2026-09-06 全 repo 審視 #5):唯讀的 `lumos show`/`context` 就會 append
    docs/.usage-log.jsonl,而那本帳是版控的。只要有人在來源 clone 裡查過一次圖譜,之後這台
    機器所有專案的 update 都被 fail-closed 擋住,逃生門寫在錯誤訊息最後一行沒人讀得到。

    ★第一版用 stash/pop,實測會在帳本裡留下 <<<<<<< 衝突標記——比原本擋住更糟★。
    改成聯集合併:本機那份讀進記憶體 → checkout 回 HEAD → pull → 把本機獨有的行補回去。
    這裡驗三件:pull 有成功、兩邊的行都在、檔案裡沒有衝突標記。

    ★為什麼開子行程★:要真的有 origin/clone/第三方推送三個 repo 才造得出「來源落後且本機
    髒」這個情境,既有的 _mk_vendor_src 撐不到(它造的是無 remote 的假來源);而且這條路會
    寫 ~/.claude,同樣要靠 env 假造 HOME 隔離。"""
    import os, subprocess as _sp, shutil
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).resolve().parent.parent
    base = _P(tempfile.mkdtemp(prefix="gctl-upd-union-"))
    origin, seed, home = base / "origin", base / "seed", base / "home"
    ident = ["-c", "user.name=t", "-c", "user.email=t@t"]
    origin.mkdir(parents=True); _sp.run(["git", "init", "-q", "--bare", "."], cwd=str(origin))
    # ★裸倉庫的 HEAD 要指到我們真的會推的分支★(2026-09-06 CI 紅):不同機器的 init.defaultBranch
    # 不一樣(本機 main、CI 預設 master)。HEAD 指到不存在的分支時,clone 出來是空工作樹、
    # 只印一行 warning 就過去了,夾具於是靜默壞掉、測試在別的地方丟 FileNotFoundError。
    _sp.run(["git", "symbolic-ref", "HEAD", "refs/heads/main"], cwd=str(origin))
    (seed / "scripts" / "hooks" / "claude").mkdir(parents=True); (seed / "docs").mkdir(parents=True)
    for f in ("lumos", "install-graph-toolchain.sh"):
        shutil.copy2(repo / "scripts" / f, seed / "scripts" / f)
    hook_rel = "scripts/hooks/claude/check-graph-sync.py"
    shutil.copy2(repo / hook_rel, seed / hook_rel)
    (seed / "docs" / ".usage-log.jsonl").write_text('{"ts":"1"}\n', encoding="utf-8")
    _sp.run(["git", "init", "-q", "-b", "main", "."], cwd=str(seed))
    _sp.run(["git", "add", "-A"], cwd=str(seed))
    _sp.run(["git"] + ident + ["commit", "-qm", "init"], cwd=str(seed))
    _sp.run(["git", "remote", "add", "origin", str(origin)], cwd=str(seed))
    _sp.run(["git", "push", "-q", "-u", "origin", "main"], cwd=str(seed))
    other = base / "other"; _sp.run(["git", "clone", "-q", str(origin), str(other)])
    # ★夾具沒建起來就大聲說★——別讓它在後面用一個 FileNotFoundError 表現(那看起來像產品壞了)
    check("update/來源髒帳: 夾具建得起來(clone 拿得到檔案)", (other / hook_rel).is_file(),
          f"clone 後缺檔:{sorted(q.name for q in other.iterdir()) if other.is_dir() else '目錄不存在'}")
    if not (other / hook_rel).is_file():
        return
    with open(other / hook_rel, "a", encoding="utf-8") as fh: fh.write("v2\n")
    with open(other / "docs" / ".usage-log.jsonl", "a", encoding="utf-8") as fh: fh.write('{"ts":"2"}\n')
    _sp.run(["git"] + ident + ["commit", "-qam", "v2"], cwd=str(other))
    _sp.run(["git", "push", "-q"], cwd=str(other))
    src = base / "src"; _sp.run(["git", "clone", "-q", str(origin), str(src)])
    with open(src / "docs" / ".usage-log.jsonl", "a", encoding="utf-8") as fh: fh.write('{"ts":"LOCAL"}\n')
    seg = src / "docs" / ".ledger" / "governance" / "20270101T000000000000Z-aaaaaaaa.jsonl"      # 來源裡還沒提交的分段帳:不擋拉取、原地留著
    seg.parent.mkdir(parents=True); seg.write_text('{"ts":"SEG"}\n', encoding="utf-8")
    proj = base / "proj"; (proj / "scripts").mkdir(parents=True)
    (proj / "docs" / "p-knowledge" / "Systems").mkdir(parents=True)
    shutil.copy2(repo / "scripts" / "lumos", proj / "scripts" / "lumos")
    _sp.run(["git", "init", "-q", "."], cwd=str(proj))
    home.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home)); env.pop("CODEX_HOME", None)
    r = _sp.run([sys.executable, "scripts/lumos", "update", "--source", str(src)],
                cwd=str(proj), env=env, capture_output=True, text=True)
    led = (src / "docs" / ".usage-log.jsonl").read_text(encoding="utf-8")
    check("update/來源髒帳: 整條 update 成功收尾(看真的 rc,不是只比字串)",
          r.returncode == 0 and "擋下:工具鏈來源拉不到最新版" not in r.stderr,
          f"rc={r.returncode} {r.stderr[-200:]}")
    check("update/來源髒帳: 還沒提交的分段帳原樣留著", seg.is_file() and seg.read_text(encoding="utf-8") == '{"ts":"SEG"}\n', "")
    check("update/來源髒帳: 本機那行沒丟", '{"ts":"LOCAL"}' in led, led[:200])
    check("update/來源髒帳: 遠端那行也拉進來了", '{"ts":"2"}' in led, led[:200])
    check("update/來源髒帳: ★帳本裡沒有衝突標記★(stash/pop 版會留)", "<<<<<<<" not in led and ">>>>>>>" not in led, led[:200])
    check("update/來源髒帳: 來源的 hook 拿到新版", "v2" in (src / hook_rel).read_text(encoding="utf-8"), "")
    check("update/來源髒帳: 全域 hook 也同步到新版(不是只有專案端)",
          "v2" in (home / ".claude" / "hooks" / "check-graph-sync.py").read_text(encoding="utf-8")
          if (home / ".claude" / "hooks" / "check-graph-sync.py").exists() else False, "")
    # ★重複行不得被吃掉★(r1 外家席):JSONL 是事件序列不是集合。再跑一次,這次本機加兩筆
    # 內容跟遠端已有的完全相同的行——正確行為是補回 2 份(遠端 1 + 本機 2 = 3 份)。
    with open(other / "docs" / ".usage-log.jsonl", "a", encoding="utf-8") as fh: fh.write('{"ts":"DUP"}\n')
    _sp.run(["git"] + ident + ["commit", "-qam", "dup"], cwd=str(other)); _sp.run(["git", "push", "-q"], cwd=str(other))
    with open(src / "docs" / ".usage-log.jsonl", "a", encoding="utf-8") as fh: fh.write('{"ts":"DUP"}\n{"ts":"DUP"}\n')
    r2 = _sp.run([sys.executable, "scripts/lumos", "update", "--source", str(src)],
                 cwd=str(proj), env=env, capture_output=True, text=True)
    led2 = (src / "docs" / ".usage-log.jsonl").read_text(encoding="utf-8")
    n_dup = led2.count('{"ts":"DUP"}')   # 先算好:f-string 大括號裡帶反斜線要 3.12,3.9 整支檔會解析失敗
    check("update/來源髒帳: ★合法的重複帳列沒被去重吃掉★(遠端 1 + 本機 2 = 3 份)",
          n_dup == 3, f"實際 {n_dup} 份;rc={r2.returncode}")


def t_prepush_blocks_uncommitted_anchor_baseline():
    """簽名檔改過沒提交就推 → 推送前的閘要擋(2026-09-06,CI 真的因此紅過一次)。

    出身:折完代碼審要推,推送前的閘擋我「把關檔改過沒簽名」,我簽了名、把改動 commit 了
    ——但只 `git add docs/`,而簽名檔在 `governance/` 底下,沒進去。
    ★推送前的閘拿「工作目錄現在的樣子」驗,所以綠;CI 拿「已經推上去的內容」驗,所以紅。★
    更糟的是 CI 的錯誤訊息叫你「再簽一次名」,再簽也沒用,因為問題是沒提交。

    這支是行為測試不是字串比對:真的搭一個 repo、真的把簽名檔弄髒、真的跑那支 hook。"""
    import subprocess, os, shutil
    if not hasattr(os, "setsid"):
        raise _SrcOnly("非 POSIX(要 os.setsid 跑 hook),這段沒驗到")
    src = Path(GRAPHCTL).resolve()
    hook_src = src.parent / "hooks" / "pre-push"
    if not hook_src.is_file():
        raise _SrcOnly("消費端沒有 pre-push(非來源 repo),這段沒驗到")

    root = Path(tempfile.mkdtemp(prefix="gctl-ppbase-"))
    (root / "scripts").mkdir()
    (root / "governance").mkdir()
    shutil.copy2(src, root / "scripts" / "lumos")
    shutil.copy2(hook_src, root / "pre-push")
    subprocess.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "t@t"], capture_output=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "t"], capture_output=True)
    # 產一份對得上的簽名檔並提交(讓第一道 anchor verify 過得去)
    subprocess.run([sys.executable, str(root / "scripts" / "lumos"), "anchor", "approve",
                    "--note", "fixture"], cwd=str(root), capture_output=True)
    base = root / "governance" / "anchor-baseline.json"
    check("prepush-baseline: fixture 真的產出簽名檔了(沒產出的話下面兩段等於沒驗)",
          base.is_file(), str(base))
    subprocess.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "init"], capture_output=True)

    def run_hook():
        return subprocess.run(["bash", str(root / "pre-push")], cwd=str(root),
                              capture_output=True, text=True, stdin=subprocess.DEVNULL)

    # ① 乾淨狀態:不該因為「簽名檔沒提交」被擋
    clean = run_hook()
    check("prepush-baseline/反面: 簽名檔已提交時不報這個錯",
          "簽名檔改過了但沒提交" not in clean.stderr, clean.stderr[-200:])

    # ② 把簽名檔弄成「改過沒提交」(加個尾空白,JSON 照樣讀得動 → 第一道 anchor verify 仍會過)
    base.write_text(base.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    dirty = run_hook()
    check("prepush-baseline: 簽名檔改過沒提交 → 擋下(rc≠0)", dirty.returncode != 0,
          f"rc={dirty.returncode} {dirty.stderr[-200:]}")
    check("prepush-baseline: 訊息講清楚是「沒提交」而不是叫人再簽一次名",
          "簽名檔改過了但沒提交" in dirty.stderr and "git add" in dirty.stderr,
          dirty.stderr[-300:])


def t_prepush_runs_both_test_files():
    """推送前的閘必須把兩支測試檔都跑過(2026-09-06 全 repo 審視;CI 因此紅過一次)。

    出身:我把派工段的暫停開關改成預設開啟,跑了關鍵字子集就推,結果 CI 紅在
    scripts/test_autonomous_loop.py(那 132 支整組驗派工行為,被暫停擋掉)。推送前的閘
    一直以來只跑 test_lumos.py,另一支只有 CI 跑——★紅在別支檔而不是你改的那支,是最難
    查的那種★。那支只要 12 秒,沒有不跑的理由。"""
    hook = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    for f in ("scripts/test_lumos.py", "scripts/test_autonomous_loop.py"):
        name = f.split("/")[-1]
        runs = [l for l in hook.splitlines()
                if name in l and "$PY" in l and not l.lstrip().startswith("#")]
        check(f"pre-push: 有真的執行 {name}", bool(runs), name)
    check("pre-push: 兩支都紅了就擋(各自有 exit 1)", hook.count("exit 1") >= 2, str(hook.count("exit 1")))


def t_no_adhoc_normalizer_in_review_reports():
    """審查卷證目錄裡不得再出現臨場正規化腳本(2026-09-06 收貨線指令化案停案後的根因修法)。

    出身:那支腳本(governance/review-reports/code-daily-wrapper-main/normalize.py)有一個
    ★讀不到任何嚴重度宣告就默默補成 clean★ 的分支——而記帳寫入端 rc2 擋的正是這件事,
    留著它等於留一把繞過閘的鑰匙;它還會把引句裡的「」換成『』,讓合法引句錨不回快照。

    ★根因不是缺工具,是派工詞自創格式★:查證指出席位吐錯格式不是模型天生行為,是派工詞
    要求的,而正確格式早就寫在 lumos-design-loop 的 templates.md 卷證規則裡。派工詞照範本
    寫,收貨正規化這件事就不存在——所以這裡直接禁止那個模式,而不是把它收成指令
    (收成指令的設計走過完整設計審,五席一輪打穿,已停案)。"""
    root = Path(GRAPHCTL).resolve().parent.parent
    # ★掃檔案系統不是只掃版控★(r1 架構對齊席):同檔既有同類守衛(t_metric_criteria_drift_guard)
    # 用 rglob 走真實檔案;改用 git ls-files 會只認已追蹤的檔,一支還沒 add 的臨場腳本要等到
    # 真的入版控才擋得到——而「寫下去當下就該擋」才是這條守衛的意思。
    # ★不靠檔名關鍵字★(r1 外家席:改叫 clean.py / convert.py 就繞過,而 normalize_measurements.py
    # 這種正當名字又被誤傷)。改成「卷證目錄裡不該有任何可執行腳本」——卷證是證據不是程式,
    # 要跑的東西應該在 scripts/ 底下受測試與審查管;這條同時把命名繞法整個關掉。
    rr = root / "governance" / "review-reports"
    exts = (".py", ".sh", ".js", ".rb", ".pl")
    bad = [str(q.relative_to(root)) for q in (rr.rglob("*") if rr.is_dir() else [])
           if q.is_file() and q.suffix.lower() in exts and "__pycache__" not in q.parts]
    check("卷證目錄不得有任何腳本(卷證是證據不是程式;派工詞照範本寫就不需要臨場正規化)", not bad, str(bad))
    # 同時釘住:code-loop skill 必須指向格式的單一來源,不要自己再寫一份
    sk = _skill_doc_text(root, "skills/lumos-code-loop/SKILL.md")
    check("code-loop skill 指向席報告格式的單一來源(templates.md 卷證規則)",
          "templates.md" in sk and "卷證規則" in sk, "")
    check("code-loop skill 明寫引句內不要再包同型括號(巢狀會被收貨截斷)",
          "巢狀" in sk, "")


def t_skill_single_source_not_duplicated():
    """宣稱「單源見某某」的頁面,不得又把那段內容自己抄一份(2026-09-06 全 repo 審視 #15)。

    出身:兩份 SKILL.md 都寫著 Codex 對照單源=templates.md,卻又各抄一整段同樣的版本事實
    (哪個版本選得中自訂席、哪個忽略、別信設定檔的沙盒欄)——說是單源,實際三份,提交記錄
    裡就有一次「三處統一」的同步。★Codex 版本行為一變就要改三處★,正是散文載規則會漂的老問題。

    守衛用「版本號」當代理指標:那幾段的識別特徵就是帶具體版本號。有單源指標的頁面出現
    版本號,幾乎必然是又把單源的內容抄回來了。"""
    import re as _re
    root = Path(GRAPHCTL).resolve().parent.parent
    # ★r1 訂正★:初版寫死 `0\.1\d{2}\.\d+`,只認 Codex 現在的 0.1XX.Y——版本一過 0.199 這條守衛
    # 就靜默失效,而要求單源檔必須命中的反面斷言會同時假紅。放寬成任意 x.y.z 又會誤中別的數字,
    # 所以改成鎖「同一行既有版本號、又在講 Codex」:被抄的那段內容本來就長這樣,不靠版本形狀猜。
    ver = _re.compile(r"\b\d+\.\d+\.\d+\b")
    def _codex_version_lines(txt):
        return [ln.strip()[:80] for ln in txt.splitlines()
                if ver.search(ln) and ("codex" in ln.lower() or "Codex" in ln)]
    src_note = ("單源見", "單源=", "不在此複述", "唯一來源", "單一來源")
    # ★r1 折入(兩家適配)★:原本只掃 skills/**/SKILL.md。skills 兩家共用(裝進
    # ~/.claude/skills 與 ~/.agents/skills 的同一份來源,見 t_codex_skills_shared_dir),
    # 所以那部分兩家都吃得到;但 **Codex 另外讀 repo 根的 AGENTS.md**(有 AGENTS.override.md
    # 就只讀它),Claude 讀 CLAUDE.md——版本事實抄進這兩個入口檔,一樣會漂,而守衛看不到。
    targets = sorted((root / "skills").rglob("SKILL.md"))
    targets += [root / n for n in ("AGENTS.md", "AGENTS.override.md", "CLAUDE.md")]
    offenders = []
    for f in targets:
        if not f.is_file():
            continue
        txt = f.read_text(encoding="utf-8")
        if any(k in txt for k in src_note):
            for ln in _codex_version_lines(txt):
                offenders.append(f"{f.relative_to(root)}: {ln}")
    check("單源紀律: 宣稱單源的頭版不得再抄一份 Codex 版本事實", not offenders, str(offenders))
    # 反面:單源本身當然要留著那段(它就是那一份)
    tpl = root / "skills" / "lumos-design-loop" / "templates.md"
    check("單源紀律/反面: 單源檔本身留著 Codex 版本事實(不是把它也刪了)",
          tpl.is_file() and bool(_codex_version_lines(tpl.read_text(encoding="utf-8"))), str(tpl))
    # 反面②:兩家入口檔要真的在掃描範圍內(不是因為檔名寫錯、掃了個不存在的檔而假綠)
    scanned = [f for f in targets if f.is_file()]
    for _entry in ("AGENTS.md", "CLAUDE.md"):
        check(f"單源紀律/反面: {_entry}(Codex/Claude 的入口檔)有被掃到",
              (root / _entry) in scanned, f"{_entry} 不在掃描清單")
    # 反面③:把一行 Codex 版本事實塞進入口檔的副本,掃描器要抓得到
    _fake = "# X\n本檔只指路、單一來源在別處\ncodex-cli 0.153.2 選得中自訂席\n"
    check("單源紀律/反面: 版本事實抄進入口檔會被抓到",
          bool(_codex_version_lines(_fake)) and any(k in _fake for k in src_note), _fake)


def t_no_zero_assertion_return_paths():
    """測試不准有「一條斷言都沒跑就 return」的分支(2026-09-06 代碼審 r1)。

    出身:同批才加了「跑完零斷言=判紅」的 runner 規則,我當時用人工盤點宣稱「全套零命中,
    既有測試沒有這型」——錯的。那次是在 POSIX 機器上跑,五處 `print("- skip(非 POSIX)"); return`
    根本走不到,於是掃不出來;三席代碼審獨立指出同一件事。真在 Windows 上跑,那五支會被自己
    新加的守衛判紅,而它們本來就是合法跳過。

    ★所以盤點改成機械做★:靜態掃每支 t_ 函式,任何 return 之前一個 check() 都沒有的,一律要求
    改走 raise _SrcOnly(跳過通道會被 runner 記成 skip,零斷言判紅只咬真的忘了斷言的)。"""
    import ast as _ast
    src = _suite_text()

    def _calls_check(node):
        return any(isinstance(x, _ast.Call) and isinstance(x.func, _ast.Name) and x.func.id == "check"
                   for x in _ast.walk(node))

    bad = []
    for fn in _ast.parse(src).body:
        if not (isinstance(fn, _ast.FunctionDef) and fn.name.startswith("t_")):
            continue
        seen = {"v": False}

        def walk(body):
            for st in body:
                if isinstance(st, _ast.Return):
                    if not seen["v"]:
                        bad.append(f"{fn.name}:{st.lineno}")
                    continue
                if isinstance(st, _ast.Raise):
                    continue
                if isinstance(st, (_ast.If, _ast.For, _ast.While, _ast.With, _ast.Try)):
                    for fld in ("test", "iter"):
                        v = getattr(st, fld, None)
                        if v is not None and _calls_check(v):
                            seen["v"] = True
                    for nm in ("body", "orelse", "finalbody"):
                        walk(getattr(st, nm, []) or [])
                    for h in getattr(st, "handlers", []) or []:
                        walk(h.body)
                    continue
                if _calls_check(st):
                    seen["v"] = True

        walk(fn.body)

    check("零斷言分支: 沒有測試會在一條斷言都沒跑的情況下 return(該跳過的請 raise _SrcOnly)",
          not bad, f"{len(bad)} 處:{bad[:8]}")

    # 反面:掃描器本身要抓得到——手搭一支零斷言 return 的假測試,必須被列出來
    fake = "def t_fake_zero():\n    if 1:\n        return\n    check('x', True)\n"
    fake_bad = []
    for fn in _ast.parse(fake).body:
        seen2 = {"v": False}
        for st in fn.body:
            if isinstance(st, _ast.If):
                for sub in st.body:
                    if isinstance(sub, _ast.Return) and not seen2["v"]:
                        fake_bad.append(fn.name)
    check("零斷言分支/反面: 掃描器抓得到刻意搭的零斷言 return", fake_bad == ["t_fake_zero"], str(fake_bad))


def t_lint_warns_unknown_frontmatter_key():
    """開頭欄位鍵打錯要出聲(2026-09-06 全 repo 審視 #16)。

    出身:打成 valid_unde / verifed_by,lint 一句話都不說、doctor 也看不到,那個欄位等於沒寫
    ——而它可能是承載回頭條件或驗證關聯的欄位。★只給軟提醒不升 error★:工具對未知欄位的
    立場是前向相容,升 error 會讓別人的 vault 每次 lint 都被嘮叨;清單可用 .lumos/config.json
    的 extra_frontmatter_keys 擴充。

    ★量錯兩次才對的教訓★:我先用「同行為空」數出 78 篇缺回頭條件,實際那是 YAML 清單寫法、
    值在下一行;正確數字是 0 篇空值、7 篇連鍵都沒有。合成席原本說的 12 篇也不對。
    數 frontmatter 一定要把區塊式寫法算進去。"""
    import json, subprocess as _sp
    from pathlib import Path as _P
    base = _P(tempfile.mkdtemp(prefix="gctl-fmkey-"))
    kg = base / "docs" / "fm-knowledge" / "Systems"
    kg.mkdir(parents=True)
    (kg / "a.md").write_text(
        "---\ntype: system\nstatus: done\ncreated: 2026-09-06\nupdated: 2026-09-06\n"
        "aliases: []\nvalid_unde: 打錯一個字\nverifed_by: 也打錯\n"
        "tags:\n  - type/system\n  - status/done\nsummary: |-\n  KEY:測試用\n---\n# a\n",
        encoding="utf-8")
    def run():
        return _sp.run([sys.executable, GRAPHCTL, "--vault", str(base / "docs" / "fm-knowledge"),
                        "lint", "Systems/a"], capture_output=True, text=True, cwd=str(base)).stdout
    out = run()
    check("未知鍵: 打錯的鍵會被唸出來", "valid_unde" in out and "verifed_by" in out, out[-200:])
    check("未知鍵: 有近名提示(不是只說不認得)", "valid_under" in out and "verified_by" in out, out[-200:])
    check("未知鍵: ★只算 warning 不算 error★(前向相容立場)",
          "2 warning" in out or "warning" in out, out[-120:])
    # 可擴充:設定檔列進去就不再唸
    (base / ".lumos").mkdir(exist_ok=True)
    (base / ".lumos" / "config.json").write_text(
        json.dumps({"extra_frontmatter_keys": ["valid_unde", "verifed_by"]}), encoding="utf-8")
    out2 = run()
    check("未知鍵: ★設定檔可擴充★(別的 vault 有自己的欄位,不該被嘮叨)",
          "valid_unde" not in out2, out2[-200:])
    # 反面:正常節點不得被誤唸
    (kg / "b.md").write_text(
        "---\ntype: system\nstatus: done\ncreated: 2026-09-06\nupdated: 2026-09-06\n"
        "aliases: []\nvalid_under: x\nrevalidate_when: y\n"
        "tags:\n  - type/system\n  - status/done\nsummary: |-\n  KEY:測試用\n---\n# b\n",
        encoding="utf-8")
    out3 = _sp.run([sys.executable, GRAPHCTL, "--vault", str(base / "docs" / "fm-knowledge"),
                    "lint", "Systems/b"], capture_output=True, text=True, cwd=str(base)).stdout
    check("未知鍵/反面: 正常欄位不被誤唸", "沒見過的鍵" not in out3, out3[-160:])

    # ★r1 代碼審折入①★:清單初版是「掃本 vault 出現過的鍵」建的,漏了工具真的會讀、
    # 但本 vault 剛好沒節點寫的兩個(core_refs 跨專案升格參照、regen 重建溯源)。
    # 被誤報的話,提示文字「它不會被任何檢查讀到」本身就是假話。
    (kg / "c.md").write_text(
        "---\ntype: system\nstatus: done\ncreated: 2026-09-06\nupdated: 2026-09-06\n"
        "aliases: []\ncore_refs:\n  - core/x\nregen: scripts/foo.py\n"
        "tags:\n  - type/system\n  - status/done\nsummary: |-\n  KEY:測試用\n---\n# c\n",
        encoding="utf-8")
    out4 = _sp.run([sys.executable, GRAPHCTL, "--vault", str(base / "docs" / "fm-knowledge"),
                    "lint", "Systems/c"], capture_output=True, text=True, cwd=str(base)).stdout
    check("未知鍵/反面: 工具自己會讀的欄位(core_refs/regen)不得被誤報成不認得",
          "core_refs" not in out4 and "regen" not in out4, out4[-200:])

    # ★r1 代碼審折入②★:設定檔路徑原本寫死「vault 往上兩層」,vault 巢得更深(monorepo:
    # repo/subdir/docs/x-knowledge)時算到 repo/subdir/.lumos,擴充口悄悄失效且不報錯。
    deep = _P(tempfile.mkdtemp(prefix="gctl-fmdeep-"))
    dkg = deep / "subdir" / "docs" / "d-knowledge" / "Systems"
    dkg.mkdir(parents=True)
    (dkg / "a.md").write_text(
        "---\ntype: system\nstatus: done\ncreated: 2026-09-06\nupdated: 2026-09-06\n"
        "aliases: []\nmy_own_field: x\n"
        "tags:\n  - type/system\n  - status/done\nsummary: |-\n  KEY:測試用\n---\n# a\n",
        encoding="utf-8")
    (deep / ".lumos").mkdir()
    (deep / ".lumos" / "config.json").write_text(
        json.dumps({"extra_frontmatter_keys": ["my_own_field"]}), encoding="utf-8")
    out5 = _sp.run([sys.executable, GRAPHCTL, "--vault", str(deep / "subdir" / "docs" / "d-knowledge"),
                    "lint", "Systems/a"], capture_output=True, text=True, cwd=str(deep)).stdout
    check("未知鍵: 擴充口在巢得更深的 vault 也要生效(不是寫死往上兩層)",
          "my_own_field" not in out5, out5[-200:])


def t_daily_wrapper_health_and_lock():
    """★每日治理 wrapper:五步各自的結果留得住、鎖會清、健康檔寫得出來★
    (2026-09-07 全 repo 審視 #18)。

    出身:9/5 那次它跑到第二步就死了、後三步全沒跑、整天沒人發現——因為
    ①每一步的結果沒被抓到(那種 `echo "[$(ts)] rc=$?"` 抓到的是指令替換自己的結束碼)
    ②三步共用同一個變數名互相覆蓋 ③函式最後一條是無條件的收尾 echo,所以恆回 0。

    這條用假的子腳本跑真的骨架:第二步故意失敗,驗
    ①整支回非零 ②健康檔記得住是「哪一步」失敗 ③鎖收尾清掉了。
    """
    import json as _j
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    _need_src("governance/daily-governance.sh")
    src = (Path(GRAPHCTL).resolve().parent.parent / "governance" / "daily-governance.sh").read_text(encoding="utf-8")
    root = Path(tempfile.mkdtemp(prefix="gctl-wrapper-"))
    try:
        g = root / "governance"
        g.mkdir()
        (root / "scripts").mkdir()
        (g / "daily-governance.sh").write_text(src, encoding="utf-8")
        for name, rc in (("ai-governance-research.sh", 0), ("autonomous-loop.sh", 7),
                         ("lint-watch-check.sh", 0)):
            f = g / name
            f.write_text("#!/bin/bash\nexit %d\n" % rc, encoding="utf-8")
            _os.chmod(f, 0o755)
        lum = root / "scripts" / "lumos"
        lum.write_text("#!/usr/bin/env python3\nimport sys;sys.exit(0)\n", encoding="utf-8")
        _os.chmod(lum, 0o755)
        r = _sp.run(["bash", str(g / "daily-governance.sh")], capture_output=True, text=True, timeout=120)
        check("★中間某一步失敗,整支要回非零★(原本恆回 0)", r.returncode != 0,
              "rc=%d\n%s" % (r.returncode, r.stdout[-400:]))
        hp = g / ".daily-governance-health.json"
        check("健康狀態檔寫得出來", hp.exists(), str(hp))
        if hp.exists():
            hd = _j.loads(hp.read_text(encoding="utf-8"))
            check("★健康檔記得住是哪一步失敗★(不能只記「跑完了」)",
                  hd.get("steps", {}).get("autonomous") == 7, hd)
            check("★沒失敗的步驟要各自留 0,不能互相覆蓋★",
                  [hd["steps"][k] for k in ("governance", "lint_watch", "doctor", "testmap")] == [0, 0, 0, 0], hd)
            check("加總是邏輯聚合(非零)", hd.get("total") == 1, hd)
        check("★收尾把鎖清掉了★(靠 trap,不是寫在函式結尾)",
              not (g / ".daily-governance.lock").exists(), "鎖殘留")
        # 第二次跑:上一次的鎖已清,應該照常跑得起來
        r2 = _sp.run(["bash", str(g / "daily-governance.sh")], capture_output=True, text=True, timeout=120)
        check("鎖清乾淨之後下一次照常跑", "wrapper 開始" in r2.stdout, r2.stdout[-300:])
        # 有人持鎖 → 要讓行,不能搶。
        # ★持鎖者的身分必須真的對得上★:這條原本拿測試行程自己的 pid 當持鎖者,
        # 而那是一支 python——2026-09-07 代碼審 r1 三席各自實測「pid 會被作業系統回收給無關的
        # 行程,那時 kill -0 說活著,wrapper 就永遠讓行」之後,取鎖多了一道身分驗證,
        # 這條測試當場翻紅。它翻得對:舊寫法把那個 bug 當成正確行為釘住了。
        # ★身分驗證後來又換過一次★(code-batch19 通才席 blocker:比對指令列名字被實跑打穿,
        # 持鎖者換個名字啟動就會被搶鎖)。現在鎖裡除了 pid 還要有「持鎖者的啟動時刻」——
        # 不寫那個檔的話,這條會走「驗不出→鎖齡兜底」一樣讓行、一樣綠,
        # ★但驗到的就不是「認得出活著的持鎖者」這件事了★,那是假綠。
        lock = g / ".daily-governance.lock"
        holder = g / "fake-daily-governance.sh"
        holder.write_text("#!/bin/bash\nsleep 60\n", encoding="utf-8")
        _os.chmod(holder, 0o755)
        hp_proc = _sp.Popen(["bash", str(holder)], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
        try:
            lock.mkdir()
            (lock / "pid").write_text(str(hp_proc.pid), encoding="utf-8")
            (lock / "start").write_text(_lock_identity(hp_proc.pid), encoding="utf-8")
            r3 = _sp.run(["bash", str(g / "daily-governance.sh")], capture_output=True, text=True, timeout=120)
            check("★另一份正在跑(pid 活著、而且真的是這支)→ 讓行不搶★",
                  "正在跑" in r3.stdout and "wrapper 開始" not in r3.stdout, r3.stdout[-300:])
            check("讓行時不刪別人的鎖", lock.exists(), "把別人的鎖刪了")
        finally:
            hp_proc.kill()
            hp_proc.wait(timeout=10)
        # ★pid 活著但不是這支(作業系統回收 pid)→ 要接管,不能永遠讓行★
        _sh.rmtree(lock, ignore_errors=True)
        unrel = _sp.Popen([sys.executable, "-c", "import time;time.sleep(60)"],
                          stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
        try:
            lock.mkdir()
            (lock / "pid").write_text(str(unrel.pid), encoding="utf-8")
            _os.utime(lock, (0, __import__("time").time() - 7200))
            r4 = _sp.run(["bash", str(g / "daily-governance.sh")], capture_output=True, text=True, timeout=120)
            check("★pid 被無關的活行程佔用 → 要接管,不能永遠讓行★",
                  "wrapper 開始" in r4.stdout, r4.stdout[-300:])
        finally:
            unrel.kill()
            unrel.wait(timeout=10)
        # ★pid 檔內容壞掉(非數字)等同「還沒寫 pid」→ 年輕鎖要讓行,不能搶★
        _sh.rmtree(lock, ignore_errors=True)
        lock.mkdir()
        (lock / "pid").write_text("garbage-not-a-pid", encoding="utf-8")
        r5 = _sp.run(["bash", str(g / "daily-governance.sh")], capture_output=True, text=True, timeout=120)
        check("★pid 檔寫壞 + 鎖很年輕 → 讓行★(第一版兩個分支都不成立,直接搶 0 秒齡的鎖)",
              "讓行" in r5.stdout and "wrapper 開始" not in r5.stdout, r5.stdout[-300:])
        _sh.rmtree(lock, ignore_errors=True)
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_daily_wrapper_health_and_lock")


def _wrapper_sandbox(hold=None):
    """搭一個能真的跑 daily-governance.sh 的假現場(五支子腳本都是 exit 0)。回 (root, governance 目錄)。

    hold(秒)有給時,持鎖期間的第一步與最後一步各往 governance/hold-events.log 記一行時刻
    (第一步記 enter 後睡 hold 秒,最後一步記 leave),給「兩份有沒有同時持鎖」的測試排時間線用;
    真腳本一個字都不改。"""
    import os as _os
    import tempfile as _tf
    _need_src("governance/daily-governance.sh")
    repo = Path(GRAPHCTL).resolve().parent.parent
    root = Path(_tf.mkdtemp(prefix="gctl-wrap2-"))
    g = root / "governance"
    g.mkdir()
    (root / "scripts").mkdir()
    (g / "daily-governance.sh").write_text(
        (repo / "governance" / "daily-governance.sh").read_text(encoding="utf-8"), encoding="utf-8")
    for name in ("ai-governance-research.sh", "autonomous-loop.sh", "lint-watch-check.sh"):
        f = g / name
        f.write_text("#!/bin/bash\nexit 0\n", encoding="utf-8")
        _os.chmod(f, 0o755)
    lum = root / "scripts" / "lumos"
    lum.write_text("#!/usr/bin/env python3\nimport sys;sys.exit(0)\n", encoding="utf-8")
    _os.chmod(lum, 0o755)
    if hold is not None:
        ev = str(g / "hold-events.log")
        mark = "import sys,time;open(sys.argv[1],'a').write('%s %r\\n' % (sys.argv[2], time.time()))"
        first = g / "ai-governance-research.sh"      # 真腳本拿到鎖之後跑的第一步
        first.write_text("#!/bin/bash\npython3 -c \"%s;time.sleep(float(sys.argv[3]))\" '%s' enter %s\nexit 0\n"
                         % (mark, ev, hold), encoding="utf-8")
        _os.chmod(first, 0o755)
        # 最後一步(testmap build)記 leave;doctor 那一步不記
        lum.write_text("#!/usr/bin/env python3\nimport sys,time\nif 'testmap' in sys.argv:\n"
                       "    open(%r,'a').write('leave %%r\\n' %% time.time())\nsys.exit(0)\n" % ev, encoding="utf-8")
        _os.chmod(lum, 0o755)
    return root, g


def _lock_identity(pid):
    """照兩支治理腳本的 lock_proc_start 算出「這個行程的身分」,給測試替持鎖者寫鎖用。
    有 /proc 的系統(Linux)是「linux:<開機識別碼>:<開機後第幾個時脈啟動>」,其他系統是 ps 的 lstart。
    ★這裡跟腳本是兩份寫法★:腳本改了格式這裡沒跟上,讓行的那幾條會掉到鎖齡兜底、印的字不一樣而翻紅。"""
    import subprocess as _sp
    if Path("/proc/self/stat").exists():
        s = Path("/proc/%d/stat" % pid).read_text(encoding="utf-8")
        boot = Path("/proc/sys/kernel/random/boot_id").read_text(encoding="utf-8").strip()
        return "linux:%s:%s" % (boot, s.rsplit(") ", 1)[1].split()[19])
    return _sp.run(["ps", "-p", str(pid), "-o", "lstart="], capture_output=True, text=True).stdout.strip()


def _fake_skewed_ps(d):
    """在 d/bin 放一支假的 ps:問 lstart 時回一個跟真值不同的時刻,其他照轉真的 ps。
    模擬「機器在兩次查詢之間校了時,同一個活著的行程問到的啟動時刻差了一秒」。回 bin 目錄。
    (test_autonomous_loop.py 有同名同內容的一份;兩支測試檔互不 import。)"""
    import os as _os
    import shutil as _sh
    real = _sh.which("ps") or "/bin/ps"
    b = Path(d) / "bin"
    b.mkdir(exist_ok=True)
    f = b / "ps"
    f.write_text('#!/bin/bash\ncase "$*" in *lstart=*) echo "Thu Jan  1 00:00:01 1970"; exit 0 ;; esac\n'
                 'exec %s "$@"\n' % real, encoding="utf-8")
    _os.chmod(f, 0o755)
    return b


def _lock_race_hogs():
    """搶鎖測試期間把 CPU 佔滿(核心數兩倍、最多 24 支空轉行程),回行程清單;用完交給 _lock_race_hogs_stop。
    ★為什麼要佔滿★:八份同時起跑、機器又閒的時候步調太整齊,壞掉的接管(先刪再建)也很少真的撞上
    ——2026-12-18 本機量同一種改壞法:不佔 40 輪抓到 0 輪、佔 10 支 3 輪、佔 20 支 12 輪。
    行程被排程打亂之後後到的才會刪到前一份剛建好的鎖。判法看時間重疊,機器再忙也不會誤報。
    LUMOS_T_LOCK_HOGS 可改支數(0=不佔)。"""
    import os as _os
    import subprocess as _sp
    try:
        n = int(_os.environ.get("LUMOS_T_LOCK_HOGS", ""))
    except ValueError:
        n = min(24, 2 * (_os.cpu_count() or 2))
    return [_sp.Popen([sys.executable, "-c", "while True: pass"], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
            for _ in range(max(0, n))]


def _lock_race_hogs_stop(hogs):
    for h in hogs:
        try:
            h.kill()
            h.wait(timeout=10)
        except Exception:
            pass


def _hold_overlaps(events):
    """持鎖時間線 [(時刻, 'enter'|'leave'), …] → 同時持鎖的次數:照時刻排好之後,前一份還沒 leave 就又有一份 enter 算一次。
    先後接手(前一份 leave 之後才 enter)不算——那是鎖正常換人。"""
    held, bad = 0, 0
    for _t, kind in sorted(events):
        if kind == "enter":
            bad += 1 if held else 0
            held += 1
        else:
            held = max(0, held - 1)
    return bad


def _read_hold_events(path):
    ev = []
    for ln in (path.read_text(encoding="utf-8").splitlines() if path.exists() else []):
        kind, _sp, t = ln.partition(" ")
        ev.append((float(t), kind))
    return ev


def t_daily_wrapper_takeover_is_atomic():
    """★接管殘鎖不准讓兩份同時跑起來★(2026-09-07 代碼審 r1 併發與資源席,實測重現)。

    第一版接管是「rm 掉舊鎖再 mkdir」,擋不住這個排列:
      A 刪 → A 建(成功)→ B 刪(把 A 剛建好的砍掉)→ B 建(成功)
    兩邊的 mkdir 都回 0,兩邊都以為自己拿到鎖。實測八個行程搶同一把殘鎖,
    30 輪有 19 輪出現多人同時拿到;拿真腳本跑,15 輪有 2 輪整支被跑了兩遍
    ——兩份會同時寫同一批 log、各自寫健康檔互相蓋掉。

    改成用 mv 把舊鎖原子搬走:兩個接管者只有一個的 rename 會成功。

    ★判的是「持鎖的時間有沒有重疊」,不是「幾份印了開始」★([[Issues/每日治理接管測試把先後接手算成雙開]]):
    沙盒裡整支腳本原本只持鎖零點幾秒,晚到的行程在前一份放鎖之後合法拿到鎖也會印開始,
    舊判法把這種先後接手算成雙開(CI 忙的時候偶發紅)。現在讓拿到鎖的那一份在第一步多待一段時間、
    第一步與最後一步各記一個時刻,排成時間線看有沒有兩份同時在裡面;跟機器快慢無關。
    量不到的:兩份的重疊只落在「拿到鎖到第一步之前」或「最後一步之後到放鎖」那幾十毫秒裡的情況。
    """
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    import time as _tm
    root, g = _wrapper_sandbox(hold=0.3)
    hogs = _lock_race_hogs()
    try:
        lock = g / ".daily-governance.lock"
        evlog = g / "hold-events.log"
        doubled, handover, never, first_bad = 0, 0, 0, None
        # ★輪數要夠★:修完第一版(改用 mv 搬走)之後量到的殘餘漏網率約 1/12,
        # 8 輪只有一半機率抓得到。
        rounds = 20
        for _ in range(rounds):
            _sh.rmtree(lock, ignore_errors=True)
            if evlog.exists():
                evlog.unlink()
            lock.mkdir()
            (lock / "pid").write_text("999999", encoding="utf-8")   # 確定死透
            _os.utime(lock, (0, _tm.time() - 7200))                 # 鎖齡 2 小時
            procs = [_sp.Popen(["bash", str(g / "daily-governance.sh")],
                               stdout=_sp.PIPE, stderr=_sp.DEVNULL, text=True) for _ in range(8)]
            outs = [p.communicate(timeout=120)[0] for p in procs]
            ev = _read_hold_events(evlog)
            started = sum(1 for o in outs if "wrapper 開始" in o)
            if started != sum(1 for _t, k in ev if k == "enter") or started != sum(1 for _t, k in ev if k == "leave"):
                never += 1      # 時間線跟「印了開始」的份數對不上:量法自己壞了,不能當成沒雙開
            if _hold_overlaps(ev):
                doubled += 1
                first_bad = first_bad or sorted(ev)
            elif started > 1:
                handover += 1
            if started == 0:
                never += 1
        check("★前置★ 每一輪都有人拿到鎖,而且時間線的進出筆數跟印了開始的份數一致(量法有在量)",
              never == 0, "%d/%d 輪對不上" % (never, rounds))
        check("★八個行程搶同一把殘鎖,不准有任何一輪兩份同時持鎖★",
              doubled == 0, "%d/%d 輪同時持鎖;第一個出事那輪的時間線:%s" % (doubled, rounds, first_bad))
        if handover:
            print("  · 這次有 %d/%d 輪是先後接手(前一份放鎖後另一份才拿到,不算雙開)" % (handover, rounds))
        # 量法自己的對照:同時與先後要分得出來
        check("量法:兩份區間重疊算一次同時持鎖",
              _hold_overlaps([(1.0, "enter"), (1.1, "enter"), (1.3, "leave"), (1.4, "leave")]) == 1, "")
        check("量法:前一份 leave 之後才 enter 是先後接手,不算",
              _hold_overlaps([(1.0, "enter"), (1.3, "leave"), (1.31, "enter"), (1.6, "leave")]) == 0, "")
        check("量法:三份同時在裡面算兩次",
              _hold_overlaps([(1.0, "enter"), (1.1, "enter"), (1.2, "enter"), (1.5, "leave"), (1.6, "leave"), (1.7, "leave")]) == 2, "")
    finally:
        _lock_race_hogs_stop(hogs)
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_daily_wrapper_takeover_is_atomic")


def t_daily_wrapper_lock_identity_ignores_clock_step():
    """★機器校時不准讓活著的持鎖者被認成死人★(2026-12-22 主線 CI 第 9 片實測兩份同時持鎖)。

    持鎖者身分原本是 ps 的 lstart。Linux 的 lstart 是拿核心的開機時刻換算的,而開機時刻會跟著
    牆上時鐘校正移動:容器裡把時鐘撥快 1.2 秒,同一個活著的行程從 :52 變成 :53。
    差一秒在取鎖段等於「確定不是同一個行程」,後到的那份當場把活人的鎖搬走、自己也跑起來。
    這裡讓持鎖者真的拿著鎖,再叫第二份用一支「lstart 回不同值」的假 ps 來搶:
    第二份必須認得出持鎖者還活著、讓行。macOS 的 lstart 是核心存的啟動時刻本身、校時不會動它,
    那邊不會遇到這種飄移,而假 ps 模擬不出真實情況,所以只在有 /proc 的系統上跑。
    """
    import os as _os
    import subprocess as _sp
    import time as _tm
    if not Path("/proc/self/stat").exists():
        raise _SrcOnly("這台沒有 /proc:macOS 的 lstart 不受校時影響,假 ps 模擬不出真實情況(Linux 的 CI 會跑)")
    root, g = _wrapper_sandbox(hold=4)
    try:
        evlog = g / "hold-events.log"
        holder = _sp.Popen(["bash", str(g / "daily-governance.sh")], stdout=_sp.PIPE, stderr=_sp.DEVNULL, text=True)
        try:
            deadline = _tm.time() + 30
            while _tm.time() < deadline and not (evlog.exists() and "enter" in evlog.read_text(encoding="utf-8")):
                _tm.sleep(0.05)
            check("★前置★ 持鎖者真的拿到鎖、跑進第一步了", evlog.exists() and "enter" in evlog.read_text(encoding="utf-8"), "")
            env = dict(_os.environ, PATH="%s:%s" % (_fake_skewed_ps(root), _os.environ.get("PATH", "")))
            late = _sp.run(["bash", str(g / "daily-governance.sh")], capture_output=True, text=True, timeout=120, env=env)
            check("★持鎖者活著、只是 ps 問到的啟動時刻跟鎖裡記的差了一點 → 後到的要讓行,不准接管★",
                  "wrapper 開始" not in late.stdout and "接管" not in late.stdout, late.stdout[-400:])
            check("認得出是同一個行程(走「正在跑」那條,不是掉到鎖齡兜底才碰巧讓行)",
                  "正在跑" in late.stdout, late.stdout[-400:])
            # ★升級前寫的鎖(ps 格式)遇上活著的持鎖者:認不出來 → 鎖齡兜底讓行,不准當成死了接管★
            lock = g / ".daily-governance.lock"
            (lock / "start").write_text(
                _sp.run(["ps", "-p", (lock / "pid").read_text(encoding="utf-8").strip(), "-o", "lstart="],
                        capture_output=True, text=True).stdout.strip(), encoding="utf-8")
            old_fmt = _sp.run(["bash", str(g / "daily-governance.sh")], capture_output=True, text=True, timeout=120)
            check("★鎖裡是升級前的 ps 格式、持鎖者還活著 → 走「身分驗不出」讓行,不准接管★",
                  "身分驗不出" in old_fmt.stdout and "接管" not in old_fmt.stdout and "wrapper 開始" not in old_fmt.stdout,
                  old_fmt.stdout[-400:])
        finally:
            holder.communicate(timeout=120)
    finally:
        import shutil as _sh
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_daily_wrapper_lock_identity_ignores_clock_step")


def t_daily_wrapper_health_write_failure_is_a_failure():
    """★健康檔寫不進去 = 這一次算失敗,而且不准留垃圾暫存檔★
    (2026-09-07 代碼審 r1 邊界席 + 外家 finder,兩席各自實測)。

    兩個洞疊在一起:
    ① $HEALTH 這個路徑如果變成一個「目錄」(中斷殘留、備份工具建了同名資料夾),
       `mv` 會把暫存檔**搬進那個目錄**而不是回報失敗——於是 wrapper 天天印成功、
       健檢說「沒事」、看門狗說「從沒跑過」,三層防線同時失明且零訊號。
    ② 就算 write_health 回了非零,第一版也只印一句提醒、不動 total,
       五步全成功時整支照樣回 0——排程端看到的是「成功」。
    """
    import shutil as _sh
    import subprocess as _sp
    root, g = _wrapper_sandbox()
    try:
        (g / ".daily-governance-health.json").mkdir()      # ① 路徑變目錄
        r = _sp.run(["bash", str(g / "daily-governance.sh")],
                    capture_output=True, text=True, timeout=120)
        check("★健康檔寫不進去 → 整支要回非零★(第一版回 0,偽裝成功)",
              r.returncode != 0, "rc=%d\n%s" % (r.returncode, r.stderr[-300:]))
        check("★而且要講出「不是普通檔案」這件事★,不能只說寫不進去",
              "不是一個普通檔案" in r.stderr, r.stderr[-300:])
        leftovers = list((g / ".daily-governance-health.json").iterdir())
        check("★失敗時不准留垃圾暫存檔★", not leftovers, [p.name for p in leftovers])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_daily_wrapper_health_write_failure_is_a_failure")


def t_wrapper_watchdog_no_health_but_wrapper_ran():
    """★健康檔不在時,不准直接斷言「從來沒跑完過」——先問 wrapper 自己的紀錄檔★(2026-09-08)。

    真的講錯過:健康檔不存在,看門狗每天喊一次「這台機器上的 wrapper 從來沒跑完過」,
    而 wrapper 自己的紀錄檔裡前一天和當天都白紙黑字寫著「完成」。
    成因是「寫健康檔」是後來才加進 wrapper 的,排程當時跑的還是舊版,舊版不寫那個檔。
    ★這支看門狗只有一個來源,而那個來源的沉默被它當成了「沒發生過」。★

    現在:健康檔不在 → 去讀 wrapper 的紀錄檔。最近有跑完就換句話講(仍然要喊,
    因為那代表看門狗是瞎的),完全找不到才說「從來沒跑完過」。
    紀錄檔也不在的話退回原本判斷——第二個來源缺席不能讓警報消失。
    """
    import shutil as _sh, subprocess as _sp, tempfile as _tf, datetime as _dt
    _need_src("governance/wrapper-watchdog.sh")
    repo = Path(GRAPHCTL).resolve().parent.parent
    root = Path(_tf.mkdtemp(prefix="gctl-wdlog-"))
    try:
        g = root / "governance"; (g / "logs").mkdir(parents=True)
        wd = g / "wrapper-watchdog.sh"
        wd.write_text((repo / "governance" / "wrapper-watchdog.sh").read_text(encoding="utf-8"),
                      encoding="utf-8")
        wlog = g / "logs" / "daily-wrapper.log"
        st = g / ".wrapper-watchdog-state"

        def _run():
            st.unlink(missing_ok=True)
            return _sp.run(["bash", str(wd)], capture_output=True, text=True, timeout=120,
                           env=_watchdog_quiet_env(root))   # ★別在使用者桌面彈真通知★

        def _stamp(h):
            return (_dt.datetime.now() - _dt.timedelta(hours=h)).strftime("%Y-%m-%d %H:%M:%S")

        # ① 沒有健康檔、也沒有紀錄檔 → 維持原本那句(第二個來源缺席不改變結論)
        r = _run()
        check("★沒有健康檔又沒有紀錄檔 → 還是要說「從來沒跑完過」★",
              "從來沒跑完過" in r.stdout, r.stdout + r.stderr)

        # ② 沒有健康檔,但紀錄檔說兩小時前才跑完 → 不准說「從來沒跑完過」
        # ★時間戳只算一次★:算兩次的話跨秒就對不上,那是測試自己的時序 bug(踩過)
        fin2 = _stamp(2)
        wlog.write_text("[%s] daily-governance wrapper 開始\n"
                        "[%s] daily-governance wrapper 完成\n" % (_stamp(2.2), fin2),
                        encoding="utf-8")
        r = _run()
        check("★紀錄檔說最近才跑完 → 不准講「從來沒跑完過」★",
              "從來沒跑完過" not in r.stdout, r.stdout + r.stderr)
        check("★要改講「有在跑,但沒留下健康狀態檔」★",
              "有在跑" in r.stdout and "健康狀態檔" in r.stdout, r.stdout + r.stderr)
        check("★而且要把紀錄檔上那個時間講出來(人才查得下去)★",
              fin2 in r.stdout, r.stdout)
        # ★不能只驗 stdout★(code-batch20 外家席 f5):前一條已經要求 stdout 同時含
        # 「有在跑」與「健康狀態檔」,所以「stdout 非空」那條是空的;而且五條全部只看
        # stdout,實作只要 echo 對文案、帳不寫、通知不發,照樣全綠。
        # 改成驗第二條通道:它自己的紀錄檔(那也是健檢 [A1] 段真正在讀的東西)。
        wlogf = g / "logs" / "wrapper-watchdog.log"
        check("★這個狀態要落進它自己的紀錄檔★(桌面通知會被權限擋掉,帳不會)",
              wlogf.exists() and '"kind":"nohealth"' in wlogf.read_text(encoding="utf-8"),
              wlogf.read_text(encoding="utf-8") if wlogf.exists() else "紀錄檔根本沒建")

        # ③ ★兩筆以上時要取最後一筆★(code-batch20 通才席 F3 用 mutant 抓到的覆蓋洞:
        #    它把找到就 break 改成「取第一筆」,我原本的五個場景全綠——因為每個場景
        #    都只放一筆完成紀錄。碼本身是對的(不 break 就是後面覆蓋前面),
        #    但沒有任何斷言在守那個語意,誰改成取第一筆都不會有人發現。)
        old_fin, new_fin = _stamp(80), _stamp(2)
        wlog.write_text("[%s] daily-governance wrapper 完成\n"
                        "[%s] daily-governance wrapper 完成\n" % (old_fin, new_fin), encoding="utf-8")
        r = _run()
        check("★紀錄檔有兩筆完成 → 要取最後那筆,不是第一筆★",
              new_fin in r.stdout and old_fin not in r.stdout, r.stdout + r.stderr)
        check("★而且結論要是「有在跑」★(取到第一筆的話會超過門檻、變成從來沒跑完過)",
              "從來沒跑完過" not in r.stdout, r.stdout)

        # ④ 紀錄檔上最後一次跑完已經很久 → 回到「從來沒跑完過」
        wlog.write_text("[%s] daily-governance wrapper 完成\n" % _stamp(80), encoding="utf-8")
        r = _run()
        check("★紀錄檔上最後一次已經超過門檻 → 照樣說「從來沒跑完過」★",
              "從來沒跑完過" in r.stdout, r.stdout + r.stderr)

        # ⑤ 紀錄檔有內容但沒有任何「完成」→ 不能被誤讀成跑完過
        wlog.write_text("[%s] daily-governance wrapper 開始\n"
                        "[%s] 治理日報 段結束 rc=0\n" % (_stamp(1), _stamp(0.9)), encoding="utf-8")
        r = _run()
        check("★只有「開始」沒有「完成」→ 不算跑完★",
              "從來沒跑完過" in r.stdout, r.stdout + r.stderr)
    finally:
        _sh.rmtree(root, ignore_errors=True)


def _gate_ledger_sandbox():
    """造一個最小 repo:有 git、有 docs/、有一份錨點基準線(故意跟實際檔案對不上)。"""
    import subprocess as _sp, tempfile as _tf, json as _json, os as _os
    root = Path(_tf.mkdtemp(prefix="gctl-gateev-"))
    _sp.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
    (root / "docs").mkdir()
    (root / "docs" / ".governance-log.jsonl").write_text("", encoding="utf-8")
    hooks = root / "scripts" / "hooks"; hooks.mkdir(parents=True)
    victim = root / "scripts" / "runner.py"
    victim.write_text("print('v1')\n", encoding="utf-8")
    (root / "governance").mkdir(exist_ok=True)
    (root / "governance" / "anchor-baseline.json").write_text(_json.dumps(
        {"anchors": {"scripts/runner.py": "0" * 64}}, ensure_ascii=False), encoding="utf-8")
    (root / "x.txt").write_text("x", encoding="utf-8")
    _sp.run(["git", "-C", str(root), "add", "-A"], check=True, capture_output=True)
    _sp.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t",
             "commit", "-qm", "init"], check=True, capture_output=True)
    return root


def _gate_rows(root):
    # 版控帳與本機帳合起來、依時間排序(例行觀察寫本機帳,治理帳例行紀錄分流_計劃)
    return _gov_events_all(Path(root) / "docs")


def t_blocked_events_are_never_read_as_markers():
    """★擋下/跳過/放行的事件,絕不能被當成「審過了」的憑證★(2026-09-08 代碼審 r1 之後補的)。

    真的踩到了:我把新落帳器的欄名「對齊」既有那支時順手加了分支欄位,
    結果 `blocked` 事件當場被留痕讀取器讀走——既有測試翻紅才發現。

    ★架構對齊席原本那句話是在講一個保護,不是在講一個不一致★:
    它說「新事件讀不到 marker 讀取器——目前不算功能性錯誤,新事件本來就不該被當成 marker」。
    我把它當成欄名不一致去修,等於把保護拆掉。

    現在兩道:①落帳時不寫分支識別欄 ②讀留痕時只認 passed/skipped 兩種 kind。
    ★別讓「哪些 kind 算留痕」只靠欄位有沒有寫★。
    """
    import json as _j, shutil as _sh, tempfile as _tf, subprocess as _sp
    m = _load_lumos_inproc()
    root = Path(_tf.mkdtemp(prefix="gctl-marker-"))
    try:
        _sp.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
        (root / "docs").mkdir()
        log = root / "docs" / ".governance-log.jsonl"
        rows = [
            {"ts": "2026-09-08T10:00:00+08:00", "gate": "code-loop", "kind": "passed",
             "branch": "main", "head_sha": "aaaa", "detail": "真的審過了"},
            {"ts": "2026-09-08T11:00:00+08:00", "gate": "code-loop", "kind": "blocked",
             "branch": "main", "head_sha": "bbbb", "note": "擋下"},
            {"ts": "2026-09-08T12:00:00+08:00", "gate": "code-loop", "kind": "skipped-env",
             "branch": "main", "head_sha": "cccc", "note": "被跳過"},
            {"ts": "2026-09-08T13:00:00+08:00", "gate": "code-loop", "kind": "fail-open",
             "branch": "main", "head_sha": "dddd", "note": "放行"},
        ]
        log.write_text("".join(_j.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        rec = m._codeloop_read_from_ledger(root, "main")
        check("★前置★ 讀得到東西(不然下面的斷言是空的)", rec is not None, str(rec))
        if rec:
            check("★讀到的必須是那筆 passed,不是後面任何一種新事件★",
                  rec.get("head_sha") == "aaaa" and rec.get("status") == "passed", str(rec))
        # 反向對照:只有新事件、沒有 passed/skipped → 要回 None,不能硬湊一筆
        log.write_text("".join(_j.dumps(r, ensure_ascii=False) + "\n" for r in rows[1:]),
                       encoding="utf-8")
        check("★只有擋下/跳過/放行時,要回「沒有留痕」★",
              m._codeloop_read_from_ledger(root, "main") is None,
              str(m._codeloop_read_from_ledger(root, "main")))
        # 落帳器不准寫分支識別欄(第一道)
        src = Path(GRAPHCTL).read_text(encoding="utf-8")
        # 組事件那段 2026-09-30 抽成 _gate_event_build(舊句檢查要先量整行長度),兩支一起看
        i = src.index("def _gate_event_build(")
        seg = src[i:src.index("def _gate_event_or_warn", i)]
        code = "\n".join(l for l in seg.splitlines() if not l.lstrip().startswith("#"))
        check("★落帳器不准寫 branch 欄★(寫了就會被留痕讀取器撿走)",
              'ev["branch"]' not in code, code)
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_blocked_events_are_never_read_as_markers")


def t_hook_event_timestamp_roundtrips_on_old_python():
    """★寫入端與讀取端的時間格式要在最舊的支援版本上兜得起來★(2026-09-08 r1 通才席 blocker)。

    真的壞過:寫入用 `time.strftime("%Y-%m-%dT%H:%M:%S%z")`,吐出來的偏移量**沒有冒號**
    (`+0800`);而讀取用 `datetime.fromisoformat`,★那在 Python 3.11 之前不吃無冒號格式★。
    實測 3.9 直接 ValueError——而 3.9 是這個 repo 的下限、3.10 是 Ubuntu 22.04 內建版本。
    後果是「兩秒前才成功記的一筆」被判成沒跑過,儀表板在那些機器上永久 stale,
    ★正好打臉這批的核心賣點★。

    ★而我的測試原本測不到它★:消費端測試自己造事件時用的是
    `datetime.now().astimezone().isoformat()`(帶冒號),**從沒真的呼叫過寫入器**
    ——消費端與生產端用了不同的資料產生方式,兩邊格式從沒被放在一起驗過。
    這一支就是把它們接起來:用寫入器真的寫、用讀取端真的讀。
    """
    import shutil as _sh, tempfile as _tf, subprocess as _sp, os as _os
    _need_src("scripts/hooks/claude/_hookevent.py")
    hookdir = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
    cands = [sys.executable]
    for alt in ("/usr/bin/python3", "/usr/local/bin/python3"):
        if _os.path.exists(alt) and alt not in cands:
            cands.append(alt)
    checked_old = False
    for py in cands:
        ver = _sp.run([py, "-c", "import sys;print('%d.%d' % sys.version_info[:2])"],
                      capture_output=True, text=True).stdout.strip()
        root = Path(_tf.mkdtemp(prefix="gctl-tsrt-"))
        try:
            _sp.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
            probe = root / "p.py"
            probe.write_text(
                "import sys\n"
                "sys.path.insert(0, %r)\n" % str(hookdir) +
                "from _hookevent import record\n"
                "print(record(%r, 'H', 'ok', hook_file=__file__))\n" % str(root),
                encoding="utf-8")
            w = _sp.run([py, str(probe)], cwd=str(root), capture_output=True, text=True, timeout=60)
            check("★%s 寫得出事件★" % ver, "True" in w.stdout, w.stdout + w.stderr[-200:])
            verdict = _sp.run(
                [py, "-c",
                 "import importlib.machinery as m, importlib.util as u, sys\n"
                 "l = m.SourceFileLoader('lm', %r)\n" % str(Path(GRAPHCTL).resolve()) +
                 "sp = u.spec_from_loader('lm', l); mod = u.module_from_spec(sp)\n"
                 "sys.argv=['lumos']\n"
                 "try:\n    l.exec_module(mod)\nexcept SystemExit:\n    pass\n"
                 "print(mod._hook_recent_ok(%r, 'H', %r)[0])" % (str(root), str(probe))],
                capture_output=True, text=True, timeout=120).stdout.strip()
            check("★%s:剛寫的那筆要讀得回來(不能判成 stale)★" % ver,
                  verdict == "ok", "verdict=%r" % verdict)
            if ver and tuple(int(x) for x in ver.split(".")) < (3, 11):
                checked_old = True
        finally:
            _sh.rmtree(root, ignore_errors=True)
    check("★前置★ 這台機器上有沒有 3.11 以前的 python 可以驗(沒有就只驗到當前版本)",
          True, "checked_old=%s" % checked_old)
    src = (hookdir / "_hookevent.py").read_text(encoding="utf-8")
    check("★不准用 time.strftime 的 %z 寫時間戳★(它吐無冒號偏移,3.11 前讀不動)",
          '"%Y-%m-%dT%H:%M:%S%z"' not in src, "碼裡還有那個格式")
    print("  ✓ t_hook_event_timestamp_roundtrips_on_old_python")


def t_enforcement_stale_is_not_counted_as_down():
    """★新增的 stale 狀態要一起排出分母、而且要有圖示★(2026-09-08 r1 架構席 major)。

    `stale` 的設計意圖是「不確定,別冤枉」——可能只是七天內沒被觸發。
    但摘要行的分母排除清單只寫了 unknown 與 registered-trust-unknown,
    ★漏排它就等於把「沒被觸發」算成「沒生效」★,摘要永遠偏悲觀;
    圖示字典也沒有這個鍵,會落到問號分支。
    這正是「這批想解決假訊號,卻在另一個角落製造一個新的假訊號」。
    """
    m = _load_lumos_inproc()
    rows = [{"layer": "a", "status": "active"}, {"layer": "b", "status": "stale"},
            {"layer": "c", "status": "unknown"}, {"layer": "d", "status": "inactive"}]
    # ★回的是 (active, 非 unknown 總數, unknown 數) 三元組,不是字串★
    # (第一版拿字串比對,對著一個 tuple 找 "1/2",當然找不到——那是我的斷言型別看錯,
    #  不是實作壞掉。同一天不只一次:斷言之前先確認被測的東西是什麼型別。)
    act, total, unk = m.enforcement_summary(rows)
    check("★stale 不准被算進分母★(4 列裡 stale+unknown 兩列要排掉,分母剩 2)",
          (act, total, unk) == (1, 2, 2), str((act, total, unk)))
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    # ★要咬的是「圖示字典裡有 stale」,不是「全檔任何地方出現 "stale":」★
    # (第一版全檔比對,拿掉圖示之後別處還有同樣的字串,突變體沒翻紅——翻紅釘抓到的。)
    i_mark = src.index('mark = {"active":')
    mark_seg = src[i_mark:src.index("}", i_mark)]
    check("★圖示字典要有 stale★(不然畫面印問號)", '"stale"' in mark_seg, mark_seg)
    check("★分母排除清單要含 stale★",
          '"registered-trust-unknown", "stale"' in src, "排除清單沒有 stale")
    print("  ✓ t_enforcement_stale_is_not_counted_as_down")


def t_gate_event_silent_when_repo_has_no_ledger():
    """★「這個 repo 根本沒有這本帳」不是「寫不進去」★(2026-09-08 r1 通才席 major)。

    沒跑過 `lumos init` 的 repo 本來就沒有 `docs/`。第一版把這個情境跟
    「磁碟滿/權限錯」用同一句話講,而且是★結構性、每次都會發生、永遠不會自己好★
    ——那種警告久了會被忽略,恰好抵銷這批想建立的信任。
    既有的姐妹寫入器面對同一情境是靜靜略過,這裡對齊它。
    """
    import shutil as _sh, tempfile as _tf, subprocess as _sp
    m = _load_lumos_inproc()
    root = Path(_tf.mkdtemp(prefix="gctl-noledger-"))
    try:
        _sp.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
        r = m._gate_event(root, "anchor", "blocked", "x", hard=True)
        check("★沒有 docs/ 時回「不適用」,不是「失敗」★", r is None, repr(r))
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            m._gate_event_or_warn(root, "anchor", "blocked", "x", hard=True)
        check("★而且不准噴 telemetry-write-failed★(那句話是留給真的故障的)",
              "telemetry-write-failed" not in buf.getvalue(), buf.getvalue())
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_gate_event_silent_when_repo_has_no_ledger")


def t_installed_hook_copy_really_records_events():
    """★用真的安裝流程裝進隔離家目錄,跑安裝副本,事件檔要長出來★(2026-09-08 r1 通才席)。

    通才席的原話:來源樹的測試「從沒測過裝到 ~/.claude/hooks/ 之後 import 得不得到——
    來源樹全綠,安裝副本全死,測試看不見這個落差」。我第一版的守衛只驗複製清單,
    仍然是「看清單」不是「看安裝」。★這一支就是那個落差本身★:
    HOME 指到暫存目錄 → 跑真的 `lumos install` → 跑安裝出來的那支 hook → 事件檔必須出現。

    另外釘一件今天實測到的:在 Lumos 來源 repo 自己身上跑 `init --force` 會★刻意跳過 hook 安裝★
    (它印「當前就是來源本身,跳過 vendor/hooks」)——所以部署 hook 的指令是 `lumos install`,
    這一支走的就是它。
    """
    import shutil as _sh, tempfile as _tf, subprocess as _sp, os as _os, json as _j
    _need_src("scripts/lumos", "scripts/hooks/claude/_hookevent.py")
    lumos = Path(GRAPHCTL).resolve()
    home = Path(_tf.mkdtemp(prefix="gctl-inst-home-"))
    repo = Path(_tf.mkdtemp(prefix="gctl-inst-repo-"))
    try:
        env = dict(_os.environ); env["HOME"] = str(home); env.pop("LUMOS_PROBE", None)
        r = _sp.run([sys.executable, str(lumos), "install"], capture_output=True, text=True,
                    env=env, timeout=600, cwd=str(lumos.parent.parent))
        hooks = home / ".claude" / "hooks"
        check("★前置★ 真的裝進了隔離家目錄", (hooks / "lumos-entry-hook.py").exists(),
              r.stdout[-400:] + r.stderr[-400:])
        check("★共用模組要一起被裝過去★(來源樹綠、安裝副本死的那個洞)",
              (hooks / "_hookevent.py").exists(), str(sorted(x.name for x in hooks.glob("*.py"))))
        # 跑安裝出來的那支 hook(不是來源樹那支),在一個 git repo 裡
        _sp.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
        r2 = _sp.run([sys.executable, str(hooks / "lumos-entry-hook.py"), "--budget", "10"],
                     input=_j.dumps({"cwd": str(repo)}), capture_output=True, text=True,
                     env=env, cwd=str(repo), timeout=120)
        check("★安裝副本跑得動★", r2.returncode == 0, r2.stderr[-300:])
        ev = repo / "governance" / "runtime" / "hook-events.jsonl"
        check("★安裝副本跑完要留下事件★(沒留=import 失敗被靜靜吞掉)", ev.exists(),
              "事件檔沒長出來;stderr=" + r2.stderr[-300:])
        if ev.exists():
            rows = [_j.loads(l) for l in ev.read_text(encoding="utf-8").splitlines() if l.strip()]
            check("★事件是 ok,而且來自安裝副本的指紋★",
                  rows and rows[-1]["kind"] == "ok" and rows[-1].get("fp"), str(rows[-1:]))
    finally:
        _sh.rmtree(home, ignore_errors=True); _sh.rmtree(repo, ignore_errors=True)
    print("  ✓ t_installed_hook_copy_really_records_events")


def t_installed_hooks_bring_their_local_imports():
    """★被複製的 hook 所 import 的本地模組,也必須在複製清單裡★(2026-09-08 r1 外家席 blocker)。

    真的踩到了:五支 hook 都 `from _hookevent import guard`,但安裝清單只列那五支主檔。
    安裝副本 import 一定失敗 → 走 try/except 退回不記事件 → `enforcement` 對那五列
    永遠 unknown。★裝了等於沒裝★,而且來源樹的測試照樣全綠——**因為它們測的是來源樹,
    不是安裝副本**。

    ★這條寫成通則,不是只釘那一個檔名★:下次任何一支 hook 多 import 一個本地模組,
    忘了加進清單一樣會翻紅。
    """
    import ast as _ast, re as _re
    _need_src("scripts/lumos")
    root = Path(GRAPHCTL).resolve().parent.parent
    src = (root / "scripts" / "lumos").read_text(encoding="utf-8")
    # ★非貪婪括號會被註解裡的括號截斷★:清單裡有中文註解、註解裡有「(…)」,
    # 第一版用 `\((.*?)\)` 只抓到第一個右括號為止,於是漏掉後面的項目、報了一個假的紅。
    # 改成抓到「_GLOBAL_HOOKS =」那一行之前的整段。
    i0 = src.index("_GLOBAL_CLAUDE_HOOKS = (")
    i1 = src.index("_GLOBAL_HOOKS", i0)
    m = _re.match(r"(?s).*", src[i0:i1])
    check("★前置★ 找得到複製清單", m is not None, "找不到 _GLOBAL_CLAUDE_HOOKS")
    if not m:
        return
    listed = set(_re.findall(r'"([^"]+\.py)"', src[i0:i1]))
    check("★前置★ 清單非空", len(listed) >= 5, str(sorted(listed)))
    hookdir = root / "scripts" / "hooks" / "claude"
    missing = []
    for fn in sorted(listed):
        f = hookdir / fn
        if not f.exists():
            missing.append(f"{fn}(清單上有,檔案卻不在)")
            continue
        try:
            tree = _ast.parse(f.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for n in _ast.walk(tree):
            names = []
            if isinstance(n, _ast.ImportFrom) and n.level == 0 and n.module:
                names = [n.module]
            elif isinstance(n, _ast.Import):
                names = [a.name for a in n.names]
            for nm in names:
                top = nm.split(".")[0]
                if (hookdir / (top + ".py")).exists() and (top + ".py") not in listed:
                    missing.append(f"{fn} import 了 {top}.py,但它不在複製清單裡")
    check("★每個被複製的 hook,它 import 的本地模組也要在清單裡★", not missing,
          ";".join(sorted(set(missing))))
    # ★複製清單之外,錨點名單也要收★:那支模組會跟著複製到 ~/.claude/hooks/,
    # 一樣是「你一打開資料夾就自動跑」的程式的一部分。2026-09-08 漏這一條當場擋住推送,
    # 而錨點那道★永遠不可跳★。(第一版只驗複製清單,拿掉錨點登記的突變體沒翻紅——翻紅釘抓到的。)
    i_af = src.index("ANCHOR_FILES = [")
    anchors = set(_re.findall(r'"([^"]+)"', src[i_af:src.index("]", i_af)]))
    for fn in sorted(listed):
        rel = "scripts/hooks/claude/" + fn
        if (hookdir / fn).exists():
            check("★%s 也要在錨點名單裡★" % fn, rel in anchors,
                  "ANCHOR_FILES 沒有 %s" % rel)
    print("  ✓ t_installed_hooks_bring_their_local_imports")


def t_hook_swallowed_timeout_is_not_recorded_as_ok():
    """★hook 內部吞掉的逾時,不准被記成「成功跑完」★(2026-09-08 r1 外家席 blocker)。

    `guard()` 只看得到 `main()` 有沒有丟例外。而派工鏡頭那支有一條
    「捕捉逾時 → 附一行說明 → 正常 return 0」的路徑——★那種情況下會被記成 ok★,
    於是一支每次都逾時的 hook 會穩定顯示「近期跑過 N 次」。
    而 `KINDS` 裡宣告的 `timeout` 原本沒有任何接線寫得到。

    處置:吞掉的那一方自己呼叫 `mark("timeout")`,`guard()` 記那個 kind。
    """
    import json as _j, shutil as _sh, tempfile as _tf, subprocess as _sp
    _need_src("scripts/hooks/claude/_hookevent.py", "scripts/hooks/claude/dispatch-lens-hook.py")
    hookdir = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
    root = Path(_tf.mkdtemp(prefix="gctl-swallow-"))
    try:
        _sp.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
        probe = root / "p.py"
        probe.write_text(
            "import sys\n"
            "sys.path.insert(0, %r)\n" % str(hookdir) +
            "from _hookevent import guard, mark\n"
            "def main():\n"
            "    mark('timeout', '假裝內部逾時後正常回來')\n"
            "    return 0\n"
            "sys.exit(guard('H', __file__, main))\n", encoding="utf-8")
        _sp.run([sys.executable, str(probe)], cwd=str(root), capture_output=True, timeout=60)
        rows = [_j.loads(l) for l in
                (root / "governance" / "runtime" / "hook-events.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        check("★內部吞掉逾時 → 記 timeout,不記 ok★",
              rows and rows[-1]["kind"] == "timeout", str(rows))
        check("★而且那筆不能被 _hook_recent_ok 當成「跑過」★",
              _load_lumos()._hook_recent_ok(root, "H", probe)[0] != "ok", str(rows))

        # 真的那支 hook 有沒有在它吞逾時的地方講一聲
        # ★搜尋窗要對準真的那一條吞逾時路徑★:第一版用第一個 `except (subprocess.TimeoutExpired`
        # 當起點,而檔裡不只一處,窗口落在別的地方,報了一個假的紅。
        # 改成:先確認那個 mark 呼叫存在,再確認它跟「已附對應說明行」那句在同一段。
        # 2026-10-14 起掛鉤記事件一律走 _mark_event(代碼審 code-派工鏡頭可指定目標repo r1 架構3),找的是那支的呼叫
        dl = (hookdir / "dispatch-lens-hook.py").read_text(encoding="utf-8")
        check("★派工鏡頭那支要有 mark(\"timeout\") 的呼叫★",
              '_mark_event("timeout"' in dl, "找不到 mark 呼叫")
        if '_mark_event("timeout"' in dl:
            i_m = dl.index('_mark_event("timeout"')
            check("★而且要落在「已附對應說明行」那一段裡★(不是隨便放一處)",
                  "已附對應說明行" in dl[max(0, i_m - 900):i_m + 300], dl[max(0, i_m-400):i_m+200])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_hook_swallowed_timeout_is_not_recorded_as_ok")


def t_hook_event_write_failure_is_announced():
    """★hook 事件寫不進去也要喊 telemetry-write-failed★(2026-09-08 r1 外家席 major)。

    S7 原本只蓋到治理帳那本。`record()` 把寫入錯誤吞成 False,而 `guard()` 完全不看回傳值
    ——磁碟滿、權限錯時 stderr 一個字都沒有,操作者只會看到 enforcement 慢慢變 stale,
    ★分不出是 hook 沒跑,還是帳壞了★。
    """
    import shutil as _sh, tempfile as _tf, subprocess as _sp, os as _os
    _need_src("scripts/hooks/claude/_hookevent.py")
    hookdir = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
    root = Path(_tf.mkdtemp(prefix="gctl-hwfail-"))
    try:
        _sp.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
        rt = root / "governance" / "runtime"; rt.mkdir(parents=True)
        log = rt / "hook-events.jsonl"; log.write_text("", encoding="utf-8")
        _break_for_write(log)
        probe = root / "p.py"
        probe.write_text(
            "import sys\n"
            "sys.path.insert(0, %r)\n" % str(hookdir) +
            "from _hookevent import guard\n"
            "def main():\n    return 0\n"
            "sys.exit(guard('H', __file__, main))\n", encoding="utf-8")
        r = _sp.run([sys.executable, str(probe)], cwd=str(root), capture_output=True, text=True, timeout=60)
        check("★寫不進去要在 stderr 明講★", "telemetry-write-failed" in r.stderr, r.stderr[-300:])
        check("★但 hook 自己的工作不受影響(rc 照舊)★", r.returncode == 0, str(r.returncode))
        check("★訊息要講明本業不受影響★", "不受影響" in r.stderr, r.stderr[-200:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_hook_event_write_failure_is_announced")


def t_double_skip_does_not_fully_open_the_gate():
    """★兩個跳閘不准疊成完整放行★(2026-09-08 r1 外家席 major,我實測屬實)。

    `--skip-bound-tests --note …` 讓合約測試閘回 skipped,再加 `LUMOS_SKIP_CODE_LOOP=1`
    跳掉留痕要求——兩層疊起來就是完整放行,★直接推翻「合約測試閘不可跳」這句話★。

    處置不是把話改小,是不准疊:合約測試閘已經被跳過時,那個環境變數失效。
    """
    import json as _j, os as _os, shutil as _sh, subprocess as _sp
    lumos_real = str(Path(__file__).resolve().parent / "lumos")
    d = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-dskip-"))
    try:
        (Path(d) / "app" / "pay.py").write_text(
            "def charge(x):\n    f = open('/dev/null')\n    return abs(x)\n", encoding="utf-8")
        _sp.run(["git", "-C", str(d), "add", "-A"], capture_output=True)
        _sp.run(["git", "-C", str(d), "-c", "user.email=t@t", "-c", "user.name=t",
                 "commit", "-qm", "high", "--no-verify"], capture_output=True)
        e = dict(_os.environ); e.pop("LUMOS_SKIP_BOUND_TESTS", None)
        e["LUMOS_SKIP_CODE_LOOP"] = "1"
        r = _sp.run([sys.executable, lumos_real, "code-loop", "check", "--diff", "HEAD~1..HEAD",
                     "--json", "--repo", str(d), "--skip-bound-tests", "--note", "外部 DB 不在"],
                    capture_output=True, text=True, env=e, timeout=180)
        v = _j.loads(r.stdout)
        check("★兩個跳閘一起用時不准完整放行★",
              r.returncode == 1 and v["blocked"], r.stdout + r.stderr[-400:])
        check("★而且要講清楚為什麼不接受★", "兩個跳閘" in r.stderr or "已經被跳過" in r.stderr,
              r.stderr[-300:])
    finally:
        _sh.rmtree(d, ignore_errors=True)
    print("  ✓ t_double_skip_does_not_fully_open_the_gate")
