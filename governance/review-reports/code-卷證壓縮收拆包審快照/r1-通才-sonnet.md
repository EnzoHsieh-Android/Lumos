severity: major

我逐 hunk 讀完整份差異,對照固定版本的 `scripts/lumos` 查所有讀 spec_path 的地方,也真跑了一次改壞實驗。程式本身沒找到會誤壓或讀不回的輸入,但新測試抓不到「只驗第一列」這種改壞(C1)。

### C1 測試抓不到「只比第一筆只用 spec_path 的列」
severity: major
blocking: 是
引句:「    for lp, r in spec_rows:      # 拆包審:只用 spec_path 引用的列,材料指紋要等於快照指紋」
- **改壞方式:** 把迴圈改成 `for lp, r in spec_rows[:1]:`,只驗第一列。
- **實跑結果:** 我在獨立 clone 固定版本(b292bf2)套上這個改壞,跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k evidence_xz_cmd`,結果 `74 passed, 0 failed`,全綠。
- **為什麼測試抓不到:**
  - `t_evidence_xz_cmd_split_pack_spec_rows_accepted` 的兩列指紋都對,抓不到少驗後面的列。
  - `t_evidence_xz_cmd_rejects_out_of_scope` 的案例 17、17b、17c 各只放「一列」只用 spec_path 的壞列,所以只驗第一列也照樣拒絕。
  - 沒有任何案例是好列在前、壞列在後,或是壞列在另一個迴圈。
- **影響:** 計劃條款 S20 和 S10 寫的是「每一列」。改壞後,帳上第二席記了別的版本指紋時,快照照壓(刪原檔)。
- **補法:** 補一個案例,同一份快照有兩列只用 spec_path 的列,好列在前、壞列在後,預期 rc2。

### C2 其餘查證:放寬路徑本身沒找到誤壓或讀不回的輸入
severity: minor
blocking: 否
引句:「            elif isinstance(r.get("result_sha256"), str):」
這條不是缺陷,只是記下我查過什麼,依鏡頭 4 的各點:
- **讀 spec_path 的地方:** 逐個判過,都不會去開已壓縮的舊輪原檔。
  - `loop next` 的 reviewed_spec 查的是 `_snapshot_read`,有後援 `.xz`。
  - 凍結閉包只收 report 和 snapshot 兩個路徑欄。
  - `_loop_last_round_spec` 只取最後一輪,而最後一輪不會被壓。
  - 輕量審那段用的是計劃檔路徑,不是快照。
  - 回放的 spec_sha 來自帳上的 result_sha256,不讀檔。
- **兩個邊界:** 只用 spec_path 的列落在最新一輪或判定輪時,仍會被「最新一輪引用」「判定輪引用」擋掉,因為這些列也在 `loops` 裡走完整檢查。壓之前原檔指紋還要等於 snapshot_sha256,不論 result_sha256 是什麼。
- **未涵蓋:** 不同迴圈、同一迴圈不同輪、result_sha256 與 reviewed_sha256 不同這幾種,我只用程式推演,沒另外造帳實跑。
- **沒做的實驗:** 鏡頭 4 ③ 的「壓完再跑處置閘/回放」我沒實跑,只靠測試 `t_evidence_xz_cmd_split_pack_spec_rows_accepted` 的 `_snapshot_read` 斷言和既有 S5、S8 推論。

### C3 圖譜與文件一致性
severity: clean
blocking: 否
引句:「[S20] 當舊輪快照另有帳列只用 spec_path 引用它、而且每一列這種帳列的 result_sha256 都等於快照列記的指紋時(拆包審)」
- S10 與預期值表的三種拒絕(指紋不同、沒記、不是字串)跟程式的兩種訊息一致。測試用的是「材料指紋跟快照指紋不同」和「這列沒記快照指紋」,字樣也對得上。
- 技能文件那句和系統筆記新增的 WHY 行跟程式行為一致。
- pitfalls 清單我沒自己跑。沒附固定席節點,所以沒有逐條的圖譜合約可答。

最高等級:major
