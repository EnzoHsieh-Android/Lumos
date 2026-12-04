severity: major
**r2 邊界可執行審查結果(鏡頭:邊界可執行,sonnet 席)**

沒有改任何檔,沒建臨時目錄。以下 8 條都有開檔對照程式現況。

1. 放行小結的沒看提醒行,在多條放行早退路徑上整行不出,等於重現這份計劃要消滅的靜默
severity: major
blocking: 是(照字面做,會讓提醒在已知會走到的放行路徑上消失,主目的落空)
- spec 段落:〈範圍〉4 第一點。
- 問題:spec 只寫「判定那一步呼叫共用判斷、存進 `last_unseen`」,沒說插在 `_codeloop_guard_verdict` 的哪個位置。這個函式在算到新增告警閘(步驟 3.6)之前,有好幾個直接放行的 return:
  - 新分支首推時 `_lens_push_base` 算不出起點,回「放行」(file: `scripts/lumos:86540`)。
  - pitfalls 失敗,回 `_fin(pf_fail)`(file: `scripts/lumos:86574`)。
  - 取不到 HEAD、算不出 merge-base。
- 重現:C# 專案推送,hook 帶 `--keep-going`,pitfalls 子程序回非零 → 走 `return _fin(pf_fail)` → `last_unseen` 保持開頭清空的 None → `_cl_say_ok_extras` 不印 → 推送判定印「OK」,什麼都沒說。
- 缺漏:把計算放在這些早退之前會遇到另一個問題。全零起點還沒被改寫成真起點(file: `scripts/lumos:86531`),會得到「算不出來」。spec 沒選這兩個位置中的哪一個,也沒要求在放行早退路徑上補印。
- 另一個浪費:`code-loop pass` 的 `mech_only` 路徑也呼叫這個函式(file: `scripts/lumos:76722`)。照字面它會多跑 3 次 numstat 卻不印。
引句:「判定那一步(`_codeloop_guard_verdict`,手上有專案根與範圍)呼叫共用判斷」

2. S4 要求「每行不超過一百字」,但現有的新增告警閘行與算不出來那行照字面做會超過
severity: major
blocking: 是(S4 照字面寫成測試,會對真實輸出紅,或只能拿短的假輸入驗而變空殼)
- spec 段落:〈範圍〉5 與 S4。
- 問題:〈用詞〉只替「沒看提醒行」定義了一百字上限,做法是限制副檔名種數。S4 卻把這個上限套到六種輸出,包括沿用既有程式印的行。
- 重現(1):env-unavailable 行是 `_cl_say_lint_ok` 照 `_bits` 串出來的。帶「跑了 2 條檢查命令」「作弊比對看過 Kotlin/Java 的改動(從 12 碼起算)」「自動放行並記帳(2 條命令跑不出可解析的結果(工具沒裝/逾時/拉不到規則))」三段時,我數出來 110 字(file: `scripts/lumos:87514`)。
- 重現(2):「算不出來(原因)」那行的原因來自 `_sc_changed_files` 的 `範圍 {git_range} 算不出來`(file: `scripts/lumos:17155`)。hook 傳的是兩個 40 碼 sha,整行約 105 字。
- 缺漏:spec 沒有規定任何截斷機制,也沒說要不要改既有行的內容。
引句:「斷言都穿得過、每行不超過一百字」

