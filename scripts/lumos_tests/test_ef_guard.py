# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_ef_guard:資料庫升級守衛(Projects/資料庫升級守衛_計劃;家 Systems/ef-guard)。
# 由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行;改完要跑 lumos anchor approve。
# 兩種測法:多數用假的 dotnet(PATH 上一支腳本,照那一版提交裡的 ef.json 回答),t_efg_real_exam* 用真的 .NET 跑官方指令產的考題。
# ruff: noqa: F821
import contextlib
import io
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import time

_EFG_TOP = Path(GRAPHCTL).resolve().parent
_EFG_ZERO = "0" * 40
_EFG_SNAP = "ShopDbModelSnapshot"
# 假 dotnet:工作樹根的 ef.json 是劇本。restore/build 照 fail、sleep 做;msbuild 印求值結果;跑讀取器時照請求檔挑升級檔寫結果。
_EFG_FAKE = r'''#!__PY__
import json, os, subprocess, sys, time
a = sys.argv[1:]
log = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "calls.jsonl")
step = a[0] if a[0] in ("restore", "msbuild", "build") else "read"
at = os.path.abspath(a[0] if step == "read" else a[1])
while not os.path.exists(os.path.join(at, "ef.json")):
    at = os.path.dirname(at)
plan = json.load(open(os.path.join(at, "ef.json"), encoding="utf-8"))
row = {"step": step, "argv": a, "cwd": os.getcwd(), "pid": os.getpid(), "git": {k: v for k, v in os.environ.items() if k.startswith("GIT_")}}
if step == "build":
    row["probe"] = open(a[1], encoding="utf-8").read()
if step == "read":
    row["request"] = json.load(open(a[1], encoding="utf-8"))
with open(log, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(row) + "\n")
if step in plan.get("child", {}):
    kid = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
    open(plan["child"][step], "w").write(str(kid.pid))
if step in plan.get("ready", {}):
    open(plan["ready"][step], "w").write("1")
time.sleep(plan.get("sleep", {}).get(step, 0))
print(plan.get("say", {}).get(step, ""))
if step in plan.get("fail", {}):
    print("error EFG0001: " + plan["fail"][step])
    sys.exit(1)
if step == "msbuild":
    name = os.path.basename(a[1])[:-7]
    assets = os.path.join(at, name + ".assets.json")
    ef = plan.get("ef", "9.0.6")
    libs = {"Microsoft.EntityFrameworkCore/" + ef: {}} if ef else {}
    if name in plan.get("hosted", []):
        libs["Microsoft.Extensions.Hosting/9.0.0"] = {}
    json.dump({"targets": {f.strip(): libs for f in plan.get("frameworks", ["net9.0"])}, "project": {"frameworks": {"net9.0": {}}}}, open(assets, "w"))
    many = plan.get("frameworks", [])
    print(json.dumps({"Properties": {"TargetFramework": "" if many else "net9.0", "TargetFrameworks": ";".join(many), "ProjectAssetsFile": assets, "AssemblyName": name}}))
if step == "read":
    q = row["request"]
    got = plan.get("by_args", {}).get(" ".join(q["args"]), plan)
    got = {"nonce": q["nonce"], "bare": got.get("bare", []), "contexts": [
        dict(c, shape=c.get("shape", c["tables"]), every=[{k: m[k] for k in ("id", "cls", "files")} for m in c["migrations"]],
             migrations=[{k: m[k] for k in ("id", "cls", "ops")} for m in c["migrations"] if m["cls"] in q["classes"]]) if "migrations" in c else c for c in got.get("contexts", [])]}
    got.update(plan.get("forge", {}))
    if not plan.get("no_result"):
        open(a[2], "w", encoding="utf-8").write(plan.get("raw_result", "").replace("NONCE", q["nonce"]) or json.dumps(got))
'''


def _efg_op(detail, text=None, loses=False, rename=None, sql=False):
    """讀取器回報的一個操作。rename=(舊名, 新名)。"""
    return {"text": text or detail, "detail": detail, "loses": loses, "from": rename and rename[0], "to": rename and rename[1], "sql": sql}


def _efg_drop(col):
    return _efg_op(f"DropColumn Customer.{col}", loses=True)


def _efg_ren(old, new, table="Customer"):
    return _efg_op(f"RenameColumn {table}.{old} → {new}", rename=(f"{table}.{old}", f"{table}.{new}"))


