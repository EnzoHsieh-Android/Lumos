severity: minor

資安席三類沒有 blocker 或 major。上一輪兩條重大問題我實跑確認已修好。另有 2 條 minor,都不擋。

## 發現

### F1:`start()` 取到的路徑沒核對是不是這一輪暫存底下(推論)

引句:「where = r.stdout.splitlines()[-1]      # 只取最後一行:有的 Python 啟動時自己會先印字」

file: `scripts/shared_build.py:154`

severity: minor

blocking: 否

依據: repro: 在臨時目錄放 `sitecustomize.py`,內容是 `import atexit; atexit.register(print,'zz-1')`,設 `PYTHONPATH` 指過去後呼叫 `start()`。修後回 `(True, '共用一份這次編好的主程式')`,但 `PYTHONUSERBASE` 被設成相對路徑 `zz-1`,不在本輪暫存裡。

歸因: 未判定。「回報說共用、路徑卻不對」修前就有:啟動時印 `hello`,修前的 `PYTHONUSERBASE=hello`。這個結束時印字的形狀在修前是正常的,修後才會取錯,但只限構造出來的字串。

- 一般的結束時印字不會中招。印 `bye` 或空行,修後都回「不共用主程式:IndexError」,是安全退回。
- 這兩個案例修前能共用,修後變成不共用,只影響速度。配對案例的 preserve 沒有涵蓋「結束時多印字」。
- `install()` 只解析資料夾名字,最後一行長得像 `x-<數字>` 就會通過。
- 相對的 `PYTHONUSERBASE` 會依子程序的工作目錄解析,那裡若有 `usercustomize.py` 就會被載入。

攻擊路徑(寫不成立,所以只列推論):
- 誰:能讓編譯子程序在結束時印出特定字串的人。
- 從哪:sitecustomize、`.pth` 之類的啟動檔。
- 送什麼:`x-1` 形狀的最後一行。
- 拿到什麼:之後的子程序依工作目錄找啟動檔。能放這種啟動檔的人本來就能執行任意碼,照平常操作也碰不到。

縱深建議:`install()` 之前核對 `os.path.dirname(where) == str(box)`,不符就回「不共用」。

### F2:修補後的一條斷言用「主程式」三個字判斷,暫存路徑含這三個字就會紅(不屬資安三類,第②問順帶回報)

引句:「and "主程式" not in r.stdout, (r.returncode, seen, r.stdout[-400:]))」

file: `scripts/lumos_tests/test_shared_build.py:305`

severity: minor

blocking: 否

依據: repro: `TMPDIR` 路徑含「主程式」(本席臨時目錄就含),跑 `-k t_shared_build`。修後一般、`PYTHONNOUSERSITE=1`、虛擬環境三種都是 81 過 1 紅。失敗訊息裡看得到是彙總印出的工作目錄路徑命中。

歸因: 有證據的修復回歸。同一個 `TMPDIR`,修前一般環境 67 過 0 紅(修前比的是「不共用主程式」)。把修後的副本改回比「不共用主程式」,三種環境都是 82 過 0 紅。

攻擊路徑:無,是測試誤紅,不會放過任何東西。平常的 `TMPDIR` 不含這三個字。

## 三類(整份改動都看過)

- **①提示注入:已看,無。** 機讀摘要多出的 `shared_build` 是「真假值加一句話」。這句話是固定文字、支數、例外訊息或編譯子程序錯誤輸出的最後一行。
  - 它只印到測試輸出、CI 分片記錄和 `--json-summary` 檔。
  - 切片彙總寫的合併摘要(`tot`)不收這一欄。
  - 我沒看到它進帳本或派工詞的路徑,也沒有外部可控的來源。
- **②讀寫與執行越界:已看,只有 F1(推論)。**
  - 編完讀回來驗那一步走 `_pick`:比指紋、`marshal.loads`、改檔名,沒有 `exec`,不會執行主程式內容。
  - 寫入都在本輪的 `box` 底下,子程序用參數陣列呼叫,沒有 shell。
  - 修補差異和完整快照的新增行,我掃了信箱、常見密鑰格式、`/Users`、`/private`、`/home` 路徑,零命中。
