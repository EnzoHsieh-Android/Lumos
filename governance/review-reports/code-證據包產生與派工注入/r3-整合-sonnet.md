severity: minor

整合席 r3 報告:被審範圍 a0ea8df3..1509b6b5。文件包逐 hunk 讀完,並對照 scripts/lumos 與掛鉤原始碼。實驗都在我的臨時目錄 clone 做,報告前已刪。

## Finding 1:文件沒講證據包要在「會談專案目錄」跑,換成獨立工作目錄就附不上
severity: minor
blocking: 否
引句:「派完看席位回覆或派工附加內容裡有沒有證據包段:掛鉤是安裝時複製進使用者目錄的,舊版掛鉤不認這一行、會靜默不附」

- **場景:** SKILL.md 與 06 速查叫編排者在凍結材料那步跑 `lumos evidence-pack … --out governance/review-reports/<編號>/rN-evidence.json`。
  - 這個指令用 `Path.cwd()` 找 repo 根,檔寫進 cwd 那個 repo。
  - 掛鉤的 `--repo` 卻是 `CLAUDE_PROJECT_DIR`,也就是會談開啟的目錄(`scripts/hooks/claude/dispatch-lens-hook.py:580`)。
  - SKILL.md:65 自己承認「你在另一個工作目錄做事時」會算到別的地方。全域規則也要求並行工作用獨立 worktree。
- **重現:** 我建了 main 加 worktree `wt`(分支 feat)的小 repo。
  - 在 wt 跑 evidence-pack,成功,印出 `LUMOS-EVIDENCE:` 行。
  - 以 main 為 `--repo` 跑 `dispatch-lens <範圍> --json --evidence=<值>`,輸出 `{"evidence_text": "[證據包] 證據包沒附上:證據包檔不在,或不是一般檔。…", "evidence_fail": "missing"}`。
  - 改以 wt 為 `--repo`,證據包段正常附上。
- **後果:** 照文件操作會得到「派工照常、證據包沒附上」,所以不算撞牆,只是功能失效。
  - 〈怎麼用〉沒說證據包要在會談專案目錄產。
  - 也沒說派工詞必須同時有 `LUMOS-IMPACT` 行。掛鉤在 `find_marker` 回 None 時直接 return 0(約 566–569 行),`LUMOS-EVIDENCE` 會被整個忽略,連一行說明都沒有。
- **歸因:** 有證據的原有漏查。before(531d1bb)與 after(f7dc8fa)的 `Systems/證據包.md` 對 `CLAUDE_PROJECT_DIR`、專案目錄、`LUMOS-IMPACT` 的出現次數都是 0。
- **file:** `skills/lumos-code-loop/SKILL.md:65`、`docs/lumos-toolchain-knowledge/Systems/證據包.md`(〈怎麼用〉)

## Finding 2:計劃範圍 3 仍寫「第一版來源(三個)」,實際只做兩個
severity: minor
blocking: 否
引句:「3. **第一版來源**(三個;都在同一個程序裡呼叫,不另開 lumos 子程序,比照 `cmd_dispatch_lens_arm` 用 `contextlib.redirect_stdout` 收 JSON):」

- **場景:** 三個月後讀計劃的人看到範圍 3 的 bullet ②「呼叫 `secret-scan --json`」,會以為 `cmd_evidence_pack` 已經呼叫它。
  - 實際 `_evidence_pack_collect`(scripts/lumos:82159 起)只收 lint 與 pitfalls 兩個來源。
  - `secret-scan --help` 沒有 `--json`。
  - 範圍 6 與 `Systems/證據包`〈第一版的範圍〉都寫「不在第一個分支做」,所以同一份計劃內部與筆記互相不一致。
  - 計劃白話的「d2(第一版就接密鑰掃描)」同理。
- **歸因:** 有證據的原有漏查。before 的範圍 3 也寫「三個」,r3 修補只改了範圍 6 與 Systems。
- **file:** `docs/lumos-toolchain-knowledge/Projects/證據包產生與派工注入_計劃.md:39`

## manifest 判定(1 條 claims)
- scripts/lumos:81627 `\bopen\s*\(`,問「檔案 handle 有沒有 with/確定 close」:**誤報**。
  - 這行是 `os.open(path, O_RDONLY|O_NOFOLLOW)` 取 fd,不是內建 `open`。
  - 緊接 `os.fdopen(fd)` 失敗時 `except BaseException: os.close(fd); raise`,成功後走 `with fh:`,兩條路徑都會關。

## 圖譜固定席逐條答
- **lumos-cli-read(★INVARIANT★ search 排除 superseded):** 不影響。diff 沒碰 search 與 superseded 濾網。
- **pitfalls-code-loop(★RISK★):** 不影響。證據包只呼叫 `cmd_pitfalls(no_lint=True)`,沒有改它的分級或鏡頭規矩。
- **design-loop(處置閘第五步,審材須為 .md):** 不影響。掛鉤的 `ev = find_evidence_marker(prompt) if rng else None` 只在代碼審路徑,設計審 `--spec` 路徑不變。
- **bound-tests-gate:** 不影響。這次只新增測試。新筆記與計劃裡的 `[test:]` 名稱,除 S17、S18 外在 test_lumos.py 都有對應定義。
  - S17、S18 的測試是範圍 6 的預期懸空,在計劃正文條款而非 summary,`note_shape.test_refs=block` 看 summary,不擋。
