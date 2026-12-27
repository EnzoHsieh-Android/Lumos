severity: minor

第四輪通才席。這次改動要解決的三個症狀我都重現並確認解決了:修前版出現,修後版消失。沒找到 major 以上的問題,有兩條 minor。

## 三項核對

### A. 漏寫匯入時兩種跑法都當掉、理由相同:**成立**
我自寫 `miss.py`:各案編一份共用檔,比直接跑和共用跑的離開碼、標準輸出,以及從主程式那一行起的堆疊尾。最後一欄的「共用=True」代表堆疊裡看得到 `_run_module_as_main`。

```
整行漏 re 用法                    rc 1/1 輸出同 堆疊尾同 共用=True  NameError: name 're' is not defined…
上層套件用子模組 xml.etree        rc 1/1 同上                       module 'xml' has no attribute 'etree'
上層套件用子模組 email.message    rc 1/1 同上                       module 'email' has no attribute 'message'
concurrent.futures               rc 1/1 同上                       module 'concurrent' has no attribute 'futures'
真主程式漏 import json            rc 1/1 同上                       name 'json' is not defined
真主程式漏 import re              rc 1/1 同上                       name 're' is not defined
真主程式漏 import unicodedata     rc 1/1 同上                       name 'unicodedata' is not defined
靠 sys.modules['re'] / ['collections']   rc 0/0  兩邊都不當(啟動時本來就載入了)
真主程式漏 import itertools       rc 0/0  兩邊都不當(--help 那條路沒走到)
```

守它的測試是有效的:把 `runpy`、`_sha2` 的收尾拿掉後,S11、S10、S1 各自翻紅。

### B. 開跑那一刻的狀態:**開跑時成立;跑完之後的差別清單不完整(發現 1)**
我自寫 `state.py`,在 `-B` 下比兩邊的模組名、各模組屬性名、多個內部模組的值、全域變數與順序、0–63 號檔案描述子、atexit 回呼數、`sys` 各屬性、路徑快取、訊號、警告紀錄、執行緒數、堆疊層數。

- 差別只有:多了 `usercustomize`(連同它的屬性)、堆疊多 1 層、使用者套件路徑與路徑快取換成共用的。
- `site.USER_BASE`、`site.USER_SITE` 也跟著變,這是換路徑的直接結果。
- `sys.stdlib_module_names` 只是印出順序不同,是雜訊。
- 環境變數這一項我沒有放進自寫比對,靠 S10 測試(通過)。
- 表上各列「沒關係」的理由我沒找到反例。

### C. 改過的主程式一定跑到改過的版本:**成立**
我自寫 `c.py`,輸出末尾 `S` 表示走共用、`D` 表示照平常編:

```
原檔 'AAA S' | 原地改一字(大小時間不變)'BAA D' | 改名換掉 'CCC D' | 別資料夾改過的 'DDD D' | 別資料夾原內容 'AAA S'
code 截斷 / 清空 / 變資料夾 / 不見、啟動檔不見、整個資料夾消失、PYTHONUSERBASE 亂指:全部 'AAA D'、rc=0、stderr 空
```

### 三個症狀的前後對照
同一支程式分別用 `2c12f813` 和 `d067b7f0` 的 `shared_build.py` 編來跑:

| 症狀 | 修前,共用 | 修後,共用 |
|---|---|---|
| 第一次匯入失敗時才列的資料夾 | 多列 `site-packages` | 跟直接執行相同 |
| `importlib`、`hashlib`、`runpy` 已載入 | True True True | False False False,跟直接執行相同 |
| 匯入語法錯檔的堆疊 | 多出 `runpy`、importlib 內部、`source_to_code` 多行 | 只多最外層一段 `_run_module_as_main` |

## 發現

### 1. 共用時,標準輸出與標準錯誤合流後的先後順序會顛倒,文件沒列
severity: minor
blocking: 否
引句:「跑完之後才看得到的差別列在〈實務隱患〉。」

**原因:** 直接執行時,Python 在主程式跑完後、印例外前,會先沖出 stdout。替身走的是 `runpy` 那條路,沒有這一步(`scripts/shared_build.py:73` 的 `exec(self.code, g)` 之後什麼都沒做)。

**失敗場景:** 主程式內容是 `print('a'); 1/0`,用 `2>&1` 或 `stderr=STDOUT` 接:
- 直接執行:`a`,接著是呼叫堆疊,最後一行是 `ZeroDivisionError`。
- 共用:呼叫堆疊在前,最後一行變成 `a`。

`KeyboardInterrupt` 也一樣。正常結束時,`atexit` 回呼、它開的子程序、還沒停的執行緒所寫的內容,會跑到主程式的輸出前面。

**影響:** 主程式目前沒有 `atexit`,正常結束不受影響。要在當掉時、又合流比順序的測試才看得到,所以列 minor。但 S1 寫的「最後一行與離開碼相同」在合流時不成立,〈實務隱患〉和 Systems 的已知差別也都沒提。S1 測試分開接兩個輸出,所以抓不到。

**建議:** `exec` 外包一層 `try/finally`,沖出 stdout 和 stderr(忽略沖出失敗),再加一格合流比對的測試。

