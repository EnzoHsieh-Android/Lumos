severity: major

我用 ast-grep 0.51.2、python3.14 和 dotnet 9 在臨時複本上實跑。複本是主線檔案加上 r1fold 補丁和範圍 7 原型差異。實跑量不大:一輪變形寫法(36 種)、`check.py` 的幾種讀檔情況、一個 net9 小專案。

**風險類別與隱患**

| 風險類別 | 結論 |
|---|---|
| 守衛面(靜默漏報) | 有,見 F1、F2、F5、F6、F7 |
| 併發 | 無:單人、依序操作,自檢是一次性行程 |
| 效能 | 無新增:自檢多讀檔、多一次迴圈,量級同現況 |
| 資源釋放 | FIFO 會讓自檢卡住不退出(F4) |
| 回滾路徑 | 本席沒查 |

---

### F1:範圍 7 改法三認不到 `.yaml`、子資料夾裡的規則檔、以及用 `--- # 註解` 分隔的第二份文件,三種都繞過自檢
severity: major
blocking: 是。判準是照字面實作,『有規則檔卻讀不到規則』的守衛仍有三個洞,而計劃用這道守衛來宣稱『繞不過自檢』。

- spec 段落:範圍 7 改法三,『一條規則蓋四種情況』。
引句:「一條規則蓋四種情況,不逐種寫判斷:BOM、`id :`、空檔、只有註解在自檢眼裡是同一件事——這個目錄裡有一支 `.yml`,自檢沒有從它讀到規則。」
- 實跑一(`.yaml`):在 `rules/`(接閘級)放 `cs-zz-yaml.yaml`,`severity: error`。自檢印『通過:15 條規則』、rc=0。ast-grep 用 `sgconfig.yml` 掃,印 `error[cs-zz-yaml]`。
- 實跑二(子資料夾):放 `rules/sub/cs-zz-sub.yml`,結果同上。
- 實跑三(分隔符):在 `rules/cs-empty-catch.yml` 尾端接 `--- # second rule`,再接一份帶 `id: cs-zz-second` 的 `error` 級規則。自檢通過、rc=0;ast-grep 載入並命中 `cs-zz-second`。
- 原因:file: `configs/ast-grep/kotlin-android/check.py:80` 是 `.glob("*.yml")`,不遞迴、不收 `.yaml`。同一支檔的 `re.split(r"^---\s*$")` 只認光禿的 `---`,`--- # x` 不會切開,第二份文件被併進第一份。原型的『第 N 份文件沒讀到 id』因此看不到它。
- 建議:glob 改成遞迴收 `.yml` 和 `.yaml`,或在文件把這三種寫成『不保證』並釘一條測試。分隔符改用 `^---(\s|$)` 之類的寫法。

### F2:SGC-15 在 `_mapper.Map(d, e);` 和 `app.Map("/x", b => …)` 上誤報
severity: minor
blocking: 否。判準是規則停放級、不接閘,命中只多給人看;但已知誤報欄漏列這兩種,第四道升級條件(誤報一成以下)會被低估。

- spec 段落:範圍 2 的型錄列與規則檔頭『已知漏與誤報』。
引句:「SGC-15(授權掛群組或後備政策)、SGC-17(最小主機自動補)是天生誤報」
- 實跑一:`class A{void M(IMapper _mapper, Dto d, Ent e){ _mapper.Map(d, e); }}` 被 `cs-auth-minimal-endpoint-without-authorization` 命中。這是 AutoMapper 把結果寫進既有物件、丟棄回傳值的寫法。
- 實跑二:`app.Map("/admin", b => b.Run(c => c.Response.WriteAsync("x")));` 也命中。這是 `IApplicationBuilder.Map` 的中介軟體分支,不是端點。
- 原因:regex `\.(MapGet|…|Map)$` 只看方法名。
- 這兩種誤報在規則檔頭和型錄都沒寫。

### F3:SGC-8 在賦值換行時漏報,規則檔頭和型錄沒列
severity: minor
blocking: 否。判準同 F2,停放級;但附錄 G 第三道要求『已知漏各有樣本』,清單沒列全就補不齊。

