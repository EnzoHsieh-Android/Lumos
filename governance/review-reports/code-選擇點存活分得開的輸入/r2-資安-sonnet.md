severity: clean

沒有可利用的洞。逐類結果如下。

## 對照紀錄(不是發現)

**本案特別注意的三點**

- **`_kotlin_str_lit` 能不能跳出字串字面值:不能。**
  - 引句:「lit = _j.dumps(str(text), ensure_ascii=False).replace("$", "\\$")」
  - file: `r2-snapshot.patch:1537`(`scripts/lumos` 的 `_kotlin_str_lit`)
  - 我自己寫了簡化版 Kotlin 字面值解析器,對 20 萬組隨機字串做比對。字元集含 `\`、`f`、`$`、`"`、換頁、換行、退格、`u`,長度 0 到 8。
  - 每組解析回來都等於原字串,沒有提早閉合,也沒有殘留的 `$` 樣板。
  - 正規式 `(?<!\\)((?:\\\\)*)\\f` 只換 JSON 產生的 `\f`。`C:\foo` 與 `\\\f` 這類跳脫過的反斜線接 f 的組合都處理對了。
  - 控制字元由 JSON 編成 `\uXXXX`,引號與反斜線由 JSON 跳脫,`$` 在 JSON 之後才跳脫,順序正確。
- **`newline=""` 有沒有改變寫檔圍欄:沒有。**
  - 引句:「with open(t, "w", encoding="utf-8", newline="") as fh:」
  - file: `r2-snapshot.patch:919`
  - 讀、寫、還原比對(`_choice_file_text`)三處都用同一種讀法,還原比對仍是逐字元比,所以圍欄沒有變鬆。
  - 比對不上時仍然丟 `_KillPrepAbort`。
  - 寫入目標與跟隨捷徑的行為跟 r1 相同,這輪沒有新增路徑。
- **判讀材料拿掉第 4 層句後,還有沒有別的已記狀態漏進去:沒有可利用的。**
  - 引句:「l4 = f";{_CHOICE_INFECT_L4.get(res, _CHOICE_INFECT_L4_NONE)}" if cmd and st is not None and st.get("layer") == 4 else ""」
  - file: `r2-snapshot.patch:1675` 附近的 `_choice_infect_line`
  - 材料路徑(`_choice_layer_items_md`)傳進去的 `st` 只在 `cmd=True` 時才用。
  - 其餘附進材料的是機械事實:`_choice_hint_lines` 的類別提示和觀測行,觀測行取自 `infect` 事件。這些是計劃〈範圍〉1、3 允許進材料的事實,不是已記的判讀層或放行提示。
  - 有一個極輕微的觀察:`same` 的顯示句帶有「也可能真的等價」的傾向性措辭,但它是觀測事實的描述,不是已記狀態,也沒有攻擊路徑,不報。

**三類逐項**

- **提示注入:已看,無。**
  - 進材料的只有型錄固定文字、觀測事實行與原始碼片段。
  - `infect_why` 經 `_kill_esc` 並截 40 字,且原因是固定字串表。
  - 席報告與帳本欄位沒有被當成指令原文插進給判讀代理的派工詞。
- **讀寫與執行越界:已看,無。**
  - 觀測檔在 `mctx.scratch` 隔離暫存,有 8MB 讀檔上限。
  - 寫目標檔只寫隔離樹,收尾還原並比對。
  - 沒有新的下載來源、環境變數覆蓋網址,也沒有新寫進去的密鑰或信箱。
  - `_infect_head_moved` 改用 `_git_head`(既有函式),移除了自己拼的 subprocess,縮小了面。
- **非刻意的一步繞過:已看,無。**
  - `_CHOICE_TESTS_UNKNOWN` 現在一律當過期,是收緊。
  - HEAD 已變時全記 `unobserved`,觀測例外時也只記 `unobserved`,都不會讓閘提早放行。
  - `LUMOS_SKIP_CHOICE_INFECT` 只在測試的 `_ck_env` 預設,這輪沒看到它會殘留造成守衛被意外走過的路徑。

**未列為發現的次要觀察:** 路徑若帶孤立代理字元(檔名 surrogateescape),`ensure_ascii=False` 會輸出原字元,之後以 UTF-8 寫檔時丟例外。這是崩潰不是跳脫,也已被外層 try/except 接住,不屬資安範圍,也沒有攻擊路徑。

最嚴重等級 clean;blocking 共 0 條
