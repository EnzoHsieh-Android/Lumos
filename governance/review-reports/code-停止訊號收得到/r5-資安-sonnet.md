severity: minor

只有一條,屬刻意手法,在工具鏈範圍外。這份 patch 沒有讓外來的合併請求多拿到任何東西。

### F1 流程檔裡的註解行可以帶進會執行的指令,指紋不變
severity: minor
blocking: 否
引句:「if ln.strip() and not ln.lstrip().startswith("#"))」
依據:`python3.14 -B -` 用同一套指紋算法,在 detekt 步驟的 `run: |` 裡插入一行 `# ${{ fromJSON('"x\necho INJ"') }}`。輸出是 `True True`,即內容改了、指紋相同。file: `scripts/lumos_tests/test_cloud_run.py:937`

攻擊路徑:
- 誰:外部合併請求的作者。
- 從哪裡:`.github/actions/test-tools/action.yml` 的某個 `run: |` 區塊。
- 送什麼:一行看起來是註解、裡面帶運算式的字。
- 拿到什麼:加了會執行的指令,而這支考題不紅,也不會提醒要送雲端試跑。

推論的部分:GitHub 會在交給 shell 之前先展開 `run` 裡的運算式(註解行也一樣),展開出的換行會讓後半段變成指令。這一點我沒有實際送上 GitHub 驗。

影響很小。作者本來就能直接改考題裡記的指紋,或在別的地方執行程式,拿不到新權限。這是刻意多步手法,照〈工具鏈範圍外〉不必加機制,順手記一句即可。若想收掉,可以改成含 `${{` 的註解行不剔除。

### 看過、沒問題的部分

**考題有沒有執行從流程檔抽出來的字**
- 這份 patch 新增或改到的考題沒有。`test_choice_cloud.py` 交給 bash 的是 `"echo " + pin`,`pin` 寫死在考題裡。抽出來的那一行只做字串比對。
- 版本檔內容經 `$(...)` 放進雙引號,不會被 shell 再解讀一次。
- `test_cloud_run.py` 對流程檔只做雜湊、比對和字串代換。
- 沒改到的 `test_secret_scan_guard.py`(約 729 行起)本來就會抽 gitleaks 步驟的指令出來跑。這次沒動它,跑外來分支的考題本來就等於執行對方的程式。

引句:「# 執行的是這裡寫死的,不執行從流程檔抽出來的字」

**裝工具那一行的 pip 參數**
- 參數固定以 `ast-grep-cli==` 開頭,版本檔內容變不成 pip 的選項。
- 跟改之前比,只有版本檔的起算位置變了。`ci.yml` 裡讀到的是同一支檔。
- `cloud-run.yml` 裡讀到的是被測提交那一份,而動作本身(`uses: ./subject/...`)本來就是那一份,能改版本檔的人早就能改整支動作。
- 雲端試跑只能手動觸發,權限是 `contents: read`。

引句:「$GITHUB_ACTION_PATH/../../../configs/ast-grep/VERSION」

**停止流程會不會留下還在花錢的程序**
- `reviewer.py` 這次修補沒改。
- `stop_live` 先立旗標再收程序。同一刻才要開的程序,會在 `finish` 裡看到旗標後收掉。
- `pool.shutdown(cancel_futures=True)` 擋住還沒發出的場次。
- 我跑了 `selftest.py t_closing_the_terminal_stops_everything`,14 項全過,含「停止訊號由別的執行緒收到」那一項。
- 送出審查那一瞬間拿鎖的小窗口仍在,作者已寫明。我沒找到可被外人利用的路徑。

引句:「except BaseException:  # 按停:還沒發的不再發(要付費);正在跑的收掉」

**其他檔**
- `selftest.py` 修補的部分只改了假回覆的花費與期望總額(36),沒有碰外部輸入。其餘新增的考題用固定字串開 `sh -c`,檔名裡只有計數器的號碼。
- `test_route_benchmark.py` 只是把兩支考題名加進清單。
- 兩篇筆記(`從零專案考題.md`、`測試執行器.md`)是說明文字,沒有看到會被 AI 當成指令的內容。
- 三支簽章檔記的 sha256 跟我用 `shasum -a 256` 算出的現檔一致。
- `action.yml` 新增的註解行不含運算式。
- 考題記的指紋跟現在的動作檔算出來的一致。

我沒有改任何檔,也沒有建暫存目錄。
