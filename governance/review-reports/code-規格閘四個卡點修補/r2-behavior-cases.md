# code-規格閘四個卡點修補 r2 待驗行為案例(修前 2431062dd → 修後 e7db3e69c)

案例只是待驗範圍,不是「已修好」或因果成立的證據。新席請獨立核對、必要時自己補案例。

| 組 | 角色 | 待驗行為 | 出處 | 選例依據 | 案例(兩版證據指標) | 未覆蓋 |
|---|---|---|---|---|---|---|
| G1 重下指令值開頭是 - | repair | `new system Z --code src/a.py --code <找不到> --responsibility=-<文字>` 擋下後印的重下指令照貼重跑 rc 0、responsibility 原樣 | 計劃 S1「重下指令…存在的 --code 與其他旗標照留」 | argparse 把 - 開頭的值當旗標(issue9334) | 測試 t_sgfix_new_code_missing_teaches_order ⑤c;修前紅輸出見 r1-repro.txt | `--code=` 寫法在非 POSIX shell 的引號(工具只保證 POSIX) |
| G1 | repair | 存在的檔名開頭是 -(`-dash.py`)也照貼得上 | 同上 | 變異「--code 分開寫」存活後補 | ⑤e(修後才有,修前版本沒有這條測試) | — |
| G1 | preserve | 一般 --code 與 --responsibility 的重下指令照貼重跑 rc 0 | 計劃 S1、預期值表 S1 列 | 修補改了重下指令的格式 | ⑤b;修前版本的 ⑤ 只比 token 形狀,修後改成真跑 | — |
| G2 一次講完 | repair | `--code <找不到> --code src`(目錄)→ rc 2、兩種理由都印、仍接先規格那句 | 計劃 S1 與實作者自報「一次講完」 | 席位 C2、R1、T3 的輸入 | ⑤d;修前紅輸出見 r1-repro.txt | 找不到混 vault/case/abs 的組合沒逐一測 |
| G2 | preserve | 只有目錄、圖譜資料夾、大小寫、絕對路徑、跑出 repo 時不印先規格那句;事故節點不印 | 計劃 S1 | 修補改了迴圈的提早回傳 | ⑥、⑥b、⑦、⑧、⑨(修前修後同一組斷言) | — |
| G3 引號 | preserve | 節點名或路徑含空白、中文時重下指令照貼可用 | 計劃 S1 | 改用 `_sh_quote` | 未直接測空白與中文;`_sh_quote` 就是 `shlex.quote` | 空白、中文路徑沒有專門案例 |
| G4 串流 | repair | new 的說明、重下指令與 append 的說明都在 stderr | 預期值表 S1 列「stderr 含…」 | 席位 T1 的改壞 | ②、③ 與 append ② 改斷言 r.stderr;把三處改印 stdout 的變異各自紅(r1-repro.txt) | — |
| G5 | — | 註解破折號 | — | — | 無行為 | — |
| 筆記 | — | lumos-cli-write WHY、每輪修補差異派工 WHY 跟程式一致 | CLAUDE.md 鐵則 1、5 | 席位 X1、T2、T3 | 讀筆記對程式 | — |
