severity: minor

## 四項查證

### 1. A:D145 與 APFS 實際行為

- **規格原文。** Unicode 16 第 3 章,來源 https://www.unicode.org/versions/Unicode16.0.0/core-spec/chapter-3/ 。
  - D145:「A string X is a canonical caseless match for a string Y if and only if:」NFD(toCasefold(NFD(X))) = NFD(toCasefold(NFD(Y)))。
  - toCasefold 是規則 R4:「Map each character C in X to Case_Folding(C).」,用 CaseFolding.txt 的 C 與 F 類,不含 T。
  - 同頁有「case folding does not preserve the normalized form of strings in all instances」。
  - D146 是 NFKD 的 compatibility caseless,這份改動沒用。
- **Python 文件。** https://docs.python.org/3/library/stdtypes.html#str.casefold 寫「The casefolding algorithm is described in section 3.13.3 ‘Default Case Folding’ of the Unicode Standard.」。所以 `str.casefold` 就是完整的 C+F,土耳其語 T 類不做,跟 toCasefold 一致。
- **Apple 文件。** Apple File System Reference(2020-06)只寫:
  - 「APFS_INCOMPAT_CASE_INSENSITIVE: Filenames on this volume are case insensitive」。
  - 「APFS_INCOMPAT_NORMALIZATION_INSENSITIVE: Filenames on this volume are normalization insensitive」。
  - 檔名雜湊「Normalize the string using canonical decomposition (NFD)」,再轉 UTF-32 做 CRC-32C。
  - 文件沒有公開大小寫對照表。所以官方文件只能確認「用 NFD」,不能確認「用 C+F 的完整 case folding」。
- **實測。** 這台 macOS(APFS)的資料卷上,我在臨時資料夾建單一碼位資料夾。範圍是 U+0021 到 U+1EFFF,共約 13 萬個。每一個都跟「D145 比對鍵相同」做對照。
  - 檔案系統認為同名、D145 說不同:只有 U+002E 與 U+002F,是 `.` 和 `/` 路徑本身造成的假象。
  - D145 說同名、檔案系統卻不認:0 個。
  - 手挑的名字對全部一致。
  - 檔案系統與 D145 都判同名:ß 與 ss、ẞ 與 ss、İ 與 i 加 U+0307、ﬁ 與 fi、ς 與 σ、ẛ 與 ṡ、Ꭰ 與 ꭰ。
  - 檔案系統與 D145 都判不同名:I 與 ı、ℵ 與 א。
- **這份改動的做法。** 比對鍵用 `_canon_caseless` 實作 D145。
- **結論。** 一致。在這台機器上找不到「D145 與 APFS 判定不一致」的名字對。限制是只測了單一碼位、且只有這一台機器。

### 2. B:錯誤碼分流

- **來源。**
  - POSIX opendir:EACCES 是「Search permission is denied on a component of the path prefix, or read permission is denied on the directory」。其餘有 ELOOP、ENAMETOOLONG、ENOENT、ENOTDIR。
  - POSIX stat:EACCES、EIO、ELOOP、ENAMETOOLONG、ENOENT、ENOTDIR、EOVERFLOW。
  - Python os.path:`exists` 的說明是「may return False if permission is not granted to execute os.stat()」。`isfile` 沒寫權限。
- **這份改動的做法。**
  - FileNotFoundError、NotADirectoryError、ENAMETOOLONG 當成「沒有這個模組」。
  - 其餘 OSError 往外丟,講成「讀不到資料夾」。
  - 自己迴圈、上層 000 權限、檔案擋路、懸空連結、300 字長名字,我都實跑過,修前與修後的差別都符合說明。
- **結論。** 整體一致,有兩個窄縫,見 v2。macOS 隱私保護的 EPERM:本機 `~/Library/Safari` 與 `~/Library/Mail` 都讀得到,無法實測。程式走「其餘 OSError 往外丟」,判定會講成「讀不到」,方向正確。

