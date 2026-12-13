# r2 收貨紀錄(2026-12-11)

第 2 輪審的是第 1 輪折入後的計劃(凍結快照 `r2-snapshot.md`)。首輪前掃只在第 1 輪做,這一輪派工前重跑了機械排乾:引用檢查 4 條全存在、模糊措辭掃描沒掃到、實務隱患節存在。

## 收貨三道

四席(正確性、邊界、整合、架構對齊)報告從逐字稿存檔:`report-normalize` 全部已正規化;`refcheck` 全 ok;`seat-check` 只有觀測提醒。`quote-check --spec r2-snapshot.md`:邊界、架構對齊兩席全數錨定;正確性席 9 句裡 1 句、整合席 7 句裡 1 句錨不到——

- 正確性席 F5 的引句在引句裡又包了一層「」,被機械收貨截成不到 10 字(原句在快照〈實務隱患〉「逾時就照「算不出來」擋下請人明講」)。不改席位引句;這條發現由編排者機械重現(下表 c5)。
- 整合席 F6 的引句「重用既有條款 c」不到 10 字下限(快照〈範圍〉7 統計行裡確有這幾個字)。不改席位引句;這條發現由編排者機械重現(下表 i6)。

帶處置清單的那一筆帳用全數錨定的邊界席。

## 機械重現表

編號:c=正確性席 F、e=邊界席 F、i=整合席 F、a=架構對齊席 A。

| id | 席位原編號 | 重現 | 怎麼試的 |
|---|---|---|---|
| c1 | 正確性 F1 | HIT | 讀 `scripts/lumos` 的 `_waive_origin_tty` 與 `_situation_rule_point`:沒有終端時來源記 ai、只檢查有帶同意原話,不看內容;r2 快照的擋下訊息寫出旗標名 |
| c2 | 正確性 F2 | HIT | 對 r2 快照 WHY「不選」與〈範圍〉4 末條:一句說不再問人、一句說同意照舊必要;上游原文「判成第 2、3 層的存活不問人,直接補子條款或測試」跟轉述不同 |
| c3 | 正確性 F3 | HIT | 讀 r2 快照〈範圍〉4:帶旗標而守的測試算不出來的分支沒寫 |
| c4 | 正確性 F4 | HIT | `grep -n "shadowed" scripts/lumos`:被遮的定義行不在拒絕清單;拒絕順序讓 tab 縮排案先中「有上層」 |
| c5 | 正確性 F5 | HIT | `sed -n '/^def _choice_seg_fill/,/^def /p' scripts/lumos`、`grep -n "_CHOICE_TESTS_UNKNOWN" scripts/lumos`:逾時不丟例外、守的測試雜湊標成不明,結果會像過期或待複核 |
| c6 | 正確性 F6 | HIT | `grep -n "def t_situation_rule_point" scripts/test_lumos.py`:既有測試寫回時沒有判讀也沒有缺口裁定,新的那一道之下會被擋;r2 快照沒列 |
| c7 | 正確性 F7 | HIT | `sed -n '/^def _choice_layer_deps/,/^def /p' scripts/lumos`:第 1、2、4 層依據含計劃條款全文,寫回一條後全變待複核;r2 的統計量不到 |
| c8 | 正確性 F8 | HIT | 讀 `_CHOICE_PUSH_FIX` 的過期那一句:過期的條件是殺掉它的測試沒有任何條款綁;r2〈回退〉寫成無條件 |
| e1 | 邊界 F1 | HIT | 讀 `_situation_rule_insert` 既有續行判法(行首是空白或 tab 的緊接非空行都算);照 r2 快照內容區塊定義手算席位給的輸入(`1. [S1]`、縮 2 格續行、`2. [S2]`):插入點落在 S1 與續行之間 |
| e2 | 邊界 F2 | HIT | 讀 `_clause_rows_noindex`:用空的測試索引,綁定狀態不會是綁了 |
| e3 | 邊界 F3 | HIT | `python3.14 -c` 載入正規式實測席位的說法:`_NOGO_ITEM_RE` 只收行首 0 到 3 個半形空白,全形空白開頭比不到;r2 的拒絕原因沒定先後 |
| e4 | 邊界 F4 | HIT | `sed -n '91155,91170p' scripts/lumos`:冪等檢查之後還有工作目錄與平台檢查,之後才算 existing |
| e5 | 邊界 F5 | HIT | 讀 r2 快照 REVISIT 行:「五個數」是第 1 輪的殘留 |
| e6 | 邊界 F6 | HIT | 同 c2 |
| e7 | 邊界 F7 | HIT | 同 c7 |
| e8 | 邊界 F8 | HIT | 照 r2 快照內容區塊定義手算席位給的輸入(有收尾、裡面一行頂格的圍欄):插入點落進圍欄,訊息講成沒有收尾 |
| i1 | 整合 F1 | HIT | 同 c7;另讀 `docs/lumos-toolchain-knowledge/Projects/選擇點存活回指條款_計劃.md` 的 WHY「標待複核只影響提示文字,擋不擋本來就不看層」 |
| i2 | 整合 F2 | HIT | `grep -n "_situation_rule_point_target" scripts/test_lumos.py`:三處直接呼叫、其中 C# 幾個入口的比對取回傳最後一格 |
| i3 | 整合 F3 | HIT | `grep -rn "situation-rule --point" skills/ scripts/lumos`:手冊另一列、`HELP_WHEN` 兩條、C# 技能文件都有提,r2 的同步清單沒列 |
| i4 | 整合 F4 | HIT | 讀路線計劃〈不做〉:「AI 判層只決定提示句與要不要問人,不改擋不擋」跟新的那一道方向相反,r2 沒列同步 |
| i5 | 整合 F5 | HIT | 讀手冊第 4 層放行前那一列:要先反證;r2 的擋下訊息直接指去放行 |
| i6 | 整合 F6 | HIT | `sed -n '20166,20168p' scripts/lumos`:situation-rule 的去重鑑別子是時間加條款編號,同提交上兩筆重用同一條會併成一筆 |
| i7 | 整合 F7 | HIT | 讀 r2 快照〈範圍〉7:重用時的 `parent` 寫「它的上層」,沒說是直接上層還是頂層上層 |
| a1 | 架構 A1 | HIT | 讀 `_nogo_skip_lines`:內容起點用全形算 2 格的呼叫法;r2 快照寫「相同」但自己用預設(全形算 1 格) |
| a2 | 架構 A2 | HIT | `grep -n 'partition("#")' scripts/lumos`:`_choice_layer_item_md` 還有一處行內拆法 |
| a3 | 架構 A3 | HIT | 讀 `_situation_rule_args_problem` 與入口:既有的值檢查在被呼叫端、入口只放互斥;既有拒絕訊息以「計劃沒動」收尾 |
| a4 | 架構 A4 | HIT | 同 e4 |
| a5 | 架構 A5 | HIT | `grep -n '"via"' scripts/lumos`、讀 `_GOV_FIELD_TYPES`:帳上既有的來源欄叫 via,欄名都寫全字 |
| a6 | 架構 A6 | HIT | 讀 `_spec_trace_scope` 的呼叫處(包例外)與 `_render_gov_choice` 底下各行各一支小函式 |

