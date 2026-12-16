severity: minor

我的席名是邊界-sonnet,審的是修補差異裡 `scripts/lumos` 的部分。我把怪輸入真的餵進新舊兩版(新版是修後 `c6c6a29b7`,舊版是修前 `84c90b850817`)比對。沒找到 major;下面三條都是 minor,而且指令本來就只提示。

### F1 表頭那一列超過 4000 字時,整張出處舉證表被當成合格,表頭不再核對
severity: minor
blocking: no
引句:「rows = [(no, [c.strip() for c in _expected_split_cells(s)] if len(s) <= _SO_MAX_LINE else None) for no, s in tbl]」
依據: repro: 見下方 `hdr_long`
- 歸因:有證據的修復回歸。
- 輸入:〈出處舉證〉表頭寫成 `| 對象 | 誰說的 | 依據 xxxx…(4100 字) |`,其餘照常,`S1 | 人說的 | Q1「配料帶標記」`。
- 走到哪:`_so_table` 把太長的列格子改成 `None`,表頭就回 `None`。`_so_claim…` 裡 `if head is not None and tuple(head) != _SO_CLAIM_HEAD` 看到 `None` 就整個略過表頭檢查。
- 修前:長表頭的格子是 `[]`,`[] != _SO_CLAIM_HEAD`,整張表被拒絕。這個輸入在修前印兩條問題(「這一列超過 4000 字,沒讀」與「表頭要是…整張不算數」),S1 是 `ai`。
- 修後:只印「這一列超過 4000 字,沒讀」,S1 變成 `human`。
- 錯在哪:一個沒讀進來的表頭,被當成合格的表頭。「超過 4000 字」那句有講,所以不是無聲消失。
```
hdr_long new: {'S1': 'human'} ['〈出處舉證〉這一列超過 4000 字,沒讀']
hdr_long old: {'S1': 'ai'}    ['〈出處舉證〉這一列超過 4000 字,沒讀', '〈出處舉證〉表頭要是「對象 | 誰說的 | 依據」,整張不算數']
```

### F2 檔名像測試檔、但因為太大或讀不了而沒讀時,「沒查」的原因寫錯
severity: minor
blocking: no
引句:「名字像測試檔,但裡面沒有認得的測試標註,沒查」
依據: repro: 見下方 `MenuSpec.kt`
- 歸因:有證據的修復回歸。檔案沒讀進來本來就沒有任何提示,新增的提示原因寫錯。
- 輸入:`app/src/main/java/MenuSpec.kt`,內有一個正常的 `@Test fun a() { assertEquals(7654, f()) }`,後面接一行 6MB 的註解,超過單檔 5MB 的上限。
- 走到哪:`_so_scan_new` 裡 `t` 是 `None`,`has_test` 因此是 `False`。`_choice_is_test` 又不認 `Spec.kt`,於是進到新加的 `_SO_NAMED_TEST_RE` 分支。
- 錯在哪:那個分支只寫死「裡面沒有認得的測試標註」。真正的原因(超過 5MB 讀不了,存在 `why`)被丟掉,可是檔案裡其實有測試。
- 結果:修前這支檔完全沒列;修後有列,但原因是錯的。
```
MenuSpec.kt new: [('/MenuSpec.kt', '名字像測試檔,但裡面沒有認得的測試標註,沒查')]
MenuSpec.kt old: []
```

