severity: minor

我從邊界輸入這一席審完整份 spec 和預掃對照檔,結果是沒有 blocker 或 major,只有 5 條 minor。實驗在臨時目錄用 ast-grep 0.51.2 自建小規則包跑,用的正是附錄 A 的三條規則正規式。實驗目錄已用字面指令刪掉,沒動 repo。

## Finding 1:空 catch 的「空」認定有四種邊界沒寫進 S4,實作者要自己猜
severity: minor
blocking: 否。不改也不會做出壞系統,三種都是漏報(少擋),不會冤枉人。
- 範圍:S4、附錄 A 的 `cs-empty-catch` 正規式、要人裁第 3 項。
- 引句:「當 catch 區塊含任何語句時,`cs-empty-catch` 應 不命中;當區塊只有空白或註解時 應 命中」
- 佐證:附錄 A 的規則實測,結果如下。

| 輸入 | 結果 |
|---|---|
| `catch (Exception) { ; }` | 不命中。只有 `;` 算不算「語句」,S4 沒說。 |
| `catch (Exception) { {} }`(巢狀空區塊) | 不命中。 |
| `catch (Exception) { #if DEBUG … #endif }`(未編譯的分支是空的) | 不命中。spec 完全沒提 `#if`。 |
| `/** doc **/`、`/* a **/` | 不命中,就是要人裁第 3 項那個已知漏報。 |

- `/* a ** b */`、`/* a * b */`、`/* a / b */`、`// x */`、`///` 都正確命中。
- 預期值表 S4 只列 `catch {}`、`(Exception) { /* 忽略 */ }`、`/* a **/`、`when`。要人裁第 3 項「修正規式」的新正規式沒寫,S4 的預期又寫「以連續星號結尾的區塊註解 應 命中」。
- 建議:S4 預期值表補三列已知漏(`;`、巢狀、`#if`),釘成 `known-miss-` 或明寫不處理;S4 的措辭改成「只有空白、註解」。
- 巢狀 try 實測正常:外層 catch 有語句就不命中,內層空 catch 單獨命中一次。
- `when` 篩選、`catch {}`、`catch (Exception) {}`、有註解的 catch 都命中,跟 spec 一致。
- 效能沒問題:20 萬個 `x*` 的區塊註解加 10 萬行 `//` 註解,0.05 秒掃完。

## Finding 2:`cs-task-result` 的訊息說「同步等 Task」,實際只抓 `.Result`
severity: minor
blocking: 否。這條規則是停放級,不擋人。
- 範圍:附錄 A 的 SGC-3 訊息、REVISIT 2027-06-05。
- 引句:「[SGC-3]同步等 Task(.Result)可能死結或卡住執行緒池;改用 await(本規則只比名字,分不出同名屬性)」
- 佐證(實測):
  - 不命中:`t.GetAwaiter().GetResult()`、`t.Wait()`、`r?.Result`(條件存取)。
  - 命中但屬誤報:`this.Result`、`ActionResult.Result`、自家屬性 `int Result => 1` 的存取。
- 影響:訊息說「同步等」,但近親寫法抓不到;REVISIT 又寫分析器 VSTHRD002 涵蓋 `.Wait()` 與 `GetResult()`,兩邊範圍對不上。
- 建議:訊息或樣本註明只抓 `.Result`,或在 SGC-3 的 `known-miss-` 樣本記上 `GetResult()`、`Wait()`、`?.Result`。

## Finding 3:`cs-async-void` 的涵蓋範圍比 S5 字面窄
severity: minor
blocking: 否。同樣是停放級。
- 範圍:S5、附錄 A 的 SGC-2。
- 引句:「當方法是 `async void` 且帶 `override` 或事件簽章時,`cs-async-void` 應 不命中;其餘 `async void` 應 命中。」
- 佐證(實測):
  - 漏報:`async void` 區域函式(`void L2() { async void Local() … }`)、`async () => {}`、`async delegate {}` 都不命中。規則 kind 是 `method_declaration`。
  - 誤報:`public async void Handler(Foo f, Bar b)`(自訂委派簽章的事件處理器)命中。
  - 漏報(`sender`):任何參數名叫 `sender` 的 async void 都被當事件處理器,例如 `async void M2(object sender)`。`senderName` 因為 `\b` 邊界會正確命中。
- 影響:S5 的「其餘 async void」讀起來包含區域函式與 lambda,實作者可能以為要全抓。
- 建議:S5 改成「`method_declaration` 形式的 async void」,把區域函式與 lambda 列入已知漏。

## Finding 4:`lint.json` 的 `cs` 壞法,spec 只測了「指到工具鏈外」一種
severity: minor
blocking: 否。
- 範圍:S7、S8、〈實務隱患〉的「沒檢查卻以為有檢查」。
- 佐證(file: `scripts/lumos:45138`、`scripts/lumos:45162`、`scripts/hooks/claude/stop-lint-hook.py:190`):
  - **`cs` 是空陣列。**
    - `_lint_stacks_for_diff` 是 `(config.get(ext) or [])`,空陣列直接當沒宣告,`.cs` 變成沒有命令。
    - 鉤子的 `_prefiltered` 只要檔案文字裡有 `ast-grep` 這幾個字就放行。同一份 `lint.json` 的 `kt` 鍵有 ast-grep、`cs: []` 時,回合結束靜默不查 C#。
    - 只有 `lint-check` 會報「命令列表為空」,回合結束不會提醒。
    - spec 的 S6 到 S10 沒有對應條款或測試。
  - **`--config` 指到 `sgconfig-unwired.yml` 或 `sgconfig-review.yml`。**
    - 實測 `_lint_wt_cfg_inside` 只比目錄,指到停放設定會放行,Finding 2、3 那些停放規則就在回合結束擋人。
    - 這是要人裁第 5 項已承認的,但 S7 只測「目錄外」,沒有測試釘住「目錄內任何設定都放行」這個現況,日後改白名單會無聲變動。
  - **相對路徑往上跳。**
    - `_lint_wt_allow` 只收絕對路徑或 `$HOME/` 開頭,相對路徑直接拒,`..` 靠 realpath 與 commonpath 擋住,沒有洞。
    - 這條 spec 說對了,只是 S7 的預期值表沒列「相對路徑」與「`$HOME/../` 往外跳」。
  - **宣告檔有改動未提交。**
    - `scripts/lumos:46180` 回 deliberate「宣告檔不乾淨」,spec 的說法正確。
    - 這個情形沒有對應的 S 條款或測試,只在摘要裡提一句。
