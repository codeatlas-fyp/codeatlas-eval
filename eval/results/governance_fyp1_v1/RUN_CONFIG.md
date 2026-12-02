# RUN_CONFIG: governance scoring FYP-1 v1

Everything needed to reproduce `eval/results/governance_fyp1_v1.md`. Run date: 2 Dec 2026 (UTC timestamps are in each
`run/run.json`). Paths are relative to the codeatlas-eval clone unless absolute.

## 1. Pinned versions

| Item | Value |
|---|---|
| codeatlas-eval | branch `feature/governance-scoring`, from tag `silver-reference-fyp1-v1` (20273e6d40555a8d6a97b0a65a1cdc42c9ae8df9) |
| CodeAtlas | `bd137772c1a682c3d917a8dd431364acb67fa4e8` (`origin/integration/fyp1-verified`), tree `619b135721218269f3e066ed319668bc54015b38` |
| CodeAtlas source used | `C:\Users\4STAR\Documents\challenge-build\codeatlas-bd13777\` = `git archive origin/integration/fyp1-verified` (the CodeAtlas clone at b0a605b was not touched) |
| CodeAtlas version / extractors (from every bundle) | `codeatlas_version 0.1.0`; calls@0.3.0, code@0.1.0, criteria@0.1.0, governance@0.1.0, keys@0.1.0, semantic-run@1 |
| Model ids recorded in bundles | `[]` (no criteria, so nothing ranked; MiniLM and CodeT5+ are "disabled (bm25_only)") |
| CodeAtlas Python | 3.12.12 (`C:\Users\4STAR\Documents\codeatlas-semantic\.venv`, see §3) |
| Scoring Python | 3.14.3, PyYAML 6.0.3 |
| OS | Windows 11 Pro 10.0.26100.9445 (`platform.platform()` is in each run.json) |
| Policies | per case `sources/effective_policy.yaml` = `eval/policies/{airflow,arrow,spark}.yaml`, sha256 `b4bf5557a5562e42cad25f8f8bae25ef09f13b159cdfc62d6a1b0e762ffddb55` (byte-identical) |
| Cutoff | per case `decision_cutoff_utc` in `case.yaml` (PR merged_at), read by CodeAtlas (`collect/frozen.py:277`) |

## 2. Why bd13777 and not b0a605b

The packets were built with `b0a605bf1095e9fcdaebf58a025d51749c64fe05`. That commit has **no frozen-case runner**:
`git ls-tree -r b0a605b --name-only | grep -c collect/frozen.py` → 0, and `git show b0a605b:src/codeatlas/cli.py | grep -c collect-frozen` → 0.
The runner was added in 6b05c09 ("feat: execute verified frozen cases offline") and 26d1c71 ("preserve frozen v4
cutoff evidence conservatively"), and both are on `integration/fyp1-verified`. b0a605b is an ancestor of bd13777.

Ranking, criteria and entity extraction are identical between the two (run in the CodeAtlas clone):

```
git diff --stat b0a605b bd13777 -- src/codeatlas/analyze/rankers.py src/codeatlas/analyze/semantic_run.py \
    src/codeatlas/analyze/semantic_corpus.py src/codeatlas/analyze/semantic_gate.py src/codeatlas/analyze/criteria.py
    -> (no output: identical)
git diff --stat b0a605b bd13777 -- src/codeatlas/analyze/
    src/codeatlas/analyze/calls.py      | 742 +++  (new: CALLS edges)
    src/codeatlas/analyze/calls_eval.py | 467 +++  (new: CALLS evaluation)
    src/codeatlas/analyze/code.py       |  31 +-   (relative-import resolution for IMPORTS edges only, 6397295)
