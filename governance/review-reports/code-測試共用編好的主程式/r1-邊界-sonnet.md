severity: major

# 邊界席報告(code-測試共用編好的主程式 r1)

## F1:虛擬環境或停用使用者目錄的 Python 跑測試,整個測試程序被直接結束

severity: major
blocking: 是

位置:`scripts/shared_build.py` 的 `_build`(第 125 行),以及 `scripts/lumos_tests/test_shared_build.py` 的 `_SbBox.__init__`。

引句:「raise SystemExit("這個 Python 不載入使用者的啟動檔(虛擬環境,或停用了使用者目錄)")」

引句:「self.where = Path(self.mod._build(str(self.dir), str(self.prog)))」

- **觸發輸入**:用 venv 的 Python 跑測試,或環境帶 `PYTHONNOUSERSITE=1`。
- **走到哪裡**:`_SbBox` 的守門只看平台與 Python 版本,接著在測試程序裡直接呼叫 `_build`。`_build` 丟的是 `SystemExit`,執行器每支測試只接 `_SrcOnly`、`TestTimeout`、`Exception`,接不住它。
- **結果**:整個程序就地結束。其後的測試全部沒跑,沒有通過與失敗總數,機讀摘要也寫不出來。整套切片時,挑到這幾支的那一片會整片中斷。
- **跟合約的衝突**:計劃把虛擬環境當成支援的退回情境(S4:「照平常跑完、離開碼不變」)。執行器的 `start()` 這條路確實退得回去,但新測試把整輪弄死了。
- **修法方向**:`_SbBox` 遇到 `not site.ENABLE_USER_SITE` 時丟 `_SrcOnly`。

依據: repro: `python3.14 -m venv --without-pip venv && ./venv/bin/python scripts/test_lumos.py -k t_shared_build`(在本機另外 clone 的複本裡跑)

```
rc=1
lumos 測試(7 案例)
這個 Python 不載入使用者的啟動檔(虛擬環境,或停用了使用者目錄)
```

輸出到此為止,7 支一支都沒有結果。`PYTHONNOUSERSITE=1 python3.14 scripts/test_lumos.py -k t_shared_build_same` 的輸出相同。

## F2:門檻「剛好 10 支就共用」沒有任何測試看著

severity: minor
blocking: 否

位置:`scripts/test_lumos.py` 的 `_share_build`。

引句:「if count < _SHARE_MIN:」

測試用到的支數是 9、12、24,那個剛好 10 支的案例帶了 `-k`,本來就不共用。把 `<` 改成 `<=` 之後測試照綠。後果只是慢一點,結果不會錯。

依據: repro: 在複本裡把 `count < _SHARE_MIN` 改成 `count <= _SHARE_MIN`,再跑 `python3.14 scripts/test_lumos.py -k t_shared_build`

```
rc=0
67 passed, 0 failed
```

## F3:指紋沒分辨用環境變數 `PYTHONNODEBUGRANGES` 編出來的版本

severity: minor
blocking: 否

位置:`scripts/shared_build.py` 的 `_key`。

引句:「how = (sys.version, sys.flags.optimize, "no_debug_ranges" in sys._xoptions)」

`_key` 的說明寫「要不要留欄位位置」會分辨,實際只認 `-X no_debug_ranges`,不認同效果的環境變數。執行器帶著這個變數開跑、某支子程序把它清掉時,子程序仍會採用沒有欄位位置的那份,錯誤堆疊少了 `^^^^` 標記,跟直接執行不同。實務上很少有人設這個變數。

依據: repro: `start()` 在 `PYTHONNODEBUGRANGES=1` 下編,再用不帶該變數的環境跑一支會丟例外的假主程式

```
direct:    return 1 + a.nope.x
                      ^^^^^^
           AttributeError: 'NoneType' object has no attribute 'nope'
shared:    return 1 + a.nope.x
           AttributeError: 'NoneType' object has no attribute 'nope'
```

## 實驗跑過、兩邊離開碼與標準輸出一致的邊界

- **主程式內容**:CRLF、單獨 CR、BOM、latin-1 編碼宣告、結尾沒換行、空檔、有無 docstring、模組層型別註記、pickle、multiprocessing spawn。
- **路徑**:空白、中文、連字號、200 字元長、冒號、引號、`{}$`、`./prog`、`b/../prog`、雙斜線、相對的符號連結。
- **暫存目錄名**:含連字號、空白、中文,都能共用。
- **環境與旗標**:`LANG=C`、`PYTHONUTF8=0`、空的 `HOME`、沒有 `HOME`、`PYTHONNOUSERSITE` 空字串與 1、`-b`、`-B`、`-E`、`-I`、`-s`、`-S`、`-Werror`、`-X dev`、`-m`。
- **`PYTHONIOENCODING` 設成 ascii、utf-16、big5**:暫存路徑含中文時,`start()` 回「不共用」加原因,有安全退回。
- **其他直譯器**:系統的 3.9 與 Homebrew 的 `python3` 都會載入這支 `usercustomize`(框架版的使用者目錄不分版本號)。3.9 靠版本判斷擋住,沒有多印字。
- **`-x`(跳過第一行)**:共用時不會跳過那一行,跟直接執行不同。沒有實際使用情境,不列為發現。

## 證據與表態

誤報: E63b4c91edd13, E6a59efe0b6cc, E50e31e9bc517, E0e09c4ecbf07 理由:四處都是 `with open(...)`,例外與提早返回時都會關檔。

- **py-eventloop(E:Efd5da2dd1c6e)**:同意不適用。
- **py-external(E:E876b46d7022a)**:同意不適用。編譯子程序有 300 秒上限,逾時會被接住並退回照平常。
- **py-memory(E:Eec3e726527a6)**:同意。多片同時編譯的記憶體高點,計劃裡已寫明。
- **併發類**:範圍外。

## 圖譜固定席

- **測試執行器**:受 F1 影響。
- **測試假綠形態**:沒有看到違反。新測試有前置斷言證明現場成立。
- **lumos-cli-read、guard-kill、lumos-cli-lifecycle、design-loop**:主程式只在簽章清單多一行,不碰這幾篇的合約。
- **bound-tests-gate**:用 venv 的 Python 跑到綁定的 `t_shared_build_*` 時會紅(F1),其他合約不受影響。
- **其餘只列名的節點**:改動沒碰到它們描述的判斷邏輯。

## 清理

已刪除我自己的 `/tmp/lumos-seat-work/code-測試共用編好的主程式/邊界-sonnet`,沒有動被審 repo。系統暫存裡還有一些 `gctl-run-*`,我無法確認是不是自己建的(同時有別的測試在跑),沒有刪。