沒有重現不到的發現(refuted 0 條)。

席位「觀察」與「判準」分開驗:
- 正確性席 F1 的觀察對(AI 代跑補旗標就過);判準交人裁——使用者 2026-12-11 裁「照建議」:照既有信任原則放行、單獨統計、擋下訊息不直接教人補旗標。
- 整合席 F1 建議另記一欄待複核——採用(`gap_pending`)。
- 架構席 A5 建議 `parent`、`gap` 也改名——只採來源欄改名 `via`;`parent` 的值是條款編號、新條款自己的編號既有欄位已在用,`gap` 用字不用層號是因為人裁定的缺口不一定有判讀,理由寫進計劃〈範圍〉7 與〈用詞〉。
- 架構席三個 ⚠(兩套續行判法並存、父條款與缺口怎麼傳進鎖內、第五處自己組現場)不是發現:前兩個折入時順手定了(續行認法一致、走既有的 meta),第三個寫進〈不做〉。

## 先查世界

- PRIOR-ART:縮排與續行一組(e1 e3 e8 a1;這一組第 1 輪也有 major,連兩輪)——查 CommonMark 的段落續行文字與程式插入清單項的坑。規格:清單項裡一段文字的續行可以不縮到內容欄(段落續行文字,俗稱懶續行),只對段落有效;討論串與實作回報都指出巢狀清單配懶續行是實作分歧與插入出錯最常見的地方。採用:讀端與寫端都把緊接清單項的縮排續行算成那個清單項的,跟既有寫回一致;插入後照舊自驗。來源 https://spec.commonmark.org/0.31.2/#paragraph-continuation-text 、 https://talk.commonmark.org/t/bad-interaction-between-laziness-rule-and-ordered-lists/9085 、 https://talk.commonmark.org/t/trying-to-understand-parsing-of-list-item/4132 。排除:自己重寫一份完整的 Markdown 清單解析(零依賴下做不完整,討論串顯示連成熟實作都互相不一致)。
  方向:對 — 用清單的位置表示父子、照 CommonMark 的內容欄與續行規則讀,是文件工具的通行做法(sphinx-needs 的清單轉需求 https://sphinx-needs.readthedocs.io/en/stable/directives/list2need.html 、CommonMark 清單項規則 https://spec.commonmark.org/0.31.2/#list-items );兩輪被點的都是規則沒照規格定全,不是這個形狀走不通。換成行內標記或階層編號會動到全工具認條款的鍵,代價更大。
- PRIOR-ART:待複核一組(c7 e7 i1)——不上網查:是本專案上游計劃已經定過的事([[Projects/選擇點存活回指條款_計劃]] 的 WHY:依據一變就丟掉判讀會重判約 n²/2 次),第 1 輪折入新機制時沒對到;折法是照上游。
- PRIOR-ART:AI 代跑一組(c1 c2 e6)——第 1 輪已查存活分類的文獻(見 r1-intake.md);「工具驗不了人有沒有真的同意」這件事沒有另查:本工具的信任原則(不防 AI 刻意偽造,只讓它看得出來)是專案自己的定位,使用者 2026-12-11 就這一題裁了「照建議」。
- PRIOR-ART:C# 候選來源(使用者 2026-12-11 補充)——不上網查:原因是本專案 C# 平台第一版不做逐測試覆蓋([[Projects/CSharp選擇點回指_計劃]]),替代來源是本專案既有的範圍提示([[Projects/條款回指範圍_計劃]]);使用者裁「照建議」。dotnet 的逐測試覆蓋(coverlet 一類)是另一個功能,不在這份。
- PRIOR-ART:同步清單、命名、檢查位置、統計一組(c3 c4 c5 c6 c8 e2 e4 e5 i2 i3 i4 i5 i6 i7 a2 a3 a4 a5 a6)——不上網查:全是本專案既有慣例與既有文件的對位。

## 處置

29 條全部折入(folded),放行 0、重現不到 0。新增機制(範圍候選來源、`gap_pending` 欄)的「不加為什麼不夠」寫在計劃〈審計修正紀錄〉。
