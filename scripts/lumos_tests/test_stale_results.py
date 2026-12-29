# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_stale_results:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 舊的結果資料夾清不掉時,不可以拿舊結果當這次的(GitHub 問題 222)═══
# 現場:上一次的測試結果全綠而且刪不掉,這一次的指令回 0 卻沒寫任何結果檔。三個會讀結果檔的地方(合併基準、合併快篩、感染觀測)都不得判成通過。
_STALE_WHY = "舊的結果資料夾清不掉"
_STALE_DIR = _os_mod.path.join("test-results", "testDebugUnitTest")


def _stale_green(rdir, names=_CKM_TESTS):
    """在結果資料夾放一份全部通過的舊結果。"""
    _os_mod.makedirs(rdir, exist_ok=True)
    cases = "".join(f'<testcase name="{n}" classname="x.VmTest"/>' for n in names)
    (Path(rdir) / "TEST-x.VmTest.xml").write_text(
        f'<testsuite name="x.VmTest" tests="{len(names)}" failures="0" errors="0" skipped="0">{cases}</testsuite>', encoding="utf-8")


class _StaleLock:
    """刪不掉的舊結果:從第 first 次刪結果資料夾起,刪除不生效、原地是一份全綠的舊結果(其他路徑照刪)。不靠檔案權限,root 與各平台都一樣。
    hits 數一共刪了幾次;marker 給路徑時,第 2 次刪(合併基準之後的第一次)就寫下它,假 Gradle 看到它就一律失敗——不管這次刪不刪得掉。"""

    def __init__(self, first=1, marker=None, names=_CKM_TESTS):
        self.first, self.marker, self.names, self.hits = first, marker, names, 0

    def __enter__(self):
        import shutil
        self.real = shutil.rmtree

        def rmtree(path, *a, **kw):
            if not str(path).endswith(_STALE_DIR):
                return self.real(path, *a, **kw)
            self.hits += 1
            if self.marker and self.hits >= 2:
                Path(self.marker).write_text("", encoding="utf-8")
            if self.hits < self.first:
                return self.real(path, *a, **kw)
            _stale_green(path, self.names)
            return None
        shutil.rmtree = rmtree
        return self

    def __exit__(self, *_exc):
        import shutil
        shutil.rmtree = self.real


def _stale_run(n, beh, first, marker=None):
    """在鎖住的現場跑一次 choice-kill → (各壞法的事件 {編號: 事件}, run 事件, 壞法階段的呼叫, 標準輸出, 標準錯誤, 刪結果資料夾的次數)。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-stale-"))
    root = fake = None
    try:
        root, fake = _ckm_repo(n, beh)
        if marker:   # 結果資料夾被鎖住之後,真的 Gradle 一開始就失敗、一支測試都沒跑(2026-12-28 用 Gradle 8.13 實跑:離開碼 1)
            marker = str(tmp / "locked")
            gw = Path(fake) / "gradlew"
            head, _, body = gw.read_text(encoding="utf-8").partition("\n")
            gw.write_text(f"{head}\nimport os, sys\nif os.path.exists({marker!r}):\n    print('FAILURE: Build failed with an exception.')\n    sys.exit(1)\n{body}",
                          encoding="utf-8")
        log = tmp / "run.log"
        with _StaleLock(first, marker) as lock:
            _rc, out, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD", no_compile_check=True), log=log)
        evs = _ck_by_file(_ck_gov(root, kind="choice-kill"))
        return ({i: evs.get(_ck_fp(i, n), {}) for i in range(1, n + 1)}, (_ck_gov(root, kind="run") or [{}])[-1], _ckm_phase(_ckm_calls(log)), out, err, lock.hits)
    finally:
        _ck_cleanup(root, fake, tmp)


def t_choice_stale_clear_tells():
    """清理函式回報清乾淨了沒:一般資料夾、本來就不在 → 清乾淨;刪不掉的(捷徑:rmtree 一律拒刪,各平台與 root 都一樣)→ 沒清乾淨、裡面的舊結果還在。
    看不出在不在(查路徑時沒有權限;標準庫的 os.path.lexists 這時會回不在)→ 當成沒清乾淨。
    翻紅釘:不看刪完還在不在、一律回清乾淨 → 捷徑那條紅;一律回沒清乾淨 → 前兩條紅;改用 os.path.lexists → 看不出那條紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-stale-"))
    try:
        plain = tmp / "plain"
        _stale_green(plain)
        check("舊結果 刪得掉 → 回報清乾淨、資料夾不在", m._choice_merge_clear(str(plain)) is True and not plain.exists())
        check("舊結果 本來就沒有 → 回報清乾淨", m._choice_merge_clear(str(tmp / "none")) is True)
        _stale_green(tmp / "real")
        (tmp / "link").symlink_to(tmp / "real")
        check("舊結果 刪不掉 → 回報沒清乾淨", m._choice_merge_clear(str(tmp / "link")) is False and (tmp / "real" / "TEST-x.VmTest.xml").is_file())
        real = _os_mod.lstat

        def lstat(path, *a, **kw):
            if str(path).endswith("hidden"):
                raise PermissionError(13, "Permission denied", str(path))
            return real(path, *a, **kw)
        _os_mod.lstat = lstat
        try:
            got = m._choice_merge_clear(str(tmp / "hidden"))
        finally:
            _os_mod.lstat = real
        check("舊結果 看不出在不在 → 當成沒清乾淨", got is False, str(got))
    finally:
        _ck_cleanup(tmp)


