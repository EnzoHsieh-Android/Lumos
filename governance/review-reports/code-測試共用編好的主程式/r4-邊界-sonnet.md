severity: minor

沒找到會跑錯程式、或蓋掉主程式漏寫匯入的洞,三項核對在主程式這條路上都成立。下面四條都是 minor:一條是先前三份補看沒點到的輸出順序差別,三條是文件寫得比實際寬。

## 發現

### 1. 共用時少了「程式跑完先沖出輸出」這一步,合併輸出的順序會反過來

severity: minor
blocking: 否
引句:「exec(self.code, g)」
位置:`scripts/shared_build.py` 的 `_Runpy._run_module_as_main`
歸因:有證據的原有漏查。修前 `2c12f813` 與修後 `d067b7f0` 兩版跑同一組小程式,結果一樣不同。

直接執行時,Python 在程式跑完後、印例外之前,會先沖出標準輸出與標準錯誤。走 `runpy` 替身這條路沒有這一步。失敗場景:

| 主程式寫法(標準輸出接管線) | 直接執行 | 共用 |
|---|---|---|
| `print("a")` 後丟沒接住的例外,`2>&1` | `a` 在前,堆疊在後 | 堆疊在前,`a` 在後 |
| `print("a")` 後 `sys.exit("bye")`,`2>&1` | `a\nbye` | `bye\na` |
| `raise KeyboardInterrupt`,`2>&1` | `a` 在前 | `a` 在後 |
| 結束回呼或非 daemon 執行緒直接寫 fd 1 | 主程式輸出在前 | 回呼輸出在前 |
| 結束回呼呼叫 `os._exit(0)` | 印出 `main` | 輸出整個消失 |

真主程式目前只受前幾列影響,而且只在當掉時:它以 `sys.exit(_cli())` 收尾,原始碼裡沒有 `atexit`。分開收兩個管道時內容相同,所以 S1 的測試是綠的。計劃〈實務隱患〉沒寫這個差別。

建議:`exec` 外包 `try/finally`,沖出 `sys.stdout` 與 `sys.stderr`,各自吞掉例外。我在臨時複本試過,例外、`sys.exit` 字串、中斷、結束回呼、執行緒這幾種都變成兩邊相同。目前沒有測試守這一點。

依據: repro: `python3.14 shared_build.py <box> x.py && PYTHONUSERBASE=<box>/shared-* python3.14 x.py 2>&1 | cat`(`x.py` 是 `import sys; print("a"); sys.exit("bye")`,分行寫)
```
exitmsg direct 1 b'a\nbye\n'
exitmsg shared 1 b'bye\na\n'
exc direct 1  ... ValueError: 1\n'          （a 在堆疊之前）
exc shared 1  ... ValueError: 1\na\n'
flush_osexit direct 0 b'main\n'   shared 0 b''
(shared_build.py 與 shared_build_old.py 兩版都是 DIFF)
```

### 2. 語法錯堆疊「逐字相同」只在直接寫 `import` 時成立

severity: minor
blocking: 否
引句:「匯入有語法錯的檔時,錯誤訊息的呼叫堆疊跟平常逐字相同。」
歸因:未判定(這一條沒有拿修前版本跑)。

`spec_from_file_location` 加 `exec_module` 也會多一行 `<frozen importlib._bootstrap_external>, line 107, in source_to_code`。行號其實是 `shared_build.py` 的。接住例外後用 `traceback.format_exc()` 也一樣(12 行變 13 行)。〈實務隱患〉只點名 `importlib.import_module`,而主程式和測試常用的是 spec 載入器。直接寫 `import` 的那條路除了已知的外層一段,其他相同。

依據: repro: 一支用 spec 載入器匯入 `def (:` 的小程式,兩種跑法比對
```
direct: File "<frozen importlib._bootstrap_external>", line 823, in source_to_code
shared: File "<frozen importlib._bootstrap_external>", line 107, in source_to_code
        File "<frozen importlib._bootstrap_external>", line 823, in source_to_code
se_caught_tb direct 12 / shared 13
```

