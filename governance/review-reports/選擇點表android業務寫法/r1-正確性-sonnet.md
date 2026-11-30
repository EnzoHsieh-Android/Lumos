severity: major

我把設計稿從頭到尾逐節讀完,16 列的規則形狀用 ast-grep 0.51.2 在暫存目錄實跑過一遍。`rememberSaveable`、`inclusive`、`launchSingleTop`、`doWork` 裡的 `Result` 這幾組,命中與不命中都符合預期值表。找到 1 條 major 和 6 條 minor,都不影響規則本身的命中,出問題的是測試條款、回退路徑和文字。

**1.** 〈驗收條款〉S6 與〈回退〉第 1 項
severity: major
blocking: 是(一條合法的回退操作會讓 S6 轉紅,卡住推送閘,回退路徑照字面走不通)
引句:「當型錄加入 Android 批列,check.py 應 認得」
引句:「翻案那一行改成撤回的理由與日期」
- 問題:S6 無條件要求第二批「不收:」清單不列 `remember`↔`rememberSaveable`,而且必須有一行以「Android 批翻案:」開頭。〈回退〉第 1 項撤掉 `rememberSaveable` 那列時,卻要求把它加回「不收:」清單,翻案那行也改成撤回理由。兩邊互相矛盾:撤列之後 S6 會轉紅。
- 失敗輸入:撤掉 `rememberSaveable` 那列後,真型錄的「不收:」清單又有該項。
- 佐證:S5 自己寫了「撤列不會讓它紅」,第三批 S6 也有「表裡沒有作用域列時這一項跳過」。這份漏抄了那個條件。
- 佐證:`file: scripts/test_lumos.py:149357` 的 `t_choice_table_batch3` 先判斷表裡有沒有那一列再核對「不收」行,Android 批沒照做。
- 解法:S6 的清單與翻案檢查加上「表裡有 `rememberSaveable` 那列時」的前提。

**2.** S1 預期值表「檔頭有 `import androidx.compose.runtime.*` → 不補」那列
severity: minor
blocking: 否(測試照寫會綠,但守不住「已有就不補」)
引句:「檔頭有 `import androidx.compose.runtime.*`」
- 問題:預期值表沒要求同一支檔也 import 了 `rememberSaveable` 或 `saveable.*`。
- 佐證:`file: scripts/lumos:79524`〈`_choice_also`〉在檔頭沒有原寫法 import 時,第一道閘就回 None。
- 失敗情境:只放 `runtime.*` 的測試檔不論後面的「已有 import 不補」判斷有沒有寫對都會綠。
- 解法:這列要寫成「同時有 `saveable.rememberSaveable` 與 `runtime.*`」。

**3.** 〈為什麼〉PRIOR-ART 段落
severity: minor
blocking: 否(殘留的舊數字,不影響實作)
引句:「17 列各自的官方出處見〈依據來源〉」
- 問題:全文其他地方都是 16 列,收貨紀錄也說列數 17 改 16,這一處漏改。

**4.** 前置欄位 `lands_in`
severity: minor
blocking: 否(文件落點不完整)
引句:「- Systems/規格閘」
- 問題:全文沒有任何一節寫到要改 Systems/規格閘。〈範圍〉5 的文件落點只有 Systems/kotlin規則包、型錄和第四批計劃。
- 解法:補上要寫進規格閘的內容,或從 `lands_in` 拿掉。

**5.** 〈範圍〉1 週期工作兩列、〈實務隱患〉「編不過」
severity: minor
blocking: 否(只會落成「跑不出結果」,RETIRE-IF 吃得下,但設計稿沒講)
引句:「`ExistingPeriodicWorkPolicy.KEEP` → `UPDATE`」
- 問題:`ExistingPeriodicWorkPolicy.UPDATE` 要 work-runtime 2.8 以上(⚠ 版本號是我憑記憶,沒上網查)。
- 失敗輸入:專案停在 2.7.x,有 `ExistingPeriodicWorkPolicy.KEEP`,壞法換成 `UPDATE` 就編不過。
- 缺口:S11 的實編只在調研用的最新版專案上跑,量不到這種情況;〈實務隱患〉也沒提版本相依。

