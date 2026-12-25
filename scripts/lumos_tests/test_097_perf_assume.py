# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_097_perf_assume:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── Swift 告警規則包([[Projects/iOS規則包接回合結束檢查_計劃]],2026-12-22)──────────
# 預期值來自計劃的條款 S1 到 S6、S10 與預期值表,不照規則檔抄。
_SWPACK_REL = Path("configs") / "ast-grep" / "swift"
_SWCAT_REL = Path("skills") / "swift-idioms" / "checks-catalog.md"
_SWSKILL_REL = Path("skills") / "swift-idioms" / "SKILL.md"
_SWGATES_REL = Path("skills") / "swift-idioms" / "gates.md"   # 兩道檢查的接法;入口頁只留指路
_SWPACK_LEVELS = {"sw-empty-catch": "rules", "sw-observedobject-owned": "rules", "sw-suppress-no-reason": "rules", "sw-sleep-swallows-cancel": "rules-unwired", "sw-timer-strong-self": "rules-unwired"}
_SWPACK_CODES = {"sw-empty-catch": "SGS-1", "sw-observedobject-owned": "SGS-2", "sw-sleep-swallows-cancel": "SGS-3", "sw-timer-strong-self": "SGS-4", "sw-suppress-no-reason": "SGS-5"}
_SWPACK_IGNORES = ("**/*Tests.swift", "**/*Test.swift", "**/*.test.swift", "**/*TestCase.swift", "**/*.generated.swift", "**/*.pb.swift", "**/*.grpc.swift")


def _swpack_need_sg():
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,這支整支沒驗到(CI 有裝會照跑)")
    return sg


def _swpack_hits(m, sg, lines, rule, cfg="sgconfig.yml"):
    """把每段 Swift 各放一行、掃一次 → 有報 rule 的段落序號(從 0 起);段落裡不准換行。掃描失敗回 None。"""
    got = _cspack_lines(m, sg, cfg, "\n".join(lines) + "\n", rule, "Shape.swift", _SWPACK_REL)
    return None if got is None else sorted({ln - 1 for ln in got})


def t_swift_rulepack_samples():
    """[S1] Swift 規則包帶齊參數(型錄、節名、技能文件都帶)跑共用自檢:rc0、5 條規則(接閘 3、覆核 0、停放 2)、分級照計劃。
    翻紅:規則搬級或少一條 → 分級那條紅;型錄或技能文件的代號改掉 → 自檢 rc1(複本上各改壞一次)。"""
    import shutil as _sh
    sg = _swpack_need_sg()
    m = _ktpack()
    repo = _cspack_repo()
    got = {r["id"]: r["dir"] for r in m.alert_load_rules(repo / _SWPACK_REL)}
    check("S1 規則分級照計劃", got == _SWPACK_LEVELS, str(got))
    check("S1 每條規則的訊息代號照計劃", {r["id"]: m.alert_rule_code(r, "SGS-") for r in m.alert_load_rules(repo / _SWPACK_REL)} == _SWPACK_CODES, "")

    def cli(root):
        return _cspack_cli(root, sg, flags=False, spec=(_SWPACK_REL, "sw-", "SGS-", _SWCAT_REL, (_SWSKILL_REL, _SWGATES_REL)))
    rc, o = cli(repo)
    check("S1 共用自檢 rc0、5 條規則(接閘 3、覆核 0、停放 2)", rc == 0 and "5 條規則" in o and "接閘 3" in o and "覆核 0" in o and "停放 2" in o, f"rc={rc} {o[-600:]}")
    root = Path(tempfile.mkdtemp(prefix="gctl-swpack-"))
    try:
        _sh.copytree(repo / _SWPACK_REL, root / _SWPACK_REL)
        (root / _SWCAT_REL).parent.mkdir(parents=True)
        for rel in (_SWCAT_REL, _SWGATES_REL):
            text = (repo / rel).read_text(encoding="utf-8")
            for other in (_SWCAT_REL, _SWSKILL_REL, _SWGATES_REL):
                _sh.copy2(repo / other, root / other)
            (root / rel).write_text(text.replace("SGS-1", "SGS-9"), encoding="utf-8")
            rc, o = cli(root)
            check(f"★改壞★ {rel.name} 把 SGS-1 寫成 SGS-9 → 自檢 rc1、點名那條規則", rc == 1 and "sw-empty-catch" in o, f"rc={rc} {o[:500]}")
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_swift_rulepack_empty_catch_shape():
    """[S2] 空的 catch:接住一切、區塊全空、而且有錯誤傳得到它才報。
    翻紅:只認裸 catch → 有綁定那四種紅;不認迴圈 → for try await 紅;不分 try?、閉包、內層 do → 到不了那幾種紅;只認 Task.sleep 字面 → 其他睡眠寫法紅。"""
    sg = _swpack_need_sg()
    m = _ktpack()
    hit = ["do { try f() } catch {}", "do { try f() } catch _ {}", "do { try f() } catch (_) {}", "do { try f() } catch let error {}", "do { try f() } catch let e {   }", "do { try f() } catch var e {}",
           "do { for try await x in stream { use(x) } } catch {}", "do { if a { try f() } } catch {}", "do { try await Task.sleep(for: .seconds(1)); try f() } catch {}",
           "do { try f() } catch is MyError { log() } catch {}", "do { _ = try items.map { try g($0) } } catch {}",
           # 只有被呼叫的那個名字是 sleep 才算睡眠;引數、字串裡的 sleep 不算(代碼審 r1)
           "do { try await api.send(retry: .sleep(1)) } catch {}", "do { try await health.save(sleep(from: x)) } catch {}", "do { try await log(\"going to sleep (soon)\") } catch {}",
           "do { try await store.sleep.save(x) } catch {}", "do { try sleep(until: x) } catch {}"]
    miss = ["do { try f() } catch { print(error) }", "do { try f() } catch is CancellationError {}", "do { try f() } catch let e as MyError {}",
            "do { try f() } catch let e where e.isFatal {}", "do { try f() } catch { /* 清不掉沒關係 */ }",
            "do { try await Task.sleep(for: .seconds(3)); await refresh() } catch {}", "do { try await Task<Never, Never>.sleep(for: .seconds(1)) } catch {}",
            "do { try await ContinuousClock().sleep(for: .seconds(1)) } catch {}", "do { try await clock.sleep(for: .seconds(1)) } catch {}",
            "do { try await sleep(1) } catch {}", "do { try await self.clock.sleep(until: next(from: x)) } catch {}", "do { let r = 1; try await Task.sleep(nanoseconds: UInt64(r)) } catch {}",
            "do { try f() } catch /* 清不掉沒關係 */ {}",
            "do { try Task.checkCancellation(); work() } catch {}", "do { try? f() } catch {}", "do { try! f() } catch {}",
            "do { try await Task.sleep(for: .seconds(1)); _ = try? await load() } catch {}",
            "do { do { try f() } catch { log(error) } } catch {}", "do { let t = Task { try await g() }; await use(t) } catch {}",
            "do { func q() throws { try f() } } catch {}", "do { struct S { var x: Int { get throws { try f() } } }; use(S()) } catch {}"]
    got = _swpack_hits(m, sg, hit, "sw-empty-catch")
    check("S2 該報的都報", got == list(range(len(hit))), "沒報:" + str([hit[i] for i in range(len(hit)) if i not in (got or [])]))
    got = _swpack_hits(m, sg, miss, "sw-empty-catch")
    check("S2 不該報的都不報", got == [], "誤報:" + str([miss[i] for i in got or []]))
    import shutil as _sh
    d = Path(tempfile.mkdtemp(prefix="gctl-swmulti-"))
    try:
        (d / "A.swift").write_text("do {\n    try f()\n} catch {\n\n}\ndo {\n    try f()\n} catch {\n    // 只剩取消\n}\n", encoding="utf-8")
        whole = m.alert_scan(sg, _cspack_repo() / _SWPACK_REL, "sgconfig.yml", d / "A.swift")
        check("S2 分行寫:中間只有換行的報、有一行註解的不報", [(h[0], h[2]) for h in whole or []] == [("sw-empty-catch", 3)], str(whole))
    finally:
        _sh.rmtree(d, ignore_errors=True)


def t_swift_rulepack_observedobject_shape():
    """[S3] @ObservedObject 的初值直接呼叫一個裸的大寫開頭名字才報;沒有初值、共用實例、@StateObject、其他建立寫法(已知漏,釘現況)不報。
    翻紅:不看屬性名 → @StateObject 那條紅;不看初值是不是呼叫 → 共用實例那條紅。"""
    sg = _swpack_need_sg()
    m = _ktpack()
    hit = ["struct A: View { @ObservedObject var vm = VM() }", "struct B: View { @ObservedObject private var vm: VM = VM(x: 1) }", "struct C: View { @SwiftUI.ObservedObject var vm = VM() }"]
    miss = ["struct A: View { @ObservedObject var vm: VM }", "struct B: View { @ObservedObject var vm = VM.shared }", "struct C: View { @StateObject var vm = VM() }",
            "struct D: View { @ObservedObject var vm = makeVM() }", "struct E: View { var vm = VM() }",
            "struct F: View { @ObservedObject var vm = Outer.VM() }", "struct G: View { @ObservedObject var vm: VM = .init() }"]
    got = _swpack_hits(m, sg, hit, "sw-observedobject-owned")
    check("S3 直接建新物件的三種都報", got == [0, 1, 2], str(got))
    got = _swpack_hits(m, sg, miss, "sw-observedobject-owned")
    check("S3 不該報的與已知漏的七種都不報", got == [], "報了:" + str([miss[i] for i in got or []]))


def t_swift_rulepack_unwired_levels():
    """[S4] 停放級不接閘:接閘設定掃停放兩條的壞例 0 筆,停放設定掃同一批各報自己那一條;覆核設定掃全部壞例 0 筆、不報錯。
    翻紅:sgconfig.yml 多載 rules-unwired → 前兩條紅;拿掉 .gitkeep → 覆核那條紅。"""
    sg = _swpack_need_sg()
    m = _ktpack()
    pack = _cspack_repo() / _SWPACK_REL
    for rid, lvl in _SWPACK_LEVELS.items():
        if lvl != "rules-unwired":
            continue
        bad = pack / "samples" / "bad" / rid
        g = m.alert_scan(sg, pack, "sgconfig.yml", bad)
        check(f"S4 接閘設定掃 {rid} 的壞例 0 筆", g == [], str(g)[:300])
        u = m.alert_scan(sg, pack, "sgconfig-unwired.yml", bad)
        check(f"S4 停放設定掃同一批報 {rid}", bool(u) and {h[0] for h in u} == {rid}, str(u)[:300])
    check("S4 覆核設定(沒有規則)掃全部壞例 0 筆、不是跑失敗", m.alert_scan(sg, pack, "sgconfig-review.yml", pack / "samples" / "bad") == [], "")


def t_swift_rulepack_ignores_filename_only():
    """[S5] 每條規則的略過清單都恰好是計劃那七項、只認檔名;專案放在叫 Tests 的資料夾底下照樣報一般檔名;規則包自己的 Swift 樣本不當產品碼。
    翻紅:任一條規則漏抄一項或加資料夾名 → 清單那條與實掃那條紅;樣本排除拿掉 .swift → 樣本那幾條紅。"""
    import shutil as _sh
    pack = _cspack_repo() / _SWPACK_REL
    igs = {r["id"]: sorted(r.get("ignores") or []) for r in _ktpack().alert_load_rules(pack)}
    check("S5 每條規則的略過清單都恰好是那七項", igs == {rid: sorted(_SWPACK_IGNORES) for rid in _SWPACK_LEVELS}, str(igs))
    m = _lng_module()
    smp = "configs/ast-grep/swift/samples/bad/sw-empty-catch/EmptyCatch.swift"
    ig = (json.loads((_cspack_repo() / ".lumos" / "config.json").read_text(encoding="utf-8")).get("node_home") or {}).get("ignore") or []
    check("S5 規則包的 Swift 樣本不當產品碼掃、不用有家", m._stack_changed_ok(smp) is False and m._cochange_excluded(smp, ig), str(ig))
    check("★對照★ 一般 .swift 與別處的 samples 照掃,規則檔要有家", m._stack_changed_ok("Sources/App.swift") is True and m._stack_changed_ok("src/samples/bad/X.swift") is True
          and not m._cochange_excluded("configs/ast-grep/swift/rules/sw-empty-catch.yml", ig), "")
    check("S5 選擇點只有 Swift 那一列認 .swift,規則包各用各的目錄", [x for x in m._CHOICE_LANGS if ".swift" in m._choice_lang_exts(x)] == ["swift"]
          and "ast-grep/swift/" not in str(m._CHOICE_LANGS["swift"]["pack_cfg"]), str(list(m._CHOICE_LANGS)))
    sg = _swpack_need_sg()
    kp = _ktpack()
    d = Path(tempfile.mkdtemp(prefix="gctl-swign-")).resolve()
    try:
        src = d / "Tests" / "App" / "Sources"
        src.mkdir(parents=True)
        for rid, lvl in _SWPACK_LEVELS.items():
            body = sorted((pack / "samples" / "bad" / rid).glob("*.swift"))[0].read_text(encoding="utf-8")
            names = ["A.swift"] + [g.replace("**/*", "A") for g in _SWPACK_IGNORES]
            for n in names:
                (src / n).write_text(body, encoding="utf-8")
            hits = kp.alert_scan(sg, pack, dict(kp.ALERT_LEVELS)[lvl], src)
            check(f"S5 {rid}:八支檔都放壞例,只報 A.swift", {(h[0], Path(h[1]).name) for h in hits or [] if h[0] == rid} == {(rid, "A.swift")}, str(hits)[:400])
    finally:
        _sh.rmtree(d, ignore_errors=True)


