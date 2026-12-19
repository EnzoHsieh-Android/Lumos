severity: major

## 逐節結論
- 〈白話〉〈量測〉〈不做〉〈回退〉〈依據來源〉:已讀,無發現。
- 〈現況〉:只有一處講得太滿,見 b7。
- 〈做法〉1 至 9、〈驗收條款〉、〈預期值表〉、〈實務隱患〉:發現見 b1 至 b9。
- 派工附的節點:
  - `slim-install`、`slim-uninstall`、`lumos-cli-lifecycle` 的合約講的是 CLAUDE.md sentinel 的注入、備份與還原。這份設計只動分級函式、`anchor verify` 和 `_anchor_files_for`,不碰這些路徑,判不影響。
  - `design-loop` 的處置閘合約管審材格式。這份設計不改它,判不影響。
  - `pitfalls-code-loop` 的 ★RISK★ 內文我沒逐行讀,⚠ 無法判斷。本份只確認這份設計會改它管的分級函式。

## b1 讀不到版本時悄悄當成沒宣告
severity: major
blocking: 是,不改的話淺層複製與缺物件的環境會無聲漏審,而 spec 以為自己會升 high。

- 段落:〈做法〉5。
- 輸入:淺層複製(CI 預設 depth 1)。本機沒有 main,原因碼是 no-mainline,要讀的「起點」那個提交物件不存在。
- 照字面:spec 第三條要這種情形走「git 失敗」而升 high。實際上 `_lumos_config_at_ref` 只有在 git 跑不起來或逾時(回 None)才回 git-failed。
- 物件不存在時,`git show` 與 `git cat-file -e` 都回 128,被歸成 `missing`,也就是第一條的「沒有宣告檔,不升、不出聲」。

引句:「讀那一版時 git 失敗、或原因碼是 no-common-ancestor、git-failed:改看範圍終點那一版」

file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79649` 該函式只在 `there is None` 時回 git-failed,`returncode != 0` 一律回 missing。
file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:86193` `_mainline_ref` 只認 main 或 master,淺層複製常常兩個都沒有。
實測:在 `/tmp/lumos-seat-work/人工指定高風險路徑/邊界-sonnet/shallow` 對缺失的提交跑 `git cat-file -e <sha>:.lumos/risk-paths.json`,回 128。

## b2 宣告壞掉時全專案每次推送都升 high,而且沒有合併前的驗證
severity: major
blocking: 是,不改的話一條常見的壞樣式就會讓整個專案卡在最高級,連修復推送也被卡。

- 段落:〈做法〉1、5、〈驗收條款〉S8。
- 輸入:宣告檔寫了 `**/Payments/**`。這是 CODEOWNERS 風格,最自然的寫法,第一段是萬用字元,被「第一段不含萬用字元」那道擋掉。
- 照字面:整份算讀不懂,升 high。
- 第一,條文沒限定要有程式檔改動。只改文件、甚至空範圍(起點等於終點)也是 high,原本會是 light。
- 第二,版本讀的是分岔點。修這支檔的分支自己不受修正管,修復推送本身也是 high,要先過代碼審迴圈或 `code-loop skip`。
- 第三,宣告檔進主線之前沒有任何寫入端驗證。〈做法〉10 只有說明文字,所以壞檔是合併後才發現。

引句:「要讀的那一版有檔但讀不懂:升 high,理由句說敏感路徑宣告檔讀不懂、當成改到。」

