severity: major

審的是 r2-snapshot.md 與落地的技能檔、範本檔。有三條 finding,其中兩條是我實跑過的。

## Finding 1:套件稽核的「自查印 all」不保證有生效,`NuGetAudit=false` 和 `NuGetAuditLevel` 沒提
severity: major
blocking: 是。照文件做、自查通過,專案會以為有稽核,實際整道沒在跑。

- 位置:範圍 1,技能檔〈套件弱點稽核〉。文件說「設完在每個專案資料夾自查一次,`dotnet msbuild -getProperty:NuGetAuditMode` 要印 `all`;印 `direct` 就是沒生效」。
- 問題:自查只看模式這一個屬性。`NuGetAudit=false`(常有人為了壓掉吵雜警告而關掉)或 `NuGetAuditLevel=critical`(提高門檻)時,自查照樣印 `all`,還原卻一條稽核警告都沒有。
- 外洩路徑:既有專案已關掉稽核。照文件加一份 `Directory.Build.props` 開 `all`,自查印 `all`,打勾。從此高風險間接相依公告永遠不報,文件還說「只提醒」,看起來像有在顧。
- 實跑:
  - 專案檔設 `NuGetAudit=false`,再加 `Directory.Build.props` 設 `NuGetAuditMode=all`,引用 `Microsoft.EntityFrameworkCore 6.0.0`。`-getProperty:NuGetAuditMode` 印 `all`,`dotnet restore` 沒有任何 NU19xx。
  - 改成 `NuGetAuditLevel=critical`,結果相同。
  - 對照組(拿掉兩者):出現 `warning NU1903 ... Microsoft.Extensions.Caching.Memory 6.0.0`。
- 佐證:file: `skills/csharp-idioms/SKILL.md`。〈套件弱點稽核〉整節沒有 `NuGetAudit>` 或 `NuGetAuditLevel` 這兩個字(grep 無命中)。
- 建議:自查改成確認「有出警告」。可以把 `-getProperty:NuGetAudit` 必須是 `true` 和 `NuGetAuditLevel` 必須是 `low` 加進自查,也可以用已知有洞的小套件當探針。

## Finding 2:gitleaks 的行內放行 `gitleaks:allow` 完全沒提,放行會靜默成功
severity: major
blocking: 是。文件的放行說明列了「指紋」和「自帶設定檔」,但漏了第三條最容易被塞進去的路。

- 位置:範圍 4,技能檔〈秘密掃描〉。文件說「放行用指紋,不用整檔排除」,並教人核對自帶的 `.gitleaks.toml`。
- 問題:在含秘密的那一行尾加 `// gitleaks:allow`,gitleaks 就整行不報。輸出只有 `no leaks found`,結束碼 0,不留任何痕跡。「筆數對 `git rev-list --count`」和「設定檔放行要有人看過」兩道自檢都攔不到,因為它既不是設定檔,也不影響筆數。
- 外洩路徑:AI 或開發者遇到阻擋時,最省事的辦法就是加這個註解。再把「`gitleaks git` 乾淨」登記進審查,金鑰就留在歷史裡。
- 實跑(臨時 repo,gitleaks 8.30.1,兩個隨機產生的假 `ghp_` 權杖):
  - 一個帶 `// gitleaks:allow`,一個不帶。
  - 掃描結果只有不帶註解的那一筆,結束碼 7。帶註解的那個沒有出現在報告或輸出裡。
- 補充:`--redact` 有效,報告的 `Match` 與 `Secret` 都是 `REDACTED`。但報告帶 `Author`、`Email`、`Message`(提交者的個人資料)。文件說「報告不要提交進版控」,卻沒教加 `.gitignore`,範例指令又把 `leaks.json` 寫在 repo 根目錄。
- 建議:文件補一句,掃描前用 `git grep -n 'gitleaks:allow'` 列出所有行內放行。有命中的,每一處都要有人看過並講得出理由,沒看過算沒檢查。同時提醒報告要放在 repo 外或先加進 `.gitignore`。

## Finding 3:個資表說記錄檔外洩由〈記錄檔遮罩〉顧,但框架預設的請求記錄不經過它
severity: minor
blocking: 否。〈誠實講的天花板〉有寫「沒驗過 ASP.NET Core 的請求記錄」,只是沒講預設行為,後果是專案可能誤以為已顧。