- **③非刻意繞過:已看,無。**
  - 執行器只在 `PYTHONUSERBASE` 的上層名字以 `gctl-run-` 開頭時拿掉它,使用者自己設的值保留。
  - `_SB_DROP` 只作用在新測試開的子程序。
  - 繼承到 `LUMOS_TEST_SHARED_BUILD=0` 只會變慢,測試支數不變,結尾也會講。
  - 虛擬環境下改用底層 Python 跑新測試,覆蓋是增加的。

## 三問

版本:修前 `3c6a64159`,修後 `f12921f6f`,各取固定版本到本席臨時目錄,Python 3.14.6。指令是 `python3.14 scripts/test_lumos.py -k <關鍵字>`。

### ① 原問題的修復效果有何行為證據?

| 輸入 | 預期 | 修前 | 修後 |
|---|---|---|---|
| `PYTHONNOUSERSITE=1` 跑 `-k t_shared_build` | 跑完、有總數 | rc=1,只印「這個 Python 不載入使用者的啟動檔」,沒有總數 | 跑完有總數。原樣 81/1(紅的是 F2),改掉 F2 那條後 82/0、rc=0 |
| 虛擬環境的 Python 跑同一條 | 同上 | 同上,rc=1 沒有總數 | 同上,82/0、rc=0 |
| 把 `SourceLoader.source_to_code = source_to_code` 換成 `pass` | 測試變紅 | 67/0,照綠 | 79/3,紅在匯入用共用檔的三條 |
| 把 `count < _SHARE_MIN` 改成 `<=`(`-k t_shared_build_runner`) | 變紅 | 19/0,照綠 | 18/3,紅在 10 支那幾條 |
| 編的時候沒設、跑的時候設 `PYTHONNODEBUGRANGES=1` | 照平常編 | `shared` | `direct` |
| 每支 Python 啟動時印 `hello` | 說共用就真的用到 | 說共用,`PYTHONUSERBASE=hello` | 說共用,路徑在本輪暫存內 |
| 直接執行時看 `sys.path_importer_cache` | 兩邊相同 | 不共用 `None`,共用 `absent` | 兩邊都是 `None` |

- 上一輪三條症狀裡,兩條重大的都確認修好。
- 次要那條的「內部函式改名」和「彙總靠字面判斷」,我只確認修後對應的測試通過(S4、S5 第 1 片),沒有另做修前對照,所以這兩項的修前後差異未判定。

### ② 修補處的正常、錯誤、相鄰路徑是否仍成立?

- **正常路徑:** 一般、`PYTHONNOUSERSITE=1`、虛擬環境跑 `-k t_shared_build`,改掉 F2 那條後都是 82/0。
- **錯誤路徑:** 暫存不能寫、主程式不存在、編譯有警告、虛擬環境、內部介面不見,這些案例在同一輪裡都通過。
- **相鄰路徑:** 清掉繼承值、保留使用者自設值的 S6 案例通過。
- **例外:** 兩處小退化,就是 F1 的「結束時印字改成不共用」和 F2。
- 我沒跑整套測試,也沒跑 Linux 或 CI。

### ③ 新發現的同一案例在修前、修後各是什麼結果?

- **F1:** 啟動時印 `hello`,修前路徑錯、修後正確。結束時印 `zz-1`,修前路徑正確、修後錯。結束時印 `bye` 或空行,修前能共用,修後安全退回不共用。
- **F2:** 同一個含「主程式」的 `TMPDIR`,修前綠、修後紅。

沒看到與這次修補無關、需要另外回報的資安舊問題。

本席臨時目錄 `/tmp/lumos-seat-work/code-測試共用編好的主程式/資安-sonnet` 已刪。被審 repo 的 `git status` 跟開工時一樣,我沒改任何檔。
