severity: minor

我逐 hunk 讀完 r3-repair.patch,用修前(`20054b9ce`)與修後(`98bd2800a`)兩版 `scripts/lumos` 在臨時 git repo 跑 `test-guard --diff` 對照。實驗放在我的臨時目錄,已刪除。以下兩版對照的結果,命令都是 `python3.14 lumos.{before|after} test-guard --diff A..B --json`。

## 發現

### F1 條件整個引數頭尾都是字串時,條件被當成理由抹掉
severity: minor
blocking: 否
依據: repro: 在臨時 repo 提交兩版 `[Fact] public void A() { Skip.If("a" == "b"); Assert.Equal(1, F()); }`(舊)與把 `==` 改成 `!=`(新),跑 `test-guard --diff A..B --json`
引句:「整個引數就是一個字串(理由,含具名引數 reason: 與內插字串)換成空字串」
file: `scripts/lumos:71773`(`_tg_cs_skip_ident`,呼叫 `_tg_cs_is_str` 在 `scripts/lumos:71298`)
```
修前 Skip.If("a" == "b") → "a" != "b":  ['tq/skip-added']
修後 同一輸入:                            []
```
失敗場景:
1. 引數 `"a"=="b"` 經 `_tg_cs_squash` 後,頭尾都是 `"`。
2. `_tg_cs_is_str` 的 `fullmatch` 把它當成一個字串,而它唯一的排除條件是字串外有 `+`。
3. 該引數被換成 `""`,條件從 `==` 改成 `!=` 的改動看不出來。
4. 修前條件的字串內容是抹掉的,但運算子留著,所以修前會報。
5. 真實寫法如 `Assume.That("x" == s ?? "y")` 也會頭尾是引號。出現頻率低,所以只給 minor。

歸因:有證據的修復回歸(修前報、修後不報)。

### F2 理由用 `"a" + "b"` 串接或 `string.Format(…)` 時,只改理由字也被列成新增跳過
severity: minor
blocking: 否
依據: repro: 同上對照命令,舊版 `Assert.Ignore("a" + "b");`、新版 `Assert.Ignore("a" + "c");`
引句:「理由與排版改了身分不變,條件裡的字串改了身分跟著變」
file: `scripts/lumos:71298`(`_tg_cs_is_str` 的 `"+" not in` 條件)、`scripts/lumos:71773`
```
Assert.Ignore("a" + "b") → ("a" + "c"):                      修前 []  修後 ['tq/skip-added']
Assert.Ignore("a" + x) → ("b" + x):                          修前 []  修後 ['tq/skip-added']
Assert.Ignore(string.Format("a {0}", x)) → ("b {0}"):        修前 []  修後 ['tq/skip-added']
```
失敗場景:
1. 這三種都不是「整個引數就是一個字串」,所以字串內容原樣進身分。
2. 只改理由文字就變成一個新身分。
3. 計劃寫的是「改理由不算新增」,這幾種寫法違反。
4. 結果是誤報,可以放行,不是漏報。

歸因:有證據的修復回歸(修前這幾種不報)。這是方案選擇的副作用,不是寫錯。

### F3 `NET` 開頭的自訂符號被當成目標框架符號,`tq/not-run` 漏報
severity: minor
blocking: 否
依據: repro: 在已有的測試 `A` 之外,新增 `#if NETWORK_TESTS … [Fact] public void A() {…} #endif` 這一版,跑 `test-guard --diff`
引句:「return bool(re.sub(r"[!&|()\s]", "", _TG_CS_TFM.sub("", c)))」
file: `scripts/lumos:70581`(`_TG_CS_TFM` 的 `NET\w*`)、`scripts/lumos:71486`(`_tg_cs_if_beyond_tfm`)
```
#if NETWORK_TESTS 包上新測試: 修前 []  修後 []   (對照 #if DEBUG: 兩版都列 tq/not-run)
```
失敗場景:
1. 符號 `NETWORK_TESTS` 被 `NET\w*` 整個吃掉。
2. 判成「只有目標框架符號」,不列 `tq/not-run`。
3. 計劃寫的是「`NET` 開頭」,所以符合規格,但規格本身有洞。`_TG_LIMITS` 的 `#if` 那條沒提到。

歸因:有證據的原有漏查(兩版相同)。這次把兩處合成一支函式,漏洞沒變。

### F4 新測試 t_tq_guard_cs2_r2_new_fields 的紅燈版那半抓不到它宣稱守的路徑檢查
severity: minor
blocking: 否
依據: repro: 在複本把 `_tg_rb_entry` 的 `tpath.endswith(_TG_SRC_EXTS)` 改成 `endswith(_TG_SRC_EXTS + (".cs",))`,跑 `python3.14 scripts/test_lumos.py -k redbase` 與 `-k cs2`
引句:「守的錯:本體 #if 沒扣外層條件(同一個條件報兩次)、紅燈版路徑檢查放寬讓 C# 走 Kotlin 的紅燈版比對。」
file: `scripts/test_lumos.py`(`t_tq_guard_cs2_r2_new_fields`)、`scripts/lumos:72140`
```
放寬 .cs 後: -k redbase → 204 passed, 0 failed;-k cs2 → 249 passed, 0 failed
```
失敗場景:
1. 放寬後,測試的「`tq/redbase-unreadable` 出現、沒有 `tq/redbase-weakened`」仍成立。
2. 原因是 C# 的函式鍵帶命名空間與 `()`,Kotlin 解析器對 C# 檔找不到鍵,走到「內嵌的…裡找不到」那條。
3. 我改用真實 C# 鍵 `Calc.Tests.CalcTests.Discount()` 再試,結果一樣。
4. 所以這個改壞沒有造成實際錯誤行為,測試只是沒獨立證明路徑檢查。
5. 刪掉 `red_light` 之後,這支檢查成了唯一的明文防線。測試沒有辨別力,但另有鍵不合這道實質屏障。

