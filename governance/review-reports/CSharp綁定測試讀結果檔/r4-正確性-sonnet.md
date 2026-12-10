severity: minor

這一輪只審 r3 折入的差異。我讀了差異和全文,對照了主線(`HEAD` 5db7774dc)與選擇點那批(`csharp-l2b` 的 `cdd0f361d`)的程式。判定表八列、原因碼優先序、S1–S10 和預期值表的對應我逐格核過。`_ENV_MISSING_WHYS` 併入兩句、`_gate_event_fit_drop`、`_spec_gate_push_one`、`_cl_ok_forward_re`(在 `scripts/hooks/pre-push`)、`_isolated_worktree_sweep` 這些引用的名字和語意都屬實。我找到 4 條 minor,沒有 major。

1. 「語言表沒有 C# 那一列」時,沒寫是靠什麼認出這個平台是 C#
severity: minor
blocking: 否 — S7 預期值那一列的測試會當場翻紅,實作者不會帶著假綠上線,但設計沒給辨認方式,實作者得自己發明。
引句:「那種情況由前面的 fail-closed 接住」
- r3 為了 A7 把 `_RAN_EVIDENCE["csharp-xunit"]` 的 `read_results` 旗標拿掉,並規定走判定表只認語言表那一列。r2 版本是靠那個旗標認出 C# 平台,語言表那列被拿掉也認得。
- 現在列被拿掉時,`_run_bound_tests` 沒有任何依據知道這個平台是 C#。
- 如果實作者照字面做,有列才走判定表。列不在就走原本的 `_ran_evidence_check("csharp-xunit", tail)`。
- 因為 `re` 鍵保留,`Passed:\s*[1-9]` 照樣判綠。結果是新測試平台不理篩選照印 `Passed: 3` 時假綠,正是這份計劃要消滅的情境。
- 實作者得自己決定寫死字串 `"csharp-xunit"`,或另立辨認方式。
- 要補的是「列不在時,以 profile 名等於語言表原本那列的 `profile` 值判定」並寫明常數放哪。
- file: `scripts/lumos`:78459 的 `_ran_evidence_check` 目前只靠 `_RAN_EVIDENCE.get(profile)` 判。
- file: 選擇點那批 `_CHOICE_LANGS["csharp"]["profile"]` 在 `cdd0f361d:scripts/lumos` 第 84290 行附近。

2. 「兩邊差異全部都是參數」不成立:`keep_re` 兩邊不同,參數清單也不完整
severity: minor
blocking: 否 — `t_cs_choice_*` 既有測試會抓到,實作者會被迫回頭補參數,但設計稿目前的清單不能照抄。
引句:「兩邊都經同一支 `_cs_trx_run` 建結果夾、填 `run_env`、呼叫 `_kill_run`、刪夾;差異只在參數(上層目錄、前綴、`started`、非 0 時讀不讀)」
- 選擇點那批 `_ChoiceCsRun.run` 呼叫 `_kill_run(cmd, cwd, timeout, keep_re=self.row["keep_re"], extra_env=env)`。`keep_re` 是語言表的編譯錯誤樣式 `\): error `。
- 綁定測試閘依本篇「跑法」寫的是 `keep_re=<_ran_evidence_re 的 Passed 樣式>`。
- `_cs_trx_run` 的參數清單沒有 `keep_re`,也沒有 `cmd`、`cwd`、`timeout`。
- 實作者有兩條路,都出問題:
  - 兩邊都取 `row["keep_re"]`:綁定閘改變截斷行為。
  - 寫死 Passed 樣式:選擇點那批 S12 的檢查「截斷輸出時保留的錯誤行樣式是語言表那一列的」翻紅。
- 還有一處會讓「選擇點既有 `t_cs_choice_*` 照綠」落空。
  - 既有測試 `t_cs_choice_run_env`(S17)的假替身 `fake_kr(cmd, cwd, timeout, keep_re=None, extra_env=None)` 沒有 `started` 參數。
  - 如果 `_cs_trx_run` 一律傳 `started=started`(即使是 None),替身會丟 TypeError。
  - 該測試裡 `outs[how]` 只接 `RuntimeError` 與 `KeyboardInterrupt`,TypeError 會讓整條測試崩掉。
- 另外 `_ChoiceCsRun.run` 原本有 `os.path.isdir(self.scratch)` 的退回保護。
  - 上層目錄給了但已不存在時,改用系統暫存區。
  - 設計稿的「上層目錄(可為空)」沒保留這一步,抽共用時容易漏掉,行為會悄悄改變。
- 修法是參數清單補上 `cmd`、`cwd`、`timeout`、`keep_re`,並寫明「`started` 為 None 時不傳給 `_kill_run`」與「上層目錄不存在時退回系統暫存區」。
- file: `cdd0f361d:scripts/lumos`:29818 與 `cdd0f361d:scripts/test_lumos.py`:165810-165855。

