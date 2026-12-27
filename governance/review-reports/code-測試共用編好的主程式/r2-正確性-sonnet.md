severity: minor

第二輪複看結論:上一輪兩條重大問題都修好了,我沒有找到重大以上的新問題,有三條次要發現。

## 發現

### F1(次要):修補新加的版本比對那段,開發模式下會讓 S3 變紅
severity: minor
blocking: 否
位置:`scripts/lumos_tests/test_shared_build.py` 的 `t_shared_build_bad_copy_ignored`,`ask` 那段字串。

引句:「for version in (sys.version, '3.99.0 (fake)'): sys.version = version; print(s._pick({str(b.where)!r}, data, 'x') is not None)」

- **失敗場景**:外層設了 `PYTHONDEVMODE=1` 或 `PYTHONWARNINGS=error`,再跑 `-k t_shared_build`。
- **原因**:上一行用 `open(...).read()` 讀主程式、沒有關檔,子程序的標準錯誤多出 `ResourceWarning`。這條斷言要求標準錯誤是空的。
- **修法**:改用 `Path(...).read_bytes()`。我在複本上改了這一處,開發模式下 82 過 0 紅。
- **歸因:有證據的修復回歸**。開發模式下修前 `67 passed, 0 failed`(跑兩次),修後 `81 passed, 1 failed`(跑三次都一樣)。

依據: repro: `PYTHONDEVMODE=1 python3.14 scripts/test_lumos.py -k t_shared_build`
```
✗ S3 同一版 Python 認得這份,別的版本不認  (0, 'True\nFalse\n', "<string>:1: ResourceWarning: unclosed file <_io.BufferedReader name='…/d/prog'>…")
✗ FAILED t_shared_build_bad_copy_ignored(1 條斷言)
81 passed, 1 failed
```

### F2(次要):關掉開關那條路回的「有沒有共用」沒有測試釘住
severity: minor
blocking: 否
位置:`scripts/test_lumos.py` 的 `_share_build`。

引句:「return False, "不共用主程式:設了 LUMOS_TEST_SHARED_BUILD=0"」

- **失敗場景**:把這行的 `False` 改成 `True`,測試照綠(82 過 0 紅)。之後預設切片帶 `LUMOS_TEST_SHARED_BUILD=0` 跑,彙總就不再印哪一片沒共用。
- **同類位置**:「只有 N 支」與 `except` 那兩個提早返回,我照程式判斷也沒有測試釘住它們在彙總端的行為,沒有實跑改壞。
- **為什麼只標次要**:驗收條款 S5 的主要情境(某片做不出共用檔)有釘住。這裡壞了只少一行說明,不影響離開碼。若照「驗收條款抓不住就算重大」從嚴解讀,請編排者自行升級。
- **歸因:有證據的修復回歸(測試缺口)**。修前彙總端看字面前綴,沒有這個布林值;它是這次修補新加的。

依據: repro: 在修後複本把該行 `return False,` 改成 `return True,`,再跑 `python3.14 scripts/test_lumos.py -k t_shared_build`
```
M12 failure says shared rc 0 ['82 passed, 0 failed'] []
```

### F3(次要):啟動時印字但不換行,仍會說共用、實際沒人用到
severity: minor
blocking: 否
位置:`scripts/shared_build.py` 的 `start`。

引句:「where = r.stdout.splitlines()[-1]      # 只取最後一行:有的 Python 啟動時自己會先印字」

- **失敗場景**:`sitecustomize.py` 用 `sys.stdout.write("site hello ")` 印字、不換行。印出的字和路徑黏在同一行,`PYTHONUSERBASE` 變成 `site hello /tmp/…`。
- **結果**:`start` 回「共用」,之後開的 Python 都沒載入 `usercustomize`。只是沒變快,結果仍正確。
- **範圍**:這是上一輪症狀 3「啟動多印字」的剩餘變形,實務上很少見。
- **歸因:有證據的原有漏查**。修前修後結果相同。

依據: repro: `PYTHONPATH=<放上述 sitecustomize.py 的資料夾> python3.14 -B -c "…shared_build.start(暫存, 小程式),再開子程序印 'usercustomize' in sys.modules"`
```
== v1 n:R 共用一份這次編好的主程式        ENV 'site hello /tmp/…'   子程序 False
== v2 n:R (True, '共用一份這次編好的主程式') ENV 'site hello /tmp/…'   子程序 False
```

## 三問

兩版都是在自己臨時目錄裡的固定版本複本上跑,Python 3.14.6。

