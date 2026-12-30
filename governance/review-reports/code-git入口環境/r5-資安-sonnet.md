severity: minor

本輪修補(只動守衛測試與兩篇筆記)裡,我沒有讀到會讓對方指令被執行的新路徑。下面四條都是守衛的缺口,目前主程式與鉤子裡沒有對應的實際漏接。依資安席規定我沒有跑任何測試,四條都是讀程式判定,標「未能重現」。

### 1. 用 `+` 接上一串選項,或把選項放在變數裡,內容守衛照綠

severity: minor

blocking: 否

引句:「known = not any(isinstance(c, ast.Starred) for x in rest[:end] for c in ast.walk(x)) and all(_GEE_NO_CONTENT.fullmatch(t) for t in text if t.startswith("-"))」

依據: file: `scripts/lumos_tests/test_git_entry_env.py:698`

- `_gee_flat` 遇到「清單 + 變數」會拆成兩邊,變數變成一個普通的名字元素。它不是 `*` 展開,也沒有任何以 `-` 開頭的字面字串,所以 `known` 為真。
- 因此 `log`、`diff-tree`、`diff-index`、`diff-files` 這種寫法不帶 `--no-textconv` 也不紅。選項單獨放在一個變數裡傳進去,結果相同。`show` 不受影響,因為它另外要求安靜選項。
- 函式說明寫「展開的參數」一律要帶,`_gee_flat` 也把 `["git", …] + 參數` 當成正常寫法,兩者對不上。`Systems/hook信任邊界` 新增那行「其餘一律算沒做」也比實作講得滿。
- 我用唯讀的語法樹列出主程式所有沒帶旗標的 `log`、`diff-*` 呼叫,看到的變數都是版本或路徑,目前沒有實際漏接。
- 該補的考題:`_gee_content_search` 的「會紅」樣本加「清單接變數」與「選項放變數」兩種。
- 未能重現(本席只讀)。

歸因:有證據的原有漏查。`git show 077f02c7…:scripts/lumos_tests/test_git_entry_env.py | grep -n 'star = any'` 輸出 `651: star = any(isinstance(x, ast.Starred) for x in rest[:len(opts)])`,舊版同樣只認 `*`。

### 2. git 呼叫只要包在任何二元運算式裡,所有看 git 子命令的守衛都看不到

severity: minor

blocking: 否

引句:「seen.update(ast.walk(n))」

依據: file: `scripts/lumos_tests/test_git_entry_env.py:501`

- `_gee_git_calls` 走到任何 `BinOp` 節點,就把整棵子樹標成看過。這個節點本身不是 `["git", …]` 時,裡面的 git 清單與包裝呼叫之後都被略過。
- 例如把 git 的輸出直接接一個換行字串、加上另一段文字,或拿來跟路徑用 `/` 接起來。
- 本輪改了 `_gee_flat`,一邊是字串時不再拆開,但這條略過的行為沒變。
- 受影響的是寫入名單、掛鉤環境、工作目錄差異、文字轉換、重演合併、抓遠端這幾條,鉤子的內容檢查也用同一支。
- 目前主程式裡「含字串的二元運算式包著 git 呼叫」我只找到一處(約 `scripts/lumos:60126` 的 `_git_toplevel`),無害。
- 該補的考題:「git 呼叫的結果接字串」仍要被掃到。
- 未能重現(本席只讀)。

歸因:有證據的原有漏查。同上指令 grep `seen.update`,舊版輸出 `501: seen.update(ast.walk(n))`。

### 3. 鉤子只要檔內有一處設防護,看狀態那類漏接仍整支免查

severity: minor

blocking: 否

引句:「if any(isinstance(n, ast.Call) and ast.unparse(n.func).split(".")[-1] == "_harden_git_env" for n in ast.walk(t)):」

依據: file: `scripts/lumos_tests/test_git_entry_env.py:902`

- 上一輪的 C 只修了一半。新增的 `_gee_hook_content` 會抓漏帶的內容旗標。
- 入口防護那一半(`loose`)沒改:它不看設防護的呼叫在哪支函式、在 git 呼叫之前還是之後。
- `stop-lint-hook.py` 到第 445 行才呼叫 `sh._harden_git_env()`。在它之前的路徑(含回合開始那條)新增一個看狀態的 git,①的兩道檢查都不紅。
- 現有的三支鉤子我沒看到實際漏接。
- 該補的考題:設防護在某一條分支裡、git 在那之前或在別的入口,要紅。
- 未能重現(本席只讀)。

歸因:有證據的原有漏查。舊版 grep `_harden_git_env" for n` 輸出第 828 行,內容相同。

