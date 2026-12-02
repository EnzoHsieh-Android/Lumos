severity: minor

## 三問加落點,逐問答

1. **分層與依賴方向:對齊。**
   - 單一判讀抽成 `_tg_fn_findings`,規格閘和推送前比對都呼叫它。
   - 找綁定測試重用 `_platform_name_files`、`_redbase_find_one`、`_redbase_row_reason`。這跟 Systems/test-guard 的 WHY 一致:「_tg_functions、_tg_rb_entry… 也給規格閘寫紅燈版那一端用,不另開一支對外入口」。
   - 不是跨層直呼:規格閘呼叫 test-guard 的函式,方向跟既有的紅燈版那一段相同。
   - 規格閘不讀計劃判換綁、比對工具只吃 git 的分層界線沒有被破壞。
2. **命名與錯誤處理:對齊。**
   - 標籤 `[綁定測試寫法]` 跟既有的 `_SCOPE_PUSH_TAG`、`_CHOICE_PUSH_TAG` 同一套做法。
   - `_push_bad_head` 與 `_push_bad_tail` 補標籤的做法跟範圍覆蓋、選擇點相同。
   - 生效日 `_tq_bound_since()` 加環境變數 `LUMOS_TQ_BOUND_SINCE`,寫法同 `_scope_cover_since`(`scripts/lumos:15341-15368`)。
   - 新舊計劃分流用 `_plan_sources_is_new`,舊計劃印 ⚠ 不擋,跟範圍覆蓋同一個樣子。
   - 放行指紋沿用 `_tg_cand` 加 `lint-waive`,沒有另立一套。
3. **第二種做法:規則放哪裡這個分工對齊,但有下面 A1 到 A3 三處沒說清。**
   - 不開 ast-grep 規則包是對的。`tq/no-assertion` 和 `tq/catch-no-fail` 本來就在 test-guard,而且推送閘已把規則包 samples 排除(`_tg_kind` 回 None)。
   - 規格閘重用 test-guard 判讀,符合 Systems/test-guard 與 Systems/規格閘的既有分工。
4. **落點:合理。**
   - 兩篇都已存在而且有負責範圍,各自補 WHY 就好。
   - 型錄與 `check.py` 在 kotlin-idioms 與 Kotlin 規則包那邊,計劃的 `lands_in` 和 `related` 都沒點名,見 A2。

## A1 型錄 TEST-27 與 `tq/no-assertion` 是兩套判讀,計劃沒交代誰是主
severity: minor
blocking: 否
- **現況:**
  - 型錄 TEST-27(沒有任何斷言)掛的是提示級 ast-grep 規則 `kt-test-no-assertion`(`configs/ast-grep/kotlin-android/rules-hints/testing.yml:68`),通電批次寫「只有提示級規則,預設不接」。
  - 它的斷言詞彙是 `assert\w*|expect\w*|should\w*|awaitItem…` 那一條正規式。
  - 計劃新增的 TEST-39 到 TEST-42 全走 test-guard,同一個「沒斷言」壞味道在型錄裡就有兩套判讀、兩份詞彙。
- **失敗場景:** 日後有人補斷言詞彙(例如 Compose 的 `assertIsDisplayed`),只改 `_tg_has_assertion`,TEST-27 的規則包版本漂移。接手的人看型錄,不知道哪個才是擋推送的那一個。
- **建議改法:** 在計劃〈範圍〉第 1 項加一句,TEST-27 的現成規則欄、接電方式欄改指 test-guard 的 `tq/no-assertion`。同時寫明提示級規則 `kt-test-no-assertion` 是保留還是撤掉。
- 引句:「不另開一套 ast-grep 規則包:test-guard 已有 Kotlin/Java 測試函式切法」

## A2 ⚠ 型錄新四列是第一批「接電對象不是 ast-grep 規則」的列,check.py 怎麼驗沒寫
severity: minor
blocking: 否
- **現況:** 型錄既有列的「現成規則 / 接電方式 / 通電批次 / 實測狀態」都圍著 ast-grep 規則與〈接電證據〉真跑樣本(`configs/ast-grep/kotlin-android/check.py:385-437`)。
- **缺口:** 計劃只寫「接電欄寫 test-guard 與對應 `tq/` 規則 id」,沒說下面三件事:
  - 通電批次與實測狀態欄填什麼。
  - 這四列要不要有〈接電證據〉判定列。
  - `check.py` 要不要新認這種接電寫法。
- **失敗場景:** 照字面實作,`check.py` 的欄位格式檢查可能直接紅,或要順手放寬它。放寬就是在規則包的自我檢查裡開第二種接電寫法,而計劃沒有為此留範圍、測試或落點。
- **建議改法:** 〈範圍〉第 1 項寫明這四列用哪個已有的欄位值表達「由 test-guard 擋」,或明講要擴 `check.py`、補它的測試。同時把 [[Systems/kotlin規則包]] 或型錄的家加進 `lands_in`。
- 判不準:鄰居列沒有同類先例,我標 ⚠ 交編排者,不硬判是不是第二種做法。
- 引句:「型錄〈TEST 測試〉補四列(TEST-39 到 TEST-42,來源欄附〔查證 日期:網址〕),〈統計〉手寫數字同步」

## A3 `test_quality.assert_helpers` 的鍵名與位置:可能跟既有設定混淆,也跟 Python 那一側的做法分家
severity: minor
blocking: 否
- **現況(查證):**
  - `.lumos/config.json` 現有頂層鍵是 `test_profile`、`test`、`ci`、`scope`、`note_lint`、`note_shape`、`bound_tests`、`lint_new` 等。
  - test-guard 的設定本來就收在 `lint_new` 底下(`lint_new.gate`,以及 `lint_new.include_test_paths`,見 Systems/pitfalls-code-loop)。
  - 已有的 `test_quality` 名字是 `scripts/test_quality.py` 模組與 `lumos test-quality` 子命令;`config.json` 目前沒有同名頂層鍵。
  - Python 那一側的同概念做法是 `scripts/test_quality_scan.py:231` 的命令列旗標 `--check-helper`。
- **失敗場景:**
  - 使用者以為 `test_quality.assert_helpers` 是 `lumos test-quality scan` 的設定,實際 scan 不讀它,而計劃〈天花板〉2 又指其他語言用 scan。
  - 同一個「登記斷言輔助函式」概念會有旗標與設定鍵兩種寫法,沒有文字說明為何分開。
  - 頂層新開 `test_quality` 區塊,也跟 test-guard 設定在 `lint_new` 的慣例不同。
- **建議改法:** 二選一。
  - 放進 `lint_new` 底下(例如 `lint_new.assert_helpers`),跟 test-guard 同一處。
  - 或保留 `test_quality`,在 Systems/test-guard 與測試品質標準寫明「只供 test-guard 與規格閘,不供 `lumos test-quality scan`;scan 用 `--check-helper`」。
- 引句:「在 `.lumos/config.json` 的 `test_quality.assert_helpers`(名稱正則字串清單)登記後」

## 對齊但不列為 finding
- 生效日、`_plan_sources_is_new` 判新舊、⚠ 不擋的舊計劃處理、`lint-waive` 與 `_tg_cand` 指紋,都沿用既有範圍覆蓋與 test-guard 的做法。
- 〈依據來源〉表的欄位形狀跟既有計劃一致。
- 規格閘插入點(`_spec_gate_prepare` 之後、`--no-run` 之前)符合規格閘既有「只讀靜態檔」那一類檢查的位置。

不對齊共 3 條,其中 major 0 條

最嚴重 severity:minor;blocking 共 0 條
