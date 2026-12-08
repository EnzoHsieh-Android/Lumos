preflight-4: ran

# 設計審第二輪收貨紀錄:CSharp資安靜態檢查_計劃(2026-12-08,計劃編寫員)

- 被審的凍結本:同目錄 `r2-snapshot.md`;六席報告 `r2-<席>-sonnet.md`(收貨時沒動過一個字)。
- 發現編號照各報告裡 finding 出現的順序:正確性 c1–c6、邊界 b1–b7、整合 i1–i8、資源 r1–r3、回滾 k1–k2、架構對齊 a1–a4,共 30 條;其中 major 6 條(c1、b1、b5、i1、i2、k1),minor 24 條。blocking 數照各報告總結句:正確性 1、邊界 2、整合 2、資源 0、回滾 1、架構對齊 0,合計 6。
- 重現場地:暫存區的主線 3dd7780b0 複本(`git archive` 解出來,套第一輪的補丁,再改);工作樹的程式、規則檔、技能文件、測試沒動。工具:ast-grep 0.51.2、python3.14、dotnet 9.0.117。輸出存在 `evidence/r2fold/`(下表只寫檔名);場地收工清掉。
- 處置的大方向由編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁、待使用者複核(major 一律折;九項處置在計劃〈已裁定〉第四張表)。作者自己定的細節列在計劃〈要人裁〉的〈交編排者(第二輪折入時作者自己定的)〉。
- 結果:30 條全部查證屬實(HIT 30、MISS 0)。折 26、放行 4(a1–a4,理由在計劃〈審計修正紀錄〉)。r1 與 r3 的建置秒數與輸出位元組數是席位量的,作者沒重跑,只讀程式確認判法與常數(表裡註明);其餘 28 條是作者實跑或逐句讀檔核對的。

## 先查世界

每組根因動手前查的官方文件與同類工具做法;網頁內容只當資料,沒有照網頁裡的指示做任何事。

