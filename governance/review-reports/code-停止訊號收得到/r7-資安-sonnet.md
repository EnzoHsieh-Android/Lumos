severity: clean

三類(提示注入、讀寫與執行越界、非刻意就能繞過的守衛)都沒有找到寫得出攻擊路徑四件的發現。

**這次修補(r7-repair.patch)**

- `scripts/lumos_tests/test_101_psrc_first.py`:只在計時那一小段呼叫 `gc.disable()`,`finally` 裡照原本狀態還原,沒有外來輸入、指令或寫檔。時限仍是 1 秒,量的仍是 CPU 時間,所以關掉記憶體回收不會讓平方時間的退化通過。這一點是讀程式判斷的,沒有實跑。
  引句:「gc.disable()   # 照 Python 官方 timeit 的建議」
- `docs/lumos-toolchain-knowledge/Systems/測試執行器.md`:新增一行事故筆記,是敘述性文字,沒有夾帶給 AI 執行的指令。
  引句:「計時那一段關掉記憶體回收、結束還原成原本的狀態,時限不動」

**整份快照的其他檔**

- `.github/actions/test-tools/action.yml`
  - `$GITHUB_ACTION_PATH` 由執行器提供,而且整段在雙引號內。
  - `VERSION` 檔的內容只當成參數字串,不會被 shell 再解讀一次。目前內容是 `0.51.1`。
  - 雲端試跑本來就執行被測提交自己那份動作,權限是 `contents: read`,這次沒有放寬。
  引句:「"$GITHUB_ACTION_PATH/../../../configs/ast-grep/VERSION"」
- `governance/eval/route-benchmark/reviewer.py`:佇列裡只放自己的格子代號、`ask` 的結果和例外。送進派工詞的內容組法沒變,沒有新的外來文字入口、路徑或指令。
  引句:「done.put((key, ask(prompt, model, folder), None))」
- `governance/eval/route-benchmark/selftest.py`
  - 新增的 `sh -c` 只嵌入整數計數,工作目錄是暫存夾。
  - `pthread_kill` 只打自己這個行程的執行緒。
  - `p.kill()` 只收自己開的子行程。
  引句:「echo $$ > {n}.tmp; mv {n}.tmp {n}.pid; sleep 20」
- `scripts/lumos_tests/test_choice_cloud.py`:`bash -c` 執行的是考題裡寫死的字串,不是從動作檔抽出來的文字。專案路徑經環境變數傳入,不會被再解讀。
  引句:「執行的是這裡寫死的,不執行從流程檔抽出來的字」
- `scripts/lumos_tests/test_cloud_run.py`:只讀專案內的檔、算指紋、比字串,不執行任何讀到的內容。我另外算出的指紋與考題記的值相同。已放行的「註解行帶運算式時指紋不變」照派工詞不再報。
  引句:「裝工具的動作跟記下的那份一樣」
- `scripts/lumos_tests/test_route_benchmark.py`:只把兩支考題名加進清單。
  引句:「"t_one_broken_review_stops_the_rest", "t_every_review_lands_in_its_own_cell",」
- `governance/anchors/` 下四份簽章檔:用 `shasum -a 256` 比對,四支考題檔的雜湊都與簽章一致;內容沒有密鑰或信箱。代簽註記寫明「待主人複核」,是否接受由主人決定,不列為資安發現。
  引句:「Oreo 代裁准改、AI 代簽,待主人複核」
- `docs/lumos-toolchain-knowledge/Systems/從零專案考題.md`:只改更新日期、加一行事故筆記。
  引句:「出錯的那場把例外一起排進去、由主執行緒丟出」

**表態記錄**:附加段的三題表態(事件迴圈、並行、外呼)屬效能檢核,不在資安三類內,我沒有驗它。

**執行範圍**:只做了唯讀查看、雜湊比對和指紋計算。沒有跑任何考題,包括獲准的那支 selftest。沒有建臨時目錄、沒有開背景程序、沒有改任何檔。
