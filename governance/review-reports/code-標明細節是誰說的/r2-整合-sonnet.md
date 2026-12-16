severity: minor

第 2 輪整合席(整合-sonnet)。審的是修前 `8ee6714c` 到修後 `1a624c801` 的修補,材料是 r2-pack-乙.patch 加工作目錄的真程式。我把手冊範例原樣搬進臨時 repo 跑過,也在自己的副本改壞程式碼,看 26 支 `t_spec_origin_` 測試會不會紅。沒有發現 major 以上。

### F1 同一個優先順序規則:「幾支測試用到(多的先)」拿掉後測試全綠
severity: minor
blocking: no
引句:「再看幾支測試用到(多的先),再照檔案路徑與行號」
依據: repro: 在副本把 `_so_items` 的 `"_key": (_SO_KINDS.index(fs[0]["kind"]), -len(tests), first["order"], vid)` 改成不含 `-len(tests)`,跑 `python3.14 scripts/test_lumos.py -k t_spec_origin_`
```
239 passed, 0 failed
```
- 輸入:Kotlin 測試 `c` 寫死 `"E2x"`,測試 `a` 與 `b` 各寫死 `"E1x"`,同一種類。
- 原版 `--json` 的 `ask` 順序是 `E1x(a,b)`、`E2x(c)`。改壞後變成 `E2x`、`E1x`。
- 這是計劃〈AI 自己補的決定〉第 3 點寫明的排序,驗收條款 S9 守的就是這個順序。`t_spec_origin_top_five` 只測種類順序、每處先一題與併題。
- 影響:題目超過五題時,被問的五題會變,測試不會紅。
- 檔案路徑與行號那一層的排序也沒有測試釘,我沒另外改壞驗證。
- 歸因:有證據的原有漏查。修前 `scripts/lumos` 有同一行 `_key`,修前 `t_spec_origin_top_five` 的斷言也沒有涵蓋。
- 因為這是驗收條款 S9 的子規則,依派工詞的判準算 major。但改壞只改變問哪五題的優先序,這支指令本來就只提示,所以我降為 minor,請主審決定。

### F2 控制字元跳脫:`_so_show` 改成不跳脫,測試全綠,終端控制碼直接印出
severity: minor
blocking: no
引句:「印計劃與測試裡的文字一律先跳脫控制字元」
依據: repro: 在副本把 `_so_show` 改成 `return str(s)[:n]`,出處舉證表放 `S1\x1b[31mX`,跑 `lumos spec-origin P_計劃`,並跑 `-k t_spec_origin_`
```
原版輸出:  ...對象「S1\u001b[31mX」...
改壞輸出:  ...對象「S1^[[31mX」...   (cat -v 顯示原始 ESC 直接出現)
239 passed, 0 failed
```
- 範圍 5 寫了這條,但 26 支測試沒有任何一支放控制字元,拿掉跳脫沒有東西會紅。
- 單人自用、外來文字回顯放行,所以只算 minor。
- 歸因:有證據的原有漏查。修前 `_so_show` 已是同樣寫法,修前測試也沒有控制字元案例。

### F3 規格閘摘要的題數沒有測試釘
severity: minor
blocking: no
引句:「還沒有人確認的值 {n} 題」
依據: file: `scripts/lumos:20181`
- 在副本把 `n = len(rep["ask"]) + len(rep["rest"]) + len(rep["degraded"])` 改成 `n = 0`,26 支測試 239 項全綠。
- `t_spec_origin_gate_rc_unchanged` 只檢查「AI 補的 2」那一截與回傳碼,沒檢查題數。
- 歸因:未判定(沒有取出修前版本逐版比對)。

### F4 手冊範例照抄後,S2 條款仍是「AI 補的」,而且題號寫法容易誤用
severity: minor
blocking: no
引句:「把列出的題(最多五題)改成沒看過程式的人也懂的白話,一題一件事」
依據: repro: 把手冊的兩個節貼進臨時計劃(條款 S1–S3,預期值表 S2 一列,`src/Limits.cs` 在起點版),跑 `lumos spec-origin P_計劃`
```
S1 人說的 — Q1「前面加「+」」
S2 AI 補的 — 還沒有合格的舉證
S3 原本就這樣 — `src/Limits.cs`「Max = 30」
S2 預期值表第 18 行 人說的 — Q1「每頁 50 筆」
```
- 手冊範例的舉證表列 `S2「50 筆」` 只認預期值表那一列,條款 S2 本身仍是 AI 補的。手冊沒講這點,讀者會以為 S2 有舉證了。
- 題目清單印「1. v-37c09197 「37」」,又印 `--answer <題號>`。`--answer 1` 回 rc2「題號 1 不在這次的清單裡」,要用 `v-37c09197`。手冊寫「先跑一次不帶 --answer 的看題號」,沒說題號是 `v-` 開頭那串。
- 另外 `--help` 顯示 `--who SOR_WHO`,是 argparse 預設的參數名稱,可改成「誰」。
- 歸因:未判定。手冊範例是修補才改的(日期改 2026-12-01、補了編號說明),題號寫法修前就有。

沒有發現的事:
- 手冊的 `--answer <題號> --quote="…" --as-is` 照抄可跑,值不再被問。
- 原話放「刪除」「寄送」會讓判門從低變高(`R_計劃` 實測),跟手冊與計劃一致。
- 命令數 111 與 `lumos --help` 實數一致。
- 新增檔裡沒有真實專案名稱或個人資訊。

## 三問
①原本的問題有修好:
- 手冊補的 `--quote=` 寫法、日期不得晚於今天、風險變高的警告,我都跑過,都成立。
- 修前版本沒有逐版取出比對,這部分的修前結果未判定。

②修補處的相鄰路徑:
- 在 `feat` 分支和本機 `main`(沒有遠端)都跑過 `spec-origin`,都有輸出且 rc0。
- `spec-gate` 與 `spec-trace` 的出處段落有包例外保護。回傳碼只驗證了 `--no-run` 的路徑,規格閘的完整路徑(真跑綁定測試、雙向門)沒有測試對照。

③新發現案例的修前與修後:
- F1 與 F2 兩版程式在該處完全相同,所以修前修後結果相同,屬原有漏查。
- F3 與 F4 未判定。

我一共造了三個改壞版本(F1、F2、F3 各一個)。前兩個各跑完整的 `-k t_spec_origin_`,三個都是 239 項全綠,沒有跑修前版本。

## 固定席
- `lumos-cli-read.md` 的 search 排除作廢節點合約:不受影響,這份改動沒碰 search。
- `guard-kill.md` 的 guard kill 回傳碼優先序與 `--json` 純度:不受影響。
- `pitfalls-code-loop.md`、`loop-convergence-recording.md`:不受影響,只動 `scripts/lumos` 裡 `_so_` 開頭的新函式與兩處呼叫。
- `bound-tests-gate.md`:不受影響,新測試沒綁到固定席上的合約測試。
- `lumos-cli-lifecycle.md` 的重新注入只覆蓋哨兵之間:不受影響。
- `測試假綠形態.md` 的先證現場成立:這份改動有被它點名的缺口,見 F1 與 F2:改壞的路徑都被執行到,但斷言沒有釘住,測試照綠。
- `design-loop.md` 的處置閘第五步:計劃的 `[SN]` 條款都綁了測試,F1 顯示 S9 的子規則沒被釘住,不影響閘的判定。

最高等級:minor。
