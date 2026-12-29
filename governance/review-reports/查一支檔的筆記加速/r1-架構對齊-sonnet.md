severity: minor

只看架構對齊，沒有找到 major。以下四條是 minor。全部是讀程式得出的，沒有跑實驗。

### F1 落點漏了查詢本身的家
severity: minor
blocking: 否
引句:「反查跳過不可能命中的筆記,也不核對路徑;結果不變。」
佐證:
- file: `docs/lumos-toolchain-knowledge/Systems/改檔前推播.md:6` 寫明不負責排序與查詢本身。
- file: `docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md:6` 寫明不負責 impact 本身的排序與必推規則，指向 retrieval-ranking。
- file: `docs/lumos-toolchain-knowledge/Systems/retrieval-ranking.md:62-63` 列了 `scripts/lumos`，`:75-76` 是 `impact --file` 與 `--diff` 的說明。
- `_refcheck_scan` 的家是 `Systems/lumos-refcheck`。

情境:照 `lands_in` 寫回時，反查、排序、多支檔 `--file` 的現況會寫進掛鉤與鏡頭那兩篇。下一個人查 retrieval-ranking，看不到反查多了檔名預篩，也看不到 `--file` 可以重複。
建議:`lands_in` 與範圍 1 到 3 的連結加上 `Systems/retrieval-ranking`，拆 `_refcheck_scan` 那句寫進 `Systems/lumos-refcheck`。改檔前推播只留掛鉤改用一個程序那部分。不需要另開新篇。

### F2 多支檔這條路沒指定沿用既有的行程內迴圈
severity: minor
blocking: 否
引句:「推筆記的掛鉤一次改多支檔時改用一個程序。收到幾行就用幾行」
佐證:
- file: `scripts/lumos:97725-97745` 的 `cmd_impact_diff` 已經是一個程序查多支檔：共用一個 `Env`，走 `cmd_impact(..., payload=…, preloaded=(_vault, _env_shared))`，再收最後一行 JSON。
- file: `scripts/lumos:96942` 的簽名本來就有 `payload` 與 `preloaded`。

情境:做法一節沒提 `preloaded` 或 `payload=`。一個人會沿用它們；另一個人會另寫一套讀 stdin 再逐支建 `Env` 的迴圈。後者還是「一個程序」，但每支重新載入筆記，斷詞快取（S4）也跨不了檔。
建議:寫明多支 `--file` 走與 `--diff` 相同的 `preloaded` 加 `payload=`，逐檔迴圈抽成兩邊共用的一支。

### F3 逐檔參數改走標準輸入,跟既有旗標變成兩條管道 ⚠
severity: minor
blocking: 否
引句:「每支檔要送的東西不同,標準輸入改成」
佐證:
- file: `scripts/lumos:122462-122463`：`--stdin-payload` 只收資料（query、prospective 等），只跑事故比對是旗標 `--incidents-only`。
- file: `scripts/hooks/claude/impact-hook.py:1094-1097`：掛鉤照這個分法傳。
- file: `scripts/lumos:97125`：`prospective` 的鍵固定是 repo 相對路徑。

情境:多支模式下 `incidents_only` 改放進 stdin。設計沒講三件事：
- 同時又給 `--incidents-only` 旗標時誰贏。
- `files` 的鍵是絕對路徑、相對路徑，還是照 `--file` 原字串。掛鉤現在傳給 `--file` 的是絕對路徑。
- `--file` 有、`files` 沒有（或反過來）怎麼辦。

兩個人會做出兩種對法。對不上的那一支會靜默拿到空的 query。
建議:寫死鍵等於 `--file` 原字串；旗標與逐檔欄位的優先序（或直接擋下併用）；缺鍵時的行為。逐檔欄位名沿用現有的 `query`、`prospective`、`delta_text`、`delta_new`。

### F4 每行包裝與離開碼,跟既有多支路及掛鉤的 rc 協定不同
severity: minor
blocking: 否
引句:「某一支查失敗只影響那一行的 `rc`,其他照查」
佐證:
- file: `scripts/hooks/claude/impact-hook.py:1016-1026`：`_run_impact` 只要程序 rc 不是 0 就回 None，stdout 整份丟掉。
- file: `scripts/lumos:97739-97743`：`--diff` 遇到單支失敗是 `continue`，整體仍回 0，只有 rc 3 整批回 3。

