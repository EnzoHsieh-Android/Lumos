severity: minor

這一輪沒有重大問題。上一輪那條重大問題,在不需要 .NET 的測試範圍內確認修好了。另有四條小問題。

### F1 測試專案的組件名跟 csproj 檔名不同時,放行鑰匙會帶到輸出資料夾(題 be-api-compat)
severity: minor
blocking: 否
引句:「var home = Up(output, d => File.Exists(Path.Combine(d.FullName, typeof(ApiGuardTests).Assembly.GetName().Name + ".csproj"))) ?? output;」
file: `configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs:166`
依據: file: `configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs:166`
歸因: 未判定(只讀了程式;我不能跑 dotnet,也沒跑舊版)

1. 輸入:`tests/App.Tests/App.Tests.csproj` 裡寫了 `<AssemblyName>Acme.App.Tests</AssemblyName>`,或開了 `UseArtifactsOutput`。
2. 往上找不到同名的 csproj(或 artifacts 配置下根本不在上層),`home` 退回輸出資料夾。
3. 鑰匙會變成 `api:公開:tests/App.Tests/bin/Debug/net10.0 GET /list` 這種形狀,artifacts 配置則是 `artifacts/bin/...`。
4. 後果:框架從 net10 升 net11,或換建置組態,舊放行就對不上、重新變紅。一次編多個框架時,同一處要放行多次。這不會誤放,只會多紅。
5. ⚠ 請編排者用真的 .NET 驗一次:改 `AssemblyName` 後看印出的鑰匙。

### F2 忽略寫法 `/**/bin/` 現在被判成沒忽略
severity: minor
blocking: 否
引句:「pat = rf"(?:\*\*/)?{base}/?|\*\*/{base}/\*\*?"」
file: `scripts/new_project.py:183`
依據: repro: `git check-ignore -q src/App/bin/a.dll`(`.gitignore` 分別寫下列各行),再拿新舊正規式比對同一行
```
git 對照:  '/**/bin/'  ours False  git True
           '**/**/bin' ours False  git True
新舊對照:  /**/bin/ old True new False
           **/**/bin old False new False
```
歸因: 有證據的修復回歸(僅 `/**/bin/` 這一種,上面第二段新舊正規式對照);`**/**/bin` 是新舊都漏。

1. 輸入:`.gitignore` 寫 `/**/bin/`。git 會忽略 `src/App/bin`。
2. 新判斷回 False,畫面多一句缺 `bin/` 的提醒。
3. 影響只到提醒文字。這兩種寫法很少見;常見寫法的測試全過。

### F3 起始檔寫下去、但某道閘被明寫關掉時,仍點名那一步雲端沒查
severity: minor
blocking: 否
引句:「opened = [name for _key, name, _cmd in _DN_STEPS] if not cx.no_starter else _dn_on(cx) if "csharp" in cx.stacks else []」
file: `scripts/new_project.py:301`
依據: repro: 空專案,`.lumos/config.json` 寫 `{"vuln_scan":{"gate":"off"}}`,自帶一支沒有那兩步的 `ci.yml`,跑 `lumos init --name p --stack csharp`
```
⚠ 雲端檢查檔裡沒有「套件漏洞」「守門測試與必中的壞程式」,雲端不會查;把這一段貼進步驟裡。…
跑完後的設定: "vuln_scan": {"gate": "off"}, "dotnet_checks": {"gate": "block"}
```
歸因: 未判定(舊版沒實跑)

1. 寫起始檔時不看實際設定,一律把兩道都當成這次要開。
2. 既有的 `gate: off` 合併時不會被蓋掉,所以套件漏洞仍是關的,卻被點名。
3. 這跟 S14 寫的「只點名已開那道閘少的那一步」不合。照貼也不會紅,因為那一步會自己講沒開。

### F4 計劃筆記的放行段落還寫舊的鑰匙格式
severity: minor
blocking: 否
引句:「| 守門測試的放行鑰匙帶測試專案的資料夾 | 同名的專案可以在不同資料夾,專案名分不開 |」
file: `docs/lumos-toolchain-knowledge/Projects/CSharp新專案起點就擋得住_計劃.md:129`
依據: file: `docs/lumos-toolchain-knowledge/Projects/CSharp新專案起點就擋得住_計劃.md:129`
歸因: 未判定

