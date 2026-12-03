severity: minor

審查範圍:`r1-pack-code.patch` 讀完,`r1-pitfalls.txt` 逐條判完。實驗都用 importlib 載入 `scripts/lumos` 實跑,臨時目錄已用派工詞那一行刪掉。鎖檔 `…c79222604ba5…json.warming` 不存在,沒有鎖要處理。

## B1 CRLF 檔的觀測項全部被記成「跟其他觀測重疊」,會灌高「套不上」
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_KillCompileCore.apply_compile` 讀檔與 `_InfectPrep._apply`。

失敗場景:
- 追蹤進 git 的 Kotlin 檔是 CRLF,`_choice_identity` 算出的 `old` 帶行尾 `\r`。實測 `'    return x > 100\r'`。
- `apply_compile` 用 `open(t, encoding="utf-8")` 讀樹上的檔,預設換行轉換把 `\r` 吃掉。
- 於是 `_choice_compile_apply` 在 `orig[t]` 裡找不到 `old`,整批進 `later`。
- `_apply` 把它們記成 `"跟其他觀測重疊"`。這個原因屬「套不上」,會算進 RETIRE-IF 的分母,而且標籤是錯的。
- 搬進共用核心之前,`_KillCompile` 就有同樣的讀法,所以壞法端的行為沒變。新增的是觀測端會把它記成假的「套不上」。

重現(未改 repo):
- 用 `_choice_file_points` 對 CRLF 文字取壞法,得到 `old` 以 `\r` 結尾。
- 寫成 CRLF 檔,用 `open(p, encoding="utf-8").read()` 讀回,`"\r" in src` 是 False。
- 呼叫 `_choice_compile_apply(src, [("g", old, new_old)])` 得到 `ranges {}`、`later ['g']`。

建議改法:`apply_compile` 讀寫用 `newline=""` 保留原換行,或這裡偵測到 CRLF 時記獨立原因(例如「換行格式不支援」),歸「資格」。

引句:「fail(later, "跟其他觀測重疊")」

## B2 運算子與運算元不同行時,節點算成負位移,誤標「節點不是運算式」
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_choice_node_info` 與 `_choice_infect_elig`。

失敗場景:
- 運算子放在行尾的多行運算式(Kotlin 常見寫法)會被擋在觀測之外。例如 `return a &&\n        b`。
- `old` 只含運算子那一行,節點跨到下一行,`ne > len(old)`;運算子在下一行時 `ns` 會是負數(實測 `node_s=-2`)。
- 實測 LCR 例子:`node_old='a &&\n        b'`、`old='    return a &&'`,`_choice_infect_elig` 回「節點不是運算式」。ROR 例子 `a\n        > 5` 也一樣。
- 節點本身是合法運算式,標籤不實。這個原因歸「資格」,不進 RETIRE-IF 分母,所以「多行運算式整類觀測不到」不會被任何計數看見。

重現:`_choice_file_points` 對 `fun f(a: Boolean, b: Boolean): Boolean {\n    return a &&\n        b\n}` 的第 3 行取壞法。

建議改法:`old` 的行窗口要涵蓋節點整段(把 `l1..l2` 擴到節點起訖行),或在 `_choice_infect_elig` 記獨立原因「節點跨行」。

引句:「ns = len(b[ob:s].decode("utf-8")) if s >= ob else -len(b[s:ob].decode("utf-8"))」

## B3 嫌疑超過 8 個就整個平台組放棄觀測
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_InfectPrep._solo`。我沒有實跑,依程式推論。

失敗場景:
- 同一支檔有 9 個以上可觀測存活,其中一個只因智慧轉型或型別編不過。
- `comp.suspects(..., cap=None)` 回該檔全部 9 個,`len(sus) > _CHOICE_COMPILE_SOLO_MAX` 成立。
- 整個平台組(含別支檔)都記「觀測式編不過」,屬「套不上」。
- 一個壞觀測式就拖垮其他 8 個本來編得過的,還計進 RETIRE-IF 的失敗率。

建議改法:先單獨確認距離最近的前 8 個,其餘併入重編,不要整組放棄;或改記獨立原因(例如「嫌疑太多」)歸「時間與環境」。

引句:「if not sus or len(sus) > _CHOICE_COMPILE_SOLO_MAX:」

## B4 `_kotlin_str_lit` 會產出 Kotlin 不認得的 `\f`
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_kotlin_str_lit`。