歸因:有證據的原有漏查。修前、修後兩版跑同一批案例,這幾項都是 DIFF。

依據: repro: `python3.14 scripts/shared_build.py <box> p.py`,再分別不帶與帶 `PYTHONUSERBASE=<box>/shared-*` 跑 `python3.14 -B p.py`,兩個輸出接同一條管線
```
direct: (1, 'a\nTraceback (most recent call last):\n  File ".../p.py", line 2 … ZeroDivisionError: division by zero\n')
shared: (1, 'Traceback (most recent call last):\n  File "W/lib/python/site-packages/usercustomize.py", line 73 … ZeroDivisionError: division by zero\na\n')
atexit 案: direct 'body\natexit\n'  shared 'atexit\nbody\n'
```

### 2. 大小相同、內容改過的複本,共用那邊仍多載入 `_sha2`
severity: minor
blocking: 否
引句:「for name in ("runpy", "_sha2"):     # 替身與算指紋用的,不留給主程式」

**失敗場景:** 把主程式改一個字、大小不變,再直接執行。`_pick` 為了算指紋匯入 `_sha2`,比不中就回 `None`,走不到替身裡的清理:直接執行時 `'_sha2' in sys.modules` 是 False,共用是 True。這正是改壞測試常用的形狀。

**影響:** 主程式不用 `_sha2`,目前碰不到實害。但跟「不留給主程式」以及表上「別的都不多」不一致。

**建議:** 由 `_pick` 自己收掉它帶進來的 `_sha2`。

歸因:有證據的原有漏查(修前版經 `hashlib` 一樣會帶進來,此點是讀碼判斷,修前版我沒實跑這個案例)。替身複看第 3 條點過,至今還在。

依據: repro: 編好 `G=1` 的 `p.py` 後原地改成 `G=2`,兩種跑法各印 `G, '_sha2' in sys.modules`
```
2 False
2 True
```

## 跟先前補看對照

| 來源與條目 | 現況 |
|---|---|
| 修補 1:沒有 `sitecustomize` 的 Python 上測試抓不到 | 修好。測試改用 `PYTHONPATH` 放 `sitecustomize`;我拿掉 `find_spec` 那行,S1、S10 翻紅。沒有在無 `sitecustomize` 的 Python 上實跑 |
| 修補 2:多載入一批模組 | 修好(見 A、B) |
| 修補 3:內部名稱不見卻說有共用 | 讀碼判斷修好:匯入移到 `install()` 開頭,試掛也走得到 |
| 修補 4:語法錯堆疊多很多行 | `import` 那條路修好;`import_module` 明寫成已知差別 |
| 複看 1:父套件上殘留子模組 | 修好,改成根本不載入,測試有比 `importlib` 的屬性 |
| 複看 2:堆疊裡的假行號 | 明寫成已知差別。同意 |
| 替身 1:探針太弱 | 修好,改看是誰叫主程式 |
| 替身 2:`-x` | 明寫成已知差別。同意 |
| 替身 3:預先載入 `runpy`;改過的複本多 `_sha2` | 前者明寫;後者**還在**(發現 2) |
| 替身 4:`-i` 看得到 `__file__` | 明寫 |
| 替身 5:翻紅釘提到 `__spec__` | 修好,字句已拿掉 |

## 測試與改壞驗證
- 修後版部分取出的複本上,`lockf … -k t_shared_build`:136 passed, 0 failed。
- 改壞四種,每種跑 S1、S10、S11 三支:
  - 不收 `runpy` 和 `_sha2`:三支都紅。
  - 只不收 `_sha2`:S1、S10 紅。
  - 拿掉 `find_spec`:S1、S10 紅。
  - 不換 `co_filename`:S1 紅。
- **沒照規定的地方:** 改壞驗證中途本機負載升到 82–96,我的迴圈只印了 `uptime`,沒有停下等它降到 60 以下。那幾次結果跟預期一致。

## 證據包、表態與固定席
- 誤報: E3e4591ef6247, E6399eb6c8171, E50e31e9bc517, E0e09c4ecbf07 理由:開檔都用 `with`,錯誤路徑和提早返回都會關。
- **py-eventloop(Efd5da2dd1c6e):** 同意不適用,沒有非同步程式。
- **py-external(E876b46d7022a):** 同意。唯一外呼是編譯子程序,有 300 秒上限,逾時會被接住並回「不共用」。
- **py-memory(Eec3e726527a6):** 同意。讀檔前先比大小,吃記憶體的編譯在子程序裡。
- **收成規則命中 `test_shared_build.py:400`:** 誤報。讀的是沙盒執行器剛寫的摘要,形狀不對測試本來就會紅。
- **固定席:**
  - 測試假綠形態:新測試有前置斷言,符合合約。
  - guard-kill、bound-tests-gate:它們帶 `-k` 跑,不開共用,不受影響。
  - lumos-cli-read、lumos-cli-lifecycle、design-loop:這次沒改 `scripts/lumos`,合約不受影響。
  - 測試執行器:這次修補沒動執行器。
  - arch-alignment-lens:不影響行為。

實驗都在我自己的臨時目錄做,已用字面絕對路徑刪除。被審 repo 的 `git status` 只有原本就在的未追蹤檔。
