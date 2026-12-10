severity: major

**1. engine 寫成 `PostgreSQL`、`postgres` 或帶空白時，真正的 PostgreSQL 專案被判成「沒檢查到」，還被叫別改**
severity: major
blocking: yes
file: `scripts/lumos:50934-50940`（`_pa_validate`）
場景：`.lumos/perf-assumptions.json` 的 engine 寫 `"PostgreSQL"`。這是 PostgreSQL 專案常見的寫法。
- 走到的路徑：`eng` 是非空字串，`elif eng != "postgresql"` 成立，所以產出 `engine-not-checked`。
- 實跑 `lumos perf-assume check`：rc=3，訊息是「這一版只支援 PostgreSQL，其他資料庫(這份寫的是 PostgreSQL)……不要為了過檢查改成 postgresql」。
- 結果：訊息自相矛盾，而且叫使用者別改成小寫。budget 與 profile 也都回 3，查詢預算檢查永遠不會跑。
- 改動前這是格式錯，會叫人改成 postgresql；現在被這支改動吞掉了。
- 文件（SKILL.md、test-templates.md）寫「`engine` 只認 `postgresql`」，跟這個行為一致，也沒講大小寫。
- 測試只用 `mongodb`，沒有大小寫、空白的案例。
重現：我在臨時專案寫 `{"version":1,"engine":"PostgreSQL","engine_major":16,"tables":{},"endpoints":{}}`，跑 `perf-assume check`，得到 rc=3。我也試了尾端帶空白的 `postgresql `，同樣 rc=3。
引句:「elif eng != "postgresql":」

**2. 沒有任何測試擋「非 clean 狀態也記 passed」，這正是本案鏡頭 4 要守的行為**
severity: major
blocking: yes
file: `scripts/lumos:91389`（`_codeloop_lint_new_step`）
場景：`status` 還可能是 env-unavailable、not-checked、warn。env-unavailable 是工具沒裝或逾時，不該記成 passed。
- 只要把 `if lv.get("status") == "clean":` 改成 `if True:`，這幾種狀態都會記 `lint-new passed`，帳就把「沒檢查到」當「乾淨」。
- 新測試 `t_csharp_lab_fixes_batch2` 的 Y 段只驗「乾淨 → 有記、版控帳沒有」，沒有任何反例。
- docstring 還宣稱要抓「擋下時也記 passed」，但擋下的路徑本來就在更早處 return，所以抓不到真正的錯。
重現：我在 clone 裡把該行改成 `if True:`，跑 `python3.14 scripts/test_lumos.py -k csharp_lab_fixes_batch2`，結果 `20 passed, 0 failed`，這個改壞沒被抓到。
引句:「if lv.get("status") == "clean":」

**3. 文件對 perf-assume 的結束碼沒同步**
severity: minor
blocking: no
file: `skills/csharp-idioms/test-templates.md`（diff 內，只有這份改了結束碼說法）
場景：diff 把 csharp-idioms 的文件改成 engine 不是 postgresql 時回 3，但下面兩份現況文件仍寫「check 有格式錯回 2」「專案沒有假設檔安靜回 0」，沒提 rc3 與「沒檢查到」。照這些文件寫的呼叫端，會把 3 當成未知錯誤。
- file: `skills/lumos-project-notes/reference.md:89`
- file: `skills/lumos-project-notes/commands/04-自檢與健康.md:23`
引句:「`engine` 不是 `postgresql` 時三支都回 3(沒檢查到)」

**逐項走過、沒找到問題的部分**
- **perf-assume 結束碼讀取端**：grep 全 repo，`_perf_assume_dispatch` 以外沒有任何程式讀它的 rc，所以 2 改 3 沒有讓推送前閘或 spec-gate 放行原本擋下的情況。
  - engine 缺、空字串、非字串仍回 2。
  - 另有格式錯時仍回 2。
  - `dropped["note"]` 不會 KeyError，因為這筆在 F 剛開始時就加入。
- **delguard JSON 取鍵名**：我用具體輸入跑過 regex，結果都沒問題。
  - 輸入涵蓋值含 `\"x\":`、結尾反斜線、同行多鍵、巢狀物件。
  - 都只取出真正的鍵，被刪的鍵名（如 `old_key_name`）照樣抽到。
  - 字串陣列元素與值不再算符號，這是設計意圖。
- **obj/bin 略過**：只有同層有 .csproj、.fsproj 或 .vbproj 時才跳，大小寫不分；上層有專案檔、本層沒有的情形照算，符合描述。
- **S16 空 RULE**：`.strip()` 也會去掉全形空白，我走過是正確的。
- **when-symbol 非 Python**：`a.b/c` 與 `scripts/lumos` 沒有 suffix，不提醒；`foo.PY` 轉小寫後不提醒；`.cs`、`.kt` 會提醒。都合預期。
- **doctor [F] 的 `_lint_stack_advice`**：設定檔壞掉、不是 dict、test_profile 為 null、platforms 值不是 dict，都退回通用說法；多平台用「;」接。
- **init 預告 `_init_choice_preview`**：單平台與多平台都取到 profile；Python 不印。

**圖譜鏡頭**
- 派工詞說這次沒附固定席節點，也沒有「新增殘留」段，diff 也沒動 `governance/residual-index.json`。所以無逐條合約可答，也無殘留問答要答。
- diff 只動了 `docs/.canary-log.jsonl` 與 `docs/.governance-log.jsonl`，各加一筆 spec-gate 留痕，沒有殘留問答被換編號或改字。

**角色卡**：派工詞標示附卡，但訊息尾端沒有實際卡片內容，所以我只按鏡頭 1 與 4 逐項走過。

總結:最高嚴重度 major
