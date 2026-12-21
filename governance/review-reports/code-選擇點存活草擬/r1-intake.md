# code-選擇點存活草擬 r1 收貨紀錄

- 席位:正確性-sonnet(6 條,major 3)、架構對齊-sonnet(7 條,major 1)。
- 架構對齊席第一次交回的引句寫在程式碼框裡、機械抽不到,退回該席只改引句格式重交(內容、等級未動);存檔取重交版。
- 兩份報告:report-normalize 已是正規化格式;quote-check 全數錨定;refcheck 全部對得上;seat-check 只觀測到「報告沒提凍結快照檔名」(引 file:line 合法)。

## 重現表

| id | 席 | 原報 | 重現 | 結果 |
|---|---|---|---|---|
| c1 | 正確性 | major:條款號依序沒有測試守 | 讀測試:兩支第 2 層測試都只放一份草稿;S8 真跑只數份數 | HIT |
| c2 | 正確性 | major:跳脫與寫回指令引號沒有測試守 | 讀測試:沒有一條餵含換行、控制字元的改壞前後;寫回指令只比對 --point/--plan/--test/--parent | HIT |
| c3 | 正確性 | major:〈需求原話〉AI 署名的條目也標人說的 | 讀 `_choice_draft_origin`:只看 where 字串,拿不到計劃文字 | HIT |
| c4 | 正確性 | minor:草稿父條款與寫回指令實際會做的不一致(Tab 縮排、`--parent S<n>` 佔位、頂層 scope) | 補的測試先紅:Tab 縮排那條在修前印「父條款:S1」 | HIT |
| c5 | 正確性 | minor:收尾統計把沒產出可貼那一行的也算、「(ok)」殘句 | 補的測試先紅:修前印「子條款 1 份」與「沒有父條款候選(ok)」 | HIT |
| c6 | 正確性 | minor:測試名數字開頭、撞名 | 補的測試先紅:`2fa.kt` 得到 `2faLine5Boundary` | HIT |
| a1 | 架構對齊 | major:父條款自動帶、新條款號、子條款那一行自己重算 | 讀碼:`_choice_draft_paste` 自拼那一行、`_choice_draft_next_id` 自算號碼 | HIT |
| a2 | 架構對齊 | minor:存活分流另寫一份 | 讀碼:`_choice_draft_split` 與 `_choice_human_split` 同一套層判斷兩份 | HIT |
| a3 | 架構對齊 | minor:候選來源分派抄一份、候選顯示不限量、排序失敗靜默 | 讀碼:同 `_situation_rule_point_parent` 那段 | HIT |
| a4 | 架構對齊 | minor:第 2 層依據分類另訂判法、沒走〈出處舉證〉 | 讀碼:沒有呼叫 `_so_*` | HIT |
| a5 | 架構對齊 | minor:`okc.ok` 多包一層 try | 讀碼 | HIT |
| a6 | 架構對齊 | minor:又多一支截斷函式 | grep:同一句截斷在鄰居三處各寫一份區域函式 | HIT |
| a7 | 架構對齊 | minor:`_CHOICE_DRAFT_TOP` 與 `_CHOICE_ASK_TOP` 同值兩常數 | 讀碼:只在函式內用,晚綁定可直接用後者 | HIT |

## 先查世界

- 組一 預覽與實際寫入兩套(a1、a3、c4、c5):PRIOR-ART:Terraform 的 plan 由 apply 同一套邏輯產生,官方教學寫明沒存下的 plan 不保證 apply 照做(https://developer.hashicorp.com/terraform/tutorials/state/resource-drift、https://hashicorp.com/blog/detecting-and-managing-drift-with-terraform)。採用:可貼那一行不再自拼,直接拿寫回指令的試插結果;父條款候選與自動帶抽成寫回指令與草稿共用的兩支。
- 組二 測試沒守輸出安全(c1、c2):PRIOR-ART:Python shlex 文件寫明 split 是 join 的反函數(https://docs.python.org/3/library/shlex.html)。採用:寫回指令用 shlex.split 拆回來比對條款文字一字不差;跳脫用含換行、ESC、BEL、行分隔字元的改壞前後逐行驗。
- 組三 依據分類(c3、a4):不查外部,借 repo 既有〈出處舉證〉讀原話那一支(`_so_quote_section`,已處理 AI 署名、註解、日期、空引用)。
- 組四 雜項(c6、a2、a5、a6、a7):不查外部;識別字不能數字開頭是 Kotlin 與 C# 語法本身。

## 去向(全部折入,沒有放行)

| id | 去向 |
|---|---|
| c1 | 折:補「同一次兩份寫同一份計劃 → S4、S5,且各等於寫回指令試插那一行」 |
| c2 | 折:補跳脫逐行斷言(第 2、3 層各一)與寫回指令 shlex 往返斷言 |
| c3 | 折:`_choice_draft_origin` 讀那份計劃,引句要落在 `_so_quote_section` 認的算數原話裡才標人說的;補 AI 署名與對不到兩條斷言 |
| c4 | 折:同 a1;Tab 縮排照實印「寫回指令會擋」;頂層寫回指令帶 `--parent none`;頂層補 [scope:N] 時講明寫回指令不寫它 |
| c5 | 折:收尾改數「可貼的子條款」(試插成功才算);沒候選改印白話原因(`_choice_draft_nocand`) |
| c6 | 折:數字開頭補 Case;同一次撞名加尾碼(第 2、3 層共用一份已用名字) |
| a1 | 折:可貼那一行、條款號、縮排、scope 都照 `_situation_rule_insert` 試插;同一次接著上一份試插全文;刪掉 `_choice_draft_next_id` |
| a2 | 折:`_choice_draft_split` 改叫 `_choice_human_split`,只另分待複核與引項讀不到 |
| a3 | 折:抽 `_situation_rule_point_cands`、`_situation_rule_auto_ok`、`_situation_rule_parent_show`,寫回指令與草稿共用;候選改用 `_situation_rule_cand_list` 限量顯示 |
| a4 | 折:判法借 `_so_quote_section`;分類名稱仍用「AI 定的」(需求原話 Q2 的字) |
| a5 | 折:拿掉 try |
| a6 | 折:截斷收成一支 `_choice_layer_show`,鄰居三處區域函式與草稿都改叫它 |
| a7 | 折:刪 `_CHOICE_DRAFT_TOP`,改用 `_CHOICE_ASK_TOP` |

另順手:〈要人處理的〉與〈AI 草擬〉的存活列抽成 `_choice_survived_rows`(架構對齊席問 3 提到、未列成發現)。

## 改壞驗證(修補後的程式,14 種)

| 改壞 | 結果 |
|---|---|
| 依序排號(不接著上一份試插) | 紅 |
| 拿掉草稿顯示跳脫 | 紅 |
| 條款不加 shell 引號 | 紅 |
| 需求原話不核對人說的 | 紅 |
| 數字開頭不補字 | 紅 |
| 撞名不加尾碼 | 紅 |
| 多條候選也自動帶 | 紅 |
| 試插擋下也算可貼 | 第一次綠 → 補「寫回會擋的不算可貼」斷言後紅 |
| 頂層 scope 不講 | 紅 |
| 頂層用 S<n> 佔位 | 紅 |
| 待複核不另分 | 紅 |
| 沒候選印狀態代碼 | 紅 |
| 縮排不合格照給(試插不帶父條款) | 紅 |
| 第 3 層撞名不記 | 第一次綠 → 補「兩份計劃都引 S1」斷言後紅 |

(「拿掉草稿顯示跳脫」第一次錨點對不準沒跑,另用準確錨點跑一次紅;14 種最後都有測試翻紅。)