### F3 NUnit 只有一個參數的 `Assert.That(() => Foo(3344))`,現在把 3344 當成預期值列出來
severity: minor
blocking: no
引句:「exp, act = _so_cond(args[0], True)      # 只有一個布林式,後面是說明字串」
依據: repro: 見下方 `cs_that1`
- 歸因:有證據的修復回歸。
- 輸入:`Assert.That(() => Foo(3344));` 與 `Assert.That(IsValid(8123));`。
- 走到哪:新加的 `len(args) == 1` 分支一律當成布林式交給 `_so_cond`。
- 結果:修後 3344 與 8123 都列成題目,修前不列。`Assert.That(Calc(5) == 7421)` 與 `Assert.That(x == 4455, "msg 7788")` 這兩種修後才抓得到,是進步。
- 錯在哪:單參數的委派或函式呼叫裡,括號內的引數是輸入,不是預期。這只是多問一題,不影響任何閘。
```
cs_that1 new: ['7421','8123','9911','4455','4466','5511','3344']
cs_that1 old: ['9911','7788','7799','5511','msg']
```
這一組裡,修前把說明字串裡的 7788、7799、`msg` 當成預期值列出來,修後都不列了,原問題確實修好。

## 三問
- ① 原本的問題修好了嗎:大致修好,各項如下。
  - 巨大或不展開的數字(`1e1000000`、`1e999999999`)修前會讓 `_so_one_step` 丟出 `decimal.Overflow`,整支指令 rc1 崩潰;修後 rc0、值照列。
  - 註解掉的需求原話(整行或多行、整個標題)現在會逐筆講「寫在 HTML 註解裡,不算數」。
  - 分隔列只有一個減號時,不再誤報「少了分隔列」。
  - 改動前的檔分批讀,結果跟一次讀完相同。
  - 單一個 `<!--` 沒有結尾時不會吞掉後面的原話(修前修後相同)。
- ② 修補處的相鄰路徑還成立嗎:
  - 檔名含空白、中文、引號、反斜線、換行,新舊兩版結果一致。檔名含換行時兩版都把改動前的版本列成沒看。
  - 刪檔、新檔、`--base` 給 `HEAD`、不存在的值、`main^{tree}`,行為都沒變:不存在的值與樹都回 rc2。
  - 計劃格式、數字與程式碼檔格式跑下來,只有 F1 到 F3 這三處差異,這三處都是修補造成的退步(`CR` 單獨換行的檔兩版一樣都列成沒查)。這些格式包含:BOM、CRLF、`\u2028`、圍欄、同名節兩次、空節、只有表頭,Kotlin 與 C# 的 LF、CRLF、BOM、CR,以及逐字與原始字串。
  - `--answer` 帶空字串、`-x`、`--quote` 空值、只有標點、多行、含 `-->` 與假的 `[Q9]` 標頭,寫回後再讀的結果都正確。
- ③ 同一案例修前修後:見 F1 到 F3 各自的兩版輸出。
- 沒判定的部分:想打到 `_so_hard_limit` 的 18 秒硬上限,但在 100000 行的上限內做不到。最大的一組合法輸入(1800 支測試,約 260 萬字元)修前 9.5 秒、修後 11.1 秒,沒有超過預算。這一支沒有實際跑到,只能信它自己的測試 `t_spec_origin_hard_stop`。

## 固定席
- `lumos-cli-read.md`、`guide-kill.md`(原文檔名如此,即 `guard-kill.md`)、`bound-tests-gate.md`、`lumos-cli-lifecycle.md`、`測試假綠形態.md`、`design-loop.md` 的合約行(search 排除 superseded、guard kill 回傳碼與 JSON、綁定測試真跑、re-inject 保留原文、翻紅釘前置斷言、處置閘第五步):這份改動沒有碰那幾條的程式路徑,不受影響。這是用差異範圍與我跑過的指令推斷的,我沒有逐條跑那些合約綁定的測試。
- `pitfalls-code-loop.md`、`loop-convergence-recording.md`:改動沒有動到代碼審迴圈或收斂記帳的程式,不受影響。

最高等級:minor。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/sauger/scripts/lumos`(`_so_table`、`_so_scan_new`、`_so_cs_statements`、`_so_hard_limit`)
- `/Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r3-repair.patch`

我已刪掉自己的實驗目錄 `/tmp/lumos-seat-work/code-標明細節是誰說的/邊界-sonnet`,上層與別席的資料夾沒動。
