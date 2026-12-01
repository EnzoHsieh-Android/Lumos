severity: minor

整合與知識同步鏡頭:文件與修補後的程式大致對得上,只找到兩處舊說法殘留,都是措辭層級。

已對過的項目(不影響):
- 計劃〈範圍〉2〈驗證〉、〈條款〉S12、〈預期值表〉S10 與 S12 各列、〈審計修正紀錄〉r3 那條,都與 `cmd_seat_check` 現況一致:`out` 值原樣保留、`--json` 與 `--ledger` 用 `json.dumps` 預設編碼、文字輸出走 `_seat_check_line` 整行 `_kill_esc`、截斷在原字串上截。
- 共用形狀函式只切形狀、roster 另判頂層 `auditor` 加空或非陣列 `seats`:計劃〈範圍〉2、S10、design-loop 的 WHY 與 `_dispatch_seat_elems` 的 docstring 說法一致。
- 錨點清單壞形狀:程式新加 `TypeError`,預期值表有 S2 列。TAB 檔名:程式 `split("\t", 2)`,預期值表有 S2 列。roster 印席名先 `_kill_esc`:程式與 S10 一致。
- 新寫的兩句:
  - `skills/lumos-code-loop/SKILL.md` 步驟 5 那句說「每個寫出點個別改壞驗證」,對得上 r4-intake G1 列的「實作回報 11 處全紅」,也對得上 `t_seat_check_lone_surrogate` 的 docstring。引用的 `cap-retro.json` 存在。
  - `03-寫回圖譜.md` 第 6 條描述的 r2 到 r3 C1 過程與計劃紀錄相符。第 7 條接得上,repo 裡沒有其他地方引用舊的第 6 條編號。
- `seat-check` 的 `--help` 與 `cmd_seat_check` docstring 沒有舊說法。全 repo 找不到 `_seat_check_say`、「逐欄位 `_kill_esc`」或 seat-check 的 `ensure_ascii=False` 殘留(上面的 `ensure_ascii=False` 命中都在其他命令)。

## I1 計劃〈範圍〉1 末句仍寫「`_sc_changed_files` 本身不改」,這輪的程式改了它
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/實驗回饋小修第二批_計劃.md` 〈範圍〉1 末句;`scripts/lumos` 的 `_sc_changed_files`。
場景:r3 E3 把 `_sc_changed_files` 的 `t.split("\t")` 改成 `t.split("\t", 2)`,〈預期值表〉有 S2「TAB 檔名」列。〈範圍〉卻仍寫「`_sc_changed_files` 本身不改(它另有選擇點那個呼叫端)」。
後果:照文件做會以為選擇點那個呼叫端行為沒變,但它也吃到了 TAB 路徑的新解析。條款與預期值表沒有提這個呼叫端。
引句:「`_sc_changed_files` 本身不改(它另有選擇點那個呼叫端)。」

## I2 `_seat_check_materials` 行內註解仍寫「由 cmd_seat_check 用 _kill_esc 跳脫」
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_seat_check_materials` 內 `os.fsencode(mp)` 那行註解。
場景:現在只有文字輸出經 `_kill_esc`,`--json` 與 `--ledger` 靠 `json.dumps` 預設編碼,註解還是逐欄位時代的說法。這是上面搜尋清單裡唯一剩下的逐欄位舊措辭,會誤導下一個改這裡的人。
引句:「組進輸出前由 cmd_seat_check 用 _kill_esc 跳脫」

最嚴重 severity:minor;blocking 共 0 條

臨時目錄:這一席沒有建任何臨時目錄(`/tmp/lumos-seat-work/code-實驗回饋小修第二批/r4-整合-sonnet` 不存在),也沒有背景程序。
