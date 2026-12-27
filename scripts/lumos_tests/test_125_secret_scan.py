# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_125_secret_scan:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──

def t_secret_scan_registered():
    """[S46] 新頂層指令 secret-scan:已知閘名清單、--help、說明表、架構文件與指令參考的指令總數、子命令全覽、指令索引與〈代碼審與推送〉子檔都有它。
    預期值表 S46。應抓到的錯:加了指令卻漏登記一處(讀文件的人找不到、總數對不上、治理帳的閘名被當成打錯字)。"""
    import re
    import subprocess as sp
    mod = _load_lumos_module()
    check("S46 _KNOWN_GATES 有 secret-scan", "secret-scan" in mod._KNOWN_GATES, "")
    check("S46 本機帳名單登記了 secret-scan 的 skipped 與 passed", ("secret-scan", "skipped") in mod._GOV_LOCAL_PAIRS
          and ("secret-scan", "passed") in mod._GOV_LOCAL_PAIRS, "")
    h = sp.run([sys.executable, GRAPHCTL, "--help"], capture_output=True, text=True).stdout
    names = set((re.search(r"\{([a-z0-9,\-]+)\}", h) or [None, ""])[1].split(","))
    check("S46 --help 列出 secret-scan", "secret-scan" in names, h[-300:])
    sub = sp.run([sys.executable, GRAPHCTL, "secret-scan", "--help"], capture_output=True, text=True).stdout
    check("S46 secret-scan --help 列出四個參數", all(x in sub for x in ("--diff", "--push-remote", "--pushed-ref", "--push-state")), sub[:400])
    check("S46 說明表 HELP_WHEN 有 secret-scan", bool(mod.HELP_WHEN.get("secret-scan")), "")
    root = Path(GRAPHCTL).resolve().parent.parent
    arch = (root / "ARCHITECTURE.md").read_text(encoding="utf-8")
    ref = (root / "skills" / "lumos-project-notes" / "reference.md").read_text(encoding="utf-8")
    n = len(names)
    check("S46 ARCHITECTURE.md 的指令總數跟 --help 一樣", f"({n} 個頂層命令)" in arch, str(n))
    check("S46 reference.md 的指令總數跟 --help 一樣", f"子命令全覽（{n} 個頂層命令" in ref, str(n))
    full = ref[ref.find("子命令全覽"):]
    check("S46 reference.md 子命令全覽歸類裡有 secret-scan", "`secret-scan`" in full.split("\n", 1)[0], "")
    base = root / "skills" / "lumos-project-notes" / "commands"
    for f in ("INDEX.md", "06-代碼審與推送.md"):
        check(f"S46 {f} 有 secret-scan", "secret-scan" in (base / f).read_text(encoding="utf-8"), f)
    r = sp.run([sys.executable, GRAPHCTL, "secret-scan", "--diff", "不是範圍"], capture_output=True, text=True, cwd=str(root))
    check("S46 --diff 不是 A..B 的形狀 → 用法錯、離開碼 2", r.returncode == 2, f"rc={r.returncode} {(r.stdout + r.stderr)[-200:]}")

    repo = _ss_repo(None)
    head = _ss_sha(repo)
    for label, extra in (("只給 --push-remote", ["--push-remote", "origin"]), ("只給 --pushed-ref", ["--pushed-ref", "refs/heads/feat"]),
                         ("手動模式帶 --push-state", ["--push-state", str(repo / "st.json")])):
        rc, out = _ss_run(repo, "--diff", f"{head}..{head}", *extra)
        check(f"S46 {label} → 用法錯、離開碼 2", rc == 2 and "擋下" in out, f"rc={rc} {out[-200:]}")


def _ss_real_dir_hits(files):
    """真 gitleaks 的資料夾模式掃幾份內容(寫進新的暫存資料夾)→ [(規則, 起, 迄)]。前置斷言用:證明某份內容整支看有跨行命中、只看新增那一行沒有。"""
    import json as _j
    import shutil as _sh
    import subprocess as sp
    d = Path(tempfile.mkdtemp(prefix="gctl-ss-dir-"))
    try:
        for rel, body in files.items():
            p = d / "src" / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body, encoding="utf-8")
        rep = d / "r.json"
        sp.run([_ss_real(), "dir", "--no-banner", "--no-color", "--redact", "--exit-code", "7", "--report-format", "json", "--report-path", str(rep),
                "src"], cwd=str(d), capture_output=True, timeout=300)
        raw = rep.read_text(encoding="utf-8").strip() if rep.is_file() else ""
        return [(h["RuleID"], h["StartLine"], h["EndLine"]) for h in (_j.loads(raw) if raw else [])]
    finally:
        _sh.rmtree(d, ignore_errors=True)


def _ss_real_ml(rel, before, after):
    """真 gitleaks:遠端已有 before 那一版的 rel,新的一筆只把它改成 after → (離開碼, 輸出)。"""
    root = _ss_repo("block")
    _ss_commit(root, {rel: before}, "base content")
    _nh_git(root, "push", "-q", "origin", "feat")
    _ss_commit(root, {rel: after}, "change one line")
    return _ss_run(root, *_ss_push(root), real=True)


def _ss_rand(n, alphabet=None):
    import secrets
    import string
    return "".join(secrets.choice(alphabet or (string.ascii_letters + string.digits)) for _ in range(n))


def _ss_real_key(n, rel, shape, rule="generic-api-key"):
    """挑一個真 gitleaks 在這個形狀下報得出 rule 的隨機值。隨機 24 字的值約每 50 個有 1 個被工具自己的過濾吃掉
    (全是字母、或碰巧含常見英文字),直接用會讓測試偶發紅(2026-12-13 主線 CI 實例:S128 的值整支看 0 筆)。
    最多抽 8 次;都抽不到就回最後一個,讓測試的前置斷言照實紅,不靜默跳過。"""
    v = ""
    for _ in range(8):
        v = _ss_rand(n)
        if any(h[0] == rule for h in _ss_real_dir_hits({rel: shape(v)})):
            return v
    return v


def t_secret_scan_multiline_real_generic_key():
    """[S120] 真 gitleaks:遠端已有 `api_key:` 換行接一個假值的設定檔,新提交只把值那一行換成一串高熵字串 → 補掃報 generic-api-key(第 2 到 3 行)、擋。
    預期值表 S120。應抓到的錯:補掃外層只收含 PEM 開頭字樣的檔(第 2 輪加的字面預篩),工具內建的非私鑰跨行規則被整支篩掉、畫面說乾淨
    (代碼審 r3 g1、r1)。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    def shape(v):
        return f"service:\n  api_key:\n    {v}\n"
    val = _ss_real_key(32, "app.yml", shape)
    after = shape(val)
    whole, alone = _ss_real_dir_hits({"app.yml": after}), _ss_real_dir_hits({"only.txt": f"    {val}\n"})
    check("★前置★ S120 整支檔看:工具報 generic-api-key 第 2 到 3 行(跨行);只看新增的那一行:0 筆", ("generic-api-key", 2, 3) in whole and alone == [],
          f"{whole} {alone}")
    rc, out = _ss_real_ml("app.yml", "service:\n  api_key:\n    changeme\n", after)
    hl = _ss_hit_lines(out)
    check("S120 只換值那一行 → 擋、報 app.yml 第 2 到 3 行 [generic-api-key]", rc == 1 and len(hl) == 1 and "app.yml" in hl[0] and "第 2 到 3 行" in hl[0]
          and "generic-api-key" in hl[0], f"rc={rc} {out[-600:]}")


def t_secret_scan_multiline_real_k8s_secret():
    """[S125] 真 gitleaks:遠端已有一份 Kubernetes Secret(kind: Secret、data: 底下一個假值),新提交只把 data 底下那一行換成真的值 →
    補掃報 kubernetes-secret-yaml、擋。預期值表 S125。應抓到的錯:同 generic-api-key 那一列,字面預篩只認 PEM,
    這條工具內建的跨行規則被篩掉(代碼審 r3 q1)。"""
    import base64
    import os as _os
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    head = "apiVersion: v1\nkind: Secret\nmetadata:\n  name: db\ntype: Opaque\ndata:\n"
    line = "  dsn: " + base64.b64encode(_os.urandom(27)).decode() + "\n"
    whole, alone = _ss_real_dir_hits({"s.yaml": head + line}), _ss_real_dir_hits({"only.txt": line})
    multi = [h for h in whole if h[0] == "kubernetes-secret-yaml" and h[1] < h[2]]
    check("★前置★ S125 整支檔看:工具報 kubernetes-secret-yaml 跨行命中;只看新增的那一行:0 筆", len(multi) == 1 and alone == [], f"{whole} {alone}")
    rc, out = _ss_real_ml("k8s/s.yaml", head + "  dsn: changeme\n", head + line)
    hl = _ss_hit_lines(out)
    check("S125 只換 data 底下那一行 → 擋、報 k8s/s.yaml [kubernetes-secret-yaml]", rc == 1 and len(hl) == 1 and "k8s/s.yaml" in hl[0]
          and "kubernetes-secret-yaml" in hl[0], f"rc={rc} {out[-600:]}")


def t_secret_scan_multiline_real_pem_body():
    """[S126] 真 gitleaks:遠端已有一把私鑰,新提交只把中間的本體換成另一把(BEGIN、END 兩行沒動)→ 補掃報 private-key、擋。預期值表 S126。
    應抓到的錯:拿掉字面預篩時連私鑰也漏了(對照組:字面預篩在的時候這一列本來就擋)。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    ka, kb = _ss_pem(20), _ss_pem(20)
    body = "\n".join(kb.split("\n")[1:-2]) + "\n"
    whole, alone = _ss_real_dir_hits({"k.pem": kb}), _ss_real_dir_hits({"only.txt": body})
    check("★前置★ S126 整支檔看:工具報 private-key 跨行命中;只看換掉的本體:0 筆", any(h[0] == "private-key" and h[1] < h[2] for h in whole)
          and alone == [], f"{whole} {alone}")
    rc, out = _ss_real_ml("k.pem", ka, kb)
    hl = _ss_hit_lines(out)
    check("S126 只換私鑰中間 → 擋、報 k.pem [private-key]", rc == 1 and len(hl) == 1 and "k.pem" in hl[0] and "private-key" in hl[0], f"rc={rc} {out[-600:]}")


def t_secret_scan_untooled_refs_free():
    """[S101] 一次推 15 個指到遠端已有提交的 tag、budget_sec 1、帶同一支狀態檔逐一跑 → 每一個都「沒有要掃的」、離開碼 0、沒有一個被判沒掃;
    狀態檔的已用秒數一直是 0、逾時一直是否;狀態檔旁邊不留暫存檔。前置:15 個合計的實際秒數超過 budget_sec(用最小的輸入造出同一個條件,
    單跑約 30 秒;代碼審 r4 b1、k1、g1:原本 100 個 ref 要 160 秒以上、逼近執行器上限)。預期值表 S101。
    應抓到的錯:每個 ref 都把啟動 lumos 與 git 查詢的時間記進共用預算,沒東西要掃的 tag 推到第幾個就被判「時間已經用完」(代碼審 r3 b1、c2、r5、g2)。"""
    import json as _j
    import time as _t
    n, budget = 15, 1
    root, helper = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": budget}}), _ss_helper()
    for i in range(n):
        _nh_git(root, "tag", f"t{i}", "main")
    sd = Path(tempfile.mkdtemp(prefix="gctl-ss-state-"))
    st = sd / "st.json"
    outs, states = [], []
    t0 = _t.monotonic()
    for i in range(n):
        rc, out = _ss_run(root, *_ss_push(root, ref=f"refs/tags/t{i}", tip="main", state=st), helper=helper)
        outs.append((rc, out))
        states.append(_j.loads(st.read_text(encoding="utf-8")) if st.is_file() else {})
    wall = _t.monotonic() - t0
    check(f"★前置★ S101 {n} 個 ref 逐一跑完的實際秒數超過 budget_sec 的 {budget} 秒(不然測不出沒東西要掃的 ref 有沒有吃共用預算)", wall > budget,
          f"{wall:.1f}s")
    bad = [(i, rc, out[-200:]) for i, (rc, out) in enumerate(outs) if rc != 0 or "沒有要掃的" not in out or "沒掃" in out]
    check(f"S101 {n} 個都「沒有要掃的」、離開碼 0、沒有一個被判沒掃", len(outs) == n and bad == [] and _ss_calls(helper, None) == [], str(bad[:2]))
    check("S101 狀態檔的已用秒數一直是 0、逾時一直是否", all(s.get("used") == 0.0 and s.get("timed_out") is False for s in states),
          str([s.get("used") for s in states[:5]] + [s.get("used") for s in states[-3:]]))
    check("S101 狀態檔旁邊沒有留下暫存檔", sorted(p.name for p in sd.iterdir()) == ["st.json"], str(list(sd.iterdir())))


def t_secret_scan_tool_refs_share_budget():
    """[S121] 共用預算只算要叫工具的 ref:budget_sec 3、同一支狀態檔,第一個 ref 有新提交、工具睡 2 秒 → 乾淨、已用秒數至少 2;第二個 ref 也有新提交、
    工具睡 2 秒 → 逾時、沒掃;第三個 ref 有新提交 → 不叫工具、判「時間已經用完」沒掃;第四個 ref 是指到遠端已有提交的 tag → 照樣「沒有要掃的」、
    離開碼 0,已用秒數不變。預期值表 S121。
    應抓到的錯:真的叫工具的 ref 用掉的時間沒累計(後面的 ref 各等一輪);或時間用完之後連沒東西要掃的 ref 也一起擋(代碼審 r3 乙組)。"""
    import json as _j
    root, helper = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": 3}}), _ss_helper()
    for b in ("b1", "b2", "b3"):
        _nh_git(root, "checkout", "-q", "-b", b, "main")
        _ss_commit(root, {f"{b}.txt": f"{b}\n"}, b)
    _nh_git(root, "tag", "t0", "main")
    st = Path(tempfile.mkdtemp(prefix="gctl-ss-state-")) / "st.json"

    def used():
        return (_j.loads(st.read_text(encoding="utf-8")) if st.is_file() else {}).get("used")
    _ss_plan(helper, scanned=1, sleep=2)
    rc1, out1 = _ss_run(root, *_ss_push(root, ref="refs/heads/b1", tip="b1", state=st), helper=helper)
    u1 = used()
    check("★前置★ S121 第一個 ref 要掃 1 筆、叫了工具、乾淨", rc1 == 0 and _ss_n(out1) == 1 and len(_ss_calls(helper)) == 1 and "秘密掃描:乾淨" in out1,
          f"rc={rc1} {out1[-300:]}")
    check("S121 第一個 ref 之後已用秒數至少 2(工具睡的 2 秒)", isinstance(u1, float) and u1 >= 2.0, str(u1))
    rc2, out2 = _ss_run(root, *_ss_push(root, ref="refs/heads/b2", tip="b2", state=st), helper=helper)
    check("S121 第二個 ref 剩不到 1 秒、工具睡 2 秒 → 逾時、沒掃、離開碼 1", rc2 == 1 and "沒掃" in out2 and "逾時" in out2, f"rc={rc2} {out2[:300]}")
    _ss_plan(helper, scanned=1)
    rc3, out3 = _ss_run(root, *_ss_push(root, ref="refs/heads/b3", tip="b3", state=st), helper=helper)
    u3 = used()
    check("S121 第三個 ref 有新提交 → 不叫工具、沒掃、訊息含「時間已經用完」", rc3 == 1 and "時間已經用完" in out3 and _ss_calls(helper, None) == [],
          f"rc={rc3} {out3[:300]}")
    rc4, out4 = _ss_run(root, *_ss_push(root, ref="refs/tags/t0", tip="main", state=st), helper=helper)
    check("S121 第四個 ref 沒東西要掃 → 時間用完了也照樣「沒有要掃的」、離開碼 0、不叫工具", rc4 == 0 and "沒有要掃的" in out4 and "沒掃" not in out4
          and _ss_calls(helper, None) == [], f"rc={rc4} {out4[:300]}")
    check("S121 沒東西要掃的 ref 不動已用秒數", used() == u3 and isinstance(u3, float) and u3 > u1, f"{u1} {u3} {used()}")
    st.write_text(_j.dumps({"tips": [], "used": 3.0, "timed_out": False}), encoding="utf-8")
    _ss_plan(helper, scanned=1)
    rc5, out5 = _ss_run(root, *_ss_push(root, ref="refs/heads/b3", tip="b3", state=st), helper=helper)
    check("S121 邊界:已用秒數剛好等於 budget_sec(沒標逾時)→ 也算用完、不叫工具、「時間已經用完」",
          rc5 == 1 and "時間已經用完" in out5 and _ss_calls(helper, None) == [], f"rc={rc5} {out5[:300]}")
    st.write_text(_j.dumps({"tips": [], "used": 0.0, "timed_out": False}), encoding="utf-8")
    _ss_plan(helper, scanned=1, version="8.0.0", version_sleep=1.5)
    rc6, out6 = _ss_run(root, *_ss_push(root, ref="refs/heads/b3", tip="b3", state=st), helper=helper)
    check("S121 確定要叫工具之後才發現工具太舊(問版本花了 1.5 秒)→ 沒檢查,問版本那 1.5 秒也記進已用秒數",
          rc6 == 3 and "沒檢查" in out6 and isinstance(used(), float) and used() >= 1.4, f"rc={rc6} used={used()} {out6[:300]}")


class _SsCountSeq(list):
    """查區間索引時被讀了幾個元素(照位置讀、逐個走訪都算)。計數放在索引本身:查詢怎麼寫都逃不過。"""
    n = 0

    def __getitem__(self, i):
        _SsCountSeq.n += len(range(*i.indices(len(self)))) if isinstance(i, slice) else 1
        return list.__getitem__(self, i)

    def __iter__(self):
        for x in list.__iter__(self):
            _SsCountSeq.n += 1
            yield x


def t_secret_scan_spans_index_edges():
    """[S122] 補掃的區間索引(_ss_spans 建、_ss_overlaps 查)在邊界上的答案,與查一次讀索引幾個元素。預期值表 S122 兩列。
    邊界:只改 BEGIN 行(新增區段在命中的第一行)、只改 END 行(新增區段在命中的最後一行)、一段包住另一段(要靠「到目前為止的最大迄點」)、
    相鄰但不相交(前一段迄點緊貼、後一段起點緊貼)。
    應抓到的錯:bisect_right 改成 bisect_left(只改 END 行的私鑰放過)、>= 改成 >(只改 BEGIN 行的放過)、最大迄點改成只記這一段的迄點
    (被包住的短段擋住長段,中間的命中放過;代碼審 r3 c1);查詢改回逐筆線性掃(代碼審 r3 k1)。"""
    m = _ss_mut_mod()
    for label, ranges, q, want in (("只改 BEGIN 行:新增區段只有第 1 行,命中第 1 到 30 行", [(1, 1)], (1, 30), True),
                                   ("只改 END 行:新增區段只有第 30 行,命中第 1 到 30 行", [(30, 30)], (1, 30), True),
                                   ("只改 END 行、前面另有一段不相干的新增", [(-5, -3), (30, 30)], (1, 30), True),
                                   ("一段包住另一段:[1,100] 與 [5,6],查 50 到 60", [(1, 100), (5, 6)], (50, 60), True),
                                   ("一段包住另一段、後面還有一段:查兩段中間的 150 到 160", [(1, 100), (5, 6), (200, 300)], (150, 160), False),
                                   ("相鄰不相交:前一段迄點 4、查 5 到 9", [(1, 4)], (5, 9), False),
                                   ("相鄰不相交:後一段起點 10、查 5 到 9", [(10, 12)], (5, 9), False),
                                   ("起點重合:[5,5] 查 5 到 9", [(5, 5)], (5, 9), True),
                                   ("迄點重合:[9,12] 查 5 到 9", [(9, 12)], (5, 9), True)):
        got = m._ss_overlaps(m._ss_spans(ranges), *q)
        check(f"S122 {label} → {'重疊' if want else '不重疊'}", got is want, f"{ranges} {q} → {got}")
    n = 2000
    a, mx = m._ss_spans([(10 * i, 10 * i + 2) for i in range(n)])
    sp = (_SsCountSeq(a), _SsCountSeq(mx))
    _SsCountSeq.n = 0
    ans = [m._ss_overlaps(sp, 10 * i + 5, 10 * i + 6) for i in range(n)]
    reads = _SsCountSeq.n
    check("★前置★ S122 查詢真的讀了索引、而且都落在兩段中間(全部不重疊)", reads > 0 and not any(ans), str(reads))
    check(f"S122 {n} 段、{n} 次查詢讀索引的元素總數不超過 {20 * n}(每次約對數次)", reads <= 20 * n, str(reads))


class _SsEqCount(str):
    """數被拿來比相等幾次的提交編號(驗判重是不是逐一比)。"""
    n = 0

    def __eq__(self, other):
        _SsEqCount.n += 1
        return str.__eq__(self, other)

    __hash__ = str.__hash__


def t_secret_scan_group_many_commits():
    """[S124] 同一個指紋出現在很多筆提交時,合併命中的判重是常數時間、輸出照第一次出現的順序:2000 筆時比相等的次數不超過 4000;
    4 萬筆時 2 秒內合完,列出的提交照出現順序、同一筆只列一次。預期值表 S124。
    應抓到的錯:判重用清單逐一比(平方級:4 萬筆 12.9 秒、8 萬筆 51.8 秒,而且在工具跑完之後、不看時間上限;代碼審 r3 r2)。"""
    m = _ss_mut_mod()
    k = "secret:" + "a" * 16
    n = 2000
    hits = [{"key": k, "rule": "r", "file": "f", "start": 1, "end": 1, "no_key": None, "commit": _SsEqCount(f"{i:040x}")} for i in range(n)]
    _SsEqCount.n = 0
    g = m._ss_group(hits, {})
    check("★前置★ S124 2000 筆合成一筆、列 2000 筆提交", len(g) == 1 and len(g[0]["commits"]) == n, str(len(g)))
    check(f"S124 2000 筆不同提交:比相等的次數不超過 {2 * n}", _SsEqCount.n <= 2 * n, str(_SsEqCount.n))
    n = 40000
    shas = [f"{i:040x}" for i in range(n)]
    hits = [{"key": k, "rule": "r", "file": "f", "start": 1, "end": 1, "no_key": None, "commit": c} for c in shas + shas[:5]]
    t0 = _cpu_now()
    g = m._ss_group(hits, {})
    took = _cpu_now() - t0
    check("S124 4 萬筆同指紋(其中 5 筆重複出現)→ 2 秒內合完", took < 2.0, f"{took:.2f}s")
    check("S124 列出的提交照第一次出現的順序、同一筆只列一次", len(g) == 1 and g[0]["commits"] == shas, str(len(g[0]["commits"]) if g else None))


