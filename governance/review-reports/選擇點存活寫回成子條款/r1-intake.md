preflight-4: ran

# r1 收貨紀錄(2026-12-11)

## 首輪前掃(便宜代理,固定清單四項)

- 未定義的詞:補進〈用詞〉——人裁寫回、殺傷力驗證、離開碼、鎖內、統計列。
- 壞引用:0。
- 範圍自相矛盾 3 處,直接修真檔(凍結前):
  - 預期值表 S5 第 3 案夾具:「放經過 S1 與 S3 的覆蓋回指」→「先照 S4 第一案寫出 S1 底下的子條款 S3 並提交,再放經過 S1 與 S3」(原寫法夾具裡沒有 S3)。
  - 自動帶父條款的印字:「唯一經過的條款」→「這份計劃裡經過這一行的條款都歸在這一條」(子條款歸併後不一定只有一條經過)。
  - `parent_src: existing` 沒有產生路徑 → 補進範圍(重用既有條款時記這個值)。
- 機械宣稱驗語意:7 條全部成立(`_clause_sha` 不含縮排與 scope、`_CLAUSE_LEAD_RE` 容許行首空白、帶 point 的人裁事件不免預期值表列、`_choice_reach_valid` 的判法、插入後自驗三項、鎖內重讀、C# 走同一條 `--point` 路徑),沒有改到核心裁定。

## 收貨三道

四席(正確性、邊界、整合、架構對齊)報告:`report-normalize` 全部已正規化;`quote-check --spec r1-snapshot.md` 全數錨定;`refcheck` 全 ok;`seat-check` 只有觀測提醒(派工單列的測試總檔與手冊沒被每席提到),不擋。

## 機械重現表

編號:c=正確性席 F、e=邊界席 F、i=整合席 F、a=架構對齊席 A。

| id | 席位原編號 | 重現 | 怎麼試的 |
|---|---|---|---|
| c1 | 正確性 F1 | HIT | `grep -n "reach_clauses_truncated" scripts/lumos`:`_gate_event_fit` 超過 4096 位元組從尾端丟 reach_clauses 並記旗標;r1 計劃沒讀這個旗標 |
| c2 | 正確性 F2 | HIT | `grep -n '"coverage": False' scripts/lumos`:C# 語言列不做逐測試覆蓋,不會寫 reach 事件 |
| c3 | 正確性 F3 | HIT | 讀 r1 快照〈用詞〉內容區塊定義(遇空行即停)對照「上層」定義(空行不打斷):空行後的既有子條款在新行插入後會換上層 |
| c4 | 正確性 F4 | HIT | 讀 r1 快照〈用詞〉父條款候選:「換成它的上層」只換一層,而且沒寫候選要過父條款合格條件 |
| c5 | 正確性 F5 | HIT | 讀 r1 快照〈用詞〉上層的字面定義與〈範圍〉1 的堆疊做法:散文行夾在中間時兩者結果不同 |
| c6 | 正確性 F6 | HIT | 讀 r1 快照 RETIRE-IF:「擋下後改用 none」帳上沒有事件可數;重跑走重用既有條款時來源變 existing |
| c7 | 正確性 F7 | HIT | `grep -n "_GOV_FIELD_TYPES" scripts/lumos`:上方註解要求新欄位登記型別;r1 計劃沒寫登記,`parent_on_reach` 兩種情況沒定義 |
| c8 | 正確性 F8 | HIT | 讀 r1 快照:內容欄只寫了 `- ` 與 `1. ` 兩例,`10. `、`-   ` 沒定義 |
| e1 | 邊界 F1 | HIT | `grep -n "def _ns_indent" scripts/lumos`:既有函式對全形空白與不換行空白有定義;r1 計劃自己寫的縮排寬度沒定義這兩種 |
| e2 | 邊界 F2 | HIT | 逐條對 r1 快照〈驗收條款〉與〈範圍〉5:重用既有條款、覆蓋不明、守的測試算不出、`parent_on_reach` true 與 null、鎖內重驗、自驗拒絕、已縮排父條款都沒有條款 |
| e3 | 邊界 F3 | HIT | 讀 r1 快照內容區塊定義:區塊尾遇空行即停,父條款底下的圍欄內有空行時插入點落在圍欄裡 |
| e4 | 邊界 F4 | HIT | 讀 r1 快照〈用詞〉上層:只比縮排大小,不看內容欄;縮 1 格會被當上層,三層巢狀沒定義 |
| e5 | 邊界 F5 | HIT | `grep -n "寫回規格" scripts/lumos`:那個數來自 choice-kill killed 事件,跟 situation-rule 事件不同母體 |
| e6 | 邊界 F6 | HIT | 同 c6 |
| e7 | 邊界 F7 | HIT | 讀 `_situation_rule_insert`:編號=全文最大號加一,刪掉最後一條後編號會重用;`_choice_reach_valid` 不看計劃內容 |
| e8 | 邊界 F8 | HIT | 讀 r1 快照〈範圍〉3:`--parent` 值只寫「S<n> 或 none」,大小寫、補零、全形、沒帶 `--point` 沒定義 |
| i1 | 整合 F1 | HIT | 同 c2;r1 的 S6 後半要 C# 自動帶出,只能靠手塞帳 |
| i2 | 整合 F2 | HIT | 同 c1 |
| i3 | 整合 F3 | HIT | 同 c6 |
| i4 | 整合 F4 | HIT | 同 e5;重用既有條款的事件也會被算進去 |
| i5 | 整合 F5 | HIT | 同 c7;另 `lumos situation-rule --help` 與〈依據來源〉缺 spec-trace 上層、插後自驗兩列 |
| i6 | 整合 F6 | HIT | 同 e4、c8 |
| a1 | 架構 A1 | HIT | `grep -n "_NOGO_ITEM_RE\|def _nogo_skip_lines\|def _ns_indent" scripts/lumos`:清單記號、內容欄、縮排寬度專案已有一套;r1 計劃另寫 |
| a2 | 架構 A2 | HIT | `grep -n 'rsplit("#S"\|"#S"' scripts/lumos`:`_choice_scope_route1`、`_choice_layer_plans` 各自行內拆「計劃#條款號」,r1 會是第三份 |
| a3 | 架構 A3 | HIT | 讀 `_situation_rule_point_target`:算了範圍但沒回傳;`_choice_seg_fill` 要的守的測試與帳的輔助資料 r1 沒交代從哪來 |
| a4 | 架構 A4 | HIT | 讀 `_situation_rule_point_check`:試插沒帶父條款;r1 沒寫新函式的回傳形狀 |
| a5 | 架構 A5 | HIT | `lumos context Systems/guard-kill --brief`、`Systems/棧別提問表態閘 --brief`:兩篇都不管人裁寫回這一段程式,落點對不上 |

沒有重現不到的發現(refuted 0 條)。

席位「觀察」與「判準」分開驗的結果:架構席 A1 建議直接重用 `_nogo_skip_lines`——觀察對(有既有算法),判準不照收:那支函式只收行首 0 到 3 格而且被版本測試釘住原始碼雜湊,改它等於動〈不做〉清單的判法;改成重用 `_ns_indent`、另開小函式算內容欄、加一支對照測試守兩邊記號集合一致。架構席 ⚠「規格閘那篇筆記是否拆開」不是這份的發現,寫進〈不做〉。

## 先查世界

- PRIOR-ART:縮排與內容欄一組(c3 c5 c8 e1 e3 e4 i6 a1)——查 CommonMark 規格的清單項、tab 與空行定義。規格:子區塊要縮到清單記號之後內容開始的那一欄才屬於那個清單項;tab 在判結構時當成 4 格定位;空行只認只含半形空白或 tab 的行,清單項可以含空行。採用:上層與內容區塊都照內容欄判、空行不打斷;寫端只收半形空白(tab 與其他空白各家算法不一,列為排除不拿來排版)。來源 https://spec.commonmark.org/0.31.2/#list-items 、 https://spec.commonmark.org/0.31.2/#tabs 、 https://spec.commonmark.org/0.31.2/#blank-lines 。不採自己另定一套縮排規則。
- PRIOR-ART:截斷清單一組(c1 i2)——查「清單被截斷時能不能照它做決定」。做法一致:截斷的回應結構上仍合法、不會報錯,要看明確的不完整標記,看到就拋錯或停下決定,不拿殘缺資料當完整(Notion API 結果上限案例 https://dev.to/flarecanary/notions-api-now-caps-pagination-at-10000-results-your-fetch-all-rows-sync-is-silently-4j99 ;Vonage Reports API 的 TRUNCATED 狀態 https://developer.vonage.com/en/reports/guides/how-to-handle-pagination )。採用:清單不完整一律擋下請人指定,也不拿它判「不含」。沒查到叫這個做法的正式標準名稱(查的詞:truncated list fail closed incomplete data)。
- PRIOR-ART:需求缺口一組(使用者 2026-12-11 補充,折入時新增機制)——查存活壞法怎麼分類再處置。文獻:沒殺掉的壞法分不出是等價還是難殺,人工分一個約 15 分鐘、約 45% 是等價(Schuler 與 Zeller https://www.st.cs.uni-saarland.de/publications/files/schuler-icst-2010.pdf );MutDafny 人工把 284 個存活分類、77 個指出規格太弱( https://arxiv.org/html/2511.15403 );實務工具把存活分成缺案例、斷言太弱、等價、走不到、不穩定,最後設計留給人( https://tessl.io/registry/testland/mutant-survival-triage )。採用:先分層、只有缺口那兩層才寫條款,AI 的分層只免帶旗標、人的同意照舊必要。「規格缺口」這個分類名稱在這些來源裡沒有現成的對應詞(最接近是「缺案例」),本專案的四層是自己定的([[Projects/選擇點存活回指條款_計劃]])。
- PRIOR-ART:C# 沒有逐測試覆蓋一組(c2 i1)——不上網查:原因是本專案 C# 平台自己的決定([[Projects/CSharp選擇點回指_計劃]] 明講不做逐測試覆蓋),不是世界做法的問題;折法是把計劃寫實(C# 只能人指定父條款)。
- PRIOR-ART:帳欄位、統計口徑、撤除條件、介面形狀一組(c6 c7 e2 e5 e6 e7 e8 i3 i4 i5 a2 a3 a4 a5)——不上網查:全是本專案既有慣例的對位(欄位型別表、鄰居函式的回傳形狀、每支檔有家),依據在程式與圖譜。

## 處置

27 條全部折入(folded),放行 0、重現不到 0。新增機制(`--gap` 旗標與三個帳欄)的「不加為什麼不夠」寫在計劃〈審計修正紀錄〉。
