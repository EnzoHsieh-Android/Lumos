severity: major

審查範圍是 `r2-repair-tests.patch`(第二輪對 `scripts/test_lumos.py` 的修補)。程式端 `scripts/hooks/pre-push` 與 `scripts/lumos` 我也讀過。

做法:在臨時 clone(已用字面指令刪除)用 `python3.14 -B scripts/test_lumos.py -k <名>` 逐一改壞實作,看測試有沒有翻紅。我沒設任何 `LUMOS_SKIP_*`。

先講結論:第二輪新增或改動的測試,在你點名的各種改壞上大多真的會翻紅。只有下面 1 條 major 與 2 條 minor 照綠。

## 發現

**1. 根目錄型知識庫的判法,「不需要 `MOC/`」這個改壞沒有測試抓得到**
severity: major
blocking: 是
依據: repro: 在 clone 改 `scripts/hooks/pre-push`,把 `-d MOC && ( -d Verification || -d Systems )` 換成 `( -d Verification || -d Systems )`,再跑 `python3.14 -B scripts/test_lumos.py -k t_prepush_standalone_vault_runs_gates`
```
[M2 vault drop MOC requirement] t_prepush_standalone_vault_runs_gates: 5 passed, 0 failed []
```
引句:「③根目錄只有 MOC/(沒有 Systems/ 也沒有 Verification/)不算知識庫 → 兩道都沒叫、都標這次沒檢查(沒有知識庫)」
file: `scripts/hooks/pre-push:491`
file: `scripts/test_lumos.py`(`t_prepush_standalone_vault_runs_gates` 的 ③)

- **場景:** 驗收條款 S1 規定掛鉤的判法要跟 `scripts/lumos` 的 `_vault_in` 同一套,也就是要同時有 `MOC/` 和 `Systems/` 或 `Verification/`。測試只驗了「只有 `MOC/`」不算(③)。反方向「只有 `Systems/` 或 `Verification/`、沒有 `MOC/`」完全沒驗。
- **後果:** 手動複查時,對一個根目錄只有 `Systems/` 的專案跑 `lumos doctor --ci --capped` 和 `lumos spec-gate --push-check`,真 lumos 都回 2(「找不到知識圖譜」)。掛鉤把 doctor 的非零一律記成擋下(`pre-push` 約第 500 到 520 行)。所以改壞後,只要專案根目錄有一個叫 `Systems/` 或 `Verification/` 的普通資料夾,每次推送都會被「知識庫健康檢查發現問題」擋下。
- **歸因:** 有證據的修補新增行為的測試缺口。修前的 `have_vault`(97bdf659 的 `pre-push:484-486`)根本沒有根目錄判法,這條分支和這支測試都是第二輪新加的。程式本身現在是對的,缺的是測試。
- **修法:** 在測試補一格:根目錄只有 `Systems/`,再補一格只有 `Verification/`,都要斷言兩道閘沒被叫、標「這次沒檢查(沒有知識庫)」。

**2. 舊命名 `docs/knowledge/` 的圖譜,掛鉤端沒有任何測試**
severity: minor
blocking: 否
依據: repro: 在 clone 改 `scripts/hooks/pre-push`,把 `for d in docs/*-knowledge docs/knowledge; do` 換成 `for d in docs/*-knowledge; do`,再跑 `-k t_prepush_standalone_vault_runs_gates` 與 `-k t_prepush_no_lumos_probes`
```
[M20 drop docs/knowledge] t_prepush_standalone_vault_runs_gates: 5 passed, 0 failed []
[M20 drop docs/knowledge] t_prepush_no_lumos_probes: 10 passed, 0 failed []
```
引句:「判法跟 lumos 的 _vault_in 同一套(根目錄 MOC/ 加 Verification/ 或 Systems/)」
file: `scripts/hooks/pre-push:489`

- **場景:** `_vault_in` 認 `docs/knowledge`(舊命名)。掛鉤這半沒有測試。改壞後,舊命名佈局的專案推送時圖譜健檢和規格閘會被靜默標成「沒有知識庫」而不跑。
- **為何只算 minor:** 這個判法在修前就有,不是第二輪造成的;而且彙總會把它標成「這次沒檢查」,不是完全看不見。
- **歸因:** 有證據的原有漏查。

**3. 握手「回傳碼不是 0、但第一行格式正確」這格沒驗,另有一支多餘的別名函式**
severity: minor
blocking: 否
依據: repro: 在 clone 改 `scripts/hooks/pre-push`,把 `if [[ "$ha_rc" -eq 0 && "$_ha_first" =~` 換成 `if [[ "$_ha_first" =~`,再跑 `-k t_prepush_hook_api_mismatch_blocks`
```
[M22 hookapi accept stdout w/o rc check] t_prepush_hook_api_mismatch_blocks: 13 passed, 0 failed []
```
引句:「rc, lines, out = _ppc_run(root, stdin, FAKE_HOOK_API="broken")」
file: `scripts/hooks/pre-push:391`