def t_choice_stale_baseline():
    """合併基準:舊的全綠結果刪不掉、合併那次回 0 卻沒寫結果檔 → 不合併、照逐支跑、講原因;會被抓到的壞法照樣判殺掉。對照:刪得掉 → 照常合併。
    翻紅釘:合併基準不看清乾淨沒 → 基準被舊結果判成通過、原因那兩條紅。"""
    beh = {"__merge__": {"base": "noxml", "1": "noxml"}, "bravoCase": {"kill": [1]}}
    evs, run, ph, _out, err, hits = _stale_run(1, beh, first=1)
    check("舊結果 合併基準:run 記不合併的原因", run.get("merge_off") == {"kotlin-junit": "合併基準:" + _STALE_WHY}, f"{run}\n{err[-500:]}")
    check("舊結果 合併基準:畫面講原因、照逐支跑", f"{_STALE_WHY},這個平台組這次不合併、照逐支跑" in err, err[-500:])
    check("舊結果 合併基準:只試一次、沒有合併呼叫,壞法照判殺掉", hits == 1 and all("," not in x for x in ph.get("1", ["?,"]))
          and evs[1].get("verdict") == "killed" and evs[1].get("killing_test") == "kotlin-junit:bravoCase", f"hits={hits} {ph} {evs}")
    evs, run, ph, _out, err, hits = _stale_run(1, {}, first=99)
    check("舊結果 ★對照★ 刪得掉 → 照常合併判存活", hits == 2 and run.get("merge_off") == {} and evs[1].get("judged") == "merged"
          and evs[1].get("verdict") == "survived" and ph.get("1") == ["alphaCase,bravoCase,charlieCase"], f"hits={hits} {run} {ph} {evs}\n{err[-300:]}")


def t_choice_stale_screen():
    """合併快篩:基準之後舊的全綠結果才刪不掉、快篩回 0 卻沒寫結果檔 → 不跑快篩、退回逐支,抓得到的壞法照判殺掉、帳上記原因;
    連續 5 個就停用合併(交給既有斷路器)。翻紅釘:快篩不看清乾淨沒 → 壞法被舊結果判成存活而紅;不交斷路器 → 停用那條紅;先套壞法才清而不還原 → 逐支套不上而紅。"""
    n = 6
    beh = {"__merge__": {str(i): "noxml" for i in range(1, n + 1)}, "bravoCase": {"kill": list(range(1, n + 1))}}
    evs, run, ph, _out, err, hits = _stale_run(n, beh, first=2)
    check("舊結果 快篩:每個壞法照判殺掉,不是存活", [evs[i].get("verdict") for i in evs] == ["killed"] * n, f"{evs}\n{err[-500:]}")
    check("舊結果 快篩:沒有開合併呼叫", ph and all("," not in x for v in ph.values() for x in v), str(ph))
    check("舊結果 快篩:前 5 個壞法的帳記原因", [evs[i].get("merge_why") for i in range(1, 6)] == [{"kotlin-junit": _STALE_WHY}] * 5
          and [evs[i].get("merge_kind") for i in range(1, 6)] == [{"kotlin-junit": "unclean"}] * 5, str(evs))
    check("舊結果 快篩:連續 5 次就停用合併、講原因,第 6 個不再試", f"合併連續 5 次沒跑乾淨(最後一次:{_STALE_WHY})" in err and run.get("merge_tripped") is True
          and run.get("merge_unclean") == {"kotlin-junit": {_STALE_WHY: 5}} and hits == 6, f"hits={hits} {run}\n{err[-500:]}")


def t_choice_stale_survivor_not_hidden():
    """本該存活的壞法:結果資料夾鎖住後真的 Gradle 每次都失敗 → 不得記成殺掉、也不得記成存活;記跑不出結果,帳上帶原因。
    翻紅釘:快篩不看清乾淨沒 → 原因變成「rc 不是 0」而紅。"""
    evs, _run, _ph, out, err, _hits = _stale_run(1, {}, first=2, marker=True)
    check("舊結果 鎖住時本該存活的壞法 → 跑不出結果", evs[1].get("verdict") == "no_result" and "跑不出結果" in out, f"{evs}\n{out[-400:]}\n{err[-400:]}")
    check("舊結果 鎖住時那筆帳帶原因", evs[1].get("merge_why") == {"kotlin-junit": _STALE_WHY}, str(evs))


def _stale_no_result_line(out):
    return next((ln for ln in out.splitlines() if "跑不出結果:" in ln), "")