def t_secret_scan_remote_name_glob():
    """[S123] 遠端名含 git 樣式的萬用字元(* ? [ \\)時 → 不信遠端追蹤分支、只排除遠端舊值走得到的,訊息講萬用字元;
    遠端名 `o*`(用 git config 直接設,git remote add 不收這種名字)而 origin 已有一筆帶權杖的提交 → 照掃、擋。預期值表 S123。
    應抓到的錯:`--remotes=o*` 被 git 當成樣式、吃到 origin 的追蹤分支,把 origin 已有的提交當成要推去的地方已有,說「沒有要掃的」(代碼審 r3 q2)。"""
    helper = _ss_helper()
    root = _ss_repo("block")
    c, _tok = _ss_leak(root, "leak.env")
    _nh_git(root, "push", "-q", "origin", "feat")
    _nh_git(root, "fetch", "-q", "origin")
    _nh_git(root, "config", "remote.o*.url", str(_ss_bare()))
    pat = _nh_git(root, "rev-list", "--count", "HEAD", "--not", "--remotes=o*").stdout.strip()
    listed = _nh_git(root, "remote").stdout.split()
    check("★前置★ S123 git 列得出遠端 o*,而 --remotes=o* 把 origin 的追蹤分支也算進去(數到 0 筆)", "o*" in listed and pat == "0", f"{listed} {pat}")
    _ss_plan(helper, scanned=2, hits=[_ss_hit(c, "leak.env", 1)])
    rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/feat", remote="o*"), helper=helper)
    lo = _ss_arg((_ss_calls(helper) or [{"argv": []}])[0], "--log-opts") or ""
    check("S123 推去 o* → 擋、報 leak.env、訊息講萬用字元、沒拿遠端追蹤分支排除", rc == 1 and any("leak.env" in ln for ln in _ss_hit_lines(out))
          and "萬用字元" in out and "沒拿遠端追蹤分支排除" in out, f"rc={rc} {out[:500]}")
    check("S123 log 參數沒有 --remotes", bool(lo) and "--remotes" not in lo, lo)
    for name in ("o?", "o[x]", "o\\x"):
        _nh_git(root, "config", f"remote.{name}.url", str(_ss_bare()))
        _ss_plan(helper, scanned=2, hits=[_ss_hit(c, "leak.env", 1)])
        rc, out = _ss_run(root, *_ss_push(root, ref="refs/heads/feat", remote=name), helper=helper)
        check(f"S123 遠端名 {name} → 也不信追蹤分支、擋", rc == 1 and "萬用字元" in out, f"rc={rc} {out[:300]}")


_SS_WRAP = r'''#!__PY__
import json, os, sys
a = sys.argv[1:]
if a and a[0] == "dir":
    n = files = 0
    for d, _s, fs in os.walk(a[-1]):
        for f in fs:
            if os.path.relpath(d, a[-1]).split(os.sep)[0] == "probe":      # 探針不算交給它的片段
                continue
            files += 1
            with open(os.path.join(d, f), "rb") as fh:
                n += sum(1 for ln in fh.read().split(b"\n") if ln.strip())
    with open(__LOG__, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"nonblank": n, "files": files}) + "\n")
os.execv(__REAL__, [__REAL__] + a)
'''


def _ss_real_wrap():
    """包一層真 gitleaks(放在 PATH 最前面):資料夾模式那一次先數交給它的檔與非空行數、記進 log,再原樣換成真工具 → (要給的 env, log 路徑)。"""
    import os as _os
    d = Path(tempfile.mkdtemp(prefix="gctl-ss-wrap-"))
    (d / "bin").mkdir()
    log = d / "dir.jsonl"
    exe = d / "bin" / "gitleaks"
    exe.write_text(_SS_WRAP.replace("__PY__", sys.executable).replace("__LOG__", repr(str(log))).replace("__REAL__", repr(_ss_real())),
                   encoding="utf-8")
    _os.chmod(exe, 0o755)
    return {"PATH": str(d / "bin") + _os.pathsep + _os.environ.get("PATH", _os.defpath)}, log


def _ss_wrap_rows(log):
    import json as _j
    return [_j.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()] if log.is_file() else []


def t_secret_scan_multiline_window_real():
    """[S127] 真 gitleaks:一支 3000 行、每行一個既有 api_key 的檔(範圍之前就提交了),範圍內 200 筆提交各把其中一行改成不是秘密的一行 →
    補掃交給工具的只有每個版本「碰到的位置」前後各 _SS_ML_CTX 行(其餘換成空行),乾淨、離開碼 0、CPU 時間 150 秒內;補掃只叫一次、寫 200 份。
    預期值表 S127。應抓到的錯:補掃把改到的檔整份交給工具,檔裡既有的單行命中乘上版本數,報告寫爆或記憶體超過上限、正常推送被判沒掃
    (代碼審 r4 r1、g2);暫存裡留整份專案檔的明文(代碼審 r4 s1)。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    k = getattr(_load_lumos_module(), "_SS_ML_CTX", 64)
    rows = [f'api_key = "{_ss_rand(40)}"' for _ in range(3000)]
    root = _ss_repo("block")
    _ss_commit(root, {"fx.txt": "\n".join(rows) + "\n"}, "existing keys")
    _nh_git(root, "push", "-q", "origin", "feat")
    tip, text = _ss_sha(root), ""
    for i, j in enumerate(range(7, 3000, 15)):
        rows[j] = f"note_{i} = 1"
        text += _ss_fi_commit("refs/heads/feat", f"e{i}", tip if i == 0 else None, [("fx.txt", "\n".join(rows) + "\n")])
    _ss_fast_import(root, text)
    _nh_git(root, "reset", "-q", "--hard", "feat")
    env, log = _ss_real_wrap()
    t0 = _cpu_now()
    rc, out = _ss_run(root, *_ss_push(root), real=True, env=env)
    cpu = _cpu_now() - t0
    got = _ss_wrap_rows(log)
    check("★前置★ S127 範圍是 200 筆提交、每筆都改了 fx.txt、補掃被叫了一次、寫了 200 份", _ss_n(out) == 200 and len(got) == 1 and got[0]["files"] == 200,
          f"{_ss_n(out)} {got} {out[:300]}")
    check("S127 乾淨、離開碼 0(檔裡既有的單行命中不重報、也不把工具撐爆)", rc == 0 and "秘密掃描:乾淨" in out, f"rc={rc} {out[:400]}")
    check(f"S127 交給工具的非空行數不超過 200 ×(2×{k}+1)(只有改動附近;整份是 60 萬行)", bool(got) and got[0]["nonblank"] <= 200 * (2 * k + 1),
          str(got))
    # 真 gitleaks 用好幾顆核心:正常約 26 秒 CPU(牆鐘約 7 秒);上限取約 6 倍,跟原本牆鐘 50 秒的倍數相當。交給工具多少行由上一條直接數
    check("S127 用掉的 CPU 時間在 150 秒內(工具加上自己;多核心合計)", cpu < 150, f"{cpu:.1f}s")


def t_secret_scan_multiline_delete_only_real():
    """[S128] 真 gitleaks:同一次推送裡,提交 A 新增三行(鍵、一行註解、值),提交 B 只刪掉中間那行註解(鍵與值變成相鄰)→ 擋、報 conf.py 第 1 到 2 行。
    只刪不增的區塊,把刪除點在新檔裡相鄰的上下兩行算「碰到」。預期值表 S128。
    應抓到的錯:只刪不增的區塊整個不算碰到,刪掉鍵與值中間一行湊成的跨行秘密畫面說乾淨、真推上遠端(代碼審 r4 q1)。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    def shape(v):
        return f'api_token =\n"{v}"\n'
    val = _ss_real_key(24, "conf.py", shape)
    joined = shape(val)
    whole, split = _ss_real_dir_hits({"conf.py": joined}), _ss_real_dir_hits({"conf.py": f'api_token =\n# fill in below\n"{val}"\n'})
    check("★前置★ S128 鍵與值相鄰時工具報 generic-api-key 第 1 到 2 行;中間夾一行註解時 0 筆", ("generic-api-key", 1, 2) in whole and split == [],
          f"{whole} {split}")
    root = _ss_repo("block")
    _ss_commit(root, {"conf.py": f'api_token =\n# fill in below\n"{val}"\n'}, "A: key, comment, value")
    _ss_commit(root, {"conf.py": joined}, "B: drop the comment")
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    hl = _ss_hit_lines(out)
    check("S128 A、B 一起推 → 擋、報 conf.py 第 1 到 2 行 [generic-api-key]", rc == 1 and len(hl) == 1 and "conf.py" in hl[0] and "第 1 到 2 行" in hl[0]
          and "generic-api-key" in hl[0], f"rc={rc} {out[-500:]}")


def t_secret_scan_multiline_pem_edges_real():
    """[S129] 真 gitleaks:52 行的私鑰(50 行本體,4096 位元 RSA 的量級),遠端已有壞掉的或另一把的版本,新提交只改 BEGIN 行、只改 END 行、
    只改中間一行 → 三種都擋、報 k.pem 第 1 到 52 行 [private-key]。預期值表 S129。
    應抓到的錯:交給工具的窗口太小(前後行數蓋不住一把私鑰),只改頭或尾一行時另一端被換成空行、工具看不到完整的私鑰(代碼審 r4 甲組)。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    key = _ss_pem(50)
    rows = key.split("\n")
    check("★前置★ S129 私鑰 52 行", key.count("\n") == 52 and rows[0].startswith("-----BEGIN") and rows[51].startswith("-----END"), str(len(rows)))
    other = _ss_pem(50).split("\n")
    for label, before in (("只改 BEGIN 行(遠端那一版開頭少一個連字號)", "\n".join(["----BEGIN RSA PRIVATE KEY-----"] + rows[1:])),
                          ("只改 END 行(遠端那一版結尾少一個連字號)", "\n".join(rows[:51] + ["-----END RSA PRIVATE KEY----"] + rows[52:])),
                          ("只改中間一行(遠端那一版是另一把、只差第 26 行)", "\n".join(rows[:25] + [other[25]] + rows[26:]))):
        check(f"★前置★ S129 {label}:遠端那一版自己沒有完整的私鑰命中" if "連字號" in label else f"★前置★ S129 {label}:兩版只差一行",
              not any(h[0] == "private-key" for h in _ss_real_dir_hits({"k.pem": before})) if "連字號" in label
              else sum(a != b for a, b in zip(before.split("\n"), rows)) == 1, label)
        rc, out = _ss_real_ml("k.pem", before, key)
        hl = _ss_hit_lines(out)
        check(f"S129 {label} → 擋、報 k.pem 第 1 到 52 行 [private-key]", rc == 1 and len(hl) == 1 and "k.pem" in hl[0] and "第 1 到 52 行" in hl[0]
              and "private-key" in hl[0], f"rc={rc} {out[-500:]}")


def t_secret_scan_touched_window_edges():
    """[S130] 「碰到的位置」與交給工具的窗口直接餵(真 git):只刪不增的區塊算刪除點在新檔裡相鄰的上下兩行(刪在開頭只有第 1 行、刪在結尾是最後一行
    與它下一行);新增與改寫算新增的那幾行;本機 diff.interHunkContext=10 不把兩處改動併成一塊;同一對物件在兩筆提交裡出現只算一次;
    git 失敗 → 沒掃;截止時間已過 → 沒掃、標逾時;查不到那一對物件(例:符號連結改成一般檔、本機讀不出那一筆)→ 整支檔都算碰到。
    窗口:碰到的位置前後各 _SS_ML_CTX 行照留、再外面一行換成空行、行數不變、檔頭檔尾不越界、幾個位置取聯集;事後判命中與窗口用同一支函式。
    預期值表 S130 三列。應抓到的錯:只刪不增的區塊被濾掉(代碼審 r4 q1);相鄰兩行算錯一行;窗口差一行;事後判命中另算一套(兩處對不上)。"""
    import time as _t
    m = _ss_mut_mod()
    k = getattr(m, "_SS_ML_CTX", None)
    check("★前置★ S130 窗口常數存在、只改一端時蓋得住 257 行的私鑰區塊(代碼審 r5 b1:常見的最長私鑰區塊)", isinstance(k, int) and k >= 256, str(k))
    if not isinstance(k, int):
        return
    root = _ss_repo("block")
    base = "".join(f"r{i}\n" for i in range(1, 11))
    _ss_commit(root, {"f.txt": base}, "base")
    cases = []

    def step(label, body, want):
        old = _nh_git(root, "rev-parse", "HEAD:f.txt").stdout.strip()
        c = _ss_commit(root, {"f.txt": body}, label)
        cases.append((label, c, old, _nh_git(root, "rev-parse", "HEAD:f.txt").stdout.strip(), want))
        return body
    rows = base.splitlines(keepends=True)
    b = step("刪掉第 5 行", "".join(rows[:4] + rows[5:]), [(4, 5)])
    rows = b.splitlines(keepends=True)
    b = step("刪掉第 1 行", "".join(rows[1:]), [(1, 1)])
    rows = b.splitlines(keepends=True)
    b = step("刪掉最後一行", "".join(rows[:-1]), [(7, 8)])
    rows = b.splitlines(keepends=True)
    b = step("第 3 行後面插兩行", "".join(rows[:3] + ["n1\n", "n2\n"] + rows[3:]), [(4, 5)])
    rows = b.splitlines(keepends=True)
    _nh_git(root, "config", "diff.interHunkContext", "10")
    b = step("改第 1 行與第 6 行(中間沒動的不算)", "".join(["X\n"] + rows[1:5] + ["Y\n"] + rows[6:]), [(1, 1), (6, 6)])
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ss-touch-"))
    pairs = {(o, n) for _l, _c, o, n, _w in cases}
    got = m._ss_touched(str(root), str(tmp), [c for _l, c, _o, _n, _w in cases] * 2, _t.monotonic() + 60, pairs)
    for label, _c, old, new, want in cases:
        check(f"S130 {label} → 碰到 {want}", got.get((old, new)) == want, str(got.get((old, new))))
    check("S130 同一對物件在兩筆提交裡都出現 → 只算一次(不重複)", all(len(got.get((o, n), [])) == len(w) for _l, _c, o, n, w in cases), str(got))
    check("S130 本機讀不出的那一筆 → git 不報錯也不給(那幾對物件查不到,由下面「整支檔都算碰到」接住)",
          m._ss_touched(str(root), str(tmp), ["f" * 40], _t.monotonic() + 60, pairs) == {}, "")
    kind, e = _ss_mut_raises(lambda: m._ss_touched(str(tmp / "not-a-repo"), str(tmp), [cases[0][1]], _t.monotonic() + 60, pairs))
    check("S130 git 失敗(不是版本庫)→ 沒掃、不標逾時", kind == "_SsNotScanned" and not e.timed_out, f"{kind} {e}")
    kind, e = _ss_mut_raises(lambda: m._ss_touched(str(root), str(tmp), [cases[0][1]], _t.monotonic() - 1, pairs))
    check("S130 截止時間已過 → 沒掃、標逾時", kind == "_SsNotScanned" and e.timed_out, f"{kind} {e}")
    check("S130 查不到那一對物件 → 整支檔都算碰到", m._ss_touched_at({}, "a" * 40, "b" * 40, 7) == [(1, 7)]
          and m._ss_touched_at({("a" * 40, "b" * 40): [(2, 3)]}, "a" * 40, "b" * 40, 7) == [(2, 3)], "")
    body = b"".join(b"L%d\n" % i for i in range(1, 301))
    n = body.count(b"\n") + 1
    for label, rs, keep in (("中間一處:第 150 行", [(150, 150)], set(range(150 - k, 150 + k + 1))),
                            ("靠檔頭:第 2 行", [(2, 2)], set(range(1, 2 + k + 1))),
                            ("靠檔尾:第 299 到 300 行", [(299, 300)], set(range(299 - k, 301))),
                            ("兩處取聯集", [(100, 100), (250, 251)], set(range(100 - k, 100 + k + 1)) | set(range(250 - k, 251 + k + 1)))):
        keep &= set(range(1, 301))
        w = m._ss_ml_window(body, rs)
        lines = w.split(b"\n")
        kept = {i + 1 for i, ln in enumerate(lines) if ln}
        check(f"S130 窗口 {label}:行數不變、留下的剛好是前後各 {k} 行", len(lines) == n and kept == keep,
              f"{len(lines)} {sorted(keep ^ kept)[:6]}")
        check(f"S130 窗口 {label}:留下的行內容照原檔", all(lines[i - 1] == b"L%d" % i for i in kept), "")
    calls = []
    real_at = m._ss_touched_at

    def spy(*a):
        calls.append(a[1:3])
        return real_at(*a)
    m._ss_touched_at = spy
    c, old, o = "c" * 40, "9" * 40, "1" * 40
    blobs = {"got": {o: body}, "order": [], "names": {}, "late": False}
    m._ss_touched = lambda *a, **kw: {(old, o): [(150, 150)]}
    err = tmp / "e.err"
    err.write_text("", encoding="utf-8")
    seen_body = {}

    def spawn(argv, t, name, timeout, env_edit, rss=False, cwd=None):
        seen_body["b"] = (tmp / "ml" / "0" / "k.txt").read_bytes()
        (tmp / "ml-report.json").write_text('[{"RuleID":"r","File":"ml/0/k.txt","StartLine":151,"EndLine":152,"Commit":""},'
                                            '{"RuleID":"r","File":"ml/0/k.txt","StartLine":21,"EndLine":22,"Commit":""}]', encoding="utf-8")
        return m._SS_EXIT_HIT, None, str(err)
    m._ss_spawn_wait = spawn
    out = m._ss_multiline("/nonexistent", "gitleaks", str(tmp), {c: [(b"k.txt", o, b"100644", old)]}, blobs, [], _t.monotonic() + 60, None, {})[0]
    check("S130 補掃寫進暫存的就是窗口那一份,前面墊一個空行", seen_body.get("b") == b"\n" + m._ss_ml_window(body, [(150, 150)]), "")
    check("S130 事後判命中與窗口用同一支函式算碰到的位置(兩處都叫它)", calls.count((old, o)) >= 2, str(calls))
    check("S130 碰到第 150 行的命中算、沒碰到的(第 20 到 21 行)不算", [(h["start"], h["end"]) for h in out] == [(150, 151)], str(out))
    import shutil as _sh
    _sh.rmtree(tmp, ignore_errors=True)


def t_secret_scan_git_each_follows_budget():
    """[S131] 叫工具之前每一次 git 查詢的上限是 20 秒與 budget_sec 取大的:budget_sec 45 → 算範圍與數提交的每一次 git 查詢拿到 45;
    budget_sec 5 → 20;超過上限才沒回結果 → 沒掃、不標逾時,原因與出路都講調高 budget_sec 可放寬。預期值表 S131 兩列。
    應抓到的錯:git 查詢固定 20 秒、調 budget_sec 也放寬不了,十幾萬筆的首推只剩整道略過(代碼審 r4 c1)。"""
    import time as _t
    m = _ss_mut_mod()
    check("S131 上限 = max(20, budget_sec)", [m._ss_git_each(b) for b in (1, 19, 20, 21, 45)] == [20, 20, 20, 21, 45],
          str([m._ss_git_each(b) for b in (1, 19, 20, 21, 45)]))
    root = _ss_repo("block")
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    tip = _ss_sha(root)
    real = m._lens_git
    seen = []

    def spy(repo_root, *args, timeout=20, **kw):
        seen.append((args[:2], timeout))
        return real(repo_root, *args, timeout=timeout, **kw)
    m._lens_git = spy
    m._ss_scope(str(root), tip, remote="origin", pushed_ref="refs/heads/feat", old="0" * 40, each=45)
    m._ss_count(str(root), [tip], 45)
    m._lens_git = real
    check("★前置★ S131 算範圍與數提交問了遠端、網址、淺層邊界檔、列提交、列改動", len(seen) >= 5
          and {a[:1] for a, _t2 in seen} >= {("remote",), ("rev-parse",), ("rev-list",), ("diff-tree",)}, str(seen))
    check("S131 budget_sec 45 → 每一次都拿到 45", all(t2 == 45 for _a, t2 in seen), str(seen))
    for budget, want in ((45, 45), (5, 20)):
        root = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": budget}})
        _ss_commit(root, {"a.txt": "a\n"}, "a")
        mm = _ss_mut_mod()
        got = []
        real_count = mm._ss_count

        def count(repo_root, args, each, _r=real_count):
            got.append(each)
            return _r(repo_root, args, each)
        mm._ss_count = count
        cnt_t = []
        real_g = mm._lens_git

        def spy_cnt(repo_root, *a, timeout=20, _r=real_g, **kw):
            if a[:2] == ("rev-list", "--count"):
                cnt_t.append(timeout)
            return _r(repo_root, *a, timeout=timeout, **kw)
        mm._lens_git = spy_cnt
        helper = _ss_helper()
        _ss_plan(helper, scanned=1)
        args = _ss_push(root)
        rc, out = _ss_inproc(mm, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat")
        mm._lens_git = real_g
        check(f"S131 設定 budget_sec {budget} → 數提交的上限是 {want}", got == [want] and rc == 0, f"{got} rc={rc} {out[-200:]}")
        check(f"S131 設定 budget_sec {budget} →「排除了幾筆」那一次 rev-list --count 的上限也是 {want}(有排除才會問)",
              "排除了" in out and cnt_t == [want], f"{cnt_t} {out[-200:]}")
    root = _ss_repo({"secret_scan": {"gate": "block", "budget_sec": 1}})
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    mm = _ss_mut_mod()
    mm._SS_GIT_EACH = 0
    real = mm._lens_git

    def slow(repo_root, *args, timeout=20, **kw):
        if args[:2] == ("rev-list", "--parents"):
            t_end = _t.monotonic() + timeout + 0.05
            while _t.monotonic() < t_end:
                _t.sleep(0.01)
            return None
        return real(repo_root, *args, timeout=timeout, **kw)
    mm._lens_git = slow
    helper = _ss_helper()
    _ss_plan(helper, scanned=1)
    st = Path(tempfile.mkdtemp(prefix="gctl-ss-state-")) / "st.json"
    args = _ss_push(root, state=st)
    rc, out = _ss_inproc(mm, root, helper=helper, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat", push_state=str(st))
    import json as _j
    d = _j.loads(st.read_text(encoding="utf-8")) if st.is_file() else {}
    reason = next((ln for ln in out.splitlines() if "沒掃" in ln), "")
    check("S131 列提交超過上限才沒回結果 → 沒掃、離開碼 1、原因講超過 1 秒與調高 budget_sec", rc == 1 and "超過 1 秒" in reason and "budget_sec" in reason
          and "無關" not in out, f"rc={rc} {out[:500]}")
    check("S131 出路那幾行也有調高 budget_sec 那一句", "budget_sec 調高" in out, out[-500:])
    check("S131 不標逾時(這一步不吃共用預算)", d.get("timed_out") is False and d.get("used") == 0.0, str(d))


def _ss_pgp(n):
    """一段亂數的假 PGP 私鑰區塊的各行:BEGIN 行、一行空白(外殼標頭結束)、n 行 64 字的亂數、END 行。"""
    import base64
    import os as _os
    body = base64.b64encode(_os.urandom(48 * n)).decode()
    return ([_SS_PGP_BEG, ""] + [body[i:i + 64] for i in range(0, len(body), 64)]
            + [_SS_PGP_END])


def t_secret_scan_multiline_long_block_real():
    """[S132] 真 gitleaks:一百多行到兩百五十多行的跨行私鑰只改一端或只改中段時,補掃交給工具的窗口(碰到的位置前後各 _SS_ML_CTX 行)蓋得住整段:
    110 行本體的 PGP 私鑰區塊,第一筆提交 END 行少一個連字號、第二筆只補回來(分開推與兩筆同一次推都擋);98 行本體的 RSA PEM 只把 BEGIN 行補對;
    150 行的私鑰只改第 75 行;257 行的私鑰只把 END 行補對(窗口剛好蓋到 BEGIN)。照實講的限制:258 行的私鑰只把 END 行補對 → 判乾淨
    (窗口再放大時這一列翻紅,提醒改計劃與家筆記的寫法)。預期值表 S132。
    應抓到的錯:窗口只留前後各 64 行(或 128 行)時,4096 位元主鑰加副鑰的 PGP 私鑰區塊這種一百多行的完整私鑰只改一行就被判乾淨、真推上遠端
    (代碼審 r5 b1、s1、q2)。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)

    def broken_end(rows):
        return rows[:-1] + [rows[-1][:-1]]

    def blocked(rc, out, rel, n):
        hl = _ss_hit_lines(out)
        return rc == 1 and len(hl) == 1 and rel in hl[0] and f"第 1 到 {n} 行" in hl[0] and "private-key" in hl[0]
    pgp = _ss_pgp(110)
    good, bad = "\n".join(pgp) + "\n", "\n".join(broken_end(pgp)) + "\n"
    check("★前置★ S132 PGP 區塊 113 行(110 行本體);整支看工具報 private-key 第 1 到 113 行;END 少一個連字號的那一版 0 筆",
          len(pgp) == 113 and ("private-key", 1, 113) in _ss_real_dir_hits({"gpg.asc": good})
          and not any(h[0] == "private-key" for h in _ss_real_dir_hits({"gpg.asc": bad})), str(len(pgp)))
    rc, out = _ss_real_ml("gpg.asc", bad, good)
    check("S132 PGP 113 行:遠端已有 END 壞掉的那一版、這次只補回 END → 擋、報 gpg.asc 第 1 到 113 行", blocked(rc, out, "gpg.asc", 113),
          f"rc={rc} {out[-500:]}")
    root = _ss_repo("block")
    _ss_commit(root, {"gpg.asc": bad}, "c1: END broken")
    _ss_commit(root, {"gpg.asc": good}, "c2: fix END")
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    check("S132 PGP 113 行:壞的那一版與補回的那一版同一次推 → 擋、報 gpg.asc 第 1 到 113 行", _ss_n(out) == 2 and blocked(rc, out, "gpg.asc", 113),
          f"rc={rc} {out[-500:]}")
    for label, n_body, how, want in (("RSA PEM 100 行(98 行本體)只把 BEGIN 行補對", 98, "begin", True),
                                     ("私鑰 150 行只改第 75 行", 148, "mid", True),
                                     ("私鑰 257 行只把 END 行補對(窗口剛好蓋到 BEGIN)", 255, "end", True),
                                     ("★限制★ 私鑰 258 行只把 END 行補對", 256, "end", False)):
        key = _ss_pem(n_body)
        rows = key.split("\n")
        n = len(rows) - 1
        if how == "begin":
            before = "\n".join(["----BEGIN RSA PRIVATE KEY-----"] + rows[1:])
        elif how == "end":
            before = "\n".join(rows[:n - 1] + ["-----END RSA PRIVATE KEY----"] + rows[n:])
        else:
            other = _ss_pem(n_body).split("\n")
            before = "\n".join(rows[:74] + [other[74]] + rows[75:])
        diff = [i + 1 for i, (a, b) in enumerate(zip(before.split("\n"), rows)) if a != b]
        check(f"★前置★ S132 {label}:{n} 行、兩版只差第 {diff} 行", n == n_body + 2 and len(diff) == 1
              and diff[0] == {"begin": 1, "end": n, "mid": 75}[how], f"{n} {diff}")
        rc, out = _ss_real_ml("k.pem", before, key)
        if want:
            check(f"S132 {label} → 擋、報 k.pem 第 1 到 {n} 行 [private-key]", blocked(rc, out, "k.pem", n), f"rc={rc} {out[-500:]}")
        else:
            check(f"S132 {label} → 乾淨(比 257 行長而只改一端,另一端在窗口外;計劃〈照實講的限制〉)", rc == 0 and "秘密掃描:乾淨" in out,
                  f"rc={rc} {out[-500:]}")


