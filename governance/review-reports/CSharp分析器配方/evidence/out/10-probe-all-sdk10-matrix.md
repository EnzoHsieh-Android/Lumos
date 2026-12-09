| 規則 | 抓到的壞寫法 | 報在對的寫法或沒標的行 |
|---|---|---|
| AsyncFixer01 | A1 C1 C2 C4 | 對的寫法:Good.cs×3; 對的寫法:GoodTests.cs×1 |
| AsyncFixer03 | A1 | — |
| CA1030 | A1 | — |
| CA1050 | — | 對的寫法:GoodTests.cs×1 |
| CA1051 | M3 | — |
| CA1062 | S1 S2 S4 S7 | OK:N3×1; 對的寫法:Good.cs×3 |
| CA1304 | S2 S4 | — |
| CA1305 | S5 S8 | — |
| CA1309 | S3 | — |
| CA1310 | S1 S3 S7 | — |
| CA1311 | S2 S4 | — |
| CA1707 | — | 對的寫法:GoodTests.cs×2 |
| CA1822 | A1 C4 M2 M4 S1 S2 S3 S4 S5 S7 S8 T1 T2 T3 T4 | OK:N2×1; OK:N3×1; OK:N4×1; OK:N5×1; OK:N6×1; 對的寫法:Good.cs×9 |
| CA1847 | — | 對的寫法:Good.cs×1 |
| CA1862 | S4 | — |
| CA1866 | S7 | — |
| CA2007 | A1 C1 C2 C3 C4 | 對的寫法:Good.cs×3; 沒標:Program.cs×1 |
| CA2016 | C1 C4 | — |
| CS4014 | A3 | — |
| MA0004 | A1 C1 C2 C3 C4 | 對的寫法:Good.cs×3; 沒標:Program.cs×1 |
| MA0006 | S4 | OK:N5×1 |
| MA0011 | S2 S4 S5 S8 | — |
| MA0032 | C2 C3 | — |
| MA0047 | — | 對的寫法:GoodTests.cs×1 |
| MA0048 | — | 沒標:Bad.cs×2 |
| MA0074 | S1 S3 S7 | — |
| MA0155 | A1 | — |
| RS0030 | T1 T2 T3 T5 | — |
| S1104 | M3 | — |
| S1244 | M4 | — |
| S2325 | A1 C4 M2 M4 S1 S2 S3 S4 S5 S7 S8 T1 T2 T3 T4 | OK:N2×1; OK:N3×1; OK:N4×1; OK:N5×1; OK:N6×1; 對的寫法:Good.cs×9 |
| S2699 | — | 對的寫法:GoodTests.cs×1 |
| S3168 | A1 | — |
| S3903 | — | 對的寫法:GoodTests.cs×1 |
| S4462 | A2 | — |
| S6354 | T1 T2 T3 T5 | OK:N2×1 |
| S6562 | T4 | — |
| S6563 | T1 T2 T5 | — |
| S6566 | T1 T2 T4 T5 | OK:N2×1; 對的寫法:Good.cs×1 |
| S6966 | — | 沒標:Program.cs×1 |
| S8949 | C1 C4 | — |
| VSTHRD002 | A2 | — |
| VSTHRD100 | A1 | — |
| VSTHRD111 | A1 C1 C2 C3 C4 | 對的寫法:Good.cs×3; 對的寫法:GoodTests.cs×1; 沒標:Program.cs×1 |
| VSTHRD200 | A3 C1 C2 C4 | OK:N6×1; 對的寫法:Good.cs×3 |

每個壞寫法被哪些規則抓到:
- A1: AsyncFixer01, AsyncFixer03, CA1030, CA1822, CA2007, MA0004, MA0155, S2325, S3168, VSTHRD100, VSTHRD111
- A2: S4462, VSTHRD002
- A3: CS4014, VSTHRD200
- C1: AsyncFixer01, CA2007, CA2016, MA0004, S8949, VSTHRD111, VSTHRD200
- C2: AsyncFixer01, CA2007, MA0004, MA0032, VSTHRD111, VSTHRD200
- C3: CA2007, MA0004, MA0032, VSTHRD111
- C4: AsyncFixer01, CA1822, CA2007, CA2016, MA0004, S2325, S8949, VSTHRD111, VSTHRD200
- M2: CA1822, S2325
- M3: CA1051, S1104
- M4: CA1822, S1244, S2325
- S1: CA1062, CA1310, CA1822, MA0074, S2325
- S2: CA1062, CA1304, CA1311, CA1822, MA0011, S2325
- S3: CA1309, CA1310, CA1822, MA0074, S2325
- S4: CA1062, CA1304, CA1311, CA1822, CA1862, MA0006, MA0011, S2325
- S5: CA1305, CA1822, MA0011, S2325
- S7: CA1062, CA1310, CA1822, CA1866, MA0074, S2325
- S8: CA1305, CA1822, MA0011, S2325
- T1: CA1822, RS0030, S2325, S6354, S6563, S6566
- T2: CA1822, RS0030, S2325, S6354, S6563, S6566
- T3: CA1822, RS0030, S2325, S6354
- T4: CA1822, S2325, S6562, S6566
- T5: RS0030, S6354, S6563, S6566