def t_choice_stale_reason_on_screen():
    """「跑不出結果」那行字帶原因:只有一個壞法清不掉、還沒連續 5 次 → 那行與那筆帳都看得到「舊的結果資料夾清不掉」,判定與離開碼不變。
    別的原因跑不出結果時不印成清不掉:①刪得掉、Gradle 照樣失敗 ②清不掉,但壞法本身編不過。
    翻紅釘:不帶原因 → 第一條紅;只要跑不出結果就帶 → ①②紅;只看清不清得掉、不看判定依據 → ②紅。"""
    evs, _run, _ph, out, _err, _h = _stale_run(1, {}, first=2, marker=True)
    ln = _stale_no_result_line(out)
    check("舊結果 一個壞法清不掉 → 那行字看得到原因", f"跑不出結果:{_STALE_WHY}:killed_unattributed" in ln, out[-500:])
    check("舊結果 一個壞法清不掉 → 帳上的原因同一句、判定不變", str(evs[1].get("reason", "")).startswith(_STALE_WHY + ":killed_unattributed")
          and evs[1].get("verdict") == "no_result", str(evs))
    evs, _run, _ph, out, _err, _h = _stale_run(1, {}, first=99, marker=True)
    ln = _stale_no_result_line(out)
    check("舊結果 刪得掉、Gradle 因別的原因失敗 → 不印成清不掉", "跑不出結果:killed_unattributed" in ln and _STALE_WHY not in out
          and _STALE_WHY not in str(evs), out[-500:])
    evs, _run, _ph, out, _err, _h = _stale_run(1, {t: {"compile": [1]} for t in _CKM_TESTS}, first=2)
    ln = _stale_no_result_line(out)
    check("舊結果 清不掉但壞法編不過 → 原因照寫編不過,不印成清不掉", "跑不出結果:壞法編不過" in ln and _STALE_WHY not in ln
          and evs[1].get("merge_why") == {"kotlin-junit": _STALE_WHY}, f"{out[-500:]}\n{evs}")


def t_choice_stale_reason_same_platform():
    """清不掉的是哪個平台組,就只替那一組的判定帶原因;判定依據是哪一列照判定函式的順序(第一個弱證據列)。
    翻紅釘:不分平台 → 別的平台那條紅;不看第一個弱證據列 → 配方對不上那條紅。"""
    m = _load_lumos_inproc()
    a, b = ("app", "t1"), ("web", "t2")
    red, drift = {"verdict": "killed_unattributed", "weak": False}, {"verdict": "drifted", "weak": False}
    ok = {"verdict": "survived", "weak": False}

    def gk(t):
        return (t[0], None)

    whys = {(("app", None), "L"): _STALE_WHY}
    for label, order, rows, want in (("清不掉的那個平台失敗", [a, b], {a: red, b: ok}, True),
                                     ("失敗的是別的平台", [a, b], {a: ok, b: red}, False),
                                     ("先判到配方對不上", [b, a], {a: red, b: drift}, False),
                                     ("先判到帶弱證據的存活", [b, a], {a: red, b: {"verdict": "survived", "weak": True}}, False),
                                     ("別的平台先失敗", [b, a], {a: red, b: red}, False),
                                     ("沒有弱證據", [a, b], {a: ok, b: ok}, False),
                                     ("基準不綠的那支不算", [b, a], {a: red, b: {"verdict": "abort"}}, True)):
        got = m._choice_stale_caused(order, rows, gk, whys, "L")
        check(f"舊結果 {label} → {'帶' if want else '不帶'}原因", got is want, str(got))
    check("舊結果 快篩因別的原因沒跑乾淨 → 不帶原因", m._choice_stale_caused([a], {a: red}, gk, {(("app", None), "L"): "rc 不是 0"}, "L") is False)


def t_choice_stale_infect():
    """感染觀測:舊的全綠結果刪不掉 → 記觀測不到、講原因、不開那次合併呼叫、不算呼叫次數;原樹還原。對照:刪得掉 → 照常讀到觀測。
    翻紅釘:觀測不看清乾淨沒 → 被當成跑乾淨了、記 same 而紅;原因沒登記 → 分類那條紅。"""
    m = _load_lumos_inproc()
    its = [_cki_item(1, ("alphaCase",))]
    cfg = {"infect": {"alphaCase": {"1": "R"}}}
    with _StaleLock(names=("alphaCase",)) as lock:
        got, fake, _c, same, prep, _s = _cki_prep(m, its, cfg)
    check("舊結果 感染觀測:記觀測不到、講原因", got.get(_ck_loc(1)) == ("unobserved", _STALE_WHY, []) and lock.hits == 1, f"hits={lock.hits} {got}")
    check("舊結果 感染觀測:沒開合併呼叫、不算次數、原樹還原", not [c for c in fake.calls if c[0] == "test"] and prep.calls == 0 and same, f"{fake.calls} {prep.calls}")
    check("舊結果 感染觀測:原因登記在「時間與環境」類", m._CHOICE_INFECT_WHY.get(_STALE_WHY) == "時間與環境")
    got, *_r = _cki_prep(m, its, cfg)
    check("舊結果 ★對照★ 刪得掉 → 照常觀測", got.get(_ck_loc(1), ("",))[0] == "same", str(got))
