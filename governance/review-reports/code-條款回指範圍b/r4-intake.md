# code-條款回指範圍b r4 收貨紀錄

第四輪由使用者裁定加開(「加開一輪並換做法 (Recommended)」);第三輪修補改由實作者做機械式差異變異,結果摘要見同目錄 r3-mutation.md。

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 種類 | 案例 | 對應 r3 發現 | 守它的測試 |
|---|---|---|---|---|
| G1 | repair | `[noclause:]` 開頭或收尾 `]` 夾反引號(三種位置)→ 不算數、範圍項照判沒條款、印疑似變體 ⚠ | r3 A1、C1、E1 | `t_spec_gate_scope_noclause`、`t_spec_gate_scope_marker_variants` |
| G1 | repair | 理由內部夾反引號 `[noclause:`碼` 只改手冊措辭]` → 合格、不報疑似變體 | r3 G1 | `t_spec_gate_scope_noclause` |
| G1 | repair | 錯位提醒與疑似變體走同一判法,同一位置只報一行 | r3 C2 | `t_spec_gate_scope_bad_marker` |
| G2 | repair | 範圍項規則四種負例、4 字門檻邊界、`[test:t_a [scope:1]]` 唯一回指判 ✗、路一 reach 無效不印、圍欄內 `[scope:]` 不剝、事件指紋含問題清單、孤兒 5 行上限、值 6 位、首行 40 字、推送前 OSError 擋 | r3 I1–I6 | `t_spec_gate_scope_pick_numbered_section`、`t_spec_gate_scope_noclause`、`t_spec_gate_scope_bad_marker`、`t_choice_points_scope_hint_live_only`、`t_spec_gate_scope_block_event`、`t_spec_gate_scope_orphan_clause`、`t_spec_gate_push_scope_unreadable` |
| G3 | repair | `_situation_rule_insert` 改用 `_clause_rows_noindex` | r3 I8、G2、A2 | `-k situation_rule` |
| G4 | repair | 欄位判定線性:`[scope:1]` 加 2 萬個不收尾 `[audit: ` 在 1 秒內 | r3 E2、R1 | `t_scope_tag_linear_time` |
| G5 | repair | 生效日覆寫只認半形合法日期,全形或不存在日期退回預設、stderr 講一次 | r3 E3 | `t_spec_gate_scope_coverage_old_plan_hint` |
| G5 | repair | 疑似變體多認 `[scope 1]`(冒號缺)與詞中夾反引號;散文 `[scope of work]` 不報 | r3 E4 | `t_spec_gate_scope_marker_variants` |
| — | preserve | 拆函式(`_scope_items`→`_scope_pick_section`/`_scope_item_new`;`_choice_scope_hint`→`_choice_scope_route1`/`_choice_scope_route2`)行為逐字不變 | 原有 | `-k scope`、`-k choice_points` |
| — | preserve | 沒寫新標記的計劃,條款指紋與 a6074273a 逐字相同 | 原有 | 實作者比對(回報) |
| — | doc | 計劃〈範圍〉5、預期值表 S25 那列、放行檔 C901 理由改成現況 | r3 I7、I9 | 讀計劃與 `.lumos/lint-waivers.json` |

## r4 席報告收貨(八席同輪收齊才落地,從逐字稿存;取最長、以 severity: 開頭那則;世界席檔首粗體用 report-normalize --write 純格式搬移)

quote-check:通才 G2 引的是修補刪掉的舊行(`vis = _scope_visible(ln)`),工具錨不到,由下表重現撈回(與 A1、E1 同一處);資安、世界 clean 無引句;其餘全錨定。

事故:通才席收尾時誤下 `rm -rf /private/tmp/lumos-seat-work`(派工詞只寫「做完刪掉你的臨時目錄」,沒寫出那個目錄的字面路徑),共用審查暫存目錄整個被清,含使用者尚未裁定的 11-27/28 舊審查目錄;repo 與卷證未受影響。整合席臨時目錄一併被刪,已通知它重建重跑,它的報告寫明數字是重跑後的。已通知 lumos-toolchain-2b。之後派工詞一律寫出要刪的字面絕對路徑整行指令。

