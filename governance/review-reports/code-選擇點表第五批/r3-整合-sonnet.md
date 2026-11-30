severity: minor

固定席逐條判完,未發現 blocker 或 major。三個要求的已驗主張在後面,另有 2 條 minor。

## 發現

1. 預期值表 S5 沒有收 r2 修補新增的近似名稱列
severity: minor
blocking: 否
- 位置:`docs/lumos-toolchain-knowledge/Projects/選擇點表Android業務寫法_計劃.md` 的〈驗收條款〉S5 與〈預期值表〉S5 各列;測試端是 `scripts/test_lumos.py` 的 `_CB5_S5_MARKS`。
- 場景:S5 條款寫「命中與不命中的清單照〈預期值表〉S5 各列」,測試 docstring 也寫「判準來源:計劃 S5 條款與預期值表 S5 各列」。但 `_CB5_S5_MARKS` 與 `choice-batch5.kt` 這輪多了 10 條,預期值表一條都沒有。
  - 9 條 MISS:`doWorkHelper`、`MyResult.retry()` 與 `MyResult.failure()`、`MyOnConflictStrategy`、`MyExistingWorkPolicy`、`MyExistingPeriodicWorkPolicy`、`launchSingleTopX`、`inclusiveX`、`rememberSaveableX`。
  - 1 條 HIT:`rememberSaveable(k1 == 0)`。
  - 這些列只有測試與樣本有,規格沒有,下一個人改規則時查不到它們的出處。
- 影響:實質行為沒錯。我把 C-56 與 C-57 規則的名稱錨定 `^…$` 改鬆再掃真樣本,`MyOnConflictStrategy.REPLACE` 與 `rememberSaveableX` 兩條 MISS 都會被命中,所以這些樣本確實有抓錯能力。
- 引句:「("MISS", "C-70", "fun doWorkHelper(): Result = Result.retry()")」
- 歸因:有證據的修復回歸(輕微文件漂移)。兩版查證:`git show 4b45f2d9c:scripts/test_lumos.py` 的 `_CB5_S5_MARKS` 沒有這些列,`c50f0f1f9` 才加;預期值表兩版都沒有。

2. 計劃範圍 5 要求的 Verification 還沒建
severity: minor
blocking: 否
- 場景:範圍 5 寫「新開一篇 Verification(上線前實測與上線日),掛進 Systems/kotlin規則包 的 `verified_by`」,S8 與 S11 的 `[manual:]` 也都指向它。
  - `Verification/` 底下沒有第五批的檔,`Systems/kotlin規則包.md` 的 `verified_by` 也沒有新連結。
  - 計劃 `status: doing`,REVISIT 寫「上線日在合併時補進 Verification」,看來是刻意留到合併。
- 影響:上線前要補。未補就上線,S8 與 S11 這兩條 manual 條款沒有證據落點。
- 引句:「新開一篇 Verification(上線前實測與上線日),掛進 Systems/kotlin規則包 的 `verified_by`」
- 歸因:未判定。這是原有缺口,不是修補造成的,兩版都沒有這篇。

## 修補驗收三問

**一、原問題的修復效果有何行為證據**
- r2 e1 是樣本缺近似名稱的 MISS。把 C-56、C-57 規則的名稱錨定改鬆後,用 `ast-grep scan` 掃真樣本,`MyOnConflictStrategy.REPLACE`(第 42 行)與 `rememberSaveableX`(第 22 行)這兩條 MISS 被命中。所以現在的樣本抓得到錨定被改鬆。
- 天花板第 2 條的漏判清單,我用真規則逐項實跑:
  - 確實漏判:`androidx.compose.runtime.saveable.rememberSaveable { }`、`this.rememberSaveable { }`、`launchSingleTop = (true)`、`builder.launchSingleTop = true`、`this.launchSingleTop = true`、`this.inclusive = true`、`inclusive = (true)`、`popBackStack<Login>(true)`、`androidx.room.OnConflictStrategy.REPLACE`、`OnConflictStrategy./* c */REPLACE`。
  - 確實命中:`OnConflictStrategy /* c */ .REPLACE`,與清單寫的「型別名與 `.` 之間夾註解照樣命中」一致。
- 天花板第 6 條與 Systems/規格閘的 WHY 對照 `_choice_also` 實跑,結果與兩處文字一致:

| 檔頭 import | 是否補 `remember` |
|---|---|
| 無 | 不補 |
| `androidx.compose.*` | 不補 |
| `androidx.*` | 不補 |
| `androidx.compose.runtime.*` | 不補 |
| `androidx.compose.runtime.saveable.*` | 補 |
| `java.util.*` | 補 |
| `saveable.rememberSaveable as rs` | 補 |

