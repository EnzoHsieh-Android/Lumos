severity: major

# 介面契約差異閘 r2 整合席審查

我替「新閘接進既有系統時扯到的每一條線」逐項核對,並對照 repo 實際程式碼。

## 已核對、對得上的數字與函式
- 頂層指令數現況 106,加一是 107。`ARCHITECTURE.md` 三處、`reference.md` 兩處,與 `t_docs_command_count` 掃全部活文件的做法一致。
- `gh release download` 步驟現況 6 個,加 prep、shards 各一步後是 8 個。`_CI_TEST_TOOL_STEPS` 現況 4 支,加一是 5 支。`t_ci_yml_*` 兩支守衛的現況與 spec 描述一致。
- 掛鉤「中斷就停」清單現況 13 行,呼叫行數 13 行。加一道閘後兩邊各加 1,`len(entries) == len(calls)` 仍成立。
- `INDEX.md` 現況 4498 字,上限 4500。`t_command_index_complete` 掃全部子檔找 `lumos contract-diff`,「只在 06 子檔加列」可行。
- `_lint_waivers_split` 的讀寫點(`_lint_waive_show`、`_lint_waive_origin`、`_lint_waivers_doctor_bits`、`_lint_waivers_ai_pending`、`_lint_waive_ack`、`cmd_lint_waive`、兩處測試)spec 都列到了。其餘呼叫 `_lint_waivers_load` 的地方只拿放行檔當指紋集合,`contract:` 鍵不會跟它們撞。
- spec 引用的函式與常數我都在 `scripts/lumos` 找得到。
- 圖譜節點的家:`secret-scan` 與新節點都用 `about_code: scripts/lumos`、`scripts/hooks/pre-push`,做法一致。

## I1 抽共用後的「舊名包裝」沒有說清楚,照字面做會讓秘密掃描既有測試紅,甚至改變行為

spec 範圍 7 與〈重用與抽共用〉。

引句:「也有測試替換 `_ss_cfg_at` 與 `_ss_settings`,包裝不動它們就照綠(S28)」
引句:「`_SsNotScanned`、`_SsUnchecked` 留成子類別」
引句:「抽完秘密掃描既有測試全綠」

問題有三處。

**1. 設定讀取的測試縫被繞過。**
- `t_secret_scan_settings_merge_edges` 把 `m._ss_cfg_at` 換成假函式,再直接呼叫真的 `_ss_settings`。
- spec 讓 `_ss_settings` 變成轉呼 `_pushgate_settings` 的包裝,而共用版讀的是 `_pushgate_cfg_at`。
- 假函式因此不會被用到,測試改成對 `/nonexistent` 做真 git 讀取,必紅。
- spec 沒寫「共用版要收一個讀取函式參數、包裝在呼叫當下才取 `_ss_cfg_at`」。

**2. 問版本的測試縫也被繞過。**
- 同一批測試把 `m._ss_spawn_wait` 換成假函式,再呼叫 `m._ss_tool_version("gitleaks", …)`,並斷言假函式被叫了 2 次。
- spec 的 `_pushgate_tool_version` 內部若直接用 `_pushgate_spawn_wait`,這個斷言必紅。

**3. 例外類別方向會讓舊行為壞掉(最嚴重)。**
- 共用版 `_pushgate_tool_version`、`_pushgate_tool_rc` 會丟 `_PushGateUnchecked`、`_PushGateNotScanned`,也就是父類別。
- `_ss_main` 的 `except _SsUnchecked`、`except _SsNotScanned` 抓的是子類別,抓不到父類別實例。
- 例外會漏到 `cmd_secret_scan` 最外層,被判成「lumos 內部錯誤」。
- 後果是:該判「沒檢查、不擋」的(工具版本太舊),變成「沒掃、擋」。
- 測試也釘死類別名:`_ss_mut_raises` 回的是 `type(e).__name__`,斷言 `kind == "_SsUnchecked"`。
- spec 要的是「共用版丟呼叫端指定的例外類別」,或「`_ss_main` 改抓父類別」,兩者擇一,但沒寫。

佐證行:
file: `scripts/test_lumos.py:190195`
file: `scripts/test_lumos.py:190500`
file: `scripts/test_lumos.py:190509`
file: `scripts/lumos:61048`
file: `scripts/lumos:61053`
file: `scripts/lumos:60773`

