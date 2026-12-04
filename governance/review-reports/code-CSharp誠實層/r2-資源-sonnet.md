severity: minor

**1. 工具副本狀態的 git 呼叫不受 20 秒截止時間約束**
severity: minor
blocking: 否
引句:「"vend": _vendored_skip(rr, rng, paths=paths), "layout": _nodehome_layout(sorted(set(tree) | set(paths)))}」
佐證 file: `scripts/lumos:37570`(`_vendored_state` 對 `_VENDORED_ALL` 共 34 支各跑一次 `_lens_git(... "show" ...)`,預設單次上限 20 秒,不看 `deadline`)
具體失敗場景:消費專案的改動清單含任一工具檔名(例如 `scripts/lumos`)。`_vendored_has_names` 為真,於是對範圍起點與終點各跑 34 次 `git show`,外加兩次 `_json_at_ref`。這段在 `_nodehome_list` 之後、不查剩餘預算。我用 git 包裝腳本讓每次 `show` 慢 0.5 秒,在 `/tmp` 臨時 repo 上重現。
- 修後版本:`_unseen_files` 單次呼叫耗時 37.3 秒,結果是正常的 `.cs` 清單,沒有回「逾時」,等於預算被超過 17 秒仍照放行。
- 修前版本:兩格(選擇點、作弊比對)共 75.5 秒。
- 若 `show` 真的卡住,每次最多等 20 秒,上限約 68 乘 20 秒,遠超 20 秒。
- 這步只影響提醒行的出現時間,不影響 rc,所以不標 major。
歸因:有證據的原有漏查(修前版本 `_unseen_files` 已在每格呼叫 `_vendored_skip` 且不帶截止時間;修補只把它從三次降到一次,上限沒變)

**三問回答**
1. **子程序殘留:** 沒發現新的殘留。
   - `_sc_numstat`、`_nodehome_git`、`_lens_git` 都用 `subprocess.run(timeout=)`,逾時由 `run` 負責殺掉並回收。
   - 我的 `git` 包裝腳本是 bash,逾時殺掉 bash 後留下孤兒 `sleep`,那是我自己的實驗造成的,不是被審程式的問題。
   - `_diff_range_ends` 在三點範圍會跑 `merge-base`,上限 8 秒,不看剩餘預算,影響很小。
2. **時間預算:**
   - 預算傳遞:`_sc_numstat` 用 `deadline - now`,`_nodehome_list` 用 `left`(進門前先檢查 ≤0),逾時後再判一次,所以逾時與「git 讀不到」分得開。
   - 第一格逾時時另兩格不再叫 git:已讀碼確認,`memo["prep"]` 連錯誤也存,後兩格直接取同一個 error。
   - 例外:工具副本那段(見 finding 1)不受預算約束。
3. **記憶體與二次方工作:** 沒發現問題。
   - 終點樹 50 萬路徑:`_nodehome_layout` 加 `sorted` 約 0.76 秒;5 萬筆 `_choice_is_test` 約 0.17 秒。
   - 改動 5 萬支檔:文字輸出逐行只列 20 支,`_kill_esc` 只對那 20 支跑。`--json` 照列全部,是設計如此。
   - 材料各算一次,沒有二次方成長。

**已驗與未驗**
- 已驗:memo 讓三格材料只算一次(測試以 `preps == [1]` 釘住),上限 20 支與「另 N 支」的行為,以及 `kg.on_ok = None` 的早退路徑。
- 未驗:
  - 測試沒有單獨釘住「第一格出錯時 memo 仍保存錯誤」。若改成只在成功時才存,測試仍綠。後果是 git 讀不到時多叫 2 次 git,逾時時因截止時間已過而不叫 git,所以我沒有標成 finding。
  - 固定席圖譜:`lens-r2.txt` 列出的席位對應檔是 `scripts/lumos`、`scripts/hooks/pre-push`、`scripts/test_lumos.py`。我只就資源面判斷,這輪沒改 `pre-push`,沒有發現會連帶影響這些合約(bound-tests-gate、guard-kill 等)的行為;細部的合約綁定測試沒有逐條重跑。
  - 「這次新增的殘留」那題:檔尾沒有該題,我沒有可答的內容。
- 實驗臨時目錄已用字面指令刪除。

總結:最高 minor,共 1 條,blocking 0 條
