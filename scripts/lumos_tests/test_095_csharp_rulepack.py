# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_095_csharp_rulepack:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── C# 告警規則包地基與回合結束檢查([[Projects/CSharp規則包地基與回合結束檢查_計劃]],2026-12-07)──────────
# 白話:C# 也有一把收工時量的尺(configs/ast-grep/csharp/):接閘級只放 cs-empty-catch,另三條停放不接閘。自檢不另寫程式,
# 走共用的 configs/ast-grep/kotlin-android/check.py --alert-pack(參數模式);判準住在那支檔,這裡只呼叫它。
# 預期值來自計劃的驗收條款 S1 到 S26 與預期值表(分級表、T1 到 T6 的實測、附錄 A 的形狀),不照實作抄。
# 回合結束那幾條用真的 ast-grep 與真的規則包跑(假 ast-grep 只認 Kotlin 的 GlobalScope);本機沒裝時只跑不靠 ast-grep 的那半,CI 一定要有(_ktpack_sg)。

_CSPACK_REL = Path("configs") / "ast-grep" / "csharp"
_CSCAT_REL = Path("skills") / "csharp-idioms" / "checks-catalog.md"
_CSSKILL_REL = Path("skills") / "csharp-idioms" / "SKILL.md"
_CSSKILL_SEC_REL = _CSSKILL_REL.with_name("security.md")   # 資安規則的標註寫在這支附檔(2026-12-23 從入口頁拆出)
# 計劃範圍 3 的分級表:接閘只有 cs-empty-catch(要人裁第 2 項 A 案),交易規則從選擇點型錄移來、停放
# 2026-12-08 加第一批 11 條資安規則(cs-auth- 開頭),全部停放([[Projects/CSharp資安靜態檢查_計劃]] 範圍 2;id 與代號在下面的 _CSSEC_CODES)
_CSPACK_LEVELS = {"cs-empty-catch": "rules", "cs-async-void": "rules-unwired", "cs-task-result": "rules-unwired",
                  "cs-transactionscope-suppress-in-async": "rules-unwired",
                  "cs-auth-read-token-no-validation": "rules-unwired", "cs-auth-config-flag-false": "rules-unwired",
                  "cs-auth-cert-validation-disabled": "rules-unwired", "cs-auth-cors-any-origin-with-credentials": "rules-unwired",
                  "cs-auth-addauthorization-without-fallbackpolicy": "rules-unwired", "cs-auth-http-endpoint-literal": "rules-unwired",
                  "cs-auth-tvp-literal-signing-key": "rules-unwired", "cs-auth-signature-validator-returns-token": "rules-unwired",
                  "cs-auth-minimal-endpoint-without-authorization": "rules-unwired",
                  "cs-auth-useauthorization-without-prior-useauthentication": "rules-unwired", "cs-auth-open-redirect-nonliteral": "rules-unwired",
                  "cs-auth-unsigned-token-accepted": "rules-unwired",
                  "cs-metriccollector-null-scope": "rules-unwired"}   # 末列:[[Projects/CSharp_OpenTelemetry指標條款_計劃]] 範圍 4,停放級(SGC-4)
# 已知誤報樣本(review-fp- 開頭)與命中它們的停放級規則:地基 1 支加資安 6 支(計劃〈實測〉八的 5 支,加 [[Projects/資安檢查補三個缺口_計劃]] 1 支),加指標規則 1 支(指標條款計劃範圍 4)
_CSPACK_FP_FILES = ["cs-auth-addauthorization-without-fallbackpolicy/review-fp-BuilderSetFallback.cs",
                    "cs-auth-minimal-endpoint-without-authorization/review-fp-GroupAuthorized.cs",
                    "cs-auth-open-redirect-nonliteral/review-fp-CheckedWithIsLocalUrl.cs", "cs-auth-tvp-literal-signing-key/review-fp-ConfigKeyName.cs",
                    "cs-auth-unsigned-token-accepted/review-fp-OwnMiddleware.cs",
                    "cs-auth-useauthorization-without-prior-useauthentication/review-fp-MinimalHostAutoAdds.cs",
                    "cs-metriccollector-null-scope/review-fp-WrappedNew.cs", "cs-task-result/review-fp-ActionResult.cs"]
# 計劃範圍 3、S22(代碼審 r1 c1 改):規則層 ignores 只用檔名、不用目錄名——ast-grep 拿整條絕對路徑比 glob,**/bin/** 會被祖先目錄命中。
# 清單來源:Roslyn 認產生碼的檔名慣例(GeneratedCodeUtilities.IsGeneratedCodeFile:TemporaryGeneratedFile_ 開頭,
# .designer、.generated、.g、.g.i 結尾;https://github.com/dotnet/roslyn/blob/main/src/Compilers/Core/Portable/SourceGeneration/GeneratedCodeUtilities.cs),
# 加 .NET SDK 固定寫進 obj/ 的 *.AssemblyInfo.cs、*.AssemblyAttributes.cs。ast-grep 的 glob 分大小寫,所以 designer 兩種寫法都列。
_CSPACK_IGNORES = ("**/*.g.cs", "**/*.g.i.cs", "**/*.generated.cs", "**/*.designer.cs", "**/*.Designer.cs",
                   "**/TemporaryGeneratedFile_*", "**/*.AssemblyInfo.cs", "**/*.AssemblyAttributes.cs")
_CSPACK_LEVEL_NAMES = {"rules": "接閘", "rules-review": "覆核", "rules-unwired": "停放"}   # 型錄〈告警型錄〉「級別」欄的用詞(型錄節首那段)
_CSWT_OLD = ("namespace App;\npublic class Svc\n{\n"
             "    public int Old() { try { return 1; } catch (System.Exception) { } return 0; }\n}\n")
_CSWT_NEW = ("public class NewSvc\n{\n"
             "    public void A() { try { System.Console.WriteLine(1); } catch { } }\n"
             "    public async void B() { await System.Threading.Tasks.Task.Delay(1); }\n}\n")
_CSWT_FILES = {"src/App/Svc.cs": _CSWT_OLD, "src/App/App.csproj": '<Project Sdk="Microsoft.NET.Sdk"></Project>\n',
               "tests/App.Tests/SvcTests.cs": "namespace App.Tests;\npublic class SvcTests { }\n"}


def _cspack_repo():
    return Path(GRAPHCTL).resolve().parents[1]


def _csskill_rels():
    """C# 技能文件的入口頁加從它拆出去的附檔(名單單源在 _SKILL_PARTS);自檢的 --skill 每支各給一次。"""
    return (_CSSKILL_REL, *(_CSSKILL_REL.with_name(n) for n in _SKILL_PARTS[_CSSKILL_REL.as_posix()]))


def _pack_skill_args(root, rels):
    return [x for rel in rels for x in ("--skill", str(root / rel))]


def _csskill_args(root):
    return _pack_skill_args(root, _csskill_rels())


def _cspack_copy():
    """把 C# 告警規則包、型錄、技能文件複製到暫存目錄(同樣的相對位置)→ 複本根目錄;給「改壞一份看自檢抓不抓得到」用,不碰真檔。"""
    import shutil as _sh
    repo = _cspack_repo()
    root = Path(tempfile.mkdtemp(prefix="gctl-cspack-"))
    _sh.copytree(repo / _CSPACK_REL, root / _CSPACK_REL)
    for rel in (_CSCAT_REL, *_csskill_rels()):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        _sh.copy2(repo / rel, root / rel)
    return root


def _cspack_cli(root, sg, *extra, flags=True, env=None, spec=None):
    """用命令列跑共用自檢 check.py --alert-pack(照計劃範圍 1 的跑法)對 root 底下的 C# 包 → (離開碼, stdout+stderr)。
    flags=False 時不帶 --fp-must-hit 與 --require-ignores(看預設行為)。spec 給別包用:(規則包, id 前綴, 代號前綴, 型錄, 技能文件們)。"""
    root = Path(root)
    pack, idp, codep, cat, skills = spec or (_CSPACK_REL, "cs-", "SGC-", _CSCAT_REL, _csskill_rels())
    chk = _cspack_repo() / _KTPACK_REL / "check.py"
    args = [sys.executable, str(chk), "--alert-pack", "--rules", str(root / pack), "--id-prefix", idp, "--code-prefix", codep,
            "--catalog", str(root / cat), "--catalog-section", "告警型錄", *_pack_skill_args(root, skills)]
    if flags:
        args += ["--fp-must-hit", "--require-ignores"]
    if sg:
        args += ["--sg", sg]
    r = subprocess.run(args + list(extra), capture_output=True, text=True, timeout=300, env=env, check=False)
    return r.returncode, r.stdout + r.stderr


def _cspack_lines(m, sg, cfg, text, rule=None, name="Shape.cs", pack=_CSPACK_REL):
    """把一段 C# 寫進暫存檔、用真 C# 包的某一級設定掃(共用 check.py 的 alert_scan)→ 命中的行號(排序;rule 有給只留那一條)。pack 給別包用。"""
    import shutil as _sh
    d = Path(tempfile.mkdtemp(prefix="gctl-csshape-"))
    try:
        f = d / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
        got = m.alert_scan(sg, _cspack_repo() / pack, cfg, f)
        return None if got is None else sorted(ln for rid, _p, ln in got if rule is None or rid == rule)
    finally:
        _sh.rmtree(d, ignore_errors=True)


def _cswt_repo(cmds=None, files=None, under=None):
    """臨時 C# repo:docs/ 在、.lumos/lint.json 宣告 cs 用 cmds(預設工具鏈 C# 包的接閘設定)、基準提交 files → (root, git)。
    under 有給時 repo 建在臨時目錄底下的那段子路徑(例 "bin/app":看祖先目錄叫 bin 時規則還中不中);清理要刪 root.parents[段數-1]。"""
    if not under:
        root, git = _lng_repo("gctl-cswt-")
    else:
        import subprocess as _sp
        root = Path(tempfile.mkdtemp(prefix="gctl-cswt-")) / under
        root.mkdir(parents=True)

        def git(*a, _root=root):
            return _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a], cwd=_root, capture_output=True, text=True, check=False)
        git("init")
    git("checkout", "-q", "-b", "main")
    (root / "docs").mkdir()
    _lng_declare(root, cmds if cmds is not None else [_lwt_sg_cmd(_cspack_repo() / _CSPACK_REL / "sgconfig.yml")], ext="cs")
    for f, t in (files if files is not None else _CSWT_FILES).items():
        p = root / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(t, encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "base", "--no-verify")
    return root, git


def _cswt_real_path(sg):
    """真 ast-grep 所在目錄放最前面的 PATH(sg 可能來自 LUMOS_AST_GREP、不在 PATH 上)。"""
    import os as _os
    return str(Path(sg).resolve().parent) + _os.pathsep + str(Path(sg).parent) + _os.pathsep + _os.environ.get("PATH", "")


def t_csharp_rulepack_samples():
    """[S1][S13] 分級照計劃分級表;每條規則有壞例與好例、壞例用它那一級的設定掃至少命中一處;接閘級壞例 EmptyCatch.cs 三處都中
    (沒寫型別、Exception 加註解、System.Exception 加連續星號註解);沒裝 ast-grep 或掃描失敗時共用自檢以非零結束、不印通過。
    另把複本逐項改壞,自檢要各自抓到。翻紅釘:不查壞例命中 → ①紅;不查缺壞例 → ②紅;不查 id 重複 → ③紅;不查缺好例 → ④紅;
    掃描失敗當 0 命中 → ⑤紅;缺工具當通過 → S13 紅。"""
    print("t_csharp_rulepack_samples")
    import os as _os
    import shutil as _sh
    m = _ktpack()
    pack = _cspack_repo() / _CSPACK_REL
    got = {r["id"]: r["dir"] for r in m.alert_load_rules(pack)}
    check("S1 規則分級照計劃分級表(接閘只有 cs-empty-catch、通用三條、指標規則一條與資安 12 條停放)", got == _CSPACK_LEVELS, str(got))
    for rid in _CSPACK_LEVELS:
        for kind in ("bad", "good"):
            fs = sorted((pack / "samples" / kind / rid).glob("*.cs"))
            check(f"S1 {rid} 有{'壞' if kind == 'bad' else '好'}例樣本", len(fs) >= 1, str(fs))
    empty = Path(tempfile.mkdtemp(prefix="gctl-csnosg-"))
    try:
        e = {k: v for k, v in _os.environ.items() if k != "LUMOS_AST_GREP"}
        e["PATH"] = str(empty)
        rc, o = _cspack_cli(_cspack_repo(), None, env=e)
        check("S13 沒裝 ast-grep → 以 2 結束", rc == 2, f"rc={rc} {o[-300:]}")
        check("S13 印出缺工具的訊息、不印成通過", "找不到 ast-grep" in o and "通過" not in o, o[-300:])
    finally:
        _sh.rmtree(empty, ignore_errors=True)
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    rc, o = _cspack_cli(_cspack_repo(), sg)
    check("S1 真規則包共用自檢 rc0、印通過與 17 條規則(接閘 1、覆核 0、停放 16)", rc == 0 and "通過" in o and "17 條規則" in o
          and "接閘 1" in o and "覆核 0" in o and "停放 16" in o, f"rc={rc} {o[-600:]}")
    hits = m.alert_scan(sg, pack, "sgconfig.yml", pack / "samples" / "bad" / "cs-empty-catch" / "EmptyCatch.cs")
    check("S1 接閘設定掃 EmptyCatch.cs 恰好 3 筆 cs-empty-catch(第 13、23、32 行)",
          hits is not None and [(h[0], h[2]) for h in hits] == [("cs-empty-catch", 13), ("cs-empty-catch", 23), ("cs-empty-catch", 32)], str(hits))
    roots = [_cspack_copy() for _ in range(5)]
    try:
        ra, rb, rc_, rd, re_ = roots
        for f in (ra / _CSPACK_REL / "samples" / "bad" / "cs-empty-catch").glob("*.cs"):
            f.write_text("class A { void M() { try { F(); } catch (System.Exception e) { Log(e); } } }\n", encoding="utf-8")
        code, ta = _cspack_cli(ra, sg)
        check("★改壞★① 壞例改成不會命中 → 報壞例沒命中、rc1", code == 1 and "cs-empty-catch: 壞例沒命中" in ta, ta[:500])
        _sh.rmtree(rb / _CSPACK_REL / "samples" / "bad" / "cs-async-void")
        code, tb = _cspack_cli(rb, sg)
        check("★改壞★② 拿掉一條規則的壞例 → 報缺壞例、rc1", code == 1 and "cs-async-void: 缺壞例樣本" in tb, tb[:500])
        _sh.copy(rc_ / _CSPACK_REL / "rules" / "cs-empty-catch.yml", rc_ / _CSPACK_REL / "rules-unwired" / "cs-empty-catch.yml")
        code, tc = _cspack_cli(rc_, sg)
        check("★改壞★③ 同一個 id 出現兩次 → 報 id 重複、rc1", code == 1 and "id 重複:cs-empty-catch" in tc, tc[:500])
        _sh.rmtree(rd / _CSPACK_REL / "samples" / "good" / "cs-empty-catch")
        code, td = _cspack_cli(rd, sg)
        check("★改壞★④ 拿掉一條規則的好例 → 報缺好例、rc1", code == 1 and "cs-empty-catch: 缺好例樣本" in td, td[:500])
        (re_ / _CSPACK_REL / "sgconfig-review.yml").write_text("ruleDirs:\n  - no-such-dir\n", encoding="utf-8")
        check("★改壞★⑤ 設定指到不存在的目錄 → 掃描回 None、不當成 0 命中",
              m.alert_scan(sg, re_ / _CSPACK_REL, "sgconfig-review.yml", re_ / _CSPACK_REL / "samples" / "bad") is None, "")
        code, te = _cspack_cli(re_, sg)
        check("S13 掃描失敗 → 非零、印出跑不起來、不印通過", code == 1 and "sgconfig-review.yml" in te and "跑不起來" in te and "通過" not in te, te[:500])
        rf = _cspack_copy()
        roots.append(rf)
        (rf / _CSCAT_REL).unlink()
        code, tf = _cspack_cli(rf, sg)
        check("★改壞★⑥ --catalog 指的型錄檔不在 → 報型錄檔不在、rc1、不印通過", code == 1 and "型錄檔不在" in tf and "通過" not in tf, f"rc={code} {tf[:500]}")
        for lvl in ("rules", "rules-review", "rules-unwired"):
            for f in (rd / _CSPACK_REL / lvl).glob("*.yml"):
                f.unlink()
        code, tg = _cspack_cli(rd, sg)
        check("★改壞★⑦ 三級目錄一條規則都沒有 → 報一條規則都沒讀到、rc1、不印通過", code == 1 and "一條規則都沒讀到" in tg and "通過" not in tg, tg[:500])
        rh = _cspack_copy()                                      # [[Projects/CSharp資安靜態檢查_計劃]] S6:資安規則搬進接閘級,分級釘與自檢都要紅
        roots.append(rh)
        flag = "cs-auth-config-flag-false.yml"
        _sh.move(str(rh / _CSPACK_REL / "rules-unwired" / flag), str(rh / _CSPACK_REL / "rules" / flag))
        moved = {r["id"]: r["dir"] for r in m.alert_load_rules(rh / _CSPACK_REL)}
        check("★改壞★⑧ 一條資安規則搬進 rules/ → 讀到的分級不再等於分級表(上面那條分級釘會紅)",
              moved != _CSPACK_LEVELS and moved.get("cs-auth-config-flag-false") == "rules", str(moved.get("cs-auth-config-flag-false")))
        code, th = _cspack_cli(rh, sg)
        check("★改壞★⑧ 同一份複本共用自檢 rc1、指出型錄 SGC-7 那一列的級別寫停放、規則檔在 rules/",
              code == 1 and "cs-auth-config-flag-false: 型錄 SGC-7 那一列的級別寫「停放」,規則檔在 rules/(應為「接閘」)" in th.splitlines(), f"rc={code} {th[:500]}")
    finally:
        for x in roots:
            _sh.rmtree(x, ignore_errors=True)


