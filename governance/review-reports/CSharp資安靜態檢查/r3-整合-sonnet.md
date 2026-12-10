severity: minor

整體判斷:這一輪我沒找到會讓照字面實作做出錯行為的 major 問題。第二輪的幾處修補,我都實跑對過,多數站得住;下面四條 minor 是我查到的落差。

**已實跑核對、沒問題的部分**
- 我把 r2fold 補丁套在主線複本上,共用自檢結束碼 0,印『15 條規則(接閘 1、覆核 0、停放 14)』,跟計劃寫的一致。
- 用 ast-grep 0.51.2 實跑 `scan --config <設定檔> --inspect entity <設定檔自己>`,規則名單印在標準錯誤(stderr),格式是 `sg: entity|rule|<id>: finalSeverity=…`,條數行是 `effectiveRuleCount=N,skippedRuleCount=M`。實測兩個行為跟計劃宣稱一致:
  - 一檔兩份文件時,兩條規則都列出來。
  - `severity: off` 的規則不列、算在 skipped,所以『自檢讀到、掃描工具沒載』這個方向抓得到。
- 規則檔語法壞掉時,ast-grep 結束碼 8,不印任何 entity 行,所以走『問不到』那條路成立。這是下面 F4 的依據。
- `--format=sarif` 這種寫法 ast-grep 接受,`_lint_wt_allow` 也放行(file: `scripts/lumos:46299`),範圍 8 的測試釘成立。
- `_lint_project_run_one` 的逾時訊息『…那一版開跑後逾時(可調 lint_new.budget_sec)』確實存在,而且記成環境類(file: `scripts/lumos:48771`)。
- `_SECEV_ITEM_KEYS` 沒有 `limitations`,多出來的鍵會被擋(file: `scripts/lumos:9197`),所以範圍 5 不寫登記範例的處理是對的。
- 威脅類別表確認 authn-identity 與 authz-object 的最低證據種類沒有靜態分析,input-injection 與 file-handling 有替代欄,跟計劃說的一致。
- 端點授權範本在傳統路由下的新寫法:r2fold 的 21 次實跑彙總,舊版漏的 CONVDUMPFB 新版會紅,我讀過輸出,跟計劃說的一致。我沒另外重跑 dotnet。
- 地基測試名稱(`_CSPACK_LEVELS` 和範圍 2 點名的幾支測試)都存在於 `scripts/test_lumos.py`。
- `anchor-baseline.json` 只釘 `scripts/test_lumos.py`,不釘 `check.py`、技能文件、手冊,所以簽章範圍的說法正確。

**圖譜鏡頭(計劃牽連的節點)**
- `slim-install-安裝器`:不影響。計劃不動 CLAUDE.md 注入,只動 `test_lumos.py`,需要 `anchor approve`,計劃已寫。
- `slim-uninstall-一行卸載`:不影響,理由同上。
- `design-loop`(處置閘第五步的條款綁定 INVARIANT):不影響。計劃的條款都有 `[test:]` 或 `[manual:]` 且含實字,符合那條合約。
- `lumos-cli-lifecycle`:不影響,計劃沒碰 re-inject。
- `lumos-cli-read`:不影響,計劃沒碰 search。

**實務隱患的風險類**
- 併發:無。單人、依序操作,在範圍外。
- 效能:自檢多三次短掃描(約 0.03 秒),不構成問題。SGC-17 的二次方掃描秒數已列為升級第五道。
- 資源釋放:具名管道卡住的問題已在改法一處理。
- 回滾:〈回退〉逐檔步驟齊全,消費專案的 grep 只查 `.lumos/lint.json`,而回合結束檢查只從這支檔讀命令,所以沒漏。
- 守衛面(舊版新版混用、已接地基四條規則的專案):這批規則全在 `rules-unwired/`,消費專案照範本只宣告 `sgconfig.yml`,載不到,進來那一刻看不到變化,已核對。

severity: minor
blocking: 否。不改不會讓實作者做出壞系統,只是同一節裡兩個建議值不一致。
範圍 1 新增的逾時建議跟〈檢查閘接法〉既有的一條講法對不上。
- 新增這句:大專案量冷建置秒數,『兩倍再加還原套件的時間超過預算就調高』`budget_sec`。
- 既有 SKILL 那條寫:調到『單邊建置時間的三倍以上』。
- 兩條放在同一個〈檢查閘接法〉節裡,範圍 1 沒說要統一,讀的人會拿到兩個不同的倍數。
引句:「大專案先量一次開了分析器的冷建置秒數,兩倍再加還原套件的時間超過預算就調高」
file: `skills/csharp-idioms/SKILL.md:172`(既有『時間預算』那條,寫『調到單邊建置時間的三倍以上』)

severity: minor
blocking: 否。測試還沒寫,照 S16 寫出來的測試第一次跑就紅,現場能發現。
S16 要求〈沒檢查的〉小節含『行為測試範本沒貼進專案或沒有人跑』這串字,附錄 C 的原文卻是『行為測試範本沒貼進專案、或貼了沒有人跑』,逐字對不上。
- 計劃特地對『資安證據閘分不出規則有沒有載入』那項註明粗體字要照抄、S16 釘的就是那幾個字,對範本這一項卻沒有同樣的提醒。
- 照附錄 C 落地、再照 S16 寫逐字比對的測試,會自己紅。
引句:「〈沒檢查的〉小節 應 存在,且 應 列出附錄 C 各項」
file: 附錄 C 的原文是 `**行為測試範本沒貼進專案、或貼了沒有人跑**`(snapshot 裡出現兩次)

severity: minor
blocking: 否。這是既有筆記的舊句,下個讀者會被誤導,但不影響本計劃的規則包與手冊。
範圍 6 往 `Systems/安全證據閘` 加兩行 PITFALL,卻沒改同一篇現有的一句:『寫進每份證據的 limitations』。
- 計劃自己查證過登記檔的證據項沒有 `limitations` 這個欄位,範圍 5 也特地避開這個詞。
- 實際上多帶這個鍵會被擋:`extra = sorted(set(it) - set(_SECEV_ITEM_KEYS))`。
- 照那句筆記去做,會得到 invalid。計劃把錯的指引留在它要寫進的那篇筆記裡。
引句:「登記檔的證據項沒有這個欄位」
file: `docs/lumos-toolchain-knowledge/Systems/安全證據閘.md:72` 寫『寫進每份證據的 limitations』;`scripts/lumos:9197`

severity: minor
blocking: 否。錯誤沒被當通過,只是原因被洗掉。
範圍 7『問不到』的報法沒規定括號裡放什麼。
- 規則檔 YAML 壞掉時,ast-grep 印 `Error: Cannot parse rule <路徑>` 並以結束碼 8 結束,完全沒有 entity 行。
- 實作者若只放『解析不到』,使用者看不到壞的是哪支規則檔。我的複本實跑確認有這行錯誤文字可用。
- 建議括號裡帶 ast-grep 標準錯誤的前一兩行。
引句:「或輸出解析不到,每份設定檔報一行」

**總結**:最嚴重是 minor,四條,blocking 共 0 條。
