severity: minor

只有三條輕微發現。上一輪三條的主要情境都修好了;這次修補另外帶進兩個窄範圍的回歸(F1、F2),還有一個修前就漏的同類情境(F3)。沒有可執行任意碼、密鑰外露或繞過權限的洞。

## 發現

### F1:`lumos init` 走的啟用路徑沒有清掛鉤變數,非 git 資料夾與子資料夾也會被啟用
severity: minor
blocking: 否
引句:「r = _lens_git(root, "rev-parse", "--show-prefix")」
依據:修前修後實跑。這次把 `_ledger_enable_blocked` 的 `rev-parse` 和 `_ledger_enable` 的 `status` 兩處 `unset=` 拿掉,改靠 `cmd_ledger` 入口清;但 `_scaffold_project` 直接呼叫 `_ledger_enable(root)`,不經那個入口。

攻擊路徑:
- **誰**:照常操作的使用者或 AI。
- **從哪**:`lumos init --no-hooks --name demo`。
- **送什麼**:shell 或掛鉤殘留的 `GIT_DIR=<別的 repo>/.git`,目標是非 git 資料夾,或某個 repo 的子資料夾。
- **拿到什麼**:「不在 git 裡就拒絕」「只支援 repo 根」兩道守衛被走過。非 git 資料夾裡連被忽略的本機帳也一起啟用,因為忽略查詢仍會清變數,問不出答案就當沒忽略。

實跑結果:

| 情境 | 修前 | 修後 |
|---|---|---|
| 非 git 資料夾加殘留 `GIT_DIR`,是否建出 `docs/.ledger/FORMAT` | 沒有 | 有 |
| 子資料夾加殘留 `GIT_DIR` | 沒有 | 有 |

後果(非 git 那種):之後 `git init`,再跑 `lumos canary record none --findings 0`:
- 修前寫進 `docs/.canary-log.jsonl`,被 `docs/.gitignore` 忽略。
- 修後寫進 `docs/.ledger/canary/<分段>.jsonl`,`git status` 列為 `??`。本來只留本機的審查紀錄會跟著提交出去。

歸因:有證據的修復回歸。
修法:這兩處補回 `unset=_ledger_inherited(root)`,並補一條走 `init` 的測試(現有 S12 只走 `ledger enable`)。

### F2:相對路徑的 `GIT_WORK_TREE` 會讓別人的 `GIT_DIR` 被當成專案自己的
severity: minor
blocking: 否
引句:「if tree and os.environ.get("GIT_DIR") and not os.path.lexists(Path(root) / ".git") and os.path.realpath(Path(root) / tree) == os.path.realpath(root):」
依據:修前修後實跑。`Path(root) / "."` 永遠等於 `root`。另外確認過,`git --git-dir=.git --work-tree=. commit` 時掛鉤拿到的正是 `GIT_DIR=.git GIT_WORK_TREE=.`。

攻擊路徑:
- **誰**:照常操作的使用者或 AI。
- **從哪**:上面那種 git 指令觸發的掛鉤裡,對子資料夾專案讀帳。
- **送什麼**:`GIT_DIR=.git`、`GIT_WORK_TREE=.`,子資料夾裡少了一個分段。
- **拿到什麼**:缺分段檢查不報,只讀到舊帳。

實跑 `lumos ledger cat canary --repo <repo>/sub`:

| 環境 | 修前 | 修後 |
|---|---|---|
| `GIT_DIR=.git GIT_WORK_TREE=.`(同一個 repo) | rc 2,點名少 1 個分段 | rc 0,只印舊帳 |
| `GIT_DIR=<別 repo>/.git GIT_WORK_TREE=.` | rc 2 | rc 0 |

影響面窄:子資料夾專案本來就不支援啟用分段,要手動搬移或併入才會有這種帳。支援的版面(repo 根有 `.git`)走不到這個例外。
歸因:有證據的修復回歸。
修法:例外只認絕對路徑的 `GIT_WORK_TREE`(加 `os.path.isabs(tree)`)。

### F3:只靠 `GIT_DIR`、不設 `GIT_WORK_TREE` 的專案,少分段仍然放行
severity: minor
blocking: 否
引句:「不適用:專案根沒有 .git、自己用環境變數指到儲存庫的」
依據:修前修後實跑。筆記寫的是「自己用環境變數指到儲存庫的」都算例外,程式實際要求兩個變數都設,而且路徑字串解開後相等。

攻擊路徑:
- **誰**:用外置 git 目錄的使用者。
- **從哪**:在專案根跑 `lumos ledger cat canary --repo <根>`(各閘走同一支判定)。
- **送什麼**:只設 `GIT_DIR=<store>`,git 會把目前目錄當工作樹;已提交的分段被刪掉。
- **拿到什麼**:rc 0,只印舊帳,缺檔不報。

