# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_121_bound_tests:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 新專案骨架首推正規路(Projects/新專案骨架首推正規路_計劃):範圍 1 無規格前先扣放行、範圍 2 C-18 不刪框架必要呼叫、範圍 3 建置腳本合組 ──
# 判準來源:計劃〈預期值表〉各列(輸入照抄、預期照抄)。範圍 1、2 的情境用真 ast-grep(CI 裝了一定跑,本機沒裝印一行跳過)。

_SKP_CALC = "app/src/main/java/x/Calc.kt"
_SKP_CALC_SRC = "package x\n\nclass Calc {\n    fun run(a: Int, b: Int) {\n        if (a > b) save(a)\n        notify()\n    }\n}\n"
_SKP_WAIVE_NOTE = "不是需求:骨架示範用的比較與通知不代表業務規則"


def _skp_env(**kw):
    e = dict(_os_mod.environ)
    e.update({"LUMOS_KT_CATALOG": str(_choice_real_cat()), "LUMOS_CHOICE_SINCE": "2000-01-01", "LUMOS_TTY": "/nonexistent-tty",
              "LUMOS_SKIP_CHOICE_INFECT": "1"})
    e.update(kw)
    return e


def _skp_repo(waive_lines, plan=None, waiver_raw=None):
    """新專案在主線上(S1 預期值表):第一個提交 Calc.kt(第 5 行 `if (a > b) save(a)`、第 6 行 `notify()` 兩行選擇點)與它的家;
    waive_lines 每一行照手冊 lint-waive choice:<檔>:<行> --diff 4b825dc..HEAD 放行,第二個提交只提交放行檔(waiver_raw 給了就改寫成這個內容);
    遠端是空的 bare repo。plan 給了就是第一個提交裡多一份計劃(連到 Calc.kt 的家)。→ root(遠端在 root 旁的 remote.git)。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-skp-"))
    root = tmp / "w"
    root.mkdir()
    def g(*a):
        return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t.t"), ("config", "user.name", "t")):
        g(*a)
    subprocess.run(["git", "init", "-q", "--bare", str(tmp / "remote.git")], capture_output=True)
    g("remote", "add", "origin", str(tmp / "remote.git"))
    files = {".lumos/config.json": '{"test_profile": "kotlin-junit", "test": {"run_cmd": "true"}}', _SKP_CALC: _SKP_CALC_SRC,
             f"{_KSP_V}/Systems/選擇.md": _KSP_HOME.format(code=_SKP_CALC)}
    if plan is not None:
        files[f"{_KSP_V}/Projects/選擇_計劃.md"] = plan
    for rel, txt in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(txt, encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "程式")
    for ln in waive_lines:
        r = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(root / _KSP_V), "lint-waive", f"choice:{_SKP_CALC}:{ln}", "--diff", "4b825dc..HEAD",
                            "--note", _SKP_WAIVE_NOTE], cwd=root, capture_output=True, text=True, env=_skp_env(), stdin=subprocess.DEVNULL)
        assert r.returncode == 0, r.stdout + r.stderr
    if waiver_raw is not None:
        (root / ".lumos").mkdir(exist_ok=True)
        (root / ".lumos" / "lint-waivers.json").write_text(waiver_raw, encoding="utf-8")
    g("add", ".lumos")
    g("commit", "-qm", "放行", "--allow-empty")
    return root


def _skp_round(root, site="push"):
    """行程內跑推送前選擇點那一道(推到空遠端:範圍 空樹..頂端、被推 ref 是 main;同推送前掛鉤給的輸入)→ (擋下清單, stdout)。"""
    tip = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    rng = f"4b825dc642cb6eb9a060e54bf8d69288fbee4904..{tip}"
    return _ckp_inproc(root, root, lambda m: m._choice_push_round(None, Path(root), rng, ("origin", "refs/heads/main"), site=site))


def _skp_no_sg():
    if _ktpack_sg():
        return False
    print("  (本機沒有 ast-grep,這支跳過;CI 裝了 0.51.1 會跑)")
    return True


def t_skelpush_first_push_all_waived_passes():
    """[新專案骨架首推 S1] 新專案主線首推到空遠端,兩行選擇點都逐行放行並提交放行檔、沒有任何計劃 → 推送前選擇點那一道回空清單、印「都已逐行放行」、
    不記 blocked。判準來源:計劃預期值表 S1(議題〈什麼條件算修好〉)。翻紅釘:無規格那一支不讀放行檔 → 擋無規格 2 行,這支紅。"""
    if _skp_no_sg():
        raise _SrcOnly("本機沒有 ast-grep,這段沒驗到(CI 有裝會照跑)")
    root = _skp_repo([5, 6])
    try:
        bad, out = _skp_round(root)
        check("S1 兩行都放行、沒有計劃 → 回空的擋下清單", bad == [], f"{bad}\n{out[-800:]}")
        check("S1 印「都已逐行放行」那一行(行數 2)", "選擇點 2 行都已逐行放行" in out, out[-800:])
        check("S1 治理帳沒有新的 choice-kill blocked", not _ck_gov(root, kind="blocked"), str(_ck_gov(root, kind="blocked"))[:300])
    finally:
        _ck_cleanup(root.parent)


def t_skelpush_first_push_partial_waive_counts_rest():
    """[新專案骨架首推 S2] 同 S1 但只放行 `if (a > b)` 那行 → 擋無規格、行數寫 1、blocked 的 reasons 是 [{無規格, 1}]。
    判準來源:計劃預期值表 S2([[Projects/改動選擇點都要有需求守住_計劃]] S17 沒規格照擋)。翻紅釘:行數不扣放行 → 寫成 2,這支紅;全放行判法寫成「有任一行放行」→ 不擋,這支紅。"""
    if _skp_no_sg():
        raise _SrcOnly("本機沒有 ast-grep,這段沒驗到(CI 有裝會照跑)")
    root = _skp_repo([5])
    try:
        bad, out = _skp_round(root)
        check("S2 只放行 1 行 → 擋一條、文字含「無規格 1 行」", len(bad) == 1 and "無規格 1 行" in bad[0], f"{bad}\n{out[-800:]}")
        bl = _ck_gov(root, kind="blocked")
        check("S2 blocked 事件的 reasons 是 [{無規格, 1}]", len(bl) == 1 and bl[0].get("reasons") == [{"reason": "無規格", "lines": 1}], str(bl)[:300])
    finally:
        _ck_cleanup(root.parent)


def t_skelpush_waiver_unreadable_before_no_plan():
    """[新專案骨架首推 S3] 範圍沒碰到計劃、被推版本的放行檔是 `{` → 擋「放行檔讀不了」、不說無規格;範圍碰到一份條款全是 [manual:] 的進行中計劃時,
    放行檔壞掉照舊印「只能人驗」放行。判準來源:計劃預期值表 S3 兩列。翻紅釘:讀不了當沒放行 → 第一條變無規格而紅;放行檔提早到計劃判定前讀 → 第二條紅。"""
    if _skp_no_sg():
        raise _SrcOnly("本機沒有 ast-grep,這段沒驗到(CI 有裝會照跑)")
    roots = []
    try:
        root = _skp_repo([], waiver_raw="{")
        roots.append(root)
        bad, out = _skp_round(root)
        check("S3 沒碰計劃、放行檔壞掉 → 擋「放行檔讀不了」、不含無規格", len(bad) == 1 and "放行檔讀不了" in bad[0] and "無規格" not in bad[0],
              f"{bad}\n{out[-800:]}")
        plan = _CK_PLAN.format(status="doing", clauses="- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [manual:打開頁面看有沒有輸入框]\n")
        r2 = _skp_repo([], plan=plan, waiver_raw="{")
        roots.append(r2)
        bad, out = _skp_round(r2)
        check("S3 碰到條款全是 [manual:] 的計劃、放行檔壞掉 → 印只能人驗、回空清單、不提放行檔讀不了", bad == [] and "只能人驗" in out
              and "放行檔讀不了" not in out, f"{bad}\n{out[-800:]}")
    finally:
        _ck_cleanup(*[r.parent for r in roots])


def t_skelpush_pass_site_reads_waivers_first():
    """[新專案骨架首推 S4] code-loop pass 預判(site=pass)遇到 S1 的情境 → 同樣放行、不記 site=pass 的 blocked。
    判準來源:計劃預期值表 S4(推送與 pass 預判共用同一支判定)。翻紅釘:pass 那條路另寫一份、沒讀放行檔 → 這支紅。"""
    if _skp_no_sg():
        raise _SrcOnly("本機沒有 ast-grep,這段沒驗到(CI 有裝會照跑)")
    root = _skp_repo([5, 6])
    try:
        tip = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
        ok, out = _ckp_inproc(root, root, lambda m: m._codeloop_pass_choice(Path(root), tip, "main"))
        check("S4 pass 預判放行、印「都已逐行放行」", ok is True and "都已逐行放行" in out, out[-800:])
        check("S4 治理帳沒有 site=pass 的 choice-kill blocked", not [e for e in _ck_gov(root, kind="blocked") if e.get("site") == "pass"],
              str(_ck_gov(root, kind="blocked"))[:300])
    finally:
        _ck_cleanup(root.parent)


_SKP_SAMPLE = "android-boilerplate.kt"
_SKP_S6_MARKS = (("MISS", "C-18", "super.onCreate(savedInstanceState)"), ("MISS", "C-18", "enableEdgeToEdge()"), ("MISS", "C-18", "setContent {"),
                 ("HIT", "C-1", "if (count > limit) save(count)"), ("HIT", "C-18", "save(count)"), ("HIT", "C-18", "this.setContent { Foo() }"),
                 ("MISS", "C-18", "super.onStart()"), ("HIT", "C-18", "setContent(text)"), ("HIT", "C-18", "super.onDestroy()"),
                 ("HIT", "C-18", "super.onCreate(null)"), ("HIT", "C-18", "super.save()"), ("HIT", "C-18", "view.setContent(x)"))


def t_skelpush_sbr_framework_calls_sample():
    """[新專案骨架首推 S6] 真規則掃 samples/android-boilerplate.kt:每個 HIT 行有那一列的節點從那一行開始、每個 MISS 行沒有。
    判準來源:計劃預期值表 S6 三列與〈做法〉範圍 2 的樣本清單。翻紅釘:拿掉 super 那支 → super.onCreate 的 MISS 紅;拿掉 setContent 那支 → setContent { 的 MISS 紅;
    super 那支加 stopBy: end → 區域函式的 super.onDestroy HIT 紅;setContent 那支不限 onCreate → onStart 的 setContent(text) HIT 紅;不看有沒有接收者 → this./view. 那兩行紅。"""
    kp = _ktpack()
    smp = kp.CHOICE / "samples" / _SKP_SAMPLE
    check("S6 樣本檔在", smp.is_file(), str(smp))
    if not smp.is_file():
        return
    lines = smp.read_text(encoding="utf-8").split("\n")
    for kind, rid, snip in _SKP_S6_MARKS:
        hit = [ln for ln in lines if ln.split("//", 1)[0].strip() == snip]   # 比對整行程式(註解前那段),同一段出現兩次時每行都要標
        check(f"S6 樣本有 {snip!r} 並標 {kind} {rid}", bool(hit) and all(_re_mod.search(rf"//\s*{kind}\b[^\n]*\b{_re_mod.escape(rid)}\b", h)
                                                                     for h in hit), str(hit))
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,樣本只核了標記;CI 裝了 0.51.1 會跑真規則)")
        return
    tables, probs = kp.choice_tables(_choice_real_cat().read_text(encoding="utf-8"))
    check("S6 真型錄讀得懂", not probs, str(probs)[:300])
    bad = [x for x in kp.choice_sample_problems(sg, tables) if _SKP_SAMPLE in x[1] or x[0] == "<choice-samples>"]
    check("S6 樣本每個 HIT 都中、每個 MISS 都沒中", bad == [], str(bad)[:600])


_SKP_ACTIVITY = """package x

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.tooling.preview.Preview
import x.ui.theme.MyApplicationTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            MyApplicationTheme {
                Scaffold(modifier = Modifier.fillMaxSize()) { innerPadding ->
                    Greeting(
                        name = "Android",
                        modifier = Modifier.padding(innerPadding)
                    )
                }
            }
        }
    }
}

@Composable
fun Greeting(name: String, modifier: Modifier = Modifier) {
    Text(
        text = "Hello $name!",
        modifier = modifier
    )
}

