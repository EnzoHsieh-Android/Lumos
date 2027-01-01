severity: minor

沒有找到會讓合併出事的問題:新清法比舊的多清、沒有少清,在主線會紅的那個錯已經修掉。下面兩條都是新守衛考題守得不夠的地方。

## F1 守衛裡「認得出 C# 與 Kotlin」那條,對原本的錯是空檢查

severity: minor
blocking: 否
引句:「check("後面的考題照樣認得出 C# 與 Kotlin", m._stack_guess() == asked」

- **原因**:`asked` 和 `m._STACK_GUESS_CACHE` 是同一個物件,考題的前置斷言還特地用 `is` 確認了這件事。舊清法是就地 `.clear()`,`asked` 會一起變空,比較變成 `{} == {}`,結果是綠的。
- **重現**:在複本裡把 `_ckx_forget` 換回舊清法(只對 dict 型的 CACHE 做 `.clear()`),跑 `-k t_choice_ci_layouts_leave`。
- **輸出**:4 passed、2 failed。紅的是「沒有一格從沒算過變成算過但是空的」和「名字含 CACHE 的每一格都回到剛載入時的值」。「認得出 C# 與 Kotlin」這條照樣綠。
- **影響**:整支考題仍然會紅,所以守得住。但名字直指使用者看得到症狀的那條斷言,抓不到那個症狀。
- **建議**:改成 `asked = copy.deepcopy(m._stack_guess())`(前置的 `is` 改比原物件),或直接斷言 `{".cs", ".kt"} <= m._stack_guess().keys()`。

## F2 跑完後那次「忘掉」拿掉,守衛考題不會紅

severity: minor
blocking: 否
引句:「# 臨時專案的答案不留給後面的考題」

- **重現**:把 `finally` 裡那行 `_ckx_forget(m)` 換成 `pass`,跑 `-k t_choice_ci_layouts_leave`,結果 6 passed、0 failed。
- **原因**:守衛只跑兩個 `decl` 布局,這兩個布局沒有在任何名字含 CACHE 的格子留下東西,所以「每一格都回到剛載入時的值」在這行拿掉時也成立。
- **這行不是沒作用**:在那行之前記下與初始值不同的格子,跑 `-k t_choice_ci_layouts_d`,有些批次留下 `_DRIFT_LS_CACHE`、`_DRIFT_OID_CACHE`、`_LAZY_RE_CACHE`。
- **建議**:讓守衛的布局換成會填到這些快取的組合(先加前置斷言確認有填到),或在考題裡直接驗 `finally` 之後的狀態。

## 逐問結論

1. **清法有沒有少清或清錯**
   - 沒有少清。舊的清「名字含 CACHE 的 dict」、`_SRCSET_DECL_WARNED`、帶 `cache_clear` 的函式,新的全部涵蓋。
   - 新的另外多清 `_STACK_GUESS_CACHE`(回到 None)和 `_KT_DT_RX_CACHE`(回到 `[None, None]`)。我用 `ast` 列出主程式所有含 CACHE 的頂層名字,被排除的只有 `_MAX`、`_TTL`、`_SCHEMA` 這類整數常數。
   - 換掉整個物件是安全的:搜過主程式,沒有函式把這些快取綁成預設參數,也沒看到模組層的別名持有舊物件。
   - 每個布局之間的那次清除,把它拿掉後 `-k t_choice_ci_layouts` 仍是 311 passed。也就是「不准拿前一種情況記住的內容頂替這次的 git 失敗」這條沒有考題守著。程式行為和舊版一樣,舊清法同樣沒有別的東西守它,我判斷不是這次引入的,沒有另列發現(舊版拿掉後的結果我沒有實跑)。
2. **「剛載入時的值」會不會被弄髒**:不會。`_load_lumos_module()` 每次都重新執行主程式,抄到的那份沒有人拿去跑。初始值都是空容器、None 或 `[None, None]`,淺複製就夠。
3. **守衛改壞測試**(都只跑 `-k t_choice_ci_layouts_leave`,另有註明的除外)

   | 改法 | 結果 |
   |---|---|
   | 不改 | 6 passed |
   | 換回舊清法 | 2 條紅 |
   | None 的格子清成 `{}` | 3 條紅 |
   | None 的格子跳過不清 | 1 條紅 |
   | `_ckx_forget` 整個不清 | 1 條紅 |
   | 拿掉跑完後那次清除 | 綠(F2) |
   | 拿掉每個布局的清除(`-k t_choice_ci_layouts`) | 311 passed |

   - **誤紅誤綠**:單獨跑、和其他 layouts 考題一起跑都是綠的。如果前面的考題已經把 `_STACK_GUESS_CACHE` 弄成 `{}`,前置斷言會紅,這算抓到污染。整套全跑我沒有跑。
4. **斷言與情況表**:沒有放寬或改動。這支檔的差異只有新增的輔助函式、清除那幾行和新考題。
5. **筆記**:新的 PITFALL 和程式行為對得上。搬到 `Systems/指令改檔偵測` 的那行和原行逐字相同,沒有漏。問題單多的 `SEE:` 行和程式行為無關。
6. **別處有沒有同樣危險的清法**:沒找到。其他考題的 `.clear()` 都點名清初始值是 dict 的快取。`test_choice_ci_git.py` 清的是 `_PLAN_FIRST_DAYS_CACHE`,初始就是 `{}`,安全。守衛最後那條用正則掃的檢查只認 `._X.clear()` 這種寫法,迴圈式的整批清它抓不到。

## 實際跑過的指令

- `git status --short`:開工和收工都只有三個原本就在的未追蹤檔。
- `git clone --shared` 一份到我的臨時目錄,改壞都在那份裡做。
- `python3.14 scripts/test_lumos.py -k t_choice_ci_layouts_leave`,配上表裡各種改法。
- `-k t_choice_ci_layouts`(拿掉每布局清除):311 passed。
- `-k t_choice_ci_layouts_d`(插記錄行看哪些快取有留東西):62 passed。
- 一支 `ast` 小腳本,列主程式的快取、`global` 和預設參數綁定。

## 收尾

- 我的臨時目錄 `/tmp/lumos-seat-work/code-考題不看機器快慢-std/r2-正確性-sonnet` 已用指定那行刪掉。
- **有殘留要處理**:前幾次改壞測試沒把 `TMPDIR` 指到我的目錄,紅掉時保留的現場落在系統暫存區,依派工規定我沒有刪。
  - 確定是我的一個:`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-577wowox`。
  - 另有一個來自「換回舊清法」那次,目錄名沒記下來,在同一個 `T/` 底下。
