---
type: issue
status: resolved
created: 2026-12-04
updated: 2026-12-06
aliases: []
about_code:
  - scripts/lumos
  - scripts/hooks/claude/lumos-entry-hook.py
tags:
  - type/issue
  - status/resolved
  - scope/platform
summary: |-
  FLAG:TECHNICAL
  PITFALL:scripts/lumos 取 git 根已統一只去一個結尾換行(_git_line),但四支 Claude 掛鉤檔取根仍用 strip/rstrip,目錄名以換行結尾的 repo 裡開場提醒讀不到專案、靜默略過;另有三處 git 路徑旗標與結構守衛的縫,2026-12-06 已修(見〈進度〉) [出處:2026-12-04 代碼審 code-接上判準小毛病 r1 正確性席 F2、F3,架構對齊席 A1–A3,放行延後] [根因:掛鉤是獨立複本、匯入不到 _git_line;結構守衛只掃 scripts/lumos 的雙引號 --show-toplevel 字面、往後看 8 行、只認 strip/rstrip] [repro:建目錄名 nl 加一個換行的 git repo,載入 lumos-entry-hook.py 呼叫 _repo_root 得到去掉換行的不存在路徑]
---
# 取git路徑去尾寫法剩餘不一致

## 症狀

[[Issues/接上判準與取git根的剩餘小毛病]] 把 scripts/lumos 的取 git 根統一走 `_git_line`(只去 git 加的那一個換行),代碼審 r1 點出還沒統一的幾處,這次不修(人交代修補只修被點名的 major、不擴範圍):

- 四支掛鉤檔取根仍用 strip 或 rstrip:`scripts/hooks/claude/lumos-entry-hook.py` 的 `_repo_root`、`ci-status-hook.py`、`_hookevent.py`、`check-graph-sync.py` 的取根段。目錄名以換行結尾的 repo 裡,開場提醒算出的根不存在、靜默略過。
- scripts/lumos 另有三處 git 路徑旗標用 strip 或 rstrip:`_events_root` 的 `--git-common-dir`、lint 工作樹判「正在合併/變基」的 `--git-path`、`cmd_spec_freeze` 的 `--show-prefix`。輸出結尾固定是 `.git`、狀態檔名或 `/`,strip 跟只去一個換行結果相同,目前沒有行為差別,只是寫法兩套。
- `t_git_toplevel_keeps_dir_name_trailing_newline` 的結構守衛只掃 scripts/lumos、只認雙引號字面 `"--show-toplevel"`、往後看 8 行、只認 strip/rstrip;改成 `splitlines()[0]` 或拖過 8 行才去尾的寫法照綠。行為測試只蓋 install 提示、init、deinit、teardown、bootstrap 五個指令。

## 根因

見摘要。卷證在 governance/review-reports/code-接上判準小毛病/r1-intake.md。

## 現在怎麼繞

目錄名不要以換行或空白結尾;一般專案不受影響。

## 什麼條件算修好

掛鉤檔取根各自改成只去一個換行(`_wt_changed_nofilter` 那對逐字複本兩份要一起改);三處路徑旗標統一寫法;結構守衛涵蓋掛鉤檔與 splitlines 這類寫法,或改成行為測試。每項各補一個會翻紅的案例。

## 進度

2026-12-06 修好:

