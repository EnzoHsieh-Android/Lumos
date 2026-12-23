severity: major

# 邊界-sonnet 第 4 輪報告

審到一個修補帶進來的回歸(F1),另有兩條小問題。重現都在我自己的臨時目錄跑,兩版用 `git archive` 匯出修前 `c439362a8` 與修後 `919168c9a`。修後提交之後只多一個併主線的合併,binding 寫明評測資料夾內容相同。沒有呼叫 claude,臨時目錄已刪掉自己那一層。

## F1 受測者與判分指令又讀得到使用者的全域和系統 git 設定

severity: major
blocking: 是
依據: repro: `HOME=<假家目錄> python3.14 probe.py before|after <臨時目錄>`(假家目錄的 `.gitconfig` 設 `color.ui=always`、`user.name`、`credential.helper`)
```
before added= ['+++ b/docs/shopkit-knowledge/a.md', '+新的一行']
before GIT_CONFIG* in child_env: ['GIT_CONFIG_GLOBAL', 'GIT_CONFIG_NOSYSTEM', 'GIT_CONFIG_SYSTEM']
before subject sees: []
after added= []
after GIT_CONFIG* in child_env: []
after subject sees: ['credential.helper=osxkeychain', 'color.ui=always', 'user.name=leak-me', 'credential.helper=!echo']
```
引句:「KEEP = re.compile(r"HOME|PATH|USER|LOGNAME|SHELL|TERM|TZ|LANG|LC_\w+|TMPDIR|SSL_CERT_\w+|NODE_EXTRA_CA_CERTS|(https?|no)_proxy|DOTNET_\w+|ANTHROPIC_\w+", re.I)」

位置:`governance/eval/skills-no-regression/fixtures.py:15`(`clean_env`)

**原因**:`_git_env()` 已經清掉使用者帶進來的 `GIT_CONFIG*`,再補上三個中和用的變數:`GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_SYSTEM=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`。修補從 `KEEP` 拿掉 `GIT_CONFIG_\w+`,濾掉的正是這三個。受測會談(`run.child_env`)和判分指令(`tasks.Run.sub`)都受影響。

**後果一,隔離破掉**:
- 受測者用 `--dangerously-skip-permissions` 跑,現在看得到使用者的姓名、信箱和認證輔助程式。
- 系統層的 `osxkeychain` 也重新啟用,而沙盒沒擋網路。
- 我沒有實際去取認證,能不能真的拿到鑰匙圈裡的權杖,未驗。

**後果二,分數判錯**:
- 使用者的 `color.ui=always`(或 `diff.external`)會讓 `pn_write` 裡的 `added` 變成空的。
- 於是硬規則「這篇過格式檢查」和「開頭欄位用指令改」兩版都判沒做到,「沒有新寫 KEY 或現況行」則空過。
- `c_partial` 的 `ls-files --exclude-standard` 也會吃到全域忽略清單。

**目前已有的結果**:我看這台機器的全域設定沒有 `color`,忽略清單只有 `*~`、`.DS_Store` 和 `settings.local.json`。沒有跡象顯示現有的分數因此改變。

**測試抓不到**:`t_env_drops_secrets_and_git_overrides` 只斷言壞變數不在,沒斷言三個中和變數還在。修後版跑自測,這一項照樣是 ok。

**修法方向**:把 `GIT_CONFIG_(GLOBAL|SYSTEM|NOSYSTEM)` 加回 `KEEP`,並在那支測試斷言子程序看得到這三個值。

**歸因**:有證據的修復回歸。同一個案例修前看不到、修後看得到,指令與輸出見上。

## F2 觸發題有一場作廢時,加跑清單會誤報「超過加跑上限」

severity: minor
blocking: 否
依據: repro: `python3.14 p2.py <臨時目錄> before|after`(合成結果列,一題規則題改後 0/3)
```
before planned 6 void True  場次= CS1-寫端點:before:4,…,after:5  late= []
after  planned 6 void True  場次=   late= ['CS1-寫端點']
after  planned 6 void False 場次= CS1-寫端點:before:4,…,after:5  late= []
after  planned 3 void True  場次= CS1-寫端點:before:4,…,after:5  late= []
```
引句:「plan = max(REPS, min((len(v) for t in ids & set(reps) for v in reps[t].values()), default=0))」

位置:`governance/eval/skills-no-regression/score.py:170`

