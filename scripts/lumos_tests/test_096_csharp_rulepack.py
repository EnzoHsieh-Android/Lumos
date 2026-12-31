# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_096_csharp_rulepack:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── C# 資安靜態檢查([[Projects/CSharp資安靜態檢查_計劃]],2026-12-08)──────────
# 白話:規則包多 11 條資安規則(cs-auth- 開頭,全部停放、不接閘),技能文件、型錄、資安護欄手冊各補一段「誰抓、誰不抓」,
# 共用自檢 check.py --alert-pack 多兩件事:讀不了檔時回一行問題(不噴 traceback)、規則清單跟掃描工具實際載入的對。
# 預期值來自計劃的驗收條款 S1 到 S25、預期值表(處數與行號、訊息原文)與附錄 B、C,不照實作抄;文件類的檢查寫成「吃文字、回問題清單」的
# 判斷函式,對真文件斷言 0 個問題,再對測試裡改壞的變體斷言會報(改壞是預期值表列的那幾種)。

_CSTPL_REL = Path("skills") / "csharp-idioms" / "test-templates.md"
_CSSEC_PREFIX = "cs-auth-"
# 計劃附錄 B:第一批 11 條的代號(沿用修訂版三編的號,不重編)
_CSSEC_CODES = {
    "cs-auth-read-token-no-validation": "SGC-6", "cs-auth-config-flag-false": "SGC-7", "cs-auth-cert-validation-disabled": "SGC-8",
    "cs-auth-cors-any-origin-with-credentials": "SGC-10", "cs-auth-addauthorization-without-fallbackpolicy": "SGC-11",
    "cs-auth-http-endpoint-literal": "SGC-12", "cs-auth-tvp-literal-signing-key": "SGC-13",
    "cs-auth-signature-validator-returns-token": "SGC-14", "cs-auth-minimal-endpoint-without-authorization": "SGC-15",
    "cs-auth-useauthorization-without-prior-useauthentication": "SGC-17", "cs-auth-open-redirect-nonliteral": "SGC-18",
    "cs-auth-unsigned-token-accepted": "SGC-26"}   # 末條:[[Projects/資安檢查補三個缺口_計劃]] 範圍 3
_CSSEC_LIST_RULE = "cs-auth-addauthorization-without-fallbackpolicy"   # 清單型:嚴重度 info,其餘 11 條 warning(計劃範圍 2)
# ★保留代號常數★(計劃範圍 9;S5 與 S22 共用):編過號但沒入包的代號,不准出現在規則訊息、〈告警型錄〉表列、〈資安涵蓋〉節;
# 型錄〈告警型錄〉節首段「這幾個代號保留、不拿去編別的規則」那一句列的代號(範圍寫法展開後)要跟這裡是同一個集合。
# 第二批入包或撤掉一條規則時改這裡,同時改節首段那一句(計劃附錄 G 的步驟);不含 SGC-4(第 5 層的指標規則,已入包)。
_CSSEC_RESERVED = ("SGC-9", "SGC-16", "SGC-19", "SGC-20", "SGC-21", "SGC-22", "SGC-23", "SGC-24", "SGC-25")
# 計劃預期值表 S2、S3:停放設定掃壞例,每條規則命中自己壞例的檔與行號(合計 33 處),加 SGC-26 的 7 處
_CSSEC_BAD_HITS = {
    "cs-auth-read-token-no-validation": {"ReadTokenNoValidation.cs": [10, 15]},
    "cs-auth-config-flag-false": {"ConfigFlagFalse.cs": [11, 12, 17]},
    "cs-auth-cert-validation-disabled": {"CertValidationDisabled.cs": [9, 15, 22, 31]},
    "cs-auth-cors-any-origin-with-credentials": {"CorsAnyOriginWithCredentials.cs": [9, 14, 19, 24, 29, 34, 39, 44]},
    "cs-auth-addauthorization-without-fallbackpolicy": {"AddAuthorizationNoFallback.cs": [9, 14]},
    "cs-auth-http-endpoint-literal": {"HttpEndpointLiteral.cs": [10, 11, 16]},
    "cs-auth-tvp-literal-signing-key": {"LiteralSigningKey.cs": [12]},
    "cs-auth-signature-validator-returns-token": {"SignatureValidatorReturnsToken.cs": [13, 19]},
    "cs-auth-minimal-endpoint-without-authorization": {"Program.cs": [3, 4, 13]},
    "cs-auth-useauthorization-without-prior-useauthentication": {"Program.cs": [4], "Startup.cs": [10]},
    "cs-auth-open-redirect-nonliteral": {"OpenRedirect.cs": [10, 15, 18]},
    "cs-auth-unsigned-token-accepted": {"DecryptionKeyStillUnsigned.cs": [9], "SamlAndJwtSameFile.cs": [11], "SamlAndJwtOptionsSameFile.cs": [12, 14], "SignatureValidatorNull.cs": [9], "UnsignedTokenAccepted.cs": [14, 19]}}
# 計劃預期值表 S2:五支已知誤報樣本(review-fp- 開頭)被所屬那條停放級規則命中的行號(合計 8 處),加 SGC-26 的 1 處
_CSSEC_FP_HITS = {
    "cs-auth-addauthorization-without-fallbackpolicy": ("review-fp-BuilderSetFallback.cs", [13, 18]),
    "cs-auth-tvp-literal-signing-key": ("review-fp-ConfigKeyName.cs", [14]),
    "cs-auth-minimal-endpoint-without-authorization": ("review-fp-GroupAuthorized.cs", [8, 9]),
    "cs-auth-useauthorization-without-prior-useauthentication": ("review-fp-MinimalHostAutoAdds.cs", [8]),
    "cs-auth-open-redirect-nonliteral": ("review-fp-CheckedWithIsLocalUrl.cs", [17, 22]),
    "cs-auth-unsigned-token-accepted": ("review-fp-OwnMiddleware.cs", [13])}
_CSSEC_PLAIN_GOOD = 16     # 不是 review-fp- 開頭的資安好例支數(計劃預期值表 S2 的 13 支,加 SGC-26 的 3 支)
# 三級設定掃整個 samples/ 的處數(計劃〈實測〉十一、十二的 52 處,加指標規則的壞例 4 處與已知誤報樣本 1 處、SGC-26 的壞例 7 處與已知誤報樣本 1 處)
_CSSEC_SAMPLE_TOTALS = {"sgconfig.yml": 3, "sgconfig-review.yml": 0, "sgconfig-unwired.yml": 65}
_CSSEC_CFGS = ("sgconfig.yml", "sgconfig-review.yml", "sgconfig-unwired.yml")
_CSSEC_MIN_RULE = ('id: {rid}\nlanguage: csharp\nseverity: {sev}\nmessage: "[SGC-1]測試用的假規則;改成別的寫法"\n'
                   "rule:\n  pattern: ZzNoSuchCall.Qq()\n")


def _cssec_need_sg():
    """要真的 ast-grep 才驗得到的測試:本機沒有就走跳過通道(CI 沒有時 _ktpack_sg 自己記一條紅)。"""
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep(CI 裝了釘版本會跑),這支測試沒驗到")
    return sg


def _cssec_md_section(text, heading):
    """markdown 的一節:從整行等於 heading 的標題到下一個同級或更高級的標題之前(圍欄裡的行不當標題);找不到回 None。"""
    import re as _re
    lines = text.splitlines()
    level = len(heading) - len(heading.lstrip("#"))
    start, fenced = None, False
    for i, ln in enumerate(lines):
        if ln.startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if start is None:
            if ln.rstrip() == heading:
                start = i
            continue
        mt = _re.match(r"(#+) ", ln)
        if mt and len(mt.group(1)) <= level:
            return "\n".join(lines[start:i])
    return None if start is None else "\n".join(lines[start:])


def _cssec_units(text):
    """一段文字切成句子(句號與換行切;分號不切,一條提醒常用分號接兩半)。"""
    import re as _re
    return [u.strip() for u in _re.split(r"[。\n]", text) if u.strip()]


def _cssec_auth_rules(m, pack):
    """規則包裡 cs-auth- 開頭的規則 → {id: (級別目錄, 訊息開頭的代號)}(讀法是共用自檢的 alert_load_rules)。"""
    return {r["id"]: (r["dir"], m.alert_rule_code(r, "SGC-")) for r in m.alert_load_rules(pack) if r["id"].startswith(_CSSEC_PREFIX)}


def _cssec_scan(m, sg, pack, cfg, target):
    """用某一級設定掃 target → 排序過的 [(規則 id, 檔名, 行號)];掃不了(目錄不在、設定壞了)回 None。"""
    if not Path(target).exists():
        return None
    got = m.alert_scan(sg, pack, cfg, target)
    return None if got is None else sorted((rid, Path(p).name, ln) for rid, p, ln in got)


def _cssec_hit_problems(m, sg, pack):
    """[S2] 停放設定掃資安樣本,逐條對計劃預期值表的處數與行號 → 問題清單(空 = 全對)。
    比的是「哪一支檔的哪幾行」,不是有沒有命中:SGC-10 的結構條件拿掉時共用自檢照過、只有處數會變。"""
    probs, total = [], 0
    for rid, want in _CSSEC_BAD_HITS.items():
        got = _cssec_scan(m, sg, pack, "sgconfig-unwired.yml", pack / "samples" / "bad" / rid)
        if got is None:
            probs.append(f"{rid}: 壞例目錄不在或掃不了")
            continue
        own = {}
        for r, name, ln in got:
            if r == rid:
                own.setdefault(name, []).append(ln)
            else:
                probs.append(f"{rid}: 壞例 {name}:{ln} 被別條規則 {r} 命中")
        if own != want:
            probs.append(f"{rid}: 壞例命中 {own},預期 {want}")
        total += sum(len(v) for v in own.values())
    want_total = sum(len(v) for w in _CSSEC_BAD_HITS.values() for v in w.values())
    if total != want_total:
        probs.append(f"壞例被自己那條命中合計 {total} 處,預期 {want_total}")
    for rid, (name, want) in _CSSEC_FP_HITS.items():
        got = _cssec_scan(m, sg, pack, "sgconfig-unwired.yml", pack / "samples" / "good" / rid / name)
        if got != [(rid, name, ln) for ln in want]:
            probs.append(f"{rid}: 已知誤報樣本 {name} 的命中 {got},預期只被 {rid} 命中第 {want} 行")
    return probs


def t_csharp_rulepack_security_not_wired():
    """[S1] 接閘設定與覆核設定掃 12 條資安規則的壞例與好例都是 0 命中(它們全在停放級,照範本只宣告 sgconfig.yml 的專案不會載到)。
    對照:同一批壞例用停放設定掃有命中(證明前兩個 0 不是掃描空轉)。預期值:計劃預期值表 S1。
    翻紅釘:把一條資安規則搬進 rules/ → 接閘設定掃它的壞例不再是 0。"""
    print("t_csharp_rulepack_security_not_wired")
    import shutil as _sh
    m = _ktpack()
    pack = _cspack_repo() / _CSPACK_REL
    dirs = [pack / "samples" / kind / rid for rid in _CSSEC_CODES for kind in ("bad", "good")]
    check("S1 前置:12 條資安規則的壞例與好例目錄都在(24 個)", len(dirs) == 24 and all(d.is_dir() for d in dirs),
          str([str(d.relative_to(pack)) for d in dirs if not d.is_dir()][:4]))
    sg = _cssec_need_sg()
    for cfg in ("sgconfig.yml", "sgconfig-review.yml"):
        got = {str(d.relative_to(pack)): _cssec_scan(m, sg, pack, cfg, d) for d in dirs}
        check(f"S1 {cfg} 掃 24 個資安樣本目錄都是 0 命中", all(v == [] for v in got.values()), str({k: v for k, v in got.items() if v != []})[:400])
    bad_unwired = {rid: _cssec_scan(m, sg, pack, "sgconfig-unwired.yml", pack / "samples" / "bad" / rid) for rid in _CSSEC_CODES}
    check("★對照★ 停放設定掃同一批壞例每條都有命中(前面的 0 不是掃描空轉)", all(v for v in bad_unwired.values()),
          str({k: v for k, v in bad_unwired.items() if not v})[:300])
    root = _cspack_copy()
    try:
        cp = root / _CSPACK_REL
        rid = "cs-auth-config-flag-false"
        if (cp / "rules-unwired" / f"{rid}.yml").is_file():
            _sh.move(str(cp / "rules-unwired" / f"{rid}.yml"), str(cp / "rules" / f"{rid}.yml"))
        got = _cssec_scan(m, sg, cp, "sgconfig.yml", cp / "samples" / "bad" / rid)
        check("★改壞★ 把一條資安規則搬進 rules/ → 接閘設定掃它的壞例有命中(S1 那條會紅)", bool(got) and {h[0] for h in got} == {rid}, str(got))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_csharp_rulepack_security_rules():
    """[S2] 停放設定掃資安壞例:12 條各自命中自己的壞例,檔名、處數、行號等於計劃預期值表(合計 40 處,沒有被別條命中);
    16 支不是 review-fp- 開頭的資安好例三級設定都 0 命中(含 FrameworkRejectsAnyOrigin.cs:AllowAnyOrigin 配 AllowCredentials 框架自己會擋,不抓);
    六支 review-fp- 好例各自只被所屬那條停放級規則命中(行號照表,合計 9 處);三級設定掃整個 samples/ 是接閘 3、覆核 0、停放 65 處(資安與地基 60 處,加指標規則 5 處)。
    翻紅釘:SGC-8 的正規式拿掉 (?s)(不認換行)→ 第 22、31 行不中、點名那條;SGC-10 拿掉「只認最外層呼叫」那個結構條件 →
    共用自檢照樣通過(它只要求至少命中一處)、這裡的逐行比對會紅。"""
    print("t_csharp_rulepack_security_rules")
    import shutil as _sh
    m = _ktpack()
    pack = _cspack_repo() / _CSPACK_REL
    plain = sorted(f for rid in _CSSEC_CODES for f in (pack / "samples" / "good" / rid).glob("*.cs") if not f.name.startswith(m.REVIEW_FP_PREFIX))
    fps = sorted(f.name for rid in _CSSEC_CODES for f in (pack / "samples" / "good" / rid).glob("*.cs") if f.name.startswith(m.REVIEW_FP_PREFIX))
    check(f"S2 前置:不是 review-fp- 開頭的資安好例有 {_CSSEC_PLAIN_GOOD} 支", len(plain) == _CSSEC_PLAIN_GOOD, str([f.name for f in plain]))
    check("S2 前置:已知誤報樣本就是預期值表那六支", fps == sorted(n for n, _l in _CSSEC_FP_HITS.values()), str(fps))
    cors_good = sorted(f.name for f in (pack / "samples" / "good" / "cs-auth-cors-any-origin-with-credentials").glob("*.cs"))
    check("S2 前置:SGC-10 的一般好例有 FrameworkRejectsAnyOrigin.cs 與 CorsNamedOrigins.cs", cors_good == ["CorsNamedOrigins.cs", "FrameworkRejectsAnyOrigin.cs"],
          str(cors_good))
    frame = pack / "samples" / "good" / "cs-auth-cors-any-origin-with-credentials" / "FrameworkRejectsAnyOrigin.cs"
    ftext = frame.read_text(encoding="utf-8") if frame.is_file() else ""
    check("S2 前置:FrameworkRejectsAnyOrigin.cs 寫的真的是 AllowAnyOrigin() 配 AllowCredentials()(不然「不抓它」那條沒有意義)",
          "AllowAnyOrigin()" in ftext and "AllowCredentials()" in ftext, ftext[:200])
    sg = _cssec_need_sg()
    probs = _cssec_hit_problems(m, sg, pack)
    check("S2 停放設定掃資安壞例與已知誤報樣本:檔名、處數、行號逐一等於預期值表(壞例 40 處、誤報樣本 9 處)", probs == [], str(probs)[:600])
    for cfg in _CSSEC_CFGS:
        got = {f.name: _cssec_scan(m, sg, pack, cfg, f) for f in plain}
        check(f"S2 {cfg} 掃 {_CSSEC_PLAIN_GOOD} 支一般資安好例各 0 命中(含 FrameworkRejectsAnyOrigin.cs)",
              bool(got) and all(v == [] for v in got.values()), str({k: v for k, v in got.items() if v != []})[:400])
    scans = {cfg: _cssec_scan(m, sg, pack, cfg, pack / "samples") for cfg in _CSSEC_CFGS}
    totals = {cfg: None if g is None else len(g) for cfg, g in scans.items()}
    check("S2 三級設定掃整個 samples/:接閘 3、覆核 0、停放 65 處", totals == _CSSEC_SAMPLE_TOTALS, str(totals))
    roots = [_cspack_copy() for _ in range(2)]
    try:
        ra, rb = (r / _CSPACK_REL for r in roots)
        cert = ra / "rules-unwired" / "cs-auth-cert-validation-disabled.yml"
        if cert.is_file():
            _ktpack_edit(cert, "regex: '(?s)ServerCertificateCustomValidationCallback", "regex: 'ServerCertificateCustomValidationCallback")
        pa = _cssec_hit_problems(m, sg, ra)
        check("★改壞★ SGC-8 的正規式拿掉 (?s) → 點名那條、命中只剩第 9、15 行",
              any(p.startswith("cs-auth-cert-validation-disabled: 壞例命中 {'CertValidationDisabled.cs': [9, 15]}") for p in pa), str(pa)[:400])
        cors = rb / "rules-unwired" / "cs-auth-cors-any-origin-with-credentials.yml"
        if cors.is_file():
            _ktpack_edit(cors, "  not: { inside: { kind: member_access_expression, not: { regex: '\\.\\s*Build$' } } }\n", "")
        code, out = _cspack_cli(roots[1], sg)
        pb = _cssec_hit_problems(m, sg, rb)
        check("★改壞★ SGC-10 拿掉「只認最外層呼叫」的結構條件 → 共用自檢照樣通過(rc0),逐行比對點名那條處數變了",
              code == 0 and "通過" in out and any(p.startswith("cs-auth-cors-any-origin-with-credentials: 壞例命中") for p in pb), f"rc={code} {pb}"[:500])
    finally:
        for x in roots:
            _sh.rmtree(x, ignore_errors=True)


