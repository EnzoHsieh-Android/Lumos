severity: minor

**四條上一輪問題**
1. **任何帶 `-R` 的指令都被放過:修好了。** 舊的讀字判法整段刪掉,改成比對整份動作檔的指紋。`cp -R configs/ast-grep …` 這類插入會讓指紋改變。
2. **沒有名字的步驟沒檢查:修好了。** 指紋算的是整個檔,跟步驟有沒有名字無關。
3. **花費加總改壞照綠:主要的改壞抓得到,還剩一個小漏(F1)。**
4. **反引號讀根目錄的檔看不到:修好了。** 理由同第 2 條。

**實跑結果**(臨時複本,跑完已刪)
- 現行 `action.yml` 算出的指紋跟考題記的 `d76811a4…eeb75` 一致。
- 指紋對這些改動會紅:在 `run:` 區塊加 heredoc、加續行後接井字號行、行尾加反斜線、`env` 多一個 `PYTHON_VERSION`。
- 只改版本值或雜湊值不會紅,合理的升版不會誤紅。
- 在反斜線續行後插空行不會改變指紋。現行動作檔沒有續行、heredoc 或跨行引號,所以目前沒有實際的失敗情境,不列為發現。
- 花費加總改成下列寫法都會紅:數場數、漏掉沒讀成的場、漏掉空意見的場、去重、漏掉最後一場、最大值乘場數。
- `selftest.py` 跑三支(`t_every_review_lands_in_its_own_cell`、`t_closing_the_terminal_stops_everything`、`t_interrupted_review_stops_paying`)全部通過。
- 沒跑 `test_cloud_run.py` 的考題函式,也沒真的送雲端試跑。

**失敗訊息教的順序**:對照 `cloud_run.py` 與 `cloud-run.yml` 讀過,走得通。流程檔用主線版本,裝工具用被測提交自己那份動作;`send` 預設測 `HEAD`,而且要求已經推上去。改了考題檔之後,推送前還會要求簽章,這一步訊息沒寫,但掛鉤會擋下並提示(依專案慣例推斷,沒實跑)。

**無關改動與說明**:`r5-repair.patch` 只動四個檔,沒看到夾帶。筆記與 `action.yml` 註解跟程式行為一致,例外見 F2。角色卡的 be-api-compat、be-authz 兩題:這次沒有對外端點,不適用。

### F1 花費考題只用整數,把金額截成整數的改壞照樣全綠
severity: minor
blocking: 否
引句:「return {3: [], 6: None}.get(n, [n]), n, f"第{n}場的原文"」
依據:把 `governance/eval/route-benchmark/reviewer.py:106` 的加總分別換成 `sum(int(u) for _,u,_ in got.values())` 與 `round(sum(u for _,u,_ in got.values()))`,再跑 `t_every_review_lands_in_its_own_cell`,兩個都是綠(`int-each -> 綠`、`round0 -> 綠`)。

失敗情境:真實的 `total_cost_usd` 是小數。如果有人把加總改成逐場取整,每場不到 1 美元時報表花費會變 0,這支考題不會紅。

建議:假的花費改成帶小數,例如 `n + 0.25`,期望值跟著改。

### F2 考題註解寫這份指紋送過試跑而且過了,審查當下還沒有可查的紀錄
severity: minor
blocking: 否
引句:「# 合併前送過試跑、結果是過的那一份」
依據:file: `scripts/lumos_tests/test_cloud_run.py:939`。派工背景寫的是推上去後、合併前才會送;這個工作目錄沒有 `.lumos/cloud-run/` 的請求紀錄。

失敗情境:指紋現在就跟動作檔一致,考題是綠的。如果合併前忘了送,沒有任何東西會提醒,而註解會讓之後的人以為這份已經驗過。

建議:合併前送完試跑,把請求編號記在這行註解或審查卷證裡。送之前,註解應寫成「要送過才能合」。
