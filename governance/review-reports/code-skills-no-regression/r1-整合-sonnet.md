severity: major

審查範圍是 `871231f4a..15d689b8b`。我在自己的臨時 clone 演練了匯出兩版、`--pin` 跑 132 場、撞額度後重跑和彙總,其中啟動模型那一步換成寫假事件的函式,沒有起任何子模型。

**對得上的部分**:
- 匯出的 before、after、broken 三版指紋都與 `results/pins.json` 相同。
- `setup_arms.py` 把改後提交換成 `05a34df3e` 或目前分支頭也跑得完。
- 28 條有效檢查、16 條硬規則、98 條檢查、89.1% 對 94.5%、30/33 都與結果 JSON 相符。
- 用較嚴的比法重算原始事件流,改後版「21 場有 20 場讀了該讀的章」仍成立。

## F1 中斷主程式收不掉受測子程序
severity: major
blocking: 是
位置:`governance/eval/skills-no-regression/run.py:154-167`
引句:「自成一組跑;逾時或中斷時整組收掉,免得受測者開的子程序留著」
依據: repro: 照 `main()` 的寫法用執行緒池跑 `run_group(['sh','-c','…exec sleep 25'], 60)`,先對主程式群組送 SIGINT,4 秒後再送 SIGTERM
```
SIGINT 後 4 秒:主程式還在= True 子程序還在= True
再送 SIGTERM 後:主程式 rc= -15 子程序還在= True
```
- `start_new_session=True` 讓子程序離開終端的程序群組,Ctrl-C 的 SIGINT 到不了它。
- KeyboardInterrupt 只進主執行緒,工作執行緒裡的 `finally` 不會因此觸發。主程式會卡著等,規則題最長 25 分鐘。
- 主程式被 SIGTERM 或 SIGKILL 收掉時,子程序留下來。逾時是由父程序執行的,所以它此後沒有時間上限。
- 實跑時留下的會是帶 `--dangerously-skip-permissions` 的模型會談,繼續吃額度。

「中斷時整組收掉」這個宣稱不成立。

## F2 照「下次怎麼重跑」三步走,硬規則整條掉光也看不出退步
severity: major
blocking: 是
位置:`report.md:107-115`、`score.py` 的 `bucket` 與 `rules`
引句:「--jobs "$(paste -sd, jobs-round1.txt)"」
依據: repro: 合成結果,一條硬規則改前 3/3、改後 0/3,另外 10 題全過,跑 `score.py`
```
硬規則退步: [] 待加跑: ['CL4-收尾:推完等雲端檢查 before 3/3 → after 0/3'] 照規則做: {'a': 1.0, 'b': 0.909, '差': -0.091, '區間': [-0.091, -0.091], '判定': '沒看到超過門檻的退步'}
```
- 三步裡只有第一輪(每版 3 次),沒有登記檔規定的「加跑到 5 次」,repo 裡也沒有第二輪的場次清單。
- `bucket` 不到 5 次一律歸「待加跑」,所以接手者看到的是「硬規則退步: []」加上「沒看到超過門檻的退步」。
- `score.py` 不算登記檔第 6 項的總結論。
- Opus 小組的指令(`--model`、另一個 batch)也沒寫。

## F3 撞額度後照同一道指令重跑,作廢場永遠不補
severity: major
blocking: 是
位置:`run.py:181-186`,對 `registration.md:20`
引句:「if out.exists() or STOP.is_set():」
依據: repro: 第一次讓回應是「usage limit reached」且 `is_error`,停下後清掉 STOP(等同重開程序),同一批、同一份 jobs 再跑
```
撞額度第一次寫出 3
重跑後 json 數 132 仍標額度作廢、沒被重跑: ['T01__before__sonnet__1', 'T01__after__sonnet__1', 'T04__after__sonnet__1']
```
- 登記檔寫「作廢後同題同版補跑,作廢場照列」,停止條件是「撞到額度就停下等」。
- 作廢場的結果 JSON 已經寫出,重跑時直接跳過,也沒有任何提示。
- `score.py` 濾掉作廢場後用較少的場數照樣下判定。
- 要補跑得自己改 `rep` 編號,文件沒寫。
- 這次正式場作廢 0,已公布的結果不受影響。

