severity: major

## C1 降到 standard 在推送閘上等於不審
severity: major
blocking: 是(照計劃字面實作,「命中風險型樣的只改測試」會變成推送時完全沒有強制審查,卻被計劃描述成「還有一席審查加一席架構對齊」,屬於該審的少審)
引句:「命中風險型樣或新告警原本一律 high;只改測試(加上筆記、計劃、放行紀錄這類非程式檔)而命中的改成 standard(一席審查加一席架構對齊)」

1. 推送閘只在 high 才要審查留痕。`scripts/lumos:83511` 是 `if tier != "high" or mech_only: return _fin({"blocked": False, ... "reason": "tier=standard(非 high)"})`。standard 沒有留痕要求,沒有 `code-loop pass`,也沒有任何擋。
2. 「一席審查加一席架構對齊」只是 `lumos-code-loop/SKILL.md` 第 12 行的慣例。`_TIER_ROSTER[("code","standard")]` 只是 `loop next` 派席時用的名冊,不是閘。閘上的 standard 跟 light 一樣是零強制。
3. 計劃的 WHY 說「不選:降到 light(連一席找問題的都沒有)」。閘上 standard 與 light 的強制程度相同,所以這個否決理由在機械層不成立。「代價:只有一席看」也寫得比實況樂觀,實況是閘不強制任何一席。
4. WHY 的「因」寫「由選擇點變異重跑與代碼審的測試品質席抓」。standard 沒有測試品質席。選擇點變異只管 Kotlin 正式碼的改動行,不管測試檔被改壞。
5. 具體例:分支只改 `app/src/androidTest/x/AuthTest.kt` 與筆記,regex 命中型樣。現況判 high 要過 3 輪多席。改後判 standard,pre-push 的 `_codeloop_guard_verdict` 直接放行,沒人被強制看過。
6. RETIRE-IF 寫「被記到逃逸(loop escape)且歸因是測試寫錯放過」。standard 若沒開迴圈就沒有迴圈帳,逃逸無從記,撤除條件可能永遠不會觸發。
7. 建議:二選一。(a) 計劃明講「這類改動不再有強制審查,等同 light」,並改寫 WHY 與代價。(b) 要保留一席強制審查,就得另設閘上的最低要求,不能只靠分級字樣。

## C2 「只改測試」的判斷範圍跟命中風險型樣的來源檔不同,混合改動會被誤降
severity: major
blocking: 是(該 high 的混合改動會被判 standard)
引句:「這次範圍扣掉簿記檔之後,`_nodehome_code_kind` 認得是程式的檔非空、而且每一支都是測試檔(分級用)。」

1. 計劃只對「`_nodehome_code_kind` 非 None 的檔」判是不是全為測試。命中風險型樣的檔不一定在這個集合裡。`_NODEHOME_CODE_EXTS`(`scripts/lumos:50090`)沒有 `.dart`、`.rb`、`.gradle`、`.xml`、`.yml`、`.scala` 這類副檔名。
2. 風險型樣的掃描範圍是 `_stack_changed_ok`(`scripts/lumos:66965`)。它只排除 `_PITFALL_DIFF_SKIP_EXT`(md、json、html 等)、簿記檔和測試檔,所以 `.dart` 等照樣會產生 claim。
3. 我實測:`_nodehome_code_kind("lib/payment.dart")` 是 None,`build.gradle` 與 `AndroidManifest.xml` 也是 None。
4. 反例:同一範圍改 `lib/payment.dart`(正式碼,命中型樣)與 `app/src/test/x/ATest.kt`。code 集合只剩 ATest.kt,全是測試,判 standard。現況是 high。如果 `.dart` 測試檔也在改,code 集合反而是空的,會落到「沒有程式檔照舊 high」,所以只有混合 Kotlin/Java 測試加其他副檔名的正式碼時才中。仍是機械可造出的少審。
5. 更乾淨的判法:要求「每一筆 claim 的 `file` 欄位都是測試檔」,再加「code 集合全是測試檔」。claim 本身帶 `file`,不用多讀東西。S4 缺一個「claim 來自非程式副檔名檔 + 測試檔」的反例。

