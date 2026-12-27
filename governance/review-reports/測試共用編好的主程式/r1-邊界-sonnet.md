severity: major

## F1 直接執行的掛鉤也接到了 `runpy.run_path`,設計沒寫、驗收也不驗

severity: major

blocking: 是。現有測試就用這條路載入主程式,行為已經跟不共用時不同,而執行器自己這個程序走到時會當掉。

引句:「Python 執行一個檔之前,會先問這個路徑能不能匯入」

**問題**:`runpy.run_path(主程式)` 會先呼叫 `pkgutil.get_importer`,它同樣查 `sys.path_hooks`。共用時,主程式因此被當成目錄或 zip 那種匯入來源,不再走「讀檔、編譯、執行」。設計只列了直接執行與檔案載入器匯入兩種,S1 到 S5 沒有一條碰到這條路。

**實測**(原型,Homebrew 3.14):
- 子程序裡呼叫 `run_path(P, run_name="_x_")`:共用時,主程式所在資料夾會留在 `sys.path`,呼叫結束後沒移除。帶 `-I`(不共用)時 `sys.path` 沒有任何新增。原因是 `_run_main` 蓋掉了 `run_path` 插進去的 `sys.path[0]`,之後的 `sys.path.remove` 找不到東西,靜靜放過。
- 在呼叫過 `start` 的那個程序(也就是執行器)裡呼叫 `run_path(P)`:丟 `KeyError: 'usercustomize'`。`_MainFinder.get_code` 寫死 `sys.modules[HOOK]`,但執行器是用 `shared_build` 這個模組名安裝的。目前我沒找到在執行器程序內直接這樣呼叫的測試,所以是潛伏的。以後有人寫一支,整套跑會紅、帶 `-k` 單獨跑會綠。

**具體輸入與結果**:`test_035` 用 `-c` 子程序跑 `runpy.run_path(GRAPHCTL, run_name='__main__')`,目的是模擬沒有 lzma 的環境。共用後它走匯入器分支,`sys.path`、呼叫堆疊、`__loader__` 都跟以前不同。S7 只比過與紅的條數,看不出來。

**建議方向**:只在「這就是本程序要跑的那支腳本」時回匯入器,或明寫這條路並補驗收。`get_code` 不要依賴模組名。

**佐證**:
- file: `scripts/lumos_tests/test_035_evidence_xz.py:1651`
- file: `scripts/lumos_tests/test_026_quote_full.py:1935`
- file: `scripts/lumos_tests/test_047_nodehome_optional.py:605`
- file: `governance/review-reports/測試共用編好的主程式/r1-原型.py.txt`(`_MainFinder.get_code`、`_run_main`)

## F2 指紋只護住 `code`,啟動檔 `usercustomize.py` 壞掉時每支子程序都多印字

severity: minor

blocking: 否。要在一輪之內有東西改到暫存裡的啟動檔才會發生。

引句:「共用檔被截斷、改掉、整份換掉都對不上,照平常。」

**問題**:同一個資料夾裡被 Python 自動執行的那支檔沒有任何指紋,S3 與預期值表也只弄壞 `code`。

**實測**:
- 把 `usercustomize.py` 截斷:之後每支 Python 的標準錯誤都多出 `Error in usercustomize; ... SyntaxError`。
- 換成 `print('假的啟動檔')`:連 `python -c "print(1)"` 都先印出假的那行。

另外讀碼推得、我沒有跑:`code` 被換成具名管道時,`_pick` 的 `open` 會一直等,跑主程式的子程序會卡住,而不是照平常。

請在文件裡寫明「壞掉照平常」只涵蓋 `code`;要擴大就讀之前先確認是一般檔。

## F3 S3 的「版本不同」那一項寫不出會紅的測試

severity: minor

blocking: 否。只是一條驗收沒有殺傷力。

引句:「帶 `-O`、帶 `-I`;本機找得到舊版 Python 時用它跑」

**問題**:低於 3.14 的直譯器在 `__name__ == HOOK` 那段就什麼都不做,根本走不到 `_key` 的版本比對。在非 framework 的 Python(例如 Linux 雲端)上,舊版連啟動檔的資料夾都找不到。

**失敗情境**:把 `_key` 裡的 `sys.version` 拿掉,S3 照樣全綠。之後同一輪裡若用到另一個 3.14 小版本,就會載入別版的編譯結果。

建議在測試裡偽造版本字串直接驗 `_pick`。

**佐證**:file: `governance/review-reports/測試共用編好的主程式/r1-原型.py.txt`(檔尾的版本判斷與 `_key`)

## F4 `install` 在 `start` 的 try 之外,掛鉤失敗時執行器直接當掉

severity: minor

blocking: 否。現在的 3.14 不會觸發,要等 Python 改了內部介面。

引句:「共用檔壞掉、被換掉、做不出來時照平常,結果正確。」

**問題**:原型最後兩步是先設 `PYTHONUSERBASE`,再呼叫 `install(where)`,兩步都沒包在 try 裡。`install` 用的是私有的 `importlib._bootstrap_external.SourceLoader`,`_pick` 用的是 `_imp`。

**失敗情境**:某次升版後這個匯入失敗,子程序那邊會吞掉、照平常;執行器這邊則丟例外,整輪沒跑。這違反 S4 的「執行器應照平常跑完」。

讀碼推得,沒有跑。把安裝包進同一個 try,失敗就把環境變數還原。

## 看過沒問題的部分

- **為什麼、需求原話、工作單**:沒有發現。
- **直接執行的比對**:`run_path` 以外,路徑帶減號不會拆錯,因為只拆資料夾的 basename。`os.path.getsize` 加 `isfile` 擋得住目錄與具名管道。現在的主程式編譯時 0 個警告,所以共用開得起來。
- **`PYTHONNODEBUGRANGES`**:比對鍵沒有含它,但實測兩邊輸出都沒有欄位標記,沒有差異。
- **分片、清理、併發**:各片各自的暫存,寫完才設環境變數,沒有發現。
- **S6、S8、怎麼量、不做、回退**:沒有另外的發現。
- **引用的檔案**:我對照過的部分與現況相符。沒有逐一核對外部網址與 GitHub 執行編號。

## 合約與事故節點

- **`Systems/bound-tests-gate` 的 ★INVARIANT★(綁定測試逐支真跑)**:判不破壞。閘用 `-k` 跑,設計規定帶關鍵字不開共用。
- **`Systems/測試執行器`**:只多一步開跑動作與一句結尾,切片與離開碼邏輯不變。唯一影響是 F1。
- **`Systems/雲端試跑`**:量測差異不進主線,判不影響。
- **`Projects/殺傷力驗證編譯快取誤判_計劃`**:每次比內容,改壞的直接執行一定拿到新版,判不重演。匯入時的 `__pycache__` 限制設計已寫明。

blocking 共 1 條(F1)。模型:Claude Sonnet 5.6(`claude-sonnet-5-6`)。
