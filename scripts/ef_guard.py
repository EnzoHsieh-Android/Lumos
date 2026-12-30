# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""資料庫升級守衛(EF Core)的判定:改了資料表卻沒產升級檔、升級檔會遺失資料或改名卻沒人說明(Projects/資料庫升級守衛_計劃)。

哪個操作會遺失資料、還欠哪些操作,一律問 EF Core 自己(讀取器 ef-guard-reader.cs.txt 跟專案一起建置後回報);這裡只管挑專案、對帳、
比兩版、驗說明。這支不匯入主程式:跑 git、開程序、開工作樹都用主程式傳進來的 host(見 Host)。"""
import collections
import functools
import hashlib
import itertools
import json
import operator
import posixpath
import re
import secrets
import xml.etree.ElementTree as ET
from pathlib import Path

PREFIX_LOSS, PREFIX_RENAME, PREFIX_BACK, PREFIX_SNAP = "efmig:loss:", "efmig:ren:", "efmig:back:", "efmig:snap:"      # 會遺失資料、改名、拿掉主線上的升級檔、拿掉之後快照的差異
MIN_EF = 8
RESULT_MAX = 50_000_000          # 讀取器結果檔的大小上限(位元組)
TRIGGER = re.compile(r"\.(cs|csproj|props|targets)$|(^|/)(global\.json|packages\.lock\.json|nuget\.config)$", re.IGNORECASE)
EF_WORD = "EntityFrameworkCore"
# git grep 用:可能是升級檔或快照的 .cs(繼承 Migration、ModelSnapshot,或帶升級檔編號標記)
GREP = r":[[:space:]]*([A-Za-z0-9_.:]*[.:])?(Migration|ModelSnapshot)([^A-Za-z0-9_]|$)|\[[A-Za-z0-9_.:[:space:]]*Migration(Attribute)?[[:space:]]*\("
_COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.DOTALL)
_NAMESPACE = re.compile(r"\bnamespace\s+([\w.]+)")
_CLASS = re.compile(r"((?:\b(?:public|internal|abstract|sealed|partial|static|file)\s+)*)\bclass\s+(\w+)([^{;]*)")
_BASE = re.compile(r":\s*(?:[\w.:]+[.:])?(Migration|ModelSnapshot)\b")
_MARK = re.compile(r"\[\s*(?:[\w.:]+[.:])?Migration(?:Attribute)?\s*\(\s*(?:\"([^\"]*)\")?")
_CONTEXT = re.compile(r"\[\s*(?:[\w.:]+[.:])?DbContext(?:Attribute)?\s*\(\s*typeof\s*\(\s*(?:[\w:]+[.:])*(\w+)")
# 建立服務主機的官方寫法,加上 EF Core 認得的兩個入口名稱(CreateHostBuilder、CreateWebHostBuilder)
_BUILDER = re.compile(r"\bCreate(?:Default|Slim|Empty|Application|EmptyApplication|Host|WebHost)?Builder\s*[(<]|\bnew\s+(?:Web)?HostBuilder\b")
_HEAD_MAX = 4000                 # 類別前面的標記最多往回看幾個字
_LIST_MAX = 30                   # 差異清單一次最多列幾項
_ROW_MAX, _ROW_HEAD = 400, 120   # 差異清單一項最多印幾個字;太長時固定印開頭幾個字
_READ_EACH = 64                  # 一次從 git 讀幾支原始檔
_TEST_PACKAGES = re.compile(r"^(microsoft\.net\.test\.sdk|xunit|nunit|mstest)", re.IGNORECASE)
_BASIS = r"[::]\s*(?:還原\s*([0-9a-f]{7,40})(?![0-9A-Za-z])|在\s*[^\s,,、。;;][^,,、。;;]*?確認過)(.*)$"
_REASON = {"loss": re.compile(r"^(?:搬|不要)[::]\s*\S"), "ren": re.compile(r"^對應[::]\s*(.+?)\s*變成\s*(.+?)\s*$"),
           **{kind: re.compile("^" + head + _BASIS, re.DOTALL) for kind, head in (("back", "退回"), ("snap", "快照"))}}
HINT_LOSS = ("搬:<資料怎麼搬到新的地方>", "不要:<為什麼可以不要>")
HINT_BACK = ("退回:還原 <提交編號>,<為什麼要退、怎麼確認的>", "退回:在 <哪個環境> 確認過,<看到什麼>")
HINT_SNAP = ("快照:還原 <提交編號>,<列出的差異為什麼是對的>", "快照:在 <哪個環境> 確認過,<看到什麼>")
_SHAPE = {"loss": "會遺失資料的理由要以「搬:」(怎麼搬)或「不要:」(為什麼可以不要)開頭", "ren": "改名的理由要寫「對應:舊名 變成 新名」",
          **{kind: f"{what}的理由要有查得到的依據:「{a}」或「{b}」,後半至少 10 個字" for kind, what, (a, b) in (("back", "退回升級檔", HINT_BACK), ("snap", "退回後快照差異", HINT_SNAP))}}
_BLANKS = (*re.findall(r"<[^<>]+>", "".join((*HINT_LOSS, *HINT_BACK, *HINT_SNAP))), "<為什麼放行>")      # 指令裡印的提示字,照抄沒換掉的不收


class Undecided(Exception):
    """判不出。訊息直接給人看;late:是不是時間用完。"""

    def __init__(self, why, late=False):
        super().__init__(why)
        self.late = late


Source = collections.namedtuple("Source", "path name context id base snapshot")      # 一支升級檔類的檔裡的一個類別
Entry = collections.namedtuple("Entry", "path framework args")                       # 一個啟動專案項目
Finding = collections.namedtuple("Finding", "key kind file text hint")               # key 空字串:沒有逐筆放行的


def reason_problem(key, note):
    """放行理由的形狀對不對 → 一句問題;對的回空字串。只看指紋的種類,名字對不對由推送檢查比(waived)。"""
    kind = {PREFIX_RENAME: "ren", PREFIX_BACK: "back", PREFIX_SNAP: "snap"}.get(key[:key.rfind(":") + 1], "loss")
    if any(b in note for b in _BLANKS):
        return "理由裡還留著尖括號的提示字,換成真的內容"
    m = _REASON[kind].match(note.strip())
    return "" if m and (kind not in ("back", "snap") or len(re.findall(r"[^\W_]", m[2])) >= 10) else _SHAPE[kind]


# ── 只看 git:哪些檔是升級檔、這次要不要查 ───────────────────────────────

def _each(host, rev, paths):
    """分批讀一版裡的檔 → 逐個 (路徑, 文字)。升級檔每支都帶一份完整模型,幾百支不一次放進記憶體。"""
    for i in range(0, len(paths), _READ_EACH):
        yield from host.read(rev, paths[i:i + _READ_EACH]).items()


def _classes(text):
    """去掉註解之後逐個類別 → (比對結果, 全名, 緊接在前面的標記)。只從頭掃一遍:幾千個類別的產生碼也不會越掃越慢。"""
    code = _COMMENT.sub(" ", text)
    spaces = [(m.end(), m[1]) for m in _NAMESPACE.finditer(code)]
    at, space = 0, ""
    for m in _CLASS.finditer(code):
        while at < len(spaces) and spaces[at][0] <= m.start():
            space, at = spaces[at][1] + ".", at + 1
        head = code[max(0, m.start() - _HEAD_MAX):m.start()]
        yield m, space + m[2], head[max(head.rfind(c) for c in "{};") + 1:]


def sources(path, text):
    """一支 .cs 裡的升級檔與快照類別 → [Source]。只有標記、沒寫繼承的(.Designer.cs)也算。"""
    out = []
    for m, name, head in _classes(text):
        if "abstract" in m[1]:
            continue
        base, mark, ctx = _BASE.search(re.split(r"\bwhere\b", m[3])[0]), _MARK.search(head), _CONTEXT.search(head)
        if base or mark:
            out.append(Source(path, name, ctx[1] if ctx else "", (mark[1] or "?") if mark else "", bool(base), bool(base and base[1] == "ModelSnapshot")))
    return out


class Version:
    """某一版裡的升級檔類的檔。只讀 git。類別全名不是唯一的:兩種資料庫各放一個專案時,常常同名。"""

    def __init__(self, host, rev):
        self.rev, files = rev, host.grep(rev, GREP) if rev else []
        self.all = [s for p, t in _each(host, rev, files) if EF_WORD in t for s in sources(p, t)]
        self.snapshots = [s for s in self.all if s.snapshot]
        self.marks = [s for s in self.all if s.id]                       # 有編號標記的升級檔
        self.names, self.known = {s.name for s in self.marks}, {s.id for s in self.marks}
        self._files = set(host.files(rev))
        self._body = {(s.name, posixpath.dirname(s.path)): s.path for s in reversed(self.all) if s.base}
        self._named = collections.defaultdict(dict)                      # 類別全名 → {寫著它的檔: 那個類別的檔(升級檔給本體)}
        for s in self.all:
            self._named[s.name][s.path] = s.path if s.snapshot else self.body_of(s)
        self.bodies = {self.body_of(s) for s in self.marks}
        self.orphans = [s for s in self.all if s.base and not s.snapshot and s.name not in self.names]      # 寫成升級檔、少了編號標記

    def body_of(self, mark):
        """標記所在的那支升級檔的本體(標記平常寫在 .Designer.cs);看同一個資料夾,那裡沒有就拿標記那支當代表。"""
        return self._body.get((mark.name, posixpath.dirname(mark.path)), mark.path)

    def file_of(self, name, said):
        """讀取器說的一個類別在這一版的哪支檔(升級檔一律給本體)。said:編譯時記下它寫在哪幾支原始檔。叫這個名字的只有一支就是它;不只一支時照位置對,對不出剛好一支就回空字串。"""
        mine = self._named.get(name, {})
        hits = {mine[p] for p in map(self._spot, said) if p in mine} if len(set(mine.values())) > 1 else set(mine.values())
        hits = hits & self.bodies or hits
        return hits.pop() if len(hits) == 1 else ""

    def _spot(self, said):
        """編譯時記下的位置是這一版的哪支檔:前面多出來的是暫存工作樹的位置,所以從最長的比起。"""
        parts = said.replace("\\", "/").split("/")
        return next((p for p in ("/".join(parts[i:]) for i in range(len(parts))) if p in self._files), "")

    def ids(self, context):
        """一個資料庫物件的升級檔編號 → 次數(對好幾種資料庫、各放一組時,同一個編號可能不只一支)。"""
        return collections.Counter(s.id for s in self.marks if s.context == context)


def inherited(host, tip, name, seen=()):
    """這個類別是不是有編號標記的升級檔(直接或隔幾層)繼承的底子。C# 規定繼承的類別寫在冒號後第一個;只看類別宣告,註解與別處的冒號不算。"""
    base = re.compile(r":\s*(?:[\w.:]+[.:])?" + name + r"\b(?!\s*[.:])")
    kids = {n for _p, t in _each(host, tip.rev, host.grep(tip.rev, r"(^|[^A-Za-z0-9_])" + name + r"([^A-Za-z0-9_]|$)")) for m, n, _h in _classes(t)
            if base.search(re.split(r"\bwhere\b", m[3])[0])} - set(seen)
    return bool(kids & tip.names) or any(inherited(host, tip, _short(k), {*seen, *kids}) for k in sorted(kids))


