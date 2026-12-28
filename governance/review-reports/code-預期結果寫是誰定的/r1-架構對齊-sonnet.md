severity: minor

## 三問

**1. 分層與依賴方向:跟鄰居一致。**
- 新碼仍放在 spec-origin 這一區,由 `_so_report`、`_so_gate_line`、`cmd_spec_origin` 呼叫,沒看到反向或跨層直呼。
- 逐列看沿用鄰居的工作目錄、清理、清單讀取與結果檔讀取(`_choice_layer_work`、`_choice_layer_prune`、`_choice_layer_json`、`_choice_layer_load_result`)。對照 file: `scripts/lumos:22503`、file: `scripts/lumos:22627`。
- 寫 `.rows.jsonl` 用 `_drift_ledger_append`,外面包 `_vault_write_lock`,跟 `_sd_record` 同形。對照 file: `scripts/lumos:87328`。
- 治理帳走 `_gov_vc_fp_seen` 查重再 `_gate_event`,跟 `_plan_sources_block_event` 同形,對照 file: `scripts/lumos:17693`。這筆進版控帳,設計筆記有寫明。

**2. 命名與錯誤處理:大致一致,兩處例外見 F1、F2。**
- 擋下一律走 `_situation_rule_say`,印字沿用 `_so_show`,跟 `_sd_material`、`_sd_record` 一樣(file: `scripts/lumos:22483`)。
- 生效日用 `_since_env` 與 `_plan_sources_is_new`(file: `scripts/lumos:17739`、file: `scripts/lumos:17670`)。

**3. 第二種做法:沒看到要算 major 的。**
- 讀檔上限與路徑安全沿用 `_retro_read_bytes`、`_SD_DOC_MAX`、`_repo_path_unsafe`,跟 `_sd_load` 一樣(file: `scripts/lumos:22675`)。
- 表格切格沿用 `_expected_split_cells`、`_so_table`、`_expected_table`,指紋沿用 `_choice_sha`(file: `scripts/lumos:17201`、file: `scripts/lumos:20756`)。
- 材料不分份、改成「收完這批再跑一次」,跟 `_sd_pack` 加 `--part` 不同。設計筆記明寫要這樣,所以不列。

## F1 新區塊的函式前綴跟既有的審查證據大小區塊撞在一起

severity: minor
blocking: 否
依據: file: `scripts/lumos:74965`

引句:「_ES_SINCE = "2026-12-30"      # 生效日:這天起建立的計劃才讀來源欄」

- 主程式裡 `_ES_` / `_es_` 已經是另一個功能的前綴:`_ES_CFG_KEY`、`_ES_NAME`、`_es_mb`、`_es_measure`、`_es_judge`、`_es_settings`、`_ES_HOWTO`(file: `scripts/lumos:74968`)。那一塊管的是審查證據大小上限。
- 這份 diff 又用同一個前綴放來源欄的整組函式與常數。我查過,目前沒有同名定義,行為不受影響。
- 後果是單檔裡用前綴搜尋會混出兩個不相干的功能,之後加名字也可能撞到而被靜默覆蓋。
- 最小修法:來源欄那組換一個沒人用的前綴。

## F2 逐列看的收件路徑沒照鄰居的清單失效處理

severity: minor
blocking: 否
依據: file: `scripts/lumos:22530`

引句:「return _er_record(env, rel, rows, record) if record is not None else _situation_rule_say(」

- 鄰居兩支收件函式,清單不在時印的是自己那一種的重出指令:`_sd_record` 用 `_SD_LIST_GONE`(file: `scripts/lumos:22530`),`_choice_layer_record` 叫人重跑 `choice-layer --template`。
- 具體輸入:逐列看的清單超過 14 天被清掉,或編號打錯,再跑 `--record r.json --list <編號>`。
- 走到哪:`_er_list` 回 None,`_so_by_list` 掉進 `_sd_record`,印出 `_SD_LIST_GONE`。
- 結果:訊息叫人跑 `--decisions before|after`,沒提 `rows`,照做會出成另一種材料。
- 另一處不一致:`_sd_record`(file: `scripts/lumos:22630`)與 `_choice_layer_record`(file: `scripts/lumos:115203`)收件開頭都先呼叫 `_choice_layer_prune`,`_er_record` 沒有。
- 最小修法:`_SD_LIST_GONE` 的指令補上 `rows`,`_er_record` 開頭補清理。

總結:最嚴重等級 minor,blocking 0 條;不對齊共 2 條,其中 major 0 條。
