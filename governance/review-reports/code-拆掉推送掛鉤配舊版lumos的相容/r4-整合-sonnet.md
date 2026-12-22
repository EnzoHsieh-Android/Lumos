severity: minor

審查席:整合與知識同步。沒有找到 major 或 blocker,下面 4 條都是文件殘留。我那一包 `r4-repair-docs.patch` 實際只有 5 篇筆記,不含派工詞提到的 `scripts/lumos`、`ARCHITECTURE.md`、`skills/**`。那些我直接讀真檔核對。

## Findings

**1. 代碼審手冊還寫「lumos 認得時」才帶 `--keep-going`**

引句:「2026-12-20 起掛鉤只記種類、句子由 lumos 的 `_CL_KIND_SAY` 換」

- 這句引句只是把包內同一件事當錨點。出問題的句子在包外的 `skills/lumos-code-loop/SKILL.md` 第 13 行:「pre-push 帶 `--keep-going`(lumos 認得時)」。
- 實際行為:`scripts/hooks/pre-push` 第 704、706 行一律帶。lumos 太舊時,開頭的 `hook-api` 握手就整次擋下。
- 失敗場景:接手的人照手冊,以為舊 lumos 只是退回「先中先報」,實際是整次推送被擋、一道閘都沒跑。
- 計劃〈範圍〉8 的筆記同步清單沒列這支檔。
- 歸因:有證據的原有漏查。`git show <rev>:skills/lumos-code-loop/SKILL.md | grep -c 'lumos 認得時'` 在 2451f4548、452dc5765、6647b7c77、969ff7a35 都是 1。

severity: minor
blocking: 否
依據: file: `skills/lumos-code-loop/SKILL.md:13`
file: `scripts/hooks/pre-push:706`

**2. Issue 的修好條件還要求「通用句納入正本守衛」,但那支守衛已經刪了**

引句:「runpy 用 realpath;通用句納入正本守衛;表態閘那條 FLOW 改寫或刪掉」

- 同篇第 26 行也還寫「通用原因句沒被正本守衛讀」。
- 「正本守衛」是 `t_prepush_cl_reason_sentences_match_plan`,本分支已刪。
- 通用句現在是 lumos 的 `_CL_KIND_SAY_DEFAULT`,`scripts/test_lumos.py` 第 98350 行已經對它下斷言。
- 失敗場景:處理這篇的 REVISIT(2026-12-15,已到期)時,人會去找一支不存在的守衛,想把通用句加進去。
- 本輪修補改過這一行,刪了簡版彙總那半句,沒改這半句。
- 歸因:有證據的原有漏查。這句在 2451f4548、452dc5765、6647b7c77 都在。

severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Issues/推送前收集第五輪放行的小缺口.md:42`

**3. 舊計劃〈推送只跑受影響測試〉只在風險段補了「已拆」**

引句:「舊版 lumos 不認得新旗標時連純文件推送也會變全套(比現在慢,方向安全)」

- 同篇〈做法〉2(第 64 行)仍寫掛鉤「照掛鉤既有的探旗標慣例」找 `dest="pf_pushed_ref"`。
- 〈回退〉(第 94、95 行)仍要人「拿掉……探旗標與多帶的旗標」,並刪 S8 的測試。
- 實際上探針已經拆掉,S8 原綁的 `t_prepush_feature_branch_old_lumos` 也已刪。
- 失敗場景:照這篇回退「推功能分支只跑子集」時,會找不到要拿掉的探針,也找不到要刪的 S8 測試。
- `r4-cases.md` 第三組說三篇舊計劃的殘留句都補了,這兩處沒補。
- 歸因:有證據的原有漏查。`grep -c '探旗標與多帶的旗標'` 修前、修後、被審版本都是 1。

severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/推送只跑受影響測試_計劃.md:94`

**4. 秘密掃描計劃的〈回退〉仍描述已拆掉的提醒行**

引句:「掛鉤配到沒有這支指令的舊 lumos | 掛鉤印一行提醒(被推那一版的設定有開才印)」

