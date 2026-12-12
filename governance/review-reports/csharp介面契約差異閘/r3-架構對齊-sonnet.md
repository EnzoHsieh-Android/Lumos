severity: minor

整份和秘密掃描的做法對得上,沒有會擋下實作的問題。差異處(自寫設定讀法、問版本不吃共用預算、直接叫 `_push_range_start`)都有講理由,理由也站得住。下面三條是補寫就能收的缺口。

## 逐項對照(相同/不同)

- 設定怎麼讀與驗:不同,有理由。
  - `gate` 是 `off` 時不驗 `budget_sec`,秘密掃描是先驗。spec 講了原因(關著的那一版其他鍵不影響判定)。
  - 專案其他閘(`_note_shape_config`、`_nodehome_config`、`_lint_new_config`)也是各寫各的設定讀法,所以自寫符合既有做法。
- 三版取最嚴:相同。`_push_mainlines` 的用法、`known` 判法、放寬延後都照 `_ss_main`。`_ss_remote_trust` 不叫,理由寫了。
- 結果種類與離開碼:相同。0、1、3、2 與 128+訊號;帳種類 `blocked`、`not-scanned`、`warned`、`skipped-env`、`relax-deferred`、`skipped`、`passed`。
- 沒檢查與沒掃完的區分、最外層例外分三種:相同。
- 時間預算與狀態檔:相同,有一處不同並有理由。
  - 相同:兩種上限分開、`_ss_state_load`、`_ss_state_save`、`_ss_spent`、`_ss_late`。
  - 不同:問版本不吃共用預算,理由是 U2。
  - 狀態檔另開一支,避免 `tips` 欄被秘密掃描誤讀,理由站得住。
- 找工具與開子程序:相同。`_lint_wt_resolve_tool` 先用真的 repo 根解出絕對路徑,再交 `_lint_spawn`;我讀 `_lint_spawn` 確認這樣寫才能避開它以工作目錄當專案根的檢查。
- 放行與記帳:相同。五桶的讀寫點我對過程式,`_lint_waivers_split` 的呼叫端與以 `_SS_WAIVE_PREFIX` 判斷的點都列到了。
- 掛鉤怎麼接:相同。找註冊字樣、`pp_stop_if_signaled`、rc1 印逃生段、其他非零放行,和秘密掃描那一段一致。
- 訊息怎麼印:相同。`_say_block`、`_out_clean`、`_lint_waive_cmd` 原樣叫。
- 舊版取法:不同,有理由。直接叫 `_push_range_start`、舊值給全零,這和 `_rg_fork_point` 的問法相同,但不收成 None,讓呼叫端分得出四種回傳。這道閘要的是「一個起點」,不是秘密掃描那種「遠端還沒有的提交集合」,所以用 `_push_range_start` 沒選錯。

J1
severity: minor
blocking: 否 判準:順序沒寫清楚,不會改變既有閘的行為。
- spec 段落:範圍 1〈判定順序⑩〉與〈暫存資料夾與收尾〉,範圍 4〈找工具〉。
- 既有做法:秘密掃描的 `_ss_run_tool` 先建暫存資料夾並裝好訊號處理器(`_lint_wt_begin`),再問版本。
- 差在哪:spec 要「問版本」用 `_ss_spawn_wait`,它需要暫存資料夾放輸出檔,子程序也得登記進登記表,SIGTERM 才收得到。spec 另一段卻寫「確定要叫工具」才叫 `_lint_wt_begin`、才建暫存資料夾,沒說問版本發生在這之前還是之後。
- 後果:如果問版本排在 begin 之前,卡在問版本的 5 秒內收到 SIGTERM,子程序不在登記表裡;而且那時還沒有暫存資料夾可用。
- 補法:寫明問版本在 begin 與 mkdtemp 之後;oasdiff 沒裝時只做 `_lint_wt_resolve_tool`(它不需要暫存資料夾),不建暫存資料夾。
引句:「問版本每次 5 秒、逾時再問一次(照 `_ss_tool_version` 的常數 `_SS_VERSION_TIMEOUT`)」
引句:「這道閘自己寫一支問版本,用 `_ss_spawn_wait` 開程序」
file: `scripts/lumos:60804` 秘密掃描的問版本在 `_ss_run_tool` 裡,晚於 `scripts/lumos:61152` 的 `own = _LINT_WT_REG is None` 與 `_lint_wt_begin`。

