# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_csharp_starter:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve。
# ruff: noqa: F821

# ═══ C# 新專案起點就擋得住(Projects/CSharp新專案起點就擋得住_計劃)═══
# 假 dotnet:輸出格式照 SDK 10.0.405 實跑抄(2026-12-30)。它看專案檔裡的 <!--fake {...}--> 記號與★實際收到的參數★決定反應:
# 專案把稽核關掉、把警告當錯誤、只用自家來源時,少帶關鍵參數就會像真的一樣漏掉漏洞或還原失敗。
_CSS_FAKE = r'''#!__PY__
import json, os, re, sys, time
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
plan = json.load(open(os.path.join(base, "plan.json"), encoding="utf-8"))
a = sys.argv[1:]
with open(os.path.join(base, "calls.jsonl"), "a", encoding="utf-8") as f:
    f.write(json.dumps({"argv": a, "cwd": os.getcwd()}) + "\n")
if a[:1] == ["--version"]:
    if plan.get("version_rc"):
        print("A compatible .NET SDK was not found.")
        sys.exit(plan["version_rc"])
    print(plan.get("version", "10.0.405"))
    sys.exit(0)
major = int(plan.get("version", "10.0.405").split(".")[0])
proj = next(x for x in a if x.lower().endswith("proj"))
text = open(proj, encoding="utf-8").read()
m = re.search(r"<!--fake (.*?)-->", text, re.S)
fake = json.loads(m[1]) if m else {}
here = os.path.dirname(os.path.abspath(proj))
verb = a[0]


def die(rc, *lines):
    print("\n".join(lines))
    sys.exit(rc)


if verb == "restore":
    time.sleep(fake.get("restore_sleep", 0))
    if fake.get("restore_error"):
        die(1, f"{os.path.abspath(proj)} : error NU1101: {fake['restore_error']}", "Restore failed.")
    if "warnaserror" in fake.get("silence", []) and not {"-p:NuGetAudit=false", "-p:TreatWarningsAsErrors=false"} <= set(a):
        die(1, f"{os.path.abspath(proj)} : error NU1903: Warning As Error: known high severity vulnerability")
    die(0, "  Restored " + proj)
if verb == "list":
    if major >= 10 and "--no-restore" not in a and "warnaserror" in fake.get("silence", []):
        die(1, "error: Restore failed.")
    if major < 10 and "--no-restore" in a:
        die(1, "Unrecognized command or argument '--no-restore'.")
    if fake.get("offline"):
        die(1, "error: Unable to load the service index for source https://api.nuget.org/v3/index.json.")
    if fake.get("import_missing"):
        die(0, f'error: The imported project "{here}/no.props" was not found. {proj}')
    seen = "https://api.nuget.org/v3/index.json" in a and "--vulnerable" in a
    vul = fake.get("vulns", []) if seen or "source" not in fake.get("silence", []) else []
    top, trans = {}, {}
    for v in vul:
        if v["direct"] or "--include-transitive" in a:
            p = (top if v["direct"] else trans).setdefault(v["id"], {"id": v["id"], "resolvedVersion": v["version"], "vulnerabilities": []})
            p["vulnerabilities"].append({"severity": v["severity"], "advisoryurl": v.get("url", "https://github.com/advisories/" + v.get("ghsa", ""))})
    fw = {"framework": "net10.0", **({"topLevelPackages": list(top.values())} if top else {}), **({"transitivePackages": list(trans.values())} if trans else {})}
    out = {"version": 1, "parameters": "--vulnerable --include-transitive", "sources": ["https://api.nuget.org/v3/index.json"],
           "projects": [] if fake.get("unlisted") else [{"path": os.path.abspath(proj), **({"frameworks": [fw]} if top or trans else {})}]}
    if fake.get("problems"):
        out["problems"] = [{"project": os.path.abspath(proj), "level": "error", "text": t} for t in fake["problems"]]
    die(0, json.dumps(out, indent=2))
if verb == "msbuild":
    if fake.get("props_error"):
        die(1, f"{proj} : error MSB4019: {fake['props_error']}")
    refs = [os.path.normpath(os.path.join(here, r.replace("\\", "/"))) for r in re.findall(r'<ProjectReference Include="([^"]+)"', text)]
    die(0, json.dumps({"Properties": {"IsTestProject": "true" if "Microsoft.NET.Test.Sdk" in text else "",
                                      "UsingMicrosoftNETSdkWeb": "true" if "Microsoft.NET.Sdk.Web" in text else "", "TargetFramework": "net10.0", "TargetFrameworks": ""},
                       "Items": {"ProjectReference": [{"Identity": r, "FullPath": r} for r in refs]}}))
if verb == "test":
    time.sleep(fake.get("test_sleep", 0))
    if fake.get("test_build_error"):
        die(1, f"{here}/X.cs(1,1): error CS1002: {fake['test_build_error']}")
    d = a[a.index("--results-directory") + 1]
    os.makedirs(d, exist_ok=True)
    names = ["Every_endpoint_states_who_may_call_it", "No_endpoint_sends_a_table_row_as_is", "No_endpoint_accepts_a_table_row_as_is", "No_money_is_floating_point"]
    if not os.path.exists(os.path.join(here, "ApiGuardTests.cs")):
        die(0, "No test matches the given testcase filter")
    try:
        w = json.load(open(os.path.join(os.getcwd(), ".lumos", "lint-waivers.json"), encoding="utf-8"))["waivers"]
    except OSError:
        w = []
    keys = {x["key"] for x in w}
    log, red = a[a.index("--logger") + 1], bool(fake.get("test_rc"))
    for i, fw in enumerate(fake.get("frameworks", ["net10.0"])):      # 真的:每個框架各寫一份;指定了檔名就後寫的蓋掉先寫的
      rows = []
      for n in names:
        if n in fake.get("not_run", []) or (n in fake.get("not_run_in", {}).get(fw, [])):
            continue
        bad = [r for r in (fake.get("red", {}).get(n, []) if fw == fake.get("red_in", fw) else []) if r.split(" → ")[0] not in keys]
        msg = f"{len(bad)} 處要補:\n" + "\n".join("  " + r for r in bad) if bad else fake.get("throws", {}).get(n)
        red = red or bool(msg)
        esc = (msg or "").replace("&", "&amp;").replace("<", "&lt;")
        rows.append(f'<UnitTestResult testName="Shop.ApiGuardTests.{n}" outcome="{"Failed" if msg else "Passed"}">'
                    + (f"<Output><ErrorInfo><Message>{esc}</Message></ErrorInfo></Output>" if msg else "") + "</UnitTestResult>")
      with open(os.path.join(d, log.split("LogFileName=")[1] if "LogFileName=" in log else f"user_host_{fw}_{i}.trx"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?><TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010"><Results>' + "".join(rows) + "</Results></TestRun>")
    die(1 if red else 0, "done")
if verb == "build":
    if plan.get("probe_error"):
        die(1, f"{proj} : error NU1301: {plan['probe_error']}")
    src = open(os.path.join(here, "Probe.cs"), encoding="utf-8").read().splitlines()
    up, props, banned, rules = here, None, "", ""
    while up != os.path.dirname(up):
        up = os.path.dirname(up)
        f = os.path.join(up, "Directory.Build.props")
        if props is None and os.path.exists(f):
            props = open(f, encoding="utf-8").read()
            banned = open(os.path.join(up, "BannedSymbols.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(up, "BannedSymbols.txt")) else ""
        f = os.path.join(up, ".editorconfig")
        rules = (open(f, encoding="utf-8").read() if os.path.exists(f) else "") + rules
    hits = []
    for i, ln in enumerate(src, 1):
        for rule, word, pack in (("RS0030", "DateTime.Now;", "BannedApi"), ("MA0245", "(decimal)", "Meziantou"), ("VSTHRD002", ".Result", "Threading"),
                                 ("AsyncFixer03", "async void", "AsyncFixer"), ("RS0030", "db.ExecuteSqlRaw", "BannedApi")):
            ok = word in ln and pack in (props or "") and f"dotnet_diagnostic.{rule}.severity = warning" in rules
            if ok and (rule != "RS0030" or ("DateTime.Now" if "Now" in word else "ExecuteSqlRaw") in banned):
                hits.append(f"{here}/Probe.cs({i},9): warning {rule}: x [{proj}]")
    die(0, *hits, "Build succeeded.")
die(9, "unknown " + verb)
'''
_CSS_GHSA = "GHSA-5crp-9r3c-p9vr"
_CSS_GHSA2 = "GHSA-98g6-xh36-x2p7"
_CSS_SDK = '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework></PropertyGroup>%s</Project>\n'
_CSS_T = ("Every_endpoint_states_who_may_call_it", "No_endpoint_sends_a_table_row_as_is", "No_endpoint_accepts_a_table_row_as_is", "No_money_is_floating_point")


