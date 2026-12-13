# code-測試名空白引號 r2 收貨紀錄

範圍:b5b9207ce59a481174956b6db9fdd932f3379f2a..2b2d582d305cbd019d2252a8afca423ea348c7af,快照 r2-snapshot.patch 472 行(sha256 787515a514ef214e93dbe7c88dfffaa9537c6d7cc25bf096dc459686c110db49);修補差異 r2-repair.patch(3fd609771..2b2d582d3,綁定檔 r2-repair-binding.json)。
分級:standard,正確性一席加架構對齊一席,兩席都是全新 sonnet 代理,沒拿到第一輪席報告。
圖譜鏡頭:派工鏡頭計算約 56 秒、超過掛鉤上限,改由編排者把 dispatch-lens 輸出另存並在派工詞指路(兩席都讀了)。

## 收貨檢查

- 兩席都交回後才從逐字稿原樣存檔;`ls` 確認。
- report-normalize:兩份都已是正規格式。
- quote-check:正確性席 2 句全錨定;架構對齊席 2 句不在快照(引的是這次沒改到的既有筆記與程式)。編排者 grep 兩句都在 repo 原文(bound-tests-gate.md 第 50 行、scripts/lumos 的 `_choice_merge_cmd`),採信。
- refcheck:架構對齊 9 條全 ok;正確性 2 ok、1 條 missing 是 `governance/residual-index.json`——那句本來就是在說「這個檔不在、沒有新增殘留」,不是壞引用。
- 席位只在 /tmp/lumos-seat-work 底下做實驗,repo 沒有被改。

## 發現與處置

| id | 席 | 原報 | 重現 | 處置 |
|---|---|---|---|---|
| y1 | 正確性-sonnet | minor:引號外 `\'`、`\"` 不改引號狀態這條分支沒有測試守,拿掉照綠 | HIT:編排者把那段分支換成 pass,原測試全綠;補案例後同一改壞兩條各自紅 | 折:⑥ 補兩條保留案例(引號外 `\'` 接單引號佔位符、`\"` 接雙引號佔位符),真殼層判 |
| y2 | 正確性-sonnet | minor ⚠:雙引號裡 `\{method}` 配以 `"` 開頭的名字,輸出引號不成對 | HIT:`printf '%s\0' "\{method}"` 配 `"|` → sh 報 unexpected EOF;編排者另查到引號外 `\{method}` 配 `a b` 產生 `\'a b'` 同樣不成對——第一輪折入的「照舊直接接上」本身就錯,⑥ 原判準只看「不留字面佔位符」所以照綠 | 折:反斜線緊接佔位符時當字面反斜線(輸出 `\\`)再代換;⑥ 改成真殼層判準(引號外與雙引號內各一條,改前紅、改後綠) |
| k1 | 架構對齊-sonnet | minor:bound-tests-gate.md 第 50 行仍寫 `{python}`「依平台加引號」 | HIT:grep 原文 | 折:改寫成 Windows 用 list2cmdline、POSIX 照引號狀態跳脫 |
| k2 | 架構對齊-sonnet | minor ⚠:合併、編譯、覆蓋分析指令把樣板切成前後兩段各自展開,每段引號狀態從頭算;`{python}` 若落在外層 `sh -c '…'` 尾段會被當成在引號外 | HIT:三處呼叫都是 `_run_cmd_expand(cmd[:s])` 與 `_run_cmd_expand(cmd[e:])` 分開展開 | 放行:分段展開在這次改動之前就這樣寫(修補前那一段也是整串 shlex 引號,行為相同),正確性席也查過沒找到真實樣板出錯;外層引號整個包住 `--tests` 的樣板會被合併判定以引號不成對擋下、退回逐支跑。要改得重寫三處分段方式,超出這次範圍 |

本輪沒有 major,原報 minor 可放行;k2 放行附理由。

## 修補因果(第 2 輪起)

- y1:有證據的原有漏查。修前版本(3fd609771)同一改壞也照綠,跟修補無關。
- y2:列為上一輪修補造成。證據:修前版本(3fd609771)對 `\{method}` 留下字面佔位符、指令仍跑得起來;修後(2b2d582d3)代換了但引號不成對、殼層報錯。更早的主線版本(b5b9207ce)也會報錯,所以不是新出現的壞法,但「從跑得起來變成跑不起來」是上一輪那次折入帶來的,照實列進 regression-set。
- k1:原有漏查(那句筆記在本分支之前就寫了「依平台」,上一輪改 {python} 時沒一起改)。
- k2:原有做法,不是修補造成。
- 正確性席三問的正向主張(6000 組隨機名字、8 種直譯器路徑對真殼層 0 組不符;預設樣板逐字相同;Windows 分支照舊)附了實跑命令,採信;它列的未驗範圍(Windows 實機、`$'…'` 樣板、Gradle 整合路徑)照留。

## 先查世界

PRIOR-ART: POSIX Shell Command Language 2.2.1 Escape Character 與 2.2.3 Double-Quotes https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html ——引號外反斜線保留下一個字元的字面值;雙引號內反斜線只在後接 $ ` " \ 換行時當跳脫,其他時候保留為字面反斜線。採用:y2 修法把「反斜線緊接佔位符」一律寫成 `\\`,在引號外與雙引號內都是一個字面反斜線,後面接什麼值都不會被它吃掉;單引號內反斜線本來就是字面,掃描器不碰。
PRIOR-ART: Python shlex.quote 文件 https://docs.python.org/3/library/shlex.html#shlex.quote ——只保證在引號外是一個參數;跟前一個字元合在一起時不保證(前面是反斜線就會被吃掉第一個引號)。這是 y2 的根因,所以不能靠它單獨處理。
PRIOR-ART: y1 照專案規矩「每道分支各改壞一次」補案例,改壞方式取正確性席用的(整段分支拿掉)。
