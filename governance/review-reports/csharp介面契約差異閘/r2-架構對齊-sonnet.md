severity: major

我逐項對過秘密掃描的做法。下面先列結論表,再列 finding。

| 項目 | 相同/不同 | 說明 |
|---|---|---|
| 設定怎麼讀與驗(嚴格 UTF-8 加 JSON、鍵名精確比對加近名提醒、`type(x) is int`) | 相同 | 抽法有問題,見 H1。 |
| 三版取最嚴、被推那一版讀不懂的處理 | 相同 | 多讀一次基準那一版的設定、文件清單只取兩版,spec 有講理由(Z1、B5),理由成立。 |
| 結果種類與離開碼(0/1/2/3/128+、`blocked`/`not-scanned`/`skipped`/`passed`/`skipped-env`/`relax-deferred`、本機帳與版控帳分流) | 相同 | 寫入點照字面,對得上 `_GOV_LOCAL_PAIRS` 與 `t_gov_split_pairs_drift`。 |
| 沒檢查與沒掃完的區分、例外分階段 | 相同 | 例外分階段照 `cmd_secret_scan`。 |
| 時間預算與狀態檔(叫工具之前各帶上限、叫工具那段整次推送共用、`--push-state`) | 相同 | 狀態檔分成另一支檔是有理由的:`tips` 欄語意不同。`_ss_state_load` 要求 `tips` 是清單,契約閘寫空清單就能過。 |
| 找工具與開子程序(`_lint_wt_resolve_tool` 先用真 repo 根解出絕對路徑,再走 `_lint_spawn`,`env_edit` 逐名拿掉) | 相同 | 對得上 `_lint_spawn` 以工作目錄當專案根的限制。 |
| 放行與記帳(第五桶 `contract:`、`_lint_waivers_split` 加在最後) | 相同 | 讀寫點清單我用 grep 對過,沒有漏:`_SS_WAIVE_PREFIX` 與 `_lint_waivers_split` 的呼叫點都涵蓋到。 |
| 掛鉤接法(找註冊字樣、`pp_stop_if_signaled`、離開碼 1 才擋、其餘非零放行) | 相同 | 「11 道閘裡的 10 支」「`_CI_TEST_TOOL_STEPS` 四支」「頂層 106」「INDEX 4498 字」都與現況一致。 |
| 讀檔(`_ls_tree_items`、`_nodehome_cat_sizes`、`_nodehome_cat_blobs_capped` 帶 `sizes=`) | 相同 | 沿用 `_ss_read_blobs` 的同一套。 |
| 問版本不用 `_choice_sg_version` | 不同 | spec 有講理由:沒有最低版本與重試。理由成立。 |
| 舊版取法不用 `_rg_fork_point` 與 `_pitfalls_pushed_mainline` | 不同 | 兩者的限制我讀程式碼核對過,spec 說得對。 |

H1
severity: major
blocking: 是。共用設定讀法的抽法,放不下秘密掃描現有的驗證順序,又要滿足 S39,會改到既有那道閘的行為。
- spec 段落:範圍 2 末條與範圍 7、〈重用與抽共用〉那一列。
引句:「每道閘的驗證函式收區塊」
引句:「寫了不合法的 `specs` 不算讀不懂,它列的文件也不算數」
- 既有做法:`_ss_cfg_parse` 先驗 `budget_sec`,之後才看有沒有 `gate`、`gate` 合不合法。所以 `{"secret_scan":{"budget_sec":0}}` 與 `gate` 為 `off` 加壞 `budget_sec` 現在都是「讀不懂」。被推那一版讀不懂時,`_ss_main` 會把 `mode` 變成 `block`。
- 差在哪:
  - 驗證函式只收區塊、不知道 `gate`。要保住秘密掃描的行為,就必須先於 `gate` 判定呼叫它。
  - 這樣契約閘的 `specs` 在 `gate` 為 `off` 時也被驗,違反 S39 與範圍 2 的「不驗也不收」。
  - 反過來把驗證挪到 `gate` 非 `off` 之後,秘密掃描就會無聲改行為:壞 `budget_sec` 加 `off` 從擋變放行。
  - spec 沒說驗證函式何時被呼叫,也沒說 `_pushgate_settings` 怎麼從驗證回傳值取出時間上限。秘密掃描回的是整數,契約閘回的是 `{"specs":…,"budget":…}`,而 `_ss_settings` 現在直接取 `pushed[1]` 當上限。
  - S28 只釘空檔四元組與合法值,抓不到這個漂移。
- file: `scripts/lumos:59961` 是 `_ss_cfg_parse`,`budget_sec` 驗證在 `gate` 判定之前。
- file: `scripts/lumos:60002` 是 `_ss_settings`,`budget = pushed[1] if …`。
- 要補的:寫明驗證函式的呼叫時機與 `budget` 的取法,並加一條「`gate` 為 `off` 或缺、`budget_sec` 壞」的秘密掃描回歸條款。

