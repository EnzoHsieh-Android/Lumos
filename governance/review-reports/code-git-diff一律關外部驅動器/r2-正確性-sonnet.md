severity: major

### C1 翻紅釘漏了「呼叫參數範圍」這一支:把它拿掉,全部測試照綠
severity: major
blocking: 是(被保護的是修補自己宣稱的「先碰到呼叫就看那次呼叫的位置參數」,能舉出具體改壞而測試照綠)

引句:「位置參數(關鍵字參數的值不算);都沒有就看所在敘述(for/if/while/with/match 只看標頭,def 與 class 不看本體)。」

- **改壞方式:** 在 `_content_diff_unguarded` 裡,把 `elif isinstance(a, _ast.Call): scope = list(a.args)` 換成 `elif False: pass`。
- **結果:** 74 個形狀樣本全過,三處真實程式的拿掉旗標釘都過,整支 `scripts/lumos` 仍回空。判法已經退化,測試不會翻紅。
- **漏報的輸入:** 這三種寫法的判法修前修後都回 1(正確抓到),改壞後回 0(漏報)。
  - `x = f(_git(r, "diff", "HEAD"), "--no-ext-diff")`
  - `_git(r, "diff", "HEAD", note="--no-ext-diff")`
  - `y = [_git(r, "diff", "HEAD"), "--no-ext-diff"]`
- **為什麼樣本漏了:** 樣本裡直接以位置參數傳 `"diff"` 的只有「呼叫參數」那一條,而且它沒有任何旗標。其餘帶旗標的樣本全是清單或元組範圍。
- **真實程式的風險:** `scripts/lumos` 39 處裡的 `_lens_git(r, "diff", ...)`、`_ns_git(...)` 都走這條路。
  - 例如有人寫 `a = _git(r, "diff", "HEAD") or _git(r, "diff", "--no-ext-diff")`。
  - 判法壞掉後,第一個沒帶旗標的呼叫會被第二個背書。
- **歸因:有證據的原有漏查。**
  - 這條 Call 分支在修前就有(修補只把 `if` 改成 `elif`,見 r2-repair-review.patch 約 302–307 行)。
  - 兩版的判法對這三個輸入都回 1,所以不是修補造成的。
  - 修前版的測試有沒有同一個缺口,我沒有跑,未判定。
- **建議:** 補形狀樣本 `run(_git(r, "diff", "HEAD"), "--no-ext-diff")`,預期 1;並確認這條樣本在拿掉 Call 分支時翻紅。

### C2 旗標放在 `diff` 之前也被判成有防護,但 git 會報錯
severity: minor
blocking: 否(不會讓外部驅動器執行,只是判法太寬;失敗是呼叫端 rc129,不是資安洞)

引句:「範圍裡照原始碼順序要有一個完整等於 --no-ext-diff 的字串,在第一個 "--" 或 "--end-of-options" 之前」

- **輸入:** `run(["git","--no-ext-diff","diff","HEAD"])`,判法回 0。
- **git 實測:** 這個寫法 `git --no-ext-diff diff HEAD` 回 rc129,`unknown option: --no-ext-diff`。
- **同類寫法:** `"--no-ext-diff" if s else "-p"` 這種條件旗標也回 0。條件為假時 `-p` 會跑驅動器,但判法當成有防護。
- **歸因:未判定。** 修前也沒檢查旗標在 `diff` 之後,但我沒有實跑修前版。
- **為什麼只算 minor:** `scripts/lumos` 現況沒有這種寫法,議題筆記的清單也沒寫這兩種。

### 鏡頭 4 實跑結果

**判法本身**
- 用 `python3.14` 把 `_CDIFF_*` 與 `_content_diff_unguarded` 抽出來執行,對真的 `scripts/lumos` 全文跑,回 `[]`。
- 另外試了約 40 種自造片段,沒有新的誤報,也沒有丟例外。
  - 試過的形狀:下標、docstring、decorator、型別註記、lambda、`try/except*`、bytes、f-string、海象運算子、`Literal["diff"]`。
  - 唯一例外是 400 層巢狀清單,`ast.parse` 本身就丟 SyntaxError(Python 解析器的限制,不是判法的問題),測試會大聲紅。
- 這些寫法屬於議題筆記的「刻意多抓」或「兩邊都抓不到」清單,不算新發現:`Literal["diff","stat"]`、`choices=["diff",...]`、元組成員清單、條件旗標。

**git 實測**(2.39.2,`GIT_EXTERNAL_DIFF` 指向會寫標記檔的腳本)
- 不帶旗標且用 `-p` 時,驅動器被觸發(`hit=Y`)。
- 只取檔名或統計的形狀,不帶旗標也沒觸發;補了旗標後輸出完全一致(md5 相同)。
  - 涵蓋形狀:`--name-only`、`--name-status -z -M`、`--numstat`、`--cached`、`-G`、`--diff-filter`、`--literal-pathspecs`、`-c core.quotePath=false`。
