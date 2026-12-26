severity: major

### b1
severity: major
blocking: 是
引句:「Android 的端到端驗收(照功能對照表跑操作流程、逐項讀出檢查有沒有跑過、失敗留現場、推送前擋)要平移到 iOS」

- Android 的端到端驗收是四塊:UI 流程、截圖比對、記憶體與穩定性、毫秒類效能。前三塊沒過就擋推送,記憶體沒判到也擋。
- 新篇的描述只剩 UI 流程那一塊。
- 〈Android 每一項對到什麼〉沒有「記憶體與穩定性」這一列,也沒說 iOS 不做或另案處理。截圖只在版本紀錄和實驗 5 側面出現,沒有對應列。
- 效能那篇講的是逐層診斷工具,只提到記憶體快照要人裁,沒接回「驗收時記憶體沒過就擋」。
- 接手的人照這兩篇開計劃,iOS 版會漏掉一整塊擋推送的驗收。

file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:30`
file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:78-81`

### b2
severity: major
blocking: 是
引句:「裝到裝置上那份 App 的 sha256(只記錄、不當鍵)」

- Android 不是只記錄。開跑時讀一次裝置上那份的 sha256,效能那塊之前再讀一次。
- 判定要求「建出的、裝上的、後讀的」三者相同,缺一個或不同就記為問題,也就是中途被換掉時這次算沒跑成。
- 照這句做 iOS 版,會漏掉防中途換版的這道檢查。「不當鍵」是對的,「只記錄」是錯的。

file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:95`
file: `scripts/lumos:63957-63961`
file: `scripts/templates/android-e2e-run.sh:465`、`:506`

### b3
severity: minor
blocking: 否
引句:「([[Projects/Android端到端驗收_計劃]]);要改成擋得另外裁。」

- 前半句「毫秒類第一版只提醒」與 Android 相符。
- Android 轉成擋的條件已經定好:統計化計劃第 1、3、4 條上線就改成擋,回頭日期是 2027-03-31。
- iOS 寫成「另外裁」,跟「比照 Android」不同,但沒說明這個差別。

file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:34`

### b4
severity: minor
blocking: 否
引句:「REVISIT:2027-02-28 看〈定案前要做的最小實驗〉跑了沒,跑了就把建議改成定案並開計劃」

- 兩篇新調研的摘要只有 FLAG、SEE、REVISIT。建議結論(Maestro 只做模擬器;全用 Apple 自帶工具)與查來的外部限制都只在正文。
- 鄰近調研會把結論和外部事實放進摘要:C# 那篇用帶 `[出處:]` 的 `WHY:` 與帶 `[來源:外部][confirmed:]` 的 `FACT:`,Maestro 那篇用 `KEY:`。
- 結果是只看摘要拿不到建議,「Maestro 不支援實體 iPhone」這類會過期的事實也沒有確認日期欄。

file: `docs/lumos-toolchain-knowledge/Projects/CSharp架構與流程補強_調研.md:18-21`
file: `docs/lumos-toolchain-knowledge/Projects/Maestro截圖基準比對_調研.md:18`(摘要區起)

## 三問

**1. 分層與依賴方向**
- 兩篇放在 `Projects/<主題>_調研`。
- 總路線的 `related` 與第 6 層段落連向兩篇,兩篇再用 `related` 與 `SEE:` 連回總路線並彼此互連。
- Android 計劃只被單向引用,沒有回改。
- iOS 測試防竄改計劃的 `status` 與標籤同步改成 done。
- 這些都跟既有做法一致。

不對齊共 0 條,其中 major 0 條。

**2. 命名與欄位**
- 檔名、`type`、`status`、`aliases`、`tags`、`scope/platform`、`FLAG:TECHNICAL` 與帶日期的 `REVISIT:` 寫法,都跟既有調研相同。
- 唯一差別是摘要沒寫結論與外部事實(b4)。

不對齊共 1 條,其中 major 0 條。

**3. 第二種做法**
- 查過屬實的 Android 描述:
  - 逐層診斷的 Macrobenchmark → Perfetto → simpleperf 順序。
  - 記憶體快照要人裁。
  - 毫秒類第一版只提醒。
  - 不錄影。
  - 第二次才過記不穩。
  - 驗收句標籤與逐項讀出檢查。
- 不屬實或不完整的:端到端驗收只描述了一部分(b1)、裝置上 sha256 的用途(b2)。
- iOS 與 Android 不同卻沒說明的:毫秒類何時改成擋(b3)、記憶體與穩定性那一塊(併入 b1)。

不對齊共 3 條,其中 major 2 條。

我沒有建立任何暫存目錄,沒有開模擬器,也沒改 repo 任何檔。
