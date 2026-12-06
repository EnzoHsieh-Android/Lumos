severity: minor

審查範圍是 `r2-pack-L2.patch`(程式本體),修補鏡頭用 07e659930 對 beffb40f6。我把兩版的 `scripts/lumos` 取出放在臨時目錄,用同一個輸入各跑一次。C# 規則包用真的 ast-grep 掃。臨時目錄已用編排者給的那行指令刪掉。

## Findings

**1. 只改名或只改權限位元的 UTF-16 `.cs` 檔,會被當成「改到正式碼、沒檢查」**

- 輸入:把一支 UTF-16 的 `src/u16.cs` 純改名成 `u16moved.cs`,另一支 `src/new16.cs` 只做 `chmod 755`。
- 路徑:`git diff --numstat -z` 對這兩種都印 `-\t-`,所以 `_sc_changed_files` 把它們標成二進位。`_choice_binary_changed` 把它們收進 `binary`,接著它們走過路徑判法,再被 `_choice_decode` 判成不是 UTF-8,進 `bad_enc`。
- 後果:`_choice_spec_required` 會用 `unread = [… bad_enc, no_diff]` 把它們算成「改到正式碼」,這支檔就會觸發選擇點要求。內容完全沒變,卻被要求處理。
- 歸因:有證據的原有漏查,不是這輪修補造成的。
- 兩版對照:兩版的 `_choice_binary_changed`、`no_diff`、`_CHOICE_NO_DIFF` 出現次數都是 12,沒有差別。
- 重現:`git diff --numstat -z HEAD~1 HEAD` 的輸出是 `'-\t-\tsrc/new16.cs\x00-\t-\t\x00src/u16.cs\x00src/u16moved.cs\x00'`。

引句:「C# 編譯器吃得下 UTF-16,git 卻把它當二進位:取改動段落的 _kt_sit_hunks 拿不到任何增行,不另外問這一次就整支靜默。」
file: `scripts/lumos:83000`
severity: minor
blocking: 否

其餘主動找洞的項目都沒有失敗場景,所以不報:`_choice_sg_run` 的 RSS 監看、`_ChoiceTableBroken` 的接法、`--blame-hang-dump-type` 檢查、CRLF 共用寫檔、非 ASCII 與空白檔名。

## Manifest 逐條判定

4 條都是誤報。

- `_kill_src_read`(28388)、`_kill_src_write`(28399)、`restore`(31071)、`_choice_sg_rss`(83066)四處都是 `with open(...)`,離開區塊就關檔。
- 28399 與 31071 用 `"wb"` 開檔就地截斷再寫,所以寫到一半崩潰會留下空檔。改動前的 `open(t, "w")` 也一樣,而且還原路徑另有 git checkout 與內容比對守著。這不屬於 handle 隱患。

## 三問

**1. 原問題的修復效果**

這幾條我在兩版跑同一個案例,修前和修後結果不同。

- **G2(平方字串剝除)已修復**:`_cs_strip_spans` 吃 `'@'*200000`、`'$'*200000`、`'$@'*100000`。修前三個都超過 20 秒被我的逾時中止,修後 0.004 到 0.005 秒。`'"'*200000`、`"'"*200000`、`'@"'*50000`、`'/*'*100000`、`'"""'*50000` 兩版都線性,各約 0.004 到 0.08 秒。
- **G9(整檔 CRLF 寫回)已修復**:對 `a\r\nb\r\n` 讀入、改一個字、寫回,修後得到 `X\r\nb\r\n`,逐位元組只差改動處;帶 BOM 的 CRLF 檔(`\xef\xbb\xbfa\r\nb\r\n`)與沒有結尾換行的 `a\r\nb` 也保留 CRLF。修前的寫法一律寫成 LF,這是從修前程式碼讀出來的,沒有另外跑修前版本。
- **G1(帶引號的 dump-type)**:這個檢查靠 `r1fix` 測試套的 65 個案例,全過。我沒有另外對修前版本跑。

**2. 修補處的正常、錯誤與相鄰呼叫路徑**

這幾條在修後版本成立。能跟修前對的,我跑了同一個輸入;對不了的,我在下面講明原因。

