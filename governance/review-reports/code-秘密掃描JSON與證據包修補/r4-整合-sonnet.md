severity: minor

整合-sonnet 席報告(第四輪,修前 9234b8737 → 修後 cde8edea3)。我找不到 blocker 或 major。

## Findings

### F1 文件摘要行說「只有 scanned、nothing 記有檢查」,程式只要有放行命中就記 partial
severity: minor
blocking: 否
引句:「WHY:密鑰命中來源叫 secret-scan --json,只有 scanned、nothing 記有檢查,其餘六種狀態記沒檢查並寫「資安沒掃到:<狀態>」」

- 位置:`docs/lumos-toolchain-knowledge/Systems/證據包.md` 的這條 WHY。`Systems/secret-scan.md` 的「證據包只看是不是 scanned 或 nothing,其餘都記沒檢查」同樣過時。
- 實作在 `_evidence_secret_source`:scanned 或 nothing 時,只要 `unseen` 任一欄非零就回 `state: "partial"`。`unseen.waived` 也算,所以只要專案有一筆放行命中,密鑰那列就是 partial。
- 同一個節點的另一條 WHY(「任一非零或讀不出記部分沒檢查」)與計劃範圍 6 寫對了,所以是節點內自相矛盾。三個月後的人讀到前面那句,會以為 scanned 就是「有檢查」。
- 措辭:partial 的詳情寫「沒看到:已放行的命中 1 筆」,但這一筆其實列在包裡(標 waived)。
- 重現:在 `/tmp` 的臨時 repo 放行一筆命中後跑 `lumos evidence-pack`。
  - 輸入:`.lumos/lint-waivers.json` 放行 `secret:d73d0e4554e30357`。
  - 結果:`{'detail': '掃完,0 筆命中;沒看到:已放行的命中 1 筆', 'state': 'partial', ...}`。
- 歸因:未判定。這是 r1 加 unseen 時留下的過時摘要,不是 r3 到 r4 的修補造成。我沒有在修前版本跑這個案例。

### F2 兩筆「沒指紋、同行同規則」的命中,證據包只留一筆,詳情卻寫兩筆
severity: minor
blocking: 否
引句:「dkey = (*f, str(it.get("fingerprint") or ""))   # 去重鍵多一欄指紋:同一行同規則的兩把密鑰只差指紋,不能併成一筆(範圍 6)」

- 位置:`scripts/lumos` 的 `_evidence_pack_items`。
- `_ss_group` 對 `key=None` 的命中各自一組,所以 `--json` 的 hits 會有兩筆完全相同的物件(指紋 null,檔、行、規則、提交都同)。去重鍵的指紋欄兩邊都是 `""`,兩筆併成一筆。
- 結果:`_evidence_secret_source` 的詳情寫「掃完,2 筆命中」,包裡 items 只有 1 筆,逐條必答少一題。
- 重現:假造 `cmd_secret_scan` 輸出兩筆 `fingerprint: None` 的相同 hit(`unseen.unread` 設 1),跑 `_evidence_secret_source` 再 `_evidence_pack_build`。修前、修後都得到「detail 2 筆、pack items 1 筆」。
- 歸因:有證據的原有漏查。修前修後結果相同,不是這輪修補造成。
- 影響很窄:只有讀不到內容的檔,才會出現同行兩筆無指紋命中,而且 `unseen.unread` 已把該列標成 partial。

## 修補鏡頭三問

**① 原問題的修復效果。** 兩處修補都有修前修後的對照。

- 放行優先(G1):用 `_evidence_pack_build` 餵 2100 筆放行加 3 筆真命中。
  - 筆數上限那道:修前真命中留 0/3,修後留 3/3,總數 2000。
  - 位元組二分那道:修前真命中 0/3,修後 3/3。
  - 把 `_evidence_sort_key` 的優先層拿掉,`t_evidence_pack_cut_waived_first` 翻紅(1 passed、3 failed)。
- 先收程序再刪暫存(G2):把 `_lint_wt_reap` 改回先刪借用資料夾,`t_lint_wt_reap_kill_before_borrowed` 翻紅。
- 其餘兩項屬於第 1–2 輪的範圍,我另外驗了:
  - 子程序遮罩:`_lint_spawn` 開出的子程序,基線 a71be7b83 的遮罩是 SIGHUP、SIGINT、SIGTERM,修前版(9234b8737)與修後版都是空集合,兩條開法都是。
  - 100000 筆 lint:留 8763 筆,檔 1048518 位元組,留下加另有等於 100000。這幾乎是 1 MB 容得下的最大筆數,工單「≥ 九成」成立。

**② 修補處的正常、錯誤與相鄰呼叫路徑。** 這些路徑都仍成立。

- 推送前模式 `secret-scan`(不帶 `--json`):
  - 放行時印「乾淨」、rc 0。
  - 未放行時印「擋下」整串、rc 1。
  - 人讀輸出與靜音開關加入前的格式一致。
- `--json` 用法錯回 2 且 stdout 為空,涵蓋四種:範圍沒有兩個點、起點解不出、不在 git repo、只給 `--push-remote`。
- 放行檔壞掉時,`--json` 仍只印一行,且該筆回到 hits,不會漏報。
- 一次真實跑 `evidence-pack`:
  - 有放行與沒放行兩種都寫出證據包。
  - 重跑沒有留下 `lumos-secret-scan-*` 資料夾。
