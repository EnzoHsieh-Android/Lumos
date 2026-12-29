severity: minor

**三問**

**1. 分層與依賴方向:對齊。**
- 判定仍住在 `scripts/lumos` 的 spec-gate 段。掛鉤只呼叫、不自己判。
- `code-loop check --choice-only` 照 `--security-only`(`scripts/lumos:121195`)的先例,不需要圖譜,進同一支 `_choice_push_round`。
- 讀某一版的檔沿用 `_residual_blob_at`(`_choice_waivers_at`,`scripts/lumos:117870`)和 `_lumos_config_at_ref`。
- `scripts/new_project.py:457` 的 `_choice_failed` 跟 `:452`、`:462` 兩支鄰居同形。`scenario_probe.py`、`merge_pr.py` 沒有同類記帳判定可比。

**2. 命名、錯誤處理、日誌:大致對齊,有不一致(F1、F4、F5、F6)。**
- 單次略過沿用 `LUMOS_SKIP_*`、只認 1、記 `skipped-env`,同 `drift-check` 與秘密掃描。
- 「帳寫不進去就不略過」跟鄰居不同,但這是計劃條款 S15 明寫的,不列。
- 時限沿用 `_KT_SIT_BUDGET`、`_git_timeout`、deadline 的寫法。

**3. 有沒有引入第二種做法:沒有引入第二套機制,有小幅重抄(F2、F3)。**
- 用類別收一次判定的狀態,既有 `_DvRun`、`_DriftM1Run`(`scripts/lumos:56780`、`:89641`)。
- 逐檔放行進同一個 `lint-waivers.json`,用新前綴加 `_lint_waivers_split` 多一份(`scripts/lumos:58020`),是照既有加法。

不對齊共 6 條,其中 major 0 條。

### F1 `--choice-only` 只給一個推送參數時靜默改用別的範圍
severity: minor
blocking: 否
file: `scripts/lumos:121224`
引句:「push = (args.cl_push_remote, args.cl_pushed_ref) if args.cl_push_remote is not None and args.cl_pushed_ref is not None else None」
依據: file: `scripts/lumos:20427`
鄰居 `_spec_gate_push_main` 對「只給一個」回 2,註明同 drift、room-guard、reread-check 的先例。這支在只帶 `--push-remote` 或只帶 `--pushed-ref` 時把 `push` 設成 None,改走「推送範圍本身」判定,不出聲。掛鉤目前兩個都帶,手動呼叫才會走到。

### F2 `_choice_declared_here` 另寫一套讀工作目錄平台宣告
severity: minor
blocking: 否
file: `scripts/lumos:117825`
引句:「cfg = json.loads((Path(rr) / ".lumos" / "config.json").read_text(encoding="utf-8"))」
依據: file: `scripts/lumos:8398`
既有的 `_platform_declares` / `_platform_decl_cfg` 就是「讀工作目錄設定、問有沒有宣告」的單一支,改前的 `_choice_push_has_lang` 也用它。新函式自己讀檔,而且只接 `OSError`、`ValueError`。既有那支另外接 `TypeError`、`RecursionError`,理由寫在它的說明裡(設定形狀壞掉不能變成堆疊)。設定巢狀過深時,兩支行為不同:舊的當沒宣告,新的丟例外。

### F3 空檔物件編號常數重抄一份
severity: minor
blocking: 否
file: `scripts/lumos:117791`
引句:「_GIT_EMPTY_BLOBS = ("e69de29bb2d1d6434b8b29ae775ad8c2e48c5391", "473a0f4c3be8a93681a267e3b1e9a7dcda1185436fe141f7749120a303721813")」
依據: file: `scripts/lumos:73356`
秘密掃描的 `_SS_EMPTY_BLOBS` 是同樣兩個值。同一段的 `_choice_push_entries` 也再手解一次 `diff --raw -z -M`,既有的有 `_tg_changes`(`scripts/lumos:77133`)。它缺舊物件編號與模式,不能直接換用,所以只算重複。

