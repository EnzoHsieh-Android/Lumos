severity: major

審查範圍是文件包(圖譜筆記、skills、ARCHITECTURE),必要時對照掛鉤與 lumos 真檔。基準版本是 2451f454。整份 diff 能對上程式的地方多半沒問題。有 1 條 major:計劃〈回退〉第一步照做會被推送擋下。另有 3 條 minor 是殘留的舊說法。

## 已對照過、對得上的部分

- 握手:計劃〈範圍〉5、`bound-tests-gate` 新 WHY、skill `06-代碼審與推送.md` 第 60 行,三處對 `scripts/hooks/pre-push` 第 384–409 行的實際行為一致。範圍包含離開碼 0 或 2 才講「版本對不上」、其他非零講「lumos 跑不起來」、128 以上中斷停下、截 120 字、`\r` 去除。
- 12 道閘:skill 06、`_PUSH_GATES`、掛鉤的 `pp_record_*` 三處閘名與順序相同。
- 作廢標記:被刪的 5 支測試(`t_prepush_cl_reason_table_matches_lumos`、`t_prepush_cl_reason_sentences_match_plan`、`t_prepush_plain_summary_anchor_note`、`t_prepush_secret_scan_old_lumos`、`t_prepush_feature_branch_old_lumos`)在 repo 內沒有任何 `[test:]` 指向它們。它們只出現在 `[test-gone:]` 或 `[manual:已撤除…]`。
- 計劃 S1–S12 與 `t_lumos_keeps_old_hook_probe_strings` 綁的測試名都存在。
- 作廢條款的 `[被取代:]` 都寫齊,包含 `secret-scan`、`contract-diff`、`bound-tests-gate` 的作廢行與舊計劃的 S7、S42、S8、S11。
- 4 篇被改筆記跑 `lumos lint` 都是 0 問題。
- 刪掉的機制殘留掃描:`bound-tests-gate`、`pitfalls-code-loop`、`secret-scan`、`contract-diff`、skills、ARCHITECTURE、README、CLAUDE.md 沒有活的殘留說法。
- 九串舊掛鉤探測字樣與舊掛鉤(3e2c24da3)實際 `grep` 的 8 處探針(共 9 串字樣)逐串對上。
- 新增列「只有 Systems/ 沒有 MOC/」的預期值,與 `t_prepush_standalone_vault_runs_gates` ⑤⑥ 一致。
- `_vault_in` 的說明句寫「另有兩處照抄」,`find_vaults` 與掛鉤 `have_vault` 都在,內容與 `_vault_in` 相符。
- 拆出的 `_push_summary_blocked_lines`:`lost`、`gates`、anchor 提示、`_CL_KIND_SAY` 換句、多 ref 才標 ref 都與計劃說法相符。

## 發現

**1.** 計劃〈回退〉第一步照做,推送會被裁判簽名那道擋下。
引句:「- 每一步合進主線後都通知同 repo 的其他會談合主線。」
這句是〈回退〉節最後一句,出現在 diff 的 `@@ -222,17` hunk 上下文裡。有問題的步驟在同一節的 `Projects/拆掉推送掛鉤配舊版lumos的相容_計劃.md` 約第 223–224 行。
- 照哪句做:第一步「退『掛鉤與測試總檔』這一組(`scripts/hooks/pre-push` 與 `scripts/test_lumos.py` 一起回到改動前,lumos 不動)」。重新簽名被寫在第二步「退 lumos、重新簽名」。
- 撞牆處:`ANCHOR_FILES` 管的是 `scripts/test_lumos.py` 與 `scripts/hooks/pre-push`,不含 `scripts/lumos`。第一步一退,`governance/anchor-baseline.json` 還是新雜湊,`anchor verify` 回 1,推送被擋。這道閘不能跳過,簽名要使用者回「簽」。簽名該放在第一步,不是第二步。
- 重現,在臨時 clone 做,已清掉:
  ```
  git checkout 2451f454; git checkout 3e2c24da3 -- scripts/hooks/pre-push scripts/test_lumos.py
  python3.14 scripts/lumos anchor verify
  ✗ anchor verify 失敗——驗證器(測試/檢查腳本)的內容跟上次核可的基準線不一樣:
    scripts/hooks/pre-push(期望 3d895c11… 實際 acb8c990…)
    scripts/test_lumos.py(期望 6dc3689f… 實際 ff0e13e0…)   rc=1
  ```