def t_lint_new_worktree_swift_pack():
    """[S6] 照健檢印的範本宣告並提交後,這一回合再加一個空 catch → 回合結束那條路擋下恰一條;改成有註解就乾淨。
    行號只要求是檔裡兩處之一:同文字的兩處,閘分不出哪一處是新的([[Issues/新增告警閘對同文字告警指到較後面那一處]])。
    翻紅:規則搬到停放 → 不擋;範本指錯設定檔 → 沒檢查到。"""
    import shutil as _sh
    import time as _t
    sg = _swpack_need_sg()
    lm = _load_lumos_module()
    cmds = json.loads(lm._swift_pack_template())["swift"]
    old = "func a() {\n}\nfunc b() {\n    do { try f() } catch {}\n}\n"
    new = old.replace("func a() {\n", "func a() {\n    do { try f() } catch {}\n")
    helper = Path(tempfile.mkdtemp(prefix="gctl-swwth-"))
    root, _git = _lng_repo("gctl-swwt-")
    try:
        _git("checkout", "-q", "-b", "main")
        (root / "docs").mkdir()
        _lng_declare(root, cmds, ext="swift")
        (root / "Sources").mkdir()
        (root / "Sources" / "A.swift").write_text(old, encoding="utf-8")
        _git("add", "-A")
        _git("commit", "-qm", "base", "--no-verify")
        since = _t.time()
        _lwt_put(root, "Sources/A.swift", new, since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json", path=_cswt_real_path(sg))
        j = _lwt_json(r)
        got = [(c.get("file"), c.get("rule")) for c in j.get("new") or []]
        check("S6 新增一處空 catch → blocked、恰一條", j.get("status") == "blocked" and r.returncode == 1 and got == [("Sources/A.swift", "sw-empty-catch")],
              f"rc={r.returncode} {(r.stdout + r.stderr)[-800:]}")
        c0 = (j.get("new") or [{}])[0]
        check("S6 行號是兩處空 catch 之一、訊息帶型錄代號", c0.get("line") in (2, 5) and str(c0.get("message", "")).startswith("[SGS-1]"), str(c0))
        _lwt_put(root, "Sources/A.swift", new.replace("catch {}", "catch { /* 只剩取消 */ }", 1), since + 6)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json", path=_cswt_real_path(sg))
        check("★對照★ 新的那一處寫了註解 → 乾淨、rc0", _lwt_json(r).get("status") == "clean" and r.returncode == 0, f"rc={r.returncode} {r.stdout[-500:]}")
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        _sh.rmtree(root, ignore_errors=True)


def t_swift_rulepack_suppress_comment():
    """[就地關告警 S1] 關掉 SwiftLint 告警的註解沒寫理由就報;理由用 SwiftLint 自己的寫法(空格減號空格接文字)。預期值來自計劃的預期值表,哪些寫法算關掉拿真的 SwiftLint 對過(計劃〈實測〉)。
    翻紅:只認 disable:next → 其他變體紅;冒號後不准空白 → 那兩條紅;不看理由 → 有理由那幾種紅;減號後面沒字也算理由 → 那一條紅;區塊註解或三條斜線也報 → 那幾條紅;改用純文字比對 → 字串那條紅。"""
    sg = _swpack_need_sg()
    m = _ktpack()
    hit = ["// swiftlint:disable:next force_try", "let a = 1 // swiftlint:disable:this force_try", "// swiftlint:disable:previous force_try line_length", "// swiftlint:disable force_try",
           "// swiftlint:disable all", "// swiftlint:disable:this force_try -", "// swiftlint:disable:this force_try - ...",
           "// swiftlint:disable:next force_try 內建資源一定讀得到", "// swiftlint:disable:next force_try -理由沒空格", "// swiftlint:disable:next force_try- 理由黏著規則名", "// swiftlint:disable - 沒寫規則名",
           "// swiftlint: disable:next force_try", "// swiftlint:\tdisable:next force_try", "//swiftlint:disable:next force_try", "// 舊碼 swiftlint:disable:next force_try", "// swiftlint:disable:next force_try\t-\t用 tab 隔開"]
    miss = ["// swiftlint:disable:next force_try - 內建資源一定讀得到", "let a = 1 // swiftlint:disable:this force_try line_length - generated name", "// swiftlint:disable all - 自動產生的檔",
            "// swiftlint: disable:next force_try - 內建資源", "// swiftlint:enable force_try", "let s = \"// swiftlint:disable all\"", "// 這裡講的是 swiftlint 的停用清單", "// swiftlint:disable:next force_try  -  3rd party 的型別",
            "// swiftlint:disable:previous force_try - 內建資源", "// swiftlint:disable:next my-team-rule - 舊介面還在用"]
    # 這些 SwiftLint 不認、告警還在,報了就是冤枉
    dead = ["/* swiftlint:disable:next force_try */", "/** swiftlint:disable:next force_try */", "/// swiftlint:disable:next force_try", "//// swiftlint:disable:next force_try",
            "// swiftlint:disable:next\tforce_try", "// swiftlint:disable:next", "// swiftlint:disable:foo force_try", "// swiftlint:disabled force_try", "// SwiftLint:disable:next force_try"]
    got = _swpack_hits(m, sg, hit, "sw-suppress-no-reason")
    check("S1 沒寫理由的都報", got == list(range(len(hit))), "沒報:" + str([hit[i] for i in range(len(hit)) if i not in (got or [])]))
    got = _swpack_hits(m, sg, miss, "sw-suppress-no-reason")
    check("S1 有理由、重新打開、字串裡的都不報", got == [], "誤報:" + str([miss[i] for i in got or []]))
    got = _swpack_hits(m, sg, dead, "sw-suppress-no-reason")
    check("S1 SwiftLint 不認的寫法不報", got == [], "誤報:" + str([dead[i] for i in got or []]))


def t_swift_rulepack_suppress_diagnose():
    """[就地關告警 S2] 用 diagnose 標記把編譯器告警設成 ignored、沒有理由才報;哪些寫法算關掉拿真的編譯器對過(計劃〈實測〉)。
    翻紅:不看 as 的值 → warning、error 那幾條紅;不看 reason → 有理由的紅;空字串也算理由 → 那一條紅;改回比整段文字 → 註解帶逗號、帶 reason 那幾條紅;不認多行字串或跳脫引號 → 那兩條紅。"""
    sg = _swpack_need_sg()
    m = _ktpack()
    hit = ["@diagnose(DeprecatedDeclaration, as: ignored) func q() { old() }", '@diagnose(DeprecatedDeclaration, as: ignored, reason: "") func q() { old() }',
           '@diagnose(DeprecatedDeclaration, as: ignored, reason: "  ") func q() { old() }', "@diagnose( DeprecatedDeclaration , as : ignored ) struct S {}",
           "@diagnose(DeprecatedDeclaration, as: /* c */ ignored) func q() { old() }", "@diagnose(DeprecatedDeclaration, /* a */ as /* b */: ignored) func q() { old() }",
           '@diagnose(DeprecatedDeclaration, as: ignored, reason: "" /* why */) func q() { old() }',
           # 註解裡的逗號、引號、reason 都不算數;標記名前後的空白編譯器也收
           '@diagnose( /* a, "b" */ DeprecatedDeclaration, as: ignored) func q() { old() }', '@diagnose(DeprecatedDeclaration, as: ignored /* TODO reason: "later" */) func q() { old() }',
           "@ diagnose(DeprecatedDeclaration, as: ignored) func q() { old() }", "@diagnose (DeprecatedDeclaration, as: ignored) func q() { old() }", '@diagnose(DeprecatedDeclaration, as: ignored, reason: "\\n") func q() { old() }']
    miss = ['@diagnose(DeprecatedDeclaration, as: ignored, reason: "舊系統要用") func p() { old() }', "@diagnose(DeprecatedDeclaration, as: warning) func w() { old() }",
            "@diagnose(DeprecatedDeclaration, as: error) func e() { old() }", "@available(*, deprecated) func old() {}", "@Tag(x, as: ignored) func t() {}", "@diagnoseAll(X, as: ignored) func t() {}", 'let s = "@diagnose(X, as: ignored)"',
            '@diagnose(DeprecatedDeclaration, as: ignored, reason: "\\"舊\\" 系統") func p() { old() }', '@diagnose(DeprecatedDeclaration, as: ignored, reason /* c */ : /* d */ "舊系統") func p() { old() }',
            '@diagnose(DeprecatedDeclaration, as: warning, reason: "原本 X, as: ignored") func w() { old() }',
            "@diagnose(DeprecatedDeclaration, as: warning /* as: ignored */) func w() { old() }"]
    got = _swpack_hits(m, sg, hit, "sw-suppress-no-reason")
    check("S2 設成忽略又沒理由的都報", got == list(range(len(hit))), "沒報:" + str([hit[i] for i in range(len(hit)) if i not in (got or [])]))
    got = _swpack_hits(m, sg, miss, "sw-suppress-no-reason")
    check("S2 有理由、設成警告或錯誤、別的標記、字串裡的都不報", got == [], "誤報:" + str([miss[i] for i in got or []]))
    # 跨行的寫法一段一段掃
    for name, src, want in [("多行字串有字 → 不報", '@diagnose(DeprecatedDeclaration, as: ignored, reason: """\n  舊系統要用\n  """)\nfunc p() { old() }', False),
                            ("多行字串是空的 → 報", '@diagnose(DeprecatedDeclaration, as: ignored, reason: """\n  """)\nfunc q() { old() }', True),
                            ("群組名前的行註解有逗號 → 報", "@diagnose(\n  // legacy API, remove later\n  DeprecatedDeclaration, as: ignored)\nfunc q() { old() }", True),
                            ("分行寫、夾行註解 → 報", "@diagnose(\n  DeprecatedDeclaration,\n  as: // c\n    ignored\n)\nfunc q() { old() }", True)]:
        got = _swpack_hits(m, sg, [src], "sw-suppress-no-reason")
        check("S2 " + name, got is not None and bool(got) == want, str(got))


def t_lint_new_worktree_swift_suppress():
    """[就地關告警 S3] 照健檢印的範本宣告並提交後,這一回合新加一個沒寫理由的關告警 → 恰擋一條;補上理由就乾淨;檔裡原本那個舊的不算。
    翻紅:規則搬到停放 → 不擋;閘把舊的也算進去 → 條數紅。"""
    import shutil as _sh
    import time as _t
    sg = _swpack_need_sg()
    cmds = json.loads(_load_lumos_module()._swift_pack_template())["swift"]
    old = "func b() {\n    use(x as! Y) // swiftlint:disable:this force_cast\n}\n"
    new = old + "// swiftlint:disable:next force_try\nlet z = try! load()\n"
    helper = Path(tempfile.mkdtemp(prefix="gctl-swsuph-"))
    root, _git = _lng_repo("gctl-swsup-")
    try:
        _git("checkout", "-q", "-b", "main")
        (root / "docs").mkdir()
        _lng_declare(root, cmds, ext="swift")
        (root / "Sources").mkdir()
        (root / "Sources" / "A.swift").write_text(old, encoding="utf-8")
        _git("add", "-A")
        _git("commit", "-qm", "base", "--no-verify")
        since = _t.time()
        _lwt_put(root, "Sources/A.swift", new, since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json", path=_cswt_real_path(sg))
        j = _lwt_json(r)
        got = [(c.get("file"), c.get("line"), c.get("rule")) for c in j.get("new") or []]
        check("S3 新加一個沒理由的 → 擋、恰那一條", j.get("status") == "blocked" and r.returncode == 1 and got == [("Sources/A.swift", 4, "sw-suppress-no-reason")],
              f"rc={r.returncode} {(r.stdout + r.stderr)[-800:]}")
        msg = str((j.get("new") or [{}])[0].get("message", ""))
        check("S3 訊息帶代號、教人用「空格減號空格」與 reason 補理由", msg.startswith("[SGS-5]") and " - " in msg and "reason:" in msg, msg)
        _lwt_put(root, "Sources/A.swift", new.replace("next force_try", "next force_try - 內建資源一定讀得到"), since + 6)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json", path=_cswt_real_path(sg))
        check("★對照★ 補上理由 → 乾淨、rc0", _lwt_json(r).get("status") == "clean" and r.returncode == 0, f"rc={r.returncode} {r.stdout[-500:]}")
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        _sh.rmtree(root, ignore_errors=True)


def t_swift_rulepack_docs():
    """[S10] swift-idioms 的檢查接法那一頁有〈回合結束檢查〉節:每條規則的 id 與代號、兩支宣告檔的檔名都在,整份不另貼宣告命令;接線的提醒指到的節名真的有。
    翻紅:節名改掉、漏一條規則、貼一份 ast-grep 命令 → 對應那條紅。"""
    _need_src(str(_SWSKILL_REL), str(_SWGATES_REL))
    entry = (_cspack_repo() / _SWSKILL_REL).read_text(encoding="utf-8")
    skill = (_cspack_repo() / _SWGATES_REL).read_text(encoding="utf-8")
    heads = ("\n## 回合結束檢查\n", "\n## 檢查閘接法\n")
    check("[就地關告警 S5] 兩節各只在檢查接法那一頁出現一次,入口頁不重複、有連過去、兩節的名字都講到",
          all(skill.count(h) == 1 and h not in entry for h in heads) and "](gates.md)" in entry and "〈回合結束檢查〉" in entry and "〈檢查閘接法〉" in entry, "")
    parts = skill.split("\n## 回合結束檢查\n", 1)
    sect = parts[1].split("\n## ", 1)[0] if len(parts) == 2 else ""
    check("S10 有〈回合結束檢查〉一節", bool(sect), "")
    miss = [rid for rid, code in _SWPACK_CODES.items() if f"`{rid}`" not in sect or code not in sect]
    check("S10 節裡每條規則的 id 與代號都在", bool(sect) and miss == [], str(miss))
    check("S10 節裡講到兩支宣告檔", ".lumos/lint.json" in sect and ".lumos/lint-project.json" in sect, "")
    check("S10 整份沒有另貼宣告命令", all(c not in t for c in ("ast-grep scan", "swiftlint lint ", "swiftlint --reporter sarif") for t in (entry, skill)), "")
    home = str(getattr(_load_lumos_module(), "_SWIFT_PACK_TEMPLATE_HOME", ""))
    check("S10 健檢指路講的是這一頁的這一節", "gates.md〈回合結束檢查〉" in home, home)


def t_lint_new_allowlist_csharp():
    """[S7] cs 命令的 --config 指到工具鏈 configs/ast-grep/ 以外 → 白名單不通過、命令沒被執行、結果 not-checked;
    指到工具鏈 C# 包的接閘設定則通過。預期值:預期值表 S7(`--config /tmp/x/sgconfig.yml` → not-checked、命令沒跑)。
    翻紅釘:_lint_wt_cfg_inside 不比路徑 → 外面那兩條紅。"""
    print("t_lint_new_allowlist_csharp")
    import json as _j
    import shutil as _sh
    import time as _t
    m = _lng_module()
    repo_root = _cspack_repo()
    base = Path(tempfile.mkdtemp(prefix="gctl-csallow-"))
    helper = base / "helper"
    helper.mkdir()
    _lwt_fake_sg(helper)
    out_cfg = base / "x" / "sgconfig.yml"
    out_cfg.parent.mkdir()
    _sh.copytree(repo_root / _CSPACK_REL / "rules", out_cfg.parent / "rules")
    out_cfg.write_text("ruleDirs:\n  - rules\n", encoding="utf-8")
    roots = []
    try:
        good, why = m._lint_wt_allow(_lwt_sg_cmd(repo_root / _CSPACK_REL / "sgconfig.yml"), repo_root)
        check("S7 指到工具鏈 C# 包的接閘設定 → 通過", good is not None, str(why))
        bad, why = m._lint_wt_allow(_lwt_sg_cmd(out_cfg), repo_root)
        check("S7 --config 在工具鏈 configs/ast-grep/ 以外 → 不通過、有原因", bad is None and "configs/ast-grep" in str(why), f"{bad!r} {why!r}")
        root, _git = _cswt_repo(cmds=[_lwt_sg_cmd(out_cfg)])
        roots.append(root)
        since = _t.time()
        _lwt_put(root, "src/App/Svc.cs", _CSWT_OLD + _CSWT_NEW, since + 5)
        log = base / "sg.log"
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json", env={"FAKE_SG_LOG": str(log)})
        j = _lwt_json(r)
        check("S7 整條跑:結果 not-checked、rc3", j.get("status") == "not-checked" and r.returncode == 3, f"rc={r.returncode} {(r.stdout + r.stderr)[-600:]}")
        check("S7 那條命令沒被執行(ast-grep 一次都沒被叫)", not log.exists(), log.read_text(encoding="utf-8")[:300] if log.exists() else "")
        root2, _g2 = _cswt_repo()
        roots.append(root2)
        _lwt_put(root2, "src/App/Svc.cs", _CSWT_OLD + _CSWT_NEW, since + 5)
        _lwt_run(root2, helper, "--worktree", "--since", str(since), "--json", env={"FAKE_SG_LOG": str(log)})
        calls = [_j.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
        check("★對照★ 設定在工具鏈裡 → ast-grep 被叫、帶 C# 包的設定檔", bool(calls) and any("csharp/sgconfig.yml" in a for a in calls[0]["argv"]), str(calls[:1]))
    finally:
        _sh.rmtree(base, ignore_errors=True)
        for x in roots:
            _sh.rmtree(x, ignore_errors=True)


def t_lint_new_allowlist_csharp_same_dir_configs():
    """[S25] 釘現況(不改閘,要人裁第 5 項):_lint_wt_allow 只看 --config 在工具鏈 configs/ast-grep/ 底下,C# 包同目錄的
    sgconfig-review.yml、sgconfig-unwired.yml 也放行——停放級擋不住人接錯,只靠技能檔範本與文件。對照:工具鏈外的照擋。
    哪天改成只認接閘那份,這支要跟著改(翻紅就是提醒)。"""
    print("t_lint_new_allowlist_csharp_same_dir_configs")
    m = _lng_module()
    repo_root = _cspack_repo()
    for name in ("sgconfig-review.yml", "sgconfig-unwired.yml"):
        got, why = m._lint_wt_allow(_lwt_sg_cmd(repo_root / _CSPACK_REL / name), repo_root)
        check(f"S25 --config 指到 C# 包的 {name} → 現況放行", got is not None and name in got, str(why))
    bad, why = m._lint_wt_allow(_lwt_sg_cmd(Path(tempfile.gettempdir()) / "x" / "sgconfig-unwired.yml"), repo_root)
    check("★對照★ 工具鏈外的 sgconfig-unwired.yml → 不放行", bad is None, f"{bad!r} {why!r}")


def t_lint_new_worktree_csharp_projfile():
    """[S8] 回合只改 .csproj → no-files、放行(rc0),ast-grep 不被叫;刪掉 .cs 也是 no-files(實測 T3、T4;預期值表 S8)。
    對照:同一個現場再改一支 .cs 就會叫 ast-grep。翻紅釘:把 csproj 當成 cs 的檔收進清單 → no-files 那條紅。"""
    print("t_lint_new_worktree_csharp_projfile")
    import shutil as _sh
    import time as _t
    helper = Path(tempfile.mkdtemp(prefix="gctl-csprojh-"))
    _lwt_fake_sg(helper)
    log = helper / "sg.log"
    root, _git = _cswt_repo()
    try:
        since = _t.time()
        _lwt_put(root, "src/App/App.csproj", '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><Nullable>enable</Nullable></PropertyGroup></Project>\n', since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json", env={"FAKE_SG_LOG": str(log)})
        j = _lwt_json(r)
        check("S8 只改 .csproj → no-files、rc0", j.get("status") == "no-files" and r.returncode == 0, f"rc={r.returncode} {(r.stdout + r.stderr)[-500:]}")
        check("S8 rc_class 是 pass(放行)", j.get("rc_class") == "pass", str(j.get("rc_class")))
        check("S8 ast-grep 沒被叫", not log.exists(), "")
        (root / "tests" / "App.Tests" / "SvcTests.cs").unlink()
        (root / "src" / "App" / "Svc.cs").unlink()
        j2 = _lwt_json(_lwt_run(root, helper, "--worktree", "--since", str(since), "--json", env={"FAKE_SG_LOG": str(log)}))
        check("S8 刪掉 .cs(T4)→ no-files", j2.get("status") == "no-files" and not log.exists(), str(j2))
        _lwt_put(root, "src/App/Other.cs", "namespace App;\npublic class Other { }\n", since + 5)
        _lwt_run(root, helper, "--worktree", "--since", str(since), "--json", env={"FAKE_SG_LOG": str(log)})
        check("★對照★ 同一個現場再加一支 .cs → ast-grep 被叫", log.exists(), "")
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        _sh.rmtree(root, ignore_errors=True)


def t_lint_new_worktree_csharp_cap():
    """[S9] 這回合改的檔(不分語言,.md/.json 等除外)超過 50 支 → not-checked、類別 deliberate、ast-grep 不被叫(實測 T6:60 支;預期值表 S9);
    對照 40 支(T5)照常檢查;30 支 .cs 加 30 支 .py 也算超過(上限不分語言)。翻紅釘:拿掉 _LINT_WT_MAX_FILES 上限 → 60 支那條紅。"""
    print("t_lint_new_worktree_csharp_cap")
    import shutil as _sh
    import time as _t
    helper = Path(tempfile.mkdtemp(prefix="gctl-cscaph-"))
    _lwt_fake_sg(helper)
    log = helper / "sg.log"
    roots = []
    try:
        for label, n_cs, n_py, want_checked in (("60 支 .cs", 60, 0, False), ("40 支 .cs", 40, 0, True), ("30 支 .cs 加 30 支 .py", 30, 30, False)):
            root, _git = _cswt_repo()
            roots.append(root)
            log.unlink(missing_ok=True)
            since = _t.time()
            for i in range(n_cs):
                _lwt_put(root, f"src/App/Gen{i}.cs", f"namespace App;\npublic class Gen{i} {{ }}\n", since + 5)
            for i in range(n_py):
                _lwt_put(root, f"tools/gen{i}.py", f"X{i} = {i}\n", since + 5)
            r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json", env={"FAKE_SG_LOG": str(log)})
            j = _lwt_json(r)
            if want_checked:
                check(f"★對照★ {label} → 照常檢查(ast-grep 被叫、不是 not-checked)", log.exists() and j.get("status") != "not-checked", f"rc={r.returncode} {j}")
            else:
                check(f"S9 {label} → not-checked、rc3、類別 deliberate", j.get("status") == "not-checked" and r.returncode == 3
                      and j.get("unchecked_kind") == "deliberate", f"rc={r.returncode} {(r.stdout + r.stderr)[-500:]}")
                check(f"S9 {label} → ast-grep 沒被叫", not log.exists(), "")
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        for root in roots:
            _sh.rmtree(root, ignore_errors=True)


def t_stop_lint_hook_csharp():
    """[S10] Stop 鉤子遇到 S6 的情境(真 lumos、真 ast-grep、真 C# 規則包):輸出 decision block、理由含檔:行、規則名、型錄代號與放行指令;
    同一批第二次不擋;治理帳只多一筆。預期值:實測 T2 與預期值表 S10。對照:沒宣告 ast-grep 的 C# 專案安靜通過。"""
    print("t_stop_lint_hook_csharp")
    import os as _os
    import shutil as _sh
    import time as _t
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,這支整支沒驗到(CI 有裝會照跑)")
    base = Path(tempfile.mkdtemp(prefix="gctl-csslh-"))
    try:
        env, _home, repo, lbin = _slh_env(base / "real", real_lumos=True)
        root, _git = _cswt_repo()
        _sh.rmtree(repo)
        _sh.move(str(root), str(repo))
        env["PATH"] = str(lbin) + _os.pathsep + _cswt_real_path(sg)
        sid = "cs-1"
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt_id": "cp1", "cwd": str(repo)}, env)
        _t.sleep(0.05)
        (repo / "src" / "App" / "Svc.cs").write_text(_CSWT_OLD + _CSWT_NEW, encoding="utf-8")
        stop = {"hook_event_name": "Stop", "session_id": sid, "prompt_id": "cp1", "cwd": str(repo), "stop_hook_active": False}
        r = _slh_run(stop, env)
        b = _slh_block(r)
        check("S10 回合裡新增一處空 catch → decision block、首行 LUMOS-STOP-LINT:", b is not None and b["reason"].startswith("LUMOS-STOP-LINT:"),
              f"{r.stdout[-300:]} {r.stderr[-600:]}")
        check("S10 理由含檔:行、規則名、型錄代號與放行指令", b is not None and "src/App/Svc.cs:8" in b["reason"] and "cs-empty-catch" in b["reason"]
              and "[SGC-1]" in b["reason"] and "lumos lint-waive" in b["reason"], str(b))
        check("S10 停放級的 async void 不在理由裡", b is not None and "[SGC-2]" not in b["reason"], str(b))
        r2 = _slh_run(dict(stop, stop_hook_active=True), env)
        check("S10 同一批第二次 → 不擋", _slh_block(r2) is None, r2.stdout[-200:])
        evs = _lnc_gov(repo, "stop-lint")
        check("S10 治理帳只多一筆 stop-lint", len(evs) == 1, str(evs))
        env2, _h2, repo2, lbin2 = _slh_env(base / "plain", real_lumos=True, lint_text='{"cs": ["dotnet format --verify-no-changes"]}')
        env2["PATH"] = str(lbin2) + _os.pathsep + _cswt_real_path(sg)
        (repo2 / "Svc.cs").write_text(_CSWT_OLD, encoding="utf-8")
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "cs-2", "prompt_id": "cp2", "cwd": str(repo2)}, env2)
        _t.sleep(0.05)
        (repo2 / "Svc.cs").write_text(_CSWT_OLD + _CSWT_NEW, encoding="utf-8")
        r3 = _slh_run({"hook_event_name": "Stop", "session_id": "cs-2", "prompt_id": "cp2", "cwd": str(repo2), "stop_hook_active": False}, env2)
        check("★對照★ 沒宣告 ast-grep 的 C# 專案 → 不擋", _slh_block(r3) is None and r3.returncode == 0, r3.stdout[-200:] + r3.stderr[-200:])
    finally:
        _sh.rmtree(base, ignore_errors=True)


# ── C# 指標條款:技能文件小節與停放規則 cs-metriccollector-null-scope([[Projects/CSharp_OpenTelemetry指標條款_計劃]])──────────
# 白話:指標像店裡的計數器。「下單後加一、標著是哪個管道下的單」在測試裡就驗得了(綁 [test:]);「尖峰 p95 低於 200 毫秒」要營運環境才看得到(只能 [manual:])。
# 測試裡收集器的第一個參數要傳這支測試自己那台主機的工廠;傳 null 會聽到整個程序共用的那一個,平行測試互相汙染——停放規則抓的就是這個寫法。
# 判準來源:計劃的驗收條款 S5 到 S8 與預期值表、重建實驗的寫法實掃表,不照規則 YAML 抄。

_CSMC = "cs-metriccollector-null-scope"
_CSMC_CODE = "SGC-4"                       # 型錄〈告警型錄〉節首段原本就保留給這條規則的代號(計劃〈已裁定〉2)
_CSMC_MISS = ("known-miss-VariableAndDefault.cs", "known-miss-AssignCastCommentDefaultT.cs")
_CSMC_FP = "review-fp-WrappedNew.cs"
# (該不該報, 一行 C#, 這一行釘的是什麼)。放在類別層的寫 "field",其餘放進方法裡。
_CSMC_SHAPES = (
    (True, "field", 'private MetricCollector<long> _f = new(null, "X", "y");', "欄位宣告的目標型別 new"),
    (True, "stmt", 'var a = new MetricCollector<long>(null, "X", "y");', "基本款:第一個位置參數是 null"),
    (True, "stmt", 'var b = new MetricCollector<long>(meterScope: null, meterName: "X", instrumentName: "y");', "具名 meterScope: null"),
    (True, "stmt", 'MetricCollector<long> c = new(null, "X", "y");', "區域變數的目標型別 new"),
    (True, "stmt", 'var d = new MetricCollector<long>(null!, "X", "y");', "null! 也算 null"),
    (True, "stmt", 'var e = new MetricCollector<long>(meterName: "X", instrumentName: "y", meterScope: null);', "具名 meterScope 排最後"),
    (True, "stmt", 'var f = new Microsoft.Extensions.Diagnostics.Metrics.Testing.MetricCollector<double>(null, "X", "y");', "型別帶完整命名空間"),
    (True, "stmt", 'using var g = new MetricCollector<long>(null, "X", "y");', "using 宣告"),
    (True, "stmt", 'var h = new MetricCollector<long>(meterScope: null!, meterName: "X", instrumentName: "y");', "具名加 null!"),
    (True, "stmt", 'Microsoft.Extensions.Diagnostics.Metrics.Testing.MetricCollector<long> i = new(null, "X", "y");', "目標型別 new、宣告型別帶命名空間"),
    (False, "stmt", 'var j = new MetricCollector<long>(mf, "X", "y");', "傳工廠"),
    (False, "stmt", 'var k = new MetricCollector<long>(instrument);', "單參數(直接給儀器)"),
    (False, "stmt", 'var l = new MetricCollector<long>(mf, "X", "y", null);', "null 在第四個參數(時間來源)"),
    (False, "stmt", 'var m = new OtherThing<long>(null, "X", "y");', "別的型別"),
    (False, "stmt", 'var n = new MetricCollector<long>(meterName: null, meterScope: mf, instrumentName: "y");', "排第一的是別的具名參數"),
    (False, "stmt", 'var o = new MetricCollector<long>(meterScope: mf, meterName: "X", instrumentName: null);', "別的具名參數是 null"),
    (False, "stmt", 'var p = new MetricCollector<long>(meterScopeName: null, meterName: "X");', "參數名只是以 meterScope 開頭"),
    (False, "stmt", 'var q = new MetricCollector<long>(xmeterScope: null, meterName: "X");', "參數名只是以 meterScope 結尾"),
    (False, "stmt", 'var r = new MetricCollector<long>(mf!, "X", "y");', "工廠加驚嘆號不是 null"),
    (False, "stmt", 'var s = new MetricCollector<long>(meterScope: mf!, meterName: "X", instrumentName: "y");', "具名工廠加驚嘆號"),
    (False, "stmt", 'var t = new MyMetricCollector<long>(null, "X", "y");', "型別名只是以 MetricCollector 結尾"),
    (False, "stmt", 'var u = new MetricCollectorFactory(null, "X", "y");', "型別名只是以 MetricCollector 開頭"),
    (False, "stmt", 'OtherThing<long> v = new(null, "X", "y");', "目標型別 new、宣告的是別的型別"),
    (False, "stmt", 'MetricCollector<long> w = new(mf, "X", "y");', "目標型別 new 傳工廠"),
    (False, "stmt", 'MyMetricCollector<long> x = new(null, "X", "y");', "目標型別 new、宣告型別只是以 MetricCollector 結尾"),
    (False, "stmt", 'MetricCollectorFactory y = new(null, "X", "y");', "目標型別 new、宣告型別只是以 MetricCollector 開頭"),
)


def _csmc_source(shapes):
    """把 (該不該報, 位置, 一行, 說明) 排成一支 C# → (全文, {行號: (該不該報, 說明)})。"""
    out, where = ["class S", "{"], {}
    for want, kind, code, note in shapes:
        if kind == "field":
            out.append("    " + code)
            where[len(out)] = (want, note)
    out += ["    void M(IMeterFactory mf, Counter<long> instrument)", "    {"]
    for want, kind, code, note in shapes:
        if kind != "field":
            out.append("        " + code)
            where[len(out)] = (want, note)
    out += ["    }", "}"]
    return "\n".join(out) + "\n", where


def t_csharp_rulepack_metriccollector_null_scope_shape():
    """[S5] MetricCollector 的 meterScope 寫成 null(位置、具名、null!、目標型別 new、完整命名空間)→ 停放設定掃得到;
    傳工廠、單參數、null 在別的位置、別的型別、名字只是相像 → 不報。預期值:計劃預期值表 S5 與重建實驗的寫法實掃表。
    翻紅釘(規則每個條件各一):拿掉「第一個位置」→ 第四個參數那行紅;拿掉「不是具名」→ meterName: null 那行紅;
    具名那支不比參數名或拿掉頭尾錨 → 別的具名參數、meterScopeName、xmeterScope 三行各自紅;null! 那支不查裡面是 null → mf! 兩行紅;
    型別 regex 拿掉、拿掉頭錨、拿掉 < → OtherThing、MyMetricCollector、MetricCollectorFactory 各自紅;拿掉命名空間前綴 → 完整命名空間那行紅;
    目標型別 new 那支拿掉、不往外找宣告、不比宣告型別、不比引數 → 對應那幾行各自紅。"""
    print("t_csharp_rulepack_metriccollector_null_scope_shape")
    sg = _cssec_need_sg()
    m = _ktpack()
    pack = _cspack_repo() / _CSPACK_REL
    src, where = _csmc_source(_CSMC_SHAPES)
    got = set(_cspack_lines(m, sg, "sgconfig-unwired.yml", src, _CSMC) or [])
    for no, (want, note) in sorted(where.items()):
        check(f"S5 {'要報' if want else '不報'}:{note}", (no in got) == want, f"第 {no} 行 {src.splitlines()[no - 1].strip()};命中行 {sorted(got)}")
    check("S5 命中的行都在表裡(沒有多報到別行)", got <= set(where), str(sorted(got - set(where))))
    check("★對照★ 表裡要報與不報的都有(不是整批命中或整批落空)", sum(1 for w, _n in where.values() if w) == 10
          and sum(1 for w, _n in where.values() if not w) == 16, str(where))
    check("S5 接閘設定掃同一支 → 0 筆(停放級不進閘)", _cspack_lines(m, sg, "sgconfig.yml", src) == [],
          str(_cspack_lines(m, sg, "sgconfig.yml", src)))
    # 預期值表 S5 的兩個字面輸入
    check("S5 預期值表:null 加 Demo/hits → 1 筆", len(_cspack_lines(m, sg, "sgconfig-unwired.yml",
          'class A { void M() { var c = new MetricCollector<long>(null, "Demo", "hits"); } }\n', _CSMC) or []) == 1, "")
    check("S5 預期值表:mf 加 Shop.Orders/orders.placed → 0 筆", _cspack_lines(m, sg, "sgconfig-unwired.yml",
          'class A { void M(IMeterFactory mf) { var c = new MetricCollector<long>(mf, "Shop.Orders", "orders.placed"); } }\n', _CSMC) == [], "")
    rule = next((r for r in m.alert_load_rules(pack) if r["id"] == _CSMC), {})
    check(f"S5 規則放停放級、訊息帶型錄代號 {_CSMC_CODE}", rule.get("dir") == "rules-unwired" and m.alert_rule_code(rule, "SGC-") == _CSMC_CODE, str(rule)[:300])
    plain = [f for f in sorted((pack / "samples" / "bad" / _CSMC).glob("*.cs")) if f.name not in _CSMC_MISS]
    hits = {Path(h[1]).name for h in (m.alert_scan(sg, pack, "sgconfig-unwired.yml", pack / "samples" / "bad" / _CSMC) or []) if h[0] == _CSMC}
    check("S5 壞例(不含已知漏的那兩支)每一支都被這條規則命中", bool(plain) and hits == {f.name for f in plain}, f"{[f.name for f in plain]} 命中 {sorted(hits)}")


def t_csharp_rulepack_metriccollector_known_gaps_pinned():
    """[S6] ★已知缺口,釘成「目前不報」★ 規則只看語法、不追值,下面六種該抓卻抓不到:
      ①值為 null 的變數 ②`default`(樣本 known-miss-VariableAndDefault.cs);
      ③指派式的目標型別 new ④轉型的 null ⑤註解擋在 null 前面 ⑥`default(IMeterFactory)`(樣本 known-miss-AssignCastCommentDefaultT.cs)。
    ★已知誤報,釘成「目前會報」★ 宣告成 MetricCollector 的變數、初始值裡包著別的 new(null, …)(樣本 review-fp-WrappedNew.cs)。
    這支測試不是在說「不報是對的」:哪天規則補上其中一種,這裡會紅——那時把那一種搬進壞例與形狀表的「要報」,同時改規則檔頭、型錄那一列與技能文件。
    預期值:計劃預期值表 S6。翻紅釘:樣本那幾種寫法被換掉 → 「樣本含…寫法」紅;掃描落空卻當 0 筆 → 對照那條紅(同一支檔換成字面 null 就要報);
    規則檔頭拿掉已知漏或樣本檔名 → 檔頭那條紅;規則收窄到不報已知誤報樣本 → 誤報那條紅。"""
    print("t_csharp_rulepack_metriccollector_known_gaps_pinned")
    m = _ktpack()
    pack = _cspack_repo() / _CSPACK_REL
    f1, f2 = (pack / "samples" / "bad" / _CSMC / n for n in _CSMC_MISS)
    fp = pack / "samples" / "good" / _CSMC / _CSMC_FP
    t1, t2, tfp = (f.read_text(encoding="utf-8") if f.is_file() else "" for f in (f1, f2, fp))
    check("S6 樣本①②含兩種已知漏的寫法(值為 null 的變數、default)", "object? scope = null;" in t1
          and 'new MetricCollector<long>(scope, ' in t1 and 'new MetricCollector<long>(default, ' in t1, t1[:400])
    check("S6 樣本③到⑥含四種探針看到的漏(指派式目標型別 new、轉型的 null、註解在前、default(T))", '_c = new(null, ' in t2
          and '((IMeterFactory?)null, ' in t2 and '(/* scope */ null, ' in t2 and '(default(IMeterFactory), ' in t2, t2[:600])
    check("S6 已知誤報樣本寫的是「宣告成 MetricCollector、初始值裡包著別的 new(null, …)」", "MetricCollector<long> c = Attach(mf, new(null, " in tfp, tfp[:500])
    rf = pack / "rules-unwired" / (_CSMC + ".yml")
    head = "\n".join(ln for ln in (rf.read_text(encoding="utf-8") if rf.is_file() else "").splitlines() if ln.startswith("#"))
    check("S6 規則檔頭寫明已知漏(變數、default)、已知誤報與三支樣本檔名", "已知漏" in head and "變數" in head and "default" in head and "已知誤報" in head
          and all(n in head for n in (*_CSMC_MISS, _CSMC_FP)), head[:800])
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    for f, what in ((f1, "①②值為 null 的變數與 default"), (f2, "③到⑥指派式目標型別 new、轉型的 null、註解在前、default(T)")):
        got = m.alert_scan(sg, pack, "sgconfig-unwired.yml", f)
        check(f"★已知缺口★ {what}:目前不報(0 筆)", got == [], str(got))
    ctl = _cspack_lines(m, sg, "sgconfig-unwired.yml", t1.replace("(scope, ", "(null, ").replace("(default, ", "(null, "), _CSMC)
    check("★對照★ 樣本①②把變數與 default 換成字面 null → 兩處都報(上面的 0 筆不是掃描落空)", ctl is not None and len(ctl) == 2, str(ctl))
    ctl2 = _cspack_lines(m, sg, "sgconfig-unwired.yml", t2.replace("((IMeterFactory?)null, ", "(null, ").replace("(/* scope */ null, ", "(null, ")
                         .replace("(default(IMeterFactory), ", "(null, "), _CSMC)
    check("★對照★ 樣本③到⑥把轉型、註解、default(T) 換成字面 null → 那三處都報(指派式那一處照樣漏)", ctl2 is not None and len(ctl2) == 3, str(ctl2))
    hit = {cfg: m.alert_scan(sg, pack, cfg, fp) for _d, cfg in m.ALERT_LEVELS}
    check("★已知誤報★ 樣本 review-fp-WrappedNew.cs:停放設定報 1 處、就是這條規則;接閘與覆核 0 處",
          [h[0] for h in hit["sgconfig-unwired.yml"] or []] == [_CSMC] and hit["sgconfig.yml"] == [] and hit["sgconfig-review.yml"] == [], str(hit)[:400])


def _csmc_skill_section():
    skill = (_cspack_repo() / _CSSKILL_REL).read_text(encoding="utf-8")
    return _cssec_md_section(skill, "## 指標當驗收證據") or ""   # 取一節走資安那批既有的函式(圍欄裡的行不當標題),不另寫切法


def t_csharp_idioms_metric_clause_section():
    """[S7] csharp-idioms 技能檔〈指標當驗收證據〉的條款範例:計數類綁 [test:];講百分位或毫秒的只准 [manual:],
    而且每個 [manual:] 寫齊查詢式、時間窗、環境三要素(分號隔開、沒被內含的右中括號截斷);範例條款過得了計劃條款的文法。
    好例與壞例另由 t_csharp_idioms_metric_good_bad_examples 守(S8),一支測試證一條條款。
    預期值:計劃範圍 3 與 S7。翻紅釘:計數類改綁 manual、百分位改綁 test、三要素少一個、manual 裡放 [5m]、
    拿掉講三要素或右中括號的那一句、好例說明不寫綁的測試名、範例標籤換回付款方式 → 各自紅。"""
    print("t_csharp_idioms_metric_clause_section")
    import re as _re
    sec = _csmc_skill_section()
    check("★前置★ 技能檔有〈指標當驗收證據〉一節", bool(sec), "")
    m = _lng_module()
    clauses = [ln.strip() for ln in sec.splitlines() if _re.match(r"\s*- \[S\d+\]", ln)]
    count = [c for c in clauses if "[test:" in c]
    env = [c for c in clauses if "[manual:" in c]
    check("S7 條款範例:計數類(綁 test)與環境類(綁 manual)各至少一條、沒有兩種都沒綁的", bool(count) and bool(env) and len(count) + len(env) == len(clauses), str(clauses))
    for c in clauses:
        ok, _kind, why = m._clause_grammar(m._clause_body_of(c))
        check(f"S7 範例條款過得了條款文法:{c[:24]}…", ok, why)
        slow = bool(_re.search(r"p9\d|百分位|毫秒|延遲", c))
        check(f"S7 講百分位或毫秒的只准 manual、計數類不講毫秒:{c[:24]}…", slow == ("[manual:" in c) and slow != ("[test:" in c), c)
    for c in env:
        mm = m.MANUAL_REF_RE.search(c)
        parts = [p.strip() for p in _re.split(r"[;;]", mm.group(1))] if mm else []
        check(f"S7 [manual:] 寫齊三要素(查詢式;時間窗;環境):{c[:24]}…", len(parts) == 3 and all(parts), str(parts))
        check(f"S7 [manual:] 沒被內含的右中括號截斷(標記就是行尾):{c[:24]}…", mm is not None and mm.end() == len(c), c[-80:])
    check("S7 講明三要素(查詢式、時間窗、環境)", "查詢式;時間窗;環境" in sec, "")
    check("S7 講明標記裡不能有右中括號", "右中括號" in sec, "")
    pay = _re.findall(r"(?i)pay|付款|收費|扣款|金流", sec)
    check("S7 整節不出現收費字眼(範例條款帶收費字眼,照抄的計劃會被規格閘判成風險高)", bool(sec) and pay == [], str(pay))
    check("S7 計數類範例綁的測試名寫在文件的好例說明裡(測試名要夠獨特)", bool(count) and all(
        (m.TEST_REF_RE.search(c).group(1).strip() in sec.replace(c, "")) for c in count), str(count))


def t_csharp_idioms_metric_good_bad_examples():
    """[S8] csharp-idioms 技能檔〈指標當驗收證據〉的好例與壞例:好例先等再讀(WaitForMeasurementsAsync 帶 WaitAsync 時限、
    排在讀快照之前)、工廠從這支測試自己的主機拿;壞例真的會被停放規則命中、好例在三級設定下都是 0 筆;小節點名停放規則與設定檔、
    講明已知漏兩種與已知誤報;小節寫的型錄代號等於規則檔訊息開頭的代號。條款範例另由 t_csharp_idioms_metric_clause_section 守(S7)。
    預期值:計劃範圍 2 與 S8。翻紅釘:好例拿掉時限、好例先讀後等、好例傳 null、好例不從主機拿工廠、壞例改成傳工廠、
    拿掉規則名或停放設定檔名、拿掉「已知漏兩種」、小節的代號寫成別的號 → 各自紅。"""
    print("t_csharp_idioms_metric_good_bad_examples")
    import re as _re
    sec = _csmc_skill_section()
    check("★前置★ 技能檔有〈指標當驗收證據〉一節", bool(sec), "")
    blocks = _kt_fence_blocks(_ktpack(), sec, "csharp")   # 取某語言圍欄一律走共用那支(看得見未閉合圍欄、語言照 info string 第一個字)
    bad = [b for b in blocks if b.lstrip().startswith("// 壞")]
    good = [b for b in blocks if b.lstrip().startswith("// 好")]
    check("S8 小節有一段壞例、一段好例(csharp 區塊,首行註解標壞或好)", len(bad) == 1 and len(good) == 1, f"{len(blocks)} 段")
    g = good[0] if good else ""
    wait = _re.search(r"WaitForMeasurementsAsync\([^)]*\)\.WaitAsync\(TimeSpan\.From\w+\(\d+\)\)", g)
    check("S8 好例:等量測帶時限(WaitForMeasurementsAsync(…).WaitAsync(TimeSpan…))", wait is not None, g[:400])
    check("S8 好例:先等再讀(等排在 GetMeasurementSnapshot 之前)", "WaitForMeasurementsAsync" in g and "GetMeasurementSnapshot" in g
          and g.index("WaitForMeasurementsAsync") < g.index("GetMeasurementSnapshot"), g[:400])
    check("S8 好例:工廠從這支測試自己的主機拿", "GetRequiredService<IMeterFactory>()" in g, g[:400])
    check("S8 小節點名停放規則與它的設定檔、講明是停放級不接閘", _CSMC in sec and "sgconfig-unwired.yml" in sec and "停放級" in sec and "不接閘" in sec, "")
    check("S8 小節講明已知漏兩種(值為 null 的變數、default)與已知誤報", "已知漏兩種" in sec and "default" in sec and "變數" in sec and "已知誤報" in sec, "")
    pack = _cspack_repo() / _CSPACK_REL
    pm = _ktpack()
    rule = next((r for r in pm.alert_load_rules(pack) if r["id"] == _CSMC), {})
    tag = _re.search(r"`" + _re.escape(_CSMC) + r"`[((]型錄代號 (SGC-\d+)[))]", sec)
    check("S8 小節寫的型錄代號等於規則檔訊息開頭的代號", tag is not None and bool(rule) and tag.group(1) == pm.alert_rule_code(rule, "SGC-"),
          f"小節 {tag.group(1) if tag else None};規則檔 {pm.alert_rule_code(rule, 'SGC-') if rule else None}")
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    bhit = _cspack_lines(pm, sg, "sgconfig-unwired.yml", bad[0] if bad else "", _CSMC)
    check("S8 壞例區塊被停放規則命中", bhit is not None and len(bhit) >= 1, (bad or [""])[0][:300])
    for _d, cfg in pm.ALERT_LEVELS:
        check(f"S8 好例區塊用 {cfg} 掃 0 筆", bool(g) and _cspack_lines(pm, sg, cfg, g) == [], str(_cspack_lines(pm, sg, cfg, g)))


_CSPERF_HEADINGS = ("### 查詢次數", "### 外呼次數", "### 條款怎麼寫", "### 要量毫秒時:存成交付證據", "### 常見的坑")
_CSPERF_GOOD_NAME = "Orders_with_lines_query_count_does_not_grow_with_rows"


# ── 效能假設檔與查詢預算(第一階段;預期值:Projects/效能假設檔與查詢預算_計劃 的預期值表) ──
def _pa_run(root, *args):
    import subprocess as sp
    return sp.run([sys.executable, GRAPHCTL, "perf-assume", *args, "--repo", str(root)], capture_output=True, text=True)


def _pa_day(delta=0):
    import datetime as _dt
    return (_dt.date.today() + _dt.timedelta(days=delta)).isoformat()


def _pa_sample(**endpoint_over):
    """計劃範圍 1 的最小例(確認日期用今天,免得測試自己過期)。"""
    ep = {"rps": {"low": 5, "expected": 20, "high": 60}, "peak_rps": 120, "latency_budget_ms": {"p50": 30, "p95": 120},
          "max_queries_per_request": 2, "rw": "read", "source": "assumed", "confirmed": _pa_day()}
    ep.update(endpoint_over)
    return {"version": 1, "engine": "postgresql", "engine_major": 18, "calibrate_ratio": 3,
            "tables": {"public.orders": {"rows": {"low": 600000, "expected": 2000000, "high": 6000000},
                                         "source": "assumed", "confirmed": _pa_day(),
                                         "columns": {"status": {"distinct": 5, "skew": {"kind": "top", "top": [0.6, 0.2]},
                                                                "null_frac": 0, "correlated_with": [],
                                                                "source": "estimated", "confirmed": _pa_day()}}}},
            "endpoints": {"GET /orders/{id}": ep}}


def _pa_write(root, obj):
    import json
    d = Path(root) / ".lumos"
    d.mkdir(exist_ok=True)
    (d / "perf-assumptions.json").write_text(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False), encoding="utf-8")


def _pa_check(root, obj):
    """寫假設檔後跑 check --json → (結束碼, findings, 兩個輸出接起來)。"""
    import json
    _pa_write(root, obj)
    r = _pa_run(root, "check", "--json")
    try:
        f = json.loads(r.stdout).get("findings", [])
    except ValueError:
        f = None
    return r.returncode, f, r.stdout + r.stderr


def _pa_codes(findings, level=None):
    return [x.get("code") for x in (findings or []) if level is None or x.get("level") == level]


def _pa_results(rows, **over):
    d = {"version": 1, "kind": "budget-results", "rows": rows}
    d.update(over)
    return d


def _pa_budget(root, results, *extra):
    import json
    p = Path(root) / "results.json"
    p.write_text(results if isinstance(results, str) else json.dumps(results), encoding="utf-8")
    r = _pa_run(root, "budget", "--results", str(p), "--json", *extra)
    try:
        f = json.loads(r.stdout).get("findings", [])
    except ValueError:
        f = None
    return r, f


def _pa_six():
    """六個端點,平常每秒次數依序 20、5、2、0.5、1、1(原型用的那一組),每個上限 1。"""
    a = _pa_sample()
    a["endpoints"] = {}
    for i, rps in enumerate((20, 5, 2, 0.5, 1, 1)):
        a["endpoints"][f"GET /e{i}/{{id}}"] = {"rps": {"low": 0, "expected": rps, "high": 100}, "peak_rps": 120,
                                               "max_queries_per_request": 1, "source": "assumed", "confirmed": _pa_day()}
    return a


def t_perf_assume_check_rows_bounds():
    """[S1] 表的列數上下界:最小例沒有格式錯;下界大於預期 → 列出那張表、回 2;缺上界同樣回 2。"""
    print("t_perf_assume_check_rows_bounds")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        rc, f, out = _pa_check(td, _pa_sample())
        check("S1 最小例沒有格式錯、回 0", rc == 0 and f is not None and _pa_codes(f, "error") == [], out)
        a = _pa_sample()
        a["tables"]["public.orders"]["rows"]["low"] = 9000000
        rc, f, out = _pa_check(td, a)
        e = [x for x in (f or []) if x.get("level") == "error"]
        check("S1 下界 9000000 大於預期 → 列出那張表、回 2", rc == 2 and len(e) == 1 and e[0].get("subject") == "public.orders"
              and e[0].get("code") == "rows-bounds", out)
        a = _pa_sample()
        a["tables"]["public.orders"]["rows"]["expected"] = 7000000
        rc, f, out = _pa_check(td, a)
        check("S1 預期大於上界 → 回 2", rc == 2 and "rows-bounds" in _pa_codes(f, "error"), out)
        a = _pa_sample()
        del a["tables"]["public.orders"]["rows"]["high"]
        rc, f, out = _pa_check(td, a)
        check("S1 缺上界 → 列出那張表、回 2", rc == 2 and any(x.get("subject") == "public.orders" for x in f or []
                                                    if x.get("level") == "error"), out)
        r = _pa_run(td, "check")
        check("S1 文字輸出也列出表名與格式錯字樣", r.returncode == 2 and "public.orders" in r.stdout and "格式錯" in r.stdout, r.stdout + r.stderr)


def t_perf_assume_check_source_required():
    """[S2] 每一筆表、欄位、端點都要有來源與確認日期;來源只收三態;日期要剛好十個字。"""
    print("t_perf_assume_check_source_required")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        a = _pa_sample()
        del a["endpoints"]["GET /orders/{id}"]["confirmed"]
        rc, f, out = _pa_check(td, a)
        e = [x for x in (f or []) if x.get("level") == "error"]
        check("S2 端點拿掉確認日期 → 列出那個端點、回 2", rc == 2 and len(e) == 1 and e[0].get("subject") == "GET /orders/{id}", out)
        a = _pa_sample()
        a["tables"]["public.orders"]["source"] = "guess"
        rc, f, out = _pa_check(td, a)
        check("S2 來源寫成 guess → 回 2", rc == 2 and "source-invalid" in _pa_codes(f, "error"), out)
        a = _pa_sample()
        del a["tables"]["public.orders"]["columns"]["status"]["source"]
        rc, f, out = _pa_check(td, a)
        check("S2 欄位缺來源 → 回 2 並指到那一欄", rc == 2 and any("status" in str(x.get("subject")) for x in f or []
                                                       if x.get("level") == "error"), out)
        for bad in ("20261208", "2026-W50-1", "2026-12-8", " 2026-12-08"):
            a = _pa_sample(confirmed=bad)
            rc, f, out = _pa_check(td, a)
            check(f"S2 確認日期寫成 {bad!r} → 格式錯、回 2", rc == 2 and "confirmed-invalid" in _pa_codes(f, "error"), out)


def t_perf_assume_check_route_template_only():
    """[S3] 端點鍵只收路由樣板:含 ? @ % 是格式錯,而且任何訊息都不印鍵的原文;大括號樣板段裡的問號不算。"""
    print("t_perf_assume_check_route_template_only")
    import tempfile

    def one(key, drop_confirmed=False):
        a = _pa_sample()
        ep = a["endpoints"].pop("GET /orders/{id}")
        if drop_confirmed:
            del ep["confirmed"]
        a["endpoints"][key] = ep
        with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
            rc, f, out = _pa_check(td, a)
            txt = _pa_run(td, "check")
            return rc, f, out + txt.stdout + txt.stderr
    rc, f, out = one("GET /customers/lookup/user301@example.test")
    check("S3 鍵含 @ → 格式錯、回 2", rc == 2 and "route-not-template" in _pa_codes(f, "error"), out)
    check("S3 全部輸出找不到 example.test", "example.test" not in out, out)
    rc, f, out = one("GET /customers/lookup/user301@example.test", drop_confirmed=True)
    check("S3 同一個鍵又缺確認日期 → 兩則格式錯", rc == 2 and len(_pa_codes(f, "error")) == 2, out)
    check("S3 兩則訊息都找不到 example.test", "example.test" not in out, out)
    rc, f, out = one("GET /lookup/user301%40example.test")
    check("S3 鍵含 % → 格式錯,輸出找不到 example.test", rc == 2 and "route-not-template" in _pa_codes(f, "error")
          and "example.test" not in out, out)
    rc, f, out = one("GET /orders/{id}?page=2")
    check("S3 樣板後面接查詢字串 → 格式錯", rc == 2 and "route-not-template" in _pa_codes(f, "error"), out)
    for key in ("GET /customers/lookup/{email}", "GET /orders/{id?}", "GET /orders/{id:int?}/items"):
        rc, f, out = one(key)
        check(f"S3 合法樣板 {key} → 沒有格式錯", rc == 0 and _pa_codes(f, "error") == [], out)
    for key in ("get /orders/{id}", "GET  /orders/{id}", "GET", "GET /a b"):
        rc, f, out = one(key)
        check(f"S3 鍵的寫法不合({key!r}) → 格式錯", rc == 2 and _pa_codes(f, "error") != [], out)


def t_perf_assume_check_correlation_pairs():
    """[S4] 欄位相關要成對宣告:對方沒回指、或指到不存在的欄位 → 列出這一對、回 2;成對時不報。"""
    print("t_perf_assume_check_correlation_pairs")
    import tempfile

    def col(corr):
        return {"distinct": 50, "correlated_with": corr, "source": "estimated", "confirmed": _pa_day()}
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        a = _pa_sample()
        a["tables"]["public.orders"]["columns"] = {"city": col(["zip"]), "zip": col([])}
        rc, f, out = _pa_check(td, a)
        e = [x for x in (f or []) if x.get("code") == "correlation-unpaired"]
        check("S4 city 指 zip、zip 沒回指 → 列出這一對、回 2", rc == 2 and len(e) == 1 and "city" in e[0].get("message", "")
              and "zip" in e[0].get("message", ""), out)
        a["tables"]["public.orders"]["columns"] = {"city": col(["zip"]), "zip": col(["city"])}
        rc, f, out = _pa_check(td, a)
        check("S4 兩邊互指 → 沒有格式錯", rc == 0 and _pa_codes(f, "error") == [], out)
        a["tables"]["public.orders"]["columns"] = {"city": col(["nope"])}
        rc, f, out = _pa_check(td, a)
        check("S4 指到不存在的欄位 → 回 2", rc == 2 and "correlation-unpaired" in _pa_codes(f, "error"), out)


def t_perf_assume_format_version_and_broken_json():
    """[S27] 假設檔讀不了(JSON 壞、同層重複鍵、版本不是 1):需要假設檔的每支子指令各印一行「擋下:」、回 2、不丟例外。"""
    print("t_perf_assume_format_version_and_broken_json")
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        res = Path(td) / "r.json"
        res.write_text(json.dumps(_pa_results([])), encoding="utf-8")
        cmds = (("check",), ("budget", "--results", str(res)), ("profile", "--source", "assumptions"))
        dup = '{"version": 1, "engine": "postgresql", "engine_major": 18, "tables": {"public.a": {}, "public.a": {}}}'
        v2 = dict(_pa_sample(), version=2)
        for body, why, word in (('{"version": 1,', "少了結尾", "擋下:"), (v2, "版本是 2", "只認版本 1"), (dup, "同層重複鍵", "重複"),
                                ("[1, 2]", "最外層不是物件", "擋下:"), (dict(_pa_sample(), version=True), "版本寫成布林", "只認版本 1"),
                                ({k: v for k, v in _pa_sample().items() if k != "version"}, "缺版本", "只認版本 1")):
            _pa_write(td, body)
            for c in cmds:
                r = _pa_run(td, *c)
                lines = [ln for ln in r.stderr.splitlines() if ln.startswith("擋下:")]
                check(f"S27 {why} → {c[0]} 一行擋下、回 2、標準輸出空、沒有錯誤堆疊",
                      r.returncode == 2 and len(lines) == 1 and word in lines[0] and r.stdout == "" and "Traceback" not in r.stderr,
                      f"rc={r.returncode} out={r.stdout!r} err={r.stderr!r}")


def t_perf_assume_check_number_and_date_validity():
    """[S28] 數字與日期的合法範圍(格式錯回 2);不認得的鍵、路由寫法可疑、日期晚一天只提醒(回 0)。"""
    print("t_perf_assume_check_number_and_date_validity")
    import tempfile
    T, C, E = ("tables", "public.orders"), ("tables", "public.orders", "columns", "status"), ("endpoints", "GET /orders/{id}")

    def run(path, key, val, top=False):
        a = _pa_sample()
        d = a
        for p in ([] if top else path):
            d = d[p]
        d[key] = val
        with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
            return _pa_check(td, a)
    bad = [("列數預期 -5", T + ("rows",), "expected", -5), ("校正門檻是 1", (), "calibrate_ratio", 1),
           ("確認日期 2026-02-30", E, "confirmed", "2026-02-30"), ("確認日期是後天", E, "confirmed", _pa_day(2)),
           ("引擎是空字串", (), "engine", ""), ("種類數 1.5", C, "distinct", 1.5), ("空值比例 7", C, "null_frac", 7),
           ("尖峰小於平常預期", E, "peak_rps", 5), ("列數是布林", T + ("rows",), "expected", True),
           ("上限是字串", E, "max_queries_per_request", "2"), ("上限是小數", E, "max_queries_per_request", 2.5),
           ("讀寫別不認得", E, "rw", "both"), ("偏斜清單是空的", C, "skew", {"kind": "top", "top": []}),
           ("偏斜加起來超過 1", C, "skew", {"kind": "top", "top": [0.7, 0.4]}), ("錯誤率 1.5", E, "error_rate", 1.5),
           ("引擎主版本是字串", (), "engine_major", "18")]
    for why, path, key, val in bad:
        rc, f, out = run(path, key, val, top=(path == ()))
        check(f"S28 {why} → 格式錯、回 2", rc == 2 and len(_pa_codes(f, "error")) >= 1, out)
    rc, f, out = run(C, "null_frac", 7)
    a = _pa_sample()
    a["tables"]["public.orders"]["columns"]["status"].update(distinct=1.5, null_frac=7)
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        rc, f, out = _pa_check(td, a)
    check("S28 種類數 1.5 加空值比例 7 → 兩筆格式錯", rc == 2 and len(_pa_codes(f, "error")) == 2, out)
    ok = [("種類數是 1", C, "distinct", 1), ("種類數是比例 0.25", C, "distinct", 0.25),
          ("偏斜加起來剛好是 1", C, "skew", {"kind": "top", "top": [0.2, 0.4, 0.07, 0.33]}),
          ("均勻", C, "skew", {"kind": "uniform"}), ("尖峰等於平常預期", E, "peak_rps", 20), ("校正門檻 1.5", (), "calibrate_ratio", 1.5)]
    for why, path, key, val in ok:
        rc, f, out = run(path, key, val, top=(path == ()))
        check(f"S28 {why} → 沒有格式錯", rc == 0 and _pa_codes(f, "error") == [], out)
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        import json
        txt = json.dumps(_pa_sample()).replace('"expected": 20', '"expected": 1e999999')
        check("★前置★ 換進了超大指數", "1e999999" in txt, "")
        _pa_write(td, txt)
        r = _pa_run(td, "check", "--json")
        check("S28 每秒次數寫成 1e999999 → 格式錯、回 2、沒有錯誤堆疊", r.returncode == 2 and "Traceback" not in r.stderr
              and '"error"' in r.stdout, r.stdout + r.stderr)
    rc, f, out = run((), "engine", "mysql", top=True)
    check("S28 引擎是 mysql → 一行說明只支援 PostgreSQL、不是格式錯、回 3", rc == 3 and _pa_codes(f) == ["engine-not-checked"]
          and "只支援 PostgreSQL" in f[0].get("message", ""), out)
    rc, f, out = run(E, "confirmed", _pa_day(1))
    check("S28 確認日期是明天 → 一行提醒、回 0", rc == 0 and _pa_codes(f) == ["confirmed-tomorrow"], out)
    rc, f, out = run(E, "owner", "team-a")
    check("S28 端點多一個鍵 owner → 一行提醒列出 owner、回 0", rc == 0 and _pa_codes(f) == ["unknown-key"]
          and "owner" in f[0].get("message", ""), out)
    for key, code in (("GET orders/{id}", "route-no-leading-slash"), ("GET /orders/12345", "route-numeric-segment")):
        a = _pa_sample()
        a["endpoints"][key] = a["endpoints"].pop("GET /orders/{id}")
        with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
            rc, f, out = _pa_check(td, a)
        check(f"S28 端點鍵 {key} → 只提醒({code})、回 0", rc == 0 and _pa_codes(f) == [code], out)
    a = _pa_sample()
    a["tables"], a["endpoints"] = {}, {}
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        rc, f, out = _pa_check(td, a)
    check("S28 表與端點都空 → 一行提醒「假設檔是空的」、回 0", rc == 0 and _pa_codes(f) == ["empty"], out)


def t_perf_assume_check_stale_reminder():
    """[S5] 來源是假設或估算、確認日期超過 90 天 → 過期提醒、回 0;剛好 90 天與來源是實測的不提醒。"""
    print("t_perf_assume_check_stale_reminder")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        for src, days, want in (("assumed", -91, ["stale"]), ("estimated", -91, ["stale"]), ("assumed", -90, []), ("measured", -91, [])):
            rc, f, out = _pa_check(td, _pa_sample(source=src, confirmed=_pa_day(days)))
            check(f"S5 來源 {src}、{-days} 天前 → {'一行過期提醒' if want else '不提醒'}、回 0", rc == 0 and _pa_codes(f) == want, out)
        _pa_write(td, _pa_sample(source="assumed", confirmed=_pa_day(-91)))
        r = _pa_run(td, "check")
        check("S5 文字輸出有一行提醒並寫出是哪個端點", r.returncode == 0 and len([x for x in r.stdout.splitlines() if "提醒" in x]) == 1
              and "GET /orders/{id}" in r.stdout, r.stdout + r.stderr)


def t_perf_assume_no_file_quiet():
    """[S20] 沒有假設檔的專案:check、profile、budget 各印一行說明、回 0、不丟例外。"""
    print("t_perf_assume_no_file_quiet")
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        res = Path(td) / "r.json"
        res.write_text(json.dumps(_pa_results([])), encoding="utf-8")
        for c in (("check",), ("budget", "--results", str(res)), ("profile", "--source", "assumptions")):
            r = _pa_run(td, *c)
            both = r.stdout + r.stderr
            check(f"S20 {c[0]} 沒有假設檔 → 一行說明、回 0", r.returncode == 0 and both.count("這個專案沒有效能假設檔") == 1
                  and len(both.strip().splitlines()) == 1 and "Traceback" not in both, f"rc={r.returncode} {both!r}")


def _pa_profile(root, *extra):
    import json
    r = _pa_run(root, "profile", "--source", "assumptions", *extra)
    try:
        return r, json.loads(r.stdout)
    except ValueError:
        return r, None


def t_perf_assume_profile_from_assumptions():
    """[S6] 假設檔轉成輪廓:每個端點一列、請求數 = 平常預期每秒次數 × 時間窗秒數、標明是預算不是量測;另兩張表空而且說明原因。"""
    print("t_perf_assume_profile_from_assumptions")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        _pa_write(td, _pa_six())
        r, d = _pa_profile(td, "--window-seconds", "30")
        eps = (d or {}).get("endpoints") or []
        check("S6 六個端點六列、回 0", r.returncode == 0 and len(eps) == 6, r.stdout[:300] + r.stderr)
        check("S6 時間窗 30 秒 → 請求數 600、150、60、15、30、30", [e.get("requests") for e in eps] == [600, 150, 60, 15, 30, 30],
              str([e.get("requests") for e in eps]))
        check("S6 每列:分位數來源是預算、依據是假設、時間窗秒數 30、起訖是空值、尖峰照宣告",
              bool(eps) and all(e.get("quantile_source") == "assumed_budget" and e.get("basis") == "assumed" and e.get("window_seconds") == 30
                                and e.get("window_start") is None and e.get("window_end") is None and e.get("peak_rps") == 120 for e in eps),
              str(eps[:1]))
        check("S6 最外層:版本 1、種類 profile、來源 assumptions、有取得時間",
              bool(d) and d.get("version") == 1 and d.get("kind") == "profile" and d.get("source") == "assumptions"
              and str(d.get("captured_at", "")).endswith("Z"), str({k: v for k, v in (d or {}).items() if k not in ("endpoints", "gaps")}))
        gaps = [g.get("what") for g in (d or {}).get("gaps") or []]
        check("S6 查詢統計與表大小各 0 列、gaps 各有一筆講整張空、兩個截斷旗標都是否",
              bool(d) and d.get("queries") == [] and d.get("tables") == [] and gaps.count("queries") == 1 and gaps.count("tables") == 1
              and d.get("queries_truncated") is False and d.get("tables_truncated") is False, str(gaps))
        check("S6 每請求查詢次數上限另放 budgets,不進端點那張表", bool(d) and len(d.get("budgets") or []) == 6
              and all(b.get("max_queries_per_request") == 1 for b in d["budgets"]) and all("max_queries_per_request" not in e for e in eps), "")
        r, d = _pa_profile(td)
        check("S6 不給時間窗 → 當成 86400 秒", bool(d) and [e.get("requests") for e in d.get("endpoints", [])]
              == [1728000, 432000, 172800, 43200, 86400, 86400], r.stdout[:200] + r.stderr)
        for w in ("0", "-5", "1.5", "abc"):
            r, d = _pa_profile(td, "--window-seconds", w)
            check(f"S6 時間窗給 {w} → 一行擋下、回 2、標準輸出空", r.returncode == 2 and r.stdout == ""
                  and len([x for x in r.stderr.splitlines() if x.startswith("擋下:")]) == 1, f"rc={r.returncode} {r.stdout!r} {r.stderr!r}")
        a = _pa_six()
        del a["endpoints"]["GET /e2/{id}"]["rps"]["expected"]
        _pa_write(td, a)
        r, d = _pa_profile(td, "--window-seconds", "30")
        check("S6 假設檔有格式錯 → 一行擋下、回 2、標準輸出空", r.returncode == 2 and r.stdout == "" and "擋下:" in r.stderr, r.stdout + r.stderr)
        r = _pa_run(td, "profile")
        check("S6 沒給來源 → 擋下、回 2", r.returncode == 2 and "擋下:" in r.stderr and r.stdout == "", r.stdout + r.stderr)


def t_perf_assume_profile_gap_not_zero():
    """[S7] 沒宣告錯誤率 → 錯誤數是空值不是 0、gaps 有說明;有宣告才算出來。"""
    print("t_perf_assume_profile_gap_not_zero")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        _pa_write(td, _pa_six())
        r, d = _pa_profile(td, "--window-seconds", "30")
        eps = (d or {}).get("endpoints") or []
        check("S7 六列的錯誤數都是空值(不是 0)", len(eps) == 6 and all("errors" in e and e["errors"] is None for e in eps), str(eps[:1]))
        check("S7 gaps 有一筆說明錯誤數", any(g.get("what") == "errors" for g in (d or {}).get("gaps") or []), str((d or {}).get("gaps")))
        a = _pa_six()
        a["endpoints"]["GET /e0/{id}"]["error_rate"] = 0.01
        _pa_write(td, a)
        r, d = _pa_profile(td, "--window-seconds", "30")
        eps = (d or {}).get("endpoints") or []
        check("S7 有宣告錯誤率 0.01 的端點 → 錯誤數 6(600 × 0.01),其他仍是空值",
              len(eps) == 6 and eps[0].get("errors") == 6 and all(e["errors"] is None for e in eps[1:]), str([e.get("errors") for e in eps]))


def _pa_rows(route, small=None, large=None, method="GET"):
    out = []
    for size, q in (("small", small), ("large", large)):
        if q is not None:
            out.append({"method": method, "route": route, "size": size, "queries": q})
    return out


def t_perf_assume_budget_over_limit_reminds():
    """[S8] 量到的查詢次數大於假設檔上限 → 一行帶「依假設成立」的提醒、回 0;等於上限不提醒。"""
    print("t_perf_assume_budget_over_limit_reminds")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        _pa_write(td, _pa_sample())                                            # 上限 2
        r, f = _pa_budget(td, _pa_results(_pa_rows("/orders/{id}", 11, 11)))
        rem = [x for x in (f or []) if x.get("level") == "remind"]
        check("S8 上限 2、量到 11 → 一則提醒、帶「依假設成立」、回 0", r.returncode == 0 and len(rem) == 1 and rem[0].get("code") == "over-limit"
              and rem[0].get("message", "").startswith("依假設成立") and rem[0].get("subject") == "GET /orders/{id}", r.stdout + r.stderr)
        r, f = _pa_budget(td, _pa_results(_pa_rows("/orders/{id}", 2, 2)))
        check("S8 等於上限 → 不提醒", r.returncode == 0 and _pa_codes(f, "remind") == [], r.stdout + r.stderr)
        r, f = _pa_budget(td, _pa_results(_pa_rows("/orders/{id}", 1, 3)))
        check("S8 跟上限比的是各資料量裡最大的那個數(小 1、大 3、上限 2 → 超過)", "over-limit" in _pa_codes(f, "remind"), r.stdout)
        res = Path(td) / "results.json"
        r = _pa_run(td, "budget", "--results", str(res))
        check("S8 文字輸出:提醒那一行開頭帶「依假設成立」", r.returncode == 0 and any(x.startswith("依假設成立") for x in r.stdout.splitlines()), r.stdout + r.stderr)
        r = _pa_run(td, "budget", "--results", str(Path(td) / "nope.json"))
        check("S8 結果檔不存在 → 擋下、回 2", r.returncode == 2 and "擋下:" in r.stderr, r.stdout + r.stderr)
        r = _pa_run(td, "budget")
        check("S8 沒給 --results → 擋下、回 2", r.returncode == 2 and "擋下:" in r.stderr, r.stdout + r.stderr)


def t_perf_assume_budget_grows_with_data():
    """[S9] 大資料量的次數大於小資料量 → 提醒「次數隨資料量增加」;相同不印;只有一種資料量 → 說沒辦法判,不當成通過。"""
    print("t_perf_assume_budget_grows_with_data")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        _pa_write(td, _pa_sample(max_queries_per_request=1))
        r, f = _pa_budget(td, _pa_results(_pa_rows("/orders/{id}", 11, 301)))
        g = [x for x in (f or []) if x.get("code") == "grows-with-data"]
        check("S9 小 11、大 301 → 提醒次數隨資料量增加(帶「依假設成立」)", r.returncode == 0 and len(g) == 1 and g[0].get("level") == "remind"
              and g[0].get("message", "").startswith("依假設成立") and "次數隨資料量增加" in g[0]["message"], r.stdout + r.stderr)
        r, f = _pa_budget(td, _pa_results(_pa_rows("/orders/{id}", 1, 1)))
        check("S9 小 1、大 1 → 什麼都不提醒", r.returncode == 0 and _pa_codes(f, "remind") == [], r.stdout)
        r, f = _pa_budget(td, _pa_results(_pa_rows("/orders/{id}", 2, 2)))
        check("S9 小 2、大 2(拆開查)→ 不印這一條,上限 1 那條照提醒", _pa_codes(f, "remind") == ["over-limit"], r.stdout)
        r, f = _pa_budget(td, _pa_results(_pa_rows("/orders/{id}", 11, None)))
        s = [x for x in (f or []) if x.get("code") == "single-size"]
        check("S9 只有小資料 11 道 → 一行「只量了一種資料量」(說明,不帶依假設成立)、沒有隨資料量增加",
              len(s) == 1 and s[0].get("level") == "note" and "只量了一種資料量" in s[0].get("message", "")
              and "依假設成立" not in s[0]["message"] and "grows-with-data" not in _pa_codes(f), r.stdout)
        _pa_write(td, {k: v for k, v in _pa_sample().items() if k != "endpoints"})
        r, f = _pa_budget(td, _pa_results(_pa_rows("/orders/{id}", 11, 301)))
        check("S9 假設檔沒宣告的端點也判次數隨資料量增加", "grows-with-data" in _pa_codes(f, "remind"), r.stdout)


def t_perf_assume_budget_missing_endpoint():
    """[S10] 假設檔有宣告上限、結果檔沒有那個端點 → 列「這個端點沒量到」,不當成通過。"""
    print("t_perf_assume_budget_missing_endpoint")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        _pa_write(td, _pa_six())
        rows = []
        for i in range(5):
            rows += _pa_rows(f"/e{i}/{{id}}", 1, 1)
        r, f = _pa_budget(td, _pa_results(rows))
        m = [x for x in (f or []) if x.get("code") == "not-measured"]
        check("S10 六個端點只量五個 → 列出缺的那一個「沒量到」、回 0", r.returncode == 0 and len(m) == 1 and m[0].get("subject") == "GET /e5/{id}"
              and "沒量到" in m[0].get("message", "") and m[0].get("level") == "note", r.stdout + r.stderr)
        a = _pa_six()
        del a["endpoints"]["GET /e5/{id}"]["max_queries_per_request"]
        _pa_write(td, a)
        r, f = _pa_budget(td, _pa_results(rows))
        check("S10 沒宣告上限的端點不列沒量到", "not-measured" not in _pa_codes(f), r.stdout)


def t_perf_assume_budget_results_format():
    """[S29] 結果檔版本不對或讀不了 → 回 2;同端點同資料量多列取大的並說有重複;假設檔沒宣告的端點列出來。"""
    print("t_perf_assume_budget_results_format")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        _pa_write(td, _pa_sample())
        good = _pa_rows("/orders/{id}", 1, 1)
        for body, why in ((_pa_results(good, version=2), "版本是 2"), ("{", "JSON 壞掉"), (_pa_results(good, kind="profile"), "種類不對"),
                          (_pa_results({"a": 1}), "rows 不是清單"), ("[]", "最外層不是物件"),
                          ('{"version": 1, "kind": "budget-results", "rows": [], "rows": []}', "重複鍵")):
            r, f = _pa_budget(td, body)
            check(f"S29 結果檔{why} → 一行擋下、回 2、標準輸出空", r.returncode == 2 and r.stdout == ""
                  and len([x for x in r.stderr.splitlines() if x.startswith("擋下:")]) == 1 and "Traceback" not in r.stderr, r.stdout + r.stderr)
        rows = [{"method": "GET", "route": "/orders/{id}", "size": "small", "queries": 1},
                {"method": "get", "route": "/orders/{id}", "size": "small", "queries": 11},
                {"method": "GET", "route": "/orders/{id}", "size": "large", "queries": 1, "pages": 9, "db_kind": "real"}]
        r, f = _pa_budget(td, _pa_results(rows))
        check("S29 小資料兩列 1 與 11 → 用 11 判(超過上限 2)、一行說有重複列(方法先轉大寫再比)",
              r.returncode == 0 and "over-limit" in _pa_codes(f, "remind") and _pa_codes(f).count("duplicate-rows") == 1
              and "grows-with-data" not in _pa_codes(f), r.stdout + r.stderr)
        r, f = _pa_budget(td, _pa_results(good + _pa_rows("/audit", 1, 1)))
        u = [x for x in (f or []) if x.get("code") == "undeclared"]
        check("S29 結果檔多一個假設檔沒有的端點 → 一行「假設檔沒宣告」", len(u) == 1 and u[0].get("subject") == "GET /audit"
              and "假設檔沒宣告" in u[0].get("message", ""), r.stdout)
        bad = [{"method": "GET", "route": "/orders/{id}", "size": "huge", "queries": 1}, {"method": "GET", "route": "/orders/{id}", "queries": 1},
               {"method": "GET", "route": "/orders/{id}", "size": "small", "queries": 1.5}, "x",
               {"method": "GET", "route": "/orders/{id}", "size": "small", "queries": -1},
               {"method": "GET", "route": "/orders/{id}", "size": "small", "queries": True}]
        r, f = _pa_budget(td, _pa_results(good + bad))
        sk = [x for x in (f or []) if x.get("code") == "rows-skipped"]
        check("S29 六列缺欄位或值不合法 → 略過並說略過了 6 列,其餘照判", r.returncode == 0 and len(sk) == 1 and "6" in sk[0].get("message", "")
              and "over-limit" not in _pa_codes(f), r.stdout + r.stderr)


def t_perf_assume_unused_flag_rejected():
    """[S49] 給了這個子指令用不到的旗標 → 印「擋下:」、回 2,不默默略過。"""
    print("t_perf_assume_unused_flag_rejected")
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        _pa_write(td, _pa_sample())
        res = Path(td) / "r.json"
        res.write_text(json.dumps(_pa_results([])), encoding="utf-8")
        for c in (("check", "--window-seconds", "60"), ("check", "--source", "assumptions"), ("check", "--results", str(res)),
                  ("budget", "--results", str(res), "--window-seconds", "60"), ("budget", "--results", str(res), "--source", "assumptions"),
                  ("profile", "--source", "assumptions", "--results", str(res)), ("profile", "--source", "assumptions", "--json")):
            r = _pa_run(td, *c)
            check(f"S49 {' '.join(c[:1] + c[-2:-1])} 用不到的旗標 → 一行擋下、回 2、標準輸出空",
                  r.returncode == 2 and r.stdout == "" and len([x for x in r.stderr.splitlines() if x.startswith("擋下:")]) == 1,
                  f"{c} rc={r.returncode} out={r.stdout!r} err={r.stderr!r}")
        r = _pa_run(td, "profile", "--source", "pg-stat-statements")
        check("S49 這一版還沒有的來源 → 擋下、回 2", r.returncode == 2 and "擋下:" in r.stderr and r.stdout == "", r.stdout + r.stderr)


def t_perf_assume_messages_cleaned():
    """[S37] 外來的名字印出來前要清:控制字元不出現、超過 120 個字截短;含 @ 的路由在 budget 的輸出裡不出現原文。"""
    print("t_perf_assume_messages_cleaned")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        a = _pa_sample()
        name = "public.\x1b[31m" + "a" * 300
        t = a["tables"].pop("public.orders")
        t["rows"]["low"] = 9000000
        t["nope\x1b[0m" + "k" * 300] = 1
        a["tables"][name] = t
        _pa_write(td, a)
        for extra in ((), ("--json",)):
            r = _pa_run(td, "check", *extra)
            out = r.stdout + r.stderr
            check(f"S37 check{' --json' if extra else ''}:訊息找不到控制碼", r.returncode == 2 and "\x1b" not in out and "\\u001b" not in out, out[:300])
            check(f"S37 check{' --json' if extra else ''}:名字截到 120 個字加一個省略符號", "a" * 100 in out and "a" * 121 not in out
                  and "k" * 100 in out and "k" * 121 not in out and "…" in out, out[:300])
        _pa_write(td, _pa_sample())
        rows = _pa_rows("/c/user301@example.test", 99, 99) + _pa_rows("/c/user302%40example.test", 99, 99) + _pa_rows("/c/{id}?e=x@example.test", 9, 9)
        for extra in ((), ("--json",)):
            import json
            p = Path(td) / "r.json"
            p.write_text(json.dumps(_pa_results(rows)), encoding="utf-8")
            r = _pa_run(td, "budget", "--results", str(p), *extra)
            out = r.stdout + r.stderr
            check(f"S37 budget{' --json' if extra else ''}:含 @ ? % 的路由不出現原文,那幾列算略過", r.returncode == 0 and "example.test" not in out
                  and "user30" not in out and "6" in out, out[:300])
        rows = _pa_rows("/x\x1b[31m" + "b" * 300, 1, 1)
        r, f = _pa_budget(td, _pa_results(rows))
        out = r.stdout + r.stderr
        check("S37 budget:結果檔的路由含控制碼與 300 個字 → 那幾列略過,原文不出現", r.returncode == 0 and "\x1b" not in out and "\\u001b" not in out
              and "b" * 100 not in out and "略過了 2 列" in out, out[:300])


def t_perf_assume_file_reading_rules():
    """[S45] 讀檔的規矩:檔頭的位元組順序記號照常讀;巢狀太深、非有限值、位數太多、超過大小上限 → 擋下回 2 不丟例外;要整數的欄位寫成 5.0 或 2e6 是格式錯。"""
    print("t_perf_assume_file_reading_rules")
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        good = json.dumps(_pa_sample())
        p = Path(td) / ".lumos"
        p.mkdir()
        f = p / "perf-assumptions.json"
        f.write_bytes(b"\xef\xbb\xbf" + good.encode("utf-8"))
        r = _pa_run(td, "check")
        check("S45 檔頭有位元組順序記號 → 照常讀、沒有格式錯", r.returncode == 0 and "格式錯" not in r.stdout and "擋下" not in r.stderr, r.stdout + r.stderr)
        res = Path(td) / "r.json"
        res.write_bytes(b"\xef\xbb\xbf" + json.dumps(_pa_results(_pa_rows("/orders/{id}", 1, 1))).encode("utf-8"))
        r = _pa_run(td, "budget", "--results", str(res))
        check("S45 結果檔檔頭有記號 → 照常讀", r.returncode == 0 and "擋下" not in r.stderr, r.stdout + r.stderr)
        cases = (("二十萬層的 [", "[" * 200000), ("5 MiB", good[:-1] + ', "pad": "' + "x" * (5 * 1024 * 1024) + '"}'),
                 ("列數寫成 NaN", good.replace("2000000", "NaN")), ("列數寫成 Infinity", good.replace("2000000", "Infinity")),
                 ("5000 位的整數", good.replace("2000000", "9" * 5000)), ("不是 UTF-8", None))
        for why, body in cases:
            if body is None:
                f.write_bytes(b'{"version": 1, "engine": "\xff\xfe"}')
            else:
                f.write_text(body, encoding="utf-8")
            for c in (("check",), ("profile", "--source", "assumptions"), ("budget", "--results", str(res))):
                r = _pa_run(td, *c)
                check(f"S45 假設檔{why} → {c[0]} 一行擋下、回 2、沒有錯誤堆疊", r.returncode == 2 and "Traceback" not in r.stderr and r.stdout == ""
                      and len([x for x in r.stderr.splitlines() if x.startswith("擋下:")]) == 1, f"rc={r.returncode} err={r.stderr[:300]!r}")
        check("★前置★ 5 MiB 那個案例如果沒有上限本來是合法的 JSON", json.loads(cases[1][1])["version"] == 1, "")
        for lit in ("2e6", "2000000.0"):
            f.write_text(good.replace('"expected": 2000000', '"expected": ' + lit), encoding="utf-8")
            r = _pa_run(td, "check", "--json")
            check(f"S45 列數預期寫成 {lit} → 格式錯、回 2(不是擋下)", r.returncode == 2 and '"error"' in r.stdout and "擋下" not in r.stderr, r.stdout + r.stderr)
        f.write_text(good, encoding="utf-8")
        for why, body in (("巢狀太深", "[" * 200000), ("超過 4 MiB", '{"version": 1, "kind": "budget-results", "rows": [], "pad": "' + "x" * (5 * 1024 * 1024) + '"}')):
            res.write_text(body, encoding="utf-8")
            r = _pa_run(td, "budget", "--results", str(res))
            check(f"S45 結果檔{why} → 擋下、回 2、沒有錯誤堆疊", r.returncode == 2 and "擋下:" in r.stderr and "Traceback" not in r.stderr, r.stderr[:300])
        res.write_text(json.dumps(_pa_results(_pa_rows("/orders/{id}", 1, 1))).replace('"queries": 1}', '"queries": 1e999999}', 1), encoding="utf-8")
        r = _pa_run(td, "budget", "--results", str(res), "--json")
        check("S45 結果檔某列次數寫成 1e999999 → 那一列略過並計數,不崩潰", r.returncode == 0 and "rows-skipped" in r.stdout and "Traceback" not in r.stderr, r.stdout + r.stderr)


def t_perf_assume_stdout_is_json_only():
    """[S46] 標準輸出的規矩:profile 的標準輸出是一份合法 JSON 或空的,提醒與說明走錯誤輸出;check、budget 加 --json 時
    標準輸出只有一份 JSON、提醒放在 findings、錯誤輸出是空的。"""
    print("t_perf_assume_stdout_is_json_only")
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        r = _pa_run(td, "profile", "--source", "assumptions")
        check("S46 profile、沒有假設檔 → 標準輸出空、錯誤輸出一行說明、回 0", r.returncode == 0 and r.stdout == ""
              and r.stderr.strip().splitlines() == ["這個專案沒有效能假設檔"], f"{r.stdout!r} {r.stderr!r}")
        r = _pa_run(td, "check", "--json")
        d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        fs = d.get("findings") or []
        check("S46 check --json、沒有假設檔 → 一份 JSON:只有一筆說明、代號 no-assumptions;錯誤輸出空;回 0",
              r.returncode == 0 and r.stderr == "" and len(fs) == 1 and fs[0].get("level") == "note" and fs[0].get("code") == "no-assumptions"
              and d.get("version") == 1 and d.get("kind") == "check" and "basis" in d and d["basis"] is None, f"{r.stdout!r} {r.stderr!r}")
        res = Path(td) / "r.json"
        res.write_text(json.dumps(_pa_results(_pa_rows("/orders/{id}", 11, 11))), encoding="utf-8")
        r = _pa_run(td, "budget", "--results", str(res), "--json")
        d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        check("S46 budget --json、沒有假設檔 → 一筆說明的 JSON、回 0", r.returncode == 0 and r.stderr == ""
              and _pa_codes(d.get("findings")) == ["no-assumptions"] and d.get("kind") == "budget", f"{r.stdout!r} {r.stderr!r}")
        _pa_write(td, _pa_sample(source="assumed", confirmed=_pa_day(-91)))
        r = _pa_run(td, "budget", "--results", str(res), "--json")
        d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        fs = d.get("findings") or []
        check("S46 budget --json、超過上限 → 最外層 basis 是 assumed、findings 有一筆 remind;每筆四個欄位齊",
              r.returncode == 0 and d.get("basis") == "assumed" and d.get("version") == 1 and d.get("kind") == "budget"
              and [x.get("level") for x in fs] == ["remind"] and all(set(x) == {"level", "code", "subject", "message"} for x in fs), r.stdout)
        check("S46 budget --json:錯誤輸出是空的(提醒只在 JSON 裡)", r.stderr == "", r.stderr)
        r = _pa_run(td, "check", "--json")
        d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        check("S46 check --json、有一則過期提醒 → 提醒在 findings、錯誤輸出空、標準輸出只有一份 JSON",
              r.returncode == 0 and r.stderr == "" and _pa_codes(d.get("findings")) == ["stale"] and r.stdout.strip().count("\n") == 0, r.stdout + r.stderr)
        r = _pa_run(td, "profile", "--source", "assumptions", "--window-seconds", "30")
        d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        check("S46 profile → 標準輸出是一份合法 JSON、回 0", r.returncode == 0 and d.get("kind") == "profile" and len(d.get("endpoints", [])) == 1, r.stdout[:200] + r.stderr)
        r = _pa_run(td, "check")
        check("S46 check 沒加 --json → 提醒的文字走標準輸出", r.returncode == 0 and "提醒" in r.stdout and r.stderr == "", f"{r.stdout!r} {r.stderr!r}")


def t_perf_assume_runs_without_vault():
    """[S20 的前提] 這支指令在找圖譜之前就分派:沒有圖譜的資料夾也跑得起來,而且說明裡有「什麼時候用」。"""
    print("t_perf_assume_runs_without_vault")
    import subprocess as sp, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        _pa_write(td, _pa_sample())
        r = sp.run([sys.executable, GRAPHCTL, "perf-assume", "check", "--repo", td], capture_output=True, text=True, cwd=td)
        check("沒有圖譜的資料夾 → check 照跑、回 0", r.returncode == 0 and "找不到" not in r.stderr, r.stdout + r.stderr)
    for c in ((), ("check",), ("profile",), ("budget",)):
        r = sp.run([sys.executable, GRAPHCTL, "perf-assume", *c, "--help"], capture_output=True, text=True)
        check(f"perf-assume {' '.join(c)} --help 有「什麼時候用」", r.returncode == 0 and "什麼時候用:" in r.stdout, r.stdout[:200])


def _pa_v(obj):
    """程序內驗一份假設檔(照讀檔那條路:小數讀成十進位精確數) → [(級別, 代號, 主詞, 訊息)]。"""
    import datetime as _dt
    import json
    from decimal import Decimal
    mod = _load_lumos_inproc()
    text = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)
    F = mod._pa_validate(mod._secinv_json_loads(text, parse_float=Decimal), _dt.date.today())
    return [(x["level"], x["code"], x["subject"], x["message"]) for x in F]


