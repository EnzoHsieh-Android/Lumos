# r1 收貨紀錄(code-小缺口第二批)

high,七席(正確性、邊界、整合、資源、通才、架構對齊、資安,都是 claude-sonnet 全新)。引句全錨定;資安 0 條;證據包 1 筆七席都判誤報(`with open` 會關檔),編排者看過同意。沒派外家:單家族視角。

preflight-4: ran

## 重現表

先寫測試、在被審的那一版上跑,紅了才算重現(指令:`python3.14 -B scripts/test_lumos.py -k <關鍵字>`)。

| 編號 | 發現 | 來源 | 結果 |
|---|---|---|---|
| a1 | 有一份材料讀不到照擋,還叫人填部分加總;材料後面加說明文字也比不中整份 | 正確性 F2、邊界 F2、整合 F1、資源 F1、通才 F3 | HIT:`t_canary_scope_lines_dispatch_pass` 的「有一包已經讀不到」「唯一一包讀不到」「說明文字」三案 rc2 |
| a2 | 材料的相對路徑沒接 repo 根,換目錄記帳誤擋 | 邊界 F1、通才 F4、正確性 F2 | HIT:「寫 repo 相對路徑、從別的目錄記帳」rc2 |
| a3 | `.diff` 不算包 | 邊界 F3、通才 F3 | HIT:「副檔名是 .diff 的包」沒給改填的數字 |
| a4 | 最外層是各包總表時,別席的包算進這一席 | 通才 F1 | HIT:「最外層是各包總表」rc0 漏擋 |
| a5 | 同一份檔兩種寫法算兩次;參考筆記算進「剛好等於」而誤擋 | 邊界 F4、資源 F3、正確性 F5、通才 F3 | HIT:「另附參考筆記」rc2;算兩次那半在接上 repo 根之後才測得到(拿掉去重會紅) |
| b1 | 平台根在隔壁 repo 或子模組,風險高一律誤判成新測試 | 通才 F2、正確性 F3 | HIT:`t_spec_gate_high_keeps_unverifiable` ①② |
| b2 | 部分複製離線,讀不到被當不存在 | 資源 F2 | HIT:同一支 ③。席位說 git grep 回 128;本機 git 2.54 實測檔案內容讀不到時回 1、只在錯誤輸出留一行,所以只看回傳碼不夠 |
| c1 | 既有測試 `t_kotlin_rulepack_check_unchanged_by_alert_pack` 還比對拿掉的字 | 正確性 F1 | HIT:樣式對不上新輸出;改完 26 條全過。這支在本機要 194 秒、主線版 196 秒,都超過 180 秒上限,不是這批造成 |
| d1 | 只靠人驗的 [keeps] 在淺複製被風險低擋 | 正確性 F4 | HIT:`t_spec_gate_keeps_manual_shallow` 風險低那案 |
| e1 | S3 寫「淺複製都擋」,計劃沒提交時實際不擋 | 邊界 F5 | HIT:讀條款與程式,字面不一致;改條款 |
| f1 | `canary record --help` 還寫不進任何閘 | 整合 F2 | HIT:讀說明字串 |
| f2 | 代碼審手冊範本、手冊 05 記帳那列沒跟上 | 整合 F3 | HIT:讀那兩處 |
| g1 | 測試輔助 `_hk_plan` 重寫了 `_sg_plan` | 架構對齊 F1 | HIT:換成既有那支,測試照過 |

13 條全部折入,沒有放行或駁回。

## 根因分組與修法

- A(a1–a5):判不準還照擋,而且給猜的數字。改成只在確定時擋:每份材料都讀得到、實際檔案去重之後加起來還不到填的行數。只有一份材料才給改填的數字。拿真帳回算:546 筆裡擋 55 筆(修前 56),抓錯的能力留著。
- B(b1、b2):把「查不到」當「不存在」。查詢改成三態,沒查成的只講沒驗。
- C(c1、f1、f2、g1):改行為時漏掉的測試、說明、手冊、既有輔助。
- D(d1、e1):條件比實際需要寬。

## 先查世界

PRIOR-ART: A 組:掃描工具把「沒跑完」跟「有問題」分開報——ASH 把用了不認得的離開碼的掃描器標 ERROR、結果不評分(https://awslabs.github.io/automated-security-helper/main/how-to/troubleshoot/ );SonarQube CLI 把「有問題但分析成功」與「分析失敗」分成不同離開碼(https://docs.sonarsource.com/sonarqube-cli/using-sonarqube-cli/exit-codes )。採用「分開」;不採它們預設失敗就擋,因為這裡擋的是記帳,判不準就擋會逼人改派工單湊過,而漏掉一筆只是少一個提醒。
PRIOR-ART: B 組:`git grep` 只看指定的樹,看進子模組要另外帶選項而且子模組要取出來(https://git-scm.com/docs/git-grep )。查到的頁面沒講回傳碼,所以本機實測(見 b2)。本 repo 筆記綁定那一道遇到子模組已經判「判不了」,同一套判法抽出來共用。
PRIOR-ART: C、D 組:本 repo 自己的字句與測試,沒有要查的外部做法。

機檢:path-boundary 邊界-sonnet#F1
機檢:exit-code 資源-sonnet#F2
機檢:dup-impl 架構對齊-sonnet#F1

## 新增殘留

沒有(各席與編排者都看過這個範圍沒動 `governance/residual-index.json`)。
