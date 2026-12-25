severity: major

## F1 開頭是 `!` 的條件整句被當成反面,改預期值看不到,測試還把它寫成預期
severity: major
blocking: 是(該列的沒列,違反 S6)
引句:「("#expect(!a == b)", "#expect(!a == c)", ""),」
依據: repro: `python3.14 -B -c`,載入 `scripts/lumos` 後呼叫 `_tg_sw_split` 與 `_tg_sw_expected_changed`
```
#expect(!ready == false) -> #expect(!ready == true) ('bool', 'ready==false', '', 'false') ('bool', 'ready==true', '', 'false') False
#expect(!a == b) -> #expect(!a == c) ('bool', 'a==b', '', 'false') ('bool', 'a==c', '', 'false') False
#expect(!(a && b)) -> #expect(!a && b) ('bool', 'a&&b', '', 'false') ('bool', 'a&&b', '', 'false') False
```
- 走到哪:file: `scripts/lumos:77104` 的 `if x.startswith("!")`,把後面整串當成被否定的內容。
- 壞在哪:
  - Swift 的 `!a == b` 是 `(!a) == b`。函式上方的註解也寫「! 只管 a,不拆」,但下面這個分支照樣整句取反。
  - 上面三組我另外用暫存 repo 跑過 `test-guard`,都是「作弊候選 0 條」。
  - 第一組是把預期的布林值直接翻面。第三組是把條件改弱。
- 測試照抄了現行輸出:第二組被寫成「不列」。實驗上把判法改成只在沒有比較、`&&`、`||` 時取反,`t_tq_guard_sw_forms_expected` 就翻紅,訊息是 `'#expect(!a == c)', '要', '不列', '得', ['expected-changed']`。
- 怎麼改:`!` 後面還有頂層比較或邏輯運算子時不整句取反,並把該列預期改成 `expected-changed`。

## F2 函式裡任何位置有等待呼叫,只在 catch 裡的斷言就不列
severity: major
blocking: 是(該列的沒列,違反 S9 與預期值表)
引句:「(f"wait(for: [e], timeout: 1); do {{ {G} }} catch {{ {A} }}", ""),」
依據: repro: 同上的載入方式,比較 `_tg_sw_catch_no_fail` 在有無前置 `wait` 時的結果
```
True False
```
- 輸入:`wait(for: [z], timeout: 1)` 之後接 `do { try f() } catch { XCTAssertEqual(e, x) }`。
- 走到哪:file: `scripts/lumos:77546` 的 `and not waits`。`waits` 是整支函式裡的等待,不分前後,也不看 `do` 裡有沒有 `fulfill`。
- 壞在哪:`f()` 沒丟例外時,catch 裡的斷言不跑,前面那個不相干的等待照過,測試照綠。計劃只放過「`do` 裡有 `fulfill()` 而後面在等它」。
- 測試照抄:表格列與 `_tg_sw_catch_no_fail` 對照列 `('wait(timeout: 1)\ndo {...` 都把它寫成不列。拿掉 `not waits` 後,`forms_blocks` 與 `forms_rules` 翻紅。
- 怎麼改:等待只在 catch 之後、且 `do` 裡有 `fulfill` 時才豁免(上一個分支已經在做),並改這兩處預期。

## F3 Swift 檔配不平時要列 `tq/unparsable`,沒有任何 Swift 測試守
severity: major
blocking: 是(可以具體改壞而測試照綠,且守的是不默默放過)
引句:「("S2 正規式字面值裡的括號", "import Testing\nlet r = /a{2}\\(/\nlet d = a / b\n@Test func a() { #expect(q) }\n", ["a()"]),」
依據: repro: 改 file: `scripts/lumos:76763` 後跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_tq_guard_sw`
```
改成:return [] if spec["lang"] == "swift" else [_tg_cand("tq/unparsable", ...)]
417 passed, 0 failed
同一輸入(新版少一個右大括號):
  改壞版:作弊候選 0 條
  原版:  Tests/ATests.swift:0 [tq/unparsable] 這支檔的內容判讀不了,沒有比對