- spec 段落:範圍 2 型錄列 SGC-8 的『漏』欄。
引句:「SGC-8 不當成跟 CA5359 重疊」
- 實跑一:`h.ServerCertificateCustomValidationCallback =` 換行後接 `(m, c, ch, e) => true;`,0 命中。
- 實跑二:`(m, c, ch, e)` 換行後接 `=> true;`,0 命中。
- 對照:同一個賦值寫在一行,命中。
- 原因:規則 regex 是 `ServerCertificateCustomValidationCallback\s*=.*=>\s*true$`。`.` 不跨行,所以 `=` 與 `=>` 之間只要有換行就不中。
- 這種換行寫法在自動排版後很常見。

### F4:範圍 7 的 `_alert_read` 新寫法遇到具名管道(FIFO)會永遠卡住
severity: minor
blocking: 否。判準是只在把型錄或技能文件路徑指到非一般檔案時發生;但這是新改法造成的退步,舊寫法不會卡。

- spec 段落:範圍 7 改法一。
引句:「其餘就去讀,讀的時候丟 `OSError`(`PermissionError` 是它的子類;上層目錄沒權限也走這裡)」
- 實跑:`mkfifo ff`,再用 `--catalog ff` 跑原型版自檢,15 秒逾時仍未結束。
- 對照:原版 `_alert_read` 先 `Path(path).is_file()`,對 FIFO 回『型錄檔不在』、rc=1。
- 建議:『其餘就去讀』前加 `is_file()` 判斷,不是一般檔就報『不是一般檔』。
- 順帶實測:資料夾、壞符號連結、權限 000 三種都如 spec 所寫(分別報資料夾、不在、讀不到);空檔報『找不到〈告警型錄〉節』、rc=1。

### F5:端點授權範本 T1 在傳統路由(`MapControllerRoute`)下,白名單鍵分不出動作,新增匿名動作不會紅
severity: major
blocking: 是。判準是照 spec 字面實作,範本宣稱的『新增匿名端點要改白名單、多一道人看得到的差異』在傳統路由的 MVC 專案不成立,而 SEC02、SEC03 都綠。

- spec 段落:範圍 3,SEC02 與白名單。
引句:「有後備政策時這支照查——那時匿名端點是唯一的缺口。」
- 實跑:net9 小專案用 `MapControllerRoute("default","{controller=Home}/{action=Index}/{id?}")`,`HomeController` 有兩個 `[AllowAnonymous]` 動作,`Index` 和後來新增的 `DebugDump`。範本原樣、白名單只寫 `ANY /{controller=Home}/{action=Index}/{id?}` 一項,跑 `dotnet test`,SEC01、SEC02、SEC03 全綠(3 過)。
- 原因:範本的 `Keys()` 取 `RoutePattern.RawText`,傳統路由下每個動作的樣板文字相同,也沒有 `HttpMethodMetadata`,所以鍵都是 `ANY /{controller=Home}/{action=Index}/{id?}`。白名單一項就涵蓋所有匿名動作。
- 同樣的鍵碰撞,以 header 或 query 分版本的 API 也可能出現(同方法、同樣板、不同端點)。這個我沒實跑,只從 `Keys()` 的算法推出。
- 建議:鍵加上 `ControllerActionDescriptor` 的 controller 與 action,或在範本前提寫明『只支援屬性路由』,並讓 SEC00 對傳統路由端點報紅。

### F6:SGC-11 被註解或字串裡的 `FallbackPolicy` 字樣壓掉(漏報)
severity: minor
blocking: 否。判準是規則停放級且本來就是清單型,漏的是『給人看的清單』;但『文字比對含註解』這一類沒寫進已知漏。

