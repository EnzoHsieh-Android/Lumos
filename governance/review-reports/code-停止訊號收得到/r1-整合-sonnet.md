severity: minor

### F1 「有一場被中斷就馬上停掉其他的」只在壞掉的是正在等的那一場時成立
severity: minor
blocking: 否
引句:「逐場等,不等全部:有一場被中斷就要馬上停掉其他的」
依據:實驗。`reviewer.panel` 共 12 場,第 2 場一開始就丟 `ValueError`,其他每場睡 8 秒,輸出是 `stop_live at 8.0s, calls=12` 和 `raised 第二場壞了`。file: `governance/eval/route-benchmark/reviewer.py:85`

- **失敗情境**:迴圈照送件順序等。後面某一場丟出 `ask` 沒接的例外時(`ask` 只接 `StackError`),主執行緒要等前面那幾場跑完才看得到。單場上限是 900 秒。這段期間空出來的工作執行緒會繼續發新的付費審查,實驗裡 12 場全部發出去了。
- **對照舊碼**:原本的 `j.result()` 也是照順序等,所以這不是這次改壞的。問題是新註解寫得比實際行為寬。
- **筆記也一樣**:`從零專案考題.md` 新增的 PITFALL 寫「不然有一場被中斷時其他付費的審查不會馬上停」,讀起來像現在會馬上停。
- **測試守到哪裡**:`t_interrupted_review_stops_paying` 只讓第一個被呼叫的那場丟例外,守不到後面場次壞掉的情況。
- **建議**:二擇一。
  - 改用 `wait(FIRST_COMPLETED)` 加逾時,任何一場丟例外就立刻停。
  - 把註解和 PITFALL 收窄成「正在等的那一場」。

### F2 裝工具動作的教訓寫在測試執行器那篇,改這支動作時查不到
severity: minor
blocking: 否
引句:「PITFALL:共用的裝測試工具動作換個地方用就裝不起來,雲端試跑每一台都沒有結果」
依據:`python3.14 -B scripts/lumos impact --file .github/actions/test-tools/action.yml` 的輸出是直接關聯 0、間接關聯 0,唯一列出的家是 `Systems/bound-tests-gate.md`(標為只在開頭欄位登記)。file: `docs/lumos-toolchain-knowledge/Systems/測試執行器.md:69`

- **歸屬不對**:`測試執行器` 的 about_code 只有 `scripts/test_lumos.py`,職責是測試執行入口。動作檔的家是 `bound-tests-gate`,這行自己的 `[觸發:]` 也寫了「動作歸 [[Systems/bound-tests-gate]]」。專案規則要求說明寫進改到那支檔的家。
- **失敗情境**:下一個人改 `action.yml`,在裡面又加一個用相對路徑讀專案檔的步驟。從那支檔查不到這條教訓。`t_choice_ci_wired` 只抽 ast-grep 那一行來跑,新步驟它也抓不到,雲端試跑會再次整批沒有結果。
- **建議**:把這行 PITFALL 搬到 `Systems/bound-tests-gate`。

### 查過、沒有問題的部分
- **裝工具動作的使用者**:`ci.yml` 四處都用 `./.github/actions/test-tools`,從動作目錄往上三層正好是專案根。稀疏取出那個工作只排除審查證據資料夾,`configs/` 在。`cloud-run.yml` 用 `./subject/...`,往上三層是 `subject/`。`configs/new-project/ci/tail.yml` 和主程式裡的範本走自己的 `$kit` 路徑,不受影響。
- **指紋與基準**:`stacks.fingerprint` 只算題目檔和 base、feature、oracle 範本,不含 `reviewer.py`、`selftest.py`。既有證明和 `baseline` 不會因此失效。
- **說明檔**:評測資料夾 `README.md` 講按停、關終端的那段沒有過時。
- **綁的測試名**:`t_choice_ci_wired` 和 `t_route_benchmark_broken_is_not_clean` 都存在。後者的分組包含 `t_closing_the_terminal_stops_everything`,新情境有被帶到。
- **沒實跑的部分**:依派工限制沒有跑 `-k` 或整套測試,也沒有跑 `selftest` 或做還原翻紅。上面兩個綁定測試守不守得住是讀程式判斷的。

我的臨時目錄已刪除,專案裡沒有改任何檔。
