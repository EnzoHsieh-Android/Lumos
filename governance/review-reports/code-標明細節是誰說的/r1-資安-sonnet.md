severity: minor

這份 diff 沒有可直接利用的洞。三類逐類看過的結果如下。

- **①提示注入**:已看,無。印給 AI 的計劃文字、測試名、檔名、原話都過 `_so_show` 跳脫控制字元並截斷。印給人照抄的指令(`lumos spec-origin <stem> --answer ...`)用 `_sh_quote` 加了引號。`--answer` 寫回的每一行原話都加 `  > ` 前綴,不會變成標題或圍欄(`_fence_regions` 不認 `>` 開頭)。`[S1]` 這類偽造條款會被 `_so_clause_marks` 前後比對擋下。
- **②讀寫與執行越界**:已看,無。
  - `--base` 先過 `_lens_full_sha`,用了 `--end-of-options`,之後 git 只拿到完整 sha。
  - 舉證表的路徑進 `<sha>:<路徑>` 前,已擋 `.md`、開頭 `/`、含 `..`。
  - 路徑含換行時,`_nodehome_cat_blobs` 整批當判不了。
  - 工作目錄的檔用 `lstat` 加 `S_ISREG`,不跟捷徑。
  - 唯一的寫入是計劃筆記,走既有的鎖與原子寫入。
  - 沒有 shell 插值、新密鑰或信箱(`t@t` 是測試用假值)。
- **③非刻意、一步繞過的守衛**:新程式沒有讀 `LUMOS_SKIP_*` 或 `PYTHONPATH`。`_so_gate_line` 與 `_so_trace_origin` 都包在 `except Exception` 裡,不改規格閘回傳碼。有兩條 minor,見下。

### F1 `--answer` 沒有任何東西證明那句話是人說的
severity: minor
blocking: no
引句:「if not who or _so_who_is_ai(who):」
依據: file: `scripts/lumos:cmd_spec_origin 與 _so_answer(patch 約 1702-1735 行)`
- 推論,不是已證實的繞過。
- **誰**:無人值守、照常操作的 AI。
- **從哪**:跑印出來的那行提示 `lumos spec-origin <計劃> --answer <題號> --quote "<原話>" --as-is`。
- **送什麼**:它自己的推測或「可以」。`--who` 預設「使用者」,`_so_who_is_ai` 只比對名字字串。
- **拿到什麼**:那一題的值變成「人說的」,之後不再被問,條款也能引用這筆。
- 這份工具只提示不擋,計劃〈AI 自己補的決定〉第 4 點也明講預設「使用者」。AI 刻意偽造的情形在系統天花板外。我只是把「無人值守時 AI 照提示自答」這個不刻意的情形留給使用者複核。

### F2 不跟捷徑的那道守衛沒有測試
severity: minor
blocking: no
引句:「if not _stat.S_ISREG(st.st_mode) or st.st_size > min(_TG_MAX_BYTES, budget[0]):」
依據: file: `scripts/lumos:19481`
- **誰**:使用者本人。
- **從哪**:repo 裡一個沒追蹤的 `tests/XTest.kt`,是指向 repo 外檔案的捷徑。`ls-files -o --exclude-standard` 會列出它。
- **現況**:`_so_read_worktree` 用 `lstat` 加 `S_ISREG` 擋下,目前正確。
- **缺口**:整份 `t_spec_origin_` 測試(patch 約 1962-2756 行)沒有任何捷徑案例,`grep symlink` 沒有命中。把 `lstat` 改成 `os.stat`,或拿掉 `S_ISREG`,測試仍會全綠。
- **後果**:改壞之後,repo 外檔案裡的字會被當成測試寫死的值,印進「動工前先問人」的題目裡。
- **建議**:補一支測試,放一個指向 repo 外檔案的捷徑,斷言它被列進沒查、值不出現在輸出。

## 固定席
這次沒附固定席節點(鏡頭計算超時),沒有筆記可對。

最高等級:minor
