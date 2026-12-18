severity: major

## 總覽

我在複本裡把 `_e2e_shown`、`_E2E_UNLISTABLE_FIX`、`_e2e_gate_uncovered_block`、`_cl_say_e2e_uncovered` 逐項核對,也實際改壞了 30 處,結果如下。程式本身沒找到會答錯的輸入,但有一處接線改壞後三支相關測試全綠。

修補有沒有帶進新錯:
- **(a) `_e2e_shown`:** 我拿 890e92a1d 與這一版對同一批輸入各跑一次,輸入是 12 個模組、14 支建置檔(其中 11 支寫不進清單)、5 支全寫不進、3 個模組加 11 支建置檔的混合。除出口那半句,原因句與「接下來」逐字相同。空清單、一個、正好上限、上限加一與加三都對,單位也對:模組段「個」、建置檔兩段「支」。
- **(b) 出口句:** 專案根的檔(`root[1].gradle`)、開頭帶空白(` lead.gradle`)、64 層深的檔都走到出口句,讀起來沒有誤導。檔名帶空白、中文或空格,不會被誤判成寫不進。`_out_clean` 不會改動常數裡的字,原因句與「接下來」逐字相同。
- **(c) JSON 與文字:** `_cl_say_e2e_uncovered` 與 JSON 輸出一致。`unlistable_build_files` 只在有寫不進的檔時才出現。

回歸:修補差異裡被刪的斷言只有兩條,舊句換成對 `_E2E_UNLISTABLE_FIX` 的比對。行為是真的改了(出口句帶條件),不是為了讓測試過而放寬。

沒有附加段(派工詞沒有 lumos 自動附加的圖譜節點段)。

## 改壞實驗

我在複本裡改壞 30 處,逐一跑 `t_e2e_gate_say_build_files`;存活的再加跑 `t_e2e_gate_build_files`、`t_e2e_gate_uncovered_module`、`t_e2e_gate_buildsrc`。

- **全紅的有 22 處:**
  - 顯示與計數:`show` 預設改 `repr`、切片 +1、`>` 改 `>=`、數字固定寫上限、分隔符改逗號、反序、結尾句拿掉。
  - 清單與欄位:`bad` 只取前十支、`bad` 段數字取 `bfiles`、`bfiles` 段單位改「個」、`unlistable_build_files` 放 `bfiles`、拿掉 `if bad` 守衛。
  - 出口與常數:原因句不接出口、常數文字被改、出口行無條件印。
  - 判定與接線:`_e2e_unlistable` 去掉正規化比較、`gate_code` 取 `classes[-1]`、`gate_classes` 只記一類、治理帳不帶 `gate_classes`、模組那擋不扣已認的全域檔、build-file 類別排前面。
- **照綠的有 3 處(F1、F2 與「個」改「支」那一處):** 「個」改「支」那一處,被既有的 `t_e2e_gate_uncovered_module` 抓到,所以不算缺口。
- **等價改動 3 處(不算洞):**
  - 把「接下來」的出口行改成手抄同一句字面。
  - `_e2e_shown` 內先 `sorted` 再切(呼叫端本來就排好)。
  - 另有一處同為輸出不變的改動(沒單獨記名)。

## F1 擋下結果的提交欄位,接線改壞三支測試全綠
severity: major
blocking: 是 依派工詞,改壞行為接線、相關測試照綠算 major。

位置:`scripts/lumos` 的 `_e2e_gate_modules` 最後一行,把擋下結果帶上被推送的提交。
引句:「_e2e_gate_uncovered_block(hit, bfiles, sha)」

重現:
1. 把這一行的 `sha` 換成 `""`。
2. 跑 `t_e2e_gate_build_files`、`t_e2e_gate_uncovered_module`、`t_e2e_gate_buildsrc`。
3. 三支分別是 66、31、66 passed、0 failed,全綠;`t_e2e_gate_say_build_files` 也是 60 passed、0 failed。

原因:`t_e2e_gate_say_build_files` 的替身測試只直接呼叫 `_e2e_gate_uncovered_block(..., "c0ffee")`,檢查有把參數傳進結果。沒有任何測試走真實判定路徑,檢查回傳的 `commit` 等於被推送的提交。

未改壞時,走真實判定回的 `commit` 是完整雜湊,例如 `2fa3a6df…`。改壞後:
- `lumos android-e2e check` 印出的 JSON 會丟掉 `commit`。
- 治理帳靠 `rep.get("commit") or marker_sha` 補回,所以這條接線錯了也不會被看見。

## F2 模組排序鍵改壞,測試照綠
severity: minor
blocking: 否 只影響擋下訊息與 `uncovered_modules` 的排列順序,不影響擋不擋。

位置:`_e2e_gate_uncovered_block` 的模組段。
引句:「shown = _e2e_shown(mods, "個", lambda m: f"{m}(例:{hit[m]})")」

重現:
1. 把 `mods = sorted(hit)` 改成 `sorted(hit, key=lambda m: hit[m])`,也就是依例檔排序。
2. 跑上面四支測試,全綠(`t_e2e_gate_say_build_files` 60 passed、0 failed)。

原因:替身測試的 `aa` 與 `zz` 兩個模組,名字順序與例檔順序剛好一致,分不出排序鍵。巢狀名字如 `a` 與 `a-b` 會排反:`a-b/y` 比 `a/x` 小,但 `a` 比 `a-b` 小。

## F3 路徑很長時,原因句尾端被截掉
severity: minor
blocking: 否 只是顯示被截,清單欄位與「接下來」仍完整。

位置:`_e2e_gate_uncovered_block` 組出的原因句,會被 `_out_clean` 截斷。擋下行的上限是 2000 字(`_say_block` 為 2000),JSON 的 `reason` 上限是 4000 字。

重現:
1. 10 支 40 層深、寫不進清單的建置檔,原因句長度剛好是 4001 字。
2. 結尾的出口句與「這一步放行指令放不掉」都被截掉(`reason` 裡找不到「先改檔名或搬位置再推」)。
3. `lumos android-e2e check` 只印 JSON,出口句只在 `reason` 裡,所以這個路徑讀不到出口句。
4. 推送路徑的「接下來」會重印出口句,不受影響。

引句:「parts.append(f"其中這幾支的檔名或路徑設定不收(或收了也比不到)、兩張清單都寫不進去:{_e2e_shown(bad, '支')};{_E2E_UNLISTABLE_FIX}")」

佐證:file: `scripts/lumos:27171` 的 `_out_clean(v, limit=4000)` 與 `_say_block` 的 2000 字上限。這種截斷在加三段之前就存在,這次修補讓原因句更容易撞到。

## 其他核對

- 引句:「more = f"(共 {len(items)} {unit})" if len(items) > E2E_UNCOVERED_SHOW else ""」,列出的與總數取同一份清單,邏輯對。
- 引句:「return _e2e_relpath_err(rel, "路徑") is not None or _e2e_norm(rel) != rel」,中間資料夾帶尾端空白(`a /x.gradle`)不誤判成寫不進,設定也真的收得進去。
- 引句:「_E2E_UNLISTABLE_FIX = "先改檔名或搬位置再推(要重新驗收、而且它的上層資料夾寫得進設定時,也可以把那個資料夾列進 e2e.app_dirs)"」
- 替身測試把 `_e2e_gate_block` 換掉後有在 `finally` 還原,而且換的是 `_load_lumos()` 每次新載入的模組,不影響後面的測試。它測的是真實函式,只是沒涵蓋 F1 的入口接線。
- 已刪我自己那一層暫存目錄。

最嚴重等級 major,blocking 共 1 條。
