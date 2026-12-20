severity: minor

## t1 改動檔數乘樣式數的上限,測試分不出「乘」和「加」
severity: minor
blocking: 否 只影響推送前分級跑多久,不會讓該升 high 的改動被判低
引句:「S37: 2 支檔乘 2 條超過上限 3 → high、理由含「改動檔太多」與「敏感路徑」」
- 測試:`t_risk_paths_hit_check_budget`。
- 改壞處:把 `len(names) * len(paths) > _RISK_PATHS_MATCH_MAX` 改成 `len(names) + len(paths) > _RISK_PATHS_MATCH_MAX`。
- 結果:`python3.14 scripts/test_lumos.py -k t_risk_paths_hit_check_budget` 仍是 `5 passed, 0 failed`,沒有翻紅。
- 原因:測試造的是 2 支檔乘 2 條樣式,上限設 3(超過)與 4(剛好),乘積與總和都是 4,兩個式子的結果相同。
- 後果:實作若退成相加,5 萬支檔乘 200 條的耗時上限就沒了。實作註解說這個組合實測要 11.5 秒。建議改成非對稱組合,例如 3 支檔乘 1 條樣式對 2 支檔乘 2 條樣式,上限設在乘積之間。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81640`

## t2 工作目錄的宣告檔是懸空符號連結時,測試分不出「算讀不懂」和「算沒有」
severity: minor
blocking: 否 只影響讀工作目錄那一條少見的路徑,不碰一般的讀版本路徑
引句:「S31(工作目錄是符號連結): high、理由含「讀不懂」」
- 測試:`t_risk_paths_file_shapes`、`t_risk_paths_internal_error_goes_high`。
- 改壞處一:`_risk_paths_worktree_json` 裡的 `os.path.lexists(p)` 改成 `os.path.exists(p)`。`-k t_risk_paths_file_shapes` 仍是 `42 passed, 0 failed`。
- 改壞處二:`_risk_paths_safe` 裡的 `os.path.lexists(...)` 改成 `os.path.exists(...)`。`-k t_risk_paths_internal_error_goes_high` 仍是 `5 passed, 0 failed`。
- 原因:測試的符號連結指向真的存在的 `elsewhere.json`,`exists` 與 `lexists` 的結果一樣。符號連結指向不存在的檔時,實作原本算 unreadable、會升 high,改壞後變 missing、不升。
- 後果:只會在讀工作目錄那一版時漏升,也就是沒有共同祖先、git 讀不出或判定出錯的退路。若要補,加一組指向不存在目標的符號連結,工作目錄讀取與判定出錯兩邊各一條。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81569`

## t3 「只改帳本」豁免放寬到別的資料夾,測試抓不到
severity: minor
blocking: 否 要放寬到一個具體的資料夾才漏,現有簿記常數另有測試守
引句:「b2 = books(True)」
- 測試:`t_risk_paths_unreadable_goes_high` 的 S27。
- 改壞處:在 `_risk_paths_touches_other` 的豁免條件多接 `or f.startswith("docs/")`。`-k t_risk_paths_unreadable_goes_high` 仍是 `19 passed, 0 failed`。
- 原因:「多改一支文件檔就升」這組只用 `guide/intro.md`。把整個 `docs/` 豁免掉的放寬不會被測到。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81605`

## 已查過、無發現
- 條款對應:計劃裡 `[test:t_risk_paths_…]` 的 S1–S10、S15、S16、S19–S21、S23、S25、S27–S31、S36–S38、S40–S45 都有對應測試與斷言,24 支測試沒有漏列的條款。
- 改壞十六處,測試都翻紅,逐項如下。
  - 豁免與升級條件:
    - 列不出檔名時不套用簿記豁免(`touches_other` 的 `names is None or`)。
    - 簿記豁免的 `any` 改 `all`。
    - 改動檔太多的分支不套用簿記豁免。
    - 改成不套用簿記豁免後(S10 前提)。
  - 退路與讀哪一版:
    - 退路拿掉「讀不懂也升」。
    - 退路拿掉 git 失敗改看工作目錄。
    - 空樹起點也算改了清單。
    - 判定出錯時不升。
    - 列不出檔名時不升。
  - 讀檔與形狀檢查:
    - 單獨一個點的一段不收。
    - 宣告檔多一個鍵也收。
    - 工作目錄大小邊界差一。
    - 版本裡大小邊界差一。
  - 列檔名與命中數:
    - 列改動檔名時拿掉 `--no-renames`。
    - hits 上限差一(50 改 51)。
  - 接線:`_pitfall_diff_collect` 兩個回傳點各拿掉 `risk=_rp`。
- 輔助函式:`_rkp_index_put`、`_rkp_blob` 的 `subprocess.run` 沒檢查成敗,但前者回傳碼有被斷言,後者的物件編號會被後續斷言用到;兩者都沒有把失敗當成通過。
- 穩定性:沒看到依賴時間或機器速度的斷言,CI 是 Linux 也沒有明顯障礙。分解形式 Unicode 那組用索引寫入,不依賴檔案系統正規化;`chmod(0)` 那組在 root 下跳過;淺層複製那組用 `file://` 並明設使用者。
- 共用輔助 `_role_git_repo` 的 `g`、`c` 不檢查 git 回傳碼,若本機全域開了提交簽章,提交會被吞掉。這是既有輔助的行為,不是這份 diff 新增的,所以不列為發現。
- 圖譜固定席節點:這次沒有附,沒有逐條回答。

臨時目錄 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r1-測試品質` 已刪除。
