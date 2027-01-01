severity: major

## 先挑表與清單的錯(逐列、逐項)

**`_CKX_DECL`(平台宣告)**
- `("有","沒碰到",False)` 與 `("有","不是自己加的",False)` 由「放」改「擋」:理由是「合進主線時才會紅」。這只在分支最後會併進預設分支時成立。表與布局只有 develop 和 master,沒有不併回去的維護線或發版線(F1)。
- 「拿掉過/沒碰到、不是自己加的 → 放」、「拿掉過/自己加的、讀不懂 → 擋」、「沒有過」各列:照兩句規則推,我沒看出答案寫錯。
- 「寫壞」各列:答案我同意。但「只改測試檔、而且來歷裡有過宣告」照表應該是擋,`_ckx_cases` 只替 decl、skip、carve 造寫壞版本,decl-tests 從來沒跑到這一格。程式在這格是放(F2)。

**`_CKX_SKIP`(放寬的設定)**:8 列照規則推沒看出錯。修後 skip、carve 兩種模式的常駐布局各 72 個,跟表都是 0 處不同。

**`_CKX_GAPS`**:答案合理。我沒有實跑 `t_choice_ci_history_gaps` 的情形(未判定)。

**輸入清單**
- `_ckx_inputs("keep")` 實跑,自動產生檔頭的 `src/App/G.cs` 看得到,記錄沒有漏掉 cat-file 批次讀法。
- `git ls-tree <ref> -- <路徑>`、`git log -- <路徑>` 這種版本與路徑分開寫的讀法,記錄看不到(讀碼)。這次判定裡它們只用在設定檔和那幾支檔的歷史,沒找到因此漏列、會影響答案的輸入。
- 判定完全不知道合併請求要併到哪一條分支,清單與布局也沒有這個維度。它正是 F1 的成因。

**造布局與認答案**:沒找到把別的結果認成答案、而且會讓漏擋寫成「放」的地方。重用 git 結果那段沒有用「不重用」對跑過(未判定)。

## 上一輪兩條重大

- **裡面一塊改回正式碼(sec-F1)**:收掉了。carve 常駐布局修前 28 處跟表不同(含「該不用卻用」),修後 0 處。
- **寫壞的版本被當成沒宣告(cor-F1)**:收掉了。decl 布局(另一條主線寫壞的那幾種加不寫壞的)50 個,修前 10 處不同,修後 0 處。
- 命令:用測試檔自己的 `_ckx_run(mode, _ckx_picks(mode))`,主程式分別指到 756fa4092 與 faf0ff0ec 的版本。
- 本機推送前不變:讀碼看,`_MAIN_NOW` 是空的時 `_also_mains_keep` 原樣回,未另外實跑。

## 發現

### F1 不併回預設分支的維護線、發版線被擋,給的指令會把未發版內容併進去
severity: major
blocking: 是
file: `scripts/lumos:113483`
引句:「先把預設分支合進這條分支再推:{_choice_ci_merge(name)}」
依據: repro: `lumos choice-ci --diff 0000000000000000000000000000000000000000..<修正分支頂端> --push-remote origin --pushed-ref refs/pull/1/merge`

布局(真的小 git 專案):
1. 某一版設定是 `{}`。
2. 從這裡切出 `release/1.x`。
3. 之後預設分支 `main` 才加上 C# 平台宣告,同時有未發版的檔。
4. 從 `release/1.x` 開修正分支,改一支 `.cs`,對它開合併請求。

另一組是 git-flow:預設分支 `develop`,發版線 `master`,hotfix 併回 `master`。

```
修前(756fa4092):
  main + release/1.x 合併請求          rc 0 ✓ 沒有要擋的
  develop + master  合併請求/推 master  rc 0 ✓ 沒有要擋的
修後(faf0ff0ec):
  rc 1 C# 的測試平台宣告是預設分支 origin/develop 在這條分支分出去之後才加的,這條分支還沒有,改到的程式沒有查:
  → 先把預設分支合進這條分支再推:git fetch origin && git merge origin/develop
  (推 master 同樣 rc 1;release/1.x 那組印 git merge origin/main)
```

