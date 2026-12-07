severity: major

審查範圍:逐節讀完 r1-snapshot.md 與 r1-preflight-fixes.md。我在臨時目錄用 ast-grep 0.51.2 跑了規則實驗,實驗目錄已刪。另外對主線 `scripts/lumos`、`stop-lint-hook.py`、`kotlin-android/check.py` 查證了函式與行為。

## Findings

**F1 空 catch 規則誤擋有指定型別或帶 `when` 的合法寫法,訊息又叫人這樣改**
severity: major
blocking: 是。照字面實作,接閘級會擋掉訊息自己建議的寫法,實作者會做出自相矛盾的閘。
引句:「改成記錄後重拋,或只接處理得了的例外型別」
- spec 位置:範圍 1、3 與附錄 A。`cs-empty-catch` 訊息寫的就是上面那句。規則本體只比區塊文字,不看 catch 的型別與篩選條件。
- 我實跑的結果:`catch (OperationCanceledException) { }` 命中。
- `catch (Exception e) when (e is IOException) { }` 命中。
- 同一條規則對 `catch (Exception) {\n // swallow\n }` 也命中,這是 spec 刻意的設計。
- 照訊息的第二條建議改成「只接具體型別」,空區塊仍命中,所以訊息指的出路其實被同一道閘堵死。
- 範圍 3 還把「帶 `when` 的空 catch 算命中」釘進測試(S4 第 4 例)。
- spec 的證據「樣本外 12 筆全真」沒說這 12 筆是不是都接一般 `Exception`。型別限定的空 catch 在 .NET 裡有慣用法,例如取消例外、Dispose 路徑的已釋放例外。
- 影響:接閘 A 案會把這些誤擋成新增告警,逃生門只有逐條 `lint-waive`。
- 修法:規則限定成「catch 沒有型別、型別是 `Exception`、或 `System.Exception`」,或把訊息的第二個出路拿掉。

**F2 S4 預期值綁在還沒寫出來的正規式上**
severity: minor
blocking: 否。S4 已寫明「照建議裁定時才做」,而且是 `[test:]` 條款,不會誤放行。
引句:「`cs-empty-catch` 的正規式把區塊註解那段改成吃得下連續星號,補上 P6 的漏報」
- spec 位置:範圍 3、預期值表 S4。
- 附錄 A 現行正規式 `/\*([^*]|\*[^/])*\*/` 對 `/* a **/` 與 `/***/` 都不命中,我實跑確認。星號收尾的區塊註解是一整類寫法,不只 P6 那一例。
- 實跑時 `/* a * b */`、`/* x */ /* y */` 命中,屬已涵蓋。
- spec 的修法是「吃得下連續星號」,但新正規式沒寫、預期值是「推定」。
- 建議 S4 的壞例至少放 `/***/`、`/* a **/`、`/** x **/` 三形,免得修一個、漏同族。
- 另外,catch 區塊內放 `#if`/`#endif` 時不命中,這是漏報,spec 沒提。

**F3 S5 的「其餘 async void 應命中」與規則實際行為不符**
severity: minor
blocking: 否。規則在停放級,不接閘。
引句:「當方法是 `async void` 且帶 `override` 或事件簽章時,`cs-async-void` 應 不命中;其餘 `async void` 應 命中。」
- spec 位置:S5、附錄 A 的 `cs-async-void`。規則只認 `method_declaration`。
- 我實跑:`void N() { async void Local() { } }` 的區域函式不命中。S18 明寫要涵蓋 `local_function_statement`,兩條規則的口徑不一致。
- 參數文字含 `sender` 的方法一律被排除,例如 `async void Q(string sender)` 不命中。
- 自訂事件委派如 `Handle(MyEvent e)` 反而命中,是誤報。
- `async void M(CancellationToken ct)` 與 `[Fact] async void T1()` 命中,合乎預期。
- 建議 S5 的字面改成「方法宣告形式的 async void」,並把這三個邊界各釘一例。

