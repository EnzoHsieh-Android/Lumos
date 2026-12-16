severity: major

## 三問

① 修補要解的問題真的解了嗎?大部分解了,有兩處沒解完。
- 逐支算指紋、改名寫成「舊名 → 新名」、比某個提交時起點從該提交算、推送前共用同一條路:都解了。
- 起點提交、空改動、改名加沒追蹤的檔、Big5 已追蹤檔,我各跑修前和修後(臨時 git 專案共 4 個)。
  - `tip == base` 與空改動時,兩版指紋相同,都沒崩。
  - 同一批改動在「工作目錄、暫存、提交」三種狀態下,修後指紋一致(改名、CRLF、BOM、中文檔名、Big5 已追蹤檔都在內)。
  - 修前遇到 Big5 的算法也不同(修前 `558ea127`,修後 `6446f761`)。
- 兩處沒解完:
  - 沒追蹤的非 UTF-8 檔還是沒進指紋(F2)。
  - 巢狀太深只擋到約 15 萬層以上(F3)。

② 相鄰路徑還成立嗎?成立。
- 刪掉的條件我逐個找輸入試著證明它不是多餘的,都找不到反例,它們等價:
  - `_sd_cover` 的 `if want else -1` 和 `is not None`。`want` 為空時 `find("", 1)` 必回非負,而 `want` 沒有空白,命中範圍碰不到斷點那個 `"\n"`。
  - `_sd_merge_asks` 的 `d["cover"] and`、`bool(a) and`、`lead` 的空字串分支。同組沒有存活時只會有一個決定,有存活時決定必有引程式的列。
  - `_sd_view` 的兩個 `continue`。節點都連回列或值,排序鍵的 `order[...]` 不會缺鍵。
  - `_sd_print_top` 的 `if k in _SO_STATE_ZH`。`_sd_row_ok` 已限定 `state in _SO_STATE_ZH`。
  - `_sd_record` 的 `old["list"] != lid`。同一編號的 `made` 相同。
  - `_sd_handed_in` 先讀檔再判清單。訊息順序不變。
  - `_sd_check` 的 `_SoText(..., True)`。有 P 引句時 `_sd_origin` 在 `_so_own_words` 之前就回 agreed,快取只用 `.span`。
  - `_choice_layer_*` 拿掉 `UnicodeDecodeError`。它是 `ValueError` 的子類。
- 不改變的行為:
  - 不開 git 的 `_sd_changes` 在時間用完時照回 None(`_sd_sums` 逐支檢查,`_lens_git_dl` 與 `_ns_diff` 本身也有逾時)。
  - 3000 支檔、14MB 的 diff,`_sd_sums` 與 `_sd_split` 各約 0.8 秒,記憶體約 300MB。

③ 新發現的同一個案例修前修後各是什麼,見各條「歸因」。

## 發現

### F1 指紋「檔名排序」那道防護拿掉測試照綠,會讓提交後誤報「照舊版」
severity: major
blocking: no
引句:「"sha": _choice_sha(json.dumps(sorted(sums.items()), ensure_ascii=True), 32)」
依據: repro: 把 `_sd_changes` 的 `sorted(sums.items())` 改成 `list(sums.items())`,跑 `-k spec_decisions_units`(218 項全綠)與 `-k spec_decisions_stale`(15 項全綠)
- 輸入:已追蹤改了 `z.kt`,另有沒追蹤的 `a.kt`。列清單時算一次指紋,提交後以提交算一次。
- 修補後的 `sorted(...)` 是讓「沒追蹤的檔提交之後也不印」(S15)成立的唯一原因:
  - 沒排序時,列清單那一刻是已追蹤檔在前、沒追蹤檔接後面。
  - 提交後全部照 git 的路徑序,兩邊指紋不同。
- 現有測試的檔名剛好都讓已追蹤檔排在前面:
  - `units_diff` 只比「改了之後會變」,沒比「同一批改動、狀態不同、指紋一樣」。
  - `stale` 的 `new.kt` 排在 `_SD_KT` 之後。
- 拿掉排序後的實際輸出:
```
{'normal': ['ed414cc6', 'ed414cc6'], 'mutant': ['d1b4ee3a', 'ed414cc6']}
```
- 缺的測試:沒追蹤的檔名排在已追蹤檔前面(例如 `a.kt` 對 `z.kt`),比列清單時與提交後兩邊相等。
- 後果:推送前多印一行「照舊版」提醒,只是提醒、不擋。
- 歸因:修補造成的(`sorted` 是這輪新寫的,守它的測試沒寫)。修前版是整份先 `sorted(plain)` 再算,沒有這個問題。

### F2 沒追蹤的非 UTF-8 檔不進指紋,提交後必誤報,修補與測試把這當成正常
severity: minor
blocking: no
引句:「沒附的講原因:不是程式、不是 UTF-8;空檔不提」
依據: repro: 在臨時專案改 `z.kt`,另放沒追蹤的 Big5 檔 `big5.cs`,提交前後各呼叫一次 `_sd_changes`
- 修補只讓「已追蹤的 Big5 檔」能算指紋。沒追蹤的 Big5 檔在 `fresh` 那段被 `_so_read_text` 擋掉,只進 `skipped`,沒進 `sums`。提交後它變成 diff 裡的一支,指紋就變了。實測:
```
{'new': ['c5bac1f4', '84602f49'], 'old': ['247aa7b4', '9039858a']}
```
- 超過讀檔預算的沒追蹤檔是同一個形狀。
- 上述單元測試把這個行為寫成預期。
- 後果:同 F1,只是提醒。
- 歸因:原本就有(修前版同樣前後不一致);修補宣稱處理 Big5 但只處理一半。

