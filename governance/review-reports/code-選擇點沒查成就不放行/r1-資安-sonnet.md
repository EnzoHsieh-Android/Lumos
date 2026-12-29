severity: minor

### F1 被推版本設定裡的平台名與 root 沒消毒就印到推送終端
severity: minor
blocking: 否
file: `scripts/lumos:8730`
引句:「load_platforms(Path(rr), cfg=cfg)」
依據: `repro:` 臨時 repo 提交一份 `.lumos/config.json`,平台 `root` 寫成含換行與 ESC 的字串,刪掉工作目錄那份,再把主程式當模組載入呼叫 `_choice_declared_at(R, sha)`,stderr 如下
```
"⚠ 平台 'a' 的 root 不存在: <臨時repo>/x\n[spec-gate 推送前] 選擇點:全部查過 \x1b[2K(該平台 discover 將掃不到測試)\n"
回傳值: ({'kotlin'}, 'ok', '')
```
- **誰**:分支或 repo 的作者。
- **入口**:提交進被推版本(或主線那一版)的 `.lumos/config.json`。新加的 `_choice_declared_at` 與 `_choice_platforms_at` 會把它餵給 `load_platforms`。
- **送什麼**:平台名或 `root` 帶換行、ESC 控制序列。
- **拿到什麼**:推送輸出裡能偽造出一行看似工具自己講的「選擇點:全部查過」,或塞一段給看輸出的 AI 的指示,也能清掉終端上的行。
- **範圍**:判定結果不受影響。`load_platforms` 這句警告是既有的,這次新增的是由被推版本與主線版本餵進來。同一條路上 `_platform_cfg_problem` 的原因字串在各呼叫端都有過 `_kill_esc`,只有這句沒有。

### F2 指到 repo 外的目錄連結會被整棵走進去讀,帳上也沒記
severity: minor
blocking: 否
file: `scripts/lumos:113137`
引句:「got = set().union(*(_test_methods_in(x, prof) for x in _walk_test_files(full, prof)))」
依據: `repro:` 臨時 repo 的 `test/ext` 是一條指到 repo 外資料夾的符號連結,比對新舊兩種找測試的方式
```
new: {'kotlin-junit': {'victimOnlyTest'}} outside= ['test/ext']
old walk: set()
```
- **誰**:分支作者。
- **入口**:被推版本裡提交的一條目錄符號連結,放在測試平台根底下,加上計劃條款裡一個找不到的測試名(讓流程走到 `read_outside`)。
- **送什麼**:連結目標寫成 repo 外的大範圍路徑,例如家目錄或 `/`。
- **拿到什麼**:使用者推送時,掛鉤會讀遍那棵樹裡副檔名符合的檔。舊的走檔用 `os.walk`,不跟進目錄連結,所以這是新開的讀取面。
  - `read_outside` 不看 `self.deadline`,也沒有單檔大小上限(只有單一檔案連結那條路有)。
  - 讀到的內容不會印出來,只拿來比測試名,所以沒有內容外洩。
- **外面的測試照樣算守的測試**:讀到的方法名會併進 `found`。
- **帳沒記**:規格 `選擇點沒查成就不放行_計劃`〈讀被推的那一版〉寫「讀工作目錄:印一行、記進帳」。`fields()` 寫進帳的欄位沒有 `outside`,事後查不出這次判定用了 repo 外的測試。

### 三類逐一看過
**①提示注入**
- 檔名、計劃名、條款寫的測試名、放行理由在新加的輸出點都有過 `_kill_esc` 或 `_out_clean`,換行屬控制字元,會被跳脫。例外只有 F1。
- 寫進帳的 `choice_files` 用 `|` 分欄,檔名裡的 `|` 沒跳脫。我只搜到寫入端,沒看到解析它的程式,不另列。

**②讀寫與執行越界**
- 只有 F2 這一處。
- 掛鉤新增的 `--choice-only` 呼叫參數都有引號;`--push-old $_rsha` 沒引號,但值是 git 給的提交編號。
- `git grep` 的測試名都用 `-e` 帶,不會被當成選項。
- 子模組是到本機子模組版本庫、照樹裡記的提交讀,路徑來自 git 樹。
- 沒看到新增的密鑰或信箱。

**③非刻意就能繞過**
沒找到可報的。看過的情形:
- 標籤推送、新分支首推、淺複製、合併提交的起點。
- 大寫副檔名、檔名含引號或控制字元:會擋。
- 舊版 `lumos` 配新掛鉤:`hook-api` 升到 3,握手擋下。
- 設定沒提交或讀不懂:會擋。
- 規格閘提早結束或沒有圖譜:改走 `--choice-only`。
- 殘留的生效日環境變數:現在不認。
- 殘留的 `LUMOS_SKIP_CHOICE=1`:每次推送都會略過。這是規格明定的行為,每次都印 ⚠ 並記帳;AI 設它時 `bypass-ask-hook` 的 `LUMOS_SKIP_*` 規則會問人,不另列。

併發類檢核題(證據包的「資源」那筆)照範圍不審。

### 圖譜固定席
以下是就資安面讀 diff 的判斷,沒有跑任何綁定測試。
- **bound-tests-gate**(合約:受波及的合約測試紅就擋):掛鉤改動只在規格閘那段加 `_ck_block` 分支,`code-loop check` 那段沒動,不破壞。
- **guard-kill**(回傳碼優先序、`--json` 一行 JSON):diff 裡 choice 相關改動沒碰 `guard kill` 的回傳與輸出,不影響。
- **lumos-cli-lifecycle**(re-inject 保留 sentinel 外內容):diff 沒碰注入路徑,不影響。
- **lumos-cli-read**(search 濾 superseded):沒碰搜尋,不影響。
- **測試假綠形態**(還原翻紅釘要有前置斷言):屬測試品質,歸其他席;資安面不影響。
- **code-loop守衛main-direct盲區**(事故):`code-loop check` 的分支判定沒改,新增的 `--choice-only` 是另一條入口,不影響。
- **pitfalls-code-loop**:改的是筆記裡 light 條件的描述,與 `no_light` 的實作方向一致(只會多審)。
- **其餘只列名的節點**:多是 `scripts/lumos` 的共同牽連,資安面沒看到會破壞的地方。
- **這次新增的殘留**(工具沒算出來,我自己翻):沒有新增。diff 沒有改 `governance/residual-index.json` 或 `docs/.governance-log.jsonl`,`residual-ask` 只出現在筆記的說明文字裡,沒有新的問答列。所以也沒有換編號重問或換代理的問題。

實驗目錄已刪,repo 沒有改動。

最高等級:minor
