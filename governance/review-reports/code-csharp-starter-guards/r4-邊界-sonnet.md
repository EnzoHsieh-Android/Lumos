severity: clean

沒有發現要列的問題。以下的實跑都在 `/tmp/lumos-seat-work/code-csharp-starter-guards/r4-邊界/` 的複本裡做,版本 `6be892302`,一次只跑一個程序,負載都在 40 以下。

## 改壞看會不會紅

| 改壞的地方 | 跑的測試 | 結果 |
|---|---|---|
| 新 C# 專案不寫 `ef_guard` | `t_efg_new_project_row` | 紅 |
| 雲端缺步驟的點名,寫了起始檔也不算「這次會開」 | `t_newproj_ci_has_vuln_and_probe` | 紅 |
| 舊版提醒拿掉「雲端檔真有那兩步」的條件 | 同上 | 紅 |
| 舊版提醒永遠不印 | 同上 | 紅 |
| `.gitignore` 判斷退回舊寫法 | `t_starter_never_half` | 紅(3 條) |
| 逐筆看的那張表拿掉資料庫升級那列 | `t_guard_waiver_named` | 紅 |
| 放行檔分類把 `efmig:` 歸進一般告警 | 同上 | 紅 |
| 資料庫升級放行不能換掉舊的那筆 | `t_efg_waive_rewrite_and_ack` | 紅 |
| 所有放行都能換掉舊的那筆 | `t_secret_scan_key_waive` | 紅 |
| 掛鉤的資料庫升級改成只有 1 擋 | `t_efg_gate_wired` | 紅 |
| 掛鉤的起點檢查改成非零都擋 | `t_prepush_each_gate_skipped_line` | 紅 |
| 新專案多放一支 `.cs` | `t_efg_bundle_shipped_and_pinned` | 紅 |

「所有放行都能換掉」這一項,另外四支相關測試照綠,只有秘密掃描那支抓到,所以守得住。

沒改壞時,下列測試全綠:上表各支,加上 `t_skip_once_all_say_and_log`、`t_prepush_summary_lists_every_gate`、`t_push_gates_table_matches_hook`、`t_newproj_push_summary_is_read`、兩支 `t_push_summary_*`、`t_prepush_summary_no_block_one_line`、`t_skip_env_message_matches_ledger`、`t_gov_stats_choice_dedup`、`t_secret_scan_waiver_bucket`、`t_contract_diff_waiver_bucket`、`t_choice_file_waiver_listed`、`t_docs_enumeration_drift`。

## 三問

**① 上一輪修的那幾處**
- **`.gitignore` 寫法**:我組了 405 種寫法跟真的 `git check-ignore`(大小寫敏感)比。沒有一種是工具說有忽略、git 卻沒忽略。
  - 反方向有少數冷僻寫法(`[bB]in`、`**/bin/***`、`***/bin` 這類),git 有忽略而工具仍提醒缺,只是多一句提醒,我不列。
- **明寫關掉的閘不點名、舊版提醒條件**:改壞都會紅。
- **守門測試往上找專案資料夾與版本庫根**:我只讀了 `Where()` 的程式,沒跑 .NET,不算驗過。

**② 接主線手動解的地方**:沒看到弄丟或接反。
- **放行分類**:九份的順序、`[:6]` 的固定位置取用、`--ack --all` 的排除、健檢分開數,都對得上。
- **掛鉤**:資料庫升級是「只有 3 放行」,套件漏洞與起點檢查是「只有 1 擋」。
- **數量**:逐 ref 的「這次沒檢查」句子剛好 13 句;`lumos --help` 的頂層命令實數 122。
- **掛鉤介面版本**:合併後是 4,跟主線一致。這條分支原本的 3 會被擋下並講版本對不上。
- **測試合併**:`test_loosened` 兩邊的現場(資料庫升級、兩道 .NET)都在。不能並行的那組有 7 個鍵,跟註解一致。

**③ 夾帶無關改動**:我這一半沒看到。

**第 7 點(`t_efg_bundle_shipped_and_pinned`)**:不是放鬆。新斷言要求專案裡的 `.cs` 剛好是起始檔那兩支,多一支就紅(上表最後一列實跑過)。

## 證據包
- 誤報: E77d7b2e4d305, E9ecbb3e60fc9 理由:`_dn_read` 與 `_dc_probe` 的開檔都包在 `with` 裡,會關閉。`_dc_probe` 的暫存資料夾開在隔離複本底下。
- 秘密掃描是「部分沒檢查」(1 支太大或讀不到的檔),我沒補掃,也不知道是哪一支。

## 固定席與角色鏡頭
- **bound-tests-gate、guard-kill、lumos-cli-lifecycle、lumos-cli-read、測試假綠形態**:我這一半是測試斷言、`new_project.py` 的設定與提示、手冊文字。沒有動到合約描述的行為(綁定測試真跑、`guard kill` 的離開碼與 JSON、re-inject、search 過濾、翻紅釘的前置斷言)。
- **測試執行器、pitfalls-code-loop 與其餘只列名的節點**:沒看到受影響。我沒有逐篇打開讀。
- **be-api-compat**:放行檔格式沒變,舊的 `efmig:` 紀錄照樣分到資料庫升級那類。
- **be-authz**:沒有新端點。最接近的是「AI 放的放行不能被整批標看過」,五類逐筆看的仍照舊排除。

## 沒列為發現的一個邊界
空專案先寫了 `vuln_scan.gate: "Block"`(大小寫打錯)又已有自己的雲端檔時,`init` 不會點名缺套件漏洞那一步。實跑本機 `vuln-scan` 會以「設定讀不懂」擋下(rc 1),使用者一定會發現,所以我不列。

## 沒驗的
- 沒跑 `dotnet`。`t_guard_tests_catch` 新加的情境(子專案自己有 `.lumos`、組件名跟檔名不同),以及起點第一次推送,需要編排者代跑。
- 沒跑整套測試。
- 審材前半只看了跟我這一半接得上的部分(掛鉤、放行表、`ApiGuardTests.cs` 的 `Where()`)。
- 中英 README、指令參考只用關鍵字與數字抽查,沒逐句對。

最高等級:clean
