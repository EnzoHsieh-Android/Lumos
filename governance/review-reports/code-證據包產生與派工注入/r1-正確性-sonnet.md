severity: minor

我的臨時目錄已用指定的字面指令刪除。整份審查是在 clone 上讀碼和實驗做完的。前一個程序被中斷時,背景跑的測試已被殺,所以沒有拿到 `-k evidence_pack` 的完整結果。刪除前 `lsof` 還列出一個 git 程序(PID 36274)開著我 clone 裡的檔案,我沒等它結束就刪了。

**1. 密鑰命中在檔名含非 ASCII 字元時,證據包整份產生失敗**
severity: minor
blocking: 否
引句:「證據包刪完可刪的來源還是超過 {cap} 位元組」
- 位置:`scripts/lumos` 的 `_evidence_pack_build`、`_evidence_pack_dump`。計劃寫「檔名超過 200 字截斷,密鑰部分最多約 600 KB」,這個估算只對 ASCII 檔名成立。
- 失敗輸入:2000 筆密鑰命中,檔名是 `設定/` 加 198 個 CJK 字元。
- 走到的行:`_evidence_pack_dump` 用 `ensure_ascii=True`,每個 CJK 字元展開成 6 位元組(`\uXXXX`)。2000 筆加起來超過 1 MB,而 `secret-scan` 來源不在 `_EVIDENCE_CUT_ORDER` 裡,沒東西可刪。
- 結果:我在臨時 clone 裡直接呼叫 `_evidence_pack_build`,丟出 `ValueError: 證據包刪完可刪的來源還是超過 1048576 位元組`。`cmd_evidence_pack` 把它接成 `internal`,整份證據包沒寫出來。違反 S5「2000 筆以內的密鑰命中都在」。
- 為什麼只標 minor:這版沒有任何程式會產生 `secret-scan` 條目,範圍 6 這次不做,所以目前走不到。
- 測試缺口:`t_evidence_pack_size_cap` 的密鑰檔名全是 ASCII,抓不到這個。

**2. 一條命令都沒跑到、狀態字串又不在早退清單時,原因會被誤標成 no-files**
severity: minor
blocking: 否
引句:「return "env-unavailable" if v.get("autopass_reason") else "no-files"」
- 位置:`_evidence_lint_unran_status`。
- 失敗輸入:宣告了命令,但全部因時間預算不夠而沒跑(`ran` 為空,`undone` 為 budget 類)。
- 結果:判定狀態是 blocked 這類,不在 `_EVIDENCE_LINT_UNRAN` 裡。又因為宣告存在,也不會回 `no-config`,最後落到上面這一行,附上「no-files」。
- 影響:來源仍正確記為「沒檢查」,不會被寫成乾淨,只是附的原因字樣不實。這是我走一遍程式推論的,沒另外重現。

**走過後判定正確、不報的項目**
- gate 為 off 時輸出逐字相同:
  - 沒帶 role、arch 時走 `_dispatch_lens_graph` 的快速路徑。
  - 帶 role、arch 時,`ptext` 為空,`_lens_emit_human` 與 `_lens_merge_prefix` 都等同舊行為。
- 範圍兩端核對、sha256、逐段 lstat、`O_NOFOLLOW`、1 MB 加一位元組的讀法:這幾段沒找到會出錯的輸入。
- `_lint_new_tools` 新增的 `_LINT_WT_REG["work"]` 設定與清空:`_lint_new_tools` 只被 `_lint_new_verdict` 呼叫,不會蓋掉工作樹模式自己的 `work`。
- 檔案 handle:`_lens_evidence_load` 用 `os.fdopen` 加 `with`,`_write_bytes_atomic` 在任何例外都會刪暫存。
- 範圍檢查順序:`base_not_mainline` 先於 `empty_range`,跟 `_dispatch_lens_graph` 一致。
- 掛鉤 `ev_at` 的索引:是在 `argv.append` 之前記的,重叫時移除的就是同一個元素。

**manifest 判定**
`scripts/lumos:78947` 的 `open(` 資源題判誤報。新增的讀檔用 `os.fdopen` 加 `with`,寫檔走 `_write_bytes_atomic`,沒有漏關的 handle。

**圖譜固定席**
本次沒附固定席節點(鏡頭計算超時),不必逐條答。我看過 diff 動到的 `Systems/codex-harness`、`Systems/派工鏡頭`、`Systems/證據包`,新增段落跟程式行為一致,沒看到破壞既有合約。

**本案特定鏡頭**
- 預期值表 S1 到 S19:S3、S5、S7、S9、S10、S11、S13、S15、S19 我都用程式或實驗走過,結果符合「預期」欄。S5 只有 ASCII 檔名成立(見 finding 1)。
- 編號算法、截斷優先序(lint 先刪)、範圍兩端核對:各挑輸入走過,沒找到會出錯的輸入。

**角色卡**
- be-api-compat:`evidence_text`、`evidence_fail` 是新增欄位,舊掛鉤讀 JSON 時會忽略,舊 lumos 遇到 `--evidence=` 由掛鉤拿掉重叫,相容。
- be-authz:本案沒有新增端點,讀檔限定在 `governance/review-reports/` 底下。

最高嚴重度:minor