def changed_migrations(host, tip, paths):
    """這次新增或改到的檔碰到哪些升級檔 → 類別全名集合。本體與 .Designer.cs 是同一個類別,改哪一支都算。"""
    return {name for _p, text in _each(host, tip.rev, [p for p in paths if p.lower().endswith(".cs")]) for _m, name, _h in _classes(text) if name in tip.names}


# ── 啟動專案 ─────────────────────────────────────────────────────

def parse_projects(config):
    """設定的 projects → [Entry];寫錯丟 ValueError。"""
    rows = config.get("projects") if isinstance(config, dict) else None
    if rows is None:
        return []
    bad = ValueError('ef_guard.projects 要是清單,每一項是專案檔路徑,或 {"path": 路徑, "framework": 目標框架, "args": [參數]}')
    if not isinstance(rows, list):
        raise bad
    out = []
    for r in rows:
        r = {"path": r} if isinstance(r, str) else r
        if not isinstance(r, dict) or not set(r) <= {"path", "framework", "args"}:
            raise bad
        path, framework, args = r.get("path"), r.get("framework", ""), r.get("args", [])
        if (not isinstance(path, str) or not path.lower().endswith(".csproj") or path.startswith("/") or ".." in path.split("/")
                or not isinstance(framework, str) or not isinstance(args, list) or not all(isinstance(a, str) for a in args)):
            raise bad
        out.append(Entry(posixpath.normpath(path), framework, tuple(args)))
    return out


