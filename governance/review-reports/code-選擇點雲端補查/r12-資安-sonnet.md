severity: clean

沒有可利用的洞。上一輪兩條重大問題在函式層級的修前、修後對照中都收掉了,這次修補沒看到新增的越界、注入或一步繞過。完整 `choice-ci` 端到端與流程步驟我沒有實跑,那部分未判定。

## 上一輪重大問題與正常路徑(修前 f8b88eead 對修後 5d3639d4c)

做法:`python3.14` 用 `SourceFileLoader` 各載入兩版 `scripts/lumos`,跑在我臨時目錄的小 git 專案上(遠端追蹤分支只有 `master/1.x`)。補查情境設 `_GIT_STRICT=[{}]`,修後另叫 `_git_strict_watch()`。失敗情境是換掉 `subprocess.run`,讓指定的 git 回 128。

| 案例 | 修前 | 修後 |
|---|---|---|
| 計劃日期,git 正常(自寫 2026-11-01,實際 12-20 提交) | `['2026-12-20']` | `['2026-12-20']` |
| 同上,`log --diff-filter=AR` 一直失敗(修前 `_plan_effective_day`,修後 `_choice_plan_days`) | `['2026-11-01']`,退回自寫日期(漏擋) | `_ChoiceGitLost` |
| 只有 `master/1.x`,用 `rev-parse -q` 問 `master` | `_ChoiceGitLost`(誤擋) | 離開碼 1 |
| 分支真的存在但讀不到 | `_ChoiceGitLost` | `_ChoiceGitLost` |
| `_lens_git_dl` 時限已過(補查) | `None` | `_ChoiceGitLate` |
| 補查中直接叫 `subprocess.run(["git",…])` | 照跑,回 0 | `_ChoiceGitUnwired` |
| 補查中經保護層的 `diff`、批次讀檔、三點範圍 | 正常 | 結果相同 |
| 本機情境(`_GIT_STRICT` 空):直接叫 git、時限已過 | 0、`None` | 0、`None` |

用考題裡的 `_ckg_reach`、`_ckg_spawns` 掃兩版,「走得到而且自己開子程序」的函式,修前 13 支、修後 8 支。少掉的是 `_diff_range_ends`、`_sc_numstat`、`_plan_first_days`、`_plan_head`、`_kt_sit_spec_names_calc`。

## 七點,用攻擊者的眼光(以下除表中案例外都是讀碼)

1. **沒走保護就擋**
   - 稽核掛鉤只在 `_GIT_STRICT` 非空時作用,兩處 `finally` 都會清掉,不影響同一程序的其他部分。
   - 三個新例外都繼承 `BaseException`。走得到的函式裡,接 `BaseException` 的只有 `_lint_wait`,它會原樣再丟。掃描沒看到 `finally` 裡提早 `return`、`break`、`continue`,也沒看到 `suppress`。
   - `ls-remote` 放行只用在 `_ss_ask_mains`,問不到時排除的提交變少,方向是多查。
2. **靜態考題**
   - 它只看直接開子程序的寫法。執行時掛鉤只看 `subprocess.Popen` 且第一個字是 git。
   - 透過 shell 字串叫 git 時掛鉤看不到。現在走得到的名單裡,我沒找到這種 git 呼叫。
3. **時限**
   - `_choice_test_blobs`、`_choice_ref_layer`、`_choice_push_entries`、`_sc_numstat`、找守的測試那幾段,時限用完後都是丟例外或擋下。
   - `_json_at_ref` 仍會安靜回 `None`。接在後面的 `cat-file` 會丟 `_ChoiceGitLate`;讀安裝紀錄那一處回 `None` 則是多掃。
   - 附帶一句,非資安、不列發現:`_nodehome_cat_sizes(timeout=-1)` 在兩版都回 `_ChoiceGitLost`「跑不起來或逾時」。照樣擋,只是時限用完會被講成讀取失敗。
4. **計劃日期**
   - 淺複製在 `_choice_ci_push_range` 開頭就擋,所以 `_choice_plan_days` 寫死 `shallow=False` 不構成放寬。
   - git 失敗會擋。只在合併提交裡加進來的查不到日期,照新計劃查,照常處置行就能出去。
   - (這一段刪節過:講的是一個還沒修的缺口怎麼發生,原文暫存本機,指紋見 r12-原文指紋.md。Oreo 代裁,待主人複核。)
5. **名字相近**:改成整行完全相符,結果見上表。
6. **訊息**:新增的兩處輸出(git 參數、計劃路徑)都過 `_kill_esc`。
7. **布局考題**:不屬資安面,沒有判。

## 三類逐項

- ① 提示注入:已看,無。
- ② 讀寫與執行越界:已看,無。
  - 這次修補沒有新增寫檔、下載或 shell 插值。
  - 流程步驟沒有被這次修補改到。
  - 測試檔我只用關鍵字掃過並抽看命令拼接處,看到的網址與信箱是 `example.invalid`、`example.com`,沒看到像真的憑證。
- ③ 一步繞過:已看,這次修補沒有新增。
- 併發類檢核題:範圍外,誤報。
- infra(`/tmp`、pid、路徑):這次修補沒有碰。

## 固定席與證據包

- `lumos-cli-lifecycle`(re-inject 不動區塊外內容)、`guard-kill`(離開碼順序、JSON 純度)、`lumos-cli-read`(搜尋濾掉作廢節點)、`bound-tests-gate`:這次修補沒碰這些路徑,不影響。
- `pitfalls-code-loop`、`專案檢查總表`、`測試執行器`:修補只改 git 包裝、例外與考題,沒改分級、總表登記或執行器,不影響。
- `測試假綠形態`:抽看的新考題有「S3 前提」斷言,先證明現場成立。沒有實跑改壞,殺傷力未判定。
- 只列名的節點:沒有逐篇開,不下判斷。
- 新增殘留:沒有新增。修補差異只改計劃、規格閘筆記、主程式與考題,沒有殘留索引或問答列。
- 證據包 0 筆,沒有逐條可答。它的秘密掃描狀態是 partial,有 1 支檔太大或讀不到、沒掃。

## 範圍與限制

- `r12-snapshot.patch` 我逐段讀了主程式、`action.yml`、`ci.yml`、流程範本與 `new_project.py` 的部分。帳本、錨點、說明文件與大部分測試檔沒有逐行讀。
- 沒跑任何 `-k` 或整套測試。
- repo 沒改。我的臨時目錄已刪。

最高等級:clean
