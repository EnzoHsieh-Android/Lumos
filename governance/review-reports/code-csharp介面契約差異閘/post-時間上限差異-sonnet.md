severity: minor

這次改動只放寬兩支測試的個別等待時間,機制確實生效,沒有削弱任何斷言,錨點基準也只對應測試總檔。我只發現一處筆記與註解數字對不齊,沒有擋合併的問題。

**查證過程**
- 我用 `git -C ... show 9c0bca4e0:scripts/test_lumos.py` 取出該版本的檔案,放在 `/private/tmp/claude-501/s/775841488459/scratchpad/cd-delta-seat/t.py` 讀。
- 沒跑任何測試,repo 沒動。
- 該目錄是我為此建的,報告後仍留著。

**問題 1:鍵名與機制都對**
- 兩個鍵 `t_prepush_feature_branch_mixed_with_main` 和 `t_suite_strips_git_env_from_hook_invocation` 都是檔內真實存在的模組層級函式(分別在第 138252、46287 行)。
- 執行器在 `TIMEOUT_OVERRIDE.get(t.__name__, TEST_TIMEOUT_SEC)` 取上限(第 52008 行),所以放寬對這兩支生效。
- 最慢五支的報表也讀同一張表(第 52078 行),360 除以 157 約 2.3 倍,會被標「餘裕不足 3 倍」,筆記「防回歸」那句成立。
- 守衛 `t_timeout_override_names_exist`(第 1835 行)只檢查鍵名存在,這次兩個鍵都存在,所以不該紅也沒紅。它不管數值,不需要跟著改。

**問題 2:沒有削弱檢查**
- 全域 `TEST_TIMEOUT_SEC` 仍是 180,沒有動任何斷言,也沒有跳過或刪測試。
- 真卡死的偵測時間,每支最多從 180 秒變 360 秒,各多 3 分鐘。
- CI 單片上限是 45 分鐘,所以這個延遲可以接受。
- `t_suite_strips_git_env_from_hook_invocation` 會另開子程序跑 `-k codeloop_guard_prepush`,子程序裡每支測試仍受各自的 180 秒限制,所以外層放寬不會蓋掉內層偵測。

**問題 3:數字大致對得上,只有一處筆記措辭過度概括**
- 「掛鉤整支真跑三趟(共四個 ref)」與測試本體相符:一次推兩個 ref,加上 `feat:main` 和 `main:feat` 各一次。
- 「每個 ref 多啟動一次 lumos」與「143 秒比 139 秒」互相吻合,沒有自相矛盾。
- 但新增的 PITFALL 筆記寫「在主線 CI 已經要 139 到 157 秒」,又寫「同一支連兩次逾時」。
- 程式註解記載的是:`t_suite_strips_git_env_from_hook_invocation` 在 PR #306 第一次 CI 被砍,另一次只量到 163.5 秒(沒被砍,但已經比筆記的 157 高)。
- 所以「連兩次逾時」只有 `t_prepush_feature_branch_mixed_with_main` 完全成立(第 5、6 份);簽章備註和筆記把兩支一概寫成連兩次被砍,對 strips 那支說法偏強。
- 筆記的區間上限 157 也低於註解自己記的 163.5。這只是證據敘述不夠精確,不影響結論。

引句:「PITFALL:整支掛鉤真跑好幾趟的測試在 CI 貼著每支 180 秒上限」
severity: minor
blocking: 否

**問題 4:錨點基準只對應這次改動**
- `governance/anchor-baseline.json` 只動三處:`scripts/test_lumos.py` 的雜湊、`approved_at`、`note`。
- 新雜湊 `0cb3a78b…` 與 9c0bca4e0 版本的檔案實算值一致,舊值 `5cd651d0…` 與 496718811 版本一致。
- 其他 15 個錨點(例如 pre-push `afb359df…`)沒變。
- 治理帳多一筆 anchor-approve,內容相符。
- 簽章是編排者依「無人值守,你代簽」代簽,待使用者複核,與前幾次同型。這是流程提示,不是缺陷。

最高等級:minor
