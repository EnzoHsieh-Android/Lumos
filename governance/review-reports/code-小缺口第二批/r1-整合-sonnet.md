severity: major

## F1 — 有材料讀不到時,擋下訊息叫人填「讀得到那幾份的加總」,照做會把偏小的行數永久寫進帳
severity: major
blocking: 是
引句:「fix = f"--scope-lines 改填 {sum(known)}" if known else」
依據: repro: `python3.14 -B repro.py`(載入本分支的 `scripts/lumos`,直接呼叫 `_scope_lines_dispatch_block`;整份 4000 行、a 包 1000 行、b 包檔案不在、填 4000)
```
['r1-part-a.patch', 'r1-part-b.patch']
['擋下:--scope-lines 填 4000 是整份審查材料的行數,但派工單只給 s 這一席下面這幾份(帳寫了改不掉,所以寫之前先擋):', '    r1-part-a.patch:1000 行', '    r1-part-b.patch:讀不到', '  這一席只看了這幾份 → --scope-lines 改填 1000;--snapshot 照舊(好幾份,改成其中一份會讓引句錨不到)', '  真的把整份給了這一席 → 先在 r1 的派工單把整份快照補進它的 materials,再記一次']
```
file: `scripts/lumos:28803`(`_newline_count` 與下面的 `_scope_lines_dispatch_block`)

**哪裡出錯**
- 材料讀不到時 `counts[mp]=None`,`known` 把它丟掉,`sum(known)` 只剩部分加總。
- 「各份加起來剛好是整份就放行」這個判斷,拿部分加總去比,一定對不上。
- 所以這一席明明拿了兩包(a 加 b 等於整份)也會被擋,訊息還叫人改填 1000。
- 照做就把假數字寫進改不掉的帳,計劃〈不做〉正是因為「猜了就是假帳」才不自動改數字。
- 這也跟函式說明的「判不出來一律放行」不合。

**範圍要講清楚**
- 觸發條件是記帳當下有一包讀不到,例如放在暫存目錄已清掉,或派工單路徑寫錯。
- 我拿歷史帳回放,有「讀不到」的擋下都在 2026-10-15 之前,之後是 0 筆,實際機率偏低。

**建議**:只要有任何一份讀不到,就放行;或仍然擋,但不給具體數字,只講先把讀不到的那份路徑修好。

## F2 — `canary record --help` 仍寫行數「不進任何 gate」「純 telemetry」
severity: minor
blocking: 否
引句:「這一欄不進任何收斂判定,只有一種填法會被擋」
依據: file: `scripts/lumos:114849`
實跑 `python3.14 -B scripts/lumos canary record --help`,印出「★不進任何 gate★——純telemetry」。

計劃〈做法〉收尾列了要改「記帳指令的註解與 `loop next` 的提示」,註解改了,使用者看得到的說明字串漏改。照說明填整份行數的人會被擋,不過擋下訊息自己講得清楚,所以列 minor。

## F3 — 代碼審手冊的記帳範本與指令表沒跟上新規則
severity: minor
blocking: 否
引句:「`wc -l <patch>` 即可,拆包審填那一席自己那一包」
依據: file: `skills/lumos-code-loop/reference.md:131`
- 同一份手冊第 131 行的「一般席」範本仍寫 `--scope-lines <這輪 diff 幾行>`。拆包審照抄會填整份,然後被擋。第 39 行與改過的第 164 行寫的是對的,兩邊互相矛盾。
- `skills/lumos-project-notes/commands/05-設計審查迴圈.md` 記帳那一列的回傳欄只寫「超過 1800 行會提醒拆開審」,沒提會擋。

## 證據包
- **Eb3dd44e0245c**(`scripts/lumos:28803`,資源)
  誤報: Eb3dd44e0245c 理由:`_newline_count` 用 `with open(...)` 開檔,提早返回或丟例外都會關檔;開檔前先驗 `is_file()`,管線與裝置不會讀到。

## 固定席筆記逐條
| 節點 | 判定 | 理由 |
|---|---|---|
| kotlin規則包 | 不破壞 | 型錄改成有一列沒查證就回失敗,WHY 行已同步;現行型錄實跑 `--catalog-only` 為 0 列、rc 0。 |
| loop-convergence-recording、canary-audit | 不破壞收斂判定 | 新擋只在寫帳前回 rc2,不改帳格式;訊息本身的問題見 F1。 |
| design-loop(處置閘第五步合約) | 不影響 | 條款檢查與審材規則沒動。 |
| lumos-cli-read(search 預設排除 superseded) | 不影響 | 沒碰搜尋路徑。 |
| guard-kill(rc 優先序、`--json` 純度) | 不影響 | 沒碰 guard kill。 |
| bound-tests-gate、pitfalls-code-loop | 不影響 | 沒碰合約測試閘與分級邏輯。 |
| lumos-cli-lifecycle(re-inject 保留區外內容) | 不影響 | 沒碰注入。 |
| 只列名的其餘節點 | 未逐篇開讀 | 從改動面(記帳前檢查、規格閘 keeps、照留判活、型錄自檢)看不出牽連。 |

## 新增殘留那一題
`governance/residual-index.json` 在這個範圍沒有改動,`docs/.governance-log.jsonl` 新增行裡沒有含 residual 的列。所以沒有新殘留,也就沒有「換編號重問」或「第二個代理是否另一個」可比;依據是這兩處的 diff 查詢。

## 另外查過
- **測試**:`-k t_canary_scope_lines` 36 過 0 敗,`-k t_spec_gate_high_keeps` 18 過 0 敗。其餘新測試與全套沒跑。
- **歷史回放**:2026-10-15 起新規則會擋 63 筆,按月 21、7、34,跟計劃的「資安席以外 56 筆」量級相符。抽看下來都是真的拆包填整份。
- **舊寬限與型錄的舊說法**:`手冊`、`Systems` 筆記、相關計劃裡已改寫或明標歷史,沒找到另一處仍在指示照舊做。
- **規格閘新擋**:`規格閘.md`、手冊 05 與 INDEX 的描述跟程式一致。
- **暫存**:我的臨時目錄 `/tmp/lumos-seat-work/code-小缺口第二批/整合-sonnet` 已刪除,被審的工作目錄沒有改動。

最高等級:major(F1 一條),另 minor 兩條。