severity: major
blocking: 是 照字面實作會讓秘密掃描既有測試紅,且父類別例外抓不到會改變秘密掃描的「沒檢查」與「沒掃」判定,把原本放行的推送擋下。

## I2 「沒有要比的文件」這條路的實作陷阱,加上閘採用空窗期的無聲放行

spec 範圍 2、範圍 3〈取檔〉。

引句:「的那一版不驗也不收 `specs`」
引句:「⑧算要比的文件(範圍 2:被推那一版 ∪ 基準那一版的 `specs`)」
引句:「兩版各叫一次既有的 `_ls_tree_items(根, 版本, spec=[要比的每一支路徑])`」

**1. `_ls_tree_items` 傳空清單會列整棵樹。**
- 實際函式是 `if spec else` 才帶 pathspec,空清單會走「列整棵樹」那一支。
- 要比的文件集合為空時(見第 2 點),照 ⑧→⑨ 的字面寫容易直接呼叫它,等於對大型版本庫做兩次全樹列舉。
- spec 沒寫「空集合時跳過這一步」。

**2. 採用期有無聲放行的空窗。**
- 主線已開閘、分支在採用之前切出且沒合主線時,被推那一版與基準那一版的 `contract_diff` 都沒寫或是 `off`。
- 兩邊的 `specs` 都不收,文件集合為空,結果是「沒有要比的」→ `passed`。
- 但三版取最嚴算出來的 `gate` 是 `block`。
- 這條路會無聲放過分支上對文件的破壞,〈照實講的限制〉沒列。

佐證行:
file: `scripts/lumos:52420`

severity: minor
blocking: 否 空集合不讀樹是實作時一眼可補的防護,空窗期是已被「記 passed」留痕的取捨,不會讓實作者做出壞系統。

## I3 RETIRE-IF 宣稱的度量文法,現行程式碼收不下

spec〈依據來源〉末尾的 RETIRE-IF。

引句:「①`度量 contract-diff.skipped-env >= 10 近12週`」
引句:「②`度量 contract-diff.not-scanned >= 5 近4週`」

問題:
- 現行度量文法的週數上限是 8,所以「近12週」被拒。
- 種類只收 `blocked`、`warned`、`skipped-env`、`hinted`、`acked`,所以 `not-scanned`、`passed` 也被拒。
- spec 說這三條「寫成 doctor 度量文法數得出的絕對數」,不成立。
- 實作者若照抄成 `[retire:]` 會被 lint 擋。
- 〈連帶要改的既有守衛與文件〉也沒列「擴 `_SLOT_METRIC_KINDS`」這項。

佐證行:
file: `scripts/lumos:5361`
file: `scripts/lumos:5363`
file: `scripts/lumos:5490`

severity: minor
blocking: 否 這是計劃文字的撤除條件,lint 會當場擋下抄錯的寫法,不會讓閘本身出錯。

## I4 〈連帶要改的既有守衛與文件〉少列幾處

spec 連帶清單第 1、7、9 項。

引句:「`t_prepush_interrupt_stops_every_gate` 照清單逐行驗」
引句:「補排序與 CI 裝 oasdiff 各一句」

漏列的地方:
- `t_prepush_next_step_is_the_call_the_gate_ran` 的 `gates` 元組要加 `("contract-diff", {"FAKE_RCS": "contract-diff:1"})`。
  - 否則新閘的「下一步」重查指令沒有被驗,也沒人驗它交給真的 lumos 能不能解析。
- 掛鉤第 118 行註解「全套測試之前的 11 道閘」。
- `bound-tests-gate.md` 的「11 道閘」(第 168 行)與第 207 行的閘數描述。
  - spec 只列了「八道閘」。
- `.github/workflows/ci.yml` 第 102 行註解的「下面四步」要改成五步。
- 兩支 CI 守衛的 docstring 與 `★前置★` 訊息字樣的「四支」。

