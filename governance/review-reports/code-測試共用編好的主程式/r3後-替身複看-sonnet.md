severity: minor

沒找到會跑錯程式、或讓現有測試結果跟平常不同的洞。下面五條都是 minor。已知差別（呼叫堆疊多一段、遞迴少一層、結束時的回呼看得到 `__file__` 等）沒有重複報。環境是 macOS、Homebrew 的 Python 3.14.6。

## 1. 啟動檢查的探針會把「沒掛上攔截點」判成「有走共用」
severity: minor
引句：「'usercustomize' in sys.modules and 'main_hook' not in str(sys.path_hooks))」

**重現**：在複本把 `sys.path_hooks.insert(0, main_hook)` 改成 `pass`（完全不共用），再跑 `-k t_shared_build_real_program_same_both_ways`：
```
✓ ★前置★ 共用那邊真的用到共用檔
✓ S1 真的主程式 --help:兩邊逐字相同   （hook-api、lint、show、打錯指令也全綠）
✗ S2 別的資料夾裡改過的複本 → 跑到改過的那份  LUMOS-HOOK-ZZZ: 2
8 passed, 1 failed
```
**影響**：
- 只要啟動檔載入了、但 `install()` 中途出錯（例外會被吞掉），探針就回報「有走共用」。前置檢查照綠，五條「兩邊逐字相同」實際是直接執行比直接執行。
- 整支測試這次仍然紅，靠的是 S2 那條「不該走共用」被同一個誤判弄紅，算是碰巧。
- 修補前的寫法（看 `_ready`）需要正面證據，這版改弱了。
- 建議改用正面證據，例如像假主程式那樣數呼叫堆疊層數。

## 2. 帶 `-x` 時，共用與直接執行跑的不是同一段程式
severity: minor
引句：「code = _pick(where, f.read(), path)」

**重現**：`python3.14 -x prog flags`，假主程式的第一行是 `import sys, os`。
```
直接執行：離開碼 1，NameError: name 'sys' is not defined
共用：    離開碼 0，正常印出
```
**影響**：`-x` 會略過第一行，共用那份沒有略過。真的主程式第一行是 shebang，結果不受影響，也幾乎沒人用 `-x`。要修的話，`sys.flags` 沒有這一項，可看 `sys.orig_argv`，或直接寫進已知差別。

## 3. 「不多載入模組」還有兩種情況不成立
severity: minor
引句：「for name in ("runpy", "_sha2"):     # 替身與算指紋用的;直接執行時沒有」

**重現**：
- **啟動時就載入過 `runpy`**：`sitecustomize` 寫 `import runpy`，再跑 `prog modsall`。直接執行的 `sys.modules` 有 `runpy`，共用的沒有。原因是替身蓋掉真的那個之後又被 pop 掉。註解裡「直接執行時沒有」在這種環境不成立。
- **大小相同、內容改過的複本**：`_pick` 回 None，不會走到替身那段清理。共用比直接執行多一個 `_sha2`（實測差集 `{'_sha2'}`）。
- **`-X importtime`**：走共用時清單多一行 `_sha2`。

**影響**：實務上幾乎碰不到，主程式不會靠 `_sha2`。要修可以在掛替身前記下原本的 `runpy` 再放回去，並在 `_pick` 不論成敗都收掉自己載入的 `_sha2`。

