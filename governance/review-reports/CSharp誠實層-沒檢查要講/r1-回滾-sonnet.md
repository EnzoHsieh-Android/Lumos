severity: major
**回滾鏡頭審查結果**

先列會留下狀態的入口,再逐一答。

| 入口 | 留下什麼 | 還原後 |
|---|---|---|
| `choice-points` | 只讀。`cmd_choice_points` 本身不寫檔、不寫帳 | 無殘留 |
| `test-guard` / `--json` 的 `unseen` | 只印出。我在 `scripts/lumos`、`configs`、`.github` 查過,沒有任何東西存或讀 `test-guard --json`。`_lint_new` 走的是 `_tg_analyze`,不經 `cmd_test_guard` | 無殘留、讀端不會壞 |
| 推送判定放行小結(`_cl_say_ok_extras`) | 只印到 stdout。`--json` 的 verdict 不含這幾行。CI 的 `ci.yml:322` 只把輸出留在日誌 | 無殘留 |
| 測試檔 `scripts/test_lumos.py` 加 5 支 `t_honest_*` | 它的雜湊登記在 `governance/anchor-baseline.json` | 有殘局,見下方第 1 條 |
| 代碼審留痕(「記錄代碼審通過」) | 綁提交 sha | 有殘局,見下方第 1 條 |

**1.**
severity: major
blocking: 是——〈回退〉照字面做,會讓還原提交被自己的閘擋住,而 spec 沒講出口。
spec〈回退〉:「還原這次提交即可」,並說「沒有寫檔或寫帳」。這句漏了兩件事。
- **錨點簽章:** 專案規定改測試檔後要簽章,簽章是另一個提交。上一個同型功能就是這樣:`eb67fa629`(記錄測試檔錨點簽章)只動 `governance/anchor-baseline.json`,與功能提交 `2b8533a14` 分開。
- **代碼審留痕:** `scripts/lumos` 的改動屬 tier high,通過後另有「記錄代碼審通過」的帳本提交,綁功能提交的 sha。

重現:
1. 功能提交、錨點簽章提交、留痕提交三個都已進主線。
2. 只還原功能提交,`scripts/test_lumos.py` 的雜湊回到舊值。
3. `anchor-baseline.json` 仍存新值。
4. 推送前掛鉤跑 `anchor verify`,不符就擋,CI 也跑 `anchor verify`。要推還原提交,得先對舊檔重簽。
5. 同時,還原提交改了 `scripts/lumos`,舊留痕綁的是原 sha,對還原後的新 sha 失效。若判成 tier high,還要重跑一次代碼審。

引句:「還原這次提交即可:多印提醒行、`test-guard --json` 多一個欄位」
file: `scripts/hooks/pre-push:399` 跑 `anchor verify`,不符時 `pre-push:411` 印出 `lumos anchor approve`。
file: `governance/anchor-baseline.json` 的 `scripts/test_lumos.py` 欄位存雜湊。
file: `git show --stat eb67fa629` 顯示簽章是獨立提交,只動 `docs/.governance-log.jsonl` 與 `anchor-baseline.json`。

〈回退〉要改成:「還原功能提交,並照順序重簽錨點(需使用者對話核可)、必要時重跑一次代碼審留痕」。

**2.**
severity: minor
blocking: 否——只是 spec 沒寫清楚,讀者會誤解;我也找不出會壞的具體場景。
spec〈回退〉要求掛鉤與主檔版本不一致時答一個交代,但整份 spec 沒有明說「不動 `scripts/hooks/pre-push`」。〈用詞〉與 S4 只說「從掛鉤檔讀樣式」,〈PRIOR-ART〉說「不加新關鍵字」。我自己驗過:掛鉤放行路徑的過濾 `grep -E '提醒|受波及合約測試|表態閘|安全證據'`(`pre-push:687`)已含「提醒」。不改掛鉤,版本混用就都安全:
- **新主檔配舊掛鉤:** 過濾相同,新「提醒:」行會轉印。
- **舊主檔配新掛鉤:** 掛鉤沒變,等於現況,not-checked 那行照舊被吞掉。

所以沒有版本錯配的失敗路徑,但「不動掛鉤」這個承重前提沒寫進〈範圍〉或〈不做〉。實作者若順手加關鍵字,舊掛鉤配新主檔就會吞掉新行。
引句:「轉印走推送前掛鉤既有的「提醒」字樣慣例,不加新關鍵字」
file: `scripts/hooks/pre-push:687`。

**已讀,無 finding 的項目**
- **`--json` 新欄位 `unseen`:** 沒有下游。`test-guard --json` 在 `scripts/lumos`、`configs`、`.github` 都沒有消費者,還原後不會有讀端壞掉。
- **治理帳:** `cmd_choice_points` 不寫帳,`cmd_test_guard` 只讀 git。放行小結印出的「提醒」行不會進帳,因為 `pre-push` 只對含「受波及合約的測試沒過」的輸出記逃逸帳(`pre-push:656-658`),新行不含這句。
- **設定檔、放行檔、CI 成品:** 這份設計不新增任何一種。

最嚴重 severity:major,blocking 共 1 條。