```
- 這次跑的是 F3、F4、F5 三處一起改壞,三處各自獨立,整組仍全綠。
- 計劃〈實務隱患〉寫明認錯正規式時「會列 `tq/unparsable`,不會默默放過」。Swift 的剝字串是這次新寫的,最可能走到這條路。
- 怎麼改:加一列配不平的 `.swift`,預期 `{"tq/unparsable": 1}`。

## F4 S12 的「訊息是 Swift 的字樣」只查字典,沒查候選實際印出的訊息
severity: major
blocking: 是(驗收條款可改壞而測試照綠)
引句:「need = {"tq/not-run", "tq/catch-no-fail", "tq/conditional-assert", "tq/data-row-removed", "tq/snapshot-changed"}」
依據: repro: 改 file: `scripts/lumos:74353`,讓 Swift 的 not-run、catch-no-fail、conditional-assert 不套語言覆寫,再跑 `-k t_tq_guard_sw`
```
417 passed, 0 failed
改壞版實際訊息:
[tq/conditional-assert] 斷言全部寫在條件或回呼裡(if、?.let、onSuccess/onFailure、collect 這類區塊)...
```
- 壞掉時 Swift 使用者會看到 Kotlin 的 `?.let`、`assertNotNull`。
- 對照:`data-row-removed` 與 `snapshot-changed` 有測試查訊息,快照那條改壞會紅。
- 怎麼改:對這三條各造一個 Swift 候選,斷言 `message` 等於 `_TG_SW_WHY` 的那句開頭。

## F5 「各用自己的額度」只測了一個方向
severity: minor
blocking: 否(改壞後會列 `tq/too-large`,不是默默放過)
引句:「check("S1 Swift 把額度用完:Kotlin 與 C# 照樣比到", ("tq/expected-changed", _TQG_T) in rules and ("tq/expected-changed", _TQG_CS) in rules, rules)」
依據: file: `scripts/lumos:74455`
- 把這次讀取改成 `max_total=_TG_MAX_TOTAL - sum(len(v) for v in text.values())`,也就是扣掉前面 Kotlin 已讀的量,整組照綠。
- Swift 本來就排在最後讀,所以現有案例分不出共用與不共用。
- 計劃〈做法〉寫的是兩邊「不互相擠掉」。要補的案例是:Kotlin 吃掉大半額度,Swift 測試檔仍照比。

## F6 整表「都不列」的寫法表,在整支檔沒比到時也會過
severity: minor
blocking: 否(同檔其他正向表會擋住整體壞掉)
引句:「check(f"{label}({len(rows)} 種寫法)", not bad and not (set(got) if rules is None else {k for k, v in got.items() if v & set(rules)}), (bad[:6], got))」
依據: file: `scripts/lumos:76763`
- 讀程式碼判斷,未另做實驗:給了 `rules` 時,`got` 裡的 `tq/unparsable` 整支檔項目會被濾掉。
- 所以「S6 換寫法不列」與「S8 算有檢查的寫法」這種全部預期空的表,如果某一列的寫法讓整支檔配不平,會空過。
- 怎麼改:`_tqf_table` 一律要求 `got` 裡沒有 `ERROR` 與 `tq/unparsable`。

## F7 `@available(iOS, unavailable)` 放寬成 `iOS 17` 被當成跳過,測試寫成預期
severity: minor
blocking: 否(多列一條,可以放行)
引句:「("@available(iOS, unavailable) ", "@available(iOS 17, *) ", True)」
依據: file: `scripts/lumos:77631`
- 實跑 `_tg_sw_avail_raised` 回 `['@available(iOS17,*)']`。
- 原本在 iOS 完全不跑,改後 iOS 17 以上會跑,是放寬。
- 原因是舊版值為 `None` 時 `vers` 是空的,任何平台都算新增。
- 計劃寫「調低不列」。舊版是 `unavailable` 時應另外判。

## 改壞實驗總表
| 改壞處 | 跑的子集 | 結果 |
|---|---|---|
| 同一個跳過第二次出現的指紋序號固定為 1 | `t_tq_guard` | 紅,只有 Java 的 `t_tq_guard_skip_added` 抓到 |
| 只看新版是不是測試檔 | `t_tq_guard` | 紅 |
| 快照的 Swift 說明不套用 | `t_tq_guard` | 紅 |
| 三條 Swift 說明不套用(F4) | `t_tq_guard_sw` | 照綠 |
| Swift 與前面的讀取共用額度(F5) | `t_tq_guard_sw` | 照綠 |
| Swift 配不平默默放過(F3) | `t_tq_guard_sw` | 照綠 |

改壞前的基準是 `t_tq_guard_sw` 417 過、0 紅。

## 圖譜固定席逐條
- `guard-kill`:不影響。這一包只有 test-guard 的測試,沒動 `guard kill` 的退出碼與 `--json` 輸出。
- `lumos-cli-read`:不影響。沒動 search 的 superseded 濾網。
- `pitfalls-code-loop`:不影響。沒動分級與留痕。
- `bound-tests-gate`:不影響閘本身。S14 綁的兩支既有測試名仍在,`t_tq_guard_skip_added` 在改壞實驗中確實會紅。
- `測試假綠形態`:相關。F6 是現場沒走到也會綠的形狀;F1、F2 是預期照抄輸出。
- `lumos-cli-lifecycle`:不影響。沒動 re-inject。
- `測試執行器`:兩支新分檔有被總檔載入,子集跑得到。
- `loop-convergence-recording`:不影響。沒動記帳。
- 只列名的那批(`design-loop` 到 `judge-severity-gate`):這一包只改三支既有測試的字樣、加兩支 Swift 測試分檔,未見牽動。這批我沒有逐篇打開讀。

實驗用的 `/tmp/lumos-seat-work/code-iOS測試防竄改/測試-sonnet` 已刪。原 repo 的檔沒有改。

總結:最嚴重等級 major,blocking 4 條(F1–F4),另有 3 條 minor。
