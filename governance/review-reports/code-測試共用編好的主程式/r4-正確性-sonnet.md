severity: minor

沒有找到會跑錯程式、或讓「大小或內容改過的主程式」被舊版蓋掉的輸入。A、C 成立;B 在「開跑那一刻」成立,但「跑完之後」有一條沒寫到的差別。三個發現都是 minor,都不擋。

## 發現

### F1 主程式跑完後沒有像直接執行那樣先清輸出緩衝
severity: minor
blocking: 否
依據: repro: `python3.14 -B x/e1.py`(臨時腳本:同一支小主程式分別直接跑、走共用跑,stdout 與 stderr 併到同一條管道)
```
print+exit msg DIFF   direct: (1, 'out1\nbye\n')          shared: (1, 'bye\nout1\n')
print+raise DIFF      (直接執行 out1 在錯誤堆疊前;共用時 out1 排在堆疊後)
atexit os._exit DIFF  direct: (0, 'out1\n')               shared: (0, '')
thread DIFF           direct: (0, 'out1\nfrom-thread\n')  shared: (0, 'from-thread\nout1\n')
```
引句:「exec(self.code, g)」

- **位置**:`/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/scripts/shared_build.py:73`。
- **原因**:直接執行一個檔時,Python 在程式跑完、印錯誤堆疊之前會先把 stdout/stderr 沖出去;替身沒有做這件事。
- **失敗場景**:測試用 `stderr=STDOUT` 併流跑主程式,而主程式印過字後丟出沒接住的例外。共用時錯誤會排在正常輸出前面,看順序或看最後一行的斷言結果就跟使用者那邊不同。若結束階段呼叫 `os._exit`,還沒沖出的 stdout 整段不見。
- **影響範圍**:現在的 `scripts/lumos` 沒有 `atexit`,也沒有帶字串的 `sys.exit`,實際只剩「沒接住的例外加併流」這一種,所以列 minor。我用小程式重現,沒有在真主程式上重現。
- **文件缺口**:〈實務隱患〉列了跑完之後才看得到的差別,沒有這一條。
- **建議**:`exec` 外面包 `try/finally`,在 `finally` 裡沖 stdout 與 stderr,沖失敗就忽略。
- **歸因**:有證據的原有漏查。把 `git show 2c12f8130395772a484d82c00f4b0a276dc94f74:scripts/shared_build.py` 放到另一個臨時目錄跑同一支 `e1.py`,修前輸出的差異相同。

### F2 `__loader__` 建錯,整組共用測試照綠
severity: minor
blocking: 否
依據: repro: 把臨時副本的 `SourceFileLoader("__main__", self.path)` 改成 `SourceFileLoader("zz", "/no/such")`,再跑 `lockf -k /private/tmp/sharedbuild.WL6d/seat.lock python3.14 scripts/test_lumos.py -k t_shared_build`
```
136 passed, 0 failed
```
引句:「mods, names = sorted(sys.modules), {k: v if isinstance(v, str) else type(v).__name__ for k, v in globals().items()}」

- **位置**:`/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/scripts/lumos_tests/test_shared_build.py` 的 `_SB_STATE`。
- **原因**:S10 對非字串的全域變數只比型別名,`env` 那幾條也只印 `type(__loader__).__name__`。
- **影響**:`__loader__.name` 或 `.path` 錯了,主程式裡的 `__loader__.get_source` 之類會壞,而測試看不出。現在的主程式沒用到,所以列 minor。
- **建議**:狀態快照多印 `__loader__.name` 與 `__loader__.path`。
- **歸因**:未判定。S10 是這次新增的測試;`env` 那行只印型別名則修前就是如此,我沒有對修前版本跑同一個改壞。

### F3 同大小、內容改過的複本,跑起來多一個 `_sha2`,`path_hooks` 也多一個 `main_hook`
severity: minor
blocking: 否
依據: repro: `python3.14 -B x/e5.py`(先替原版編共用檔,再把 `G = 1` 改成 `G = 2` 直接跑)
```
直接                       False []
共用環境+改過的同大小複本   True ['main_hook']     (修後 d067b7f0)
共用環境+改過的同大小複本   False ['main_hook']    (修前 2c12f813)
```
引句:「for name in ("runpy", "_sha2"):     # 替身與算指紋用的,不留給主程式」

- **原因**:清掉 `_sha2` 的動作只在替身裡。大小相同但指紋不符時走不到替身,算指紋載入的 `_sha2` 就留著。
- **影響**:只有用 `sys.modules['_sha2']` 之類的寫法看得到,蓋不掉正常的漏匯入。跑改過的主程式正是故意改壞測試的情境,而「不多載入」在那裡不完全成立。
- **歸因**:未判定。修前沒有 `_sha2`,但修前用 `from hashlib import sha256`,依讀碼推論會留下更大一批模組,我沒有實測那一批。

## 三項核對

