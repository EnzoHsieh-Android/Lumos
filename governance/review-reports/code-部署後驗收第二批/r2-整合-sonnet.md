severity: minor

## Findings

1. 「還要等 0 秒」的修法只補了一處，同類寫法漏了一處
severity: minor
blocking: 否
引句:「往下取會印出「還要等 0 秒」、讓代理太早重跑」
file: `scripts/lumos:48563`
歸因:有證據的原有漏查(修補沒造成,但這次修的正是同一類問題,卻只修了 `_dv_wait_left`)
1. 輸入:有觀測項的目標,`finish` 在離「觀察秒數」不到 0.001 秒時跑(`observe_seconds` 60、已過 59.9995 秒)。
2. 走到 `cmd_deploy_verify` 的 `age < observe` 分支,印 `int(observe - age + 0.999)`。0.0005 加 0.999 小於 1,取整數得 0,畫面是「還要等 0 秒再跑 finish」。這跟 `_dv_wait_left` 的 docstring 說要避免的症狀一樣。
3. 兩版查證:我把 `now` 換成固定時鐘,用真的 `cmd_deploy_verify("finish", …)` 重現。
   - 修前 8a7e496:`finish` 印「還要等 0 秒」(rc 3);`_dv_wait_left(240, 239.9995)` 也是 0。
   - 修後 b520d6d:`finish` 仍印「還要等 0 秒」(rc 3);`_dv_wait_left` 已改回 1。
   - 對照:已過 59.0 秒時印「還要等 1 秒」,正常。
4. 影響:代理照字面立刻重跑,多一輪結束碼 3。機率很小,不會誤判通過或沒過。
5. 修法:把這處也改成 `math.ceil(observe - age)`,或直接呼叫 `_dv_wait_left`。

## manifest 判定(2 條)
- `scripts/lumos:48138`(`open(` 資源類):誤報。對應的是 `urllib` 的 `.open(req, …)`,外面有 `with … as resp:`。`HTTPError` 路徑有 `e.close()`,其他例外也沒有留下 handle。
- `scripts/lumos:48156`(`threading.` 併發類):誤報。這個 repo 併發類題目算範圍外。我另外確認:背景執行緒只對 `box` 做一次 `append`,主執行緒在 `join` 之後才讀,沒有共享可變狀態。被放棄的執行緒還握著連線,筆記已把它列為代價。

## 圖譜鏡頭
- `Systems/部署後驗收`(家):摘要與正文我逐句對過程式碼。
  - 兩段、寬限、24 小時對照、az 失敗只影響單項、共用 `spawn` 與 `_dv_http_get`、整串比對網址,都跟程式一致。
  - 其中「前四樣是佇列路線」的說法略顯怪,但沒有寫錯。
  - 摘要的 `[test:]` 方法名我全部查過,都存在。
  - 該節點的兩條 FACT(子代理事件、`systemMessage`)講的是鉤子事件,這份 diff 沒碰,不受影響。
- `bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`design-loop`(★INVARIANT★ 節點):diff 沒改這些機制,不影響。
  - 我變異了一次 `isascii`:`t_deploy_observe_checklist_malformed` 的 (83)(84) 兩條翻紅(93 過 2 敗),守衛有效。
  - `-k deploy_observe` 在修後版本 209 過 0 敗。
- `pitfalls-code-loop`(★RISK★):diff 只加了新函式,沒動風險分級的規則,不影響。
- 只列名的其他節點:這份 diff 都不碰,不影響。
- 「這次新增的殘留」:`git diff 44174e3..b520d6d --stat -- governance/residual-index.json` 輸出為空,這條分支沒改殘留索引。所以沒有殘留的問答被換編號或改字重問,也沒有第二個代理的問題。

## 三問
- ① 原問題的修復效果,行為證據如下。
  - 長 s、無點 i 的網址:修後 `ſ` 與 `prometheuſ` 都被擋,拿掉 `isascii` 後 (83)(84) 翻紅。
  - 離期限不到 1 秒:`_dv_wait_left(240, 239.9995)` 修前 0、修後 1。
  - 底層連線逾時:我用一個只接連線、不回應的本機 socket 實測,總時限 0.5、1、2 秒都回「逾時(超過 N 秒還沒送完)」;連線被拒則照類別名回 `URLError:…Connection refused`。
  - 這些都只在修後版本跑;`_dv_http_get` 在修前版本不存在,所以修前不適用。
- ② 修補處的相鄰路徑:
  - `_dv_mgmt_get` 的 404、非 200、逾時、過大、壞 JSON 都翻成原本的三種說法。
  - 合法大小寫混寫的網址仍收,`\n` 結尾與 `//` 仍擋。
  - 唯一漏掉的相鄰路徑就是上面的 finding 1。
- ③ finding 1 的同一案例,修前、修後都是「還要等 0 秒」,見上。

## 知識同步
- ① 全 repo grep(scripts/、skills/、docs/、README 類、安裝腳本)後,守檔筆記、技能速查、`HELP_WHEN`、`--help` 描述、鉤子三句都已同步。
  - 第一批計劃裡還留著只提佇列的舊說法(`Projects/部署後驗收_計劃.md` 第 34、86、87、181 行)。第二批計劃範圍 9 明寫第一批只改兩處並加開頭一行,現況符合,不算漏改。
- ② 守檔筆記沒有寫錯的句子。唯一的缺口是筆記沒提 `isascii` 這道前置檢查,屬措辭層級,我不標。
- ③ 教人怎麼做的句子,照做救得回:
  - `az login`、`az extension add --name application-insights`、打一筆真實請求再重跑 `finish`、用 `sum()` 包查詢、`$window` 與觀察秒數建議,都接得上。
  - 「驗不了:時間不夠」沒說下一步(重跑 `finish`),這只在筆記裡有寫。語氣層級,我不標。
- ④ 第一批既有測試與鉤子文字:沒有還在描述舊行為的。S12 的反向斷言也確認舊句已消失。

總結:最高等級 minor
