# code-代碼審收尾順序 r1 收貨紀錄

七席全回(正確性、邊界、整合、資源、通才、架構對齊、資安),都是 sonnet,沒派外家席(單家族視角)。整份凍結 patch 4952 行超過 1800,拆成程式包(正確性、資源、通才、架構對齊)、測試包(邊界)、文件包(整合)三包;資安席看整份。帳本與已入帳卷證那 1441 行只給資安席。派工詞全文在 r1-dispatch-prompts.md(派工訊息本身只帶標記行與檔案路徑,席位先讀檔)。

報告從各席逐字稿原樣存檔(完成通知會把角括號轉成跳脫字)。第一次交回時五席(正確性、邊界、資源、通才、資安)最後一行是派工詞要求的「max severity: …」,report-normalize 判成沒獨立成行的等級宣告、機器轉不了;資源席另有一句總結句提到「major 以上」。退回這五席只改這兩處格式(內容與等級不動),存的是重交版。收貨時 repo 沒被動過(`git status` 只有本卷證目錄;`git reflog` 最新仍是派工時的 d44baf459)。quote-check 七份全數錨定,refcheck 全部對得上,seat-check 只有「報告沒提派工單材料檔名」的觀測提醒。

圖譜鏡頭:七席都回報派工鏡頭計算超時、沒附固定席節點(派工前一刻在會談專案暖過快取,單次算 70 秒,仍超過掛鉤上限)。整合席自己對照了 bound-tests-gate 的 ★INVARIANT★ 判不影響。下一輪派工前改手跑 `lumos impact --diff` 把固定席貼進派工詞。

本輪發現共 20 條,全部 minor:正1、正2、正3、正4、邊1、整1、整2、整3、整4、整5、源1、源2、通1、通2、通3、通4、通5、架1、架2、安1。

## 根因分組與處置

本輪沒有 major,minor 可附理由放行。折入 10 條、放行 10 條。

- **G1 盲判樣板沒讀後備票**(正2、通4):check 讀盲判時帶表態的 carried_from 當後備分支,`code-loop blind-judge --template` 卻只讀目標分支自己的票,合回主線後 `--missing` 叫人重判 check 已經認了的段。→ 樣板那條路讀目標分支最後一筆表態的情境題 carried_from,有就帶後備讀票;寫入盲判照舊只看目標分支自己的格(寫自己的票是合法的,check 對有票的段本來就用自己的票)。折入。
- **G2 訊息與文件沒跟新範圍對齊**(正1、通3、整2、整4、整5):`code-loop pass` 擋下訊息還寫「範圍是跟主線的分岔點到 HEAD」,推過的分支本機範圍已改成遠端那一版起算(正1 的變窄本身是計劃〈實務隱患〉明寫的行為,只折訊息);兩份手冊說本機 check「問 `lumos push-range`」,實際是 lumos 內直接叫同一支、舊值與候選不同,手跑 push-range 不一定重現,06 那列標題還只講新分支;計劃〈天花板〉4、5 兩條本機與推送範圍不同的形狀沒進手冊;收尾順序第 1 步沒講情境段放行多半到第 4 步才遇到、放行後要重表態;編排者這輪自己新寫的驗證節點 revalidate_when 指「上面列的」卻沒有清單。→ pass 訊息改成講三種形狀;兩份手冊同步改「合回主線再推」段與第 1 步;06 那列標題與輸出欄改成三種形狀;驗證節點改寫成指正文那一節。折入。
- **G3 判斷與註解的清理**(正4、源2):`_codeloop_default_range` 的第三個條件子句恆假(版本不是 HEAD 時 branch 已是 None);`_FINISH_ORDER` 區塊插在簿記檔白名單註解與它的常數中間。→ 拿掉恆假子句、在那行註明;區塊搬到白名單註解前面。行為不變。折入。
- **G4 證據平移邊界沒有測試**(邊1):兩條範圍判斷改成不含端點,測試照綠。→ 補四個端點案例(落在新段第一、最後一行;剛好是舊材料第一、最後一行)。程式不改。折入。
- **放行 正3、源1、通1**(沒有主線也沒有遠端時本機 check 從空樹算,含只在本機的 main):方向是變嚴不是變鬆,跟第一次推送時推送閘從空樹算同一個口徑;計劃〈實務隱患〉明寫「在 main 上、遠端沒有 main 或沒有遠端:改後從空樹算、照擋」,非 main 而沒有任何主線的分支是同一條規則的延伸。這輪把這個形狀寫進兩份手冊(G2)。
- **放行 整1**(第 5 步折入改了非簿記檔回第 3 步、跳過第 1、2 步):這句是已過設計審的計劃原文(範圍 2、做法 3),改要回設計審;漏做第 2 步時推送前的 reread-check 會擋並印「你在第 2 步」,不會靜默漏掉。
- **放行 整3**(計劃〈範圍 10 診斷結果〉還是佔位句):計劃筆記指紋綁設計審帳,這輪不准改;診斷結論在卷證 governance/review-reports/design-代碼審收尾順序/scope10-diagnosis.md。交使用者決定是否另開提交補那一節(回報裡照實寫)。
- **放行 通2、架1**(布林版 `_codeloop_bookkeeping_code` 沒有呼叫者):計劃〈做法〉4 明定「加一個回清單的版本,原布林版改叫它」;刪掉要改計劃,留著不影響行為(兩支判法是同一份,布林版只是包一層)。
- **放行 架2**(`_disp_expired` 比對問題句開頭):表態那一道的 problems 是字串清單、沒有 reason_kind 欄;字樣只有一個產生點,t_finish_order_hint_printers ⑤⑥⑦ 正反兩向守著,改字會翻紅。
- **放行 通5**(舊答案沒有 material 時一律清空 evidence):計劃範圍 3 明寫的過渡行為,一次性成本。
- **放行 安1**(掛鉤提醒句原樣印 ref 名):席位自己標推論;git ref 名不准控制字元與空白,只用 echo 不做 shell 插值,掛鉤其他地方本來就印 ref 名。

