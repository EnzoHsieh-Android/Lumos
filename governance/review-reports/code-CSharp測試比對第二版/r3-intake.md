# code-CSharp測試比對第二版 r3 收貨紀錄

- 凍結快照:r3-snapshot.patch,sha256 c55e0fb111b10d3bd98f25b81ffad9113f4f70b80ebb6bc553e76901cc225de3;範圍 37caa77..98bd2800。
- 修補鏡頭:r3-repair.patch(475 行,20054b9c → 98bd2800),r3-repair-binding.json,r3-behavior-cases.md。
- 席位:正確性-sonnet(修補差異為主)、架構對齊-sonnet。兩席都在 20054b9c 之後派出,收齊後才寫進卷證;`git reflog` 只有編排者自己的提交,席位沒動 repo。
- 圖譜鏡頭:自動附加會逾時(殘留段算不出來就不寫快取,每次 80 秒),編排者把手算的鏡頭全文貼進兩席派工詞。

## 發現編號

| 編號 | 席 | 原報 | 一句話 |
|---|---|---|---|
| Z1 | 正確性-sonnet F1 | minor | 條件整個引數頭尾都是字串(`"a" == "b"`)時被當成理由抹掉,改運算子不報 |
| Z2 | 正確性-sonnet F2 | minor | 理由用串接或 `string.Format` 寫時,只改理由字被列成新加跳過(誤報) |
| Z3 | 正確性-sonnet F3 | minor | `NET` 開頭的自訂符號(`NETWORK_TESTS`)被當成目標框架符號,新測試包進去不列不會執行 |
| Z4 | 正確性-sonnet F4 | minor | 新測試的紅燈版那半抓不到「路徑檢查放寬」這個改壞 |
| W1 | 架構對齊-sonnet F1 | minor | 呼叫具名引數樣式寫在函式內,不是模組常數 |
| W2 | 架構對齊-sonnet F2 | minor | 計劃兩句(跳過身分帶整個敘述、紅燈版只收 kt)跟程式現況不符 |

## 重現表

| 編號 | 指令 | 結果 | 判 |
|---|---|---|---|
| Z1 | 臨時 repo:既有測試 `Skip.If("a" == "b");` 改成 `Skip.If("a" != "b");`,跑 `test-guard --diff A..HEAD --json` | `[]`;對照組 `Skip.If(env == "CI", "r")` 改條件字串列 `tq/skip-added` | HIT(引句跨換行錨不到,靠機械重現採信) |
| Z2 | 同上,`Assert.Ignore("a" + "b");` 改成 `Assert.Ignore("a" + "c");` | `['tq/skip-added']` | HIT |
| Z3 | 同上,新增 `#if NETWORK_TESTS` 包住的新測試;對照 `#if DEBUG` | `NETWORK_TESTS` → `[]`;`DEBUG` → `['tq/not-run']` | HIT |
| Z4 | 席位在複本把 `_tg_rb_entry` 放寬含 `.cs` 跑 `-k redbase`、`-k cs2` 全綠 | 席位自己查到 C# 函式鍵帶命名空間與 `()`,Kotlin 解析器配不到,結果照樣是 redbase-unreadable/unmatched | 席位重現;等價(第二道實質屏障),r2-intake 已記同一改壞判等價存活 |
| W1 | 讀 `_tg_cs_skip_ident` 與 `_TG_CS_NAMED_ARG`、`_TG_CS_SKIP_ARG` 的位置 | 屬實 | 屬實,風格位置 |
| W2 | 讀計劃範圍 2 第 64 行、範圍 3 第 95 行對照程式 | 屬實 | 屬實,文件 |

## 歸因

- Z1、Z2:修復回歸(r2 修補改了跳過身分的抹字串規則;席位兩版對照修前報/不報相反)。
- W1、W2:修復回歸(本輪新增或改動沒同步)。
- Z3:原有漏查(兩版相同)。
- Z4:未判定(修前修後都沒有測試守這道檢查)。

## 先查世界

- PRIOR-ART:目標框架符號是封閉集合。微軟〈Target frameworks in SDK-style projects〉的 Preprocessor symbols 一節(https://learn.microsoft.com/dotnet/standard/frameworks)與〈C# preprocessor directives〉(https://learn.microsoft.com/dotnet/csharp/language-reference/preprocessor-directives)列出 `NETFRAMEWORK`、`NET48`、`NETSTANDARD2_0`、`NETCOREAPP3_1`、`NET`、`NET8_0`、`<框架>_OR_GREATER` 與作業系統符號;格式固定。Z3 的正解是照官方格式整字比對(`NET\d+(_\d+)?`、`NETCOREAPP\d_\d`、`NETSTANDARD\d_\d`、各加可選 `_OR_GREATER`),不是「`NET` 開頭都算」。這次不改(理由見處置),寫進計劃 REVISIT。
- PRIOR-ART:跳過理由的判法。Xunit.SkippableFact 的 `Skip.If(bool condition, string? reason = null)`(https://aarnott.github.io/Xunit.SkippableFact/api/Xunit.Skip.html)與 NUnit `Assert.Ignore(string message)`(https://docs.nunit.org/articles/nunit/writing-tests/assertions/special-assertions/Assert.Ignore.html):條件與理由是不同引數位置,理由是字串型別。Z1(條件剛好整段是兩個字串比較)與 Z2(理由是運算式)都落在「只看文字形狀、不看引數位置與型別」的天花板;正解是照呼叫的引數位置認理由(第二個引數或具名 `reason:`/`message:`),這次不改,寫進計劃 REVISIT。

## 處置

這輪(第 3 輪,standard 上限)兩席最高都是 minor。照處置閘規則,沒有 major 的輪 minor 可附理由放行。改程式就要再開第 4 輪(到上限要人裁與跑滿回顧),六條都是 minor,所以全部放行、不改程式;真缺口寫進計劃天花板加帶日期的 REVISIT(代裁 13,無人值守、待複核)。

- Z1 放行:條件兩邊都是字面字串的寫法本身恆真或恆假,真實測試少見;寫進計劃天花板與 REVISIT(改成照引數位置認理由)。
- Z2 放行:誤報方向,可用 lint-waive 放行,不會漏報;同一條 REVISIT。
- Z3 放行:原有漏查,自訂符號以 NET 開頭少見;寫進天花板與 REVISIT(照官方符號格式整字比對)。
- Z4 放行:等價,C# 函式鍵形狀跟 Kotlin 配不到,改壞不造成錯誤行為;r2 已記同一判斷。
- W1 放行:結構對、只是樣式放的位置跟鄰居不同,純位置一致性。
- W2 放行:計劃措辭跟程式不符、效果相同;收尾改筆記那一步把計劃兩句改成現況(筆記改動,不改程式)。
