# 合併指令 代碼審 第 1 輪 收貨紀錄

七席報告都交齊才存檔(從逐字稿取;只把最後一行的整體嚴重度搬到第一行,工具要這個格式,其餘一字未改)。七席實際型號都是 claude-sonnet-5-6。引句全部對得上凍結版。收貨時工作區沒有被席位動過,席位的臨時目錄都已自己刪掉。
代號:正確性 c1–c4、邊界 b1–b3、整合 i1–i4、資源 r1–r2、通才 e1–e7、架構對齊 a1–a3、資安 s1,順序照各份報告。共 24 條,全部折入。

## 根因分組與處理

- 流程檔文字區塊的縮排算錯(b1、e1 重大;c4):空行開頭時後面的關卡整批沒讀到還照樣合。縮排改看第一行有字的,`- run: |` 從 run 那一欄算;最外層認不得的行與整段空白的步驟改成判不出。測試 t_merge_pr_blank_lines_hide_nothing 拿真的流程檔每一段輪流插空行。
- 從帶著 GIT_DIR 的環境叫,git 指令打到使用者的專案(c2、s1 重大):開頭清掉那組變數(沿用主程式的 _git_foreign_env)。試過再加一道「造好複本後確認 git 真的在動它」,但造複本那一步自己就會先動到使用者的專案,擋得太晚,拿掉。測試 t_merge_pr_foreign_git_env 用真的附加工作樹加 git 捷徑。
- 合併送出後講錯結果(c1、b2、r1、e4 重大;e3):送出之後講結果改成換出口、都不行也不改結論,離開碼不再變 120;「可能是逾時」的錯誤不算明講拒絕。測試 t_merge_pr_output_gone 與 t_merge_pr_undecided_never_merges ㉓b。
- 步驟讀 GitHub 自帶變數拿到空的(i1 重大;c3、e5):常用的照線上的值給,沒給的在跑任何檢查之前就判不出。測試 t_merge_pr_github_variables。
- 被叫停時的收尾(r2、e6、a1):收步驟那一小段不可打斷、另開程序群組的子孫一起收、第二次照系統預設結束並先講明、nohup 起的不接斷線信號。測試 t_merge_pr_stopped_twice。r2 要的「第二次也清乾淨」沒照做:照本專案中斷處理兩段式的規矩,第二次是逃生口,暫存留到下次用時清。
- 主線紅不紅另有一套分法(a2):改用主程式的綠、紅兩張表,其他講「沒有定論」。
- 防中斷那一小段(a3):主程式那支只在它自己的工作樹模式有作用,而且遮罩會被步驟繼承,要另外解除;不換,理由寫進函式說明。設計審收貨紀錄寫「沒找到現成解法」是錯的,那份已記帳不改,在這裡更正。
- 衝突的中文檔名印成數字碼(b3):加上不跳脫的參數。測試 t_merge_pr_refuses_unready_request ⑭c。
- 說明與紀錄(i2、i4、e7):新外部工具要改哪裡寫全、三次重跑補進結果檔、沒驗到的事加回頭日期。
- 簽章(i3、e2):修完才簽,這一版修正提交帶著簽章。代簽,待主人複核。

## 重現

七席都附了當場跑的輸出;同一件事有兩席以上各自跑到的:空行(b1、e1)、GIT_DIR(c2、s1)、畫面斷掉(c1、b2、r1、e4)、自帶變數(i1、c3、e5)。修之前先寫的五支測試在舊程式上全紅,症狀跟報告一致。

## 證據包與固定席

證據包 9 筆與 pitfalls 4 條,各席逐條判過:開檔都在 with 裡、沒有事件迴圈與熱路徑、並行題在這個專案範圍外。固定席筆記各席判不影響,只有簽章那篇有牽動(i3、e2)。派工詞附了圖譜段,沒有「這次新增的殘留」。

## 先查世界

- PRIOR-ART: 文字區塊縮排照官方規格(YAML 1.2.2 第 8.1.1.1 節:縮排等於第一行有字的開頭空格數,https://yaml.org/spec/1.2.2/#8111-block-indentation-indicator)。採用。零依賴,不引入完整讀法。
- PRIOR-ART: git 官方掛鉤文件要碰別的專案前先清掉 `git rev-parse --local-env-vars` 列的變數(https://git-scm.com/docs/githooks)。採用,主程式已有同一套。
- PRIOR-ART: 畫面斷掉時把標準輸出接到空的地方,免得結束時再寫一次失敗(https://docs.python.org/3/library/signal.html#note-on-sigpipe;https://adamj.eu/tech/2025/07/20/python-fix-brokenpipeerror/)。採用做法,離開碼不照它改成 1,因為合併已經成立。
- PRIOR-ART: GitHub 變數的意思照官方表,BASE_REF 與 HEAD_REF 只有合併請求才有(https://docs.github.com/en/actions/reference/workflows-and-actions/variables)。採用。
- 查「GitHub 說可能逾時的時候合併有沒有成立」:查了 GitHub 社群討論與 gh 的問題單(https://github.com/orgs/community/discussions/24631),沒有人講明;不確定就當不知道。
