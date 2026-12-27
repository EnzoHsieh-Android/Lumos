severity: major

## F1 路徑鉤子也會攔下 runpy.run_path 與 get_importer,行為跟照平常不同

severity: major

blocking: 是,我實跑得到兩邊結果不同,而且這是計劃表列兩種用法以外的第三種。

引句:「Python 執行一個檔之前,會先問這個路徑能不能匯入 `__main__`(目錄與 zip 就是這樣直接執行的)。內容相同就答能,把編好的交出去」

**問題**:`sys.path_hooks` 不只在啟動時被問。程序內任何 `runpy.run_path(主程式)` 或 `pkgutil.get_importer(主程式)` 也會問到 `main_hook`。這時 `run_path` 走匯入器分支,執行的是 `_run_main`,它以為自己在啟動,會改寫 `sys.path[0]`。

**失敗輸入與結果**(用原型實跑,3.14.6):
- 子程序裡做 `runpy.run_path(prog, run_name='zz')`,再比對前後的 `sys.path`:
  - 照平常:沒有多出任何項目,`sys.path[0]` 不變。
  - 共用:`sys.path[0]` 變了,永久多出主程式所在資料夾。`run_path` 收尾時要移除的那一項已經被蓋掉。
  - 主程式在 `scripts/` 時,之後 `import push_queue` 之類的同層模組,共用時成功、照平常失敗。
- 執行器自己的程序裡(`start` 也呼叫了 `install`)對同一份內容做 `run_path`,直接丟 `KeyError: 'usercustomize'`。原因是 `get_code` 讀 `sys.modules["usercustomize"]`,而執行器是用 `shared_build` 這個名字匯入的。使用者本來就有自己的 `usercustomize` 時,會改成寫進那個模組,再丟 `AttributeError`。

**現況佐證**:
- 測試已經在子程序裡對主程式做 `run_path`:`scripts/lumos_tests/test_026_quote_full.py:1935`、`:1939`、`:2043`。其中 `:1939` 不帶 `run_name`。
- 同樣寫法另見 `scripts/lumos_tests/test_035_evidence_xz.py:1651`、`scripts/lumos_tests/test_129_deploy_stop.py:1355`。
- 目前這幾支看起來不會因多一個 `sys.path` 項目變紅,這一點我沒有實跑它們。
- 執行器程序內目前沒找到 `run_path` 主程式的地方,所以 `KeyError` 是潛在的。一旦有人寫了,就是整套紅、`-k` 單跑綠。
- S1 與預期值表都沒有這種叫法。

**建議**:只在啟動時、且路徑就是這次命令列要跑的那支檔時才回應;啟動完就把鉤子拿掉。執行器程序只裝匯入那個掛點。S1 加一條 `run_path`。

## F2 共用時可用的遞迴深度少 4 層

severity: minor

blocking: 否,要剛好卡在上限附近才看得到。

引句:「沒接住的例外,呼叫堆疊前面會多幾行:逐支比對條數時若有測試因此不同,那就是不合。」

**問題**:多出的那幾層不只出現在呼叫堆疊,也佔遞迴上限。計劃只寫了前者,S1 寫的是最後一行與離開碼相同。

**失敗輸入與結果**:主程式做遞迴探深,照平常最深 998,共用時 994。深度落在 995 到 998 的輸入,照平常正常結束,共用時丟 `RecursionError`,或走進主程式的 `RecursionError` 處理分支(`scripts/lumos` 裡該字樣有一百多處)。

**建議**:寫進已知差異,或在 `_run_main` 裡把上限補上多出的層數。

## F3 不呼叫 start 或 start 回不共用時,繼承來的 PYTHONUSERBASE 原封不動

severity: minor

blocking: 否,內容比對仍在,不會跑到舊的主程式。

引句:「別輪留下的不會被用到,因為路徑只由這一輪設。」

**問題**:這句不成立。`-k`、缺檔、S4 的做不出來三條路都不動環境變數,S4 還明寫環境變數沒被改。`_isolate_environment` 只清 `LUMOS_SKIP_*`、`CODEX_HOME` 這些(`scripts/test_lumos.py` 的該函式)。

