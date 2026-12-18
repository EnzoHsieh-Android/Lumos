severity: minor

整份已逐節讀完,並在 repo 與多模組實驗專案的複本上查證。真正能把實作者帶錯的洞沒找到,只有下面五條 minor。

查證過、確認 spec 與程式一致的地方:
- 〈做法〉每個引用的函式、常數、指令旗標都存在,包括 `_kill_merge_off(note=)`、`_ANSI_RE`、`_srcset_name_kind`、`guard kill --json`、`guard scaffold --out`、`choice-kill` 的 `--no-merge`。
- 〈預期值表〉S1 各列的預期,我用真函式驗過名字分類。`androidtest` 回 None,`androidUnitTest` 回「本機測試」,`androidInstrumentedTest` 排在 `androidTestDemo` 前面,都與表相符。
- Gradle 實跑:`:feature:checkout:impl:test --tests` 印的兩行原文與 spec 一致。`--console=rich` 實跑時,後一行被 `^[[33m> ^[[39m` 夾住,用 `_ANSI_RE` 剝完後是 `> Unknown command-line option '--tests'.`,S4 色碼那列成立。
- 兩句翻譯句連 60 字任務名分別是 193 與 144 字,都不到 200。加上 `baseline 非綠(rc=1)` 後是 211 字,沒超過人裁印說明欄的 300 字,也沒超過選擇點原因上限 `_CHOICE_REASON_MAX`(300)。
- 說明欄、失敗摘錄、選擇點原因三條路各自讀哪一欄,與 spec 逐字相符:
  - `guard kill` 只印說明欄。
  - 人裁先印摘錄再印說明欄,在 `scripts/lumos:95177` 與 `:95186`。
  - 選擇點先讀失敗摘錄,沒有才退回說明欄,在 `scripts/lumos:98218` 與 `:98243`。
- 文件內的交叉引用(〈旁證〉第 N 點、〈事後翻譯〉第 N 點、S10 的「第三列」「第一列」、S4 第一列)都指到真的存在的段落或列。

**c1**
severity: minor
blocking: 否 這只會讓 S2 兩列的測試寫法有歧義,實作者查程式碼就能釐清。
- spec 段落:〈名詞〉「測試指令」與〈現況〉第一點。
- 引句:「程式裡把表的鍵當參數 `module_dir` 往下傳」
- 問題:`_gradle_blocked_tasks` 實際收到的 `module_dir` 是「平台根接表的鍵」的完整 Path,不是鍵本身。
- 失敗場景:實作者照 S2 第 8 列與第 14 列,把相對字串 `payments/legacy-impl` 直接當 `module_dir` 傳給新的 `_gradle_module_android` 與 `_gradle_android_evidence`。旁證會相對於工作目錄去找,擋不到。
- 佐證:file: `scripts/lumos:95808`、`:95809`,`module_dir=None if module is None else Path(pentry["root"], module)`。

**c2**
severity: minor
blocking: 否 這是文字缺漏,不影響判定。
- spec 段落:〈做法〉旁證第 3、4 點。
- 引句:「`why` 有給時記 `why[任務] = 依據`」
- 問題:spec 沒寫 `why` 字典要在 `_situation_rule_android_cmd_problem` 的逐段迴圈外建一次。
- 失敗場景:呼叫端目前對每個 gradle 段各呼叫一次 `_gradle_blocked_tasks`,再用 `if t not in bad` 去重。實作者若每段各建一個新字典,第一段擋下的任務在組原因句時查不到依據,會印成「依據:None」。
- 預期值表 S3 沒有多段指令的列(例如 `./gradlew :a:test … && ./gradlew :b:test …`)。
- 佐證:file: `scripts/lumos:95806`、`:95807`。

**c3**
severity: minor
blocking: 否 只影響新測試的寫法,不影響工具行為。
- spec 段落:預期值表 S6 第一列。
- 引句:「印一行,開頭是「這次不合併(指令形狀不支援),照逐支跑」」
- 問題:實際印出的行開頭是 `⚠ <平台>:這次不合併(…)`,再接補充句。
- 失敗場景:照字面對「開頭」寫 `startswith` 的新測試會紅。
- 佐證:file: `scripts/lumos:36815`(`print(f"⚠ {…}:這次不合併({why}),照逐支跑{hint}")`),既有測試 `scripts/test_lumos.py:201956` 用的是帶 `⚠ {plat}:` 的前綴。

**c4**
severity: minor
blocking: 否 這是驗收收尾與標記不齊,不影響實作正確性。
- spec 段落:預期值表 S10 與驗收條款 S10。
- 問題一:S10 要在複本裡多次跑 Gradle,還有 `lumos-kill-` 隔離樹,但沒寫收尾。沒有 `./gradlew --stop`,也沒有刪複本與暫存的步驟。
- 問題二:S10 標 `[scope:2]`,但第 3 到 6 列驗的是範圍 1 的事前檢查。
- 佐證:實驗專案複本裡跑完 Gradle 確實留有常駐程序,我用 `./gradlew --stop` 收掉。

**c5**
severity: minor
blocking: 否 只是人裁那條路的輸出重複,判定不受影響。
- spec 段落:〈事後翻譯〉第 4 點。
- 引句:「三條路都不用各自再接」
- 問題:人裁那條路會把同一句翻譯印兩次。先印失敗摘錄第一行(翻譯句),再印 `殺傷力判定是 基準不綠——{detail[:300]}`,而說明欄也已接了同一句。spec 看到了「先印摘錄再印說明欄」,但沒承認這個重複。
- 佐證:file: `scripts/lumos:95177`、`:95186`。

**固定席節點判讀(Systems/guard-kill)**
- INVARIANT「rc 優先序」不受影響:這份設計不改任何判定與離開碼,只在說明欄與失敗摘錄多接字。abort 仍是 rc2。
- INVARIANT「`--json` 成功跑完時 stdout 恰一行」不受影響:`--json` 在回傳 rc 之前就印完(`scripts/lumos:35254`)。多出來的字只進欄位值,換行會被 JSON 跳脫;合併那行補充句走 stderr。

**實務隱患逐類**
- 併發:無。翻譯函式是純函式,`why` 是呼叫端的區域字典。
- 效能:每個 abort 列多做一次最多 256KB 的逐行掃描與色碼剝除,與既有 `_kill_fail_excerpt` 同量級。旁證只列一次 `src`,沒有大資料量。
- 資源釋放:程式面沒有新資源;S10 手驗缺收尾,見 c4。
- 回滾:revert 一個提交即可,不改任何格式。
- 金流、對外送出、不可逆:無,這份只讀檔案存在與印字。

最嚴重 severity 是 minor,blocking 共 0 條。臨時目錄 `/tmp/lumos-seat-work/模組種類看旁證與任務不收篩選要講/正確性-sonnet` 已刪,Gradle 常駐程序也已 `--stop`。
