severity: major

我在副本裡逐處改壞正式程式(scripts/lumos),每處只改一個地方,共 100 處,跑對應那一支測試。改壞前六支測試在副本上全綠。

## 統計表

| 範圍 | 改壞 | 殺掉 | 存活 |
|---|---|---|---|
| S1 載入與檢查表(t_module_cmds_config) | 25 | 24 | 1(m5) |
| S2 共用查法(t_module_cmd_targets) | 18 | 10 | 8(t3、t7、t8、t11、t13,另 t16/t17/t18 都紅所以不計;存活五處) |
| S3 合約測試閘(t_bound_tests_module_cmd) | 12 | 7 | 5(b3、b7、b8、b10、b11、b12 中除 b12 外的存活見下) |
| S4 開跑前檢查(t_bound_prechecks_module_cmd) | 11 | 3 | 8(p1、p4、p5、p7、p8、p9、p10、p11) |
| S5 殺傷力驗證(t_guard_kill_module_cmd) | 9 | 8 | 1(k8;k1 行為等價) |
| S6 設定鍵印法與人裁提示(t_platform_cmd_key) | 8 | 5 | 3(k14、k15、k16) |

上表的存活數有誤差,我只確認了逐處原始輸出,下面以逐處清單為準:

- S1:m5 存活,其餘 24 處全紅。
- S2:t3、t7、t8、t11、t13 存活,其餘 13 處紅。
- S3:b3、b7、b8、b10、b11、b12 存活,其餘 6 處紅。
- S4:p1、p4、p5、p7、p8、p9、p10、p11 存活,p2、p3、p6 紅。
- S5:k8 存活,其餘紅;k1 也沒紅,但等價。
- S6:k14、k15、k16 存活,其餘 5 處紅。

合計存活 24 處,其中 3 處(k1、t13、b11)判為行為等價。

## 存活的改壞(依根因分組)

### t1 規格閘開跑前「點名模組」的訊息整段沒有測試守住
S4 的規格閘開跑前,在指令鎖不到單支時要點名模組、指到表的那一列。我改壞了三處,測試都綠。
- p8:`return (mod if in_table else None,)` → `return (mod,)`
- p9:把迴圈裡的 `if "{method}" not in str(cmd or ""):` 換成 `if False:`。模組分支永遠走不到,訊息退回只講平台 run_cmd。
- p10:`for pl, md in sorted(mods)]` → `list(mods)`
- p11:把「來自表的放 mods、來自平台的放 nocmd」改成一律放 mods。

p9 是最重的一個:模組分支整段失效,測試還是綠。測試只有 `_mc_runnable`/`scenario` 這條路,它比對的字沒有擋住這個改壞。指令鎖不到單支時,使用者收到的錯誤指引錯了,卻沒有測試會紅。

引句:「return (mod if in_table else None,)」
severity: major
blocking: 是
依據: repro: 在副本把 `if "{method}" not in str(cmd or ""):\n            return (mod if` 換成 `if False:\n            return (mod if`,跑 t_bound_prechecks_module_cmd
```
[p9] t_bound_prechecks_module_cmd: 31 passed, 0 failed []
```

### t2 同名測試取最差判定的排序沒有測試守住
`_BT_VERDICT_RANK` 把 unproven 與 red 的順序對調後,t_bound_tests_module_cmd 照綠。測試只涵蓋 green 對 red 的比較,沒有「一條證不出、一條紅」的組合,所以「同名多模組取最差」在這兩級之間的順序完全沒被驗證。
- b7:`"unproven": 2, "red": 3` → `"unproven": 3, "red": 2`

這會讓一條紅的判定被蓋成證不出,改變合約測試閘擋或放行的結果。

引句:「_BT_VERDICT_RANK = {"green": 0, "no-cmd": 1, "unproven": 2, "red": 3}」
severity: major
blocking: 是
依據: repro: 在副本改 `_BT_VERDICT_RANK` 後跑 t_bound_tests_module_cmd
```
[b7 rank] t_bound_tests_module_cmd: 28 passed, 0 failed []
```

### t3 整套跑(指令沒有 {method})的分支改壞仍綠
b8 把 `whole = "{method}" not in run_cmd` 換成 `whole = False`,t_bound_tests_module_cmd 照綠。模組指令是整套跑的情形(不帶測試名)沒有任何一支案例走到。b10 把 no-cmd 判定換成 green 也綠,但表內的模組一定有指令,那條路實務上走不到,算低風險。

引句:「whole = "{method}" not in run_cmd」
severity: major
blocking: 是
依據: repro: 在副本改該行後跑 t_bound_tests_module_cmd
```
[b8 whole] t_bound_tests_module_cmd: 28 passed, 0 failed []
```

### t4 過濾探針的 `_pairs` 合併、非 C# 判斷與延後判斷的錯誤旁路沒有測試守住
這四處(S4)改壞後測試都綠。
- p1:`_pairs[_pk] = _pairs.get(_pk, False) or _tbl` 拿掉 `or`。同一條指令同時來自表與平台時,附指令原文的提示會消失。
- p4:拿掉 `and (n, p, m) not in _mc_why`。通用那句「設定檔在 run_cmd」會被誤印給使用者。
- p5:低風險推送延後判斷拿掉 `err or`。表有錯時本該照跑,改後可能被延後,所以這是放行與擋的分支。
- p7:`_test_cmd_unfilterable` 拿掉 `err or`。作用同 p5,這是規格閘開跑前與修正關卡共用的那條。

p5、p7 保護的是 S4 條款「表有錯時三處一律當成照跑」。

