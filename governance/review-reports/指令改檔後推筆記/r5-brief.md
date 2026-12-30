# 審查席共同要求

- 一律用繁體中文。你審的是一份「外部第三方投稿」的設計,不是本團隊寫的;主動挑投稿者自己沒看到的洞。
- 被審材料:同資料夾的 `r5-snapshot.md`。只審這份,逐節讀完。
- 對照的程式碼:repo 根 `/Users/enzo/orca/workspaces/lumos-toolchain/notes-on-any-edit`(Python 3.14 標準函式庫,用 `python3.14`)。重點檔:`scripts/lumos`(很大,用 grep 找函式)、`scripts/hooks/claude/impact-hook.py`、`scripts/hooks/claude/_hookshared.py`、`scripts/hooks/claude/check-graph-sync.py`、`scripts/merge-claude-settings.py`。
- repo 只讀。不准在 repo 裡改檔、commit、checkout、reset、stash;不准讀 `/Users/enzo/harness/lumos-toolchain`;除了派工詞點名的幾份,不准讀同資料夾其他檔(前兩輪的報告、收貨紀錄都不准讀)。不准帶 `LUMOS_SKIP_` 開頭的環境變數跑東西。不准改真的 git 設定、家目錄設定。
- 實驗放你派工詞指定的目錄,git 一律 `git -C <那個目錄>`。機器很忙:一個實驗 60 秒內、同時最多 2 個程序、不跑測試全套。
- 刪檔一律寫成不含變數的字面絕對路徑:不准先 cd 再用相對路徑刪、不准 `目錄/*`、不准變數接路徑。做完只刪你自己那一層。停程序只准殺自己記下的編號。

## 要做的

0. 這是加開的一輪,只有你一席。範圍:第四輪審完之後改的全部內容(`r5-delta.diff.txt`,第四輪那版到現在的差異)。沒改過的舊段落不用重審,但改過的地方跟舊段落打架時要報。特別看這幾件:
   - 〈借用推筆記那支〉尾端「裝著的 lumos 是舊版」那段,跟〈推〉的七條規則、〈時間怎麼分〉合不合;現有程式 `_run_one_by_one`、`_query_files` 真的能照它說的用嗎。
   - 〈不執行對方的東西〉的允許清單:兩層擋法照字面做,有沒有繞得過去的寫法、會不會把設計自己要用的指令(例如 `_wt_changed_nofilter` 的逐字複本、`_sibling_worktree_root` 的複本)擋掉;守衛要沿用的 `_gee_is_spawn`、`_gee_git_calls`(在 `scripts/lumos_tests/test_git_entry_env.py`)與 `t_git_fed_input_one_entry`(在 `scripts/lumos_tests/test_git_fed_input.py`)做不做得到它說的。
   - 只下載部分內容的專案那幾段(〈找變動〉第 9、10 點)、共用檔不見時的做法、〈開頭先修的那一處〉。
   - S25 到 S30 與它們的預期值:造假的實作混得過去嗎。
   - 〈量測〉新加的三條照字面量得出來嗎、量到的是不是它宣稱的東西。
   寫明是「限制」而且不會默默發生的,不要當成 major 再報,除非它違反〈需求原話〉。設計已寫「有一條資安發現,細節待修好後補」,那一條不用再找。
   另外找到資安類的問題時,標題開頭加「[資安]」,重現步驟只寫在那一條裡,別處不要提細節。

1. 設計對現有程式、指令、旗標、事件的每個假設,開檔或實跑查證,不要輕信。機械引用檢查已跑過(檔案都存在),力氣放在語意。
2. 找:照字面實作會做錯的地方、條款跟做法跟預期值表互相打架、漏掉的情境、考題抓不到造假的實作、文字讓兩個人做出兩種東西的地方。
3. 逐條想過併發、效能、資源釋放、回退,並列出這個功能碰哪些風險類,各答一句。
4. 派工詞尾端自動附上的合約與事故筆記,逐條判這份設計會不會破壞它,一條一句。
5. 模糊措辭、錯字、文筆不要報。

## 輸出(直接寫在回答裡,不寫檔)

第一行 `severity: <全份最高等級>`,值是 blocker、major、minor、clean 其中一個。沒找到問題就交 `severity: clean`,一樣有效,不要硬湊。

每條發現照這個形狀,`severity:` 與 `引句:` 都獨立一行:

```
### F1 一句話講問題
severity: major
blocking: 是 — 不改會怎樣
引句:「從 r5-snapshot.md 逐字抄 10 字以上,不要在裡面再放「」」
佐證:file: `scripts/xxx.py:123` 或你跑的指令與輸出
情境:什麼輸入 → 走到哪 → 壞在哪
建議:最小的改法
```

- blocking 是 ↔ major 或 blocker;否 ↔ minor。照字面實作會做出錯的行為或漏掉合約才是 major。
- 講不出具體失敗情境的不要報。不准用「可能、或許」收尾;判不準標 ⚠。
- 總結句與其他地方不要再出現 `severity:` 字樣。最後一行寫 blocking 共幾條。
