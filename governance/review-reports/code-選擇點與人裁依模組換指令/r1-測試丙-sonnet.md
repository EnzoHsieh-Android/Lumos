severity: minor

這一包的測試整體很紮實。S2、S4、S6、S7 的預期值表各列,測試都真的造出輸入、斷言預期,我沒有找到改壞後測試仍綠、而且守的是驗收條款行為的情況。底下兩條 minor 是假紅風險和一處斷言沒隔離到,沒有 major。

## cb1 預設的暫存資料夾路徑會讓 S6 的「人裁」比對假紅
severity: minor
blocking: 否
依據: repro: `cd /Users/enzo/harness/lumos-toolchain-module-choice && TMPDIR=$(mktemp -d) env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_choice_kill_no_table_same`
```
32 passed, 1 failed
  ✗ S6 人裁:標準輸出逐字(唯一的例外「有未提交變更」那一句已從兩邊拿掉)跟改之前相同  第 595 字起 實際 "...git add -- '../../../../../../../..<ROOT0>/docs/t-knowledge/Projects/選擇_計劃.md' ..." 預期 "...git add -- 'docs/t-knowledge/Projects/選擇_計劃.md' ..."
```
引句:「check(f"S6 {what}跟改之前相同", key in got and got[key] == exp, _mcn_diff(got.get(key), exp) + f" {excs or ''}")」

- 這支測試在 macOS 預設的 `$TMPDIR`(`/var/folders/...`)下是紅的。`/var` 和 `/tmp` 都是指向 `/private/...` 的符號連結,所以 `/tmp/...` 也一樣紅。
- 我把 `TMPDIR` 換成真實路徑(`/private/var/...` 或 `/private/tmp/...`)重跑,33 項全綠。
- 原因:人裁輸出的「下一步」那行是 `os.path.relpath(ctx.ppath, ctx.rr)`,一邊是真實路徑、一邊不是,就多出一串 `../../..`。這串路徑沒被 `_mcn_text` 的正規化抹掉。
- 這不是主程式的錯。我用改之前的主程式(`git show 5746381944c809a99a47cfc0f6232802c68f9d68:scripts/lumos`)確認過,輸出行為一致,是測試造專案根時沒先 `realpath`。
- 影響:在 macOS 預設環境本機跑會假紅,Linux CI 不受影響。建議造專案根時先取 `realpath`,或在比對前把這段相對路徑正規化。

佐證: file: `scripts/lumos:94313`(`os.path.relpath(str(ctx.ppath), str(ctx.rr))`)

