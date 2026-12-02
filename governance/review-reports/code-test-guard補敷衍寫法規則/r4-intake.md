# code-test-guard補敷衍寫法規則 代碼審 r4 收貨紀錄(加開一輪)

三席(正確性-sonnet、架構對齊-sonnet、世界-sonnet,第 4 輪起照規矩多派世界鏡頭)讀同一包 r4-pack.patch;從逐字稿各取最後一則回覆存檔,report-normalize 已正規化、quote-check 全數錨定。正確性、架構對齊 clean;世界鏡頭 4 條:W1(major)、W2–W4(minor)。

## 機械重現(編排者)

| id | 重現 | 結果 |
|---|---|---|
| W1 | 判法②只看 `chain[0][0].startswith(_TG_NR_CHAIN)`,`as` 不在前綴表;`assertThatThrownBy {…}` 起頭 `_tg_call_parts` 拆不出呼叫名 | HIT(讀碼) |
| W2 | dangling 要求鏈是空的,`assertThat(x).as("…")` 鏈不空 | HIT(讀碼) |
| W3 | 取值終點在 `andThen` 停,之後的值不進表 | HIT(讀碼) |
| W4 | JUnit 5.13 版本說明:無效的 @Test 宣告(例如回傳型別不是 void)報成 discovery issue | HIT(席位附 https://docs.junit.org/5.13.1/release-notes/) |

refuted:無。

## 歸因

W1–W3 是有證據的原有漏查(判法照計劃字面,從第一版就這樣,不是修補造成);W4 是訊息措辭依 JUnit 新版變化過時。四條都是漏抓或措辭,沒有誤擋。

## 處置(使用者 2026-12-02 裁「寫進抓不到,不再審 (Recommended)」)

判法不動:W1、W2、W3 寫進 `_TG_LIMITS` 與標準文件「抓不到」(契約測試釘住兩邊一致)、計劃〈天花板〉第 12 條;W4 改 `_TG_WHY` 的 tq/not-run 訊息為「JUnit 5 不會執行(5.13 起記一筆 discovery issue,舊版靜默略過)、JUnit 4 載入時報錯」。放寬判法的評估掛進計劃既有的 REVISIT:2027-03-31(看放行帳,放寬另走設計審)。只動文字、不改判讀,依人裁不再派下一輪。

## 先查世界

- PRIOR-ART:JUnit 5.13 起把回傳值不是 void 的 @Test 方法報成 discovery issue(預設只有 ERROR 等級才中止,其餘記錄後略過)。https://docs.junit.org/5.13.1/release-notes/ ;https://docs.junit.org/6.0.3/running-tests/discovery-issues.html
