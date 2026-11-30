severity: minor

我跑了實測。`_situation_rule_import_path` 沒有造成二次方,也沒有每行重編正規式。只有一條 minor,而且是修補前就有的。

**鎖檔**:`.warming` 內容是 PID 82378、時間戳 1796069097、一串雜湊。啟動者寫的我沒動,也沒刪。

**事故**:我在 `/Users/enzo/harness/lumos-lab-followups` 根目錄誤跑了一次 `git checkout -q --detach`,違反「不准在 repo 根跑 git 寫入」。HEAD 一度脫離分支,同一個提交 `11eea5154`,工作樹沒變。我已用 `git checkout -q lab-followups-2026-12` 切回分支,`git branch --show-current` 確認是 `lab-followups-2026-12`。reflog 留有這兩筆移動紀錄。

## Finding

1. 每次補 import 的呼叫都對整份檔案掃兩次,檔頭很大時變慢。
severity: minor
blocking: 否
file: `scripts/lumos:79547`。`_choice_also` 每被呼叫一次,就先呼叫 `_situation_rule_header_scan(text)`;走到 `_situation_rule_imports_problem` 時又掃一次。掃描會對整份原文跑 `_strip_c_comments`,代價跟檔案大小成正比。
失敗場景:檔頭有 3 萬行 import、命中 `rememberSaveable` 時,每次呼叫約 0.77 秒。檔頭 1 萬行時 20 次呼叫共 5.2 秒,30000 行時 16.5 秒。`_choice_pick_iter` 每交出一個候選就呼叫一次,所以每個挑法都付這個成本。
引句:「paths = [_situation_rule_import_path(st)[0] for st in heads]」
歸因:有證據的原有漏查。我把兩版 `scripts/lumos` 各用 `git show` 取出,對同一輸入(1 萬行 import)跑:修前 `01f2a8179` 單次 0.269 秒、20 次 5.47 秒;修後 `4b45f2d9c` 單次 0.26 秒、20 次 5.23 秒。cProfile 顯示修後 `import_path` 的呼叫數是每次 2 萬(`paths` 與 `has_import` 各走一輪),屬線性。新增的共用函式沒有拖慢。一般 Kotlin 檔的 import 不到一百行,這個成本可以忽略,所以只標 minor。

## 已驗主張

- **①二次方與重編正規式**:新函式在 `_choice_also` 與 `_situation_rule_has_import` 內各走一輪檔頭,合計線性。`re.split` 與 `re.sub` 用字串樣式,Python 會快取,沒有每行重編。修前修後耗時相同(上面的對照數字)。
- **②新測試的跑時與暫存**:`python3.14 scripts/test_lumos.py -k choice_points_batch5` 共 31 個案例全過,總耗時約 2.7 秒,最慢一支 0.3 秒。暫存只有 `tempfile.TemporaryDirectory(prefix="gctl-cb5s9-")`,會自動清,`/private/tmp` 下沒有殘留的 `gctl-run-*`。
- **③message 改字與數字**:修補差異裡的 message 改動全是把「Android 業務」換成「業務情境」,每條只差一個字,輸出量幾乎不變。
  - 用 `choice_tables` 實數:選擇點表 71 列、乾節點規則 14 列、分類 7、分級 7,與型錄統計寫的「71 列」「14 列」相符。
  - 第五批樣本 `choice-batch5.kt` 實跑輸出約 3.6 萬位元組、54 筆,約 0.03 秒。
  - 「Android 業務」只剩在計劃連結和型錄說明文字裡,沒有未改到的 message。
- **規則本身的壞輸入**:用 base `1e565ed85` 的規則包與修後規則包,對同樣的壞輸入各跑一次。
  - 3000 行 `enqueueUniqueWork`:base 6.15 秒、輸出 2.3MB;修後約 6 秒、4.4MB。
  - 3000 行 `navigate`+`popUpTo`+`launchSingleTop`:base 5.8 秒、輸出 4.4MB;修後約 6 秒、8.6MB。
  - 800 層巢狀 `popUpTo`:base 6.84 秒;修後 7.3 秒。
  - 200 層巢狀 `rememberSaveable`:修後 0.09 秒、125KB。
  - `doWork` 裡 800 層 `run`:修前修後都是 0.55 秒。
  - 結論:新規則讓輸出量約增加一倍,但是跟行數成線性。耗時的二次方成長在 base 就有,不是這批造成的,也沒撞到 64MB 上限。

## 回答三問

1. **原問題的修復效果有何行為證據**:`_choice_also` 剝別名後再比的路徑已實跑。1 萬行 import 的檔頭能補出 `import androidx.compose.runtime.remember`(`old`/`new` 輸出如上),新測試 `t_choice_points_batch5_also_edges` 與 `t_choice_points_batch5_saveable` 通過。
2. **修補處的正常、錯誤與相鄰呼叫路徑**:`lower` 為空時回 `None` 的路徑沒壞,新測試的「沒有任何 import → 不補」與「上層套件萬用 import → 不補」兩格通過。我沒有另外對 `_situation_rule_has_import` 的情境題呼叫端補案例。
3. **新發現的同一案例修前修後**:只有上面這一條,修前與修後耗時相同,所以不是修補造成的。

**未驗範圍**:`_choice_also` 之外的函式沒量;沒跑全套測試;`base/` 規則包的結果是用 `git archive` 取出來對照的,沒有用 `lumos` 整條挑法流程對大檔實跑。

最嚴重 severity:minor;blocking 共 0 條
