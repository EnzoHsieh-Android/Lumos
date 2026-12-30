severity: minor

沒有找到 blocker 或 major 的資安洞。有兩條 minor:F1 是上一輪修補帶出的回歸,F2 是紀錄檔命名的檔「列得出、看不到」。

## F1
severity: minor
blocking: 否
引句:「if any(big and k != "text" for k, big in (kind[o] for o in oids[f])) or not (coded or f in code or "text" in kinds):」
依據:`scripts/review_cover.py` 的 `_opaque`;自造探針在修前、修後各跑一次(見下)。證據包的 E 編號沒有涵蓋這一點。
歸因:有證據的修復回歸

**現象:** 程式檔超過 1 MiB、git 當成二進位、又解不成 UTF-8(或是 UTF-16/32)時,材料現在只列「有變」,看不到內容。這一輪仍算「看過」,`code-loop pass` 回 0。修前同一支檔會整份印進材料。

**攻擊路徑:**
- **誰:** 外部投稿者。
- **從哪裡:** 投稿裡的一支程式檔。
- **送什麼:** `web/evil.js`,第一行是 `eval(process.env.PAYLOAD); // \x00\xff`,後面用註解墊到超過 1 MiB。
- **拿到什麼:** 審查席的材料裡沒有那行程式,記通過照樣成立。

**非刻意的版本:** 超過 1 MiB 的 UTF-16 `.sql`(探針用 1.6 MB)一樣只列檔名。

**實跑結果**(`_Cov` 小專案,看過一輪後新增該檔,再 `freeze --from`、記一輪、`code-loop pass`):

| | 修後 0cf9a4fa | 修前 68b066de |
|---|---|---|
| 1.17 MB 的 `evil.js`,材料裡有沒有 `PAYLOAD` | 沒有 | 有(材料 30035 行) |
| 1.6 MB 的 UTF-16 `.sql`,材料裡有沒有內容 | 沒有 | 有 |

修後端到端:加檔後判定是 `unseen`;`--from` 那一輪記完變 `seen`;`pass` 回 0,只多印一行「這些檔席只看得到「有變」…web/evil.js」。修前只跑了凍結那一段,沒跑端到端。

**為什麼只列 minor:** 凍結和記通過時都會把檔名印出來,材料裡也看得到它是二進位變動。UTF-16 那種另外附了 `git show … | iconv` 指令。NUL 夾壞位元組那種沒有附任何指令。

**計劃書的落差:** 計劃書寫的理由是「很大又不是文字」才只列檔名,UTF-16 其實是文字。

**建議:** 程式檔在 `BATCH_BYTES` 以內一律用 `--text` 印出來。影片用 `.ts` 那種情況另外用檔頭認。

## F2
severity: minor
blocking: 否
引句:「code += [f for f, (old, new) in inside.items() if _bookkeeping_odd(f, old if new == "000000" else new)]」
依據:`_review_cover_host` 的 `skipped` 與 `is_record`;同一支探針。
歸因:有證據的原有漏查

**現象:** 判定把簿記資料夾裡的捷徑當成「要看」,但材料用 `is_record` 依路徑樣式排除,永遠不印它。可執行檔走同一條判定,這一點只讀了程式、沒實跑。

**攻擊路徑:**
- **誰:** 投稿者。這需要刻意擺檔,屬範圍外的刻意偽造那一類。
- **從哪裡:** `docs/.ledger/x/y.jsonl`。
- **送什麼:** 一個指向 `../../../run.sh` 的捷徑。
- **拿到什麼:** 席看不到它,之後那一輪就當看過。拿不到執行,所以影響很小。

**實跑結果:**

| 情況 | 修後 | 修前 |
|---|---|---|
| 捷徑加一支普通改動 | 判定列出兩支,材料裡沒有 `y.jsonl` | 判定只列 `other.py`,捷徑完全略過 |
| 只有捷徑 | 判定 `unseen`,`freeze --from` 回 2「沒有任何改動要看,不用凍」 | 沒跑 |

只有捷徑那種是卡住(擋下,不會放行),而且照工具印的指令走不出去。

## 三個問題
**① 原問題修復的行為證據。** 把修後的 `test_review_cover.py` 放到修前版本跑,兩邊逐支比:

| 測試 | 修後 | 修前 |
|---|---|---|
| `t_cover_judge_code_in_bookkeeping` | 17/0 | 2/15 |
| `t_cover_freeze_shows_hidden` | 18/0 | 15/3 |
| `t_cover_seat_names` | 23/0 | 17/6 |
| `t_cover_base_root_and_given` | 31/0 | 27/4 |
| `t_cover_two_fork_points` | 4/0 | 2/2 |
| `t_cover_untracked` | 49/0 | 48/1 |
| `t_cover_record_needs_spec` | 17/0 | 9/1 |
| `t_cover_freeze_refuses` | 13/0 | 9/1 |

數字是「通過/失敗」。最後兩支在修前是丟例外(`'round'`、`('timeout', 'git remote')`)而中斷,只能算部分證據。

上表支持這些修復成立:簿記資料夾裡不認得的副檔名與捷徑要有人看、席名認法、起點與兩個分岔點。

**② 正常、錯誤與相鄰路徑。**
- 上面八支在修後全綠。
- `.json`、`.md`、`.log`、`.png` 這些紀錄照舊不用看,由 `t_cover_judge_code_in_bookkeeping` 最後一段守著。
- 大型程式檔這條相鄰路徑有變,見 F1。
- `_review_dirty` 改用集合,我只讀過程式,行為與原本相同。
- 其他呼叫路徑沒跑,整套測試照規定沒跑,所以不保證整體無回歸。

**③ 新發現在兩版的結果:** 見 F1、F2 的表。

## 三類逐一看過
- **① 提示注入:** 印出來的檔名有走 `_out_clean`,照抄指令用 shell 引號,帶控制字元就改印佔位字,編碼名稱來自固定清單。沒發現洞。
- **② 讀寫與執行越界:** 本次沒有新的寫出路徑、下載或 shell 插值;`review_cover.py` 仍經內容指紋載入。沒發現洞。
- **③ 非刻意繞過:** 只有 F1 的 UTF-16 大檔那一支。分岔點、接主線衝突、席名放寬認法這幾條,我讀程式沒找到一步走過去的路。
- **併發類檢核題:** 照派工詞算範圍外。
- **E7e13cb93ef52(`scripts/lumos` 第 102340 行「資源」):** 是 `with open(...)` 只讀 4096 位元組,誤報。
- **秘密掃描:** 證據包標示沒檢查(off),我也沒有另外掃。

## 暫存清理
- 我自己那一層 `/tmp/lumos-seat-work/code-記通過認看過的內容/資安-sonnet` 已刪。
- 跑紅的測試在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 留了現場。派工詞只准刪自己那一層,所以沒動,請編排者處理。
  - 記得名字的:`gctl-run-` 加上 `hm0n2818`、`3eszuofs`、`a3itz5i1`、`v0odwysb`、`hdvsi2q0`、`wvu92t5y`、`g6joilf1`、`wx7iwrf5`、`l9rfiy99`。
  - 另有兩次 `t_zz_probe` 探針留下的現場,名字沒記到。
  - 那個目錄裡還有大量其他 `gctl-run-*`,不是我的,別整批刪。
