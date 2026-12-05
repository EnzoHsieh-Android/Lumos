severity: minor

## 審查報告(正確性鏡頭,第 3 輪)

白話版:這支測試現在改看程式語法樹,不再逐行比對字串。我用自己造的片段、真的 git、23 種改壞副本都試過。修補本身成立。只有兩個低嚴重度的缺口,沒有 blocker 或 major。

### C1 以元組當字典鍵或下標時,「diff」仍被當成 git 呼叫(誤報)
severity: minor
blocking: 否 因為目前 repo 沒有這種寫法,只在未來有人寫時會讓測試紅,而且有繞法。
引句:「return p.slice is n」
歸因:有證據的原有漏查。這條排除規則在本輪修補前後相同,不是修補造成的。
- 輸入:`cache[("diff", rng)] = 1`、`d = {("diff", rng): 1}`、`cache.get(("diff", rng))`。
- 路徑:`not_command` 只認「`"diff"` 本身是字典鍵、下標或 get 的第一個參數」。包在元組裡時,它的父節點是 Tuple,所以三種寫法都漏掉排除。
- 結果:`_content_diff_unguarded` 對這三個輸入各回傳 1 處。這正是議題要修的老毛病:逼人改用別的鍵名來繞。
- 修前修後:舊版 1b4373d 與新版對這類輸入行為相同,沒有跑舊版逐一比對。
- 重現:把輸入餵給從 `scripts/test_lumos.py` 抽出的 `_content_diff_unguarded`,輸出 `[(1, 'cache[("diff", rng)] = 1')]`。
- 議題筆記的「刻意多抓」「刻意少抓」清單沒寫這一型,所以不能算清單內。

### C2 議題筆記的「什麼條件算修好」「現在怎麼繞」是舊說法,跟實作矛盾
severity: minor
blocking: 否 因為只是筆記措辭過期,照它做不會出錯,頂多多繞一步。
引句:「照舊要求同一個敘述裡有防護旗標或只取檔名的旗標」
引句:「新程式別用 `"diff"` 當字典鍵或選項名」
歸因:有證據的修復殘留,是筆記沒跟著改。
- 這兩句描述的是第一版:以敘述為範圍,只取檔名就豁免,字典鍵要避開。
- 實作已改成範圍取最內層那份清單或那次呼叫,不再豁免只取檔名,字典鍵不再算 git 呼叫。同一篇筆記的「進度」節寫的是新版,內部自相矛盾。
- 讀的人會被誤導去避開字典鍵,或以為「只取檔名」仍可豁免。

## 鏡頭 4 實跑結果

**對真的 `scripts/lumos` 全文跑**:回傳空串列,耗時約 6.3 秒、峰值記憶體約 640MB。測試內跑 4 次,整支測試 26 秒,餘裕 7 倍(上限 180 秒)。

**(a) 漏報**:沒找到清單外的新漏報,且所有試過的合法 Python 都沒丟例外。
- 已確認會被抓到的寫法:
  - 旗標在 diff 之前。
  - 旗標在條件式、展開、運算裡,或在另一份清單、外層呼叫。
  - 旗標在 `--` 或 `--end-of-options` 之後。
  - `--no-ext-diff` 之後又出現 `--ext-diff`。
  - 巢狀清單裡的旗標。
  - 字串相鄰串接 `"--no-ext-diff" "x"`。
  - 旗標用百分號格式化出來。
  - 用 walrus 取旗標。
- 已列在議題「兩邊都抓不到」清單內,不算新發現:`"git diff".split()` 這類整串指令、`**` 展開字典、執行期才加進去的旗標。

**(b) 誤報**:除了 C1,還有幾個沒列在「刻意多抓」的寫法也被當成 git 呼叫。
- `choices=["diff", ...]`
- 型別註記字串 `"diff"`
- `a["diff":]` 切片
- match 的 `case {"diff": 1}`
- 模組層的 `"diff"` 列表或元組常數

這幾個都不算常見,所以我只把 C1 列為 finding。

**(c) 例外**:`ast.parse` 對合法程式不會失敗。150 層巢狀括號只花 0.001 秒。單一清單放 8000 個 `"diff"` 要 49 秒(二次方成長),但現實不會出現。

**git 行為實測(git 2.39.2,以 `GIT_EXTERNAL_DIFF` 指到會寫標記檔的腳本)**

