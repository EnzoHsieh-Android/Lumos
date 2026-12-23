severity: minor
model: claude-sonnet-5-6

repo 根目錄是 `/Users/enzo/orca/workspaces/lumos-toolchain/dab-check`,下面的相對路徑都從這裡起算。

**1. 分層與依賴方向跟鄰居一樣嗎?一樣。**
- 要印的行改在產生行的函式裡清洗並截長,`run_doctor` 直接印。S22 的 `_doctor_plan_sources_lines`(`scripts/lumos:5429`)和 S23 的 `_doctor_android_setup_lines`(`scripts/lumos:5411`)也是這樣做。
- 出錯分支仍在 `run_doctor` 裡清洗,跟 S22、S23 相同。
- 沒有看到跨層直呼。

**2. 命名與錯誤處理跟鄰居一樣嗎?只有 F1 一處不一致。**
- `_SKILL_OLD_H2_RE`、`_SKILL_CMD_RE`、`_SKILL_CMD_END_RE` 符合模組層 `_XXX_RE` 的命名(對照 `scripts/lumos:15186`、`scripts/lumos:16486`)。
- 讀檔改用 `utf-8-sig`,跟同檔讀筆記的做法一致(`scripts/lumos:5424`)。
- 用 `_h2_section_lines` 的 `spans` 整節扣掉,跟 `_choice_reader_lines`(`scripts/lumos:106598`)和範圍節讀取(`scripts/lumos:16559`)是同一種用法。
- 測試造帳本走到 `loop next` 各狀態,用的是 `canary record` 加 `loop next --json`,同 `t_m1_loop_next`(`scripts/test_lumos.py:48195`)。
- 耗時檢查用 `time.monotonic()` 相減再比上限,同 `scripts/test_lumos.py:25591`。

**3. 有沒有引入第二種做法或自創工具函式?沒有看到。**
- 切開頭欄位、找節、切行都改用既有的 `split_frontmatter`、`_h2_section_lines`、`_note_lines`。
- 遮角括號:既有的 `_inline_blank`(`scripts/lumos:414`)遮的是反引號區段,`_skill_line_commands` 同樣保持長度不變地遮字,但沒有現成的角括號遮罩可以重用。
- 切指令:`_detekt_split_segments`(`scripts/lumos:51300`)用 shlex 切真正的 shell 命令,回傳的是詞串。這次處理的是 markdown 文字,要保留原字元位置,用途不同,不算第二套。

### F1 新增的暫存目錄清理沒放進 try/finally
severity: minor
blocking: 否
檔案與函式:`scripts/test_lumos.py`,`t_skill_health_flag_values`(建立在 12302 行,清理在 12320 行)
對照:同一組測試的鄰居都用 try/finally 清暫存目錄,例如 `t_skill_health_entry_size`、`t_skill_health_doctor_section`,以及同一支函式下半段。中間任何呼叫丟例外,這個 `gctl-skf-` 目錄就會留下。
建議:把這一段包進 try/finally,或改用 `tempfile.TemporaryDirectory(prefix="gctl-skf-")`。
引句:「f = Path(tempfile.mkdtemp(prefix="gctl-skf-")) / "x.md"」
依據: file: `scripts/test_lumos.py:12302`

我沒有寫任何檔案,也沒有建臨時目錄。

不對齊共 1 條,其中 major 0 條
