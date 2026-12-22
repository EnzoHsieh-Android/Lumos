severity: major

三條 major,都是這次修補帶進來的回歸或靜默漏算,兩版我都實跑比對過。另有三條 minor。

## F1 `--diff` 起點是空樹時被擋下

severity: major
blocking: 是

引句:「if _lens_full_sha(repo_root, end, timeout=120) is None:」

file: `scripts/lumos:55630`

- 輸入是 `check --diff 4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD`,也就是新專案第一次推送時的範圍起點。
- 新增的兩端檢查用 `^{commit}` 解析,空樹不是提交,所以回 None,指令以 rc 2 擋下,一支檔都沒查。
- 修前版本直接把範圍交給 `git diff`,同一輸入照查並列出命中。
- 同一支程式已有 `_range_start_sha`,註解寫明 choice-points、lint-waive、test-guard 的 `--diff` 要收這個字串。這裡沒用它。
- 歸因:有證據的修復回歸。兩版對同一個臨時 repo 跑同一條指令:修前 rc 0、1 處命中;修後 rc 2。

依據: repro: `python3.14 <副本>/scripts/lumos finding-rules check --diff 4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD --repo <臨時 repo>`
```
-- before
審查常挑的寫法,這裡有 1 處(只報不擋,誤報由讀的人判):
  a.py:2  fr/path-prefix-startswith  …
rc=0
-- after
擋下:git 認不得範圍 '4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD' 的 '4b825dc642cb6eb9a060e54bf8d69288fbee4904'
rc=2
```

## F2 參照加了反引號的機檢標記被靜默丟掉

severity: major
blocking: 是

引句:「tm = _FR_TAG_RE.search(re.sub(r"`[^`]*`", "", ln))」

file: `scripts/lumos:54918`

- 本意是略過整段引述的範例,實際上把行內所有反引號內容先刪掉,再比對標記。
- `機檢:path-boundary `邊界-sonnet#F1``:參照被刪掉,整行不算標記。
- `機檢:dup-impl 邊界-sonnet#F1, `邊界-sonnet#F2``:F2 消失。
- `機檢:`time-tz` 邊界-sonnet#F2`:修前會列進「對不到的標記」,修後完全沒有提示。
- 以上三種都不進 `bad`,使用者看不出標記沒被算進類別與候選。計劃的 S2 要求對不到的標記逐筆列出。
- 下面幾行仍有 `r.strip().strip("`")`,表示帶反引號的參照原本是支援的寫法。
- 歸因:有證據的修復回歸。同一份 intake 對兩版各跑一次 `_fr_collect`。

依據: repro: 對含上述三行的臨時卷證呼叫 `_fr_collect`
```
-- before
[('F1', ['dup-impl', 'path-boundary']), ('F2', ['dup-impl'])]
[{'where': '…/r1-intake.md:3', 'tag': '`time-tz` 邊界-sonnet#F2', 'why': '類別不在類別表裡'}]
-- after
[('F1', ['dup-impl']), ('F2', None)]
[]
```

## F3 `stats --classes` 把換行印成字面的 `\u000a`

severity: minor
blocking: 否

引句:「+ (f"\n      既有覆蓋:{langs}" if langs else ""))」

file: `scripts/lumos:55052`

- 整行改經 `_fr_out`,它用 `hidden=True, wide=True` 消毒,程式自己放的換行也被跳脫了。
- 有「既有覆蓋」的每一類都擠成一行。技能文件叫人用這個指令查類別 id。
- 現有測試沒看文字輸出,所以照綠。
- 歸因:有證據的修復回歸。兩版跑同一指令,修前 36 行,修後 30 行。

依據: repro: `python3.14 <副本>/scripts/lumos finding-rules stats --classes`
```
test-gap             測試缺口         可機械  建議層:測試  對照修補根因:test-gap\u000a      既有覆蓋:lumos:測試防竄改 tq/ 規則與殺傷力配方
```

## F4 同名變數反覆指派時,check 仍是平方時間

severity: minor
blocking: 否

引句:「for n in idx["loads"].get(name, ()):」

file: `scripts/lumos:55515`

- 一個函式裡反覆寫 `d = json.loads(x)` 再 `d['k']`:每次呼叫都走訪 `d` 的全部讀取點,並把之後的行號全塞進該筆命中的 `lines`。
- 6000 組(198KB)要 29 秒,12000 組(396KB)要 159 秒,遠小於 10MB 上限。
- `_fr_assigned_value` 對同名指派清單也是每次整份過濾,12000 組要 19 秒。
- 新測試 `t_finding_rules_check_large_source` 每組用不同名字 `d{i}`、`p{i}`,測不到這個形狀。
- 這種寫法在真實原始碼很少見,所以列 minor。
- 歸因:有證據的原有漏查。3000 組時修前 19.2 秒、修後 5.0 秒;修補有改善,但沒消掉平方成長。

