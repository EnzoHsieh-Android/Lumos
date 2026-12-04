severity: major

1. 相對路徑的來源目錄會讓 bootstrap 第 2 步的 install 找不到 `scripts/lumos`。
severity: major
blocking: 是
引句:「                         cwd=str(home)).returncode    # 在來源目錄跑:專案層歸下面第 3 步,install 結尾不再對同一個專案另提示一次」
file: `scripts/lumos:39295`
失敗場景:`cmd_bootstrap` 的 `home` 只做 `.expanduser()`,沒有 `resolve()`(`scripts/lumos:39259-39260`)。子行程的指令是 `str(home / "scripts" / "lumos")`,這次又加了 `cwd=str(home)`。`--lumos-home repo` 或 `LUMOS_HOME=repo` 這種相對路徑,會變成相對於來源目錄解析,實際找的是 `repo/repo/scripts/lumos`。同一份 `LUMOS_HOME=str(home)` 環境變數傳給子行程,也會被當成相對於新 cwd。
重現(臨時 HOME,來源 clone 在 `repo/`,從它的上一層目錄跑):
- 修前 `2f7378c2`:`python3.14 before/scripts/lumos bootstrap --lumos-home before </dev/null`。第 2 步印出「覆寫安裝: …/before/scripts/lumos」,沒有失敗訊息。
- 修後 `d7e02266`:同樣指令換成 `repo`,印出 `can't open file '…/repo/repo/scripts/lumos'`、「提醒:重新安裝(install --force)失敗,回傳碼 2」、「✗ bootstrap 部分失敗:install」。
- `LUMOS_HOME=repo python3.14 repo/scripts/lumos bootstrap </dev/null` 結果相同。
- 我另外用從專案目錄跑、`../repo` 這種形式試過,它剛好指到同一個目錄所以不會壞。這解釋了為什麼現有 `t_bootstrap_autoinit` 全過:測試用的路徑是絕對路徑,這個角落沒人測。
歸因:有證據的修復回歸。修前相對路徑照樣能裝,是新加的 `cwd=` 弄壞的。修法是子行程用 `home.resolve()`,或不設 `cwd`、改成在 install 端避免重複提示。

---

- 圖譜鏡頭:`lumos-cli-lifecycle.md` 的 ★INVARIANT★(`t_reinject_preserves_outside`)管的是 re-inject 保留 sentinel 之外的內容。這次改動沒有碰 `_reinject_all` 或 sentinel,我沒看到牽連。`lumos-cli-read.md`(search 排除 superseded)與 `guard-kill.md` 的合約也沒有被碰到。其他固定席節點都是只列名或「家」,我沒有逐篇對照。
- `lumos-cli-lifecycle.md` 刪掉的那行「KEY:vendor 結尾 diff 自癒——…(installer 漏檔的安全網)」不是合約行,改成 WHY 行沒有毀掉合約。
- 表態記錄:`py-eventloop` 與 `py-parallel` 我同意不適用。`py-external` 寫「唯一的外部呼叫是 ast-grep」,但這份 diff 新增了兩處 `git rev-parse` 子行程。`_install_project_hint` 帶 10 秒逾時,bootstrap 步驟 3 的 `check_output` 沒帶逾時,這是原有寫法。這不影響行為,只是表態文字不精確。
- manifest 鏡頭:我沒有跑 `lumos lint-new`,也沒有逐行核對 ruff 的整檔既有告警。

總結:三個問題的答案

- ① 原問題的修復效果,各自有行為證據:
  - install 結尾提示:我自己建了無圖譜與非 git 兩種現場,看到提示只出現在該出現的現場。
  - enforcement 改建議、bootstrap 中間態、獨立圖譜 repo、錨點清單、`.gradle.kts` 跳過、工具檔訊息分三種、lint-new no-config 的說明:我沒有逐一在乾淨現場重跑修前修後,只確認作者的配對測試通過,例如 `t_wire_cmd_edges` 與 `t_vendor_message` 的 `-k` 子集全過。這只算測試通過,不算問題已解決的證據。
  - 未判定的修復證據:範本空殼節點不唸那條(`_nodehome_is_skeleton`)。我在臨時專案用 `note-shape` 試跑,修前修後都沒有輸出,所以沒法用這條路徑區分兩版。
- ② 修補處的正常、錯誤與相鄰呼叫路徑:
  - 已驗正常路徑:絕對路徑的 `--lumos-home` 下 bootstrap 與 install 正常。
  - 已驗錯誤路徑:相對路徑的 `--lumos-home` 或 `LUMOS_HOME` 壞了,見上方第 1 條。
  - 已驗相鄰路徑:`ANCHOR_FILES` 與 `_VENDORED_ALL` 的差集只有 `scripts/test_autonomous_loop.py`,所以消費專案的錨點清單沒有誤砍其他錨點。
  - 已驗呼叫端:`cmd_install` 只有一處呼叫端,舊字樣「補齊 installer 漏的」除了卷證外沒有別處引用。
  - 已知 Issue(未判為新發現):`lumos enforcement` 在專案層齊了(有圖譜、`scripts/lumos`、CLAUDE.md)但掛鉤沒設的現場,仍建議 `install --force`,照做接不上。作者已另立 open Issue 並寫了繞法,不算新洞。
- ③ 新發現的同一案例在修前、修後:第 1 條,修前相對路徑 bootstrap 成功,修後 install 回傳碼 2。
- 未驗範圍:
  - Windows 路徑。
  - 提交前提醒在真實 hook 下的輸出。
  - `.gradle.kts` 跳過對 init 骨架推測的影響:Issue 筆記自己寫了「只有建置腳本、沒有 .kt 時不再猜出 Android / Kotlin」,我沒有實測這個現場。
  - `_install_project_hint` 在 `docs` 不可讀時的行為:修前修後都會 traceback,所以不算這次造成的。

總結:最高等級 major
