severity: major

修補的根因在本機 Homebrew 的 Python 上成立,拿掉那兩行時新測試也確實翻紅。但它只在「`sitecustomize` 很早就被找到」的 Python 上成立,在沒有 `sitecustomize` 的 Python 上,新測試拿掉修補仍然是綠的。

## 1. 沒有 `sitecustomize` 的 Python 上,新測試抓不到修補被拿掉

severity: major

引句:「check("S1 啟動後第一次匯入失敗時列過的資料夾:兩邊相同,沒有套件資料夾", x == y and x[0] == 0 and "site-packages" not in x[1], (x, y))」

**怎麼重現:** 在臨時副本跑 `test_lumos.py -k t_shared_build_same_as_direct`,並用 `sed '/PathFinder/d'` 拿掉修補那兩行。

| Python | 有修補 | 拿掉修補 |
|---|---|---|
| Homebrew 3.14 | 18 passed, 0 failed | 17 passed, 1 failed,列出 `/opt/homebrew/lib/python3.14/site-packages` |
| uv 的獨立版 3.14.5(`find_spec('sitecustomize')` 回 `None`) | 18 passed, 0 failed | **18 passed, 0 failed** |

**原因:** `site` 先找 `sitecustomize`,再找 `usercustomize`。找不到 `sitecustomize` 時,所有資料夾在那一步就列過了,啟動檔提早被找到也沒有差別。Homebrew 的 `sitecustomize.py` 放在標準函式庫資料夾,很早就命中,所以這台機器才看得到症狀。

**影響:**
- GitHub 的 `setup-python` 版本我推測沒有 `sitecustomize`,那樣線上就守不住這個修補。這一點我沒有在 Linux 或該版本上驗(Docker 沒開)。
- 文件寫的根因「平常找不到啟動檔時會列過每個資料夾」少了這個前提。
- 可能的改法(未驗):測試兩邊都用 `PYTHONPATH` 放一支假的 `sitecustomize.py`,強制它提早命中。

## 2. 共用時主程式啟動後多載入一批模組,會蓋掉真的缺匯入的錯

severity: major

引句:「把環境擺成跟直接執行一樣,再跑主程式。」

這條是修補前就有的,不是這次帶進來的。計劃與 Systems 的已知差別沒有寫。

**怎麼重現:** 主程式內容是 `import importlib`,接著用 `importlib.util.find_spec('os')` 和 `importlib.machinery.ModuleSpec`。

```
off 1  AttributeError: module 'importlib' has no attribute 'util'
on  0  os ModuleSpec
```

直接執行共用主程式時,`sys.modules` 只有共用那邊多出的有:`_blake2`、`_contextvars`、`_hashlib`、`_py_warnings`、`hashlib`、`importlib`、`importlib._abc`、`importlib._bootstrap`、`importlib._bootstrap_external`、`importlib.machinery`、`importlib.util`、`io`、`runpy`、`usercustomize`、`warnings`。

非主程式的子程序(`-c`)也不同:`'importlib' in sys.modules` 平常是 `False`,共用時是 `True`。

**影響:** 使用者那邊會當掉的程式,在整套測試裡會通過。檢查「啟動時沒有載入某模組」的測試,結果也會不同。我沒有在現在的主程式裡找到已經踩中的地方,只看過相關匯入的幾處搜尋結果,沒有逐一查完。S9 那幾支不共用的測試只跑少數指令,守不住全部。

## 3. 新那一行丟例外時,執行器照樣說有共用,子程序其實沒掛上

severity: minor

引句:「from importlib._bootstrap_external import PathFinder」

**怎麼重現:** 在副本把這行改成 `import _zz_gone as PathFinder`,呼叫 `start()` 後開子程序。

```
(True, '開跑時編好一份主程式給這一輪共用')
子程序有掛上攔截: False   stderr=''
```

**影響:**
- 不會用錯主程式,整段退回照平常跑,也不多印字。
- 但共用整個失效、結尾仍說有共用。`start()` 的試掛(`starting=False`)和編譯子程序都不會走到這一行,違反 S4「內部介面不見就講不共用與原因」。
- Python 升版時,`t_shared_build_same_as_direct` 的「真的用到共用檔」那條應該會紅(這是讀碼推論),所以列 minor。
- 可以把這一步放進 `install()`,讓執行器的試掛也走到。

## 4. 匯入任何有語法錯的模組,呼叫堆疊中間多出好幾行

severity: minor

引句:「return compile_it(self, data, path, *rest, **kw) if code is None else code」

**怎麼重現:** `python3.14 -B -c "import sys; sys.path.insert(0,'.'); import broken_mod"`,其中 `broken_mod.py` 內容是 `def (:`。

- 平常:只有 `<string>` 和 `broken_mod.py` 兩段。
- 共用:中間多出 5 行 `<frozen importlib...>`,再加 `usercustomize.py`、`line 112, in source_to_code`。

**影響:** 這一輪的每支 Python、每個模組都適用,包在 `try` 裡印出的堆疊也一樣。原因是多包的那一層讓 Python 沒把匯入系統的內部行剪掉。已知差別只寫「沒接住的例外,呼叫堆疊前面多幾行」,沒涵蓋這種。最後幾行相同,我沒有找到現有測試因此變紅。

## 修補本身另外查過、沒看到新問題的部分

- 在 Homebrew 與模擬的無 `sitecustomize` 環境,`sys.path`、`sys.path_importer_cache` 兩邊只差使用者套件目錄被換成共用資料夾(已知差別)。
- `sys.meta_path` 相同。`sys.path_hooks` 只多 `main_hook`,這是設計本來就有的。
- 啟動時間:有修補 27.85 ms,沒有 27.67 ms(各 60 次取中位數),看不出差別。

## 跑過什麼

所有實驗都在 `mktemp -d` 的臨時目錄裡做。

| 驗證 | 做法 | 結果 |
|---|---|---|
| 讀 `site.py` 與匯入系統原始碼 | `inspect.getsource` | `sitecustomize` 在 `usercustomize` 之前找 |
| 有無修補、有無 `sitecustomize` 的對照 | 自寫腳本;無 `sitecustomize` 用 `PYTHONHOME` 指到少了它的標準函式庫 | 見上面的狀態比對。模擬環境第一次啟動時,拿掉修補會多列共用資料夾(應是寫入 `__pycache__` 讓它重列,屬推論);先暖身一次後變綠 |
| 真的沒有 `sitecustomize` 的 Python | `uv python install 3.14 --no-bin`(下載 3.14.5 到臨時目錄) | 拿掉修補仍綠 |
| 實際跑新測試 | 複製工作目錄到臨時目錄,`-k t_shared_build_same_as_direct`,兩種 Python 各跑有、無修補 | 見第 1 條的表 |
| 語法錯堆疊、`sys.modules` 差異、缺匯入、內部名稱改掉 | 自寫腳本 | 見第 2 到 4 條 |
| 啟動速度 | `-c pass` 各 60 次 | 無差別 |

沒有跑全套測試,也沒有讀其他席的報告。臨時目錄(含下載的 Python)已刪除,工作目錄的 `git status` 只有原本就在的改動。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/scripts/shared_build.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/scripts/lumos_tests/test_shared_build.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/docs/lumos-toolchain-knowledge/Systems/測試共用主程式.md`