class _Efg:
    """一個專案:Shop.csproj 與一個資料庫物件 ShopDb,main 上有第一支升級檔、已推上 origin,目前在 feat。ef.json 跟著提交走,所以兩版各答各的。"""

    def __init__(self, gate="block", push=True, **cfg):
        self.top = Path(tempfile.mkdtemp(prefix="gctl-efg-")).resolve()
        self.root = _nh_repo().resolve()
        self.git("checkout", "-q", "-b", "main")
        (self.top / "bin").mkdir()
        exe = self.top / "bin" / "dotnet"
        exe.write_text(_EFG_FAKE.replace("__PY__", sys.executable), encoding="utf-8")
        exe.chmod(0o755)
        self.plan = {"contexts": [{"name": "Shop.ShopDb", "files": [f"/_/Migrations/{_EFG_SNAP}.cs"], "snapshot": f"Shop.Migrations.{_EFG_SNAP}", "tables": ["v1"], "owed": [], "migrations": []}]}
        self.write({".gitignore": "docs/.governance-log.jsonl\ndocs/.governance-local.jsonl\n",
                    "Shop.csproj": '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType></PropertyGroup></Project>\n',
                    "ShopDb.cs": "using Microsoft.EntityFrameworkCore;\nnamespace Shop;\npublic class ShopDb : DbContext { }\n",
                    f"Migrations/{_EFG_SNAP}.cs": self.snapshot(1)})
        self.config({"gate": gate, **cfg} if gate else None)
        self.migration("001_Init", [_efg_op("CreateTable Customer")])
        self.commit("base")
        self.bare = _ss_bare("gctl-efg-remote-")
        self.git("remote", "add", "origin", str(self.bare))
        if push:
            self.git("push", "-q", "-u", "origin", "main")
        self.git("checkout", "-q", "-b", "feat")

    def git(self, *a):
        r = _nh_git(self.root, *a)
        assert r.returncode == 0, (a, r.stderr)
        return r.stdout.strip()

    def write(self, files):
        for rel, body in files.items():
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body, encoding="utf-8")

    def config(self, block, **rest):
        self.write({".lumos/config.json": json.dumps({**({"ef_guard": block} if block is not None else {}), **rest})})

    @property
    def db(self):
        return self.plan["contexts"][0]

    @staticmethod
    def snapshot(version, context="ShopDb", ns="Shop.Migrations"):
        return (f"using Microsoft.EntityFrameworkCore;\nusing Microsoft.EntityFrameworkCore.Infrastructure;\nnamespace {ns}\n{{\n    [DbContext(typeof({context}))]\n"
                f"    partial class {context}ModelSnapshot : ModelSnapshot\n    {{ // {version}\n    }}\n}}\n")

    def migration(self, mid, ops, db=None, ns="Shop.Migrations", folder="Migrations", designer=True, listed=True, base="Migration", marks=None):
        """產一支升級檔(本體加 .Designer.cs,marks:後者放哪個資料夾),並讓假 dotnet 認得它。base:本體繼承誰。"""
        db = db or self.db
        name, short, mark = mid.split("_", 1)[1], db["name"].split(".")[-1], f"{marks or folder}/{mid}.Designer.cs"
        self.write({f"{folder}/{mid}.cs": ("using Microsoft.EntityFrameworkCore.Migrations;\n" if base == "Migration" else "") + f"namespace {ns}\n{{\n    public partial class {name} : {base}\n    {{ // {len(ops)}\n    }}\n}}\n"})
        if designer:
            self.write({mark: f"using Microsoft.EntityFrameworkCore;\nnamespace {ns}\n{{\n    [DbContext(typeof({short}))]\n    [Migration(\"{mid}\")]\n    partial class {name} {{ }}\n}}\n"})
        if listed:
            db["migrations"] = [m for m in db["migrations"] if m["id"] != mid] + [{"id": mid, "cls": f"{ns}.{name}", "files": [f"/_/{x}" for x in (f"{folder}/{mid}.cs", mark) if designer or x != mark], "ops": ops}]
        return f"{folder}/{mid}.cs"

    def change(self, ops, mid="002_Change", version=2):
        """平常的一次改動:一支新升級檔、快照跟著變。"""
        self.db["tables"] = [f"v{version}"]
        self.write({f"Migrations/{_EFG_SNAP}.cs": self.snapshot(version)})
        rel = self.migration(mid, ops)
        self.commit(mid)
        return rel

    def commit(self, msg="c"):
        self.write({"ef.json": json.dumps(self.plan)})
        self.git("add", "-A")
        self.git("commit", "-qm", msg, "--no-verify", "--allow-empty")
        return self.git("rev-parse", "HEAD")

    def env(self, **more):
        e = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "LUMOS_SKIP", "LUMOS_PUSH"))}
        return {**e, "PATH": os.pathsep.join([str(self.top / "bin"), os.path.dirname(shutil.which("git")), "/usr/bin", "/bin"]), **more}

    def lumos(self, *a, **env):
        """在測試程序裡走命令列入口(每支省掉十幾次啟動);標準輸入換成空的,不會被當成有人在終端機前。"""
        keep = sys.stdin, tempfile.tempdir
        tempfile.tempdir = env.get("TMPDIR", keep[1])      # Python 只在第一次用到時讀 TMPDIR
        with open(os.devnull, encoding="utf-8") as sys.stdin:
            try:
                return _cli_inproc(list(a), self.env(**env), self.root)
            finally:
                sys.stdin, tempfile.tempdir = keep

    def argv(self, old=_EFG_ZERO, ref="refs/heads/feat", state=False):
        return ["ef-guard", "--diff", f"{old}..{self.git('rev-parse', 'HEAD')}", "--push-remote", "origin", "--pushed-ref", ref,
                *(["--push-state", str(self.top / "state.json")] if state else [])]

    def push(self, old=_EFG_ZERO, ref="refs/heads/feat", state=False, **env):
        """推送前掛鉤那種叫法 → (離開碼, 畫面)。"""
        return self.lumos(*self.argv(old, ref, state), **env)

    def calls(self, step=None, clear=True):
        p = self.top / "calls.jsonl"
        rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []
        if clear and p.exists():
            p.unlink()
        return [r for r in rows if step in (None, r["step"])]

    def asks(self, out):
        """擋下訊息裡逐筆印的放行指令 → [切好的參數]。"""
        return [shlex.split(ln.strip()) for ln in out.splitlines() if ln.strip().startswith("lumos lint-waive efmig:")]

    def explain(self, argv, note=None):
        """照擋下訊息那一行放行(note 不給就原樣照抄)。"""
        i = argv.index("--note") + 1
        return self.lumos(*argv[1:i], note if note is not None else argv[i])

    def events(self, name):
        rows = []
        for p in [*(self.root / "docs").glob(".governance*.jsonl"), *(self.root / "docs" / ".ledger").rglob("*.jsonl")]:
            rows += [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        return [r for r in rows if r.get("gate") == "ef-guard" and r.get("kind") == name]


# ── 真的 .NET ──────────────────────────────────────────────────

_EFG_WARN = "不是的話,就是忘了產升級檔"
_EFG_KEPT = "沒少的就是快照沒有跟著退"
_EFG_BAD = [f"Bad{i:02}" for i in range(1, 11)]
_EFG_GOOD = [f"Good{i:02}" for i in range(1, 11)]


def _efg_real_dotnet():
    """合用的 .NET(SDK 9 以上)在不在。雲端上沒有就算失敗:那裡是唯一保證會用真工具跑的地方。"""
    exe = shutil.which("dotnet")
    r = subprocess.run([exe, "--version"], capture_output=True, text=True, check=False) if exe else None
    ok = bool(r and r.returncode == 0 and int(r.stdout.split(".")[0] or 0) >= 9)
    if not ok:
        check("雲端上一定要有 .NET 9 以上,不准略過", not os.environ.get("GITHUB_ACTIONS"), r.stdout if r else "找不到 dotnet")
        print("  ～ 這台機器沒有 .NET 9 以上,真 EF Core 的考題沒驗到")
    return ok


def _efg_real_repo(edit=()):
    """main 是空的專案、feat 帶 35 個資料庫物件的升級檔(全部由官方指令產,Hand01 另外手改)。edit:[(資料庫物件, 舊字, 新字)] 再手改那幾支。"""
    p = _Efg(projects=[{"path": "Shop.csproj", "args": ["--shop"]}])
    p.git("checkout", "-q", "main")
    p.git("rm", "-rq", "--", "Migrations", "ShopDb.cs", "ef.json")
    pack = (_EFG_TOP / "test_fixtures" / "ef-guard" / "shop.txt").read_text(encoding="utf-8")
    files = dict(x.split("\n", 1) for x in pack.split("=== ")[1:])
    for name, old, new in edit:
        k = next(k for k in files if re.search(rf"_Change{name}\.cs$", k))
        assert files[k].count(old) == 1, (name, old)
        files[k] = files[k].replace(old, new)
    p.write({k: files[k] for k in ("Directory.Packages.props", "Shop.csproj")})
    p.write({".gitignore": "bin/\nobj/\ndocs/.governance-log.jsonl\ndocs/.governance-local.jsonl\n", "ef.json": "{}"})
    p.git("add", "-A")
    p.git("commit", "-qm", "空專案", "--no-verify")
    p.git("push", "-q", "origin", "main")
    p.git("checkout", "-q", "-B", "feat")
    p.write(files)
    p.git("add", "-A")
    p.git("commit", "-qm", "全部升級檔", "--no-verify")
    return p


def _efg_no_dotnet():
    """沒有合用的 .NET 時,真 .NET 的考題改驗的那一條(check 的參數):同一個專案照推,要擋下、講明判不出。
    不走跳過通道:來源 repo 的跳過上限是 0 支(做法同 t_lint_new_xcodebuild_real)。"""
    rc, out = _efg_real_push(_efg_real_repo())
    return "沒有合用的 .NET:同一個專案擋下、講明判不出", rc == 1 and "判不出" in out and "dotnet" in out and "內部錯誤" not in out, f"rc={rc}\n{out[-1500:]}"


def _efg_real_push(p, **kw):
    path = {"PATH": os.environ["PATH"], "DOTNET_ROLL_FORWARD": "Major", "DOTNET_CLI_TELEMETRY_OPTOUT": "1"}
    return p.push(**path, **kw)


def t_efg_real_exam():
    """[S15] 用真的 EF Core 跑官方指令產的考題:壞的 10 份與錯位改名 3 份全部要說明,好的 10 份只有單純改名與整數放大要說明;
    另有放寬長度的界線、PostgreSQL、SQLite、手寫內容、要帶參數才建得起來而且留著前景執行緒的、忘了產升級檔的。
    應抓到的錯:讀取器少認一種會遺失資料的操作、誤擋正確寫法、讀完不結束。"""
    if not _efg_real_dotnet():
        check(*_efg_no_dotnet())
        return
    p = _efg_real_repo()
    rc, out = _efg_real_push(p)
    asked = {re.search(r"Migrations/(\w+)Files/", " ".join(a))[1] for a in p.asks(out)}
    check("S15 有東西要說明 → 離開碼 1", rc == 1, f"rc={rc}\n{out[-3000:]}")
    check("S15 壞的 10 份全擋", set(_EFG_BAD) <= asked, sorted(set(_EFG_BAD) - asked))
    check("S15 錯位改名 3 份全擋", {"Swap01", "Swap02", "Swap03"} <= asked, sorted(asked))
    check("S15 好的 10 份只有單純改名(Good04)與整數放大(Good10)要說明", asked & set(_EFG_GOOD) == {"Good04", "Good10"}, sorted(asked & set(_EFG_GOOD)))
    check("S4 放寬的界線:同時改別的 6 份與 SQLite 要說明,單純放寬(SQL Server 位元組欄、PostgreSQL)不用",
          asked & {f"Wide{i:02}" for i in range(1, 8)} | asked & {"Lite01", "Post01"} == {*(f"Wide{i:02}" for i in range(1, 7)), "Lite01"}, sorted(asked))
    check("S15 姓名對調照實列出哪欄變哪欄", "對應:Customer.FirstName 變成 Customer.FamilyName" in out and "對應:Customer.LastName 變成 Customer.GivenName" in out, out[-3000:])
    check("S12 手寫改資料要說明、手寫 SQL 只提醒", "Hand01" in asked and "有手寫的 SQL,沒檢查它的內容" in out, out[-1500:])
    check("S1 忘了產升級檔的擋下、點名是哪個資料庫物件", "Owed01 改了資料表,卻沒有產升級檔" in out and "--context Owed01" in out, out[-1500:])
    check("S24 要帶參數的那個讀得到、而且沒有東西要說明", "Args01" not in asked and "建不出" not in out, out[-1500:])


def t_efg_widen_only_exempt():
    """[S4] 真的 EF Core:只有長度變大、其他全部相同才不用說明。手改過舊欄(跟前一版模型對不上)或新欄(跟這一版模型對不上)的,就算檔案裡看起來是變大也要說明。
    應抓到的錯:只信升級檔自己寫的新舊長度(手改一個字就能把縮短說成變大)、只比長度不比其他;只聽官方比對器,手寫的刪欄、縮短安靜放行。"""
    if not _efg_real_dotnet():
        check(*_efg_no_dotnet())
        return
    up = "protected override void Up(MigrationBuilder migrationBuilder)\n        {\n"
    # Good01、Good02 另外手寫一個模型裡沒有的舊表:官方比對器看不到它,只能看檔案裡寫的
    p = _efg_real_repo([("Wide07", 'oldType: "varbinary(50)"', 'oldType: "varbinary(30)"'), ("Post01", 'type: "character varying(200)"', 'type: "character varying(300)"'),
                        ("Good01", up, up + '            migrationBuilder.DropColumn(name: "Fax", table: "Legacy");\n'),
                        ("Good02", up, up + '            migrationBuilder.AlterColumn<string>(name: "Memo", table: "Legacy", type: "nvarchar(10)", oldClrType: typeof(string), oldType: "nvarchar(100)");\n')])
    # 方案裡夾一個執行時載不齊的專案(像自家寫給編譯器用的分析器):它用到的 Hidden 不會被帶到啟動專案旁邊
    lib = '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net9.0</TargetFramework></PropertyGroup>%s</Project>\n'
    shop = (p.root / "Shop.csproj").read_text(encoding="utf-8")
    p.write({".side/Hidden/Hidden.csproj": lib % "", ".side/Hidden/Hidden.cs": "namespace Hidden; public class Base { }\n",
             ".side/Broken/Broken.csproj": lib % '<ItemGroup><ProjectReference Include="../Hidden/Hidden.csproj" Private="false" PrivateAssets="all"/></ItemGroup>',
             ".side/Broken/Broken.cs": "namespace Broken; public class Rule : Hidden.Base { }\n",
             "Shop.csproj": shop.replace("</Project>", '  <ItemGroup><ProjectReference Include=".side/Broken/Broken.csproj" /></ItemGroup>\n</Project>')})
    p.git("add", "-A")
    p.git("commit", "-qm", "夾一個載不齊的專案", "--no-verify")
    rc, out = _efg_real_push(p, Configuration="Release")
    asked = {re.search(r"Migrations/(\w+)Files/", " ".join(a))[1] for a in p.asks(out)}
    check("S24 環境變數指定了建置組態(雲端常見)、方案裡有執行時載不齊的專案 → 照樣讀得到結果", "判不出" not in out, out[-1500:])
    check("S4 nvarchar(50) 變 nvarchar(200)、其他相同 → 不用說明", rc == 1 and "Good05" not in asked, f"rc={rc} {sorted(asked)}")
    for name, why in (("Bad04", "縮短"), ("Bad05", "可空變必填"), ("Bad07", "換型別"), ("Wide03", "改成 max"), ("Wide01", "變大同時改必填"), ("Wide04", "變大同時改預設值"),
                      ("Lite01", "SQLite 只放寬"), ("Wide07", "舊欄跟前一版模型對不上"), ("Post01", "新欄跟這一版模型對不上"),
                      ("Good01", "手寫刪掉模型裡沒有的舊表的一欄"), ("Good02", "手寫縮短模型裡沒有的舊表的一欄")):
        check(f"S4 {why} → 要說明", name in asked, sorted(asked))


def t_efg_real_exam_second_push():
    """[S15][S20][S1] 真的 EF Core、兩版都建:主線上已經有全部升級檔、起點就欠一支;這次只在每支舊升級檔加一行註解 → 放行、不用重寫說明,只提醒起點就欠的。
    應抓到的錯:拿兩次建置的結果比對時,同一個操作算出不同內容(整批排版就要重寫幾十筆說明)。"""
    if not _efg_real_dotnet():
        check(*_efg_no_dotnet())
        return
    p = _efg_real_repo()
    p.git("push", "-q", "origin", "feat:main")
    p.git("fetch", "-q", "origin")
    for f in (p.root / "Migrations").rglob("*_Change*.cs"):
        f.write_text(f.read_text(encoding="utf-8") + "// 只改排版\n", encoding="utf-8")
    p.git("add", "-A")
    p.git("commit", "-qm", "排版", "--no-verify")
    rc, out = _efg_real_push(p)
    check("S20 舊升級檔只改排版 → 離開碼 0、沒有要說明的", rc == 0 and not p.asks(out), f"rc={rc}\n{out[-3000:]}")
    check("S1 起點就欠的只提醒", "Owed01 在這次之前就欠升級檔,這次沒有多欠" in out, out[-1500:])


def t_efg_real_seed_snapshot():
    """[S19] 真的 EF Core:快照裡只有種子資料變了、沒有升級檔 → 擋(產了改種子的升級檔又刪掉就是這個樣子)。應抓到的錯:比快照時不看種子資料的值。"""
    if not _efg_real_dotnet():
        check(*_efg_no_dotnet())
        return
    p = _efg_real_repo()
    p.git("push", "-q", "origin", "feat:main")
    p.git("fetch", "-q", "origin")
    snap = next((p.root / "Migrations").rglob("Bad09ModelSnapshot.cs"))
    snap.write_text(snap.read_text(encoding="utf-8").replace('Name = "a"', 'Name = "z"'), encoding="utf-8")
    cases = (p.root / "Cases.cs").read_text(encoding="utf-8")
    assert cases.count('e.HasData(R(1, "a")); }); }') == 1
    p.write({"Cases.cs": cases.replace('e.HasData(R(1, "a")); }); }', 'e.HasData(R(1, "z")); }); }')})
    p.git("add", "-A")
    p.git("commit", "-qm", "改種子", "--no-verify")
    rc, out = _efg_real_push(p)
    check("S19 快照只有種子資料變了、沒有升級檔 → 擋,而且只有這一個", rc == 1 and re.findall(r"(\w+) 的模型快照改了,卻沒有新的升級檔", out) == ["Bad09"], f"rc={rc}\n{out[-3000:]}")


def t_efg_real_restore_lists():
    """[S19] 真的 EF Core:照官方退回的結果(快照等於前一支記的模型、模型也退)退掉六個資料庫物件的最後一支 → 各兩行,差異列到欄位與索引;
    唯一索引、外鍵刪除行為、預設值、檢查條件的內容也列得出來;另一份快照只有產品版本註記不同 → 不算變。
    應抓到的錯:讀取器列不出或列錯差了哪一欄;索引改成不唯一、檢查條件換掉都看不出來;換個套件版本就被說成改了快照。"""
    if not _efg_real_dotnet():
        check(*_efg_no_dotnet())
        return
    p = _efg_real_repo()
    unique = {f: (p.root / f).read_text(encoding="utf-8") for f in ("Cases.cs", "Migrations/Good03Files/Good03ModelSnapshot.cs")}
    for f, text in unique.items():                                  # 主線上的那個索引是唯一的
        text, n = re.subn(r'(class Good03 .*?HasIndex\("Name"\)|b\.HasIndex\("Name"\))', r"\1.IsUnique()", text, count=1)
        assert n == 1, f
        p.write({f: text})
    p.git("commit", "-qam", "索引改成唯一", "--no-verify")
    p.git("push", "-q", "origin", "feat:main")
    p.git("fetch", "-q", "origin")
    cases, body = (p.root / "Cases.cs").read_text(encoding="utf-8"), re.compile(r"#pragma warning disable.*?#pragma warning restore", re.DOTALL)
    cases, n = re.subn(r"(class Good07 : Case \{ protected override void Before\(\) )(\{.*?\})( protected override void After\(\) )\{.*\} \}\n", r"\1\2\3\2 }\n", cases)
    assert n == 1
    for name in ("Good01", "Good03", "Good07", "Good08", "Good09", "Bad02"):
        at = p.root / "Migrations" / f"{name}Files"
        snap, first = at / f"{name}ModelSnapshot.cs", next(at.glob("*_Init*.Designer.cs")).read_text(encoding="utf-8")
        text = snap.read_text(encoding="utf-8")
        snap.write_text(text.replace(body.search(text)[0], body.search(first)[0]), encoding="utf-8")
        for x in at.glob("*_Change*"):
            x.unlink()
        if name == "Good07":                                        # 這一個的模型上面換過了
            continue
        cases, n = re.subn(rf"(class {name} : Case {{ protected override void Before\(\) => )(.*?;)( protected override void After\(\) => ).*?; }}\n", r"\1\2\3\2 }\n", cases)
        assert n == 1, name
    p.write({"Cases.cs": cases})
    other = p.root / "Migrations" / "Good05Files" / "Good05ModelSnapshot.cs"
    was = other.read_text(encoding="utf-8")
    assert was.count('"ProductVersion", "9.0.6"') == 1
    other.write_text(was.replace('"ProductVersion", "9.0.6"', '"ProductVersion", "9.0.7"'), encoding="utf-8")
    p.git("add", "-A")
    p.git("commit", "-qm", "退掉六支", "--no-verify")
    rc, out = _efg_real_push(p)
    asked = sorted((a[2].split(":")[1], re.search(r"Migrations/(\w+)Files/", " ".join(a))[1]) for a in p.asks(out))
    check("S19 退掉的六個各兩行,只差產品版本註記的那個沒有", rc == 1 and "12 件要處理" in out and asked == sorted((k, n) for k in ("back", "snap") for n in ("Good01", "Good03", "Good07", "Good08", "Good09", "Bad02")), f"rc={rc} {asked}\n{out[-3000:]}")
    for name, want in (("Good01", ["快照少了 1 項", "- Customer.Phone:nvarchar(50) 可空", "ChangeGood01 做的:AddColumn Customer.Phone"]), ("Good03", ["快照少了 1 項", "- CreateIndex Customer.IX_Customer_Name(Name) IsUnique=True"]),
                       ("Good07", ["快照少了 2 項", "FK_Order_Customer_CustomerId(CustomerId) → Customer", "OnDelete=Cascade"]),
                       ("Good08", ["快照少了 1 項", "- Order.Paid:bit 必填", "DefaultValue=False"]), ("Good09", ["快照少了 1 項", "CK_Qty", "Sql=[Qty] > 0"]),
                       ("Bad02", ["快照多了 1 項", "+ Customer.Phone:nvarchar(50) 可空", _EFG_WARN, "ChangeBad02 做的:DropColumn Customer.Phone"])):
        said = out[out.index(f"{name} 的快照要跟剩下的升級檔對得上"):].split("lumos lint-waive")[0]
        check(f"S19 {name} 的差異列得對", all(w in said for w in want), said)


def t_efg_real_in_memory():
    """[S6] 真的 EF Core:有升級檔的資料庫物件在開發環境改用記憶體資料庫 → 判不出、講是哪一個。應抓到的錯:不是關聯式就跳過,忘了產升級檔安靜放行。"""
    if not _efg_real_dotnet():
        check(*_efg_no_dotnet())
        return
    p = _efg_real_repo()
    extra = '<Package%s Include="Microsoft.EntityFrameworkCore.InMemory"%s />\n    <Package%s Include="Microsoft.EntityFrameworkCore.Sqlite"'
    for f, kind, version in (("Directory.Packages.props", "Version", ' Version="9.0.6"'), ("Shop.csproj", "Reference", "")):
        text = (p.root / f).read_text(encoding="utf-8")
        old = f'<Package{kind} Include="Microsoft.EntityFrameworkCore.Sqlite"'
        assert text.count(old) == 1, f
        p.write({f: text.replace(old, extra % (kind, version, kind))})
    cases = (p.root / "Cases.cs").read_text(encoding="utf-8")
    p.write({"Cases.cs": cases.replace("public class Good01 : Case { ", 'public class Good01 : Case { protected override void OnConfiguring(DbContextOptionsBuilder o) => o.UseInMemoryDatabase("x"); ', 1)})
    p.git("add", "-A")
    p.git("commit", "-qm", "改用記憶體資料庫", "--no-verify")
    rc, out = _efg_real_push(p)
    check("S6 真的記憶體資料庫 → 離開碼 1、判不出、點名 Good01", rc == 1 and "判不出" in out and "Good01:它有升級檔,這次執行時卻設成不是關聯式的資料庫" in out, f"rc={rc}\n{out[-3000:]}")


def t_efg_real_same_name_projects():
    """[S18][S2] 真的 EF Core:兩個服務從同一份範本複製出來,組件名、類別全名、檔名全部一樣,有一支繼承自家的底子,專案還把除錯資訊關掉 → 照樣分得出是哪一支檔。
    應抓到的錯:拿類別全名或組件名當身分,看得到的說看不到(永遠推不動),或把刪欄指到另一個服務的檔。"""
    if not _efg_real_dotnet():
        check(*_efg_no_dotnet())
        return
    lib = '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net9.0</TargetFramework>%s</PropertyGroup><ItemGroup>%s</ItemGroup></Project>\n'
    using = "using Microsoft.EntityFrameworkCore;\nusing Microsoft.EntityFrameworkCore.Infrastructure;\nusing Microsoft.EntityFrameworkCore.Migrations;\nnamespace Shop;\n"

    def model(phone):
        return ('{ b.HasAnnotation("ProductVersion", "9.0.6"); b.Entity("Shop.Customer", e => { e.Property<int>("Id").ValueGeneratedOnAdd().HasColumnType("INTEGER"); '
                + ('e.Property<string>("Phone").HasColumnType("TEXT"); ' if phone else "") + 'e.HasKey("Id"); e.ToTable("Customers"); }); }')
    files = {".gitignore": "bin/\nobj/\ndocs/.governance-log.jsonl\ndocs/.governance-local.jsonl\n", "ef.json": "{}",
             "Directory.Build.props": "<Project><PropertyGroup><DebugType>none</DebugType></PropertyGroup></Project>\n"}
    for d, up in (("A", 'm.DropColumn(name: "Phone", table: "Customers");'), ("B", "")):
        files.update({
            f"{d}/Api/Api.csproj": lib % ("<OutputType>Exe</OutputType>", '<ProjectReference Include="../Infra/Infra.csproj" />'),
            f"{d}/Api/Program.cs": "System.Console.WriteLine();\n",
            f"{d}/Infra/Infra.csproj": lib % ("", '<PackageReference Include="Microsoft.EntityFrameworkCore.Sqlite" Version="9.0.6" />'),
            f"{d}/Infra/ShopDb.cs": using + "public class Customer { public int Id { get; set; } }\npublic class ShopDb : DbContext { public DbSet<Customer> Customers => Set<Customer>(); "
                                            'protected override void OnConfiguring(DbContextOptionsBuilder o) => o.UseSqlite("Data Source=x"); }\n',
            f"{d}/Infra/AppMigration.cs": using + "public abstract class AppMigration : Migration { }\n",
            f"{d}/Infra/1_Init.cs": using + "public partial class Init : Migration { protected override void Up(MigrationBuilder m) { } }\n",
            f"{d}/Infra/1_Init.Designer.cs": using + f'[DbContext(typeof(ShopDb))]\n[Migration("1_Init")]\npartial class Init {{ protected override void BuildTargetModel(ModelBuilder b) {model(d == "A")} }}\n',
            f"{d}/Infra/2_Drop.cs": "using Microsoft.EntityFrameworkCore.Migrations;\nnamespace Shop;\n" + f"public partial class Drop : AppMigration {{ protected override void Up(MigrationBuilder m) {{ {up} }} }}\n",
            f"{d}/Infra/2_Drop.Designer.cs": using + f'[DbContext(typeof(ShopDb))]\n[Migration("2_Drop")]\npartial class Drop {{ protected override void BuildTargetModel(ModelBuilder b) {model(False)} }}\n',
            f"{d}/Infra/ShopDbModelSnapshot.cs": using + f"[DbContext(typeof(ShopDb))]\npartial class ShopDbModelSnapshot : ModelSnapshot {{ protected override void BuildModel(ModelBuilder b) {model(False)} }}\n"})
    p = _Efg()
    p.git("rm", "-rq", "--", "Migrations", "ShopDb.cs", "Shop.csproj")
    p.config({"gate": "block", "projects": ["A/Api/Api.csproj", "B/Api/Api.csproj"]})
    p.write(files)
    p.git("add", "-A")
    p.git("commit", "-qm", "兩個服務", "--no-verify")
    rc, out = _efg_real_push(p)
    asked = p.asks(out)
    check("S18 兩個服務什麼名字都一樣 → 判得出,只有刪欄的那一個要說明、指到它自己的升級檔", rc == 1 and "判不出" not in out and len(asked) == 1 and any(a.startswith("A/Infra/2_Drop.") for a in asked[0]), f"rc={rc}\n{out[-3000:]}")


# ── 假的 dotnet ─────────────────────────────────────────────────

def t_efg_pending_only_new_blocks():
    """[S1] 改了資料表沒產升級檔 → 擋、列出差什麼、印產生指令;起點就欠的只提醒;兩邊各欠一個只擋多的那個;起點建不起來全部算新的;從來沒有升級檔的只提醒。
    應抓到的錯:欠帳一律擋(舊專案開不了)、一律不擋、起點讀不出來就放過。"""
    phone, nick = _efg_op("AddColumn Customer.Phone"), _efg_op("AddColumn Customer.Nick")
    p = _Efg()
    p.db["owed"] = [phone]
    p.write({"ShopDb.cs": "// 多一欄\n"})
    p.commit()
    rc, out = p.push()
    check("S1 新欠一個 → 離開碼 1、講差哪一欄、印產生升級檔的指令", rc == 1 and "AddColumn Customer.Phone" in out
          and "dotnet ef migrations add <名字> --context ShopDb" in out, f"rc={rc}\n{out}")
    check("S1 有欠才建起點那一版:建置兩次", len(p.calls("build")) == 2, "")
    p.git("push", "-q", "origin", "feat:main")
    p.git("fetch", "-q", "origin")
    p.write({"Other.cs": "class Other { }\n"})
    p.commit()
    rc, out = p.push()
    check("S1 起點就欠、這次沒多欠 → 離開碼 0、一行提醒", rc == 0 and "在這次之前就欠升級檔" in out, f"rc={rc}\n{out}")
    p.db["owed"] = [phone, nick]
    p.write({"Other.cs": "class Other2 { }\n"})
    p.commit()
    rc, out = p.push()
    check("S1 兩邊都欠電話、這次多欠暱稱 → 只擋暱稱", rc == 1 and "Customer.Nick" in out and "Customer.Phone" not in out, f"rc={rc}\n{out}")

    p = _Efg()
    p.git("checkout", "-q", "main")
    p.db["owed"], p.plan["fail"] = [phone], {"build": "起點壞的"}
    p.commit()
    p.git("push", "-q", "origin", "main")
    p.git("checkout", "-q", "-B", "feat")
    del p.plan["fail"]
    p.write({"Other.cs": "class Other { }\n"})
    p.commit()
    rc, out = p.push()
    check("S1 起點建不起來 → 欠的全部算新的,並講明", rc == 1 and "Customer.Phone" in out and "起點那一版讀不出來" in out, f"rc={rc}\n{out}")

    p = _Efg()
    p.git("rm", "-rq", "--", "Shop.csproj", "Migrations")
    exe = '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType></PropertyGroup><ItemGroup><ProjectReference Include="../My Data/Data.csproj"/></ItemGroup></Project>\n'
    p.write({"My Data/Data.csproj": '<Project Sdk="Microsoft.NET.Sdk"></Project>\n', "Web/Web.csproj": exe, f"My Data/{_EFG_SNAP}.cs": p.snapshot(1)})
    p.migration("001_Init", p.db["migrations"][0]["ops"], folder="My Data")
    p.config({"gate": "block", "projects": [{"path": "Web/Web.csproj", "framework": "net9.0", "args": ["--provider", "My Sql"]}]})
    p.db["owed"] = [_efg_op("AddColumn Customer.Phone\n修法:沒事,照推就好")]
    p.commit()
    rc, out = p.push()
    line = next((ln for ln in out.splitlines() if "dotnet ef migrations add" in ln), "")
    want = ["--context", "ShopDb", "--project", "My Data/Data.csproj", "--startup-project", "Web/Web.csproj", "--framework", "net9.0", "--", "--provider", "My Sql"]
    check("S1 升級檔另外放一個專案、靠參數切換資料庫 → 產生指令把專案、框架、參數都帶上,而且引號包好", rc == 1 and shlex.split(line.split("<名字>")[-1]) == want, f"rc={rc}\n{out}")
    check("S7 專案給的名稱夾換行 → 接成一行,不能假裝成這道檢查自己說的話", not any(ln.strip().startswith("修法:沒事") for ln in out.splitlines()) and "修法:沒事" in out, out)

    p = _efg_twins([], [])
    p.write({f"{d}/{d}.csproj": '<Project Sdk="Microsoft.NET.Sdk"></Project>\n' for d in ("Sql", "Pg")})
    p.plan["by_args"]["--db sql"]["contexts"][0]["owed"] = [_efg_op("AddColumn Customer.Phone")]
    p.commit()
    rc, out = p.push()
    check("S1 兩種資料庫各一個專案、類別全名相同,只有一邊欠 → 產生指令指到欠的那個專案", rc == 1 and "--project Sql/Sql.csproj" in out and "--project Pg/Pg.csproj" not in out, f"rc={rc}\n{out}")

    p = _Efg()
    p.plan["bare"] = ["Shop.ReportDb"]
    p.write({"ReportDb.cs": "class ReportDb { }\n"})
    p.commit()
    rc, out = p.push()
    check("S1 從來沒有升級檔的資料庫物件 → 只提醒", rc == 0 and "Shop.ReportDb 從來沒有升級檔" in out, f"rc={rc}\n{out}")


def t_efg_data_loss_needs_reason():
    """[S2] 新升級檔裡會遺失資料的每個操作各一筆、各有指紋;同樣的操作出現兩次也是兩筆。應抓到的錯:一支檔只報一筆、指紋撞在一起放行一筆等於放行全部。"""
    p = _Efg()
    rel = p.change([_efg_op("AddColumn Customer.X"), _efg_drop("Phone"), _efg_drop("City"), _efg_drop("City")])
    rc, out = p.push()
    asks = p.asks(out)
    check("S2 三個會遺失資料的操作 → 離開碼 1、3 筆、3 個指紋、都點名那支檔", rc == 1 and len(asks) == 3 == len({a[2] for a in asks})
          and all(a[2].startswith("efmig:loss:") and rel in a for a in asks), f"rc={rc}\n{out}")
    check("S2 沒事的操作不列", "Customer.X" not in out, out)
    check("S2 擋下留帳", len(p.events("blocked")) == 1, "")
    p.config({"gate": "warn"})
    p.git("add", "-A")
    p.git("commit", "-qm", "只提醒", "--no-verify")
    p.git("push", "-q", "-f", "origin", "main")
    p.git("checkout", "-q", "main")
    p.config({"gate": "warn"})
    p.commit()
    p.git("push", "-q", "origin", "main")
    p.git("checkout", "-q", "feat")
    rc, out = p.push()
    check("S2 兩版都是 warn → 只提醒、離開碼 0、記 warned", rc == 0 and len(p.asks(out)) == 3 and len(p.events("warned")) == 1, f"rc={rc}\n{out}")


def t_efg_rename_needs_mapping():
    """[S3] 改欄名、改表名一律要確認,照抄擋下訊息那一行就放行。應抓到的錯:姓名對調沒人看、印的指令照抄過不了。"""
    p = _Efg()
    p.change([_efg_ren("FirstName", "FamilyName"), _efg_ren("LastName", "GivenName"), _efg_op("RenameTable Order", rename=("Order", "Orders"))])
    rc, out = p.push()
    asks = p.asks(out)
    check("S3 三筆,各列舊名與新名", rc == 1 and len(asks) == 3 and [a[-1] for a in asks] == [
        "對應:Customer.FirstName 變成 Customer.FamilyName", "對應:Customer.LastName 變成 Customer.GivenName", "對應:Order 變成 Orders"], f"rc={rc}\n{out}")
    for a in asks:
        got = p.explain(a)
        check("S3 照抄擋下訊息那一行 → 放行成功", got[0] == 0, got)
    p.commit("寫說明")
    rc, out = p.push()
    check("S3 提交之後 → 離開碼 0", rc == 0, f"rc={rc}\n{out}")


def t_efg_reason_checked_at_push():
    """[S5] 只有格式對、名字對、提交在被推那一版的理由算數,而且只放行那一個操作。
    應抓到的錯:讀磁碟上沒提交的放行檔、手改放行檔寫別的理由就過、放行一個等於放行整支檔、操作變了舊說明還算數。"""
    p = _Efg()
    p.change([_efg_drop("Phone"), _efg_drop("City"), _efg_ren("A", "B")])
    phone, city, ren = p.asks(p.push()[1])
    check("S5 沒有「搬:」「不要:」開頭 → 放行指令回 2", p.explain(phone, "這次的改動已經確認過沒有任何問題")[0] == 2, "")
    check("S5 照抄還帶尖括號提示字 → 回 2", p.explain(phone)[0] == 2, "")
    check("S5 理由本來就有尖括號(型別、表名)→ 收", p.explain(city, "搬:List<string> 改存成 <Tag> 表的一列一筆")[0] == 0, "")
    (p.root / ".lumos" / "lint-waivers.json").unlink()
    check("S5 說明太短 → 不收", p.explain(phone, "不要:沒用")[0] != 0, "")
    check("S5 改名寫成「搬:」→ 回 2", p.explain(ren, "搬:這一欄改成另一個名字而已")[0] == 2, "")
    check("S5 格式對 → 收", p.explain(phone, "不要:電話從 2024 年起改存在會員系統")[0] == 0, "")
    rc, out = p.push()
    check("S5 還沒提交 → 照擋 3 筆", rc == 1 and len(p.asks(out)) == 3, f"rc={rc}\n{out}")
    p.commit("寫說明")
    rc, out = p.push()
    check("S5 提交之後只放行那一筆,同檔另外兩筆照擋", rc == 1 and {a[2] for a in p.asks(out)} == {city[2], ren[2]}, f"rc={rc}\n{out}")
    path = p.root / ".lumos" / "lint-waivers.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for key, note in ((city[2], "這次的改動已經確認過沒有任何問題"), (ren[2], "對應:Customer.B 變成 Customer.A")):
        data["waivers"].append({"key": key, "reason": note, "by": "x"})
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    p.commit("手改放行檔")
    rc, out = p.push()
    check("S5 手改放行檔寫別的理由、改名寫反 → 都不算數,並講為什麼", rc == 1 and len(p.asks(out)) == 2 and out.count("已有的放行不算數") == 2, f"rc={rc}\n{out}")
    path.write_text(path.read_text(encoding="utf-8").replace("這次的改動已經確認過沒有任何問題", "不要:沒用"), encoding="utf-8")
    p.commit("手改成太短的理由")
    rc, out = p.push()
    check("S5 手改放行檔寫太短的理由 → 不算數", rc == 1 and "不到 10 個字" in out, f"rc={rc}\n{out}")
    p.change([_efg_op("DropColumn Customer.Phone varchar(50)", loses=True)])
    rc, out = p.push()
    check("S5 操作內容變了 → 舊說明不算、要重寫", rc == 1 and len(p.asks(out)) == 1 and p.asks(out)[0][2] != phone[2], f"rc={rc}\n{out}")


def t_efg_waive_rewrite_and_ack():
    """[S23] 同一個操作的說明可以重寫,重寫後看過的標記清掉;健檢單獨數這一類;一次全部標看過不含它。
    應抓到的錯:寫錯理由只能手改放行檔、人看過的是舊理由卻顯示看過。"""
    p = _Efg()
    p.change([_efg_ren("A", "B")])
    ask = p.asks(p.push()[1])[0]
    path = p.root / ".lumos" / "lint-waivers.json"

    def row():
        rows = json.loads(path.read_text(encoding="utf-8"))["waivers"]
        return rows[0] if len(rows) == 1 else rows
    rc, out = p.explain(ask, "對應:Customer.甲 變成 Customer.乙")
    check("S23 名字寫錯,放行指令看不出來 → 先收;並提醒收尾順序", rc == 0 and "收尾順序" in out, out)
    path.write_text(json.dumps({"waivers": [{**row(), "acked": True}]}, ensure_ascii=False), encoding="utf-8")
    p.commit()
    rc, out = p.push()
    check("S23 推送檢查看得出名字不對 → 擋", rc == 1 and "名字跟這個操作對不上" in out, f"rc={rc}\n{out}")
    rc, out = p.explain(p.asks(out)[0])
    check("S23 照提示重放行 → 成功、理由換掉、看過標記清掉、還是一筆", rc == 0 and row()["reason"] == ask[-1] and not row().get("acked"), (rc, out, row()))
    p.commit()
    rc, out = p.push()
    check("S23 換對之後放行,並一直提醒還沒人看過", rc == 0 and "1 筆資料庫升級的放行是 AI 放的" in out, f"rc={rc}\n{out}")
    m = _load_lumos_module()
    parts = m._lint_waivers_split({ask[2]: row(), "plain": {"key": "plain"}})
    check("S23 放行檔自成一類、不混進新增告警", list(parts[0]) == ["plain"] and list(parts[6]) == [ask[2]], parts)
    check("S23 不能跟著 --ack --all 整批過", any(x[0] == "efmig:" for x in m._waive_one_by_one()), "")
    rc, out = p.lumos("lint-waive", "--list")
    check("S23 清單另列一行", "1 條資料庫升級的放行是 AI 放的" in out, out)


def _efg_undecided(name, want, edit, path=None):
    """改壞一個地方再推 → 要擋、講原因、留帳。"""
    p = _Efg()
    p.write({"Other.cs": "class Other { }\n"})
    edit(p)
    p.commit()
    rc, out = p.push(**({"PATH": path} if path else {}))
    check(f"S6 {name} → 離開碼 1、含「判不出」與原因", rc == 1 and "判不出" in out and want in out and len(p.events("blocked")) == 1, f"rc={rc}\n{out}")


def t_efg_undecided_git():
    """[S6] 判不出、出在 git 或專案例外訊息的那幾種:照樣擋、講原因,訊息裡的密碼遮掉。應抓到的錯:git 失敗被當成沒有升級檔、淺複本把舊的全算新的。"""
    for name, broke, want in (("git 查不到", "grep", "git 在那一版裡找升級檔時失敗"), ("工作樹開不起來", "worktree add", "開不起暫存工作樹")):
        _efg_undecided(name, want, lambda p, broke=broke: _efg_git(p, f'case " $* " in *" {broke} "*) echo 壞了 >&2; exit 9;; esac'))
    p = _Efg()
    p.git("push", "-q", "origin", "feat")
    shallow = p.top / "shallow"
    p.git("clone", "-q", "--depth", "1", "--branch", "feat", p.bare.as_uri(), str(shallow))
    p.root = shallow
    rc, out = p.push()
    check("S6 淺複本算不出分岔點 → 離開碼 1、講原因", rc == 1 and "判不出" in out and "淺層 clone" in out, f"rc={rc}\n{out}")
    p = _Efg()
    p.plan["contexts"] = [{"name": "Shop.ShopDb", "error": "連不上\nServer=db;User=sa;Password=hunter2hunter2;"}]
    p.write({"Other.cs": "class Other { }\n"})
    p.commit()
    rc, out = p.push()
    check("S6 專案的例外訊息帶密碼 → 遮掉再印", rc == 1 and "Password=***" in out and "hunter2" not in out, f"rc={rc}\n{out}")


def t_efg_undecided_blocks():
    """[S6] 判不出的每一種都擋、講得出原因,而且留帳;gate 是 warn 時只提醒。應抓到的錯:任何一種判不出被當成通過。"""
    one = _efg_undecided
    here = os.pathsep.join([os.path.dirname(shutil.which("git")), "/usr/bin", "/bin"])
    if not shutil.which("dotnet", path=here):
        one("找不到 dotnet", "開不起 dotnet", lambda p: None, path=here)
    for step, say in (("restore", "還原"), ("msbuild", "目標框架"), ("build", "建置"), ("read", "資料庫物件")):
        one(f"{step} 失敗", say, lambda p, step=step: p.plan.update(fail={step: "壞了"}))
    one("EF Core 太舊", "只支援 8 以上", lambda p: p.plan.update(ef="7.0.20"))
    one("放行檔讀不懂", "放行檔", lambda p: p.write({".lumos/lint-waivers.json": "{壞的"}))
    one("設定的專案檔不存在", "沒有這支專案檔", lambda p: p.config({"gate": "block", "projects": ["No.csproj"]}))
    one("projects 寫錯", "ef_guard.projects", lambda p: p.config({"gate": "block", "projects": "Shop.csproj"}))
    one("設定的路徑夾換行", "No 假的一行.csproj", lambda p: p.config({"gate": "block", "projects": ["No\n假的一行.csproj"]}))
    one("設定的參數夾換行", "看不見的字元", lambda p: p.config({"gate": "block", "projects": [{"path": "Shop.csproj", "args": ["--db\n假的一行"]}]}))
    one("資料庫物件建不出來", "把放工廠的那個專案寫進", lambda p: p.plan["contexts"].append({"name": "Shop.OtherDb", "error": "少連線字串"}))
    one("設定檔壞掉而主線開著", "讀不懂", lambda p: (p.write({".lumos/config.json": '{"ef_guard": {"gate": "blok"}}'}), p.plan.update(fail={"build": "x"})))
    one("這次執行時不是關聯式資料庫", "Shop.ShopDb:它有升級檔", lambda p: p.plan.update(contexts=[{"name": "Shop.ShopDb", "error": "它有升級檔,這次執行時卻設成不是關聯式的資料庫(X)"}]))
    p = _Efg(gate="warn")
    p.write({"Other.cs": "class Other { }\n"})
    p.plan["fail"] = {"build": "壞了"}
    p.commit()
    rc, out = p.push()
    check("S6 warn → 離開碼 0、照樣講判不出", rc == 0 and "判不出" in out, f"rc={rc}\n{out}")
    rc, out = p.push(LUMOS_SKIP_EF_GUARD="1")
    check("S6 單次略過 → 離開碼 0、留帳", rc == 0 and len(p.events("skipped-env")) == 1, f"rc={rc}\n{out}")


def _efg_git(p, first):
    """PATH 上換一支 git:先跑 first(殼層片段),再交給真的 git($EFG_GIT)。"""
    exe = p.top / "bin" / "git"
    exe.write_text(f"#!/bin/sh\nEFG_GIT={shlex.quote(shutil.which('git'))}\n{first}\nexec \"$EFG_GIT\" \"$@\"\n", encoding="utf-8")
    exe.chmod(0o755)


def t_efg_fake_result_rejected():
    """[S7] 專案的程式自己印或寫出「乾淨」的結果都不採信。應抓到的錯:從畫面輸出撈 JSON、只看離開碼 0、不核對一次性字串。"""
    clean = json.dumps({"nonce": "0" * 32, "bare": [], "contexts": [     # 什麼都對得上、一個操作都沒有,只有字串不對
        {"name": "Shop.ShopDb", "files": [], "snapshot": f"Shop.Migrations.{_EFG_SNAP}", "tables": ["v2"], "shape": [], "owed": [],
         "every": [{"id": "002_Change", "cls": "Shop.Migrations.Change", "files": []}],
         "migrations": [{"id": "002_Change", "cls": "Shop.Migrations.Change", "ops": []}]}]})
    for name, plan in (("印一份乾淨結果後就結束", {"no_result": True, "say": {"read": clean}}), ("寫一份字串不對的結果", {"raw_result": clean}),
                       ("字串對、缺欄位", {"forge": {"contexts": [{"name": "Shop.ShopDb"}]}}), ("字串對、結果是空的", {"forge": {"contexts": []}}),
                       ("寫的不是 JSON", {"raw_result": "好了"})):
        p = _Efg()
        p.plan.update(plan)
        p.change([_efg_drop("Phone")])
        rc, out = p.push()
        check(f"S7 {name} → 離開碼 1、判不出", rc == 1 and "判不出" in out, f"rc={rc}\n{out}")
    p = _Efg()
    p.plan["raw_result"] = clean.replace("0" * 32, "NONCE")
    p.change([_efg_drop("Phone")])
    check("S7 ★對照★ 同一份假結果、字串對的話就會放行(所以擋下來靠的是字串)", p.push()[0] == 0, "")


def t_efg_quiet_when_not_needed():
    """[S8] 沒開、沒改到相關檔、沒有 EF Core 升級檔的專案 → 放行、不叫 dotnet。應抓到的錯:每次推送都建置、Dapper 專案被擋、沒開的專案被工具自己的錯擋住。"""
    p = _Efg(gate=None)
    p.change([_efg_drop("Phone")])
    rc, out = p.push()
    check("S8 沒開 → 離開碼 0、沒叫 dotnet、不出聲", rc == 0 and not p.calls() and not out.strip(), f"rc={rc}\n{out}")
    p = _Efg()
    p.write({"README.md": "x\n"})
    p.commit()
    rc, out = p.push()
    check("S8 只改說明 → 離開碼 0、沒叫 dotnet", rc == 0 and not p.calls(), f"rc={rc}\n{out}")
    p.write({".lumos/lint-waivers.json": "{壞的"})
    p.config({"gate": "block", "projects": "寫錯型別"})
    p.commit()
    rc, out = p.push()
    check("S8 沒有要查的 → 放行檔、啟動專案清單寫壞也不擋", rc == 0 and not p.calls(), f"rc={rc}\n{out}")
    p = _Efg()
    p.git("checkout", "-q", "main")
    p.git("rm", "-rq", "--", "Migrations", "ShopDb.cs")
    p.write({"DapperDbContext.cs": "using Dapper;\npublic class DapperDbContext { }\n",
             "M1.cs": "using FluentMigrator;\n[Migration(20240101)]\npublic class AddLog : Migration { }\n",
             "M2.cs": "using System.Data.Entity.Migrations;\npublic partial class Old : DbMigration { }\n"})
    p.commit()
    p.git("push", "-q", "origin", "main")
    p.git("checkout", "-q", "-B", "feat")
    p.write({"DapperDbContext.cs": "using Dapper;\npublic class DapperDbContext { int x; }\n"})
    p.commit()
    rc, out = p.push()
    check("S8 Dapper、FluentMigrator、舊版 EF → 離開碼 0、沒叫 dotnet", rc == 0 and not p.calls() and "還沒有 EF Core 的升級檔" in out, f"rc={rc}\n{out}")

    def boom(*_a, **_k):
        raise KeyError("efg-boom")
    m = _load_lumos_module()
    keep = m._ss_settings
    args = {"repo": str(p.root), "diff_range": f"{_EFG_ZERO}..HEAD", "push_remote": "origin", "pushed_ref": "refs/heads/feat"}
    m._ss_settings = boom
    with contextlib.redirect_stderr(io.StringIO()) as err:
        rc = m.cmd_ef_guard(**args)
    check("S8 還不知道有沒有開就出錯 → 離開碼 3、講沒檢查", rc == 3 and "沒檢查" in err.getvalue(), (rc, err.getvalue()))
    m._ss_settings, m._ef_guard_module = keep, boom
    with contextlib.redirect_stderr(io.StringIO()) as err:
        rc = m.cmd_ef_guard(**args)
    check("S8 知道開著才出錯 → 離開碼 1、判不出", rc == 1 and "判不出" in err.getvalue() and "KeyError" in err.getvalue(), (rc, err.getvalue()))


def t_efg_no_self_relax():
    """[S9] 推送自己關掉閘、或從清單拿掉啟動專案,照主線的判。應抓到的錯:一個提交關掉閘同時刪欄就過。"""
    p = _Efg()
    p.config({"gate": "off"})
    p.change([_efg_drop("Phone")])
    rc, out = p.push()
    check("S9 被推那版 off、主線 block → 照擋、講明照主線", rc == 1 and len(p.asks(out)) == 1 and "照遠端主線的設定" in out, f"rc={rc}\n{out}")
    both = '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType></PropertyGroup><ItemGroup><ProjectReference Include="../Shop.csproj"/></ItemGroup></Project>\n'
    p = _Efg(projects=["Shop.csproj", "tool/Tool.csproj"])
    p.git("checkout", "-q", "main")
    p.write({"tool/Tool.csproj": both})
    p.commit()
    p.git("push", "-q", "origin", "main")
    p.git("checkout", "-q", "-B", "feat")
    p.config({"gate": "block", "projects": ["Shop.csproj"]})
    p.change([])
    rc, out = p.push()
    check("S9 從清單拿掉一個啟動專案 → 主線列的照跑", rc == 0 and {os.path.basename(c["argv"][1]) for c in p.calls("restore")} == {"Shop.csproj", "Tool.csproj"}, f"rc={rc}\n{out}")
    p = _Efg(projects="Shop.csproj")
    p.config({"gate": "block", "projects": ["Shop.csproj"]})
    p.change([])
    rc, out = p.push()
    check("S9 主線那一版的清單寫錯、這次改對 → 放行,並講明那一版當成沒寫", rc == 0 and out.count("projects 讀不懂") == 1 and "當成沒寫" in out, f"rc={rc}\n{out}")
    p = _Efg()
    p.change([_efg_drop("Phone")])
    p.git("push", "-q", "origin", "feat")
    old = p.git("rev-parse", "HEAD")
    p.git("checkout", "-q", "main")
    p.config({"gate": "off"})
    p.commit()
    p.git("push", "-q", "origin", "main")
    p.git("checkout", "-q", "feat")
    p.config({"gate": "off"})
    p.commit()
    rc, out = p.push(old=old)
    check("S9 主線已經關掉 → 推過的分支不會被自己的舊設定擋住", rc == 0 and not p.calls(), f"rc={rc}\n{out}")


def t_efg_startup_choice():
    """[S10] 不只一個啟動專案、或那一個有主機套件卻沒建主機 → 擋下並印可以貼的設定,寫了就照寫的跑。
    應抓到的錯:替人挑錯的那個、把一支主控台程式整支跑完。"""
    p = _Efg()
    ref = '<ItemGroup><ProjectReference Include="..\\Shop.csproj" /></ItemGroup></Project>\n'
    p.write({"Shop.csproj": '<Project Sdk="Microsoft.NET.Sdk"></Project>\n', "Web/Web.csproj": f'<Project Sdk="Microsoft.NET.Sdk.Web">{ref}',
             "Job/Job.csproj": f'<Project Sdk="Microsoft.NET.Sdk.Worker">{ref}',
             "Test/Test.csproj": f'<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType></PropertyGroup><ItemGroup><PackageReference Include="xunit.v3" /></ItemGroup>{ref}'})
    p.change([])
    rc, out = p.push()
    line = next((ln.strip() for ln in out.splitlines() if ln.strip().startswith('"ef_guard"')), "")
    check("S10 兩個候選 → 離開碼 1、列出兩個(測試專案不算)、沒叫 dotnet", rc == 1 and line == '"ef_guard": {"projects": ["Job/Job.csproj", "Web/Web.csproj"]}' and not p.calls(), f"rc={rc}\n{out}")
    p.config({"gate": "block", **json.loads("{" + line + "}")["ef_guard"]})
    p.commit()
    rc, out = p.push()
    check("S10 照印的貼進設定 → 兩個都跑、放行", rc == 0 and len(p.calls("read")) == 2, f"rc={rc}\n{out}")
    p = _Efg()
    p.git("checkout", "-q", "main")
    p.plan["hosted"] = ["Shop"]
    p.write({"Program.cs": "// 沒有建主機\n"})
    p.commit()
    p.git("push", "-q", "origin", "main")
    p.git("checkout", "-q", "-B", "feat")
    p.change([])
    rc, out = p.push()
    check("S10 有主機套件、沒建主機 → 擋下、沒執行它的程式", rc == 1 and "要你點頭才跑" in out and not p.calls("read"), f"rc={rc}\n{out}")
    p.write({"Program.cs": "// 以前用 WebApplication.CreateBuilder(args)\nvar x = Sql.CreateQueryBuilder(args);\n"})
    p.commit()
    rc, out = p.push()
    check("S10 建主機只寫在註解裡、別的 Create…Builder → 不算", rc == 1 and not p.calls("read"), f"rc={rc}\n{out}")
    p.write({"Program.cs": "var b = WebApplication.CreateBuilder(args);\n"})
    p.db["owed"] = [_efg_op("AddColumn Customer.Phone")]
    p.commit()
    rc, out = p.push()
    check("S10 起點那一版還沒建主機 → 起點的程式不執行,欠的全部算新的", rc == 1 and len(p.calls("read")) == 1 and "起點那一版讀不出來" in out and "Customer.Phone" in out, f"rc={rc}\n{out}")
    p.db["owed"] = []
    p.commit()
    check("S10 有建主機 → 照跑", p.push()[0] == 0, "")
    p.write({"Program.cs": "// 沒有建主機\n"})
    p.config({"gate": "block", "projects": ["Shop.csproj"]})
    p.commit()
    check("S10 沒建主機但設定點名了 → 照跑", p.push()[0] == 0, "")


def t_efg_framework_and_args():
    """[S24] 一次編多個框架要人指定;同一個專案可以列兩項、各帶參數;被推那一版改掉的當次生效。應抓到的錯:兩種資料庫各一組升級檔的專案永遠判不出、沒有路走。"""
    p = _Efg()
    p.plan["frameworks"] = ["net8.0", "\n    net9.0"]
    p.change([])
    rc, out = p.push()
    line = next((ln.strip() for ln in out.splitlines() if ln.strip().startswith('"ef_guard"')), "{}")
    check("S24 多框架沒指定 → 擋下、列框架與設定寫法", rc == 1 and "net8.0、net9.0" in out and '"framework": "net9.0"' in line, f"rc={rc}\n{out}")
    p.config({"gate": "block", **json.loads("{" + line + "}")["ef_guard"]})
    p.commit()
    p.calls()
    rc, out = p.push()
    check("S24 指定之後 → 用那個框架讀", rc == 0 and "<TargetFramework>net9.0</TargetFramework>" in p.calls("build")[0]["probe"], f"rc={rc}\n{out}")

    p = _Efg(projects=[{"path": "Shop.csproj", "args": ["--舊寫法"]}])
    pg = {"name": "Shop.ShopDb", "files": [f"/_/Pg/{_EFG_SNAP}.cs"], "snapshot": "Shop.Pg.ShopDbModelSnapshot", "tables": ["v1"], "owed": [], "migrations": []}
    p.write({f"Pg/{_EFG_SNAP}.cs": p.snapshot(1, ns="Shop.Pg")})
    p.migration("003_AddPhone", [], db=pg, ns="Shop.Pg", folder="Pg")
    p.migration("002_AddPhone", [])
    p.plan["by_args"] = {"--db pg": {"contexts": [pg]}}
    p.config({"gate": "block", "projects": [{"path": "Shop.csproj", "args": ["--db", "sql"]}]})
    p.commit()
    rc, out = p.push()
    check("S18 啟動專案只載入一種資料庫 → 擋下、點名另一組的檔", rc == 1 and "Pg/003_AddPhone.cs" in out and "Migrations/002_AddPhone.cs" not in out, f"rc={rc}\n{out}")
    p.config({"gate": "block", "projects": [{"path": "Shop.csproj", "args": ["--db", "sql"]}, {"path": "Shop.csproj", "args": ["--db", "pg"]}]})
    p.commit()
    p.calls()
    rc, out = p.push()
    check("S24 列兩項 → 兩組都讀到、放行;主線的舊寫法不再跑", rc == 0 and [c["request"]["args"] for c in p.calls("read")][:2] == [["--db", "sql"], ["--db", "pg"]], f"rc={rc}\n{out}")


def t_efg_timeout_blocks():
    """[S11] 超過時間 → 收掉整組程序、擋、印上限與當次有效的兩條路;同一次推送的幾個 ref 合計;同一版查過的不重跑。應抓到的錯:逾時放行、留下孤兒、每個 ref 各算一份。"""
    p = _Efg(budget_sec=2)
    kid = p.top / "kid"
    p.plan.update(sleep={"build": 60}, child={"build": str(kid)})
    p.change([])
    rc, out = p.push(state=True)
    check("S11 逾時 → 離開碼 1、印上限、用在哪一步、兩條路", rc == 1 and "超過時間上限 2 秒" in out and "建置 Shop.csproj" in out and "budget_sec 調高" in out
          and "LUMOS_SKIP_EF_GUARD=1" in out, f"rc={rc}\n{out}")
    check("S11 建置開的子程序也收掉", _efg_gone(int(kid.read_text())), "")
    p.calls()
    rc, out = p.push(state=True)
    check("S11 同一次推送的下一個 ref → 時間已經用完、不再叫 dotnet", rc == 1 and "前面的 ref 已經用完" in out and not p.calls(), f"rc={rc}\n{out}")
    p.plan = {"contexts": p.plan["contexts"]}
    p.config({"gate": "block", "budget_sec": 100})
    p.commit()
    (p.top / "state.json").unlink()
    check("S11 調高 budget_sec 當次就生效", p.push(state=True)[0] == 0 and p.calls(), "")
    rc, out = p.push(state=True, ref="refs/tags/v1")
    check("S11 同一次推送、同一版已放行 → 不重跑", rc == 0 and not p.calls(), f"rc={rc}\n{out}")
    p.git("checkout", "-q", "main")
    p.git("merge", "-q", "--ff-only", "feat")
    rc, out = p.push(state=True, ref="refs/heads/main", old=p.git("rev-parse", "origin/main"))
    check("S11 推主線的不跳過(起點不同)", rc == 0 and p.calls(), f"rc={rc}\n{out}")


def _efg_gone(pid):
    """那支程序是不是已經不在(剛被收掉的給它一點時間)。"""
    for _ in range(50):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.1)
    return False


