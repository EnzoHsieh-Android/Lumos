severity: major

## B1 major 被審分支改自己的設定那一關沒有驗收條款,首推時計劃字面又自相矛盾
severity: major
blocking: 是(測試守不住計劃宣稱守的信賴規則,首推時字面做法讓閘被自己的設定關掉)
引句:「讀範圍起點那一版的設定(照 `_trusted_decl_ref` 的做法,被審分支不能改自己的設定來排除自己的選擇點;沒有起點時讀工作目錄)」

1. 我在複本實際呼叫了 `_trusted_decl_ref`。起點是空樹時(新分支首推),它回 `(None, None)`,也就是「不讀、當沒宣告」。本機沒有主線時,它回起點本身。計劃寫的「沒有起點時讀工作目錄」和這兩種結果都對不上。`scripts/lumos:66209`
2. 照計劃字面做:新分支首推時,起點是空樹,整個 repo 的行都算改到。這時讀工作目錄的設定,分支自己加一筆 `{"dir":"app/src/main","why":"…十個字以上…"}`,所有選擇點就被濾掉,推送閘照過。這正是計劃要防的事,而且只在最大的那一次掃描(整個 repo)開著。
3. 驗收條款 S1 只有「路徑與壞設定」案例。沒有任何一條驗「設定只存在於工作目錄或 HEAD、起點那一版沒有時,不生效」。`t_choice_points_skip_dirs` 照 S1 寫就守不住這條信賴規則。
4. 還有一個相關的使用順序問題,計劃沒寫:設定只認主線與起點的分叉點那一版(`scripts/lumos:66186`)。同一條分支才加的 `choice.skip_dirs` 在這條分支上永遠不生效,要先落進主線。S6 寫「設 `choice.skip_dirs` 後重跑批 4b」,照字面做會看到略過 0 行。
5. `_trusted_decl_ref` 還有 `(None, 說明)` 這種回法,例如 no-common-ancestor 與 git-failed。計劃沒說這時 `skip_dirs` 怎麼辦,也沒說說明印不印、印到哪一路。建議明寫:一律當沒設,說明走 stderr。

建議:
- 把「首推與沒有可信版本時一律當沒設」寫進〈做法〉1。
- 加一條 S1 反例:設定只在 HEAD 或工作目錄時,不略過。
- S6 補上「設定要先在主線」。

## B2 major 「只改測試」只看程式副檔名清單,別種副檔名的非測試風險檔會被漏掉
severity: major
blocking: 是(該判 high 的會判成 standard,少審)
引句:「這次範圍扣掉簿記檔之後,`_nodehome_code_kind` 認得是程式的檔非空、而且每一支都是測試檔(分級用)。」

1. `_NODEHOME_CODE_EXTS` 只有 .cs/.vue/.js/.ts/.php/.sql/.py/.kt/.kts/.java/.swift/.go/.rs/.c/.cpp/.sh/.ps1 等。`scripts/lumos:50090`
2. 產生 claims 的檔案篩選 `_stack_changed_ok` 是副檔名黑名單(只排 .md/.json/.svg 等)。`.dart`、`.rb`、`.gradle`、`.groovy`、`.yml`、`.xml`、`.tf`、`.scala` 的增行都會被風險型樣掃到。`scripts/lumos:66978`
3. 輸入:範圍內有 `lib/repo.dart`(增行含 `rawQuery("SELECT * FROM t")`,命中風險型樣),另有 `scripts/test_x.py` 或 `app/src/test/ATest.kt`。
   - 預期:high。
   - 照計劃:`.dart` 不算程式檔,所以程式檔 = {測試檔},全是測試,於是 standard。
4. 計劃只擋了「完全沒有程式檔」(照舊 high)。「有測試程式檔,加上有 claims 的非程式副檔名檔」這個混合沒被擋。
5. 建議改成:每一筆 claim 的檔案都要是測試檔,而且範圍內扣掉簿記檔與文件之後沒有任何非測試檔。不要靠「程式副檔名清單」反推。
6. 補一條 S4 案例:`lib/a.dart` 命中,加 `ATest.kt`,預期 high。

