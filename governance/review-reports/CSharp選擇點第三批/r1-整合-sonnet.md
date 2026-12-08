severity: minor

這一席站在三個月後接手的 C# 消費專案開發者的位置。我找不到會讓實作者做出壞系統的洞,下面 6 條都是 minor。每一條都附了實跑或讀碼的撞牆步驟。實驗在臨時目錄做,用 1de82654f 的舊包對比新包,做完已刪。

## 守衛面:既有處置紀錄會怎樣(逐項回答你的問題)

- **行指紋不受型錄影響**:`_choice_fp` 只算「檔名加那一行與前後各 2 行的原文」,跟哪一列、哪個壞法無關。所以 39 行從別的壞法換成呼叫類壞法,指紋不變,紀錄照樣對得回去。
- **對回去的規則是設計**:第一次計劃的 S24 就寫了「型錄新增一列讓它挑到 API,推送不擋」。
- **各種既有處置的後果**:
  - 放行過的行:`_choice_disposition` 開頭 `if waived: return "waived"`,不看壞法內容。
  - 殺掉過、而且殺掉它的測試仍被條款綁著的行:照舊算「殺掉」。
  - 「存活」而且不是依覆蓋判的行:帳上 `new_sha` 跟這次不同,就當沒紀錄重跑。
  - 「跑不出結果」的行:一律重跑。
- **這批計劃沒講的後果**:這 39 行的新壞法在已經「放行」或「殺掉」的專案上永遠不會被跑。這是 finding 1。

## Findings

**finding 1:守衛面沒回答「既有處置會怎樣」,「換題」的說法不準**
severity: minor
blocking: 否。照 spec 實作不會做出錯的行為,只是計劃對這個風險類沒給交代。
- spec 位置:〈實務隱患〉守衛面那條和〈既有列優先〉。
- 問題:計劃只說「原本的壞法換成 API 壞法、原本那個不再出場」。實際上放行、殺掉的行是原樣保留,新壞法根本沒有出場。
- 撞牆步驟:消費專案有一行 `if (t.TotalMinutes > 30)`,舊包挑 `CS-1`。當年放行時理由寫「等價」。升級後這一行改挑 `CS-78`(`TotalMinutes` 換 `Minutes`)。因為行指紋沒變,`choice-points` 顯示「已放行」,`choice-kill` 不跑它。那個「等價」理由就蓋到一個完全不同的壞法上。
- 佐證:
  - file: `scripts/lumos:85314`(`if waived: return "waived"`)
  - file: `scripts/lumos:85321`(殺掉且仍被綁就是 killed)
  - file: `scripts/lumos:85322`(只有「存活」才比 `new_sha`)
  - file: `scripts/lumos:85652`(`waived`/`killed` 算 done,不跑)
- 另外,[[Systems/csharp規則包]] 新增的 PITFALL 寫「舊壞法的帳對不上」。這句跟引擎行為不符,放行與殺掉其實對得上。
- 建議:守衛面補一句「放行與殺掉的行會原樣保留、新壞法不會在這些行上再跑;只有存活的行會重跑」,PITFALL 那句同步改。

**finding 2:「沒有 API 搶 API」只在語料上成立,而且測試只比樣本**
severity: minor
blocking: 否。計劃已承認 API 類照等級表處理,這裡只是說法超出證據。
- spec 位置:〈既有列優先〉「沒有一行是 API 搶 API」和「界線由測試釘住(API 只准搶較低等級的列)」。
- 撞牆步驟:改動行 `var b = items.Where(i => i.A > 0).Distinct().ToList().Single();`。舊包挑 `CS-21`(`Single` 換 `First`),新包挑 `CS-104`(拿掉 `Distinct()`)。新錨點在左邊,同類別取最左,就把既有 API 列搶走了。我用舊包 1de82654f 和工作樹引擎各跑一次 `choice-points` 得到這個結果。
- 另一個證據:`t_cs_choice_b3_existing_rows_first` 的「API 搶 API」那一條只掃 `samples/*.cs`,不是任意輸入。
- 建議:把「0 行」改成「語料與樣本 0 行,但構造得出」,並附這個例子。這也是 REVISIT 3% 門檻該一併涵蓋的形狀。

**finding 3:第 3 級三列的「已知漏網形狀」清單不完整**
severity: minor
blocking: 否。形狀罕見,語料 0 行。
- spec 位置:〈既有列優先〉最後一段。
- 撞牆步驟:改動行 `if (items.Length > 0) while (ok) total -= a;`(兩層沒大括號的巢狀)。舊包挑 `CS-1`,新包挑 `CS-83`,同一級的搶行。規則只擋「直接包住它的那一句」。
- 沒中的形狀:我試了 `for (…) total += …;`、`lock (this) total += a * 2;`、`foreach … if … total += x;`、`do total += a; while (a > b);`、`else total -= a;`,都沒有被搶。
- 建議:漏網清單補「沒大括號的陳述兩層以上巢狀」,或寫明「已知漏網不只這三種」。

**finding 4:README.en.md 還寫「69 in total」,而且沒有任何守衛**
severity: minor
blocking: 否。只影響文件正確性。
- spec 位置:範圍 4、驗收 S5。
- 撞牆步驟:`grep -n "69 in total" README.en.md` 在第 345 行命中。範圍 4 與條款 S5 只談 README.md,`t_cs_choice_b3_docs_synced` 也只讀 `README.md`。落地後 README.md 寫 114,英文版還是 69,測試照綠。
- 佐證:file: `scripts/test_lumos.py:172676`。
- 其他舊號我 grep 了 README、README.en、docs、`skills/`、`Systems/`、`Verification/`。剩下的「69 列」都在上一批與地基計劃的歷史紀錄裡,可以不動。
- 建議:範圍 4 補 README.en.md 的 C# 那條,S5 測試順手也讀它。