### 3. C:不可見字元顯示

- **來源。**
  - Python `str.isprintable` 官方文件(https://docs.python.org/3/library/stdtypes.html#str.isprintable):「Nonprintable characters are those in group Separator or Other (Z or C), except the ASCII space.」所以 Python repr 會把 Zs 空白(NBSP、U+3000 等)都轉義。
  - Rust 的 `confusable_idents` 說明(https://doc.rust-lang.org/rustc/lints/listing/warn-by-default.html)是「Warns when two identifiers look visually alike」。這個頁面沒有雙向控制字元的 lint,我沒能核實。
  - UTS #39(https://www.unicode.org/reports/tr39/)的混淆檢測:「provide a mechanism for determining when two strings are visually confusable」。
- **這份改動的做法。** `_module_cmds_show` 在 `_out_clean` 之後再用 `_kill_esc(hidden=True)`。判定是 `_invisible_base`:類別 Cc、Cf、Zl、Zp、Cs、Co、Cn,加預設可忽略全表,加 7 個「像空白」的碼位。
- **實測結果。**
  - 會轉成 \uXXXX 的:軟連字號、零寬空白、零寬連字、零寬非連字、詞連接符、變體選擇符、CGJ、各種 Hangul 填充字、盲文空白、標籤字元。
  - 方向控制字元(U+202E、U+2066)、LRM、BOM 被 `_out_clean` 換成一般空白。這樣仍看得到,可接受。
  - 業界會標、這裡沒轉的:Zs 空白(U+00A0、U+1680、U+2000 到 U+200A、U+3000),以及同形字(西里爾 а、全形斜線等)。
  - 同形字的訊息講的是「找不到同名」,方向沒錯,所以不算問題。
  - Zs 空白只在跟「合法的鍵」長得一樣、訊息又指錯方向時才算問題,見 v1。
- **結論。** 對零寬類一致。Zs 空白是缺口。

### 4. D:依據來源表與筆記

- **D145 那一列。** 引句是原文,「case folding does not preserve the normalized form of strings in all instances」也在原頁。網址正確。
- **Python os.path 那一列。** `exists` 的引句是原文。「isfile 條目沒有講權限」屬實。
- **Gradle 筆記。** https://docs.gradle.org/current/userguide/multi_project_builds.html 寫「you can change the name, project directory, and build file of a project」,範例是 `buildFileName = "project-a.gradle.kts"`。所以「Gradle 允許在設定檔替子專案改建置檔名」屬實。我沒查這個設定在新版 Gradle 是否已被標為棄用,不下判斷。
- **Apple 那一列(eclecticlight)。** 我沒重新打開核對。
- **結論。** 這一輪新增或改寫的列,引句與出處都對得上,沒有講得跟原文不同的。

## Findings

### v1 含 NBSP 或全形空白的鍵,錯誤訊息印出來跟合法的鍵一模一樣,而且講錯方向
severity: minor
blocking: 否
依據: repro: `python3.14` 載入 503e2e8 的 `scripts/lumos`,磁碟有資料夾 `my module`(一般空格)與 `build.gradle`,鍵寫 `my\u00a0module`,呼叫 `_module_cmds_check`
```
'my module'      -> None
'my\xa0module'   -> 設定檔 test.module_cmds 的鍵「my module」指的資料夾裡沒有 Gradle 建置檔(build.gradle.kts、build.gradle);鍵要寫模組自己的資料夾(相對平台根)
'my\u3000module' -> 設定檔 test.module_cmds 的鍵「my　module」指的資料夾裡沒有 Gradle 建置檔(…)
```
引句:「最後把剩下看不見的字(零寬空白、零寬連字、軟連字號、變體選擇符這類;判定是 _lens_hidden_char 那一份)換成看得見的」
來源:https://docs.python.org/3/library/stdtypes.html#str.isprintable,原文短引「Nonprintable characters are those in group Separator or Other (Z or C), except the ASCII space.」
失敗場景:
- 鍵含 U+00A0、U+3000、U+2000 到 U+200A、U+1680。macOS 上 option 加空白就會打出 NBSP。
- 路徑規則放行這些字,`_module_cmds_show` 也不轉寫。
- 訊息印出來跟真的有空格的資料夾名一樣,卻說「沒有建置檔、鍵要寫模組自己的資料夾」。使用者會去改本來看起來沒錯的鍵。
- 照這份改動宣稱的目的(鍵看起來跟合法的鍵一樣就轉寫),應該轉成 `\u00a0`。
- 影響面窄:要有名字含空格的 Gradle 模組資料夾才會遇到。而且是擋下、不是安靜用錯指令,所以標 minor。
歸因:有證據的原有漏查。修前修後輸出相同。

### v2 B 的探測多查了建置檔名第一個,把兩種原本通過的模組擋成「讀不到資料夾」
severity: minor
blocking: 否
依據: repro: 同上載入修前與修後兩版,各建一個模組資料夾後呼叫 `_module_cmds_check`
```
資料夾 mode 0100(--x,有真的 build.gradle.kts):BEFORE: None   AFTER: ...的鍵「noread」:讀不到資料夾 .../noread,無法核對鍵的寫法
build.gradle.kts 是指向自己的符號連結、另有真的 build.gradle:BEFORE: None   AFTER: ...的鍵「lp2」:讀不到資料夾 .../lp2,無法核對鍵的寫法
```
引句:「列目錄要讀取權限(也要每一層上層的進入權限);對裡面一個名字 stat 要這個資料夾的進入權限」
來源:https://pubs.opengroup.org/onlinepubs/9799919799/functions/stat.html,原文短引「A loop exists in symbolic links encountered during resolution of the path argument.」
失敗場景:
- 修前 `isfile` 吞掉錯誤,這兩種模組會通過載入。
- 修後 `_module_cmds_dir_probe` 對 `_GRADLE_BUILD_NAMES[0]`(build.gradle.kts)做 `os.stat`,ELOOP 往外丟。另外,對模組資料夾本身 `listdir` 需要讀取權限,0100 的資料夾也被拒。
- 兩種都是異常輸入,Gradle 自己多半也跑不動。
- 錯誤訊息指向「讀不到資料夾」,對 ELOOP 那一種是指錯對象(資料夾沒問題,是建置檔連結壞了)。
歸因:有證據的修復回歸。

### 判不準

- Apple 沒有公開 APFS 的大小寫對照表。我只在這一台 macOS 做了單一碼位的全面比對,沒有測多碼位組合(例如「去大小寫後才能再合成」的序列在 APFS 上怎麼判)。
- 缺少不同版本 macOS 與 HFS+ 的實測。HFS+ 用的是自己的 NFD 變體與固定的對照表,跟 D145 可能有差,這台機器上沒有 HFS+ 卷可試。

## 三問

1. **宣稱依據的規格有照做嗎?**
   - A:有。D145 與 toCasefold 逐字對得上,Python casefold 是完整 C+F。證據是在 APFS 上對約 13 萬個單一碼位掃過,沒有不一致。
   - B:分流照 POSIX 錯誤碼,實跑符合,見 v2 的窄縫。
   - C:只轉了「看不見」類,沒有 Python isprintable 那種把 Zs 也算進去,見 v1。
   - D:出處引句都是原文。
2. **原本講得對的情形還對嗎?**
   - 還對。Core 與 core、é 的合成與分解寫法、İstanbul 與 i 加 U+0307、Straße 與 STRASSE,都跟修前相同輸出。
   - U+1E9B U+0323 與 U+1E69 這一對,修前講「找不到同名」,修後講「寫法跟磁碟上不同」,是本輪預期的修正。
3. **新發現的問題在修前、修後各是什麼?** v1 修前修後相同,是原有漏查。v2 修前通過、修後被擋,是修復回歸。兩條輸出都貼在上面。

總結:最高等級 minor,共 2 條