- **壞在哪**:`_choice_ci_told` 對「預設分支有、這條沒有」一律給 late。這種分支本來就不會併進預設分支,「合進主線才會紅」的前提不存在。
- **出路**:照印出來的指令做,會把下一版整批併進維護線或 `master`。可行的另一條路是只在那條分支上補平台宣告。我實跑補上宣告後,改走一般逐行檢查(「1 行沒有有效處置」),但訊息完全沒提這條路。
- **範圍**:只要 Lumos 的宣告是在維護線切出之後才加的,那條線上每個改到這類程式的合併請求都會中。這種專案照 Lumos 的認法只有一條主線(`release/1.x` 不算),計劃寫的「只有一條主線 0 次誤擋」沒涵蓋它。
- **歸因**:這次修補造成。
- **跟裁定的關係**:「還沒跟上改成擋」是代裁過的,但計劃沒寫到這個後果。

### F2 預設分支設定寫壞時,拿掉宣告、只改測試檔的分支被放過
severity: major
blocking: 是
file: `scripts/lumos:118882`
引句:「soft = [x for x in miss if told.get(x, ("gone",))[0] != "gone"]」
依據: repro: `_ckx_run("decl-tests", [{"base":1,"flips":1,"main":None,"from":"base","join":"","how":"pr","tip":0,"bad":("dev",1),"kind":"json"}])`

```
事實列 ('寫壞', '沒碰到', True),表上的答案:擋
修前 756fa4092: [('擋', "擋·沒講:['讀不懂', 'origin/develop']")]   ← 有擋,只是訊息沒講原因
修後 faf0ff0ec: [('擋', '放')]
```

- **走到哪**:`_choice_ci_told` 在預設分支現在那一版讀不懂時,對所有語言都給 `now-bad`,不再看這條分支的來歷裡有沒有過宣告(`scripts/lumos:113472`)。
- **壞在哪**:`waiting` 把 `now-bad` 當成「分支自己沒拿掉東西」。改到的只有測試檔時,它就把這個語言拿掉,結果印「沒有宣告 C# 測試平台 ✓ 沒有要擋的」。
- **違反什麼**:表的說明寫「來歷裡有過宣告的照上面那張(拿掉就是拿掉)」,behavior-cases 的 G4 也列「拿掉宣告照舊擋」。
- **歸因**:這次修補造成。
- **為何窮舉沒抓到**:decl-tests 沒有寫壞的變體(`scripts/lumos_tests/test_choice_layouts.py:136`)。
- **相鄰情形**:另一條主線往回都讀不懂時(`line-bad`)走同一段。讀碼推得修前也放,沒實跑(未判定)。

### F3 查自動產生檔頭的歷史時,git 失敗被當成沒有歷史
severity: minor
blocking: 否
file: `scripts/lumos:111257`
引句:「*(f"^{b}" for b in bases), "--", *(f":(literal){r}" for r in rels)) or []), x]」
依據: repro: 直接叫 `_choice_generated_known`,另一條主線拿掉檔頭又加回來;第二次把 `_choice_ci_git` 的 log 換成回 None

```
git log 正常: set()            ← 收回過,照查
git log 失敗: {'src/G.cs'}     ← 當成自動產生,免查
```

- **壞在哪**:`seen` 用 `or []` 吞掉失敗。這和 `_also_mains_keep` 說明寫的「任一版 git 讀不到 → 整批不用」相反,`_choice_ci_seen_mains` 同類失敗是擋。
- **歸因**:這次修補新寫的路徑。修前不查這段歷史(讀碼),所以結果沒有比修前鬆。

## 固定席筆記與證據包

- **pitfalls-code-loop、bound-tests-gate、guard-kill、測試假綠形態、lumos-cli-read、lumos-cli-lifecycle**:修補只動選擇點雲端判定的幾支函式、兩支考題檔和三篇筆記。合約測試閘、`guard kill` 離開碼與 JSON、`search` 濾網、re-inject 區段都沒碰,判不影響。
- **測試執行器、專案檢查總表**:沒改執行器、流程檔或健檢,不影響。考題改名(`every_layout` 拆成數支),規格閘筆記的 `[test:]` 已跟著換。
- **超出上限只列名的那批節點**:修補沒動它們牽的行為,不影響。
- **新增殘留**:沒有新增。差異裡沒有新的殘留索引或問答列,`_CKX_*` 是考題自己的輸入清單。
- **證據包**:`items` 0 筆,沒有要逐條答的。secret-scan 是 partial,有 1 支太大或讀不到的檔沒看。

實驗只放在指定的臨時目錄,做完已刪;repo 沒有改動。沒跑整套測試,也沒用 `-k`。

最高等級:major(F1、F2)
