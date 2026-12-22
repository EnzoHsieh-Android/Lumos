severity: major
## F1 新帳檔 `docs/.finding-rules-log.jsonl` 沒登記進任何既有帳檔清單,`decide` 之後的提交會讓代碼審留痕失效
severity: major
blocking: 是 照 spec 實作後,每次 `decide` 寫帳再提交,都會被當成「程式改動」處理,屬於會做出錯行為的缺口。
引句:「追加一筆到 `docs/.finding-rules-log.jsonl`(新增)」
- file: `scripts/lumos:50980` 的 `_BOOKKEEPING_FILES` 逐個列出 `docs/.canary-log.jsonl`、`.kill-log`、`.signoff-log`、`.escape-log` 等,用途是「帳本不算程式改動、代碼審通過後提交它不讓留痕失效」。新帳不在清單裡。
- 同類清單還有 `scripts/lumos:79962` 的 `_COCHANGE_DEFAULT_EXCLUDE`,同樣沒登記。
- `scripts/test_lumos.py:34444` 的 `t_codeloop_pass_survives_bookkeeping_commits` 守的就是這件事。
- 照 spec,`decide --reject` 或 `--accept` 的紀錄必須進版控,否則「被拒的下次不再提」跨機器就失效。所以它是被追蹤的檔,又不在簿記清單,過審後提交它就算改了碼。
- spec 沒寫三件事:這本帳要不要進版控、要不要加進 `_BOOKKEEPING_FILES` 與 cochange 排除清單、`lumos init` 產生的 `.gitignore` 清單(`scripts/lumos:44592`)要不要處理。
- 〈回退〉只說「新檔還原即可」,沒涵蓋上述清單。

## F2 三條規則註冊成自寫規則但不接任何每次提交會跑的路徑,`rule-gap` 會誤報「已覆蓋」
severity: major
blocking: 是 `rule-gap` 的「已有規則」判斷會與實際不跑的規則矛盾,會讓逃逸帳閉環靜默失效。
引句:「不接新增告警閘、不接推送前掛鉤。」
- file: `scripts/lumos:54702` 起,`cmd_rule_gap` 把 `_rules_declared_ids` 與索引 `rules` 裡所有 id 都算作 `have`。
- file: `scripts/lumos:54595` 的 `cmd_rule_check` docstring 把 `.lumos/rules/` 定義成「寫成規則才會每次提交都跑」的出口。
- spec 第 8 項把 `fr/*` 三條登記進去,第 9 項又規定它們只在代碼審前置步驟手動跑。實際沒有任何每次提交的執行點。
- 失敗場景:有人記逃逸帳 `--rule fr/path-prefix-startswith`,`rule-gap` 會把它列成已覆蓋、不再列待辦,但這條規則從不自動跑。
- spec 的 REVISIT(2027-02-22)沒處理這段空窗。
- spec 沒說要不要讓 `rule-gap` 區分「僅建議」與「會擋」。

## F3 新增頂層指令會讓寫死的指令數文件與現有守衛紅,spec 沒列要同步的文件
severity: minor
blocking: 否 這會被現有測試機械抓到,只是 spec 漏列落點與測試。
引句:「`skills/lumos-project-notes/commands/06-代碼審與推送.md` 指令速查補 `finding-rules` 四個子指令」
- file: `skills/lumos-project-notes/reference.md:120` 與 `:1338` 寫「111 個頂層命令」。
- file: `ARCHITECTURE.md:108`、`:112`、`:142` 也寫 111。
- `scripts/test_lumos.py:48202` 的 `t_docs_command_count` 要求這些數字等於 argparse 實數,新增 `finding-rules` 後變 112,守衛會紅。
- `scripts/test_lumos.py:12123` 的 `t_every_subcommand_has_when` 要求新指令與它的四個二層子指令 `--help` 都有「什麼時候用:」。
- `scripts/test_lumos.py:11487` 的 `t_command_index_complete` 要求 commands 目錄裡有 `lumos finding-rules` 字樣。補 06 號檔能滿足它。
- 〈驗收條款〉S12 只驗 06 號檔含四個子指令,沒列 reference.md、ARCHITECTURE.md,也沒提 `--help` 的「什麼時候用」。

## F4 「收貨處置那一步」在 code-loop 裡不存在,長文鏡像段也沒列入更新
severity: minor
blocking: 否 屬落點精度與鏡像同步,實作者要猜位置。
引句:「`skills/lumos-code-loop/SKILL.md` 收貨處置那一步各加一句」
- file: `skills/lumos-code-loop/SKILL.md:72`、`:77`、`:85`:該檔「一輪怎麼跑」的步驟是 3 收貨、4 判讀與辯方、5 修與釘,沒有叫「處置」的一步。
- `rN-intake.md` 在該檔只出現在第 5 步的「先查世界」。
- 實際決定折或放行的是第 4 步,但 spec 指向「收貨」。放第 3 步,標記時處置還沒做。
- design-loop 的「第 6 步〈折入〉」存在(`skills/lumos-design-loop/SKILL.md:41`)。
- 同一流程在這些長文鏡像都有:`skills/lumos-design-loop/reference.md:518`、`skills/lumos-design-loop/templates.md:334`、`skills/lumos-code-loop/reference.md:140`。
- 其中 `templates.md:334` 定義 rN-intake.md 的每條格式是「重現命令+輸出+HIT/MISS」,`機檢:<類別> 編號` 是另一種行文法。
- 這些鏡像 spec 都沒列入更新。S12 又只檢查 SKILL.md,三個月後鏡像文件會對不上。

