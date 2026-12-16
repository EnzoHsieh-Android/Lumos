severity: major

## 發現

### F1 單一測試的值很多時,`_so_judge` 的截止檢查擋不住,整趟遠超 15 秒
severity: major
blocking: no
引句:「if _so_late(deadline):」
依據: file: `scripts/lumos:19826`
- **輸入**:一支新增測試含 450,000 個互不相同的寫死數字,測試檔 4.5MB,低於 5MB 上限。測試輸入另有 200 個不同的數字。
- **走到哪**:`_so_judge` 只在「每個 occ(一支測試)」的外層迴圈檢查截止時間。內層 `for kind, v, lit in dict.fromkeys(o["vals"])` 完全不看時間。每個值要過 `_so_one_step(v, nums)`,最多 400 個 Decimal 加減。
- **CJK 變體**:同一迴圈裡,每個中文值都要對 `_cjk` 字串做子字串搜尋(`in`)。檔裡 2MB 舊中文字串加 9 萬個新中文值,整趟 45 秒。
- **錯在哪**:計劃〈預期值表〉S8 與 `_SO_BUDGET` 都承諾「15 秒、20 秒內做完」。規格閘、spec-origin 與 `--answer` 都會被拖住。
- 歸因:有證據的原有漏查。修補沒碰這個迴圈的時間行為,修前修後同為 45 秒以上。

重現(貼上的是 `r1.py` 的 F1 段,截止設 1 秒):
```
F1 截止 1 秒,實際跑 16.7 秒
```
整趟指令(`python3.14 scripts/lumos --vault <v> spec-origin P_計劃`):

| 輸入 | 修前 | 修後 |
|---|---|---|
| 一支測試 450,000 個數字,200 個輸入 | 48.4 秒 | 49.1 秒 |
| 一支測試 9 萬個中文值,舊檔 2MB 中文 | 45.0 秒 | 45.5 秒 |

最小修法:在內層迴圈每 N 個值呼叫一次 `_so_late(deadline)`,超時就把這個 occ 算進 skipped。

### F2 `_so_decls` 在沒有分號的長行上仍是行內平方級,而且宣告解析在截止檢查之前
severity: major
blocking: no
引句:「if m.group(1) not in out and not re.search(r"\b(?!(?:listOf|setOf|mapOf|arrayOf|to)\b)\w+\s*\(", stripped[m.end():e]):」
依據: file: `scripts/lumos:19511`
- **輸入**:Kotlin 測試檔,每行約 1.9 萬字,低於單行 2 萬字的上限。一行放 1100 個 `val aN = 1 ` 宣告,中間沒有 `;`。130 行,全檔 2.3MB。
- **走到哪**:修補把 `;` 的搜尋限在同一行內,這點有效。但對每個宣告,`stripped[m.end():e]` 仍會切出「從這個宣告到行尾」的整段,並整段 `re.search`。一行 L 個宣告就是 O(L²)。
- **為什麼擋不住**:`_so_file_tests` 呼叫 `_so_decls(shared…)` 在 `for fn in fns.values(): if _so_late(deadline)` 之前。截止時間管不到它。
- **錯在哪**:1.9MB、100 行時整趟 40.9 秒。每行約 0.43 秒,所以 5MB 約 110 秒。規格閘會卡到整個跑完。
- 歸因:有證據的原有漏查。「修補要解的案例」已確認修好:10 萬個宣告、1.5MB、無分號,修前 `_so_decls` 1.94 秒,修後 0.11 秒。這個「行內再平方」是修補沒覆蓋到的殘留,修前修後同為慢(380KB 檔 10.2 秒對 10.9 秒)。
- 附註:輸入不是合法 Kotlin。但這支指令本來就會對任何 `.kt` 剖析,而且路徑不看截止時間。

重現(`r1.py` 的 F2 段,截止設 1 秒):
```
最長一行 18690 字,全檔 2308 KB
F2 截止 1 秒,實際跑 40.8 秒
```
整趟(CLI,`spec-origin`):
```
declflood lines=40 (760KB)  [new] 18.4s   [old] 20.7s
declflood lines=100 (1900KB) [new] 40.9s
```
最小修法:切片長度設上限(例如 200 字),或只搜到下一個宣告的起點。另外把 `_so_decls` 與 `_so_file_tests` 前段的截止檢查補上。

### F3 改動前的舊檔整批同時留在記憶體,尖峰約 4 倍內容量
severity: minor
blocking: no
引句:「blobs = _nodehome_cat_blobs_capped(rr, [f"{base}:{p}" for p in olds], _TG_MAX_BYTES, max_total_bytes=_TG_MAX_TOTAL, deadline=deadline)」
依據: file: `scripts/lumos:19753`
- **輸入**:24 支各 4.8MB 的改動檔(`.kt`),共 115MB 舊內容。
- **結果**:`--json` 之外的整趟尖峰 RSS 968MB,空跑基準約 460MB,多出約 500MB。
- **走到哪**:`_nodehome_cat_blobs` 先把 git 的整批 stdout 收進記憶體,再切一份給 `res`。上限 `_TG_MAX_TOTAL` 是 2 億位元組,所以尖峰可到約 1.3GB。
- 歸因:有證據的原有漏查。同一輸入修前 861MB,修後 968MB。
- **補充**:舉證的 `_SoText` 快取每個不同路徑一份(token 清單、位置陣列)。20 個不同的 4.8MB 舊檔,修後 947MB、修前 1528MB。這不是新增的問題。

