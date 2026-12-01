---
type: issue
status: open
created: 2026-12-01
updated: 2026-12-01
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/open
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
---
# seat-check與lint-new放行的五條邊界小問題

## 症狀

實驗回饋小修第二批的代碼審第五輪,邊界、通才、資安三席各報了小問題,使用者裁「改文件就收」,程式的五條放行到這裡(席報告在 `governance/review-reports/code-實驗回饋小修第二批/r5-*-sonnet.md`):

- E1:seat-check 讀材料已先判一般檔,但席報告檔、派工單檔、`--ledger` 帳檔,以及 roster 讀派工快照,遇到沒有寫端的 FIFO 仍會卡住。
- E2:`_sc_changed_files` 解析 `git diff -z` 時用 `errors=replace` 解碼,非 UTF-8 檔名會被改寫成替換字元,下游拿改寫後的名字比對裁判檔會誤判。
- E3:派工單材料寫成 `.`、`/`、`./` 時,任何讀到的路徑都算涵蓋,`unreported` 恆空。
- G1:新增告警閘跳過工具副本時經 `_posix_norm`,它會 strip 檔名前後空白,`" scripts/lumos"` 這種檔名被當成工具副本跳過。
- S1:`--json` 與越界帳走 `_json_text_escaped`,只跳脫 `_PATH_SPECIAL_CATS`;文字出口的 `_kill_esc(hidden=True, wide=True)` 另外處理 U+FE0F、私用區(Co)等,兩邊範圍不同。

## 根因

各讀檔點、路徑正規化、JSON 跳脫各自有一份判斷,沒有統一的「安全讀檔」「保留原樣的路徑」與「跟文字出口同範圍的 JSON 跳脫」。

## 現在怎麼繞

正常使用不會碰到:報告與派工單都是一般檔、檔名是 UTF-8、材料寫具體路徑、檔名不帶前後空白。S1 的字元只影響人眼看 JSON,讀回值不失真。

## 什麼條件算修好

五條各有一支先紅後綠的測試:FIFO 報告檔 rc2 不卡、非 UTF-8 檔名照原位元組比對、材料 `.` 不算涵蓋或明確拒收、帶空白檔名不被當工具副本、JSON 與文字出口的跳脫範圍一致(或在 `_json_text_escaped` 說明裡寫明為何不同)。
