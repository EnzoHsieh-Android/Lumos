severity: major

## F1 單行超過 400 字會被悄悄截掉,後面的但書不見,也沒有任何提示
severity: major
blocking: 是

引句:「print(f"    {head if not i else ' ' * len(head)}{_so_show(ln, 400)}")」

- **位置**:`scripts/lumos` 的 `_sd_print_block`(約 21811 行起);截斷發生在 `_so_show` → `_scope_show`,它只做 `str(s)[:n]`,不加刪節號。
- **哪個輸入會出錯**:一筆需求原話是一整段、沒換行,共 436 字,最後一句是「但是金卡以外一律不能用」。中文長訊息寫成一行很常見。
- **結果**:
  - 人看到的對照區沒有那句但書,也沒有「沒印」字樣。
  - 重述某一行超過 400 字時同樣被截,但 `g-` 題號是從完整內容算的。人可能對著沒看全的字按「照這樣」,工具就標成人確認過。
  - 記回答時附的「問的是」那一行也只留前 400 字(`_sd_restate_text`)。
- **為什麼算重大**:這跟第 3 輪那條重大是同一種結果,但書沒印,看起來像無條件同意。修補只擋住了「換行寫」,沒擋住「寫在同一行」。修補宣稱整段原樣印、少印的會講,這裡沒做到。
- **測試沒擋到**:新測試只驗超過 40 行時有提示,沒有超長單行的案例。
- **建議**:超長行折成多行印;或至少印出「這行另有 N 字沒印」。

歸因:有證據的原有漏查(修前原話只印第一行前 200 字、重述前 400 字,修後放寬成每行 400,仍然無聲截斷)
依據: repro: python3.14 -B -c 'import runpy,io,contextlib; m=runpy.run_path("scripts/lumos",run_name="x"); b=io.StringIO()
with contextlib.redirect_stdout(b): m["_sd_print_block"]("照建議做。"+"券要能查到使用紀錄。"*42+"但是金卡以外一律不能用","[Q1] ")
o=b.getvalue(); print("含但書","但是金卡以外" in o,"| 有講沒印","沒印" in o)'
```
含但書 False | 有講沒印 False
```

## F2 空的那一項,後面只要還有任何一行,就被當成寫了
severity: minor
blocking: 否

引句:「got[cur] = got.get(cur, False) or bool(_real_chars(m.group(2) if m else ln))」

- **哪個輸入會出錯**:`- 要解決的問題:` 後面空白,下一行是 `- 備註:別的事` 或 `### 補充`。
- **結果**:照樣給 `g-` 題號,不提醒「少了要解決的問題」,規格閘那一句也不會出現。
- **原因**:`cur` 認到一項之後就不再放掉,後面所有行都算它的內容。
- **影響有限**:整節原樣印,人看得到那一項是空的。
- **測試沒擋到**:「整項空的算少了」只測了空項在整節最後的情況。

歸因:有證據的修復回歸(修前兩個案例都回報少了這一項)
依據: repro: python3.14 -B -c 'import runpy; m=runpy.run_path("scripts/lumos",run_name="x"); Q=[{"id":"Q1","text":"x","answer":None,"agree":[]}]
for t in ("- 目標:a\n- 要解決的問題:\n- 備註:別的事\n","- 目標:a\n- 要解決的問題:\n\n### 補充\n"):
    r=m["_sd_restate"]("## 用自己的話重述\n\n"+t,Q); print(r["id"],r["missing"])'
```
g-1352f58c []
g-329a3f5f []
```

## F3 重述節裡的程式碼區塊現在也算數
severity: minor
blocking: 否

引句:「body = [nfc(ln.rstrip()) for a, z in spans for ln in lines[a:z] if ln.strip()]」