情境:三支檔中一支失敗，整體離開碼非 0。掛鉤如果沿用 `_run_impact`，另外兩支的行也一起丟掉。失敗那行的 `result` 放什麼（null、缺鍵或錯誤物件）沒寫。外層 `file` 是參數原字串還是相對路徑也沒寫，內層結果的 `file` 是相對路徑。
建議:寫明掛鉤多支模式以每行的 `rc` 為準，不看程序離開碼。寫明失敗行是 `"result": null`、外層 `file` 照參數原字串。整體離開碼跟 `--diff` 不同是刻意的話，寫一句理由。

## 四問

**1. 分層與依賴方向:一致。**
- 查詢加速留在 `scripts/lumos`。掛鉤仍用子程序呼叫 lumos（`impact-hook.py:1094`、`:1009`），不匯入。
- 依工作區分組沿用 `_sibling_worktree_root`（`impact-hook.py:777`、`:970`）。
- 沒有跨層直呼。

**2. 命名與錯誤處理:大致一致,出入在 F3、F4。**
- 不帶 `--json` 擋下、rc 2，符合既有的「擋下:」慣例（`scripts/lumos:123231-123257`）。
- 一行一筆 JSON 輸出到 stdout，我沒找到 CLI 的既有先例 ⚠。既有的是 `--json` 印一個物件（`scripts/lumos:97292`），呼叫端讀最後一行（`:97745`、`impact-hook.py:1029`）。
- 只在重複給 `--file` 時換形狀，理由是逾時要保住已算完的部分，我判為合理的例外。

**3. 有沒有第二種做法:沒有到 major。**
- 快取：斷詞結果掛在 `Env` 上，跟 `env._code_refs`（`scripts/lumos:992`、`:96328`）同一種寫法，是沿用。實作時兩點要注意：
  - `Env.from_texts` 不走 `__init__`，新屬性兩處都要設（`:1014`）。
  - 「原文留在記憶體」不能放進 `env._texts`。那個欄位非 None 代表這是記憶體版的 `Env`，`env_text` 會因此不再讀磁碟（`:1051-1059`）。
- 抽路徑：抽取本來就是 `_node_code_ref_tokens`（`:51985`），設計寫明不另寫，是沿用。
- 多支檔：`impact --file` 可重複是 `--diff` 之外的第二個入口。掛鉤在改檔前沒有差異範圍可給，所以需要它；要補的是共用迴圈（F2）。
- 順帶一提：設計審鏡頭現在也是逐支開 `impact --file` 子程序（`:101745`），設計沒說它要不要改用新路。
- 舊版退路：`dispatch-lens-hook.py:646-651` 靠 rc 2 加空輸出判斷舊版，本案靠輸出格式判斷。原因是舊版 argparse 對重複的 `--file` 回 rc 0、只取最後一支，這個差異有道理。

**4. 落點筆記:不完全合理,見 F1。** 查詢本身的家是 `Systems/retrieval-ranking`。不需要另開新篇。

## 附帶的合約與事故筆記
- `Systems/改檔前推播`：不破壞 worktree 規則，分組有考慮到。失敗出聲那條要靠 F4 補清楚才保得住。
- `Systems/派工鏡頭`：不破壞。鏡頭的 diff 模式走 `impact --diff`，輸出不變是 S1、S4 要守的。
- `Systems/hook逾時預算`：設計說不放寬時間上限。多工作區分多個程序時，各組要照剩餘預算算。現有多檔路另有 20 秒總預算（`impact-hook.py:66`、`:949`），設計沒說是否沿用。

## 風險類
- **併發：** 只讀，沒有新的寫入點。
- **效能：** 目的就是加速；F2 沒沿用 `preloaded` 會吃掉效益。
- **資源釋放：** 單一程序查完就結束；逾時時子程序由 `subprocess.run` 收掉。
- **回退：** 還原提交再 `lumos install`，沒有存檔格式要遷移。
- **版本錯開（新掛鉤配舊 lumos）：** 設計有退路。

我沒有建立實驗檔案，派工詞要求的清除指令照跑了。

blocking 共 0 條。
