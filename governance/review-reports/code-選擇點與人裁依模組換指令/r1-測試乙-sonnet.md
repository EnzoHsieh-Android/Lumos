severity: clean

這一包(S1、S3、S5、S8、S9、S12 的五支測試)沒有找到值得標記的洞。我讀完整份 diff,對照預期值表逐列比過,又在複本上改壞主程式 9 次。每次改壞,守這個行為的斷言都紅了,沒有「改壞了仍然全綠」的情況。

我沒有交任何 finding:每一條疑慮要嘛被改壞實驗推翻,要嘛講不出具體的「怎麼改壞而測試照綠」。

## 改壞實驗

複本放在我的臨時目錄,scripts/lumos 與 scripts/test_lumos.py 是複本,其餘 scripts 檔以符號連結指向 repo。複本不改 repo。未改壞的複本與 repo 本體的基準都是 `t_choice_kill_module_cmd` 78 條全過。

| # | 改壞的內容(只改複本的 scripts/lumos) | 跑的測試 | 結果 |
|---|---|---|---|
| 1 | `cov_judge` 開頭「被表拒絕的列不走依覆蓋判存活」那一道恆不成立,讓 `reach_done` 與 `_resolve` 兩處都走捷徑 | t_choice_kill_module_cmd | 紅:S3 第 9、10 列共 4 條(出現 `via: cov` 的存活事件、判定不是 no_result)。另有 3 條同時紅,是我的複本缺 skills/ 造成的環境噪音,補連結後基準 78 條全過,這 3 條不計 |
| 2 | `_KillTrees.use` 沿用樹的條件拿掉乾淨檢查(`_dirty_non_bookkeeping(...) == []`) | t_guard_kill_shared_tree | 紅 8 條(S12 第 604、605 列:樹髒了或回 None 仍沿用) |
| 3 | `_KillTrees.use` 沿用樹的條件拿掉起點提交相同 | t_guard_kill_shared_tree | 紅 3 條(S12 第 606 列) |
| 4 | `cmd_guard_kill` 拿掉 `trees.close_done(...)`,沒用到樹的最後一組不再收前面的樹 | t_guard_kill_shared_tree | 紅 1 條(S12 第 609 列「android2 開樹那刻 android 的樹已收掉」) |
| 5 | `_situation_rule_kill_say` 對 Android 任務檢查改傳 `module=None`(`_situation_rule_android_cmd_problem` 改看平台指令) | t_situation_rule_module_cmd | 紅 6 條(S5 第 585 列兩條路都紅) |
| 6 | 把 `_situation_rule_test_entry` 回傳改成一律回平台資料 | t_situation_rule_module_cmd | 36 條全綠。這是等價改壞:模組另由 `module=` 參數單獨傳進檢查,回傳的平台資料只用來取 `run_cmd` 與平台根,同一個平台下兩者相同。不是測試洞 |
| 7 | `_KillHooks.flush` 的逐列回呼 `module` 改從結果列取,不取當前那一組的標記 | t_choice_kill_module_cmd | 紅 12 條(S1 第 1、4 列與感染觀測、單純 test 組、S3 第 5 列對照都連帶紅) |
| 8 | `_choice_gkeys` 的 `{method}` 檢查改看平台的 `run_cmd`,不看模組那條 | t_choice_kill_module_cmd | 紅 3 條(S3 第 2 列的逐字訊息與沒跑帳、S3 反向對照) |
| 9 | `_choice_gkeys` 取設定改成 `load_platforms(_vault_repo_root(env))`(不同源) | t_choice_kill_module_cmd | 紅 1 條(S3 第 7 列) |
| 10 | `cmd_guard_kill` 未提交警告的 `untracked=True` 改 False | t_guard_kill_dirty_gov_only | 紅 3 條(S9 沒被追蹤的檔仍要警告、S9 替身呼叫帶 `untracked=True`) |
| 11 | `_module_cmd_items` 的索引不完整分支恆不成立,退回平台指令 | t_module_cmd_index_gaps | 紅 3 條(S8 第 592 列與合約測試閘判證不出) |

## 對照預期值表與前置條件

- **逐列有造到輸入、斷言不比表寬鬆**:
  - S1 的 6 列、S3 的 11 列、S5 的 7 列、S8、S9、S12 都有。
  - 該被拒的測試真的進到被拒那條路,例如 S3 第 9 列先斷言覆蓋分類是 `none`。
  - 該分兩組的真的分兩組,例如 S12 用探針記樹的開收順序與當下的 `git worktree list`。
  - 訊息的「以某句開頭」、「以某句結尾」、逐字比對,用的都是 startswith、endswith 或整句相等,沒有放寬成「含某詞」。
- **前置斷言**:大多數場景先確認情境成立,再斷言結果。
  - S1 先確認假腳本被叫到。
  - S3 先確認覆蓋分類是 `none`。
  - S8 先確認資料夾真的列不出來、指名讀得到。
  - S9 先確認簿記清單裡有那些固定件。
  - S12 先確認假腳本收到三種標籤。
  - 所以主程式整段沒跑到時不會照綠。
- **預期值不從被測函式算**:`H` 用 sha256 自己算(`_mcc_h`)。唯一呼叫被測函式 `_choice_sha` 的 `_mcx_H`,另有一條「固定件對照」跟自算值比。
- **作者自己承認的出入站得住**:
  - S1、S3、S5 與 S12 這一包沒有用到「每行被不同批測試守」那種造不出的輸入。
  - 第 585 列取「第一個 `擋下:` 開頭的行」,理由是測試執行器會先印型錄來源那一行,站得住;S3 第 552 列用同一寬鬆寫法,影響同樣很小。
  - 第 595 列相對平台根只有單平台寫法造得出來,程式載入時多平台會轉成絕對路徑,站得住。

## 其他

- 〈實作紀錄〉自承「組末收樹那處拿掉沒有測試紅」。我證實了這是冗餘:實驗 4 把下一組開頭的 `close_done` 拿掉,第 609 列就紅;收樹另外還有 `finally` 全收兜底,所以組末那一處的效果被前者與後者蓋住。這是主程式的冗餘寫法,不是測試缺口。
- 清理:我的臨時目錄 `/tmp/lumos-seat-work/code-選擇點與人裁依模組換指令/測試乙-sonnet` 已依指定的字面指令刪除。

共 0 條,blocking 0 條,最高等級 clean