- 掛鉤檔:開場提醒、CI 狀態提醒、觀測紀錄、收工點名四支的取根,加上改檔前推播判同 repo 工作樹的 --git-common-dir,都改成只去 git 加的那一個換行。掛鉤是獨立檔、不 import scripts/lumos(開場提醒與 CI 提醒也沒接共用模組,全程 fail-open),所以各自手寫同語意的一行並註明對照 _git_line,不另開共用函式。
- 收工找改動那對逐字複本(主程式與收工點名鉤子各一份)的 --git-path index 兩份一起改,逐字守衛照綠。
- scripts/lumos:事件帳主 checkout 判斷的 --git-common-dir、lint 工作樹判正在合併/變基的 --git-path、spec-freeze 的 --show-prefix 統一走 _git_line;掃的時候另外找到回頭重讀取 --absolute-git-dir 也用 strip,一起改。
- 結構守衛改用 ast 做作用域內的污染追蹤(照 Semgrep taint mode):掃 scripts/lumos 與 scripts/hooks/claude 全部 .py,旗標單雙引號都認;指派右邊整棵子樹(條件式、or/and、括號、取屬性、方法接收者、str/Path/fsdecode 包裝)有帶旗標的呼叫或受污染的名字就算,隔多少行再處理都認(中途改綁成別的查詢就不算);一般函式呼叫的回傳值不因參數受污染;strip 類之外也認 splitlines 與不帶參數或用換行、空白切的 split。代碼審 r3 抓到第一版只認「右邊整個就是帶旗標的呼叫」,條件式綁定(scripts/lumos 派工鏡頭那兩處)改回 strip 照綠,比舊的逐行正則還退步,r4 改成這個形狀。守衛拆成 _git_path_strip_sites 加幾支 _gp_ 開頭的小函式(推送閘的複雜度上限 10);守衛本身的紅綠案例在 t_git_path_strip_guard_cases(放行案例含 strip 在路徑查詢綁定之前、巢狀函式綁同名、for 改綁同名,守住「只看使用點之前最近一次綁定、不跨函式」);掛鉤取根的行為測試在 t_hooks_git_root_keeps_dir_name_trailing_newline(目錄名以換行結尾的 repo 真跑四支取根函式)。
- 代碼審 r1 補:改檔前推播判同 repo 工作樹的 --git-common-dir 補行為測試 t_impact_hook_sibling_worktree_common_dir_keeps_trailing_newline(兩個裸庫名字只差結尾換行,strip 會把它們當成同一個 repo);結構守衛不再把 .stderr 的整形(錯誤訊息)當成路徑。目錄名含 CR 時文字模式先把字改掉,是另一個根因,另開 [[Issues/取git路徑文字模式吃掉CR]]。
- 代碼審 r4 補:事件帳外掛(TypeScript,mods/claude/lumos-ledger 的 register.ts)原本一次問 --show-toplevel 與 --git-common-dir 再 trim 加照換行拆,改成分兩次問、各只去一個 LF(gitLine),外掛測試補目錄名以換行或空白結尾的工作樹案例(見 [[Systems/lumos事件帳]]);全 repo 各語言(git grep 旗標字面,不限副檔名)只剩這處、已改。結構守衛的來源改成只認旗標在命令參數序列裡的呼叫,內聯 _git_line(run(...).stdout) 之後再處理不算來源(r4 正確性席抓到的誤報)。
- 代碼審 r5(最後一輪)抓到外掛的 CI 守衛只比字面(改成 gitLine(...).trim() 照綠),使用者 2026-12-06 裁先合併、接受風險,連同守衛清單相加漏抓與上一條「全 repo 只剩這處」的措辭矛盾,一起移到 [[Issues/CI跑不了外掛測試外掛寫法只靠字面守衛]]。
- 守衛看不到的:路徑旗標經變數傳進包裝函式、包裝函式自己 strip(例:危險指令確認掛鉤的 _git_out 對所有輸出 strip)。那一處只用來判斷在不在暫存根底下,去掉結尾換行不改變上層目錄關係,沒改。守衛只掃 scripts/lumos 與 scripts/hooks/claude/*.py:情境探針 scripts/scenario_probe.py 不在範圍,裡面取 --absolute-git-dir 用 strip、一次取三個旗標用 splitlines,splitlines 讀的是工具自己建的暫存副本(名字不含換行);strip 那處取的是 --absolute-git-dir,結尾固定是 .git,strip 只吃 git 加的那個換行,目錄名以換行結尾的來源照樣算對,沒有行為差,沒改。shell 掛鉤與腳本用 $(git rev-parse --show-toplevel),命令替換會吃掉所有結尾換行,目錄名以換行結尾時取根失敗、掛鉤 cd 不進去就 exit 0 閘照樣放行(清單見該篇),另開 [[Issues/shell掛鉤取git根吃掉結尾換行]] 追蹤。