3. S6 的驗證 grep 在改動之前就已經過,是空驗
severity: major
blocking: 是(這條條款擋不住「手冊與 `_TG_LIMITS` 其實沒改」)
- spec 段落:S6 與預期值表 S6。
- 問題:驗法是「手冊與 `_TG_LIMITS` 有『沒看』或『沒比過』字樣」,這是兩個檔的聯集,而且是 grep 任意出現。
- 重現:對現況跑 `grep -c "沒看" skills/lumos-project-notes/commands/06-代碼審與推送.md`,結果是 2。命中的是不相干的「沒看過表態」(file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:15`)。手冊沒改也會過。
- 補充:表裡寫「兩處都有」,但 grep 的寫法達不到。S6 也沒有限定在 `choice-points` 與 `test-guard --json` 那兩列和 `_TG_LIMITS` 第一條。
引句:「合併後 grep 代碼審與推送手冊和 `_TG_LIMITS`」

4. 「刪檔只算進作弊比對」對二進位檔做不到,因為 `_sc_changed_files` 的回傳沒有狀態
severity: minor
blocking: 否(只有二進位檔被刪才會誤算;一般 `.cs` 文字檔不受影響)
- spec 段落:〈用詞〉沒看的檔 選擇點、S3。
- 重現:一支被 `.gitattributes` 標成 `-diff` 的產生碼 `.cs` 被刪 → numstat 印 `-\t-` → 回傳元組 `(path, la, ld, binary, old)` 的 binary=True,看不出是新增還是刪除 → 依「新增行數大於 0,或二進位」被算成有增行 → 選擇點與新增告警閘都把一次刪除算成沒看。這跟 S3「刪檔只算進作弊比對那一格」矛盾。
- file: `scripts/lumos:17155`
引句:「新增行數大於 0,或二進位」

5. 帶改名與改動的檔會被算進選擇點與新增告警閘,與 S3 的字面矛盾;改名時測試/正式碼看新舊哪條路徑也沒定
severity: minor
blocking: 否(S3 寫成純改名的測試就過,只是文字不精確)
- spec 段落:S3、〈用詞〉改動清單、沒看的檔。
- 重現(1):`Svc/A.cs` → `Svc/B.cs` 並加 3 行 → numstat 的 la=3 → 照「有增行」口徑被算進選擇點與新增告警閘。只有零改動的純改名才不算。
- 重現(2):`Tests/FooTests.cs` → `Foo.cs`(把測試改名成正式碼,典型作弊手法)。依新路徑判是 main,依舊路徑判是 test。spec 沒定。既有 `_tg_test_file` 的慣例是記在原本那支測試檔(file: `scripts/lumos:58126` 附近);`_sc_changed_files` 回傳的 5 元組兩個路徑都有,實作者要自己選。
引句:「改名與刪檔只算進作弊比對那一格」

6. 新判斷呼叫 `load_platforms` 會多印既有的 ⚠ 警告,與「不重複印」矛盾;副檔名比對的大小寫與取法沒定義
severity: minor
blocking: 否(只是多印 stderr 與一種邊界誤判;`rc` 不受影響)
- spec 段落:〈用詞〉測試平台宣告、宣告的程式語言。
- 重現(1):`platforms` 某項的 `root` 指向不存在的目錄 → `load_platforms` 自己印「⚠ 平台 … 的 root 不存在」(file: `scripts/lumos:6548`)。`test-guard` 原本根本不載入平台,因此它的輸出會多出這行。這行也不含「提醒」,hook 轉印會濾掉。
- 重現(2):`exts` 被設成字串之外的非陣列值時,`_apply_test_overrides` 印警告後沿用內建 exts,宣告照樣成立。
- 重現(3):副檔名的取法與大小寫 spec 沒寫。`Legacy/Foo.CS` 若用 `Path.suffix` 對 `{".cs"}` 比,就永遠不算沒看。`_nodehome_code_kind` 區分大小寫,`_testmap_ext` 卻轉小寫(file: `scripts/lumos:51676`、`scripts/lumos:70019`),兩套慣例會分歧。
引句:「設定壞掉的提醒照舊由原本讀設定的地方印,這裡不重複印」

7. 「自動放行三種」與 env-unavailable 重疊,S4 造不出獨立的第三種;共用判斷沒有名字,S3 的「換成會丟例外的替身」寫不出
severity: minor
blocking: 否(實作者可自行補名字、少測一種,不影響行為)
- spec 段落:〈範圍〉5、S3、S4。
- 重現(1):`_lint_new_autopass` 把狀態設成 env-unavailable(file: `scripts/lumos:47071`);`_lint_new_classify` 也是這樣處理環境不可用(file: `scripts/lumos:46886`)。有「自動放行並記帳」字樣的放行行都是 env-unavailable 行的內容,不是獨立的行。`warn` 狀態的行本來就以「提醒:」開頭。
- 重現(2):〈範圍〉1 只說「一支函式」,沒給識別名。S3 要把它「換成會丟例外的替身」,而且三道各呼叫一次,spec 沒說替身要在第幾次呼叫丟例外。
- 補充:選擇點那格「不在 `choice.skip_dirs` 的檔」沒指定函式。真正的實作 `_choice_skip_dirs_at` 只收 `<模組路徑>/src/<source set>`(file: `scripts/lumos:80804`),`.cs` 幾乎不會被排除。
引句:「新增告警閘 not-checked、env-unavailable、自動放行三種」

8. 效能與驗收的遺漏邊界
severity: minor
blocking: 否(沒有已知會出錯的路徑,只是承諾與驗收沒覆蓋)
- spec 段落:〈實務隱患〉效能、〈驗收條款〉。
- 重現(1):效能一條只算「多三次 numstat」。測試檔判法還要 `_nodehome_layout(全樹路徑)`,也就是 `ls-tree -r` 整棵樹,而且三道不共用。另外 `_tg_start` 內有 `_lens_fork_point`(file: `scripts/lumos:57294`)。這兩項都不在 20 秒預算裡,也不在效能一條的計算裡。大型 monorepo 上 `ls-tree` 逾時會讓每次推送都印「算不出來」。
- 重現(2):驗收條款與預期值表沒有逐字覆蓋下列極端輸入。
  - 空樹起點(新專案首推且沒有主線時,作弊比對的起點就是空樹)。
  - 逾時剛好卡 20 秒。
  - 二進位檔。
  - 檔名含換行。
  - 只刪檔、只改名。
  spec 對這些都有行為宣稱,例如「算不出來」「改名有新舊兩個路徑」,但沒有一列預期值能驗。
- 補充:天花板那條「沒有測試平台宣告的專案不唸(維持現狀的靜默)」是已承認的風險,卻沒有回頭條件。依 CLAUDE.md 鐵則 4 該搬成 `REVISIT` 行,現在 `REVISIT` 只管噪音。
引句:「效能:推送判定多三次 `git diff --numstat -z`(三道範圍不同,不共用),每次上限 20 秒」

**已讀,無 finding 的部分**:〈白話〉、〈為什麼〉、〈依據來源〉、〈回退〉。已核對的事實如下:
- hook 轉印樣式確實是 `提醒|受波及合約測試|表態閘|安全證據`,且 stdout 與 stderr 合併後才過濾(file: `scripts/hooks/pre-push:687`)。
- 新增告警閘 clean 行確實會被濾掉。
- `load_platforms` 無設定時回 csharp-xunit 預設。
- `_sc_changed_files` 的 `-z`、改名、`nfc` 處理與 spec 描述一致。

最嚴重 severity: major;blocking 共 3 條(第 1、2、3 條)。
