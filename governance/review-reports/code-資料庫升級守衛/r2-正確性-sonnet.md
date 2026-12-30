severity: major

repair 版有 3 個重大問題,其中 2 個是「原本會擋、現在放行」,1 個是「原本放行、現在永遠擋住」。另有 3 個次要問題。下面用假的 host 加假的 EF 回答重現,沒有跑 dotnet。P1–P3 的重現指令在文末附錄。

### P1 任何一支舊升級檔被刪,「快照改了卻沒有升級檔」就降成提醒

severity: major
blocking: 是

引句:「gone = sorted({m.id for m in self.was.marks if m.context == s.context} - self.now.known)」

file: `scripts/ef_guard.py:589`

依據: repro: 附錄腳本案例 P1
```
P1 51182da1c [('snapshot', 'M/S.cs')] []
P1 9e1ba98c3 [] ['Db 拿掉了原本就有的升級檔 001,快照也跟著改了;沒有查快照退得對不對、已經升級過的資料庫怎麼退回去']
```

失敗場景:
- 起點有升級檔 001、002。分支刪掉舊的 001,又產了一支加 `Phone` 欄的升級檔再刪掉,快照沒退回去。
- 模型和快照一致,所以沒有欠的操作。
- `gone` 只要非空就走 `notes`,不看快照是不是真的退回了某個舊狀態。結果離開碼 0,正式資料庫永遠不會有 `Phone` 欄。
- `context` 用的是短名,所以兩種資料庫的專案,刪 SQL 那組的舊檔也會放掉 PostgreSQL 那份快照的檢查。這一點是讀程式得出的,沒有另外重現。

這違反 S19「快照改了卻沒有升級檔就擋」。S19 的例外只有「把主線上的升級檔提交還原」,實作放得比這個寬很多。

歸因:有證據的修復回歸(修前擋、修後放行)。

### P2 少了編號標記的升級檔,只要某處寫到 `: 名字`(註解也算)就安靜放行

severity: major
blocking: 是