失敗場景:
- 輸入含換頁字元(`a\fb`)時輸出 `"a\fb"`。Kotlin 只認 `\t \b \n \r \' \" \\ \$` 與 `\uXXXX`,所以編不過。
- 實際路徑不太會有換頁字元;失敗時會被記成「觀測式編不過」,是失效開放。
- 但 docstring 說「JSON 編碼大致就是 Kotlin 字串字面值」,這個說法不精確。我用 Python 實測 `"a\fb"` 輸出 `"a\fb"`;`kotlinc` 沒裝,Kotlin 端是依語言規格判斷。

建議改法:`.replace("\\f", "\\u000c")`。

引句:「return _j.dumps(str(text), ensure_ascii=False).replace("$", "\\$")」

## 已查過、沒問題的邊界
- **建議邊界值**:跑了約 30 組輸入。
  - 上下界:`x < 2147483647` 的建議是 `x = 2147483647`;Int 上界與 `9223372036854775807L` 都對。
  - 字面值與型別:字面值在左會正確代入;帶 `L`、帶底線(`1_000`)都轉得對;`2147483648` 不帶 L 正確當 Long。
  - 回空字串的情況:全形數字、`0x10`、`1_`、兩邊都是字面值、負號運算元、`$B >= $A` 這類樣板,都回空字串,不亂建議。
  - 另一邊是呼叫或屬性時,改印「讓另一邊等於 v」。
- **節點位移**:
  - 中文與 emoji(`"😀"`)多位元組,以及 CRLF 的單行例,`old[ns:ne] == node_old` 皆成立。
  - 上下文沒涵蓋節點的情況見 B2。
- **運算元判法**:呼叫、括號、字串、區間、索引、轉型、反引號都被擋;`x ?: return`、`return@f 5`、`break`、`continue` 被「原版會非局部離開」擋,`returned` 不誤擋。
- **觀測檔**:
  - 空檔、不見、超過上限、亂碼(`errors="replace"` 加兩欄過濾)、半行都對得上。半行最壞是把 `infected` 降成 `same`,不會變成 `unreached`。
  - 編號 `i1` 與 `i10` 靠含引號的比對區分,沒有誤認。
- **時窗與呼叫次數**:
  - 剛好 60 秒用 `<` 判,會開跑。
  - 呼叫次數上限剛好 6、7 的行為與測試一致;重跑那次有另外檢查次數上限。
  - 存活數 0、1、很多都正常。
- **測試名**:撞名、特殊字元、指令過長都走 `_kill_merge_pre`,各自記原因。

## pitfalls manifest
全部判誤報或既有舊帳,沒有新隱患。
- 5 條「檔案 handle」都是誤報。`30121`、`30141`、`30170`、`30652` 是 `with open(...)`;`30639` 的 `open(path,"w").close()` 本意就是截成空檔。
- ruff 命中裡沒有任何一條落在本次新增的函式上。manifest 搜 `infect`、`_kotlin_str_lit`、`_kill_merge_pre`、`_choice_node_info` 等新名字,沒有命中;命中的都是既有函式的複雜度與易混淆字元。
- 「py 效能檢核」是通用清單,不具體。本次新增的 `b.find(old)` 是 O(檔案),但 `_choice_identity` 的 `_count_overlapping` 本來就是 O(檔案),沒有新的漸近問題。

## 圖譜鏡頭
這次沒附固定席節點,也沒有「這次新增的殘留」段。我跑了 `lumos impact --diff`,看了最相關的兩個。
- `Systems/guard-kill`(★INVARIANT★,rc 優先序、`--json` 輸出純度):
  - 觀測用 `cmd_guard_kill(..., prep_only=True)`,標準輸出包在 `redirect_stdout`,rc 不用。
  - 這次 diff 沒有改 `cmd_guard_kill` 本體,所以兩條合約沒被碰到。
- `_kill_merge_pre` 的抽出保留原順序(名稱、讀結果檔的模組、結果資料夾、指令長度,然後才是「合併道不足 2 支」與時限),`_kill_merge_ready` 行為不變。
- B1 與 B2 的觀測端標籤問題,屬 `Projects/選擇點存活分得開的輸入_計劃.md` 的 `_CHOICE_INFECT_WHY` 表。表裡沒有「換行格式」與「節點跨行」兩種原因,修的話兩處要一起改。

最嚴重 severity:minor;blocking 共 0 條
