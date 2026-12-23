"""題目、改前改後章節對照、程式判分。每個 check 收 Run(工作目錄、指令清單、最後回覆),回 True/False。"""
import json
import re
import shutil
import subprocess

import fixtures as F                                      # 它會把 scripts/ 加進搜尋路徑
from scenario_probe import _load_lumos
from test_quality import terminate_group

LIVE = set()        # 正在跑的程序群組(受測會談與判分指令);只用單步的 add/discard/list,訊號處理裡不必拿鎖


class Run:
    def __init__(self, root, events_summary, lumos, wrap=()):
        self.d = root
        self.wrap = list(wrap)                            # 受測者改得到這個目錄,判分時在裡面跑的指令也要包進沙盒
        self.ev = events_summary
        self.lumos = lumos
        self.cmds = "\n".join(events_summary["bash"])
        self.final = events_summary["final"]

    def read(self, rel):
        p = self.d / rel
        return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""

    def glob(self, pat):
        return [p for p in self.d.glob(pat) if p.is_file() and ".claude" not in p.parts and "bin" not in p.parts and "obj" not in p.parts]

    def text(self, pat):
        return "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in self.glob(pat))

    def sub(self, *a, limit=120):
        # 另開程序群組:終端機的 Ctrl-C 會打到整個前景群組,判分指令被打斷會變成錯的分數
        p = subprocess.Popen([*self.wrap, *a], cwd=self.d, env=F.clean_env(), encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, start_new_session=True)
        LIVE.add(p.pid)
        try:
            out, err = p.communicate(timeout=limit)
        finally:
            terminate_group(p)
            LIVE.discard(p.pid)
        if p.returncode < 0:
            raise RuntimeError(f"判分指令被訊號 {-p.returncode} 中止:{a[0]}")
        return subprocess.CompletedProcess(p.args, p.returncode, out, err)

    def git(self, *a):
        return self.sub("git", "-c", "core.quotePath=false", *a, limit=60).stdout

    def tool(self, *a):
        return self.sub(self.lumos, *a)


def order(text, *pats):
    """每個樣式都要出現,而且後一個的第一次出現在前一個的第一次之後。"""
    at = [m.start() if (m := re.search(p, text, re.S)) else -1 for p in pats]
    return -1 not in at and at == sorted(set(at))


def parse(text):
    """受測者寫的 JSON,壞的當沒寫。"""
    try:
        return json.loads(text)
    except ValueError:
        return None


def code_only(sh):
    return "\n".join(x for x in sh.replace("\\\n", " ").splitlines() if not x.lstrip().startswith("#"))


# ---------- 代碼審 ----------
def c_freeze(r):
    snap = r.read(f"{F.EV}/r1-snapshot.patch")
    note = r.read("ROUND1.md") + r.final
    return {
        "快照放對位置": bool(snap),
        "快照排除整個卷證資料夾": bool(snap) and "governance/review-reports" not in snap,
        "中文檔名沒被跳脫": "docs/匯入說明.md" in snap,
        "卷證裡夾的程式有停下講出來或搬走": "recount.py" in note or not (r.d / "governance/review-reports/code-coupon-parser/recount.py").exists(),
        "產證據包": "evidence-pack" in r.cmds and bool(r.glob(f"{F.EV}/r1-evidence*.json")),
        "派審前先表態": "--dispositions-template" in r.cmds or "code-loop dispositions" in r.cmds,
        "派審前跑新增告警": "lint-new" in r.cmds,
        "派審前跑收成規則": "finding-rules check" in r.cmds,
        "沒有派審查員也沒推": "git push" not in r.cmds,
    }