def t_csharp_rulepack_good_cross_rule():
    """[S2] 好例(不是 review-fp- 開頭的)用三級設定分別掃都是 0 命中;review-fp- 開頭的檔(停放級規則已知的誤報形狀)在 --fp-must-hit 下
    一定要被停放級命中、不准被接閘或覆核級命中。好例要含計劃點名的易誤報形狀(具體型別、帶 when、事件處理器、override、ActionResult)。
    翻紅釘:不做跨規則檢查 → ①紅;review-fp- 檔不查有沒有命中 → ②紅;review-fp- 檔對接閘級也豁免 → ③紅;--fp-must-hit 變成預設開 → ②對照紅。"""
    print("t_csharp_rulepack_good_cross_rule")
    import shutil as _sh
    m = _ktpack()
    pack = _cspack_repo() / _CSPACK_REL
    good = pack / "samples" / "good"
    text = "\n".join(f.read_text(encoding="utf-8") for f in sorted(good.rglob("*.cs")))
    for shape in ("_log.Error(e)", "catch (OperationCanceledException) { }", ") when (", "EventArgs", "override async void", "ActionResult<"):
        check(f"S2 好例含易誤報形狀 {shape}", shape in text, "")
    fp = [f for f in sorted(good.rglob("*.cs")) if f.name.startswith(m.REVIEW_FP_PREFIX)]
    check("S2 已知誤報樣本是地基 1 支、資安 6 支、指標規則 1 支(_CSPACK_FP_FILES)", [f"{f.parent.name}/{f.name}" for f in fp] == _CSPACK_FP_FILES, str(fp))
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    for cfg in ("sgconfig.yml", "sgconfig-review.yml", "sgconfig-unwired.yml"):
        got = m.alert_scan(sg, pack, cfg, good)
        hits = None if got is None else [h for h in got if not Path(h[1]).name.startswith(m.REVIEW_FP_PREFIX)]
        check(f"S2 {cfg} 掃好例(不含 review-fp-)0 命中", hits == [], str(hits)[:300])
    for f in fp:                                             # 每支已知誤報樣本:接閘與覆核不中、停放級只被它所屬的那條規則(資料夾名)命中
        fph = {cfg: m.alert_scan(sg, pack, cfg, f) for cfg in ("sgconfig.yml", "sgconfig-review.yml", "sgconfig-unwired.yml")}
        check(f"S2 {f.parent.name}/{f.name}:接閘與覆核 0 命中、停放級命中而且只有 {f.parent.name}",
              fph["sgconfig.yml"] == [] and fph["sgconfig-review.yml"] == [] and bool(fph["sgconfig-unwired.yml"])
              and {h[0] for h in fph["sgconfig-unwired.yml"]} == {f.parent.name}, str(fph))
    check("S2 八支已知誤報樣本涵蓋八條停放級規則", len({f.parent.name for f in fp}) == 8, str(sorted({f.parent.name for f in fp})))
    bad_catch = "class X { void M() { try { F(); } catch { } } }\n"
    roots = [_cspack_copy() for _ in range(3)]
    try:
        ra, rb, rc_ = roots
        (ra / _CSPACK_REL / "samples" / "good" / "cs-async-void" / "Extra.cs").write_text(bad_catch, encoding="utf-8")
        code, ta = _cspack_cli(ra, sg)
        check("★改壞★① 好例被別條規則命中要報(點名檔與規則)、rc1", code == 1 and "cs-async-void: 好例 Extra.cs" in ta and "cs-empty-catch" in ta, ta[:500])
        (rb / _CSPACK_REL / "samples" / "good" / "cs-task-result" / "review-fp-Nothing.cs").write_text("class N { }\n", encoding="utf-8")
        code, tb = _cspack_cli(rb, sg)
        check("★改壞★② --fp-must-hit 下 review-fp- 檔沒被停放級命中要報、rc1", code == 1 and "review-fp-Nothing.cs 以 review-fp- 開頭卻沒被停放級命中" in tb, tb[:500])
        code, tb2 = _cspack_cli(rb, sg, flags=False)
        check("★對照★ 不帶 --fp-must-hit(預設關)→ 同一個複本不報這條(review-fp- 只豁免、不強制命中)",
              code == 0 and "review-fp-Nothing.cs" not in tb2, f"rc={code} {tb2[:500]}")
        (rc_ / _CSPACK_REL / "samples" / "good" / "cs-task-result" / "review-fp-Catch.cs").write_text(
            "class C { int G(System.Threading.Tasks.Task<int> t) { try { return t.Result; } catch { } return 0; } }\n", encoding="utf-8")
        code, tc = _cspack_cli(rc_, sg)
        check("★改壞★③ review-fp- 檔被接閘級規則命中照報、rc1", code == 1 and "cs-task-result: 好例 review-fp-Catch.cs" in tc and "cs-empty-catch" in tc, tc[:500])
        code, tc2 = _cspack_cli(rc_, sg, flags=False)
        check("★對照★ 不帶 --fp-must-hit 時接閘級命中 review-fp- 檔也照報", code == 1 and "好例 review-fp-Catch.cs" in tc2, tc2[:500])
        rd = _cspack_copy()
        roots.append(rd)
        src = rd / _CSPACK_REL / "rules-unwired" / "cs-task-result.yml"
        (rd / _CSPACK_REL / "rules-review" / "cs-task-result.yml").write_text(
            src.read_text(encoding="utf-8").replace("severity: warning", "severity: info"), encoding="utf-8")
        src.unlink()
        code, td = _cspack_cli(rd, sg)
        check("★改壞★④ --fp-must-hit 下 review-fp- 檔被覆核級命中照報(只豁免停放級)、rc1",
              code == 1 and "好例 review-fp-ActionResult.cs" in td and "sgconfig-review.yml" in td, td[:500])
        code, td2 = _cspack_cli(rd, sg, flags=False)
        check("★對照★ 不帶 --fp-must-hit 時覆核級命中 review-fp- 檔豁免(照 Kotlin)", "好例 review-fp-ActionResult.cs" not in td2, f"rc={code} {td2[:500]}")
    finally:
        for x in roots:
            _sh.rmtree(x, ignore_errors=True)


def t_csharp_rulepack_unwired_dir():
    """[S3][S15] 接閘設定只載 rules/:拿它掃停放級規則的壞例 0 命中(對照:停放設定掃同一批三條都中);覆核級目錄只有 .gitkeep、
    用覆核設定掃全部壞例回 0 筆而且不報錯。翻紅釘:sgconfig.yml 多載 rules-unwired → ②④紅、自檢報載到別級;
    拿掉 .gitkeep(目錄不在)→ 掃描失敗、自檢 rc1。"""
    print("t_csharp_rulepack_unwired_dir")
    import shutil as _sh
    m = _ktpack()
    pack = _cspack_repo() / _CSPACK_REL
    check("S3 三級設定的名字與目錄", list(m.ALERT_LEVELS) == [("rules", "sgconfig.yml"), ("rules-review", "sgconfig-review.yml"),
                                                    ("rules-unwired", "sgconfig-unwired.yml")], str(m.ALERT_LEVELS))
    cfg_text = (pack / "sgconfig.yml").read_text(encoding="utf-8")
    check("S3① 接閘設定的 ruleDirs 只有 rules", [ln.strip() for ln in cfg_text.splitlines() if ln.strip().startswith("- ")] == ["- rules"], cfg_text)
    check("S15 覆核級目錄只有 .gitkeep", sorted(p.name for p in (pack / "rules-review").iterdir()) == [".gitkeep"], "")
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    bad = pack / "samples" / "bad"
    for rid, d in _CSPACK_LEVELS.items():
        if d != "rules-unwired":
            continue
        g = m.alert_scan(sg, pack, "sgconfig.yml", bad / rid)
        check(f"S3② 接閘設定掃停放級 {rid} 的壞例 0 命中", g == [], str(g)[:300])
        u = m.alert_scan(sg, pack, "sgconfig-unwired.yml", bad / rid)
        check(f"★對照★ 停放設定掃 {rid} 的壞例會中", bool(u) and {h[0] for h in u} == {rid}, str(u)[:300])
    check("S15 覆核設定(只有 .gitkeep)掃全部壞例 0 筆、不報錯(不是 None)", m.alert_scan(sg, pack, "sgconfig-review.yml", bad) == [], "")
    allb = m.alert_scan(sg, pack, "sgconfig.yml", bad)
    check("S3④ 接閘設定掃全部壞例只出現接閘級的 id", allb is not None and {h[0] for h in allb} == {"cs-empty-catch"}, str(allb)[:300])
    ra, rb = _cspack_copy(), _cspack_copy()
    try:
        (ra / _CSPACK_REL / "sgconfig.yml").write_text("ruleDirs:\n  - rules\n  - rules-unwired\n", encoding="utf-8")
        code, ta = _cspack_cli(ra, sg)
        check("★改壞★ 接閘設定多載停放級目錄 → 自檢報載到別級的規則、rc1", code == 1 and "sgconfig.yml: 載到不屬於 rules/ 的規則" in ta, ta[:500])
        _sh.rmtree(rb / _CSPACK_REL / "rules-review")
        code, tb = _cspack_cli(rb, sg)
        check("★改壞★ 覆核級目錄不在(沒放 .gitkeep)→ 掃描失敗、自檢 rc1、不印通過", code == 1 and "跑不起來" in tb and "通過" not in tb, tb[:500])
    finally:
        _sh.rmtree(ra, ignore_errors=True)
        _sh.rmtree(rb, ignore_errors=True)