## C3 測試判法對 `src/<名字以 test 開頭或以 Test 結尾的資料夾>` 誤判,正式碼被當成測試
severity: major
blocking: 是(照 `_choice_is_test` 實作,真實的正式程式資料夾會讓高風險改動降級)
引句:「排除 `src/main` 是因為 `_nodehome_is_test` 會把 `src/main/.../test/Foo.kt`(正式程式裡叫 test 的套件)與頂層 `test/src/main/` 模組也判成測試。」

1. `_choice_is_test`(`scripts/lumos:78837`)把 `src/<ss>` 的 `ss` 只要以 `test` 開頭或以 `Test` 結尾就當測試。我實測以下都回 True,而且都不含 `src/main`:`app/src/testnet/java/Wallet.kt`、`app/src/testflight/java/A.kt`、`app/src/smokeTest/A.kt`、`app/src/testRelease/AuthKt.kt`。
2. 計劃的〈實務隱患〉只列了 testFixtures 被正式模組引用、`testing` 模組被依賴這兩種,沒提到產品風味(flavor)資料夾以 test 開頭或結尾,例如 `testnet`、`testflight`。
3. `server/testing/Handler.kt` 與 `tools/test-utils/x.py`(路徑段是 testing 或 test-utils)也被判成測試。
4. 反例:只改 `app/src/testnet/java/Wallet.kt`(testnet 風味的正式簽章碼),命中型樣。改後判 standard。
5. 同時 `_PITFALL_DIFF_TEST_PAT` 不會把這類路徑從 claim 掃描排除,所以 claim 會產生,降級規則就會觸發。
6. 建議:分級改用較窄的判法,例如只認 `src/test`、`src/androidTest`、`src/testFixtures` 的精確名字,以及 `testDebug`、`testRelease` 這類「test + build type」的組合,不用前綴比對。S4 要加 `src/testnet`、`src/testflight` 的反例。

## C4 分級的程式檔集合比 `_is_code_file` 寬,會多判 high;計劃的理由有一半不成立
severity: minor
blocking: 否(方向偏安全,只是多審,不致錯)
引句:「不用 `_is_code_file`:它一開頭就把測試檔排除,測試檔永遠進不了它。」

1. `_nodehome_code_kind` 對沒有副檔名的檔回 `shebang?`,實測 `.gitignore`、`Makefile` 都是 `shebang?`,算「程式檔」。所以測試加 `.gitignore` 或 `Makefile` 的改動會被判含非測試程式檔,回 high。
2. `_NODEHOME_EXCLUDE_GLOBS`(`docs/*`、`*/build/*`、`*/bin/*` 等)和專案設定的 ignore 也都不再排除,例如 `docs/x.sh`。
3. 計劃只說不能用 `_is_code_file`,沒有說明為何不是「在 `_is_code_file` 外另加一條測試判斷」。
4. 建議:S4 補「測試 + `.gitignore`」的案例,明寫它判 high 是刻意的還是要排除。

## C5 `--only` 多行:合批、截斷、部分錯誤的語意沒寫
severity: minor
blocking: 否
引句:「`--max-mutants`、`--max-seconds` 照現在對 `--only` 的處理。」

1. 現在 `--only` 只有 1 行,`--max-mutants` 預設 30(`scripts/lumos:79711`)沒有實際作用。改成多行後,「補完一批(實測 66 筆)就驗」的批次會被預設 30 截掉,剩下的記成沒跑、rc 2。「照現在」的行為在多行下語意不同,計劃應明講是否要放寬或印提示。
2. 單行時,合併快篩對 1 個壞法沒作用。多行後預設開合併快篩(`scripts/lumos:80813`,`judged="merged"`),帳上會出現「存活(合併快篩判)」。計劃的 S3 只測 `--no-merge`,沒測預設合併下 `--only` 多行的記帳。
3. 錯誤處理:`_choice_kill_scan`(`scripts/lumos:80123-80126`)現在遇到「那支檔算不出」或「不是有選擇點的行」就整次 rc 2。多行時其中一行無效是整批 rc 2,還是略過那行,計劃沒寫,S3 也沒覆蓋。
4. 另外,`only` 的值要從字串改成集合,`_choice_kill_base`(`scripts/lumos:80090`)的訊息、`_choice_kill_pick` 的 `only is None` 判斷(`scripts/lumos:80067` 起)都會改動。計劃列出的下游沒提 `_choice_kill_base`。
5. 〈用詞〉第 1 點寫「只有 `--reach-only` 跟 `--only` 互斥」。實際上 `--reach-only` 跟 `--no-cov`、`--max-mutants`、`--no-merge` 也互斥(`scripts/lumos:82100`)。這是措辭問題,程式不用改,但計劃敘述不精確。

