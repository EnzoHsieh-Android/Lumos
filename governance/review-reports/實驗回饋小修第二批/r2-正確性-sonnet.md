severity: major

## K1 抽出來的派工單形狀判法遇到「頂層有 auditor 又有 seats」會吃掉整個 seats 陣列
severity: major
blocking: 是(`--seat` 挑得到的席被判成零席,照計劃字面實作會誤回 rc2)
引句:「頂層物件帶 `auditor` 的扁平派工單整份算一席,席名照同一套取法。」

1. `_roster_dispatch_entries` 的判法是 `"auditor" in obj` 先於 `seats`(`scripts/lumos:22981`)。計劃要把這一段原樣抽成共用函式,所以頂層有 `auditor` 的物件一律只算一席,`seats` 不看。
2. 本 repo 卷證有 23 份派工單同時帶頂層 `auditor` 和 `seats`(例:`governance/review-reports/安全主張驗收閘/r2-dispatch.json`:頂層 `auditor: "claude"`,`seats` 有 7 席,最外層另有 `materials`)。
3. 輸入:`seat-check r2-正確性-sonnet.md --dispatch <該檔> --seat 正確性-sonnet`。預期:用 `seats` 裡那席的材料。照計劃會得到:共用函式回一席、席名取 `claude`,`--seat` 對上零席,rc2。預期值表「`--seat` 蓋過最外層」這一列在這 23 份上不成立。
4. 同一個判法也讓「頂層是 `seat`、沒有 `auditor` 的扁平派工單」變成零席(卷證有 13 份 `{materials, seat}` 和 2 份 `{materials, round}`)。`--seat <該席名>` 一律 rc2,不像「扁平算一席」那列說的。
5. 修法:`seats` 是陣列時先走 `seats`,扁平判法只在沒有 `seats` 陣列時用。扁平判成立的條件改成「`seat`、`auditor`、`id` 任一為非空字串」。roster 那邊維持原判法。
6. `[S4]` 要加一份「頂層 `auditor` 加 `seats`」的測試。

## K2 「起點沒有 vendored.json 就不點名」把舊安裝的 hook 更新也放過了
severity: major
blocking: 是(漏報,裁判檔判斷被繞過)
引句:「新專案第一次推送帶進來的 hook 不點名。」

1. 計劃把「起點沒有 `.lumos/vendored.json`」當成「第一次裝工具」。但 `_vendored_state` 的說明(`scripts/lumos:36415`)寫了:舊版安裝沒有指紋清單,`lumos update` 才第一次建清單。
2. 輸入:舊版安裝的專案,起點有自己裝的 `scripts/hooks/pre-push`、沒有清單。`lumos update` 一次換掉 hook 並新建清單,終點指紋對得上。
3. 預期:hook 被換掉,照舊點名「碰到裁判檔」。照計劃會得到:起點沒清單,豁免成立,不點名。這正是計劃自己說「換掉它不算小改動」的情況。
4. 修法:豁免條件加上「起點那一版沒有這支 hook 檔」,而不只是「起點沒有清單」。
5. 同一段還有個沒定的邊界。起點有清單、但沒記那支 hook(`lumos update` 新增一支 hook)時,「起點清單記的是同一個指紋」不成立,所以會點名。這可能是想要的保守做法,但字面沒寫,測試要釘住。

## K3 部分材料讀不到時仍會判出界,而且 `--ledger` 照樣寫進越界帳
severity: major
blocking: 是(誤報沒消;計劃宣稱要避免的越界帳污染只擋了全讀不到這一種)
引句:「有的讀得到、有的讀不到時,照讀得到的判出界」

1. 卷證派工單的材料有 1579 條絕對路徑(很多指向別的工作樹、現在已不在),相對路徑 8225 條。常見的材料組合是「snapshot 加 repair patch」。
2. 輸入:材料 `[snapshot.md(絕對路徑,已不存在), repair.patch(讀得到)]`,報告引句多半出自 snapshot。預期:不把讀不到那份的引句算出界。
3. 照計劃會得到:`repair.patch` 讀得到,所以走出界判定。出自 snapshot 的引句全錨不進,全判 `out_of_scope`。帶 `--ledger` 時整批寫進越界帳。這就是計劃〈實務隱患〉說要避免的「把讀不到算成出界」。
4. 修法:只要有任何一份讀不到,就不寫越界帳;或把出界判定限縮成「只在全部材料都讀得到時才下」。`unreadable` 欄照列。`[S9]` 的第二列(部分讀得到照判)要跟著改。

