severity: minor

## Finding 1:已放行命中和還沒放行的命中共用 2000 筆上限,放行的占滿時,真命中被擠出逐條必答
severity: minor
blocking: 否
引句:「        dkey = (*f, str(it.get("fingerprint") or ""))   # 去重鍵多一欄指紋:同一行同規則的兩把密鑰只差指紋,不能併成一筆(範圍 6)」
file: `scripts/lumos:83991`(`_evidence_cap_secrets`)、`scripts/lumos:84007`(`_evidence_secret_source` 把 waived_hits 以 `"waived": True` 併入同一來源)。

失敗場景:
- 輸入是同一範圍內有 2000 筆已放行的命中,檔名為 `a/vendor0000.js` 起;另有 1 筆還沒放行的真命中,檔名為 `z/real.py`。
- `_evidence_pack_items` 排序的鍵不含 waived,`_evidence_cap_secrets` 把所有 `secret-scan` 條目合計砍到 2000 筆。
- 排在後面的 `z/real.py` 因此被丟掉。派工詞裡「[證據包:逐條必答]」那節整段消失,只剩來源狀態列的「另有 1 筆沒寫進來」。

重現:
- 在我的 clone 載入 `scripts/lumos`,餵 `_evidence_pack_build` 2000 筆 waived 加 1 筆真命中。
- 結果是留 2000 筆、其中未放行 0 筆,`sources` 的 `omitted` 為 1。`_lens_evidence_text` 輸出不含「逐條必答」,也不含 `z/real.py`。

歸因:有證據的修復回歸。
- 修後(9234b87):如上。
- 修前(e583c8c64):該版沒有 waived 條目(`grep waived_hits` 為空),所以這個來源只含真命中,真命中不會被放行條目擠掉。
- 修前版我只用讀碼確認,沒有端到端重跑,因為修前根本沒有 waived 輸入。
- 觸發需要 2000 筆以上放行,實務上少見,所以定 minor。

## Finding 2:`evidence-pack` 的說明與家節點職責句還是「只收新增告警閘與 pitfalls」
severity: minor
blocking: 否
引句:「responsibility: 負責 lumos evidence-pack 產生代碼審證據包卷證檔(收新增告警閘與 pitfalls 結果、編號、截斷、寫檔)」
file: `docs/lumos-toolchain-knowledge/Systems/證據包.md:6`、`scripts/lumos:99636`(argparse help)、`scripts/lumos:98598`(命令說明表)。

失敗場景:
- 三個月後的人跑 `lumos evidence-pack --help`。
- 他看到「把新增告警閘與 pitfalls 的結果收成證據包」,看不出已經有 secret-scan 第三個來源。
- 他也看不出專案沒開秘密掃描時,每份證據包都會有一列「資安沒掃到:off」。
- 這段話在 `Systems/證據包.md` 內文已改,help 與 responsibility 沒跟上。

重現:`python3.14 scripts/lumos evidence-pack --help`,輸出的說明段落沒有 secret-scan。

歸因:有證據的原有漏查。修前 secret-scan 來源尚未接上,這段文字當時是對的;本次接上來源後沒同步改,所以更準確地說是本次改動漏同步。

## 已驗主張(附同一案例證據)
- **`secret-scan --json` 輸出與記帳**
  - input:臨時 repo,`secret_scan.gate=block`,範圍內有 1 個假的 ghp_ token。
  - 命令:`lumos secret-scan --diff main..HEAD --json`。
  - 結果:
    - 只印一行 JSON(status=scanned、hits 一筆含規則、檔、行、前 8 碼、指紋),離開碼 0。
    - 沒有新增治理帳、狀態檔等檔案,`git status` 只多卷證與放行檔。
  - 同範圍不帶 `--json` 的推送前模式仍印「擋下:…」並走原人讀路徑,行為沒變。
  - 這是修後單版驗證,未對修前版跑。
