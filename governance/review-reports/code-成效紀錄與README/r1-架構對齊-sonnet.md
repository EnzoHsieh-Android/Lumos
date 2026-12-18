severity: minor

## F1 README 新章節把做法、成效表、限制全攤在外面,鄰居章節把細節收進折疊區
severity: minor
blocking: 否
引句:「+**做法**（指令由 AI 照守則執行，你只要回答問題）」

問題:README.md:152-156 寫明「各節先說用途，想看圖、判定條件或操作指令時再展開細節」。鄰居〈選擇點〉(README.md:352 起)是兩段導言加圖,設計理由、運作方式、限制全在 `<details>` 裡(README.md:370 起)。〈怎麼防止筆記過期〉也是同一個形狀。新章節的四步做法、成效表和三條限制都攤在正文,只有「更早的對照數字」折起來。英文版(README.en.md:305 起)同樣。中英兩版是同步的,只是跟鄰居的折疊層次不同。
對照檔:
- file: `README.md:152-156`
- file: `README.md:352-370`
- file: `README.en.md:305`

建議:判不準,標 ⚠。要對齊的話,正文只留「目標」和一句成效,做法、成效表和限制收進 `<details><summary>看做法、成效與限制</summary>`。

## F2 新驗證筆記說原始證據不在 repo,前幾篇都把證據目錄指給讀者
severity: minor
blocking: 否
引句:「原始題目、回答與程式在本機保存,沒有放進這個公開 repo,這裡只寫彙總數字。」

問題:同系列的 `Verification/沒講定的決定改成直接列_2026-12-17.md` 開頭就寫「材料、提示、判定規則、全部題目與判定、雜湊都在 `governance/research/直接列重驗-2026-12-/`」,有可回查的位置。新筆記沒有指向任何證據位置,只寫彙總。前面的理由(實驗專案、不公開)講得清楚,但這是這個系列第一篇回查不到原始證據的驗證。`revalidate_when` 和 `valid_under` 欄位本身跟鄰居一致。
對照檔:
- file: `docs/lumos-toolchain-knowledge/Verification/沒講定的決定改成直接列_2026-12-17.md:16`
- file: `docs/lumos-toolchain-knowledge/Verification/選項代號回答與沒答的題_2026-12-17.md:16`

建議:至少寫一行證據去哪了(例如存放位置或雜湊),或在 `revalidate_when` 補一句「要重驗就得重新請真人答題」。

## F3 同一個概念,選擇點流程圖改了說法,選擇點盲點圖和它的替代文字沒跟著改
severity: minor
blocking: 否
引句:「測試失敗代表有條款測試守著、可以推送，測試照樣通過就在推送前擋下」

問題:這次把〈選擇點〉章節與 `choice-points-*.svg` 的「有需求守著」改成「有條款測試守著」,原因是條款可能是 AI 補的。同一章節的另一張圖 choice-gap 仍寫「沒有需求守著」。
- 圖的文字在 `generate.py:621` 和 `:645`。
- README.md:360 的替代文字也是舊說法。
- 章節標題 README.md:352「要有需求守著」未改,可視為目標語,不算。
同一章節裡,守著的主詞在兩張圖和說明文字之間不一致。

對照檔:
- file: `assets/readme-diagrams/generate.py:621`
- file: `assets/readme-diagrams/generate.py:645`
- file: `README.md:360`

建議:把 choice-gap 的圖與替代文字(中英)也改成同一說法,改在產生器、重產、跑 `generate.py --check`。這張圖由產生器負責,不可手改。

## ⚠ 說明(不計入條數)
- 手改 SVG:`assets/choice-points-{zh,en}.svg` 這次是手改的。我查過 `generate.py` 沒有產生這兩個檔,`python3 assets/readme-diagrams/generate.py --check` 也過(28 張)。它們是 91d0a048e 手工加進來的,所以這次不算引入第二種做法。但 `Systems/README圖產生器.md` 與 `assets/readme-diagrams/README.md` 都沒寫明「這兩張是獨立維護、不歸產生器」。下次有人會誤以為該改產生器。這是既有缺口,不是這份 diff 造成的。
- 結案寫法:REVISIT 結案的 `[closed:日期 理由]` 寫法與既有 127 行同形,不列問題。
- 筆記欄位:`decisions:` 欄位(content、id、context、why_chosen、decided、valid)、`status: done` 與 `status/done` 標籤同步、Verification 新檔的欄位順序,都跟鄰居一致。
- 重複內容:README 抄了驗證筆記的數字(3/2、2/3、98、36/62/5、第 18 名、119 題),比對後與驗證筆記一致。每處都附了連結,跟〈選擇點〉章節抄數字再連回去的做法相同,不算兩份真相。

不對齊共 3 條,其中 major 0 條
