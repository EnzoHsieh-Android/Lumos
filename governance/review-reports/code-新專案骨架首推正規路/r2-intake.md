# r2 收貨紀錄(code-新專案骨架首推正規路)

- 範圍:46bc14c54a5a66469da08b8364d77708b3c3451a..4066f3c68fd8ffa850c0e824ca7d76c4badb8092(standard;一位審查員+架構對齊,兩席都是全新代理)
- 凍結快照 r2-snapshot.patch(2169 行,sha256 1c843f2da6c709a2b294143f8c4a778039e9ad0f557b72b09bb397ae65fc77b3);審查包 r2-review.patch(1417 行,扣簿記檔,sha256 5adee4e09afa01ec82d7f8594786abbf1e41ef376934f91c72ece45db03eaf3a);修補差異 r2-repair.patch(149 行,f0741ba72 → 4066f3c68,來源綁定 r2-repair-binding.json)
- 上一輪修正關卡:r1-fixcheck.txt 全部通過(178 秒);它提示的殺傷力配方 canary-audit 259cf76bb8ae 重跑仍 killed(r1-guardkill.txt)
- 修補起點核對:r1-dispatch.json 的 base_commit f0741ba72 等於 r1-fix.json 的 base,也等於 r1-snapshot.patch 的生成範圍終點;修前修後兩端以 refs/lumos-review/code-skelpush/r1-base、r1-after 保存
- 機械檢查:兩份報告已正規化、quote-check 全數錨定、refcheck 全 ok;lint-new rc0 clean
- 收貨核對:git reflog 只有編排者自己的提交;工作樹沒被動過(只有帳本檔被記帳更新)
- 圖譜鏡頭:正確性席這輪又說沒附到固定席(材料檔有給路徑),固定席沿用 r1-intake.md 的編排者自答;修補只動 `_nodehome_render`、`_nodehome_render_build` 與一支測試,沒碰任何固定席的合約函式,判定不變

## 發現與處置

| id | 席 | 原報 | 歸因 | 處置 | 理由 |
|---|---|---|---|---|---|
| R2C1 | 正確性-sonnet | minor | 有證據的原有漏查(修前修後都 rc2) | 放行 | 開頭是 - 的檔名,印出的 `--code -x.kt` 被 argparse 當旗標;Android 專案的檔名與資料夾不會用 - 開頭,修前就這樣,修補沒讓它變壞 |
| R2C2 | 正確性-sonnet | minor | 有證據的原有漏查(修前修後都不能用) | 放行 | 檔名含換行時印出的指令跨兩行;git 追蹤的程式檔幾乎不會有換行,修前同樣不能照抄 |
| R2A1 | 架構對齊-sonnet | minor | 原有(修補沒改節點名的寫法) | 放行 | 指令裡的節點名沒過 `_sh_quote`:r1 收貨〈先查世界〉已列為刻意排除——shlex.quote 會把中文節點名包上單引號,預期值表 S12 的 `lumos append Systems/建置 about_code …` 字樣會變,要改得重簽;同一函式既有的節點名也都沒加 |

regression_set:none(三條都已判歸因,沒有一條是上一輪修補造成的)

## 修補三問(正確性席獨立查證摘要)

- ①原問題修好:含空白的建置腳本、一般程式檔、候選家 append 三條,修前照抄 rc2,修後 rc0、home check 放行;另補中文、單引號、$ 與反引號路徑,修後都 rc0
- ②正常與相鄰路徑:ASCII 路徑輸出修前修後一致;preserve 測試(S10、S11、S12、S13 綁定測試與邊界測試)全過
- ③新發現的修前修後:R2C1、R2C2 修前修後結果相同
- 未驗範圍(該席自述):放行檔扣行、C-18 規則這輪沒重審(修補沒動到,r1 已審)
