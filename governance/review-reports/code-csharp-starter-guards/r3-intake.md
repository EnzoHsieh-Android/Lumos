# r3 收貨紀錄(2026-12-31,兩席複看)

被審版本 fb772bc1d。報告從逐字稿原樣存檔;引句都錨在快照上。兩席都沒有重大,都確認第 2 輪那條重大修好了。
編號:正確性 F1–F4 記 u1–u4,資安 F1 記 v1。

## 重現表

重現方法:先改測試、不動程式,在被審版本上跑(守門測試用真的 .NET 10)。

| 編號 | 原報 | 重現 | 怎麼試的 | 去向 |
|---|---|---|---|---|
| u1 | minor | HIT | 真 .NET:組件名改成 Acme.Tests,印出 `tests/App.Tests/bin/Debug/net10.0/`;t_guard_tests_catch 紅 | 折 |
| u2 | minor | HIT | 真的 git 對照:`/**/bin/`、`**/**/bin`、`/**/bin/*` 三條紅 | 折 |
| u3 | minor | HIT | t_newproj_ci_has_vuln_and_probe「一道明寫關掉」紅 | 折 |
| u4 | minor | HIT | 開檔看 | 折 |
| v1 | minor | HIT | 真 .NET:`other/` 自己也有 `.lumos` 時,印出的鑰匙少了 `other/`,跟外面那份一樣(跟 u1 同一條案例) | 折 |

另修正確性席在三問裡帶過的一句:專案自己的雲端檔裡沒有那兩步時,不再說「推上去會紅」。

## 哪些是上一輪修補造成的

- v1、u1:上一輪新寫的找資料夾那段。
- u2:只有 `/**/bin/` 這一種是;另兩種新舊都漏。
- u3:原本就會,上一輪沒蓋到。u4:上一輪漏改一處文件。

## 依根因分組

| 組 | 根因 | 發現 |
|---|---|---|
| G1 | 放行的名字分不出、或認錯是哪一個專案 | v1 u1 |
| G2 | 自己猜別的工具怎麼解讀 | u2 |
| G3 | 點名時沒看設定實際會變成什麼 | u3 |
| G4 | 文件漏改 | u4 |

## 先查世界

- G1 PRIOR-ART: C# 編譯器會把原始檔路徑交給程式(CallerFilePath),不必從輸出資料夾猜回專案;重現式建置會把路徑換掉,所以留退路。https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/attributes/caller-information 、https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/compiler-options/advanced#pathmap
  方向:對 — 用路徑分專案是同類工具的做法(第 2 輪查過),這一輪錯在怎麼找路徑,都是小問題。https://detekt.dev/docs/next/introduction/baseline 、https://jadarma.github.io/blog/posts/2025/04/convenient-detekt-conventions
- G2:拿 git 當答案,多補三種寫法。G3、G4:沒有另外查。

## 機檢標記

機檢:name-collision 資安-sonnet#F1
機檢:substring-match 正確性-sonnet#F2