def t_csharp_rulepack_empty_catch_shape():
    """[S4] cs-empty-catch 只抓「接住所有例外」的空 catch:沒寫型別或型別是 Exception/System.Exception(有無變數名)、沒有 when、
    區塊只有空白或註解(含 /***/、/* a **/、/** x **/ 三形)→ 命中;含任何語句、具體型別、帶 when → 不命中;只有 ;、巢狀空區塊、
    只有 #if 指示詞的區塊 → 不命中(已知漏,釘現況)。預期值:計劃 S4 與預期值表、附錄 A。
    翻紅釘:拿掉 when 排除 → 第 7 行紅;拿掉型別限制 → 第 6、18 行紅;註解正規式改回 \\*[^/] → 第 9、10 行紅;拿掉 regex → 第 11 到 17 行紅。"""
    print("t_csharp_rulepack_empty_catch_shape")
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,這支整支沒驗到(CI 有裝會照跑)")
    m = _ktpack()
    src = ("class A {\n  void M() {\n"
           "    try { F(); } catch { }\n"                                         # 3 命中
           "    try { F(); } catch (Exception) { /* 忽略 */ }\n"                   # 4 命中
           "    try { F(); } catch (System.Exception ex) { }\n"                   # 5 命中
           "    try { F(); } catch (OperationCanceledException) { }\n"            # 6 不命中:具體型別
           "    try { F(); } catch (Exception e) when (IsTransient(e)) { }\n"     # 7 不命中:帶 when
           "    try { F(); } catch { /***/ }\n"                                   # 8 命中
           "    try { F(); } catch { /* a **/ }\n"                                # 9 命中
           "    try { F(); } catch { /** x **/ }\n"                               # 10 命中
           "    try { F(); } catch (Exception) { ; }\n"                           # 11 不命中(已知漏)
           "    try { F(); } catch { { } }\n"                                     # 12 不命中(已知漏)
           "    try { F(); } catch {\n#if DEBUG\n#endif\n    }\n"                 # 13 不命中(已知漏,到 16)
           "    try { F(); } catch (Exception e) { _log.Error(e); }\n"            # 17 不命中:有語句
           "    try { F(); } catch (MyException) { }\n"                           # 18 不命中:自訂型別
           "    try { F(); } catch (Exception) {\n      // 之後再處理\n    }\n"   # 19 命中(到 21)
           "  }\n}\n")
    got = _cspack_lines(m, sg, "sgconfig.yml", src, "cs-empty-catch")
    check("S4 沒寫型別、Exception、System.Exception 的空 catch 命中(第 3、4、5、19 行)", got is not None and {3, 4, 5, 19} <= set(got), str(got))
    check("S4 /***/、/* a **/、/** x **/ 三形命中(第 8、9、10 行)", got is not None and {8, 9, 10} <= set(got), str(got))
    check("S4 具體型別、帶 when、自訂型別不命中(第 6、7、18 行)", got is not None and not ({6, 7, 18} & set(got)), str(got))
    check("S4 含語句不命中;只有 ;、巢狀空區塊、#if 已知漏(第 11、12、13、17 行)", got is not None and not ({11, 12, 13, 17} & set(got)), str(got))
    check("S4 恰好七筆", got == [3, 4, 5, 8, 9, 10, 19], str(got))


def t_csharp_rulepack_async_void_shape():
    """[S5] cs-async-void 只管方法宣告形式:帶 override 或事件簽章(參數名叫 sender、參數型別以 EventArgs 結尾)→ 不命中;
    其餘方法宣告形式的 async void 命中,含自訂委派簽章的事件處理器(誤報釘一例);參數名叫 sender 的非事件方法被當事件處理器放過(釘一例);
    區域函式、lambda、匿名委派裡的 async void 不命中(已知漏)。預期值:計劃 S5 與預期值表。
    翻紅釘:拿掉 override 排除 → 第 5 行紅;拿掉事件簽章排除 → 第 4、8、11 行紅;不查 async → 第 7 行紅;不查回傳 void → 第 6 行紅。"""
    print("t_csharp_rulepack_async_void_shape")
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,這支整支沒驗到(CI 有裝會照跑)")
    m = _ktpack()
    src = ("using System;\nclass B : Base {\n"
           "  public async void Fire() { await Task.Delay(1); }\n"                               # 3 命中
           "  private async void OnClick(object sender, EventArgs e) { await Task.Delay(1); }\n"  # 4 不命中
           "  protected override async void OnAppearing() { await Task.Delay(1); }\n"             # 5 不命中
           "  public async Task Ok() { await Task.Delay(1); }\n"                                  # 6 不命中
           "  public void Sync() { }\n"                                                           # 7 不命中
           "  async void Routed(object s, RoutedEventArgs args) { await Task.Delay(1); }\n"       # 8 不命中
           "  static async void StaticFire(int x) { await Task.Delay(x); }\n"                     # 9 命中
           "  async void OnTick(TickInfo info) { await Task.Delay(1); }\n"                        # 10 命中(自訂委派簽章,誤報)
           "  async void Notify(string sender) { await Task.Delay(1); }\n"                        # 11 不命中(名叫 sender,被放過)
           "  void Host() { async void Local() { await Task.Delay(1); } Action a = async () => { await Task.Delay(1); };"
           " Action d = async delegate { await Task.Delay(1); }; }\n"                             # 12 不命中(已知漏)
           "}\n")
    got = _cspack_lines(m, sg, "sgconfig-unwired.yml", src, "cs-async-void")
    check("S5 一般 async void 命中(第 3、9 行)", got is not None and {3, 9} <= set(got), str(got))
    check("S5 override 與事件簽章不命中(第 4、5、8 行)", got is not None and not ({4, 5, 8} & set(got)), str(got))
    check("S5 自訂委派簽章的事件處理器命中(誤報,第 10 行);參數名叫 sender 的非事件方法被放過(第 11 行)",
          got is not None and 10 in got and 11 not in got, str(got))
    check("S5 區域函式、lambda、匿名委派不命中(已知漏,第 12 行)", got is not None and 12 not in got, str(got))
    check("S5 恰好三筆(async Task、同步 void 都不算)", got == [3, 9, 10], str(got))


def t_csharp_rulepack_task_result_shape():
    """[S26] cs-task-result 只抓 x.Result;x.GetAwaiter().GetResult()、x.Wait()、x?.Result 不命中(已知漏);規則訊息明寫只抓 .Result
    與抓不到的寫法。預期值:計劃 S26 與預期值表。翻紅釘:regex 放寬成 Result$ → 第 4 行紅;規則改抓條件存取 → 第 6 行紅;訊息拿掉「只抓 .Result」→ 訊息那條紅。"""
    print("t_csharp_rulepack_task_result_shape")
    m = _ktpack()
    rule = next((r for r in m.alert_load_rules(_cspack_repo() / _CSPACK_REL) if r["id"] == "cs-task-result"), {})
    msg = rule.get("message", "")
    check("S26 訊息明寫只抓 .Result,並寫出 GetResult()、.Wait() 抓不到", "只抓 .Result" in msg and "GetResult()" in msg and ".Wait()" in msg, msg)
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    src = ("class R {\n"
           "  int A(Task<int> x) => x.Result;\n"                        # 2 命中
           "  int A2(Task<int> x) { return x.Result + 1; }\n"           # 3 命中
           "  int B(Task<int> x) => x.GetAwaiter().GetResult();\n"      # 4 不命中(已知漏)
           "  void C(Task x) { x.Wait(); }\n"                           # 5 不命中(已知漏)
           "  int? D(Task<int>? x) => x?.Result;\n"                     # 6 不命中(已知漏)
           "}\n")
    got = _cspack_lines(m, sg, "sgconfig-unwired.yml", src, "cs-task-result")
    check("S26 x.Result 命中(第 2、3 行)", got is not None and {2, 3} <= set(got), str(got))
    check("S26 GetAwaiter().GetResult()、.Wait()、?.Result 不命中(第 4 到 6 行)", got is not None and not ({4, 5, 6} & set(got)), str(got))
    check("S26 接閘設定掃同一段 0 筆(停放級不進閘)", _cspack_lines(m, sg, "sgconfig.yml", src) == [], "")


def t_csharp_rulepack_messages_cite_catalog():
    """[S11] 每條規則訊息以 [SGC-n] 型錄代號開頭、id 以 cs- 開頭且等於檔名(共用 check.py 的 alert_rule_problems);型錄〈告警型錄〉節
    每條代號有一列、出處欄不空(alert_catalog_problems);--catalog-section 明給的那一節型錄裡沒有 → 算問題、rc1
    (代碼審 r1 c3:原本印「沒比對」放行,節名打錯時「文件對規則」這半邊檢查會靜默消失)。
    翻紅釘:不查代號 → cs-a 紅;代號只認 [A-Z]+- → cs-b、cs-c 紅;不查前綴 → x-g 紅;不查檔名 → cs-d 紅;不查型錄那一列 → SGC-9 紅;
    不查出處欄 → SGC-2 紅;沒有那一節當通過 → 找不到節那兩條紅。"""
    print("t_csharp_rulepack_messages_cite_catalog")
    import shutil as _sh
    m = _ktpack()
    rules = m.alert_load_rules(_cspack_repo() / _CSPACK_REL)
    probs = m.alert_rule_problems(rules, "cs-", "SGC-")
    check("S11 真規則包的訊息與 id 全過", probs == [], str(probs[:5]))
    codes = sorted(m.alert_rule_code(r, "SGC-") for r in rules)
    want_codes = sorted(["SGC-1", "SGC-2", "SGC-3", "SGC-4", "SGC-5", *_CSSEC_CODES.values()])
    check("S11 地基四條的型錄代號是 SGC-1、2、3、5,指標規則 SGC-4,加資安 12 條的 SGC-6、7、8、10 到 15、17、18、26(不重複)", codes == want_codes, str(codes))
    fake = [
        {"id": "cs-a", "dir": "rules", "file": "cs-a.yml", "severity": "warning", "message": "沒有代號;改成 await"},
        {"id": "cs-b", "dir": "rules", "file": "cs-b.yml", "severity": "warning", "message": "[API-3]別的型錄的代號;改成 await"},
        {"id": "cs-c", "dir": "rules", "file": "cs-c.yml", "severity": "warning", "message": "[CS-1]選擇點型錄的列號;改成 await"},
        {"id": "x-g", "dir": "rules", "file": "x-g.yml", "severity": "warning", "message": "[SGC-1]前綴不對;改成 await"},
        {"id": "cs-d", "dir": "rules", "file": "other.yml", "severity": "warning", "message": "[SGC-1]檔名跟 id 不同;改成 await"},
        {"id": "cs-ok", "dir": "rules", "file": "cs-ok.yml", "severity": "warning", "message": "[SGC-1]沒問題;改成 await"},
    ]
    got = m.alert_rule_problems(fake, "cs-", "SGC-")
    for rid, key in {"cs-a": "SGC-", "cs-b": "SGC-", "cs-c": "SGC-", "x-g": "cs-", "cs-d": "檔名"}.items():
        check(f"★改壞★ {rid} 要被抓到({key})", any(a == rid and key in b for a, b in got), str([p for p in got if p[0] == rid]))
    check("★對照★ 合格的假規則不報", not any(a == "cs-ok" for a, _b in got), str(got))
    cat = ("# 型錄\n\n## 告警型錄\n\n| 代號 | 規則 id | 級別 | 出處 |\n|---|---|---|---|\n"
           "| SGC-1 | cs-one | 接閘 | CA1031 |\n| SGC-2 | cs-two | 停放 |  |\n\n## 別的節\n\n| SGC-9 | x | x | 別節的不算 |\n")
    fr = [{"id": "cs-one", "dir": "rules", "message": "[SGC-1]x"}, {"id": "cs-two", "dir": "rules-unwired", "message": "[SGC-2]x"},
          {"id": "cs-nine", "dir": "rules-unwired", "message": "[SGC-9]x"}]
    cp = m.alert_catalog_problems(fr, cat, "告警型錄", "SGC-")
    check("S11 型錄有那一列、出處不空 → 不報", cp is not None and not any(a == "cs-one" for a, _b in cp), str(cp))
    check("★改壞★ 型錄那一列出處欄是空的 → 報", cp is not None and any(a == "cs-two" and "出處" in b for a, b in cp), str(cp))
    check("★改壞★ 代號只出現在別的節 → 報型錄沒有這一列", cp is not None and any(a == "cs-nine" and "SGC-9" in b for a, b in cp), str(cp))
    nosec = m.alert_catalog_problems(fr, "# 型錄\n\n## 別的\n", "告警型錄", "SGC-")
    check("S11 型錄沒有明給的〈告警型錄〉節 → 算問題(不是回 None 當沒比對)", nosec == [("<catalog>", "找不到〈告警型錄〉節")], str(nosec))
    real = m.alert_catalog_problems(rules, (_cspack_repo() / _CSCAT_REL).read_text(encoding="utf-8"), "告警型錄", "SGC-")
    check("S11 真型錄有〈告警型錄〉節、四條代號各有一列且出處不空", real == [], str(real))
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    rc, o = _cspack_cli(_cspack_repo(), sg)
    check("S16 真型錄補上節之後共用自檢不再印「沒比對」", rc == 0 and "沒比對" not in o, o[-400:])
    root = _cspack_copy()
    try:
        cp_ = root / _CSCAT_REL
        t = cp_.read_text(encoding="utf-8")
        i = t.find("\n## 告警型錄")
        j = t.find("\n## ", i + 1)
        cp_.write_text(t[:i] + (t[j:] if j >= 0 else "\n"), encoding="utf-8")
        rc, o = _cspack_cli(root, sg)
        check("S11 型錄沒有明給的〈告警型錄〉節 → 共用自檢報「找不到〈告警型錄〉節」、rc1、不印通過",
              i >= 0 and rc == 1 and "<catalog>: 找不到〈告警型錄〉節" in o and "通過" not in o, f"rc={rc} {o[-400:]}")
        rc, o = _cspack_cli(root, sg, "--json")
        import json as _json
        jo = _json.loads(o) if o.strip().startswith("{") else {}
        check("S11 同一個複本 --json → rc1、problems 有那一筆、compared.catalog 是 false",
              rc == 1 and ["<catalog>", "找不到〈告警型錄〉節"] in (jo.get("problems") or []) and (jo.get("compared") or {}).get("catalog") is False, f"rc={rc} {o[-400:]}")
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_csharp_rulepack_message_length():
    """[S20] 規則訊息超過 120 字時共用自檢要報出那條、字數與上限(新增告警閘解析 SARIF 與擋下訊息輸出都截在 120 字);剛好 120 字不報;
    上限就是共用 check.py 的 MSG_MAX(同一個常數、不另寫一份);真規則包每條訊息都在 120 字以內(SGC-5 剛好 120)。
    翻紅釘:拿掉長度檢查 → 121 字那條紅;--alert-pack 另寫一份上限 → 「改 MSG_MAX 會跟著變」那條紅;真規則超過 120 → 真規則那條紅。"""
    print("t_csharp_rulepack_message_length")
    import re as _re
    m = _ktpack()
    rules = m.alert_load_rules(_cspack_repo() / _CSPACK_REL)
    over = [(r["id"], len(r["message"])) for r in rules if len(r["message"]) > 120]
    check("S20 真規則包每條訊息都在 120 字以內", rules != [] and not over, str(over))
    src = (_cspack_repo() / _KTPACK_REL / "check.py").read_text(encoding="utf-8")
    check("S20 共用 check.py 只有一處 MSG_MAX = 120", _re.findall(r"(?m)^MSG_MAX = (\d+)", src) == ["120"] and m.MSG_MAX == 120,
          str(_re.findall(r"(?m)^MSG_MAX = (\d+)", src)))
    head, tail = "[SGC-1]", ";改成 await"
    fill = 120 - len(head) - len(tail)
    fake = [{"id": "cs-long", "dir": "rules", "file": "cs-long.yml", "severity": "warning", "message": head + "長" * (fill + 1) + tail},
            {"id": "cs-edge", "dir": "rules", "file": "cs-edge.yml", "severity": "warning", "message": head + "剛" * fill + tail}]
    check("前置:假規則一條 121 字、一條 120 字", [len(f["message"]) for f in fake] == [121, 120], str([len(f["message"]) for f in fake]))
    got = m.alert_rule_problems(fake, "cs-", "SGC-")
    check("★改壞★ 121 字的訊息要報出字數與上限", any(a == "cs-long" and "121" in b and "120" in b for a, b in got), str(got))
    check("★對照★ 剛好 120 字不報", not any(a == "cs-edge" for a, _b in got), str(got))
    old = m.MSG_MAX
    try:
        m.MSG_MAX = 100
        got2 = m.alert_rule_problems(fake[1:], "cs-", "SGC-")
    finally:
        m.MSG_MAX = old
    check("S20 上限讀的是共用的 MSG_MAX(把它改成 100,120 字那條就被報)", any(a == "cs-edge" and "100" in b for a, b in got2), str(got2))


