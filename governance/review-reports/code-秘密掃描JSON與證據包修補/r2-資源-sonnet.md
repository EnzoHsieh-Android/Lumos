severity: clean

我沒有找到會殘留程序、殘留目錄、把正常操作擋下或撐爆記憶體的缺陷。以下是我跑過的實驗和沒查完的範圍。

## 實驗結果

實驗放在 `/tmp/lumos-seat-work/code-秘密掃描JSON與證據包修補/資源-sonnet/`,用假 gitleaks 加臨時 repo,對象是被審版本 e583c8c64。回報時這個目錄已經不在了,本席沒有執行刪除指令,不知是誰清掉的;沒有留下需要我收的殘留。

1. **中斷與清理(鏡頭 1①、4)**
   - 假 gitleaks 睡 120 秒,還在背景開一個孫程序。
   - 對 `evidence-pack` 送一次 SIGTERM、一次 SIGHUP、連送兩次 SIGTERM(0.3 秒內)。結果都是:程序結束,標準錯誤印出「收到中斷…」,`gitleaks` 與孫程序都不在,`$TMPDIR` 底下沒有 `lumos-secret-scan-*`,也沒寫證據包。
   - SIGINT 沒測,背景工作會忽略 SIGINT。
   - 孫程序若自己另開 session 會逃出程序群組。這是 `_situation_rule_signals` 已寫明的誠實邊界,不是新問題。
   - `.lumos/lintbase-*` 的路徑:第一個訊號走例外收尾,`_lint_new_wt` 的 finally 會刪。第二個訊號(強制結束)與 SIGKILL 會留下,留給 `_lint_new_clean_stale` 一天後清;`_EVIDENCE_PACK_FORCE` 已明講。
   - `lumos-secret-scan-*` 在 SIGKILL 時會留下,沒有清掃。standalone 路徑本來就如此,不是這次修補造成的。
2. **大輸入(鏡頭 1③、4)**
   - 二分截斷:`_evidence_pack_build` 直接餵 10 萬筆 lint 條目,3.2 秒、約 255MB。30 萬筆約 13 秒(cProfile 下 17 秒)、約 600MB。
   - 30 萬筆時整份序列化 20 次(1 次初始、1 次 `keep(0)`、約 18 次二分),總成本是 O(N log N),不是二次方。
   - 撞號走 `used` 字典,沒有線性掃描。
   - 端到端:2000 檔共 2 萬筆命中。`secret-scan --json` 3.3 秒、峰值 473MB。`evidence-pack` 全程 7.8 秒、峰值 480MB,條目被截到 2000 筆。
3. **preexec_fn(鏡頭 4)**
   - 子程序側先解除遮罩再跑 `extra`,順序正確。
   - preexec_fn 丟例外時,Popen 丟 SubprocessError,不是 OSError。檔案在 `_lint_spawn` 的 finally 關掉並解除遮罩,再被 `_ss_guarded` 接成 `error` 狀態。
   - 這次新增 preexec_fn 的兩處:shell 版 `Popen` 與 `_ss_touched`。我查過 `_lint_spawn` 呼叫端,沒有在多執行緒 worker 裡呼叫它的路徑,沒找到具體會死鎖的場景,所以不報。
4. **lumos-lintproj 殘骸清掃(鏡頭 4)**
   - 清掃程式(`_isolated_worktree_sweep`)不在這份 diff 裡,diff 只多了測試。
   - 它按資料夾 mtime 刪超過一天的,上層資料夾裡只有 `wt` 一個子項,mtime 等於建立時間。在 24 小時內不會掃到別的程序正在用的目錄。

## 三問
- **①原問題的修復效果**:已修復的行為證據是上面三項:中斷收尾乾淨、二分截斷不再多刪且成本可控、遮罩有測試守衛。歸因是未判定:我沒有在修前版本(e5465cc59)重跑同一案例。
- **②相鄰呼叫路徑**:證據包借登記表、standalone secret-scan 自己建登記表、`--json` 靜音開關進出都成立。派工掛鉤的退路邏輯不在 diff 內(repo 掛鉤 `scripts/hooks/claude/dispatch-lens-hook.py` 已是新版)。
- **③新發現的修前修後對照**:無新發現,不適用。

**未判定:`st.on_force = _evidence_pack_on_force` 這行被拿掉後,測試是否會紅。**
- 我在 clone 裡把該行換成 `pass`,跑 `-k evidence_pack`,結果 302 過、2 紅。
- 輸出被我截斷,看不到紅的是哪兩支;重跑時工作目錄已被刪,沒法補驗。
- `t_evidence_pack_secret_tmp_on_force` 是直接呼叫 `_evidence_pack_on_force()`,沒有送真訊號。`t_evidence_pack_secret_scan_interrupt` 只送一次 SIGTERM。
- 所以「接線被拿掉」是否有測試守住,我不能下結論,也沒能確認那 2 紅是這個變異造成,還是我環境的原因。
- 這一點不當成 finding。

## manifest(r2-manifest.json,1 條 claims)
- 這條屬於併發類(threading/global)。照派工詞,本 repo 判範圍外、標誤報。我沒有逐字讀 manifest。

## 圖譜固定席(r2-lens.txt)
- **lumos-cli-read(search 預設排除 superseded)**:不影響。diff 沒碰 search 的濾網。
- **pitfalls-code-loop**:不影響。`_evidence_pitfalls_source` 沒被修補改到,只是 collect 多串一個來源。
- **guard-kill(rc 優先序、`--json` 純淨)**:不影響。diff 沒碰 guard kill 的 rc 與 `--json` 路徑。`secret-scan --json` 是另一個指令。
- **bound-tests-gate**:不影響。diff 沒改閘的判定,只動 `_ss_*` 與證據包。
- **lumos-cli-lifecycle(re-inject 保留 sentinel 外內容)**:不影響。沒有碰 re-inject。
- **測試假綠形態(還原翻紅釘要有前置斷言)**:新測試都帶「前置」斷言。本席沒逐個驗還原翻紅,未判定。
- **design-loop**:不影響。
- **loop-convergence-recording**:不影響。
- **其餘只列名的節點(超出上限)**:沒逐條讀,未判定。
- **殘留段**:編排者已查 `governance/residual-index.json` 在這條分支沒有新增殘留,這題答「無」。

最高嚴重度:clean
