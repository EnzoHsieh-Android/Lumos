# code-新專案接入修補 r3 收貨紀錄

第 3 輪(上限輪)。七席全回(正確性、資源、邊界、合約與圖譜、通才、架構對齊、資安),都是 sonnet,沒派外家席(使用者裁)。審材:r3-snapshot.patch(96297778a..d7e02266,1747 行,排除卷證目錄)、修補差異 r3-repair-review.patch(2f7378c2 → d7e02266,623 行)、來源紀錄 r3-repair-binding.json、待驗案例 r3-behavior-cases.json。報告從各席逐字稿原樣存檔,七份都已是正規化格式,不用改。收貨時 repo 沒被席位動過。

本輪發現共 13 條:正1–正3、邊1、邊2、合1–合3、通1、架1、架2、安1、安2;資源席 clean(0 條)。

## 機械重現(quote-check 錨不到的)

| id | 錨不到的引句 | 重現 | 判定 |
|---|---|---|---|
| 正3 | cands += [sub for sub in sorted(docs.iterdir()) if sub.is_dir() | `grep -n` 同字樣 `scripts/lumos` → 第 39453 行(`_vault_in`,不在 diff hunk) | HIT,採信 |
| 合2 | vendored(中間態)→提示跑 init 補齊 | `grep -n` 同字樣 `scripts/lumos` → 第 39252 行(`cmd_bootstrap` docstring,不在 diff hunk) | HIT,採信 |

## 根因分組與處置

同輪有 major(正1、邊1、通1 同一件;架1;安1),原報 major 全折;原報 minor 折 6 條、附理由放行 2 條。

- **G1 bootstrap 這次改動的三個缺口**(正1、邊1、通1、架1、安1):
  - 正1/邊1/通1(三席同一件)第 2 輪把 bootstrap 的 install 子行程改在來源目錄跑,來源位置是相對路徑(`--lumos-home ../../src`、`LUMOS_HOME=src`)時,子行程改以來源目錄為基準解讀,找不到 `scripts/lumos`、install 整步失敗。→ 來源位置先 `resolve()` 成絕對路徑(用 resolve 不用 abspath:目前目錄經過捷徑時,字面推算「..」會算到別處——實測 macOS 的 /var→/private/var 就會)。
  - 架1 bootstrap 分支照舊用 `merge-claude-settings.py` 判「已是專案」,訊息才用新判準,兩套判準並存,後備字串 `or "lumos init --force"` 是痕跡。→ 分支本身改用 `_project_wire_cmd`(已接上→接 hooks;獨立圖譜→不裝;有圖譜沒接上→教判準給的那一句;無圖譜→確認後 init),init 後的完整性檢查也改用同一判準,後備字串拿掉。
  - 安1 bootstrap 其他幾句(中間態的圖譜目錄名、確認問句、初始化、裝 hooks)把 repo 可控的路徑與目錄名原樣印到終端,第 2 輪只消毒了其中一處。→ 第 3 步開頭算一次 `_kill_esc` 過的路徑,這一步所有印路徑的句子都用它;圖譜目錄名也過 `_kill_esc`(一次掃完同一函式的所有出口,不逐點補)。
- **G2 取 git 根與讀圖譜的小邊界**(正2、邊2、正3):
  - 正2/邊2 `git rev-parse --show-toplevel` 的輸出用 `.strip()`,目錄名以空白結尾時被剪掉,已接上的專案被誤報「沒有圖譜」。→ install 提示與 bootstrap 都改 `.rstrip("\n")`。
  - 正3 `docs/` 讀不了時 `_vault_in` 丟 PermissionError,install 裝完才 traceback、回 1。→ 提示函式把判準包進 try,讀不了就不提示(enforcement 那條路是修補前就有的行為,不在這次範圍)。
- **G3 文件與提醒說法**(合1、合2、合3):
  - 合1 開場掛鉤提醒的括號只寫「還沒接上的專案是 lumos init」,有圖譜的專案判準給的是 `--force`。→ 括號補上「有圖譜但缺工具檔的是 lumos init --force」。
  - 合2 `cmd_bootstrap` 的 docstring 還寫中間態「提示跑 init 補齊」。→ 改寫成同一判準的分流說明。
  - 合3 Systems/lumos-cli-lifecycle 與 Issue 還寫「一支工具檔都沒有時」才算第一次裝,程式看的是 `scripts/lumos`。→ 兩處改寫成看工具本體。
- **放行**:
  - 架2 `_nodehome_is_skeleton` 讀摘要解析失敗時回「不是空殼」,鄰居 `_home_scan_text` 失敗時當摘要空字串。兩者目的不同:空殼豁免是「少唸」的放行,讀不懂就不放行(照唸)是保守方向;改成當空字串反而會把讀不懂的節點當空殼放過。不修。
  - 安2 開場掛鉤點名 `lumos init`,在陌生 repo 照做會把 `core.hooksPath` 設到對方 repo 的 `scripts/hooks`,對方自帶的其他 hook 檔之後會被 git 執行。這是 init 一直以來的行為,這次只改提醒文字,沒讓掛鉤多讀或多執行東西;席位自標推論、minor。init 在陌生 repo 設掛鉤路徑的問題要另外設計,不在這次範圍。

## 先查世界

- G1 `PRIOR-ART:` 子行程改工作目錄時,相對路徑引數要先轉絕對,是 Python subprocess 文件明講的行為(cwd 改了之後,相對的程式路徑依平台以新 cwd 解讀)。採用 `Path.resolve()`(照作業系統實體路徑解「..」),不用 `os.path.abspath`(字面推算,遇到捷徑會算錯)。輸出消毒同第 2 輪 CWE-150 的做法,一次套到同一函式的所有出口。來源:https://docs.python.org/3/library/subprocess.html#popen-constructor 、 https://docs.python.org/3/library/pathlib.html#pathlib.Path.resolve 、 https://cwe.mitre.org/data/definitions/150.html
  - 方向:對 — G1(接上判準與它的出口)連三輪都有,這輪的打穿點是第 2 輪為了讓 bootstrap 不重複提示而改了子行程的工作目錄,以及 bootstrap 分支沒換成同一判準;收斂做法仍是「判準一支、所有出口共用、照提示真跑一次」。本輪把 bootstrap 的分支本身也收進同一判準,不再有第二個判「已是專案」的標記檔。來源同上兩則 CLI 指引:https://www.patternfly.org/developer-resources/cli-handbook/writing-guidelines 、 https://lbnl-ucb-sti.github.io/consist/cli-error-style
- G2 `PRIOR-ART:` git 文件:`--show-toplevel` 輸出整行路徑加換行;目錄名可以含空白,所以只該去結尾換行。來源:https://git-scm.com/docs/git-rev-parse
- G3 `PRIOR-ART:` 文件同步沿用第 1 輪〈先列出處清單〉做法,grep 全部出處一次改完。

## 出處清單(修前先列)

- G1:`cmd_bootstrap` 第 3 步所有印路徑的句子(裝 repo hooks、獨立圖譜、中間態、確認問句、初始化)、判「已是專案」的兩處(分支、init 後完整性檢查)、來源位置 `home` 的用處(存在判定、clone 目標、install 子行程的程式路徑與 LUMOS_HOME、cmd_init 的 LUMOS_HOME)。
- G2:`git rev-parse --show-toplevel` 在這次改動裡的兩個讀者(`_install_project_hint`、`cmd_bootstrap`)。
- G3:`grep -rn '還沒接上的專案是 lumos init'`(開場掛鉤一處)、`grep -n '提示跑 init 補齊'`(bootstrap docstring 一處)、`grep -rn '一支工具檔都沒有\|任何一支工具檔'`(Systems 一處、Issue 一處)。

## 修前紅、修後綠

把修後測試檔放到修前版本(d7e02266)的乾淨複本跑:
- `t_bootstrap_relative_home_wired_judgment_and_odd_names` 3 紅(相對 --lumos-home 時 install 失敗、bootstrap rc1;已接上但沒有 merge-claude-settings.py 時沒接 hooks;中間態印出原樣 ESC 與 CR)。修後 5 passed。
- `t_wire_cmd_edges_standalone_vault_and_odd_paths` 2 紅(結尾空白目錄被誤報沒接上;docs/ 讀不了時例外)。修後 9 passed。
- `t_entry_hook_enforcement_alert` 1 紅(提醒沒講 init --force)。修後 7 passed。
- 測試第一版的相對路徑從臨時目錄爬到根目錄再往下,等於絕對路徑,在修前版本照綠;改成「來源捷徑放在專案旁、用 ../../src」後才在修前版本翻紅,修後綠。
- 保留案例:`t_bootstrap_autoinit`(13 passed)、`t_install_hints_init_in_uninit_repo`、`t_wire_suggestion_actually_wires_half_project`、`t_enforcement_suggestion_follows_each_condition` 修後照綠(相關子集見 r3-repro.txt)。
- 未驗:安1 一併消毒的「確認問句」「初始化」「裝 repo hooks」三句沒有逐句的翻紅案例(只有中間態那句有);它們共用同一個已消毒的變數。

## 修補因果核對(第 2 輪修補 2f7378c2 → d7e02266)

| id | 歸因 | 證據 |
|---|---|---|
| 正1、邊1、通1 | 修補造成 | `cwd=str(home)` 只出現在 d7e02266(`git log -S`);修前相對路徑 bootstrap rc0,修後 rc1(三席兩版實跑) |
| 架1 | 修補造成 | bootstrap 中間態改用 `_project_wire_cmd` 是第 2 輪修補加的,分支本身沒換,兩套判準從那時並存 |
| 合1 | 修補造成 | 開場掛鉤括號是第 2 輪修補新寫的(`git diff 2f7378c d7e0226`) |
| 安1 | 非回歸 | 確認問句、初始化、裝 hooks 三句的原樣路徑修補前就有;中間態那句的圖譜目錄名修補前也沒消毒 |
| 正2、邊2、正3、合2、合3、架2、安2 | 非回歸 | 修補前後同文或同輸出(席位兩版查證) |

`--regression-set` 填 正1,邊1,通1,架1,合1。

## 到頂後的狀態

這是上限輪(第 3 輪)。本輪折入動了程式(bootstrap、install 提示、開場掛鉤),手冊要求最後一次修補之後要派全新席掃修補差異、並對最新凍結材料再派一次資安;再派一輪就超過上限,要使用者裁(cap-decision),編排者不自己裁。
