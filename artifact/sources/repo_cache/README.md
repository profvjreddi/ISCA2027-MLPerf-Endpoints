# repo_cache: files from the public MLPerf Endpoints repositories

Verbatim copies of the files `artifact/analyses/source_facts/analysis.py` reads, at the commits recorded in
`../ENDPOINTS_REPOS_MANIFEST.json`, so that unit runs without network access. Each file's sha256 must equal the
manifest entry; the unit refuses a mismatch (rerun it with `--fetch` to refill from GitHub).

| Folder | Repository | Commit |
|---|---|---|
| `POL/` | github.com/mlcommons/endpoints_policies | `44ae37718c90284000bd596e74b5d6f6a373f2ca` |
| `EP/` | github.com/mlcommons/endpoints | `2282c2807b6f8bff53305eae2c47cf5c1817312d` |
