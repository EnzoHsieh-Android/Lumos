severity: major

**1. C# 筆數接線沒有測試守著**
severity: major
blocking: yes
佐證: `scripts/lumos:80855-80859`(`_run_bound_tests` 裡填 `tails.cs_ran` 的那一段)。`scripts/test_lumos.py:184244` 起的 `t_csharp_lab_fixes2_cs_count` 用假的 `_run_bound_tests`,自己往 `tails.cs_ran` 填值。
場景:
- 正式路徑裡只有 `_run_bound_tests` 會填 `cs_ran`。我把那四行整段刪掉,`-k t_csharp_lab_fixes2` 仍 39 passed,`-k t_spec_gate_cs` 6 passed,`-k t_bound_tests_cs` 241 passed,全部照綠。
- 刪掉之後 spec-gate 會退回「這棧還讀不出支數,只印有沒有跑過」,第 26 項等於沒做,測試卻不紅。
- 那四行裡還可能改壞 key 元組(例如少了 `node`)、`_prof` 或 `method`,測試同樣抓不到。
- 這是必要行為,所以算 major,不是覆蓋面問題。
重現:在 clone 裡刪掉 `if _cs and getattr(tails, "cs_ran", None) is not None:` 起的四行,跑 `python3.14 scripts/test_lumos.py -k t_csharp_lab_fixes2`,結果是 39 passed。
正向佐證:接線本身是對的。我用真的 `_run_bound_tests`、`_cs_trx_run` 換成回傳結果檔的樁,結果檔含一筆 NotExecuted 和一筆 Passed。綁 `OrderTests.Total` 印出「結果檔裡綁的那支執行了 1 筆」,NotExecuted 沒被算進去。所以問題只在測試。
歸因:有證據的原有漏查。這段接線在第一輪就存在,`r2-repair-review.patch` 沒動它。
引句:「+        if _cs and getattr(tails, "cs_ran", None) is not None:」

**2. C# 判紅時「執行了 N 筆」從不顯示,測試卻斷言它存在**
severity: minor
blocking: no
佐證: `scripts/lumos:16959-16961`(`_spec_gate_run_clauses` 只在 `v != "red"` 才印 why);`scripts/lumos:18130`、`scripts/lumos:25105` 對紅色只印 `紅` 或 `detail`。
場景:
- 新程式碼把「紅的接上失敗細節」寫進 `why`,測試也斷言 `"執行了 3 筆" in got["S2"][1]`。
- 但三個消費端都不印紅色列的 why,所以紅的 C# 條款在 spec-gate 的輸出裡看不到筆數。
- 這與第 26 項的「分得出零筆還是全跑」只在綠的時候兌現不一致。
歸因:有證據的原有漏查。紅色不印 why 是舊行為,新增的 `why` 內容沒有走到輸出。
引句:「+            why = f"結果檔裡綁的那支執行了 {k} 筆" + (f";{str(detail)[:300]}" if v == "red" and detail else "")」

**3. 第 27 項「計劃已提交時不多印這句」沒有測試,但註解宣稱抓得到**
severity: minor
blocking: no
佐證: `scripts/test_lumos.py:184277` 起的 `t_csharp_lab_fixes2_keeps_all_at_once` 只有計劃未提交一個情境。
場景:
- 把 `late` 那一段從 `if first is None:` 分支挪到外面,計劃已提交時也會多印「另外這幾條…」。
- 這是 docstring 寫的「應抓到的錯:計劃已提交時多印這句」,但沒有任何案例跑已提交的情況。
歸因:有證據的修復新增(第 2 輪才有的情境)。因為沒有測試,修前修後都判不出差別,所以未判定。
引句:「+            late = [f"{b['id']} {nm}" for b in clauses if b["id"] in keeps for nm in names.get(b["id"], []) if not _test_name_in_rev(rr, "HEAD", nm)]」

