severity: major
**審查結果:2 條 major、6 條 minor,max severity = major。** 沒跑測試總檔、驗收腳本、建置或模擬器。重現只用 `python3.14 -I` 載入 `scripts/lumos` 呼叫單一函式。自己那層暫存目錄已用指定的字面指令刪掉,repo 沒動。證據包 `items` 是空的,所以沒有 E 編號可引。

## Findings

### 1. 看過紅之後中斷,先前的通過沒作廢(Maestro 回 0、但報告沒過或讀不到)
severity: major
blocking: 是**
依據: repro: `python3.14 -I -c '<用 runpy 載入 scripts/lumos;同一份 steps(ui、attempt 1、rc 0、report 不存在)各以 interrupted=False/True 呼叫 _e2e_judge_ui 與 _e2e_red_seen>' scripts/lumos`
```
interrupted False -> fail red True
interrupted True -> unjudged red False
```
file: `scripts/lumos:64334`
引句:「half = len(tries) < 2 and _e2e_cut(steps)   # 第一次沒過、重跑那次沒跑完:還不知道是沒過還是不穩定」

- **情境**:某支 flow 的 Maestro 回 0,但 JUnit 報告有 failure、零案例或讀不到。腳本在 `rc == 0` 就 `break`,不會跑第二次,`mark_red` 也不觸發。
- **接著中斷**:判定變成 unjudged,原因寫「第二次沒跑完」,但本來就不會有第二次。所有步驟 rc 都是 0,所以 `_e2e_red_seen` 回 False,先前的通過留著,推送照放。
- **跟改動前比**:改動前這種情況判 fail,整套紀錄會被覆蓋。
- **觸發機率**:要 Maestro 的回傳碼跟報告不一致,少見。
- **方向**:`half` 只在那次的 `rc != 0` 時成立;或讓 `red` 認得「有嘗試判沒過」。

### 2. 第一次判、但比較早結束的 run,會蓋掉比較新的沒過
severity: major
blocking: 是**
依據: repro: `python3.14 -I -c '<runpy 載入後呼叫 _e2e_keep_old(舊紀錄=11:00 的完整 fail, 新結果=10:00 的完整 pass, red=False, again=…)>' scripts/lumos`
```
keep newer fail vs older pass, again=False: False
keep newer fail vs older pass, again=True: True
```
file: `scripts/lumos:64831`
引句:「if again and t_old and t_new and t_old > t_new:」

- **情境**:r1 全過,但收尾的 judge 沒寫成(逾時,或跑到一半工作目錄被改髒)。接著 r2 沒過,寫進紀錄。之後照腳本訊息補跑 `lumos android-e2e judge …/r1`(按功能時加 `--no-record`)。
- **結果**:r1 不在 history,`again=False`,較舊的通過蓋掉較新的紅。提交後推送放行。
- **違反的條款**:本次改過的計劃 S27 仍寫「重判比既有那筆更早結束的那次也不蓋掉」。改動前按功能那條路擋得住。
- **方向**:既有那筆是紅、而這次結束得更早時也保留;或修改 S27,明寫這個例外。

### 3. 沒看到紅就被中斷,仍丟掉「不完整的通過」
severity: minor
blocking: 否**
依據: repro: 同上載入方式,舊紀錄為 `pass, complete=False`,新結果為被中斷的 unjudged,`red=False`
```
keep incomplete pass when cut without red: False
```
file: `scripts/lumos:64833`
引句:「if red or not old.get("complete") or old.get("result") not in ("pass", "fail"):」

- **情境**:用 `--no-perf` 跑出的通過(推送檢查認這種),再跑一次、還沒看到紅就 Ctrl-C,那筆通過被 unjudged 蓋掉。有記憶體情境時,中途 `stability_judge` 通過後交的那次 judge 也會蓋掉它。
- **矛盾處**:決策 d2 寫「還沒看到紅就被中斷才留」。方向偏保守,代價是要多跑一次。

### 4. 推送檢查只用時間判「工作目錄比較新」,時鐘有偏差就漏掉本機的紅
severity: minor
blocking: 否**(未能實跑重現,照程式讀)
依據: file: `scripts/lumos:66061`
引句:「return (wt if a and (b is None or a > b) else None), None」

- **情境**:提交的通過來自另一台時鐘快 10 分鐘的機器。本機幾分鐘後跑紅,紀錄被覆蓋,但 `ended` 較小,推送檢查忽略它,照提交的放行。
- **不一致處**:`_e2e_keep_old` 的測試已經考慮兩台時鐘不同,這道檢查沒有。
- **方向**:比內容,例如工作目錄有提交版沒有的紅 `run_id`。