- **場景:** 假 lumos 的 ⑦ 只驗「回 1、標準輸出空」。「印出合格的 `LUMOS-HOOK-API: 1`、卻回非 0」沒驗。
- **為何只算 minor:** 真的 `cmd_hook_api` 不可能這樣,我講不出實際會發生的情境,只是覆蓋可以更完整。
- **順帶(清理類):** `_cd_ppc_repo(cfg=None)` 現在只剩 `return _ss_ppc_repo(cfg=cfg)`,是多餘的包裝;`_ss_ppc_repo()` 不帶參數時也等於 `_ppc_repo()`。

## 逐條驗收條款的改壞結果

本席實跑過的測試都翻紅,另外 6 次沒有任何翻紅的改壞(全是已寫出的發現或不構成缺口的):M2、M20、M22 是上面的發現;M21(握手版本號放寬成任意位數)我講不出會發生的情境;M24 與 M25 是等價改壞。

| 條款 | 改壞 | 結果 |
|---|---|---|
| S1 根目錄知識庫 | 判法不認 `Systems/`;只要有 `MOC/` 就算 | 翻紅 |
| S1 根目錄知識庫 | 判法不要求 `MOC/` | 照綠(發現 1) |
| S1 九道各自跳過 | home、reread 的 skipped 改成 passed;拿掉秘密掃描那句 echo;其他閘列表漏印原因 | 翻紅 |
| S1/S2 彙總 | 把 `passed` 算進擋下筆數 | 翻紅 |
| S1 刪除推送 | 拿掉「沒有要檢查的推送行」的記帳 | 翻紅 |
| S2 空檔 | 空檔仍印「沒擋」那一行;空檔時回 2 | 翻紅 |
| S2 彙總呼叫條件 | 沒擋下時不叫彙總;只推刪除也叫彙總 | 翻紅 |
| S3 種類句子 | 句子錯置;通用句改字 | 翻紅 |
| S4 探針 | 掛鉤加一行 grep 讀 `$GRAPHCTL` | 翻紅 |
| S5 握手 | `-ge` 改 `-gt`;拿掉 `10#`(08 當八進位);回 2 當成跑壞;最低版本改 0 | 翻紅 |
| S6 彙總失敗 | 沒擋下時彙總失敗改成 `exit 1`;擋下時不印那句 | 翻紅 |
| S8 閘名表 | 從 `_PUSH_GATES` 拿掉 `reread` | 翻紅 |
| S9 種類表 | 句子錯置 | 翻紅(S9 本身照綠,由 S3 測試抓) |
| S10 旗標釘住 | drift 多一個旗標;少一個旗標 | 翻紅 |
| S12 九串字樣 | 九串在 `scripts/lumos` 各只出現 1 次,是真實用法,不是註解 | 結構檢查,但合約本身要求,可接受 |

S11 沒有另做改壞。它掃 AST 找會回 `python-path` 的假 lumos,我只讀了實作。

## 圖譜鏡頭與其他角度

- **圖譜鏡頭:** 這次沒附固定席筆記,所以沒有逐條必答的項目,也沒有「這次新增的殘留」段要答。
- **刪掉的行為(第二輪範圍內):** `t_prepush_multi_ref_blocks` 的 ③④ 換成寫死預期值。原本是「拿 `rows` 算出來的值去比 `rows`」,新的寫死整串,並加驗 code-loop 只叫一次且帶 `--security-only`、不帶 `--diff`。原本守住的不變式有補回,沒有退化。
- **跨檔追蹤:** `FAKE_NEW`、`_SS_PPC_REG`、`_CD_PPC_REG`、`_cd_ppc_add_reg`、`reg=` 在 repo 內已無殘留引用。`_ss_ppc_repo` 與 `_cd_ppc_repo` 的呼叫端全部不帶 `reg`,沒被弄壞。
- **其他(不單獨列為發現):**
  - 新測試 `t_prepush_each_gate_skipped_line` 跑 32 秒,餘裕 6 倍,是這幾支裡最低的。
  - `②b` 的註解說「字串比較會當成比 1 大」,其實 `"00" < "1"`;但數字判法本身有 `10#` 的 `⑥b` 把關,不影響結論。
- **修前證據:** `r2-cases.md` 說修前紅燈原始輸出沒另存。我只重現了發現 1 的修後版本,沒有逐案跑修前版本,所以「新測試在修前紅」這點未判定。
- **沒跑完:** `-k t_prepush` 整批回歸跑了 18 分鐘,輸出被我中途中止,結果未判定。

## 總結

總結:最高嚴重度 major(1 條 major、2 條 minor)
