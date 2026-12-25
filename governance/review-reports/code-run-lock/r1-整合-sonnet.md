severity: major

## F1 看門狗被卡住超過 10 分鐘時,沒有測試守「照樣判完每日治理」
severity: major
blocking: 是
引句:「check("★另一份已跑 %d 分鐘 → 離開碼 %d★" % (mins, want_rc), rc == want_rc, "rc=%s\n%s" % (rc, out[-500:]))」

S15 要求擋住它的那份跑超過 10 分鐘時,要發通知、照樣判完每日治理、以離開碼 3 結束。11 分鐘那格只斷言離開碼和通知內容,`_st`(每日治理的判定)拿到後沒用。「照樣判完」只在「鎖檔位置是資料夾」那條路上驗過,那是另一個分支。

具體改壞:在 `governance/wrapper-watchdog.sh` 的 `lk -eq 1` 分支,`lock_trouble blocked …` 之後加一行 `return "$LOCK_RC"`。結果是另一份看門狗一卡住,每日治理逾期就再也沒人判、沒人喊,測試照樣全綠。

依據: repro: 臨時 clone 裡做上述改壞後跑 `python3.14 scripts/test_lumos.py -k t_run_lock_watchdog_own_lock`
```
  ✓ ★另一份已跑 11 分鐘 → 離開碼 3★
  ✓ ★被卡住超過 10 分鐘:通知講的是這件事,不是留下的程序★
  ✓ ★通知程式沒有握著看門狗的鎖★
16 passed, 0 failed
```

## F2 「原因改變要再通知」沒有測試
severity: minor
blocking: 否
引句:「check("★同一天同一個原因只通知一次★", len(lock_notes) == 1 and len(sc.notes()) == 1, sc.notes())」

計劃〈範圍〉3 寫「只在第一次、原因改變、換日時發」。測試只驗同一原因連三次,只發一則。把 `lock_trouble` 的 `now="$1|$(date +%F)"` 改成 `now="$(date +%F)"` 後,同一天先「鎖檔壞」、後「卡住超過 10 分鐘」,第二則會被吞掉,測試仍然全綠。

依據: repro: 改壞後跑 `python3.14 scripts/test_lumos.py -k t_run_lock_watchdog_own_lock`
```
16 passed, 0 failed
```

## F3 預期值表有一格的看門狗那半沒有測試
severity: minor
blocking: 否
引句:「for home in (None, "", "relative/home"):」

預期值表寫:家目錄變數沒設時,「每日治理離開碼 3;看門狗照樣寫下判定、離開碼 3」。這個迴圈在 `for kind in ("daily", "auto")` 裡面,看門狗沒跑。其他測試也沒有在看門狗上拿掉 HOME,所以看門狗在這個情境下若中途中止、沒寫判定,不會有測試紅。

依據: rule:Projects/排程鎖換核心檔案鎖_計劃#S7

## F4 更新主目錄的查核步驟照字面做會看錯
severity: minor
blocking: 否
引句:「2. 兩個指令都沒有列出東西,才更新。」

`Systems/排程整跑鎖`〈更新主目錄〉有三個問題:

1. 正常狀態下(三個舊鎖目錄都不在),`ls -d` 仍會印三行 `No such file or directory`,跟「沒有列出東西」對不上。
2. `ls` 用相對路徑 `governance/…`,步驟沒寫要在主目錄根執行。在別的工作樹或子目錄跑,一樣只看到 No such file,會誤判成沒有舊鎖。
3. 第 3 步的 `find` 在新版還沒跑過任何一次時,`run-locks` 資料夾不存在,會印錯誤訊息,而筆記寫的是「平常應該沒有輸出」。〈退回舊版〉第 1 步共用這個指令。

依據: repro: `ls -d governance/.daily-governance.lock governance/.autonomous-loop.lock governance/.wrapper-watchdog.lock; echo "rc=$?"`
```
ls: governance/.autonomous-loop.lock: No such file or directory
ls: governance/.daily-governance.lock: No such file or directory
ls: governance/.wrapper-watchdog.lock: No such file or directory
rc=1
```

## F5 兩篇舊筆記的摘要仍在講已拿掉的測試與做法
severity: minor
blocking: 否
引句:「這兩支舊測試也拿掉了,量法搬到」

- `Issues/每日治理接管測試把先後接手算成雙開` 只在正文加了更正。摘要的 `PITFALL:` 仍在描述 `t_daily_wrapper_takeover_is_atomic`,它的 `[repro:照本篇〈症狀〉的延後啟動實驗…]` 已經無法執行。
- `Projects/每日治理wrapper活著沒_計劃` 摘要仍寫「S3 抄鎖…兩者都做:同源回指註解 + 一條比對兩份關鍵行為的測試」。抄來的鎖和那條測試 `t_daily_wrapper_lock_matches_source` 這次都拿掉了,本篇沒有改。

依據: file: `docs/lumos-toolchain-knowledge/Projects/每日治理wrapper活著沒_計劃.md:18`

## 鏡頭結論

**新測試實測**
- S15 改壞兩處,測試都沒紅(F1、F2)。
- S12「子程序還在」那段的條件斷言有實際跑到(加探針後兩支都是 `a.poll = -15`、`rc = 3`),不是空過。
- 其餘條款是讀碼對照,沒有逐條改壞。
- `t_run_lock_stress_and_unlocked_control` 會起最多 20 支忙碌程序,超過本席上限,沒有跑。

**測試對照表**:除 F1–F3 外,舊測試守的行為在新測試裡找得到接手者。

**圖譜固定席**
- 測試假綠形態(修法要配前置斷言):不破壞,新測試有前置斷言,也有拿掉上鎖那行的對照組。
- 授權與歸屬:不破壞,兩支新檔都帶 SPDX 兩行,`governance/` 不在隨專案複製的清單裡。
- autonomous-iteration-loop:鎖的舊決策已標作廢並指到 d14,那一節的現況句跟程式對得上。
- anchor-integrity:改到的裁判檔有附新的簽章檔。
- cross-family-audit:這次沒碰交叉審計那段程式,不影響。
- 其餘只列名的節點:沒有逐篇開。

**表態記錄**:`infra-timeout satisfied` 指的是重試迴圈有上限。`_run_lock_orphan` 裡的 `lsof` 沒有時間上限,沒能重現卡住,不列為發現。

**清理**:本席臨時目錄已刪,沒有留下程序,repo 沒有改動。

全份最高等級是 major。
模型編號:claude-sonnet-5-6
