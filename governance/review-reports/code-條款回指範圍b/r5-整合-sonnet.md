severity: major

整合-sonnet 席,r5-B.patch(測試)加 r5-A.patch 對照計劃。我另外在臨時 clone `整合-sonnet-r5/mut2` 實際套了 18 個變異,結果如下。

- **會被測試擋住:** S1–S26 都有對應的測試,`spec-gate --no-run` 與 `spec-trace` 都過,`INV_TAG_RE` 展開後與修補前逐字相同。
- **照綠但被我證明有行為差別:** 以下 5 個變異在 `-k t_spec_gate_scope`、`t_spec_gate_push_scope`、`t_spec_trace_scope`、`t_scope_`、`t_choice_*scope*` 全綠。我另寫一支探針測試,在原碼綠、變異後紅,證明行為有差。

## I1 推送前沒有任何「全覆蓋的新計劃不被擋」的測試
severity: major
blocking: 是
file: `scripts/lumos:15609`;計劃〈範圍〉3「新計劃不合就擋」
變異:拿掉 `not probs or`,即 `if cov["section"] is None or not _plan_sources_is_new(...)`。
具體失敗:推送改到一份範圍全有條款的新計劃,本該放行,變異後原因清單為空卻照樣擋。探針 `t_zz_probe_push_pass` 在 HEAD 綠、變異後紅。
測試只推過「不合格」「讀不到」「不是計劃」「無條款」「舊計劃」,沒有一支推「合格的新計劃」。
引句:「`t_spec_gate_push_scope_coverage` 的 `r = _hre_push(d, kg, "HEAD~1..HEAD")` / `check("S6 只改程式檔 → 不因這份計劃擋"`」
(此為席外查證:`file: scripts/test_lumos.py` 的 r5-B.patch hunk;被審 diff 內無該條件的正向案例)

## I2 選擇點路二的「家節點出現」條件沒有反向案例
severity: major
blocking: 是
file: `scripts/lumos:82342`;計劃〈範圍〉5 路二、預期值表 S9
變異:`if links & mine and ...` 改成 `if links and ...`。任何範圍項只要帶任何 `[[Systems/…]]` 連結,就會被當成「這支檔的家」而被提示。
具體失敗:改到 `app/F.kt`(家是 `Systems/規格閘`),範圍項 1 寫 `[[Systems/別的節點]]`,應不印卻印出「範圍項:甲 第 1 項」。探針 `t_zz_probe_route2_nonhome` 在 HEAD 綠、變異後紅。
S9 的負例只有「反引號裡的連結」與「查不到」,沒有「連到別的節點」。這個條件是路二唯一的判準。
引句:「`check("S9 反引號裡的連結不算、兩條路都查不到 → 不印範圍那一行", "範圍項:" not in out and _ck_loc(1) in out`」

## I3 兩個以上 0. 的案例只斷言一半(配對案例 G1「只報編號有 0」)
severity: major
blocking: 是
file: `scripts/lumos:15518`;intake 配對案例 G1、r4 I4
變異:`if n == 0 or any(...)` 改成 `if any(...)`。輸出多一行「範圍項 0 沒有條款回指」,這是叫作者去補一條 `[scope:0]` 條款,但 0 是寫錯的值,補不了。探針 `t_zz_probe_zero_item` 在 HEAD 綠、變異後紅。
`t_spec_gate_scope_bad_numbering` 只斷言「範圍編號 0 重複」不出現,沒斷言「範圍項 0 沒有條款」不出現,而 intake 寫的是「只報編號有 0」。
引句:「`check("S11 兩個 0. → 只報「編號有 0」、不另報「範圍編號 0 重複」(代碼審 r4 I4)", "範圍編號有 0" in out and "範圍編號 0 重複" not in out, out[-600:])`」

## I4 spec-trace「rc 規則不變」沒有測試
severity: major
blocking: 是
file: `scripts/lumos:18045`;計劃〈範圍〉4「rc 規則不變」
變異:`return 1 if untagged else 0` 改成「或有範圍項沒條款也回 1」。條款全綁好、只有範圍項沒條款的計劃,rc 由 0 變 1。探針 `t_zz_probe_trace_rc` 在 HEAD 綠、變異後紅。
`t_spec_trace_scope_column` 第一次 run(範圍項 1 沒條款)沒斷言 returncode。
引句:「`r = run(kg, "spec-trace", "Projects/甲_計劃")` / `check("S7 範圍覆蓋段列「範圍項 1:沒有條款」「範圍項 2:S1」"`」