### 3. 沒有使用者套件資料夾的機器上,搜尋路徑是「多一個」,不是「換一個」

severity: minor
blocking: 否
引句:「使用者套件資料夾換成共用的,順序與其他不變」
歸因:未判定(沒跑修前版本;讀碼看是整個做法本來就有的)。

`site` 只把存在的資料夾加進 `sys.path`。家目錄下沒有使用者套件資料夾時,直接執行有 5 項,共用有 6 項。另外 `site.USER_BASE` 與 `site.USER_SITE` 兩個模組屬性也不同,表上沒列。建議改那一列的字面即可。

依據: repro: `HOME=<空資料夾>` 下兩種跑法印 `len(sys.path)` 與含 `site-packages` 的項數
```
direct (0, b'5 1\n')   shared (0, b'6 2\n')
```

### 4. 編好的那份被拒用時,啟動狀態仍跟直接執行不同

severity: minor
blocking: 否
引句:「for name in ("runpy", "_sha2"):     # 替身與算指紋用的,不留給主程式」
歸因:未判定(沒跑修前版本)。`_sha2` 這半條先前替身複看第 3 條已點到。

大小相同但鍵不符時(改過的同大小複本,或帶 `-OO` 跑),清理那段走不到。這時 `sys.modules` 多 `_sha2`,`sys.path_hooks` 也多留一個 `main_hook`。實務上幾乎碰不到。

依據: repro: 用不帶旗標編出的共用檔跑 `python3.14 -OO probe.py`,比兩邊狀態
```
hooks shared-only ['install.<locals>.main_hook'] 2 3
MODS _sha2 | None | ['SHA224Type', 'SHA256Type', ...]
```

## 三項核對

### A. 漏寫匯入兩邊都當掉、理由相同:成立

自寫小程式,兩邊都是離開碼 1,同一行、同一句話。唯一差別是共用多一段外層堆疊(已知差別)。

| 漏法 | 兩邊的錯誤 |
|---|---|
| 整行漏 `json` | `NameError: name 'json' is not defined` |
| `import concurrent` 就用 `concurrent.futures` | `AttributeError` |
| `import logging` 就用 `logging.handlers` | `AttributeError` |
| `import importlib` 就用 `importlib.machinery` | `AttributeError` |
| 靠別人順便載入(`sys.modules['warnings']`) | `KeyError: 'warnings'` |

真主程式 `scripts/lumos` 的複本分別拿掉 `import re` 與 `import json`,各用改過的那份編共用檔,跑 `--help`、`search`、`doctor`。六組都是兩邊離開碼 1,從主程式那一行起相同。測試 `t_shared_build_missing_import_still_fails` 有守。

### B. 啟動狀態逐列比:主程式這條路成立,有兩處字面沒寫到

我寫探針比了已載入模組與各模組屬性、全域變數、環境變數、工作目錄、搜尋路徑與快取、訊號與遮罩、輸出設定、旗標、警告過濾、檔案描述子、回收與追蹤設定。帶無旗標、`-P`、`-W error`、`-X utf8`、`-B -u` 各一次。

- **相同:** 除下列幾項外全部相同,檔案描述子、訊號、警告過濾、全域變數的鍵與型別都相同。
- **不同而表上有列:** 多 `usercustomize`、多 `PYTHONUSERBASE`、使用者套件資料夾、堆疊深度 1 變 2。
- **不同而表上沒寫:** `site.USER_BASE`/`USER_SITE`,以及沒有使用者資料夾時多一項(發現 3)。
- **「不一樣但沒關係」的理由:** 模組、環境變數、堆疊三列站得住。搜尋路徑那列的理由只談主程式;這台的使用者套件裡有 PIL,共用時子程序看不到,這點〈實務隱患〉有寫。

### C. 改過一定跑改過的、壞掉就重編:成立