def t_perf_assume_check_shape_and_boundary_edges():
    """[S28][S1] 假設檔的型別與邊界:該是物件的地方給了別的型別、缺鍵、邊界值剛好在線上與線外、不認得的鍵在每一層,
    各自恰好一則對應的格式錯或提醒(不多不少、不丟例外)。逐道改壞驗證補的:每個案例對應程式裡一個判斷。"""
    print("t_perf_assume_check_shape_and_boundary_edges")
    T = lambda a: a["tables"]["public.orders"]
    C = lambda a: T(a)["columns"]["status"]
    E = lambda a: a["endpoints"]["GET /orders/{id}"]
    ERR_V, ERR_N, UNK = [("error", "value-invalid")], [("error", "number-invalid")], [("remind", "unknown-key")]

    def put(d, k, v):
        d[k] = v

    cases = [
        ("最小例", lambda a: None, []),
        ("rows 少了 low", lambda a: T(a)["rows"].pop("low"), [("error", "rows-bounds")]),
        ("rows 不是物件", lambda a: put(T(a), "rows", 5), [("error", "rows-bounds")]),
        ("rows 裡有不認得的鍵", lambda a: put(T(a)["rows"], "mid", 1), UNK),
        ("rows 上界剛好 10 的 15 次方", lambda a: put(T(a)["rows"], "high", 10 ** 15), []),
        ("rows 上界超過 10 的 15 次方", lambda a: put(T(a)["rows"], "high", 10 ** 15 + 1), [("error", "rows-bounds")]),
        ("engine_major 是小數", lambda a: put(a, "engine_major", 18.5), ERR_N),
        ("calibrate_ratio 是字串", lambda a: put(a, "calibrate_ratio", "x"), ERR_N),
        ("calibrate_ratio 是布林", lambda a: put(a, "calibrate_ratio", True), ERR_N),
        ("表與端點都空", lambda a: (put(a, "tables", {}), put(a, "endpoints", {})), [("remind", "empty")]),
        ("都空但另有格式錯 → 不再說它是空的", lambda a: (put(a, "tables", {}), put(a, "endpoints", {}), put(a, "engine", "")),
         [("error", "engine-unsupported")]),
        ("只有表是空的", lambda a: put(a, "tables", {}), []),
        ("只有端點是空的", lambda a: put(a, "endpoints", {}), []),
        ("growth_per_month 是負數", lambda a: put(T(a), "growth_per_month", -1), ERR_N),
        ("growth_per_month 是負的小數", lambda a: put(T(a), "growth_per_month", -0.5), ERR_N),
        ("avg_row_bytes 是負數", lambda a: put(T(a), "avg_row_bytes", -1), ERR_N),
        ("兩個選填數字是合法小數", lambda a: (put(T(a), "growth_per_month", 1.5), put(T(a), "avg_row_bytes", 120.5)), []),
        ("tables 不是物件", lambda a: put(a, "tables", []), ERR_V),
        ("endpoints 不是物件", lambda a: put(a, "endpoints", []), ERR_V),
        ("一張表的宣告不是物件", lambda a: put(a["tables"], "public.orders", 5), ERR_V),
        ("columns 不是物件", lambda a: put(T(a), "columns", 5), ERR_V),
        ("一欄的宣告不是物件", lambda a: put(T(a)["columns"], "status", 5), ERR_V),
        ("一個端點的宣告不是物件", lambda a: put(a["endpoints"], "GET /orders/{id}", 5), ERR_V),
        ("distinct 是 0", lambda a: put(C(a), "distinct", 0), ERR_N),
        ("distinct 是 1", lambda a: put(C(a), "distinct", 1), []),
        ("distinct 剛好 10 的 15 次方", lambda a: put(C(a), "distinct", 10 ** 15), []),
        ("distinct 超過 10 的 15 次方", lambda a: put(C(a), "distinct", 10 ** 15 + 1), ERR_N),
        ("distinct 是 0.0", lambda a: put(C(a), "distinct", 0.0), ERR_N),
        ("distinct 是 1.0", lambda a: put(C(a), "distinct", 1.0), ERR_N),
        ("distinct 是 0.5", lambda a: put(C(a), "distinct", 0.5), []),
        ("skew 是 uniform", lambda a: put(C(a), "skew", {"kind": "uniform"}), []),
        ("skew 是 uniform 卻多帶 top", lambda a: put(C(a), "skew", {"kind": "uniform", "top": [0.5]}), ERR_V),
        ("skew 是 top 卻多帶別的鍵", lambda a: put(C(a), "skew", {"kind": "top", "top": [0.5], "x": 1}), ERR_V),
        ("skew 的 top 有不是數字的值", lambda a: put(C(a), "skew", {"kind": "top", "top": ["x"]}), ERR_V),
        ("skew 的 top 加起來剛好 1", lambda a: put(C(a), "skew", {"kind": "top", "top": [0.7, 0.3]}), []),
        ("correlated_with 裡有不是字串的值", lambda a: put(C(a), "correlated_with", [5]), ERR_V),
        ("latency_budget_ms 不是物件", lambda a: put(E(a), "latency_budget_ms", 5), ERR_N),
        ("latency_budget_ms 的 p50 是負數", lambda a: put(E(a)["latency_budget_ms"], "p50", -1), ERR_N),
        ("latency_budget_ms 有不認得的鍵(值不是數字也只提醒)", lambda a: put(E(a)["latency_budget_ms"], "zz", "text"), UNK),
        ("max_pages_per_request 是小數", lambda a: put(E(a), "max_pages_per_request", 1.5), ERR_N),
        ("max_queries_per_request 是小數", lambda a: put(E(a), "max_queries_per_request", 1.5), ERR_N),
        ("欄位裡有不認得的鍵", lambda a: put(C(a), "zz", 1), UNK),
        ("最外層有不認得的鍵", lambda a: put(a, "zz", 1), UNK),
        ("確認日期後面多了字", lambda a: put(T(a), "confirmed", _pa_day() + "x"), [("error", "confirmed-invalid")]),
        ("確認日期用斜線", lambda a: put(T(a), "confirmed", _pa_day().replace("-", "/")), [("error", "confirmed-invalid")]),
        ("確認日期後面多一個換行", lambda a: put(T(a), "confirmed", _pa_day() + "\n"), [("error", "confirmed-invalid")]),
        ("peak_rps 缺了", lambda a: E(a).pop("peak_rps"), ERR_N),
        ("peak_rps 是負數", lambda a: put(E(a), "peak_rps", -1), ERR_N),
    ]
    for name, mut, want in cases:
        a = _pa_sample()
        mut(a)
        try:
            got = [(x[0], x[1]) for x in _pa_v(a)]
        except Exception as e:           # 丟例外就是程式沒先判型別
            got = f"丟例外 {type(e).__name__}: {e}"
        check(f"S28 {name} → {want or '沒有任何訊息'}", got == want, str(got))
    import json
    for lit, want in (("1e15", []), ("1e16", [("error", "number-invalid")]), ("1e999999", [("error", "number-invalid")])):
        text = json.dumps(_pa_sample()).replace('"source": "assumed"', f'"growth_per_month": {lit}, "source": "assumed"', 1)
        check(f"S28 growth_per_month 寫成 {lit} → {want or '合法'}", [(x[0], x[1]) for x in _pa_v(text)] == want, "")
    a = _pa_sample()
    a["zz"], a["aa"] = 1, 2
    F = _pa_v(a)
    check("S28 不認得的鍵照字母順序列在同一則提醒", len(F) == 1 and F[0][3].endswith("aa、zz"), str(F))
    a = _pa_sample()
    C(a)["zz"] = 1
    F = _pa_v(a)
    check("S28 欄位層的提醒主詞帶表名與欄位名", len(F) == 1 and F[0][2] == "public.orders 的欄位 status", str(F))
    a = _pa_sample()
    C(a)["correlated_with"] = ["ghost"]
    F = _pa_v(a)
    check("S4 相關的另一欄不存在 → 訊息說這一欄不存在", len(F) == 1 and F[0][1] == "correlation-unpaired" and "ghost 這一欄不存在" in F[0][3], str(F))
    a = _pa_sample()
    T(a)["columns"]["kind"] = {"source": "estimated", "confirmed": _pa_day()}
    C(a)["correlated_with"] = ["kind"]
    F = _pa_v(a)
    check("S4 另一欄存在但沒回指 → 訊息說沒有回指", len(F) == 1 and F[0][1] == "correlation-unpaired" and "kind 沒有回指" in F[0][3], str(F))
    a = _pa_sample()
    a["endpoints"] = {"get /orders/SECRETTOKEN": E(_pa_sample())}
    F = _pa_v(a)
    check("S3 端點鍵寫法不合(方法小寫)→ 主詞只寫第幾個端點,任何欄位都不印鍵的原文",
          [(x[0], x[1], x[2]) for x in F] == [("error", "endpoint-key-invalid", "第 1 個端點")] and "SECRETTOKEN" not in str(F), str(F))
    a = _pa_sample()
    a["tables"] = {"t" * 200: T(_pa_sample())}
    F = _pa_v(a)
    a["tables"]["t" * 200]["rows"]["low"] = 9 * 10 ** 9
    F = _pa_v(a)
    check("S37 太長的名字印前 120 個字加一個省略符號", len(F) == 1 and F[0][2] == "t" * 120 + "…", str(F)[:200])


