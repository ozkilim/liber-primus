# Results

| # | Idea | Family | Segments | Verdict | Scope |
|---|---|---|---|---|---|
| 1 | Baseline: known methods and known keys on every unsolved segment | additive polyalphabetic ciphers over Z29 (affine pre/post maps, Vigenere with solved-text words as keys, phi(prime) running key) | [8, 9, 10, 12, 13, 14, 15, 16] | **dead** | Covered: affine maps a*c+b (a=+-1, b in 0..28); Vigenere keys = the 208 distinct words of length 4+ from the solved segments 1-7, 17, 18 (forward reading only,  |
| 2 | Where does the doublet deficit come from? Difference statistics of neighbouring runes | Ciphertext-only difference statistics (lag-1 difference histogram mod 29, lags 2..30, boundary and page-position splits) and planted simulation of simple runnin | [8, 9, 10, 12, 13, 14, 15, 16] | **dead** | Statistics: lag-1 difference histogram of (c[n+1]-c[n]) mod 29 over all usable pairs (pairs across clear text dropped); same-rune counts at lags 2..30; doublet  |
