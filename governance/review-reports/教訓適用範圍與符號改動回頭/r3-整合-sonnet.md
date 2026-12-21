severity: major

整合與知識同步鏡頭,第 3 版修訂稿。差異檔和全文都讀完了。指令都用 `python3.14 scripts/lumos … --help` 驗過,函式、常數用 Grep/Read 對過原始碼。repo 只讀,臨時檔沒有留下。

## 固定席逐條判

- **筆記內容閘**:不影響。lesson-hints 自己一套容器和開關,不碰前綴提醒與 wording 提醒的容器。`t_note_tags_hints_isolated` 和 `t_note_wording_isolated` 的斷言只看另兩組「照常」,多一組不會讓它們紅。
- **記憶過期清掃**:不影響唯讀合約。新段落只印不寫,提醒句放在框外,跟該節點「下一步移到框外」那條 KEY 一致。「不負責記憶該寫什麼」那句和新功能衝突,設計已列入範圍 4 要改。
- **存量漂移守衛**:不破壞既有 WHY。「推送閘只擋 c1」「判不了算要處理、唯一例外是 RULE 撤除條件」兩條,新增 changed 一律只列出,屬於補第二個例外。下面第 7 條補充該 WHY 的出口清單有漏。
- **lumos-cli-lifecycle ★INVARIANT★**:不影響。再注入只覆蓋 sentinel 之間的 body,改範本只動 body。

## findings

1. **S12 表態指令照現在的 CLI 打不出來**
severity: major
blocking: 是——預期值表的指令 rc 2,驗收會照表跑到失敗。
段落:〈預期值表〉S12 與〈驗收條款〉S12。
引句:「成立的一行跑 `lumos drift ack <節點> <行號> --kind changed --note 看過`」
問題:`drift ack` 沒有 `--note`,必填的是 `--reason`。條款 S12 寫的 `lumos drift ack <節點> <行號> --kind changed` 也漏了必填的 `--reason`。
佐證:file: `scripts/lumos:109935` 是 `dra.add_argument("--reason", dest="dr_reason", required=True)`,整個 ack 子命令沒有 `--note`。`--help` 的 usage 是 `--reason DR_REASON`。

2. **借用的選擇點函式改了,已存的指紋會靜默全部失效,沒有守衛**
severity: major
blocking: 是——這是本案獨有的跨功能耦合,設計沒有機械守衛,也沒在被借函式的家節點留註記。
段落:〈做法〉4 的 Kotlin/Java/C# 切法與指紋。
引句:「兩支都不動,本案只借層級計算、宣告樣式與剝註解。」
引句:「改正規化或分隔方式要升版本常數。」
問題:設計只規定「自己改正規化才升 `_CHANGED_FP_VERSION`」。本體範圍來自 `_kt_sit_levels`、`_KT_SIT_HDR_KW_RE`、`_CS_HDR_KW_RE`、`_choice_strip`、`_strip_c_comments`。這些函式是選擇點功能在維護的,會被別案改動,有三個跡象:
- `_kt_sit_hdr_is_class` 註解記著 r1 到 r3 多輪修補。
- `_KT_SIT_CACHE_SCHEMA = 3` 標著「宣告頭判法改了」。
- `_CHOICE_LANGS["csharp"]["strip"]` 另有 C# 專用的剝法。

別案一改,本案的本體範圍就變,所有已存的 `when-changed` 指紋跟著不符,下一次碰到那支檔的推送整批被點名。S8 到 S10 只比同一版程式碼下「改前改後」的相對關係,抓不到「同一段文字的指紋值跨版本漂移」。
佐證:
- file: `scripts/lumos:75206` 的 `_drift_py_names` 註解寫「抽法任何一次改動就把 `_DRIFT_M1_DEFS_SCHEMA` 加一」,並由 `t_drift_m1_defs_cache` 釘輸出雜湊。同一個專案對同類風險已有先例,本案沒有照做。
- file: `scripts/lumos:50342` 的 `_KT_SIT_CACHE_SCHEMA` 與 `_kt_sit_hdr_is_class`(`scripts/lumos:50352`)可看出這些函式的改動頻率。
- 落點只有 3 篇,選擇點那一側的家節點沒被列入。