- spec-freeze:
  - 計劃路徑超長,原因句是「計劃不存在或不是一般檔(路徑有一段超過檔名長度上限也算)」,不再說符號連結。
  - `--out` 段 231 位元組被擋,230 位元組通過。
- 效能:50 萬筆 lint 約 8.7 秒,峰值約 630 MB,二分截斷沒有放大成問題。

**③ 新發現在修前修後的結果。** F1 和 F2 在兩版沒有可比的差異(F2 兩版相同,F1 見上)。

## manifest 判定

claims 只有 1 條,為「併發」類,指向 `global _SS_QUIET`:判誤報。

- 這個 repo 的併發類判範圍外。
- 開關只在 `_ss_json_run` 單一程序、單一執行緒裡設值,`try/finally` 還原 `prev`,KeyboardInterrupt 也會還原。
- 唯一的執行緒(`_ss_touched` 的 Timer)只呼叫 `_kill_proc_group`,不碰 `_ss_say` 或寫帳。

## 圖譜固定席逐條答

- **guard-kill、lumos-cli-read、bound-tests-gate、lumos-cli-lifecycle:不影響。**
  - 它們的合約(rc 優先序與 JSON 純度、search 排除 superseded、綁定測試逐支真跑、re-inject 保留 sentinel 外內容)都不經過這次改的函式。
  - `_kill_run` 不走 `_lint_spawn`,所以不受 preexec 影響。
  - 本 diff 沒碰注入程式碼。
- **測試假綠形態:未破壞。**
  - 兩個新守衛測試都有現場前置:登記假程序後驗證「kill 先於 borrowed」,位元組上限那道驗證 `0 < 留下的放行 < 30`。
  - 我對 sort key 與 reap 順序各改壞一次,兩個測試都翻紅。
  - 這只驗證了這兩支。
- **pitfalls-code-loop、loop-convergence-recording、design-loop:不影響。**
  - `cmd_pitfalls` 的輸出與分級沒動。
  - 留痕與收斂邏輯沒動。
  - 處置閘的 .md 計劃規則沒動。
  - spec-freeze 只多了 `out_too_long` 預檢與讀端超長段歸 missing。
- **「這次新增的殘留算不出來」:答「無」。**
  - 編排者已查 `governance/residual-index.json` 的差異為空,我沒有重驗。

## 本案特定鏡頭

- **標記行貼法:三處一致。**
  - 範本 `skills/lumos-design-loop/templates.md`、`06-代碼審與推送.md`、`skills/lumos-code-loop/SKILL.md` 都是「`LUMOS-EVIDENCE:` 那一行原樣貼」。
  - 範本佔位行以 `{` 開頭,不會被 hook 的 `^LUMOS-EVIDENCE:` 誤抓。
  - `~/.claude/skills/lumos-*` 是指向主 checkout 的連結,不是 scope6 的版本;我讀的是 repo 內的檔。
- **工單〈什麼條件算修好〉:逐條成立。**
  - 工單與文件中提到的 57 個測試名,在 `scripts/test_lumos.py` 都找得到定義。
  - 我只對 100000 筆、遮罩、放行優先與 reap 順序做了行為驗證。
- **狀態名與離開碼:對得上。** 八種狀態、`--json` rc 恆 0(用法錯 2)、不寫帳都和實作一致。
  - 輸出實際是四個鍵 `status`、`hits`、`waived_hits`、`unseen`。
  - 計劃與 Systems/secret-scan 已寫四鍵;任務說明的「兩鍵」是舊說法。
- **開關讀哪一版:一致。** 程式讀派工範圍起點與主線分岔點那一版(`_trusted_decl_ref` 加 `_lumos_config_at_ref`)。計劃、Systems/證據包、工單都這樣寫。

## 未驗範圍

- 沒跑全套,也沒按 shard 跑。我跑了五支作者列的守衛測試,全綠(4/3/4/2/4 passed),也都有前置。`-k evidence_pack` 子集因超出時間預算被我停掉,沒有結果。
- 沒驗 `t_lint_spawn_child_mask_clean`、`t_evidence_gate_trusted_ref` 的改壞翻紅。
- 沒驗 SIGTERM 與強制結束的真實訊號路徑,只驗了呼叫順序。
- 沒驗 `preexec_fn` 在多執行緒下的 fork 安全;`_ss_touched` 的 git 子程序是這輪新套 preexec 的地方。
- 沒驗大型 repo、多合併提交、UTF-16、含 NUL 檔的真實 `unseen` 值,只用假資料驗了證據包端。
- 沒讀 `r4-pkg-tests.patch`(測試總檔由別席審)。
- 清理:我的臨時目錄已刪(`rm -rf /tmp/lumos-seat-work/code-秘密掃描JSON與證據包修補/整合-sonnet`)。被我停掉的 `-k evidence_pack` 程序可能在系統暫存區留下 `gctl-run-*` 殘留,我沒刪;該目錄下共有 355 份,多數是別的會談的,我分不出哪些是這次留的。

最高嚴重度:minor
