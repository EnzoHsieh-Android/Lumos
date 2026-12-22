severity: major

審查範圍是文件包 r1-pack-docs.patch,對照真檔 `scripts/hooks/pre-push`、`scripts/lumos` 和 `scripts/test_lumos.py`。我實跑了幾項:
- `lumos hook-api` 印 `LUMOS-HOOK-API: 1`、回 0,在 `/` 底下也一樣。
- 對受影響的筆記和計劃跑 `lint`,都是 0 錯誤(`Systems/pitfalls-code-loop` 有 1 條早於這次改動的 `[until:]` 過期警告,與這次 diff 無關)。
- 對四份計劃跑 `spec-trace`。其中 `推送前一次列出全部擋下原因_計劃` 有 6 條懸空,都綁 `t_push_preview_*`,早在這次 diff 之前就懸空。
- 拿 `push-summary` 餵四欄與三欄檔,輸出和文件寫的相符。

**1. 回退第一步照做會讓 CI 變紅(`Projects/拆掉推送掛鉤配舊版lumos的相容_計劃` 的〈回退〉節)**
severity: major
blocking: 是
依據: repro: 在 `git clone --shared` 出來的暫存庫裡,把 `scripts/hooks/pre-push` 換成 `HEAD~1` 的版本,lumos 與 `scripts/test_lumos.py` 都不動,跑下面兩條。
```
python3.14 scripts/test_lumos.py -k t_prepush_no_lumos_probes
  → ✗ FAILED t_prepush_no_lumos_probes(6 條斷言)   4 passed, 6 failed
python3.14 scripts/test_lumos.py -k t_prepush_hook_api_mismatch_blocks
  → ✗ FAILED t_prepush_hook_api_mismatch_blocks(8 條斷言)   3 passed, 8 failed
```
file: `docs/lumos-toolchain-knowledge/Projects/拆掉推送掛鉤配舊版lumos的相容_計劃.md`〈回退〉
引句:「第一步只退掛鉤(`scripts/hooks/pre-push` 回到改動前,lumos 與測試不動):推這個分支時主目錄的新掛鉤握手,工作樹的 lumos 還是新的,過得去」
- 照這句做:第一步只 revert 掛鉤,測試總檔還是新的。
- 撞牆點:新增的守衛測試斷言的是新掛鉤的行為,老掛鉤一換就整批變紅。每次都紅的有 `t_prepush_no_lumos_probes`、`t_prepush_hook_api_mismatch_blocks`、`t_prepush_summary_lists_every_gate`、`t_prepush_hook_api_flags_pinned`。所以第一步那個 PR 在 CI 全套(PR 事件一律全套)必紅。
- 計劃把測試放到第二步才退,順序等於不可行。測試與掛鉤必須同一步退,而這與計劃「先退掛鉤、再退 lumos」的拆法衝突。〈回退〉要改寫。

**2. 留痕驗過審查的 S11:計劃寫「改綁」,diff 卻是「作廢」**
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/留痕驗過審查_計劃.md` 的 S11 與計劃〈範圍〉8
引句:「[[Projects/留痕驗過審查_計劃]] 的 S11 改綁 `t_push_summary_cl_kind_sentence`」
- 照計劃〈範圍〉8 的清單,S11 應改綁新測試。
- 但 diff 對 S11 的處理是:
  > 引句:「[S11] [status:superseded] [被取代:[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]] 當 pre-push 的原因句與 lumos 的種類比對時」
  標了作廢,綁定改成 `[manual:已撤除…]`。
- 計劃〈實作紀錄〉「作廢的條款(S42、S8、舊計劃 S7)」也漏列 S11,〈範圍〉8 的「三份改綁測試」與實際對不上。

**3. `秘密掃描與套件弱點接進推送前_計劃` 的 S43 條款文字講的是已不存在的東西**
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/秘密掃描與套件弱點接進推送前_計劃.md` S43
引句:「[S43] [scope:2] [keeps] 當加了這道閘之後,代碼審檢查產生的擋下種類與掛鉤的原因對照表 應 照舊對得上。 [test:t_push_summary_cl_kind_sentence]」
- 條款本文仍寫「掛鉤的原因對照表」,但掛鉤已沒有這張表。綁定的新測試測的是 lumos 的 `_CL_KIND_SAY` 翻譯。
- 補在句尾的括號雖說明了改綁,條款主句本身沒改。三個月後的人讀主句,會去掛鉤找一張不存在的表。