佐證行:
file: `scripts/test_lumos.py:91589`
file: `scripts/hooks/pre-push:118`
file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:168`
file: `.github/workflows/ci.yml:102`

severity: minor
blocking: 否 都是文字與清單漏列,不補不會讓閘行為出錯,最多讓新閘少一個測試覆蓋。

## I5 SKILL.md 的對照表描述對不上實際表格

spec 連帶清單第 8 項。

引句:「`skills/csharp-idioms/SKILL.md` 那張」

問題:
- 現行 `SKILL.md` 裡含「金鑰、連線字串進了版控」那一列的表,欄位是「外洩的路 | 誰顧 | 機器還是人」,講個資外洩。
- 不叫「什麼外洩或出錯、誰在顧」。
- 補「API 回應欄位被刪」這種相容性問題,放在這張表主題不合。
- `checks-catalog.md` 的〈資安涵蓋〉表是五欄。

佐證行:
file: `skills/csharp-idioms/SKILL.md:441`
file: `skills/csharp-idioms/SKILL.md:448`

severity: minor
blocking: 否 只是表名與位置寫錯,實作者打開檔案就看得出該放哪。

## 各節狀態
- 摘要、白話、為什麼、用詞:已讀,無 finding。
- 實測 E1–E6:已讀,無 finding。
- 範圍 1(時間預算、狀態檔、判定順序、治理帳):已讀。
  - 狀態檔「不寫 tips」要理解成「`tip=None`、`tips` 欄仍寫 `[]`」。共用的 `_ss_state_load` 在 `tips` 不是 list 時回 None,整次推送共用預算會無聲失效。
  - 這句話夠清楚,實作者看到載入函式就會處理,不另立 finding。
- 範圍 2:除 I1、I2 外,已讀,無 finding。
- 範圍 3:舊版取法 a–d 與 `_push_range_start`、`_push_mainlines`、`_push_no_mainline` 的實際行為一致。
- 範圍 4:`_lint_spawn` 的 `env_edit` 與 `_lint_wt_resolve_tool` 描述與實作一致,已讀,無 finding。
- 範圍 5:已讀,與 `_lint_waivers_split` 現況對得上。
- 範圍 6:掛鉤那一段已讀,無 finding。
- 範圍 7、〈重用與抽共用〉:見 I1。
- 範圍 8、9:CI 步驟模板與兩支守衛對得上。文件部分見 I5。
- 〈連帶要改〉:見 I4。
- 〈每樣接在哪一道〉、〈結果種類〉、〈沒裝、沒比到時怎麼講〉:已讀,無 finding。
- 〈照實講的限制〉、〈自建的機制〉、〈不做〉、〈舊否決比對〉:已讀,無 finding。
- 〈實務隱患〉:已讀,無 finding。
- 〈依據來源〉:除 I3 外,已讀,無 finding。
- 驗收條款與預期值表、落地順序、回退、要人裁、審計修正紀錄:已讀,無 finding。

## 實務隱患逐類
- **對外送出:** 無。`--open`、外部參照都已封住,lumos 自己不連網。
- **守衛面:** 見 I1。抽共用若處理不好,會改到秘密掃描的判定。
- **併發:** 無。暫存資料夾、狀態檔、放行檔寫入都沿用既有函式。
- **資源:** 無。範圍 4 的限制沿用秘密掃描,I2 第 1 點是實作細節。
- **不可逆、個資、金流:** 無。不碰付款與個資,推送被擋可重推。

## 固定席節點判讀
- `Systems/bound-tests-gate` 的 ★INVARIANT★ 是「code-loop check 對 impact 固定席上合約綁的測試逐支真跑」。
  - 這份設計沒有改 code-loop check。新增的是獨立的推送前閘,以及 CI 的工具安裝步驟,不影響這條合約。
  - 新增的真工具測試在沒裝時記成跳過,沿用秘密掃描的做法,閘只看 rc,與節點的「空殼測試 rc=0 照樣放行」描述一致。
- `room-guard`、`test-guard`、`reversibility-governance-ledger`、`pitfalls-lint-adapter`、`csharp規則包`、`棧別提問表態閘`:這幾篇我沒找到合約行(INVARIANT、IRREVERSIBLE、CHECKPOINT)。`reversibility-governance-ledger` 只在說明文字裡提到這幾個標記。設計只增加閘名與本機帳登記,不改它們的行為,判不影響。

最高等級:major;blocking 共 1 條
