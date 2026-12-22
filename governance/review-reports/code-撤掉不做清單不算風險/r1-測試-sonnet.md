severity: minor

### F1 S6 的手冊守衛放過換一種說法的舊規則
severity: minor
blocking: 否
依據: repro: 在複製品的 `AGENTS.md` 尾端加兩行舊規則,再跑 `env -u FORCE_COLOR python3.14 -B scripts/test_lumos.py -k t_nogo_light_review_text_gone`
```
加入:
- 寫在「## 不做」清單裡的危險詞不算風險,推送前另要一筆低風險設計審。
- Risky words under the "Not doing" list do not count toward plan risk.
輸出:
9 passed, 0 failed
```
引句:「return bool((_re.search(r"不做清單|不做節|##\s*不做", ln) and _re.search(r"跳過|略過|不算進|輕量|被跳", ln))」

- 中文只認「跳過、略過、不算進、輕量、被跳」,「不算風險、不掃、不列入、豁免」都會漏。
- 英文只認 light 或 skip,「do not count、exempt、ignored」也會漏。
- 放行清單另有一處偏寬:`scripts/lumos` 裡以 `older = (` 開頭的整行都放行,那一行很長,舊說法塞在裡面也不會紅。這一點我只讀了程式,沒實跑。
- 判 minor 是因為計劃〈驗收條款〉已寫明比對式抓不到的同義說法要人工清,測試照規格做了。
- 我另用幾種說法搜過手冊、技能手冊與 `scripts/lumos` 註解,沒找到殘留的現況舊說法。

### F2 測試設定讀不動時照舊放行,沒有測試守
severity: minor
blocking: 否
依據: repro: 把 `_spec_gate_push_scan` 裡印訊息和 `idx = False` 那兩行換成 `raise`,再跑 `-k spec_gate_push`
```
-k spec_gate_push: rc=0 (208s)
103 passed, 0 failed
```
引句:「print(f"[spec-gate 推送前] 平台設定讀不動({e}),留痕裡的測試這次不跑、放行")」

- 計劃〈範圍〉2 明寫這條路要照舊放行,這次也改到它。
- 測試檔裡搜不到這句訊息。
- 同一個改壞我也起了 `-k t_prepush_`,但跑超過 20 分鐘被我停掉,所以不能斷言整組都不紅。
- 這個缺口看起來改之前就有,不是刪測試造成的。

### F3 另一份計劃的條款仍綁著被刪的測試,描述的是已撤掉的行為
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/規格閘四個卡點修補_計劃.md:143`
引句:「def t_prepush_nogo_light_review_required():」

- 那一行是 S10,標了 `[keeps]`,寫「沒有輕量審就推送時應照舊擋下」,綁的就是這支被刪的測試。
- 那份計劃狀態是 done。計劃〈範圍〉6 說指到已刪測試的綁定要收尾,這一篇沒收。
- 建議改成 `[test-gone:…]`,或註明已被本計劃取代。

## 逐支判讀:刪掉的測試守什麼

| 被刪的測試(省略 `t_` 前綴) | 判定 |
|---|---|
| `spec_gate_nogo_` 開頭的 blank_then_prose、children_judged_alone、hash_ignores_whitespace、ignores_commented_heading、item_needs_negation、needs_light_review_output、section_skipped、stops_at_any_heading、title_exact;`spec_gate_push_stale_nogo_change`;`nogo_skip_lines_uses_h2_section_lines`;`nogo_skip_logic_version_pin`;`nogo_line_key_normalized`;`door_rule_fingerprint_covers_nogo` | 只守不做清單。共用的找節、可見行改由掃描判法釘值守著 |
| `spec_gate_nogo_links_still_count` | 主要守不做清單裡的連結;一般的連結訊號有沒有別支接手,我沒改壞驗證 |
| `spec_gate_nogo_tab_fullwidth_continuation` | 縮排那半由 `t_ns_indent_tab_and_fullwidth` 接手 |
| `spec_gate_records_nogo_skipped` | doctor 篩版本與輸入指紋那半由 `t_spec_gate_record_inputs_and_doctor_rule_filter` 接手 |
| `prepush_nogo_light_` 開頭的 arch_seat_names、bound_rows_same、major_fixed_without_gate、major_points_to_std、major_survives_regate、needs_non_arch_seat、only_exit、review_bound、review_midway_edit、review_required、review_template_flow、seat_ok_each_check、window_after_gate;`prepush_nogo_plan_not_skipped`、`prepush_nogo_smuggle_needs_light_review` | 只守輕量審。light 的棘輪與雜湊檢查另有 `t_m1_light_gate` 守,改壞會紅 |
| `prepush_nogo_std_` 開頭的 bad_ledger_lines、honest_writeback、needs_full_review_shape、nfd_loop、plan_text_quoted、reads_gov_once、reads_ledger_once、review_exit、seat_required、truncated_major_fail_closed;`prepush_nogo_full_review_on_own_loop`;`nogo_full_review_shape_unit`;`nogo_ctx_gov_unread_without_std`;`design_loop_manuals_nogo_major_std` | 只守 -std 出口 |
| `prepush_nogo_light_nfc_loop` | 順帶守帳的 NFC 分組。拿掉分組後 `-k spec_gate` 725 條全綠,但工具寫出的規格閘留痕本來就是 NFC,我的重現裡行為沒變,不列發現 |
| `prepush_nogo_deleted_plan_not_blocked`、`prepush_nogo_git_replace_still_blocks`、`prepush_nogo_git_grafts_still_blocks`、`prepush_nogo_light_deep_nested_line`、`prepush_nogo_light_bad_paths`、`nogo_light_cmd_quotes`、`prepush_spec_gate_done_stale_still_checks_nogo` | 有改名或改寫的接手 |

## 改寫與新增的測試
- **改寫的:** 刪掉的計劃、git 替身、grafts、深巢狀行、指令加引號、done 過期只提醒、壞型別、讀帳一次,各改壞一次都會紅,前置條件成立。
- **空字元路徑:** 拿掉 `_prov_read` 外層的 `ValueError` 時,`t_prov_check_nul_path_unreadable` 仍綠,由 `t_evidence_xz_no_fallback_when_raw_unreadable` 抓到,不算缺口。
- **新增的:** 預期值由夾具自己寫的行決定,沒有從被測函式導出。
- **條款綁定:** S1–S11 綁的測試都存在,內容對得上條款。S12 是人工項,`lumos decisions` 顯示 d1 已標被取代;doctor 與提交時的檢查我沒跑。
- **合約綁定:** Systems 與 Issues 筆記裡沒有未標記的綁定指到被刪測試,被刪的也沒掛在 ★ 合約行上。Projects 裡只有原計劃的條款行(依 S12 不查)和 F3 那一行。

## 總結
共 3 條,都是 minor,0 條 blocking。我沒找到「只靠被刪測試守著、改壞後行為真的出錯」的必要行為。

**改壞統計:** 18 處,抓到 14 處(含空字元那處由別支抓到)。沒抓到的 4 處:
- NFC 分組:行為沒變。
- 門只略過「- 不做扣款」開頭的行:這是我硬造的特定詞改壞,不列發現。
- 平台設定讀不動:F2。
- S6 換說法:F1。

**沒做完的:** 未改壞版本的 `-k t_prepush_` 整組沒有跑完;改寫與新增的主要測試是逐支跑的,全綠。

**清理:** 我自己那一層 `/tmp/lumos-seat-work/code-撤掉不做清單不算風險/測試-sonnet` 已刪。紅燈實驗另在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 留下現場,派工詞限我只刪自己那層,所以沒動,請編排者處理:
- `gctl-run-` 開頭、後綴為 `27g7wfrr`、`ko6z9ilx`、`ygnci6ps`、`4kwvv1v1`、`4k81xhwq`、`7go0t09h`、`xa5nbv5o`、`iwcazm4k`、`kjvruevv`、`ogx4ma95`、`2_83uzt0`、`rz1jsbu_`、`1km8_3hj`、`cdtjejbc`、`1rwcprs3`、`caopsnfo`、`rdhx848l`
- 資料夾 `nfdrepro`
- 被我中途停掉的幾次執行可能還留有現場,名稱我沒記到。