**finding 5:第二批計劃的決策 d3 沒列 S5,實作已照這個漏法落地**
severity: minor
blocking: 否。第三批計劃自己範圍 3 已寫清楚;問題在第二批計劃那邊。
- spec 位置:範圍 3 括號與〈實務隱患〉「第二批計劃的條款文字還寫 69 列」。
- 問題:實際落地的 d3 只寫「S1、S2、S7、S8 等…69 列與不得出現 CS-76 兩條」。沒有條款 S5(「`CS-48` 起的列類別只有 API、SBR」),但 `CS-81`、`CS-82`、`CS-83` 已經是 UOI 與 AOR。
- 佐證:`t_cs_choice_biz_no_new_vocab` 已改成 `CS-48` 到 `CS-75` 共 22 列,條款文字沒跟上。
- 建議:d3 補「S5 的 `CS-48` 起改為 `CS-48` 到 `CS-75`」。
- 另外,第二批計劃的 S4(「`CS-48` 起的列跟其他列命中同一個節點是 0 對」)我拿新舊樣本用 ast-grep 逐節點比過,沒有新舊配對,仍成立。

**finding 6:語料數字混了專為新列造的探針與樣本,而且回頭條件很難觸發**
severity: minor
blocking: 否。
- spec 位置:〈既有列優先〉的 1.9%、14%,以及 RETIRE-IF 範圍 1 與 REVISIT 2027-02-08。
- 問題:我把卷證 `steal/pts-old.txt`、`pts-new2.txt` 按來源拆開:
  - 搶行 39 行裡,28 行來自 `src/probe*` 和 `src/samples`(這些檔本來就是為新列造的),真實專案只有 11 行。
  - 真實專案(eShop 加 eShopOnWeb,舊包 1647 行有壞法)的搶行率約 0.67%,新增有壞法的行約 8%。
  - 計劃寫的 1.9% 與 14% 是混合值,不是對消費專案的預測。
- 回頭條件的問題:RETIRE-IF 要求「某一列的壞法有 10 個以上」才判。以探針的密度推算,冷門列(`CS-120` `AddMonths`、`CS-112` `Except` 這類)八週內很難湊到 10 個。上一批那條「沒有任何消費專案有事件就順延八週」也沒有搬進來,所以可能一直不判。
- 建議:數字註明來源組成,回頭條件補「事件不足就順延」和下限。

## 其他逐項表態

- **一次推送多跑多久**:計劃用「有壞法的行多 14%」乘「中位數 43 秒」,方向合理。每趟上限是 `_CHOICE_MAX_MUTANTS = 30` 和 `_CHOICE_MAX_SECONDS = 1800`。以中位數 43 秒算,30 個約 1290 秒,在時限內;但最長 144 秒的壞法會讓時限先到。計劃只寫「調每趟上限」,沒寫這兩個常數,屬於可補的精度,不構成 finding。另外編不過約佔 7%(嚴格變體約 10%),每個都要人寫「不適用」放行,〈逃生口〉有提到,但沒估算量。
- **新列在 `choice-points`、`choice-layer` 的呈現**:
  - `choice-points` 只印列號、類別和前後原文,沒有業務問題。
  - 業務問題在存活判讀材料裡:`_choice_layer_item_md` 印出型錄「為什麼行為不同」那欄,45 列都是「問…」開頭,夠盲判代理用。
  - 實跑確認 `CS-78`、`CS-97`、`CS-84`、`CS-102` 在我的測試專案上都挑得到、輸出格式正常。
- **列號重編連號**:除上面的 README.en,沒有發現還在引用舊的原型編號的文件或治理帳。`CS-76` 在第二批計劃 REVISIT 已改成「新編號」。
- **驗證筆記 FACT**:第 143、144 行對得上卷證。第 145 行寫「硬門表 114 個壞法;統計樣本是其中 105 個」,已經修成正確版本。
- **〈不做〉的回頭條件**:`++`/`--`、泛型方法名都是日期型 REVISIT(2027-03-08),doctor 到期會唸,會觸發。
- **守檔筆記 [[Systems/csharp規則包]]**:about_code 加了 `choice-batch3.cs`、列數 114、樣本改八支,與實際一致。除了 finding 1 提到的那句 PITFALL,沒有其他不符。
- **風險類**:
  - 併發、資源:無,因為這批只加靜態資料,不加執行期程式。
  - 回滾:列號不重用靠撤號行,〈回退〉逐項可行。
  - 效能:規則多 45 條,掃 818 檔 7 秒變 8 秒,可接受。
  - 金流、對外、不可逆:無。壞法只套在本機暫存的工作副本。
  - 守衛面:見 finding 1 與 2。
- **前掃交審清單**:
  - 第 1 到 3 項:對得上卷證,屬於出處缺失,我不再重列。
  - 第 4 項:驗證筆記的 105 已改。
  - 第 5 項:即 finding 5。
  - 第 6 項:不構成矛盾,八週從上線日起算,不是從今天起算。

最嚴重 severity 是 minor,blocking 共 0 條。

相關路徑:
- /Users/enzo/harness/lumos-csharp-choice-b2/README.en.md
- /Users/enzo/harness/lumos-csharp-choice-b2/scripts/lumos
- /Users/enzo/harness/lumos-csharp-choice-b2/scripts/test_lumos.py
- /Users/enzo/harness/lumos-csharp-choice-b2/docs/lumos-toolchain-knowledge/Projects/CSharp型錄與業務選擇點_計劃.md
- /Users/enzo/harness/lumos-csharp-choice-b2/docs/lumos-toolchain-knowledge/Systems/csharp規則包.md
