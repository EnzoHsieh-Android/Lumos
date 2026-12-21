# code-CSharp測試比對第二版 r2 收貨紀錄

- 迴圈:code-CSharp測試比對第二版,tier standard,第 2 輪(修補差異輪)。
- 席位(2 席,全部收齊才落地):正確性-sonnet(單審查員,修補差異加完整快照當上下文)、架構對齊-sonnet(修補差異)。
- 凍結:r2-snapshot.patch(完整改動,sha256 63e67575c95e57f09d791d7555d64aa084139e42476729786ae8fe355a0fb7a3);r2-repair.patch(修補差異,sha256 b8e1bf8f09c3d2d3394946ec2cb0406996a8ca297044d20169d6fffe4ebf6f52);來源 r2-repair-binding.json;待驗案例 r2-behavior-cases.md。base_commit 20054b9ced04a7c11343c539aada37b5484d74c6。
- 機械收貨:兩份 quote-check 全數錨定、refcheck 全 ok、seat-check 只有 unreported 觀測、report-normalize 兩份都已正規化。審查席沒有動 repo(git status 只有卷證檔,reflog 只有編排者自己的提交)。正確性席自述刪了自己跑測試留下的暫存現場;架構對齊席沒開臨時目錄。

## 發現編號

| 帳上編號 | 席 | 原編號 | 一句 |
|---|---|---|---|
| K1 | 正確性-sonnet | F1 | 跳過條件裡只改字串,修後不再列新加跳過 |
| K2 | 正確性-sonnet | F2 | 內插字串洞裡只改空白被列成期望值被改 |
| K3 | 正確性-sonnet | F3 | 本體 #if 扣外層條件、C# 紅燈版旗標改壞測試照綠 |
| Y1 | 架構對齊-sonnet | F1 | `_tg_pairs` 預設分支沒有呼叫端,計劃那句跟程式不符 |
| Y2 | 架構對齊-sonnet | F2 | 「只含目標框架符號」規則在兩個函式各寫一份 |

## 重現表

| 編號 | 重現輸入 | 修前(beb37b77) | 修後(20054b9c) | 判定 |
|---|---|---|---|---|
| K1 | `Skip.If(env == "CI", "r")` 改成 `env == ""`;`Skip.If(Env.Get("A") == null)` 改成 `"B"` | 列 skip-added | 0 | HIT(新測試 t_tq_guard_cs2_r2_skip_condition_strings 在 20054b9c 上 4 條紅) |
| K2 | `Assert.Equal($"{ x } y", F())` 改成 `$"{x} y"` | 0 | expected-changed | HIT(讀程式核對:字串遮罩把內插洞整段算字串) |
| K3 | 拿掉 `c in outer or`、C# 紅燈版旗標改 True,跑 `-k tq_guard_cs2` | — | 照綠 | HIT(編排者照做一次,結果同) |
| Y1 | grep `_tg_pairs(` | — | 只有一處呼叫、都帶 key | HIT |
| Y2 | 讀 `_tg_cs_if_reasons` 與 `_tg_cs_body_if_reasons` | — | 同一句正則兩份 | HIT |

## 修補因果(歸因)

