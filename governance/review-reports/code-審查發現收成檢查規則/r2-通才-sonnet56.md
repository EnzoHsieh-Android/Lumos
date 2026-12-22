severity: major

## F1 收貨紀錄裡加了反引號的機檢標記,現在會被靜默丟掉

severity: major
blocking: 是

引句:「tm = _FR_TAG_RE.search(re.sub(r"`[^`]*`", "", ln))   # 反引號裡是引述寫法的範例,不算標記」

file: `scripts/lumos:54918`

- 輸入:`rN-intake.md` 裡寫 ``機檢:path-boundary `邊界-sonnet#F2` ``,或把類別 id 加反引號。這是 Markdown 裡很自然的寫法。
- 反引號內容在比對前就整段刪掉。標記不算進類別,也不出現在「對不到的明確標記」。
- ``- 機檢:path-boundary `…#F1`,`…#F2` `` 兩個引用全部消失。混寫時只剩沒加反引號的那一個。
- 這違反計劃的約定(對不上的標記由 `stats` 逐筆列出)。同一函式下面的 `r.strip().strip("`")` 原本就是要支援加反引號的引用,現在對它失效。
- 新測試只測「整句標記包在反引號裡」,抓不到這個情形。

歸因:有證據的修復回歸。同一支探針(臨時卷證,F1 與 F2 兩條發現)分別載入兩版 `_fr_collect`,結果如下。

依據: repro: python3.14 probe_tag.py <修前或修後副本>/scripts/lumos
```
修前 '機檢:path-boundary `邊界-sonnet#F2`' tagged=['F2'] bad=[]
修後 '機檢:path-boundary `邊界-sonnet#F2`' tagged=[]     bad=[]
修前 '機檢:`path-boundary` 邊界-sonnet#F2'  tagged=[] bad=['`path-boundary` 邊界-sonnet#F2']
修後 '機檢:`path-boundary` 邊界-sonnet#F2'  tagged=[] bad=[]
修前 '- 機檢:path-boundary `…#F1`,`…#F2`'  tagged=['F1','F2']
修後 '- 機檢:path-boundary `…#F1`,`…#F2`'  tagged=[]
```

## F2 指派與取用改成索引後,同名重複指派仍是平方級,其中一條路徑是這次新增的

severity: minor
blocking: 否

引句:「lst = [x for x in lst if (x[0], x[1]) < (name.lineno, name.col_offset)]」

file: `scripts/lumos:55443`

- 新增的平方級:同一作用域反覆寫 `p = str(root)` 再 `x.startswith(p)`。每次取用都把這個名字的全部指派過濾一遍,16000 組從 0.8 秒變 60.3 秒。
- 沒修到的平方級:同一名字反覆寫 `d = json.loads(…)` 再 `d['k']`。`loads[name]` 每次整串走一遍,`extra=uses` 又讓行號集合按平方長。8000 組(原始碼只有 351KB)要 62 秒、1.56GB。
- `t_finding_rules_check_large_source` 每組都用不同名字(`d{i}`、`p{i}`),兩條路徑都測不到。同樣 8000 組、名字各異時只要 0.6 秒。
- 實際程式很少有單一作用域幾千次同名指派,所以列 minor。

歸因:有證據的修復回歸(`startswith` 那條)。JSON 那條是原有漏查,修後變快但沒根除。

依據: repro: python3.14 perf.py <副本>/scripts/lumos <組數> <pre|json|uniq>(對合成原始碼呼叫 `_fr_check_source` 並計時)
```
pre  16000  修前 0.8s   修後 60.3s
pre   4000  修前 0.2s   修後 2.2s
json  4000  修前 46.6s  修後 16.0s (459MB)
json  8000  修後 62.2s (1559MB)
uniq  4000  修前 35.4s  修後 0.3s
uniq  8000  修後 0.6s
```

## F3 `stats --classes` 把換行印成字面的 \u000a

severity: minor
blocking: 否

引句:「(f"\n      既有覆蓋:{langs}" if langs else ""))」

file: `scripts/lumos:55052`

- `_fr_print_classes` 改走 `_fr_out`,它把整串(含排版用的換行)都跳脫。
- 凡是有「既有覆蓋」的類別,兩行會黏成一行,中間夾 `\u000a`,共 6 行。
- 三份技能文件都叫人用這個指令查類別 id。資訊沒丟,但輸出是壞的。沒有測試看這段文字輸出。

歸因:有證據的修復回歸。

依據: repro: python3.14 <副本>/scripts/lumos finding-rules stats --classes | grep -c u000a
```
修前 0
修後 6
  test-gap  測試缺口  可機械  建議層:測試  對照修補根因:test-gap\u000a      既有覆蓋:lumos:測試防竄改 tq/ 規則與殺傷力配方