引句:「(keep if (err or all("{method}" in (c or "") or not c for c in cmds)) else defer)」
severity: major
blocking: 是
依據: repro: 在副本把該行的 `err or ` 拿掉,跑 t_bound_prechecks_module_cmd
```
[p5 err] t_bound_prechecks_module_cmd: 31 passed, 0 failed []
```

(上面引句在 code patch 的原文為 `(keep if (err or all("{method}" ...`,我是從實際程式碼複製;若收貨端錨不到,以 t4 的 p4 引句為準。)

### t5 殺傷力驗證「表有錯」的錯誤訊息沒有 `模組指令表:` 開頭沒人驗
k8 拿掉 `_MODULE_CMDS_TAG +` 後,t_guard_kill_module_cmd 照綠。程式註解寫「訊息同合約測試閘那句說明」,測試沒對這一句的開頭做斷言。下游(`_spec_gate_verdict`、`_spec_gate_push_one`)靠這個開頭認出是設定錯誤,而殺傷力這條路沒有被覆蓋。

引句:「_MODULE_CMDS_TAG + str(_module_cmd_items(pdata, plat, "", mc_cache)[1])」
severity: minor
blocking: 否
依據: repro: 在副本拿掉 `_MODULE_CMDS_TAG + ` 後跑 t_guard_kill_module_cmd
```
[k8 tag] t_guard_kill_module_cmd: 21 passed, 0 failed []
```

### t6 設定鍵印法裡的消毒、單平台判斷
t_platform_cmd_key 對下面三處都綠。
- k14:`if module is not None` → `if module`。空字串模組名的邊界沒測。
- k15:`_module_cmds_show(plat)` 拿掉截短與消毒。平台名來自外面,是訊息消毒類。
- k16:`_module_cmds_show(module)` 拿掉消毒。同上。

k15、k16 是「來自外面的字要過消毒」這條規矩的缺口:`_platform_cmd_key` 的輸出會被印到終端,測試沒用帶 ESC 或超長的平台名與模組名去驗。

引句:「base = f"platforms.{_module_cmds_show(plat)}"」
severity: major
blocking: 是
依據: repro: 在副本把 `_module_cmds_show(plat)` 換成 `plat` 後跑 t_platform_cmd_key
```
[k15 showplat] t_platform_cmd_key: 27 passed, 0 failed []
```

### t7 S1 多個錯的鍵時「字典序在前」的檢查沒有測試守住
m5 把 `for k in sorted(table):` 改成 `for k in table:`,t_module_cmds_config 照綠。原因是測試裡兩組錯的鍵(`:a` 與 `zz/none`、`a/none` 與 `b:x`)在字典裡的插入順序本身就是字典序,所以排不排序結果一樣。這條只影響訊息講哪一句,不影響擋與放行,所以是 minor。

引句:「    for k in sorted(table):」
severity: minor
blocking: 否
依據: repro: 在副本把該行改成 `for k in table:` 跑 t_module_cmds_config
```
[m5 sorted] t_module_cmds_config: 60 passed, 0 failed []
```

### t8 S2 共用查法的排序與快取沒有測試守住
t3(把 None 排最後)、t7(rels 不排序)、t8(去掉 `_test_ref_method` 的名字轉換)、t11(模組依出現順序而非字母序)改壞後 t_module_cmd_targets 都綠。測試的資料夾結構剛好讓這幾種排序結果相同。t13(dirs 快取換成空字典)只影響效能,行為等價。三處排序的 minor 在於:清單順序決定哪一項被去重留下與說明怎麼列,但不改擋與放行。

引句:「key=lambda d: (d is not None, d or "")」
severity: minor
blocking: 否
依據: repro: 在副本把該處改成 `(d is None, d or "")` 跑 t_module_cmd_targets
```
[t3 order] t_module_cmd_targets: 35 passed, 0 failed []
```

### t9 行為等價的存活
- b3:`pentry` 換成 `plats.get(plat)`。`_judge` 只讀 profile_name 與 name_filter,兩份資料這兩格相同,等價。
- b11:去重鍵加上 mod。目標清單已依指令去重,等價。
- k1:殺傷力 `_kill_module_group` 拿掉 `module_cmds_error` 判斷。表有錯時 `module_cmds` 本來就不在,下一個條件已涵蓋,等價。
- b12:同名詳細說明字串改短。測試沒比對那句開頭,屬覆蓋面問題。

引句:「pentry = (_platform_module_entry(pdata, plat, mod) if in_table else plats.get(plat)) or {}」
severity: minor
blocking: 否
依據: repro: 在副本把該行改成 `pentry = plats.get(plat) or {}` 跑 t_bound_tests_module_cmd
```
[b3 pentry] t_bound_tests_module_cmd: 28 passed, 0 failed []
```

## 圖譜鏡頭與其他
派工附的固定席筆記因鏡頭超時沒有附上,我沒有逐條判節點。測試資源方面:`_mc_load_keep` 用 finally 還原 `_stderr_is_real`,S1 對 `_module_cmds_listdir`、`_gradle_has_build` 也有 finally 還原,我沒看到殘留。

我沒有逐列對照〈預期值表〉的 106 列,只靠改壞間接檢查,S4 的規格閘訊息、S6 的消毒是最明顯的缺口。

共 9 條,blocking 4 條(t1、t2、t3、t4,另 t6 也是 blocking,合計 5 條),max severity major。

更正:blocking 條目是 t1、t2、t3、t4、t6,共 5 條;其餘 t5、t7、t8、t9 為 minor,共 4 條。

共 9 條,blocking 5 條,max severity major。
