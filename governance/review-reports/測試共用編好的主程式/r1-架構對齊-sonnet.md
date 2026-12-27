severity: minor

**問 1(分層與依賴方向):對齊。**
- 新檔放在 `scripts/shared_build.py`,只用標準函式庫、只給工具鏈本體用。鄰居 `scripts/push_queue.py:6`、`scripts/cloud_run.py:6` 也是這樣。
- 呼叫端是測試執行器。呼叫點在換好家目錄與暫存之後(`scripts/test_lumos.py:1146`),檔案放進 `_isolate_environment` 建的那一輪根目錄(`scripts/test_lumos.py:642`),沒有另開暫存體系。
- 它不匯入主程式,只攔「誰載入主程式」。既有的 `_load_lumos_inproc`(`scripts/test_lumos.py:411`)與 `_load_lumos`(`scripts/push_queue.py:39`、`scripts/ci_all_green.py:31`)都不用改呼叫法,沒有跨層直呼。
- 登記簽章清單,跟 `scripts/lumos:48506` 的 `push_queue.py` 同一做法。不裝進消費專案,也跟 `scripts/lumos:45629` 的 `_VENDORED_ALL` 慣例相符。

**問 2(命名與錯誤處理):一處不對齊(A1)。**
- 檔名與函式名、「做不成就回一句原因、不影響離開碼」的寫法,跟 `_full_suite_queue`(`scripts/test_lumos.py:780`)的精神一致。
- 訊息改印在結尾並寫進機讀摘要,計劃有講理由(線上只印最後 25 行)。
- 不一致的是「什麼時候叫它」的守門條件。

**問 3(第二種做法):對齊。**
- `usercustomize` 加 `PYTHONUSERBASE`、路徑鉤子、攔 `SourceLoader.source_to_code` 都是專案裡沒有的機制。我在 `scripts/` 搜過,沒有既有的同功能工具。
- 計劃有講為什麼既有的不夠。Python 內建快取只看時間與大小(`Projects/殺傷力驗證編譯快取誤判_計劃`),`sitecustomize` 會被 Homebrew 那份蓋掉。
- 既有省啟動時間的工具是 `run_inproc`(`scripts/test_lumos.py:280`),做法是在測試程序內叫主程式。計劃〈不做〉已說明不走這條:要逐支改測試,而且驗不到真的啟動。它沒點名 `run_inproc`,但理由涵蓋得到。
- 暫存沿用 `gctl-run-` 那一輪的根目錄與既有修剪,沒有第二套清理。

**問 4(落點):對齊。**
- 新開 `Systems/測試共用主程式`,符合「一支程式檔一個家」。前例是 `docs/lumos-toolchain-knowledge/Systems/推送排隊.md:8`,`about_code` 只列 `scripts/push_queue.py`;`Systems/雲端試跑.md`、`Systems/審查證據補取.md` 也是同一形狀。
- `Systems/測試執行器`(`about_code` 是 `scripts/test_lumos.py`)只補接線那一行決定與連結,分工正確。
- `Systems/雲端試跑`、`Systems/bound-tests-gate` 只是引用,不必列進 `lands_in`。

## A1 呼叫新模組的守門條件比鄰居少一道

severity: minor

blocking: 否,結構相同,只是守門與錯誤處理的寫法跟鄰居不一致。

引句:「`scripts/shared_build.py` 不在(別的專案、只抄執行器的沙盒)」

**鄰居怎麼做:** 執行器載入工具鏈專用的獨立模組時,要過兩道條件(`scripts/test_lumos.py:786-787`):
- 檔案存在。
- 旁邊有 `skills/lumos-project-notes`,也就是確認自己在工具鏈本體。

載入與呼叫再整段包在 `try/except`,壞了就往 stderr 印一行原因、照常跑(同一函式 `_full_suite_queue`)。載入本身走共用的 `_load_push_queue`(`scripts/test_lumos.py:796`),執行器與測試共用一份。

**計劃怎麼寫:** 只用「檔案在不在」判斷是不是別的專案。執行器會被複製進消費專案,那邊若剛好有自己的 `scripts/shared_build.py`,會被當成這支載入並執行。計劃也沒寫怎麼載入,以及載入失敗時誰接。原型 `start` 裡的 `try` 只包住編譯與寫檔,接不到匯入階段的錯。

**建議:**
- 照 `_full_suite_queue` 的形狀寫:兩道條件、`try/except` 回「不共用」加原因、一支 `_load_shared_build`。
- 加上工具鏈判斷後,S5 的「帶這支檔」沙盒要一併放 `skills/lumos-project-notes`。
- 如果刻意只看檔案在不在,在計劃寫明理由。

我只讀了程式與筆記,沒跑實驗,也沒建 `/tmp` 目錄,所以沒有東西要清。

不對齊共 1 條,其中 major 0 條。模型:Sonnet 5.6(claude-sonnet-5-6)。