- 計劃自己記的 2026-12-21 實驗只跑了測試(`-k push_summary`、`-k prepush`),沒跑 `anchor verify`,所以沒抓到。
- 歸因:有證據的原有漏查。修前 47285af5 與修後 2451f454 的第 220–221 行和第 223–224 行文字相同:
  ```
  git show <版本>:docs/lumos-toolchain-knowledge/Projects/拆掉推送掛鉤配舊版lumos的相容_計劃.md | grep -n "第二步退 lumos、重新簽名"
  ```
severity: major
blocking: 是
依據: repro: `git checkout 3e2c24da3 -- scripts/hooks/pre-push scripts/test_lumos.py && python3.14 scripts/lumos anchor verify`(輸出如上,rc=1)
file: `docs/lumos-toolchain-knowledge/Projects/拆掉推送掛鉤配舊版lumos的相容_計劃.md:223`

**2.** 〈回退〉第一步也沒交代消費專案的退法,這點併入第 1 條一起修。
- 上一版〈回退〉寫了「消費專案:跑 `lumos update` 再 `lumos anchor approve`」。這份計劃只講本 repo。
- 掛鉤是 `lumos update` 複製進消費專案的,那邊也要重簽。
- 這條只是補充,不單獨成條,不影響嚴重度。

**3.** 已完成計劃裡有活的舊相容說法,沒標「已拆」。
引句:「(2026-12-20 起簡版彙總整段拆掉,這條不用修了;彙總失敗改成只印一句,見 [[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]])」
這句是 diff 裡 Issue 的處理方式,同批已改的其他計劃也用同一種標法。沒標的有:
- `推送前一次列出全部擋下原因_計劃.md:67`:「原因用對照表寫死的一句,對照表查不到的用通用句」。下一行(第 68 行)已標作廢,上一行沒標。
- `秘密掃描與套件弱點接進推送前_計劃.md:447`:「新掛鉤配舊 lumos:掛鉤照既有的探法先讀 lumos 檔找子指令的註冊字樣,沒有就不叫」。第 504 行與第 597 行的表格列也是同一說法。
- `推送只跑受影響測試_計劃.md:64`:「讀 lumos 原始碼找字樣……找不到(舊版 lumos)就不帶」。
- 失敗場景:三個月後的人照 `秘密掃描…:447` 去找「掛鉤讀 lumos 檔找註冊字樣」。掛鉤裡已經沒有這段,會白找。握手版也不是「靜默不掃」,是整次擋下。
- 歸因:有證據的原有漏查,兩版相同:
  ```
  git show 47285af5:docs/lumos-toolchain-knowledge/Projects/推送前一次列出全部擋下原因_計劃.md | grep -n "原因用對照表寫死的一句"
  ```
  把 47285af5 換成 2451f454 結果一樣。
severity: minor
blocking: 否
依據: rule: 殘留的舊相容說法,與計劃〈範圍〉8「已完成計劃…散文指示改寫」同類
file: `docs/lumos-toolchain-knowledge/Projects/推送前一次列出全部擋下原因_計劃.md:67`

**4.** Issue `推送前收集第五輪放行的小缺口` 只劃掉一條症狀,其他兩處還把簡版彙總當待修。
引句:「~~`push-summary` 失敗時的簡版彙總把 ref 名原樣印出,沒有清 C1 控制字元與雙向覆寫、沒有截長度(資安 F1)。~~」
- 撞牆處:`summary:` 的 PITFALL 行(第 14 行)仍寫「簡版彙總 ref 名沒消毒」。〈什麼條件算修好〉(第 42 行)仍要求「簡版彙總的 ref 名照 `_esc_clean` 同等消毒」。接手的人照第 42 行去找簡版彙總的程式,掛鉤與 lumos 裡都已不存在。
- 歸因:修補不完整。修前與修後 `grep -c 簡版彙總` 都是 3 行,修補只劃掉其中 1 行。
severity: minor
blocking: 否
依據: repro: `git show 2451f454:docs/lumos-toolchain-knowledge/Issues/推送前收集第五輪放行的小缺口.md | grep -n 簡版彙總`(第 14、25、42 行,只有第 25 行是劃掉的)
file: `docs/lumos-toolchain-knowledge/Issues/推送前收集第五輪放行的小缺口.md:14`