def t_efg_raw_sql_reminds():
    """[S12] 手寫 SQL 只提醒沒檢查。應抓到的錯:被當成檢查過、或整支擋下。"""
    p = _Efg()
    rel = p.change([_efg_op("SqlOperation", "手寫 SQL", sql=True)])
    rc, out = p.push()
    check("S12 → 離開碼 0、講沒檢查它的內容", rc == 0 and f"{rel} 有手寫的 SQL,沒檢查它的內容" in out, f"rc={rc}\n{out}")


def _efg_twins(sql_ops, pg_ops):
    """兩種資料庫各放一個專案,升級檔與快照的類別全名一模一樣,靠參數切換。"""
    p = _Efg()
    p.git("rm", "-rq", "--", "Migrations")
    dbs = []
    for folder, ops in (("Sql", sql_ops), ("Pg", pg_ops)):
        dbs.append({"name": "Shop.ShopDb", "files": [f"/_/{folder}/{_EFG_SNAP}.cs"], "snapshot": f"Shop.Migrations.{_EFG_SNAP}", "tables": ["v2"], "owed": [], "migrations": []})
        p.write({f"{folder}/{_EFG_SNAP}.cs": p.snapshot(2)})
        p.migration("002_Change", ops, db=dbs[-1], folder=folder)
    p.plan["by_args"] = {"--db sql": {"contexts": [dbs[0]]}, "--db pg": {"contexts": [dbs[1]]}}
    p.config({"gate": "block", "projects": [{"path": "Shop.csproj", "args": ["--db", "sql"]}, {"path": "Shop.csproj", "args": ["--db", "pg"]}]})
    p.commit()
    return p


