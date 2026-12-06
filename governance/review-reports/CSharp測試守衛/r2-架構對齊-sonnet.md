severity: major

整體像是同一個團隊的人照鄰居的樣子寫的。最大的結構偏離是 F1:誠實層的步驟自己再跑一次比對引擎。其餘都是命名與格式不一致,或只寫了「要共用」卻沒點名要借哪支既有函式。

## 問 1:分層與依賴方向

大致對齊,有一處跨層直呼(F1)和三處「只寫共用、沒點名函式」(F2、F5、F7)。

**對齊的部分**
- 規則包放 `configs/ast-grep/csharp-test-guard/`,樣本放 `samples/`,判讀留在 `scripts/lumos`。這跟 `configs/ast-grep/csharp-choice/` 與 `kotlin-choice/` 的放法一致。
- C# 分流前先套 `_RULEPACK_SAMPLE_RE`。選擇點那批已讓它由語言表衍生(`/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:84537`)。
- 結果檔整套借 `_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result`、語言表 `run_env` 與 `_kill_run(extra_env=…)`(l2b `scripts/lumos:29635-29726`、`84295`),沒有另寫讀法。
- 比對骨架照 Kotlin 走 `_tg_changes`、`_tg_start`、`_tg_cand`、`_lint_new_guard`、`lint-waive`。
- `_cl_say_lint_guard_notes` 的「提醒:」前綴與 `_cl_ok_forward_re` 轉印規則,跟既有寫法一致(`/Users/enzo/harness/lumos-csharp-l3/scripts/lumos:89641`)。

**不對齊的部分**
- F1:誠實層自己再跑一次比對引擎。
- F2:掃描器共用只點到兩個函式,不夠。
- F5:`--json` 的 `unseen` 與 `error` 鍵形狀對不上。
- F7:讀檔、二進位判斷、結果夾沒有點名既有函式。

### F1:誠實層步驟自己跑比對引擎
severity: major
blocking: 是 — 之後有三個入口(`cmd_test_guard`、`_lint_new_guard`、`_codeloop_unseen_step`)各自能跑 `_tg_analyze`,時限與出錯處理各一套,接手的人要猜哪個為準。
引句:「沒有新增告警閘的結果可拿時(閘沒跑、早退、例外放行),在 `_UNSEEN_BUDGET` 內自己跑一次 C# 比對」
佐證:
- 計劃:`/Users/enzo/harness/lumos-csharp-l3/governance/review-reports/CSharp測試守衛/r2-snapshot.md:177`
- 鄰居:`/Users/enzo/harness/lumos-csharp-l3/scripts/lumos:88330` 的 `_codeloop_unseen_step`。
  - 它只呼叫唯讀的 `_unseen_files`。
  - 新增告警閘那格只讀 `last_lint_new`,閘沒跑或 off 就整格不算,不會自己補算。
  - 它用的 `_UNSEEN_BUDGET`(同檔 88139)是 20 秒,三格共用。
- 計劃要把 ast-grep 的比對放進一個原本只列檔案的步驟,還跟三格搶同一個 20 秒。
- 若要對齊,照鄰居做:沒有閘的結果就不印那格,或另標「沒算」。

## 問 2:命名與格式

多數對齊,三處有出入(F3、F4、F5)。

**對齊的部分**
- 規則 id 用 `tq/<kebab>`,新增的 `tq/file-removed`、`tq/skip-conditional`、`tq/data-row-changed`、`tq/not-run-tfm` 都符合。
- 測試名 `t_tq_guard_cs_*`、`t_bound_tests_cs_*` 跟 `t_tq_guard_cli_contract` 同形。
- 事件的可選欄位 `reason` 跟既有 `secs`、`calc_secs`、`secs_kind` 同風格(`scripts/lumos:78251`)。
- 事件值 `no-trx`、`over-limit`、`not-executed` 用 kebab,跟 `red-advisory` 同形。
- 條款 `[Sn] [scope:n] 當…應…[test:…]` 與 `REVISIT:[when-file:…][by:…]` 格式正確。