- **guard-kill 兩條 INVARIANT:** 不影響。沒碰 guard kill 的 rc 優先序與 JSON 純度。
- **lumos-cli-lifecycle(re-inject 只覆蓋 sentinel 之間):** 不影響。沒碰 CLAUDE.md 注入。
- **測試假綠形態(還原翻紅釘要配前置斷言):** 不影響。Issue 新記的測試缺口是誠實揭露,沒有新增違反這條的測試。
- **loop-convergence-recording(★RISK★):** 不影響。證據包是卷證檔,不在帳列引用的凍結閉包裡,也被快照排除。
- **「這次新增的殘留算不出來」段:** 我翻了 diff,文件包與修補差異裡沒有 residual-index.json 或 .governance-log.jsonl 的變動。沒有新增殘留要逐條答。

## 本案特定鏡頭
- **三篇筆記與計劃對照 scripts/lumos:** 逐句核對,失敗代碼、鍵名與格式都對得上。
  - `_EVIDENCE_PACK_FAIL_CODES` 八個與計劃範圍 2 相同。
  - `_LENS_EVIDENCE_FAIL_CODES` 九個與範圍 4 相同,且與 `_LENS_FAIL_CODES` 無交集。
  - 開關 `evidence_pack.gate`、標記行格式、離開碼(rc2 空範圍/格式錯、rc4 非主線、rc130 中斷)與讀端 1 MB 邊界也都一致。
  - 摘要行沒有程式碼推得出的現況描述,lint 對 `Systems/證據包`、`Systems/派工鏡頭`、`Issues/證據包截斷多刪與測試缺口`、`Projects/證據包產生與派工注入_計劃` 皆 0 問題。
  - `Systems/codex-harness` 的 2 個 warning 是舊行,不在這次 diff。
- **Issue 的數字:** 我用 `_evidence_pack_build` 餵合成資料複現。
  - 8000 筆留 7573,20000 筆留 6272,60000 筆留 2134,100000 筆留 0。
  - 吻合 Issue 寫的「1700–3600 筆」「100000 整組刪光」,敘述沒有謊報。
- **LENS_FAIL_REASONS 與 `_LENS_FAIL_CODES` 的相等規矩:** 沒被破壞。證據包代碼表另立,不併入。
- **新 lumos 配舊掛鉤:** 掛鉤不傳 `--evidence`,證據包靜默不附。〈怎麼用〉已寫明,我確認 `~/.claude/hooks/dispatch-lens-hook.py`(Nov 9)是複製檔且含 `LUMOS-EVIDENCE` 的次數為 0,文件說法成立。
- **舊 lumos 配新掛鉤:** rc2 且 stdout 空時,掛鉤用 `i != ev_at` 拿掉 `--evidence=` 那個元素後重叫一次,圖譜段保住。
- **`_lens_emit_with_extra` 的其他呼叫者:** 第二個呼叫在 scripts/lumos:81496(設計審),沒帶 `prefix`,行為不變。
- **推送前漂移檢查:** `drift check --diff a0ea8df3..1509b6b5` rc0,無擋。`doctor` rc0,沒有點名新節點。`spec-trace` 對 S17、S18 報懸空,是範圍 6 的預期狀態。
- **ARCHITECTURE 與 reference.md 的 107:** `t_docs_enumeration_drift` 與 `t_command_index_complete` 皆綠。
- **相關測試子集全綠(1509b6b):**
  - `t_lens_evidence`:115 過
  - `t_evidence_pack`:112 過
  - `t_lens_hook`:13 過

## 修補鏡頭三問
本輪修補只改文件與一行程式註解,沒有行為改動。

1. **原問題修復效果(repair 案例,分開報):**
   - **G16(回頭條件已成立):** 已修復,有行為證據。
     - 命令:`python3.14 scripts/lumos drift check --diff 17c72e58e178dd2f87d4e020c31103109a0144e8..<sha>`。
     - before(531d1bb)擋下:「[probe 回頭條件成立了] Projects/證據包產生與派工注入_計劃.md:142 … REVISIT:[when-symbol:scripts/lumos::cmd_secret_scan][by:2027-03-31]」。
     - after(f7dc8fa)與最終 1509b6b 都只剩無關的「RULE 撤除條件判不了(只列出,不擋)」。
   - **G17(說法過期):** 已修復,有行為證據。
     - 命令:`grep -n secret-scan` 看 Systems/證據包 與計劃。
     - before 寫「等 secret-scan 進主線才接」與「寫這版時在本機分支 csharp-sec-b」。
     - after 改成「排在計劃範圍 6,另開分支做」。去重鍵加指紋的說法在範圍 6 也已補上。
   - **G18(CLI 圖與〈怎麼用〉):** 已修復,有文字證據。
     - before 的 ARCHITECTURE `evidence-pack` 出現 0 次,after 為 1 次。
     - 兩版 `t_docs_enumeration_drift` 都過。
2. **修補處的正常、錯誤與相鄰路徑(preserve 案例,分開報):** 仍成立。
   - 命令總數 107 沒變,文件列舉守衛綠。
   - `spec-trace` 對 S17、S18 照舊報懸空,before 與 after 都是 3 個「懸空」字樣。
   - doctor 照常,新增的日期 REVISIT(2027-01-31、2027-06-30)沒到期。
   - 一行程式註解沒有行為改動,t_evidence_pack、t_lens_evidence 與 t_lens_hook 全綠。
3. **新發現在修前、修後各是什麼:** Finding 1 與 2 在兩版文字相同,歸因都是原有漏查,不是修補造成的回歸。
   - Finding 1 的重現我只在最終版跑過(行為與修補無關,文件沒變)。
   - 修補差異本身未發現新問題。

## 未驗範圍
- 全套測試未跑,只跑上面的關鍵字子集。
- `note-shape --diff … --slots` 因 git 逾時回「這與剩下的名稱這次不查」,測試綁定存在性我是自己 grep 比對的。
- 未讀測試包;「測試是否有獨立判準」只能按名稱與 [S] 對應檢查,沒有逐支審測試內容。

最高嚴重度:minor