### A. 漏寫匯入時兩邊一樣當掉:成立
指令是 `python3.14 -B x/e3.py`,用真的 `scripts/lumos` 複本改,各跑 `--version` 與 `--help`,比離開碼、stdout,以及從主程式那一行起的錯誤訊息。

| 漏法 | 結果(兩邊 SAME,離開碼都是 1,共用那邊確實走替身) |
|---|---|
| 整行漏 `argparse`、`json`、`os`、`re`、`sys`、`time`、`unicodedata`、`bisect` | 同一句 `NameError` |
| 靠別的模組順便載入:`sys.modules['hashlib']` | `KeyError: 'hashlib'` |
| 只匯入 `importlib` 就用 `.util` | `AttributeError` |
| 只匯入 `importlib` 就用 `.machinery` | `AttributeError` |
| 對照:未改 | 兩邊離開碼 0、輸出相同 |

### B. 〈跟直接執行的差別〉那張表:開跑那一刻成立,跑完之後有遺漏(F1)
指令是 `python3.14 -B x/e2.py`。比對項目:模組清單、各模組掛的屬性名、全域變數的 `repr`、`path_importer_cache` 的值、`__loader__` 的名字與路徑、檔案描述子與可否繼承、`atexit` 個數、`meta_path`、`path_hooks`、`argv`、`orig_argv`、切換間隔、非同步產生器掛鉤、整數位數上限、凍結物件數。

旗標組合:無、`-P`、`-X dev`、`-W error`、`-X utf8=0`、`-B -bb`、`-X frozen_modules=off`、`PYTHONPROFILEIMPORTTIME` 設成空字串(等於沒開)、`-i`。

- 每一組的差異都只有 `usercustomize`(與它自己的屬性),以及使用者套件資料夾在快取裡的值(原本是 `None`,共用那邊是 `FileFinder`),兩者都在表內。
- 工作目錄、訊號、輸出設定、警告過濾、執行緒這幾項由 `t_shared_build_startup_state` 比,上面那次 136 條裡全過。
- 表上各列「沒關係」的理由我沒有推翻。

### C. 改過的主程式一定跑改過的那份,共用檔壞掉照常重編:成立
指令是 `python3.14 -B x/e4.py`(小主程式,印版本號與走哪條路)。

| 情況 | 結果 |
|---|---|
| 原版、別資料夾原樣複本、改回原樣 | `1 shared` |
| 別資料夾改一字、原地改、改名換掉(大小與修改時間不變) | `5`、`3`、`4`,都是 `direct` |
| 共用檔截斷、權限 0、刪掉、變成資料夾、帶 `-O` | `1 direct`,stderr 空 |
| 啟動途中(讀共用檔那一刻)整個資料夾被搬走 | `1 direct`,離開碼 0 |

## 固定席、機械證據、角色卡
- **固定席**:改動只在測試用的啟動檔、它的測試和兩篇筆記,沒動 `scripts/lumos`。各節點的合約(search、bound-tests、guard kill、re-inject、design-loop)不受影響。`測試假綠形態` 要求的前置斷言,新的 S10、S11 都有。其餘只列名的節點同理不受影響。
- 誤報: E3e4591ef6247, E6399eb6c8171, E50e31e9bc517, E0e09c4ecbf07 理由:四處開檔讀寫都在 `with` 裡,子程序另有逾時。
- **表態三題**(E `py-eventloop`、`py-external`、`py-memory`):「不適用」我沒有找到反例。
- **角色卡** be-api-compat、be-authz:這次沒有對外 API 或端點,不適用。
- **併發**:範圍外,沒有發現要報。

## 跟先前補看對照
| 他們點到的 | 現在狀態 |
|---|---|
| 修補席 1:沒有 `sitecustomize` 的 Python 上測試抓不到 | 修好,測試自己放一支(讀碼;沒有那種 Python 可實測) |
| 修補席 2:多載入模組蓋掉漏匯入 | 修好(A 的結果) |
| 修補席 3:內部名稱改掉時仍說有共用 | `PathFinder` 的匯入已在 `install()` 開頭,試掛也走得到(讀碼) |
| 修補席 4、複看席 2:語法錯堆疊 | `import` 路徑修好;`import_module` 多一行已寫成已知差別 |
| 複看席 1:子模組掛在父套件上 | 修好,換成替身後不再載入那一批 |
| 替身席 1:啟動探針會誤判 | 修好,改成看是誰叫起主程式 |
| 替身席 2、4:`-x`、`-i` | 明寫成已知差別 |
| 替身席 3:預先載入 `runpy`、同大小複本多 `_sha2`、`importtime` 多一行 | `runpy` 已寫明;`_sha2` 還在(F3);`importtime` 我沒有另外驗 |
| 替身席 5:`__spec__` 的翻紅釘說明過時 | 修好,說明已拿掉那一項 |

上面幾條我沒有不同意的。三份都沒提到 F1、F2。

臨時目錄 `/tmp/lumos-seat-work/code-測試共用編好的主程式/正確性-sonnet` 已刪除。被審 repo 的 `git status` 只有開工前就在的未追蹤檔。