**4. 「必派;缺席只提醒,問閘不擋」對舊 panel 閘迴圈不成立 ⚠**
severity: minor
blocking: no
佐證: `scripts/lumos:26368-26373`(舊 panel 迴圈的 `gate_width` 維持 `_TIER_PARAMS` 原值);`scripts/lumos:23786`(`min-seats` 不足會 fail,印「席數不足」)。
場景:
- 第一筆帳在 panel 閘退役日之前的舊 design standard 迴圈,`loop next` 照樣印鏡頭3 為「必派;缺席只提醒,問閘不擋」。
- 但那種迴圈的 panel 閘要求每輪至少 3 個不同審查員,少一席會判「席數不足」。
- 新迴圈走處置閘,這句話成立。
- 我只讀了程式,沒有實際跑出來,所以標 ⚠。
歸因:未判定。標籤是這批新加的,但同一個矛盾在原本的英文值裡也存在,修前沒有比對案例。
引句:「+_REQUIREMENT_LABEL = {"required-gated": "必派;問閘會擋", "required": "必派;缺席只提醒,問閘不擋",」

**5. 目錄模式把名為 `bin` 或 `obj` 的任何目錄整個略過**
severity: minor
blocking: no
佐證: `scripts/test_quality_scan.py:216`(`dirs[:] = … if d not in EXCLUDED`),`EXCLUDED` 現在含 `obj`、`bin`。
場景:
- Python 專案有 `tests/test_a.py` 和 `tests/bin/test_cli.py`,目錄模式只掃到第一支,整體仍報「掃描完成」。
- 我單獨放 `tests/bin/test_cli.py` 實跑,得到 `no_tests` 和 rc=2,證實 `bin` 下的測試被略過。
- 輸出的限制說明有列排除清單,但報告狀態是完整。
歸因:有證據的修復新增。修前會掃進 `bin/`,修後不會。
引句:「+EXCLUDED = {'.git', '.venv', 'venv', 'node_modules', '__pycache__', 'build', 'dist', 'vendor', 'storage', 'obj', 'bin'}」

## 固定席筆記逐條判

這次沒附固定席節點(鏡頭計算超時),無節點可逐條判。我自己對照了這批碰到的合約與計劃筆記:
- 代碼審資安席計劃的「必派;問閘會擋」:程式、測試、筆記三處一致,資安席派工與處置閘判定沒被動到。
- guard-kill 第 21 項:`mg.plats` 的原因字串仍是「指令形狀不支援」,補充句只接在印出那行。
- 規格閘第 20、26、27、33 項:筆記與程式一致。第 26 項的紅色顯示見 finding 2。

## 本案特定鏡頭(沒有放寬或收緊任何判定)

- spec-gate:紅綠與風險分級沒變。`_spec_gate_verdict` 只多了常數;`why` 只在 `n is None` 且判定已定時替換,不改 `v`。
- keeps:`late` 只在 `first is None` 分支加印,`return out, True` 照舊。計劃提交後的 `_test_exists_before` 判定沒動。
- 合併快篩:`_kill_merge_off` 只在印出行加 `note`,`mg.plats` 的值不變。
- 骨架:`t_csharp_lab_fixes2_new_project` 實測空骨架仍判風險高,骨架內沒有 `[[`。

## 三問與證據

①原問題的修復效果:
- 骨架不含 `[[`、標籤不帶括號、`_BOUND_CS_PROFILES` 加平台名也印補充句:`-k t_csharp_lab_fixes2` 39 passed(修後)。
- r1 修前紅的證據取自 `r2-behavior-cases.json`。我沒有獨立重跑修前版本,修前結果標未判定。
- 第 26 項的行為證據:上面 finding 1 的樁實測。

②修補處的正常、錯誤與相鄰路徑:
- `-k new_project_warns` 12 passed、`-k t_entry_latch` 28 passed、`-k test_quality` 85 passed、`unittest test_test_quality_scan` 31 passed(修後)。
- `-k kill_merge` 與 `-k loop_next` 當時還在跑,我沒等到結果,標未驗。
- `-k bound_tests` 與 `-k choice_kill_merge` 沿用作者的 402、365 支數字,我沒有重跑。
- 品質套件摘要:`test_quality_scan.py`、`test_quality_semgrep.py` 的 sha256 與 `scripts/lumos` 裡的摘要一致。

③新發現在修前修後的結果:
- finding 1:修前修後都紅不了(原有漏查)。
- finding 5:修前會掃進 `bin/`,修後略過(修復新增)。
- finding 2、3、4:修前修後沒有可比案例,未判定。

沒驗到的範圍:`FileNotFoundError` 分支在來源檔被刪掉的競態下會誤報成「找不到 Semgrep 執行檔」,我沒有實跑。

總結:最高等級 major