## B3 major 測試判法只排除 `src/main`,其他正式 source set 底下叫 test 的資料夾仍被當測試
severity: major
blocking: 是(正式程式被誤判成測試,少審)
引句:「排除 `src/main` 是因為 `_nodehome_is_test` 會把 `src/main/.../test/Foo.kt`(正式程式裡叫 test 的套件)與頂層 `test/src/main/` 模組也判成測試。」

1. 實測 `_choice_is_test(f, ({}, {}))`,下面這幾種都回 True,也就是都會被當測試:
   - `app/src/main/java/x/test/Foo.kt`(計劃已涵蓋)。
   - `test/src/main/A.kt`(計劃已涵蓋)。
   - `pkg/testing/util.go`。
   - `app/src/mainTest/A.kt`。
2. 同一套規則也會把 `src/commonMain/kotlin/x/test/Foo.kt`、`src/androidMain/…/testing/…`、`src/release/…/test/…`、`src/<flavor>/…/tests/…` 判成測試。這些都是正式碼,只是不在 `src/main` 底下。KMP 與 flavor 專案常見。
3. 輸入:只改 `app/src/commonMain/kotlin/x/test/Pay.kt`,新增告警命中。
   - 預期:high。
   - 照計劃:standard。
4. 計劃〈實務隱患〉說剩下的誤判只有「放在測試資料夾卻被正式模組引用」。這句不完整,漏了上面這一類。
5. 建議改成白名單式:只有路徑含 `src/<測試 source set>/` 或檔名樣式(`*Test.kt`、`test_*.py` 等),才算測試。或者擴大排除,凡是 `src/<非測試 source set>/` 底下的一律不算測試。
6. 另有一個細節:「`src/main` 這兩段相連」在字串子串與路徑段落兩種做法下結果不同。例如 `src/main.rs`、`src/main_test.go` 在子串版本會判高,在段落版本不會。請寫成逐段比對。

## B4 minor 多行 `--only` 遇到預設上限會被靜默截斷,而且整批的前置失敗規則沒寫
severity: minor
blocking: 否(多印提示即可,不會判錯)
引句:「`--max-mutants`、`--max-seconds` 照現在對 `--only` 的處理。」

1. 現在是 `todo[:max_mutants]`,預設 30 個壞法,總時限 1800 秒。`scripts/lumos:79711`、`scripts/lumos:82056`
   - 單行時這個上限無感。
   - 〈白話〉的主要用法是補完一批(66 筆)就一次驗。照字面,超過 30 個壞法的批次只跑前 30 個,其餘只在報告裡算「沒跑」。
   - 實測 460 個壞法要 5 小時 50 分,約 46 秒一個,所以 30 分鐘大約跑 39 個。
   - 手冊要寫明大批要帶 `--max-mutants`、`--max-seconds`,S3 也要有「超過上限」的案例。
2. 現行 `_choice_kill_scan` 在指定的行不是選擇點時整個 rc 2。`scripts/lumos:80125` 多行時,一行打錯(或該行剛被 `skip_dirs` 略過)就整批 rc 2,而且沒說要不要列出全部壞行。建議明寫:先全驗,一次列出所有壞行,再 rc 2。
3. 相同行重複給、`./a.kt` 與 `a.kt` 這類路徑別名沒有規則。`_choice_loc_parse` 只做 NFC。`scripts/lumos:79727` 至少要去重。

## B5 minor `skip_dirs` 的路徑形狀與計數方式沒定義
severity: minor
blocking: 否(走到的都是少略過、多挑,方向安全)
引句:「設定壞了(不是清單、少 why、why 不到 10 個實字、dir 是絕對路徑或含 `..`)→ 整個鍵當沒設、印一行原因」

