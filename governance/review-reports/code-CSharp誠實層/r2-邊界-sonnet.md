severity: minor

**1. 清單剛好 20 支的邊界沒有測試釘住**
severity: minor
blocking: 否
引句:「more = [f"  另 {len(fs) - _UNSEEN_LIST_MAX} 支"] if len(fs) > _UNSEEN_LIST_MAX else []」
佐證 file: `/Users/enzo/harness/lumos-csharp-port/scripts/test_lumos.py:160482`
- 場景:`t_honest_test_guard_unseen_list_capped` 只用 `cap + 5`(25 支)。把 `>` 改成 `>=`,剛好 20 支時會多印一行「另 0 支」,而 25 支的結果不變,測試照綠。
- 實測(修後版本,未做改壞):我用 21 支加 2 支特殊檔名,共 23 支,輸出是列 20 支加「另 3 支」,正確。「剛好 20 支不印『另』」這條邊界沒有案例保護。
- 注意:這個改壞我只靠讀程式推論,沒有真的改壞再跑測試確認。
- 歸因:有證據的原有漏查。上限和「另 N 支」是這輪新加的,修前版本沒有這一行,所以不是從舊程式回歸;只是這輪新加的邊界沒被測到。

**2. 沒有 merge-base 時,放行小結寫「git 讀不到」,與實況不符**
severity: minor
blocking: 否
引句:「return {"cells": {}, "error": "git 讀不到"}」
佐證 file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:86814`
- 輸入:有 `.cs` 宣告、沒有 main 的單分支 repo,跑 `code-loop check`。
- 走到的路徑:判定走「無 merge-base(fail-open)」,小結多印一行「提醒:沒看的檔算不出來(git 讀不到)」。
- 問題:git 其實正常,只是沒有範圍可算。這輪只對 `mb == HEAD` 那條加了 `kg.on_ok = None`,隔壁「無 merge-base」這條沒有同樣處理。
- 影響:只是提醒,rc 仍放行,所以是措辭不準,不是行為錯。
- 實測:修後版本在 `/tmp` 暫存 repo 上重現了該行(分支 feat 與 w2 都有)。我沒有取得修前版本的對照,所以修前是否也會印,我沒驗證。
- 歸因:未判定。看起來是修前就有的缺口,但缺修前證據。

**三問答覆**
1. 原問題的修復效果:
   - 我跑了修後版本的 `test-guard`(文字與 `--json`)和 `choice-points`,涵蓋以下輸入:23 支 `.cs`、檔名含中文與空白、換行、ESC 控制字元、NFD 的 é。
   - 文字輸出列 20 支加「另 3 支」,`--json` 的 `unseen.files` 全列 23 支。控制字元被跳脫成 `\u000a`、`\u001b`,沒有污染終端。
   - 範圍起點 40 個 0、終點不存在,都回 rc2 並給明確訊息。
   - 這些是修後的行為證據,不是修前後對照。
2. 修補處的相鄰路徑:
   - 三格共用的 memo 有測試釘住「只算一次」(`preps == [1]`)。
   - 逾時、例外和某一格出錯時,三格會共用同一個錯誤。有一個沒釘住的小點:例外路徑下 `memo["prep"]` 沒被存,後兩格會重算,但仍受共用截止時間限制。
   - 副檔名換成 `_TG_SRC_EXTS` 的 `endswith` 行為一致。
   - 設定檔壞掉、空物件、profile 打錯,都走 `_unseen_decl` 回 None,靜默不判,這是設計如此。
3. 同一案例的修前修後:
   - 新發現 1 是修後新增的行為,修前無此行。
   - 新發現 2 缺修前對照,標未判定。

**未驗範圍**:沒有真的跑推送閘去驗「某格逾時時另兩格拿到什麼」,只讀程式確認它們共用 memo 裡的同一個 error;也沒有對二進位和刪除檔做實跑。

總結:最高 minor,共 2 條,blocking 0 條