## K4 `@Config(` 之後用貪婪 `.*` 在單行很長時變成平方時間
severity: minor
blocking: 否(要單行幾十萬字元才會卡住,手寫的程式碼碰不到)
引句:「之後同一行(行已剝掉註解)任何位置出現整字」

1. 我把計劃寫的 regex 實跑:單行重複 `@Config(`,8000 次約 1.8 秒,32000 次(約 256KB)約 29 秒。舊的 regex 是線性的。
2. 逐行比對的程式沒有行長上限,壓縮或生成的 Kotlin 單行檔會中。
3. 修法:`(?=` 先行斷言搭配有上限的 `[^\n]{0,N}`,或先找到 `@Config(` 再對括號配對範圍做 `\b(?:minSdk|maxSdk)\s*=` 比對。

## K5 席名固定取 `seat` 優先,卷證裡約一成的席自動挑不到
severity: minor
blocking: 否(挑不到走 rc2,不會挑錯席;`--seat` 補得回來)
引句:「每席依序取 `seat`、`auditor`、`id` 欄第一個是非空字串的;都沒有的席沒有席名、挑不到。」

1. 我用卷證實測:4834 席的「`<round>-<席名>`」對得上現有報告檔名,622 席對不上。
2. 對不上的是 `seat` 填的是鏡頭、`auditor` 才是完整席名的那類。例:`code-新寫句子寫法提醒/r2-dispatch.json` 的 `seat: "正確性"`、`auditor: "正確性r2-sonnet"`,報告叫 `r2-正確性r2-sonnet.md`。
3. 計劃又禁後綴比對,這類席永遠要手帶 `--seat 正確性`。
4. 建議:③的檔名比對對 `seat`、`auditor`、`id` 各算一次,任何一個完全相等且恰好一席就用。這不違反「不做後綴比對」。
5. 同段另有兩個小邊界:席名只有空白時算不算「非空字串」沒寫;頂層陣列沒有頂層 `round`,③ 的 `<round>` 取不到,只能走 `--seat`。

## K6 `lint-waive --diff` 的擋法漏列 `--all`,而且沒說明檢查要放在哪
severity: minor
blocking: 否
引句:「或跟 `--list`/`--ack` 一起用 → rc2 說明只給選擇點放行用」

1. `cmd_lint_waive` 裡 `--all` 單獨出現就會設 `ack_all`,走確認放行的路徑(`scripts/lumos:44450`)。
2. 輸入:`lint-waive --all --diff a..b`。照字面只擋 `--list` 與 `--ack`,`--all` 單獨帶時 `--diff` 會被靜默忽略。
3. 檢查要放在 `show`、`ack` 分支之前,否則 `--list --diff` 會先被 `show` 分支吃掉,回不了 rc2。

已讀,無 finding:
- 空樹縮寫的大小寫、7 碼前綴、先試提交的順序。我在複本裡照計劃改了 `_choice_range`,`choice-points --diff 4b825dc..HEAD` 與 `4B825DC..HEAD` 都列得出選擇點,rc0;三個點的寫法仍被擋。
- `_vendored_skip` 在起點是空樹、終點是工作目錄時的讀法。
- 改名只看新路徑、刪除列照跳過。
- `_lint_new_tools` 傳 `skip` 給 `_stack_changed_ok` 的接法,以及太大清單吃濾過的清單。
- Robolectric 依據。我讀了 `DefaultSdkPicker.configuredSdks`:`minSdk`/`maxSdk` 任一邊有設就整個蓋過 `sdk`,只有單邊且 `rangeMin > rangeMax` 才回空集合,兩邊都設而範圍反了是丟例外。計劃的描述與原始碼一致。

臨時目錄 `/tmp/lumos-seat-work/fx2r2/正確性-sonnet` 已用字面絕對路徑刪除。
