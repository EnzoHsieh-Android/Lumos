severity: major

三問都以 `/Users/enzo/harness/lumos-evidence-scope6/scripts/lumos` 對照。我只讀不改,沒有跑任何指令改動 repo。

## 問 1:分層與依賴方向
大致對齊,只有一處例外。
- 證據包取得密鑰掃描結果,是在同一個程序裡呼叫 `cmd_secret_scan(as_json=True)`,再用 `redirect_stdout` 收那一行。這是走 secret-scan 的 JSON 介面,沒有跨層直讀 gitleaks 輸出。鄰居 `_evidence_pitfalls_source` 對 `cmd_pitfalls(as_json=True)` 也是這樣做(`scripts/lumos:83171-83178`),所以對齊。
- 共用寫入 `_review_reports_write`、分岔點讀設定用 `_residual_blob_at`、借登記表用 `_choice_shard_hold_lint_reg`,放的層和依賴方向都跟鄰居一樣。
- 不對齊的一處:證據包開關讀分岔點設定的寫法(見 finding 1)。

## 問 2:命名與錯誤處理
大致對齊,有三處小差異(finding 2 到 4)。
- 對齊的部分:
  - `_lens_evidence_fail_text` 加了「代碼要先登記」那道檢查,跟 `_dispatch_lens_fail`(`scripts/lumos:81569`)、`_spec_freeze_fail`(`scripts/lumos:82573`)一致。
  - `_lint_spawn_preexec` 跟 `_lint_spawn_mask`、`_lint_spawn_unmask`(`scripts/lumos:49261`)同一組命名。
  - `--json` 的 hits 欄位名(rule、file、line、commit、fingerprint)跟證據包條目欄位一致。
- 差異的部分:
  - 靜音開關用模組全域旗標。
  - 狀態字串一邊有 `kind` 欄位、一邊在外層推導。
  - `--json` 的離開碼語意跟鄰居不同。

## 問 3:第二種做法
有一處,算 major。
- 其他共用函式都改用既有的:`_sha256_bytes`(`scripts/lumos:21094`)、`_review_reports_write`(抽自 `_spec_freeze_finish`)、`_choice_shard_hold_lint_reg`、`_residual_blob_at`。
- `_lint_spawn_preexec` 是新增能力,不是重複寫法。`_lint_wt_fsize_cap()` 本來就回傳 preexec_fn,新函式只是包一層合併,沒有跟既有函式撞功能。
- 不對齊的一處是 `_evidence_pack_config`(finding 1)。

## 不對齊的 finding

### 1. 證據包開關自己手寫「讀某版 config.json、解析、判狀態」,沒用既有的 `_lumos_config_at_ref` 與 `_trusted_decl_ref`
severity: major
blocking: 是
引句:「st, raw = _residual_blob_at(repo_root, ref, ".lumos/config.json", timeout=20)」

- 要讀被審分支以外那一版的宣告時,專案已經有一組共用寫法:
  - `_lumos_config_at_ref`(`scripts/lumos:73649`)讀那一版並回 ok、missing、unreadable、git-failed 四種狀態。
  - `_trusted_decl_ref` / `_lens_trusted_ref`(`scripts/lumos:73699`)算出該讀哪一版。
- 同一支 `dispatch-lens` 裡的鄰居都走這組:
  - 目標架構段:`_trusted_decl_ref(root, b, no_mainline_reads_base=False)`(`scripts/lumos:81524`)。
  - 角色段:`scripts/lumos:45275-45276`。
  - `_choice_skip_dirs_at`:`scripts/lumos:88703-88706`。
- 新寫法繞過了這組,造成兩處不同:
  - **讀取流程另寫一套。** 自己用 `_residual_blob_at` 加手寫的 missing、非 ok、json 解析、dict 判斷,而不是 `_lumos_config_at_ref`。docstring 說「照 `_ss_cfg_at`」。但 `_ss_cfg_at`(`scripts/lumos:60943`)是秘密掃描自己的鄰居,不是 dispatch-lens 這層的。
  - **沒走「讀哪一版」的共用判定。** 直接拿範圍起點 `_lens_full_sha(root, parts[0])` 當 ref(見 finding 1b),沒經過 `_lens_trusted_ref`(找主線與分岔點、起點不在主線時退到分岔點)。