| 指令 | 外部驅動器是否執行 |
|---|---|
| `diff HEAD` | 跑 |
| `diff --no-ext-diff HEAD` | 不跑 |
| `diff HEAD --no-ext-diff` | 不跑(旗標在 diff 之後、修訂之後也生效) |
| `diff --no-ext-diff --ext-diff HEAD` | 跑(後面的蓋掉前面) |
| `diff --ext-diff --no-ext-diff HEAD` | 不跑 |
| `--no-ext-diff diff HEAD` | 不執行,git 回 `unknown option`(rc=129) |
| `diff --end-of-options --no-ext-diff HEAD` | 不執行,git 回 `fatal`(rc=128) |
| `diff HEAD -- f.txt --no-ext-diff` | 跑(`--` 之後的旗標只是路徑) |
| `diff --stat -p HEAD` | 跑 |
| `diff --no-ext-diff --ext HEAD`、`--ext-d` | git 不接受縮寫,回 rc=129 |

判法對旗標位置的假設跟 git 實際行為一致。

**測試改壞 23 種(在副本上,每種跑 `-k t_lumos_content_diffs_all_disable_external_drivers`)**
- 18 種改壞後測試翻紅。包括:
  - 拿掉 `--ext-diff` 檢查。
  - 拿掉 `--` / `--end-of-options` 停點。
  - 旗標放在 diff 之前也算有防護。
  - 拿掉直接寫在位置參數上的限制。
  - 拿掉字典鍵、下標、取值方法、比較式各項排除。
  - 拿掉排序。
  - 拿掉對 bytes 的處理。
  - 旗標比對改成 startswith。
- 5 種照綠,我逐一看過,都不算合理改壞,所以不報 finding:
  - M13 拿掉集合作為停點:被外層元組與「旗標直接父節點」檢查補位,行為等價。
  - M15 拿掉「語句層一律算沒防護」:被同一個「旗標直接父節點」檢查補位,等價。
  - M17 範圍改成整個呼叫(含關鍵字參數):同上等價。
  - M22 前置條件 `len(ks) >= 3` 放寬成 `>= 0`:要等 pattern 不存在才有差,現況照綠是正常的。
  - M23 把翻紅釘的 `+1` 放寬成 `>=`:這是改測試自身的驗證,無法自我守護。

## 修補鏡頭三問

1. **原問題的修復效果**:有行為證據。
   - input:`run(["git","--no-ext-diff","diff","HEAD"])`、`run(["git","diff","--no-ext-diff" if s else "-p"])`。
   - expected:各抓到 1 處。
   - 修前(1b4373d):各回 0,是漏報。
   - 修後(e3e16a5):各回 1。
   - 其餘對照:`--end-of-options` 之後的旗標、同一呼叫兩份清單只有一份帶旗標、外層帶旗標而內層不帶,修前修後都是 1(沒變)。
   - 正常路徑 `run(["git","diff","--no-ext-diff","HEAD"])` 與 `x={"diff":1}`,修前修後都是 0。
2. **正常、錯誤與相鄰路徑**:仍成立。
   - 真實 `scripts/lumos` 的 39 處補旗標在 diff 之後,位置都被 git 實測接受。
   - 測試全綠(87 項斷言通過)。
   - 沒有跑 `-k` 以外的全套,也沒有逐個跑那 39 處所在函式的相關測試,這部分是**未判定**。
3. **新發現在修前修後的結果**:C1 修前修後相同;C2 是本輪沒更新的文字。

**未驗範圍**
- 其他腳本或鉤子的 git 呼叫:只確認 `scripts/` 底下除 `lumos` 外沒有帶引號的 `"diff"`。
- `--no-textconv` 這一半不在這支測試的範圍。

## 圖譜固定席

- `lumos-cli-read`、`測試假綠形態`、`design-loop`、`bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`:已讀,不影響。
  - 這份 diff 只動 git 呼叫的參數與一支測試,不碰各節點所宣稱的 ★INVARIANT★ 行為。
  - 對 `guard-kill`,PITFALL 標作廢的措辭已確認。
  - `測試假綠形態` 要求「還原翻紅」:新測試有真實程式拿掉頭、中、尾旗標的翻紅釘,符合。
- `pitfalls-code-loop`、`loop-convergence-recording`:★RISK★ 節點。
  - 已讀,這份 diff 沒有進入它們宣稱的風險路徑。
- 沒有帶「⚠帶殘留」徽章的合約行,也沒有「這次新增的殘留」段,所以不必逐型作答。
- `hook信任邊界` 的改寫:與實作一致(只釘外部程式那一半,文字轉換旗標範圍照舊),已讀,無 finding。

## 在 repo 跑過的 git 指令

- `git -C /Users/enzo/harness/lumos-scan-literal log --oneline -1`
- `git show 1b4373d…:scripts/test_lumos.py`(唯讀,輸出存進臨時目錄)

另外對 repo 只做了唯讀的 grep 與讀檔。所有 git 實驗都在臨時目錄用 `git -C`。臨時目錄已用指定的整行字面指令刪除。

最嚴重的 severity 是 minor,blocking 共 0 條。
