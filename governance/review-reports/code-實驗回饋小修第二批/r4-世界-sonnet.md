severity: clean

世界鏡頭四面都查完,沒有「不一致而且會做出錯行為」的發現,所以沒有 `## W` 條目。

## 面 1:輸出編碼

- **查了什麼:** Python `json.dumps` 預設的 `ensure_ascii`。我本機實測 `json.dumps(['\ud800\u2028\x1b'])`,輸出 `["\ud800\u2028\u001b"]`。孤立代理字元、U+2028 和 ESC 都成了 `\uXXXX`,所以帳檔一行一筆。
- **`_kill_esc` 涵蓋範圍:** `_PATH_SPECIAL_CATS = Cc/Cf/Zl/Zp/Cs`(`scripts/lumos:5486`)。ANSI/OSC 的 ESC(0x1b)和 8-bit C1 控制字元都在 Cc。雙向覆寫與 tag 字元在 Cf,孤立代理字元在 Cs。
- **stderr:** 擋下訊息也走 `_seat_check_line(stream=…)`,所以 stderr 同樣被整行跳脫。
- **終端編碼:** 我沒有另外查 Python 官方文件。這個專案所有輸出都是中文,若在非 UTF-8 的終端(如 Windows 主控台、ASCII locale)印 CJK 會 `UnicodeEncodeError`。這是本 repo 既有的普遍前提,不是這次 diff 新增的,所以不列。
- **結論:** 一致。「JSON 用 `ensure_ascii`、文字整行 `_kill_esc`」是業界常見做法。我沒有找到被漏掉且會出錯的寫出點。

## 面 2:`git diff --numstat -z` 格式

- **官方文件:** https://git-scm.com/docs/git-diff
- **非改名紀錄:** `<added>\t<deleted>\t<path>\0`。路徑原樣輸出、不加引號,所以可以含 TAB。
- **改名/複製紀錄:** `<added>\t<deleted>\t\0<舊路徑>\0<新路徑>\0`,第三欄為空。
- **二進位檔:** 兩欄都是 `-`。
- **本機驗證:** 我建了路徑為 `a<TAB>b.py` 的檔,實際輸出 `1\t0\ta\tb.py\0`。
- **對照結論:** 一致。`t.split("\t", 2)` 把前兩欄當計數、其餘整段當路徑,符合規格。三欄且第三欄為空時走改名分支,下兩個 NUL 欄位當舊、新路徑,也符合。複製的格式與改名相同。
- **未證實的假設:** 這次沒有逐字核對 diff 裡的 `-z` 旗標有沒有一路帶到 git 呼叫,我只讀了解析端。

## 面 3:Robolectric `@Config`

- **來源:** https://raw.githubusercontent.com/robolectric/robolectric/master/robolectric/src/main/java/org/robolectric/plugins/DefaultSdkPicker.java
- **`configuredSdks` 的判斷順序:**
  1. `minSdk` 或 `maxSdk` 有設就取範圍,範圍優先於 `sdk`。
  2. 沒有 `sdk` 值就只取目標版本。
  3. 有 `sdk` 值就逐個解碼取對應版本。
- **空集合的條件:** 只有一邊有設而範圍反了(`rangeMin > rangeMax`)才回空集合。兩邊都設且反了,`sdkRange` 會丟 `IllegalArgumentException`,不是空集合。
- **`sdk` 不支援的版本:** `DefaultSdkPicker` 本身不做範圍檢查,直接 `sdkCollection.getSdk(...)`。計劃寫的「`RobolectricTestRunner.getAndroidSandbox` 的 `verifySdk` 讓測試失敗」那一段,我沒有取到該檔,判不準。
- **對照結論:**
  - 「`sdk` 本身不造成跳過、`minSdk`/`maxSdk` 單邊反範圍才一個版本都不排」與原始碼一致。
  - `@Config(sdk=intArrayOf(33), minSdk=33)` 被列為候選,也符合「範圍優先於 `sdk`」。
  - 計劃〈天花板〉承認的跨行漏報和 `val minSdk` 多報是逐行比對的已知邊界,不是依據不一致。
  - 計劃寫的「兩邊都設且反了」沒有特別處理。實際會丟例外讓測試失敗,不是跳過,多列為候選屬保守,不是錯行為。

## 面 4:空樹與縮寫

- **SHA-1 空樹:** `git hash-object -t tree /dev/null` 得 `4b825dc642cb6eb9a060e54bf8d69288fbee4904`,與 `_EMPTY_TREE_SHA`(`scripts/lumos:66453` 與 `:76058`)一致。
- **SHA-256 空樹:** 在 SHA-256 repo 實測是 `6ef19b41225c5369f1c104d45d8d85efa9b057b53b14b4b9b939dd74decc5321`。在那種 repo 用寫死的 SHA-1 值做 `git diff` 會得到 `fatal: ambiguous argument … unknown revision`(rc128)。
- **為什麼不列成發現:** GitHub 目前不支援 SHA-256 repo,而且這是單人工具、推送閘本來就從 SHA-1 的空樹開始。我找不到會觸發的實際場景,所以降級為不列。
- **縮寫解析:** `4b825dc^{commit}` 在 SHA-256 repo 解不到(rc1)。這讓 `_range_start_sha` 先試提交、解不到才認空樹前綴的順序成立。git 的縮寫最短是 4 碼,程式取 7 碼以上的前綴,比 git 下限保守。
- **結論:** 一致。

最嚴重 severity:clean;blocking 共 0 條

臨時目錄已用字面絕對路徑刪除。我沒有啟動背景程序,所以沒有要等的。派工詞提到的鎖檔 `…0e202e42….json.warming`,我沒有碰。