## 4. `-i` 跑完後，`__file__` 還留著
severity: minor
引句：「g.update(__file__=self.path, __spec__=None, __package__=None」

**重現**：`python3.14 -i prog x`，接著輸入 `print('__file__' in globals())`。直接執行印 `False`，共用印 `True`。主程式結束後仍在跑的非 daemon 執行緒，結果也一樣。

**影響**：已知差別只寫了「結束時才跑的回呼」，沒涵蓋 `-i`。目前主程式碰不到。可在 `exec` 之後 pop 掉，或把那句已知差別補寬。

## 5. 測試說明宣稱「`__spec__` 沒清會紅」，實際不會
severity: minor
引句：「翻紅釘:sys.path[0] 沒擺回去、__spec__ 沒清、檔名沒換 → env 那幾條紅」

**重現**：拿掉 `g.update` 裡的 `__spec__=None, `，跑 `-k t_shared_build`，結果 `110 passed, 0 failed`。

**影響**：新寫法直接用現成的 `__main__`，它的 `__spec__`、`__package__` 本來就是 None，所以這一項是多餘的。行為沒有錯，只是說明過時了。

## 跑過什麼
所有實驗都在 `mktemp -d` 建的複本裡做，做完已用字面絕對路徑刪除。工作目錄沒有改動，`git status` 只有原本就在的項目；`governance/review-reports` 沒有讀，複製時也排除了。

**替身 vs 直接執行**（同一支假主程式，比離開碼、stdout、stderr）：
- **相同**：
  - `SystemExit` 的 0、3、None、True、字串、list、256、-1、2**70、1.5
  - atexit、threading、asyncio、訊號處理
  - multiprocessing 的 spawn、forkserver、fork，`ProcessPoolExecutor`、`InterpreterPoolExecutor`
  - pickle `__main__` 裡的類別
  - 主程式自己 `import runpy`／`run_path`／`run_module`／跑資料夾、`import hashlib`
  - 把自己再開一次加 `execv`、標準輸入
  - `-m pdb`、`-m trace`、`-m cProfile`、`-c`、`-m this`
  - `-W error`、`-X dev`、`-X tracemalloc`、`-P`、`-E`、`-bb`、`-B`、`-u`、`-X frozen_modules=off`、`-X warn_default_encoding` 下的 flags、警告、模組清單
- **有差**：`-x`（第 2 條）、`-i` 的 `__file__` 與晚結束的執行緒（第 4 條）、預先載入 `runpy`（第 3 條）。
- **有差但屬已知**：KeyboardInterrupt、`-W error`、`-i` 的呼叫堆疊多一段。離開碼相同。

**替身會不會殘留**：
- `-c`、標準輸入、改過的複本：`sys.modules` 裡沒有 `runpy`。
- `-m`：是真的 `runpy` 模組。
- `-i` 走共用後 `import runpy`：拿到真的那個。
- 執行器自己的程序不掛攔截點（`starting=False`）。
- 放替身到被叫之間沒有找到可出錯又讓程序繼續跑的路徑。

**內容比對**：`_key`、`_pick` 的邏輯沒有改弱，只換了 `sha256` 的匯入來源。同大小同時間改一個字的複本跑到改過的那份。在啟動途中換掉檔案，也跑到換過的內容。

**改壞測試**（基準 `-k t_shared_build` 為 110 passed, 0 failed）：

| 改壞方式 | 結果 |
|---|---|
| 不收 `runpy`／`_sha2`、只收其中一個 | 各紅 2 條 |
| 拿掉 `find_spec` | 紅 1 條 |
| 不換 `co_filename` | 紅 1 條 |
| `sha256` 改回從 `hashlib` 匯入 | 紅 2 條 |
| `install` 改回從 `importlib` 匯入 | 紅 1 條 |
| 替身改用 `importlib.machinery` | 紅 30 條 |
| 不設 `__file__` | 紅 10 條 |
| 不清 path 快取 | 紅 4 條 |
| `-P` 不刪 `sys.path[0]` | 紅 1 條 |
| 不清 `__cached__` | 紅 5 條 |
| 不清 `__spec__` | 全綠（第 5 條） |
| 不掛攔截點 | 紅 13 條（另見第 1 條） |

**Linux 假紅**：沒有 Linux 環境，只讀了程式和 CI 流程檔（ubuntu-latest 加 setup-python 3.14），**沒有實測**。推論上沒看到會假紅的地方：兩邊用同一組環境變數，listdir 那條兩邊都會把路徑列完。這一項要以 PR 的 CI 結果為準。
