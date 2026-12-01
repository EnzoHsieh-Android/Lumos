severity: major

## W1 工具 hook 的第一次裝工具豁免,分不出新安裝與沒有指紋清單的舊安裝更新
severity: major
blocking: 是(照字面做,`lumos update` 換掉 hook 時裁判檔判斷會少看,而且是在計劃自己說要守住的情境)
引句:「只豁免「終點清單記的指紋對得上,而且起點沒有 `.lumos/vendored.json`(第一次裝工具)或起點清單記的是同一個指紋」的工具 hook」

1. 豁免條件裡的「起點沒有 `.lumos/vendored.json`」被當成「第一次裝工具」的代理。但清單沒有的情況不只第一次安裝。計劃〈天花板〉第 2 點自己承認有「沒有安裝指紋清單的舊安裝」。
   - 舊版安裝的專案已經有 `scripts/hooks/pre-push`,只是從沒寫過清單。
   - 它跑 `lumos update`,同一個提交換掉 hook 並第一次寫入清單。
   - 照字面:起點沒有清單、終點清單對得上,這個 hook 被豁免。裁判檔判斷不點名,而 `_vendored_skip` 又把它濾掉。
   - 預期:換掉 hook 是 `lumos update` 換 hook,必須點名「碰到裁判檔」,計劃〈範圍〉1 也這麼寫。
   - 實際:不點名,hook 被換掉卻當成小改動。
2. 專案自己手寫了 `scripts/hooks/pre-push`(檔名剛好跟工具一樣),起點沒有清單,之後 `lumos init` 或 `update` 用工具版蓋掉它,同理不點名。
3. 實測看起點驗證的函式:`_vendored_state` 讀不到清單時回空集合,所以「起點沒有清單」在程式裡等於「不知道」,不等於「沒有這支檔」。
4. 建議:豁免條件改成「起點版本裡這支 hook 檔不存在」才算第一次裝入。起點清單相同指紋那一支保留。
5. `_diff_range_ends` 在 `A...B` 時起點取 merge-base,起點的清單可能只是主線上較舊的狀態。這是同一個洞的另一個入口,用同一個修法收掉。
- 程式位置:`scripts/lumos:36408`(`_vendored_state`)、`scripts/lumos:16707`(`_sc_history` 的 `judge` 那行)。

## W2 派工單「頂層帶 `auditor`」判成扁平一席,同時有 `seats` 的真實派工單會被當成沒有材料
severity: major
blocking: 是(漏查會變成 vacuous rc0,看起來通過)
引句:「把 `_roster_dispatch_entries` 判三種真實形狀的那段(頂層物件帶 `auditor`、物件帶 `seats` 陣列、頂層陣列)抽成共用函式」

1. 現有判法照 `scripts/lumos:22979` 的順序:先看 `"auditor" in obj`,再看 `seats`。本 repo 卷證裡有 23 份派工單頂層同時有 `auditor`(值是編排者 `"claude"`)和 `seats`,例如 `governance/review-reports/安全主張驗收閘/r2-dispatch.json`。
2. 抽成共用函式後,`seat-check` 會把這類派工單整份當成一席,席名是 `claude`。
   - 預期(S4):`seats` 裡每席各自列材料,挑席後用該席材料。
   - 輸入:`{"round":"r2","auditor":"claude","seats":[{"seat":"正確性-sonnet","materials":["a.patch"]}]}`,沒有最外層 `materials`,報告 `r2-正確性-sonnet.md`。
   - 照計劃:判成扁平一席 `claude`,它沒材料,回 vacuous rc0,就是計劃想修的那個症狀。
   - 帶 `--seat 正確性-sonnet` 則對上零席,rc2,使用者被指到一個永遠對不上的席名。
3. 目前 23 份剛好都有最外層 `materials`,所以走②不受害。但這是已經存在的形狀,計劃的預期值表與測試沒有這一列。
4. 建議:`seat-check` 的形狀判斷改成 `seats` 是陣列時優先。`loop status --roster` 的行為不動,所以不能整支共用,或共用函式要加參數。測試補一列:頂層同時有 `auditor` 與 `seats`。

## W3 最外層 `materials` 非空時,即使報告檔名剛好對上某一席,也完全不看那一席自己的材料
severity: minor
blocking: 否(`seat-check` 本來就只觀測,而且 S4 表上有這一列「照舊用最外層」)
引句:「②沒給 `--seat`、最外層有非空 `materials` → 照舊用最外層。」

1. 卷證裡有 231 份派工單最外層與 `seats` 的材料兩邊都有。常見的寫法是最外層放共用快照,每席另外列自己的補充材料。
2. 報告檔名等於 `<round>-<席名>` 時,那席自己的材料不會被拿來判 `unreported`,也不會進入 `out_of_scope` 的錨定。
   - 輸出的 `seat_used` 是 null,看起來像「沒有用到每席材料」,使用者不知道漏了。
3. 建議:②改成「最外層與檔名對上的那席材料取聯集」,或在輸出多一欄 `seat_materials_ignored: <席名>`。

## W4 相對路徑「先照派工單目錄、再退回目前目錄」會在派工單目錄讀不到時悄悄拿到另一個同名檔
severity: minor
blocking: 否(只發生在派工單目錄那一份讀不到時,而且只影響觀測)
引句:「相對路徑先照派工單所在目錄解,解不到再照目前目錄解」

1. 材料寫成 `r2-snapshot.md` 這種常見檔名,派工單目錄裡的那份被刪或改名,從 repo 根跑時若剛好根目錄也有同名檔,就會對著不相干的檔判出界或漏查,且沒有任何提示。
2. 建議:退回目前目錄時把實際用到的路徑記進輸出(例如 `resolved_from_cwd` 欄),讓人看得出。

## W5 放行帶空樹範圍時,「是不是這次範圍裡有選擇點的改到的行」整個失去篩選作用
severity: minor
blocking: 否(只在人主動帶 `--diff` 時發生,而且理由與記帳照舊)
引句:「`lint-waive` 加 `--diff <A..B>`(只對 `choice:` 定位有意義」

1. 放行檔的鍵是 `choice:<檔>:<行指紋>`(`_choice_waive_target` 回的 `x['fp']`),跟範圍無關。
2. `--diff 4b825dc..HEAD` 把整個 repo 的每一行都算成「改到的行」,所以任何一行有壞法的程式都能事先放行,包括之後才會被推送帶進來的同文字行。
3. 計劃〈實務隱患〉已經承認「放行可以帶任意範圍」。建議再收一層:空樹只在它剛好等於推送閘算出的起點(`_push_range_start`)時才收,其餘範圍還是要求起點解得成提交。

已讀,無 finding:
- 新增告警閘傳 `skip=_vendored_skip(...)` 給 `_stack_changed_ok`。`pairs` 的第一欄是新路徑,與計劃「只看新路徑」一致。
- 刪除列在 `_lint_new_changed_files` 本來就不收。
- `@Config` 改成比對到行尾的 `minSdk`/`maxSdk`。與現狀比沒有新增漏報;跨行寫法本來就漏,計劃〈天花板〉第 3 點已寫。
- `seat-check` 新增「挑不到席 rc2」。我在腳本、掛鉤與 skills 裡沒找到任何自動呼叫它的地方,不會變成新的自動擋人。
- 刪除自己的臨時目錄:這次我沒有建任何複本或暫存,沒有要刪的檔。
