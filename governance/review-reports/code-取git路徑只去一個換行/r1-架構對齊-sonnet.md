severity: major

## 不對齊

### A1 ⚠ 交編排者:既有共用模組放得下這一行,卻在五處各手寫一份
severity: major
blocking: 是
引句:「# 同 scripts/lumos 的 _git_line(掛鉤是獨立檔、匯入不到):只去 git 加的那一個換行,目錄名本身可以以換行或空白結尾」
file: `scripts/hooks/claude/_hookshared.py:9`(「放這裡的是漏帶只會功能退化的」)
file: `scripts/hooks/claude/check-graph-sync.py:46`(從 `_hookshared` 匯入的先例)
file: `scripts/hooks/claude/_hookevent.py:149`

- diff 說「掛鉤是獨立檔、匯入不到」。但 `_hookshared.py` 的檔頭規則是:「漏帶只會功能退化」的小段放共用模組,只有「可信來源解析」和「逾時預算」才留成逐字複本。
- 取根失敗的後果是 `_repo_root` 回 None、提醒靜默略過。這屬於功能退化,依該規則應放共用模組。
- 實際做法是在 `_hookevent.py`、`check-graph-sync.py`、`ci-status-hook.py`、`impact-hook.py`、`lumos-entry-hook.py` 五處各寫一份。五份寫法不同,例如 `... or None`、`t = ... if rc == 0 else ""`、`out = ...` 再判斷。它們也不像信任邊界那幾段有「逐字比對」守衛。
- 現在 `scripts/lumos` 的 `_git_line` 之外,又多五份手寫版本。ast 守衛只擋 strip 類寫法,擋不住手寫版本彼此漂移。
- 另一面:`_hookevent.py` 被每支掛鉤用 try 匯入,`_hookshared` 另有安裝時漏帶的守衛。新增匯入會多一條失敗路徑,而且這些檔目前不匯入共用模組。
- 專案也有「各自手寫、不改走 `_git_line`」的先例,就是 `_wt_changed_nofilter`,但那份是逐字複本、有守衛。
- 判不準的原因:這次的手寫版本不是逐字複本,又不在 `_hookshared` 規則排除的那兩類裡。所以標 ⚠,由編排者裁。

### A2 守衛宣稱涵蓋掛鉤檔,但現存一處 `--git-common-dir` 去尾寫法不歸它管
severity: minor
blocking: 否
引句:「不認:路徑旗標經變數傳進包裝函式、包裝函式自己在裡面 strip(例:bypass-ask-hook.py 的 _git_out)」
file: `scripts/hooks/claude/bypass-ask-hook.py:643`(`_git_out` 對所有輸出 `.strip()`)
file: `scripts/hooks/claude/bypass-ask-hook.py:662`(`_not_real_repo` 取 `--git-common-dir`)

- `bypass-ask-hook.py` 的 `_git_out` 對所有 git 輸出一律 strip。`--git-common-dir` 的值經它去尾,仍是 strip 寫法。
- 這個檔在守衛的掃描清單裡(`*.py` glob),但守衛明說不認這種寫法。所以守衛綠,掛鉤檔裡卻還有兩套寫法並存。
- 實際影響很小:common-dir 結尾固定是 `.git`,strip 和只去一個換行結果相同。
- 這是既有缺口,不是新增的,diff 也承認了。問題在於 Issue 標成 resolved 時,筆記裡的「取 git 路徑一律」說法比守衛實際涵蓋的範圍大。

## 三問

**1. 分層與依賴方向:部分對齊(見 A1)。**
- 新碼都放在各檔自己的取根函式裡,沒有跨層直呼,依賴方向和鄰居一致。
- `scripts/lumos` 端走既有的 `_git_line`(例:`scripts/lumos:41538`、`:77571` 附近),是對的。
- 我用 ast 守衛把 `scripts/lumos` 和 `scripts/hooks/claude/*.py` 掃了一遍,除上述 `bypass-ask-hook.py` 外沒有漏網的 strip 類取路徑點。
- 我另外抽看 `scripts/lumos` 其餘 `--show-toplevel`、`--git-dir`、`--show-prefix` 的取用點,都走 `_git_line` 或不去尾,新舊兩套沒有並存。
- 掛鉤端的分層問題只有 A1。

**2. 命名與錯誤處理:對齊。**
- 取根函式名維持 `_repo_root`、`_repo_top`、`_root_from_cwd`,例外和失敗時回傳 None 或 project_root 的行為沒變(`lumos-entry-hook.py:22`、`ci-status-hook.py:30`)。
- 測試檔的 `_gp_` 短前綴 helper 符合既有慣例,檔內已有 `_sg_`、`_ckp_`、`_mk_`、`_sit_`、`_ms_` 等大量同型前綴。
- 函式內 `import ast as _ast` 和既有 ast 守衛一致(`scripts/test_lumos.py:15658`、`:17516`、`:41314`)。
- 新的行為測試 `t_hooks_git_root_keeps_dir_name_trailing_newline` 沿用 `check()`、`_SrcOnly`、`tempfile.mkdtemp(prefix="gctl-...")` 的寫法,對齊。
- 守衛把舊的逐行正則換成 ast 版,與 `:15658` 一致。沒有發現舊守衛和新守衛重複掃同一件事:`:15658` 查的是「嚴格解碼」,另一個性質。

**3. 第二種做法:有,見 A1。**
- 掛鉤端新增五份手寫的「只去一個換行」,同功能在 `scripts/lumos` 已有 `_git_line`,掛鉤共用處 `_hookshared.py` 也有放這類小段的先例。
- `scripts/lumos` 內部沒有引入第二種做法。
- 測試檔的 ast 守衛沒有另起一套風格。

不對齊共 2 條,其中 major 1 條
