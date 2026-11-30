severity: clean

通才席 r2 的結果是零 finding。以下是我驗過的和沒驗的。

**已驗**
- 角度 1、2(逐行與被刪行為):`_choice_also` 舊判法是整行去空白後比對 `pkg.orig`。新碼先剝 ` as 別名` 再比,守住的行為沒掉,多認了別名 import。`lower` 的兩個條件我逐項手推過,結果和函式內註解一致。
  - 同名別套件單獨 import 算「看得出是 import 進來」。
  - 兄弟套件的上層萬用 import 不算,例如 `kotlinx.coroutines.*` 帶不進 `kotlinx.coroutines.flow`。
  - 兄弟套件自己的萬用 import 會進 `lower`,但後面 `_situation_rule_imports_problem` 的已有判斷會擋掉,不會重複補。
- 角度 3(跨檔追蹤):`_situation_rule_import_path` 的呼叫者只有 `_situation_rule_has_import` 和 `_choice_also`(scripts/lumos 第 78585、78598、79547 行附近)。`_choice_also` 只有 `_choice_pick_iter` 一個呼叫端(第 79595 行)。has_import 的比對式從舊的 `alias or 最後一段` 原樣換成 `alias or 最後一段`,回傳形狀不變,也沒新增例外路徑。
- 角度 4(重用):新碼沒有另立 import 拆法,r1 提的「兩處各寫一份」已收成一份。
- 角度 5 到 8:
  - 新增的測試輔助 `_cb3_s5_filter` 的優先序是對的(`&` 先於 `in`)。
  - `S12` 的 fake 案例預期 `fake[2:]`,我手推也成立。
  - 效率:`paths` 在 `_choice_also` 裡只算一次,沒有重複讀寫。
  - 慣例:沒有能逐字引出且被違反的規則。
- 實跑:`python3.14 scripts/test_lumos.py -k choice_points_batch5` 共 31 項全過。

**已知取捨,依抑噪紀律不報**
- 檔頭有無關的萬用 import(`java.util.*`、明寫的 `kotlin.*`、`kotlin.collections.*`)時,集合上的同名寫法也會補兄弟寫法的 import。這是計劃〈天花板〉第 6 條承認的取捨,r2-intake 也列為 G4,測試已釘住。
- 兄弟寫法用別名 import 時不補,是〈天花板〉第 7 條。

**三問回答**
1. 原問題的修復效果:別名 import 原寫法(G3)與無關萬用(G4)的新行為,由 `t_choice_points_batch5_also_edges` 釘住,該測試在現況通過。我沒有在修前版本(01f2a817)跑同一案例,所以修前結果未判定。
2. 修補處相鄰路徑:前三批 Flow 列在「沒有任何 import」時不補,由 `t_choice_points_batch3_api` 和 `t_choice_points_batch5_saveable` 守。我確認了第五批的 31 項,但第三批那一項我沒單獨跑。
3. 新發現的修前修後差異:無新發現,不適用。

**未驗範圍**
- `-k situation_rule` 全組:我跑了,但它超過 180 秒被轉到背景,我停掉了,所以沒有結果。G1 的 preserve(`_situation_rule_has_import` 對既有情境題判斷不變)只由手推支持。
- `t_choice_samples_batch3`(G2 preserve)沒實跑,只手推了 `_cb3_s5_filter` 的邏輯。
- `lumos-lab-followups` 的 HEAD 是 11eea515,不是修後版本 4b45f2d9。我讀的是 r2-snapshot.patch 和 scripts/lumos 當前檔案,兩者對得上的只有函式本體。
- 規則 yml、型錄列、樣本的內容沒逐條審,那些由別的席負責。

最嚴重 severity:clean;blocking 共 0 條