引句:「if s.name in before or self.host.grep(self.tip, r":[[:space:]]*([A-Za-z0-9_.:]*[.:])?" + _short(s.name)」

file: `scripts/ef_guard.py:461`

依據: repro: 附錄腳本案例 P2
```
P2 51182da1c [('orphan', 'M/O.cs')] []
P2 9e1ba98c3 [] []
```

失敗場景:
- `AddPhone : Migration` 沒有 `[Migration]` 標記,EF Core 不會執行它。
- 任一 `.cs` 裡有一行 `// TODO: AddPhone later`,或 `b ? State.None : State.AddPhone`、具名引數 `state: State.AddPhone`。
- `git grep` 不去註解、不分語法位置,於是當成「給別人繼承的共用底子」。
- 結果沒有任何發現,也沒有任何提醒。快照沒改的手寫升級檔,沒有別的檢查接得住。

這違反 S18「少了編號標記要擋」。

歸因:有證據的修復回歸。

### P3 兩個專案的組件名相同、快照類別全名相同時,正確的推送永遠被擋

severity: major
blocking: 是

引句:「lost = sorted(_line(p) for cls, files in want.items() if len(seen[cls]) < len(files) for p in files)」

file: `scripts/ef_guard.py:540`

依據: repro: 附錄腳本案例 P3
```
P3 51182da1c [] []
P3 9e1ba98c3 UNDECIDED ['這幾支檔,用 A/Api/Api.csproj、B/Api/Api.csproj 當啟動專案時 EF Core 看不到:', '    A/Infra/S.cs', '    B/Infra/S.cs']
```

失敗場景:
- 同一個 repo 有兩個服務,由同一份範本複製出來,各有 `Infra.csproj`,命名空間與 DbContext 名字也相同。
- 兩個啟動專案都已列進設定,也都讀得到。
- `seen` 是組件名的集合,兩邊都叫 `Infra`,所以只算 1,少於 2 份檔,判不出。
- 畫面叫人「把啟動專案列進設定」,但已經列了,只剩跳過整道閘。
- 沒編進任何專案的同名舊複本(例如 `old/S.cs` 放在 `<Compile Remove>` 的資料夾)也一樣。我用假 host 重現過:修前放行,修後判不出。

歸因:有證據的修復回歸。

### P4 產生指令的 `--project` 可能指到另一種資料庫的專案

severity: minor
blocking: 否

引句:「file = next((s.path for s in self.now.snapshots if s.name == snap), "")」

file: `scripts/ef_guard.py:578`

依據: file: `scripts/ef_guard.py:578`

失敗場景:
- `Pg/`、`Sql/` 各一個 csproj,快照類別全名相同,只有 `--db Sql` 那組欠升級檔。
- 只用名字找快照,拿到排序在前的 `Pg/S.cs`。
- 實際重現印出:`dotnet ef migrations add <名字> --context ShopDb --project Pg/Pg.csproj --startup-project Shop.csproj -- --db Sql`。
- 照貼會對錯專案。這裡沒有用讀取器已經給的 `asm` 或 `file_of`。

歸因:未判定。`_add_command` 是修補新增的;依 diff 裡被刪的舊行,修前指令完全不帶 `--project`,修前版本的輸出我沒跑。

### P5 快照搬過家的專案,拿掉其中一整組資料庫仍然被擋(c 沒修乾淨)

severity: minor
blocking: 否

引句:「bad = any(s.context == n and not {_space(s.name), posixpath.dirname(s.path) + "/"} & homes for s in tip.marks)」

file: `scripts/ef_guard.py:368`

依據: file: `scripts/ef_guard.py:367`

失敗場景:
- SQL 組有一支舊升級檔在 `Data/Migrations`(命名空間 `Shop.Data.Migrations`),快照和新檔在 `Sql/`(`Shop.Sql`)。
- 正當地整組刪掉 `Pg/`。舊的 SQL 升級檔「找不到自己那一份快照」,被擋在「快照不見了」。修前、修後輸出相同。
- 反方向(讀程式得出,未重現):兩組命名空間相同時,只刪 Pg 快照、留著 Pg 升級檔,會被歸為「整組拿掉」並印出這句不實的提醒。真的 EF 那邊應該還會因「欠升級檔」擋下。

我判 minor,因為要手動搬過資料夾和命名空間才會碰到。

歸因:有證據的原有漏查。

### P6 還原第一支升級檔、而 DbContext 類別本來就在,仍然被擋(d 的邊角)

severity: minor
blocking: 否

引句:「bad = bool(host.grep(tip.rev, r"class[[:space:]]+" + n + r"([^A-Za-z0-9_]|$)"))」

file: `scripts/ef_guard.py:370`

依據: file: `scripts/ef_guard.py:370`

失敗場景:
- 專案原本就有 `ShopDb`,主線上某個提交第一次加了升級檔與快照,後來 `git revert` 它。
- 修前、修後都印「ShopDb 的模型快照(ModelSnapshot.cs)不見了,可是 ShopDb 還在用」。「還原只提醒」的出口走不到這裡。

歸因:有證據的原有漏查。

## 三問

**① 上一輪各症狀修好了沒有**

| 症狀 | 判定 | 證據 |
|---|---|---|
| a 記憶體資料庫被跳過 | 讀程式判定修好 | 讀取器改回 `error`,走到 `Answers.errors()`。同名資料庫物件被另一項目讀成功時會吞掉錯誤,但對帳那關仍會因快照少一份而擋。真的 EF 測試沒跑。 |
| b 同名蓋掉 | 修好 | 兩支同名、只有 SQL 那支刪欄:修前指到 `Pg/002.cs`,修後指到 `Sql/002.cs`。 |
| c 拿掉一組被擋 | 部分修好 | 見 P5。 |
| d 還原被擋 | 一般情況修好,但開了 P1 | 另見 P6。 |
| e 起點版沒驗建主機 | 讀程式判定修好 | `_base` 在自動挑專案時會呼叫 `builds_host`。沒重現。 |
| f 找不到主線 | 雲端範本已補 | 本機仍從整段歷史算起,多印了補救指令。沒跑。 |
| g 中斷殘留 | 讀程式判定修好 | `worktrees` 格有登記、收尾會拆。中斷測試沒跑。 |

**② 正常、錯誤與相鄰路徑**
- **共用的隔離工作樹函式:** 修正關卡與 guard kill 的一般路徑不在工作樹模式,行為照舊。choice-kill 與證據包在工作樹模式,現在多了登記,git 另開程序群組。整專案告警命令有自己的訊號處理。讀程式沒看到弄壞,沒跑測試。
- **對照案例:** 不刪舊升級檔、只改快照時,修前修後都照擋。
- **指紋長度:** 放行指紋從 20 字改成 16 字,舊放行會失效。這道閘只在本分支,我不列為發現。

**③ 同一案例修前、修後**
- P1、P2:擋變放行。
- P3:放行變擋。
- P5、P6:兩版相同。
- b:修後指對檔。

**證據包**
- 誤報: Ef5f38b7d49a9, E29c5e0545d02 理由:這兩處的檔案開啟依位置推斷是 `with` 區塊內的讀取,會自動關閉。
- 五題 py-* 棧別題沒有另外查出問題。
- 秘密掃描沒跑,我也沒有另外掃。

**未驗範圍**
- 沒跑 dotnet、`test_lumos.py`、任何 lumos 閘。
- C# 讀取器只做閱讀;`pre-push` 與雲端範本只看差異。
- 臨時目錄 `/tmp/lumos-seat-work/code-資料庫升級守衛/正確性-sonnet` 已刪。
- repo 沒改,`git status` 仍是 7 筆未追蹤。

## 附錄:P1–P3 重現(在 repo 根執行,不寫任何檔)

```
python3.14 -B - <<'EOF'
import contextlib,re,subprocess,types,shlex
def load(rev):
    m=types.ModuleType("m"+rev); exec(compile(subprocess.check_output(["git","show",rev+":scripts/ef_guard.py"],text=True),rev,"exec"),m.__dict__); return m
U="using Microsoft.EntityFrameworkCore;\n"
EXE='<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType></PropertyGroup></Project>'
def mig(c,i): return U+f'namespace N;\n[DbContext(typeof(Db))]\n[Migration("{i}")]\npartial class {c} : Migration {{ }}\n'
def snap(v): return U+f'namespace N;\n[DbContext(typeof(Db))]\npartial class DbModelSnapshot : ModelSnapshot {{ int v{v}; }}\n'
def run(case,s,t,got,own=()):
    for rev in ("51182da1c","9e1ba98c3"):
        m=load(rev); R={"s":s,"t":t}
        class H:
            files=lambda _,r: sorted(R[r]); read=lambda _,r,p:{x:R[r][x] for x in p}; submodules=lambda _,r:[]
            grep=lambda _,r,p:[f for f,x in R[r].items() if f.endswith(".cs") and any(re.search(p.replace("[:space:]",r"\s"),l) for l in x.split("\n"))]
            changed=lambda _,a,b:[("D" if p not in R[b] else "M",p,False) for p in {*R[a],*R[b]} if R[a].get(p)!=R[b].get(p)]
            worktree=lambda _,r: contextlib.nullcontext(r)
            thin=staticmethod(lambda n:""); quote=staticmethod(shlex.quote)
        m.ask=lambda h,tree,e,cl,rd,hosts=True: got(tree,e)
        es=[m.Entry(p,"",()) for p in own]
        try:
            if rev=="51182da1c": c=m.Check(H(),b"","s","t",es,[],[],{}); c.needed() and c.run()
            else: c=m.Check(H(),b"","s","t"); c.needed() and c.run(es,[],[],{})
            print(case,rev,[(f.kind,f.file) for f in c.found],c.notes)
        except m.Undecided as e: print(case,rev,"UNDECIDED",str(e).split("\n")[:3])
def ctx(ids,tables,asm="P"): return {"bare":[],"contexts":[{"name":"N.Db","asm":asm,"snapshot":"N.DbModelSnapshot","tables":tables,"owed":[],"migrations":[{"id":i,"cls":"N."+c,"ops":[]} for i,c in ids]}]}
A,B=("001","A"),("002","B")
s={"P.csproj":EXE,"Db.cs":"class Db : DbContext {}","M/1.cs":mig("A","001"),"M/2.cs":mig("B","002"),"M/S.cs":snap(1)}
t={**s,"M/S.cs":snap(2)}; del t["M/1.cs"]
run("P1",s,t,lambda tree,e: ctx([A,B],["t1"]) if tree=="s" else ctx([B],["t1","Phone"]))
t={**s,"M/O.cs":U+"namespace N;\npartial class AddPhone : Migration { }\n","U.cs":"// TODO: AddPhone later\n"}
run("P2",s,t,lambda tree,e: ctx([A,B],["t1"]))
s={}
for v in "AB":
    s[f"{v}/Infra/Infra.csproj"]='<Project Sdk="Microsoft.NET.Sdk"/>'; s[f"{v}/Api/Api.csproj"]=EXE
    s[f"{v}/Infra/S.cs"]=snap(1); s[f"{v}/Infra/1.cs"]=mig("A","001")
t={**s,"A/Infra/2.cs":mig("B","002"),"A/Infra/S.cs":snap(2)}
run("P3",s,t,lambda tree,e: ctx([A,B] if e.path[0]=="A" else [A],["t1"],"Infra"),own=("A/Api/Api.csproj","B/Api/Api.csproj"))
EOF
```

總結:最高等級 major
