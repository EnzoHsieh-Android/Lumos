severity: major

# 邊界席(sonnet)報告:CSharp檢查閘真的擋 r3

整份 spec 已逐節讀完。〈白話〉〈為什麼〉〈用詞〉〈依據來源〉〈預期值表〉沒有新的邊界 finding。極端輸入共 4 條 finding,最嚴重的是 major。

## Finding 1:只刪 `.cs`、沒改任何別的 `.cs` 的推送,整專案命令不跑,被刪檔造成的編譯錯誤漏掉

severity: major

blocking: 是。照字面實作,「連帶的編譯錯誤」想擋的情況,在刪檔時反而放行,實作者會做出有洞的閘。

- **對應段落**:範圍 2「一條整專案命令只在要掃的檔裡有它那個副檔名時才跑」,以及〈不做〉列的「只改專案檔…沒改任何 `.cs` 的推送」。
- **具體輸入**:
  - 一個提交只刪除 `Shared/Helper.cs`,而沒改到的 `Api/Controller.cs` 還在用裡面的類別。
  - 要掃的檔是空集合,結果是 `no-files`,不建置。
  - 這個提交本來會出 CS0103,閘卻說「沒有要掃的檔」。
- **跟 spec 自己的論述矛盾**:範圍 2 與 S13 的理由是「改了簽章,另一支沒改的檔編不過」。刪檔是同一種情況的極端版。
- **漏洞沒被記下**:〈不做〉與三條 REVISIT 只記了「只改專案檔/規則檔」,沒記「只刪檔」。
- **佐證**:file: `scripts/lumos:46677`(`_lint_new_changed_files`)的 `elif code == "D": i += 2`,註解寫「刪除的檔不收」。
- **佐證**:file: `scripts/lumos:47225`(`_lint_new_tools`)在 `pairs` 為空時直接回 `no-files`。
- **建議**:整專案命令的觸發條件,要把「被刪檔的副檔名」也算進去。範圍 2 的涵蓋核對與比對不需要改,因為刪掉的檔不在 head 的要掃清單裡。或者把這個洞寫進〈不做〉,並補一條 REVISIT。

引句:「一條整專案命令只在要掃的檔裡有它那個副檔名時才跑。」

## Finding 2:`global\s+\w+` 改成「後面接的不是 `using`」,字面實作會漏掉 Python 以 `using` 開頭的變數名

severity: minor

blocking: 否。只影響併發風險題會不會出,不影響閘。

- **對應段落**:範圍 8,以及 S9。
- **具體輸入**:Python 的 `global using_count`、`global usingBuffer`。
- **錯誤結果**:實作者若照字面寫成 `global\s+(?!using)\w+`,上面這種寫法會被誤排除,漏出「共享狀態有沒有鎖保護」那一題。
- **S9 的缺口**:只測 `global counter` 與 `global using System…`,抓不到這種寫法。
- **建議**:spec 明寫成 `(?!using\b)`,並在 S9 補一個 `global usingX` 的案例。