- **改過的內容:** 同大小同修改時間的改版、符號連結改指到改版,兩種都跑到改版。
- **兩邊輸出相同的叫法:** 中文、空白、換行路徑,相對路徑,空檔,沒讀取權,缺檔;`-I -E -s -S -P -O -B -bb -W error`、`-X frozen_modules=off`、`-X no_debug_ranges`、`-X dev`;標準輸入、`-c`、`-m`、目錄、zip;已有別的 `usercustomize`、`sitecustomize` 先載入 `runpy`、`PYTHONNOUSERSITE`。
- **共用檔壞掉:** 消失、變成目錄、清空,`PYTHONUSERBASE` 指到不存在、指到檔案、半套名字或空字串,全部照平常。
- **有差的叫法:** 只有 `-x` 和 `-i`,兩者〈實務隱患〉都已寫明。
- **沒驗到:** `usercustomize.py` 被截斷,以及沒有 `sitecustomize` 的 Python(本機沒有,不准下載)。

## 跟先前補看對照

| 先前點到的 | 現在狀態 |
|---|---|
| 修補-1:無 `sitecustomize` 的 Python 上測試抓不到修補被拿掉 | 預期值表寫了放一支空 `sitecustomize`。我沒有做拿掉修補的翻紅,只確認原版全綠 |
| 修補-2:多載入模組蓋掉漏匯入 | 修好(A、B) |
| 修補-3:新增行丟例外仍說有共用 | 那行已移進 `install()`,`start()` 的試掛仍是 `starting=False`,讀碼看 `find_spec` 那行不會被試到。現在用的是啟動時本來就在的名字,我同意 minor,實務上碰不到 |
| 修補-4:語法錯堆疊多很多行 | `import` 敘述修好;其他路徑剩一行(發現 2) |
| 複看-1:父套件殘留子模組屬性 | 修好,改用替身後根本不載入 |
| 複看-2:假行號 | 還在,只部分寫明(發現 2) |
| 替身-1:探針用反面證據判「有走共用」 | 我沒重做那個改壞,未判定 |
| 替身-2 `-x`、替身-4 `-i` | 明寫成已知差別 |
| 替身-3:預載 `runpy`、`_sha2`、`-X importtime` | `runpy` 明寫;`_sha2` 還在(發現 4);`importtime` 我只確認不載入 `runpy` |
| 替身-5:翻紅說明寫「`__spec__` 沒清」 | 現在程式已沒有設 `__spec__`。測試說明文字我沒再查 |

替身複看說 `atexit` 與執行緒兩邊相同,這點我不同意。分開收輸出看不出來,合併或直接寫 fd 就會不同(發現 1)。

## 證據包與固定席

- 誤報: E3e4591ef6247, E6399eb6c8171, E50e31e9bc517, E0e09c4ecbf07 理由:四處開檔都用 `with`,錯誤路徑也會關。
- E(py-eventloop)、E(py-external)、E(py-memory),即 `Efd5da2dd1c6e`、`E876b46d7022a`、`Eec3e726527a6`:我同意三題「不適用」。編譯子程序有 300 秒上限,記憶體高點在子程序裡。併發類在本庫範圍外。
- **固定席:**
  - 測試假綠形態:S11 有先確認共用那邊真的走共用,現場成立。
  - guard-kill、bound-tests:內容不同就重編,改壞的複本仍跑到改壞的。
  - 測試執行器、lumos-cli-read、lumos-cli-lifecycle、design-loop、arch-alignment:這次只改共用載入,沒動它們的判準。

## 跑過什麼

- `lockf … python3.14 scripts/test_lumos.py -k t_shared_build`,在固定版本 `d067b7f0` 的臨時複本上跑:136 passed, 0 failed。
- 其餘是自寫小實驗,一次一支。
- 沒跑全套,沒做測試的改壞翻紅。
- 我的臨時目錄 `/tmp/lumos-seat-work/code-測試共用編好的主程式/邊界-sonnet` 已刪;同層其他席的目錄沒動。repo 沒改任何檔。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/scripts/shared_build.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/scripts/lumos_tests/test_shared_build.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/docs/lumos-toolchain-knowledge/Projects/測試共用編好的主程式_計劃.md`
