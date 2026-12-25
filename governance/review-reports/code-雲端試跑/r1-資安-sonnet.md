severity: minor

## F1 — 「已推上去」認任何遠端追蹤分支，刪掉的那幾行可能沒掃就公開
severity: minor
blocking: 否
引句：「marks = git(root, "rev-list", "--boundary", head, "--not", "--remotes").decode("ascii").split()」
依據: repro: 小 git 專案。把含假 GitHub 權杖的提交只掛在 `refs/remotes/private/main`，工作目錄刪掉那一行，再依序呼叫 `pushed_bases`、`diff_tree`、`make_patch`、`scan`（真的 gitleaks 8.30.1）。
```
base == 私有遠端那筆: True | 在 origin 上: False
掃描放行; 差異含鑰匙: True
```
- **攻擊路徑**：
  - 誰：使用者本人或照常操作的 AI。
  - 從哪：某個提交只推到非公開的遠端（或本機留著過期的遠端追蹤分支）。
  - 送什麼：把鑰匙那行刪掉後跑 `send --diff`。
  - 拿到什麼：刪除行（`-` 開頭）帶著鑰匙進到公開的請求輸入。
- **原因**：`published_text` 不掃刪除行，前提是底本已經公開。`pushed()` 與 `pushed_bases` 沒有保證這個前提。雲端事後取不到那個提交而失敗，但請求已經公開。
- **為什麼列低等**：要有第二個非公開遠端或過期的追蹤分支才走得到。這個 repo 目前只有一個遠端（名叫 `Lumos`）。
- **最小修法**：`pushed`、`pushed_bases` 只認實際派工的那個公開遠端（`--remotes=<名>`）。或刪除行也一起掃。

## F2 — 「提交要在本專案分支上」的檢查，排在執行那個提交自己的動作之後
severity: minor
blocking: 否
引句：「- uses: ./subject/.github/actions/test-tools   # 被測提交自己那份,工具版本才跟正式檢查一樣」
依據: file: `.github/workflows/cloud-run.yml:61`（未能重現：沒有在 GitHub 上實跑，屬推論）
- **攻擊路徑**：
  - 誰：外部投稿者提供提交，由使用者或 AI 送出。
  - 從哪：加了投稿者遠端並抓取後，本機 `pushed()` 會放行，因為它認任何 `refs/remotes`。
  - 送什麼：`send --commit <投稿者的提交> --test t_...`。
  - 拿到什麼：該提交的 `action.yml` 在掛在主線名下的手動觸發流程裡先執行。之後 `_prepare_subject` 才說「不在本專案的任何分支上」。它也能改寫同一台上 `tool/` 裡的工具。
- **影響有限**：權杖唯讀、沒有祕密，`.github/` 目前沒有任何流程用快取。但這道守衛要擋的「不跑」並沒有擋住。
- **最小修法**：二擇一。
  - 在 `prepare` 那一步（只取主線的工具）就用完整歷史驗提交在本專案分支上。
  - 在本機 `build` 要求提交在派工的那個遠端上。

## F3 — 本機路徑與 email 的檢查可以漏掉
severity: minor
blocking: 否
引句：「if ln.startswith("+++ "):」
依據: repro: 同樣的小專案。新增行分別是「`p = 'x` 加 U+2028 加家目錄路徑」、「`++ ` 加家目錄路徑」、一般寫法（對照組），呼叫 `cr.scan`。
```
home-u2028 | token in patch: False | binary: [] | 放行
home-plusplus | token in patch: False | binary: [] | 放行
home-filename | token in patch: False | binary: [] | 擋:a.py 新增的內容裡有本機家目錄的路徑,不送
```
（第三列的標籤名取得不好，它其實是一般寫法的對照組。`token in patch` 這欄查的是假權杖，這三例本來就沒放。）
- **攻擊路徑**：使用者或 AI 送 `--diff`，新增內容是上述兩種寫法之一，家目錄路徑或 email 就公開出去。
- **原因**：
  - `splitlines()` 會在 U+2028、換頁字元等處切行，切出來的後半段不再以 `+` 開頭。
  - 內容以 `++ ` 開頭的新增行，在差異裡變成 `+++ `，被當成檔頭略過。
  - 另外讀碼可見：只查新增行的內容，不查檔名。
- **最小修法**：改用 `split("\n")`。只有還沒進 `@@` 段落時，才把 `+++ ` 當檔頭。

## 三類逐項結果
- **提示注入**：已看。
  - 雲端回來的輸出尾巴、`show()` 的檔名清單都經過 `_out_clean`。測試名、分片、編號、提交號都有格式限制。
  - `Stop` 訊息裡的檔名沒有清控制字元，但來源只有使用者自己的工作目錄，沒寫出可利用的路徑，不列發現。
- **讀寫與執行越界**：除 F2 外沒找到。
  - 暫時索引不動使用者的暫存區。
  - 流程檔權限唯讀，`persist-credentials: false`，請求走環境變數、沒有插進指令。
  - 下載的結果只讀固定檔名，有大小上限。
  - 新寫的程式與文件沒有看到真的密鑰或信箱（只有測試裡的假信箱）。
- **非刻意繞過守衛**：除 F1、F3 外沒找到。
  - **秘密掃描**：用真的 gitleaks 試過下列情況，都擋下：
    - 中文加空白的檔名、`gitleaks:allow` 註解、鎖定檔、`.png` 檔名、只用 CR 換行。
    - 專案內放寬掃描的 `.gitleaks.toml` 與忽略檔。
    - `.git/info/attributes` 改二進位屬性、幾個會改差異輸出的 git 設定。
  - **略過變數**：讀碼看，殘留 `LUMOS_SKIP_SECRET_SCAN` 時狀態是 `skipped-env`，`judge_scan` 會拒送（這項沒實跑）。
  - **改壞那條路**：本機端一個檔、20 行的限制沒找到照平常操作就能繞過的路。
  - **不能當放行證據**：讀碼看，`ci-wait` 照設定只認 `CI` 這個流程名。

派工詞尾端沒有附固定席節點或證據包，所以沒有要逐條回答的項目。提到的那個 `.warming` 鎖檔，我查的時候已經不存在。

實驗只在我自己的臨時目錄做，已用指定的那行指令刪掉。`cloud-run-exec` 的 `git status` 顯示 `r1-evidence.json`、`r1-snapshot.patch` 有改動，另有三個未追蹤的卷證檔。這些不是我改的，我沒有碰。

共 3 條，blocking 0 條
