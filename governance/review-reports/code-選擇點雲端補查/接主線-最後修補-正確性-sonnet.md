severity: minor

### F1 訊息上那句補齊指令沒寫遠端名,有幾種設定照做後仍缺物件,而且指令回報成功
severity: minor
blocking: 否
file: `scripts/lumos:115687`
引句:「_CHOICE_CI_REFETCH = "git fetch --refetch --no-filter"      # 少了 --no-filter 會沿用部分複製原本的過濾條件,照做還是缺」
依據: repro: 下列指令。

`$R/src` 是臨時來源庫,有 `main` 和另一條 `other`,`other` 多一支檔。`$R/lone` 是一個無關的庫。`UP="git -c uploadpack.allowfilter=true upload-pack"`,因為本機只寫庫內設定時過濾沒生效。

```
new(){ n=$1; shift; git clone -q --filter=blob:none --no-checkout -u "$UP" "$@" "file://$R/src" $R/$n; o=$(git -C $R/$n remote); git -C $R/$n config remote.$o.uploadpack "$UP"; }
miss(){ git -C $1 rev-list --objects --all --missing=print | grep -c '^?'; }
new d1; git -C $R/d1 fetch -q --refetch; miss $R/d1; git -C $R/d1 fetch -q --refetch --no-filter; miss $R/d1
new d2; git -C $R/d2 remote add mine file://$R/lone; git -C $R/d2 config branch.main.remote mine; git -C $R/d2 config branch.main.merge refs/heads/main; git -C $R/d2 fetch -q --refetch --no-filter; echo "rc=$? 缺 $(miss $R/d2)"
new d4 -o upstream; git -C $R/d4 remote add fork file://$R/lone; git -C $R/d4 update-ref --no-deref HEAD refs/remotes/upstream/main; git -C $R/d4 fetch --refetch --no-filter; echo "rc=$? 缺 $(miss $R/d4)"
new d5 --single-branch; git -C $R/d5 fetch -q origin other:refs/remotes/origin/other; miss $R/d5; git -C $R/d5 fetch -q --refetch --no-filter; echo "rc=$? 缺 $(miss $R/d5)"
```
```
d1:舊寫法後缺 3,新寫法後缺 0
d2(目前分支追蹤另一個遠端,缺的在 origin):rc=0 缺 3
d4(游離 HEAD,兩個遠端都不叫 origin):rc=0 缺 3
d5(單一分支複本,另一條線是另外抓進來的):前缺 3;rc=0 缺 1
```

哪些輸入照做仍補不齊:
- **分支追蹤別的遠端**:目前分支追蹤的遠端不是缺物件的那個,例如追蹤自己的分叉、主線在另一個遠端。不帶遠端名的 fetch 抓錯地方。
- **遠端不叫 origin**:游離 HEAD、有多個遠端且沒有上游時,同樣沒補到。
- **單一分支複本**:`--refetch` 只重抓 refspec 涵蓋的分支,另外抓進來的那條主線仍缺。這一種即使補上遠端名也補不到。

後果是人照 `_choice_ci_lost_text`、`_ChoicePushRun.declared`、`_also_mains_keep` 印的那句做完,rc=0,重跑仍是同一個「歷史沒取完整」。前兩句還有「在有完整歷史的地方查」這條退路;`_also_mains_keep` 那句只寫「取得完整的歷史再跑」。

同一支程式的 `_git_missing_report`(`scripts/lumos:127526`)給同一類指令時會帶遠端名。雲端流程固定用 origin,不受前兩種影響。

歸因:這次修補把 `--no-filter` 補對了,也消掉了最常見的失敗(d1)。沒寫遠端名是原句就有的,這次沿用。

## 查過而沒有問題的項目

1. **「少一個參數」改得對,三處一致**
   - `_also_mains_keep`、`_ChoicePushRun` 的主線設定讀取失敗、`_choice_ci_lost_text` 三處都改用同一個常數 `_CHOICE_CI_REFETCH`。
   - `scripts/lumos` 裡其他的 `--refetch` 只有 `_git_missing_report` 一處,本來就帶 `--no-filter`。
   - 計劃筆記沒有提到這句指令。

2. **兩處 `zip(strict=True)` 換掉後結果相同**
   - **`_choice_generated_known`**:`_nodehome_cat_blobs_capped` 只回 `None`(前面已擋)或長度等於 `specs` 的清單,所以原本的長度例外走不到。清單裡的 `None` 照舊略過,順序不變。
   - **`_choice_ci_seen_mains`**:`forks`、`names` 都由同一個 `mls` 生出,長度必然相等。我列舉 1023 組輸入比對舊、新寫法,包含 `forks` 為空清單、重複鍵、跟前半段字典重鍵,差異 0 組。反向走訪、`mls[0]` 最後寫入而勝出、鍵的插入順序都不變。
   - 改寫的理由屬實:`t_lumos_no_zip_strict_for_py39` 禁止主程式出現 `zip(..., strict=)`。

3. **新考題抓得到舊寫法**
   - 舊訊息「git fetch --refetch 補齊」符合考題的正規式,執行後缺的物件仍是 3 個(上面 d1),接著又把 origin 斷開,所以斷言會紅。
   - 我沒有實跑考題本身,這是用等價的 git 指令加讀測試碼推演。
   - 考題只走到三處訊息中的一處。另外兩處靠共用常數,沒有各自的斷言。

4. **還原假函式沒有讓斷言變鬆**
   - `_cs_run` 的 `patch` 在呼叫 `go` 之前就套上,執行期間用的仍是同一個 `raw`,三條斷言沒變。
   - 差別只在跑完會在 `finally` 換回原函式。

5. **清冊補登記的理由屬實**
   - `_choice_ci_judge` 讀到 `LUMOS_SKIP_CHOICE` 就印 ✗ 並擋下,不是略過。
   - `t_choice_ci_no_skip_no_write` 最後一條用沒有問題的提交加上這個變數,要求 rc 為 1 且訊息含「拿掉」。拿掉這道判斷,該提交會通過,考題會紅。

臨時目錄 `/tmp/lumos-seat-work/code-選擇點雲端補查/m2` 已用指定的那一行刪掉,repo 沒有改動。實驗中有一支對空庫的 `git fetch` 卡住,我按行程編號停掉了自己開的那兩個行程。

最高等級:minor
