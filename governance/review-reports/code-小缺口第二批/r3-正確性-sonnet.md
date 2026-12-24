severity: major

修補鏡頭的結論:五個原症狀的直接案例大多修好了,但修補帶出新的放行與誤擋。下面每個案例都在修前 `5efcdc6b9` 與修後 `9605df01d` 兩個版本實跑過。

實跑做法(下面各條的 repro 共用):
- 每例各建一個臨時 git repo。
- 計劃含「送出」(風險高),條款是 `- [S1] 當送出表單,系統應存檔 [test:<名>] [keeps]`。
- 兩版各跑 `python3.14 -B <版本>/scripts/lumos --vault <repo>/docs/x-knowledge spec-gate Projects/甲_計劃 --no-run`。
- 三個生效日變數 `LUMOS_HIGH_RISK_EVIDENCE_SINCE`、`LUMOS_PLAN_SOURCES_SINCE`、`LUMOS_SCOPE_COVER_SINCE` 設 9999-12-31,同測試總檔的做法。沒有用任何 `LUMOS_SKIP_` 開頭的變數。

## F1 — 字串標題型測試名含引號時,還沒寫過的新測試被當成沒驗而放行
severity: major
blocking: 是
引句:「return not _test_in_own_worktree(rr, plat, name)」
依據: repro: playwright 專案,計劃前只有 `test('old one')`,計劃提交後加 `test('don\'t crash')`,條款 `[test:don't crash] [keeps]`,跑 spec-gate
```
[before] rc=1 既有行為: ✗ — …測試在計劃建立前的提交樹裡不存在:S1 don't crash
[after]  rc=0 既有行為: 這幾條沒驗——測試的程式不在這個 repo 的版控裡(…):S1 don't crash
```
file: `scripts/lumos:16865`

- **原因**:測試索引收的是還原跳脫後的名字 `don't crash`。`_test_in_own_worktree` 用 `git grep -F` 找原字,原始碼裡寫的是 `don\'t`,所以找不到。
- **後果**:程式把它當成「不在這個 repo」,只講沒驗。
- **同檔已有處理**:`_test_in_tree` 對引號跳脫另外組了多個 pattern,新函式沒有沿用。
- **違反**:S3(新測試標 keeps 要擋)。印出的理由(子模組、別的 repo、被忽略)也是錯的。
- **歸因**:有證據的修復回歸(修前 rc1、修後 rc0)。

## F2 — 平台根是整個 repo、子模組沒 init 時,早就在子模組裡的測試被擋,還叫人拿掉 keeps
severity: major
blocking: 是
引句:「return not any(Path(plat.get("root") or rr).iterdir())」
依據: repro: 單平台(根為 `.`),`git submodule add <lib> lib`(lib 裡有 `t_old`),提交後寫計劃並提交,再跑 `git submodule deinit -f lib`,跑 spec-gate
```
(已 init)  before rc=0 沒驗      after rc=0 沒驗
(沒 init)  before rc=0 沒驗      after rc=1 ✗ …測試在計劃建立前的提交樹裡不存在:S1 t_old。…改法:把 [keeps] 拿掉…
```
file: `scripts/lumos:16867`

- **原因**:磁碟索引掃不到 `t_old` 之後,只看平台根是不是空的。根是整個 repo,一定不空,於是判成「還沒寫的新測試」。子模組自己的資料夾是空的,程式沒有看。
- **違反**:S4 寫明「那三種的資料夾沒抓下來」不因這條被擋。S3、S4 的範圍也要求不叫人拿掉標記。
- **計劃內部不一致**:做法段寫的是「那個平台的資料夾不在或是空的」,比 S4 與預期值表窄。
- **測試缺口**:新測試的 ⑨ 只涵蓋平台根等於子模組或隔壁 repo 的情形。
- **歸因**:有證據的修復回歸(修前靠子模組清單放行)。

## F3 — C# 只拿方法段找全樹,同名的舊方法讓新測試通過 keeps
severity: major
blocking: 是
引句:「return {cid: [(pl, _test_ref_hit(m, pl, methods_for) or m) for pl, m in rs] for cid, rs in refs.items()}」
依據: repro: 舊版只有 `PaymentTests.Rejects_negative`,計劃提交後新增 `RefundTests.Rejects_negative`,條款 `[test:RefundTests.Rejects_negative] [keeps]`
```
[before] rc=1 既有行為: ✗ — …不存在:S1 RefundTests.Rejects_negative
[after]  rc=0 (沒有任何「既有行為」行)
```
file: `scripts/lumos:18131`