- 引句那一列本輪補了「已拆」。同篇第 1147 行的回退說明沒補。
- 那一行寫:只還原 lumos、掛鉤還是新的時,掛鉤每次推送印「這台機器的 lumos 沒有 secret-scan」。
- 實際行為:`hook-api` 還在,握手會過。掛鉤照叫 `secret-scan`,argparse 回 2,掛鉤印「秘密掃描這次沒檢查(離開碼 2),放行」(第 867–870 行的分流,讀碼判定,沒實跑)。
- 「lumos 與掛鉤要同一版一起還原」這個操作建議仍然對,錯的只是對症狀的描述,所以列 minor。
- 歸因:有證據的原有漏查。那句在 2451f4548、452dc5765、6647b7c77 都在。

severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/秘密掃描與套件弱點接進推送前_計劃.md:1147`
file: `scripts/hooks/pre-push:869`

## 配對案例

**repair(修復效果)**

- 〈回退〉節:我在臨時 clone 上從 6647b7c77 把 `pre-push` 與 `test_lumos.py` 換回 969ff7a35。
  - `lumos anchor verify` 失敗,點名這兩支,支持「第一步要重新簽名」。
  - 簽名清單有這兩支、沒有 `scripts/lumos`,支持「第二步不用簽」。
  - 同一狀態下 `doctor --ci --capped` 是 rc=0,不會多擋。
- 舊計劃與 Issue 殘留:只部分修好,見第 2 到 4 條。
- 旗標檢查器:屬測試包,我沒跑,未判定。

**preserve(保留行為)**

- 「先退掛鉤、再退 lumos」的順序沒變,消費專案退法也另寫了一句。
- 退回狀態下的測試子集、第二步、消費專案的 `lumos update` 路徑我都沒跑,未判定。
- 合主線後兩邊測試函式有沒有同名互蓋:沒查,未判定。

## 其他核對

- **掛鉤行為對筆記與手冊**:握手、四欄擋下檔、`push-summary` 有擋與沒擋兩種輸出、被中斷就停,跟 `bound-tests-gate` 的新 WHY、手冊 06 與 08 大致對得上。
- **測試綁定**:分支新增的筆記行裡,`[test:]` 指的名字都存在,`[test-gone:]` 指的都已刪。我只比對了名字,沒逐支讀 S1–S12 的測試內容。

## 固定席節點

| 節點 | 判定 |
|---|---|
| `Issues/code-loop守衛main-direct盲區` | 不影響:本輪只改筆記,掛鉤判哪些 ref 的邏輯沒動。 |
| `bound-tests-gate`(★INVARIANT★) | 不影響:合約測試紅或證不出跑過照樣擋,掛鉤仍叫 `code-loop check`。相關 WHY 已作廢並換新。 |
| `lumos-cli-read`(search 排除 superseded) | 不影響:沒碰搜尋。本分支的作廢是摘要行標記,不是節點 status。 |
| `guard-kill`(rc 優先序、`--json` 純度) | 不影響:沒碰 `guard kill`。 |
| `測試假綠形態`(還原翻紅要配前置斷言) | 我這包沒有測試改動,不影響合約本身。新測試是否照做未判定。 |
| `pitfalls-code-loop`、`reversibility-governance-ledger`、`loop-convergence-recording` | 不影響:本輪沒改風險分級、治理帳格式或收斂紀錄的程式。 |
| 其餘只列名的節點 | 沒逐篇讀,未判定。 |

**新增殘留必答**:我自己查過,`969ff7a35..6647b7c77` 範圍內 `governance/residual-index.json` 沒改,治理帳新增列裡 `residual-ask` 是 0 筆。所以沒有殘留問答換編號或改字重問,也沒有第二個代理要比對。

臨時目錄 `整合-sonnet` 那一層已刪。我沒在被審 repo 做任何寫入,工作樹裡的 `docs/.governance-log.jsonl` 改動在我開工前就在。

總結:整份最高嚴重度為 minor