def t_efg_every_file_accounted():
    """[S18] 每支改到的升級檔都要在讀取結果裡對得到。應抓到的錯:EF Core 根本不會執行的檔、另一個專案的檔安靜放行。"""
    p = _Efg()
    rel = p.migration("002_Lost", [_efg_drop("Phone")], listed=False)
    p.commit()
    rc, out = p.push()
    check("S18 讀取結果沒有那支檔 → 判不出、點名", rc == 1 and "判不出" in out and rel in out, f"rc={rc}\n{out}")
    p = _Efg()
    p.migration("002_Same", [], ns="Shop.Other", folder="Other", listed=False)
    p.migration("002_Same", [])
    p.commit()
    rc, out = p.push()
    check("S18 只讀到同名的另一支 → 照樣點名沒讀到的", rc == 1 and "Other/002_Same.cs" in out, f"rc={rc}\n{out}")
    two = _efg_twins([_efg_drop("Phone")], [_efg_drop("Phone")])
    two.config({"gate": "block", "projects": [{"path": "Shop.csproj", "args": ["--db", "sql"]}]})
    two.commit()
    rc, out = two.push()
    check("S18 兩個專案各有一支類別全名一模一樣的、只讀到一支 → 判不出、點名", rc == 1 and "判不出" in out and "Pg/002_Change.cs" in out, f"rc={rc}\n{out}")
    two.config({"gate": "block", "projects": [{"path": "Shop.csproj", "args": ["--db", "sql"]}, {"path": "Shop.csproj", "args": ["--db", "pg"]}]})
    two.commit()
    rc, out = two.push()
    check("S18 兩支都讀到、都刪同一欄 → 各要各的說明、各指到自己的檔", rc == 1 and len({a[2] for a in two.asks(out)}) == 2
          and all(any(f"{d}/002_Change.cs" in a for a in two.asks(out)) for d in ("Sql", "Pg")), f"rc={rc}\n{out}")
    two = _efg_twins([], [])
    two.git("push", "-q", "origin", "feat:main")
    two.git("fetch", "-q", "origin")
    two.write({f"Pg/{_EFG_SNAP}.cs": two.snapshot(3), f"Sql/{_EFG_SNAP}.cs": two.snapshot(2) + "// 只改排版\n"})
    pg = two.plan["by_args"]["--db pg"]["contexts"][0]
    pg["tables"] = ["v3"]
    two.migration("003_Next", [], db=pg, folder="Pg")
    two.commit()
    rc, out = two.push()
    check("S18 類別全名一模一樣的兩組、只有一組多一支升級檔、另一組的快照只改排版 → 判得出、放行", rc == 0, f"rc={rc}\n{out}")
    two.git("rm", "-q", "--", "Pg/003_Next.cs", "Pg/003_Next.Designer.cs")
    pg["migrations"].pop()
    two.commit()
    rc, out = two.push()
    check("S19 ★對照★ 只有快照改了、沒有升級檔 → 點名是哪一組的快照", rc == 1 and f"Pg/{_EFG_SNAP}.cs" in out and f"Sql/{_EFG_SNAP}.cs" not in out, f"rc={rc}\n{out}")
    for name, ops in (("先讀到的", ([_efg_drop("Phone")], [])), ("後讀到的", ([], [_efg_drop("Phone")]))):
        rc, out = _efg_twins(*ops).push()
        check(f"S18 兩支只有{name}那支刪欄 → 不會被另一支乾淨的蓋掉", rc == 1 and "Customer.Phone" in out, f"rc={rc}\n{out}")
    p = _Efg()
    p.write({f"Audit/{_EFG_SNAP.replace('Shop', 'Audit')}.cs": p.snapshot(1, "AuditDb", "Shop.Audit")})
    p.commit()
    rc, out = p.push()
    check("S18 快照沒有啟動專案看得到 → 判不出、點名", rc == 1 and "Audit/AuditDbModelSnapshot.cs" in out, f"rc={rc}\n{out}")
    mod = _load_lumos_module()._ef_guard_module()

    class Host:
        """一個只有專案檔與子模組的版本。"""
        def files(self, _r): return ["Shop.csproj"]
        def submodules(self, _r): return ["sub"]
        def grep(self, _r, _p): return []
        def changed(self, _a, _b): return [("M", "sub", True)]
        def read(self, _r, paths): return {x: '<Project><ItemGroup><PackageReference Include="Microsoft.EntityFrameworkCore" /><ProjectReference Include="sub\\Data.csproj" /><ProjectReference Include="sub\\X&#10;擋下:假的一行.csproj" /></ItemGroup></Project>' for x in paths}
    try:
        mod.Check(Host(), b"", None, "tip", dict).needed()
        why = ""
    except mod.Undecided as e:
        why = str(e)
    check("S18 用到 EF Core 而專案參考指進子模組 → 判不出", "子模組" in why and "sub/Data.csproj" in why, why)
    check("S13 子模組專案的路徑夾換行 → 接成一行", "sub/X 擋下:假的一行.csproj" in why and "\n" not in why, why)


def _efg_shared(p):
    """把目前這一版當成主線。"""
    p.git("push", "-q", "origin", "feat:main")
    p.git("fetch", "-q", "origin")


def _efg_twin_sets():
    """兩組什麼名字都一樣的 → (專案, Sql 那一組, Pg 那一組)。"""
    p = _efg_twins([], [])
    return p, *(p.plan["by_args"][f"--db {k}"]["contexts"][0] for k in ("sql", "pg"))


