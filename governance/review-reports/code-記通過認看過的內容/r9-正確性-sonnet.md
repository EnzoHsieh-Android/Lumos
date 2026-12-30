severity: minor

沒有找到「內容沒印、也沒寫說明、卻當成看過」的情況,也沒找到「都看過卻擋下」的情況。下面兩條都是小問題。

## F1
severity: minor
blocking: 否
引句:「kind = dict.fromkeys(links, "bin") | self._kinds(ask, {o for f in code for o in oids[f]})」
依據: rule:Projects/記通過認看過的內容_計劃#S7

位置在 `scripts/review_cover.py` 的 `_opaque`,以及 `_print` 裡「沒有印全」那段。子模組指標明明印了,材料卻寫它「內容不在這裡」。

- 子模組那一邊被標成 `bin`,但列出「有變」的那道 `git diff` 仍會印出 `Subproject commit`。
- 後面的說明只看那一邊在不在 `only_new`、`only_old`,於是照樣寫一行說沒印。
- S7 寫的是「印了的不應寫」。影響只是叫審查員去打開一個沒什麼可開的東西,不會漏看,也不會擋下。
- 新測試只查材料裡有沒有「沒有印全」,沒查講的是哪一版,所以抓不到。

重現(自建小專案,同一路徑的舊版×新版全部組合,副檔名 `.dat`):
```
.dat pairs 120 bad 10   # BOTH = 同一版既印了、又寫沒印
big5nul|bin|png|big → sub:「這一版」
sub → utf16|nultext|big5nul|bin|png|big:「舊版」

752:+Subproject commit d37f1ec8…   (f/bin__sub.dat)
1226:# 沒有印全:"f/bin__sub.dat" 的這一版和舊版解不開或太大,內容不在這裡。
```
`.py` 與 `.ts` 兩組各 120 對,問題 0 個。

歸因:未判定。修前 `ef1e2bce` 跑同一份 `.dat` 矩陣是 `rc 2`(「少了一部分內容…檔案 12 份」),根本產不出材料;說明那幾行程式本身沒有改。

## F2
severity: minor
blocking: 否
引句:「check("S46 名字像隔離目錄的捷徑不跟過去刪", (other / "x").is_file() and link.is_symlink(), "")」
依據: repro: 改壞 `_review_cover_sweep` 後跑兩支 S46 測試

「不跟著捷徑刪」這條斷言考不到東西,「只刪自己擁有的」也沒有測試。

- 測試只把 `other` 的時間調舊。捷徑本身是剛建的,清理函式用 `lstat` 看到它很新就跳過,根本走不到刪除那步。
- 我把清理改成不看擁有者、並用 `shutil.rmtree(os.path.realpath(d))` 跟著捷徑刪,兩支照樣全綠:
```
-k t_cover_freeze_sweep_spares_worktrees → 5 passed, 0 failed
-k t_cover_freeze_box_is_removed         → 3 passed, 0 failed
```
- 現在的程式本身沒錯,`rmtree` 本來就不收捷徑,所以列為小問題。
- 建議加 `os.utime(link, (1, 1), follow_symlinks=False)`。

歸因:未判定。這是本次新增的測試,修前沒有對應案例。

## 三問

**① 上一輪的兩條重大問題修好了嗎?** 兩條在我驗過的案例裡都修好了。

- **清暫存動到使用者工作區:**
  - `t_cover_freeze_sweep_spares_worktrees` 5 項全過,`t_cover_freeze_box_is_removed` 3 項全過。
  - 拿掉 `maintenance.auto=false` 後,`t_cover_freeze_fetches_missing` 的 tree:0 那條會紅(15 過 1 紅);原版 16 過。
  - 清理那條我沒有另外跑修前版本。
- **子模組誤擋:**
  - 修前 `.dat` 矩陣是 `rc 2`,修後三組矩陣都是 `rc 0`。
  - `t_cover_freeze_binary_becomes_submodule` 15 項全過。

**② 正常、錯誤與相鄰路徑還成立嗎?** 以下案例都成立:

- **漏看檢查:** 文字、UTF-16、夾空字元、Big5、二進位、圖檔、大檔、捷徑、子模組、可執行檔的新舊全組合(`.dat`、`.py`、`.ts`),沒有任何一版「沒印又沒寫」。
- **子模組相鄰情況:**
  - 改名帶子模組、指標改版、卷證資料夾內子模組換二進位、帳本位置換成子模組,都能凍。
  - 四種「接主線撞到子模組」,整份和補看都能凍。
