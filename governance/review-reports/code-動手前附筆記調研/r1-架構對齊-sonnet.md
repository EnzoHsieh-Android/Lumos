severity: minor
(上一行是編排者補的檔首格式,以下是席位原文)

**架構對齊審查結果(r1):沒有引入第二種做法,有 4 條格式或一致性的小問題。** 證據包的 `items` 是空的,沒有 E 編號可引。lint 是「沒檢查」,我另外對新調研篇跑了 `python3.14 scripts/lumos lint`,結果 0 問題。

以下路徑中的 `G/` 代表 `docs/lumos-toolchain-knowledge/`,只用在三問段落;發現裡的路徑一律寫全。

## 問 1:分層與放置

**大致對齊。**
- 實驗結果放在新開的 `_調研` 筆記,跟 `G/Projects/需求沒弄懂就自己決定_調研.md` 一樣。
- 程式行為「改完才看到」寫進改檔前推播那篇 Systems 節點,也就是那支掛鉤的家。
- Codex 那邊的現況寫進 codex-harness,其他篇只放 `[[連結]]`。
- 對舊裁定的補記放在原計劃裡。`G/Projects/Claude-mod第二批_計劃.md` 寫的 `(d5)` 對得到同篇 `decisions` 裡的 d5(2026-12-28)。
- 「零輸出裁定現在照舊」在三處說法一致:推播附一句重點、hook信任邊界、新調研篇。

**不對齊**的是 `CLAUDE.md` 的說法跟這次新寫的事實相反,見 F2。

**⚠ 交編排者:** `G/Systems/hook信任邊界.md:205` 在歷史敘述段落中間插了一句「主人想要……等主人裁」的括號。CLAUDE.md〈寫筆記時〉說過程紀錄不寫進筆記。但 `G/Systems/改檔前推播.md` 的 WHY 行本來就常寫「待主人複核」,鄰居做法不一,我不算成發現。

## 問 2:命名與格式

**大致對齊。**
- `FLAG:DECISION`、FACT 的 `[來源:]` `[confirmed:]`、`REVISIT:日期` 的寫法都跟鄰居一致。
- 〈依據來源〉表頭「機制/依據/出處」是全庫主流寫法。
- `PRIOR-ART` 與 `RETIRE-IF` 放正文,跟 `G/Projects/指令改檔後推筆記_計劃.md` 一樣。
- `[Q1]` 的原話格式是計劃筆記的寫法。兄弟調研篇用清單式,鄰居本身不一,不列。

**不對齊**的有 F1、F3、F4。

## 問 3:第二種做法

**對齊,沒有新增記錄方式。** 〈重開條件〉搭配 REVISIT、〈備案〉、〈不能拿這份說的事〉都沿用既有的回頭條件與限制節寫法。兄弟篇的對應節叫〈引用前先看這些限制〉。可重跑腳本放在 repo 外,`G/Projects/指令改檔後推筆記_計劃.md` 的〈為什麼〉已有先例。

## 發現

### F1 「Codex 沒驗過」寫成 FACT,沒有附回頭條件
severity: minor
blocking: no
引句:「FACT:Codex 改檔前附的字,模型在改檔之前還是之後看到,沒有驗過,官方文件也沒寫」
依據: 讀 `CLAUDE.md` 鐵則 4;grep codex-harness 與指令改檔後推筆記計劃。這一行有 `[查:]`,但沒有 `[recheck:]` 也沒有 REVISIT。改檔前推播正文的「Codex 沒驗」同樣沒有。新調研篇兩條 REVISIT 也都不涵蓋 Codex。
佐證 file: `docs/lumos-toolchain-knowledge/Projects/指令改檔後推筆記_計劃.md:299`
說明:既有做法是「還沒驗的事」另立一行,例如 `REVISIT:2027-03-28 看 Codex 掛鉤文件…`;這次只寫成現況。位置在 `docs/lumos-toolchain-knowledge/Systems/codex-harness.md:54`。

### F2 新寫的事實跟 CLAUDE.md 的紀律區塊說法相反,舊句沒改也沒立 Issue
severity: minor
blocking: no
引句:「**模型是改完那一次才看到,不是改之前**(Claude Code 實跑過,Codex 沒驗)」
依據: grep 到 `CLAUDE.md:16`、`scripts/templates/graph-discipline.md:14`、`AGENTS.md` 仍寫「動手改之前，系統會把相關筆記推到你眼前」。
佐證 file: `CLAUDE.md:16`
說明:既有做法是筆記跟事實對不上時,回頭修那一句或立 Issue 記下(CLAUDE.md〈怎麼用〉第 3 條);這次只改了圖譜節點,讀紀律區塊的下一個會談仍會以為改之前就看得到。

### F3 調研筆記加了 `lands_in`,其他調研篇都沒有
severity: minor
blocking: no
引句:「- Systems/改檔前推播」
依據: 對 `docs/lumos-toolchain-knowledge/Projects/*_調研.md` 逐篇 grep `^lands_in`,只有這一篇有。`CLAUDE.md` 鐵則 5 只要求「計劃寫 `lands_in`」。
佐證 file: `docs/lumos-toolchain-knowledge/Projects/動手前附上相關筆記_調研.md:10`
說明:既有調研篇只用 `related` 掛關聯(例如需求沒弄懂那篇);這次多了計劃專用的欄位。

### F4 改了內文的幾篇,`updated` 有的更新、有的沒更新
severity: minor
blocking: no
引句:「調研建議不蓋、等主人裁,裁定前照舊,見 [[Projects/動手前附上相關筆記_調研]]。」
依據: `grep -n "^updated"` 看到 hook信任邊界仍是 2026-12-30、推播附一句重點仍是 2026-12-15、Claude-mod第二批仍是 2026-10-06。同一份 diff 裡 codex-harness、改檔前推播、指令改檔後推筆記都改成了 2026-12-31。
佐證 file: `docs/lumos-toolchain-knowledge/Systems/hook信任邊界.md:5`
說明:既有做法(同批的 codex-harness)是改內文就更新日期;這三篇沒有。

我沒有建立任何臨時目錄或程序,所以沒有東西要清;被審 repo 只做了唯讀操作。

不對齊共 4 條,其中 major 0 條
