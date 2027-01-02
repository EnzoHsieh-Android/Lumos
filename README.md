<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/lumos-logo-dark.png">
    <img src="assets/lumos-logo.png" alt="Lumos" width="320">
  </picture>
</p>

# Lumos

**繁體中文** · [English](README.en.md)

[![CI](https://github.com/EnzoHsieh-Android/Lumos/actions/workflows/ci.yml/badge.svg)](https://github.com/EnzoHsieh-Android/Lumos/actions/workflows/ci.yml)

**讓 AI 改程式的時候，順手把「為什麼這樣改」和「怎麼驗過的」留在專案裡。**

Lumos 裝在你的 Git 專案裡，搭配 Claude Code 或 Codex 用。你照平常的方式跟 AI 討論需求，Lumos 會給 AI 一份工作守則、幾個查筆記的指令，再在提交和推送的時候做檢查。

我做它，是因為接手專案時最常遇到一件事：程式都還在，當初為什麼這樣寫，已經沒人記得了。

舉個例子。某支 API 同時回傳新舊兩個欄位，接手的人一看，覺得舊欄位多餘，想刪掉。但其實它是留給某批還沒升級的客戶設備用的。光看程式看不出是哪個客戶、要等到什麼時候才能刪。這個理由如果只存在某次對話裡，換個人、換個 AI，就得從頭再查一次。

Lumos 的做法是請 AI 把這類理由寫成 Markdown 筆記，跟審查和測試紀錄一起進版控。下次有人改到這段程式，筆記就會被翻出來。

它比較適合要長期維護、常常換手的專案。每次改動會多花一點時間在寫筆記和審查上，找多個 AI 審查也會多用一些模型額度。

[用起來的樣子](#use) · [安裝](#start) · [裡面有哪些檢查](#mechanisms)

---

<a id="use"></a>

## 用起來的樣子

延續上面 API 的例子，你可以這樣交代 AI：

> 新版客戶端已經改用新欄位了，幫我整理一下這支 API。先查查舊欄位為什麼還留著，不確定能不能拿掉的，先問我。

AI 會先讀程式，再查相關筆記。筆記如果寫著「某批設備還沒升級」，它就會回來問你，而不是看兩個欄位長得像就直接刪。你決定之後，它才改程式、跑測試、依改動的風險找人審，最後把結果寫回筆記。

做完之後，你可以看到程式改了什麼、這次的決定、審查報告和測試紀錄。下一個接手的人也查得到：舊欄位是留給誰的、什麼時候能拿掉、這次測了哪些新舊客戶端的情況。

<details>
<summary>看一段實際輸出：AI 改了程式卻沒寫筆記</summary>

假設 AI 改了退款邏輯，筆記一個字都沒動就想提交，會收到這段訊息（實機輸出，節錄）：

```text
$ git commit -m "feat: 退款前檢查是否已退過"

擋下:這次 commit 改了程式碼,但知識筆記一個字都沒動。
…
這次改到的程式碼(1 個):
   • src/payment.py
…
兩條路選一條:
   1. 把該改的筆記改一改,加進 commit,再提交一次。
   2. 這次真的不需要動筆記(改錯字、排版、註解、還在進行中的半成品)→ 跳過這道檢查:
        git commit --no-verify -m '<訊息>'
      跳過會留下紀錄,不是偷偷放行。
```

這段是寫給 AI 看的。守則會要它先補筆記再提交；真的不用改（例如只是修錯字）也可以跳過，只是會留下紀錄（有幾種記不到，跳過推送也不記，見[跳過帳記得到什麼](skills/lumos-project-notes/commands/08-自動跑的.md)）。

</details>

---

## 一次改動怎麼走

<p align="center">
  <a href="assets/map-zh.svg">
    <img src="assets/map-zh.svg" alt="一次改動的四步：讀程式碼並補上筆記裡的脈絡、依風險分派 AI 審查、審查並處理每條意見、寫回筆記；外圈定期檢查流程本身" width="760">
  </a>
</p>

1. **先讀程式，再補脈絡**：AI 改檔時，工具會把相關筆記一起送上來（AI 改完那一次才看到，用來回頭對照；Claude Code 實測，Codex 沒驗），補上程式碼看不出來的理由。筆記跟程式對不上時，以程式為準；部署狀態、業務限制這種程式回答不了的，就去查或問人。
2. **依風險找 AI 審查**：小改動找一兩位，高風險的找更多位，從不同角度看。
3. **每條審查意見都要有結論**：修掉、說明為什麼不修，或拿出證據說它不成立。
4. **寫回筆記**：把這次的取捨和怎麼驗的，寫進負責這支檔的筆記。

---

## 你負責什麼

Lumos 不要求你逐行看 diff，那部分交給 AI 和自動檢查。你要做的是這些判斷：

- 需求怎麼定、要取捨什麼、要不要接受某個風險，以及不能回頭的操作。
- 審查跑了三輪還沒過時，要加輪還是接受風險，由你決定，AI 不能自己宣布過關。
- 規則還符不符合業務現況，要你確認並留下紀錄。

每一輪的審查報告和處理結果都放在 repo 裡，想抽查隨時可以看。

---

<a id="start"></a>

## 安裝

需要 Git、Python 3.14 以上，以及 Claude Code 或 Codex。在要導入的專案目錄裡執行：

```bash
curl -fsSL https://raw.githubusercontent.com/EnzoHsieh-Android/Lumos/release/get.sh | bash
```

Windows 用 PowerShell：

```powershell
irm https://raw.githubusercontent.com/EnzoHsieh-Android/Lumos/release/get.ps1 | iex
```

腳本會問要不要把目前目錄建成 Lumos 專案，確認目錄沒錯再按 `y`。裝好後開一個新的 AI 對話，跑 `lumos enforcement` 看各項檢查有沒有接上。用 Codex 的話，依提示核可後實際觸發一次 hook 確認。

一鍵安裝拿的是 `release` 分支，這份 README 寫的是 `main`，所以偶爾會看到還沒進 release 的功能。已發布版本的變更記在 [CHANGELOG](CHANGELOG.md)。

已經在用的專案要升級，可以先跑 `lumos update --dry-run` 看會改到哪些檔。更新、移除和常見問題見[上手指南](ONBOARDING.md)。

**第一次用**，建議挑一個範圍小、結果清楚的修改，在新對話裡這樣說：

> 請先讀這個專案的工作守則，再幫我修改［具體需求］。做完告訴我改了什麼、跑了哪些檢查，相關的筆記和審查紀錄放在哪裡。

看過一次完整的結果，再決定要不要拿它維護更多功能。

<details>
<summary>Lumos 由哪些東西組成</summary>

概念上，它把 ADR（架構決策紀錄）、CODEOWNERS 的檔案歸屬，和 pre-commit 檢查，接進 AI 的開發流程裡。

實際上是一支只用標準函式庫的單檔 Python 命令列工具、一組 Git hooks、一份寫進 CLAUDE.md／AGENTS.md 的 AI 工作守則，再加上你專案裡的筆記。用 Claude Code 時另外有三個外掛，分別負責記錄對話裡的事件、對話被壓縮前留下接手需要的狀態，以及限制擔任審查的 AI 能用哪些工具。

</details>

---

<a id="mechanisms"></a>

## 裡面有哪些檢查

下面每一項都先講它解決什麼問題。細節和指令都放在連結的文件裡，第一次看不用全部點開。

### 筆記：從計劃一路連到驗證

筆記放在專案的 `docs/<專案>-knowledge/`，就是一般的 Markdown 檔，用編輯器就能看。計劃、功能說明、驗證紀錄和事故各寫一篇，用連結串起來。工具裡把這些互相連結的筆記叫做「知識圖譜」。

筆記只寫程式碼看不出來的東西。像前面的例子，要記的是「舊欄位留給誰、什麼條件下可以拿掉」；欄位現在怎麼回傳，看程式就知道了。

重要的規則可以標成一行「合約」，綁上檢查它的測試。計劃裡列的每一項範圍，也要有對應的驗收條件，動工前就會檢查有沒有漏。

詳見 [心智模型與機制](docs/心智模型.md)。

<details>
<summary>看一張筆記關係的示意圖</summary>

以一家虛構的線上商店為例：結帳計劃連到功能說明和驗證紀錄；出了「取消訂單沒退點數」的事故後，事故筆記連回結帳流程，再接到修復計劃和補上的測試。

<p align="center">
  <a href="assets/graph-demo-zh.svg">
    <img src="assets/graph-demo-zh.svg" alt="線上商店的示意筆記關聯圖：計劃連到功能與驗證紀錄，事故教訓回到後續計劃" width="760">
  </a>
</p>

</details>

### 審查：依風險決定找幾個 AI

審查員是另外開的 AI，只看這次改動和相關資料。一般改動找一兩位；改到付款、登入這類敏感路徑，或掃出容易出事的寫法，就算高風險，每輪會找更多位，各自看問題、架構和資安。高風險改動推送前一定要有審查結果。

修 bug 時，還會要求一位沒看過前面討論的 AI 重新檢查，確認修好問題的同時沒弄壞原本正常的地方。

詳見 [代碼審工作指引](skills/lumos-code-loop/SKILL.md)。

**資安**另外登記。碰到登入、權限、付款、個資這類功能，守則會要 AI 把要守的防護登記進筆記，例如「只有訂單擁有者能看訂單」，推送前再核對專案自己跑的測試或掃描結果，是不是對應目前這一版。寫法見 [資安護欄手冊](skills/lumos-project-notes/commands/10-資安護欄.md)。

審查只是其中一層。風險分級、AI 審查、放行規則、linter 和測試各自都有漏洞，疊在一起，問題就比較難一路穿過去：

<p align="center">
  <a href="assets/swiss-cheese-zh.svg">
    <img src="assets/swiss-cheese-zh.svg" alt="五層瑞士起司防線，以及漏網問題回饋成新規則或測試的流程" width="760">
  </a>
</p>

### 測試：不能只是把程式再寫一遍

測試全綠，也可能只是程式和測試犯了同一個錯。比如需求是「3 件、每件 5 元，總價 15 元」：

```python
# 壞例：把實作的算法再寫一次，錯也會一起錯
expected = quantity * unit_price
assert total_price(quantity, unit_price) == expected

# 好例：用需求裡確認過的數字，檢查實際結果
assert total_price(quantity=3, unit_price=5) == 15
```

所以守則要求先從需求確認預期結果，修 bug 時還要確認把程式故意改壞、測試真的會紅。`lumos test-quality` 可以幫忙找可疑的測試寫法。詳見 [測試品質接入標準](skills/lumos-project-notes/commands/test-quality-standard.md)。

### 需求沒講到的細節，先問人

需求通常很粗。AI 把它展開成驗收條件和測試時，會順手補上沒人講過的細節，測試再照著補的細節寫。結果測試全綠，只代表程式符合 AI 的理解。

例如需求只說「要加標記」，AI 用了「＋」，測試也寫死「＋」，但你要的其實是「※」。

計劃裡每個預期結果都要寫是誰定的：你說過的、原本就這樣、AI 定的，還是要問你，寫錯的會被點名。Lumos 會在動工前和寫完後各挑最多五題來問你，你的回答會原話記回計劃。超過五題就分批問，會影響程式的都答完，才寫受影響的部分。問了沒人回答時，守則要 AI 把受影響的部分停下來等你，不能標個「還沒確認」就先做；跟問題無關的可以先做。這一項只提醒，不擋提交。詳見 [計劃筆記](docs/lumos-toolchain-knowledge/Projects/預期結果寫是誰定的_計劃.md)。

### Kotlin、C# 與 Swift：每個寫法選擇都要有需求撐著

很多地方換個寫法照樣編得過，行為卻不一樣，例如 `<` 換成 `<=`、`flatMapLatest` 換成 `flatMapConcat`。這些地方叫「選擇點」，背後應該有一條需求。

推送前，Lumos 會把這次改到的選擇點換成另一種寫法，再跑測試。測試紅了，代表有測試守著；還是綠的，就交給你判斷：是規格沒寫到、測試太弱，還是兩種寫法其實一樣。

<p align="center">
  <a href="assets/choice-gap-zh.svg">
    <img src="assets/choice-gap-zh.svg" alt="選擇點補的盲點：需求只寫月結算結算日之前的帳目、沒寫當天算不算，AI 寫了 it.date < cutoff。靜態掃描與 AI 審查都放行；選擇點把 < 換成 <=，測試照樣全綠，代表沒有需求守著，推送前擋下，轉成業務問題問人，再補驗收條款與會失敗的測試" width="760">
  </a>
</p>

另外還可以請沒參與的 AI 想固定規則挑不到的寫法，一樣換上去跑測試。這一份只提示、不擋推送，支援 Kotlin 和 C#。詳見 [計劃筆記](docs/lumos-toolchain-knowledge/Projects/選擇點加AI想的換法_計劃.md)。

目前支援 Kotlin（Android）、C#（.NET、xUnit）和 Swift（iOS、Xcode），推送前會多花一些跑測試的時間。專案的雲端流程接上 `lumos choice-ci` 那一步之後，推上去還會再查一次整條分支；用 `lumos init --stack csharp`（或 `kotlin`）開的新專案已經接好，其他專案照 `lumos doctor` 印的那一步貼。沒接的話，本機推送前可能讀到較舊的專案設定，要接雲端才擋得完整。做法參考 Google 的 [Practical Mutation Testing at Scale](https://arxiv.org/abs/2102.11378)。詳見 [計劃筆記](docs/lumos-toolchain-knowledge/Projects/改動選擇點都要有需求守住_計劃.md)，C# 的設定見 [csharp-idioms](skills/csharp-idioms/SKILL.md)，Swift 的設定見 [Swift 選擇點](skills/swift-idioms/choice-points.md)。

### Android：在實機上驗效能、記憶體和畫面

App 改完，Lumos 可以在真的手機或平板上確認有沒有變慢、記憶體有沒有吃了不還。發現問題就一層層往下查，先看有沒有異常，再找卡在哪、哪一行、誰佔著記憶體，每一步都寫成可以重跑的紀錄。讀效能紀錄那一步直接照 Google 官方的 [android-profiler skill](https://github.com/android/skills) 來做。

另外有一套端到端驗收：開發時只跑你正在改的功能，推送前要有這一版的驗收紀錄。內容包括用 Maestro 實際點一遍、截圖跟基準圖比對、效能和記憶體檢查。

詳見 [lumos-android-evidence](skills/lumos-android-evidence/SKILL.md) 和 [Android 端到端驗收](docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md)。

### 後端：介面相容、資料庫升級和部署後的狀態

這幾件事單元測試通常看不出來：

- **介面改了，舊的呼叫端會不會壞**：`lumos contract-diff` 在推送前比對 OpenAPI 文件，會弄壞既有呼叫端的改動先擋下。
- **資料庫升級會不會弄丟資料**：`lumos ef-guard` 在推送前查 EF Core 的升級檔。忘了產、會刪資料、改了欄位名，都要處理好或寫清楚才推得出去。
- **C# 與 Android 套件有沒有已知漏洞、檢查本身還活著嗎**：從空專案跑 `lumos init --stack csharp`，會拿到一個能直接建置的小起點，並在推送前擋下有漏洞的套件、沒登入也打得到的端點、整列送出去的資料表。Android 專案跑 `lumos init --new --stack kotlin`，照它印的三步鎖定套件版本，隨 App 出去的套件有已知漏洞也會擋。推送前要先裝齊它點名的工具（`gitleaks`、`ast-grep`，Android 再加 `osv-scanner`）。
- **部署完是不是真的在工作**：`lumos deploy-verify` 在部署後確認服務真的有在處理請求或訊息，而不是只看 Pod 有沒有起來。

新開的 C# 專案預設開著資料庫升級、套件漏洞與起點檢查，新開的 Android 專案預設開著套件漏洞，其他要自己開；既有專案全部要自己開。設定見 [指令參考](docs/指令參考.md)。

### 防止筆記過期

筆記寫了沒人維護，比沒寫還糟，AI 讀到舊內容會被誤導。所以 Lumos 在三個時間點檢查：

- **寫筆記時**：只寫程式碼看不出的東西。像「目前還沒有退款頁面」這種很快會過期的句子，會提醒改寫成「退款頁面出現時回來檢查」。
- **提交時**：改了程式卻沒動筆記，提交會被擋下。
- **推送前**：找出還在提已經改名或刪掉的東西、連結斷掉的筆記；程式和筆記都改了的話，請 AI 對照這次改動重讀整篇。

<p align="center"><a href="assets/drift-guard-zh.svg"><img src="assets/drift-guard-zh.svg" alt="三階段維護筆記：寫入時保存決策與限制，提交時檢查筆記是否同步維護，推送前找出過期引用與待確認內容" width="760"></a></p>

哪些可以調鬆、怎麼調，見 [指令參考](docs/指令參考.md)。

### 工具本身怎麼維護

規則有沒有改壞、AI 有沒有照守則做，不能只憑感覺。Lumos 在自己的 repo 每週跑幾種評測：重算舊案子的審查結論、考工具能不能找到該看的筆記、出口語題目看 AI 會不會主動查筆記。這部分是維護 Lumos 用的，裝到你的專案不會自動跑。

---

## 先講清楚

Lumos 不取代工程判斷。筆記可能過時，AI 審查也可能漏看，有紀錄不代表內容一定對。業務取捨、不能回頭的操作，和要不要承擔風險，還是人來決定。

---

## 深入閱讀

[心智模型與機制](docs/心智模型.md) · [接手舊專案](docs/接手舊專案.md) · [指令參考](docs/指令參考.md) · [架構全景](ARCHITECTURE.md) · [SDD 與 Lumos](SDD-vs-Lumos.md) · [設計理念長文](docs/methodology/圖譜即合約-對外論述.md) · [設計演進與決策史](docs/methodology/圖譜即合約.md)

授權：[MIT](LICENSE)。你寫的筆記是你的，Lumos 不主張任何權利。
