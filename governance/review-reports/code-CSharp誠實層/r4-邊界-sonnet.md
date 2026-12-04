severity: minor

我發現一條 minor。`-k honest` 子集 101 案例全過,但沒有任何測試抓得到這一條。

1. `_json_at_ref` 在 deadline=None 時,git 單次逾時從 20 秒悄悄變成 10 秒
severity: minor
blocking: 否
引句:「r = _lens_git(repo_root, "show", f"{ref}:{rel_path}", binary=strict, timeout=timeout)」
佐證 file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:74025`(簽名 `timeout=10` 原本是死參數,舊碼沒傳給 `_lens_git`),`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:73396`(`_lens_git` 預設 timeout=20)。
- 失敗場景:不帶 deadline 的既有呼叫端(`scripts/lumos:74096`、`74097` 讀 `.lumos/config.json`、`cochange.json`)。大型 repo 或磁碟慢時,`git show` 花 10 到 20 秒,修前能讀到,修後逾時回 None,設定被當成不存在。
- 作者宣稱「None 時行為不變」,這處不成立。
- 修前與修後各跑一次,把 `_lens_git` 換成記錄函式再呼叫 `_json_at_ref("/tmp","HEAD","x.json")`:
  - 修前 40a011ec:傳給 `_lens_git` 的 timeout 是 None,即沿用預設 20。
  - 修後 e75cfe31:傳進去的 timeout 是 10。
- 最小修法:`timeout=None` 沿用 20,或 `if deadline is None: t = 20`。
- 歸因:有證據的修復回歸(兩版查證如上)。

另有一個沒走到失敗的觀察,不計入 finding:`_unseen_prep` 現在讀 skip_dirs 時多跑 git,吃的是三格共用的 `_UNSEEN_BUDGET`。這一步逾時就整包回「逾時」,guard 和 lint 兩格雖然用不到 skip_dirs,也一起被換成「算不出來」。修前這步不跑 git,不會觸發。這只讓提醒變少,不改 rc,我沒有造出能穩定重現的輸入,所以沒標。

三問答覆:
- 原問題的修復效果:`deadline` 從 `_vendored_state`、`_vendored_range_states`、`_vendored_skip`、`_choice_skip_dirs_at`、`_trusted_decl_ref`、`_lens_trusted_ref`、`_mainline_ref`、`_lens_full_sha`、`_lumos_config_at_ref`、`_json_at_ref` 一路傳到 `_lens_git_dl`。deadline 剛好 0 時 `_json_at_ref` 回 None、`_lumos_config_at_ref` 回 `(None, "git-failed")`、`_unseen_prep` 回「逾時」。測試檔 `scripts/test_lumos.py` 約 160745 到 160785 行對這幾條有案例,`-k honest` 全過。
- 相鄰呼叫路徑:
  - `_unseen_decl` 改成只回集合後,`decl[0]`、`decl[1]` 在 `scripts/lumos` 只剩 19958 行那處,屬於無關的另一個 decl。
  - `_codeloop_unseen_step` 傳給 `_unseen_lint_seen` 的是整個集合,`memo={"decl": decl}` 也一致。
  - 測試檔裡 `_lens_full_sha`、`_mainline_ref`、`_vendored_state`、`_vendored_skip`、`_json_at_ref`、`_lumos_config_at_ref` 的假函式都已收 `**_k`,我沒找到漏改的。
  - `_tg_rb_entry` 的訊息已跟著 `_TG_SRC_EXTS` 列。
- 新發現在修前與修後:只有上面那條 timeout 20 變 10,修前 20、修後 10。

未驗範圍:
- 清單剛好 20、21、0 支與「另 N 支」那行、`--json` 全列,不在這輪修補範圍,我沒碰。
- 計劃預期值表和手冊那句,我沒逐條核對。
- 全套測試沒跑,只跑了 `-k honest` 子集。
- 圖譜鏡頭:固定席清單(`bound-tests-gate`、`guard-kill`、`lumos-cli-read` 等)牽連的是 `pre-push`、`scripts/lumos`、`scripts/test_lumos.py`。這輪修補只改既有函式的選填參數與讀可信版本的路徑,沒動這些合約綁的行為,我判斷不破壞。
- 「這次新增的殘留」那題,鏡頭材料寫明算不出來(時間預算用完),我沒有翻 `governance/residual-index.json` 核對,所以對那題答不出,標為未判定。

臨時目錄 `/tmp/lumos-seat-work/code-CSharp誠實層/邊界-sonnet` 已照指定字面指令刪除。

總結:最高 minor,共 1 條,blocking 0 條
