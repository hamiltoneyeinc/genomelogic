# Owner Launch Checklist — GenomeLogic (v1.0.0)

**Status:** Locally staged and verified. Zero external pushes, deposits, emails, or social posts have been executed (Human Gate #1).

## Pre-Release Verification (Completed Locally)
- [x] Lean 4.33.1 build clean (`0` errors, `0` warnings, `0` `sorry`, 32 theorems)
- [x] `CheckAxioms.lean` verified standard axioms only (`[propext, Classical.choice, Quot.sound]`)
- [x] `leanchecker GenomeLogic` exit code `0` (`receipts/leanchecker_status.txt`)
- [x] Independent second-implementation verifier passed (`77` checks, `0` discrepancies, `receipts/verifier_log.txt`)
- [x] Typst manuscript compiled (`paper/genomelogic_paper.pdf`, 8 pages, visually inspected at 100% zoom)
- [x] Visual proof card generated and visually verified (`figures/visual_proof_card.png`, `1280x720`)
- [x] `SHA256SUMS` generated and verified via `bash launch/launch_genomelogic.sh --verify`
- [x] Release gates passed (`paper-style`, `monetization-gate`, `launch-pack-gate`)

## Owner Execution Steps (Only After Explicit Approval)
1. **GitHub Public Repo:** Create `hamiltoneyeinc/genomelogic` (MIT), push local commit + tag `v1.0.0`.
2. **Zenodo Deposit:** Upload `paper/genomelogic_paper.pdf`, code archive, and `zenodo.json` to mint DOI; backfill DOI into `README.md`, `CITATION.cff`, and launch drafts.
3. **ClinGen / VCEP Responsible Disclosure (Optional Draft First):** Share `cspec-lint` patch report with ClinGen SVI / CSpec maintainers (specifically `GN009`, `GN019`, `GN104`, `GN165` Rule 4 `<=` inversions).
4. **Journal Submission:** Submit `paper/genomelogic_paper.pdf` + `launch/JOURNAL_COVER_LETTER.md` to target journal (*Nature Medicine*, *AJHG*, or *Genetics in Medicine*); pause before final Submit click if agent-assisted.
5. **Identity & Social Launch:** Complete `/root/publication-kits/20261215-breakthroughs/shared/x_rebrand_packet.md` if not yet done; post `launch/draft_x_thread.md` (with `figures/visual_proof_card.png`), `launch/draft_show_hn.md`, and `launch/draft_domain_community.md` during `09:00–11:00 ET`.
6. **Personal Site Update:** Publish `site-update-genomelogic/post.md` once DOI and GitHub URL are live.