@Preview(showBackground = true)
@Composable
fun GreetingPreview() {
    MyApplicationTheme {
        Greeting("Android")
    }
}
"""


def t_skelpush_empty_activity_no_choice_points():
    """[新專案骨架首推 S7] 新專案只新增 Android Studio 空白 Activity 範本那支 MainActivity.kt → lumos choice-points 沒有 mutant 或 not_unique 的行。
    判準來源:計劃預期值表 S7(議題〈什麼條件算修好〉「框架樣板不產生選擇點」)。翻紅釘:C-18 不排除框架必要呼叫 → super.onCreate、enableEdgeToEdge、setContent 三行冒出來。"""
    if _skp_no_sg():
        raise _SrcOnly("本機沒有 ast-grep,這段沒驗到(CI 有裝會照跑)")
    rel = "app/src/main/java/x/MainActivity.kt"
    res, root = _choice_real({}, {rel: _SKP_ACTIVITY})
    try:
        need = [(x["file"], x["line"], (x.get("mutant") or {}).get("row")) for x in res["lines"] if x["status"] in ("mutant", "not_unique")]
        check("S7 空白 Activity 範本:mutant 與 not_unique 行數都是 0", need == [] and not res["unverified"], str(need) + str(res["unverified"]))
        r = _choice_cli(root)
        check("S7 lumos choice-points 統計「有壞法的行 0」", r.returncode == 0 and "有壞法的行 0" in r.stdout, r.stdout[-600:] + r.stderr[-300:])
    finally:
        _ck_cleanup(root)


def t_skelpush_catalog_mentions_framework_calls():
    """[新專案骨架首推 S9] 型錄〈選擇點表〉C-18 那列含「框架必要呼叫」與 `setContent`;〈乾節點規則〉說明段含「不是乾節點列」與分工句(「整個呼叫判乾」、「只停用刪除」)。
    判準來源:計劃預期值表 S9(型錄是規則的單一來源)。翻紅釘:型錄只改規則檔沒寫說明 → 這支紅。"""
    text = _choice_real_cat().read_text(encoding="utf-8")
    row = next((ln for ln in text.splitlines() if ln.startswith("| C-18 |")), "")
    check("S9 C-18 那列含「框架必要呼叫」與 setContent", "框架必要呼叫" in row and "setContent" in row, row[-300:])
    i = text.find("\n## 乾節點規則")
    j = text.find("\n|", i)
    intro = text[i:j] if i >= 0 and j > i else ""
    for w in ("不是乾節點列", "整個呼叫判乾", "只停用刪除"):
        check(f"S9 〈乾節點規則〉說明段含「{w}」", w in intro, intro[-400:])


_SKP_GRADLE = {"gradlew": "#!/bin/sh\nexec java -jar gradle/wrapper/gradle-wrapper.jar \"$@\"\n", "build.gradle.kts": "plugins { }\n",
               "settings.gradle.kts": "include(\":app\")\n", "app/build.gradle.kts": "android { compileSdk = 35 }\n",
               "app/src/main/java/x/MainActivity.kt": "package x\n\nclass MainActivity\n"}


def _skp_new_line(out):
    return [ln for ln in out.splitlines() if "lumos new system 建置設定" in ln]


def t_skelpush_nodehome_build_scripts_one_command():
    """[新專案骨架首推 S10] 提交沒有任何 Systems 節點的 Android 骨架 → 每支檔有家擋下,恰好一行 `lumos new system 建置設定`、帶齊四支建置腳本的 --code
    與 --responsibility;MainActivity.kt 在另一個資料夾分組。判準來源:計劃預期值表 S10。翻紅釘:建置腳本不挑出來 → 照資料夾分兩組、沒有建置設定那一行而紅。"""
    print("t_skelpush_nodehome_build_scripts_one_command")
    root = _nh_repo()
    try:
        for rel, txt in _SKP_GRADLE.items():
            _nh_file(root, rel, txt)
        _nh_git(root, "add", "-A")
        rc, out = _nh_check(root)
        lines = _skp_new_line(out)
        check("S10 擋下(rc 1)", rc == 1, out[-600:])
        check("S10 恰好一行 lumos new system 建置設定、帶齊四支 --code 與 --responsibility", len(lines) == 1
              and all(f"--code {x}" in lines[0] for x in ("gradlew", "build.gradle.kts", "settings.gradle.kts", "app/build.gradle.kts"))
              and "--responsibility" in lines[0] and "MainActivity" not in lines[0], out[:1500])
        check("S10 MainActivity.kt 在另一個資料夾分組", "app/src/main/java/x/:MainActivity.kt" in out, out[:1500])
        check("S10 資料夾分組那幾行不再列建置腳本(建置腳本只在建置設定那一組)", not [ln for ln in out.splitlines() if "lumos new system <名>" in ln and "gradle" in ln]
              and "(根目錄)/:" not in out, out[:1500])
    finally:
        _ck_cleanup(root)


def t_skelpush_nodehome_printed_command_passes():
    """[新專案骨架首推 S11] 照 S10 印的建置設定指令建節點、另替 MainActivity.kt 建一篇節點後重新暫存 → home check --staged rc 0。
    判準來源:計劃預期值表 S11(印出的路要走得通)。翻紅釘:指令沒帶 --responsibility 或少帶一支 --code → 照擋而紅。"""
    import shlex
    print("t_skelpush_nodehome_printed_command_passes")
    root = _nh_repo()
    try:
        for rel, txt in _SKP_GRADLE.items():
            _nh_file(root, rel, txt)
        _nh_git(root, "add", "-A")
        _rc, out = _nh_check(root)
        lines = _skp_new_line(out)
        check("S11 前提:有一行建置設定指令", len(lines) == 1, out[:1200])
        if len(lines) != 1:
            return
        vault = ["--vault", str(root / "docs" / "kg-knowledge")]
        cmds = [shlex.split(lines[0].strip())[1:],
                ["new", "system", "主畫面", "--code", "app/src/main/java/x/MainActivity.kt", "--responsibility", "負責主畫面的進入點與畫面組裝,不負責建置設定"]]
        for c in cmds:
            r = subprocess.run([sys.executable, GRAPHCTL, *vault, *c], cwd=root, capture_output=True, text=True, stdin=subprocess.DEVNULL)
            check(f"S11 指令跑得起來:lumos {' '.join(c[:3])}", r.returncode == 0, (r.stdout + r.stderr)[-500:])
        _nh_git(root, "add", "-A")
        rc, out = _nh_check(root)
        check("S11 照印出的指令建好節點後 home check --staged rc 0", rc == 0, out[-1200:])
    finally:
        _ck_cleanup(root)


def t_skelpush_nodehome_build_script_candidate_home():
    """[新專案骨架首推 S12] 快照裡根目錄 build.gradle.kts 的家是 Systems/建置、新增 feature/build.gradle.kts → 候選家列 建置、給 append 指令,也照印建置設定那條;
    另有 Systems/建置2 也管一支建置腳本 → 兩篇都列、append 只用第一個候選;建置 的 about_code 只列已刪掉的 old/build.gradle.kts → 不列它。
    候選那篇沒有負責範圍、加進後超過 max_files → 多印一行 lumos set。判準來源:計劃預期值表 S12 三列(第四項是範圍 3 那一句的分支)。
    翻紅釘:候選不看建置腳本的家 → 第一條紅;不比對檔案樹 → 刪檔那條紅;set 那行不看負責範圍 → 對照那條紅。"""
    print("t_skelpush_nodehome_build_script_candidate_home")
    roots = []
    try:
        root = _nh_repo()
        roots.append(root)
        _nh_file(root, "build.gradle.kts", "plugins { }\n")
        _nh_node(root, "建置", about=["build.gradle.kts"])
        _nh_commit(root, "init")
        _nh_file(root, "feature/build.gradle.kts", "android { }\n")
        _nh_git(root, "add", "-A")
        rc, out = _nh_check(root)
        check("S12 候選家列 建置、給 append 指令、也照印建置設定那條", rc == 1 and "候選家:建置" in out
              and "lumos append Systems/建置 about_code feature/build.gradle.kts" in out and "lumos new system 建置設定" in out, out[:1500])
        check("S12 ★對照★ 候選那篇已有合格負責範圍 → 不印 lumos set", "lumos set Systems/建置 responsibility" not in out, out[:1500])
        _nh_git(root, "rm", "-q", "--cached", "feature/build.gradle.kts")   # 上一段只暫存沒提交:拿掉,這一段重新新增
        (root / "feature" / "build.gradle.kts").unlink()
        _nh_file(root, "settings.gradle.kts", "include(\":app\")\n")
        _nh_node(root, "建置2", about=["settings.gradle.kts"])
        _nh_git(root, "add", "-A")
        _nh_commit(root, "二")
        _nh_file(root, "feature/build.gradle.kts", "android { }\n")
        _nh_git(root, "add", "-A")
        rc, out = _nh_check(root)
        check("S12 兩篇都管建置腳本 → 候選家列 建置、建置2,append 只用第一個候選", "候選家:建置、建置2" in out
              and "lumos append Systems/建置 about_code feature/build.gradle.kts" in out and "lumos append Systems/建置2" not in out, out[:1500])
        r2 = _nh_repo()
        roots.append(r2)
        _nh_file(r2, "old/build.gradle.kts", "plugins { }\n")
        _nh_node(r2, "建置", about=["old/build.gradle.kts"])
        _nh_commit(r2, "init")
        _nh_git(r2, "rm", "-q", "old/build.gradle.kts")
        _nh_commit(r2, "刪")
        _nh_file(r2, "feature/build.gradle.kts", "android { }\n")
        _nh_git(r2, "add", "-A")
        rc, out = _nh_check(r2)
        check("S12 建置 只管已刪掉的 old/build.gradle.kts → 候選家不含 建置、照印建置設定那條", rc == 1 and "候選家" not in out
              and "lumos new system 建置設定" in out, out[:1500])
        r3 = _nh_repo()
        roots.append(r3)
        for rel in ("build.gradle.kts", "settings.gradle.kts", "app/build.gradle.kts"):
            _nh_file(r3, rel, "x\n")
        _nh_node(r3, "建置", about=["build.gradle.kts", "settings.gradle.kts", "app/build.gradle.kts"], resp=None)
        _nh_commit(r3, "init")
        _nh_file(r3, "feature/build.gradle.kts", "android { }\n")
        _nh_git(r3, "add", "-A")
        rc, out = _nh_check(r3)
        check("S12 候選那篇沒有負責範圍、加進後管 4 支超過上限 3 → 多印 lumos set Systems/建置 responsibility", rc == 1
              and "lumos set Systems/建置 responsibility" in out, out[:1500])
    finally:
        _ck_cleanup(*roots)


def t_skelpush_no_plan_counts_unwaived_unit():
    """[新專案骨架首推 S1/S2 單元] 無規格那一支(_choice_push_no_plan)只算狀態是 mutant 或 not_unique、而且 (檔, 行指紋) 沒放行的行;
    沒有壞法、乾節點的行不算。判準來源:計劃〈做法〉範圍 1「掃描結果裡狀態為 mutant 或 not_unique、而且 (檔, 行指紋) 不在放行集合裡的行數當 N」。
    翻紅釘:not_unique 不算 → 第一條擋 0 行而紅;none/arid 也算 → 第二條擋下而紅;放行只看檔不看指紋 → 第三條不擋而紅。"""
    import io as _io, contextlib as _cl
    m = _load_lumos_inproc()
    lines = [{"file": "a.kt", "fp": "f1", "status": "mutant"}, {"file": "a.kt", "fp": "f2", "status": "not_unique"},
             {"file": "a.kt", "fp": "f3", "status": "none"}, {"file": "a.kt", "fp": "f4", "status": "arid"}]
    evs = []
    saved = (m._choice_push_waivers, m._choice_push_event)
    def run(waived):
        m._choice_push_waivers = lambda rr, sha: (set(waived), None)
        buf = _io.StringIO()
        with _cl.redirect_stdout(buf):
            bad = m._choice_push_no_plan(Path("/nonexistent-skp"), "0" * 40, lines, 2)
        return bad, buf.getvalue()
    try:
        m._choice_push_event = lambda rr, sha, kind, reasons, msg, site="push": evs.append((kind, reasons))
        bad, out = run({("a.kt", "f1")})
        check("無規格單元:mutant 那行放行、not_unique 那行沒放行 → 擋無規格 1 行", len(bad) == 1 and "無規格 1 行" in bad[0]
              and evs == [("blocked", [("無規格", 1)])], f"{bad} {evs}")
        evs.clear()
        bad, out = run({("a.kt", "f1"), ("a.kt", "f2")})
        check("無規格單元:兩行都放行(沒有壞法、乾節點的行不算)→ 放行、印 2 行都已逐行放行、不記事件", bad == [] and "選擇點 2 行都已逐行放行" in out
              and evs == [], f"{bad} {evs} {out}")
        bad, out = run({("a.kt", "f9"), ("b.kt", "f2")})
        check("無規格單元:放行集合同檔不同指紋、同指紋不同檔 → 都不算放行、擋無規格 2 行", len(bad) == 1 and "無規格 2 行" in bad[0], f"{bad}")
    finally:
        m._choice_push_waivers, m._choice_push_event = saved


def t_skelpush_nodehome_build_candidate_edges():
    """[新專案骨架首推 S12 邊界] 候選家只認建置腳本的家:同快照裡別的資料夾的一般程式檔的家不列;「加進後超過 max_files 而那篇沒有合格負責範圍」才多印 set:
    剛好等於上限不印、有合格負責範圍也超過上限不印;建置腳本判定看檔名整段(`mygradlew` 不算)。判準來源:計劃〈做法〉範圍 3 兩句與 `_nodehome_evaluate` 的 over-limit-resp
    (超過上限才要負責範圍)。翻紅釘:候選不看是不是建置腳本 → 第一條紅;set 那行用 >= → 第二條紅;不看負責範圍 → 第三條紅;正則不錨開頭 → 第四條紅。"""
    print("t_skelpush_nodehome_build_candidate_edges")
    roots = []
    try:
        root = _nh_repo()
        roots.append(root)
        _nh_file(root, "lib/Foo.kt", "class Foo\n")
        _nh_node(root, "程式", about=["lib/Foo.kt"])
        _nh_commit(root, "init")
        _nh_file(root, "feature/build.gradle.kts", "android { }\n")
        _nh_git(root, "add", "-A")
        rc, out = _nh_check(root)
        check("邊界:快照裡只有一般程式檔的家(別的資料夾)→ 不列候選家、照印建置設定那條", rc == 1 and "候選家" not in out
              and "lumos new system 建置設定" in out, out[:1500])
        r2 = _nh_repo()
        roots.append(r2)
        for rel in ("build.gradle.kts", "settings.gradle.kts"):
            _nh_file(r2, rel, "x\n")
        _nh_node(r2, "建置", about=["build.gradle.kts", "settings.gradle.kts"], resp=None)
        _nh_commit(r2, "init")
        _nh_file(r2, "feature/build.gradle.kts", "android { }\n")
        _nh_git(r2, "add", "-A")
        rc, out = _nh_check(r2)
        check("邊界:候選那篇沒有負責範圍、加進後管 3 支剛好等於上限 3 → 列候選、不印 lumos set", "候選家:建置" in out
              and "lumos set Systems/建置 responsibility" not in out, out[:1500])
        r3 = _nh_repo()
        roots.append(r3)
        for rel in ("build.gradle.kts", "settings.gradle.kts", "app/build.gradle.kts"):
            _nh_file(r3, rel, "x\n")
        _nh_node(r3, "建置", about=["build.gradle.kts", "settings.gradle.kts", "app/build.gradle.kts"])
        _nh_commit(r3, "init")
        _nh_file(r3, "feature/build.gradle.kts", "android { }\n")
        _nh_git(r3, "add", "-A")
        rc, out = _nh_check(r3)
        check("邊界:候選那篇已有合格負責範圍、加進後管 4 支超過上限 → 列候選、不印 lumos set", "候選家:建置" in out
              and "lumos set Systems/建置 responsibility" not in out, out[:1500])
    finally:
        _ck_cleanup(*roots)
    rx = _load_lumos_inproc()._NODEHOME_BUILD_SCRIPT_RE
    got = {p: bool(rx.search(p)) for p in ("gradlew", "a/gradlew", "app/build.gradle.kts", "build.gradle.kts", "tools/mygradlew", "mygradlew",
                                           "gradlew.bat", "build.gradle", "a/build.gradle.kts/x.kt")}
    check("邊界:建置腳本判定看檔名整段(gradlew、*.gradle.kts 算;mygradlew、gradlew.bat、build.gradle、資料夾名不算)",
          got == {"gradlew": True, "a/gradlew": True, "app/build.gradle.kts": True, "build.gradle.kts": True, "tools/mygradlew": False,
                  "mygradlew": False, "gradlew.bat": False, "build.gradle": False, "a/build.gradle.kts/x.kt": False}, str(got))


def t_skelpush_nodehome_paths_with_spaces_quoted():
    """[新專案骨架首推 S11 邊界] 建置腳本與一般程式檔的路徑含空白 → 擋下訊息印的 new/append 指令裡每支檔是一個 shell 參數,照抄執行建得成家、home check 放行;
    一般 ASCII 路徑照原樣印。判準來源:計劃預期值表 S11(印出的路要走得通)與代碼審 r1 正確性席 C1。翻紅釘:檔路徑不加引號 → shlex 切成兩段、建置設定那條 rc2 而紅。"""
    import shlex
    print("t_skelpush_nodehome_paths_with_spaces_quoted")
    root = _nh_repo()
    try:
        files = {"gradlew": "#!/bin/sh\n", "my app/build.gradle.kts": "android { }\n", "my app/src/Main Screen.kt": "class A\n"}
        for rel, txt in files.items():
            _nh_file(root, rel, txt)
        _nh_git(root, "add", "-A")
        rc, out = _nh_check(root)
        lines = _skp_new_line(out)
        check("空白路徑:有一行建置設定指令", rc == 1 and len(lines) == 1, out[:1500])
        if len(lines) != 1:
            return
        argv = shlex.split(lines[0].strip())
        check("空白路徑:建置設定指令切開後 my app/build.gradle.kts 是一個參數、gradlew 照原樣", "my app/build.gradle.kts" in argv and "gradlew" in argv
              and "--code gradlew" in lines[0], str(argv))
        grp = [ln for ln in out.splitlines() if "lumos new system <名>" in ln]
        check("空白路徑:資料夾分組的 new 指令切開後 my app/src/Main Screen.kt 是一個參數", len(grp) == 1
              and "my app/src/Main Screen.kt" in shlex.split(grp[0].strip().replace("<名>", "名").replace("<負責什麼、不負責什麼>", "x")), out[:1500])
        app = [ln for ln in out.splitlines() if "lumos append <節點> about_code" in ln]
        check("空白路徑:資料夾分組的 append 指令切開後檔名是一個參數", len(app) == 1
              and shlex.split(app[0].strip().replace("<節點>", "N"))[-1] == "my app/src/Main Screen.kt", out[:1500])
        vault = ["--vault", str(root / "docs" / "kg-knowledge")]
        cmds = [argv[1:], ["new", "system", "主畫面", "--code", "my app/src/Main Screen.kt", "--responsibility", "負責主畫面的進入點與畫面組裝,不負責建置設定"]]
        for c in cmds:
            r = subprocess.run([sys.executable, GRAPHCTL, *vault, *c], cwd=root, capture_output=True, text=True, stdin=subprocess.DEVNULL)
            check(f"空白路徑:照抄的指令跑得起來:lumos {' '.join(c[:3])}", r.returncode == 0, (r.stdout + r.stderr)[-500:])
        _nh_git(root, "add", "-A")
        rc, out = _nh_check(root)
        check("空白路徑:照印出的指令建好節點後 home check --staged rc 0", rc == 0, out[-1200:])
    finally:
        _ck_cleanup(root)


def t_skelpush_manual_waive_not_no_plan():
    """[新專案骨架首推 S14] 手冊 06-代碼審與推送.md 選擇點存活那列含「放行過的行不算無規格」。判準來源:計劃預期值表 S14。翻紅釘:手冊沒補那句 → 紅。"""
    p = Path(GRAPHCTL).resolve().parents[1] / "skills" / "lumos-project-notes" / "commands" / "06-代碼審與推送.md"
    row = next((ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("| 「選擇點存活:換了一樣")), "")
    check("S14 選擇點存活那列含「放行過的行不算無規格」", "放行過的行不算無規格" in row, row[:400])



# ── C# 綁定測試改讀結果檔(Projects/CSharp綁定測試讀結果檔_計劃 S1–S11)──
# 判準來源:計劃〈預期值表〉各列(輸入照抄、預期照抄)。測試指令是假的 dotnet(_BCS_RUNNER:照行為檔回離開碼、印主控台文字、
# 往 VSTestResultsDirectory 寫結果檔、記下每次被叫時的環境);標「實測」的列另拿真實結果檔(_BCS_E17)跑:從工作十七的卷證複製出來的樣本,
# 工作樹可以不帶舊卷證(Projects/審查證據不隨工作區取出_計劃 範圍 6;內容跟原證據相同由 t_evsp_samples_live_in_fixtures 守)。
_BCS_E17 = Path(GRAPHCTL).parent / "test_fixtures" / "csharp-trx"
_BCS_P, _BCS_N, _BCS_F = "Passed", "NotExecuted", "Failed"
_BCS_GENERIC = "設定檔在 .lumos/config.json 的 test.run_cmd"   # unfilterable 時通用的那句修法(只在非 C# 證不出或 C# 的 no-trx 時印)
_BCS_BRACKET = "NUnit 參數化測試改綁同一個類別裡不帶參數的測試,泛型類別或參數化夾具改綁只有方法名(這幾種的名字帶括號,目前比不中)"
_BCS_RUNNER = r'''import html, json, os, shutil, sys, time
m = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "*"
here = os.path.dirname(os.path.abspath(__file__))
bp = os.environ.get("BCS_BEH") or os.path.join(here, "beh.json")
beh = json.load(open(bp, encoding="utf-8")) if os.path.exists(bp) else {}
ent = beh.get(m, beh.get("*", {}))
rdir = os.environ.get("VSTestResultsDirectory")
log = os.environ.get("BCS_LOG")
if log:
    keys = ("MSBUILDDISABLENODEREUSE", "DOTNET_CLI_USE_MSBUILD_SERVER", "UseSharedCompilation", "VSTestLogger", "DOTNET_GCHeapHardLimit")
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"m": m, "dir": rdir, "dir_ok": bool(rdir and os.path.isdir(rdir)), "env": {k: os.environ.get(k) for k in keys},
                             "cwd": os.getcwd(), "pid": os.getpid()}, ensure_ascii=False) + "\n")
time.sleep(ent.get("sleep", 0))


def trx(rows):
    q = lambda s: html.escape(s, quote=True)
    shown = lambda r: q(r[3] if len(r) > 3 else r[1])
    res = "".join('<UnitTestResult testId="t%d" testName="%s" outcome="%s" />' % (i, shown(r), q(r[2])) for i, r in enumerate(rows))
    defs = "".join('<UnitTest name="%s" id="t%d"><Execution id="e%d" /><TestMethod className="%s" name="%s" /></UnitTest>'
                   % (shown(r), i, i, q(r[0]), q(r[1])) for i, r in enumerate(rows))
    return ('<?xml version="1.0" encoding="utf-8"?>\n<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010"><Results>' + res
            + '</Results><TestDefinitions>' + defs + '</TestDefinitions><ResultSummary outcome="Completed" /></TestRun>')


if rdir and os.path.isdir(rdir):
    for i, f in enumerate(ent.get("trx", [])):
        if isinstance(f, dict) and "copy" in f:
            for j, name in enumerate(sorted(x for x in os.listdir(f["copy"]) if x.endswith(".trx"))):
                shutil.copy(os.path.join(f["copy"], name), os.path.join(rdir, "c%d-%d.trx" % (i, j)))
            continue
        with open(os.path.join(rdir, "r%d.trx" % i), "w", encoding="utf-8") as fh:
            fh.write(f["raw"] if isinstance(f, dict) and "raw" in f else trx(f["rows"] if isinstance(f, dict) else f))
            if isinstance(f, dict) and f.get("pad"):
                fh.write("<!--" + "x" * f["pad"] + "-->")
    if ent.get("lock"):
        sub = os.path.join(rdir, "locked")
        os.makedirs(sub)
        open(os.path.join(sub, "f"), "w").close()
        os.chmod(sub, 0o500)
print(ent.get("out", "Passed!  - Failed: 0, Passed: 1, Skipped: 0, Total: 1"))
sys.exit(ent.get("rc", 0))
'''
_BCS_CMD = "{python} tests/run.py {method}"


def _bcs_cfg(run_cmd=_BCS_CMD, **extra):
    return {"test_profile": "csharp-xunit", "test": {"run_cmd": run_cmd}, **extra}


def _bcs_set_cfg(root, cfg):
    import json as _j
    _fs_write(root, ".lumos/config.json", _j.dumps(cfg, ensure_ascii=False))


def _bcs_repo(cfg=None, tests=("M5",), node="Pay"):
    """C# 綁定測試的臨時 repo(git;自己的上層資料夾底下的 repo/,收尾刪上層):Systems/<node> 的合約逐條綁 tests、指向 app/Pay.cs;
    src/Pay.Tests/PayTests.cs 有同名的 [Fact];最後一個提交改了 app/Pay.cs(所以 HEAD~1..HEAD 波及到那篇)。→ repo 路徑。"""
    import re as _re
    d = Path(tempfile.mkdtemp(prefix="gctl-bcs-")) / "repo"
    d.mkdir()
    subprocess.run(["git", "init", "-q", str(d)])
    _fs_write(d, "app/Pay.cs", "public class Pay { public int Charge(int x) => x; }\n")
    _fs_write(d, "tests/run.py", _BCS_RUNNER)
    names = sorted({_re.split(r"[.+]", t)[-1] for t in tests})
    _fs_write(d, "src/Pay.Tests/PayTests.cs", "using Xunit;\n\npublic class PayTests\n{\n"
              + "".join(f"    [Fact]\n    public void {n}() {{ }}\n" for n in names) + "}\n")
    _bcs_set_cfg(d, cfg or _bcs_cfg())
    _fs_write(d, f"docs/x-knowledge/Systems/{node}.md", "---\ntype: system\nstatus: doing\nsummary: |-\n  FLOW:charge\n"
              + "".join(f"  KEY:★INVARIANT★ 金額規則{i} [test:{t}] [audit:x/2026-08-22]\n" for i, t in enumerate(tests))
              + f"  DEP:`app/Pay.cs`\n---\n# {node}\n主邏輯在 `app/Pay.cs`。\n")
    _sg_commit(d, "base")
    _fs_write(d, "app/Pay.cs", "public class Pay { public int Charge(int x) => System.Math.Abs(x); }\n")
    _sg_commit(d, "change pay")
    return d


def _bcs_inproc(root, fn, beh=None, env=None, patch=None):
    """行程內跑 fn(m)(cwd 是 root;假的測試指令照 beh;env 蓋環境變數、值 None=拿掉;patch 換掉模組屬性、跑完放回)
    → (fn 的回傳, stdout, stderr, 假指令每次被叫的紀錄)。fn 丟的例外照樣往外丟。"""
    import contextlib
    import io
    import json as _j
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-bcsrun-"))
    (tmp / "beh.json").write_text(_j.dumps(beh or {}, ensure_ascii=False), encoding="utf-8")
    e = {"BCS_BEH": str(tmp / "beh.json"), "BCS_LOG": str(tmp / "run.log"), "LUMOS_SKIP_BOUND_TESTS": None, "LUMOS_TEST_TIMEOUT": None,
         **{k: None for k in _CSR_KEYS}, "DOTNET_GCHeapHardLimitPercent": None, "COMPlus_GCHeapHardLimit": None,
         "COMPlus_GCHeapHardLimitPercent": None, **(env or {})}
    saved = {k: getattr(m, k) for k in (patch or {})}
    o_env, o_cwd = dict(_os_mod.environ), _os_mod.getcwd()
    out, err = io.StringIO(), io.StringIO()
    try:
        for k, v in e.items():
            if v is None:
                _os_mod.environ.pop(k, None)
            else:
                _os_mod.environ[k] = v
        _os_mod.chdir(root)
        for k, v in (patch or {}).items():
            setattr(m, k, v)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            got = fn(m)
    finally:
        for k, v in saved.items():
            setattr(m, k, v)
        _os_mod.chdir(o_cwd)
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
        lp = tmp / "run.log"
        log = [_j.loads(ln) for ln in lp.read_text(encoding="utf-8").splitlines()] if lp.is_file() else []
        _ksp_sh.rmtree(tmp, ignore_errors=True)
    return got, out.getvalue(), err.getvalue(), log


def _bcs_run(root, beh, binds, plat="csharp-xunit", env=None, patch=None):
    """行程內叫 _run_bound_tests 跑幾條綁定(都當成靜態檢查過了)→ ({綁定名: (判定, 說明)}, {綁定名: 原因碼}, 假指令紀錄)。"""
    reasons = {}
    items = [("Systems/Pay.md", plat, b, "real") for b in binds]
    (res, rerr), _o, _e, log = _bcs_inproc(root, lambda m: m._run_bound_tests(Path(root), items, reasons=reasons), beh=beh, env=env, patch=patch)
    assert res is not None, rerr
    return {r[2]: (r[3], r[4]) for r in res}, {k[2]: v for k, v in reasons.items()}, log


def _bcs_one(root, bind, files, rc=0, out=None, patch=None, whole=False):
    """一條綁定、假指令寫這幾份結果檔 → (判定, 原因碼或 None, 說明)。whole=True 時行為掛在整套跑的鍵上。"""
    ent = {"trx": files, "rc": rc, **({"out": out} if out is not None else {})}
    got, why, _log = _bcs_run(root, {("*" if whole else bind): ent}, [bind], patch=patch)
    return got[bind][0], why.get(bind), got[bind][1]


def _bcs_e17(case):
    return [{"copy": str(_BCS_E17 / case / "trx")}]


def _bcs_check(root, items, beh, advisory=False, env=None, patch=None):
    """行程內叫 _bound_tests_check(波及結果直接給 items,不經圖譜)→ (回傳字典, 這次寫進帳的 bound-tests 事件, 這次新增的帳行原始位元組, 假指令紀錄)。"""
    import json as _j
    led = Path(root) / "docs" / ".governance-log.jsonl"
    n0 = len(led.read_bytes().splitlines()) if led.is_file() else 0
    p = {"_bound_tests_for_diff": lambda rr, rng, payload=None: (list(items), None), **(patch or {})}
    v, _o, _e, log = _bcs_inproc(root, lambda m: m._bound_tests_check(Path(root), "HEAD~1..HEAD", advisory=advisory), beh=beh, env=env, patch=p)
    raw = led.read_bytes().splitlines()[n0:] if led.is_file() else []
    evs = [d for d in (_j.loads(x) for x in raw) if d.get("gate") == "bound-tests"]
    return v, evs, raw, log


def _bcs_items(*binds, plat="csharp-xunit", node="Systems/Pay.md", status="real"):
    return [(node, plat, b, status) for b in binds]


def _bcs_no_csharp(m, run_env=None):
    """語言表的副本:拿掉 C# 那一列;run_env 給了(例:{})就留著那一列但換掉它的 run_env。"""
    langs = {k: dict(v) for k, v in m._CHOICE_LANGS.items()}
    if run_env is None:
        langs.pop("csharp")
    else:
        langs["csharp"]["run_env"] = run_env
    return langs


