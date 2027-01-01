# r6 收貨紀錄(複看輪,2 席,4 條;重大 1 條)

代號:cor=正確性、sec=資安。

## 收貨
- 兩席逐字稿的 model 欄都是 claude-sonnet-5-6;席位唯讀,repo 沒被動過。報告從逐字稿抽出來存,沒有改字。
- 沒派外家席:以下是單家族視角。
- 上一輪三條(強制推送、沒人保護的 master、標籤):兩席各照原案例在修前修後重跑,都收掉。

## 重現

| 組 | 發現 | 重現 | 歸因 | 怎麼處置 |
|---|---|---|---|---|
| 甲 可信版本太舊,看不出宣告被拿掉 | cor-F1 | HIT(新考題 t_choice_ci_removed_anywhere 修前紅:合併請求、直接推 master、宣告只在 master 三條) | 這次修補造成 | 折:另看幾個主線版本,只用來變嚴;合併請求跟要進的分支比 |
| 甲 強制推送蓋掉加宣告的提交 | sec-F1 | HIT(同一支考題修前紅) | 這次修補造成 | 折:同上,推之前的舊值也看 |
| 乙 說明寫得比程式多 | cor-F2 | HIT(讀碼:空樹時排除資料夾提早返回) | 原有漏查(行為),這次修補造成(說明) | 折:改說明;行為只會多查,不動 |
| 乙 考題的翻紅說明寫多了 | cor-F3 | HIT(席位改壞後只紅一條) | 這次修補造成 | 折:改成實際會紅的那條 |

regression:cor-F1、sec-F1、cor-F3。沒有附理由放行。

機檢:git-range 正確性-sonnet#F1,資安-sonnet#F1
機檢:stale-text 正確性-sonnet#F2,正確性-sonnet#F3

## 先查世界
甲組的根因(設定該信哪一版)連續多輪出重大,修法與方向都查。

PRIOR-ART:
- GitHub Actions 官方文件:`github.base_ref` 是合併請求的目標分支,只在合併請求事件有值(https://docs.github.com/en/actions/reference/workflows-and-actions/contexts)。採用:合併請求跟它比。
- GitHub 的程式碼負責人檔讀合併請求目標分支那一版(https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)。採用:目標那一側。
- GitHub 對 pull_request_target 的說明:流程檔取自預設分支、不取合併請求帶來的(https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target)。採用:會放寬的東西不信被審的那一側。
- 「同時對照好幾個主線版本、只往嚴的方向用」沒有查到現成工具這樣寫(查詞:policy check config removed compare base branch、github.base_ref target branch),這是自己的推論,由考題守。
方向:要換 — 不再找「一個最該信的版本」;放寬的要全部同意,被拿掉的看到一個就算。來源同上第二、三條只支持「不信被審的那一側」這半。代裁,待複核。

## 修完的檢查
- 新考題 9 條,修前紅 5 條(合併請求交目標分支那條也紅),自己另找的「照舊的放寬」兩條也先紅再修。
- 9 處改壞都是斷言紅,輸出在 r6-改壞實跑.txt。
- 相關測試 2425 條全過(選擇點、排除資料夾、原始碼集宣告、雲端補查各題)。
