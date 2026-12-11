severity: major

審查範圍:`f8849f0e0..bb3fa69b8`。四個鏡頭都看過,其中三個無異常,一個出了 major。

做法如下。
- 照派工詞讀完三包 patch,再回 repo 查證上下文。
- 把 repo 複製到自己的臨時目錄,在複本上改壞程式與跑測試。
- 被審 repo 沒動,也沒帶任何 `LUMOS_SKIP_*`,全程只用 `-k` 子集。
- 暫存目錄已刪(`gctl-run-*` 只刪了確定是我留的那一個)。

### C1 新增的治理事件種類 `evidence-xz` 沒歸類,真的壓過一次之後守衛測試就會紅
severity: major
blocking: 是

- 壓縮成功時,程式用 `_loop_gov_mark(env, lp, "evidence-xz", rel)` 寫一筆治理事件,gate 是 `design-loop`、kind 是 `evidence-xz`。
- 補丁沒有把 `("design-loop","evidence-xz")` 登記進 `LOOP_NOT_CLOSE_EVENTS`(`scripts/lumos:22581` 起)。
- `t_loop_close_kinds_classified` 讀的是真實治理帳 `docs/.governance-log.jsonl`,不是測試用的假帳。
- 它要求審查迴圈的每一組 (閘, 種類) 都在「算關門」或「不算關門」其中一張表裡。
- S9 的測試在假 vault 裡跑,所以現在是綠的。工具鏈本 repo 第一次真的跑 `lumos loop evidence-xz`(本案要解的那個事故情境)後,這個測試就變紅。
- 這個測試在全套測試裡,CI 會因此變紅。
- 最小重現:
  - 在複本的 `docs/.governance-log.jsonl` 末尾附一行 `{"gate":"design-loop","kind":"evidence-xz","hard":false,"nodes":["code-x"],"note":"..."}`。
  - 跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_loop_close_kinds_classified`。
  - 輸出:`✗ ★每一種審查迴圈事件都被歸類過(算關門 / 明確不算)★ 沒歸類的: [('design-loop', 'evidence-xz')]`。
  - 還原那一行後測試回綠,所以這個紅來自這一行,不是環境。
- 計劃筆記 S9 與 `Systems/loop-convergence-recording` 都寫了「記 evidence-xz 事件」,但沒有任何條款或測試提到歸類表。
- 修法:把 `("design-loop","evidence-xz")` 加進 `LOOP_NOT_CLOSE_EVENTS`,並寫明壓縮不是關門。

引句:「+        _loop_gov_mark(env, lp, "evidence-xz", rel)」

file: `scripts/lumos:22581`

### C2 reference.md 步驟 1 仍寫 review-package「等價」,但它沒排除卷證
severity: minor
blocking: 否

- `skills/lumos-code-loop/reference.md` 的〈步驟 1〉開頭仍寫「`review-package BASE HEAD` 或等價 `git diff -U10 BASE..HEAD` 重導向單檔」。
- 下一行的指令已改成帶排除。
- 走 review-package 那條路的人拿到的是沒排除卷證的副本,席位用的材料會跟凍結快照不是同一份。
- 補丁新加的說明只講「不排除的話副本照樣一輪輪長大」,沒講 review-package 這一支。

引句:「`review-package BASE HEAD` **或等價 `git diff -U10 BASE..HEAD` 重導向單檔**(僅需原生 git;review-package 是 superpowers 外掛的 git 薄殼,消費專案無外掛時走等價命令):」

file: `skills/lumos-code-loop/reference.md:45`

### C3 「已有 .xz、讀回驗證失敗」時不刪既有 .xz 的保護沒有測試守住
severity: minor
blocking: 否

- `_evidence_xz_one` 在讀回驗證失敗時只在 `not has_xz` 才刪 `.xz`,避免刪掉原本就在的好檔。
- 我把 `if not has_xz:` 改成 `if True:`,`-k t_evidence_xz` 全部 106 條照綠(`unlink_on_fail_always`)。
- S11 只測「剛寫的 .xz 要刪」,沒測「既有 .xz 加上落盤或讀回失敗」。
- 這是少一份備份,不是丟資料,原檔還在。

引句:「+        if not has_xz:」

file: `scripts/lumos:1799`

### 其餘各鏡頭

- **pitfalls**:`pitfalls-builtin` 共 4 條,全是「open( 有沒有關」,都是誤報。
  - 兩條是 `os.open` 加 `try/finally os.close`。
  - 兩條是 `with open`。
  - `lint-new --diff` 回 clean,兩條 C901 放行與實際函式對得上。
  - 其餘 4300 多條 `lint:ruff` 是既有噪音。
- **條款綁定測試**:各改壞一次,測試都會紅。
  - 改壞的是:最新一輪拒絕、判定輪拒絕、報告與收貨紀錄拒絕、spec_path-only 拒絕、原檔超上限拒絕、原檔指紋比對、記憶體驗證、落盤、讀回驗證、壞帳行拒絕、解碼器記憶體上限。
  - 未知的是:既有 .xz 的上述保護(見 C3)。
- **技能文件與程式一致**:
  - 排除卷證的 `git diff` 與凍結前的 `--raw --diff-filter=d`,在複本上實際跑過,都有效。
  - 計劃〈回退〉腳本照貼在 3MB 的 `.xz` 上跑過,rc 0、解回原檔,可用。
  - 〈舊輪快照怎麼壓〉的順序 ①–⑥ 和程式的拒絕條件一致:最新一輪與判定輪拒絕,對應步驟 ② 先重凍。
  - `canary record` 大檔提醒教的 `evidence-xz` 路徑可照貼。
  - 步驟 ⑥ 寫「判定檔已存在所以帶 `--note`」,在步驟 ② 被跳過、第一次凍結時不成立,但帶 `--note` 不會出錯,屬措辭,不報。
- **圖譜筆記**:`Systems/loop-convergence-recording`、`Systems/pitfalls-code-loop` 與那篇 Issue 所述的行為,跟程式一致(離開碼、後援範圍、上限)。
- **固定席節點**:都不受影響。
  - `lumos-cli-read`、`design-loop`、`bound-tests-gate`、`guard-kill` 等的 ★INVARIANT★ 所綁行為,這份差異沒有碰到。
  - 唯一牽涉的是 `Systems/loop-convergence-recording` 的「迴圈事件要分類」守衛,即 C1。
  - 派工尾端「這次新增的殘留」段標示算不出來。我沒有改動或重問任何殘留決策,也沒有發現第二個代理的情形,這一段沒有可答的內容。

沒做的事:`gctl-run-*` 暫存目錄裡除 `gctl-run-558pie4c` 外,還有幾個 06:27–06:35 的目錄,可能是我的失敗測試留的,也可能是別席的,無法確認歸屬,所以沒刪。

severity: major
