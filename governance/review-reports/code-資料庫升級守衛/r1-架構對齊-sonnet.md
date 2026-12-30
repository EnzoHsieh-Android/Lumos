severity: minor
**問一:分層與依賴方向 — 對齊**

- `ef_guard.py` 不匯入主程式,git、開程序、開工作樹都走主程式傳進去的 host。這和 `scripts/evidence_sparse.py:11` 的做法一樣。
- 載入方式是把原本的 `_evidence_module` 抽成 `_sibling_module`(指紋比對後執行),兩個模組共用。
- 掛鉤只叫 `lumos ef-guard` 子指令,沒有跨層直呼。
- 時間上限、程序群組、中斷收尾、暫存工作樹沿用 `_lint_spawn`、`_lint_wait`、`_lint_wt_begin`/`_lint_wt_end`、`_isolated_worktree`。
- 推送起點、設定三版取嚴、狀態檔、放行帳沿用 `_push_*`、`_ss_settings`、`_ss_state_*`、`_lint_waivers_*`。
- 從被推那一版讀放行檔,已有先例 `_choice_push_waivers`。用 `ls-tree` 比兩版,介面契約閘也這樣做。

**問二:命名與錯誤處理 — 大致對齊,有 A1、A4、A5 三條不一致**

- `_EFG_*`、`_efg_*`、`cmd_ef_guard`、略過變數、本機帳寫字面閘名、最外層例外三分法,都照介面契約閘。
- 掛鉤把離開碼 2 和其他非零一律當擋,跟鄰居「其他非零就放行」不同。這是計劃〈範圍〉11 明寫的刻意決定,掛鉤註解也寫了,不列為發現。
- ⚠ 交編排者:「判不出」在帳上記 `blocked`。秘密掃描與介面契約記 `not-scanned`,證據大小記 `blocked`。鄰居本身不一致,不判。

**問三:第二種做法 — 沒有 major 級的,有 A1、A2、A3 三處小的另寫一份**

開程序、預算、放行、記帳都沒有另抄。這份 diff 另外把原本重複的參數檢查、AI 放行提醒、淺層判斷抽成了共用函式。

**不對齊清單**

**A1** 設定的 `ef_guard.projects` 另走一條讀解路徑,讀不懂時的處理跟鄰居不同。
- 鄰居把清單欄位放在設定解析裡驗(`_cd_cfg_parse` 的 `specs`),讀不懂就回「讀不懂的原因」;git 讀不出也算讀不懂(`_ss_cfg_at`)。
- `_efg_projects` 重新 `json.loads` 一次。
  - 被推那一版 git 讀不出(`st != "ok"`)時,當成沒寫 `projects`。
  - 別版寫錯時靜默丟掉,不印鄰居那種提醒。
severity: minor
- blocking: 否
- 引句:「cfg = json.loads(raw.decode("utf-8-sig")) if st == "ok" and raw.strip() else {}」
- file: `scripts/lumos:74645`
- 依據: file: `scripts/lumos:72279`

**A2** 放行指紋長度跟同類不同。秘密掃描與介面契約都是「前綴加 sha256 前 16 字」,這裡取 20 字。
severity: minor
- blocking: 否
- 引句:「return hashlib.sha256("\0".join(parts).encode("utf-8")).hexdigest()[:20]」
- file: `scripts/ef_guard.py:303`
- 依據: file: `scripts/lumos:73987`

**A3** 「理由至少 10 個字」在 `waived()` 又寫了一份,而且少了主程式那半條「要有實字」。`lint-waive` 入口兩條都驗,推送時的再驗只驗字數。
severity: minor
- blocking: 否
- 引句:「if not bad and len(re.sub(r"\s", "", note)) < 10:」
- file: `scripts/ef_guard.py:349`
- 依據: file: `scripts/lumos:57061`

**A4** 掛鉤的 ef-guard 擋下分支沒有印「逃生:…」段。Room 守衛、秘密掃描、介面契約三段都在掛鉤裡印這段,本段註解也寫「照上面介面契約那一段」。指令本身有印略過方式,證據大小那段同樣沒印。
severity: minor
- blocking: 否
- 引句:「elif [[ "$eg_rc" -ne 0 ]]; then」
- file: `scripts/hooks/pre-push:987`
- 依據: file: `scripts/hooks/pre-push:963`

**A5** 雲端範本的步驟條件用 `!cancelled()`,同一份產出裡其他檢查步驟(`tail.yml`)一律用 `always()`。
severity: minor
- blocking: 否
- 引句:「if: ${{ !cancelled() }}」
- file: `configs/new-project/ci/csharp.yml:22`
- 依據: file: `configs/new-project/ci/tail.yml:2`

不對齊共 5 條,其中 major 0 條。
總結:最高等級 minor

本席只讀檔與搜尋,沒跑測試、dotnet 或 lumos 閘,也沒改 repo。收工時照指定的字面指令清掉了本席的暫存目錄。
