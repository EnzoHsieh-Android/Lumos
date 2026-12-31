# 第 1 輪收貨

三席都在 2026-12-31 交回,模型實查是 claude-sonnet-5-6。架構對齊席零發現;它的報告沒有引句可驗(零發現本來就沒有)。另外兩席引句全部錨得到。
派工單原本只寫席名欄 name,seat-check 認不得;收貨時補上 seat 與 auditor 欄,席名、鏡頭、材料沒變。
正確性乙席跑簽章檢查時,工具自動在治理帳多記一筆擋下紀錄;帳是只增不改的,留著一起提交。

preflight-4: 不適用(代碼審)

## 先查世界

- 朗讀文字那一組:PRIOR-ART: 查 W3C 的 SVG 無障礙對應(https://www.w3.org/TR/svg-aam/ )與 ACT 規則(https://www.w3.org/WAI/standards-guidelines/act/rules/7d6734/2022-06-23/ )。搜尋結果沒有直接寫「aria-label 一定蓋過 desc」的條文,只有 2019 年郵件列表的非正式排序(https://lists.w3.org/Archives/Public/public-aria/2019Jun/0017.html )。不管誰優先,同一張圖兩句矛盾都要改,所以把朗讀文字改成跟內文一致。
- Codex 沒驗那一組:PRIOR-ART: 再查一次 Codex 官方掛鉤文件(https://developers.openai.com/codex/hooks ),搜尋結果仍找不到「附的字模型何時看到」的說明,維持「沒驗」。
- 其餘是本專案文字前後不一,沒有外部做法可查。

## 重現表

| 編號 | 席與報告條目 | 怎麼重現 | 結果 | 去向 |
|---|---|---|---|---|
| a1 | 正確性甲-sonnet F1 | 抽出 assets/*.svg 的 aria-label 找「改檔前」「before you edit」 | HIT,stack-gate 中英兩張 | 折:改成「改檔時」/「when you edit」 |
| a2 | 正確性甲-sonnet F2 | 搜「改完那一次」,看同一句有沒有寫 Codex | HIT,四處,另多找到 ARCHITECTURE 總圖一處 | 折:五處都補「Claude Code 實測,Codex 沒驗」 |
| a3 | 正確性甲-sonnet F3 | 看調研篇 status 與 RETIRE-IF | HIT | 折:改成「就不再回頭量(本篇已標完成)」 |
| a4 | 正確性甲-sonnet F4 | 對研究報告:84 次裡 48% 是「壓縮掉的不算沒看過」,算進去是 73%;計劃的 315 檔次是「這一段對話」=算進去 | HIT,口徑不同,認改檔的程式也不同支 | 折:在那句補上口徑,寫明次數不能互比 |
| b1 | 正確性乙-sonnet F1 | lumos anchor verify | HIT,五支檔待重簽 | 折:流程項。協調者 Oreo 已同意代簽,條件是放在代碼審收斂之後;推送前補簽 |
| b2 | 正確性乙-sonnet F2 | 看 reference.md 那一節的「天花板」行 | HIT | 折:改成「Claude 自己判」並指回先跑 lumos impact |
| b3 | 正確性乙-sonnet F3 | 搜技能檔的「改完那一次」 | HIT,八份慣例技能加兩處 | 折:全部補「Codex 沒驗」 |
| b4 | 正確性乙-sonnet F4 | 搜「動手時順答」與掛鉤內部說明 | HIT,輸出兩句、內部說明兩句 | 折:改成「拿這次改動答」;量測測試的假輸入跟著換字。只改字,沒動判斷 |

架構對齊席附帶提到的兩句內部說明就是 b4 後半,一起改了;風險審查那兩張圖跟產生器不同在主線上就有,這次沒動。

同一次順便全文再搜「動手前判/看/推」「改檔前推/看」:剩下的都是歷史計劃名、舊字樣的測試輸入,以及「自己動手前先查」這種叫人先做的句子,不是在說系統會先附。