依據: repro: 對上述合成原始碼呼叫 `_fr_check_source` 計時
```
json same name 6000 198022 29.1
startswith same name 12000 456016 19.3
json same name 12000 396022 158.6
```

## F5 「沒抽到」的行數把同一條發現裡的第二個宣告也算進去

severity: minor
blocking: 否

引句:「stats["missed"] = stats.get("missed", 0) + max(0, len(sev) - 1 - got)」

file: `scripts/lumos:54893`

- 一條編號標題底下有兩行宣告(例如佐證段又寫一行)時,第二行被算進 missed。
- 輸出文字卻說這些行「沒掛在編號標題底下」。
- 真實卷證裡這種有 21 行,總數 14243,影響很小。
- 歸因:未判定。這個計數是新功能,修前沒有對照值。

依據: repro: 一份只有 `## F1` 底下兩行宣告的報告,呼叫 `_fr_findings(root, c)`
```
1 {'missed': 1}
```

## 逐條判定

**manifest / 證據包**
- E23e44a927fc6(`scripts/lumos:54837`,open 是否確定關閉):誤報。`_fr_read_head` 用 `with open` 讀檔。
- 併發類題目:依派工範圍判範圍外。
- 證據包標秘密掃描「off、沒檢查」,我也沒有另外掃。

**固定席筆記**(以下是依 diff 範圍判斷,沒有逐篇打開全文)
- lumos-cli-read(search 預設排除 superseded):不影響,修補沒碰 search。
- guard-kill(結束碼優先序、JSON 純度):不影響,沒碰 guard kill。
- pitfalls-code-loop:不影響,修補只改 finding-rules 段與放行檔。
- design-loop(處置閘第五步):不影響,沒碰處置閘。`_fix_load_record` 是唯讀沿用。
- bound-tests-gate:不影響,沒碰 code-loop check。
- lumos-cli-lifecycle(re-inject 保留使用者內容):不影響,沒碰注入。
- 測試假綠形態(翻紅釘要配前置斷言):合約本身不受影響。新測試多數在修前版本確實翻紅,見下面的三問。
- loop-convergence-recording 與其餘只列名的節點:沒有打開,未逐篇判定。

**殘留**
- `governance/residual-index.json` 在工作目錄不存在,範圍內也沒有它的差異。
- `docs/.governance-log.jsonl` 新增 33 行,`grep -c residual` 是 0。所以我沒看到新增的殘留問答,也就沒有換編號、改字重問或第二代理要核對。

**角色卡**:派工詞沒附卡,略過。

## 三問

**① 原問題的修復效果有何行為證據?**

我把修後的測試檔放到修前版本跑 `-k finding_rules`:修前 167 過、31 紅;修後版本 199 過、0 紅。修前翻紅、修後通過的案例如下:

| 案例 | 修前 | 修後 |
|---|---|---|
| 空白檔名、`diff.noprefix` | 漏查,卻回報沒有命中 | 照查 |
| textconv | 會執行設定裡的外部程式 | 不執行 |
| 沒給檢查對象、`--diff` 是空字串 | 印沒有命中 | rc 2 |
| `--sarif .` | 崩潰 | 提醒寫不進 |
| 理由裡的換行與 ESC | 原樣印出 | 跳脫 |
| 分兩步補分隔符 | 誤報 | 不報 |
| 英文詞界(Traceback、shape、outcome 等) | 誤分類 | 不分類 |
| 大函式 | 超過 180 秒 | 約 1 秒 |

另外兩項:
- 詞界修正在真實卷證上比對了 11683 條,掉出分類的詞(shape、traceback、shard、csharp、CLAUDECODE 等)抽看幾乎都是原本的誤判。
- 少數像 `TimeoutExpired`、`surrogateescape`、`rebased`、`decoded`、`hashing` 的詞形,現在也不再命中。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**

不全成立:
- F1:空樹範圍從可用變成被擋。
- F2:帶反引號的標記從可用變成靜默丟失。
- F3:類別表的文字輸出壞了。

有兩版對照、結果一致的只有修補根因分類:真實卷證上兩版的計數完全相同,換用 `_fix_load_record` 沒讓現有紀錄掉出去。其餘沒有做兩版對照的路徑(三點範圍、SARIF 一般路徑、decide 寫帳等),只有修後測試通過,判未判定。

**③ 新發現的案例在修前、修後各是什麼結果?**

| 發現 | 修前 | 修後 |
|---|---|---|
| F1 | rc 0、1 處命中 | rc 2 |
| F2 | F1、F2 有算進,壞標記有列出 | 漏算且沒提示 |
| F3 | 換行正常 | 印出字面 `\u000a` |
| F4(3000 組) | 19.2 秒 | 5.0 秒 |
| F5 | 沒有這個計數 | 多算 |

我自己的臨時目錄已刪除,repo 裡沒有改任何檔。最高等級是 major。
