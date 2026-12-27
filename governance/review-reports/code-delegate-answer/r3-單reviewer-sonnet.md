severity: major

原問題舉的幾個案例(同一個值分在兩條條款、排前排後、一支測試綁兩條)都修好了。但「出現過的每一處」還有三條路沒收進來,退款那一條照樣可以交給 AI,那一題也從先問的清單消失。

## F1 條款內文沒加引號的中文值或英文詞值,那一條不算牽涉到,退款條款整條沒看
severity: major
blocking: 是
引句:「ids |= {c for c, x in plan["claims"].items() if has(x["values"])}」
file: `scripts/lumos:16385`
依據: repro: `python3.14 -B repro.py`(在 repo 根跑;腳本如下,F2、F3 共用)

```python
import sys, json
sys.path.insert(0, "scripts")
import test_lumos as t
g = vars(t)
globals().update({k: g[k] for k in g if k.startswith(("_Hd", "_hd", "_HD", "_so_", "_SO_", "_sd", "_SD"))})
Q = _SO_Q.strip("\n") + "\n" + _hd_quote()
# F1
for val, q in (("已受理", "「已受理」"), ("PENDING", "`PENDING`")):
    cl = _SO_C.strip("\n") + f"\n- [S2] 當顯示清單,系統 應 照規定 [test:t2]\n- [S3] 當有人申請退款,系統 應 回 {val} [test:t3]\n"
    with _HdRepo(_hd_plan(_hd_q(), clauses=cl, table=f"| S2 | 名單 | 顯示 {q} | 沒寫 |\n")) as r:
        vid = {v: i for i, v in _hd_ids(r)[0]}[val]
        print("F1", val, "rc=", r.hand(f"item={vid}").returncode)
dcl = _SD_CL + "- [S3] 當有人申請退款,系統 應 記下來 [test:t3]\n"
# F2
for spec in ("S3", "[S3]", "S1、S3"):
    with _HdRepo(_hd_plan(_hd_q(), quotes=Q, clauses=dcl)) as r:
        lid = _sd_mat(r.v, "before")[1]
        _sd_rec(r.d, r.v, lid, [_sd_row(sit="同一筆送兩次", now="只算一次", clause=spec)])
        d = json.loads(r.origin("--json").stdout)["decisions"]["ask"][0]
        print("F2", spec, "rc=", r.hand(f"item={d['id']}").returncode)
# F3
with _HdRepo(_hd_plan(_hd_q(), quotes=Q, clauses=dcl), new={_SO_KT_MAIN: "fun f() {\n    val once = true\n}\n"}) as r:
    lid = _sd_mat(r.v, "before")[1]
    _sd_rec(r.d, r.v, lid, [_sd_row(sit="同一筆送兩次", now="只算一次", clause="S3")])
    bid = json.loads(r.origin("--json").stdout)["decisions"]["ask"][0]["id"]
    lid = _sd_mat(r.v, "after")[1]
    _sd_rec(r.d, r.v, lid, [_sd_row(sit="同一筆送兩次", now="只算一次", file=_SO_KT_MAIN, quote="val once = true", same=bid)])
    print("F3 kind=", json.loads(r.origin("--json").stdout)["decisions"]["kind"], "rc=", r.hand(f"item={bid}").returncode)
```
```
F1 已受理 rc= 0
F1 PENDING rc= 0
F2 S3 rc= 2
F2 [S3] rc= 0
F2 S1、S3 rc= 0
F3 kind= after rc= 0
```

歸因:有證據的原有漏查。修前 `c63079b5` 跑同樣的 B1、B2 案例也是 rc=0;修法的「每一條」沒蓋到這種寫法。

- **原因**:`has()` 比的是 `_so_prose_values` 抽出來的值。引號外它只抽數字和含數字的英數詞,所以內文直接寫「應 回 已受理」或「應 回 PENDING」比不到。
- **對照**:同一句加上引號,修後回 2(修前回 0),差別只在引號。
- **失敗場景**:值 `已受理` 寫在顯示清單那一列,退款條款寫「應 回 已受理」。`item` 登記成功,`--json` 的先問清單變成空的。
- **同一根因的另一例**:預期值表退款那一列的輸入欄寫「退款單已受理之後」,修前、修後都是 rc=0。這裡是整段相等比對,而 `_SoSource.has` 對中文本來是看有沒有包含。
- **跟文件對不上**:函式說明和計劃第 7 條都寫「內文或列裡寫著這個值的每一條」,實際做不到,〈已知限制〉也沒寫。

## F2 決定清單的條款欄寫成 `[S3]` 或 `S1、S3` 時,那一條整條沒看
severity: major
blocking: 是
引句:「ids.add(r["at"])」
file: `scripts/lumos:16377`
依據: repro: 同 F1 腳本的 F2 段
```
F2 S3 rc= 2
F2 [S3] rc= 0
F2 S1、S3 rc= 0
```
歸因:有證據的原有漏查。修前六種寫法(`S3`、`[S3]`、`S1、S3`、`S3 第一句`、`條款 S3`、`s3`)全是 rc=0。修後只有剛好寫 `S3` 會擋,其餘五種仍是 rc=0。