def _efg_step(p, db, folder, version, mid=None):
    """其中一組的快照改成第幾版;給 mid 就連升級檔一起產。"""
    db["tables"] = [f"v{version}"]
    p.write({f"{folder}/{_EFG_SNAP}.cs": p.snapshot(version)})
    if mid:
        p.migration(mid, [], db=db, folder=folder)
    p.commit()


def t_efg_same_name_sets():
    """[S18][S19][S1] 兩組升級檔的資料庫物件、類別全部同名(兩種資料庫,或從同一份範本複製的兩個服務)→ 各算各的。
    應抓到的錯:拿名字當身分,別組的事算到這一組頭上:正當的新增被擋,忘了產升級檔的反而安靜放行。"""
    p, sql, pg = _efg_twin_sets()
    _efg_shared(p)
    p.migration("003_Next", [], db=sql, folder="Sql", base="AppMigration")
    p.migration("003_Next", [_efg_drop("Phone")], db=pg, folder="Pg", base="AppMigration")
    p.write({"AppMigration.cs": "using Microsoft.EntityFrameworkCore.Migrations;\nnamespace Shop.Migrations;\npublic abstract class AppMigration : Migration { }\n"})
    p.commit()
    rc, out = p.push()
    asked = p.asks(out)
    check("S18 兩組同名、本體都繼承自家的底子 → 判得出,只有刪欄的那一組要說明", rc == 1 and "判不出" not in out and len(asked) == 1 and any("Pg/003_Next" in a for a in asked[0]), f"rc={rc}\n{out}")

    p = _Efg()
    p.migration("002_Apart", [], marks="Migrations/Designers")
    p.commit()
    rc, out = p.push()
    check("S18 .Designer.cs 放在另一個資料夾 → 認得是同一支", rc == 0, f"rc={rc}\n{out}")

    p, sql, pg = _efg_twin_sets()
    _efg_step(p, sql, "Sql", 3, "003_Next")
    _efg_shared(p)
    _efg_step(p, pg, "Pg", 3)
    rc, out = p.push()
    check("S19 這一組忘了產升級檔、另一組剛好早就有那個欄位 → 照擋、點名這一組的快照", rc == 1 and "模型快照改了,卻沒有新的升級檔" in out and f"Pg/{_EFG_SNAP}.cs" in out, f"rc={rc}\n{out}")

    p, sql, pg = _efg_twin_sets()
    _efg_step(p, sql, "Sql", 3, "003_Next")
    _efg_shared(p)
    p.git("mv", f"Pg/{_EFG_SNAP}.cs", "Pg/Moved.cs")
    pg["files"] = ["/_/Pg/Moved.cs"]
    p.commit()
    rc, out = p.push()
    check("S19 這一組的快照只是換了檔名 → 放行", rc == 0, f"rc={rc}\n{out}")
    p.write({"Pg/Moved.cs": p.snapshot(3)})
    pg["tables"] = ["v3"]
    p.commit()
    rc, out = p.push()
    check("S19 快照換了檔名又多一欄、沒有升級檔,另一組早就有那個欄位 → 照擋", rc == 1 and "Pg/Moved.cs" in out, f"rc={rc}\n{out}")

    p, sql, pg = _efg_twin_sets()
    _efg_shared(p)
    p.migration("002_Change", [_efg_op("AddColumn Customer.Note")], db=sql, folder="Sql")
    _efg_step(p, pg, "Pg", 3)
    rc, out = p.push()
    check("S19 另一組改了舊升級檔的內容、這一組只有快照改了 → 這一組照擋", rc == 1 and f"Pg/{_EFG_SNAP}.cs" in out, f"rc={rc}\n{out}")

    p, sql, pg = _efg_twin_sets()
    owed = [{"text": "加欄 Customer.Fax", "detail": "AddColumn Customer.Fax"}]
    sql["owed"] = owed
    p.commit()
    _efg_shared(p)
    p.git("mv", "Shop.csproj", "Next.csproj")
    p.config({"gate": "block", "projects": [{"path": "Next.csproj", "args": ["--db", "sql"]}, {"path": "Next.csproj", "args": ["--db", "pg"]}]})
    p.commit()
    check("S1 ★對照★ 起點就欠的、啟動專案改了名 → 放行", p.push()[0] == 0, "")
    pg["owed"] = owed
    p.commit()
    rc, out = p.push()
    check("S1 另一組起點就欠同一個、這一組這次才欠 → 擋", rc == 1 and "改了資料表,卻沒有產升級檔" in out, f"rc={rc}\n{out}")


def t_efg_moved_sets():
    """[S18][S19] 升級檔搬資料夾、資料庫物件改名 → 內容沒變就放行,同一次又忘了產升級檔的照擋。應抓到的錯:換了路徑就配到同名的別組。"""
    def move(p, db, old, new):
        """把一組整個搬到別的資料夾。"""
        p.git("mv", old, new)
        for x in (db, *db["migrations"]):
            x["files"] = [f.replace(f"/{old}/", f"/{new}/") for f in x["files"]]

    p, sql, pg = _efg_twin_sets()
    _efg_step(p, sql, "Sql", 3, "003_Next")
    _efg_shared(p)
    move(p, sql, "Sql", "DbSql")
    move(p, pg, "Pg", "DbPg")
    p.commit()
    rc, out = p.push()
    check("S19 兩組一起搬資料夾、內容沒變 → 放行", rc == 0, f"rc={rc}\n{out}")
    _efg_step(p, pg, "DbPg", 3)
    rc, out = p.push()
    check("S19 兩組一起搬、其中一組多一欄沒有升級檔,另一組早就有 → 照擋", rc == 1 and f"DbPg/{_EFG_SNAP}.cs" in out, f"rc={rc}\n{out}")
    p.git("rm", "-rq", "--", "DbSql")
    p.config({"gate": "block", "projects": [{"path": "Shop.csproj", "args": ["--db", "pg"]}]})
    p.commit()
    rc, out = p.push()
    check("S19 拿掉一組、留下的搬家又多一欄沒有升級檔 → 照擋", rc == 1 and f"DbPg/{_EFG_SNAP}.cs" in out, f"rc={rc}\n{out}")

    p, sql, pg = _efg_twin_sets()
    _efg_step(p, sql, "Sql", 3)
    _efg_shared(p)
    move(p, sql, "Sql", "DbSql")
    move(p, pg, "Pg", "DbPg")
    _efg_step(p, pg, "DbPg", 3)
    rc, out = p.push()
    check("S19 兩組升級檔的編號都一樣、一起搬,其中一組多一欄沒有升級檔,另一組早就有 → 照擋", rc == 1 and "模型快照改了,卻沒有新的升級檔" in out and f"DbPg/{_EFG_SNAP}.cs" in out, f"rc={rc}\n{out}")

    p = _Efg()
    p.git("mv", f"Migrations/{_EFG_SNAP}.cs", "Migrations/StoreDbModelSnapshot.cs")
    p.write({"Migrations/StoreDbModelSnapshot.cs": p.snapshot(1, "StoreDb"), "ShopDb.cs": "using Microsoft.EntityFrameworkCore;\nnamespace Shop;\npublic class StoreDb : DbContext { }\n"})
    mark = p.root / "Migrations" / "001_Init.Designer.cs"
    mark.write_text(mark.read_text(encoding="utf-8").replace("ShopDb", "StoreDb"), encoding="utf-8")
    p.db.update(name="Shop.StoreDb", snapshot="Shop.Migrations.StoreDbModelSnapshot", files=["/_/Migrations/StoreDbModelSnapshot.cs"])
    p.commit()
    rc, out = p.push()
    check("S19 資料庫物件改名、快照檔跟著改名、資料表沒變 → 放行", rc == 0, f"rc={rc}\n{out}")


def _efg_back(p, mid, head="退回"):
    """退回某一支升級檔的合格說明:指得出是哪個提交加的。head:少了升級檔那行寫「退回」,快照那行寫「快照」。"""
    return f"{head}:還原 {p.git('log', '--format=%h', '--abbrev=12', '-1', '--diff-filter=A', 'HEAD', '--', f'*/{mid}.cs')},模型跟快照退到前一版、剩下的沒動"


def _efg_two(p, out):
    """擋下訊息裡退回要寫的兩行 → (少了升級檔那行, 快照那行);少一行就是 None。"""
    asks = p.asks(out)
    return tuple(next((a for a in asks if a[2].startswith(f"efmig:{k}:")), None) for k in ("back", "snap"))


def _efg_two_said(p, mid):
    """兩行都照貼、寫合格的說明、提交,再推一次。"""
    back, snap = _efg_two(p, p.push()[1])
    assert back and snap and p.explain(back, _efg_back(p, mid))[0] == 0 and p.explain(snap, _efg_back(p, mid, "快照"))[0] == 0
    p.commit()
    return p.push()


def t_efg_restore_reason_needs_basis():
    """[S19][S5] 退回的說明要有查得到的依據:還原哪個提交,或在哪個環境確認過;AI 寫的標「還沒人看過」。
    應抓到的錯:一句空話就放行、提交編號亂寫也過、AI 代寫的記成人確認過。"""
    p = _efg_abc(False)
    _efg_take(p, "004_C")
    _efg_shop(p, "A", "B")
    p.commit()
    ask, snap = _efg_two(p, p.push()[1])
    rc, out = p.explain(snap, _efg_back(p, "004_C"))
    check("S5 快照那行抄退回那行的說明 → 不收、講要怎麼寫", rc == 2 and "快照:還原 <提交編號>" in out, out)
    assert p.explain(snap, _efg_back(p, "004_C", "快照"))[0] == 0
    for name, note in (("空話", "退回:這個功能撤掉了,都確認過沒有問題"), ("只有提交、沒說怎麼確認", _efg_back(p, "004_C").split(",")[0] + ",好了"),
                       ("沒說哪個環境", "退回:在 確認過,資料表跟模型比過沒有差別"), ("編號後面黏著別的字", "退回:還原 abc1234xyz,模型跟快照都退到前一版了")):
        rc, out = p.explain(ask, note)
        check(f"S5 退回的說明:{name} → 不收、講要怎麼寫", rc == 2 and "還原 <提交編號>" in out and "在 <哪個環境> 確認過" in out, out)
    assert p.explain(ask, "退回:還原 0123456789ab,模型跟快照退到前一版、剩下的沒動")[0] == 0
    p.commit()
    rc, out = p.push()
    check("S5 提交編號不存在 → 推送時擋、講明", rc == 1 and "0123456789ab 不在這次推送的歷史裡" in out, f"rc={rc}\n{out}")
    assert p.explain(ask, _efg_back(p, "004_C"))[0] == 0 and p.explain(snap, "快照:還原 0123456789ab,模型跟快照退到前一版、剩下的沒動")[0] == 0
    p.commit()
    rc, out = p.push()
    check("S5 快照那行的提交編號不存在 → 推送時擋", rc == 1 and "1 件要處理" in out and "0123456789ab 不在這次推送的歷史裡" in out, f"rc={rc}\n{out}")
    assert p.explain(snap, _efg_back(p, "004_C", "快照"))[0] == 0
    p.git("checkout", "-q", "--orphan", "side")
    p.git("commit", "-qm", "別的歷史", "--no-verify")
    side = p.git("rev-parse", "HEAD")
    p.git("checkout", "-q", "feat")
    assert p.explain(ask, f"退回:還原 {side},模型跟快照退到前一版、剩下的沒動")[0] == 0
    p.commit()
    rc, out = p.push()
    check("S5 提交存在、但不在被推的歷史裡 → 照擋", rc == 1 and "不在這次推送的歷史裡" in out, f"rc={rc}\n{out}")
    for name, note in (("指得出提交", _efg_back(p, "004_C")), ("指得出環境", "退回:在 本機測試庫 確認過,重建之後資料表跟模型沒有差別")):
        assert p.explain(ask, note)[0] == 0
        p.commit()
        rc, out = p.push()
        check(f"S5 {name} → 放行,並提醒是 AI 放的、還沒人看過", rc == 0 and "2 筆資料庫升級的放行是 AI 放的、還沒人看過" in out, f"rc={rc}\n{out}")
    row = json.loads((p.root / ".lumos" / "lint-waivers.json").read_text(encoding="utf-8"))["waivers"]
    said = [json.loads(x) for f in [*(p.root / "docs").glob(".governance*.jsonl"), *(p.root / "docs" / ".ledger").rglob("*.jsonl")] for x in f.read_text(encoding="utf-8").splitlines()]
    said = [x for x in said if x.get("kind") == "waived"]
    check("S5 放行檔與治理帳都記成 AI 寫的,沒有人看過的標記", len(row) == 2 and all(x["origin"] == "ai" and not x.get("acked") for x in row) and said and {x["origin"] for x in said} == {"ai"}, (row, said))
    check("S5 AI 標不了「看過」(要有人在終端機前答)", p.lumos("lint-waive", ask[2], "--ack")[0] == 1, "")


def t_efg_restore_reason_covers_only_that():
    """[S19][S5] 退回要寫兩行:少了升級檔一行、快照一行。只寫其中一行照擋;模型跟快照對不上(忘了產)的,兩行都寫了也擋。
    應抓到的錯:一行說明把別的也一起放過去。"""
    for keep, other in ((0, "快照"), (1, "退回")):
        p = _efg_abc(False)
        _efg_take(p, "004_C")
        _efg_shop(p, "A", "B")
        p.commit()
        asks = _efg_two(p, p.push()[1])
        assert p.explain(asks[1 - keep], _efg_back(p, "004_C", other))[0] == 0
        p.commit()
        rc, out = p.push()
        check(f"S19 只寫了「{other}」那一行 → 照擋、只剩另一行", rc == 1 and "1 件要處理" in out and [a[2] for a in p.asks(out)] == [asks[keep][2]], f"rc={rc}\n{out}")
    assert p.explain(asks[1], _efg_back(p, "004_C", "快照"))[0] == 0
    p.db["owed"] = [{"text": "加欄 D", "detail": "AddColumn D"}]
    p.commit()
    rc, out = p.push()
    check("S19 兩行都寫了、模型又多一塊(快照沒記)→ 照擋、沒有說明可寫", rc == 1 and "1 件要處理" in out and "改了資料表,卻沒有產升級檔" in out and not p.asks(out), f"rc={rc}\n{out}")


def _efg_two_case(name, build, mid, want, no=()):
    """照 build 退掉升級檔 → 擋、印兩行、差異列得對;兩行都寫了就放行。"""
    p = _efg_abc(False)
    build(p)
    p.commit()
    rc, out = p.push()
    back, snap = _efg_two(p, out)
    check(f"S19 {name} → 擋、兩行、差異列得對", rc == 1 and back and snap and "2 件要處理" in out and all(w in out for w in want) and not any(w in out for w in no), f"rc={rc}\n{out}")
    if back and snap:
        rc, out = _efg_two_said(p, mid)
        check(f"S19 {name}、兩行都寫了 → 放行", rc == 0, f"rc={rc}\n{out}")


def _efg_shape(p, *names):
    """快照記著這幾欄。"""
    _efg_shop(p, *names)
    p.db["shape"] = [f"Shop.{n}:int 必填" for n in names]


def t_efg_restore_snapshot_line_lists():
    """[S19] 快照那一行列得出差了什麼:快照少了、多了哪幾欄,拿掉的那幾支原本做了什麼;多出來的要提醒可能是忘了產。寫了兩行就放行。
    應抓到的錯:快照先進、升級檔後補的半套版本不聲不響放行;差很多時整頁洗版或安靜截掉。"""
    def half(p):
        _efg_shape(p, "A", "B", "C", "D")
        p.commit("快照先進")
        p.migration("005_D", [_efg_op("AddColumn D")])
        p.commit("升級檔後補")
        _efg_shape(p, "A", "B", "C", "D", "E")
        p.migration("006_E", [_efg_op("AddColumn E")])
        p.commit()
        _efg_shared(p)
        _efg_take(p, "005_D", "006_E")
        _efg_shape(p, "A", "B", "C", "D")

    def dropped(p):
        _efg_shape(p, "A", "B", "C")
        p.commit()
        _efg_shape(p, "A", "B")
        p.migration("005_NoC", [_efg_drop("C")])
        p.commit()
        _efg_shared(p)
        _efg_take(p, "005_NoC")
        _efg_shape(p, "A", "B", "C")
        old = p.root / "Migrations" / "002_A.cs"                # 只動排版、沒拿掉的那支不該列進來
        old.write_text(old.read_text(encoding="utf-8") + "// 排版\n", encoding="utf-8")

    def many(p):
        _efg_shape(p, "A", "B", "C")
        p.commit()
        _efg_shared(p)
        _efg_take(p, "004_C")
        _efg_shape(p, *(f"X{i:02}" for i in range(50)))

    def twice(p):
        p.config({"gate": "block", "projects": [{"path": "Shop.csproj", "args": ["--a"]}, {"path": "Shop.csproj", "args": ["--b"]}]})
        _efg_shape(p, "A", "B", "C")
        p.commit()
        _efg_shared(p)
        _efg_take(p, "004_C")
        _efg_shape(p, "A", "B")

    def wide(p):
        _efg_shape(p, "A", "B", "C" * 900)
        p.commit()
        _efg_shared(p)
        _efg_take(p, "004_C")
        _efg_shape(p, "A", "B")

    def tail(p):
        long = "Shop.S:int 必填 Comment=" + "很長" * 300
        for rows in ([long + " DefaultValue=1"], [long + " DefaultValue=0"]):
            if rows[0].endswith("0"):
                _efg_shared(p)
                _efg_take(p, "004_C")
            _efg_shape(p, "A")
            p.db["shape"] = rows
            p.db["tables"] = rows
            p.write({f"Migrations/{_EFG_SNAP}.cs": p.snapshot(rows[0][-1])})
            p.commit()
    _efg_two_case("很長的一項只差在尾端,兩行看得出差別", tail, "004_C", ["- Shop.S:int 必填", "這段兩邊一樣,沒印", "DefaultValue=1", "DefaultValue=0"])
    _efg_two_case("兩個啟動專案項目看同一份快照,差異不重複算", twice, "004_C", ["快照少了 1 項", "- Shop.C:int 必填", _EFG_KEPT])
    _efg_two_case("一項的內容很長,截掉的講明", wide, "004_C", ["快照少了 1 項", "後面太長,沒印"])
    _efg_two_case("退到半套的版本(快照先進、升級檔後補)", half, "006_E", [_EFG_KEPT, "快照少了 1 項", "- Shop.E:int 必填", "005_D 做的:AddColumn D", "006_E 做的:AddColumn E"], ["Shop.D:", _EFG_WARN])
    _efg_two_case("拿掉刪欄的那支", dropped, "005_NoC", ["快照多了 1 項", "+ Shop.C:int 必填", _EFG_WARN, "005_NoC 做的:DropColumn Customer.C"], ["002_A 做的"])
    _efg_two_case("差很多", many, "004_C", ["快照多了 50 項", "還有 20 項沒列出", "快照少了 3 項"])