def merge_projects(own, others):
    """被推那一版列的,加上別版列了、而被推那一版沒寫到的專案檔。"""
    mine = {e.path for e in own}
    return list(dict.fromkeys([*own, *(e for e in others if e.path not in mine)]))


class Project:
    """一支 .csproj 裡看得到的事。共用設定檔(Directory.Build.props)給的值看不到,挑錯時由使用者在設定寫明。"""

    def __init__(self, path, text):
        self.path, self.dir = path, posixpath.dirname(path)
        try:
            root = ET.fromstring(text.lstrip("\ufeff"))
        except ET.ParseError:
            root = ET.Element("Project")
        nodes = [(e.tag.rsplit("}", 1)[-1].lower(), e) for e in root.iter()]
        value = {tag: (e.text or "").strip().lower() for tag, e in nodes}
        sdk = (root.get("Sdk") or "").lower()
        self.refs = [posixpath.normpath(posixpath.join(self.dir, e.get("Include", "").replace("\\", "/"))) for tag, e in nodes if tag == "projectreference"]
        test = value.get("istestproject") == "true" or any(tag == "packagereference" and _TEST_PACKAGES.match(e.get("Include", "")) for tag, e in nodes)
        self.runs = not test and (value.get("outputtype") in ("exe", "winexe") or sdk.startswith(("microsoft.net.sdk.web", "microsoft.net.sdk.worker")))


def owner(path, projects):
    """一支原始檔歸哪個專案:往上第一個有專案檔的資料夾。"""
    d = posixpath.dirname(path)
    while True:
        hit = next((p for p in projects.values() if p.dir == d), None)
        if hit or not d:
            return hit
        d = posixpath.dirname(d)


def ask_projects(why, projects):
    """要人在設定寫明啟動專案時講的話。"""
    return (why + "。在 .lumos/config.json 寫明要用哪幾個(留下對的):\n    " + '"ef_guard": ' + json.dumps({"projects": projects}, ensure_ascii=False))


def read_projects(host, rev):
    """那一版的全部專案檔 → {路徑: Project}。"""
    return {p: Project(p, t) for p, t in _each(host, rev, [f for f in host.files(rev) if f.lower().endswith(".csproj")])}


def builds_host(host, rev, path):
    """這個啟動專案在那一版的程式裡有沒有建立服務主機的呼叫(註解不算)。不是可執行專案的不會被執行,當成有。"""
    projects = read_projects(host, rev)
    if path not in projects or not projects[path].runs:
        return True
    mine = [f for f in host.files(rev) if f.lower().endswith(".cs") and owner(f, projects) is projects[path]]
    return any(_BUILDER.search(_COMMENT.sub(" ", t)) for _p, t in _each(host, rev, mine))


def pick_startup(host, tip):
    """設定沒寫時挑啟動專案 → 專案檔路徑。不只一個就不替人猜。"""
    projects = read_projects(host, tip.rev)
    homes = {o.path for s in tip.all for o in [owner(s.path, projects)] if o}

    def reach(path, seen):
        if path not in seen:
            seen.add(path)
            for r in projects[path].refs if path in projects else ():
                reach(r, seen)
        return seen
    found = sorted(p for p, x in projects.items() if x.runs and reach(p, set()) & homes) or sorted(homes)
    if not found:
        raise Undecided("找不到升級檔屬於哪個專案檔(.csproj)")
    if len(found) > 1:
        raise Undecided(ask_projects("有不只一個啟動專案用得到這些升級檔,挑哪個會影響答案", found))
    return found[0]


# ── 在暫存工作樹裡建置讀取器、問 EF Core ─────────────────────────────

_PROBE = """<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>{framework}</TargetFramework>
<ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable><LangVersion>latest</LangVersion><AssemblyName>lumos-ef-probe</AssemblyName><RollForward>Major</RollForward>
<OutputPath>out/</OutputPath><AppendTargetFrameworkToOutputPath>false</AppendTargetFrameworkToOutputPath><AppendRuntimeIdentifierToOutputPath>false</AppendRuntimeIdentifierToOutputPath>
<NuGetAudit>false</NuGetAudit><RunAnalyzers>false</RunAnalyzers><TreatWarningsAsErrors>false</TreatWarningsAsErrors>
<ValidateExecutableReferencesMatchSelfContained>false</ValidateExecutableReferencesMatchSelfContained></PropertyGroup>
<ItemGroup><ProjectReference Include="{startup}"/><PackageReference Include="Microsoft.EntityFrameworkCore.Design" Version="{version}"/></ItemGroup></Project>
"""


def _dotnet(host, step, argv, cwd):
    """跑一次 dotnet → 標準輸出。失敗就是判不出。"""
    rc, out, err = host.run(step, ["dotnet", *argv], cwd)
    if rc != 0:
        tail = "\n".join("    " + ln for ln in (out + "\n" + err).splitlines()[-12:] if ln.strip())
        raise Undecided(f"{step}失敗(離開碼 {rc})。最後幾行:\n{tail}")
    return out


