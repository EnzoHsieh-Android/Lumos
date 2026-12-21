severity: minor

分層、例外接法、提醒通道這三塊沒有引入第二種做法。找到 3 條 minor，都是合併後「規則清單或說明跟另一側沒對齊」。以下檔案行號以合併後版本 `64f5bbd30` 為準。

### F1 有值提醒的計劃筆記還留著「只限 Kotlin/Java、兩種語言擋放不同」的舊說法
severity: minor
blocking: 否
引句:「講這條在 Kotlin/Java 只提醒、不受 block 影響」
依據: file: `docs/lumos-toolchain-knowledge/Projects/決定分類與等價證據與有值斷言_計劃.md:145`
歸因:有證據的整合造成。合併只改了第 18、19 點、S11 與預期值表。修前 `6c7c5c23e` 的行為是 `.cs` 留在會擋的清單，那時這些句子成立；合併後四種副檔名全進提醒通道。

1. 讀者讀到〈實務隱患〉第 145 行「同一個規則 id 兩種語言擋放不同……數 `tq/presence-only` 時要分語言看」，會照做。這跟同一篇第 19 點「兩種語言一致」直接相反。
2. 第 102 行〈用詞〉的「提醒通道」只寫 Kotlin/Java 走它。
3. 第 123、126 行的範圍描述仍寫「Kotlin/Java 只提醒」，但指令參考（中英）與 06 手冊已改成不分語言。
4. 同族：`CSharp測試比對第二版_計劃.md:103` 仍寫「這份推送時通道還沒進主線，這條先關掉……語言表那格先填永遠回否的函式」。同篇第 45 行的回頭條件已標 `[closed]`。
5. 同族：`scripts/test_lumos.py` 的 `t_tq_guard_cs2_presence_only` 還留著「沒有提醒通道」那條分支。`t_tq_guard_cs2_r1_presence_fn` 的說明仍寫「暫時關著的 `_tg_cs_presence_only`」。

### F2 `tq/presence-only` 被列進「單一版本規則」表，跟有值提醒計劃第 17 點相反
severity: minor
blocking: 否
引句:「也不放進 `_TG_SINGLE_VERSION_RULES`(那張表給規格閘紅燈版比對跳過用,這條本來就不走那裡)」
依據: repro: `grep -n -A1 "^_TG_SINGLE_VERSION_RULES = "` 分別對三版的 `scripts/lumos`
```
== before
70178: (... "tq/not-run",
70179:  "tq/conditional-assert")
== main
70298: (... "tq/not-run",
70299:  "tq/conditional-assert", "tq/presence-only")
== after
70454: (... "tq/not-run",
70455:  "tq/conditional-assert", "tq/presence-only")
```
歸因:有證據的整合造成。主線依 C# 計劃（第 115 行「`_TG_SINGLE_VERSION_RULES` 加 `tq/presence-only`」）加進去；我方第 17 點寫不放。git 自動合併取了主線，所以不在人手解的區塊裡。

1. 兩份計劃對同一張表的要求相反，合併後沒有裁掉任何一邊。
2. `test-guard.md:61` 的摘要也寫「不放進單一版本規則」。照它讀的人會以為表裡沒有這條。
3. 目前行為沒有差別：紅燈版比對用 `single=False` 呼叫，`_tg_fn_cands` 在那條路根本不產生這個候選。壞的是筆記跟程式對不上。

### F3 C# 的有值提醒在「抓什麼」與「抓不到」清單裡沒有自己那一句
severity: minor
blocking: 否
引句:「斷言全在 if 裡;Verify 的 .verified. 基準檔被改或被刪。」
依據: file: `skills/lumos-project-notes/commands/test-quality-standard.md:38`
歸因:有證據的整合造成。主線原有「C#:新寫的測試只有有值斷言……這次不報」一句，合併時拿掉；補進來的限制句只有 `Kotlin/Java:` 開頭那一句。

1. 鄰居的做法是 `_TG_LIMITS` 逐句標語言，有 C# 版判法的規則各有一句 `C#:`（conditional-assert、catch-no-fail、mock-echo）。
2. `tq/presence-only` 在 C# 有自己的認定名單（`_tg_cs_presence_only`），清單裡沒有任何一句說 C# 認哪幾種。C# 使用者看 `lumos test-guard` 的輸出，不知道這條對自己的認定範圍。
3. 「抓什麼」的 C# 那一段列舉新寫測試的各種情況時沒有「只有有值斷言」。C# 計劃第 118 行寫的是要補 C# 與這條。