```

## 3. Environment deviation: bd13777 source on the existing venv

`uv sync --frozen` in the exported tree failed with "There is not enough space on the disk (os error 112)" (C: had 0
bytes free). The partial `.venv` it had created was deleted (my own output). The run instead used the existing venv of the CodeAtlas
clone, locked to b0a605b, **with nothing installed**, and put the bd13777 `src/` first on `sys.path` (`python -I`).

Evidence that this is equivalent for `collect-frozen`:

1. The venv matches the b0a605b lock exactly: `uv sync --frozen --dry-run` in the CodeAtlas clone → "Audited 98 packages … Would make no changes".
2. Between the two lockfiles, every package version both commits share is identical. bd13777 only **adds** alembic 1.20.1,
   sqlalchemy 2.1.8, psycopg/psycopg-binary 3.3.8, cryptography 50.0.2, mako 1.4.3, tzdata 2026.6
   (`git diff b0a605b bd13777 -- uv.lock`, name/version lines only added) and filelock (pyproject).
3. The `collect-frozen` path imports none of them. With the venv's interpreter and bd13777 first on the path:
   ```
   python -I -c "import sys; sys.path.insert(0, r'<bd13777>/src'); import codeatlas.cli, codeatlas.pipeline, codeatlas.collect.frozen;
     print(codeatlas.cli.__file__); print(sorted({m.split('.')[0] for m in sys.modules if m.split('.')[0] in
     ('sqlalchemy','alembic','psycopg','cryptography','mako')}))"
   -> ...\codeatlas-bd13777\src\codeatlas\cli.py
   -> []
   ```

## 4. Local clones (eval/repos): blobless, hydrated by object id

`eval/repos/{airflow,arrow,spark}` are partial clones (`remote.origin.promisor=true`,
`partialclonefilter=blob:none`). The git CLI fetches a missing blob on demand, but pygit2 (CodeAtlas) cannot.

**Trial crash.** The first AF-01 run failed in the `diff` stage:
`NotFoundError: 'object not found - cannot read header for (9edb71d8e205c77856109c4637425219761f3572)'`
(kept as `eval/cases/AF-01/run/run.trial1.log` and `run.trial1.json`; the JSON was copied in from
`challenge-build\governance-trial\` at checkpoint 2). AR-03 and SP-04 later failed the same way (blobs
`cfa70708…` `docker-compose.yml` and `20a9f935…` `python/docs/source/user_guide/sql/arrow_pandas.rst`), and their logs are kept as
`run.trial1.log` / `run.trial1.json`. All three were re-run once after hydration, with identical command, commit,
policy and cutoff. No case was re-run for any other reason.

**What was fetched (876 blobs, public objects at the pinned commits, nothing else):**

| Set | Airflow | Arrow | Spark | Total |
|---|---|---|---|---|
| 1. Blobs under the analysis root at head, merge base and base, plus the changed files | 623 | 56 | 101 | **780** |
| 2. `.py` blobs outside the analysis root, read at head by `pipeline.py:551-558` (whole repo) | 0 | 1 | 50 | **51** |
| 3. Changed files outside the analysis root, missed by set 1 | 0 | 43 | 2 | **45** |
| **Total** | 623 | 100 | 153 | **876** |

Set 3 exists because of a bug in my hydration list. The changed-file paths came from a `python -c "print(...)"` whose
Windows output ended each line in `\r\n`, so every path carried a trailing `\r` and `git ls-tree <sha> -- "<path>"`
matched nothing. Airflow was unaffected because its analysis root is the whole repository. Rebuilt with `tr -d '\r'`.

Commands (Git 2.53.0.windows.2, Git Bash), per repo `<r>`, with `<ids>` the missing object ids:

```
# list missing ids without triggering a fetch
GIT_NO_LAZY_FETCH=1 git -C eval/repos/<r> ls-tree -r <sha> -- <root>          # sha = head_at_merge, merge_base_sha, base_at_merge
GIT_NO_LAZY_FETCH=1 git -C eval/repos/<r> ls-tree <sha> -- "<changed path>"    # every path in sources/files.json (CR stripped)
GIT_NO_LAZY_FETCH=1 git -C eval/repos/<r> ls-tree -r <head_at_merge>           # .py files, whole repo (set 2)
  | awk '$2=="blob"{print $3}' | sort -u | GIT_NO_LAZY_FETCH=1 git -C eval/repos/<r> cat-file --batch-check | awk '$2=="missing"{print $1}'

# fetch, 50 ids per call (one bulk --stdin attempt failed: "failed to close rev-list's stdin: Invalid argument")
git -C eval/repos/<r> -c fetch.negotiationAlgorithm=noop fetch origin --no-tags --no-write-fetch-head \
    --recurse-submodules=no --filter=blob:none <ids...>