- spec 段落:範圍 2,SGC-11 的規則描述。
引句:「規則只比 `AddAuthorizationBuilder()` 那一節呼叫自己的文字」
- 實跑一:`s.AddAuthorization(o => { // TODO: set FallbackPolicy later });` 不命中。
- 實跑二:policy 名稱字串 `"FallbackPolicyX"` 也不命中。
- 原因:`not: { regex: 'FallbackPolicy' }` 比對整個呼叫節點的文字,含註解與字串。
- 同族:SGC-15 的 `not regex (Authorize|AllowAnonymous|RequireAuthorization)` 同樣是子字串。處理函式本體只要有 `GetAuthorizedUsers()` 這類詞就整條被壓掉:`app.MapGet("/x", () => "Authorized");` 0 命中。檔頭只列了路由字串與方法名(`"/connect/Authorize"`、`AuthorizeHelper.Handle`)和 `AuthorizeAsync`。
- 建議:把『文字比對含註解、字串、識別字片段』寫成這兩條的同一條已知漏。

### F7:SGC-10 鏈尾是 `.Build()` 時漏報;規則的結構條件沒有樣本守
severity: minor
blocking: 否。判準是停放級;但規則檔頭『已知漏』沒列這種鏈尾,而 spec 自己說這個條件沒例子守。

- spec 段落:範圍 2,SGC-10;〈實測〉十的 mutate 段。
引句:「另外兩個結構條件(只認最外層呼叫、鏈尾要是政策建構方法)拿掉後樣本沒有變紅——**這兩個條件沒有例子守**」
- 實跑:`var x = new CorsPolicyBuilder().SetIsOriginAllowed(_ => true).AllowCredentials().Build();`,0 命中。
- 原因:`has: { field: function, regex: '\.(Allow\w+|SetIsOriginAllowed|With\w+|SetPreflightMaxAge)$' }` 要求最外層呼叫的方法名在這張表裡,`Build` 不在。
- 這是動態 CORS 政策提供者常見的寫法。
- 建議:把『`.Build()` 結尾』寫進已知漏,補一支 `known-miss-` 樣本。

### 其他寫法的結果(不列為 finding)
規則檔頭或型錄已寫的(已知漏與誤報)或沒有實質後果的:
- SGC-7:物件初始化式有命中。`o!.RequireHttpsMetadata = false` 和 `= !true`、`= (false)` 漏報。檔頭已寫『`= !flag`』。
- SGC-12:初始化式有命中。`$"http://{host}"` 和具名常數漏報,屬字面值規則的天生限制。
- SGC-6:註解和字串裡的 `ReadJwtToken` 不誤報。`h?.ReadJwtToken(s)` 有命中。
- SGC-13:`new` 與型別名中間換行有命中。具名常數當金鑰漏報,屬天生限制。
- SGC-14:換行賦值和匿名委派都有命中。
- SGC-17:`#if DEBUG` 包住 `UseAuthentication()` 時仍命中,可接受。`app\n.UseAuthorization();` 和 `app!.UseAuthorization();` 漏報,屬鏈式與換行已知漏的同族。前一句 `Console.WriteLine("UseAuthentication()")` 會壓掉告警,太刻意。
- SGC-10:註解掉的 `//.AllowCredentials()` 不誤報,因為註解落在呼叫節點外。
- 範圍 7:資料夾、壞連結、權限 000 三種的訊息如 spec。BOM 開頭的型錄檔自檢通過,可接受。

**逐節回報**
已讀範圍 2、3、7、8、9、〈不做〉和〈實測〉八到十,另對 `check.py` 的 `_load_rule_dirs`、`_alert_read`、`message_problems` 做了實跑。範圍 1、4、5、6、附錄 B 到 G 沒有針對極端輸入的對象,**已讀,無 finding**。

**計劃牽連的節點**
`bound-tests-gate`、`guard-kill`、`design-loop`、`lumos-cli-lifecycle`、`slim-install-安裝器` 這幾條合約管的是綁定測試、guard kill、注入、sentinel。本計劃動的是 `check.py` 的讀檔、`test_lumos.py` 的兩處斷言和文件,不碰它們。判**不影響**。

**總結:** 最嚴重是 major,共 2 條 blocking(F1、F5)。

**臨時目錄:** 已用 `rm -rf /tmp/lumos-seat-work/CSharp資安靜態檢查/邊界-sonnet` 清掉。
