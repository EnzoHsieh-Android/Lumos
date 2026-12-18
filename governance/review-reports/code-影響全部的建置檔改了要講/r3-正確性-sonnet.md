severity: major

我在複本裡實際造 git 樹跑了判定,並對修補改到的每處判斷各改壞一次。結論是判斷本身沒有找到錯,但有一個測試守不住的洞,另有一個措辭問題。

## F1 「共幾支」的數字來源改錯,測試照綠
severity: major
blocking: 是,測試抓不住一個具體的錯(我實際改壞、測試全綠)。

- 位置:`scripts/lumos` 的 `_e2e_gate_uncovered_block`,以及 `scripts/test_lumos.py` 的 `t_e2e_gate_say_build_files`。
- 改壞方式:把點名句裡的 `(共 {len(bad)} 支)` 改成 `(共 {len(bfiles)} 支)`,判斷條件 `len(bad) > E2E_UNCOVERED_SHOW` 不動。跑 `python3.14 scripts/test_lumos.py -k t_e2e_gate_say_build_files`,結果是 49 passed, 0 failed。
- 為什麼漏:超過上限的案例造的是 11 支檔,全部寫不進清單,所以 `len(bad)` 等於 `len(bfiles)`。要用「寫得進和寫不進混在一起、總數超過上限、寫不進的也超過上限」的輸入才分得出兩個數字。
- 真實輸入下的後果:12 支建置檔裡 11 支寫不進時,訊息會寫成「共 12 支」都寫不進去,數字是錯的。
- 其餘改壞全部翻紅:
  - `_e2e_unlistable` 的條件拿掉、反過來、`or` 改 `and`。
  - 挑出寫不進的那一行改成全收或全不收。
  - 拿掉 `if bad`。
  - 上限 `>` 改 `>=`、切片拿掉。
  - `unlistable_build_files` 不帶、改帶全部。
  - 印出口那一行的條件改掉。
  - 點名清單順序改掉。
  - 點名句或出口的字句被拿掉。
- 引句:「more = f"(共 {len(bad)} 支)" if len(bad) > E2E_UNCOVERED_SHOW else ""」

## F2 出口那半句對「專案根的檔」與「上層資料夾本身寫不進」的檔給了做不到的指引
severity: minor
blocking: 否,措辭問題,先改檔名的那條路仍然走得通。

- 位置:`_e2e_gate_uncovered_block` 與 `_cl_say_e2e_uncovered` 的出口句「先改檔名或搬到淺一點的位置再推,要重新驗收的也可以把它的上層資料夾列進 e2e.app_dirs」。
- 輸入一:專案根底下的檔 `root[1].gradle`。它沒有上層資料夾,`app_dirs` 填 `.` 會被擋,錯誤是「不准指專案根本身」。訊息卻叫人列上層資料夾。
- 輸入二:`ci[1]/x.gradle`。上層資料夾 `ci[1]` 自己就寫不進,實測把它列進 `app_dirs` 會被擋,錯誤是「要寫成正規的相對路徑」。
- 輸入三:`d/…/x.gradle` 超過 64 層時,上層資料夾也要在 64 層以內才寫得進,不是隨便一個上層都行。
- 這些情況下訊息仍有「先改檔名」可走,所以只是措辭不精確。
- 引句:「先改檔名或搬到淺一點的位置再推,要重新驗收的也可以把它的上層資料夾列進 e2e.app_dirs」

## 逐項核對,沒找到錯的部分
- **`_e2e_unlistable` 兩個方向**:我造了 19 種檔名,逐字寫進 `e2e.non_app_dirs` 重跑判定。
  - 萬用字元 `[`、`?`、反斜線、控制字元、頭尾空白、全形空白開頭:判寫不進,寫了真的被設定檢查擋下或永遠比不到。
  - 路徑中間的空白、前導空白的檔名、200 字的長檔名、63 層:判寫得進,寫了真的不擋,結果是 not-required。
  - 64 層、65 層:判寫不進,寫了被擋(「超過 64 層」)。
  - NFC 的中文:寫得進。NFD 的中文在 macOS 上被 git 轉成 NFC,所以寫 NFD 過不了,這是 macOS 環境造成的,不是這次修補的問題。
  - 沒有「說寫得進、但寫了還是擋」或「說寫不進、其實寫得進」的案例。
- **`app_dirs` 那邊**:`ci/x[1].gradle` 把 `ci` 列進 `app_dirs` 後,擋下的原因變成「沒有查證紀錄」,也就是已過這一擋、改要重新驗收,符合訊息說的。
- **控制字元**:`unlistable_build_files` 經 `_e2e_gate_out` 照舊清掉,測試也有鎖。
- **讀者**:grep 的結果是新欄位只有 `_cl_say_e2e_uncovered` 一個讀者,治理帳只記 `gate_classes`,沒有舊讀者被帶歪。
- **兩類同時擋下**:我同時給專案根的寫不進建置檔和模組檔,結果是 `gate_classes` 為 `['uncovered-build-file']`。
- **既有斷言的改動**:被拿掉的是固定那句和對它的字面斷言,改成逐檔問後,「兩種補法還在、控制字元不原樣印、合主線那一行只印一次」都還守著,沒有放寬。

引句:「bad = [f for f in bfiles if _e2e_unlistable(f)]」
引句:「return _e2e_relpath_err(rel, "路徑") is not None or _e2e_norm(rel) != rel」

沒有附加段(鏡頭計算超時,未附固定席節點)。

臨時目錄已用字面指令刪除,複本內的改壞都已還原。

最嚴重等級:major,blocking 共 1 條(F1)。
