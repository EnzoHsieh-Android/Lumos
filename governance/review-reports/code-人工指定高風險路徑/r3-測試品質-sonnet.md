severity: major

## t1 有分岔點時,主線頂端超過 8 個(或補讀 git 失敗),可信的分岔點清單被整份丟掉,測試沒有任何一組走到這條路
severity: major
blocking: 是 該升 high 的改動(改到分岔點那版清單列的付款檔)判成 standard,而且沒有任何測試守這條路
引句:「主線頂端列不出來(超過上限、列的時候 git 失敗)或那一版 git 讀不出:照原本的退路」

這是修補造成的。`_risk_paths_result` 裡 `paths = None if err else _risk_paths_merge_extra(...)`。只要 `_risk_paths_extra_refs` 回 err,不管有沒有分岔點,已經讀到的主要那一版清單都會被丟掉,改走 `_risk_paths_fallback`。這個退路只讀範圍終點那一版,那是被審分支自己的、不可信的版本。

- 造出來的情況:
  - 主線的 base 提交有 `{"paths":["src/Payments/**"]}`。
  - 另外有 9 個不同的遠端追蹤主線頂端(`refs/remotes/rN/main`)。
  - 分支 `feat` 第一次推時刪掉清單,第二次推只改 `src/Payments/P.cs`。
  - 範圍是 `origin/feat..HEAD`。分岔點那版有清單,所以不是 lost 路徑。
- 指令:`python3.14 <clone>/scripts/lumos pitfalls --diff origin/feat..HEAD --no-lint --json --repo .`
- 9 個頂端的輸出是 `standard 有程式檔改動、沒命中風險型樣`,`risk_paths` 為 `state: missing, ref: HEAD, hits: []`。
- 把其中一個遠端頂端拿掉變 8 個:輸出變成 `high 改到專案宣告的敏感路徑(src/Payments/P.cs;清單讀的是跟主線分岔點 264daa1fea9f 那一版)`。
- 「補讀某個頂端時 git 失敗」走同一行程式,也會丟掉主要那一版。這是作者要補的「兩次分開推」洞的另一種寫法,只是要多一個觸發條件。
- 測試缺口:`t_risk_paths_union_mainline_tips`(S53)與 `t_risk_paths_union_always_orphan_second_push`(S56)的「超過上限、列主線候選失敗、讀頂端失敗」各組,全部只造孤兒或空樹(`lost` 或 `no-base`)的情境。
  - 計劃預期值表 S53、S56 的文字也只寫算不出分岔點的情況。
  - 沒有任何一組驗「有分岔點、主要那版有清單、補讀失敗時仍照主要那版的清單比」。
- 建議:這條路退到「主要那一版的清單照比,補讀失敗只代表少併」,並補一組有分岔點的測試。

- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81775`(`paths = None if err else _risk_paths_merge_extra(...)` 與後面的 `_risk_paths_fallback` 呼叫)
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/governance/review-reports/code-人工指定高風險路徑/r3-pack-tests.patch:1531`(只有孤兒與空樹的各組)

## 已查過、無發現

**改壞實驗**:我在臨時 clone(commit 4e98e4b)逐一改壞程式,每次先刪 `scripts/__pycache__`,只跑對應的單一測試(`python3.14 scripts/test_lumos.py -k <測試名>`)。下表之外沒有別的改壞。

| 改壞處 | 測試 | 結果 |
|---|---|---|
| `_risk_paths_assume` 拿掉 `state == "unreadable"` | `t_risk_paths_no_trusted_ref` | 紅 |
| `_risk_paths_touches_other` 的 `names is None or` 改成 `is not None and` | `t_risk_paths_names_unknown_goes_high` | 紅 |
| `_risk_paths_merge_extra` 補讀版讀不懂不記 | `t_risk_paths_extra_unreadable_over_missing` | 紅 |
| 退路讀工作目錄那支拿掉(`got[1]=="git-failed"` 那一段) | `t_risk_paths_no_trusted_ref` | 紅 |
| `_RISK_PATHS_NO_FORK` 拿掉 `shallow` | `t_risk_paths_union_always_shallow_and_git_failed` | 紅 |
| 命中清單套簿記豁免 | `t_risk_paths_bookkeeping_listed_hits` | 紅 |
| 簿記豁免放寬成整個 `governance/` | `t_risk_paths_unreadable_goes_high` | 紅 |
| `_risk_paths_result` 的 `(not lost or res.get("_bad_src"))` 改成 `(not lost)` | `t_risk_paths_union_always_tip_unreadable` | 紅 |
| `_risk_paths_worktree_json` 拿掉 `_repo_path_unsafe` | `t_risk_paths_worktree_parent_symlink` | 紅 |
| `_diff_changed_names` 拿掉 `--no-renames` | `t_risk_paths_delete_and_rename_count` | 紅 |
| 只在沒有 why 時才併主線頂端 | `t_risk_paths_union_always_stale_main_two_pushes` | 紅 |
| `_risk_paths_match` 的 `names is None` 不升 | `t_risk_paths_names_unknown_goes_high` | 紅 |
| 預檢改成遞迴列樹 | `t_risk_paths_precheck_not_recursive` | 紅 |
| 範圍起點補讀拿掉 | `t_risk_paths_union_range_start` | 紅 |
| 主線頂端只取第一個 | `t_risk_paths_union_mainline_tips` | 紅 |

- **一支沒紅,但別的測試有抓到**:`_risk_paths_touches_other` 改成 `names is not None and`,跑 `t_risk_paths_list_change_any_route` 沒紅。同一處改壞在 `names_unknown_goes_high` 已紅,所以不算漏。
- **一組沒紅,但別的測試有抓到**:把 `.md` 加進簿記豁免,跑 `t_risk_paths_union_always_tip_unreadable` 沒紅。同一處改壞在 `t_risk_paths_unreadable_goes_high`(S27 多改 `governance/review-reports.md`)已紅,所以不算漏。
- **測試輔助**:
  - `_rkp_index_put` 的回傳值都被呼叫端用 `check` 驗過。
  - `_rkp_blob` 的內容用在 `check` 的相等比對裡,出錯會讓比對失敗。
  - `_rkp_cli` 沒有檢查 returncode,但後續斷言都看 JSON 的 tier,CLI 失敗會讓斷言紅,不會空過。
- **穩定性**:
  - 單支測試在負載很重的機器上約 8 到 30 秒,離 180 秒上限有 6 倍以上餘裕。
  - Unicode 的合成與分解形式用 `core.precomposeunicode=false` 和標準輸入寫索引,避開了 macOS 與 Linux 的差異。
- **圖譜固定席節點**:這次沒附,不適用。

我沒有跑 `t_risk_paths_` 全部 38 支的完整一輪。基準那一輪被我中途停掉,因為機器上同時有別的席在跑測試,速度太慢。上面都是單支結果。臨時目錄與我留下的 `gctl-run-*` 暫存現場都已用字面路徑刪掉。