- **放行命中**
  - 用 `lint-waive` 放行該指紋後再跑 `--json`:hits=[]、waived_hits 一筆、`unseen.waived=1`。
  - 證據包記 `state=partial`,詳情「沒看到:已放行的命中 1 筆」。
  - `dispatch-lens --evidence` 印「[證據包:已放行的密鑰命中]」小節,帶指紋,不要求逐條回答。
- **證據包截斷**
  - 100000 筆 lint:1048541 位元組,留 9220 筆,耗時約 2 秒。這是 1 MB 容得下的上限,工單的「九成」成立。
  - 20000 筆同樣在 1 MB 內留 9220 筆。
  - 30000 筆 lint 加 2500 筆中文長檔名密鑰:檔 ≤ 1 MB,lint 先刪光再刪密鑰。
- **證據包開關讀分岔點版本**
  - 工作樹改成 off、分岔點是 on:仍附證據包段。
  - 主線上 off 的提交當 base:不附。
  - 範圍起點在 off 之前、主線之後才改 off:仍附。
- **標記行貼法**:`skills/lumos-design-loop/templates.md:180`、`06-代碼審與推送.md` 第 7 列、`lumos-code-loop/SKILL.md:44` 三處都是「原樣貼 `LUMOS-EVIDENCE:` 那一行」,一致。
- **作者列的守衛測試**:我跑了以下 7 支(各單獨 `-k`),全部 rc0。
  - `t_lint_spawn_child_mask_clean`
  - `t_evidence_pack_out_too_long`
  - `t_secret_scan_json_unseen`
  - `t_evidence_pack_cut_keeps_most`
  - `t_evidence_marker_paste_same`
  - `t_evidence_gate_reads_fork_point`
  - `t_lint_project_stale_lintproj_swept`
  - 只證明測試通過,不證明問題解決。其餘列出的案例沒跑。

## 三問
1. **原問題的修復效果有何行為證據?** 截斷多刪:100000 筆實跑留滿 1 MB。JSON 靜音:實跑無任何帳或狀態檔寫入。開關讀分岔點:三個案例實跑如上。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?** 推送前模式(不帶 `--json`)實跑仍擋並印出口,沒被靜音開關改到。證據包呼叫路徑實跑正常。相鄰的 `_lint_spawn` 兩種開法與 `_ss_touched` 讀碼檢視,`sigs` 為空時回 None,與原行為一致。
3. **新發現同一案例修前、修後各是什麼結果?** Finding 1 的修前為讀碼推得,不是實跑,見上。Finding 2 兩版文字相同,不涉及行為。

## manifest 判定
- 條目:`scripts/lumos` line 62051,class 併發,pattern 命中 `global _SS_QUIET`(`_ss_json_run`)。
- 判定:誤報。本 repo 併發類屬範圍外,且開關只在單一程序、單一呼叫路徑內設與還原,`finally` 還原。

## 圖譜固定席逐條答
- **guard-kill、lumos-cli-read、bound-tests-gate、lumos-cli-lifecycle、測試假綠形態、design-loop(各 ★INVARIANT★)**:這份 diff 沒動它們宣稱的行為。
  - 沒碰 guard kill 的 rc 優先序與 `--json` 純度(那是 guard kill 自己的 JSON)。
  - 沒碰 search 過濾、bound-tests 閘、reinject sentinel、處置閘。
  - 測試假綠那條要求還原翻紅釘要有前置斷言,測試包由別席審,我沒驗。
- **pitfalls-code-loop、loop-convergence-recording(★RISK★)**:不影響。diff 沒動 pitfalls 分級與迴圈記帳,只動證據包來源與秘密掃描出口。
- **「這次新增的殘留算不出來」那段**:無。編排者已查 `governance/residual-index.json` 在這條分支沒有新增殘留。

## 未驗範圍
- 測試總檔內容與各測試的獨立判準(別席審)。
- 強制結束(第二個訊號)時 `lumos-secret-scan-*` 暫存資料夾是否真被刪(只讀碼確認順序先收程序再刪)。
- 非 macOS 的路徑與 pid 上限行為。
- 修前版 `e583c8c64` 的端到端行為對照(只對 Finding 1 做了讀碼對照)。

最高嚴重度:minor
