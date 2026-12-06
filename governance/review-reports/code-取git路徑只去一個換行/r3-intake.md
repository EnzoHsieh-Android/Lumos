# code-取git路徑只去一個換行 r3 收貨紀錄

範圍:2263c81cf3dd06ac7193bdebff9a31fd11610c0a..fcc5be04b933a54c1ac97d36de2c6b18b83f0fea(凍結 r3-snapshot.patch,排除卷證與兩本帳的追加列,sha256 897b48851b3690bc73a56191cef9facd808cf30c2e2c8c72c5a14632466b85fa,1013 行)。修補鏡頭:r3-repair-review.patch(85 行,只有三篇筆記)、來源 r3-repair-binding.json(ancestry rc1)。r2 折入全是筆記(spec),不寫修正紀錄、修正關卡未執行。tier standard:正確性-sonnet(載體)+ 架構對齊-sonnet,兩席全新、未讀 r1/r2 卷證。外家席未派,結論為單家族視角。本輪是上限第 3 輪。

收貨檢查:兩份報告由逐字稿原樣存;report-normalize 都已正規化;quote-check 兩席全數錨定。席位未動 repo:git reflog -2 只有編排者自己的 amend。

## 重現表

| id | 席 | 原報 | 重現 | 處置 |
|---|---|---|---|---|
| 正1 | 正確性-sonnet | major(F1) | HIT:把 scripts/lumos 六處 root = Path(_git_line(r.stdout)) 全改成 strip,守衛點到 4 處、76304 與 76334 沒點到(綁定右邊是條件運算式)(r3-repro.txt) | 折入(待人裁:已到上限) |
| 正2 | 正確性-sonnet | minor(F2) | HIT:讀 scenario_probe.py 那一步:strip 只吃最後的換行,目錄名以換行結尾的來源照常往下跑;筆記寫「只會讓它拒絕執行」理由錯 | 折入(筆記) |
| 正3 | 正確性-sonnet | minor(F3) | HIT:scripts/hooks/post-commit 取根兩行與 pre-commit 同寫法,新議題沒列 | 折入(筆記) |
| 架1 | 架構對齊-sonnet | minor(A1) | HIT:同正3,另有 scripts/fetch-notesmd.sh、scripts/graph-rename.sh 同用命令替換取根(後兩支退回 pwd) | 折入(筆記) |
| 架2 | 架構對齊-sonnet | minor(A2,⚠) | HIT:五處各手寫 removesuffix 屬實(同 r1 架1 那條,r1 辯方已拿反證) | 放行 |

重現不到(refuted):無。

## 先查世界

- 組 G5(正1:結構守衛的來源判定太窄):PRIOR-ART:查 Semgrep taint mode。業界做法是語法樹上的資料流追蹤:來源(source)經指派與函式呼叫傳播(propagator)到匯點(sink),子運算式命中來源就算受污染(https://semgrep.dev/docs/writing-rules/data-flow/taint-mode ,https://docs.semgrep.dev/writing-rules/data-flow/taint-mode/overview )。本守衛的來源判定只認「指派右邊整個就是帶旗標的呼叫」或 x or y 的 x,條件運算式這類子運算式沒算進來。
  方向:對 — 語法樹加資料流是業界正規做法(上兩個來源);本輪缺的是來源判定沒有涵蓋「右邊任一子運算式是帶旗標的呼叫」,修法建議改成走訪右邊整棵子樹(與 Semgrep 子運算式命中來源即污染同語意),並補條件運算式的點到案例;不用回到逐行正則。Semgrep 文件也寫明資料流分析在部分語法上會漏報與誤報,天花板照實寫進議題。
- 組 G6(正2、正3、架1:筆記列舉不全或理由錯):純文件更正,照程式實況改寫;無外部做法。

## 出處清單(待修,本輪未動手)

- G5:scripts/test_lumos.py 的 _gp_assign_binds(綁定來源判定)、_gp_peel(直接接在呼叫後的鏈;條件運算式直接接 strip 也要認);守衛紅綠案例補條件運算式綁定、條件運算式直接接。repo 真實點:scripts/lumos cmd_dispatch_lens 一帶兩處(第 76301、76331 行的綁定)。
- G6:Issues/取git路徑去尾寫法剩餘不一致〈進度〉scenario_probe 那句的理由;Issues/shell掛鉤取git根吃掉結尾換行 的 about_code 與症狀補 post-commit、fetch-notesmd.sh、graph-rename.sh;Systems/lumos-cli-lifecycle WHY 行若提到 shell 掛鉤清單一併核對。

## 放行理由(原報 minor,同輪有 major,逐條指回原條)

- 架2:取捨同 r1 架1:_hookshared.py 只是收工兩支的共用模組,其他掛鉤不匯入它,搬過去多一條匯入失敗路徑;removesuffix 是標準庫方法,改完只剩一種寫法(r1-辯方-opus.md 的反證)。

## 歸因

- 正1:有證據的原有漏查(相對 r2 修補):r3 修補只動筆記;漏洞來自本分支把逐行正則守衛換成 ast 版(席位以 2263c81c 舊守衛對同一份改壞檔點到兩處、fcc5be04 新守衛 0 筆),是整份 diff 的退步,不是 r2 修補造成。
- 正2、正3、架1:有證據的修復回歸:都是 r2 筆記修補新寫的句子(scenario_probe 理由、新議題的掛鉤清單)不準或不全。
- regression-set:正2,正3,架1。

## 到頂

第 3 輪有 major(正1),已到上限;依派工指示停下回報人裁,尚未修補、未記 cap-decision。
