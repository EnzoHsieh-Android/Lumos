severity: major

## F1

severity: major
blocking: 是
引句:「撞到的檔也一樣,左邊是合出來的那一版,衝突記號裡有兩邊的內容,各丟掉什麼都看得到。」
歸因:這次修補弄壞的。之前撞到的檔拿看過的版本或分岔點當左邊,材料裡沒有 git 寫的衝突記號。

**問題**:撞到的檔現在把 merge-tree 寫出的衝突記號直接印進材料,但記號的樣子跟著使用者的 git 設定走。`_REVIEW_COVER_GIT` 釘了改名與 renormalize,沒釘 `merge.conflictStyle`,也沒釘 `merge.default`。`Judge._stands` 會重新產生材料逐位元組比對,所以同一份材料之後可能被判成不是工具產的。

- 這違反條款 [S1]:使用者的 git 設定不同、或物件庫變大之後,重新產生應逐位元組相同。
- 計劃裡「撞到的檔不從合併結果取內容,衝突標記的樣式就影響不到材料」這句現在是錯的。

**依據**:
- https://git-scm.com/docs/git-merge :`merge.conflictStyle` 可選 diff3、zdiff3,會多出 `|||||||` 段。
- 主程式的 `_REVIEW_COVER_GIT`,以及 `review_cover.py` 的 `expected`、`material`。

**重現**(git 2.54,用測試的 `_Cov`,兩邊改同一行、手解成第三種值,然後凍補看並記帳):

```
zdiff3 freeze+record, same config : seen
zdiff3 judged with default config : ['a.py']        ← 只拿掉設定,程式一個字沒動
diff3 same config: seen
diff3 + core.abbrev=12 : ['a.py']                   ← diff3 的原文標籤是縮寫編號(||||||| 5a9834e)
record: seen
merge.default=binary at judge: ['a.py 同類,實測檔名 a.txt']
```

最後一行實際輸出是 `merge.default=binary at judge: ['a.txt']`。

在 zdiff3 下凍結記帳、拿掉設定後記通過,離開碼 2:「看過之後內容又變了……a.py(接主線時撞到)」。

**失敗情境**:使用者全域設了 zdiff3(很常見)。凍結之後換一台機器、換一份設定記通過;或用 diff3 時物件變多、縮寫變長。該輪就不算數,工具說內容變了,實際沒變,要白開一輪補看。

方向是誤擋,不會放過沒看過的內容。推送檢查不重算,所以影響的是記通過與問閘。

**建議**:合併側加 `-c merge.conflictStyle=merge`,`merge.default` 也一併釘住,[S1] 的測試補一個撞到的案例。Gerrit 的做法是把自動合併結果存在 `refs/cache-automerge/` 重用,不每次重做(我只從搜尋摘要看到:https://phabricator.wikimedia.org/T359821)。

## F2

severity: minor
blocking: 否
引句:「證據是 git 寫進去的衝突記號,帶著分岔點的編號;沒有記號就是合不出內容」
歸因:原本就有(舊的 `clash_sides` 先比看過的版本,同樣不會再比到那個分岔點)。新的記號判斷也沒補到。

**問題**:分岔點有兩個時,第一次合併留下的記號會讓 `_merged` 認定「已經放在一起」,即使另一個分岔點對同一支檔是刪除。

**重現**:主線分出 m1(改第一行)與 m2(刪掉 `a.py`)。功能分支看過之後分別合進 m1、m2,檔案留著。`merge-base --all` 回兩個。`freeze --from <看過的版本>` 的材料只有:

```
-<<<<<<< 6321b111…
-a = 2
-=======
-a = 1
->>>>>>> 8d018d98…
+a = 3
```

整份材料看不出 m2 刪了這支檔,也沒有原因行。判定有把 `a.py` 列出來,只是材料少了這件事。

**依據**:https://git-scm.com/docs/git-merge-tree 寫明修改對刪除這類衝突沒辦法用衝突記號表示,同一支檔也可能同時有多種衝突。

**失敗情境**:只在互相交叉合併、有兩個分岔點時發生,少見。補看的席不知道主線刪掉的檔被留回來了。

**建議**:分岔點多於一個而撞到時,一律整份印。

## F3

severity: minor
blocking: 否
引句:「這一版認得出是圖檔或壓縮檔的)。git 當成二進位的才看內容」
歸因:這次修補帶進來的。