- **原因**:`at` 是代理自由填的字串,收清單時只去頭尾空白。這裡拿整串去對條款編號。
- **寫 `[S3]` 很容易發生**:出給代理的材料就是 `- [S3] 內文`。repo 裡舊的測試也有一條叫「編號照材料抄成帶括號」(見 `governance/review-reports/code-沒講定的決定改成直接列/` 的快照)。
- **引句救不了**:我另跑了 `clause="[S3]"`、引句抄 S3 的「系統 應 記下來」(不含退款),清單標 `found=True`,登記仍回 0,那一題印成「工具清單那一題(不另外問)」。
- **修法方向**:從 `at` 抽出所有 `S\d+`;抽不出任何一條存在的編號時,當成判不出來。

## F3 寫完後那份清單一出來,動工前那份同一題的列(含它講的退款條款)就不看了
severity: major
blocking: 是
引句:「for r in g["rows"] if g else []:」
file: `scripts/lumos:22987`
依據: repro: 同 F1 腳本的 F3 段
```
F3 kind= after rc= 0
```
歸因:有證據的原有漏查,修前修後都是 rc=0。

- **原因**:`_sd_view` 只用 `docs.get("after") or docs["before"]` 組題。寫完後的列用 `same_as` 指回動工前那一題,題號一樣,但動工前那一列(條款 S3、情況、做法、引句)完全不進核對。
- **寫完後的清單沒有條款欄**:它的 `at` 是檔名,所以「決定講的那一條」在這種清單上永遠是空的。
- **失敗場景**:動工前問「退款條款:同一筆送兩次」,沒人回答。寫完程式重列時代理填 `same_as`,情況寫「同一筆送兩次」、位置是某支程式檔,`item` 就收了。
- **更直接的變體**:動工前那一列的情況本身寫「退款送兩次」、寫完後那列沒寫,修前修後也都是 rc=0。
- **修法方向**:`stuck` 看決定題時,把兩份清單裡同一題號的列都收進來。

## 三個問題

**① 原問題修好了嗎?** 舉出的案例修好了,同類問題沒有修完(F1 到 F3)。修前與修後的 `scripts/lumos` 各取一份,用同一支腳本跑:

| 案例 | 修前 | 修後 |
|---|---|---|
| 退款那一列排後面 | rc=0,清單清空 | rc=2 |
| 退款那一列排前面 | rc=2 | rc=2 |
| 一支測試綁兩條 | rc=0 | rc=2 |

推送前那一行在清單讀不懂時全部照列,`-k t_handed_push` 是 2 passed。

**② 有沒有弄壞別的行為?** 我跑到的部分沒有發現。
- `-k t_handed_item`:55 passed,0 failed。`-k t_handed_push`:2 passed。
- 沒有交給 AI 題的計劃,`spec-origin` 的人讀版與 `--json`,修前修後輸出雜湊相同(暫存路徑換掉後比)。
- 有 `_clauses` 集合的題走 `--json` 沒有崩。
- 「擋太多」:預期值表有一列指到不存在的條款 S9 時,所有 `item` 都擋,修後 rc=2、修前 rc=0。訊息有講第幾行,修得掉,而且是計劃寫明的行為,不列發現。
- 擋下訊息只講命中的字,沒講那個字出在哪一條或哪一行。現在收的地方多了,使用者較難查;唯一的指示仍是留 `待人`,不列發現。

**③ 新發現的案例兩版結果:** F1 到 F3 修前修後都放行,只有「加引號的值」和「`at` 剛好是 `S3`」是修後新擋住的。

**固定席節點(逐組判)**
- `lumos-cli-read`、`design-loop`、`bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`:修補沒動搜尋過濾、處置閘、合約測試閘、guard kill 或重灌區段,不會破壞。
- `pitfalls-code-loop`:沒動分級邏輯。
- `測試假綠形態`、`測試執行器`:新測試靠 `_hd_ids` 取值當前置,值不在清單會直接出錯,沒看到走不到分支的情形;執行器沒改。
- 只列名的其餘節點:跟這次改到的函式沒有關係。

**新測試品質:** 它們只用裸的 `S3`、帶引號或數字的值,而且只有動工前清單,所以 F1 到 F3 在全綠下照樣存在。我沒有另做改壞實驗。

**未驗範圍**
- 沒跑整套測試和 lint。
- 沒做效能量測。
- 一個值只被退款測試當「輸入」用(例如 `val amount = 3000`)時,那條條款與測試檔名也不會被看,修前修後都是 rc=0。這算不算「出現過」要看設計取捨,我沒列為發現。

實驗都在自己的臨時目錄跑,跑完已刪。repo 的 `git status` 跟開工時一樣。

最高等級:major