### ① 上一輪的症狀修好了嗎
| 案例 | 預期 | 修前 | 修後 |
|---|---|---|---|
| 虛擬環境的 Python 跑 `-k t_shared_build` | 跑完、有總數 | 離開碼 1,停在「這個 Python 不載入使用者的啟動檔」,沒有總數 | 82 過 0 紅 |
| `PYTHONNOUSERSITE=1` | 同上 | 同上 | 82 過 0 紅 |
| 拿掉 `SourceLoader.source_to_code = source_to_code` | 變紅 | 67 過 0 紅(照綠) | 79 過 3 紅 |
| 門檻 `<` 改成 `<=` | 變紅 | 67 過 0 紅(照綠) | 79 過 3 紅 |

症狀 3 的其他幾項,是在修後複本上把修法改回舊寫法或拿掉,看測試會不會紅:

| 改壞 | 修後結果 |
|---|---|
| 指紋改回只看 `-X` 參數 | 2 紅,兩邊設定不同卻印 `shared` |
| 改回 `stdout.strip()` | 1 紅,說共用但子程序是 `direct` |
| 拿掉讀回來驗 | 1 紅,函式改名時仍說共用 |
| 彙總端改回看字面 | 1 紅 |
| `path_importer_cache` 改回 `pop` | 4 紅 |

多行啟動輸出與函式改名都已修好;只剩 F3 那個不換行的變形。

### ② 修補有沒有弄壞別的行為
- **正常路徑**:一般 Python 修前 67 過、修後 82 過,0 紅。
- **其他環境**:修後在 `PYTHONNODEBUGRANGES`、`PYTHONSAFEPATH`、`PYTHONOPTIMIZE`、`PYTHONPYCACHEPREFIX` 下都是 82 過。
- **弄壞的**:只有 F1。
- **與這次修補無關**:`PYTHONWARNINGS=error` 時 `t_shared_build_start_failure_is_harmless` 修前修後都紅。
- **回傳值與摘要格式改成兩個值**:讀 `shared_build` 欄位的只有 `_fanout_report`,讀的是同一次執行、同一版寫出的檔。缺檔或缺欄會走預設值;舊的字串格式只有版本混用才會遇到。`cloud_run.py` 和流程檔不讀這欄。
- **`main` 只接 `RuntimeError`**:`OSError`、`ImportError`、`SyntaxError` 會印 traceback、離開碼 1,`start` 取最後一行當原因,行為正常。
- **指紋改看編出來的結果**:版本、最佳化等級、欄位位置三項各自拿掉都會紅。我沒找到兩邊指紋相同、編出來卻不同的設定。
- **編完讀回來驗**:沒找到新的壞法。
- **只取最後一行**:啟動檔在結束時多印一行時,修前說共用但沒人用到;修後改說不共用(原因顯示為 `IndexError`),比修前安全。

### ③ 同一案例修前修後,與選例夠不夠
- **同案例比對**:見上表與三條發現。
- **修復選例**:涵蓋了症狀。我另做 16 個改壞,除 F2 那一個外都會紅。
- **保留選例**:少了開發模式環境(F1),以及切片加關閉開關時彙總端的行為(F2)。
- **新測試會不會怎麼改都綠**:改用 `sys._base_executable` 與稽核事件後不會。匯入那條有「不共用時看得到重新編譯」的對照;拿掉匯入掛鉤、或執行器自己那次 `install`,都會紅。

## 證據、固定席與角色卡
- 誤報: E33cf863ebfa7, E4a1184a3eb86, E701763af3ddb, Edad45baf3dbb 理由:`scripts/shared_build.py` 這幾處開檔都在 `with` 區塊裡。
- **棧別三題**:Efd5da2dd1c6e、E876b46d7022a、Eec3e726527a6 作者答「不適用」,我查證後同意。沒有非同步程式,也不連網路;唯一的子程序有 300 秒上限,整份讀檔前先比大小。
- **收成規則提示**(讀 JSON 摘要沒驗形狀):誤報。測試是拿 `.get` 的結果跟完整的預期值比,形狀不對就會紅。
- **固定席**:
  - `測試假綠形態` 的合約:新斷言有前置與對照,改壞會紅,沒有破壞。
  - `測試執行器`:筆記已同步。
  - `lumos-cli-read`、`bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`design-loop`、`arch-alignment-lens`:這次修補沒碰 `scripts/lumos`,也沒改它們宣稱的行為,不影響。
- **be-api-compat**:`start` 回傳值與摘要欄位改了型別,唯一的讀者同步改了。
- **be-authz**:不適用,這次沒有端點或資料權限。

我自己那層臨時目錄已刪除,沒有改動被審 repo 的任何檔。
