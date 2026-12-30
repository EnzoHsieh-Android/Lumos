severity: minor

第 2 輪資安複看。沒有發現能直接執行任意碼、外洩密鑰或繞過權限的洞。修補本身多開了兩個守衛出口(S1、S2),另有兩處清理沒蓋全(S3、S4),都是 minor、不擋。

## 三類逐類

**①提示注入。** 讀取器回來的欄名、改名前後名稱和例外訊息,現在都先接成一行;我用修後的 `_tidy` 實跑,`\n`、`\r\n`、U+2028 都變成空白。其他檔名和備註印出前有過 `_out_clean`。放行指令的每個組成先濾不可印字元,再加 shell 引號。`_add_command` 的參數也逐個加引號。殘留一處:設定檔與路徑組進「判不出」訊息時沒接成一行(S3)。

**②讀寫與執行越界。**
- 守衛會建置並執行被推那一版的專案。這是設計本身,要設定開了才跑,這次修補沒有放寬。
- 暫存工作樹的登記只刪本程序 `mkdtemp` 開出的目錄。
- `head.yml` 新增的 `symbolic-ref` 有加引號,權限仍是 `contents: read`。`csharp.yml` 改成 `if: always()`,沒有多給權限或密鑰。
- 我用搜尋掃過整份 snapshot(含 `shop.txt`),沒看到真憑證、真信箱或本機路徑;命中的只有假連線字串。
- 傳給 dotnet 的環境仍是完整環境減掉 `GIT_*`,這次沒改。
- 憑證遮罩有漏一種寫法(S4)。

**③一步意外繞過。** 有 S1、S2 兩處。自動挑專案時的服務主機檢查在修後收得更緊,起點那一版也補查了,沒看到新的洞。

## 發現

### S1 拿掉任何一支舊升級檔,同一資料庫物件的「快照改了卻沒升級檔」就不再擋
severity: minor
blocking: 否

`_judge_snapshots` 只要看到起點有的某個升級檔編號不見了,就只提醒。它沒確認快照是不是真的退回舊狀態,也沒確認不見的那支跟這次快照的改動有沒有關係。

- **誰:** 照常操作的使用者或 AI。
- **從哪:** 一條分支上的兩個動作。
- **送什麼:** 清掉主線上一支舊升級檔;同一分支另外改了模型、產了升級檔又刪掉,快照沒退回。
- **拿到什麼:** 快照已含新欄,所以「欠升級檔」不會報;快照這道也只提醒。忘了產升級檔就放行了。

實跑(假物件,舊快照 `v1`、新快照 `v2`、少了編號 `001_Old`):修前 `found=1 notes=0`,修後 `found=0 notes=1`。

引句:「gone = sorted({m.id for m in self.was.marks if m.context == s.context} - self.now.known)」
佐證 file: `scripts/ef_guard.py:589`
依據: file: `scripts/ef_guard.py:589`
歸因:有證據的修復回歸。兩版各用 `git -C <repo> show <提交>:scripts/ef_guard.py` 取出後跑同一案例(`51182da1c` 對 `9e1ba98c3`),結果如上。

### S2 任一支 `.cs` 裡有「: 升級檔名」(註解也算),缺編號標記的升級檔就不報
severity: minor
blocking: 否

修補為了放過「給別人繼承的共用底子」,改用 `git grep` 找 `: 名字`。這個比對不去註解,也不分繼承、三元運算或具名引數。

- **誰:** 使用者或 AI。
- **從哪:** 任一支 `.cs`。
- **送什麼:** 例如一行 `// todo: AddEmail`,而 `AddEmail` 缺 `.Designer.cs` 或編號標記。
- **拿到什麼:** EF Core 不會執行這支升級檔,守衛也不再點名。若它是手寫的 SQL 或資料搬移、沒動到模型,後面沒有別道會攔。

實跑:臨時 repo 裡同一條 `git grep` 命中只有註解的 `Note.cs`。假 host 跑 `needed()`:修前 `found=['orphan']`,修後 `found=[]`。

