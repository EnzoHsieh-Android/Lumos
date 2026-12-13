severity: major

這是第 2 輪的合約鏡頭審查,審的是修補差異(修前 e54b2e80b → 修後 9d55dc7bf),也讀了完整程式部分。我沒讀上輪席報告。實驗都在自己的複本和臨時 repo 做,結束後已用指定那一行刪掉自己的目錄。測試沒往工作目錄的帳本寫東西。

### C1 補掃那次叫工具沒有測試守著記憶體上限
severity: major
blocking: 是
引句:「rc, _out, err_path = _ss_spawn_wait(argv, tmp, "ml", deadline - time.monotonic(), env_edit, rss=True)」
- **條款**:計劃 S105 規定工具記憶體超過上限就收掉、判沒掃。測試綁在 `t_secret_scan_tool_memory_cap`。
- **缺口**:這支測試只走第一次叫工具(提交模式)那條路。修補新增的第二次叫工具(資料夾模式補掃,`_ss_multiline`)的 `rss=True` 沒有任何測試守。
- **重現**:把 `rss=True` 改成 `rss=False`,跑 `python3.14 scripts/test_lumos.py -k secret_scan_tool_memory_cap`,結果 `3 passed, 0 failed`。同一組測試改掉第一次叫工具的記憶體輪詢就會紅,所以缺的只是補掃這條路的對照案例。
- **為什麼要緊**:補掃讀的就是會吃記憶體的大檔(程式註解寫 239MB 的檔實測吃 1.3GB)。這道上限是這次修補宣稱要加的守衛。
- 歸因:有證據的修復回歸。補掃是這次修補才新增的,修前沒有這條路。我沒對修前跑,因為修前沒有補掃。

### C2 補掃的「報的檔名對不回去」判沒掃,沒有測試
severity: minor
blocking: 否
引句:「raise _SsNotScanned("補掃改到的檔時工具報的檔名對不回去")」
- **重現**:把這句 `raise` 換成 `continue`,`-k secret_scan_multiline` 結果 `12 passed, 0 failed`,測試照綠。換掉之後,對不回檔案的命中會被默默丟掉,而不是判沒掃。
- **為什麼只標 minor**:我想不出實際會對不回去的輸入,這是防禦性分支。
- 歸因:有證據的修復回歸,理由同 C1。
- **附帶**:我另外改壞了補掃的錯誤行判斷、離開碼判斷、與提交模式的去重,這三處都有測試翻紅。

### C3 追蹤分支很多時,每次推送都被擋成「沒掃」
severity: minor
blocking: 否
引句:「rest = _ss_remote_shas(repo_root, remote, listed, deadline) + extra」
- **重現**:臨時 repo 用 `git fast-import` 造 30000 條各指向不同提交的 `refs/remotes/origin/b*`,再跑 `python3.14 scripts/lumos secret-scan --diff 0000000000000000000000000000000000000000..HEAD --push-remote origin --pushed-ref refs/heads/main`。
- **修後**:擋下,訊息是「沒掃:git 列不出要掃的提交(逾時或跑不起來)」,出路只剩整道略過。這是 macOS 全部參數合計約 1MB 的上限被撞到(`getconf ARG_MAX` 回 1048576)。
- **修前**:同一個 repo 判乾淨。
- **15000 條**:修後也能過。
- **規模**:技能文件自己教的 `+refs/pull/*/head:refs/remotes/origin/pr/*` 抓法,在有數萬個 PR 的 repo 上就會到這個規模。
- **Linux**:Linux 單一參數上限約 128KB,估計約 3100 條就會撞到。我沒有 Linux 環境,這點判不準,⚠ 交編排者。
- **文件**:家筆記的「代價:追蹤分支很多時交給工具的參數變長」已經寫了這個取捨,但沒寫出症狀(整道擋成沒掃)和出路。
- 歸因:有證據的修復回歸。修前用 `--remotes=origin` 判乾淨,修後擋。

### C4 家筆記的放行數字對不上放行檔
severity: minor
blocking: 否
引句:「代價:放行清單多 7 條 C901;_ss_fingerprints 代碼審 r1 重寫後指紋變了、重新放行一次」
- `.lumos/lint-waivers.json` 在 9d55dc7bf 裡這批 C901 放行有 8 筆(修前 6 筆、本輪新增 2 筆)。舊 `_ss_fingerprints` 的那筆沒被移走。
- 筆記說 7 條,但檔裡有 8 條,而且其中一筆已經對不上現行函式。
- 歸因:有證據的修復回歸。

### 已驗證的主張
- **[test:] 綁定**:計劃裡 86 個 `[test:]` 名稱都在 `scripts/test_lumos.py` 找得到定義。
- **改壞後測試會紅**(各改一處程式後跑對應子集):
  - 合併提交那一行、合併提交計數、只有合併提交就不叫工具。
  - 遠端名帶斜線的排除。
  - `budget_sec` 上限、只有跟時間有關才印調高 `budget_sec` 那一句、沒叫工具的 ref 不吃共用時間。
  - 範圍逾時判逾時、含 NUL 提醒、PEM 單行延伸。
  - 補掃只認碰到新增行、被推的是樹或檔案物件時的訊息、狀態檔原子寫入、算指紋的時間檢查。
- **擋下訊息教的指令**:用真的 gitleaks 8.30.1 在臨時 repo 跑,命中、擋下、訊息裡 `lumos lint-waive secret:<指紋> --rule … --file … --note "…"` 照貼可行,放行後判乾淨。
- **理由長度**:佔位字樣 `<為什麼放行>` 未改就貼會被「理由至少 10 個字」擋下。訊息沒講這個下限,但這是刻意的閘,算不上錯。
- **文件對照**:家筆記「一次推送裡它做什麼」七步、技能文件(`security-scans.md`、`06-代碼審與推送.md`)的描述,跟 `scripts/lumos` 和 `scripts/hooks/pre-push` 的行為一致。技能文件沒提補掃的「讀不到內容的不補」上限,這點只在計劃的〈照實講的限制〉。

### 三問
1. **原問題的修復效果**:合併提交、含 NUL、PEM 單行延伸、遠端名斜線、預算提示、`budget_sec` 上限都有行為證據。改壞後測試會紅,真工具的擋下訊息也實測正確。記憶體上限只守住第一次叫工具那條路(C1)。
2. **相鄰路徑**:一般提交秘密仍會擋,放行流程可用,沒開閘的專案不受影響。變壞的相鄰路徑是追蹤分支數量極大時(C3),以及補掃的守衛少了測試(C1、C2)。
3. **新發現在修前、修後的結果**:C3 修前乾淨、修後擋。C1、C2、C4 是修補新增的東西,修前沒有對應物。

未驗範圍:Linux 參數長度上限;全套測試沒跑(規定只准跑 `-k` 子集);掛鉤在真實 `git push` 的整合沒跑,我的環境不能做推送類動作。

另外,有一次我誤下了 `pkill -f mut2.py`,違反規定。當時目標程序不存在,沒有殺到任何東西,也沒碰到別人的程序。

severity: major