def t_csharp_rulepack_security_toplevel_order():
    """[S3] cs-auth-useauthorization-without-prior-useauthentication 的順序判斷:最上層語句的檔案與一般方法,先 UseAuthentication() 再
    UseAuthorization() 都不命中;只有 UseAuthorization() 時各命中一次(最上層語句那一種 2026-12-05 修過誤報,所以兩種寫法都釘)。
    預期值:計劃預期值表 S3(真樣本:好例 Program.cs、Startup.cs 0 筆;壞例 Program.cs 第 4 行、Startup.cs 第 10 行;壞例各補一行
    app.UseAuthentication(); 之後 0 筆)。翻紅釘:規則拿掉 global_statement 那一支 → 最上層語句只有 UseAuthorization 那條紅;
    規則拿掉 not follows → 先呼叫過那兩條紅。"""
    print("t_csharp_rulepack_security_toplevel_order")
    m = _ktpack()
    rid = "cs-auth-useauthorization-without-prior-useauthentication"
    pack = _cspack_repo() / _CSPACK_REL
    check("S3 前置:這條規則在停放級", (pack / "rules-unwired" / f"{rid}.yml").is_file(), "")
    sg = _cssec_need_sg()
    cfg = "sgconfig-unwired.yml"
    top_ok = "var app = builder.Build();\napp.UseRouting();\napp.UseAuthentication();\napp.UseAuthorization();\napp.Run();\n"
    top_bad = "var app = builder.Build();\napp.UseRouting();\napp.UseAuthorization();\napp.Run();\n"
    wrap = "public class Startup\n{{\n    public void Configure(IApplicationBuilder app)\n    {{\n{body}    }}\n}}\n"
    meth_ok = wrap.format(body="        app.UseRouting();\n        app.UseAuthentication();\n        app.UseAuthorization();\n")
    meth_bad = wrap.format(body="        app.UseRouting();\n        app.UseAuthorization();\n")
    check("S3 最上層語句:先 UseAuthentication 再 UseAuthorization → 不命中", _cspack_lines(m, sg, cfg, top_ok, rule=rid, name="Program.cs") == [], "")
    check("S3 最上層語句:只有 UseAuthorization → 命中一次(第 3 行)", _cspack_lines(m, sg, cfg, top_bad, rule=rid, name="Program.cs") == [3],
          str(_cspack_lines(m, sg, cfg, top_bad, rule=rid, name="Program.cs")))
    check("S3 一般方法:先 UseAuthentication 再 UseAuthorization → 不命中", _cspack_lines(m, sg, cfg, meth_ok, rule=rid) == [], "")
    check("S3 一般方法:只有 UseAuthorization → 命中一次(第 6 行)", _cspack_lines(m, sg, cfg, meth_bad, rule=rid) == [6],
          str(_cspack_lines(m, sg, cfg, meth_bad, rule=rid)))
    good = {n: _cssec_scan(m, sg, pack, cfg, pack / "samples" / "good" / rid / n) for n in ("Program.cs", "Startup.cs")}
    check("S3 真好例 Program.cs(最上層語句)與 Startup.cs → 0 筆", good == {"Program.cs": [], "Startup.cs": []}, str(good))
    bad = {n: _cssec_scan(m, sg, pack, cfg, pack / "samples" / "bad" / rid / n) for n in ("Program.cs", "Startup.cs")}
    check("S3 真壞例各 1 筆:Program.cs 第 4 行、Startup.cs 第 10 行",
          bad == {"Program.cs": [(rid, "Program.cs", 4)], "Startup.cs": [(rid, "Startup.cs", 10)]}, str(bad))
    for name, anchor in (("Program.cs", "app.UseRouting();\n"), ("Startup.cs", "        app.UseRouting();\n")):
        f = pack / "samples" / "bad" / rid / name
        src = f.read_text(encoding="utf-8") if f.is_file() else ""
        fixed = src.replace(anchor, anchor + anchor.replace("UseRouting", "UseAuthentication"), 1)
        check(f"S3 壞例 {name} 補一行 app.UseAuthentication(); → 0 筆", anchor in src and _cspack_lines(m, sg, cfg, fixed, rule=rid, name=name) == [],
              str(_cspack_lines(m, sg, cfg, fixed, rule=rid, name=name)))


def t_alert_pack_skill_given_twice():
    """--alert-pack 的 --skill 給兩次:規則標註散在兩支技能文件時合起來比;其中一支不在 → 只報那支不在,不把寫在它裡面的規則報成沒標註。
    出處:2026-12-23 C# 慣例拆附檔,11 條資安規則的標註搬走,只讀入口頁的自檢全報成沒寫。其他參數照舊只能給一次。
    翻紅釘:只讀第一支 → 兩支合比那條紅;少一支照比 → 「只報不在」那條紅;放寬到全部參數 → --catalog 給兩次那條紅。"""
    print("t_alert_pack_skill_given_twice")
    import shutil as _sh
    m = _ktpack()
    base = ["--alert-pack", "--rules", str(_cspack_repo() / _CSPACK_REL), "--id-prefix", "cs-"]
    vals, why = m._alert_args([*base, "--skill", "a.md", "--skill", "b.md"])
    check("--skill 給兩次 → 兩支都收", why is None and vals["--skill"] == ["a.md", "b.md"], str(why or vals))
    check("--skill 沒給 → 不比那一邊", m._alert_args(base)[0]["--skill"] is None, str(m._alert_args(base)))
    why = m._alert_args([*base, "--catalog", "a.md", "--catalog", "b.md", "--catalog-section", "x"])[1]
    check("--catalog 給兩次 → 照舊擋", why == "--catalog 只能給一次", str(why))
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    root = _cspack_copy()
    try:
        tag = "`cs-task-result`(型錄代號 SGC-3)"
        skill, extra = root / _CSSKILL_REL, root / "extra.md"
        text = skill.read_text(encoding="utf-8")
        check("前置:入口頁有那條標註", text.count(tag) == 1, str(text.count(tag)))
        skill.write_text(text.replace(tag, "`cs-task-result`"), encoding="utf-8")
        extra.write_text(tag + "\n", encoding="utf-8")
        code, o = _cspack_cli(root, sg, "--skill", str(extra))
        check("標註在第二支 → 通過", code == 0 and "通過" in o, f"rc={code} {o[:400]}")
        extra.unlink()
        code, o = _cspack_cli(root, sg, "--skill", str(extra))
        check("第二支不在 → rc1、只報它不在", code == 1 and "<skill>: 技能文件不在" in o and "沒有「`cs-" not in o, f"rc={code} {o[:400]}")
    finally:
        _sh.rmtree(root, ignore_errors=True)


def _cssec_strip_auth(root):
    """把複本裡第一批資安規則整批拿掉(規則檔、樣本、型錄列、技能文件小節)→ 回到「加入前」的規則包,拿來對「停放級多 11 條」。"""
    import re as _re
    import shutil as _sh
    cp = root / _CSPACK_REL
    for f in (cp / "rules-unwired").glob(_CSSEC_PREFIX + "*.yml"):
        f.unlink()
    for kind in ("bad", "good"):
        for d in (cp / "samples" / kind).glob(_CSSEC_PREFIX + "*"):
            _sh.rmtree(d)
    cat = (root / _CSCAT_REL).read_text(encoding="utf-8")
    (root / _CSCAT_REL).write_text("".join(ln for ln in cat.splitlines(keepends=True) if not _re.match(r"\| SGC-\d+ \| `cs-auth-", ln)), encoding="utf-8")
    (root / _CSSKILL_SEC_REL).write_text("", encoding="utf-8")   # 資安規則的標註整份都在這支附檔


def t_csharp_rulepack_security_selfcheck():
    """[S4] 加了第一批資安規則的規則包跑共用自檢(--fp-must-hit --require-ignores):結束碼 0、印「告警規則包自檢通過:17 條規則(接閘 1、覆核 0、停放 16)」;
    把複本的資安規則整批拿掉(加入前的樣子)再跑是「5 條規則、停放 4」,所以停放級多的正好是 11 條。六種改壞各以 1 結束並點名那條規則
    (訊息照計劃預期值表 S4 的 M1、M2、M6、M7、M9、M10 實跑原文)。
    翻紅釘:自檢不查型錄列 → M1 紅;不查 ignores → M2 紅;不查分號 → M6 紅;不查字數 → M7 紅;不查缺壞例 → M9 紅;好例跨規則不查 → M10 紅。"""
    print("t_csharp_rulepack_security_selfcheck")
    import shutil as _sh
    sg = _cssec_need_sg()
    code, out = _cspack_cli(_cspack_repo(), sg)
    check("S4 真規則包共用自檢 rc0,最後一行是「告警規則包自檢通過:17 條規則(接閘 1、覆核 0、停放 16)」",
          code == 0 and out.strip().splitlines()[-1:] == ["告警規則包自檢通過:17 條規則(接閘 1、覆核 0、停放 16)"], f"rc={code} {out[-500:]}")
    roots = [_cspack_copy() for _ in range(7)]
    try:
        r0, r1, r2, r6, r7, r9, r10 = roots
        _cssec_strip_auth(r0)
        code, out0 = _cspack_cli(r0, sg)
        check("S4 拿掉資安規則的複本(加入前)印「5 條規則(接閘 1、覆核 0、停放 4)」→ 停放級多的正好 11 條",
              code == 0 and out0.strip().splitlines()[-1:] == ["告警規則包自檢通過:5 條規則(接閘 1、覆核 0、停放 4)"], f"rc={code} {out0[-400:]}")
        cat = (r1 / _CSCAT_REL).read_text(encoding="utf-8")
        cut = "".join(ln for ln in cat.splitlines(keepends=True) if not ln.startswith("| SGC-7 |"))
        (r1 / _CSCAT_REL).write_text(cut, encoding="utf-8")
        code, o1 = _cspack_cli(r1, sg)
        check("★改壞★M1 型錄拿掉 SGC-7 那一列 → rc1、點名規則與代號", cut != cat and code == 1
              and "cs-auth-config-flag-false: 型錄〈告警型錄〉沒有 SGC-7 這一列" in o1 and "通過" not in o1, f"rc={code} {o1[:400]}")
        flag = r2 / _CSPACK_REL / "rules-unwired" / "cs-auth-config-flag-false.yml"
        _ktpack_edit(flag, '"**/*.g.i.cs", ', "")
        code, o2 = _cspack_cli(r2, sg)
        check("★改壞★M2 規則少一項 ignores → rc1、點名規則與缺的那一項", code == 1
              and any(ln.startswith("cs-auth-config-flag-false: ") and "規則層 ignores 缺:**/*.g.i.cs" in ln for ln in o2.splitlines()), f"rc={code} {o2[:400]}")
        http = "cs-auth-http-endpoint-literal"
        _ktpack_edit(r6 / _CSPACK_REL / "rules-unwired" / f"{http}.yml", "傳輸內容會被竊聽;改用 https", "傳輸內容會被竊聽,改用 https")
        code, o6 = _cspack_cli(r6, sg)
        check("★改壞★M6 訊息的半形分號換成逗號 → rc1、點名規則", code == 1 and f"{http}: message 要有分號,並寫「改用」或「改成」" in o6, f"rc={code} {o6[:400]}")
        f7 = r7 / _CSPACK_REL / "rules-unwired" / f"{http}.yml"
        msg = next(ln for ln in f7.read_text(encoding="utf-8").splitlines() if ln.startswith("message: "))
        body = msg[len('message: "'):-1]
        _ktpack_edit(f7, msg, 'message: "' + body + "長" * (140 - len(body)) + '"')
        code, o7 = _cspack_cli(r7, sg)
        check("★改壞★M7 訊息加長到 140 字 → rc1、點名規則與字數", code == 1 and f"{http}: message 140 字,超過 120" in o7, f"rc={code} {o7[:400]}")
        _sh.rmtree(r9 / _CSPACK_REL / "samples" / "bad" / "cs-auth-open-redirect-nonliteral")
        code, o9 = _cspack_cli(r9, sg)
        check("★改壞★M9 刪掉一條規則的壞例目錄 → rc1、點名規則與目錄", code == 1
              and "cs-auth-open-redirect-nonliteral: 缺壞例樣本 samples/bad/cs-auth-open-redirect-nonliteral" in o9, f"rc={code} {o9[:400]}")
        mini = "cs-auth-minimal-endpoint-without-authorization"
        gd = r10 / _CSPACK_REL / "samples" / "good" / mini
        (gd / "review-fp-GroupAuthorized.cs").rename(gd / "GroupAuthorized.cs")
        code, o10 = _cspack_cli(r10, sg)
        want10 = [f"{mini}: 好例 GroupAuthorized.cs 第 {n} 行被 {mini} 命中(sgconfig-unwired.yml)" for n in (8, 9)]
        check("★改壞★M10 已知誤報樣本改名成一般好例 → rc1、點名規則、檔、第 8 與 9 行、哪一份設定",
              code == 1 and all(w in o10.splitlines() for w in want10), f"rc={code} {o10[:500]}")
    finally:
        for x in roots:
            _sh.rmtree(x, ignore_errors=True)


def _cssec_reserved_problems(messages, catalog):
    """[S5][S22] 保留代號(_CSSEC_RESERVED)不准出現在:規則訊息、型錄〈告警型錄〉的表列、〈資安涵蓋〉節 → 問題清單。
    messages 是 {規則 id: 訊息};catalog 是型錄全文。比的是整個代號(SGC-9 不會撞到 SGC-90)。"""
    import re as _re
    m = _ktpack()
    probs = []

    def used(text):
        return [c for c in _CSSEC_RESERVED if _re.search(_re.escape(c) + r"(?!\d)", text)]

    for rid, msg in messages.items():
        probs += [f"{rid}: 訊息用了保留代號 {c}" for c in used(msg)]
    alert = m._section(catalog, "告警型錄") or ""
    for ln in alert.splitlines():
        if ln.startswith("| SGC-"):
            probs += [f"〈告警型錄〉表列出現保留代號 {c}:{ln[:60]}" for c in used(ln)]
    probs += [f"〈資安涵蓋〉節出現保留代號 {c}" for c in used(m._section(catalog, "資安涵蓋") or "")]
    return probs