**F4 技能文件宣稱「測試路徑預設不掃」,但 C# 慣用目錄會被掃**
severity: minor
blocking: 否。spec 〈實務隱患〉已承認 `Shop.Tests/` 會被掃,只是範圍 5 要寫進技能檔的字面沒帶這個例外。
引句:「但 `Shop.Tests/` 這種 C# 慣用資料夾名不算測試路徑,會被掃(主線技能檔寫明)。」
- 佐證:`_PITFALL_DIFF_TEST_PAT` 只認 `test_` 開頭、`_test.`、`.spec.`、`.test.`、名為 `test` 或 `tests` 的目錄與 `__tests__`。
- 不被認的 C# 慣用名:`FooTests.cs`、`Shop.Tests/`。
- 接閘級的空 catch 因此會在這類測試碼上擋人。範圍 5 寫入技能檔的「測試路徑預設不掃」要附上這個限制。

## 逐項核對:已讀,無 finding

- **回合結束接法(範圍 4)**:`_lint_wt_allow` 與 `_lint_wt_cfg_inside` 只驗 `ast-grep scan`、單一 `--config` 與 `configs/ast-grep/` 底下的真實路徑,`cs` 命令照樣能過。
- **宣告檔狀態**:宣告檔必須在 HEAD 且乾淨才自動執行,與 spec「沒提交或有改動的那一回合不檢查」相符。
- **`_prefiltered`**:只看 `lint.json` 有沒有 `ast-grep` 字樣,不影響 `cs` 鍵。
- **上限與樣本排除**:`_LINT_WT_MAX_FILES = 50` 是在 `_stack_changed_ok` 過濾後才算 `touched`,與 S9 一致。`_RULEPACK_SAMPLE_RE` 已由語言表衍生並含 `.cs`,spec 的排除說法正確。
- **零命中輸出**:ast-grep 0 命中時輸出空 `results` 的合法 SARIF(我實跑確認),不會誤落到 `env-unavailable`。
- **設定檔不存在或沒裝 ast-grep**:`_lint_run_and_parse` 讀到空輸出回 `([], False)`,`_lint_new_classify` 判 `env-unavailable` 自動放行,與〈相容〉一節一致。
- **型錄檔(S16)**:對既有 `checks-catalog.md` 追加〈告警型錄〉節後,`check.py --choice-pack` 仍是「問題 0 個」,spec「加節後第 2 層自檢仍通過」成立。
- **訊息長度(S20)**:`_lint_sarif_text` 截 120 字,`MSG_MAX = 120` 存在於 `kotlin-android/check.py`。SGC-1、2、3 的訊息長度我重算是 58、57、61,與 spec 相符。
- **「新增」判定指紋**:用「規則+檔名+整行正規化文字(保留縮排)」並算次數,所以同檔複製出第二個同樣的空 catch 會被抓到。同一行內有別的程式碼(如 `try { Work(); } catch { }`)時,改那一行別處會讓舊 catch 變成「新增」。這是閘的既有取捨,spec 沒有新增這個風險。

## 圖譜鏡頭(計劃牽連節點)

- **`Systems/回合結束寫法檢查`**:鉤子與白名單不改,不影響它宣稱的行為。
- **`Systems/kotlin規則包`**:計劃只更新一行過時描述,不影響。C# 的 `check.py` 獨立,不碰 Kotlin 的 `check.py`。
- **`Systems/test-guard`**:計劃不收測試防竄改規則,不影響。
- **`Systems/lumos-cli-lifecycle`(INVARIANT:re-inject)與 `Systems/測試假綠形態`**:計劃沒動 `merge-claude-settings.py`,不影響。
- **`Systems/pitfalls-code-loop`**:不動白名單,不影響。

## 風險類(守衛面:會不會多擋或漏擋)

- **多擋**:見 F1。型別限定與帶 `when` 的空 catch 會被接閘擋。
- **漏擋**:見 F2、F3。星號收尾註解、`#if` 區塊與區域函式 async void 都漏。
- **併發、資源釋放、回滾**:無。鉤子與白名單不動,spec 的回退節與我讀碼的結論一致。
- **效能**:無新風險。每回合最多 50 支檔,實測 1.8 到 3 秒。

最嚴重 severity:major。blocking 共 1 條(F1),其餘 3 條為 minor、blocking:否。