- **Kotlin 路徑沒變(preserve,差分實測)**:我用 30000 個隨機運算元字串,對修前和修後各跑 `_choice_top_level`、`_choice_top_prec`、`_choice_atomic`、`_choice_ctx_safe`、`_choice_excluded` 的 Kotlin 呼叫,結果零差異。
- **混用換行與落單 CR 照舊寫成 LF(preserve)**:輸入 `a\r\nb\nc\r\n` 與 `a\rb\r`,修後得到 `X\nb\nc\n` 與 `X\nb\n`。這個結果跟舊的文字模式寫法一致。這一條沒有逐字比對修前版本的輸出。
- **檔名含 `"`、Tab、換行(實測)**:`_kt_sit_bad_name_exts` 在 `exts=(.kt,.cs)` 時只列出有問題的副檔名。只含 `.kt` 與只含 `.cs` 的情況也各自正確。檔名含空白或中文時 `_kt_sit_hunks` 不會誤擋,實測有被收進改動清單。
- **UTF-16、Big5、BOM+CRLF 檔(實測)**:`_choice_changed` 對 Big5 檔、UTF-16 有 BOM 與無 BOM 的檔、整支刪掉的 UTF-16 檔,都照預期處理,沒有崩潰也沒有靜默漏掉。BOM+CRLF 的檔正常掃到。這一條沒有拿修前版本對照。
- **真 ast-grep 掃 C#(實測)**:我用真的 ast-grep 掃了 15 種輸入,包含 `?.` 換行、`/*註解*/?.`(正確回「不挑」)、`??=`、原始字串 `"""…"""`、逐字字串、內插字串、`@class`、中文識別字、單行檔、空檔。每種都產出預期的列號和編輯。
- **RSS 監看(實測)**:用 python 子程序吃 400MB、上限調成 200MB,0.22 秒被收掉並丟 `_ChoiceUnverifiable`。逾時路徑與 `timeout=0` 都回 None。stderr 接 DEVNULL,所以沒有管線塞滿的死鎖。
- **超大輸入**:2000 行以上的 `||` 長鏈會被 `_lint_wt_fsize_cap` 的寫檔上限先擋下,回報「ast-grep 掃描回 -25」並記成沒檢查到,沒有卡住或吃光記憶體。我沒有量到 RSS 上限真的先觸發的輸入,所以那個 1GB 上限在這個機器上沒被實際撞到。
- **綁定名取方法段**:`_classify_test_refs` 與 `_judge` 對 `OrderTests.計算總額` 的方法段切法互相一致,我讀程式碼推得,沒有另外跑。

**3. 新發現的同一案例兩版結果**

只有 finding 1,兩版相同,歸因已寫在上面。沒有任何發現被我歸為修復回歸。

## 圖譜鏡頭

- **guard-kill 兩條 INVARIANT(rc 優先序、`--json` 純度):不影響。**
  - 共用寫檔改成 `_kill_src_read/_kill_src_write` 只換讀寫方式,沒動判定與 rc。
  - `_situation_rule_kill` 新增的列印走人裁指令的 stdout,不在 `guard kill --json` 的輸出路徑上。`_choice_changed` 的提醒走 stderr。
  - `UnicodeDecodeError` 的接法限制在 C#(`strict_utf8`),Kotlin 照舊往外丟,對得上 `t_kill_recipe_check_matches_guard_kill` 的既約。
- **kotlin規則包、bound-tests-gate、lumos-cli-read、lumos-cli-lifecycle、design-loop、測試假綠形態:不影響。** 我只看到這個 diff 增加對 `.cs` 的分流和新的環境變數,Kotlin 的行為在差分測試裡沒變。這幾篇宣稱的合約(search 排除規則、re-inject、處置閘、還原翻紅釘)在這個範圍沒有被碰到的程式碼。
  - bound-tests-gate 那條合約有牽到 `_classify_test_refs`:修後的取方法段在非 C# profile 下與修前等價。這是我讀 `_test_ref_method` 推的,沒有跑修前版本。
- **新增殘留:沒有。** `r2-snapshot.patch` 裡 `residual-ask` 只出現一次,在 `.lumos/config.json` 的說明文字(第 12824 行)。`governance/residual-index.json` 不在這份 diff 的檔案清單裡,`docs/.governance-log.jsonl` 有新增行但我抽看的 10 筆都是 `spec-gate` 與 `design-loop`。所以不存在「換編號或改字重問」的殘留問答。這是抽樣結論,不是逐行比對全部新增行。

## 沒驗到的範圍

- `T`、`C`、`D` 三包(測試、筆記、文件)與型錄、規則包 YAML。
- G3、G4、G5、G6、G7、G8 的 repair 與 preserve 對照沒有各自拿修前版本跑一次,只確認 65 個 `r1fix` 測試全過。
- 文件類 i1 到 i6 沒有核對。
- 合併快篩 `_kill_merge_apply` 對非 UTF-8 C# 檔只抓 `OSError`,這個路徑是否走得到 C#,我沒追到底。

最高嚴重度:minor。