def t_csharp_rulepack_security_levels():
    """[S5] 列舉規則包:cs-auth- 規則恰好 12 條、全部在 rules-unwired/,rules/ 與 rules-review/ 沒有任何 cs-auth- 規則檔(.yml 與 .yaml 都算),
    rules-review/.gitkeep 還在;清單型那一條嚴重度 info、其餘 11 條 warning;代號集合恰好是附錄 B 的 SGC-6、7、8、10、11、12、13、14、15、17、18 加 SGC-26;
    保留代號常數裡每一個都不出現在規則訊息、〈告警型錄〉表列、〈資安涵蓋〉節。預期值:計劃範圍 2 與附錄 B,不從規則檔反推。
    翻紅釘:一條規則搬進 rules/ → 分級那條紅;清單型改成 warning → 嚴重度那條紅;一條的代號連同型錄改成 SGC-9(三邊一致、共用自檢看不出來)→ 保留代號那條紅。
    ★升級一條規則時這支會紅,是預期的★:把「全部在 rules-unwired/」改成明列每條的級別(計劃附錄 G)。"""
    print("t_csharp_rulepack_security_levels")
    m = _ktpack()
    pack = _cspack_repo() / _CSPACK_REL
    rules = [r for r in m.alert_load_rules(pack) if r["id"].startswith(_CSSEC_PREFIX)]
    check("S5 cs-auth- 規則恰好 12 條、id 就是附錄 B 那 11 個加 cs-auth-unsigned-token-accepted", sorted(r["id"] for r in rules) == sorted(_CSSEC_CODES), str(sorted(r["id"] for r in rules)))
    check("S5 12 條全部在 rules-unwired/", bool(rules) and {r["dir"] for r in rules} == {"rules-unwired"}, str({r["id"]: r["dir"] for r in rules if r["dir"] != "rules-unwired"}))
    stray = sorted(str(f.relative_to(pack)) for lvl in ("rules", "rules-review") for f in (pack / lvl).rglob("*") if f.name.startswith(_CSSEC_PREFIX))
    check("S5 rules/ 與 rules-review/ 沒有任何 cs-auth- 開頭的檔", stray == [], str(stray))
    check("S5 rules-review/.gitkeep 還在", (pack / "rules-review" / ".gitkeep").is_file(), "")
    sev = {r["id"]: r["severity"] for r in rules}
    check("S5 清單型那一條嚴重度是 info、其餘 11 條是 warning",
          sev == {rid: ("info" if rid == _CSSEC_LIST_RULE else "warning") for rid in _CSSEC_CODES}, str(sev))
    codes = {r["id"]: m.alert_rule_code(r, "SGC-") for r in rules}
    check("S5 每條規則訊息開頭的代號等於附錄 B(SGC-6、7、8、10、11、12、13、14、15、17、18)加 SGC-26", codes == _CSSEC_CODES, str(codes))
    cat = (_cspack_repo() / _CSCAT_REL).read_text(encoding="utf-8")
    msgs = {r["id"]: r["message"] for r in m.alert_load_rules(pack)}
    check("S5 前置:型錄有〈資安涵蓋〉節(保留代號那條才比得到它)", m._section(cat, "資安涵蓋") is not None, "")
    got = _cssec_reserved_problems(msgs, cat)
    check("S5 保留代號(SGC-9、16、19 到 25)不出現在規則訊息、〈告警型錄〉表列、〈資安涵蓋〉節", got == [], str(got)[:400])
    bad_msgs = {**msgs, "cs-auth-config-flag-false": msgs.get("cs-auth-config-flag-false", "[SGC-7]x").replace("[SGC-7]", "[SGC-9]")}
    bad_cat = cat.replace("| SGC-7 | `cs-auth-config-flag-false`", "| SGC-9 | `cs-auth-config-flag-false`")
    got = _cssec_reserved_problems(bad_msgs, bad_cat)
    check("★改壞★ 一條規則的代號連同型錄那一列改成保留的 SGC-9 → 訊息與表列各報一筆、點名 SGC-9",
          len(got) == 2 and all("SGC-9" in p for p in got) and any(p.startswith("cs-auth-config-flag-false: 訊息") for p in got), str(got))
    got = _cssec_reserved_problems(msgs, cat.replace("\n### 沒檢查的", "\n(SGC-16 之後補)\n\n### 沒檢查的"))
    check("★改壞★ 〈資安涵蓋〉節提到保留代號 SGC-16 → 報一筆", got == ["〈資安涵蓋〉節出現保留代號 SGC-16"], str(got))
    check("★對照★ SGC-90 這種更長的代號不算撞到 SGC-9", _cssec_reserved_problems({"cs-x": "[SGC-90]x"}, "") == [], "")


def _cssec_skill_rule_note_problems(skill, auth, wired, caps):
    """[S7] 技能文件講資安自寫規則的字 → 問題清單。auth = {cs-auth- 規則 id: (級別目錄, 代號)}(來自規則檔);wired = rules/ 底下實際的規則 id;
    caps = (單檔行數上限, 單檔位元組上限)(來自 scripts/lumos 的預設值)。數字與 id 都拿規則檔與程式來對,不照文件自己寫的。"""
    import re as _re
    probs = []
    for rid, (_d, code) in auth.items():
        tag = f"`{rid}`(型錄代號 {code})"
        if skill.count(tag) != 1:
            probs.append(f"{rid}: 標註「{tag}」在整份技能文件出現 {skill.count(tag)} 次,應恰好 1 次")
    sec = _cssec_md_section(skill, "### 資安自寫規則")
    if sec is None:
        return [*probs, "技能文件沒有〈資安自寫規則〉小節(三級標題)"]
    units = _cssec_units(sec)
    if not any("真正會擋" in u and "分析器" in u for u in units):
        probs.append("〈資安自寫規則〉沒寫明真正會擋的是分析器")
    if not any("關簽章驗證" in u and "沒有會擋的機檢" in u for u in units):
        probs.append("〈資安自寫規則〉沒寫明關簽章驗證沒有會擋的機檢")
    if auth and all(d == "rules-unwired" for d, _c in auth.values()) and not any("全部在停放級" in u and "不會載到" in u for u in units):
        probs.append("cs-auth- 規則全在 rules-unwired/,〈資安自寫規則〉卻沒寫明全部在停放級、照範本宣告時不會載到")
    nums = [("「N 條資安規則」", int(x)) for x in _re.findall(r"(\d+) 條(?:自寫的)?資安規則", skill)]
    nums += [("〈資安自寫規則〉的「這 N 條」", int(x)) for x in _re.findall(r"這 (\d+) 條", sec)]
    if not nums:
        probs.append("技能文件找不到「N 條資安規則」「這 N 條」這類數字(條數沒寫,或寫法改了、這道檢查要跟著改)")
    probs += [f"技能文件{what}寫 {v},實際的 cs-auth- 規則檔是 {len(auth)} 支" for what, v in nums if v != len(auth)]
    stop = _cssec_md_section(skill, "### 回合結束檢查") or ""
    need = ("大小上限", "檔太大沒被檢查", "產生碼", f"{caps[0]} 行", f"{caps[1]} 位元組", "在看檔名之前")
    if not any(all(k in ln for k in need) for ln in stop.splitlines()):
        probs.append("〈回合結束檢查〉沒寫明超過大小上限的檔會先被「檔太大沒被檢查」擋下、產生碼檔名也一樣(同一條要有:" + "、".join(need) + ")")
    line = next((ln for ln in stop.splitlines() if "接閘級目前只有" in ln), None)
    if line is None:
        probs.append("〈回合結束檢查〉找不到「接閘級目前只有」那一句")
    else:
        named = set(_re.findall(r"`(cs-[a-z0-9-]+)`", _re.split(r":", line.split("接閘級目前只有", 1)[1], maxsplit=1)[0]))
        if named != set(wired):
            probs.append(f"〈回合結束檢查〉「接閘級目前只有」那一句列的是 {sorted(named)},rules/ 底下實際是 {sorted(wired)}(少列:"
                         f"{sorted(set(wired) - named)};多列:{sorted(named - set(wired))})")
    return probs


def t_csharp_skill_security_rules_notes():
    """[S7] csharp-idioms 技能文件:每條 cs-auth- 規則的「`規則 id`(型錄代號 SGC-n)」標註整份恰好一次;〈資安自寫規則〉寫明真正會擋的是分析器、
    關簽章驗證沒有會擋的機檢、(全部在停放級時)全部停放不會載到;「N 條資安規則」「這 N 條」的數字等於 cs-auth- 規則檔數;〈回合結束檢查〉寫明
    超過大小上限的檔先被擋(數字等於程式預設的 60000 行、5000000 位元組)、產生碼檔名也一樣;「接閘級目前只有」那一句列的 id 等於 rules/ 底下實際的規則檔。
    預期值:規則檔清單、scripts/lumos 的 _LINT_NEW_DEFAULTS、計劃預期值表 S7 的四種改壞。
    翻紅釘:撤一條規則而文件的「12 條」不改 → 點名寫 12、實際 11;拿掉超大檔那一句 → 紅;把一條資安規則搬進 rules/ 而那一句不改 → 點名少列哪一條。"""
    print("t_csharp_skill_security_rules_notes")
    m = _ktpack()
    pack = _cspack_repo() / _CSPACK_REL
    skill = _skill_doc_text(_cspack_repo(), _CSSKILL_REL)
    auth = _cssec_auth_rules(m, pack)
    wired = {r["id"] for r in m.alert_load_rules(pack) if r["dir"] == "rules"}
    dflt = _lng_module()._LINT_NEW_DEFAULTS
    caps = (dflt["max_file_lines"], dflt["max_file_bytes"])
    check("S7 前置:規則包有 12 條 cs-auth- 規則、程式的單檔上限是 60000 行與 5000000 位元組(計劃寫的數字)",
          len(auth) == 12 and caps == (60000, 5000000), f"{len(auth)} {caps}")
    got = _cssec_skill_rule_note_problems(skill, auth, wired, caps)
    check("S7 真技能文件 0 個問題", got == [], str(got)[:600])
    check("S7 小節不寫 sgconfig-unwired.yml 這個檔名(計劃範圍 2;範圍 9 的負向斷言會查)",
          "sgconfig-unwired.yml" not in (_cssec_md_section(skill, "### 資安自寫規則") or "sgconfig-unwired.yml"), "")
    less = {k: v for k, v in auth.items() if k != "cs-auth-cert-validation-disabled"}
    cut = skill.replace("`cs-auth-cert-validation-disabled`(型錄代號 SGC-8);", "")
    got = _cssec_skill_rule_note_problems(cut, less, wired, caps)
    check("★改壞★ 撤掉 SGC-8(規則與標註)而「12 條」不改 → 每一處數字都點名寫 12、實際 11",
          len(got) >= 2 and all("寫 12,實際的 cs-auth- 規則檔是 11 支" in p for p in got), str(got)[:500])
    over = next((ln for ln in skill.splitlines() if "檔太大沒被檢查" in ln), "")
    got = _cssec_skill_rule_note_problems(skill.replace("檔太大沒被檢查", "檔太大"), auth, wired, caps)
    check("★改壞★ 〈回合結束檢查〉沒寫超過大小上限的檔會先被擋 → 只報那一條", bool(over) and len(got) == 1 and "大小上限" in got[0], str(got)[:400])
    got = _cssec_skill_rule_note_problems(skill.replace(f"{caps[0]} 行", "6000 行"), auth, wired, caps)
    check("★改壞★ 文件寫的行數上限跟程式預設不同 → 報那一條", len(got) == 1 and "大小上限" in got[0], str(got)[:400])
    got = _cssec_skill_rule_note_problems(skill, auth, wired | {"cs-auth-config-flag-false"}, caps)
    check("★改壞★ 一條資安規則搬進 rules/ 而「接閘級目前只有」那一句不改 → 點名少列的那一條",
          len(got) == 1 and "接閘級目前只有" in got[0] and "少列:['cs-auth-config-flag-false']" in got[0], str(got)[:400])
    moved = {**auth, "cs-auth-config-flag-false": ("rules", "SGC-7")}
    got = _cssec_skill_rule_note_problems(skill.replace("全部在停放級", "多半在停放級"), moved, wired | {"cs-auth-config-flag-false"}, caps)
    check("★對照★ 有規則升級之後不再要求「全部在停放級」字樣(計劃附錄 G:升級那次改字不會被這條擋)", not any("全部在停放級" in p for p in got), str(got)[:300])
    got = _cssec_skill_rule_note_problems(skill.replace("全部在停放級", "多半在停放級"), auth, wired, caps)
    check("★改壞★ 全部都還在停放級、文件卻拿掉「全部在停放級」→ 報那一條", len(got) == 1 and "全部在停放級" in got[0], str(got)[:300])
    for key, what in (("沒有會擋的機檢", "關簽章驗證沒有會擋的機檢"), ("真正會擋", "真正會擋的是分析器")):
        got = _cssec_skill_rule_note_problems(skill.replace(key, "…"), auth, wired, caps)
        check(f"★改壞★ 拿掉「{what}」那句的關鍵字 → 報那一條", len(got) == 1 and what in got[0], str(got)[:300])
    dup = skill.replace("`cs-auth-open-redirect-nonliteral`(型錄代號 SGC-18)", "`cs-auth-open-redirect-nonliteral`(型錄代號 SGC-18)" * 2, 1)
    got = _cssec_skill_rule_note_problems(dup, auth, wired, caps)
    check("★改壞★ 一條規則的標註寫兩次 → 點名那條出現 2 次", len(got) == 1 and got[0].startswith("cs-auth-open-redirect-nonliteral: ") and "2 次" in got[0], str(got)[:300])


_CSSEC_WIRING_NEED = (
    ("開 AnalysisModeSecurity", ("<AnalysisModeSecurity>All</AnalysisModeSecurity>",)),
    ("CA5404 管的四個屬性", ("CA5404", "`RequireExpirationTime`", "`ValidateAudience`", "`ValidateIssuer`", "`ValidateLifetime`")),
    ("CA5404 不管簽章", ("`RequireSignedTokens`", "`ValidateIssuerSigningKey`", "沒有任何分析器告警")),
    ("首次開分析器要單獨提交", ("只改專案檔", "單獨提交")),
    ("同一批改動關規則或拿掉分析器時閘不擋也不提醒", ("`NoWarn`", "拿掉分析器", "不擋", "沒有提醒")),
    ("建置逾時算沒檢查到並點名 lint_new.budget_sec", ("逾時", "`lint_new.budget_sec`", "沒檢查到")),
)


def _cssec_skill_wiring_problems(skill):
    """[S8] 技能文件〈資安分析器配方〉小節 → 問題清單。每一項要求的幾個詞要落在同一條(同一行),免得各自散在不相干的句子裡。"""
    import re as _re
    gate = _cssec_md_section(skill, "## 檢查閘接法")
    home = _cssec_md_section(skill, "## 資安檢查怎麼接")   # 在資安附檔;預算倍數那條留在入口檔的〈檢查閘接法〉
    sec = _cssec_md_section(skill, "### 資安分析器配方")
    if gate is None:
        return ["技能文件沒有〈檢查閘接法〉一節"]
    if home is None or sec is None or sec not in home:
        return ["技能文件〈資安檢查怎麼接〉底下沒有〈資安分析器配方〉小節(三級標題)"]
    probs = []
    if "### 資安自寫規則" in home and home.index("### 資安分析器配方") > home.index("### 資安自寫規則"):
        probs.append("〈資安分析器配方〉要放在〈資安自寫規則〉之前")
    lines = sec.splitlines()
    for what, keys in _CSSEC_WIRING_NEED:
        if not any(all(k in ln for k in keys) for ln in lines):
            probs.append(f"〈資安分析器配方〉沒寫明{what}(同一條要有:{'、'.join(keys)})")
    if _re.search(r"SGC-\d", sec):
        probs.append("〈資安分析器配方〉不提自寫規則的代號(沒標是哪條規則的 SGC-數字共用自檢會報)")
    if _re.search(r"[一二兩三四五六七八九十\d]+倍", sec):
        probs.append("〈資安分析器配方〉不另寫預算倍數(指到〈檢查閘接法〉既有的〈時間預算〉那一條)")
    times = set(_re.findall(r"[一二兩三四五六七八九十\d]+倍", gate + home))
    if times != {"三倍"}:
        probs.append(f"〈檢查閘接法〉與〈資安檢查怎麼接〉合起來只留一種預算倍數(三倍),現在有 {sorted(times)}")
    return probs