- 一個小觀察:WHY 寫「兄弟寫法套件本身的萬用 import 算進來、但下一步判兄弟寫法已可用、不補」,這句描述的分支沒有可觀察差異。有沒有算進來,結果都是不補,所以沒有任何測試能單獨釘住它。內容正確,只是它說的那一步沒有行為差別。

**二、修補處的正常、錯誤與相鄰呼叫路徑是否仍成立**
- 這輪修補只動了樣本、一個測試常數(讀列號改成固定的 `_CB5_IDS`)、兩個測試 docstring 與文件稱呼。我沒找到它碰到 `scripts/lumos` 的證據。
- `scripts/lumos` 在整個範圍內只動了三處:新增 `_situation_rule_import_path`、`_situation_rule_has_import` 改用它、`_choice_also` 的不同套件分支。
  - `_situation_rule_has_import` 的改寫與原式逐項等價,條件式 `(alias or got.rsplit…)` 與原寫法相同。
  - `_choice_also` 唯一的行為變動是檔頭用別名 import 原寫法時現在會補,規格閘 WHY 與天花板都有寫、`t_choice_points_batch5_also_edges` 有釘。
- 實跑結果:`-k batch5` 120 過 0 敗,`-k batch3` 114 過 0 敗,`-k batch2` 68 過 0 敗。
- 計劃、測試、`api.yml`、`choice-batch5.kt`、`checks-catalog.md`、`README.md`、Systems/kotlin規則包、Systems/規格閘這些檔,`Android 批` / `Android批` 的舊稱呼已經沒有殘留;第五批的列數 71 = 55 + 16,各處一致。

**三、新發現的同一案例在修前、修後各是什麼結果**
- 上面兩條 finding 都是文件側的漂移,不是行為案例。
- 修前 `4b45f2d9c` 的樣本沒有近似名稱列,名稱錨定被改鬆時測試不紅;修後 `c50f0f1f9` 會紅。這是我已實測的對比。

## 固定席逐條判
- Systems/kotlin規則包:不影響。`about_code` 已含 `choice-batch5.kt`,雙重否定的同族清單也補了第五批列。r2 的樣本、測試改動沒有改變它宣稱的行為。
- Systems/規格閘(`scripts/lumos` 的家):不影響。新增的 WHY 與 `_choice_also` 實測相符;WHY 約定的是第二個來源不另立。
- Projects/選擇點表第三批業務情境寫法_計劃、第二批、第四批:不影響。`t_choice_samples_batch3` 改用 `_cb3_s5_filter`,S12 的假資料驗證過篩法;第四批的「從 C-56 起」已改成「接在已上線列號之後」。
- 帶 ★INVARIANT★ 或 ★RISK★ 的節點:不影響。
  - 涵蓋 guard-kill、bound-tests-gate、lumos-cli-lifecycle、測試假綠形態、lumos-cli-read、design-loop、授權與歸屬、節點範圍與索引守衛、canary-audit、slim-*、pitfalls-code-loop、loop-convergence-recording、reversibility-governance-ledger,以及上面列的 Projects/*_計劃(規格閘不把不做節的詞算進風險、前端知識與風險詞等)。
  - 這些節點的合約行談的是 kill 的 rc 優先序、驗測試是否真的跑過、授權檔不被刪、`--json` 輸出純淨這類事,和選擇點補 import 沒有交集。
  - 這輪對 `scripts/lumos` 的唯一影響是 `_choice_also` 與一個等價改寫的 helper,沒有動它們談的函式。
  - 我只讀了這些節點的合約行與 `grep` 摘要,沒有逐篇全文核對,這部分只能說沒找到衝突。
- Systems/測試假綠形態 的 ★INVARIANT★「還原翻紅釘必須配前置斷言證明現場成立」:新測試符合。`t_choice_points_batch5_saveable` 的各 import 情境每條都先斷言 `got[0]` 的 old 與 new 內容,不只看有沒有補。
- 其餘 Systems 節點:`arch-alignment-lens`、`test-quality-handbook`、`測試執行器`、`存量漂移守衛`、`check-*`、`doctor-irreversible-hint` 等,只因 `scripts/lumos` 或 `test_lumos.py` 同檔被列,與這個範圍沒有實質關聯。

## 未驗範圍
- 沒有實測 S9 的輸出大小數字(Systems/kotlin規則包 WHY 寫 66MB、192450 位元組、23MB、284476 位元組);只看到 `t_choice_batch5_rule_output` 通過。
- 沒有驗 S8 與 S11 兩條 manual 條款。
- 沒有逐篇核對固定席全部 38 個節點的全文。

最嚴重 severity:minor;blocking 共 0 條