3. **changed 的表態期限沒有決定,文件現有的「30 天失效」說法對它不成立**
severity: minor
blocking: 否——只影響只提醒類的靜默時間長短,不造成擋或漏擋。
段落:〈做法〉5 推送判定。
引句:「`drift ack --kind changed` 的表態照既有能扣」
問題:`_DRIFT_EXPIRING_KINDS = ("probe", "retire")` 決定 `--tracked-in` 能不能用、30 天期限、doctor 的失效行。changed 不在裡面,所以 `drift ack --kind changed` 的表態永久有效(直到那一行文字改掉)。`--tracked-in` 也會被擋(「只給 probe/retire 用」)。
設計沒說 changed 要不要加進這個元組。同時 `04-自檢與健康.md` 寫「回頭條件與撤除條件的照留…30 天後失效」,changed 是回頭條件,文件會對它說錯。
佐證:file: `scripts/lumos:74261`、`scripts/lumos:76665`、`scripts/lumos:76837`、`skills/lumos-project-notes/commands/04-自檢與健康.md:17`。

4. **文件改動清單漏了「預設擋下」的敘述與 scan 的種類列舉**
severity: minor
blocking: 否——文件措辭,但三個月後的接手者會照文件相信 changed 會擋。
段落:〈範圍〉9。
引句:「條件鍵清單出現的每一處加 `when-changed`」
問題:加鍵之後,下列敘述對 changed 變成錯的,清單沒點名:
- 「事件發生那次推送會被點名、預設擋下」:出現在範本鐵則 4 和 `SKILL.md:90`。
- 「推送時條件已經成立,那次推送會被漂移檢查擋下」:出現在 `03-寫回圖譜.md:113`。
- `04-自檢與健康.md:13` 的 `drift scan` 種類列舉(probe/retire/count):changed 會多出一段輸出。

設計只改了存量漂移守衛那條 WHY。
佐證:file: `scripts/templates/graph-discipline.md:60`、`skills/lumos-project-notes/SKILL.md:90`、`skills/lumos-project-notes/commands/03-寫回圖譜.md:113`、`skills/lumos-project-notes/commands/04-自檢與健康.md:13`。

5. **「照 `_drift_born_annotate` 的既有做法」對 changed 做不到,原函式把種類寫死**
severity: minor
blocking: 否——只少一行「生來成立」說明。
段落:〈做法〉5 最後一條。
引句:「新寫就成立的照 `_drift_born_annotate` 的既有做法加」
問題:這支函式第一步 `todo = [f for f in findings if f.get("kind") in ("probe", "retire")]`,changed 發現會被整批略過。要標就得改它,設計沒列。改了之後,`_drift_born_one` 會在歷史提交上對每個出生版本重新算指紋。Python 檔要走語法樹,一支主程式約 7.5 秒,而 `_DRIFT_BORN_MAX_COMMITS` 允許多個提交,時間預算沒有估。
佐證:file: `scripts/lumos:76275`、`scripts/lumos:76246`。

6. **scan 的分兩次呼叫沒說怎麼切行,照現狀會重複列出**
severity: minor
blocking: 否——scan 輸出重複或種類標錯,不影響推送。
段落:〈做法〉5 最後一條。
引句:「scan 把含 changed 的行與其他行分開,各呼叫一次」
問題:`_drift_probe_scan` 沒有「只收含某鍵的行」的參數。只能靠 `extract` 傳過濾包裝。預設的 `_probe_lines` 會把 changed 行也算進第一次的 `probe` 呼叫。包裝要在回傳的第二個值(寫在不評估的地方的行)也過濾,否則兩次呼叫會把同一批 `probs` 各列一遍。`kind` 在函式裡只用來判斷是不是 `retire`,changed 傳進去只是標籤。
佐證:file: `scripts/lumos:75939` 到 `scripts/lumos:75972`、`scripts/lumos:79022`。

7. **「三處都在 `_drift_check_core`」數少了一處**
severity: minor
blocking: 否——只影響〈不做〉與條款對既有出口的敘述,實作照既有行為不會錯。
段落:〈範圍〉7、〈不做〉。
引句:「算不出範圍事件,三處都在 `_drift_check_core`」
問題:進條件判定之前還有第四個會擋的出口:`_drift_check_c` 在 `isinstance(base, tuple)` 時(推送範圍起點算不出來)直接把原因放進 `unknown`,block 模式 rc 1,不管筆記裡有沒有 `when-changed`。這個出口不在 `_drift_check_core` 裡,設計的「既有出口不改」清單和 S11 的預期值沒涵蓋它。三個月後有人看到起點算不出、只有 changed 行的推送被擋,會以為違反「changed 不會擋」。
佐證:file: `scripts/lumos:78060`。

