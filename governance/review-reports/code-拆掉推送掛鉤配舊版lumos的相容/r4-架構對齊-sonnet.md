severity: clean

架構對齊審查,被審版本 `6647b7c77`。沒有判成 minor 或 major 的不對齊。另有 2 點 ⚠ 交編排者。

## 一、分層與依賴方向

**對齊。**

- **握手子指令:** `hook-api` 跟既有「給掛鉤叫的子指令」`python-path` 同一層、同樣的註冊與分派寫法(file: `scripts/lumos:109757`)。它只印版本,掛鉤只看離開碼與第一行。
- **閘名與句子:** 掛鉤只把短閘名和擋下種類代碼寫進擋下檔,中文名與句子由 lumos 查 `_PUSH_GATES`、`_CL_KIND_SAY`。這比原本掛鉤自己存句子表更貼近分層。
- **拆掉的跨層讀檔:** 掛鉤讀 `scripts/lumos` 原始碼找旗標字樣的那幾處都拿掉了。仍讀 `scripts/test_lumos.py` 的三個探針,讀的是被推工作樹的測試執行器,註解寫明是使用者裁定保留。
- **記帳與消毒:** 彙總沿用 `_note_audit_root`、`_esc_clean`、`_gate_event_or_warn`(file: `scripts/lumos:71965`、`scripts/lumos:27457`、`scripts/lumos:2338`)。
- **第四輪修補:** 旗標檢查器改用同一支測試檔既有的 `_lumos_parser_tree` 與 `_parser_flags`(file: `scripts/test_lumos.py:11525`、`scripts/test_lumos.py:11583`)。原本自己跑 `--help` 剖字串的第二套取法已消失。

## 二、命名與錯誤處理

**對齊。**

- **命名:** `pp_record_gate`、`pp_record_ref_gates_skipped` 沿用 `pp_record_block` 的前綴與靜默寫檔寫法(file: `scripts/hooks/pre-push:134`、`:145`、`:152`)。
- **狀態詞:** `blocked`、`passed`、`skipped` 是治理帳既有的詞。
- **回傳碼:** 各閘維持「1 擋、128 以上交 `pp_stop_if_signaled`、其他非零放行並講一句」(file: `scripts/hooks/pre-push:113`)。握手與彙總兩支新呼叫也接了中斷處理。
- **握手的例外:** 握手「任何對不上都擋」跟各閘的放行慣例不同。它是閘前置條件,位置與寫法比照緊鄰的 `_lumos_py314` 找不到就 `exit 1`。

## 三、有沒有第二種做法

**沒有判成第二種做法。**

- **版本號:** `_HOOK_API_VERSION` 跟 `LUMOS_VERSION`(file: `scripts/lumos:277`)管的事不同。前者是掛鉤與 lumos 之間的介面版本,後者是手動 bump 的發布標籤。`_HOOK_API_VERSION` 上方的註解有講明。
- **新舊混用:** 推送掛鉤裡原本的「讀原始碼探旗標」被握手取代,沒有兩套並存。
- **知識庫判法:** bash 的 `have_vault` 補上「根目錄就是知識庫」這一格(file: `scripts/hooks/pre-push:487`),是擴充掛鉤原有的判斷。跟 `_vault_in` 兩份並存的理由寫在註解,並指名測試守著。

### ⚠ 交編排者(不硬判,不計入條數)

**⚠1 彙總失敗那句用「回 N」,其他同類訊息用「離開碼 N」。**

引句:「echo "推送彙總沒印出來(lumos push-summary 回 $ps_rc);擋下原因看上面各段" >&2」

- 這份 diff 把 Room 守衛的 `rc=`、回頭重讀的 `rc=` 都改成「離開碼」(file: `scripts/hooks/pre-push:835` 起那一段)。
- 沒判 minor 的原因有二。鄰居本身不一致:`pp_stop_if_signaled` 仍印 `rc=`(file: `scripts/hooks/pre-push:113`)。計劃〈範圍〉6 也逐字指定了這兩句。

**⚠2 推送前掛鉤認得根目錄型知識庫,提交前掛鉤不認得。**

引句:「if [[ $have_vault -eq 0 && -d MOC && ( -d Verification || -d Systems ) ]]; then」

- file: `scripts/hooks/pre-commit:41` 起只認 `docs/*-knowledge` 與 `docs/knowledge`。
- 這是 pre-commit 原本就有的缺口,不在這份 diff 範圍;pre-push 這邊跟 lumos 的判法一致。

## 修補鏡頭(第四輪:2451f454 → 452dc576)

這段差異在程式側只動 `scripts/test_lumos.py`。

**方法:** 在自己的臨時 clone 裡把 lumos 的 `--capped` 改名,兩版各跑 `python3.14 scripts/test_lumos.py -k prepush_hook_api_flags_pinned`。

| 版本 | 結果 |
|---|---|
| 修前 2451f454 | ⑤紅,報 `doctor: --capped`;4 passed、1 failed |
| 修後 452dc576 | ⑤紅,報同一項,⑥⑦綠;6 passed、1 failed |

- **① 原問題的修復效果:** 取法從子程序剖 `--help` 換成直接讀解析結構(讀原始碼確認),同一個改壞案例兩版都抓得到。
- **② 正常、錯誤、相鄰路徑:** 被審版本沒改壞時跑同一支,7 passed、0 failed。「旗標只剩說明文字提到」與「子指令整支不見」由⑥覆蓋,「旗標都在不報」由⑦覆蓋。
- **③ ⑥⑦在修前的結果:** 未判定。修前的檢查器簽名不收假解析結構,同一案例載不進去。
- **合進新主線(preserve):** 被審版本的 `def t_` 沒有同名重複。跟主線 `969ff7a35` 比,少了 5 支,名稱都對應這條分支要拆的舊行為(`*_old_lumos`、`plain_summary`、`cl_reason` 對照表)。
- **歸因:** 本席沒有判定為缺陷的發現,所以沒有回歸或漏查可歸因。

## 固定席節點與合約行

- **`bound-tests-gate`(★INVARIANT★):** 合約測試的判定邏輯沒改。掛鉤仍是 rc1 記擋下,改的是第四欄寫種類代碼。舊的兩條 WHY 已標 `status:superseded` 並指到新計劃。
- **`lumos-cli-read`(★INVARIANT★ search 排除 superseded):** diff 沒碰 search。
- **`guard-kill`(★INVARIANT★ rc 優先序、`--json` 純淨):** 兩條相關程式都沒碰。
- **`測試假綠形態`(★INVARIANT★ 還原翻紅要配前置斷言):** 新的檢查器配了⑥⑦前置,⑤的改壞實驗兩版都翻紅。
- **事故 `code-loop守衛main-direct盲區`:** `pp_range_for` 的範圍推導沒改。
- **★RISK★ 三篇:**
  - `pitfalls-code-loop`:`--pushed-ref` 改成一律帶。
  - `reversibility-governance-ledger`:`prepush-summary` 只多一個附加欄 `skipped`。
  - `loop-convergence-recording`:沒有相關改動。
- **其餘只列名的節點:** 本席只管一致性,沒有逐篇打開。
- **殘留必答題:** 這次沒有新增殘留。我在 `969ff7a35..6647b7c77` 上查過,`governance/residual-index.json` 無改動,治理帳 diff 裡 `residual-ask` 出現 0 次。因此沒有問答換編號或代理替換可對。

臨時目錄 `架構對齊-sonnet` 已刪。跑測試用的是被審工作樹與自己的 clone,沒有設任何 `LUMOS_SKIP_*`。

不對齊共 0 條,其中 major 0 條。
總結:整份最高嚴重度為 clean
