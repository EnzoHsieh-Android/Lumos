severity: minor

審查結論:測試改法跟專案既有做法一致,同族沒有漏網的。只有 PITFALL 行的擺放位置跟該篇其他行不同,列一條 minor。我沒有改任何 repo 檔,實驗也沒有用到臨時目錄。

## 重點一:`use_relative_dates()` 是不是專案既有做法(一致)
既有用法有三處:`_sg_exc_repo(relative=True)` 在 `scripts/test_lumos.py:118757` 呼叫它,`_sg_pushable` 在 `:120379` 呼叫它,`t_secev_*` 的真推送測試也用它。`_SgRepo` 的註解(`:117823`)白紙黑字寫「吃真日期的真推送測試用 use_relative_dates() 改成相對今天」。這次沒有引入第二種做法,也沒有自己手算日期。
引句:「+    r = _SgRepo()
+    r.use_relative_dates()」(審材逐字有「r.use_relative_dates()」。)

## 重點二:同族還有幾處(0 處)
我用腳本掃 `scripts/test_lumos.py` 的 117800 到 121500 行,找出建了 `_SgRepo` 又用 subprocess、`GRAPHCTL` 或真推送跑真今天的測試,共 13 支未改相對日期:
- `t_secev_baseline_sound`
- `s04_evidence_equals_check_and_list`
- `s27_keep_going_and_message`
- `s30_early_exits_and_bases`
- `s37_guard_kill_backing`
- `s68_review_no_expiry`
- `s47_toolchain_incomplete`
- `s50_first_key`
- `s56_tree_snapshot`
- `s61_doctor_ci_template`(它自己沒呼叫,但走的 `_sg_pushable` 內建了)
- `t_seccell_s04_considerations_verified`
- `t_secev_r1_mainline_not_from_pushed_config`
- `t_secev_r1_approval_add_needs_human_terminal`

我在系統日期 2026-12-02(審查已過期)逐支用 `-k` 實跑:這些加上 `cli_subcommands` 全部 0 failed。
- **改成靠 `today=` 參數的**:`baseline_sound` 和 `s68` 的日期是參數固定的,不吃真今天。
- **預期本來就是擋下的**:`s27`、`s30`、`s47` 斷言的就是被擋,凍結日期過期不影響。
- **兩邊對比的**:`s04` 只比同一提交兩條路徑的判定是否相同,兩邊會一起變。
- **看的不是日期**:`s50`、`s56`、`r1_*` 檢查的是金鑰、快照、分岔,跟審查到期無關。

所以目前沒有第二支會因凍結日期過期而紅的測試。
引句:「+    子命令跑真今天:證據日期改相對今天(use_relative_dates),否則凍結的 2026-12-01 審查到期後安全證據改印擋下、判不到解析(2026-12-02 主線 CI 紅)。」

## A1 PITFALL 擺在摘要(frontmatter),跟該篇其他 PITFALL 行擺法不同
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Systems/安全證據閘.md:19`
失敗場景:該篇既有的 8 條 PITFALL(`:39`、`:48`–`:51`、`:64`–`:66`)全在正文,摘要裡只有一行 `SEE:`。第 66 行是講同一支 `t_secev_cli_subcommands_parse` 的 PITFALL,放在「為什麼這樣」節。新行放進 frontmatter 的 `summary:`,讀正文找坑的人會漏看。專案裡有別篇(例如 `Systems/存量漂移守衛.md:38`)把 PITFALL 放摘要,所以兩種擺法都出現過,不算第二種機制,只是這篇內部不一致。格式本身合規:`[出處:]`、`[根因:]`、`[test:]` 都齊,`lumos lint Systems/安全證據閘` 是 0 問題。建議搬到正文第 66 行旁邊(屬風格偏好,不是必改)。
引句:「+  PITFALL:用真今天跑子命令的測試若沿用 _SgRepo 凍結的日期,審查到期(2026-12-01)後安全證據改印擋下,測試判紅」

最嚴重 severity:minor;blocking 共 0 條
