severity: minor

## 範圍與方法

我讀完 r3-repair-D.patch 的全部 633 行,再拿 `33024f98e` 的程式、測試和 `dotnet` 9.0.117 逐條對照。我只跑了 `-k` 子集,沒改 repo。全部 finding 都沒有 major 以上。

## Finding

**1. 環境變數個數的舊數字殘留(修補沒改乾淨)**

- 引句:「合約測試閘與一般的破壞測試指令(guard kill、kill-add 的試跑)跑 C# 平台時 應 不含這五個」
- 問題:S17 條款同一句前面寫「共六個」、這裡寫「五個」。
- 同類殘留還有:
  - 計劃範圍 8 那段寫「選擇點這條路會額外帶五個環境變數(三個關常駐編譯、兩個打開結果檔)」。
  - 計劃〈實務隱患〉併發段寫「額外帶五個環境變數、其中前三個」。
  - 測試檔 `t_cs_choice_run_env` 的 docstring 與一條 check 標籤也還寫「五個」、「共五個」。實際比對的是 `_CSR_KEYS` 六個鍵,測試本身通過。
- 證據:`docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:322`、`:212`、`:254`;`scripts/test_lumos.py:166247`。
- 歸因:有證據的修復回歸。
  - 修前(`beffb40f6`)計劃的「額外帶五個環境變數」有 3 處,修後 2 處,新加的第六個變數沒掃乾淨。
  - 修前程式的 `DOTNET_GCHeapHardLimit` 出現 0 次,修後 3 次。
- 影響:接手的人會數錯變數。沒有操作層後果。
severity: minor
- blocking: 否

**2. CA-1 型錄那一列沒跟著規則改**

- 引句:「Serilog 的 `Verbose`、`Debug`、`Information`、`Warning`、`Error`、`Fatal`、`Write`(接收者同上那一組,另認 `Log.Logger`、`Serilog.Log`)」
- 問題:修補把 `arid.yml` 改成只有 `Write(LogEventLevel.…` 才算記錄,並新增接收者可接 `ForContext…(…)` 呼叫鏈。型錄 `checks-catalog.md` 的 CA-1 列修前修後逐字相同,仍說 `Write` 一律算乾節點。
- 證據:`skills/csharp-idioms/checks-catalog.md:83`;`configs/ast-grep/csharp-choice/rules-arid/arid.yml:19`。
- 歸因:有證據的修復回歸。兩版 CA-1 列用 `diff` 比對,結果相同,即修補沒動它。
- 行為證據(同一份 t.cs,用 ast-grep 分別跑修前與修後的 `arid.yml`):

| 輸入 | 修前 | 修後 |
|---|---|---|
| `log.Write(stream);`(第 3 行) | 命中 | 不命中 |
| `Log.ForContext<A>().Information("x");`(第 5 行) | 不命中 | 命中 |
| `_log.ForContext("k", v).Warning("w");`(第 6 行) | 不命中 | 命中 |
| `Log.Write(LogEventLevel.Information, "x");`(第 7 行) | 命中 | 命中 |
| `Log.Information("x", a);`(第 8 行) | 命中 | 命中 |
| `_logger.Information("y");`(第 9 行) | 命中 | 命中 |
| `Save(x);`、`logger.BeginScope(s);`、`writer.Write("x");` | 不命中 | 不命中 |

- 結論:程式行為對,型錄文字是舊的。
severity: minor
- blocking: 否

**3. CA-1 的新 PITFALL 放在不是規則包的家的節點**

- 引句:「PITFALL:乾節點 CA-1 把所有 `Write` 都當成 Serilog 記錄時,`log.Write(stream)` 這類寫檔呼叫被蓋掉、刪陳述那一列不挑」
- 問題:這條寫在 `Systems/規格閘.md`,它的 `about_code` 只有 `scripts/lumos`。`arid.yml` 與 `arid.cs` 的家是 `Systems/csharp規則包.md`。
- 後果:`csharp規則包.md` 全文搜不到 Serilog、CA-1 或 Write。三個月後接手改乾節點規則的人會去那裡找,找不到這個坑。
- 補充:binding 已說明這是 pre-commit 認家規則造成的,所以這是留下的缺口,不是違規。
- 證據:`docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:5-25`。
- 歸因:有證據的修復回歸。
severity: minor
- blocking: 否

**4. 「共用路徑上的改動」的說法跟回退節互相打架**