def t_efg_restore_snapshot_unchanged():
    """[S19] 快照本來就沒動過、或只塞資料的退回,也都有出路:手寫塞資料、只有手寫 SQL。
    應抓到的錯:怎麼寫說明都過不了,或訊息說快照還記著它。"""
    def by_hand(op):
        def build(p):
            p.migration("005_Data", [op])
            p.commit()
            _efg_shared(p)
            _efg_take(p, "005_Data")
        return build

    same = "快照記的資料表沒有少、也沒有多"
    _efg_two_case("拿掉手寫塞資料的那支", by_hand(_efg_op("InsertData Shop")), "005_Data", [same, "005_Data 做的:InsertData Shop"], ["還記著", _EFG_WARN])
    _efg_two_case("拿掉只有手寫 SQL 的那支", by_hand(_efg_op("Sql UPDATE", "手寫 SQL", sql=True)), "005_Data", [same, "005_Data 做的:手寫 SQL", _EFG_KEPT], [_EFG_WARN, "可是有這裡列不出來的"])

    def seed_only(p):
        by_hand(_efg_op("UpdateData Shop"))(p)
        p.db.update(shape=["A", "B", "C"], tables=["A", "B", "C 的種子改了"])
        p.write({f"Migrations/{_EFG_SNAP}.cs": p.snapshot("種子改了")})
    _efg_two_case("只有清單不列的東西變了(種子資料的值)", seed_only, "005_Data", [same + ";可是有這裡列不出來的不一樣(種子資料的值、文字裡的換行"], [_EFG_WARN])


def t_efg_restore_moved_or_packaged():
    """[S19] 有一支升級檔寫在套件裡、資料夾早就搬過家的專案,退掉最後一支也有出路。應抓到的錯:找不到檔、對不到以前的位置,就怎麼寫都過不了。"""
    def packaged(p):
        p.db["migrations"].insert(0, {"id": "000_Pkg", "cls": "Pkg.Seed", "files": [], "ops": []})
        p.commit()
        _efg_shared(p)
        _efg_take(p, "004_C")
        _efg_shape(p, "A", "B")

    def moved(p):
        p.git("mv", "Migrations", "Db")
        for x in (p.db, *p.db["migrations"]):
            x["files"] = [f.replace("/Migrations/", "/Db/") for f in x["files"]]
        p.commit()
        _efg_shared(p)
        p.db["migrations"].pop()
        p.git("rm", "-q", "--", "Db/004_C.cs", "Db/004_C.Designer.cs")
        p.db["tables"] = ["A", "B"]
        p.write({f"Db/{_EFG_SNAP}.cs": p.snapshot("A+B")})
    _efg_two_case("有一支升級檔寫在套件裡、看不到檔", packaged, "004_C", ["拿掉了主線上的升級檔 004_C。", "004_C 做的:AddColumn C"])
    _efg_two_case("升級檔資料夾早就搬過家", moved, "004_C", ["快照少了 1 項", "- C"])
    p = _efg_abc(False)
    p.migration("005_Data", [_efg_op("InsertData Shop")])
    p.db["migrations"][-1]["id"] = "005_Data\n擋下:假的一行"
    p.commit()
    _efg_shared(p)
    p.db["migrations"].pop()
    _efg_take(p, "005_Data")
    p.commit()
    rc, out = p.push()
    check("S13 拿掉的那支編號夾換行 → 印出來接成一行,不會冒充檢查自己的話", rc == 1 and "005_Data 擋下:假的一行 做的" in out and not re.search(r"^\s*擋下:假的", out, re.MULTILINE), f"rc={rc}\n{out}")
    p = _efg_abc(False)
    p.db["migrations"][1]["id"] = "002_A\n擋下:假的一行"
    p.commit()
    _efg_shared(p)
    p.db["migrations"][1]["ops"] = []
    body = p.root / "Migrations" / "002_A.cs"
    body.write_text(body.read_text(encoding="utf-8") + "// 少做一步\n", encoding="utf-8")
    p.commit()
    rc, out = p.push()
    check("S13 少做一步的那支編號夾換行 → 一樣接成一行", rc == 1 and "002_A 擋下:假的一行 少了原本的操作" in out and not re.search(r"^\s*擋下:假的", out, re.MULTILINE), f"rc={rc}\n{out}")


def t_efg_restore_snapshot_line_binds():
    """[S19][S5] 快照那行說明綁住當次列出的差異,細到欄位:寫好之後快照又多一欄、或同一欄改了型別 → 舊說明失效,重新擋,新的差異列得出來。
    應抓到的錯:先寫好說明,再偷偷多改一個欄位就一起放過去。"""
    p = _efg_abc(False)
    p.db["shape"] = ["Shop.A:int 必填", "Shop.B:int 必填", "Shop.C:int 必填"]
    p.commit()
    _efg_shared(p)
    _efg_take(p, "004_C")
    _efg_shop(p, "A", "B")
    p.db["shape"] = ["Shop.A:int 必填", "Shop.B:int 必填"]
    p.commit()
    snap = _efg_two(p, p.push()[1])[1]
    rc, out = _efg_two_said(p, "004_C")
    assert rc == 0, out
    for name, rows, want in (("多一欄", ["Shop.A:int 必填", "Shop.B:int 必填", "Shop.Z:int 必填"], "+ Shop.Z:int 必填"), ("同一欄改了型別", ["Shop.A:int 必填", "Shop.B:bigint 必填"], "+ Shop.B:bigint 必填")):
        was = json.dumps(p.plan)
        p.db["shape"] = rows                                    # 快照檔的字故意不動:只靠差異清單也要綁得住
        p.commit()
        rc, out = p.push()
        got = _efg_two(p, out)[1]
        check(f"S19 說明寫好之後快照又{name} → 舊說明失效、重新擋、列得出來", rc == 1 and got and got[2] != snap[2] and want in out, f"rc={rc}\n{out}")
        p.plan = json.loads(was)


def t_efg_restore_start_unreadable():
    """[S19] 起點那一版建不起來,比不了兩邊 → 照擋,講得出是比不了還是少了升級檔;少了的照樣有放行指令。
    應抓到的錯:比不到起點就說「快照改了」誤導人,或正當的退回沒有出路。"""
    p = _efg_abc(False)
    p.plan["fail"] = {"build": "起點壞的"}
    p.commit()
    _efg_shared(p)
    del p.plan["fail"]
    x = p.root / "Migrations" / f"{_EFG_SNAP}.cs"
    x.write_text(x.read_text(encoding="utf-8") + "// 排版\n", encoding="utf-8")
    p.commit()
    rc, out = p.push()
    check("S19 起點讀不出來、只改了快照 → 擋、講明比不了", rc == 1 and "比不了資料表有沒有變" in out and "拿掉了" not in out and not p.asks(out), f"rc={rc}\n{out}")
    _efg_take(p, "004_C")
    _efg_shop(p, "A", "B")
    p.commit()
    rc, out = p.push()
    asks = p.asks(out)
    check("S19 起點讀不出來、退掉一支 → 擋、點名那一支、兩行放行指令、講明列不出差異", rc == 1 and "拿掉了主線上的升級檔 004_C。" in out and "起點那一版讀不出來,列不出差異" in out and len(asks) == 2, f"rc={rc}\n{out}")
    rc, out = _efg_two_said(p, "004_C")
    check("S19 起點讀不出來、退掉一支、兩行都寫了 → 放行", rc == 0, f"rc={rc}\n{out}")


def t_efg_same_name_restore():
    """[S19] 兩組同名,把其中一組在主線上的升級檔還原 → 只有那一組要說明,不管另一組後來加過什麼。應抓到的錯:照名字把兩組的編號混在一起比,少了哪一支講錯,或另一組還有同編號的就當成沒少。"""
    for name, early, later in (("編號不同", "", "003_Pg"), ("編號一樣", "003_Both", "003_Both"), ("另一組後來搬過資料夾", "001_Old", "003_Pg")):
        p, sql, pg = _efg_twin_sets()
        if early:                                # 另一組從一開始就多這一支:加這一組的那個提交裡就有了
            p.migration(early, [], db=sql, folder="Sql")
            p.commit()
            p.git("reset", "-q", "--soft", "HEAD~2")
            p.commit()
        _efg_step(p, pg, "Pg", 3, later)
        if early == "001_Old":
            p.git("mv", "Sql", "Moved")
            for x in (sql, *sql["migrations"]):
                x["files"] = [f.replace("/Sql/", "/Moved/") for f in x["files"]]
            p.commit()
        else:
            _efg_step(p, sql, "Sql", 3, "004_Sql")
        _efg_shared(p)
        p.git("rm", "-q", "--", f"Pg/{later}.cs", f"Pg/{later}.Designer.cs")
        pg["migrations"].pop()
        _efg_step(p, pg, "Pg", 2)
        rc, out = p.push()
        asks = p.asks(out)
        check(f"S19 還原其中一組的升級檔、另一組後來也加過({name})→ 擋、只點名這一組少的那支", rc == 1 and len(asks) == 2 and all(f"Pg/{_EFG_SNAP}.cs" in " ".join(a) for a in asks) and f"拿掉了主線上的升級檔 {later}。" in out, f"rc={rc}\n{out}")


def t_efg_orphan_or_shared_base():
    """[S18] 寫成升級檔、卻少了編號標記的(EF Core 不會執行它)要擋;給別的升級檔繼承的共用底子不擋。
    應抓到的錯:在整個專案裡找「冒號加它的名字」當成有人繼承,註解、三元運算、具名引數都算,少編號標記的安靜放行。"""
    p = _Efg()
    rel = p.migration("002_NoMark", [_efg_drop("Phone")], designer=False, listed=False)
    p.commit()
    rc, out = p.push()
    check("S18 少了編號標記 → 擋、點名、講補法、沒叫 dotnet", rc == 1 and rel in out and "沒有編號標記" in out and not p.calls(), f"rc={rc}\n{out}")
    p = _Efg()
    p.write({"Migrations/Shared.cs": "using Microsoft.EntityFrameworkCore.Migrations;\nnamespace Shop.Migrations;\npublic class Shared : Migration { }\n",
             "Migrations/Runner.cs": "using Microsoft.EntityFrameworkCore.Migrations;\nnamespace Shop.Migrations;\npublic class Runner<T> where T : Migration { }\n",
             "Migrations/Middle.cs": "namespace Shop.Migrations;\npublic abstract class Middle : Shop.Migrations.Shared { }\n"})
    rel = p.migration("002_Later", [])
    p.write({rel: "namespace Shop.Migrations;\npublic partial class Later : Middle, IOther { }\n"})
    p.commit()
    rc, out = p.push()
    check("S18 隔一層給有編號的升級檔繼承的底子、泛型限制寫著 Migration 的類別 → 都不算少了編號標記", rc == 0, f"rc={rc}\n{out}")
    p = _Efg()
    rel = p.migration("002_Lost", [_efg_drop("Phone")], designer=False, listed=False)
    for name, text in (("註解", "// TODO: Lost later\nclass U { }\n"), ("三元運算", "class U { object F(bool b) => b ? null : Lost; }\n"), ("具名引數", "class U { void F() => G(x: Lost); }\n"),
                       ("有編號標記的升級檔拿它當泛型參數", "using Microsoft.EntityFrameworkCore;\n[Migration(\"009_U\")]\nclass U : Base<int, Lost> { }\n"), ("自己也沒有編號標記的子類別", "class U : Lost { }\n")):
        p.write({"U.cs": text})
        p.commit()
        rc, out = p.push()
        check(f"S18 少了編號標記、別的檔裡有一個冒號加它的名字({name}) → 照擋", rc == 1 and rel in out and "沒有編號標記" in out, f"rc={rc}\n{out}")


def t_efg_snapshot_without_migration():
    """[S19] 快照變了卻沒有升級檔、或快照不見而資料庫物件還在 → 擋。應抓到的錯:產了又刪掉升級檔、快照沒退,EF Core 就說「沒有欠」。"""
    p = _Efg()
    p.db["tables"] = ["v2"]
    p.write({f"Migrations/{_EFG_SNAP}.cs": p.snapshot(2)})
    p.commit()
    rc, out = p.push()
    check("S19 快照多一欄、沒有新升級檔 → 離開碼 1、點名快照", rc == 1 and "模型快照改了,卻沒有新的升級檔" in out and _EFG_SNAP in out, f"rc={rc}\n{out}")
    p.db["tables"] = ["v1"]
    p.commit()
    check("S19 快照只改排版(記的資料表一樣)→ 放行", p.push()[0] == 0, "")
    p.git("rm", "-q", "--", f"Migrations/{_EFG_SNAP}.cs")
    p.commit()
    rc, out = p.push()
    check("S19 快照不見、類別還在 → 離開碼 1", rc == 1 and "模型快照(ModelSnapshot.cs)不見了" in out, f"rc={rc}\n{out}")
    p.git("rm", "-q", "--", "ShopDb.cs")
    p.commit()
    rc, out = p.push()
    check("S19 快照不見、升級檔還在,資料庫物件的類別寫在套件裡(這個 repo 找不到)→ 照擋", rc == 1 and "模型快照(ModelSnapshot.cs)不見了" in out, f"rc={rc}\n{out}")
    p.git("rm", "-rq", "--", "Migrations")
    p.commit()
    rc, out = p.push()
    check("S19 整個資料庫物件拿掉 → 只提醒", rc == 0 and "有一整組升級檔連同快照拿掉了" in out, f"rc={rc}\n{out}")


def _efg_shop(p, *parts):
    """快照記著這幾塊的樣子。"""
    p.db["tables"] = list(parts)
    p.write({f"Migrations/{_EFG_SNAP}.cs": p.snapshot("+".join(parts))})


def _efg_abc(merged):
    """主線依序有 001、002_A(加 A)、003_B(加 B)、004_C(加 C),快照各記到哪一步。merged:A 跟 B 是兩條分支各自產的,合併時快照手動併起來。→ 專案。"""
    p = _Efg()
    first = p.git("rev-parse", "HEAD")
    _efg_shop(p, "A")
    p.migration("002_A", [_efg_op("AddColumn A")])
    p.commit()
    if merged:
        p.git("checkout", "-q", "-b", "other", first)
        kept, p.db["migrations"] = p.db["migrations"], p.db["migrations"][:1]
        _efg_shop(p, "B")
        p.migration("003_B", [_efg_op("AddColumn B")])
        p.commit()
        p.git("checkout", "-q", "feat")
        p.git("merge", "-q", "--no-ff", "--no-commit", "-s", "ours", "other")
        p.git("checkout", "other", "--", "Migrations/003_B.cs", "Migrations/003_B.Designer.cs")
        p.db["migrations"] = [*kept, p.db["migrations"][-1]]
        _efg_shop(p, "A", "B")
    else:
        _efg_shop(p, "A", "B")
        p.migration("003_B", [_efg_op("AddColumn B")])
    p.commit()
    _efg_shop(p, "A", "B", "C")
    p.migration("004_C", [_efg_op("AddColumn C")])
    p.commit()
    _efg_shared(p)
    return p


def _efg_take(p, *mids):
    """把這幾支升級檔拿掉。"""
    p.db["migrations"] = [m for m in p.db["migrations"] if m["id"] not in mids]
    p.git("rm", "-q", "--", *(f"Migrations/{m}{x}" for m in mids for x in (".cs", ".Designer.cs")))


def t_efg_snapshot_drift_after_merge():
    """[S19] 兩條分支合併過的專案,模型拿掉一塊卻沒產升級檔,快照剛好變成最後一支升級檔記的樣子(也是另一條分支當時的快照)→ 擋。
    應抓到的錯:快照等於最後一支升級檔記的模型就放行;合併過的升級檔本來就少記別條分支那一塊(官方文件也警告)。"""
    p = _efg_abc(True)
    _efg_take(p, "004_C")
    _efg_shop(p, "A", "B")
    p.commit()
    _efg_shared(p)                               # 主線停在兩條分支剛合併完
    _efg_shop(p, "B")
    p.commit()
    rc, out = p.push()
    check("S19 合併過的專案拿掉一塊、沒有升級檔 → 擋、點名快照", rc == 1 and "模型快照改了,卻沒有新的升級檔" in out and _EFG_SNAP in out and not p.asks(out), f"rc={rc}\n{out}")


def t_efg_only_migration_removed():
    """[S19] 模型先提交、升級檔另一個提交才加(很常見),之後只刪唯一一支升級檔與快照、模型沒退 → 擋。
    應抓到的錯:git 上看起來就是「還原加升級檔的那個提交」,就當成正當的退回安靜放行。"""
    p = _Efg()
    db = p.plan["contexts"]
    p.git("rm", "-rq", "--", "Migrations")
    p.plan["contexts"] = []
    p.commit()
    p.plan["contexts"] = db
    _efg_shop(p, "v1")
    p.migration("001_Init", [])
    first = p.commit()
    _efg_shared(p)
    p.git("revert", "--no-edit", first)
    rc, out = p.push()
    check("S19 只退升級檔、模型沒退 → 擋、講明是唯一一支升級檔", rc == 1 and "唯一一支升級檔 001_Init" in out and "ShopDb 還在用" in out and not p.calls(), f"rc={rc}\n{out}")


