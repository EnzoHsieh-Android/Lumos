# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_lens_fallback_batch:派審附筆記一篇都沒附到時的備援,讀舊版檔案不逐支開 git([[Systems/派工鏡頭]])。由 scripts/test_lumos.py 載入,不單獨執行。
# 輸出的預期值是手寫的字面值,先在改之前的程式(主線 7c5ee1fa6)跑過確認是現況;不從新程式算預期。
# ruff: noqa: F821
import contextlib
import os
import shutil


def _lf_repo(filler=3):
    """→ (專案根, 舊版提交, commit(改動函式) → 新版提交)。filler:墊底的程式檔與測試檔各幾支。"""
    d = Path(tempfile.mkdtemp(prefix="gctl-lensfb-")).resolve() / "repo"
    files = {
        "src/util.py": b"def helper(x):\n    return x + 1\n",
        "src/\u6709 \u7a7a\u767d.py": b"import util\n\ny = util.helper(1)\n",       # 檔名有中文與空白
        "src/crlf.py": b"a = 1\r\nb = helper(2)\r\n",
        "src/cr.py": b"a = 1\rb = 2\rc = helper(3)\r",                                 # 只有 CR 換行:第 3 行
        "src/bad.py": b"# \xff\xfe\nz = helper(4)\nw = help\xffer(5)\n",              # 不是 UTF-8;第 3 行的壞位元組要換成替代字,丟掉的話會黏成 helper
        "src/gone.py": b"def gone():\n    return 0\n",
        "src/usegone.py": b"import gone\ngone.gone()\n",
        "src/old_name.py": b"def moved():\n    return 7\n",
        "src/usemoved.py": b"moved()\n",
        "guide.txt": b"v1\n",
        "boot": b"#!/usr/bin/env python3\ndef gone():\n    return 1\n",                    # 沒有副檔名的 Python 檔
        "plain": b"just text\n",
        "tests/test_util.py": b"def test_util_ok():\n    # src/util.py\n    assert True\n",
        "src/exec.py": b"#!/usr/bin/env python3\nhelper(6)\n",                          # 這支與下一支有執行權限
        "tests/test_exec.py": b"def test_exec_ok():\n    # src/util.py\n    assert True\n",
        "tests/test_guide.py": b"def test_guide_ok():\n    open('guide.txt')\n",
        ".lumos/config.json": b'{"test_profile": "python"}',
    }
    for i in range(filler):
        files[f"src/f{i}.py"] = b"q = 1\n"
        files[f"tests/test_f{i}.py"] = b"".join(b"def test_f%d_%d():\n    assert True\n" % (i, k) for k in range(4))
    for rel, body in files.items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_bytes(body)
        if "exec" in rel:
            (d / rel).chmod(0o755)

    def g(*a):
        return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True, check=True).stdout.strip()
    g("init", "-q", "-b", "main"); g("config", "user.email", "t@example.invalid"); g("config", "user.name", "t")
    g("add", "-A"); g("commit", "-qm", "base")
    base = g("rev-parse", "HEAD")

    def commit(change):
        g("checkout", "-q", "--detach", base)
        change(d)
        g("add", "-A"); g("commit", "-q", "--allow-empty", "-m", "head")
        return g("rev-parse", "HEAD")
    return d, base, commit


def _lf_run(m, d, base, head, changed, budget=60.0):
    """跑備援 → (輸出的行, 狀態, 開了哪些 git, 用整批讀取讀了哪些路徑)。"""
    modes = {}
    for ln in subprocess.run(["git", "-C", str(d), "-c", "core.quotePath=false", "ls-tree", "-r", base], capture_output=True, text=True, check=True).stdout.splitlines():
        meta, path = ln.split("\t", 1)
        modes[path] = meta.split()[0]
    n, read, run0, cat0 = [], [], subprocess.run, m._nodehome_cat_blobs

    def run_(cmd, *a, **k):
        if cmd and cmd[0] == "git":
            n.append(list(cmd))
        return run0(cmd, *a, **k)

    def cat(root, specs, *a, **k):
        read.extend(s.split(":", 1)[1] for s in specs)
        return cat0(root, specs, *a, **k)
    subprocess.run, m._nodehome_cat_blobs = run_, cat
    try:
        lines, status, _meta = m._lens_fallback(d, base, head, changed, set(modes), modes, time.monotonic() + budget)
    finally:
        subprocess.run, m._nodehome_cat_blobs = run0, cat0
    return lines, status, n, read


