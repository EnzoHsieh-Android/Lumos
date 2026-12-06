severity: minor

本席只做靜態對照,沒跑測試,也沒在臨時 clone 比修前與修後。所以下面的「對齊」都是讀原始碼的結論,不是行為證據。

## 不對齊清單

### A1 掛鉤各自手寫 `removesuffix("\n")`,既有的共用模組沒人用
severity: minor
blocking: 否
引句:「同 scripts/lumos 的 _git_line(掛鉤是獨立檔、匯入不到):只去 git 加的那一個換行,目錄名本身可以以換行或空白結尾」
對照的鄰居:file: `scripts/hooks/claude/_hookshared.py:15`、file: `scripts/hooks/claude/check-graph-sync.py:46`、file: `scripts/lumos:36892`

- **現況**:四支鉤子加 `_hookevent.py` 共五處各寫一行同語意的 `removesuffix("\n")`。五處是 `_hookevent.py:152`、`ci-status-hook.py:33`、`impact-hook.py:805`、`lumos-entry-hook.py:27`、`check-graph-sync.py:543`。
- **鉤子之間已有共用處**:`_hookshared.py` 的檔頭規則是「漏帶只會功能退化的段落放共用模組」。去尾換行漏帶了只是退回舊行為,符合這條。`check-graph-sync.py:46` 已經在匯入它。
- **為什麼不判 major**:註解寫「匯入不到」,指的是匯不到 `scripts/lumos`,這點屬實。`_git_line` 的 docstring(`scripts/lumos:36892` 起)也白紙黑字記了「掛鉤檔各自手寫同語意一行」。另有 ast 守衛 `t_git_toplevel_keeps_dir_name_trailing_newline` 逐處盯著。`_hookshared.py` 檔頭對這類取捨也有先例,不收的段落留逐字複本。所以這是記錄在案、有守衛的設計取捨,不是沒人發現的第二種做法。
- **為什麼仍列出**:`ci-status-hook`、`impact-hook`、`lumos-entry-hook` 今天沒匯入 `_hookshared`。它們匯入的是 `_hookevent`,而且是 try 包住、失敗放行的匯入。
- **交編排者的判斷點**:⚠ 要不要把去尾函式放進 `_hookshared`,是取捨題,不是一致性違規。若放進去,這三支得新增一個模組層匯入,匯入失敗時它們的行為也要重新定。

## 三問

### 1. 分層與依賴方向:對齊
- 掛鉤層的手寫一行,位置和相鄰的 `subprocess.run(["git","rev-parse",...])` 同處,不呼叫任何新層,也沒有跨層直呼。
- `scripts/lumos` 的取 git 路徑,現在一律走 `_git_line`。我對 `lumos` 全檔搜過 rev-parse 的取用點:27841、36939、37036、37103、37295、39678、39752、41538、53836、59207、60051、60870、67907、71432、71508、75564、76304、76334、76384、76703、77559、77570、89752。
- `45198-45199`(`_wt_changed_nofilter`)用切片 `t[:-1] if t.endswith(b"\n") else t`,不走 `_git_line`。這是 `_git_line` docstring 明列的例外:它與 `check-graph-sync.py:372-373` 是逐字複本,由 `t_lwt_r3_nofilter_verbatim` 比全文。它用切片、其他掛鉤用 `removesuffix`,但前者是 bytes、後者是 str,屬於同語意的兩種寫法,不算第二套。
- `rev-parse --git-dir` 在 `62165`、`64591`、`68265` 只看 returncode,不取路徑,不算漏網。
- TypeScript 外掛(`mods/claude/lumos-ledger/hooks/register.ts:46`)的 `gitLine`,是 Python 以外唯一取 git 路徑的地方。它的命名和 `export function` 風格,與同檔 `sessionOk`、`pickMain`(第 39、50 行)一致。註解對照 `_git_line`,與鉤子的寫法一致。
- 讀取端 `_events_root`(`scripts/lumos:41538`)走 `_git_line`,外掛的兩次問法與它同一條。

### 2. 命名與錯誤處理:對齊
- 外掛第二次 `rev-parse` 失敗時,`c.stdout` 為空。`register.ts:155-158` 的處理是「空值落到判不了,回 temp」,與同函式既有的失敗路徑同形,沒有新增例外型態。
- 鉤子端各處仍是「取不到回 None 或空字串」,沒有多出新的日誌方式。
- 測試檔的 `_gp_` 小函式和函式內 `import ast as _ast`,與測試檔既有 ast 守衛一致。對照 `scripts/test_lumos.py:15655`、`17514`、`30116`、`41310`,都是函式內 `import ast as _ast`。
- `_gp_` 開頭是新前綴,但測試檔的輔助函式本來就用各種短前綴,沒有統一規則。例如 `_lwt_` 這類。不判不一致。
- `t_ledger_mod_git_paths_one_newline`(`test_lumos.py:50947`)用 regex 讀 TypeScript 原文,沒有 ast。這是因為對象不是 Python,不算不一致。

### 3. 第二種做法:有一處要交編排者(見 A1)
- 去尾換行的做法,現在是「`_git_line`、掛鉤手寫一行、外掛 `gitLine`」三種形態。每一種都有文件記錄,並有 ast 守衛(`_git_path_strip_sites`)盯著,所以不判 major。
- 修補差異的歸因:`_gp_flag_call` 不鑽進巢狀呼叫、`register.ts` 分兩次問,都不新增做法。

## 未驗範圍
- G1 與 G2 的行為證據(修前、修後同一案例的結果)我沒跑。涉及的 `claude plugin test` 與 `-k` 子集都沒執行。
- 「對 repo 真檔 0 筆誤報」只靠讀碼判斷。我沒有執行 `_git_path_strip_sites_in_repo`。

不對齊共 1 條,其中 major 0 條