- K1:有證據的修復回歸。r1 為了消掉 B3(只改理由字串被誤報)把跳過身分改取判讀文字,判讀文字裡所有字串內容都已抹掉,條件裡的字串跟著不見。兩版同一案例:修前列、修後不列(正確性席兩版命令與輸出見席報告;編排者在修後版用新測試重現 4 條紅)。
- K2:有證據的修復回歸。r1 的 B2(字串裡的空白算內容)副作用;內插洞裡的程式碼也算進字串。
- K3:有證據的原有漏查(兩個欄位是 r1 新增,r1 補的測試沒守到)。
- Y1、Y2:有證據的修復回歸(r1 收進語言表與新增本體 #if 判讀時造成),屬架構一致性,不影響行為。
- `--regression-set` 照上面填 K1、K2、Y1、Y2。

## 先查世界

- PRIOR-ART: 跳過理由與條件分開(K1)——xUnit 的 `Skip.If(condition, reason)`、NUnit 的 `Assert.Ignore(message)`、MSTest 的 `Assert.Inconclusive(message)` 都是「條件引數 + 字串訊息引數」的形狀,訊息只給人看、不影響是否跳過;採用:只把「整個引數就是一個字串」的引數(含具名引數 `reason:`)當理由抹掉,條件裡的字串照留。https://github.com/AArnott/Xunit.SkippableFact 、https://docs.nunit.org/articles/nunit/writing-tests/assertions/special-assertions/Assert.Ignore.html 、https://learn.microsoft.com/dotnet/api/microsoft.visualstudio.testtools.unittesting.assert.inconclusive
- PRIOR-ART: 內插字串洞裡的空白(K2)——C# 規格把內插字串的洞當成一般運算式(洞裡的空白不是字串內容);要分出洞的範圍得照語彙規則掃內插字串,這套近似判讀的字串遮罩是整段算。這次不修,寫進抓不到清單(誤報、可用 lint-waive 放行)。https://learn.microsoft.com/dotnet/csharp/language-reference/tokens/interpolated
- PRIOR-ART: 走不到的防線(K3 紅燈版旗標)——lumos-code-loop〈連兩輪測試缺口就機械式改壞一遍〉:存活落在碰不到的分支時刪掉那段程式,不補測試也不只寫等價理由;採用,拿掉 `red_light` 旗標與篩選,因為紅燈版紀錄的測試檔路徑只收 Kotlin/Java 副檔名(`_tg_rb_entry`),C# 那筆在那裡就被判成讀不到。
- 方向:K1 那組(跳過身分)在 r1(B3)與 r2(K1)連兩輪出現,這輪有 major,要查方向。方向:對 — 「條件改了算新增、理由與排版不算」這個判準不變,錯的是取身分的那段文字(r1 取判讀文字、所有字串一起抹);改成逐引數判斷、只抹理由引數,跟 xUnit SkippableFact 與 NUnit 的引數形狀一致(兩個來源見上),不換形狀。

## 分組與修法

1. **跳過身分(K1)**:新增 `_tg_cs_skip_ident`,逐引數取保留字串版、去字串外空白;整個引數是字串(含 `reason:` 具名引數、內插字串)換成空字串。先寫測試 t_tq_guard_cs2_r2_skip_condition_strings(8 案:條件字串改三種列、只改理由三種不列、條件字串加空白列、字串外加空白不列),修前紅 4 條、修後全綠。
2. **寫進限制(K2)**:`_TG_LIMITS`、測試品質標準、計劃〈天花板〉第 9 項同步加「洞裡只改空白會被列成期望值被改」。
3. **新欄位的測試(K3)**:t_tq_guard_cs2_r2_new_fields 補「外層已在 #if DEBUG、本體再包同一個條件不重報」;紅燈版旗標刪掉(走不到),同一支測試改成斷言 C# 紅燈版紀錄「不比、明講讀不到」。
4. **架構(Y1、Y2)**:`_tg_pairs` 的 key 改成必填、拿掉預設分支,計劃範圍 4 那句改寫;新增 `_tg_cs_if_beyond_tfm`,兩個 #if 判讀共用。

## 改壞結果

在修補後的程式上逐處改壞、跑 `-k tq_guard_cs2_r2`(最後一處跑 `-k tq_guard_cs2`),跑完比對還原。

| 改壞哪裡 | 通過/失敗 | 抓到 |
|---|---|---|
| 跳過身分改回整段判讀文字(r1 寫法) | 7/4 | ✓ |
| 理由引數不抹 | 8/3 | ✓ |
| 具名引數 `reason:` 不認 | 10/1 | ✓ |
| 本體 #if 不扣外層條件 | 10/1 | ✓ |
| `_tg_cs_if_beyond_tfm` 恆回真 | 247/2 | ✓ |
| C# 紅燈版旗標打開 | 11/0 | 存活→旗標走不到,刪掉;改成驗「紅燈版路徑檢查放寬含 .cs」仍 3/0:放寬後 Kotlin 切函式切不出 C# 方法,照樣判讀不到,最終行為等價(不比、明講讀不到) |
