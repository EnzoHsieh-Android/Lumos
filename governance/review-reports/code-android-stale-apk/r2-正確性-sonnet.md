severity: major

## 發現

### F1 時鐘快的機器仍能讓本機的紅漏過推送檢查(整套與按功能跨路徑)
severity: major
blocking: 是
依據: repro: `python3.14 -I r.py`(用 `git show` 取出修前、修後的 `scripts/lumos`,載入後呼叫 `_e2e_gate_worktree_newer` 與 `_e2e_gate_decide`。提交紀錄是按功能通過、ended=2099;本機紀錄多一筆整套 fail、ended=2026,沒提交。need=("cases",["player.open"]))
```
修前 A 本機紅(整套)跨路徑: 提交判 pass-by-feature | 看到較新紀錄 False | 照本機判 -
修後 A 本機紅(整套)跨路徑: 提交判 pass-by-feature | 看到較新紀錄 True | 照本機判 pass-by-feature
```
引句:「看歷史裡的 run-id,不比結束時間:提交的那份可能來自時鐘比較快的機器。」

- **失敗場景**:同事的機器時鐘快,他提交了按功能通過的紀錄。你在同一版整套跑紅了,沒提交。推送檢查現在看得到你的紀錄多了一筆,但接著用它判時照樣放行。
- **原因**:`_e2e_gate_by_feature` 用 `rt >= _e2e_ts(v["ended"])`(`scripts/lumos:65638`)比兩條路的先後,整套的紅「時間比較早」就不算數。
- **反方向同樣有問題**:提交的是快時鐘的整套通過、本機按功能跑紅時,`_e2e_gate_full_note` 的 `_e2e_ts(v["ended"]) >= rt`(`scripts/lumos:66008`)同樣漏掉。這一向我只讀碼,沒實跑。
- **不只影響沒提交的紀錄**:跨路徑比時間的兩行也作用在已提交的紀錄上。
- **測試沒蓋到**:`t_android_e2e_fast_clock_record` 只驗同一條路(整套對整套、按功能對按功能),所以是綠的也抓不到。
- **歸因**:有證據的原有漏查。兩版都放行;修補只修好同路徑的那半,症狀 d 沒有修完。

### F2 本機那份比較舊、只是歷史分岔時,也被當成「比提交的新」而擋下
severity: minor
blocking: 否
依據: repro: 同一支 `r.py`。提交紀錄的歷史是 r3(通過,12-27),本機檔的歷史是 r2(沒過,12-01)
```
修前 B 本機那份較舊且分岔: 看成較新 False | 照它判 -
修後 B 本機那份較舊且分岔: 看成較新 True | 照它判 blocked 按功能驗收還不夠:player.open(沒過)
```
引句:「return (wt if seen(wt) - seen(rec) else None), None」

- **失敗場景**:兩條分支的 App 內容相同(同一個指紋),各自提交過不同的驗收。人停在舊分支 Y(紀錄裡有一筆較早的沒過),去推分支 X(之後重跑通過)。推送被擋,訊息還說「工作目錄裡這一版的紀錄比提交的新(還沒提交)」,兩句都不是事實。
- **觸發條件窄**:要推的不是目前簽出的分支或提交。方向是多擋。
- **歸因**:有證據的修復回歸。修前比結束時間,回 False;修後比集合差,回 True。

### F3 第一次的手動補判會被快時鐘的舊通過擋下,沒過寫不進去
severity: minor
blocking: 否
依據: repro: 同一支 `r.py`。先前那筆是 pass、ended=2099;這次是 fail,手動 judge 不帶 `--history`
```
修前 C 補判沒過被舊的快時鐘通過擋住(留舊的)= False
修後 C 補判沒過被舊的快時鐘通過擋住(留舊的)= True
```
引句:「return not live or any(isinstance(h, dict) and h.get("run_id") == steps.get("run_id") and not h.get("unfinished") for h in rec["history"])」

- **失敗場景**:要同時滿足三件事。
  - 先前的通過來自時鐘快的機器。
  - 這次沒過沒有觸發 `mark_red`(Maestro 回 0 而報告沒過,或 `mark_red` 寫不成)。
  - 收尾的 judge 逾時被砍,使用者照提示自己再跑一次。
- **結果**:`runs` 保留 2099 的通過。歷史會多一筆,推送檢查看得到「較新」,但照它判仍是整套通過,所以放行。
- **取捨**:「補判一律比時間」是為了修症狀 b,跟快時鐘的情況互相衝突。
- **歸因**:有證據的修復回歸。修前沒看過的 run-id 不比時間,會蓋掉。

### F4 手動補判時多帶 `--history`,舊的通過又能蓋掉比較新的沒過
severity: minor
blocking: 否
依據: file: `scripts/lumos:64854`
引句:「而既有那筆可能來自時鐘比較快的機器。live:腳本收尾時交的(帶 --history);歷史裡已有這個 run-id 跑完的結果也算補判。」

