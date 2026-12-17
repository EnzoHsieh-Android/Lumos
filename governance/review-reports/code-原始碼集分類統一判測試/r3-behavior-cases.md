# 第三輪配對案例(待驗範圍,不是結論)

修前版本:`b970ff0bab0a18ee8205b600cb057e64820cc3c4`;修後:`d65d352c7a6644c6cd7c4e9c665f526c7fc23635`;這一輪被審的頭:`fd39e07f983942631b26c702291966dc14abefa5`(與修後內容相同,只是壓成一個提交)。
讀某版的檔一律 `git -C /Users/enzo/harness/lumos-toolchain-srcset show <提交>:<檔>`。

## 組 G1:選哪一種測試判法的準則(scripts/lumos 的 `_scan_test_path`、`_srcset_sure_test` 說明;scripts/test_lumos.py 的 `t_srcset_callers`)

- repair(待驗行為):程式說明裡寫明三種情況各用哪一種判法(只少提問的、會放掉擋人判定的、會改風險分級的),而且跟實際呼叫點一致;`app/src/abTest/kotlin/` 這種「產品風味的正式碼被名字規則認成測試」的路徑,在六處提問類的行為各有一條斷言釘住(跟 `src/test` 同待遇),把其中任一處改成不認時測試會紅。出處:計劃 `Projects/原始碼集分類統一判測試_計劃` 的〈實務隱患〉第一條與預期值表六件事那一列。
- preserve:這一輪沒改任何判斷的行為——`_scan_test_path`、`_srcset_sure_test`、`_e2e_default_excluded` 對同一輸入的回傳跟修前一樣;`abTest` 的風險型樣與分級照掃(`t_srcset_callers` 前段 S3 abTest 那幾列);對照組 `commonMain` 六件事照舊相反。
- 既有測試入口:`t_srcset_callers`、`t_srcset_single_source`、`t_srcset_only_widens`、`t_srcset_untouched_same`。

## 組 G2:測試輔助的還原寫法(scripts/test_lumos.py 的 `_srcset_pair_results`)

- repair:暫時替協程題加的行數門檻,結束時還原成進來時的樣子(原本沒有這個鍵就拿掉,原本有就放回原值)。
- preserve:`t_stack_min_lines_default_unchanged`(全表只有一題帶行數門檻)在 `t_srcset_callers` 跑過之後照舊成立。

## 組 G3:筆記與計劃的說法(文件類)

- repair:計劃〈範圍〉第 1、4 項、〈名字規則〉末句與表下 testFixtures 那一句、〈同步清單〉第一條、預期值表六件事那一列、〈實作紀錄〉「代碼審第二輪之後改的」;`Systems/gradle模組認法` 的函式清單與用途補上 `_srcset_hit`——都跟這一版程式一致。
- preserve:沒被改到的相鄰句子沒有因此對不上。

## 未覆蓋範圍

- 沒有在修前版本重跑測試;這一輪的程式改動只有說明文字,行為相同是從差異讀出來的。