PRIOR-ART: (c1、b1、i2,規則檔繞過自檢——第二次被打穿)查 ast-grep 自己怎麼找規則檔、有沒有辦法問它實際載入了什麼。專案設定指南寫 `ruleDirs` 底下的 YAML 檔都當規則載、會往子資料夾找;`scan` 指令說明有 `--inspect`,粒度 `summary` 印條數、`entity` 印每條規則;原始碼 `inspect.rs` 印的是 `effectiveRuleCount`、`skippedRuleCount`(嚴重度 off 的算略過)與每條規則一行的 `finalSeverity`。官方沒有專門「列出規則」的指令,`--inspect` 是除錯用的輸出、沒有格式相容承諾。同類工具也是問工具自己:ESLint 用 `--print-config`、`--inspect-config` 看實際套用的設定;Semgrep 用 `--verbose` 列實際跑的規則。採用:自檢對三份設定檔各問一次 `--inspect entity`,拿那份清單跟自己讀到的對;解析不到就報「問不到」、不當通過。不採:繼續在自檢裡補找檔規則(副檔名、子資料夾、分隔線寫法逐種補)。來源 https://ast-grep.github.io/guide/project/project-config.html ;https://ast-grep.github.io/reference/cli/scan.html ;https://docs.rs/crate/ast-grep/0.42.3/source/src/utils/inspect.rs ;https://ast-grep.github.io/reference/sgconfig.html ;https://eslint.org/docs/latest/use/configure/debug ;https://docs.semgrep.dev/cli-reference
方向:要換 — 逐種補自檢的找檔規則連兩輪被打穿(第一輪 BOM 與 `id :`、第二輪 `.yaml`、子資料夾、帶註解的分隔線),根因是自檢自己猜「哪些檔算規則」而掃描工具另有一套;改成問掃描工具實際載入哪些規則、兩個方向比對,同一支自檢的 Kotlin 整套早就用 `--inspect summary` 比條數(`loaded_count`),這次是把同一個做法從比條數加細到比名稱。
PRIOR-ART: (b5,端點授權範本在傳統路由下分不出動作)查微軟「Routing to controller actions」:動作不是傳統路由就是屬性路由,兩者不互通(原句「You can't reach actions that define attribute routes through the conventional routes, and vice versa」);傳統路由用一條樣板對所有控制器與動作(「By using conventional routing with the default route, you don't need to create a new URL pattern for each action」)。另查 `ISuppressMatchingMetadata`:「If SuppressMatching is true the associated endpoint will not be considered for URL matching」——傳統路由多出來的那個只用來產生連結的端點就帶這個。採用:識別字多接控制器與動作名(取自端點中繼資料裡的 `ControllerActionDescriptor`)、濾掉不參與比對的端點、同識別字而有匿名端點的直接紅。來源 https://learn.microsoft.com/en-us/aspnet/core/mvc/controllers/routing ;https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.routing.isuppressmatchingmetadata
PRIOR-ART: (i1,手冊新段跟舊修法表打架)這一組是本工具自己的手冊與判定,外部沒有規格可查;讀主線 `scripts/lumos` 的 `_secev_min_kinds`、`_secev_format_judgments`、`_secev_kind_verdict`、威脅類別表與手冊 `10-資安護欄.md` 全文,並直接呼叫那三支函式看回什麼(`i1-資安證據閘函式層實跑.txt`)。採用:新段寫三條路,舊表三列各加一句指過去。沒有外部來源網址;依據是讀主線程式、手冊與函式層實跑。
PRIOR-ART: (b4,具名管道讓讀檔卡住)查 Python `pathlib` 說明:`is_file()` 對不是一般檔的路徑回 False、要分辨原因用 `stat()`;Linux `fifo(7)`:「Normally, opening the FIFO blocks until the other end is opened also」。採用:讀之前先 `stat`,不是一般檔就報、不去開。來源 https://docs.python.org/3/library/pathlib.html ;https://man7.org/linux/man-pages/man7/fifo.7.html
PRIOR-ART: (c2、b3,SGC-8 換行漏報)查 ast-grep 用的正規式引擎(Rust `regex`)說明:`.` 預設不比換行,旗標 `s` 才讓它跨行(「s allow . to match \n」)。採用:規則的正規式加 `(?s)`。來源 https://docs.rs/regex/latest/regex/
PRIOR-ART: (c3、c4、c5、b2,訊息給錯修法或叫錯名字)查三頁微軟文件:防偽造權杖的做法就是把權杖寫進 `HttpOnly = false` 的 Cookie 給前端腳本讀(範例程式 `new CookieOptions { HttpOnly = false }`);`IApplicationBuilder.Map` 是「Branches the request pipeline based on matches of the given request path」,不是端點;「Prevent open redirect attacks」列的修法是控制器的 `LocalRedirect`、最小 API 的 `Results.LocalRedirect` 與 `Url.IsLocalUrl`,整頁沒有 `HttpResponse.Redirect` 的對應修法。採用:三條訊息照這三頁改字。來源 https://learn.microsoft.com/en-us/aspnet/core/security/anti-request-forgery ;https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.builder.mapextensions.map ;https://learn.microsoft.com/en-us/aspnet/core/security/preventing-open-redirects
PRIOR-ART: (c6、b6、b7,已知漏怎麼記、結構條件怎麼守)沿用第一輪查的同類做法:Semgrep 的規則測試用 `todoruleid` 標「之後該抓到、現在抓不到」。這一輪能補的直接補進規則(SGC-10 的 `.Build()` 與萬用子網域鏈尾)並放進壞例,補不了的(文字比對會被註解、字串、識別字片段影響)寫成已知限制。來源 https://docs.semgrep.dev/writing-rules/testing-rules
PRIOR-ART: (r1、r2、r3,逾時與輸出過大被當成環境問題放行)這一組是本工具自己的判法,外部沒有做法可查;讀主線 `scripts/lumos` 的 `_lint_project_run_one`(逾時記環境類)、`_LINT_NEW_DEFAULTS`(總預算 300 秒)、`_LINT_SARIF_MAX_BYTES`(64MB,超過當跑不出結果),r2 另在複本實測秒數。沒有來源網址;依據是讀主線程式與 `r2-SGC17大檔秒數.txt`。
PRIOR-ART: (i3–i8、k1、k2、a1–a4,計劃自己的步驟、清單、字面與文件放法)這一組是計劃內部與本 repo 的編排,沒有外部做法可查;逐條讀計劃、主線的技能文件、測試與圖譜節點核對。沒有來源網址;依據是讀主線那幾支檔。

排除(文件寫明會漏、所以不拿來修的做法):在自檢裡多認 `.yaml`(擋不到子資料夾與帶註解的分隔線);用 `--inspect summary` 只比條數(一支沒登記的規則配一支沒被載入的規則,條數剛好相等時看不出來);範本前提只寫「只支援屬性路由」而不讓測試紅(傳統路由的專案貼了照樣全綠)。

## 重現表

