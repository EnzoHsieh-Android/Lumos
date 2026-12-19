severity: clean

我沒找到問題。我共改壞 14 處,每一處都有測試翻紅。基準線 `python3.14 scripts/test_lumos.py -k t_risk_path` 是 458 通過、0 失敗。

## 已查過、無發現

**改壞實驗**(每次改壞前刪 `scripts/__pycache__`、改完還原,臨時目錄裡的 git 狀態乾淨):

- 我先用 `-k t_risk_paths_` 加各測試名的子字串逐一跑。其中 `unreadable_up_lost`、`failed_flag`、`partial_trusted_merged` 在這樣的子集下沒紅,所以再用 `-k t_risk_path` 整組重跑。這三處在整組下都翻紅,代表其他測試守住了它們。
- 子集下就翻紅的 11 處:
  - `_risk_paths_partial` 拿掉 `_up` 那一邊(`t_risk_paths_fork_kept_when_extra_fails` 紅)。
  - `_risk_paths_partial` 比對的樣式改成只用補讀那幾版(`t_risk_paths_fork_kept_when_extra_fails` 紅)。
  - `_risk_paths_partial` 加上 `names is not None` 的條件(`t_risk_paths_fork_kept_when_extra_fails` 紅)。
  - `_risk_path_expand` 讓有星號、問號的樣式不補 `/**`(`t_risk_paths_bare_dir_pattern` 紅)。
  - `_risk_paths_extra_refs` 的第一個失敗原因改成取最後一個(`t_risk_paths_extra_category_fail_keeps_others` 紅)。
  - `_risk_paths_merge_extra` 不升級 `state`(`t_risk_paths_union_*` 紅)。
  - 補讀失敗時超過上限也把 `why` 設成 `git-failed`(`t_risk_paths_union_*` 紅)。
  - `_risk_paths_remote_tips` 拿掉物件編號去重、拿掉 `cat-file` 的回傳碼檢查、拿掉 8 份上限、把遠端分支頂端那一類換成空清單(`t_risk_paths_remote_tips_unnamed` 都紅)。
- 整組下才翻紅的 3 處:
  - 算不出分岔點時,補讀版本讀不懂不升(`unreadable_up_lost`)。
  - `err` 不再吃「某一版 git 讀不出」(`failed_flag`)。
  - 補讀失敗時改拿 `merged` 比,把被審分支自己的清單也算進去(`partial_trusted_merged`)。

**逐項檢查,都成立:**

- **計劃預期值**:新測試的斷言預期值是人工寫的字面值,不是從實作抄的。
  - 條款句、命中檔、`ref` 是分岔點、`why` 是空或 `no-base`。
  - 一份和八份的上限邊界。
  - 補讀失敗時分岔點那版清單照比。
- **前置條件**:新測試都先用 `check("… 前置: …")` 確認狀態真的造出來,沒有因 git 指令被吞而空過。
  - `t_risk_paths_remote_tips_unnamed` 先確認主線頂端列不到、遠端已有的提交只有分岔點、分岔點沒有清單。
  - `t_risk_paths_extra_category_fail_keeps_others` 先確認合併前 high、合併後遠端已有的提交超過上限。
  - `t_risk_paths_fork_kept_when_extra_fails` 先確認主線頂端有 9 個、分岔點有清單、範圍起點沒有。
- **`_risk_paths_remote_tips` 的實作**:
  - 輸入是 `<提交>:<清單路徑>`,不存在時 git 回 `<輸入> missing`,不符合 `_LENS_SHA_RE` 的整串比對,所以不會被誤列。
  - `for-each-ref` 與 `cat-file` 都有回傳碼與 `None`(逾時)的處理,而且都有測試。
- **抽出的兩支小函式**:`_risk_paths_unreadable_up` 與 `_risk_paths_partial` 跟 `_risk_paths_result` 裡原本的寫法等價。我對照過每個分支,上面的改壞實驗也都有紅。
- **穩定性**:新測試不依賴時間、機器速度、本機 git 設定或工具。
  - `t_risk_paths_remote_tips_unnamed` 的「清單一樣的兩條取一條」用 `in (listed, same)` 比,不依賴 `for-each-ref` 的排序。
  - 路徑都是純 ASCII 與固定大小寫,我沒看出 macOS 與 Linux 的差別。
- **測試輔助**:新測試用的 `_rkp_*` 沒有把失敗吞掉。失敗的 git 是用 `SimpleNamespace(returncode=128)` 明確注入,預期值也明確寫出 `([], "decl-git-failed")`。

**固定席節點的逐條回答**:這次沒附,不適用。

臨時目錄 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r5-測試品質` 已刪。我另外放了改壞腳本 `mut.py`,它在上一層 `/tmp/lumos-seat-work/code-人工指定高風險路徑/`,所以沒被刪掉。
