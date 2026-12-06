# code-手跑分級跟推送閘一致 r2 收貨紀錄

- 範圍:2263c81cf3dd06ac7193bdebff9a31fd11610c0a..5b762056638a17d68b79c70a6f620c0ef101509c(凍結材料 r2-snapshot.patch,403 行,不含卷證目錄;sha256 a7903679d0f99526bb13b3b322dadaca695933488aecc30ce9bbd06e77cddff5)
- 修補鏡頭:r2-repair.patch(2140b547 → 5b762056)、r2-repair-binding.json;r1 fix-check 通過(r1-fix-check.txt)
- 席位:全新的正確性-sonnet(帶角色卡)、架構對齊-sonnet;外家照預設不派——結論是「單家族視角下」
- 收貨核對:兩份報告 quote-check 全錨定;refcheck 正確性席 1 處 missing 是它臨時 repo 裡的路徑(governance/review-reports/x/a.py,實驗描述不是 repo 主張);架構對齊席總結句原含條件式「若升級則 major」被正規化擋,退回該席只改總結句;兩席回報只在臨時目錄動 git,工作樹 reflog 收貨時仍停在 5b762056

## 發現與處置

| id | 席 | 原報 | 處置 | 一句 |
|---|---|---|---|---|
| C1 | 正確性-sonnet | major | 折入 | 推送閘不掃的檔(測試檔、簿記目錄、文件檔)提示仍說「由新增告警閘另外判」,測試 ② 還把這句釘成斷言 |
| C2 | 正確性-sonnet | minor | 折入 | 提示讀閘模式漏了「這次推送放寬前的值」,放寬那次會說反話 |
| C3 | 正確性-sonnet | minor | 折入 | 提示裡的 lumos lint-new 指令沒有測試守 |
| C4 | 正確性-sonnet | minor | 折入 | 測試時間從 38 秒漲到 83 秒,餘裕剩 2 倍 |
| B1 | 架構對齊-sonnet | minor | 折入 | 新輔助函式回傳 str/None,鄰居 _pitfall_tier_review_lines 回傳 list |
| B2 | 架構對齊-sonnet | minor | 放行 | 測試自造臨時 repo 與假工具,沒用 _lng_* 輔助(席位自標 ⚠) |

## 編排者重現表

| id | 結果 | 怎麼重現 |
|---|---|---|
| C1 | HIT | 臨時 repo 只改 tests/test_a.py,修前提示印「另外判」,lint-new 回 no-files(r2-repro.txt〈F1 重現〉);讀測試 ② 的斷言含 `"另外判" in out` |
| C2 | HIT | 讀碼:_lint_new_verdict 先呼叫 _lint_new_relax 用起點版設定,提示只讀工作目錄的 .lumos/config.json;席位的實跑輸出與讀碼一致(這次修補把讀模式整段拿掉,不再另外實跑) |
| C3 | HIT | 改壞拿掉提示裡的指令,修前版測試照綠(席位實測);補斷言後同一改壞紅(r2-repro.txt m2) |
| C4 | HIT | 單跑修前修後各一次:修後 r1 版約 83 秒;本輪修後 58–59 秒、餘裕 3 倍(r2-repro.txt〈修後〉) |
| B1 | HIT | 對照 scripts/lumos 的 _pitfall_tier_review_lines 回傳 list、呼叫端逐行印 |
| B2 | HIT | _lng_repo/_lng_fake_linter/_lng_declare 存在於 scripts/test_lumos.py 後段,只造 {LINT_FILES} 宣告、假工具報固定行 |

## 判讀(觀察與判準分開驗)

