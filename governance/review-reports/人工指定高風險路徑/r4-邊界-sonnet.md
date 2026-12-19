severity: major

## b1 列改動檔名沒帶 `--ignore-submodules=none`,專案設了 `ignore = all` 時子模組更新不會被列出
severity: major
blocking: 是 設計明文承諾「寫那個路徑本身就守得住子模組」,但在常見設定下照字面實作會整條失效,該升 high 的推送靜默判成 standard。
- spec 段落:〈做法〉3,與〈不做〉子模組那一條
引句:「要守子模組就把那個路徑本身寫成一條」
- 設計沿用殘留分級的 `git diff --name-only -z --no-renames`,沒有加 `--ignore-submodules`。
- 我在臨時 repo 實跑:`libs/pay` 是子模組,宣告寫 `libs/pay`,提交把子模組往前推一格。
  - 預設,`git diff --name-only -z --no-renames HEAD~1..HEAD --` 印出 `libs/pay`。
  - `.gitmodules` 加 `submodule.libs/pay.ignore = all` 後,同一條指令印出空。
  - `git config submodule.libs/pay.ignore all`(`.git/config`)或 `-c diff.ignoreSubmodules=all` 也是空。
  - 加上 `--ignore-submodules=none` 後,三種設定下都印出 `libs/pay`。
