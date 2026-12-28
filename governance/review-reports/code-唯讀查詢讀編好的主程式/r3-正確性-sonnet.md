severity: minor

**1. 安裝改成一律重換捷徑後,`~/.local/bin` 唯讀時重裝會失敗(be-api-compat)**

severity: minor

blocking: 否

引句:「_swap_symlink(dst, src)」

依據: repro: `chmod 775 $H/.local/share; HOME=$H python3.14 scripts/lumos install; chmod 555 $H/.local/bin; HOME=$H python3.14 scripts/lumos install`(修前 ef1e09c65 與修後 321c4ccbb 各跑一次,`$H` 是臨時家目錄)

```
== b untrusted 第一次        rc=0
== b untrusted 重裝(bin 唯讀) rc=0
== v untrusted 第一次        rc=0
== v untrusted 重裝(bin 唯讀) rc=1
Traceback (most recent call last):
PermissionError: [Errno 13] Permission denied: '…/v/scripts/lumos' -> '…/u-v/.local/bin/lumos.3179.tmp'

入口檔可信時,同樣唯讀 bin 重裝:
== b  ✓ 已安裝 … ✓ 查詢入口 …   rc=0
== v  ✗ 入口檔 … 裝不上(PermissionError: … -> '…/h-v/.local/bin/lumos.83283.tmp'):lumos 照常能用…修好再跑一次 lumos install   rc=2
```
(b 是修前,v 是修後。)

- **位置:** `scripts/lumos` 的 `_install_entry`,不可信分支與可信分支的兩處 `_swap_symlink`。
- **輸入:** 捷徑已經指對了,但 `~/.local/bin` 這時不能寫,再跑一次 `lumos install`。
- **結果:** 修前不用換捷徑就不換,離開碼 0。修後一定先建暫存捷徑,因此出錯。
    - 可信分支:離開碼 2,而且訊息說「入口檔裝不上」,其實入口檔寫成功了,失敗的是換捷徑。
    - 不可信分支:那一行在 `try` 外面,直接噴追蹤,後面的 PATH 提示與專案接線提示都不印。
- **範圍:** 這個資料夾唯讀很少見,查詢本身照常能用,所以列 minor。
- **不算回歸的子情形:** 捷徑原本指到入口檔、後來 `share` 變得不可信、bin 又唯讀時,修前也會噴同樣的追蹤。
- **建議:** 目標相同就不換(比 `os.readlink`),或讓 `_swap_symlink` 的失敗在兩個分支都接住。

歸因:有證據的修復回歸。上面兩版同一指令,修前 rc=0,修後 rc=1 與 rc=2。

## 三問

**① 原問題的修復效果有行為證據嗎?有。**

- **症狀 1(假的那一格):** 我在兩版做同一個改壞:把「叫起來」搬到 `try` 外面,讓擺環境時的例外不被接住。再跑 `-k t_query_launch_broken_falls_back`。
    - 修前:`9 passed, 0 failed`,抓不到。
    - 修後:`8 passed, 2 failed`,其中 `✗ S9 擺環境時丟例外` 的追蹤停在換掉的那支,`ZeroDivisionError`。
    - 不改壞時修後是 `10 passed`,多的那一條是「真的被叫到」的前置檢查。
    - 結論:已修好。
- **症狀 2(改壞照綠):** 我只抽驗了一個。在修後版本讓清舊時不排除剛存的那份,`-k t_query_launch_concurrent` 得 `✗ S8 時鐘倒退`,`4 passed, 1 failed`。新插入的 3 天前那段沒有把時鐘倒退那格弄失效。
    - 這一格我沒跑修前版本。
    - 作者的 433 個改壞版本我沒重跑,整批的結果是未判定。

**② 修補處的路徑仍成立嗎?**

| 修補處 | 判定 | 自己跑的指令與輸出 |
|---|---|---|
| 「叫起來」移進版本判斷 | 成立 | `-k t_query_launch_broken_falls_back` `10 passed`;`-k t_query_launch_interrupt_before_run` `2 passed` |
| 清單比對少了條件 | 成立 | 舊新兩式直接比對:`清單比對 舊新比較 77760 組,不同 0`;`-k t_query_launch_only_listed` `18 passed` |
| 建資料夾的例外合成一種 | 成立 | `-k t_query_launch_cannot_save` `13 passed`;`-k t_query_launch_trust_matches_main` `7 passed` |
| 找編好的那份不先看名字 | 成立 | `-k t_query_launch_rejects_bad_build` `29 passed` |
| 安裝一律重換捷徑 | 一般情形成立,唯讀 bin 不成立 | `-k t_query_launch_install_cycle` `53 passed`;反例見第 1 條 |

- **建資料夾:** 唯一的行為差別是「建成功但改權限失敗」時不再直接放棄,而是交給下一行的屬性檢查。這一點是讀碼判斷,沒有實跑。
- **找編好的那份:** 現在每個版本的資料夾都會走到第二次 `os.lstat(code)`。別的程序剛好刪掉舊版時,這次會退回跑原檔,結果仍正確,所以不另列發現。這也是讀碼判斷。

**③ 新發現的案例在修前、修後各是什麼結果?** 只有第 1 條:修前 rc=0,修後 rc=1(噴追蹤)或 rc=2。

## 清單逐條

**證據包**
- 誤報: Efc62553a2758, E35805813d576, Ecf3266f0d298, Ed10063f2b906, E062413a3e973, E5eb564a6d5e0 理由:六支掛鉤的 `_trusted_lumos` 用 `with p.open("rb")` 讀檔,會關閉(我讀了 `stop-lint-hook.py` 那段,並核對六份逐字相同的測試斷言)。
- 誤報: Eb06dd8b772a0, E08afc591ca03, E0ea90041d781, E947743d7be88, Eeab2f773dd56, E3d0e6a9411a1 理由:開檔都在 `with` 裡;`_save` 的 `os.open` 緊接著交給 `with open(fd)`。
- Efd5da2dd1c6e(事件迴圈)、Ec13ee3166176(並行)、E876b46d7022a(外呼):不適用,改動裡沒有非同步與網路呼叫。
- Eec3e726527a6(記憶體):編好的那份有 64 MB 上限;原檔是整份讀,它是自己 repo 的主程式,不構成隱患。
- Ef346573f6e5f(熱路徑):找編好的那份最多看 3 個版本,大小不符的在算指紋前就回掉,沒有問題。
- ruff 那幾條落在測試檔與既有寫法,不另報。

**固定席筆記**
- `lumos-cli-lifecycle`(重注入合約)、`lumos-cli-read`(搜尋排除作廢筆記)、`bound-tests-gate`、`guard-kill`:這次修補沒碰這些函式;`guard kill` 不在查詢清單上,不受影響。
- `lumos-cli-lifecycle`(安裝):受第 1 條影響,是重裝行為。
- `測試共用主程式`、`測試執行器`:修補沒改共用模組本身,只改測試裡換掉的名字。
- `codex-harness`:掛鉤找法這次沒動。
- `測試未隔離HOME刪掉真機Claude-hooks`:新增的安裝與解除安裝案例都用臨時家目錄。`test_009` 那支在確認提示就拒絕,不會動到東西。
- 只列名的其餘節點:沒逐篇讀,未判定。

**角色卡**
- be-api-compat:見第 1 條(重裝的離開碼改變)。
- be-authz:沒有端點;本機檔案的擁有者與權限檢查這次沒有放寬。

實驗都在指定的臨時目錄與臨時家目錄做,做完已刪掉;repo 沒有改動。