歸因:未判定。修前沒有測試守它,修後也沒有。

## 正向主張(同一案例證據)

| # | claim | input | expected | before | after | 結論 |
|---|---|---|---|---|---|---|
| a | 條件字串被改要列 | `Skip.If(env == "CI", "r")` → `env == ""` | 列 | `[]` | `['tq/skip-added']` | 修復有效 |
| b | 只改理由或空白不列 | `Skip.If(env == "CI", "r")` → 理由 `"zz"` | 不列 | `[]` | `[]` | 保持 |
| c | 具名理由、內插字串理由只改字不列 | `reason: "a"` → `reason: "b"`;`$"a {x}"` → `$"b {x}"` | 不列 | `[]` | `[]` | 保持 |
| d | 逐字、原始字串理由只改字不列 | `@"a\b"` → `@"a\c"`;`"""a b"""` → `"""c d"""` | 不列 | `[]` | `[]` | 保持 |
| e | 無引數與只有具名引數不出錯 | `Assert.Ignore()`、`Skip.If(ci, reason: …)` | 不丟例外 | 正常 | 正常 | 保持 |
| f | 巢狀括號與逗號的條件有切對 | `Skip.If(Check(a, "x,y"), "r")` → `"x,z"` | 列 | `[]` | `['tq/skip-added']` | 修復有效 |
| g | 大型輸入效能沒退步 | 2 萬行原始字串理由、3000 個 `Skip.If`、500 層巢狀 | 秒級 | 3.3 至 4.4s | 3.7 至 4.2s | 無退步 |
| h | `_tg_cs_if_beyond_tfm` 合併後語意不變 | `NET8_0`、`!NET8_0`、`(NET8_0 \|\| WINDOWS) && !LINUX` 判否;`DEBUG`、`!(NET8_0) && DEBUG` 判是;`#else` 合成的 `!(NET8_0)` 判否 | 同左 | 同左 | 同左 | 保持 |
| i | `_tg_pairs` 改必填鍵後 Kotlin 不變 | `-k t_tq_guard_expected_changed`、`-k t_tq_guard_skip_added` | 全過 | — | 25 passed、46 passed | 保持 |

- 我在臨時目錄的複本改壞的檢查:
  - 具名引數處理、`_tg_cs_squash` 去空白、內插字串辨識、`c in outer` 外層條件,都被兩支新測試抓到。
  - `+` 守衛移除和 `e > p` 守衛移除,測試仍綠。後者是等價改壞,前者對應 F2。
- `_tg_pairs` 的唯一呼叫端是 `scripts/lumos:70524`。
- 刪 `red_light` 後,`by_path` 會含 C# 檔,`_tg_rb_locate` 的跨檔查找可能配到 C# 函式。我用同名的 `CalcTest.checkout_discount` 試過,C# 函式鍵帶命名空間與 `()`,Kotlin 鍵沒有,不會相撞,測試結果仍是 `tq/redbase-unmatched`。

## 衍生資料與其他項目
- `_TG_LIMITS` 的串接字串與 `skills/lumos-project-notes/commands/test-quality-standard.md`〈抓不到〉那行,我用程式比對,去掉反引號後逐字一致,新增那句兩邊相同。
- lint-waive 指紋只在這條分支,Kotlin 的跳過判讀與指紋沒改。
- 圖譜固定席節點(`pitfalls-code-loop`、`guard-kill`、`bound-tests-gate` 等):這份修補只動 `scripts/lumos` 的 C# 判讀函式、`_tg_pairs` 簽名、語言表欄位,以及 `scripts/test_lumos.py` 加 2 支測試,不影響它們宣稱的合約行為。
- 新增殘留段:鏡頭逾時沒算出,我沒有逐條問答可答。我只翻了 patch 裡的 `docs/.governance-log.jsonl` 新增行(`anchor-approve`、`canary`、`design-loop`),沒看到換編號或改字重問的跡象。
- 未驗範圍:`#if` 後接 tab 而非空格(`_tg_cs_ifs` 用 `partition(" ")`)是原有行為,我沒驗,也不在本次修補內。

三問:
1. 原問題(條件裡的字串被抹掉)的修復有行為證據,見 a、f。
2. 正常路徑(b、c、d、e、g、h、i)仍成立。例外是 F1 的頭尾引號條件與 F2 的串接、`string.Format` 理由,兩者修前行為不同。
3. 新發現的案例在修前與修後的結果:F1 修前報、修後不報;F2 修前不報、修後報;F3 與 F4 兩版相同。

總結:最高等級 minor
