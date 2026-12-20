severity: minor

## 判讀證據包
證據包(E 開頭編號)只有 lint 一條、pitfalls 0 筆、secret-scan 沒檢查,沒有指向這次修補的項目。

## 判讀
修補只動 `skills/lumos-project-notes/reference.md` 一行,是 1 行換 1 行。排除 `docs/.governance-log.jsonl` 的簿記列後,`git diff --stat` 只列這一個檔。總行數沒變,所以測試裡寫死行號的檢查位置沒有移位(`scripts/test_lumos.py` 的 `("reference.md", 18, …)`、59、61、246 那組,都在這一行之前)。

### F1 縮短後的 reference 說明不再要求分別斷言成功筆數與拒絕筆數
severity: minor
blocking: no
依據: file: `skills/kotlin-idioms/test-templates.md:2770`

引句:「斷言歸不了類 = 0 再看最終狀態——只看最終狀態,大半回 500 也照綠。」

說明:
- 修前寫的是「斷言成功筆數、拒絕筆數、歸不了類 = 0,再斷言最終狀態」。修後只剩「歸不了類 = 0 再看最終狀態」。
- Kotlin T4 仍要求「成功數、拒絕數、最終狀態各自斷言」。C# T5 仍寫「再斷言成功數、拒絕數與最終狀態」。
- 照縮短版 reference 寫測試,可能漏掉成功數與拒絕數的斷言,與兩份範本不一致。
- 影響有限:範本是權威寫法,reference 只指向範本。拿掉成功數與拒絕數斷言時,兩類答案互換或比例錯誤的測試會變弱。
- 這是措辭精度問題,不會讓測試或推送被擋。

歸因: 有證據的修復回歸(「成功筆數、拒絕筆數」只存在修前版)。

證據:
- 修前版有那句,修後版沒有(逐字比對上面的差異)。
- 兩份範本在修前、修後都不變,`git diff --stat` 只動 reference.md。
- 未跑指令驗證測試行為,因為沒有測試守這句。

## 三問

**① 原問題的修復效果有何行為證據?**
- 用 `git show <提交>:skills/lumos-project-notes/reference.md` 取兩版,在 `lumos guard kill-add` 之後取 2000 字視窗(與 `scripts/test_lumos.py` 第 48147 行同口徑)。
  - 修前 `05b52bfb`:`['abort', 'error']` 不在視窗內,與症狀相符。
  - 修後 `5f6a8102`:缺的值為 `[]`,八個 verdict 全在視窗內。
- 修後跑 `python3.14 scripts/test_lumos.py -k t_docs_enumeration_drift`:17 passed, 0 failed。
- 未在修前版重跑該測試,只用同口徑重算視窗,結論一致。
- 餘裕很薄:`abort`、`error`、`skipped`、`timed_out_weak` 中最後出現的位置是視窗第 1894 字,距 2000 字上限只剩約 106 字。下一次在視窗內多加超過約 106 字的說明又會紅。這是原有設計,修補沒有惡化。我給不出修補自己引入的具體失敗場景,所以沒標成 finding。

**② 修補處的相鄰路徑是否仍成立?**
- 範本章節名稱都還在:
  - Kotlin 的 `### 測試:並行請求每筆回應都要歸類`(`skills/kotlin-idioms/test-templates.md:2764`)。
  - C# 的 `## T5 並行請求的回應歸類`(`skills/csharp-idioms/test-templates.md:883`)。
  - 縮短後寫的「kotlin-idioms T4〈測試:並行請求每筆回應都要歸類〉、csharp-idioms T5」仍指得到。
- Kotlin 範本內容仍是「成功、預期拒絕、歸不了類」三個數。縮短版保留「成功、預期中的拒絕、其餘算歸不了類」,語意一致。
- 縮短版仍保留 `TaskCompletionSource`、不用 `Barrier`、「只保證放行前沒人進關鍵段、不保證到齊」。對應 C# T5,以及 reference 內的 barrier 描述。
- 縮短版刪掉了「且錯誤碼對」,但保留「錯誤碼不對」算歸不了類,語意不變。
- 其他讀 reference.md 的測試:我看了 `scripts/test_lumos.py` 第 5008、5050、5058、6791、6800、12160、40351、48146、49433、51282 行附近的引用,沒有發現讀被改動的那一段。
  - 跑 `-k reference`:149 passed, 0 failed。
  - 跑 `-k t_docs_enumeration_drift`:17 passed, 0 failed。
  - 沒有跑其他關鍵字,所以不能排除讀這份檔但名稱不含 `reference` 的測試。

**③ 新發現的同一案例在修前、修後各是什麼結果?**
- 同一案例是 reference 說明的視窗、`abort` 與 `error` 是否在內。
  - 修前:缺 `abort`、`error`。
  - 修後:全在。
- F1(成功筆數與拒絕筆數)是修後才有的措辭落差。修前版與範本一致,修後版不再提這兩個斷言。

## 未驗範圍
- 沒有跑不帶 `-k` 的全套測試,也沒有跑 `-k` 以外名稱的其他測試。
- 沒有逐一讀 Kotlin T4 與 C# T5 範本的程式碼,只讀文字段落與章節標題。
- 沒有驗證圖譜節點(`Systems/csharp規則包.md`、`Systems/kotlin規則包.md`)是否因縮短版而過時,派工詞也說不用自己補算。
- 沒有驗證 `lumos lint` 與推送閘。

最高嚴重度:minor
