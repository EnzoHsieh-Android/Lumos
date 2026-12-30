severity: minor

合併本身沒有弄丟任何一邊的程式。有兩件小事要處理,另有一支暫存測試檔別一起提交。

## F1 掛鉤的備援路徑用 `git log`,專案開了顯示簽章時會執行 `gpg.program`
severity: minor

檔案:`scripts/hooks/pre-push` 第 774 行,甲新增的「lumos 壞了就只看檔名」那段。

引句:「_ck_list=(log --no-ext-diff --no-textconv -c --format= --name-only --diff-filter=d "$_lsha"」

- **缺什麼**:乙的入口用 `_GIT_ENTRY_CONFIG` 關掉 `log.showSignature=` 與 `gpg.*.program=`(`scripts/lumos` 第 123601–123602 行)。掛鉤不經過這個入口,這一行也沒帶 `--no-show-signature`。
- **什麼情況出錯**:要同時符合三件事。
  - lumos 壞到 `code-loop check --choice-only` 回傳 0、1 以外的碼。
  - 這次是分支首推。
  - 本機 git 設定開了 `log.showSignature=true`、指定了 `gpg.program`,且範圍裡有帶簽章的提交。

  這時 git 會去執行那支程式。
- **怎麼驗的**:我在自己的小倉庫做了一個帶假簽章的提交,`gpg.program` 指向一支會寫紀錄檔的腳本。照掛鉤這行的參數跑,`rc=0`,紀錄檔多了 1 行,表示腳本確實被執行。我沒有跑掛鉤本身。
- **建議**:這個 `log` 加 `--no-show-signature`。
- **測試為什麼沒抓到**:解衝突時加在 `test_choice_checked.py` 的新檢查只看 `--no-ext-diff` 與 `--no-textconv`。乙的原始碼守衛只掃主程式與自動鉤子,不掃 `pre-push`。

## F2 合好的內容跟簽章對不上,推送前要重新核可
severity: minor

檔案:`governance/anchors/scripts/lumos_tests/test_new_project.py.json` 等。

引句:「"sha256": "67c139950875459da98d49be12aba8277dcb86376a9c4be8421700437fcb6c8e",」

- **現況**:解衝突時整段取了乙的簽章。合好的 `test_new_project.py` 同時含兩邊改動,sha256 是 `92f97f92b91b…`,跟 `67c13995…` 對不上,跟甲原本的 `9a85a7b0…` 也不同。甲那則 note(推送前沒查成就擋的改動說明)也一併丟了。
- **其他對不上的檔**:我用 sha256 逐一比對,另有 6 支。
  - `scripts/hooks/pre-push`
  - `scripts/lumos_tests/` 下的 `test_090_kt_situation.py`、`test_104_spec_gate.py`、`test_114_cs_choice.py`、`test_122_spec_gate.py`、`test_choice_checked.py`
- **原因**:這 6 支在甲的提交上就已經對不上。合併時又改了其中的 `pre-push` 與 `test_choice_checked.py`。
- **要做的事**:提交後、推送前重跑簽章核可,note 要同時涵蓋甲、乙兩邊。我沒有跑 `lumos anchor verify`,只比了雜湊。

## 四題的答案

1. **`resolution.patch` 各處**
   - 簽章衝突:取乙,見 F2。
   - `pre-push` 兩行補旗標:正確。
   - `_choice_push_entries` 補 `--no-textconv`:正確。
   - 新增的掛鉤旗標檢查:它的正規式實際抓到第 215、773、774 行,三行都帶齊兩個旗標,所以 `len(gits) >= 3` 成立。
2. **兩邊都改的函式**
   - 我用 ast 重算,甲改了 176 個、乙改了 85 個,重疊的只有 `_spec_gate_push_check` 與 `main`。
   - 合好版相對乙的增刪行,跟甲相對基底的完全相同;相對甲的增刪行,也跟乙相對基底的完全相同。兩個函式都是如此。
   - `_git_entry_env()` 仍在 `main` 第二句。`_spec_gate_push_check` 裡乙的 `--no-textconv` 與 `env=_git_diff_env(...)` 還在,甲的 `old=`、`failopen`、`ch.no_light` 也在。
   - 其他函式與模組層敘述:只有 `_choice_push_entries` 跟預期不同,就是解衝突補的旗標。
3. **甲新增的 git 呼叫**
   - `scripts/lumos` 相對乙多出的呼叫是 `grep`、`rev-list`、`rev-parse`、`diff` 各一處,都走 `_lens_git` 或 `_lens_git_dl`。
   - `diff` 兩個旗標都帶,比的是兩個版本之間;沒有跑掛鉤或使用者指令、沒有重演合併、沒有從零組環境。
   - 掛鉤裡只有備援那段的 `diff` 與 `log`,漏的只有 F1。
4. **意思上的衝突:沒找到**
   - 乙的入口與還原只動 git 相關變數,不碰 `TMPDIR`、`HOME`,所以 `_kt_under_test_runner` 不受影響。
   - 甲限定測試用的 22 個環境變數,在合好版裡沒有找到用 `os.environ` 直接讀取的寫法。
   - 掛鉤介面版本:基底與乙都是 2,甲是 3,合好版兩端都是 3,沒有撞號。
   - 甲改到的程式裡新呼叫到、且乙改過的函式是 `_lens_git` 與 `_ns_diff`,看不出依賴舊行為。

## 看過而沒問題的

- 我把乙守衛的判定函式抽出來,對合好的 `scripts/lumos` 靜態跑過:
  - ①、③、⑤、⑥、⑧、⑨、⑩ 的違規清單都是空的。
  - ④ 的可寫入函式清單與乙相同。
  - ⑪ 與登記清單沒有差異。
- `new_project.py` 甲的改動沒有新增 git 呼叫。
- `scripts` 與 `governance/anchors` 裡沒有殘留衝突標記。

## 沒看或沒驗的

- 沒跑任何測試。
- 乙守衛的 ②、⑦ 兩項和 `t_git_entry_env_other_files_guard` 我沒有另外跑;② 只用讀的確認。
- 兩邊各自的功能沒有重審,圖譜筆記的合併內容(`pitfalls-code-loop.md`、`規格閘.md`)也沒看。
- **工作目錄裡有暫存檔**:`git status` 有未追蹤的 `scripts/lumos_tests/test_zzrun.py`(建於 05:55,看起來是正在跑測試用的臨時執行器)。它不是我建的,我沒動;提交合併前要確認不會被帶進去。

我的臨時目錄 `/private/tmp/cf-seat.Fvye` 已刪除,工作目錄沒有改任何檔。

---
編排者處置(接主線 37f4c0790 之後;這是附加複看,不算審查輪,不改 r1–r3 的帳):
- F1 折入:掛鉤備用段看歷史那一句補 --no-show-signature;考題要求掛鉤裡每一句差異與歷史指令都帶齊旗標,三種各拿掉一次都會紅。
- F2 照收尾步驟處理:推送前重新簽章,說明同時涵蓋兩邊。
- 這一席沒看到、由測試抓到的一條意思衝突:登記環境變數的掃描把主線新增的 git 入口防護函式判成違規。處置:照同一張列名表加四支,另加一題確認那張表只碰 GIT_ 開頭的變數。
- 實推對照(臨時專案、新掛鉤、真的 lumos,八種情況):見 pre-push-real-run.txt。