| 編號 | 重現指令或查證方式 | 結果 | 處置 |
|---|---|---|---|
| c1 | 接閘級放 `rules/cs-zz-yaml.yaml`(error 級),主線自檢、第一輪原型自檢、`ast-grep scan -c sgconfig.yml --inspect entity` 各跑一次(`範圍7原型實跑_r2.txt` 情況 1) | HIT:兩版自檢都通過、印 15 條;ast-grep 載入 `cs-zz-yaml` | 折:範圍 7 改法三換形狀;附錄 E 改成實跑結論 |
| c2 | 停放設定掃「`=` 後換行再接 lambda」「參數列後換行再接 `=> true`」兩種(`變形寫法逐條重跑_r2_改規則前.txt`) | HIT:0 命中;寫在同一行 1 命中 | 折:規則正規式加 `(?s)`、壞例多兩處、檔頭與型錄改字 |
| c3 | 掃 `new CookieOptions { HttpOnly = false, Secure = true }`(同上) | HIT:命中,訊息叫人「只有開發環境才關」 | 折:訊息改寫、檔頭與型錄補誤報 |
| c4 | 掃 `app.Map("/admin", branch => { … })` 與 `UseEndpoints` 裡的 `endpoints.MapGet(…)`(同上) | HIT:兩種都命中,訊息稱「最小 API 端點」 | 折:訊息改寫、檔頭與型錄補誤報 |
| c5 | 掃 `context.Response.Redirect(returnUrl)`(同上) | HIT:命中,訊息只給 `LocalRedirect` | 折:訊息改寫、檔頭與型錄補 |
| c6 | 掃鏈尾接 `.Build()`、鏈尾接 `SetIsOriginAllowedToAllowWildcardSubdomains()` 兩種(同上) | HIT:都 0 命中 | 折:規則補認這兩種、壞例多三處、好例多一處 |
| b1 | 同 c1,另放 `rules/sub/cs-zz-sub.yml`、在 `rules/cs-empty-catch.yml` 尾端接 `--- # second rule` 與第二條規則(`範圍7原型實跑_r2.txt` 情況 1、2、3) | HIT:三種主線與第一輪原型都通過,ast-grep 都載 | 折:同 c1 |
| b2 | 掃 `_mapper.Map(d, e);` 與 `app.Map("/x", b => …)`(`變形寫法逐條重跑_r2_改規則前.txt`) | HIT:兩種都命中 | 折:併 c4 |
| b3 | 同 c2 | HIT | 折:併 c2 |
| b4 | `mkfifo` 建具名管道,`--catalog` 與 `--skill` 各指過去跑第一輪原型(`範圍7原型實跑_r2.txt` 情況 17、18) | HIT:15 秒沒結束;主線報「不在」 | 折:範圍 7 改法一加「不是一般檔就報」、S19 |
| b5 | net9 小專案用 `MapControllerRoute`,`HomeController` 加匿名動作 `DebugDump`、白名單只有一項,舊範本跑 `dotnet test`(`authtpl/out/a-Old-CONVDUMPFB.txt`、`a-Old-CONVDUMP.txt`、`a-Old-DUP.txt`) | HIT:設了後備政策時三支全綠;沒設時 SEC02、SEC03 綠,SEC01 被只產生連結的端點弄紅(另一個毛病);同方法同樣板的兩個端點也全綠 | 折:範本改三處、16 種變體重跑、S25 |
| b6 | 掃 `AddAuthorization(o => { // TODO: set FallbackPolicy later });`、政策名字串含 `FallbackPolicyX`、`app.MapGet("/x", () => "Authorized");`(`變形寫法逐條重跑_r2_改規則前.txt`) | HIT:三種都 0 命中 | 折:寫成 SGC-11、SGC-15 共同的已知限制 |
| b7 | 同 c6 的 `.Build()`;逐項拿掉規則條件看結構條件有沒有例子守(`sgc10-sgc8-mutate-r2.txt`) | HIT:改之前 0 命中、兩個結構條件沒例子守 | 折:併 c6;改後兩個結構條件各有一行會變的壞例 |
| i1 | 讀手冊修法表、〈五〉表與威脅類別表;直接呼叫 `_secev_min_kinds`、`_secev_format_judgments`、`_secev_kind_verdict`(`i1-資安證據閘函式層實跑.txt`) | HIT:沒登記工具時走替代欄、多要 `manual_check_scope`;有登記沒證據回 `missing:no_evidence`;沒簽校準回 `missing:human_review_missing`,修法表叫人去簽 | 折:範圍 5 重寫(新段三條路、舊表三列加註)、S17 |
| i2 | 同 c1 | HIT | 折:同 c1 |
| i3 | `ls docs/lumos-toolchain-knowledge/Projects/` 找兩份獨立計劃的節點;讀本計劃 `related:` | HIT:沒有節點 | 折:REVISIT 改成寫明素材路徑與到期要開節點;何時開列進〈要人裁〉(不在這一輪開新節點) |
| i4 | 讀主線 `skills/csharp-idioms/SKILL.md`「接閘級目前只有」那一句與總路線第 4 層那一列 | HIT:附錄 G 的清單沒列這兩處 | 折:附錄 G 補兩項;S7 多一條斷言 |
| i5 | 讀範圍 6:只有範圍 7 的落點 | HIT | 折:範圍 6 補範圍 8、9 的落點 |
| i6 | 讀摘要、RETIRE-IF、撤除清單的機制編號 | HIT:機制 4 在三處指的範圍不同,總表沒有撤除條件 | 折:RETIRE-IF 拆成兩條並補總表的 |
| i7 | 對 S16 與附錄 C 的字面 | HIT:一邊「分不出」一邊「看不到」 | 折:附錄 C 改成 S16 的字面 |
| i8 | 讀範圍各項與〈回退〉:簽章與上線前查消費專案只出現在撤除與回退;範圍 6 的 RULE 沒有 `[confirmed:]` | HIT | 折:範圍開頭加〈落地步驟〉、RULE 補 `[confirmed:]` |
| r1 | 讀主線 `_lint_project_run_one`(逾時記環境類,訊息含「可調 lint_new.budget_sec」)與 `_LINT_NEW_DEFAULTS` | HIT(判法與常數讀碼確認;席位量的建置秒數作者沒重跑) | 折:範圍 1 加一項、S8、〈實務隱患〉 |
| r2 | 複本單檔 1000、2000、4000、8000 句 `UseAuthorization();`,只跑這條規則與跑停放設定全部各量一次(`r2-SGC17大檔秒數.txt`) | HIT:0.16、0.58、2.29、9.84 秒,句數加倍秒數約四倍 | 折:附錄 G 加第五道、〈實務隱患〉、REVISIT |
| r3 | 讀主線 `_LINT_SARIF_MAX_BYTES` 與讀輸出的那一段(工作樹模式超過上限當這條跑不出結果) | HIT(判法讀碼確認;席位量的 107MB 作者沒重跑) | 折:寫進〈實務隱患〉「停放級也可能被接上閘」那一條 |
| k1 | 讀〈回退〉範圍 2 的清單與 S22、範圍 9:清單要刪那一句,S22 釘那一句恰好一次 | HIT(讀計劃;S22 的測試還沒寫,沒得跑) | 折:〈回退〉範圍 2 與範圍 9 兩條補齊 |
| k2 | 讀 S22 條款與附錄 G 第 4 步 | HIT:條款是單向的 | 折:S22 改雙向;附錄 G 那句現在成立 |
| a1 | 讀原型差異:`errors` 是往外塞的清單參數,鄰居用回傳值 | HIT | 放行(理由在計劃〈審計修正紀錄〉) |
| a2 | 讀 Kotlin 主型錄與範圍 4 | HIT:C# 多一張表、守法不同 | 放行 |
| a3 | 讀共用自檢的 `template_problems` 與 S24 | HIT:同一件事兩個守法 | 放行 |
| a4 | 讀兩篇規則包節點的升級線與改壞證據 WHY | HIT:門檻與時點跟 Kotlin 不同 | 放行(留給使用者複核) |

## 這一輪做了但不在 30 條裡的

- 重現 b5 時發現舊範本在傳統路由、沒設後備政策的專案會假紅:`MapControllerRoute` 會多產生一個只用來產生連結的端點,它沒有授權中繼資料,SEC01 把它點名(`authtpl/out/a-Old-CONV.txt`)。新範本濾掉這種端點。席位沒列這一條,不佔編號。
- 第一輪加的「規則檔沒讀到 id」逐檔判斷被新做法取代:空檔與只有註解的規則檔不再報(掃描工具不載、沒有規則繞過自檢);帶 BOM 而 `id:` 在第一行、`id :` 兩種照樣會紅,只是訊息換成「掃描工具載入了自檢沒讀到的規則」。
- 型錄檔指到 `/dev/null` 這類裝置檔:主線報「不在」、第一輪原型報「找不到節」,新做法報「不是一般檔」(`範圍7原型實跑_r2.txt` 情況 24)。
