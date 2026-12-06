severity: minor

## 不對齊清單

### A1
severity: minor
blocking: 否
引句:「同 scripts/lumos 的 _git_line(掛鉤是獨立檔、匯入不到):只去 git 加的那一個換行」
對照的鄰居:file: `scripts/hooks/claude/_hookshared.py:1-19`、file: `scripts/hooks/claude/_hookevent.py:145-152`、file: `scripts/hooks/claude/check-graph-sync.py:46`

這條註解在五處逐字重複:`_hookevent.py:151`、`ci-status-hook.py:32`、`check-graph-sync.py:542`、`lumos-entry-hook.py:26`、`impact-hook.py:804`。內容只對了一半。

- 掛鉤匯入不到 `scripts/lumos` 是對的。
- 掛鉤之間本來就有共用模組:`_hookevent.py` 被所有掛鉤匯入(例如 `ci-status-hook.py:278`),`_hookshared.py` 被 `check-graph-sync.py:46` 與 `stop-lint-hook.py:42` 匯入。
- 我讀 `_hookshared.py` 檔頭,專案是刻意把「漏帶只會功能退化」的小段放共用模組。手寫去尾的這一行放進去在原則上放得下。
- 另一面,同層鄰居的 `_repo_root` 本來就在 `ci-status-hook.py:27` 與 `lumos-entry-hook.py:21` 各抄一份,只差逾時數字。照既有先例各自手寫不算新出現的做法。

所以結構沒走偏,只是「匯入不到」這句沒講清楚是指 `scripts/lumos`。我不判 major,因為專案本來就是各自複本加守衛的形狀。

## 三問

1. **分層與依賴方向:對齊。**
   - 新碼都在各掛鉤自己的取根函式裡(`_hookevent.py:_root_from_cwd`、`ci-status-hook.py:_repo_root`、`lumos-entry-hook.py:_repo_root`、`impact-hook.py:_common`、`check-graph-sync.py:542`),沒有新增跨層呼叫。
   - `scripts/lumos` 取路徑的點都過 `_git_line`:`27841`、`36934`、`37036`、`37103`、`37296`、`41539`、`45331`、`45371`、`53837`、`59208`。
   - 例外是 `_wt_changed_nofilter` 裡的 `t[:-1] if t.endswith(b"\n")`(`scripts/lumos:45198-45199`)和 `removesuffix(b"\n")`(`:45254`)。
   - `check-graph-sync.py:372-373` 和 `:430` 有同形的手寫複本。`_git_line` 的 docstring(`scripts/lumos:36899-36900`)明寫這是逐字複本的例外,由 `t_lwt_r3_nofilter_verbatim` 守著。
   - 所以 `scripts/lumos` 裡有三種寫法並存:`_git_line`、`[:-1]` 條件式、`removesuffix`。這是有記載的例外,不是漏改。這三種是否該收斂,我標 ⚠ 交編排者,不硬判。

2. **命名與錯誤處理:對齊(只有 A1 的註解問題)。**
   - 掛鉤的錯誤處理沿用原本的形狀:`ci-status-hook.py:33-34` 與 `lumos-entry-hook.py:27-28` 是 `returncode == 0 and out` 才回 `Path`,`_hookevent.py:152` 失敗回 None。去尾以外沒改。
   - 測試檔的 `_gp_` 前綴符合既有慣例:同檔有 `_sg`、`_ckp`、`_mk`、`_kt` 等短前綴加底線的模組層小函式。
   - 函式內 `import ast as _ast` 與既有守衛(`test_lumos.py:15655`、`:9885`、`:17514`)一致。
   - 結構上有一點不同:既有守衛把 ast 邏輯寫在 `t_` 函式裡。新的 14 個小函式是模組層,因為推送閘複雜度上限 10 要拆小。我認為這是被規則逼出來的,不算不一致。

3. **第二種做法:沒有新的第二種做法(僅 A1 minor)。**
   - 守衛換成 ast 版,沒有留下舊的逐行正則並行。`_git_path_guard_files` 的覆蓋範圍(`scripts/lumos` 加 `scripts/hooks/claude/*.py`)是單一入口。
   - 取路徑的手寫去尾在掛鉤端各自一份,與專案既有的「掛鉤逐份複本加守衛」形狀相同。

## 已驗與未驗範圍

已驗(修後版本 `2bcc74d84`,我在 repo 路徑讀、跑,沒動工作樹):
- G1 preserve:用 `_git_path_strip_sites_in_repo()` 掃 `scripts/lumos` 與 `scripts/hooks/claude/*.py` 真檔,結果是 `[]`(0 筆誤報)。
- G1 repair:用 `r=_lens_git('.','--show-toplevel') if a else None` 加 `root=Path(r.stdout.strip())` 這個條件式綁定案例,修後版本點到 `src:3: r.stdout.strip()`。
- 我自己 grep 了 `scripts/hooks/claude/*.py` 的 `removesuffix` 與 `_git_line`,五處掛鉤取路徑都是只去一個換行。

未驗:
- 沒有對修前版本 `fcc5be04b` 在臨時 clone 跑同一案例,所以 G1 的「修前會漏、修後會抓」只有修後那一邊的證據,歸因為未判定。
- 筆記部分(Issues、`lumos-cli-lifecycle` WHY 行)和 slim/shell 掛鉤七支的列舉,我沒逐項核對。
- 沒跑測試。

不對齊共 1 條,其中 major 0 條

臨時目錄 `/tmp/lumos-seat-work/code-取git路徑只去一個換行/架構對齊-sonnet` 已照派工詞的字面指令刪除。
