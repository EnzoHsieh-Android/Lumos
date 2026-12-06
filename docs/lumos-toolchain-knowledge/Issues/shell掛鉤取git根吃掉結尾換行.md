---
type: issue
status: open
created: 2026-12-06
updated: 2026-12-06
aliases: []
about_code:
  - scripts/hooks/pre-push
  - scripts/hooks/pre-commit
  - scripts/hooks/post-commit
  - slim/hooks/pre-commit
  - slim/hooks/post-commit
  - scripts/fetch-notesmd.sh
  - scripts/graph-rename.sh
tags:
  - type/issue
  - status/open
  - scope/platform
summary: |-
  FLAG:TECHNICAL
  PITFALL:目錄名以換行結尾的 repo 裡,shell 掛鉤與腳本取 git 根算出不存在的路徑:pre-push、pre-commit、post-commit(含 slim 精簡版的 pre-commit、post-commit)cd 失敗後走 exit 0,推送前閘與提交前檢查照樣放行(stderr 會印 cd 失敗);fetch-notesmd.sh、graph-rename.sh 取根後退回 pwd [出處:2026-12-06 代碼審 code-取git路徑只去一個換行 r2 正確性席 F2,放行延後] [根因:shell 的命令替換照 POSIX 會吃掉輸出所有結尾換行,目錄名自己的換行一起被吃] [repro:建目錄名 sh 加一個換行的 git repo,在子目錄用 bash 跑掛鉤開頭的取根兩行,cd 報找不到目錄、走不到後面的閘] [影響:只在目錄名以換行結尾時;一般專案不受影響]
  REVISIT:2027-03-31 決定要不要把 shell 掛鉤取根改成命令替換後面加哨兵字再去掉($(git rev-parse --show-toplevel; printf x) 再 ${v%x} 去哨兵、再去一個換行),或人裁不支援目錄名以換行結尾並在文件寫明
---
# shell掛鉤取git根吃掉結尾換行

## 症狀

[[Issues/取git路徑去尾寫法剩餘不一致]] 把 Python 端取 git 路徑統一成只去 git 加的那一個換行,但 shell 端用命令替換取根:scripts/hooks/ 的 pre-push、pre-commit、post-commit 與 slim/hooks/ 的 pre-commit、post-commit 取根後 cd 進去,cd 失敗就 exit 0;scripts/fetch-notesmd.sh、scripts/graph-rename.sh 取根失敗時退回 pwd。目錄名以換行結尾的 repo 裡,取到的根少了結尾換行、不存在:掛鉤 cd 失敗(stderr 印 cd 錯誤),閘照樣放行;兩支腳本取到不存在的根(git 成功,不會退回 pwd)。

## 根因

POSIX 規定命令替換要刪掉輸出所有結尾換行,目錄名自己的換行也一起被刪。這是 shell 本身的行為,跟 Python 端那族去尾寫法是不同的根因。

## 現在怎麼繞

目錄名不要以換行結尾。一般專案不受影響。

## 什麼條件算修好

shell 掛鉤取根改用哨兵寫法(命令替換裡最後多印一個字,出來後先去哨兵、再去 git 加的那一個換行),上面列的七支(五支掛鉤、兩支腳本)一起改;補一個目錄名以換行結尾的行為案例,改回原寫法會翻紅。或者人裁定不支援目錄名以換行結尾,在文件寫明並關掉這篇。依據:bash 維護者說明命令替換刪結尾換行是 Bourne shell 以來與 POSIX 規定的行為,通行繞法是哨兵字(https://lists.gnu.org/archive/html/bug-bash/2021-01/msg00273.html)。
