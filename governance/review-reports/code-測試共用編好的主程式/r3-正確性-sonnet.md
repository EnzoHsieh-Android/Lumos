severity: clean

這一輪沒有發現要報的問題。給我的三個上一輪症狀都修好了,三點核對都成立。派工說上一輪有五條,我只拿到三個症狀,另外兩條沒有獨立判定。

## 三點核對

以下實驗都在我自己的臨時目錄跑,固定版本是 `ae8b1b94`,Python 3.14.6,macOS。

### A. 改壞、換掉、放別處的主程式,跑到的一定是那一份:**成立**

做法:先替一支小程式編共用檔,設 `PYTHONUSERBASE` 指過去,再逐項動手腳。改過的版本都把修改時間設回原值,大小不變。指令是 `python3.14 abc.py <clone> <工作目錄>`,輸出:

```
A base (0, 'shared 1', '')
A inplace (0, 'direct 2', '') import (0, '2', '')
A rename (0, 'direct 3', '')
A copy (0, 'direct 4', '') (0, '4', '')
A symlink (0, 'direct 4', '')
A hardlink (0, 'direct 4', '')
A restored (0, 'shared 1', '')
```

匯入那兩項帶了 `-B`。「匯入過之後原地改」會吃到 Python 自己的 `__pycache__`,這是原本就有的行為,計劃已寫明,這次沒有另外重現。

### B. 共用的那份被換掉、寫壞、消失:**成立**

同一支腳本的輸出:

```
B swapped code (0, 'direct 1', '')      # 換成另一支程式編出來的合法檔
B truncated (0, 'direct 1', '')
B code gone (0, 'direct 1', '')
B code is dir (0, 'direct 1', '')
B only usercustomize gone (0, 'direct 1', '')
B runner dir gone (True, '共用一份這次編好的主程式')
1
direct 1                                # start 之後整個資料夾刪掉:匯入與子程序都重新編
B whole gone (0, 'direct 1', '')
```

資料夾在一輪中途消失時,結尾仍會印「共用一份」,但實際是重新編,沒有用錯版本。

### C. 有測試從原始檔啟動真的主程式:**成立**

我先用 `shared_build.py` 替真的主程式編一份,外層設 `PYTHONUSERBASE` 模擬整套開共用,再跑 `python3.14 scripts/test_lumos.py -k real_program`。

| 情況 | 結果 |
|---|---|
| 原樣,外層開共用 | `16 passed, 0 failed` |
| 檔尾 `sys.exit(_cli())` 改成呼叫不存在的函式 | `5 passed, 11 failed` |
| 檔尾進入點改成 `pass` | `5 passed, 11 failed` |
| 測試不再清掉 `PYTHONUSERBASE` | `14 passed, 2 failed`,紅的是「★前置★ 這個環境真的從原始檔啟動」 |

所以外層開著共用時,這幾支仍從原始檔啟動,直接啟動壞掉也會紅。

## ④ 修復效果的行為證據(修前 `f12921f6`、修後 `ae8b1b94`)

**症狀 1(啟動或結束時多印字)**:用四種 `sitecustomize.py` 雜訊呼叫 `start()`,再看之後開的程序有沒有用到。

| 雜訊 | 修前 | 修後 |
|---|---|---|
| 啟動多印一行 | 說共用,有用到 | 說共用,有用到 |
| 啟動多印、不換行 | 說共用,**沒用到** | 說共用,有用到 |
| 結束印 `zz-1` | 說共用,**沒用到** | 說共用,有用到 |
| 結束印 `bye` | 不共用(`IndexError`) | 說共用,有用到 |

另外把舊的 `shared_build.py` 換回修後版本,跑 `-k shared_build_start`:`12 passed, 2 failed`,紅的正是「不換行」與「結束時多印」兩條。

**症狀 2(開發模式、暫存路徑含「主程式」)**:指令是 `PYTHONDEVMODE=1 TMPDIR=<…/主程式tmp> python3.14 scripts/test_lumos.py -k shared_build`。
- 修前 `80 passed, 2 failed`:一條是 ResourceWarning,一條是路徑裡的「主程式」被當成輸出。
- 修後 `106 passed, 0 failed`。

**症狀 3(三個出口改回「有共用」仍全綠)**:逐一改壞,跑 `-k shared_build_runner`。

| 改壞的出口 | 修前 | 修後 |
|---|---|---|
| 關掉開關 | `21 passed, 0 failed` | `23 passed, 1 failed` |
| 不到 10 支 | `21 passed, 0 failed` | `23 passed, 1 failed` |
| 載入就壞 | `21 passed, 0 failed` | `23 passed, 1 failed` |

## ⑤ 修補處的正常、錯誤與相鄰路徑:成立
- 修後 `-k shared_build` 是 `106 passed, 0 failed`。
- `start()` 改成用多出的 `shared-*` 資料夾找共用檔。找到 0 個或多個時,解包會丟例外,落在既有的 `except` 裡,回「不共用」,環境變數不動。
- 「不帶條件不囉嗦」的斷言從「輸出沒有『主程式』」收窄成「沒有『片共用/片不共用』」。彙總若漏掉 `not shared` 條件,印出的字仍含「片共用」,照樣會紅(這項是讀碼推得,沒有實跑)。
- 在 clone 裡跑 `lumos anchor verify`:179 個檔簽章一致。

## ⑥ 新發現的案例
沒有新發現,因此沒有修前、修後對照。

## 圖譜固定席
- **測試假綠形態(★INVARIANT★)**:新增的 real_program 測試有前置斷言證明走到原始檔那條路,上表的改壞實驗也會紅,不違反。
- **guard-kill、bound-tests-gate**:共用只認內容,改壞的主程式一定重新編(見 A)。帶 `-k` 時不開共用,不影響。
- **測試執行器**:分片、子集、關開關、載入失敗各路徑由 `-k shared_build` 覆蓋,全過。
- **lumos-cli-read、lumos-cli-lifecycle、design-loop**:主程式只多 `ANCHOR_FILES` 一行,沒碰搜尋、重新注入與處置閘的邏輯。
- **arch-alignment-lens 與只列名的節點**:改動只在測試啟動方式與簽章清單,沒看到會動到它們宣稱的行為。清單內的節點筆記我沒有逐篇打開。

## 證據包與表態
誤報: E33cf863ebfa7, E4a1184a3eb86, E701763af3ddb, Edad45baf3dbb 理由:`scripts/shared_build.py` 這幾處的開檔都在 `with` 裡,錯誤路徑與提早返回都會關。

- **py-eventloop、py-external、py-memory(Efd5da2dd1c6e、E876b46d7022a、Eec3e726527a6)**:表態的 `na` 理由跟我讀到的程式一致。沒有非同步,外呼只有一支帶 300 秒上限的編譯子程序。記憶體數字我沒有重量。
- **be-api-compat**:機讀摘要只多一欄 `shared_build`,彙總端缺欄時當「沒話要講」,舊新互讀不會壞。
- **be-authz**:這次沒有新增或改動任何端點。

## 沒做的
沒跑整套測試;Linux 線上環境與 Windows 沒驗。我的臨時目錄已刪,工作目錄沒有改動任何檔。
