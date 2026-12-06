severity: minor

# 第 3 輪通才審查報告(code-CSharp選擇點回指b)

先講結論。第二輪修補要修的四件程式行為,我都用同一個案例在修前和修後各跑了一次,全部成立。沒有 major,也沒有 blocker。我找到 4 條 minor,其中 1 條是修補自己引入的小回歸,3 條是文件不一致或原有漏查。

## 一、對三問的回答

**① 原問題的修復效果**:有行為證據。

**② 修補處的正常、錯誤與相鄰路徑**:仍成立,證據在下面的 repair 與 preserve 表。範圍是 G1、G2、G3、G4 的程式行為。G5 只改說明字串,我沒有找到程式行為可驗,留未判定。

**③ 新發現的同一案例在修前、修後各是什麼結果**:見各 finding。

## 二、配對案例證據

兩版都從 `git archive` 取出,放在我自己的臨時目錄,載入同一支探針腳本跑。修前是 beffb40f6,修後是 33024f98e。

### repair

| 組 | claim | input | expected | case_source | before | after | attribution |
|---|---|---|---|---|---|---|---|
| G1 | 沒設記憶體上限時,子程序拿到 4GB 上限 | 呼叫 `_ChoiceCsRun.run`,指令是印 `${DOTNET_GCHeapHardLimit-unset}`,使用者環境沒設 | `100000000` | 計劃範圍 3 | `GC=[unset]`,`run_env` 只有五個鍵 | `GC=[100000000]`,六個鍵 | 有證據的修復 |
| G1 | 真的 dotnet 吃得到這個上限 | `DOTNET_GCHeapHardLimit=100000000`,dotnet 9.0.117,一路配置 100MB 陣列 | 約 4GB 時丟 OOM,不拖到逾時 | 計劃範圍 3 | 沒有上限就不會在這裡 OOM,未跑 | `OOM at 4200MB`,`TotalAvailableMemoryBytes=4294967296` | 有證據的修復 |
| G2 | 檔頭宣告不認得的編碼不再往外丟例外 | 資料夾裡有 `encoding="foo"` 的 .trx,旁邊有一份正常 .trx | 回結果,不丟例外,正常那份照讀 | 計劃範圍 3 | `RAISED LookupError unknown encoding: foo` | `files=1`,讀到 `[('A.B','M','Passed')]` | 有證據的修復 |
| G3 | `log.Write(stream)` 不再當成記錄呼叫 | 用 ast-grep 對自寫的 .cs 跑 `arid.yml`,內容 `log.Write(stream);` | 不命中 CA-1 | 型錄 CA-1 | 命中(第 14 行) | 不命中 | 有證據的修復 |
| G3 | `Log.ForContext<A>()` 呼叫鏈認得出來 | 自寫的 .cs:單行、跨行、`.ForContext<A>().ForContext<B>().Debug`、`.ForContext<A>().Write(LogEventLevel.Debug, …)` | 命中 CA-1 | 型錄 CA-1 | 這幾行全不命中 | 第 8、9、11 行命中 | 有證據的修復 |
| G4 | 同時宣告 C# 與 Java 平台、C# 還沒生效時,`.java` 那行不再說「只看 Kotlin、C#」 | `_unseen_choice_lines`,生效日設成 `9999-12-31`,檔案是 `.cs` 加 `.java` | `.java` 那行是「選擇點只看 Kotlin,」 | 計劃範圍 7、S13 | 「只看 Kotlin、C#」,和同一次輸出另一行「C# 還沒生效」矛盾 | 「只看 Kotlin,」 | 有證據的修復 |

### preserve

