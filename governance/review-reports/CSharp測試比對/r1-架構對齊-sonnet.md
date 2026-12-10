severity: major

審查範圍:凍結快照 `r1-snapshot.md`(對應計劃提交 3ab1dad5097b)。對照的是 l3 的 `scripts/lumos`、`configs/ast-grep/`、Systems 節點,以及 l2b 的 `cdd0f361d`(選擇點那批)。

編排者前提兩條都守住了:
- 屬性名全走 `_cs_test_attr_pattern()` 與 `_CS_TEST_ATTR_NAMES`。
- 資料列名單與跳過屬性名單是另一類名字,不算複製。

子一範圍:沒有看到要交代的。

## 問 1 分層與依賴方向:部分對齊,3 處不對

對齊的部分:
- 骨架、候選指紋、放行、`unseen` 的 JSON 形狀、「提醒:」前綴與 `_cl_ok_forward_re`,都沿用既有的。
- 規則包目錄命名 `csharp-test-guard` 照 `<語言>-<用途>`;一篇規則包節點管兩個包,照 `kotlin規則包` 的做法。
- 掃描暫存夾登記進 `_LINT_WT_REG["work"]` 的寫法照 `_choice_scan`(l2b `cdd0f361d:scripts/lumos:83108-83160`)。

不對齊的是下面 F1、F2、F3。另有一件事要先說:Kotlin 的 test-guard 沒有 ast-grep 規則包,是純 Python 文字判讀(`scripts/lumos:58299` 的 `_TG_WHY` 與 `_tg_functions` 一族)。C# 這份是第一個把 ast-grep 掛進 test-guard 的,所以「切法放規則包、判讀留 Python」是新分層。計劃沒繞開閘本身,結構上可接受。

## 問 2 命名與格式:大致對齊,有 3 處差異

- 規則代號 `tq/skip-conditional`、`tq/not-run-tfm`、`tq/data-row-changed`、`tq/file-removed` 與鄰居 `tq/skip-added`、`tq/not-run`(`scripts/lumos:58299-58325`)同款。
- 暫存前綴 `lumos-tg-` 與 `lumos-choice-`、`lumos-lint-` 同款。
- 原因代碼用 `cs-*`,與 Kotlin 的 `tq/too-large` 不同,但計劃已明寫是上級裁定的偏離。
- 差異見 F6(事件種類)、F8(常數名)、F12(同代號跨語言)。

## 問 3 第二種做法:有 3 處是

- 讀 git 物件的方式:F1。
- 「已認得的檔」的宣告方式:F2。
- 「C# 測試檔」的判法:F3。
- 其餘較輕的重複見 F4(讀取額度)、F5(殘骸清理)、F9(樣本自檢)、F10(掃描器參數)、F11(提醒通道)。

## 問 4 落點:大方向對,漏列兩篇

- `Systems/test-guard`:19.7 KB、有 responsibility,放比對判讀、WHY、decision-add,合理。
- `Systems/test-quality-cli`:18.3 KB。範圍 10 要改的標準文件在 `skills/lumos-project-notes/commands/test-quality-standard.md:34`,而該節點的責任文字有「另含…標準文件」,合理。
- `Systems/pitfalls-code-loop`:112 KB、沒寫負責範圍。它確實記了誠實層「沒看」與新增告警閘的順序,放 `_cl_say_*` 與 unseen 合理,但要再往這篇塞內容。
- `Systems/csharp規則包`:l3 主線沒有,只在 l2b 的 `cdd0f361d` 有(11.7 KB)。計劃前提已寫明「那批先合」,不另報。
- 漏列的兩篇見 F13。

---

F1. 新寫一套逐物件串流讀 git 內容,沒用既有的批次讀取
severity: major
blocking: 是 — 引入第二種讀 git 物件並套上限的做法,接手的人要在兩套之間猜
引句:「要另寫逐物件先讀表頭再讀內容的串流讀法」
file: `scripts/lumos:53195`(`_nodehome_cat_blobs_capped`,先問大小、超限不讀、總量上限、截止時間都在這層)
file: `scripts/lumos:58368`(`_tg_read` 已用它)
file: `docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:62`(寫著要用「有上限的批次讀取」)

計劃的理由是既有函式把整批輸出一次收進記憶體。但同一個函式的註解寫明「上限放在批次讀取這一層,不另起查法」。要壓住記憶體尖峰,可以把它分小批呼叫,不必另寫讀取器。選擇點那邊讀原始位元組也走 `_kt_sit_read_many(raw_bytes=True)`(l2b `cdd0f361d` 約 44530 行)。這樣 test-guard 會有三套讀法:`_tg_read`、選擇點的 `_kt_sit_read_many`、新的串流讀。