## cb2 S2 547 的端到端沒隔離到「只有預先錯誤列的行不算」那個條件
severity: minor
blocking: 否
依據: repro: 在複本把 `_choice_kill_cross_left` 的 `any(not r.get("pre") for r in (p.get("rows") or {}).values())` 改成 `bool(p.get("rows"))`,跑 `-k t_choice_kill_module_state`
```
82 passed, 1 failed
  ✗ S2 [補] 跨組沒到齊的行:跨兩組且有跑過的列才算(只在一組的、只有預先錯誤列的、已判的、還沒有列的都不算)  [{'file': 'f1.kt', 'line': 1}, {'file': 'f3.kt', 'line': 3}, {'file': 'f6.kt', 'line': 6}]
```
引句:「check("S2 [547] run 事件沒有 cross_left 這一鍵(對照:543 那一份同一鍵是 1)", _mcd_cross_left(re_[0]) == "無" and _mcd_cross_left(ra[0]) == 1,」

- 把 `not pre` 條件拿掉後,547 的端到端(`zeroIsRejected` 加 `cartOnly`、`--max-seconds 0.01`)仍然綠。只有行程內的 `[補]` 小斷言翻紅。
- 我推測 547 那一行的 `plats` 本來就不到兩組,所以被別的條件擋掉,並沒有真的走到 `pre` 判斷。這一點我沒另外驗證。
- 條款本身有被守住,只是靠 `[補]` 那條合成資料的單元斷言,不是表上寫的端到端。
- 這也不是在複本裡引入的新缺陷;表上寫「引擎沒交回過列的行不算」,端到端只證明了這個子集。

## cb3 S2 端到端用 30 秒時限搭上 10 個程序同時跑,慢機器上有假紅風險
severity: minor
blocking: 否
依據: file: `/private/tmp/lumos-seat-work/code-選擇點與人裁依模組換指令/測試丙-sonnet/base1.out`(已隨臨時目錄刪除),內容為 `66.2s  t_choice_kill_module_state  (餘裕 3x)  ⚠ 餘裕不足 3 倍`
引句:「procs["a"] = _mcd_popen(*ra, ("--max-seconds", "30"), **slow)」

- 時限是 `--max-seconds 30`,同時開 10 個程序,假 gradlew 睡 32 秒。
- 機器忙時,基準階段本身可能先吃掉那 30 秒。結果是各情境的 `[54x 前置]`(`crossed(...)`)先紅,不會假綠,所以只是假紅風險。
- 我這台跑 66 秒,執行器已警告餘裕只有 3 倍(上限 180 秒)。

## 其餘查證
- **S6 寫死的對照值是真的舊程式輸出。** 我把改之前的主程式放進複本,用同一份測試檔跑:
  - 只有兩條紅,正是計劃宣告的例外——「有未提交變更」那句,以及 `_cache_path` 新簽名(舊程式收到 tuple 回 `None`)。
  - 其餘 31 條逐字相同。
  - 快取檔名我另外對舊程式實算:`cbe612370b23a1c731c6d88a.exec`(S6)和 `8e94884a8172086b35a4ed37.exec`(`_MCD_CACHE_BEFORE`)都吻合。
  - 正規化沒有把行為差異一起抹掉:下面 M8 讓治理帳多出 `modules: []`,S6 照紅。
- **前置斷言都有。** S2 e2e 的 `crossed()` 先確認 checkout 組跑完、cart 組一次都沒被叫;S6 的 `noread` 要求 rc 0、殺掉、替身零次呼叫。
- **預期值沒有從被測函式算。** 唯一取自被測函式的是 548 的 `_kill_esc(_choice_rerun_only(...))`,但表上本來就這樣寫,而且前面另有逐字的單引號斷言。
- **計劃〈實作紀錄〉列的出入站得住腳。** 守衛測試不是逐行的,這是主程式既有行為,測試改成每行同批測試加模組位置區分,預期值仍照表。

## 改壞實驗
複本在我的臨時目錄,主程式從 repo 複製。複本需要補 `skills/`、`configs/ast-grep/`、`scripts/test_quality*.py` 等配套檔,否則基準就會紅。

| # | 改了什麼(複本的 `scripts/lumos`) | 結果 |
|---|---|---|
| M1 | `on_prep` 的到齊判定改成只要有任一組交回就算(`p["cov"]` 非空) | `t_choice_kill_module_state` 紅 1 條:`S2 [535]` |
| M2 | `on_swap` 換候選時把整個平台的列清空 | 紅 1 條:`S2 [536] 換完之後 cartOnly 那一列還在` |
| M3 | `_choice_kill_pick` 的 `gone`(殺掉列的模組已不在清單)恒為 False | `t_choice_kill_module_ledger` 紅 4 條(純函式層、端到端、575 重跑、沒寫表的 run 事件) |
| M4 | `mods_same` 恒為 True(存活列不比 modules) | 紅 12 條(565、566、569、570、575、576 全紅) |
| M5 | `_cache_path` 無模組組也多接 `\nNone`(舊快取檔名變了) | `t_choice_kill_no_table_same` 紅:`S6 續跑快取檔名`(實際 `1656ed64...` 預期 `cbe61237...`);同時 S2 540 也守 |
| M6 | `_choice_kill_cross_hint` 兩個流(標準輸出和標準錯誤)對調 | `t_choice_kill_module_state` 紅 9 條(543、544、545、548) |
| M7 | `cross_left` 去掉 `not pre` 條件 | 只有行程內的 `[補]` 紅,端到端 547 沒紅(見 cb2) |
| M8 | 無模組時 `modules` 也寫成 `[]` 進治理帳(`if modules is not None`) | `t_choice_kill_no_table_same` 紅:治理帳逐鍵比對(三處,另有 cb1 那條 TMPDIR 假紅混在裡面) |
| M10 | `_choice_disposition` 對帶 `killing_module` 的殺掉列改判 `stale`(模擬推送前那一道多看 `killing_module`) | `t_choice_kill_module_ledger` 紅 8 條,含 S7 `choice-points`、推送前判定 |
| M11 | 統計把 `_MODULE_CMDS_TAG` 開頭的跑不出結果從依列號排除裡拿掉 | 紅 1 條:`S4 另一行只有模組指令表的跑不出結果`(壞法 3、跑不出結果 2) |
| M12a | 在 `_module_cmd_items` 的沒表分支加讀索引 | 沒紅。這個分支不在 S6 走的路上,是我挑錯位置,不算漏守 |
| M12b | 改在 `_kill_module_group` 的沒表分支呼叫 `_platform_name_files` | 紅 1 條:`S6 不讀檔`(替身被叫、`AssertionError`) |

共 3 條,blocking 0 條,最高等級 minor。