def t_csharp_skill_security_wiring_notes():
    """[S8] csharp-idioms〈資安分析器配方〉小節(資安附檔〈資安檢查怎麼接〉底下、〈資安自寫規則〉之前)寫明:CA5404 只管四個屬性、不管簽章;首次開分析器那一筆只改專案檔、
    單獨提交;同一批改動加 NoWarn 或拿掉分析器時閘不擋也沒有提醒;建置逾時算沒檢查到並點名 lint_new.budget_sec。小節不寫 SGC 代號、不另寫預算倍數
    (整節只留既有的「三倍」)。預期值:計劃範圍 1 與預期值表 S8。翻紅釘:六項各拿掉關鍵字一次 → 各報自己那一項。"""
    print("t_csharp_skill_security_wiring_notes")
    skill = _skill_doc_text(_cspack_repo(), _CSSKILL_REL)
    got = _cssec_skill_wiring_problems(skill)
    check("S8 真技能文件 0 個問題", got == [], str(got)[:600])
    sec = _cssec_md_section(skill, "### 資安分析器配方") or ""
    root = _cspack_repo()
    told = {f: [ln for ln in (root / f).read_text(encoding="utf-8").splitlines() if "SonarAnalyzer.CSharp" in ln] for f in (
        "skills/csharp-idioms/security.md", "skills/csharp-idioms/analyzer-recipe.md", "skills/csharp-idioms/checks-catalog.md",
        "docs/lumos-toolchain-knowledge/Systems/linter精選目錄.md")}
    bad_lines = [f"{f}:{ln[:60]}" for f, lns in told.items() for ln in lns if "不要用" not in ln]
    check("S8 四處文件提到 SonarAnalyzer.CSharp 的每一行都寫不要用", all(told.values()) and bad_lines == [], str(bad_lines or told)[:600])
    check("S8 小節講明 Sonar 為什麼不要用(授權);SecurityCodeScan 註明不建議並寫理由(四年沒有發版)", any("SonarAnalyzer.CSharp" in ln and "授權" in ln for ln in sec.splitlines())
          and any("SecurityCodeScan" in ln and "不建議" in ln and "沒有發版" in ln for ln in sec.splitlines()), "")
    check("S8 小節給 lint-project.json 的宣告(dotnet-sarif 轉接指令)", "{LUMOS} dotnet-sarif --project" in sec and "{LINT_SARIF_DIR}" in sec, "")
    for (what, _keys), cut in zip(_CSSEC_WIRING_NEED, ("AnalysisModeSecurity>All<", "`ValidateAudience`", "沒有任何分析器告警", "單獨提交", "沒有提醒",
                                                    "`lint_new.budget_sec`")):
        bad = skill.replace(sec, sec.replace(cut, "…"))
        got = _cssec_skill_wiring_problems(bad)
        check(f"★改壞★ 小節拿掉「{cut}」→ 只報「{what}」那一項", cut in sec and len(got) == 1 and what in got[0], str(got)[:300])
    got = _cssec_skill_wiring_problems(skill.replace(sec, sec + "\n- 另見 SGC-7。\n"))
    check("★改壞★ 小節多寫一個 SGC 代號 → 報", len(got) == 1 and "SGC" in got[0], str(got)[:300])
    got = _cssec_skill_wiring_problems(skill.replace(sec, sec + "\n- 總預算抓兩倍再加還原套件的時間。\n"))
    check("★改壞★ 小節另寫一種倍數(兩倍)→ 報兩條(小節不另寫、整節只留三倍)", len(got) == 2 and all("倍" in p for p in got), str(got)[:300])
    got = _cssec_skill_wiring_problems(skill.replace("### 資安分析器配方", "### 資安配方"))
    check("★改壞★ 小節標題改掉 → 報找不到小節", len(got) == 1 and "沒有〈資安分析器配方〉小節" in got[0], str(got)[:300])


_CSSEC_COVER_COLS = ("錯法", "誰抓", "級別", "出處", "實測狀態")
_CSSEC_COVER_ROW_RE = r"^\| (?!錯法 \|)[^-|\s]"
_CSSEC_ANALYZER_RE = r"(?<![A-Za-z0-9-])(?:CA\d{4}|ASP\d{4}|S\d{4})(?!\d)"
_CSSEC_ANALYZER_MARK_RE = r":(?:抓|不管|可能,沒實跑)"


def _cssec_cover_problems(cat, codes):
    """[S15] 型錄〈資安涵蓋〉節對規則檔與〈告警型錄〉→ 問題清單。codes = {規則 id: 代號}(規則包全部規則,來自規則檔)。
    讀表走共用自檢的 section_table(欄位數不對的列它會報)。"""
    import re as _re
    m = _ktpack()
    hdr, rows, tprobs = m.section_table(cat, "資安涵蓋", _CSSEC_COVER_ROW_RE, _CSSEC_COVER_COLS, "資安涵蓋", "<資安涵蓋>")
    if hdr is None:
        return [f"{a}: {b}" for a, b in tprobs]
    probs = [f"{a[:20]}: {b}" for a, b in tprobs]
    ahdr, arows, _ap = m.section_table(cat, "告警型錄", r"^\|\s*SGC-\d+\s*\|", ("代號", "規則 id", "級別"), "告警型錄", "<告警型錄>")
    level_of = {c[ahdr["規則 id"]].strip("`"): c[ahdr["級別"]] for _k, c in arows} if ahdr else {}
    who_i, lvl_i = hdr["誰抓"], hdr["級別"]
    if not rows:
        probs.append("〈資安涵蓋〉的表一列都沒有")
    for rid, code in codes.items():
        if not rid.startswith(_CSSEC_PREFIX):
            continue
        mine = [c for _k, c in rows if f"`{rid}`" in c[who_i]]
        if not mine:
            probs.append(f"{rid}: 〈資安涵蓋〉沒有任何一列引到它")
        for c in mine:
            if f"{code}(`{rid}`)" not in c[who_i]:
                probs.append(f"{rid}: 「{c[0][:24]}」那一列的代號跟規則檔的 {code} 對不上:{c[who_i][:80]}")
            said = {x for x in _CSPACK_LEVEL_NAMES.values() if x in c[lvl_i]}
            if said != {level_of.get(rid)}:
                probs.append(f"{rid}: 「{c[0][:24]}」那一列的級別寫 {sorted(said)},〈告警型錄〉那一列是 {level_of.get(rid)}")
    sec = m._section(cat, "資安涵蓋")
    for code, rid in _re.findall(r"(SGC-\d+)[((]`(cs-[a-z0-9-]+)`[))]", sec):
        if codes.get(rid) != code and rid in codes and not any(f"{rid}: " in p and "對不上" in p for p in probs):
            probs.append(f"{rid}: 〈資安涵蓋〉寫的代號 {code} 跟規則檔的 {codes[rid]} 對不上")
    probs += [f"〈資安涵蓋〉提到規則檔沒有的規則 id `{rid}`" for rid in sorted(set(_re.findall(r"`(cs-auth-[a-z0-9-]+)`", sec)) - set(codes))]
    probs += [f"〈資安涵蓋〉提到規則檔沒有的代號 {c}" for c in sorted(set(_re.findall(r"SGC-\d+", sec)) - set(codes.values()))]
    for _k, c in rows:
        for col in ("出處", "實測狀態"):
            if not c[hdr[col]].strip():
                probs.append(f"「{c[0][:24]}」那一列的{col}欄是空的")
        for part in c[who_i].split(";"):
            if _re.search(_CSSEC_ANALYZER_RE, part) and not _re.search(_CSSEC_ANALYZER_MARK_RE, part):
                probs.append(f"「{c[0][:24]}」那一列「誰抓」欄寫了分析器代號卻沒有「:抓」「:不管」「:可能,沒實跑」其中一種:{part.strip()[:60]}")
    routing = [c for _k, c in rows if "UseRouting" in c[0] and "UseAuthorization" in c[0]]
    if not routing:
        probs.append("〈資安涵蓋〉沒有講「排在 `UseRouting` 前面的 `UseAuthorization`」的那一列")
    for c in routing:
        if "ASP0001" not in c[who_i] or "SGC-" in c[who_i] or "cs-" in c[who_i]:
            probs.append(f"「{c[0][:24]}」那一列要指分析器 ASP0001、不指任何自寫規則:{c[who_i][:80]}")
    intro = sec.split("\n| ", 1)[0]
    if "〈告警型錄〉" not in intro:
        probs.append("〈資安涵蓋〉節首段沒有指到〈告警型錄〉")
    aintro = (m._section(cat, "告警型錄") or "").split("\n| ", 1)[0]
    if "〈資安涵蓋〉" not in aintro:
        probs.append("〈告警型錄〉節首段沒有指到〈資安涵蓋〉")
    return probs


def t_csharp_security_catalog_covers_rules():
    """[S15] checks-catalog.md〈資安涵蓋〉節:每條 cs-auth- 規則至少一列引到它,那一列寫的「代號(`規則 id`)」跟規則檔一致、級別跟〈告警型錄〉那一列一致;
    每列出處欄、實測狀態欄不空;講「排在 UseRouting 前面的 UseAuthorization」的那一列指 ASP0001、不指自寫規則;「誰抓」欄每個分析器代號
    (CA、ASP、S 加數字)都帶「:抓」「:不管」「:可能,沒實跑」之一;兩節的節首段互相指得到;型錄資料夾沒有 security-checks.md。
    預期值:規則檔、〈告警型錄〉表、計劃範圍 4 與預期值表 S15。翻紅釘:把 cs-auth-config-flag-false 的代號寫成 SGC-8 → 點名那一列;
    一列「誰抓」只寫 CA5382 → 點名那一列;ASP0001 那一列改指自寫規則 → 紅;拿掉某條規則的引用 → 點名那條。"""
    print("t_csharp_security_catalog_covers_rules")
    import re as _re
    m = _ktpack()
    repo = _cspack_repo()
    cat = (repo / _CSCAT_REL).read_text(encoding="utf-8")
    codes = {r["id"]: m.alert_rule_code(r, "SGC-") for r in m.alert_load_rules(repo / _CSPACK_REL)}
    check("S15 前置:型錄有〈資安涵蓋〉節、規則包有 12 條 cs-auth- 規則", m._section(cat, "資安涵蓋") is not None
          and sum(1 for r in codes if r.startswith(_CSSEC_PREFIX)) == 12, "")
    got = _cssec_cover_problems(cat, codes) if m._section(cat, "資安涵蓋") is not None else ["沒有〈資安涵蓋〉節"]
    check("S15 真型錄〈資安涵蓋〉節 0 個問題", got == [], str(got)[:700])
    check("S15 〈資安涵蓋〉是型錄最後一節、排在〈告警型錄〉之後", _re.findall(r"^## (.+)$", cat, _re.M)[-2:] == ["告警型錄", "資安涵蓋"],
          str(_re.findall(r"^## (.+)$", cat, _re.M)[-3:]))
    check("S15 型錄所在的資料夾沒有 security-checks.md(總表併在型錄裡,不另開檔)", not (repo / _CSCAT_REL).with_name("security-checks.md").exists(), "")
    sec = m._section(cat, "資安涵蓋") or ""

    def mutate(old, new, count=1):
        assert old in sec, f"〈資安涵蓋〉找不到要改的字:{old[:40]}"
        return cat.replace(sec, sec.replace(old, new, count))

    got = _cssec_cover_problems(mutate("SGC-7(`cs-auth-config-flag-false`)", "SGC-8(`cs-auth-config-flag-false`)", 99), codes)
    check("★改壞★ 把 cs-auth-config-flag-false 的代號寫成 SGC-8 → 點名那條規則、說對不上",
          bool(got) and all(p.startswith("cs-auth-config-flag-false: ") and "對不上" in p for p in got), str(got)[:400])
    row = next(ln for ln in sec.splitlines() if ln.startswith("| ") and "CA5404:抓" in ln)
    got = _cssec_cover_problems(mutate(row, row + "\n| 測試用的一列 | 分析器 CA5382 | 專案開了分析器才擋 | 官方說明 | 沒實跑 |"), codes)
    check("★改壞★ 多一列「誰抓」只寫 CA5382、沒寫是哪一種 → 點名那一列", len(got) == 1 and "測試用的一列" in got[0] and "CA5382" in got[0], str(got)[:400])
    got = _cssec_cover_problems(mutate("分析器 ASP0001:可能,沒實跑", "自寫規則 SGC-17(`cs-auth-useauthorization-without-prior-useauthentication`)"), codes)
    check("★改壞★ UseRouting 那一列改指自寫規則 → 報「要指 ASP0001、不指自寫規則」", any("ASP0001" in p and "不指任何自寫規則" in p for p in got), str(got)[:400])
    got = _cssec_cover_problems(mutate("`cs-auth-tvp-literal-signing-key`", "`cs-auth-tvp-key`", 99), codes)
    check("★改壞★ 一條規則在這一節完全沒被引到(id 寫錯)→ 點名那條沒有任何一列、也報多出來的 id",
          any(p == "cs-auth-tvp-literal-signing-key: 〈資安涵蓋〉沒有任何一列引到它" for p in got) and any("`cs-auth-tvp-key`" in p for p in got), str(got)[:400])
    stopped = next(ln for ln in sec.splitlines() if "SGC-7(`cs-auth-config-flag-false`)" in ln and ln.startswith("| "))
    got = _cssec_cover_problems(mutate(stopped, stopped.replace("停放", "接閘")), codes)
    check("★改壞★ 一列的級別寫成接閘(〈告警型錄〉是停放)→ 點名那條規則的級別", any(p.startswith("cs-auth-config-flag-false: ") and "級別" in p for p in got),
          str(got)[:400])
    got = _cssec_cover_problems(cat.replace(sec, sec.replace("〈告警型錄〉", "上一節")), codes)
    check("★改壞★ 節首段不再指到〈告警型錄〉→ 報", any("節首段沒有指到〈告警型錄〉" in p for p in got), str(got)[:300])
    got = _cssec_cover_problems(cat.replace("見本檔〈資安涵蓋〉節", "見本檔最後一節"), codes)
    check("★改壞★ 〈告警型錄〉節首段不再指到〈資安涵蓋〉→ 報", got == ["〈告警型錄〉節首段沒有指到〈資安涵蓋〉"], str(got)[:300])


# 計劃附錄 C〈沒檢查的〉各項(每項取一段認得出它的字;粗體那三串另外逐字比,含頓號)
_CSSEC_UNCHECKED_BOLD = ("關簽章驗證", "資安證據閘分不出規則有沒有載入", "行為測試範本沒貼進專案、或貼了沒有人跑")
_CSSEC_UNCHECKED_ITEMS = (
    "權杖存放位置與存活時間", "重新整理權杖輪替", "授權政策內容是否正確", "資源層級授權", "設定檔(appsettings、環境變數)裡的開關",
    "背景工作、訊息消費者、gRPC", "套件已知弱點",
    "關簽章驗證", "`RequireHttpsMetadata = false`", "用 `#pragma` 關掉的告警", "同一批改動關規則或拿掉分析器", "資安證據閘分不出規則有沒有載入",
    "匿名端點實際上回不回 200", "Razor Pages、gRPC、SignalR 端點", "行為測試範本沒貼進專案、或貼了沒有人跑", "停放級自寫規則認不到的寫法",
    "Cookie 關 `HttpOnly`",
    "Cookie 關 `Secure`", "Cookie 的 `SameSite` 設成 None", "`UseAuthorization` 排在端點對應之後", "寫死的密碼、金鑰、`ClientSecret`",
    "授權政策的條件一律回 true", "OAuth 端點沒帶 state 或 PKCE", "匿名標註與沒掛授權的控制器的清單")


def _cssec_unchecked_problems(cat):
    """[S16] 型錄〈資安涵蓋〉節的〈沒檢查的〉小節 → 問題清單。一項一條(「- 」開頭);Cookie 的 SameSite、HttpOnly 那幾條不准寫成分析器會報
    (CA5382、CA5383 的官方原文只講 Secure,CA5396 只管舊 ASP.NET;計劃附錄 F)。"""
    m = _ktpack()
    sub = _cssec_md_section(m._section(cat, "資安涵蓋") or "", "### 沒檢查的")
    if sub is None:
        return ["型錄〈資安涵蓋〉節沒有〈沒檢查的〉小節(三級標題)"]
    items = [ln for ln in sub.splitlines() if ln.startswith("- ")]
    probs = [f"〈沒檢查的〉沒有以粗體「**{b}**」開頭的那一項(照附錄 C 逐字,含頓號)" for b in _CSSEC_UNCHECKED_BOLD
             if not any(ln.startswith(f"- **{b}**") for ln in items)]
    probs += [f"〈沒檢查的〉少列附錄 C 的一項:{k}" for k in _CSSEC_UNCHECKED_ITEMS if not any(k in ln for ln in items)]
    probs += [f"〈沒檢查的〉把 Cookie 的 SameSite 或 HttpOnly 寫成分析器會報:{ln[:60]}" for ln in items
              if ("`SameSite`" in ln or "`HttpOnly`" in ln) and "會報" in ln]
    return probs


