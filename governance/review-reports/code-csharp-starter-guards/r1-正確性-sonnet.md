severity: major

### F1 專案全在子模組裡時,兩道閘都回 0、講沒有東西可查,帶 `--ci` 也一樣

severity: major

blocking: 是

引句:「_ss_say(f"{g['name']}:沒有東西可查——被推那一版沒有 .NET 專案檔。")」

file: `scripts/lumos:76792`

依據: repro: 臨時 repo 兩道閘設 block,第二筆提交只加一個子模組指標(`git update-index --add --cacheinfo 160000,<sha>,src`),再跑 `python3.14 scripts/lumos vuln-scan --diff A..B --ci --repo <臨時repo>`,`dotnet-checks` 同法

```
vuln-scan rc= 0  套件漏洞閘:沒有東西可查——被推那一版沒有 .NET 專案檔。
dotnet-checks rc= 0  C# 起點檢查:沒有東西可查——被推那一版沒有 .NET 專案檔。
```

1. 輸入:外層 repo 的 .NET 專案全部放在子模組裡。
2. `_dn_files`(`scripts/lumos:76422`)把「子模組裡的專案沒查」放進 `run.said`,回傳的檔案清單裡沒有任何專案檔。
3. `_vs_work`、`_dc_work` 回 False,`_dn_look` 直接印「沒有東西可查」、記一筆 passed、回 0。這條路不經過 `_dn_finish`,`run.said` 整個丟掉。
4. 結果:一個專案都沒查,本機與雲端都算通過,畫面連子模組那一句都沒有。
5. 計劃〈做法〉寫「有子模組時多印一行「子模組裡的專案沒查」」,離開碼規定「一個專案都沒查到 → 3」,帶 `--ci` 時應為 1。
6. `test_csharp_starter.py` 裡搜不到任何子模組案例。

### F2 守門測試只讀 `g.trx`,`dotnet test` 的離開碼丟掉不看;固定檔名在多框架專案會互蓋

severity: major

blocking: 是

引句:「rows = [r for r in ET.parse(os.path.join(d, "g.trx")).iter() if r.tag.endswith("}UnitTestResult")]」

file: `scripts/lumos:76564`

依據: repro: 在複本載入 `scripts/lumos`,把 `run.dotnet` 換成替身(寫一份四支全 Passed 的 `g.trx`,回離開碼 1 與一行 net8.0 失敗訊息),呼叫 `_dc_guard(run, "tests/T/T.csproj")`

```
guard red= [] unknown= [] checked= 4
```

1. `_dc_guard` 只在結果檔解析失敗時才用 `rc`。結果檔讀得出、四支都 Passed 時,`dotnet test` 回 1 也當通過。
2. 具體輸入:守門測試專案寫 `<TargetFrameworks>net8.0;net10.0</TargetFrameworks>`。指令固定 `LogFileName=g.trx`,兩個框架寫同一支檔。net8.0 有紅、net10.0 全綠且後寫時,紅的結果被蓋掉,這道閘回 0。
3. 另一個輸入:使用者在 `ApiGuardTests` 類別裡自己加第五支測試而它紅了。它不在 `_DC_TESTS` 裡,離開碼又沒看,一樣通過。
4. 已重現的是「離開碼 1 加全 Passed 結果檔 → 通過」。
5. ⚠ 真的 `dotnet test` 是否互蓋我沒有跑(本機限制),請編排者用雙框架守門專案代跑。網路資料顯示固定檔名互蓋會印「Overwriting results file」,但行為隨 VSTest 版本而異([vstest PR 1877](https://github.com/microsoft/vstest/pull/1877)、[vstest PR 15788](https://gh.r-mj.com/microsoft/vstest/pull/15788))。
6. 假 dotnet 只模擬單一框架,且紅的時候結果檔一定有 Failed,所以現有測試抓不到這兩種情況。

### 證據包與 manifest

誤報: Ebcfc45369866, E29f3b3239ff3 理由:兩處(`_dn_read` 讀檔、`_dc_probe` 寫小專案)都用 `with open(...)`,例外路徑也會關檔。

秘密掃描有 1 支檔太大或讀不到而沒看,我沒有另外查那支檔。

### 固定席筆記
- `bound-tests` ★INVARIANT★:不影響。這包沒改 code-loop check 的判定,只在掛鉤多加兩道閘。
- `guard-kill` ★INVARIANT★:不影響。新程式只呼叫 `_kill_run`,沒改它,也沒改 guard kill 的離開碼。
- `lumos-cli-lifecycle`、`lumos-cli-read` ★INVARIANT★:不影響。沒動 re-inject 與 search。
- `測試假綠形態` ★INVARIANT★:這條管修 bug 的翻紅釘,這次是新功能,不適用。測試缺口已寫在 F1、F2。
- `pitfalls-code-loop`、`測試執行器`、事故筆記「code-loop 守衛 main-direct 盲區」:從這包看不到相關行為改動。
- 只列名、超出上限的節點:沒有逐篇讀。

### 角色題
- be-api-compat:放行檔多了 `until` 欄位;舊紀錄沒有這欄,也不會出現 `vuln:` 鍵,新舊互讀沒看到問題。
- be-authz:這包是命令列工具,沒有對外端點。起始檔的授權寫法在別包。

### 範圍與清理
我跑了上面兩個重現,沒有跑任何既有測試,也沒跑 `dotnet`。`test_csharp_starter.py` 只讀了前段與假工具部分,沒有逐支做改壞驗證。自己那一層臨時目錄已用指定的字面指令刪除。

總結:max severity = major
