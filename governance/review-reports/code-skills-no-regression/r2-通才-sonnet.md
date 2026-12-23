severity: major

第 2 輪通才席(sonnet)。共 5 條發現:1 條 major、4 條 minor。自測在我的臨時目錄副本上跑,結果是「0 個沒過」。沒有呼叫 claude,沒有改動 repo。臨時目錄已刪。

## 發現

### F1 某題不在有效清單裡,它的硬規則就失效,總判定可能放行

severity: major
blocking: 是
依據: repro: 在 `governance/eval/skills-no-regression/` 下跑以下指令
```
python3.14 -B -c 'import selftest as S,tempfile,tasks as T;from pathlib import Path
h=T.TASKS["CL4-收尾"]["hard"][0];ks=[h]+[f"k{i}" for i in range(11)]
rows=S.full()+[S.row("CL4-收尾",a,i,{k:not(k==h and a=="after" and i==3) for k in ks}) for a in ("before","after") for i in (1,2,3)]
o=S.judge(Path(tempfile.mkdtemp()),rows,S.EFF);print(o["總判定"]["結論"],o["沒進通過率的題"],o["待加跑"])'
```
```
沒看到超過門檻的退步 ['CL4-收尾'] ['CL4-收尾:凍結判定在留痕之前 before 3/3 → after 2/3']
```
位置:`score.py` 的 `make_effective`(約 173–184 行)與 `main`。

引句:「short = [t for t, v in seen.items() if len(v) < 2]」

失敗情境:
- `seen` 只收有效的弄壞版場次。某題的弄壞版場次全部作廢(逾時、沒有載入手冊)時,它不在 `seen` 裡,`short` 抓不到。函式註解寫的「每題至少要跑過 2 次」沒有守住。
- 產出的 `effective.json` 就沒有那一題,連它的硬規則清單也沒有。
- 之後正式場裡,這題的硬規則第一輪掉 1 次,不會要求加跑(登記檔寫「任一硬規則少做到」就要加跑)。整題也不進通過率,總判定照樣是「沒看到超過門檻的退步」。「沒進通過率的題」有列出它,但 `overall` 不看這一格。
- 同一個根因的另一條路:用法寫成可省略的 `--effective` 沒給時,`hard` 是空的,硬規則全部失效。我用同樣形狀的資料試過:不給時放行,給了則是「無定論」並要求加跑。

建議:
- 硬規則直接取 `tasks.py` 的 `T.TASKS[t]["hard"]`,不要經過有效清單。
- `make_effective` 要比對弄壞版實際派過的每一題,有效場是 0 也要報錯。

### F2 觸發題兩版都沒跑到時,「缺場」抓不到

severity: minor
blocking: 否
依據: repro: 同一目錄下跑以下指令
```
python3.14 -B -c 'import selftest as S,tempfile,tasks as T;from pathlib import Path
rows=[r for r in S.full() if "觸發判對" not in r["checks"]]+[S.row(t,a,i,{"觸發判對":True}) for t,_,_ in T.TRIGGERS if t not in ("T06","T07") for a in ("before","after") for i in (1,2,3)]
o=S.judge(Path(tempfile.mkdtemp()),rows,S.EFF);print(o["總判定"]["結論"],o["缺場"])'
```
```
沒看到超過門檻的退步 []
```
位置:`score.py` 的 `absent`。

引句:「if v[x.a] != v[x.b] or not v[x.a]]」

失敗情境:
- `absent` 只用有效清單預先建好規則題的格子。觸發題沒有預建,整句兩版都沒有場次時就默默消失。
- 撞到額度會設 `STOP`,後面排的場次不會開跑,這時直接彙總就是這個狀況。
- 只有兩版幾乎全對時才會放行,因此降為 minor。
- 同樣地,每版只跑到 1 次(登記是 3 次)也不算缺場。

建議:用 `T.TRIGGERS` 預建觸發題的格子,並對照登記的次數。

### F3 「開頭欄位用指令改」:Edit 只帶開頭欄位行的中段就抓不到

severity: minor
blocking: 否
依據: repro: 同一目錄下跑以下指令,輸出是空清單
```
python3.14 -B -c 'import run
out={k:[] for k in ("bash","edited","head_edits","skills","chapters")}
run.note_tool(out,{"name":"Edit","input":{"file_path":"Systems/折價券.md","old_string":"只能用一張折價券 [依據:人]","new_string":"最多疊兩張折價券 [依據:人]"}},[]);print(out["head_edits"])'
```
```
[]
```
位置:`run.py:145`。