def t_perf_assume_io_edges():
    """[S45][S6][S29][S46] 指令層的邊界:大小上限剛好在線上與線外、不是 UTF-8 的說法、指向不存在目標的連結、時間窗位數、
    輪廓每一欄的值、結果檔的版本與列的寫法、重複列取最大、說明行不加「提醒:」、--json 外殼的 basis、算術例外歸擋下。
    逐道改壞驗證補的。"""
    print("t_perf_assume_io_edges")
    import json, os, tempfile
    CAP = 4 * 1024 * 1024
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        good = json.dumps(_pa_sample())
        d = Path(td) / ".lumos"
        d.mkdir()
        f = d / "perf-assumptions.json"
        f.write_text(good + " " * (CAP - len(good.encode("utf-8"))), encoding="utf-8")
        r = _pa_run(td, "check")
        check("S45 假設檔剛好 4 MiB → 照常讀", f.stat().st_size == CAP and r.returncode == 0 and r.stderr == "", r.stderr[:200])
        f.write_text(good + " " * (CAP - len(good.encode("utf-8")) + 1), encoding="utf-8")
        r = _pa_run(td, "check")
        check("S45 假設檔 4 MiB 多一個位元組 → 擋下,說超過大小上限", r.returncode == 2 and "超過大小上限(4 MiB)" in r.stderr, r.stderr[:200])
        f.write_bytes(b'{"version": 1, "engine": "\xff\xfe"}')
        r = _pa_run(td, "check")
        check("S45 不是 UTF-8 → 擋下訊息講明不是 UTF-8", r.returncode == 2 and "不是 UTF-8" in r.stderr, r.stderr[:200])
        f.unlink()
        os.symlink(str(Path(td) / "nowhere.json"), str(f))
        r = _pa_run(td, "check")
        check("S45 假設檔是指向不存在目標的連結 → 擋下(不當成沒有假設檔)", r.returncode == 2 and r.stderr.startswith("擋下:") and r.stdout == "", r.stdout + r.stderr)
        f.unlink()
        r = _pa_run(td, "budget", "--results", str(Path(td) / "x.json"), "--json")
        check("S20 沒有假設檔時 budget --json 的外殼照樣標 basis 是 assumed", r.returncode == 0 and json.loads(r.stdout).get("basis") == "assumed", r.stdout)
        r = _pa_run(td, "check", "--json")
        check("S20 沒有假設檔時 check --json 的外殼 basis 是空值", r.returncode == 0 and json.loads(r.stdout).get("basis", 0) is None, r.stdout)
        a = _pa_sample()
        ep = a["endpoints"]["GET /orders/{id}"]
        ep["rps"] = {"low": 0, "expected": 0.5, "high": 60}
        _pa_write(td, a)
        r, prof = _pa_profile(td, "--window-seconds", "2")
        row = ((prof or {}).get("endpoints") or [{}])[0]
        check("S6 輪廓的方法與路由沒有對調", row.get("method") == "GET" and row.get("route") == "/orders/{id}", str(row)[:200])
        check("S6 請求數算出來是整數值就寫成整數(0.5 × 2 = 1,不是 1.0)", row.get("requests") == 1 and '"requests": 1,' in r.stdout, r.stdout[:300])
        r, prof = _pa_profile(td, "--window-seconds", "1")
        row = ((prof or {}).get("endpoints") or [{}])[0]
        check("S6 請求數不是整數值就照小數寫(0.5 × 1 = 0.5)", row.get("requests") == 0.5, str(row)[:200])
        check("S6 延遲預算各放各的格子、第 99 百分位是空值", row.get("latency_ms") == {"p50": 30, "p95": 120, "p99": None}, str(row.get("latency_ms")))
        check("S7 量不到的欄位都是空值,不是 0 或假", "x" not in (row.get("peak_granularity_seconds", "x"), row.get("sampling_restored", "x"))
              and row.get("peak_granularity_seconds") is None and row.get("sampling_restored") is None
              and row.get("queries_per_request") == {"avg": None, "max": None}, str(row)[:300])
        whats = {g.get("what") for g in (prof or {}).get("gaps", [])}
        check("S7 缺口列出時間窗、第 99 百分位、每請求查詢數", {"window", "latency_p99", "queries_per_request"} <= whats, str(whats))
        r = _pa_run(td, "profile", "--source", "assumptions", "--window-seconds", "1234567890")
        check("S6 時間窗超過九位數 → 擋下回 2", r.returncode == 2 and r.stderr.startswith("擋下:") and r.stdout == "", r.stdout[:100] + r.stderr)
        _pa_write(td, _pa_sample())
        for ver in ("true", "1.0"):
            r, _ = _pa_budget(td, '{"version": %s, "kind": "budget-results", "rows": []}' % ver)
            check(f"S29 結果檔的 version 寫成 {ver} → 擋下回 2", r.returncode == 2 and "結果檔讀不了" in r.stderr, r.stdout + r.stderr)
        rows = [{"method": "G T", "route": "/orders/{id}", "size": "small", "queries": 1},
                {"method": "GET", "route": "/orders /{id}", "size": "small", "queries": 1}] + _pa_rows("/orders/{id}", 1, 1)
        r, F = _pa_budget(td, _pa_results(rows))
        sk = [x for x in (F or []) if x.get("code") == "rows-skipped"]
        check("S29 方法或路由含空白的列略過並計數(略過 2 列),不當成別的端點", r.returncode == 0 and len(sk) == 1 and "2 列" in sk[0].get("message", "")
              and "undeclared" not in _pa_codes(F), str(F))
        rows = [{"method": "GET", "route": "/orders/{id}", "size": "small", "queries": 5},
                {"method": "GET", "route": "/orders/{id}", "size": "small", "queries": 1}] + _pa_rows("/orders/{id}", None, 1)
        r, F = _pa_budget(td, _pa_results(rows))
        over = [x for x in (F or []) if x.get("code") == "over-limit"]
        check("S29 同一種資料量重複列取最大的那一列(5 與 1 取 5,超過上限 2)", len(over) == 1 and "量到 5 道" in over[0].get("message", "")
              and "duplicate-rows" in _pa_codes(F) and "grows-with-data" not in _pa_codes(F), str(F))
        p = Path(td) / "one.json"
        p.write_text(json.dumps(_pa_results(_pa_rows("/orders/{id}", 1, None))), encoding="utf-8")
        r = _pa_run(td, "budget", "--results", str(p))
        check("S46 說明行(只量了一種資料量)照原樣印,不加「提醒:」也不加「格式錯:」", r.returncode == 0 and r.stdout.startswith("GET /orders/{id}:只量了一種資料量")
              and "提醒:" not in r.stdout and "格式錯:" not in r.stdout, r.stdout)
    import argparse, decimal
    mod = _load_lumos_inproc()
    keep = mod._pa_check_cmd

    def boom(*_a):
        raise decimal.Overflow()

    mod._pa_check_cmd = boom
    try:
        import contextlib, io
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = mod._perf_assume_dispatch(argparse.Namespace(pacmd="check", pa_repo=".", pa_json=False, pa_source=None, pa_window=None, pa_results=None))
    except Exception as e:
        rc, err = f"丟例外 {type(e).__name__}", None
    finally:
        mod._pa_check_cmd = keep
    check("S45 算的時候丟算術例外(十進位精確數溢位)→ 歸成擋下回 2、不往外丟", rc == 2 and err is not None and err.getvalue().startswith("擋下:"), str(rc))