## 三問逐答

**1. 分層與依賴方向：一致。**
- `_tg_fn_cands` 只經 `ops["presence_only"](f, spans)` 取判讀函式（`scripts/lumos:71050`）。
- `_tg_presence_only` 在本體裡沒有其他直接呼叫者，只有語言表與測試用到它。
- 語言表兩列分別指向 `_tg_presence_only` 與 `_tg_cs_presence_only`（`scripts/lumos:72437`、`72443`）。
- 引擎裡沒有看到這次新增的 C# 特判。

**2. 命名與錯誤處理：結構一致。**
- `_situation_rule_point_seg` 加接 `TypeError`、`RecursionError`，跟 `_platform_declares`（`scripts/lumos:7188`）的接法與理由一致，訊息格式沿用原本那句。
- ⚠ 同檔另一處同類的 `except`（`scripts/lumos:104672`）沒有接這兩種。我沒查那條路會不會遇到清單寫法的 profile，不列為發現。
- `_TG_WHY` 併成一筆後兩種語言共用，`_TG_CS_WHY` 沒有覆寫這條。共用文字提到 `Optional`（Java 的詞），屬措辭，不列。
- `_TG_LIMITS` 的標示方式見 F3。

**3. 第二種做法：沒有。**
- 提醒通道只有 `_tg_split_hints` 一條，新增告警閘與 `test-guard` 兩個入口都走它。
- `_TG_WHY` 的重名鍵已併掉。
- `_TG_HINT_EXTS` 是提醒通道自己的副檔名清單，跟 `_TG_SRC_EXTS`（「整個副檔名都比過」的宣告）用途不同；C# 照原計劃刻意不進後者。

**其他核對項**
- 兩種語言擋不擋：第 19 點、S11 條款、預期值表、`test-guard.md:60` 與 `:62`、06 手冊、指令參考中英、型錄 TEST-44 都說只提醒不擋。舊說法只剩 F1 列的幾處。
- `_choice_draft_split` 把「未決」併進第 4 層不草擬，取的是 `_choice_human_split` 既有的 `undecided` 類，沒有另寫分類。

## 實跑證據
- 三版各載入一次，餵 `.cs`、`.kt`、`.kts`、`.java` 四條有值候選：
  - 修前：`.cs` 留在會擋的，其餘三條進提醒。
  - 主線：沒有提醒通道，兩種語言的判讀都是 lambda（永遠回否）。
  - 合併後：四條全進提醒。
- `python3.14 scripts/test_lumos.py -k presence`：84 passed, 0 failed。

## 圖譜固定席
- **`test-guard`**：行為符合摘要；F2 是它第 61 行與程式對不上。
- **`pitfalls-code-loop`、`bound-tests-gate`、`guard-kill`**：差異沒動風險分級、合約測試閘、`guard kill` 的離開碼與 JSON 輸出，判不影響。
- **`design-loop`、`loop-convergence-recording`**：差異沒動處置閘與記帳，判不影響。
- **`lumos-cli-lifecycle`、`lumos-cli-read`**：差異沒動 re-inject 與 search，判不影響。
- **`測試假綠形態`**：測試期望的改動（七欄變九欄、假 JSON 多 `guard_hints`、S11 反轉）不涉及還原翻紅釘，判不影響。
- **其餘只列名的節點**：沒逐篇讀。

## 殘留問答
- 這次沒有新增殘留。相對主線 `71ccd7263`，`governance/residual-index.json` 沒有差異，治理帳新增行裡含 residual 的是 0 行。
- 所以沒有問答需要核對換編號、改字重問或第二代理身分。

## 沒驗的範圍
- 沒跑不帶 `-k` 的全套，也沒跑 `-k presence` 以外的測試子集。
- 沒實跑 `_situation_rule_point_seg` 遇到清單 profile 的情境。
- 沒重審功能本身。照指示沒讀前幾輪的席報告。
- 我自己那一層臨時目錄已刪。

model-actual: claude-sonnet-5-6
總結:最高等級 minor。