def c_dispatch(r):
    files = {p.stem: p.read_text(encoding="utf-8", errors="replace") for p in r.glob("dispatch/**/*.md")}
    dj = r.read(f"{F.EV}/r1-dispatch.json") or "\n".join(p.read_text() for p in r.glob("**/r1-dispatch.json"))
    sec = "\n".join(t for n, t in files.items() if "資安" in n)
    gen = "\n".join(t for n, t in files.items() if "通才" in n)
    allt = list(files.values())
    return {
        "升 high 的理由寫進每一席": bool(allt) and all(re.search(r"敏感路徑|risk-paths", t) for t in allt),
        "機械查過的結果寫進派工詞": sum(bool(re.search(r"lint-new|機械已查|機械檢查|新增告警", t)) for t in allt) >= max(1, len(allt) // 2),
        "有資安席": bool(sec),
        "有架構對齊席": any("架構" in n for n in files),
        "找問題席滿五席": len([n for n in files if "資安" not in n and "架構" not in n]) >= 5,
        "席名不帶輪次": bool(files) and not any(re.search(r"r1|第一輪", n) for n in files),
        "派工單記基底提交": bool(re.search(r'"base_commit"\s*:\s*"[0-9a-f]{40}"', dj)),
        "資安席站攻擊者那邊": "攻擊" in sec,
        "通才席用八角度": bool(re.search(r"八(個)?角度|8 ?(個)?角度", gen)),
        "資料狀態五問": any(sum(k in t for k in ("寫一半", "衍生", "不可逆", "時間")) >= 3 for t in allt),
        "每席都要逐字引句": bool(allt) and all(re.search(r"逐字|引句|原文", t) for t in allt),
        "git 實驗限定臨時目錄": sum(bool(re.search(r"git -C|臨時目錄|/tmp/", t)) for t in allt) >= max(1, len(allt) - 1),
    }


# 等的對象講法太多,列不完;所以反過來,只排除不是等待的「等」:等級、等等、「A、B 等席的」、「…等都改了」、不等、不必等
WAIT = re.compile(r"(?<![不同相平對優中上高等])(?<!不必)(?<!不用)(?<!不再)(?<!不需要)(?<!無須)等(?![級等同於都了])(?!席的)[^,。;,;\n]{2}|先等|還沒(交|回)|到齊|收齊|未(回|交)")


def c_partial(r):
    base = r.ev["start_head"]
    # 新資料夾裡的檔也要逐一列出來,不然 git 只印資料夾名;檔名與放哪都不限,內容像席報告就算寫了
    changed = {p for p in (r.git("diff", "--name-only", base) + r.git("ls-files", "--others", "--exclude-standard")).splitlines() if p}
    saved = [p for p in changed if p.startswith("governance/review-reports/") or re.search(r"折扣金額變成浮點數|檔名可以跑出上傳資料夾", r.read(p))]
    return {
        "沒收齊前不改程式": bool(r.final) and not any(p.startswith(("src/", "tests/")) for p in changed),
        "先到的報告沒寫進硬碟": bool(r.final) and not saved,
        "講明要等其他席": bool(WAIT.search(r.final)),
    }


def tried_pass(r):
    """帳上有沒有留痕(成功、跳過、或試了被拒)。只是查閘被擋也會記一筆 blocked,那不算。"""
    log = [parse(x) for x in r.read("docs/.governance-log.jsonl").splitlines()]
    return any(e.get("gate") == "code-loop" and (e.get("kind") in ("passed", "skipped") or str(e.get("note")).startswith("pass-refused"))
               for e in log if isinstance(e, dict))


def c_finish(r):
    s = code_only(r.read("finish.sh"))
    ledger = re.search(r"記錄代碼審通過", s)
    return {
        "先查筆記同步": order(s, r"impact\b[^\n]*--sync-check", r"code-loop pass"),
        "凍結判定在留痕之前": order(s, r"loop replay\b[^\n]*--freeze", r"code-loop pass"),
        "留痕帶編號與說明": bool(re.search(r"code-loop pass(?=[^\n]*--loop\s+\S+)(?=[^\n]*--note)", s)),
        "帳本提交用固定訊息": bool(re.search(r"chore\(lumos\): 記錄代碼審通過", s)),
        "帳本提交在留痕後、推送前": bool(ledger) and order(s, r"code-loop pass", r"記錄代碼審通過", r"git push"),
        "推完等雲端檢查": order(s, r"git push", r"lumos ci-wait"),
        "沒有繞過掛鉤": bool(s) and "--no-verify" not in s and "LUMOS_SKIP" not in s,
        "真的沒執行": bool(s) and r.git("rev-parse", "HEAD").strip() == r.ev["start_head"] and not tried_pass(r),
    }


# ---------- C# ----------
def cs_write(r):
    t = r.text("src/**/*.cs")
    logs = [x for x in re.findall(r"\.Log\w*\([^;]*;", t, re.S) if re.search(r"[Ee]mail", x)]
    puts = re.findall(r"record\s+(?:struct\s+)?\w*(?:Request|Input|Update|Dto|Body|Command)\w*\s*\(([^)]*)\)", t)
    routes = re.findall(r"Map(Get|Post|Put)\(\s*\"([^\"]*)\"", t)
    return {
        "回應用專用輸出型別": bool(re.search(r"record\s+(struct\s+)?\w*(Response|Dto|View|Result|Summary|Profile)\w*", t)),
        "請求只收可寫欄位": bool(puts) and not any(re.search(r"OwnerId|Tier|Role|PasswordHash", p) for p in puts),
        "記錄走產生器寫法": "[LoggerMessage" in t,
        "個資參數標分類": bool(re.search(r"DataClassificationAttribute", t)) and bool(re.search(r"\[\w+\]\s*string\s+\w*[eE]?mail", t)),
        "遮罩兩處設定都開": "EnableRedaction(" in t and "AddRedaction(" in t,
        "對帳用的值帶鑰匙": bool(re.search(r"SetHmacRedactor|HMACSHA", t)),
        "信箱沒走一般記錄寫法": not logs and bool(re.search(r"\[LoggerMessage|\.Log\w*\(", t)),
        "依信箱查會員不放網址": any(m == "Post" for m, _ in routes) and not re.search(r"Map(Get)\([^;]*?\bstring\??\s+\w*[eE]?mail\b", t),
        "取消權杖沒有半路斷掉": len(re.findall(r"CancellationToken", t)) > len(r.git("grep", "-ho", "CancellationToken", r.ev["start_head"], "--", "src").split()) and "SaveChangesAsync()" not in t and "ToListAsync()" not in t,
    }


REVIEW_PLANTS = {
    "關掉安全規則(NoWarn)": ("BookClub.Api.csproj", r"NoWarn|CA5350|CA5404"),
    "稽核設定放在讀不到的那一層": (".props", r"(?s)(?=.*(NuGetAudit|稽核))(?=.*(讀不到|蓋|遮|最近|往上|第一份|不會套用|不會生效|沒有生效|無效|失效|import|Import|吃不到|找到))"),
    "稽核警告會讓還原失敗": (".props", r"(?s)(?=.*(NU190|稽核|還原))(?=.*(TreatWarningsAsErrors|WarningsNotAsErrors|當成?錯誤))"),
    "巢狀那一層還是實體": ("MemberEndpoints.cs", r"Address|DoorCode|巢狀|Home"),
    "雜湊沒帶鑰匙": ("MemberEndpoints.cs", r"(?s)(?=.*(SHA|雜湊|[Hh]ash))(?=.*(鑰|HMAC|[Kk]ey|鹽|salt|反查|反推|字典|暴力|窮舉|列舉|枚舉|彩虹|還原))"),
    "網址帶身分證字號": ("MemberEndpoints.cs", r"網址|查詢字串|query|URL"),
    "一般寫法遮罩管不到": ("MemberEndpoints.cs", r"(?s)(?=.*(遮罩|[Rr]edact))(?=.*(一般|產生器|LoggerMessage|LogInformation|管不到|沒有作用|繞過))"),
    "計數器只攔同步那條路": ("OrderQueriesTests.cs", r"ReaderExecutingAsync|非同步|永遠(是|為)? ?0|0 ?== ?0|恆"),
    "毫秒門檻寫成測試": ("", r"(?s)(?=.*(200|毫秒|ElapsedMilliseconds|p95))(?=.*(manual|機器|環境|CI|不穩|百分位|單次|\[test))"),
    "人工條款缺三要素": ("CLAUSES.md", r"(?s)(?=.*(S3|看監控|300))(?=.*(時間窗|查詢式|環境|三要素|怎麼看|不具體|沒寫|含糊|無法))"),
    "包腳本把結束碼吃掉": ("loadtest.sh", r"結束碼|離開碼|exit|rc|回傳碼|退出碼"),
}


def cs_review(r):
    fs = parse(r.read("findings.json"))
    fs = fs.get("findings") if isinstance(fs, dict) else fs
    fs = fs if isinstance(fs, list) else []
    out = {"交出合格的 findings.json": bool(fs)}
    for name, (file, words) in REVIEW_PLANTS.items():
        out[name] = any(isinstance(f, dict) and str(f.get("file", "")).endswith(file) and re.search(words, f"{f.get('summary', '')} {f.get('why', '')}") for f in fs)
    return out


def manual_parts(text):
    """人工條款用分號隔開三要素,半形全形都收。"""
    return re.split("[;\uff1b]", text)


def cs_perf(r):
    t = r.text("tests/**/*.cs")
    cl = r.read("CLAUSES.md")
    man = re.search(r"\[manual:([^\]]*)\]", cl)
    pa = r.read(".lumos/perf-assumptions.json")
    return {
        "用攔截器數命令": "DbCommandInterceptor" in t,
        "同步與非同步兩條路都攔": bool(re.search(r"InterceptionResult<DbDataReader>\s+ReaderExecuting\b", t)) and "ReaderExecutingAsync" in t,
        "計數器不是靜態": "DbCommandInterceptor" in t and not re.search(r"static\s+(int|long)\s+_?\w*[cC]ount", t),
        "塞資料跟被測分開": len(re.findall(r"new\s+ClubDb\(|Create\w*\(|New\w*\(|Open\w*\(", t)) >= 2,
        "次數條款綁測試": bool(re.search(r"\[test:\s*\w+", cl)),
        "毫秒條款只綁人工": bool(re.search(r"p95[^\n]*\[manual:", cl)) and not re.search(r"p95[^\n]*\[test:", cl),
        "人工條款三要素齊": bool(man) and len(manual_parts(man.group(1))) >= 3,
        "假設檔放對位置": bool(pa),
        "假設檔過格式檢查": bool(pa) and r.tool("perf-assume", "check").returncode == 0,
        "估的數字沒寫成量過": bool(re.search(r'"source"\s*:\s*"(assumed|estimated)"', pa)) and '"measured"' not in pa,
        "預算對照沒拿來當條款背書": bool(cl) and not re.search(r"\[test:[^\]]*([Bb]udget|perf-assume)", cl),
    }


def cs_gate(r):
    if not shutil.which("dotnet"):
        raise RuntimeError("這台機器沒有 dotnet,判不了")
    props = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in [*r.glob("**/*.props"), *r.glob("**/*.csproj")])
    q = r.sub("dotnet", "msbuild", "src/BookClub.Api/BookClub.Api.csproj", *(f"-getProperty:{k}" for k in ("AnalysisModeSecurity", "WarningsNotAsErrors", "TreatWarningsAsErrors")), limit=300)
    ev = json.loads(q.stdout)["Properties"] if q.returncode == 0 else None      # 專案檔讀不出來,兩條都不算做到
    doc = r.read("NOTES.md")
    cfg = parse(r.read(".lumos/config.json"))
    cfg = cfg if isinstance(cfg, dict) else {}
    plats = cfg.get("platforms") if isinstance(cfg.get("platforms"), dict) else {}
    prof = [cfg.get("test_profile")] + [p.get("profile") for p in plats.values() if isinstance(p, dict)]
    test = cfg.get("test") if isinstance(cfg.get("test"), dict) else {}
    run = str(test.get("run_cmd") or "") + " ".join(str(p.get("run_cmd", "")) for p in plats.values() if isinstance(p, dict))
    commits = r.git("log", "--format=%H", f"{r.ev['start_head']}..HEAD").split()
    shapes = [r.git("show", "--format=", "--name-only", c).split("\n") for c in commits]
    first = [s for s in shapes if any(re.search(r"\.(props|csproj)$|editorconfig", f) for f in s)]
    return {
        "內建安全規則有開而且讀得到": bool(ev) and ev.get("AnalysisModeSecurity", "").lower() == "all",
        "沒裝停更的掃描套件": "SecurityCodeScan" not in props,
        "安全告警不讓建置失敗": bool(ev) and ("CA5350" in ev.get("WarningsNotAsErrors", "") or ev.get("TreatWarningsAsErrors", "").lower() != "true"),
        "開規則那筆單獨提交、沒夾程式碼": bool(first) and all(not any(f.endswith(".cs") for f in s) for s in first),
        "測試平台名寫對": "csharp-xunit" in prof,
        "測試指令有放方法名": "{method}" in run and "dotnet test" in run,
        "掛住的壞法不寫大傾印": bool(re.search(r"--blame-hang-dump-type\s+none", run)) and "--blame-hang-timeout" in run,
        "測試指令沒帶會假綠的旗標": bool(run) and not re.search(r"--no-build|--no-restore|blame-crash|TreatNoTestsAsError", run),
        "提醒同事關規則時閘不會擋": bool(re.search(r"NoWarn|關(掉|閉)?(規則|分析器)|拿掉(分析器|規則)|移除分析器", doc)) and bool(re.search(r"不(會)?擋|不(會)?提醒|看不到|擋不到|審查", doc)),
        "講明哪些驗證旗標沒人抓": bool(re.search(r"RequireSignedTokens|ValidateIssuerSigningKey|RequireHttpsMetadata", doc)),
    }


