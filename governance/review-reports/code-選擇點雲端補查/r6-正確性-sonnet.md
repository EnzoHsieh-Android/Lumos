severity: major

### F1 設定改讀預設分支的共同祖先後,那一版可能比 master 舊很多,master 上拿掉平台宣告時雲端放行
severity: major
blocking: 是
file: `scripts/lumos:118229`
引句:「_TRUSTED_STARTS[start] = _choice_fork(rr, start, mls[0][1]) if mls else start」
依據: repro: `PYTHONDONTWRITEBYTECODE=1 python3.14 r.py`(r.py 在我的臨時目錄跑完已刪,做的事與輸出如下)

```
歷史:b0(develop,設定是 {}) → dev(develop,宣告 C#)
     m1 = commit-tree dev 的樹 -p b0        # develop 用 squash 併進 master
     hot = m1 之上把設定改回 {} 並加 src/B.cs  # 開向 master 的熱修
     origin/HEAD → develop;修前、修後各叫
     _choice_push_range(d, "000…0..hot", ("origin","refs/pull/1/merge"), site="ci"),
     再對起點叫 _choice_trusted_ref 與 _choice_declared_at

pre  起點 master 舊值  設定讀 master 舊值  那版宣告 ['csharp']
post 起點 b0           設定讀 b0           那版宣告 []
```

整支 `cmd_choice_ci` 也跑過同一種歷史(假語法樹工具,修前、修後同一案例):

