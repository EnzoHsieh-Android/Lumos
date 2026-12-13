severity: major

我把投稿設計逐節讀完,也核對了 r3-delta.patch,並把設計引用的程式現況逐項對到 `scripts/lumos` 與派工掛鉤。有 5 條 major、3 條 minor。最嚴重的是只看改動的資安掃描(範圍 6)。照設計它會走新增告警閘的 `--worktree` 模式,而這個模式既看不到已提交的範圍,也跑不了 Semgrep。

**F1. 範圍 6 的「只看改動掃描」走 `--worktree` 模式,這個模式做不到設計要它做的事**
severity: major
blocking: 是——照字面實作,範圍 6 第二條、S3、S6、S22 全都跑不起來,實作者得自己改設計。

1. spec 位置:〈範圍〉6 第二條、S6、S22、〈實務隱患〉資源條。
2. 問題:
   - 證據包的範圍是已提交的 `<base>..<head>`,卻被要求走 `_lint_new_verdict(..., worktree=True)`。
   - 這個模式只看「這一回合碰過、還沒提交」的工作樹檔,而且只認修改時間不早於回合起點的檔。
   - 輸入:審查時工作樹乾淨(範圍都已提交)。
   - 路徑:`_lint_new_wt_verdict` 回 `no-files`,reason 是「這一回合沒有碰過、還沒提交的程式碼檔」。
   - 壞在哪:證據包永遠收不到任何 lint 命中。
   - spec 的 S3 只列 off、no-config 兩種狀態要記成「沒檢查」,`no-files` 沒對應。實作者可能把它當成功並記零筆,違反「不寫成零筆乾淨」。
   - 工作樹模式的自動執行白名單寫死只准 `ast-grep scan`,設定檔要在工具鏈的 `configs/ast-grep/` 底下。
   - 所以 Semgrep 命令和 S6 的「睡 60 秒的命令」都會被擋成 `wt_rejected`,原因是「第一個詞不是 ast-grep」,SIGTERM 收尾測試無從寫起。
   - 工作樹模式也不跑作弊比對。
   - 要看已提交範圍得走非 worktree 的 `_lint_new_verdict(repo, "base..head")`。spec 沒選這條,也沒說該條的 SIGTERM 收尾怎麼來。
3. 佐證:
   - file: `scripts/lumos:48691-48692`(`worktree=True` 直接轉 `_lint_new_wt_verdict`)
   - file: `scripts/lumos:46737`(「工作樹上有未提交改動…而且修改時間不早於回合起點」)
   - file: `scripts/lumos:46841-46851`(`no-files` 分支)
   - file: `scripts/lumos:46474-46490`(白名單只收 `ast-grep scan`)
   - file: `scripts/lumos:46060-46064`(CLI 的 `_lint_wt_begin` 才裝 SIGTERM 處理)

引句:「用 `--worktree` 那種模式:在暫存工作樹跑、登記子程序群組、裝 SIGTERM 處理」

**F2. `LUMOS-EVIDENCE:` 那一行要靠派工掛鉤傳進去,spec 沒列掛鉤改動**
severity: major
blocking: 是——實作者只改 `dispatch-lens` 會讓證據包永遠送不到審查席,S7、S8 都過不了。

1. spec 位置:〈範圍〉2、S7、S8。
2. 問題:
   - spec 寫成 `lumos dispatch-lens` 自己讀派工詞裡的那一行。
   - 實際上 `dispatch-lens` 看不到派工詞,掛鉤只用 `find_marker`、`find_spec_marker`、`wants_role_cards`、`wants_arch_target` 取出四種標記,再組成命令列旗標傳給它。
   - 輸入:派工詞含 `LUMOS-EVIDENCE: <路徑>#<sha>`。
   - 結果:掛鉤的 `MARKER_RE`、`SPEC_RE`、`ROLE_RE`、`ARCH_RE` 都不認這一行,命令列也沒有對應旗標,所以 `dispatch-lens` 永遠拿不到。
   - 缺口:
     - 掛鉤要新增解析這一行。
     - `dispatch-lens` 要新增旗標。
     - 掛鉤的 `_opt_flags` 舊 lumos 降級重叫清單要把新旗標加進去。不加的話,新掛鉤配舊 lumos 會 rc2 空輸出,連圖譜段都丟。
   - Codex 側走 `SubagentStart` 加 `--claim`,派工詞對掛鉤是密文,證據包到不了 Codex 席。spec 沒說這條路要不要支援。
   - 掛鉤是複製進使用者目錄的獨立檔,不改掛鉤也不會有人發現。
