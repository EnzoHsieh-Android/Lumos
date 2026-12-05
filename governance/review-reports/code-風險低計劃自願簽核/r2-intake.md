# code-風險低計劃自願簽核 r2 收貨

- 範圍:67cf80d52b2152ac6685ac8f7c2ad029666bca52..9bc83d60ccab277c32b6b3308eebb96a1c4ea6f2(凍結 r2-snapshot.patch,1124 行,已剔除卷證與三本帳檔;sha256 b19fe47d4713c5474ce03dd7d7dc3e91febe4d394b90ec68b62255153c433053)
- 修補鏡頭:修前 81c83abc → 修後 9bc83d60(amend,非祖先),r2-repair-review.patch 421 行,binding 見 r2-repair-binding.json;配對案例 r2-behavior-cases.md。
- 編制:high,同門 sonnet 7 席;外家未派,結論只代表單家族視角。
- 收貨:七席全部交回後才一次存檔(逐字稿最後一則回答,未改字);`git reflog -3` 只有編排者的三次 amend,席位沒動 git;席位工作目錄已刪。正確性、整合、邊界席說圖譜鏡頭這輪沒附上固定席(鏡頭計算逾時),各席自行對照了 Systems/規格閘、reversibility-governance-ledger 與高風險測試證據加嚴_計劃。
- quote-check:整合席第 3 條的引句是它自己的註記、錨不到;編排者跑 `lumos spec-trace Projects/規格閘四個卡點修補_計劃` 機械重現 S5–S8 懸空 4 條(HIT),撈回採信。

## 重現表

