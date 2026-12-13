severity: major

這份回退節有兩處跟程式不符,另外完全沒處理新舊版本混用。整體退不退得掉:四題與旗標在本 repo 內可以退。消費專案混用新舊工具的情況,上線前要補規則。

## 入口清單與退回或版本不一致時的行為

我在 `scripts/lumos` 找到的、會讀寫表態或題目表的入口如下:

| 入口 | 位置 | 遇到退回或版本不一致時 |
|---|---|---|
| 寫側 `_dispositions_validate` | `scripts/lumos:86096` | 題目表沒有的 id 整檔回 2、一個都不寫 |
| 樣板 `_dispositions_template --carry` | `scripts/lumos:96038` | 只迴圈跑題目表現有的題,舊帳裡多出的 id 靜默丟掉 |
| 讀側 `_dispositions_verdict` 的 `_one` | `scripts/lumos:95787` | 只核題目表裡「適用」的題,帳上多出的 id 完全不看 |
| 缺表態時的舊題號提示 | `scripts/lumos:95955` | 對退掉的 id 也會講「屬於這次沒有出題的棧」,這句話不對 |
| `_codeloop_read_dispositions` | `scripts/lumos:86461` | 只取該分支最後一筆事件,不驗 id,也沒有工具版本或題表指紋 |
| `_lens_dispositions_lines` | `scripts/lumos:80445` 一帶 | 照帳列出所有答案,不管 id 在不在題目表 |
| `gov --stats` 按 id 彙總 | `scripts/lumos:19858` | 退掉的 id 永遠留在統計裡 |
| `recall-miss`、`--covers`、`_backing_mark` | `scripts/lumos:97237`、`29534`、`97135` | 對未知 id 回 2 或略過。這四題沒有 `needs_backing`,不受影響 |
| `.lumos/config.json` 的 `stack_questions` | `scripts/lumos:45379` | 只有整道閘的 `gate`(all、high-only、off)與行數門檻,沒有逐題開關 |

## 逐節

- 摘要、為什麼、用詞、範圍 1、不做、實務隱患、依據來源:已讀,無 finding。
- 範圍 2:兩處程式引用屬實。呼叫點確實在 `_dispositions_validate` 迴圈裡、手上有題號。讀側 tension 的形狀函式確實帶 `check_evidence=False`(`scripts/lumos:95889`)。
- 預期值表、驗收條款:已讀,無 finding。
- 回退、舊否決比對:見下列 finding。

## Findings

1. 回退節,在途分支那句與程式不符。
   - 問題:讀側根本不會因為「帳上有退掉的 id」而擋下,只有重新送整份舊檔時,寫側才擋。
   - 佐證:
     - 我在程序內載入 `scripts/lumos`,把 `cs-async` 從題目表拿掉再呼叫。`_dispositions_validate({"cs-async":…})` 回 `['cs-async:不是題目表裡的 id']`。
     - 改用 `_dispositions_template(carry=True)` 時,輸出只剩 `cs-data`、`cs-cache`,`cs-async` 被靜默丟掉,其餘答案照帶並標 `carried`。
     - 所以「不帶 `--carry`」這個指示不必要,而且會把其他題的答案全部丟掉重答。正確做法是照常 `--carry`,或從表態檔刪掉那四個鍵。
     - 缺表態時的舊題號提示(`scripts/lumos:95955`)會對退掉的 id 講「題組換過了」,文字對不上退回情境。
     - 驗收條款與殺傷力都沒有任何一條驗證「退回後帳上舊 id 不壞讀側、樣板、統計」。
   - 引句:「寫側會擋;要重產表態樣板(不帶 `--carry` 的舊答案)」
severity: minor
   - blocking: 否,退回不會因此卡死,只是指示錯誤、多花重答的工。

2. 回退節與在途分支那條,完全沒處理新舊版本混用。
   - 問題:消費專案的 `scripts/lumos`(掛鉤與 CI 用)和裝在本機的 `lumos`(寫表態用)版本可以錯開,spec 沒有任何對策。
   - 佐證:
     - 掛鉤與 CI 直接跑 `$REPO_ROOT/scripts/lumos`(`scripts/hooks/pre-push:217`、`.github/workflows/ci.yml:412`)。掛鉤檔裡也寫明「掛鉤與 scripts/lumos 分開複製,版本會錯開」(`scripts/hooks/pre-push:514`)。
     - 情況 A:讀側新、寫側舊。讀側要求四題,舊版寫側卻回「不是題目表裡的 id」。開發者得知道改用 `python3.14 scripts/lumos code-loop dispositions` 才答得了。缺表態的訊息沒有指這條路。
     - 情況 B:讀側舊、寫側新。舊版讀側只迴圈題目表,四題與證據限制靜默不生效,而且沒有任何提醒。
     - 帳事件(`scripts/lumos:86432`)沒有記工具版本或題表指紋,事後分不出「舊工具沒問」和「問了沒答」。
     - `LUMOS_VERSION` 是粗標籤、不隨內容 bump(`scripts/lumos:277`),只提醒不擋。
     - 同一張表態閘節點已有先例(`棧別提問表態閘.md` 第 88 行的 RULE):帶新欄位的事件舊版會整筆略過,所以推上主線後各台機器都要 `lumos update`。這份計劃沒有寫對應的 RULE 或檢查。
     - 「已排除」只講同版本內的情境,沒涵蓋版本錯開。
   - 引句:「已排除:題目表改動本來就這樣(`--carry` 帶過舊答案,新題留空要人答),不另開過渡期」