### 4. 列名放行用「函式名 + 寫法」比對,任何叫 `git` 的函式傳 `self.env` 都免查

severity: minor

blocking: 否

引句:「_GEE_OWN_BOX = {("_ss_touched", "box.env"), ("git", "self.env")}」

依據: file: `scripts/lumos_tests/test_git_entry_env.py:664`

- 主程式裡不只一個函式叫 `git`(約 27184、99598、122311 行)。以後其中任何一處改成傳自己組的 `self.env`,③不會紅。
- 後面的隔離核對只看類別 `_SsBox`,而且只收指定敘述。之後對 `self.env` 做整份 `update` 或逐項寫回,也看不到。
- 目前兩處放行本身成立(見下)。
- 修法:放行鍵帶上類別名,核對時把 `self.env` 的其他用法一併算進去。
- 未能重現(本席只讀)。

歸因:有證據的修復回歸(合併主線時新增的豁免)。舊版第 635 行沒有 `_GEE_OWN_BOX`,`env=self.env` 會紅,現在放行。

## 複看三問

**① A–C 的修復有什麼行為證據?** 只有測試樣本與程式閱讀,我沒跑,通過與否未判定。
- **A:** 讀程式看已修。`show` 的免帶條件改成只能有一個參數(697 行),帶冒號的格式寫法在 859–860 行有「會紅」樣本。殘留見第 1 條。
- **B:** 讀程式看已修。`_gee_env_spoiled` 改成只認安全用法,逐項寫回、換名、交給別支、內層函式在 806–815 行有樣本。任意呼叫的 `env=` 關鍵字仍算安全,這要刻意寫才穿得過。
- **C:** 部分修好。內容旗標那半有樣本(911–915 行),其餘見第 3 條。

**② 正常、錯誤與相鄰路徑還成立嗎?**
- 主程式與鉤子這次一行沒改,考題表的行為結果不受這次修補影響。
- `_gee_flat` 的改動讓「版本 + 字尾」併成一個元素,`git diff` 那條守衛的判斷方向沒有變鬆。
- 秘密掃描兩處放行,讀 `box_env` 與 `_SsBox` 確認成立:
  - 指向自己開的空倉庫。
  - 家目錄換成空的,全域與系統設定關掉。
  - 除 `GIT_EXEC_PATH` 外,使用者的 `GIT_` 變數全拿掉。
  - 倉庫設定由 `make_box` 自己寫,只借物件。
- `_ss_touched` 另一種呼叫的環境是 `None`,沿用入口防護,呼叫本身也帶了兩個旗標。

**③ 新發現案例修前、修後各如何?** 第 1–3 條修前修後都不紅;第 4 條修前紅、修後不紅。這是讀兩版原文得出的,沒有執行。

## 考題表與例外(讀表)

- **第一份:** 修後「中」的 4 格是「驗合約」在三類設定下,加「拉來源被髒檔擋 × 檔案監看」,都屬刻意例外,理由站得住。
- **第二份:** 修後沒有「中」,4 格「擋在前面」靠 `_git_custom_merge`。
- **第三份:** 被審版本 423 次中 0 次。
- **過濾器:** 維持已知未防。
- **「本來就不會」:** 鉤子那幾格有公開守衛撐著。「看守」那格的呼叫關係我沒有獨立重推。
- **小缺口:** 第一份沒有「指令 派工鏡頭」這一列,由派工鉤子那一列與第三份間接帶到。
- **外來文字進派工詞、專案外讀寫與寫進公開檔:** 修補只有測試與筆記,已看,無。
- **照平常操作意外走過的守衛:** 即第 1–3 條。

## 圖譜固定席與 pitfalls

- **合約類(guard-kill、lumos-cli-read、lumos-cli-lifecycle、bound-tests-gate、測試假綠形態):** 不影響,修補沒有動主程式行為。
- **pitfalls-code-loop、記憶過期清掃:** 不影響,分級程式與清掃鉤子沒改。
- **只列名的其他節點:** 沒有逐篇打開。
- **code-loop 守衛盲區事故:** 不影響,修補沒碰分支判定。
- **殘留問答:** 沒有換編號、改字重問或第二代理的問題。完整差異裡沒有 `residual-index.json` 或 `.governance-log.jsonl` 的改動,帳本分段的新增行也沒有殘留相關內容。
- **pitfalls 清單:** 多為風格提醒。那條開檔型樣不在這次修補內,我沒有逐一核對。
- **讀的範圍:** 修補差異與考題表讀完。完整差異沒有逐行讀,只看了檔案清單,以及主程式與鉤子新增行裡跟 git、環境有關的部分。

本席只讀程式與測試結果,沒有自己動手攻擊。