_LF_HEAD = "受影響測試(base 樹測試檔內出現改動檔路徑的方法):"
_LF_CO = ["共改夥伴(歷史上跟改動檔一起改的,挖到 base 為止):", "  (0)"]
_LF_CALL = "呼叫者(base 版識別字在 base 樹 code 檔的引用):"


def _lf_mixed(d):
    (d / "src/util.py").write_bytes(b"def helper(x):\n    return x + 2\n")
    (d / "guide.txt").write_bytes(b"v2\n")
    (d / "src/gone.py").unlink()
    (d / "src/old_name.py").rename(d / "src/new_name.py")


_LF_MIXED = ["src/util.py", "guide.txt", "src/gone.py", "src/old_name.py", "src/new_name.py"]
_LF_MIXED_OUT = [
    _LF_HEAD,
    "  test_exec_ok  (tests/test_exec.py,1 次)",
    "  test_guide_ok  (tests/test_guide.py,1 次)",
    "  test_util_ok  (tests/test_util.py,1 次)",
    *_LF_CO,
    _LF_CALL,
    "  guide.txt:非 python 檔,呼叫者格跳過",
    "  src/gone.py:整檔刪除:候選 1 個",
    "  src/old_name.py:整檔刪除:候選 1 個",
    "  helper ← src/bad.py:2(base)",
    "  helper ← src/cr.py:3(base)",
    "  helper ← src/crlf.py:2(base)",
    "  helper ← src/exec.py:2(base)",
    "  helper ← src/\u6709 \u7a7a\u767d.py:3(base)",
    "  gone ← src/usegone.py:1(base)",
    "  gone ← src/usegone.py:2(base)",
    "  moved ← src/usemoved.py:1(base)",
    "新增檔 1 個:無歷史、無 base 識別字,三格不涵蓋——請直接讀",
]


def t_lens_fallback_git_count():
    """備援讀舊版檔案不逐支開 git:專案變大,開 git 的次數不跟著變多;沒有東西要找的那一格,一支檔都不讀。
    翻紅釘:改回逐支 git show → ① 次數隨檔數變多;不看有沒有東西要找就讀 → ② ③ 讀了檔。"""
    m = _load_lumos_inproc()
    counts = []
    for filler in (3, 40):
        d, base, commit = _lf_repo(filler)
        head = commit(_lf_mixed)
        lines, _st, n, read = _lf_run(m, d, base, head, _LF_MIXED)
        counts.append(len(n))
        check(f"①現場成立:墊 {filler} 支時兩格都真的查到東西", "  test_util_ok  (tests/test_util.py,1 次)" in lines and "  helper ← src/crlf.py:2(base)" in lines, str(lines))
        check(f"①墊 {filler} 支時測試檔與程式檔都經整批讀取", f"tests/test_f{filler - 1}.py" in read and f"src/f{filler - 1}.py" in read, str(read)[:300])
    check("①多了 74 支檔,開 git 的次數一樣", counts[0] == counts[1], str(counts))
    # ② 改到的檔舊版都沒有:兩格都沒有東西要找
    head = commit(lambda p: (p / "note.txt").write_bytes(b"new\n"))
    lines, st, n, read = _lf_run(m, d, base, head, ["note.txt"])
    check("②只新增檔:一支舊版都不讀,連大小都不問", read == [] and not [c for c in n if "cat-file" in c], f"{n} {read[:5]}")
    check("②輸出照舊", lines[1:-1] == [_LF_HEAD, "  (0)", *_LF_CO, _LF_CALL, "  (0)", "新增檔 1 個:無歷史、無 base 識別字,三格不涵蓋——請直接讀",
                                    "三格皆空(已查:受影響測試 0、共改 0、呼叫者 0)"] and st == "attached-empty", f"{st} {lines}")
    # ③ 改到舊版就有的非程式檔:測試那格照查(查得到),呼叫者那格沒有識別字要找、不讀
    head = commit(lambda p: (p / "guide.txt").write_bytes(b"v2\n"))
    lines, st, n, read = _lf_run(m, d, base, head, ["guide.txt"])
    check("③改到的是文字檔、測試有提到:照樣附得出來(不可以因為沒改程式就整段跳過)", "  test_guide_ok  (tests/test_guide.py,1 次)" in lines and st == "attached", f"{st} {lines}")
    check("③沒有識別字要找:只讀測試檔,不讀其他程式檔", bool(read) and all(p.startswith("tests/") for p in read), str(read)[:300])
    # ④ 什麼檔都沒有
    lines, st, n, read = _lf_run(m, d, base, base, [])
    check("④空範圍:不讀檔,輸出照舊", read == [] and st == "attached-empty" and lines[1:-1] == [_LF_HEAD, "  (0)", *_LF_CO, _LF_CALL, "  (0)",
          "三格皆空(已查:受影響測試 0、共改 0、呼叫者 0)"], f"{st} {read[:3]} {lines}")
    shutil.rmtree(d.parent, ignore_errors=True)
    print("  ✓ t_lens_fallback_git_count")