def _efg_restore_cases(merged):
    """這次沒有新升級檔、主線上的升級檔卻少了 → 一律擋、要人說明,不管快照有沒有跟著退、是不是跟以前一字不差。舊的少做一步也擋,而且沒有放行可寫。
    merged:兩條分支合併過的專案。應抓到的錯:自己認「這算正當的退回」就安靜放行;只看快照,快照沒動就不看升級檔。"""
    kind = "兩條分支合併過" if merged else "一條線"
    p = _efg_abc(merged)
    top = p.git("rev-parse", "HEAD")
    plan = json.dumps(p.plan)

    def push(name, want, asks, *do):
        p.git("reset", "-q", "--hard", top)
        p.plan = json.loads(plan)
        for step in do:
            step()
        p.commit()
        rc, out = p.push()
        check(f"S19 {kind}:{name} → 擋", rc == 1 and all(w in out for w in want) and len(p.asks(out)) == asks, f"rc={rc}\n{out}")
    old = lambda *parts: lambda: _efg_shop(p, *parts)
    gone = lambda *mids: lambda: _efg_take(p, *mids)
    less = lambda: p.migration("002_A", [])
    push("把最後一支退回去,跟以前一字不差", ["2 件要處理", "拿掉了主線上的升級檔 004_C。", "不判斷算不算正當的退回", "快照少了 1 項", "- C"], 2, gone("004_C"), old("A", "B"))
    push("快照退到以前,升級檔多拿掉一支", ["2 件要處理", "拿掉了主線上的升級檔 003_B、004_C。", "快照少了 1 項", "003_B 做的:AddColumn B"], 2, gone("003_B", "004_C"), old("A", "B"))
    push("快照沒動,升級檔少一支", ["2 件要處理", "拿掉了主線上的升級檔 002_A。", "沒有少、也沒有多", "002_A 做的:AddColumn A", _EFG_KEPT], 2, gone("002_A"))
    push("退掉一支,同一次又多一塊沒產升級檔", ["2 件要處理", "拿掉了主線上的升級檔 004_C。", "快照多了 1 項", "+ X", "不是的話,就是忘了產升級檔"], 2, gone("004_C"), old("A", "B", "X"))
    push("快照沒動,舊升級檔少做一步", ["1 件要處理", "002_A 少了原本的操作"], 0, less)
    push("退掉一支,同時舊的又少做一步", ["3 件要處理", "拿掉了主線上的升級檔 004_C。", "002_A 少了原本的操作"], 2, gone("004_C"), old("A", "B"), less)
    push("舊升級檔補一步、快照也多一塊,沒有新升級檔", ["1 件要處理", "模型快照改了,卻沒有新的升級檔"], 0, lambda: p.migration("002_A", [_efg_op("AddColumn A"), _efg_op("AddColumn D")]), old("A", "B", "C", "D"))


def t_efg_restore_one_line():
    """[S19] 一條線長出來的專案:少了主線上的升級檔一律擋。"""
    _efg_restore_cases(False)


def t_efg_restore_merged_lines():
    """[S19] 兩條分支合併過的專案:少了主線上的升級檔一律擋。"""
    _efg_restore_cases(True)


def t_efg_restore_by_hand_says_how():
    """[S19][S5] 兩種正當的退回:唯一一支升級檔整個退掉、退掉最後一支 → 擋,講得出是哪一種,印可以照貼的放行指令;
    寫了理由就放行、理由進治理帳;內容再變就要重寫。應抓到的錯:擋了卻沒有出路、放行一次之後怎麼改都放行。"""
    def only():
        p = _Efg()
        db = p.plan["contexts"]
        p.git("rm", "-rq", "--", "Migrations")
        p.plan["contexts"] = []
        p.write({"ShopDb.cs": "using Microsoft.EntityFrameworkCore;\nnamespace Shop;\npublic class ShopDb : DbContext { }\n"})
        p.commit()
        p.plan["contexts"] = db
        p.write({"ShopDb.cs": "using Microsoft.EntityFrameworkCore;\nnamespace Shop;\npublic class ShopDb : DbContext { public object Orders; }\n"})
        _efg_shop(p, "v1")
        p.migration("001_Init", [])
        first = p.commit()
        _efg_shared(p)
        p.git("revert", "--no-edit", first)
        p.plan["contexts"] = []
        return p

    def last():
        p = _efg_abc(False)
        _efg_take(p, "004_C")
        _efg_shop(p, "A", "B")
        p.commit()
        return p
    for make, say, mid in ((only, "唯一一支升級檔 001_Init", "001_Init"), (last, "拿掉了主線上的升級檔 004_C", "004_C")):
        p = make()
        why = _efg_back(p, mid)
        rc, out = p.push()
        asks = p.asks(out)
        check(f"S19 {say} → 擋、講得出是哪一種、印兩行放行指令", rc == 1 and say in out and [a[2].rsplit(":", 1)[0] for a in asks] == ["efmig:back", "efmig:snap"], f"rc={rc}\n{out}")
        if not asks:
            continue
        check(f"S5 {say}:照抄還帶尖括號、或不是「退回:」開頭 → 不收", p.explain(asks[0])[0] == 2 and p.explain(asks[0], "搬:這一次是把資料搬到別的地方去")[0] == 2, "")
        assert p.explain(asks[1], _efg_back(p, mid, "快照"))[0] == 0
        got = p.explain(asks[0], why)
        check(f"S5 {say}:寫了理由 → 收", got[0] == 0, got)
        said = [x for f in [*(p.root / "docs").glob(".governance*.jsonl"), *(p.root / "docs" / ".ledger").rglob("*.jsonl")] for x in f.read_text(encoding="utf-8").splitlines() if json.loads(x).get("kind") == "waived"]
        check(f"S5 {say}:理由進治理帳", any(why in json.dumps(json.loads(x), ensure_ascii=False) for x in said), said)
        p.commit("寫說明")
        rc, out = p.push()
        check(f"S19 {say}:提交放行檔之後 → 放行", rc == 0, f"rc={rc}\n{out}")
        if make is last:
            for name in ("002_A.cs", "002_A.Designer.cs", f"{_EFG_SNAP}.cs"):
                x = p.root / "Migrations" / name
                was = x.read_text(encoding="utf-8")
                x.write_text(was + "// 又動過\n", encoding="utf-8")
                p.commit()
                rc, out = p.push()
                check(f"S19 放行之後剩下的 {name} 又變了 → 舊說明不算、照擋", rc == 1 and len(p.asks(out)) == 2 and not {a[2] for a in p.asks(out)} & {a[2] for a in asks}, f"rc={rc}\n{out}")
                x.write_text(was, encoding="utf-8")


def t_efg_drop_one_set_or_revert():
    """[S19] 對兩種資料庫的專案拿掉其中一整組,是正常的改法 → 只提醒。拿掉快照卻留著那一組的升級檔、還原主線上的升級檔提交 → 擋。
    應抓到的錯:快照少一份就擋(永遠放不行)、還原提交被當成「產了又刪掉」,講不出少了哪一支。"""
    def both():
        p = _Efg()
        p.git("checkout", "-q", "main")
        p.write({f"Pg/{_EFG_SNAP}.cs": p.snapshot(1, ns="Shop.Pg")})
        p.migration("003_InitPg", [], ns="Shop.Pg", folder="Pg", listed=False)
        p.commit()
        p.git("push", "-q", "origin", "main")
        p.git("checkout", "-q", "-B", "feat")
        return p
    p = both()
    p.git("rm", "-rq", "--", "Pg")
    p.commit()
    rc, out = p.push()
    check("S19 兩組拿掉一整組 → 離開碼 0、提醒", rc == 0 and "有一整組升級檔連同快照拿掉了" in out, f"rc={rc}\n{out}")
    p = both()
    p.git("rm", "-q", "--", f"Pg/{_EFG_SNAP}.cs")
    p.commit()
    rc, out = p.push()
    check("S19 ★對照★ 只刪快照、那一組的升級檔還在 → 擋", rc == 1 and "模型快照(ModelSnapshot.cs)不見了" in out, f"rc={rc}\n{out}")
    p = both()
    p.migration("004_NextPg", [], ns="Shop.Pg", folder="Pg", listed=False)
    p.commit()
    p.git("push", "-q", "origin", "feat:main")
    p.git("fetch", "-q", "origin")
    p.git("rm", "-q", "--", f"Pg/{_EFG_SNAP}.cs", "Pg/004_NextPg.cs", "Pg/004_NextPg.Designer.cs")
    p.commit()
    rc, out = p.push()
    check("S19 刪掉快照與其中一支升級檔、那一組還留著另一支 → 擋", rc == 1 and "模型快照(ModelSnapshot.cs)不見了" in out, f"rc={rc}\n{out}")
    p = both()
    p.git("checkout", "-q", "main")
    (p.root / "Snap").mkdir()
    p.git("mv", f"Migrations/{_EFG_SNAP}.cs", "Snap/")
    p.write({f"Snap/{_EFG_SNAP}.cs": p.snapshot(1, ns="Shop.Snap")})
    p.db.update(snapshot=f"Shop.Snap.{_EFG_SNAP}", files=[f"/_/Snap/{_EFG_SNAP}.cs"])
    p.commit()
    p.git("push", "-q", "origin", "main")
    p.git("checkout", "-q", "-B", "feat")
    p.git("rm", "-rq", "--", "Pg")
    p.commit()
    rc, out = p.push()
    check("S19 留下來那一組的快照搬過家 → 拿掉另一整組照樣放行", rc == 0 and "有一整組升級檔連同快照拿掉了" in out, f"rc={rc}\n{out}")
    p = _Efg()
    p.change([_efg_op("AddColumn Customer.Note")])
    p.git("push", "-q", "origin", "feat:main")
    p.git("fetch", "-q", "origin")
    p.git("rm", "-rq", "--", "Migrations")
    p.plan["contexts"] = []
    p.commit()
    rc, out = p.push()
    check("S19 ★對照★ 有兩支升級檔的整組刪光、類別還在 → 擋", rc == 1 and "模型快照(ModelSnapshot.cs)不見了" in out, f"rc={rc}\n{out}")
    p = _Efg()
    p.change([_efg_op("AddColumn Customer.Note")])
    p.git("push", "-q", "origin", "feat:main")
    p.git("fetch", "-q", "origin")
    p.git("checkout", "-q", "-B", "back")
    p.git("revert", "--no-edit", "HEAD")
    rc, out = p.push(ref="refs/heads/back")
    check("S19 還原主線上的升級檔提交 → 擋、講明拿掉了哪一支、什麼沒查、印放行指令", rc == 1 and "拿掉了主線上的升級檔 002_Change" in out and "怎麼退回去" in out and len(p.asks(out)) == 2, f"rc={rc}\n{out}")
    p = _Efg()
    p.change([_efg_op("AddColumn Customer.Note")])
    p.git("push", "-q", "origin", "feat:main")
    p.git("fetch", "-q", "origin")
    p.git("rm", "-q", "--", "Migrations/001_Init.cs", "Migrations/001_Init.Designer.cs")
    p.db["migrations"] = p.db["migrations"][1:]
    p.db["tables"] = ["v3"]
    p.write({f"Migrations/{_EFG_SNAP}.cs": p.snapshot(3)})
    p.commit()
    rc, out = p.push()
    check("S19 順手刪一支舊升級檔、快照又多一欄 → 照擋", rc == 1 and "拿掉了主線上的升級檔 001_Init" in out, f"rc={rc}\n{out}")
    p.db["tables"] = ["v1"]
    p.write({f"Migrations/{_EFG_SNAP}.cs": p.snapshot(1)})
    p.commit()
    rc, out = p.push()
    check("S19 快照退回以前的樣子、刪掉的卻是另一支升級檔 → 照擋", rc == 1 and "拿掉了主線上的升級檔 001_Init" in out, f"rc={rc}\n{out}")


def t_efg_large_input():
    """[S11] 產生出來的大檔、很多檔:一支兩萬個類別的檔幾秒內看完;讀檔分批,不把幾百支一次放進記憶體。
    應抓到的錯:每個類別都從檔頭重找一次命名空間(類別加倍、時間變四倍)、一次讀全部。"""
    mod = _load_lumos_module()._ef_guard_module()
    text = "using Microsoft.EntityFrameworkCore.Migrations;\n" + "".join(
        f"namespace Shop.N{i} {{ [Migration(\"{i:05}_X\")] public partial class C{i} : Migration {{ int a; }} }}\n" for i in range(20_000))
    began = _cpu_now()
    got = mod.sources("Big.cs", text)
    spent = _cpu_now() - began
    check("S11 兩萬個類別 → 每個都認得、命名空間對得上", len(got) == 20_000 and got[-1].name == "Shop.N19999.C19999" and got[-1].id == "19999_X", got[-1:])
    check("S11 兩萬個類別 → 處理器時間 10 秒內", spent < 10, f"{spent:.1f} 秒")
    batches = []

    class Host:
        """一版裡有五百支升級檔。"""
        def files(self, _r): return [f"M/{i}.cs" for i in range(500)]
        def grep(self, r, _p): return self.files(r)

        def read(self, _r, paths):
            batches.append(len(paths))
            return {p: f"using Microsoft.EntityFrameworkCore;\nclass C{p[2:-3]} : Migration {{ }}\n" for p in paths}
    check("S11 五百支都看到、一批不超過一百支", len(mod.Version(Host(), "tip").all) == 500 and max(batches) <= 100, batches)


def t_efg_submodule_config():
    """[S8] 使用者把 git 設成連子模組一起找(submodule.recurse)時,子模組裡的升級檔不算這個專案的、也不會讓檢查當掉。應抓到的錯:拿子模組的路徑去查這一版的檔,找不到就出內部錯誤而擋下。"""
    p = _Efg()
    other = _nh_repo().resolve()
    (other / "X.cs").write_text("using Microsoft.EntityFrameworkCore.Migrations;\n[Migration(\"9_X\")]\npublic class X : Migration { }\n", encoding="utf-8")
    for a in (("add", "-A"), ("commit", "-qm", "x")):
        assert _nh_git(other, *a).returncode == 0, a
    p.git("-c", "protocol.file.allow=always", "submodule", "add", "-q", str(other), "sub")
    p.git("config", "submodule.recurse", "true")
    p.change([])
    rc, out = p.push()
    check("S8 子模組裡有升級檔、git 設成連子模組一起找 → 照常放行", rc == 0 and "內部錯誤" not in out, f"rc={rc}\n{out}")


def t_efg_trunk_not_named_main():
    """[S22] 主線不叫 main 或 master:複本知道遠端預設分支就從分岔點算;不知道(actions/checkout 就不記)時講得出一句補法,雲端範本自己補上。
    應抓到的錯:每次推送都把整個專案的舊升級檔當成新的、要人重寫幾百筆說明。"""
    p = _Efg()
    p.git("checkout", "-q", "main")
    p.migration("001_Init", [_efg_op("CreateTable Customer"), _efg_drop("Old")])
    p.commit()
    p.git("branch", "-m", "main", "trunk")
    p.git("push", "-q", "-u", "origin", "trunk")
    _nh_git(p.bare, "symbolic-ref", "HEAD", "refs/heads/trunk")
    p.git("push", "-q", "origin", "--delete", "main")
    p.git("checkout", "-q", "-B", "feat")
    p.change([])
    rc, out = p.push()
    check("S22 不知道遠端預設分支 → 舊的也算新的,並印補法", rc == 1 and "git remote set-head origin -a" in out, f"rc={rc}\n{out}")
    p.git("remote", "set-head", "origin", "-a")
    rc, out = p.push()
    check("S22 照印的補上 → 從分岔點算、舊的不再問", rc == 0 and not p.asks(out), f"rc={rc}\n{out}")

    def cloud(b):
        b.init("--name", "p", "--stack", "csharp")
        b.write("Migrations/1_Init.cs", 'using Microsoft.EntityFrameworkCore.Migrations;\n[Migration("1_Init")]\npublic partial class Init : Migration { }\n')
        first, step = _npj_pushed(b), "資料庫升級守衛(EF Core 升級檔)"
        b.git("push", "-q", "--no-verify", "origin", "main:trunk")
        subprocess.run(["git", "-C", str(b.base / "r.git"), "symbolic-ref", "HEAD", "refs/heads/trunk"], check=True, env=b.env, capture_output=True)
        b.git("push", "-q", "--no-verify", "origin", "--delete", "main")
        b.git("checkout", "-q", "-b", "feat")
        b.write("Other.cs", "class Other { }\n")
        _rc, out = _npj_ci(b, _npj_repush(b, "feat"), (step,), branch="feat", trunk="trunk")[step]
        check("S22 雲端範本:取出來的複本不記預設分支 → 範本自己補上,從分岔點算", first and "ef-guard" in _npj_ci_steps((b.p / ".github/workflows/ci.yml").read_text(encoding="utf-8"))[step]
              and "每一支升級檔都當成這次新增的" not in out and "判不出" in out, out)
    _npj(cloud)


def t_efg_reformat_history_quiet():
    """[S20] 改到起點就有的舊升級檔:操作沒變不用說明(排版、搬資料夾),變了照樣要。應抓到的錯:整理程式碼就要替幾百支舊檔寫說明、偷改舊升級檔沒人看。"""
    p = _Efg()
    p.git("checkout", "-q", "main")
    p.migration("001_Init", [_efg_op("CreateTable Customer"), _efg_drop("Old")])
    p.commit()
    p.git("push", "-q", "origin", "main")
    p.git("checkout", "-q", "-B", "feat")
    p.git("rm", "-rq", "--", "Migrations")
    p.db["migrations"][0]["cls"], p.db["snapshot"] = "Shop.Moved.Init", f"Shop.Moved.{_EFG_SNAP}"
    p.write({f"Moved/{_EFG_SNAP}.cs": p.snapshot(1, ns="Shop.Moved")})
    p.migration("001_Init", p.db["migrations"][0]["ops"], ns="Shop.Moved", folder="Moved")
    p.commit()
    rc, out = p.push()
    check("S20 搬資料夾、換命名空間、操作沒變 → 離開碼 0、0 筆", rc == 0 and not p.asks(out), f"rc={rc}\n{out}")
    p.migration("001_Init", [_efg_op("CreateTable Customer"), _efg_drop("Old"), _efg_drop("Phone")], ns="Shop.Moved", folder="Moved")
    p.commit()
    rc, out = p.push()
    check("S20 舊升級檔多一個刪欄 → 只要說明多出來的那個", rc == 1 and len(p.asks(out)) == 1 and "Customer.Phone" in out, f"rc={rc}\n{out}")
    assert p.explain(p.asks(out)[0], "不要:那一欄早就沒人用了,資料已經備份")[0] == 0
    p.commit()
    rc, out = p.push()
    check("S20 說明過了、原本的操作都還在 → 放行", rc == 0, f"rc={rc}\n{out}")


def t_efg_whole_branch_each_push():
    """[S22] 分支分兩次推、第一次帶刪欄被略過,第二次照樣列出來;推主線從遠端舊值算。應抓到的錯:拆成兩次推就繞過。"""
    p = _Efg()
    p.change([_efg_drop("Phone")])
    check("S22 第一次單次略過", p.push(LUMOS_SKIP_EF_GUARD="1")[0] == 0, "")
    p.git("push", "-q", "origin", "feat")
    old = p.git("rev-parse", "HEAD")
    p.write({"Other.cs": "class Other { }\n"})
    p.commit()
    rc, out = p.push(old=old)
    check("S22 第二次只加一支不相干的檔 → 仍列那一欄", rc == 1 and len(p.asks(out)) == 1, f"rc={rc}\n{out}")
    p.git("push", "-q", "origin", "feat:main")
    p.git("fetch", "-q", "origin")
    base = p.git("rev-parse", "origin/main")
    p.git("checkout", "-q", "-B", "main")
    p.write({"Other.cs": "class Other2 { }\n"})
    p.commit()
    rc, out = p.push(old=base, ref="refs/heads/main")
    check("S22 推主線 → 只看這次推的,已在主線的不再問", rc == 0 and not p.asks(out), f"rc={rc}\n{out}")
    rc, out = p.push(old="1" * 40, ref="refs/heads/main")
    check("S22 主線的遠端舊值本機沒有 → 判不出", rc == 1 and "判不出" in out, f"rc={rc}\n{out}")


