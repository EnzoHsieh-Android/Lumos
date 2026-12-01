severity: clean

沒有「不一致而且會做出錯行為」的發現。四面的對照如下。網頁沒有逐頁重新抓,規格內容來自我已知的 RFC、Unicode 與 git 文件。

## 面 1:JSON 寫出(`_json_text_escaped`)
- **世界怎麼說**:
  - RFC 8259 §7 只要求跳脫引號、反斜線與 U+0000 到 U+001F。其餘字元可以原樣寫出,包括中文和 U+2028/2029。https://www.rfc-editor.org/rfc/rfc8259#section-7
  - 孤立代理字元在 RFC 8259 §8.2 屬於行為不可預期,多數剖析器會拒收或改寫。
  - JavaScript 在 ES2019 之後字串字面值才接受 U+2028/2029,JSON 本來就合法。
  - JSON Lines 只要求一行一個合法 JSON 值,換行用 `\n` 分隔,且內容不得含原始換行。https://jsonlines.org/
- **我們的做法**:
  - `json.dumps(ensure_ascii=False)` 已把 C0 跳脫。
  - 再把 `_PATH_SPECIAL_CATS`(Cc、Cf、Zl、Zp、Cs)換成 `\uXXXX`。這比規格嚴,是安全的超集。
  - 超出基本平面的 Cf(標籤字元 U+E00xx)經 `_j.dumps` 變成合法代理對,我跑 `json.dumps('\ud800a\u2028\U000e0041')` 驗過,輸出 `\ud800a\u2028\udb40\udc41`。
  - 孤立代理字元被改寫成 `\udXXX`,不留在檔裡。
- **結論**:一致。中文照原樣符合 RFC。要注意的是 indent=2 的排版換行保留,所以輸出是多行 JSON,不是 JSON Lines。這點專案只在 `--json` 與 `--write` 的整份物件用,不當 jsonl,所以不出錯。

## 面 2:終端控制碼
- **世界怎麼說**:
  - Trojan Source(CVE-2021-42574)建議跳脫或拒絕 Bidi 控制字元 U+202A–202E 與 U+2066–2069,它們都在 Cf。https://trojansource.codes/
  - Unicode UTS #55 另建議處理隱形字元與標籤字元(U+E0000 起,同為 Cf)。https://www.unicode.org/reports/tr55/
  - 終端跳脫序列要擋 C0 的 ESC、C1 的 CSI(U+009B),都在 Cc。
- **我們的做法**:
  - 基準類別 Cc、Cf、Zl、Zp、Cs 已涵蓋上述全部。
  - `hidden=True` 另加私用 Co、未指派 Cn、Default_Ignorable 與空白形的字元。
  - `wide=True` 把非基本平面字元寫成 8 碼 `\U`,避免和 `\u` 加 5 碼混淆。
- **結論**:一致,涵蓋夠。
  - JSON 路徑沒有跳脫 Co 與 Mn,例如變體選擇符 U+FE0F。它們不是終端控制碼,最多是視覺同形,不屬於會出錯的行為。
  - 同形字(homoglyph)是 Trojan Source 另一類攻擊,任何跳脫都擋不住,不在這個函式的職責內。

## 面 3:讀檔前判一般檔
- **世界怎麼說**:
  - POSIX `stat()` 會跟隨符號連結,`S_ISREG` 判的是連結指到的目標。https://pubs.opengroup.org/onlinepubs/9699919799/functions/stat.html
  - Python `Path.is_file()` 同樣跟隨符號連結。遇到權限或 OSError 會回 False,不丟例外。https://docs.python.org/3/library/pathlib.html#pathlib.Path.is_file
  - 判完再開檔之間有 TOCTOU 空窗。https://cwe.mitre.org/data/definitions/367.html
- **我們的做法**:
  - 專案的 `is_file()` 與 `S_ISREG` 用法一致,指向 FIFO 或裝置的連結會判成非一般檔,因此不會卡在讀取。
  - TOCTOU 在單人單機、AI 依序操作的工具裡不需處理,依審查說明這類併發題屬範圍外。
- **結論**:一致。

## 面 4:`git diff --numstat -z` 的路徑
- **世界怎麼說**:git-diff 文件寫明 `-z` 時路徑一律原樣輸出、不加引號,`core.quotePath` 只影響非 `-z` 的輸出。路徑是檔案系統給的原始位元組,不保證是 UTF-8。https://git-scm.com/docs/git-diff 與 https://git-scm.com/docs/git-config#Documentation/git-config.txt-corequotePath
- **我們的做法**:
  - `scripts/lumos:16639` 已用 `-z`,同時帶 `core.quotePath=false`,讀位元組後才解碼,避免 `\r` 被轉成 `\n`。
  - 解碼用 `errors="replace"`,檔名若不是 UTF-8,字串會失真成 U+FFFD。
- **結論**:一致。失真只讓罕見的非 UTF-8 檔名被當成帳本、卷證路徑時比對不到,是單人環境下可忽略的邊角,我也給不出會做出錯行為的具體場景,所以不列發現。
- 我想當場實測 `-z` 的行為,但臨時 repo 的 `git commit` 缺身分設定而中止,沒有跑成,所以這一面只靠文件。

臨時目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r5-世界-sonnet` 已用字面路徑刪除。

最嚴重 severity:clean;blocking 共 0 條
