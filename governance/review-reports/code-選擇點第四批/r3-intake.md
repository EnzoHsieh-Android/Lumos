# code-選擇點第四批 r3 收貨紀錄(複看輪)

一席(正確性-sonnet),只看第二輪那次修補(r3-repair.patch,631 行)。報告從逐字稿原樣存。
收貨:兩條引句全錨定、已是正規格式、席位沒動 repo(reflog 沒有新動作)。refcheck 報 governance/residual-index.json 不存在:席位引它是說「沒有改動」,分支裡本來就沒有。seat-check 說報告沒提修補差異檔名:兩條引句都錨在那份檔裡,有讀。

## 重現

| 發現 | 怎麼重現 | 結果 |
|---|---|---|
| f1 | 三個版本的 ret.yml(478181c5f、02991a57a、6823b75e3)掃 `ArrayList<Any>(items).filterIsInstance<String>()` 等 15 種寫法 | HIT:前兩版命中,6823b75e3 不命中;`listOf<Any>(x)` 那種三版都不命中 |
| f2 | 把 `not: {has: {kind: x, inside: {stopBy: end, kind: z}}}` 餵 6823b75e3 的 `_cb3_rule_shape` | HIT:判成不用包 |

## 分組與去向

| 組 | 發現 | 一句 | 去向 | 種類 |
|---|---|---|---|---|
| J1 | f1(major) | 空集合的排除拿整段文字比對,`<.*>` 吃到後面那個呼叫 | 折:改看語法樹——被呼叫的名稱在清單裡、而且這個呼叫自己的括號是空的 | code |
| J2 | f2(minor) | 形狀判準整行跳過頂層單層排除,連裡面一路往上找的也跳過 | 折:那一行裡有 `inside:` 的照看;補一條要包、兩條不用包的案例 | code |

## 歸因

- f1:`ArrayList<Any>(…)`、`LinkedList<Any>(…)`、`HashMap<…>(…)` 三種是第二輪修補造成(修前命中、修後不命中,規則檔之外的條件相同)。`listOf<Any>(…)` 那種是原有漏查,第一輪之前就漏,這次一起補上。
- f2:第二輪修補造成(同一行字串修前判要包、修後判不用包);現有規則檔沒有這種寫法。

## 出處清單(修前先列)

- J1:ret.yml 三份(C-74、C-75、C-76)、測試合成規則三條。搜過四份規則檔,`.*` 只出現在這三行。型錄與計劃寫的是「本身就是 `ArrayList()` 的不收」,說法本來就對,不用改。
- J2:共用判準一處,呼叫者是第三、四、五批三支測試。

## 保留案例

- `ArrayList()`、`ArrayList<Int>()`、`java.util.ArrayList<Int>()`、`ArrayList<() -> Unit>()`、`HashMap<String, List<Int>>()`、`listOf <Int> ( )` 照舊不收;`ArrayList(xs)`、`repo.listOf()` 照舊收。
- 三個真實專案全部 `.kt`:回傳值六列的命中位置修前修後逐筆相同(C-72 11、C-73 7、C-74 21、C-77 35)。
- 修前先紅:新樣本四行與形狀判準一條紅;改完全綠。明細在 `r3-repro.txt`。

## 逐處改壞(對改過的那一行,最後一次改規則之後跑)

- 三列共 66 處:樣本殺 63,活 3。先跑一次活 9,其中 6 處不是等價(`ArrayList(load())` 會被誤判成空集合),補了樣本才殺掉。
- 活的 3 處是同一種:拿掉 `kind: call_suffix`。名稱那一格對上之後,這個呼叫只剩括號那一個子節點,寫不寫種類都一樣,判等價。
- 形狀判準改壞三種(拿掉例外、放寬成任何 stopBy、退回第二輪寫法)各自紅;只改 Set 那一列的排除 → 「三列只差名稱清單」那條紅。

## 先查世界

- PRIOR-ART: J1——ast-grep 官方規則文件把 regex 列為比對節點整段文字、不分節點種類的規則,要認結構用 kind 與 has(https://ast-grep.github.io/reference/rule.html 、https://ast-grep.github.io/guide/rule-config/atomic-rule.html )。查了 detekt UseEmptyCounterpart 怎麼認「沒有引數」,搜尋沒找到原始碼,沒有採用依據。採用:同一批「拿掉 trim」那三列本來就用 `has: {kind: call_suffix, …}` 認空括號,照抄這個做法。
  方向:對 — 照 PIT 的做法濾掉等價壞法(https://pitest.org/quickstart/mutators )這個方向不變,換的是認法:從比對整段文字改成看語法樹(https://ast-grep.github.io/reference/rule.html )。同一個排除連三輪出事,前兩輪都在加名字,這次把認「括號是空的」交給語法樹。
- PRIOR-ART: J2——專案自己的判準,沒有查外部。
