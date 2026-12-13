severity: major

整份差異讀完,有 1 條 major、1 條未證實的 minor。開關、狀態對映、訊號收尾、超長路徑、截斷的主要路徑我都跑過,沒找到錯。

## Finding 1:放行命中跟真命中共用 2000 筆上限,真命中會被先砍
severity: major
blocking: 是
引句:「    for head, group, fp in ((_LENS_EVIDENCE_MUST, sec, False), (_LENS_EVIDENCE_WAIVED, waived, True)):」

- **位置**:`scripts/lumos` 的 `_evidence_cap_secrets`(約 83990 行,本次沒改)。這次改動讓放行命中(`waived: true`)也進了 `source == "secret-scan"` 這個來源。
- **失敗場景**:`_evidence_cap_secrets` 只照排序(來源、檔、行…)砍到 2000 筆,不看 `waived`。放行命中的檔名排前面時,必答的真命中就被砍掉。
- **輸入**:2100 筆放行命中(檔名 `a0000.txt` 起),加 3 筆真命中(`z0.txt`、`z1.txt`、`z2.txt`),直接呼叫 `_evidence_pack_build`。
- **結果**:證據包只留 2000 筆放行命中,真命中 0 筆,`omitted=103`。派工詞「逐條必答」小節是空的,審查席看不到這 3 把鑰匙,也看不出被砍的是真的還是放行的。
- **重現**:
  - 命令:`python3.14 cut2.py`(`SourceFileLoader` 載入 `scripts/lumos`,餵上面的 raw 給 `_evidence_pack_build`)。
  - 修後 9234b8737:`0 real hits kept of 3; 2000 waived kept; omitted 103`。
  - 修前 e583c8c64:`git show e583c8c64:scripts/lumos | grep -c waived_hits` 是 0,修前的 `_evidence_secret_source` 不產生放行條目。同樣的專案狀態在修前,證據包只有那 3 筆真命中、不會被擠掉。我拿修前模組跑同一份 raw 的結果(`2000 real hits kept of 3`)不可比,因為它不認 `waived` 旗標,不當因果證據。
- **歸因**:有證據的修復回歸。放行條目是第二輪修補才加進證據包的。
- **補強**:計劃寫密鑰命中「永遠最後才刪」,放行命中不該排在真命中前面。
- **測試缺口**:`t_evidence_pack_secret_waived_listed` 與 `t_ss_group_waived_split` 都沒涵蓋超過上限的情形。

## Finding 2(未證實,⚠):收尾順序反了,可能殘留暫存資料夾
severity: minor
blocking: 否
引句:「+    _lint_wt_reap_borrowed(reg)
     for proc in list(reg["procs"].values()):」

- 位置:`_lint_wt_reap`(47327 行附近)先刪借來的暫存資料夾,再殺工具群組。
- 對照:`_evidence_pack_on_force` 是先殺再刪,順序相反。
- 風險:只在工具程序還活著、`_lint_wt_end` 就先跑時才有影響,gitleaks 可能在 rmtree 之後再寫檔,留下 `lumos-secret-scan-*`。
- 驗證:我用假 gitleaks(`sleep 30`)測了 TERM、TERM+TERM、INT+HUP、HUP+TERM 四種訊號組合,暫存資料夾都乾淨、`sleep` 都被殺。第一段收尾走 `_lint_wait` 例外路徑,工具已先被殺,所以沒重現。
- 歸因:未判定。

## manifest 判定
- 原因:「共享狀態有沒有鎖保護?」,位置在 `scripts/lumos` 的 `global _SS_QUIET` / `global _LINT_WT_REG`。
- 判定:誤報。
- 理由:`_SS_QUIET` 只在單程序、單執行緒的 `_ss_json_run` 裡設值,`finally` 還原。併發類在這個 repo 判範圍外。

