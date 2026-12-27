severity: minor

**結論:這一輪要解決的三個症狀,在我試過的範圍內都解決了;沒找到會跑錯程式或蓋掉漏匯入的洞。** 剩下三條 minor,都是文件說得比程式滿。環境是 macOS、Homebrew Python 3.14.6,Linux 沒測。

## 發現

### F1 匯入語法錯檔多一行堆疊的範圍,文件寫窄了
severity: minor
blocking: 否
引句:「用 `importlib.import_module` 匯入有語法錯的檔時,堆疊多一行」
位置:計劃第 216 行、`docs/lumos-toolchain-knowledge/Systems/測試共用主程式.md` 第 35 行。

用 `spec_from_file_location` 加 `loader.exec_module` 載入語法錯的檔,一樣多一行假行號。執行器的 `_load_sibling` 和主程式的 `_load_hook_file` 走的就是這條。直接寫 `import` 的不受影響,行為上沒弄壞東西。

歸因:有證據的原有漏查(修前更多,這次只剩這條)。修前版跑同一支探針,exec_module、import_module、直接 import、`traceback.format_exc` 四種都多一行 `usercustomize.py`;修後只剩前兩種。
依據: repro: 臨時腳本(已刪):`shared_build.start()` 編一份後,兩種環境各跑 `python3.14 -B -c "...spec_from_file_location('b','bad.py'); loader.exec_module(...)"`,篩出含 `source_to_code` 的行
```
直接 exec_module: ['File "<frozen importlib._bootstrap_external>", line 823, in source_to_code']
共用 exec_module: ['File "<frozen importlib._bootstrap_external>", line 107, in source_to_code', 'File "<frozen importlib._bootstrap_external>", line 823, in source_to_code']
```

### F2 表上「只多一個模組、路徑鉤子一樣」只在有接手時成立
severity: minor
blocking: 否
引句:「| 已載入的模組 | 多一個 `usercustomize` | 沒有程式會匯入這個名字;別的都不多」
位置:計劃第 132、138 行。

主程式大小相同但內容改過時(改壞測試正是這種),或共用檔截斷、被刪時,不會接手。這時 `sys.modules` 多一個 `_sha2`,`sys.path_hooks` 前面也還掛著 `main_hook`。跑到的程式是對的,也沒有現實的漏匯入會靠 `_sha2`,所以只是文件精度問題。S10 的測試只驗接手那條路。

歸因:有證據的原有漏查。修前版同一探針,`main_hook` 一樣留著;`_sha2` 是這次改匯入來源後的名字,修前多的是另一批雜湊模組(我的篩選集合沒列,修前的輸出只能看到 `main_hook` 與 `usercustomize`)。
依據: repro: 同一支臨時腳本,編好後把 `G=1` 改成 `G=2` 再跑
```
直接 同大小改一字: ['zipimporter', 'path_hook_for_FileFinder'] []
共用 同大小改一字: ['main_hook', 'zipimporter', 'path_hook_for_FileFinder'] ['_sha2', 'usercustomize']
```

### F3 計劃與 Systems 之間幾處對不上
severity: minor
blocking: 否
引句:「不同的只有〈跟直接執行的差別〉列明的五項」
位置:計劃第 163、215、216 行;Systems 第 35 行。

- S10 寫「五項」,表上「不一樣」的只有四列。測試是把「搜尋路徑」和「找過的資料夾」拆成兩項才湊到五。
- 〈實務隱患〉說 `sys.path` 尾端多一個資料夾,表上寫「換成」、順序不變。這句這次沒改到。
- 「啟動時先載入過 `runpy` 的,主程式裡看不到它」只寫在〈實務隱患〉,表和 Systems 的已知差別清單都沒有。這一項是這次修法帶進來的:修前直接與共用都是 True,修後直接 True、共用 False。方向是「共用比較容易當」,不會蓋掉漏匯入。

歸因:`runpy` 那點是有證據的修復回歸(已在計劃裡寫明);另兩點未判定,屬文字問題。
依據: file: `docs/lumos-toolchain-knowledge/Projects/測試共用編好的主程式_計劃.md:163`

## 三項核對

### A. 漏寫匯入:開不開共用都當、理由相同 → 成立
自寫腳本:同一份壞程式先編共用檔,兩種各跑,比離開碼、stdout,以及從主程式那一行起的 stderr。修後結果全部相同:

```
整行漏(json)                 rc 1 1 | NameError: name 'json' is not defined
只匯入上層(importlib.util)   rc 1 1 | AttributeError: module 'importlib' has no attribute 'util'
只匯入上層(xml.dom)          rc 1 1 | AttributeError: module 'xml' has no attribute 'dom'
順便載入(hashlib)            rc 1 1 | KeyError: 'hashlib'
順便載入(_sha2)              rc 1 1 | KeyError: '_sha2'
順便載入(warnings)           rc 1 1 | KeyError: 'warnings'
真的 scripts/lumos 複本漏 import os / re / sys / json:各自 rc 1 1,NameError 逐字相同,且走共用
真複本漏 import subprocess:  兩邊都 rc 2(該指令走不到用它的地方),輸出相同
```
修前版同一腳本,`importlib.util`、`hashlib`、`warnings` 三項是「直接 rc 1、共用 rc 0」。所以症狀 2 確實是這次修掉的。守它的是 `t_shared_build_missing_import_still_fails` 和 S1 的模組比對。