- **C1 + C2(同一組根因,第二輪)**:r1 的 F1 與這輪 C1、C2 都是「人讀提示替新增告警閘講它判不判,講錯」;r1 折法是照閘的模式講,這輪又從掃描範圍(C1)與放寬前的值(C2)打穿。照 skill〈守衛面的字面判斷,同類第二次被打穿就換形狀〉與〈修前先查世界〉的方向檢查,這輪整類拿掉:提示不再講閘判不判,只講「檢查工具報的 N 條不算進分級」並指向 `lumos lint-new --diff <範圍>` 由閘自己講;讀模式與環境變數的程式整段刪掉。席位對 C1 的觀察(提示說有人判、實際沒人判)成立;分級本身三條路一致,不動。
- **C2 歸因**:有證據的修復回歸(r1 修補新增讀模式才出現);這輪隨整類拿掉一併消失。
- **C3**:測試對 ①②③ 都斷言提示含完整指令 `lumos lint-new --diff HEAD~1..HEAD`,且不含「另外判」「只提醒」「沒有人判」這類替閘下的判斷。
- **C4 歸因**:有證據的修復回歸(r1 補案例多開子程序)。折法:拿掉 warn/off/環境變數三段(提示不再分模式);--no-lint 只在 ① 驗一次;③ 跟 ① 是同一段改動、check 帶 --no-lint 看不到宣告形狀,直接拿 ① 的 check 分級比,不再開 check;對不齊段只跑人讀輸出。單跑 58–59 秒、餘裕 3 倍(修前原版 38 秒是兩種形狀;現在三種形狀加對不齊與 ④)。
- **B1**:改名 `_pitfall_lint_not_in_tier_lines`、回傳 list,呼叫端照鄰居逐行印。
- **B2 放行理由**:_lng_* 只造空白佔位 {LINT_FILES} 的宣告、假工具固定報一種行號,這支測試要驗逗號佔位與「原有行+新增行」兩種命中,套不上;最近的同區鄰居 t_pitfalls_lint_gets_the_changed_files 也在函式內自造。不修。

## 先查世界

- PRIOR-ART:C1/C2 提示不替閘講判不判——DRY 原意是「每一份知識在系統裡只有一個權威表示」,講的是知識不是文字;閘擋不擋的知識在新增告警閘(模式、放寬、掃描範圍),提示重講一份就是第二份表示,r1、r2 各漂一次正是後果。採用:提示只指向權威指令。git status 式的 CLI 提示也是「講現況、指下一步指令」,不替別的指令下結論。來源 https://realpython.com/ref/software-engineering-glossary/don-t-repeat-yourself-dry/ 、https://thoughtbot.com/ruby-science/dry.html 、https://clig.dev/
- 方向:要換 — 同一組根因(提示替閘下判斷)連兩輪有 major,補條件(r1 補模式)每輪被新條件打穿;改成不重講、指向唯一權威來源(DRY 的知識單一表示;CLI 提示指向下一步指令),來源 https://realpython.com/ref/software-engineering-glossary/don-t-repeat-yourself-dry/ 、https://clig.dev/ 。這是拿掉一段提示文字的範圍內換形狀,不動分級算法與任何閘,不需攤人裁。
- PRIOR-ART:C3/C4 測試——沿用 r1 引的變異做法(Stryker 條件與邏輯運算子變異,每個分支各有一個只靠它成立的案例);子程序數量縮減沿用本 repo 測試器「餘裕不足 3 倍」的門檻。來源 https://stryker-mutator.io/docs/mutation-testing-elements/supported-mutators/
- B1、B2:同檔鄰居對照,沒有外部做法可借。

## 出處清單(同族一次掃完)

- 提示替閘下判斷的說法:scripts/lumos `_pitfall_lint_not_in_tier_lines`(整類拿掉)、測試 docstring 與斷言(改成斷言「不替閘講」)、Systems/pitfalls-code-loop 新 WHY 正文(改成只指向 lint-new)、議題〈進度〉(改)、議題〈代價〉補上簿記目錄與文件檔、新增〈提示為什麼不講閘判不判〉一條。`_pitfall_diff_collect` 那段註解講的是 d7 分工(新告警由新增告警閘另外判),不是提示,維持。
- 讀閘模式的寫法:這次刪掉後,lumos 裡只剩 `_lint_new_verdict`、`_lint_new_wt_verdict` 兩處(都是閘本身)。

## 修後驗證(r2-repro.txt)

- `-k t_tier_lint_only_matches_codeloop_check`:17 passed,單跑 58–59 秒、餘裕 3 倍。
- 修前版本(5b762056)跑新測試:3 條紅(①②③ 提示斷言)。
- 改壞逐條各紅:拿掉提示裡的指令(3 紅)、只認 {LINT_FILES}(③ 3 紅)、拿掉對不齊那句(1 紅)、分級改回連接得住的命中也算(4 紅)、拿掉「沒命中不印」(④ 1 紅)。前四個改壞跑在補 ④ 人讀斷言之前的測試版本上,第五個跑在最終版本上;最終版本產品碼與前四個改壞時相同。
- `-k pitfalls_lint` 27 passed、`-k pitfalls_tier` 24 passed;ruff 對新函式沒有告警。
- 保留行為:④ 沒帶佔位的宣告對齊時照舊 high(修前修後都綠);block 時提示照舊指向 lint-new(C3 斷言守住)。