## F4 「讀到的章」會把沒讀的手冊記成讀了
severity: minor
blocking: 否
位置:`run.py:72-76`
引句:「return bool(hit) and (c.split("/")[0] in txt or ".claude/skills" in txt)」
依據: repro: 只給一道 `cat .claude/skills/lumos-code-loop/SKILL.md`,餵 `chapter_named`
```
讀章: ['lumos-code-loop/SKILL.md', 'csharp-idioms/SKILL.md', 'lumos-design-loop/SKILL.md', 'lumos-project-notes/SKILL.md']
```
- 指令裡只要出現 `.claude/skills`,四份手冊的同名檔全部算讀過。
- `CL1-凍結__after__sonnet__1` 在 `runs.jsonl` 記了 `csharp-idioms/SKILL.md` 等檔,原始事件流裡沒有任何指令提到那個資料夾的那支檔。
- 規則題「讀幾章」公布值是 1.9 → 3.6。改成要求同一次呼叫點到該資料夾(仍偏寬)重算是 1.1 → 2.7。
- 這影響 `report.md` 成本表和 `runs.jsonl`,不影響判定。
- 同一個清單也用在「沒有載入手冊」的作廢條件,誤記會讓那道條件更容易放行。

## F5 換模型重跑時彙總靜默變空
severity: minor
blocking: 否
位置:`score.py:136-145`
引句:「rows = [r for r in rows if not r["invalid"] and r["model"] == x.model and r["arm"] in (x.a, x.b)]」
依據: repro: 把 132 場的 `model` 改成別的名字,照步驟 3 跑(不帶 `--model`)
```
{"作廢": [], "檢查": [], "硬規則退步": [], "硬規則邊界": [], "單條疑似退步": [], "單條邊界": [], "待加跑": [], "成本": {}}
```
一場都沒吃到也正常結束,各個「退步」清單都是空的。步驟 2、3 都沒提 `--model`。

## F6 弄壞版與 `effective.json` 沒有可照做的步驟
severity: minor
blocking: 否
位置:`report.md:114`
引句:「換了要考的規則,要先重跑弄壞版、更新」
依據: file: `governance/eval/skills-no-regression/score.py:136`
- 弄壞版的場次清單、指令都沒寫。
- 整套程式只有讀 `effective.json` 的地方,沒有產生它的腳本,接手者得照登記檔的定義手算。
- 給了 `--effective` 之後,不在清單裡的新題會被整題排除在通過率外,沒有提示。

## F7 沙盒擋的是寫死的兩個家目錄路徑
severity: minor
blocking: 否
位置:`run.py:43`
引句:「denied = [home / "harness", home / "orca"」
依據: file: `governance/eval/skills-no-regression/registration.md:19`
- 登記檔說會擋掉「主工作區」,實際只擋 `~/harness` 和 `~/orca`。換機器或把 repo 放在別處重跑時,受測者讀得到 repo 裡兩版手冊、題庫和判分程式。
- 以前幾次重跑留在 `/private/tmp` 的 `skillreg-*` 也沒擋。
- 這是讀程式得出的,沒有實跑受測者。

## 證據包逐筆
- 誤報: E2aaf32c4ca62 理由:`fixtures.py:81` 的 `open` 在寫進受測小專案的字串裡,是故意埋的題材。
- 誤報: E15cd0d17f5c5 理由:`threading.Event` 只當停止旗標,併發類在本 repo 範圍外。
- 誤報: Eb0ad36bd16e2, E5aa9c61cd85c 理由:兩處都用 `with`,離開區塊即關閉。
- **E876b46d7022a(外呼)**:各 `subprocess` 呼叫有帶逾時,但逾時靠父程序執行,中斷路徑的缺口見 F1。表態「satisfied」只在父程序活著時成立。
- **Ec13ee3166176(並行上限)**:`min(a.j, 3)` 有上限,同意表態。
- **Efd5da2dd1c6e、Ef346573f6e5f、Eec3e726527a6**:沒有事件迴圈、沒有熱路徑、資料量小,同意「不適用」。

## 圖譜
派工沒有釘到帶硬合約的節點。新增的兩篇筆記與程式大致一致,結果筆記記 `pending` 與「無定論」相符。

最高等級為 major,共三條(F1–F3),其餘四條 minor。我的臨時目錄已刪除。
