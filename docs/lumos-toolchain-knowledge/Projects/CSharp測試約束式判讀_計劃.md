---
type: project
status: superseded
created: 2026-12-07
updated: 2026-12-07
tags:
  - type/project
  - status/superseded
  - scope/guards-gates
related:
  - "[[Projects/CSharp測試比對_計劃]]"
lands_in:
  - Systems/test-guard
  - Systems/csharp規則包
---
# CSharp測試約束式判讀_計劃

> **★已被取代(2026-12-21)★**:這份要做的 NUnit 約束判讀(約束改了算期望值被改)已由 [[Projects/CSharp測試比對第二版_計劃]] 範圍 3 做掉,本篇只留作歷史。

(排隊中,不在這次實作。從 [[Projects/CSharp測試比對_計劃]] 第三輪設計審移出(2026-12-07):那份的 NUnit 約束式改成不判期望值、列進抓不到清單 `_TG_LIMITS`,這份等它落地後再開工。`lands_in` 是預定落點,開工時照實核對。)

## 摘要

- **做一件事。** 讓推送前的測試防竄改比對抓得到 NUnit 約束式(`Assert.That(x, Is.EqualTo(y))` 這類)的期望值被改。
- **現在的狀態:** [[Projects/CSharp測試比對_計劃]] 對約束式不判期望值;同一句斷言的期望值從 `0` 改成 `1`,那份比對不報。

## 白話

NUnit 有一種寫法是把「要等於多少」寫成一串約束:`Assert.That(結果, Is.EqualTo(5).Within(0.01))`。答案藏在這串的第一個括號裡,後面還可能接修飾。比對要先把這串拆開,才知道哪個數字是答案、哪個只是誤差範圍;拆法沒想清楚之前,寧可先不判。

## 動機

NUnit 約束式的期望值被改,[[Projects/CSharp測試比對_計劃]] 目前抓不到(那份範圍 3 寫明不判、列進 `_TG_LIMITS`)。工作三十六判讀為真的期望值改動裡至少有一筆是約束式(npgsql eaa88b87bc `DataAdapter_update_return_value2`,`Is.EqualTo(0)` 改成 `Is.EqualTo(1)`;那份預期值表 S5 那一列)。

## 第三輪設計審量到的兩個坑

出處:`governance/review-reports/CSharp測試比對/r3-intake.md`(〈編排者重現〉與〈判讀〉;各席原報告在同目錄 `r3-*-sonnet.md`)。

- **收任意深度時輸出對鏈長平方。** 把 `Assert.That` 引數裡的呼叫全收,實際值那一格的長流暢鏈每一層呼叫的原文都包含前面整串,輸出對鏈長是平方。三席各自用 ast-grep 0.51.2 自造規則量:約 9KB 的鏈輸出 56MB、10KB 輸出 133MB、21KB 輸出 283MB。超過輸出上限只報不擋,等於留一個繞過口(把實際值寫成長鏈就讓整支檔沒比)。
- **只收最外層時期望值取錯。** `Is.EqualTo(5).Within(0.01)` 最外層的呼叫是 `.Within(0.01)`,帶回的引數是 `0.01` 而不是 `5`;`.IgnoreCase` 這種不帶括號的屬性結尾,最外層根本不是呼叫,收不到。

## 席位一致的修法方向(開工時再設計、再審)

- 只收約束頭(`Is.`、`Has.`、`Does.` 開頭)那一層,不收實際值那一格。
- 只看 `Assert.That` 的第二個引數起(第一個是實際值)。
- 斷言頭比法跟 [[Projects/CSharp測試比對_計劃]] 範圍 3 同一套:去泛型、容 `NUnit.Framework.` 前綴與 `global::`。
- 修飾鏈(`.Within`、`.IgnoreCase`)怎麼進分組鍵、期望值從鏈的哪一節取,開工時寫成條款。

PRIOR-ART: 排隊中,開工時補(第三輪設計審查過的世界解見 `r3-intake.md`〈先查世界〉組二:NUnit 約束模型 https://docs.nunit.org/articles/nunit/writing-tests/constraints/Constraints.html 、ast-grep `constraints`)。

RETIRE-IF: [[Projects/CSharp測試比對_計劃]] 被撤回或改 `superseded`(這份依賴它的比對骨架),或那份落地後 12 週的到期重看裡,接上的 C# 專案 NUnit 約束式的期望值改動一筆都沒有(沒有需求)。

REVISIT:[when-status:Projects/CSharp測試比對_計劃=done|superseded][by:2027-06-30] 比對那份落地(或撤回)後決定這份開不開工;開工時補齊依據來源、驗收條款、預期值表與回退 [closed:2026-12-21 約束判讀已在第二版做掉]

## 依據來源

排隊中,只列定方向的依據;開工時照設計補齊每個機制一列。

| 機制 | 依據 | 出處 |
|---|---|---|
| 只收約束頭(`Is.`、`Has.`、`Does.` 開頭)那一層、不收實際值那一格 | 收任意深度時輸出對鏈長平方(約 10KB 的鏈輸出 133MB),等於留一個繞過口 | 讀卷證:`governance/review-reports/CSharp測試比對/r3-intake.md`〈編排者重現〉 |
| 只看 `Assert.That` 的第二個引數起 | 第一個引數是實際值;只收最外層呼叫時 `Is.EqualTo(5).Within(0.01)` 會取成 `0.01` | 讀卷證:`governance/review-reports/CSharp測試比對/r3-intake.md`〈判讀〉;NUnit 約束模型 https://docs.nunit.org/articles/nunit/writing-tests/constraints/Constraints.html |

## 不做(這次)

- 這次只排隊,不寫條款、不改程式。
