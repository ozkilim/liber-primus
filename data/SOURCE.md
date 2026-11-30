# Where the data comes from

| File | Source | sha256 |
|---|---|---|
| `lp/runes_master.txt` | github.com/rtkd/iddqd, `liber-primus__transcription--master/`, commit f2267b0 | e21743ccd9a07f3845d52a329c61b9fa69e9ca6a44ee3ba0db8f28a0d7065004 |
| `docs/solved_translation.txt` | same repository, `liber-primus__translation/` | adce48cfea746fd5add5071c85a34a998a546ca94c009bcd796cd3e699cc1c47 |
| `data/model.json.gz` | built by `tools/build_model.py` from the two texts below | b26a711cacdeb3e2e444244925b1b771d7a22c6be815bb953e33526375a6639c |
| (not committed) `big.txt` | https://norvig.com/big.txt | fa066c7d40f0f201ac4144e652aa62430e58a6b3805ec70650f678da5804e87b |
| (not committed) Emerson, Essays: First Series | https://aleph.pglaf.org/2/9/4/2944/2944-0.txt | c38b1203b6acc456dc038279868649f656acd80eea90a8c8c92e2c3808cd91da |

The transcription is the community's reading of the page images. `judge.py --selftest` fails if it changes.
The page images themselves are not in this repository (about 50 MB); they are in the source repository under
`liber-primus__images--full/`.
