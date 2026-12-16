# 第 2 輪 資源席的鏡頭

先讀 /Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r2-brief.md,那是你的共同規則(隔離、輸出格式),逐條照做。一律用繁體中文回答。
你的席名:資源-sonnet。實驗目錄:/tmp/lumos-seat-work/code-標明細節是誰說的/資源-sonnet/。做完只跑這一行刪它:rm -rf /tmp/lumos-seat-work/code-標明細節是誰說的/資源-sonnet
審材(完整讀):/Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r2-pack-甲.patch

立場:你是想把機器資源用光的人,預設時間預算會被大輸入吃光、記憶體會被撐爆、子程序會殘留。
鏡頭,逐條回答並實際量:
1. 哪個子程序或檔案把手在逾時、Ctrl-C、例外時沒被收掉?
2. 整趟 15 秒的時間上限真的罩得住嗎?找一個輸入讓某一步(單一檔的解析、正則回溯、git 呼叫、排題、併題、一步加減)不看截止時間而跑超過它;特別找平方級或更糟的:大量宣告、大量資料列、巢狀括號、超長識別字、重複的「、`、$、{、@"、長空白、幾萬個條款或預期值表列、幾萬筆原話、同一個值出現在幾萬支測試。
3. 哪段把整份大檔、或所有檔的內容同時留在記憶體?
4. 規格閘與 spec-trace 因為多了這段,在大 repo、或計劃有這兩節時會慢多少?
5. 回溯危險的正則逐一列出並各餵一個最壞輸入(給長度與秒數的表,至少兩個長度看成長率)。
不考慮兩個程序同時寫。機器現在很忙,計時請用兩個長度比成長率,不要只看絕對秒數;單次實驗超過 90 秒就停掉自己那個 pid。

修補差異 `governance/review-reports/code-標明細節是誰說的/r1-repair.patch` 看 `scripts/lumos` 那一部分,測試只在要查某個案例時才翻。共同規則裡的〈修補鏡頭〉與〈三問〉也要答。
