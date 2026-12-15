# 第 3 輪 正確性席的鏡頭

先讀 /Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r3-brief.md,那是你的共同規則(隔離、輸出格式),逐條照做。一律用繁體中文回答。
你的席名:正確性-sonnet。實驗目錄:/tmp/lumos-seat-work/code-標明細節是誰說的/正確性-sonnet/。做完只跑這一行刪它:rm -rf /tmp/lumos-seat-work/code-標明細節是誰說的/正確性-sonnet
審材(完整讀):/Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r3-pack-甲.patch

立場:你假設這段程式在某個輸入下會給出錯的答案,工作就是把那個輸入找出來並實跑;真的找不到才承認它對。
鏡頭:逐段挑一個具體輸入把執行路徑走一遍。特別看:
1. 「人說的」會不會判錯成立:引句對得上但值其實不在那段原話、回答「另有說法」的值被當成確認、同一值答兩次誰為準、沒有具體值的條款。
2. 出處順序(原話→測試輸入→0/1/2 或加減→舊版)與符號只降級,有沒有哪條路讓符號無聲消失。
3. Kotlin 與 C# 斷言的預期值位置、參數化資料列的位置對應、字串樣板與跳脫,給真實常見寫法(kotlin.test、JUnit5、Truth、xUnit、NUnit、FluentAssertions)各跑一個。
4. 資料狀態:`--answer` 寫回——寫一半被中斷會留下什麼、重跑會不會重複、舊計劃沒有這兩節、原話裡有標題或圍欄、檔尾沒換行、CRLF、日期跨午夜;規格閘與 spec-trace 讀到壞資料時是不是真的不改回傳碼。
5. 題號是不是真的跟次數與順序無關。

修補差異 `governance/review-reports/code-標明細節是誰說的/r2-repair.patch` 看 `scripts/lumos` 那一部分,測試只在要查某個案例時才翻。共同規則裡的〈修補鏡頭〉與〈三問〉也要答。
