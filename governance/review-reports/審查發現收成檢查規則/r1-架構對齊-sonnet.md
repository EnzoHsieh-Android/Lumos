severity: major

## 第一問 分層與依賴方向
新指令的放法大致跟鄰居一樣,沒有跨層直呼的問題。
- 新函式放進 `scripts/lumos` 單檔,前綴 `_fr_`,沿用鄰居做法。
- 列帳走 `_canary_ledger_rows`(`scripts/lumos:28530`),追加走 `_jsonl_append_verified`(`scripts/lumos:26173`)。
- 子指令群組走 `add_subparsers`,跟 `loop`(`scripts/lumos:109314`)同形。

重複造輪子的問題歸在 A1、A2、A3。

## 第二問 命名與錯誤處理
結構對,但有兩處細節跟鄰居不一致,列在 A4、A5。
- 沒有確認到不一致的部分:
  - 用法錯 rc 2、唯讀查詢 rc 0,跟 `cmd_rule_check`、`cmd_loop_escape_stats`(`scripts/lumos:28048`)一致。
  - 理由至少 4 字的慣例有計劃自己引的既有規矩。
- 「找到幾條都 rc 0」是刻意跟 `cmd_rule_check`(有問題回 1)不同,計劃已寫明是只報不擋,不算不一致。
- 函式前綴 `_fr_` 偏縮寫,但 `_nh`、`_tg_fn`、`_dref` 也有先例,屬風格,不列。

## 第三問 第二種做法
引入了三處:另寫一套改到的行、另寫一套席報告切段、另開一份類別表。AST 判讀與「印給人貼的指令」沒有第二種做法。

## A1 另寫一套「改到的行」,既有已有兩支
severity: major
blocking: 是
引句:「`--diff A..B` 時,`git diff -U0 A..B` 的 `+` 行(新增或改寫後的行)」
佐證:既有 `_diff_added_lines`(`scripts/lumos:51077`,回 `{檔: set(新行號)}`)與 `_notelines_parse_added`(`scripts/lumos:63332`,包 `_notelines_parse_hunks`,同樣吃 `-U0`、回 `{新路徑: [(行號, 文字)]}`)。計劃第 6 項、S9 只寫判準,沒寫重用哪一支。已經有兩支,再自寫第三支就是第二種做法。這份計劃自己要量的正是「另寫一套沒用既有」。