file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79635` 現有 `_arch_targets_config` 的寬度判斷會拒絕第一段含 `*`、`?`、`[` 的樣式。

## b3 星號跨斜線,中間的 `**/` 不能匹配零層資料夾,而且對不到時抓不出來
severity: major
blocking: 是,不改的話照 spec 自己的依據(CODEOWNERS)寫樣式的人會漏列敏感檔,且沒有任何提醒。

- 段落:〈做法〉3 與〈依據來源〉。
- 輸入:宣告 `src/**/Payments/**`,改動 `src/Payments/X.cs`。
- 照字面:比不中,tier 不升。同一條樣式對 `src/a/Payments/X.cs` 卻會中,所以不是整條死樣式,〈做法〉6 的比不到提醒不會出聲。
- 實測:`src/**/*.cs` 對 `src/X.cs` 也是 False。
- spec 只說用 `_glob_first_match`,沒有說明它的語意,實作者與使用者都會照 CODEOWNERS 理解。

引句:「GitHub CODEOWNERS 用路徑指定敏感區要誰審,而且合併請求讀的是基底分支上的那一份」

file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79020` `_cochange_excluded` 只特別處理開頭的 `**/`,用的是 stdlib `fnmatch`。

## b4 資料夾寫法、大小寫與子模組在比對上都是零命中
severity: minor
blocking: 否,有比不到提醒可見,不改也不會做出壞系統。

- 輸入 1:`src/Payments/` 或 `src/Payments`。兩者都過三道檢查(有斜線、第一段無萬用字元),但實測對 `src/Payments/A.cs` 回 None。
- 輸入 2:`src/payments/**`,實際目錄是 `src/Payments/`,大小寫敏感,不中。
- 輸入 3:子模組指標更新。`git diff --name-only` 只列 `libs/pay` 這個路徑,而 `libs/pay/**` 比不到它。
- 這些全靠比不到提醒兜底。該提醒只在能列出那一版全部路徑時印,spec 自己寫了不印的條件。

引句:「列不出那一版的路徑、或清單是從工作目錄讀的,不印。」

## b5 宣告檔形狀與讀法有沒講到的格子
severity: minor
blocking: 否,每項都是邊角,各自只影響少數輸入。

- 非 UTF-8:spec 要算讀不懂,但 `_lumos_config_at_ref` 預設 `strict=False`,`_json_at_ref` 用寬鬆解碼。非 UTF-8 的檔會被讀成可解析而不升 high,除非實作者知道要傳 `strict=True`,spec 沒寫。
- `{}` 沒有 `paths` 鍵、`{"paths": null}`:spec 沒說是空清單還是讀不懂。
- 工作目錄那條讀檔路徑完全沒定義:BOM(版本讀法會剝 BOM)、符號連結、目錄、FIFO。對 FIFO 或超大檔直接讀會卡住推送前掛鉤。
- 超大宣告檔:只限條數與樣式字串規則,沒有位元組上限。`git show` 會整檔進記憶體,逾時上限 20 秒。

引句:「不是 UTF-8、不是 JSON,整份算讀不懂。」
引句:「範圍終點是工作目錄(還沒提交)時讀工作目錄那支檔,同樣分沒有、讀不懂、讀到三態。」

file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:86781` `_json_at_ref` 只在 `strict=True` 時才用嚴格 UTF-8,並且 `lstrip` BOM。

## b6 比不到提醒的比對成本沒有收斂
severity: minor
blocking: 否,慢但不會做錯決定。

- 實測(Python 3.14,用該檔同款 `fnmatch` 雙試寫法):200 條全是死樣式,對 5 萬支路徑要 6.4 秒。死樣式不會短路,每條都掃完整棵樹,成本約線性,50 萬支檔會到約一分鐘。
- 加上這一支在推送前會被多次呼叫:`pitfalls` 本身、code-loop check、掛鉤。
- spec 的效能段只講 git 呼叫次數和 60 秒的列樹上限,沒講比對那一層。

引句:「有宣告時再多一次列整棵樹(殘留分級已有同樣的呼叫,上限 60 秒),列不出就不印比不到的提醒。」

file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81365` `_residual_tree_paths` 只列樹,不管比對。
file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79032` `_glob_first_match` 每次呼叫都重新 import,每支檔每條樣式各做一次 `normcase`。

## b7 輸出跳脫比現有名字出口弱,spec 對 `_path_special_chars` 的描述過頭
severity: minor
blocking: 否,單人自用的威脅模型下是回顯美觀問題。

- 輸入:檔名含 U+3164(Hangul filler)、U+FE0F、U+2800。
- 照字面:理由句和提醒行用預設的 `_kill_esc`,只處理 Cc、Cf、Zl、Zp、Cs 這五類。實測 U+3164 是 Lo、U+FE0F 是 Mn、U+2800 是 So,全部原樣印出,在畫面上是空白或看不見。
- 現有的名字出口用 `hidden=True, wide=True`,這是比預設更嚴的規則。
- 另外 spec 現況寫 `_path_special_chars` 擋隱形字元,實際只擋這五類,所以宣告樣式帶這些字元也過得了。

引句:「檔名印出前過 `_kill_esc`。」

file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:5983` `_PATH_SPECIAL_CATS` 只有 Cc、Cf、Zl、Zp、Cs。
file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:32769` `_kill_esc` 的 `hidden`、`wide` 預設為 False。

## b8 起點怎麼取沒有講清楚,無主線時分兩次推送能繞過
severity: minor
blocking: 否,spec 自己承認了預設,只是沒標出代價。

- 段落:〈做法〉2。
- 輸入 1:範圍沒有 `..` 的單一版本(例如 `lumos pitfalls --diff HEAD`)。`_range_base` 回 None,`_diff_range_ends` 回該版本當起點,兩支函式不一致,spec 沒指定用哪支。照 `_pitfall_tier` 已經在用的 `_range_base` 實作,這種範圍會被當成算不出可信版本。
- 輸入 2:主線叫 develop、trunk 或其他名字,`_mainline_ref` 找不到,原因碼是 no-mainline。第一次推送拿掉清單,第二次推送起點是遠端分支頂端,就讀到已被拿掉的版本。這正是〈審查帶過來的問題〉說要避免的「分兩次推送先拿掉清單再改程式」。

引句:「no-mainline 讀起點(跟既有宣告的預設一樣)」

file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81643` `_range_base` 對無 `..` 的範圍回 None。
file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:43527` `_diff_range_ends` 對單一版本回(該版本, None)。

## b9 提醒的過濾對跨行字串與行尾註解不成立
severity: minor
blocking: 否,提醒不擋、不升級。

- 〈驗收條款〉S17 和預期值表只測單行字串與整行註解。
- 輸入 1:C# raw string `"""`、Kotlin `"""`、verbatim `@"…"` 跨行,中間行含 `refund` 或 `payment`。逐行處理的 `_strip_string_literals` 在程式裡自己寫明「跨行字串不處理」,所以照樣印付款提醒。
- 輸入 2:`Foo(); // refund later`。只跳過以 `//` 等開頭的整行,行尾註解會命中。
- 輸入 3:`/* … */` 區塊註解中間不以 `*` 開頭的行。

引句:「掃增行時沿用現在掃風險型樣的同一道過濾(非簿記的程式檔、不是測試基礎設施路徑、不是註解行、字串內容先挖空)」

file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:50311` `_strip_string_literals` 的 docstring 寫明單行粗剝、跨行不處理。
file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81815` 現有掃描只跳過以 `#`、`//`、`--`、`/*`、`*` 開頭的行。

---
最嚴重的等級:重大(major);blocking 共 3 條(b1、b2、b3)。

我的臨時目錄 `/tmp/lumos-seat-work/人工指定高風險路徑/邊界-sonnet` 還沒刪,依指示照字面指令刪。
