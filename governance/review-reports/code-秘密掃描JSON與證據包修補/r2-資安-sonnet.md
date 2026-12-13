severity: minor

我沒找到能直接利用的洞,這份修補在三類範圍內也沒有新的回歸。下面兩條都只是縱深防禦,不阻擋。

## 三類逐類

**① 提示注入:已看,無。**
- 我造了檔名和規則名帶換行、框線字元、U+202E、U+2028 的證據包,直接丟給 `_lens_evidence_text`。
- 輸出全被 `_lens_author_name_show` 跳脫成 `‹…\u000a…›`,注入框內的外來字串沒有逃出框外。
- `--json` 用 `json.dumps`,真實檔名 `ev\nil"fi\le.txt` 也只印成一行。
- 指紋不進派工詞,只進證據包 JSON。

**② 讀寫與執行越界:有 1 條 minor(推論),見下。**
- `--out` 指到 `governance/review-reports/lnk -> ../outside` 的符號連結。
- `--out` 的路徑段超長(300 字)。
- `--out` 含 `..` 逃出 repo。
- 以上三種都在收集前就被擋,`out_outside_repo`,外面的資料夾沒被寫入。
- `--json` 路徑沒有寫治理帳或狀態檔的出口:我把秘密掃描區段(`_SS_CFG_REL` 起到 `cmd_secret_scan`)裡所有寫入點全列出來看。
  - 治理帳的四個出口(`_ss_record`、`_ss_record_unchecked`、`_ss_record_passed`、`_ss_state_save`)都先判斷 `_SS_QUIET`。
  - 唯一不先判斷的 `_ss_say_skip_env` 只呼叫 `_ss_say` 與 `_ss_record`,兩者內部各自判斷。
  - 我沒有帶 `LUMOS_SKIP_*` 實跑,這部分是讀程式判斷。
- 掃描工具一律帶 `--redact`,並拿掉 `GITLEAKS_CONFIG`、`GITLEAKS_CONFIG_TOML`。實測 hits 只有 rule、file、line、commit、fingerprint 五欄,沒有秘密原文。
- `preexec_fn` 只做 `SIG_UNBLOCK` 加既有的寫檔大小上限,沒有多繼承別的東西。
- 新增的 `reg["dirs"]` 鍵在原始碼裡沒有其他用法,不會誤刪 `lintbase-*`。

**③ 非刻意一步繞過:已看,無。**
- 被審分支改 `evidence_pack.gate` 或 `secret_scan.gate` 都關不掉證據包。
  - 把設定改成 off、刪掉設定檔、換成指向 repo 外的捷徑檔,三種都試過。
  - 秘密掃描照樣取三版最嚴(基準版的 block 仍生效),證據包開關照樣讀分岔點。
- 就算沒掃,證據包也寫成「資安沒掃到:<狀態>」,不會寫成乾淨。

## findings

**F1 已放行的命中在證據包只留筆數,審查席看不到是哪一筆**
severity: minor
blocking: 否
引句:「已放行的命中 {n} 筆」
- 攻擊路徑(推論):
  - 誰:被審分支的作者(AI)。
  - 從哪:`lumos lint-waive secret:<指紋>`。
  - 送什麼:對真秘密的指紋放行。
  - 拿到什麼:該筆從 `hits` 與「逐條必答」清單消失,審查席只看到「部分沒檢查:已放行 1 筆」,沒有檔和指紋可以追。
- 四件寫不全的地方:「AI 放的秘密放行要逐筆 `--ack`」那道由推送閘處理,不在這份 diff 裡,我沒驗證它。
- file: `scripts/lumos:84018`(`_EVIDENCE_SECRET_UNSEEN_WORDS`),`scripts/lumos:62086` 附近 `_ss_waived_count`
- 重現:`lint-waive secret:ccf1af9d50248264 --rule stripe-access-token --file cfg.env --note "測試用的假金鑰放行驗證"` 後跑證據包。
  - 修後:`'掃完,1 筆命中;沒看到:已放行的命中 1 筆'`、state `partial`。
  - 修前 e5465cc:`--json` 少了 `unseen`,hits 直接少一筆,看不出有放行。
- 歸因:有證據的原有漏查。修補已改善為至少標出有放行,未判定是否要列出被放行的指紋。

