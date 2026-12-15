severity: minor

### A1 無副檔名的檔名比對太寬,別的檔或一般字會被附成這支檔的旁證
severity: minor
blocking: 否
引句:「整字=「檔名加副檔名」前面不接英數、底線、減號、點,後面不接英數、底線、減號;」
依據: repro: 直接套 `_choice_layer_src_mentions` 的比對式(非 twin 分支),檔名 `LICENSE`(repo 內唯一、沒有登記的家)
```
'本專案採 MIT LICENSE 授權' True
'見 LICENSE.md' True
'LICENSE-APACHE' False
'MYLICENSE' False
```
1. 函式註解說「整字」是檔名加副檔名,但後置條件 `(?![A-Za-z0-9_\-])` 放行 `.`。
2. 沒有副檔名的檔(repo 內有 `LICENSE`、`pre-commit`、`pre-push`、`post-commit`)會把筆記裡的一般字當成提到這支檔。例子是「MIT LICENSE 授權」和「LICENSE.md」。
3. 這類檔通常沒有登記的家節點,於是任何內文出現這個字的 system 筆記都會被附成「內文提到這支檔」的旁證。
4. 影響偏小。旁證標了可信度低,`basis_mention` 引用時會先問人,不會被悄悄收下。
5. 所以只是旁證品質問題,不會讓判層出錯。
6. 若要收緊,後置條件改成不接 `.` 加英數,或要求檔名帶副檔名才走比對。

### 逐題收件(本案特定鏡頭)的檢查結論,沒找到會壞的輸入
- **壞題連累別題:**
  - `_choice_layer_sift` 逐筆驗,非物件、缺欄位、不在清單的鍵都只退那一筆。
  - 同一個鍵出現兩次時,兩筆都退並合成一行,各自的筆數也算進退回總數。
  - `cites` 只讓合格的筆讀到。`_choice_layer_item_errs` 已不再有 `seen` 參數,repo 內沒有別的呼叫端還傳它。
- **壞題被默默收下:** 退回的全部逐行列出,沒有筆數上限。部分收下回傳 1,一筆都沒收回傳 2。
- **退件後重交:**
  - 重交整份時,已記過的一筆會因 `(judgment_sha, deps_sha)` 跟帳上最後一筆相同而跳過,不重複寫事件。
  - 撤回事件的 `judgment_sha` 是空字串,撤回後重交不會被誤判成相同,會照寫。
  - 計劃改過造成 `deps_sha` 不同時,也會照寫。
  - 重交較舊清單的判讀會成為帳上最後一筆。這是舊行為,不是這次新增。
- **舊帳讀進新程式:**
  - 舊清單沒有 `mention` 欄,驗形用 `v.get("mention", False)`,可以讀。
  - 舊放行紀錄沒有 `clause_confirmed`,`is False` 不成立,不會被標成「找不到確認」。
  - 整條放行在放行檔裡寫的是逐行的 `choice:` 鍵,舊路徑讀到會當成逐行放行。這是設計,而且 `_lint_waivers_split` 會把它分到選擇點那一份。
  - `ck_waive` 多出的 `clause`,在舊帳上是 None,會走 `row` 分支,不影響乾節點候選。
  - `_GOV_FIELD_TYPES` 新增的 `clause` 是 str 或 None,`clause_confirmed` 是 bool 或 None。我查了 repo 裡 `"clause":` 的寫端,沒有別的帳用不同型別的同名欄位。
  - 整條放行的 `okd` 是 bool,不會因型別被 gov 丟掉。
- **檔名找筆記:**
  - 有家節點時只用家節點,不會去找 mention。
  - 作廢的 system 筆記由 `_NODEHOME_HOME_STATUSES`(doing、done、stale)排除。
  - 被 `[status:superseded]` 標掉的條目,`_choice_layer_home_secs` 不收。
  - `foo.py` 對 `data.py`、`foo.pyc`、`LICENSE-APACHE` 這類一部分重疊的情況,前後置條件擋得住。
  - 兩支同名檔時改認完整相對路徑。
- **補充說明(不算缺陷):** 整條放行的 `clause_confirmed` 是放行當下的快照。之後有人補了確認,doctor 和 `lint-waive --list` 仍會一直標「找不到確認紀錄」,`--ack` 也不會清掉。程式註解說這是故意的,只是提醒,不影響擋不擋。

最高等級:minor