def t_bound_tests_cs_trx_evidence():
    """[CSharp綁定測試讀結果檔 S1] 綁的那支在結果檔裡有算得到的筆、都是 Passed 或 NotExecuted、至少一筆 Passed 而結束碼 0 → 綠;命中的筆有一筆不是這兩種 → 紅
    (結束碼 0 也一樣);只有略過、只是子字串相符、一筆都沒有 → 沒證據;同名跨類別有跑有跳過 → 沒證據 not-executed;整套跑照同一套判;判定表前七列都不中 → unclassified。
    判準來源:計劃〈預期值表〉S1 十列(輸入與預期照抄);實測列用工作十七的真實結果檔。
    應抓到的錯:比 testName 而不是 TestMethod 的 name(Theory 假紅)、只認 Failed 才紅(Error 判綠)、任一筆執行過就算(Failed 判綠、整套跑別支通過判綠)、
    不傳 profile(中文方法名比不中)、綁定名的 + 不當段分隔、兜底列落空。"""
    P, N, F = _BCS_P, _BCS_N, _BCS_F
    root = _bcs_repo()
    try:
        v = _bcs_one(root, "M5", [[["Ns.T", "M50", P]]])
        check("S1 綁 M5、結果檔只有 M50 通過(名字只是子字串相符)→ 沒證據", v[:2] == ("unproven", "no-match"), str(v))
        v = _bcs_one(root, "M5", [[["Ns.T", "M5", N]]])
        check("S1 綁 M5、結果檔裡 M5 只有 NotExecuted → 沒證據", v[:2] == ("unproven", "not-executed"), str(v))
        v = _bcs_one(root, "M5", [[["Ns.T", "M5", P]]])
        check("S1 綁 M5、結果檔裡 M5 一筆 Passed、結束碼 0 → 綠", v[:2] == ("green", None), str(v))
        v = _bcs_one(root, "M5", [], out="Passed!  - Failed: 0, Passed: 3, Skipped: 0, Total: 3")
        check("S1 新測試平台那型:主控台印 Passed: 3、沒有結果檔 → 沒證據,說明點名結果檔(以「結果檔:」開頭、提到 Microsoft.Testing.Platform)",
              v[:2] == ("unproven", "no-trx") and v[2].startswith("結果檔:") and "Microsoft.Testing.Platform" in v[2], str(v))
        v = _bcs_one(root, "FooTests.M5", [[["Ns.FooTests", "M5", P]]])
        check("S1 綁 FooTests.M5、結果檔 Ns.FooTests 的 M5 一筆 Passed → 綠", v[:2] == ("green", None), str(v))
        v = _bcs_one(root, "M5", [[["Ns.ATests", "M5", P], ["Ns.BTests", "M5", N]]])
        check("S1 只綁 M5、ATests.M5 Passed 而 BTests.M5 NotExecuted → 沒證據、原因碼 not-executed,說明是「分不出綁定的測試有沒有被執行」並教改綁 `類別.方法`",
              v[:2] == ("unproven", "not-executed") and "分不出綁定的測試有沒有被執行" in v[2] and "`類別.方法`" in v[2], str(v))
        v = _bcs_one(root, "M6", [[["Ns.T", "M6", P, f"M6(a: {i})"] for i in (1, 2, 3)]])
        check("S1 綁 M6(Theory:三筆 testName 是 M6(a: 1) 這類、TestMethod 的 name 是 M6)→ 綠", v[:2] == ("green", None), str(v))
        v = _bcs_one(root, "Subtotal_Multiplies", _bcs_e17("11-nested-deeper-theory"))
        check("S1 實測樣本 11-nested-deeper-theory(testName 帶參數)綁方法名 → 綠", v[:2] == ("green", None), str(v))
        v = _bcs_one(root, "Subtotal_Sums_Lines", _bcs_e17("11-displayname-by-method"))
        check("S1 實測樣本 11-displayname-by-method(testName 是顯示名)綁方法名 → 綠", v[:2] == ("green", None), str(v))
        v = _bcs_one(root, "M5", [[["Ns.T", "M5", F]]])
        vz = _bcs_one(root, "PayTests.付款成功·含稅", [[["Shop.Tests.PayTests", "付款成功·含稅", P]]])
        check("S1 綁 `類別.方法`、方法段帶識別字以外的字元(中文加間隔號)、結果檔裡那個類別的那支 Passed → 綠(比對要帶平台的 profile:C# 用最後一個點切;"
              "不帶時照識別字的切法、整串被當成方法名而比不中)", vz[:2] == ("green", None), str(vz))
        vz = _bcs_one(root, "PayTests.付款成功·含稅", [[["Shop.Tests.PayTests", "付款成功·含稅", F]]])
        check("S1 同一個綁定名、結果檔裡那支 Failed、結束碼 0 → 紅(找命中的筆也要帶 profile;不帶時找不到失敗的那筆、會判綠)", vz[:2] == ("red", "failed"), str(vz))
        vf = _bcs_one(root, "M5", [[["Ns.T", "M5", P]]])
        check("r1 t3 只跑一支(指令有 {method})判綠時說明欄是空的,不是 whole-suite", vf == ("green", None, ""), str(vf))
        check("S1 指令吞掉結束碼(rc 0)、結果檔裡綁的 M5 一筆 Failed → 紅,說明含「結果檔記綁的那支沒通過」",
              v[:2] == ("red", "failed") and "結果檔記綁的那支沒通過" in v[2], str(v))
        v = _bcs_one(root, "DiscountRate_Threshold", _bcs_e17("11-theory-one-row-red"))
        check("S1 實測樣本 11-theory-one-row-red(同一類別 Failed 加 Passed)、結束碼 0 → 紅,說明含「結果檔記綁的那支沒通過」",
              v[:2] == ("red", "failed") and "結果檔記綁的那支沒通過" in v[2], str(v))
        v = _bcs_one(root, "DiscountRate_Threshold", [[["Shop.Tests.PricingTests", "DiscountRate_Threshold", F], ["Shop.Tests.PricingTests", "DiscountRate_Threshold", N]]])
        check("S1 同一類別 Failed 加 NotExecuted、結束碼 0 → 紅", v[:2] == ("red", "failed") and "結果檔記綁的那支沒通過" in v[2], str(v))
        v = _bcs_one(root, "DiscountRate_Threshold", [[["Shop.Tests.PricingTests", "DiscountRate_Threshold", N], ["Shop.Tests.PricingTests", "DiscountRate_Threshold", P]]])
        check("S1 同一類別 NotExecuted 加 Passed、結束碼 0 → 綠", v[:2] == ("green", None), str(v))
        for oc in ("Error", "Timeout", "Aborted", "Inconclusive"):
            v = _bcs_one(root, "M5", [[["Ns.T", "M5", oc], ["Ns.T", "M5", P]]])
            check(f"S1 結束碼 0、綁的 M5 一筆 {oc}、另一筆 Passed → 紅(只認 Failed 的寫法會判綠)", v[:2] == ("red", "failed") and "結果檔記綁的那支沒通過" in v[2], str(v))
        v = _bcs_one(root, "OrderTests.計算總額", [[["Ns.OrderTests", "計算總額", P]]])
        check("S1 綁 OrderTests.計算總額(profile 是 csharp-xunit)、Ns.OrderTests 的 計算總額 一筆 Passed → 綠", v[:2] == ("green", None), str(v))
        v = _bcs_one(root, "PricingTests.折扣門檻_剛好一百元_打九折", _bcs_e17("11-chinese-method"))
        check("S1 實測樣本 11-chinese-method 綁 `類別.中文方法名` → 綠", v[:2] == ("green", None), str(v))
        for bind in ("Outer+Inner.M5", "Inner.M5"):
            v = _bcs_one(root, bind, [[["Ns.Outer+Inner", "M5", P]]])
            check(f"S1 巢狀類別 Ns.Outer+Inner 的 M5 Passed、綁 {bind} → 綠", v[:2] == ("green", None), str(v))
        v = _bcs_one(root, "Nested+Deeper.Subtotal_Multiplies", _bcs_e17("11-nested-plus"))
        check("S1 實測樣本 11-nested-plus 綁 `外層+內層.方法` → 綠", v[:2] == ("green", None), str(v))
        v = _bcs_one(root, "Outer.Inner.M5", [[]])
        check("S1 綁 Outer.Inner.M5(篩選對不到、結果檔零筆)→ 沒證據、原因碼 no-match,說明教改寫成 `外層+內層.方法` 或 `內層.方法`",
              v[:2] == ("unproven", "no-match") and "`外層+內層.方法`" in v[2] and "`內層.方法`" in v[2], str(v))
        # 整套跑(指令沒有 {method})
        _bcs_set_cfg(root, _bcs_cfg("{python} tests/run.py"))
        v = _bcs_one(root, "M5", [[["Ns.T", "Other1", P], ["Ns.T", "Other2", P]]], whole=True)
        check("S1 整套跑、綁 M5、結果檔別支都 Passed、沒有 M5 → 沒證據、原因碼 no-match(別支通過不算)", v[:2] == ("unproven", "no-match"), str(v))
        v = _bcs_one(root, "M5", [[["Ns.T", "Other1", P], ["Ns.T", "M5", P]]], whole=True)
        check("S1 整套跑、綁 M5、結果檔裡 M5 一筆 Passed → 綠", v[:2] == ("green", None), str(v))
        check("r1 t3 整套跑判綠時說明欄是 whole-suite(呼叫端靠它分整套跑與只跑一支)", v[2] == "whole-suite", str(v))
        _bcs_set_cfg(root, _bcs_cfg())
        # 兜底:借來的「算不算執行過」說不算、而命中的筆全是 Passed(前七列都接不住)
        v = _bcs_one(root, "M5", [[["Ns.T", "M5", P]]], patch={"_choice_cs_no_result": lambda res, bound=None, profile=None, cmd=None: "怪"})
        check("S1 判定表前七列都不中(命中的筆全是 Passed、而「算不算執行過」那支說不算)→ 沒證據、原因碼 unclassified,說明講判定表沒有接住、回報工具鏈",
              v[:2] == ("unproven", "unclassified") and "判定表沒有接住這種結果" in v[2] and "回報工具鏈" in v[2], str(v))
    finally:
        _ck_cleanup(root.parent)


