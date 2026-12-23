severity: clean

席名:架構對齊-sonnet(第 4 輪)。沒有架構對齊方面的發現。這是程式碼審,只答三問,第四問不適用。派工詞沒有「目標架構」段,也沒有 tension 表態,所以全部照鄰居檔比。下面的行號指目前工作樹,路徑省略了 `governance/eval/skills-no-regression/` 前綴。

## 三問

**1. 分層與依賴方向:對齊。**
- 評測程式單向借用 `scripts/` 的共用件:`run.py:32-33`、`score.py:17`、`tasks.py:8-9`、`fixtures.py:9`。
- 鄰居也是這樣借:`governance/eval/ablation_lumos_first.py:28-29` 從情境探針匯入,`governance/eval/test_quality_handbook.py:24` 從 `test_quality` 匯入。
- `scripts/` 沒有反向依賴評測碼。`scripts/test_lumos.py:123175` 只用子程序跑自測,寫法跟緊鄰的 `t_test_quality_handbook_controls`(`:123163`)相同。
- 第三輪修補新增的 `tasks.py:253,261` 改用 lumos 的 `split_frontmatter`,拿掉原本自寫的 `split_head`。這是收斂到單一實作。

**2. 命名與錯誤處理:對齊。**
- 函式與檔案命名、`SystemExit`/`ap.error` 回報錯誤、用 `print` 記錄,都跟 `ablation_lumos_first.py` 和 `historical_handbook_trial.py` 一致。
- 寫結果檔沿用探針的 `_atomic_write_text`(`score.py:266-280`)。
- `setup_arms.py:60` 用 `shlex.quote` 組殼層指令,是 `scripts/lumos` 的既有做法。
- 有些 `read_text()` 沒帶 `encoding`。鄰居本身也不一致(`historical_handbook_trial.py` 同樣不帶),所以不列。

**3. 第二種做法:沒有引入。**
- `run.py:244` 的 `catch()` 是這次新增的小函式,在鄰居裡沒找到同功能的。
- `regrade_one`(`run.py:355`)是把原本迴圈的內容抽出來,重跑補判分和 `--regrade` 兩處共用。
- `run_group` 沒有沿用 `test_quality.run_capture_command`。它要能在工作執行緒裡跑、先送 SIGTERM 再強制收、輸出寫檔不走管線,需求不同;收整組程序仍用 `terminate_group`。
- ⚠ 交編排者,不算發現:`selftest.py` 是手寫執行器加 `t_` 函式,跟 `scripts/test_lumos.py` 同款。`governance/eval/` 裡的 `test_*.py` 則有用 `unittest` 的(`test_review_convergence.py`、`test_test_quality_handbook.py`)。專案裡兩種都有,我不硬判。
- 小觀察,不算發現:`score.py` 判斷「是不是觸發題」有兩種寫法,`is_trigger(r)`(`:125`)和題號集合(`:169`,`absent` 原本就這樣用)。

不對齊共 0 條,其中 major 0 條。

## 修補鏡頭的行為證據

做法:在臨時目錄分別簽出修前 `c439362a8` 與修後 `919168c9a`,用 `python3.14 -B` 跑自測。沒有呼叫 claude,也沒帶 `LUMOS_SKIP` 開頭的變數。

| 跑法 | 結果 |
|---|---|
| 修前程式 + 修前自測 | 55 支 ok,0 支沒過 |
| 修後程式 + 修後自測 | 65 支 ok,0 支沒過 |
| 修前程式 + 修後自測 | 10 支沒過 |

**原問題有修到**(同一案例修前紅、修後綠):

| 組 | 案例 |
|---|---|
| G1 重判與補判分 | `t_wrong_model_stays_void_after_regrade`(修前是 `KeyError: 'ran_model'`)、`t_run_interrupted_while_grading_is_graded_on_rerun`、`t_regrade_with_partial_material_keeps_scores` |
| G3 判分漏洞 | `t_hand_edited_head_is_caught`、`t_untouched_token_and_vague_wait_do_not_count` |
| G4 加跑與空資料夾 | `t_trigger_reruns_count_what_already_ran`、`t_empty_folder_does_not_wipe_run_list` |
| G5 訊號 | `t_nohup_keeps_running_and_regrade_cleans_up` |
| G6 沙盒與匯出 | `t_sandbox_blocks_home_writes_and_repo_reads`、`t_build_survives_unmakeable_broken_arm_and_spaces` |

- **正常路徑仍成立(限自測涵蓋的範圍)**:修前的 55 支用修前自測跑全過,修後 65 支全過,中斷與程序收尾類的案例在內。
- **G2(守衛逐項拿掉會紅)**:未判定。我沒有做逐項改壞的驗證。
- **未驗範圍**:「218 場成績不變」(沒有原始事件流與工作目錄)、「受測者仍能改筆記與寫 C#」的煙霧測試(要呼叫模型)、Linux CI 上的自測。這些都不能據此宣稱沒有回歸。

## 圖譜鏡頭逐條

| 節點 | 判定 |
|---|---|
| 測試假綠形態(★INVARIANT★ 還原翻紅要配前置斷言) | 有關。上表修前 10 紅是翻紅證據;`t_nohup…` 有「判分指令沒起來」這道前置斷言。我沒逐支核對 10 支是否都紅在目標分支。 |
| test-quality-handbook、測試執行器 | 只在 `test_lumos.py` 多一支照既有形狀寫的 `t_` 函式,不影響。 |
| arch-alignment-lens | 沒改鏡頭機制,不影響。 |
| 授權與歸屬(★INVARIANT★ 兩條) | 新檔在 `governance/eval/`,我判斷不屬於會複製進消費專案的檔;沒改白名單和 `scripts/lumos`,不影響。 |
| bound-tests-gate、canary-audit、guard-kill(★INVARIANT★) | 沒改 `scripts/lumos` 與掛鉤,不影響。 |
| 只列名的其餘節點 | 只因 `test_lumos.py` 多一支函式被牽連,不影響。 |

**殘留問答**:沒有新增。`governance/residual-index.json` 在 `d5410f43f..a1b79f9ca` 沒有變動;`docs/.governance-log.jsonl` 新增的 19 行都不含 `residual` 字樣。所以沒有換編號或改字重問的情況,也沒有需要核對第二代理的列。

我的臨時目錄 `/tmp/lumos-seat-work/code-skills-no-regression/架構對齊-sonnet` 已刪除,repo 內沒有改任何檔。
