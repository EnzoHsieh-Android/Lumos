severity: major

我在臨時複本逐個改壞程式、跑 `-k sgfix`,測試包本身(S1 到 S3、S16、S17 共 5 支)抓得住大多數改壞,但有兩個承諾沒被守住。基準版 33 passed、0 failed、1 skipped;skipped 那支 S17 缺 skills,我補複製 skills 後,改壞實驗跑的是 38 passed。

## T1 重下指令的引號拿掉,測試仍全綠
severity: major
blocking: 是
file: `scripts/lumos:36393`(`_cmd_new_code_blocked` 的 `" ".join(_sh_quote(str(x)) for x in redo)`)
失敗場景:
- `--responsibility` 或節點名含空白(例如英文句子)時,印出的重下指令若沒有引號,照貼會被 shell 切成多個詞。
- 我把 `_sh_quote(str(x))` 改成 `str(x)`,`-k sgfix` 仍是 38 passed、0 failed。
- 原因是 `_SGFIX_RESP`、`-dash.py`、`app/src/Fee.kt` 都不含空白,`shlex.split` 照樣切對。
- 只把測試輸入 `_SGFIX_RESP` 改成 `"owns fee rules, not UI layout"`,這個改壞就在 ⑤b、⑤c 翻紅(2 條斷言)。所以是測試輸入沒涵蓋,不是斷言寫錯。
- 筆記 Systems/lumos-cli-write 的 WHY 與 `_cmd_new_code_blocked` 都寫「引號走既有 _sh_quote」,[test:] 守不到這句。

歸因:有證據的原有漏查。
兩版證據:
- 修前(2431062dd)複本:把 `_shlex.quote` 拿掉(改壞),`-k sgfix_new_code` 為 12 passed、0 failed,同樣抓不到。
- 修後複本:同一種改壞也是全綠;換成含空白的 `_SGFIX_RESP` 後翻紅。

引句:「"    " + " ".join(_sh_quote(str(x)) for x in redo)」

## T2 重下指令是否保留「其他理由的 --code」沒有被測試釘住
severity: minor
blocking: 否
file: `scripts/lumos:36384`(`_cmd_new_code_blocked`)與 `scripts/test_lumos.py` 的 ⑤d
失敗場景:
- 實作與 docstring、筆記都說「只拿掉找不到的 --code,其他理由(目錄等)照留,讓人看得到還要改哪支」。
- 我把 `gone` 改成包含所有擋下理由,並把觸發條件改成「有任一 missing」,結果 38 passed、0 failed。
- ⑤d 只驗兩種理由都印出來,沒驗 `lumos new system W …` 那行的內容;⑥ 到 ⑨ 只驗「只有其他理由時不印」。

歸因:有證據的原有漏查。修前版本沒有「找不到混其他理由」的案例,這是 r1 補出來的混合路徑,補了訊息卻沒釘重下指令。
引句:「gone = {c for c, _e, k in bad if k == "missing"}」

## 已驗主張
| claim | input | expected | 修前 | 修後 | 歸因 |
|---|---|---|---|---|---|
| 一次講完(G2) | `--code app/src/Fee.kt --code src` | 兩種理由都印、仍印先規格句、rc 2 | 先遇到非 missing 就提早 return,只講那一種 | 改壞成只印第一筆,⑤d、③b 翻紅 | 修補有效 |
| 重下指令帶齊旗標 | 存在與不存在的 `--code`,加 `--responsibility` | 照貼 rc 0,值原樣 | 修前的 ⑤ 只比 token,不真跑 | 拿掉 `--responsibility`,⑤b、⑤c 翻紅;`--code` 改回分開寫,r1 已有紅證據 | 有效 |
| 說明與重下指令印在 stderr | new、append | stderr 含整句 | 修前整句檢查合併 stdout 加 stderr,印在哪裡都綠 | append 改印 stdout,append ② 翻紅 | 有效 |
| 事故節點與非 system 節點不接先規格句 | `new issue`、`append Issues/Y` | 不印 | 同左 | 把 `_n.fields.get("type") == "system"` 條件拿掉,append ④ 翻紅 | 保留 |
| low-after-impl 事件 | S16 | 只有這條分支記、hard 為真、nodes 為該計劃 | 無 | 改 `hard=False`、`nodes=[]`、事件改成每次擋下都記,④、⑤、⑥ 各自翻紅 | 有效 |
| 空殼提示位置 | 第 3 步後、第 4 步後兩句 | 順序正確 | 無 | 把第二句搬到第 4 步之前,③ 翻紅 | 有效 |

- 筆記與程式一致處:
  - empty 碼在 new 碰不到,因為 `lumos new` 已先濾掉空白值(`code = [c for c in … if str(c).strip()]`)。
  - 理由代碼 dir、abs、outside、vault、case、unreadable、empty 與 `_about_code_path_kind` 對得上。
  - `_STUB_VALUE_HINT` 在規格閘本地與推送前共用。
  - `t_spec_gate_record_keeps_platform` 多一條斷言守推送前那份。
- CLAUDE.md 筆記規則:新 WHY 都有 [出處:] [因:] [test:];反引號只寫自己家的檔,未見違反。
- 範圍 2、3 的未來形狀:未見與範圍 1、4 衝突。

## 三問
1. 原問題的修復效果:r1 的兩個缺口(分開寫的旗標被 argparse 吃掉、找不到混目錄只講一種)有行為證據,真跑重下指令 rc 0,改壞會紅。引號這一環缺證據,見 T1。
2. 相鄰路徑:目錄、絕對路徑、跑出 repo、圖譜資料夾、大小寫、事故節點、非 system 節點的不接保持成立(⑥ 到 ⑨、append ③④)。重下指令保留其他理由的 `--code` 缺釘,見 T2。
3. 同一案例的修前與修後:含空白的 `--responsibility` 在修前與修後的測試下都抓不到「拿掉引號」,屬原有漏查,不是修補引入的。

固定席判定:沒有附加的固定席節點。我只能對手跑清單做判定。
- Systems/測試假綠形態 的前置斷言要求:新測試有 ★前置★ 斷言(S16、S17),但 T1 屬輸入太窄,不是缺前置。
- Systems/bound-tests-gate:筆記 [test:] 綁的測試都存在、都跑得過。
- 其餘固定席與本 diff 無直接牽連,未逐項驗。

未驗範圍:
- `--code=` 寫法在非 POSIX shell 的引號。
- 空白或中文路徑沒有專門案例(T1 同源)。
- 全套測試未跑,只跑了 `-k sgfix`。
- 其他 Issues 筆記的 done 段,我只讀了兩篇,未逐項跑。

臨時目錄已刪(`rm -rf /tmp/lumos-seat-work/code-規格閘四個卡點修補/測試合約-sonnet`)。

最嚴重 severity:major;blocking 共 1 條