## C6 `choice.skip_dirs` 讀哪一版設定:三處都過 `_choice_changed`,但讀法有缺口
severity: minor
blocking: 否
引句:「讀範圍起點那一版的設定(照 `_trusted_decl_ref` 的做法,被審分支不能改自己的設定來排除自己的選擇點;沒有起點時讀工作目錄)。」

1. 三處(choice-points、choice-kill、推送前)都經 `_choice_changed_cached`/`_choice_compute`:`scripts/lumos:79521`、`82224`、`82509`。三處都吃得到,我驗過。
2. `_trusted_decl_ref`(`scripts/lumos:66209`)讀的是「起點與主線的分叉點」,不是範圍起點本身。計劃兩句話混用。
3. `_lens_trusted_ref` 在 `no-base`(空樹)時回 `(None, "no-base")`,在 `no-common-ancestor` 與 `git-failed` 時也回 None。計劃的「沒有起點讀工作目錄」若照字面套到這三種,首推新分支就是讓被審分支讀自己的設定,跟前半句的原則矛盾。建議:這三種都當沒設,不讀工作目錄。
4. 新增 `skip_dirs` 的那個提交還沒進主線前不生效。S6 的實驗要先把設定併進主線再跑,否則 choice-points 不會略過任何行。建議 choice-points 在「工作目錄有設、分叉點版沒有」時印一行說明,避免無聲不生效。
5. 驗證只列了 `..`、絕對路徑、why 長度。`dir` 為空字串、`.`、`./app/src/debug`、帶結尾 `/` 的形式沒有規定要怎麼正規化。空字串或 `.` 若被實作成「前綴匹配全部」,整個選擇點閘就關了。S1 要補這幾個壞值。
6. `--only app/src/debug/...` 指到被略過的行時,訊息是「不是有選擇點的改到的行」,看不出是被設定略過。建議補一句。

## C7 「等價先反證」的改判層與判讀驗證不吻合
severity: minor
blocking: 否
引句:「殺掉 → 改判第 3 層、測試照補;殺不掉 → 照等價放行,理由附「反證未果:<試了什麼>」。」

1. `_CHOICE_LAYER_ANSWER`(`scripts/lumos:81521`)規定第 3 層必須有一項 basis 的 where 是「標了有綁測試的條款號」,quote 逐字出自那條條款。
2. 反證代理寫出能殺掉壞法的測試,只證明行為在實作上可觀察地不同,不證明規格有條款排除它。多半該是第 1 層(規格沒寫,要人答)或第 2 層(正文有、條款沒收),而不是第 3 層。
3. 照計劃「殺掉就改判第 3 層」,改判時要填的條款引句往往找不到,`choice-layer` 驗證不過,流程會卡住。
4. 計劃也沒說「改判」要走 `--redo` 還是 `--withdraw` 加重記。建議寫成「殺得掉就不能放行為等價,重走層判讀,依有沒有條款排除它判 1、2 或 3」。

已讀,無 finding:
- 〈做法〉5 手冊一句、`_CHOICE_LAYER_ANSWER` 補一句的資料狀態:只是文字常數,沒有雜湊綁定。
- `choice-points` 統計行多一欄:我只查了程式端輸出,沒有找到程式讀它的地方。
- 殘留索引那一層照舊最先判 high:`scripts/lumos:67058` 起的順序,不受影響。
- 刪整檔的正式碼:`changed_lines` 會收到被刪檔的刪行,會被算成非測試程式檔,保守判 high。
- 純改名、不帶任何增刪行的正式檔不在 `files` 裡,是現況就有的洞,這份計劃沒有加重它。

我沒有建立實驗複本。上面的函式實測只是對現有 `scripts/lumos` 做唯讀載入並呼叫判斷函式,沒有改任何檔,也沒有留下暫存檔要刪。

最嚴重:major
blocking 條數:3
