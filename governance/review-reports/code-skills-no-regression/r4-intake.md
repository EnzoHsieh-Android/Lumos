# r4 收貨紀錄(code-skills-no-regression)

這一輪是破例加開(人裁由 AI 依無人值守授權代裁,標待複核;理由與方向查證在 `cap-retro.json`),並多派一席上網對照世界做法。

## 收貨(八席收齊後)

- 八份席報告從逐字稿原樣存檔。編號對照:正確性 F1–F5 → c1–c5,邊界 F1–F3 → b1–b3,整合 F1–F4 → i1–i4,資源 R1–R2 → r1–r2,通才 F1–F3 → g1–g3,資安 F1 → s1,世界 F1–F5 → w1–w5,架構對齊沒有發現;共 23 條,major 6(b1、g1、s1 同一件事,r1,i1,w1),其餘 minor。
- 全折,沒有放行、沒有駁回。
- 兩處由原席自己更正後才記帳:架構對齊席的檔級等級原寫 none,工具只認 clean;通才席 F3 的引句多抄了一小段,重引後逐字相符。兩席都表示結論與等級不變。
- 通才席測簽章時帶起一個金鑰背景程式,自陳已照程序編號停掉;`git status` 只有編排者自己的卷證與治理帳有變。

## 重現表

重現命令:修補前的程式配新加的自測,紅的清單在 `r4-repro.txt`;「缺測試」的幾條是把守衛拿掉、看自測有沒有紅。

| 發現 | 結論 | 修前看到什麼 |
|---|---|---|
| b1 g1 s1 | HIT | `t_env_drops_secrets_and_git_overrides`:受測者與判分指令的環境裡沒有那三個「不讀使用者 git 設定」的值 |
| c1 b3 g3 w1 | HIT | `t_untouched_token_and_vague_wait_do_not_count`:「等三席都回來」判成沒講要等 |
| c2 b2 g2 w2 i2 | HIT | `t_planned_trigger_runs_ignore_missing_and_extra`:觸發題少一場,規則題一場都排不出來 |
| r1 c3 | HIT | `t_regrade_needs_same_tool_and_all_files`:工具換了一份、或受測者寫的檔不見了,照樣重判並蓋掉原分數 |
| r2 c4 i4 | HIT | `t_ungraded_run_with_lost_material_says_how_to_redo`:補不了判分時沒說怎麼重跑 |
| i1 | HIT | 拿掉「沒作廢才補判分」自測照綠;補 `t_void_run_with_failed_grading_is_run_again` |
| i3 | HIT | 三處改壞自測照綠;補 `t_regrade_needs_same_tool_and_all_files`、`t_changed_manual_run_can_still_be_regraded`、`t_planned_trigger_runs_ignore_missing_and_extra` |
| c5 | HIT | `t_sandbox_denials_are_reported`:小寫開頭的訊息沒印 |
| w3 | HIT | `t_hand_edited_head_is_caught`:用全部取代手改、那個字出現兩次以上時漏抓 |
| w4 | HIT | 讀碼加正式場資料:3 次錯都在同一句,多跑幾次只縮小「同一句重跑」的起伏 |
| w5 | HIT | 讀碼:系統暫存整個可讀可寫,報告的限制清單沒寫 |

## 對已公布成績的影響

- 正式場、試跑、Opus 跑的時候用的是原本的環境函式,那三個 git 值當時都在;少掉它們的那版只用來重判過,而且重判結果跟先前逐條相同。這台機器的 git 設定也沒有會改輸出的項目。
- 這輪修好後全部重判:正式場 140 場與 Opus 12 場,每一條檢查與作廢理由都沒變。
- 煙霧測試時編排者另外發現一條判分冤枉人(不是席位報的,沒有編號):「舊規則改掉、不留打架的兩句」把標了作廢、只是提到舊規則的也算沒做到。修正後試跑弄壞版 2 場改判,有效檢查 28 條變 27 條,通過率、區間、總判定都不變;自測 `t_old_rule_kept_as_history_is_fine`。
- 改壞驗證:第一次 22 道有 5 道照綠,都是缺案例,補了之後再跑 10 道(那 5 道加新增的)全紅。