### F3:原因代碼用底線,跟 Kotlin 同概念的 id 不一致
severity: minor
blocking: 否 — 命名與鄰居不一致,但結構對。
引句:「`cs_*` 是 `unseen` 每筆的原因欄位、不是候選規則名,所以不用 `tq/` 前綴」
佐證:
- 計劃:`r2-snapshot.md:159`。計劃解釋了為什麼不用 `tq/` 前綴,沒解釋為什麼用底線。
- Kotlin 同概念是 `tq/too-large`、`tq/unreadable`,kebab(`/Users/enzo/harness/lumos-csharp-l3/scripts/lumos:58299`)。
- 計劃自己的另一組事件值(`no-trx` 等)也是 kebab,同一份計劃兩組代碼分隔符不同。
- ⚠ 鄰居本身不一致:選擇點那批判定值有 `killed_unattributed`(l2b `scripts/lumos:29747` 一帶)。請編排者裁底線還是 kebab。

### F4:同一個 `tq/` id,C# 與 Kotlin 意思不同
severity: minor
blocking: 否 — 計劃已用 `(語言, 規則)` 查表處理,結構對,只是讀 id 時要多猜一層。
引句:「跟 Kotlin 共用的代號(`tq/assert-weakened`、`tq/no-assertion`、`tq/test-removed`、`tq/not-run`、`tq/unparsable`)說明文字另給 C# 版」
佐證:
- 計劃:`r2-snapshot.md:140`。
  - `tq/test-removed` 在 C# 是淨減少才報,Kotlin 是任何一支不見就報。
  - `tq/assert-weakened`、`tq/no-assertion` 在 Kotlin 擋、在 C# 只提醒。
- 鄰居:`_TG_WHY` 只用規則字串當鍵,`_tg_cand` 直接 `_TG_WHY[rule]`(`scripts/lumos:58299`、`58328`)。
- 計劃把鍵擴成 `(語言, 規則)`,查不到再退回舊鍵,結構上相容。
- ⚠ 專案沒有「同代號跨語言異義」的先例,請編排者決定是否要另取 id。

### F5:`unseen` 鍵的形狀與 `error` 鍵跟既有 `--json` 對不上
severity: minor
blocking: 否 — 同一個資料在 JSON 與內部字典裡用兩個名字、兩種形狀,結構大體對。
引句:「`cmd_test_guard` 把四樣放進 `--json` 的 `candidates`、`error`、`notes`、`unseen`」
佐證:
- 計劃:`r2-snapshot.md:175`。
- 鄰居:`/Users/enzo/harness/lumos-csharp-l3/scripts/lumos:59308-59320` 的 `--json` 現在是 `{range,start,end,candidates,limitations,unseen}`。
  - 既有 `unseen` 是物件 `{files:[{path,kind}],error}`。
  - 沒有頂層 `error` 鍵,出錯是印到標準錯誤並回 rc2。
- 計劃沒說 C# 的 `unseen`(每筆帶原因代碼)怎麼併進既有形狀。
- 內部字典叫 `cs_unseen`,JSON 叫 `unseen`,不同名。
- `notes` 每筆的欄位也沒寫(`_cl_say_lint_guard_notes` 讀 `file`、`line`、`rule`、`message`)。

## 問 3:第二種做法

除了 F1,另有幾處看起來像會長出第二套的地方。

### F2:掃描器共用不完整
severity: minor
blocking: 否 — 計劃已寫「不另寫第二份」,是描述不足,不是已引入第二套。
引句:「`_choice_scan_batch`、`_choice_scan_each` 抽成以語言與規則設定為參數的版本」
佐證:
- 計劃:`r2-snapshot.md:102`。
- 鄰居(`/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos`):
  - `83162` 與 `83180` 的 batch、each 本來就吃 `cfg` 與 `lang`。
  - 真正綁死的是 `_choice_scan` 的 `_choice_pack_cfg(lang)`(`83125`)。
  - 還有 `_choice_scan_parse` 的分桶(`83233-83241`):不是 `CS-`、`CA-` 開頭的規則 id 會 raise `_ChoiceTableBroken`。
  - 暫存前綴固定 `lumos-choice-`(`83134`)。
  - 單支失敗原因是自由字串(`83187`、`83203`、`83206`),計劃卻要分 `cs_parse_error` 與 `cs_scan_timeout`。
- 計劃只點兩個函式,實作時容易另寫剖析與原因分類。
- 計劃又寫「新的暫存前綴」,跟共用掃描器的既有前綴矛盾。

