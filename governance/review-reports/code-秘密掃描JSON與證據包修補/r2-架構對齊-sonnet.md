severity: major

我只做了靜態比對:讀 `r2-repair-src.patch` 和固定版本 e583c8c64 的 `scripts/lumos`,再用 grep 對鄰居。我沒跑測試,也沒有實際用修前版本重現行為。每條 finding 的歸因都標「有證據的修復回歸」或「未判定」,依據是 git 版本比對。

## 三問

**1. 分層與依賴方向:對齊。**
- 證據包的密鑰來源 `_evidence_secret_source` 在同一個程序裡呼叫 `cmd_secret_scan(as_json=True)`,用 `redirect_stdout` 收那一行,沒有直接讀 gitleaks 輸出。unseen 也是從 secret-scan 的 JSON 介面讀,沒有跨層(`scripts/lumos:84110-84133`)。
- 開關讀取改走 `_trusted_decl_ref`、`_lumos_config_at_ref`,跟目標架構段和角色段同一組。對照位置:`scripts/lumos:45279-45280`(角色段)、`:82376`、`:89620-89623`。
- 這一項是修補輪把分岔點讀法換成共用寫法。修前 e5465cc59 的 `_evidence_pack_config` 是直接讀範圍起點;修後 `scripts/lumos:83818-83823`。
- `_repo_walk_lstat` 加 `too_long_missing` 旗標,spec-freeze 和證據包共用同一支,結構對齊。

**2. 命名與錯誤處理:大致對齊,有兩處小偏差。**
- `_SsNotScanned.kind` 跟 `_SsUnchecked.kind` 在建構時定狀態,兩個例外類別現在一致(`:61998-62003`)。
- `_TRUSTED_REF_WHY_EVIDENCE` 是第三份 `why_text` 字典,跟既有 `_TRUSTED_REF_WHY`、`_TRUSTED_REF_WHY_ROLE`(`:74517-74523`)和 `_TRUSTED_REF_WHY_SKIP` 同一種做法,沒有偏差。
- 偏差一,見 finding 2:`unseen` 這個欄位名跟 `test-guard --json` 的 `unseen` 形狀不同。
- 偏差二,見 finding 3:`--out` 路徑太長用 `out_outside_repo`,跟「位置不合」共用同一個失敗代碼。
- `_evidence_pack_out_check` 的 lstat OSError 回 `out_conflict`,跟 `_spec_freeze_out_ok` 遇 OSError 回 False(最後都落到 out_conflict)一致(`:83587-83588`)。

**3. 第二種做法:有一處。** 見 finding 1。
- `os.pathconf` 讀檔名和路徑上限,`scripts/lumos` 裡沒有既有函式做同功能。grep `pathconf|ENAMETOOLONG|NAME_MAX` 只有 `_repo_walk_lstat` 一處,所以不算第二種做法。
- `_json_at_ref`、`_lumos_config_at_ref`、`_trusted_decl_ref` 都是沿用既有函式,沒有另寫。

## findings

### 1. 秘密掃描借登記表時新開「dirs」格,跟既有「work」、「temps」並存,清理走另一條路
severity: major
blocking: 是
引句:「        reg.get("dirs", set()).discard(tmp)」
- 歸因:有證據的修復回歸。修前 e5465cc59 沒有 `"dirs"` 這個登記表鍵;`_ss_tmp_register` 和 `_evidence_pack_on_force` 裡的 dirs 迴圈都是這次修補新增。
- 查證命令:`git show e5465cc59:scripts/lumos | grep -n 'reg.*"dirs"\|setdefault("dirs"'` 會是空的。對 e583c8c64 跑 `grep -n '"dirs"' scripts/lumos` 會看到 `:62150`、`:62152`、`:84149` 等。
- 對照既有做法:
  - `_lint_wt_begin` 說「登記表的字典只在這裡建」(`scripts/lumos:47287-47297`),固定四格是 procs、pgid_file、work、temps。
  - 借登記表的鄰居 `lint-new` 用 `work` 格,並附註解「借登記表的呼叫端(證據包)被中斷時,_lint_wt_end 照這格刪暫存目錄」(`scripts/lumos:50574-50575`、`:50607-50608`)。
  - 共用收尾 `_lint_wt_reap` 只認 `procs`、`temps`、`work`(`scripts/lumos:47306-47320`),`_lint_wt_on_term` 走同一支(`:47365-47372`)。
