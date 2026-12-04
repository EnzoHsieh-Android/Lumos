severity: clean

我把 spec 的〈用詞〉〈範圍〉1–6〈不做〉〈驗收條款〉S1–S6〈預期值表〉17 列,逐條對照 r1-snapshot.patch 與 repo 實碼。判定結果是沒有縮水、沒有未實作、沒有多做。沒做實驗,沒改 repo,沒建暫存目錄,所以沒有東西要刪。

## 縮水

無。

## 未實作

無。

## 多做

無。補充兩點,都不算多做,但判不準的標 ⚠ 交編排者:

- ⚠ diff 含新增檔 `docs/lumos-toolchain-knowledge/Projects/CSharp後端平移總路線_計劃.md`(patch 第 1–82 行)。spec 的 `related` 與〈為什麼〉都指向它,它是純筆記、不是行為變更,所以不算多做。
- ⚠ `_unseen_decl_exts` 還原 `_PLATFORM_ROOT_WARNED`(patch 約 805–811 行)。spec 只寫「收起來丟掉」,沒寫還原這個集合。但〈用詞〉的目的是讓提醒「照舊由原本讀設定的地方印」,S5 也有測試釘這點,所以是為合規必須做的,判為已實作。

## 已實作逐條清單

〈用詞〉
- 推送判定與放行小結:`_cl_say_unseen` 加在 `_cl_say_ok_extras` 末尾(patch 約 1089 行)。
- 新增告警閘狀態:not-checked 與 env-unavailable 改成「提醒:」開頭,off 不算(約 1118–1123 行)。
- 只認特定語言的三道:`_KT_SIT_EXTS`、`_TG_SRC_EXTS`、`_lint_new_cmd_targets`(約 620、650、951–955 行)。
- 測試平台宣告:`_unseen_decl_cfg` 讀一次設定,外層物件、非空 platforms 的 profile 名驗證、空物件改看 `test_profile` 都有。`load_platforms(cfg=)` 加 `redirect_stderr`,任何例外回 None(約 777–825 行)。
- 宣告的程式語言:扣掉 `test_tool`,副檔名用 `_testmap_ext` 轉小寫補點號。maestro、playwright 已加 `test_tool: True`;別名只有 `node-vitest`,與工具無關(約 536、548 行)。
- 改動清單:`_sc_changed_files(deadline=None)` 加上 `_sc_numstat`,剩餘秒數 ≤0 不呼叫 git,`TimeoutExpired` 回 `(None,"逾時")`,沒加 `-M`(約 574–596 行)。
- 終點檔案清單:`ls-tree -r --name-only -z`,與改動清單共用截止時間,另外用於認被刪的檔與測試檔版面(約 828–856、876 行)。
- 測試檔判法:`_choice_is_test` 加 `_nodehome_layout(tree ∪ paths)`(約 876、886 行)。
- 沒看的檔口徑:
  - 選擇點:`adds` 模式要終點還在且有增行或二進位;不是測試檔、不在 `skip_dirs` 由 `_unseen_choice_cell` 篩。
  - 作弊比對:`any` 模式。
  - 新增告警閘:`adds` 模式加 lint 已涵蓋的副檔名,`last_lint_new` 為 None 或 off 不算。
  - 純改名 0/0 在 `adds` 被濾掉、只進作弊那格。
  - `_vendored_skip(paths=)` 排除工具副本。
- 沒看提醒行與算不出來那行:`_kill_esc`、超過三種副檔名寫成「等 N 種」、`_unseen_fit` 超過 100 字改用不帶副檔名的版本、算不出來那行用短原因。

〈範圍〉
- 範圍 1:
  - `_unseen_files` 簽名與回傳形狀符合,逾時進門不呼叫 git,例外回 `例外 <類名[:30]>`。
  - 常數抽出,`_kt_sit_hunks` 與 `_tg_kind` 改讀常數。
  - `test_tool` 已加。
- 範圍 2:`choice-points` 在 `_choice_range` 之後、`_choice_tables` 與 ast-grep 之前呼叫,`seen_exts=_KT_SIT_EXTS`、`"adds"`、`_UNSEEN_BUDGET`,rc 不變,範圍解不出來時照舊 rc 2 不印(約 745–747 行)。
- 範圍 3:
  - `test-guard` 用 `used..tip` 與 `"any"`,提醒行在候選清單前,逐行列檔名經 `_kill_esc`。
  - `--json` 加 `unseen`,格式是 `{files:[{path,kind}],error}`,path 為原字串。
  - 沒有測試平台宣告時 `unseen` 為 null(spec 沒定義這個情況,不算偏離)。
  - rc 不變。
