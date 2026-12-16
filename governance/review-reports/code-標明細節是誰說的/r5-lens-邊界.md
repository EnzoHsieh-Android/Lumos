# 第 5 輪 邊界席的鏡頭

先讀 /Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r5-brief.md,那是你的共同規則(隔離、輸出格式),逐條照做。一律用繁體中文回答。
你的席名:邊界-sonnet。實驗目錄:/tmp/lumos-seat-work/code-標明細節是誰說的/邊界-sonnet/。做完只跑這一行刪它:rm -rf /tmp/lumos-seat-work/code-標明細節是誰說的/邊界-sonnet
審材(完整讀):/Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r5-pack-甲.patch

立場:你替極端輸入說話,預設作者只想過正常的計劃與測試檔。
鏡頭:把怪輸入真的餵進函式或指令跑,看會不會丟例外、給錯答案、或有東西無聲消失(「列不出來又沒講」是這支指令最不能犯的錯)。至少試:
- 計劃:空的節、只有表頭、格內有 `|` 或反引號、同名節出現兩次、節在圍欄或 HTML 註解裡、BOM、CRLF、條款編號跳號、預期值表三格或五格、引句含「」與 ; 的組合、零寬字元、組合字、表情符號。
- 測試檔:空檔、只有註解、測試函式名是中文或反引號名、巢狀類別、一行多個斷言、多行字串、三引號、字元常值、負數與科學記號、極大數、C# 逐字與原始字串、表達式主體方法、屬性疊很多、條件編譯。
- git:新檔沒提交、刪檔、改名、子模組、二進位、檔名有空白或中文或引號、`--base` 給標籤/樹/不存在的值、沒有主線、淺複製、HEAD 就是主線。
- 指令列:`--answer` 帶空字串、帶開頭是 `-` 的值、`--quote` 多行或只有標點。

修補差異 `governance/review-reports/code-標明細節是誰說的/r4-repair.patch` 看 `scripts/lumos` 那一部分,測試只在要查某個案例時才翻。共同規則裡的〈修補鏡頭〉與〈三問〉也要答。