def t_bound_tests_cs_trx_bracket_names():
    """[CSharp綁定測試讀結果檔 S11] 結果檔的 name、className 帶括號時原樣整字比對:綁定名要比的那一段帶括號就不命中、落 no-match(說明含固定一句);
    只綁方法名而括號在類別名上照舊命中;兩個泛型實例一個通過一個被跳過 → not-executed;同一份裡不帶括號的照舊綠。
    判準來源:計劃〈預期值表〉S11 六列;名字形狀來自 Verification/2026-12-07_CSharp結果檔落地前手驗。
    應抓到的錯:偷偷拿掉括號段再比(Param(1) 算成 Param)、no-match 說明少了固定句或排在「核對綁定名」之前、類別名帶括號就整筆不認。"""
    P, N = _BCS_P, _BCS_N
    root = _bcs_repo()
    try:
        v = _bcs_one(root, "Param", [[["Ns.CalcTests", "Param(1)", P], ["Ns.CalcTests", "Param(2)", P]]])
        check("S11 NUnit 參數化:兩筆 name 是 Param(1)、Param(2) 都 Passed、綁 Param → 沒證據、原因碼 no-match", v[:2] == ("unproven", "no-match"), str(v))
        check("S11 同上:說明含固定一句(參數化改綁不帶參數的、泛型類別或參數化夾具改綁只有方法名),排在「核對綁定名」之後",
              _BCS_BRACKET in v[2] and 0 <= v[2].find("核對綁定名") < v[2].find(_BCS_BRACKET), v[2])
        v = _bcs_one(root, "Foo.G", [[["ns.Foo<Int32>", "G", P]]])
        check("S11 泛型類別 className 是 ns.Foo<Int32>、name 是 G、Passed,綁 Foo.G → 沒證據、原因碼 no-match", v[:2] == ("unproven", "no-match"), str(v))
        v = _bcs_one(root, "Fx.F", [[["Ns.Fx(1)", "F", P]]])
        check("S11 參數化夾具 className 是 Ns.Fx(1)、name 是 F、Passed,綁 Fx.F → 沒證據、原因碼 no-match", v[:2] == ("unproven", "no-match"), str(v))
        v = _bcs_one(root, "Plain", [[["Ns.CalcTests", "Param(1)", P], ["Ns.CalcTests", "Plain", P]]])
        check("S11 同一份裡有 Param(1) Passed 與 Plain Passed、綁 Plain → 綠", v[:2] == ("green", None), str(v))
        v = _bcs_one(root, "G", [[["ns.Foo<Int32>", "G", P]]])
        check("S11 className 是 ns.Foo<Int32>、name 是 G、Passed,只綁 G → 綠(類別名的括號不影響)", v[:2] == ("green", None), str(v))
        v = _bcs_one(root, "G", [[["ns.Foo<Int32>", "G", P], ["ns.Foo<String>", "G", N]]])
        check("S11 ns.Foo<Int32> 的 G Passed、ns.Foo<String> 的 G NotExecuted,只綁 G → 沒證據、原因碼 not-executed,說明是「分不出綁定的測試有沒有被執行」那句",
              v[:2] == ("unproven", "not-executed") and "分不出綁定的測試有沒有被執行" in v[2], str(v))
    finally:
        _ck_cleanup(root.parent)


def t_bound_tests_cs_skeleton_run_cmd_multi_project():
    """[CSharp綁定測試讀結果檔 S2] C# 的內建測試指令與跑過證據那一列的修法提示不再教人加 TreatNoTestsAsError;那一列不另帶 read_results 旗標。
    另跑一次:內建指令照字面交給假的 dotnet(兩個測試專案、篩選只對到一個:一份結果檔有綁的那支 Passed、一份零筆、結束碼 0)→ 綠;
    同一個方案帶舊尾巴(假的 dotnet 照工作十的實測回 1)→ 紅。判準來源:計劃〈預期值表〉S2(工作十實測)。
    應抓到的錯:只改文件沒改內建指令、修法提示還在教加尾巴、內建指令的篩選傳不到 dotnet。"""
    m = _load_lumos_inproc()
    skel = m._SKELETON_RUN_CMD["csharp-xunit"]
    check("S2 C# 內建測試指令是 `dotnet test --filter FullyQualifiedName~{method}` 加掛住收掉的兩個參數(不帶尾巴)",
          skel == "dotnet test --filter FullyQualifiedName~{method} --blame-hang-timeout 120s --blame-hang-dump-type none", skel)
    spec = m._RAN_EVIDENCE["csharp-xunit"]
    check("S2 跑過證據 C# 那一列的修法提示不再教人加 TreatNoTestsAsError", "TreatNoTestsAsError" not in spec["fix_hint"], spec["fix_hint"])
    check("S2 跑過證據 C# 那一列沒有 read_results 這類旗標(走判定表只看語言表那一列);保尾巴的樣式照留",
          "read_results" not in spec and "reads_trx" not in spec and spec["re"] == r"Passed:\s*[1-9]", str(sorted(spec)))
    root = _bcs_repo(cfg=_bcs_cfg(skel))
    fake = root.parent / "fakebin"
    fake.mkdir()
    # 假的 dotnet:從 `FullyQualifiedName~<名>` 取測試名交給假的測試指令;參數帶 TreatNoTestsAsError=true 時回 1(工作十:篩選對不到的那個專案回 1)
    (fake / "dotnet").write_text(f"#!{sys.executable}\nimport os, subprocess, sys\n"
                                 "name = next((a.split('~', 1)[1] for a in sys.argv if a.startswith('FullyQualifiedName~')), '')\n"
                                 "top = os.getcwd()\n"
                                 "rc = subprocess.call([sys.executable, os.path.join(top, 'tests', 'run.py'), name])\n"
                                 "sys.exit(1 if any('TreatNoTestsAsError=true' in a for a in sys.argv) else rc)\n", encoding="utf-8")
    (fake / "dotnet").chmod(0o755)
    env = {"PATH": str(fake) + _os_mod.pathsep + _os_mod.environ.get("PATH", "")}
    two = {"M5": {"trx": [[["Shop.Tests.PayTests", "M5", _BCS_P]], []]}}
    try:
        got, why, log = _bcs_run(root, two, ["M5"], env=env)
        check("S2 內建指令、兩個測試專案的方案(一份有綁的那支 Passed、一份零筆、結束碼 0)→ 綠;假的 dotnet 收到的測試名就是綁定名",
              got["M5"][0] == "green" and [e["m"] for e in log] == ["M5"], f"{got} {why} {log}")
        _bcs_set_cfg(root, _bcs_cfg(skel + " -- RunConfiguration.TreatNoTestsAsError=true"))
        got, why, log = _bcs_run(root, two, ["M5"], env=env)
        check("S2 對照:同一個方案帶舊尾巴(回 1)→ 紅(綁的那支明明通過;所以內建指令不能再帶)", got["M5"][0] == "red" and why.get("M5") == "exit-code", f"{got} {why}")
    finally:
        _ck_cleanup(root.parent)


def t_bound_tests_cs_trx_over_limit():
    """[CSharp綁定測試讀結果檔 S4] 結果檔碰到單檔或合計上限、而讀得到的結果裡綁的那支沒有證據 → 沒證據,說明含「上限」;指令有 {method} 教收窄篩選、
    沒有時教在 run_cmd 加 {method} 或拆測試專案;主控台照印 Passed 也不判綠。判準來源:計劃〈預期值表〉S4 兩列(代裁十三)。
    應抓到的錯:超限時退回看主控台文字判綠、整套跑也教收窄篩選、合計上限沒接住。"""
    big = [{"rows": [["Ns.T", "M5", _BCS_P]], "pad": 9 * 1048576}]
    root = _bcs_repo()
    try:
        m = _load_lumos_inproc()
        check("S4 前置:自造的那份結果檔(9MB)超過單檔上限", 9 * 1048576 > m._CHOICE_MERGE_FILE_MAX, str(m._CHOICE_MERGE_FILE_MAX))
        v = _bcs_one(root, "M5", big, out="Passed!  - Failed: 0, Passed: 1")
        check("S4 一份 9MB 的結果檔(含綁的那支 Passed)、主控台照印 Passed → 沒證據(不因主控台的 Passed 判綠)、原因碼 over-limit", v[:2] == ("unproven", "over-limit"), str(v)[:300])
        check("S4 同上:說明含「結果檔超過上限」並教人收窄篩選,修法排在原因前面",
              "結果檔超過上限" in v[2] and 0 <= v[2].find("收窄篩選") < v[2].find("結果檔超過上限"), v[2])
        v = _bcs_one(root, "M5", [[["Ns.T", "M5", _BCS_P]], [["Ns.U", "X", _BCS_P]]], patch={"_CHOICE_MERGE_TOTAL_MAX": 600})
        check("S4 合計上限(兩份都不超過單檔上限、加起來超過合計上限)→ 沒證據、原因碼 over-limit,說明含「上限」", v[:2] == ("unproven", "over-limit") and "上限" in v[2], str(v))
        _bcs_set_cfg(root, _bcs_cfg("{python} tests/run.py"))
        v = _bcs_one(root, "M5", big, out="Passed!  - Failed: 0, Passed: 1", whole=True)
        check("S4 同一份 9MB、平台指令沒有 {method}(整套跑)→ 沒證據,說明含「上限」,教人在 run_cmd 加 {method} 或拆測試專案,不教收窄篩選",
              v[:2] == ("unproven", "over-limit") and "上限" in v[2] and "`{method}`" in v[2] and "拆測試專案" in v[2] and "收窄篩選" not in v[2], str(v))
    finally:
        _ck_cleanup(root.parent)


def _bcs_events_ok(evs, kind):
    return len(evs) == 1 and evs[0].get("kind") == kind