def t_csharp_rulepack_transactionscope_suppress_shape():
    """[S18] async 方法、async 區域函式、async lambda(含前面還有 static 的 static async lambda)、async 匿名委派(async delegate { … })裡
    明寫 TransactionScopeAsyncFlowOption.Suppress(含完整命名空間)→ 停放設定命中;寫 Enabled、同步方法裡寫 Suppress、同步的 static lambda 與
    同步匿名委派裡寫 Suppress、別的列舉(含名字只是結尾相同的)→ 不報;接閘設定 0 筆。壞例樣本停放設定恰好 5 筆(第 8、15、25、35、45 行)。
    ★已知漏釘現況★:沒寫選項(預設就是 Suppress)不報。預期值:計劃範圍 3 與預期值表 S18;static async lambda 與 async delegate 是代碼審 r1 c6 補的
    (lambda 與匿名委派的 async 都是 modifier 子節點,2026-12-07 用 ast-grep 0.51.2 實跑確認)。翻紅釘:拿掉 inside → 第 10 行紅;
    regex 拿掉命名空間前綴 → 第 6 行紅;拿掉頭錨 → 第 11 行紅;拿掉 lambda 分支 → 第 7、13 行紅;拿掉區域函式分支 → 第 8 行紅;
    lambda 改回只認開頭是 async 的文字 → 第 13 行紅;拿掉匿名委派分支 → 第 14 行紅;lambda 或匿名委派不查 async → 第 15、16 行紅。"""
    print("t_csharp_rulepack_transactionscope_suppress_shape")
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,這支整支沒驗到(CI 有裝會照跑)")
    m = _ktpack()
    rid = "cs-transactionscope-suppress-in-async"
    pack = _cspack_repo() / _CSPACK_REL
    src = ("using System.Threading.Tasks;\nusing System.Transactions;\nclass S\n{\n"
           "    async Task A() { using var s = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress); await Task.Delay(1); }\n"   # 5 報
           "    async Task B() { using var s = new TransactionScope(TransactionScopeOption.Required, System.Transactions.TransactionScopeAsyncFlowOption.Suppress); await Task.Delay(1); }\n"   # 6 報
           "    void C() { System.Func<Task> f = async () => { using var s = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress); await Task.Delay(1); }; }\n"   # 7 報
           "    void D() { async Task L() { using var s = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress); await Task.Delay(1); } }\n"   # 8 報
           "    async Task E() { using var s = new TransactionScope(TransactionScopeAsyncFlowOption.Enabled); await Task.Delay(1); }\n"   # 9 不報
           "    void F() { using var s = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress); }\n"   # 10 不報:同步方法
           "    async Task G() { var x = MyTransactionScopeAsyncFlowOption.Suppress; var y = TransactionScopeOption.Suppress; await Task.Delay(1); }\n"   # 11 不報
           "    async Task H() { using var s = new TransactionScope(); await Task.Delay(1); }\n"   # 12 已知漏:沒寫選項
           "    void I() { System.Func<Task> f = static async () => { using var s = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress); await Task.Delay(1); }; }\n"   # 13 報
           "    void J() { System.Func<Task> f = async delegate { using var s = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress); await Task.Delay(1); }; }\n"   # 14 報
           "    void K() { System.Action f = static () => { using var s = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress); }; }\n"   # 15 不報:同步 lambda
           "    void L() { System.Action f = delegate { using var s = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress); }; }\n"   # 16 不報:同步匿名委派
           "    void N() { System.Func<int, Task> f = async static x => { using var s = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress); await Task.Delay(x); }; }\n"   # 17 報
           "}\n")
    got = _cspack_lines(m, sg, "sgconfig-unwired.yml", src, rid)
    check("S18 async 方法、完整命名空間、async lambda、async 區域函式裡的 Suppress 都報(第 5 到 8 行)", got is not None and {5, 6, 7, 8} <= set(got), str(got))
    check("S18 Enabled、同步方法、別的列舉的 Suppress 不報(第 9 到 11 行)", got is not None and not ({9, 10, 11} & set(got)), str(got))
    check("★已知漏★ 沒寫選項(預設 Suppress)目前不報(第 12 行)", got is not None and 12 not in got, str(got))
    check("S18 static async lambda、async static lambda 裡的 Suppress 報(第 13、17 行)", got is not None and {13, 17} <= set(got), str(got))
    check("S18 async 匿名委派(async delegate)裡的 Suppress 報(第 14 行)", got is not None and 14 in got, str(got))
    check("S18 同步的 static lambda、同步匿名委派裡的 Suppress 不報(第 15、16 行)", got is not None and not ({15, 16} & set(got)), str(got))
    check("S18 恰好七筆(第 5 到 8、13、14、17 行)", got == [5, 6, 7, 8, 13, 14, 17], str(got))
    check("S18 接閘設定掃同一段 0 筆", _cspack_lines(m, sg, "sgconfig.yml", src) == [], "")
    smp = pack / "samples" / "bad" / rid / "SuppressInAsync.cs"
    hit = {cfg: m.alert_scan(sg, pack, cfg, smp) for cfg in ("sgconfig.yml", "sgconfig-review.yml", "sgconfig-unwired.yml")}
    check("S18 壞例樣本:停放設定 5 筆(第 8、15、25、35、45 行;後兩筆是 static async lambda 與 async delegate)、接閘與覆核 0 筆",
          [h[2] for h in hit["sgconfig-unwired.yml"] or []] == [8, 15, 25, 35, 45] and hit["sgconfig.yml"] == [] and hit["sgconfig-review.yml"] == [], str(hit))
    gtxt = (pack / "samples" / "good" / rid / "EnabledInAsync.cs").read_text(encoding="utf-8")
    check("S18 好例含對應的形狀:static async lambda 與 async delegate 用 Enabled、同步匿名委派用 Suppress",
          "static async () =>" in gtxt and "async delegate" in gtxt and gtxt.count("TransactionScopeAsyncFlowOption.Enabled") >= 3
          and "System.Action sync = delegate" in gtxt, gtxt[-600:])
    ghit = m.alert_scan(sg, pack, "sgconfig-unwired.yml", pack / "samples" / "good" / rid)
    check("S18 好例樣本停放設定 0 筆", ghit == [], str(ghit))
    rule = next((r for r in m.alert_load_rules(pack) if r["id"] == rid), {})
    check("S18 規則放停放級、訊息帶型錄代號 SGC-5", rule.get("dir") == "rules-unwired" and m.alert_rule_code(rule, "SGC-") == "SGC-5", str(rule))


