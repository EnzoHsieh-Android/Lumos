severity: minor

## 三問

### 問 1 分層與依賴方向:對齊
- 新碼都放在鄰居同一層,沒有跨層直呼。
  - 壓縮指令的辦事函式 `_evidence_xz_one` 呼叫鄰居既有的 `_spec_freeze_out_path`、`_spec_freeze_out_parts`、`_write_refusal_reason`、`_write_bytes_atomic` 和 `_loop_gov_mark`(`scripts/lumos:1735` 起)。
  - 離開碼沿用 `cmd_loop_evidence_xz` 的規則:`1 if 1 in rcs else 2 if 2 in rcs else 0`(`scripts/lumos:1877`)。
  - `--repo` 的處理和 `loop freeze` 同一行:`Path(repo).resolve() if repo else _vault_repo_root(env)`(`scripts/lumos:1415` 附近)。
- 讀快照的幾個地方現在都走同一支判法 `_evidence_xz_sibling`:
  - `_snapshot_read`
  - `_replay_git_blob`(`scripts/lumos:1301` 附近)
  - `cmd_loop_next` 的 `reviewed_spec`
  - `_evidence_xz_compressed_hint`
  - `_evidence_xz_one`
- 回放重算、回放完整性檢查和壓縮指令判判定輪,三處解帳列都改叫 `_golden_rows_parse`,不再各寫一套。
- `_EVIDENCE_FREEZE_DIFF_CMD` 把印給人看的凍結指令收成單一來源(`scripts/lumos:41663`)。技能文件引用不了常數,這一條有測試 `t_code_loop_freeze_cmd_excludes_evidence_dir` 守。
- `LOOP_NOT_CLOSE_EVENTS` 補登記 `("design-loop", "evidence-xz")`(`scripts/lumos:22623` 附近),跟既有的 `replay-refreeze` 同一種處理。
- `_render_gov_stats` 的統計排除 `kind != "evidence-xz"`,寫法跟同表其他事件一樣。

### 問 2 命名與錯誤處理:大體對齊,有 2 條 minor
- 離開碼分工對齊鄰居。
  - 拒絕(rc2)印「擋下:」,走 `_say_block`。
  - 已動手但失敗(rc1)印「沒壓完:」,走新的 `_evidence_xz_failed`。
  - 鄰居 `cap-decision` 等指令在寫不進治理帳時印「沒記到:」(`scripts/lumos:26328`、`26446`、`26470`、`33148`),兩條都是「已動手但失敗」的同一種印法。
  - 外來文字都先過 `_out_clean`,跟 `_say_block` 一致(`scripts/lumos:23280`)。
- 命名:壓縮相關新碼都是 `_EVIDENCE_XZ_*` 或 `_evidence_xz_*`,只有一條例外,見 C2。
- 錯誤處理:壓縮失敗改成逐塊壓縮後,`except Exception` 仍沿用原本含 `MemoryError` 的語意。印給人的路徑一律先過 `_out_clean`。

### 問 3 第二種做法:沒有 major,有 2 條 minor 和 1 條 ⚠
- 讀帳、判定檔、路徑限制和印字消毒都沒有新做法。
  - 判定檔照舊走 `_codeloop_pass_read_verdict`。
  - 路徑限制照舊走 `_spec_freeze_out_path` 和 `_write_refusal_reason`。
  - 原子寫入照舊走 `_write_bytes_atomic`。
  - 印字照舊走 `_out_clean`。
  - 指紋驗證沿用 `_sha256_bytes` 的 sha256。
- 本輪把 r1 那種「三處各寫一份」收成單一支,方向對。
- 剩下兩處跟鄰居寫法不同,見 C1、C3。

### C1 回放訊息用的 git 呼叫換了寫法
severity: minor
blocking: 否
引句:「with _sp.Popen(["git", "-C", str(root), "cat-file", "blob", blob], stdout=_sp.PIPE, stderr=_sp.DEVNULL) as pr:」
- 對照:同檔讀 git blob 的鄰居都用 `subprocess.run`,而且多半帶逾時。
  - `scripts/lumos:28690` 用 `subprocess.run([... "cat-file", "blob", ...], timeout=_KILL_GIT_TIMEOUT)`。
  - `scripts/lumos:77033` 的 `_lens_git` 有 `timeout=20`。
  - `_replay_git_blob` 自己用 `_sp.run`(`scripts/lumos:1301` 附近)。
- 這支新函式是專案裡第一個為了「只讀檔頭」而用 `Popen` 加 `kill`,而且沒有逾時。
- 理由有寫在 docstring:大檔不整份讀進來。這是有意的取捨,不是疏忽。
- 失敗場景:blob 讀不到時,`pr.stdout.read` 沒有逾時保護。
- ⚠ 交編排者:鄰居有 `run`、有 `_lens_git`、有 `_lens_git_dl` 三種寫法,專案沒有統一做法。我判 minor,不判「第二種做法」。
- 歸因:未判定。這支函式是本輪修補才新增的,修前不存在,沒有修前版可對照。

### C2 xz 檔頭常數的命名與位置
severity: minor
blocking: 否
引句:「_XZ_MAGIC = b"\xfd7zXZ\x00"」
- 對照:同一族常數都叫 `_EVIDENCE_XZ_*`(`_EVIDENCE_XZ_OUT_MAX`、`_EVIDENCE_XZ_MEMLIMIT`、`_EVIDENCE_XZ_SUFFIX`),集中放在 `scripts/lumos:41663` 附近。
- 這條放在回放區 `scripts/lumos:1333`,少了 `_EVIDENCE_` 前綴,離同族常數很遠。
- 這是命名與位置不一致,結構沒問題。
- 歸因:未判定。同樣是本輪新增,沒有修前版可對照。

### C3 壓縮指令自己手寫逐塊指紋迴圈
severity: minor
blocking: 否
引句:「h, n_raw, pieces, enc = hashlib.sha256(), 0, [], None」
- 對照:鄰居已有 `_sha256_bytes`、`_sha256_file`(`scripts/lumos:21001`、`21007`),新增的 `_evidence_xz_sha256` 也有一個。
- 這處是專案裡第一個「讀檔邊讀邊算指紋、同時餵壓縮器」的寫法,邊讀邊壓縮的需求是它存在的理由。
- 失敗場景:沒有。差別只在結構上多一份指紋實作。
- ⚠ 交編排者:鄰居的 `_sha256_file` 是整份讀進記憶體,逐塊算指紋沒有既有做法可對。我判 minor。
- 歸因:未判定。

## 已驗與未驗
- 已驗:逐行讀完 `r2-repair-程式.patch`,並在 repo 查證下列內容。
  - 鄰居的 `_say_block`、`_out_clean`、`_sha256_bytes` 和 `_sha256_file` 的定義。
  - 凍結指令在 `scripts/lumos` 裡不再有重複的硬寫字串。
  - `loop freeze` 的 `_load_rows` 讀帳寫法。
- 未驗:沒有跑任何測試或指令。這一輪三條都是對照寫法的判斷,沒有行為證據,所以歸因全部標未判定。
- 修前行為對照案例(`r2-behavior-cases.md`)我沒讀,也沒補案例。

不對齊共 3 條,其中 major 0 條。

最高等級:minor
