severity: minor

**走過的輸入,結果都符合規格**
- 空檔頭、只有 `package`:`paths` 為空,`lower` 為空,回 None。
- `import androidx.compose.runtime.*` 加 `rememberSaveable`:萬用 import 的套件等於 `pkg`,不算 `lower`,回 None。這是對的,因為兄弟寫法已可用。
- 只單獨 import `saveable.rememberSaveable`,或只萬用 `saveable.*`:會補 `import androidx.compose.runtime.remember`。
- 檔頭帶行尾註解、`/* */` 夾在 import 之間:補在最後一行 import 之後,插入點正確。
- 已有兄弟寫法 import:不補,由 `_situation_rule_imports_problem` 判。
- 同一份輸入重跑 `_choice_also`,結果一致,沒有狀態或隨機成分。
- `import java.util.*` 會讓 Flow 列補 import,這是計劃天花板第 6 條已列的取捨,不重報。
- 型錄 71 列用 check.py 的 `choice_tables` 重數無誤,31+6+18+16=71 與〈統計〉括號相符,列號沒有重複。出處欄標「Android 批」的剛好 C-56 到 C-71,所以測試從出處欄讀列號範圍不會讀成空集合而空轉變綠。

**變異測試(複製到臨時 clone 逐一改壞)**
- 拿掉 `p.endswith("."+orig)` 子句:`t_choice_points_batch5_saveable` 紅,抓得到。
- 拿掉 `not pkg.startswith(p[:-1])` 上層套件排除:紅,抓得到。
- 拿掉 `p[:-2] != pkg` 兄弟套件排除:全綠。這條是等價變異,因為落到 `_situation_rule_imports_problem` 後會判「已能用」而不補,測試不必抓。
- 拿掉別名剝除 `re.split(r"\s+as\s+", …)`:全綠,見下面的發現。

**發現 1**

severity: minor
blocking: 否

file: `scripts/lumos:79541`(`_choice_also` 的 `paths`)

失敗場景:別名剝除是新加的,而且改變舊列行為,但沒有任何測試釘它。輸入是檔頭 `import kotlinx.coroutines.flow.filter as flowFilter`,加集合上的 `l.filter { }`,走 Flow 列(`kotlinx.coroutines.flow.onEach`)的 `_choice_also`。
- 舊版 `1e565ed85`:路徑被拼成 `...filterasflowFilter`,對不上,回 None,不補。
- 新版:`paths` 含 `kotlinx.coroutines.flow.filter`,命中後走到 `imports_problem`,補 `import kotlinx.coroutines.flow.onEach`。我兩版都跑過,結果如上。

這個行為差異算合理(檔案確實用 Flow,補的 import 無害)。但 S1「舊列不變」的宣稱不涵蓋它,拿掉這段剝除,測試照綠。

引句:「paths = [re.sub(r"\s+", "", re.split(r"\s+as\s+", st[len("import"):].strip(), maxsplit=1)[0]) for st in heads]」

最嚴重 severity:minor;blocking 共 0 條
