severity: clean

這次修補把原問題修好了，沒找到值得列的新問題。

**空 catch 規則實跑（71 段，全部過 `swiftc -typecheck`；只有 `catch { ; }` 本來就編不過）**

- **睡眠寫法都不誤報：**
  - `Task.sleep` 的 `for:`、`until:`、`nanoseconds:`、`tolerance:`、`clock:` 各版。
  - `Task<Never, Never>`、`_Concurrency.Task`、`Swift.Task`。
  - `opt?.sleep`、`opt!.sleep`、`cs[0].sleep`、`mk().sleep`、`(clock as any Clock<Duration>).sleep`。
  - `ContinuousClock()`、`SuspendingClock()`、`.init()`。
  - 跨行、引數是三元或乘法、中間夾註解。
  - `let _ =`、`_ =`、`if`、`guard` 裡的 `try await`。
- **該報的照報：** 睡眠後面接別的 `try`；睡眠的引數裡另有一個 `try await`；`if`、`guard`、`while`、`switch`、陣列、字串插值裡的 `try await`；`async let`、task group、`Task.detached { }.value`。
- **空 catch 的排版：** 換行、`} // c` 換行後接 `catch {}`、`catch ( let e )` 都照報。
- **觀察到、不列發現：** `try await (Task.sleep(for: .seconds(1)))`、`try (await Task.sleep(…))`、``Task.`sleep` `` 這類寫法會報。其中只有第一種是這次修補才開始報的（舊的正則放過它）。這幾種實務上幾乎沒人寫，改法也只要拿掉括號。

**測試與共用輔助**

- `-k t_swift`：128 過、0 紅。
- `-k t_csharp_rulepack_s`：100 過、0 紅。
- `-k t_doctor_lint_templates`：15 過、0 紅。
- `_cspack_cli`、`_cspack_lines` 新增的參數都有預設值，放在最後面，C# 呼叫處的行為沒變。
- Swift 那邊 `flags=False` 送出的命令列跟舊寫法相同。
- 新增的睡眠案例涵蓋了幾種合理的改壞（放寬成全文找 `sleep`、拿掉任一個被呼叫者分支）。這點是讀規則推的，我沒有實際做變異。

**文件**

- 「`Tests`、`Test` 資料夾整支略過，不分大小寫」跟 `scripts/lumos` 的 `_PITFALL_DIFF_TEST_PAT` 一致。
- 照健檢的接法做了一遍（臨時 repo、`init --no-hooks`）：健檢印出範本；宣告提交後在 `Sources/App.swift` 加空 catch，`lint-new --worktree` 擋下，回傳碼 1，行號正確。

**相關筆記**

| 筆記 | 判定 |
|---|---|
| `Systems/回合結束寫法檢查` | 不破壞。範本命令是 ast-grep 白名單形狀，測試與實跑都通過 |
| `Systems/kotlin規則包` | 不破壞。樣本排除仍只有一份定義；Kotlin 範本改走共用函式，讀碼看輸出格式不變 |
| `Systems/csharp規則包` | 不破壞。C# 的略過清單自檢沒動，C# 子集全綠 |
| `Systems/lint-declaration-health` | 不破壞。新提醒不計問題數，健檢回傳碼仍是 0 |

我的臨時目錄 `/tmp/lumos-seat-work/code-iOS規則包接回合結束檢查/正確性r2-sonnet` 已照指定指令刪掉，repo 裡沒改任何檔。

最高等級：clean。
