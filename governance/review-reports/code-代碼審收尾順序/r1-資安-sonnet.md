severity: minor

## 結論

沒有能直接利用的洞。唯一的一條 minor 是推論,還有三條想攻擊但沒攻下來的路,寫在「已看,無」裡。

鎖檔 `…/dispatch-lens/bf804b39…json.warming` 不存在,不用處理。

### F1 掛鉤提醒句會把被推分支名原樣印給 AI
severity: minor
blocking: 否

- 推論:攻擊者不在這條路徑上,四件只能補到「若有人把含指令的分支名推給使用者」。
- 誰:取得分支命名權的人,或使用者推送時用到他命名的分支。
- 從哪裡:`git push` 的 stdin 推送行裡的 ref 名。
- 送什麼:`refs/heads/<一段不含空白的中文指令字樣>`,而且被推的 sha 不等於目前簽出。
- 拿到什麼:新增的簽出與被推版本不同提醒,把 `$_rref` 原樣 echo 到 stderr,讓 AI 讀到攻擊者可控的短文字。
- 為什麼只是縱深:
  - git 的 ref 名不允許控制字元和空白,所以不能帶終端跳脫碼,也寫不成長句。
  - 句子只用 echo,沒有 eval 或 shell 插值。
  - 掛鉤其他地方(`pp_record_block` 等)本來就印 ref 名。
  - 被推的是使用者自己下的推送。
  - 要收斂可以對 `$_rref` 套掛鉤端已有的清洗,或截斷長度。
- 引句:「提醒:目前簽出 ${_PP_HEAD:0:8},被推的 $_rref 是 ${_lsha:0:8};簽名與測試讀工作目錄」
- 佐證:`scripts/hooks/pre-push:403`

## 已看,無

**①提示注入**
- 過期原因句點名的檔名:走 `_kill_esc` 跳脫、最多列 5 支。分支名走 `_esc_clean(…,80)`。
- 收尾順序提示是靜態字串。
- 回頭重讀印出的報告路徑由項目檔路徑推出來,內容不含自由文字。

**②讀寫與執行越界**
- reread-record 預設讀報告:只讀 `<項目檔>-report.md`,不寫檔。
- 同一份材料指紋對應同名報告,範本版本與引句核對照舊,沒有新的越界讀寫。
- 本次新增程式沒有新的 shell 插值,測試檔沒有真憑證,`FO_PR_FAIL` 只在測試包裝腳本裡。
- 掛鉤執行 `$GRAPHCTL` 的信任模型沒變。
- `--push-remote`/`--pushed-ref` 一律加引號,放在 `refs/remotes/…` 前綴後面,不能注入 git 旗標。

**③非刻意繞過(逐項走過)**
- 範圍起點(`pp_block_range_for` 與 `_push_range_start`)
  - force-push:舊值本機找不到,照舊從空樹算,沒變窄。舊值找得到但已分岔且分岔點是舊值祖先,仍用 `舊值..頂端`,跟改前相同,不是新洞。
  - 合過主線再推:起點變成合進來的主線頂端,分支自己新增、含 merge 衝突解法的內容全在樹差裡,不會漏。
  - 新分支首推、一次推多個 ref:主線候選會跳過「就是這次被推的那條」,所以 main-direct、`feature:main` 都不會把自己當主線。
  - 只有 develop 的 repo:找不到主線,走遠端舊值,沒變窄。
  - 推 URL 當遠端:帶遠端名的候選查不到,只剩本機 upstream 候選,會偏寬,不會放過。
  - 頂端已在主線祖先上時範圍為空:代表沒有新內容,不是繞法。
  - 分離 HEAD:本機 `_codeloop_default_range` 退回舊路徑。
- `carried_from`:
  - 段身分是 sha256(檔名、材料原文、列清單、出現序號),別的分支的票只對得上同一份材料。
  - 後備只在目標分支「整段沒有票」時才用,對不上就是缺票,照樣擋。
  - 寫入時要求來源分支有表態紀錄,弱但夠用。
  - 只跟一層,不會連環追下去。
  - 沒有「沒人盲判過的材料拿票過關」的路。

## 看過的檔

- 程式與掛鉤:`scripts/hooks/pre-push`、`scripts/lumos`(push-range、`_codeloop_default_range`、`_kt_bj_read`、`_disp_carried_from_apply`、`_finish_order_hint`、`_codeloop_record_valid_ex`、reread-prepare 與 reread-record、`_kt_sit_shift_evidence`)。
- 測試:`scripts/test_lumos.py` 新增段,已掃過命令拼接與憑證關鍵字。
- 手冊:`skills/lumos-code-loop/SKILL.md`、`skills/lumos-project-notes/commands/06-代碼審與推送.md`(只讀掃過,是文字說明)。
- 筆記與設定:`.lumos/lint-waivers.json`、Issues 與 Projects 與 Systems 與 Verification 的新增或修改筆記。
- 卷證與帳本:`governance/replay`、`governance/review-reports/design-代碼審收尾順序/*`、`docs/.canary-log.jsonl`、`docs/.governance-log.jsonl`。後面三類(筆記設定、卷證帳本、手冊)只掃檔名與關鍵字,沒有逐行讀。

總結:整份最高等級同檔首那一行(F1,推論)
