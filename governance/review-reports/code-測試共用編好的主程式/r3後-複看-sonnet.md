severity: major

發現兩個洞。第一個只在「啟動時就已經載入 `importlib`」的環境出現;本機預設環境沒有這個條件。

## 1. 刪掉的子模組還掛在父套件上,漏寫的匯入照樣被蓋掉,新測試照綠

severity: major

引句:「for name in set(sys.modules) - me.had:      # 走到這裡 Python 自己也載入了一批(runpy、importlib.util…),直接執行時沒有」

修補只刪 `sys.modules` 裡的項目,沒刪父套件上的屬性。父套件如果接手前就在(`had` 裡),`runpy` 那批匯入掛上去的 `importlib.util`、`importlib.machinery`、`importlib._abc` 會留著。

重現(先用 `shared_build.py <box> p2.py` 編出共用檔):
```
# sitecustomize.py 內容:import importlib
# p2.py:
import importlib
try: print(importlib.util.find_spec("os").name)
except Exception as e: print(type(e).__name__, e)
```
```
direct:  AttributeError module 'importlib' has no attribute 'util'
shared:  os
```

- sitecustomize 改成 `import warnings, importlib.machinery` 或 `import importlib.abc` 時,結果一樣(直接執行當掉、共用印 `os`)。
- 在只改 sitecustomize 的同一條件下跑現有測試:`PYTHONPATH=<那個資料夾> python3.14 -B scripts/test_lumos.py -k t_shared_build_same_as_direct`,結果 `✓ S1 直接執行時已載入的模組:兩邊相同`、`20 passed, 0 failed`。
- 測試只比 `sys.modules` 的鍵,看不到父套件上殘留的屬性。

影響:主程式漏寫 `import importlib.util` 時,測試通過,使用者那邊當掉。這正是 (b) 宣稱要擋的事。

觸發條件是 sitecustomize 或系統套件目錄的 `.pth` 先載入了父套件。本機 Homebrew 3.14.6 預設不會,所以目前這台看不到。GitHub 機器上有沒有這個條件,我沒有驗。

建議:刪模組時,若父模組上的同名屬性就是被刪的那個物件,一併 `delattr`。測試加一格「sitecustomize 先 `import importlib`,主程式取 `importlib.util`」。

## 2. (c) 讓攔截函式冒充成凍結模組的一行,堆疊裡出現假的行號

severity: minor

引句:「source_to_code.__code__ = source_to_code.__code__.replace(co_filename=compile_it.__code__.co_filename)」

Python 只在 `import` 敘述那條路藏掉匯入系統的堆疊。走 `importlib.import_module` 時不藏,我們的框就以假身分印出來。

重現:匯入一支有語法錯的檔,把 `traceback.format_exc()` 裡含 `source_to_code` 的行印出來。
```
direct
  File "<frozen importlib._bootstrap_external>", line 823, in source_to_code
shared
  File "<frozen importlib._bootstrap_external>", line 117, in source_to_code
  File "<frozen importlib._bootstrap_external>", line 823, in source_to_code
```

第 117 行其實是 `shared_build.py` 的 `return compile_it(...)`,不是凍結模組的第 117 行。

影響:只影響堆疊文字,沒有藏掉任何錯誤。以前也會多出這一框,但看得出是 `usercustomize.py`;現在看起來像 Python 自己的,查錯時會被誤導。新測試只驗 `import broken_here` 這條路。

## 其他查過、沒有發現問題的部分

- **(a) `_sha2` 不在**:編譯那步丟 `ModuleNotFoundError`,不會說成有共用。啟動端的 `_pick` 呼叫都包在接意外的範圍裡。
- **(4) `_key`、`_pick`**:修補沒動這兩個函式,只換了 `_digest` 匯入 sha256 的來源。沒有改弱。
- **(5) 新測試**:分別拿掉 (b)、(c)、(d) 都各紅一條。
- **Linux 假紅**:我沒有 Linux 機器,只讀過斷言,沒看到明確的假紅來源,這一點未經實測。

## 跑過什麼

全部在 `/private/tmp/sbx.Rs3XBL` 的複本上做,用完已刪;工作目錄的檔沒有改。

| 驗證 | 指令 | 結果 |
|---|---|---|
| 已載入模組與殘留屬性 | 探針分別帶 `-X dev`、`-X tracemalloc`、`-W error`、`-W ignore::DeprecationWarning`、`-X importtime=0`、`-S`、`-P`、`-X frozen_modules=off`、`-X utf8=0`、`-X warn_default_encoding`、`-b`、`-X faulthandler`、`-X perf_jit`、`-i` 及不帶參數,兩邊比對 | 全部相同 |
| 重新匯入與收尾行為 | 一支程式用到 `warnings`、`io`、`_contextvars`、`importlib`、`runpy`、執行緒、`asyncio`、`atexit`、`multiprocessing` spawn、`pickle`、`inspect`、`linecache`、`weakref` 收尾;分別帶 `-B`、`-W default`、`-W error::UserWarning`、`-X dev`、`-X tracemalloc` | 兩邊離開碼相同,沒有壞掉。差別是警告層數超過最外層、堆疊前面多幾行(兩項都是已寫明的差別),以及發現 2 |
| sitecustomize 預先匯入父套件 | 見發現 1 | 重現 |
| `_sha2` 設成 `None` 後呼叫 `main`、`_build` | `python3.14 -B -c …` | `ModuleNotFoundError: import of _sha2 halted` |
| 原版跑 S1 | `test_lumos.py -k t_shared_build_same_as_direct` | 20 passed, 0 failed |
| 拿掉 (b) | 同上 | 19 passed, 1 failed(已載入的模組) |
| 拿掉 (c) | 同上 | 19 passed, 1 failed(語法錯堆疊) |
| 拿掉 (d) | 同上 | 19 passed, 1 failed(第一次匯入失敗時才列的資料夾) |
| 原版跑整組 | `test_lumos.py -k t_shared_build` | 109 passed, 0 failed |

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/scripts/shared_build.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/scripts/lumos_tests/test_shared_build.py`