## A2 `_fr_findings` 自己切席報告、自己抽嚴重度,沒走既有解析
severity: major
blocking: 是
引句:「標題行認 `##` 到 `####` 加編號(英文字母 1 到 3 個加數字)加標題,抽每條發現(標題、嚴重度取段內第一行 `severity:`」
佐證:既有嚴重度的單一解析是 `_report_severity_lines`(`scripts/lumos:23931`),用 `_SEV_DECL_LINE_RE` 逐行 fullmatch、剝 BOM、用 `_visible_lines(keep_fenced=False)` 排掉圍欄內。`_report_items`(`scripts/lumos:24130`)負責逐條序號,`_quote_full_span_items`(`scripts/lumos:46507`)負責引句段。計劃「段內第一行 `severity:`」沒排圍欄、沒剝 BOM。席位在圍欄裡示範 `severity: blocker` 就會算進統計,這正是 `scripts/lumos:23938` 註解說修過的坑。
⚠ 交編排者:計劃是按 `## F1` 標題切段,既有解析是按 severity 行編序號,兩者的「條」口徑不一定相同。建議的做法是切段自寫,但嚴重度抽取改呼叫 `_report_severity_lines`,並在計劃寫明為什麼口徑不同。

## A3 另開一份類別表,與既有 `fix.json` 的 `category` 並存
severity: major
blocking: 是
引句:「常數 `_FR_CLASSES`(〈量測〉(b) 那 20 類加 subprocess-timeout、atomic-write、crlf-bom、decode-error、type-shape、substring-match、json-text-parity、time-tz、lint-basic,共 29 類」
佐證:既有分類常數 `_FIX_CHECK_CATEGORIES`(`scripts/lumos:29058`)有 10 類(escaping、path、nesting、output-path、name-collision、concurrency、perf-memory、boundary、test-gap、other),編排者修補時每組都要填,並有「同類連兩輪」檢查。
- 計劃〈量測〉自己引了這組分布(boundary、escaping、path、output-path、name-collision……),又另立 29 類。
- 兩套命名同義不同名:`path` 對 `path-boundary`、`escaping` 對 `shell-quote`、`perf-memory` 對 `perf`。
- 計劃沒寫兩套的對應,也沒寫為什麼不用既有的。
- 標題關鍵字掃描(席報告)與 `fix.json` 結構化欄位的取材不同,這是有理由並存的,但計劃必須講出來並給對照。

## A4 新帳另開,沒說為什麼不放既有帳或圖譜
severity: minor
blocking: 否
引句:「追加一筆到 `docs/.finding-rules-log.jsonl`(新增)(走既有 `_jsonl_append_verified`」
佐證:
- 多本各管一事的 `docs/.*-log.jsonl` 帳本是既有做法(`docs/.escape-log.jsonl`、`.kill-log.jsonl`、`.bypass-log.jsonl`),寫入走 `_jsonl_append_verified`,結構對得上。
- 但「接受或拒絕、附理由、下次不再提」在既有是兩條現成路:否決走圖譜 `lumos rejections`(`scripts/lumos:109674`),決策走 `lumos decision-add`。
- 計劃只比對了 `lumos rejections` 的舊否決,沒說為什麼被拒類別不寫進否決或決策。
- ⚠ 這點我判不準,交編排者:新帳或許合理,因為被拒的是「機器產生的候選」而不是設計決策。建議計劃補一句理由。
- 另外讀這本新帳用什麼讀法計劃沒寫,沒指到 `_canary_ledger_rows` 那種逐行容錯讀法。

## A5 四個子指令沒有 `--repo`,與同族的 `rule-check`、`rule-gap` 不一致
severity: minor
blocking: 否
引句:「`lumos finding-rules stats [--json]`」
佐證:`rule-check` 與 `rule-gap`(`scripts/lumos:110077`、`:110081`)都帶 `--repo` 並用 `_anchor_repo_root`(`scripts/lumos:54592`),找不到 repo 時印「✗ rule-check: 從目前目錄往上找不到 git repo」並回 rc 2。計劃的 `_fr_findings(repo)` 要 repo,四個子指令的簽名卻沒列 `--repo`,錯誤訊息形狀也沒指定。

## 第四問 落點
- 新開 `Systems/審查發現收成規則`:合理。收集流程、類別表、決策帳在既有節點裡沒有現成的家。
  - `pitfalls-lint-adapter`(180 行)管自寫規則的出口閘,計劃已寫清界線。
  - `canary-audit`(195 行,status 是 deferred)管審查帳,也不適合再塞新負責範圍。
- 下面這條落點問題算不對齊:

## A6 `lands_in` 列兩篇、實際只加一行 SEE,真正會變的現況落在別處
severity: minor
blocking: 否
引句:「[[Systems/design-loop]] 與 [[Systems/pitfalls-code-loop]] 各加一行 `SEE:[[Projects/審查發現收成檢查規則_計劃]]`」
佐證:
- 這兩篇都沒寫負責範圍(design-loop 276 行、pitfalls-code-loop 442 行),只加 SEE 連結,等於沒有寫進現況。
- 第 9 項「`finding-rules check` 進代碼審前置步驟」、第 1 項「intake 的明確標記」是流程現況,這些寫在技能文件,不在這兩篇。
- 新增的 `.lumos/rules/finding-rules.json` 註冊成自寫規則,會改變 `pitfalls-lint-adapter` 的現況(它管 rule-check 的規則來源),但該篇不在 `lands_in`。
- 建議:要嘛把 `lands_in` 改成實際會動內容的節點,要嘛說明那兩篇只掛連結。

不對齊共 6 條,其中 major 3 條