- 建議:補兩條規格,分別是 `cs: []` 時回合結束的行為(靜默不查,是否接受),以及「指到目錄內其他設定檔」放行的現況釘一支測試。

## Finding 5:S14 的「翻紅釘」只留手動紀錄,對照「測試假綠形態」合約有缺口
severity: minor
blocking: 否。
- 範圍:S14 與預期值表 S14,對照節點 `Systems/測試假綠形態` 的 ★INVARIANT★。
- 引句:「它落地時會一開始就綠(釘既有行為),翻紅要靠拿掉那兩處的 `.cs`(見預期值表 S14)」
- 該 INVARIANT 的要求:修 bug 的還原翻紅釘必須配一條前置斷言,證明現場成立。
- 問題:S14 沒有任何自動斷言證明 `csharp/samples/` 底下的檔真的被 `_RULEPACK_SAMPLE_RE` 比對到。預期值表把翻紅證明寫成「落地時手動拿掉 `.cs` 各跑一次,記進 Verification」,這不是綁定測試。
- 建議:S14 的測試加一句正向斷言「`_RULEPACK_SAMPLE_RE.match` 命中 `configs/ast-grep/csharp/samples/bad/cs-empty-catch/EmptyCatch.cs`」,不要只靠手動翻紅。

## 逐項檢查後無 finding
- **訊息 120 與 121 字(含中文、全形)。**
  - 實測:一條 `[SGC-9]` 加 113 個「全」共 120 字的訊息,ast-grep 的 SARIF `message.text` 長度是 120,沒有被截,也沒有附加內容。
  - `_lint_sarif_text` 的 `text[:120]` 與 S20 的 `len` 都是以 Python 碼點計算,兩邊一致。
  - 訊息超過 120 字會被截尾是 spec 已寫明的現象,S20 的守衛成立。
- **樣本或規則目錄名含空白、中文。**
  - 實測:`r 中文/sgconfig.yml` 照常載入規則並命中(11 筆)。
  - `_RULEPACK_SAMPLE_RE` 的 `[^/]+` 不挑字元。
- **規則目錄不存在、空目錄。**
  - 目錄不存在:ast-grep rc 6、stdout 空,spec 說對了。
  - 目錄在但只有 `.gitkeep`:回 `[]`、rc 0,S15 的預期成立。
- **`#if`、部分類別、檔案範圍 namespace、超長檔、運算式本體。**
  - 全部解析正常。
  - 運算式本體的 `async void E1() => await …` 命中,`#if DEBUG` 包住的 `async void` 仍會命中。
- **測試路徑判斷。**
  - `_PITFALL_DIFF_TEST_PAT` 的 `(?:^|/)tests?/` 對 `Shop.Tests/` 不命中,跟 spec 說的「會被掃」一致。
  - `Test/`、`Tests/` 資料夾與 `*_test.cs` 會被排除。

## 圖譜鏡頭(計劃牽連的節點)
- `Systems/回合結束寫法檢查`:計劃不改鉤子與白名單。實測鉤子的 `_prefiltered` 與 `_lint_wt_allow` 行為跟計劃宣稱一致,不影響。
- `Systems/kotlin規則包`:只改它講樣本排除那一行的文字,不影響其行為與合約。
- `Systems/test-guard`:10 條防竄改規則不收,沒牴觸;SGC-4 那條歸要人裁第 6 項,不在這一席範圍。
- `Systems/hook逾時預算`、`Issues/hook卸載殘留註冊`、`Systems/lumos-cli-lifecycle`(★INVARIANT★ re-inject)、`Systems/pitfalls-code-loop`:計劃不碰 `merge-claude-settings.py` 與鉤子本體,不影響。
- `Systems/測試假綠形態`(★INVARIANT★):見 Finding 5,S14 的翻紅釘缺前置斷言,影響程度為 minor。

## 風險類
- **守衛面(多擋或漏擋):**
  - 漏報的有 Finding 1 的四種空 catch 形狀、Finding 2 的 `GetResult()`、`Wait()`、`?.Result`,以及 Finding 3 的區域函式與 lambda。
  - 可能多擋的是 `cs: []` 以外的宣告指到停放設定,會讓停放規則在回合結束擋人(Finding 4)。
  - 接閘級只有 `cs-empty-catch`,它的誤報方向只有「`when` 篩選、只有註解」這種 spec 已說明的刻意擋法,沒找到會冤枉人的輸入。
- **併發:**無。已排除,在使用範圍外。
- **效能與資源:**大檔(20 萬個 `*`、10 萬行註解)0.05 秒,50 支檔上限已存在,無新問題。
- **回滾:**無。刪目錄與消費專案先刪宣告的順序,跟 rc 6 靜默放行的實測相符。

最嚴重 severity 是 minor,blocking 共 0 條。
