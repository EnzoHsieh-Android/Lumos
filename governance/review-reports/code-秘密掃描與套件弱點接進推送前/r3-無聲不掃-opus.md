severity: major

### C1 補掃只看含 `-----BEGIN` 字樣的檔，漏掉工具內建的另一條多行規則（kubernetes-secret-yaml）：秘密推上遠端，畫面只說「乾淨」
severity: major
blocking: 是
引句:「_SS_PEM_HINT_RE = re.compile(rb"-----begin", re.I)                     # 補掃的預篩:內容裡有 PEM 開頭字樣才寫暫存、叫工具(大小寫不分,同工具的私鑰規則)」
引句:「補掃只認多行命中,工具內建的多行規則是私鑰,先篩掉不可能命中的」

**怎麼漏的**

- gitleaks 8.30.1 內建不只一條多行規則。執行檔的內建設定裡，`kubernetes-secret-yaml` 的正規式用 `(?s:.)` 跨行比對，從 `kind: Secret` 一路比到 `data:` 底下的值。實測 `gitleaks dir` 對整支檔報 `kubernetes-secret-yaml 2 7`，也就是第 2 到第 7 行一筆多行命中。
- 提交模式只看差異裡新增的行。遠端上的 YAML 本來就有 `kind: Secret` 與 `data:`，這次只把 `dsn: changeme` 換成真值時，新增的那一行單獨拿去掃是乾淨的（實測 `gitleaks dir only.txt` 回 0）。
- 修補後，`_ss_ml_cands` 只收內容裡有 `-----begin` 的檔，這支 YAML 在預篩就被剔掉，補掃沒有跑，畫面只印「乾淨」。沒有任何一行提到這支檔沒補掃。

**重現**（在拋棄式 repo 裡，用 ss.sh 照掛鉤 813 行原樣叫 `secret-scan --diff <old>..<new> --push-remote origin --pushed-ref refs/heads/main --push-state …`）

1. 開閘（`{"secret_scan":{"gate":"block"}}`）。
2. 提交 `k8s/s.yaml`，內容是 `apiVersion: v1 / kind: Secret / metadata: / name: db / type: Opaque / data: / dsn: changeme`，同步到遠端與追蹤分支。
3. 只把最後一行改成 `  dsn: cDRzc3cwcmQtUmVhbGx5U2VjcmV0LTk5Mg==` 再提交。
4. 拿這一筆跑推送前的秘密掃描。

**歸因：有證據的修復回歸**

- 修後 28822d5bd：`秘密掃描:乾淨——這次要推的 1 筆提交(有內容的 1 筆、工具說掃了 1 筆;排除了 2 筆 origin 已有的;…)`，rc=0，會放行。
- 修前 9d55dc7bf，同一段腳本：`擋下:秘密掃描——…有 1 筆命中還沒放行` 與 `k8s/s.yaml 第 2 到 7 行 [kubernetes-secret-yaml]`，rc=1。

**文件與測試**

- 計劃〈照實講的限制〉只寫「工具內建規則裡別的多行格式(如果有)不補」，執行時一行都不講，不符合派工詞「講了才不算」的條件。
- 計劃範圍節（凍結差異中計劃第 358 行，即引句第二句）與程式註解 `scripts/lumos:59656` 都斷言「工具內建的多行規則是私鑰」，這句跟工具實際內容不符。照這句寫的預篩就是漏報的來源。
- 測試 `t_secret_scan_multiline_prefilter_dedupe` 用假工具，只驗 PEM，抓不到這個情形。

**修法方向**：預篩字樣要涵蓋內建全部多行規則（至少加 kubernetes-secret-yaml 用的 `kind` 與 `secret`）。做不到的話，改到的檔沒進補掃時要印一行照實講。並補一支用真工具、這份 YAML 的翻紅案例。

