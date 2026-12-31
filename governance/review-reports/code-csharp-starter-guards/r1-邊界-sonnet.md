severity: major

### F1 守門測試紅在泛型型別的欄位時,印出的放行指令照抄也放不掉
severity: major
blocking: 是
引句:「return _lint_waive_cmd({"key": key, "rule": "dotnet-checks"})」
file: `scripts/lumos:76551`
依據: repro: 假 dotnet 讓金額測試回一把含反引號的鑰匙,再跑 `lumos dotnet-checks --diff $S..$S`
```
擋下:C# 起點檢查——1 筆要處理
  - 金額:Shop.Line`1[[System.Int32, System.Private.CoreLib]].Price → 浮點(tests/T/T.csproj)
      lumos lint-waive 'api:金額:Shop.Line'"'"'1[[System.Int32, System.Private.CoreLib]].Price' --rule dotnet-checks --note "<為什麼放行>"
rc=1
```
1. 輸入:回應型別是自己寫的泛型類別 `Line<T>`,裡面有 `double Price`。
2. 守門測試的 `Fields()` 會收建構後的泛型型別,`Name(p)` 用 `DeclaringType.FullName`,所以鑰匙裡是 ``Line`1[[…]]``。這一步是讀碼判定,沒有跑 dotnet。
3. `_lint_waive_cmd` 先過 `_lint_waive_part`(`scripts/lumos:58213`),把反引號換成單引號。
4. 照抄執行後,放行檔存的是 `Line'1`。測試的 `Waived().Contains` 要完全相同,所以永遠對不上,推送一直擋,也沒有任何提示說明原因。上面的重現已證實:指令解出來的鑰匙與原鑰匙不同。
5. 同一把鑰匙另有一個問題:`FullName` 的型別參數帶組件版本(`Version=…`)。型別參數是自家類別時,版本號一升,已放行的鑰匙就失效。
6. 這違反 S9「印可照抄的放行指令」。修法方向是欄位名改用不含反引號與組件資訊的穩定寫法。

### F2 守門測試的結果檔全過就算通過,不看 dotnet test 的離開碼
severity: minor
blocking: 否
引句:「if name and r.get("outcome") in ("Passed", "Failed"):」
file: `scripts/lumos:76571`
依據: repro: 假 `dotnet test` 離開碼 1、結果檔裡四支全是 Passed,分別跑不帶與帶 `--ci`
```
C# 起點檢查:通過,看了 5 樣。
rc=0
C# 起點檢查:通過,看了 5 樣。
rc=0
```
1. `_dc_guard` 解得出 `g.trx` 之後,完全不用 `rc`。
2. ⚠ 實際觸發情境未能重現(本席不准跑 dotnet):測試專案寫 `<TargetFrameworks>net8.0;net10.0</TargetFrameworks>` 時,固定的 `LogFileName=g.trx` 會讓各框架互相覆寫結果檔,只剩最後寫的那份。
3. 這時一個框架紅、另一個綠,本閘可能印「通過」。所以先降一級。
4. 請編排者用真 dotnet 跑一次多框架專案。若確認覆寫,這條應升級:每個框架各用一個結果檔,或在 `rc != 0` 且沒有任何 Failed 時記成沒查到。
5. 起始的雲端範本另有 `dotnet test` 步驟會擋下,所以漏的主要是本機推送。

### F3 浮點金額放在清單或陣列裡不會紅
severity: minor
blocking: 否
引句:「Word().Matches(p.Name).Any(w => Money.Contains(w.Value.ToLowerInvariant()))」
file: `configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs:61`
依據: rule:Projects/CSharp新專案起點就擋得住_計劃#S8
1. 輸入:`public List<double> Prices` 或 `public double[] Fees`。
2. 同一行的型別判斷是 `Bare(p.PropertyType)`,它只拆 `Nullable`。清單與陣列不等於 `double`,所以不紅,儘管 `prices`、`fees` 特意列在字表裡。
3. 字表另缺 `amounts`、`costs`、`payments` 等複數。
4. 未能重現(沒跑 dotnet),是讀碼判定。

### F4 兩個同名的網站專案共用同一把「涵蓋」放行
severity: minor
blocking: 否
引句:「key = "api:涵蓋:" + os.path.splitext(os.path.basename(rel))[0]」
file: `scripts/lumos:76674`
依據: file: `scripts/lumos:76674`
1. 輸入:`src/Admin/Web.csproj` 與 `src/Shop/Web.csproj`,兩個都沒有守門測試。
2. 兩者的鑰匙都是 `api:涵蓋:Web`。替後台寫的一筆理由會同時放掉對外那個,之後新增的同名專案也一併放掉。

### F5 整條人工驗條款放行帶 `--until` 會被默默吃掉
severity: minor
blocking: 否
引句:「if key.startswith(_CHOICE_CLAUSE_PREFIX):」
file: `scripts/lumos:58569`
依據: rule:Projects/CSharp新專案起點就擋得住_計劃#S2
1. 輸入:`lumos lint-waive choice-clause:Projects/X_計劃#S1 --until 2027-01-01 --note …`。
2. 這條路在 `_lint_waive_prep` 之前就 return,走不到「`--until` 只給套件漏洞」的檢查。
3. 使用者會以為這筆放行有到期日,實際是永久的。計劃寫的是「其他前綴帶了就拒收」。

### 證據包逐筆
誤報: Ebcfc45369866, E29f3b3239ff3 理由:兩處(`_dn_read` 讀檔、`_dc_probe` 寫檔)都用 `with open(...)`,確定會關。

秘密掃描「1 支太大或讀不到的檔沒看到」:本席沒有追是哪一支。

### 固定席節點
- **bound-tests-gate、guard-kill**:合約綁的 `code-loop check` 與 `guard kill` 路徑沒改。掛鉤只多接兩道閘,照 `pp_record_block` 與中斷即停的既有寫法,不影響。
- **lumos-cli-lifecycle、lumos-cli-read**:沒有動 re-inject 與 search,不影響。
- **pitfalls-code-loop、測試假綠形態、測試執行器**:我的範圍沒有改分級、記帳或執行器邏輯,不影響。
- **其他只列名的節點**:未逐篇讀。

### 查過範圍
- 沒跑任何 `test_lumos.py` 子集,也沒跑 dotnet。
- 重現用的臨時目錄已照指定指令刪除,版本庫沒有改動。
- F1、F2 的重現是我自寫的假 dotnet 與臨時專案。

總結:最高 major(F1)。
