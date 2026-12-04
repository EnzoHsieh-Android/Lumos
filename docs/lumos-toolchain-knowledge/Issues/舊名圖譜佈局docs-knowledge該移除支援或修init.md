---
type: issue
status: open
created: 2026-12-04
updated: 2026-12-04
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/open
  - scope/platform
summary: |-
  FLAG:TECHNICAL
  PITFALL:圖譜放在舊名 docs/knowledge、沒有工具檔的專案,install、enforcement、bootstrap 提示教 lumos init --force,照做會另建 docs/<repo 目錄名>-knowledge,之後所有指令指向空的新圖譜、原筆記被遮住 [出處:2026-12-04 新專案接入修補代碼審第 4 輪正確性席] [根因:_vault_in 仍認 docs/knowledge;cmd_init 只在既有圖譜名以 -knowledge 結尾時沿用名稱,否則用 repo 目錄名另取;_project_wire_cmd 有圖譜但缺工具檔一律給 init --force] [repro:git repo 建 docs/knowledge/Systems/a.md、不放 scripts/lumos,跑 lumos enforcement 照它給的 lumos init --force 做,再跑 lumos doctor 看 vault 路徑、lumos show a]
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