引句:「if s.name in before or self.host.grep(self.tip, r":[[:space:]]*([A-Za-z0-9_.:]*[.:])?" + _short(s.name)」
佐證 file: `scripts/ef_guard.py:461`
依據: file: `scripts/ef_guard.py:461`
歸因:有證據的修復回歸(兩版同一案例,結果如上)。

### S3 設定檔的參數和專案路徑仍可把換行帶進「判不出」訊息
severity: minor
blocking: 否

修補只清了讀取器回傳的文字。`used`(設定的 `args`)、`missing`(設定列的路徑)和步驟名裡的專案路徑照原樣組進訊息,之後 `_efg_undecided` 按換行切開逐行印。

- **誰:** 能寫被推那一版內容的人,例如你拿來推的外部貢獻分支。
- **從哪:** `.lumos/config.json` 的 `ef_guard.projects`。
- **送什麼:** `args` 裡放 `"x\n<假指示>"`。
- **拿到什麼:** 給 AI 看的輸出多出自成一行的假指示,行首有兩格縮排。同一人本來就能讓建置執行程式,所以實際增加的危害很小。

實跑修後 `_account`:得到獨立一行 `FORGED-LINE) 裡的,…`。

引句:「used = "、".join(e.path + (f"(參數 {' '.join(e.args)})" if e.args else "") for e in entries)」
佐證 file: `scripts/ef_guard.py:525`
依據: file: `scripts/ef_guard.py:525`
歸因:有證據的原有漏查。`git show 51182da1c:scripts/ef_guard.py | grep -n 'used = "'` 在第 458 行是同一寫法;修前沒有實跑這個案例。

### S4 憑證遮罩認不得 `AccountKey=`
severity: minor
blocking: 否

修補加上了 `_kill_mask_creds`,但名稱清單沒有 `account key`。

- **誰:** 推論,沒有主動攻擊者。
- **從哪:** 專案啟動失敗的例外訊息或建置輸出。
- **送什麼:** Azure Storage 或 Cosmos 的 `AccountKey=…` 連線字串。
- **拿到什麼:** 金鑰原樣印到終端、AI 對話或雲端紀錄。前提是例外訊息真的帶出整串,我沒有驗。

實跑:`AccountKey=QUJD…PUA==;` 原樣輸出。`Password=`、`SharedAccessKey=`、`postgres://u:p@h` 都有遮。另外,沒加引號而含空白的密碼只遮到第一段。

引句:「head, *rest = _kill_mask_creds(why).split("\n")」
佐證 file: `scripts/lumos:74739`
依據: file: `scripts/lumos:34976`
歸因:有證據的原有漏查。`git show 51182da1c:scripts/lumos | grep -c '_kill_mask_creds(why)'` 得 0,修前整段沒遮。

## 證據包判讀
誤報: Ef5f38b7d49a9, E29c5e0545d02 理由:兩處開檔都在 `with` 裡。

`py-*` 那五題不屬資安席範圍;併發類依規則不審。秘密掃描這次沒跑(E 包標 `off`),我只用搜尋補掃。

## 三問

1. **原問題修好了嗎?**
   - **換行:** 讀取器文字這條路修好了,有上面的 `_tidy` 實跑為證。設定與路徑那條路沒蓋到(S3)。
   - **非關聯式物件被安靜跳過:** 讀程式確認現在回 `error`,走「判不出」。同名物件若另一個啟動專案讀得到,錯誤會被蓋過,這是 `errors()` 原本的規則。這條我沒跑 dotnet,只有程式與測試 `t_efg_real_in_memory` 的原文,沒跑該測試。
2. **正常、錯誤與相鄰路徑:**
   - 遮罩有套在判不出的訊息和備註上,進帳本的也是遮過的首行。
   - 放行理由改成只擋三個固定提示字,太短或沒實字仍擋。
   - 快照與孤兒升級檔兩條相鄰判定被放寬(S1、S2)。
3. **新發現在修前、修後的結果:**

| 發現 | 修前 | 修後 |
|---|---|---|
| S1 | 擋 | 只提醒 |
| S2 | 點名 | 不報 |
| S3 | 同樣寫法(只讀碼) | 有假行 |
| S4 | 全部不遮 | 只漏這類 |

## 未驗範圍
- 沒跑 dotnet、`test_lumos.py`、任何 lumos 閘。
- 讀取器的 C# 改動、SIGTERM 收工作樹、雲端範本都只讀碼。
- Windows 的 `cmd` 不認單引號,照貼指令的引號在那裡是否安全,未驗。
- 我讀完了程式差異與主模組;文件、筆記、帳本只用檔案清單加關鍵字搜尋看過,沒有逐行讀。

實驗只放在指定目錄,做完已用字面路徑刪掉;repo 沒改動。

總結:最高等級 minor