def t_perf_assume_dirty_endpoint_keys():
    """[S3][S46] 端點鍵帶控制碼、方向控制字元、零寬字元、孤立代理字元,或長到印的時候會被截斷 → 一律是端點鍵格式錯
    (原文不印),所以輪廓與 --json 的輸出裡不會有這些字;結果檔裡這種路由的列略過。另外寫 JSON 的那個共用出口(三支子指令都走它)把這類字元
    跳脫成 \\uXXXX(程序內直接餵髒資料驗,不靠上游擋)。"""
    print("t_perf_assume_dirty_endpoint_keys")
    import contextlib, io, json, tempfile
    dirty = {"孤立代理字元": "GET /1\ud800b", "方向覆寫": "GET /a/‮{id}", "ESC 控制碼": "GET /a\x1b[31m", "零寬空白": "GET /1​b",
             "超過 120 字": "GET /" + "a" * 120}
    for name, key in dirty.items():
        a = _pa_sample()
        a["endpoints"] = {key: a["endpoints"]["GET /orders/{id}"]}
        F = _pa_v(a)
        check(f"S3 端點鍵帶{name} → 恰一則端點鍵格式錯、主詞只寫第幾個端點", [(x[0], x[1], x[2]) for x in F] == [("error", "endpoint-key-invalid", "第 1 個端點")], str(F)[:300])
    a = _pa_sample()
    a["endpoints"] = {"GET /" + "a" * 115: a["endpoints"]["GET /orders/{id}"]}
    check("S3 端點鍵剛好 120 字 → 不算格式錯", _pa_v(a) == [], str(_pa_v(a))[:300])
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        a = _pa_sample()
        a["endpoints"] = {"GET /1\ud800b": a["endpoints"]["GET /orders/{id}"]}
        _pa_write(td, json.dumps(a))          # ensure_ascii:孤立代理字元在檔裡是 \ud800 跳脫序列
        r = _pa_run(td, "profile", "--source", "assumptions")
        check("S46 假設檔端點鍵帶孤立代理字元時跑輪廓 → 擋下回 2、不印錯誤堆疊", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("擋下:")
              and "Traceback" not in r.stderr, r.stderr[:300])
        _pa_write(td, _pa_sample())
        rows = _pa_rows("/orders/{id}", 1, 1) + _pa_rows("/x​y", 1, 1) + _pa_rows("/" + "b" * 130, 1, 1)
        r, f = _pa_budget(td, _pa_results(rows))
        check("S29 結果檔路由帶零寬字元或長到會被截斷的列 → 略過並計數", r.returncode == 0 and "略過了 4 列" in "".join(x["message"] for x in f or []), r.stdout[:400])
    mod = _load_lumos_inproc()
    bad = "x​‮\ud800y"

    def out_of(fn):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            fn()
        s = buf.getvalue()
        s.encode("utf-8")                    # 有孤立代理字元會在這裡丟例外
        return s

    s = out_of(lambda: mod._pa_emit("check", [{"level": "remind", "code": "c", "subject": bad, "message": bad}], True))
    check("S46 check 與 budget 的 --json 出口:特殊字元跳脫成 \\uXXXX、讀回來值不變、仍是一行",
          "\\u200b" in s and "\\u202e" in s and "\\ud800" in s and s.count("\n") == 1 and json.loads(s)["findings"][0]["subject"] == bad, s)
    keep = mod._pa_need
    mod._pa_need = lambda *a, **k: ({"endpoints": {"GET /" + bad: {"rps": {"low": 1, "expected": 1, "high": 1}, "peak_rps": 1}}}, None)
    try:
        s = out_of(lambda: mod._pa_profile_cmd(".", "assumptions", None))
    finally:
        mod._pa_need = keep
    check("S46 輪廓的 JSON 出口:特殊字元跳脫成 \\uXXXX、讀回來值不變、仍是一行",
          "\\u200b" in s and "\\u202e" in s and "\\ud800" in s and s.count("\n") == 1 and json.loads(s)["endpoints"][0]["route"] == "/" + bad, s[:300])