| 組 | claim | input | expected | before | after | 結論 |
|---|---|---|---|---|---|---|
| G1 | 使用者環境已設上限時,用使用者的值 | `DOTNET_GCHeapHardLimit=80000000` | 子程序看到 `80000000`,`MSBUILDDISABLENODEREUSE=1` 照舊 | `GC=[80000000] MS=[1]` | `GC=[80000000] MS=[1]` | 成立 |
| G1 | 使用者設成空字串時不蓋 | `DOTNET_GCHeapHardLimit=` | 沿用使用者的空值 | `GC=[]` | `GC=[]` | 成立。這是邊角,我當作「使用者說了算」。 |
| G1 | 編譯階段也吃得到這個上限 | 設上限加四個固定變數,建一個最小 net9 專案 | 能編譯、能執行 | 無修前版本可比 | `0 Error(s)`,執行成功 | 用最小專案驗到,未判定大型方案 |
| G2 | 其他編碼照常讀 | `utf-7`、`utf-16`、`x-mac-japanese`、`cp65001` | 照舊 | 讀得到的筆數與修後相同 | 同左 | 成立 |
| G3 | 靜態與介面上的記錄呼叫照舊命中 | `Log.Information("i");` | 命中 | 命中 | 命中 | 成立 |
| G3 | `Log.ForContext("k", v).Write(stream)` 不命中 | 同 G3 | 不命中 | 不命中 | 不命中 | 成立 |
| G4 | C# 已生效時說「只看 Kotlin、C#」 | `LUMOS_CHOICE_SINCE_CSHARP=2020-01-01` | 逐字照舊 | 「只看 Kotlin、C#」 | 「只看 Kotlin、C#」 | 成立 |
| G4 | 只宣告 Java 的專案訊息逐字不變 | 只有 `java-junit` 平台 | 逐字不變 | 「只看 Kotlin,」 | 「只看 Kotlin,」 | 成立 |
| G4 | 判準和 `_choice_manual_langs` 用的是同一條(`since <= today`) | 讀 `scripts/lumos` 第 84390 與 89634 行 | 同判準 | — | 一致 | 成立 |

### 測試子集

我在 repo 裡只讀、不改,跑了兩組測試。

- `-k t_cs_choice_fix5`:16 通過、0 失敗。
- `-k t_cs_choice_run_env`:48 通過、0 失敗,最慢那支 67.4 秒,餘裕 3 倍。

## 三、Findings

### 1. 修補把 `Log.Write(<帶命名空間的 LogEventLevel>.X, …)` 的記錄呼叫也擋在 CA-1 外面了
severity: minor
blocking: 否
歸因:有證據的修復回歸。

