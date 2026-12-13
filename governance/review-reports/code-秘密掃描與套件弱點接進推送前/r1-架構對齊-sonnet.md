severity: major

## 第一問 分層與依賴方向

大致對齊,有一處結構上不同(見 C2、C4)。

- 新碼放在 `scripts/lumos`,緊接在 Room 守衛那一段後面,章節標頭格式相同。
- 子命令註冊在 `main()` 的 `add_parser` 區,分派在 `if args.cmd == ...` 區,`HELP_WHEN` 與 `_KNOWN_GATES` 都補了。這幾處的順序和 Room 守衛一致,參照 `scripts/lumos:59020`、`scripts/lumos:95732`。
- 掛鉤直接叫獨立子指令,放在 Room 守衛那段後面。離開碼對映和 `scripts/hooks/pre-push:793-803` 相同:1 擋,128 以上停整支掛鉤,其餘非零說「沒檢查」放行。中斷清單也登了一筆,沒有跨層直呼。
- 開程序走 `_lint_spawn`,等待與逾時走新抽出的 `_lint_wait`,訊號收尾走 `_lint_wt_begin` 的登記表,指紋讀檔走 `_nodehome_cat_blobs_capped`。這些都是鄰居(選擇點掃描)已在用的底層。`_choice_sg_run` 改成呼叫 `_lint_wait` 後,等待、逾時、記憶體輪詢的行為前後等價。
- 放行走 `lint-waive`,指令由 `_lint_waive_cmd` 產生。第四份 `secret:` 分類沿用 `_lint_waivers_split` 加第三份(選擇點)時的加法,四個呼叫端都已同步。
- 不對齊的點:要掃哪些提交用了自己的範圍算法(C2),掛鉤多了一道舊 lumos 探測(C4)。

## 第二問 命名與錯誤處理

大致對齊,有兩處不一致。

- 例外類別 `_SsNotScanned`、`_SsUnchecked` 的命名比照 `_ChoiceUnverifiable`、`_ChoiceNoTool`。治理帳的種類 `skipped-env`、`blocked`、`warned`、`passed`、`skipped` 與 Room 守衛同名。
- 「擋下:」開頭走 `_say_block`,外來文字走 `_out_clean`,放行指令走 `_lint_waive_cmd`。
- 判不了時擋(沒掃,離開碼 1)與 Room 守衛判不了就 rc0 不同。這是計劃明定的設計(`Systems/secret-scan` 的 WHY 有寫),也有安全證據閘的先例,不算不對齊。
- 不對齊的點:記帳多了一層包裝(C3),狀態檔的原子寫入自己寫了一份(C1)。

## 第三問 第二種做法

有兩個:

- 原子寫入又自寫了一份(C1)。
- 推送範圍算法又多了一套(C2)。

其餘都沿用既有的做法:

- 暫存資料夾與登記表的收尾和選擇點掃描同結構。差別只在用 `mkdtemp` 加 `rmtree`,而鄰居用 `TemporaryDirectory`。兩者收尾結果相同,不列。
- 設定三版取最嚴,讀法用 `_residual_blob_at` 和 `_push_mainlines`。
- 版本探測用既有的 `_semver_parse`。

### C1 狀態檔自己寫了一份原子寫入,鄰居已有 `_write_bytes_atomic`
severity: major
blocking: 是
引句:「    tmp = f"{path}.{os.getpid()}.tmp"」

`_ss_state_save` 自己做「暫存檔名加 pid,再 `os.replace`,失敗就吞掉」。專案的寫入原語是 `_write_bytes_atomic`,在 `scripts/lumos:35022`。

- 它的 docstring 明寫「不另寫一份原子寫入」,見 `scripts/lumos:35024`。
- 鄰居都用它:`scripts/lumos:16336`、`scripts/lumos:31931`、`scripts/lumos:80197`、`scripts/lumos:90054`。
- 其中 `scripts/lumos:90054` 的情境和這裡最像:子程序寫結果檔,寫不進去只印一行。
- 這個狀態檔不是同機並行的共用檔,但規則寫的是不另寫一份。
- 改法:呼叫 `_write_bytes_atomic(Path(path), json.dumps(out).encode("utf-8"))`,外面照現有「寫不進去不影響判定」包 `except OSError`。

### C2 ⚠ 交編排者:`_ss_scope` 是第四套推送範圍算法
severity: major
blocking: 是
引句:「def _ss_scope(repo_root, tip, manual_base=None, remote=None, pushed_ref=None, old=None, done_tips=(), deadline=None):」

Room 守衛和存量漂移用共用的 `_note_audit_start`(`scripts/lumos:58994`),再靠 `_push_range_start`(`scripts/lumos:76900`)算「一個起點」。秘密掃描改算「提交集合」,用 `--not --remotes=<遠端>`、淺層邊界、前面 ref 已掃的頂端。依錨點這是第二種做法。

這一條已被設計審裁定「留著」,理由記在 `docs/lumos-toolchain-knowledge/Issues/推送前其他閘的範圍在合過主線時會多算.md` 第 47 行:起點表達不了這個集合,有兩種推送形狀實測會錯。

我判不準的是:Issue 第 50 行的回頭條件是 `REVISIT:2026-10-31`,日期已過 39 天,而計劃要「之後併」。這算已處置的有意偏離,還是要在本輪折掉,交編排者裁。

### C3 記帳多包三層無用的 try/except
severity: minor
blocking: 否
引句:「        _gate_event_or_warn(repo_root, "secret-scan", "skipped", note)       # 進本機帳(_GOV_LOCAL_PAIRS);閘名與種類寫成字面」

`_ss_record`、`_ss_record_unchecked`、`_ss_record_passed` 三支都用 `try ... except Exception: pass` 包住 `_gate_event_or_warn`。

- 後者的契約就是「永遠不改變呼叫端的判定」,寫不進去只印一句,見 `scripts/lumos:1978`。
- `scripts/lumos` 裡 80 處呼叫都直接叫它,Room 守衛也是(`scripts/lumos:59020`)。
- 只有這三支外面多包一層。
- 三支只差閘名和種類是否寫成字面,為了讓 `t_gov_split_pairs_drift` 照字面找得到。
- 改法:去掉 try/except,保留字面寫法即可。

### C4 掛鉤對新子命令加了舊 lumos 探測,鄰居靠離開碼對映
severity: minor
blocking: 否
引句:「  if grep -q -- 'add_parser("secret-scan"' "$GRAPHCTL" 2>/dev/null; then」

Room 守衛、存量漂移等新子命令都無條件呼叫。舊 lumos 沒有該子命令時回 2,走「沒檢查,放行」,見 `scripts/hooks/pre-push:789-803`。

- 掛鉤確有讀檔找字樣的做法,例如 `scripts/hooks/pre-push:517-530`、`scripts/hooks/pre-push:720`。
- 但那些是在既有子命令上探測新旗標,不是探測子命令是否存在。
- 這裡多出一道探測,加上 `elif` 去讀被推那一版設定檔的分支。
- 連帶讓測試的每個假 lumos 都要補 `_SS_PPC_REG` 字樣。
- 目的是舊 lumos 搭新掛鉤時多印一句提醒。判定本身不靠它。

不對齊共 4 條,其中 major 2 條(C2 附 ⚠ 交編排者)。

severity: major