| 案例 | 修前 0dfb82804 | 修後 3df09b3b8 |
|---|---|---|
| 合併請求:開向 master 的熱修拿掉宣告 | rc=1「宣告在這次改動裡被拿掉或換掉了」 | rc=0「這次不用處置(C#:沒有宣告 C# 測試平台)」 |
| 直接推 master(舊值 m1) | rc=1,同上 | rc=0,同上 |

- **輸入:** 預設分支是 `develop`,`master` 是發版分支,發版用 squash 或 rebase 併入。宣告只直接提交在 `master`、沒併回 `develop` 時,走的是同一段程式(這一種是讀碼推得,沒另外跑)。
- **走到哪:** `_choice_ci_mainlines` 只留 `origin/HEAD`。合併請求的起點因此退到 `develop` 與該分支的舊共同祖先;直接推 `master` 時起點是舊值,但 `_choice_ci_trust` 又取它跟 `develop` 的共同祖先。
- **壞在哪:** 兩條路都讀到還沒宣告平台的 `b0`。被推版本沒宣告、`b0` 也沒宣告,於是判成「不用查」,改到的 `.cs` 完全沒查。
- **跟計劃的落差:** 計劃的總規則是「做不到就擋,不拿別的版本頂替」,實際是拿一個很舊的版本頂替後放行。`r5-intake-更正.md` 說「範圍只會比較大」,但範圍變大的同時,設定版本變舊了。
- **同一根因的另一面(讀碼推得):** 沒拿掉宣告時,範圍會含 `master` 從 `b0` 起的全部內容,排除資料夾也讀 `b0` 那版,會多擋。
- 歸因:這次修補造成。

### F2 分支另起歷史時,排除資料夾與原始碼集宣告沒有讀預設分支那一版,跟計劃與筆記寫的不一樣
severity: minor
blocking: 否
file: `scripts/lumos:91958`
引句:「分支另起一段歷史時,讀預設分支現在那一版。不看這份複本有哪幾條分支、哪幾個遠端。」
依據: file: `docs/lumos-toolchain-knowledge/Projects/選擇點雲端補查_計劃.md:89`

- **輸入:** 跟預設分支沒有共同歷史的分支,改到預設分支設定裡排除的資料夾。
- **走到哪:** 起點是空樹。`_choice_trusted_ref` 會查 `_TRUSTED_STARTS`,但 `_lens_trusted_ref` 先在 `base == _EMPTY_TREE_SHA` 回 `(None, "no-base")`。排除資料夾、原始碼集宣告走的是後者。
- **實跑(修後,直接叫函式):**
  - `_choice_trusted_ref` 回的是預設分支那一版。
  - `_lens_trusted_ref` 回 `(None, 'no-base')`。
  - `_choice_skip_dirs_at` 回 `([], [])`;同一套設定、起點不是空樹時回 `[('app','src','dbg')]`。
- **壞在哪:** 只會多擋,不會少擋。計劃把「排除資料夾」列為會讀的例子,`Systems/規格閘` 也把排除資料夾、原始碼集宣告列進去。
- 歸因:修前也不讀(同一個提早返回,讀碼確認,沒另跑);「會讀」這句話是這次修補加的。

### F3 新考題的翻紅說明寫「master 那幾條紅」,實際只紅一條
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_choice_cloud.py:300`
引句:「判準來源:代碼審第五輪兩席的重現。翻紅釘:推主線直接用舊值 → 強制推送那條紅;預設分支記著時還看 main、master → master 那幾條紅;」
依據: file: `scripts/lumos_tests/test_choice_cloud.py:300`

- 我把 `_choice_ci_mainlines` 改成不過濾、直接回 `_push_mainlines`,再跑這支考題的情境:11 條裡只有「分支已經進了沒人保護的 master → 合併請求照樣查」紅。
- 「分支前半段進了 master」照樣綠,因為設定仍取跟 `mls[0]`(預設分支)的共同祖先。
- 這個改壞仍抓得到,只是說明寫多了。歸因:這次修補造成。

### 其他查過的項目

**上一輪三條。** 每次指令前清掉起點紀錄(當成新程序),跑同一支考題情境:修前 pass 3、fail 8;修後 pass 11、fail 0。強制推送、沒人保護的 `master`、標籤三類在修前紅、修後綠,原案例都收掉了。

**兩次重構。**
- `_push_range_start` 修前修後各跑 256 種組合(起點、舊值、ref、遠端有無、有沒有 `origin/HEAD`,`strict=True`),回傳值 0 個不同。
- 沒傳 `mainlines`、`given` 的呼叫端(漂移檢查、代碼審起點、筆記重讀、證據上限)讀碼確認走原路。

**`_TRUSTED_STARTS` 殘留。** 讀碼:只有 `_choice_ci_push_range` 會寫,`cmd_choice_ci` 開頭清空。本機推送前、choice-kill、choice-points 各是獨立程序,吃不到。

**平常路徑。**
- 主線平常往前推仍從舊值看(考題對照條綠)。
- 第一次推預設分支(舊值全零)、遠端沒記預設分支,只讀碼,沒實跑。
- 合併請求目標不是預設分支時有 F1。

**考題有沒有守住。** 另外改壞三處,各有紅:

| 改壞 | 紅幾條 |
|---|---|
| 可信版本一律等於起點 | 2 |
| 拿掉翻設定檔舊版本 | 1 |
| 空樹時不記可信版本 | 1 |

**流程步驟。** `tail.yml` 與 `_CHOICE_CI_STEP` 的改動一致,註解跟行為一致。

**沒判定的部分。** 我的 harness 裡,需要真的掃到型錄的案例(熱修保留宣告、另起歷史的整支指令)報「型錄的選擇點表壞」,修前修後相同,所以沒拿它們當任何結論的依據。

**固定席筆記。**
- `lumos-cli-lifecycle`(re-inject 保留使用者內容)、`guard-kill`(離開碼與 JSON)、`lumos-cli-read`(search 排除規則)、`bound-tests-gate`:這份修補沒動那些路徑,不影響。
- `code-loop守衛main-direct盲區`、`專案檢查總表`、`測試執行器`:沒動 `new_project.py`、`ci.yml` 或執行器,不影響。
- `pitfalls-code-loop`:沒動分級,不影響。
- 只列名的那批:沒逐篇讀;修補改到的是雲端補查的起點與設定,沒看到牽連。
- 新增殘留:沒有新增。diff 加的是計劃段落與表格列、一筆略過帳,沒有新的索引或問答列。
- 證據包 0 筆,沒有要逐條答的;其中秘密掃描標「部分」(1 支檔沒看到)。

臨時目錄已刪,repo 沒改動。

最高等級:major
