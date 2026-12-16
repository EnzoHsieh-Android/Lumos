severity: major

附加段判讀:附加的 `Systems/guard-kill` 兩條合約,這份設計都不影響。
- rc 優先序(`t_guard_kill_rc_precedence`):這份設計不改判定值與 rc 的算法。新增的「分組不一致」是 error 列,仍落在 drifted/abort/error → rc2 那一格。
- `--json` 純度(`t_guard_kill_json_purity`):這份設計不新增 stdout 輸出。分組說明只印在 choice-kill 的標準輸出,不經引擎的 `--json` 路徑。

## F1
severity: major
blocking: 是,照字面實作,逐列回呼拿不到 `module`,所有模組組的列都會被核對判成不一致,整個功能等於沒做。
- 位置:〈組鍵〉對逐列回呼的那一條,加上〈選擇點端〉的「核對兩邊分組一致」。
- 引句:「結果列有 `module` 時多帶 `module` 一鍵,沒有就不帶(字典的鍵跟現在相同)。」
- 問題:引擎在跑迴圈的當下就呼叫 `_KillHooks.flush` 交列給 `on_row`,這時結果列還沒有 `module` 這一欄。
  - `module` 要到迴圈結束後的蓋章段才寫進列裡。
  - 設計自己又要求「分組前先把每條配方的 `module` 鍵丟掉」,所以 flush 當下 `res.get("module")` 一律是 None。
  - 照字面「結果列有才帶」實作,`on_row` 收到的列永遠沒有 `module`。
- 重現:
  1. 例設定,行 M 被 `moneyOnly` 守著,跑 `lumos choice-kill`。
  2. `_gkey` 給的組鍵是 (`android`, `core/money`)。
  3. 逐列回呼收到的列沒有 `module`,造出的組鍵是 `android`,兩邊對不上。
  4. 每一列都被記成「開跑前後分到的模組不一樣」的錯誤列,判跑不出結果。
  5. S1、S3、S5 全部做不出來。
- 修法:`module` 要取自 flush 當下的 `self.marks[-1]["module"]`,不能取自結果列。
- 佐證:
  - file: `scripts/lumos:33992` `res.pop("module", None)` 與其後的 `res["module"] = mk["module"]` 在 `hk.flush()` 之後的蓋章迴圈。
  - file: `scripts/lumos:34107` flush 用 `mk = self.marks[-1]` 取當前組的標記;標記裡才有 `module`(`scripts/lumos:33762`)。

## F2
severity: minor
blocking: 否,結果值不會錯,只是同一行每次都被重跑、白花時限。
- 位置:〈選擇點端〉舊帳的存活例外。
- 引句:「多一個例外,兩種存活都適用:帳上那一筆的 `aborted`(基準不綠而拿掉的測試,只存測試名、不帶平台)裡,有任何一個名字屬於」
- 問題:這個例外分不出「舊版用錯指令才量不到」與「新版用對指令、測試本來就紅」。
  - 例設定下,`moneyOnly` 在 `core/money` 用表裡指令仍是基準紅(測試本身壞了、需要裝置之類)。
  - 新版寫的存活列 `aborted` 是 [`moneyOnly`],`moneyOnly` 又在 `mod_names` 裡。
  - 之後每次 `lumos choice-kill`,這一行都被判「不帶過去、重跑」。
  - 重跑又得到同樣的 `aborted`,永遠帶不過去。
- 缺口:帳列沒有版本或「用哪條指令」的標記可以區分,設計也沒給回頭條件。
- 佐證:file: `scripts/lumos:96334` `_choice_kill_pick` 的存活分支只比 `tests_sha`;設計新增的 `aborted` 檢查沒有「這筆是新版寫的」的判斷。

## F3
severity: minor
blocking: 否,模組組的續跑快取會安靜停用,不影響判定對錯,但 S2 的檔名預期值做不出來。
- 位置:〈狀態逐項去向〉`_KillPrep._cache_path` 那一列。
- 引句:「第一個參數改收組鍵:無模組組的雜湊輸入不變(檔名逐字相同);模組組在輸入尾端多接一格模組資料夾」
- 問題:`_cache_path` 第一行先查 `self.blob_of.get((plat, name))`,`blob_of` 的鍵是 (平台名, 測試名),由 `_choice_test_blobs` 產生。
  - 設計說測試鍵與測試指紋表不改,卻沒說這個查找要用 `_kill_gkey_split` 取平台名。
  - 照字面把組鍵直接傳進來,模組組查不到 `sig`,回 None。
  - 結果是續跑快取對模組組整個不寫不讀,大模組的覆蓋基準量不完就接不上。
  - S2 兩個模組組檔名不同的預期也會變成「兩個都是 None」。
