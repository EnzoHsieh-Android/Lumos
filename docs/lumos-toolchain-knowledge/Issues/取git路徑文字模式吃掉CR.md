---
type: issue
status: open
created: 2026-12-06
updated: 2026-12-06
aliases: []
about_code:
  - scripts/lumos
  - scripts/hooks/claude/lumos-entry-hook.py
tags:
  - type/issue
  - status/open
  - scope/platform
summary: |-
  FLAG:TECHNICAL
  PITFALL:目錄名含 CR(\r)的 repo 裡,取 git 路徑仍算出不存在的路徑:子程序用文字模式(text=True)讀輸出時,Python 的萬用換行把 \r\n 與單獨的 \r 都轉成 \n,只去一個換行之後目錄名結尾的 \r 已經不見 [出處:2026-12-06 代碼審 code-取git路徑只去一個換行 r1 正確性席 F1,放行延後] [根因:取 git 路徑的子程序呼叫用文字模式,解碼層先改了字,跟去尾寫法無關] [repro:建目錄名 cr 加一個 \r 的 git repo,在子目錄載入 lumos-entry-hook.py 呼叫 _repo_root,得到少了 \r 的不存在路徑] [影響:掛鉤與 scripts/lumos 取根靜默失敗,同取git路徑去尾那族]
  REVISIT:2027-03-31 決定要不要把取 git 路徑的子程序改成位元組讀取再 os.fsdecode(或 newline 參數),或確認目錄名含 CR 不支援並在文件寫明
---
# 取git路徑文字模式吃掉CR

## 症狀

[[Issues/取git路徑去尾寫法剩餘不一致]] 把取 git 路徑統一成只去 git 加的那一個換行之後,目錄名以換行或空白結尾的 repo 都算得對;但目錄名含 CR(`\r`)時仍算錯。實測目錄名 cr 加一個 CR:git 印出的位元組是路徑加 CR 加換行,文字模式讀進來只剩路徑加一個換行,去尾後少了那個 CR,開場提醒等掛鉤拿到不存在的根、靜默略過。

## 根因

子程序用文字模式(text=True)讀 git 輸出。Python 文字模式的萬用換行會把 CR LF 與單獨的 CR 都轉成 LF,字在解碼這一層就被改掉了,後面怎麼去尾都救不回。scripts/lumos 的取 git 呼叫(例如 _lens_git)也用文字模式,同一族。

## 現在怎麼繞

目錄名不要含 CR。一般專案不受影響。

## 什麼條件算修好

取 git 路徑的子程序改成位元組讀取再解碼(或關掉萬用換行),掛鉤與 scripts/lumos 兩邊一起改;補一個目錄名以 CR 結尾的行為案例,改回文字模式會翻紅。或者人裁定不支援目錄名含 CR,在文件寫明並關掉這篇。