def t_lens_fallback_output_unchanged():
    """備援的輸出跟改之前逐字相同:程式加文字檔、刪檔、改名、檔名有中文與空白、三種換行、非 UTF-8。
    整批讀不成時退回逐支讀,結果不變、不當成空檔;某一支讀不到只少那一支,而且那一格講明有幾支沒查。
    一批有大小上限:很多大檔的專案不會整批同時進記憶體。"""
    m = _load_lumos_inproc()
    d, base, commit = _lf_repo()
    head = commit(_lf_mixed)
    lines, st, _n, _read = _lf_run(m, d, base, head, _LF_MIXED)
    check("①輸出等於手寫的預期", lines[1:-1] == _LF_MIXED_OUT and st == "attached", f"{st}\n" + "\n".join(lines))
    cat0, got = m._nodehome_cat_blobs, []

    def cat(root, specs, *a, **k):
        res = cat0(root, specs, *a, **k)
        got.append([len(b or b"") for b in res])
        return res
    with _sd_swap(m, _LENS_BASE_BATCH=60, _nodehome_cat_blobs=cat):
        lines = _lf_run(m, d, base, head, _LF_MIXED)[0]
    check("②依大小分批:接縫不漏不重", lines[1:-1] == _LF_MIXED_OUT, "\n".join(lines))
    check("②一批合計不超過上限;超過上限的那支自己一批,照樣讀", all(len(x) == 1 or sum(x) <= 60 for x in got) and [x for x in got if sum(x) > 60], str(got))
    check("②裝得下的併在同一批,不是一支一批", any(len(x) > 1 for x in got), str(got))
    for name in ("_nodehome_cat_blobs", "_nodehome_cat_sizes"):
        with _sd_swap(m, _LENS_BASE_BATCH=60, **{name: lambda *a, **k: None}):
            lines = _lf_run(m, d, base, head, _LF_MIXED)[0]
        check(f"③整批讀取失敗({name}):退回逐支讀,輸出不變", lines[1:-1] == _LF_MIXED_OUT, "\n".join(lines))
    def lose(*names):
        return _sd_swap(m, _nodehome_cat_blobs=lambda r, specs, *a, **k: [None if s.endswith(names) else b for s, b in zip(specs, cat0(r, specs, *a, **k))])
    with lose("/crlf.py", "/test_exec.py"):
        lines, st, _n, _read = _lf_run(m, d, base, head, _LF_MIXED)
    want = [x for x in _LF_MIXED_OUT if "crlf" not in x and "test_exec" not in x]
    want.insert(want.index(_LF_CO[0]), "  另有 1 支舊版讀不到,沒查")
    want.insert(-1, "  另有 2 支舊版讀不到,沒查")      # 測試檔本身也是程式檔,找呼叫者時同樣要讀
    check("④一支讀不到:只少那一支,那一格講明沒查", lines[1:-1] == want and st == "attached-partial", f"{st}\n" + "\n".join(lines))
    with lose("/test_util.py", "/test_exec.py", "/test_guide.py"):
        lines, st, _n, _read = _lf_run(m, d, base, base, ["guide.txt"])
    check("④什麼都沒查到、又有讀不到的:不可以講「三格皆空(已查)」", "  另有 3 支舊版讀不到,沒查" in lines and not any("三格皆空" in x for x in lines) and st == "attached-partial", f"{st} {lines}")
    with lose("/crlf.py"):
        lines, st, _n, _read = _lf_run(m, d, base, head, _LF_MIXED)
    check("④只有找呼叫者那格讀不到:狀態也是沒查完", lines.count("  另有 1 支舊版讀不到,沒查") == 1 and st == "attached-partial", f"{st} {lines}")
    show0 = m._lens_git

    def broken(name, res):      # 讀 name 的舊版時回 res:離開碼非 0=讀不到;None=逾時
        return _sd_swap(m, _lens_git=lambda r, *a, **k: res if a[:2] == ("show", f"{base}:{name}") else show0(r, *a, **k))
    bad = subprocess.CompletedProcess([], 128, "", "")
    with broken("src/util.py", bad):
        lines, st, _n, _read = _lf_run(m, d, base, head, _LF_MIXED)
    check("④改到的那支自己讀不到:呼叫者那格講明,狀態也是沒查完", "  src/util.py:舊版讀不到,跳過" in lines and not any("helper ←" in x for x in lines) and st == "attached-partial", f"{st}\n" + "\n".join(lines))
    with broken("src/util.py", None):
        lines, st, _n, _read = _lf_run(m, d, base, head, _LF_MIXED)
    check("④讀改到的那支時逾時:說沒查完是因為超時,不說成讀不到", "  呼叫者:另有未查(超時)" in lines and not any("讀不到" in x for x in lines) and st == "attached-partial", f"{st}\n" + "\n".join(lines))
    head2 = commit(lambda p: ((p / "boot").write_bytes(b"#!/usr/bin/env python3\ndef gone():\n    return 2\n"), (p / "plain").write_bytes(b"text 2\n")))
    lines, st, _n, _read = _lf_run(m, d, base, head2, ["boot", "plain"])
    check("④沒有副檔名:看開頭是不是 Python", "  gone ← src/usegone.py:1(base)" in lines and "  plain:非 python 檔,呼叫者格跳過" in lines and not any("boot:" in x for x in lines), "\n".join(lines))
    with broken("guide.txt", bad):
        lines, st, _n, _read = _lf_run(m, d, base, head, ["guide.txt"])
    check("④別的副檔名:看名字就知道不是 Python,不去讀", "  guide.txt:非 python 檔,呼叫者格跳過" in lines and not any("讀不到" in x for x in lines), f"{st}\n" + "\n".join(lines))
    with broken("boot", bad):
        lines, st, _n, _read = _lf_run(m, d, base, head2, ["boot", "plain"])
    check("④沒有副檔名、又讀不到:講明讀不到,不說成不是 Python 檔", "  boot:舊版讀不到,跳過" in lines and "  boot:非 python 檔,呼叫者格跳過" not in lines and st == "attached-partial", f"{st}\n" + "\n".join(lines))
    del got[:]
    with _sd_swap(m, _nodehome_cat_sizes=lambda *a, **k: None, _nodehome_cat_blobs=cat):
        _lf_run(m, d, base, head, _LF_MIXED)
    check("④之二 不知道大小:不整批讀(會繞過一批的上限)", got == [], str(got))
    # ⑤ 直接看讀檔那支:舊版沒有的檔給 None(當成空檔的話,從備援的輸出看不出來);合計剛好等於上限的兩支同一批
    del got[:]
    with _sd_swap(m, _LENS_BASE_BATCH=12, _nodehome_cat_blobs=cat):
        res = list(m._lens_base_texts(d, base, ["src/f0.py", "src/f1.py", "src/nope.py", "src/f2.py"], time.monotonic() + 60))
    f0, f1, f2 = ((f"src/f{i}.py", "q = 1\n") for i in range(3))
    check("⑤讀不到的那支給 None,不當成空檔", res == [f0, f1, ("src/nope.py", None), f2], str(res))
    with _sd_swap(m, _nodehome_cat_blobs=lambda *a, **k: None):
        res = list(m._lens_base_texts(d, base, ["src/f0.py", "src/nope.py", "src/f2.py"], time.monotonic() + 60))
    check("⑤逐支退回時也一樣:讀不到的那支給 None", res == [f0, ("src/nope.py", None), f2], str(res))
    with _sd_swap(m, _nodehome_cat_blobs=lambda *a, **k: None, _lens_git=lambda *a, **k: None):
        try:
            res = list(m._lens_base_texts(d, base, ["src/f0.py"], time.monotonic() + 60))
        except TimeoutError:
            res = "超時"
    check("⑤逐支讀最後一支時逾時:算超時,不算讀不到", res == "超時", str(res))
    check("⑤合計剛好等於上限:併在同一批", got == [[6, 6, 0], [6]], str(got))
    shutil.rmtree(d.parent, ignore_errors=True)
    print("  ✓ t_lens_fallback_output_unchanged")


