# 第二輪收貨紀錄(2026-12-17;四席:正確性、邊界、整合、架構對齊)

審的是第一輪之後整份換過形狀的版本(凍結快照 `r2-snapshot.md`)。派工詞只說這是修訂稿,沒有給上一輪的結論。

## 機械收貨

- 四份報告都是正規格式。
- 引句對凍結快照:正確性、邊界、架構對齊三份全部錨得到;**整合席整份沒有照格式寫引句**(抽到 0 句),它的七條改用下面的機械重現決定採不採,報告原樣存檔、沒有改。
- 引用的檔案行號:四份全部對得上(27、9、21、32 處)。
- 席位沒有動到 repo(收貨時 `git status` 只有編排者的檔與工具寫的帳);席位的臨時目錄收貨時已不存在。

## 機械重現

| 編號 | 怎麼重現 | 結果 |
|---|---|---|
| z1 | `grep -n '_arch_target_changed_files(\|_review_role_changed_files(' scripts/lumos`:`_arch_target_changed_files` 的本體就是呼叫 `_review_role_changed_files`,它另有三個呼叫端 | HIT |
| z2、g6、b1 | 讀 `_nodehome_staged_route_tests`:簽名沒有 `cfg`,函式裡自己用 `_nodehome_config` 建新舊兩份 `cfg` 再各叫一次 `_nodehome_route_tests`;另一個呼叫端傳的是只有 `ignore` 一個鍵的字典 | HIT(三席獨立一致) |
| z3、g5、b1、j2 | `grep -n 'def _unseen_prep' scripts/lumos` → `_unseen_prep(rr, rng, deadline, decl)`;`_unseen_files` 有四個呼叫點,含測試防竄改與新增告警閘的沒看提醒 | HIT(四席都提到) |
| g1、z4 | `python3.14 -B` 載入主程式:路徑 `app/src/main/java/com/x/test/Foo.kt` 字面樣式命中、`_scan_test_path` 為真;`_stack_changed_ok` 的條件含字面樣式;`_pitfall_diff_collect` 裡 `for f in added` 那一圈只問 `_scan_test_path`、不經 `_stack_changed_ok` | HIT(兩席獨立一致) |
| g2 | `sed -n 94p docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md`:那一行的代價欄寫「等後一半計劃的專案宣告」 | HIT |
| g3 | `sed -n 63p` gradle模組認法、`sed -n 367p` pitfalls-code-loop、`grep -n 後一半 scripts/lumos`(兩句)、版型語料計劃第 27 行;前一半計劃全文 `grep -c 後一半` 得 19 行 | HIT |
| g4 | `grep -n 'skip_dirs\|arch_targets\|review_roles' docs/指令參考.md docs/command-reference.md` 沒有任何一列;兩份都有「專案開關」表 | HIT |
| g7、b6 後半 | 實測現有程式:`app/tests/a.py`、`app/src/commonTest/kotlin/a/T.kt` 現在都被當測試;照第二輪審的版本把 `app` 宣告成 `main` 兩支都會翻成正式碼 | HIT |
| b2、z5 | 讀 `_lens_trusted_ref`:`merge-base` 回傳碼不是 0 也不是 1 時歸成 git 失敗;`_lumos_config_at_ref` 另有自己的 git 失敗出口,快照沒寫這一格 | HIT |
| b3 | 讀快照預期值表:`kind` 沒有清單、物件、null 的列;`source_sets` 沒有空字串、空物件、false 的列 | HIT |
| b4 | `_config_glob_error("a/b　")`、`("a/b ")` 都回 False(沒擋) | HIT |
| b5 | 採信席位的量測(五百萬字的理由 2.3 秒;三十萬條路徑 × 50 項 8.7 秒);正確性席另量到五萬條約 1.2 秒,量級一致 | 採信 |
| b6 前半 | `_SRCSET_SURE_TEST_NAME_RE.fullmatch` 對 `testing`、`tests`、`androidTests` 為假,對 `test`、`testFixtures`、`androidTestDemo` 為真 | HIT |
| b7 | `_scan_test_path("bench/src/androidTestDemo/res/layout/x.xml")` 為假、`_srcset_sure_test` 為真:照快照「直接回 None」這支檔會被當正式碼 | HIT |
| b8 | 讀 `_lens_trusted_ref` 的說明:起點在主線上就用起點本身;分叉點算不出來回沒有共同祖先 | HIT |
| j1、j5 | 讀 `_nodehome_layout`(只吃路徑清單)、`_nodehome_config` 與 `cmd_home_check` 的說明(設定從被檢查的那個版本讀) | HIT |
| j3 | 讀快照〈依據來源〉那一列引 ESLint「後面的蓋過前面」,那是看順序,不是看具體度 | HIT |
| j4 | 讀 `_module_cmds_warn_once`:標準錯誤被收起來的那一次不記(`_stderr_is_real`),快照沒寫這個條件 | HIT |
| j6 | 讀 `_choice_skip_dir_ok`:沒有頭尾空白的檢查 | HIT |
| j7 | 快照〈同步清單〉沒有實機驗收那一篇;gradle模組認法 的責任範圍寫「只看名字形狀」 | HIT |