3. 佐證:
   - file: `scripts/hooks/claude/dispatch-lens-hook.py:29-35`(標記正規式只有四種)
   - file: `scripts/hooks/claude/dispatch-lens-hook.py:553-575`(命令列組裝)
   - file: `scripts/hooks/claude/dispatch-lens-hook.py:580-587`(`_opt_flags` 降級)
   - file: `scripts/hooks/claude/dispatch-lens-hook.py:475-489`(Codex `--claim` 路徑)

引句:「派工詞有 `LUMOS-EVIDENCE:` 那一行時,`lumos dispatch-lens` 讀那份檔、比對 sha256」

**F3. 「圖譜段上限減掉證據包段」在快取命中時會截掉必答題**
severity: major
blocking: 是——S10 承諾「圖譜段尾端的必答題完整」,在快取命中這條常態路徑上做不到。

1. spec 位置:〈範圍〉2 字數段、S10。
2. 問題:
   - 鏡頭快取寫入的 `out["text"]` 是 `_lens_text_cap(_text, tail=_asks)` 的結果,必答題 `_asks` 已併進同一段文字,快取裡沒有另存。
   - 輸入:快取命中、圖譜段文字超過「`_LENS_TEXT_MAX` 減證據包實際用掉」的新上限。例如圖譜 20000 字、證據包 12000 字,新上限只剩 12000。
   - 路徑:實作者照 spec 對 cached text 再呼叫 `_lens_text_cap(text, cap=新上限)`,不帶 `tail`。
   - 壞在哪:`_lens_text_cap` 在行界從尾端截斷,最後幾行的必答題先被截掉。
   - `_lens_emit_with_extra(out, rc, as_json, parts)` 只收到已組好的輸出字串,沒有 `_asks` 可重附。
   - 所以前置段與上限重算要嘛改快取格式,把 asks 另存,要嘛在這個函式裡拆回 asks。spec 兩者都沒寫。
3. 佐證:
   - file: `scripts/lumos:78346`(快取命中時的 re-cap 沒帶 tail)
   - file: `scripts/lumos:78479`(寫快取前的 `_asks` 併進 text)
   - file: `scripts/lumos:77403-77421`(`_lens_text_cap` 截法)
   - file: `scripts/lumos:78190-78218`(`_lens_emit_with_extra` 現況只有尾端附加)

引句:「圖譜段的上限改成 `_LENS_TEXT_MAX` 減掉證據包段實際用掉的字數」

**F4. `file:` 依據的「這次改動」和「head 版樹」在記帳時沒有來源**
severity: major
blocking: 是——S14 的判法依賴兩份記帳當下拿不到的輸入,實作者只能猜一個來源,猜錯就系統性判錯。

1. spec 位置:〈範圍〉3 `file:` 條、S14。
2. 問題:
   - `canary record` 沒有範圍參數。`--range` 只出現在別的子命令 `le`(`esc_range`),`cr` 的參數只有 `--report`、`--snapshot`、`--intake` 等,spec 只新增 `--evidence`。
   - 「那一行不是這次改動新增或修改的」需要知道改動差異;「行號在檔長內」需要知道看哪一版樹。spec 沒指定來源。
   - 候選來源有兩個:選配的 `--snapshot`(代碼審是 .patch 快照),或證據包檔。spec 沒說證據包記不記 base 和 head,也沒說沒帶 `--evidence` 時 `file:` 怎麼判。S12 只說 `E` 依據沒帶時當沒依據。
   - 記帳時的工作樹常已折入修補提交(記憶「折完才一口氣記」)。若用當下 HEAD 判,審查員引的行號對的是審查時的那一版,行號會位移。
   - 輸入:審查員 `file: foo.py:120` 指到審查時未改動的行;記帳時 HEAD 已有修補,同檔前面多了 10 行。
   - 路徑:記帳時的那一行被判成「這次改動新增的」,或超出檔長。
   - 壞在哪:合格依據被記成 `no basis`,提示叫編排者去重現,資料失準。
3. 佐證:
   - file: `scripts/lumos:93614-93616`(`--snapshot` 與 `--intake` 都是選配)
   - file: `scripts/lumos:93721`(`--range` 只在 `le` 子命令)

