severity: major

### F1 帳本寫入時被截成 120 字，「前 20 支的檔:行」實際留不住
severity: major
blocking: 是
引句:「out["events"].append(("guard-hint", _lint_new_hint_note(out["guard_hints"])))     # 回頭條件數這個、從這裡抽樣(計劃 RETIRE-IF 第 3 件)」
依據: repro: 臨時 repo 提交一支 C# 測試檔 `tests/Contoso.Orders.Api.Tests/Services/OrderPricingServiceTests.cs`，裡面 6 支只檢查有值的新測試；跑 `_codeloop_guard_verdict` 後讀 `docs/.governance-log.jsonl`
```
判定裡的: ['6 支:tests/…/OrderPricingServiceTests.cs:5、…:11、…:17、…:23、…:29、…:35']   (完整 6 筆;此處人工縮寫路徑)
帳裡的(.governance-log.jsonl): '6 支:tests/Contoso.Orders.Api.Tests/Services/OrderPricingServiceTests.cs:5、tests/Contoso.Orders.Api.Tests/Services/OrderP' 120
```
歸因:有證據的整合造成。修前 `11670ed24` 的內容是「N 支」，沒有可被截掉的資訊；修後 `a3f051dee` 改成清單，但沒改寫帳那一層的 `str(_note)[:120]`（`scripts/lumos:109502`）。

1. **輸入**：一般長度的測試檔路徑，只要 2 支以上。
2. **走到哪**：判定裡的字串是完整的，寫帳那一層再切成前 120 字。
3. **壞在哪**：
   - 6 支只剩 1 支完整，第 2 支的路徑斷在一半，「另 N 支」的尾巴也會被切掉。
   - 切點落在行號中間時，例如 `:42` 只剩 `:4`，帳上會指到錯的行。這一點是從切字方式推得，沒有另外重現。
4. **影響**：計劃的撤除條件要求「照帳上的檔與行抽 10 支」，現在抽不出來。計劃寫的「帳(幾支、前 20 支的檔與行)」跟實際不符。
5. **測試為何沒抓到**：`t_tq_guard_presence_only_hint` 只看切字之前的 `lv["events"]`，而且只有 1 支、路徑短。這支測試實跑 11 項全過。

### F2 任何 TypeError 都被說成設定檔形狀壞掉
severity: minor
blocking: 否
引句:「shape = "設定檔 .lumos/config.json 的形狀讀不懂(例:平台的 profile 要是一個字串);" if isinstance(e, (TypeError, RecursionError)) else ""」
依據: repro: 把 `_choice_range` 換成丟 `TypeError("'NoneType' object is not subscriptable")`（模擬程式臭蟲，跟設定檔無關），呼叫 `_situation_rule_point_seg`
```
守的測試算不出來:設定檔 .lumos/config.json 的形狀讀不懂(例:平台的 profile 要是一個字串);'NoneType' object is not subscriptable
```
歸因:有證據的整合造成。修前只印例外原文，修後多了指向設定檔的斷言。

1. **輸入**：`try` 區塊內任何程式臭蟲丟出的 `TypeError` 或 `RecursionError`。
2. **走到哪**：放行指令的提醒行。
3. **壞在哪**：使用者會去改一個沒壞的設定檔。原例外訊息仍附在後面，放行也照做，所以只算 minor。

### 驗過的主張

- **放行時的提醒（修正①）**
  - 它印到標準錯誤，放行動作本身沒有 JSON 輸出，不會污染。
  - 原因字串的三個來源不是固定文字，就是經過 `_kill_esc` 跳脫，換行與控制字元帶不進去。
  - 只有原因欄有值時才印，這時工具標記本來就記「讀不到」。
  - `t_cs_choice_fix_config_bad_shapes` 實跑 32 項全過。第一次跑紅了 1 項，是我匯出的臨時副本少了 `configs/` 目錄，補齊後全過。
- **帳的格式（修正②）**
  - 在 `scripts/lumos` 搜 `guard-hint` 只找到寫入點。放行次數統計的種類清單不含它，所以格式變了不會弄壞解析。
  - 檔名裡的換行會被跳脫。
  - 檔名含「、」只會讓人讀起來分不清，沒有程式解析它，我沒列成發現。
- **C# 那句（修正③）**，逐一實跑 `_tg_cs_presence_only`：
  - 句子裡列「認」的寫法全部回 True。
  - 列「不列」的 `Assert.True(x != null)`、`NotBeNullOrEmpty`、`NotBeNullOrWhiteSpace`、`HaveValue`、`AreAllNotNull` 全部回 False。
  - `Assert.Collection` 只檢查有值時回 True。
  - `t_tq_guard_cs2_presence_only` 實跑 12 項全過。
- **刪掉的測試分支**：`_tg_split_hints` 已經存在，`not hasattr(...)` 那段確實走不到。
- **計劃與筆記**：C# 計劃裡那條等提醒通道的回頭條件已經標成結案。C# 計劃仍有「這條先關掉」的歷史敘述，但後面已註明打開；我抽查的搜尋結果沒看到會讓人做錯的矛盾。

### 沒驗的範圍
- 沒跑全套測試。
- 沒跑 `lumos doctor` 或 `lint`。
- 兩個語言版本的指令參考只看了搜尋到的片段。
- 沒有讀同資料夾的其他檔。

### 給編排者
- 我自己的臨時目錄已用指定的字面指令刪掉。
- 那次紅掉的測試另外留下一個現場，在指定範圍外，所以我沒刪：
  `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-e6fhn34b`

model-actual: claude-sonnet-5-6
總結:最高等級 major。