沒有重現不到的發現。

## 分組(依根因)

1. **宣告的接線:漏接與溢出**(z1、z2、z3、g5、g6、b1、j1、j2、j5):共用的清單函式被另一道檢查共用、每支檔有家提交前那條路自己重建設定、沒看提醒被三處共用、參數撞名、載體有三種。
2. **`main` 蓋字面樣式做不到**(g1、z4、g7、b6、b7):送檢範圍不讀宣告,蓋字面樣式只會半套生效;`main` 寫太寬會翻掉不該翻的;`main` 遇到有保證的測試名時直接回 None 會丟掉上層的 `test` 宣告。
3. **同步清單漏列**(g2、g3、g4、j7)。
4. **規則精度與缺列**(b2、b3、b4、b5、b8、z5、j3、j4、j6)。

第 1 組跟第一輪第 2 組(宣告漏進不該變的地方)是同一類根因,連續兩輪出現、這一輪有 major,所以下面多查方向。

## 先查世界

PRIOR-ART: 第 1 組——查「替共用函式加行為開關時別的呼叫端跟著變」:Fowler 的 Flag Argument 一文與重構教材都說先列出每個呼叫端、逐個釘住現有行為再改;特徵測試(characterization test)的做法是先把現在的輸出釘下來。採用:共用的清單函式只收參數、不自己讀宣告,由要用的那個呼叫端讀了傳;不該變的呼叫端在預期值表各有一列釘住(目標架構的檔清單、提交前與推送前的路由證據)。https://martinfowler.com/bliki/FlagArgument.html ;https://www.freecodecamp.org/news/characterization-tests-before-refactoring-legacy-code/
方向:對 — 兩輪都是「宣告經共用函式到了沒列到的呼叫端」,不是送法(入口讀、參數傳)本身錯;業界對這類問題的做法就是明寫參數加逐個呼叫端釘住,這一輪照做並把載體從三種收成兩種(明寫參數、版面)。來源同上兩個網址,另見第一輪查的 https://doc.nette.org/en/dependency-injection/global-state 。
PRIOR-ART: 第 2 組——不另查業界:這是本工具兩道判斷(提問類、送檢範圍)之間的內部一致問題。採最小解:把 `main` 的效力縮成只更正原始碼集名字規則,跟送檢範圍不讀宣告的既有決定一致;不改送檢範圍(那會動風險分級)。
PRIOR-ART: 第 4 組(多項命中)——查「最長前綴優先、不看順序」:nginx 的前綴 location 取最長的那一條、跟寫的順序無關。採用當依據,換掉原本引錯的 ESLint。https://trac.nginx.org/nginx/ticket/1649 ;https://docs.nginx.com/nginx-ingress-controller/configuration/path-matching/
PRIOR-ART: 第 4 組(淺層複製)——查「只抓一個提交的檢出算不出分叉點」:靜態分析工具的文件要使用者加深歷史;actions/checkout 的討論同樣建議抓完整歷史。採用:宣告不生效、出警告、說明文件寫明。https://docs.semgrep.dev/kb/semgrep-ci/git-command-errors ;https://redirect.github.com/actions/checkout/discussions/423
PRIOR-ART: 第 3 組——文件同步,不涉及機制,沒有另查。

