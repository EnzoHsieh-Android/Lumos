severity: minor

### F1 守裝工具動作的考題,漏掉用反引號讀根目錄檔的寫法

severity: minor
blocking: 否
引句:「for w in re.findall(r"[^\s\"'=<>();|&]+", re.sub(r" -R [\w-]+/[\w-]+ ", " ", code)):」
依據:file: `scripts/lumos_tests/test_cloud_run.py:941`。我從該檔抽出 `bad()` 原樣執行(`python3.14 -B`),輸出如下,每組是(讀到的好檔, 有問題的字):

```
'run: v=$(cat LICENSE)'   ([], ['LICENSE'])
'run: v=`cat LICENSE`'    ([], [])
'run: echo `ls configs`'  ([], [])
```

- **失敗情境**:切字的規則沒把反引號當分隔,切出來的是 `` LICENSE` ``。它不在 `known` 裡,又不含斜線,就放過了。考題的說明寫「直接寫專案裡的名字都算有問題」,這裡沒做到。
- **攻擊路徑**:
  - 誰:照常改檔的 AI 或使用者。
  - 從哪裡:`.github/actions/test-tools/action.yml` 的某一步。
  - 送什麼:用舊式反引號讀專案根的檔,或列根目錄下的資料夾。
  - 拿到什麼:考題照綠。如果那一步是用相對路徑讀檔,要到雲端試跑才發現讀不到。
- **影響範圍**:只有不含斜線的名字會漏。帶斜線的路徑仍抓得到。現在的動作檔沒有這種寫法,也沒有可直接利用的路徑。
- **建議**:切字的排除字元加上反引號,反例清單補 `` v=`cat LICENSE` `` 一條。

### 看過哪些檔、為什麼沒問題

**`.github/actions/test-tools/action.yml`(裝工具那一行把檔案內容放進 pip 參數)**
引句:「run: python -m pip install --quiet "ast-grep-cli==$(tr -d ' \r\n' < "$GITHUB_ACTION_PATH/../../../configs/ast-grep/VERSION")"」
- 整段在雙引號裡,是單一參數。檔案內容不會被 shell 再解讀一次。
- `ci.yml` 用 `./` 引用這支動作,讀到的是同一個 checkout 的同一支版本檔,跟改之前一樣。它由 `pull_request` 事件觸發,不是 `pull_request_target`。
- 能改版本檔的外來合併請求,本來就能改動作檔和測試,拿到的沒有變多。
- 雲端試跑改之前讀不到版本檔,現在讀被測提交那份。那份提交的 `action.yml` 本來就會被執行,流程又只能手動觸發,權限是 `contents: read`。

**`scripts/lumos_tests/test_choice_cloud.py`(考題有沒有執行從流程檔抽出來的字)**
引句:「執行的是這裡寫死的,不執行從流程檔抽出來的字」
- 丟給 `bash -c` 的是考題裡的常數 `pin`。流程檔抽出來的字只拿來做字串相等比對。
- 版本檔內容只經過指令替換後被 `echo`,不會再被執行。

**`scripts/lumos_tests/test_cloud_run.py`**
- 新考題只對動作檔與流程檔做正規式比對,另跑一個固定參數的 `git ls-files`。沒有執行抽出來的字。
- 除了 F1 那個缺口,作者已在說明裡承認交給別支程式拼路徑的寫法看不到。

**`governance/eval/route-benchmark/reviewer.py`(停止流程會不會留下還在花錢的程序)**
- 主執行緒只在 `SimpleQueue` 上限時等待。任一場出錯或收到停止訊號,都會走到取消未發的場次,再呼叫 `stacks.stop_live()`。
- `stop_live` 先立旗標再收。同一刻才開的程序會在 `finish` 裡自己看到旗標並收掉。收程序是對整個程序群組送 `SIGKILL`。
- 第一次收到訊號後,後續訊號會被忽略,收尾不會被第二次按停打斷。
- `pool.submit` 拿鎖的那個小窗口,作者已寫明只縮小、沒有消除。我沒有重現出新的殘留情況。

**`governance/eval/route-benchmark/selftest.py`**
- 子程序執行的是寫死的 `_STOPPED`。`sh -c` 字串裡只插入整數 `n`。
- `pthread_kill` 打的是自己這條執行緒,`os.kill` 只對自己開出的程序。
- 我跑了 `t_closing_the_terminal_stops_everything`,全部通過。

**`test_route_benchmark.py`、兩篇 Systems 筆記、三支簽章檔**
- `test_route_benchmark.py` 只多列兩支考題名。
- 筆記新增的是敘述文字,沒有要 AI 執行的指令,也沒有密鑰或信箱。
- 三支簽章的 sha256 我用 `shasum -a 256` 對過,跟現在的檔案一致。

我沒有在 `/tmp/lumos-seat-work/` 建任何檔,也沒有改 repo 裡的檔。跑完後 `git status` 只有幾個未追蹤的帳本與第 4 輪材料。
