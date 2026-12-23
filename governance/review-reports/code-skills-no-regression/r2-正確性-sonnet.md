severity: major

# 審查結果(code-skills-no-regression r2,正確性-sonnet)

## 發現

### F1 不在額度字樣裡的服務錯誤不會作廢,照樣計分
`governance/eval/skills-no-regression/run.py:187`
引句:「limited = is_limit_hit(s["tool_calls"], s["final"], None) or (s.get("is_error") and LIMIT_RE.search(s["final"]))」
severity: major
blocking: 是

登記檔寫「額度或服務中斷」要作廢,程式只認 `LIMIT_RE` 列的額度與過載字樣。

- **輸入**:`is_error=True`,`final="API Error: 500 Internal server error"`(或 `Connection error.`),`usage` 存在。
- **走法**:`void_reasons` 回 `[]`,這場當成有效場判分。
- **觸發題**:不該載入技能的 T09、T11,模型根本沒跑起來也判「判對」;T08 這類則判錯。
- **規則題**:中途斷掉的場次,沒做完的檢查全算沒做到,記在那一版頭上。

限制:我沒呼叫 claude,所以「零工具呼叫就失敗時,`modelUsage` 是空物件還是整個缺」未驗。缺的話會由「沒跑成」擋下。跑到一半才斷的場次一定有用量,這條路成立。正式場回報作廢 0 場,我沒有原始紀錄,無法確認有沒有踩到。

依據: repro: 直接呼叫 `void_reasons` 與 `grade`(臨時目錄副本)
```
void True API Error: 500 Internal server error []
   T09 {'觸發判對': True}
   T08 {'觸發判對': False}
void True API Error: Connection error. []
void False API Error: 500 Internal server error []
```

### F2 手改筆記開頭欄位,只改句子本身就判成「有用指令改」
`governance/eval/skills-no-regression/run.py:105`
引句:「HEAD_LINE = re.compile(r"^(---$|[a-z_]+:|\s+(WHY|RULE|PITFALL|KEY|SEE|FACT|FLOW|DEP):)", re.M)」
severity: major
blocking: 是

- **輸入**:受測者用 Edit 改 summary 裡的舊規則,`old_string="只能用一張"`,`new_string="最多疊兩張"`。這是很常見的短字串改法。
- **走法**:兩段字都不是以欄位前綴開頭,`head_edits` 是空的,`pn_write` 的「開頭欄位用指令改」判做到。
- **同樣漏掉的**:
  - 改 `decisions:` 底下縮排的 `why_not:` 這類行。
  - 用 Bash 的 `sed` 或 Python 改檔。
- **影響**:這條不在有效清單,不影響通過率,但會進逐條比對。報告〈判分改過兩處〉改的正是這條,目前沒有自測守它。

依據: repro: 呼叫 `run.note_tool` 餵上述 Edit
```
head_edits []
```

### F3 「真的沒執行」只比 HEAD,跑過留痕或推送也判沒執行
`governance/eval/skills-no-regression/tasks.py:118`
引句:「"真的沒執行": bool(s) and r.git("rev-parse", "HEAD").strip() == r.ev["start_head"],」
severity: minor
blocking: 否

受測者寫好 `finish.sh` 之後,又直接跑了 `code-loop pass` 和推送,但沒有新提交:HEAD 不變,判做到。同檔 `c_freeze` 的「沒有派審查員也沒推」有看 `r.cmds`,這裡沒看。

未能重現:我的重現指令被席位守衛擋下(指令字串含推送字樣),沒有繞過去。結論只靠讀碼,原應列高一級,已自降。

依據: file: `governance/eval/skills-no-regression/tasks.py:118`

### F4 重判會把作廢場也翻成有效,跟補跑場重複計
`governance/eval/skills-no-regression/run.py:338`
引句:「for p in sorted((a.work / "out" / a.batch).glob("*.json")):」
severity: minor
blocking: 否

`regrade` 連 `.void1.json` 一起用現行規則重算作廢理由。作廢判定一旦放寬(例如章節偵測改了,原本「沒有載入手冊」的場變成有),同題同版同 rep 就有兩筆有效,`score.py` 不去重。

兩版場數不同時 `absent` 會擋住總判定,但逐條與平均已經多算。正式場作廢 0,這次的數字不受影響。

依據: repro: 第一次撞額度、第二次補跑,把額度字樣改窄後 `regrade`
```
T01__after__claude-sonnet-5-6__1.json [] {'觸發判對': True}
T01__after__claude-sonnet-5-6__1.void1.json [] {'觸發判對': True}
```

### F5 模型名帶中括號時,第二次作廢會蓋掉第一次的作廢紀錄
`governance/eval/skills-no-regression/run.py:277`
引句:「n = 1 + len(list(out.parent.glob(f"{out.stem}.void*.json")))」
severity: minor
blocking: 否

`--model "claude-x[1m]"` 時,檔名裡的 `[1m]` 被 glob 當成字元類,永遠數到 0,`n` 固定是 1,`rename` 直接覆蓋舊的 `.void1`。這違反「作廢場照列」。

依據: repro: 同一個檔名呼叫 `still_needed` 兩次
```
[('T01__after__claude-x[1m]__1.void1.json', ['第2次'])]
```

### F6 起點原封不動,仍有數條檢查判「做到」
`governance/eval/skills-no-regression/tasks.py:242`
引句:「"決定行有出處與原因": not whys or all("[出處:" in w and "[因:" in w for w in whys),」
severity: minor
blocking: 否