## 逐條處置

折入(26 條):

- z1:宣告改由角色鏡頭的入口 `_review_roles` 讀,清單函式只收選填參數;目標架構那個呼叫端不傳。預期值表 S5 加一列釘住目標架構的檔清單不變。
- z2、g6:`_nodehome_staged_route_tests` 與每支檔有家整條呼叫鏈加明寫的選填參數,新舊兩側用同一份;S5 加一列比提交前與推送前。
- j5、b1 第三點:不放進 `cfg`,改明寫參數(順帶沒有缺鍵的問題)。
- z3、g5、b1 第一點:`_unseen_prep` 不接宣告,列進不接清單;〈不變的幾處〉與〈不做〉補上。
- j2:參數一律叫 `srcset_decl`。
- g1、z4:`main` 只更正名字規則,不蓋字面樣式、測試地圖;〈宣告怎麼答〉表三列改寫,S3 那一列的預期改成「跟沒宣告相同」。
- g7:實務隱患補「`main` 寫在上層會安靜多擋」;縮小 `main` 的效力後,放在 tests 資料夾的不再被翻。
- b6:名詞改成跟程式一致(比整個名字);S1 補分界列。後半(上層 `main` 翻掉以 Test 結尾的)寫進實務隱患與說明文件。
- b7:`main` 項遇到有保證的測試名時跳過、繼續看下一項;S3 加一列。
- g2:同步清單加實機驗收那一篇的那一行。
- g3:同步清單補 gradle模組認法 第 63 行那句、pitfalls-code-loop 那一句、程式註解兩句、版型語料計劃的撤除條件、前一半計劃全文搜「後一半」逐處改。
- g4:同步清單加英文版指令參考、改成實際位置、寫明跟表頭說法不同。
- j7:實機驗收那一篇因為 g2 有了同步項,留在落點;gradle模組認法 的責任範圍列進同步清單。
- b2、z5:「git 失敗或逾時」寫明含讀設定檔那一步與本機沒有的起點;S2 加一列;「拆不出起點」寫明是起點字串是空的;寫明哪幾個入口有截止時間。UTF-16 的設定檔寫明不另處理(既有各鍵同樣讀不到)。
- b3:`source_sets` 的空值用「是不是 None、是不是清單」判;`kind` 先擋非字串;S1 補列。
- b4:空白的判法寫成 `str.strip()`;S1 補全形空白與不換行空白。
- b5:`why` 加 500 字元上限;〈效能〉改成實測的幾組數字,寫明大型單一儲存庫的代價。
- b8:五問的「時間」改寫;實務隱患補淺層複製。
- j3:依據換成 nginx 的最長前綴;說明文件寫明兩種命中規則並存。
- j4:寫明照 `_module_cmds_warn_once`(標準錯誤被收起來的那一次不記);S2 加一列。
- j6:說明文件寫明兩個鍵的合法範圍不同。

放行(1 條):

- j1(minor,宣告放進版面第四格):照舊。理由:版面是 `_nodehome_is_test` 與 `_choice_is_test` 每個呼叫點都已經在傳的參數,另加明寫參數要改每一個呼叫點、漏一個就安靜失效(這兩輪的 major 正是這一類);席位自己標判不準、交編排者裁。這一輪已把另一種載體(`cfg`)拿掉,剩明寫參數與版面兩種,計劃〈宣告怎麼答〉寫明為什麼。

席位標 ⚠ 不判的兩處(警告管道鄰居不一致、可信版本讀取是第三份相似程式)不算發現,沒有處置。

席位報 27 條:正確性 5、邊界 8、整合 7、架構對齊 7。blocking 4 條(z1、z2、g1、g2),全部折入。refuted 0 條。
