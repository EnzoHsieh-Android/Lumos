severity: minor

三條都不擋。四件要修的事,主要情境都修好了;剩下一個沖輸出的邊角跟直接執行不同、一句說明寫得比行為窄、兩處新行為沒有測試守。

## 逐件結果

| 件 | 結果 | 修前 → 修後(實測) |
|---|---|---|
| ①併成一條收時順序反過來 | 一般情況解決 | 「stderr 設成 None、stdout 還有東西沒沖」這個情境,修前與直接執行不同、修後相同。拿掉沖出或把順序對調,測試各紅 3 條。邊角見發現 1 |
| ②指紋變慢、模組留著 | 解決 | 主程式開 `--version` 中位數 420 ms → 365 ms。5 MB 指紋 16 ms → 2 ms。內容不符時修前殘留 `_sha2`,修後沒有。不符的複本跟不共用差不多(1516 ms 對 1504 ms) |
| ③`__loader__` 填錯測試照綠 | 解決 | 把 name 或 path 改錯,`t_shared_build_same_as_direct` 都紅 |
| ④說明寫得比程式滿 | 大致解決 | 剩一句,見發現 2 |

**沒弄壞的部分**:
- 反覆載入又拿掉 `_hashlib` 之後,hashlib、hmac(含錯誤演算法的例外類型)、pbkdf2、ssl、secrets、uuid 的結果跟直接執行相同。
- 兩條執行緒各跑 3000 次(一條算指紋、一條重新匯入 hashlib 與 hmac),0 個錯誤。
- 子執行緒還在寫、管線另一端已關(有例外與沒例外兩種),離開碼和行數相同。
- 資安:啟動時現在會多執行 `PYTHONPATH` 上的假 `_hashlib.py`。修前假 `_sha2.py` 就會被執行(這支在本機不是內建模組),能控制這個路徑的人本來就能跑任意程式,所以我不列為發現。

## 發現 1:沖輸出只接 `Exception`,CPython 是什麼都清掉

severity: minor
blocking: 否
引句:「finally:        # Python 直接執行一個檔時,跑完會先沖出輸出再印例外;叫 runpy 的那條路不會」

依據: repro: 下面兩個實測(修後版本,`scripts/shared_build.py` 第 86–90 行)

`flush()` 丟出不屬於 `Exception` 的東西(`KeyboardInterrupt`、`SystemExit`、`GeneratorExit`)時,直接執行會忽略它,再照原本的例外走。共用時它會蓋掉原本的結果。

實測 A,不用怪物件:輸出管線塞滿、結束時卡在沖出,這時按 Ctrl-C。子程式是 `sys.stdout.write("x"*100)` 加往 stderr 印一行 ready,父行程先把管線灌滿,收到 ready 後送 SIGINT,再把管線讀空。
```
direct 0 []
old 120 ['KeyboardInterrupt:']
new -2 ['KeyboardInterrupt']
```
直接執行正常結束(0),修後變成被 SIGINT 結束。修前是 120,也跟直接執行不同,但修後是另一種不同。

實測 B,原本的例外整個不見。程式把 `sys.stdout` 換成 `flush` 會丟例外的物件,再 `raise RuntimeError("boom")`:
```
['flushSE', 'boom'] NEW-DIFF old-same
   direct (120, ['RuntimeError: boom', 'Exception ignored while flushing sys.stdout:', 'SystemExit: 7'])
   old    (120, ['RuntimeError: boom', 'Exception ignored while flushing sys.stdout:', 'SystemExit: 7'])
   new    (120, ['Exception ignored while flushing sys.stdout:', 'SystemExit: 7'])
['flushKI', 'exit'] NEW-DIFF old-same
   direct (120, ['Exception ignored while flushing sys.stdout:', 'KeyboardInterrupt: '])
   new    (-2,  ['SystemExit: 5', '', 'During handling of the above exception, ...', 'KeyboardInterrupt', ...])
```
單獨重現:寫一支 `__main__` 區塊裡做 `sys.stdout = B()`(`B.flush` 丟 `SystemExit(7)`)再丟 `RuntimeError("boom")` 的程式,用 `python3.14 scripts/shared_build.py <box> <程式>` 編好,比較帶與不帶 `PYTHONUSERBASE=<box>/shared-*` 的輸出。直接執行印得出 `RuntimeError: boom`,共用時印不出來。

