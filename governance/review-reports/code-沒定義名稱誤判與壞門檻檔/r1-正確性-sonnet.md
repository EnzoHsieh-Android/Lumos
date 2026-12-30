severity: minor

## C1 類別裡有「條件式註記」的正確寫法會被誤報
severity: minor
blocking: 否
引句:「cls = {y.get_name() for y in x.get_symbols() if y.is_assigned() or y.is_imported()} | {"__module__", "__qualname__", "__firstlineno__"}」
依據: 把新的 `_ts_undefined_names` 單獨抽出來,用 python3.14 跑。類別本體的 `if`、`for`、`with` 裡有 `x: int = 1` 這類註記時,會報「A 用到沒定義的 __conditional_annotations__」。函式裡的類別也一樣(報 `f.R`)。這幾段程式實際載入、呼叫都正常。這是 3.14 編譯器自己放的名字,放行清單漏了它,也不在投稿者寫明的代價裡。現有整套測試跑起來是綠的(`t_tsplit_no_undefined_names` 32 過 0 敗),所以目前沒踩到。修法是把這個名字加進類別那一層的放行集合,並補一條考題。
佐證 file: `scripts/lumos_tests/test_142_secgap_diff.py:1562`

## C2 函式裡的類別本體,推導式讀類別屬性會漏報
severity: minor
blocking: 否
引句:「if y.is_global() and y.get_name() not in known and y.get_name() not in cls]」
依據: 跑 `def f(): class A: q = 1; r = [q for _ in range(2)]`。檢查回傳空清單,實際呼叫 `f()` 卻是 `NameError: name 'q' is not defined`。同樣的事換成產生器運算式或 lambda 都抓得到,只有串列推導式漏掉。這是「真的沒定義一定報」的反例。寫在最外層的類別會在載入時就炸,只有包在函式裡的才會漏到執行時,這個 repo 很難遇到。
佐證 file: `scripts/lumos_tests/test_142_secgap_diff.py:1567`

## C3 單檔包分段編譯遇到空分檔或極短分檔會假紅
severity: minor
blocking: 否
引句:「head, sep, left = left.partition(p.read_bytes())」
依據: 我照 `broken()` 的切法另寫一段重現,沒有改 repo,所以不是跑原測試。
- 分檔是 0 位元組時,`partition(b"")` 直接丟 `ValueError: empty separator`。它不是 `SyntaxError`,接不住。整份一次編是過的,載入器也收空檔。
- 分檔內容很短、而且在入口前段就出現過(例如只有一行 `    pass`)時,會切在錯的位置,報出不存在的語法錯 `expected an indented block`。

現在的分檔最小約 2.8 KB,現實上不太會遇到。照各段實際長度依序切,或要求切點落在行首並跳過空檔,就能避掉。
佐證 file: `scripts/lumos_tests/test_142_secgap_diff.py:1423`

## C4 測試說明寫的漏報題數跟實際不符
severity: minor
blocking: 否
引句:「改回看載入後的函式 → 452、453 兩題誤報,類別的方法等六題漏報」
依據: 從前一個提交取出舊版檢查,對現在 `_TS_NAMES_BAD` 的 13 題逐題跑。回傳空清單的有 7 題:類別的方法、字典裡的 lambda、自寫裝飾器、函式裡的類別本體、類別方法直接用類別裡的名字、類別裡的註記、只有別的函式裡才指定。另有 contextmanager 那一題報錯名字。說明寫六題,應該是代碼審後加題時沒跟著改。
佐證 file: `scripts/lumos_tests/test_142_secgap_diff.py:1607`

## 查過、沒推翻的部分

- **五支測試單跑全綠:**

| 測試 | 通過/失敗 | 耗時 |
|---|---|---|
| `t_tsplit_no_undefined_names` | 32 / 0 | 3.5 秒 |
| `t_tsplit_bundle_compiles` | 4 / 0 | 12 秒 |
| `t_tsplit_keys_suite_part_guards` | 3 / 0 | 13.7 秒 |
| `t_macrobench_threshold_bad_file` | 23 / 0 | 7.4 秒 |
| `t_old_versions_read_through_one_door` | 16 / 0 | 13.6 秒 |

- **宣稱①的其他邊界(沒有誤報):** 泛型類別、型別別名、型別變數上界、dataclass、私有名稱改寫、晚定義的註記。
- **宣稱①裡已寫明的代價:** 只靠 `global` 或 `globals()` 塞進來的名字會被報,跟筆記寫的一致。
- **宣稱②:**
  - 刪掉或改名分檔時,`_affected_test_keys` 仍會補上入口名 `test_lumos`,守衛照樣挑得到(這是讀程式判斷,沒有另外重放)。
  - 沒改到分檔時 `first` 是空集合,挑法不變。
  - 時間上限仍走 `_take`。
- **宣稱③:** BOM 與 `from __future__` 兩題照樣紅。跨檔接起來的縮排錯誤,分段編也會紅(讀程式推論)。
- **宣稱④:** 倒序重跑與真的啟動一次的比對都通過。原本的 18 條斷言都還在,被拿掉的文字輸出那次執行,原本就沒有斷言在看。

臨時目錄 `/tmp/lumos-seat-work/code-沒定義名稱誤判與壞門檻檔/正確性-sonnet` 已刪。repo 沒有改動,`git status` 只有原本就在的未追蹤卷證目錄。
