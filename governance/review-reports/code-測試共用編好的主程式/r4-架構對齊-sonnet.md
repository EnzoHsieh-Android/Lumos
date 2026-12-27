severity: clean

**1. 分層與依賴方向:對齊**
- `scripts/shared_build.py` 仍是同層的獨立腳本,呼叫方式沒變:測試執行器叫 `start()`,之後開的 Python 透過 `usercustomize` 載入它。這次只換了接手主程式的內部做法,沒有新增跨層呼叫。
- 鄰居要載入主程式時,用的是公開的 `importlib.machinery.SourceFileLoader`(`scripts/push_queue.py:59`、`scripts/cloud_run.py:76`、`scripts/suite_split.py:170`)。這支檔改用 `_frozen_importlib_external`、`_sha2` 這類內部名稱。
- 原因寫在檔頭註解:它會先於被測程式載入,多載入模組會蓋掉漏寫的匯入。這是這支檔特有的限制,鄰居沒有,所以我不列為不一致。

**2. 命名與錯誤處理:對齊**
- `_Runpy` 是底線開頭的私有類別,跟被它取代的 `_MainFinder` 同一種寫法。`_run_module_as_main` 這個名字是照 Python 會呼叫的介面取的。
- 錯誤處理沒變:掛鉤裡接住例外後照平常跑,`start()` 回 `(有沒有共用, 一句說明)`。
- 新測試沿用鄰居的寫法:`check()`、「★前置★」、`gctl-` 前綴的暫存資料夾、`finally` 裡 `rmtree`、說明裡的「翻紅釘」。S11 改真主程式原文前,先斷言那一行存在。

**3. 第二種做法:沒有引入**
- 在 `sys.modules` 放替身是新手法,但專案原本沒有另一套「接手直接執行」的做法可比。舊的 `_MainFinder` 與 `_run_main` 已整段拿掉,`scripts` 與圖譜裡搜不到殘留,所以沒有兩套並存。
- 寫 `sys.modules[...]` 本身在專案裡有前例(`scripts/lumos:120294`、`scripts/lumos_tests/test_088_push_queue.py:1858`)。
- `_SbBox` 照舊重用,S10、S11 沒有另造一套沙盒。

**表態記錄 py-memory**
- 它答不適用,而且不是 `status=tension`,所以沒有四欄要查。
- 附帶的候選張力說「鄰居檔沒有整份讀檔」,這個說法不成立:`scripts/suite_split.py:148` 就用 `read_bytes()` 整份讀主程式。
- 這次修補本身也沒有新增讀檔。

**跟先前補看對照**
- 三份補看報的是行為正確性與測試殺傷力的問題,沒有一條是跟既有寫法不一致,跟我「0 條」的判斷不衝突。
- 三份裡跟寫法說明有關的幾點,現況如下:
  - 「父套件上殘留子模組」:接手方式改成替身,真的 `runpy` 不再載入,計劃與 Systems 筆記也照這個寫。
  - 測試說明裡過時的「`__spec__` 沒清會紅」:搜不到了。
  - 「`-i` 會留著 `__file__`」:已寫進已知差別。
- 我沒有跑測試,所以上面三點只確認了文字與程式寫法,沒有驗行為。

我沒有改 repo 的任何檔,也沒有建臨時目錄,所以沒有東西要刪。其他輪次的席報告與 intake 沒有讀。

不對齊共 0 條,其中 major 0 條