- `--no-ext-diff` 放在 `--end-of-options` 之前,正常。
- `--end-of-options --no-ext-diff` 會報 `fatal: option '--no-ext-diff' must come before non-option arguments`,與判法的結束標記規則一致。
- `--` 之後的 `--no-ext-diff` 被當成路徑,同樣與判法一致。
- 縮寫 `--ext-d` 會被 git 拒絕(rc129),所以縮寫不能繞過 `--ext-diff` 蓋掉防護的檢查。
- 沒有哪一處補旗標改變了原本的輸出。

**範圍外的佐證**(只當佐證,不擴大範圍)
- file: `scripts/hooks/pre-commit:178` 有 `git -c core.quotePath=off diff --cached -- "$GRAPH_ROOT"` 沒帶旗標。
- file: `scripts/hooks/pre-commit:56` 有 `git ... diff --cached --name-only` 沒帶旗標。
- file: `scripts/hooks/pre-push:437` 有 `git -C ... diff --quiet` 沒帶旗標。
- 這份 diff 沒宣稱涵蓋 shell 掛鉤,所以不算 finding。

**測試翻紅(在副本上各改壞一次)**

| 改壞方式 | 結果 |
|---|---|
| `not_command` 永遠回 True | 紅(57 個樣本失敗,釘全失敗) |
| `guarded` 永遠回 True | 紅 |
| `guarded` 永遠回 False | 紅 |
| 拿掉結束標記檢查 | 紅(3 個樣本) |
| 拿掉 `--ext-diff` 蓋掉防護的檢查 | 紅(1 個樣本) |
| 拿掉清單範圍分支(`scope=[a]`) | 紅 |
| 拿掉成員測試清單排除 | 紅 |
| 拿掉 getter 排除 | 紅 |
| 拿掉 bytes 支援 | 紅 |
| 拿掉字典鍵排除 | 紅 |
| 結束標記只留 `--` | 紅 |
| 範圍改成整個敘述 | 紅 |
| 拿掉 if/while 標頭規則 | 紅 |
| 拿掉排序 | 我的改壞方式讓程式直接崩潰,結果未判定 |
| 拿掉呼叫範圍分支 | 測試照綠(見 C1) |

### 修補鏡頭三問

1. **原問題修好了嗎?** 在 `r2-behavior-cases.json` 的案例上跑修前版(30d1d41a6)與修後版,修補的案例都對得上預期。
   - 成員測試右邊的清單:修前 1,修後 0,預期 0。
   - 巢狀清單的成員測試:修前 1,修後 0,預期 0。
   - `--end-of-options` 之後的旗標:修前 0,修後 1,預期 1。
   - 同一呼叫兩份清單只有一份帶旗標:修前 0,修後 1,預期 1。
   - 旗標在清單外的另一個位置參數:修前 0,修後 1,預期 1。
   - 修前的 0 就是漏報,修後的 1 才是預期。
2. **相鄰路徑仍成立嗎?**
   - 保留案例都不變:`add_parser("diff")` 回 1,`sub == "diff"` 回 0,旗標在 `--end-of-options` 之前回 0,旗標在 `--` 之前回 0。
   - 案例檔後面有幾個輸入帶字面的 `\n`,我的腳本解析失敗,沒跑完;這些案例在測試檔的 74 個形狀樣本裡有對應,修後版全過。
3. **新發現的同一案例在修前修後各是什麼結果?**
   - C1 的三個輸入,修前版與修後版判法都回 1,所以是原有漏查,不是修補造成。
   - C2:修後版回 0,修前版我沒有實跑,未判定。

未驗範圍:沒有跑 `scripts/test_lumos.py` 的任何測試,翻紅實驗是在抽出的判法副本上做的。修前版測試是否有 C1 同樣的缺口也沒查。

### 我在 repo 跑過的 git 指令(全部唯讀)
- `git -C /Users/enzo/harness/lumos-scan-literal log --oneline -1`
- `git -C /Users/enzo/harness/lumos-scan-literal diff 51b8c7b11 1b4373d58 -U0 -- scripts/lumos`
- `git -C /Users/enzo/harness/lumos-scan-literal show 30d1d41a6:scripts/test_lumos.py`

其餘 git 實驗都在臨時目錄的 `rp` repo 裡做,臨時目錄已用整行字面指令刪除。

最嚴重的是 major,blocking 共 1 條(C1);另有 1 條 minor(C2),不擋。
