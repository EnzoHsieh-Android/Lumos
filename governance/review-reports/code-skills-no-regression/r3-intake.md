# r3 收貨紀錄(code-skills-no-regression)

## 收貨(七席收齊後)

- 七份席報告原樣存檔、都已正規化,引句對整份快照全數錨定(邊界、整合、通才各有一句引的是文件或自製小專案,不在程式那一包裡,記帳時填整份快照)。
- 編號對照:正確性 F1–F3 → c1–c3,邊界 F1–F7 → b1–b7,整合 F1–F3 → i1–i3,資源 F1–F5 → r1–r5,通才 F1–F3 → g1–g3,架構對齊 1 → a1,資安 F1 → s1;共 23 條,major 8(c1、b1、b2、i1、r1、r2、g1、g2),其餘 minor。
- 全折,沒有放行、沒有駁回。
- 資源席自陳在 repo 裡下過一次來源與目的相同的複製指令;核對 `git status`,只有編排者自己的卷證與治理帳有變,沒有別的影響。

## 重現表

重現命令:修補前的程式配新加的自測,10 支紅,輸出在 `r3-repro.txt`;「缺測試」的幾條是把守衛拿掉、看自測有沒有紅。

| 發現 | 結論 | 修前看到什麼 |
|---|---|---|
| c1 g2 | HIT | 型號不對的場次重判後理由消失;修前程式把要求的型號蓋掉 |
| c2 | HIT | `t_untouched_token_and_vague_wait_do_not_count`:完全沒收權杖也算做到 |
| c3 | HIT | 讀碼加同一支測試:樣式裡單獨一個「等」字就成立 |
| b1 | HIT | 自測沒有引用匯出程式;補測試後拿掉任一處 env 都會紅 |
| b2 | HIT | 自測的清單沒有 .aws、.gnupg、.config、file-history、projects、plugins |
| b3 g3 i2 | HIT | `t_run_interrupted_while_grading_is_graded_on_rerun`:重跑印「已有有效結果」 |
| b4 | HIT | `t_empty_folder_does_not_wipe_run_list` |
| b5 r5 | HIT | `t_nohup_keeps_running_and_regrade_cleans_up` |
| b6 i3 | HIT | `t_build_survives_unmakeable_broken_arm_and_spaces` |
| b7 | HIT | 讀碼:共用的 git 環境函式已把那類變數全拿掉 |
| i1 | HIT | `t_trigger_reruns_count_what_already_ran`:30 次仍排出 1 到 5 次 |
| r1 | HIT | 拿掉收程序那一行自測照綠;補 `t_timed_out_grading_command_is_killed` |
| r2 | HIT | 正常結束後不收背景程序自測照綠;補斷言 |
| r3 | HIT | `t_nohup_keeps_running_and_regrade_cleans_up`:重判途中收到訊號,判分指令留著 |
| r4 | HIT | `t_regrade_with_partial_material_keeps_scores` |
| g1 a1 | HIT | `t_hand_edited_head_is_caught`:帶行尾換行、跨過結尾分隔線兩種 |
| s1 | HIT | `t_sandbox_blocks_home_writes_and_repo_reads`:快照資料夾寫得進去 |

## 更正上一輪的說法

r2 收貨紀錄寫「43 道逐一改壞都會紅」。那 43 道確實都紅,但沙盒的擋讀清單只試了整串拿掉,匯出程式清環境那道沒有列進去;「每道守衛都有測試守著」當時不成立。這輪改成清單一項一項拿。

## 對已公布成績的影響

- 正式場沒有作廢場、沒有中斷場,c1、b3 都碰不到;218 場第三次重判,每一條檢查與作廢理由都沒變。

## 分組(依根因)與修法

1. **重判與補跑的紀錄**(c1、g2、b3、g3、i2、r4)。要求的型號與實際跑到的型號分開記;題目跑完、判分沒判完的,重跑同一道指令直接補判分;材料不齊就原樣不動。
2. **守衛有、測試沒有**(b1、b2、r1、r2)。每條都補案例並把守衛拿掉確認會紅;擋讀清單逐項試。
3. **判分的名實**(g1、a1、c2、c3)。手改開頭欄位改成算「真正改到的字從哪裡開始」,切段用工具既有的函式;權杖要比起點多出來才算;「等」要有對象。
4. **加跑清單**(i1)。觸發題計入已跑的次數;原本就排得比較多的不算加跑。
5. **訊號**(b5、r5、r3)。原本設成忽略的不動;重判途中的終止與掛斷訊號跟 Ctrl-C 走同一條路。
6. **隔離與匯出**(s1、b6、b7、i3)。終端機快照完全不准寫(實跑三場確認受測者照樣做得完);路徑加引號;弄壞版做不出來只警告。
7. **輸出**(b4)。沒有場次就報錯、不寫檔。

## 修補因果

- **上一輪修補帶進來的**(席位附了兩版對照):g1、i1、r1、r3、a1;b7 是上一輪新寫的清單。b1、b2 是上一輪新加的防護沒有逐項配測試。
- **原本就有**:c1、g2、c2、c3、b3、g3、i2、b4、b5、r5、b6、i3、r2、r4、s1。

## 先查世界

- PRIOR-ART:第 1 組——評測框架把樣本的設定與實際結果分開存、出錯的樣本可補跑(https://inspect.aisi.org.uk/handling-errors.html 、https://inspect.aisi.org.uk/errors-and-limits.html )。採用:要求值與觀測值分開。
  方向:對 — 同上兩頁;這輪壞在欄位共用,不是流程形狀。
- PRIOR-ART:第 2 組——變異測試工具有「拿掉陣列裡一個元素」的算子,專抓「清單少一項也沒人發現」(https://github-redirect.dependabot.com/infection/infection/issues/597 ;另一個工具拿掉的是「多加一個元素」那種,理由是不通用:https://git.causa-arcana.com/kotovalexarian/free_mutant/commit/30884c22a2ba2eaeeab8476a6a356f0f18526442 )。採用:清單逐項拿掉。
  方向:對 — 兩個來源都把清單項目當成可以單獨驗的單位;上一輪只整串拿,粒度太粗。
- PRIOR-ART:第 6 組——同類評測多用容器或虛擬機隔離(https://inspect.aisi.org.uk/sandboxing.html )。沒有採:受測會談要用這台機器的登入,而題目全是自製;限制寫在報告。
- 第 3、4、5、7 組是這套評測自己的判分與命令列行為,沒有外部做法可查。

## 可機械檢查的發現

機檢:test-gap 邊界-sonnet#F1,邊界-sonnet#F2,資源-sonnet#F1,資源-sonnet#F2
機檢:dup-impl 架構對齊-sonnet#1
