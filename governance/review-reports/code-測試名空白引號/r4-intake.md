# code-測試名空白引號 r4 收貨紀錄

範圍:b5b9207ce59a481174956b6db9fdd932f3379f2a..21120bdf62d57502ba53c0edc85724d23a2d9066,快照 r4-snapshot.patch 547 行(sha256 2089f75bc1688d8bb14b8c6117ba875f352e054fdf02d8b9449f4543fd5faf22);修補差異 r4-repair.patch(35ce92aab..21120bdf6,綁定檔 r4-repair-binding.json)。
這一輪是人裁 extra-round(超過 standard 上限 3 輪,cap-decision 與跑滿回顧已記)。派三席:正確性、架構對齊、世界鏡頭(超過三輪每輪加一席上網查規格與同類工具),全新 sonnet 代理,沒拿到前幾輪席報告與回顧。

## 收貨檢查

- 三席交回後才從逐字稿原樣存檔。
- report-normalize:架構對齊、世界兩份把列表項目裡的 `- severity:` 搬成獨立行(純格式搬移,值不變,`--write`);正確性已合格。
- quote-check:世界 3 句全錨定;架構對齊 2 句中 1 句不在快照——引的是 `_choice_merge_cmd` 這次沒改到的說明字串,編排者 grep 原文在 scripts/lumos `_choice_merge_cmd` 說明第二行,採信;正確性零發現、沒有引句。
- 世界席全錨定,依規當這一輪的載體(彙整處置清單)。
- refcheck:架構對齊 24 條 ok;正確性 6 ok、1 條 missing 是 `governance/residual-index.json`(在說沒有改到它)。
- 席位實驗只在 /tmp/lumos-seat-work 底下。

## 發現與處置

| id | 席 | 原報 | 重現 | 處置 |
|---|---|---|---|---|
| a1 | 架構對齊-sonnet | minor:`_choice_merge_cmd` 說明寫 --init-script「引號照 _run_cmd_expand 那套」,修補後 `_run_cmd_expand` 在 POSIX 看引號狀態、--init-script 實際用 `_cmd_arg_quote` | HIT:原文在;程式用 `_cmd_arg_quote` | 放行:--init-script 是工具接在樣板引號外的參數,POSIX 上 `_cmd_arg_quote` 就是 shlex.quote,跟 `_run_cmd_expand` 對「不在引號裡」的佔位符產出逐字相同(編排者實跑比對 True),照那句說明做不會做出錯的結果;`_run_cmd_expand` 自己的說明已寫明工具附加參數照舊用 `_cmd_arg_quote` |
| w1 | 世界-sonnet | minor:雙引號裡的 `$(...)` 內再用單引號包 `{method}`、名字含 `'` 時,掃描器不認命令替換開的新引號環境,引號不成對 | HIT:`printf '<%s>' "$(printf %s '{method}')"` 配 `it's x` → sh 報 unexpected EOF | 放行:跑測試指令樣板不會在 `"$(…)"` 裡放佔位符;這類巢狀語境已寫進圖譜 WHY 決策的 [代價] 欄 |
| w2 | 世界-sonnet | minor:佔位符之前的 `#` 註解裡有撇號,掃描器把它當引號 | HIT:兩行樣板第一行註解含 `it's`,第二行 `'*{method}'` 配 `a b` → `<*a><b>` | 放行:run_cmd 是單行設定值、註解內帶撇號又在佔位符前,實際不會出現;同屬 [代價] 欄的巢狀語境 |
| w3 | 世界-sonnet | minor:雙引號內反引號命令替換,同 w1 | 席位實跑的反例是未包雙引號的反引號,跟掃描器無關;要出錯得同 w1 的寫法 | 放行:同 w1 |

本輪沒有 major,原報 minor 全部附理由放行,沒有改檔。

## 修補因果(第 4 輪)

- 這輪的修補只改說明字串、筆記與一個新增案例,可執行行沒變(正確性席讀 repair patch 確認,編排者同意)。
- a1:原有漏查。那句說明在本分支之前就寫了,r1 改 POSIX 引號時沒一起改;因為 POSIX 上結果逐字相同,說法仍然成立,只是措辭依賴舊實作。
- w1、w2、w3:原有做法的已知限制,第一版就有,不是任何一輪修補造成。
- 正確性席三問的正向主張(新案例改壞會紅、說明三條規則對得上呼叫點、14 種輸入對真殼層都是單一參數)附了實跑,採信;未驗範圍(Windows 實機、`$'...'` 內含轉義單引號、驗證紀錄逐句)照留。

## 先查世界

PRIOR-ART: 世界席查 POSIX Shell Command Language 2.2、2.3、2.6.3 https://pubs.opengroup.org/onlinepubs/9699919799/utilities/V3_chap02.html ——確認單引號、雙引號、反斜線三條我們做對;找出命令替換與註解兩個不認的語境(w1–w3)。採用:不擴大掃描器去認 `$(…)`、反引號、註解——跑測試指令樣板用不到,擴大只會多一套要維護的解析;限制已寫在 WHY 的 [代價]。
PRIOR-ART: fzf 手冊 https://manpages.debian.org/bullseye/fzf/fzf.1.en.html ——世界席確認 fzf 是一律自己包單引號,沒查到跟我們做法衝突的已知議題(前一輪已引)。