同類:macOS 上 `GIT_WORK_TREE` 大小寫跟 `--repo` 不同(實跑把 `p` 寫成 `P`),修前修後都是 rc 0。
歸因:有證據的原有漏查(兩版結果相同)。
修法:要嘛把這兩種一起認進例外(用 `os.path.samefile` 比),要嘛把筆記改成「`GIT_DIR` 與 `GIT_WORK_TREE` 都設」。

## 三類逐項
- **①提示注入**:已看,這次修補沒有新增外來文字進派工詞或掛鉤輸出的路。完整改動裡,印檔名走清洗,拿回分段的指令遇控制字元改指整個資料夾,`FORMAT` 的內容不回顯。
- **②越界讀寫與執行**:已看,分段與舊帳的捷徑、硬連結有守衛;掛鉤只多轉印一種固定樣式;沒有新下載網址,沒看到密鑰或信箱。
- **③一步繞過**:F1、F2、F3。

## 三問
1. **原問題修好的行為證據**:
   - ①「`.git` 不在、靠 `GIT_DIR` 加 `GIT_WORK_TREE`」:修前啟用回 2,少分段回 rc 0;修後啟用回 0,少分段回 rc 2。
   - ②`ledger` 指令在別 repo 掛鉤環境:`t_lsplit_foreign_git_env` 10 條全過;我把入口那行清變數拿掉,S14、S12 兩條翻紅。
   - ③筆記:大致對上,`GIT_DIR` 單獨那種不準(F3)。
2. **正常、錯誤與相鄰路徑**:
   - `t_lsplit_seal_on_stage`(含臨時索引)4 條、`t_lsplit_enable_only_on_request` 6 條全過。
   - `GIT_WORK_TREE` 指到別人由上面的 10 條涵蓋;指到別人時判定正確,相對路徑不正確(F2)。
   - 相鄰的 `init` 路徑不成立(F1)。
   - 附加工作樹與 `git commit -- <路徑>` 我沒有另做端到端掛鉤實跑:工作樹根有 `.git` 檔,讀程式判斷走不到例外。
3. **同一案例修前修後**:見各條。

## 固定席節點
我沒有逐篇打開節點讀合約行,以下依這次修補的範圍判斷:只動帳本區的環境變數處理、啟用路徑、一支測試與《分段帳》筆記。

- **會被影響**:`lumos-cli-lifecycle`(`init` 受 F1 影響)。
- **帳讀寫相關,支援版面下不破壞**:`bound-tests-gate`、`lumos-cli-read`、`guard-kill`、`pitfalls-code-loop`、`loop-convergence-recording`、`design-loop`、`canary-audit`、`reversibility-governance-ledger`、`risk-tiered-review`、`cross-family-audit`、`autonomous-iteration-loop`、`審查帳離線統計`、`規格閘`、`judge-severity-gate`、`code-loop守衛main-direct盲區`。
- **修補沒碰到它們的範圍,不破壞**:
  - `測試假綠形態`、`授權與歸屬`、`測試執行器`、`arch-alignment-lens`、`test-quality-handbook`、`anchor-integrity`、`cochange-guard`
  - `lumos-refcheck`、`check-r-guard`、`節點範圍與索引守衛`、`lumos-deinit`、`check-t-sentinel`、`doctor-irreversible-hint`、`core-invariant-baseline`
  - `slim-get-一行安裝`、`slim-install-安裝器`、`slim-uninstall-一行卸載`
- **固定席計劃筆記,修補未改它們描述的行為,不破壞**:
  - `推送前一次列出全部擋下原因`、`回頭重讀指紋不因主線前進失效`、`派工鏡頭可指定目標repo`、`逃逸自動記`
  - `規格閘不把不做節的詞算進風險`、`審查收斂規則`、`前端知識與風險詞`、`雙向門放行`、`末輪修補複看`
  - `規格落成可驗收條件`、`撤掉不做清單不算風險`、`推播附一句重點`、`引用座標依實際換行`、`異常派工單回報輸入錯誤`
- **前 8 篇非固定席**:只有 `帳本拆成分段檔_計劃` 相關,F1 違反它「不在 git 裡拒絕啟用」那句;其餘 7 篇不破壞。

## 涵蓋範圍
- **讀完的**:凍結 patch 裡主程式、測試檔、掛鉤、外部腳本、圖譜筆記、手冊與架構文件的增刪行(抽出後全讀,沒讀上下文行);修補差異全讀。
- **沒逐行讀的**:`.jsonl` 帳本資料、`governance/replay` 與 `governance/reread-verdicts` 的 JSON。只用程式掃過信箱、常見密鑰樣式、網址帶帳密、控制字元、注入字樣、本機路徑(都是 0 筆),帳本另看了摘要欄位。
- **測試**:只跑上述三支 `-k`,沒跑全套。

## 暫存
我的臨時目錄 `/tmp/lumos-seat-work/code-帳本拆成分段檔/資安-sonnet` 已照指令刪除。系統 `$TMPDIR` 底下有幾個 `gctl-run-*`,我分不出哪個是我那次故意翻紅留下的(其他會談也在跑),沒有動。

模型 ID:claude-sonnet-5-6
