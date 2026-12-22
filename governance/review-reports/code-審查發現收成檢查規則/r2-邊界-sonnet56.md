severity: major

## F1 原始碼上限從 20MB 降到 10MB 後,本專案的測試總檔永遠不被檢查
severity: major
blocking: 是
引句:「_FR_MAX_SRC_BYTES = 10 * 1024 * 1024   # 解析加索引約吃原始碼的 170 倍記憶體(16MB 實測 2.7GB),超過列進「沒檢查」」
file: `scripts/lumos:54739`
- 輸入:本 repo 的 `scripts/test_lumos.py`,實測 16,283,634 位元組。
- 路徑:`check --diff` 走到 `_fr_check_diff_file`,`cat-file -s` 大於上限,列進「沒檢查」後直接返回。
- 壞在哪:本分支自己的範圍,修前在這支檔報出 10 行命中,修後一行都不報,第一行印「三條規則都沒有命中」。代碼審前置步驟之後再也檢查不到這支主要測試檔。
- 「列進沒檢查」有印出來,所以不是靜默漏掉,但原本做得到的檢查沒了。S12 測試只驗「超過上限就跳過」,沒驗本專案的檔在上限內。
- 歸因:有證據的修復回歸。同一範圍跑兩版:修前 `grep -c test_lumos` 得 10;修後印「scripts/test_lumos.py——超過 10MB」。
依據: repro: `python3.14 <副本>/scripts/lumos finding-rules check --repo <800b65d5 副本> --diff 359309ad..800b65d5`
```
修後:
三條規則都沒有命中(只看範圍裡改到的行)。
這幾支沒檢查(1 支):
  scripts/test_lumos.py——超過 10MB
修前(同指令):
  scripts/test_lumos.py:227522  fr/json-shape-unchecked …
  scripts/test_lumos.py:227554  fr/json-shape-unchecked …(共 10 行提到 test_lumos;45 到 54 秒、約 2.7GB)
```

## F2 標記裡用反引號包住的席位編號,現在整個靜默消失
severity: major
blocking: 是
引句:「tm = _FR_TAG_RE.search(re.sub(r"`[^`]*`", "", ln))   # 反引號裡是引述寫法的範例,不算標記」
file: `scripts/lumos:54918`
- 輸入:收貨紀錄寫 ``機檢:lock-race `邊界-sonnet#F1` `` 與 ``機檢:perf 邊界-sonnet#F1, `邊界-sonnet#F2` ``。
- 路徑:`re.sub` 先把反引號內容整段刪掉。第一行剩下沒有參照的字串,不匹配;第二行只剩 F1。
- 壞在哪:人工下的明確標記不算進任何類,也不出現在「對不到的標記」清單。統計與候選數字少算,沒有任何提示。
- 下面幾行的 `r.strip().strip("`")` 表示反引號參照原本是支援的寫法,現在變成走不到的死碼。
- 只該略過「整個標記寫在反引號裡」的引述。
- 歸因:有證據的修復回歸。同一夾具跑兩版,結果如下。
依據: repro: `python3.14 p3.py`(兩版各呼叫 `_fr_collect` 讀上述夾具)
```
before [('F1', ['lock-race', 'perf']), ('F2', ['perf'])] []
after [('F1', ['perf']), ('F2', None)] []
```

