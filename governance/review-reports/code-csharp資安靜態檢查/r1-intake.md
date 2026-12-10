preflight-4: ran

# r1 收貨紀錄(code-csharp資安靜態檢查,代碼審第一輪,2026-12-08)

兩席(正確性、架構對齊,都是 sonnet)共 4 條,全是 minor、blocking 0 條。編號:正確性那一條記 c1,架構對齊三條記 a1–a3。

## 先查世界

- PRIOR-ART: c1(規則檔頭與型錄把條件式註冊只寫成漏)——微軟 ASP.NET Core 中介軟體順序文件寫明 UseAuthentication 要排在 UseAuthorization 前面,沒有規定非得無條件呼叫;條件式註冊是合法寫法,所以一般方法裡照報屬於誤報、要在已知限制裡講明。採用:只改文字,不改規則本體(規則停放、不進閘)。來源 https://learn.microsoft.com/aspnet/core/fundamentals/middleware/
- PRIOR-ART: a1–a3(兩組相似函式、範本小節結構)——屬於重構與排版取捨,沒有外部規格可對;沒查網路,理由是三條都不改行為。

## 重現表

| 編號 | 席與原條 | 嚴重度 | 命令 | 輸出 | 結果 | 處置 |
|---|---|---|---|---|---|---|
| c1 | 正確性 1 | minor | `ast-grep scan --rule configs/ast-grep/csharp/rules-unwired/cs-auth-useauthorization-without-prior-useauthentication.yml <樣本>`(樣本兩支:最上層語句版、一般方法版,都是 if 裡先呼叫 UseAuthentication 再呼叫 UseAuthorization) | 最上層語句版 0 命中;一般方法版 1 命中 | HIT | 折:規則檔頭與型錄那一列改成「最上層不報(漏)、一般方法裡照報(誤報)」;規則本體沒動。改後共用自檢通過,相關四組子集 356、19、7、146 全過 |
| a1 | 架構對齊 1 | minor | 讀共用自檢那支檔的 `_read_rule_file` 與 `_alert_read` | 兩支都是讀檔加三種失敗訊息,訊息的對象不同(規則檔對型錄與技能檔) | HIT | 放行(理由見記帳) |
| a2 | 架構對齊 2 | minor | 讀同一支檔的 `loaded_rule_ids` 與 `loaded_count` | 兩支都呼叫掃描工具的列規則功能,一支只數條數、一支取名單與原因 | HIT | 放行(理由見記帳) |
| a3 | 架構對齊 3 | minor | 對照 C# 範本 T1 與 Kotlin 範本的小節 | C# 照四支端點授權檢查分小節,Kotlin 是三段分法 | HIT | 放行(理由見記帳) |

另:架構對齊席提到規則名字的 `cs-auth-` 字首涵蓋到憑證與明文網址兩條(該席自己標明不列成發現)——已寫進計劃〈實作紀錄〉第 11 項,列給使用者決定要不要改名。

處置由編排者依使用者「無人值守,你代簽」「無人值守,你幫我做最佳判斷」授權代裁,待使用者複核。
