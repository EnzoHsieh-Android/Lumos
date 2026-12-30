severity: minor

這輪只找到 3 條小問題,沒有 blocker 或 major。第四輪修的三組,修後版本上我跑的 6 支相關測試全綠(65 項通過、0 失敗)。我沒有跑整套,也沒有在修前版本跑這些測試。

## F1
severity: minor
blocking: 否
引句:「if clear[0] and kinds[-1] == "bin":」
依據: repro: `python3.14 exp2.py after` 與 `python3.14 exp2.py before`。暫存 repo:main 上 20 個 `img/N.png` 是 LFS 指標文字,分支換成各 900 KB 的 PNG,再跑 `lumos code-loop freeze`。腳本在我的暫存目錄,已隨目錄刪除。
```
after  A rc 0 bytes 41469990 lines 70912   (93584c161)
before A rc 0 bytes 10347 lines 241        (bae61490d)
```

位置:`scripts/review_cover.py:257`。

- **失敗情境**:舊版是文字(LFS 指標、空的佔位檔),新版是 1 MiB 以內的真圖檔。現在整張圖會用 `--text` 倒進材料。
  - 20 張圖的材料有 41 MB、7 萬行,切包也只是分派二進位亂碼。
  - 這些材料還會當卷證提交進 git。
  - 空的 `logo.png` 換成 1 MB 二進位時,材料是 2.3 MB、4002 行。
- **跟條款的關係**:S7 寫「真的二進位檔應只列檔名」。計劃內文另寫「新版在 1 MiB 以內就算解不開也照印」,兩句在這個情境下衝突。
- **為何只評 minor**:這是有寫明的取捨,不會讓判定放錯行,情境也不常見。
- **建議**:新版開頭認得出是 PNG、JPEG、PDF、zip 這類時,照舊只寫「打開看」那一行。
- **歸因**:有證據的修復回歸(修前 10 KB,修後 41 MB)。

## F2
severity: minor
blocking: 否
引句:「不然加一個空字元就能讓新加的內容不見,只剩舊的被刪掉。」
依據: repro: `exp2.py` 的 C 案。先提交一版在 `Makefile` 加 `\xa4\xa4\0`,當作已看過;再加 `curl evil.example`,然後 `code-loop freeze --from <看過的版本>`。
```
after  C curl in material False
before C curl in material False
材料本文只有:Binary files a/Makefile and b/Makefile differ
```

位置:`scripts/review_cover.py:243-257`。

- **失敗情境**:這次修的保護只在「舊版看得懂」時有效。補看或複看時,舊版就是已經帶空字元的那一版,兩邊都算看不懂,之後新加的指令不會印進材料。
- **為何只評 minor**:輸出會列出 `Makefile` 並叫席直接打開看,不是默默漏掉。計劃只寫了「一開始就看不懂的非程式檔」這個限制,沒寫增量輪也一樣。
- **建議**:在計劃的限制那一條補上增量輪這個情況。
- **歸因**:有證據的原有漏查(兩版結果相同)。

## F3
severity: minor
blocking: 否
引句:「self.git(*_PLAIN_INDEX, "update-index", "-z", "--index-info", data=b"".join(rows), env=env)」
依據: repro: 把 host.git 換成回傳 128 的假物件,呼叫 `Tree.git(*_PLAIN_INDEX,'write-tree','--missing-ok')`,再跑 `stop_say`。
```
('git 做不下去(git -c:fatal: unable to write object)', '照 git 的訊息修好(權限、磁碟空間、壞掉的物件)再跑一次')
```

位置:`scripts/review_cover.py:91` 與 `:236-237`。

- **失敗情境**:`Tree.git` 用 `args[0]` 當指令名。新增的兩個呼叫第一個參數是 `-c`,所以磁碟滿或物件庫唯讀時,訊息(含逾時訊息)只會說「git -c」,看不出是哪一步壞了。
- **歸因**:有證據的修復回歸。修前沒有帶 `-c` 開頭的呼叫,這是讀兩版程式得出的,沒有在修前版本實跑。

## 回答三問

**① 原問題修好了嗎**(依 `r4-fix.json` 的分組;我沒有讀上輪席報告)

| 分組 | 修後的行為證據 | 修前 |
|---|---|---|
| G1 檔名不進 git 指令 | `t_cover_freeze_file_becomes_folder` 8 項、`t_cover_freeze_odd_index_settings` 6 項、`t_cover_freeze_prints_every_judged_file` 8 項、`t_cover_freeze_skips_records` 10 項通過 | 未跑,未判定 |
| G2 新版解不開也照印 | `t_cover_freeze_mixed_sides` 15 項通過。限制見 F1、F2 | 除 F1、F2 兩案外未跑 |
| G3 同名撞到的檔要列出來 | `t_cover_judge_same_name_clash` 18 項通過(git 2.54.0),含記通過被擋、補看後算看過 | 未跑,未判定 |

**② 有沒有弄壞別的或夾帶無關改動**
- 弄壞的部分是 F1 與 F3。
- 差異裡的程式、測試、筆記與錨點指紋都對得上這三組修正,沒看到無關改動。
- 補看完之後,看過的版本就是 HEAD,不需要再合主線,讀程式判斷不會卡在反覆擋下。rename/rename 與 modify/delete 衝突我沒有實跑。

**③ 新檔**:這一輪沒有新增程式檔。

## 證據包與表態逐筆

- **E63c47225054d(資源,`scripts/lumos:102643`)**:誤報: E63c47225054d 理由:檔案是用 `with open(...)` 開的,各條路徑都會關。
- **Efd5da2dd1c6e(py-eventloop)、Ec13ee3166176(py-parallel)**:誤報: Efd5da2dd1c6e, Ec13ee3166176 理由:沒有 async 或執行緒;併發類在本 repo 判範圍外。
- **E876b46d7022a(py-external)**:新的兩個 git 呼叫走原有的 `_lens_git_dl`,有逾時。暫時目錄用 `with` 清掉。
- **Ef346573f6e5f(py-hotpath)**:沒看到問題。每次 `_print` 會多開幾次 git,次數固定,不隨檔數增加。
- **Eec3e726527a6(py-memory)**:索引列與差異輸出都整份放在記憶體。平常不大,F1 的情境會放大。
- **秘密掃描**:證據包標「沒檢查」,我也沒有另外掃。

## 固定席筆記與角色卡

- **design-loop 的合約(處置閘第五步)**:只管設計審,這次沒動到。
- **lumos-cli-read(search 濾掉 superseded)**:沒動搜尋。
- **測試假綠形態的合約**:這次的新測試有前置斷言(例如確認 git 真的改了名),不違反。
- **其餘固定席(事故、RISK、家節點)**:改動限於凍結材料與判定這一支,加上兩句提示文字和指紋常數,沒碰到它們描述的行為。
- **be-api-compat**:材料格式仍標 v1,但產生規則改了,用舊規則凍的材料會判「重新產生不一樣」,要重凍。功能還沒生效(12-29),所以不列為發現。
- **be-authz**:沒有端點,不適用。

## 沒驗的範圍

整套測試、Windows、SHA-256 repo、部分複製(partial clone)、git 2.38 到 2.53 都沒驗。

我的暫存目錄 `/tmp/lumos-seat-work/code-記通過認看過的內容/正確性-sonnet` 已刪除,原 repo 只做唯讀查看。