## F3 同一個變數名重複用時,check 仍是二次方,幾百 KB 就吃掉 1.5GB
severity: major
blocking: 是
引句:「for n in idx["loads"].get(name, ()):」
file: `scripts/lumos:55504`
- 輸入:一個函式裡重複寫 `d = json.loads(xs[i])` 與 `v = d['k']`,變數名都叫 `d`。這是很常見的寫法。
- 路徑:每個 `json.loads` 都走訪 `d` 的全部讀取點(N 次乘 N 個),每筆命中的 `extra=uses` 再存一份最多 N 行的集合。`_fr_assigned_value` 的清單過濾同樣是每次 O(N),`startswith` 路徑 8000 組要 11.8 秒。
- 壞在哪:8000 組(342KB)跑 64.5 秒、峰值 1487MB,遠低於 10MB 上限。再大一倍,時間與記憶體約變四倍。
- S12 寫的是「幾千組 json.loads 指派與取值 20 秒內」。新測試 `t_finding_rules_check_large_source` 刻意用 `d{i}`、`p{i}` 各不同名,所以照綠。上限旁註解的「170 倍記憶體」在這種輸入下是約 4000 倍。
- 歸因:有證據的原有漏查(修補沒修完)。同一案例 4000 組:修前 47.3 秒、436MB;修後 12.9 秒、437MB。修後 8000 組仍超過門檻。
依據: repro: `python3.14 p2.py after <N> json`(產生上述原始碼後呼叫 `_fr_check_source`)
```
after json 2000 84KB 2.2s hits=2000 maxrss=160MB
after json 4000 170KB 12.9s hits=4000 maxrss=437MB
after json 8000 342KB 64.5s hits=8000 maxrss=1487MB
before json 4000 170KB 47.3s hits=4000 maxrss=436MB
```

## F4 `--diff` 起點是空樹時,修後直接擋下
severity: minor
blocking: 否
引句:「if _lens_full_sha(repo_root, end, timeout=120) is None:」
file: `scripts/lumos:55631`
- 輸入:`check --diff 4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD`。這是新專案第一次推送時推送閘印出的起點。
- 路徑:兩端都要求解得成提交,空樹不是提交,回 rc 2。
- 壞在哪:修前照查並報出命中,修後拒絕。專案已有 `_range_start_sha` 專門處理這個情形,它的 docstring 寫明其他 `--diff` 指令要收同一個字串。
- 歸因:有證據的修復回歸。
依據: repro: `python3.14 <兩版>/scripts/lumos finding-rules check --repo et --diff 4b825dc…..HEAD`
```
before: a.py:2  fr/path-prefix-startswith …  rc=0
after: 擋下:git 認不得範圍 '4b825dc6…..HEAD' 的 '4b825dc6…'  rc=2
```

