severity: minor

## F1 逐列判讀帳的追加寫法沒指名沿用哪一支

severity: minor
blocking: 否

引句:「併主線撞在一起時,兩邊的行都留下就對了;不能解析的行,整個檔就算讀不懂。」

file: `scripts/lumos:86729`
file: `scripts/lumos:27662`
file: `scripts/lumos:22769`

- **鄰居怎麼做**:`_drift_ledger_append` 先查路徑安全,檔尾沒換行就先補,再交給 `_jsonl_append_verified` 追加並讀回自驗。列決定寫清單走 `_vault_write_lock` 加路徑檢查,讀檔端 `_sd_load` 有大小上限。
- **設計缺什麼**:〈逐列看〉把工作目錄、清舊檔、讀清單都指名沿用 `_choice_layer_*`。`.rows.jsonl` 只寫「收件、讀檔另外寫」,追加、路徑檢查、大小上限都沒指名。
- **失敗情境**:照字面用一般的附加寫入時,人手解完衝突、檔尾少了換行,下一次 `--record` 的新行會黏在舊行後面。依這份設計自己的規則,整個檔變成讀不懂,`--decisions rows`、`--record`、`--reply` 三個指令全部停住。
- **最小修法**:加一句「追加走 `_drift_ledger_append` 或 `_jsonl_append_line_verified`,路徑與大小上限照 `_sd_load`」。這兩支一次只寫一行,「整份不收」要先全部驗完才開始寫。

## 四問

**1. 分層與依賴方向:一致,無發現。**
- 判定留在 `scripts/lumos`,接在出處核對旁,讀表沿用 `_so_table`(`scripts/lumos:20878`)與 `_expected_table`(`scripts/lumos:17266`)。
- `_ChoiceClauseOk`(`scripts/lumos:116722`)本來就靠傳入 `text_of`、`ruled` 兩個函式取資料。設計再多傳兩個,推送前讀被推版本,跟 `_choice_clause_ok_at`(`scripts/lumos:116760`)同一個方向。
- 沒有跨層直呼。

**2. 命名與錯誤處理:大致一致,只有 F1。**
- `t-`、`r-`、`l-` 加 8 碼,跟 `d-` 題號(`scripts/lumos` 的 `_sd_row`)同一種形狀。
- 生效日環境變數的寫法,跟 `_plan_sources_since`(`scripts/lumos:17327`)、`_scope_cover_since`(`scripts/lumos:17739`)一致。
- 收件有一處不合就整份不收,跟 `_sd_record`(`scripts/lumos:22721`)一致。
- 清單放 `governance/spec-decisions/`,跟 `_SD_DIR`(`scripts/lumos:22297`)一致。統計那一端只認 `.before.json`、`.after.json`(`_gov_ai_lists`),不會誤讀 `.rows.jsonl`。

**3. 新做法或重複功能:沒有引入第二種做法。**
- **逐行追加的 `.jsonl`**:repo 已有先例,例如 `governance/drift-acks.jsonl`,不算新做法。
- **整檔讀不懂**:有壞行就整個檔不信,審查帳已有同樣處置(`scripts/lumos:28886` 一帶)。
- **多筆判讀併存**:選擇點判讀是同一鍵取最後一筆(`_choice_ledger_aux`,`scripts/lumos:112558`)。設計改成只要有一筆不是 `yes` 就算被點名,理由是晚到的判讀會蓋掉點名。這個理由在程式裡成立,取最後一筆確實會蓋掉;併主線後行序也不代表先後。所以不列為不對齊。
- **清單種類不放進 `_SD_KIND_ZH`**:理由成立。`_sd_docs` 會走過表裡每一種,`_sd_row_ok` 只認 `d-` 題號(`scripts/lumos:22769` 前後)。

**4. 落點:三篇合理,無發現。**
- `Systems/細節出處檢查`:負責 `spec-origin`、原話與出處判定。
- `Systems/規格閘`:負責範圍裡已明列選擇點掃描,推送前「無規格」那一支也記在這篇,範圍 5、7 落得下。
- `Systems/lumos-cli-write`:計劃骨架的提示已記在這篇,範圍 6 落得下。

本席沒有建立臨時目錄,也沒有改任何檔。

不對齊共 1 條,其中 major 0 條;最嚴重 minor,blocking 共 0 條。
