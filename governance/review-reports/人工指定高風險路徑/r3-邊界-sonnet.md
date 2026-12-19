severity: minor

## b1 讀「某一版」的宣告檔時,符號連結與資料夾分不出來,設計說的「一律算讀不懂」做不到
severity: minor
blocking: 否 要有人刻意把符號連結的目標寫成 JSON 字串才會讓它被當成合法清單,不是照流程走會漏審的情形。
- spec 段落:做法 1(宣告檔存在的判法)與 S31、S34
引句:「那個路徑是一般檔案(不跟著符號連結走)。是符號連結、資料夾或其他種類,一律算讀不懂。」
- 我建了小 repo,實跑 `git cat-file -s <版本>:<路徑>`:
  - 資料夾回 64,是樹物件的大小,不是錯誤。
  - 符號連結回 4,是目標字串的長度。
  - 不存在的路徑回 `fatal: path ... does not exist`,退出碼 128。
  - 所以 `cat-file -s` 分不出「一般檔案、符號連結、資料夾」。
- 再用 `ln -s '{"paths":["src/Payments/**"]}' .lumos/rp2.json` 提交。`git show HEAD:.lumos/rp2.json` 直接印出 `{"paths":["src/Payments/**"]}`。
- 既有的 `_json_at_ref` 與 `_lumos_config_at_ref` 就是用 `git show` 加 `cat-file -e` 判的,符號連結會被當成讀得懂(狀態 ok)。照字面應是讀不懂,升 high。
- 設計只有 S31、S34 測工作目錄的符號連結,版本那邊沒有條款。
- 要讓字面成立,得用 `git ls-tree` 或 `cat-file -p` 看 mode(120000、040000、160000)。設計沒寫這一步。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:86781`、`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79613`

## b2 最自然的資料夾寫法 `src/Payments`(沒有結尾斜線)等寫法會通過檢查,卻永遠比不到
severity: minor
blocking: 否 設計已明講這份不處理(寫錯路徑拆到下一份),並有 REVISIT 排期。
- spec 段落:實務隱患最後一條,與做法 1
引句:「寫錯的樣式(例如拼錯資料夾名)這份看不出來:它永遠比不到檔,不會升級也不出聲;核可清單的人要自己對一次路徑。」
- 我把設計收的樣式抄 `_glob_first_match` 的邏輯(標準函式庫 `fnmatch` 加去掉開頭 `**/` 再試)實跑,以下樣式都無聲比不到任何檔:
  - `src/Payments`:有斜線、第一段沒萬用字元,照做法 1 全部過關。它只會比到一個叫 `src/Payments` 的檔案。
  - `src//Payments/**`、`src/../Payments/**`:設計沒擋連續斜線和 `..`。
  - `src/Payments/**/`:補成 `src/Payments/**/**` 之後,會被「中間雙星號」擋下。檢查是對的,但訊息會讓人困惑。
  - 開頭或結尾帶空白的樣式:`_config_glob_error` 只擋空白字串,不擋前後空白。
- 在提醒那份計劃上線前,這幾種寫法的專案會以為已宣告、其實完全沒守。設計靠核可者自己對路徑。
- 同一類還有:資料夾樣式比不到資料夾「本身」那個路徑。子模組已有交代。符號連結在 git 裡是 `src/Payments` 這個單一路徑,改指向別處時,`src/Payments/**` 也比不到,設計只提到子模組。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79613`、`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79020`

## b3 雙星號只准出現的位置,對 `***`、`**x` 與補斜線後的結果沒有講死
severity: minor
blocking: 否 只影響實作者怎麼寫檢查,不影響已定行為。
- spec 段落:做法 1
引句:「雙星號只准出現在開頭的 `**/` 與結尾的 `/**`,中間的(`src/**/Payments/**`)不收」
- `**/**`、`**/`、`**/**/x`、`src/Pay?ents/**`、`src/*/pay/**` 這些邊界,依設計其他句子可以推出結果:
  - 前三個被「去掉 `**/` 後要有斜線、第一段不含萬用字元」擋下。
  - 後兩個通過。
  - 實跑結果與這個推論一致。
- 沒講死的是:`src/Payments/***`、`src/Payments/**x`、`src/Pay**/x` 算過還是不過。
  - 這取決於實作用 `endswith("/**")` 還是「出現 `**` 的位置」判斷。
  - S28 沒有這幾個格子。建議補成條款或明寫「`**` 只准整段出現」。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79020`

## 已查過、無發現
- 樣式比對(實跑 `fnmatch` 加去 `**/` 再試):
  - `src/Payments/**` 不會誤中 `src/PaymentsOld/x.cs`。
  - `src/Payments/` 補成 `src/Payments/**` 後,深層檔、含空白、中文、換行的檔名都命中。
  - `**/Payments/**` 命中 `Payments/x.cs`(去掉開頭後的零層)與 `mod/a/Payments/X.cs`。
  - `src/*/pay/**` 命中 `src/a/pay/x.cs` 與 `src/a/b/pay/x.cs`(星號跨斜線),不中 `payroll`。
  - 大小寫照原樣不中(與設計一致)。
  - 檔名 NFD 與樣式 NFC,兩邊轉 NFC 後命中。
- 樣式檢查:
  - `**/`、`**/**`、`**/*.cs`、`**/*/pay/**` 按設計描述都會被擋。
  - `**/Payments/` 補成 `**/Payments/**`,合法。
- git 邊界(實跑):
  - `git diff --name-only -z --no-renames` 刪除與改名時新舊路徑都列出。
  - 只改權限(100644 到 100755)、型別變更、合併提交範圍都有列出。
  - 子模組只列子模組路徑本身,與設計一致。
  - 空樹 `^{commit}` 回 128,所以「空樹先判」的順序必要且成立。
  - 不存在的提交回 128,可分辨出 no-commit。
  - 孤兒歷史的 `merge-base` 回 1,與設計對應 no-common-ancestor。
- 讀不出時的豁免:
  - 改名時舊路徑(在程式資料夾)仍會被列出,不能靠改名把程式檔帶進卷證資料夾。
  - 豁免是字串前綴比對、區分大小寫,只在讀不出的分支才生效。主線那版的宣告無法被被審分支弄壞。
  - 不過 `_BOOKKEEPING_DIRS` 底下任何副檔名的檔(包括程式檔)都豁免,這是既有行為。
- 量的上限:
  - 200 筆樣式乘 1 萬個檔,共 200 萬次比對,約 0.8 秒。
  - 1.2KB 的重星號樣式乘 200 條只花 0.7 秒。
  - 12 萬字元的單一樣式比對也只花 0.4 秒。
  - 30 萬層的 `[` 會被當成 `RecursionError` 接住。
  - 沒有發現卡死或崩潰的輸入。