### B. 〈跟直接執行的差別〉表 → 接手那條路成立
自寫狀態探針比對以下項目:已載入模組與各模組的屬性名、`sys` 全部屬性、全域變數、`__main__` 的 loader、atexit 回呼數、檔案描述子、執行緒、faulthandler、訊號喚醒描述子、gc 凍結數、警告過濾、例外狀態。跑了無旗標、`-u -B`、`-P`、`-X dev`,以及 `sitecustomize` 預載 hashlib、runpy、importlib。

- 實質差異只有 `usercustomize`、使用者套件資料夾換掉,以及預載 `runpy` 時少一個 `runpy`(見 F3)。
- `stdlib_module_names` 和 `__interactivehook__` 的不同只是印出順序與記憶體位址。
- 環境變數、搜尋路徑、堆疊層數由 S10 測試覆蓋,我跑過全綠。
- 表上各列理由:模組、搜尋路徑、呼叫堆疊站得住,主程式裡我沒搜到依賴堆疊深度的寫法。「主程式與掛鉤不讀 `PYTHONUSERBASE`」也成立;它會傳給主程式開的子程序,那些子程序照樣載入啟動檔。
- S10 測試不比各模組的屬性。目前的替身做法下我沒找到漏出的差異。

### C. 改過一定跑改過的;共用檔壞掉照常重編 → 成立
自寫腳本,兩種各跑:

```
原版                          直接 1 / 共用 1(走共用)
原地改一字(大小、時間不變)    2 / 2
改名換掉                      3 / 3
放別的資料夾且改              4 / 4
共用檔截斷、刪掉、整個資料夾不見   皆 1 / 1,離開碼 0,無多餘輸出
```
另外用系統的 Python 3.9.6 啟動真主程式(觸發重新啟動到 3.14),`--version`、`python-path`、`--help`、打錯指令在兩種環境的結果相同。`--help` 第一次比出的差異是我腳本的字串取代造成的,已排除。

`lockf -k … test_lumos.py -k t_shared_build`(修後的臨時副本,開跑時負載約 31):`136 passed, 0 failed`。

## 整合點
- 執行器、分片、子集、名額排隊:守門與環境清除沒變。
- 掛鉤、流程檔、`cloud_run.py`:grep 不到任何一處設定 `PYTHONUSERBASE`。
- 主程式用 `compile(raw…)` 載的配套模組不經過攔截點。用載入器載的掛鉤檔大小不同,照原本的編。

## 固定席節點
- **測試執行器、測試假綠形態:** 這次沒改執行器。新測試帶前置斷言(確認真的走共用),符合假綠合約。
- **lumos-cli-read、bound-tests-gate、guard-kill、lumos-cli-lifecycle、design-loop:** 主程式沒改,這些合約不受影響。改壞驗證會走「內容不符就不用」那條(C 已驗)。
- **arch-alignment-lens 與只列名的其他節點:** 沒有相關行為改動。

## 證據包與表態
- 誤報: E3e4591ef6247, E6399eb6c8171, E50e31e9bc517, E0e09c4ecbf07 理由:四處 `open` 都在 `with` 裡。
- py-eventloop、py-external、py-memory:「不適用」成立。子程序有 300 秒上限,逾時會被接住、退回不共用;內容比對先看大小。

## 跟先前補看對照

| 先前點到的 | 現在狀態 |
|---|---|
| 修補席1:沒有 `sitecustomize` 時測試抓不到 | 修好,測試自己放一支 |
| 修補席2:多載入模組蓋掉漏匯入 | 修好(A) |
| 修補席3:`PathFinder` 匯不到仍說有共用 | 修好(讀碼判斷):匯入移到 `install()` 開頭,執行器試掛也會走到 |
| 修補席4:語法錯堆疊多行 | `import` 路徑修好;其他路徑剩一行(F1) |
| 複看1:子模組掛在父套件上 | 修好,改用替身後不再載入 |
| 複看2:假行號 | 還在,只明寫了 `import_module`(F1) |
| 替身1:探針誤判有走共用 | 修好,改看是誰叫的 |
| 替身2:`-x` | 明寫成已知差別 |
| 替身3:預載 `runpy`;同大小不同內容多 `_sha2` | 前者寫進〈實務隱患〉(F3);後者還在(F2) |
| 替身4:`-i` 看得到 `__file__` | 明寫 |
| 替身5:`__spec__` 翻紅釘過時 | 修好 |

我同意他們的判斷。一點補充:計劃的審計修正紀錄寫「兩條根因」,堆疊多行那條(症狀 3)也折了,沒算進去。

臨時目錄 `/tmp/lumos-seat-work/code-測試共用編好的主程式/整合-sonnet` 已刪。被審 repo 沒有改任何檔。
