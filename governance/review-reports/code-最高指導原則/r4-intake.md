# 第 4 輪收貨紀錄(複看第 3 輪的修補,另加一席上網對照業界)

兩席都是 claude-sonnet-5-6(從逐字稿核對)。報告存自逐字稿最後一則回覆。沒有動過 repo。單家族視角:沒有派別家模型。
單reviewer F6 牽涉一個還沒處理的缺口,倉庫公開,所以標題、依據位置與說明改寫成不含入口的描述,引句沒改;原文交給協調者另開卡。其他一字未改。
單reviewer F1 的引句裡面又有一層引號,工具只截到前半段、字數不足而錨不到;那一句確實在測試檔的說明裡,而且這一條我自己重現了,照收。

## 重現

| 編號 | 席 | 結果 | 怎麼重現 |
|---|---|---|---|
| c29 | 單reviewer F1 | HIT | 載入輔助函式,把四列的「單次略過」在「不可」與「不適用」之間對調,四次都沒有紅 |
| c30 | 單reviewer F2 | HIT | 開檔看:定義說「不適用」是本身不擋,那兩列自己又寫會擋 |
| c31 | 單reviewer F3 | HIT | 守則前面放一行行首的行內三反引號,修前誤紅、修後不紅;圍欄裡放一行像開頭的,修前照綠、修後紅 |
| c32 | 單reviewer F4 | HIT | 提示文字裡寫到略過變數,被讀成雲端真的有設 |
| c33 | 單reviewer F5 | HIT | 兩種呼叫寫法都讀不到 |
| c34 | 單reviewer F6 | HIT | 讀程式確認那一段有例外;沒有實推 |
| c35 | 世界 F1 | HIT | 雲端健檢那一步後面加上「失敗也算過」,讀出來跟原本一樣;審查員試的另外兩種改法沒有自己重跑 |
| c36 | 世界 F2 | HIT | 跟 c30 同一件 |
| c37 | 世界 F3 | HIT | 原話加粗、逗號換頓號,修前都認不得;修後連只抄後半句都認得 |
| c38 | 世界 F4 | HIT | 開測試檔看,只讀主程式與推送前掛鉤 |

歸因:c30、c31(誤報那半)、c32、c36 是第 3 輪的修補造成的;其餘修之前就有。

機檢:test-gap 單reviewer-sonnet#F1,F3,F4,F5
機檢:stale-text 單reviewer-sonnet#F2,F6
機檢:test-gap 世界-sonnet#F1,F3
機檢:stale-text 世界-sonnet#F2,F4

## 分組與修法

1. **手寫的登記對不出真假**(c29、c30、c32、c33、c34、c35、c36、c38;第四輪有這一組):這兩欄是第 2 輪修補時加的,不是任務要求的內容。連兩輪換補法都還有洞,所以不再補,把「單次略過」「雲端再查」兩欄、只為它們寫的比對與說明整個拿掉。協調者 2026-12-28 裁定,由程式產生的做法另開一張卡。
   - 其他欄用同一把尺看過:只有「有沒有漏列、有沒有空格」說得出哪支測試會紅。其餘的欄在表頭標「(人寫)」,沒標就紅;表前面寫明能不能略過、雲端查不查以程式為準。
   - 少掉的比對都是這張卡自己新加、還沒進主線的,沒有動到既有檢查。
2. **文字比對的漏抓與誤報**(c31、c37):比抄本時只留文字與數字,前後半句各比一次;圍欄的開頭與收尾照 Markdown 規格認。

全部折入,沒有放行。c34 在這份改動裡的錯話已經拿掉,背後的缺口在另一張卡。

## 先查世界

- 組 1 PRIOR-ART: OpenSSF Scorecard 的檢查說明由一份資料檔產生,明講不准直接改產生的那份;Kubernetes 重產一次、有差異就紅。採用它的前提是有一份程式讀得到的資料,現在沒有,所以這裡先拿掉、另開卡做。https://github.com/ossf/scorecard/blob/main/CONTRIBUTING.md https://cos.googlesource.com/third_party/kubernetes/+/refs/heads/release-R129/hack/lib/verify-generated.sh
  方向:換 — 手寫一份再用另一份手寫的去比,擋不住同一個人寫錯兩次;業界是產生,不是比對。https://github.com/ossf/scorecard/blob/main/CONTRIBUTING.md https://github.com/marcalexiei/eslint-doc-generator
- 組 2 PRIOR-ART: CommonMark 規定反引號圍欄開頭那一行不能再有反引號、收尾要同一種記號而且不比開頭短(我開了規格原文核對);改寫過的近似重複要另一類工具,這裡抓不到、照實寫在原則篇。https://spec.commonmark.org/0.31.2/#fenced-code-blocks https://arxiv.org/abs/1711.04705

preflight-4: ran
