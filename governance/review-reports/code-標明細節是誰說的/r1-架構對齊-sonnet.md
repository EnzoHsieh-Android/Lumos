severity: minor

## 三問總結

1. 分層與依賴方向:跟鄰居一致。
   - 新碼放在 `_spec_gate_push_check` 與 `cmd_spec_trace` 之間,用 `_so_` 前綴自成一族。
   - 它向下呼叫既有工具:`_h2_section_lines`、`_clause_rows_noindex`、`_expected_table_lines`、`_expected_split_cells`、`TEST_METHOD_RE`、`_cs_strip_spans`、`_vault_write_lock`、`_situation_rule_read` 與 `_situation_rule_write`、`_scope_show`、`_plan_effective_day`。
   - 沒有鄰居反過來呼叫它,只有規格閘(`_spec_gate_front`)與 `cmd_spec_trace` 各多一個呼叫點,都包在 try 裡,算不出來就只印一行。
   - 指令登記四處齊全:`HELP_WHEN`、`add_parser`、分派、文件。
   - argparse 的 `dest` 用 `sor_` 前綴,避開 `signoff` 已佔用的 `so_ref`。
   - 沒有跨層直呼。
2. 命名與錯誤處理:大致一致,有三處小差異,見 F1 到 F3。
   - 一致的部分:找不到計劃回 2 並印「擋下:」到 stderr;`--json` 用 `print(json.dumps(..., ensure_ascii=False))`;終端輸出經 `_scope_show` 消毒;`spec-trace` 的附帶欄位沿用 `scope_js` 的寫法。
3. 第二種做法:沒有引入專案裡原本沒有的做法,但有一處自寫了鄰居類似功能的小工具,見 F4。
   - `_SoSource`、`_so_tokens` 是新能力,沒有同功能鄰居。
   - 測試防竄改比對那族(`_tg_functions` 與 `_tg_` 開頭那一族)原本只管 Kotlin 與 Java,C# 版是新寫的,並且用了全庫的 `TEST_METHOD_RE`,符合派工詞要求。

## F1 生效日常數沒有環境變數覆寫
severity: minor
blocking: no
引句:「這天起建立的計劃沒放需求原話時,規格閘提醒一行;更早的計劃輸出不變」
依據: file: `scripts/lumos:16042`
- 鄰居 `_SCOPE_COVER_SINCE` 是日期字串常數,另有 `_scope_cover_since()` 讀 `LUMOS_SCOPE_COVER_SINCE` 覆寫,覆寫值不合法時只講一次(`_SCOPE_COVER_SINCE_TOLD`)。
- `_REVIEW_BASIS_SINCE`(`scripts/lumos:22735`)也寫明可用 `LUMOS_REVIEW_BASIS_SINCE` 覆寫。
- `_SO_SINCE = "2026-12-16"` 是裸常數,`_so_gate_line` 直接拿它跟 `day` 比,沒有覆寫入口。
- 結構是對的,只是少了鄰居的覆寫慣例。
- ⚠ 鄰居裡 `_PLAN_SOURCES_SINCE`(`:15622`)與 `_NOTE_LINT_PLAN_SINCE`(`:13607`)也是裸常數,所以這個慣例本身不一致。

## F2 錯誤出口多包了一層 `_so_stop`,且 `--answer` 的寫入錯誤處理是手寫的
severity: minor
blocking: no
引句:「print(f"擋下:{err[0]}", file=sys.stderr)」
依據: file: `scripts/lumos:19841`
- 全檔有一百多處直接 `print(f"擋下:…", file=sys.stderr); return 2`,例如 `cmd_spec_trace` 就是這樣寫。
- `_so_stop` 是同形狀的新包裝,只有這一族在用。
- `_so_answer` 對 `_situation_rule_write` 回傳的 `(原因, 計劃動了沒)` 自己判斷:`return 1 if err[1] else 2`。
- 鄰居的 `_situation_rule_wrote_problem`(`:92428`)是同一個判斷,但綁在 `cmd_situation_rule` 的訊號狀態 `st` 上,不能直接重用。
- 回傳碼語意一致(沒動回 2,已動回 1),只是訊息措辭不同,屬 minor。
- ⚠ 一個小包裝是否算偏離,看判準。

## F3 `_so_changed` 的 git 呼叫沒帶 deadline
severity: minor
blocking: no
引句:「d = _lens_git(rr, "diff", "--name-status", "-M", "-z", "--no-ext-diff", base, "--", binary=True)」
依據: file: `scripts/lumos:19492`
- `_SO_BUDGET` 的 15 秒只傳給 `_nodehome_cat_blobs_capped`,並用自寫的 `_so_late` 檢查。
- 這兩次 `_lens_git` 用預設的 20 秒逾時,沒有被預算夾住。
- 鄰居 `_tg_read`(`:66726`)用 `_git_timeout(deadline, cap=60)` 把 deadline 一路帶進每次 git 呼叫。
- 只是呼叫慣例有差,實際最壞多等幾十秒。

## F4 `_so_changed` 是第四份 name-status 解析
severity: minor
blocking: no
引句:「parts, new, old, i = os.fsdecode(d.stdout).split("\0"), [], [], 0」
依據: file: `scripts/lumos:19495`
- 鄰居已有幾份各自解析 `--name-status -z -M` 的實作:`_nodehome_changes`(`:59099`,回傳 `(狀態, 舊, 新)` 三元組)、`_review_role_changed_files`(`:47465`)、`_fix_git_z`(`:27585`)等。
- 它們不涵蓋「起點對工作目錄,再加未追蹤檔」這個組合,所以不是直接重造;但解析迴圈又寫了一次。
- 同理,`_so_kt_functions` 把 `_tg_functions` 回傳的字典事後改寫(`fn["raw"]`、`fn["name"]`),再塞進它沒有的欄位(`msg_last`、`head`、`params`、`span`)。這等於依賴測試防竄改比對那族的內部回傳形狀。
- 註解說明是為避免動到那道閘,理由成立,但耦合要記著。
- ⚠ 鄰居本身已經重複好幾份,所以只列 minor。

不對齊共 4 條,其中 major 0 條

## 固定席
派工詞尾端沒有附固定席的筆記(鏡頭計算超時),所以沒有可逐條回答的筆記。

最高等級:minor。
