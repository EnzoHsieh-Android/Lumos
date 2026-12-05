severity: clean

本席沒有提出任何 finding。我在本機用 dotnet 9.0.117 實跑,對照官方文件後,找不到「文字紀錄檔加離開碼」這個做法會做出錯行為的具體場景。以下是查證紀錄。

## 查證紀錄

### 1. MSBuild 檔案紀錄器的行格式與 `_DOTNET_BUILD_LINE_RE`

- **查的詞與頁面**
  - 詞:MSBuild diagnostic format、fileLoggerParameters、terminalLogger。
  - 讀的頁面:
    - https://learn.microsoft.com/en-us/visualstudio/msbuild/msbuild-diagnostic-format-for-tasks
    - https://learn.microsoft.com/en-us/visualstudio/msbuild/msbuild-command-line-reference
- **官方格式**
  - 格式是 `Origin : Subcategory Category Code : Text`。
  - Origin 可以空白,也可以是工具名或檔名。檔名後的行欄有五種寫法:`(line)`、`(line-line)`、`(line-col)`、`(line,col-col)`、`(line,col,line,col)`。
  - Category 不分大小寫,Subcategory 可以多個詞,Code 可省略。
- **對照 `_DOTNET_BUILD_LINE_RE` 與 `_DOTNET_BUILD_ORIGIN_RE`**
  - 這個正則涵蓋官方五種形式,多詞子類別(`fatal error`、`Command line`)和省略代號也都收得到。
  - 一致。
- **實測行格式**
  - 紀錄檔行首是 `  1:19>` 這種「節點:專案>」前綴,單節點時是 `     1>`。
  - 前綴前有空白,但 `_dotnet_build_log_line` 先 `strip()` 才比對,所以吃得下。
  - 檔頭有 UTF-8 BOM,`utf-8-sig` 讀取已處理。
- **紀錄檔是 MSBuild 重新格式化過的**
  - Exec 輸出 `oops: error FOO123: x`,紀錄檔裡變成 `oops : error FOO123: x [專案檔]`。
  - 所以紀錄檔的 `error` 一律小寫,不分大小寫的疑慮不成立。
- **多目標框架**
  - 結尾是 `[專案檔::TargetFramework=net9.0]`。
  - `_DOTNET_BUILD_PROJ_RE` 取出的 proj 含 `::TargetFramework=…`。
  - 有檔案位置的錯誤,同一條會因此在兩個框架各印一次,靠 `seen` 去重。
  - 沒位置的錯誤,訊息頭帶完整 proj 字串,兩個框架分開算。
  - 兩種行為都合理。
- **多行訊息**
  - `<Error Text="multi&#10;line…">` 被 MSBuild 拆成每行各帶一份完整前綴的標準行,每行各自解析。
  - 不是漏的。兩版拆法一致。
  - 沒位置的錯誤,身分鍵含訊息文字;被拆開的幾行各自成為獨立的錯誤,不影響擋與不擋。
- **使用者額外參數**
  - 我實跑了 `-tl:on`、`-noconlog`、`-bl`、`-m:1`、`-warnaserror`。紀錄檔與合成報告都正常,各 2 行 2 條。
  - 官方文件對終端紀錄器的描述是「不要解析它的輸出」。檔案紀錄器是另一個獨立紀錄器,所以不受影響。
  - 使用者在額外參數放 `-flp9:LogFile=…` 會蓋掉我們那一個。紀錄檔變空,走 `LUMOS-BUILD-FAILED` 通用條。這是使用者違反程式註解的前提(註解已寫明用第 9 號),仍然擋下,不判成 finding。
  - `-v:diag` 與我們固定的 `-v q` 重複,dotnet CLI 直接報用法錯誤,屬於使用者錯誤。

### 2. 建置離開碼

- **查的詞與頁面**
  - 詞:msbuild exit code 0 build failed。
  - 讀的頁面:搜尋結果摘要,含 dotnet/msbuild#9825、MSB4181、MSB3073 的說明頁。
  - 沒有取得 #9825 的原頁,以下是搜尋摘要,未逐字核對。
- **已知情況**
  - 只有「被升成錯誤的警告」時,離開碼可能是 0。
  - Exec 加 `ContinueOnError` 時,MSBuild 會把錯誤降成警告。
  - 工作回 false 卻沒記錄錯誤時,會出 MSB4181。
- **對照 `_dotnet_build_synth`**
  - `items` 取自紀錄檔,不看離開碼。所以「離開碼 0 但紀錄檔有 error」會合成成錯誤。
  - 只有 `rc != 0` 且 `not items and not keys` 時才補 `LUMOS-BUILD-FAILED`。
  - 兩個方向都覆蓋,一致。
- **-warnaserror 實測**
  - SARIF 裡 CS0168 是 warning,建置紀錄裡是 error。
  - `_dotnet_sarif_known` 只收 error 級,所以紀錄檔那條會被合成一次,屬於已知的「寧可重複」。
  - 官方的 errors-warnings 頁面也寫了這個差異:`warnaserror` 命令列開關影響所有工作;TreatWarningsAsErrors 只影響 C# 編譯器。
- **Ctrl-C 與逾時**
  - 沒查到官方的離開碼保證,也沒有直接實測。
  - 本程式碼沒有對 `subprocess.run` 設逾時,砍程序是閘那邊 `_kill_run` 的事,不在這包程式內。

### 3. Roslyn ErrorLog