def t_perf_assume_not_regular_file_blocked():
    """[S45] 假設檔或結果檔不是一般檔案(具名管道、目錄)→ 擋下回 2,不卡住等資料。"""
    print("t_perf_assume_not_regular_file_blocked")
    import os, subprocess as sp, tempfile
    if not hasattr(os, "mkfifo"):
        check("S45 這個平台沒有具名管道,略過", True)
        return
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        (Path(td) / ".lumos").mkdir()
        fifo = Path(td) / ".lumos" / "perf-assumptions.json"
        os.mkfifo(str(fifo))
        for args in (("check",), ("profile", "--source", "assumptions"), ("budget", "--results", str(Path(td) / "r.json"))):
            try:
                r = sp.run([sys.executable, GRAPHCTL, "perf-assume", *args, "--repo", td], capture_output=True, text=True, timeout=10)
                got = (r.returncode, r.stdout, r.stderr[:200])
            except sp.TimeoutExpired:
                got = ("卡住", "", "")
            check(f"S45 假設檔是具名管道時跑 {args[0]} → 擋下回 2、不卡住", got[0] == 2 and got[1] == "" and got[2].startswith("擋下:") and "不是一般檔案" in got[2], str(got))
        fifo.unlink()
        _pa_write(td, _pa_sample())
        rf = Path(td) / "results.fifo"
        os.mkfifo(str(rf))
        for target, name in ((rf, "具名管道"), (Path(td), "目錄")):
            try:
                r = sp.run([sys.executable, GRAPHCTL, "perf-assume", "budget", "--results", str(target), "--repo", td], capture_output=True, text=True, timeout=10)
                got = (r.returncode, r.stdout, r.stderr[:200])
            except sp.TimeoutExpired:
                got = ("卡住", "", "")
            check(f"S45 結果檔是{name} → 擋下回 2、不卡住", got[0] == 2 and got[1] == "" and "結果檔讀不了" in got[2] and "不是一般檔案" in got[2], str(got))
        real = Path(td) / "real.json"
        real.write_text('{"version": 1, "kind": "budget-results", "rows": []}', encoding="utf-8")
        link = Path(td) / "link.json"
        os.symlink(str(real), str(link))
        r = _pa_run(td, "budget", "--results", str(link))
        check("S45 結果檔是指向一般檔案的連結 → 照常讀", r.returncode == 0 and r.stderr == "", r.stderr[:200])