### 5. 記憶體判定那次的 `mark_red` 觸發條件沒有測試守住
severity: minor
blocking: 否**(原應 major;不能跑測試,未能重現,降一級)
依據: file: `scripts/templates/android-e2e-run.sh:460`
引句:「if block == "stability_judge" or rc != 0 and block not in ("macrobench", "macrobench_judge"):」

- **改壞方式**:兩支腳本都拿掉 `block == "stability_judge" or`。iOS 沒有這一步,看起來像死碼,兩邊一起刪的話共用函式比對也照過。
- **為何照綠**:`t_android_e2e_stability_red_voids_pass` 只測 `_e2e_red_seen`。紅綠表與跨模式測試只用假 Maestro,沒有「記憶體沒達標後被強制結束」這一列。
- **後果**:記憶體沒達標後 kill,先前的通過留著。

### 6. 新加的中途 judge 被 TERM 砍在寫入鎖裡,會留下殘鎖 ⚠
severity: minor
blocking: 否**(未能重現)
依據: file: `scripts/lumos:42163`
引句:「_, _, err = lumos("android-e2e", "judge", run_dir, "--repo", root, *(["--no-record"] if SELECTIVE else []))」

- **情境**:`mark_red` 期間 Ctrl-C,`kill_group` 送 TERM。judge 沒有 TERM 處理器,若剛好在 `_vault_write_lock` 裡,鎖檔會留下。鎖過期不自動接手,之後每次寫紀錄都等 60 秒後失敗,先前的通過也留著。
- **影響範圍**:時窗只有毫秒級,訊息有印鎖檔位置,可人工清掉。

### 7. 用替身收集腳本時,UI 紅了現在會寫查證紀錄
severity: minor
blocking: 否**
依據: file: `scripts/templates/android-e2e-run.sh:581`
引句:「"""剛看到紅:先交一次還沒跑完的結果,讓同一版先前的通過當下就作廢」

- **情境**:`collector_override` 在 UI 與截圖跑完後才寫進 steps。整套跑、設了 `LUMOS_E2E_COLLECT`、UI 紅時,中途那次 judge 看不到替身標記,照樣寫紀錄。
- **不一致處**:腳本檔頭仍寫「換了就只記總表、不寫查證紀錄」。只影響測試用開關,而且只會寫出非通過。

### 8. 家節點的 PITFALL 摘要行還寫舊的保留規則
severity: minor
blocking: 否**
依據: file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:46`
引句:「同一版先前的結果:這次看過任何一次紅就不留(看到的當下就作廢),只有還沒看到紅就被中斷才留」

那一行仍寫「只有沒判完、或不完整但通過才留舊的」。現在沒判完只有「被中斷且沒看過紅」才留,照舊句改回去會把這次修的東西拆掉。

## 圖譜固定席
- **guard-kill、lumos-cli-read、lumos-cli-lifecycle**:不影響。`scripts/lumos` 的改動只在 `_e2e_*` 函式。
- **bound-tests-gate**:不影響綁定測試的合約。`code-loop check` 裡的 E2E 那道結果會變嚴,是本次目的。
- **測試執行器**:不影響。新分檔用 `_esb_` 前綴,沒看到撞名。
- **測試假綠形態**:不違反。新的行為測試大多有 `★前置★` 斷言;缺口見第 5 條。
- **pitfalls-code-loop、loop-convergence-recording**:不影響,沒動到相關邏輯。
- **只列名的其餘節點**:全文沒逐篇讀;依改動範圍只在 E2E 函式判斷,不受影響。
- **android/ios E2E 兩篇摘要**:新的 WHY、PITFALL 與程式大致相符,例外是第 1、8 條。
- **角色卡**:派工詞尾端沒附卡,略過。

## 腳本鏡頭逐題
- **撞名**:沒有新的 /tmp 檔、埠或固定名稱;`previous.apk` 放在各自的 run 目錄。
- **逾時**:中途 judge 走 `run()`,上限 120 秒。
- **中斷**:judge 被砍後收尾那次會重判,唯一缺口是第 6 條。跨磁碟搬檔中斷時原檔還在。
- **路徑**:捷徑檔用 `islink` 擋,上層捷徑靠 `check-ignore` 回非 0 擋。
- **macOS 與 Linux**:`EXDEV` 有處理,沒看到其他差異。
- **繞過與誤傷**:見第 1–4 條。
- **改掉的舊預期值**:截圖沒跑到改算 unjudged、建置沒成不留先前通過,都對得上 d2,是合理的規則改變。

總結:最高等級是 major
