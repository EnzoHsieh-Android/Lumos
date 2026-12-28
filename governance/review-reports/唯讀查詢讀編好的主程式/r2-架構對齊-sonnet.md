severity: major

**F1 入口另開一套挑 Python 的規則,跳過既有的 `LUMOS_PYTHON`**
severity: major
blocking: 是
引句:「版本低於 3.14、`PYTHON` 那支還在、而且這次還沒換過:用它重跑自己。」
- **既有做法**:版本不夠時只由 `_py_floor_gate` 換 Python,挑哪一支由 `_py_resolve` 決定。`LUMOS_PYTHON` 有設就只認它,不合格就擋下。說明寫明:指定了的人不該被默默換成別支。
  - file: `scripts/lumos:203-212`
  - file: `scripts/lumos:248-263`
- **設計的做法**:入口直接用安裝時記下的 `PYTHON`,完全不看 `LUMOS_PYTHON`。換成 3.14 後,清單外的指令也用這支去跑原檔。原檔看到版本夠了,就不會再讀 `LUMOS_PYTHON`。所以受影響的是所有指令,不只查詢。
- **失敗情境**:`python3` 是舊版的機器上,使用者用 `LUMOS_PYTHON` 指定另一支 3.14,裝新入口後會被默默換掉。指定值不合格時,原本會擋下,現在照常跑。
- **最小重現**(臨時目錄,第二版原型的入口,系統 3.9.6,`LUMOS_PYTHON=relative/py`,指令 `--help`):
  - 直接跑原檔:`rc=2`,訊息是「`LUMOS_PYTHON=relative/py:不是絕對路徑(…不收)`」。
  - 經入口:`rc=0`。
- **條款抓不到**:S15 只用假的 3.13 測記下的那支在或不在,沒有設 `LUMOS_PYTHON` 的情況。
- **改法方向**:`LUMOS_PYTHON` 有設時,入口不自己換,直接跑原檔,讓既有規則處理。

**F2 快取的寫入與淘汰另寫一份,設計沒交代**
severity: minor
blocking: 否
引句:「先清掉一天前的暫存檔,再把內容寫進 `build/` 底下名字不會重複的暫存檔」
- **既有做法**:`~/.cache/lumos/<子目錄>/` 的原子寫入與淘汰已有 `_home_cache_write` 和 `_home_cache_evict`,淘汰支援 `max_files`。
  - file: `scripts/lumos:98615`
  - file: `scripts/lumos:98660`
- **為什麼只列 minor**:主程式還沒載入,叫不到這兩支,而且它們只寫 JSON、只清一般檔,另寫有實際理由。但設計只替第 3 步的信任檢查寫了理由,這兩段沒寫。S17 的對照也只涵蓋信任檢查。

**F3 入口檔的換檔寫法沒指到既有原語**
severity: minor
blocking: 否
引句:「寫入口檔與改捷徑都先做好暫存的、權限 0755,再整個換上去」
- **既有做法**:安裝時主程式已經載入,可以用 `_write_bytes_atomic`(暫存檔、`O_EXCL`、`os.replace`、任何例外都清暫存)。
  - file: `scripts/lumos:42163-42186`
- **照字面做會怎樣**:實作者可能再手寫一份。指到原語並註明另外補 0755 即可。

**F4 落點漏了直譯器選擇那篇**
severity: minor
blocking: 否
引句:「換過的記號用主程式現有的 `LUMOS_REEXEC_PYTHON`,改跑原檔之前拿掉。」
- 找 3.14、版本不夠時重跑、`LUMOS_PYTHON`,都歸 `Systems/python直譯器選擇` 管。入口新增了第二個重跑點,`lands_in` 沒列這篇。
  - file: `docs/lumos-toolchain-knowledge/Systems/python直譯器選擇.md:6`

**四問短答**

1. **分層與依賴方向**:大致對齊。
   - 啟動檔重用 `shared_build.py` 的 `_pick`、`_key`、`_Runpy`。原本只給測試用的模組變成查詢路徑也依賴,設計已寫要改說明(file: `scripts/shared_build.py:6`)。
   - 六支掛鉤要多認入口檔的格式,也就是掛鉤依賴安裝端的檔案格式。掛鉤匯入不到主程式,沿用逐字複本加守衛是既有做法(file: `scripts/hooks/claude/impact-hook.py:294`)。
   - 沒看到跨層直呼。

2. **命名與錯誤處理**:一致。
   - `# lumos-managed: entry` 沿用行註解標記(file: `scripts/lumos:47685`)。改成只認第二行的理由屬實,主程式原始碼裡確實有這串字。
   - `~/.local/share/lumos` 與精簡版的 `lumos-slim` 並列(file: `slim/install.py:297`)。
   - `~/.cache/lumos/build/` 符合既有的子目錄慣例。
   - 快取出錯就安靜略過,跟 `_home_cache_write` 一樣。
   - 解除安裝只刪有標記的檔,跟既有「非我方不動」一致。

3. **第二種做法**:
   - 挑 Python 是 F1。
   - 信任檢查是第四份(file: `scripts/lumos:99547`、`scripts/hooks/claude/_hookshared.py:63`)。理由屬實:主程式還沒載入;`push_queue.py` 那種載入整支主程式的借法(file: `scripts/push_queue.py:55`)會把要省的編譯時間花回去。另有 S17 對照三邊答案,我不列發現。
   - 寫入與淘汰是 F2。
   - 編譯段抽成 `_build` 與啟動檔共用,沒有另寫。

4. **落點**:四篇合理。
   - `查詢啟動檔`(新開)放啟動檔。
   - `lumos-cli-lifecycle` 放安裝與入口,它的負責範圍本來就含 `install`、`uninstall`。
   - `hook信任邊界` 放掛鉤找法。
   - `測試共用主程式` 放重用的改動。
   - 缺 `python直譯器選擇`(F4)。

**限制**:我沒有逐支確認六支掛鉤各自的家節點,也沒有跑任何測試。臨時目錄已刪。

最嚴重是 major(F1:入口繞過 `LUMOS_PYTHON` 的既有規則),blocking 1 條。