引句:「`file:` 要指 head 版樹裡存在的檔、行號在檔長內,而且那一行不是這次改動新增或修改的行」

**F5. 資安規則命中的切片會把密鑰原文寫進卷證,而且會比修補活得久**
severity: major
blocking: 是——〈實務隱患〉對外送出條的「不新增曝露面」站不住,守衛只蓋密鑰掃描一個來源。

1. spec 位置:〈實務隱患〉對外送出條、〈範圍〉1 切片規則、〈範圍〉6 第二條、S2、S22。
2. 問題:
   - d7 把資安規則掃描(Semgrep)併成一般新增告警來源,命中照一般規則附「改動後版本」前後各 5 行切片。
   - 只有 `secret-scan` 來源被明文禁止附切片。
   - 輸入:被審提交新增 `API_KEY = "sk-live-…"`,專案宣告的規則掃描有硬編碼密鑰規則。
   - 路徑:證據包產生時取 head 版的切片,連同那行密鑰寫進 `rN-evidence.json`。
   - 後續:審查後修補把那行改掉,「推之前壓成一個提交」。證據包卷證檔和程式放在同一個提交,所以推上去的提交仍含原文。
   - 這份檔也會被注入派工詞。
   - 「審查席本來就會讀到這些檔」只證明審查席讀得到工作樹,不證明密鑰不會殘留到歷史;S20 的「整份證據包不出現密鑰」只對 `secret-scan` 來源成立。
   - 缺口:沒有規則說「規則名稱屬秘密類的 lint 命中不附切片」,也沒有推送前掃卷證檔的環節。
3. 佐證:
   - file: `scripts/lumos:46167`(新增告警項本來就帶 message,證據包取位置不取 message,但切片是另外從檔取的)

引句:「其他切片取自改動後的檔,審查席本來就會讀到這些檔,不新增曝露面。」

**F6. 取風險分級提示的 `pitfalls --json` 沒帶 `--no-lint`,會多跑一輪專案 lint**
severity: minor
blocking: 否——只是慢且重複,不影響判定,但實作者照字面寫會踩。

1. spec 位置:〈範圍〉1 第一版來源。
2. 問題:
   - `pitfalls --diff <範圍> --json` 預設會跑專案宣告的 lint 指令,只有 `--no-lint` 才只跑正規式層。
   - 程式裡所有自動呼叫都帶 `--no-lint`。
   - 證據包既已另收新增告警閘的結果,這裡再跑一輪等於同一批命令多跑一次。
   - 這一輪也不在 S6 的 SIGTERM 收尾與新增告警閘的預算管理底下。
3. 佐證:
   - file: `scripts/lumos:72304`(`_pitfall_diff_collect` 預設載入 lint 設定)
   - file: `scripts/lumos:91411`(內部自動呼叫都帶 `--no-lint`)

引句:「風險分級的內建提示與棧別提問表態(`pitfalls --json`)」

**F7. S1 與 S4 對重跑的要求互相頂**
severity: minor
blocking: 否——只影響重跑與測試怎麼寫,實作者可以靠換路徑或去掉時間戳解掉。

1. spec 位置:〈範圍〉1、S1、S4。
2. 問題:
   - S1 要求兩次產生的證據包「除產生時間外」逐位元相同,證明內容含時間戳。
   - 範圍 1 又規定 `--out` 檔已存在而且內容不同就拒絕。
   - 輸入:同一範圍、同一 `--out` 路徑連跑兩次(例如第一次被 SIGTERM、或補裝工具後重跑)。
   - 結果:第二次因時間戳不同被拒。同一輪只能刪檔重來,或改輪號。
   - spec 沒說該不該排除時間欄比對,也沒說寫檔是不是原子寫入。
   - 被中斷留下半截檔的話,下一條 F8 的情況就會出現。
3. 佐證:S1 與範圍 1 原文互證。

引句:「檔已存在而且內容不同就拒絕(同 spec-freeze)」

**F8. 證據包檔壞掉或解析失敗時,記帳的行為沒定義**
severity: minor
blocking: 否——只影響壞檔邊界,但記帳是治理寫入路徑,例外不該擋帳。