## F5 `stats --classes` 的換行被消毒成字面 `\u000a`
severity: minor
blocking: 否
引句:「_fr_out(f"  {cid:<20} {name:<12} {'可機械' if mech else '要判斷'}  建議層:{layer}"」
file: `scripts/lumos:55048`
- 輸入:`finding-rules stats --classes`。
- 路徑:同一次 `_fr_out` 呼叫裡接了 `"\n      既有覆蓋:…"`,`_kill_esc` 把自己的排版換行也跳脫掉。
- 壞在哪:每個有「既有覆蓋」的類別都黏成一行,中間出現 `\u000a`。沒有測試看這個輸出。
- 歸因:有證據的修復回歸。
依據: repro: `python3.14 <兩版>/scripts/lumos finding-rules stats --classes`
```
before: shell-quote … 對照修補根因:escaping
            既有覆蓋:Python:fr/raw-api-has-helper(…)
after:  shell-quote … 對照修補根因:escaping\u000a      既有覆蓋:Python:fr/raw-api-has-helper(…)
```

## F6 被 git 當二進位的 `.py` 不檢查也不列出
severity: minor
blocking: 否
引句:「(照 @@ 計數、去檔頭尾端 TAB、被 git 加引號的檔名給 None);讀不到的檔一律列進「沒檢查」。"""」
file: `scripts/lumos:55623`
- 輸入:`.gitattributes` 寫 `*.py -diff`,改動加入一行 `src.startswith(root)`。
- 路徑:差異只有「Binary files differ」,`segs` 是空的,`if not lines: continue`。
- 壞在哪:印「三條規則都沒有命中」,也沒有「沒檢查」清單,跟 docstring 的宣稱相反。
- 歸因:有證據的原有漏查,兩版輸出相同。
依據: repro: `python3.14 <兩版>/scripts/lumos finding-rules check --repo et --diff HEAD~1..HEAD`
```
before: 三條規則都沒有命中(只看範圍裡改到的行)。 rc=0
after:  三條規則都沒有命中(只看範圍裡改到的行)。 rc=0
```

## F7 帶 BOM 的合法 Python 檔被報成語法錯誤
severity: minor
blocking: 否
引句:「h, sk = _fr_check_source(s.stdout.decode("utf-8", errors="replace"), rel, helpers)」
file: `scripts/lumos:55670`
- 輸入:UTF-8 BOM 開頭的 `.py`,python3.14 執行正常。
- 路徑:用 `utf-8` 解碼保留了 U+FEFF,`ast.parse` 丟 `SyntaxError`。給路徑那條路相同。
- 壞在哪:整支檔不檢查,原因寫「語法錯誤(第 1 行)」。改用 `utf-8-sig` 即可。
- 歸因:有證據的原有漏查,兩版相同。
依據: repro: `python3.14 <兩版>/scripts/lumos finding-rules check bom.py`
```
這幾支沒檢查(1 支):
  bom.py——語法錯誤(第 1 行)
```

## 逐條判定

**manifest 與證據包**
- `_fr_read_head` 的 `open(`(E23e44a927fc6):誤報,用了 `with`。
- 併發類題目:本 repo 判範圍外。
- 資安掃描在證據包標 `not_checked`(off),我沒有另外掃。

**固定席(分組判)**
- `lumos-cli-read`、`lumos-cli-lifecycle`:不影響。修補沒動 search 的濾除,也沒動 re-inject。
- `guard-kill`:不影響,沒動 kill 的結束碼與 JSON 輸出。
- `design-loop`、`bound-tests-gate`:不影響,沒動處置閘與合約測試閘。
- `測試假綠形態`:F3 是一例,新效能測試的夾具避開了最壞路徑。其餘修補案例在修前確實翻紅。
- `pitfalls-code-loop`、`loop-convergence-recording` 與只列名的節點:沒看到修補動到它們的行為;只列名的那些我沒逐篇打開。

**這次新增的殘留**
- 派工鏡頭寫明這段算不出來,我沒有另外翻 `residual-index.json` 與治理帳,標未判定。

## 三問

**① 原問題的修復有何行為證據**
- 在臨時副本跑 `-k finding_rules`:修後 199 過 0 敗。
- 同一批測試配修前的 `scripts/lumos`:167 過 31 敗。
- 翻紅的項目:
  - 空白檔名、`diff.noprefix`、不執行文字轉換程式
  - 英文詞界
  - `--sarif` 網址編碼與 `.` 路徑
  - 沒給檢查對象與空的 `--diff`
  - 消毒、沒抽到的宣告數
  - 分兩步補分隔符
  - 讀不懂的修正紀錄
  - 大函式效能(修前超過 180 秒)
- 這些案例判定已修復。
- 效能只在不同變數名時修好,同名情形沒修完(F3)。

**② 正常、錯誤與相鄰路徑是否仍成立**
- 修補根因分類換成 `_fix_load_record`:本 repo 真實卷證兩版計數完全相同,沒有紀錄被新增拒讀。
- 不成立的相鄰路徑:F1(大檔)、F2(反引號參照)、F4(空樹起點)、F5(`--classes` 排版)。
- 詞界改動後,`decoded`、`hashing`、`symlinked` 這類詞尾不再命中。真實卷證上少掉的多是誤中(`csharp`、`traceback`、`CLAUDECODE`)。漏掉的詞尾有沒有造成實際少算,未判定。

**③ 新發現的案例在修前、修後**

| 發現 | 修前 | 修後 |
|---|---|---|
| F1 | 有檢查,10 行命中 | 整支不查 |
| F2 | 兩條標記都算到 | 靜默少算 |
| F3 | 4000 組 47.3 秒 | 4000 組 12.9 秒,8000 組 64.5 秒 |
| F4 | rc 0 照查 | rc 2 |
| F5 | 正常換行 | 字面 `\u000a` |
| F6、F7 | 同樣漏查 | 同樣漏查 |

我只跑了 `finding_rules` 子集,沒跑全套,所以不主張整體沒有回歸。repo 裡沒有改任何檔;自己那層臨時目錄已用字面指令刪除。

最高等級是 major。
