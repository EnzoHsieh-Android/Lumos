# code-CSharp實驗小修第二批 r1 收貨紀錄

兩席(正確性-sonnet、架構對齊-sonnet)同輪收齊後才寫進卷證;報告從逐字稿原樣存檔(完成通知會把角括號轉成跳脫字,不從通知抄)。正確性席原本最後一行「max severity: minor」被收貨工具當成格式錯的嚴重度行(`report-normalize --write` 轉不了),第 2 條引句把雙引號寫成反斜線跳脫、錨不到凍結快照;兩處都退回該席自己重交整份(只改這兩處格式,內容與判斷未改),重交版全數錨定、已是正規化格式。架構對齊席報告原樣即正規化、全數錨定。

派工時圖譜鏡頭算超時(暖快取時「外部碼表補選因時間上限中止」),兩席都沒拿到固定席筆記;正確性席照實寫明不用逐條答。本批改的都是給人看的輸出與新檔骨架,改到的檔的家筆記已在第 2 步回頭重讀對照過(五篇、判定皆無失效句)。

## 發現與去向

| id | 席 | 原報 | 去向 | 摘要 |
|---|---|---|---|---|
| c1 | 正確性-sonnet | minor | 折入 | new project 骨架提示句帶 [[Systems/X]],每個新計劃多一個指不到的連結 |
| c2 | 正確性-sonnet | minor | 折入 | 派工要求標籤自帶括號,pitfalls 與 loop next 都把它包在括號裡,成了括號套括號 |
| a1 | 架構對齊-sonnet | major | 折入 | 合併快篩判 C# 用字面比對 "csharp-xunit",繞過唯一判斷入口 _bound_is_cs |
| a2 | 架構對齊-sonnet | minor | 折入 | 綁定名 + 換 . 的寫法重複(席位說三份,實查是 _bound_cs_judge 與新增的 _bt_cs_ran_count 兩份) |

本輪有 major,原報 minor 一律折入、不放行。

## 機械重現

| id | 重現 | 結果 |
|---|---|---|
| c1 | 新斷言「骨架正文不帶 [[」在修前程式跑 | HIT:t_csharp_lab_fixes2_new_project 紅 |
| c2 | 新斷言「標籤本身不帶括號」在修前程式跑;另在修前分支跑 pitfalls 親眼看到「單reviewer(必派(缺席只提醒、問閘不擋))」 | HIT:t_csharp_lab_fixes2_requirement_label 紅 |
| a1 | 測試裡把 _BOUND_CS_PROFILES 多加一個 C# 平台名,修前程式對那個平台不印補充句 | HIT:t_csharp_lab_fixes2_merge_msg 紅 |
| a2 | grep `replace("+", ".")` | HIT:兩處重複(不是三處) |

## 分組(依根因)

1. 繞過既有單一判斷入口(a1):全檔 grep `"csharp-xunit"` 的比對,本批新增的只有 _kill_merge_ready 這一處;改呼叫 _bound_is_cs。
2. 同一轉換寫兩份(a2):抽成 _bound_cs_name,兩處都改用它。
3. 給人看的字串會被別處再加工(c1、c2):c1 提示句不再寫連結語法,改成跟既有 lint 提醒同一種寫法 `Systems/<名稱>`;c2 三個標籤改用分號、逗號,不帶括號,兩個呼叫端(loop next 應派行、pitfalls 分級說明行)一起受惠;同步改測試期望與派工鏡頭筆記那行。

## 先查世界

- PRIOR-ART:a1、a2 查「同一判斷只放一處」——DRY 與單一真相來源的通用做法是把重複的判斷抽成具名的判斷函式或常數,改一處就全改(https://archman.dev/docs/core-design-and-programming-principles/general-principles/dry 、https://natlund.github.io/software_engineering/principles_of_code_structure/single-source-of-truth/)。採用:改走既有的 _bound_is_cs、抽 _bound_cs_name;不採另立一張 C# 平台表。
- PRIOR-ART:c1 查連結語法放進程式碼標記算不算連結——Obsidian 論壇回報程式碼標記裡的連結語法在自動完成、未連結提及等處仍被當成連結處理(https://forum.obsidian.md/t/link-and-tag-autocompletion-activate-in-code-blocks-and-inline-code/6635/11 、https://forum.obsidian.md/t/ignore-or-prevent-linking-in-code-blocks/53413)。採用:提示句根本不寫連結語法;排除「包進反引號就好」的修法。
- PRIOR-ART:c2 是本 repo 輸出慣例,沒有外部做法可比。

## 修補後檢查

(見下方,修補提交後補)
