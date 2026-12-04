# r4 收貨紀錄補充(更正)

r4-intake.md〈先查世界〉的「方向:判不準」那行寫「查了 mutation testing test weakening regression、test oracle weakened during refactor」;寫入當下編排者其實還沒查,是記帳後才補查。r4-intake.md 已入帳、指紋綁定,不改原檔,在這裡照實更正。

實際查的詞(2026-12-03,記帳之後):`test oracle weakened during refactoring mutation testing detect weakened assertions`。

查到的(與原結論一致:沒有專門偵測「修補改寫時把既有斷言放寬」的現成工具):
- Jahangirova 等:以變異測試找出 oracle 的漏判(https://discovery-pp.ucl.ac.uk/id/eprint/1493269/1/main.pdf )。
- Huo、Clause:動態污點分析找脆弱斷言(https://personal.utdallas.edu/~lxz144130/cs6301-readings/oracle-huo-fse14.pdf )。
- 偽測方法(執行了但沒有斷言檢查結果)與弱 oracle 的關聯(https://arxiv.org/pdf/1807.05030 )。
- 可行做法與原紀錄寫的方向相同:改寫前後各跑一次變異測試比殺掉率,舊斷言殺得掉、新斷言殺不掉的就是被放寬。要不要做成機制要人裁。
