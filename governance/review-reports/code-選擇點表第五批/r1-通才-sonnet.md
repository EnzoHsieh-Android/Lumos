severity: minor

我八個角度都走過一遍,沒找到 major 以上的缺陷。用 Python 3.14 跑本機測試,`-k choice_points_batch5` 28 過 0 紅,`-k choice_samples_batch` 125 過 0 紅。我另用 ast-grep 對 C-56、C-60、C-61、C-62、C-70、C-71 實跑一份自寫樣本,命中與不命中都跟型錄宣稱一致。下面 4 條都是 minor。

1. `_choice_also` 改成先剝掉 ` as 別名` 再比對,舊的同套件列行為因此變了。
severity: minor
blocking: 否
file: `scripts/lumos:79541`(`_choice_also` 的 `paths = [...]`)。
- 失敗場景:檔頭只有 `import kotlinx.coroutines.flow.filter as f`,C-19 命中 `xs.filter {…}`。
  - 舊碼把整行含別名拿去比,對不上,回 None,不補 import。
  - 新碼剝掉別名後對上,往下走到 `_situation_rule_imports_problem`。該函式只用 `filterNot` 的名稱判斷,所以補上 `import kotlinx.coroutines.flow.filterNot`。
  - 檔裡的 `.filter` 其實不是 Flow 那個(Flow 的叫 `f`),補的 import 是多餘的。
- 重現:我在 `/tmp/lumos-seat-work/code-選擇點表第五批/通才-sonnet/t/r.py` 載入 `scripts/lumos`,直接呼叫 `_choice_also`,回傳 `[{'old': 'import kotlinx.coroutines.flow.filter as f\n', 'new': '...\nimport kotlinx.coroutines.flow.filterNot\n'}]`。
- 測試現況:`t_choice_points_batch5_saveable` 的「舊列不變」只釘「逐一 import、上層萬用、沒有 import」三種,沒有別名這格,所以這個行為變化沒人守。
引句:「paths = [re.sub(r"\s+", "", re.split(r"\s+as\s+", st[len("import"):].strip(), maxsplit=1)[0]) for st in heads]」

2. 不相關的萬用 import 會讓集合上的 Flow 列補出 Flow 的 import。這是計劃〈天花板〉第 6 條已承認的取捨,我補上實測的影響。
severity: minor
blocking: 否
file: `scripts/lumos:79548`(`lower = [...]`)。
- 重現:同一支腳本,C-19 加 `import java.util.*` 或 `import androidx.compose.runtime.*`(幾乎每個 Compose 檔都有),命中 `xs.filter {…}`(集合上的 `filter`),結果都補了 `import kotlinx.coroutines.flow.filterNot`。
- 代價:沒有 `kotlinx-coroutines` 依賴的專案,壞法會多出一行解析不到的 import。壞法編譯失敗後只能換候選,浪費一次挑選。
- 測試現況:天花板說明有寫,但測試只釘了「沒有任何 import」和 `kotlinx.coroutines.*` 這兩種,沒有 pin 這個已承認的行為。哪天有人收緊它,測試不會紅。
引句:「lower = [p for p in paths if p.endswith("." + orig) or (p.endswith(".*") and p[:-2] != pkg and not pkg.startswith(p[:-1]))]」

3. `lower` 裡的 `p[:-2] != pkg` 是死碼。
severity: minor
blocking: 否
file: `scripts/lumos:79548`,對照 `scripts/lumos:78598` 的 `_situation_rule_has_import`。
- 失敗場景:檔頭有 `import <pkg>.*`(兄弟套件自己的萬用 import)時,不管有沒有 `p[:-2] != pkg` 這個條件,都會往下呼叫 `_situation_rule_imports_problem`。
  - `_situation_rule_has_import` 的 `got == pkg + ".*"` 一定成立,所以回 `why`,`_choice_also` 回 None。結果相同。
  - 真正在擋「上層萬用」的只有 `not pkg.startswith(p[:-1])`。
- 代價:多一個看似有用、拿掉也不會有測試紅的條件。維護的人會以為它是必要守衛。
引句:「(p.endswith(".*") and p[:-2] != pkg and not pkg.startswith(p[:-1]))」

4. 別名拆解重寫了一份,沒有重用現成的邏輯。
severity: minor
blocking: 否
file: `scripts/lumos:78598` 的 `_situation_rule_has_import` 裡已有同一段 `re.split(r"\s+as\s+", st[len("import"):].strip(), maxsplit=1)` 加去空白。
- 失敗場景:兩處各自剝別名、各自去空白。日後 import 解析規則有變(例如反引號識別字)要改兩處,只改一處就會讓兩邊對「已 import」的判斷不一致。
- 改法:抽成一個小 helper,例如 `_situation_rule_import_path(st)`,兩處都叫它。
引句:「paths = [re.sub(r"\s+", "", re.split(r"\s+as\s+", st[len("import"):].strip(), maxsplit=1)[0]) for st in heads]」

另外幾點:
- 規則側我沒找到會出錯的行為。`inclusive = true` 放在 `popUpTo` 之外的函式裡不收,`doWork` 裡的區域函式不收,`failure(data)` 不收,`rememberSaveable(inputs=…)` 不收;位置引數的 `rememberSaveable(a, b){}` 換成 `remember(a, b){}` 是合法寫法。
- 唯一邊角:`obj.popUpTo("a") { other { inclusive = true } }` 會命中 C-60,因為往上用 `stopBy: end` 找 `popUpTo`。這是設計如此,不算缺陷。
- 慣例角度我沒有能逐字引出規則又指得出違規行的項目,所以沒報。
- 鏡頭固定席的 `Systems/guard-kill` 等合約都不涉及 `_choice_*`,這份 diff 不影響它們。
- 殘留類沒有算出新增項,沒有可答的項目。

最嚴重 severity:minor;blocking 共 0 條