severity: major
   - blocking: 是,上線與退回都會讓消費專案在版本錯開時,出現「擋下但答不了」或「新規則無聲失效」兩種狀態,spec 要先補規則(升級順序或版本檢查,再加一條對應的 RULE)。

3. 回退節,「只拿掉證據限制」沒有處理它造成的後果。
   - 問題:旗標一拿掉,S3、S4 的測試立刻紅,條款還綁著它們。測試總檔要重簽,spec 只提到整包還原要簽。
   - 佐證:
     - 帳是只追加的。拿掉旗標那段期間,這四題可以用 `path:line` 答並寫進帳。
     - 日後再把旗標加回來,這些分支的最後一筆表態讀側全擋(`_one` 的新判斷)。
     - 這條路可以重答(沒有死鎖),但回退節沒寫「重加旗標前要先清點帳上用 `path:line` 答的分支」。
     - 回退節也沒說只拿掉旗標時,S3、S4 與其 `[test:]` 綁定要怎麼處理。
   - 引句:「刪掉四題的旗標,題目照留(退回一般檢核題,`path:line` 也收)」
severity: minor
   - blocking: 否,可由後續步驟補回,不是無法退回。

4. 回退節,整包還原的清單漏了條款與計劃狀態。
   - 問題:清單只列「這份計劃的條款測試」,沒說條款 S1 到 S4 本身、計劃 `status`、`lands_in` 的處置。
   - 佐證:
     - 專案規定筆記裡的 `[test:]` 綁定要存在(`[[Projects/筆記測試綁定要存在_計劃]]`),只拿掉測試、條款還在就會讓推送前的閘擋下。
     - 清單也沒列 C# 型錄 `skills/csharp-idioms/checks-catalog.md` 的改寫。範圍 3 雖然包含它,回退節沒逐項點名。
   - 引句:「拿掉四題與 `test_evidence` 旗標、判斷那支小函式、兩側呼叫點、範圍 3 的文件句子與全表 id 守衛的四個 id、這份計劃的條款測試」
severity: minor
   - blocking: 否,補寫清單即可。

5. 已通過代碼審的在途分支,補答這四題會讓留痕失效。
   - 問題:證據只收 `test:`,而且測試必須在被推版本的樹裡 `git grep` 找得到。分支原本沒有送兩次的測試時,要補答就得新增測試檔,等於在代碼審通過之後又改了程式。
   - 佐證:
     - 留痕有效性只豁免「中間只動簿記檔」(`_codeloop_record_valid` 的說明,`scripts/lumos:86715`)。新增測試檔不是簿記檔,所以留痕、凍結判定都會因此失效,要重新過審。
     - 這比其他題(可以指向既有程式行)重得多。
     - 退路只有答 `todo` 附 Issue,spec 的〈在途分支〉段沒提這條成本。
     - 這項我是從程式註解與設計推斷,沒有實際造分支重現,標 ⚠。
   - 引句:「證據必須是 `test:<名>`;證據寫成 `path:line` 的,表態寫入時就擋,推送前讀治理帳時也擋」
severity: minor
   - blocking: 否,有 `todo` 附 Issue 的出口,只是成本被低估。

6. 退回判準與統計口徑對不上。
   - 問題:`gov --stats` 的每題計數會把 `--carry` 帶過來的重複紀錄再算一次,分子分母都被灌水。
   - 佐證:`scripts/lumos:19862` 只有 `backing` 的統計排除 `carried`,`satisfied`、`na`、`todo` 的計數沒排除。
   - 影響:
     - RETIRE-IF 寫的是「na 的筆數多過 satisfied 加 todo」,REVISIT 的 2027-02-28 重判也是照這個數。
     - 退掉的 id 會永遠留在統計裡,沒有「已退役」標記,不影響擋不擋,但會讓日後重判的人看到過期資料。
   - 引句:「上線後八週內四題在所有接入專案合計零觸發,或答 na 的筆數多過 satisfied 加 todo」
severity: minor
   - blocking: 否,只影響回頭判斷的口徑。

## 固定席逐條判

- 棧別提問表態閘節點(KEY 第 32、33、34 行):不影響。設計沒有改讀寫的資料流向,只多一個題目旗標和判斷函式。「只讀治理帳最後一筆」「寫側形狀壞整檔不寫」這些行為都沿用。但第 88 行那條「新舊工具混用要 `lumos update`」的 RULE,這份設計沒有比照處理,見 finding 2。
- 棧別提問表態閘節點的 `gov --stats` 那行(第 37 行):不影響行為本身,但口徑問題見 finding 6。
- 效能檢核目錄節點:不影響。這份設計只加四列題目 id 對照,不改它宣稱的「權威菜單」定位。

## 實務隱患鏡頭

- 資安、併發、資料遷移、不可逆操作:無,理由同 spec 的說法。新增的只是題目表和形狀判斷,不寫檔、不連網、不刪東西。
- 版本錯開造成的新舊讀寫:有,見 finding 2。
- 在途分支與代碼審留痕:有,見 finding 5。
- 只加不能撤的帳:帳是只追加的,id 退掉後舊紀錄永留,但讀側不會因此壞(finding 1 已驗證),只留統計殘影(finding 6)。

我的暫存目錄已刪。

退回在本 repo 內走得通,但版本混用完全沒設計,而且回退節對在途分支的說法與程式不符。
最高等級:major
