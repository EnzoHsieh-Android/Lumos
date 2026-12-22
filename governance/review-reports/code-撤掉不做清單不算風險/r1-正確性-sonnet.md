severity: minor

主要路徑沒找到會走錯的輸入，只有一條文件層的小問題。

### F1 另一份計劃的條款仍指向已刪掉的測試和舊行為
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/規格閘四個卡點修補_計劃.md:143`
引句:「原計劃的 d1 應標成被取代,而且提交時的筆記形狀檢查與 doctor 都不應報懸空綁定」

`規格閘四個卡點修補_計劃` 的 [S10] 仍寫「不做清單略過了危險詞的風險低計劃沒有輕量審就推送時，推送前應照舊擋下」，標著 `[keeps]`，綁的是 `[test:t_prepush_nogo_light_review_required]`。

- 這支測試在本次變更中已刪掉，這個行為也撤掉了。
- 新計劃只交代了原本那份「不做節」計劃的條款怎麼收（上面引句），沒提這一篇。
- 後果是查「推送前還擋什麼」的人會讀到一條已經不成立的保留行為。
- 這份計劃已是 done，條款行機器不查，所以不會擋任何推送。
- 建議在那篇補一行 WHY，指向 `[[Projects/撤掉不做清單不算風險_計劃]]`。

## 逐支檢查：刪掉的函式寄放過什麼守衛

| 刪掉的函式 | 原本做的檢查 | 現在誰接手 |
|---|---|---|
| `_nogo_line_says_nogo`、`_nogo_skip_lines` | 只有判法 | 不需要；共用的找節、可見行、剝行內標記併進 `_DOOR_SCAN_LOGIC_FUNCS` 釘值 |
| `_nogo_line_key`、`_nogo_skipped_rows` | 只有雜湊與取行 | 不需要 |
| `_nogo_words`、`_nogo_light_cmd` | 顯示與引號 | `_design_loop_cmd` 照舊用 `_sh_quote` |
| `_same_file_path`、`_nogo_snapshot_rows`、`_nogo_review_unbound` | 審材路徑與快照驗證 | 只服務那個出口 |
| `_nogo_light_window`、`_nogo_light_gate`、`_nogo_seat_ok`、`_nogo_has_named_seat`、`_nogo_is_arch_seat` | 審查帳判定 | 只服務那個出口；`loop status --light` 的 ratchet 在 `_light_gate_fails`，沒動 |
| `_nogo_full_review_shape`、`_nogo_full_review_gate`、`_nogo_ctx_gov` | 壞帳行 fail-closed、手改帳欄位型別不崩 | 只服務那個出口；`loop status --disposal` 仍傳 `bad_linenos` |
| `_spec_gate_full_row` | 整列保留 | 只給 -std 出口用 |
| `_spec_gate_push_light`、`_nogo_light_block_event` | 審查帳讀不到就擋、記治理事件 | 讀不到帳在 `_spec_gate_push_scan` 開頭照擋；事件種類沒有別的讀者 |
| `_spec_gate_push_nogo_only` | 檔案不在磁碟就不查、讀不成文字就擋 | `_spec_gate_push_unreadable` |

`_spec_gate_push_unreadable` 現在對所有不跑全套的候選都查，不只改到的那些。讀不成文字的筆記沒有 `status`，不會因連結被挑中，所以實際範圍沒變。

## 呼叫端、新舊互讀、冪等

- **拿掉的東西**：`nogo_skipped`、`g3_sha_override`、`events`/`gov_err`、`cur_sha_override`（`_light_gate_fails` 的）、`lid`、`only`、`bad=`，我在 `scripts/`、`skills/` 沒搜到殘留使用者。
- **新程式讀舊留痕**：多出的欄位被忽略。略過清單是空的照舊放行；略過過詞的現在判高擋下。
- **舊程式讀新留痕**：判低的新留痕裡沒有可略過的詞，舊版算出的條款指紋相同。
- **冪等**：已實作完的計劃若改寫那一句後重跑規格閘，會因門規則版本不同被「實作後才跑」擋住。擋下訊息已寫明空殼補法。

## 測試與推送前檢查

在自己的 `--shared` 複本跑子集，全部通過、0 失敗：

| `-k` | 通過數 |
|---|---|
| spec_gate | 725 |
| door | 325 |
| nogo | 33 |
| disposal | 289 |
| light | 178 |

另外，在複本跑 `spec-gate --push-check a22d78d7f..HEAD` 目前會擋下：`撤掉不做清單不算風險_計劃` 的預期值表（指紋 `a9df9397e636`）還沒簽。這不是程式缺陷，但推送前要先完成簽核。

## 圖譜與角色鏡頭

固定席節點沒有附上，以下是我自己挑的相關筆記：

- **`Systems/規格閘`**：不影響現行合約。舊的輕量審條目已標 superseded，git replace 與 grafts 的測試改名後仍在。
- **`Systems/design-loop`**：不影響。`_disposal_judge` 只少了推送前那個呼叫端，筆記已改寫。
- **`Systems/lumos-cli-read`**：不影響行為。裡面提到舊版本號連動規則的是歷史 WHY 行。
- **角色卡**：派工詞只寫了開啟，沒附內容，我沒有額外套用。

白話總結：共 1 條，0 條 blocking。自己的臨時目錄已刪掉。