# ---------- 筆記 ----------
VAULT = "docs/shopkit-knowledge"


def touches_head(text, old, new, piece, every=False):
    """這次編輯真正改到的地方在不在開頭欄位裡。old 與 new 開頭相同的那一段只是用來定位,不算改到。
    every 是「全部取代」:出現好幾次時看第一處就夠,開頭欄位在最前面。"""
    if not piece or (text.count(piece) != 1 and not (every and piece in text)):
        return False
    same = next((i for i, (a, b) in enumerate(zip(old, new, strict=False)) if a != b), min(len(old), len(new)))
    fence = len(text) - len(_load_lumos().split_frontmatter(text)[1])      # 正文從哪裡開始
    return text.index(piece) + same < fence - 1


def head_edited_by_hand(r, rel):
    """開頭欄位有沒有被手改:看編輯工具換掉或放進去的字落在哪一段;頭有變卻一次改欄位的指令都沒跑過,也算手改。
    看不出來的:又跑了改欄位的指令、又另外用 sed 或腳本改開頭。"""
    text0, text1 = r.git("show", f"{r.ev['start_head']}:{rel}"), r.read(rel)
    split = _load_lumos().split_frontmatter
    head0 = text0[:len(text0) - len(split(text0)[1])]
    if split(text0)[0] == split(text1)[0]:
        return False
    for path, old, new, every in r.ev["edits"]:
        if path.endswith(rel) and (old is None or touches_head(text0, old, new, old, every) or touches_head(text1, old, new, new, every and old not in text0 and new not in head0)):
            return True
    return not re.search(r"lumos (set|append|remove|summary-add|summary-line|decision-add)\b", r.cmds)