def t_perf_assume_correlation_scale_and_cap():
    """[S4][S45] 相關宣告的最壞形狀:同一個名字重複很多次只報一則、清單兩邊都很長不會是平方級、欄位名很長不會每一項重掃一次;
    跟自己相關算沒成對。發現超過上限時只列前面的,最後一則講還有幾則沒列,有格式錯沒列出時結束碼照樣是 2。"""
    print("t_perf_assume_correlation_scale_and_cap")
    import datetime as _dt, json, tempfile, time
    mod = _load_lumos_inproc()
    col = lambda corr: {"correlated_with": corr, "source": "measured", "confirmed": _pa_day()}

    def run(cols):
        a = _pa_sample()
        a["tables"]["public.orders"]["columns"] = cols
        t0 = time.monotonic()
        F = mod._pa_validate(a, _dt.date.today())
        return F, time.monotonic() - t0

    F, _ = run({"a": col(["x"] * 1000)})
    check("S4 同一個不存在的欄位名重複一千次 → 只報一則", [x["code"] for x in F] == ["correlation-unpaired"], str(len(F)))
    F, _ = run({"a": col(["a"])})
    check("S4 欄位宣告跟自己相關 → 一則沒成對的格式錯,講明不能跟自己", [x["code"] for x in F] == ["correlation-unpaired"] and "自己" in F[0]["message"], str(F)[:300])
    F, _ = run({"a": col(["b", "b"]), "b": col(["a"])})
    check("S4 成對宣告裡名字重複寫 → 不報", F == [], str(F)[:300])
    n = 40000
    F, dt = run({"a": col(["b"] * n), "b": col([f"x{i}" for i in range(n)] + ["a"])})
    check("S45 相關清單兩邊各四萬項(a 重複指 b、b 的清單把 a 放最後)→ 3 秒內驗完", dt < 3, f"{dt:.2f}s")
    long = "c" * 300000
    F, dt = run({long: col([f"m{i}" for i in range(100)])})
    check("S45 欄位名三十萬字、一百個沒回指的相關欄位 → 2 秒內驗完、一百則", dt < 2 and len(F) == 100, f"{dt:.2f}s {len(F)}")
    cap = mod._PA_FINDINGS_MAX
    F, _ = run({"a": col([f"m{i}" for i in range(cap + 500)])})
    check("S45 格式錯超過上限 → 只列到上限,最後一則講還有 500 則沒列、級別是格式錯",
          len(F) == cap + 1 and F[-1]["code"] == "truncated" and F[-1]["level"] == "error" and "500" in F[-1]["message"], f"{len(F)} {F[-1]}")
    old = _pa_day(-200)
    a = _pa_sample()
    a["tables"]["public.orders"]["columns"] = {}      # 範例欄位裡的小數是程序內的浮點數,不走讀檔那條路會被當寫錯
    ep = dict(a["endpoints"]["GET /orders/{id}"], confirmed=old)
    a["endpoints"] = {f"GET /e{i}": ep for i in range(cap + 7)}
    F = mod._pa_validate(a, _dt.date.today())
    check("S45 只有提醒超過上限 → 最後一則級別是提醒", len(F) == cap + 1 and F[-1]["code"] == "truncated" and F[-1]["level"] == "remind" and "7" in F[-1]["message"], f"{len(F)} {F[-1]}")
    a["endpoints"]["GET /zz"] = dict(ep, rw="both")
    F = mod._pa_validate(a, _dt.date.today())
    check("S45 上限之後才出現的格式錯 → 最後一則級別升成格式錯(結束碼才會是 2)", F[-1]["code"] == "truncated" and F[-1]["level"] == "error", str(F[-1]))
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        rc, f, out = _pa_check(td, a)
        check("S45 上限之後才出現格式錯時 check 回 2", rc == 2 and f is not None and len(f) == cap + 1, f"{rc} {out[-200:]}")


def t_perf_assume_r1_small_edges():
    """[S28][S1][S3][S6][S20][S45] 代碼審第一輪補的小邊界:只有不認得的鍵時照樣提醒假設檔是空的、選填欄位寫成 null 一律算寫錯、
    巢狀大括號的樣板段整段拿掉、時間窗的訊息講明上限、嚴格 JSON 讀法不給參數時小數照舊讀成浮點數、文件講 --json 的話對得上程式。"""
    print("t_perf_assume_r1_small_edges")
    F = _pa_v({"version": 1, "engine": "postgresql", "engine_major": 18, "foo": 1})
    check("S28 表與端點都沒有、另有不認得的鍵 → 兩則提醒都出現", sorted(x[1] for x in F) == ["empty", "unknown-key"], str(F))
    F = _pa_v({"version": 1, "engine": "", "engine_major": 18})
    check("S28 表與端點都沒有、另有格式錯 → 只報格式錯,不疊「是空的」", [x[1] for x in F] == ["engine-unsupported"], str(F))
    a = _pa_sample(latency_budget_ms=None)
    F = _pa_v(a)
    check("S1 latency_budget_ms 寫成 null → 格式錯(跟其他選填欄位一致)", [(x[0], x[1]) for x in F] == [("error", "number-invalid")], str(F))
    for key, ok in (("GET /a/{x{y?}}", True), ("GET /a/{x?{y}}", True), ("GET /a/{x{y}}?z", False), ("GET /a/{{x}?", False)):
        a = _pa_sample()
        a["endpoints"] = {key: a["endpoints"]["GET /orders/{id}"]}
        F = _pa_v(a)
        check(f"S3 巢狀大括號 {key} → {'放行' if ok else '格式錯'}", (F == []) if ok else [x[1] for x in F] == ["route-not-template"], str(F)[:300])
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        _pa_write(td, _pa_sample())
        r = _pa_run(td, "profile", "--source", "assumptions", "--window-seconds", "1000000000")
        check("S6 時間窗超過九位數 → 擋下,訊息講明範圍上限", r.returncode == 2 and "999999999" in r.stderr, r.stderr[:200])
    mod = _load_lumos_inproc()
    v = mod._secinv_json_loads('{"a": 1.5}')
    check("嚴格 JSON 讀法不給小數讀法參數 → 小數照舊是浮點數", type(v["a"]) is float and v["a"] == 1.5, str(type(v["a"])))
    root = Path(GRAPHCTL).resolve().parent.parent
    docs = {"技能檔": _skill_doc_text(root, _CSSKILL_REL) + "\n" + _csperf_skill_text("test-templates.md"), "參考表": (root / "skills/lumos-project-notes/reference.md").read_text(encoding="utf-8"),
            "自檢手冊": (root / "skills/lumos-project-notes/commands/04-自檢與健康.md").read_text(encoding="utf-8"),
            "系統筆記": (root / "docs/lumos-toolchain-knowledge/Systems/效能假設檔.md").read_text(encoding="utf-8")}
    for name, text in docs.items():
        lines = [ln for ln in text.splitlines() if "perf-assume" in ln or "依假設成立" in ln or "--json" in ln and "三支" in ln]
        blob = "\n".join(lines)
        check(f"S46 {name}不說三支都能加 --json(輪廓那支不收)", "三支都可以加 `--json`" not in blob, blob[:200])
        check(f"S46 {name}不說每則提醒都帶「依假設成立」(只有對上限那支的提醒帶)", "每一則提醒都以" not in blob and "提醒都以「依假設成立」開頭" not in blob
              and "每則提醒開頭帶" not in blob, blob[:300])
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        _pa_write(td, _pa_sample())
        r = _pa_run(td, "profile", "--source", "assumptions", "--json")
        check("S49 輪廓加 --json → 擋下回 2(文件要照這個寫)", r.returncode == 2, r.stderr[:200])
    ref = [ln for ln in docs["參考表"].splitlines() if "lumos perf-assume <check/profile/budget>" in ln]
    check("S49 參考表那一列四個旗標都列出、講明輪廓必給 --source", len(ref) == 1 and all(k in ref[0] for k in ("--json", "--source", "--window-seconds", "--results"))
          and "必給" in ref[0], str(ref)[:300])


def t_perf_assume_r2_linear_shapes():
    """[S45][S4] 代碼審第二輪補的最壞形狀:一個欄位列出幾萬個對象(各自回指它)、很多欄位指向同一個清單很長的欄位,
    都不會是平方級;回指照樣要對得上。對上限那一支的發現也套同一個則數上限,超過時先留提醒、再留說明。"""
    print("t_perf_assume_r2_linear_shapes")
    import datetime as _dt, json, tempfile, time
    mod = _load_lumos_inproc()
    col = lambda corr: {"correlated_with": corr, "source": "measured", "confirmed": _pa_day()}

    def run(cols):
        a = _pa_sample()
        a["tables"]["public.orders"]["columns"] = cols
        t0 = time.monotonic()
        F = mod._pa_validate(a, _dt.date.today())
        return F, time.monotonic() - t0

    n = 40000
    cols = {"x": col([f"c{i}" for i in range(n)])}
    cols.update({f"c{i}": col(["x"]) for i in range(n)})
    F, dt = run(cols)
    check("S45 一個欄位列出四萬個對象、各自回指它 → 3 秒內驗完、沒有發現", dt < 3 and F == [], f"{dt:.2f}s {len(F)}")
    cols["c7"] = col([])
    F, dt = run(cols)
    check("S4 同一個形狀裡有一欄沒回指 → 恰一則沒成對", [x["code"] for x in F] == ["correlation-unpaired"] and "c7" in F[0]["message"], str(F)[:300])
    k, rep = 3000, 300000
    cols = {"B": col(["zz"] * rep)}
    cols.update({f"k{i}": col(["B"]) for i in range(k)})
    F, dt = run(cols)
    check("S45 三千個欄位指向同一欄、那一欄的清單把同一個名字重複三十萬次 → 3 秒內驗完", dt < 3 and len(F) == mod._PA_FINDINGS_MAX + 1, f"{dt:.2f}s {len(F)}")
    F, _ = run({"a": col(["b"]), "b": col(["a", 5])})
    check("S4 對方的清單裡混了不是字串的值 → 對方自己報寫錯,回指照樣認得", [x["code"] for x in F] == ["value-invalid"], str(F)[:300])
    cap = mod._PA_FINDINGS_MAX
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        a = _pa_sample()
        a["endpoints"]["GET /late"] = dict(a["endpoints"]["GET /orders/{id}"], max_queries_per_request=1)
        _pa_write(td, a)
        rows = []
        for i in range(cap + 300):
            rows += _pa_rows(f"/u{i}", small=1)
        rows += _pa_rows("/late", small=9, large=9)
        r, f = _pa_budget(td, _pa_results(rows))
        rt = _pa_run(td, "budget", "--results", str(Path(td) / "results.json"))
        lines = rt.stdout.splitlines()
        check("S45 對上限的發現超過上限 → 文字只列到上限多一行,超限的提醒留著,最後一行講還有幾則沒列",
              rt.returncode == 0 and len(lines) == cap + 1 and any(x.startswith("依假設成立:GET /late") for x in lines)
              and f"還有 {2 * (cap + 300) + 2 - cap} 則沒列" in lines[-1] and not lines[-1].startswith(("提醒:", "依假設成立")),
              f"{rt.returncode} {len(lines)} {lines[-1:]} {rt.stderr[:200]}")
        check("S45 對上限加 --json → 則數同樣到上限多一則,最後一則是說明、代號 truncated",
              r.returncode == 0 and f is not None and len(f) == cap + 1 and f[-1]["code"] == "truncated" and f[-1]["level"] == "note"
              and "over-limit" in _pa_codes(f), f"{r.returncode} {len(f or [])} {(f or [None])[-1]}")
        half = (cap - 2) // 2                          # 每個沒宣告的路由兩則說明,加 /late 的超限一則、範例端點沒量到一則
        rows = [x for i in range(half) for x in _pa_rows(f"/u{i}", small=1)]
        r, f = _pa_budget(td, _pa_results(rows + _pa_rows("/late", small=9, large=9)))
        check("S45 對上限的發現剛好到上限 → 全列、沒有 truncated", f is not None and len(f) == cap and "truncated" not in _pa_codes(f), f"{len(f or [])}")
        r, f = _pa_budget(td, _pa_results(rows + _pa_rows("/late", small=9)))
        check("S45 對上限的發現比上限多一則 → 列到上限,最後一則講還有 1 則沒列",
              f is not None and len(f) == cap + 1 and f[-1]["code"] == "truncated" and "還有 1 則沒列" in f[-1]["message"], f"{len(f or [])} {(f or [None])[-1]}")
        few = _pa_rows("/u1", small=1) + _pa_rows("/late", small=9, large=9)
        r, f = _pa_budget(td, _pa_results(few))
        check("S45 沒超過上限時順序照舊(照結果檔出現的順序)、沒有 truncated",
              _pa_codes(f)[:3] == ["undeclared", "single-size", "over-limit"] and "truncated" not in _pa_codes(f), r.stdout[:400])


def t_perf_assume_r2_small_edges():
    """[S1][S2][S6][S49][S37] 代碼審第二輪補的小邊界:偏斜比例逐項要在 0 到 1 之間、加總用精確算(算不準的不收);
    假設檔所在的目錄進不去算讀不了、不算沒有;時間窗不收前面補零;年份太極端的確認日期訊息講明;用不到的旗標走解析器的統一訊息;
    名字寫成「依假設成立」不會讓提醒少掉前綴;技能檔講明過期提醒只對假設與估算。"""
    print("t_perf_assume_r2_small_edges")
    import json, os, tempfile, time
    today = _pa_day()

    def skew(tops):
        a = json.dumps(_pa_sample())
        return a.replace('"skew": {"kind": "top", "top": [0.6, 0.2]}', '"skew": {"kind": "top", "top": [%s]}' % tops)

    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        for tops, ok in (("0.5, 0.5000000000000000000000000000001", False), ("1.0000000000000000000000000000000000001", False),
                         ("0.2,0.4,0.07,0.33", True), ("0.5, 0.4999999999999999999999999999999999", True), ("0.5, 1e-400", True),
                         ("0.5, 1e-999999999", False), ("0.5, 0.5", True)):
            assert '[%s]' % tops in skew(tops)
            t0 = time.monotonic()
            rc, f, out = _pa_check(td, skew(tops))
            dt = time.monotonic() - t0
            check(f"S1 偏斜比例 [{tops}] → {'放行' if ok else '格式錯'}(10 秒內)",
                  dt < 10 and ((rc == 0 and f == []) if ok else (rc == 2 and _pa_codes(f) == ["value-invalid"])), f"{rc} {dt:.1f}s {out[:300]}")
        _pa_write(td, _pa_sample())
        for w, ok in (("5", True), ("05", False), ("00005", False), ("0000000005", False), ("999999999", True)):
            r = _pa_run(td, "profile", "--source", "assumptions", "--window-seconds", w)
            check(f"S6 時間窗 {w} → {'收' if ok else '擋下(不收前面補零)'}", (r.returncode == 0) if ok else (r.returncode == 2 and "擋下:" in r.stderr and r.stdout == ""), r.stderr[:200])
        r = _pa_run(td, "check", "--window-seconds", "60")
        check("S49 用不到的旗標走解析器的統一訊息(不另寫一套)", r.returncode == 2 and r.stderr.startswith("擋下:不認得這幾個參數:--window-seconds 60"), r.stderr[:200])
        a = _pa_sample()
        a["tables"]["public.orders"].update(source="assumed", confirmed="0001-01-01")
        rc, f, out = _pa_check(td, a)
        check("S1 確認日期 0001-01-01 → 格式錯,訊息講明年份太極端的也不收",
              rc == 2 and _pa_codes(f) == ["confirmed-invalid"] and "西元" in f[0]["message"], out[:300])
        a = _pa_sample()
        a["tables"] = {"依假設成立": dict(a["tables"]["public.orders"], source="assumed", confirmed=_pa_day(-200), columns={})}
        _pa_write(td, a)
        r = _pa_run(td, "check")
        check("S37 表名寫成「依假設成立」→ 過期提醒照樣帶「提醒:」前綴", r.returncode == 0 and r.stdout.startswith("提醒:依假設成立:"), r.stdout[:200])
    if hasattr(os, "geteuid") and os.geteuid() != 0:
        with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
            _pa_write(td, _pa_sample())
            d = os.path.join(td, ".lumos")
            os.chmod(d, 0)
            try:
                for c in (("check",), ("profile", "--source", "assumptions")):
                    r = _pa_run(td, *c)
                    check(f"S2 假設檔所在的目錄進不去({c[0]})→ 擋下回 2,不當成沒有假設檔",
                          r.returncode == 2 and "擋下:" in r.stderr and "沒有效能假設檔" not in r.stdout + r.stderr, f"{r.returncode} {r.stdout[:100]} {r.stderr[:200]}")
            finally:
                os.chmod(d, 0o700)
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        r = _pa_run(os.path.join(td, "nope"), "check")
        check("S2 專案目錄本身不存在 → 照舊當沒有假設檔、回 0", r.returncode == 0 and "沒有效能假設檔" in r.stdout, r.stdout + r.stderr)
        (Path(td) / ".lumos").write_text("x", encoding="utf-8")
        r = _pa_run(td, "check")
        check("S2 .lumos 是一支檔不是目錄 → 照舊當沒有假設檔、回 0", r.returncode == 0 and "沒有效能假設檔" in r.stdout, r.stdout + r.stderr)
    mod = _load_lumos_inproc()
    bad = [hex(cp) for cp in (0x1b, 0x0a, 0x7f, 0x85, 0xad, 0x200b, 0x202e, 0x2028, 0xfeff, 0xd800, 0xe0041) if not mod._pa_dirty("GET /a" + chr(cp))]
    check("S37 端點鍵的髒字判斷跟專案既有的路徑特殊字元判斷同一組(控制碼、看不見的格式字元、分行字元、孤立代理字元)", bad == [], str(bad))
    check("S37 剛好 120 字不算髒、121 字算、一般中文不算", not mod._pa_dirty("G" * 120) and mod._pa_dirty("G" * 121) and not mod._pa_dirty("GET /訂單/{編號}"), "")
    sec = _csperf_skill_text("performance.md")
    ln = [x for x in sec.splitlines() if "90 天" in x]
    check("技能檔講過期提醒時寫明只對假設與估算(量測來的不提醒)", bool(ln) and all("假設或估算" in x and "量過的不提醒" in x for x in ln), str(ln)[:300])