def t_secret_scan_touched_spawn_and_kill():
    """[S133] 補掃算碰到的位置那一支 git:開程序前先擋住 SIGTERM、登記完才解除(跟 _lint_spawn 同一個順序);逾時收掉整個程序群組
    (git 再開出來的孫程序也收掉),判沒掃、標逾時;git 關掉輸出後過一會才結束時,讀完照等到它結束(不在讀完那一刻就收掉)。預期值表 S133 三列。
    應抓到的錯:逾時只殺那一支 git(proc.kill),它開出來的程序留著;開了沒登記的空窗收到 SIGTERM 時那支 git 沒人收(代碼審 r5 a1)。"""
    import os as _os
    import signal
    import time as _t
    m = _ss_mut_mod()
    root = _ss_repo("block")
    _ss_commit(root, {"f.txt": "a\nb\n"}, "base")
    old = _nh_git(root, "rev-parse", "HEAD:f.txt").stdout.strip()
    c = _ss_commit(root, {"f.txt": "a\nB\n"}, "change")
    new = _nh_git(root, "rev-parse", "HEAD:f.txt").stdout.strip()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ss-spawn-"))
    seen = []
    m._LINT_WT_REG = {"procs": {}, "hup_prev": None}
    m._lint_wt_register = lambda p: seen.append(("reg", signal.SIGTERM in signal.pthread_sigmask(signal.SIG_BLOCK, [])))
    m._lint_wt_unregister = lambda p: seen.append(("unreg", None))
    t0 = _t.monotonic()
    got = m._ss_touched(str(root), str(tmp), [c], _t.monotonic() + 60, {(old, new)})
    wall0 = _t.monotonic() - t0
    after = signal.SIGTERM in signal.pthread_sigmask(signal.SIG_BLOCK, [])
    check("★前置★ S133 工作樹模式下照常算出碰到的位置", got == {(old, new): [(2, 2)]}, str(got))
    check("S133 登記的那一刻 SIGTERM 是擋住的、之後解除、收尾有取消登記", seen == [("reg", True), ("unreg", None)] and not after, f"{seen} {after}")
    # wall-ok 逾時 正常1 壞了60:計時器沒收掉會等到 60 秒後的截止時間
    check("S133 正常結束時不等到截止時間(計時器收掉了;截止時間是 60 秒後)", wall0 < 20, f"{wall0:.1f}s")
    hup = []
    m._LINT_WT_REG = {"procs": {}, "hup_prev": (signal.SIG_DFL,)}      # 形狀照 _lint_wt_begin:一元組(SIG_DFL 本身是 0)
    m._lint_wt_register = lambda p: hup.append(signal.SIGHUP in signal.pthread_sigmask(signal.SIG_BLOCK, []))
    m._ss_touched(str(root), str(tmp), [c], _t.monotonic() + 60, {(old, new)})
    check("S133 這次連 SIGHUP 一起接(hup_prev 有值)→ 登記那一刻 SIGHUP 也擋住;沒接時(上面那次)不擋 SIGHUP、事後也解除",
          hup == [True] and signal.SIGHUP not in signal.pthread_sigmask(signal.SIG_BLOCK, []), str(hup))
    m = _ss_mut_mod()
    d = Path(tempfile.mkdtemp(prefix="gctl-ss-fakegit-"))
    (d / "bin").mkdir()
    pids = d / "pids"
    fake = d / "bin" / "git"
    fake.write_text(f"#!/bin/sh\necho $$ >> '{pids}'\nsleep 30 >/dev/null 2>&1 &\necho $! >> '{pids}'\nwait\n", encoding="utf-8")
    _os.chmod(fake, 0o755)
    saved = _os.environ.get("PATH", "")
    _os.environ["PATH"] = str(d / "bin") + _os.pathsep + saved
    t0 = _t.monotonic()
    try:
        kind, e = _ss_mut_raises(lambda: m._ss_touched(str(root), str(tmp), [c], _t.monotonic() + 1.5, {(old, new)}))
    finally:
        _os.environ["PATH"] = saved
    wall = _t.monotonic() - t0
    ids = [int(x) for x in pids.read_text(encoding="utf-8").split()] if pids.is_file() else []

    def alive(p):
        try:
            _os.kill(p, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True
    left = list(ids)
    for _ in range(40):
        left = [p for p in ids if alive(p)]
        if not left:
            break
        _t.sleep(0.05)
    for p in left:
        try:
            _os.kill(p, signal.SIGKILL)     # 只收這支測試自己開出來、記在 pids 的程序
        except OSError:
            pass
    check("★前置★ S133 假 git 跑起來了、也開出了一支孫程序(記下兩個程序編號)", len(ids) == 2, str(ids))
    slow = d / "slowbin"
    slow.mkdir()
    (slow / "git").write_text("#!/bin/sh\ncat >/dev/null\nexec >&-\nsleep 1\nexit 0\n", encoding="utf-8")
    _os.chmod(slow / "git", 0o755)
    m2 = _ss_mut_mod()
    _os.environ["PATH"] = str(slow) + _os.pathsep + saved
    t1 = _t.monotonic()
    try:
        kind2, e2 = _ss_mut_raises(lambda: m2._ss_touched(str(root), str(tmp), [c], _t.monotonic() + 30, {(old, new)}))
    finally:
        _os.environ["PATH"] = saved
    wall2 = _t.monotonic() - t1
    check("S133 git 關掉輸出之後還要一秒才結束(離開碼 0)→ 讀完照等到它結束、不當成失敗或逾時", kind2 is None and wall2 >= 1, f"{kind2} {e2} {wall2:.1f}s")
    # wall-ok 逾時 正常2 壞了30:孫程序睡 30 秒
    check("S133 逾時 → 沒掃、標逾時、沒有等到孫程序自己結束", kind == "_SsNotScanned" and e.timed_out and wall < 15, f"{kind} {e} {wall:.1f}s")
    check("S133 逾時之後假 git 與它開出來的孫程序都不在了(收的是整個程序群組)", left == [], str(left))
    import shutil as _sh
    _sh.rmtree(tmp, ignore_errors=True)
    _sh.rmtree(d, ignore_errors=True)


def t_secret_scan_scope_full_sha_timeout():
    """[S134] 不信追蹤分支時把遠端舊值轉成完整編號,走共用的 _lens_full_sha、帶叫工具之前每一次 git 查詢的上限(each 秒);
    _lens_full_sha 不給上限秒數時行為照舊(上限是 _git_timeout 的預設)。預期值表 S134。
    應抓到的錯:算範圍那裡內聯另一份「轉完整編號」(代碼審 r5 a2);給了上限秒數卻沒傳下去,或沒給時預設行為被改掉。"""
    m = _ss_mut_mod()
    root = _ss_repo("block")
    base = _ss_sha(root)
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    tip = _ss_sha(root)
    seen = []
    real = m._lens_git

    def spy(repo_root, *args, timeout=20, **kw):
        seen.append((args[:1], timeout))
        return real(repo_root, *args, timeout=timeout, **kw)
    m._lens_git = spy
    got_t, got_d = m._lens_full_sha(str(root), "HEAD", timeout=37), list(seen)
    seen.clear()
    got_n, got_nd = m._lens_full_sha(str(root), "HEAD"), list(seen)
    m._lens_git = real
    check("S134 _lens_full_sha 給上限 37 秒 → 解得出完整編號、那一次 git 拿到 37", got_t == tip and got_d == [(("rev-parse",), 37)], str(got_d))
    check("S134 _lens_full_sha 不給上限 → 照舊(_git_timeout 的預設)", got_n == tip and got_nd == [(("rev-parse",), m._git_timeout(None))], str(got_nd))
    _nh_git(root, "config", "remote.origin.pushurl", str(_ss_bare()))
    calls = []
    real_f = m._lens_full_sha

    def spy_f(repo_root, rev, deadline=None, timeout=None):
        calls.append((rev, deadline, timeout))
        return real_f(repo_root, rev, deadline=deadline, timeout=timeout)
    m._lens_full_sha = spy_f
    sc = m._ss_scope(str(root), tip, remote="origin", pushed_ref="refs/heads/feat", old=base, each=41)
    m._lens_full_sha = real_f
    check("★前置★ S134 推送網址指到別的倉庫 → 不信追蹤分支", "沒拿遠端追蹤分支排除" in sc["desc"], str(sc))
    check("S134 遠端舊值經 _lens_full_sha 轉完整編號、帶上限 41 秒,範圍排除它", calls == [(base, None, 41)] and sc["args"][:3] == [tip, "--not", base],
          f"{calls} {sc['args']}")


def t_secret_scan_touched_only_wanted_pairs():
    """[S135] 算碰到的位置時只記補掃候選那幾對物件的區塊:同一筆提交另改了一支不是候選的大檔(很多處改動)→ 回傳裡沒有那一對,
    候選那一對照舊算對(排在非候選之後、兩筆提交都出現也一樣);沒有候選 → 空的;改名加改一行的候選只算改的那一行。預期值表 S135。
    應抓到的錯:範圍裡每支檔的區塊都記,區塊字典跟非候選大檔的改動數一起長、沒有上限(代碼審 r5 r1);非候選那一對的區塊被記到候選那一份
    (換段時沒收掉),或候選那一對被當成查不到、整支檔都算碰到。"""
    import time as _t
    m = _ss_mut_mod()
    root = _ss_repo("block")
    big = "".join(f"x{i}\n" for i in range(400))
    _ss_commit(root, {"a_big.txt": big, "b.txt": "1\n2\n3\n"}, "base")
    o_big, o_b = (_nh_git(root, "rev-parse", f"HEAD:{p}").stdout.strip() for p in ("a_big.txt", "b.txt"))
    c1 = _ss_commit(root, {"a_big.txt": "".join(f"y{i}\n" if i % 2 else f"x{i}\n" for i in range(400)), "b.txt": "1\nB\n3\n"}, "both")
    n_big, n_b = (_nh_git(root, "rev-parse", f"HEAD:{p}").stdout.strip() for p in ("a_big.txt", "b.txt"))
    c2 = _ss_commit(root, {"c.txt": "c\n"}, "other")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ss-want-"))
    every = m._ss_touched(str(root), str(tmp), [c1, c2], _t.monotonic() + 60, {(o_big, n_big), (o_b, n_b)})
    check("★前置★ S135 兩對都要時非候選的大檔那一對有 200 個區塊、排在候選之前(檔名排序)", len(every.get((o_big, n_big), [])) == 200
          and every.get((o_b, n_b)) == [(2, 2)] and list(every) == [(o_big, n_big), (o_b, n_b)], str({k: len(v) for k, v in every.items()}))
    got = m._ss_touched(str(root), str(tmp), [c1, c2, c1], _t.monotonic() + 60, {(o_b, n_b)})
    check("S135 只要候選那一對 → 回傳只有它、算對 [(2, 2)]", got == {(o_b, n_b): [(2, 2)]}, str({k: v[:3] for k, v in got.items()}))
    check("S135 候選那一對查得到(不會走「查不到就整支檔都算碰到」)", m._ss_touched_at(got, o_b, n_b, 4) == [(2, 2)], "")
    check("S135 沒有候選 → 空的", m._ss_touched(str(root), str(tmp), [c1], _t.monotonic() + 60, set()) == {}, "")
    _nh_git(root, "mv", "b.txt", "b2.txt")
    c3 = _ss_commit(root, {"b2.txt": "1\nB\nC\n"}, "rename and edit")
    n_b2 = _nh_git(root, "rev-parse", "HEAD:b2.txt").stdout.strip()
    raw = _nh_git(root, "diff-tree", "-r", "--find-renames=50%", c3).stdout
    check("★前置★ S135 改名加改一行:git 眼中是改名(R)", "\tb.txt\tb2.txt" in raw and " R" in raw, raw)
    got = m._ss_touched(str(root), str(tmp), [c3], _t.monotonic() + 60, {(n_b, n_b2)})
    check("S135 改名加改一行(候選)→ 只算改的那一行 [(3, 3)],不是整支檔", got == {(n_b, n_b2): [(3, 3)]}, str(got))
    import shutil as _sh
    _sh.rmtree(tmp, ignore_errors=True)


def t_secret_scan_touched_chunk_seams():
    """[S136] 算碰到的位置是分段讀 git 的輸出(_SS_TOUCH_CHUNK);分段調小到 64 位元組、讓 index 行與 @@ 行都跨過分段邊界 → 結果跟不分段一致。
    預期值表 S136。應抓到的錯:接合跨段的半行改壞(丟掉、或接錯)時,跨段的 index 行讀不出、那一對物件查不到(多掃),
    或跨段的 @@ 行讀不出、那一個區塊無聲不見(代碼審 r5 b2)。"""
    import subprocess as sp
    import time as _t
    m = _ss_mut_mod()
    root = _ss_repo("block")
    files = {f"d{j}/f{j}.txt": "".join(f"r{i}\n" for i in range(60)) for j in range(4)}
    _ss_commit(root, files, "base")
    olds = {p: _nh_git(root, "rev-parse", f"HEAD:{p}").stdout.strip() for p in files}
    commits = []
    for step in range(3):
        files = {p: "".join(f"s{step}-{i}\n" if (i + step + j) % 7 == 0 else ln for i, ln in enumerate(b.splitlines(keepends=True)))
                 for j, (p, b) in enumerate(files.items())}
        commits.append(_ss_commit(root, files, f"step {step}"))
    want = set()
    for c in commits:
        for ln in _nh_git(root, "diff-tree", "-r", "--no-abbrev", c).stdout.splitlines():
            f = ln.split()
            if ln.startswith(":") and len(f) >= 4:
                want.add((f[2], f[3]))
    check("★前置★ S136 三筆提交各改四支檔(12 對物件)", len(want) == 12 and set(olds.values()) <= {o for o, _n in want}, str(len(want)))
    out = sp.run(["git", "-C", str(root), "diff-tree", "--stdin", "-r", "-p", "-U0", "--full-index", "--no-color", "--no-ext-diff", "--no-textconv",
                  "--text", "--find-renames=50%", "-O/dev/null", *m._DIFF_PIN_HUNK_ARGS], input="".join(c + "\n" for c in commits).encode(),
                 capture_output=True).stdout
    size = 64
    pos, cross = 0, {"index": 0, "@@": 0}
    for ln in out.split(b"\n"):
        end = pos + len(ln) + 1
        for kind, pre in (("index", b"index "), ("@@", b"@@ ")):
            if ln.startswith(pre) and pos // size != (end - 1) // size:
                cross[kind] += 1
        pos = end
    check("★前置★ S136 分段 64 位元組時有 index 行與 @@ 行跨過分段邊界", cross["index"] >= 3 and cross["@@"] >= 3, str(cross))
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ss-chunk-"))
    ref = m._ss_touched(str(root), str(tmp), commits, _t.monotonic() + 60, want)
    check("★前置★ S136 預設分段的結果:12 對物件、每一對都有區塊", len(ref) == 12 and all(ref.values()), str(len(ref)))
    m._SS_TOUCH_CHUNK = size
    got = m._ss_touched(str(root), str(tmp), commits, _t.monotonic() + 60, want)
    check("S136 分段調成 64 位元組 → 結果跟不分段一致", got == ref, str(sorted(set(ref) ^ set(got)))[:300])
    import shutil as _sh
    _sh.rmtree(tmp, ignore_errors=True)


def t_secret_scan_stale_tracking_ref_real():
    """[S137] 真 gitleaks:秘密提交 C 已在遠端,隊友改寫分支清掉 C 後強推;我沒抓取,在 C 上面加一筆乾淨提交再推同一條分支 → 遠端舊值不是全零、
    本機的追蹤分支還指著 C(跟舊值不同)→ 不信追蹤分支、C 照掃、擋,訊息講先 git fetch 再推。一般情形(追蹤分支等於舊值)照舊信任、照舊排除遠端已有的;
    舊值全零那一支照舊;直接餵判斷:追蹤分支不存在、推的不是分支各一例。預期值表 S137 三列。
    應抓到的錯:只在舊值全零時才比本機的追蹤分支,過期的追蹤分支把已被清掉的秘密提交當成遠端已有、畫面說乾淨、秘密回到遠端(代碼審 r5 q1)。"""
    import shutil as _sh
    root = _ss_repo("block")
    c, _tok = _ss_leak(root, "leak.env")
    _nh_git(root, "push", "-q", "origin", "feat")
    bare = _nh_git(root, "remote", "get-url", "origin").stdout.strip()
    mate = Path(tempfile.mkdtemp(prefix="gctl-ss-mate-")) / "w"
    _nh_git(mate.parent, "clone", "-q", bare, str(mate))
    for k, v in (("user.email", "m@t.t"), ("user.name", "m"), ("commit.gpgsign", "false")):
        _nh_git(mate, "config", k, v)
    _nh_git(mate, "checkout", "-q", "feat")
    _nh_git(mate, "reset", "-q", "--hard", "HEAD~1")
    _nh_git(mate, "commit", "-q", "--allow-empty", "-m", "rewrite", "--no-verify")
    x = _nh_git(mate, "rev-parse", "HEAD").stdout.strip()
    _nh_git(mate, "push", "-q", "-f", "origin", "feat")
    _sh.rmtree(mate.parent, ignore_errors=True)
    d = _ss_commit(root, {"ok.txt": "ok\n"}, "clean on top")
    tracking = _nh_git(root, "rev-parse", "refs/remotes/origin/feat").stdout.strip()
    check("★前置★ S137 遠端 feat 是隊友那一筆、本機沒有它;本機的追蹤分支還指著秘密提交", _nh_git(bare, "rev-parse", "refs/heads/feat").stdout.strip() == x
          and _nh_git(root, "cat-file", "-e", f"{x}^{{commit}}").returncode != 0 and tracking == c, f"{x} {tracking} {c}")
    args = ["--diff", f"{x}..{d}", "--push-remote", "origin", "--pushed-ref", "refs/heads/feat"]
    if _ss_real():
        rc, out = _ss_run(root, *args, real=True)
        check("S137 追蹤分支過期 → 擋、報 leak.env、訊息講先 git fetch 再推、沒拿追蹤分支排除", rc == 1
              and any("leak.env" in ln for ln in _ss_hit_lines(out)) and "先 git fetch 再推" in out and "沒拿遠端追蹤分支排除" in out,
              f"rc={rc} {out[-700:]}")
    else:
        print(f"  ⚠ {_SS_NO_REAL}")
    helper = _ss_helper()
    root2 = _ss_repo("block")
    _ss_commit(root2, {"a.txt": "a\n"}, "a")
    _nh_git(root2, "push", "-q", "origin", "feat")
    _ss_commit(root2, {"b.txt": "b\n"}, "b")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root2, *_ss_push(root2), helper=helper)
    check("S137 ★對照★ 追蹤分支等於遠端舊值 → 照舊信任:只掃新加的 1 筆、排除遠端已有的、沒有過期的訊息", rc == 0 and _ss_n(out) == 1
          and "排除了" in out and "跟本機記的不一樣" not in out and "沒拿遠端追蹤分支排除" not in out, f"rc={rc} {out[-400:]}")
    m = _ss_mut_mod()
    head2, base2 = _ss_sha(root2, "refs/remotes/origin/feat"), _ss_sha(root2, "main")
    z = "0" * 40
    for label, old, ref, want_t, want_why in (("舊值全零、本機沒有同名追蹤分支", z, "refs/heads/newb", True, ""),
                                              ("舊值全零、本機留著同名追蹤分支(既有那一支)", z, "refs/heads/feat", False, "遠端說這條分支不存在"),
                                              ("舊值等於追蹤分支", head2, "refs/heads/feat", True, ""),
                                              ("舊值不等於追蹤分支", base2, "refs/heads/feat", False, "跟本機記的不一樣"),
                                              ("舊值不是全零、本機沒有這條分支的追蹤分支", head2, "refs/heads/nolocal", False, "跟本機記的不一樣"),
                                              ("推的是 tag、舊值不是全零", base2, "refs/tags/t1", True, "")):
        t, why, _shown, _stale = m._ss_remote_trust(str(root2), "origin", old, ref, ["origin"], 20)
        check(f"S137 {label} → {'信' if want_t else '不信'}追蹤分支", t is want_t and (want_why in why if want_why else why == ""), f"{t} {why}")


