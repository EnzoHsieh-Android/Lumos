severity: major

## 固定席逐條判
鏡頭檔 `fx2-lens-r3.txt` 只列了固定席節點,沒有「這次新增的殘留」可答的題。節點判斷如下。
- design-loop、bound-tests-gate、guard-kill、lumos-cli-lifecycle、測試假綠形態、lumos-cli-read 的 ★INVARIANT★:這次修補沒碰這些合約的行為。
  - 碰到的是 `seat-check`、`_dispatch_seat_elems`、`_sc_judge`、`_lint_new_verdict` 的輸出跳脫與形狀判斷。
  - 沒動處置閘、綁定測試、guard kill 的 rc 與 JSON、re-inject、search 預設排除。
  - 我沒有逐條跑這些合約綁的測試,只讀 diff 和 `scripts/lumos`。
- pitfalls-code-loop、loop-convergence-recording(★RISK★):修補沒動審查迴圈與收斂記帳的程式路徑,不影響。
- 「這次新增的殘留算不出來」那段:這輪沒有可逐條答的殘留題,我也沒有自己補算。

## G1 席名、lens、round 不是字串時,孤立代理字元在 `--json` 還是會崩
severity: major
blocking: 是

`scripts/lumos:39910` 的 `cmd_seat_check` 裡,`esc()` 只跳脫 `str`。`out["lens"]`、`out["seat"]`、`out["round"]` 取自派工單,可能是 list 或 dict,裡面的字串不會被跳脫。含孤立代理字元時,`json.dumps(out, ensure_ascii=False)` 照樣產出孤立代理字元,`print` 丟 `UnicodeEncodeError`,輸出 traceback 和 rc1。

最小重現(已在 repo 複本上跑出 traceback):
- 派工單 `{"round":"r1","seat":"a","lens":["\udc80"],"materials":[]}`
- 指令 `lumos seat-check r1-a.md --dispatch d.json --json`
- 結果 `UnicodeEncodeError: 'utf-8' codec can't encode character '\udc80' in position 60: surrogates not allowed`

`round` 是 list 時,`--ledger` 那條路也走到同一個問題。配對案例 G1 宣稱「三條路都不崩」,這個輸入沒被擋住。測試 `t_seat_check_lone_surrogate` 只用字串型的欄位,抓不到。

比較深的修法是不要逐欄位跳脫。輸出前對整個 `out` 遞迴跳脫所有字串,或改用 `json.dumps(ensure_ascii=True)`。不要再往 `esc()` 加欄位。

引句:「out = {"report": esc(str(report)), "round": esc(rnd), "seat": esc(seat_used if seat_used is not None else top.get("seat")),」

## G2 出界引句與 resolved 兩處的 `esc` 拿掉,測試照綠
severity: major
blocking: 是

兩處改壞的做法:
- 把 `out["out_of_scope"].append(esc(q["quote"]))` 的 `esc` 拿掉。
- 把 `out["resolved"].append(esc(str(c)))` 的 `esc` 拿掉。

我只在複本上改了這兩處,跑 `python3.14 scripts/test_lumos.py -k seat_check_lone_surrogate`,結果 `16 passed, 0 failed`。測試裡的越界引句沒有控制字元,`resolved` 的材料路徑也沒有孤立代理字元,所以兩處都沒被驗證。

另外在報告引句裡放 ESC(`「\x1b[31m…\x1b[0m」`)、材料不含它,用被改壞的複本跑文字模式,stdout 出現原始 `^[[31m`。這是修補要擋的終端跳脫碼注入。測試要補:越界引句帶 `\x1b` 時,stdout、`--json`、帳檔都只有 `\u001b`。`resolved` 要用一份讀得到、路徑含控制字元的材料驗證。

引句:「                out["out_of_scope"].append(esc(q["quote"]))」

## 其他角度
下列角度在 diff 裡沒找到能給出失敗情境的候選,不列。
- 被刪掉的行為:`_seat_check_say` 被刪,所有輸出點都改走事先跳脫,沒有漏的字串欄位(非字串欄位見 G1)。
- 跨檔追蹤:`_dispatch_seat_elems` 新增的 `auditor` 分支,對 roster 和 seat-check 的行為符合 G2 repair 與 preserve 的描述。
- 修的深度:`_sc_judge` 同時看 `f[4]`(舊路徑),改名搬走 hook 會被點名,`f[4]` 在非改名時等於新路徑。
- 空樹改寫:`_lint_new_verdict` 把空樹起點一律改成完整空樹加終點,對縮寫、完整、兩點、三點都適用。

最嚴重 severity:major;blocking 共 2 條

暫存目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r3-通才-sonnet` 已用字面絕對路徑刪除。
