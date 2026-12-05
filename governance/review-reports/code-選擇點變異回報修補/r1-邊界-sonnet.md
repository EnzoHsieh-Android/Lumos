severity: clean

整份程式包(規則包 `check.py`、`scripts/lumos`、`scripts/test_lumos.py`、型錄、四篇 Issue、三篇 Systems 筆記)逐 hunk 讀完。這個鏡頭找不到會出錯的行為,沒有 finding。

**鎖檔**:`/Users/enzo/.cache/lumos/dispatch-lens/b39e495aac28c371a163d2842ff7679dca3e21f21b1437d47aba2133801969ac.json.warming` 不存在,所以沒有鎖要處理。

**指定要看的邊界,實際走過的結果**
- **choice-layer 模式互斥**:在頭版本直接呼叫 `_choice_layer_mode_conflict`,走了 12 組選項組合。
  - 單給 `--part`、`--withdraw` 加 `--reason`、`--list` 或 `--reason` 單獨出現,都回 None,交給原本的用法提示。
  - 結果檔加 `--part`、`--template`、`--withdraw`、`--diff`、`--redo`,都 rc 2 並點名。
  - 撤回加 `--part`、出材料加 `--list` 也都被擋。
  - `--part 0`、`--withdraw ""`、`--reason ""` 在呼叫端用 `is not None` 判給了沒有,走法一致。
  - argparse 的 `--redo` 預設是 None,不會被誤算成「給了」。
- **逾時秒數**:
  - 下限帶小數(4.2)會進位成 5,測試守住。
  - `LUMOS_KILL_TIMEOUT_FLOOR` 設 `nan`,`max(b*5, nan)` 會留住前一個值,不丟例外。
  - 設 `inf` 不會逾時。
  - 設 0 或負數時,`ceil` 至少是 1。
  - 基準耗時剛好是 0 這種情形實際不會出現。
- **Gradle 提示**:`_choice_timeout_gradle` 的輸入走過下面幾種,結果合理:
  - 帶 `{method}`、`cd app && ./gradlew …`、`sh -c`、環境變數前綴、`|| true`、`gradle test` 都判成 Gradle。
  - 空字串、非字串、平台不在設定、設定不是 dict、平台是 None 都回 False,不丟例外。
  - `bash ./gradlew test` 判成 False,只是少印提示,不是錯誤行為。
- **C-1 到 C-4 邊界互換**:
  - 對映是對的:C-1 的 `>` 換 `>=`,C-2 的 `<` 換 `<=`,C-3 的 `>=` 換 `>`,C-4 的 `<=` 換 `<`。
  - `_choice_pick_iter` 只有一個呼叫端 `_choice_file_points`,且已帶 `first`,不會出現兩處挑法不一致。
  - `_choice_identity` 沒有副作用,多叫一次沒事。
  - 舊版 `check.py` 的複本沒有 `first`,`tables.get("first")` 是 None,等於舊挑法。
- **`_choice_kill_judge` 回傳值多一格**:呼叫端只有 `finish` 一處,測試裡都是用索引取值,不受影響。
- **「存活:跑了 N 支」**:N 等於 `len(p["order"]) - len(aborted)`,而 `aborted` 是 `order` 的子集。存活判定要求所有沒拿掉的測試都有存活列,所以 N 不會是 0。
- **舊字串**:`沒有測試守著這個選擇` 在程式、型錄、skills 裡都沒有殘留的比對,只剩 Issue 與計劃的敘述。
- **冒號統計鍵**:`reason` 用 ASCII 冒號,`split(":")[0][:40]` 取到的是 `壞版測試跑超過時限`,鍵不會因秒數拆開。

**測試抓錯能力,實際改壞兩次**
- 拿掉 `_choice_pick_iter` 裡的唯一性檢查(`pe and _choice_identity(...) is not None` 改成 `pe`),`t_choice_pick_ror_boundary_first` 紅在「邊界候選帶不出唯一」那條。
- 把 `math.ceil(m_timeout)` 換成 `int(m_timeout)`,`t_guard_kill_timeout_detail_secs` 紅在「下限 4.2 秒」那條。
- 兩次改壞都在我自己的副本上做,改完已還原。

**`t_kill_log_fail_excerpt` 四格結果**

| 副本 | `TMPDIR=/tmp/lumos-seat-work/…` | `TMPDIR=/private/tmp/lumos-seat-work/…` |
|---|---|---|
| 主線 `7e73b4fda` | 16 過 0 敗 | 14 過 2 敗 |
| 本分支頭 `0596675213` | 16 過 0 敗 | 14 過 2 敗 |

- **原因**:紅的是 S8 ①端到端的兩條斷言。
  - 假 gradle 輸出裡有一行 `file:///tmp/…/wt/app/…`,是 `/tmp` 的字面路徑。
  - 路徑遮罩遮的是 `/private/tmp` 的真實路徑,兩者對不上,`<worktree>` 沒遮到那一行。
  - 所以 TMPDIR 設成 `/private/tmp/…` 時就紅。
- **跟本案的關係**:主線與本分支結果完全相同,本分支沒有讓它更糟。實作者的說法成立,這項不算 finding。

**清理**:已照派工詞跑 `rm -rf /tmp/lumos-seat-work/code-選擇點變異回報修補/邊界-sonnet`,只刪我自己那一層,其他席(資安、通才、正確性、架構對齊)的目錄還在。

總結:整份最高等級 clean,blocking 共 0 條。
