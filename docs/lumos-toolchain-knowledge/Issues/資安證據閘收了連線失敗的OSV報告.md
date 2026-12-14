---
type: issue
status: done
created: 2026-12-08
updated: 2026-12-15
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/done
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
  PITFALL:OSV-Scanner 連不上漏洞庫時結束碼 127、報告照寫且 0 筆結果,照技能檔填法登記後相依掃描那一項被判合格 [出處:2026-12-08 CSharp資安第三方掃描設計審第二輪邊界席 F1,實餵重現] [根因:閘只讀報告內容;連線失敗的 SARIF 沒有結果、執行紀錄欄是空的,覆蓋證明那份 JSON 照樣列出鎖檔裡的套件,跟掃完且乾淨的報告分不出來;工具的結束碼不在證據裡] [repro:HTTPS_PROXY=http://127.0.0.1:9 osv-scanner scan source --format sarif --output-file d.sarif -L <帶公告的鎖檔> 結束碼 127 且 d.sarif 有 0 筆結果,再照 csharp-idioms 技能檔的相依掃描填法餵閘] [修法:2026-12-15 覆蓋證明是 osv_packages 的證據必帶 exit_codes,沒記或不是掃完的值判 invalid,見正文〈修補〉] [test:t_secev_osv_exit_codes]
related:
  - "[[Projects/CSharp資安第三方掃描_計劃]]"
  - "[[Systems/安全證據閘]]"
---
# 資安證據閘收了連線失敗的OSV報告

## 症狀

OSV-Scanner 連不上漏洞庫時,結束碼是 127,卻照樣把 SARIF 與 JSON 兩份報告寫出來,SARIF 裡 0 筆結果。把這兩份照 csharp-idioms 技能檔〈相依套件弱點掃描當資安證據〉的填法登記,資安證據閘([[Systems/安全證據閘]])對相依掃描那一項判合格(`qualified`)。等於「沒掃」被登記成「掃過、宣告的沒命中」。

實測 2026-12-08(OSV-Scanner 2.5.1;實餵用測試總檔的建構器造的最小專案):

| 鎖檔 | 連線 | 結束碼 | SARIF 結果數 | 餵閘後相依掃描那一項 |
|---|---|---|---|---|
| 帶一則高風險公告(`CVE-2024-21907`) | 連不上(`HTTPS_PROXY=http://127.0.0.1:9`) | 127 | 0 | `qualified` |
| 同一支 | 連得上 | 1 | 1 | `failed:finding_unresolved` |

## 根因

閘只讀報告檔的內容。連線失敗的那份 SARIF 沒有結果,執行紀錄那一欄(`invocations`)在連得上與連不上時都是空陣列;當覆蓋證明的那份 JSON 照樣列出鎖檔裡的套件,套件數不是 0。兩份都跟「掃完、乾淨」的報告長得一樣。工具的結束碼不在證據的欄位裡,閘拿不到。

報告裡有沒有別的欄位分得出這兩種情形,只看過上面兩欄,其他沒查 ⚠。

## 現在怎麼繞

技能檔教兩件(靠人照做,閘不擋):結束碼只有 0 與 1 算掃完,其他一律不登記,兩道指令的結束碼寫進證據的環境說明;每次重掃時同一趟把校準樣本也重掃一次,要報出那一則才算這一次有在作用。

## 什麼條件算修好

把連線失敗時寫出來的那兩份報告餵閘,相依掃描那一項不再判合格。做法沒定(例:證據要帶掃描的結束碼,或同一趟的校準樣本報告要一起驗)。修好那一次,把技能檔結束碼那一條改成「閘會擋」。提出這個問題的那份設計([[Projects/CSharp資安第三方掃描_計劃]])只改文件,不改閘。

## 修補(2026-12-15)

先查官方輸出文件(google.github.io/osv-scanner/output):SARIF 沒有 `invocations`、也沒有時間欄;JSON 沒有「查庫成功」的欄位;結束碼 0 是乾淨、1 是有發現、127 一般錯誤、128 沒套件、129 以上是非結果類錯誤。報告內容本身分不出「連不上」跟「掃完、乾淨」,所以走單上建議的第一條:證據要帶結束碼。

- 證據項新增 `exit_codes`(只有 `sarif` 能寫):物件,鍵只收 `report`、`coverage`、`calibration`,值是整數;形狀不對整塊圍欄判 `evidence_fence_invalid`。
- 工具的覆蓋證明是 `osv_packages` 時必填:少一道判 `invalid:scan_exit_unrecorded`;報告或覆蓋證明不是 0 或 1、校準不是 1(校準樣本帶已知公告,要報出那一則)判 `invalid:scan_exit_failed`。沒有校準檔時不要求校準那一道(照舊判沒校準)。
- 其他覆蓋證明(semgrep 掃過的路徑、trivy 與 checkov 的計數、ZAP 統計、SARIF 執行紀錄)本身要掃了才數得到,不要求結束碼。
- 測試:`t_secev_osv_exit_codes`(連線失敗那份報告的形狀沒帶結束碼、帶 127、128、校準 0 等都不判合格);`t_secev_s36_vulndb` 的樣本改成帶三道結束碼——它原本「第 14 天判合格」的那筆就是 0 筆結果、沒有結束碼的形狀,照新規則證明不了掃過,期望本身要跟著改,測的漏洞庫天數邊界不變。
- csharp-idioms 的掃描參考檔與資安護欄手冊改成「結束碼填 `exit_codes`,閘會擋」。

還剩(寫成 [[Systems/安全證據閘]] 的 REVISIT):結束碼是登記的人照抄的數字,校準樣本是不是跟報告同一趟掃的閘仍看不到。
