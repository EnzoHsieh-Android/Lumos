severity: major

我只讀了 repo 和快照,沒建任何暫存目錄,所以不需要跑刪除指令。

**1. 分層與依賴方向:大致對齊,有一處沒寫清楚**
- 對齊:
  - 新指令放 `scripts/lumos`,產物寫卷證檔。標記行由掛鉤轉成旗標,再交給 `dispatch-lens` 組段,走向跟 spec-freeze 到 `LUMOS-SPEC:` 到掛鉤到 `--spec` 同一條線(`scripts/lumos:79464`、`scripts/hooks/claude/dispatch-lens-hook.py:30`)。
  - 讀檔沿用 `_repo_walk_lstat` 和 `_spec_freeze_lstat`(`scripts/lumos:79315`、`scripts/lumos:78677`)。
  - 借子程序登記表用 `_lint_wt_begin(handler=False)`,跟 choice-kill 的做法一致(`scripts/lumos:89556`)。
  - 範圍檢查的 rc 2 和 rc 4 跟 `dispatch-lens` 一致(`scripts/lumos:78325-78329`)。
  - 掛鉤只轉旗標、不跑掃描,也沒有跨層直呼。
- 沒寫清楚:四個來源裡,新增告警閘明講呼叫函式 `_lint_new_verdict`,其餘三個寫成「呼叫 `lumos secret-scan --json`」「`pitfalls --diff … --json`」「`impact --diff … --json`」。這看不出是開子程序,還是用 `contextlib.redirect_stdout` 呼叫 `cmd_*`。既有的 `cmd_dispatch_lens_arm` 是後者(`scripts/lumos:77671`)。我判不準,見 ⚠ A。

**2. 命名與錯誤處理:大體對齊,有三處偏差**
- 對齊:
  - 新指令用連字號(`evidence-pack`),跟 `spec-freeze`、`dispatch-lens` 同一種。
  - 標記行 `LUMOS-EVIDENCE:` 比照 `LUMOS-SPEC:`。
  - 原因代碼另立一組、不併進 `_LENS_FAIL_CODES`,理由合理。
  - 設定鍵 `evidence_pack.gate` 的形狀跟 `note_lint.gate`、`node_home.gate`、`secret_scan.gate` 一致。
- 偏差見下面的 finding 4、5。另外 `LUMOS-EVIDENCE` 的「證據」跟既有的安全證據閘(`lumos-evidence-v1` 圍欄、`required_evidence`,`scripts/lumos:7774`、`scripts/lumos:7879`)是同一個字、不同東西,見 ⚠ B。

**3. 第二種做法:有兩處,一處是 major**
- finding 1:寫檔用硬連結。
- finding 2:`--out` 的路徑檢查沒寫明沿用既有那套。
- finding 3:SIGTERM 兩段式處理寫成「另裝」,沒寫明沿用既有的。

**4. 落點:合理**
- `Systems/證據包` 新開是對的:它管的是新指令(產生端),跟 `Systems/派工鏡頭` 不同。派工鏡頭的 responsibility 現在管「派工詞附參考資料、spec-freeze」(`docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md` 檔頭),不含新指令。
- `--evidence` 在 `dispatch-lens` 組前置段,屬於派工鏡頭,該寫進既有那篇。
- 掛鉤改動寫進 `Systems/codex-harness`,它的 `about_code` 列了 `dispatch-lens-hook.py`。
- 以上三個落點跟既有的家一致。

**1. 寫檔改用硬連結,是第二套原子寫入**
severity: major
blocking: 是
file: `scripts/lumos:35041`
引句:「先寫暫存檔、再用硬連結建目標(目標已存在就失敗、不覆蓋)」
- `_write_bytes_atomic` 的 docstring 明寫「要位元組逐一相同的寫入(spec-freeze 的凍結快照)直接用這支,不另寫一份原子寫入」。
- 它用 `O_EXCL` 建暫存檔、再 `os.replace`。spec-freeze 的 `--out` 也是這樣寫,先用 `_spec_freeze_out_ok` 比對再寫(`scripts/lumos:79396-79416`)。
- 這份計劃改成 `link(2)` 目標已存在就失敗。`scripts/lumos` 裡找不到 `os.link(` 的用法,等於引入一套新的寫檔規則。
- 它想解的是併發下「內容不同只有一個成功」。這個需求 spec-freeze 的 `--out` 同樣有(先比對、再 replace,中間有空窗),卻沒另寫一套。
- 要處理:二選一。要嘛沿用 `_write_bytes_atomic` 加 `_spec_freeze_out_ok` 那套比對,把併發空窗列為已知邊界。要嘛把硬連結做成共用函式、讓 spec-freeze 一起改,不要只有 evidence-pack 一條路走特例。

