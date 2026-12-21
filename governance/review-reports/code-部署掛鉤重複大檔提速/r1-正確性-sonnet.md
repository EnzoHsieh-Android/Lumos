severity: clean

沒有找到會讓這份 diff 做出錯誤行為、或讓測試抓不到錯的洞。我跑了測試並做了三種改壞實驗,都有按預期紅。

**1. 去重是否真的不改結果**
severity: clean
blocking: no
依據: file: `scripts/hooks/claude/deploy-verify-hook.py:1283`
引句:「return list(dict.fromkeys(found))」

逐一核對 `_namespaces` 迴圈對重複物件做第二次的效果,結論都是沒有新增效果:
- Deployment 名收集:`have` 集合擋掉第二次,`names.append` 不會重複。
- namespace 彙整:`nss[ns] = True` 是同一個鍵。
- `by_ns` 分組:`by.setdefault(ns, {})[name]` 是同一個鍵。
- `_CLUSTER_KINDS` 與 Namespace 刪除特例:第二次算出同一個 `ns = name`,沒有副作用。
- 空 namespace 呼叫 `view()`:第一次出現就已經回 None 或快取好了,第二次相同。
- 去重後的順序:`dict.fromkeys` 保留第一次出現的位置,namespace 與 Deployment 名的先後都不變。
- 元素是否可雜湊:`_scan_yaml_doc` 回傳 tuple,JSON 路徑 `out.append((kind, name, ns))` 也是 tuple,所以不會因不可雜湊而拋 TypeError。
- `-k` 與 `-f` 混用、資料夾多支檔:去重只作用在單一 `-f` 目標內,`found += objs` 之後的跨目標重複照舊,結果不變。

實驗:把去重換成 `sorted(set(found), reverse=True)` 後跑 `-k deploy_hook`,5 個 namespace 順序與名字分組的斷言都紅(256 過、5 紅),所以順序有測試守著。

**2. 剩餘時間檢查與 `_emit` / `run` 的行為**
severity: clean
blocking: no
依據: rule: Projects/部署後驗收_計劃#S29
引句:「if not i % 4096 and self._left() <= 0.2:」

- 走一遍:每段進迴圈時 `i=0` 就會看一次剩餘時間,時限在第一段就用完或在迴圈中間用完都回 None。
- `_emit` 收到 `nss=None` 後走 `self._write(ctx, only, "unknown", …)`,每段各寫一筆未定。已判好的段在 `_emit` 裡當場 `_write`,符合 S29。
- `names` 是 `_resolve` 內新建的區域清單,提早 return 不會汙染別段。
- 小行為變化:時限快用完時,連小檔、已快取的段也會記未定,原本會記成 named。這符合 S29「預算用完時剩下的段記未定」,不算缺陷。

**3. 測試品質與改壞實驗**
severity: clean
blocking: no
依據: repro: 在臨時 clone 的 13ce202d6 跑 `python3.14 scripts/test_lumos.py -k t_deploy_hook_big_inputs_stay_in_budget`,再各改壞一次
```
正常:10 passed;CPUVALS cpu600=0.37 cpu1=0.35 took=0.40(兩次都約 1.05 倍)
拿掉去重:✗ cpu600=4.29 cpu1=0.36 took=4.3(約 11.8 倍)
拿掉時間檢查:✗ cpu=13.30 n=600
```
- 兩種改壞都會紅,測試能抓到。
- 倍數門檻 2 倍離正常值 1.05 倍很遠,離拿掉去重的 11.8 倍也很遠。CPU 時間不含排隊,所以 CI 同機兩份分片搶資源不會灌水。
- `RUSAGE_CHILDREN` 只算已被 wait 回收的子程序;`lab.fire` 用 subprocess 同步等,沒有看到別的子程序混進來。我沒有實測 Linux,只讀了寫法。
- `cpu1` 是第一次呼叫,冷啟動只會讓它偏大,讓測試更容易過,不會更容易誤紅。
- 保底的牆鐘 8 秒對修好後約 0.4 秒仍有 4 倍以上餘裕,第一條斷言原本的誤紅場景(CI 慢 5 倍)現在到不了門檻。
- 四萬個不同物件那條的「600 筆都是 unknown」斷言本身不證明時間檢查有作用,因為 namespace 超過 50 個時本來就會記未定;真正分辨的是 `cpu_w < 5`,拿掉時間檢查就紅。

**4. pitfalls manifest 兩題**
severity: clean
blocking: no
依據: rule: py 效能檢核
引句:「彙整迴圈每 4096 個物件看一次剩餘時間」

- 「迴圈裡重複做不變的工作」:這次修的就是這一條,而且已修到位。
- 「長活的 cache 有沒有上限」:`self.scans` 只活在單次鉤子程序內,鍵是(路徑,遞迴旗標),每支檔只存去重後的清單,不跨呼叫累積,判誤報。
- 併發類題目照指示標誤報。

**5. 圖譜與角色卡**
severity: clean
blocking: no
依據: file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md:62`

- 部署後驗收筆記新增的 PITFALL 行格式齊全,`[test:]` 指到的測試存在。
- 筆記裡「修好後約 1.06 倍、拿掉去重約 9.4 倍」是作者的量測,我量到約 1.05 倍與 11.8 倍,屬於歷史數字的精度差異,不算矛盾。
- 兩個 ★INVARIANT★ 節點(測試假綠形態、授權與歸屬)都不受影響:diff 沒有加新的還原翻紅釘,也沒有動授權檔或 SPDX 標示。其餘節點(測試執行器、bound-tests-gate、canary-audit 等)的合約與這支掛鉤的計時行為無關,判不影響。
- 沒有帶「殘留」徽章的合約,也沒有新增殘留段。
- `be-api-compat`、`be-authz`:這支掛鉤沒有對外 API 或端點,寫出的待驗收紀錄欄位沒變,不影響。

**6. 未報的次要觀察(只供參考,不計 finding)**
- `-k` 的 kustomize 輸出路徑不經 `_scan_path`,所以不會被去重,也沒有快取。這是這次之前就有的行為,diff 沒有讓它更糟,而且新加的時間檢查反而讓它有了上限。
- 測試裡 `same ="".join(` 少了等號後的空格,是風格問題,歸架構對齊席。

總結:最高嚴重度 clean

我的臨時目錄已用指定的整行字面指令刪除。