- **哪個輸入會出錯**:
  - 整節的兩項只寫在 ``` 區塊裡(例如貼了格式範本還沒填):現在算寫好了,給題號。
  - 兩項寫好了,底下附一個含 `- 目標:範例` 的區塊:現在被說「寫了兩次」,不給題號。
- **原因**:`spans` 的行號區間含區塊內的行,修前用的是只含看得見的行。印出來要含區塊是合理的,但判斷「有沒有寫、寫幾次」不該一起算進去。

歸因:有證據的修復回歸(修前兩個案例的結果正好相反)
依據: repro: python3.14 -B -c 'import runpy; m=runpy.run_path("scripts/lumos",run_name="x"); Q=[{"id":"Q1","text":"x","answer":None,"agree":[]}]
for t in ("```\n- 目標:a\n- 要解決的問題:b\n```\n","- 目標:a\n- 要解決的問題:b\n\n```\n- 目標:範例\n```\n"):
    r=m["_sd_restate"]("## 用自己的話重述\n\n"+t,Q); print(r["id"],r["missing"],r["twice"])'
```
g-9ddf10d3 [] []
None [] ['目標']
```

## F4 開頭依據的認法漏掉全形逗號,句點或連字號會讓整個編號不認
severity: minor
blocking: 否

引句:「lead = re.match(r"(?:[QPS][1-9]\d{0,5}(?![A-Za-z0-9_.\-])[\s、,與和及]*)*", basis)[0]」

- **哪個輸入會出錯**:
  - 「Q3，Q4」(全形逗號,中文很自然)只標 Q3。如果 Q4 是不存在的編號,也不會被指出來。全形分號、斜線也一樣。
  - 「Q3. 使用者講過」和「Q3-Q4」整個不認,標成「AI 說原本就這樣,沒核對」,其實引的是人說的話。
- **影響有限**:依據原文照樣完整印出,錯的只是括號裡的分類。
- **建議**:分隔字元補上全形逗號與分號;句點只在後面接英數字時才當檔名。

歸因:有證據的修復回歸(修前「Q3，Q4」認出兩個,「Q3. 使用者講過」認出 Q3)
依據: repro: python3.14 -B -c 'import runpy; m=runpy.run_path("scripts/lumos",run_name="x"); rep={"quotes":[{"id":"Q3","agree":[]},{"id":"Q4","agree":[]}],"claims":{}}
for b in ("Q3，Q4","Q3. 使用者講過","Q3-Q4"): print(repr(b), m["_sd_basis_label"](b,rep))'
```
'Q3，Q4' [Q3] 人說的
'Q3. 使用者講過' AI 說原本就這樣,沒核對
'Q3-Q4' AI 說原本就這樣,沒核對
```

## 修補本身驗到什麼

- **測試**:重述那組 39 項全過,依據那組 30 項全過。
- **原問題有修到的**:但書換行寫、多行原話、重述後接清單或表格或小標題,都有逐行印出與換題號的行為測試。
- **標頭計數**:「當時沒問的」另外數、舊題有依據時不再說「都是 AI 補的」,有對應測試。
- **舊重述題號**:`g-` 回答仍不進給列決定那位 AI 看的「已經問過」清單,我讀程式確認過。
- **選例還缺的**:超長單行(F1)、空項後面接別的行(F2)、區塊內的行(F3)、全形分隔(F4)。

## 固定席節點

- **[[Systems/bound-tests-gate]]、[[Systems/guard-kill]]**:不影響。修補只動 `spec-origin` 的重述與依據段,沒碰綁定測試閘或殺傷力判定的回傳碼與輸出。
- **[[Systems/lumos-cli-lifecycle]]、[[Systems/lumos-cli-read]]**:不影響。沒碰重注入紀律區塊,也沒碰搜尋過濾。
- **[[Systems/design-loop]]、[[Systems/pitfalls-code-loop]]、[[Systems/loop-convergence-recording]]**:不影響。沒碰處置閘、風險分級或記帳。
- **[[Systems/測試假綠形態]]**:本次是新增行為測試,沒改「還原翻紅要配前置斷言」這條。覆蓋缺口見上面各條。
- **只列名的其餘節點**:這次修補沒碰它們描述的功能,沒有逐篇打開讀。

## 新增殘留那一題

- **沒看到新增殘留**:從 `Lumos/main` 的合併基底到 HEAD,`governance/residual-index.json` 沒有差異,治理帳新增行裡 `residual-ask` 是 0 筆。
- **所以**:沒有換編號、改字重問或第二代理可核對。

## 沒驗的部分

- 沒跑全套測試。
- 沒把新測試套回修前版本確認會紅,修前對照只用探針比函式輸出。
- 主線併進來的改動有沒有跟這次打架,只靠上面兩組子集,沒逐段比對。
- 實驗封存那句與選擇點輸出,只確認修補差異沒動到,沒另外重跑。
- 我自己的暫存資料夾已刪。