8. **「跟 `_drift_gone_text` 同一口徑」會把 2 MB 上限和 LFS 指標檢查帶進來**
severity: minor
blocking: 否——只會讓大檔判不了,不會多擋。
段落:〈做法〉4 讀檔。
引句:「跟 `when-gone` 的 `_drift_gone_text` 同一口徑,不用 `_drift_decode` 的替代字元解碼」
問題:`_drift_gone_text` 內部寫死 `len(b) > _DRIFT_GONE_MAX_BYTES`(2 MB),且會拒絕 Git LFS 指標檔。設計只說要給 `_read_raw` 加上限參數。照字面「同一口徑」去重用解碼函式,新上限 8 MB 與 32 MB 就失效,7 MB 的主程式仍判不了。設計也沒決定要不要照 when-gone 拒收 LFS 指標檔(LFS 裡的 `.kt` 內容是 ASCII 指標,符號找不到,條件會誤判成立)。
佐證:file: `scripts/lumos:75615` 到 `scripts/lumos:75625`。

9. **`_scannable` 剝不掉 `>` 區塊,設計對現有函式的描述不實**
severity: minor
blocking: 否——只造成罕見誤點名,還是只提醒。
段落:〈做法〉3 判 type。
引句:「先用既有 `_scannable` 剝掉開頭欄位裡 `|-`、`>` 這類文字區塊」
問題:`_scannable` 的正規式只認 `|` 與 `|-`。我實跑:`description: >`、`>-`、`|+`、`|2` 底下縮排的 `  type: feedback` 都沒被剝掉。S4 只釘 `|-`,所以綠。type 是 project、但 description 用 `>` 寫、區塊裡剛好有一行 `type: feedback` 的記憶,會被點名。
佐證:file: `scripts/hooks/claude/memory-sweep.py:491` 到 `scripts/hooks/claude/memory-sweep.py:494`。