- 引句:「共用路徑上的改動只有兩處:寫檔保留原換行(範圍 5);套壞法前讀不了 UTF-8 的 `.cs` 目標記成漂移(drifted)」
- 問題:
  - 計劃〈回退〉節仍寫:合約測試閘與一般破壞測試指令「在上線那一刻與退版之後都跟改動前相同(…寫檔保留原換行是例外)」。
  - 同節下一段又說「會改變既有行為的有三處」,列的是寫檔換行、掃描解析、條款讀取端。
  - strict_utf8 這個新例外,〈回退〉兩段都沒列;「只有兩處」也跟「三處」對不上。
- 證據:程式確實如修補所述。`scripts/lumos:30153-30161` 的 `except UnicodeDecodeError`,只對 `strict_utf8` 為真的語言(C#)接住並記 `drifted`,其他語言照舊往外丟。
- 歸因:有證據的修復回歸。原句「唯一的共用改動是寫檔」本來就不全,修補把它改成「兩處」,仍不全。
severity: minor
- blocking: 否

**5. 測試輔助字樣的措辭是「整段」,實作是「點分段」(措辭精度)**

- 引句:「或整段等於常見的測試輔助字樣 `Testing`、`TestUtilities`」
- 問題:實作 `_cs_choice_test_name` 對 `.` 切開後的子分段比對,不是對整個路徑段比。
- 實測:`src/Testing.Core/X.cs` 回 True,`src/Testing/Real/Prod.cs` 回 True。
- 文件寫的範例都對:`MyApp.TestUtilities/Fakes.cs`、`src/Shop/Testing/Fake.cs`、`MyApp.Testimonials/X.cs`(不算)。
- 「整段」會讓人以為 `Testing.Core` 不算。
- 證據:`scripts/lumos:84258-84267`。
- 歸因:有證據的原有漏查(r1 加字樣時就如此),只是這輪重寫文字沒說清。
severity: minor
- blocking: 否

## 三問

**① 原問題的修復效果(repair)**

| claim | input | expected | before | after | 歸因 |
|---|---|---|---|---|---|
| GC 上限 | 選擇點 C# 跑法的 `run_env` | 含 `DOTNET_GCHeapHardLimit=100000000` | `scripts/lumos` 出現 0 次 | 出現 3 次;`t_cs_choice_run_env` 48 passed | 有證據的修復 |
| S15 實測改寫 | .NET 9.0.117 小專案,環境 `VSTestLogger=trx`、`VSTestResultsDirectory=d`,指令另帶選項 | 新 S15 兩列為真 | 舊列寫 `--logger trx` 時 0 份結果檔,與補充 (b) 自相矛盾 | `--logger console`:0 份;`--results-directory`:0 份,檔跑到使用者資料夾;`--logger trx`:1 份 | 有證據的修復,新列與實測一致 |
| 誠實層字樣 | 宣告 C#、C# 未生效,改 `.java` | 只說「只看 Kotlin,」 | 未驗(沒另外跑修前版) | `t_cs_choice_honest_layer` 13 passed;`scripts/lumos:89633-89646` 的 `labels` 只在已生效時才加 C# | 未判定修前 |
| 測試改名 | 全 repo 找舊名 | 無殘留引用 | — | `t_cs_choice_guard_same_lang` 只留在 `.governance-log.jsonl` 與 `.canary-log.jsonl` 的歷史帳,`guard_same_lang_judge` 有定義、30 passed | 有證據 |
| 退版 grep 改掃整個圖譜 | `grep -rnE 'test:[^]]*\.[^]]*\]' docs/<專案>/` | 語法可用 | — | 手冊與計劃兩處一致 | 未判定實際輸出 |

- 補充:`--blame-hang-dump-type` 的引號、「每一個值都要是 none」兩條規則,文件(計劃範圍 3 ④、SKILL 第 4 條)與 `_choice_cs_cmd_problem`(`scripts/lumos:29889-29923`)逐項一致。
- 補充:G3 `t_cs_choice_fix5` 子集 16 passed。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立(preserve)**

- GC 上限:`scripts/lumos:29831` 在使用者環境已設 `DOTNET_GCHeapHardLimit` 時不蓋,其餘五個照舊以工具為準;測試涵蓋使用者值 `C0000000`,修後通過。
- 守衛不變量:`t_guard_kill_rc_precedence`(4 passed)與 `t_guard_kill_json_purity`(6 passed)在修後通過。
  - strict_utf8 的 `drifted` 走 rc2,與「drifted/abort/error→rc2」不衝突。
- 修前版本的 preserve 成功證據:未判定。
  - 原因:我沒有把修前版本整套跑起來對照,只確認了字串層面的差異。
  - 沒做真 dotnet 的大型方案跑,所以「一般 C# 專案加上限後照常編譯通過」沒驗。

**③ 新發現在修前與修後各是什麼結果**

- finding 1:修前 3 處舊數字,修後 2 處。
- finding 2:修前修後該列相同,但規則行為在修補後改變。
- finding 3:規則包家的筆記修前修後都沒提 Serilog、Write、CA-1。
- findings 4、5:本輪修補都沒有改變程式行為,只有文字。

## 固定席必答

- 合約行的 `⚠帶殘留 N 筆` 徽章:本範圍的節點沒有出現。
- 「這次新增的殘留」的算不出來段:我自己翻過 diff。
  - `governance/residual-index.json` 在 `46bc14c54` 與 `33024f98e` 兩端都不存在。
  - 範圍內 `docs/.governance-log.jsonl` 新增 48 行,種類為 lint-new、spec-gate、nodehome-check、anchor-approve、design-loop、delguard、note-shape、code-loop,沒有 `residual-ask`。
  - 所以沒有新殘留問答,沒有換編號或改字重問,也沒有第二個代理的問題。
- kotlin規則包:不影響。Kotlin 預設前綴與樣本副檔名維持預設,只新增選用參數。D 包只改型錄文字。
- guard-kill ★INVARIANT★ 兩條:不影響,rc 優先序與 JSON 純度測試在修後通過。
  - C# 讀不了 UTF-8 記 drifted 是 rc2,與合約同向。
  - 這是共用路徑的行為變化,已在 guard-kill 筆記揭露,也不違反「rc 優先序」。
- lumos-cli-read(search 不排除 stale):不影響。
- bound-tests-gate:不影響。
  - `.lumos/config.json` 只在跳過清單加了 `*.cs` 樣本。
  - 我沒看到變動動到「逐支真跑、紅/懸空/偽證據就擋」的邏輯。
- pitfalls-code-loop、測試假綠形態(還原翻紅釘)、lumos-cli-lifecycle(re-inject)、design-loop(.patch 當審材會 FAIL):D 包是文件與簽名基準,不涉及。我沒有看到相反證據。
- 簽名基準:`governance/anchor-baseline.json` 的 `scripts/test_lumos.py` 值是 `2b46edd7…`,與 `git show 33024f98e:scripts/test_lumos.py` 的 sha256 相同。

## pitfalls manifest(4 條)

`scripts/lumos:28388`、`:28399`、`:31076`、`:83071` 四處全是 `with open(...)`,檔案 handle 都由 `with` 管理,全判誤報。

- `28388`:`_kill_src_read` 讀位元組。
- `28399`:`_kill_src_write` 寫位元組。
- `31076`:還原時寫回原始位元組。
- `83071`:`/proc/<pid>/statm` 讀取。

## 本案鏡頭其他核對結果

- 每個改到的檔都有家:
  - `Systems/guard-kill`、`test-guard`、`規格閘`、`csharp規則包` 都有 `about_code`。
  - Verification 節點的 REVISIT 是獨立一行。
  - 但 finding 3 的 PITFALL 放錯家。
- 帶日期的 REVISIT(`2026-12-20`、`2027-01-31`)都是獨立一行,格式為 `REVISIT:日期 一句`。
- C# 生效日常數 `_CHOICE_SINCE_CSHARP = "2026-12-07"`。
  - 文件沒有逐字寫這個日期,不存在不一致。
  - 常數與今天同日,而計劃要求「合併隔天」,所以範圍 8 的合併前核對尚未做。這是已排定的 REVISIT,不算新洞。
- `[test:]` 綁定名都存在且只有一個定義:`t_cs_choice_run_env`、`t_cs_choice_fix5_gc_heap_limit`、`t_cs_choice_fix5_serilog_arid_narrow`、`t_cs_choice_guard_same_lang_judge`、`t_cs_choice_honest_layer`、`t_cs_choice_scan_scope`。
- 預期值表尚無簽核紀錄,「第一次簽核」的說法為真。

## 未驗範圍

- 簽名基準 note 裡的「使用者原話:無人值守,你代簽」。我看不到原始對話,無法確認,依證據不足留作未判定。
- 預期值表 S15 兩條新列對應的測試實作(我只驗了 .NET 行為本身)。
- G1 到 G5 的行為案例,我只驗了 G3(兩版 ast-grep 對照)、G1(前後字串數量)與 G4 子集通過,G2 與 G5 沒有獨立驗兩版。

我已刪除自己的臨時目錄 `/tmp/lumos-seat-work/code-CSharp選擇點回指b/整合-sonnet`。

最高嚴重度:minor
