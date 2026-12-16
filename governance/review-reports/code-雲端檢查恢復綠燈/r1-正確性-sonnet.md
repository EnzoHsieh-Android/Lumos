severity: minor

我逐 hunk 讀完 diff,也實際跑了相關測試。沒有找到會做出錯行為的 bug。只有兩處文件措辭不一致,都是 minor。

**逐項結論**
- **鎖檔**:`.json.warming` 在 `/Users/enzo/.cache/lumos/dispatch-lens/` 下已不存在(glob 無匹配),我沒有動任何鎖。
- **測試結果**:`-k t_runner_now_file` 6 passed、`-k t_ci_yml` 61 passed、`-k t_choice_points` 259 passed。`_choice_hit` 的 88 個呼叫端沒有因為「照寫的順序往後找」而拋 ValueError。
- **改壞實驗**:我在 `--shard` 的 clone 裡把 `sys.stdout.flush()` 換成 `pass`,`t_runner_now_file` 的「②前面跑完的輸出已經在日誌裡」翻紅。clone 裡其他三條改壞(拿掉 `--now-file`、把 `if: cancelled()` 改成 `failure()`、把 cat 的路徑改錯)我只靠讀斷言推斷,沒有實際跑。
- **「產品程式不用改」的宣稱成立**:
  - 對 `kotlin-choice` 與 `csharp-choice` 各跑真的 ast-grep(`--json`),涵蓋 `samples/` 全部檔案,另加我自造的字串串接、換行加註解、`${a+b}`、`??=`、截斷錯誤碼。
  - 所有同時帶 `$A`、`$B` 的命中,`A` 的結尾位元組都不大於 `B` 的起點(分別為 97 筆與 520 筆,0 筆反例)。
  - 規則裡 `$A`、`$B` 的位置全是二元運算的左右兩側,所以 `_CHOICE_GAP_SKIP_RE.match(b, gs, ge).end()` 不會遇到 `gs > ge`。
  - 「整個呼叫」那處的終點是 `hit["e"]`,`A` 一定在節點內。
- **`cancelled()` 在跑滿 timeout 時**:官方文件只寫了取消時條件仍成立的步驟會繼續,沒有明說逾時算不算取消。旁證有兩個:一篇日文 Zenn 文章用 `if: cancelled()` 偵測逾時;另有未證實的社群說法稱取消後會盡量執行條件成立的步驟。issue 筆記引的運行 49791578666 我沒能查(審查席不能用 `gh`)。結論是「很可能成立」,沒有官方保證。這一步本身只印不判,就算沒觸發也只是少一份診斷,不會讓檢查變紅。這部分只靠查資料,沒有實測,所以不報發現。
- **其他邊界都沒有問題**:
  - 兩份同台:`--now-file` 與日誌檔都以份數編號區分,不互蓋。
  - 路徑:`--now-file` 在換工作目錄之前就轉成絕對路徑。
  - bash 離開碼:取消步驟在 `bash -e` 下的離開碼,已被新斷言覆蓋。
  - 聯集:24 份由 `_shard_by_duration` 切分,各份聯集等於全部。

**圖譜鏡頭**
- `Systems/bound-tests-gate`:新增兩條 WHY,各自綁 `t_ci_yml_matrix_and_gates_shape` 與 `t_ci_yml_speed_shape`,兩支都綠,不會破壞。
- `Systems/測試執行器`:新增的 WHY 與 PITFALL,綁的 `t_runner_now_file` 與 `t_choice_points_str_concat_chain` 都綠,不會破壞。
- `Issues/CI最慢一組測試貼著45分鐘上限`:只加一行指向,不影響。
- `Projects/CI加速_計劃`、`推送與CI提速_計劃`、`推送只跑受影響測試_計劃`:仍寫「16 份給 8 台」。這些是歷史量測紀錄(另有 `lumos-refcheck` 的 PITFALL 提到 16 份切片),照規則視為線索而非現況,不影響推送。

### F1 同一篇筆記裡「慢機器單份耗時」的區間前後不一致
severity: minor
blocking: no
引句:「最慢的單份約 2550 到 2650 秒,乘 16 除以 24 約 1770 秒,加安裝約 31 分鐘。」
佐證 file: `docs/lumos-toolchain-knowledge/Issues/CI全套分片貼著45分鐘上限被取消.md:83`(「約 2400 到 2550 秒」)
依據: file: `.github/workflows/ci.yml:223`(註解寫「要 2400 到 2550 秒」)
同一篇筆記與 ci.yml 註解寫的慢機器單份是 2400 到 2550 秒,「怎麼修」那節卻寫 2550 到 2650 秒。2550×16÷24 是 1700 秒、2650×16÷24 是 1767 秒,所以「約 1770 秒」只對上界成立,而且文件裡沒有 2650 秒的來源。照最慢算「約 31 分」的結論不變(1700 到 1770 秒加安裝,約 30 到 31.5 分),只是數字沒有對齊。

### F2 筆記摘要的 PITFALL 仍寫「16 份」,與同篇修法互相矛盾
severity: minor
blocking: no
引句:「PITFALL:CI 全套切 16 份、每台跑兩份,單台常跑到 37–45 分鐘」
佐證 file: `docs/lumos-toolchain-knowledge/Issues/CI全套分片貼著45分鐘上限被取消.md:15`
依據: file: `.github/workflows/ci.yml:227`
這條 PITFALL 沒有標示成已修的舊況,摘要現在仍會被讀成現況。ci.yml 已是 `SHARD_TOTAL: "24"`,而同一份筆記的正文說改成 12 台 24 份。issue 仍是 `status: open`,所以這條不算錯,但讀摘要的人會以為現在還是 16 份。

最高嚴重度:minor
