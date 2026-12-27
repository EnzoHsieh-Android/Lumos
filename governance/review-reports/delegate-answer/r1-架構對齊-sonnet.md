severity: minor

## F1 — 「是不是代號」改看字面,推翻既有「看登記、不看字面」的做法 ⚠

severity: minor

blocking: 否。只是改了既有判法,沒有另造函式,所以列 minor。

引句:「改看原話是不是只有代號」

file: `scripts/lumos:22020`

`_sa_is_code` 的說明寫明「用 --asked 登記過的一定是(看登記、不看字面)」。
file: `scripts/lumos:22014`

`_sa_only_codes` 的說明又寫明,它只拿來提醒與擋 `--answer`,要不要當成人說過的值看 `_sa_is_code`。

計劃要讓整句話登記的回答不算代號,需求本身合理,但做法是退回看字面。對齊的寫法是把「這筆是整句話登記的」寫成一行登記標記,讀的時候看登記。交給 AI 那種本來就有最後一行,`--as-is` 那種目前沒有。若堅持看字面,要寫明翻掉原本那條理由,並同步改兩處 docstring。

## F2 — 手改壞掉時「整筆不算數」,跟鄰居「原話照算、只丟結構那部分」不同

severity: minor

blocking: 否。錯誤處理方式不一致,結構對。

引句:「反過來,別種標頭底下有這一行也一樣」

file: `scripts/lumos:20562`

選項行對不起來時(`scripts/lumos:22032`),`_so_quotes` 記的是「這筆原話照算,但」,只丟掉 pick;提案同意不成立時也一樣(`scripts/lumos:20554`)。

標頭是「交給AI」時整筆丟掉,還說得通,因為怕被當成同意。「別種標頭底下多了這一行」也整筆丟,會連人真的回過的「照這樣」與原話一起丟掉。應照鄰居只丟那一行,或寫明為什麼這裡要更嚴。

## F3 — 下方行解析出的資料塞進 `answer`,不照既有的分層

severity: minor

blocking: 否。欄位放置不一致。

引句:「放進 `answer` 的 `first`(先照哪個)與 `undo`(怎麼改回來)」

file: `scripts/lumos:20455`

既有的 `answer` 只裝標頭解出來的 `item`、兩態與 `values`。原話下面那幾行解出來的放在 `q` 這一層:`q["asked"]`(`scripts/lumos:20478`)、`q["pick"]`(`scripts/lumos:22025`)。

建議照做成 `q["ai"] = {first, undo}`。寫與讀的句型也照 `_SA_LINES` 收成一份常數,計劃目前沒講這一點。

## F4 — 新旗標的參數檢查放哪、哪些互斥沒有寫

severity: minor

blocking: 否。參數檢查的落點沒交代,不影響結構。

引句:「`--asked` 配 `--as-is` 或 `--delegate` 時,原話是整句話、不拆代號」

file: `scripts/lumos:22112`

現在 `cmd_spec_origin` 的條件是 `answer is None and as_is` 就擋,所以 `--asked --as-is` 要改這一條,它的擋下訊息也要跟著改。
file: `scripts/lumos:22157`

互斥檢查集中在 `_sd_args_bad`。

計劃沒寫 `--delegate` 與 `--as-is` 同時帶要擋,也沒寫只帶 `--delegate`、或配 `--decisions`、`--json` 時要擋。照鄰居應回 2,並放在這兩處。

## F5 — `delegate` 在這份程式裡已經指「概括授權」,新旗標同名反義,既有字表也沒交代用不用 ⚠

severity: minor

blocking: 否。命名問題,沒有另造同功能的字表。

引句:「概括授權不算這種回答:沒有對到哪一題,就沒辦法判改不改得回來。」

file: `scripts/lumos:20525`

`_SO_DELEGATE_PAT` 的註解是「概括授權的說法:不是同意某個值」,裡面有「全權」「無人值守」「代簽」。新的 `--delegate` 指的是逐題交給 AI,而概括授權正好不准用它。

計劃的已知限制說工具看不出概括授權,只靠手冊,但沒提這份既有字表。字表裡的「你決定」「交給你」也會命中合法的單題回答,所以不能整份拿來擋。可以只取明顯概括的那幾個詞來擋或提醒,或寫明為什麼不用。常數旁也該加一句區分兩個 delegate。

## 四問

**1. 分層與依賴方向:一致。** 沒有跨層直呼,也沒有新依賴。寫入沿用 `_so_write_answers` 的鎖與寫後讀回檢查(`scripts/lumos:21924` 一帶)。讀法走共用小函式,建在 `_sd_answers` 上。不可逆判定是 spec-origin 去讀計劃開頭欄位,用既有的 `pq_parse`(`scripts/lumos:16079`)即可;計劃沒點名這支,實作時別另寫解析。

**2. 命名與錯誤處理:大方向一致,有 F2、F3、F4、F5 四處小差異。** 回 2、整份不記、「計劃不動」、壓成一行並換全形字元,都跟 `_sa_answer`、`_sa_shape`(`scripts/lumos:22042`)一樣。擋下訊息多一句「下一步怎麼做」,也符合慣例。

**3. 有沒有第二種做法:沒有引入另一套函式、字表或記錄檔。**
- 風險詞沿用 `_door_one_way_hits`(`scripts/lumos:65531`)。它另兩個呼叫端是 `_e2e_one_way`(`scripts/lumos:65526`)與選擇點排序(`scripts/lumos:115610`)。
- `_e2e_one_way` 是「宣告併機械地板、只能往嚴標」,計劃的「旗標只能擋、不能放行」跟它同向。
- 不可逆的擋法跟 `_pq_rule_problems` 的「標了不可逆的題不能自答」(`scripts/lumos:16233`)一致。交出去的題改記 `自答`,之後那條規則仍然會守。
- 要注意的只有 F1 的判法改變。
- 「最多印 20 題」是新的上限。既有是 `_SO_MAX_PRINT`=200(`scripts/lumos:20277`)加 `_so_print_capped`,實作時建議沿用那支函式。這點不列條目。

**4. 落點:合理,寫進 `Systems/細節出處檢查`,不必另開。** 該篇的邊界明列 `_so_`、`_sd_`、`_sa_` 與 `cmd_spec_origin`(`docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:107`),這次改的全在其中,統計那一行的決策也已經掛在這篇。要撤的 RULE 在同篇第 103 行,作廢時照格式寫 `[status:superseded]` 與 `[被取代:]`。開頭欄位的 `responsibility` 也宜補上「交給 AI」這一類回答。

不對齊共 5 條,其中 major 0 條。
