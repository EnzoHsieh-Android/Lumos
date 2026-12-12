severity: minor

我對照了差異與秘密掃描那一族,結構對得上。沒有第二套開程序、逾時、暫存清理、路徑限制或印字消毒的做法,也沒有跨層直呼。下面三條是小處不一致,另有一條掛鉤一致性的確認。

## 問 1 分層與依賴方向:對齊

- 新指令的離開碼、`--diff`、`--push-remote`、`--pushed-ref`、`--push-state` 的互斥檢查,以及 `--repo` 走 `_anchor_repo_root`,都跟 `cmd_secret_scan` 相同(`scripts/lumos:61860`)。
- 外層例外也分同樣三種:設了略過就略過;還不知道閘開沒開就沒檢查;已知開著就沒比到。
- 判定順序同樣是解提交、讀三版設定、環境變數略過、放寬延後、再走本體(`scripts/lumos:61893`)。
- 開程序與等待、狀態檔存取、逾時判斷、git 逐項上限都是直接呼叫 `_ss_` 函式。這是計劃裁過的做法,不算第二種。
- 取基準重用 `_push_range_start`,傳全零舊值只問分岔點。Room 守衛已有同樣呼叫(`scripts/lumos:60202`)。
- 列樹重用 `_ls_tree_items`。放行檔分桶沿用 `_lint_waivers_split` 加一份。
- 暫存目錄用 `_lint_wt_begin` 加 `tempfile.mkdtemp` 加 `shutil.rmtree`,寫法同 `scripts/lumos:62045` 附近。
- 掛鉤那段(`scripts/hooks/pre-push`)的接法一致:
  - 先 grep `add_parser`,舊 lumos 只在設定檔有該鍵時提醒。
  - `pp_stop_if_signaled` 與 `pp_record_block` 的用法相同,離開碼 1 擋、其餘非零放行。
  - 中斷就停清單和閘數註解都已更新。
  - 狀態檔另開 `contract-diff-state.json`,沒跟秘密掃描共用。這點刻意,而且對。
- CI 的 oasdiff 安裝步驟照 gitleaks 逐行複製,下載、sha256、放進 PATH 都一樣。

## 問 2 命名與錯誤處理:大致對齊

- 命名全用 `_CD_` 與 `_cd_` 前綴,常數與函式的拆法跟 `_SS_` 一一對應。
- 記帳走 `_gate_event_or_warn`;進本機帳的 skipped 與 passed 在寫入點寫成字面。`_KNOWN_GATES` 與 `_GOV_LOCAL_PAIRS` 都有登記。
- 印字用 `_out_clean`,放行指令用 `_lint_waive_cmd`,擋下的第一行用 `_say_block`,都跟鄰居一致。
- 缺口見 C3。

## 問 3 第二種做法:沒有,但有兩處值得記

- 沒有另一套讀設定、開程序、暫存清理或印字消毒。
- 路徑檢查 `_cd_spec_bad` 是新寫的。repo 內本來就沒有統一的「路徑限在 repo 內」函式,`_tg_rb_path_ok`、`_kt_sit_path_ok` 以及多處行內的 `".." in …split("/")` 各寫各的。所以這裡沒有既有做法可對。
- 其餘見 C1 與 C2。

### C1 照抄四支函式而沒參數化
severity: minor
blocking: 否

引句:「近名判準照 _ss_cfg_hint 一字不差(轉小寫、拿掉底線與連字號後相同、只差一個字、相鄰兩字對調、」

- 新增了 `_cd_cfg_hint`、`_cd_settings`、`_cd_tool_version`、`_cd_ai_note`,各是對應 `_ss_` 函式的複本,只換了鍵名、字串與版本號。
- `_cd_cfg_hint` 裡的 `near_to` 邏輯跟 `_ss_cfg_hint` 的 `near_to` 逐字相同。原件是函式內的 lambda,所以沒辦法直接呼叫,只能複製。
- 日後調整近名判準,要改兩處。
- 計劃已記「刻意不抽共用骨架」並附回頭看的日期,所以標 ⚠ 交編排者:這算計劃裁過的重複,還是第二份做法。

### C2 悄悄依賴秘密掃描專用的常數
severity: minor
blocking: 否

引句:「blobs = _nodehome_cat_blobs_capped(repo_root, [o for _p, b, t, _sb, _st in keep for o in (b, t)], _VAULT_SAFE_FILE_MAX,」

- 這道閘用 `_SS_READ_TOTAL`(64 MiB 總量)、`_SS_REPORT_MAX`(oasdiff 輸出上限)、`_SS_ERR_READ_MAX`、`_SS_VERSION_TIMEOUT`、`_SS_LIST_MAX`、`_SS_AI_SHOW`。
- 它還透過 `_ss_spawn_wait(rss=True)` 吃 `_SS_RSS_MAX`(2 GiB)。
- 秘密掃描的註解把這幾個數字當作 gitleaks 的量測值,例如「一支 239MB 的檔實測吃 1.3GB」。`_SS_REPORT_MAX` 還是 `_LINT_SARIF_MAX_BYTES` 的別名。
- 計劃寫死的「單檔 2 MiB、總量 64 MiB」,在程式裡沒有 `_CD_` 自己的名字。
- 後果:有人為了秘密掃描調這些值,契約差異閘的上限會無聲跟著變。
- 測試已經靠 `m._SS_REPORT_MAX = 64` 改這個值來驗輸出上限,等於承認耦合存在。
- 對照:`scripts/lumos:60736` 到 `60786` 的常數表。

### C3 指令登記少兩處,鄰居都有
severity: minor
blocking: 否

引句:「room-guard·test-guard·secret-scan(掃秘密) / note-audit prepare·record·check·skip·reread-*(回頭重讀)」

- `skills/lumos-project-notes/commands/INDEX.md:38` 的路由列有 room-guard、test-guard、secret-scan,沒有 contract-diff。檔案現在 4498 字,上限 4500,可能是字數卡住。
- 測試包沒有對應的登記測試。鄰居各有一支:`t_secret_scan_registered`(`scripts/test_lumos.py:191301`)、`t_room_guard_registered`(`:130526`)、`t_test_guard_registered`。它們檢查 `_KNOWN_GATES`、`_GOV_LOCAL_PAIRS`、`--help`、`HELP_WHEN`、INDEX.md 與 06。
- 新測試只有 `t_contract_diff_docs_mention` 看 06 與型錄。
- 指令總數有通用守衛(ARCHITECTURE.md 與 reference.md 都已改成 108),所以不會整個漏掉。

不對齊共 3 條,其中 major 0 條。

最高等級:minor