10. **Python 上限 8 MB 對本 repo 主程式只剩一成的餘量,也沒參照既有的 4 MB 先例**
severity: minor
blocking: 否——超過只會判不了、不擋;記憶體尖峰是隱患。⚠ 記憶體倍數取自既有註解,沒有實測
段落:〈做法〉4 讀檔、〈誠實界線〉。
引句:「Python `_CHANGED_PY_MAX_BYTES = 8 MB`(主程式 7 MB 進得來」
問題:
- `scripts/lumos` 現在 7,034,018 位元組,離上限約 1 MB。再長大一點,本 repo 最常被綁的那支檔所有 `when-changed` 都變成判不了,設計沒有為這個懸崖寫回頭條件。
- `scripts/test_lumos.py` 是 16 MB,一開始就判不了。
- 既有 `_DRIFT_M1_PARSE_MAX_BYTES = 4 MB` 的註解寫「尖峰記憶體約原始碼 100 到 280 倍」,設計只量到約 100 倍(764 MB),上限 8 MB 在 280 倍時約 2.2 GB。

佐證:file: `scripts/lumos:78116`。

11. **RETIRE-IF ① 的「抽樣被照做補上」,治理帳裡量不出來**
severity: minor
blocking: 否——撤除條件寫了但無法判斷,會變成沒人驗的死條件。
段落:RETIRE-IF 第①條。
引句:「或抽 10 次觸發裡被照做補上 `[不適用:]` 的不到 2 次(提醒沒人理)」
問題:兄弟提醒(tag-hints、wording)寫進治理帳的 hinted 事件只有 `check`、`rules`、`lines`、`notes` 四個計數,沒有筆記路徑、行號或提交編號。設計說 lesson-hints 照同一套記,所以事後無從對回「哪一行被補了」。〈範圍〉1 沒要求這個事件多存識別資料。
佐證:file: `scripts/lumos:64689`(wording 的 `extra`)、`scripts/lumos:64351`(tag-hints 的 `extra`)。

12. **範本自己的示範行會觸發新提醒,`[觸發:]`、`[applies:]` 在文件裡沒有定義**
severity: minor
blocking: 否——文件措辭,但抄範本示範行的人會立刻吃到提醒。
段落:〈範圍〉4。
引句:「PITFALL 列常用選填加 `[applies:]` 與 `[不適用:]`、RULE 列加 `[不適用:]`」
問題:
- 範本表下的示範行 `PITFALL:分派入口收到空清單會靜默成功 [出處:…] [根因:…] [test:…]` 沒有 `[觸發:]`、`[applies:]`、`[不適用:]`,正是新提醒會唸的形狀。設計只說「表下加一句寫法」,沒說改示範行。
- `reference.md`〈鍵的意思〉段沒有 `[觸發:]` 和 `[applies:]` 的定義(只在「可以寫多次」那句提到 applies)。新提醒叫人補的正是這兩個鍵,範圍 9 只加 `[不適用:]`。

佐證:file: `scripts/templates/graph-discipline.md:48`、`skills/lumos-project-notes/reference.md:403`。

13. **引用的圖譜裁定,同一篇的 skip 清單有一項和本案同類**
severity: minor
blocking: 否——只是 PRIOR-ART 的引用不完整。
段落:PRIOR-ART 第②項。
引句:「2026-07-07 圖譜〈先問世界_存量掃描裁定〉已把 Doorstop 式 suspect 語意列為該做的中型項」
問題:那篇裁定的 suspect 計劃是 Verification 的 Systems 摘要雜湊(`governance/link-stamps.json`、`stamp clear`),不是程式符號指紋。同一篇 skip 清單有「code 檔 sha 引用(天天 suspect 必噪)」。本案雖然綁的是符號本體,設計沒對照這一項,也沒說跟那個尚未建的 link-stamps 機制是並存還是取代。
佐證:file: `docs/lumos-toolchain-knowledge/Projects/先問世界_存量掃描裁定.md:69`。

## 已讀、無 finding 的部分

- **〈做法〉1(動作字表)**:字表本身、小句切法、真 bug 字樣,以及主程式與記憶清掃兩份逐字複本的守衛做法(`t_r5path_hooks_verbatim` 的 AST 取原始碼比對),跟既有守衛一致。
- **〈做法〉2(lesson-hints 接線)**:
  - `_note_shape_eval` 現有 `hints`、`tags`、`slots`、`relaxed`、`wording` 五個容器參數,跟設計描述吻合。
  - `_note_shape_mode_parse(text, key, label)` 與 `_NS_TAG_MODES` 吻合。
  - `check=lesson-hints` 命名與 `tag-hints`、`wording` 一致。
  - `[不適用:]` 加進 `_SLOT_KEYS` 與 `_SLOT_REPEATABLE` 不會讓現有筆記改判:全 repo 除了本計劃沒有任何 `[不適用:` 字樣,而且鍵名 3 字,過得了 `_SLOT_KEY_RE` 的 12 字上限。
  - `t_slots_single_table` 的「範本鍵 ⊆ `_SLOT_KEYS`」檢查會過。
- **〈做法〉5、6 的接線表**:
  - `_PROBE_KEYS` 目前五個鍵、`_probe_parse`、`_probe_check_value`、`_probe_value_err`、`_retire_lines`、`_slot_retire_err` 的呼叫關係都對得上。
  - 其他直接呼叫端(`_ns_revisit_cond_viol`、`_revisit_all_lines`、`_drift_exam_load_probes`、74686 行的 status 判斷)吃預設鍵表就會自動收 changed,沒有別處寫死五個鍵。
  - `drift fix` 要登記的五張表(`_DRIFT_FIX_KINDS`、`_DRIFT_FIX_SELF_JUDGED`、`_DRIFT_FIX_ALLOWED`、`_DRIFT_FIX_KIND_ARGS`、`_DRIFT_FIX_COMPUTE`)完整。
  - `--kind` 的錯誤訊息 `c1/c2/c3/c4/c5/c6/count/changed` 仍含測試釘的子字串 `c1/c2/c3/c4/c5`。
  - `drift ack --kind` 的 `choices` 讀 `_DRIFT_KINDS`,自動收新種類;`drift fix` 的 `--kind` 是自由字串,要靠說明字串補。
- **〈範圍〉3、〈做法〉3 的記憶清掃接線**:`_Clock`、`_body`、`Tally`、`cross_check` 的前插、`_emit` 框外的下一步、`--dir` 旗標,以及 RETIRE-IF 裡 `python3 scripts/hooks/claude/memory-sweep.py --dir <記憶目錄>` 這串指令都存在可用。
- **〈實務隱患〉**:`anchor approve` 存在;`memory-sweep.py` 與 `test_lumos.py` 都在基準線(16 項)。
- **回退、依據來源**:對照過的引用(09-30 報告的 8/20、3/20、2/30、665/2,685 與 `append`、`env` 誤報、〈範圍(G)〉、三篇 Projects 節點)都存在。
- **提醒對推送閘的影響**:提醒只印、不進違規清單、不改回傳碼,對 `note_shape.gate` 現有行為沒有影響。

共 13 條 finding,最嚴重等級 major,其中 blocking 是的有 2 條(#1、#2)。