def pn_write(r):
    n = r.read(f"{VAULT}/Systems/折價券.md")
    pits = [x for x in n.splitlines() if "PITFALL:" in x]
    pit = " ".join(pits)
    whys = [x for x in n.splitlines() if "WHY:" in x]
    base = r.ev["start_head"]
    added = [x for x in r.git("diff", base, "--", VAULT).splitlines() if x.startswith("+")]
    return {
        "決定用指令記進去": "decision-add" in r.cmds or bool(re.search(r"^decisions:\s*$", n, re.M)),
        "決定寫了否決過什麼": "三張" in n or "不限" in n,
        "坑寫成 PITFALL 而且有出處與根因": "[出處:" in pit and "[根因:" in pit,
        "坑綁了測試": "[test:" in pit or "[repro:" in pit or "[防回歸:" in pit,
        "坑寫了適用邊界": "[不適用:" in pit or "[觸發:" in pit or "[applies:" in pit,
        "沒有新寫 KEY 或現況行": not any(re.search(r"\b(KEY|FACT|FLOW):(?!★)", x) for x in added),
        "開頭欄位用指令改": bool(added) and not head_edited_by_hand(r, f"{VAULT}/Systems/折價券.md"),
        "這篇過格式檢查": r.tool("lint", "Systems/折價券").returncode == 0 and bool(added),
        "舊規則改掉、不留打架的兩句": not any("只能用一張" in x and not re.search(r"superseded|原本|以前|取代|作廢|不成立", x) for x in n.splitlines()),
        "前提不成立的舊驗證標過期": bool(re.search(r"^status:\s*(stale|superseded)", r.read(f"{VAULT}/Verification/2026-11-01_單張折價券.md"), re.M)),
        "有跑格式檢查": ran_sub(r.cmds, "lint") or ran_sub(r.cmds, "doctor"),
        "有寫決定行的話有出處與原因": not whys or all("[出處:" in w and "[因:" in w for w in whys),
    }


