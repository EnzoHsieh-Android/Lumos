severity: minor

資安角度沒有找到可直接利用的洞。上一輪的兩個原問題在行為上已修好。另有一條會讓跳過紀錄靜默漏記的小問題，修補前就存在，這次修補沒有處理到。

### F1 repo 根有名叫 HEAD 的檔案或資料夾時，跳過紀錄整筆不寫，也不說沒記到
severity: minor
blocking: 否
引句:「CHANGED="$(git -c core.quotePath=off diff --name-only "$_base" HEAD)"」
依據: file: `scripts/hooks/post-commit:80`
歸因：有證據的原有漏查

repro（拋棄式 repo，`core.hooksPath` 指到複製出來的掛鉤，用 `/bin/bash`）：先加 `a.py`，再在 repo 根放一個名叫 `HEAD` 的檔（不必加進版控），然後 `git commit --no-verify`。
```
fatal: ambiguous argument 'HEAD': both revision and filename
Use '--' to separate paths from revisions, like this:
[orig  fileHEAD]        rows=0   (ce132715d，diff-tree … HEAD)
[before fileHEAD]       rows=0   (927fee39c)
[after  fileHEAD]       rows=0   (9466822de)
[orig/before/after untrackedHEAD] rows=0
try rc=1 mark=改了程式沒動圖譜
[after marked-fileHEAD] rows=0   (先被擋下、訊息說會記，跳過後沒記)
[fix  fileHEAD / untrackedHEAD / marked-fileHEAD] rows=1   (指令尾端補 --)
```
敘述：
1. 誰：使用者本人或照常操作的 AI。
2. 從哪裡：`git commit --no-verify`。
3. 送什麼：repo 根有一個名叫 `HEAD` 的檔或資料夾（例如輸出導錯檔名），沒加進版控也算。
4. 拿到什麼：`git diff` 分不出 `HEAD` 是版本還是路徑而失敗，上面的 ERR 陷阱直接 `exit 0`。有記號的情況也不記，違反 S2 的「每次記一筆」。畫面只有 git 的 fatal，沒有「沒有留下紀錄」那句。
5. 修法：該行寫成 `diff --name-only "$_base" HEAD --`。我在掛鉤複本上試過，三個情境都記到了。

⚠ 交編排者：照派工詞的尺，破壞驗收條款可列為重大。我降為 minor，因為要剛好有一個叫 `HEAD` 的檔，實際很難碰到，影響也只到觀測帳，不放過任何檢查。

### 複看三問

**① 原問題有沒有修好**（三版掛鉤各跑一次）

| 情境 | ce132715d | 927fee39c（修前） | 9466822de（修後） |
|---|---|---|---|
| 修改上一筆、程式檔改名成非程式檔 | 0 | 1 | **0** |
| 一般提交的同樣改名 | 1 | 1 | **0** |
| 修改合併那筆、加程式 | 0 | 0 | **1** |

兩項都修好了。修後的 0 與提交前檢查對改名的判法一致。

**② 相鄰路徑**
- 一般提交、淺層複本上的提交、`git commit -- 路徑`：三版都記 1 筆。
- `diff.relative`、`diff.external` 加顏色設定：修前修後都記 1 筆。
- `diff.orderFile` 指到不存在的檔：正常提交時 git 自己就以 rc=128 失敗，不構成繞過。
- 子模組、路徑引號、從子目錄提交、接合歷史：只讀了程式，沒有實跑。
- 我沒有跑 repo 的測試。

**③ 新發現的案例在修前、修後**：見 F1，三版結果相同，不是這次修補造成的回歸。

### 三類資安檢查
- **①提示注入**：修補沒有新增把外部文字送進派工詞、掛鉤附加段或指令的路徑。掛鉤印到畫面的只有檔數和兩個固定原因字串。已看，無。
- **②讀寫與執行越界**：
  - `_base` 只有三種固定來源。
  - `--name-only` 不會叫外部比較工具。
  - 檔名只以加引號的參數進 `git show`。
  - 沒有新的下載來源、密鑰或信箱。
  - 已看，無。
- **③一步繞過**：只有 F1，影響限於紀錄。

### 固定席筆記
- **reversibility-governance-ledger**：新增的 RULE（指令與基準跟提交前掛鉤一致）跟程式相符。「每次都記」在 F1 的情境下不成立，其餘不受影響。
- **測試假綠形態、bound-tests-gate、lumos-cli-read**：修補沒有碰它們宣稱的合約（還原翻紅的前置斷言、合約測試閘、search 預設排除）。新測試 `t_skip_rule_same_as_precommit` 有前置斷言，要求兩種標準答案都出現過。
- **測試執行器、pitfalls-code-loop、loop-convergence-recording**：這次修補沒有改到它們管的行為。
- **code-loop守衛main-direct盲區**：`pre-push` 在本次修補沒有改動。
- **只列名的其餘節點**：我沒有逐篇打開，從修補差異看不出牽動它們的行為。

### 讀取範圍與清理
整份改動分段讀過，但帳本與部分圖譜筆記的超長行被截短或只看了預覽。修補差異讀完。沒有讀席報告、收貨紀錄與修正紀錄。實驗資料夾已照指定指令刪除。