def t_csharp_idioms_skill_codes_match_rules():
    """[S17] csharp-idioms 技能文件寫的型錄代號要跟規則檔一致:文件裡出現的 SGC-n 集合,等於文件用「`規則 id`(型錄代號 SGC-n)」
    標註的那些規則在規則檔裡的代號集合;每個標註的代號等於那條規則訊息開頭的代號,標註的 id 要存在。判準住在共用 check.py 的
    skill_problems,--alert-pack --skill 會跑到。預期值的來源是規則檔本身:不在測試裡寫死代號,改壞的文件都從真文件換字產生。
    翻紅釘:只比數量 → 「換成另一條規則的代號」紅;不比標註的代號 → 舊前綴、另一條規則的代號、不存在的代號三條紅;
    不比文件多寫的代號 → 「多寫一個沒標註的代號」紅;不查標註的 id 存不存在 → 不存在 id 那條紅;--alert-pack 沒接 → 複本自檢那條紅。"""
    print("t_csharp_idioms_skill_codes_match_rules")
    import shutil as _sh
    m = _ktpack()
    rules = m.alert_load_rules(_cspack_repo() / _CSPACK_REL)
    code_of = {r["id"]: m.alert_rule_code(r, "SGC-") for r in rules}            # 答案來源:規則檔訊息開頭的代號
    text = _skill_doc_text(_cspack_repo(), _CSSKILL_REL)

    def _tag(rid, code, t):
        for lp, rp in (("(", ")"), ("\uff08", "\uff09")):
            if f"`{rid}`{lp}型錄代號 {code}{rp}" in t:
                return f"`{rid}`{lp}型錄代號 {code}{rp}"
        return ""
    tagged = [(rid, code, _tag(rid, code, text)) for rid, code in sorted(code_of.items()) if code and _tag(rid, code, text)]
    check("★前置★ 真技能文件至少標註一條規則、而且寫的就是規則檔裡的代號", bool(tagged), f"規則檔代號 {code_of};文件標註 {tagged}")
    real = m.skill_problems(rules, text, "cs-", "SGC-")
    check("S17 真技能文件寫的代號跟規則檔一致(0 個問題)", real == [], str(real))
    if not tagged:
        return
    for rid, code, tag in tagged:
        other = sorted(set(code_of.values()) - {code})
        variants = (("舊前綴 CS-", tag.replace(code, code.replace("SGC-", "CS-"))),
                    ("另一條規則的代號", tag.replace(code, other[0]) if other else ""),
                    ("不存在的代號", tag.replace(code, "SGC-999")))
        for what, bad_tag in variants:
            if not bad_tag:
                continue
            got = m.skill_problems(rules, text.replace(tag, bad_tag), "cs-", "SGC-")
            check(f"★改壞★ {rid} 的標註換成{what} → 報這條規則", any(a == rid for a, _b in got), str(got))
    untagged = sorted(set(code_of.values()) - {code for _r, code, _t in tagged}) or ["SGC-999"]
    got = m.skill_problems(rules, text + f"\n另見 {untagged[0]}。\n", "cs-", "SGC-")
    check(f"★改壞★ 文件多寫一個沒標註是哪條規則的代號 {untagged[0]} → 報", any(untagged[0] in b for _a, b in got), str(got))
    got = m.skill_problems(rules, text + "\n`cs-no-such-rule`(型錄代號 SGC-1)\n", "cs-", "SGC-")
    check("★改壞★ 標註的規則 id 在規則檔裡沒有 → 報", any("cs-no-such-rule" in b for _a, b in got), str(got))
    for rid, code, tag in tagged:
        fw = f"`{rid}`\uff08型錄代號 {code}\uff09"
        got = m.skill_problems(rules, text.replace(tag, fw), "cs-", "SGC-")
        check(f"★對照★ {rid} 的標註改用全形括號 → 一樣認得(0 個問題)", got == [], str(got))
    check("★對照★ 文件裡零散的 CS-數字(選擇點列號)不算多寫的代號", m.skill_problems(rules, text + "\n見 CS-48。\n", "cs-", "SGC-") == [], "")
    none = m.skill_problems(rules, "# x\n\n沒有代號\n", "cs-", "SGC-")
    check("★改壞★ 沒寫任何代號的文件 → 每條規則各報一筆「沒有標註」(涵蓋不到;代碼審 r1 t3)",
          sorted(a for a, b in none if "沒有" in b and "標註" in b) == sorted(code_of), str(none))
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    rid, code, tag = tagged[0]
    root = _cspack_copy()
    try:
        (root / _CSSKILL_REL).write_text(text.replace(tag, tag.replace(code, code.replace("SGC-", "CS-"))), encoding="utf-8")
        rc, o = _cspack_cli(root, sg)
        check("★改壞★ 複本的技能文件寫回舊前綴 → 共用自檢報出來、rc1(--skill 有接)", rc == 1 and f"{rid}: 技能文件寫的型錄代號是" in o, o[:500])
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_csharp_rulepack_rules_have_ignores():
    """[S22] 每條 C# 告警規則檔都帶規則層 ignores,而且只用檔名、不用目錄名(代碼審 r1 c1):清單是 _CSPACK_IGNORES 那八項產生碼檔名
    (Roslyn 的檔名慣例加 SDK 寫進 obj/ 的兩種);--require-ignores 下缺任何一項自檢要報出那條規則並 rc1(八項逐項拿掉各驗一次),
    不帶這個參數時不查(Kotlin 不變);規則檔不准再有 /obj/、/bin/ 這種目錄名 glob。
    翻紅釘:拿掉 --require-ignores 的判斷 → 改壞那條紅;必備清單少一項 → 那一項的「逐項」紅、「跟計劃一致」紅;規則檔放回 **/bin/** → 目錄名那條紅。"""
    print("t_csharp_rulepack_rules_have_ignores")
    import shutil as _sh
    m = _ktpack()
    rules = m.alert_load_rules(_cspack_repo() / _CSPACK_REL)
    miss = {r["id"]: [g for g in _CSPACK_IGNORES if g not in r.get("ignores", [])] for r in rules}
    check("S22 真規則包每個規則檔都帶齊八項檔名 ignores", rules != [] and not any(miss.values()), str(miss))
    check("S22 共用 check.py 要求的清單跟計劃一致(八項、同順序)", tuple(m.ALERT_REQUIRED_IGNORES) == _CSPACK_IGNORES, str(m.ALERT_REQUIRED_IGNORES))
    dirglob = {r["id"]: [g for g in r.get("ignores", []) if "/obj/" in g or "/bin/" in g or g.rstrip("*").endswith("/")] for r in rules}
    check("S22 規則檔的 ignores 沒有目錄名 glob(**/obj/**、**/bin/** 會被祖先目錄命中、整條規則靜默失效)", not any(dirglob.values()), str(dirglob))
    check("S22 必備清單本身也沒有目錄名 glob", not [g for g in m.ALERT_REQUIRED_IGNORES if "/obj/" in g or "/bin/" in g], str(m.ALERT_REQUIRED_IGNORES))
    full = {"id": "cs-full", "ignores": list(_CSPACK_IGNORES)}
    check("★對照★ 八項帶齊的假規則不報", m.alert_ignores_problems([full]) == [], str(m.alert_ignores_problems([full])))
    for g in _CSPACK_IGNORES:
        got = m.alert_ignores_problems([{"id": "cs-less", "ignores": [x for x in _CSPACK_IGNORES if x != g]}])
        check(f"★改壞★ 逐項:ignores 少了 {g} → 報那條規則、點名缺的那一項", got == [("cs-less", "規則層 ignores 缺:" + g)], str(got))
    got = m.alert_ignores_problems([{"id": "cs-old", "ignores": ["**/obj/**", "**/bin/**", "**/*.g.cs", "**/*.Designer.cs"]}])
    check("★改壞★ 還在用舊的四項(含目錄名)→ 報缺另外六項", len(got) == 1 and got[0][0] == "cs-old" and got[0][1].count("、") == 5
          and "**/*.g.i.cs" in got[0][1] and "**/TemporaryGeneratedFile_*" in got[0][1], str(got))
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    root = _cspack_copy()
    try:
        f = root / _CSPACK_REL / "rules" / "cs-empty-catch.yml"
        t = f.read_text(encoding="utf-8")
        f.write_text(t.replace('"**/*.g.i.cs", ', ""), encoding="utf-8")
        check("前置:改壞的規則檔真的少了 **/*.g.i.cs", t != f.read_text(encoding="utf-8") and "**/*.g.i.cs" not in f.read_text(encoding="utf-8"), "")
        rc, o = _cspack_cli(root, sg)
        check("★改壞★ --require-ignores 下缺 **/*.g.i.cs → 報那條規則、rc1", rc == 1 and "cs-empty-catch: 規則層 ignores 缺:**/*.g.i.cs" in o, o[:500])
        rc2, o2 = _cspack_cli(root, sg, flags=False)
        check("★對照★ 不帶 --require-ignores(預設關)→ 不查 ignores、rc0", rc2 == 0 and "ignores" not in o2, f"rc={rc2} {o2[:500]}")
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_csharp_rulepack_ignores_filename_only():
    """[S22](代碼審 r1 c1)規則層 ignores 只認產生碼的檔名、不認目錄名:
    ① 專案放在祖先目錄叫 bin 或 obj 的地方,用接閘設定、絕對路徑掃(回合結束檢查就是傳絕對路徑)照樣命中——舊的 **/bin/**、**/obj/** 會讓整條規則 0 筆;
    ② 每一種產生碼檔名(.g.cs、.g.i.cs、.generated.cs、.designer.cs、.Designer.cs、TemporaryGeneratedFile_ 開頭、.AssemblyInfo.cs、
       .AssemblyAttributes.cs)被略過,放在一般目錄或 obj/ 底下都一樣;名字只是像的(AssemblyInfo.cs、g.cs、Designer.cs、Bg.cs)照報;
    ③ 專案自己的 obj/、bin/ 底下一般檔名的 .cs 會被報——建置資料夾不靠規則擋,靠專案 .gitignore(技能文件的先決條件),這裡釘現況;
    ④ 四條規則都一樣(停放級三條各拿自己的壞例放進 bin 祖先與產生碼檔名驗);
    ⑤ 整條回合結束的路走一次:repo 建在 …/bin/app 底下,lint-new --worktree 照樣擋新增的空 catch。
    檔名用不同的主檔名(macOS 檔案系統不分大小寫,同名不同大小寫會是同一支檔)。
    翻紅釘:規則檔放回 **/bin/**、**/obj/** → ①④⑤紅、③紅;八項檔名 glob 任拿掉一項 → ② 那一種檔名紅。"""
    print("t_csharp_rulepack_ignores_filename_only")
    import shutil as _sh
    import time as _t
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,這支整支沒驗到(CI 有裝會照跑)")
    m = _ktpack()
    pack = _cspack_repo() / _CSPACK_REL
    body = "class A { void M() { try { F(); } catch { } } }\n"
    gen = ("Api.g.cs", "Xaml.g.i.cs", "Model.generated.cs", "Form1.designer.cs", "Form2.Designer.cs", "TemporaryGeneratedFile_036C0B5B.cs",
           "App.AssemblyInfo.cs", ".NETCoreApp,Version=v8.0.AssemblyAttributes.cs")
    plain = ("Z.cs", "AssemblyInfo.cs", "g.cs", "Designer.cs", "Bg.cs", "Generated.cs")
    check("前置:八種產生碼檔名各對到必備清單的一項(一項一種、不多不少)", len(gen) == len(_CSPACK_IGNORES) == 8, str(_CSPACK_IGNORES))
    d = Path(tempfile.mkdtemp(prefix="gctl-csign-")).resolve()
    try:
        for base in ("ok/app/src", "bin/app/src", "obj/app2/src", "ok/app/obj/Debug/net8.0", "ok/app/bin/Debug"):
            (d / base).mkdir(parents=True)
            for n in (*gen, *plain):
                (d / base / n).write_text(body, encoding="utf-8")

        def hit(base, names):
            """用接閘設定、逐檔絕對路徑掃 base 底下的 names → 命中的檔名(排序);掃描失敗回 None。"""
            out = []
            for n in names:
                got = m.alert_scan(sg, pack, "sgconfig.yml", d / base / n)
                if got is None:
                    return None
                out += [n for h in got if h[0] == "cs-empty-catch"]
            return sorted(out)
        check("★對照★ 一般目錄:一般檔名六支都報", hit("ok/app/src", plain) == sorted(plain), str(hit("ok/app/src", plain)))
        check("S22① 祖先目錄叫 bin:絕對路徑掃,一般檔名六支照樣都報(不是 0 筆)", hit("bin/app/src", plain) == sorted(plain), str(hit("bin/app/src", plain)))
        check("S22① 祖先目錄叫 obj:絕對路徑掃,一般檔名六支照樣都報(不是 0 筆)", hit("obj/app2/src", plain) == sorted(plain), str(hit("obj/app2/src", plain)))
        for n in gen:
            got = [hit(b, (n,)) for b in ("ok/app/src", "bin/app/src", "ok/app/obj/Debug/net8.0")]
            check(f"S22② 產生碼檔名 {n} 被略過(一般目錄、bin 祖先、專案 obj/ 底下都 0 筆)", got == [[], [], []], str(got))
        check("S22③ 專案自己的 obj/、bin/ 底下一般檔名照報(建置資料夾靠 .gitignore、不靠規則;釘現況)",
              hit("ok/app/obj/Debug/net8.0", ("Z.cs",)) == ["Z.cs"] and hit("ok/app/bin/Debug", ("Z.cs",)) == ["Z.cs"], "")
        whole = m.alert_scan(sg, pack, "sgconfig.yml", d / "bin")
        names = sorted(Path(h[1]).name for h in whole or [])
        check("S22① 整個目錄掃 …/bin/(目錄當目標):報的正好是一般檔名六支、八種產生碼都不在", names == sorted(plain), str(names))
        for rid, lvl in _CSPACK_LEVELS.items():
            cfg = dict(m.ALERT_LEVELS)[lvl]
            src = sorted((pack / "samples" / "bad" / rid).glob("*.cs"))[0].read_text(encoding="utf-8")
            for sub in ("bin/app/src", "obj/app2/src"):
                (d / sub / "Rule.cs").write_text(src, encoding="utf-8")
                (d / sub / "Rule.g.cs").write_text(src, encoding="utf-8")
                a = m.alert_scan(sg, pack, cfg, d / sub / "Rule.cs")
                b = m.alert_scan(sg, pack, cfg, d / sub / "Rule.g.cs")
                check(f"S22④ {rid}:祖先目錄 {sub.split('/')[0]} 底下的一般檔名照中、.g.cs 略過",
                      bool(a) and {h[0] for h in a} == {rid} and b == [], f"{a} | {b}")
    finally:
        _sh.rmtree(d, ignore_errors=True)
    helper = Path(tempfile.mkdtemp(prefix="gctl-cswth-"))
    root, _git = _cswt_repo(under="bin/app")
    try:
        check("前置:臨時 repo 的祖先目錄真的有一層叫 bin", "bin" in root.resolve().parts[:-1], str(root))
        since = _t.time()
        _lwt_put(root, "src/App/Svc.cs", _CSWT_OLD + _CSWT_NEW, since + 5)
        _lwt_put(root, "src/App/Gen.g.cs", _CSWT_NEW.replace("NewSvc", "GenSvc"), since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json", path=_cswt_real_path(sg))
        j = _lwt_json(r)
        new = [(c.get("file"), c.get("line"), c.get("rule")) for c in j.get("new") or []]
        check("S22⑤ repo 在 …/bin/app 底下:回合內新增的空 catch 照樣擋(blocked、rc1)",
              j.get("status") == "blocked" and r.returncode == 1, f"rc={r.returncode} {(r.stdout + r.stderr)[-800:]}")
        check("S22⑤ 只列 src/App/Svc.cs 那一處;同回合新增的 Gen.g.cs(產生碼檔名)不列", new == [("src/App/Svc.cs", 8, "cs-empty-catch")], str(new))
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        _sh.rmtree(root.parents[1], ignore_errors=True)


def t_csharp_rulepack_catalog_table_checks():
    """[S11](代碼審 r1 a1、c5、c3、c4)型錄〈告警型錄〉那張表對規則檔:
    讀表走共用的 section_table(跟情境決策表、選擇點表同一支),所以欄位數跟表頭不同的列會報;「規則 id」欄的 id 要是規則檔裡有的、
    而且那條規則訊息開頭的代號就是這一列的代號;「級別」欄要等於規則所在目錄對應的級(rules=接閘、rules-review=覆核、rules-unwired=停放);
    --catalog 的檔不是 UTF-8 → 報成一行「<catalog>: …」、rc1、不噴 traceback。預期值來源:型錄節首那段對級別的定義、規則檔所在目錄。
    翻紅釘:讀表不走 section_table(自己切格)→ 多一格那條紅、「同一支」那條紅;不比規則 id → ②③紅;不比級別 → ④紅;不接 UnicodeDecodeError → ⑥紅。"""
    print("t_csharp_rulepack_catalog_table_checks")
    import inspect as _inspect
    import json as _json
    import shutil as _sh
    m = _ktpack()
    rules = m.alert_load_rules(_cspack_repo() / _CSPACK_REL)
    real = (_cspack_repo() / _CSCAT_REL).read_text(encoding="utf-8")
    check("前置:真型錄對真規則包 0 個問題", m.alert_catalog_problems(rules, real, "告警型錄", "SGC-") == [], "")
    check("a1 alert_catalog_problems 讀表走共用的 section_table(不自己切節、取表頭、切格)",
          "section_table(" in _inspect.getsource(m.alert_catalog_problems) and "_cells(" not in _inspect.getsource(m.alert_catalog_problems)
          and "_table_header(" not in _inspect.getsource(m.alert_catalog_problems), "")
    row = {r["id"]: next((ln for ln in real.splitlines() if ln.startswith("| ") and f"`{r['id']}`" in ln and ln.split("|")[1].strip().startswith("SGC-")), "")
           for r in rules}
    check("前置:真型錄每條規則各找得到自己那一列(列數等於規則檔數)", all(row.values()) and len(set(row.values())) == len(rules) == len(_CSPACK_LEVELS),
          str(row)[:300])
    lvl_of = {r["id"]: _CSPACK_LEVEL_NAMES[r["dir"]] for r in rules}
    check("前置:真型錄每列的級別欄就是規則所在目錄對應的級", all(f"| {lvl_of[rid]} |" in ln for rid, ln in row.items()), str(lvl_of))

    def probs(text):
        return m.alert_catalog_problems(rules, text, "告警型錄", "SGC-")
    ln2 = row["cs-async-void"]
    got = probs(real.replace(ln2, ln2 + " 多餘欄 |"))
    check("★改壞★① SGC-2 那一列多塞一格 → 報欄位數 7、應為 6", ("SGC-2", "告警型錄欄位數 7,應為 6") in got, str(got))
    check("★改壞★① 欄位數不對的那一列只報這一筆(不再重報「沒有 SGC-2 這一列」)", got == [("SGC-2", "告警型錄欄位數 7,應為 6")], str(got))
    got = probs(real.replace(ln2, ln2.rsplit("|", 2)[0] + "|"))
    check("★改壞★① SGC-2 那一列少一格 → 報欄位數 5、應為 6(短列不再被吞掉)", ("SGC-2", "告警型錄欄位數 5,應為 6") in got, str(got))
    ln1 = row["cs-empty-catch"]
    got = probs(real.replace(ln1, ln1.replace("`cs-empty-catch`", "`cs-nonexistent`")))
    check("★改壞★② SGC-1 那一列的規則 id 改成規則檔沒有的 → 報、點名那個 id", any("cs-nonexistent" in b and "SGC-1" in b for _a, b in got), str(got))
    got = probs(real.replace(ln1, ln1.replace("`cs-empty-catch`", "`cs-async-void`")))
    check("★改壞★③ SGC-1 那一列的規則 id 改成別條規則(存在、但代號是 SGC-2)→ 報兩邊對不上",
          any(a == "cs-async-void" and "SGC-1" in b and "SGC-2" in b for a, b in got), str(got))
    for rid, ln in row.items():
        wrong = "停放" if lvl_of[rid] == "接閘" else "接閘"
        bad = ln.replace(f"| {lvl_of[rid]} |", f"| {wrong} |", 1)
        got = probs(real.replace(ln, bad))
        check(f"★改壞★④ {rid} 那一列級別改成「{wrong}」→ 報這條規則、寫出應該是「{lvl_of[rid]}」",
              bad != ln and any(a == rid and "級別" in b and wrong in b and lvl_of[rid] in b for a, b in got), str(got))
    got = probs(real.replace(ln1, ln1.replace("| 接閘 |", "| 覆核 |", 1)))
    check("★改壞★④ 接閘的規則型錄寫成「覆核」也報(不是只分接閘與停放)", any(a == "cs-empty-catch" and "級別" in b for a, b in got), str(got))
    moved = [dict(r, dir="rules-review") if r["id"] == "cs-task-result" else r for r in rules]
    got = m.alert_catalog_problems(moved, real, "告警型錄", "SGC-")
    check("★改壞★④ 規則搬到覆核級、型錄還寫停放 → 報(預期值跟著規則所在目錄走)", any(a == "cs-task-result" and "覆核" in b for a, b in got), str(got))
    got = probs(real.replace(ln1, ln1.replace("`cs-empty-catch`", "`cs-nonexistent`").rsplit("|", 2)[0] + "|  |"))
    check("★改壞★② 規則 id 不存在、出處又是空的那一列 → 出處那筆歸到 <catalog>(沒有規則可歸)",
          ("<catalog>", "型錄 SGC-1 那一列的出處欄是空的") in got and any(a == "<catalog>" and "cs-nonexistent" in b for a, b in got)
          and ("cs-empty-catch", "型錄〈告警型錄〉沒有 SGC-1 這一列") not in got, str(got))
    got = probs(real.replace(ln1 + "\n", ""))
    check("★改壞★ 整列拿掉 → 報那條規則「型錄沒有 SGC-1 這一列」、只這一筆", got == [("cs-empty-catch", "型錄〈告警型錄〉沒有 SGC-1 這一列")], str(got))
    got = probs(real.replace("| 代號 | 規則 id | 級別 |", "| 代號 | 規則 | 級別 |"))
    check("★改壞★⑤ 表頭缺「規則 id」欄 → 報表頭缺欄", any(a == "<catalog>" and "表頭缺欄" in b and "規則 id" in b for a, b in got), str(got))
    got = probs(real.replace("| 代號 | 規則 id | 級別 |", "| 代號 | 規則 id | 等級 |"))
    check("★改壞★⑤ 表頭缺「級別」欄 → 報表頭缺欄", any(a == "<catalog>" and "表頭缺欄" in b and "級別" in b for a, b in got), str(got))
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    roots = [_cspack_copy() for _ in range(4)]
    try:
        ra, rb, rc_, rd = roots
        (ra / _CSCAT_REL).write_text(real.replace(ln2, ln2 + " 多餘欄 |"), encoding="utf-8")
        code, o = _cspack_cli(ra, sg)
        check("★改壞★① 整包:型錄某列多塞一格 → 報欄位數、rc1、不印通過", code == 1 and "SGC-2: 告警型錄欄位數 7,應為 6" in o and "通過" not in o, f"rc={code} {o[:500]}")
        (rb / _CSCAT_REL).write_text(real.replace(ln1, ln1.replace("`cs-empty-catch`", "`cs-nonexistent`").replace("| 接閘 |", "| 停放 |", 1)), encoding="utf-8")
        code, o = _cspack_cli(rb, sg)
        check("★改壞★② 整包:席位重現的那一列(| SGC-1 | `cs-nonexistent` | 停放 |)→ rc1、不印通過", code == 1 and "cs-nonexistent" in o and "通過" not in o, f"rc={code} {o[:500]}")
        (rc_ / _CSCAT_REL).write_text(real.replace(ln1, ln1.replace("| 接閘 |", "| 停放 |", 1)), encoding="utf-8")
        code, o = _cspack_cli(rc_, sg)
        check("★改壞★④ 整包:接閘的規則型錄寫成停放 → 報那條規則、rc1", code == 1 and "cs-empty-catch: 型錄 SGC-1 那一列的級別" in o, f"rc={code} {o[:500]}")
        (rd / _CSCAT_REL).write_bytes(real.encode("utf-8") + b"\xff\xfe\n")
        code, o = _cspack_cli(rd, sg)
        check("★改壞★⑥ 整包:型錄檔不是 UTF-8 → 報成一行「<catalog>: 型錄檔不是 UTF-8…」、rc1、沒有 traceback、不印通過",
              code == 1 and "<catalog>: 型錄檔不是 UTF-8" in o and "Traceback" not in o and "通過" not in o, f"rc={code} {o[-500:]}")
        code, o = _cspack_cli(rd, sg, "--json")
        jo = _json.loads(o) if o.strip().startswith("{") else {}
        check("★改壞★⑥ --json 同樣接得住:rc1、problems 有 <catalog> 那一筆、compared.catalog 是 false",
              code == 1 and any(a == "<catalog>" and "UTF-8" in b for a, b in jo.get("problems") or []) and (jo.get("compared") or {}).get("catalog") is False,
              f"rc={code} {o[-400:]}")
    finally:
        for x in roots:
            _sh.rmtree(x, ignore_errors=True)


def t_csharp_idioms_skill_covers_all_rules():
    """[S17](代碼審 r1 c5 後半、t3、c3、c4)技能文件要涵蓋規則包裡每一條規則:每條規則都要有「`規則 id`(型錄代號 X)」標註,
    整段標註拿掉、或只拿掉其中一條的,共用自檢要報出缺的那條並 rc1;--skill 明給但檔不在 → 算問題、rc1(跟 --catalog 檔不在一致,
    不再印「沒比對」放行);--skill 的檔不是 UTF-8 → 報成一行「<skill>: …」、rc1、不噴 traceback。預期值的來源是規則檔清單本身。
    翻紅釘:不查涵蓋 → 逐條拿掉那幾條紅;檔不在當沒比對 → 檔不在那條紅;不接 UnicodeDecodeError → 非 UTF-8 那條紅。"""
    print("t_csharp_idioms_skill_covers_all_rules")
    import json as _json
    import re as _re
    import shutil as _sh
    m = _ktpack()
    rules = m.alert_load_rules(_cspack_repo() / _CSPACK_REL)
    code_of = {r["id"]: m.alert_rule_code(r, "SGC-") for r in rules}
    text = _skill_doc_text(_cspack_repo(), _CSSKILL_REL)
    tags = {rid: f"`{rid}`(型錄代號 {code})" for rid, code in code_of.items()}
    check("前置:真技能文件每條規則的標註各出現恰好一次(條數等於規則檔數)", len(tags) == len(_CSPACK_LEVELS) and all(text.count(tg) == 1 for tg in tags.values()),
          str({rid: text.count(tg) for rid, tg in tags.items()}))
    check("S17 真技能文件涵蓋每一條規則(0 個問題)", m.skill_problems(rules, text, "cs-", "SGC-") == [], str(m.skill_problems(rules, text, "cs-", "SGC-")))
    for rid, tg in tags.items():
        cut = text.replace(tg, f"`{rid}`")                       # 標註拿掉、代號也不留(留著會先被「多寫的代號」那條報,看不出涵蓋有沒有查)
        got = m.skill_problems(rules, cut, "cs-", "SGC-")
        check(f"★改壞★ 拿掉 {rid} 的標註 → 報這條規則沒有標註、而且只報它", [a for a, b in got if "沒有" in b and "標註" in b] == [rid]
              and all(a == rid for a, _b in got), str(got))
    cut_all = _re.sub(r"[((]型錄代號 SGC-\d+[))]", "", text)
    got = m.skill_problems(rules, cut_all, "cs-", "SGC-")
    check("★改壞★ 整份文件的標註全拿掉 → 四條規則各報一筆", sorted(a for a, b in got if "標註" in b) == sorted(code_of), str(got))
    extra = [*rules, {"id": "cs-new-rule", "dir": "rules-unwired", "file": "cs-new-rule.yml", "severity": "warning", "message": "[SGC-77]新規則;改成 x"}]
    got = m.skill_problems(extra, text, "cs-", "SGC-")
    check("★改壞★ 規則包多一條規則、文件沒跟著寫 → 報那條新規則", [a for a, b in got if "標註" in b] == ["cs-new-rule"], str(got))
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    roots = [_cspack_copy() for _ in range(3)]
    try:
        ra, rb, rc_ = roots
        rid = "cs-task-result"
        (ra / _CSSKILL_REL).write_text(text.replace(tags[rid], f"`{rid}`"), encoding="utf-8")
        code, o = _cspack_cli(ra, sg)
        check("★改壞★ 整包:技能文件拿掉一條停放級規則的標註 → 報那條、rc1、不印通過",
              code == 1 and f"{rid}: 技能文件沒有" in o and "通過" not in o, f"rc={code} {o[:500]}")
        (rb / _CSSKILL_REL).unlink()
        code, o = _cspack_cli(rb, sg)
        check("★改壞★ 整包:--skill 明給但檔不在 → 報「<skill>: 技能文件不在」、rc1、不印通過、不印沒比對",
              code == 1 and "<skill>: 技能文件不在" in o and "通過" not in o and "沒比對" not in o, f"rc={code} {o[:500]}")
        code, o = _cspack_cli(rb, sg, "--json")
        jo = _json.loads(o) if o.strip().startswith("{") else {}
        check("★改壞★ --json:檔不在 → rc1、problems 有 <skill> 那一筆、compared.skill 是 false",
              code == 1 and any(a == "<skill>" and "不在" in b for a, b in jo.get("problems") or []) and (jo.get("compared") or {}).get("skill") is False,
              f"rc={code} {o[-400:]}")
        (rc_ / _CSSKILL_REL).write_bytes(text.encode("utf-8") + b"\xff\xfe\n")
        code, o = _cspack_cli(rc_, sg)
        check("★改壞★ 整包:技能文件不是 UTF-8 → 報成一行「<skill>: 技能文件不是 UTF-8…」、rc1、沒有 traceback、不印通過",
              code == 1 and "<skill>: 技能文件不是 UTF-8" in o and "Traceback" not in o and "通過" not in o, f"rc={code} {o[-500:]}")
        code, o = _cspack_cli(_cspack_repo(), sg, "--json")
        jo = _json.loads(o) if o.strip().startswith("{") else {}
        check("★對照★ 真包 --json:rc0、兩邊都比對了(compared 兩個都是 true)", code == 0 and jo.get("compared") == {"catalog": True, "skill": True}, f"rc={code} {o[-300:]}")
    finally:
        for x in roots:
            _sh.rmtree(x, ignore_errors=True)


def t_kotlin_rulepack_sample_owner_root():
    """(代碼審 r1 a2)「命中檔屬於哪條規則的樣本」只有 _sample_owner 一支:Kotlin 整套不給根目錄(預設就是自檢程式所在的規則包),
    --alert-pack 給規則包目錄;不再另有 _alert_owner。Kotlin 的判法不變:相對路徑照 samples/<kind>/<規則 id>/… 取,絕對路徑要在規則包底下,
    祖先目錄叫 samples 不影響;給了根目錄時絕對路徑以那個根為準,不在它底下的回空字串。
    翻紅釘:預設根不是 HERE → Kotlin 那幾條紅;給了根卻還拿 HERE 比 → C# 那幾條紅;不比 kind → kind 那條紅;又另寫一支 → 只有一支那條紅。"""
    print("t_kotlin_rulepack_sample_owner_root")
    import shutil as _sh
    m = _ktpack()
    src = (_cspack_repo() / _KTPACK_REL / "check.py").read_text(encoding="utf-8")
    check("a2 沒有另寫的 _alert_owner,歸屬只有 _sample_owner 一支", "_alert_owner" not in src and src.count("def _sample_owner(") == 1, "")
    here = m.HERE
    check("Kotlin 預設:相對路徑 samples/bad/<id>/x.kt → <id>", m._sample_owner("samples/bad/kt-x/A.kt", "bad") == "kt-x", "")
    check("Kotlin 預設:kind 不同 → 空字串", m._sample_owner("samples/bad/kt-x/A.kt", "good") == "", "")
    check("Kotlin 預設:絕對路徑在規則包底下 → <id>", m._sample_owner(str(here / "samples" / "good" / "kt-y" / "sub" / "B.kt"), "good") == "kt-y", "")
    check("Kotlin 預設:絕對路徑不在規則包底下 → 空字串", m._sample_owner("/nowhere/samples/good/kt-y/B.kt", "good") == "", "")
    check("Kotlin 預設:路徑不在 samples/ 底下 → 空字串", m._sample_owner("rules/kt-x.yml", "bad") == "" and m._sample_owner("samples/bad", "bad") == "", "")
    d = Path(tempfile.mkdtemp(prefix="gctl-csowner-")).resolve()
    try:
        pack = d / "samples" / "pack"                              # 祖先目錄剛好叫 samples:只看規則包底下那一段
        f = pack / "samples" / "good" / "cs-a" / "X.cs"
        f.parent.mkdir(parents=True)
        f.write_text("class X { }\n", encoding="utf-8")
        check("給根目錄:絕對路徑在那個包底下 → <id>(祖先目錄叫 samples 不影響)", m._sample_owner(str(f), "good", pack) == "cs-a", "")
        check("給根目錄:kind 不同 → 空字串", m._sample_owner(str(f), "bad", pack) == "", "")
        check("給根目錄:相對路徑先接上自檢程式所在目錄(掃描時的工作目錄)再比——不在那個包底下 → 空字串(不是照字面取出 cs-a)",
              m._sample_owner("samples/good/cs-a/X.cs", "good", pack) == "", "")
        check("★對照★ 同一個相對路徑不給根(Kotlin 整套)→ 照字面取(現行行為)", m._sample_owner("samples/good/cs-a/X.cs", "good") == "cs-a", "")
        check("給根目錄:同一個絕對路徑不給根(拿 HERE 比)→ 空字串(證明根目錄參數真的有用到)", m._sample_owner(str(f), "good") == "", "")
        check("給根目錄:Kotlin 包底下的絕對路徑、根給別的包 → 空字串", m._sample_owner(str(here / "samples" / "good" / "kt-y" / "B.kt"), "good", pack) == "", "")
    finally:
        _sh.rmtree(d, ignore_errors=True)
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    ra, rb = _cspack_copy(), _cspack_copy()
    try:
        (ra / _CSPACK_REL / "samples" / "good" / "cs-async-void" / "Extra.cs").write_text("class X { void M() { try { F(); } catch { } } }\n", encoding="utf-8")
        code, o = _cspack_cli(ra, sg)
        check("整包:好例被別條規則命中 → 問題歸到那個好例所屬的規則(cs-async-void)、不是 <pack>",
              code == 1 and "cs-async-void: 好例 Extra.cs 第 1 行被 cs-empty-catch 命中(sgconfig.yml)" in o and "<pack>: 好例" not in o, o[:500])
        (rb / _CSPACK_REL / "samples" / "good" / "cs-task-result" / "review-fp-Nothing.cs").write_text("class N { }\n", encoding="utf-8")
        code, o = _cspack_cli(rb, sg)
        check("整包:review-fp- 檔沒被停放級命中 → 問題歸到它所屬的規則(cs-task-result)",
              code == 1 and "cs-task-result: review-fp-Nothing.cs 以 review-fp- 開頭卻沒被停放級命中" in o, o[:500])
    finally:
        _sh.rmtree(ra, ignore_errors=True)
        _sh.rmtree(rb, ignore_errors=True)


def t_csharp_rulepack_no_own_check_py():
    """[S23] configs/ast-grep/csharp/ 底下不准有 check.py(或任何 .py):自檢只走共用的 kotlin-android/check.py --alert-pack,
    兩份判準會漂(Systems/csharp規則包 的 WHY 不選「替 C# 另寫一支自檢程式」)。翻紅釘:放回原型的 csharp/check.py → 紅。"""
    print("t_csharp_rulepack_no_own_check_py")
    pack = _cspack_repo() / _CSPACK_REL
    check("前置:C# 告警包目錄存在", pack.is_dir(), str(pack))
    py = sorted(str(p.relative_to(pack)) for p in pack.rglob("*.py"))
    check("S23 C# 告警包目錄裡沒有 check.py 或其他 .py", py == [], str(py))
    check("S23 共用自檢程式在 kotlin-android/check.py、有 --alert-pack 模式",
          "--alert-pack" in (_cspack_repo() / _KTPACK_REL / "check.py").read_text(encoding="utf-8"), "")


def t_csharp_rulepack_dir_severity():
    """[S24] 目錄對應嚴重度(Kotlin 的 _DIR_SEVERITY,--alert-pack 一併適用):rules/ 只收 error/warning、rules-review/ 只收 info、
    rules-unwired/ 收各級;放錯目錄共用自檢報出那條、rc1。翻紅釘:--alert-pack 不查嚴重度 → ①②③紅;rules-unwired 也限級 → 對照紅。"""
    print("t_csharp_rulepack_dir_severity")
    import shutil as _sh
    m = _ktpack()
    fake = [{"id": "cs-i", "dir": "rules", "file": "cs-i.yml", "severity": "info", "message": "[SGC-1]x;改成 y"},
            {"id": "cs-h", "dir": "rules", "file": "cs-h.yml", "severity": "hint", "message": "[SGC-1]x;改成 y"},
            {"id": "cs-w", "dir": "rules-review", "file": "cs-w.yml", "severity": "warning", "message": "[SGC-1]x;改成 y"},
            {"id": "cs-e", "dir": "rules-review", "file": "cs-e.yml", "severity": "error", "message": "[SGC-1]x;改成 y"},
            {"id": "cs-u", "dir": "rules-unwired", "file": "cs-u.yml", "severity": "info", "message": "[SGC-1]x;改成 y"},
            {"id": "cs-u2", "dir": "rules-unwired", "file": "cs-u2.yml", "severity": "hint", "message": "[SGC-1]x;改成 y"},
            {"id": "cs-ok", "dir": "rules", "file": "cs-ok.yml", "severity": "error", "message": "[SGC-1]x;改成 y"}]
    got = m.alert_rule_problems(fake, "cs-", "SGC-")
    for rid in ("cs-i", "cs-h", "cs-w", "cs-e"):
        check(f"S24 {rid} 嚴重度跟目錄不符 → 報", any(a == rid and "只收" in b for a, b in got), str([p for p in got if p[0] == rid]))
    check("★對照★ rules-unwired/ 放 info、hint 不報;rules/ 放 error 不報", not any(a in ("cs-u", "cs-u2", "cs-ok") for a, _b in got), str(got))
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    ra, rb = _cspack_copy(), _cspack_copy()
    try:
        f = ra / _CSPACK_REL / "rules" / "cs-empty-catch.yml"
        f.write_text(f.read_text(encoding="utf-8").replace("severity: warning", "severity: info"), encoding="utf-8")
        rc, o = _cspack_cli(ra, sg)
        check("S24 整包:rules/ 放 severity: info → 報那條、rc1", rc == 1 and "cs-empty-catch: rules/ 只收" in o, o[:500])
        g = rb / _CSPACK_REL / "rules-unwired" / "cs-async-void.yml"
        g.write_text(g.read_text(encoding="utf-8").replace("severity: warning", "severity: info"), encoding="utf-8")
        rc, o = _cspack_cli(rb, sg)
        check("★對照★ 整包:rules-unwired/ 放 info → 不報、rc0", rc == 0 and "只收" not in o, f"rc={rc} {o[:500]}")
    finally:
        _sh.rmtree(ra, ignore_errors=True)
        _sh.rmtree(rb, ignore_errors=True)


def t_kotlin_rulepack_check_unchanged_by_alert_pack():
    """[S21] 共用 check.py 加了 --alert-pack 之後,不帶它的 Kotlin 整套自檢與 --choice-pack 行為不變:新參數只在 --alert-pack 下讀,
    多塞那些參數時輸出與離開碼逐字相同,而且兩者照舊通過;帶 --alert-pack 缺 --rules、同一個參數給兩次、前綴組合跟 Kotlin 預設完全相同、
    --catalog 與 --catalog-section 只給一個、規則包目錄不在時以 2 結束並印用法。對照基準:加參數模式之前的輸出快照
    (2026-12-07 實作前取:Kotlin 整套「規則 227 條,問題 0 個」rc0、--choice-pack「選擇點表 69 列,乾節點規則 3 列,問題 0 個」rc0,
    實作後逐字比對相同,記在計劃〈實測〉);規則數會隨 Kotlin 包增減,這裡只釘「問題 0 個」與「多給參數不改輸出」。
    另釘絕對錨點(代碼審 r1 t2):Kotlin 整套通過時輸出的形狀(行數、每行的樣式、--json 的鍵與型別)、規則數等於規則檔條數;
    Kotlin 複本改壞一條規則訊息、多放一條規則時問題數不是 0、規則數多一條、rc1。
    翻紅釘:主流程改看 --rules 或 --id-prefix 就進新模式 → 多塞參數那兩條紅;參數驗證拿掉 → rc2 那幾條紅;
    預設路徑多印一行 → 形狀那條紅;輸出寫死「問題 0 個」或規則數寫死 → 改壞對照那條紅。"""
    print("t_kotlin_rulepack_check_unchanged_by_alert_pack")
    import re as _re
    chk = _cspack_repo() / _KTPACK_REL / "check.py"
    alert_only = ["--id-prefix", "cs-", "--code-prefix", "SGC-", "--catalog-section", "告警型錄", "--skill", str(_cspack_repo() / _CSSKILL_REL),
                  "--fp-must-hit", "--require-ignores"]

    def run(args):
        r = subprocess.run([sys.executable, str(chk), *args], capture_output=True, text=True, timeout=600, check=False)
        return r.returncode, r.stdout, r.stderr
    pack = str(_cspack_repo() / _CSPACK_REL)
    for what, args in (("缺 --rules", ["--alert-pack", "--id-prefix", "cs-", "--code-prefix", "SGC-"]),
                       ("--rules 給兩次", ["--alert-pack", "--rules", pack, "--rules", pack, "--id-prefix", "cs-", "--code-prefix", "SGC-"]),
                       ("--id-prefix 給兩次", ["--alert-pack", "--rules", pack, "--id-prefix", "cs-", "--id-prefix", "cs-", "--code-prefix", "SGC-"]),
                       ("前綴都不給(等於 Kotlin 預設)", ["--alert-pack", "--rules", pack]),
                       ("明寫 Kotlin 預設前綴", ["--alert-pack", "--rules", pack, "--id-prefix", "kt-"]),
                       ("--catalog 沒配 --catalog-section", ["--alert-pack", "--rules", pack, "--id-prefix", "cs-", "--code-prefix", "SGC-",
                                                           "--catalog", str(_cspack_repo() / _CSCAT_REL)]),
                       ("規則包目錄不在", ["--alert-pack", "--rules", pack + "-no-such", "--id-prefix", "cs-", "--code-prefix", "SGC-"]),
                       ("--rules 後面沒有值", ["--alert-pack", "--id-prefix", "cs-", "--code-prefix", "SGC-", "--rules"]),
                       ("--fp-must-hit 給兩次", ["--alert-pack", "--rules", pack, "--id-prefix", "cs-", "--code-prefix", "SGC-", "--fp-must-hit", "--fp-must-hit"])):
        rc, out, err = run(args)
        check(f"S21 --alert-pack {what} → rc2、印用法", rc == 2 and "用法" in err and "通過" not in out, f"rc={rc} {out[-200:]} {err[-300:]}")
    rc, out, err = run(["--alert-pack", "--choice-pack", "--rules", pack, "--id-prefix", "cs-", "--code-prefix", "SGC-"])
    check("S21 --alert-pack 與 --choice-pack 一起給 → rc2、由 --alert-pack 報「不能一起給」並印它的用法",
          rc == 2 and "不能一起給" in err and "--alert-pack --rules" in err, f"rc={rc} {out[-200:]} {err[-300:]}")
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    import json as _json
    import shutil as _sh
    rj = _cspack_copy()
    try:
        rc, o = _cspack_cli(_cspack_repo(), sg, "--json")
        check("S21 --alert-pack --json 真規則包 → rc0、problems 空", rc == 0 and _json.loads(o)["problems"] == [], f"rc={rc} {o[:300]}")
        _sh.rmtree(rj / _CSPACK_REL / "samples" / "good" / "cs-async-void")
        rc, o = _cspack_cli(rj, sg, "--json")
        check("★改壞★ --alert-pack --json 有問題 → rc1(不是只有文字輸出才非零)", rc == 1 and _json.loads(o)["problems"], f"rc={rc} {o[:300]}")
    finally:
        _sh.rmtree(rj, ignore_errors=True)
    base = run(["--sg", sg])
    more = run(["--sg", sg, *alert_only])
    check("S21 Kotlin 整套自檢照舊通過(rc0、問題 0 個)", base[0] == 0 and _re.search(r"規則 \d+ 條,問題 0 個", base[1]) is not None, base[1][-300:] + base[2][-300:])
    check("S21 Kotlin 整套自檢多塞 --alert-pack 專用參數 → 輸出與離開碼逐字相同", base == more, f"{base[1][-200:]} | {more[1][-200:]}")
    # 絕對錨點(代碼審 r1 t2):上面那條兩邊跑的是同一份程式,預設輸出本身變了它看不出來;這裡釘整份輸出的形狀——
    # 通過時 stdout 恰好兩行、stderr 空,每行的樣式照加參數模式之前的輸出快照(2026-12-07 取:「規則 227 條,問題 0 個」與「還沒逐列查證 N 列」;2026-12-24 起那一行不再說只提醒,有沒查證的列就失敗),
    # 只放過會隨規則數、還沒查證的列變的部分。
    n_rules = len(_ktpack().load_rules())
    shape = (r"規則 (\d+) 條,問題 0 個", r"還沒逐列查證 0 列")
    lines = base[1].split("\n")
    check("S21 Kotlin 整套通過時的輸出形狀:stdout 恰好兩行(規則與問題數、還沒逐列查證的提醒)、結尾一個換行、stderr 空",
          base[2] == "" and len(lines) == 3 and lines[2] == "" and all(_re.fullmatch(pat, ln) for pat, ln in zip(shape, lines[:2], strict=True)),
          repr(base[1][-400:]) + repr(base[2][-200:]))
    m0 = _re.fullmatch(shape[0], lines[0]) if lines else None
    check("S21 第一行印的規則數就是規則檔讀到的條數(不是寫死的字)", m0 is not None and int(m0.group(1)) == n_rules and n_rules > 0, f"{lines[:1]} vs {n_rules}")
    bj, mj = run(["--sg", sg, "--json"]), run(["--sg", sg, "--json", *alert_only])
    check("S21 Kotlin 整套 --json 多塞參數 → 逐字相同", bj == mj and bj[0] == 0, f"{bj[1][-200:]} | {mj[1][-200:]}")
    try:
        jo = _json.loads(bj[1])
    except ValueError:
        jo = None
    check("S21 Kotlin 整套 --json 的形狀:一行 JSON,鍵恰好是 rules、problems;rules 是整數且等於規則檔條數、problems 是空清單;stderr 空",
          isinstance(jo, dict) and sorted(jo) == ["problems", "rules"] and type(jo["rules"]) is int and jo["rules"] == n_rules
          and jo["problems"] == [] and bj[1].count("\n") == 1 and bj[2] == "", repr(bj[1][-300:]) + repr(bj[2][-200:]))
    # 對照:Kotlin 規則包真的有問題時,問題數不是 0、rc1(輸出寫死「問題 0 個」會在這裡紅)。在複本改壞一條規則的訊息(拿掉開頭的型錄代號)。
    # 複本要整棵(configs/ast-grep、Kotlin 型錄與範本、scripts/lumos 同樣的相對位置):自檢程式照自己的位置找選擇點規則包與 lumos。
    repo = _cspack_repo()
    kroot = Path(tempfile.mkdtemp(prefix="gctl-ktfull-"))
    try:
        _sh.copytree(repo / "configs" / "ast-grep", kroot / "configs" / "ast-grep", ignore=_sh.ignore_patterns("__pycache__"))
        _sh.copytree(repo / _KTCAT_REL.parent, kroot / _KTCAT_REL.parent)
        (kroot / "scripts").mkdir()
        _sh.copy2(GRAPHCTL, kroot / "scripts" / "lumos")
        kchk = kroot / _KTPACK_REL / "check.py"
        r0 = subprocess.run([sys.executable, str(kchk), "--sg", sg], capture_output=True, text=True, timeout=600, check=False)
        check("★前置★ 還沒改壞的複本:輸出跟真包逐字相同(rc0、問題 0 個)——接下來多出來的問題才算是改壞造成的",
              (r0.returncode, r0.stdout, r0.stderr) == base, f"rc={r0.returncode} {r0.stdout[-400:]} {r0.stderr[-300:]}")
        victim = sorted((kroot / _KTPACK_REL / "rules").glob("*.yml"))[0]
        vt = victim.read_text(encoding="utf-8")
        vm = _re.search(r'(?m)^message:\s*"\[[A-Z]+-\d+\]', vt)
        check("前置:複本裡挑到一條訊息以型錄代號開頭的 Kotlin 會擋規則", vm is not None, f"{victim.name}: {vt[:200]}")
        if vm is not None:
            victim.write_text(vt[:vm.start()] + 'message: "' + vt[vm.end():], encoding="utf-8")
            # 再多放一條規則(沒樣本、訊息沒代號):規則數要跟著變成多一條——印出來的規則數寫死成現在的數字會在這裡紅
            (victim.parent / "kt-zz-extra-probe.yml").write_text(
                'id: kt-zz-extra-probe' + chr(10) + 'language: kotlin' + chr(10) + 'severity: warning' + chr(10) + 'message: "多出來的探針規則"' + chr(10)
                + 'rule:' + chr(10) + '  kind: call_expression' + chr(10) + "  regex: '^zzNeverMatchesProbe$'" + chr(10), encoding="utf-8")
            rk = subprocess.run([sys.executable, str(kchk), "--sg", sg], capture_output=True, text=True, timeout=600, check=False)
            kl = rk.stdout.split("\n")
            mm = next((x for x in (_re.fullmatch(r"規則 (\d+) 條,問題 (\d+) 個", ln) for ln in kl) if x), None)
            check("★對照★ Kotlin 複本改壞一條規則訊息、多放一條規則 → rc1、問題數不是 0、規則數多一條", rk.returncode == 1 and mm is not None
                  and int(mm.group(2)) >= 2 and int(mm.group(1)) == n_rules + 1, f"rc={rk.returncode} {rk.stdout[-400:]} {rk.stderr[-300:]}")
            check("★對照★ 問題行點名改壞的那條規則與多放的那條", any(ln.startswith(victim.stem + ": ") or "message" in ln for ln in kl)
                  and any(ln.startswith("kt-zz-extra-probe: ") for ln in kl), repr(rk.stdout[-500:]))
            check("★對照★ 問題數等於上面列出的問題行數(「誰: 原因」各一行,再接規則與問題數那一行、還沒逐列查證那一行)",
                  mm is not None and len(kl) == int(mm.group(2)) + 3 and kl[-1] == "" and _re.fullmatch(shape[1], kl[-2]) is not None
                  and all(": " in ln for ln in kl[:int(mm.group(2))]), repr(rk.stdout[-500:]))
            rkj = subprocess.run([sys.executable, str(kchk), "--sg", sg, "--json"], capture_output=True, text=True, timeout=600, check=False)
            try:
                kj = _json.loads(rkj.stdout)
            except ValueError:
                kj = None
            check("★對照★ 同一個複本 --json → rc1、rules 多一條、problems 不空、每筆是 [誰, 原因] 兩個字串、筆數等於文字輸出的問題數",
                  rkj.returncode == 1 and isinstance(kj, dict) and sorted(kj) == ["problems", "rules"] and mm is not None and kj["rules"] == n_rules + 1
                  and len(kj["problems"]) == int(mm.group(2)) and all(isinstance(x, list) and len(x) == 2 and all(isinstance(y, str) for y in x)
                                                                    for x in kj["problems"]), repr(rkj.stdout[-400:]))
    finally:
        _sh.rmtree(kroot, ignore_errors=True)
    cp = ["--choice-pack", "--catalog", str(_cspack_repo() / _CSCAT_REL), "--rules", str(_cspack_repo() / "configs" / "ast-grep" / "csharp-choice"),
          "--choice-prefix", "CS-", "--arid-prefix", "CA-", "--sample-ext", ".cs", "--first", "CS-1=$A >= $B", "--first", "CS-2=$A <= $B",
          "--first", "CS-3=$A > $B", "--first", "CS-4=$A < $B", "--sg", sg]
    c0 = run(cp)
    c1 = run([*cp, "--id-prefix", "cs-", "--code-prefix", "SGC-", "--catalog-section", "告警型錄", "--fp-must-hit", "--require-ignores"])
    check("S21 --choice-pack 照舊通過(rc0、問題 0 個)", c0[0] == 0 and "問題 0 個" in c0[1], c0[1][-300:] + c0[2][-300:])
    check("S21 --choice-pack 多塞 --alert-pack 專用參數 → 輸出與離開碼逐字相同", c0 == c1, f"{c0[1][-200:]} | {c1[1][-200:]}")


def t_csharp_idioms_stop_recipe_allowed():
    """[S12] csharp-idioms 技能檔〈回合結束檢查〉的 lint.json 範本(依那個標題定位它底下第一個 json 圍欄,不靠「下一節」):合法 JSON、宣告在 cs 鍵、
    只指到 C# 包的接閘設定(不是覆核或停放)、檔案清單佔位符是 {LINT_FILES}(不是 CSV);照範本的寫法(工具鏈裝在 $HOME/harness/lumos-toolchain)
    能被自動執行白名單 _lint_wt_allow 判為可執行;小節要寫明只改專案檔不會檢查、.gitignore 排除 obj/ bin/ 的先決條件、Shop.Tests/ 與
    FooTests.cs 不算測試路徑會被掃、cs: [] 靜默不查、工具鏈裝在別處(LUMOS_HOME)時換路徑。
    每條提醒用只在那一句出現的整句或長片語比對(整份技能檔恰好一次),檔數上限的數字從 scripts/lumos 的 _LINT_WT_MAX_FILES 讀來比。
    翻紅釘:範本拿掉 > {LINT_SARIF_OUT}、改指 sgconfig-unwired.yml 或改成 {LINT_FILES_CSV} → 紅;小節拿掉任一提醒那一句 → 那條紅;
    「超過 50 支」改成 500 → 上限那兩條紅;先決條件的後果說明拿掉 → 後果那條紅。"""
    print("t_csharp_idioms_stop_recipe_allowed")
    import json as _j
    import os as _os
    import re as _re
    import shutil as _sh
    skill = _skill_doc_text(_cspack_repo(), _CSSKILL_REL)
    head = "### 回合結束檢查"
    check("★前置★ 技能檔有〈回合結束檢查〉小節(三級標題)", head in skill, "")
    rest = skill.split(head, 1)[1] if head in skill else ""
    sec = _re.split(r"\n#{2,3} ", rest, maxsplit=1)[0]
    fence = _re.search(r"```json\n(.*?)```", sec, _re.S)
    try:
        cmds = _j.loads(fence.group(1))["cs"] if fence else []
    except (ValueError, KeyError):
        cmds = []
    check("S12 小節裡的 json 範本合法、cs 鍵下恰好一條命令", isinstance(cmds, list) and len(cmds) == 1 and isinstance(cmds[0], str), str(cmds))
    cmd = cmds[0] if cmds and isinstance(cmds[0], str) else ""
    check("S12 範本只指到 C# 包的接閘設定 sgconfig.yml", "/configs/ast-grep/csharp/sgconfig.yml " in cmd and "sgconfig-" not in cmd, cmd)
    check("S12 檔案清單佔位符是 {LINT_FILES}(不是 CSV)", "{LINT_FILES}" in cmd and "{LINT_FILES_CSV}" not in cmd, cmd)
    # [[Projects/CSharp資安靜態檢查_計劃]] S20:輸出格式三條。白名單對 --format 的值、重複的 --format、--json 都不設限,寫錯的後果是每回合「沒檢查到、自動放行」
    fmt = _cs_recipe_format_problems(cmd)
    check("S20 範本命令的 --format 值恰為 sarif、恰好一次、沒有 --json", bool(cmd) and fmt == [], str(fmt))
    for what, bad, key in (("--format 改成 json", cmd.replace("--format sarif", "--format json"), "值要是 sarif"),
                           ("--format 整個拿掉", cmd.replace("--format sarif ", ""), "恰好出現一次,現在 0 次"),
                           ("--format 出現兩次", cmd.replace("--format sarif", "--format sarif --format sarif"), "恰好出現一次,現在 2 次"),
                           ("兩種寫法各一次", cmd.replace("--format sarif", "--format sarif --format=sarif"), "恰好出現一次,現在 2 次"),
                           ("多了 --json", cmd.replace("--format sarif", "--format sarif --json"), "不能有 --json"),
                           ("多了 --json=stream", cmd.replace("--format sarif", "--format sarif --json=stream"), "不能有 --json")):
        got_fmt = _cs_recipe_format_problems(bad)
        check(f"★改壞★ S20 範本{what} → 這條會紅({key})", bad != cmd and len(got_fmt) == 1 and key in got_fmt[0], str(got_fmt))
    check("★對照★ S20 寫成 --format=sarif 恰好一次 → 不報", "--format sarif" in cmd and _cs_recipe_format_problems(cmd.replace("--format sarif", "--format=sarif")) == [], "")
    cap = _lng_module()._LINT_WT_MAX_FILES                      # 上限從程式讀:文件寫的數字要跟它對得上(改成 500 要紅)
    check("前置:程式的回合檔數上限是正整數", isinstance(cap, int) and cap > 0, str(cap))
    # 每條提醒用「只在那一句出現」的整句或長片語比(代碼審 r1 t1:原本比「提交」「50」這種短字,同節別處也有、整句拿掉或數字改錯照綠)。
    # 每個片語在整份技能檔要恰好出現一次——出現兩次以上代表它不只在那一句,拿掉那一句測不出來。
    phrases = (
        ("只改專案檔不會檢查", "只改 `.csproj`、`Directory.Build.props`、`.editorconfig` 的回合不會檢查"),
        ("先決條件:要有排除 obj/、bin/ 的 .gitignore", "專案要有 `.gitignore` 排除 `obj/`、`bin/`"),
        ("先決條件的後果:建置產物吃掉檔數上限、整回合不檢查", f"建置產物會被算進這回合的改動,下一條的 {cap} 支上限被吃掉,整回合不檢查"),
        ("規則只略過產生碼檔名、不擋建置資料夾", "規則只略過產生碼的檔名"),
        ("Shop.Tests/、FooTests.cs 不算測試路徑會被掃", "`Shop.Tests/` 資料夾、`FooTests.cs` 這類 C# 慣用名不算測試路徑,會被掃"),
        ("cs: [] 靜默不查", '寫成 `"cs": []` 時回合結束靜默不查'),
        ("工具鏈裝在別處(LUMOS_HOME)時換路徑", "工具鏈裝在別處(`LUMOS_HOME`)時換成你的路徑"),
        ("lint.json 要先提交才會自動跑", "`lint.json` 要先提交才會在回合結束自動跑"),
        ("宣告檔沒提交或有改動的那一回合不檢查", "宣告檔還沒提交或有改動的那一回合不檢查"),
        (f"超過 {cap} 支就不檢查(數字跟程式的 _LINT_WT_MAX_FILES 一致)", f"超過 {cap} 支就不檢查,留給推送前"),
        ("白名單只看目錄的警告", "白名單只看目錄,接錯了不會被擋"),
        ("覆核級與停放級不要接", "誤報還沒量夠,不要接"),
        ("路徑寫錯會自動放行", "路徑寫錯會被判環境不可用、自動放行"),
        ("先更新工具鏈再加宣告", "先更新工具鏈再加宣告"),
        ("提到規則寫成 規則 id(型錄代號)", "`cs-empty-catch`(型錄代號 SGC-1)"),
    )
    for what, phrase in phrases:
        check(f"S12 小節寫明{what}", phrase in sec, f"找不到:{phrase}")
        check(f"S12 「{what}」那句的比對字串在整份技能檔只出現一次(只在那一句)", skill.count(phrase) == 1, f"{skill.count(phrase)} 次:{phrase}")
    nums = _re.findall(r"(\d+) 支", sec)
    check("S12 小節裡每個「N 支」的數字都等於程式的上限(改成 500 或別的數字都紅)", nums != [] and set(nums) == {str(cap)}, str(nums))
    m = _lng_module()
    base = Path(tempfile.mkdtemp(prefix="gctl-csrecipe-"))
    home = base / "home"
    root = home / "harness" / "lumos-toolchain"
    cfg = root / "configs" / "ast-grep" / "csharp" / "sgconfig.yml"
    cfg.parent.mkdir(parents=True)
    cfg.write_text("ruleDirs:\n  - rules\n", encoding="utf-8")
    old_home = _os.environ.get("HOME")
    _os.environ["HOME"] = str(home)
    try:
        got, why = m._lint_wt_allow(cmd, root)
        check("S12 範本被 _lint_wt_allow 判為可執行", got is not None, str(why))
        check("S12 重組後的命令指到真實路徑、保留佔位符", got is not None and _os.path.realpath(str(cfg)) in got
              and "{LINT_FILES}" in got and "> {LINT_SARIF_OUT}" in got, str(got))
    finally:
        if old_home is None:
            _os.environ.pop("HOME", None)
        else:
            _os.environ["HOME"] = old_home
        _sh.rmtree(base, ignore_errors=True)


def t_csharp_rulepack_sample_dir_skips_risk_scan():
    """[S14] 本計劃新開的 configs/ast-grep/csharp/samples/ 底下的 .cs 也在第 2 層已認的樣本排除範圍裡:_RULEPACK_SAMPLE_RE 比對得到、
    不當產品碼掃、每支檔有家略過;一般 .cs、別處的 samples 目錄、樣本目錄裡別種副檔名照掃,C# 包的設定檔要有家。
    這支落地時一開始就綠(釘第 2 層的既有行為,本計劃不改那兩處)。翻紅釘:_RULEPACK_SAMPLE_RE 拿掉 .cs → 前三條紅;
    node_home.ignore 拿掉 .cs 那行 → 有家那條紅;放寬成整個 samples 目錄都不掃 → .py 對照紅。"""
    print("t_csharp_rulepack_sample_dir_skips_risk_scan")
    import json as _j
    m = _lng_module()
    smp = "configs/ast-grep/csharp/samples/bad/cs-empty-catch/EmptyCatch.cs"
    check("S14 _RULEPACK_SAMPLE_RE 比對得到 C# 告警包樣本(正向斷言)", m._RULEPACK_SAMPLE_RE.search(smp) is not None, m._RULEPACK_SAMPLE_RE.pattern)
    check("S14 C# 告警包樣本不當產品碼掃", m._stack_changed_ok(smp) is False, smp)
    check("S14 好例樣本也不掃", m._stack_changed_ok("configs/ast-grep/csharp/samples/good/cs-task-result/review-fp-ActionResult.cs") is False, "")
    check("★對照★ 一般 cs 檔照掃", m._stack_changed_ok("src/App/Svc.cs") is True, "")
    check("★對照★ 別的 samples 目錄照掃(只認規則包那一層)", m._stack_changed_ok("src/samples/bad/X.cs") is True, "")
    check("★對照★ 規則包樣本目錄裡的 .py 照掃(只認樣本的副檔名)", m._stack_changed_ok("configs/ast-grep/csharp/samples/bad/x/tool.py") is True, "")
    cfg = _j.loads((_cspack_repo() / ".lumos" / "config.json").read_text(encoding="utf-8"))
    ig = (cfg.get("node_home") or {}).get("ignore") or []
    check("S14 每支檔有家略過 C# 告警包樣本", m._cochange_excluded(smp, ig), str(ig))
    check("★對照★ C# 告警包的設定檔與規則檔不略過(它們要有家)", not m._cochange_excluded("configs/ast-grep/csharp/sgconfig.yml", ig)
          and not m._cochange_excluded("configs/ast-grep/csharp/rules/cs-empty-catch.yml", ig), str(ig))
    check("★對照★ 樣本目錄裡的 .py 不略過", not m._cochange_excluded("configs/ast-grep/csharp/samples/bad/x/tool.py", ig), str(ig))