**F2 秘密掃描暫存資料夾的登記與建立之間有極短空窗**
severity: minor
blocking: 否
引句:「_ss_tmp_register(tmp, own)」
- 攻擊路徑(推論):
  - 誰:使用者本人或 AI。
  - 從哪:證據包執行中,恰在 `tempfile.mkdtemp` 回來、`_ss_tmp_register` 登記之前送 SIGINT 或 SIGTERM。
  - 送什麼:訊號。
  - 拿到什麼:`lumos-secret-scan-*` 暫存資料夾沒被登記,強制結束收尾刪不到。
- 資料夾權限是 0700,報告帶 `--redact`,洩漏面很小。
- 我沒有造出這個空窗的重現。
- file: `scripts/lumos:62127`(`_ss_scan` 內 `mkdtemp` 之後)
- 歸因:未判定。登記是新增的,但空窗在修前同樣存在。

## 三問(附 claim、input、expected、case_source、前後命令結果、attribution)

**① 原問題的修復效果**

| claim | input | expected | 修前 e5465cc | 修後 e3543505 / 快照 | case_source | attribution |
|---|---|---|---|---|---|---|
| 證據包開關改讀可信版本 | 起點是分支自己 `off` 設定的那一版(`554ea1b`),用 `_evidence_pack_config` | `on` | `{'mode': 'off'}` | `{'mode': 'on'}` | 我自造 t1 repo,`run1.py` | 有證據的修復效果 |
| `--json` 帶出放行與 UTF-16 的筆數 | UTF-16 檔含 AKIA 金鑰;另一組放行一筆 | `unseen` 非零,證據包記 `partial` | 無 `unseen` 欄 | `utf16:1` 時記 `沒看到:UTF-16 檔 1 支`;放行時記 `waived:1` | 同上 | 有證據的修復效果 |
| `--out` 路徑段超長在動手前擋下 | 300 字路徑段 | `out_outside_repo` | 未驗(沒對修前跑這一條) | 擋下並寫明原因 | 同上 | 修前未判定 |

作者的守衛測試我在快照上各跑了關鍵字子集,全過:

| 關鍵字 | 結果 |
|---|---|
| `t_evidence_gate_trusted_ref` | 5 passed |
| `t_secret_scan_json` | 75 passed |
| `t_evidence_pack_secret` | 47 passed |
| `t_lint_spawn_child_mask_clean` | 7 passed |

**② 修補處的正常、錯誤與相鄰呼叫路徑**
- 正常路徑:`secret-scan --json` 與證據包實跑,命中與指紋照常帶出,沒有掃到的檔名或原文。
- 錯誤路徑:設定捷徑檔、設定被刪、gate off,都沒讓證據包消失;不是 `scanned/nothing` 的狀態不帶 hits。
- 相鄰路徑:寫端的 `--out` 仍然在 `_repo_walk_lstat` 把 ENAMETOOLONG 判成「判不了」,讀端才當不存在,兩端分得開。
- 我沒有跑到的:`_isolated_worktree_sweep` 對符號連結的行為只讀了程式。`d.is_dir()` 會跟著連結走,但 `shutil.rmtree` 對連結會失敗、被 `ignore_errors` 吞掉,git 也只會移除已登記的工作樹,不構成刪外部資料。這一條未實跑,列未判定。

**③ 新發現在修前、修後各是什麼**
- F1:修前連「有放行」都看不到,修後只看到筆數,是改善。
- F2:前後無差異,未判定。

## 看過的檔
- `docs/lumos-toolchain-knowledge/Issues/證據包截斷多刪與測試缺口.md`
- `docs/lumos-toolchain-knowledge/Projects/證據包產生與派工注入_計劃.md`
- `docs/lumos-toolchain-knowledge/Systems/secret-scan.md`
- `docs/lumos-toolchain-knowledge/Systems/證據包.md`
- `governance/anchor-baseline.json`(我只看了 diff 結構,未驗簽章)
- `scripts/lumos`(`secret-scan`、證據包、`_repo_walk_lstat`、`preexec`、sweep 各 hunk)
- `scripts/test_lumos.py`(與本席三類相關的案例)
- `skills/lumos-design-loop/templates.md`
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`

我的臨時目錄 `/tmp/lumos-seat-work/code-秘密掃描JSON與證據包修補/資安-sonnet` 已用字面指令刪除。刪之前 `lsof` 顯示有一個 git 程序(pid 9006)還開著裡面的 pack 索引檔,不是我記下的 pid,我沒有動它。

最高嚴重度:minor