def t_lens_fallback_budget():
    """時間用完照舊講「另有未查(超時)」,不把沒讀到的當成沒有;整批讀取的時限不超過剩下的時間。"""
    m = _load_lumos_inproc()
    d, base, commit = _lf_repo()
    head = commit(_lf_mixed)
    cat0, size0, mono0, now, limits, slimits = m._nodehome_cat_blobs, m._nodehome_cat_sizes, time.monotonic, [0.0], [], []

    def slow(root, specs, timeout=60, **k):
        limits.append(timeout)
        now[0] += timeout            # 這一批把給它的時間全用完,沒讀成
        return None

    def sizes(root, specs, timeout=60, **k):
        slimits.append(timeout)
        return size0(root, specs, timeout, **k)
    with _sd_swap(time, monotonic=lambda: mono0() + now[0]), _sd_swap(m, _nodehome_cat_blobs=slow, _nodehome_cat_sizes=sizes):
        lines, st, n, _r = _lf_run(m, d, base, head, _LF_MIXED, budget=15.0)
    check("①問大小與讀內容的時限都不超過剩下的時間,而且留 1 秒給後面收尾", bool(limits) and bool(slimits) and max(limits + slimits) <= 14.0, f"{limits} {slimits}")
    check("①逾時的那格講明,不印 (0)", "  受影響測試:另有未查(超時)" in lines and _LF_HEAD not in lines and st == "attached-partial", f"{st} {lines}")
    check("①沒時間了就不逐支重讀", not [c for c in n if "show" in c and c[-1].endswith(".py")], str(n))

    def slow2(root, specs, timeout=60, **k):
        got = cat0(root, specs, timeout=timeout, **k)
        if any(s.endswith("src/util.py") for s in specs):
            now[0] += 100.0          # 讀到程式檔那格才用完
        return got
    now[0] = 0.0
    with _sd_swap(time, monotonic=lambda: mono0() + now[0]), _sd_swap(m, _nodehome_cat_blobs=slow2):
        lines, st, _n, _r = _lf_run(m, d, base, head, _LF_MIXED, budget=15.0)
    check("②第三格用完:前兩格保留、第三格講明", "  test_util_ok  (tests/test_util.py,1 次)" in lines and lines[-3:-1] == ["  呼叫者:另有未查(超時)", _LF_MIXED_OUT[-1]]
          and st == "attached-partial", f"{st} {lines}")
    # ③ 整批讀不成、退回逐支讀,讀到一半才用完:剩下的檔沒讀,不可以印得像查完了
    lens0, one, over = m._lens_git, [], []

    def git1(root, *a, **k):
        r = lens0(root, *a, **k)
        if a[0] == "show" and a[-1].startswith(base + ":src/") and k.get("timeout"):
            one.append(a[-1])
            over.append(k["timeout"] - (60.0 - now[0]))   # 每一支的時限減掉剩下的秒數,不可以是正的
            now[0] += 6.0            # 逐支讀一支用掉 6 秒
        return r
    now[0] = 0.0
    with _sd_swap(time, monotonic=lambda: mono0() + now[0]), _sd_swap(m, _nodehome_cat_blobs=lambda *a, **k: None, _lens_git=git1):
        lines, st, _n, _r = _lf_run(m, d, base, head, _LF_MIXED, budget=60.0)
    n_src = sum(1 for p in (d / "src").rglob("*.py"))
    check("③現場成立:逐支讀了幾支才沒時間,沒有讀完", 2 <= len(one) < n_src, f"{one} {n_src}")
    check("③逐支讀的時限也不超過剩下的時間", bool(over) and max(over) <= 0, str(over))
    check("③那一格講明沒查完,不列出半份當成查完", "  呼叫者:另有未查(超時)" in lines and _LF_CALL not in lines and st == "attached-partial", f"{st} {lines}")
    shutil.rmtree(d.parent, ignore_errors=True)
    print("  ✓ t_lens_fallback_budget")