- 佐證:file: `scripts/lumos:34537` `self.blob_of.get((plat, name))`。

## F4
severity: minor
blocking: 否,結果落在跑不出結果、不會判錯,但這個取捨設計沒表態。
- 位置:〈狀態逐項去向〉`_KillHooks.stopped` 那一列。
- 引句:「`_KillHooks.stopped`(已有決定性結果、後面不必再跑的壞法)」
- 問題:同一行的測試跨兩個模組組時,先跑的組逾時(`timed_out_weak`)會被當成決定性結果。
  - 先跑的組逾時,這個壞法就記跑不出結果。
  - 後跑的那組對同一行的配方被記成略過、不跑,就算它的測試能殺掉這個壞法也一樣。
  - 組順序固定,每次重跑結果相同,這行永遠是跑不出結果。
- 缺口:設計只講「一組被殺掉,後面的組不再跑,這正是要的」,沒有講逾時與編不過。檢查項目(2)問的「其中一組逾時怎麼算」在文裡沒有答案。
- 佐證:
  - file: `scripts/lumos:95597` `_CHOICE_STOP_ON` 含 `timed_out_weak`。
  - file: `scripts/lumos:97545` 的 `on_row` 把 `timed_out_weak` 當 decisive。
  - file: `scripts/lumos:34130` 的 `between` 對 stopped 的 group 記略過列。

## F5
severity: minor
blocking: 否,文字與程式不符,只影響〈成本〉與〈實務隱患〉對「輪不到的組」的推論。
- 位置:〈成本〉。
- 引句:「組的順序依 `_kill_gkey_sort`;時限到的時候排在後面的組還沒跑」
- 問題:引擎走訪組是依 `groups` 字典的插入順序,也就是配方第一次出現的順序,不是依組鍵排序。
  - 設計沒有任何一處要求引擎改成依 `_kill_gkey_sort` 排。
  - 〈實務隱患〉另一條「順序固定依組鍵排」同樣站不住。
- 佐證:file: `scripts/lumos:33750` `groups.setdefault((_gp, _gm), []).append(r)` 與 `for (plat, gmod), plist in groups.items()`。

## F6
severity: minor
blocking: 否,表的涵蓋聲稱不實,實作者靠通則補得出來。
- 位置:〈狀態逐項去向〉最後的「不用改的排序(23 處)」列,與 `_choice_kill_body` 那一列。
- 引句:「上列範圍裡跟組無關的排序(23 處)」
- 問題:`_choice_kill_body` 有一處對組鍵排序:`sorted({q for p in kr.plan_of.values() for q in p["plats"]})`。
  - `p["plats"]` 的元素改成組鍵之後,有 `app` 的行(字串)與模組組的行(tuple)同時待跑,這個 `sorted` 會丟型別錯誤。
  - 該表的對應列只講「拆平台名再查平台資料」,沒講這個排序。
  - 它也不在 23 處「沒有組鍵」的清單裡。
  - 只能靠〈組鍵〉那條「凡是對組鍵排序的地方一律帶 `_kill_gkey_sort`」的通則補上。
- 佐證:file: `scripts/lumos:99935`。

## F7
severity: minor
blocking: 否,預期值表的輸入照現行程式造不出來。
- 位置:預期值表 S2 的斷路器那一列。
- 引句:「讓 (`android`, `feature/checkout/impl`) 的合併快篩連續沒跑乾淨到斷路器跳開」
- 問題:這一列只有兩行,每個模組組各只有一行。斷路器要同一組連續 5 次「沒跑乾淨」才跳開(跑到測試後逾時要連續 15 次),一組一行最多數到 1,永遠跳不開。
  - 表裡沒寫要把門檻調成 1,也沒寫要多造行。
  - 這一列的預期(`merge_trips` 只在模組組)因此驗證不到。
- 佐證:file: `scripts/lumos:34148` `_CHOICE_MERGE_BREAKER = 5`,`scripts/lumos:34149` `_CHOICE_MERGE_HANG_BREAKER = 15`。

## F8
severity: minor
blocking: 否,理由敘述與程式不符,改法本身不受影響。
- 位置:〈狀態逐項去向〉`_KillMerge.survived` 那一列。
- 引句:「不分開的話,後一組會把前一組的名單蓋掉」
- 問題:現行寫法是 `mg.survived.setdefault(c.plat, set()).add(...)`,是取聯集、不是覆蓋。
  - 真實風險是兩個模組組的存活名單混成一份。
  - `finish` 對「每一組都由快篩判完」的判斷因此會偏向判 merged。
  - 這和文中的「蓋掉」是不同的錯法。改成組鍵仍然正確,但設計要測的失敗形狀寫錯了。
- 佐證:file: `scripts/lumos:35990`。

最嚴重等級 major,blocking 共 1 條。
