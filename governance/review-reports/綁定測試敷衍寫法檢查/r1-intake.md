# 綁定測試敷衍寫法檢查 r1 收貨紀錄

preflight-4: ran

## 前掃(2026-12-02,全新 sonnet 代理,四項清單)

改計劃之前先發現:test-guard 已擋 `tq/no-assertion`、`tq/catch-no-fail`;原稿另開 ast-grep 規則包是第二套判讀,已改寫成補在 test-guard 上、規格閘重用同一支判讀。

前掃語意類命中、已直接修真檔(修改前 → 修改後):

| # | 位置 | 修改前 | 修改後 |
|---|---|---|---|
| F1 | 範圍 1 型錄四列沒有條款釘 | 無條款 | 新增 S16(型錄四列與 check.py 全過)與預期值表一列 |
| F2 | 預期值表 S1、S2 來源 | 〈用詞〉規則對照表、〈白話〉需求例子寫法(不存在) | 〈驗收條款〉S1 好例、S2 好例 |
| F3 | 〈用詞〉綁定測試 | 測試索引找得到的測試函式 | 用 `_platform_name_files`(經 `_redbase_find_one`)找檔、`_redbase_row_reason` 判平台、`_tg_functions` 切函式 |
| F7 | 範圍 4 指紋 | 規則加函式鍵 | 照 `_tg_cand`:函式級用函式鍵、跳過標記用函式名加跳過、同函式多筆以敘述區分 |
| F8 | 範圍 2 位置 | 條款綁定那一道之後 | `_spec_gate_prepare` 之後、`--no-run` 提早收之前,`--no-run` 也跑,不分風險高低 |
| F9/R7 | 範圍 3 推送前訊息 | 沒提 | `_spec_gate_push_bad_head`/`_tail` 補標籤分支 |
| F12 | 範圍 1 `tq/not-run` | 沒說判法 | 看宣告行原文與 `sig`(`annot` 已剝修飾詞) |
| F13 | 〈天花板〉 | 4 條 | 補 5 既有測試只加 private 不重判、6 Mockito 不抓、7 `TODO()` 骨架 |
| F14、F15 | 範圍 1 | 沒提 | `_TG_LIMITS` 與標準文件同步、型錄〈統計〉同步 |
| F16 | 〈用詞〉停用 | `@Ignore`、`@Disabled` | test-guard 跳過標記認得的全部寫法,含類別層級與 `assume*()` |
| F17 | 〈白話〉推送前擋 | 一起擋 | `lint_new.gate` 是 block 時擋、warn 時只報 |

動到核心裁定、升成正式發現交席位審(不由前掃改):

| id | 發現 | 前掃建議等級 |
|---|---|---|
| P1 | 範圍 5 找不到綁定測試函式時硬擋,Kotest、JUnit 3、Spek、一行寫完的類別沒有出口 | major |
| P2 | 抽出 `_tg_fn_findings` 後 `_tg_rb_chain` 會把四條新規則轉成 `tq/redbase-weakened`(錯語意、重複列) | major |
| P3 | 範圍 3「改到的測試檔 → 綁它的進行中新計劃」是新機制,選法與效能沒論證 | major |
| P4 | `assert_helpers` 設定讀哪個版本(工作目錄 vs 終點提交)、壞值與正則安全 | major |
| P5 | `tq/dangling-assert` 對 assertk trailing lambda、Strikt `expectThat`、中綴寫法誤報;`tq/self-compare` 含呼叫時的邊界 | major |

## r1 席報告收貨(六席同輪收齊才落地,從逐字稿存;引句全錨)

| 席 | 檔級 | 條數 |
|---|---|---|
| 正確性-sonnet | major | 9(C1–C9) |
| 邊界-sonnet | major | 5(E1–E5) |
| 相容-sonnet | major | 5(I1–I5) |
| 資源-sonnet | major | 3(R1–R3) |
| 通才-sonnet | major | 5(G1–G5) |
| 架構對齊-sonnet | minor | 3(A1–A3) |

## 根因分群與處置(全折)

| 群 | 發現 | 統一處置 |
|---|---|---|
| 判法太寬會誤報 | C1、C2、C3、C4、C6、E2、E3、P5 | 〈用詞〉規則表逐條寫死判法:開頭沒接判斷限 1 引數與後接字元;比自己限不含呼叫、不重用實際值是常值、同函式有 fail 不算;沒被跑只對 Test 類註記、private 只看函式名之前、回傳型別只抓有 AssertJ 證據的;停用只認綁定函式與所在類別的無條件註記、剝字串後找 |
| 出口與繞過 | G1、G4、E1、E4、E5、C5、P1、P4、I2、A3、R3 | 斷言輔助函式要驗定義本體有斷言、呼叫名 fullmatch、拒收過寬、長度上限、設定移到 lint_new;判不了分擋得了與看不到兩級,同名每一支都判;規格閘放行身分 `bound` 前綴與 test-guard 分開 |
| 接到既有機制的副作用 | I1、P2、I3、I5、C9、P3、R2 | `_TG_SINGLE_VERSION_RULES` 常數讓紅燈版鏈跳過;推送前另開一圈在 scan 之外、先交集再解析、共用索引;插在雙向門之前、`--no-run` 也跑;bad_head/tail 補分支 |
| 效能 | R1 | mock 回聲配括號取 stub、建表查表、筆數上限,S7 壓力條款 |
| 量不到 | G3 | 範圍 6 `tq-bound` 記帳,RETIRE-IF 改成本 repo 帳上的分子分母 |
| 弱斷言整類沒擋 | G2 | 規格閘只對綁定測試加 `tq/weak-only` 提醒 |
| 型錄兩套 | A1、A2 | TEST-27 改指 `tq/no-assertion`、撤 `kt-test-no-assertion`;新四列接電值與 check.py 測試寫進範圍 1 |
| 過渡與文件 | I4、G5、C7、C8 | test-guard 新規則不設生效日寫進〈不做〉(實測 0 命中);預期值表補邊界與反例、S9 反例改成帶 @Test |

## 先查世界

- PRIOR-ART:自訂斷言函式登記——SonarJava S2699 `customAssertionMethods` 只比「類別#方法」名稱、可萬用字元,不驗本體;社群有「偵測被呼叫函式裡的斷言」需求未做。採用登記清單形式,但多驗定義本體有斷言、拒收過寬正則,堵空殼函式繞法。來源 https://community.sonarsource.com/t/extenability-of-s2699-tests-should-include-assertions/581 、 https://community.sonarsource.com/t/assertions-in-called-method-detection-s2699/6859
- PRIOR-ART:測試沒被跑——JUnit 測試方法不能有回傳值、不能 private;detekt-junit-rules TestFunctionsShouldReturnUnit 用型別資訊判;本 repo 沒型別資訊,只抓 private 與有 AssertJ 證據的回傳型別(C1、E3 實證 `assertEquals` 回 Unit)。來源 https://github.com/BraisGabin/detekt-junit-rules
- PRIOR-ART:斷言比自己——Error Prone SelfAssertion 只比兩引數相同;不採「實際值是常值」(C3 實跑會把寫反的正常斷言列進來)。來源 https://errorprone.info/bugpattern/SelfAssertion