## 先查世界

- G1 `PRIOR-ART:` 查「列出待辦的讀取路徑與判定路徑要讀同一份真相」。CQRS 文件(Microsoft、Red Hat)把事件帳當唯一權威,讀側從它衍生;同一件事兩條讀路徑各自折一份,就會有一邊落後。採用:樣板跟 check 用同一支 `_kt_bj_read` 與同一個後備分支來源(表態紀錄的 carried_from),不另寫一份折法。來源:https://learn.microsoft.com/azure/architecture/patterns/cqrs 、 https://www.redhat.com/en/blog/illustrated-cqrs
- G2 `PRIOR-ART:` 文件與訊息對齊行為,沒有新做法;沿用本 repo 既有的「手冊兩份同步、守衛測試比對收尾順序」。查了「CLI error message should describe actual scope」這類詞沒有可借的規則。
- G3 `PRIOR-ART:` 恆假子句屬死碼清理,照代碼審手冊「碰不到的分支刪掉,不補測試」;不另查。
- G4 `PRIOR-ART:` 查邊界值分析對閉區間的測法:ISTQB 白皮書與 SWEN90006 講義都要測兩個端點本身(on point),`<` 與 `<=` 的差別只有端點案例抓得到。採用:兩條範圍判斷各補兩端點案例,改成不含端點逐條確認翻紅。來源:https://istqb.org/wp-content/uploads/2025/10/Boundary-Value-Analysis-white-paper.pdf 、 https://swen90006.github.io/Boundary-Value.html

## 出處清單(修前先列)

- G1 盲判票的讀者:`_kt_bj_read` 的兩個呼叫者(`_kt_sit_verdict_one` 已帶後備、`_cmd_codeloop_blind_judge` 沒帶);`_kt_bj_fold` 另被 gov --stats 用(統計,不分後備,不改)。說法出處:Systems/棧別提問表態閘 carried_from 那條 WHY、兩份手冊「合回主線再推」段。反向案例:目標分支自己有票的段照用自己的票(⑥ 已守);沒有 carried_from 時樣板照舊。
- G2 同一說法的出處:`_codeloop_pass_mech` 擋下訊息;SKILL 與 06 的〈收尾順序〉第 1 步、「合回主線再推」段;06 指令表 push-range 那一列;Systems/pitfalls-code-loop 的 WHY(已寫對,不改);驗證節點 revalidate_when。
- G3 同族:`_codeloop_default_range` 只有這一個恆假子句;白名單註解只隔開這一處。
- G4 同族:`_kt_sit_shift_evidence` 的兩條範圍判斷(舊材料、新段),各補端點。

## 修前紅、修後綠(原始輸出見 r1-repro.txt)

- G1:先加 t_blind_judge_follows_carried_branch ③b,修前 1 條紅(樣板兩段都列);修後綠;副本把修補拿掉再紅。
- G2:t_finish_order_hint_printers ⑥ 多一條「pass 擋下訊息不再說範圍一律是主線分岔點」,副本把訊息改回舊句翻紅。手冊改字由 t_finish_order_docs_match(收尾順序同順序)照綠守住順序;其餘是文字說明。
- G3:純清理,相關子集照綠(codeloop_check_local_range 15、blind_judge_default_range 4、finish_order 11)。
- G4:補的四個端點案例在現行程式綠;副本把舊材料範圍改成不含端點 → 2 條紅,新段範圍改成不含端點 → 4 條紅。
- 保留案例:kt_sit_carry 15、record_expired 5、merge_side_first_push 2、disp_template_carry_empty 2、dispatch_cross_repo 2、blind_judge 整組(見 r1-repro.txt)修後照綠。

## 修補因果核對

第 1 輪,沒有上一輪修補,`--regression-set` 不適用。