def t_csharp_security_catalog_lists_unchecked():
    """[S16] checks-catalog.md〈資安涵蓋〉節有〈沒檢查的〉小節,列出計劃附錄 C 各項(24 段認得出的字各在某一條裡);「關簽章驗證」
    「資安證據閘分不出規則有沒有載入」「行為測試範本沒貼進專案、或貼了沒有人跑」三串照附錄 C 的粗體字逐字比(含頓號);講 Cookie 的 SameSite、HttpOnly 的
    那幾條不寫成 CA5382、CA5383、CA5396 會報。預期值:計劃附錄 C、F 與預期值表 S16。
    翻紅釘:拿掉小節 → 紅;少列一項 → 點名那一項;粗體少了頓號與「貼了」→ 紅;SameSite 那條寫成「開了會報」→ 紅。"""
    print("t_csharp_security_catalog_lists_unchecked")
    cat = (_cspack_repo() / _CSCAT_REL).read_text(encoding="utf-8")
    got = _cssec_unchecked_problems(cat)
    check("S16 真型錄〈沒檢查的〉0 個問題", got == [], str(got)[:700])
    got = _cssec_unchecked_problems(cat.replace("### 沒檢查的", "### 其他"))
    check("★改壞★ 拿掉〈沒檢查的〉小節 → 報找不到小節", len(got) == 1 and "沒有〈沒檢查的〉小節" in got[0], str(got)[:300])
    for bold in ("關簽章驗證", "行為測試範本沒貼進專案、或貼了沒有人跑"):
        got = _cssec_unchecked_problems("\n".join(ln for ln in cat.splitlines() if not ln.startswith(f"- **{bold}**")))
        check(f"★改壞★ 少列「{bold}」→ 粗體與項目各報一筆、都點名它", len(got) == 2 and all(bold in p for p in got), str(got)[:300])
    got = _cssec_unchecked_problems(cat.replace("**行為測試範本沒貼進專案、或貼了沒有人跑**", "**行為測試範本沒貼進專案或沒有人跑**"))
    check("★改壞★ 那一項寫成「行為測試範本沒貼進專案或沒有人跑」(少了頓號與「貼了」)→ 紅", len(got) == 2 and all("、或貼了沒有人跑" in p for p in got), str(got)[:300])
    got = _cssec_unchecked_problems(cat.replace("**資安證據閘分不出規則有沒有載入**", "資安證據閘分不出規則有沒有載入"))
    check("★改壞★ 「資安證據閘分不出規則有沒有載入」拿掉粗體 → 報粗體那一筆", len(got) == 1 and "資安證據閘分不出規則有沒有載入" in got[0], str(got)[:300])
    same = next((ln for ln in cat.splitlines() if ln.startswith("- ") and "Cookie 的 `SameSite` 設成 None" in ln), "")
    got = _cssec_unchecked_problems(cat.replace(same, "- Cookie 的 `SameSite` 設成 None(分析器 CA5382、CA5383 開了會報)。"))
    check("★改壞★ SameSite 那一條寫成「分析器 CA5382、CA5383 開了會報」→ 紅", bool(same) and len(got) == 1 and "會報" in got[0], str(got)[:300])
    got = _cssec_unchecked_problems("\n".join(ln for ln in cat.splitlines() if "套件已知弱點" not in ln))
    check("★改壞★ 少列原草稿的「套件已知弱點」→ 點名那一項", got == ["〈沒檢查的〉少列附錄 C 的一項:套件已知弱點"], str(got)[:300])


_SECEV_LIMIT_TITLE = "閘看不到規則有沒有生效"
# 新段要寫明的事:(說明, 要落在同一句裡的幾個詞)。句子用全形句號與換行切;這支手冊用全形標點。
_SECEV_LIMIT_NEED = (
    ("閘只比工具名與版本", ("只比工具名與版本",)),
    ("會把沒載入規則的報告判成合格", ("沒載入規則的報告判成合格",)),
    ("這不限哪一種工具", ("不限哪一種工具",)),
    ("Roslyn 報告的工具名是編譯器名", ("Microsoft (R) Visual C# Compiler", "編譯器")),
    ("版本要抄全字串", ("runs[0].tool.driver.version", "全字串")),
    ("不要為了這類報告把工具列進工具清單", ("`.lumos/security-tools.json`", "不要")),
    ("沒有靜態分析工具時走替代欄並要簽 manual_check_scope", ("替代欄", "`manual_check_scope`")),
    ("已經有工具時閘回缺證據是照實的結果", ("`missing:no_evidence`", "照實")),
    ("不要簽 calibration_representative", ("`calibration_representative`", "不要簽")),
    ("要放行走例外", ("放行", "例外")),
)
_SECEV_LIMIT_ROWS = (("## 五", "| `calibration_representative`", ("〈四〉節尾",)),
                     ("## 六", "| `missing:no_evidence`", ("〈四〉節尾",)),
                     ("## 六", "| `missing:human_review_missing`", ("〈四〉節尾", "`calibration_representative`", "不要")))


def _secev_static_limit_problems(doc):
    """[S17] 資安護欄手冊講「靜態分析報告:閘看不到規則有沒有生效」的那一段,與兩張既有的表共三列的指路 → 問題清單。"""
    import re as _re
    lines = doc.splitlines()
    heads = [i for i, ln in enumerate(lines) if ln.startswith("## ")]

    def head(prefix):
        return next((i for i in heads if lines[i].startswith(prefix)), None)

    start = next((i for i, ln in enumerate(lines) if ln.startswith("**") and _SECEV_LIMIT_TITLE in ln), None)
    if start is None:
        return [f"手冊找不到粗體小標含「{_SECEV_LIMIT_TITLE}」的那一段"]
    probs = []
    h4, h5 = head("## 四"), head("## 五")
    if h4 is None or h5 is None or not h4 < start < h5:
        probs.append("那一段要放在 ## 四 與 ## 五 兩個標題之間(〈四〉節尾)")
    seg = "\n".join(lines[start:next((i for i in heads if i > start), len(lines))])
    units = [u for u in _re.split(r"[。\n]", seg) if u.strip()]
    for what, keys in _SECEV_LIMIT_NEED:
        if not any(all(k in u for k in keys) for u in units):
            probs.append(f"那一段沒寫明{what}(同一句要有:{'、'.join(keys)})")
    if "limitations" in seg:
        probs.append("那一段不該出現 limitations(登記檔的證據項沒有這個鍵)")
    if "```" in seg or "{" in seg:
        probs.append("那一段不該有可以照抄的登記範例(圍欄或 JSON)")
    for sec_head, row_start, keys in _SECEV_LIMIT_ROWS:
        a = head(sec_head)
        b = next((i for i in heads if a is not None and i > a), len(lines))
        row = next((ln for ln in lines[a:b] if ln.startswith(row_start)), None) if a is not None else None
        if row is None:
            probs.append(f"〈{sec_head[3:]}〉的表找不到 {row_start[2:]} 那一列")
        elif not all(k in row.split("|", 2)[2] for k in keys):
            probs.append(f"〈{sec_head[3:]}〉{row_start[2:]} 那一列沒有指到〈四〉節尾(要有:{'、'.join(keys)})")
    return probs


def t_secev_csharp_doc_states_limits():
    """[S17] 10-資安護欄.md 講「閘看不到規則有沒有生效」的那一段:位在 ## 四 與 ## 五 之間;寫明閘只比工具名與版本、會把沒載入規則的報告判成合格、
    不限哪一種工具;Roslyn 報告的工具名是編譯器名、版本抄全字串;不要為了這類報告把工具列進 .lumos/security-tools.json、沒有靜態分析工具時走替代欄
    並簽 manual_check_scope、已有工具時 missing:no_evidence 是照實的結果、不要簽 calibration_representative、要放行走例外;不含登記範例、
    不出現 limitations;〈五〉calibration_representative 那一列、〈六〉missing:no_evidence 與 missing:human_review_missing 兩列各指到〈四〉節尾
    (最後一列還要同時有 calibration_representative 與「不要」)。預期值:計劃範圍 5 與預期值表 S17;種類名對 scripts/lumos 的常數。
    翻紅釘:十項各拿掉一次 → 各報自己那一項;那一段搬到〈五〉之後 → 紅;寫進 limitations → 紅;三列各還原成原樣 → 各點名那一列。"""
    print("t_secev_csharp_doc_states_limits")
    doc = _secguide_read(_SECGUIDE_REL)
    got = _secev_static_limit_problems(doc)
    check("S17 真手冊 0 個問題", got == [], str(got)[:700])
    lines = doc.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("**") and _SECEV_LIMIT_TITLE in ln), None)
    seg = "" if start is None else "\n".join(lines[start:next(i for i, ln in enumerate(lines) if i > start and ln.startswith("## "))])
    src = Path(GRAPHCTL).resolve().read_text(encoding="utf-8")
    for name in ("manual_check_scope", "calibration_representative", "static_analysis", "authn-identity", "authz-object", "input-injection", "file-handling"):
        check(f"S17 那一段寫到的 {name} 是 scripts/lumos 認得的名字(文件沒有自創名稱)", name in seg and (f'"{name}"' in src or f"'{name}'" in src), "")
    for (what, keys), cut in zip(_SECEV_LIMIT_NEED, ("只比工具名與版本", "判成合格", "不限哪一種工具", "Microsoft (R) Visual C# Compiler", "全字串",
                                                    "`.lumos/security-tools.json`", "`manual_check_scope`", "照實", "不要簽", "例外")):
        got = _secev_static_limit_problems(doc.replace(seg, seg.replace(cut, "…")))
        check(f"★改壞★ 那一段拿掉「{cut}」→ 報「{what}」那一項", cut in seg and any(what in p for p in got), str(got)[:300])
    moved = doc.replace(seg + "\n", "").replace("\n## 六", "\n" + seg + "\n\n## 六", 1)
    got = _secev_static_limit_problems(moved)
    check("★改壞★ 那一段搬到〈五〉之後 → 報位置不對", seg != "" and any("## 四 與 ## 五" in p for p in got), str(got)[:300])
    got = _secev_static_limit_problems(doc.replace(seg, seg + "在該項證據的 limitations 寫明沒有核對規則。\n"))
    check("★改壞★ 那一段寫「在該項證據的 limitations 寫明…」→ 報", any("limitations" in p for p in got), str(got)[:300])
    got = _secev_static_limit_problems(doc.replace(seg, seg + '\n```json\n{"kind": "static_analysis"}\n```\n'))
    check("★改壞★ 那一段貼一個登記範例 → 報", any("登記範例" in p for p in got), str(got)[:300])
    for sec_head, row_start, _keys in _SECEV_LIMIT_ROWS:
        row = next((ln for ln in lines if ln.startswith(row_start)), "")
        got = _secev_static_limit_problems(doc.replace(row, row.replace("〈四〉節尾", "上面")))
        check(f"★改壞★ {row_start[2:]} 那一列不再指到〈四〉節尾 → 點名那一列", bool(row) and len(got) == 1 and row_start[2:] in got[0], str(got)[:300])
    row = next((ln for ln in lines if ln.startswith("| `missing:human_review_missing`")), "")
    got = _secev_static_limit_problems(doc.replace(row, "| `missing:human_review_missing` | 要人的判斷沒有使用者簽過的紀錄 | 照〈五〉請使用者簽 |"))
    check("★改壞★ missing:human_review_missing 那一列維持原樣(只寫「照〈五〉請使用者簽」)→ 點名那一列", len(got) == 1 and "missing:human_review_missing" in got[0],
          str(got)[:300])


_CSTPL_PREREQS = (
    ("Program.cs 結尾要有 public partial class Program { }", "`public partial class Program { }`"),
    ("測試專案引用 Microsoft.AspNetCore.Mvc.Testing", "`Microsoft.AspNetCore.Mvc.Testing`"),
    ("dotnet test 要帶 --logger 才看得到失敗訊息", '`--logger "console;verbosity=normal"`'),
    ("白名單要專案自己填", "白名單要專案自己填"),
    ("識別字相同而有匿名端點的形狀不支援、會直接紅", "識別字相同而有匿名端點的形狀範本不支援"),
)


def _cssec_template_problems(tpl, cat):
    """[S24] C# 行為測試範本檔與型錄〈資安涵蓋〉的指路 → 問題清單。認節用共用自檢現成的 template_sections(標題 `## T<n>`,圍欄裡的不算)。"""
    import re as _re
    m = _ktpack()
    secs = m.template_sections(tpl)
    groups = [g for g, _i in secs]
    probs = []
    refs = set(_re.findall(r"範本 (T\d+)", m._section(cat, "資安涵蓋") or ""))
    if not refs:
        probs.append("型錄〈資安涵蓋〉節沒有任何「範本 T<n>」的指路")
    probs += [f"型錄〈資安涵蓋〉寫「範本 {r}」,範本檔沒有 ## {r} 這一節" for r in sorted(refs - set(groups))]
    if "T1" not in groups:
        return [*probs, "範本檔沒有標題以 ## T1 開頭的一節"]
    lines = tpl.splitlines()
    at = dict(secs)["T1"]
    t1 = "\n".join(lines[at:min((i for _g, i in secs if i > at), default=len(lines))])
    probs += [f"T1 節沒有 {tag} 這個標籤" for tag in ("SEC00", "SEC01", "SEC02", "SEC03") if tag not in t1]
    before_code = t1.split("```", 1)[0]
    probs += [f"T1 節的使用前提(要寫在範本程式碼之前)少一項:{what}" for what, key in _CSTPL_PREREQS if key not in before_code]
    if "工具不檢查它在不在、有沒有人跑" not in t1:
        probs.append("T1 節沒有「工具不檢查它在不在、有沒有人跑」那一句")
    return probs