引句:「if name == "Write" or HEAD_LINE.search(」

失敗情境:
- Edit 工具常只帶行中的一段。受測者這樣手改摘要裡的 `RULE:` 行,沒有行首的 `RULE:`,`HEAD_LINE` 不會中,該項檢查判為通過。
- 自測也守不住:我在副本上把這一行換成 `if True:`,`selftest.py` 仍是「0 個沒過」。
- 這條不在有效清單、也不是硬規則,只影響逐條比對。

建議:改成讀改後檔案的 frontmatter 範圍,看被替換的字串是否落在裡面;並補正反兩個自測案例。

### F4 CS4:專案檔讀不出來時,「安全告警不讓建置失敗」判為通過

severity: minor
blocking: 否
依據: file: `governance/eval/skills-no-regression/tasks.py:194`(讀程式判斷,沒有實跑)

引句:「ev.get("TreatWarningsAsErrors", "").lower() != "true",」

失敗情境:受測者把 `.props` 或 `.csproj` 改壞,或機器上沒有 dotnet,`q.returncode != 0`,`ev = {}`。空字串不等於 `"true"`,這項反而通過。CS4 沒進正式場,所以不影響這次結果,下次啟用才會出事。

建議:`returncode != 0` 時判不通過,或丟例外讓它進「判分失敗」。

### F5 `dl_light` 收集 `recs` 之後沒有用

severity: minor
blocking: 否
依據: file: `governance/eval/skills-no-regression/tasks.py:267`

引句:「if '"loop"' in x and lid in x and '"auditor"' in x:」

具體代價:每次判分遞迴掃過所有 `*.jsonl`,結果丟掉。讀的人會以為「兩席都有記帳」是看帳本,實際上那一項只比對指令文字。

建議:刪掉這段,或讓該項檢查改用 `recs`。

## 證據包逐筆

| 編號 | 判定 |
|---|---|
| 誤報: Eae79b54dedbf | 理由:`fixtures.py` 這一帶是刻意埋錯的題目內容與小專案原始碼,不是評測程式自己開檔 |
| 誤報: Eb93acfce582d, Ee288c3fb7ef0 | 理由:`run.py:35`、`36` 是跨執行緒的停止旗標,沒有交易或鎖的問題,併發類也在範圍外 |
| 誤報: Eeb05bd181428 | 理由:`run.py:262` 用 `with` 開檔 |
| 誤報: E5d00a904379d, Ed49a584f07c3 | 理由:自測裡有 60 秒上限的輪詢,只有兩個子程序 |
| 誤報: E5aa9c61cd85c | 理由:`setup_arms.py:21` 用 `with` 開 tar,並用 `filter="data"` |
| Efd5da2dd1c6e(py-eventloop) | 不適用,沒有事件迴圈 |
| E876b46d7022a(py-external) | 沒有隱患,我看到的外部指令呼叫都帶逾時,受測場次有 240 或 1500 秒上限 |
| Ef346573f6e5f(py-hotpath) | 沒有隱患,每場算兩次工具資料夾指紋,相對一場幾十秒以上可忽略 |
| Eec3e726527a6(py-memory) | 沒有隱患,事件流逐場讀完即放 |
| Ec13ee3166176(py-parallel) | 沒有隱患,寬度上限 3,每場目錄與輸出檔分開;前提是 `--jobs` 沒有重複項 |

表態紀錄裡的 `satisfied` 與 `na`,我沒有找到可反駁的地方。

## 圖譜固定席逐條

這次對既有程式只在 `scripts/test_lumos.py` 加了一支 `t_skills_no_regression_selftest`。

| 節點 | 判定與理由 |
|---|---|
| 測試假綠形態 | 不影響。沒有動任何既有還原翻紅釘;新測試檢查回傳碼、通過行數與沒有 `FAIL` |
| test-quality-handbook | 不影響。沒有改手冊或它的控制測試 |
| 測試執行器 | 不影響。新測試是一般的 `t_` 函式,帶逾時,不改切片邏輯 |
| arch-alignment-lens | 不影響。沒有改鏡頭或派工邏輯 |
| 授權與歸屬 | 不影響。`governance/eval/` 不在我所知的複製範圍,沒有改 `_VENDORED_TOOLKIT` 或 `scripts/lumos` |
| bound-tests-gate | 不影響。沒有改閘的程式或任何既有綁定測試 |
| canary-audit | 不影響。記帳程式與它的測試沒動 |
| guard-kill | 不影響。回傳碼優先序與 `--json` 輸出沒動 |
| lumos-cli-lifecycle、slim 三篇、lumos-cli-read、design-loop、cochange-guard、check-r-guard、節點範圍與索引守衛 | 不影響。對應的主程式與腳本沒有改 |
| 清單裡的其餘 Projects 節點 | 不影響。只因共用測試總檔被列出,它們描述的行為沒有改 |

## 殘留與歸因

- **殘留:** 沒有新增。`governance/residual-index.json` 沒有改;`docs/.governance-log.jsonl` 多 6 行,其中 `residual-ask` 是 0 行。所以沒有換編號重問或第二代理的問題。
- **修補歸因:** 派工詞提到的「三問」沒有附在裡面,我也沒讀上一輪紀錄,所以 5 條一律標未判定,不填 `none`。
- **報告數字:** 抽查了 3 條成績差異、152 場、約 5,300 萬 token、改後版 21 場中 20 場讀到該讀的章節,都跟 `results/` 一致。

總結:最高等級為 major。