### F4 量帳行長度時用的欄位跟實際寫的不同
severity: minor
blocking: 否
file: `scripts/lumos:20474`
引句:「_gate_event_fit(rr, "spec-gate", "fail-open", why, more, "choice_files")」
依據: `repro: PYTHONDONTWRITEBYTECODE=1 python3.14 fit.py <有 docs/ 的臨時 repo>`(載入 `scripts/lumos`,`more` 放 400 筆 `choice_files`)
```
_spec_gate_push_record(scanned=False) 寫出的那行: 4193 位元組
_gate_event_fit(不帶 head_sha) 再 _gate_failopen: 4149 位元組
```
引句出自程式甲包。`_gate_event_fit`(`scripts/lumos:3181`)寫明「量的跟寫的是同一行,head_sha 要傳寫帳時那一個」,目標 4096。兩處沒照做:
- `:20474` 不傳 `head_sha`,寫帳時才補 HEAD。
- `:20457` 用空字串 `""` 當 note 去量,實際寫的是「平台設定讀不動,留痕裡的測試沒有跑」。

檔清單很長時,寫出的行超過 4096。

### F5 選擇點的擋下與略過帳不再走 `_choice_gate_event`
severity: minor
blocking: 否
file: `scripts/lumos:117981`
引句:「return _gate_event_or_warn(rr, _CHOICE_KILL_GATE, kind, note[:400], **kw) is True」
依據: file: `scripts/lumos:113479`
`_choice_gate_event` 的說明寫著選擇點這幾處(含 blocked)統一走它。改前的 `_choice_push_event` 也走它,現在改成直呼:
- 寫不進去時少了「沒記到的是:…」那一行。
- 那段說明跟現況不符。
- 略過這條需要分辨 None,所以直呼有理由,但說明沒更新。

同一支函式的參數 `hard=None` 收了沒用,實際的 `hard` 由 `kind` 決定。

### F6 掛鉤記下的重跑指令不是產生這次擋下的那一支
severity: minor
blocking: 否
file: `scripts/hooks/pre-push:780`
引句:「改到的判斷有沒有測試守,這次沒查成(原因見上面)」
依據: `repro: lumos spec-gate --push-check HEAD~1..HEAD --repo <沒有圖譜的臨時 repo> --push-remote o --pushed-ref refs/heads/x`
```
擋下:找不到知識圖譜(docs/*-knowledge),用 --vault 指定
rc=2
```
引句出自程式甲包。其他閘的 `pp_record_block` 記的是能重現該次擋下的指令。這裡的擋下來自 `code-loop check --choice-only`,記的卻是 `spec-gate --push-check`。專案沒有圖譜時,照抄只會得到上面的錯誤。

**固定席筆記(逐組答,依 diff 與筆記摘要判,未逐篇開全文)**
- `bound-tests-gate`:合約是 `code-loop check` 對合約測試逐支真跑。`--choice-only` 是帶旗標才走的早回分支,掛鉤原本那次完整 check 沒拿掉,不影響。
- `guard-kill`:rc 優先序與 `--json` 純度。我這包沒動 `guard kill`,不影響。
- `lumos-cli-lifecycle`(re-inject)、`lumos-cli-read`(search 濾網):沒碰到相關函式,不影響。
- `測試假綠形態`:講的是還原翻紅釘的前置斷言。測試不在我的職責內,未判。
- `測試執行器`:新增 `_kt_under_test_runner` 讀執行器的隔離環境,跟「不另立旗標」一致,不影響。
- `pitfalls-code-loop`:light 分級多了 `no_light` 條件,方向是收緊;`new_project.py` 把 `choice-kill` 移到規格閘那列。不破壞。
- `code-loop守衛main-direct盲區`:直推主線的判法沒改,不影響。
- 其餘只列名的節點:不在架構對齊範圍,未逐篇開。
- **新增殘留:沒有新增。** `git diff f56fbe08d2b7 74c413326` 對 `governance/residual-index.json` 與 `docs/.governance-log.jsonl` 沒有任何改動。所以也沒有要對的問答編號或第二代理。

**證據包 Ecb762a4d1c3a(`scripts/lumos:49069`,資源)**
那一行是 `_confirm_tty_open` 開控制終端。這次只把 `LUMOS_TTY` 的讀法換成 `_env_test_only`,fd 交給呼叫端的方式沒變,不影響。

實驗用的臨時目錄已刪掉自己那一層。

最高等級:minor