## I5 `[noclause：…]` 全形冒號沒有測試
severity: minor
blocking: 否
file: `scripts/lumos:13948`;〈用詞〉免條款形狀 `\[noclause[:：]…\]`
變異:`_NOCLAUSE_TAG_RE` 拿掉 `：`,全形冒號的免條款變成疑似變體、範圍項判沒條款。探針 `t_zz_probe_noclause_forms` 在 HEAD 綠、變異後紅。S10 只對 `[scope：…]` 測了全形冒號。
引句:「`for good, want in (("[scope：2]", [2]), ("[scope:1, 3]", [1, 3]),`」

## I6 疑似變體提醒的「看得見」過濾(圍欄、HTML 註解)沒有測試
severity: minor
blocking: 否
file: `scripts/lumos:15464`
變異:`_visible_lines(_note_lines(_plan_sources_uncomment(text)))` 改成 `enumerate(_note_lines(text), 1)`。圍欄與註解裡的 `[Scope:2]`、`[scope :1]` 範例會被印成 ⚠。只是提醒、不改 rc。探針 `t_zz_probe_hint_fence` 在 HEAD 綠、變異後紅。
引句:「`for no, ln in _visible_lines(_note_lines(_plan_sources_uncomment(text))):`」

## 變異範圍的挑戰
我沒拿到 r4-mutation.md 那 54 個存活的逐筆清單,只讀到摘要,所以無法逐個反駁「36 個條件包裝」。我自己挑的是「拿掉整個條件」的變異。
- **等價(已驗證):** `_NOCLAUSE_TAG_RE` 加 `re.I` 存活,是因為 `_scope_mark_spans` 開頭的 `"noclause" not in line` 捷徑先把大小寫變體擋掉。
- **已被測試擋住:** 推送路徑拿掉 `cov["section"] is None`;規格閘把 `section is None` 分支挪到問題分支之後;`_gov_vc_fp_seen` 讀不到帳回 True;`_SCOPE_TAG_RE` 加 `re.I`、容許冒號前空白、容許跨方括號。

## 配對案例逐列驗收(G1–G5 與文件列)
- **G1 前三列、G2、G3、G5、文件:** 都有案例,守它的測試存在且會紅。
- **G1 第四列(兩個 `0.`):** 只驗到一半,見 I3。
- **G2 preserve:** `INV_TAG_RE` 正則字串比對相同(Python 實測 `True`)。`-k t_drift_code_review_r2` 12 項綠。`-k clause` 綠。
- **G4:** `_scope_visible` 在 `scripts/` 已無,只剩計劃筆記一行歷史敘述。
- **`-k templates`:** 399 綠。`templates.md` 十處派工詞與 §0 規則都補了「只准刪自己那一層」。

## 計劃、筆記、skills 與程式一致性
- Systems/規格閘的 WHY 與程式一致(規格閘順序、推送前併入位置、spec-trace、路一路二)。
- `skills/lumos-project-notes/SKILL.md` 的新段與程式一致(生效日 2026-12-15、補 `[[Systems/…]]` 與 `[noclause:]` 理由字的副作用)。
- `lumos-design-loop/SKILL.md` 與 `lumos-code-loop/SKILL.md` 新增的兩段沒有與程式或既有測試衝突。
- `design-loop.md` 的 `SEE:` 格式合規。

## 圖譜鏡頭固定席
- 鏡頭檔固定席逐條判「不影響」:`lumos-cli-read`(search 預設排除 superseded)、`guard-kill`(rc 優先序與 `--json` 純度)、`bound-tests-gate`、`lumos-cli-lifecycle`(re-inject)、`測試假綠形態`、`pitfalls-code-loop`、`loop-convergence-recording`。這份 diff 沒碰這些合約的程式路徑。
- `design-loop` 處置閘第五步:`_clause_check` 不動,`_clause_body_of` 只多剝看得見的 `[scope:]`、`[noclause:]`,沒寫標記的條款不變。
- `測試假綠形態` 的 INVARIANT 與 I1–I4 同族:這幾支新測試的「翻紅釘」只測正面場景,缺反向前置斷言。
- 殘留與外部碼表補選的段落鏡頭沒算出來,我沒有對那一段作答。

## 殘留
- 我的臨時 clone 已用指定那一行刪掉。
- 我跑變異與探針時,測試在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 下留下 `gctl-run-*` 現場,約 10 個,測試紅時才會保留。派工詞只准我跑那一行刪除,所以沒刪,請編排者收尾時刪。

最嚴重 severity:major;blocking 共 4 條