- 位置:對照表「記錄檔、錯誤訊息印出個資 → 本節〈記錄檔遮罩〉」,以及天花板那句「那些有各自的設定」。
- 問題:ASP.NET Core 的預設請求記錄(Information 層級)就會印完整的路徑加查詢字串,不用任何設定。專案把所有 `[LoggerMessage]` 都改好了,網址裡的個資照樣進記錄。
- 實跑:
  - 預設的最小 web 專案,沒開 HttpLogging。
  - 請求 `/members?email=ming@example.com&nid=A123456789`。
  - 主控台輸出 `Request starting HTTP/1.1 GET http://127.0.0.1:5077/members?email=ming@example.com&nid=A123456789` 和對應的 `Request finished`。
- 同族未提:EF Core 的 `EnableSensitiveDataLogging()` 會把參數值寫進資料庫指令記錄。
- 建議:〈常見的坑〉補兩條。「個資不放網址路徑與查詢字串,因為預設請求記錄會原文印出」,以及「不開 `EnableSensitiveDataLogging`」。〈天花板〉那句「有各自的設定」改成講實情。

## 逐項答覆

- **沒看的掃描範圍**:相依掃描只讀 NuGet 鎖檔。文件說「報告要人另外讀」,但沒列哪些根本不在鎖檔裡,例如共用框架與執行階段的修補版本、容器映像、`wwwroot` 的前端函式庫、直接引用的 DLL。〈不做〉有「不做容器與設定掃描」,技能檔沒有對應的句子。這是文件精度的缺口,我沒實驗,不單獨列為 finding,建議在〈相依套件弱點掃描〉的「限制」補一行。
- **CodeQL 不建置模式**:我實跑 2.27.6、查詢包 1.11.2。Razor 頁面被轉成產生的 `.g.cs` 並納入資料庫,沒有因此漏掉。我的測試專案沒還原,報告通知區有 `CS0103` 編譯錯誤,正好驗證「通知區有錯誤算沒掃完」那條寫得對。這一項已讀,無 finding。
- **T2 範本**:讀、改、刪、列表、夾帶欄位都有。〈沒試過的〉列了 PATCH、批次、巢狀資源、多租戶,但沒列匯出、搜尋、檔案下載與附件這幾類最容易漏掉擁有者比對的端點。這只是精度問題,不另開 finding。
- **「專案核可工具」流程**:CodeQL 明寫 AI 不替專案判斷授權,也承認閘不驗誰核可。OSV-Scanner 與 gitleaks 那段只寫 AI 不自己安裝,沒寫 AI 不替專案寫清單條目。但那兩者沒有授權問題,影響較小。已讀,無 finding。
- **掃描報告含秘密或個資**:`--redact` 實測有效(見 Finding 2 補充)。OSV 與 CodeQL 的預設 SARIF 不含程式片段,且我的 0 筆結果沒帶出內容。已讀,無 finding。
- **修補後的新矛盾、新步驟**:沒發現。唯一小處是〈記錄檔遮罩〉的好例用了未提供的 `StarRedactor`,專案照抄會編譯失敗,屬文件精度。
- **圖譜鏡頭**:計劃連結的五個節點(資安威脅類別表、每輪修補差異派工、csharp規則包、linter精選目錄、安全證據閘)只改文件、範本與讀原文的測試,不改 `scripts/lumos`。我沒發現會破壞它們宣稱的行為或合約,判不影響。

## 實務隱患風險類

| 風險類 | 結論 |
|---|---|
| 併發 | 無。文件與範本不碰共享狀態。 |
| 效能 | 無。CodeQL 的耗時與記憶體已寫明。 |
| 資源釋放 | 無。 |
| 回滾 | 無新增。 |
| 守衛面(全打勾仍有外洩路徑) | 命中,即 Finding 1、2、3。 |

臨時目錄 `/tmp/lumos-seat-work/CSharp資安第三方掃描/威脅-sonnet` 已刪除。

總結:最嚴重 severity 是 major,blocking 共 2 條(Finding 1、2),另有 1 條 minor 不 blocking。