- 差異:新碼自己建一個 `dirs` 集合,只在 `_evidence_pack_on_force`(`:84144-84151`)刪。`_lint_wt_reap` 看不到它,所以 SIGTERM、SIGHUP 的第一段收尾不會刪 `dirs`,要靠 `_ss_scan` 的 finally。同一個借登記表的 lint 來源走 `work`,秘密掃描卻走 `dirs`,之後接手的人要猜兩套收法。
- 這是我判 major 的理由:引入第二種暫存目錄登記做法,而且收尾分散在 `_lint_wt_reap` 和 `_evidence_pack_on_force` 兩處。
- 只讀依據:我沒有實際送 SIGTERM 驗證第一段收尾是否漏刪,所以「漏刪」本身是靜態推論,標未判定。

### 2. `unseen` 欄位名重複,形狀跟既有 `--json` 不同
severity: minor
blocking: 否
引句:「print(_j.dumps({"status": status, "hits": hits, "unseen": unseen}, ensure_ascii=False))」
- 對照:`test-guard --json` 已有 `unseen`,內容是 `{"files": [{path, kind}], "error": ...}`(`scripts/lumos:64809-64810`)。
- 差異:secret-scan 的 `unseen` 是五個筆數欄位(utf16、nul、unread、merges、waived),而且 `waived` 是已被放行蓋掉的命中筆數,不是「看不到」的東西。同名但意思和形狀都不同,使用 `--json` 的人要分辨兩種。
- 歸因:有證據的原有漏查。這個欄位是 r2 修補新增的,不是修補輪回歸;但是在這次修補才第一次出現名稱衝突。

### 3. 路徑太長借用 `out_outside_repo` 代碼
severity: minor
blocking: 否
引句:「return fail("out_outside_repo", f"{_kill_esc(str(out))}:{_REVIEW_REPORTS_TOO_LONG}")」
- 對照:`_spec_freeze_fail` 與 `_evidence_pack_fail` 的代碼表(`_EVIDENCE_PACK_FAIL_CODES`,`scripts/lumos:82984-82985` 附近)是依原因分碼。
- 差異:太長不是「位置不在卷證資料夾底下」,卻共用同一個代碼,靠訊息文字區分。代碼表沒有新增 `out_too_long` 之類的項目。
- 歸因:有證據的修復回歸(新增點在 `_review_reports_out_too_long` 呼叫處,spec-freeze 與證據包兩邊都有)。

### 4. 檔內其他借用 `work` 格的地方沒跟著用新 helper
severity: minor
blocking: 否
引句:「        _ss_tmp_register(tmp, own)」
- 對照:`:62811`、`:62827` 的介面契約差異閘和 `:89808` 還是照舊直接寫 `_LINT_WT_REG["work"] = tmp`。
- 差異:`_ss_tmp_register` 只服務秘密掃描,同一個 pattern 在檔內現在有兩種寫法。
- 歸因:有證據的修復回歸,是修補新增的 helper 沒有被相鄰呼叫端沿用。

## 已驗的正向主張

- **主張**:證據包開關讀取改走共用函式。
  - input:`_evidence_pack_config` 的修補差異。
  - expected:跟 `:82376`、`:89620` 同一組函式與同樣的 `no_mainline_reads_base=False`。
  - 結果:對齊,靜態比對。
  - 未驗範圍:我沒用 `t_evidence_gate_trusted_ref` 實跑。

## 未驗範圍

- 沒有實跑測試。
- 沒有送訊號驗證 finding 1 的收尾缺口。
- 沒有做修前、修後的行為比對,所有歸因都是靜態版本比對。
- 圖譜鏡頭裡的「新增殘留」題,依編排者說明這條分支沒有新增殘留,答「無」。
- 固定席逐條對應:只有 `lumos-cli-read`、`guard-kill`、`bound-tests-gate` 等 `★INVARIANT★` 節點涉及 `scripts/lumos`。本次差異沒動它們各自的合約行為,所以不影響。

最高嚴重度:major