### F3 「巢狀太深退件」只擋到 JSON 解析本身失敗的深度,中間深度仍整支崩;測試深度釘在剛好的臨界值
severity: minor
blocking: no
引句:「p.write_text("[" * 200_000 + "]" * 200_000, encoding="utf-8")」
依據: repro: 本機 Python 3.14.6 對 10 萬層巢狀仍解得開(`json.loads("["*100000+"]"*100000)` 回 list),20 萬層才丟 `RecursionError`
- 輸入:判讀檔 `[{"file": <10 萬層巢狀>, "fp":"x","before":"a","after":"b"}]`。
- 走到:`_choice_layer_load_result` 讀得過,`_choice_layer_sift` 的 `str(it.get("file"))` 對 10 萬層丟 `RecursionError`,沒人接,traceback 退出。實測:
```
20000 new sift ok / 20000 old sift ok
100000 new EXC RecursionError
100000 old EXC RecursionError
```
- 修補的語意是「巢狀太深退件、不整支崩」,實際只在解析器自己放棄(約 15 萬層以上)才成立。
- 兩支新測試用 20 萬層,剛好跨過本機臨界點。臨界點取決於解釋器的堆疊用量,換平台可能解得開,測試會因此紅。我只能在這台機器驗證,別的平台是 ⚠ 未驗。
- repo 裡本來有 `_secev_loads`(深度上限 128,迭代量深度),沒用上。
- `spec-origin --record` 這條我試了 10 萬層放在各欄,都被形狀檢查正常退件,沒崩。
- 歸因:原本就有(修前版 20 萬層與 10 萬層都崩);修補只補了一半。

### F4 `_choice_layer_json` 的 `RecursionError` 沒有任何測試守
severity: minor
blocking: no
引句:「except (OSError, ValueError, RecursionError):」
依據: repro: 把 `_choice_layer_json` 的 `RecursionError` 拿掉,跑 `-k spec_decisions_units` 218 項全綠、`-k choice_layer` 181 項全綠
- 同一輪修補在 `_choice_layer_load_result` 與 `_sd_load` 補的 `RecursionError`,拿掉後測試都會紅。
- 只有這一處(讀 `_sd_list` 與選擇層的清單檔)沒有對應的深巢狀案例。
- 這個檔是工具自己寫的,出事機率低。
- 歸因:修補造成的(漏補測試)。

## 被我證明守得住的

我複製 repo 逐一改壞,這些都有測試翻紅:
- `_sd_sum` 拿掉 CR、BOM、nfc 任一個
- 整個忽略刪掉的行
- `_sd_sums` 的時間檢查
- 認成改名時不再問一次 `--no-renames`
- 沒追蹤的檔不進指紋
- 比某個提交時起點不從提交算
- `_sd_shape` 的壞字元檢查
- `_choice_layer_str_errs` 的壞字元檢查
- 改名寫成「舊名 → 新名」
- `_choice_layer_load_result` 拿掉 `RecursionError`
- `_sd_load` 的深巢狀

替身還原:`_sd_swap`、`t_spec_decisions_after_material` 都在 `finally` 還原。五支新測試沒有永遠為真的斷言。

## 固定席

- `Systems/lumos-cli-read.md`、`Systems/guard-kill.md`、`Systems/design-loop.md`、`Systems/lumos-cli-lifecycle.md`、`Systems/測試假綠形態.md`、`Systems/bound-tests-gate.md`:
  - 這份修補只動「沒講定的決定」區段與選擇層讀結果檔,沒碰它們的 `★INVARIANT★` 綁定測試。
  - 不受影響,綁定測試沒有因此翻紅(我只跑了 `spec_decisions` 與 `choice_layer`,沒跑它們綁的測試)。
- `Systems/pitfalls-code-loop.md`、`Systems/loop-convergence-recording.md`:改的是 `scripts/lumos` 的別一塊,不影響。
- 其餘只列名的 Systems 與 Projects 筆記:這份 diff 動的是 `_sd_` 一帶與 `_choice_layer_json`、`_choice_layer_str_errs`、`_choice_layer_load_result`,與它們的範圍沒有重疊,不受影響。
  - 例外:
    - `規格落成可驗收條件_計劃`、`審查收斂規則_計劃`、`推送前一次列出全部擋下原因_計劃`,若描述推送前提醒的輸出,要看一眼 `_sd_push_remind` 現在共用 `_sd_stale`。
    - `回頭重讀指紋不因主線前進失效_計劃` 與這次用的 `_lens_default_base(tip=…)` 同源,行為沒變。
- 治理帳的「新增殘留算不出來」那段是機器附加資料,與這份 diff 的程式內容無關,我無法判斷它。

最高等級:major(F1,測試守不住 S15 的排序,實際影響只是推送前多一行提醒)。

## 清理

我的工作目錄 `/tmp/lumos-seat-work/code-列出沒講定的決定/修補與測試-sonnet` 已刪除。

我的測試跑完留下 `gctl-run-*` 現場在 `$TMPDIR`(目前有 1000 多份,別的會談也在跑測試),我分不清哪些是我的,所以沒動。時間在 17:52–18:14 的約 14 份可能是我跑紅的現場,請你或編排者確認後再清。