J2
severity: minor
blocking: 否 判準:只影響近名提醒要不要印,不決定閘開不開。
- spec 段落:範圍 2〈設定〉。
- 既有做法:`_ss_cfg_hint` 的近名判準,`near_to` 在 `scripts/lumos:59941`,除了相同、差一字、相鄰對調,還有「開頭比對(較短的一方至少 5 個字)」,而且頂層與段內方向不同。`Systems/secret-scan` 的 WHY 也記了這條,它是好幾輪審查才定下來的。
- 差在哪:spec 說「照 `_ss_cfg_hint`」,括號只列了前三種,漏了開頭比對與方向。照括號實作,`contract_diff_enabled`、`budget_seconds` 這類常見打錯會不出聲,和秘密掃描的行為分叉。
- 補法:二選一。要嘛逐條寫明開頭比對與方向規則,要嘛明說兩者的近名行為刻意不同。
引句:「近名判準照 `_ss_cfg_hint`(拿掉大小寫、底線、連字號再比,用既有的 `_levenshtein_le1`、`_ss_swapped`;」

J3
severity: minor
blocking: 否 判準:只是文件缺口,實作者讀程式可補。
- spec 段落:〈重用〉表。
- 既有做法:`_ss_record`、`_ss_record_unchecked`、`_ss_record_passed` 把閘名寫死成 `secret-scan`;`_ss_ai_note` 寫死「秘密掃描的放行」字樣並取 `secret=True`。
- 差在哪:表裡「原樣叫」與「不叫」兩欄都沒列這幾支。實作者可能誤叫 `_ss_record` 而把帳記到秘密掃描名下。spec 其他地方只寫「寫入點照秘密掃描寫成字面」和「照 `_ss_ai_note`,取第五桶」,沒說是另寫一支。
- 補法:把這四支補進「不叫」欄,註明另寫 `_cd_record*` 與 `_cd_ai_note`。
引句:「寫入點照秘密掃描寫成字面,既有的 `t_gov_split_pairs_drift` 照字面找」
file: `scripts/lumos:60928` `_ss_record_passed` 寫死 `"secret-scan"`;`scripts/lumos:60905` `_ss_ai_note` 取 `secret=True`。

## 固定席節點逐條判

- `Systems/bound-tests-gate`:不影響。
  - 它的 ★INVARIANT★ 管的是 `code-loop check` 對綁定測試的真跑,這份設計沒碰那條路徑。
  - spec 要改它的兩條 WHY:「八道閘」改九道、「11 道閘」改 12 道。我對過現行文字,枚舉本來就是八道與 11 道,CI 裝工具那條也確實是「四步」,加一步成五步,數字都對。
- `Systems/secret-scan`:不影響。spec 只加一句連結,不改它的負責範圍。
  - 已有跨閘呼叫的先例:`scripts/lumos:77204` 在秘密掃描區塊之外呼叫 `_ss_git_each`。
  - `_ss_swapped` 的文件字串寫「只給秘密掃描」,新閘叫了之後就不準了,實作時順手改。
- `Systems/pitfalls-lint-adapter`:不影響既有行為。
  - 放行檔從四份變五份,既有四份的順序不動,`[3]` 取秘密掃描那份的呼叫點照舊對。
  - 讀寫點清單完整,涵蓋 `scripts/test_lumos.py` 的兩處(`:159563`、`:188963`)。
- `Systems/reversibility-governance-ledger`:不影響。本機帳名單 `_GOV_LOCAL_PAIRS` 加兩種,和上次加秘密掃描兩種是同一做法。這篇沒寫負責範圍,但 WHY 已涵蓋這件事。
- `Systems/csharp規則包`、`Systems/每輪修補差異派工`:不影響。
  - `checks-catalog.md`、`SKILL.md` 與 06 指令頁都在各自的 `about_code` 裡。
  - `ARCHITECTURE.md`、`reference.md`、`INDEX.md` 沒有家,但 `.md` 不在 `_NODEHOME_CODE_EXTS`,不會觸發「每支檔有家」的新違規。
- `Systems/room-guard`、`Systems/test-guard`:不影響。`_rg_fork_point` 一行不動,spec 的「用分岔點」與它們否決的做法同方向。
- `Issues/推送前其他閘的範圍在合過主線時會多算`:不影響。
  - 這份用的是該 Issue 說的收斂路 `_push_range_start`,沒有新增第四套範圍算法。
  - spec 沒打算回寫這篇 Issue 的消費者清單,可順手補一句,不算缺陷。

最高等級:minor;blocking 共 0 條