- 這是樹對樹的比對,設定照樣生效。`ignore = all` 是常見的整理工作區的寫法,不需要蓄意偽造。
- 照字面實作後,宣告了子模組路徑的專案推進子模組,名單裡沒有那個路徑,不命中也不出聲。
- 同一支共用函式也是殘留分級在用,所以〈做法〉3 抽函式時順手加旗標,兩邊一起修。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81511`(現有那一行沒有該旗標)

## b2 空樹起點時宣告檔必在差異裡,〈做法〉4「改清單」會蓋掉〈做法〉5 的「空清單不升」,S9 第三組與 S19 因此跟字面衝突或空轉
severity: minor
blocking: 否 結果是多升(偏安全),場景窄,但條款預期值與機制字面互相矛盾。
- spec 段落:〈做法〉4、5,預期值表 S9、S19
引句:「這一條不看清單內容、也不看讀的是哪一版。第一次建立清單的那個分支因此也是 high。」
- 真實的孤兒歷史首推,範圍起點由 `_push_range_start`、`_push_no_mainline` 算成空樹(全 0 從空樹算)。我實跑 `git diff --name-only -z --no-renames 4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD --`,清單內每一支檔都會列出,宣告檔也在內。
- 照〈做法〉4 字面,只要宣告檔存在,哪怕是空清單,`list_changed` 就成立、一律 high。
- 這跟〈做法〉5「清單是空的,不升」、S9 第三組「終點版宣告是空清單 → standard」矛盾。除非測試手造不含宣告檔的範圍,真實首推走不到。
- S19 預期「tier high;理由含『敏感路徑』」。空樹範圍下「改了敏感路徑清單」本身就含這四個字,所以「照終點版清單逐條比」這條路壞掉,S19 也照綠。
- 〈做法〉4 也沒講命中與改清單同時成立時理由句怎麼接(S19、S4 都會同時成立)。
- 建議:S19 的斷言要改成不靠「敏感路徑」四字,例如命中檔名要出現在理由裡,或 `hits` 非空。同時要講空樹範圍下改清單與空清單誰優先。

## b3 版本路徑的預檢順序沒寫死,子模組會落進 git 讀不出;預期值表沒有子模組與資料夾的格子
severity: minor
blocking: 否 多數情形最後仍升 high,但走的是錯的分支、理由句也不對。
- spec 段落:〈做法〉1
引句:「讀版本時先用 `git ls-tree` 拿那個路徑的種類與物件編號、再用 `git cat-file -s` 看大小」
- 我實跑:子模組的 ls-tree 印 `160000 commit <sha>`。對那個 sha 跑 `git cat-file -s` 回 rc=128(`could not get object info`),因為子模組的提交不在上層庫。資料夾與符號連結則照樣回大小(rc=0)。
- 設計只在下一段說「用 ls-tree 的模式判」,沒說模式要先於 `cat-file -s`。照段落順序實作,子模組會被判成 git-failed,走〈做法〉5 的終點版回退,不是「讀不懂」。
- 預期值表 S31 只列符號連結,沒有子模組格,也沒有資料夾格,所以沒測試會抓到。
- 建議:寫明「模式不是 100644 或 100755 就直接算讀不懂,不跑 `cat-file -s`」,並在 S31 補子模組與資料夾兩格。
- 另一個小點,S21 第三組(分解形式的 `src/付款é/A.cs`)在 macOS 上造不出來。預設 `core.precomposeunicode=true`,我把檔名用 NFD 寫進檔案系統,`git add` 後 `git ls-tree` 印出來已是 NFC。要造得改用 `git update-index --cacheinfo` 或 fast-import,或明講只在 Linux 跑。

## b4 只擋 `..` 這一段,單點 `.` 這一段與其他語法字元的樣式被接受卻永遠比不到檔
severity: minor
blocking: 否 不會誤升,只是寫錯的清單靜默失效,〈實務隱患〉已承認這類風險。
- spec 段落:〈做法〉1
引句:「連續斜線、`..` 這一段、開頭或結尾帶空白的也不收」
- 沒列入的有:`src/./Payments/**`(中間的單點 `.`)、`src/Payments/.`、`!src/Payments/**`、帶大括號的樣式。
- git 路徑永遠不含 `.` 這一段。我拿 `fnmatch` 對 `src/Payments/a.cs` 比 `src/Payments/**/` 回 False(補成 `/**` 後變中間雙星號,會被擋),這類寫法同樣比不到。
- 照字面實作,這幾種過得了樣式檢查,也不出聲。
- 建議:至少把 `.` 這一段與 `!` 開頭併進「不收」。

## 已查過、無發現
- `fnmatch` 實際行為與〈做法〉3 描述一致。
  - 星號會跨斜線。
  - `src/Payments/**` 比得到 `src/Payments/` 與底下任意深度,比不到 `src/Payments` 本身,也比不到 `src/payments/`(大小寫分)。
  - `**/Payments/**` 同時比得到 `Payments/X.cs` 與 `mod/a/Payments/X.cs`。
  - 檔名含換行也比得到。
  - `src/Payments/**/` 與 `src/Payments/**/**` 比不到任何東西,但正規化後屬中間雙星號,會被擋,所以不構成漏洞。
- 量上限的成本:2M 組(檔數乘樣式數)對 200 條實測約 1.06 秒,乘上三到四個程序可接受。多星號樣式對 4000 字元路徑在 0.2 毫秒內結束(3.14 的 `fnmatch` 沒有回溯爆炸)。
- `git diff --name-only -z --no-renames` 各情形都正確。
  - 改名會同時列新舊兩路徑,只改權限(模式)也會列,檔名含換行、雙引號、非 ASCII 時用 `-z` 原樣印出。
  - 型別改變(檔變符號連結)只列一次。
  - 空樹全名的範圍可用;縮寫的空樹 `4b825dc..HEAD` 會直接 `fatal: bad revision`,但缺口不在這裡:呼叫端傳的是完整常數。
- `git ls-tree HEAD -- .lumos/risk-paths.json` 對一般檔印 `100644 blob`,符號連結印 `120000`,`.lumos` 是資料夾時印 `040000 tree`。這三種的模式判法成立。
- S9 第四組(深度 1 的淺層複製再單獨抓主線)造得出來:`git merge-base` 回 rc=1,`git rev-parse --is-shallow-repository` 回 true。
- S31、S38 的特殊檔名,以及 S15 的 U+2028、U+3164 檔名,在 macOS 上造得出來。
- `_json_at_ref(strict=True)` 對非 UTF-8 的解碼錯誤(`UnicodeDecodeError` 屬 `ValueError`)與超深巢狀(`RecursionError`)都有接,BOM 也會剝掉。
- 我的臨時目錄 `/tmp/lumos-seat-work/人工指定高風險路徑/r4-邊界` 已用字面路徑刪除。