**5.** `t_prepush_hook_api_flags_pinned` ⑤ 沒有前置斷言證明「旗標被拿掉會紅」。
引句:「| S10 | lumos 那邊把 `doctor` 的 `--capped` 改名,掛鉤沒改、介面版本沒改 | 守衛測試紅(掛鉤帶的旗標真 lumos 不認得) | 這份計劃〈範圍〉5,代碼審 r2 資安席 |」
- 預期值表承諾⑤會紅,但測試裡沒有構造「缺旗標」的案例。`_hook_flags_missing_in_lumos(calls, lumos=None)` 的 `lumos` 參數沒有任何呼叫端用到。
- 這與 `測試假綠形態` 的 INVARIANT(翻紅釘要配前置斷言證明現場成立)有落差。
- 我手動驗過偵測器有效:把 `doctor` 的 `"--capped"` 改成 `"--capped-x"`,`doctor --help` 的用法段只列 `--capped-x`,偵測器會判缺。所以目前不是假綠,只是這個證據沒存在測試裡。
- 歸因:未判定。測試在修後版本才出現,修前沒有 ⑤;編排者的改壞實驗只在修後版本做過。
severity: minor
blocking: 否
依據: file: `scripts/test_lumos.py:98531`(在 2451f454 版本裡)

## 其他判定

**修補效果與保留案例**(依 r3-cases 分組)
- 獨立知識庫判法與舊命名知識庫:修後版本 ⑤⑥⑦ 與預期值表對得上。修前缺證據,未判定。保留案例的 `MOC/` 加 `Systems/` 或 `Verification/`、`docs/*-knowledge`,測試 ①②③④ 涵蓋。
- 握手看離開碼:掛鉤第 394–398 行 `ha_rc -eq 0` 條件存在,「印 1 但回 1」會落到「lumos 跑不起來」分支。
- 旗標反方向:見第 5 條。
- 說明句與刪別名函式:無行為案例。
- 彙總拆函式:程式比對行為不變,未發現差異。我沒有重跑 `-k push_summary`,那是編排者已跑過的部分。

**固定席節點**(逐條判不影響)
- `bound-tests-gate`(`code-loop` 對綁定測試真跑的 INVARIANT):沒有破壞。本輪改的只是文件、`_CL_KIND_SAY` 句子搬家與拆函式,`bound_tests` 種類的句子沒變。
- `code-loop守衛main-direct盲區`、`pitfalls-code-loop`、`reversibility-governance-ledger`、`loop-convergence-recording`:本輪文件包只動計劃與 Issue,沒有碰到它們宣稱的行為。
- `lumos-cli-read` INVARIANT(`search` 預設排除 `superseded`、不排除 `stale`):新標作廢的行會被預設搜尋排除,這是該合約預期的行為。
- `guard-kill`:不涉及。
- `測試假綠形態`:見第 5 條。

**殘留必答題**
- 本輪沒有新增殘留。
- 我獨立核對:`r3-repair.patch` 內 `residual` 出現 0 次;`governance/residual-index.json` 在 3e2c24da3..2451f454 沒有差異;`docs/.governance-log.jsonl` 新增列的 `residual-ask` 為 0 筆。
- 所以沒有問答被換編號或改字重問,也沒有「第二個代理」的情形。

**〈回退〉照做能不能退回**
- 不能,見第 1 條。
- 順序(先退掛鉤、再退 lumos)本身是對的:第一步退掛鉤與測試時,lumos 仍是新的,舊掛鉤配新 lumos 這個方向確實支援。缺的是簽名那一步。

最後一行總結:max severity = major(第 1 條,〈回退〉第一步被裁判簽名擋下)

暫存清理:已執行 `rm -rf /tmp/lumos-seat-work/code-拆掉推送掛鉤配舊版lumos的相容/整合-sonnet`。我沒有設任何 `LUMOS_SKIP_*`,也沒有在 repo 根做 commit、reset、checkout 或 stash。