| id | 席(報告#序) | 原報 | 重現 | 去向 |
|---|---|---|---|---|
| x1 | 正確性#1、邊界#1、資源#1、通才#1、架構對齊#1 | major | HIT:r2-repro.txt 的 X1——附註改回接在 note,新補斷言 ⑧ 紅,印出 note 是一般簽核提示;五席各自用兩版探針看到修前為使用者原文、修後必簽空字串、自願簽提示句 | 折入 |
| e1 | 整合#1 | major | HIT:r1 已重現(r1-repro.txt c1);本輪 r2-repro.txt 的 c1 讓新斷言 ⑧ 紅 | 折入 |
| n1 | 邊界#2、整合#2 | minor | HIT:r2-repro.txt 的 n1、n2 各拿掉一處 nfc,新斷言 ⑨ 紅 | 折入 |
| g1 | 邊界#3 | minor | HIT:r1 修補 b3 沒補測試;r2-repro.txt 的 g2 讓新斷言 ③b 紅 | 折入 |
| p1 | 邊界#4 | minor | HIT:計劃範圍 3 第 108 行還寫舊成功訊息 | 折入 |
| a4 | 架構對齊#4 | minor | HIT:`_expected_requirement` 說明寫「不為它們讀帳」,規格閘那一行卻對門判低的計劃讀帳 | 折入 |
| a2 | 架構對齊#2 | minor | HIT:預篩與 `_expected_sign_hits` 都比計劃 | 放行 |
| a3 | 架構對齊#3 | minor | HIT:`_expected_voluntary_table` 先自己查「## 預期值表」一節 | 放行 |
| t1 | 整合#3 | minor | HIT:spec-trace 印 S5–S8 懸空(寫錯)4 條 | 放行 |

## 放行理由(本輪有 major,逐條指回原報 minor)

- a2:預篩答「這份計劃有沒有任何簽」(沒簽不印),`_expected_sign_hits` 答「哪一筆跟現在的表相符」,兩者問的事不同;這一輪 e1 已補測試把預篩釘住(拿掉計劃比對就紅),之後改其中一處會被測試抓到。
- a3:刻意分開:自願簽缺表時要教一般簽核(必簽缺表照 `_expected_table` 的問題清單擋);判斷本身沿用同一個 `_EXPECTED_H2_RE`,沒有第二種判法。
- t1:範圍 2(規則密集)使用者 2026-12-05 已裁定不做,S5–S8 是範圍 2 的條款;條款去留屬範圍 2 的處置,不在這次指定的審查範圍(範圍 3);spec-trace 與規格閘只提醒、不擋。交給使用者決定要不要另外收掉這四條。

## 修補因果

- x1:有證據的修復回歸——r1 修 b3 時把附註接在同名變數 `note`,蓋掉使用者的 `--note`;81c83abc 寫入的是使用者原文,9bc83d60 寫成空字串或提示句(五席兩版探針一致)。列 regression_set。
- p1:修復造成的文字漂移——r1 改了成功訊息,計劃第 108 行沒跟著改。列 regression_set。
- e1、n1:原有漏查(功能本身的測試缺口,r1 已見、當時放行),修補沒碰這兩處判法。
- g1:r1 修補 b3 沒補回歸測試(修補本身有效,修前 2 處、修後 1 處),不是行為回歸。
- a4:功能新增時說明就跟行為不符,不是 r1 修補造成。

## 先查世界

- PRIOR-ART:(x1 參數被同名區域變數蓋掉)Ruff PLR1704 redefined-argument-from-local 與 Pylint R1704 只查 for、with、except 這幾種綁定,不查一般指派與拆包,所以這次的寫法現成 linter 抓不到;採用:附註改名 `hint`、呼叫點加註「不准接在 note」,再補一條斷言事件 note 等於傳入的 --note(把附註接回 note 就紅)。排除:開 PLR1704(涵蓋不到這種寫法)。來源:https://docs.astral.sh/ruff/rules/redefined-argument-from-local 、https://pylint.readthedocs.io/en/v2.14.5/user_guide/messages/refactor/redefined-argument-from-local.html
- PRIOR-ART:(e1、n1、g1 改壞測試照綠)差異式變異測試:只對這次改到的行逐行改壞,看測試會不會紅,存活的補案例。採用:這輪補的四條斷言各自用改壞驗過(r2-repro.txt 五處全紅)。來源:https://arxiv.org/pdf/2102.11378 、https://mutants.rs/in-diff.html
  方向:對 — 「預篩拿掉計劃比對照綠」這組 r1(c1,minor 放行)與 r2(e1,major)連兩輪出現;世界上同類問題的解法就是差異式變異加補案例(Google 的變異測試論文、cargo-mutants 的 --in-diff 都只對改到的行改壞),r1 時不補是因為測試檔要使用者簽,不是方向錯;這輪補上並逐處改壞驗過。來源同上兩個網址。

## 出處清單(修前先列)

- note 被蓋(x1):全 diff 新寫的函式裡,拆包或指派的目標跟參數同名的只有 `_cmd_signoff_expected` 這一處(參數 env、rel、note;`_spec_gate_voluntary_sign_line`、`_expected_voluntary_table`、`_expected_sign_table`、`_expected_print_probs`、`_expected_sign_hits` 都沒有改寫自己的參數)。`_expected_print_probs` 的參數一併改名 hint,免得同一個字兩種意思。
- 預篩與 NFC(e1、n1):`_spec_gate_voluntary_sign_line` 的 `mine`、`_expected_sign_hits` 兩處;同一條斷言 ⑨ 兩處都守(各拿掉一處 nfc 都紅)。
- 問題數(g1):只有 `_cmd_signoff_expected` 印「N 處」;補在 `t_sgfix_signoff_expected_low_no_table` ③b。
- 成功訊息說法(p1):計劃範圍 3 第 108 行;其他出處 r1 已改(兩份指令參考、兩份手冊、help、指令描述),再 `git grep` 舊句「之後改表看得出簽的是哪一版」只剩卷證。
- 讀帳說法(a4):`_expected_requirement` 的說明;Systems/規格閘 寫的是規格閘那一行會讀 signoff 事件,本來就對。
- 議題:Issues/自願簽比對缺兩個測試案例 的修好條件已達成(兩個案例都補了),status 改 resolved。

## 配對案例結果

| 組 | 角色 | 結果 |
|---|---|---|
| x1 | repair | 自願簽兩筆與必簽一筆事件 note 都等於 --note(⑧ 綠;改回去紅) |
| x1 | preserve | 自願簽 rc、voluntary、table_sha、origin、訊息照舊(①–⑦ 綠) |
| e1/n1 | repair | 別份計劃有簽時不印(⑧);帳上 NFD、檔名 NFC 照印對得上(⑨) |
| e1/n1 | preserve | S13 ①–⑦ 照綠 |
| g1 | repair | 只缺 S3 → 「(1 處)」、提示不是條列項(③b) |
| g1 | preserve | S12 ①–④ 照綠;必簽路徑沒有提示行(t_signoff_expected_refuse 綠) |

## 改到測試檔

這輪補的四條斷言改到 `scripts/test_lumos.py`(t_sgfix_signoff_expected_voluntary_low ⑧、t_sgfix_signoff_expected_low_no_table ③b、t_sgfix_spec_gate_voluntary_sign_line ⑧ 與 ⑨)。依指示不代簽 anchor approve,交使用者簽。
