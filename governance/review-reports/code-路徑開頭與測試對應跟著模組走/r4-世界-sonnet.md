severity: clean

沒有附加段。這份修補我沒找到會讓行為出錯的情況。另外,鎖檔 `.warming` 不存在,所以沒有可檢查或可刪的鎖。

## 核對重點與實測

**(1) 同模組同名字的多個候選,結果不靠磁碟列出順序(`_srcset_test_dir_cands`、`_detect_test_dir_srcset` 的 `_first`)**
- Python 3.14 官方文件對順序和符號連結的說法:
  - `Path.rglob`/`glob`:「The paths are returned in no particular order. If you need a specific order, sort the results.」
  - `Path.iterdir`:「The children are yielded in arbitrary order」
  - `os.listdir`:「The list is in arbitrary order」
  - 符號連結:預設「follows symlinks except when expanding "**" wildcards」。
  - 因此原本「取清單第一個」確實依賴未保證的順序,改成 `min(key=(順位, 路徑字串))` 是對的。
  - 來源:https://docs.python.org/3.14/library/pathlib.html、https://docs.python.org/3.14/library/os.html
- 我在複本裡造了 7 種輸入,結果都合理,同一份磁碟內容結果固定:
  - 別名名字是 `test` 但指到 `androidTest`:回別名,順位 0 贏。這是名字順位的定義,不算錯。
  - 符號連結 `core/src/test` 指到 `app/src/test`:模組照解出的實體路徑算成 app,不會丟例外,也不會挑到專案外。
  - 自指的符號連結:略過。
  - 模組資料夾本身是符號連結(`app-x -> app`):`**` 不跟進,只找到真的那份。
  - NFD 與 NFC 的模組名:挑到同一個結果。
  - 指到專案外的符號連結:丟掉。這個輸入在 `_detect_test_dir_srcset` 回 `_DETECT_TEST_DIR_OLD` 屬正常,因為沒有任何候選。
- 把 `min` 的鍵改壞再跑 `t_guard_scaffold_module_dir`:
  - 改成只比順位 `(c[0],)`,測試紅。
  - 改成路徑長度 `-len(str)`,測試紅。
  - 改成 `Path.parts` 比,測試紅(`-` 與 `/` 的先後不同,新補的別名案例抓得到)。

**(2) 整行字數上限(`_spec_path_said`)**
- 邊界實測都落在上限內:
  - 0 個名字回 `頭:`,1 個名字不加行尾。
  - 開頭 5 字加 3 個含 110 個 ESC 的名字,整行 1355 字、列 2 個。
  - 30 個 120 字的 CJK 名字,整行 1391 字、列 10 個。
  - 開頭 ≥ 約 700 字時第一個名字照列,整行會超過上限。呼叫端的開頭只有十幾到二十幾字,所以不會發生,函式說明已寫明「第一個名字一定列」。
- 寬度算的是字元數(`len`),不是終端顯示寬度。這個上限的目的是限制塞進提示詞的長度,不是排版,所以不算缺陷。
- 把 `_spec_path_said` 的迴圈條件改壞再跑 `t_spec_path_skipped_said`:
  - `>` 改 `>=`,測試紅。
  - 長度改成不含行尾那句,測試紅。
  - `k > 1` 改 `k > 0`,測試紅。

**(3) 存活改壞判等價**
- 上面 6 個改壞全部被測試抓到,沒有存活。這份修補補的兩個案例(別名排序、名字剛好放滿)各自對應到會紅的改壞,沒有留下「靠運氣綠」的測試。

## 引句核對
引句:「同一個模組同一個名字可以有兩個候選(符號連結的別名解出來落在同一個模組):先比名字順位、再比路徑字串,不靠磁碟列出的順序」
引句:「行尾寫實際支數、不照鄰近兩行「(只列前 20 篇)」寫常數」(僅作內容對照,不當機器引句)
引句:「S3 行尾那句也算進整行上限:名字剛好放滿、還要加行尾那句時再少列一支」
引句:「S5 同模組同名字有兩個候選(別名 {alias}):照路徑字串排序取第一個,不看磁碟列出的順序」

佐證:file: `scripts/lumos:_srcset_test_dir_cands` 不再排序 `rglob` 結果,而是回 `(順位, 模組, 資料夾)`,由 `_first` 用 `min` 決定,結果與列出順序無關。

## 給編排者的觀察
- Gradle 專案裡測試原始碼集是符號連結的情況,我沒查到官方說法,也造不出會出錯的輸入,所以不當發現。
- 符號連結別名的模組是照解出的實體路徑算的,不是別名所在的位置。把 `core/src/test` 連到 `app/src/test` 時,合約檔在 core 也會挑到 `app/src/test`。這是一致的設計,但函式說明沒寫,可以補一句。
- 我跑改壞測試時留下 6 個以上的 `gctl-run-*` 暫存現場。我只刪得了其中 3 個(目錄名記得的),其餘幾個沒記下名字,沒有刪。我的工作資料夾已用字面指令刪掉。

最嚴重等級:clean,blocking 共 0 條。