- 範圍 4:
  - `last_unseen` 開頭清 None。
  - `mech_only` 不設掛勾。
  - 掛在 `_CodeloopKg.fin`,只在 `blocked` 為假時呼叫一次,所有放行早退都經過 `fin`。
  - 範圍用 `_codeloop_disp_range`,頂端在主線回 None,取不到 HEAD 算不出來,零 sha 起點算「git 讀不到」。
  - 三格共用 memo 與 20 秒截止時間,`diff_range` 取收尾當下的值。
  - 例外只記文字,不呼叫 `_gate_failopen`、不寫帳、rc 不變。
  - 放行小結三格各寫各的數、0 的不寫。
  - 「作弊比對看過 Kotlin/Java 的改動」已改。
  - `_CodeloopKg.arm_unseen` 取收尾當下的 `diff_range`。
- 範圍 5:`_cl_ok_forward_re` 在 path-clean 之後、`REPO_ROOT` 之前定義,內容為原樣的 `提醒|受波及合約測試|表態閘|安全證據`,放行轉印處改用它。tag 路徑那道未動。
- 範圍 6:
  - 手冊 06:`choice-points` 那列有沒看提醒,`test-guard --json` 那列有 `unseen`。
  - `skills/lumos-code-loop/SKILL.md` 的選擇點那句有「沒看提醒」。
  - `_TG_LIMITS` 第一條有「沒比過」。
  - lands_in 四篇(pitfalls-code-loop、test-guard、規格閘、bound-tests-gate)各補一行 WHY。

〈不做〉
- 不擋推送:所有 rc 都沒變。
- 不在 `_choice_push_round` 另印:diff 未動它。
- 不動回合結束寫法檢查:未動。
- 不動 `.lumos/lint.json` 宣告。
- 不補認 C# 單數測試命名:沿用 `_choice_is_test`,未另加規則。
- 不改掛鉤關鍵字:只抽變數。
- 宣告讀工作目錄的 config:是,`_unseen_decl_cfg` 讀 `Path(rr)/.lumos/config.json`。

驗收條款
- S1:`t_honest_choice_points_names_unseen_cs` 涵蓋 .cs 提醒、`.kt` 加 `.cs` 在 ast-grep 缺席時先印提醒再回 rc 3、git 讀不到、只改 `.kt` 不唸。
- S2:`t_honest_test_guard_names_unseen_cs` 涵蓋文字與 `--json`、中文空白原樣、控制字元跳脫、換 `_TG_SRC_EXTS` 後不唸。
- S3:`t_honest_code_loop_ok_names_unseen` 涵蓋無 lint.json、pitfalls 失敗早退、純改名加刪二進位、丟例外且帳不多一筆、截止時間已過且 git 呼叫 0 次。
- S4:`t_honest_prepush_filter_passes_unchecked` 從掛鉤檔讀樣式,涵蓋提醒行、30 字類名算不出來那行、not-checked 與 env-unavailable(含自動放行段)、新加兩種行不超過 100 字。
- S5:`t_honest_unseen_needs_declaration` 涵蓋六種不成立情況、空 platforms 加 csharp-xunit 照唸、root 不存在不多印 ⚠(且之後照印)、kotlin-junit 加 maestro 改 `.yaml` 不唸、工具副本不算與手改的工具檔照算。
- S6:手動 grep 三項皆已滿足(`unseen` 1 筆、`沒看提醒` 與 `沒比過` 都在 diff 內)。

預期值表(17 列)
- 有測試涵蓋:S1 三列(`t_honest_choice_points_names_unseen_cs`)、S2 兩列(`t_honest_test_guard_names_unseen_cs`)、S3 五列(`t_honest_code_loop_ok_names_unseen`)、S4 兩列(`t_honest_prepush_filter_passes_unchecked`)、S5 四列(`t_honest_unseen_needs_declaration`)。
- 沒涵蓋:S6 一列,spec 本來就指定走手動 grep。

縮水+未實作共 0 條
