severity: minor

**一、分層與落點:對齊**
- 兩件事都是「測試偶發紅,原因不在程式、也沒修」,記成 open Issue 跟既有做法一樣。
  - 對照:``file: `docs/lumos-toolchain-knowledge/Issues/設計審鏡頭測試在高負載下因預算截斷而紅.md:1-35` ``。這篇的 status 是 open,同樣是高負載下測試紅,也有「症狀、根因、現在怎麼繞、什麼條件算修好」四節。
- `about_code: scripts/test_lumos.py` 合理。
  - 該檔的家是 ``file: `Systems/測試執行器.md:11` ``,它的 about_code 列了這支檔。
  - 其他 Issue 也這樣列,例如 `Issues/探針設定指紋收尾小問題.md`、`Issues/合約測試閘並行收尾小問題.md`,所以 Issue 的 about_code 列別人家的檔是既有慣例。
- `related` 指向的 `Projects/推送只跑受影響測試_計劃`、`Projects/測試總檔預設切片_計劃`、`Projects/每日治理wrapper活著沒_計劃` 和 `Systems/autonomous-iteration-loop` 都存在於工作副本。
- 本文沒有用反引號寫別人的程式檔路徑,只寫測試函式名。這符合 CLAUDE.md 第 5 條。

**二、命名與格式:一條 minor**
- 對齊的部分:
  - 開頭欄位 type、status: open、created、updated、aliases、about_code、tags(`type/issue`、`status/open`、`scope/guards-gates`)、related 都跟既有 open Issue 一樣。
  - `scope/guards-gates` 是 88 篇用的值。
  - PITFALL 行有 `[出處:]`、`[根因:]`,另有 `[repro:]`。三選一的規定(`[test:]`、`[repro:]`、`[防回歸:]`)符合。
  - 既有 Issue 也用這種句子式 repro,例如 `Issues/探針設定指紋收尾小問題.md` 的 repro 就是句子。
  - REVISIT 寫成獨立一行加 `YYYY-MM-DD`,跟既有 open Issue 一樣,例如 `Issues/設計審鏡頭…:`。
  - 沒有程式行號引用。
- 沒有 `FLAG:TECHNICAL` 這行。113 篇 open Issue 裡只有 61 篇有,CLAUDE.md 的前綴表也沒列為必有,所以不列為不一致。

### 風險承認句沒有各自的回頭條件
severity: minor
blocking: no
引句:「**沒驗到的:** 只在 macOS 本機跑過,沒在 CI 的 Linux 機器跑」
- 對照 CLAUDE.md 鐵則第 4 條:「沒機械守衛 / 單次量測 / 還沒有 X」這類會過期的承認,要把那一句搬成獨立的 `REVISIT:` 行。
- 兩篇各有一段這種承認:
  - 第二篇的「沒驗到的」和「沒查到的」兩段。
  - 第一篇的「沒查到的」,內容是時間花在哪一步、CI 平常跑多久。
- 兩篇只各有一條 REVISIT,問的是「改了沒」,沒有一條針對這些承認。
- 既有的 `Issues/設計審鏡頭…` 沒有這類承認段,所以沒有直接的對照組。
- ⚠ 判不準:這是「寫了風險,但回頭條件沒各自成行」。交編排者裁:接受(現有 REVISIT 與「修好條件」已涵蓋剖析和 CI 驗證),或要求各拆一行。

**三、第二種做法:對齊**
- 第二篇的「建議的改法」小節和量測表,既有 open Issue 已有同類寫法,不算新做法。
  - 有 `## 修法…` 小節的 open Issue 包括 `Issues/探針沙盒能推到真遠端.md`、`Issues/記帳後改留痕格式讓回放永久紅.md`、`Issues/ci-wait未推送sha誤導訊息.md`。
  - 有 `|---|` 表格的 open Issue 包括 `Issues/散文紀律沒有退場機制.md` 和 `Issues/測試現場的假設會隱著實作過期.md`(後者實際檔名為 `Issues/測試現場的假設會隨實作過期.md`)。
- 把量測數字與實驗寫進 Issue 本文,既有 `Issues/共用工作目錄的未追蹤檔讓全套測試假紅.md:39-47` 也做過。
- 小節標題「建議的改法」在其他 Issue 沒出現,但是內容形態相同,只是命名不同,不列為發現。

不對齊共 1 條,其中 major 0 條