def t_perf_assume_r3_small_edges():
    """[S2][S28][S37] 代碼審第三輪補的小邊界:端點鍵裡帶推送前記逃逸帳的那串字照樣算髒(放行的鍵印出來一定跟原文一樣);
    問不到假設檔在不在時,訊息照實際原因講(沒有權限才講沒有權限,連結繞圈這類講系統回報的代號);
    偏斜比例單純加總超過 1 時,訊息不提位數太多(只有真的算不出精確加總才提)。"""
    print("t_perf_assume_r3_small_edges")
    import json, os, tempfile
    mod = _load_lumos_inproc()
    marks = list(mod._PREPUSH_ESCAPE_MARKERS)
    assert len(marks) == 2 and all(mod._out_clean(mk) != mk for mk in marks)   # ★前置★:這兩串字真的會被清理函式拆開
    bad = [mk for mk in marks if not mod._pa_dirty("GET /x/" + mk)]
    check("S37 端點鍵帶推送前記逃逸帳的字串 → 算髒", bad == [], str(bad))
    keys = ["GET /orders/{id}", "GET /訂單/{編號}", "POST /a/b", "G" * 120, "GET /x/" + marks[0] + "/{id}", "GET /a‎", "GET /a﻿b",
            "GET /a ", "GET /a\x1b[31m", "GET /" + "長" * 130]
    leak = [k[:30] for k in keys if not mod._pa_dirty(k) and mod._pa_name(k) != k]
    check("S37 沒被判髒的鍵,印出來跟原文一樣(清理函式不會再改它)", leak == [], str(leak))
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        a = _pa_sample()
        a["endpoints"] = {"GET /x/" + marks[0] + "/{id}": a["endpoints"]["GET /orders/{id}"]}
        rc, f, out = _pa_check(td, a)
        check("S37 端點鍵帶那串字 → 格式錯回 2,原文與拆開後的字都不印", rc == 2 and len(f or []) == 1 and marks[0] not in out and marks[0][2:] not in out, f"{rc} {out[:300]}")

        def skew(tops):
            s = json.dumps(_pa_sample())
            t = s.replace('"skew": {"kind": "top", "top": [0.6, 0.2]}', '"skew": {"kind": "top", "top": [%s]}' % tops)
            assert t != s
            return t
        for tops, digits in (("0.5, 0.6", False), ("0.5, 0.5000000000000000000000000000001", False), ("1.5", False), ("0.5, 1e-999999999", True)):
            rc, f, out = _pa_check(td, skew(tops))
            msg = f[0]["message"] if f else ""
            check(f"S28 偏斜比例 [{tops}] → 格式錯,訊息{'講明位數多到算不出精確加總' if digits else '不提位數太多(原因只是超過 1)'}",
                  rc == 2 and _pa_codes(f) == ["value-invalid"] and "加起來不超過 1" in msg and (("有效數字" in msg) == digits), f"{rc} {out[:400]}")
    with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
        os.symlink(".lumos", os.path.join(td, ".lumos"))   # 連結指回自己:問檔案狀態會得到「連結繞太多層」,不是沒有權限
        for c in (("check",), ("profile", "--source", "assumptions")):
            r = _pa_run(td, *c)
            check(f"S2 .lumos 是繞圈的連結({c[0]})→ 擋下回 2,訊息不講沒有權限、帶系統回報的代號",
                  r.returncode == 2 and r.stderr.startswith("擋下:效能假設檔讀不了:") and "沒有權限" not in r.stderr and "ELOOP" in r.stderr
                  and r.stdout == "", f"{r.returncode} {r.stdout[:100]} {r.stderr[:200]}")
    if hasattr(os, "geteuid") and os.geteuid() != 0:
        with tempfile.TemporaryDirectory(prefix="gctl-pa-") as td:
            _pa_write(td, _pa_sample())
            d = os.path.join(td, ".lumos")
            os.chmod(d, 0)
            try:
                r = _pa_run(td, "check")
                check("S2 假設檔所在的目錄進不去 → 訊息講沒有權限、不帶繞圈的代號", r.returncode == 2 and "沒有權限" in r.stderr and "ELOOP" not in r.stderr, r.stderr[:200])
            finally:
                os.chmod(d, 0o700)


def t_csharp_idioms_perf_assume_section():
    """[S11][S19] csharp-idioms 技能檔〈照假設檔寫查詢預算〉:三支指令、依假設成立不能當背書、端點鍵三處逐字相同,並指到範本檔 T3;
    範本檔 T3 有最小假設檔例、結果檔最小例、寫結果檔的測試範例(長例子放範本檔,技能檔本體有行數上限);
    另寫明只給查詢文字判讀不穩、給假設檔變穩但沒有明顯變準(實驗量到 62%、68%)。
    翻紅釘:拿掉任一個例子、任一支指令、任一句 → 各自紅;標題用低一級會被併進上一節 → 紅。"""
    print("t_csharp_idioms_perf_assume_section")
    import json
    skill = _csperf_skill_text("performance.md")   # 整節在效能附檔,入口檔只留指路(技能檔拆檔)
    sec = _cssec_md_section(skill, "## 照假設檔寫查詢預算") or ""
    check("★前置★ 技能檔有〈照假設檔寫查詢預算〉一節(跟〈效能證據怎麼留〉同一級)", bool(sec), "")
    check("S11 沒有被併進〈效能證據怎麼留〉那一節", "照假設檔寫查詢預算" not in _csperf_skill_section(text=skill), "")
    check("S11 接在〈效能證據怎麼留〉之後", 0 < skill.find("\n## 效能證據怎麼留") < skill.find("\n## 照假設檔寫查詢預算"), "")
    stub = _cssec_md_section(_csperf_skill_text(), "## 照假設檔寫查詢預算") or ""
    check("S11 入口檔的同名一節指到效能附檔", "](performance.md)" in stub, stub[:200])
    tpl = _cssec_md_section(_csperf_skill_text("test-templates.md"), "## T3 照假設檔寫查詢預算") or ""
    check("★前置★ 範本檔有〈T3 照假設檔寫查詢預算〉一節", bool(tpl), "")
    check("S11 技能檔那一節指到範本檔的 T3、本體不放圍欄(長例子不寫回本體)",
          "[`test-templates.md`](test-templates.md)〈T3 照假設檔寫查詢預算〉" in sec and "```" not in sec, "")
    blocks = _kt_fence_blocks(_ktpack(), tpl, "json")
    objs = []
    for b in blocks:
        try:
            objs.append(json.loads(b))
        except ValueError:
            objs.append(None)
    check("S11 兩段 JSON 例子都是合法 JSON", len(objs) == 2 and all(isinstance(o, dict) for o in objs), str(len(objs)))
    a = next((o for o in objs if isinstance(o, dict) and "endpoints" in o), {})
    check("S11 最小假設檔例:版本 1、PostgreSQL、有表有端點、每筆有來源與確認日期、有每請求查詢次數上限",
          a.get("version") == 1 and a.get("engine") == "postgresql" and bool(a.get("tables")) and bool(a.get("endpoints"))
          and all("source" in v and "confirmed" in v for v in list(a.get("tables", {}).values()) + list(a.get("endpoints", {}).values()))
          and any("max_queries_per_request" in v for v in a.get("endpoints", {}).values()), str(a)[:200])
    b = next((o for o in objs if isinstance(o, dict) and o.get("kind") == "budget-results"), {})
    check("S11 結果檔最小例:版本 1、種類 budget-results、列有方法、路由、資料量、次數,小大兩種都有",
          b.get("version") == 1 and bool(b.get("rows")) and all({"method", "route", "size", "queries"} <= set(r) for r in b.get("rows", []))
          and {r.get("size") for r in b.get("rows", [])} == {"small", "large"}, str(b)[:200])
    check("S11 兩個例子的端點鍵對得起來(結果檔的方法加路由就是假設檔的鍵)",
          bool(b.get("rows")) and all(f"{r.get('method')} {r.get('route')}" in a.get("endpoints", {}) for r in b.get("rows", [])), "")
    cs = _kt_fence_blocks(_ktpack(), tpl, "csharp")
    check("S11 有寫結果檔的測試範例(沿用上一節的計數器、寫出 budget-results)", len(cs) >= 1 and any("budget-results" in c and "CommandCounter" in c for c in cs), str(len(cs)))
    for cmd in ("lumos perf-assume check", "lumos perf-assume profile --source assumptions", "lumos perf-assume budget --results"):
        check(f"S11 指令在(技能檔與範本檔都有):{cmd}", cmd in sec and cmd in tpl, "")
    check("S11 寫明依假設成立的結果不能當條款背書", "依假設成立" in sec and "[test:]" in sec and "背書" in sec, "")
    check("S11 寫明端點鍵三處要逐字相同", "逐字相同" in sec and "假設檔" in sec and "結果檔" in sec, "")
    check("S11 寫明假設檔放哪", ".lumos/perf-assumptions.json" in sec, "")
    check("S19 寫明只給查詢文字判讀不穩,附量到的 62%", "只給查詢文字" in sec and "不穩" in sec and "62%" in sec, "")
    check("S19 寫明給假設檔變穩但沒有明顯變準,附量到的 68%", "變穩" in sec and "沒有明顯變準" in sec and "68%" in sec, "")
    pay = __import__("re").findall(r"(?i)pay|付款|收費|扣款|金流", sec)
    pay += __import__("re").findall(r"(?i)pay|付款|收費|扣款|金流", tpl)
    check("S11 整節與範本檔那一節不出現收費字眼", bool(sec) and bool(tpl) and pay == [], str(pay))


_CSSCAN_NAME = "security-scans.md"   # 設計審 r3(架構對齊 1):四段資安掃描的完整做法搬到這支參考檔,本體只留指路


def _csperf_skill_text(name=None):
    """技能檔本體的原文;給檔名時讀同資料夾的那一支(參考檔、範本檔),不在回空字串(前置檢查會紅在「有那一節」)。"""
    p = _cspack_repo() / _CSSKILL_REL
    if name is not None:
        p = p.parent / name
    return p.read_text(encoding="utf-8") if p.is_file() else ""


def _csperf_skill_section(heading="## 效能證據怎麼留", text=None):
    """技能檔(或給的那段文字)裡的一節;取一節走既有那支(二到四級標題都收、圍欄裡的行不當標題)。
    找不到回空字串,後面的 in 與切片不用各自判 None。效能證據與資安掃描那幾支讀原文的測試共用這一支。"""
    return _cssec_md_section(_csperf_skill_text() if text is None else text, heading) or ""


def _csperf_fences(sec, lang="csharp"):
    """該節裡指定語言的圍欄內容清單:一律走共用的 _kt_fence_blocks(看得見未閉合圍欄、語言照 info string 第一個字)。"""
    return _kt_fence_blocks(_ktpack(), sec, lang)


def _csperf_blocks(sec):
    """該節的 csharp 圍欄依首行註解分類:計數器、壞例、好例各自的清單。"""
    blocks = _csperf_fences(sec)
    def pick(mark):
        return [b for b in blocks if b.lstrip().startswith(mark)]
    return pick("// 計數器"), pick("// 壞"), pick("// 好")


def t_csharp_idioms_perf_evidence_section():
    """[S1] csharp-idioms 技能檔〈效能證據怎麼留〉:五個小節標題齊;講明推送前只收次數、毫秒與吞吐量只當交付證據、
    出處指到裁定那篇計劃;常見的坑提到內建累計計數器、共用 CI、基準重存、只攔一條路;整節沒有收費字眼。
    預期值:計劃 [[Projects/CSharp效能證據_計劃]] 範圍 2 與 S1。翻紅釘:小節標題改名、分工句改字、拿掉出處連結、
    坑拿掉任一個關鍵字、整節出現收費字眼 → 各自紅。"""
    print("t_csharp_idioms_perf_evidence_section")
    import re as _re
    sec = _csperf_skill_section(text=_csperf_skill_text("performance.md"))
    check("★前置★ 技能檔有〈效能證據怎麼留〉一節", bool(sec), "")
    lines = [ln.rstrip() for ln in sec.splitlines()]
    for h in _CSPERF_HEADINGS:
        check(f"S1 小節標題在:{h}", h in lines, "")
    check("S1 講明分工:推送前只收次數、毫秒與吞吐量只當交付證據、出處指到裁定那篇計劃",
          "推送前只收數得出來的次數" in sec and "毫秒與吞吐量只當交付證據" in sec
          and "[[Projects/併發與效能表態要合約背書_計劃]]" in sec, "")
    for kw in ("Microsoft.EntityFrameworkCore", "共用 CI", "重存", "只攔了一條路"):
        check(f"S1 常見的坑提到:{kw}", kw in sec, "")
    pay = _re.findall(r"(?i)pay|付款|收費|扣款|金流", sec)
    check("S1 整節不出現收費字眼(照抄條款的計劃會被規格閘判成風險高)", bool(sec) and pay == [], str(pay))


def t_csharp_idioms_perf_evidence_examples():
    """[S2] csharp-idioms 技能檔〈效能證據怎麼留〉的程式範例:計數器、壞例、好例各恰好一段;計數器同步與非同步兩條路都攔、
    計數是實例欄位;好例跑兩種資料量(大的至少十倍)並斷言次數相同;壞例只跑一種資料量、不數命令;外呼段斷言被叫幾次。
    預期值:計劃範圍 2 與 S2。翻紅釘:計數器非同步那支改名、不加一、欄位改 static、好例拿掉 100 筆那次或改成 20 筆、
    好例拿掉次數相同那句、好例改方法名、壞例改成數命令、壞例註解改成「好」、外呼段拿掉次數斷言 → 各自紅。"""
    print("t_csharp_idioms_perf_evidence_examples")
    import re as _re
    sec = _csperf_skill_section(text=_csperf_skill_text("performance.md"))
    check("★前置★ 技能檔有〈效能證據怎麼留〉一節", bool(sec), "")
    counter, bad, good = _csperf_blocks(sec)
    check("S2 計數器、壞例、好例三段 csharp 各恰好一段(首行註解標計數器、壞、好)",
          (len(counter), len(bad), len(good)) == (1, 1, 1), f"{len(counter)}/{len(bad)}/{len(good)}")
    c, b, g = (counter or [""])[0], (bad or [""])[0], (good or [""])[0]
    check("S2 計數器繼承 DbCommandInterceptor,同步與非同步兩條路都覆寫",
          "DbCommandInterceptor" in c and _re.search(r"override\s[^\n]*\bReaderExecuting\(", c) is not None
          and _re.search(r"override\s[^\n]*\bReaderExecutingAsync\(", c) is not None, c[:300])
    check("S2 計數器兩條路各加一次(Interlocked.Increment 出現兩次)", c.count("Interlocked.Increment(") == 2, c[:300])
    check("S2 計數器的計數是實例欄位、不是靜態(平行測試才不互相影響)",
          _re.search(r"private\s+int\s+_count;", c) is not None and _re.search(r"\bstatic\b", c) is None, c[:300])
    sizes = sorted(int(n) for n in _re.findall(r"RunAsync\((\d+)\)", g))
    check("S2 好例跑兩種資料量、大的至少是小的 10 倍", len(sizes) == 2 and sizes[0] > 0 and sizes[1] >= sizes[0] * 10, str(sizes))
    check("S2 好例斷言兩種資料量的命令數相同", _re.search(r"Assert\.Equal\(\s*small\s*,\s*large\s*\)", g) is not None, g[:400])
    check("S2 好例的方法名是文件點名的那一個", _CSPERF_GOOD_NAME in g, g[:200])
    check("S2 壞例只跑一種資料量、不數命令(才是真的壞例)",
          len(_re.findall(r"RunAsync\(", b)) == 1 and _re.search(r"small|large|Commands|counter", b) is None, b[:300])
    check("S2 外呼次數那段斷言假下游被叫幾次", any("handler.Calls" in x and "Assert.Equal(1," in x
          for x in _csperf_fences(sec)), "")


def t_csharp_idioms_perf_evidence_clauses():
    """[S3] csharp-idioms 技能檔〈效能證據怎麼留〉的條款範例與 k6 段:次數類綁 [test:] 且測試名等於好例的方法名;
    講毫秒的只綁 [manual:] 且三要素齊、標記在行尾;範例條款過得了計劃條款的文法;結束碼 0 與 99 都寫到;
    包裝腳本在執行的下一行存結束碼、最後原樣傳出。
    預期值:計劃範圍 2 與 S3。翻紅釘:次數條款改綁 manual 或別的測試名、毫秒條款改綁 test、manual 少一個要素或放右中括號、
    條款拿掉「應」、拿掉講 0 或 99 的那句、包裝腳本在執行後先插一行或最後固定傳 0 → 各自紅。"""
    print("t_csharp_idioms_perf_evidence_clauses")
    import re as _re
    sec = _csperf_skill_section(text=_csperf_skill_text("performance.md"))
    check("★前置★ 技能檔有〈效能證據怎麼留〉一節", bool(sec), "")
    m = _lng_module()
    clauses = [ln.strip() for ln in sec.splitlines() if _re.match(r"\s*- \[S\d+\]", ln)]
    count = [x for x in clauses if "[test:" in x]
    env = [x for x in clauses if "[manual:" in x]
    check("S3 條款範例:次數類(綁 test)與毫秒類(綁 manual)各恰好一條、沒有兩種都沒綁的",
          len(count) == 1 and len(env) == 1 and len(clauses) == 2, str(clauses))
    for x in clauses:
        ok, _kind, why = m._clause_grammar(m._clause_body_of(x))
        check(f"S3 範例條款過得了條款文法:{x[:24]}…", ok, why)
        slow = bool(_re.search(r"p9\d|百分位|毫秒|延遲|吞吐", x))
        check(f"S3 講毫秒、百分位或吞吐量的只准 manual、次數類不講:{x[:24]}…", slow == ("[manual:" in x) and slow != ("[test:" in x), x)
    for x in env:
        mm = m.MANUAL_REF_RE.search(x)
        parts = [p.strip() for p in _re.split(r"[;;]", mm.group(1))] if mm else []
        check(f"S3 [manual:] 寫齊三要素、標記就是行尾:{x[:24]}…", len(parts) == 3 and all(parts) and mm is not None and mm.end() == len(x), str(parts))
    check("S3 次數類範例綁的測試名就是好例的方法名", bool(count) and all(
        m.TEST_REF_RE.search(x).group(1).strip() == _CSPERF_GOOD_NAME for x in count), str(count))
    check("S3 k6 結束碼 0 與 99 都寫到、而且講明 99 才是門檻沒過",
          _re.search(r"結束碼 0 是門檻全過", sec) is not None and _re.search(r"99 才是門檻沒過", sec) is not None, "")
    sh = _csperf_fences(sec, "sh")
    shl = [ln.strip() for ln in (sh[0].splitlines() if len(sh) == 1 else []) if ln.strip()]
    run = next((i for i, ln in enumerate(shl) if ln.startswith("k6 run")), None)
    check("S3 包裝腳本:k6 run 的下一行就存結束碼、最後原樣傳出",
          run is not None and run + 1 < len(shl) and shl[run + 1] == "rc=$?" and shl[-1] == "exit $rc", str(shl))
