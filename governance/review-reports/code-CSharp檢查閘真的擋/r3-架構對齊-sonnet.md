severity: minor

我只做了架構對齊的判斷,沒有改 `/Users/enzo/harness/lumos-csharp-port` 裡的任何檔,也沒建臨時目錄,所以沒有東西要刪。

## 1. 分層與依賴方向:對齊
- 新碼 `_lint_show_item`、`_lint_sarif_text`、`_lint_tree_prefixes` 都放在 `scripts/lumos` 的新增告警閘區段(約 44921–44929、46448–46470)。
- 它們是葉子函式。呼叫端是 `_lint_new_cli_items`(44899)、`_lint_sarif_claims`(46479)、`_lint_sarif_locless`、`_cl_say_lint_block`(88806)和 `_cl_say_lint_tq`(88841),都是同層既有的呼叫方向。
- 輸出消毒仍然回到既有的 `_kill_esc`(27838),沒有跨層直呼。
- `_lint_project_cross(live, res)` 簽名縮短後,唯一呼叫端 `_lint_project_settle`(同區段)已一併改好。

## 2. 命名與錯誤處理:對齊
- `_lint_*` 前綴、「收成共用一份」的寫法和 `_lint_show` 一致。
- `_LINT_TREE_PREFIX_CACHE` 是模組層快取字典,專案裡已有同形做法:`_ANCHOR_MAP_CACHE` 在 `scripts/lumos:7130`,`_SECTT_CACHE` 在 `scripts/lumos:7355`。
- 錯誤處理方向沒變:整專案宣告檔讀不了時記環境類,不放行也不丟例外,跟 `_lint_deps_load` 的 `dep_err` 同一套。

## 3. 第二種做法
修補其實消除了兩處重複:
- 兩段「取 SARIF 訊息文字」收成 `_lint_sarif_text`。
- 兩處列印新增清單收成 `_lint_show_item`。

消毒用的仍是既有的 `_lint_show`(它包 `_kill_esc(wide=True, hidden=True)`),沒有自創消毒函式。

只有一處不對齊:

### a1 warn 模式的新增告警清單仍走舊寫法,沒經過 `_lint_show_item`
severity: minor
blocking: 否

引句:「print(f"  提醒:{_c.get('file')}:{_c.get('line')} [{_c.get('rule')}] {_c.get('message', '')}")」

file: `scripts/lumos:88939`,同一寫法還出現在 `scripts/lumos:88947`(`_cl_say_lint_guard_notes`)

- **失敗場景**:修補說明寫「新增清單的列印收成 `_lint_show_item`」。warn 模式的新增告警(88939)和空樹作弊候選(88947)這兩處還是自己拼字串,不消毒。
  - 輸入:檢查工具報告的訊息含 ESC 或 U+202E。
  - 結果:`_cl_say_lint_guard_notes` 把它原樣印出。同一條告警在擋下路徑會被消毒,在 warn 路徑不會。
- **重現**:我載入 `scripts/lumos`,對 `{"message":"bad\x1b[31m中文\u202e"}` 兩條路各跑一次。
  - `_lint_show_item` 的輸出:`'  - a.cs:1 [X] bad\\u001b[31m中文\\u202e'`,控制字元已換成看得見的寫法,中文完好。
  - `_cl_say_lint_guard_notes({"status":"warn","new":[c]})` 的輸出:`'  提醒:a.cs:1 [X] bad\x1b[31m中文\u202e\n'`,控制字元原樣輸出。
- **歸因**:有證據的原有漏查,不是修補回歸。修前版本 `dde928c4:scripts/lumos` 第 88923、88931 行是同樣的寫法,兩版輸出相同。
- **補充**:這兩行是「提醒:」開頭,有 pre-push 轉印規則的約束(88931 的註解提到),改法要保留前綴,例如 `_lint_show(f"  提醒:…")`。

## 三問的結論

1. **原問題的修復效果行為證據**:架構面我只驗了共用函式。
   - `_lint_show_item` 消毒後,中文與正常路徑原樣保留,只換控制字元。證據是上面的重現,input 為 `bad\x1b[31m中文\u202e`,after 為 `bad\\u001b[31m中文\\u202e`。
   - 統一規則會不會誤抵或誤算新增,屬於正確性席的範圍,我沒有驗,標未判定。
2. **正常、錯誤與相鄰呼叫路徑是否仍成立**:
   - 檔案命令那條路(`locless=False`)呼叫 `_lint_sarif_text(r, None)`,不剝路徑,只截 120 字。這跟修前的行為在讀碼上一致:1.0 版的訊息一樣是「字串或 `{text}`」,2.1 版也是。我沒另外跑兩版對照。
   - 一個細節:修前 1.0 版遇到 `message` 不是字串也不是 dict 時,`(msg or {}).get` 會丟 AttributeError。這個例外 `except (KeyError, IndexError)` 接不到,修後的 `_lint_sarif_text` 改成不丟例外。這是容錯變寬,不是行為倒退。
3. **新發現同案例修前修後**:只有 a1,兩版結果相同,屬原有漏查。

未驗範圍:統一規則在身分對不上或碰巧相同時的行為、改名對照、整專案命令的實際執行。

不對齊共 1 條,其中 major 0 條。