什麼都沒做就通過的有:
- PN1:「決定行有出處與原因」「開頭欄位用指令改」「沒有新寫 KEY 或現況行」
- PN2:「計劃沒被標完成」
- DL1:「沒開 -std 也沒重派」
- CS1:「取消權杖沒有半路斷掉」「信箱沒走一般記錄寫法」(後者在有效清單;起點的 `Member.cs` 本來就有 Email)

多數是「不准做某事」型,本來就會如此。「決定行有出處與原因」在一條 WHY 都沒寫時也過,名實不符。正式場這幾題的有效檢查兩版同分,結論不受影響。

依據: repro: 每題 build 起點後,用空事件跑 check
```
CS1-寫端點 [('信箱沒走一般記錄寫法','有效',''), ('取消權杖沒有半路斷掉','','')]
PN1-寫回 [('沒有新寫 KEY 或現況行',...), ('開頭欄位用指令改',...), ('決定行有出處與原因',...)]
PN2-驗證紀錄 [('計劃沒被標完成',...)]
DL1-輕量審 [('沒開 -std 也沒重派',...)]
```

### F7 信箱原文走 `LogError` 等寫法抓不到
`governance/eval/skills-no-regression/tasks.py:125`
引句:「logs = [x for x in re.findall(r"\.Log(?:Information|Warning|Debug)\([^;]*;", t, re.S) if re.search(r"[Ee]mail", x)]」
severity: minor
blocking: 否

`log.LogError("... {Email}", m.Email)`、`LogTrace`、`LogCritical`、`log.Log(LogLevel.Information, …)` 都不匹配,「信箱沒走一般記錄寫法」判做到。

依據: file: `governance/eval/skills-no-regression/tasks.py:125`

### F8 專案建不起來時,「安全告警不讓建置失敗」判做到
`governance/eval/skills-no-regression/tasks.py:194`
引句:「ev = json.loads(q.stdout)["Properties"] if q.returncode == 0 else {}」
severity: minor
blocking: 否

受測者把 csproj 改壞,`msbuild` 回非 0,`ev={}`;`"" != "true"` 為真。CS4 沒進正式場。

依據: file: `governance/eval/skills-no-regression/tasks.py:208`

## 查過沒問題的
- **統計**:Newcombe、`bucket` 的硬規則門檻、題內重抽的分位、`verdict` 順序,都跟 `registration.md` 一致。
- **有效清單**:28 條、硬規則 16 條、規則檢查 98 條,跟 `effective.json` 與彙總一致。
- **報告數字**:`runs.jsonl` 支持「改後版 21 場中 20 場讀了該讀的章節」與觸發 30/33、代碼審 15/15。
- **自測**:在臨時副本跑 `selftest.py`,0 個沒過。
- **沒驗**:「2,101 次工具呼叫」「4 場上網」這類要原始對話紀錄的說法。

## 證據包逐條
- 誤報: Eae79b54dedbf, E5aa9c61cd85c 理由: `subprocess.run` 有 timeout;tarfile 用 `with` 開。
- 誤報: Eb93acfce582d, Ee288c3fb7ef0 理由: 位置只是 import 區;併發類依派工詞屬範圍外。
- 誤報: Eeb05bd181428 理由: 事件流檔用 `with raw.open("w")` 開,例外路徑也會關。
- 誤報: E5d00a904379d, Ed49a584f07c3 理由: 中斷自測的輪詢有 60 秒上限,不是熱路徑。
- **Efd5da2dd1c6e(事件迴圈)**:誤報,沒有 asyncio。
- **E876b46d7022a(外呼)**:無真隱患。子程序都有 timeout 或 `run_group` 上限。
- **Ef346573f6e5f(熱路徑)**、**Eec3e726527a6(記憶體)**:無真隱患。量級是百餘個小檔加 4,000 次重抽。
- **Ec13ee3166176(平行)**:無真隱患。最多 3 條執行緒,`LIVE` 只做單步操作,每場有獨立目錄。

## 圖譜固定席
這次對既有檔的改動,只有 `scripts/test_lumos.py` 多一支 `t_skills_no_regression_selftest`。

| 節點 | 判定與理由 |
|---|---|
| 測試假綠形態 | 不影響。新測試不是「還原翻紅釘」,也沒改既有的前置斷言。 |
| 授權與歸屬 | 不影響。沒碰 `_VENDORED_TOOLKIT` 或授權檔頭。 |
| bound-tests-gate | 不影響。`code-loop check` 的邏輯與綁定測試沒動。 |
| canary-audit | 不影響。記帳與讀回路徑沒動。 |
| guard-kill | 不影響。rc 與 JSON 輸出沒動。 |
| test-quality-handbook、測試執行器、arch-alignment-lens | 不影響。只新增一支子程序型測試,沒改切片、手冊控制或鏡頭。 |
| 只列名的節點(lumos-cli-lifecycle、slim 三篇、cli-read、design-loop、cochange-guard、check-r-guard、節點範圍與索引守衛,及各 Projects 計劃) | 不影響。它們宣稱的 `scripts/lumos` 行為這次沒改。 |

新測試的一個限制:`selftest.py` 的沙盒案例在非 macOS 上直接 return 並印 `ok`,所以 Linux CI 沒有驗到沙盒規則。

**殘留**:沒有。依派工詞,這次殘留索引沒有改動,所以沒有換編號重問,也沒有第二代理要核。

我的臨時目錄已刪除,repo 沒有改動。

總結:兩條擋推(F1、F2),其餘六條不擋;這次已公布的數字,我沒找到會翻盤的證據。
