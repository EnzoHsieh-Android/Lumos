# 第四輪配對案例(待驗範圍,不是結論)

修前版本:`fd39e07f983942631b26c702291966dc14abefa5`;修後也是這一輪被審的頭:`f6bfb1d7efbe7e248dafc67cb169b9c00990ebbb`(修補做完後壓成一個提交;修前不是它的祖先,兩個都是從基底 `19c545887f0d67e6e793a7fefa785d1c3455d9f1` 長出來的單一提交)。
讀某版的檔一律 `git -C /Users/enzo/harness/lumos-toolchain-srcset show <提交>:<檔>`。

## 組 G1:每支檔有家對「只是以 Test 結尾」的資料夾名要哪一種旁證(scripts/lumos 的 `_nodehome_in_stack_test_dir`、`_nodehome_layout`;`_scan_test_path` 的說明;scripts/test_lumos.py 的 `t_srcset_callers`、`t_android_layout_corpus`)

- repair(待驗行為):
  - `_nodehome_is_test("app/src/abTest/kotlin/a/Pay.kt", 版面=_nodehome_layout([它, "app/src/main/kotlin/a/A.kt"]))` 回假(照舊要家);修前回真。
  - `svc/src/integrationTest/java/a/IT.java` 配 `svc/src/main/java/a/S.java`:回假;修前回真;基底回假。
  - `shared/src/androidUnitTest/kotlin/a/T.kt` 配 `shared/src/commonMain/kotlin/a/C.kt`:回真(修前也是真)。
  - 同一支配 `shared/src/main/kotlin/a/M.kt` 加 `shared/src/commonMain/kotlin/a/C.java`:回假。
  - `_scan_test_path` 的說明不再寫「架構對齊只看檔名」;改寫的理由要跟 `_arch_code_file`、`_arch_alignment_hints` 的實際行為一致。
  - 出處:計劃 `Projects/原始碼集分類統一判測試_計劃` 的〈名字規則〉兩種旁證、〈逐個呼叫點〉`_nodehome_in_stack_test_dir` 那一列、預期值表 S3 每支檔有家各列、〈實務隱患〉第一條。
- preserve(待驗沒被弄壞的):
  - `test`、`androidTest` 開頭的名字(`testDebug`、`androidTestDemo`、`testFixtures`)只要同模組有同副檔名的正式碼(含只有 `src/main`)就照舊算測試。
  - 跨平台模組的 `commonTest` 配 `commonMain` 照舊算測試;同模組沒有同副檔名正式碼的照舊要家。
  - `_nodehome_layout` 前兩格的內容跟修前一樣;只給兩格的版面資訊照樣能用(呼叫端預設值是兩格)。帶版面資訊的其他呼叫端(路由證據、重讀筆記補測試檔、存量漂移的測試語料、選擇點)沒有人自己取格子。
  - 不帶版面資訊問 `_nodehome_is_test` 的答案不變(風險分級判「有沒有程式檔」那條路)。
  - 風險掃描提問類、實機驗收預設排除、選擇點的行為這一輪都沒改。
- 既有測試入口:`t_srcset_callers`、`t_android_layout_corpus`、`t_nodehome_stack_test_dirs_not_required`、`t_srcset_only_widens`、`t_srcset_untouched_same`、`t_srcset_single_source`。

## 組 G2:測試用暫存專案的結果快取(scripts/test_lumos.py 的 `_srcset_scan_results`)

- repair:全部建完才放進快取;建到一半丟例外時快取保持空的。
- preserve:建成功時回傳的內容與鍵跟修前一樣(`t_srcset_callers` 各列照綠)。

## 組 G3:筆記與計劃的說法(文件類)

- repair:`Systems/gradle模組認法`(名字樣式幾條常數各是什麼、`_srcset_sure_test` 的保證只限 Android 模組與三種不涵蓋的情況、兩種旁證的新說法、會認錯的清單);`Systems/每支檔有家` 測試資料夾豁免那一行;`Issues/各棧測試資料夾被當成要家` 兩處註記;計劃的「白話」段、〈範圍〉第 3 與第 5 項、〈名字規則〉兩種旁證、〈逐個呼叫點〉、S3 條款、預期值表新增列與已知答錯清單數字、〈依據來源〉三列網址、〈實務隱患〉、〈實作紀錄〉「代碼審第三輪之後改的」——都要跟這一版程式一致。
- preserve:沒被改到的相鄰句子沒有因此對不上。

## 未覆蓋範圍

- 編排者在修後版本跑過的:上面 repair 四條(經 `t_srcset_callers` 的斷言)、六種改壞法各翻紅、十一組相關測試子集全綠。修前版本的結果來自上一輪審查席的三版實跑表與編排者當時的重現,這一輪沒有重跑修前版本。
- 同一個跨平台模組又有 `abTest` 這種產品風味時,照舊會被認成測試——這是寫在計劃〈實務隱患〉的已知限制,不是待驗行為。
