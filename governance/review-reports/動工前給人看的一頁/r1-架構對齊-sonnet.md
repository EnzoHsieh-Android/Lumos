severity: major

**1. 分層與依賴方向:大致對齊,一處不對齊(併在 F1)**
- 新指令掛在 `cmd_spec_origin` 底下,收件時先看清單種類再分流,跟 `scripts/lumos:22155`(`_so_by_list`)和 `scripts/lumos:22178` 一樣。
- 寫檔用 `_drift_ledger_append`(`scripts/lumos:87874`)加寫入鎖,跟 `_er_append`(`scripts/lumos:23771`)一樣。
- 一行讀不懂就整份不收,跟 `_er_load`(`scripts/lumos:23627`)一樣。
- 待決題仍用 `question-add`、`question-set` 寫(`scripts/lumos:44162`)。
- 沒有看到跨層直呼。不對齊的是「人的回答」另走一條路,見 F1。

**2. 命名與錯誤處理:部分不對齊(F3、F4、F5)**
- 不合就整份不收、講原因、回傳碼非 0,跟 `_sa_`(`scripts/lumos:22133`)與 `_er_record`(`scripts/lumos:23786`)一致。
- 工作目錄與 14 天清除沿用既有做法(`scripts/lumos:22215`)。
- 回答紀錄的欄位、編號前綴、旗標名稱有出入。

**3. 第二種做法:不對齊(F1、F2)**
- 紀錄另存一檔有講理由(寫進〈需求原話〉會讓回過的列不再被問),這點成立。
- 判「只是同意」沿用 `_so_only_consent`(`scripts/lumos:20684`),對齊。
- 代號的收法與題目檔是第二套,計劃沒有講為什麼不能用既有的。
- 「你上次回」是新紀錄檔自己的讀法,跟分開存放的決定一致,不另列。

**4. 落點:對齊**
- `Systems/細節出處檢查` 已經收著 `_so_`、`_sd_`、`_sa_`、`_es_`、`_er_` 這幾組和 `cmd_spec_origin`(該篇〈邊界〉第一條)。`lumos-spec-origin --page*` 是同一支指令、同一支檔的延伸,寫進既有那篇即可,不必另開。
- 實作時要同步改那篇的 `responsibility` 與〈邊界〉。現在寫的是「把回答寫回計劃」,跟「回答不寫進計劃」相反。

### F1
severity: major
blocking: 是
引句:「**這份的紀錄存在自己的檔,現有的程式一支都不讀它。**」
佐證 file: `scripts/lumos:22133`

專案已經有「人回 `1A 2B`,連同題目與選項一起登記」的做法:
- `--asked` 加 `--quote`,由 `_sa_codes`(`scripts/lumos:22043`)解析,結果寫進〈需求原話〉。
- 手冊明寫人只回代號時用它(`skills/lumos-project-notes/commands/05-設計審查迴圈.md:95`)。
- `skills/lumos-project-notes/SKILL.md:54` 要求「人回了照〈怎麼問人〉登記原話」。

計劃新增 `--page-reply`,另一套語法(收 `3: 一句話`,不收 `bbaaa`),另一個存放處。

計劃只解釋了「為什麼不寫進〈需求原話〉」,沒有交代下面幾件事:
- 同一句「1A 2B」之後該走 `--asked` 還是 `--page-reply`。
- 收下後印的下一步只有 `question-set` 或改列。手冊要求的登記原話還要不要做;照手冊做,就是同一句回答記兩處,而且又回到計劃想避開的那條路。
- 解析要不要沿用 `_sa_code_tokens`、`_sa_codes`。
- `gov --stats` 數「AI 的決定被翻出」讀的是清單與〈需求原話〉(該篇 WHY 行),頁上改選 B 的不會算到。

建議在計劃補一段:寫明跟 `--asked`、手冊登記規則的分工與取捨,解析沿用既有函式。範圍 5 的手冊修改也要包含這個分工。

### F2
severity: minor
blocking: 否
引句:「所以寫計劃的 AI 另給一個題目檔,一題一筆」
佐證 file: `scripts/lumos:22089`

既有題目檔的形狀是 `{id, question, options, now}`(`_sa_shape`),手冊規定新題的 `now` 填建議的代號(手冊 05:96)。新題目檔用 `suggest` 表示同一件事,另加 `rows`、`need`。

`rows` 與 `need` 是新需求,可以理解。`suggest` 與 `now` 兩個名字、兩套驗法(新的要求逐字出現在題目裡)沒有說明。⚠ 這一條也可以看成 F1 的一部分。

### F3
severity: minor
blocking: 否
引句:「收下就在紀錄檔加一行:頁編號、人的整句原話、每一項對到哪一件與選了什麼、時間。」
佐證 file: `scripts/lumos:21916`

既有記人話的路徑都帶「誰說的」(`--who`),並用 `_so_who_refuse` 擋掉像 AI 或空的來源(`scripts/lumos:22133` 起的 `_sa_answer` 也擋)。新紀錄行沒有這一欄,也沒提這道檢查。

### F4
severity: minor
blocking: 否
引句:「頁編號是 `p-` 加 8 碼,確認編號是 `c-` 加 8 碼,都由內容算。」
佐證 file: `scripts/lumos:122942`

兩處命名容易跟既有的混:
- 自答題另發 `q-` 加 8 碼。它是待決題,既有編號是 `Q<n>`(`scripts/lumos:44162`),大小寫一字之差卻是兩套。
- 既有 `--reply r-…` 是寫計劃的 AI 回應被點名的列(`scripts/lumos:23824`)。新的 `--page-reply` 是人的回答,既有記人回答的旗標是 `--answer`、`--asked`。

### F5
severity: minor
blocking: 否
引句:「冒號後面整句只有同意或交給你的意思」
佐證 file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:99`

專案對「不知道,你先弄」已有固定去處:手寫原話標 `交給AI`,再跑 `question-set status=交給AI`(`Systems/細節出處檢查` 決策 d3)。新指令遇到這類話只要求寫代號,沒有指向那條路。建議拒收訊息同時印出這個做法。

不對齊共 5 條,blocking 1 條