- **該擋的有擋:** 一支是子模組、另一支內容編號真的缺了,`rc 2`;換成子模組的舊二進位缺了,也是 `rc 2`。
- **部分複製加子模組:** `blob:none` 與 `tree:0` 產出的材料跟完整複本一字不差。這項在 `/tmp/rc9.*` 做,做完已刪。
- **其他測試:** `t_cover_freeze_every_kind_accounted` 10 過,`t_cover_freeze_any_clone` 12 過。
- **夾帶:** `scripts/` 的差異只有三個檔,沒看到跟修正無關的改動。

**③ 新發現在修前、修後各是什麼?** 見 F1、F2 的歸因。

**未驗範圍:** 沒跑整套測試。沒有對子模組案例跑完整的「記通過」流程(只驗了凍結)。共用清理函式的另外四個呼叫處不在範圍。整體有沒有回歸,我不做保證。

## 固定席筆記

鏡頭計算超時,以下照 `r9-lens.txt` 分組回答。

| 節點 | 判定與理由 |
|---|---|
| design-loop(★INVARIANT★ 處置閘第五步) | 不影響。本次沒動處置閘或條款綁測試的邏輯。 |
| lumos-cli-read(search 預設排除 superseded) | 不影響。沒碰搜尋。 |
| 測試假綠形態(翻紅釘要有前置斷言) | 大致符合,新測試有前置斷言;例外是 F2 那條考不到東西。 |
| loop-convergence-recording、pitfalls-code-loop | 不影響。記帳與分級路徑沒改。 |
| 測試執行器 | 不影響。只是分檔裡加測試。 |
| 兩篇事故(canary-record 未落盤、vendored 測試假紅) | 不影響。沒碰記帳寫入,也沒碰安裝清單。 |
| 只列名的其餘節點 | 這次修補只改清暫存、補抓參數、子模組判斷與測試,沒看到牽動。這組只憑差異範圍判斷,沒逐篇開讀。 |

**殘留:** `5574b7eb..HEAD` 的治理帳沒有新增 `residual-ask` 列(計數 0),殘留索引沒有改動。因此沒有換編號或改字重問的問題,也沒有第二代理要核。

## 證據逐筆

- 誤報: Eb3185f7acf84、Ebe2390231e6e、Effddc0a3fa39、E4f5cebdc2559、E13f485019fdf、Efab42dc5adfb、Ee85582885eeb、Ed77750c2f7fa、E5ae83692f405、E73b0161d8d1d、E4b5b124895a2、Ed77945070f39、Ebab278c73c3e、E3f8c807f64a4、Ebf5899562cd0、E81f36b1cca58、E3dae829d3d3d、E2bdecc49f1cb、Ef5549a3d605d、Edc9b1a4f337d、E9fb498afdb8f、E7317c9a5900d、E8396dba1fa3a、E91f3672626dd、E607e029cbcb9、E018ad0af84b7、E7a57cb06d2d7、E455fe90ebee8、Eb0b0f698e5ff、Ecdb5ac692270、E0e1e4bb66153、Eb1e4240ed69f、Eea28cc8f5d0e、E508332e43dea、Edc7eb159b664、E212a25f1fad7、E5fed4ef99611、E2844f0ad2105、Ebaa2bc99aa3d、Eb5d9bc1c23fa、E163770b20799、Ed32125b94417、E1b800aaed003、Ed9b5d8e61eef、E7dd53540eed3、E523589e614a2、E3b37acbec13d 理由:腳本逐行核過,45 筆命中的是帳本裡 `token` 欄的 `CANARY-` 隨機識別碼,另 2 筆(E523589e614a2、E3b37acbec13d)是 r8 證據檔裡 `secret:` 開頭的指紋雜湊,都不是密鑰。
- 誤報: Ea63315325eeb 理由:該行是 `with open(...)`,檔案會自動關閉。
- Efd5da2dd1c6e、Ec13ee3166176(事件迴圈、並行):不適用,這次沒有 async 或執行緒。
- E876b46d7022a(外部呼叫):補抓仍帶逾時上限與 `GIT_TERMINAL_PROMPT=0`,本次只多一個 `-c` 參數。
- Eec3e726527a6(記憶體):子模組編號從讀取清單扣掉,沒有新增讀入量。
- Ef346573f6e5f(熱路徑):`links` 與 `ask` 都是對 `marked` 線性掃一次,沒有新增 git 呼叫。

**角色卡:**
- be-api-compat:材料第一行格式沒改,舊材料照樣讀得懂。
- be-authz:沒有端點;清理前有核對目錄擁有者,但沒有測試(見 F2)。

席位暫存目錄已用指定的字面指令刪除。