def _css_tool(**plan):
    helper = Path(tempfile.mkdtemp(prefix="gctl-css-tool-"))
    (helper / "bin").mkdir()
    exe = helper / "bin" / "dotnet"
    exe.write_text(_CSS_FAKE.replace("__PY__", sys.executable), encoding="utf-8")
    exe.chmod(0o755)
    (helper / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    (helper / "calls.jsonl").write_text("", encoding="utf-8")
    return helper


def _css_calls(helper, verb=None):
    rows = [json.loads(x) for x in (helper / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
    return [r for r in rows if verb is None or r["argv"][:1] == [verb]]


def _css_vuln(ghsa=_CSS_GHSA, pkg="Newtonsoft.Json", version="12.0.1", severity="High", direct=True, **kw):
    return {"id": pkg, "version": version, "severity": severity, "ghsa": ghsa, "direct": direct, **kw}


def _css_proj(web=False, test=False, refs=(), **fake):
    body = "".join(f'<ItemGroup><ProjectReference Include="{r}" /></ItemGroup>' for r in refs)
    if test:
        body += '<ItemGroup><PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.14.1" /></ItemGroup>'
    if fake:
        body += f"<!--fake {json.dumps(fake, ensure_ascii=False)}-->"
    return (_CSS_SDK % body).replace("Microsoft.NET.Sdk\"", "Microsoft.NET.Sdk.Web\"") if web else _CSS_SDK % body


def _css_repo(files, vuln=None, checks=None, push_main=True, **over):
    """main 上一筆(設定與檔案)、裸遠端;簽出 feat。放行檔照真專案進版控,只有帳本不進。"""
    cfg = {}
    if vuln:
        cfg["vuln_scan"] = {"gate": vuln, **over}
    if checks:
        cfg["dotnet_checks"] = {"gate": checks, **over}
    root = _nh_repo()
    _nh_git(root, "checkout", "-q", "-b", "main")
    _ss_commit(root, {**files, ".gitignore": "docs/.governance-log.jsonl\ndocs/.governance-local.jsonl\n"}, "base", cfg=cfg)
    _nh_git(root, "remote", "add", "origin", str(_ss_bare("gctl-css-remote-")))
    if push_main:
        assert _nh_git(root, "push", "-q", "-u", "origin", "main").returncode == 0
    _nh_git(root, "checkout", "-q", "-b", "feat")
    return root


def _css_no_dotnet():
    """只有 git 的 PATH:有的機器在 /usr/bin 就裝了 .NET(GitHub 的就是),要測「沒裝」得自己造出來。"""
    d = Path(tempfile.mkdtemp(prefix="gctl-css-none-"))
    (d / "git").symlink_to(shutil.which("git"))
    assert shutil.which("dotnet", path=str(d)) is None
    return str(d)


def _css_run(cmd, root, helper, *args, env=None, push=False, old=None):
    path = os.pathsep.join([str(helper / "bin"), "/usr/bin", "/bin", "/usr/sbin", "/sbin"]) if helper else _css_no_dotnet()
    e = {k: v for k, v in os.environ.items() if not k.startswith(("LUMOS_SKIP_", "GIT_"))}
    # 假工具不連網:代理指到沒人聽的埠,「試一次連線」馬上有答案,測試不靠外面的網路
    e.update(PATH=path, **({"HTTPS_PROXY": "http://127.0.0.1:9", "https_proxy": "http://127.0.0.1:9"} if helper and (helper / "plan.json").exists() else {}), **(env or {}))
    rng = f"{old or _ss_sha(root, 'main')}..{_ss_sha(root)}"
    return _cli_inproc([cmd, "--diff", rng, *(["--push-remote", "origin", "--pushed-ref", "refs/heads/feat"] if push else []), *args, "--repo", str(root)], e, root)


def _css_waive(root, key, *args, note="確認過這裡用不到有洞的那一段"):
    e = {k: v for k, v in os.environ.items() if not k.startswith(("LUMOS_SKIP_", "GIT_"))}
    return _cli_inproc(["lint-waive", key, "--note", note, *args, "--repo", str(root)], e, root)


def _css_day(n):
    import datetime
    return (datetime.datetime.now(datetime.timezone.utc).date() + datetime.timedelta(days=n)).isoformat()


def _css_events(root, gate):
    return [json.loads(ln) for f in (root / "docs").rglob("*.jsonl") for ln in f.read_text(encoding="utf-8").splitlines()
            if ln.startswith("{") and json.loads(ln).get("gate") == gate]


def t_vuln_blocks_known():
    """有已知漏洞的套件就擋:直接用的、間接帶進來的、低風險的、早就在主線這次沒改到的都算。"""
    tool = _css_tool()
    root = _css_repo({"src/a/a.csproj": _css_proj(vulns=[_css_vuln(severity="Low")]),
                      "src/b/b.csproj": _css_proj(vulns=[_css_vuln(_CSS_GHSA2, "System.Data.SqlClient", "4.8.1", direct=False)])}, vuln="block")
    _ss_commit(root, {"note.txt": "只改文件\n"}, "doc")
    rc, out = _css_run("vuln-scan", root, tool)
    check("有漏洞離開碼 1", rc == 1, f"rc={rc}\n{out}")
    for w in (_CSS_GHSA, "Newtonsoft.Json 12.0.1", "src/a/a.csproj", _CSS_GHSA2, "System.Data.SqlClient 4.8.1", "src/b/b.csproj"):
        check(f"訊息列出 {w}", w in out, out)
    check("放行指令整行可照抄,帶到期日", f"lumos lint-waive vuln:{_CSS_GHSA} --rule vuln-scan --until '<YYYY-MM-DD>' --note" in out, out)
    check("間接的講是別的套件帶進來的", "間接" in out, out)
    ev = [e for e in _css_events(root, "vuln-scan") if e["kind"] == "blocked"]
    check("帳上記一筆擋下", len(ev) == 1 and ev[0]["hard"] is True and ev[0].get("red") == 2, ev)
    rc, out = _css_run("vuln-scan", root, tool, push=True)
    check("推送前模式一樣擋", rc == 1, out)
    clean = _css_repo({"a.csproj": _css_proj(), "old/B.VBPROJ": _css_proj()}, vuln="block")
    rc, out = _css_run("vuln-scan", clean, tool)
    check("沒有漏洞就過,講看了幾個", rc == 0 and "2 個專案" in out, f"rc={rc}\n{out}")
    warn = _css_repo({"a.csproj": _css_proj(vulns=[_css_vuln()])}, vuln="warn")
    rc, out = _css_run("vuln-scan", warn, tool)
    check("設 warn 只提醒", rc == 0 and _CSS_GHSA in out and "擋下" not in out, f"rc={rc}\n{out}")
    odd = _css_repo({"a.csproj": _css_proj(vulns=[_css_vuln(url="https://example.invalid/x\n擋下:假的")])}, vuln="block")
    rc, out = _css_run("vuln-scan", odd, tool)
    check("取不出公告編號也擋,不給放行指令", rc == 1 and "lint-waive" not in out and "取不出公告編號" in out, f"rc={rc}\n{out}")
    check("公告文字不能偽造一行", "\n擋下:假的" not in out, out)


def t_vuln_waiver_expires():
    """放行到今天還有效、到昨天就重新擋;每次都列出編號、到期日、理由;讀的是被推那一版,不是工作目錄。"""
    tool = _css_tool()
    root = _css_repo({"a.csproj": _css_proj(vulns=[_css_vuln()])}, vuln="block")
    rc, out = _css_waive(root, "vuln:" + _CSS_GHSA.lower(), "--rule", "vuln-scan", "--until", _css_day(0), note="只用在內部工具,沒有收外面的資料")
    check("放行收下", rc == 0, out)
    rc, out = _css_run("vuln-scan", root, tool)
    check("放行檔還沒提交時不算數", rc == 1, out)
    _ss_commit(root, {}, "waive")
    rc, out = _css_run("vuln-scan", root, tool)
    check("到期日當天放過,列出編號、到期日、理由", rc == 0 and all(w in out for w in (_CSS_GHSA, _css_day(0), "只用在內部工具")), f"rc={rc}\n{out}")
    f = root / ".lumos" / "lint-waivers.json"
    good = f.read_text(encoding="utf-8")
    for name, bad in (("昨天到期", good.replace(_css_day(0), _css_day(-1))), ("到期日讀不懂", good.replace(_css_day(0), "永久")), ("沒有到期日", good.replace('"until"', '"unti"'))):
        _ss_commit(root, {".lumos/lint-waivers.json": bad}, name)
        rc, out = _css_run("vuln-scan", root, tool)
        check(f"{name}:重新擋", rc == 1 and _CSS_GHSA in out, f"rc={rc}\n{out}")
    rc, out = _css_waive(root, "vuln:" + _CSS_GHSA, "--rule", "vuln-scan", "--until", _css_day(9), note="又看過一次,還是只有內部用")
    rows = json.loads(f.read_text(encoding="utf-8"))["waivers"]
    check("到期後同一個編號能續,只留新的那筆", rc == 0 and [(r["key"], r["until"]) for r in rows if "until" in r] == [("vuln:" + _CSS_GHSA, _css_day(9))], rows)


def t_vuln_waive_needs_until():
    """漏洞放行一定要到期日與合法的公告編號;別種放行帶了到期日就拒收。拒收時放行檔不變。"""
    root = _css_repo({"a.csproj": _css_proj()}, vuln="block")
    f, k = root / ".lumos" / "lint-waivers.json", "vuln:" + _CSS_GHSA
    for name, key, args in (("沒帶到期日", k, []), ("日期不合法", k, ["--until", "2027-02-30"]), ("不是年月日", k, ["--until", "20270101"]), ("已過期", k, ["--until", _css_day(-1)]),
                            ("編號格式不對", "vuln:CVE-2024-1", ["--until", _css_day(5)]), ("編號少一段", "vuln:GHSA-5crp-9r3c", ["--until", _css_day(5)]),
                            ("別種放行帶到期日", "api:公開:GET /list", ["--until", _css_day(5)]), ("沒有這種守門檢查", "api:亂寫:GET /list", []),
                            ("沒有這處壞程式", "probe:亂寫", [])):
        rc, out = _css_waive(root, key, *args)
        check(f"{name}:拒收", rc == 2 and "擋下" in out and not f.exists(), f"rc={rc}\n{out}")


def t_vuln_project_cannot_silence():
    """專案自己把警告當錯誤、只用沒有漏洞資料的來源,都照樣查得到:參數要帶齊。SDK 9 不認得不還原的旗標,不能帶。"""
    files = {"a.csproj": _css_proj(vulns=[_css_vuln()], silence=["warnaserror", "source"])}
    for ver in ("10.0.405", "9.0.300"):
        tool = _css_tool(version=ver)
        rc, out = _css_run("vuln-scan", _css_repo(files, vuln="block"), tool)
        check(f"SDK {ver}:消音了照樣擋", rc == 1 and _CSS_GHSA in out, f"rc={rc}\n{out}")
    cwd = _css_calls(tool)[-1]["cwd"]
    check("工作樹路徑是真實路徑(經捷徑還原會漏掉專案引用帶進來的套件)", cwd == os.path.realpath(cwd), cwd)


def t_vuln_unknown_is_said():
    """沒真的查到就要講:本機放行(離開碼 3)、雲端 1。沒裝工具、SDK 太舊、時間到、連不上來源各講各的原因。"""
    ok = {"a.csproj": _css_proj()}
    cases = (("沒有 dotnet", ok, None, {}, "找不到可用的 dotnet("), ("SDK 太舊", ok, {"version": "6.0.100"}, {}, "太舊"), ("SDK 叫不動", ok, {"version_rc": 145}, {}, "SDK"),
             ("連不上來源", {"a.csproj": _css_proj(offline=True)}, {}, {}, "Unable to load"),
             ("時間到", {"a.csproj": _css_proj(restore_sleep=30)}, {}, {"budget_sec": 2}, "時間"),
             ("缺匯入檔時離開碼是 0", {"a.csproj": _css_proj(import_missing=True)}, {}, {}, "no.props"),
             ("結果裡沒有列到這個專案", {"a.csproj": _css_proj(unlisted=True)}, {}, {}, "沒有列到"),
             ("舊式套件清單", {"a.csproj": _css_proj(problems=["uses package.config for NuGet packages"]), "packages.config": "<packages/>\n"}, {}, {}, "這種寫法不支援"))
    for name, files, plan, over, word in cases:
        tool = None if plan is None else _css_tool(**plan)
        root = _css_repo(files, vuln="block", **over)
        rc, out = _css_run("vuln-scan", root, tool)
        check(f"{name}:本機離開碼 3,講沒查到與原因", rc == 3 and "沒查到" in out and word in out and "a.csproj" in out, f"rc={rc}\n{out}")
        ev = _css_events(root, "vuln-scan")
        check(f"{name}:帳上記沒檢查與幾項", [(e["kind"], e.get("undecided")) for e in ev] == [("skipped", 1)], ev)
        if name != "時間到":      # 雲端的時間上限比較長,另一支驗
            rc, out = _css_run("vuln-scan", root, tool, "--ci")
            check(f"{name}:雲端離開碼 1", rc == 1 and "沒查到" in out, f"rc={rc}\n{out}")
        check(f"{name}:不印出暫存工作樹的路徑", "lumos-dotnet-" not in out, out)


def t_vuln_one_bad_project_isolated():
    """一個專案查不了,別的照查;同一個專案又有漏洞又有別的問題也照擋。"""
    tool = _css_tool()
    bad = _css_proj(restore_error="Unable to find package Nope")
    root = _css_repo({"a/a.csproj": bad, "b/b.csproj": _css_proj()}, vuln="block")
    rc, out = _css_run("vuln-scan", root, tool)
    check("一個查不到、一個乾淨:放行並點名", rc == 0 and "沒查到" in out and "a/a.csproj" in out and "Unable to find package Nope" in out, f"rc={rc}\n{out}")
    ev = _css_events(root, "vuln-scan")
    check("帳上寫一項沒查到", [(e["kind"], e.get("undecided")) for e in ev] == [("passed", 1)], ev)
    check("雲端:有一項沒查到就 1", _css_run("vuln-scan", root, tool, "--ci")[0] == 1, "")
    root = _css_repo({"a/a.csproj": bad, "b/b.csproj": _css_proj(vulns=[_css_vuln()])}, vuln="block")
    rc, out = _css_run("vuln-scan", root, tool)
    check("別的專案有漏洞照擋,兩件都講", rc == 1 and _CSS_GHSA in out and "a/a.csproj" in out and "沒查到" in out, f"rc={rc}\n{out}")
    root = _css_repo({"a.csproj": _css_proj(vulns=[_css_vuln()], problems=["something else"])}, vuln="block")
    rc, out = _css_run("vuln-scan", root, tool)
    check("同一個專案又有漏洞又有問題照擋,兩件都講", rc == 1 and _CSS_GHSA in out and "something else" in out, f"rc={rc}\n{out}")


def t_vuln_off_and_strictest():
    """沒開、沒有 .NET 專案就不叫工具;分支上自己放寬照主線判;單次略過要留帳;設定讀不懂不能安靜變成沒開。"""
    tool = _css_tool()
    bad = {"a.csproj": _css_proj(vulns=[_css_vuln()])}
    rc, _out = _css_run("vuln-scan", _css_repo(bad), tool)
    check("沒寫設定:0、不叫工具", rc == 0 and not _css_calls(tool), _css_calls(tool))
    root = _css_repo({"a.py": "x = 1\n"}, vuln="block")
    rc, out = _css_run("vuln-scan", root, tool)
    check("沒有 .NET 專案:0、不叫工具", rc == 0 and not _css_calls(tool) and "沒有東西可查" in out, out)
    root = _css_repo(bad, vuln="block")
    _ss_commit(root, {}, "loosen", cfg={"vuln_scan": {"gate": "off"}})
    rc, out = _css_run("vuln-scan", root, tool, push=True)
    check("分支上關掉不算數", rc == 1 and _CSS_GHSA in out, f"rc={rc}\n{out}")
    rc, out = _css_run("vuln-scan", root, tool, push=True, env={"LUMOS_SKIP_VULN_SCAN": "1"})
    check("單次略過放行並留帳", rc == 0 and "略過" in out and any(e["kind"] == "skipped-env" for e in _css_events(root, "vuln-scan")), f"rc={rc}\n{out}")
    broken = _css_repo(bad)
    _ss_commit(broken, {".lumos/config.json": '{"vuln_scan": {"gate": "BLOCK"}}'}, "typo")
    rc, out = _css_run("vuln-scan", broken, tool)
    check("設定值寫錯要擋,不當成沒開", rc == 1 and "vuln_scan.gate" in out, f"rc={rc}\n{out}")
    rc, out = _css_run("vuln-scan", _css_repo(bad, vuln="block"), tool, "--ci", old="4b825dc642cb6eb9a060e54bf8d69288fbee4904")
    check("雲端第一次推送的起點是空樹,照查", rc == 1 and _CSS_GHSA in out, f"rc={rc}\n{out}")


def _css_cfg_files(drop=""):
    """新專案的檢查設定三支(真範本);drop:從 .editorconfig 拿掉含這個字的行。"""
    src = Path(GRAPHCTL).parent.parent / "configs" / "new-project" / "csharp"
    ed = (src / "analyzers.editorconfig").read_text(encoding="utf-8")
    return {"Directory.Build.props": (src / "Directory.Build.props").read_text(encoding="utf-8"), "BannedSymbols.txt": (src / "BannedSymbols.txt").read_text(encoding="utf-8"),
            ".editorconfig": "".join(ln for ln in ed.splitlines(True) if not drop or drop not in ln)}


def _css_app(drop="", test_ref=("../../src/App/App.csproj",), extra=None, **fake):
    return {**_css_cfg_files(drop), "src/App/App.csproj": _css_proj(web=True), "src/App/Program.cs": "// x\n",
            "tests/App.Tests/App.Tests.csproj": _css_proj(test=True, refs=test_ref, **fake), "tests/App.Tests/ApiGuardTests.cs": "// guard\n", **(extra or {})}


def t_dotnet_checks_block_and_unknown():
    """守門測試有一處紅就擋,不看這次改了什麼;沒都跑到、跑不起來、有網站沒人看是沒查到,不是通過。"""
    tool = _css_tool()
    rc, out = _css_run("dotnet-checks", _css_repo(_css_app(), checks="block"), tool)
    check("都好:0", rc == 0 and "沒查到" not in out, f"rc={rc}\n{out}")
    red = {_CSS_T[0]: ["api:公開:GET /list → 沒登入也打得到"], _CSS_T[1]: ["api:回應:GET /list → 直接把資料表 Order 送出去"]}
    root = _css_repo(_css_app(red=red), checks="block")
    _ss_commit(root, {"note.txt": "只改文件\n"}, "doc")
    rc, out = _css_run("dotnet-checks", root, tool, push=True)
    check("只改文件也照擋,兩處都列", rc == 1 and "沒登入也打得到" in out and "Order" in out, f"rc={rc}\n{out}")
    check("放行指令整行可照抄", "lumos lint-waive 'api:公開:GET /list' --rule dotnet-checks --note" in out, out)
    check("帳上記擋下", [e["kind"] for e in _css_events(root, "dotnet-checks")] == ["blocked"], _css_events(root, "dotnet-checks"))
    zero = _css_repo(_css_app(throws={_CSS_T[0]: "一個端點都沒列到:這支測試等於沒檢查"}), checks="block")
    check("一個端點都沒列到是紅", _css_run("dotnet-checks", zero, tool)[0] == 1, "")
    two = {"src/Admin/Admin.csproj": _css_proj(web=True)}
    own = {**two, "tests/Admin.Tests/Admin.Tests.csproj": _css_proj(test=True, refs=["../../src/Admin/Admin.csproj"]), "tests/Admin.Tests/ApiGuardTests.cs": "// guard\n"}
    rc, out = _css_run("dotnet-checks", _css_repo(_css_app(extra=own), checks="block"), tool)
    check("兩個網站各有一份:通過", rc == 0, f"rc={rc}\n{out}")
    gone = _css_app()
    del gone["tests/App.Tests/ApiGuardTests.cs"]
    cases = (("守門測試檔被刪", gone, {}, "App"), ("少跑一支", _css_app(not_run=[_CSS_T[3]]), {}, "金額"), ("測試建置失敗", _css_app(test_build_error="; expected"), {}, "; expected"),
             ("程式啟動不了", _css_app(throws={_CSS_T[0]: "System.InvalidOperationException : no connection string"}), {}, "no connection string"),
             ("測試逾時", _css_app(test_sleep=60), {"budget_sec": 6}, "時間"), ("另一個網站沒有自己的一份", _css_app(extra=two), {}, "Admin"),
             ("一份守門測試引用兩個網站", _css_app(test_ref=("../../src/App/App.csproj", "../../src/Admin/Admin.csproj"), extra=two), {}, "Admin"),
             ("專案屬性問不到", _css_app(extra={"src/Lib/Lib.csproj": _css_proj(props_error="missing sdk")}), {}, "missing sdk"))
    for name, files, over, word in cases:
        root = _css_repo(files, checks="block", **over)
        rc, out = _css_run("dotnet-checks", root, tool)
        check(f"{name}:本機 3,講沒查到與原因", rc == 3 and "沒查到" in out and word in out, f"rc={rc}\n{out}")
        if name != "測試逾時":
            check(f"{name}:雲端 1", _css_run("dotnet-checks", root, tool, "--ci")[0] == 1, "")
    root = _css_repo(_css_app(test_sleep=60), checks="block", budget_sec=8)
    _css_run("dotnet-checks", root, tool)
    check("測試逾時只用掉一半時間,壞程式照跑", _css_calls(tool)[-1]["argv"][0] == "build", _css_calls(tool)[-1])
    rc, out = _css_run("dotnet-checks", _css_repo(_css_app(), checks="block"), None)
    check("沒裝 dotnet:3", rc == 3 and "沒查到" in out and "找不到可用的 dotnet(" in out, f"rc={rc}\n{out}")
    warn = _css_repo(_css_app(red=red), checks="warn")
    check("設 warn:0", _css_run("dotnet-checks", warn, tool)[0] == 0, "")


def t_dotnet_checks_every_framework():
    """一次編好幾個框架的測試專案:每個框架各看一份結果,只在其中一個紅也擋;少一個、或測試指令說沒過卻沒有紅,是沒查到。"""
    tool, two = _css_tool(), ["net8.0", "net10.0"]
    red = {_CSS_T[0]: ["api:公開:App GET /list → 沒登入也打得到"]}
    rc, out = _css_run("dotnet-checks", _css_repo(_css_app(frameworks=two), checks="block"), tool)
    check("兩個框架都好:過", rc == 0, f"rc={rc}\n{out}")
    for fw in two:
        rc, out = _css_run("dotnet-checks", _css_repo(_css_app(frameworks=two, red=red, red_in=fw), checks="block"), tool)
        check(f"只有 {fw} 紅:擋,同一處只列一次", rc == 1 and out.count("沒登入也打得到") == 1, f"rc={rc}\n{out}")
        rc, out = _css_run("dotnet-checks", _css_repo(_css_app(frameworks=two, not_run_in={fw: [_CSS_T[3]]}), checks="block"), tool)
        check(f"{fw} 少跑一支:沒查到", rc == 3 and "金額" in out, f"rc={rc}\n{out}")
    rc, out = _css_run("dotnet-checks", _css_repo(_css_app(test_rc=1), checks="block"), tool)
    check("四支都綠但測試指令說沒過:沒查到,不是通過", rc == 3 and "測試指令說沒過" in out, f"rc={rc}\n{out}")


def t_dotnet_checks_scope_edges():
    """子模組、同名專案、專案自己放的捷徑、不相干的慢專案:都不能變成假的通過,也不能寫到專案外面。"""
    tool = _css_tool()
    inner = _css_repo({"a.csproj": _css_proj(vulns=[_css_vuln()])})
    for gate, cfg in (("vuln-scan", "vuln"), ("dotnet-checks", "checks")):
        root = _css_repo({"a.py": "x = 1\n"}, **{cfg: "block"})
        r = _nh_git(root, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(inner), "lib")
        check(f"{gate}:現場有子模組", r.returncode == 0, r.stderr)
        _ss_commit(root, {}, "sub")
        rc, out = _css_run(gate, root, tool)
        check(f"{gate}:專案都在子模組裡是沒查到,不是沒有東西可查", rc == 3 and "沒查到" in out and "子模組" in out and "沒有東西可查" not in out, f"rc={rc}\n{out}")
        check(f"{gate}:雲端 1", _css_run(gate, root, tool, "--ci")[0] == 1, "")
    same = _css_repo(_css_app(extra={"x/Admin/Admin.csproj": _css_proj(web=True), "y/Admin/Admin.csproj": _css_proj(web=True)}), checks="block")
    _css_waive(same, "api:涵蓋:x/Admin/Admin.csproj", "--rule", "dotnet-checks", note="內部後台只在內網開,另外有人工驗收")
    _ss_commit(same, {}, "waive")
    rc, out = _css_run("dotnet-checks", same, tool)
    check("兩個同名的網站:放行一個,另一個照樣講", rc == 3 and "y/Admin/Admin.csproj" in out and "'api:涵蓋:x/Admin/Admin.csproj'" not in out, f"rc={rc}\n{out}")
    away = Path(tempfile.mkdtemp(prefix="gctl-css-away-"))
    link = _css_repo(_css_app(), checks="block")
    (link / "src/App/.lumos-probe").symlink_to(away)
    _ss_commit(link, {}, "link")
    rc, out = _css_run("dotnet-checks", link, tool)
    check("專案自己放了指到外面的捷徑:外面一支檔都沒多、照樣查完", rc == 0 and not list(away.iterdir()), f"rc={rc} {list(away.iterdir())}\n{out}")
    red = {_CSS_T[0]: ["api:公開:App GET /list → 沒登入也打得到"]}
    slow = _css_repo(_css_app(red=red, extra={"a/Slow/Slow.csproj": _css_proj(restore_sleep=60)}), checks="block", budget_sec=12)
    rc, out = _css_run("dotnet-checks", slow, tool)
    check("排在前面的慢專案吃不掉守門測試的時間:紅照擋,慢的講沒查到", rc == 1 and "沒登入也打得到" in out and "a/Slow/Slow.csproj" in out, f"rc={rc}\n{out}")


def t_dotnet_gate_budget_and_errors():
    """雲端那次的時間上限至少五分鐘;輸出太大算沒查到;lumos 自己出錯要記一筆帳、單次略過照樣有效。"""
    tool, m = _css_tool(), _load_lumos_inproc()
    root = _css_repo({"a.csproj": _css_proj(restore_sleep=4)}, vuln="block", budget_sec=2)
    check("本機兩秒的上限:沒查到", _css_run("vuln-scan", root, tool)[0] == 3, "")
    rc, out = _css_run("vuln-scan", root, tool, "--ci")
    check("雲端不受那個短上限影響:查完", rc == 0 and "沒查到" not in out, f"rc={rc}\n{out}")
    ok = _css_repo({"a.csproj": _css_proj(vulns=[_css_vuln()])}, vuln="block")
    saved, m._DN_READ_MAX = m._DN_READ_MAX, 40
    try:
        rc, out = _css_run("vuln-scan", ok, tool)
    finally:
        m._DN_READ_MAX = saved
    check("輸出超過上限:沒查到,不是通過", rc == 3 and "沒查到" in out, f"rc={rc}\n{out}")

    def boom(*_a, **_k):
        raise RuntimeError("x")
    saved, m._dn_main = m._dn_main, boom
    try:
        rc, out = _css_run("vuln-scan", ok, tool)
        check("內部錯誤:本機 3、講沒查到", rc == 3 and "內部錯誤" in out, f"rc={rc}\n{out}")
        check("內部錯誤也記一筆", any("內部錯誤" in str(e) for e in _css_events(ok, "vuln-scan")), _css_events(ok, "vuln-scan"))
        check("內部錯誤:雲端 1", _css_run("vuln-scan", ok, tool, "--ci")[0] == 1, "")
        rc, out = _css_run("vuln-scan", ok, tool, env={"LUMOS_SKIP_VULN_SCAN": "1"})
        check("單次略過照樣有效", rc == 0 and "略過" in out, f"rc={rc}\n{out}")
    finally:
        m._dn_main = saved
    rc, out = _css_waive(ok, "choice-clause:Projects/x_計劃#S1", "--until", _css_day(5), note="不適用:這一條只能靠人看")
    check("整條放行帶到期日:拒收", rc == 2 and "--until" in out, f"rc={rc}\n{out}")


def t_guard_waiver_named():
    """放行只放那一處的那一條;閘每次列出名字與理由;整批標看過不含這三種。"""
    tool = _css_tool()
    red = {_CSS_T[0]: ["api:公開:GET /list → 沒登入也打得到"], _CSS_T[1]: ["api:回應:GET /list → 直接把資料表 Order 送出去"]}
    root = _css_repo(_css_app(red=red), checks="block")
    rc, out = _css_waive(root, "api:公開:GET /list", "--rule", "dotnet-checks", note="給合作夥伴看的公開目錄頁")
    check("放行收下", rc == 0, out)
    _ss_commit(root, {}, "waive")
    rc, out = _css_run("dotnet-checks", root, tool)
    check("同一個端點的另一條照擋", rc == 1 and "api:回應:GET /list" in out and "沒登入也打得到" not in out, f"rc={rc}\n{out}")
    check("列出放行的名字與理由", "api:公開:GET /list" in out and "給合作夥伴看的公開目錄頁" in out, out)
    two = _css_repo(_css_app(extra={"src/Admin/Admin.csproj": _css_proj(web=True)}), checks="block")
    _css_waive(two, "api:涵蓋:src/Admin/Admin.csproj", "--rule", "dotnet-checks", note="內部後台只在內網開,另外有人工驗收")
    _ss_commit(two, {}, "waive")
    rc, out = _css_run("dotnet-checks", two, tool)
    check("沒有守門測試的網站可以放行,照樣點名", rc == 0 and "api:涵蓋:src/Admin/Admin.csproj" in out and "內部後台" in out, f"rc={rc}\n{out}")
    m = _load_lumos_inproc()
    keys = ("vuln:" + _CSS_GHSA, "api:公開:GET /list", "probe:金額", "plain1", "efmig:loss:x", "secret:x", "contract:x", "choice-file:x")
    parts = m._lint_waivers_split({k: {"key": k} for k in keys})
    check("放行檔分類:漏洞與起點檢查各一份,前七份順序不動", [sorted(p) for p in parts]
          == [["plain1"], [], [], ["secret:x"], ["contract:x"], ["choice-file:x"], ["efmig:loss:x"], ["vuln:" + _CSS_GHSA], ["api:公開:GET /list", "probe:金額"]], parts)
    f = root / ".lumos" / "lint-waivers.json"
    f.write_text(json.dumps({"waivers": [{"key": k, "reason": "r", "origin": "ai"} for k in keys]}), encoding="utf-8")
    saved, m._confirm_tty = m._confirm_tty, lambda *a, **k: True
    try:
        rc, out = _cli_inproc(["lint-waive", "--ack", "--all", "--repo", str(root)], dict(os.environ), root)
    finally:
        m._confirm_tty = saved
    left = [r["key"] for r in json.loads(f.read_text(encoding="utf-8"))["waivers"] if not r.get("acked")]
    check("整批標看過跳過這三種,講還剩幾筆", rc == 0 and left == [*keys[:3], "efmig:loss:x", "secret:x", "contract:x"] and "漏洞" in out and "C# 起點檢查" in out, f"{left}\n{out}")
    # 指定一筆要逐筆看的又加 --all:問句要講裡面有它,不能只叫「新增告警放行」就一起標掉;只有一類時照那一類講(代碼審第 4 輪)
    asked = []
    for argv, says in ((["secret:x", "--ack", "--all"], "其中有要逐筆看的"), (["secret:x", "--ack"], "確定不是真的秘密"), (["--ack", "--all"], "新增告警放行")):
        f.write_text(json.dumps({"waivers": [{"key": k, "reason": "r", "origin": "ai"} for k in ("plain1", "secret:x", "vuln:" + _CSS_GHSA)]}), encoding="utf-8")
        saved, m._confirm_tty = m._confirm_tty, lambda q, **k: asked.append(q)
        try:
            m._lint_waive_ack(root, argv[0] if argv[0] != "--ack" else None, "--all" in argv)
        finally:
            m._confirm_tty = saved
        check(f"標看過的問句 {' '.join(argv)} → 講「{says}」", bool(asked) and says in asked[-1], asked)
    _f, back = m._lint_waivers_doctor_bits({k: {"key": k} for k in keys})
    check("健檢分開數", any("套件漏洞放行 1 條" in b for b in back) and any("C# 起點檢查放行 2 條" in b for b in back) and "放行清單有 1 條" in back[0], back)
    kinds = {e.get("scope") for e in _css_events(root, "lint-new")} | {e.get("scope") for e in _css_events(two, "lint-new")}
    check("治理帳帶自己的範圍", kinds == {"dotnet-checks"}, kinds)


def t_probe_miss_is_unchecked():
    """必中的壞程式少中一處就是沒查到,講哪個專案少哪一處;守門測試有紅時照擋;結束後不留東西。"""
    tool = _css_tool()
    root = _css_repo(_css_app(drop="MA0245"), checks="block")
    rc, out = _css_run("dotnet-checks", root, tool)
    check("少一條規則:3,點名專案與哪一處", rc == 3 and "src/App/App.csproj" in out and "金額" in out and "時鐘" not in out, f"rc={rc}\n{out}")
    check("給得出放行指令", "lumos lint-waive 'probe:金額' --rule dotnet-checks" in out, out)
    check("雲端 1", _css_run("dotnet-checks", root, tool, "--ci")[0] == 1, "")
    check("專案資料夾沒有多東西", _nh_git(root, "status", "--porcelain", "--ignored", "--", "src", "tests").stdout == "" and not list(root.rglob(".lumos-probe*")), "")
    red = _css_repo(_css_app(drop="MA0245", red={_CSS_T[0]: ["api:公開:GET /x → 沒登入也打得到"]}), checks="block")
    rc, out = _css_run("dotnet-checks", red, tool)
    check("守門測試同時有紅:擋,兩件都講", rc == 1 and "金額" in out, f"rc={rc}\n{out}")
    sub = _css_repo(_css_app(extra={"src/Directory.Build.props": "<Project/>\n"}), checks="block")
    rc, out = _css_run("dotnet-checks", sub, tool)
    check("子資料夾另有一份建置設定、分析器失效:五處都少", rc == 3 and all(w in out for w in ("時鐘", "金額", "等結果", "沒人等", "SQL")), f"rc={rc}\n{out}")
    _css_waive(root, "probe:金額", "--rule", "dotnet-checks", note="這個專案不碰錢,只有感測器讀數")
    _ss_commit(root, {}, "waive")
    rc, out = _css_run("dotnet-checks", root, tool)
    check("放行那一處就不算少中,照樣列出", rc == 0 and "probe:金額" in out and "只有感測器讀數" in out, f"rc={rc}\n{out}")
    broke = _css_tool(probe_error="Unable to load the service index")
    rc, out = _css_run("dotnet-checks", _css_repo(_css_app(), checks="block"), broke)
    check("小專案自己建置失敗:3,附原因", rc == 3 and "Unable to load the service index" in out, f"rc={rc}\n{out}")
    lib = _css_repo({**_css_cfg_files(), "src/Lib/Lib.csproj": _css_proj()}, checks="block")
    n = len(_css_calls(tool, "build"))
    check("沒有網站的專案只跑壞程式", _css_run("dotnet-checks", lib, tool)[0] == 0 and len(_css_calls(tool, "build")) == n + 1, "")


# ── 起始檔 ──
_CSS_STARTER = ("App.slnx", ".gitignore", "src/App/App.csproj", "src/App/Program.cs", "tests/App.Tests/App.Tests.csproj", "tests/App.Tests/ApiGuardTests.cs")
_CSS_MARK = "範本產生,還沒有人看過"
_CSS_NEW_STEPS = ("套件漏洞", "守門測試與必中的壞程式")
_CSS_HOME = "docs/p-knowledge/Systems/App 入口.md"


def _css_fake_sdk(b, sdks="10.0.405 [/x]"):
    f = b.bin / "dotnet"
    f.write_text(f"#!/bin/sh\necho '{sdks}'\n", encoding="utf-8")
    f.chmod(0o755)


def _css_config(b):
    return json.loads((b.p / ".lumos/config.json").read_text(encoding="utf-8"))


def t_starter_written_and_marked():
    """空專案選 C# 初始化:起始檔全寫、兩道檢查設成會擋,每一支、家筆記與第一份計劃都標「範本產生」;不寫任何放行、簽核或答案。"""
    def go(b):
        _css_fake_sdk(b)
        out = b.init("--name", "p", "--stack", "csharp")
        check("起始檔都在", [f for f in _CSS_STARTER if not (b.p / f).is_file()] == [], out[:1500])
        plan = "docs/p-knowledge/Projects/第一個功能_計劃.md"
        check("每一支都標範本產生", [f for f in (*_CSS_STARTER, _CSS_HOME, plan) if _CSS_MARK not in (b.p / f).read_text(encoding="utf-8")] == [], "")
        check("起始檔的標記在第一行", [f for f in _CSS_STARTER if _CSS_MARK not in (b.p / f).read_text(encoding="utf-8").splitlines()[0]] == [], "")
        cfg = _css_config(b)
        check("兩道檢查設成會擋", cfg["vuln_scan"] == {"gate": "block"} and cfg["dotnet_checks"] == {"gate": "block"}, str(cfg))
        check("沒有放行檔", not (b.p / ".lumos/lint-waivers.json").exists())
        text = (b.p / plan).read_text(encoding="utf-8")
        check("第一份計劃的題目還等人答", "status: 待人" in text and "已決" not in text.split("---")[1], text[:900])
        prog = (b.p / "src/App/Program.cs").read_text(encoding="utf-8")
        check("整站預設要登入,健康檢查明寫公開", "SetFallbackPolicy" in prog and "RequireAuthenticatedUser" in prog and re.search(r'MapGet\("/health".*AllowAnonymous\(\)', prog), prog)
        check("守門測試的放行指令用對規則名", "--rule dotnet-checks" in (b.p / _CSS_STARTER[-1]).read_text(encoding="utf-8"))
        check("有 SDK 時不說建置不了", "建置不了" not in out, out[:1500])
        b.commit()
        r = b.lumos("home", "check", "--diff", f"{_NPJ_TREE}..HEAD")
        check("每支程式檔都有家", r.returncode == 0, r.stdout + r.stderr)
    _npj(go)

    def kotlin(b):
        b.init("--name", "p", "--stack", "kotlin")
        cfg = _css_config(b)
        check("只選 Kotlin:C# 起始檔一支都沒有,守門測試那道沒開", not any((b.p / f).exists() for f in _CSS_STARTER[2:]) and "dotnet_checks" not in cfg, str(cfg))
        check("只選 Kotlin:套件漏洞照樣開成擋(查的是 Gradle 鎖定檔)", cfg.get("vuln_scan") == {"gate": "block"}, str(cfg))
    _npj(kotlin)


def t_starter_never_half():
    """要嘛全寫、要嘛一支都不寫並講明;沒寫的時候兩道檢查的設定也沒有。雲端那兩步照寫:沒開時它自己講沒開,之後開了才接得上。只有 .gitignore 可以是專案自己的。"""
    cases = (("別種程式檔", "tools/gen.py", "x = 1\n"), ("子資料夾有專案檔", "old/Old.vbproj", "<Project/>\n"), ("有方案檔", "Shop.sln", "x\n"),
             ("src/App 已經在", "src/App/readme.txt", "x\n"), ("測試資料夾已經在", "tests/App.Tests/readme.txt", "x\n"), ("集中管理套件版本", "Directory.Packages.props", "<Project/>\n"))
    for name, rel, text in cases:
        def go(b, name=name, rel=rel, text=text):
            b.write(rel, text)
            out = b.init("--name", "p", "--new", "--stack", "csharp")
            check(f"{name}:一支都沒寫,講明原因", not any((b.p / f).exists() for f in _CSS_STARTER) and "C# 起始檔一支都沒寫" in out, out[:1500])
            check(f"{name}:沒有家筆記、設定;雲端兩步先放著", not (b.p / _CSS_HOME).exists() and not {"vuln_scan", "dotnet_checks"} & set(_css_config(b))
                  and all(s in (b.p / ".github/workflows/ci.yml").read_text(encoding="utf-8") for s in _CSS_NEW_STEPS), str(_css_config(b)))
        _npj(go)

    def outside(b):
        (b.base / "外面").mkdir()
        (b.p / "src").symlink_to(b.base / "外面")
        out = b.init("--name", "p", "--stack", "csharp")
        check("src 是指到外面的捷徑:整包不寫", not any((b.base / "外面").iterdir()) and not (b.p / "App.slnx").exists() and "一支都沒寫" in out, out[:1500])
    _npj(outside)

    def mine(b):
        """專案自己先有的兩支:.gitignore、雲端檢查檔。都不動,各自講少了什麼。"""
        b.write(".gitignore", "*.log\nbin/\n")
        b.write(".github/workflows/ci.yml", "name: mine\non: push\njobs: {}\n")
        b.env["PATH"] = f"{b.bin}:{_css_no_dotnet()}"
        out = b.init("--name", "p", "--stack", "csharp")
        check("其餘起始檔照寫", all((b.p / f).is_file() for f in _CSS_STARTER), out[:1500])
        check("兩支都沒動", (b.p / ".gitignore").read_text(encoding="utf-8") == "*.log\nbin/\n" and (b.p / ".github/workflows/ci.yml").read_text(encoding="utf-8").startswith("name: mine"))
        check(".gitignore 講少了 obj/,有的不講", ".gitignore 裡沒有 obj/," in out, out[:2500])
        check("雲端檔點名兩步沒接上、給得出要貼什麼", all(s in out for s in _CSS_NEW_STEPS) and "scripts/lumos vuln-scan" in out and "scripts/lumos dotnet-checks" in out, out[:2500])
        check("這台沒有 .NET 10:講明現在建置不了", "建置不了" in out and "https://dotnet.microsoft.com" in out, out[:2500])
    _npj(mine)

    own = _css_cfg_files()
    for name, rel, text, word in (("禁用清單少幾行", "BannedSymbols.txt", "P:System.DateTime.Now;自己寫的話\n", "BannedSymbols.txt 的"), ("規則檔沒開那些規則", ".editorconfig", "root = true\n", ".editorconfig 的"),
                                  ("建置設定沒掛分析器", "Directory.Build.props", "<Project/>\n", "Meziantou.Analyzer")):
        def lacking(b, name=name, rel=rel, text=text, word=word):
            """寫了也推不上去(必中的壞程式會少中、雲端當紅),所以一支都不寫;照提示補齊再跑一次就寫。"""
            b.write(rel, text)
            out = b.init("--name", "p", "--stack", "csharp")
            check(f"{name}:一支都沒寫、設定沒開、講少了什麼", not any((b.p / f).exists() for f in _CSS_STARTER) and "一支都沒寫" in out and word in out
                  and not {"vuln_scan", "dotnet_checks"} & set(_css_config(b)), out[:2500])
            check(f"{name}:講得出要抄哪一支範本,不同時叫人不用理", "analyzers.editorconfig" in out and "不用理" not in out, out[:2500])
            check(f"{name}:專案自己的那支沒動", (b.p / rel).read_text(encoding="utf-8") == text)
            if rel == "BannedSymbols.txt":
                check("禁用清單列出少了哪幾行,有的不列", "RelationalDatabaseFacadeExtensions.ExecuteSqlRaw(" in out and "P:System.DateTime.Today" in out and "P:System.DateTime.Now;" not in out, out[:2500])
            b.write(rel, own[rel] + ("\n# 自己的\n" if rel == ".editorconfig" else ""))
            b.init("--name", "p", "--new", "--stack", "csharp")
            check(f"{name}:補齊再跑一次就全寫、兩道檢查會擋", all((b.p / f).is_file() for f in _CSS_STARTER) and _css_config(b).get("dotnet_checks") == {"gate": "block"}, str(_css_config(b)))
            check(f"{name}:補齊之後雲端也接上了", all(s in (b.p / ".github/workflows/ci.yml").read_text(encoding="utf-8") for s in _CSS_NEW_STEPS))
        _npj(lacking)

    def again(b):
        b.write(".gitignore", "[Bb]in/\n# obj/\n!obj/\n")
        out = b.init("--name", "p", "--stack", "csharp")
        check("官方範本的寫法算有,註解與反向的不算", ".gitignore 裡沒有 obj/," in out, out[:2500])
        out = b.init("--name", "p", "--new", "--stack", "csharp")
        check("再跑一次:講兩道檢查已經開著,不說沒開", "已經開著的照舊(套件漏洞、守門測試與必中的壞程式)" in out and "也沒開" not in out, out[:2500])
    _npj(again)

    def ignores(b):
        """每一種寫法都拿真的 git 對:起始檔的產物在 src/App/bin 底下,只管專案根的寫法蓋不到它。"""
        has = _npj_mod()._ignores
        for pat in ("bin/", "bin", "**/bin", "**/bin/", "**/bin/*", "**/bin/**", "[Bb]in/", "**/[Bb]in/*", "/bin/", "bin/*", "[Bb]in/**", "*/bin/", "/**/bin/", "**/**/bin", "/**/bin/*", "#bin/", "!bin/"):
            b.write(".gitignore", pat + "\n")
            real = subprocess.run(["git", "check-ignore", "-q", "src/App/bin/a.dll"], cwd=str(b.p), env=b.env, check=False).returncode == 0
            check(f"忽略寫法 {pat} 的判斷跟 git 一樣", has(pat + "\n", "bin") == real, f"git={real}")
    _npj(ignores)

    def old_sdk(b):
        _css_fake_sdk(b, "9.0.300 [/x]")
        check("只有 .NET 9:一樣講明", "建置不了" in b.init("--name", "p", "--stack", "csharp"))
    _npj(old_sdk)


def t_analyzers_central_versions():
    """專案根已經集中管理套件版本:分析器那支不寫(寫了還原會失敗)、講明照哪一節接;其他兩支照寫。沒有時照舊寫。"""
    def go(b):
        b.write("Directory.Packages.props", "<Project/>\n")
        out = b.init("--name", "p", "--stack", "csharp")
        check("不寫分析器那支、講明", not (b.p / "Directory.Build.props").exists() and "集中管理" in out and "analyzer-recipe.md" in out, out[:1500])
        check("禁用清單與規則檔照寫", (b.p / "BannedSymbols.txt").is_file() and (b.p / ".editorconfig").is_file())
    _npj(go)

    def usual(b):
        b.init("--name", "p", "--stack", "csharp")
        check("沒有集中管理:照舊寫", (b.p / "Directory.Build.props").is_file())
    _npj(usual)
    recipe = (Path(GRAPHCTL).parent.parent / "skills/csharp-idioms/analyzer-recipe.md").read_text(encoding="utf-8")
    check("配方裡真的有那一段", "Directory.Packages.props" in recipe, "")


def t_newproj_rows_vuln_and_guard():
    """總表多兩列,各讀自己那道閘的紀錄;新專案剛建好時講開著、還沒跑過。"""
    def go(b):
        _css_fake_sdk(b)
        b.init("--name", "p", "--stack", "csharp")
        sha = b.commit()
        got = b.table()
        for name, gate in (("C# 套件漏洞", "vuln-scan"), ("C# 守門測試與必中的壞程式", "dotnet-checks")):
            check(f"{name}:開著、還沒跑過", got[name][0] == "never" and "會擋" in got[name][1], str(got.get(name)))
            b.event(gate=gate, kind="passed", red=0, undecided=0, checked=2, attempt_id="1", head_sha=sha)
            check(f"{name}:跑過而且放行", b.table()[name][0] == "ran", str(b.table()[name]))
            b.event(gate=gate, kind="skipped", red=0, undecided=1, checked=0, attempt_id="2", head_sha=sha)
            check(f"{name}:之後沒查到就照講", b.table()[name][0] == "failed", str(b.table()[name]))
    _npj(go)


def t_newproj_ci_has_vuln_and_probe():
    """雲端檔有那兩步、都帶 --ci,步驟失敗會讓整次紅;檢查沒開時那兩步自己講沒開、不紅;沒選 C# 就沒有。"""
    def go(b):
        _css_fake_sdk(b)
        b.init("--name", "p", "--stack", "csharp")
        text = (b.p / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        steps = _npj_ci_steps(text)
        check("兩步都在、都帶 --ci", [("--ci" in steps.get(s, "")) for s in _CSS_NEW_STEPS] == [True, True], str(list(steps)))
        check("排在裝 .NET 之後", text.index("setup-dotnet") < text.index(_CSS_NEW_STEPS[0]))
        got = _npj_ci(b, _npj_pushed(b), _CSS_NEW_STEPS)
        check("雲端第一次推送、這台的假 dotnet 查不了:兩步都紅,講沒查到", all(got[s][0] == 1 and "沒查到" in got[s][1] for s in _CSS_NEW_STEPS), str(got))
    _npj(go)

    def plain(b):
        b.write("tools/gen.py", "x = 1\n")
        b.init("--name", "p", "--new", "--stack", "csharp")
        got = _npj_ci(b, _npj_pushed(b), _CSS_NEW_STEPS)
        check("沒寫起始檔、檢查沒開:兩步都不紅,講沒開", all(got[s][0] == 0 and "沒開" in got[s][1] for s in _CSS_NEW_STEPS), str(got))
        check("附的工具是新的:不叫人更新", "是舊版" not in b.init("--name", "p", "--new", "--stack", "csharp"))
        (b.p / "scripts/lumos").write_text("# 舊的\n", encoding="utf-8")
        check("附的工具是舊版:講明雲端會紅、怎麼更新", "是舊版" in b.init("--name", "p", "--new", "--stack", "csharp"))
    _npj(plain)
    only = _npj_ci_steps(_npj_mod().ci_text(("kotlin",)))
    check("只有 Kotlin:有套件漏洞、沒有守門測試", [s in only for s in _CSS_NEW_STEPS] == [True, False], str(list(only)))
    both = _npj_mod().ci_text(("csharp", "kotlin"))
    check("兩種都選:套件漏洞那一步只放一次", both.count("name: " + _CSS_NEW_STEPS[0] + "\n") == 1, both)

    def opened(b):
        """已經有程式、自己把兩道檢查開起來的專案:沒有雲端檔就寫含那兩步的,有自己的就點名並印出要貼什麼;總表也看得出少了。"""
        b.write("Shop.sln", "x\n")
        b.write(".lumos/config.json", json.dumps({"vuln_scan": {"gate": "block"}, "dotnet_checks": {"gate": "warn"}}))
        b.init("--name", "p", "--new", "--stack", "csharp")
        ci = b.p / ".github/workflows/ci.yml"
        check("沒有雲端檔:寫出來的含那兩步", all(s in ci.read_text(encoding="utf-8") for s in _CSS_NEW_STEPS))
        full = ci.read_text(encoding="utf-8")
        ci.write_text(full.replace(_npj_mod()._tpl("ci", "vuln.yml"), "").replace(_npj_mod()._tpl("ci", "csharp-starter.yml"), ""), encoding="utf-8")
        out = b.init("--name", "p", "--new", "--stack", "csharp")
        check("雲端檔少那兩步:點名、印出要貼什麼", all(s in out for s in _CSS_NEW_STEPS) and "scripts/lumos vuln-scan" in out and "決定從哪一版比起" in out, out[:2500])
        b.commit()
        row = next(v for k, v in b.table().items() if "雲端" in k)
        check("總表也講少了那兩步", all(s in row[1] for s in _CSS_NEW_STEPS), str(b.table()))
        at = full.index("      - name: " + _CSS_NEW_STEPS[1])
        ci.write_text(full[:at], encoding="utf-8")
        out = b.init("--name", "p", "--new", "--stack", "csharp")
        check("只少一步:只點名、只印那一步", "scripts/lumos dotnet-checks" in out and "scripts/lumos vuln-scan" not in out, out[:2500])
        ci.write_text(full.replace("name: " + _CSS_NEW_STEPS[0], "name: 自己取的名字"), encoding="utf-8")
        check("步驟在、只是換了名字:不點名", "貼進步驟裡" not in b.init("--name", "p", "--new", "--stack", "csharp"))
        b.write(".lumos/config.json", json.dumps({"vuln_scan": {"gate": "block"}}))
        ci.write_text("name: mine\non: push\njobs: {}\n", encoding="utf-8")
        out = b.init("--name", "p", "--new", "--stack", "csharp")
        (b.p / "scripts/lumos").write_text("# 舊的\n", encoding="utf-8")
        check("雲端檔裡沒有那兩步:附的工具舊也不說會紅", "是舊版" not in b.init("--name", "p", "--new", "--stack", "csharp"))
        shutil.copy(GRAPHCTL, b.p / "scripts/lumos")
        check("只開一道:沒開的那一步不點名", "scripts/lumos vuln-scan" in out and "scripts/lumos dotnet-checks" not in out, out[:2500])
        b.commit()
        r = b.lumos("vuln-scan", "--diff", ".." + b.git("rev-parse", "HEAD"), "--ci")
        check("少了決定起點那一步:講得出缺什麼", r.returncode == 2 and "決定從哪一版比起" in r.stderr, r.stderr)
    _npj(opened)

    def one_off(b):
        """空專案,但先把其中一道明寫關掉:起始檔照寫,關掉的那道不點名。"""
        b.write(".lumos/config.json", json.dumps({"vuln_scan": {"gate": "off"}}))
        b.write(".github/workflows/ci.yml", "name: mine\non: push\njobs: {}\n")
        out = b.init("--name", "p", "--stack", "csharp")
        check("寫了起始檔、一道明寫關掉:只點名開著的那一步", (b.p / "App.slnx").is_file() and "scripts/lumos dotnet-checks" in out and "scripts/lumos vuln-scan" not in out, out[:2500])
    _npj(one_off)


_CSS_START = Path(GRAPHCTL).parent.parent / "configs/new-project/csharp/starter"


# ── 真的跑 .NET 的那一半:要連網、每個十幾秒到一分鐘,設 LUMOS_CSHARP_STARTER_DOTNET=1 才跑 ──
def _css_real(what):
    """要不要跑真的 → 跑得了回 True。沒設環境變數只印一行:每支前面都先驗過不靠 .NET 的那一半。"""
    if os.environ.get("LUMOS_CSHARP_STARTER_DOTNET") != "1":
        print(f"  (沒設 LUMOS_CSHARP_STARTER_DOTNET=1:{what},這段沒用真的 .NET 驗)")
        return False
    check("設了就要找得到 dotnet", shutil.which("dotnet") is not None)
    return shutil.which("dotnet") is not None


def _css_real_env(b):
    b.env.update(PATH=f"{b.bin}:{os.path.dirname(shutil.which('dotnet'))}:/usr/bin:/bin", **{k: v for k, v in os.environ.items() if k.startswith(("DOTNET_", "NUGET_"))})


def _css_sh(b, *a):
    r = subprocess.run([*a], cwd=str(b.p), env={**b.env, "MSBUILDTERMINALLOGGER": "off"}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
    return r.returncode, r.stdout + r.stderr


def t_starter_first_push_green():
    """照原樣第一次提交與第一次推送都過,建置 0 警告;兩道新閘真的跑過、都通過。"""
    prog = (_CSS_START / "src/App/Program.cs").read_text(encoding="utf-8")
    check("整站預設要登入,只有健康檢查明寫不用", "SetFallbackPolicy(" in prog and "RequireAuthenticatedUser()" in prog
          and [ln.split('"')[1] for ln in prog.splitlines() if ln.startswith("app.Map") and "AllowAnonymous()" in ln] == ["/health"], prog)
    check("方案檔列到每一個專案", set(re.findall(r'Project Path="([^"]+)"', (_CSS_START / "App.slnx").read_text(encoding="utf-8")))
          == {str(p.relative_to(_CSS_START)) for p in _CSS_START.rglob("*.csproj")})
    if not _css_real("起始檔建置與第一次推送"):
        return

    def go(b):
        _css_real_env(b)
        b.init("--name", "p", "--stack", "csharp")
        rc, out = _css_sh(b, "dotnet", "build", "App.slnx", "-nr:false")
        check("建置過、0 警告", rc == 0 and "0 Warning(s)" in out and "warning" not in out.lower().replace("0 warning(s)", ""), out[-1500:])
        b.git("add", "-A")
        rc, out = _css_sh(b, "git", "commit", "-m", "chore: 建立專案骨架")
        check("第一次提交過", rc == 0, out[-1500:])
        subprocess.run(["git", "init", "-q", "--bare", str(b.base / "r.git")], check=True, env=b.env)
        b.git("remote", "add", "origin", str(b.base / "r.git"))
        rc, out = _css_sh(b, "git", "push", "origin", "HEAD:refs/heads/main")
        check("第一次推送過", rc == 0, out[-2500:])
        for w in ("套件漏洞閘:通過,看了 2 個專案", "C# 起點檢查:通過"):
            check(f"真的跑過:{w}", w in out, out[-2500:])
        check("沒有任何放行", not (b.p / ".lumos/lint-waivers.json").exists())
    _npj(go, tools=("gitleaks", "ast-grep"))


_CSS_BAD_APP = '''using Microsoft.EntityFrameworkCore;
var builder = WebApplication.CreateBuilder(args);
builder.Services.AddDbContext<Db>(o => o.UseInMemoryDatabase("x")); builder.Services.AddDbContext<Used>(o => o.UseInMemoryDatabase("y"));
builder.Services.AddAuthentication("Bearer").AddBearerToken("Bearer");
builder.Services.AddAuthorizationBuilder().SetFallbackPolicy(new Microsoft.AspNetCore.Authorization.AuthorizationPolicyBuilder().RequireAssertion(_ => true).Build());
var app = builder.Build();
app.UseAuthentication(); app.UseAuthorization();
app.MapGet("/list", (Db d) => TypedResults.Ok(d.Orders.ToList()));
app.MapPost("/make", (Order o) => TypedResults.Ok(new Good.Line(1m))).AllowAnonymous();
app.MapGet("/line", () => TypedResults.Ok(new Bad.Line(1, 2))).AllowAnonymous();
app.MapGet("/addr", () => TypedResults.Ok(new Address("x"))).AllowAnonymous();
app.MapGet("/stat", () => TypedResults.Ok(new Stat(1))).AllowAnonymous();
app.MapGet("/page", () => TypedResults.Ok(new Page<string>(["x"], [1], 2))).AllowAnonymous();
app.MapGet("/cells", () => TypedResults.Ok(new Cells(new(1m), new(1d)))).AllowAnonymous();
app.Run();
public partial class Program;
public record Page<T>(T[] Items, List<double> Fees, double Price);
public record Cell<T>(T Price);
public record Cells(Cell<decimal> Good, Cell<double> Bad);
public class Spare<T>(DbContextOptions o) : DbContext(o);
public class Used(DbContextOptions<Used> o) : Spare<int>(o);
public class Order { public int Id { get; set; } public string Secret { get; set; } = ""; public Address? To { get; set; } }
public record Address(string Street);
public record Stat(int Count);
public class Db(DbContextOptions<Db> o) : DbContext(o) {
    public DbSet<Order> Orders => Set<Order>();
    protected override void OnModelCreating(ModelBuilder b) { b.Entity<Order>().OwnsOne(x => x.To); b.Entity<Stat>().HasNoKey(); }
}
namespace Good { public record Line(decimal Price); }
namespace Bad { public record Line(double Price, double Syntax); }
'''


_CSS_BAD_KEYS = {f"api:{k}:tests/App.Tests {n}" for k, n in (("公開", "GET /list"), ("回應", "GET /list"), ("請求", "POST /make"), ("金額", "Bad.Line.Price"), ("金額", "Page'1.Fees"), ("金額", "Page'1.Price"), ("金額", "Cell'1.Price"))}


def t_guard_tests_catch():
    """守門測試真的抓得到:誰都放行的整站預設、回應與請求直接是資料表、浮點金額各自紅並點名;值物件、沒有主鍵的查詢結果、用 decimal 的同名類別不算。
    一個端點都沒有、資料庫類別沒註冊時也紅。"""
    m, guard, src = _load_lumos_inproc(), (_CSS_START / "tests/App.Tests/ApiGuardTests.cs").read_text(encoding="utf-8"), _CSS_START
    check("主程式找的測試名、檢查名、那句話跟守門測試寫的一樣", set(re.findall(r"\[Fact\]\s+public (?:async Task|void) (\w+)\(\)", guard)) == set(m._DC_TESTS)
          and set(re.findall(r'\bBad\("([^"]+)"', guard)) | {"涵蓋"} == set(m._DC_API_KINDS) and f'"{m._DC_NO_ENDPOINT}' in guard, guard)
    check("放行的名字帶測試專案的資料夾、泛型用定義那一份、反引號換掉", all(w in guard for w in ("$\"api:{what}:{Here} {x.Name}\"", "GetGenericTypeDefinition()", ".Replace('`', '\\'')")), guard)
    if not _css_real("守門測試的紅與綠"):
        return

    def go(b):
        _css_real_env(b)
        shutil.copytree(src / "src", b.p / "src")
        shutil.copytree(src / "tests", b.p / "tests")
        proj, prog = b.p / "src/App/App.csproj", b.p / "src/App/Program.cs"
        good = prog.read_text(encoding="utf-8")
        proj.write_text(proj.read_text(encoding="utf-8").replace("</Project>", '<ItemGroup><PackageReference Include="Microsoft.EntityFrameworkCore.InMemory" Version="10.0.16" /></ItemGroup></Project>'), encoding="utf-8")

        def run(text):
            prog.write_text(text, encoding="utf-8")
            return _css_sh(b, "dotnet", "test", "tests/App.Tests/App.Tests.csproj", "-nr:false")
        rc, out = run(good)
        check("起始檔原樣:四支都過", rc == 0 and re.search(r"Passed:\s+4", out), out[-1500:])
        rc, out = run(_CSS_BAD_APP)
        keys = set(re.findall(r"^\s*(api:.+?) → ", out, re.MULTILINE))
        check("只點名真的錯的那幾處", rc != 0 and keys == _CSS_BAD_KEYS, f"{keys ^ _CSS_BAD_KEYS}\n{out[-1500:]}")
        b.write("docs/p-knowledge/MOC/index.md", "---\ntype: moc\n---\n# 索引\n")
        for k in _CSS_BAD_KEYS:
            r = b.lumos("lint-waive", k, "--rule", "dotnet-checks", "--note", "測試用:確認印出來的名字貼得回去")
            check(f"放行收下 {k}", r.returncode == 0, r.stdout + r.stderr)
        rc, out = run(_CSS_BAD_APP)
        check("印出來的每一個名字都放得掉,泛型的也是", rc == 0, out[-1500:])
        shutil.copytree(src / "src", b.p / "other/src")
        shutil.copytree(src / "tests", b.p / "other/tests")
        shutil.copy(proj, b.p / "other/src/App/App.csproj")
        (b.p / "other/src/App/Program.cs").write_text(_CSS_BAD_APP, encoding="utf-8")
        b.write("other/.lumos/guard-templates/x", "子專案自己也有這個資料夾\n")
        t = b.p / "other/tests/App.Tests/App.Tests.csproj"
        t.write_text(t.read_text(encoding="utf-8").replace("<PropertyGroup>", "<PropertyGroup><AssemblyName>Acme.Tests</AssemblyName>", 1), encoding="utf-8")
        rc, out = _css_sh(b, "dotnet", "test", "other/tests/App.Tests/App.Tests.csproj", "-nr:false")
        keys = set(re.findall(r"^\s*(api:.+?) → ", out, re.MULTILINE))
        check("另一個資料夾裡同名的網站(自己也有 .lumos、組件名跟檔名不同):一處都沒被一起放掉,名字是資料夾不是輸出路徑", rc != 0 and keys == {k.replace("tests/App.Tests", "other/tests/App.Tests") for k in _CSS_BAD_KEYS}, f"{keys}\n{out[-1500:]}")
        (b.p / ".lumos/lint-waivers.json").unlink()
        rc, out = run(re.sub(r"app\.Map.*\n", "", _CSS_BAD_APP))
        check("一個端點都沒有:紅", rc != 0 and "一個端點都沒列到" in out, out[-1500:])
        rc, out = run(_CSS_BAD_APP.replace('builder.Services.AddDbContext<Db>(o => o.UseInMemoryDatabase("x"));', "").replace("(Db d) => TypedResults.Ok(d.Orders.ToList())", '() => TypedResults.Ok("x")'))
        check("資料庫類別沒註冊、問不到資料表:紅", "api:模型:tests/App.Tests Db" in out, out[-1500:])
        rc, out = run(_CSS_BAD_APP.replace("AddDbContext<Used>", "AddDbContext<Spare<Order>>").replace("public class Used(DbContextOptions<Used> o) : Spare<int>(o);\n", ""))
        check("只用帶型別參數的資料庫類別:問不到它的資料表,紅、講怎麼改", "api:模型:tests/App.Tests Spare'1" in out and "不帶型別參數" in out, out[-1500:])
    _npj(go)


_CSS_SQL_BAD = ("d.Database.ExecuteSqlRaw(s)", "d.Database.ExecuteSqlRaw(s, p)", "d.Database.ExecuteSqlRawAsync(s, c)", "d.Database.ExecuteSqlRawAsync(s, 1)",
                "d.Database.ExecuteSqlRawAsync(s, p, c)", "d.Database.SqlQueryRaw<int>(s)", "d.Os.FromSqlRaw(s)")
_CSS_SQL_OK = ('d.Database.ExecuteSql($"delete {s}")', 'd.Database.ExecuteSqlAsync($"delete {s}", c)', 'd.Database.SqlQuery<int>($"select {s}")', 'd.Os.FromSql($"select {s}")')


def t_banned_raw_sql():
    """直接吃 SQL 字串的每一種寫法都報,會自動做成參數的寫法一筆都不報。"""
    text = _css_cfg_files()["BannedSymbols.txt"]
    check("清單裡七種多載都有、沒有列到會自動參數化的", len(re.findall(r"^M:Microsoft\.EntityFrameworkCore\.\S*(?:Raw|RawAsync)(?:``1)?\(", text, re.MULTILINE)) == 7
          and not re.search(r"\.(?:ExecuteSql|ExecuteSqlAsync|SqlQuery|FromSql)(?:``1)?\(", text), text)
    if not _css_real("禁用清單對到真的資料存取套件"):
        return

    def go(b):
        _css_real_env(b)
        for f, t in _css_cfg_files().items():
            b.write(f, t)
        b.write("a/a.csproj", _css_proj().replace("</PropertyGroup>", "<ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><PackageReference Include=\"Microsoft.EntityFrameworkCore.Relational\" Version=\"10.0.16\" /></ItemGroup>"))
        lines = [f"    public static object M{i}(Db d, string s, IEnumerable<object> p, CancellationToken c) => {x};" for i, x in enumerate((*_CSS_SQL_BAD, *_CSS_SQL_OK))]
        b.write("a/A.cs", "using Microsoft.EntityFrameworkCore;\npublic class O { public int Id { get; set; } }\npublic class Db : DbContext { public DbSet<O> Os => Set<O>(); }\npublic static class T {\n" + "\n".join(lines) + "\n}\n")
        rc, out = _css_sh(b, "dotnet", "build", "a/a.csproj", "-nr:false")
        hit = {int(n) - 5 for n in re.findall(r"A\.cs\((\d+),\d+\): warning RS0030", out)}
        check("壞的七種全報、好的四種都不報", rc == 0 and hit == set(range(len(_CSS_SQL_BAD))), f"{hit}\n{out[-1500:]}")
    _npj(go)


def t_dotnet_gates_real():
    """兩道閘用真的 .NET 跑一次:假工具抄錯格式、或真工具改了輸出,這裡會紅。含專案自己關稽核、清掉來源、換設定檔,與專案引用間接帶進來。"""
    on = set(re.findall(r"^dotnet_diagnostic\.(\w+)\.severity = warning", _css_cfg_files()[".editorconfig"], re.MULTILINE))
    want = {rule for _name, rule, _line in _load_lumos_inproc()._DC_PROBES}
    check("五處壞程式要中的規則,設定檔都開成警告", want and want <= on, f"沒開:{want - on}")
    if not _css_real("兩道閘對真工具的輸出"):
        return

    def go(b):
        _css_real_env(b)
        pk = '<ItemGroup><PackageReference Include="Newtonsoft.Json" Version="12.0.1" /></ItemGroup>'
        off = f'<PropertyGroup><NuGetAudit>false</NuGetAudit><NoWarn>NU1901;NU1902;NU1903;NU1904</NoWarn></PropertyGroup><ItemGroup><NuGetAuditSuppress Include="https://github.com/advisories/{_CSS_GHSA}" /></ItemGroup>'
        b.write("a/a.csproj", _css_proj().replace("</Project>", pk + off + "</Project>"))
        b.write("a/nuget.config", '<configuration><auditSources><clear /></auditSources></configuration>\n')
        b.write("strict/strict.csproj", _css_proj().replace("</Project>", pk + "<PropertyGroup><TreatWarningsAsErrors>true</TreatWarningsAsErrors></PropertyGroup></Project>"))
        b.write("b/b.csproj", _css_proj(refs=["../a/a.csproj"]))
        b.write("c/c.csproj", _css_proj().replace("</Project>", '<Import Project="no.props" /></Project>'))
        b.write(".lumos/config.json", json.dumps({"vuln_scan": {"gate": "block"}, "dotnet_checks": {"gate": "block"}}))
        b.write("docs/p-knowledge/MOC/index.md", "---\ntype: moc\n---\n# 索引\n")
        b.commit()
        r = b.lumos("vuln-scan", "--diff", f"{_NPJ_TREE}..HEAD")
        out = r.stdout + r.stderr
        check("關掉、消音、壓制、清來源、當錯誤、間接:三個專案都點名", r.returncode == 1 and _CSS_GHSA in out and all(x in out for x in ("a/a.csproj", "strict/strict.csproj", "b/b.csproj,間接")), out)
        check("缺匯入檔的那個講沒查到", "c/c.csproj:" in out and "no.props" in out, out)
        for f, t in _css_cfg_files().items():
            b.write(f, t)
        shutil.rmtree(b.p / "c")
        b.commit()
        r = b.lumos("dotnet-checks", "--diff", f"{_NPJ_TREE}..HEAD")
        out = r.stdout + r.stderr
        check("三個沒有測試的專案:五處壞程式都中", r.returncode == 0 and "看了 3 樣" in out, out)
        b.write(".editorconfig", _css_cfg_files("MA0245")[".editorconfig"])
        b.commit()
        r = b.lumos("dotnet-checks", "--diff", f"{_NPJ_TREE}..HEAD")
        check("少一條規則:只少那一處", r.returncode == 3 and (r.stdout + r.stderr).count("少中") == 3 and "少中「金額」" in r.stderr, r.stdout + r.stderr)
    _npj(go)