### C2 改用 `--remotes=<遠端名>` 之後，遠端名含萬用字元時會排除別的遠端的提交，秘密推上去還說「沒有要掃的」
severity: minor
blocking: 否
引句:「return {"args": [tip, "--not", f"--remotes={remote}", *extra], "desc": f"{shown_remote} 是 {where}", "notes": notes,」

**怎麼漏的**

- git 把 `--remotes=` 後面的字當成萬用字元樣式，含 `*`、`?`、`[` 時不補 `/*`。所以 `--remotes=o*` 會吃到 `refs/remotes/origin/*`。
- `_ss_prefix_peer` 只防「名稱加斜線」互為前綴的情形，沒擋萬用字元。

**重現**

1. origin 已經有一筆含 AWS 金鑰的提交。
2. 用 `git config 'remote.o*.url' <空的裸 repo>` 加一個只推不抓的遠端，不設 fetch 行。
3. 拿 main、遠端名 `o*`、舊值全零跑秘密掃描。

**歸因：有證據的修復回歸**

- 修後：`秘密掃描:沒有要掃的——這次要推的 0 筆提交(…排除了 2 筆 o* 已有的…)`，rc=0。那個裸 repo 實際上有 0 筆提交。
- 修前：`擋下:…有 1 筆命中還沒放行(…排除了 0 筆 o* 已有的…)`，rc=1。

**為什麼只算 minor**：`git remote add 'p*'` 會被 git 拒絕（`fatal: 'p*' is not a valid remote name`），這種遠端名只能手改設定檔做出來。真的對這個名字推送我沒有實跑，因為本席的 Bash 不准下推送指令。⚠ 交編排者。

**修法方向**：遠端名含 `*?[\` 時改走「不信追蹤分支」那條路，或先跳脫再交給 git。

## 推送形狀實跑（全部真跑 gitleaks 8.30.1）

**跑法**：本席的 Bash 禁止推送指令，所以沒有實際推上去。我在拋棄式 repo 照掛鉤第 811–828 行的參數與逐 ref 迴圈（刪除行跳過、共用狀態檔）叫 `secret-scan`。「遠端已有」用遠端那邊從工作 repo 抓取、再對工作 repo 做一次抓取來建。另外整支 pre-push 掛鉤也真跑過一次，確認確實走到秘密掃描這一段：印出「秘密掃描:乾淨」，掛鉤最後被別的閘（code-loop）擋下、離開碼 1。

| 形狀 | 結果 | 秘密會不會上遠端 |
|---|---|---|
| 新分支首推 | 擋，rc1 | 不會 |
| 同時推兩個分支（兩種順序） | 擋，rc1；秘密先推的那條擋下後，乾淨那條判「沒有要掃的」，但整次推送照樣被擋 | 不會 |
| 推輕量 tag、附註 tag | 都擋，rc1 | 不會 |
| 強制推送改寫歷史 | 擋 | 不會 |
| 合併提交解衝突時才帶進秘密 | 判乾淨，rc0，另印「合併解衝突時寫進去的內容秘密掃描看不到,這 1 筆沒掃」 | 會，但計劃有宣告、畫面有講，不算 |
| 秘密在 UTF-16 檔、含 NUL 的二進位檔 | 兩行提醒都有印 | 照實講 |
| 推送目標寫網址 | 擋，畫面講「掃了整段歷史」 | 不會 |
| 推到另一個遠端、本機留著同名追蹤分支（遠端其實沒有） | 擋，並講「不拿追蹤分支排除」 | 不會 |
| 推到另一個遠端、別條追蹤分支已過期 | 判「只有合併提交」，印「很久沒抓取就先 git fetch --prune」 | 會，但這是計劃已宣告的「遠端追蹤資料過期」，有講，不算 |
| `<提交>:refs/heads/new` | 擋 | 不會 |
| 刪分支同時推別的 | 刪除那行跳過，另一個 ref 擋 | 不會 |
| 遠端已有部分提交 | 只報 k2，擋 | 不會 |

修補處另外加試的：

| 形狀 | 結果 |
|---|---|
| 1500 條追蹤分支、新分支首推 | 2.5 秒擋下 |
| 遠端名 team 與 team/old 並存 | 不信追蹤分支並講明原因，擋 |
| 2.6MB 的檔裡只換私鑰中間幾行 | 修後印「沒看內容」並列出 big.txt；修前只說乾淨 |
| 40 支 1.9MB 的檔（超過整批 64MB 上限） | 列出 5 支沒看內容（f35–f39）。這 5 支是被整批上限擋掉、不是單檔太大，畫面寫「太大(或讀不到)」，只是用詞小誤差，不另立發現 |
| 私鑰開頭字樣被改寫（頭尾行改、中間不動） | 擋，報第 1 到 27 行 |
| 小寫的 `-----begin` | 擋 |
| 同內容出現在兩支檔、只換中間 | 兩支各報一筆，指紋不同 |
| 設定鍵寫錯（`secret-scan`、`Gate`、`budget-sec`、`Secret_Scan`、`secretscan`、`secrets`），以及只有寫錯的鍵、整道沒開 | 都印出提醒行；整道沒開時照實講「照沒開判」 |
| 遠端名含空白 | 沒實跑。讀碼推斷：工具那邊少算時會被筆數對照接住、判沒掃，方向是會擋 |

## pitfalls 鏡頭

範圍 9d55dc7..28822d5，判成 tier high。

- 秘密掃描段裡 `pitfalls-builtin` 的兩條（59695、59700「檔案 handle 有沒有 with/確定 close?」）：誤報，兩處都包在 `with open(...)` 裡。
- `lint:ruff` 指出 `_ss_count`、`_ss_fingerprints`、`_ss_multiline`、`_ss_main`、`_ss_scan` 太複雜：只是可讀性告警，不是隱患。
- 併發類題目照規定在這個 repo 算範圍外，判誤報。

## 圖譜鏡頭：固定席

- **Issues/code-loop守衛main-direct盲區**：不影響。秘密掃描這段接在 code-loop 判定之後、自己記擋下原因，沒改 code-loop 的分支判斷。
- **Systems/bound-tests-gate ★INVARIANT★**：不影響。沒動 bound-tests 的程式與它綁的測試。
- **Systems/guard-kill（兩條 ★INVARIANT★）**：不影響。修補沒碰 guard kill 的離開碼排序，也沒碰它的 JSON 輸出。
- **Systems/pitfalls-code-loop ★RISK★**：不影響。沒碰分級邏輯。
- **Systems/測試假綠形態 ★INVARIANT★**：沒破壞這條合約本身。但 C1 正好是同一種「測試照綠」：預篩的測試只用 PEM 加假工具，把預篩改成漏掉 YAML，測試照樣全綠。
- **Systems/lumos-cli-read、Systems/lumos-cli-lifecycle、Systems/loop-convergence-recording**：不影響。修補沒碰 search 的濾網、re-inject 與收斂記帳。
- **這次新增的殘留**：d983f6a..28822d5 之間 `governance/residual-index.json` 沒變；`docs/.governance-log.jsonl` 新增 62 行，其中 0 行跟殘留有關。沒有新殘留，所以也沒有「換編號或改字重問」或「第二個代理」的問題。

## 三問

1. **原問題修好了的行為證據**：
   - 讀不到的檔：2.6MB 那支檔修前沒講、修後列出來。
   - 追蹤分支很多：1500 條在 2.5 秒內擋下，參數長度是固定的。
   - 遠端名互為前綴：改成不信追蹤分支並講明原因。
   - 設定鍵寫錯：有印提醒。
   - 補掃的預篩與去重：開頭字樣改寫、小寫開頭字樣、同內容兩支檔，都照擋。
   - `-k secret_scan_multiline` 40 支全綠，但這只是佐證，不能證明問題解決。
2. **修補處的正常、錯誤與相鄰路徑**：上面列的形狀大多成立。相鄰路徑有兩處失效：預篩漏掉非 PEM 的多行規則（C1），`--remotes=` 對萬用字元遠端名（C2）。
3. **同一案例修前、修後**：C1 修前擋（rc1）、修後乾淨（rc0）。C2 修前擋（rc1）、修後「沒有要掃的」（rc0）。兩條都是修補造成的回歸。

**沒驗到的範圍**：沒做真的推送（席位禁止）；沒跑三萬條追蹤分支、上千 ref 的 `_SS_EXCL_MAX` 截斷，也沒跑時間預算吃完的情形。

我自己那層臨時目錄已經照字面指令刪掉。

最高等級：major