## 分組(依根因)與修法

1. **git 隔離**(b1、g1、s1)。白名單精確列出三個名字;自測斷言它們的值,外面帶進來的 `GIT_CONFIG_COUNT` 仍要不見。
2. **「等」的判定**(c1、b3、g3、w1)。不再列可以接的字,改看後面十幾個字內有沒有講到席、回、交、齊這類對象或動作,並排除否定與「等級」「等等」。
3. **加跑名額**(c2、b2、g2、w2、i2、i3 的一部分)。原排次數改取「最多句相同的那個數」,少一場或多跑幾場都不會帶偏。
4. **重判的材料**(r1、c3、r2、c4、i4、i3 的一部分)。重判前比對工具指紋;跑完時記下這一場留下哪些檔,重判前少了任何一個就原樣不動;補不了判分時講明要刪哪個檔才會重跑。先前的場次沒有檔案清單,只比工具與手冊。
5. **守衛缺反例**(i1、i3 的一部分)。每一條補案例,改壞確認會紅。
6. **判分漏看**(w3、c5)。記下是不是全部取代;被擋訊息不分大小寫。
7. **報告沒講清楚**(w4、w5)。寫明區間只涵蓋這 11 句的重跑起伏;限制清單補系統暫存。

## 修補因果

- **上一輪修補帶進來的**(席位附了兩版對照):b1、g1、s1、c1、b3、g3、w1、c2、b2、g2、w2、i2、w3;i1、i3 是上一輪新加的分支沒有逐項配測試。
- **原本就有**:r1、c3、r2、c4、i4、c5、w4、w5。

## 先查世界

- PRIOR-ART:第 1 組——git 的說明文件寫明可以用環境變數關掉系統設定、指定全域設定的位置(https://git-scm.com/book/en/v2/Git-Internals-Environment-Variables 、https://git-scm.com/docs/git-var );git 自己的測試補丁也把兩個都指到空裝置(https://patchwork.kernel.org/comment/24108571/ ,只看搜尋摘要)。採用:沿用專案既有的三個值,不自己另設。
- PRIOR-ART:第 2 組——同一個判讀第二次被打穿,先找不靠字面的做法:真正不靠字面的那條檢查(沒收齊前不改程式、報告沒寫進硬碟,看的是檔案)本來就有,而且只有它們算進通過率。這條只供逐條比對,留著字面判讀。
  方向:對 — 兩個來源都建議以最後留下的狀態當判準、對話文字拿來除錯(https://tianpan.co/blog/2026-02-07-evaluating-ai-agents-trajectories-not-just-outcomes 、https://khaledea.substack.com/p/evals-for-agents-the-missing-bridge ,只看搜尋摘要);我們算分的正是看檔案的那兩條。
- PRIOR-ART:第 4 組——系統每天會逐檔清掉三天沒碰的暫存(https://developer.apple.com/forums/thread/71382 ,社群說法、沒找到現行官方文件)。採用:記檔案清單比對。沒查到「重判前核對材料清單」的現成做法。
  方向:對 — 上一輪只看手冊、這輪看全部留下的檔;同類評測把樣本紀錄整份另存(https://inspect.aisi.org.uk/reference/inspect_eval-retry.html ,世界席只看搜尋摘要)。
- PRIOR-ART:第 7 組——樣本成群時要用群聚標準誤,當成獨立會讓分數看起來比實際準(https://arxiv.org/abs/2411.00640 )。這次照登記的算法不改、只在報告寫明限制;下次登記時再決定要不要換算法。
- 第 3、5、6 組是這套評測自己的排程、測試與判分行為,沒有外部做法可查。

## 可機械檢查的發現

機檢:test-gap 整合-sonnet#F1,整合-sonnet#F3
