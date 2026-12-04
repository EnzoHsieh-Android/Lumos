# code-新專案接入修補 r2 收貨紀錄補充

r2-intake.md 已入帳(指紋鎖定),這份補上〈先查世界〉漏寫的方向判斷,不改原檔。

G1(接上判準與提示)在第 1 輪(boundary)與第 2 輪都有,而且第 2 輪那組有 major(邊1),照手冊要查方向:

方向:對 — 「提示依專案狀態給唯一一句、照做要真的解決」是 CLI 指引的一致做法(PatternFly CLI 手冊、Consist CLI 錯誤樣式都要求只在復原方法明確時給一句可照做的提示);本輪的打穿點是判準漏了兩種狀態(獨立圖譜 repo)與同一判準的第三個出口(bootstrap),不是形狀錯,修法仍是把狀態判準收在同一支函式、所有出口共用,並用「照提示真跑一次」的測試釘住。來源:https://www.patternfly.org/developer-resources/cli-handbook/writing-guidelines 、 https://lbnl-ucb-sti.github.io/consist/cli-error-style