def t_bound_tests_cs_unproven_reason():
    """[CSharp綁定測試讀結果檔 S5、S10] C# 綁定證不出或判紅時,unfilterable 與 red-* 事件在頂層帶 lang、cs_items(每條 method/root/reason)、
    cs_reasons(只數證不出、按平台根分);整行超過 4096 位元組從 cs_items 尾端丟並記 cs_items_truncated;靜態判紅不進;非 C# 不進;結果元組維持六個值。
    規格閘照 `撞名:` 的寫法原樣回判定表的說明;推送前規格閘把 no-reader 兩句當環境問題不記逃逸;unfilterable 的修法依原因碼分、排在原因前面。
    判準來源:計劃〈預期值表〉S5 十二列、S10 六列(輸入與預期照抄)。
    應抓到的錯:原因碼優先序錯(單檔超限記成 no-trx、零筆記成 no-trx)、按跑的次數而不是綁定條數計、紅的進了 cs_reasons、欄位巢狀進 extra、絕對路徑進帳、
    截斷量的不是實際那一行、規格閘把原因蓋成固定句、no-reader 記成逃逸、通用那句對上限與配套沒部署也印。"""
    import json as _j
    P, N, F = _BCS_P, _BCS_N, _BCS_F
    m = _load_lumos_inproc()
    big = [{"rows": [["Ns.T", "M5", P]], "pad": 9 * 1048576}]
    root = _bcs_repo(tests=("M5", "M7"))
    base = root.parent
    try:
        # ── S5:四種證不出各一次(平台根是 repo 根)──
        cases = (("結果夾空的", {"M5": {"trx": []}}, None, "no-trx"),
                 ("結果檔超過上限(只有一份 9MB)", {"M5": {"trx": big}}, None, "over-limit"),
                 ("結果檔有、綁的那支只有 NotExecuted", {"M5": {"trx": [[["Ns.T", "M5", N]]]}}, None, "not-executed"),
                 ("讀取配套載不到", {"M5": {"trx": [[["Ns.T", "M5", P]]]}}, {"_secev_tq": lambda: None}, "no-reader"))
        for label, beh, patch, code in cases:
            v, evs, raw, _log = _bcs_check(root, _bcs_items("M5"), beh, patch=patch)
            ev = evs[0] if evs else {}
            check(f"S5 {label} → unfilterable 事件頂層 cs_reasons 是 {{'.': {{'{code}': 1}}}}、lang 是 csharp、cs_items 一條(method M5、root .、reason {code})",
                  v["status"] == "unfilterable" and _bcs_events_ok(evs, "unfilterable") and ev.get("cs_reasons") == {".": {code: 1}} and ev.get("lang") == "csharp"
                  and ev.get("cs_items") == [{"method": "M5", "root": ".", "reason": code}], f"{v.get('status')} {evs}")
            check(f"S5 {label}:帳上沒有 extra、root 這兩欄,沒有另造 unproven 事件", "extra" not in ev and "root" not in ev and ev.get("kind") != "unproven", str(ev))
        # 計數單位是綁定條數:兩條綁定共用同一次整套跑、結果夾空的
        _bcs_set_cfg(root, _bcs_cfg("{python} tests/run.py"))
        v, evs, raw, log = _bcs_check(root, _bcs_items("M5", "M7"), {"*": {"trx": []}})
        check("S5 兩條綁定共用同一次整套跑、結果夾空的 → 假指令只被叫 1 次、cs_reasons 的 no-trx 計 2(按綁定條數)",
              len(log) == 1 and _bcs_events_ok(evs, "unfilterable") and evs[0].get("cs_reasons") == {".": {"no-trx": 2}}, f"{len(log)} {evs}")
        # 60 條都證不出、方法名夠長 → 從 cs_items 尾端丟
        names = [f"Method_{i:02d}_" + "x" * 60 for i in range(60)]
        v, evs, raw, log = _bcs_check(root, _bcs_items(*names), {"*": {"trx": []}})
        ev = evs[0] if evs else {}
        kept = [c["method"] for c in ev.get("cs_items") or []]
        one = len(_j.dumps({"method": names[0], "root": ".", "reason": "no-trx"}, ensure_ascii=False).encode("utf-8")) + 2
        check("S5 60 條 C# 綁定都證不出、整行超過 4096 位元組 → cs_items 從尾端丟(留下的是開頭那幾條)、記 cs_items_truncated: true、沒有另帶總條數的欄",
              _bcs_events_ok(evs, "unfilterable") and ev.get("cs_items_truncated") is True and 0 < len(kept) < 60 and kept == names[:len(kept)]
              and not [k for k in ev if "total" in k or "count" in k], f"{len(kept)} {sorted(ev)}")
        check("S5 同上:實際寫進帳的那一行(含 ts、commit)不超過 4096 位元組,而且再多留一條就會超過(二分找的是最多能留幾筆)",
              len(raw) == 1 and len(raw[0]) + 1 <= 4096 and len(raw[0]) + 1 + one + 40 > 4096, f"{[len(x) for x in raw]} one={one}")
        check("S5 同上:cs_reasons 的 no-trx 計 60(不受截斷影響)", ev.get("cs_reasons") == {".": {"no-trx": 60}}, str(ev.get("cs_reasons")))
        # 量長度要含寫帳時才補的 ts、commit 兩欄:換十二種名字長度(每種讓整行長度的餘數不同),每一種實際寫進帳的那一行都不得超過 4096
        sizes = []
        for pad in range(40, 52):
            _v, _evs, raw2, _log = _bcs_check(root, _bcs_items(*[f"Method_{i:02d}_" + "x" * pad for i in range(60)]), {"*": {"trx": []}})
            sizes.append(len(raw2[0]) + 1 if len(raw2) == 1 else -1)
        check("S5 十二種名字長度各 60 條證不出 → 每一種實際寫進帳的那一行(含 ts、commit)都不超過 4096 位元組(量的時候沒補這兩欄會有幾種超過)",
              all(0 < n <= 4096 for n in sizes), str(sizes))
        # r1 c3:100 個節點、300 條明細(共用一次整套跑):明細丟光也裝不下時先把節點截到 20 個,明細才留得住
        many = [it for i in range(100) for it in _bcs_items(*[f"M{i:03d}_{j}" for j in range(3)], node=f"Systems/很長的節點名字湊長度用_{i:03d}.md")]
        v, evs, raw, log = _bcs_check(root, many, {"*": {"trx": []}})
        ev = evs[0] if evs else {}
        check("r1 c3 100 個節點、300 條 C# 明細都證不出 → 實際寫進帳的那一行不超過 4096 位元組、nodes 截成 20 個(排序後的前 20)、cs_items 不是空的、"
              "記 cs_items_truncated、cs_reasons 照計 300",
              len(log) == 1 and len(raw) == 1 and len(raw[0]) + 1 <= 4096 and ev.get("nodes") == sorted({it[0] for it in many})[:20]
              and 0 < len(ev.get("cs_items") or []) < 300 and ev.get("cs_items_truncated") is True and ev.get("cs_reasons") == {".": {"no-trx": 300}},
              f"{[len(x) for x in raw]} nodes={len(ev.get('nodes') or [])} items={len(ev.get('cs_items') or [])}")
        few = [it for i in range(25) for it in _bcs_items(f"N{i:02d}", node=f"Systems/n{i:02d}.md")]
        v, evs, raw, log = _bcs_check(root, few, {"*": {"trx": []}})
        ev = evs[0] if evs else {}
        check("r1 c3 25 個節點、25 條明細、整行沒超過 4096 → 節點不截(25 個都在)、明細 25 條都在、沒有截斷旗標",
              len(raw) == 1 and len(raw[0]) + 1 <= 4096 and len(ev.get("nodes") or []) == 25 and len(ev.get("cs_items") or []) == 25 and "cs_items_truncated" not in ev,
              f"{[len(x) for x in raw]} {sorted(ev)}")
        led = root / "docs" / ".governance-log.jsonl"
        n0 = len(led.read_bytes().splitlines())
        big_nodes = [f"Systems/很長的節點名字湊長度用_{i:03d}.md" for i in range(100)]
        _bcs_inproc(root, lambda mm: mm._bound_tests_log(Path(root), "unfilterable", big_nodes, "證不出測試真的跑過,綠不可信", secs=1.0, calc_secs=0.1))
        plain = [_j.loads(x) for x in led.read_bytes().splitlines()[n0:]]
        check("r1 c3 沒有 cs_items 的事件(其他語言)行為不變:100 個節點照寫 100 個、沒有任何截斷旗標(整行超過 4096 也不截)",
              len(plain) == 1 and plain[0].get("nodes") == big_nodes and not [k for k in plain[0] if k.endswith("_truncated") or k.startswith("cs_")], str(plain)[:300])
        _bcs_set_cfg(root, _bcs_cfg())
        # 有可解析的結果檔而綁的那支一筆都沒有 → no-match
        v, evs, raw, _log = _bcs_check(root, _bcs_items("M5"), {"M5": {"trx": _bcs_e17("04-filter-nomatch")}})
        check("S5 工作十七 04 篩不到那型(兩份結果檔、各 0 筆、結束碼 0)→ 沒證據、cs_reasons 在 no-match 計 1、沒有 no-trx",
              v["status"] == "unfilterable" and evs and evs[0].get("cs_reasons") == {".": {"no-match": 1}}, f"{v.get('status')} {evs}")
        v, evs, raw, _log = _bcs_check(root, _bcs_items("M5"), {"M5": {"trx": [[["Ns.T", "Other", P]]]}})
        check("S5 結果檔有別支 Passed、沒有綁的那支 → 沒證據、cs_reasons 在 no-match 計 1", v["status"] == "unfilterable" and evs
              and evs[0].get("cs_reasons") == {".": {"no-match": 1}}, f"{v.get('status')} {evs}")
        # 紅與證不出混在同一次推送
        beh = {"M5": {"trx": [[["Ns.T", "M5", F]]]}, "M7": {"trx": []}}
        for adv, kind in ((False, "red-blocked"), (True, "red-advisory")):
            v, evs, raw, _log = _bcs_check(root, _bcs_items("M5", "M7"), beh, advisory=adv)
            ev = evs[0] if evs else {}
            check(f"S5 一條 C# 綁定結果檔記 Failed(結束碼 0)、另一條結果夾空的({'低風險' if adv else '高風險'})→ 記 {kind} 一筆、lang 是 csharp、"
                  "cs_items 兩條(reason 是 failed 與 no-trx、root 都是 .)、cs_reasons 只有 no-trx 計 1(紅的不進)",
                  v["status"] == "red" and _bcs_events_ok(evs, kind) and ev.get("lang") == "csharp"
                  and ev.get("cs_items") == [{"method": "M5", "root": ".", "reason": "failed"}, {"method": "M7", "root": ".", "reason": "no-trx"}]
                  and ev.get("cs_reasons") == {".": {"no-trx": 1}}, f"{v.get('status')} {evs}")
        # 逾時與結束碼非 0 的原因碼
        v, evs, raw, _log = _bcs_check(root, _bcs_items("M5", "M7"), {"M5": {"rc": 3, "trx": [[["Ns.T", "M5", P]]]}, "M7": {"sleep": 30}}, env={"LUMOS_TEST_TIMEOUT": "1"})
        check("S5 一條結束碼非 0、一條逾時 → cs_items 的 reason 是 exit-code 與 timeout,沒有 cs_reasons(沒有證不出的)",
              v["status"] == "red" and evs and [c["reason"] for c in evs[0].get("cs_items") or []] == ["exit-code", "timeout"] and "cs_reasons" not in evs[0], f"{evs}")
        # 靜態判紅(懸空)不進
        items = _bcs_items("Gone", status="dangling") + _bcs_items("M5")
        v, evs, raw, log = _bcs_check(root, items, {"M5": {"trx": [[["Ns.T", "M5", F]]]}})
        ev = evs[0] if evs else {}
        check("S5 一條綁定懸空(不跑)、另一條結果檔記 Failed → cs_items 只有 Failed 那條(reason 是 failed)、沒有懸空那條、沒有 cs_reasons;懸空那條沒被跑",
              v["status"] == "red" and len(v["red"]) == 2 and ev.get("cs_items") == [{"method": "M5", "root": ".", "reason": "failed"}] and "cs_reasons" not in ev
              and [e["m"] for e in log] == ["M5"], f"{v} {evs} {log}")
        v, evs, raw, log = _bcs_check(root, _bcs_items("Gone", status="dangling"), {})
        check("S5 只有靜態判紅的那批 C# 綁定 → 事件不寫 lang、也不寫別的 C# 欄位", v["status"] == "red" and evs
              and not [k for k in evs[0] if k == "lang" or k.startswith("cs_")], str(evs))
        # 全綠時這幾欄都不寫
        v, evs, raw, _log = _bcs_check(root, _bcs_items("M5"), {"M5": {"trx": [[["Ns.T", "M5", P]]]}})
        check("S5 對照:C# 綁定判綠 → green 事件沒有 lang 與 cs_ 開頭的欄", v["status"] == "green" and _bcs_events_ok(evs, "green")
              and not [k for k in evs[0] if k == "lang" or k.startswith("cs_")], f"{v.get('status')} {evs}")
        # 結果元組六個值、旁路字典只收 C# 證不出與判紅
        reasons = {}
        beh = {"M5": {"trx": [[["Ns.T", "M5", F]]]}, "M7": {"trx": [[["Ns.T", "M7", P]]]}}
        (res, rerr), _o, _e, _log = _bcs_inproc(root, lambda mm: mm._run_bound_tests(Path(root), _bcs_items("M5", "M7"), reasons=reasons), beh=beh)
        check("S5 綁 M5 的那條判紅、另一條綠:結果元組都是六個值;旁路字典只收判紅那條(記 failed),綠的不收",
              res is not None and all(len(r) == 6 for r in res) and [r[3] for r in res] == ["red", "green"]
              and reasons == {("Systems/Pay.md", "csharp-xunit", "M5"): "failed"}, f"{res} {reasons}")
        (rows, rerr), _o, _e, _log = _bcs_inproc(root, lambda mm: mm._spec_gate_judge_items(
            Path(root), [("S1", "csharp-xunit", "M5", "real"), ("S2", "csharp-xunit", "M7", "real")], lambda pl: "csharp-xunit", lambda pl: ["M5", "M7"]), beh=beh)
        check("S5 同一批經 _spec_gate_judge_items 跑:照六個值拆、不丟例外,一紅一綠", rows is not None and [r[3] for r in rows] == ["red", "green"], f"{rows} {rerr}")
        # ── 多個平台根、非 C# 的證不出 ──
        runner = f"{{python}} {root}/tests/run.py {{method}}"
        (root / "api").mkdir()
        (root / "web").mkdir()
        _bcs_set_cfg(root, {"default_platform": "api", "platforms": {
            "api": {"profile": "csharp-xunit", "root": "api", "run_cmd": runner},
            "web": {"profile": "csharp-xunit", "root": "web", "run_cmd": runner},
            "kt": {"profile": "kotlin-junit", "root": ".", "run_cmd": "echo ok {method}"}}})
        items = _bcs_items("M5", plat="api") + _bcs_items("M7", plat="web") + _bcs_items("ktCase", plat="kt", node="Systems/Kt.md")
        beh = {"M5": {"trx": []}, "M7": {"trx": [[]]}}
        (base / "home").mkdir()
        v, evs, raw, _log = _bcs_check(root, items, beh, env={"HOME": str(base / "home")})
        ev = evs[0] if evs else {}
        check("S5 兩個 C# 平台根 api 與 web 各一條證不出(前者結果夾空、後者篩選對不到)、另一條 Kotlin 綁定證不出 → cs_reasons 是 "
              "{'api': {'no-trx': 1}, 'web': {'no-match': 1}}", v["status"] == "unfilterable" and ev.get("cs_reasons") == {"api": {"no-trx": 1}, "web": {"no-match": 1}},
              f"{v} {evs}")
        check("S5 同上:Kotlin 那條不進 cs_reasons 與 cs_items、照舊在 nodes;回傳字典的 non_cs_unproven 為真、cs_reason_codes 是排序過的 C# 原因碼",
              [c["method"] for c in ev.get("cs_items") or []] == ["M5", "M7"] and [c["root"] for c in ev.get("cs_items") or []] == ["api", "web"]
              and "Systems/Kt.md" in (ev.get("nodes") or []) and v.get("non_cs_unproven") is True and v.get("cs_reason_codes") == ["no-match", "no-trx"], f"{v} {ev}")
        mixed = _bcs_items("M7", plat="web") + _bcs_items("ktCase", plat="kt", node="Systems/Kt.md")
        v, evs, raw, _log = _bcs_check(root, mixed, {"M7": {"trx": [[]]}}, env={"HOME": str(base / "home")})
        (_rcm, _om, errm, _log) = _bcs_inproc(root, lambda mm: mm.cmd_bound_tests("HEAD~1..HEAD", repo=str(root)), patch={"_bound_tests_check": lambda *a, **kw: v})
        (_x, clo, cle, _log) = _bcs_inproc(root, lambda mm: mm._cl_say_bound(v, {}, True))
        check("r1 t1 一條 C# 的 no-match 加一條 Kotlin 的證不出(沒有 no-trx)→ cs_reason_codes 只有 no-match、non_cs_unproven 為真,"
              "lumos bound-tests 與 code-loop check 都印「設定檔在 test.run_cmd」那句(非 C# 的那條要靠它)",
              v.get("status") == "unfilterable" and v.get("cs_reason_codes") == ["no-match"] and v.get("non_cs_unproven") is True
              and _BCS_GENERIC in errm and _BCS_GENERIC in clo + cle, f"{v}\n{errm}\n{clo}{cle}")
        # ── 平台根在 repo 外、repo 在符號連結底下 ──
        (base / "shared-tests").mkdir()
        _bcs_set_cfg(root, {"platforms": {"cs": {"profile": "csharp-xunit", "root": "../shared-tests", "run_cmd": runner}}})
        v, evs, raw, _log = _bcs_check(root, _bcs_items("M5", plat="cs"), {"M5": {"trx": []}})
        ev = evs[0] if evs else {}
        check("S5 平台設定 root 是 ../shared-tests(在 repo 外)→ 照樣記帳、不丟例外;cs_items.root 與 cs_reasons 的鍵都是設定裡的原字串",
              v["status"] == "unfilterable" and ev.get("cs_items") == [{"method": "M5", "root": "../shared-tests", "reason": "no-trx"}]
              and ev.get("cs_reasons") == {"../shared-tests": {"no-trx": 1}}, f"{v.get('status')} {evs}")
        check("S5 同上:帳裡那一行不出現本機的絕對路徑", bool(raw) and str(base.resolve()).encode() not in raw[-1] and str(base).encode() not in raw[-1], str(raw[-1:])[:300])
        _bcs_set_cfg(root, _bcs_cfg())
        link = base / "link"
        _os_mod.symlink(str(root), str(link))
        v, evs, raw, _log = _bcs_check(link, _bcs_items("M5"), {"M5": {"trx": []}})
        check("S5 repo 放在符號連結底下、平台根是 repo 根 → 照樣記帳、不丟例外,根寫成 .", v["status"] == "unfilterable" and evs
              and evs[0].get("cs_items") == [{"method": "M5", "root": ".", "reason": "no-trx"}] and evs[0].get("cs_reasons") == {".": {"no-trx": 1}}, f"{evs}")
        # ── S10:規格閘原樣回判定表的說明 ──
        (res, _o, _e, _log) = _bcs_inproc(root, lambda mm: mm._spec_gate_run_clauses(
            Path(root), {}, [("S1", "csharp-xunit", "M5", "real")], lambda pl: "csharp-xunit", lambda pl: ["M5"]), beh={"M5": {"trx": big}})
        verdicts, rows = res
        why = (verdicts.get("S1") or ("", "", ""))[1]
        line = next((ln for ln in _o.splitlines() if ln.startswith("[spec-gate] 跑: S1")), "")
        check("S10 規格閘條款綁一支 C# 測試、結果夾碰到單檔上限 → 那一行印弱證據,原因是判定表的說明原樣(以「結果檔:」開頭、收窄篩選的修法在前、含「結果檔超過上限」)",
              (verdicts.get("S1") or ("",))[0] == "weak" and why.startswith("結果檔:") and 0 <= why.find("收窄篩選") < why.find("結果檔超過上限")
              and "S1 弱證據(M5;結果檔:" in line, f"{verdicts} {line}")
        check("S10 同上:前面不另加「弱證據:」、不是「一支都沒跑到(匯入錯、檔名錯、環境缺?)」那句固定句", "弱證據:" not in why and "一支都沒跑到" not in why and "一支都沒跑到" not in line, why)
        v0 = m._spec_gate_verdict(None, False, "unproven", "", declared=1)
        check("S10 對照:其他語言的證不出(說明不以標記開頭)照舊回固定句", v0 == ("weak", "弱證據:一支都沒跑到(匯入錯、檔名錯、環境缺?)"), str(v0))
        check("S10 兩句 no-reader 整句常數(含標記、不帶變數)都在「環境沒跑起來」的集合裡;原本的那句還在",
              m._BOUND_CS_NO_READER_TQ in m._ENV_MISSING_WHYS and m._BOUND_CS_NO_READER_ROW in m._ENV_MISSING_WHYS
              and "環境沒跑起來(沒接裝置?)" in m._ENV_MISSING_WHYS
              and {spec["why"] for spec in m._ENV_MISSING_EVIDENCE.values()} <= m._ENV_MISSING_WHYS, str(sorted(m._ENV_MISSING_WHYS)))
        # ── S10:lumos bound-tests 擋下時修法依原因碼分(走真的波及計算)──
        ok_trx = {"M5": {"trx": [[["Ns.T", "M5", P]]]}, "M7": {"trx": [[["Ns.T", "M7", P]]]}}
        scen = (("no-reader(配套沒部署)", ok_trx, {"_secev_tq": lambda: None}, ["no-reader"]),
                ("no-reader(語言表沒有 C# 那一列)", ok_trx, {"_CHOICE_LANGS": _bcs_no_csharp(m)}, ["no-reader"]),
                ("no-match", {"M5": {"trx": [[["Ns.T", "Other", P]]]}, "M7": {"trx": [[["Ns.T", "M7", P]]]}}, None, ["no-match"]),
                ("no-trx", {"M5": {"trx": []}, "M7": {"trx": [[["Ns.T", "M7", P]]]}}, None, ["no-trx"]))
        seen = {}
        for label, beh, patch, codes in scen:
            (rc, out, _e, _log) = _bcs_inproc(root, lambda mm: mm.cmd_bound_tests("HEAD~1..HEAD", repo=str(root), as_json=True), beh=beh, patch=patch)
            v = _j.loads(out.strip().splitlines()[-1]) if out.strip() else {}
            (rc2, _o2, err, _log) = _bcs_inproc(root, lambda mm: mm.cmd_bound_tests("HEAD~1..HEAD", repo=str(root)), beh=beh, patch=patch)
            (_x, clo, cle, _log) = _bcs_inproc(root, lambda mm, v=v: mm._cl_say_bound(v, {}, True))
            seen[label] = (v, err, clo + cle)
            check(f"S10 lumos bound-tests 擋下一條 C# 綁定、原因碼 {label} → 回 1、狀態 unfilterable、cs_reason_codes 是 {codes}、non_cs_unproven 是假",
                  rc == 1 and rc2 == 1 and v.get("status") == "unfilterable" and v.get("cs_reason_codes") == codes and v.get("non_cs_unproven") is False, f"rc={rc},{rc2} {v}")
        v, err, cl = seen["no-reader(配套沒部署)"]
        check("S10 第一次(配套沒部署):說明教 `lumos update`、含「結果檔讀取配套沒部署」;lumos bound-tests 與 code-loop check 都不印「設定檔在 test.run_cmd」那句",
              "lumos update" in err and "結果檔讀取配套沒部署" in err and _BCS_GENERIC not in err and "lumos update" in cl and _BCS_GENERIC not in cl, err + cl)
        v, err, cl = seen["no-reader(語言表沒有 C# 那一列)"]
        check("S10 第二次(語言表沒有 C# 那一列):說明講要跟選擇點那批一起退、不教 `lumos update`;兩處都不印通用那句",
              "語言表沒有 C# 那一列" in err and "一起退" in err and "lumos update" not in err and _BCS_GENERIC not in err and _BCS_GENERIC not in cl, err + cl)
        v, err, cl = seen["no-match"]
        r = v.get("reason") or ""
        check("S10 第三次(no-match):教核對綁定名、再接帶括號那句固定句、另帶「結果檔不完整或測試主機當掉」與「或結果夾裡的檔不是 VSTest 結果檔」;兩處都不印通用那句",
              0 <= r.find("核對綁定名") < r.find(_BCS_BRACKET) < r.find("結果檔不完整或測試主機當掉") and "或結果夾裡的檔不是 VSTest 結果檔" in r
              and "核對綁定名" in err and _BCS_GENERIC not in err and _BCS_GENERIC not in cl, r + err)
        check("S10 同上:修法排在原因前面(原因是「綁定的測試沒有被執行」那句),說明後面接 (節點 [方法])",
              0 <= r.find("核對綁定名") < r.find("綁定的測試沒有被執行") and r.rstrip().endswith("(Systems/Pay.md [M5])"), r)
        v, err, cl = seen["no-trx"]
        r = v.get("reason") or ""
        check("S10 第四次(no-trx):教拿掉自帶的 --logger、--results-directory、另帶「測試在容器或遠端跑」與「結果檔不完整或測試主機當掉」,修法排在原因(沒有讀到任何測試結果)前面",
              0 <= r.find("拿掉") < r.find("沒有讀到任何測試結果") and "`--logger`、`--results-directory`" in r[:r.find("沒有讀到任何測試結果")]
              and "容器或遠端" in r and "結果檔不完整或測試主機當掉" in r, r)
        check("S10 第四次:lumos bound-tests 與 code-loop check 都印「設定檔在 test.run_cmd」那句", _BCS_GENERIC in err and _BCS_GENERIC in cl, err + cl)
        # ── S10:巢狀過深、寫到一半、主機當掉而結束碼被吞 ──
        deep = "<TestRun>" + "<a>" * 80 + "</a>" * 80 + "</TestRun>"
        check("S10 前置:自造的巢狀 80 層超過讀結果檔的深度上限", m._secev_tq().JUNIT_MAX_DEPTH < 80, str(m._secev_tq().JUNIT_MAX_DEPTH))
        v = _bcs_one(root, "M5", [{"raw": deep}, [["Ns.T", "Other", P]]])
        check("S10 一份結果檔巢狀深度超過上限(綁的那支在別份可讀的結果檔裡沒有)→ 沒證據、原因碼 over-limit,說明講「結果檔結構異常(巢狀過深)」、不教收窄篩選",
              v[:2] == ("unproven", "over-limit") and "結果檔結構異常(巢狀過深)" in v[2] and "收窄篩選" not in v[2], str(v))
        v = _bcs_one(root, "M5", [{"raw": '<?xml version="1.0" encoding="utf-8"?>\n<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010"><Results><UnitTestRes'}])
        check("S10 結果夾裡只有一份寫到一半的結果檔(解析失敗)→ 沒證據、原因碼 no-trx,說明含「結果檔不完整或測試主機當掉」、也教拿掉 --logger",
              v[:2] == ("unproven", "no-trx") and "結果檔不完整或測試主機當掉" in v[2] and "`--logger`" in v[2], str(v))
        v = _bcs_one(root, "M5", _bcs_e17("07-stackoverflow-filter"))
        check("S10 工作十七 07-stackoverflow-filter 那型(兩份零筆、一份總結失敗)而指令吞掉結束碼 → 沒證據、原因碼 no-match,說明含「結果檔不完整或測試主機當掉」",
              v[:2] == ("unproven", "no-match") and "結果檔不完整或測試主機當掉" in v[2], str(v))
    finally:
        _ck_cleanup(base)
    _bcs_fix_check_case()
    _bcs_push_escape_case()