## 三問
**① 原問題的修復效果,有何行為證據?**
- **`--json` 狀態對映**(擴充出 `waived_hits`、`unseen`):用真 gitleaks 8.30.1 與假 gitleaks 跑。
  - 範圍內有真假鑰匙:`scanned`,rc0。
  - 空範圍:`nothing`。
  - 設 `LUMOS_SKIP_SECRET_SCAN=1`:`skipped-env`。
  - 假版本 8.0.1:`too-old`。
  - 假 gitleaks 睡 30 秒、`budget_sec=3`:`timeout`。
  - 假 gitleaks 回離開碼 5:`error`。
  - PATH 沒有 gitleaks:`not-installed`。
  - `--diff bad`:rc2,不印物件。
  - 離開碼都是 0;`--json` 輸出沒有治理帳寫入(用 `git status --porcelain --ignored` 看,沒有新檔)。
- **證據包端到端**:`evidence-pack` 寫出 secret-scan 來源 `checked`、`掃完,1 筆命中`,item 帶 `fingerprint`、`commit` 前 8 碼。
- **截斷二分搜尋**(修後;修前沒另跑):
  - 100000 筆 lint:留 9080 筆,檔 1,048,526 位元組,≤ 1 MB。
  - 60000 筆 lint 加 2500 筆密鑰:檔 1,048,572 位元組。
  - 中文 190 字長檔名:不爆。
  - 都在 2 秒內。
- **`--out` 超長預檢**:基名 225 位元組可寫,231 位元組回 `out_too_long`,evidence-pack 與 spec-freeze 兩邊都擋,也沒留空資料夾。80 個中文字(240 位元組)的資料夾名通過。
- **強制結束暫存**:四種訊號組合 `/var/folders/.../T/lumos-secret-scan-*` 都清空,假工具都被殺。
- **未跑**:修前版本的這幾項沒逐項重跑,「已修復」的主張只證明修後行為,不證明修前壞過。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- **正常**:仍成立,見上面的狀態對映與端到端。
- **錯誤路徑**:仍成立,見訊號組合與用法錯。
- **相鄰路徑**:
  - `_evidence_pack_config` 只有一處呼叫(`scripts/lumos:82360`),簽章與呼叫端一致。
  - `_lens_evidence_fail_text` 新增的「代碼要先登記」檢查,`_lens_evidence_load` 與 `_repo_file_lstat_why` 可能回的代碼(`missing`、`symlink`、`outside`、`too_large`、`sha_mismatch`、`bad_json`、`bad_version`、`range_mismatch`、`internal`)全部已登記。
  - `_lint_spawn_preexec` 三個呼叫點(`49280`、`49286`、`61485`)的 `sigs` 都先定義,沒掃描遮罩時回 None。
- **例外**:Finding 1 是相鄰路徑上的新破壞。

**③ 新發現的同一案例在修前、修後各是什麼結果?**
- Finding 1:修後 0/3 真命中;修前同專案狀態下證據包不含放行條目、真命中不會被擠掉。
- Finding 2:兩版都未重現,未判定。

## 圖譜固定席
- guard-kill、lumos-cli-read、bound-tests-gate、lumos-cli-lifecycle:不影響。這次只動 secret-scan、證據包與路徑防護;`guard kill` 的 `--json` 純度、search 濾網、綁定測試真跑、re-inject 都不經過改動的函式。
- 測試假綠形態(INVARIANT:還原翻紅釘要配前置斷言):屬測試檔,由別席審,我沒讀。
- pitfalls-code-loop、loop-convergence-recording(RISK):不影響,沒碰這兩篇管的派審與收斂邏輯。
- design-loop(INVARIANT:設計審審材必須是 .md 計劃):不影響,這次沒動處置閘。
- 超出上限只列名的節點:沒逐篇讀,未判定。
- 新增殘留那一題:編排者已確認 `governance/residual-index.json` 沒變,答「無」。

## 未驗範圍
- 修前版本的 `--json`、證據包、`--out` 超長與訊號行為沒逐項重跑。
- 測試總檔沒讀、沒跑。
- Linux、ext4 的 255 位元組上限、`PATH_MAX` 4096 行為沒驗,只在 macOS 驗。
- `_lint_spawn_preexec` 的子程序遮罩在 exec 前一刻的競態沒驗。
- 實際 waived e2e(用 `lint-waive` 放行後跑證據包)沒跑,只做了 `_evidence_pack_build` 單元層。

最高嚴重度:major
