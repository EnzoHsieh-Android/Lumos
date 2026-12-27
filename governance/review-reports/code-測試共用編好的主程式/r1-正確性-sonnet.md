severity: major

## F1 匯入那一半的共用沒有任何測試守著:整行拿掉,測試全綠
severity: major
blocking: 是

位置:`scripts/shared_build.py` 的 `install()` 最後一行;`scripts/lumos_tests/test_shared_build.py` 的 `t_shared_build_changed_program_wins`、`t_shared_build_bad_copy_ignored`。

引句:「SourceLoader.source_to_code = source_to_code」

引句:「check("S2 匯入改過的複本 → 跑到改過的", got == (0, f"2 {bad}\n", ""), got)」

- **改壞方式**:刪掉 `SourceLoader.source_to_code = source_to_code` 這一行,匯入時就完全不用共用檔。`-k t_shared_build` 仍是 67 過、0 紅。
- **為什麼抓不到**:「真的用到了共用檔」只有直接執行那條路在驗(靠堆疊層數)。所有走匯入的斷言,不管有沒有掛上,結果都一樣:
  - S2 匯入沒改過與改過的複本
  - S3 指定最佳化等級
- **影響**:計劃〈範圍〉第 1 點明寫「直接執行或匯入它時都用那一份」。這一半可以因改壞或 Python 改版而悄悄失效。後果是變慢,不會跑錯程式。
- **測試前置不足**:S2 與 S3 的匯入案例沒有「共用路真的走到」的前置斷言,屬於「現場走不到被測分支」那一型。
- **修法方向**:匯入案例加一個正向斷言,例如在子程序裡把 `_pick` 包一層、記錄有沒有回非 None,或計數內建 `compile` 有沒有被叫到。

依據: repro: 在 repo 的拷貝裡 `sed -i '' '/^    SourceLoader.source_to_code = source_to_code$/d' scripts/shared_build.py && python3.14 scripts/test_lumos.py -k t_shared_build`
```
no_source_hook 0 ['67 passed, 0 failed'] []
```
(這是我的變異腳本的輸出行:變異名、離開碼、總結行、紅的斷言。)

## F2 共用跟直接執行還有三個看得見的差別,目前都沒有實際受害者
severity: minor
blocking: 否

引句:「g.update(__spec__=None, __package__=None, __cached__=None, __loader__=SourceFileLoader("__main__", me.path))」

- **atexit**:直接執行時,主程式跑完後 Python 會把 `__main__` 的 `__file__`、`__cached__` 拿掉,atexit 回呼看不到;共用時兩個都還在。
- **超出堆疊頂的警告**:頂層附近 `warnings.warn(..., stacklevel=3)`,直接執行標成 `<sys>:0`;共用時標成 `usercustomize.py:77: ... exec(me.code, g)`。
- **`sys.path_importer_cache[__file__]`**:直接執行是 `None`,共用時沒有這個鍵。

`scripts/lumos` 裡 `atexit`、`stacklevel` 都查不到,所以現在不會讓任何測試結果不同。S1 寫「相同」,計劃只揭露了堆疊多幾行與遞迴深度少 4 層。建議在計劃〈實務隱患〉補一句。

依據: repro: 假主程式註冊 atexit 印 `"__file__" in globals()` 與 `"__cached__" in globals()`,共用與不共用各跑一次
```
['atexit'] DIFF
 off= (0, 'atexit False False\n', '')
 on = (0, 'atexit True True\n', '')
```

## 其他查過、沒發現問題的
- **改壞的主程式跑到好的那份**:沒找到任何路徑。兩條路都是讀實際內容算指紋。唯一例外是 Python 自己的 `__pycache__`,計劃已寫明。
- **小實驗結果相同**:`multiprocessing` 的 spawn 與 fork、pickle、`inspect.getsource`、`runpy.run_path` 自己,兩邊輸出一致。
- **系統的 `/usr/bin/python3`(3.9)**:它跟 3.14 共用同一個使用者套件路徑,會載到這份啟動檔。版本判斷讓它不做事,實跑沒有多印任何字。
- **`PYTHONNODEBUGRANGES`**:它不會出現在 `sys._xoptions`,所以指紋沒算到它。實跑兩邊的錯誤堆疊都沒有看到欄位標記,沒觀察到差別。
- **其他變異**:拿掉下列任一項,測試都會紅:`__package__`、`-P` 分支、`realpath`、最佳化等級判斷、警告判斷、共用檔指紋、彙總那句、機讀欄位、環境變數清除、關鍵字條件、本體條件。
- **其他沒翻紅的變異**:拿掉 `sys.path_importer_cache.pop`、`sys.path_hooks.remove` 或版本判斷也全綠。我講不出實際受害情境,不另列。

## 後端卡與棧別表態
- **be-api-compat**:機讀摘要只多一欄 `shared_build`,彙總端用 `.get(...) or ""` 讀,缺欄照常。沒有問題。
- **be-authz**:沒有端點或資料授權,不適用。
- **py-eventloop**:同意不適用。
- **py-external**:同意。唯一的子程序有 300 秒上限,逾時會被接住、照平常跑。
- **py-memory**:同意。編譯在子程序,執行器只多掛兩個鉤子。
- **併發類**:範圍外。

## 證據包
誤報: E63b4c91edd13, E6a59efe0b6cc, E50e31e9bc517, E0e09c4ecbf07 理由:資源題命中的是 `scripts/shared_build.py` 的讀寫檔,我讀原文看到都用 `with open(...)`,出錯或提早返回都會關檔。

`Efd5da2dd1c6e`、`E876b46d7022a`、`Eec3e726527a6` 已在上面三題棧別表態回答。

## 固定席
- **測試假綠形態**:新測試大多有「★前置★」斷言;匯入路徑缺,見 F1。
- **guard-kill、bound-tests-gate**:它們用 `-k` 挑測試,執行器這時不開共用;改壞的複本內容不同,本來也不會用共用檔。不受影響。
- **測試執行器**:`-k`、`--list`、切片的行為沒被改壞。
- **lumos-cli-read、lumos-cli-lifecycle、design-loop**:`scripts/lumos` 只在 `ANCHOR_FILES` 清單多一行,合約行為不受影響。
- **arch-alignment-lens**:只牽連測試總檔的接線,我沒看到行為影響。

我的臨時目錄已刪除,被審 repo 沒有改動。只跑了 `-k t_shared_build`。

最高 severity:major