def t_csharp_test_templates_sections():
    """[S24] skills/csharp-idioms/test-templates.md 有標題以 ## T1 開頭的一節(放法比照 Kotlin 的範本檔),節裡有 SEC00 到 SEC03 四個標籤、
    四個使用前提(寫在範本程式碼之前)與「工具不檢查它在不在、有沒有人跑」那一句;型錄〈資安涵蓋〉節每一個「範本 T<n>」都對得到範本檔的一節。
    範本的程式碼要跟卷證 realrun/T1範本全文_補using.cs.txt 逐字相同(設計審實跑過的 r2fold/T1範本全文_r2.cs.txt 加一行 using Xunit;——
    原版在沒有全域 using 的測試專案照貼編不過,2026-12-08 真實專案實跑發現)。預期值:節與標籤那一半照 [[Projects/CSharp資安靜態檢查_計劃]] 範圍 3 與預期值表 S24;
    逐字比對那一半的來源改照 [[Projects/CSharp分析器配方_計劃]] 範圍 3 與條款 S4(舊計劃範圍 3 與附錄 D 的句尾已補括號指到這裡)。
    翻紅釘:T1 的標題改成「## 端點授權」→ 紅;型錄寫範本檔沒有的「範本 T9」→ 點名 T9;拿掉一個標籤或一個前提 → 各點名。"""
    print("t_csharp_test_templates_sections")
    repo = _cspack_repo()
    f = repo / _CSTPL_REL
    check("S24 前置:範本檔在(skills/csharp-idioms/test-templates.md)", f.is_file(), str(f))
    tpl = f.read_text(encoding="utf-8") if f.is_file() else ""
    cat = (repo / _CSCAT_REL).read_text(encoding="utf-8")
    got = _cssec_template_problems(tpl, cat)
    check("S24 真範本檔與型錄 0 個問題", got == [], str(got)[:600])
    check("S24 T1 的標題是「## T1 端點授權」", "\n## T1 端點授權\n" in tpl, "")
    ev = repo / "scripts" / "test_fixtures" / "csharp-T1-template.cs.txt"      # 卷證那一份的複本,內容相同由 t_evsp_samples_live_in_fixtures 守
    code = ev.read_text(encoding="utf-8").strip() if ev.is_file() else None
    check("S24 範本程式碼跟卷證裡實跑過的那一份逐字相同(類別 EndpointAuthConventionTests)", code is not None and "class EndpointAuthConventionTests" in code
          and ("```csharp\n" + code + "\n```") in tpl, "卷證檔不在" if code is None else "範本檔的 csharp 圍欄跟卷證全文不同")
    got = _cssec_template_problems(tpl.replace("## T1 端點授權", "## 端點授權"), cat)
    check("★改壞★ T1 的標題改成「## 端點授權」→ 報範本檔沒有 T1、型錄的指路也對不到", any("沒有標題以 ## T1 開頭的一節" in p for p in got)
          and any("範本 T1" in p for p in got), str(got)[:300])
    got = _cssec_template_problems(tpl, cat.replace("範本 T1", "範本 T9", 1))   # 範本檔現在有 T1、T2(T2 是資源擁有者);拿一個不存在的節號來改壞
    check("★改壞★ 型錄〈資安涵蓋〉寫「範本 T9」而範本檔沒有那一節 → 點名 T9", got == ["型錄〈資安涵蓋〉寫「範本 T9」,範本檔沒有 ## T9 這一節"], str(got)[:300])
    got = _cssec_template_problems(tpl.replace("SEC03", "SEC3"), cat)
    check("★改壞★ 範本裡的 SEC03 標籤全改掉 → 點名 SEC03", got == ["T1 節沒有 SEC03 這個標籤"], str(got)[:300])
    for what, key in _CSTPL_PREREQS:
        got = _cssec_template_problems(tpl.replace(key, "…", 1), cat)
        check(f"★改壞★ 使用前提拿掉「{what}」→ 點名那一項", len(got) == 1 and what in got[0], str(got)[:300])
    got = _cssec_template_problems(tpl.replace("工具不檢查它在不在、有沒有人跑", "工具不檢查"), cat)
    check("★改壞★ 拿掉「工具不檢查它在不在、有沒有人跑」→ 報", len(got) == 1 and "工具不檢查它在不在、有沒有人跑" in got[0], str(got)[:300])


def _cspack_argv(root, *extra):
    """共用自檢 --alert-pack 對 root 底下 C# 包的參數(同 _cspack_cli 帶旗標的跑法),給同一個程序裡直接呼叫 alert_pack_main 用。"""
    root = Path(root)
    return ["--alert-pack", "--rules", str(root / _CSPACK_REL), "--id-prefix", "cs-", "--code-prefix", "SGC-", "--catalog", str(root / _CSCAT_REL),
            "--catalog-section", "告警型錄", *_csskill_args(root), "--fp-must-hit", "--require-ignores", *extra]


def _cspack_inproc(m, root, sg, *extra, deny=None):
    """同一個程序裡跑共用自檢的 alert_pack_main → (離開碼, 印出來的字);deny 有給時,讀那一支檔的那一步換成會丟 PermissionError 的替身
    (不靠改檔案權限:執行身分是 root 時權限擋不住)。例外沒被接住時離開碼回 None、輸出尾端附 traceback(看得出「噴 traceback」)。"""
    import contextlib as _cl
    import io as _io
    import pathlib as _pl
    import traceback as _tb
    from unittest import mock as _mock
    buf = _io.StringIO()
    orig = _pl.Path.read_text
    target = None if deny is None else str(Path(deny).resolve())

    def fake(self, *a, **k):
        if str(Path(self).resolve()) == target:
            raise PermissionError(13, "Permission denied", str(self))
        return orig(self, *a, **k)

    try:
        with _cl.redirect_stdout(buf), _cl.redirect_stderr(buf), _mock.patch.object(_pl.Path, "read_text", fake if target else orig):
            rc = m.alert_pack_main(_cspack_argv(root, *extra), sg)
    except Exception:
        return None, buf.getvalue() + _tb.format_exc()
    return rc, buf.getvalue()


def _cspack_cli_timed(root, sg, *extra, limit=30):
    """用命令列跑共用自檢並量時間 → (離開碼, 輸出, 秒數);超過 limit 秒還沒結束就砍掉、離開碼回 None(給「不能卡住」的案例用)。"""
    import time as _time
    chk = _cspack_repo() / _KTPACK_REL / "check.py"
    t0 = _time.monotonic()
    try:
        r = subprocess.run([sys.executable, str(chk), *_cspack_argv(root, *extra), "--sg", sg], capture_output=True, text=True, timeout=limit, check=False)
    except subprocess.TimeoutExpired:
        return None, f"{limit} 秒沒結束", _time.monotonic() - t0
    return r.returncode, r.stdout + r.stderr, _time.monotonic() - t0


def t_csharp_rulepack_alert_read_oserror():
    """[S19] 共用自檢 --alert-pack 讀檔失敗不噴 traceback:
    型錄檔或技能文件存在但讀取時丟 PermissionError → 以 1 結束、印一行「<catalog>:」或「<skill>:」開頭含「讀不到」與例外類別名的問題、
    不印 Traceback、不印通過,--json 時 compared 那一格是 false;--catalog 指到資料夾 → 「是資料夾」(不說「不在」);指到不存在的路徑(含壞掉的
    符號連結)照舊「不在」;指到具名管道 → 15 秒內以 1 結束、「不是一般檔」。規則檔讀取丟 PermissionError 或不是 UTF-8 → 以 1 結束、印一行以
    「級別目錄/檔名」開頭含「讀不到規則檔」或「規則檔不是 UTF-8」的問題、其他規則照常讀到;規則檔是具名管道或資料夾 → 15 秒內以 1 結束、
    「規則檔不是一般檔」;_load_rule_dirs 沒收到 errors 時例外照舊往上丟(Kotlin 整套那條路不變)。
    預期值:計劃預期值表 S19 的訊息原文。讀不了用替身造(不靠權限),不是 UTF-8、資料夾、具名管道用真的檔造;具名管道的案例自己設逾時。
    翻紅釘:_alert_read 不接 OSError → 前四條紅;不先看是不是一般檔 → 具名管道那幾條卡到逾時;_load_rule_dirs 一律吞例外 → 「照舊往上丟」那三條紅。"""
    print("t_csharp_rulepack_alert_read_oserror")
    import json as _json
    import os as _os
    import pathlib as _pl
    import shutil as _sh
    from unittest import mock as _mock
    m = _ktpack()
    sg = _cssec_need_sg()
    flag_rel = "rules-unwired/cs-auth-config-flag-false.yml"
    roots = [_cspack_copy() for _ in range(9)]
    try:
        ra, rb, rc_, rd, re_, rf, rg, rh, ri = roots
        for tag, rel, what in (("<catalog>", _CSCAT_REL, "型錄檔"), ("<skill>", _CSSKILL_REL, "技能文件")):
            code, out = _cspack_inproc(m, ra, sg, deny=ra / rel)
            want = f"{tag}: 讀不到{what}(PermissionError:Permission denied):{ra / rel}"
            check(f"S19 {what}讀取丟 PermissionError → rc1、一行「{tag}: 讀不到{what}(PermissionError:Permission denied):<路徑>」",
                  code == 1 and want in out.splitlines(), f"rc={code} {out[-400:]}")
            check(f"S19 {what}讀不了時不印 Traceback、不印通過", "Traceback" not in out and "通過" not in out, out[-300:])
            code, out = _cspack_inproc(m, ra, sg, "--json", deny=ra / rel)
            try:
                js = _json.loads(out)
            except ValueError:
                js = {}
            key = "catalog" if tag == "<catalog>" else "skill"
            check(f"S19 {what}讀不了、帶 --json → rc1、compared 的 {key} 是 false、另一格照常是 true",
                  code == 1 and js.get("compared") == {"catalog": key != "catalog", "skill": key != "skill"}, f"rc={code} {out[-300:]}")
        (rb / _CSCAT_REL).unlink()
        (rb / _CSCAT_REL).mkdir()
        code, out, _sec = _cspack_cli_timed(rb, sg)
        check("S19 --catalog 指到資料夾 → rc1、「<catalog>: 型錄檔是資料夾、不是檔:<路徑>」、不說「不在」",
              code == 1 and f"<catalog>: 型錄檔是資料夾、不是檔:{rb / _CSCAT_REL}" in out.splitlines() and "不在" not in out, f"rc={code} {out[-300:]}")
        (rc_ / _CSCAT_REL).unlink()
        (rc_ / _CSCAT_REL).symlink_to(rc_ / "no-such-catalog.md")
        code, out, _sec = _cspack_cli_timed(rc_, sg)
        check("S19 --catalog 指到壞掉的符號連結(路徑不存在)→ 照舊「型錄檔不在」", code == 1 and f"<catalog>: 型錄檔不在:{rc_ / _CSCAT_REL}" in out.splitlines(),
              f"rc={code} {out[-300:]}")
        for root, rel, tag, what in ((rd, _CSCAT_REL, "<catalog>", "型錄檔"), (re_, _CSSKILL_REL, "<skill>", "技能文件")):
            (root / rel).unlink()
            _os.mkfifo(root / rel)
            code, out, sec = _cspack_cli_timed(root, sg)
            check(f"S19 {what}是具名管道 → 15 秒內 rc1、「{tag}: {what}不是一般檔(具名管道、裝置這類不讀):<路徑>」",
                  # wall-ok 逾時 正常2 壞了30:讀具名管道會一直卡到 30 秒的上限
                  code == 1 and sec < 15 and f"{tag}: {what}不是一般檔(具名管道、裝置這類不讀):{root / rel}" in out.splitlines(), f"rc={code} {sec:.1f}s {out[-300:]}")
        code, out = _cspack_inproc(m, rf, sg, deny=rf / _CSPACK_REL / flag_rel)
        check("S19 規則檔讀取丟 PermissionError → rc1、一行「rules-unwired/cs-auth-config-flag-false.yml: 讀不到規則檔(PermissionError:Permission denied)」",
              code == 1 and f"{flag_rel}: 讀不到規則檔(PermissionError:Permission denied)" in out.splitlines(), f"rc={code} {out[-400:]}")
        check("S19 規則檔讀不了時不印 Traceback、不印通過", "Traceback" not in out and "通過" not in out, out[-300:])
        errs = []
        with _mock.patch.object(_pl.Path, "read_text", _cssec_deny_reader(rf / _CSPACK_REL / flag_rel)):
            got = m.alert_load_rules(rf / _CSPACK_REL, errs)
        check("S19 讀不了的那一支跳過、其他 16 條規則照常讀到、問題記成(級別目錄/檔名, 原因)", len(got) == 16 and "cs-auth-config-flag-false" not in {r["id"] for r in got}
              and errs == [(flag_rel, "讀不到規則檔(PermissionError:Permission denied)")], f"{len(got)} {errs}")
        for fn, label in ((lambda: m._load_rule_dirs(rf / _CSPACK_REL, m.ALERT_LEVELS), "_load_rule_dirs 沒傳 errors"),
                          (lambda: m.alert_load_rules(rf / _CSPACK_REL), "alert_load_rules 沒傳 errors")):
            try:
                with _mock.patch.object(_pl.Path, "read_text", _cssec_deny_reader(rf / _CSPACK_REL / flag_rel)):
                    fn()
                raised = None
            except PermissionError as e:
                raised = e
            check(f"S19 {label} → PermissionError 照舊往上丟", raised is not None, "")
        kt_rule = sorted((m.HERE / m.CONFIGS[0][0]).glob("*.yml"))[0]
        try:
            with _mock.patch.object(_pl.Path, "read_text", _cssec_deny_reader(kt_rule)):
                m.load_rules()
            raised = None
        except PermissionError as e:
            raised = e
        check("S19 Kotlin 整套的 load_rules(不帶 --alert-pack 的路)規則檔讀不了 → 例外照舊往上丟(那條路不變)", raised is not None, str(kt_rule.name))
        flag = rg / _CSPACK_REL / flag_rel
        size = flag.stat().st_size
        flag.write_bytes(flag.read_bytes() + b"\xff\xfe")
        code, out, _sec = _cspack_cli_timed(rg, sg)
        check("S19 規則檔尾補 0xFF 0xFE → rc1、一行「…: 規則檔不是 UTF-8:第 N 個位元組讀不了(invalid start byte)」(N 是那支檔原本的長度)",
              code == 1 and f"{flag_rel}: 規則檔不是 UTF-8:第 {size} 個位元組讀不了(invalid start byte)" in out.splitlines(), f"rc={code} size={size} {out[-400:]}")
        check("S19 規則檔不是 UTF-8 時不印 Traceback、不印通過", "Traceback" not in out and "通過" not in out, out[-300:])
        errs = []
        got = m.alert_load_rules(rg / _CSPACK_REL, errs)
        check("S19 不是 UTF-8 的那一支跳過、其他 16 條規則照常讀到", len(got) == 16 and len(errs) == 1 and errs[0][0] == flag_rel, f"{len(got)} {errs}")
        try:
            m._load_rule_dirs(rg / _CSPACK_REL, m.ALERT_LEVELS)
            raised = None
        except UnicodeDecodeError as e:
            raised = e
        check("S19 _load_rule_dirs 沒傳 errors、規則檔不是 UTF-8 → UnicodeDecodeError 照舊往上丟", raised is not None, "")
        for root, lvl in ((rh, "rules-unwired"), (ri, "rules")):
            _os.mkfifo(root / _CSPACK_REL / lvl / "cs-zz-fifo.yml")
            code, out, sec = _cspack_cli_timed(root, sg)
            check(f"S19 {lvl}/ 裡有一支具名管道 → 15 秒內 rc1、「{lvl}/cs-zz-fifo.yml: 規則檔不是一般檔(具名管道、裝置、資料夾這類不讀)」、共問題 1 個、沒有 Traceback",
                  # wall-ok 逾時 正常2 壞了30:讀具名管道會一直卡到 30 秒的上限
                  code == 1 and sec < 15 and out.splitlines() == [f"{lvl}/cs-zz-fifo.yml: 規則檔不是一般檔(具名管道、裝置、資料夾這類不讀)", "問題 1 個"],
                  f"rc={code} {sec:.1f}s {out[-300:]}")
        _os.unlink(rh / _CSPACK_REL / "rules-unwired" / "cs-zz-fifo.yml")
        (rh / _CSPACK_REL / "rules-unwired" / "cs-zz-dir.yml").mkdir()
        code, out, _sec = _cspack_cli_timed(rh, sg)
        check("S19 rules-unwired/ 底下有一個叫 cs-zz-dir.yml 的資料夾 → rc1、同一句「規則檔不是一般檔」、沒有 Traceback",
              code == 1 and "rules-unwired/cs-zz-dir.yml: 規則檔不是一般檔(具名管道、裝置、資料夾這類不讀)" in out.splitlines() and "Traceback" not in out,
              f"rc={code} {out[-300:]}")
    finally:
        for x in roots:
            _sh.rmtree(x, ignore_errors=True)


def _cssec_deny_reader(target):
    """Path.read_text 的替身:讀 target 那一支檔時丟 PermissionError,其餘照常讀。"""
    import pathlib as _pl
    orig = _pl.Path.read_text
    want = str(Path(target).resolve())

    def fake(self, *a, **k):
        if str(Path(self).resolve()) == want:
            raise PermissionError(13, "Permission denied", str(self))
        return orig(self, *a, **k)
    return fake


def _cssec_fake_sg(d, body):
    """在 d 底下寫一支可執行的替身腳本當 --sg → 路徑。"""
    p = Path(d) / "sg-fake.sh"
    p.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    p.chmod(0o755)
    return str(p)


