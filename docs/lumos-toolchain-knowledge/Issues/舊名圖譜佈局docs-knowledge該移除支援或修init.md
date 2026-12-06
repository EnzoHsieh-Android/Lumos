---
type: issue
status: resolved
created: 2026-12-04
updated: 2026-12-06
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/resolved
  - scope/platform
summary: |-
  FLAG:TECHNICAL
  PITFALL:(2026-12-06 已修,init/update/doctor 改走同一對資料夾名↔slug 轉換 [test:t_wire_suggestion_keeps_legacy_docs_knowledge_vault])圖譜放在舊名 docs/knowledge、沒有工具檔的專案,install、enforcement、bootstrap 提示教 lumos init --force,照做會另建 docs/<repo 目錄名>-knowledge,之後所有指令指向空的新圖譜、原筆記被遮住 [出處:2026-12-04 新專案接入修補代碼審第 4 輪正確性席] [根因:_vault_in 仍認 docs/knowledge;cmd_init 只在既有圖譜名以 -knowledge 結尾時沿用名稱,否則用 repo 目錄名另取;_project_wire_cmd 有圖譜但缺工具檔一律給 init --force] [repro:git repo 建 docs/knowledge/Systems/a.md、不放 scripts/lumos,跑 lumos enforcement 照它給的 lumos init --force 做,再跑 lumos doctor 看 vault 路徑、lumos show a]
---
# 舊名圖譜佈局docs-knowledge該移除支援或修init

## 症狀

專案的圖譜放在舊名 `docs/knowledge`、還沒有 vendored `scripts/lumos`。`lumos install` 結尾、`lumos enforcement`、`lumos bootstrap` 的中間態都提示跑 `lumos init --force`;照做之後 `docs/` 底下多出 `<repo 目錄名>-knowledge`,`lumos doctor` 指向這個空圖譜,`lumos show` 找不到原本的筆記(原筆記沒被刪,只是被遮住)。

## 根因

三處對不上:圖譜判定(`_vault_in`)還認 `docs/knowledge` 這個舊名;`cmd_init` 取名只在既有圖譜資料夾以 `-knowledge` 結尾時沿用,否則用 repo 目錄名另取;接上判準(`_project_wire_cmd`)對有圖譜但缺工具檔的專案一律給 `lumos init --force`。init 取名這一段是 [[Projects/bootstrap一鍵對稱_計劃]] 早就記下的殘留 F9(舊名與獨立圖譜佈局 slug 反推錯),新專案接入修補把更多人導到這條路上。

## 現在怎麼繞

照提示跑之前,先把 `docs/knowledge` 改名成 `docs/<專案名>-knowledge`(`<專案名>` 用 repo 目錄名)。目前常用目錄(harness、orca 往下 4 層)找不到還用舊名的專案。

## 什麼條件算修好

擇一:①移除 `docs/knowledge` 舊名支援(`_vault_in` 不再認它),並改掉所有引用與說明;②`cmd_init` 在既有圖譜是 `docs/knowledge` 時沿用它、不另建。兩者都要補一個「舊名佈局照提示跑之後不長第二個圖譜」的案例(照提示真跑一次)。

## 進度

- 2026-12-06 編排者裁定(無人值守授權):選方案②——`cmd_init` 在既有圖譜是舊名 `docs/knowledge` 時沿用它、不另建 `docs/<repo 目錄名>-knowledge`。理由:改動最小、不讓任何現有舊佈局專案壞掉;方案①會讓還在用舊名的專案直接失效,常用目錄找不到不等於世界上沒有。動手前查過 `lumos decisions`、`lumos search "docs/knowledge 舊名"`、`lumos search "淘汰 舊名 knowledge 佈局"`,沒有說要淘汰舊名的既有決策。
- 修法:同一根因有三個入口各自從資料夾名拼路徑(init 只沿用 `-knowledge` 結尾、update 與 doctor 的紀律區塊檢查去尾碼後把舊名算成 `knowledge`、再拼成 `docs/knowledge-knowledge`),統一成一對轉換 `_vault_rel`(slug→路徑)/`_slug_of_vault`(資料夾→slug),舊名對到空字串 slug。`cmd_init` 在既有圖譜(不是獨立圖譜 repo 根)上一律沿用它的 slug;`cmd_update`、doctor Check D、`_expected_claude_body`、`_scaffold_project` 都改走這一對。`_project_wire_cmd` 的提示不用改:舊名專案照它給的 `lumos init --force` 跑現在會接上原圖譜。`_vault_in` 判定不動,跟 init 的判定一致(兩邊都認舊名)。
- 驗證:`t_wire_suggestion_keeps_legacy_docs_knowledge_vault` 照 install 結尾提示與 enforcement 建議真跑 `init --force`,再跑 `update`、`doctor`、`show a`;對照組是沒有圖譜的新 repo(照舊用 repo 目錄名)與獨立圖譜 repo(照舊 slugify 目錄名)。六個變異(init 條件改回、拿掉獨立圖譜排除、兩個轉換函式各拿掉舊名分支、update 與 doctor 改回舊算法)各自翻紅。
- update 開頭那行原本印 `slug=<slug>`,舊名佈局會印成空的 `slug=`;改印圖譜路徑 `圖譜 docs/knowledge/`,所有佈局同一種寫法(代碼審 r1 正確性席;同一支測試多一條斷言)。
- 手建的 `docs/-knowledge` 去掉尾碼也是空字串,跟舊名撞在一起(init --force 會另建 docs/knowledge、紀律區塊指錯地方);`_slug_of_vault` 對它回 None,init 與 update 擋下 rc2 並教改名,doctor 紀律區塊檢查明講推不出(代碼審 r2 正確性席;`t_vault_slug_round_trip_rejects_bare_dash_knowledge`,含三種合法佈局轉過去再拼回來同一個資料夾)。
- 範圍外:獨立圖譜佈局(根目錄本身就是圖譜)的 reinject 路徑仍照 [[Projects/bootstrap一鍵對稱_計劃]] 殘留 F9 的另一半,這次不動。

PRIOR-ART: Cargo 改用 `.cargo/config.toml` 後仍讀舊的 `.cargo/config`,兩個都在時沿用舊檔、只發警告,不強迫搬家(Cargo Book〈Configuration〉、cargo config loader 原始碼);這裡照同一做法:認得舊名就沿用,不另建新名。
RETIRE-IF: 連續 6 個月 `lumos doctor` 與工具鏈接入回報都沒有任何專案的圖譜在 `docs/knowledge`(舊名零使用),就照方案①移除舊名支援,連同 `_vault_rel` 的空字串分支一起拿掉。