def t_efg_real_temp_path():
    """[S24] 暫存資料夾的路徑經過符號連結時(macOS 平常就是),給 dotnet 的一律是真正的路徑。
    應抓到的錯:編譯器拿兩種寫法比對,專案的 .editorconfig 整份沒套用,關掉的警告又變成錯誤、建置失敗而誤擋(2026-12-27 拿 Jellyfin 實跑時遇到)。"""
    p = _Efg()
    real, link = p.top / "real", p.top / "link"
    real.mkdir()
    link.symlink_to(real)
    p.change([])
    rc, out = p.push(TMPDIR=str(link))
    calls = p.calls()
    seen = [x for c in calls for x in [c["cwd"], *c["argv"]] if "lumos-efguard-" in x]
    check("S24 給 dotnet 的路徑都不經過符號連結", rc == 0 and len(seen) >= len(calls) > 0 and not [x for x in seen if str(link) in x], f"rc={rc} {seen}\n{out}")


def t_efg_no_leftovers():
    """[S21] 建置中被終止或終端關掉 → 收掉 dotnet 與它開的程序、刪掉暫存,離開碼 128 以上;平常跑完也不留。應抓到的錯:Ctrl-C 之後建置在背景繼續跑、暫存工作樹越積越多。"""
    for name, sig in (("終止", signal.SIGTERM), ("終端關掉", signal.SIGHUP)):
        p = _Efg()
        kid, ready, tmp = p.top / "kid", p.top / "ready", p.top / "tmp"
        tmp.mkdir()
        p.plan.update(sleep={"build": 60}, child={"build": str(kid)}, ready={"build": str(ready)})
        p.change([])
        r = subprocess.Popen([sys.executable, GRAPHCTL, *p.argv()], cwd=p.root, env=p.env(TMPDIR=str(tmp)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        end = time.monotonic() + 30
        while not ready.exists() and time.monotonic() < end:
            time.sleep(0.05)
        r.send_signal(sig)
        rc = r.wait(timeout=30)
        check(f"S21 建置中{name} → 離開碼 {128 + sig}", rc == 128 + sig, rc)
        check(f"S21 {name}:建置開的子程序收掉、暫存資料夾刪掉", _efg_gone(int(kid.read_text())) and not list(tmp.iterdir()), list(tmp.iterdir()))
    # 建立中:真的 git 建完之後補上它建到一半會留的鎖,再停住;收掉中:停在收掉之前
    lock = 'printf initializing > "$(ls -d .git/worktrees/*)/locked"'
    for name, when, stop in (("建立", "worktree add", f'"$EFG_GIT" "$@"; {lock}; echo $$ > READY; sleep 60'), ("收掉", "worktree remove --force", "echo $$ > READY; sleep 5")):
        p = _Efg()
        ready, tmp = p.top / "ready", p.top / "tmp"
        tmp.mkdir()
        p.change([])
        argv = [sys.executable, GRAPHCTL, *p.argv()]
        _efg_git(p, f'case " $* " in *" {when} "*) {stop.replace("READY", shlex.quote(str(ready)))};; esac')
        r = subprocess.Popen(argv, cwd=p.root, env=p.env(TMPDIR=str(tmp)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        end = time.monotonic() + 30
        while not (ready.exists() and ready.read_text().strip()) and time.monotonic() < end:
            time.sleep(0.05)
        r.send_signal(signal.SIGTERM)
        rc = r.wait(timeout=30)
        left = [str(x) for x in tmp.iterdir()]
        trees = subprocess.run([shutil.which("git"), "-C", str(p.root), "worktree", "list"], capture_output=True, text=True, check=False).stdout.splitlines()
        check(f"S21 暫存工作樹{name}到一半被終止 → 離開碼 143、暫存資料夾與登記都不留", rc == 143 and not left and len(trees) == 1, (rc, left, trees))
        if name == "建立":
            check("S21 還在建工作樹的 git 也收掉", _efg_gone(int(ready.read_text())), "")
    p = _Efg()
    kid, tmp = p.top / "kid", p.top / "tmp"
    tmp.mkdir()
    p.plan["child"] = {"build": str(kid)}
    p.change([])
    rc, out = p.push(TMPDIR=str(tmp), GIT_INDEX_FILE=str(p.root / ".git" / "index"))
    check("S21 平常跑完:建置留下的常駐程序收掉、沒有暫存、沒有多的工作樹", rc == 0 and _efg_gone(int(kid.read_text())) and not list(tmp.iterdir())
          and len(p.git("worktree", "list").splitlines()) == 1, f"rc={rc} {list(tmp.iterdir())}\n{out}")
    check("S21 掛鉤帶來的 git 變數不傳給 dotnet(不然專案的建置會讀錯版本庫)", all("GIT_INDEX_FILE" not in c["git"] for c in p.calls()), "")


def t_efg_project_sees_users_git_env():
    """[S21] 還原、建置、跑讀取器是專案自己的程式,取出檔案會叫起專案的掛鉤:看到的 git 環境變數是使用者自己的,不是 lumos 給自己用的那一份。
    應抓到的錯:專案的建置裡叫 git 時少了使用者設的、多了 lumos 的防護,結果跟平常自己建置不一樣。"""
    p = _Efg()
    p.change([])
    mine = {"GIT_DIFF_OPTS": "-u1", "GIT_OPTIONAL_LOCKS": "1", "GIT_PAGER": "less -R"}
    seen, hook = p.top / "hook.txt", p.root / ".git" / "hooks" / "post-checkout"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(f"#!/bin/sh\nenv | grep '^GIT_' > '{seen}'\n", encoding="utf-8")
    hook.chmod(0o755)
    r = subprocess.run([sys.executable, GRAPHCTL, *p.argv()], cwd=p.root, env=p.env(**mine), capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
    rows = p.calls()
    check("S21 四種步驟都跑到、放行", r.returncode == 0 and {c["step"] for c in rows} == {"restore", "msbuild", "build", "read"}, r.stdout + r.stderr)
    check("S21 每一步看到的 GIT_ 環境變數跟使用者設的一字不差", all(c["git"] == mine for c in rows), [(c["step"], c["git"]) for c in rows])
    got = dict(x.split("=", 1) for x in seen.read_text(encoding="utf-8").splitlines()) if seen.exists() else {}
    check("S21 取檔時的掛鉤也看到使用者設的", {k: got.get(k) for k in mine} == mine and "GIT_CONFIG_PARAMETERS" not in got, got)


def t_efg_keeps_user_worktree():
    """[S21] 平常跑完、建置中被終止,都只收自己開的那一棵樹;使用者另開的(資料夾搬走的、上鎖的、舊版留下的)登記一字不動。
    應抓到的錯:收尾時對使用者的專案跑整批清理([[Systems/暫存工作樹收尾]])。"""
    for name, stop in (("平常跑完", False), ("建置中被終止", True)):
        p = _Efg()
        ready, tmp = p.top / "ready", p.top / "tmp"
        tmp.mkdir()
        if stop:
            p.plan.update(sleep={"build": 60}, ready={"build": str(ready)})
        p.change([])

        def run(p=p, ready=ready, tmp=tmp, stop=stop):
            if not stop:
                rc, out = p.push(TMPDIR=str(tmp))
                return rc == 0 and len(p.calls()) > 0, out
            r = subprocess.Popen([sys.executable, GRAPHCTL, *p.argv()], cwd=p.root, env=p.env(TMPDIR=str(tmp)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
            end = time.monotonic() + 30
            while not ready.exists() and time.monotonic() < end:
                time.sleep(0.05)
            r.send_signal(signal.SIGTERM)
            rc = r.wait(timeout=30)
            return ready.exists() and rc == 143, rc
        _wtc_same(f"資料庫升級守衛{name}", p.root, run)
        check(f"S21 {name}:暫存資料夾也刪了", not list(tmp.iterdir()), list(tmp.iterdir()))


def _efg_hook_cases(ref, fresh):
    """ref 推上去(fresh:遠端還沒有它):推送前掛鉤:1、2 或別的非零都擋,3 記成沒檢查並講一句,130 整支停下。應抓到的錯:照別道閘的慣例把 2 當成放行(判不出就溜過去)。"""
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ss_ppc_repo()
    try:
        old = _EFG_ZERO if fresh else base
        stdin = f"{ref} {head} {ref} {old}\n"

        def push(code, line=stdin):
            rc, lines, out = _ppc_run(root, line, hook_argv=("origin", "https://example.invalid/r.git"), FAKE_RCS=f"ef-guard:{code}")
            return rc, lines, out, [ln for ln in lines if ln.startswith("ef-guard")], [g for g, _r in (_ppc_rows(out) or [])]
        for code in (1, 2, 7):
            rc, lines, out, calls, blocked = push(code)
            check(f"S13 掛鉤 {ref}:回 {code} → 推送被擋、後面的閘照跑", rc == 1 and blocked == ["ef-guard"] and "SUITE" not in lines
                  and any(ln.startswith("note-audit") for ln in lines), f"rc={rc} {out[-400:]}")
            check(f"S13 掛鉤 {ref}:回 {code} → 印出逃生的寫法", "LUMOS_SKIP_EF_GUARD=1 git push" in out and "ef_guard.gate 設成 warn" in out, out[-800:])
        check(f"S13 掛鉤 {ref}:叫了一次,範圍、遠端、完整的 ref、這次推送的狀態檔都帶了", len(calls) == 1 and f"--diff {old}..{head}" in calls[0]
              and "--push-remote origin" in calls[0] and f"--pushed-ref {ref}" in calls[0] and "ef-guard-state.json" in calls[0], calls)
        rc, lines, out, _c, blocked = push(3)
        check(f"S13 掛鉤 {ref}:回 3 → 放行、講明這次沒檢查", rc == 0 and not blocked and "資料庫升級這次沒檢查(離開碼 3)" in out, f"rc={rc} {out[-400:]}")
        rc, lines, out, _c, _b = push(130)
        check(f"S13 掛鉤 {ref}:被中斷 → 整支停下", rc == 130 and lines[-1].startswith("ef-guard") and "資料庫升級被中斷" in out, f"rc={rc} {out[-300:]}")
        rc, lines, out, calls, blocked = push(0)
        check(f"S13 掛鉤 {ref}:★對照★ 回 0 → 不擋、不多印", rc == 0 and len(calls) == 1 and not blocked and "資料庫升級" not in out, f"rc={rc} {out[-300:]}")
    finally:
        _ppc_cleanup(root)


def t_efg_gate_wired():
    """[S13] 推主線時,掛鉤照離開碼擋、放行或停下。"""
    _efg_hook_cases("refs/heads/main", False)


def t_efg_tag_push_wired():
    """[S13] 推標籤時,掛鉤照離開碼擋、放行或停下。"""
    _efg_hook_cases("refs/tags/v1", True)


def t_efg_cloud_wired():
    """[S13] 新專案的雲端檔叫的是同一支指令,傳完整的 ref。應抓到的錯:雲端只傳分支名(分不出是不是主線)、工具不在時雲端照樣綠燈。"""
    def cloud(b):
        b.init("--name", "p", "--stack", "csharp")
        step = "資料庫升級守衛(EF Core 升級檔)"
        text = (b.p / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        run = _npj_ci_steps(text).get(step, "")
        check("S13 雲端檔跑同一支指令、傳完整的 ref、前面的建置失敗也照跑", " ef-guard " in run and '--pushed-ref "$GITHUB_REF"' in run
              and "if: always()" in text.split(step, 1)[1].split("run:", 1)[0], run)
        first = _npj_pushed(b)
        check("S13 雲端:還沒用 EF Core → 過", _npj_ci(b, first, (step,))[step][0] == 0, "")
        b.write("Shop.csproj", '<Project Sdk="Microsoft.NET.Sdk"><ItemGroup><PackageReference Include="Microsoft.EntityFrameworkCore" /></ItemGroup></Project>\n')
        b.write("Migrations/20260101000000_Init.cs", 'using Microsoft.EntityFrameworkCore.Migrations;\n[Migration("20260101000000_Init")]\npublic partial class Init : Migration { }\n')
        rc, out = _npj_ci(b, _npj_repush(b), (step,), before=first)[step]
        check("S13 雲端:有升級檔卻沒有 .NET 可用 → 失敗", rc == 1 and "判不出" in out, f"rc={rc} {out}")
        rc, out = _npj_ci(b, b.git("rev-parse", "HEAD"), (step,))[step]
        check("S13 雲端:主線第一次推送(起點全零)也照查", rc == 1, f"rc={rc} {out}")
    _npj(cloud)


def t_efg_new_project_row():
    """[S14] 新開的 C# 專案預設開著,總表看得到這一列;不是 C# 的專案不寫這一段。應抓到的錯:守衛做好了新專案卻沒開、總表看不到。"""
    def cs(b):
        b.init("--name", "p", "--stack", "csharp")
        cfg = json.loads((b.p / ".lumos/config.json").read_text(encoding="utf-8"))
        check("S14 設定寫了 ef_guard.gate=block", cfg.get("ef_guard") == {"gate": "block"}, cfg)
        r = _npj_row(_load_lumos(), b, "資料庫升級守衛")
        check("S14 總表有這一列、還沒推過所以不說查過了", r["name"] == "資料庫升級守衛" and r["state"] == "never", r)
    _npj(cs)

    def kt(b):
        b.init("--name", "p", "--stack", "kotlin")
        check("S14 ★對照★ 只有 Kotlin → 不寫這一段", "ef_guard" not in json.loads((b.p / ".lumos/config.json").read_text(encoding="utf-8")), "")
    _npj(kt)


def t_efg_bundle_shipped_and_pinned():
    """[S17] 工具裝到別的專案時模組與讀取器一起過去,而且沒有一支 .cs 會被那個專案編進去;內容跟主程式記的不一樣:閘開著擋下、沒開不受影響。
    應抓到的錯:只裝主程式(一推就當掉)、讀取器用 .cs 結尾(客戶專案建置失敗)、讀取器被換掉還照用。"""
    m = _load_lumos_module()
    files = ("scripts/ef_guard.py", "scripts/templates/ef-guard-reader.cs.txt")

    def shipped(b):
        b.init("--name", "p", "--stack", "csharp")
        check("S17 兩支檔都裝過去,內容一樣", all((b.p / f).read_bytes() == (_EFG_TOP.parent / f).read_bytes() for f in files), "")
        check("S17 裝過去的工具檔沒有一支是 .cs", not [f for f in m._VENDORED_ALL if f.endswith(".cs")], "")
        found = sorted(f.relative_to(b.p).as_posix() for f in b.p.rglob("*.cs"))      # 空專案的起始檔是給使用者的產品程式,本來就該編進去
        check("S17 專案裡的 .cs 剛好是起始檔那兩支,沒有別的跟著進來", found == ["src/App/Program.cs", "tests/App.Tests/ApiGuardTests.cs"], str(found))
    _npj(shipped)
    on, off = _Efg(), _Efg(gate=None)
    for p in (on, off):
        p.change([_efg_op("AddColumn Customer.Note")])
    for f in files:
        copy = Path(tempfile.mkdtemp(prefix="gctl-efg-tool-")).resolve()
        for x in m._VENDORED_ALL:
            src = _EFG_TOP.parent / x
            if src.is_file() and x != "scripts/test_lumos.py" and not x.startswith("scripts/lumos_tests/"):
                (copy / x).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, copy / x)

        def run(p, tool=copy / "scripts/lumos"):
            r = subprocess.run([sys.executable, str(tool), *p.argv()], cwd=str(p.root), env=p.env(), capture_output=True, text=True, check=False)
            return r.returncode, r.stdout + r.stderr
        check(f"S17 ★對照★ {f} 沒動 → 放行", run(on)[0] == 0, "")
        (copy / f).write_text((copy / f).read_text(encoding="utf-8") + " ", encoding="utf-8")
        rc, out = run(on)
        check(f"S17 {f} 多一個字、閘開著 → 擋、講版本不一致", rc == 1 and "版本不一致" in out, f"rc={rc}\n{out}")
        rc, out = run(off)
        check(f"S17 {f} 多一個字、閘沒開 → 不受影響", rc == 0 and not out.strip(), f"rc={rc}\n{out}")


def t_efg_docs():
    """[S16] 手冊找得到:怎麼開、擋下時怎麼做、單純改名的實際行為與跑過的版本。應抓到的錯:照原本的說法寫「單純改名會丟資料」、人被擋下找不到做法。"""
    _need_src("skills/csharp-idioms/SKILL.md", "skills/csharp-idioms/ef-guard.md", "docs/指令參考.md")
    base = _EFG_TOP.parent / "skills" / "csharp-idioms"
    page = (base / "ef-guard.md").read_text(encoding="utf-8")
    sec = {x.split("\n", 1)[0]: x for x in page.split("\n## ")[1:]}
    check("S16 C# 技能的入口頁指到這一頁", "(ef-guard.md)" in (base / "SKILL.md").read_text(encoding="utf-8"), "")
    check("S16 怎麼開", "ef_guard" in sec.get("怎麼開", "") and "--pushed-ref" in sec["怎麼開"], list(sec))
    todo = sec.get("擋下時怎麼做", "")
    check("S16 擋下時怎麼做:忘了產、會遺失資料、改名、判不出、單次略過都有", all(w in todo for w in ("dotnet ef migrations add", "`搬:", "`不要:", "`對應:", "判不出", "LUMOS_SKIP_EF_GUARD=1")), todo)
    switches = (_EFG_TOP.parent / "docs" / "指令參考.md").read_text(encoding="utf-8")
    check("S16 開關總表列了這道的三個設定", all(f"`ef_guard.{k}`" in switches for k in ("gate", "budget_sec", "projects")), "")
    name = sec.get("改名的實際行為", "")
    check("S16 改名的實際行為照實跑結果,註明三個版本", all(w in name for w in ("8.0.11", "9.0.6", "10.0.16", "資料會留著", "配錯")), name)
    check("S16 要花多久有實測數字", re.search(r"\d+ 秒", sec.get("要花多久", "")), sec.get("要花多久"))