# verify: 0 missing
GIT_NO_LAZY_FETCH=1 git -C eval/repos/<r> cat-file --batch-check < ids.txt | grep -c missing
```

During the analysis, one `git cat-file -t 9edb71d8…` without `GIT_NO_LAZY_FETCH` also fetched that one blob on demand.
`eval/repos/` is gitignored and is never committed or packaged.

**Pinned SHAs.** For every case (28 + AF-D01) and each of `base_at_merge`, `head_at_merge` and `merge_base_sha`:
`git -C eval/repos/<repo> rev-parse --verify --quiet "<sha>^{commit}"` was compared with `case.yaml`. **87/87 match,
both before and after the fetches** (identical output):

| case | repo | field | case.yaml | rev-parse | result |
|---|---|---|---|---|---|
| AF-01 | airflow | base_at_merge | c082065f3be07e1c5f39bb86e2b4a06413238631 | c082065f3be07e1c5f39bb86e2b4a06413238631 | match |
| AF-01 | airflow | head_at_merge | 30ff89bede9093f3a9fdca163907b4a505c9d41a | 30ff89bede9093f3a9fdca163907b4a505c9d41a | match |
| AF-01 | airflow | merge_base_sha | 0a99aad6c282aebcc178326a2e0cd41f67d8cd52 | 0a99aad6c282aebcc178326a2e0cd41f67d8cd52 | match |
| AF-02 | airflow | base_at_merge | b4c7538b86094c39a8231fa6d4a3e0f42174c198 | b4c7538b86094c39a8231fa6d4a3e0f42174c198 | match |
| AF-02 | airflow | head_at_merge | 1d238c247e435e2ae166487c868ac1cd3b20df53 | 1d238c247e435e2ae166487c868ac1cd3b20df53 | match |
| AF-02 | airflow | merge_base_sha | eeec376b574d70980327295cd6c796d64a9aa13f | eeec376b574d70980327295cd6c796d64a9aa13f | match |
| AF-03 | airflow | base_at_merge | 0f9983f472025621a09fe69a5fcb458663c05847 | 0f9983f472025621a09fe69a5fcb458663c05847 | match |
| AF-03 | airflow | head_at_merge | 14b3e52ce08c79ee9a5b7ee383b5263a61497edb | 14b3e52ce08c79ee9a5b7ee383b5263a61497edb | match |
| AF-03 | airflow | merge_base_sha | 6882d355b91a47a5d3190102914e40b784c04c29 | 6882d355b91a47a5d3190102914e40b784c04c29 | match |
| AF-04 | airflow | base_at_merge | 3cfe4a1c9dc49c91839e9c278b97f9c18033fdf4 | 3cfe4a1c9dc49c91839e9c278b97f9c18033fdf4 | match |
| AF-04 | airflow | head_at_merge | 0f04be2fc2dc6f756d5b71e68afd12974a5f2d38 | 0f04be2fc2dc6f756d5b71e68afd12974a5f2d38 | match |
| AF-04 | airflow | merge_base_sha | e344f61f6777fa2aa371da48dac79596b93257c1 | e344f61f6777fa2aa371da48dac79596b93257c1 | match |
| AF-05 | airflow | base_at_merge | 9ed4895263f8683a576c3fb332598c5efb26284b | 9ed4895263f8683a576c3fb332598c5efb26284b | match |
| AF-05 | airflow | head_at_merge | 1d6766ed274529814707042d6ae9f60e2f39e763 | 1d6766ed274529814707042d6ae9f60e2f39e763 | match |
| AF-05 | airflow | merge_base_sha | 504cfbac1a4ec2e2fd169523ed357808f63881bb | 504cfbac1a4ec2e2fd169523ed357808f63881bb | match |
| AF-06 | airflow | base_at_merge | bdcd7cd9d4e7896112462c3e1be906c50fe21940 | bdcd7cd9d4e7896112462c3e1be906c50fe21940 | match |
| AF-06 | airflow | head_at_merge | 16a9ae22920b566cc4780c6ab963ef8777635ec4 | 16a9ae22920b566cc4780c6ab963ef8777635ec4 | match |
| AF-06 | airflow | merge_base_sha | 1a58880626e0eba5dd19167e159634797f792711 | 1a58880626e0eba5dd19167e159634797f792711 | match |
| AF-07 | airflow | base_at_merge | 3a6d5ed0bc48929c347df51bd60c819640af5eab | 3a6d5ed0bc48929c347df51bd60c819640af5eab | match |
| AF-07 | airflow | head_at_merge | 1859f04e24915dbd52be65850f5b21b81a467edc | 1859f04e24915dbd52be65850f5b21b81a467edc | match |
| AF-07 | airflow | merge_base_sha | 11262c6d42c4612890a6eec71783e0a6d5b22c17 | 11262c6d42c4612890a6eec71783e0a6d5b22c17 | match |
| AF-08 | airflow | base_at_merge | a6bc4165ff3d3588ec5dc802f411e071adf80cb3 | a6bc4165ff3d3588ec5dc802f411e071adf80cb3 | match |
| AF-08 | airflow | head_at_merge | 38194ee1622f83f4d879b9669e7b601055bcd507 | 38194ee1622f83f4d879b9669e7b601055bcd507 | match |
| AF-08 | airflow | merge_base_sha | 65ef8f3f810d90efa1d868f0bda460c0d13321f2 | 65ef8f3f810d90efa1d868f0bda460c0d13321f2 | match |
| AF-R01 | airflow | base_at_merge | 62f60702248a614ad4ddce46e04b6ee94f94faa9 | 62f60702248a614ad4ddce46e04b6ee94f94faa9 | match |
| AF-R01 | airflow | head_at_merge | 1c99d971ed70fccb554bb7304ba212f85edb17ae | 1c99d971ed70fccb554bb7304ba212f85edb17ae | match |
| AF-R01 | airflow | merge_base_sha | bf29ef3286bc27df66b6f3ad42d19c56fd14e115 | bf29ef3286bc27df66b6f3ad42d19c56fd14e115 | match |
| AF-R02 | airflow | base_at_merge | 60cfbf6173538a220cd8ce23451fa511caeec50d | 60cfbf6173538a220cd8ce23451fa511caeec50d | match |
| AF-R02 | airflow | head_at_merge | 3669652413703dbaed6bd6a47bb6527a9e2d6d8c | 3669652413703dbaed6bd6a47bb6527a9e2d6d8c | match |
| AF-R02 | airflow | merge_base_sha | e5ff4a17fe73ceed5fd4369e95a2409238333e68 | e5ff4a17fe73ceed5fd4369e95a2409238333e68 | match |
| AF-R03 | airflow | base_at_merge | 9b79c3963c8e9c9d3830e64f17ec0830ea062f7a | 9b79c3963c8e9c9d3830e64f17ec0830ea062f7a | match |
| AF-R03 | airflow | head_at_merge | 054d185fdf33fd6a7228dfb2d47de0c273a99c6d | 054d185fdf33fd6a7228dfb2d47de0c273a99c6d | match |
| AF-R03 | airflow | merge_base_sha | 4e1b0aa7c52e79eeb99698e6190e6f39ca3cab7f | 4e1b0aa7c52e79eeb99698e6190e6f39ca3cab7f | match |
| AR-01 | arrow | base_at_merge | e92c77564592fadc0d8e6a34964f79d26b9448d4 | e92c77564592fadc0d8e6a34964f79d26b9448d4 | match |
| AR-01 | arrow | head_at_merge | b0bca6261e52b37eba05d3e411312688f2005552 | b0bca6261e52b37eba05d3e411312688f2005552 | match |
| AR-01 | arrow | merge_base_sha | 041cd7069648a16c1bb9eb1c2c1ef1cc2e9b6943 | 041cd7069648a16c1bb9eb1c2c1ef1cc2e9b6943 | match |
| AR-02 | arrow | base_at_merge | 83dda5c312238a2ce6e4d553e689444a8f665606 | 83dda5c312238a2ce6e4d553e689444a8f665606 | match |
| AR-02 | arrow | head_at_merge | 82d44460abea751d738ece30925180885a497859 | 82d44460abea751d738ece30925180885a497859 | match |
| AR-02 | arrow | merge_base_sha | ccaef092c297b8af5d375bc542d908cda8fd415e | ccaef092c297b8af5d375bc542d908cda8fd415e | match |
| AR-03 | arrow | base_at_merge | 5eaae545a4680a7dfa9d55a6848ae64b0d279970 | 5eaae545a4680a7dfa9d55a6848ae64b0d279970 | match |
| AR-03 | arrow | head_at_merge | 530d8272eaf8c2b2404d634a5dbf06780c0cdf66 | 530d8272eaf8c2b2404d634a5dbf06780c0cdf66 | match |
| AR-03 | arrow | merge_base_sha | 5eaae545a4680a7dfa9d55a6848ae64b0d279970 | 5eaae545a4680a7dfa9d55a6848ae64b0d279970 | match |
| AR-04 | arrow | base_at_merge | ccaef092c297b8af5d375bc542d908cda8fd415e | ccaef092c297b8af5d375bc542d908cda8fd415e | match |
| AR-04 | arrow | head_at_merge | dcd6efb924c5464af403021cf932d143785c4f59 | dcd6efb924c5464af403021cf932d143785c4f59 | match |
| AR-04 | arrow | merge_base_sha | 5441c4b10c0ce44315f18b2ff6c6970ad62258de | 5441c4b10c0ce44315f18b2ff6c6970ad62258de | match |
| AR-05 | arrow | base_at_merge | 4f08a9b6d0f1249f3f3246167e18360da52a6f0d | 4f08a9b6d0f1249f3f3246167e18360da52a6f0d | match |
| AR-05 | arrow | head_at_merge | 6c88c332e1e4040da43a0039416c4a9ecb9f83d1 | 6c88c332e1e4040da43a0039416c4a9ecb9f83d1 | match |
| AR-05 | arrow | merge_base_sha | cedb4f8112b9c622dad88e0b6e8e0600f7e52746 | cedb4f8112b9c622dad88e0b6e8e0600f7e52746 | match |
| AR-06 | arrow | base_at_merge | f03f090d0c9fd6c85e046e2790c5d443729f6b30 | f03f090d0c9fd6c85e046e2790c5d443729f6b30 | match |
| AR-06 | arrow | head_at_merge | d3b8e2ff2c7da98cc426a9699c1c99c0f402d677 | d3b8e2ff2c7da98cc426a9699c1c99c0f402d677 | match |
| AR-06 | arrow | merge_base_sha | 4a2668346cf55e01fb97add2bd561392c9e55068 | 4a2668346cf55e01fb97add2bd561392c9e55068 | match |
| AR-07 | arrow | base_at_merge | 8411fedeb85120e889d3d134066c223b04955083 | 8411fedeb85120e889d3d134066c223b04955083 | match |
| AR-07 | arrow | head_at_merge | 2f7ab171f598b474c428c9fe62cbd5afb3ea1e76 | 2f7ab171f598b474c428c9fe62cbd5afb3ea1e76 | match |
| AR-07 | arrow | merge_base_sha | 0bae875bb8d992aab762e7fd81eef24bda7963ad | 0bae875bb8d992aab762e7fd81eef24bda7963ad | match |
| AR-08 | arrow | base_at_merge | f3e09b9b6e4ae9398844354ce0578903e857772a | f3e09b9b6e4ae9398844354ce0578903e857772a | match |
| AR-08 | arrow | head_at_merge | 718c924f1d6965e89806c9369b3f41ffff15c24a | 718c924f1d6965e89806c9369b3f41ffff15c24a | match |
| AR-08 | arrow | merge_base_sha | c544a8bb025d5fb1226637780275c8753f81dcb3 | c544a8bb025d5fb1226637780275c8753f81dcb3 | match |
| AR-R01 | arrow | base_at_merge | cc2265a358717f0039e428b4c8b217153dee54f0 | cc2265a358717f0039e428b4c8b217153dee54f0 | match |
| AR-R01 | arrow | head_at_merge | af47f038c43fd1a3fda6a54e56a57a3f5f8da22d | af47f038c43fd1a3fda6a54e56a57a3f5f8da22d | match |
| AR-R01 | arrow | merge_base_sha | cc2265a358717f0039e428b4c8b217153dee54f0 | cc2265a358717f0039e428b4c8b217153dee54f0 | match |
| SP-01 | spark | base_at_merge | 1d4ab7c7ded0bcdcbfeed801608e911dbec09d89 | 1d4ab7c7ded0bcdcbfeed801608e911dbec09d89 | match |
| SP-01 | spark | head_at_merge | ef6d944449236d1d13074b7149ca249b7984d99f | ef6d944449236d1d13074b7149ca249b7984d99f | match |
| SP-01 | spark | merge_base_sha | 11760e3799374d65372b5fcdca699f4daa2162e6 | 11760e3799374d65372b5fcdca699f4daa2162e6 | match |
| SP-02 | spark | base_at_merge | a6c724ed816bd83cc6b3f5178b462e63b8e85972 | a6c724ed816bd83cc6b3f5178b462e63b8e85972 | match |
| SP-02 | spark | head_at_merge | 20d35667786c03f6c8206a60a21c2f30b4a0fd96 | 20d35667786c03f6c8206a60a21c2f30b4a0fd96 | match |
| SP-02 | spark | merge_base_sha | 93c10d0f3e432329c5b8d4701c24996ab0b370f8 | 93c10d0f3e432329c5b8d4701c24996ab0b370f8 | match |
| SP-03 | spark | base_at_merge | 9612db3fc9c38204b2bf9f724dedb9ec5f636556 | 9612db3fc9c38204b2bf9f724dedb9ec5f636556 | match |
| SP-03 | spark | head_at_merge | 905aadc02f932c213a06b35d8fcdf4357e3ba011 | 905aadc02f932c213a06b35d8fcdf4357e3ba011 | match |
| SP-03 | spark | merge_base_sha | 3319361ca67212d2ae373bb46c5b6f2d80d792a4 | 3319361ca67212d2ae373bb46c5b6f2d80d792a4 | match |
| SP-04 | spark | base_at_merge | c98725a2b9574ba3c9a10567af740db7467df59d | c98725a2b9574ba3c9a10567af740db7467df59d | match |
| SP-04 | spark | head_at_merge | 5e0cccb152d8713f47962633ee826855060ee3eb | 5e0cccb152d8713f47962633ee826855060ee3eb | match |
| SP-04 | spark | merge_base_sha | fbcab01ffb672dda98f6f472da44aed26b59b2a5 | fbcab01ffb672dda98f6f472da44aed26b59b2a5 | match |
| SP-05 | spark | base_at_merge | 01b557d3121ccfc6ab7edeae70f40c52269c814a | 01b557d3121ccfc6ab7edeae70f40c52269c814a | match |
| SP-05 | spark | head_at_merge | 4d9a79a90645af3175292094f0788b303cd18f57 | 4d9a79a90645af3175292094f0788b303cd18f57 | match |
| SP-05 | spark | merge_base_sha | 7a6b98965bf40993ea2e7837ded1c79813bec5d8 | 7a6b98965bf40993ea2e7837ded1c79813bec5d8 | match |
| SP-06 | spark | base_at_merge | 885f4733c413bdbb110946361247fbbd19f6bba9 | 885f4733c413bdbb110946361247fbbd19f6bba9 | match |
| SP-06 | spark | head_at_merge | cb28f909e8b34f452ce84b2c9489d5ec4ed0523d | cb28f909e8b34f452ce84b2c9489d5ec4ed0523d | match |
| SP-06 | spark | merge_base_sha | 4274fb8806c25519cac829d00b01132fe08c0cac | 4274fb8806c25519cac829d00b01132fe08c0cac | match |
| SP-07 | spark | base_at_merge | a1ac5c57c7b79fb70656638d284b77dfc4261d35 | a1ac5c57c7b79fb70656638d284b77dfc4261d35 | match |
| SP-07 | spark | head_at_merge | 86a8d931ec64ef4a61ac6b88021e31f8733c77e5 | 86a8d931ec64ef4a61ac6b88021e31f8733c77e5 | match |
| SP-07 | spark | merge_base_sha | db7f346729d481f6ea6fcc88e381fda33de9b3f1 | db7f346729d481f6ea6fcc88e381fda33de9b3f1 | match |
| SP-08 | spark | base_at_merge | c4d5390dd032d17a40ad50e38f0ed7bd9bbd4698 | c4d5390dd032d17a40ad50e38f0ed7bd9bbd4698 | match |
| SP-08 | spark | head_at_merge | 0a7222901f32d414cfffd4bcec66d2a2f042dde9 | 0a7222901f32d414cfffd4bcec66d2a2f042dde9 | match |
| SP-08 | spark | merge_base_sha | 264d8fd7b8f2a653ddaa027adc7a194d017c9eda | 264d8fd7b8f2a653ddaa027adc7a194d017c9eda | match |
| AF-D01 | airflow | base_at_merge | 391dc97b92665c776bbff47d691a2410f5ad2c57 | 391dc97b92665c776bbff47d691a2410f5ad2c57 | match |
| AF-D01 | airflow | head_at_merge | aaee331b894f5f7221748db5caf364841e5e18d3 | aaee331b894f5f7221748db5caf364841e5e18d3 | match |
| AF-D01 | airflow | merge_base_sha | 39e2e70695a24e29f0000fad6c3629be81adacd2 | 39e2e70695a24e29f0000fad6c3629be81adacd2 | match |

## 5. Commands

Run (from the codeatlas-eval root; stops before a case if the store drive has < 500 MB free):

```
python scripts/run_governance_cases.py <case dirs...> \
    --codeatlas-src C:/Users/4STAR/Documents/challenge-build/codeatlas-bd13777/src \
    --codeatlas-sha bd137772c1a682c3d917a8dd431364acb67fa4e8 \
    --python C:/Users/4STAR/Documents/codeatlas-semantic/.venv/Scripts/python.exe \
    --store C:/Users/4STAR/Documents/challenge-build/governance-store
