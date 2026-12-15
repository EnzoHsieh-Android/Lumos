severity: major

先講結論:程式沒有會讓記帳失敗或回傳碼改變的路徑,新舊帳互讀也沒問題。我找到一個會讓判讀結果出錯的缺陷(路徑含空白),另有三個次要問題。`python3.14 scripts/test_lumos.py -k t_basis_` 跑完 190 筆全過,所以這幾個缺陷測試都沒涵蓋到。

這幾條我沒找到毛病,逐項走過:
- 判讀不擋記帳:例外會在 `_review_basis_judge` 和 `cmd_canary` 外層各接一次,出錯時新欄位會被清掉。寫帳後的提示出錯也只印一行,回傳碼不變。
- 冪等與衍生資料:同一筆重記只會多一列,密鑰清單用(報告路徑, sha)去重。首筆帳取最早、全壞時間當生效前、沒帶時區退回常數,三種都和計劃對得上。
- 提示與上限:三種 minor 提示文字、200/500/20 這些上限、保留順序都和計劃字面一致。
- 空輸入:空報告、只有 clean、依據行在檔尾沒換行、`items` 為空,走過都沒出錯。
- 路徑安全:`--evidence` 沿用 `_lens_evidence_load` 的路徑與符號連結檢查。`file:` 和 `rule:` 的路徑拒絕 `..` 與絕對路徑,並且只讀 head 的 git 樹,不讀工作目錄。

### file: 依據指到「路徑含空白」的檔時,改動行會被判成有依據
severity: major
blocking: 是
引句:「cur = None if p == b"/dev/null" else os.fsdecode(p[2:] if p.startswith(b"b/") else p)」
依據: repro: 在臨時 repo 建 `foo bar.txt` 並修改第 2 行,用 `_review_basis_diff_lines` 解析 `git diff --unified=0` 的真實輸出
```
$ python3.14 t2.py
{'foo bar.txt\t': {2}, 'ok.txt': {2}}
```
- 走法:路徑含空白的檔,git 會在 `+++ b/foo bar.txt` 後面補一個 tab。
- 解析把 tab 留在鍵名裡,鍵是 `'foo bar.txt\t'`。
- 後面的 `n in ch.get(path, ())` 用 `foo bar.txt` 去查,查不到,所以改動行會回 `has`。
- 計劃 S4 要的是「那一行是 base..head 新增或修改的,記沒依據」。含空白的路徑會反過來記成有依據,漏掉提示,這正是計劃〈實務隱患〉說要避免的方向(偏向多提示、不漏提示)。
- 修法:解析檔頭時去掉結尾的 tab;或改成 `git diff --numstat -z` 加 `-z` 輸出;或用 `git diff-tree` 取路徑。

### gov --stats 誤報段忽略 --since,標籤寫「近 7 天」卻算 90 天
severity: minor
blocking: 否
引句:「floor = _dtm.datetime.now().astimezone().timestamp() - _FALSE_POSITIVE_STATS_DAYS * 86400」
依據: repro: 60 天前的一筆誤報,`since_days=7` 呼叫 `_render_gov_false_positives`
```
$ python3.14 t4.py
  AI 判誤報(近 7 天;同一席同一份報告同一編號只算一次):共 1 筆;依來源:secret-scan 1
```
- 傳進來的 `rows` 沒有先依 `--since` 篩過。
- 同族的逐席沒用率有用 `_seat_noise_window_start(cutoff)` 取較短窗口,這個函式只用固定的 90 天。
- 標籤是 `min(since_days, 90)`,數字和標籤對不上。

### 密鑰命中編號(來自證據包)印到終端前沒消毒
severity: minor
blocking: 否
引句:「print(f"提醒:密鑰命中沒有去向(沒在這個迴圈任何報告的誤報行或發現的依據行出現,共 {len(lst)} 筆):{'、'.join(lst)}", file=sys.stderr)」
依據: repro: 證據包的 `items[].id` 只驗是字串,把 id 設成 `"E\x1b[31mPWN\x1b[0m\nfake"` 呼叫 `_review_basis_secrets`
```
$ python3.14 t5.py
['E\x1b[31mPWN\x1b[0m\nfake'] None
```
- 回傳的 `lst` 沒過 `_esc_clean`,ESC 序列和換行直接印出來。
- 同一份 `lst[:20]` 也直接拼進 canary warned 事件的 `ids=`。
- 同一份證據包的 `source` 也是原樣寫進 `false_positives[].source`,沒有長度上限。
- 這份證據包是工具自己產生的,攻擊面小;但派工詞要求外來字串進終端前先消毒,所以列為次要。

### repro: 圍欄查找是二次方,而且不受 60 秒預算管
severity: minor
blocking: 否
引句:「reg = next((r for r in parsed["regions"] if r[0] == j), None)」
依據: repro: 報告有 20000 條發現,每條 `repro:` 加一個圍欄(約 1 MB)
```
$ python3.14 t6.py
1068906
parse 0.2121288776397705
repro 3.7244889736175537
```
- 每條 `repro:` 都對所有圍欄線性掃一次。
- 報告放大 5 倍(約 5 MB),時間約放大 25 倍,折合 90 秒以上。
- 預算只在 git 呼叫處檢查,這段純 CPU 迴圈不在預算內。
- 修法:把圍欄開頭行索引建成 dict,查找就是 O(1)。

### 改動行集合用 set 展開,20 MB 上限的 diff 會吃近 800 MB
severity: minor
blocking: 否
引句:「out.setdefault(cur, set()).update(range(start, start + new_left))」
依據: repro: 20 MB、500 萬行新增的單一 hunk 餵 `_review_basis_diff_lines`
```
$ python3.14 t7.py
20.000038 MB
1.250812292098999 5000000
782.188544 MB(peak)
```
- 計劃設的 20 MB 上限是以位元組算的,沒有管到展開後的行號集合。
- 修法:改存 `(start, end)` 區間清單,查詢時用 bisect。

固定席節點:這次沒有附(鏡頭計算超時),沒有逐條答的對象。圖譜層面我只核到:`_LENS_EVIDENCE_FAIL_CODES` 加 `bad_shape` 之後,`_LENS_EVIDENCE_FAIL_REASONS` 也同步加了;派工端不會產生這個代碼,不影響 dispatch-lens 的回傳碼。

我的實驗腳本和臨時 repo 都在 `/tmp/lumos-seat-work/code-記帳依據判讀/正確性-sonnet/`,尚未刪除,等編排者用派工詞給的那一整行 `rm -rf` 收。

最高嚴重度:major(1 條),minor 4 條。
