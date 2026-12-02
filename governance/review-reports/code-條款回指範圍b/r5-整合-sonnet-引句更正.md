severity: major

整合-sonnet 席重交。結論、severity、條數都沒變,只有每條引句改成從 r5-snapshot.patch 逐字複製的單一片段。`quote-check` 6 條全數錨定,報告檔已照指示刪掉。

- I2 的引句原本是測試那一行,改成了 `scripts/lumos` 的 `links & mine` 那一行。
- I1 引的是你指定的 `scripts/lumos` 條件片段,I4 引的是 `return 1 if untagged else 0`。

## I1 推送前沒有任何「全覆蓋的新計劃不被擋」的測試
severity: major
blocking: 是
file: `scripts/lumos:15609`;計劃〈範圍〉3「新計劃不合就擋」
變異:拿掉 `not probs or`,即只剩 section 與新舊判斷。推送改到一份範圍全有條款的新計劃,本該放行,變異後原因清單為空卻照樣擋。探針 `t_zz_probe_push_pass` 在 HEAD 綠、變異後紅。測試只推過不合格、讀不到、不是計劃、無條款、舊計劃,沒有一支推合格的新計劃。
引句:「if cov["section"] is None or not probs or not _plan_sources_is_new(」

## I2 選擇點路二的「家節點出現」條件沒有反向案例
severity: major
blocking: 是
file: `scripts/lumos:82342`;計劃〈範圍〉5 路二、預期值表 S9
變異:`links & mine` 改成 `links`。範圍項只要帶任何 Systems 連結就被當成這支檔的家。改到 `app/F.kt`(家是 `Systems/規格閘`),範圍項 1 寫 `Systems/別的節點`,應不印卻印出提示。探針 `t_zz_probe_route2_nonhome` 在 HEAD 綠、變異後紅。S9 負例只有反引號裡的連結與查不到,沒有連到別的節點。
引句:「if links & mine and (plan, it["no"]) not in hits:」

## I3 兩個以上 0. 的案例只斷言一半(配對案例 G1「只報編號有 0」)
severity: major
blocking: 是
file: `scripts/lumos:15518`;intake 配對案例 G1、r4 I4
變異:`n == 0 or` 拿掉。輸出多一行「範圍項 0 沒有條款回指」,叫作者補 `[scope:0]` 條款,但 0 是寫錯的值補不了。探針 `t_zz_probe_zero_item` 在 HEAD 綠、變異後紅。`t_spec_gate_scope_bad_numbering` 只斷言「範圍編號 0 重複」不出現,沒斷言「範圍項 0 沒有條款」不出現。
引句:「"範圍編號有 0" in out and "範圍編號 0 重複" not in out」

## I4 spec-trace「rc 規則不變」沒有測試
severity: major
blocking: 是
file: `scripts/lumos:18045`;計劃〈範圍〉4「rc 規則不變」
變異:untagged 之外,有範圍項沒條款也回 1。條款全綁好、只有範圍項沒條款的計劃,rc 由 0 變 1。探針 `t_zz_probe_trace_rc` 在 HEAD 綠、變異後紅。`t_spec_trace_scope_column` 第一次 run(範圍項 1 沒條款)沒斷言 returncode。
引句:「return 1 if untagged else 0」

## I5 `[noclause：…]` 全形冒號沒有測試
severity: minor
blocking: 否
file: `scripts/lumos:13948`;〈用詞〉免條款形狀
變異:`_NOCLAUSE_TAG_RE` 拿掉全形冒號,全形冒號的免條款變成疑似變體、範圍項判沒條款。探針 `t_zz_probe_noclause_forms` 在 HEAD 綠、變異後紅。S10 只對 scope 測了全形冒號。
引句:「for good, want in (("[scope：2]", [2]), ("[scope:1, 3]", [1, 3]),」

## I6 疑似變體提醒的「看得見」過濾(圍欄、HTML 註解)沒有測試
severity: minor
blocking: 否
file: `scripts/lumos:15464`
變異:`_visible_lines(...)` 改成 `enumerate(_note_lines(text), 1)`。圍欄與註解裡的範例會被印成 ⚠,只是提醒、不改 rc。探針 `t_zz_probe_hint_fence` 在 HEAD 綠、變異後紅。
引句:「for no, ln in _visible_lines(_note_lines(_plan_sources_uncomment(text))):」

最嚴重 severity:major;blocking 共 4 條