**失敗情境**:
- 整套測試裡開的沙盒執行器,帶 `-k` 或做不出共用檔時,它的子程序仍載入外層那份 `usercustomize.py`,也就是外層版本的掛鉤程式。
- t_shared_build_* 正在改壞或驗證 `shared_build.py` 時,量到的可能是外層那份。
- 從一個仍帶著這個變數的殼裡跑 `-k`,〈實務隱患〉寫的排查法(帶 `-k` 就是不共用)會給錯結論。

**建議**:`_isolate_environment` 把指向 `gctl-run-*/shared-*` 的 `PYTHONUSERBASE` 拿掉,相關測試一律自帶乾淨的 env。

## F4 子集模式每一片都多付一次編譯,沒有任何條款量它

severity: minor

blocking: 否,只影響快慢。

引句:「帶關鍵字(人在對話裡跑幾支,編一次要好幾秒:本機量到 5 到 13 秒運算時間」

**問題**:用同一個理由排除了 `-k`,卻對 `--suite docs` 與 `--suite keys` 開啟。推送掛鉤的小改動路徑會帶 `--suite keys`(`scripts/hooks/pre-push:1209`),而且分片跑,每片各編一次。選中的測試很少、或很少開主程式時是淨虧。

**失敗情境**:我在負載很高的本機量主程式的 `compile`,運算時間 10.89 秒。四片就是約 44 秒運算時間。S7、S8 只量整套分片,看不到這一段。

**建議**:S8 加量一次 docs 與 keys 子集。沒省到就只對整套與分片開。

## F5 啟動檔的複本沒有指紋,截斷後每支子程序都多印錯誤

severity: minor

blocking: 否,需要暫存裡的檔被人改壞,離開碼不變。

引句:「共用檔被截斷、改掉、整份換掉都對不上,照平常。」

**問題**:指紋只保護 `code`。`usercustomize.py` 是由 `site` 直接載入的,裡面的 `try` 擋不到語法錯誤。S3 只測 `code` 那個檔。

**失敗輸入與結果**:把複本截在某個函式定義中間,再跑任一支 Python,離開碼 0,但標準錯誤多出 `Error in usercustomize; ... IndentationError`(已實跑;行為來自 `site.py` 的 `execusercustomize`)。凡是斷言標準錯誤為空的測試都會紅。這跟工作單的快取壞掉時照樣正確、S3 的不多印字不一致。

**建議**:寫明這個檔不在保護範圍,或讓啟動檔只是一行包在 `try` 裡的載入。

## 看過沒問題的部分

- **內容比對**:每次重讀原始檔、比大小與 sha256。改壞的複本、原地改且時間設回原值,都不會用到共用檔。`__pycache__` 那條限制計劃已如實寫明。
- **併發**:各片各有自己的暫存,寫完才設環境變數。
- **資源與回滾**:共用檔跟著暫存走;拿掉呼叫 `start` 那一行就回到現況。
- **相容**:低於 3.14 不做事,`-O`、`-I`、`-s` 照平常。非框架版與框架版的使用者目錄路徑不同時,只是沒有共用。
- **彙總端**:`_fanout_total` 只取它認得的欄位,多一欄不影響;結尾那句落在線上檢查印的最後 25 行內。
- **bound-tests-gate 的 ★INVARIANT★**:不破壞。合約綁的測試以 `-k` 逐支跑,不開共用;唯一例外是外層環境已帶著變數(見 F3),即使如此內容比對仍保證跑的是現在這份主程式。
- **bound-tests-gate 的證據判定各條(跑過才算、證不出就擋)**:不影響,計劃不改輸出格式與離開碼。
- **bound-tests-gate 的 sitecustomize 那條 WHY**:不影響,`usercustomize` 屬同一類刻意設環境的手法。
- **bound-tests-gate 的掛鉤 `hook-api` RULE**:不影響,掛鉤沒有要求主程式多認得新東西。
- **測試執行器、雲端試跑兩篇**:我沒找到被這份計劃破壞的合約行。

blocking 共 1 條(F1)。模型:Claude Sonnet 5.6(`claude-sonnet-5-6`)。

實驗只在我自己的臨時目錄做,做完已刪;沒有跑任何測試套件,也沒有改專案裡的檔。