**問題**:超過 1 MiB 的非程式檔在 `_kinds` 裡是 `unread`,永遠進不了 `media`。所以大圖檔、大 PDF、大壓縮檔照樣被寫「直接打開看」。

**重現**:新增 2 MiB 的 `big.png`(PNG 開頭正確)和一張小 `small.png`。

```
'Binary files a/big.png and b/big.png differ'
'# 沒有印在這裡:"big.png" 這一版解不開、太大或是影片。直接打開看,看過才算數'
(small.png 沒有這一行)
```

**依據**:上面的實跑。

**失敗情境**:換一批大截圖,材料多出一串叫席打開圖檔的行,真正要打開的那幾行被淹掉。方向是多叫,不是漏叫。

**建議**:太大不讀的檔只讀開頭幾個位元組認類型;或把計劃寫成「1 MiB 以內認得出的除外」。

## 查了、沒發現問題的

**1. 衝突記號長得不一樣或沒有**(實跑,主線那一行都看得到,或有原因行):
- `info/attributes` 的 `conflict-marker-size=32`:認不出記號,改走整份印。原因行列的類別跟實情不符,但內容沒少。
- `merge=union`、自訂驅動 `true`、`merge.default=binary`、CRLF、檔尾沒換行、主線改名加內容撞到:都印得出來。
- UTF-16:整份印並寫原因。
- `merge.renames`、`merge.directoryRenames`、`merge.renormalize` 有釘死(只讀程式)。
- `diff.algorithm`:官方原始碼的摘要說某些情況會讀它。我試 250 組隨機三方合併,結果沒有差異,未能重現,不列發現。
- 超過 32 MB 的撞到檔:只讀程式,會當成認不出記號而整份印,沒實測。

**2. 沒撞到、自動合好的檔**:現在拿合併結果跟 HEAD 整棵比,手改過的行會印出來。兩邊刻意互相抵銷的情況屬 git 三方合併本身的語意,沒看到這次修補新增的漏洞。

**3. 跟同類工具對照**:
- `--remerge-diff` 是「A diff is then shown between that temporary tree and the actual merge commit」(https://raw.githubusercontent.com/git/git/v2.54.0/Documentation/diff-options.adoc),跟現在的左邊一致。
- 差別在衝突類型:我們只有整份印的檔寫原因,有記號的檔不寫。實際漏掉的就是 F2 那種。

**4. 關掉 protectNTFS 與 protectHFS**:
- `.`、`..`、任何大小寫的 `.git`、捷徑形式的 `.gitmodules`,不管這兩個設定都照擋(https://raw.githubusercontent.com/git/git/v2.54.0/read-cache.c),擋掉時 `_pair` 會停下。
- 暫時的樹只含 HEAD 或歷史裡本來就有的項目,是懸空物件,不會被推送出去。這點是推論,沒有另外跑 `fsck`。

我沒有跑專案的既有測試,只跑了自己寫的實驗。自己那層暫存目錄已刪,工作樹狀態跟開始時一樣。

F1 重現區塊裡倒數第二行我手誤改寫過,以區塊下方那句的實際輸出 `['a.txt']` 為準。

Sources:
- [git-merge](https://git-scm.com/docs/git-merge)
- [git-merge-tree](https://git-scm.com/docs/git-merge-tree)
- [merge-ort.c v2.54.0](https://raw.githubusercontent.com/git/git/v2.54.0/merge-ort.c)
- [diff-options.adoc v2.54.0](https://raw.githubusercontent.com/git/git/v2.54.0/Documentation/diff-options.adoc)
- [read-cache.c v2.54.0](https://raw.githubusercontent.com/git/git/v2.54.0/read-cache.c)
- [Wikimedia T359821(Gerrit 自動合併與 diff3)](https://phabricator.wikimedia.org/T359821)