**4. 舊計劃裡殘留講舊機制的句子沒標作廢**
severity: minor
blocking: 否
依據: grep 指令 `grep -nE "簡版彙總|pp_cl_reason|_PPC_KIND" docs/lumos-toolchain-knowledge/Projects/*.md`,命中下列未改動的行。
file: `docs/lumos-toolchain-knowledge/Projects/推送前一次列出全部擋下原因_計劃.md:52,148,164`
引句:「`push-summary` 回非零或不存在(舊版 lumos)時,掛鉤自己用 `while IFS=$'\t' read -r` 逐行印一份簡版彙總」
- 這份計劃只在〈做法〉5 的句子正本、〈做法〉6 與 S7 標了作廢,同一份的〈做法〉3(第 52 行)、第 148、164 行仍斷言簡版彙總與探測存在。
- 另外在 `Android端到端驗收_計劃.md:138`、`留痕驗過審查_計劃.md:84`、`秘密掃描…_計劃.md:441`、`安全主張驗收閘_計劃.md:595,599,955` 的〈檔案/文件同步〉清單裡,還有「補 `pp_cl_reason`、`_PPC_KIND_SENTENCES`」的指示。
- 照這些清單做:`pp_cl_reason` 已刪,新增擋下種類時會去補一張不存在的表。
- 其中 `安全主張驗收閘_計劃.md:599` 與 `:955` 的「先改計劃那一行再改掛鉤與常數」雖有 2026-12-20 的補註,`Android端到端驗收_計劃.md:138` 沒有補註。

**5. 兩處文字與實際行為有落差**
severity: minor
blocking: 否
(a)
依據: file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:60` 對照 `scripts/hooks/pre-push:408`
引句:「這個工作樹的 lumos 太舊或跑不起來就整次擋下,講明要合上最新主線或跑 `lumos update`」
- 真檔的「跑不起來」那一支(rc 不是 0 也不是 2)只印「先單獨跑 python3 scripts/lumos hook-api 看錯誤」,沒講合主線或 `lumos update`。講合主線的只有「版本對不上」那一支。
(b)
依據: file: `scripts/lumos` 的 `HELP_WHEN["push-summary"]` 對照 hook 判斷點條件 `[[ "$_PP_BLOCKED" -eq 1 || "$_PP_NREFS" -gt 0 ]]`
引句:「推送前掛鉤在全套測試之前叫:有擋下時印這次推送全部擋下原因的彙總」
- 「全套測試之前叫」不完整:沒擋下而且沒有非刪除推送行時(只推刪除)不叫。
- 計劃〈實作紀錄〉又寫「`HELP_WHEN` 裡 push-summary 那句照〈範圍〉7 留著」,但 diff 其實改過這句,兩邊對不上。

**6. 日期與用詞不一致**
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md` 的 spec-gate KEY 行
引句:「一律另帶 `--push-remote <遠端> --pushed-ref <ref>`(2026-12-21 起不再判 lumos 認不認得」
- 同一份 diff 裡其他處都寫 2026-12-20(同篇 `updated: 2026-12-20`)。
- 同篇第 589 行的閘清單仍叫「雙向門放行」,`_PUSH_GATES` 和 06 手冊已叫「規格閘」。
- `scripts/lumos` 的 `_PUSH_SUMMARY_ANCHOR_NOTE` 字串同樣寫「雙向門放行」,術語沒收斂。

**7. `commands/08-自動跑的.md` 的 pre-push 列沒補握手**
severity: minor
blocking: 否
依據: file: `skills/lumos-project-notes/commands/08-自動跑的.md:7`
引句:「`git push` 前(pre-push) | `lumos anchor verify`、測試」
- 這一列列舉掛鉤自動做的事,沒有「一開始先 `lumos hook-api` 握手、不夠新整次擋下」。計劃〈範圍〉8 只要求改 06,所以不算違反計劃,但看 08 的人不會知道推送可能被「版本對不上」擋下。

**固定席節點與「這次新增的殘留」段**
- 派工詞說這次鏡頭超時、沒附固定席節點,也沒有殘留段,所以這兩項我沒有可逐條判的內容,沒憑空補答。
- 我另外確認:被作廢條款、決策的 `[被取代:]` 都寫齊。`[test:]` 指到的測試都存在於 `scripts/test_lumos.py`。`[test-gone:]` 指的 5 支舊測試(`t_prepush_cl_reason_table_matches_lumos`、`t_prepush_cl_reason_sentences_match_plan`、`t_prepush_plain_summary_anchor_note`、`t_prepush_secret_scan_old_lumos`、`t_prepush_feature_branch_old_lumos`)都已刪。
- 新增的守衛測試(`t_push_gates_table_matches_hook`、`t_cl_kind_say_covers_reason_kinds`、`t_prepush_hook_api_flags_pinned`、`t_hook_fakes_answer_hook_api`)各自帶變異前置,不是把實作重寫一遍,對得上 S8–S11 想守的事。
- 以 `grep` 掃 skills、ARCHITECTURE.md、README.md、CHANGELOG.md、`.github`、Systems/*.md,沒有再出現 `pp_plain_summary`、`pp_cl_reason`、`--keep-going` 或 `--security-only` 探測、secret-scan/contract-diff 註冊字樣探測的現行說法。

暫存清理:我開的 `/tmp/lumos-seat-work/code-拆掉推送掛鉤配舊版lumos的相容/整合-sonnet` 與兩份自己測試留下的 `gctl-run-*` 已用字面路徑刪除。

總結 max severity: major(僅 #1〈回退〉節的順序不可行,其餘皆 minor)
