severity: major

## 摘要

我是想把機器資源用光的人,結果是 15 秒上限只罩得住「逾時之前、檔與檔之間」那一小段。計劃筆記的解析、舉證核對、排題這三段完全不看截止時間。單一檔的解析也不能中途打斷。有 4 條可重現、會超過 15 秒很多的路徑。

機器當時負載約 20,以下絕對秒數偏高。判成長要看同一表裡的兩個長度。基準:空計劃的 `spec-origin` 約 2 秒,行程底噪約 485MB。

### F1 C# 斷言正則在長空白後平方級回溯,15 秒預算罩不住
severity: major
blocking: yes
引句:「(?:<[^()\n]{0,200}>)?\s*\(|\.\s*Should\s*\(\s*\)\s*\.\s*(\w+)」
依據: repro: 見下方輸出,為 `_SO_CS_CALL_RE` 在 C# 測試方法本體上的實跑

- 輸入:一個 C# 測試檔,方法本體是 `Assert.Equal` 後面接 N 個空行,再接 `}`。檔案約 100KB,在 10 萬行上限內。
- `\s*(?:<…>)?\s*\(` 這段是兩個相鄰的 `\s*` 夾一個可選群組。後面不是 `(` 時,N 個空白有 N 種切法,每種都試一次,成本是 N 的平方。
- `_so_file_tests` 對單一檔沒有截止檢查。`_so_late` 只在檔與檔之間看,所以 15 秒對這個檔無效。
- `.Should().X` 與 `.ShouldX` 兩個分支有同樣形狀。

整趟 `spec-origin` 的實測(`python3.14 scripts/lumos --vault … spec-origin P_計劃`):

```
空行數   秒數    (基準 2.0s)
0        2.0
25000    4.0
50000    10.5
99980    37.3
```

正則單獨跑,空白換成空格:

```
n=5000 0.07s / 10000 0.22s / 20000 1.09s   (每加倍約 ×4-5)
n=50000(換行) 6.76s / 100000 28.73s
```

- `spec-gate` 與 `spec-trace` 也走同一段(`_so_report`、`_so_claims_report`),所以規格閘會被同一個輸入拖住。
- 改動前版本若是同樣的檔,`_so_scan_old` 再跑一次(`_so_file_tests` 也會對舊版本跑)。
- 修法方向:把兩個 `\s*` 合成一個,例如 `\s*(?:<…>\s*)?\(`;並在 `_so_file_tests` 與 `_so_cs_statements` 的迴圈裡看截止時間。

### F2 〈需求原話〉標頭正則在 4000 字內平方級,每行約 0.2-0.3 秒,且不看截止時間
severity: major
blocking: yes
引句:「_SO_MAX_LINE = 4000           # 原話那一行、舉證的依據格最多幾個字;更長的不可能是正常寫法」
依據: repro: 計劃寫 M 行 `- [Q1] x` 加 3950 個空格再加 `z`,跑 `lumos spec-origin P_計劃`

- 程式註解說「夾一大段空白會讓比對變成平方級」,所以加了 4000 字的長度上限。但上限本身仍是平方級的起點。
- `_SO_QHEAD_RE` 的 `\s+(\S.*?)\s+(\d{4}-…)` 在無法匹配時,對一行 4000 字的空白約 0.18 秒(單獨量測)。
- 沒有每行總量上限。M 行就是 M 倍,而這一段(`_so_quotes`)完全沒有截止檢查。

整趟實測:

```
M 行    計劃大小   spec-origin
50      198 KB     20.1s
200     792 KB     57.3s
```

`spec-trace` 與 `spec-gate --no-run` 對 M=50 的計劃:

```
              含這段    空計劃
spec-trace    14.7s     2.7s
spec-gate     16.6s     4.1s
```

也就是規格閘與 spec-trace 在這種計劃上各多 12 秒。

### F3 測試檔裡共用的長字串常數,每支引用它的測試都完整展開一份,記憶體與時間隨「測試數 × 常數長度」成長
severity: major
blocking: yes
引句:「val = (raw if nm in local else outer)[x:y]」
依據: repro: Kotlin 測試檔頂層 `val BIG = "<19000 字的 w0 w1 w2 …>"`,N 支測試各 `assertEquals(BIG, f())`,跑 `lumos spec-origin P_計劃`

- 位置:`_so_one_test` 的識別字追值那一段。每個引用 `BIG` 的斷言都重切一份 19KB 原文,又重新斷詞(`_so_expr_values(val)`),把整串 token 放進該斷言的 `vals`,再加一份 `key` 副本。
- 常數的 token 沒有依名稱快取;一個常數被引用 N 次就是 N 份。

實測(子程序最高常駐記憶體,基準 485MB):

```
測試數   檔案大小   秒數    記憶體
250      34 KB      7.5     619 MB
500      50 KB      11.4    749 MB
1000     82 KB      28.1    1182 MB
4000     277 KB     >90 被我停掉   1613 MB 且仍在長
```

約每支測試多吃 0.5-0.7MB。一個 5MB 的檔內有 20000 支測試時,記憶體會到十幾 GB。這種「共用常數被多個斷言引用」本來就是測試的常見寫法,常數只要長一點就中。

### F4 舉證核對:每一列舉證都對整份原話重做空白去除與斷詞,另有「條款 × 預期值列」的平方比對,全部沒有截止檢查
severity: major
blocking: yes
引句:「hit = [r for r in rows if r["clause"] == m.group(1) and (m.group(2) in r["input"] or m.group(2) in r["body"])]」
依據: repro: 見下方兩組數字,第一組跑 `lumos spec-origin`,第二組在行程內呼叫 `_so_claims`

- 子問題 a:`_so_basis_atoms` → `_so_find_span` 每次先把整份引用的原話逐字元建位置表,`_so_span_atoms` 又整份斷詞一次。成本是「舉證列數 × 原話長度」。舉證列都引同一筆 200KB 的原話,計劃整份才 433KB:

```
舉證列數   計劃大小   spec-origin
500        433 KB     61.4s
1000       491 KB     >90s 被我停掉
```

- 子問題 b:`S3「片段」` 形式的對象在 `_so_claim_target` 裡對所有預期值列掃一遍,成本是「舉證列 × 預期值列」。N 條款、N 預期值列、N 條 `S{i}「x{i}」` 舉證:

```
N       計劃大小    _so_claims 秒數
2000    206 KB      0.58
4000    420 KB      1.66
8000    848 KB      9.13
16000   1746 KB     36.22   (每加倍約 ×4-5)
```

這兩個都發生在 `_so_claims_report`,所以 `spec-trace` 與規格閘的那一行也一起受影響。

### F5 每條「原本就這樣」舉證各開兩個 git 子程序,沒有截止、也沒有上限
severity: major
blocking: no
引句:「got = _nodehome_cat_blobs_capped(rr, [f"{base}:{path}"], _TG_MAX_BYTES)」
依據: repro: 計劃 100 列 `| S{i} | 原本就這樣 | `app/Menu.kt`「val a{i}」 |`,跑 `lumos spec-origin P_計劃`

- `_so_old_reader` 的 `read` 對每一列各呼叫一次 `_nodehome_cat_blobs_capped`,內部先問大小再讀內容,是兩個 `git cat-file` 子程序,也沒有傳 `deadline`。
- 同一支檔被不同列引用時也不快取。
- 實測:100 列、計劃只有 12KB,花 50.8 秒(負載高,絕對值偏大;200 列時我的腳本被外層看門狗停掉,未取得數字)。
- 子程序本身有 timeout(`subprocess.run` 會在逾時、Ctrl-C 時殺掉子程序),所以沒有殘留程序;問題只在總量。
- 修法方向:同一支路徑只讀一次並快取、合併成一次批次讀取,並接上截止時間。

### F6 `_so_scan_old` 與 `_lens_git` 的 timeout 與 15 秒預算不連動
severity: minor
blocking: no
引句:「d = _lens_git(rr, "diff", "--name-status", "-M", "-z", "--no-ext-diff", base, "--", binary=True)」
依據: file: `scripts/lumos:19484`

- `_so_changed` 的兩個 git 呼叫沿用 `_lens_git` 預設的 20 秒,不是剩餘預算。最壞兩個各 20 秒,加上 `_lens_default_base` 的呼叫,光 git 就超過 15 秒。
- 這點我沒有造出會真的卡 20 秒的 repo,所以標 ⚠ 未重現。證據包 Eb1e4d76b6e2e 指到同一段。

### F7 中文片段查詢對整份原話做子字串搜尋,每個值一次
severity: minor
blocking: no
引句:「        return v in self._cjk」
依據: repro: 在行程內對 `_SoSource` 加 25000 與 100000 個中文原子後各查 5000 次

```
來源原子數   5000 次查詢
25000        0.92s
100000       4.22s
```

- 成本約等於「測試裡不同的中文字串數 × 原話總長」。五萬個不同中文字串配 1MB 原話約 40 秒。
- 這段在 `_so_judge`,沒有截止檢查。實務上要原話很大才明顯,所以只列 minor。

## 逐條回答鏡頭

1. **沒收掉的把手:** 沒有找到。git 都經 `subprocess.run`(逾時與 Ctrl-C 都會殺子程序)。寫回走既有的 `_write_bytes_atomic` 與 `_vault_write_lock`。問題不在殘留,在跑太久與吃太多記憶體。
2. **15 秒罩得住嗎:** 罩不住。`_so_deadline` 只在 `_so_scan_old`/`_so_scan` 的檔與檔之間檢查。`_so_quotes`、`_so_claims`、`_so_judge`、`_so_items`、以及單一檔的 `_so_file_tests` 都不看。F1 到 F5 就是造出來的輸入。
3. **記憶體:** F3(共用常數的重複展開)。另外 `_so_scan_old` 一次把所有舊檔(上限 2 億位元組)讀進記憶體,再逐檔斷詞;我用 6 個各約 4.9MB 的 json 試,多吃約 90MB、3.4 秒,在可接受範圍。
4. **規格閘與 spec-trace 的代價:** 有那兩節的計劃,兩者都會跑整份 `_so_claims_report`。正常大小的計劃影響不大(2 萬支測試的 1.6MB 單檔測試約 7 秒,200 個檔共 100 支測試也只有約 7 秒)。但 F2、F4 的輸入會讓兩者各慢 12 秒以上,而且規格閘是判門阻擋的一環。沒有那兩節的計劃只多一次 `_plan_effective_day`,首次進 git 的日期有程序內快取,不重複花錢。
5. **回溯正則逐一量過:** 平方級的只有 `_SO_CS_CALL_RE`(F1)與 `_SO_QHEAD_RE`(F2)。其餘我各餵最壞輸入、量兩個以上長度,都是線性:`_SO_TOK_RE`、`_SO_QUOTED_RE`、`_SO_DECL_RE`、`_SO_IDENT_RE`、`_SO_KT_NAME_RE`、`_SO_KT_TMPL_RE`、`_SO_CONST_RE`、`_SO_CS_ATTR_PAT`、`_SO_BASIS_RE` 與 `_SO_BASIS_END_RE`、`_SO_TESTISH_RE`。

## 固定席

派工詞尾端沒有附固定席節點(鏡頭計算超時),所以沒有可逐條回答的筆記。

最高等級:major(F1、F2、F3、F4 皆可重現且為阻擋級)。

我已照規定刪掉自己的實驗目錄 `/tmp/lumos-seat-work/code-標明細節是誰說的/資源-sonnet`。