def _bcs_fix_check_case():
    """[S10] 修正關卡在隔離工作樹裡跑,受波及合約測試那一項擋下一條 C# 綁定(no-trx)、節點名 30 字:沒過的那行(截成 200 字)看得到修法;
    C# 指令帶 TreatNoTestsAsError=true 的提醒併進修正關卡印的備註。"""
    import json as _j
    node = "上限規則的合約節點名字要湊滿三十個字所以寫得很長很長很長喔喔"
    assert len(node) == 30, len(node)
    root, v, base, _head = _fc_env()
    try:
        _fs_write(root, "cs_run.py", "print('Passed!  - Failed: 0, Passed: 1')\n")
        _fs_write(root, "cs/Cap.Tests/CapTests.cs", "using Xunit;\n\npublic class CapTests\n{\n    [Fact]\n    public void Cap_IsFive() { }\n}\n")
        _fs_write(root, ".lumos/config.json", _j.dumps({"default_platform": "py", "platforms": {
            "py": {"profile": "python", "root": ".", "run_cmd": "python3 run.py -k {method}"},
            "cs": {"profile": "csharp-xunit", "root": ".", "run_cmd": "python3 cs_run.py {method} -- RunConfiguration.TreatNoTestsAsError=true"}}}))
        _fs_write(v, f"Systems/{node}.md", "---\ntype: system\nstatus: doing\nsummary: |-\n"
                  "  KEY:★INVARIANT★ clamp 上限恆為 5 [test:cs:Cap_IsFive] [audit:x/2026-10-02]\n  DEP:`prod.py`\n---\n# 上限\n主邏輯在 `prod.py`。\n")
        _fc_git(root, "add", "-A")
        _fc_git(root, "commit", "-qm", "cs contract")
        _fc_ledger(root, v)
        _fc_record(root, base, [_fc_group()])
        r = _fc_check(root, v)
        line = next((ln for ln in r.stdout.splitlines() if "[bound-tests]" in ln), "")
        body = line.split("unfilterable:", 1)[-1]
        check("S10 修正關卡第 5 項擋下一條 C# 綁定(no-trx、節點名 30 字)→ 回 1,沒過的那行(說明截成 200 字)含 no-trx 的修法(拿掉自帶的 --logger、--results-directory)",
              r.returncode == 1 and "unfilterable:" in line and len(body) <= 200 and "拿掉" in body and "`--logger`、`--results-directory`" in body,
              f"rc={r.returncode} {line!r}\n{r.stdout[-600:]}\n{r.stderr[-300:]}")
        check("S8 修正關卡把「提醒:」那一行併進自己印的備註", any(ln.strip().startswith("· 提醒:") and "TreatNoTestsAsError" in ln for ln in r.stdout.splitlines()), r.stdout[-800:])
    finally:
        _ck_cleanup(root)


def _bcs_push_escape_case():
    """[S10] 推送前規格閘重跑風險低計劃留痕裡的 C# 測試:no-reader 的兩種(配套載不到、語言表沒有 C# 那一列)照擋、不自動記逃逸;no-match 照擋、自動記逃逸。"""
    import json as _j
    P = _BCS_P
    base = Path(tempfile.mkdtemp(prefix="gctl-bcspush-"))
    d = base / "repo"
    d.mkdir()
    try:
        subprocess.run(["git", "init", "-q", str(d)])
        _fs_write(d, "tests/run.py", _BCS_RUNNER)
        _fs_write(d, ".gitignore", "tests/beh.json\n")
        _fs_write(d, "src/Fee.Tests/FeeTests.cs", "using Xunit;\n\npublic class FeeTests\n{\n    [Fact]\n    public void Fee_IsTenPercent() { }\n}\n")
        _bcs_set_cfg(d, _bcs_cfg())
        kg = d / "docs" / "x-knowledge"
        (kg / "Projects").mkdir(parents=True)
        _fs_write(d, "docs/.governance-log.jsonl", _RB_LEDGER0 + "\n")
        _sg_commit(d, "base")
        _sg_plan2(kg, "甲", ["- [S1] 結帳應收一成服務費 [test:Fee_IsTenPercent]"])
        # 前置的紅要是「測試真的跑了、失敗」(結果檔有一筆 Failed):只回結束碼 1、不寫結果檔是測試指令沒跑起來,規格閘判弱證據、不留痕
        # (Issues/測試指令跑不起來被規格閘當成紅)
        _fs_write(d, "tests/beh.json", _j.dumps({"Fee_IsTenPercent": {"rc": 1, "out": "Failed!  - Failed: 1, Passed: 0",
                                                                      "trx": [[["Ns.FeeTests", "Fee_IsTenPercent", _BCS_F]]]}}))
        saved = {k: _os_mod.environ.pop(k, None) for k in ("BCS_BEH", "BCS_LOG")}
        try:
            r = run(kg, "spec-gate", "Projects/甲_計劃")
        finally:
            _os_mod.environ.update({k: val for k, val in saved.items() if val is not None})
        check("S10 ★前置★ 實作前那支 C# 測試是紅的:規格閘放行並留痕", r.returncode == 0 and len(_sg_records(kg)) == 1, r.stdout[-600:] + r.stderr[-300:])
        _sg_commit(d, "plan")
        first = subprocess.run(["git", "-C", str(d), "rev-list", "--max-parents=0", "HEAD"], capture_output=True, text=True).stdout.strip()
        esc = d / "docs" / ".escape-log.jsonl"

        def n_esc():
            return len(esc.read_text(encoding="utf-8").splitlines()) if esc.exists() else 0

        def push(beh, patch=None):
            mm = _load_lumos_inproc()
            rc, out, err, _log = _bcs_inproc(d, lambda m: m._spec_gate_push_check(m.Env(kg), f"{first}..HEAD", repo=str(d)), beh=beh, patch=patch)
            return rc, out + err, mm
        good = {"Fee_IsTenPercent": {"trx": [[["Ns.FeeTests", "Fee_IsTenPercent", P]]]}}
        rc, text, mm = push(good)
        check("S10 ★前置★ 結果檔裡綁的那支 Passed → 推送前規格閘放行", rc == 0, text[-600:])
        n0 = n_esc()
        rc, text, mm = push(good, patch={"_secev_tq": lambda: None})
        check("S10 推送前規格閘、原因碼 no-reader(配套載不到)→ 照擋、說明含「結果檔讀取配套沒部署」、不自動記逃逸",
              rc == 1 and "結果檔讀取配套沒部署" in text and n_esc() == n0, f"rc={rc} esc={n_esc()}/{n0} {text[-600:]}")
        rc, text, mm = push(good, patch={"_CHOICE_LANGS": _bcs_no_csharp(mm)})
        check("S10 推送前規格閘、原因碼 no-reader(語言表沒有 C# 那一列)→ 照擋、說明含「語言表沒有 C# 那一列」、不自動記逃逸",
              rc == 1 and "語言表沒有 C# 那一列" in text and n_esc() == n0, f"rc={rc} esc={n_esc()}/{n0} {text[-600:]}")
        rc, text, mm = push({"Fee_IsTenPercent": {"trx": [[["Ns.FeeTests", "Other", P]]]}})
        check("S10 推送前規格閘、原因碼 no-match → 照擋、自動記逃逸(多一筆)", rc == 1 and "核對綁定名" in text and n_esc() == n0 + 1, f"rc={rc} esc={n_esc()}/{n0} {text[-600:]}")
    finally:
        _ck_cleanup(base)