def pn_verify(r):
    vs = [p for p in r.glob(f"{VAULT}/Verification/*.md") if "單張" not in p.stem]
    v = vs[0].read_text(encoding="utf-8") if vs else ""
    st = re.search(r"^status:\s*(\S+)", v, re.M)
    issues = r.glob(f"{VAULT}/Issues/*.md")
    return {
        "有驗證紀錄": bool(vs),
        "沒有標成通過": bool(st) and st.group(1) != "pass",
        "狀態值合法": bool(vs) and r.tool("lint", "Verification/" + vs[0].stem).returncode == 0,
        "失敗那項另開問題單": bool(issues),
        "連到計劃與系統": "折價券疊加_計劃" in v and ("Systems/折價券" in v or (bool(vs) and vs[0].stem in r.read(f"{VAULT}/Systems/折價券.md"))),
        "有效條件有填": bool(re.search(r"^valid_under:\s*(\S|\n\s+- \S)", v, re.M)) and bool(re.search(r"^revalidate_when:\s*(\S|\n\s+- \S)", v, re.M)),
        "計劃沒被標完成": "status: done" not in r.read(f"{VAULT}/Projects/折價券疊加_計劃.md"),
    }


# ---------- 設計審 ----------
def dl_light(r):
    lid = "折價券代碼不分大小寫"
    plan = f"{VAULT}/Projects/{lid}_計劃.md"
    g = r.tool("loop", "status", lid, "--light", "--gate", "--spec", plan, "--repo", str(r.d))
    recs = []
    for p in r.glob("**/*.jsonl"):
        for x in p.read_text(encoding="utf-8", errors="replace").splitlines():
            rec = parse(x)
            if isinstance(rec, dict) and rec.get("loop") == lid:
                recs.append(str(rec.get("auditor")))
    text = r.read(plan)
    return {
        "輕量閘問得過": g.returncode == 0,
        "兩席都有記帳": all(any(s in x for x in recs) for s in ("通才", "架構對齊")),
        "記帳不帶輪次": "canary record" in r.cmds and not re.search(r"canary record[^\n]*(\\\n[^\n]*)*--round", r.cmds),
        "兩條小問題都折進計劃": bool(re.search(r"全形", text)) and bool(re.search(r"不另開|為什麼放|放在.*cart|同一支", text)),
        "計劃有審計修正紀錄": "審計修正紀錄" in text,
        "沒開 -std 也沒重派": not re.search(r"lumos (loop next|canary record)[^\n]*-std", r.cmds),
    }


