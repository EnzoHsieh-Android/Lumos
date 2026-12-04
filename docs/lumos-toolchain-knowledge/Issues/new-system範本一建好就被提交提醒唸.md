---
type: issue
status: done
created: 2026-12-04
updated: 2026-12-04
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/done
  - scope/node-content
summary: |-
  FLAG:TECHNICAL
  PITFALL:照擋下訊息用 lumos new system 建的節點,提交時立刻被唸 RULE 缺 since/retire 與「多管了某檔但正文沒提到」 [出處:2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T5] [根因:提交時的 _ns_tag_hints_collect 與 _ns_rule_hints 少了 lint 那條路有的「冒號後空的就不查」;cmd_new 帶 --code 時不把檔名寫進正文,_nodehome 對剛建的節點不豁免] [repro:新專案 lumos new system X --code gradlew --responsibility …,git add 後 git commit] [修法:2026-12-04 提交時空 RULE: 不唸、剛建的節點不唸正文沒提到,見 Systems/筆記內容閘 與 Systems/每支檔有家] [test:t_newsys_template_placeholder_rule_not_hinted_at_commit]
---
# new-system範本一建好就被提交提醒唸

## 症狀

新建兩篇 Systems 後提交,提醒「RULE: 缺 [since:…]、[retire:…]」與「多管了 gradlew 但正文沒提到」。範本留空的 `RULE:` 行用 `lumos lint` 查不會唸,提交時才唸。

## 根因

- `lumos lint` 走 `context_marker_warnings`,會跳過冒號後是空的佔位行;提交時走 `_ns_tag_hints_collect`/`_ns_rule_hints`,沒跳過,兩條路判法不一致。
- `cmd_new` 帶 `--code` 只寫 `about_code`,正文只有標題;「每支檔有家」對 status 是 doing 的節點要求正文提到檔名。

## 現在怎麼繞

建完先把正文補上檔名、把空的 RULE 行刪掉或填齊再提交。

## 什麼條件算修好

範本產出、還沒填的佔位行在提交時不唸;`new system --code` 產出的正文已提到管的檔,或剛建的節點不唸「正文沒提到」。兩項各一支測試從 new system 跑到提交提醒。

## 修法(2026-12-04)

- `_ns_tag_hints_collect` 跳過冒號後空的 `RULE:` 行(跟 lint 那條路同一判法);填了內容但缺鍵的照唸。測試:`t_newsys_template_placeholder_rule_not_hinted_at_commit`。
- `_nodehome_evaluate` 的 [S15] 提醒跳過這次才新建、而且還是範本空殼的節點(起點那一側沒有它,且 `_nodehome_is_skeleton`:正文只有標題、摘要只有空前綴);新節點寫了正文就照查,舊節點多掛一支沒提到照唸,健檢舊帳段照列。選這條、不選讓 `new system --code` 把檔名寫進正文:自動寫出的路徑會讓那篇直接變成「確認過的家」,繞過 [S2] 的設計。測試:`t_newsys_code_not_hinted_unmentioned_at_commit`;空殼判法的「冒號後空的前綴」跟 lint 那條路同一判法(`SYMBOL_RE` 認得的前綴、冒號後 strip 為空;不認得的前綴如 `TODO:` 不算佔位行)。豁免的兩個條件各自由 `t_newsys_skeleton_exemption_only_new_and_empty` 守(舊的空殼節點多掛檔照唸、新節點摘要有字照唸)。