- **原因**:類別名整個丟掉,拿 `Rejects_negative` 對舊版整棵樹做整字搜尋。
- **同樣會中的情形**:產品碼有 `Submit()`、新測試叫 `OrderTests.Submit`,實跑同樣由 rc1 變 rc0。
- **實際機率**:不同 Tests 類別用同樣的方法名,在 C# 很常見。
- **影響範圍**:風險低的 `_spec_gate_twoway_gate` 也改吃 `seek`,走同一套比法(這一路是讀碼判斷,沒另外跑)。
- **違反**:S3。`t_spec_gate_keeps_cs_dotted` 只用全樹唯一的方法名,抓不到這種情形。
- **歸因**:有證據的修復回歸。修前一律擋,雖然擋的理由是錯的。

## F4 — 放在頂層 docs/ 或 governance/ 的新測試被當成沒驗而放行
severity: minor
blocking: 否
引句:「_spec += [":(exclude)docs/**", ":(exclude)governance/**"]」
依據: repro: 計劃提交後新增 `governance/test_g.py`,內有 `def t_brandnew()`
```
[before] rc=1 ✗ …不存在:S1 t_brandnew
[after]  rc=0 沒驗——測試的程式不在這個 repo 的版控裡(…)
```
file: `scripts/lumos:100446`

磁碟索引掃得到這支測試,`_test_in_own_worktree` 借用的 pathspec 卻排除了這兩個目錄,印出的原因也不符。這種放法少見,所以列 minor。歸因:有證據的修復回歸。

## F5 — 最外層是各包總表、席上多列一份參考檔時,原本擋得到的只給一包現在放行
severity: minor
blocking: 否
引句:「mats = list((mine if mine and mine.keys() <= shared.keys() else {**mine, **shared}).values())」
依據: repro: 快照 2000 行;最外層 `materials=[code(300), rest(1700)]`;該席 `materials=[code, ref.md(40)]`;兩版各呼叫 `_scope_lines_dispatch_block(…, "s", 2000)`
```
before True(擋)
after  False(放行)
```
file: `scripts/lumos:28883`

席上有一份不在總表裡,總表就整個併進這一席,另一包也算成有給它。這種形狀本身有歧義,而這道檢查的原則是只在確定時擋,所以列 minor。歸因:有證據的修復回歸。

## 三問
1. **原問題的修復有何行為證據**:
   - `-k t_spec_gate` 696 過、0 紅;`-k t_canary_scope_lines` 49 過、0 紅,裡面有 ①至⑤ 各自的案例。
   - ① 警告行、④ 參考檔重列:有對應案例且通過。
   - ② 子模組、③ 內層 repo:案例通過,但 ② 的沒 init 變形壞了(F2)。
   - ⑤ C#:早就有的會放行,但新測試有漏洞(F3)。
2. **相鄰呼叫路徑是否仍成立**:
   - 不完全成立,見 F1 至 F5。
   - `_NsTrJudge` 把兩個輔助函式內聯回去,我讀碼比對邏輯等價。`-k note_shape` 跑太久,我中途停掉了,**沒有測試結果**。
   - `_test_in_tree` 抽出 `_test_pathspec`,讀碼行為不變。
3. **同一案例修前、修後**:各條 repro 已列出。

歸因查證用 `git clone --shared` 兩份,分別 checkout `5efcdc6b9` 與 `9605df01d`。

## 舊帳抽驗
對 `governance/review-reports/` 所有讀得到快照行數的派工單,逐席實跑兩版 `_scope_lines_dispatch_block`,n 填整份行數:共 7401 次,兩版結果沒有任何差異(各擋 1061 次)。這只代表兩版一致,不代表那 1061 次都擋得對;逐筆對錯我沒有查。

## 證據包
誤報: Ee270e0384dea 理由:`scripts/lumos:28850` 附近的 `_newline_count` 用 `with open` 讀檔,例外路徑也會關閉。

## 固定席節點
- **guard-kill、lumos-cli-read、lumos-cli-lifecycle、bound-tests-gate**:這次修補沒動 guard kill、search、re-inject、code-loop check 的路徑,不影響。
- **design-loop**:處置閘沒動,不影響。
- **kotlin規則包**:修補差異沒有 `check.py`,不影響。
- **pitfalls-code-loop、loop-convergence-recording**:只有記帳前的行數核對變寬(F5),記帳格式與收斂判定沒動。
- **只列名的其餘節點**:沒有逐篇讀。

## 新增殘留
治理帳在本次範圍新增 28 行,`residual-ask` 列 0 筆;`governance/residual-index.json` 沒有改動。所以沒有殘留問答被換編號或改字重問,也沒有第二代理需要核。

## 其他
- 被審目錄我只讀,實驗都在自己的臨時目錄,已用指定的字面指令刪除。
- 收尾時看到被審工作樹的 `docs/.governance-log.jsonl` 是已修改狀態。我跑的指令沒有對該目錄寫入的用途,但沒有另外查是誰改的。

總結:最高等級為 major(F1、F2、F3)。
