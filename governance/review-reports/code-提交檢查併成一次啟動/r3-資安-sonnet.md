severity: clean

資安鏡頭沒有發現可利用的洞,也沒有發現一步就能意外繞過的守衛。

## 查過什麼

**①提示注入:已看,無。**
- 併跑時新印的字只有固定的顯示名稱、例外訊息,以及格式檢查那一行的筆記路徑。
- 路徑那一行原本就由 bash 印出,不是新入口。

**②讀寫與執行越界:已看,無。**
- 掛鉤仍只執行 `$REPO_ROOT/scripts/lumos`,參數都有加引號。
- 檢查清單用空位元組分隔,檔名切不出假的一筆檢查。
- `commit-checks` 手動叫時,沒有描述子 5 就在開跑前退出(讀程式判斷,沒實跑)。
- 對快照 grep 信箱與常見密鑰字樣,沒有命中。
- `shasum -a 256 scripts/hooks/pre-commit` 得到 `1ad16629…`,與 `governance/anchors/scripts/hooks/pre-commit.json` 相同。

**③非刻意繞過:已看,無。**
- 回條要剛好是「start、pass」且離開碼 0 才放行。已開始卻出錯就擋下,沒開始就改成一道一道跑。
- 假的或太舊的 Python 印不出回條,會走一道一道跑,那條路照舊驗 3.14。
- 殘留的 `LUMOS_COMMIT_SEQUENTIAL` 或 `OSTYPE=msys` 只會改成一道一道跑,檢查不會少。

**證據包**
誤報: E9728dcc12b9c, Eec723fa487c3, Eca17673633d1, Eb4b780002825 理由:四處是併跑的檔案描述子。空裝置開完就 `dup2` 並關閉,其餘三處用 `with open(fd)` 讀完即關;提早失敗時程序直接結束。

`lint` 與併發類題目沒有資安面。秘密掃描說有一支檔太大或讀不到,我只補掃了本次快照。

**圖譜固定席**
- `lumos-cli-read`、`design-loop`、`guard-kill` 的合約:本次程式改動沒碰搜尋過濾、處置閘與 guard kill 的邏輯,不影響。
- `測試假綠形態`:下面第①問有修前會紅的前置證明,不違反。
- `slim-gen`、`每支檔有家`、`筆記內容閘`、`測試執行器`:看到的改動只涉及接線與剝除,沒有資安面的影響。
- 其餘只列名的節點沒有逐篇讀。

## 三問

做法:在自己的臨時目錄 `git clone --shared --no-checkout` 成 `v`,只稀疏取出 `scripts/`、`skills/`、`.github/`、`governance/anchors/`,切到 `09e3da85`。跑測試前看過負載(15–45)。

### ① 症狀 1 修好了嗎:有行為證據

指令(在 `v` 裡跑):`lockf -k /private/tmp/sharedbuild.WL6d/seat.lock python3.14 scripts/test_lumos.py -k t_commit_batch_no_carry_over`

- **修後**:`7 passed, 0 failed`。
- **修前**:只把 `scripts/lumos` 換成 `6cb0f5a5` 版,用同一支新測試再跑,得到:
  ```
  ✗ 子程序結束的訊號原本被忽略:照樣放行,檢查叫別的程式失敗時讀得到失敗  [0]
  6 passed, 1 failed
  ```
  子指令回 7,修前讀成 0,修後讀成 7。

### ② 相鄰路徑:抽驗的都成立

同樣的指令,逐支跑修後版:

| 測試 | 結果 | 涵蓋 |
|---|---|---|
| `t_commit_batch_interrupt_stops` | 14 passed | Ctrl-C、SIGTERM、讀清單時中斷、原本忽略的 SIGINT 與 SIGHUP、不留程序 |
| `t_commit_batch_background_child_no_hang` | 1 passed | 檢查留下背景程序 |
| `t_commit_batch_fallback_sequential` | 29 passed | 用 `OSTYPE=msys` 模擬 Windows,以及各種沒啟動的退路 |

Windows 真機沒有驗。

### 症狀 2:macOS 走真掛鉤時母程序拿不到忽略狀態

做法:用 Python 先設 `SIGCHLD=SIG_IGN`,再 `execv` 去跑真掛鉤的副本,配一支只記錄訊號狀態的假 `scripts/lumos`。試了 `/bin/bash`、Homebrew bash 5.3、`git commit` 三種,結果相同:

```
commit-checks SIGCHLD=<Handlers.SIG_DFL: 0>
cochange      SIGCHLD=<Handlers.SIG_IGN: 1>   (delguard、lint、home、note-shape 同)
```

所以「傳不進來」只對併跑的母程序成立。一道一道跑的各道檢查仍然拿得到 `SIG_IGN`。

另外讓假主程式執行 `subprocess.run(["sh","-c","exit 7"])`,一道一道跑時印出 `disp=<Handlers.SIG_IGN: 1> child_rc=7`(四道都是)。也就是說,在這台 macOS 上,繼承來的忽略狀態沒有讓失敗讀成成功。「一道一道跑會讀成 0」這個差別我沒有重現;Linux 沒有驗,未判定。

### ③ 新發現的同一案例

本席沒有新發現,所以沒有修前修後對照與歸因可列。

臨時目錄 `r3-資安-sonnet` 已刪。repo 根我沒有改任何檔。