## F5 查類別 id 要跑整套 `stats`,每次折入都得讀完全部卷證
severity: minor
blocking: 否 屬操作成本與可用性。
引句:「類別 id 用 `lumos finding-rules stats` 查」
- `stats` 要印量測 (a)(b)(c) 與整張類別表,spec 〈實務隱患〉說它要讀約 1.1 萬份席報告,上限 30 秒(S11)。
- 每次在 intake 寫標記都得為了查 id 付這個代價。
- 沒有只印類別表的輕量路徑,也沒有寫入時就驗 id 的機制。寫錯 id 要等下次 `stats` 才會被列為不認得。

## F6 idioms 三份的落點與現況不符:python 沒有「機檢對照」節、csharp 有釘死雜湊的小節、kotlin/csharp 已有同類內容
severity: minor
blocking: 否 這是文件落點與重複問題,測試守衛會在 csharp 位置放錯時紅。
引句:「`skills/python-idioms/SKILL.md` 加一條〈專案共用函式與路徑包含〉的機檢對照」
- file: `skills/python-idioms/SKILL.md:18`、`:208`:該檔結構是 R1–R18 各自帶一行機檢,加上〈接線表〉,沒有獨立的「機檢對照」節,新條的編號與位置沒定。
- file: `scripts/test_lumos.py:188053` 釘了 `skills/csharp-idioms/SKILL.md`〈審查鏡頭〉一節到下一個 `##` 之前的 sha256。`:189788` 會檢查。
- spec 只說「各加一小節」。放在〈審查鏡頭〉底下就會讓該測試紅。
- file: `skills/csharp-idioms/analyzer-recipe.md:64`、`:79` 已有 BannedApiAnalyzers 的 `BannedSymbols.txt` 與 RS0030 配方。
- file: `skills/kotlin-idioms/SKILL.md:113`、`:215` 已有 `ForbiddenMethodCall`。
- file: `skills/kotlin-idioms/checks-catalog.md:631`(DATA-88)已有 Zip Slip 條目,附一條停放中的 ast-grep 規則 `kt-zip-slip`。
- 新增 `Path.startsWith` 與 CodeQL 小節時,應指向這些既有內容,不要平行再寫一份。
- `skills/csharp-idioms/SKILL.md:18` 聲明哪些規則已實跑核對。spec 新增的 CodeQL `cs/zipslip` 條目沒走核對,要照該檔聲明標未核對。

## F7 規則樣本 `.lumos/rules/samples/*.py` 只排除「每支檔有家」,不被 lint-new 與風險分級排除
severity: minor
blocking: 否 影響是推送閘被樣本檔的 lint 告警擋住,可用放行檔處理。
引句:「樣本檔在 `.lumos/config.json` 的 `node_home.ignore` 加一項」
- file: `scripts/lumos:99878` 的 `_RULEPACK_SAMPLE_RE` 只匹配 `configs/ast-grep/<包>/samples/`,理由寫「故意埋壞寫法不當產品碼」。`.lumos/rules/samples/` 不在其內。
- 我實跑 ruff(`.lumos/lint.json` 用的 `--select F,B,...`)對 spec 〈依據來源〉那種片段,例如 `q = _shlex.quote(str(Path(src).resolve()))` 與 `return _j.loads(r.stdout or "[]")`,得到 F821 Undefined name。
- 樣本若直接抄自卷證引句的片段,lint-new 的新增告警閘會擋。
- 另外 pitfalls 風險分級、py 五題與 cochange 都會把樣本當成新寫的產品碼。
- spec 沒說要擴 `_RULEPACK_SAMPLE_RE`,也沒說樣本要寫成完整可解析的檔。

## F8 自建規則引擎與既有 pitfalls-lint-adapter 的定位沒對照,且「舊否決比對」只查了規格閘
severity: minor
blocking: 否 屬與既有筆記的措辭與定位衝突,不影響實作行為。
引句:「舊否決比對(2026-12-22 讀 `lumos rejections` 全部)」
- file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:20`:KEY「lumos 只解 SARIF、不內建任何棧規則;規則庫讓給社群 linter」,例外只有 tq/ 規則。
- 同檔 `:33` 有 DECISION「吃社群 linter,不自建規則庫(valid)」。
- spec 的 `finding-rules check` 是 lumos 內建的 AST 規則引擎,再註冊成自寫規則,等於在這個定位上開第二個例外。
- 但 spec 的比對只對規格閘,沒處理這一條,`lands_in` 也沒有 pitfalls-lint-adapter。
- 〈PRIOR-ART〉自述 ruff TID251 的缺點是「三者都只能整檔或逐行豁免」,但 `_sh_quote` 本體只有一處原始呼叫,逐行 `# noqa` 就夠。這條「為什麼不能直接用 ruff」的理由,對本 repo 實際的單一 helper 站不住。
- 另外 `decide --accept --rule <規則 id>` 不驗規則 id 在 `.lumos/rules/index.json` 是否存在(S4 的例子就是不存在的 `fr/x`),`candidates` 會把它列成「已接到某規則」。

## 實務隱患逐類
- 金流:無,只讀卷證與程式碼。
- 對外送出:無,不連網。
- 不可逆:帳只追加,但新帳沒進簿記清單,見 F1。
- 守衛面:不擋任何東西,但與 `rule-gap` 的「已覆蓋」語意衝突,見 F2。
- 各節已讀,〈量測〉、〈用詞〉、〈不做〉、〈回退〉、〈天花板〉除上述外無 finding。

最嚴重 severity:major;blocking 共 2 條(F1、F2)。