def t_csharp_rulepack_loaded_rules_match():
    """[S23] 共用自檢 --alert-pack 的規則清單要跟掃描工具實際載入的對得上(兩個方向):
    掃描工具會載、自檢讀不到的五種放法(副檔名 .yaml、級別目錄的子資料夾、接在帶註解的分隔線後面、檔頭 BOM 而 id: 在第一行、寫成 `id :`)各以 1 結束、
    印一行以那份設定檔檔名開頭含「掃描工具載入了自檢沒讀到的規則」與規則名稱的問題、不印通過;自檢讀到而掃描工具沒載(規則檔是符號連結、嚴重度 off)
    → 「自檢讀到、掃描工具卻沒載入的規則」;掃描工具不認得 --inspect、或只會失敗 → 三份設定檔各一行「問不到實際載入的規則清單」、不印通過;
    規則檔寫壞(欄位名打錯)讓整份載入失敗 → 那一行帶出那支檔的檔名;既有規則檔只是檔頭多了 BOM(第一行是註解)、多一支空的規則檔 → 照常通過。
    Kotlin 整套自檢不問 --inspect entity(拿只擋這個參數的替身當 --sg,輸出跟用真的一樣)。
    預期值:計劃預期值表 S23 的訊息原文;規則檔寫壞那一例只比訊息含檔名(掃描工具的錯誤文字升版會變)。假規則用真的檔造,「問不到」用替身腳本。
    翻紅釘:不呼叫 _alert_loaded_problems → 前八條與「問不到」全紅;只比一個方向 → 反方向那兩條紅;問不到當成一樣 → 「問不到」那幾條紅。"""
    print("t_csharp_rulepack_loaded_rules_match")
    import os as _os
    import shutil as _sh
    sg = _cssec_need_sg()
    hint = "(規則檔要直接放在 {d}/ 底下、副檔名 .yml、一檔一條、id: 頂格寫且冒號前不留空白、檔頭不帶 BOM)"

    def rule(rid, sev="warning", id_key="id:"):
        return _CSSEC_MIN_RULE.format(rid=rid, sev=sev).replace("id:", id_key, 1)

    cases = (
        ("副檔名 .yaml(接閘級)", "rules/cs-zz-yaml.yaml", rule("cs-zz-yaml"), "sgconfig.yml", "rules", "cs-zz-yaml"),
        ("放在級別目錄的子資料夾", "rules/sub/cs-zz-sub.yml", rule("cs-zz-sub"), "sgconfig.yml", "rules", "cs-zz-sub"),
        ("檔頭 BOM 而 id: 在第一行", "rules/cs-zz-bom.yml", "﻿" + rule("cs-zz-bom"), "sgconfig.yml", "rules", "cs-zz-bom"),
        ("寫成 id :", "rules/cs-zz-space.yml", rule("cs-zz-space", id_key="id :"), "sgconfig.yml", "rules", "cs-zz-space"),
        ("副檔名 .yaml(停放級)", "rules-unwired/cs-zz-yaml.yaml", rule("cs-zz-yaml"), "sgconfig-unwired.yml", "rules-unwired", "cs-zz-yaml"),
    )
    roots = []
    try:
        for what, rel, body, cfg, d, rid in cases:
            root = _cspack_copy()
            roots.append(root)
            f = root / _CSPACK_REL / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(body, encoding="utf-8")
            code, out = _cspack_cli(root, sg)
            want = f"{cfg}: 掃描工具載入了自檢沒讀到的規則:{rid}" + hint.format(d=d)
            check(f"S23 {what} → rc1、「{cfg}: 掃描工具載入了自檢沒讀到的規則:{rid}(規則檔要怎麼放)」、不印通過",
                  code == 1 and want in out.splitlines() and "通過" not in out, f"rc={code} {out[-400:]}")
        root = _cspack_copy()
        roots.append(root)
        ec = root / _CSPACK_REL / "rules" / "cs-empty-catch.yml"
        ec.write_text(ec.read_text(encoding="utf-8").rstrip("\n") + "\n--- # second rule\n" + rule("cs-zz-second"), encoding="utf-8")
        code, out = _cspack_cli(root, sg)
        check("S23 接在帶註解的分隔線(--- # second rule)後面的第二條規則 → rc1、點名 cs-zz-second、不印通過",
              code == 1 and ("sgconfig.yml: 掃描工具載入了自檢沒讀到的規則:cs-zz-second" + hint.format(d="rules")) in out.splitlines() and "通過" not in out,
              f"rc={code} {out[-400:]}")
        root = _cspack_copy()
        roots.append(root)
        outside = root / "elsewhere.yml"
        outside.write_text(rule("cs-zz-link"), encoding="utf-8")
        (root / _CSPACK_REL / "rules" / "cs-zz-link.yml").symlink_to(outside)
        (root / _CSPACK_REL / "rules-unwired" / "cs-zz-off.yml").write_text(rule("cs-zz-off", sev="off"), encoding="utf-8")
        code, out = _cspack_cli(root, sg)
        check("S23 規則檔是指到別處的符號連結(掃描工具不載)→ rc1、「sgconfig.yml: 自檢讀到、掃描工具卻沒載入的規則:cs-zz-link」",
              code == 1 and "sgconfig.yml: 自檢讀到、掃描工具卻沒載入的規則:cs-zz-link" in out.splitlines(), f"rc={code} {out[-500:]}")
        check("S23 停放級一條嚴重度 off 的規則 → 「sgconfig-unwired.yml: 自檢讀到、掃描工具卻沒載入的規則:cs-zz-off」",
              "sgconfig-unwired.yml: 自檢讀到、掃描工具卻沒載入的規則:cs-zz-off" in out.splitlines(), out[-500:])
        root = _cspack_copy()
        roots.append(root)
        real = _os.path.realpath(sg)
        no_inspect = _cssec_fake_sg(root, 'for a in "$@"; do if [ "$a" = "--inspect" ]; then echo "error: unexpected argument \'--inspect\' found" >&2; '
                                    f'echo "" >&2; echo "Usage: ast-grep scan [OPTIONS] [PATHS]..." >&2; exit 2; fi; done\nexec "{real}" "$@"\n')
        code, out = _cspack_cli(root, no_inspect)
        tail = ";常見原因:規則檔寫壞、掃描逾時、ast-grep 跑不起來,或這一版沒有 --inspect entity):沒核對到,不算檢查過"
        want = [f"<pack>: {cfg} 問不到實際載入的規則清單(ast-grep 結束碼 2,它說:error: unexpected argument '--inspect' found / "
                f"Usage: ast-grep scan [OPTIONS] [PATHS]...{tail}" for cfg in _CSSEC_CFGS]
        check("S23 掃描工具不認得 --inspect(替身)→ rc1、三份設定檔各一行「問不到實際載入的規則清單(結束碼 2,它說:…)」、不印通過",
              code == 1 and all(w in out.splitlines() for w in want) and "通過" not in out, f"rc={code} {out[-700:]}")
        only_fail = _cssec_fake_sg(root, "exit 1\n")
        code, out = _cspack_cli(root, only_fail)
        check("S23 --sg 指到只會失敗的腳本 → rc1、三份設定檔各一行「…(ast-grep 結束碼 1,沒有印出規則清單;常見原因:…)」、不印通過",
              code == 1 and all(f"<pack>: {cfg} 問不到實際載入的規則清單(ast-grep 結束碼 1,沒有印出規則清單{tail}" in out.splitlines() for cfg in _CSSEC_CFGS)
              and "通過" not in out, f"rc={code} {out[-700:]}")
        (root / _CSPACK_REL / "rules-unwired" / "cs-zz-bad.yml").write_text(rule("cs-zz-bad").replace("rule:", "rulez:"), encoding="utf-8")
        code, out = _cspack_cli(root, sg)
        asked = [ln for ln in out.splitlines() if "問不到實際載入的規則清單" in ln]
        check("S23 一支寫壞的規則檔(rule: 打成 rulez:)讓停放設定整份載入失敗 → rc1、「問不到」那一行帶出那支檔的檔名,另兩份設定照常比",
              code == 1 and len(asked) == 1 and asked[0].startswith("<pack>: sgconfig-unwired.yml 問不到實際載入的規則清單(") and "cs-zz-bad.yml" in asked[0]
              and "通過" not in out, f"rc={code} {asked} {out[-300:]}")
        root = _cspack_copy()
        roots.append(root)
        ec = root / _CSPACK_REL / "rules" / "cs-empty-catch.yml"
        first = ec.read_text(encoding="utf-8").splitlines()[0]
        ec.write_text("﻿" + ec.read_text(encoding="utf-8"), encoding="utf-8")
        (root / _CSPACK_REL / "rules" / "cs-zz-empty.yml").write_text("", encoding="utf-8")
        (root / _CSPACK_REL / "rules" / "cs-zz-comment-only.yml").write_text("# 只有註解\n", encoding="utf-8")
        code, out = _cspack_cli(root, sg)
        check("S23 既有規則檔只是檔頭多了 BOM(第一行是註解)、多一支空檔與一支只有註解的規則檔 → 照常通過、印 17 條",
              first.startswith("#") and code == 0 and "告警規則包自檢通過:17 條規則" in out, f"rc={code} {out[-400:]}")
        cfg0 = _cspack_repo() / _CSPACK_REL / "sgconfig.yml"
        got = _ktpack().loaded_rule_ids(str(root / "no-such-sg"), cfg0)
        check("S23 --sg 指的執行檔不在(函式層)→ 問不到,原因是「ast-grep 跑不起來(FileNotFoundError)」", got == (None, "ast-grep 跑不起來(FileNotFoundError)"), str(got))
        noisy = _cssec_fake_sg(root, "printf 'sg: entity|rule|x: finalSeverity=Warning\\n\\n\\033[31mError: %s\\033[0m\\tend\\nsecond\\nthird\\n' "
                                     f"{'x' * 300} >&2\nexit 1\n")
        got = _ktpack().loaded_rule_ids(noisy, cfg0)
        check("S23 掃描工具的錯誤文字帶色碼、控制字元、超過 240 字、多於兩行(替身,函式層)→ 色碼拿掉、每行截到 240 字加「…」、只帶頭兩行、跳過 sg: 開頭與空行",
              got == (None, "ast-grep 結束碼 1,它說:Error: " + "x" * 233 + "… / second"), str(got)[:400])
        listing = ("printf 'sg: summary|project: isProject=true,projectDir=/x\\nsg: entity|rule|cs-zz-a: finalSeverity=Warning\\n"
                   "sg: entity|file|sgconfig.yml: language=Yaml,appliedRuleCount=0\\nsg: summary|rule: effectiveRuleCount=%s,skippedRuleCount=0\\n' {n} >&2\n")
        got = _ktpack().loaded_rule_ids(_cssec_fake_sg(root, listing.format(n=1)), cfg0)
        check("★對照★ 替身照真實輸出的形狀印一條規則、條數 1 → 讀得出清單", got == ({"cs-zz-a"}, None), str(got))
        got = _ktpack().loaded_rule_ids(_cssec_fake_sg(root, listing.format(n=2)), cfg0)
        check("S23 印出來的規則名稱數(1)跟摘要行的 effectiveRuleCount(2)對不上(替身,函式層)→ 當成問不到、不拿半份清單去比",
              got == (None, "ast-grep 結束碼 0,沒有印出規則清單"), str(got))
        hang = _cssec_fake_sg(root, 'prev=""; for a in "$@"; do if [ "$prev" = "--inspect" ] && [ "$a" = "entity" ]; then exec sleep 30; fi; prev="$a"; done\n'
                              f'exec "{real}" "$@"\n')
        m2 = _ktpack()
        m2.SCAN_TIMEOUT = 3
        real_popen, asked = subprocess.Popen, []

        def count_popen(argv, *a, **k):     # 數卡住的那種問法開了幾次程序(每多問一份就多等滿一次上限),不看用了幾秒
            asked.append(list(argv))
            return real_popen(argv, *a, **k)
        subprocess.Popen = count_popen
        try:
            got = m2._alert_loaded_problems(hang, _cspack_repo() / _CSPACK_REL, m2.alert_load_rules(_cspack_repo() / _CSPACK_REL))
        finally:
            subprocess.Popen = real_popen
        n_hang = sum(str(a[0]) == str(hang) and "entity" in a for a in asked)
        whys = [b.split("(", 1)[1].split(";", 1)[0] for _a, b in got]
        check("S23 只有 --inspect entity 卡住(逾時臨時設 3 秒,函式層)→ 第一份「掃描逾時(3 秒)」、後兩份「前面的掃描已經逾時,這一份沒再問」、卡住的那種問法只開 1 次程序",
              whys == ["掃描逾時(3 秒)", "前面的掃描已經逾時,這一份沒再問", "前面的掃描已經逾時,這一份沒再問"] and n_hang == 1, f"{n_hang} 次 {got}")
        no_entity = _cssec_fake_sg(root, 'prev=""; for a in "$@"; do if [ "$prev" = "--inspect" ] && [ "$a" = "entity" ]; then '
                                   f'echo "error: no entity" >&2; exit 2; fi; prev="$a"; done\nexec "{real}" "$@"\n')
        chk = str(_cspack_repo() / _KTPACK_REL / "check.py")
        kt = [subprocess.run([sys.executable, chk, "--sg", s], capture_output=True, text=True, timeout=300, check=False) for s in (sg, no_entity)]
        check("S23 Kotlin 整套自檢(不帶 --alert-pack)不問 --inspect entity:用只擋這個參數的替身跑,離開碼與輸出跟用真的 ast-grep 一樣",
              kt[0].returncode == kt[1].returncode == 0 and kt[0].stdout == kt[1].stdout and kt[0].stderr == kt[1].stderr and "問題 0 個" in kt[0].stdout,
              f"{kt[0].returncode} {kt[1].returncode} {kt[1].stdout[-200:]} {kt[1].stderr[-200:]}")
        code, out = _cspack_cli(_cspack_repo(), no_entity)
        check("★對照★ 同一支替身拿去跑告警包自檢 → rc1、問不到(證明替身真的擋得到 --inspect entity)", code == 1 and "問不到實際載入的規則清單" in out, f"rc={code} {out[-300:]}")
    finally:
        for x in roots:
            _sh.rmtree(x, ignore_errors=True)


def _cs_recipe_format_problems(cmd):
    """[S20] 回合結束範本命令的輸出格式 → 問題清單:--format 的值恰為 sarif(寫成 --format sarif 或 --format=sarif)、兩種寫法合計恰好一次、
    沒有 --json(含 --json=值)。白名單對這三件事都不設限,而 ast-grep 只收 github、sarif,寫錯就是每回合「沒檢查到、自動放行」。"""
    import shlex as _shlex
    toks = _shlex.split(cmd)
    vals = [toks[i + 1] if i + 1 < len(toks) else None for i, t in enumerate(toks) if t == "--format"]
    vals += [t.split("=", 1)[1] for t in toks if t.startswith("--format=")]
    probs = []
    if len(vals) != 1:
        probs.append(f"--format 要恰好出現一次,現在 {len(vals)} 次")
    probs += [f"--format 的值要是 sarif,現在是 {v}" for v in vals if v != "sarif"]
    if any(t == "--json" or t.startswith("--json=") for t in toks):
        probs.append("命令裡不能有 --json(跟 --format 衝突,ast-grep 直接以 2 結束)")
    return probs


# ★否定詞表★(計劃範圍 9;t_csharp_idioms_skill_no_contradiction 用):技能文件提到覆核或停放設定檔的子句,要帶這裡其中一個詞。
# 規則升到覆核級、技能文件要講怎麼宣告 sgconfig-review.yml 時,這支測試會紅——那是測試該跟著改的時候:
# 改這張表與圍欄那一條(把 sgconfig-review.yml 從 _CSSKILL_UNWIRED_CFGS 拿掉),不是把文件寫回去(計劃附錄 G)。
_CSSKILL_NEG_WORDS = ("不要接", "不要宣告", "不接閘", "不會載到", "不要寫進")
_CSSKILL_UNWIRED_CFGS = ("sgconfig-review.yml", "sgconfig-unwired.yml")
_CSSKILL_BUILD_DIRS = ("`obj/`", "`bin/`")
_CSSKILL_DIR_GLOBS = ("**/obj/**", "**/bin/**")