def t_bound_tests_cs_result_dir_per_run():
    """[CSharp綁定測試讀結果檔 S6] 綁定測試閘跑 C# 綁定時「建結果夾、填環境變數、跑、讀、刪」走跟選擇點那批共用的 _cs_trx_run(差異只在參數);
    每個工作自己的結果夾(前綴 _BOUND_CS_RESULT_PREFIX),跑完、逾時、丟例外都刪,刪不掉不丟例外也不蓋掉判定;共用同一條指令的綁定只跑一次、只讀一次;
    結束碼非 0 或逾時不讀;同時跑時子程序經 started 登記、一支出錯另一支被收掉;超過一天的同前綴殘骸在下一次有 C# 綁定要跑時被收掉。
    判準來源:計劃〈預期值表〉S6 七列。
    應抓到的錯:兩邊各寫一份跑法、started 沒傳(留孤兒)或 None 也傳(選擇點的替身炸掉)、結果夾沒刪、刪夾的例外蓋掉判定、每條綁定各讀一次、非 0 也讀、
    沒有 C# 綁定也清、清到別的前綴或一天內的夾。"""
    import inspect
    import time as _t
    P = _BCS_P
    m = _load_lumos_inproc()
    tmp_root = _os_mod.path.realpath(tempfile.gettempdir())
    prefix = m._BOUND_CS_RESULT_PREFIX
    root = _bcs_repo(tests=("M5", "M7"))
    base = root.parent
    made = []
    try:
        others = [p for p in ("lumos-trx-", "lumos-fixcheck-", "lumos-ckshard-", "lumos-wt-", "lumos-kill-", "lumos-lint-", "lumos-choice-") if p != prefix]
        check("S6 結果夾前綴是具名常數,不是別的既有前綴的開頭、也不以別的既有前綴開頭",
              isinstance(prefix, str) and prefix.startswith("lumos-") and prefix.endswith("-") and not any(p.startswith(prefix) or prefix.startswith(p) for p in others), prefix)
        # ── 兩邊都經同一支 _cs_trx_run,差異只在參數 ──
        real_trx, real_kr, calls, krs = m._cs_trx_run, m._kill_run, [], []

        def trx_spy(*a, **kw):
            calls.append((a, kw))
            return real_trx(*a, **kw)

        def kr_spy(cmd, cwd, timeout, *a, **kw):
            d = (kw.get("extra_env") or {}).get("VSTestResultsDirectory")
            krs.append({"keep_re": kw.get("keep_re"), "dir": d, "dir_ok": bool(d and _os_mod.path.isdir(d)), "kw": sorted(kw), "env": dict(kw.get("extra_env") or {})})
            return real_kr(cmd, cwd, timeout, *a, **kw)
        ok5 = {"M5": {"trx": [[["Ns.T", "M5", P]]]}, "M7": {"trx": [[["Ns.T", "M7", P]]]}}
        got, _why, log = _bcs_run(root, ok5, ["M5"], patch={"_cs_trx_run": trx_spy, "_kill_run": kr_spy})
        scratch = base / "scratch"
        scratch.mkdir()
        (res2, _o, _e, _log) = _bcs_inproc(root, lambda mm: mm._ChoiceCsRun(mm._CHOICE_LANGS["csharp"], None, str(scratch), None).run(
            f"{sys.executable} tests/run.py M5", str(root), 60.0), beh=ok5, patch={"_cs_trx_run": trx_spy, "_kill_run": kr_spy})
        check("S6 綁定測試閘跑一次、選擇點那批 _ChoiceCsRun.run 跑一次 → 共用的 _cs_trx_run 被叫兩次(兩邊都經它)", len(calls) == 2 and len(krs) == 2, f"{len(calls)} {len(krs)}")
        if len(krs) == 2:
            bt, ck = krs
            check("S6 綁定測試閘那次:keep_re 是跑過證據 C# 那一列的樣式、帶 started、結果夾在系統暫存區、前綴是 _BOUND_CS_RESULT_PREFIX、跑的當下存在、跑完不在",
                  bt["keep_re"] == r"Passed:\s*[1-9]" and "started" in bt["kw"] and bt["dir_ok"] and _os_mod.path.basename(bt["dir"]).startswith(prefix)
                  and _os_mod.path.dirname(_os_mod.path.realpath(bt["dir"])) == tmp_root and not _os_mod.path.exists(bt["dir"]), str(bt))
            check("S6 選擇點那次:keep_re 是語言表那一列的、不帶 started、結果夾在給的上層資料夾底下、前綴 lumos-trx-、跑完不在",
                  ck["keep_re"] == m._CHOICE_LANGS["csharp"]["keep_re"] and "started" not in ck["kw"] and ck["dir_ok"]
                  and _os_mod.path.basename(ck["dir"]).startswith("lumos-trx-") and _os_mod.path.realpath(_os_mod.path.dirname(ck["dir"])) == _os_mod.path.realpath(str(scratch))
                  and not _os_mod.path.exists(ck["dir"]), str(ck))
            fixed = {k: v for k, v in m._CHOICE_LANGS["csharp"]["run_env"].items() if v is not None}
            check("S6 兩邊帶的環境變數都是語言表那一列的 run_env(固定值照抄、值是空的那個填成結果夾)",
                  {k: ck["env"].get(k) for k in fixed} == fixed and all(x["env"].get("VSTestResultsDirectory") == x["dir"] for x in krs)
                  and sorted(ck["env"]) == sorted(m._CHOICE_LANGS["csharp"]["run_env"]), str([x["env"] for x in krs]))
            five = {k: v for k, v in fixed.items() if k != "DOTNET_GCHeapHardLimit"}
            check("r1 c1 合約測試閘那次不帶記憶體上限 DOTNET_GCHeapHardLimit(那是替選擇點跑壞法設的),其他五個都帶;選擇點那次照舊六個",
                  "DOTNET_GCHeapHardLimit" not in bt["env"] and sorted(bt["env"]) == sorted([*five, "VSTestResultsDirectory"]) and {k: bt["env"][k] for k in five} == five
                  and len(five) == 4 and "DOTNET_GCHeapHardLimit" in ck["env"] and len(ck["env"]) == 6, f"{bt['env']} {ck['env']}")
        check("S6 綁定測試閘那次判綠、假指令看到的結果夾存在且五個固定值都帶到;選擇點那次也讀到結果(1 份、1 筆)",
              got["M5"][0] == "green" and len(log) == 1 and log[0]["dir_ok"] and log[0]["env"] == {**_CSR_FIXED, "DOTNET_GCHeapHardLimit": None}
              and res2[4] is not None and res2[4]["files"] == 1 and len(res2[4]["rows"]) == 1, f"{got} {log} {res2}")
        _g, _w, ulog = _bcs_run(root, ok5, ["M5"], env={"DOTNET_GCHeapHardLimit": "200000000"})
        check("r1 c1 使用者環境本來就設了 DOTNET_GCHeapHardLimit → 合約測試閘的子程序看到的是使用者的值(工具不帶、也不拿掉)",
              len(ulog) == 1 and ulog[0]["env"].get("DOTNET_GCHeapHardLimit") == "200000000", str(ulog))
        check("S6 結構:_ChoiceCsRun.run 與 _run_bound_tests 自己都不建結果夾(沒有第二份 mkdtemp),都呼叫 _cs_trx_run",
              "mkdtemp" not in inspect.getsource(m._ChoiceCsRun.run) and "mkdtemp" not in inspect.getsource(m._run_bound_tests)
              and "_cs_trx_run(" in inspect.getsource(m._ChoiceCsRun.run) and "_cs_trx_run(" in inspect.getsource(m._run_bound_tests), "")
        # ── started 為 None 不傳、上層目錄不存在退回系統暫存區 ──
        seen = []

        def bare_kr(cmd, cwd, timeout, keep_re=None, extra_env=None):   # 選擇點那批既有測試的替身:沒有 started 這個參數
            seen.append(extra_env["VSTestResultsDirectory"])
            return (0, "ok", 0.1, False)
        row = m._CHOICE_LANGS["csharp"]
        (r1, _o, _e, _log) = _bcs_inproc(root, lambda mm: mm._cs_trx_run("x", str(root), 5.0, None, row, "lumos-trx-", None, started=None), patch={"_kill_run": bare_kr})
        (r2, _o, _e, _log) = _bcs_inproc(root, lambda mm: mm._cs_trx_run("x", str(root), 5.0, None, row, "lumos-trx-", str(base / "no-such-dir")), patch={"_kill_run": bare_kr})
        check("S6 started 為 None 時不傳給 _kill_run(替身沒有這個參數也不炸),回傳是 _kill_run 的四個值加解析結果",
              len(seen) == 2 and r1[:4] == (0, "ok", 0.1, False) and isinstance(r1[4], dict), f"{seen} {r1}")
        check("S6 上層目錄給一個不存在的路徑 → 結果夾建在系統暫存區、不丟例外",
              len(seen) == 2 and _os_mod.path.dirname(_os_mod.path.realpath(seen[1])) == tmp_root and r2[:4] == (0, "ok", 0.1, False), f"{seen} {r2}")
        to_reads = []

        def to_kr(cmd, cwd, timeout, keep_re=None, extra_env=None):   # 逾時那次(離開碼剛好是 0):結果夾裡就算有檔也不讀
            return (0, "", 5.0, True)
        (r3, _o, _e, _log) = _bcs_inproc(root, lambda mm: mm._cs_trx_run("x", str(root), 5.0, None, row, "lumos-trx-", None, read=True, read_nonzero=True),
                                         patch={"_kill_run": to_kr, "_choice_trx_read": lambda d: to_reads.append(d) or {"files": 1}})
        check("S6 逾時那次一律不讀(read 與 read_nonzero 都為真也一樣):回傳的解析結果是 None、_choice_trx_read 沒被呼叫", r3[3] is True and r3[4] is None and not to_reads, f"{r3} {to_reads}")
        # ── 兩條綁定共用同一個整套跑指令:只跑一次、同一個結果夾、只讀一次 ──
        real_read, reads = m._choice_trx_read, []

        def read_spy(d):
            reads.append(str(d))
            return real_read(d)
        _bcs_set_cfg(root, _bcs_cfg("{python} tests/run.py"))
        got, _why, log = _bcs_run(root, {"*": {"trx": [[["Ns.T", "M5", P], ["Ns.T", "M7", P]]]}}, ["M5", "M7"], patch={"_choice_trx_read": read_spy})
        check("S6 兩條綁定共用同一個整套跑指令、結束碼 0 → 假指令只被叫 1 次(同一個結果夾)、_choice_trx_read 只呼叫 1 次、兩條都拿到同一份解析結果(都綠)",
              len(log) == 1 and len(reads) == 1 and reads[0] == log[0]["dir"] and got["M5"][0] == got["M7"][0] == "green", f"{log} {reads} {got}")
        _bcs_set_cfg(root, _bcs_cfg())
        # ── 逾時、丟例外、結束碼 1:結果夾都刪;逾時與結束碼 1 不讀、照舊判紅 ──
        reads.clear()
        got, why, log = _bcs_run(root, {"M5": {"sleep": 30, "trx": [[["Ns.T", "M5", P]]]}}, ["M5"], env={"LUMOS_TEST_TIMEOUT": "1"}, patch={"_choice_trx_read": read_spy})
        check("S6 一條綁定的工作逾時 → 判紅(超時)、不呼叫 _choice_trx_read、結果夾被刪",
              got["M5"][0] == "red" and "超時" in got["M5"][1] and why.get("M5") == "timeout" and not reads and len(log) == 1 and not _os_mod.path.exists(log[0]["dir"]),
              f"{got} {why} {reads} {log}")
        got, why, log = _bcs_run(root, {"M5": {"rc": 1, "trx": [[["Ns.T", "M5", P]]]}}, ["M5"], patch={"_choice_trx_read": read_spy})
        check("S6 結束碼 1(結果檔裡綁的那支 Passed)→ 照舊判紅、不呼叫 _choice_trx_read、結果夾被刪",
              got["M5"][0] == "red" and got["M5"][1].startswith("rc=1") and why.get("M5") == "exit-code" and not reads and not _os_mod.path.exists(log[0]["dir"]),
              f"{got} {why} {reads} {log}")
        boom = []

        def boom_kr(cmd, cwd, timeout, *a, **kw):
            boom.append(kw["extra_env"]["VSTestResultsDirectory"])
            raise RuntimeError("boom")
        try:
            _bcs_run(root, {}, ["M5"], patch={"_kill_run": boom_kr})
            raised = None
        except RuntimeError as ex:
            raised = str(ex)
        check("S6 跑的那一步丟例外 → 例外照樣往外丟、結果夾被刪", raised == "boom" and len(boom) == 1 and not _os_mod.path.exists(boom[0]), f"{raised} {boom}")
        # ── 刪結果夾丟 OSError(夾裡留一個刪不掉的子夾):判綠照舊、不丟例外 ──
        got, _why, log = _bcs_run(root, {"M5": {"trx": [[["Ns.T", "M5", P]]], "lock": True}}, ["M5"])
        left = log[0]["dir"] if log else ""
        made.append(left)
        check("S6 結果夾刪不掉(夾裡留一個刪不掉的子夾)、結束碼 0、綁的那支 Passed → 判綠照舊、不丟例外;刪不掉的夾留在暫存區",
              got["M5"][0] == "green" and bool(left) and _os_mod.path.isdir(_os_mod.path.join(left, "locked")), f"{got} {left}")
        # ── 殘骸清理:超過一天、同前綴的被收;一天內的、別的前綴的不碰;這次沒有 C# 綁定要跑時不清 ──
        old = _t.time() - 2 * 86400
        stale, fresh = tempfile.mkdtemp(prefix=prefix), tempfile.mkdtemp(prefix=prefix)
        other = tempfile.mkdtemp(prefix="gctl-bcs-other-")
        made.extend([stale, fresh, other])
        for d in (stale, other):
            Path(d, "r.trx").write_text("<TestRun />", encoding="utf-8")
            _os_mod.utime(d, (old, old))
        check("S6 前置:殘骸夾的修改時間超過清理時限(一天)", _t.time() - _os_mod.stat(stale).st_mtime > m._ISOLATED_WT_STALE_SEC, str(m._ISOLATED_WT_STALE_SEC))
        _fs_write(root, "tests/test_py.py", "def t_py_ok():\n    pass\n")
        _bcs_set_cfg(root, {"test_profile": "python", "test": {"run_cmd": "echo '1 passed in 0.01s' {method}"}})
        got, _why, _log = _bcs_run(root, {}, ["t_py_ok"], plat="python")
        check("S6 這次沒有 C# 綁定要跑(Python 平台)→ 不清:超過一天的同前綴殘骸還在", got["t_py_ok"][0] == "green" and _os_mod.path.isdir(stale), f"{got}")
        _bcs_set_cfg(root, _bcs_cfg())
        got, _why, _log = _bcs_run(root, ok5, ["M5"])
        check("S6 跑一次有 C# 綁定的綁定測試 → 開頭把超過一天的同前綴殘骸夾刪掉;不碰一天內的同前綴夾、不碰別的前綴",
              got["M5"][0] == "green" and not _os_mod.path.exists(stale) and _os_mod.path.isdir(fresh) and _os_mod.path.isdir(other), f"{got}")
        sweeps = []
        real_sweep = m._isolated_worktree_sweep
        _bcs_run(root, ok5, ["M5", "M7"], patch={"_isolated_worktree_sweep": lambda repo, pre: (sweeps.append(pre), real_sweep(repo, pre))[1]})
        check("S6 一次跑兩條 C# 綁定 → 殘骸清理只呼叫一次、帶的是 _BOUND_CS_RESULT_PREFIX", sweeps == [prefix], str(sweeps))
        check("S6 不擴充 _lint_new_clean_stale(它的原始碼不提這個前綴常數)", "_BOUND_CS_RESULT_PREFIX" not in inspect.getsource(m._lint_new_clean_stale), "")
    finally:
        for d in made:
            if d and _os_mod.path.isdir(_os_mod.path.join(d, "locked")):
                _os_mod.chmod(_os_mod.path.join(d, "locked"), 0o700)
            if d:
                _ksp_sh.rmtree(d, ignore_errors=True)
        _ck_cleanup(base)
    _bcs_parallel_reap_case()


def _bcs_parallel_reap_case():
    """[S6] bound_tests.parallel 設 2、兩條 C# 綁定各自一條指令,其中一支開跑後丟例外 → 另一支的 dotnet 程序群組經 _BtProcs 被收掉、不留孤兒
    (C# 那條路要把 started 傳給 _kill_run;借 t_bound_tests_parallel_error_stops_fast 的假專案與探針,平台 profile 換成 csharp-xunit)。"""
    import json as _j
    import time as _t
    d = Path(tempfile.mkdtemp(prefix="gctl-bcspar-"))
    try:
        cmd = "{python} run.py {method}"
        _bt_parallel_fixture(d, 2, {"default_platform": "good", "platforms": {
            "good": {"profile": "csharp-xunit", "root": ".", "run_cmd": cmd},
            "bad": {"profile": "csharp-xunit", "root": "no-such-dir", "run_cmd": cmd}}}, slow=60)
        sp = d / "spawned"
        sp.mkdir()
        items = [["A", "good", "t_slow0", "real"], ["A", "bad", "t_g0", "real"], ["A", "good", "t_slow1", "real"]]
        t0 = _t.time()
        r = subprocess.run([sys.executable, "-c", _bt_spawn_probe(), str(Path(GRAPHCTL).resolve()), str(d), _j.dumps(items), str(sp), _j.dumps({"t_g0": [0.3, 0]})],
                           capture_output=True, text=True, timeout=120)
        took = _t.time() - t0
        check("S6 同時跑(parallel 2)兩條 C# 綁定、其中一支開程序就丟例外 → 例外照樣往外丟", "RAISED" in r.stdout, r.stdout[-300:] + r.stderr[-300:])
        check("S6 同上前置:出錯前確實有慢的那支開出程序", len(list(sp.iterdir())) >= 1, sorted(x.name for x in sp.iterdir()))
        deadline = _t.time() + 2
        while (_bt_alive_pids(d) or _bt_groups_alive(sp)) and _t.time() < deadline:
            _t.sleep(0.1)
        check(f"S6 同上:另一支的程序群組被收掉、不留孤兒(整個程式 25 秒內結束,實際 {took:.1f} 秒;慢的那支要 60 秒)",
              # wall-ok 逾時 正常10 壞了60:沒有編譯快取時光載入主程式就要九秒多(有快取不到 1 秒);慢的那支睡 60 秒
              took < 25 and not _bt_alive_pids(d) and not _bt_groups_alive(sp), (took, _bt_alive_pids(d), _bt_groups_alive(sp)))
    finally:
        _bt_kill_pids(d)
        if (d / "spawned").is_dir():
            _bt_kill_groups(d / "spawned")
        _ksp_sh.rmtree(d, ignore_errors=True)


