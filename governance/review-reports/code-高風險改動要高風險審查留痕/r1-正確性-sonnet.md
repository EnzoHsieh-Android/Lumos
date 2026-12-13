severity: major
以下是原樣重交的報告,內容、編號(z1 到 z4)與嚴重度都沒改,只修了兩處格式。我用 grep 逐句確認過每條引句都在 diff 檔裡找得到。

severity: major

整份 diff 我都讀過了。主要風險是停用開關(環境變數)推遲生效日時,三條放行路徑的提醒與事件完全沒有測試守著。我實測把這三處各自拿掉,`t_codeloop_tier_match_env_disables_all` 全都照綠。

### z1 推遲提醒與事件在追尾豁免路徑沒有測試守著
severity: major
blocking: yes
file: `scripts/lumos`(本案 hunk,`_codeloop_guard_verdict` 的追尾豁免分支)
引句:「_codeloop_tier_deferred_log(repo_root, marker_sha, marker_branch)」
具體失敗場景:
- 輸入:環境變數設成 `2099-01-01`,通過紀錄是定錨 light、時間 2090 年,紀錄之後只多一個簿記提交。
- 執行路徑:走到 `_vok and not _tok` 之後的 `elif _vok:`,放行,並應該呼叫 `_codeloop_tier_deferred_log` 印提醒、記事件。
- 驗收條款 S7 寫「被認的紀錄照常數本來不算數時,應印提醒並記一筆事件」,沒有限定哪一條認紀錄的路徑。
- 測試 `t_codeloop_tier_match_env_disables_all` 只走同版路徑(`_tm_high` 直接寫紀錄、不加簿記提交),沒有追尾豁免的案例。
- 重現:我把追尾分支裡的 `if _tdef:` 呼叫整段拿掉,跑 `python3.14 scripts/test_lumos.py -k t_codeloop_tier_match_env_disables_all`,輸出 `14 passed, 0 failed`。這個改壞會讓追尾路徑被推遲放行時靜默,正是 lens 4(b)問的漏洞。

### z2 推遲提醒與事件在合併那一側路徑沒有測試守著
severity: major
blocking: yes
file: `scripts/lumos`(本案 hunk,`_codeloop_merge_side_pass`)
引句:「if ev.get("_tier_deferred"):」
引句:「_codeloop_tier_deferred_log(repo_root, marker_sha, ev.get("branch"))」
具體失敗場景:
- 輸入:合併提交,合進來那一側的通過紀錄是定錨 light、時間 2090 年,環境變數設成遠期。
- 預期:`_codeloop_merge_side_tier_pick` 把事件標上 `_tier_deferred`,`_codeloop_merge_side_pass` 據此記事件並立旗標,由 `cmd_code_loop` 印提醒。
- 測試 S7 沒有任何合併提交案例,S11 與 S19 的合併案例都在規則生效中跑,沒有一個設遠期。
- 重現:我把這個 `if` 兩行刪掉,同一條測試 `14 passed, 0 failed`。

### z3 記通過時推遲放行的事件沒有被斷言
severity: major
blocking: yes
file: `scripts/lumos`(本案 hunk,`_codeloop_pass_gate`)
引句:「print(_CODELOOP_TIER_DEFER_SAY, file=sys.stderr)」
引句:「_gate_event_or_warn(repo_root, "code-loop", "warned",」
具體失敗場景:
- 輸入:環境變數設成 `2099-01-01`,對判 high 的改動用定錨 light 的迴圈記通過,放行。
- 測試只斷言 `r.returncode == 0` 與 stderr 含提醒字樣,沒有讀治理帳確認 `tier-match-since-overridden` 事件。
- 重現:我把 `_gate_event_or_warn(...)` 整段拿掉(提醒 `print` 保留),同一條測試 `14 passed, 0 failed`。
- S7 要求「印提醒並記一筆事件」,記通過這條路的「記事件」那半沒有守衛。

z1 到 z3 同根因:S7 的測試只驗了「推送檢查、同版路徑」那一個點,另外三個認紀錄或放行的地方只靠肉眼比對。重現的做法:在 `git archive` 出來的 scripts 副本上各刪一處、跑那條 `-k`,都沒有紅。建議補三組案例:追尾豁免、合併那一側、記通過後讀帳。

### z4 環境變數壞值退回常數時沒有任何警示
severity: minor
blocking: no
file: `scripts/lumos`(`_codeloop_tier_match_since_key`)
引句:「k = _loop_ts_key(v)」
引句:「return k if k is not None else _loop_ts_key(_CODELOOP_TIER_MATCH_SINCE)」
具體失敗場景:
- 輸入:使用者想關掉規則,設 `LUMOS_CODELOOP_TIER_MATCH_SINCE=2099-01-01T00:00`(漏了時區)或 `2099-1-1`。
- 執行:`_DAY_RE.fullmatch` 不成立,`_loop_ts_key` 回 None,靜默退回常數,開關沒關上,也不印任何字。
- 測試 S7 把「壞值退回常數」當成預期行為,這是設計決定,不是漏測。
- 應急關閉時,使用者很可能寫成這種格式並相信已關掉,這時推送會被擋,也不知道原因。
- 降為 minor,是因為擋下的原因句仍會印出來,使用者可以看出規則還在作用。

### 其餘我走過、沒找到問題的點
- **(a) 四處判得一致**:同版、追尾豁免、合併那一側都走 `_codeloop_record_tier_ok`,記通過走 `_codeloop_pass_verify` 比對定錨。我沒找到讓定錨不是 high 的通過紀錄在 tier=high 時被認的路徑,只有設計明訂的補足規則例外。
- **(b) 停用開關**:所有生效處都經過 `_codeloop_tier_match_applies` 這一個點,三個放行處的提醒與事件都有寫。缺的只是測試(z1 到 z3)。
- **(c) 掛鉤**:三種原因句都以「tier=high 且」開頭。提醒行以「提醒:」開頭,命中掛鉤的轉印正則 `提醒|…`,而且不含「tier=high 且」。`_codeloop_review_block` 在整側不算數時只留分級那一句,前綴也保留。
- **(d) 不是 high 的改動**:輸出與結束碼不變。只有本機紀錄檔與治理帳事件多了 `loop` 與 `anchor_tier` 欄位,測試 S15 已斷言這是預期。
- **(e) 日曆相依**:新測試用過去日期(2020)或寫死 2090 年的紀錄時間,哪天跑都成立。測試總檔把環境變數預設到 9999 年,舊測試也不受影響。
- **時間**:生效日比的是絕對時刻(UTC 秒數),台北凌晨 1 點換算正確。時間欄位缺或壞時拿判定當下的時間比,是文件記載的有意設計。
- **新舊互讀**:舊紀錄沒有 `loop` 與 `anchor_tier` 欄位時,新程式在生效後會擋並教人重記,這是設計。舊程式讀新紀錄只會忽略多出的欄位。
- **補足規則**:`earlier_high` 排除了第一個母的祖先,視窗只含第二個母的第一母鏈,我沒找到挪用主線舊紀錄的路徑。

### 圖譜鏡頭
這次沒附固定席節點,按派工詞不逐條答。

### 角色卡
這次改的是工具鏈本身的 Python 與腳本,沒有前端或後端的卡可對,略過。

### 測試
我只跑了 `-k t_codeloop_tier_match_env_disables_all`。三次變異都在 `/tmp` 底下的 `git archive` 副本上做,沒有改 repo 的任何檔。我自己建的暫存目錄已用字面路徑刪掉。

整份 finding 裡最高等級是 major。