def _cs_skill_contradiction_problems(skill, catalog):
    """[S21] 技能文件與型錄〈告警型錄〉節的負向斷言 → 問題清單(一張列得出來的黑名單,不宣稱擋得住所有矛盾)。
    技能文件整份以句號、分號、換行切成子句:提到覆核或停放設定檔的子句要帶一個否定詞;任何 json 圍欄裡不准出現這兩個檔名;
    提到 `obj/` 或 `bin/` 的子句要同時提到 .gitignore;技能文件與型錄〈告警型錄〉節都不准出現 **/obj/**、**/bin/**。
    ★已知擋不到★(照實釘在測試裡):相反的話接在同一個子句裡(「不要接,除非想多看幾條」);用別的說法指那兩份設定檔或建置資料夾。"""
    import re as _re
    m = _ktpack()
    probs = []
    for clause in (c.strip() for c in _re.split(r"[。;\n]", skill)):
        if any(f in clause for f in _CSSKILL_UNWIRED_CFGS) and not any(w in clause for w in _CSSKILL_NEG_WORDS):
            probs.append(f"技能文件這個子句提到覆核或停放設定檔、卻沒有否定詞(缺的是否定詞;詞表在測試的 _CSSKILL_NEG_WORDS,"
                         f"設定檔名單在 _CSSKILL_UNWIRED_CFGS):{clause[:120]}")
        if any(d in clause for d in _CSSKILL_BUILD_DIRS) and ".gitignore" not in clause:
            probs.append(f"技能文件這個子句提到建置資料夾、卻沒提 .gitignore(缺的是 .gitignore;資料夾名單在測試的 _CSSKILL_BUILD_DIRS):{clause[:120]}")
    for body in _re.findall(r"```json\n(.*?)```", skill, _re.S):
        for f in _CSSKILL_UNWIRED_CFGS:
            if f in body:
                probs.append(f"技能文件的 json 圍欄裡出現 {f}(範本只准指到接閘設定;檔名名單在測試的 _CSSKILL_UNWIRED_CFGS):{body.strip()[:120]}")
    for where, text in (("技能文件", skill), ("型錄〈告警型錄〉節", m._section(catalog, "告警型錄") or "")):
        probs += [f"{where}出現 {g}(規則層 ignores 不用資料夾名;樣式名單在測試的 _CSSKILL_DIR_GLOBS)" for g in _CSSKILL_DIR_GLOBS if g in text]
    return probs


def t_csharp_idioms_skill_no_contradiction():
    """[S21] 技能文件的負向斷言:現文 0 個問題;另起一個子句叫人把 sgconfig-unwired.yml 或 sgconfig-review.yml 接上、多貼一個指到這兩份設定的
    json 範本、補一句說規則會略過 `obj/`、`bin/` 而沒提 .gitignore → 各自紅,訊息印出是哪個子句、缺的是哪一類詞、詞表在測試的哪個常數。
    預期值:計劃範圍 9 與預期值表 S21(改壞甲、丙、戊、覆核級宣告句會紅;同一個子句裡接相反的話是已知漏,照實釘成不紅)。
    翻紅釘:不查否定詞 → 甲與覆核句紅;不查 json 圍欄 → 戊紅;不查 .gitignore → 丙紅。"""
    print("t_csharp_idioms_skill_no_contradiction")
    repo = _cspack_repo()
    skill = _skill_doc_text(repo, _CSSKILL_REL)
    cat = (repo / _CSCAT_REL).read_text(encoding="utf-8")
    got = _cs_skill_contradiction_problems(skill, cat)
    check("S21 技能文件與型錄現文 0 個問題", got == [], str(got)[:600])
    anchor = "誤報還沒量夠,不要接;"
    check("S21 前置:技能文件有「誤報還沒量夠,不要接;」那一句(改壞從它後面接)", skill.count(anchor) == 1, str(skill.count(anchor)))
    got = _cs_skill_contradiction_problems(skill.replace(anchor, anchor + "急的話可以把 `sgconfig-unwired.yml` 也寫進去;"), cat)
    check("★改壞甲★ 另起子句「急的話可以把 sgconfig-unwired.yml 也寫進去」→ 紅,印出那個子句、說缺否定詞、指到詞表常數",
          len(got) == 1 and "急的話可以把 `sgconfig-unwired.yml` 也寫進去" in got[0] and "缺的是否定詞" in got[0] and "_CSSKILL_NEG_WORDS" in got[0], str(got)[:400])
    got = _cs_skill_contradiction_problems(skill + "\n規則升到覆核級之後,在 `lint.json` 多寫一條指到 `sgconfig-review.yml` 的命令。\n", cat)
    check("★改壞★ 多一句講怎麼宣告 sgconfig-review.yml(沒有否定詞)→ 紅,訊息指到詞表常數", len(got) == 1 and "sgconfig-review.yml" in got[0]
          and "_CSSKILL_NEG_WORDS" in got[0] and "_CSSKILL_UNWIRED_CFGS" in got[0], str(got)[:400])
    got = _cs_skill_contradiction_problems(skill + "\n其實規則也會略過 `obj/` 底下的檔。\n", cat)
    check("★改壞丙★ 補一句「其實規則也會略過 `obj/` 底下的檔」→ 紅,說缺 .gitignore", len(got) == 1 and "缺的是 .gitignore" in got[0] and "`obj/`" in got[0],
          str(got)[:400])
    fence = '\n```json\n{"cs": ["ast-grep scan --config $HOME/harness/lumos-toolchain/configs/ast-grep/csharp/sgconfig-unwired.yml --format sarif {LINT_FILES}"]}\n```\n'
    got = _cs_skill_contradiction_problems(skill + fence, cat)
    check("★改壞戊★ 多貼一個指到 sgconfig-unwired.yml 的 json 範本 → 紅(圍欄那一條)", any("json 圍欄裡出現 sgconfig-unwired.yml" in p for p in got), str(got)[:400])
    got = _cs_skill_contradiction_problems(skill + "\n每條規則另加 `**/obj/**` 這個樣式。\n", cat)
    check("★改壞★ 技能文件出現 **/obj/** → 紅", any("技能文件出現 **/obj/**" in p for p in got), str(got)[:300])
    sec = _ktpack()._section(cat, "告警型錄") or ""
    got = _cs_skill_contradiction_problems(skill, cat.replace(sec, sec + "\n規則層 ignores 另加 `**/bin/**`。\n"))
    check("★改壞★ 型錄〈告警型錄〉節出現 **/bin/** → 紅", got == ["型錄〈告警型錄〉節出現 **/bin/**(規則層 ignores 不用資料夾名;樣式名單在測試的 _CSSKILL_DIR_GLOBS)"],
          str(got)[:300])
    got = _cs_skill_contradiction_problems(skill.replace(anchor, "誤報還沒量夠,不要接,除非想多看幾條;"), cat)
    check("★已知漏★ 相反的話接在同一個子句裡(「不要接,除非想多看幾條」)→ 不紅(照實釘成現況;計劃〈實務隱患〉)", got == [], str(got)[:300])


_CSCAT_INTRO_PINNED = ("代號只准往後加、不重用", "停放 = `rules-unwired/`(不接閘,量夠誤報才升)", "不用資料夾名",
                       "建置資料夾 `obj/`、`bin/` 靠消費專案的 `.gitignore`", "這幾個代號保留、不拿去編別的規則")
_CSCAT_RESERVED_PHRASE = "這幾個代號保留、不拿去編別的規則"


def _cs_alert_intro_problems(catalog):
    """[S22] 型錄〈告警型錄〉節首段的整句釘 → 問題清單。五句規矩各恰好一次;「這幾個代號保留…」那一句從「其中」起列的代號(「SGC-a 到 SGC-b」展開)
    要跟測試的保留代號常數 _CSSEC_RESERVED 是同一個集合;常數裡的代號不准出現在表列。每條問題都說該改哪一邊。"""
    import re as _re
    m = _ktpack()
    sec = m._section(catalog, "告警型錄")
    if sec is None:
        return ["型錄沒有〈告警型錄〉節"]
    intro = sec.split("\n| ", 1)[0]
    probs = [f"〈告警型錄〉節首段「{p}」出現 {intro.count(p)} 次,應恰好 1 次(改節首段那一句;真的要改規矩時改測試裡的整句清單 _CSCAT_INTRO_PINNED)"
             for p in _CSCAT_INTRO_PINNED if intro.count(p) != 1]
    sent = next((s for s in intro.split("。") if _CSCAT_RESERVED_PHRASE in s), None)
    if sent is not None and "其中" in sent:
        seg = sent.split(_CSCAT_RESERVED_PHRASE, 1)[0].rsplit("其中", 1)[1]
        listed = set()
        for a, b in _re.findall(r"SGC-(\d+) 到 SGC-(\d+)", seg):
            listed |= {f"SGC-{n}" for n in range(int(a), int(b) + 1)}
        listed |= set(_re.findall(r"SGC-\d+", seg))
        want = set(_CSSEC_RESERVED)
        if listed - want:
            probs.append(f"節首段保留代號那一句多列了 {'、'.join(sorted(listed - want, key=lambda c: int(c[4:])))}:常數 _CSSEC_RESERVED 裡沒有"
                         "(代號入包了就改節首段那一句;代號還保留著就改測試裡的常數 _CSSEC_RESERVED)")
        if want - listed:
            probs.append(f"常數 _CSSEC_RESERVED 裡的 {'、'.join(sorted(want - listed, key=lambda c: int(c[4:])))} 節首段保留代號那一句沒提到"
                         "(改節首段那一句把它列進去;那個代號已經入包就改測試裡的常數 _CSSEC_RESERVED)")
    elif sent is not None:
        probs.append("節首段保留代號那一句找不到「其中」(保留代號要寫成「其中 SGC-a、SGC-b 到 SGC-c …,這幾個代號保留…」;改節首段那一句)")
    for ln in sec.splitlines():
        if ln.startswith("| SGC-"):
            probs += [f"保留代號 {c} 出現在〈告警型錄〉表列(那個代號入包了就改測試裡的常數 _CSSEC_RESERVED 與節首段那一句;沒入包就改表列):{ln[:50]}"
                      for c in _CSSEC_RESERVED if _re.search(_re.escape(c) + r"(?!\d)", ln)]
    return probs


def t_csharp_alert_catalog_intro_pinned():
    """[S22] 型錄〈告警型錄〉節首段的五句規矩(代號不重用、停放的定義、ignores 不用資料夾名、建置資料夾靠 .gitignore、資安空號保留不拿去編別的規則)
    各恰好一次;節首段保留代號那一句列的代號(範圍寫法展開後)跟測試的保留代號常數是同一個集合(多一個少一個都算);常數裡的代號不出現在表列。
    失敗訊息指出要改節首段那一句、還是測試裡的常數或整句清單。「SGC-4 是第 5 層計劃的指標規則」那一句不釘(它不是保留代號,入包後由型錄表列與規則檔的比對守)。
    預期值:計劃範圍 9 與預期值表 S22。翻紅釘:拿掉一句 → 點名那一句;那一句出現兩次 → 點名次數 2;那一句少列 SGC-16 → 點名;
    那一句多列一個常數沒有的代號 → 點名;SGC-9 出現在表列 → 紅。"""
    print("t_csharp_alert_catalog_intro_pinned")
    cat = (_cspack_repo() / _CSCAT_REL).read_text(encoding="utf-8")
    got = _cs_alert_intro_problems(cat)
    check("S22 真型錄〈告警型錄〉節首段 0 個問題", got == [], str(got)[:600])
    guide = ("改節首段那一句", "改測試裡的常數", "改測試裡的整句清單")
    got = _cs_alert_intro_problems(cat.replace("不用資料夾名", "不看資料夾", 1))
    check("★改壞丁★ 節首段拿掉「不用資料夾名」→ 點名那一句、次數 0,訊息有指路", len(got) == 1 and "「不用資料夾名」出現 0 次" in got[0]
          and any(g in got[0] for g in guide), str(got)[:300])
    sent = "這幾個代號保留、不拿去編別的規則。"
    got = _cs_alert_intro_problems(cat.replace(sent, sent + "這幾個代號保留、不拿去編別的規則。", 1))
    check("★改壞★ 「這幾個代號保留、不拿去編別的規則」出現兩次 → 點名那一句與次數 2", len(got) == 1 and "「這幾個代號保留、不拿去編別的規則」出現 2 次" in got[0], str(got)[:300])
    lone = cat.replace("其中 SGC-9、SGC-16、SGC-19 到 SGC-25 編過號但沒入包(SGC-16 由分析器 ASP0001 涵蓋、不入包;其餘延後或等第二批補樣本)",
                       "其中 SGC-9、SGC-19 到 SGC-25 編過號但沒入包", 1)
    got = _cs_alert_intro_problems(lone)
    check("★改壞★ 那一句完全不提 SGC-16 → 只報一筆:常數裡的 SGC-16 沒被提到,訊息有指路", lone != cat and len(got) == 1
          and "_CSSEC_RESERVED 裡的 SGC-16" in got[0] and "沒提到" in got[0] and any(g in got[0] for g in guide), str(got)[:300])
    got = _cs_alert_intro_problems(cat.replace("SGC-19 到 SGC-25 編過號", "SGC-19 到 SGC-26 編過號", 1))
    check("★改壞★ 那一句的範圍多列到 SGC-26(等於常數少一個:第二批入包後只改了常數的反面)→ 點名多列了 SGC-26、指路",
          len(got) == 1 and "多列了 SGC-26" in got[0] and any(g in got[0] for g in guide), str(got)[:300])
    got = _cs_alert_intro_problems(cat.replace("| SGC-7 | `cs-auth-config-flag-false`", "| SGC-9 | `cs-auth-config-flag-false`", 1))
    check("★改壞★ 保留代號 SGC-9 出現在表列 → 紅、指路", len(got) == 1 and "保留代號 SGC-9 出現在〈告警型錄〉表列" in got[0] and any(g in got[0] for g in guide), str(got)[:300])
    got = _cs_alert_intro_problems(cat.replace("SGC-4 是第 5 層計劃的指標規則", "SGC-4 給指標規則用", 1))
    check("★對照★ 改掉「SGC-4 是第 5 層計劃的指標規則」那一句 → 不紅(這一句不釘)", "SGC-4 是第 5 層計劃的指標規則" in cat and got == [], str(got)[:300])


def t_lint_new_worktree_csharp():
    """[S6] lint.json 宣告 cs 用工具鏈 C# 包:回合內在既有空 catch 之外新增一處空 catch 與一處 async void → `lint-new --worktree --json` 回 blocked、
    只列新增那一處空 catch(既有的不列、tests/ 底下不掃、停放級的 async void 不報)。預期值:實測 T1 與預期值表 S6
    (T1 當時 async void 也放接閘所以報兩條;照分級表它停放,這裡只該報一條)。翻紅釘:cs-async-void 搬進 rules/ → 只列一處那條紅。"""
    print("t_lint_new_worktree_csharp")
    import shutil as _sh
    import time as _t
    sg = _ktpack_sg()
    if not sg:
        raise _SrcOnly("本機沒有 ast-grep,這支整支沒驗到(CI 有裝會照跑)")
    helper = Path(tempfile.mkdtemp(prefix="gctl-cswth-"))
    root, _git = _cswt_repo()
    try:
        since = _t.time()
        _lwt_put(root, "src/App/Svc.cs", _CSWT_OLD + _CSWT_NEW, since + 5)
        _lwt_put(root, "tests/App.Tests/SvcTests.cs", "namespace App.Tests;\npublic class SvcTests { void T() { try { } catch { } } }\n", since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json", path=_cswt_real_path(sg))
        j = _lwt_json(r)
        new = [(c.get("file"), c.get("line"), c.get("rule")) for c in j.get("new") or []]
        check("S6 新增一處空 catch → blocked、rc1", j.get("status") == "blocked" and r.returncode == 1, f"rc={r.returncode} {(r.stdout + r.stderr)[-800:]}")
        check("S6 只列新增那一處(既有的、tests/ 底下的、停放級的 async void 都不列)", new == [("src/App/Svc.cs", 8, "cs-empty-catch")], str(new))
        c0 = (j.get("new") or [{}])[0]
        check("S6 訊息帶型錄代號、附放行指令", str(c0.get("message", "")).startswith("[SGC-1]") and str(c0.get("waive_cmd", "")).startswith("lumos lint-waive "), str(c0))
        _lwt_put(root, "src/App/Svc.cs", _CSWT_OLD + _CSWT_NEW.replace("catch { }", "catch (System.Exception e) { System.Console.WriteLine(e); throw; }"), since + 6)
        r2 = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json", path=_cswt_real_path(sg))
        j2 = _lwt_json(r2)
        check("★對照★ 改成有處理的 catch → 不擋(clean、rc0)", j2.get("status") == "clean" and r2.returncode == 0, f"rc={r2.returncode} {j2}")
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        _sh.rmtree(root, ignore_errors=True)