def _facts(host, tree, entry):
    """還原啟動專案,問出目標框架、組件名、EF Core 版本 → (框架, 組件名, 版本或空字串, 有沒有服務主機套件)。"""
    if any(x != _line(x) for x in (entry.path, entry.framework, *entry.args)):
        raise Undecided("啟動專案的路徑、框架或參數裡有換行這類看不見的字元,不拿來用")
    project = str(Path(tree) / entry.path)
    _dotnet(host, f"還原 {entry.path} 的套件", ["restore", project, "--nologo", "-v", "q"], tree)
    ask = ["msbuild", project, "-nologo", "-getProperty:TargetFramework,TargetFrameworks,ProjectAssetsFile,AssemblyName"]
    raw = _dotnet(host, f"查 {entry.path} 的目標框架", ask + ([f"-p:TargetFramework={entry.framework}"] if entry.framework else []), tree)
    try:
        got = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])["Properties"]
        assets = json.loads(Path(got["ProjectAssetsFile"]).read_text(encoding="utf-8"))
        many = [_line(x).strip() for x in got["TargetFrameworks"].split(";") if x.strip()]
        framework = entry.framework or got["TargetFramework"] or (many[0] if len(many) == 1 else "")
        if not framework:
            raise Undecided(f"{entry.path} 一次編好幾個框架({'、'.join(many)}),各框架的資料表可能不同。在 .lumos/config.json 寫明用哪一個:\n    "
                            + '"ef_guard": ' + json.dumps({"projects": [{"path": entry.path, "framework": many[-1]}]}, ensure_ascii=False))
        libs = next((v for k, v in assets["targets"].items() if k == framework or k.startswith(framework + "/")), None)
        libs = libs if libs is not None else next(iter(assets["targets"].values())) if len(assets["targets"]) == 1 else {}
        version = next((k.split("/", 1)[1] for k in libs if k.lower().startswith("microsoft.entityframeworkcore/")), "")
        web = any("frameworkReferences" in f and "Microsoft.AspNetCore.App" in f["frameworkReferences"] for f in assets["project"]["frameworks"].values())
        return framework, got["AssemblyName"], version, web or any(k.lower().startswith("microsoft.extensions.hosting/") for k in libs)
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as e:
        raise Undecided(f"問不出 {entry.path} 的目標框架與套件版本({type(e).__name__})") from None


def _line(text):
    """專案給的文字(欄名、例外訊息)接成一行:換行留著的話,印出來分不出哪一行是這道檢查自己說的。"""
    return re.sub(r"[\x00-\x1f\x7f\x85\u2028\u2029]+", " ", text)


def _tidy(contexts):
    """把結果裡會印給人看的文字各接成一行。"""
    for c in contexts:
        if "error" in c:
            c["error"] = _line(c["error"])
        for o in [*c.get("owed", ()), *(o for m in c.get("migrations", ()) for o in m["ops"])]:
            o.update({k: _line(o[k]) for k in ("text", "from", "to") if o.get(k)})
        c["shape"] = [_line(x) for x in c.get("shape", ())]


def _whole(c):
    """讀取器回報的一個資料庫物件,該有的欄位都在(細讀的升級檔也都列在全部升級檔裡)。"""
    return "error" in c or ({"name", "files", "snapshot", "tables", "shape", "owed"} <= set(c) and all({"cls", "files"} <= set(m) for m in c["every"])
                            and all({"cls", "ops"} <= set(m) for m in c["migrations"]) and {m["id"] for m in c["migrations"]} <= {m["id"] for m in c["every"]})