- 後果:
  - 之後每個接手的人,在 dispatch-lens 裡要猜「宣告讀哪一版、怎麼讀」有兩套。
  - `_lens_trusted_ref` 的註解寫明,修補輪的增量範圍、推分支時的遠端分支頂端都不在主線上,要退到分岔點。
  - 新寫法在這些範圍下,讀到的仍是被審分支自己的版本,問題 8 想堵的洞沒完全堵。這一點是行為面,別的席管,我只標「沒走共用的『讀哪一版』判定」這個對齊問題。
- 對照:`scripts/lumos:81524`、`scripts/lumos:73649`、`scripts/lumos:73699`、`scripts/lumos:45275`

### 1b. 呼叫端傳的 ref 是範圍起點,不是 `_trusted_decl_ref` 的結果
severity: major
blocking: 是
引句:「cfg = _evidence_pack_config(root, _lens_full_sha(root, parts[0]) if parts else None)」

- 這跟 finding 1 同根,拆開是為了讓兩處引句都能錨定。
- 對照 `scripts/lumos:81519-81524` 的鄰居:先算 `b = _lens_full_sha(root, parts[0])`,再 `_trusted_decl_ref(root, b, no_mainline_reads_base=False)`,拿到 `ref` 與 `note`,沒有主線就不讀並附說明。
- 新寫法沒有 `note`,沒有主線時也不會說明為什麼不讀。

### 2. 靜音與不寫帳用模組全域旗標 `_SS_QUIET`,鄰居是參數或 ctx
severity: minor
blocking: 否
引句:「prev, _SS_QUIET = _SS_QUIET, True」

- 新寫法在 7 個出口各看一次全域旗標,進出時用 try/finally 設回。
- 鄰居的做法:
  - `_panel_round_conjuncts(recs, quiet=False)` 用參數(`scripts/lumos:22231`)。
  - `_SsNotScanned(record=True)` 用例外上的 `record` 欄位(`scripts/lumos:60830` 一帶)。
  - 同檔 `ctx` 字典本來就貫穿整個判定流程(`ctx["mode"]`、`ctx["tip"]`)。
- 計劃說「比照新增告警閘判定函式 `_lint_new_verdict`『檢查本身不寫帳』」。但該函式是拆成純判定函式,不是全域開關。
- 結構上能用,是同一支檔裡的第二種靜音寫法。專案沒有現成的「整條判定不寫帳」開關,所以只判 minor。

### 3. `--json` 的狀態字串:`_SsUnchecked` 帶 `kind` 欄位,`_SsNotScanned` 卻在外層從別的欄位推導
severity: minor
blocking: 否
引句:「ctx["status"] = "timeout" if (e.timed_out or e.slow) else "error"」

- 同一組例外類別的兩個,一個在建構時帶 `kind=`(not-installed、too-old、timeout、error),另一個在 `_ss_main` 的 except 分支現場判。
- `ctx["status"]` 也散在 8 處寫入(含 `_ss_say_skip_env(ctx=...)` 的副作用)。
- 結構對,只是狀態來源不統一,以後新增狀態要找兩個地方。
- 對照:`scripts/lumos:60830`(`_SsNotScanned` 沒有 `kind`)。

### 4. `--json` 離開碼語意跟同檔鄰居不同
severity: minor
blocking: 否
引句:「print(_j.dumps({"status": status, "hits": hits}, ensure_ascii=False))」

- `secret-scan --json` 在命中或沒掃時也回 0,狀態只放 JSON。
- 鄰居 `cmd_test_guard --json` 保留原離開碼,有候選仍回 1(`scripts/lumos:63972`)。
- `cmd_pitfalls --json` 回 0,所以同檔內鄰居本身就不一致,算 ⚠ 交編排者。這一條只寫差異,不硬判。

⚠ 交編排者:上面第 4 條,鄰居自己就不一致,沒有唯一的既有做法可對。

不對齊共 4 條,其中 major 2 條(finding 1 與 1b 同根,拆成兩條只為了引句錨定)