**6.** 〈舊否決比對〉
severity: minor
blocking: 否(漏列靜態規則,但不改變規則形狀)
引句:「永遠只有一邊對,歸靜態告警(型錄 STATE-5、UI-4),不收」
- 問題:這份用「永遠只有一邊對就歸靜態告警」排除 `collectAsState`,卻沒比對型錄裡同類的靜態列。
- 佐證:`file: skills/kotlin-idioms/checks-catalog.md:275` 的 STATE-27「文字輸入用 remember 不用 rememberSaveable」,和 `file: skills/kotlin-idioms/checks-catalog.md:579` 的 DATA-36「Worker 遇到永久錯誤也回 retry」,是靜態告警裡寫了單一方向的壞法。
- 失敗情境:輸入框的 `var text by rememberSaveable { mutableStateOf("") }` 換成 `remember`,依 STATE-27 本來就是已知錯誤。這會讓存活壞法被放行成「不是需求」,抬高 RETIRE-IF 的比例。
- 解法:補上這兩筆的比對,說明為什麼選擇點仍要收。

**7.** 〈範圍〉1 Room 三列
severity: minor
blocking: 否(漏判,〈天花板〉沒記)
引句:「`OnConflictStrategy.REPLACE`、`IGNORE`、`ABORT` 互換(3 列)」
- 問題:規則只認「`OnConflictStrategy.` 接常數」這種寫法。
- 佐證:`file: skills/kotlin-idioms/checks-catalog.md:565` 的 DATA-22 範例就寫 `@Insert(onConflict = REPLACE)`,用 `import androidx.room.OnConflictStrategy.REPLACE` 靜態引入的裸寫法不命中。
- 缺口:〈天花板〉只寫了「同名自訂函式、位置引數」,沒記這個漏判。

**各節結論**
- 白話、舊否決比對其餘項、用詞:除上述各條外已讀,無 finding。第二批「不收」清單含 `remember`↔`rememberSaveable` 和 C-54 排除 `Result` 接收者,都核對屬實。
- 範圍 1:列數 16 屬實,逐列加總一致。
- 範圍 2:`rememberSaveable` 的具名引數排除實跑成立(`saver=`、`stateSaver=` 被排掉,巢狀 `Foo(x = 1)` 不誤排)。`doWork` 往上找實跑成立,區域函式 `helper` 與帶引數的 `Result.failure(data)` 都不命中。
- 範圍 3:現有 `_choice_also` 確實會對 `rememberSaveable` 回 None,設計稿的判斷正確。
- 範圍 4:C-56 起的編號歸屬、既有 `_CB3_IDS` 範圍(C-38 到 C-55)與計劃宣稱一致。
- 範圍 5:改動清單與型錄現況一致。
- 範圍 6、不做、天花板、依據來源:已讀,無 finding。
- 預期值表:未命中那幾列都實跑符合。
- 回退:除第 1 條外已讀,無 finding。

**固定席判斷(對「kotlin規則包」節點宣稱的行為或合約)**
- 不影響。新增列都走既有類別 API 和既有錨點,`CHOICE_TIERS` 不動。
- 規則一律外包 `not: {not: …}`:我用 300 層巢狀 `rememberSaveable { }` 實測,輸出約 145KB;沒包的版本約 9.8MB。對應節點記載的巢狀輸出平方成長那條 PITFALL,這份設計防住了。
- S7 釘住第一版六支樣本檔,既有行為不會被動到。
- 新列改的是推送前選擇點那一道挑出的壞法,設計稿已把守衛面標為不排除,走設計審是對的。

**實務隱患鏡頭**
- 編不過:見第 5 條(WorkManager 版本)。`rememberSaveable` 補 import、帶引數的 `Result.failure` 都已處理。
- 等價存活:設計稿已列出,並由放行理由與 RETIRE-IF 承接。
- 測試成本:設計稿已寫明。
- 輸出量:`has` 和往上找都外包,已驗。S9 沒測巢狀 `rememberSaveable`,但規則已外包,實測沒問題。
- 併發、金流、對外送出、不可逆:無,設計稿已排除並附理由,範圍內只改型錄、規則、樣本,我查證相符。
- 資安:無,不碰登入、權限、付款、個資、上傳、對外呼叫。

最嚴重 severity:major;blocking 共 1 條。