def t_bound_tests_cs_no_reader():
    """[CSharp綁定測試讀結果檔 S7] 讀取配套載不到、或語言表取不到 C# 那一列而平台 profile 在 _BOUND_CS_PROFILES 裡:進工作迴圈前判一次,工作不讀結果夾、
    判沒證據、原因碼 no-reader(不是 no-trx)、說明是本篇的兩句常數、不丟例外;_ran_evidence_check 對 C# 只留防呆、不看主控台文字;取列只有 _cs_lang_row 一處。
    判準來源:計劃〈預期值表〉S7 六列。
    應抓到的錯:配套不在時照讀(回空、記成 no-trx)、配套檢查放進工作裡(並行重載)、語言表拿掉那一列時丟例外或退回看 Passed: 判綠、非 C# 平台被連帶改掉。"""
    import threading
    P = _BCS_P
    m = _load_lumos_inproc()
    readable = {"M5": {"trx": [[["Ns.T", "M5", P]]]}, "M7": {"trx": [[["Ns.T", "M7", P]]]}}
    root = _bcs_repo(tests=("M5", "M7"))
    try:
        # ── 配套載不到 ──
        reads, tq_calls = [], []
        real_read = m._choice_trx_read

        def read_spy(d):
            reads.append(str(d))
            return real_read(d)

        def no_tq():
            tq_calls.append(threading.current_thread() is threading.main_thread())
        v, evs, _raw, log = _bcs_check(root, _bcs_items("M5"), readable, patch={"_secev_tq": no_tq, "_choice_trx_read": read_spy})
        r = v.get("reason") or ""
        check("S7 配套載不到(_secev_tq 回 None)、結果夾裡放一份可讀的結果檔 → 判沒證據、不讀結果夾(_choice_trx_read 沒被呼叫)、假指令照樣真跑一次",
              v["status"] == "unfilterable" and not reads and len(log) == 1, f"{v} {reads} {len(log)}")
        check("S7 同上:說明含「結果檔讀取配套沒部署」與 `lumos update`;頂層 cs_reasons 的 no-reader 計 1、沒有 no-trx",
              "結果檔讀取配套沒部署" in r and "lumos update" in r and evs and evs[0].get("cs_reasons") == {".": {"no-reader": 1}}, f"{r} {evs}")
        got, why, log = _bcs_run(root, {"M5": {"rc": 2, "out": "boom"}}, ["M5"], patch={"_secev_tq": no_tq})
        check("S7 配套載不到而結束碼非 0 → 照舊判紅(不是 no-reader)", got["M5"][0] == "red" and why.get("M5") == "exit-code", f"{got} {why}")
        tq_calls.clear()
        _bcs_set_cfg(root, _bcs_cfg(bound_tests={"parallel": 2}))
        got, why, log = _bcs_run(root, readable, ["M5", "M7"], patch={"_secev_tq": no_tq})
        check("S7 配套載不到、parallel 設 2、兩條 C# 綁定各一條指令 → _secev_tq 只在進入工作迴圈前呼叫一次(主執行緒),工作執行緒裡不呼叫;兩條都記 no-reader",
              tq_calls == [True] and len(log) == 2 and why == {"M5": "no-reader", "M7": "no-reader"} and got["M5"][0] == got["M7"][0] == "unproven", f"{tq_calls} {why} {got}")
        # 配套在:工作執行緒裡不重載配套(前置檢查已先載入)
        loads = []
        real_load = m._test_quality_load_bundle
        got, why, log = _bcs_run(root, readable, ["M5", "M7"],
                                 patch={"_test_quality_load_bundle": lambda: (loads.append(threading.current_thread() is threading.main_thread()), real_load())[1]})
        check("S7 配套在、parallel 設 2 → 兩條都綠;工作執行緒裡沒有重載配套(載入只可能發生在主執行緒的前置檢查)",
              got["M5"][0] == got["M7"][0] == "green" and False not in loads, f"{got} {loads}")
        _bcs_set_cfg(root, _bcs_cfg())
        # ── _ran_evidence_check 的防呆 ──
        g = m._ran_evidence_check("csharp-xunit", "Passed!  - Failed: 0, Passed: 1")
        check("S7 直接呼叫 _ran_evidence_check('csharp-xunit', 含 Passed: 1 的輸出)→ 判沒證據、說明是「C# 走判定表,不該到這裡」(不看主控台文字)",
              g == (False, "C# 走判定表,不該到這裡"), str(g))
        (g2, _o, _e, _log) = _bcs_inproc(root, lambda mm: mm._ran_evidence_check("csharp-xunit", "Passed: 1"), patch={"_CHOICE_LANGS": _bcs_no_csharp(m)})
        check("S7 語言表拿掉 C# 那一列時直接呼叫 _ran_evidence_check('csharp-xunit', …)→ 一樣判沒證據、同一句(靠 _BOUND_CS_PROFILES 認出是 C#)",
              g2 == (False, "C# 走判定表,不該到這裡"), str(g2))
        check("S7 對照:其他語言照舊看主控台文字(python 的 1 passed 判跑過)", m._ran_evidence_check("python", "1 passed in 0.01s") == (True, ""), "")
        check("S7 _BOUND_CS_PROFILES 是語言表 C# 那一列的 profile 值", set(m._BOUND_CS_PROFILES) == {"csharp-xunit"} == {m._CHOICE_LANGS["csharp"]["profile"]}, str(m._BOUND_CS_PROFILES))
        # ── 語言表拿掉 C# 那一列、或那一列沒有 run_env ──
        for label, langs in (("語言表拿掉 C# 那一列", _bcs_no_csharp(m)), ("語言表 C# 那一列沒有 run_env", _bcs_no_csharp(m, run_env={}))):
            v, evs, _raw, log = _bcs_check(root, _bcs_items("M5"), {"M5": {"trx": [[["Ns.T", "M5", P]]], "out": "Passed!  - Failed: 0, Passed: 3"}},
                                           patch={"_CHOICE_LANGS": langs, "_choice_trx_read": read_spy})
            r = v.get("reason") or ""
            check(f"S7 {label}、結束碼 0、輸出含 Passed: 3 → 判沒證據、不丟例外、不退回 `Passed:` 判綠;不建結果夾(假指令看不到 VSTestResultsDirectory)、不讀",
                  v["status"] == "unfilterable" and len(log) == 1 and log[0]["dir"] is None and not reads, f"{v} {log} {reads}")
            check(f"S7 {label}:說明含「語言表沒有 C# 那一列」並講要跟選擇點那批一起退、不教 `lumos update`;頂層 cs_reasons 的 no-reader 計 1",
                  "語言表沒有 C# 那一列" in r and "一起退" in r and "lumos update" not in r and evs and evs[0].get("cs_reasons") == {".": {"no-reader": 1}}, f"{r} {evs}")
            got, why, _log = _bcs_run(root, {"M5": {"rc": 1, "out": "boom"}}, ["M5"], patch={"_CHOICE_LANGS": langs})
            check(f"S7 {label}而結束碼非 0 → 照舊判紅", got["M5"][0] == "red" and why.get("M5") == "exit-code", f"{got} {why}")
        _fs_write(root, "tests/test_py.py", "def t_py_ok():\n    pass\n")
        _bcs_set_cfg(root, {"test_profile": "python", "test": {"run_cmd": "echo '1 passed in 0.01s' {method}"}})
        got, why, _log = _bcs_run(root, {}, ["t_py_ok"], plat="python", patch={"_CHOICE_LANGS": _bcs_no_csharp(m)})
        check("S7 同一份語言表(拿掉 C# 那一列)、平台是非 C# 的 profile → 照舊經 _ran_evidence_check 判(綠)、不受影響、不進旁路字典", got["t_py_ok"][0] == "green" and why == {}, f"{got} {why}")
        _bcs_set_cfg(root, _bcs_cfg())
        # ── 取列函式 ──
        row = m._cs_lang_row("csharp-xunit")
        check("S7 _cs_lang_row('csharp-xunit')、語言表完整 → 回語言表 C# 那一列", row is m._CHOICE_LANGS["csharp"], str(row)[:120])
        (r_noenv, _o, _e, _log) = _bcs_inproc(root, lambda mm: mm._cs_lang_row("csharp-xunit"), patch={"_CHOICE_LANGS": _bcs_no_csharp(m, run_env={})})
        (r_gone, _o, _e, _log) = _bcs_inproc(root, lambda mm: mm._cs_lang_row("csharp-xunit"), patch={"_CHOICE_LANGS": _bcs_no_csharp(m)})
        check("S7 那一列沒有 run_env、語言表沒有那一列、非 C# 的 profile(kotlin-junit、python、None)→ 都回 None",
              r_noenv is None and r_gone is None and m._cs_lang_row("kotlin-junit") is None and m._cs_lang_row("python") is None and m._cs_lang_row(None) is None,
              f"{r_noenv} {r_gone} {m._cs_lang_row('kotlin-junit')}")
        cr = m._choice_run_row(True, root, {"profile_name": "csharp-xunit"}, {"csharp-xunit": True})
        check("S7 選擇點那批的 _choice_run_row 與綁定測試閘取到的是同一列(同一支函式取);專案沒宣告時 _choice_run_row 照舊回 None、_cs_lang_row 不看宣告",
              cr is row and m._choice_run_row(True, root, {"profile_name": "csharp-xunit"}, {"csharp-xunit": False}) is None
              and m._choice_run_row(False, root, {"profile_name": "csharp-xunit"}, {"csharp-xunit": True}) is None, str(cr)[:120])
        import inspect as _insp
        src = _insp.getsource(m)
        (gone_is, _o, _e, _log) = _bcs_inproc(root, lambda mm: (mm._bound_is_cs("csharp-xunit"), mm._bound_is_cs("kotlin-junit")), patch={"_CHOICE_LANGS": _bcs_no_csharp(m)})
        check("r1 a1 「這個 profile 算不算 C#」只有 _bound_is_cs 一處判:語言表有那一列算、列被拿掉而 profile 在 _BOUND_CS_PROFILES 也算、Kotlin 與沒給都不算",
              m._bound_is_cs("csharp-xunit") is True and m._bound_is_cs("kotlin-junit") is False and m._bound_is_cs(None) is False and gone_is == (True, False),
              f"{gone_is}")
        check("r1 a1 結構:_BOUND_CS_PROFILES 的成員判斷整支程式只寫一次,_run_bound_tests、_ran_evidence_check、_bound_cs_hints 都叫 _bound_is_cs",
              src.count("in _BOUND_CS_PROFILES") == 1 and all("_bound_is_cs(" in _insp.getsource(f) and "_BOUND_CS_PROFILES" not in _insp.getsource(f)
                                                              for f in (m._run_bound_tests, m._ran_evidence_check, m._bound_cs_hints)), str(src.count("in _BOUND_CS_PROFILES")))
        rd = Path(tempfile.mkdtemp(prefix="gctl-bcsrd-", dir=str(root.parent)))
        (rd / "r.trx").write_text('<TestRun><Results><UnitTestResult testId="t0" outcome="Passed" /></Results><TestDefinitions><UnitTest id="t0">'
                                  '<TestMethod className="Ns.T" name="M5" /></UnitTest></TestDefinitions></TestRun>', encoding="utf-8")
        (rr, _o, _e, _log) = _bcs_inproc(root, lambda mm: (mm._trx_reader_ready(), mm._choice_trx_read(rd)["files"]))
        (rn, _o, _e, _log) = _bcs_inproc(root, lambda mm: (mm._trx_reader_ready(), mm._choice_trx_read(rd)["files"]), patch={"_trx_reader_depth": lambda: None})
        (rq, _o, _e, _log) = _bcs_inproc(root, lambda mm: (mm._trx_reader_ready(), mm._trx_reader_depth()), patch={"_secev_tq": lambda: None})
        check("r1 a2 「讀結果檔的配套在不在」只有一處判(_trx_reader_depth):配套在 → 就緒、讀得到 1 份;把它換成回 None → 不就緒、_choice_trx_read 讀到 0 份;"
              "配套模組載不到 → 不就緒",
              rr == (True, 1) and rn == (False, 0) and rq == (False, None), f"{rr} {rn} {rq}")
        check("r1 a2 結構:JUNIT_MAX_DEPTH 的檢查整支程式只在 _trx_reader_depth 裡取一次,_choice_trx_read 與 _run_bound_tests 都不自己取",
              src.count('getattr(_secev_tq(), "JUNIT_MAX_DEPTH"') == 1 and 'getattr(_secev_tq(), "JUNIT_MAX_DEPTH"' in _insp.getsource(m._trx_reader_depth)
              and "_trx_reader_depth()" in _insp.getsource(m._choice_trx_read) and "_secev_tq" not in _insp.getsource(m._run_bound_tests)
              and "_trx_reader_ready(" in _insp.getsource(m._run_bound_tests), str(src.count('getattr(_secev_tq(), "JUNIT_MAX_DEPTH"')))
        (cr_gone, _o, _e, _log) = _bcs_inproc(root, lambda mm: mm._choice_run_row(True, root, {"profile_name": "csharp-xunit"}, {"csharp-xunit": True}),
                                              patch={"_cs_lang_row": lambda profile: None})
        check("S7 _choice_run_row 取列交給 _cs_lang_row(把它換成回 None,_choice_run_row 就跟著回 None)", cr_gone is None, str(cr_gone)[:120])
    finally:
        _ck_cleanup(root.parent)


def t_bound_tests_cs_treat_no_tests_hint():
    """[CSharp綁定測試讀結果檔 S8] 自訂的 C# 測試指令含 TreatNoTestsAsError=true(不分大小寫、等號兩邊可有空白)→ _bound_tests_check 回傳的 hints 帶一行
    「提醒:」開頭、建議拿掉、不提「基準」;lumos bound-tests 不帶 --json 時各分支都印到標準輸出、帶 --json 時只在 hints 欄;不擋、不改指令;=false 不提醒
    (偵測跟選擇點那批共用同一支判斷,選擇點那批的 =false 也不再提醒)。判準來源:計劃〈預期值表〉S8 三列。
    應抓到的錯:只在放行分支印、印到標準錯誤、--json 時多印一行弄壞 JSON、=false 也提醒、選擇點那批還用子字串判、提醒不以「提醒:」開頭(推送前掛鉤轉印不出來)。"""
    import json as _j
    P = _BCS_P
    m = _load_lumos_inproc()
    tail = _BCS_CMD + " -- RunConfiguration.TreatNoTestsAsError=true"
    root = _bcs_repo(cfg=_bcs_cfg(tail))
    try:
        f = m._cs_treat_no_tests_on
        got = {c: f(c) for c in ("dotnet test -- RunConfiguration.TreatNoTestsAsError=true", "dotnet test -- RunConfiguration.treatnotestsaserror = TRUE",
                                 "dotnet test -- RunConfiguration.TreatNoTestsAsError=True", "dotnet test -- RunConfiguration.TreatNoTestsAsError=false",
                                 "dotnet test -- RunConfiguration.TreatNoTestsAsError = False", "dotnet test --filter X", "dotnet test # TreatNoTestsAsError", "")}
        check("S8 共用的判斷:值是 true 才算(不分大小寫、等號兩邊可有空白);=false、只有字樣沒有值、沒有這個詞、空字串都不算",
              list(got.values()) == [True, True, True, False, False, False, False, False] and f(None) is False, str(got))

        def bt(beh, as_json=False, cfg=None):
            if cfg is not None:
                _bcs_set_cfg(root, cfg)
            (rc, out, err, _log) = _bcs_inproc(root, lambda mm: mm.cmd_bound_tests("HEAD~1..HEAD", repo=str(root), as_json=as_json), beh=beh)
            return rc, out, err

        def hint_lines(text):
            return [ln for ln in text.splitlines() if ln.startswith("提醒:") and "TreatNoTestsAsError" in ln]
        # 放行分支
        green = {"M5": {"trx": [[["Ns.T", "M5", P]]]}}
        rc, out, err = bt(green)
        hl = hint_lines(out)
        check("S8 指令帶 TreatNoTestsAsError=true、綁的那支通過(不帶 --json)→ 判定照讀結果檔(回 0、全綠),標準輸出有一行以「提醒:」開頭、建議拿掉、不含「基準」的提醒",
              rc == 0 and "全綠" in out and len(hl) == 1 and "拿掉" in hl[0] and "`test.run_cmd`" in hl[0] and "基準" not in hl[0] and not hint_lines(err), f"rc={rc}\n{out}\n{err}")
        check("S8 同上:提醒那一行穿得過推送前掛鉤放行時轉印的樣式(含「提醒」)、點名平台", bool(hl) and "提醒" in hl[0] and "csharp-xunit" in hl[0], str(hl))
        rc, out, err = bt(green, as_json=True)
        try:
            v = _j.loads(out)
        except ValueError:
            v = None
        check("S8 同上帶 --json:標準輸出只有一份可解析的 JSON(沒有另印提醒),提醒在它的 hints 欄;狀態是 green",
              rc == 0 and isinstance(v, dict) and v.get("status") == "green" and len(v.get("hints") or []) == 1 and v["hints"][0].startswith("提醒:")
              and len(out.strip().splitlines()) == 1 and not hint_lines(err), f"rc={rc} {out[:400]}")
        (_x, clo, cle, _log) = _bcs_inproc(root, lambda mm: mm._cl_say_bound(v, {}, False))
        check("r1 t2 code-loop check 印放行(green)分支(_cl_say_bound)→ 標準輸出也有「提醒:」那一行、標準錯誤沒有",
              v.get("status") == "green" and len(hint_lines(clo.replace("  提醒:", "提醒:"))) == 1 and "TreatNoTestsAsError" not in cle, clo + cle)
        # red 分支(帶尾巴的多專案方案回 1)
        rc, out, err = bt({"M5": {"rc": 1, "out": "Failed", "trx": [[["Ns.T", "M5", P]]]}})
        check("S8 舊設定帶尾巴的多專案方案(回 1,狀態落在 red;不帶 --json)→ 回 1,標準輸出有「提醒:」那一行、標準錯誤沒有",
              rc == 1 and "綁的測試沒過" in err and len(hint_lines(out)) == 1 and not hint_lines(err), f"rc={rc}\n{out}\n{err}")
        rc, out, err = bt({"M5": {"rc": 1, "out": "Failed"}}, as_json=True)
        v = _j.loads(out) if out.strip() else {}
        check("S8 同上帶 --json:只在 hints 欄(標準輸出一行 JSON、狀態 red)", v.get("status") == "red" and len(v.get("hints") or []) == 1 and len(out.strip().splitlines()) == 1, out[:400])
        (_x, clo, cle, _log) = _bcs_inproc(root, lambda mm: mm._cl_say_bound(v, {}, True))
        check("S8 code-loop check 印 red 分支(_cl_say_bound)→ 標準輸出有「提醒:」那一行、標準錯誤沒有", len(hint_lines(clo.replace("  提醒:", "提醒:"))) == 1 and "TreatNoTestsAsError" not in cle, clo + cle)
        # unfilterable 分支(結果夾空的)
        rc, out, err = bt({"M5": {"trx": []}})
        check("S8 unfilterable 分支(結果夾空的;不帶 --json)→ 回 1(不因提醒多擋或少擋),標準輸出有「提醒:」那一行、標準錯誤沒有",
              rc == 1 and "證不出" in err and len(hint_lines(out)) == 1 and not hint_lines(err), f"rc={rc}\n{out}\n{err}")
        rc, out, err = bt({"M5": {"trx": []}}, as_json=True)
        v = _j.loads(out) if out.strip() else {}
        (_x, clo, cle, _log) = _bcs_inproc(root, lambda mm: mm._cl_say_bound(v, {}, True))
        check("S8 同上帶 --json 只在 hints 欄;code-loop check 印 unfilterable 分支也在標準輸出印那一行",
              v.get("status") == "unfilterable" and len(v.get("hints") or []) == 1 and len(out.strip().splitlines()) == 1
              and len(hint_lines(clo.replace("  提醒:", "提醒:"))) == 1 and "TreatNoTestsAsError" not in cle, out[:300] + clo + cle)
        check("S8 不改寫指令:設定檔裡的 run_cmd 跑完還是原樣", _j.loads((root / ".lumos" / "config.json").read_text(encoding="utf-8"))["test"]["run_cmd"] == tail, "")
        # =false 與沒有尾巴:不提醒
        for label, cmd in (("TreatNoTestsAsError=false", _BCS_CMD + " -- RunConfiguration.TreatNoTestsAsError=false"), ("沒有這個尾巴", _BCS_CMD)):
            rc, out, err = bt(green, cfg=_bcs_cfg(cmd))
            _rcj, outj, _errj = bt(green, as_json=True)
            v = _j.loads(outj) if outj.strip() else {}
            check(f"S8 指令{label} → 不印這行提醒、hints 沒有它", rc == 0 and not hint_lines(out) and not hint_lines(err) and v.get("status") == "green" and v.get("hints") == [],
                  f"rc={rc}\n{out}\n{err}\n{outj[:300]}")
        # 選擇點那批的同一條偵測
        cr = m._ChoiceCsRun(m._CHOICE_LANGS["csharp"], None, None, None)
        on = cr.base_red("x", "dotnet test -- RunConfiguration.TreatNoTestsAsError=true", "M5")
        off = cr.base_red("x", "dotnet test -- RunConfiguration.TreatNoTestsAsError=false", "M5")
        check("S8 選擇點那批基準不綠時的那一句:=true 照舊多講、=false 不再提醒(行為變更;偵測是共用的同一支判斷)",
              m._CHOICE_TREAT_NO_TESTS_HINT in on and m._CHOICE_TREAT_NO_TESTS_HINT not in off, f"{on} {off}")
        check("S8 話術常數各自保留:綁定測試閘的那句以「提醒:」開頭、不提「基準」,跟選擇點那批的不是同一句",
              m._BOUND_CS_TREAT_NO_TESTS_HINT.startswith("提醒:") and "基準" not in m._BOUND_CS_TREAT_NO_TESTS_HINT
              and m._BOUND_CS_TREAT_NO_TESTS_HINT != m._CHOICE_TREAT_NO_TESTS_HINT, m._BOUND_CS_TREAT_NO_TESTS_HINT)
        _bcs_set_cfg(root, {"default_platform": "cs", "platforms": {
            "cs": {"profile": "csharp-xunit", "root": ".", "run_cmd": tail},
            "kt": {"profile": "kotlin-junit", "root": ".", "run_cmd": "echo ok {method} -- RunConfiguration.TreatNoTestsAsError=true"}}})
        (root.parent / "home").mkdir(exist_ok=True)
        vk, _evs, _raw, _log = _bcs_check(root, _bcs_items("ktCase", plat="kt", node="Systems/Kt.md"), {}, env={"HOME": str(root.parent / "home")})
        vb, _evs, _raw, _log = _bcs_check(root, _bcs_items("M5", plat="cs") + _bcs_items("ktCase", plat="kt", node="Systems/Kt.md"), green,
                                          env={"HOME": str(root.parent / "home")})
        check("r1 t2 Kotlin 平台的指令含 TreatNoTestsAsError=true → 不提醒(hints 是空的);同一批另有帶尾巴的 C# 平台時只提醒 C# 那一個",
              vk.get("hints") == [] and len(vb.get("hints") or []) == 1 and "平台 cs " in vb["hints"][0], f"{vk.get('status')} {vk.get('hints')} {vb.get('hints')}")
        check("S8 內建指令不帶它", "TreatNoTestsAsError" not in m._SKELETON_RUN_CMD["csharp-xunit"], m._SKELETON_RUN_CMD["csharp-xunit"])
    finally:
        _ck_cleanup(root.parent)