**2. `--out` 路徑檢查沒寫明沿用,有重寫一份的風險**
severity: minor
blocking: 否
file: `scripts/lumos:79329`
引句:「`--out` 只收執行所在 repo 的 `governance/review-reports/` 底下」
- 這條規則 `_spec_freeze_out_path` 和 `_spec_freeze_check_out` 已經實作,含逐段 lstat、擋符號連結和 `.git`。計劃讀檔那邊明說沿用,寫檔這邊沒說。
- spec-freeze 失敗時有 `_SPEC_FREEZE_FAIL_CODES` 登記表,`--json` 印 `freeze_fail`(`scripts/lumos:79271`)。計劃的 evidence-pack 只講 rc 2 和 rc 4,沒有失敗代碼表。
- 要處理:計劃裡指名沿用哪幾支函式,並說明失敗代碼怎麼印。

**3. SIGTERM 兩段式處理寫成「另裝」,既有的已有同一套**
severity: minor
blocking: 否
file: `scripts/lumos:83638`
引句:「SIGTERM 另裝兩段式處理(第一次轉成例外走 finally 收掉登記的群組與暫存」
- 既有的 `_situation_rule_signals` 就是這個行為:第一個訊號轉 `KeyboardInterrupt`,第二個強制結束,還能設 `force_rc`。`_lint_new_run_projects` 已經在用它(`scripts/lumos:49147`)。
- 計劃的描述跟它一模一樣,卻沒指名沿用,而且用「另裝」。照字面做可能會寫出第三個處理器。
- `_lint_wt_begin` 的 docstring 說「主程式原本沒有訊號處理器,這是新慣例」(`scripts/lumos:46599`)。兩段式已經存在,這句已過時,但不影響結論。
- 要處理:改寫成「`_lint_wt_begin(handler=False)` 加 `_situation_rule_signals(...)`」,並指定 `force_rc`。既有的 130 是為了避免被推送前掛鉤當工具出錯而放行。

**4. 設定開關只有 on/off,也沒寫預設值**
severity: minor
blocking: 否
file: `scripts/lumos:13228`
引句:「值 on/off(比照既有 `note_lint.gate` 等區塊的形狀)」
- `_note_lint_config` 回傳 `{"mode", "warnings"}`,有 on、warn、off 三態,預設 warn。壞檔、捷徑檔、看不懂的值都會出警告。`_nodehome_config` 同形。
- 計劃只寫 on/off,沒寫預設值、也沒寫壞設定怎麼辦。
- 此外 `.gate` 在既有鍵裡表示「擋不擋」,這裡是「附不附」。名稱不算錯,但語意稍有出入。
- 要處理:寫明預設值和壞設定的處理,沿用 `_xxx_config` 的 `{"mode","warnings"}` 形狀。

**5. 失敗原因代碼表缺同步守衛,標記值的寫法也跟既有不同**
severity: minor
blocking: 否
file: `scripts/hooks/claude/dispatch-lens-hook.py:59`
引句:「原因代碼另立 `_LENS_EVIDENCE_FAIL_CODES`(不併進 `_LENS_FAIL_CODES`」
- 既有做法有守衛測試 `t_dispatch_lens_fail_codes_match_hook`,要求兩邊鍵集合相等(見 `scripts/lumos:78272` 的註解)。
- 計劃另立一組代碼和對應句表,但驗收條款 S10 到 S19 沒有同類的相等測試。
- 傳遞方式也不一致:既有失敗走 JSON 的 `lens_fail` 單一鍵,「新增原因加代碼,不加鍵」(`scripts/lumos:78283`)。計劃卻寫「附一行『證據包沒附上』與原因代碼」。這是 lumos 直接印文字,還是印 JSON 代碼由掛鉤查表?讀起來兩種都像,見 ⚠ C。
- 標記行的值取到行尾、路徑可含空白,`ROLE_RE`、`SPEC_RE` 都是 `\S+`(`dispatch-lens-hook.py:30`)。這點跟既有不同,但有理由。不過 `spec-freeze` 的路徑規則本來就擋空白(`_spec_commit_path_bad`),兩邊會不一致。
- 要處理:補一條鍵集合相等的測試,並寫明失敗原因怎麼送進派工詞。

**判不準,交編排者**
- ⚠ A:`secret-scan`、`pitfalls`、`impact` 的三個來源,是開子程序還是函式呼叫加 `redirect_stdout`?既有兩種做法都有,我不硬判。計劃要寫明選哪個。
- ⚠ B:`LUMOS-EVIDENCE`、`evidence_pack` 和既有的安全證據閘、`lumos-android-evidence`(技能)是同一個字、不同東西。這不構成結構問題,但容易讓後人搜尋時混在一起。
- ⚠ C:finding 5 的失敗代碼傳遞方式,計劃本身沒寫清楚,我無法判定是否對齊。

不對齊共 5 條,其中 major 1 條
