# r1 收貨紀錄

preflight-4: ran

## 前掃(claude-sonnet-5-6,2026-12-28)

語意類命中,修改前 → 後:
- 「那個設定本來只給測試用」→ Kotlin 的原本給測試用,C#、Swift 後來當使用者出口。
- 「跟主線設定排除的目錄同一個規矩」→ 刪掉;兩者在沒有主線時不同。
- 「出路是主線設定排除那個目錄」→ 逐行放行或單次略過;排除目錄只收特定形狀的路徑。
- 「逐筆確認」→ 由人確認;現有放行可以整批確認。
- 「舊版看不懂會略過,不用清」→ 回退時要刪,舊版會算成新增告警。
- 「編碼不是 UTF-8」→ 只有 C#、Swift 嚴格解。
- 時限題列了四個設定 → 只有單次 git 那一個影響這一道,其餘會空過。

存在與一致類(直接修,不算發現):用詞補定義、協調者條件補原文、三處「有沒有宣告」統一、帳補「沒查成」狀態、只刪行的檔補去向、設定檔讀不懂時怎麼判、波及的其他閘列出來、環境設定補第四類。

核心裁定變動:被推翻的舊裁定多列一條(C#、Swift 的生效日出口),交席位審。

## 收貨(6 席,49 條,blocking 32)

代號:cor=正確性、edge=邊界、int=整合、res=資源、rb=回滾、arch=架構對齊;數字是該席報告裡的 F 編號。

- 引句:六份全數錨定;路徑檢查沒有不存在的檔;席位沒有改動 repo。
- 重現方式照實分兩種:守的測試找不到(cor-F1、edge-F2)由席位實跑,編排者讀推送判定那段程式確認「沒有守的測試就回空清單」;其餘是編排者讀程式與計劃原文核對,沒有逐條另外跑。實作時每條都有先紅的測試。
- 沒有剔除,沒有附理由放行。

| 組 | 發現 | 核對 | 折到計劃哪裡 |
|---|---|---|---|
| 守的測試找不到 | cor-F1 edge-F2 int-F1 | 採信 | 〈守的測試找不到〉、S22 |
| 拿掉平台宣告 | cor-F2 edge-F1 int-F2 | 採信 | 〈讀被推的那一版〉、S7 |
| 清單不完整、去向缺漏 | cor-F3 cor-F6 edge-F3 edge-F5 edge-F6 edge-F7 edge-F11 edge-F12 edge-F14 rb-F5 rb-F7 rb-F8 | 採信 | 〈正向對帳〉、S1 S2 S3 S9 S10 |
| 自動產生檔頭 | cor-F7 edge-F4 | 採信 | 〈從哪裡算起〉〈正向對帳〉、S4 |
| 逾時的出路 | cor-F4 edge-F8 res-F1 rb-F2 | 採信 | 〈沒查成就擋〉、S10 S24 |
| 對照樣本 | cor-F8 res-F2 | 採信 | 〈對照樣本〉、S8 S24 |
| 單次略過 | cor-F5 cor-F9 edge-F9 edge-F10 int-F3 int-F4 int-F6 res-F6 rb-F1 rb-F4 arch-F1 | 採信 | 〈單次略過〉〈帳〉、S11 S15 S19 S23 |
| 圖形介面推送 | rb-F3 | 採信 | 不加機制;〈不做〉與〈實務隱患〉寫出路 |
| 別的閘的生效日 | int-F5 | 採信 | 〈測試用設定〉登記成使用者可用 |
| 找測試那一步 | res-F3 res-F4 res-F5 | 採信 | 不寫暫存目錄,從版本庫逐支讀 |
| 回退與上線 | rb-F6 rb-F9 | 採信 | 〈被推翻的舊裁定〉〈回退〉〈實務隱患〉 |
| 登記表 | cor-F10 edge-F13 | 採信 | 〈測試用設定〉〈帳〉、S21 |
| 筆記與說明 | int-F7 int-F8 arch-F2 | 採信 | `lands_in`、S20 |

機檢:type-shape 邊界-sonnet#F11
機檢:decode-error 邊界-sonnet#F12
機檢:unicode-norm 邊界-sonnet#F5

## 先查世界

- PRIOR-ART: 守的測試找不到——pytest 沒收到任何測試時用專屬的失敗離開碼 5(https://docs.pytest.org/en/stable/reference/exit-codes.html )。採用:寫了測試卻找不到就是沒查成。
- PRIOR-ART: 分兩次推與略過後不再看——SonarQube 的合併請求分析比對目標分支的全部改動(https://docs.sonarsource.com/sonarqube-server/latest/user-guide/about-new-code/ );Semgrep 建議基準用合併基底(https://semgrep.dev/docs/semgrep-ci/ci-environment-variables )。採用:功能分支從分岔點算起。
- PRIOR-ART: 工具出錯怎麼辦——Semgrep 預設內部錯誤回 0、不擋(https://docs.semgrep.dev/semgrep-ci/configuring-blocking-and-errors-in-ci )。排除:跟這次的完成條件相反。
- PRIOR-ART: 自動產生的檔——Roslyn 看檔名與檔頭(https://github.com/dotnet/roslyn/blob/main/src/Compilers/Core/Portable/SourceGeneration/GeneratedCodeUtilities.cs )。採用規則,但檔頭只認可信版本,因為被審的人可以自己加檔頭。
- PRIOR-ART: 從版本庫取檔——`git archive` 會照屬性略過檔案(https://git-scm.com/docs/gitattributes )。排除,改逐支讀。
- PRIOR-ART: 拿掉宣告、單次略過、登記表、逾時分類、筆記落點——是本專案自己的慣例對齊,沒有另外上網查;比對的是主程式既有的略過寫法與可信版本讀法。
