severity: major
三問都已對照 `scripts/lumos`。有一條 major(A1),一條 minor(A2)。

## 1. 分層與依賴方向
跟鄰居一致,沒有跨層直呼。
- `_dispatch_seat_elems` 仍在 roster 區(`scripts/lumos:22989`),由 `cmd_seat_check` 與 `_roster_dispatch_entries` 共用。這是這輪「共用形狀函式只切形狀」的做法,依賴方向是兩個指令呼叫共用層。
- roster 專屬的「頂層有 auditor 而 seats 空或不是陣列就整份算一席」從共用函式搬回 `_roster_dispatch_entries`(`scripts/lumos:23019` 附近)。專屬規則留在專屬呼叫端,方向正確。
- `_sc_changed_files` 的 `t.split("\t", 2)`(`scripts/lumos:16652`)是專案裡唯一的 `--numstat -z` 解析點(`scripts/lumos:16639`,其他地方的註解都指向它)。沒有第二套解析。
- `_sc_judge` 的 `except` 多收一個 `TypeError`,是在同一個函式裡補,不涉及層次。

## 2. 命名與錯誤處理
基本一致,有一處 minor。
- `_seat_check_line` 對應專案裡「一個指令家族一個文字出口」的寫法:`_secinv_say`(`scripts/lumos:8520`)整行過 `_secinv_show` 再印、可選 stderr。命名、`_kill_esc` 的底層、`stream` 參數形狀都同路。
- `cmd_seat_check` 的錯誤回傳(rc2 加 stderr「擋下:…」)沿用原樣。
- roster 提醒行加上 `_kill_esc`,跟同檔其他帶外來字串的印出點一致。

## 3. 第二種做法
有一處。

## A1 `--json` 與 `--ledger` 改用預設 ensure_ascii,跟專案既有的「中文照原樣、只跳脫危險字元」做法分家
severity: major
blocking: 是
位置:`scripts/lumos:39971-39976`(寫出點註解與 `out`)、`scripts/lumos:40000`、`scripts/lumos:40019` 一帶的 `json.dumps(out)`、`json.dumps({...})`。
對照:
- 專案已有一支專門解這個問題的函式 `_json_text_escaped`(`scripts/lumos:24272`)。它先 `ensure_ascii=False`,再只把 `_PATH_SPECIAL_CATS` 類別字元(C0/C1、雙向、零寬、U+2028/2029、孤立代理字元)換成 `\uXXXX`。讀回值不變,巢狀容器也涵蓋。它的 docstring 明寫「中文照原樣(不用 ensure_ascii=True:骨架要給人與起草代理讀)」。
- `scripts/lumos:8662`、`8685`、`11802`、`11942`、`24943` 的 `--json` 輸出都走它。
- 帳檔寫入的慣例是 `ensure_ascii=False`,再補換行類字元:`scripts/lumos:17730`、`scripts/lumos:12179`。
- 全檔 `ensure_ascii=False` 有 169 處。預設 ensure_ascii 只有 `scripts/lumos:40340`(`events --session`)與 `scripts/lumos:36444`(安裝指紋清單,註解寫明原因)兩處,各自有理由。

影響:
- 主線 a6074273 的 `cmd_seat_check` 兩處 `--json` 與 `--ledger` 都是 `ensure_ascii=False`。這輪修補改掉它,等於回頭引入第二種(實際是第三種)寫法。
- 這個 repo 的席名、lens、引句多半是中文,輸出會整個變成 `\uXXXX`。

重現(指令加輸出):
```
cd /tmp/lumos-seat-work/code-實驗回饋小修第二批/r4-架構對齊-sonnet
python3.14 /Users/enzo/harness/lumos-lab-fixes2/scripts/lumos seat-check r.md --dispatch d.json --json
→ {"report": "r.md", "round": "r1", "seat": "\u67b6\u69cb\u5c0d\u9f4a-sonnet", "lens": "\u67b6\u69cb", ... "out_of_scope": ["\u9019\u662f\u4e00\u53e5..."], ...}
```
`--ledger` 的出界帳同樣變成 `\uXXXX`,跟專案其他帳檔(中文照原樣、grep 看得懂)不一致。

做法:`--json` 改 `_json_text_escaped(out, indent=None)` 或同類。這支現在 `indent=2` 是預設,要確認 `indent=None` 能單行輸出;若不行,就加一個單行參數。`--ledger` 沿用 `scripts/lumos:17730` 的 `ensure_ascii=False` 加換行類替換。

引句:「`print(json.dumps(out))`」
引句:「`quote": q, "reason": "引句錨不進任何派工 material"}) + "\n")`」

## A2 `_seat_check_line` 只用預設 `_kill_esc`,沒帶 `wide=True, hidden=True`
severity: minor
blocking: 否
對照:同家族的 `_secinv_show`(`scripts/lumos:8511`)與 `_lens_visible`(`scripts/lumos:27080`)都用 `_kill_esc(..., hidden=True, wide=True)`,注意不是 `_kill_esc(s)` 單參數。seat-check 沿用上一輪 r2 的單參數用法,所以沒有退步。但專案裡「外來字串整行出口」的慣用參數是帶 hidden 與 wide。具體失敗場景:席名含 U+200B 這類零寬字時,文字輸出不會跳脫成看得見的 `\uXXXX`。

引句:「`print(_kill_esc(line), file=stream or sys.stdout)`」

最嚴重 severity:major;blocking 共 1 條

我在 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r4-架構對齊-sonnet/` 下建了重現用的暫存檔,按派工詞末尾的清理指令還沒刪,請編排者收貨後刪。
