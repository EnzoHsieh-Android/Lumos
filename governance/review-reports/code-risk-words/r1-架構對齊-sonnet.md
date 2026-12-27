severity: minor

數字核對全部對得上，「不加」的結論成立。架構對齊方面只有 minor，沒有另立第二套做法。

## F1 新增的回頭條件插在「待決問題的擋法」那一節中間
severity: minor
blocking: 否
引句:「REVISIT:2027-03-27 查逃逸帳與新計劃,有沒有碰收付錢的功能被判成風險低」
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:366`
依據: file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:355`
- 第 355 行起是〈待決問題的擋法〉,第 360–365 行和下一條 REVISIT(第 367 行)都在講 pending_questions。金流詞表的回頭條件夾在中間。
- 失敗場景:之後有人整理或撤掉待決問題那一節,這條金流回頭條件會跟著被搬走或刪掉;讀那一節的人也不知道它在講什麼。
- `REVISIT:YYYY-MM-DD 一句` 的寫法本身符合 CLAUDE.md。

## F2 封存清單漏了計劃原文與事後加看那支腳本的指紋
severity: minor
blocking: 否
引句:「一次性的出題與計分腳本沒有放進來,指紋在」
file: `governance/eval/risk-words-2026-12/README.md:19`
依據: file: `governance/eval/leftover-questions-2026-12/SEAL.txt:9`
- 鄰居的 SEAL 把生成的材料(`problems.json`、`reuse.json`)列了指紋,事後加看的腳本也寫「跑之前封存」並列指紋。
- 這次 SEAL.txt 沒有 `plans.json`。它是 48 份計劃原文,乙組三個數字都靠它。
- `extra.py` 也沒有指紋,SEAL 只列了它的輸出 `extra.txt`。治理帳(`docs/.ledger/governance/20261227T112738099074Z-f72f4c00.jsonl`)顯示這支腳本存在過。
- 失敗場景:`plans.json` 日後被改,重算結果跟著變,SEAL 對不出來。

## F3 出題與寫計劃的提示沒有留下
severity: minor
blocking: 否
引句:「出題、寫計劃都是 claude-sonnet-5-6;提示裡不提有詞表,也不列任何詞。」
file: `governance/eval/risk-words-2026-12/rules.md:6`
依據: file: `governance/eval/leftover-questions-2026-12/README.md:6`
- 鄰居收了 `prompts.md`(「`prompts.md` 是用的提示」)。
- 這次只有 `gen.py`、`plans.py`、`skel.md` 的指紋,檔案不在庫裡。
- 失敗場景:「提示裡不提有詞表、題目不提示用字」是這次量測能不能信的關鍵,現在事後沒有人驗得了。

## 看了哪些
- `r1-snapshot.patch` 與提交範圍的 diffstat。
- `risk-words-2026-12/` 的 README、rules、SEAL、result、extra,以及三個 JSON(用腳本讀)。
- `delegate-answer-2026-12/`(只有 `words.md`)、`leftover-questions-2026-12/`。
- `scripts/lumos` 的判門與掃描函式。

格式部分:WHY 行有必填的 `[出處:]`、`[因:]`,`[不選:]`、`[代價:]` 寫法照格式。資料夾命名與 README/rules/SEAL/result 的檔案組成跟鄰居一致。

## 重算結果

| 項目 | 重算 | README / result / WHY |
|---|---|---|
| 題數 | 96(該算 47、不該算 49;genN 為 23/25) | 一致 |
| 一句話、該算:現況 / 加詞 | 0/47、9/47(19%) | 一致 |
| 一句話、不該算:現況 / 加詞 | 1/49、1/49(同一句 N8) | 一致 |
| 收付錢計劃 24 份現況漏掉 | 0 份(24/24 命中) | 一致 |
| 不該算 24 份:現況 / 加詞 / 新命中 | 6、8、2(no-M2、no-N24) | 一致 |
| 不該算組寫「已排除:金流」 | 19 份(該算組 0) | 一致 |
| 拿掉〈實務隱患〉整節(該算組) | 現況 21/24、加詞 24/24 | 一致,WHY 的「多救 3/24」即此差值 |

- **門檻**:README 表格的五條與 `rules.md` 一致。第 3 條「漏 2 份以上要砍半」表中沒寫,因為漏 0 份,用不到。
- **指紋**:`rules.md`、`genM.json`、`genN.json`、`result.txt`、`extra.txt` 與 SEAL.txt 全部對得上。其餘幾個列在 SEAL 的檔不在庫裡,驗不了。
- **result.txt 讀法**:「甲 yes」底下列的題號是沒抓到的那 38 句,不是抓到的,跟重算吻合。

## 沒驗到什麼
- 舊計劃 6 份低變高、現判低 62 份:照派工不重算。
- 拿掉「金流」兩字後仍是 21 那個數字:沒重算。
- `_door_judge` 的高低判定(3→2):沒重算。
- 題目的 money 標答對不對:沒逐句審。
- 沒跑 `lumos lint` / `doctor`,避免寫到 repo。

臨時目錄已照指定的字面指令刪除,repo 內沒有改任何檔。

最高等級:minor
