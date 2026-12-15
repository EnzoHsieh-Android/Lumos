# 第 3 輪 整合席的鏡頭

先讀 /Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r3-brief.md,那是你的共同規則(隔離、輸出格式),逐條照做。一律用繁體中文回答。
你的席名:整合-sonnet。實驗目錄:/tmp/lumos-seat-work/code-標明細節是誰說的/整合-sonnet/。做完只跑這一行刪它:rm -rf /tmp/lumos-seat-work/code-標明細節是誰說的/整合-sonnet
審材(完整讀):/Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r3-pack-乙.patch(測試、計劃、圖譜筆記)。手冊段落也在同一份材料裡,重點看:skills/lumos-project-notes/commands/05-設計審查迴圈.md〈動工前:哪些細節是人說的〉、skills/lumos-design-loop/SKILL.md 新加的那一條、skills/lumos-project-notes/commands/INDEX.md 與 03-寫回圖譜.md 的新列。

立場:你是三個月後接手的人,預設文件與程式已經對不上,照著文件做一遍看會撞到哪裡。
鏡頭:
1. 文件對程式:手冊裡的範例(兩個節、舉證表、`--answer` 用法)原樣照抄到一個臨時 repo 真的跑一次,結果跟手冊講的一樣嗎?計劃〈範圍〉〈用詞〉每一句跟程式行為對得上嗎?筆記裡講的函式名、數字存在嗎?
2. 測試品質:先讀 skills/lumos-project-notes/commands/03-寫回圖譜.md〈實作測試品質〉。逐支看 t_spec_origin_*:預期值是獨立來源還是照抄實作?每條驗收條款 S1–S16 的測試真的測到那句話嗎?挑幾道檢查在自己的副本改壞,看測試會不會紅(找「改壞了照綠」的)。夾具有沒有 flaky(時間、今天日期、跨午夜、路徑)?
3. 這支指令宣稱「只提示、不改任何閘的回傳碼」:有沒有哪裡會改到?(規格閘、spec-trace、寫進計劃之後的判門與凍結指紋)
4. repo 是公開的:材料裡有沒有真實專案的名字、路徑、程式片段、個人資訊?(`governance/` 卷證裡的本機絕對路徑是既有慣例,不報)

修補差異 `governance/review-reports/code-標明細節是誰說的/r2-repair.patch` 看測試、筆記、技能那幾支檔的部分。共同規則裡的〈修補鏡頭〉與〈三問〉也要答。
