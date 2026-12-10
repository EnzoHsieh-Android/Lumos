severity: minor

這一輪我沒找到會讓行為出錯的問題。只有一條文件說法跟實跑不符,屬於精度問題。以下驗證都用 ast-grep 0.51.2 實跑。

## c1 SGC-17 檔頭與型錄把「條件式註冊」歸成「漏」,實跑在一般方法裡其實是誤報

severity: minor
blocking: 否
引句:「# 條件式註冊(if (…) { app.UseAuthentication(); } 也算「前面有」)。」
file: `configs/ast-grep/csharp/rules-unwired/cs-auth-useauthorization-without-prior-useauthentication.yml`(檔頭註解,patch 第 252 行)。型錄〈告警型錄〉SGC-17 那一列有同一句。

規則的 `follows` 只認 `expression_statement` 或 `global_statement` 的兄弟節點。因此「條件式註冊也算前面有」只有最上層語句的 `Program.cs` 成立。

我拿兩種寫法實跑:
- **最上層語句(`Program.cs`)**:`if (useAuth) { app.UseAuthentication(); }` 後接 `app.UseAuthorization();`,規則不中,是文件說的漏。
- **一般方法(`Startup.Configure`)**:同一段寫法會命中,是誤報。`if (useAuth) app.UseAuthentication();` 這種不加大括號的寫法一樣命中(實跑的檔是 `cs4/Startup.cs`,第 3、7 行)。

結果是讀文件的人會以為這種寫法抓不到,實際上它會被報。規則是停放級、不擋人,所以只算文字精度。建議把這句改成「最上層語句裡不報(漏);一般方法裡會報(誤報)」。

## 已驗證且沒問題

**共用自檢:Kotlin 整套與 --choice-pack 沒被動到**
- 舊版(`3dd7780b` 的 check.py,放在複製的 configs 樹裡)與新版對照:Kotlin 整套的一般輸出、`--json`、`--choice-pack`(C# 型錄)的標準輸出加結束碼逐字相同。

**共用自檢:`_alert_loaded_problems` 與 `loaded_rule_ids` 的邊界(各造一次,全部報得出來)**
- 規則檔副檔名 `.yaml`、規則放在級別目錄的子資料夾、`id :` 冒號前有空白:報「掃描工具載入了自檢沒讀到的規則」並點名規則。
- `severity: off`:報「自檢讀到、掃描工具卻沒載入」。
- 兩個檔同 id:掃描工具報重複 id、結束碼 8,自檢轉成「問不到」並帶出原文,同時另報 id 重複與檔名不符。
- `rules-review/` 目錄不存在:「問不到」,原因帶出掃描工具的訊息。
- 規則目錄是空的、空規則檔、只有註解的檔:照常讀,沒有誤報。
- 規則檔寫壞或不是 UTF-8:一行問題點名檔名,不噴 traceback。
- 規則檔是具名管道:0.5 秒內結束碼 1,沒卡住。
- 這三次新增的掃描:逾時會設 `_TIMED_OUT`,後面的掃描都跳過。
- `_alert_read`:資料夾、具名管道、壞連結的處理與測試敘述一致。

**測試**
- 我跑了 `-k csharp_rulepack_loaded_rules_match`(19 項通過)與 `-k csharp_rulepack_alert_read_oserror`(23 項通過)。
- 在複製的樹裡改壞「自檢讀到、掃描工具沒載」那個方向(`mine - got` 整段不作用),該測試 2 條斷言轉紅,不是空殼。
- 其餘測試(`security_rules`、`security_selfcheck` 等)我讀過斷言,都比對到具體檔名、行號或訊息原文,沒看到恆真或沒驗證的斷言。

**11 條規則實跑**
- 我用樣本以外的 ASP.NET Core 寫法跑過(物件初始化式、lambda 裡的指定、鏈式 CORS 跨行、`Results.Redirect`、`"secret"u8`、`UseEndpoints`、`Map` 對映、`?.` 等)。
- 其餘「已知漏與誤報」(逐字與原始字串金鑰、內插網址、`.WithName` 後綴、`UseEndpoints` 內的 `MapGet`、`_mapper.Map`、`+=` 回呼)與規則檔頭的描述一致。
- 另一個小落差:`app?.UseAuthorization()` 不中,文件沒寫,屬於極少見寫法,不另列。

**文件**
- CA5382 與 ASP0001 的官方頁面與型錄寫法相符:CA5382 只講 `Secure`、不講 SameSite;ASP0001 講的是 `UseAuthorization` 排在 `UseRouting` 前面。
- 範本 T1 貼進 net9 的 xunit 加 `Mvc.Testing` 專案,編得過、跑得動:未掛授權的 `/naked` 被 SEC01 點名,SEC02 與 SEC03 通過。
- 手冊 `10-資安護欄.md` 說 `authn-identity`、`authz-object` 沒有 `static_analysis` 要求、`input-injection` 的替代欄寫法,我對過 `scripts/lumos` 的威脅類別表,一致。

## 未驗範圍

- 沒有實跑 CA5404、CA5359、CA5390、CA3007、CA5396 與 Sonar 各規則頁的原文;只核了 CA5382 與 ASP0001。
- 沒有實測 SGC-15 單句長鏈的秒數,也沒有 `LC_ALL` 在非 UTF-8 環境下 stderr 解碼的行為。
- 沒有跑完整測試套件,只跑了上面兩個關鍵字子集。

我的臨時目錄已刪除。
