severity: minor

### F1 同名網站的端點放行鑰匙仍然共用(卡:be-authz)
severity: minor
blocking: 否
引句:「// 前面帶網站專案的名字:放行是整個版本庫共用一份,別的網站有同樣的路徑時不能一起放掉」
file: `configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs:81`
依據: file: `configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs:81`
歸因:有證據的原有漏查(第一輪的修補沒有蓋到這個情況)。
- 修前 `git show 410d2eac9:configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs` 的 `Name(RouteEndpoint)` 只有「方法 /路徑」,所有網站共用鑰匙。
- 修後同一支第 81 行加的是 `typeof(Program).Assembly.GetName().Name`,也就是組件名稱,預設等於專案檔名。

失敗情境(未能重現,機器限制不能跑 dotnet,依規則降一級):
1. 版本庫裡有 `serviceA/src/Api/Api.csproj` 和 `serviceB/src/Api/Api.csproj`,各有自己的守門測試。多服務版本庫常見這種命名。
2. 兩邊的鑰匙都是 `api:公開:Api GET /export`。
3. 使用者替 A 放行。B 的同名端點沒登入也打得到,B 的測試讀同一份放行檔,於是判綠。
4. 同一次修補的涵蓋鑰匙改用專案檔路徑,理由寫的正是同名專案不能共用。端點鑰匙沒有照做。
5. `api:金額:` 和 `api:模型:` 只用型別全名,兩個服務的命名空間相同時一樣共用。

請編排者用真的 .NET 驗:兩個同名網站各開一個沒標授權的同路徑端點,放行一次後看另一個是否照擋。

### F2 只用封閉泛型型別的資料庫類別會被靜默略過
severity: minor
blocking: 否
引句:「.Where(t => !t.IsAbstract && !t.ContainsGenericParameters && Bases(t).Any(b => b.FullName == "Microsoft.EntityFrameworkCore.DbContext")).ToList();」
file: `configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs:107`
依據: file: `configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs:107`
歸因:未判定(只讀了兩版原文,沒有用 dotnet 跑)。

失敗情境(⚠ 未能重現):
1. 專案寫 `class AuditDb<T> : DbContext`,裡面有 `DbSet<T>`。沒有非泛型的衍生類別,直接 `AddDbContext<AuditDb<LogRow>>`。
2. 端點直接回 `db.Rows.ToList()`。
3. `GetTypes()` 只會列出開放定義 `AuditDb<>`,這一行把它濾掉。`LogRow` 不在資料表清單裡,「回應」那支判綠,也不會報「模型」。
4. 修前沒有這個濾條件,開放定義會進清單,至少不會無聲通過(依讀碼推斷,查服務時報「沒註冊」或測試出錯)。

修補的本意應該是跳過泛型基底類別。有非泛型衍生類別時確實沒問題,只有上面這種直接用封閉型別的寫法會漏。

### F3 文件叫既有專案加兩步,沒講這兩步依賴 FROM
severity: minor
blocking: 否
引句:「既有專案自己打開時，雲端檢查檔也要加」
file: `configs/new-project/ci/csharp-starter.yml:3`
依據: repro: `python3.14 scripts/lumos dotnet-checks --diff "..$(git rev-parse HEAD)" --ci; echo rc=$?`
```
擋下:--diff 要給 <起點>..<終點>;--push-remote 與 --pushed-ref 要一起給
rc=2
```
歸因:未判定(只跑了修後版本的指令)。

失敗情境:
1. 那兩步用 `"$FROM..$GITHUB_SHA"`,`FROM` 由 `configs/new-project/ci/head.yml` 的「決定從哪一版比起」那一步設定。
2. 既有專案的雲端檔是自己手寫的,照 README 或指令參考只貼這兩步。`FROM` 是空的,兩步都以離開碼 2 紅掉,訊息看不出缺的是哪一步。
3. 由 lumos init 產生的雲端檔本來就有 `FROM`,不受影響。

## 證據包與圖譜
- 誤報: Efe500e101d7f, E002b8c24e55e 理由:兩處開檔都包在 `with` 裡,錯誤路徑也會關。
- 秘密掃描「部分沒檢查」的那一支檔我沒有另外查。
- `bound-tests-gate`:只在 CI 多加步驟,`t_ci_yml_test_tools_in_sync` 21 項通過,沒動到合約綁定測試的判法。
- `guard-kill`、`lumos-cli-lifecycle`、`lumos-cli-read`:這一包沒改 guard kill、re-inject、search 的路徑,不影響。
- `測試假綠形態`:我沒有逐支做還原翻紅,不下判。
- `測試執行器`:只改案例本身,不影響。
- `pitfalls-code-loop`:只涉及 CI 多加步驟,不影響。
- 其餘超出上限、只列名的節點沒逐篇讀。
- 相容性(卡:be-api-compat):端點鑰匙和涵蓋鑰匙的格式都改了,舊放行對不上。依表態資料這道閘是本分支新增的,我判沒有舊使用者。

## 三問

**① 第一輪的 7 項修好沒有**
1. 子模組:修好。`t_dotnet_checks_scope_edges` 9 項通過(假 dotnet)。
2. 多框架:照假 dotnet 修好,`t_dotnet_checks_every_framework` 6 項通過。真的 vstest 每個框架各寫一份、不互蓋,我沒驗。
3. 放行指令與同名網站:泛型鑰匙讀碼合理,但沒用 dotnet 驗。同名網站只修了涵蓋鑰匙,端點鑰匙見 F1。
4. 分析器設定少東西就不寫起始檔:不在我這一包的重點,沒驗。
5. 既有專案的雲端兩步:文件有寫,缺前置條件見 F3。總表點名的程式我沒驗。
6. 雲端用真 .NET:步驟已加,漂移守衛通過。沒看過任何一次雲端實跑。
7. 其他:慢專案、捷徑、`--ci` 至少 300 秒、內部錯誤記帳、整條放行帶到期日拒收,對應的假工具測試都通過(`t_dotnet_gate_budget_and_errors` 8 項)。金額清單只讀碼。

**② 有沒有弄壞別的行為或夾帶無關改動**
- F2 是一處行為改變。
- `_secinv_today`、`_DOTNET_PROJ_EXTS`、按類別取放行清單這三處是去重複的整理。`_secinv_today` 同樣用 UTC,第六、第七份的索引也對,沒看到問題。

**③ 新檔**
這一包沒有新檔。

## 沒驗的
- 所有真的 dotnet 行為:F1、F2、trx 檔名、四支真 .NET 測試。
- 整套測試沒跑。
- 雲端 `gates` 工作的上限是 20 分鐘,加了 .NET 安裝和四支實跑後夠不夠,沒有資料。
- 第二包 `r2-snapshot-2of2.patch` 沒讀。
- 另外看到一個取捨,不列為發現:`_dc_info` 把問屬性那一段限在總時間的一半。專案很多時,排後面的會報「時間到了」,即使後面的階段還用不到那麼多時間。

我的臨時目錄 `/tmp/lumos-seat-work/code-csharp-starter-guards/正確性-sonnet` 已刪除,版本庫工作樹沒有改動。
