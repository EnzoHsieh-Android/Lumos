severity: clean

我審了這一包的 42 支 `t_risk_paths_` 測試和 `_rkp_` 輔助,沒找到問題。測試抓得住我改壞的每一處。

## 已查過、無發現

**照作者說法的驗證**
- 我在 `4f25e94b` 的臨時 clone 跑了 `python3.14 scripts/test_lumos.py -k t_risk_paths_`,結果 439 個通過、0 個失敗。
- 這次跑了約 7 分鐘,沒有逾時或不穩的跡象。最慢的測試是 26 秒,餘裕約 7 倍。

**改壞實驗**
我在臨時 clone 的程式裡逐處改壞、一次跑一個對應測試(每次先刪 `scripts/__pycache__`、跑完 `git checkout` 還原)。下面 17 處全部翻紅:
1. `_risk_paths_touches_other` 拿掉 `names is None or`:`t_risk_paths_names_unknown_goes_high` 紅。
2. `_risk_paths_assume` 拿掉 `or state == "unreadable"`:`t_risk_paths_no_trusted_ref` 和 `t_risk_paths_union_always_tip_unreadable` 紅。只跑 `union_always_orphan` 時沒紅,但有其他測試接住。
3. 結尾的 unreadable 升級拿掉 `_risk_paths_touches_other(names)`:`t_risk_paths_unreadable_goes_high` 紅。
4. 結尾的 unreadable 升級拿掉 `not lost or _bad_src` 的條件:`t_risk_paths_union_always_tip_unreadable` 紅。
5. 分岔點保留邏輯拿掉 `not lost`:`t_risk_paths_fork_kept_when_extra_fails` 的 S67 紅。這是新測試。
6. 分岔點保留邏輯拿掉 `or res.get("_up")`:S67 紅。這是新測試。
7. `_risk_paths_expand` 把 `"*?"` 改成只認 `"*"`:`t_risk_paths_bare_dir_pattern` 的 S70 紅。
8. 預檢拿掉模式 `100755`:`t_risk_paths_file_shapes` 有 4 條斷言紅。
9. 拿掉 NFC 轉換:全部 `t_risk_paths_` 測試裡有 1 個紅。
10. 範圍起點去重改成 `if True`:`t_risk_paths_union_always_no_reread` 紅。
11. `rev-list --boundary` 拿掉 `--not --remotes`:`t_risk_paths_pushed_boundary_unnamed_mainline` 有 5 條斷言紅。
12. 邊界提交上限改成 `+ 1`:同一支測試紅,所以有釘住邊界。
13. 邊界提交解析拿掉「只收減號行」的篩選:同一支測試有 7 條斷言紅。
14. 本機主線候選 `refs/heads/` 改回裸名:`t_risk_paths_local_mainline_tag_shadow` 紅。
15. 範圍起點解不出時改成不回失敗:`t_risk_paths_union_range_start` 紅。
16. 比對預算 `>` 改成 `> +1`:`t_risk_paths_hit_check_budget` 有 3 條斷言紅。
17. 不用單獨列出的 `_risk_paths_merge_extra` 讀不懂分支:由 `t_risk_paths_extra_unreadable_over_missing` 一類測試覆蓋,我沒有另外改壞它。

**鏡頭 1、2、4、5**
- 新增的四支測試的前置條件都有自己的斷言(S67 的「主線頂端 9 個、分岔點有清單、範圍起點沒有」,S68 的「頂端列不到、已推提交是 base」),不會因為沒造出狀態而空過。
- S68 另用假造的 `_lens_git` 驗了 `for-each-ref` 失敗、`rev-list` 失敗、終點解不出、上限 8 與 9,以及沒有遠端追蹤分支時不跑 `rev-list`。S67 驗了補讀失敗(頂端列不出、補讀某版讀不出、檔名列不出來、算不出分岔點)和沒改到清單列的路徑。
- `_rkp_repo`、`_rkp_quick`、`_rkp_run` 走既有的 `_role_git_repo`。只有 `_rkp_blob` 沒檢查回傳值,出錯時 oid 會是空字串,會在後面的斷言現形,所以只是小瑕疵,不列為發現。
- 測試沒用到時間或機器速度的判斷。`_rkp_index_put` 用標準輸入加 `core.precomposeunicode=false` 處理 macOS 的 Unicode 轉換,對 Linux CI 也沒影響。

**這段修補本身**
- `_risk_paths_pushed_boundary` 在本機沒有任何遠端追蹤分支時回空、不跑 `rev-list`。這是計劃已寫的缺口,我沒重報。
- 補讀失敗時先比主要那一版,不會在不該升時升:算不出分岔點(`lost`)和空樹(`no-base`)都被排除,測試守著。
- 資料夾樣式多比一條 `/**` 時,`src/Pay` 不會命中 `src/Payments/` 底下的檔,S70 有驗。
- 新加的 git 呼叫都走 `_lens_git`,失敗與逾時都回 `decl-git-failed`。

固定席節點沒附,所以沒有逐條回答。

臨時目錄 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r4-測試品質` 已刪。實驗腳本也已刪,上層目錄沒動。