- **查的詞與頁面**
  - 詞:Roslyn errorlog SARIF version 2.1 doc。
  - 讀的頁面:
    - https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/compiler-options/errors-warnings
    - https://github.com/dotnet/roslyn/blob/main/docs/compilers/Error%20Log%20Format.md
- **版本**
  - 官方寫明預設是 SARIF v1,`version=2.1` 才是 2.1.0,分隔符逗號或分號都行。
  - 注入檔寫 `$(_LumosStem).sarif,version=2.1`,一致。
- **文件沒寫的部分**
  - Roslyn 文件沒有寫編譯器沒被呼叫時、AD0001、產生器失敗時,紀錄檔記不記。
  - 查不到,所以我不能斷言它不記。這正是兩條通路(編譯器報告加建置紀錄)互補的設計理由。
- **身分比對的實測缺口**
  - 一般檔案上,紀錄檔的 `(代號, 相對路徑, 行)` 與報告對得起來。我的 p1 案例沒有產生合成檔。
  - `#line 100 "gen/other.cs"` 時:
    - 紀錄檔給出絕對路徑 `…/p6/gen/other.cs(100,20)`。
    - 報告的 `artifactLocation.uri` 是相對字串 `gen/other.cs`。
    - 這兩條不會互相抵掉,同一個錯誤被計兩次。
  - 兩版對稱,結果是「多報一條」,不是漏擋或誤放。
  - 路徑解析的行為屬於閘那端的 `_lint_sarif_claims`,不在這包程式內,所以不單獨成條。

### 4. 同類工具怎麼做

- **查的詞與頁面**
  - 詞:reviewdog errorformat msbuild、MSBuild structured log、SonarScanner ErrorLog、MSBuild text log parsing pitfalls。
  - 讀的頁面:
    - https://github.com/dotnet/msbuild/blob/main/documentation/wiki/Binary-Log.md
    - https://github.com/dotnet/msbuild/discussions/7907
- **binlog 的說法**
  - 官方 Binary-Log 頁寫的是「檔案紀錄會抹掉結構,也比較難解析」,並推薦用 `BinaryLogReplayEventSource` 讀取。
  - 這個讀取方式需要引用 Microsoft.Build.dll,所以不是零依賴。
  - 同頁也說可以把 binlog 以 `msbuild x.binlog /noconlog /flp:…` 重播成文字紀錄。這又回到文字紀錄,沒有更簡單。
- **MSBuild 討論區 #7907**
  - 這串討論沒有維護者回應。
  - 提問者提到 `CanonicalError.Parse()` 沒有對外公開。
  - 提問者自己「偏好文字紀錄,方便 grep」。
- **reviewdog、SonarScanner 與解析文字紀錄的已知陷阱**
  - 我沒查到 reviewdog 對 msbuild 的官方 errorformat 範例,也沒查到 SonarScanner 如何處理非編譯器錯誤。
  - 搜尋「解析 MSBuild 文字紀錄會漏或誤判」,沒有找到有明確記載的案例。
  - 查到的相關資訊只有:同一個錯誤可能因為多目標框架而重複出現,以及「解析輸出」加「離開碼」會讓同一個失敗出現兩次(2006 年 MSBuild 部落格留言)。
  - 這兩點本程式已用去重處理。

### 5. 差異式檢查的身分鍵與環境失敗

- **查的詞與頁面**
  - 詞:Tricorder、baseline、new code。
  - 讀的頁面:https://research.google/pubs/tricorder-building-a-program-analysis-ecosystem/
- **結果**
  - 這頁只有摘要,沒有講怎麼處理「某一邊建置失敗」這個細節。
  - 我沒有取得 reviewdog 的 diff 過濾、SonarQube 的 new code、ESLint 的基準檔、Roslyn 的 baseline 這幾條的原文,所以這一題只能寫「查不到明文規格」。
  - 我不能斷言「兩邊相同就抵掉」跟別的工具比起來是對或錯。
- **其他實測**
  - 還原失敗 `NU1101` 的行格式是 `…/f.csproj : error NU1101: …`,沒有行號,原樣被收進合成報告(`file` 帶專案檔、`line` 為 0)。
  - 訊息內含本機的 dotnet 安裝路徑。這在同一台機器上兩版一致,所以能抵掉。

## 方向

**對。** 用文字紀錄檔加離開碼補編譯器報告看不到的建置錯誤,在「只用 dotnet 與 Python 標準庫」這個限制下是合理的做法。

- **來源一**:MSBuild 診斷格式的官方頁 https://learn.microsoft.com/en-us/visualstudio/msbuild/msbuild-diagnostic-format-for-tasks。紀錄檔是 MSBuild 自己重新格式化出的標準行,我實測也確認這點。
- **來源二**:官方 Binary-Log wiki https://github.com/dotnet/msbuild/blob/main/documentation/wiki/Binary-Log.md。結構化讀取要引用 Microsoft.Build 組件才能讀。重播成文字紀錄又回到同一個形狀,所以沒有更簡單的零依賴做法。

本機清理已做:只刪了本席自己的 `/tmp/lumos-seat-work/code-CSharp檢查閘真的擋/世界-sonnet`,以及我誤打字產生的 `/tmp/lumos-seat-work/code-CSharp检查`(simplified 字形的那個目錄)。也沒有碰唯讀範圍內的 `/Users/enzo/harness/lumos-csharp-port`。