1. 驗證清單沒列這些形狀:空字串、`.`、`./app/src/debug`、結尾斜線 `app/src/debug/`、反斜線、`//`、大小寫不同、非字串的 dir、條目是純字串而非物件。
   - 依「以 `/` 為界」的自然寫法,結尾斜線與空字串會靜默不吃(挑得更多,安全)。
   - 但專案以為已排除,只能從統計行「略過 0 行」發現。
   - 請明寫正規化(去結尾斜線、拒絕空字串與 `.`)。
2. 沒有範圍過大的防呆。`{"dir":"app","why":"…十個字以上…"}` 或 `app/src` 合法,會吃掉所有正式碼。
   - 計劃只在 RETIRE-IF 裡事後處理。
   - 至少在統計行或推送輸出列出「被略過的檔數與前幾支檔」,方便人一眼看出錯。
3. 〈做法〉說 `_choice_changed` 要多回傳「略過的行數」。行數得先讀檔、算出命中行才有。
   - 現在 `_choice_is_test` 是在讀檔前就濾掉整支檔。`scripts/lumos:78860`
   - 要數行,被略過的檔還是得讀。
   - 那支被略過的除錯檔若超過讀檔上限或讀不到,會變成 `_KtSitUnverifiable` 或「超過上限沒掃」,讓使用者已經宣告略過的檔仍然擋人。
   - 要不就改回報略過的檔數,要不就寫明略過的檔不讀、不報算不出來。
4. 整個鍵當沒設時,那一行原因印到哪一路沒寫。choice-kill 的標準輸出有 JSON 純度要求,建議明寫 stderr。

## B6 minor 「只改測試」的判定把無副檔名的非程式檔也算成非測試程式
severity: minor
blocking: 否(方向是多審,不是少審)
引句:「不用 `_is_code_file`:它一開頭就把測試檔排除,測試檔永遠進不了它。」

1. 實測 `_nodehome_code_kind("Makefile")` 與 `("LICENSE")` 都回 `shebang?`,不是 None。`.gitignore`、`CODEOWNERS`、`gradlew` 也一樣。
   - `_is_code_file` 會再看首行是不是 `#!`,排除清單 `_NODEHOME_EXCLUDE_GLOBS` 與設定的 ignore 也會過濾。
   - 計劃自己另寫一條判定,這些過濾就都沒了。
   - 結果:測試加 `.gitignore`、`docs/tools/x.py` 或 `app/build/…` 的改動仍是 high,拿不到 standard 的好處。
   - 建議把「非測試程式」改成呼叫 `_is_code_file` 的內部判斷,或自己補上首行與排除層。
2. 純改名與只改權限位元的檔案不在傳給 `_pitfall_tier` 的清單裡。清單來源是 `list(added) + list(changed_lines)`,只含有增減行的檔。`scripts/lumos:67749`
   - 我實測純改名只出現在 `--stat`,不在清單。
   - 目前這不會造成誤判,因為純改名沒有行為差異。
   - 但〈用詞〉寫的「範圍扣掉簿記檔之後的檔」不是整個範圍,實作者可能誤以為清單完整。建議註明這點。

## 已讀,無 finding
- 〈做法〉2 的互斥規則。現行程式只有 `--reach-only` 與其他旗標互斥,計劃對 `--no-merge`、`--no-cov`、`--max-mutants` 的描述與程式現況一致。`scripts/lumos:82100`
- 計劃所說的「已放行的行印一行、另一行照跑」。現行 `_choice_kill_precheck` 已是逐行判斷,改成集合比對即可。`scripts/lumos:82129`
- 另一個觀察,我沒列成 finding:S4 的整合路徑裡,測試檔本身預設不產生風險型樣 claims(`_stack_changed_ok` 排除測試檔,除非設了 `lint_new.include_test_paths`)。所以「命中且全是測試檔」的真實觸發來源只有新增告警與該設定。S4 的 `_pitfall_tier` 單元輸入可以直接給 claims,但最好補一條走完 `_pitfall_diff_collect` 的端到端案例。

最嚴重:major
blocking 條數:3
