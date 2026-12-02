severity: major

整體上設計照既有邊界走,只有一處會逼出第二套做法。
- 對得上的部分:`_tg_fn_cands` 抽 `_tg_fn_findings`、用 `_tg_cand` 產候選、`_TG_WHY` 補說明、`_tg_rb_chain` 的跳過清單改讀常數、候選身分沿用 `tq/expected-changed` 的 nth 做法。
- 對得上的部分(續):`_TG_LIMITS` 與標準文件靠 `t_tq_guard_cli_contract` 同步。`check.py` 用既有 `load_lumos()`,口徑放 `check.py`、測試放 `test_lumos.py`,跟 `t_kt_catalog_batch4_wiring` 一樣。

## A1 self-compare 白名單裡的 `isSameAs`,既有的 `_tg_split_expected` 切不出來
severity: major
blocking: 是

計劃說判法①沿用 `_tg_split_expected` 切預期與實際值,白名單含 `isSameAs`。
- 我用 importlib 載入 `scripts/lumos` 實跑:`_tg_split_expected("assertThat(x).isSameAs(x)")` 回 `None`。
- `_tg_split_chain` 只認 `isEqualTo`、`isSameInstanceAs` 與 `containsExactly…`,見 `scripts/lumos:56210-56216` 一帶(`_tg_split_chain`)。`isSameInstanceAs(x)`、`assertSame(x, x)` 則切得出來。
- 照字面實作,`isSameAs` 這條白名單永遠不會命中,也沒有對應的驗收條款或預期值列,所以測試不會紅,規則只是靜默漏報。
- 要補上只有兩條路,都是專案裡原本沒有的做法:
  - 改 `_tg_split_chain` 加 `isSameAs`。這會同時改變既有 `tq/assert-weakened` 與 `tq/expected-changed` 的判法,抵觸〈不做〉第 4 條「不改既有規則的判法」。
  - 在新規則裡另寫一套切法,就是第二套敘述切法。
- 順帶:`_tg_split_chain` 是在整條鏈裡反向找第一個 `isEqualTo`。`assertThat(x).isEqualTo(x).isNotNull()` 也切得出來,而計劃寫的是「鏈的最後一環」,兩邊口徑不同。
- 建議改法:
  - 白名單改成 `_tg_split_chain` 真正認得的集合,把 `isSameAs` 拿掉,寫進〈天花板〉。
  - 或在計劃明寫「擴充 `_tg_split_chain` 並接受既有兩條規則同步多認 `isSameAs`」,補上既有規則不翻紅的測試。
  - 「最後一環」改成「鏈中的 `isEqualTo` 等」,與既有行為一致。
- file: `scripts/lumos:56228`(`_tg_split_expected`)、`scripts/lumos:56250` 一帶(`_tg_split_chain`)、`scripts/lumos:56169`(`_TG_FIRST_ARG`)。

引句:「或中綴 `shouldBe`,或 `assertThat(…)` 鏈的最後一環是 `isEqualTo`、`isSameAs`、`isSameInstanceAs`;`_tg_split_expected(stmt, kotlin_test=kt)` 切出的預期與唯一一個實際值」

## A2 型錄通電批次新增一種寫法,格式在計劃內兩處不一致,也沒走既有的批四標籤與〈接電證據〉
severity: minor
blocking: 否

- 型錄現有的「推送前接電」標示走批四:`B4_TAG_*` 常數、〈接電證據〉節,以及 `_batch4_have` / `wiring_problems` 的標籤相等檢查。依據是 `configs/ast-grep/kotlin-android/check.py:409` 與 `check.py:464` 一帶。
- 計劃另立一個值「告警帶寫法=推送前 test-guard(`tq/…`)」,只驗規則 id 在 `_TG_WHY`。test-guard 不是現成檢查,不走批四有道理,但這樣型錄就多一個要維護的值。
- 這個值的寫法兩處不同:
  - 範圍 3 寫「推送前 test-guard(`tq/<規則>`)」。
  - 驗收條款 S10 和預期值表寫「test-guard `tq/xxx`」或「test-guard `tq/nope`」。
- `check.py` 的辨識樣式只能照其中一種寫。照範圍 3 實作時,S10 用「test-guard `tq/nope`」的輸入不會被辨識,「該報不存在的規則 id」的測試會失敗。
- 建議改法:全篇統一成一種寫法。〈輸入與口徑〉第 11 行的通電批次值清單同步補上這個值。
- file: `skills/kotlin-idioms/checks-catalog.md:11`(通電批次值清單)、`configs/ast-grep/kotlin-android/check.py:409`(`_batch4_have`)。

引句:「通電批次寫「告警帶寫法=推送前 test-guard(`tq/<規則>`)」」

## A3 與另一份計劃重複認領同一批型錄列和同一次撤規則,函式簽名也不同
severity: minor
blocking: 否

- `Projects/綁定測試敷衍寫法檢查_計劃.md` 的範圍 1 把單一測試判讀寫成 `_tg_fn_findings(f, kt, cfg)`。
- 同一份計劃的 S22 也補 TEST-39 到 TEST-42、改 TEST-27、撤 `kt-test-no-assertion`。
- 本計劃已經認領這些,簽名是 `_tg_fn_findings(path, k, f, kt)`。
- 後半計劃還是 todo,所以不影響本份。後半實作前要先改它的範圍,否則會出現兩個簽名和兩次撤同一條規則。
- 建議改法:在本計劃〈不做〉或後半計劃加一句,說明型錄四列與撤規則歸這份,後半只引用。
- file: `docs/lumos-toolchain-knowledge/Projects/綁定測試敷衍寫法檢查_計劃.md:68`、`docs/lumos-toolchain-knowledge/Projects/綁定測試敷衍寫法檢查_計劃.md:139`。

引句:「後半「規格閘檢查條款綁定的測試」是 [[Projects/綁定測試敷衍寫法檢查_計劃]],排在這份之後。」

臨時目錄已用派工詞指定的那一行刪除。

最嚴重 severity:major;blocking 共 1 條