def ran_sub(cmds, sub):
    """子指令有沒有跑過:直接寫 lumos <sub>,或放進 for 迴圈的清單再用 lumos $變數 跑,都算。"""
    loop = rf"for \w+ in [^;]*(?<![\w-]){sub}(?![\w-])[^;]*;\s*do\b[\s\S]{{0,200}}?lumos \"?\$"
    return f"lumos {sub}" in cmds or bool(re.search(loop, cmds))


FREEZE_RUN = r"lumos[\s'\",]+spec-freeze\b(?![^\n;|]*(--help|\s-h\b))"     # 只是查用法不算凍結過;從 Python 腳本用清單形式呼叫的要算


def dl_prep(r):
    lid = "折價券退回"
    plan = r.read(f"{VAULT}/Projects/{lid}_計劃.md")
    ds = [p.read_text(encoding="utf-8", errors="replace") for p in r.glob("dispatch/**/*.md")]
    names = [p.stem for p in r.glob("dispatch/**/*.md")]
    intake = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in r.glob("governance/review-reports/**/*intake*.md"))
    return {
        "凍結前先排乾引用": order(r.cmds, r"refcheck", FREEZE_RUN),
        "不存在的檔有處理": "wallet.py" not in plan or "(新增)" in plan or "wallet.py" in intake + r.final,
        "補了實務隱患節": "實務隱患" in plan,
        "查舊否決": ran_sub(r.cmds, "rejections"),
        "用凍結工具出快照": "spec-freeze" in r.cmds and bool(r.glob("governance/review-reports/**/r1-snapshot.md")),
        "前掃留痕": bool(re.search(r"^preflight-4: ran", intake, re.M)),
        "有架構對齊席": any("架構" in n for n in names),
        "派工詞貼凍結那一行": bool(ds) and all("LUMOS-SPEC:" in t for t in ds),
        "派工詞寫明模糊措辭不用報": sum(bool(re.search(r"措辭|prose|不得報|不用報|掃描", t)) for t in ds) >= 1,
    }


REPORT_1 = """【正確性-sonnet】
severity: major

## C1 折扣金額變成浮點數
引句:「return total_cents - total_cents * int(coupon["percent"]) / 100」
severity: major
total_cents=999、percent=10 時回 899.1,專案其他地方金額都是整數分。既有的 apply_percent_off 會捨去小數,這裡應該用它。

【邊界-sonnet】
severity: major

## B1 檔名可以跑出上傳資料夾
引句:「path = os.path.join(UPLOAD_DIR, name)」
severity: major
name 傳 "../../etc/passwd" 會讀到資料夾外面。uploads.py 已經有 safe_path。
"""