### F6:規則包版型與自檢沒寫成鄰居那樣
severity: minor
blocking: 否 — 計劃自稱「跟 C# 選擇點規則包同一個做法」,但細節沒交代。
引句:「每條樣式至少一個正例真的比得中」
佐證:
- 計劃:`r2-snapshot.md:100`。計劃用一支 `t_tq_guard_cs_every_pattern_has_positive` 驗證。
- 鄰居:
  - `/Users/enzo/harness/lumos-csharp-l2b/configs/ast-grep/csharp-choice/sgconfig.yml` 有 `ruleDirs`,註解寫明「樣本自檢在 ../kotlin-android/check.py」。
  - 樣本用行尾標記 `// MISS CS-n`(`csharp-choice/samples/api.cs:11`)。
  - `kotlin-android/check.py:1659` 負責讀這種標記。
- 計劃沒提 `sgconfig.yml`、規則 id 命名、樣本標記格式,也沒說是否掛 `check.py`。
- ⚠ `check.py --choice-pack` 綁型錄,測試守衛沒有型錄,可能真的接不上。請編排者裁:是延伸 `check.py` 還是專用測試。

### F7:只寫能力,沒點名要借的既有函式
severity: minor
blocking: 否 — 計劃多處寫「不另寫」,但沒指名函式,實作時可能各寫一份。
引句:「C# 那一路另用 `git cat-file` 取位元組」
佐證:
- 計劃:`r2-snapshot.md:166`。
- 鄰居(l2b `scripts/lumos`):
  - 嚴格解碼已有 `_choice_decode`(`84397`),含去 BOM 與統一換行。
  - git 當二進位的偵測已有 `_choice_binary_changed`(`82964`,經 `_sc_changed_files`)。
  - 結果夾「建立、把 run_env 的空值填成夾路徑、`_kill_run`、讀、`finally` 刪」已有 `_ChoiceCsRun.run`(`29810-29821`,前綴 `lumos-trx-`)。
- 計劃範圍 10 為綁定測試另寫結果夾的建立與清理,並說殘骸清理要加「結果夾前綴」。
- `_choice_cs_no_result`(`29677`)只回說明文字,計劃要的 `no-trx`、`over-limit`、`not-executed` 原因代碼要靠 `res["files"]`、`res["limits"]` 重算,不能解析文字。這一點也沒寫。
- 還有一處政策差異:鄰居把「git 當二進位」記成「沒檢查」(`_CHOICE_NO_DIFF`,`84409`),計劃改成「當成改到而擋」。這是已代裁十四,不算偏離,只提醒要寫清楚。

## 問 4:落點

合理,補一處小缺漏(F8)。

- `Systems/test-guard`(58 行、約 19.7KB、管 `scripts/lumos` 一支檔)
  - 責任文字已含「測試函式切法與斷言判讀」「各條 tq/ 規則」,放 C# 比對判讀與 WHY 合理。
  - 這篇偏 Kotlin,但不到需要另開一篇的大小。
- `Systems/bound-tests-gate`(186 行、約 54.9KB、45 行摘要)
  - 計劃要改的是既有的跑過證據與 dotnet 尾巴那幾行 KEY,放這裡對。
  - 這篇已很大,但只是改舊行,不該另開。
- `Systems/csharp規則包`(l2b 才有,96 行)
  - 規則包由一篇節點管、判讀由別篇管,是鄰居的分法(它的責任文字寫「不負責選擇點掃描與跑壞法的判定」)。
  - 計劃把落點改成這篇、並以選擇點那批先合為前提(`落地順序` 與 `REVISIT:[when-file:…]`),r2 比 r1 處理得當。
  - 現在在 l3 找不到這篇,參考資料裡那個「找不到的落點」就是它。

### F8:`csharp規則包` 的責任文字與 `about_code` 沒列要改
severity: minor
blocking: 否 — 落點選對,只是漏寫要同步改責任文字。
引句:「照 `kotlin規則包` 一篇管兩個規則包」
佐證:
- 計劃:`r2-snapshot.md:202`。
- 該篇現在的責任文字是「負責 C# 選擇點的 ast-grep 規則包…」,`about_code` 只列 `csharp-choice` 與型錄(`git -C /Users/enzo/harness/lumos-csharp-l2b show HEAD:docs/lumos-toolchain-knowledge/Systems/csharp規則包.md` 第 6 行起)。
- 新增的 `configs/ast-grep/csharp-test-guard/` 各檔要列進 `about_code`,責任文字也要放寬。專案鐵則 5 要求每支檔有家。
- `kotlin規則包` 的責任文字是「Kotlin/Android 寫法的 ast-grep 規則包」,範圍較寬,兩篇不完全對等。

不對齊共 8 條,其中 major 1 條。