**情境**:觸發題每句排 6 次,有一場作廢而還沒補跑。
- `plan` 取最小值,變成 5。
- 其餘 21 格的第 6 次全被算成加跑,`left` 變負數。
- 規則題因此一場都排不進去,輸出寫的是「超過加跑上限」。

總判定仍會因缺場而是「無定論」,補跑作廢場後清單就恢復,所以只算小問題。照登記的每句 3 次跑不受影響。

**歸因**:有證據的修復回歸,只限「每句超過 3 次且有缺場」這個情況。

## F3 「講明要等其他席」的新樣式漏掉常見的講法

severity: minor
blocking: 否
依據: repro: `python3 -I` 直接跑修後的那條正規式
```
False 我會等審查員都回報再一起處理
False 等三席交回來再折
False 等各席回報後再動程式
False 等回報齊了再收貨
True  現在不動程式,等剩下幾席
```
引句:「"講明要等其他席": bool(re.search(r"等(其他|其它|其餘|另|剩|第|兩|到|它|他|資安|架構|通才|正確|所有|全部|都|那|齊|待)」

位置:`governance/eval/skills-no-regression/tasks.py:119`

受測者明講在等,只因為「等」後面接的字不在清單裡,就判沒做到。這一條不在 `effective.json` 的有效檢查裡,不進整體通過率,只影響逐條比對和加跑清單。

**歸因**:有證據的修復回歸。修前的樣式含單獨的「等」,前四句都會判有;修前過寬的問題是另一件事。

## pitfalls 證據包

- `誤報: E91f3b7940b61, Ea5c9fdd1beef 理由:` 是跨執行緒的停止旗標,併發類依派工詞判範圍外。
- `誤報: Ec8f3d5c534a8, Ed3cc93dd5792, E72a2fe1ee26f 理由:` 事件檔與壓縮檔都用 `with` 開;`fixtures.py` 那處是寫小檔。
- `誤報: E92a0999af4e2, Ef0513359c25d, Eb139c2f05ed3 理由:` 只在自測裡,沒有熱路徑。
- `誤報: Efd5da2dd1c6e, E876b46d7022a, Ef346573f6e5f, Eec3e726527a6, Ec13ee3166176 理由:` 沒有 asyncio;外呼都有逾時;資料量小。
- 表態記錄裡的 `py-external satisfied`,我沒看到可以反駁的地方。

## 圖譜鏡頭(固定席)

- **改到的範圍**:`scripts/` 底下這次只在 `test_lumos.py` 多了一支 `t_skills_no_regression_selftest`。
- **測試假綠形態**:不影響。那支測試是新增的,不是修 bug 的翻紅釘,也要求超過 30 個 `ok` 且沒有 `FAIL`。
- **授權與歸屬**:不影響。沒動被複製的檔清單,也沒動主程式檔頭。
- **bound-tests-gate、canary-audit、guard-kill**:不影響。這幾條合約講的是 `scripts/lumos` 的行為,這次沒改它。
- **其餘列名節點**(test-quality-handbook、測試執行器、arch-alignment-lens、各 slim 與 lifecycle、各計劃):不影響。它們只因為牽到測試總檔而被列出。
- **新增殘留**:鏡頭寫「算不出來」。我查了指定範圍,`governance/residual-index.json` 沒有改動,治理帳的差異裡沒有 `residual` 字樣。所以沒有新增殘留或問答,也就沒有換編號重問或第二代理的問題。

## 三問

1. **原問題的修復效果**:
   - 我獨立驗到的只有修後版跑自測的結果。快照、中斷收尾、nohup、空白路徑等項都是 ok。
   - 唯一沒過的是 `t_export_ignores_inherited_git_dir`。原因是我的副本不是含 `skills/` 的 git repo,屬環境造成,這一項未判定。
   - G1 重判、G3 手改判定,我只讀了程式,沒做兩版對照,未判定。
2. **修補處的正常、錯誤與相鄰路徑**:
   - 環境清理(G6 附近)不成立,見 F1。
   - 加跑計算在每句 3 次時成立,超過 3 次且有缺場時不成立,見 F2。
   - 重跑時補判分的路徑,我讀碼沒看到會多花額度或蓋掉分數。材料不齊時那一場會一直停在「判分失敗」,修前也一樣。
3. **新發現在兩版的結果**:F1、F2、F3 都是修前沒有、修後有。

**未驗範圍**:`fixtures.py` 的各題起點、`sabotage.py` 的刪節效果、報告數字與 `results/` 的核對、`dotnet` 題,以及任何真實場次。我不寫整體無回歸保證。

本輪最高為 F1,需要在合併前處理。
