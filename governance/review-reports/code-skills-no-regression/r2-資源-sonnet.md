severity: major

第 2 輪找到 3 條:1 條 major(按一次 Ctrl-C 會留下算成有效的錯分數)、2 條 minor。

## 發現

### R1 按一次 Ctrl-C 時正在判分的場次,被存成有效但分數錯,重跑還會跳過
severity: major
blocking: 是
依據: repro: `python3.14 -B r1.py`(獨立程序群組;腳本在我的臨時目錄,做法見下)

引句:「return subprocess.run([*self.wrap, *a], cwd=self.d, env=F._git_env(), encoding="utf-8", errors="replace", capture_output=True, timeout=limit)」

位置:`governance/eval/skills-no-regression/tasks.py:29`、`run.py` 的 `one()`(第 310 行附近的 `try_grade`)。

走一遍:
1. 判分用的 git、lumos、sandbox-exec 子程序跟執行器在同一個程序群組。終端機按 Ctrl-C 時,SIGINT 會送給整個前景群組,這些子程序當場被打死。
2. `Run.sub` 不看回傳碼是不是訊號,檢查直接得 False。`r.git` 則拿到空字串,有些檢查反而會得 True。
3. `void_reasons` 在判分之前就算完了,所以 `invalid` 是 `[]`,`grade_error` 是空字串。
4. 下次重跑,`still_needed` 印「已有有效結果,跳過」。這個錯分數會進彙總,可能讓硬規則被判成退步,也可能把退步蓋掉。

重現:用假的 `launch`,`grade` 換成經 `T.Run.sub` 跑 `sleep 3` 的一條檢查,判分途中對自己的程序群組送 SIGINT。輸出:
```
收尾中,正在停掉跑到一半的場次;再按一次強制結束
T01__after__claude-sonnet-5-6__1 0/1 0s 0 tok
SystemExit: 中途停止
{'checks': {'指令過了': False}, 'invalid': [], 'grade_error': '', 'stopped': None}
T01__after__claude-sonnet-5-6__1 已有有效結果,跳過
重跑回傳: None
```

自測抓不到這個:`interrupt()` 用 `p.send_signal` 只打執行器一個程序,也沒有涵蓋判分階段。

最小修法:判分結束後若 `INTERRUPTED.is_set()`,清掉 `checks`,把 `grade_error` 寫成「判分時被中斷,用 --regrade 重判」。或讓判分子程序另開群組。

### R2 子程序已結束、只剩背景孫程序握著 stderr 時,會空等到上限並記成逾時
severity: minor
blocking: 否
依據: repro: `python3.14 -B r2.py`

引句:「return p.communicate(timeout=0.5)[1][-500:], "執行中斷" if INTERRUPTED.is_set() else why」

位置:`run.py` 的 `run_group`(第 223 行附近)。迴圈只靠 `communicate` 判斷結束,從不看 `p.poll()`。

`run.run_group(["sh","-c","sleep 30 & exit 0"], 3)` 的輸出:
```
('', '逾時') 3.1
```
sh 立刻就正常結束了,結果卻等滿 3 秒並判逾時。正式場的上限是 1500 秒,該場還會作廢重跑、再花一次額度。

真的 `claude` 會不會讓背景程序繼承它的 stderr,我沒有實跑(依規定不呼叫),所以標 minor。修法:逾時分支裡先看 `p.poll() is not None`,已結束就照正常結束收。

### R3 強制結束或被 kill 後重跑,會蓋掉上次花過額度的事件流,也不列為作廢場
severity: minor
blocking: 否
依據: file: `governance/eval/skills-no-regression/run.py:272`

引句:「if not out.exists():」

情境:連按兩次 Ctrl-C 走 `os._exit(130)`,或程序被 kill。此時 `<rid>.jsonl` 已寫了一部分,`<rid>.json` 還不存在。重跑時 `still_needed` 直接回 True,不改名;`launch` 的 `raw.open("w")` 把舊紀錄截掉。

登記檔寫「作廢場照列」,且場數上限 160 把作廢場算在內,這一場兩邊都會漏掉。修法:json 不在但 jsonl 在時,同樣改名成 `.void<n>`。

## 立場三問的其他結果
- **子程序收尾:** 除 R1、R2 外,`terminate_group` 只收得到受測會談自己那一群,它另開群組的指令收不到。筆記與報告已寫明這個限制,不另報。
- **時間預算:** 觸發題 240 秒、規則題 1500 秒,逾時會作廢並可補跑。判分的 60、120、300 秒逾時會進 `grade_error`,彙總判成無定論,不會誤放行。
- **大檔與暫存:** 事件流逐場讀完就放掉,彙總規模小。`runs/` 與兩個暫存根靠人手刪,報告第 7 步有寫。沒有發現二次方工作造成的實際問題。

## 證據包逐條
- 誤報: Eae79b54dedbf 理由:`fixtures.py:85` 是題目用的字串內容,而且寫法本身是 `with open`。
- 誤報: Eb93acfce582d, Ee288c3fb7ef0 理由:只是兩個 `threading.Event`,單步 set 與 is_set,併發鎖類不在這個 repo 範圍。
- 誤報: Eeb05bd181428 理由:用 `with` 開檔,任何路徑都會關(覆寫舊紀錄的問題另見 R3)。
- 誤報: E5d00a904379d, Ed49a584f07c3 理由:自測裡有 60 秒上限的輪詢,以及送兩次訊號之間的間隔。
- 誤報: E5aa9c61cd85c 理由:`tarfile.open` 用 `with`;整包先讀進記憶體,但只含技能與工具目錄,量小。
- Efd5da2dd1c6e(事件迴圈):不適用,沒有 asyncio。
- E876b46d7022a(外呼):子程序大多有逾時;`claude` 由 `run_group` 控管,缺口見 R2。
- Ef346573f6e5f(熱路徑):誤報,重抽 4000 次乘 11 題,量小。
- Eec3e726527a6(記憶體):誤報,`communicate` 只累積 stderr,stdout 直接寫檔。
- Ec13ee3166176(平行):最多 3 條執行緒;中斷路徑的缺口見 R1。

表態記錄裡「py-parallel 已滿足」只在受測會談那一段成立,判分子程序那段不成立(R1)。

## 圖譜固定席
這次改動在既有節點只碰到 `scripts/test_lumos.py`,而且只新增一支跑自測的測試。
- **測試假綠形態:** 不影響。新測試同時要求回傳碼 0、通過數超過 30、沒有 FAIL,不是修 bug 的翻紅釘。
- **授權與歸屬:** 不影響。沒有動 `_VENDORED_TOOLKIT`、`scripts/lumos` 檔頭或任何會被複製的檔。
- **bound-tests-gate:** 不影響。閘的程式沒改。
- **canary-audit:** 不影響。記帳路徑沒改。
- **guard-kill:** 不影響。rc 與 JSON 輸出沒改。
- **test-quality-handbook、測試執行器、arch-alignment-lens:** 不影響。執行器和鏡頭定義沒改,只多一支測試(它帶 300 秒逾時)。
- **超出上限只列名的節點:** 不影響,理由同上,沒有改到它們管的行為。
- **殘留:** 派工說明寫這次殘留索引沒有改動;鏡頭裡「算不出來」那段我沒有另外翻索引與治理帳核對。

## 沒做到的
- 派工詞提到尾端附「修補鏡頭與三問」,我讀到的檔裡沒有,所以沒答,也沒做修復回歸歸因。
- 沒有呼叫 `claude`,沒有跑完整自測。兩個重現在臨時目錄的副本上跑,做完已刪除該目錄,repo 沒有改動。

最高等級:major。