引句:「`global\s+\w+` 改成後面接的不是 `using` 才算(C# 的 `global using System.Threading.Tasks;` 不中,Python 的 `global counter` 照中)」

## Finding 3:同一副檔名宣告兩條整專案命令時,報告資料夾是否共用沒寫清楚

severity: minor
⚠(判不準,因為 spec 沒寫清楚)

blocking: 否。

- **對應段落**:範圍 2 的佔位那一條說「那一邊專屬的空資料夾」,讀報告那一條說「資料夾裡的 `*.sarif`」。
- **具體輸入**:`{"cs": ["{LUMOS} dotnet-sarif --project src/A.sln --out-dir {LINT_SARIF_DIR}", "{LUMOS} dotnet-sarif --project tools/B.sln --out-dir {LINT_SARIF_DIR}"]}`。
- **資料夾若是「一邊一個、兩條命令共用」**:
  - 第二條命令的「一份 `*.sarif` 都沒有 → 回 2」檢查,會被第一條的報告蓋過去。
  - 兩份方案共有的專案,報告同名,後跑的蓋掉先跑的。
  - 若每條命令跑完各讀一次,第一條的報告會被重複收。
  - 兩邊對稱,所以不會多擋,但「一條都沒產出」的 `env` 判定會失靈。
- **建議**:寫明是「每條命令各自一個空資料夾」,或明寫「共用,且只在全部跑完後讀一次」。

引句:「`{LINT_SARIF_DIR}` 換成暫存資料夾底下那一邊專屬的空資料夾」

## Finding 4:`--out-dir` 含 `%XX` 時,報告寫到別的資料夾,結果是靜默自動放行

severity: minor

blocking: 否。條件罕見,而且最後會落到 `env`,不會多擋。

- **對應段落**:範圍 6 離開碼那一條,只擋逗號與分號。
- **具體輸入**:`TMPDIR` 含 `%20`,例如 `/x/p%20q`。
- **實測**(dotnet 9,自建專案):
  - `-p:LumosSarifDir=…/p%20q` 時,MSBuild 把 `%20` 解成空白,報告與 `.covered` 寫到 `…/p q/`,不在 `…/p%20q/`。
  - 閘去讀 `p%20q`,讀不到任何報告,`dotnet-sarif` 回 2,閘記 `env` 自動放行。
- **沒問題的字元**:空白、中文、`'`、`$`、`&`、`(` `)` 都實測正常。
- **建議**:把 `%` 也加進「不跑、回 2」的字元清單,並加進 S7。

引句:「`--out-dir` 的絕對路徑含逗號或分號 → 不跑,回 2」

## 已實測、沒有問題的邊界

- **專案名**:含空白、中文、全中文的專案名,消毒後檔名會塌成底線,但有 `StableStringHash` 區分。`StableStringHash` 可能是負數,檔名照樣合法。
- **路徑編碼**:報告 URI 會被百分比編碼,`scripts/lumos:46362` 的 `unquote` 能還原。`.covered` 則是未編碼的絕對路徑,實作時不要拿它再 `unquote`。
- **符號連結**:`scripts/lumos:46365-46372` 的真實路徑退回處理,已涵蓋 macOS 的 `/var` 對 `/private/var`。
- **預設會多擋**:`_lint_new_oversize` 會把過大的檔從 `head_files` 與 `base_files` 拿掉(`scripts/lumos` 的 `head_files.pop`)。EF migration 的大檔不進涵蓋核對,而是走既有的「太大擋、可放行」。

## 風險類(實務隱患鏡頭)

- **守衛面**:邊界輸入會漏擋的是 Finding 1;會多擋的邊界沒找到具體輸入。
- **併發、效能、資源釋放、回滾**:邊界輸入下沒有新隱患。
  - 臨時目錄與 worktree 的清理沿用既有 `_isolated_worktree`,兩邊各取各清。
  - 超大輸入(數千個連帶錯誤)只留身分、不讀內容,記憶體有界。

## 計劃牽連的四個節點

- **Systems/linter精選目錄**:不影響。這份設計只把 C# 那列改成現況。
- **Systems/pitfalls-lint-adapter**:不影響。新增整專案宣告檔與轉接指令,既有的檔案命令路徑不動。
- **Systems/pitfalls-code-loop**:不影響。`uncovered` 與 `suppressed_new` 是新增欄位,並明寫不進 `_LINT_NEW_COUNTED_KINDS`。
- **Systems/lint-declaration-health**:不影響。只新增一支宣告檔的驗證與 N2 提醒,`.lumos/lint.json` 的驗證只多擋一種新寫法。

## 總結

最嚴重的是 major(Finding 1:只刪 `.cs` 的推送不建置),blocking 共 1 條。

臨時目錄 `/tmp/lumos-seat-work/CSharp檢查閘真的擋/邊界-sonnet` 已照派工詞的字面指令刪除。