- **失敗場景**:某次通過的 judge 當時沒寫成。之後有一次較新的沒過。使用者補判舊的那次,順手加 `--history` 想記進本機總表。這時 `live=True`,歷史裡又沒有這個 run-id,所以不比時間,舊通過蓋掉新沒過。
- **原因**:`--history` 的說明(`scripts/lumos:122309`)只寫「另把這次結果記進本機總表」,沒說它同時決定覆蓋規則。
- **限制**:腳本的逾時提示沒叫人帶這個旗標。我只讀碼判定,沒實跑。
- **歸因**:未判定。修前沒看過的 run-id 不論帶不帶旗標都會蓋,所以這是症狀 b 剩下的一個入口,不是新壞掉的行為。

總結:最高等級是 major(F1)。

## a–g 逐條

| 症狀 | 判定 | 證據 |
|---|---|---|
| a 回 0、報告沒過、後面被中斷 | **修好了** | 修前第一支與整次都是 unjudged、算紅=False;修後都是 fail、算紅=True。強制結束(SIGKILL)時要到收尾才作廢,筆記已寫明 |
| b 補判較早的一次蓋掉較新的沒過 | **修好了**(不帶 `--history` 時) | 讀碼:`not live` 走時間比較;有 `t_android_e2e_late_judge_order` 守。帶旗標的入口見 F4 |
| c 沒看到紅就中斷,不完整的通過被丟 | **修好了** | 同一案例修前「留=False」,修後「留=True」 |
| d 只比結束時間,漏掉本機的紅 | **沒修完** | 同路徑讀碼看是好的;跨路徑兩版都放行,見 F1 |
| e 記憶體判定當下交判定沒有測試 | **修好了**(讀碼) | 拿掉 `block == "stability_judge" or`,`("stability_judge",0,1)` 那格會紅。兩支腳本都驗 |
| f 替身收集腳本,流程紅了先寫紀錄 | **修好了**(讀碼) | `collector_override` 移到安裝之前,第一次 `mark_red` 前就已落地到 `steps.json`。iOS 沒有記憶體收集這塊 |
| g 讀工作目錄紀錄沒用共用守衛 | **修好了**(讀碼) | 改走 `_repo_path_unsafe`,捷徑現在會擋;測試有「是捷徑」那格 |

## 要維持的既有行為

- **完整結果不被不完整的通過蓋掉**:成立。條件是 `old.complete and not new.complete`。
- **重判舊的 run 不蓋掉較晚結束的結果**:手動補判成立。例外是 F4。
- **剛跑完的沒過一律蓋掉先前通過**:同一條路成立(`red` 直接回 False)。跨路徑在推送端會漏,見 F1。一個例外是 run-id 跟紀錄裡別台機器用過的相同時,會被當成補判;修前就是如此。
- **剛跑完的完整通過蓋掉先前沒過**:同一條路成立。
- **整套先判再寫、判不了不寫**:沒有動到。
- **推送檢查讀不懂紀錄就擋**:成立,捷徑現在也擋。
- **`live` 參數呼叫鏈**:
  - 腳本收尾帶 `--history`,`live=True`。
  - `mark_red` 不帶,但 `ended` 是 None,直接回 False。
  - 手動不帶旗標,走時間比較。
  - 整套與按功能兩條路都有傳到,沒有漏掉的呼叫端。
- **歷史鍵(run-id 加結束時間)**:
  - `mark_red` 的未完成筆會被收尾那筆取代。
  - 同一次判兩次時鍵相同、會去重,重判出不同結果時推送端看不出來;修前時間相同也一樣看不出。
  - 缺欄位的舊紀錄會變成 `("None","None")`,不會當掉。

## 測試

我沒有跑任何測試,下面是讀碼判斷。
- 新增的幾支,把被守的那行改壞應該會紅,名稱與說明跟實際驗的一致。
- 缺口是沒有跨路徑快時鐘的案例(F1)。
- `t_android_e2e_keep_rule` 沒有 `again=True` 的格子,那一支由 `late_judge_order` 守。

## 固定席筆記

| 筆記 | 判定 |
|---|---|
| guard-kill | 不影響:沒動 guard kill 的回傳碼或 JSON 輸出 |
| lumos-cli-read | 不影響:沒動 search |
| lumos-cli-lifecycle | 不影響:沒動 CLAUDE.md 注入 |
| bound-tests-gate | 不影響:沒動綁定測試的跑法 |
| 測試假綠形態 | 不影響:主要的新測試有前置斷言 |
| 測試執行器 | 不影響:只在既有分檔加測試 |
| pitfalls-code-loop、loop-convergence-recording | 不影響:沒動分級與記帳 |
| 只列名的其餘筆記 | 依名稱判斷跟這次改的 E2E 判定函式無關,沒逐篇打開 |

## 舊問題(與這次修補無關)

- 被 SIGKILL 的那次 `ended` 是 None,事後手動補判不比時間。它若有紅,會蓋掉較新的通過(方向是多擋),minor 等級。

## 沒驗的範圍

- 沒跑測試總檔、驗收腳本、建置或模擬器,也沒做實際的變異測試。
- F1 的反方向與 F4 只讀碼。
- `_e2e_runs_missing` 與 `_e2e_accept_gate` 不在這次修補內,沒查。

臨時目錄 `/tmp/lumos-seat-work/code-android-stale-apk/正確性-sonnet` 已用字面指令刪掉,repo 內沒有改任何檔。相關檔案:`/Users/enzo/orca/workspaces/lumos-toolchain/android-stale-apk/scripts/lumos`。