def t_secret_scan_git_gone_outlet():
    """[S138] 叫工具之前的 git 查詢超過上限時,原因裡的出路照實際上限寫:實際上限就是 20 秒下限(budget_sec 不超過 20)→
    「把 budget_sec 調到超過 20 才會放寬」;實際上限是 budget_sec(超過 20)→「調高 budget_sec 可放寬」;還沒到上限就沒回結果 → 講開不起來、
    不講 budget_sec。預期值表 S138。應抓到的錯:budget_sec 10 的專案被叫去「調高 budget_sec」,調到 15 上限還是 20、出路無效(代碼審 r5 g1)。"""
    import time as _t
    m = _ss_mut_mod()
    for budget, want, not_want in ((1, "budget_sec 調到超過 20 才會放寬", "調高 budget_sec 可放寬"), (20, "budget_sec 調到超過 20 才會放寬", "調高 budget_sec"),
                                   (21, "調高 budget_sec 可放寬", "調到超過"), (45, "調高 budget_sec 可放寬", "調到超過")):
        each = m._ss_git_each(budget)
        e = m._ss_git_gone("數提交", _t.monotonic() - each - 1, each)
        check(f"S138 budget_sec {budget}(上限 {each} 秒)超過上限 → 出路「{want}」、標 slow", want in e.why and not_want not in e.why and e.slow,
              e.why)
    e = m._ss_git_gone("數提交", _t.monotonic(), 20)
    check("S138 還沒到上限就沒回結果 → 講開不起來、不講 budget_sec、不標 slow", "開不起來" in e.why and "budget_sec" not in e.why and not e.slow, e.why)


def _ss_clean_line(out):
    """輸出裡沒有命中的那一行(「乾淨」,或範圍裡有合併提交、壓縮檔時的「看得到的部分沒找到金鑰」);沒有回空字串。"""
    return next((ln for ln in out.splitlines() if ln.startswith(("秘密掃描:乾淨", "秘密掃描:看得到的部分沒找到金鑰"))), "")


def t_secret_scan_stale_other_tracking_clean_note():
    """[S139] 真 gitleaks:分支 h 上一筆帶權杖的提交 C 推上遠端並抓取;隊友在遠端把 h 指回 main 清掉 C,我沒抓取(本機 origin/h 還指著 C)。
    形狀 A 從 h 切新分支 h2 加一筆乾淨提交再推(舊值全零);推 tag(舊值全零);形狀 B 既有分支 m(origin/m 等於舊值)合進 h、再加一筆乾淨提交再推。
    三種都是 C 被別條追蹤分支當成遠端已有而排除(範圍算法不變,秘密照樣上遠端),「乾淨」那一行 應 接上過期提醒(_SS_STALE_NOTE);
    一般增量推送、手動掃描、不信追蹤分支的那一種,「乾淨」那一行 應 不接。直接餵判斷函式:舊值全零看排除筆數、舊值不是全零看只用舊值排除時多不多、
    查詢失敗當成有。預期值表 S139。應抓到的錯:靠別條過期的追蹤分支排除掉秘密提交時畫面只說乾淨、沒說範圍照本機的遠端追蹤資料算(代碼審 r6 q1、s1)。"""
    import types
    m = _ss_mut_mod()
    note = m._SS_STALE_NOTE
    z = "0" * 40
    root = _ss_repo("block", branch=None)
    main = _ss_sha(root, "main")
    _nh_git(root, "checkout", "-q", "-b", "m")
    _ss_commit(root, {"m.txt": "m\n"}, "m")
    _nh_git(root, "push", "-q", "origin", "m")
    _nh_git(root, "checkout", "-q", "-b", "h", "main")
    c, _tok = _ss_leak(root, "leak.env")
    _nh_git(root, "push", "-q", "origin", "h")
    _nh_git(root, "fetch", "-q", "origin")
    bare = _nh_git(root, "remote", "get-url", "origin").stdout.strip()
    _nh_git(bare, "update-ref", "refs/heads/h", main)
    check("★前置★ S139 遠端 h 已被清回 main、本機 origin/h 還指著秘密提交、本機沒有 origin/h2",
          _nh_git(bare, "rev-parse", "refs/heads/h").stdout.strip() == main and _ss_sha(root, "refs/remotes/origin/h") == c
          and _nh_git(root, "rev-parse", "-q", "--verify", "refs/remotes/origin/h2").returncode != 0, "")
    _nh_git(root, "checkout", "-q", "-b", "h2", "h")
    a_tip = _ss_commit(root, {"a.txt": "a\n"}, "clean on h2")
    _nh_git(root, "checkout", "-q", "m")
    old_m = _ss_sha(root, "refs/remotes/origin/m")
    _nh_git(root, "merge", "-q", "--no-edit", "h")
    b_tip = _ss_commit(root, {"b.txt": "b\n"}, "clean after merge")
    check("★前置★ S139 形狀 B:origin/m 等於舊值(第 5 種不成立)、秘密提交在 m 的歷史裡",
          _ss_sha(root, "refs/remotes/origin/m") == old_m and _nh_git(root, "merge-base", "--is-ancestor", c, b_tip).returncode == 0, "")
    if _ss_real():
        for label, args in (("形狀 A:從過期的 h 切新分支 h2", ["--diff", f"{z}..{a_tip}", "--push-remote", "origin", "--pushed-ref", "refs/heads/h2"]),
                            ("推 tag", ["--diff", f"{z}..{a_tip}", "--push-remote", "origin", "--pushed-ref", "refs/tags/v1"]),
                            ("形狀 B:既有分支 m 合進 h 再加一筆", ["--diff", f"{old_m}..{b_tip}", "--push-remote", "origin", "--pushed-ref", "refs/heads/m"])):
            rc, out = _ss_run(root, *args, real=True)
            line = _ss_clean_line(out)
            check(f"★前置★ S139 {label} → 秘密提交被排除:離開碼 0、乾淨、有「排除了」", rc == 0 and "排除了" in line, f"rc={rc} {out[-500:]}")
            check(f"S139 {label} → 「乾淨」那一行接上過期提醒", note in line, line)
    else:
        print(f"  ⚠ {_SS_NO_REAL}")
    helper = _ss_helper()
    root2 = _ss_repo("block")
    _ss_commit(root2, {"a.txt": "a\n"}, "a")
    _nh_git(root2, "push", "-q", "origin", "feat")
    d2 = _ss_commit(root2, {"b.txt": "b\n"}, "b")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root2, *_ss_push(root2), helper=helper)
    line = _ss_clean_line(out)
    check("S139 ★對照★ 一般增量推送(追蹤分支等於舊值、沒合進別的)→ 乾淨、有「排除了」、不接過期提醒",
          rc == 0 and "排除了" in line and note not in line, f"rc={rc} {out[-400:]}")
    _ss_plan(helper, scanned=2)
    rc, out = _ss_run(root2, "--diff", f"{_ss_sha(root2, 'main')}..{d2}", helper=helper)
    line = _ss_clean_line(out)
    check("S139 ★對照★ 沒帶 --push-remote 的手動掃描 → 乾淨、不接過期提醒", rc == 0 and line and note not in out, f"rc={rc} {out[-400:]}")
    _ss_plan(helper, scanned=3)
    rc, out = _ss_run(root2, *_ss_push(root2, old=z), helper=helper)
    line = _ss_clean_line(out)
    check("S139 ★對照★ 不信追蹤分支(遠端說這條分支不存在、本機留著)→ 照原本的訊息、乾淨那一行不接過期提醒",
          rc == 0 and "遠端說這條分支不存在" in out and line and note not in line, f"rc={rc} {out[-500:]}")
    st = Path(tempfile.mkdtemp(prefix="gctl-ss-st-")) / "state.json"
    _nh_git(root2, "push", "-q", "origin", "feat")
    x = _ss_commit(root2, {"x.txt": "x\n"}, "x")
    _nh_git(root2, "branch", "g", x)
    _ss_commit(root2, {"y.txt": "y\n"}, "y")
    _ss_plan(helper, scanned=1)
    rc1, out1 = _ss_run(root2, *_ss_push(root2, ref="refs/heads/g", tip="g", state=st), helper=helper)
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root2, *_ss_push(root2, state=st), helper=helper)
    line = _ss_clean_line(out)
    check("★前置★ S139 同一次推送:前面的 g 掃完了 x(1 筆)", rc1 == 0 and _ss_n(out1) == 1, f"rc={rc1} {out1[-300:]}")
    check("S139 ★對照★ 一般增量推送、同一次推送前面的 ref 已掃完的頂端兩邊都排除 → 只掃 1 筆、乾淨、不接過期提醒",
          rc == 0 and _ss_n(out) == 1 and "前面已經掃過的" in line and note not in line, f"rc={rc} {out[-400:]}")
    root3 = _ss_repo("block", push_main=False)
    _ss_commit(root3, {"a.txt": "a\n"}, "a")
    _ss_plan(helper, scanned=2)
    rc, out = _ss_run(root3, *_ss_push(root3), helper=helper)
    line = _ss_clean_line(out)
    check("S139 ★對照★ 新分支推去空的遠端(信追蹤分支、舊值全零、排除 0 筆)→ 乾淨、不接過期提醒",
          rc == 0 and "排除了 0 筆" in line and note not in line, f"rc={rc} {out[-400:]}")
    r = str(root)
    real_git = m._lens_git
    for label, old, extra, n, excl, want in (("舊值全零、排除了 1 筆", z, [], 1, 1, True), ("舊值全零、排除 0 筆", z, [], 1, 0, False),
                                             ("舊值全零、排除筆數算不出", z, [], 1, None, True),
                                             ("舊值不是全零、只用舊值排除時多出秘密提交", old_m, [], 2, 0, True),
                                             ("舊值不是全零、只用舊值排除時一樣多", old_m, [], 3, 5, False),
                                             ("舊值不是全零、只用舊值排除時比較少", old_m, [], 4, 5, False),
                                             ("舊值不是全零、另外排除的提交也算進兩邊", old_m, [c], 2, 0, False),
                                             ("舊值不是提交編號的樣子", "HEAD", [], 1, 0, True)):
        got = m._ss_leaned_on_others(r, b_tip, old, extra, n, excl, 20)
        check(f"S139 判斷:{label} → {'接' if want else '不接'}過期提醒", got is want, str(got))
    for label, fake in (("git 沒回結果(逾時或開不起來)", lambda *a, **k: None),
                        ("git 回非 0(就算印了數字)", lambda *a, **k: types.SimpleNamespace(returncode=128, stdout="0\n")),
                        ("git 回的不是數字", lambda *a, **k: types.SimpleNamespace(returncode=0, stdout="x\n"))):
        seen = []

        def spy(*a, timeout=20, _f=fake, **k):
            seen.append((a[1:3], timeout))
            return _f(*a, timeout=timeout, **k)
        m._lens_git = spy
        try:
            got = m._ss_leaned_on_others(r, b_tip, old_m, [], 99, 0, 33)
        finally:
            m._lens_git = real_git
        check(f"S139 判斷:舊值不是全零、{label} → 當成有、接過期提醒;那一次查詢帶上限 33 秒",
              got is True and seen == [(("rev-list", "--count"), 33)], f"{got} {seen}")


def t_secret_scan_adjacent_swap_key_hint():
    """[S140] 設定鍵相鄰兩個字打反(正規化後長度相同、恰好兩個相鄰位置互換、其餘相同)也算近名:頂層 secert_scan、段裡 budegt_sec 與 gtae 要提醒、
    指向正確的鍵;不相鄰的兩個字對調、差兩個字的不提醒;共用的 _levenshtein_le1 不變(對調仍不算差一個字)。預期值表 S140。
    應抓到的錯:最常見的打字錯(相鄰兩字打反)讓整道閘靜默變成沒開、預算設定靜默不生效(代碼審 r6 w1;git 的 levenshtein.c 把對調算一次編輯)。"""
    m = _ss_mut_mod()
    for label, d, want in (("頂層 secert_scan", {"secert_scan": {"gate": "block"}}, "secert_scan,是不是要寫 secret_scan"),
                           ("頂層 sercet_scan", {"sercet_scan": {"gate": "block"}}, "sercet_scan,是不是要寫 secret_scan"),
                           ("頂層 secret_sacn(最後兩個字)", {"secret_sacn": {}}, "secret_sacn,是不是要寫 secret_scan"),
                           ("頂層 escret_scan(最前兩個字)", {"escret_scan": {}}, "escret_scan,是不是要寫 secret_scan"),
                           ("段裡 budegt_sec", {"secret_scan": {"gate": "block", "budegt_sec": 5}}, "budegt_sec(是不是要寫 budget_sec?)"),
                           ("段裡 gtae", {"secret_scan": {"gtae": "block"}}, "gtae(是不是要寫 gate?)"),
                           ("段裡 agte(最前兩個字)", {"secret_scan": {"agte": "block"}}, "agte(是不是要寫 gate?)"),
                           ("段裡 gaet(最後兩個字)", {"secret_scan": {"gaet": "block"}}, "gaet(是不是要寫 gate?)")):
        got = m._ss_cfg_hint(d) or ""
        check(f"S140 {label} → 提醒並指向正確的鍵", want in got, got)
    for label, d in (("頂層 cesret_scan(不相鄰的兩個字對調)", {"cesret_scan": {}}),
                     ("頂層 secrxt_scbn(差兩個字)", {"secrxt_scbn": {}}),
                     ("頂層 secrte_scna(兩處各打反一次)", {"secrte_scna": {}}),
                     ("段裡 geta(不相鄰的兩個字對調)", {"secret_scan": {"gate": "block", "geta": 5}}),
                     ("段裡 bugdte_sec(兩處各打反一次)", {"secret_scan": {"gate": "block", "bugdte_sec": 5}}),
                     ("段裡 gaaa(差兩個字)", {"secret_scan": {"gate": "block", "gaaa": 5}}),
                     ("段裡 tage(同樣的字、不是相鄰對調)", {"secret_scan": {"gate": "block", "tage": 5}}),
                     ("段裡 gtaes(前四個字是 gate 的相鄰對調,但多一個字)", {"secret_scan": {"gate": "block", "gtaes": 5}}),
                     ("頂層 secret(第 5 輪釘住的不出聲)", {"secret": 1}), ("頂層 secrets", {"secrets": {}})):
        check(f"S140 ★對照★ {label} → 不出聲", m._ss_cfg_hint(d) is None, str(m._ss_cfg_hint(d)))
    for a, b, want in (("ab", "ba", True), ("abcd", "abdc", True), ("abcd", "bacd", True), ("abcd", "abcd", False), ("abcd", "adcb", False),
                       ("abcd", "abce", False), ("abc", "abcd", False), ("aab", "aba", True), ("abab", "baba", False), ("aa", "aa", False),
                       ("bacd", "abc", False), ("abcd", "acxd", False), ("abcd", "axbd", False)):
        check(f"S140 相鄰對調判斷 {a} 對 {b} → {want}", m._ss_swapped(a, b) is want, "")
    check("S140 共用的 _levenshtein_le1 不變:對調仍不算差一個字", m._levenshtein_le1("gtae", "gate") is False
          and m._levenshtein_le1("gat", "gate") is True, "")


def t_secret_scan_ml_window_ranges_dedup():
    """[S141] 補掃窗口的區間在各提交串接後、交給 _ss_ml_window 之前先去重:同一對內容被很多筆提交共用時,交給窗口函式的區間數等於不重複的數量,
    寫出來的窗口跟不去重時相同。預期值表 S141。應抓到的錯:兩千筆提交共用同一對內容時區間重複兩千倍、窗口函式重複複製(代碼審 r6 r1:200 萬個區間 3.8 秒、113MB)。"""
    import time
    m = _ss_mut_mod()
    o = "b" * 40
    touched = {("a" * 40, o): [(10, 12), (500, 501)], ("c" * 40, o): [(10, 12), (900, 900)]}
    uses = [(f"{i:040x}", "a" * 40) for i in range(500)] + [(f"{i + 1000:040x}", "c" * 40) for i in range(300)] \
        + [("e" * 40, "d" * 40)]
    got = m._ss_ml_ranges(touched, uses, o, 1200)
    raw = [r for _c, old in uses for r in m._ss_touched_at(touched, old, o, 1200)]
    check("★前置★ S141 不去重時區間有上千個重複", len(raw) == 500 * 2 + 300 * 2 + 1 and len(set(raw)) == 4, str(len(raw)))
    check("S141 交給窗口函式的區間數等於不重複的數量(4 個:兩對各自的、共用的一個、查不到那一對的整支檔)", sorted(got) == sorted(set(raw)) and len(got) == 4,
          str(got))
    body = b"\n".join(b"line %d" % i for i in range(1200))
    check("S141 去重前後寫出來的窗口相同", m._ss_ml_window(body, got) == m._ss_ml_window(body, raw), "")
    calls = []
    real_w = m._ss_ml_window

    class _Stop(Exception):
        pass

    def spy(b, ranges):
        calls.append(len(ranges))
        return real_w(b, ranges)

    def stop(*_a, **_k):
        raise _Stop()
    m._ss_ml_window, m._ss_touched, m._ss_spawn_wait = spy, (lambda *_a, **_k: touched), stop
    files = {c: [(b"k.pem", o, b"100644", old)] for c, old in uses}
    tmp = tempfile.mkdtemp(prefix="gctl-ss-mlr-")
    try:
        m._ss_multiline(".", "gitleaks", tmp, files, {"got": {o: body}, "late": False}, [], time.monotonic() + 60, {}, {})
    except _Stop:
        pass
    finally:
        import shutil as _sh
        _sh.rmtree(tmp, ignore_errors=True)
    check("S141 _ss_multiline 走到窗口那一步時交出去的區間數是 4(不是 1601)", calls == [4], str(calls))


