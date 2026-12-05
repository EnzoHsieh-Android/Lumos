---
type: issue
status: open
created: 2026-12-06
updated: 2026-12-06
aliases: []
about_code:
  - mods/claude/lumos-ledger/hooks/register.ts
  - scripts/test_lumos.py
tags:
  - type/issue
  - status/open
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
  PITFALL:事件帳外掛(TypeScript)取 git 路徑的寫法在 CI 只靠讀原始碼的字面守衛 t_ledger_mod_git_paths_one_newline 守,改成 gitLine(r.stdout).trim()、replace 或 slice 這類寫法守衛照綠,目錄名結尾換行與空白又被吃掉 [出處:2026-12-06 代碼審 code-取git路徑只去一個換行 r5 世界席 F1、正確性席 F2(governance/review-reports/code-取git路徑只去一個換行/r5-intake.md),使用者裁先合併另開議題] [根因:CI 沒有 Claude、跑不了 claude plugin test,行為測試只在本機;字面比對換個寫法就繞過] [repro:把 register.ts 的 top 改成 gitLine(r.stdout).trim(),跑 python3.14 scripts/test_lumos.py -k ledger_mod_git_paths 照綠]
  REVISIT:2027-01-31 讓 CI 用 node 直接跑外掛 gitLine 與 resolve 的實際行為(假 io.run 回目錄名以換行或空白結尾的輸出),取代字面比對;順手修下方兩條 minor
---
# CI跑不了外掛測試外掛寫法只靠字面守衛

## 症狀

[[Issues/取git路徑去尾寫法剩餘不一致]] 把事件帳外掛(mods/claude/lumos-ledger 的 register.ts)取 git 路徑改成分兩次問、各只去一個 LF(gitLine),外掛自己的測試(claude plugin test)有目錄名以換行或空白結尾的行為案例,本機 32 條綠。但 CI 沒有 Claude、跑不了外掛測試,CI 上只剩 test_lumos.py 的 t_ledger_mod_git_paths_one_newline 讀原始碼比字面:它認 `.stdout.trim(` 與一次問兩個旗標,換成 `gitLine(r.stdout).trim()`、`r.stdout.replace(/\s+$/, '')`、`c.stdout.slice(0, -1)`、或先把參數清單存進變數再問兩個旗標,都照綠(代碼審 r5 世界席 F1、正確性席 F2 重現,見 governance/review-reports/code-取git路徑只去一個換行/r5-intake.md 與 r5-repro.txt)。

## 根因

守衛靠字面判斷寫法的意思,同類寫法第二次被打穿(r4 是 Python 守衛的來源字面、r5 是外掛形狀字面);行為測試只在本機跑,CI 沒有不靠字面的看門。

## 現在怎麼繞

改 register.ts 取根那段時,本機跑 claude plugin test mods/claude/lumos-ledger(行為案例會紅)。

## 什麼條件算修好

CI 用 node 直接跑外掛 gitLine 與 resolve 的實際行為(node 24 可直接載入 TypeScript 去型別;假 io.run 照真 git 回「路徑原樣加一個 LF」,目錄名以換行、兩個換行、空白、空白加換行結尾),上面四種改壞都要紅;做到後字面形狀守衛可以拿掉或留作補充。

另外兩條代碼審 r5 抓到、還沒修的 minor(出處同上 r5-intake.md):

- 結構守衛 _gp_flag_call 收窄成只認旗標在命令參數清單、元組、星號字面裡之後,用清單相加組出的命令(['git', 'rev-parse'] + ['--show-toplevel'])修前點得到、修後漏掉(r5 世界席 F2、正確性席 F1)。修法:旗標判定也走清單相加的兩邊,仍不鑽巢狀呼叫,補一個點到案例。
- [[Issues/取git路徑去尾寫法剩餘不一致]]〈進度〉代碼審 r4 補那條寫「全 repo 各語言只剩這處、已改」,下一條自己列了 shell 掛鉤、情境探針、危險指令確認掛鉤三批沒改的(r5 正確性席 F3)。修法:改成「Python 與 TypeScript 端只剩外掛這處、已改;其餘見下條」。