## 逐項回答(資源鏡頭 1 到 5)

1. **子程序與把手**:`_lens_git` 與 `_nodehome_cat_blobs` 都走 `subprocess.run`,逾時或 Ctrl-C 會殺子程序。`_retro_read_bytes` 的 fd 在 `finally` 關閉。FIFO 與符號連結檔回 None,不卡住。沒找到殘留。
2. **15 秒上限**:每個計劃列、每支測試函式、每個檔之間都有檢查,上限大致有效。罩不住的有三處:
   - 單一 occ 的值迴圈(F1)。
   - `_so_file_tests` 前段的宣告解析(F2)。
   - 單檔解析中途不看時間。例如 4.8MB 單檔解析約 4 到 8 秒,整趟會超過約一個檔的時間。
   - 一個正常 4.7MB 檔的整趟實測 16 到 19 秒,不算超標。
3. **記憶體**:見 F3。單檔 4.9MB 的新測試檔解析尖峰約 360 到 420MB。
4. **對規格閘與 spec-trace 的拖慢**:
   - 一般 repo、計劃有這兩節時:spec-gate `--no-run` 2.17 秒對 1.61 秒,多約 0.5 秒。
   - spec-trace 1.35 秒,與無節計劃的 1.32 秒相同。
   - 40,000 個未追蹤檔也只多約 0.6 秒。
   - 計劃 1.8MB、2 萬條款加 2 萬表列時,spec-origin 5.1 秒,`--answer` 12 秒。
5. **回溯危險的正則**:共 36 條,各餵最壞輸入,長度 2 萬、4 萬、8 萬,每次長度加倍,秒數約加倍,全部線性,沒有超線性成長:

   | 正則 | 最壞輸入 | 8 萬長度 |
   |---|---|---|
   | `_SO_TOK_RE`(含新的 `++`、符號段前後看) | `1,`、`.5`、`-5`、`-.` 重複 | 0.01 至 0.3 秒 |
   | `_SO_MAYBE_LIST_RE` | `123,456,`×n 再接 `7` | 0.008 秒 |
   | 指數守衛 `[eE][+-]?0*[0-9]{4}` | `e0…0x`、`e00`×n | 0.006 秒 |
   | `_SO_ZH_TAIL_RE` | `萬`×n | 0.000 秒 |
   | `_SO_KT_AS_RE` | `` .`as`x ``×n | 0.004 秒 |
   | `_SO_DECL_RE` | `val a:`+150 字 ×n | 0.09 秒 |
   | `_SO_CS_CALL_RE` | `Assert.Equal<`×n | 0.13 秒 |
   | `_SO_ODD_RE` | `checkA<`×n | 0.11 秒 |

   其餘 27 條(`_SO_CONST_RE`、`_SO_IDENT_RE`、`_SO_ROW_RE`、`_SO_NAMED_RE`、`_SO_KT_NAME_RE`、`_SO_KT_TMPL_RE`、`_SO_ESC_RE`、`_SO_BASIS`、`_SO_QHEAD_RE` 等)同樣線性。慢的是上面 F2 說的「切片再搜尋」,不是正則本身。

## 三問

1. **原本的問題修好了嗎**:`_so_decls` 無分號的長檔平方級已修好。10 萬宣告 1.5MB 從 1.94 秒降到 0.11 秒。其餘 token 正則的修補經 15 種最壞輸入跑過,維持線性。F2 的行內殘留沒修到。
2. **修補處的正常、錯誤與相鄰呼叫路徑還成立嗎**:`_so_read_worktree` 改走 `_retro_read_bytes` 後,6MB 超限檔會多讀 5MB,40 檔共 0.037 秒,與修前 0.000 秒差距可忽略。FIFO 與符號連結仍回 None。`--answer` 的新擋下判斷與寫回路徑在 1.8MB 計劃上 12 秒,正常。
3. **新發現的同一個案例在修前與修後各是什麼結果**:F1 修前 48.4 秒、修後 49.1 秒。F2 在 760KB 檔,修前 20.7 秒、修後 18.4 秒。F3 修前 861MB、修後 968MB。三項都是原有漏查,不是修補造成。

## 固定席

- `lumos-cli-read.md`:search 與 supersede 的濾網與這份改動無關,不受影響。
- `guard-kill.md`:guard kill 的回傳碼優先序與 JSON 純度不受影響。
- `pitfalls-code-loop.md`:不受影響。
- `bound-tests-gate.md`:不受影響。這份改動沒動綁定測試閘本身。
- `lumos-cli-lifecycle.md`:re-inject 的 sentinel 保留不受影響。
- `測試假綠形態.md`:不受影響。F1 與 F2 都沒有現成測試抓得到,`t_spec_origin_large_input` 與 `t_spec_origin_time_budget` 都沒蓋到單一測試很多值、也沒蓋到無分號的長行宣告。
- `design-loop.md`:不受影響。
- `loop-convergence-recording.md`:不受影響。

最高等級:major(F1、F2,皆為原有漏查,不阻擋)。實驗目錄 `/tmp/lumos-seat-work/code-標明細節是誰說的/資源-sonnet` 已刪除。