def t_csharp_idioms_scan_reference_points_to_push_gate():
    """[S47] 掃描參考檔〈秘密掃描〉有一段指到 lumos secret-scan、寫明這道閘不吃專案的 gitleaks 設定檔與忽略檔、列出掃不到的幾類;兩份 README 講
    gitleaks 的段落提到推送前那一道;C# 技能的檢查型錄不再寫「工具鏈不跑秘密掃描」;技能主檔的〈秘密掃描〉小節與「金鑰、連線字串進了版控」
    那一列都提到 lumos secret-scan。預期值表 S47。應抓到的錯:文件還在說工具鏈不掃(開了閘的專案照文件以為沒有這道)、README 沒提這一道。"""
    sec = _csperf_skill_section("### 秘密掃描:專案自己跑,目前不能登記成證據", _csperf_skill_text(_CSSCAN_NAME))
    check("★前置★ S47 參考檔有〈秘密掃描〉一段", bool(sec), "")
    for needle in ("lumos secret-scan", "secret_scan.gate", "不吃", "壓縮檔", "提交訊息", "UTF-16"):
        check(f"S47 參考檔〈秘密掃描〉有「{needle}」", needle in sec, "")
    check("S47 參考檔〈秘密掃描〉講得出誤報怎麼放行(lumos lint-waive)", "lumos lint-waive" in sec, "")
    root = Path(GRAPHCTL).resolve().parent.parent
    # 2026-12-21 中文 README 改寫成精簡版,不再講 gitleaks;秘密掃描的說明由上面的參考檔與下面的檢查型錄守。英文版還沒改寫,照舊守
    for name in ("README.en.md",):
        txt = (root / name).read_text(encoding="utf-8")
        para = [ln for ln in txt.splitlines() if "gitleaks" in ln]
        check(f"S47 {name} 講 gitleaks 的兩段都提到 secret-scan", len(para) >= 2 and sum(1 for ln in para if "lumos secret-scan" in ln) >= 2,
              str([ln[:80] for ln in para]))
    cat = _csperf_skill_text("checks-catalog.md")
    check("S47 檢查型錄搜不到「工具鏈不跑秘密掃描」", bool(cat) and "工具鏈不跑秘密掃描" not in cat, "")
    cov = _csperf_skill_section("## 資安涵蓋", cat)
    check("S47 檢查型錄〈資安涵蓋〉有 secret-scan 與 secret_scan.gate", "lumos secret-scan" in cov and "secret_scan.gate" in cov, cov[:200])
    row = [ln for ln in cov.splitlines() if ln.startswith("| 金鑰、連線字串、權杖進了版控")]
    check("S47 型錄「金鑰、連線字串、權杖進了版控」那一列寫明開了才掃、沒開就沒有檢查", len(row) == 1 and "lumos secret-scan" in row[0]
          and "沒開就沒有檢查" in row[0], str(row)[:300])
    skill = _csperf_skill_text()
    ssec = _csperf_skill_section("### 秘密掃描:專案自己跑,目前不能登記成證據", skill)
    check("S47 技能主檔〈秘密掃描〉小節有 lumos secret-scan 與 secret_scan.gate", "lumos secret-scan" in ssec and "secret_scan.gate" in ssec, ssec[:200])
    hard = [ln for ln in ssec.splitlines() if ln.startswith("- **硬規則**")]
    check("S47 「硬規則」那一條補了這講的是手動跑、推送前那一道另見參考檔", len(hard) == 1 and "手動跑" in hard[0] and "推送前" in hard[0], str(hard)[:300])
    row = [ln for ln in skill.splitlines() if ln.startswith("| 金鑰、連線字串進了版控")]
    check("S47 技能主檔「金鑰、連線字串進了版控」那一列有 lumos secret-scan", len(row) == 1 and "lumos secret-scan" in row[0], str(row)[:300])


# ---------------------------------------------------------------------------
# 證據包產生與派工注入(Projects/證據包產生與派工注入_計劃,2026-12-11):派代碼審查員之前,先把新增告警閘與 pitfalls 的結果
# 收成卷證裡的 rN-evidence.json,派工詞貼一行 LUMOS-EVIDENCE:,派工掛鉤轉成 --evidence= 給 dispatch-lens,證據包段放在最前面。
# 條款 S1 到 S16、S19 一條一支(S17、S18 等 secret-scan 進主線才做)。
# ---------------------------------------------------------------------------
_EVP_SRC = "src/pay.py"
_EVP_OUT = "governance/review-reports/證據迴圈/r1-evidence.json"


def _evp_head(root):
    return _nh_git(root, "rev-parse", "HEAD").stdout.strip()