1. 第 129 行仍寫「端點前面帶網站專案的名字,例如 `api:公開:App GET /list`」。同一篇的依據表與條款紀錄已改成資料夾。
2. 照這行手打放行,格式檢查會收下,但對不上任何一處,推送照擋。
3. 擋下訊息會印正確的整行,所以實際踩到的機會低。

## 複看三問

**① 上一輪的重大問題修好了嗎?** 修好了。我在自己的複本裡跑了:

| 測試 | 結果 | 涵蓋的修正項 |
|---|---|---|
| `t_starter_never_half` | 51 passed | 1(含「補齊之後雲端也接上了」)、6、7 |
| `t_newproj_ci_has_vuln_and_probe` | 14 passed | 2、3、起點是空的時的訊息 |
| `t_newproj_risk_paths_waits_for_human` | 7 passed | 8 的其中一支 |

- 第 4、5 項(放行鑰匙、帶型別參數的資料庫類別)的 .NET 那一半我沒跑,靠讀程式。帶型別參數的判斷邏輯沒找到會漏掉「以前有查、現在不查」的情況。
- 第 8 項不是放鬆:兩支測試只多了 `tools=("ast-grep",)`,斷言沒動。

**② 有沒有弄壞別的行為、夾帶無關改動?** 沒看到無關改動。文件裡補的 `$FROM` 說明與本輪修正有關。行為上的副作用只有上面 F1 到 F3。另一句帶過:「舊版工具」那句提醒沒先看雲端檔裡是否真有那兩步,專案自帶雲端檔又沒貼時,「推上去會紅」講得太滿。

**③ 新檔跟同類檔做法一不一樣?** 這批沒有新檔。

## 資料狀態五問
- **新舊互讀**:舊格式的放行鑰匙(帶網站名)在新守門測試下對不上,只會多紅,不會誤放。整個功能的起點是 `411a273e1`,我沒查舊格式有沒有發佈出去過。
- **寫一半**:這批沒有新增寫檔路徑;雲端檔與設定沿用既有的寫法。
- **衍生資料**:放行鑰匙是由資料夾位置算出來的,搬專案要重做(筆記已寫明代價);F1 是它的例外情況。
- **時間**:這批沒動日期比較。
- **不可逆**:已有的雲端檔不蓋,沒有新增刪除或覆寫。

## 角色卡
- **be-api-compat**:放行鑰匙格式改了,見 F1 與上面「新舊互讀」。指令介面只多了錯誤訊息文字。
- **be-authz**:這批沒有新增或改動端點。守門測試的「公開」判斷沒動。

## 固定席節點
- **bound-tests-gate、guard-kill**:這批沒動綁定測試的執行與 `guard kill` 的離開碼,不影響。
- **lumos-cli-lifecycle**:沒動 re-inject 的 sentinel 寫法,不影響。
- **lumos-cli-read**:沒動 search,不影響。
- **測試假綠形態**:新增的 `_ignores` 對照測試拿真的 `git check-ignore` 當判準,不是重寫實作。
- **測試執行器、pitfalls-code-loop**:只改測試內容與 `--diff` 錯誤訊息,不影響分片與分級。
- **專案檢查總表**(家節點):`_ci_state` 改用共用的 `_DN_STEPS`,三個欄位的值跟原本相同。
- **其餘只列名的節點**:沒逐篇讀。

## 證據包
誤報: Efe500e101d7f, E002b8c24e55e 理由:兩處都是 `with open(...)`,檔案會自動關閉,而且這批沒改到這兩段。

秘密掃描那一項是「部分沒檢查」(有 1 支太大或讀不到的檔),我沒另外掃。

## 我沒驗的
- 所有要跑 `dotnet` 的部分,包括守門測試的紅與綠、F1 的實際鑰匙。
- 全套測試、`t_newproj_writes_all_for_stack`、`t_guard_tests_catch`。
- 雲端檢查檔在 GitHub 上的實跑。

臨時目錄 `/tmp/lumos-seat-work/code-csharp-starter-guards/r3-正確性` 留給編排者刪。

最高等級:minor