引句:「Write 只在第一個引數以 LogEventLevel. 開頭時才算(Serilog 的 Write 多載第一個參數是等級」

佐證:`configs/ast-grep/csharp-choice/rules-arid/arid.yml`,`Write\s*\(\s*LogEventLevel\s*\.` 那一段。

- input:`Log.Write(Serilog.Events.LogEventLevel.Error, "e");`、`Log.Write(level, "d");`、`Log.ForContext<Dictionary<string,int>>().Information("a");`
- expected:它們都是 Serilog 記錄呼叫,應當算乾節點,不挑壞法。
- before:前兩行命中 CA-1。第三行也不命中,因為舊規則根本不認 `ForContext`。
- after:前兩行不命中。第三行因為 `<[^>(]*>` 吃不進巢狀泛型,仍不命中。
- 後果:這兩種寫法的記錄語句會被挑去刪陳述。log 內容沒人測,所以會產生沒人要補測試的存活壞法,正是型錄 CA-1 想避免的雜訊。
- 取捨:作者在計劃表裡已記錄「靠字面收窄」。不過 `Serilog.Events.LogEventLevel.` 這種帶命名空間的寫法很常見,放寬成 `(\w+\s*\.\s*)*LogEventLevel` 即可,不碰 `log.Write(stream)` 的反例。
- 重現:我用 `ast-grep scan --rule arid.yml` 對自寫的 .cs 兩版各跑一次,在修前命中、修後不命中的行是 6、7、14。其中第 14 行是設計上要排除的,第 6、7 行是本條說的回歸。

### 2. 型錄 CA-1 列沒跟著規則收窄
severity: minor
blocking: 否
歸因:有證據的修復造成的內部不一致。

引句:「接收者後面可以接 ForContext…(…) 的呼叫鏈(引數可再含一層括號)」

佐證:`skills/csharp-idioms/checks-catalog.md:83`,CA-1 那一列仍寫「Serilog 的 `Verbose`…`Write`(接收者同上那一組…)」,沒提 `Write` 現在只認 `LogEventLevel.` 開頭,也沒提 `ForContext` 呼叫鏈。

- 修補只改了這個檔的第 11 行(錨點詞表)。
- 型錄是規則包的對照規格,自檢只比對列號和規則是否存在,不比對文字,所以不會紅。
- 實際差異只在 `arid.yml` 的註解與計劃表第 293 行有寫,讀型錄的人看不到。
- before:型錄與規則一致。after:型錄寫的是舊規則。

### 3. 「五個環境變數」的舊說法在修補後還留在三處
severity: minor
blocking: 否
歸因:有證據的修復造成的內部不一致。

引句:「每次跑多帶六個環境變數(記憶體上限那個使用者已設就不蓋)」

佐證:
- `docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:212`:「選擇點這條路會額外帶五個環境變數(三個關常駐編譯、兩個打開結果檔)」
- 同檔第 254 行:「額外帶五個環境變數、其中前三個把它們關掉」
- `scripts/test_lumos.py:166247`、`166384`:docstring 與檢查名稱寫「那五個變數」。同檔 `_CSR_KEYS` 與計劃第 113 行、SKILL 第 197 行已經是六個。

- 失敗情境:下一個讀計劃的 AI 或人,會以為子程序只有五個變數,漏掉記憶體上限。
- 寬限:第 254 行「前三個關掉」仍然正確,只是總數過期。
- before:全部寫五個。after:四處寫六個,四處寫五個。

### 4. 同一個 `LookupError` 漏洞在 Kotlin 的 JUnit 讀取點沒掃
severity: minor
blocking: 否
歸因:有證據的原有漏查,不是這次修補造成的。

引句:「LookupError:檔頭宣告不認得的編碼(代碼審 r2 c1)」

佐證:`scripts/lumos:9281`(`_secev_junit_facts`)只接 `_ET.ParseError`、`RecursionError`、`JUnitRejected`。呼叫端 `scripts/lumos:30546`(`_choice_merge_facts`)只接 `OSError`。

- input:資料夾裡一份 `TEST-a.xml`,內容 `<?xml version="1.0" encoding="foo"?><testsuite/>`,呼叫 `_choice_merge_facts(dir, tq)`。
- before(beffb40f6):`RAISED LookupError unknown encoding: foo`。
- after(33024f98e):同樣丟 `LookupError`。
- 這支修補只改了 C# 的 `_choice_trx_read`,而共用機制 `test_quality.junit()` 本身會丟 `LookupError`。Kotlin 的合併快篩因此在遇到壞編碼的結果檔時會丟例外。
- 我沒有追到 choice-kill 外層有沒有更上層的 try,所以只標 minor。
- 這個 repo 是單人自用、編碼壞掉要靠外來或手改的檔才會發生。我按 `lumos-threat-model-single-user` 的記憶判斷,可放行,但建議在同一個 `except` 補上 `LookupError`。

## 四、各鏡頭回答

**pitfalls manifest 4 條**:全部是誤報。四處都用 `with open(…)`,離開區塊就關檔。
- `scripts/lumos:28388`,`_kill_src_read`
- `scripts/lumos:28399`,`_kill_src_write`
- `scripts/lumos:31076`,`_KillPrep` 裡還原寫回
- `scripts/lumos:83071`,`_choice_sg_rss`

**圖譜固定席**:這份差異不破壞它們宣稱的行為或合約。
- `guard-kill.md` 兩條 ★INVARIANT★(rc 優先序、`--json` 純度):`_kill_run` 只動 docstring 與 `extra_env` 的組法,沒碰 rc 判定與輸出。
- `bound-tests-gate`、`lumos-cli-lifecycle`、`lumos-cli-read`、`design-loop`、`測試假綠形態`:修補範圍沒有交集。
- `kotlin規則包`:`configs/ast-grep/kotlin-android/check.py` 沒有出現在這輪修補差異裡,所以沒有被刪掉的行為。Kotlin 規則包 `check.py` 自檢是 227 條規則、0 問題。C# 的 `--choice-pack` 自檢兩版都是 0 問題。

**殘留段**:這次沒有新增。
- `governance/residual-index.json` 在 46bc14c54..33024f98e 之間沒有差異。
- `docs/.governance-log.jsonl` 在同一範圍多了 48 行,其中 `residual-ask` 列是 0。
- 所以不存在「換編號或改字重問」的殘留問答。

**表態記錄**:我只抽查了 py-external(`t_cs_choice_run_env`),跑過、通過。其餘表態沒有逐一反駁。

## 五、未驗範圍(不是整體無回歸保證)

- 大型真實方案在 4GB 上限下能不能編得過:我只編過一個最小的 net9 專案,大型方案沒驗。
- G5 的說明字串:沒有程式行為可比對。
- `.trx` 讀取在 Windows 與符號連結下的行為:這一輪沒碰,沿用上一輪的測試。
- 「文件類」的 n1、n2、n3、d2、d5、d6、d7、d8:只抽查了 `_CS_TEST_HELPER_SEGS` 相關文字與 `t_cs_choice_guard_same_lang` 的舊名。舊名在全 repo 已沒有殘留,新名 `t_cs_choice_guard_same_lang_judge` 與 `t_cs_choice_guard_same_lang_run` 並存。

臨時目錄已用整行字面指令刪除。

最高嚴重度:minor