def _evp_repo(lint_cmds=None, cfg=None, graph=True):
    """會談 repo:main 上有 src/pay.py 與管它的節點(合約行 EVP-PAY-CONTRACT,派工鏡頭圖譜段一定有內容);
    可選宣告 .lumos/lint.json(py)。graph=False:不建圖譜資料夾(dispatch-lens 圖譜段回 rc3)。→ (root, base 提交)。"""
    import subprocess as sp
    if graph:
        root = _nh_repo(cfg)
    else:
        import json as _j
        root = Path(tempfile.mkdtemp(prefix="gctl-evp-nograph-"))
        sp.run(["git", "init", "-q", str(root)], capture_output=True)
        for k, v in (("user.email", "t@t.t"), ("user.name", "t"), ("commit.gpgsign", "false")):
            sp.run(["git", "-C", str(root), "config", k, v], capture_output=True)
        if cfg is not None:
            (root / ".lumos").mkdir()
            (root / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")
    _nh_file(root, _EVP_SRC, "def pay(x):\n    return x\n")
    if graph:
        _nh_node(root, "計價規則", about=[_EVP_SRC], body="計價在 `src/pay.py`。",
                 summary="KEY:★INVARIANT★ 計價不得為負 EVP-PAY-CONTRACT")
    if lint_cmds:
        _lng_declare(root, lint_cmds)
    _nh_commit(root, "base")
    _nh_git(root, "branch", "-M", "main")
    return root, _evp_head(root)


def _evp_change(root, files, msg="c"):
    for rel, body in files.items():
        _nh_file(root, rel, body)
    _nh_commit(root, msg)
    return _evp_head(root)


def _evp_last_json(text):
    import json as _j
    for ln in reversed([x for x in str(text).split("\n") if x.strip()]):
        try:
            d = _j.loads(ln)
        except ValueError:
            continue
        if isinstance(d, dict):
            return d
    return {}


def _evp_pack(root, rng, out=_EVP_OUT, *extra, env=None):
    r = subprocess.run([sys.executable, GRAPHCTL, "evidence-pack", rng, "--out", str(out), *extra],
                       capture_output=True, text=True, cwd=str(root), env=env)
    return r, (_evp_last_json(r.stdout) if "--json" in extra else {})


def _evp_lens(root, rng, *extra, env=None):
    r = subprocess.run([sys.executable, GRAPHCTL, "dispatch-lens", rng, "--repo", str(root), "--no-cache", *extra],
                       capture_output=True, text=True, cwd=str(root), env=env)
    return r, (_evp_last_json(r.stdout) if "--json" in extra else {})


def _evp_doc(root, out=_EVP_OUT):
    import json as _j
    return _j.loads((root / out).read_text(encoding="utf-8"))


def _evp_marker_linter(helper, count_file=None, marker="BAD", rule="R1", msg="新問題-MSG-SENTINEL", sleep=0, pid_file=None):
    """假檢查工具(同 _lng_fake_linter 的報法):每遇到 marker 報一條;給 count_file 時每跑一次在那支檔加一行;
    給 sleep 時先把自己的程序群組編號寫進 pid_file 再睡。回一條含兩個佔位的命令。"""
    script = Path(helper) / f"lint_{rule}.py"
    script.write_text(
        "import sys, json, os, time\n"
        f"COUNT = {str(count_file) if count_file else ''!r}\n"
        f"PIDF = {str(pid_file) if pid_file else ''!r}\n"
        f"SLEEP = {sleep!r}\n"
        "if COUNT:\n"
        "    open(COUNT, 'a').write('run\\n')\n"
        "if PIDF:\n"
        "    open(PIDF, 'a').write(str(os.getpgid(0)) + '\\n')\n"
        "if SLEEP:\n"
        "    time.sleep(SLEEP)\n"
        "out = sys.argv[1]\n"
        "res = []\n"
        "for t in sys.argv[2:]:\n"
        "    try:\n"
        "        lines = open(t, encoding='utf-8', errors='replace').read().splitlines()\n"
        "    except OSError:\n"
        "        continue\n"
        "    for i, ln in enumerate(lines, 1):\n"
        f"        if {marker!r} in ln:\n"
        f"            res.append({{'ruleId': {rule!r}, 'message': {{'text': {msg!r}}}, 'locations': [\n"
        "                {'physicalLocation': {'artifactLocation': {'uri': t}, 'region': {'startLine': i, 'endLine': i}}}]})\n"
        "json.dump({'version': '2.1.0', 'runs': [{'tool': {'driver': {'name': 'Fake'}}, 'results': res}]}, open(out, 'w'))\n",
        encoding="utf-8")
    return f"{sys.executable} {script} {{LINT_SARIF_OUT}} {{LINT_FILES}}"


def _evp_rows(doc):
    return {r.get("source"): r for r in doc.get("sources") or []}


def _evp_write_pack(root, data, rel=_EVP_OUT):
    import hashlib as _hl
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return f"{rel}#{_hl.sha256(data).hexdigest()}"


def t_evidence_pack_stable_ids():
    """[S1] 證據包編號:欄不同編號不同、六欄全同併一筆、欄內含分隔字元的兩組不同欄位編號不同、撞號的後者帶 -2;
    同一範圍輸入不變連跑兩次,兩份檔逐位元相同。預期值:預期值表 S1。"""
    import hashlib as _hl
    m = _lng_module()

    def it(**k):
        return dict({"source": "lint:Fake", "rule": "R1", "file": "a.py", "line": 3}, **k)
    a = m._evidence_pack_items([it(column=1), it(column=2)])
    check("S1 同檔同行同規則、欄不同 → 兩筆、編號不同", len(a) == 2 and a[0]["id"] != a[1]["id"], str(a))
    b = m._evidence_pack_items([it(), it()])
    check("S1 六欄全同 → 併成一筆", len(b) == 1, str(b))
    # 六欄每一欄都要參與去重與編號(代碼審 r3 邊界 F1:只變過 column、file,拿掉 line/rule/commit 任一欄測試照綠)
    for lbl, pair in (("只差行號", [it(line=3), it(line=4)]), ("只差規則", [it(rule="R1"), it(rule="R2")]),
                      ("只差提交", [it(source="secret-scan", commit="aaaaaaaa"), it(source="secret-scan", commit="bbbbbbbb")]),
                      ("只差來源", [it(source="lint:A"), it(source="lint:B")])):
        got = m._evidence_pack_items(pair)
        check(f"S1 {lbl} → 兩筆、編號不同", len(got) == 2 and got[0]["id"] != got[1]["id"], str(got))
        # 編號只由自己的六欄算、不靠撞號尾碼分開(r4 世界 #2:雜湊少算一欄時兩筆變成 E…、E…-2,只比「不同」照綠)
        check(f"S1 {lbl} → 兩筆都是不帶尾碼的 E 加 12 字", all(__import__("re").fullmatch(r"E[0-9a-f]{12}", x["id"]) for x in got), str(got))
        got1 = m._evidence_pack_items(pair[1:])
        check(f"S1 {lbl} → 單獨算那筆,編號跟兩筆一起算時相同(不受排在前面的鄰居影響)",
              len(got1) == 1 and got1[0]["id"] == got[1]["id"], f"{got1} {got}")
    srt = m._evidence_pack_items([it(line=10), it(line=9)])
    check("S1 同檔行號是整數 → 照數字排(9 在 10 前;r4 邊界 #3:照字串排會是 10 在前)", [x["line"] for x in srt] == [9, 10], str(srt))
    c = m._evidence_pack_items([{"source": "lint:a\x1fb", "file": "c", "rule": "", "line": ""},
                                {"source": "lint:a", "file": "b\x1fc", "rule": "", "line": ""}])
    check("S1 欄內含分隔字元的兩組不同欄位 → 編號不同", len(c) == 2 and c[0]["id"] != c[1]["id"], str(c))
    check("S1 編號是 E 加 12 個十六進位字", all(__import__("re").fullmatch(r"E[0-9a-f]{12}", x["id"]) for x in a + c), str(a + c))
    real = m._evidence_pack_hash
    m._evidence_pack_hash = lambda fields: "0" * 64
    try:
        d = m._evidence_pack_items([it(file="b.py"), it(file="a.py")])
    finally:
        m._evidence_pack_hash = real
    check("S1 六欄不同而編號撞上 → 排序在後的那筆帶 -2",
          [x["file"] for x in d] == ["a.py", "b.py"] and d[0]["id"] == "E000000000000" and d[1]["id"] == "E000000000000-2", str(d))
    helper = Path(tempfile.mkdtemp(prefix="gctl-evp-s1-"))
    root, base = _evp_repo([_evp_marker_linter(helper)])
    head = _evp_change(root, {_EVP_SRC: "def pay(x):\n    BAD = 1\n    return x\n"})
    r1, _d = _evp_pack(root, f"{base}..{head}", "governance/review-reports/證據迴圈/r1-evidence.json")
    r2, _d = _evp_pack(root, f"{base}..{head}", "governance/review-reports/證據迴圈/r1b-evidence.json")
    f1 = root / "governance/review-reports/證據迴圈/r1-evidence.json"
    f2 = root / "governance/review-reports/證據迴圈/r1b-evidence.json"
    check("★前置★ S1 兩次都寫出證據包", r1.returncode == 0 and r2.returncode == 0 and f1.is_file() and f2.is_file(),
          f"{r1.returncode} {r2.returncode} {r1.stderr[-300:]} {r2.stderr[-300:]}")
    check("★前置★ S1 證據包裡真的有條目", f1.is_file() and len(_evp_doc(root, "governance/review-reports/證據迴圈/r1-evidence.json")["items"]) >= 1, "")
    check("S1 同一範圍輸入不變連跑兩次 → 兩份檔 sha256 相同",
          f1.is_file() and f2.is_file() and _hl.sha256(f1.read_bytes()).hexdigest() == _hl.sha256(f2.read_bytes()).hexdigest(), "")


def t_evidence_pack_fields_no_snippet():
    """[S2] 檔頭有 base、head 完整提交編號與 evidence_pack_v1;每筆只有 source、rule、file、line、id(工具有給才多 column、commit),
    沒有 snippet、message;工具訊息與程式片段的字樣都不在檔裡。預期值:預期值表 S2。"""
    import re as _re
    helper = Path(tempfile.mkdtemp(prefix="gctl-evp-s2-"))
    root, base = _evp_repo([_evp_marker_linter(helper)])
    head = _evp_change(root, {_EVP_SRC: "def pay(x):\n    BAD = 'CODE-SNIPPET-SENTINEL'\n    fh = open('x')\n    return x\n"})
    r, d = _evp_pack(root, f"{base}..{head}", _EVP_OUT, "--json")
    check("★前置★ S2 寫成證據包", r.returncode == 0 and (root / _EVP_OUT).is_file(), r.stderr[-400:])
    if not (root / _EVP_OUT).is_file():
        return
    raw = (root / _EVP_OUT).read_text(encoding="utf-8")
    doc = _evp_doc(root)
    check("S2 檔頭 base、head 是 40 碼完整提交編號、格式版本 evidence_pack_v1",
          doc.get("base") == base and doc.get("head") == head and _re.fullmatch(r"[0-9a-f]{40}", doc.get("base") or "")
          and doc.get("format") == "evidence_pack_v1", str({k: doc.get(k) for k in ("base", "head", "format")}))
    lint = [x for x in doc["items"] if x.get("source") == "lint:Fake"]
    check("★前置★ S2 有一筆有位置的新增告警", len(lint) == 1 and lint[0].get("file") == _EVP_SRC and lint[0].get("line") == 2, str(doc["items"]))
    allowed, need = {"source", "rule", "file", "line", "id", "column", "commit", "fingerprint"}, {"source", "rule", "file", "line", "id"}
    bad = [x for x in doc["items"] if not (need <= set(x) <= allowed) or "fingerprint" in x]
    check("S2 每筆鍵只有 source、rule、file、line、id(工具有給才多 column、commit)", not bad, str(bad)[:300])
    check("S2 沒有 snippet、message 欄位", not any(("snippet" in x or "message" in x) for x in doc["items"]), "")
    check("S2 工具訊息與程式片段的字樣都不在證據包檔裡",
          "MSG-SENTINEL" not in raw and "CODE-SNIPPET-SENTINEL" not in raw and "open(" not in raw and "close" not in raw, raw[:300])
    check("S2 --json 印那一行、相對路徑與 sha256", d.get("line", "").startswith(f"LUMOS-EVIDENCE: {_EVP_OUT}#") and len(d.get("sha256", "")) == 64, str(d))


def t_evidence_pack_range_edges():
    """[S3] base 等於 head 回 2、pack_fail empty_range;範圍格式錯(不是 <base>..<head>、三點、- 開頭)回 2、pack_fail bad_range;
    base 是分支上的提交、跟主線有分岔點回 0;兩端同一個分支提交回 2;兩端同一個跟主線沒有共同祖先的提交回 4
    (Projects/證據包起點不必在主線_計劃 S3 改寫);
    範圍只改 README → 照樣寫檔、清單空、來源狀態照列。預期值:預期值表 S3。"""
    root, base = _evp_repo()
    r, d = _evp_pack(root, f"{base}..{base}", _EVP_OUT, "--json")
    check("S3 base 等於 head → rc2、pack_fail empty_range、沒寫檔", r.returncode == 2 and d.get("pack_fail") == "empty_range"
          and not (root / _EVP_OUT).exists(), f"rc={r.returncode} {d} {r.stderr[-200:]}")
    for bad in ("abc", f"{base}...{base}"):
        r, d = _evp_pack(root, bad, _EVP_OUT, "--json")
        check(f"S3 範圍格式錯({bad[:12]}…)→ rc2、pack_fail bad_range(不是 git_failed)、沒寫檔", r.returncode == 2
              and d.get("pack_fail") == "bad_range" and not (root / _EVP_OUT).exists(), f"rc={r.returncode} {d} {r.stderr[-200:]}")
    # 兩端寫法不同、解析後是同一個提交 → 照樣是空範圍(比的是完整提交編號,不是原字串;代碼審 r3 邊界 F4)
    r, d = _evp_pack(root, f"main..{base}", _EVP_OUT, "--json")
    check("S3 main..<同一提交的完整編號> → rc2、pack_fail empty_range", r.returncode == 2 and d.get("pack_fail") == "empty_range"
          and not (root / _EVP_OUT).exists(), f"rc={r.returncode} {d} {r.stderr[-200:]}")
    # 格式對、提交不存在 → git_failed(不是 bad_range;代碼審 r2 整合與邊界指出案例敘述與程式不符)
    r, d = _evp_pack(root, f"{'0' * 40}..{base}", _EVP_OUT, "--json")
    check("S3 格式對但提交不存在 → rc2、pack_fail git_failed、沒寫檔", r.returncode == 2 and d.get("pack_fail") == "git_failed"
          and not (root / _EVP_OUT).exists(), f"rc={r.returncode} {d} {r.stderr[-200:]}")
    # - 開頭的範圍在命令列會被當成選項(argparse 先擋),直接叫範圍檢查那一支
    got = _lng_module()._evidence_pack_range(root, f"-x..{base}", lambda code, msg, rc=2: (code, rc))
    check("S3 範圍 - 開頭 → bad_range、rc2", got == ("bad_range", 2), str(got))
    _nh_git(root, "checkout", "-qb", "side")
    side = _evp_change(root, {"side.txt": "x\n"})
    _nh_git(root, "checkout", "-q", "main")
    head = _evp_change(root, {"README.md": "# 說明\n"})
    # 起點是分支上的提交、跟主線有分岔點 → 放行(Projects/證據包起點不必在主線_計劃 S3;寫到另一個檔名,後段還要用 _EVP_OUT)
    side_out = "governance/review-reports/證據迴圈/r1-side-evidence.json"
    r, d = _evp_pack(root, f"{side}..{head}", side_out, "--json")
    check("S3 起點在分支上、跟主線有分岔點 → rc0、寫檔", r.returncode == 0 and not d.get("pack_fail")
          and (root / side_out).is_file(), f"rc={r.returncode} {d} {r.stderr[-200:]}")
    # 兩端是同一個不在主線的提交:找得到分岔點,所以是空範圍(rc2)
    r, d = _evp_pack(root, f"{side}..{side}", _EVP_OUT, "--json")
    check("S3 兩端同一個分支提交 → rc2、pack_fail empty_range、沒寫檔", r.returncode == 2
          and d.get("pack_fail") == "empty_range" and not (root / _EVP_OUT).exists(), f"rc={r.returncode} {d} {r.stderr[-200:]}")
    # 兩端是同一個跟主線沒有共同祖先的提交:先判算不出分岔點(rc4),不是空範圍(兩個判斷對調要紅)
    _nh_git(root, "checkout", "-q", "--orphan", "orph")
    orph = _evp_change(root, {"orph.txt": "o\n"})
    _nh_git(root, "checkout", "-q", "main")
    r, d = _evp_pack(root, f"{orph}..{orph}", _EVP_OUT, "--json")
    check("S3 兩端同一個跟主線沒有共同祖先的提交 → rc4、pack_fail base_not_mainline(不是 empty_range)", r.returncode == 4
          and d.get("pack_fail") == "base_not_mainline" and not (root / _EVP_OUT).exists(), f"rc={r.returncode} {d} {r.stderr[-200:]}")
    r, d = _evp_pack(root, f"{base}..{head}", _EVP_OUT, "--json")
    doc = _evp_doc(root) if (root / _EVP_OUT).is_file() else {}
    rows = _evp_rows(doc)
    check("S3 只改 README → rc0、寫檔、證據清單是空的", r.returncode == 0 and doc.get("items") == [], f"rc={r.returncode} {r.stderr[-300:]} {doc}")
    check("S3 來源狀態照列(新增告警閘、pitfalls、pitfalls-stack 各一列)",
          {"lint:*", "pitfalls", "pitfalls-stack"} <= set(rows) and rows.get("lint:*", {}).get("state") == "not_checked", str(rows))


def _evp_side_repo(cfg=None):
    """主線 A;從 A 開分支 side:B(加一支檔)、C(改 src/pay.py)。停在 side。→ (root, A, B, C)。"""
    root, a = _evp_repo(cfg=cfg)
    _nh_git(root, "checkout", "-qb", "side")
    b = _evp_change(root, {"side.txt": "x\n"}, "B")
    c = _evp_change(root, {_EVP_SRC: "def pay(x):\n    return x + 1\n"}, "C")
    return root, a, b, c


def _evp_tips(stderr):
    return [ln for ln in str(stderr).split("\n") if ln.startswith("提醒:") and "分岔點" in ln]


def t_evidence_pack_branch_base_allowed():
    """[S1][S2][S4] 範圍起點是功能分支上的提交(跟主線有分岔點)→ 回 0、寫檔、檔頭起點是那個提交,標準錯誤有一行提醒(含分岔點前 12 碼);
    起點在主線上不印提醒;輸出位置被擋、寫檔被擋時不印提醒;跟主線沒有共同祖先、本機沒有主線 → 回 4、不寫檔、訊息講是哪一種。
    預期值:Projects/證據包起點不必在主線_計劃 預期值表 S1、S2、S4。"""
    root, a, b, c = _evp_side_repo()
    r, d = _evp_pack(root, f"{b}..{c}", _EVP_OUT, "--json")
    doc = _evp_doc(root) if (root / _EVP_OUT).is_file() else {}
    check("S1 起點是分支上的提交 → rc0、寫檔、檔頭 base 是 B、head 是 C", r.returncode == 0 and doc.get("base") == b and doc.get("head") == c,
          f"rc={r.returncode} {d} {r.stderr[-300:]}")
    tips = _evp_tips(r.stderr)
    check("S4 起點不在主線而放行 → 標準錯誤恰一行提醒,含分岔點 A 的前 12 碼與「新增告警」", len(tips) == 1 and a[:12] in tips[0]
          and "新增告警" in tips[0] and a[:13] not in tips[0], r.stderr[-400:])
    out2 = "governance/review-reports/證據迴圈/r2-evidence.json"
    r, d = _evp_pack(root, f"{a}..{c}", out2, "--json")
    check("S4 對照:起點在主線上 → rc0、沒有那行提醒、沒有「不在主線」字樣", r.returncode == 0 and not _evp_tips(r.stderr)
          and "不在主線" not in r.stderr and "不在本機看到的主線" not in r.stderr, r.stderr[-400:])
    outside = Path(tempfile.mkdtemp(prefix="gctl-evp-bb-")) / "x.json"
    r, d = _evp_pack(root, f"{b}..{c}", str(outside), "--json")
    check("S4 輸出位置被擋 → 不印提醒(沒有證據包產出)", r.returncode != 0 and d.get("pack_fail") == "out_outside_repo"
          and not _evp_tips(r.stderr), f"rc={r.returncode} {d} {r.stderr[-300:]}")
    # 範圍過了、走到寫檔才失敗(out2 已有另一個範圍的證據包,內容不同):照樣不印提醒(只看有沒有分岔點就印的寫法要紅)
    r, d = _evp_pack(root, f"{b}..{c}", out2, "--json")
    check("S4 寫檔那一步被擋(同名檔內容不同)→ 不印提醒", r.returncode != 0 and d.get("pack_fail") == "out_conflict"
          and not _evp_tips(r.stderr), f"rc={r.returncode} {d} {r.stderr[-300:]}")
    _nh_git(root, "checkout", "-q", "--orphan", "orph")
    x = _evp_change(root, {"o1.txt": "1\n"}, "X")
    y = _evp_change(root, {"o2.txt": "2\n"}, "Y")
    out3 = "governance/review-reports/證據迴圈/r3-evidence.json"
    r, d = _evp_pack(root, f"{x}..{y}", out3, "--json")
    check("S2 跟主線沒有共同祖先 → rc4、pack_fail base_not_mainline、沒寫檔、訊息含「共同祖先」、不含「淺層」", r.returncode == 4
          and d.get("pack_fail") == "base_not_mainline" and not (root / out3).exists() and "共同祖先" in r.stderr
          and "淺層" not in r.stderr and not _evp_tips(r.stderr), f"rc={r.returncode} {d} {r.stderr[-300:]}")
    _nh_git(root, "checkout", "-q", "side")
    _nh_git(root, "branch", "-m", "main", "trunk")
    r, d = _evp_pack(root, f"{b}..{c}", out3, "--json")
    check("S2 本機沒有 main 也沒有 master → rc4、pack_fail base_not_mainline、沒寫檔、訊息含「找不到」", r.returncode == 4
          and d.get("pack_fail") == "base_not_mainline" and not (root / out3).exists() and "找不到" in r.stderr
          and "共同祖先" not in r.stderr, f"rc={r.returncode} {d} {r.stderr[-300:]}")


def t_evidence_pack_shallow_says_shallow():
    """[S9] 淺層複製裡起點跟主線算不出分岔點 → 回 4、訊息講淺層(不講沒有共同祖先);完整 repo 同一個範圍照常放行。
    預期值:Projects/證據包起點不必在主線_計劃 預期值表 S9。"""
    root, a, b, c = _evp_side_repo()
    _nh_git(root, "checkout", "-q", "main")
    m = _evp_change(root, {"main.txt": "m\n"}, "M")
    dst = Path(tempfile.mkdtemp(prefix="gctl-evp-shallow-")) / "clone"
    cl = subprocess.run(["git", "clone", "-q", "--depth", "1", "--no-single-branch", root.resolve().as_uri(), str(dst)],
                        capture_output=True, text=True)
    sh = _nh_git(dst, "rev-parse", "--is-shallow-repository").stdout.strip()
    mb = _nh_git(dst, "merge-base", c, m)
    check("★前置★ S9 複製是淺層、兩個頂端都在、算分岔點回 1", cl.returncode == 0 and sh == "true" and mb.returncode == 1
          and _nh_git(dst, "cat-file", "-e", f"{c}^{{commit}}").returncode == 0, f"{cl.stderr[-200:]} sh={sh} mb={mb.returncode}")
    r, d = _evp_pack(dst, f"{c}..{m}", _EVP_OUT, "--json")
    check("S9 淺層複製算不出分岔點 → rc4、pack_fail base_not_mainline、沒寫檔", r.returncode == 4 and d.get("pack_fail") == "base_not_mainline"
          and not (dst / _EVP_OUT).exists(), f"rc={r.returncode} {d} {r.stderr[-300:]}")
    check("S9 訊息含「淺層」、不含「共同祖先」", "淺層" in r.stderr and "共同祖先" not in r.stderr, r.stderr[-300:])
    r, d = _evp_pack(root, f"{c}..{m}", _EVP_OUT, "--json")
    check("S9 對照:完整 repo 同一個範圍 → rc0、寫檔", r.returncode == 0 and (root / _EVP_OUT).is_file(), f"rc={r.returncode} {d} {r.stderr[-300:]}")


def t_lens_evidence_pack_branch_base_attaches():
    """[S5] 範圍起點是功能分支上的提交:真的執行派工鏡頭,圖譜段照舊回 4(起點不在主線),回傳裡帶證據包段;
    分岔點那版把 evidence_pack.gate 設成 off、分支自己改回 on → 不帶。預期值:Projects/證據包起點不必在主線_計劃 預期值表 S5。"""
    import json as _j
    root, a, b, c = _evp_side_repo()
    r, d = _evp_pack(root, f"{b}..{c}", _EVP_OUT, "--json")
    val = d.get("line", "").partition("LUMOS-EVIDENCE: ")[2]
    check("★前置★ S5 分支起點的證據包寫成", r.returncode == 0 and val, f"rc={r.returncode} {r.stderr[-300:]}")
    r, d = _evp_lens(root, f"{b}..{c}", "--json", f"--evidence={val}")
    et = d.get("evidence_text") or ""
    check("S5 鏡頭照舊回 4、lens_fail base_not_mainline", r.returncode == 4 and d.get("lens_fail") == "base_not_mainline", f"rc={r.returncode} {str(d)[:300]}")
    check("S5 回傳帶證據包段(沒有 evidence_fail、以 [證據包] 開頭、不是「沒附上」那一行)", "evidence_fail" not in d
          and et.startswith("[證據包]") and "證據包沒附上" not in et, str(d)[:400])
    root2, a2 = _evp_repo(cfg={"evidence_pack": {"gate": "off"}})
    _nh_git(root2, "checkout", "-qb", "side")
    b2 = _evp_change(root2, {".lumos/config.json": _j.dumps({"evidence_pack": {"gate": "on"}})}, "B")
    c2 = _evp_change(root2, {_EVP_SRC: "def pay(x):\n    return x + 1\n"}, "C")
    r, d = _evp_pack(root2, f"{b2}..{c2}", _EVP_OUT, "--json")
    val2 = d.get("line", "").partition("LUMOS-EVIDENCE: ")[2]
    check("★前置★ S5 對照組的證據包寫成", r.returncode == 0 and val2, f"rc={r.returncode} {r.stderr[-300:]}")
    r, d = _evp_lens(root2, f"{b2}..{c2}", "--json", f"--evidence={val2}")
    check("S5 分岔點那版 off、分支改回 on → 不帶證據包段", r.returncode == 4 and not d.get("evidence_text") and "evidence_fail" not in d,
          f"rc={r.returncode} {str(d)[:300]}")


def t_lens_evidence_pack_accepts_narrower():
    """[S7][S8] 證據包比派工範圍窄(終點相同、派工起點是證據包起點的祖先、證據包起點是終點的祖先)→ 附上,段裡多一行講涵蓋哪一段;
    終點不同、派工起點不是證據包起點的祖先、證據包起點在另一條分支上、檔頭起點不是提交編號的形狀、起點等於終點 → range_mismatch;
    兩端相同 → 沒有那一行。預期值:Projects/證據包起點不必在主線_計劃 預期值表 S7、S8。"""
    import json as _j
    root, a, b, c = _evp_side_repo()
    r, d = _evp_pack(root, f"{b}..{c}", _EVP_OUT, "--json")
    val = d.get("line", "").partition("LUMOS-EVIDENCE: ")[2]
    check("★前置★ S7 分段證據包 B..C 寫成", r.returncode == 0 and val, f"rc={r.returncode} {r.stderr[-300:]}")
    pack_bytes = (root / _EVP_OUT).read_bytes() if (root / _EVP_OUT).is_file() else b"{}"   # 後面切分支會帶走工作目錄的檔,切完照原樣寫回
    r, d = _evp_lens(root, f"{a}..{c}", "--json", f"--evidence={val}")
    et = d.get("evidence_text") or ""
    check("S7 派工範圍 A..C 配 B..C 的證據包 → 附上(沒有 evidence_fail、不是「沒附上」)", r.returncode == 0 and "evidence_fail" not in d
          and et.startswith("[證據包]") and "證據包沒附上" not in et, f"rc={r.returncode} {str(d)[:400]}")
    narrow = [ln for ln in et.split("\n") if "只涵蓋" in ln]
    check("S7 段裡恰一行講涵蓋範圍:含 B、C 各前 12 碼與「新增告警」,不含第 13 碼", len(narrow) == 1 and b[:12] in narrow[0]
          and c[:12] in narrow[0] and "新增告警" in narrow[0] and b[:13] not in et and c[:13] not in et, et[:500])

    def mismatch(label, rng, v):
        r, d = _evp_lens(root, rng, "--json", f"--evidence={v}")
        check(f"S7 {label} → evidence_fail range_mismatch、段是「沒附上」那一行、沒有涵蓋範圍那行", d.get("evidence_fail") == "range_mismatch"
              and "證據包沒附上" in (d.get("evidence_text") or "") and "只涵蓋" not in (d.get("evidence_text") or ""),
              f"rc={r.returncode} {str(d)[:300]} {r.stderr[-200:]}")

    dd = _evp_change(root, {"side2.txt": "y\n"}, "D")
    mismatch("終點不同(派工 A..D)", f"{a}..{dd}", val)
    _nh_git(root, "checkout", "-q", "main")
    m = _evp_change(root, {"main.txt": "m\n"}, "M")
    _evp_write_pack(root, pack_bytes)
    mismatch("派工起點 M 不是證據包起點的祖先(派工 M..C)", f"{m}..{c}", val)
    _nh_git(root, "checkout", "-qb", "s2", a)
    z = _evp_change(root, {"z.txt": "z\n"}, "Z")
    _evp_write_pack(root, pack_bytes)
    outz = "governance/review-reports/證據迴圈/rz-evidence.json"
    r, d = _evp_pack(root, f"{z}..{c}", outz, "--json")
    valz = d.get("line", "").partition("LUMOS-EVIDENCE: ")[2]
    check("★前置★ S7 另一條分支起點的證據包 Z..C 寫成", r.returncode == 0 and valz, f"rc={r.returncode} {r.stderr[-300:]}")
    mismatch("證據包起點 Z 在另一條分支上、不是終點的祖先(派工 A..C)", f"{a}..{c}", valz)
    doc = _evp_doc(root)
    for label, base_val in (("檔頭 base 是 -x", "-x"), ("檔頭 base 不是字串", 7), ("檔頭 base 是分支名", "side"),
                            ("檔頭 base 等於終點", c)):
        bad = dict(doc, base=base_val)
        v = _evp_write_pack(root, _j.dumps(bad, ensure_ascii=False).encode("utf-8"), "governance/review-reports/證據迴圈/rbad-evidence.json")
        mismatch(label, f"{a}..{c}", v)
    outs = "governance/review-reports/證據迴圈/rs-evidence.json"
    r, d = _evp_pack(root, f"{a}..{c}", outs, "--json")
    vals = d.get("line", "").partition("LUMOS-EVIDENCE: ")[2]
    r, d = _evp_lens(root, f"{a}..{c}", "--json", f"--evidence={vals}")
    es = d.get("evidence_text") or ""
    check("S8 兩端相同 → 附上、沒有涵蓋範圍那一行", vals and "evidence_fail" not in d and es.startswith("[證據包]")
          and "只涵蓋" not in es and "證據包沒附上" not in es, f"rc={r.returncode} {str(d)[:300]}")
    check("S8 兩端相同的段等於直接組字的結果(逐字)", es == _lng_module()._lens_evidence_text(_evp_doc(root, outs)), es[:300])


def t_evidence_pack_out_guard():
    """[S4] --out 在 governance/review-reports/ 以外、或經過符號連結的目錄 → 拒絕並印 pack_fail;目標已存在而內容相同成功,
    內容不同(改了宣告)拒絕並印刪檔的字面指令。預期值:預期值表 S4。"""
    helper = Path(tempfile.mkdtemp(prefix="gctl-evp-s4-"))
    root, base = _evp_repo([_evp_marker_linter(helper)])
    head = _evp_change(root, {_EVP_SRC: "def pay(x):\n    BAD = 1\n    return x\n"})
    rng = f"{base}..{head}"
    outside = Path(tempfile.mkdtemp(prefix="gctl-evp-out-")) / "x.json"
    r, d = _evp_pack(root, rng, str(outside), "--json")
    check("S4 --out /tmp 下 → 拒絕、pack_fail out_outside_repo、沒寫檔", r.returncode == 2 and d.get("pack_fail") == "out_outside_repo"
          and not outside.exists(), f"rc={r.returncode} {d}")
    victim = Path(tempfile.mkdtemp(prefix="gctl-evp-victim-"))
    (root / "governance" / "review-reports").mkdir(parents=True, exist_ok=True)
    _os_mod.symlink(str(victim), root / "governance" / "review-reports" / "lnk")
    r, d = _evp_pack(root, rng, "governance/review-reports/lnk/r1-evidence.json", "--json")
    check("S4 --out 經過符號連結的目錄 → 拒絕、有 pack_fail、連結那頭沒有新檔", r.returncode == 2 and d.get("pack_fail") in ("out_outside_repo", "out_conflict")
          and not (victim / "r1-evidence.json").exists(), f"rc={r.returncode} {d}")
    r, d = _evp_pack(root, rng, _EVP_OUT, "--json")
    check("★前置★ S4 第一次寫成", r.returncode == 0 and (root / _EVP_OUT).is_file(), r.stderr[-300:])
    before = (root / _EVP_OUT).read_bytes() if (root / _EVP_OUT).is_file() else b""
    r, d = _evp_pack(root, rng, _EVP_OUT, "--json")
    check("S4 同內容重跑 → 成功", r.returncode == 0 and d.get("line", "").startswith("LUMOS-EVIDENCE:"), f"rc={r.returncode} {r.stderr[-300:]}")
    _lng_declare(root, [_evp_marker_linter(helper, rule="R2")])
    r, d = _evp_pack(root, rng, _EVP_OUT, "--json")
    check("S4 改了宣告後重跑同一個檔 → 拒絕、pack_fail out_conflict、舊檔不動", r.returncode == 2 and d.get("pack_fail") == "out_conflict"
          and (root / _EVP_OUT).read_bytes() == before, f"rc={r.returncode} {d}")
    check("S4 拒絕訊息印出刪檔的字面指令,並提醒先確認沒有派工詞還引用舊的 sha256",
          "rm " in r.stderr and "r1-evidence.json" in r.stderr and "sha256" in r.stderr, r.stderr[-500:])


def t_evidence_pack_size_cap():
    """[S5] 超過 1 MB:寫出的檔不超過 1 MB(照 UTF-8 位元組量),來源狀態列都在,lint:* 先於 pitfalls、pitfalls 先於 pitfalls-stack 被刪,
    其他來源刪光仍超過時密鑰命中也從尾端刪(絕不整份寫不出),被截的來源在自己的狀態列記另有幾筆;密鑰剛好 2000 筆全留、2001 筆留 2000 筆記另有 1 筆、
    3000 筆留 2000 筆記另有 1000 筆;2000 筆中文 200 字檔名的密鑰命中寫得出來、檔 ≤ 1 MB、留下的加上另有的等於 2000。
    中文照原樣寫(不變成 \\uXXXX)、控制與隱形字元照 _json_text_escaped 跳脫;鍵照字母排。預期值:預期值表 S5。"""
    import json as _j
    m = _lng_module()
    b, h = "a" * 40, "b" * 40
    rows = [{"source": "lint:*", "state": "checked", "detail": ""}, {"source": "pitfalls", "state": "checked", "detail": ""},
            {"source": "pitfalls-stack", "state": "checked", "detail": ""}, {"source": "secret-scan", "state": "checked", "detail": ""}]

    def counts(doc):
        got = {}
        for x in doc["items"]:
            got[x["source"]] = got.get(x["source"], 0) + 1
        return got
    lint = [{"source": "lint:Fake", "rule": "R1", "file": f"src/m{i:05d}.py", "line": i} for i in range(20000)]
    pit = [{"source": "pitfalls", "rule": "資源", "file": f"src/p{i:05d}.py", "line": i} for i in range(20000)]
    sec = [{"source": "secret-scan", "rule": "generic-api-key", "file": f"conf/s{i}.env", "line": 1, "commit": "deadbeef",
            "fingerprint": f"fp{i}"} for i in range(3)]
    data = m._evidence_pack_build(b, h, rows, lint + pit + sec)
    doc = _j.loads(data.decode("utf-8"))
    got = counts(doc)
    rs = _evp_rows(doc)
    check("S5 寫出的檔不超過 1 MB", len(data) <= 1048576, str(len(data)))
    check("S5 來源狀態列全在", {"lint:*", "pitfalls", "pitfalls-stack", "secret-scan"} <= set(rs), str(rs))
    check("S5 3 筆密鑰命中都在", got.get("secret-scan") == 3, str(got))
    check("S5 lint:* 先於 pitfalls 被刪(pitfalls 有被刪時 lint 一筆不剩)",
          got.get("lint:Fake", 0) < 20000 and (got.get("pitfalls", 0) == 20000 or got.get("lint:Fake", 0) == 0), str(got))
    check("S5 被截的來源在自己的狀態列記另有幾筆沒寫進來",
          rs["lint:*"].get("omitted") == 20000 - got.get("lint:Fake", 0) and rs["pitfalls"].get("omitted") == 20000 - got.get("pitfalls", 0)
          and not rs["secret-scan"].get("omitted"), str(rs))
    # 剛好等於上限:照寫、不截、不丟例外(上限是「不超過」)
    exact = m._evidence_pack_build(b, h, rows, sec, cap=10 ** 9)
    check("S5 內容剛好等於上限 → 照寫、一筆不刪", m._evidence_pack_build(b, h, rows, sec, cap=len(exact)) == exact, str(len(exact)))
    # pitfalls 先於 pitfalls-stack 被刪(小上限造,省時):上限只夠刪一部分 pitfalls → pitfalls-stack 一筆不少;再小到 pitfalls 刪光 → 才刪 pitfalls-stack
    pit_s = [{"source": "pitfalls", "rule": "資源", "file": f"src/q{i:03d}.py", "line": i} for i in range(200)]
    stk = [{"source": "pitfalls-stack", "rule": f"kt-{i:03d}", "file": "-", "line": "-"} for i in range(200)]
    full = len(m._evidence_pack_build(b, h, rows, pit_s + stk, cap=10 ** 9))
    only_stk = len(m._evidence_pack_build(b, h, rows, stk, cap=10 ** 9))
    d4 = _j.loads(m._evidence_pack_build(b, h, rows, pit_s + stk, cap=full - 3000).decode("utf-8"))
    g4, r4 = counts(d4), _evp_rows(d4)
    check("S5 上限只夠刪一部分 pitfalls → pitfalls 被刪、pitfalls-stack 一筆不少",
          0 < g4.get("pitfalls", 0) < 200 and g4.get("pitfalls-stack") == 200 and r4["pitfalls"]["omitted"] == 200 - g4["pitfalls"]
          and not r4["pitfalls-stack"].get("omitted"), f"{g4} {r4}")
    d5 = _j.loads(m._evidence_pack_build(b, h, rows, pit_s + stk, cap=only_stk - 3000).decode("utf-8"))
    g5, r5 = counts(d5), _evp_rows(d5)
    check("S5 pitfalls 刪光還不夠 → 才刪 pitfalls-stack(從尾端)、兩列各記另有幾筆",
          g5.get("pitfalls", 0) == 0 and 0 < g5.get("pitfalls-stack", 0) < 200 and r5["pitfalls"]["omitted"] == 200
          and r5["pitfalls-stack"]["omitted"] == 200 - g5["pitfalls-stack"]
          and [x["rule"] for x in d5["items"]] == [f"kt-{i:03d}" for i in range(g5["pitfalls-stack"])], f"{g5} {r5}")
    for n, keep, om in ((2000, 2000, 0), (2001, 2000, 1), (3000, 2000, 1000)):
        many = [dict(sec[0], file=f"conf/k{i:04d}.env", fingerprint=f"k{i}") for i in range(n)]
        dd = _j.loads(m._evidence_pack_build(b, h, rows, many).decode("utf-8"))
        nk = sum(1 for x in dd["items"] if x["source"] == "secret-scan")
        check(f"S5 {n} 筆密鑰 → 檔內留 {keep} 筆、狀態列記另有 {om} 筆", nk == keep and _evp_rows(dd)["secret-scan"].get("omitted") == om,
              f"{nk} {_evp_rows(dd).get('secret-scan')}")
    longf = [dict(sec[0], file="d/" + "x" * 500 + ".env")]
    doc3 = _j.loads(m._evidence_pack_build(b, h, rows, longf).decode("utf-8"))
    check("S5 密鑰命中的檔名超過 200 字截斷", len(doc3["items"][0]["file"]) <= 201, str(len(doc3["items"][0]["file"])))
    # 2000 筆中文 200 字檔名的密鑰命中(加 100 筆 lint):其他來源刪光仍超過 → 密鑰也從尾端刪、記另有幾筆,寫得出來
    zh = [dict(sec[0], file="資" * 196 + f"{i:04d}", fingerprint=f"z{i}") for i in range(2000)]
    lint_s = lint[:100]
    try:
        dz = m._evidence_pack_build(b, h, rows, zh + lint_s)
        err = ""
    except Exception as e:
        dz, err = b"", f"{e.__class__.__name__}: {e}"
    check("S5 2000 筆中文 200 字檔名 → 寫得出來(不丟例外)", bool(dz) and not err, err)
    if dz:
        docz = _j.loads(dz.decode("utf-8"))
        gz, rz = counts(docz), _evp_rows(docz)
        kept = [x["file"] for x in docz["items"] if x["source"] == "secret-scan"]
        check("S5 2000 筆中文長檔名 → 檔 ≤ 1 MB、來源狀態列全在", len(dz) <= 1048576 and {"lint:*", "pitfalls", "pitfalls-stack", "secret-scan"} <= set(rz),
              str(len(dz)))
        check("S5 2000 筆中文長檔名 → 其他來源先刪光(lint 一筆不剩、記另有 100 筆)", gz.get("lint:Fake", 0) == 0 and rz["lint:*"]["omitted"] == 100, f"{gz} {rz}")
        check("S5 2000 筆中文長檔名 → 密鑰從尾端刪:留下的加另有的等於 2000、留下的是排序在前的那幾筆",
              0 < len(kept) < 2000 and rz["secret-scan"]["omitted"] == 2000 - len(kept)
              and kept == ["資" * 196 + f"{i:04d}" for i in range(len(kept))], f"{len(kept)} {rz['secret-scan']}")
        check("S5 中文照原樣寫進檔(每字 3 位元組 UTF-8,不是 \\uXXXX)", "資".encode("utf-8") in dz and b"\\u8cc7" not in dz, "")
        check("S5 派工鏡頭的密鑰狀態列印「另有 N 筆沒寫進來」",
              f"另有 {rz['secret-scan']['omitted']} 筆沒寫進來" in m._lens_evidence_text(docz), "")
    # 控制與隱形字元照 _json_text_escaped 跳脫(讀回值不變);鍵照字母排
    ctl = [{"source": "lint:Fake", "rule": "R\u202e1", "file": "a\x1bb.py", "line": 1}]
    dc = m._evidence_pack_build(b, h, rows, ctl)
    check("S5 控制與隱形字元跳脫成 \\uXXXX、讀回值不變", b"\\u202e" in dc and b"\\u001b" in dc and "\u202e".encode("utf-8") not in dc
          and b"\x1b" not in dc and _j.loads(dc.decode("utf-8"))["items"][0]["file"] == "a\x1bb.py", dc[:300].decode("utf-8", "replace"))
    keys = _j.loads(dc.decode("utf-8"), object_pairs_hook=lambda kv: [k for k, _v in kv])
    top = _j.loads(dc.decode("utf-8"), object_pairs_hook=lambda kv: kv)
    check("S5 鍵照字母排(檔頭、條目、來源狀態列)", [k for k, _v in top] == ["base", "format", "head", "items", "sources"]
          and all(list(it) == sorted(it) for it in (dict(x) for x in dict(top)["items"]))
          and all(list(r) == sorted(r) for r in (dict(x) for x in dict(top)["sources"])), str(keys)[:300])


def t_evidence_pack_lint_range_mode():
    """[S6] 範圍內已提交的改動、工作樹乾淨:.lumos/lint.json 宣告的命令對它報的那一筆進證據包(規則代號與位置,來源 lint:<driver 名>)。
    預期值:預期值表 S6(範圍版判定,不是工作樹模式)。"""
    helper = Path(tempfile.mkdtemp(prefix="gctl-evp-s6-"))
    root, base = _evp_repo([_evp_marker_linter(helper)])
    head = _evp_change(root, {_EVP_SRC: "def pay(x):\n    return x\n\nBAD = 2\n"})
    check("★前置★ S6 工作樹乾淨", _nh_git(root, "status", "--porcelain").stdout.strip() == "", _nh_git(root, "status", "--porcelain").stdout)
    r, _d = _evp_pack(root, f"{base}..{head}")
    doc = _evp_doc(root) if (root / _EVP_OUT).is_file() else {"items": []}
    hit = [x for x in doc["items"] if x.get("source") == "lint:Fake"]
    check("S6 證據包有那一筆(來源 lint:Fake、規則 R1、檔與行)",
          len(hit) == 1 and hit[0].get("rule") == "R1" and hit[0].get("file") == _EVP_SRC and hit[0].get("line") == 4,
          f"rc={r.returncode} {doc.get('items')} {r.stderr[-300:]}")
    check("S6 新增告警閘那列記有檢查", _evp_rows(doc).get("lint:*", {}).get("state") == "checked", str(doc.get("sources")))


def t_evidence_pack_lint_not_checked():
    """[S7] 新增告警閘一條命令都沒跑到 → 那個來源記「沒檢查」附狀態(off、no-config、env-unavailable、只有防竄改候選時附 no-config、
    不收那筆候選;被候選或擋下改寫成 blocked/warn 時照實際情況附 env-unavailable、no-files 或沒跑到的類別與筆數,不落成 no-files);
    有跑到但另有命令沒跑到或沒掃到 → 「部分沒檢查」逐類列筆數(環境類、預算、太長、其他、沒有檔案佔位、分隔字元拿光、檔太大、沒被涵蓋);
    都不寫成乾淨;人工放行掉的告警另記「另有 N 筆已放行」。預期值:預期值表 S7。
    判準來源:計劃〈範圍〉3 第①項;代碼審 code-證據包產生與派工注入 r1 f3、f4、f9、f13(每一類各一案例、斷言整句,不用會被別的字串命中的「1 條」)。"""
    m = _lng_module()
    helper = Path(tempfile.mkdtemp(prefix="gctl-evp-s7-"))
    change = {_EVP_SRC: "def pay(x):\n    BAD = 1\n    return x\n"}

    def row_of(root, base, head):
        row, items = m._evidence_lint_source(root, f"{base}..{head}")
        return row, items
    decl_root, base = _evp_repo([_evp_marker_linter(helper)], cfg={"lint_new": {"gate": "off"}})
    row, items = row_of(decl_root, base, _evp_change(decl_root, change))
    check("S7 lint_new 設 off → 沒檢查、附狀態 off", row["state"] == "not_checked" and "狀態 off" in row["detail"] and not items, str(row))
    none_root, base = _evp_repo()
    row, items = row_of(none_root, base, _evp_change(none_root, change))
    check("S7 沒有 lint.json → 沒檢查、附狀態 no-config", row["state"] == "not_checked" and "狀態 no-config" in row["detail"], str(row))
    root, base = _evp_repo(["definitely-not-installed-evp-tool {LINT_SARIF_OUT} {LINT_FILES}"])
    row, items = row_of(root, base, _evp_change(root, change))
    check("S7 宣告的工具沒裝 → 沒檢查、附狀態 env-unavailable", row["state"] == "not_checked" and "env-unavailable" in row["detail"], str(row))
    r2, commit = _tqg_gate_repo()
    mb = _e2e_tgit(r2, "rev-parse", "main").strip()
    h = _tqg_ignore(r2, commit)
    lv = m._lint_new_verdict(r2, f"{mb}..{h}")
    check("★前置★ S7 那次改動真的觸發一筆防竄改候選", any(not c.get("source") for c in lv.get("new") or []), str(lv.get("new"))[:300])
    row, items = m._evidence_lint_source(r2, f"{mb}..{h}")
    check("S7 沒宣告工具、只有防竄改候選 → 沒檢查、附 no-config、不收那筆候選",
          row["state"] == "not_checked" and "狀態 no-config" in row["detail"] and items == [], f"{row} {items}")
    sleeper = _evp_marker_linter(helper, rule="SLOW", sleep=60)
    root, base = _evp_repo([_evp_marker_linter(helper), sleeper], cfg={"lint_new": {"budget_sec": 6, "per_cmd_floor_sec": 1}})
    row, items = row_of(root, base, _evp_change(root, change))
    check("S7 兩條命令一條報告警、一條逾時 → 部分沒檢查、列環境類(逾時)1 條",
          row["state"] == "partial" and row["detail"].startswith("跑了 1 條命令;跑不出結果(工具沒裝、逾時或報告讀不了) 1 條")
          and any(x["rule"] == "R1" for x in items), f"{row} {items}")
    # 真的跑一次「命令全因預算沒跑到」(f9):預算 5 秒、單條保底 30 秒 → 一條都沒跑、狀態被改寫成 blocked;原因照實附,不落成 no-files
    root, base = _evp_repo([_evp_marker_linter(helper)], cfg={"lint_new": {"budget_sec": 5, "per_cmd_floor_sec": 30}})
    row, items = row_of(root, base, _evp_change(root, change))
    check("S7 宣告的命令全因時間預算沒跑到 → 沒檢查、附「時間預算不夠沒跑到 1 條」",
          row["state"] == "not_checked" and row["detail"] == "一條宣告的命令都沒跑到(時間預算不夠沒跑到 1 條)" and items == [], f"{row} {items}")
    # 部分沒檢查逐類(f3):直接餵判定結果的形狀(_lint_new_verdict 的 ran/undone/report_only/sep_emptied/oversize/uncovered),整句比對
    one = ["cmd-a"]
    for label, extra, want in (
            ("環境類 2 條", {"undone": [{"kind": "env"}] * 2}, "跑不出結果(工具沒裝、逾時或報告讀不了) 2 條"),
            ("預算 3 條", {"undone": [{"kind": "budget"}] * 3}, "時間預算不夠沒跑到 3 條"),
            ("太長 4 條", {"undone": [{"kind": "too-long"}] * 4}, "命令太長沒跑到 4 條"),
            ("其他沒跑到 5 條", {"undone": [{"kind": "weird"}] * 5}, "其他沒跑到 5 條"),
            ("沒有檔案佔位 6 條", {"report_only": ["x"] * 6}, "沒有檔案佔位而略過 6 條"),
            ("分隔字元拿光 7 條", {"sep_emptied": ["x"] * 7}, "檔路徑含分隔字元全被拿掉沒跑 7 條"),
            ("檔太大 8 支", {"oversize": [{"file": "a"}] * 8}, "檔太大沒掃 8 支"),
            ("沒被涵蓋 9 支", {"uncovered": [{"file": "a"}] * 9}, "沒被報告涵蓋 9 支"),
            ("環境類 1 條加檔太大 2 支", {"undone": [{"kind": "env"}], "oversize": [{}, {}]},
             "跑不出結果(工具沒裝、逾時或報告讀不了) 1 條、檔太大沒掃 2 支")):
        row = m._evidence_lint_row(decl_root, dict({"ran": one, "status": "blocked"}, **extra))
        check(f"S7 部分沒檢查:{label} → 只列這一類與筆數", row["state"] == "partial" and row["detail"] == f"跑了 1 條命令;{want}", str(row))
    row = m._evidence_lint_row(decl_root, {"ran": one, "undone": [{"kind": "guard"}], "status": "blocked"})
    check("S7 防竄改比對自己出錯(kind=guard)不算檢查命令沒跑到 → 有檢查", row["state"] == "checked" and row["detail"] == "跑了 1 條命令", str(row))
    row = m._evidence_lint_row(decl_root, {"ran": ["a", "b"], "status": "clean"})
    check("S7 命令都跑到、什麼都沒漏 → 有檢查、列跑了幾條", row["state"] == "checked" and row["detail"] == "跑了 2 條命令", str(row))
    # 一條都沒跑到、狀態被改寫成 blocked/warn(f4、f9):照實際情況附原因
    for label, r_, v, want in (
            ("有宣告、記了自動放行原因", decl_root, {"status": "blocked", "autopass_reason": "工具沒裝"}, "狀態 env-unavailable"),
            ("有宣告、沒有沒跑到的命令", decl_root, {"status": "warn"}, "狀態 no-files"),
            ("有宣告、命令全因預算沒跑到", decl_root, {"status": "blocked", "undone": [{"kind": "budget"}] * 2}, "時間預算不夠沒跑到 2 條"),
            ("有宣告、命令太長沒跑到", decl_root, {"status": "blocked", "undone": [{"kind": "too-long"}]}, "命令太長沒跑到 1 條"),
            ("沒宣告", none_root, {"status": "blocked"}, "狀態 no-config"),
            ("早退狀態照附", decl_root, {"status": "not-checked", "undone": [{"kind": "budget"}]}, "狀態 not-checked")):
        row = m._evidence_lint_row(r_, v)
        check(f"S7 一條都沒跑到:{label} → 沒檢查附「{want}」", row["state"] == "not_checked" and row["detail"] == f"一條宣告的命令都沒跑到({want})",
              str(row))
    # 放行掉的告警(f13):三種狀態都帶「另有 N 筆已放行」;沒放行不帶
    for label, v, state, want in (
            ("有檢查", {"ran": one, "waived": 3}, "checked", "跑了 1 條命令;另有 3 筆已放行"),
            ("部分沒檢查", {"ran": one, "waived": 2, "oversize": [{}]}, "partial", "跑了 1 條命令;檔太大沒掃 1 支;另有 2 筆已放行"),
            ("沒檢查", {"status": "off", "waived": 1}, "not_checked", "一條宣告的命令都沒跑到(狀態 off);另有 1 筆已放行"),
            ("沒放行", {"ran": one, "waived": 0}, "checked", "跑了 1 條命令"),
            ("放行筆數欄位不是整數(True)當沒有", {"ran": one, "waived": True}, "checked", "跑了 1 條命令")):
        row = m._evidence_lint_row(decl_root, v)
        check(f"S7 放行筆數:{label} → {want}", row["state"] == state and row["detail"] == want, str(row))


def _evp_pg_alive(pg):
    try:
        _os_mod.killpg(pg, 0)
        return True
    except OSError:
        return False


def _evp_sigterm_once(root, base, head, sigs, pgs, pidf):
    """[S8] 一次:在同一個測試倉跑 evidence-pack、等宣告命令開起來、依序送 sigs 裡的訊號。子程序的 SIGINT 先還原成預設
    (測試若從背景開、繼承到「忽略 SIGINT」,Python 不裝 Ctrl-C 處理,送了也收不到)。"""
    import signal as _sig
    import subprocess as _sp
    import time as _t
    names = "+".join(_sig.Signals(s).name for s in sigs)
    pidf.unlink(missing_ok=True)
    p = _sp.Popen([sys.executable, GRAPHCTL, "evidence-pack", f"{base}..{head}", "--out", _EVP_OUT], cwd=str(root),
                  stdout=_sp.PIPE, stderr=_sp.PIPE, text=True, preexec_fn=lambda: _sig.signal(_sig.SIGINT, _sig.SIG_DFL))
    t0 = _t.monotonic()
    while _t.monotonic() - t0 < 60 and not (pidf.is_file() and pidf.read_text().strip()):
        _t.sleep(0.05)
    pg = int(pidf.read_text().split()[0]) if pidf.is_file() and pidf.read_text().strip() else None
    if pg:
        pgs.append(pg)
    check(f"★前置★ S8 {names}:宣告命令開起來了", pg is not None and _evp_pg_alive(pg), "")
    check(f"★前置★ S8 {names}:lintbase 暫存目錄存在", bool(list((root / ".lumos").glob("lintbase-*"))), "")
    for i, s in enumerate(sigs):
        if i:
            _t.sleep(0.02)
        p.send_signal(s)
    try:
        _so, se = p.communicate(timeout=30)
    except _sp.TimeoutExpired:
        p.kill()
        _so, se = p.communicate()
    _t.sleep(0.3)
    check(f"S8 {names}:rc130", p.returncode == 130, f"rc={p.returncode} {se[-400:]}")
    check(f"S8 {names}:那條命令的程序群組已不在", pg is not None and not _evp_pg_alive(pg), str(pg))
    check(f"S8 {names}:沒寫證據包", not (root / _EVP_OUT).exists(), "")
    return se


_SPAWN_WINDOW_CHILD = r"""
import importlib.machinery, importlib.util, os, signal, subprocess, sys, time
ld = importlib.machinery.SourceFileLoader("lumos_sw", sys.argv[1])
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("lumos_sw", ld)); ld.exec_module(m)
sig = getattr(signal, sys.argv[2])
def raise_ki(*a): raise KeyboardInterrupt
for s in (signal.SIGINT, signal.SIGHUP, signal.SIGTERM): signal.signal(s, raise_ki)
pids = []
orig = subprocess.Popen._execute_child
def patched(self, *a, **k):
    orig(self, *a, **k); pids.append(self.pid); os.kill(os.getpid(), sig)
subprocess.Popen._execute_child = patched
m._lint_wt_begin(handler=False)
how = "none"
try:
    m._lint_spawn("sleep 30", os.getcwd())
except KeyboardInterrupt:
    how = "ki"
finally:
    m._lint_wt_end(handler=False)
subprocess.Popen._execute_child = orig
time.sleep(0.3)
st = subprocess.run(["ps", "-o", "stat=", "-p", str(pids[0])], capture_output=True, text=True).stdout.strip() if pids else ""
alive = bool(st) and not st.startswith("Z")
if alive:
    os.killpg(pids[0], signal.SIGKILL)
print("RESULT", how, len(pids), "alive" if alive else "gone")
"""


def t_evidence_pack_spawn_window_signals():
    """[S8] 檢查工具程序剛開出來、還沒登記的那一瞬間收到 SIGINT、SIGHUP 或 SIGTERM(處理器都丟 KeyboardInterrupt,同證據包):
    收尾之後那支程序不能還活著。開程序前要先擋住這些訊號、登記完才放開(代碼審 code-證據包產生與派工注入 r4 資源 R1:原本只擋 SIGTERM,
    SIGINT、SIGHUP 落在空窗時程序沒登記、沒人收)。用子程序跑:把開程序那一步換成「開完立刻對自己送訊號」,確定落在空窗。
    應抓到的錯:遮罩只擋 SIGTERM(SIGINT、SIGHUP 會留下程序)。"""
    import signal as _sig
    if not hasattr(_sig, "pthread_sigmask"):
        raise _SrcOnly("這個平台沒有 pthread_sigmask(Windows),開程序前擋訊號不適用,非失敗")
    for name in ("SIGINT", "SIGHUP", "SIGTERM"):
        r = subprocess.run([sys.executable, "-c", _SPAWN_WINDOW_CHILD, str(Path(GRAPHCTL).resolve()), name],
                           capture_output=True, text=True, timeout=120, cwd=tempfile.mkdtemp(prefix="gctl-evp-sw-"))
        res = next((ln.split() for ln in r.stdout.splitlines() if ln.startswith("RESULT")), [])
        check(f"★前置★ S8 空窗 {name}:真的開了程序、訊號送到(丟出 KeyboardInterrupt)", len(res) == 4 and res[1] == "ki" and res[2] == "1",
              r.stdout[-300:] + r.stderr[-300:])
        check(f"S8 空窗 {name}:收尾後那支檢查工具程序不在了", len(res) == 4 and res[3] == "gone", r.stdout[-300:] + r.stderr[-300:])


def t_evidence_pack_sigterm_reaps():
    """[S8] evidence-pack 跑宣告命令期間收到第一個 SIGTERM、SIGINT(Ctrl-C)或 SIGHUP:那條命令的程序群組收掉、.lumos/lintbase-* 刪掉、
    不寫證據包、rc130;連送兩個 SIGTERM:收掉程序群組後強制結束(rc130)。預期值:預期值表 S8(睡 60 秒的命令)。
    三種單一訊號與兩次訊號共用一個測試倉(代碼審 code-證據包產生與派工注入 r1 f7、f11);兩次那輪會留 lintbase(設計如此),排最後。"""
    import signal as _sig
    pgs = []
    helper = Path(tempfile.mkdtemp(prefix="gctl-evp-s8-"))
    pidf = helper / "pg.txt"
    root, base = _evp_repo([_evp_marker_linter(helper, sleep=60, pid_file=pidf)])
    head = _evp_change(root, {_EVP_SRC: "def pay(x):\n    BAD = 1\n    return x\n"})
    try:
        for s in (_sig.SIGTERM, _sig.SIGINT, _sig.SIGHUP):
            _evp_sigterm_once(root, base, head, [s], pgs, pidf)
            check(f"S8 {_sig.Signals(s).name}:lintbase 暫存目錄已刪", not list((root / ".lumos").glob("lintbase-*")),
                  str(list((root / ".lumos").glob("*"))))
        se = _evp_sigterm_once(root, base, head, [_sig.SIGTERM, _sig.SIGTERM], pgs, pidf)
        check("S8 SIGTERM+SIGTERM:走強制結束那條(印強制結束)", "強制結束" in se, se[-400:])
        check("S8 SIGTERM+SIGTERM:強制結束那行講明兩樣殘骸(lintbase、系統暫存區的 lumos-lint-*.sarif),秘密掃描暫存已收掉",
              ".lumos/lintbase-*" in se and "系統暫存區的 lumos-lint-*.sarif" in se and "lumos-secret-scan-* 暫存資料夾已收掉" in se, se[-400:])
    finally:
        for g in pgs:
            try:
                _os_mod.killpg(g, _sig.SIGKILL)
            except OSError:
                pass


def t_evidence_pack_pitfalls_no_lint():
    """[S9] 收風險分級提示只跑 pitfalls 的正規式層(--no-lint):專案宣告的 lint 命令被執行的次數跟只跑新增告警閘時相同;
    claims[] 每筆帶自己的檔與行。預期值:預期值表 S9。"""
    helper = Path(tempfile.mkdtemp(prefix="gctl-evp-s9-"))
    cnt = helper / "count.txt"
    root, base = _evp_repo([_evp_marker_linter(helper, count_file=cnt)])
    head = _evp_change(root, {_EVP_SRC: "def pay(x):\n    return x\n\n\ndef load():\n    fh = open('x')\n    return fh\n"})
    rng = f"{base}..{head}"
    r0 = subprocess.run([sys.executable, GRAPHCTL, "lint-new", "--diff", rng, "--repo", str(root)], capture_output=True, text=True, cwd=str(root))
    n_gate = len(cnt.read_text().splitlines()) if cnt.is_file() else 0
    cnt.unlink(missing_ok=True)
    r, _d = _evp_pack(root, rng)
    n_pack = len(cnt.read_text().splitlines()) if cnt.is_file() else 0
    check("★前置★ S9 只跑新增告警閘時宣告的命令有跑到", n_gate >= 1, f"{n_gate} {r0.stderr[-300:]}")
    check("S9 證據包產生過程跑宣告命令的次數跟只跑新增告警閘時相同", n_pack == n_gate, f"pack={n_pack} gate={n_gate} {r.stderr[-300:]}")
    doc = _evp_doc(root) if (root / _EVP_OUT).is_file() else {"items": []}
    pit = [x for x in doc["items"] if x.get("source") == "pitfalls"]
    check("S9 pitfalls 那筆帶自己的檔與行", any(x.get("file") == _EVP_SRC and x.get("line") == 6 for x in pit), str(pit))
    # 棧別題只收「適用」的:形狀照 pitfalls --json 的 stack_questions_meta 列(id/question/applicable/triggered_by)
    import json as _j
    m = _load_lumos()
    fake = {"claims": [], "stack_questions_applicable": {"kt": ["題 A?"]},
            "stack_questions_meta": {"kt": [{"id": "kt-a", "question": "題 A?", "applicable": True, "triggered_by": ["x.kt"]},
                                            {"id": "kt-b", "question": "題 B?", "applicable": False, "triggered_by": []}]}}
    real_p = m.cmd_pitfalls
    m.cmd_pitfalls = lambda **k: print(_j.dumps(fake, ensure_ascii=False)) or 0
    try:
        _rows, items = m._evidence_pitfalls_source(root, rng)
    finally:
        m.cmd_pitfalls = real_p
    check("S9 棧別題只收適用的那題(kt-a),不適用的 kt-b 不收",
          [x.get("rule") for x in items if x.get("source") == "pitfalls-stack"] == ["kt-a"], str(items))
    # pitfalls 失敗(f6):非零、JSON 壞、JSON 不是物件、丟例外 → 兩列都記沒檢查、不收條目(不寫成乾淨)
    for label, fake, why in (("回非零", lambda **k: print("{}") or 1, "pitfalls 沒跑出結果(rc 1)"),
                             ("JSON 壞", lambda **k: print("{壞") or 0, "pitfalls 出錯(JSONDecodeError)"),
                             ("JSON 不是物件", lambda **k: print("[]") or 0, "pitfalls 沒跑出結果(rc 0)"),
                             ("丟例外", lambda **k: (_ for _ in ()).throw(RuntimeError("x")), "pitfalls 出錯(RuntimeError)")):
        m.cmd_pitfalls = fake
        try:
            rows_, items_ = m._evidence_pitfalls_source(root, rng)
        finally:
            m.cmd_pitfalls = real_p
        check(f"S9 pitfalls {label} → 兩列都記沒檢查附原因、沒有條目",
              [(r_["source"], r_["state"], r_["detail"]) for r_ in rows_] == [("pitfalls", "not_checked", why), ("pitfalls-stack", "not_checked", why)]
              and items_ == [], f"{rows_} {items_}")


def _evp_hook_fire(hm, prompt, fake_run):
    import io as _io
    import json as _j
    from unittest.mock import patch
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Agent", "cwd": "/tmp", "tool_input": {"prompt": prompt}}
    out = _io.StringIO()
    with patch.object(hm.subprocess, "run", fake_run), patch.object(hm, "_find_lumos_script", lambda: "/x/lumos"), \
         patch.object(hm.sys, "stdin", _io.StringIO(_j.dumps(payload))), patch.object(hm.sys, "stdout", out), \
         patch.object(hm, "_mark_event", lambda *a, **k: None):
        rc = hm.main()
    return rc, out.getvalue()


def _evp_fake_lumos(seen, reply):
    def fake_run(argv, timeout=None, **k):
        seen.append(list(argv))

        class R:
            pass
        r = R()
        r.returncode, r.stdout, r.stderr = reply(argv)
        return r
    return fake_run


def t_lens_hook_passes_evidence_flag():
    """[S10] 派工詞有 LUMOS-EVIDENCE: 行 → 掛鉤轉成單一參數 --evidence=<值> 傳給 lumos dispatch-lens;路徑含空白完整傳遞;
    值含 NUL 時不傳、派工照常。預期值:預期值表 S10。"""
    import json as _j
    hm = _load_hook_mod("dlens_evp_s10", "dispatch-lens-hook.py")
    sha = "ab" * 32
    val = f"governance/review-reports/a b/r1-evidence.json#{sha}"
    seen = []

    def ok(argv):
        return 0, _j.dumps({"text": "GRAPH-SEAT", "shown": 1, "pinned": 1}), ""
    rc, out = _evp_hook_fire(hm, f"審查。\nLUMOS-IMPACT: main..HEAD\nLUMOS-EVIDENCE: {val}\n", _evp_fake_lumos(seen, ok))
    ev = [a for a in (seen[0] if seen else []) if a.startswith("--evidence")]
    check("S10 argv 有一個 --evidence=<值> 元素(路徑含空白完整傳遞)", ev == [f"--evidence={val}"], str(seen)[:400])
    check("S10 派工照常(圖譜段附上)", rc == 0 and "GRAPH-SEAT" in out, out[:300])
    seen2 = []
    rc, out = _evp_hook_fire(hm, f"審查。\nLUMOS-IMPACT: main..HEAD\nLUMOS-EVIDENCE: governance/review-reports/a\0b/r1.json#{sha}\n",
                             _evp_fake_lumos(seen2, ok))
    check("S10 值含 NUL → 沒有 --evidence 元素", seen2 and not any(a.startswith("--evidence") for a in seen2[0]), str(seen2)[:300])
    check("S10 值含 NUL → 派工照常", rc == 0 and "GRAPH-SEAT" in out, out[:300])
    seen3 = []
    rc, out = _evp_hook_fire(hm, f"審查。\nLUMOS-IMPACT: main..HEAD\nLUMOS-EVIDENCE: governance/review-reports/x/r1.json#{sha}\ud800\n",
                             _evp_fake_lumos(seen3, ok))
    check("S10 值含不能編碼的字元 → 不傳、派工照常", seen3 and not any(a.startswith("--evidence") for a in seen3[0]) and "GRAPH-SEAT" in out,
          str(seen3)[:300])
    seen4 = []
    _evp_hook_fire(hm, "審查。\nLUMOS-IMPACT: main..HEAD\n", _evp_fake_lumos(seen4, ok))
    check("S10 沒有 LUMOS-EVIDENCE 行 → 不傳", seen4 and not any(a.startswith("--evidence") for a in seen4[0]), str(seen4)[:300])


def t_lens_hook_evidence_flag_fallback():
    """[S11] lumos 不認 --evidence(舊版:rc2 空輸出)→ 掛鉤拿掉 --evidence= 那個參數重叫一次,派工詞有圖譜段。預期值:預期值表 S11。"""
    import json as _j
    hm = _load_hook_mod("dlens_evp_s11", "dispatch-lens-hook.py")
    seen = []

    def old(argv):
        if any(a.startswith("--evidence=") for a in argv):
            return 2, "", "lumos: error: unrecognized arguments"
        return 0, _j.dumps({"text": "GRAPH-SEAT-OLD", "shown": 1, "pinned": 1}), ""
    rc, out = _evp_hook_fire(hm, f"審查。\nLUMOS-IMPACT: main..HEAD\nLUMOS-EVIDENCE: governance/review-reports/x/r1.json#{'c' * 64}\n",
                             _evp_fake_lumos(seen, old))
    check("S11 重叫一次、重叫的 argv 沒有 --evidence= 開頭的元素",
          len(seen) == 2 and any(a.startswith("--evidence=") for a in seen[0]) and not any(a.startswith("--evidence=") for a in seen[1]),
          str(seen)[:400])
    check("S11 派工詞有圖譜段", rc == 0 and "GRAPH-SEAT-OLD" in out, out[:300])


def t_lens_evidence_pack_first():
    """[S12] 帶 --evidence 而檔、sha256、格式版本與範圍兩端都對得上:dispatch-lens 輸出裡證據包段在圖譜段之前,JSON 有 evidence_text。
    預期值:預期值表 S12。"""
    helper = Path(tempfile.mkdtemp(prefix="gctl-evp-s12-"))
    root, base = _evp_repo([_evp_marker_linter(helper)])
    head = _evp_change(root, {_EVP_SRC: "def pay(x):\n    BAD = 1\n    return x\n"})
    rng = f"{base}..{head}"
    r, d = _evp_pack(root, rng, _EVP_OUT, "--json")
    val = d.get("line", "").partition("LUMOS-EVIDENCE: ")[2]
    check("★前置★ S12 證據包寫成", r.returncode == 0 and val, r.stderr[-300:])
    r, d = _evp_lens(root, rng, "--json", f"--evidence={val}")
    text = d.get("text") or ""
    check("★前置★ S12 圖譜段有內容", "EVP-PAY-CONTRACT" in text, f"rc={r.returncode} {text[:300]} {r.stderr[-300:]}")
    check("S12 JSON 有 evidence_text、沒有 evidence_fail", bool(d.get("evidence_text")) and "evidence_fail" not in d, str(d)[:400])
    check("S12 證據包段排在圖譜段之前", text.startswith(d.get("evidence_text") or "\0") and text.find("[證據包]") < text.find("EVP-PAY-CONTRACT"),
          text[:500])
    check("S12 證據包段列出那一筆的編號", any(x["id"] in (d.get("evidence_text") or "") for x in _evp_doc(root)["items"]), d.get("evidence_text", "")[:500])
    rh, _ = _evp_lens(root, rng, f"--evidence={val}")
    check("S12 人讀輸出也是證據包段在前", 0 <= rh.stdout.find("[證據包]") < rh.stdout.find("EVP-PAY-CONTRACT"), rh.stdout[:500])


def t_lens_hook_evidence_on_graph_fail():
    """[S13] lumos 自己圖譜段逾時(rc5、有 JSON)或 rc 不是 0 而仍印 JSON → 派工掛鉤照樣把 evidence_text 附進派工詞;
    lumos 端:圖譜段失敗(沒有圖譜 rc3)時 JSON 仍帶 evidence_text。預期值:預期值表 S13。"""
    import json as _j
    hm = _load_hook_mod("dlens_evp_s13", "dispatch-lens-hook.py")
    prompt = f"審查。\nLUMOS-IMPACT: main..HEAD\nLUMOS-EVIDENCE: governance/review-reports/x/r1.json#{'d' * 64}\n"
    seen = []
    rc, out = _evp_hook_fire(hm, prompt, _evp_fake_lumos(seen, lambda a: (5, _j.dumps({"evidence_text": "EVID-SEG-TIMEOUT"}), "")))
    check("S13 圖譜段逾時(rc5、有 JSON)→ 派工詞仍有證據包段", rc == 0 and "EVID-SEG-TIMEOUT" in out, out[:400])
    rc, out = _evp_hook_fire(hm, prompt, _evp_fake_lumos([], lambda a: (4, _j.dumps({"lens_fail": "base_not_mainline",
                                                                                        "evidence_text": "EVID-SEG-FAIL"}), "")))
    check("S13 圖譜段 rc4 有 JSON → 派工詞仍有證據包段", rc == 0 and "EVID-SEG-FAIL" in out, out[:400])
    rc, out = _evp_hook_fire(hm, prompt, _evp_fake_lumos([], lambda a: (3, _j.dumps({"evidence_text": "EVID-SEG-RC3", "role_text": "ROLE-X"}), "")))
    check("S13 證據包段排在角色段之前", "EVID-SEG-RC3" in out and out.find("EVID-SEG-RC3") < out.find("ROLE-X"), out[:400])
    root, base = _evp_repo(graph=False)
    head = _evp_change(root, {_EVP_SRC: "def pay(x):\n    return x + 1\n"})
    rng = f"{base}..{head}"
    r, d = _evp_pack(root, rng, _EVP_OUT, "--json")
    val = d.get("line", "").partition("LUMOS-EVIDENCE: ")[2]
    check("★前置★ S13 沒有圖譜的 repo 也寫得出證據包", r.returncode == 0 and val, r.stderr[-300:])
    r, d = _evp_lens(root, rng, "--json", f"--evidence={val}")
    check("S13 lumos 圖譜段 rc 不是 0 時 JSON 仍帶 evidence_text", r.returncode != 0 and "[證據包]" in (d.get("evidence_text") or ""),
          f"rc={r.returncode} {r.stdout[-300:]}")


def t_lens_evidence_pack_missing_note():
    """[S14] --evidence 指的檔不在、在 governance/review-reports/ 以外(含路徑帶 `..`、`.git` 段)、是符號連結、超過上限(1048577 位元組;
    剛好 1048576 位元組照讀)、sha256 對不上、不是合法 JSON(含合法 JSON 但不是物件 `[]`)、格式版本不對、檔頭範圍跟派工不同
    (head 不同、或證據包起點就是終點)、組字丟例外 → 各附「證據包沒附上」與原因,evidence_fail 是對應代碼;不跑任何掃描、rc 不變;
    代碼表與原因句表鍵集合相等。預期值:預期值表 S14。
    省時(代碼審 code-證據包產生與派工注入 r1 f7):圖譜段跟證據包無關,同一組參數只真算一次、之後重播同一份輸出與 rc
    (派工鏡頭組字與附加段那條路照樣每次走);大檔用上限加一位元組,不寫 2 MB。"""
    import contextlib as _cl
    import hashlib as _hl
    import io as _io
    import json as _j
    m = _lng_module()
    check("S14 代碼表與原因句表鍵集合相等", set(m._LENS_EVIDENCE_FAIL_CODES) == set(m._LENS_EVIDENCE_FAIL_REASONS)
          and len(m._LENS_EVIDENCE_FAIL_CODES) == 10, str(sorted(m._LENS_EVIDENCE_FAIL_CODES)))   # 第 10 個是記帳依據判讀加的 bad_shape
    check("S14 證據包失敗代碼沒有併進派工鏡頭失敗代碼", not (set(m._LENS_EVIDENCE_FAIL_CODES) & set(m._LENS_FAIL_CODES)), "")
    root, base = _evp_repo()
    h1 = _evp_change(root, {_EVP_SRC: "def pay(x):\n    return x + 1\n"})
    h2 = _evp_change(root, {_EVP_SRC: "def pay(x):\n    return x + 2\n"})
    rng = f"{base}..{h2}"
    good = m._evidence_pack_build(base, h2, [{"source": "pitfalls", "state": "checked", "detail": ""}],
                                  [{"source": "pitfalls", "rule": "資源", "file": _EVP_SRC, "line": 2}])
    # 標記行的 sha256 寫成大寫照樣對得上(程式收 [0-9a-fA-F] 並轉小寫比;代碼審 r3 邊界 F5)
    upv = _evp_write_pack(root, good, "governance/review-reports/s14/up.json")
    up_path, _s, up_sha = upv.rpartition("#")
    up_code, up_doc, _nw = m._lens_evidence_read(root, f"{up_path}#{up_sha.upper()}", rng)
    check("S14 sha256 寫成大寫 → 照讀、不是 sha_mismatch", up_code is None and isinstance(up_doc, dict), str(up_code))
    deepv = _evp_write_pack(root, b"[" * 450000 + b"]" * 450000, "governance/review-reports/s14/deep.json")
    try:
        deep = m._lens_evidence_read(root, deepv, rng)
    except RecursionError:
        deep = "RecursionError"
    # 讀取前半跟記帳端共用 _lens_evidence_doc(記帳依據判讀 r1 架構席):記帳端把遞迴爆掉記 bad_json,派工端照舊往外丟、由外層記 internal
    check("S14 巢狀 45 萬層的 JSON:派工端照舊丟 RecursionError(外層記 internal,共用讀取後行為不變)", deep == "RecursionError", repr(deep)[:200])
    scans = []

    def lens(val):
        buf, err = _io.StringIO(), _io.StringIO()
        with _cl.redirect_stdout(buf), _cl.redirect_stderr(err):
            rc = m.cmd_dispatch_lens(rng, repo=str(root), as_json=True, no_cache=True, evidence=val)
        return rc, _evp_last_json(buf.getvalue())
    real_v, real_p, real_g = m._lint_new_verdict, m.cmd_pitfalls, m._dispatch_lens_graph
    memo = {}

    def graph_once(diff_range, repo=None, as_json=False, *a, **k):
        key = (diff_range, str(repo), as_json)
        if key not in memo:
            gb = _io.StringIO()
            with _cl.redirect_stdout(gb):
                memo[key] = (real_g(diff_range, repo, as_json, *a, **k), None)
            memo[key] = (memo[key][0], gb.getvalue())
        sys.stdout.write(memo[key][1])
        return memo[key][0]
    m._lint_new_verdict = lambda *a, **k: scans.append("lint") or real_v(*a, **k)
    m.cmd_pitfalls = lambda *a, **k: scans.append("pitfalls") or real_p(*a, **k)
    m._dispatch_lens_graph = graph_once
    try:
        rc0, d0 = lens(None)
        check("★前置★ S14 沒帶證據包時圖譜段有內容", "EVP-PAY-CONTRACT" in (d0.get("text") or ""), str(d0)[:300])
        cases = []
        v = _evp_write_pack(root, good, "governance/review-reports/s14/gone.json")
        (root / "governance/review-reports/s14/gone.json").unlink()
        cases.append(("檔被刪", v, "missing"))
        tmpf = Path(tempfile.mkdtemp(prefix="gctl-evp-s14-")) / "x.json"
        tmpf.write_bytes(good)
        gsha = _hl.sha256(good).hexdigest()
        cases.append(("/tmp 下的檔", f"{tmpf}#{gsha}", "outside"))
        # repo 裡、內容與 sha 都對、路徑也有三段(長度那關擋不到),但不在 governance/review-reports/ 底下:只靠「要在卷證目錄」那一關擋
        cases.append(("repo 的 docs/ 下", _evp_write_pack(root, good, "docs/s14/out.json"), "outside"))
        cases.append(("governance/ 下但不在 review-reports", _evp_write_pack(root, good, "governance/s14/out.json"), "outside"))
        cases.append(("正好是卷證目錄本身", f"governance/review-reports#{gsha}", "outside"))
        # 檔真的在、sha 也對,只有路徑段帶 `..`、`.git`:只靠路徑段檢查擋(放行的話逐段 lstat 照樣走得過去、讀得到)
        _evp_write_pack(root, good, "governance/review-reports/s14/dd.json")
        cases.append(("路徑帶 ..", f"governance/review-reports/s14/../s14/dd.json#{gsha}", "outside"))
        cases.append(("路徑帶 .git 段", _evp_write_pack(root, good, "governance/review-reports/.git/g.json"), "outside"))
        cases.append(("路徑帶 .GIT 段(大小寫不拘)", _evp_write_pack(root, good, "governance/review-reports/s14/.GIT/g.json"), "outside"))
        v = _evp_write_pack(root, good, "governance/review-reports/s14/real.json")
        _os_mod.symlink(str(root / "governance/review-reports/s14/real.json"), root / "governance/review-reports/s14/link.json")
        cases.append(("符號連結", "governance/review-reports/s14/link.json#" + v.rpartition("#")[2], "symlink"))
        cases.append(("1048577 位元組", _evp_write_pack(root, good + b" " * (1048577 - len(good)), "governance/review-reports/s14/big.json"),
                      "too_large"))
        v = _evp_write_pack(root, good, "governance/review-reports/s14/sha.json")
        sha = v.rpartition("#")[2]
        cases.append(("sha 改一碼", v[:-1] + ("0" if sha[-1] != "0" else "1"), "sha_mismatch"))
        cases.append(("內容 {壞", _evp_write_pack(root, "{壞".encode("utf-8"), "governance/review-reports/s14/bad.json"), "bad_json"))
        cases.append(("內容 [](合法 JSON 但不是物件)", _evp_write_pack(root, b"[]", "governance/review-reports/s14/arr.json"), "bad_json"))
        v0 = _j.loads(good.decode("utf-8"))
        v0["format"] = "v0"
        cases.append(("版本 v0", _evp_write_pack(root, _j.dumps(v0).encode("utf-8"), "governance/review-reports/s14/v0.json"), "bad_version"))
        r1 = m._evidence_pack_build(base, h1, [{"source": "pitfalls", "state": "checked", "detail": ""}], [])
        cases.append(("r1 證據包配 r2 範圍(head 不同)", _evp_write_pack(root, r1, "governance/review-reports/s14/r1.json"), "range_mismatch"))
        # 只有 base 不同、head 相同而且是派工範圍裡的一段:改成照附(證據包起點不必在主線 S7,案例在 t_lens_evidence_pack_accepts_narrower);
        # 這裡留「起點就是終點」這種不算一段的:照舊記 range_mismatch
        rb = m._evidence_pack_build(h2, h2, [{"source": "pitfalls", "state": "checked", "detail": ""}], [])
        cases.append(("head 相同、證據包起點就是終點(不是派工範圍裡的一段)", _evp_write_pack(root, rb, "governance/review-reports/s14/rb.json"),
                      "range_mismatch"))
        # 檔頭起點寫成分支名(那條分支指向派工範圍中間的提交):git 解得開、祖先關係也成立,只靠「兩端要是完整提交編號」的形狀檢查擋
        # (代碼審 code-證據包起點不必在主線 r1 正確性席:拿掉形狀檢查,原本的案例都因 git 失敗照綠)
        subprocess.run(["git", "-C", str(root), "branch", "evp-s14-mid", h1], check=True, capture_output=True)
        rn = m._evidence_pack_build("evp-s14-mid", h2, [{"source": "pitfalls", "state": "checked", "detail": ""}], [])
        cases.append(("檔頭起點是分支名(指向範圍中間的提交)", _evp_write_pack(root, rn, "governance/review-reports/s14/rn.json"),
                      "range_mismatch"))
        for label, val, code in cases:
            scans.clear()
            rc, d = lens(val)
            et = d.get("evidence_text") or ""
            check(f"S14 {label} → evidence_fail {code}、附「證據包沒附上」與原因句", d.get("evidence_fail") == code and "證據包沒附上" in et
                  and m._LENS_EVIDENCE_FAIL_REASONS.get(code, "\0") in et, f"{d.get('evidence_fail')} {et[:200]}")
            check(f"S14 {label} → 沒跑掃描、rc 不變、圖譜段照附", not scans and rc == rc0 and (d0.get("text") or "\0") in (d.get("text") or ""),
                  f"scans={scans} rc={rc}/{rc0}")
        # 剛好 1048576 位元組(產生端允許寫出的最大檔):讀得到、照常附證據包段
        full = good + b" " * (1048576 - len(good))
        check("★前置★ S14 剛好 1048576 位元組", len(full) == 1048576, str(len(full)))
        rc, d = lens(_evp_write_pack(root, full, "governance/review-reports/s14/full.json"))
        et = d.get("evidence_text") or ""
        check("S14 剛好 1048576 位元組 → 讀得到、附證據包段(不是 too_large)", "evidence_fail" not in d and "[證據包]" in et
              and "證據包沒附上" not in et and rc == rc0, f"{d.get('evidence_fail')} {et[:200]}")
        real_t = m._lens_evidence_text
        m._lens_evidence_text = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
        try:
            rc, d = lens(_evp_write_pack(root, good, "governance/review-reports/s14/ok.json"))
        finally:
            m._lens_evidence_text = real_t
        check("S14 組字函式丟例外 → evidence_fail internal、派工照常", d.get("evidence_fail") == "internal" and rc == rc0
              and "證據包沒附上" in (d.get("evidence_text") or ""), str(d)[:300])
    finally:
        m._lint_new_verdict, m.cmd_pitfalls, m._dispatch_lens_graph = real_v, real_p, real_g
