severity: minor

我主審的是文件與筆記那一包。範圍內沒有 major 以上的問題,只有兩條 minor。

先說鎖檔:`.json.warming` 在我查的時候已經不存在,我沒做任何刪除。

## 發現

### i1 csharp-idioms 說測試檔的編譯錯誤照算,但只改測試檔時整專案建置根本不跑
severity: minor
blocking: 否
引句:「**測試檔預設不掃**:測試路徑底下的檔,告警不算新增(連帶的編譯錯誤照算)。」
file: `/Users/enzo/harness/lumos-csharp-port/skills/csharp-idioms/SKILL.md:139`(程式端在 `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:47555` 與 `:47598` 一帶的 `_lint_new_project_targets`)
- 失敗場景:C# 專案只在 `tests/T.cs` 改一行。測試檔被濾掉,而且沒有刪檔,所以沒有任何整專案命令被觸發。
- 我在暫存 repo 用假建置工具重現,輸出是「這次沒有檢查,是刻意的:這次改動沒有要掃的程式碼檔或依賴宣告檔(狀態 no-files)」。
- 連帶編譯錯誤只在「同一次推送還有別的 .cs 被掃」或「有刪檔」時才會比,文件讀起來像是無條件成立。
- 同一節「只改專案檔…沒改也沒刪任何 `.cs`:這次推送不跑建置」也沒提到「只改了測試 .cs」是另一種不跑建置的情形。
- 這是計劃明寫的行為。問題是文件的措辭容易讓人以為測試檔的編譯錯誤一定會被擋。

### i2 「測試路徑」沒定義,實際的認法跟 C# 慣例不同
severity: minor
blocking: 否
引句:「**測試檔預設不掃**:測試路徑底下的檔,告警不算新增」
file: `/Users/enzo/harness/lumos-csharp-port/skills/csharp-idioms/SKILL.md:139`,實際判法在 `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:44077`(`_PITFALL_DIFF_TEST_PAT`)
- 這個樣式只認 `test_` 開頭、`_test.`、`.spec.`、`.test.`、`tests/` 與 `test/` 資料夾、`__tests__/`。
- C# 慣例的 `Shop.Tests/`、`Shop.UnitTests/` 資料夾、`FooTests.cs` 檔名都不符合,會被當正式碼掃。
- 我在暫存 repo 驗了 `Shop.Tests/U.cs`:它沒被當測試檔濾掉,進了涵蓋核對(假建置沒列它,所以判「沒檢查到」)。
- 計劃檔 `/Users/enzo/harness/lumos-csharp-port/docs/lumos-toolchain-knowledge/Projects/CSharp檢查閘真的擋_計劃.md:135` 已寫明「`Foo.Tests/` 照舊當正式碼掃(偏嚴)」,但面向使用者的文件沒有帶這句。
- 照文件做的人會以為測試專案已排除。實際上它們被掃,測試專案裡的既有告警在調嚴規則時會被算成新增。方向是偏嚴,不會漏放,所以只算 minor。

## 逐項核對

**pitfalls manifest**:4 條都是 pitfalls-builtin 的資源題,問 `open(` 有沒有 with。對應 `scripts/lumos` 的 46827、47660、47708、70533 四處,全是 `with open(...)`。四條都是誤報。

**固定席圖譜節點**:這次沒附。
- 我改查四篇 Systems 筆記(`guard-kill`、`lint-declaration-health`、`pitfalls-code-loop`、`pitfalls-lint-adapter`)新增的 WHY 與 PITFALL 行,對照 `scripts/lumos`。
- 逐條對得上的有:整專案宣告檔有任何格式問題就整支不跑、涵蓋核對、連帶錯誤不限沒改的檔、已抑制與 note 級只在整專案路徑分出來、`dotnet-sarif` 的各種失敗離開碼。
- 筆記宣稱的 test 名都在計劃的條款裡有對應。

**計劃條款與預期值表**
- S1 到 S13 的行為我讀了程式本體。涵蓋核對、預算、中斷處理、轉接指令(對應 S3、S4、S5、S7)沒看到跟計劃衝突的地方。
- 作者自報的兩處比計劃嚴或寬(宣告檔有格式問題就整支不跑、連帶錯誤涵蓋所有沒掃的檔),WHY 行都如實寫了。
- 「52 道裡 1 道等價」那條,我沒有另外跑改壞實驗。
- S11 的 grep 預期我實測符合:csharp-idioms、command-reference、linter精選目錄都含 `lint-project.json`;06 手冊有 `uncovered`;`skills/lumos-code-loop/SKILL.md` 有「沒被報告涵蓋」;csharp-idioms 的 `dotnet build -p:ErrorLog` 為 0 筆。

**文件對程式**
- 範本命令、`--project` 與 `--out-dir` 必填、`-- -c Release` 轉交:我用 argparse 實測,`--` 之後的參數會原樣轉給 dotnet。
- N2 與 N3 的觸發條件:`scripts/lumos:45784` 到 `45803` 的行為跟文件一致。
- `lint-check` 兩支宣告檔都驗、冒煙不跑整專案命令:與計劃 S1 一致。
- `lint-project.json` 與 `lint.json` 同時宣告 `cs`,且 `lint.json` 那條命令失敗時,我用假工具跑過。結果沒有誤擋,乾淨與有新增的情形都判對,所以沒有發現會讓人做錯的地方。這個實驗用的是假建置,不是真的 dotnet。

**驗證紀錄**:`Verification/2026-12-05_CSharp檢查閘實機驗收.md` 的「天花板」一節如實寫了沒驗連帶錯誤、已抑制告警、沒被涵蓋的檔,也寫了推送掛鉤讀的是專案內附的舊版工具。結果沒有超出它實際驗的範圍。`lumos lint` 對它回 0 問題。

**其他**:`INDEX.md` 有幾行無關的措辭改動(「想知道」改「看」之類),沒有造成不一致,不算問題。