F2. `.cs` 放進 `_TG_SRC_EXTS`,卻要每個讀它的地方各自繞開
severity: major
blocking: 是 — 「已認得」多出一套宣告(副檔名集合加 `seen_files`),常數本身變成陷阱
引句:「兩處呼叫端各自從 `_TG_SRC_EXTS` 拿掉 `.cs` 再傳」
file: `scripts/lumos:57593`(常數註解寫它是誠實層讀的同一個宣告)
file: `scripts/lumos:57612`(`_tg_kind`)
file: `scripts/lumos:59146`(`_tg_rb_entry`)
file: `scripts/lumos:59313`、`scripts/lumos:88351`(誠實層兩處)

四個讀者都要避開 `.cs`:`_tg_kind` 要在前面分流、`_tg_rb_entry` 另開常數、誠實層兩處各自拿掉。那放進去的作用只剩「看起來有認」。鄰居選擇點的做法是用函式回傳各格自己的副檔名集合(l2b `cdd0f361d:84363` 的 `_choice_seen_exts(rr)`),不是一個大家都要扣的共用常數。

F3. 「C# 測試檔」判法是看內容,而同一次推送的其他地方是看路徑
severity: major
blocking: 是 — 同一次推送輸出裡,「測試檔」有兩套定義
引句:「是不是測試檔看內容:新舊兩版任一邊切得出至少一支測試方法就算」
file: `scripts/lumos:57597`(Kotlin 的 `_tg_kind` 看路徑,用 `_rg_is_test_path`)
file: `scripts/lumos:88259`(`_unseen_files` 用 `_choice_is_test(path, layout)` 判 test/main)
file: l2b `cdd0f361d:scripts/lumos:84238`(`_cs_choice_test_name`,選擇點的 C# 測試檔看名稱)

範圍 9 保留 `_unseen_files` 給 `.cs` 正式碼貼 test/main 標籤,所以同一支 `.cs` 在比對那邊算測試檔、在誠實層那邊可能標成正式碼。計劃寫了看內容的理由(範圍 1),但沒有說明與 `_choice_is_test` 兩套怎麼對得上。

F4. 讀取額度多開三個桶,每個都「與 `_TG_MAX_TOTAL` 同值」
severity: minor
blocking: 否 — 結構沿用既有上限,只是計帳多分了層
引句:「分類用的讀取另有自己的位元組上限(與 `_TG_MAX_TOTAL` 同值)」
file: `scripts/lumos:58368`(`_tg_read` 只有一個 `max_total` 參數)

另有宣告檔累計上限、`consumed` 三個桶。既有只有一個總量上限。

F5. 殘骸清理只認新前綴,共用同一支掃描器的 `lumos-choice-` 不收
severity: minor
blocking: 否 — 結構對,但 `_choice_scan` 產生的兩個前綴只收一個 ⚠ 判不準(鄰居本來就沒清)
引句:「不碰別的前綴(含選擇點的 `lumos-choice-`)」
file: `scripts/lumos:47556`(`_lint_new_clean_stale` 現只認 `lumos-lint-*.sarif` 與 `lintbase-*`)
file: `scripts/lumos:82522`(`lumos-choice-` 暫存夾現在沒人收殘骸)

計劃加了新分支與第三個呼叫點。選擇點的前綴沒清,算舊帳,但順手一起收或明寫為何不收會一致。

F6. 擋下事件把語言寫進事件種類
severity: minor
blocking: 否 — 命名與記帳通道跟鄰居不同,結構沒壞
引句:「對每筆擋下的 C# 候選各記一筆 `blocked-cs-candidate`」
file: `scripts/lumos:46303`(鄰居用 kind=`waived` 加 `extra={"scope","fp",…}`)
file: `scripts/lumos:88459`(`lv["events"]` 這條 `(kind, note)` 通道,「帳由這一層寫」)

鄰居不把語言放進 kind,用 `extra.scope` 區分。計劃另開一條直呼 `_gate_event` 的通道,所以每次擋下會有兩筆事件。

F7. C# 比對沒有「宣告平台」與「生效日」的閘
severity: minor
blocking: 否 — ⚠ 判不準:Kotlin 的比對本來就不看宣告,C# 選擇點才看
引句:「`.cs` 加進比對的副檔名;副檔名大小寫不分」
file: l2b `cdd0f361d:scripts/lumos:84246`(`_CHOICE_LANGS["csharp"]` 的 `declared_by: "config"` 與 `since: _CHOICE_SINCE_CSHARP`)

選擇點對 C# 要專案在設定檔寫明、還要過生效日。這份只要改到含測試屬性的 `.cs` 就比,沒宣告的專案也會被擋。計劃沒寫為什麼不照選擇點。

F8. 時限常數沒點名、值也跟鄰居不同
severity: minor
blocking: 否 — 命名缺口
引句:「`lumos test-guard` 單獨跑(`cmd_test_guard` 現在呼叫 `_tg_analyze` 不帶截止時間)時給 120 秒」
file: l2b `cdd0f361d:scripts/lumos:82673`(`_CHOICE_CLI_SCAN_TIMEOUT = 300.0`)
file: `scripts/lumos:82545`(`_CHOICE_BATCH_SHARE`)

六成、30 秒、120 秒都沒給常數名。鄰居同一個角色是 300 秒,有名字。

F9. 規則包樣本自檢另用專用測試,不掛既有的 `check.py`
severity: minor
blocking: 否 — ⚠ 判不準:計劃有寫理由(沒有型錄),且是已代裁
引句:「自檢用專用測試讀這些標記,不掛 `check.py --choice-pack`」
file: l2b `cdd0f361d:configs/ast-grep/csharp-choice/samples/choice.cs:1-3`(寫著兩個語言共用同一套核對)

樣本標記格式沿用了 HIT/MISS,但自檢程式是第三套(`kotlin-android` 的 bad/good 目錄與 choice 的 `--choice-pack`,再加這個)。

F10. 共用掃描器改成「收規則包名」,但名字仍是 `_choice_*`
severity: minor
blocking: 否 — ⚠ 判不準:共用掃描器本身是計劃選定的前提
引句:「改成收規則包名(選擇點傳 `csharp-choice`、這份傳 `csharp-test-guard`)」
file: l2b `cdd0f361d:scripts/lumos:84380`(`_choice_pack_cfg(lang)` 現在從語言表 `pack_cfg` 取)
file: `scripts/lumos:57593-59340`(`_tg_*` 一族目前沒有任何 `_choice_` 呼叫)

這會多出一條不經語言表的找包路徑。`_tg_` 第一次直接呼叫 `_choice_` 命名空間(`_choice_scan*`、`_choice_decode`、`_ChoiceUnverifiable`、`_CHOICE_*`),但沒有重新命名的計畫。

F11. 「只提醒」另立 `notes` 清單與分級表,現況表卻說沒有只提醒通道
severity: minor
blocking: 否 — 印出函式有沿用,資料形狀與分級來源是新增的
引句:「只有一級:進候選,專案把新增告警閘設成 block 就擋」
file: `scripts/lumos:47759`(`("warned", "作弊比對 N 條候選只報不擋")`)
file: `scripts/lumos:89641`(`_cl_say_lint_guard_notes` 已印 warn 模式候選與空樹起點候選)
file: `scripts/lumos:58328`(`_tg_cand` 的記錄形狀,notes 另用 `{file,line,rule,message}`)

專案層級的 warn 與 no_baseline 這兩條「只印不擋」已存在。新增的是依規則逐條決定擋或提醒,所以現況表那句不精確。`notes` 與 `candidates` 兩種記錄形狀要不要統一,計劃沒說。

F12. 同一個 `tq/` 代號在 C# 的級別與意思跟 Kotlin 不同
severity: minor
blocking: 否 — ⚠ 判不準:計劃〈用詞與出處〉已寫是刻意的
引句:「共用 `tq/` 代號跨語言意思不同」
file: `scripts/lumos:58299-58325`(`_TG_WHY` 現以規則為鍵,一律擋)

`tq/assert-weakened`、`tq/test-removed` 在 Kotlin 擋,在 C# 只提醒,`tq/test-removed` 語意也不同。放行檔只認規則加路徑,沒有語言維度,日後查放行紀錄要靠副檔名猜。

F13. lands_in 漏了兩篇實際家
severity: minor
blocking: 否 — 落點缺漏,不影響結構
引句:「強殺(SIGKILL、休眠判死)留下的殘骸由 `_lint_new_clean_stale` 收」
file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:54`(about_code 為 `scripts/lumos`,正文 87 行起提到 `_lint_new_clean_stale`、`_LINT_WT_REG`)
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:95`(`_choice_scan` 的整批與逐檔 PITFALL)

`_lint_new_clean_stale` 與 `_LINT_WT_REG` 的說明在 `Systems/pitfalls-lint-adapter`,`_choice_scan*` 的說明在 `Systems/規格閘`,兩篇都沒進 lands_in。另外 `Systems/pitfalls-code-loop` 沒有 responsibility 欄位,新增內容前建議先補。

---

不對齊共 13 條,其中 major 3 條(F1、F2、F3)。

另外:l2b 的 `_RULEPACK_SAMPLE_RE` 在 `cdd0f361d` 裡定義了兩次(`70303` 只認 Kotlin、`84537` 才是語言表衍生版),後者蓋掉前者,計劃的描述成立,但那是選擇點那批自己的重複定義。

我的暫存目錄已用編排者給的字面指令刪除。