```

## F4 `check --diff` 不再接受空樹當起點

severity: minor
blocking: 否

引句:「if _lens_full_sha(repo_root, end, timeout=120) is None:」

file: `scripts/lumos:55632`

- 新專案第一次推送時,推送閘印出的範圍起點是空樹 `4b825dc…`。
- 兩端都要能解成提交,空樹解不成,所以回 rc 2,一支檔都沒檢查。
- 專案已有 `_range_start_sha`,它就是為了讓 `choice-points`、`lint-waive`、`test-guard` 的 `--diff` 收這個字串。起點應改走它。
- 失敗時有明確訊息,而且這個指令只報不擋,所以列 minor。

歸因:有證據的修復回歸。

依據: repro: python3.14 <副本>/scripts/lumos finding-rules check --diff 4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD --repo <一個提交的臨時 repo>
```
修前 a.py:2  fr/path-prefix-startswith … rc=0
修後 擋下:git 認不得範圍 '4b825dc…..HEAD' 的 '4b825dc…' rc=2
```

## F5 詞界改法讓 regexp 與 surrogateescape 不再被分類

severity: minor
blocking: 否

引句:「post = "(?:e?s)?(?![A-Za-z])" if a[-1:].isascii() and a[-1:].isalpha() else ""」

file: `scripts/lumos:54788`

- 樣式裡的 `regex`、`surrogate` 原本也涵蓋 `regexp`、`surrogateescape`。現在後面接任何非複數字母就不中,這兩類的標題掉進「未分類」。
- 新測試只釘了要擋掉的誤中和幾個照中的詞,沒涵蓋這種詞形。
- 附帶兩點,都不是這次造成的:
  - `exit-code` 的 `\brc` 在「回傳rc 1」仍然不中,兩版都是空清單。
  - `_fr_bound` 的說明寫「\b 把中文當非字元」,事實相反:Python 的 `\b` 把中文當字元,所以中英相鄰才沒有詞界。

歸因:有證據的修復回歸(`regexp`、`surrogateescape`)。

依據: repro: python3.14 probe_tag.py <副本>/scripts/lumos(呼叫 `_fr_classify`)
```
修前 regexp 寫錯 ['regex-anchor']        修後 []
修前 surrogateescape 解碼 ['control-char']  修後 []
修前/修後 回傳rc 1 卻沒擋 []
```

## F6 上限降到 10MB 後,本 repo 的測試總檔永遠不檢查

severity: minor
blocking: 否

引句:「_FR_MAX_SRC_BYTES = 10 * 1024 * 1024   # 解析加索引約吃原始碼的 170 倍記憶體」

file: `scripts/lumos:54739`

- `scripts/test_lumos.py` 有 16.3MB。給路徑或用 `--diff` 時都只列「沒檢查」。
- 代碼審前置步驟因此看不到測試總檔的任何改動;這條分支自己的範圍實跑就是如此。
- 這是拿覆蓋換記憶體:修前掃這支要 42 秒、2.45GB,報 886 處。它有明列「沒檢查」,不是靜默。
- 代價應該寫進計劃的天花板段,或讓 `--diff` 模式只解析改到的頂層定義。

歸因:有證據的修復回歸(覆蓋面),屬刻意取捨。

依據: repro: python3.14 <副本>/scripts/lumos finding-rules check <副本>/scripts/test_lumos.py
```
修前 審查常挑的寫法,這裡有 886 處 (42.5s,maxrss 2454847488)
修後 這幾支沒檢查(1 支):…/scripts/test_lumos.py——超過 10MB
```

## 逐條判定

**manifest 與證據包**
- E23e44a927fc6(`_fr_read_head` 的 `open`,r1 manifest 同一題):誤報。它用 `with open(path, "rb")`,有確定關閉。
- lint-new 照派工說明不另報。併發類題目屬範圍外。
- 秘密掃描在證據包裡是 `not_checked`(off)。這代表沒掃,不代表乾淨。

**固定席節點**
- `lumos-cli-read`(search 濾網):不影響,沒改到 search。
- `guard-kill`(rc 優先序、`--json` 一行):不影響,沒改到 kill 路徑。
- `design-loop`(處置閘第五步):不影響,只加了說明文字。
- `bound-tests-gate`:不影響,判定邏輯沒改。
- `lumos-cli-lifecycle`(re-inject):不影響,沒改到注入。
- `測試假綠形態`:新測試多數有前置案例。F2 那支的夾具避開了同名重用,屬於「現場走不到」。
- `pitfalls-code-loop`、`loop-convergence-recording`:不影響閘的行為。新帳 `.finding-rules-log.jsonl` 已列入簿記清單。
- 超出上限只列名的節點:沒有逐篇打開,不下判斷。

**新增殘留**
- 範圍內 `governance/residual-index.json` 沒有變動,治理帳新增行裡沒有 `residual-ask`。因此沒有可逐條回答的殘留,也沒看到換編號重問或第二代理替身。

## 三問

**① 原問題的修復效果**
- 名字各異的大函式效能:修復有兩版證據。4000 組由 35.4 秒降到 0.3 秒,命中數兩版都是 4000。
- 同名重用的效能:沒修完,見 F2。
- 其他修補(textconv、空白檔名、noprefix、沒給目標、輸出消毒):修後 `-k finding_rules` 是 199 過 0 敗。我沒有把新測試拿到修前版本逐支跑,所以這幾項的修復效果未判定。

**② 正常、錯誤與相鄰路徑**
- 真實卷證的 `stats`:兩版抽到的發現數都是 11683,修補根因分類計數逐項相同。改用 `_fix_load_record` 後,521 份修正紀錄全部讀得懂。
- 不成立的相鄰路徑:F1(標記)、F3(類別表輸出)、F4(空樹範圍)、F5(分類)。
- 其餘路徑沒有做兩版對照,未判定。

**③ 新發現在兩版的結果**

| 發現 | 修前 | 修後 |
|---|---|---|
| F1 | 有算進類別 | 靜默丟掉 |
| F2 `startswith` 16000 組 | 0.8 秒 | 60.3 秒 |
| F2 JSON 4000 組 | 46.6 秒 | 16.0 秒 |
| F3 字面 `\u000a` 行數 | 0 | 6 |
| F4 空樹起點 | rc 0 | rc 2 |
| F5 `regexp` 等 | 有分類 | 未分類 |
| F6 測試總檔 | 有檢查 | 不檢查 |

我沒有讀任何 r1 席報告。實驗目錄(我自己那一層)已刪除。最高等級是 major。
