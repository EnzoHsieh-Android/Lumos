severity: major
model: claude-sonnet-5-6

路徑都相對於 `/Users/enzo/orca/workspaces/lumos-toolchain/dab-check`。

**問 1:分層與依賴方向跟鄰居一樣嗎?一樣。**
- S24 是「模組層 helper 算出行、`run_doctor` 負責印」,接法跟 S22、S23 相同(`scripts/lumos:3855-3882`)。
- 例外有包住、不印通過、走 `warn_soft`、不計入問題數,也跟這兩段相同。
- 不是工具鏈 repo 時沿用 `_is_toolchain_repo`(`scripts/lumos:44010`)。整段不印有先例,E4 乾淨時也整段不印(`scripts/lumos:3475-3481`),不列為不對齊。
- `loop next` 的 `chapter` 欄是附加鍵,不改 phase 與退出碼,跟 `fix_check`、`lens_scope` 一致(`scripts/lumos:31062-31081`)。
- 沒有跨層直呼。

**問 2:命名與錯誤處理跟鄰居一樣嗎?大致一樣,有一處不齊(F3)。**
- 常數用 `_SKILL_*`、`_CL_PHASE_CHAPTERS`,寫法跟 `_LENS_SCOPE_*` 一致(`scripts/lumos:30733-30735`)。
- 筆記的 WHY、RULE 欄位符合 CLAUDE.md 的前綴表。
- 計劃的章節(需求原話、範圍、條款、不做、依據來源、實務隱患、回退)對得上鄰近計劃。
- 測試用 `_load_lumos_inproc`、`mkvault`、`redirect_stdout` 跑 `run_doctor`,跟 `scripts/test_lumos.py:155440-155450` 同型。

**問 3:有沒有引入第二種做法,或重造鄰居已有的工具?有兩處(F1、F2)。**
- 估 token:`scripts/lumos` 裡沒有既有的估算函式,不算重造。
- 解析「lumos 指令 --旗標」:產品碼裡沒有既有函式。測試檔的 `t_skill_mentions_resolve`(`scripts/test_lumos.py:11929`)有一套,但產品碼呼叫不到,不列。

### F1 入口頁的開頭欄位自己切,沒用既有的 `split_frontmatter`
severity: major
blocking: 是
檔案與函式:`scripts/lumos` 的 `_skill_entry_sizes`
對照:`scripts/lumos:544` 的 `split_frontmatter(text)`,回傳 `(fm_lines, body)`。全檔幾十處都走它(例如 `scripts/lumos:918`、`38657`、`41144`)。
新碼用 `find("\n---\n", 4)` 加 `end + 5` 另寫一套,兩邊對收尾行的認法不同:既有那支用 `strip() == "---"`,容許行尾空白。
建議:改成 `_fm, body = split_frontmatter(text)`,再估 `body`。
引句:「end = text.find("\n---\n", 4) if text.startswith("---\n") else -1」
依據: file: `scripts/lumos:544`

### F2 略過〈歷史與停用〉節時另寫一套找節邏輯
severity: major
blocking: 是
檔案與函式:`scripts/lumos` 的 `_skill_flag_mentions`
對照:`scripts/lumos:15349` 的 `_h2_section_lines(text, h2_re, heads=None, spans=None)`。
- 它的說明明寫「找節邏輯不准長出第三套」。
- `spans` 參數就是為了「整段扣掉某一節(含圍欄內的行)」。
- 它靠 `_visible_lines`(`scripts/lumos:6099`)判圍欄,那支寫明是全檔唯一的圍欄判定。

新碼用 `ln.startswith("## ")` 逐行切換 `old`,不認圍欄。手冊圍欄裡的 `## ` 行(派工範本常見)會被當成節界,行為跟既有那支不同。
建議:用 `_h2_section_lines(text, <歷史與停用的標題正則>, spans=spans)` 取得行號區間,掃描時跳過區間內的行。圍欄內的指令照掃。
引句:「old = "歷史與停用" in ln」
依據: file: `scripts/lumos:15349`

### F3 S24 的 helper 回傳與清洗方式跟鄰段不同
severity: minor
blocking: 否
檔案與函式:`scripts/lumos` 的 `_doctor_skill_health_lines`,以及 `run_doctor` 的 S24 段
對照:
- S22、S23 的 `_doctor_*_lines` 回「行清單」或 None,`_esc_clean` 與截長在 helper 裡做完(`scripts/lumos:5380-5411`、`5414-5423`)。
- S24 的 helper 回 `(行清單, dict 清單)` 二元組,清洗移到呼叫端。
- 「目前放行」那一行用裸 `print` 印技能資料夾名,沒過 `_esc_clean`。S23 對平台名這類外來文字是每一行都清。

建議:在 helper 內把兩種輸出都組成清好的字串再回傳,名稱的 `_lines` 才名實相符。
引句:「print(f"  比官方建議的 {_SKILL_TOKEN_TARGET:,} token 大、目前放行的有 {len(_big24)} 支:"」
依據: file: `scripts/lumos:5414`

不對齊共 3 條,其中 major 2 條
