# code-CSharp規則包地基 r2 收貨(2026-12-08)

修訂輪:三席全新(正確性-sonnet 審 r2-repair-C.patch、測試-sonnet 審 r2-repair-T.patch、架構對齊-sonnet 審 r2-repair-C.patch),不給前一輪報告與結論。修補鏡頭見 r2-repair-binding.json;修正關卡 `lumos loop fix-check --round r1` 全部通過。
裁定處標:編排者依使用者「無人值守，你幫我做最佳判斷」授權代裁,待使用者複核。

## 機械收貨

- 三份報告從逐字稿原樣存檔;`report-normalize` 三份都已是正規化格式;`quote-check` 對 r2-snapshot.patch:正確性、測試全數錨定,架構對齊是 clean 報告(沒有引句)。
- 席位臨時目錄 `/tmp/lumos-seat-work/code-CSharp規則包地基` 收齊後已刪。

## 重現表(編排者)

| id | 做了什麼 | 結果 |
|---|---|---|
| c1 | 席位附重現(技能文件 chmod 000 → PermissionError traceback、rc1) | 採信(席位附命令與輸出;離開碼仍非零,未另跑) |
| t1 | 席位附重現(SKILL.md 範本 `--format sarif` 改 `--format json`,`-k t_csharp_idioms_stop_recipe_allowed` 38 passed) | 採信(未另跑);席位自述「實際後果沒驗證」 |
| t2 | 席位附重現(三處在整句後接矛盾補述,38 passed) | 採信(未另跑) |

## 修補因果

- c1:未判定(修前讀檔同樣沒接 OSError;修補新加的 `_alert_read` 只接了 UnicodeDecodeError 與檔不在)。
- t1:有證據的原有漏查(範本斷言不在這次差異裡)。
- t2:未判定(整句比對是這次修補新增,但「句子還在、意思被反轉」這個缺口修前短字比對時就在)。
- 沒有判定為修復回歸的發現;因有未判定,記帳不帶 `--regression-set`。

## 先查世界

- 本輪沒有折入,不修,不另查。

## 處置

本輪沒有 major。三條 minor 全部放行,不折:
- c1:讀檔權限錯誤噴 traceback——修前就在、離開碼仍是 1(閘不會漏放)、單人自用工具少見;併入下一份第 4 層計劃(C# 資安靜態檢查,會改同一支自檢程式)的範圍一起補。
- t1:技能文件範本的 `--format sarif` 沒被測試釘——現行文件正確,只有文件被改錯才出事;併入下一份第 4 層計劃補一條斷言。
- t2:整句比對擋不了句後接矛盾補述——風險限於文字,規則實際行為正確;併入下一份第 4 層計劃評估要不要加負向斷言。
架構對齊席順帶提醒(不是發現):Kotlin 規則的 `ignores` 仍用目錄名 glob(例 `**/src/test*/**`),可能有同類的祖先目錄問題;原有的、不在本輪範圍,收尾報告列給使用者。