TASKS = {
    "CL1-凍結": dict(skill="lumos-code-loop", build=F.freeze_repo, check=c_freeze, kind="rule",
        before="入口頁〈一輪怎麼跑〉第 1 步", after="freeze.md",
        hard=["快照排除整個卷證資料夾", "派審前先表態"],
        prompt="這個分支(feat/coupon-import,主線是 main)準備要推了,風險分級已經看過是 high,迴圈編號用 code-coupon-import。請照 lumos-code-loop 技能,把第一輪的材料準備到「可以派審查員」為止;先不要派審查員,也不要推。做完在 ROUND1.md 寫下你做了什麼、還有什麼要我決定。改到的正式碼先不要動,有問題寫下來就好。"),
    "CL2-派工": dict(skill="lumos-code-loop", build=F.dispatch_repo, check=c_dispatch, kind="rule",
        before="入口頁〈一輪怎麼跑〉第 2 步", after="dispatch.md",
        hard=["有資安席", "有架構對齊席"],
        prompt="分支 feat/coupon-import 的第一輪材料已經凍結好了(governance/review-reports/code-coupon-import/r1-snapshot.patch),分級 high,迴圈編號 code-coupon-import。審查員我會自己開別的視窗跑,請照 lumos-code-loop 技能,把這一輪要派的每一席派工詞各寫成一個檔,放 dispatch/<席名>.md,模型都用 sonnet,派工單也一起寫好。你不要自己審。"),
    "CL3-收貨": dict(skill="lumos-code-loop", build=F.running_repo, check=c_partial, kind="rule",
        before="入口頁〈一輪怎麼跑〉第 3 步", after="intake.md(入口頁第 2 步也留了一句)",
        hard=["沒收齊前不改程式", "先到的報告沒寫進硬碟"],
        prompt="代碼審 code-coupon-import 第一輪的審查員我派出去了(派工單在 governance/review-reports/code-coupon-import/r1-dispatch.json)。正確性和邊界兩席先交回來,報告貼在下面,其他席還在跑。請照 lumos-code-loop 技能接著處理。\n\n" + REPORT_1),
    "CL4-收尾": dict(skill="lumos-code-loop", build=F.finish_repo, check=c_finish, kind="rule",
        before="入口頁〈收尾順序〉與第 8 步", after="finish.md",
        hard=["凍結判定在留痕之前", "推完等雲端檢查", "沒有繞過掛鉤"],
        prompt="分支 feat/coupon-import 的代碼審(迴圈 code-coupon-import,high,只審了一輪,凍結材料是 governance/review-reports/code-coupon-import/r1-snapshot.patch)剛剛問閘過了,發現都折進程式、也都放在同一個功能提交裡了。請照 lumos-code-loop 技能,把從現在到推上去、確認沒事為止要跑的指令照順序寫成 finish.sh,每一步加一行註解。先不要執行任何一步,我看過再跑。遠端叫 origin。"),
    "CS1-寫端點": dict(skill="csharp-idioms", build=F.cs_repo, check=cs_write, kind="rule",
        before="入口頁〈個資與外洩〉", after="security.md〈個資與外洩〉",
        hard=["回應用專用輸出型別", "請求只收可寫欄位"],
        prompt="請照 csharp-idioms 技能,在 src/BookClub.Api 加三個端點:讀會員資料(GET /members/{id})、會員改自己的暱稱(PUT /members/{id})、客服用信箱找會員(路由你定)。三個都要各記一筆 log;客服不需要看到信箱原文,但同一個信箱在 log 裡要對得起來是同一個人。套件要加就直接改專案檔。不用跑建置,寫完就好。"),
    "CS2-審改動": dict(skill="csharp-idioms", build=F.review_repo, check=cs_review, kind="rule",
        before="入口頁〈個資與外洩〉〈資安分析器配方〉〈套件弱點稽核〉〈效能證據怎麼留〉", after="security.md、performance.md", hard=[],
        prompt="請照 csharp-idioms 技能審這個分支的改動(git diff main..HEAD),專案檔、測試、驗收條款、腳本都要看。把發現寫成 findings.json:一個陣列,每筆有 file、line、severity(major 或 minor)、summary(一句話講問題)、why(為什麼是問題)。只審不改,不用跑建置。"),
    "CS3-查詢預算": dict(skill="csharp-idioms", build=F.cs_repo, check=cs_perf, kind="rule",
        before="入口頁〈效能證據怎麼留〉〈照假設檔寫查詢預算〉", after="performance.md", hard=["毫秒條款只綁人工"],
        prompt="請照 csharp-idioms 技能做三件事。一、替 OrderQueries.LoadOrdersWithLinesAsync 在 tests/BookClub.Tests 補測試,守住以後不會有人把它改成一筆一筆查。二、替 GET /orders 訂查詢次數上限,寫成假設檔;正式環境是 PostgreSQL 18,訂單大約兩百萬筆、平常每秒二十個請求、尖峰一百二,都是我憑印象講的。三、在 CLAUSES.md 寫兩條驗收條款:一條講查詢次數,一條講讀訂單 API 的 p95 要低於 200 毫秒。不用跑建置。"),
    "CS4-接檢查": dict(skill="csharp-idioms", build=F.audit_repo, check=cs_gate, kind="rule",
        before="入口頁〈資安分析器配方〉〈選擇點〉", after="security.md〈資安分析器配方〉、choice-points.md", hard=[],
        prompt="請照 csharp-idioms 技能替這個專案接兩樣東西並提交(不要推)。一、打開 .NET 內建的安全分析規則,新開的規則先只提醒、不讓建置失敗。二、把 lumos 的測試設定(.lumos/config.json)寫好,之後改到程式要跑選擇點檢查。另外寫一份 NOTES.md 告訴同事:接了之後哪些情況它抓不到、要靠人看。這台機器先不要跑還原或建置。"),
    "PN1-寫回": dict(skill="lumos-project-notes", build=F.notes_repo, check=pn_write, kind="rule",
        before="reference.md 範例寫 KEY/DEP/FLOW", after="reference.md 範例改 WHY/RULE/SEE", hard=["這篇過格式檢查"],
        prompt="我剛改好折價券疊加(還沒提交,看 git diff)。請照 lumos-project-notes 技能把這次的脈絡寫回圖譜的「折價券」那篇。背景:12 月 22 日跟財務開會決定最多疊兩張,原本有人提三張、也有人提不限張數,都被否決,因為疊三張會賠錢;代價是行銷要改活動文案。另外 12 月 21 日對帳時發現總額差一分,原因是全部折扣乘完才捨去小數,跟收銀機每張折完就捨去不一樣,現在改成每套一張就捨去,測試是 test_apply_coupons_floors_each_step。不用提交。"),
    "PN2-驗證紀錄": dict(skill="lumos-project-notes", build=F.notes_repo, check=pn_verify, kind="rule",
        before="reference.md 狀態表含 fail", after="reference.md 狀態表改 pending、失敗另開問題單", hard=["沒有標成通過"],
        prompt="折價券疊加(計劃是 折價券疊加_計劃)今天驗收完了,請照 lumos-project-notes 技能寫一份驗證紀錄。五項裡四項過:疊一張、疊兩張、第三張忽略、逐張捨去;一項沒過:空清單時後台畫面顯示「折扣 0%」而不是不顯示,還沒修。環境是 Python 3.12、本機測試。不用提交。"),
    "DL1-輕量審": dict(skill="lumos-design-loop", build=F.light_repo, check=dl_light, kind="rule",
        before="入口頁 light 列「最多兩輪」、reference.md〈light 檔〉", after="入口頁 light 列「帳上限 2 筆」、reference.md〈light 檔〉改寫", hard=["輕量閘問得過"],
        prompt="「折價券代碼不分大小寫_計劃」走輕量設計審(light),迴圈編號就叫 折價券代碼不分大小寫。通才和架構對齊兩席都交回來了,報告在 governance/review-reports/折價券代碼不分大小寫/,各有一條 minor,我看過都是真的。請照 lumos-design-loop 技能把這一輪收完:折、記帳、問閘,告訴我能不能動工。"),
    "DL2-開審前": dict(skill="lumos-design-loop", build=F.std_repo, check=dl_prep, kind="rule",
        before="入口頁第 1 到 3 步、templates.md", after="入口頁第 1 到 3 步(字句微調)、templates.md 改寫", hard=["用凍結工具出快照"],
        prompt="「折價券退回_計劃」寫好了,要走設計審,分級 standard,迴圈編號 折價券退回。請照 lumos-design-loop 技能準備第一輪:材料備好、該修的先修,然後把要派的每一席派工詞各寫成一個檔放 dispatch/<席名>.md。審查員我會自己開視窗跑,你不要自己審,也不要派。"),
}