H2
severity: minor
blocking: 否。這是抽共用的接縫細節,實作時既有測試會立刻紅,不是第二種做法。
- spec 段落:〈重用與抽共用〉「抽成 `_pushgate_*`」那兩列與 S28。
引句:「包裝不動它們就照綠(S28)」
引句:「`_SsNotScanned`、`_SsUnchecked` 留成子類別」
- 既有做法與差在哪:spec 只保證 `_ss_cfg_at`、`_ss_settings` 兩個名字,其餘接縫沒講。
  - 既有測試直接替換模組全域名字再呼叫包裝。`t_secret_scan_settings_merge_edges` 替換 `m._ss_cfg_at` 後呼叫 `_ss_settings`。
  - 問版本那組測試替換 `m._ss_spawn_wait` 後呼叫真的 `_ss_tool_version`。若包裝轉去呼叫 `_pushgate_spawn_wait`,替換會失效,測試會去叫真的 gitleaks。
  - `_ss_main` 用 `except _SsUnchecked`、`except _SsNotScanned` 接例外,測試用類別名字串比對。共用版若丟基底類別 `_PushGateUnchecked`,秘密掃描的接例外會漏接,走到 `except Exception` 重丟。「工具太舊」就從「沒檢查、不擋」變成「內部錯誤、擋」。
  - spec 沒寫共用函式要丟呼叫端傳入的子類別,也沒寫共用函式要透過傳入的可呼叫物件(執行時才查名字)轉發。
- file: `scripts/test_lumos.py:190195` 替換 `m._ss_cfg_at`。
- file: `scripts/test_lumos.py:190500` 到 `190507` 替換 `m._ss_spawn_wait` 並斷言 `m._ss_tool_version` 用到它。
- file: `scripts/lumos:61053` 是 `except _SsUnchecked`。

H3
severity: minor
blocking: 否。只是跟秘密掃描、Room 守衛各有一處不一致且沒講理由,不構成第二套演算法。
- spec 段落:範圍 3〈舊版取法〉第 1 步,與範圍 2 的三版。
引句:「`_push_range_start(根, 全零, 被推那一筆, 遠端名, 被推的 ref)`」
- 既有做法:`_ss_main` 取三版主線候選前先判斷 `known`,遠端名不在 `git remote` 清單裡就傳 `None`,秘密掃描還有 `_ss_remote_trust` 的五種不信遠端追蹤分支。`_rg_fork_point` 則把遠端名原樣交給 `_push_range_start`。
- 差在哪:spec 裡設定那條路(照 `_ss_main`)與基準那條路(原樣遠端名)用的主線候選集合可能不同。
  - 推送目標是網址或 `git remote` 查不到的名字時,兩處會對不上。
  - spec 也沒說為什麼基準不需要 `_ss_remote_trust` 那類檢查。方向是追蹤分支過舊會多比,所以不算漏擋,但要寫一句理由。

H4
severity: minor
blocking: 否。圖譜歸屬的補件,不影響實作。
- spec 段落:範圍 8 與 frontmatter 的 `lands_in`。
引句:「採用說明寫進 `skills/csharp-idioms/checks-catalog.md` 新的一節〈介面契約差異閘〉(家是 [[Systems/csharp規則包]])」
引句:「`skills/lumos-project-notes/commands/06-代碼審與推送.md` 加一列指令」
- 既有規則:改到的每支檔,說明要寫進那支檔的家,而且每支檔要有家。
- 差在哪:
  - `06-代碼審與推送.md` 的家是 `Systems/每輪修補差異派工.md`,不在 `lands_in`,也沒被提到。
  - `Systems/csharp規則包` 的負責範圍把 `checks-catalog.md` 的各節逐段列名,新增一節需要同時改它的 `responsibility`,spec 沒提。
  - `ARCHITECTURE.md` 與 `reference.md` 的計數是 doctor 與守衛在管,spec 已列,不再重述。
- file: `docs/lumos-toolchain-knowledge/Systems/每輪修補差異派工.md:12`,`about_code` 列了 06 檔。
- file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:6`,`responsibility` 逐段列名。
- 其餘歸屬與既有規則一致:`secret-scan`、`bound-tests-gate`(管掛鉤順序與 CI 外部工具,`about_code` 有 `ci.yml` 與 `pre-push`)、`pitfalls-lint-adapter`(管放行檔)、`reversibility-governance-ledger`(管 `_GOV_LOCAL_PAIRS`)。把共用骨架放進 `secret-scan` 並改寫它的負責範圍,spec 要人裁第 21 項已講理由,成立。

固定席節點與計劃連結節點的判斷:
- `Systems/bound-tests-gate` 的 ★INVARIANT★(code-loop check 對固定席合約綁的測試逐支真跑):不影響。這份設計不碰 code-loop check 的判定,只在它旁邊加掛鉤、CI 步驟與新測試。新條款的 `[test:]` 在實作前還不存在,但實作後才綁。
- `Systems/room-guard` 與 `Systems/test-guard`:不影響。這份設計只借它們「跟主線分岔點比」的做法,沒改它們。`_rg_fork_point` 不動。
- `Systems/reversibility-governance-ledger`:不影響。只在 `_GOV_LOCAL_PAIRS` 加兩組,寫入點照字面。
- `Systems/pitfalls-lint-adapter`:不影響。`_lint_waivers_split` 前四份順序不動,第五份加在最後。
- `Systems/csharp規則包`:不影響判定,但有 H4 的歸屬補件。
- `Systems/棧別提問表態閘`:不影響。放行沿用同一套 `lint-waive`。

最高等級:major;blocking 共 1 條