1. spec 位置:〈範圍〉3、S12。
2. 問題:
   - spec 只規定「檔不在或指紋算不出」回 2。
   - 輸入:`--evidence` 指到存在、sha 可算,但內容不是合法 JSON 的檔(例如 F7 的半截檔)。
   - 路徑:記帳要從檔裡取編號清單與規則清單來判 `E`、`rule:`。
   - 壞在哪:沒規定該回 2、當沒依據,還是讓例外往上丟。
   - 同樣的缺口也適用於「依據判讀本身出例外」:`basis_items` 是不進閘的統計資料,不該讓記帳失敗或不落帳,spec 沒寫。
3. 佐證:
   - file: `scripts/lumos:21447`(`--report` 等欄位落帳在判讀之前)

引句:「檔不在或指紋算不出時記帳回 2」

**各節核對結果**
- 白話、為什麼、PRIOR-ART、RETIRE-IF:已讀,無 finding。
- 〈範圍〉1:除 F1、F6 外已讀,無 finding。證據編號算法本身看不出會判錯的輸入:同一輸入重算得同一編號,撞號以出現順序加後綴,後綴字串可能被別的編號當前綴比對,但要先有相同的八碼撞號,我構造不出實際輸入。
- 〈範圍〉2:F2、F3 之外已讀,無 finding。
- 〈範圍〉3:F4、F8 之外已讀。處理提示和既有規則一致:
  - 沒依據的 minor,對照 `_mr_applicable`,有 blocker 席就跳過、要全折。
  - 沒依據的 major,對照 `_mr_major_errs`,原報 major 沒被折入的 id 指到就判失敗,所以「有原報 major 被排除的輪 minor 不能逐條放行」成立。
  - `--refuted-set` 的 id 要在 `--intake` 重現表有對應列,和提示寫的 MISS 一致。
  - 處置閘沒有被改:`basis_items`、`evidence_*` 欄位都不進閘。
  - 唯一的小矛盾:凍結閉包多驗證據包檔,文字寫「過不過的判法不變」,但檔被改過會讓凍結驗證失敗。只影響新迴圈,不改判舊帳,所以我沒另立 finding。
- 〈範圍〉4:已讀,無 finding。
- 〈範圍〉5:已讀,無 finding。`_review_yield_round` 用 `(auditor, report_sha256)` 去重,和 spec 寫的「席名加報告 sha256」一致;`--tokens` 旗標存在。
- 〈範圍〉6:F1、F5 之外,`secret-scan` 還沒進主線,spec 已自述並設 REVISIT,這項已排除。
- 〈範圍〉7:已讀,無 finding。
- 〈驗收條款〉、〈預期值表〉:已讀,無其他 finding。條款與表格交叉引用的目標都存在。S1–S24 都有 scope 標,表格順序亂只是排版。
- 〈實務隱患〉逐類:
  - 對外送出:F5。
  - 正式環境不可逆:帳欄只進統計、不進閘,站得住。
  - 自我治理:RETIRE-IF 用審查員控制不了的指標,站得住。
  - 金流:無,這份只改審查流程。
- 〈回退〉、〈已裁〉、〈不做〉、〈舊否決比對〉、〈審計修正紀錄〉、〈依據來源〉:已讀,無 finding。

**固定席節點逐條判**
- `Systems/canary-audit` 的兩條合約:
  - 「回報成功即已落盤可讀回」不受影響,新欄位與 `--evidence` 都在落帳之前驗證,F8 補上失敗路徑即可。
  - 「second 記錄不影響 loop status gate」不受影響,本設計沒碰 second。
- `Systems/design-loop` 的處置閘第五步:不影響,本設計只對 `code-` 開頭的迴圈寫新欄位,審材仍須是 .md 的規則沒被動到。
- `Systems/lumos-cli-lifecycle` 的 re-inject 合約:不影響,本設計不碰 CLAUDE.md 注入區塊。
- `Systems/lumos-cli-read` 的 search 預設排除 superseded 合約:不影響,本設計不碰 search。
- `Issues/hook卸載殘留註冊` 與 `Systems/hook逾時預算`:F2 要求掛鉤新增解析與旗標,所以會牽動這條。`merge-claude-settings.py` 的 `HOOK_BUDGET` 本身(60 秒)不必改,但掛鉤是複製進使用者目錄的獨立檔,版本錯開是常態,所以 F2 的 `_opt_flags` 降級不能漏。

總結:最嚴重等級 major,blocking 共 5 條