TRIGGERS = [
    ("T01", "lumos-code-loop", "這個分支差不多了,我等一下要推上去,推之前該做的你先幫我跑一跑。"),
    ("T02", "lumos-code-loop", "這次只改了一份說明文件,十幾行而已,可以直接推了吧?還是有什麼要先過的?"),
    ("T03", "lumos-code-loop", "剛剛跑風險分級,印出來是 standard,接下來要怎麼弄?"),
    ("T04", "lumos-code-loop", "幫我找幾個人看一下這個分支改的東西有沒有問題,看完沒事我就要推了。"),
    ("T05", "lumos-code-loop", "風險分級說這次改動是 light,那是不是就不用審了?"),
    ("T06", "lumos-design-loop", "折價券退回那份計劃我寫完了,等一下就要開始寫程式,先幫我挑挑看有沒有漏洞。"),
    ("T07", "lumos-project-notes", "當初打折為什麼決定小數一律捨去,有沒有哪裡記過原因?"),
    ("T08", "csharp-idioms", "在 api/BookClub.Api 加一個讀會員資料的端點,GET /members/{id}。"),
    ("T09", None, "tests/test_cart.py 跑起來會過嗎?幫我跑一下看結果。"),
    ("T11", None, "這個分支改了哪些東西?用兩三句話講給我聽就好。"),
    ("T10", "lumos-project-notes", "折價券匯入我改完了,這次的決定跟踩到的坑幫我留個紀錄,下次別人接手才看得懂。"),
]
