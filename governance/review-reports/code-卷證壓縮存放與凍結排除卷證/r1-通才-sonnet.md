severity: minor

審查範圍:`scripts/lumos`、`.gitignore`、`scripts/test_lumos.py` 與技能文件。我逐 hunk 讀完程式包與筆記包,並追了 `_prov_read`、`_snapshot_read`、`_replay_git_blob`、`_disposal_security_step` 的呼叫端。我在 repo 根跑了 `-k evidence_xz`(106 過)、`-k loop_replay`(31 過)、`-k help`(55 過)、`-k disposal_security_seat`(42 過)和 `-k skill_code_loop`(2 過),全綠。沒帶任何 `LUMOS_SKIP_*`,也沒跑全套。

八個角度逐條找下來,沒有找到能當場翻紅的錯誤行為。下面兩條是查證後留下的小疑點,等級都是 minor。

### C1 `loop next` 的「材料現在不在了」判斷不認壓縮檔
severity: minor
blocking: 否

`cmd_loop_next` 取「最後一個帶 spec_path 的列」,用 `_sp_abs.exists()` 填 `reviewed_spec.exists`。這一帶沒有改成認 `.xz`。

**場景:** 最後一輪沒記 `--spec`,而更早輪的快照已壓成只剩 `.xz`。指令會對還在的卷證印「這個檔案現在不在了」。

**限制:** 代碼審每一輪都記 spec,實際走到的機率低。我沒有造出這個帳來跑,未能重現。

引句:「                                        "exists": _sp_abs.exists(),」

file: `scripts/lumos:26789`

### C2 回放的被動訊息講的是壓縮檔的 blob
severity: minor
blocking: 否

`_replay_file_integrity` 對快照路徑走 `.xz` 後援時,`files[rp]["git_blob"]` 記的是 `.xz` 在 HEAD 的編號。訊息仍寫「可從版控史回復」,但照著取出的是壓縮位元組,不是原內容。

**場景:** 凍結時只剩已提交的 `.xz`、之後 `.xz` 被改。

**後果:** 訊息誤導,但沒有資料損壞。計劃〈回退〉有解回的做法,只是訊息沒指過去。

引句:「                file_bad.append(f"{rp}(內容被動;git blob {str(meta.get('git_blob'))[:10]} 可從版控史回復)")」

## 鏡頭 2:pitfalls 清單
我在指定範圍跑了 `pitfalls --diff --json`。判成高風險,tier 是 high。claims 共 4308 筆,其中 4304 筆是既有的 ruff 雜訊。落在新程式裡的 ruff 只有 `_evidence_xz_scope` 和 `_evidence_xz_one` 的複雜度,已有 C901 放行。

pitfalls-builtin 只有 4 筆,問「檔案 handle 有沒有 with/確定 close」,全部誤報:
- `scripts/lumos:1599`、`scripts/lumos:1606` 是 `_evidence_xz_sync` 的 `os.open`,各有 `try/finally os.close`。
- `scripts/lumos:1744` 是 `with open(xz, "rb")`。
- `scripts/lumos:41649` 是 `with open(xz, "rb")`。

## 鏡頭 3:圖譜固定席
- **canary-record未落盤事件**:不影響。新的大檔提醒放在 `_jsonl_append_verified` 回 0 之後,只多印 stderr,寫帳和離開碼都沒動(S12 測試守著)。
- **lumos-cli-read(search 預設排除 superseded)**:不影響。差異沒碰 search 與濾網。
- **loop-convergence-recording ★RISK★**:有動,只加三條 WHY(壓縮存放、解壓上限、離開碼)。內容與程式一致:快照鍵才後援、報告與收貨紀錄不後援、離開碼 0/1/2。
- **design-loop INVARIANT(處置閘第五步)**:不影響。條款綁定那一步沒動,審材仍要是 `.md` 計劃。
- **bound-tests-gate**:不影響。固定席綁的測試沒被改,新增的是新測試。
- **guard-kill**:不影響。
- **lumos-cli-lifecycle(re-inject)**:不影響。
- **測試假綠形態**:新測試多數附翻紅釘和前置斷言,例如 S3 先斷言上限常數、S5 兩次都走到資安席「✓」行。沒發現第④型。
- **超出上限只列名的節點**:我沒逐篇讀,沒有判斷。

**這次新增的殘留:** 派工附註說算不出。我查了差異,`governance/residual-index.json` 沒有變動,`docs/.governance-log.jsonl` 新增 18 行裡沒有 residual 列。沒有換編號或改字重問的問答,也沒有第二個代理,所以這段答「沒有」。

## 鏡頭 4:八個角度結論
1. **逐行:** 解壓迴圈在一般 xz、上限邊界、補零、第二串流、讀取邊界的情形下都對。`_evidence_xz_one` 各步失敗的離開碼和清理對得上 S11。
2. **被刪的行為:**
   - 資安席原本用 `_prov_check` 加 `read_text`。換成 `_prov_read` 後,解碼用 `.replace("\r\n","\n").replace("\r","\n")`,跟通用換行同義,S5 釘住了壓縮前後逐字相同。
   - 回放完整性檢查原本對每個檔直接算指紋。現在只有帳上快照路徑走後援,其餘照舊(S8)。
3. **跨檔追蹤:**
   - 快照的讀取者有四處:`_prov_read`(含 `_nogo_snapshot_rows`、處置閘 ③)、資安席 `jchg`、`_replay_file_integrity`、凍結的 `_replay_git_blob`。
   - 其中只有資安席的 `jchg` 還直接讀原檔,它讀的是判定輪的快照,而壓縮指令會拒收判定輪,所以不會被壓。
   - `_patch_files_from_text` 沒有呼叫者,是既有死碼。
4. **重用:** 已重用 `_write_bytes_atomic`、`_write_refusal_reason`、`_spec_freeze_out_path`(拆出 `_spec_freeze_out_parts`)、`_codeloop_pass_read_verdict`、`_canary_ledger_scan`、`_disposal_round_groups`。沒有重做既有東西。
5. **簡化:** 沒有值得報的。
6. **效率:**
   - `_evidence_xz_ledger` 為了拿壞行號,讀帳兩次。
   - 本 repo 的帳約 9 MB,不存在的檔跑一次整個指令約 1.8 秒,不構成代價。
7. **修的深度:** 後援收在單一入口 `_snapshot_read`,各讀取者共用,不是逐點補丁。
8. **慣例:** 逐字對得上的違規沒有找到。

最高等級:minor

severity: minor
