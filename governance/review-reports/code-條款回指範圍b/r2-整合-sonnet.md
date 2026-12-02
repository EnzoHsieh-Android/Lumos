severity: major

我在臨時 clone(a253b25e2)上做了五個改壞實驗(M1 到 M5),`-k` 子集都全綠,有兩個是 major、三個是 minor。基準 `-k scope` 為 492 passed、0 failed。S1 到 S26 的條款綁定都對得上,配對案例每一列都有測試走到。圖譜固定席與文件一致性沒有問題(見末段)。

## I1 推送前範圍覆蓋不看新舊,舊計劃被改到也會擋,測試照綠
severity: major
blocking: 是
file: `scripts/lumos:15522`(`_spec_gate_push_scope`)
計劃〈範圍〉3 與預期值表 S6 規定只擋新計劃。具體改壞:拿掉 `not _plan_sources_is_new(env, rr, prel, head, since=_scope_cover_since())` 這個條件。結果是推送時只要改到任何一份舊計劃,而它有範圍項沒條款,就被擋下。這是直接違反合約的行為,而且舊計劃很常見。

- 重現:改壞後跑 `python3.14 scripts/test_lumos.py -k spec_gate_push_scope`,10 passed、0 failed。
- 原因:`t_spec_gate_push_scope_coverage` 與 `t_spec_gate_push_scope_unreadable` 都用 `@_scope_since("2000-01-01")`,所有計劃都被當成新計劃。整份測試沒有任何一條跑「舊計劃推送不擋」。
- 規格面:S4 只驗規格閘那一路的舊計劃,推送前這一路沒有對應的舊計劃案例,預期值表也沒有。
- 補法:加一條 `@_scope_since("2099-01-01")` 的推送前測試,斷言 rc 0 且不寫 `scope-missing`。

引句:「if cov["section"] is None or not probs or not _plan_sources_is_new(env, rr, prel, head, since=_scope_cover_since()):」

## I2 生效日預設值 2026-12-15 沒有任何測試守著
severity: major
blocking: 是
file: `scripts/lumos:15280`(`_SCOPE_COVER_SINCE`)、`scripts/lumos:15288`(`_scope_cover_since`)
計劃〈用詞〉新計劃、SKILL.md 與 Systems/規格閘都寫明預設 `2026-12-15`,覆寫時往 stderr 講一次。具體改壞:把常數改成 `"2020-01-01"`。上線後所有 2020 年之後建的計劃改到就會被擋。

- 重現:改壞後跑 `-k spec_gate_scope`,70 passed、0 failed。
- 原因:測試總檔 `setdefault("LUMOS_SCOPE_COVER_SINCE","9999-12-31")`,每條範圍測試又都自己覆寫環境變數,預設常數永遠走不到。
- 對照:`_plan_sources_since` 有專屬測試,在 test_lumos.py 約 142943 行驗覆寫訊息。範圍覆蓋這邊沒有。
- 補法:加一條清掉環境變數的測試,驗預設值是 `2026-12-15`,覆寫生效時 stderr 只印一次。

引句:「_SCOPE_COVER_SINCE = "2026-12-15"      # 生效日(上線後給兩週讓手上的計劃補標;計劃〈用詞〉新計劃);LUMOS_SCOPE_COVER_SINCE 可覆寫」

## I3 同一行寫兩個 `[scope:]` 取聯集,沒有測試
severity: minor
blocking: 否
file: `scripts/lumos:13985`(`_scope_marks_read`)
計劃〈用詞〉範圍回指寫明「同一行寫兩個取聯集」。具體改壞:把 `vals.update(got)` 改成 `vals = set(got)`,變成後一個蓋掉前一個。跑 `-k scope` 為 492 passed、0 failed。現有案例都只有單一標記,例如 `[scope:3,1,3]`。
引句:「            vals.update(got)」

## I4 範圍項的子項歸屬在遇到頂層散文時要收尾,沒有測試
severity: minor
blocking: 否
file: `scripts/lumos:15338`(`_scope_items`)
計劃〈範圍〉1 要求遇到頂層非編號行就收尾。具體改壞:拿掉 `cur = None`。散文行之後的縮排子項會被併進上一個範圍項。這會讓選擇點路二把 `[[Systems/…]]` 指到錯的範圍項。跑 `-k scope` 為 492 passed、0 failed。S9 只測子項緊接在編號項後面的情形。
引句:「        if ln.strip() and not ln[0].isspace():\n            cur = None」

## I5 `_SCOPE_ITEM_RE` 的 `{1,3}` 位數上限沒有測試
severity: minor
blocking: 否
file: `scripts/lumos:15283`
〈用詞〉範圍項明定 `^[0-9]{1,3}\.\s`。把 `{1,3}` 改成 `{1,9}` 後,`-k spec_gate_scope` 為 70 passed、0 failed。像 `2026. 年度…` 這類頂層行會被當成範圍項,但沒有任何案例用四位數開頭的行去驗。
引句:「_SCOPE_ITEM_RE = re.compile(r"[0-9]{1,3}\.\s")」

## 其餘核對結果(都沒有 finding)
- **S1 到 S26**:每條都綁到真實存在的測試。`lumos spec-gate 條款回指範圍_計劃 --no-run` 的輸出為:範圍覆蓋 ✓ 6 項,條款綁定 ✓ 26/26,預期值表 ✓ 71 列。`spec-trace` 的範圍欄與覆蓋段跟計劃宣稱相符。
- **G5 與 G8 回歸**:我拿 r1 的舊 `_scope_marks_strip` 與舊 `_slot_strip_keys`,各跑 20 萬組隨機輸入(反引號、全形空白、沒收尾標記、鍵與 keep 回呼混合)逐字比對,0 差異。`shown()` 的 bisect 判重疊對非重疊有序區段正確。
- **配對案例**:G1 到 G8 每一列都有對應測試走到。G3 家節點名那側改壞沒翻紅,實作者已自承,我同意它在行為上等價,不另報。
- **計劃〈範圍〉每一句**:都找得到對應程式,沒發現計劃沒寫的行為。
- **圖譜鏡頭與文件**:固定席節點中,`design-loop` 的 INVARIANT 要求計劃條款綁測試,這次 26 條全綁、不受影響。`_guard_formal_line` 與 `INV_TAG_RE` 沒動。SKILL.md、Systems/規格閘的 WHY 與 responsibility、design-loop 的 SEE 行與程式一致。生效日 2026-12-15、縮排 4 格與 6 格、標題句式都對得上。其餘固定席節點(`bound-tests-gate`、`guard-kill`、`lumos-cli-*`)與這份 diff 無交集。

臨時目錄 `/private/tmp/lumos-seat-work/code-條款回指範圍b/整合-sonnet` 已刪。

最嚴重 severity:major;blocking 共 2 條
