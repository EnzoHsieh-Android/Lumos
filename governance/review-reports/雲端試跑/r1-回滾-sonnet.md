severity: major

## F1 — 掃描用「中性檔名」,看檔名才生效的秘密規則整批失效
severity: major
blocking: 是
引句:「各存成一支中性檔名的文字檔,做成本機一個沒有掛在任何分支的提交」

**出錯情況:** 有些掃描規則只在特定檔名下生效。使用者改了一支含 base64 密碼的 `secret.yaml`(Kubernetes Secret),或含明文密碼的 `nuget.config`,然後用 `--diff` 送出。工具把內容改名成 `.txt` 之類再掃,得到「掃完、0 命中」,照 [S9] 放行,秘密就公開了,收不回來。原本直接掃原檔名是抓得到的,所以這是設計自己新開的洞。

**查證:** 本機 gitleaks 8.30.1,同樣內容在 `/tmp` 放兩份各掃一次:

| 檔名 | 命中 |
|---|---|
| `secret.yaml`、`nuget.config`、`main.tf`(原名) | 4 筆:`kubernetes-secret-yaml` ×2、`nuget-config-password`、`hashicorp-tf-password` |
| `f001.txt`、`f002.txt`、`f003.txt`(中性名) | 只剩 1 筆:`generic-api-key`(`.tf` 那支) |

yaml 和 nuget 兩支完全沒有命中。

**最小修法:** 掃兩遍,原檔名與中性檔名各一遍,任一遍命中、有看不到的內容或沒掃成就不送。另一個做法是保留原本的檔名與副檔名,只把工具內建會略過的那些名字改掉。預期值表補一列:「`secret.yaml` 裡放 Kubernetes Secret → 不送」。

## F2 — 掃的、印的、送的沒有要求出自同一份快照
severity: minor
blocking: 否
引句:「用暫時的索引算,不動使用者的暫存區與工作目錄。」

**出錯情況:**
- 送出前最多要在本機等 30 分鐘。如果實作是掃完、印完清單後,等到可以送時才重新產生差異,那這段時間裡同一個工作目錄的改動(另一個會談、編輯器存檔)會沒掃、沒列就送出去。
- 如果用一般的 `git diff` 產生差異,使用者設定的 textconv 或外部 diff 工具會改掉送出的內容。雲端比對檔案樹雖然會擋下不跑,但內容那時已經公開。

**查證:** 這是照材料〈送出〉與〈送差異前的檢查〉兩節推的。兩節只說「掃的是真正會公開的文字」,沒有講快照何時定住、用什麼指令產生;[S9] 與 [S10] 的測試也沒有涵蓋。textconv 那點是依 git 的既有行為推的,我沒有另做實驗。

**最小修法:** 寫明只取一次檔案樹,用 `git diff-tree -p --no-textconv --no-ext-diff` 產生差異位元組。掃描文字從這份位元組切出來,清單與請求也用同一份,等待之後不重算。

## F3 — `--include` 沒限定只能是一支檔
severity: minor
blocking: 否
引句:「未追蹤的文字檔要送就 `--include 檔名` 一個一個講」

**出錯情況:** `--include scratch/` 或 `--include '*.txt'` 如果直接交給 `git add`,會把一批沒被逐一點名的未追蹤檔全部帶上。清單會印出來,但工具不停下來問。

**查證:** `git add` 的參數是路徑樣式,資料夾和萬用字元都會展開。材料沒寫拒絕規則,S10 那一列也沒有這個情況。

**最小修法:** 加上 `--literal-pathspecs`。參數不是剛好一支未追蹤的一般檔就停下,資料夾和符號連結也停下。被 `.gitignore` 忽略的檔要不要收,也寫明。

## F4 — 〈回退〉漏了排隊中的執行和本機紀錄
severity: minor
blocking: 否
引句:「還原這次提交,流程檔就沒了;已經送出的執行紀錄留在 GitHub,要清得到網頁上刪。」

**出錯情況:**
- 已經送出、還在排隊或正在跑的那幾趟,用的是送出當下那版流程檔,還原後照樣會跑,請求(含差異)照樣印在公開紀錄裡。要停只能逐趟取消。`wait` 子指令同時被還原掉,結果接不回來。
- 還原會一併拿掉 `.gitignore` 那一行。本機 `.lumos/cloud-run/*.json`(含壓縮過、沒推送的差異,秘密掃描看不進去)會變成未追蹤檔,之後 `git add -A` 就會一起提交上去。切到沒有那一行的舊分支也一樣。

**查證:**
- [官方文件](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflows)寫明:每趟執行用事件對應提交或分支上的那版流程檔。
- [取消執行](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/cancel-a-workflow-run)要另外手動做。
- 目前 `.gitignore` 沒有整個忽略 `.lumos/`,只列了個別檔。

**最小修法:** 回退步驟改成:
1. 先取消還沒完的 `cloud-run` 執行。
2. 刪掉本機 `.lumos/cloud-run/`。
3. 再還原提交,或在還原時保留 `.gitignore` 那一行。

共 4 條,blocking 1 條
