severity: major

固定席(鏡頭檔 `fx2-lens-r2.txt`)逐條判:
- design-loop、bound-tests-gate、guard-kill、lumos-cli-lifecycle、測試假綠形態、lumos-cli-read:不影響。這份 diff 沒碰設計審處置閘、綁定測試閘、guard kill、re-inject sentinel、search 濾網的程式路徑。`test_lumos.py` 只改 3 支既有測試的輸入形態:頂層 `[]` 搬去另驗 vacuous、`@Config(sdk…)` 兩個例子拿掉、受限環境補掛輔助函式。這 3 處都沒有拿掉被保護的行為。
- pitfalls-code-loop、loop-convergence-recording:不影響。`_vendored_skip` 多了選填參數,其餘呼叫端(42047、67840、72213、77367、78068、79262 各行)沒傳新參數,行為不變。
- 「這次新增的殘留」段:鏡頭檔寫明算不出(時間預算用完)。我沒有自己補算,所以那段的問題(殘留問答有沒有換編號或改字重問)我沒有逐條答,不做「沒有」的判斷。

八個角度的結論:通過的角度只列一句,原因附在對應條目的敘述裡。

## G1 `seat-check --ledger` 遇到席名含孤立代理字元,寫帳時 UnicodeEncodeError 噴 traceback,修補只修了 print 路徑
severity: major
blocking: 是
file: `scripts/lumos:cmd_seat_check` 的越界帳寫入段(`with open(ledger, "a", encoding="utf-8")`)。外層只接 `except OSError`,`UnicodeEncodeError` 是 `ValueError` 子類,漏接。
引句:「f.write(json.dumps({"round": rnd, "seat": out["seat"],」
失敗情境:
- 派工單 `{"round":"r1","seat":"a\udc80b","materials":["mat.md"]}`(JSON 的 `\udc80` 轉義),報告含一句不在材料裡的引句,指令帶 `--ledger led.jsonl`。
- r1 E2 修補的宣稱是「含孤立代理字元的材料、席名印出時不崩潰」。這個修補只包了 stdout 的 `_seat_check_say`。
- 同一個席名在寫帳路徑用 `ensure_ascii=False` 直接寫進 utf-8 檔,照樣噴例外。`--json` 不帶 `--ledger` 時沒事,所以現有測試抓不到。
- 重現:`python3.14 scripts/lumos seat-check rep2.md --dispatch d8.json --ledger led.jsonl`,輸出 `UnicodeEncodeError: 'utf-8' codec can't encode character '\udc80' in position 26: surrogates not allowed`。
- 後果:違反 docstring 的「恆 rc0(觀測不擋)」,rc 變成 1;`led.jsonl` 被開成空檔,前面幾筆也沒寫。
- 同類的另一處:同一個函式裡 `ensure_ascii=False` 的寫法就這一處,改成 `ensure_ascii=True`(解回來字串不變),或把例外併進 `except (OSError, UnicodeEncodeError)` 走 rc2,二選一。

## G2 `_roster_dispatch_entries` 改走共用形狀函式後,頂層有 auditor 又帶空 `seats` 或非陣列 `seats` 的派工單,席數從 1 變 0 或變成跳過
severity: minor
blocking: 否
file: `scripts/lumos:_dispatch_seat_elems`、`scripts/lumos:_roster_dispatch_entries`。主線舊程式是先判 `"auditor" in obj`,再判 `seats` 是陣列。
引句:「if isinstance(obj, dict) and obj.get("seats") is not None:」
失敗情境:
- `{"auditor":"sonnet-x","seats":[]}`:主線算 1 席,新碼走 seats 優先,得 0 席也不算跳過,席數被低估。
- `{"auditor":"sonnet-y","seats":"abc"}`:主線算 1 席,新碼回「seats 必須是陣列」,被當壞檔跳過並印提醒。
- 實測新碼對這兩種形狀加 `{"auditor":..,"seat":..,"seats":{...}}` 都回 `([], 2)` 或 0 席。
- 範圍:`governance` 下現有 dispatch 檔我掃過,沒有非陣列 `seats`,所以只影響 roster 的實派數觀測。
- 原因:G1 的 preserve 列只保證「非空 seats」,空陣列與非陣列的行為從主線變了,沒有測試守。
- 補法:空 `seats` 與非陣列 `seats` 在有頂層 `auditor` 時回退成 flat。

其餘角度:
- 被刪掉的行為:`cmd_seat_check` 舊的 dispatch 必須是物件、materials 驗證搬進 `_seat_check_materials`,逐項等價。
- 跨檔追蹤:`_vendored_skip` 的 `states or ...`,`states` 是兩層 tuple 恆為真,沒有誤判空。
- 小改動閘的 `states` 與 `paths` 判斷順序一致,刪除的工具 hook 仍被 `_sc_judge` 點名。
- 空樹縮寫的三處呼叫(`_choice_range`、`cmd_test_guard`、`_lint_new_verdict`)都走 `_range_start_sha`,重寫 `diff_range` 的分支只在認成空樹時觸發。
- 慣例:沒有能逐字引出且指出違反行的 CLAUDE.md 條款,不報。

實驗複本已用字面絕對路徑 `rm -rf /tmp/lumos-seat-work/code-實驗回饋小修第二批/r2-通才-sonnet` 刪除。

最嚴重 severity:major;blocking 共 1 條