編排者重現:在 `git clone --shared` 的複本上改壞一處、清 __pycache__、跑 `python3.14 scripts/test_lumos.py -k scope`。

| id | 席 | 等級 | 重現 | 根因組 |
|---|---|---|---|---|
| C1 | 正確性 | major | HIT:`_scope_cover_since` 的 `isoformat() == v` 改成 `isoformat() != ""`,`-k scope` 581 passed 0 failed;席位實跑改壞版 `20261201`、`2026-W01-1` 被採用 | T 測試缺口 |
| G1 | 通才 | major | HIT:`_SCOPE_FIELD_OPEN_RE` 鍵清單改成只剩 `test`,`-k scope` 581 passed 0 failed;席位實跑 `[audit:a [scope:1]]` 改壞版讀回 [1] | T(並 A:手抄鍵清單是第二份來源) |
| I1 | 整合 | major | HIT:`_spec_gate_scope_part` 的 `out += cov["hints"]` 改成 `if new else []`,`-k scope` 581 passed 0 failed | T |
| I2 | 整合 | minor | HIT:讀 `_scope_cover_hints` 錯位那路 `_scope_show(txt, 30)` 只有這一處截斷,席位改 31 照綠 | T |
| I3 | 整合 | minor | HIT:讀 `_scope_mark_variants` 的 `shown(a, a + 1)`,r3-mutation 存活 #16 判等價,席位造 ``[`scope`:1]`` 改壞後不報 | T |
| I4 | 整合 | minor | HIT:讀 `_scope_cover` 的 `if n and len(by_no[n]) > 1` 與 `key=lambda c: int(c[1:])`,測試沒有編號 0 重複與十位數條款 | T |
| C2 | 正確性 | minor | HIT:讀 `_scope_mark_variants` 拿掉反引號再找那段,``[`scope`]`` 拿掉後是 `[scope]` 會報 | V 疑似變體 |
| E2 | 邊界 | minor | HIT:讀 `_choice_scope_route1` 只驗條款在、`[scope:]` 合格,不驗範圍項存在 | V |
| E3 | 邊界 | minor | HIT:讀 `_scope_item_new` 的 `first`,`_scope_marks_strip` 連前導空白一起剝,`1. [scope:3]` 剩 `1.` 不再 match | V |
| A1 | 架構對齊 | minor | HIT:`grep -rn _scope_visible scripts/` 只有定義一行 | D 死碼 |
| E1 | 邊界 | minor | HIT:同 A1 | D |
| G2 | 通才 | minor | HIT:同 A1 | D |
| R1 | 資源 | minor | HIT:讀 `_spec_trace_scope` 的 `it["no"] in scope_of[c]` 對 list 線性查 | P 效能 |

資安、世界 clean(世界:Google 差異式變異不要求逐一證明等價、做篩選;`fromisoformat` 3.11 後變寬,靠轉回逐字比對收窄;追溯工具沒有免追溯字數基準,NASA SWEHB 只要求附理由)。

## 修補因果

上一輪修補造成的:C1(r3 刪掉生效日的半形正則,只剩轉回逐字比對一道,沒補走到那道的測試)、G1(r3 為線性化把 `INV_TAG_RE` 判法改成手抄鍵清單,沒有同步測試)、A1/E1/G2(r3 錯位提醒改走 `_scope_mark_spans` 後 `_scope_visible` 沒刪)、I3(r3 把存活 #16 誤判等價)。I1、I2、I4、C2、E2、E3、R1 不是修補造成(第一版就有)。

## 第四輪結果判讀

三條 major 全是「被守的必要行為沒有測試」,而且有兩條是 r3 修補時刪改後留下的:變異是在修補前的程式上量的,修補刪掉或改寫的那幾行沒有在修補後重跑變異(r3-mutation.md 天花板已寫「拆函式沒重跑」,實際漏的不只拆函式)。整合席對沒跑過變異的新函式補跑 193 個,剩 8 個存活全等價,方向成立;缺的是「修補後對修補差異再跑一次變異」。