3. `hints` 在 `red`、`unfilterable` 分支印到哪個通道,正文與 S8 互相矛盾
severity: minor
blocking: 否 — 兩邊寫法不能同時成立,但推送前掛鉤把輸出併成一股(`2>&1`),不影響掛鉤轉印,只影響測試與終端機的分流。
引句:「`cmd_bound_tests` 不帶 `--json` 時 應 印到標準輸出(放行、`red`、`unfilterable` 各分支都 應 印,`_cl_say_bound` 各分支同)」
- 範圍 1 正文寫 `red`、`unfilterable` 分支「跟該分支其他提示同一個通道」。
- 但主線 `cmd_bound_tests` 的 `red` 分支與 `unfilterable` 分支的其他提示全部印到 `sys.stderr`。`_cl_say_bound` 的 `unfilterable` 與 `red` 也是 stderr。
- S8 條款與預期值表第一列卻要求「標準輸出都有提醒那一行」。
- 照正文實作會印到 stderr,按 S8 寫的測試讀 stdout 會翻紅。反過來則違反「同一個通道」。
- 要擇一寫死。
- file: `scripts/lumos`:79211-79260(`cmd_bound_tests` 的 `red`、`unfilterable` 分支)與 89705-89720(`_cl_say_bound`)。
- file: `scripts/hooks/pre-push`:36 與 `_cl_out` 以 `2>&1` 收集。

4. `cs_items` 截斷的「量整行」回呼,在 `_bound_tests_log` 裡量不到 `ts`、`commit`
severity: minor
blocking: 否 — 4096 是政策值,超一點不會壞系統,但 S5「60 條」那列「整行不超過 4096 位元組」的斷言實作會對不上。
引句:「`size` 回呼量的是 `_bound_tests_log` 補完全部欄位後實際寫進帳的那一行」
- 實際寫進帳的那一行是 `_append_governance_log` 內才組的:`{"ts": ts, "commit": commit, **e}`。`ts` 和 `commit` 是它自己查 git 和時鐘算出來的,`_bound_tests_log` 看不到。
- 照字面實作的回呼只能量 `_rec`,量出來比實際少約 60 位元組。
- 結果是實際寫進帳的行會超過 4096 位元組。這正是 `_gate_event_fit` 註解裡警告過的「量的跟寫的不是同一行」,同一種錯誤。
- 要嘛讓 `_append_governance_log` 提供量長度的出口,要嘛明寫回呼要自己補 `ts`(固定 25 字元)與 `commit`,並把 S5 測試改成量實際帳行。
- file: `scripts/lumos`:1992-2030(`_append_governance_log`)與 78232(`_bound_tests_log`)。

低信心的疑點,不編號,交編排者決定要不要補驗:泛型測試類別(NUnit 泛型 fixture)在 `.trx` 的 `className` 長相(是否帶 `` `1 `` 或 `<T>`)沒有樣本。如果帶,綁 `類別.方法` 時 `_choice_cs_bound_hit` 的逐段比對會落 `no-match`,是假紅。S3 的落地前必驗沒列這一格,w17 也沒有泛型樣本。

各節狀態:
- 摘要、白話、為什麼、PRIOR-ART、RETIRE-IF:已讀,無 finding。
- 現況、判定表、原因碼優先序、整套跑、事件原因、規格閘與推送前判逃逸:已讀,無 finding。
- 〈落地順序〉、〈回退〉、〈不做〉:已讀,無 finding。
- 預期值表與條款:除上面第 3、4 條外,與正文對得上。

風險類逐項:
- 金流、對外送出、不可逆:同意計劃的排除理由。新增的只有本機結果夾與讀 `.trx`,結果夾用 `mkdtemp` 建立所以權限是 0700。殘骸留在暫存區最多一天,由 `_isolated_worktree_sweep` 收。
- 資安:`.trx` 解析拒收 DTD 並限大小和深度。傳給子程序的環境變數只有 `run_env` 那五個。事件帳寫的是設定裡的原字串,不寫本機絕對路徑。無新增面。
- 併發:去重鍵與每個工作各一個結果夾沒問題。唯一多的是 `read` 旗標在迴圈前判一次,與 `_secev_tq` 快路徑相容。
- 守衛面(會擋推送):
  - 任何真的跑過卻判沒證據的路徑,都是 fail-closed,不是假綠。
  - 唯一假綠入口是第 1 條(列被拿掉的退法)。
  - 同名類別被排除時判綠已在計劃的〈實務隱患〉認列。
- 圖譜節點 `Systems/bound-tests-gate` 的 ★INVARIANT★(紅、懸空、偽證據、證不出跑過 → 擋,rc1):不影響。證不出仍擋,換的只是證據來源。綁定測試 `t_bound_tests_gate` 用 python profile,不走 C# 判定表。

最嚴重 severity:minor,blocking 共 0 條。