def ask(host, tree, entry, classes, reader, hosts=True):
    """在 tree 這個工作樹裡用 entry 當啟動專案,問 EF Core:每個資料庫物件的升級檔操作(只細讀 classes)、快照、欠的操作 → 讀取器的結果。
    hosts=False:自動挑的、程式裡找不到建立服務主機的呼叫。有主機套件的話 EF Core 會執行它、而且可能整支跑完,要人點頭。"""
    framework, assembly, version, hosted = _facts(host, tree, entry)
    if not version:
        return {"contexts": [], "bare": []}
    if hosted and not hosts:
        raise Undecided(ask_projects(f"啟動專案 {entry.path} 裡找不到建立服務主機的呼叫。EF Core 為了找資料庫物件會執行它的程式,這種專案可能整支跑完,"
                                     "要你點頭才跑", [entry.path]))
    if int(re.match(r"\d*", version)[0] or 0) < MIN_EF:
        raise Undecided(f"{entry.path} 用的 EF Core 是 {version},這道檢查只支援 {MIN_EF} 以上")
    nonce = secrets.token_hex(16)
    box = Path(tree) / f".lumos-ef-{nonce[:12]}"           # 點開頭:專案預設不會把裡面的檔編進去
    box.mkdir()
    for name in ("Directory.Build.props", "Directory.Build.targets", "Directory.Packages.props"):
        (box / name).write_text("<Project/>\n", encoding="utf-8")
    (box / "Directory.Build.rsp").write_text("", encoding="utf-8")
    (box / "Reader.cs").write_bytes(reader)
    startup = str(Path(tree) / entry.path)
    (box / "probe.csproj").write_text(_PROBE.format(framework=framework, version=version, startup=startup.replace("&", "&amp;").replace('"', "&quot;")), encoding="utf-8")
    (box / "request.json").write_text(json.dumps({"nonce": nonce, "startup": assembly, "classes": sorted(classes), "args": list(entry.args)}), encoding="utf-8")
    _dotnet(host, f"建置 {entry.path}", ["build", str(box / "probe.csproj"), "--nologo", "-v", "q",
                                           "-p:DebugType=portable", "-p:DebugSymbols=true"], tree)      # 讀取器要靠除錯資訊認出每個類別寫在哪支檔
    out = box / "result.json"
    _dotnet(host, f"讀 {entry.path} 的資料庫物件",
            [str(box / "out" / "lumos-ef-probe.dll"), str(box / "request.json"), str(out)], str(Path(startup).parent))
    try:
        with out.open("rb") as fh:
            raw = fh.read(RESULT_MAX + 1)
        got = json.loads(raw) if len(raw) <= RESULT_MAX else None
        good = isinstance(got, dict) and got["nonce"] == nonce and isinstance(got["contexts"], list) and isinstance(got["bare"], list)
        good = good and all(map(_whole, got["contexts"]))
        if good:
            _tidy(got["contexts"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        good = False
    if not good:
        raise Undecided(f"讀 {entry.path} 的結果檔不對(沒寫、格式不對,或不是這一次寫的)。專案的啟動程式可能在 EF Core 讀完之前就把程序結束了")
    return got


class Answers:
    """一個版本裡每個啟動專案項目問回來的東西。每支升級檔、每份快照的 file 都換成這一版裡的路徑:類別全名、組件名都可能重複,檔案不會。"""

    def __init__(self, host, tree, version, entries, classes, reader, hosts=True):
        self.contexts, self.bare = {}, set()             # (項目, 資料庫物件全名) → 讀取器的那一段
        for e in entries:
            got = ask(host, tree, e, classes, reader, hosts)
            self.bare |= set(got["bare"])
            self.contexts.update({(e, c["name"]): c for c in got["contexts"]})
        self.good = {k: c for k, c in self.contexts.items() if "snapshot" in c}
        self.migrations = collections.defaultdict(list)      # 類別全名 → [(項目, 資料庫物件, 那支升級檔)]:同名的、換參數讀的都留著
        for (e, name), c in self.good.items():
            c["file"] = version.file_of(c["snapshot"], c["files"]) if c["snapshot"] else ""
            c["every"] = {m["id"]: version.file_of(m["cls"], m["files"]) for m in c["every"]}      # 這一組的全部升級檔:編號 → 檔
            for m in c["migrations"]:
                m["file"] = c["every"][m["id"]]
                self.migrations[m["cls"]].append((e, name, m))

    def old_ops(self, entry, name, mid):
        """這一版裡同一支升級檔的操作(內容的次數)。先看同一個項目、同一個資料庫物件,再放寬到同一個物件、同編號;放寬後內容不只一種就當沒有。"""
        rows = [(e, n, collections.Counter(o["detail"] for o in m["ops"])) for ms in self.migrations.values() for e, n, m in ms if m["id"] == mid]
        for near in (lambda e, n: (e, n) == (entry, name), lambda _e, n: n == name, lambda _e, _n: True):
            got = [ops for e, n, ops in rows if near(e, n)]
            if got:
                return got[0] if all(ops == got[0] for ops in got) else None
        return None

    def sets(self):
        """每一組升級檔 → {快照在哪支檔(沒有快照的用資料庫物件全名): {項目: 那一段}}。名字會重複,快照檔不會。"""
        out = {}
        for (e, _n), c in self.good.items():
            out.setdefault(_set_of(c), {})[e] = c
        return out

    def errors(self):
        """讀不出來、別的項目也沒讀到的資料庫物件。"""
        fine = {n for _e, n in self.good}
        return [f"{n}:{c['error']}" for (_e, n), c in self.contexts.items() if "error" in c and n not in fine]


# ── 判定 ────────────────────────────────────────────────────────

def _short(name):
    return re.split(r"[.+]", name)[-1]


def _set_of(c):
    """讀取器回報的一段屬於哪一組升級檔。"""
    return c["file"] or c["name"]


def paired(now, base):
    """被推那一版的每一組對到起點的哪一組 → {組: {項目: 起點那一段}};對不到的沒有。快照還在同一支檔就是同一組。
    其餘的(搬家、改名)一起對:兩邊剩下的各組,快照記的資料表定義要剛好一樣多、一樣內容,才算只是搬動;不從裡面挑一個像的(同名的兩組一起搬時會挑到別組)。"""
    mine, old = now.sets(), base.sets() if base else {}
    out = {k: old[k] for k in mine if k in old}

    def rest(sets):
        return sorted((sorted({tuple(c["tables"]) for c in rows.values()}), k) for k, rows in sets.items() if k not in out)
    moved, gone = rest(mine), rest(old)
    if [t for t, _k in moved] == [t for t, _k in gone]:
        out.update({k: old[g] for (_t, k), (_u, g) in zip(moved, gone)})
    return out


def _clip(row, others):
    """一項太長就截掉、講明。另一邊有開頭一樣的,從不一樣的地方附近印起,不然兩行截完看起來一樣。"""
    if len(row) <= _ROW_MAX:
        return row
    at = max([_ROW_HEAD, *(sum(1 for _ in itertools.takewhile(lambda c: c[0] == c[1], zip(row, x))) - _ROW_HEAD // 2 for x in others)])
    end = at + _ROW_MAX - _ROW_HEAD
    return row[:_ROW_HEAD] + ("…(這段兩邊一樣,沒印)…" if at > _ROW_HEAD else "") + row[at:end] + ("…(後面太長,沒印)" if len(row) > end else "")


def _listed(mark, rows, others=()):
    """差異清單:最多列 30 項,其餘只講幾項。others:另一邊的那些項。"""
    return [f"      {mark}{_clip(x, others)}" for x in rows[:_LIST_MAX]] + ([f"      還有 {len(rows) - _LIST_MAX} 項沒列出"] if len(rows) > _LIST_MAX else [])


def snapshot_change(mine, was, gone):
    """拿掉升級檔之後,給人對照的差異 → 幾行字。mine、was:被推那一版與起點同一組的回報(起點讀不出來時是空的);gone:拿掉的編號。只列事實,不判斷對不對。"""
    if not was:
        return ["起點那一版讀不出來,列不出差異。自己用 git diff 看快照檔,再對照拿掉的那幾支"], []
    now, old = (functools.reduce(operator.or_, (collections.Counter(c["shape"]) for c in v)) for v in (mine, was))      # 好幾個啟動專案項目看到同一份快照:聯集,不相加
    less, more = sorted((old - now).elements()), sorted((now - old).elements())
    out = ([f"快照少了 {len(less)} 項:", *_listed("- ", less, more)] if less else []) + ([f"快照多了 {len(more)} 項:", *_listed("+ ", more, less)] if more else [])
    if more:
        out.append("多出來的東西,是不是拿掉的那幾支原本刪掉的?不是的話,就是忘了產升級檔")
    if not out:
        same = {tuple(c["tables"]) for c in mine} == {tuple(c["tables"]) for c in was}
        out = ["快照記的資料表沒有少、也沒有多" + ("" if same else ";可是有這裡列不出來的不一樣(種子資料的值、文字裡的換行、欄位的順序),自己用 git diff 看快照檔")]
    did = [f"{_line(m['id'])} 做的:{o['text']}" for m in {m["id"]: m for c in was for m in c["migrations"] if m["id"] in gone}.values() for o in m["ops"]]
    if did:
        out.append("拿掉的那幾支加過的,快照裡應該都少了;沒少的就是快照沒有跟著退,資料庫會少做那一步")
    out.append("種子資料只列幾筆,值沒有列;文字裡的換行與欄位的順序也看不出來;其他每一項都比了")
    return [*out, "拿掉的那幾支原本做了什麼:" if did else "拿掉的那幾支沒有任何操作", *_listed("", did)], [*less, *more, *did]


def _digest(*parts):
    return hashlib.sha256("\0".join(parts).encode("utf-8")).hexdigest()[:16]


def lost_snapshots(host, tip, base):
    """起點有的快照現在少了 → {資料庫物件: 要擋 True、整組一起拿掉 False、還有別份(對好幾種資料庫)要問過 EF Core 才知道 None}。
    升級檔一支都沒少、只少快照的一定擋。一份都不剩時看類別還在不在。"""
    count = [collections.Counter(s.context for s in v.snapshots) for v in (tip, base)]
    out = {}
    for n in sorted(n for n in count[1] if count[0][n] < count[1][n]):
        if base.ids(n) - tip.ids(n) and count[0][n]:
            out[n] = None
        else:
            out[n] = not base.ids(n) - tip.ids(n) or bool(host.grep(tip.rev, r"class[[:space:]]+" + n + r"([^A-Za-z0-9_]|$)"))
    return out


def explain(now, names, base, is_new):
    """這次新增或改到的升級檔裡,每個要說明的操作 → ([Finding], 有手寫 SQL 的檔, {快照檔: 那一組裡少了原本操作的舊升級檔編號})。"""
    found, raw_sql, cut = {}, set(), collections.defaultdict(set)
    for name in sorted(names):
        twins = len({m["file"] for _e, _c, m in now.migrations[name]}) > 1       # 不只一支檔同名:各要各的說明
        for entry, ctx, m in now.migrations[name]:
            old = base.old_ops(entry, ctx, m["id"]) if base and not is_new(_short(ctx), m) else None
            if old and old - collections.Counter(o["detail"] for o in m["ops"]):
                cut[now.good[entry, ctx]["file"]].add(m["id"])
            for f, sql in _new_ops(f"{ctx}@{posixpath.dirname(m['file'])}" if twins else ctx, m, collections.Counter(old)):
                raw_sql |= {m["file"]} if sql else set()
                found.update({f.key: f} if f else {})
    return list(found.values()), sorted(raw_sql), cut


def _new_ops(who, m, left):
    """一支升級檔裡起點沒有的操作 → 逐個 (要說明的 Finding 或 None, 是不是手寫 SQL)。who:算指紋用的資料庫物件;left:起點那一版的操作次數。"""
    seen = collections.Counter()
    for o in m["ops"]:
        seen[o["detail"]] += 1
        if left[o["detail"]] > 0:                # 起點就有、原樣還在
            left[o["detail"]] -= 1
        elif o["loses"] or o["from"]:
            kind = "ren" if o["from"] and not o["loses"] else "loss"
            key = (PREFIX_RENAME if kind == "ren" else PREFIX_LOSS) + _digest(who, m["id"], o["detail"], str(seen[o["detail"]]))
            yield Finding(key, kind, m["file"], o["text"], f"對應:{o['from']} 變成 {o['to']}" if kind == "ren" else " 或 ".join(HINT_LOSS)), o["sql"]
        else:
            yield None, o["sql"]


def waived(finding, waivers, host, tip):
    """這個操作有沒有合格的說明 → (有沒有, 不合格的原因)。太短或沒有實字的不收,跟放行指令同一條規則(host.thin)。
    退回升級檔的說明指了提交編號時,只查得到那個提交在不在被推的歷史裡;環境名、怎麼確認的,機器查不了。"""
    it = waivers.get(finding.key)
    if it is None:
        return False, ""
    note = it.get("reason") if isinstance(it.get("reason"), str) else ""
    bad = reason_problem(finding.key, note) or host.thin(note)
    if not bad and finding.kind == "ren" and "對應:{} 變成 {}".format(*_REASON["ren"].match(note.strip()).groups()) != finding.hint:
        bad = f"理由寫的名字跟這個操作對不上,要是「{finding.hint}」"
    commit = _REASON[finding.kind].match(note.strip())[1] if not bad and finding.kind in ("back", "snap") else None
    if commit and not host.has_commit(commit, tip):
        bad = f"理由寫的提交 {commit} 不在這次推送的歷史裡"
    return not bad, bad


def owing(answers, pairs):
    """欠的操作 → (這次多欠的 {(資料庫物件, 快照在哪支檔): (看到它的項目, [一行])}, 起點就欠的 [資料庫物件])。對好幾種資料庫的各算各的。pairs:見 paired。"""
    new, old = {}, set()
    for (e, name), c in answers.good.items():
        rows = pairs.get(_set_of(c), {})
        x = rows.get(e) or next(iter(rows.values()), {"owed": ()})        # 同一個項目看到的;沒有就用別的項目看到的
        before = collections.Counter(o["detail"] for o in x["owed"])
        for o in c["owed"]:
            if before[o["detail"]] > 0:
                before[o["detail"]] -= 1
                old.add(name)
                continue
            lines = new.setdefault((name, c["file"]), (e, []))[1]
            if o["text"] not in lines:
                lines.append(o["text"])
    return new, sorted(old)


class Check:
    """一次檢查:先 needed(),要查再 run()。host:主程式給的 git、程序、工作樹;reader:讀取器原始碼(位元組);waivers():被推那一版的放行檔,用到才讀。"""

    def __init__(self, host, reader, start, tip, waivers):
        self.host, self.reader, self.start, self.tip, self.waivers = host, reader, start, tip, waivers
        self.found, self.notes, self.read = [], [], 0        # read:真的問到幾個資料庫物件

    def needed(self):
        """只看 git 就知道要不要查 → 要不要叫 dotnet。"""
        touched = self.host.changed(self.start, self.tip)
        if not any(TRIGGER.search(p) or gitlink for _s, p, gitlink in touched):
            return False
        self.now, self.was = Version(self.host, self.tip), Version(self.host, self.start)
        if not (self.now.all or self.was.all):
            hidden = self._submodule_projects()
            if hidden:
                raise Undecided(f"有用到 EF Core,而專案參考指進 git 子模組({hidden}),看不到子模組裡有沒有升級檔")
            self.notes.append("還沒有 EF Core 的升級檔,沒有要查的")
            return False
        self.paths = [p for s, p, _g in touched if s != "D"]
        self.names = changed_migrations(self.host, self.now, self.paths)
        before = {s.name for s in self.was.orphans}
        for s in self.now.orphans:
            if s.name in before or inherited(self.host, self.now, _short(s.name)):
                continue                         # 起點就有,或是給別的升級檔繼承的共用底子
            self.found.append(Finding("", "orphan", s.path, f"升級檔 {_short(s.name)} 沒有編號標記,EF Core 不會執行它(多半是同名的 .Designer.cs 不見了)",
                                      "刪掉它,再用 dotnet ef migrations add 重產一支"))
        lost = lost_snapshots(self.host, self.now, self.was)
        self.fewer = [n for n, bad in lost.items() if bad is None]
        for n in (n for n, bad in lost.items() if bad is not None):
            self._say_lost(n, lost[n])
        return bool(self.now.all) and not self.found

    def _say_lost(self, n, bad):
        only = self.was.ids(n)
        if not bad:
            self.notes.append(f"{n} 有一整組升級檔連同快照拿掉了,那一組沒有再查")
        elif only.total() == 1 and not self.now.ids(n):
            self._ask_back(n, only, next(s.path for s in self.was.snapshots if s.context == n), f"唯一一支升級檔 {_line(next(iter(only)))} 連同模型快照拿掉了,可是 {n} 還在用",
                           (["快照整個拿掉了,模型還留著哪些資料表這裡看不出來:模型裡的資料表也要一起拿掉,不然就是忘了產升級檔"], []))
        else:
            self.found.append(Finding("", "snapshot", "", f"{n} 的模型快照(ModelSnapshot.cs)不見了,可是 {n} 還在用",
                                      "把快照檔加回來;要整組重來的,同一次就用 dotnet ef migrations add 重產"))

    def _ask_back(self, context, gone, path, text, change, left=()):
        """拿掉了主線上的升級檔 → 一律要人說明,不判斷算不算正當的退回,固定兩行:少了哪幾支一行、快照的差異(change:見 snapshot_change)一行。
        left:剩下的升級檔。兩個指紋都綁拿掉哪幾支、快照與剩下每一支的內容,快照那行另外綁列出的差異(細到欄位),再變就要重寫。"""
        rest = sorted([m.id, *(self.host.oid(self.tip, f) for f in (m.path, self.now.body_of(m)))] for m in left)
        key = [context, *sorted(gone), path, self.host.oid(self.start, path), self.host.oid(self.tip, path), *(x for row in rest for x in row)]
        lines, facts = change
        self._judge_ops([
            Finding(PREFIX_BACK + _digest(*key), "back", path, text + "。這裡不判斷算不算正當的退回,也沒有查已經升級過的資料庫怎麼退回去", " 或 ".join(HINT_BACK)),
            Finding(PREFIX_SNAP + _digest(*key, *facts), "snap", path, f"{context} 的快照要跟剩下的升級檔對得上,機器證明不了,自己對照(退回那一行不管這件事):\n" + "\n".join("    " + x for x in lines), " 或 ".join(HINT_SNAP))])

    def _is_new(self, context, m):
        """讀取器說的一支升級檔是不是這次新增的:編號比起點多,而且那支檔起點沒有(只搬家的不算新)。"""
        return m["id"] in self.now.ids(context) - self.was.ids(context) and m["file"] not in self.was.bodies

    def _submodule_projects(self):
        subs = self.host.submodules(self.tip)
        if not subs:
            return ""
        texts = self.host.read(self.tip, [p for p in self.host.files(self.tip) if p.lower().endswith((".csproj", ".props", ".targets"))])
        if not any(EF_WORD in t for t in texts.values()):
            return ""
        return "、".join(sorted({_line(r) for p, t in texts.items() if p.lower().endswith(".csproj") for r in Project(p, t).refs
                                if any(r.startswith(s + "/") for s in subs)}))

    def run(self, own, others, start_own):
        """叫 dotnet 問 EF Core,把發現寫進 found 與 notes。own、others、start_own:被推那一版、別版、起點那一版設定列的項目。"""
        entries, guessed = self._entries(own, others)
        left = [s for s in self.now.marks if s.context in self.fewer]       # 少了一份快照的資料庫物件,剩下的升級檔全部要對得到快照
        now = self._answers(self.now, entries, self.names, not guessed or builds_host(self.host, self.tip, entries[0].path))
        self._account(now, entries)
        self.read = len(now.good)
        kept = {f for c in now.good.values() if c["file"] for f in c["every"].values()}
        for n in self.fewer:
            self._say_lost(n, any(s.context == n and self.now.body_of(s) not in kept for s in left))
        touched = [s for s in self.now.marks if s.name in self.names]
        lost = {i for n in {s.context for s in self.now.snapshots} for i in self.was.ids(n) - self.now.ids(n)}
        old_ids = ({s.id for s in touched} & self.was.known) | lost
        fresh = {c["file"] for (_e, n), c in now.good.items() if any(m["cls"] in self.names and self._is_new(_short(n), m) for m in c["migrations"])}
        still = [s for s in self.now.snapshots if s.path not in fresh]            # 這次沒有新升級檔的那幾組
        alone = [s for s in still if s.path in self.paths or self.was.ids(s.context) - self.now.ids(s.context)]
        base = self._base(entries, guessed, start_own, old_ids) if self.was.all and (old_ids or alone or any(c["owed"] for c in now.good.values())) else None
        ops, sql, cut = explain(now, self.names, base, self._is_new)
        self._judge_ops(ops)
        pairs = paired(now, base)
        self._judge_owing(now, pairs)
        self._judge_snapshots([s for s in still if s in alone or s.path in cut], now, pairs, cut, bool(self.was.all) and base is None)
        self.notes += [f"{p} 有手寫的 SQL,沒檢查它的內容" for p in sql]
        self.notes += [f"{n} 從來沒有升級檔,沒有要比的" for n in sorted(n for n in now.bare if n not in {x for _e, x in now.good})]

    def _entries(self, own, others):
        """這次要用的啟動專案項目 → ([Entry], 是不是自動挑的)。"""
        here = set(self.host.files(self.tip))
        missing = [e.path for e in own if e.path not in here]
        if missing:
            raise Undecided(f"設定的 ef_guard.projects 列了 {_line('、'.join(missing))},被推的這一版沒有這支專案檔")
        listed = [e for e in merge_projects(own, others) if e.path in here]
        return (listed, False) if listed else ([Entry(pick_startup(self.host, self.now), "", ())], True)

    def _answers(self, version, entries, classes, hosts=True):
        """取出那一版、每個啟動專案項目各問一次。"""
        with self.host.worktree(version.rev) as tree:
            try:
                return Answers(self.host, tree, version, entries, classes, self.reader, hosts)
            except Undecided as e:
                subs = [_line(s) for s in self.host.submodules(version.rev)]
                if e.late or not subs:
                    raise
                raise Undecided(f"{e}\n  這個專案有 git 子模組({'、'.join(subs)}),暫存工作樹裡它們是空的") from None

    def _account(self, now, entries):
        """對帳:每一支改到的升級檔、每一份快照,都要有啟動專案看得到。"""
        used = "、".join(e.path + (f"(參數 {' '.join(e.args)})" if e.args else "") for e in entries)
        how = ("把用得到它的啟動專案也列進 .lumos/config.json 的 ef_guard.projects;同一個資料庫物件對好幾種資料庫的,"
               '同一個專案列好幾項、各寫切換用的參數:{"path": …, "args": ["--provider", "…"]}。沒編進任何專案的舊複本就刪掉')
        errors = now.errors()
        if errors:
            raise Undecided("EF Core 建不出資料庫物件:\n" + "\n".join("    " + x for x in errors)
                            + "\n  啟動程式要靠本機才有的設定時,寫一個官方的設計時工廠:https://learn.microsoft.com/ef/core/cli/dbcontext-creation"
                            + f"\n  已經有工廠、只是不在 {used} 裡的,把放工廠的那個專案寫進 .lumos/config.json 的 ef_guard.projects")
        seen = {f for c in now.good.values() for f in (c["file"], *c["every"].values())}
        want = {s.path for s in self.now.snapshots} | {self.now.body_of(s) for s in self.now.marks if s.name in self.names}
        lost = sorted(_line(p) for p in want - seen)
        if lost:
            raise Undecided(f"這幾支檔,用 {used} 當啟動專案時 EF Core 看不到:\n" + "\n".join("    " + p for p in lost) + "\n  " + how)

    def _base(self, entries, guessed, start_own, old_ids):
        """問起點那一版;建不起來回 None(全部當成新的)。時間用完照樣是判不出。自動挑的專案,那一版的程式也要另外確認會建服務主機。"""
        here = set(self.host.files(self.start))
        use = [e for e in entries if e.path in here] or [e for e in start_own if e.path in here]
        try:
            if not use:
                use, guessed = [Entry(pick_startup(self.host, self.was), "", ())], True
            got = self._answers(self.was, use, {s.name for s in self.was.marks if s.id in old_ids},
                                not guessed or builds_host(self.host, self.start, use[0].path))
            if got.errors():
                raise Undecided(got.errors()[0])
            return got
        except Undecided as e:
            if e.late:
                raise
            self.notes.append("起點那一版讀不出來,所以全部當成這次新增的:" + str(e).splitlines()[0])
            return None

    def _judge_ops(self, ops):
        """要說明的那幾種:有合格的放行就過,沒有就列出來。"""
        for f in ops:
            ok, bad = waived(f, self.waivers(), self.host, self.tip)
            if not ok:
                self.found.append(f._replace(text=f.text + (f"(已有的放行不算數:{bad})" if bad else "")))

    def _judge_owing(self, now, pairs):
        new, old = owing(now, pairs)
        for (name, file), (entry, lines) in new.items():
            self.found.append(Finding("", "owed", "", f"{name} 改了資料表,卻沒有產升級檔。還差:\n" + "\n".join("      " + x for x in lines), self._add_command(now, entry, name, file)))
        self.notes += [f"{n} 在這次之前就欠升級檔,這次沒有多欠" for n in old if n not in {x for x, _s in new}]

    def _add_command(self, now, entry, name, file):
        """在專案根照貼就能用的產生指令:升級檔所在的專案、啟動專案、框架、切換資料庫的參數都帶上;只有根目錄一個專案時不囉嗦。"""
        same = {n for _e, n in now.good if _short(n) == _short(name)}
        parts = ["--context", name if len(same) > 1 else _short(name)]
        file = file or next((s.path for s in self.now.marks if s.context == _short(name)), "")
        home = owner(file, read_projects(self.host, self.tip)) if file else None
        if home and (home.path != entry.path or home.dir):
            parts += ["--project", home.path, "--startup-project", entry.path]
        parts += (["--framework", entry.framework] if entry.framework else []) + (["--", *entry.args] if entry.args else [])
        return "dotnet ef migrations add <名字> " + " ".join(self.host.quote(x) for x in parts)

    def _judge_snapshots(self, alone, now, pairs, cut, blind):
        """沒有新升級檔的那幾組,快照與升級檔還對不對得上。只有一種不擋:快照記的資料表跟起點同一組一樣,而且升級檔沒有少一支、舊的沒有少做一步。
        少了升級檔的由人寫兩行說明(_ask_back);沒少、快照卻變了的是忘了產,沒有說明可寫。cut:見 explain。blind:起點那一版讀不出來,少了哪幾支改從 git 看。"""
        for s in alone:
            mine, was = [*now.sets()[s.path].values()], [*pairs.get(s.path, {}).values()]
            if s.path in cut:
                self.found.append(Finding("", "snapshot", s.path, f"{s.context} 主線上的升級檔 {'、'.join(map(_line, sorted(cut[s.path])))} 少了原本的操作,也沒有新的升級檔",
                                          "把那支升級檔還原,要改的用 dotnet ef migrations add 產一支新的"))
            ids = {i for c in mine for i in c["every"]}
            gone = sorted(set(self.was.ids(s.context) - self.now.ids(s.context)) if blind else {i for x in was for i in x["every"]} - ids)
            if gone:
                left = {f for c in mine for f in c["every"].values()}
                self._ask_back(s.context, gone, s.path, f"{s.context} 拿掉了主線上的升級檔 {'、'.join(map(_line, gone))}", snapshot_change(mine, was, gone), [m for m in self.now.marks if self.now.body_of(m) in left])
            elif blind:
                self.found.append(Finding("", "snapshot", s.path, f"{s.context} 的模型快照改了、沒有新的升級檔,而起點那一版讀不出來,比不了資料表有沒有變", "先把快照還原;真的要改資料表就用 dotnet ef migrations add 產一支新的"))
            elif not all(c["tables"] in [x["tables"] for x in was] for c in mine):
                self.found.append(Finding("", "snapshot", s.path, f"{s.context} 的模型快照改了,卻沒有新的升級檔(多半是升級檔產了又被刪掉,快照沒退回去)",
                                          "先把快照還原成改之前的樣子,再用 dotnet ef migrations add 重產。搬資料夾或改名的,跟加減一整組、退回升級檔的分開推才認得出來"))
