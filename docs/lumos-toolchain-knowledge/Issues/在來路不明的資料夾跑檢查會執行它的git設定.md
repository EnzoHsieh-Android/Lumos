---
type: issue
status: open
created: 2026-12-26
updated: 2026-12-26
aliases: []
about_code: []
tags:
  - type/issue
  - status/open
  - priority/P2
  - scope/platform
summary: |-
  FLAG:TECHNICAL
  PITFALL:在別人整包交來、連 git 資料夾一起給的目錄裡手動跑 lumos 檢查,git 會執行那個目錄設定裡寫的指令 [出處:2026-12-26 開新專案代碼審第 6、7 輪] [根因:git 本來就照目錄自己的設定做事,官方說明寫明這樣用不安全;主程式只在少數幾處關掉] [觸發:目錄的 git 資料夾來自不信任的人(解壓縮、整包複製),不是自己 clone 的] [不適用:自己用 git clone 拿到的專案,設定與掛鉤不會跟著複製過來;測試抓到真 bug 時別改預期值] [修法:先照官方建議複製一份乾淨的再看] [repro:完整重現在使用者本機的待推帳本資料夾,不公開]
related:
  - "[[Projects/開新專案一次帶齊檢查_計劃]]"
  - "[[Systems/hook信任邊界]]"
---
# 在來路不明的資料夾跑檢查會執行它的git設定

> 白話:一個資料夾的 git 設定裡,有些項目的值就是「要執行的程式」。別人把整個資料夾(含 git 設定)壓縮給你,你在裡面跑檢查,git 就會照他的設定執行。**所以不要直接掃來路不明的資料夾。**

## 症狀

沒有畫面上的異狀,檢查照常跑完,但對方設定的程式已經用你的身分執行過了。

影響:對方可以用你的權限做任何你能做的事。

會走到的有幾類:看工作目錄改了什麼、讀提交紀錄與內容差異、進到子模組、向遠端補抓物件、git 掛鉤。專案自己宣告的命令(靜態檢查、合約測試)本來就是執行專案的東西,不算 git 的問題。這是公開倉庫,逐個執行點的清單與重現方法不寫在這裡,完整的在使用者本機的待推帳本資料夾(2026-12-26 那一份)。

開場與改檔時自動跑的掛鉤另有一套保護([[Systems/hook信任邊界]])。專案檢查總表那一段自己只問現在的提交編號,有測試照名單守著([[Systems/專案檢查總表]]);這只代表那一段,印總表的指令與初始化的其他部分沒有這個保證,不代表在來路不明的資料夾裡跑它就安全。

## 根因

git 的設計就是照專案自己的設定做事。官方說明(`git help git` 的 SECURITY 一節,https://git-scm.com/docs/git )的原話:

- 「it is not safe to run Git commands in a .git directory (or the working tree that surrounds it) when that .git directory itself comes from an untrusted source. The commands in its config and hooks are executed in the usual way.」

git 沒有一個開關可以整個不讀專案自己的設定。lumos 有上百處叫 git,還會叫別的工具再叫 git。

第 6 輪試過逐處補:在主程式入口關掉幾個設定、換掉看工作目錄的寫法。第 7 輪查到仍漏一處,而且弄壞了兩件原本好的事:專案測試裡一般的差異指令直接當掉;看工作目錄有沒有改動時,看不到子模組、符號連結與執行權限的改動。所以整塊退回,拆出來另外處理。兩件都留了守門測試:t_project_tests_can_use_plain_git_diff、t_clean_worktree_sees_every_kind_of_change。

## 現在怎麼繞

- **不要直接掃來路不明的資料夾。**
- 官方建議先複製一份乾淨的再看,原話:「If you have an untrusted .git directory, you should first clone it with git clone --no-local to obtain a clean copy.」同一段也說這樣仍有風險,最穩的是用沒有權限的帳號處理。
- 只想看程式碼,把 git 資料夾刪掉再看。

## 什麼條件算修好

選定一個整體做法,不再逐處補。候選(還沒選,由人決定):

1. 檢查指令遇到不是自己信任的資料夾就停下,請人先照官方建議複製一份。
2. 提供一個指令替人做「複製一份乾淨的再掃」。

而且要符合:本機那份清單列的每一類各有一支先紅的測試;兩支守門測試照樣綠;一般專案(有設內容過濾器、有子模組)的檢查結果跟現在一樣。