失敗場景:目前的主程式大概碰不到,需要換掉 stdout,或剛好在卡住的沖出時被中斷。建議改成 `except BaseException`,跟 `flush_io` 一致。我沒有讀到 `pythonrun.c` 原文,「CPython 什麼都清掉」是由上面直接執行的行為確認的。

## 發現 2:`sys.path_hooks` 多留鉤子的情況,說明寫窄了

severity: minor
blocking: 否
引句:「內容不符或共用檔壞掉而照平常編的那一次」

依據: repro: `PYTHONUSERBASE=<box>/shared-* python3.14 -c 'import sys; print([h.__name__ if hasattr(h,"__name__") else h for h in sys.path_hooks])'`
```
['main_hook', 'zipimporter', 'path_hook_for_FileFinder']   # 共用
['zipimporter', 'path_hook_for_FileFinder']                # 不共用
```
跑別的腳本檔也一樣(`main_hook 3` 對 `zipimporter 2`)。

事實是只有「真的接手了主程式」那一次才會拿掉鉤子。測試裡大量的 `-c`、`-m`、別的腳本全都留著它,不只是內容不符或壞檔。`Systems/測試共用主程式.md` 的「已知差別」清單也是同一個寫法。行為本身無害,應改的是這句話。

## 發現 3:「兩條輸出各自忽略失敗」沒有測試守

severity: minor
blocking: 否
引句:「跑完照樣先沖標準錯誤再沖標準輸出,沖不出去就忽略」

依據: repro: 在臨時 clone 把迴圈改成一個 `try` 包 `sys.stderr.flush(); sys.stdout.flush()`,跑 `-k t_shared_build_same_as_direct`
```
M3一個try包兩個 t_shared_build_same_as_direct 0 ... 25 passed, 0 failed
```
失敗場景:之後有人這樣簡化,`sys.stderr = None` 時 stdout 就不沖了,順序又反過來,測試照綠。`closed` 那一格的 stdout 已經關掉,分不出差別。補一格「stderr 設成 None、stdout 開著有內容」即可。

## 發現 4:改回只用 `_sha2`,測試全綠

severity: minor
blocking: 否
引句:「跟 hashlib 一樣先用 OpenSSL 的(有硬體加速,主程式算一次 3 毫秒,_sha2 要 25)」

依據: repro: 在臨時 clone 把 `from _hashlib import openssl_sha256 as sha256` 換成 `raise ImportError`
```
M9只用_sha2 t_shared_build_same_as_direct       25 passed, 0 failed
M9只用_sha2 t_shared_build_changed_program_wins 10 passed, 0 failed
M9只用_sha2 t_shared_build_bad_copy_ignored     20 passed, 0 failed
M9只用_sha2 t_shared_build_startup_state         9 passed, 0 failed
```
失敗場景:啟動變慢兩成的退步會再回來,沒人發現。要守可以加一條:有 OpenSSL 時,斷言 `_digest` 走的是 `_hashlib`。

## 跑過什麼
- 讀完整份差異、`shared_build.py` 修後版與相關測試。
- 修前、修後、直接執行三方對照:各種沖出情境、SIGINT 卡在沖出、crypto 模組、執行緒、假模組、`runpy` 先載入(修後主程式看不到 `runpy`,跟說明一致)、啟動耗時。
- 臨時 clone 裡,經 `lockf` 逐支跑 `-k`:基線三支全過(25、10、20),再做 8 種改壞。其中無沖出、順序對調、name 錯、path 錯、不收模組、無視原本已載入,都會紅。
- 臨時目錄已用字面路徑刪掉;repo 沒改,`git status` 是乾淨的。

## 沒驗到
- 沒有 OpenSSL 的真實 Python(只模擬),也沒試 FIPS 或損壞的 OpenSSL 設定。
- Linux 與 Windows 沒跑;沒跑整套測試,三支 `real_program` 測試也沒跑。
- 沒逐行對 CPython 原始碼。
- 沒重驗計劃裡的雲端量測編號、第四輪的條數,以及 `exec_module` 載入語法錯檔那一句。