def t_lens_fallback_missing_object():
    """部分複製(只下載了部分內容)缺一份只有備援會讀的舊版檔案:講明沒查成、不回成功,而且不自己連遠端去拿;整批讀與逐支退回都一樣。
    名字像測試檔的子模組不是檔案,不去讀:讀了 git 會想補抓它,內容補齊之後照樣每次被判沒查成。
    遠端是本機資料夾、真的拿得到那一份:只要准它連,內容就會被抓回來,看得出有沒有偷連。"""
    root, g = _gee_repo("lensfb-cut")
    for rel, body in {"guide.txt": "v1\n", "tests/test_guide.py": "def test_guide_ok():\n    open('guide.txt')\n", ".lumos/config.json": '{"test_profile": "python"}'}.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(body, encoding="utf-8")
    g("add", "-A"); g("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + ",tests/bottle.py", "--cacheinfo", "160000," + "1" * 40 + ",vendor"); g("commit", "-qm", "base")
    (root / "guide.txt").write_text("v2\n", encoding="utf-8")
    g("add", "guide.txt"); g("commit", "-qm", "head")
    g("update-index", "--cacheinfo", "160000," + "2" * 40 + ",tests/bottle.py", "--cacheinfo", "160000," + "2" * 40 + ",vendor"); g("commit", "-qm", "換子模組版本")
    base = g("rev-parse", "HEAD~2").stdout.strip()
    far = root.parent / (root.name + "-far.git")
    subprocess.run(["git", "clone", "-q", "--bare", str(root), str(far)], check=True, env=_GEE_CLEAN, capture_output=True)
    for k in ("uploadpack.allowFilter", "uploadpack.allowAnySHA1InWant"):
        subprocess.run(["git", "-C", str(far), "config", k, "true"], check=True, env=_GEE_CLEAN)
    hit = "test_guide_ok  (tests/test_guide.py,1 次)"

    def lens():
        return _gee_lumos(root, "dispatch-lens", f"{base}..HEAD", "--repo", str(root))
    _gmo_cut(root, g)                        # 標成部分複製,一份都沒少
    g("config", "remote.origin.url", far.as_uri())
    oid = g("rev-parse", f"{base}:tests/test_guide.py").stdout.strip()
    obj = root / ".git" / "objects" / oid[:2] / oid[2:]
    body = obj.read_bytes()
    obj.unlink()

    def absent():
        return not obj.exists() and not list((root / ".git" / "objects" / "pack").glob("*.pack"))
    r = lens()
    check("①缺一份:講明沒查成、離開碼不是成功", r.returncode == 2 and _GMO_MARK in r.stderr and "不能當成沒問題" in r.stderr, f"{r.returncode} {r.stdout[-400:]} {r.stderr[-400:]}")
    check("①缺的真的是備援要讀的那一份,那一格也講明沒查", hit not in r.stdout and "  另有 1 支舊版讀不到,沒查" in r.stdout, r.stdout[-600:])
    check("①沒有自己連遠端去拿", absent(), "")
    obj.write_bytes(body)                    # 補齊:還是部分複製,但一份都沒少;子模組那一格照舊補不到
    r = lens()
    check("②補齊之後、有個子模組叫 tests/bottle.py:附得出來,不算沒查成(上一次的結果也沒有留在快取)", r.returncode == 0 and hit in r.stdout and _GMO_MARK not in r.stderr, f"{r.returncode} {r.stdout[-600:]} {r.stderr[-400:]}")
    check("②這次也換了那個子模組的版本:它本來就不是檔案,不說成讀不到", "讀不到" not in r.stdout and "  vendor:非 python 檔,呼叫者格跳過" in r.stdout, r.stdout[-600:])
    obj.unlink()
    m = _load_lumos_module()
    keep, saved = dict(m._GIT_TRACE), {k: os.environ.get(k) for k in _LUMOS_ENTRY_ENV}
    try:
        m._GIT_TRACE.update(path=None)
        m._git_entry_env()
        for name, off in (("整批讀", {}), ("退回逐支讀", {"_nodehome_cat_sizes": lambda *a, **k: None})):
            m._git_missing_seen()
            m._GIT_TRACE["hits"].clear()     # 上一輪認得的不算進這一輪
            with _sd_swap(m, **off) if off else contextlib.nullcontext():
                got = list(m._lens_base_texts(root, base, ["guide.txt"], time.monotonic() + 60))
                check(f"③{name}:沒缺時不算", got == [("guide.txt", "v1\n")] and m._git_missing_seen() == {}, f"{got} {m._GIT_TRACE['hits']}")
                got = list(m._lens_base_texts(root, base, ["guide.txt", "tests/test_guide.py"], time.monotonic() + 60))
            check(f"③{name}:缺的那支給 None、不當成空檔", got == [("guide.txt", "v1\n"), ("tests/test_guide.py", None)], str(got))
            check(f"③{name}:認得出缺了(指令結尾會講明、不回成功)", len(m._git_missing_seen()) >= 1, str(m._GIT_TRACE["hits"]))
            check(f"③{name}:沒有自己連遠端去拿", absent(), "")
        # ④ 真的用 --filter 複製出來的(上面是從完整專案刪掉一份):git 碰到第一份缺的就整批中止,不是只標那一份沒有
        part = root.parent / (root.name + "-part")
        subprocess.run(["git", "clone", "-q", "--no-checkout", "--filter=blob:none", far.as_uri(), str(part)], check=True, env=_GEE_CLEAN, capture_output=True)
        subprocess.run(["git", "-C", str(part), "cat-file", "-e", f"{base}:guide.txt"], check=True, env=_GEE_CLEAN)      # 只補這一份
        m._git_missing_seen()
        m._GIT_TRACE["hits"].clear()
        check("★現場成立★ ④整批問大小整個失敗", m._nodehome_cat_sizes(part, [f"{base}:guide.txt", f"{base}:tests/test_guide.py"]) is None, "")
        m._git_missing_seen()
        m._GIT_TRACE["hits"].clear()
        got = list(m._lens_base_texts(part, base, ["guide.txt", "tests/test_guide.py"], time.monotonic() + 60))
        check("④真的部分複製:有的照樣讀到、缺的給 None", got == [("guide.txt", "v1\n"), ("tests/test_guide.py", None)], str(got))
        check("④真的部分複製:認得出缺了", len(m._git_missing_seen()) >= 1, str(m._GIT_TRACE["hits"]))
        gone = subprocess.run(["git", "-C", str(part), "rev-list", "--objects", "--missing=print", base], capture_output=True, text=True, env=_GEE_CLEAN, check=True).stdout
        check("④真的部分複製:沒有自己連遠端去拿", "?" + oid in gone, gone[-300:])
    finally:
        m._GIT_TRACE.clear(); m._GIT_TRACE.update(keep); m._GIT_ENTRY_SAVED.clear()
        for k, v in saved.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    g("cat-file", "-e", oid)
    check("★現場成立★ 准連的話遠端真的拿得到那一份", not absent(), "")
    for p in (root, far, part):
        shutil.rmtree(p, ignore_errors=True)
    print("  ✓ t_lens_fallback_missing_object")


def t_lens_fallback_changed_lines_failure_told():
    """查「這支檔改到舊版哪幾行」的那次 git 沒跑成(逾時、離開碼非 0):呼叫者那格講明沒查成、狀態是沒查完,不印成 0。
    翻紅釘:_lens_hunks_base_ranges 沒跑成時改回空的範圍 → 每一條「講明」「不印 0」「沒查完」都紅。"""
    m = _load_lumos_inproc()
    d, base, commit = _lf_repo()
    head = commit(lambda p: (p / "src/util.py").write_bytes(b"def helper(x):\n    return x + 2\n"))
    head2 = commit(_lf_mixed)
    git0 = m._lens_git

    def asked(a, name):
        return a[0] == "diff" and "-U0" in a and a[-1] == name

    def cell(lines):
        return lines[lines.index(_LF_CALL) + 1:-1]
    lines, st, n, _read = _lf_run(m, d, base, head, ["src/util.py"])
    check("★現場成立★ 正常時列得出呼叫者,而且問的就是那個 git", "  helper ← src/crlf.py:2(base)" in lines and st == "attached"
          and any(asked(c[c.index("diff"):], "src/util.py") for c in n if "diff" in c), f"{st} {lines}")
    for why, res in (("逾時", None), ("離開碼 128", subprocess.CompletedProcess([], 128, "", "fatal"))):
        hit = []

        def broken(r, *a, **k):
            if asked(a, "src/util.py"):
                hit.append(a)
                return res
            return git0(r, *a, **k)
        with _sd_swap(m, _lens_git=broken):
            lines, st, _n, _read = _lf_run(m, d, base, head, ["src/util.py"])
            mixed, st2, _n, _read = _lf_run(m, d, base, head2, _LF_MIXED)
        check(f"★現場成立★ {why}:真的走到那一次", len(hit) == 2, str(hit))
        check(f"{why}:呼叫者那格只講沒查成,不印 0", cell(lines) == ["  src/util.py:改到哪幾行沒查成,它的呼叫者沒查"], "\n".join(lines))
        check(f"{why}:標成沒查完,不說三格皆空", st == "attached-partial" and not any("三格皆空" in x for x in lines), f"{st} {lines}")
        check(f"{why}:一次改好幾支,只少那一支的呼叫者", "  src/util.py:改到哪幾行沒查成,它的呼叫者沒查" in mixed and "  gone ← src/usegone.py:1(base)" in mixed
              and not any("helper ←" in x for x in mixed) and st2 == "attached-partial", f"{st2}\n" + "\n".join(mixed))
    head3 = commit(lambda p: (p / "src/util.py").write_bytes(b"def helper(x):\n    return x + 1\n\n\nz = 1\n"))
    lines, st, _n, _read = _lf_run(m, d, base, head3, ["src/util.py"])
    check("對照:git 有跑成、真的沒改到舊版任何一行,照舊印 0", cell(lines) == ["  src/util.py:純新增 hunk 1 個不涵蓋", "  (0)"] and st == "attached", f"{st} {lines}")
    shutil.rmtree(d.parent, ignore_errors=True)
    print("  ✓ t_lens_fallback_changed_lines_failure_told")