```

Order actually run: AF-01, then the other 27 scored cases and AF-D01 in one call, then AR-03 and SP-04 after the set-3 fetch.

Each case's CodeAtlas command (as written in its `run.json` `command`):

```
codeatlas collect-frozen --case eval/cases/<ID> --repo-path eval/repos/<repo> --store <store>
```

It is executed as
`<venv python> -I -c "import sys; sys.path.insert(0, '<bd13777>/src'); from codeatlas.cli import app; app(prog_name='codeatlas')" collect-frozen ...`.
Environment variables whose names contain TOKEN, SECRET, PASSWORD, AUTH, JIRA or GITHUB are removed, and
`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1` are set.

Audit, score, test:

```
python scripts/audit_private.py eval/cases/*/run/* eval/dev_cases/AF-D01/run/*   # 0 problems
python scripts/score_governance.py                                               # writes eval/results/governance_fyp1_v1/
python -m unittest discover -s tests                                             # whole suite OK (count in the PR)
```

CA-08: PR #8 checked with `gh api repos/codeatlas-fyp/codeatlas-eval/pulls/8 --jq .merged` → `false`. No CH case was
run, and the runner refuses `eval/challenge/` paths without `--allow-challenge`.

## 6. Local paths in the committed run files

Before committing, local path prefixes in every `run.json`, `run.log` and `run.trial1.*` under `eval/cases/*/run/`
and `eval/dev_cases/AF-D01/run/` were replaced (longest first; backslash, JSON-escaped and forward-slash forms). Nothing
else was changed: every changed `.json` still parses. The untouched originals (64 files, same relative paths) are in
`C:\Users\4STAR\Documents\challenge-build\governance-raw\`, outside the repository.

| Local prefix | Replaced by | Occurrences |
|---|---|---|
| `C:\Users\4STAR\Documents\challenge-build\codeatlas-bd13777` | `<codeatlas-src>` | 12 (4 each in the `run.trial1.log` of AF-01, AR-03, SP-04: traceback frames) |
| `C:\Users\4STAR\Documents\codeatlas-eval` | `<eval-repo>` | 0 |
| any other `C:\Users\4STAR` | `<home>` | 0 |

This document and the report keep the real paths, because they describe this machine's run.

## 7. Outputs

- `eval/cases/<ID>/run/run.json` and `run.log` (and `run.trial1.*` for AF-01, AR-03, SP-04); `eval/dev_cases/AF-D01/run/`.
- Full bundles: `C:\Users\4STAR\Documents\challenge-build\governance-store\<bundle_hash>\{bundle.json,verdict.json}`
  (98 MB, outside the repository and the package; they hold commit messages and people).
- `eval/results/governance_fyp1_v1.md` and `eval/results/governance_fyp1_v1/*.csv, metrics.json`.
