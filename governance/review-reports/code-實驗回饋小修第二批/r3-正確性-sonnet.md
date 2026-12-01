severity: major

整體對照:G2 的 repair 做得過頭,seat-check 的 rc2 合約在一種組合下被弄壞(C1)。G1 的兩處跳脫沒有個別守衛(C2)。G3、G4、G5 找不到錯。

我在 38b6f8f04 的複本裡做驗證,`-k seat_check` 基準是 216 passed。複本已用字面絕對路徑刪除。

## C1 共用函式的 G2 修補讓 seat-check 對「頂層有 auditor 且 seats 不是陣列」從 rc2 變 rc0
severity: major
blocking: 是
file: `scripts/lumos`:`_dispatch_seat_elems` 新增的第一個 if。它是 `loop status --roster` 與 `seat-check` 共用的函式,roster 要的改法連 seat-check 一起帶走了。計劃〈預期值表〉S5 與範圍 2 寫「`seats` 存在但不是陣列 → rc2」。計劃只註明 seat-check 對「空陣列」照舊,沒有放行非陣列。
重現:派工單 `{"round":"r2","auditor":"orch","seats":{"x":1}}`,跑 `seat-check d/r2-a.md --dispatch d/x.json`,輸出「vacuous 豁免」,rc0。`seats:"s"` 帶 `materials:["a.patch"]` 時,會把整份當扁平一席,照最外層材料判。這兩種原本都該擋 rc2「seats 必須是陣列」。
修法方向:在 `_dispatch_seat_elems` 保留「seats 非陣列」的錯誤回傳,讓 roster 端自己決定要不要當扁平。
`t_roster_flat_without_auditor_skipped` 只測 roster 端;`t_seat_check_seats_unmatched_rc2` 用的是不帶 auditor 的 `{"x":1}`,所以測試全綠。
引句:「if isinstance(obj, dict) and "auditor" in obj and not (isinstance(obj.get("seats"), list) and obj["seats"]):」

## C2 出界引句與 resolved 兩處 `esc(...)` 拿掉,測試照綠(確認你說的沒有個別驗證)
severity: major
blocking: 是
file: `scripts/test_lumos.py`:`t_seat_check_lone_surrogate`。
變異一:複本裡把 `out["resolved"].append(esc(str(c)))` 改成 `str(c)`。跑 `-k seat_check_lone`、`-k seat_check_surrogateescape`、`-k s1_seat_check_surrogateescape` 全綠。
變異二:把 `out["out_of_scope"].append(esc(q["quote"]))` 改成 `q["quote"]`。`-k seat_check_lone` 16 passed,照綠。
原因:測試的引句是純中文,材料是 `a.patch`,沒有任何需要跳脫的字元,所以兩條跳脫都測不到。
實際後果,以變異二重現:報告引句帶 ESC(`\x1b[31m`)且錨不進材料。原版輸出 ESC 位元組計 0 行,變異版計 1 行,也就是原始控制碼會洩到終端。resolved 的路徑含控制字元或(在 Linux)孤立代理字元時同理。孤立代理字元會讓 `print(json.dumps(..., ensure_ascii=False))` 丟 UnicodeEncodeError,回到 r1 修過的崩潰。macOS 的 APFS 建不出非 UTF-8 檔名,所以這裡只能重現控制碼那條。
這兩處是 G1 修補宣稱要擋的錯,必要行為沒有守衛。
引句:「out["out_of_scope"].append(esc(q["quote"]))」

## C3 `used = f";用席 {out['seat_used'][:80]} ..."` 先跳脫再截斷,可能切在跳脫序列中間
severity: minor
blocking: 否
file: `scripts/lumos`:`cmd_seat_check` 文字輸出的 `used`、`out_of_scope` 印 `q[:50]`、`unreadable` 的 `x[:120]`。
截斷發生在 `_kill_esc` 之後,席名或引句的第 80、50、120 個字元剛好落在 `\uXXXX` 中間時,會印出殘缺跳脫。這只影響顯示,不影響資料(JSON 與帳檔不截斷)。
引句:「used = f";用席 {out['seat_used'][:80]} 的材料" if seat_used is not None else ""」

## 配對案例逐條結果
- G1 repair:席名、lens、round、unreported、unreadable 這幾條有測到。resolved 與 out_of_scope 兩處見 C2。
- G1 preserve:挑席、讀材料、比對引句仍用原字串,孤立代理字元的材料路徑照收。這兩項沒被弄壞。
- G2 repair:roster 端(空陣列、null、非陣列)照主線整份算一席,符合。見 C1:seat-check 端的合約被破壞。
- G2 preserve:沒有 auditor 的扁平派工單照舊跳過,沒被弄壞。seat-check 對空 seats 照舊 vacuous,但非陣列那條已破。
- G3 repair:`seat_check_deep_json`、roster 與 `_sc_judge` 的 `RecursionError` 都併進壞檔處置,找不到錯。
- G4 repair:空樹起點(縮寫、完整、兩點、三點)一律改寫成完整空樹..終點,測試覆蓋五種寫法,找不到錯。
- G5 repair 與 preserve:裁判檔判斷看新舊兩條路徑。舊路徑已不在終點,所以不在 `new_intact` 裡,hook 搬走仍被點名;只豁免這次新增的原封不動副本,換掉與刪掉照舊點名。找不到錯。

## 資料狀態五問
- 新舊互讀:出界帳沒有讀取端(grep 不到),所以舊帳的原字串與新帳的跳脫字串不會互相打架。跳脫有損:原文就寫著字面 `\u001b` 的引句,跟真的 ESC 在帳裡分不出來。這只影響顯示,不另列條目。
- 寫一半:帳檔是 append,跳脫發生在寫入之前,不會留下半行。
- 衍生資料、時間、不可逆:沒有新問題。

最嚴重 severity:major;blocking 共 2 條
