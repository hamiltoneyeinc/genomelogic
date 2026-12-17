#let rec = json("../receipts/genomelogic_master_receipts.json")
#let cs = rec.cspec
#let er = rec.erepo
#let cv = rec.clinvar
#let vc = rec.vci
#let kap = rec.holdout_proxy_kappa
#let st_all = rec.stratified_sensitivity_pp3_pm1
#let st_mh = st_all.missense_within_gene_stratified
#let st_m = st_all.missense_only_pooled
#let st_mg = st_all.missense_matched_genes_pooled

#let fmt_int(n) = {
  let s = str(n)
  let out = ""
  let len = s.len()
  for (i, ch) in s.clusters().enumerate() {
    if i > 0 and calc.rem(len - i, 3) == 0 {
      out += ","
    }
    out += ch
  }
  out
}
#let fixed(x, digits) = {
  let r = calc.round(float(x), digits: digits)
  let neg = r < 0
  let ar = if neg { -r } else { r }
  let parts = str(ar).split(".")
  let frac = if parts.len() > 1 { parts.at(1) } else { "" }
  let pad = if frac.len() < digits { "0" * (digits - frac.len()) } else { "" }
  (if neg { "-" } else { "" }) + parts.at(0) + (if digits > 0 { "." + frac + pad } else { "" })
}
#let pct1(num, den) = fixed(100.0 * num / den, 1) + "%"
#let pct2(num, den) = fixed(100.0 * num / den, 2) + "%"
#let krow(t, p) = kap.find(x => x.truth == t and x.pair == p)
#let kf_pm1 = krow("t_func", "PP3xPM1")
#let kf_pm2 = krow("t_func", "PP3xPM2")
#let kf_pp2 = krow("t_func", "PP3xPP2")
#let kf_m12 = krow("t_func", "PM1xPM2")
#let kh_pm1 = krow("t_hold", "PP3xPM1")
#let kh_pm2 = krow("t_hold", "PP3xPM2")
#let kh_pp2 = krow("t_hold", "PP3xPP2")
#let kh_m12 = krow("t_hold", "PM1xPM2")

#let ct(key, body) = link(label(key), body)
#let entry(key, body) = [#par(hanging-indent: 1.4em, body)#label(key)]

#set document(
  title: "Formal Analysis and Structural Audit of Clinical Variant Classification Specifications: Non-Monotonicity, Operator-Inversion Defects, and Proxy-Labelled Evidence Double-Counting in NIH/ClinGen and ClinVar",
  author: "Christopher Hamilton, O.D.",
)
#set page(
  paper: "us-letter",
  margin: (x: 0.82in, y: 0.74in),
  numbering: "1",
  number-align: center,
)
#set text(font: "New Computer Modern", size: 9.8pt)
#set par(justify: true, leading: 0.53em, spacing: 0.80em)
#set heading(numbering: "1.1")
#show heading.where(level: 1): set text(size: 11.4pt)
#show heading.where(level: 1): set block(above: 1.10em, below: 0.48em)
#show heading.where(level: 2): set text(size: 10.1pt)
#show heading.where(level: 2): set block(above: 0.90em, below: 0.42em)
#show link: set text(fill: rgb("#0071BC"))
#show ref: set text(fill: rgb("#0071BC"))

#set figure(gap: 0.50em)
#show figure.caption: it => block(width: 100%, {
  set align(left)
  set text(size: 8.3pt)
  set par(justify: false, leading: 0.46em)
  it
})
#set table(
  stroke: none,
  inset: (x: 3.6pt, y: 3.0pt),
  fill: (_, row) => if row > 0 and calc.even(row) { luma(246) } else { none },
)
#show table: set text(size: 8.0pt)
#show table: set par(justify: false, leading: 0.46em)

#align(center)[
  #set par(justify: false)
  #text(size: 14.2pt, weight: "bold")[
    Formal Analysis and Structural Audit of Clinical Variant Classification Specifications: Non-Monotonicity, Operator-Inversion Defects, and Proxy-Labelled Evidence Double-Counting in NIH/ClinGen and ClinVar
  ]
  #v(0.45em)
  #text(size: 10.2pt)[
    *Christopher Hamilton, O.D.*#footnote[Independent clinical researcher; ORCID `0009-0007-5367-8615`. Reproducible Lean 4.33.1 proof suite (32 theorems), standalone `cspec-lint` JSON verification and repair utility, independent second-implementation verification suite (77 checks, 0 discrepancies), and SHA-256 pinned December 2026 registry snapshots accompany this manuscript (Section 4).]
  ]
  #v(0.18em)
  #text(size: 8.8pt)[December 2026]
]

#v(0.4em)
#align(center, text(size: 10.2pt, weight: "bold")[Abstract])
#pad(x: 0.22in)[
  Clinical genomics relies on published NIH/ClinGen Criteria Specification (CSpec) JSON rules, the Variant Curation Interface (VCI), and ACMG/AMP or Tavtigian point frameworks without automated formal syntax verification. Auditing all #cs.n_rulesets RuleSets across #cs.n_svi_docs live CSpec documents, the pinned VCI calculator source, #fmt_int(er.n_active_curations) active 3-star ClinGen eRepo curations, and #fmt_int(cv.total_scvs) ClinVar submissions reveals four structural findings. First, under schema partition semantics and 16 ACMG/ClinGen mutual-exclusion rules, #cs.level2_admissible_path_templates/#cs.n_distinct_main_templates distinct `mainRules` templates (#cs.level2_admissible_path_rulesets/#cs.n_main_total RuleSets, #pct1(cs.level2_admissible_path_rulesets, cs.n_main_total): #cs.level2_p_to_vus RuleSets downgrading Pathogenic to VUS and #cs.level2_lp_to_vus downgrading Likely Pathogenic to VUS) fail monotonicity when valid pathogenic evidence is added; #er.live_nonmono_hits.len() of #fmt_int(er.n_curations_in_75_defective) active curations governed by those RuleSets (across #er.n_defective_rs_with_live_hit/75 specifications, including 4 strictly post-release curations in _GFAP_ and _GAMT_) trigger literal CSpec downgrades. Second, #cs.point_anomalies.len()/#cs.n_point_total published `pointRules` RuleSets (#{pct1(cs.point_anomalies.len(), cs.n_point_total)})—including _TP53_ (`GN009`), two Glaucoma specifications (`GN019`, `GN104`), and the December 2026 X-linked Inherited Retinal Disease specification (`GN165`)—invert `<=` to `>=` in Rule 4 (`Likely Benign`), creating an unclassified dead zone on scores `-6..-3` (or `-6..-2`) under every evaluation semantics and matching both `Likely Benign` and `Pathogenic` at scores `>= 10`. Third, excluding computational and hotspot codes from proxy labels estimates `PP3 x PM1` class-conditional inflation under functional-assay labels ($kappa_1 / kappa_0 = #fixed(kf_pm1.ratio_k1_over_k0, 3)$, 95% CI [#fixed(kf_pm1.ratio_ci95.at(0), 3), #fixed(kf_pm1.ratio_ci95.at(1), 3)], +#fixed(kf_pm1.delta_tavtigian_pts, 2) Tavtigian points), persisting under within-gene stratified missense analysis across #st_mh.n_matched_genes matched genes ($kappa_1 / kappa_0 = #fixed(st_mh.ratio_k1_over_k0, 3)$, 95% CI [#fixed(st_mh.ratio_ci95.at(0), 3), #fixed(st_mh.ratio_ci95.at(1), 3)], +#fixed(st_mh.delta_tavtigian_pts, 2) points), while #fmt_int(er.pejaver_cap_inactive_le4)/#fmt_int(er.pejaver_total) (#pct1(er.pejaver_cap_inactive_le4, er.pejaver_total)) live `PP3 + PM1` curations sit at or below Pejaver's 4-point ceiling (#er.pejaver_cap_lt4 strictly below, #er.pejaver_cap_eq4 at 4 points). Fourth, #fmt_int(cv.unreproducible_strict)/#fmt_int(cv.pure_code_scvs) (#pct2(cv.unreproducible_strict, cv.pure_code_scvs)) pure-code ClinVar submissions are unreproducible from their reported criterion lists. We formalize general monotonicity, conservative envelope dichotomy, and Bayes-factor dependence in Lean 4.33.1 and release `cspec-lint`, whose `repairGe` and Rule 4 patches eliminate syntactic non-monotonicity and interval inversions (0/90 and 0/54).
]

= Introduction

Clinical variant interpretation translates genetic, functional, and computational evidence into five-tier germline classifications—Pathogenic (P), Likely Pathogenic (LP), Uncertain Significance (VUS), Likely Benign (LB), and Benign (B)—under the ACMG/AMP guidelines (#ct("richards2015")[Richards et al., 2015]). Over the past decade, the NIH-funded Clinical Genome Resource (ClinGen) Sequence Variant Interpretation (SVI) working group and gene-specific Variant Curation Expert Panels (VCEPs) have encoded gene-level rule adaptations in a public Criteria Specification (CSpec) JSON registry (`cspec.genome.network`) supporting both counting-based `mainRules` and Bayesian `pointRules` (#ct("tavtigian2018")[Tavtigian et al., 2018]\; #ct("tavtigian2020")[Tavtigian et al., 2020]), alongside the web-based Variant Curation Interface (VCI) calculator (`PathogenicityCalculator.js`). As clinical genetics transitions toward automated point-based specifications incorporating calibrated computational predictors (#ct("pejaver2022")[Pejaver et al., 2022]\; #ct("cheng2023")[Cheng et al., 2023]), machine-readable CSpec files serve as an increasingly important reference for automated pipelines.

Two structural invariants are central to ACMG/AMP counting and point-interval specifications. First, for independent, clinically admissible pathogenic evidence sets, rule-table _monotonicity_ is an intended design requirement: adding a valid pathogenic criterion should not lower a variant from Pathogenic or Likely Pathogenic to VUS. (As Theorem 4 establishes, monotonicity is a rule-table invariant for independent criteria rather than a universal law of correlated Bayesian updating.) Second, for score-based `pointRules`, _ordered interval soundness_ requires the five score bands to form a complete, disjoint, non-decreasing partition of the integer score line without unclassified dead zones or multi-class overlaps. Because CSpec JSON documents are authored without automated formal syntax gates, structural errors embedded in shared templates propagate silently across dozens of gene specifications.

#figure(
  image("../figures/fig1_cspec_defects.pdf", width: 100%),
  caption: [*Offline literal evaluation of published NIH/ClinGen CSpec registry JSON (`cspec.genome.network`, 252 SVI documents, 260 RuleSets).* *A.* Under schema partition semantics and 16 ACMG/ClinGen mutual-exclusion rules ($A_v (S)$), 75/90 `mainRules` RuleSets (83.3%, 19/23 templates) fail monotonicity (60 RuleSets exhibit P->VUS downgrades; 15 exhibit LP->VUS downgrades) and 15/54 `pointRules` RuleSets (27.8%) invert Rule 4's upper bound. Syntactic repair (`cspec-lint --repair`, applying `repairGe` to `mainRules` and restoring `<=` in Rule 4) eliminates all syntactic defects (0/90 and 0/54). *B.* Exact integer score evaluation of Rule 4 (`Likely Benign`) in `GN001` versus the 15 inverted specifications (`GN009` _TP53_, `GN019`/`GN104` Glaucoma, `GN165` X-linked IRD, and 11 others): encoding `>=-2` or `>=-1` leaves `-6..-3` (or `-6..-2`) with zero firing rules under every evaluation semantics and matches both `Likely Benign` and `VUS`/`LP`/`P` at higher scores under unordered set evaluation.]
) <fig-cspec>

We combine machine-checked Lean 4.33.1 theorems (#ct("demoura2021")[de Moura & Ullrich, 2021]) with a reproducible empirical audit spanning four public layers: (i) all #cs.n_svi_docs live CSpec documents (#cs.n_rulesets RuleSets), (ii) the pinned VCI `PathogenicityCalculator.js` source code, (iii) all #fmt_int(er.n_active_curations) active 3-star ClinGen eRepo curations, and (iv) all #fmt_int(cv.total_scvs) ClinVar submissions (#ct("landrum2020")[Landrum et al., 2020], December 15, 2026 release). Every general algebraic theorem and representative witness is machine-checked in Lean 4 (32 theorems); the registry JSON, eRepo, ClinVar, and VCI analyses are verified outside the Lean kernel in Python and independently reproduced by a second implementation with 0 discrepancies across 77 checks (Section 4).

Our audit establishes four main results:
1. *Template-Inherited Admissible Non-Monotonicity in `mainRules`:* Across #cs.n_distinct_main_templates distinct `mainRules` templates spanning #cs.n_main_total RuleSets, exact-equality conditions (#fmt_int(cs.operator_counts.at("==1")) `==1`, #cs.operator_counts.at("==2") `==2`, #cs.operator_counts.at("==3") `==3`) cause #cs.level2_admissible_path_templates/#cs.n_distinct_main_templates templates (#cs.level2_admissible_path_rulesets/#cs.n_main_total RuleSets, #pct1(cs.level2_admissible_path_rulesets, cs.n_main_total)) to fail monotonicity even under all 16 ACMG/ClinGen mutual exclusions, affecting #er.live_nonmono_hits.len() of #fmt_int(er.n_curations_in_75_defective) live 3-star curations governed by those specifications (#er.n_defective_rs_with_live_hit/75 RuleSets, including 4 strictly post-release curations in _GFAP_ and _GAMT_).
2. *Published Registry Operator-Inversion Defect in `pointRules`:* Exactly #cs.point_anomalies.len()/#cs.n_point_total `pointRules` RuleSets (#pct1(cs.point_anomalies.len(), cs.n_point_total)) invert `<=` to `>=` in Rule 4 (`Likely Benign`), leaving integer scores `-6..-3` (or `-6..-2`) with zero matching rules and triggering multi-class overlap at every score `>= -1` under unordered evaluation (@fig-cspec B), affecting three active ophthalmic specifications: two Glaucoma CSpecs (`GN019`, `GN104`) and the X-linked Inherited Retinal Disease CSpec (`GN165`, approved December 4, 2026).
3. *Proxy-Labelled Estimates of `PP3 x PM1` Dependence and the Pejaver-Cap Coverage Gap:* Holding computational and hotspot criteria out of proxy ground-truth labels yields `PP3 x PM1` class-conditional inflation ($kappa_1 / kappa_0 = #fixed(kf_pm1.ratio_k1_over_k0, 3)$, +#fixed(kf_pm1.delta_tavtigian_pts, 2) Tavtigian points under `PS3`/`BS3`), which persists under within-gene stratified missense restriction across #st_mh.n_matched_genes matched genes ($kappa_1 / kappa_0 = #fixed(st_mh.ratio_k1_over_k0, 3)$, 95% CI [#fixed(st_mh.ratio_ci95.at(0), 3), #fixed(st_mh.ratio_ci95.at(1), 3)], +#fixed(st_mh.delta_tavtigian_pts, 2) points). Meanwhile, #fmt_int(er.pejaver_cap_inactive_le4)/#fmt_int(er.pejaver_total) (#pct1(er.pejaver_cap_inactive_le4, er.pejaver_total)) live `PP3 + PM1` curations have combined weights at or below Pejaver's 4-point ceiling (#er.pejaver_cap_lt4 strictly below, #er.pejaver_cap_eq4 at 4 points), where a flat ceiling leaves recorded weights unchanged.
4. *ClinVar Structured-Code Reproducibility Gap and Verified Tooling:* Among #fmt_int(cv.pure_code_scvs) pure structured-code ClinVar submissions (#pct2(cv.pure_code_scvs, cv.total_scvs) of all SCVs), #fmt_int(cv.richards_vs_tavtigian_discordant) (#pct2(cv.richards_vs_tavtigian_discordant, cv.pure_code_scvs)) change class between standard Richards 2015 and Tavtigian 2020, and #fmt_int(cv.unreproducible_strict) (#pct2(cv.unreproducible_strict, cv.pure_code_scvs)) are unreproducible from their reported criterion lists under any standard variant of either framework (including #cv.ophth_ird_unreproducible_scvs/#cv.ophth_ird_pure_scvs across a 39-gene ophthalmic Mendelian disease panel).

= Formal Framework and Lean 4 Theorems

We separate kernel-checked mathematical properties (`GenomeLogic` Lean 4.33.1 library, 32 theorems) from the Python registry audit. Let $alpha$ be a finite universe of strength-qualified criteria, let $cal(C)_P = {"VUS" < "LP" < "P"}$ be the pathogenic linear order, and let $cal(C)_5 = {"B" < "LB" < "VUS" < "LP" < "P"}$ be the five-tier linear order. A pathogenic CSpec `mainRules` specification is a finite list $R$ of rules $r = ((B_1, "op"_1), dots, (B_m, "op"_m), c_r)$, where each condition tests $|S inter B_i|$ against $"op"_i in {== k, >= k}$ and returns the strongest firing class $c_r in cal(C)_P$ (defaulting to VUS). (Benign `mainRules` and cross-axis conflict rules are audited empirically in Section 3.)

== Monotonicity of Threshold Rules, Signed Additive Points, and Ordered Interval Partitions

*Theorem 1* (`evalRules_mono_of_allGe`, `repairGe_mono`, `evalRules_le_repairGe`). _For any finite criterion type $alpha$ and any rule list $R$ whose conditions use only `>=` operators, `evalRules` is monotone under set inclusion: $S subset.eq T => "evalRules"(R, S) <= "evalRules"(R, T)$. Consequently, the syntactic transformation `repairGe` replacing every `== k` condition with `>= k` yields a provably monotone ruleset dominating $R$ everywhere: $"evalRules"(R, S) <= "evalRules"("repairGe"(R), S)$._

*Theorem 2* (`evalAdditivePoints_mono`, `evalSignedPoints_mono_nonneg_added`, `orderedIntervalPartition_mono`, `orderedIntervalPartition_no_overlap`). _For any non-negative weights $w : alpha -> NN$ and monotone threshold map $tau : NN -> cal(C)_P$, $S |-> tau(sum_(c in S) w(c))$ is monotone under set inclusion. More generally, for signed five-tier weights $w : alpha -> ZZ$ and any monotone threshold map $tau : ZZ -> cal(C)_5$, adding non-negative (pathogenic) criteria ($w(c) >= 0$ for $c in T without S$) never decreases the five-tier call. Moreover, any list of integer `PointIntervalRule` bands forming a complete, disjoint, non-decreasing partition of $ZZ$ (`IsOrderedIntervalPartition`) induces a unique monotone map $tau : ZZ -> cal(C)_5$ and satisfies $not "HasIntervalOverlap"$._

Theorems 1–2 localize why counting non-monotonicity arises from `==` constraints in `mainRules` and specify exact soundness conditions (completeness, disjointness, and non-decreasing tier order) for signed five-tier `pointRules`.

== Conservative Envelope vs. Upward Syntactic Repair Dichotomy

Let $(P, <=)$ be a finite partial order, $A : P -> "Prop"$ a decidable clinical admissibility predicate encoding mutual exclusions, and $L : P -> C$ a base classifier into a linear order $C$ serving as an upper bound for conservative repair.

*Theorem 3* (`conservativeEnvelope_mono`, `conservativeEnvelope_le`, `conservativeEnvelope_greatest`, `conservativeEnvelope_unique`, `upperClosure_can_exceed_L`, `conservative_envelope_downgrades_buggy_spec`). _On admissible states, define the conservative monotone envelope $G(S) := min { L(T) mid(|) S <= T and A(T) }$ and upper monotone closure $U(S) := max { L(T) mid(|) T <= S and A(T) }$. Then: (i) $G$ is monotone on admissible states; (ii) $G(S) <= L(S)$ for all admissible $S$; (iii) $G$ is the unique greatest monotone function bounded above by $L$; (iv) there exist non-monotone labelings $L$ where $U(S) > L(S)$ while $G(S) <= L(S)$; and (v) on the transcribed `GN001` ruleset, every monotone classifier $F <= L$ must downgrade the Pathogenic set ${"PVS1", "PS4", "PM2_Sup"}$ to `VUS` because adding admissible `PS2_Very Strong` yields `VUS`._

Part (v) resolves a crucial practical distinction: when non-monotonicity stems from an *accidental* `== 1` omission (such as omitting `VS >= 2`), applying the conservative lower envelope $G$ would cause mass downgrades to VUS, so upward syntactic repair (`repairGe`, which `cspec-lint --repair` implements) is required; conversely, $G$ characterizes the unique non-overcalling envelope strictly when an expert panel intends a deliberate clinical ceiling on a superset.

== Exact Class-Conditional Bayes-Factor Dependence Identity

Define class-conditional dependence factors $kappa_d := P(A, B | D = d) / (P(A | D = d) P(B | D = d))$ for $d in {0, 1}$.

*Theorem 4* (`bayes_factor_dependence_exact`, `naive_overstates_iff`, `naive_exact_iff`, `pp3_pm1_lp_threshold_collapse`, `correlated_bayes_nonmonotone_of_strong_dependence`). _For strictly positive class-conditional probabilities:_
$ "LR"_(A B) = "LR"_A dot "LR"_B dot (kappa_1 / kappa_0). $
_Naive multiplication strictly overstates pathogenic support ($"LR"_(A B) < "LR"_A "LR"_B$) if and only if $kappa_1 < kappa_0$, and is exact if and only if $kappa_1 = kappa_0$ (even when $kappa_1 = kappa_0 != 1$). At the Tavtigian Likely Pathogenic odds floor ($O_"naive" = 9$, 90% posterior probability), any $kappa_1 / kappa_0 < 1$ reduces the true posterior below 90%, and any $kappa_1 / kappa_0 <= 1/2$ reduces the true posterior to at most $9/11 approx 81.8%$ (strictly below 90%). Finally, whenever $"LR"_B dot (kappa_1 / kappa_0) < 1$, coherent Bayesian updating gives $"LR"_(A B) < "LR"_A$—proving formally that correlated Bayesian updating is not universally monotone._

= Empirical Audit of NIH/ClinGen and ClinVar Infrastructure

== Published CSpec Registry Audit (`260` RuleSets, `23` Distinct Templates)

We retrieved the complete live `cspec.genome.network` registry (`all_svi_rulesets.json`, #cs.n_svi_docs SVI documents, #cs.n_rulesets RuleSets, SHA-256 `6f980c839a20...`): #cs.n_main_only declare `mainRules` only, #cs.n_point_only declare `pointRules` only, #cs.n_both (`GN001`, the root ACMG/AMP 2015 specification) declares both, and #cs.n_empty have empty `rules: {}`.

*Schema Partition Semantics and Mutual Exclusions.* Across the #cs.n_main_total `mainRules` RuleSets, #cs.n_main_explicit_only populate explicit `applicableCriteriaCodes` lists on every condition, while #cs.n_main_partition_fallback (including `GN001` and `GN157`) leave `applicableCriteriaCodes` empty to inherit all criteria matching `partitionPath` (e.g., `Pathogenic.Very Strong`). We evaluate every condition using its explicit code list when non-empty and `partitionPath` matching otherwise. Across all #cs.n_main_total `mainRules` RuleSets, we count #fmt_int(cs.operator_counts.at("==1")) `==1`, #cs.operator_counts.at("==2") `==2`, and #cs.operator_counts.at("==3") `==3` conditions, deduplicating into #cs.n_distinct_main_templates distinct rule-operator templates.

To avoid artificial counterexamples, we require *unique base-criterion sets* (no criterion family applied twice at different strengths) and enforce *16 clinical mutual-exclusion pairs* ($A_v (S)$): `PVS1` with `PM4`, `PP3`, `BP7`, or `BP1` (#ct("aboutayoun2018")[Abou Tayoun et al., 2018]); `PS1` with `PM5` or `BP7`; `PM2` with `BA1`, `BS1`, or `BS2` (#ct("ghosh2018")[Ghosh et al., 2018]); `PP3` with `BP4`; `PS3` with `BS3` (#ct("brnich2020")[Brnich et al., 2020]); `PP1` with `BS4`; `PM5` or `PM1` with `BP7`; `PM4` with `BP3`; and `PS2` with `PM6`. Even under $A_v (S)$, #cs.level2_admissible_path_templates/#cs.n_distinct_main_templates templates (#cs.level2_admissible_path_rulesets/#cs.n_main_total RuleSets, #pct1(cs.level2_admissible_path_rulesets, cs.n_main_total)) exhibit at least one admissible superset downgrade to VUS (#cs.level2_p_to_vus RuleSets with P->VUS drops and #cs.level2_lp_to_vus with LP->VUS drops; zero additional RuleSets have exclusively P->LP drops, though multiple defective RuleSets also exhibit P->LP drops). All #cs.n_main_partition_fallback partition-level RuleSets inherit the 2015 `Very Strong == 1` constraint (authored when `PVS1` was the sole Very Strong criterion, before `PS2`, `PS3`, and `PM3` upgrades); #cs.level2_admissible_path_explicit_only/#cs.n_main_explicit_only (#pct1(cs.level2_admissible_path_explicit_only, cs.n_main_explicit_only)) fully explicit VCEP specifications also fail monotonicity (@tbl-cspec).

#figure(
  table(
    columns: (2.35fr, 0.9fr, 0.85fr, 1.9fr),
    align: (left, right, right, left),
    table.hline(stroke: 1.1pt),
    [*Offline CSpec Registry Audit Stratum*], [*Defective*], [*Share*], [*Structural Mechanism*],
    table.hline(stroke: 0.6pt),
    [Syntactic unique-base (`mainRules`)], [#cs.level1_syntactic_path_rulesets / #cs.n_main_total], [#pct1(cs.level1_syntactic_path_rulesets, cs.n_main_total)], [`==1` on Very Strong / Strong; omits `VS >= 2`],
    [Admissible $A_v (S)$ pathogenic (`mainRules`)], [#cs.level2_admissible_path_rulesets / #cs.n_main_total], [#pct1(cs.level2_admissible_path_rulesets, cs.n_main_total)], [#cs.level2_admissible_path_templates/#cs.n_distinct_main_templates templates (#cs.level2_p_to_vus P->VUS, #cs.level2_lp_to_vus LP->VUS)],
    [  Explicit-code VCEP RuleSets only], [#cs.level2_admissible_path_explicit_only / #cs.n_main_explicit_only], [#pct1(cs.level2_admissible_path_explicit_only, cs.n_main_explicit_only)], [Uses strictly panel-declared `applicableCriteriaCodes`],
    [  Partition-level RuleSets (incl. `GN001`)], [#cs.level2_admissible_path_partition_fallback / #cs.n_main_partition_fallback], [#pct1(cs.level2_admissible_path_partition_fallback, cs.n_main_partition_fallback)], [Root ACMG/AMP 2015 + SVI strength partitions],
    [Admissible $A_v (S)$ benign (`mainRules`)], [#cs.level2_ben_rulesets / #cs.n_main_total], [#pct1(cs.level2_ben_rulesets, cs.n_main_total)], [#cs.level2_ben_templates/#cs.n_distinct_main_templates templates (`==1` on Benign Strong)],
    [Live eRepo curations (75 defective specs)], [#er.live_nonmono_hits.len() / #fmt_int(er.n_curations_in_75_defective)], [#pct2(er.live_nonmono_hits.len(), er.n_curations_in_75_defective)], [#er.n_defective_rs_with_live_hit/75 specs; 4 post-approval, 1 same-day, 23 prior],
    [`pointRules` Rule 4 operator inversion], [#cs.point_anomalies.len() / #cs.n_point_total], [#pct1(cs.point_anomalies.len(), cs.n_point_total)], [6 `>=-2` (_TP53_, 2 Glaucoma); 9 `>=-1` (`GN165` IRD)],
    [After `cspec-lint --repair` (`repairGe` + `<=`)], [0 / 90 & 0 / 54], [0.0%], [Syntactic `==` -> `>=`; Rule 4 upper bound restored to `<=`],
    table.hline(stroke: 1.1pt),
  ),
  caption: [*Structural audit of published NIH/ClinGen CSpec registry JSON under offline literal evaluation.* All 75 pathogenic non-monotone `mainRules` RuleSets retain at least one admissible witness under all 16 mutual exclusions ($A_v (S)$); live eRepo denominator is all #fmt_int(er.n_curations_in_75_defective) active curations governed by those 75 RuleSets (#pct2(er.live_nonmono_hits.len(), er.n_active_curations) of all #fmt_int(er.n_active_curations) active eRepo curations). Every row count was independently verified by a second implementation with 0 discrepancies across 77 checks.]
) <tbl-cspec>

*Published Registry `pointRules` Operator-Inversion Defect (15/54 RuleSets).* Auditing all #cs.n_point_total `pointRules` RuleSets across $[-12, +16]$ uncovered a literal syntax defect in #cs.point_anomalies.len() published specifications (#pct1(cs.point_anomalies.len(), cs.n_point_total)): Rule 4 (`Likely Benign`) specifies two lower bounds—`>=-6` AND `>=-2` in 6 specifications (`GN009` _TP53_ v2.4, `GN019` Glaucoma v2.1, `GN104` Glaucoma v2.0, `GN024` _DICER1_ v1.5, `GN027` Cerebral Creatine v2.1, `GN125` Pulmonary Hypertension v2.0), and `>=-6` AND `>=-1` in 9 specifications (`GN165` X-linked Inherited Retinal Disease v1.0 approved December 4, 2026, `GN159` Myeloid Malignancy v1.0, and 7 Limb Girdle Muscular Dystrophy specifications `GN180`, `GN184`–`GN189`). Under *every* evaluation semantics, scores `{-6, -5, -4, -3}` (or `{-6..-2}`) match zero rules (an unclassified dead zone). At scores `>= -1` (including `+10` Pathogenic), both `Likely Benign` and the higher tier match simultaneously: an ordered first-match engine checking Pathogenic before Likely Benign still returns Pathogenic, whereas unordered or conflict-flagging set evaluation triggers a multi-class collision (@fig-cspec B). Both representative encodings are verified in Lean 4 (`glaucoma_tp53_pointRules_inversion_bug`, `xlird_gn165_pointRules_inversion_bug`).

== Live 3-Star ClinGen eRepo Witnesses and VCI Source Divergence

Of #fmt_int(er.n_active_curations) non-retracted 3-star ClinGen eRepo curations (0 unparsed tokens), #fmt_int(er.n_curations_in_main_cspec) belong to genes with a `mainRules` specification and #fmt_int(er.n_curations_in_75_defective) (#fmt_int(er.n_curations_path_only_in_75) pathogenic-only) belong to the 75 non-monotone RuleSets. Exactly *#er.live_nonmono_hits.len() clinically admissible curations* (#pct2(er.live_nonmono_hits.len(), er.n_curations_in_75_defective) of governed curations, spanning #er.n_defective_rs_with_live_hit/75 defective RuleSets) downgrade under offline literal evaluation of their gene's current CSpec `mainRules` and upgrade upon deleting one met pathogenic code. Classifying strictly by approval dates against current CSpec approval separates four chronological strata: *4 strictly post-approval curations* (_GFAP_ `2132009` approved 2026-08-17 and `16171` approved 2026-08-18 under `GN157 v1.0` approved 2026-08-03; _GAMT_ `2446459` and `1312506` approved 2025-12-10 under `GN026 v2.0` approved 2024-05-23), *1 same-day approval* (_LZTR1_ `2078744` approved 2024-12-03 alongside `GN094 v1.3`), *1 approved prior / published post* (_PTEN_ `7833` approved 2025-12-15, published 2026-06-26 vs `GN003 v3.2` approved 2026-04-06), and *22 historical pre-update curations* evaluated against current specifications (@tbl-live). Applying `repairGe` causes zero downgrades across all 28 curations, restores the curator's exact asserted tier on #er.repaired_ge_matches_assertion/28, and eliminates the VUS drop on all remaining 13 (which stay LP only where `VS >= 2` or asymmetric Strong buckets are absent). Notably, _GAMT_ `2446459` exposes a compound schema defect in `GN026 v2.0`: `PP3_Strong` is included in the `Likely Pathogenic` Strong bucket (`Strong == 1`) but omitted from the `Pathogenic` Strong bucket (`Strong >= 2`), causing two Strong codes (`PP3_Strong`, `PP4_Strong`) to collapse to VUS.

#figure(
  table(
    columns: (0.72fr, 0.56fr, 0.92fr, 1.50fr, 0.55fr, 0.55fr, 0.72fr, 0.52fr, 0.78fr),
    align: (left, left, left, left, left, left, left, left, left),
    table.hline(stroke: 1.1pt),
    [*ClinVar*], [*Gene*], [*CSpec (App.)*], [*Met Pathogenic Codes*], [*Assert.*], [*Lit.*], [*Drop 1*], [*`repairGe`*], [*Chronology*],
    table.hline(stroke: 0.6pt),
    [`2132009`], [_GFAP_], [`GN157` v1.0 (2026-08-03)], [`PM1, PM2_Sup, PS3_Mod, PS4`], [LP], [VUS], [`-PM1` -> LP], [LP], [Post (2026-08-17)],
    [`16171`], [_GFAP_], [`GN157` v1.0 (2026-08-03)], [`PM1, PS2_VS, PS3_VS, PS4`], [P], [LP], [`-PS2_VS` -> P], [P], [Post (2026-08-18)],
    [`2446459`], [_GAMT_], [`GN026` v2.0 (2024-05-23)], [`PM2_Sup, PM3_Sup, PM5, PP3_S, PP4_S`], [P], [VUS], [`-PP3_S` -> LP], [LP], [Post (2025-12-10)],
    [`2078744`], [_LZTR1_], [`GN094` v1.3 (2024-12-03)], [`PS1, PM3, PVS1_Mod, PM2_Sup`], [LP], [VUS], [`-PM3` -> LP], [LP], [Same-day (12-03)],
    [`7833`], [_PTEN_], [`GN003` v3.2 (2026-04-06)], [`PVS1, PS2_VS, PS4, PP1, PM2_Sup`], [P], [LP], [`-PS2_VS` -> P], [P], [App. prior / Pub. post],
    [`143406`], [_MECP2_], [`GN036` v7.0 (2026-12-02)], [`PVS1, PS2_VS, PS4, PM2_Sup`], [P], [VUS], [`-PS2_VS` -> P], [P], [Prior (2021-03-24)],
    [`3033`], [_ATM_], [`GN020` v1.6 (2026-09-18)], [`PVS1, PM3_VS, PM2_Sup, PM5_Sup`], [P], [VUS], [`-PM3_VS` -> P], [P], [Prior (2022-03-09)],
    table.hline(stroke: 1.1pt),
  ),
  caption: [*Representative 3-star ClinGen eRepo curations triggering offline literal CSpec non-monotonicity.* Suffix abbreviations: `_VS` = Very Strong, `_S` = Strong, `_Mod` = Moderate, `_Sup` = Supporting. `Assert.` shows the curator's published eRepo assertion; `Lit.` shows offline literal evaluation of the current CSpec JSON; `repairGe` shows evaluation after syntactic `==` -> `>=` repair. All 7 exact CSpec transcriptions and admissibility predicates ($A_v (T)$) are individually verified in Lean 4 (`Witnesses.lean`).]
) <tbl-live>

*VCI Source Code Audit (`PathogenicityCalculator.js`, commit `e8635c17`, #vc.total_lines lines).* Auditing ClinGen's VCI calculator confirms that VCI computes a suggested generic Richards 2015 classification (which expert curators may modify before approval) rather than executing VCEP CSpec JSON directly. Specifically: (1) lines `93, 95, 97` implement a hard-coded `pvs_count >= 2` Pathogenic branch that contradicts literal `GN001` CSpec JSON (`VUS` on `{PVS1, PS2_VS}`; Lean theorem `vci_vs_gn001_divergence`); (2) lines `137, 143` collapse any mixed pathogenic/benign evidence—including `BA1 + PP3`—to `Uncertain significance - conflicting evidence` (legacy 2015 behavior predating #ct("ghosh2018")[Ghosh et al., 2018]); and (3) `PathogenicityCalculator.js` lacks `Benign_Moderate` and `Benign_VeryStrong` branches (while `0` of #fmt_int(er.n_active_curations) active eRepo curations record those strengths, that absence may partly reflect VCI UI availability).

== Holdout Proxy-Labelled Dependence Analysis and the Pejaver-Cap Coverage Gap

Conditioning on final P/LP classifications that directly incorporate `PP3`, `PM1`, and `PM2` introduces incorporation bias. To remove *direct incorporation bias*, we construct two proxy ground-truth cohorts from #fmt_int(er.n_active_curations) active eRepo curations excluding `{PP3, BP4, PM2, PM1, PP2}` from label construction: (1) *Functional-Assay Proxy (`PS3` vs. `BS3`):* variants with experimentally damaging (`PS3`, $n_1 = #fmt_int(kf_pm1.n1)$) versus benign (`BS3`, $n_0 = #fmt_int(kf_pm1.n0)$) assays (exclusive of mixed `PS3+BS3`); and (2) *Holdout-Criteria Proxy:* variants reaching P/LP ($n_1 = #fmt_int(kh_pm1.n1)$) or B/LB ($n_0 = #fmt_int(kh_pm1.n0)$) strictly from the remaining criteria. Because observational curation registries can still exhibit assay-selection bias and gene/consequence composition confounding, we further test a progressive missense-only and *within-gene stratified* sensitivity ladder across all #st_mh.n_matched_genes genes having missense `PS3`, `BS3`, and `PM1` curations.

#figure(
  image("../figures/fig2_collider_free_kappa.pdf", width: 100%),
  caption: [*Proxy-labelled `PP3` dependence estimates, within-gene missense stratification, and Pejaver 2022 4-point ceiling coverage.* *A.* Bootstrap 95% CIs (5,000 replicates, #ct("efron1993")[Efron & Tibshirani, 1993], seed `20261217`) for $kappa_1 / kappa_0$ under functional (`PS3`/`BS3`) and holdout-criteria proxies, plus within-gene stratified missense `PP3 x PM1` across 32 matched genes (green diamond: 0.452 [0.334, 0.714]). Dashed line marks exact naive LR multiplication ($kappa_1 / kappa_0 = 1$, Theorem 4). *B.* Strength distribution of all 1,070 live 3-star eRepo curations combining `PP3 + PM1`: 984 (92.0%; 825 strictly below 4 pts, 159 at 4 pts) sit at or below Pejaver's 4-point ceiling.]
) <fig-kappa>

#figure(
  block({
    set table(inset: (x: 2.6pt, y: 2.2pt))
    show table: set text(size: 7.3pt)
    table(
      columns: (1.58fr, 1.24fr, 1.06fr, 0.48fr, 0.50fr, 1.28fr, 1.22fr),
      align: (left, right, right, right, right, right, right),
      table.hline(stroke: 1.1pt),
      [*Cohort / Pair*], [*$D=1$: $n_A, n_B, n_(A B)$ / $n_1$*], [*$D=0$: $n_A, n_B, n_(A B)$ / $n_0$*], [*$kappa_1$*], [*$kappa_0$*], [*$kappa_1 / kappa_0$ (95% CI)*], [*$Delta_"pts"$ (95% CI)*],
      table.hline(stroke: 0.6pt),
      [Func. `PP3 x PM1` (pooled)], [#kf_pm1.count_A_d1, #kf_pm1.count_B_d1, #kf_pm1.count_AB_d1/#kf_pm1.n1], [#kf_pm1.count_A_d0, #kf_pm1.count_B_d0, #kf_pm1.count_AB_d0/#kf_pm1.n0], [#fixed(kf_pm1.kappa_1, 3)], [#fixed(kf_pm1.kappa_0, 3)], [#fixed(kf_pm1.ratio_k1_over_k0, 3) [#fixed(kf_pm1.ratio_ci95.at(0), 3), #fixed(kf_pm1.ratio_ci95.at(1), 3)]], [+#fixed(kf_pm1.delta_tavtigian_pts, 2) [+#fixed(kf_pm1.delta_pts_ci95.at(0), 2), +#fixed(kf_pm1.delta_pts_ci95.at(1), 2)]],
      [  Missense only (pooled)], [#st_m.count_A_d1, #st_m.count_B_d1, #st_m.count_AB_d1/#st_m.n1], [#st_m.count_A_d0, #st_m.count_B_d0, #st_m.count_AB_d0/#st_m.n0], [#fixed(st_m.kappa_1, 3)], [#fixed(st_m.kappa_0, 3)], [#fixed(st_m.ratio_k1_over_k0, 3) [#fixed(st_m.ratio_ci95.at(0), 3), #fixed(st_m.ratio_ci95.at(1), 3)]], [+#fixed(st_m.delta_tavtigian_pts, 2) [+#fixed(st_m.delta_pts_ci95.at(0), 2), +#fixed(st_m.delta_pts_ci95.at(1), 2)]],
      [  Matched 32 genes (pooled)], [#st_mg.count_A_d1, #st_mg.count_B_d1, #st_mg.count_AB_d1/#st_mg.n1], [#st_mg.count_A_d0, #st_mg.count_B_d0, #st_mg.count_AB_d0/#st_mg.n0], [#fixed(st_mg.kappa_1, 3)], [#fixed(st_mg.kappa_0, 3)], [#fixed(st_mg.ratio_k1_over_k0, 3) [#fixed(st_mg.ratio_ci95.at(0), 3), #fixed(st_mg.ratio_ci95.at(1), 3)]], [+#fixed(st_mg.delta_tavtigian_pts, 2) [+#fixed(st_mg.delta_pts_ci95.at(0), 2), +#fixed(st_mg.delta_pts_ci95.at(1), 2)]],
      [  *Within-gene (32 genes)*], [obs #st_mh.obs_AB_d1 / exp #fixed(st_mh.exp_AB_d1, 1)], [obs #st_mh.obs_AB_d0 / exp #fixed(st_mh.exp_AB_d0, 1)], [#fixed(st_mh.kappa_1_strat, 3)], [#fixed(st_mh.kappa_0_strat, 3)], [*#fixed(st_mh.ratio_k1_over_k0, 3)* [#fixed(st_mh.ratio_ci95.at(0), 3), #fixed(st_mh.ratio_ci95.at(1), 3)]], [*+#fixed(st_mh.delta_tavtigian_pts, 2)* [+#fixed(st_mh.delta_pts_ci95.at(0), 2), +#fixed(st_mh.delta_pts_ci95.at(1), 2)]],
      [Func. `PP3 x PM2`], [#kf_pm2.count_A_d1, #kf_pm2.count_B_d1, #kf_pm2.count_AB_d1/#kf_pm2.n1], [#kf_pm2.count_A_d0, #kf_pm2.count_B_d0, #kf_pm2.count_AB_d0/#kf_pm2.n0], [#fixed(kf_pm2.kappa_1, 3)], [#fixed(kf_pm2.kappa_0, 3)], [#fixed(kf_pm2.ratio_k1_over_k0, 3) [#fixed(kf_pm2.ratio_ci95.at(0), 3), #fixed(kf_pm2.ratio_ci95.at(1), 3)]], [+#fixed(kf_pm2.delta_tavtigian_pts, 2) [+#fixed(kf_pm2.delta_pts_ci95.at(0), 2), +#fixed(kf_pm2.delta_pts_ci95.at(1), 2)]],
      [Func. `PM1 x PM2`], [#kf_m12.count_A_d1, #kf_m12.count_B_d1, #kf_m12.count_AB_d1/#kf_m12.n1], [#kf_m12.count_A_d0, #kf_m12.count_B_d0, #kf_m12.count_AB_d0/#kf_m12.n0], [#fixed(kf_m12.kappa_1, 3)], [#fixed(kf_m12.kappa_0, 3)], [#fixed(kf_m12.ratio_k1_over_k0, 3) [#fixed(kf_m12.ratio_ci95.at(0), 3), #fixed(kf_m12.ratio_ci95.at(1), 3)]], [+#fixed(kf_m12.delta_tavtigian_pts, 2) [#fixed(kf_m12.delta_pts_ci95.at(0), 2), +#fixed(kf_m12.delta_pts_ci95.at(1), 2)]],
      [Func. `PP3 x PP2`], [#kf_pp2.count_A_d1, #kf_pp2.count_B_d1, #kf_pp2.count_AB_d1/#kf_pp2.n1], [#kf_pp2.count_A_d0, #kf_pp2.count_B_d0, #kf_pp2.count_AB_d0/#kf_pp2.n0], [#fixed(kf_pp2.kappa_1, 3)], [#fixed(kf_pp2.kappa_0, 3)], [#fixed(kf_pp2.ratio_k1_over_k0, 3) [#fixed(kf_pp2.ratio_ci95.at(0), 3), #fixed(kf_pp2.ratio_ci95.at(1), 3)]], [+#fixed(kf_pp2.delta_tavtigian_pts, 2) [#fixed(kf_pp2.delta_pts_ci95.at(0), 2), +#fixed(kf_pp2.delta_pts_ci95.at(1), 2)]],
      [Holdout `PP3 x PM1`], [#kh_pm1.count_A_d1, #kh_pm1.count_B_d1, #kh_pm1.count_AB_d1/#kh_pm1.n1], [#kh_pm1.count_A_d0, #kh_pm1.count_B_d0, #kh_pm1.count_AB_d0/#kh_pm1.n0], [#fixed(kh_pm1.kappa_1, 3)], [#fixed(kh_pm1.kappa_0, 3)], [#fixed(kh_pm1.ratio_k1_over_k0, 3) [#fixed(kh_pm1.ratio_ci95.at(0), 3), #fixed(kh_pm1.ratio_ci95.at(1), 3)]], [+#fixed(kh_pm1.delta_tavtigian_pts, 2) [+#fixed(kh_pm1.delta_pts_ci95.at(0), 2), +#fixed(kh_pm1.delta_pts_ci95.at(1), 2)]],
      [Holdout `PP3 x PM2`], [#kh_pm2.count_A_d1, #kh_pm2.count_B_d1, #kh_pm2.count_AB_d1/#kh_pm2.n1], [#kh_pm2.count_A_d0, #kh_pm2.count_B_d0, #kh_pm2.count_AB_d0/#kh_pm2.n0], [#fixed(kh_pm2.kappa_1, 3)], [#fixed(kh_pm2.kappa_0, 3)], [#fixed(kh_pm2.ratio_k1_over_k0, 3) [#fixed(kh_pm2.ratio_ci95.at(0), 3), #fixed(kh_pm2.ratio_ci95.at(1), 3)]], [+#fixed(kh_pm2.delta_tavtigian_pts, 2) [+#fixed(kh_pm2.delta_pts_ci95.at(0), 2), +#fixed(kh_pm2.delta_pts_ci95.at(1), 2)]],
      [Holdout `PM1 x PM2`], [#kh_m12.count_A_d1, #kh_m12.count_B_d1, #kh_m12.count_AB_d1/#kh_m12.n1], [#kh_m12.count_A_d0, #kh_m12.count_B_d0, #kh_m12.count_AB_d0/#kh_m12.n0], [#fixed(kh_m12.kappa_1, 3)], [#fixed(kh_m12.kappa_0, 3)], [#fixed(kh_m12.ratio_k1_over_k0, 3) [#fixed(kh_m12.ratio_ci95.at(0), 3), #fixed(kh_m12.ratio_ci95.at(1), 3)]], [+#fixed(kh_m12.delta_tavtigian_pts, 2) [#fixed(kh_m12.delta_pts_ci95.at(0), 2), +#fixed(kh_m12.delta_pts_ci95.at(1), 2)]],
      [Holdout `PP3 x PP2`], [#kh_pp2.count_A_d1, #kh_pp2.count_B_d1, #kh_pp2.count_AB_d1/#kh_pp2.n1], [#kh_pp2.count_A_d0, #kh_pp2.count_B_d0, #kh_pp2.count_AB_d0/#kh_pp2.n0], [#fixed(kh_pp2.kappa_1, 3)], [#fixed(kh_pp2.kappa_0, 3)], [#fixed(kh_pp2.ratio_k1_over_k0, 3) [#fixed(kh_pp2.ratio_ci95.at(0), 3), #fixed(kh_pp2.ratio_ci95.at(1), 3)]], [#fixed(kh_pp2.delta_tavtigian_pts, 2) [#fixed(kh_pp2.delta_pts_ci95.at(0), 2), +#fixed(kh_pp2.delta_pts_ci95.at(1), 2)]],
      table.hline(stroke: 1.1pt),
    )
  }),
  caption: [*Class-conditional dependence estimates ($kappa_1 / kappa_0$) with exact 2x2 counts and within-gene missense stratification.* Translating $kappa_1 / kappa_0$ to Tavtigian points via $Delta_"pts" = log(kappa_0 / kappa_1) / log(350^(1/8))$ assumes assigned criterion odds match empirical likelihood ratios. Within-gene stratification sums observed versus expected co-occurrences within each of 32 genes having missense `PS3`, `BS3`, and `PM1` (yielding $kappa_1 / kappa_0 = 0.452$, 95% CI [0.334, 0.714]).]
) <tbl-kappa>

As @tbl-kappa and @fig-kappa A show, `PP3 x PM1` exhibits substantial benign-class co-occurrence enrichment ($kappa_0 = #fixed(kf_pm1.kappa_0, 3)$ vs. $kappa_1 = #fixed(kf_pm1.kappa_1, 3)$, $kappa_1 / kappa_0 = #fixed(kf_pm1.ratio_k1_over_k0, 3)$, +#fixed(kf_pm1.delta_tavtigian_pts, 2) points under pooled functional truth). Crucially, restricting strictly to missense variants (#fixed(st_m.ratio_k1_over_k0, 3)), then to the #st_mh.n_matched_genes matched genes (#fixed(st_mg.ratio_k1_over_k0, 3)), and finally computing the *within-gene stratified* expected-count estimator yields *$kappa_1 / kappa_0 = #fixed(st_mh.ratio_k1_over_k0, 3)$ (95% CI [#fixed(st_mh.ratio_ci95.at(0), 3), #fixed(st_mh.ratio_ci95.at(1), 3)], +#fixed(st_mh.delta_tavtigian_pts, 2) points)*—confirming that gene/consequence composition accounts for only part of the pooled effect (roughly 0.43 points), while substantial within-gene benign-hotspot enrichment persists (for example, in _TP53_, 4/6 `BS3+PM1` missense variants trigger `PP3` versus 17/77 overall). Holdout-criteria estimates are more extreme (0.146 for `PP3 x PM1`; 0.336 for `PP3 x PM2`), partly reflecting exclusion coupling (`PVS1`/`PP3`, `PM2`/`BA1`), while `PM1 x PM2` and `PP3 x PP2` span 1.0 under both definitions (with wide intervals for `PP3 x PP2`).

*The 92.0% Pejaver-Cap Coverage Gap.* ClinGen SVI calibration guidance (#ct("pejaver2022")[Pejaver et al., 2022]) caps combined `PP3 + PM1` evidence at Strong (4 Tavtigian points). Among all #fmt_int(er.pejaver_total) live 3-star eRepo curations combining `PP3` and `PM1`, only *#er.pejaver_cap_active_gt4 (#pct1(er.pejaver_cap_active_gt4, er.pejaver_total))* exceed 4 points (@fig-kappa B). The remaining *#fmt_int(er.pejaver_cap_inactive_le4) curations (#pct1(er.pejaver_cap_inactive_le4, er.pejaver_total))*—#er.pejaver_cap_lt4 strictly below 4 points (`PP3_Sup + PM1_Mod`: 437; `PP3_Sup + PM1_Sup`: 316; `PP3_Mod + PM1_Sup`: 72) and #er.pejaver_cap_eq4 at exactly 4 points (`PP3_Mod + PM1_Mod`)—sit where a flat 4-point ceiling leaves recorded weights unchanged. Note that our binary-presence $kappa_1 / kappa_0$ estimates are pooled across strength tiers and predictors rather than calibrated per strength bin, so they motivate strength-stratified joint calibration rather than uniform subtraction.

== ClinVar Reproducibility Audit (`6.9M` SCVs) and Ophthalmic Mendelian Genes

Streaming all #fmt_int(cv.total_scvs) ClinVar submissions in `submission_summary.txt.gz` (SHA-256 `6ab90edcbad0...`) identifies #fmt_int(cv.pure_code_scvs) submissions (#pct2(cv.pure_code_scvs, cv.total_scvs)) whose `Description` field consists purely of a structured ACMG/AMP code list paired with a 5-tier germline assertion. Comparing standard Richards 2015 (including `PVS >= 2`) against standard Tavtigian 2020 (`-1` as Likely Benign), #fmt_int(cv.richards_vs_tavtigian_discordant)/#fmt_int(cv.pure_code_scvs) (#pct2(cv.richards_vs_tavtigian_discordant, cv.pure_code_scvs)) change classification (versus #fmt_int(er.richards_vs_tavtigian_discordant_neg1_lb)/#fmt_int(er.n_active_curations), #pct2(er.richards_vs_tavtigian_discordant_neg1_lb, er.n_active_curations), in 3-star eRepo).

#figure(
  image("../figures/fig3_clinvar_stratification.pdf", width: 100%),
  caption: [*ClinVar pure structured-code reproducibility audit (51,210 SCVs; 1,741 unreproducible, 3.40%).* *A.* Top 8 exact mismatches between reported ClinVar clinical significance and Richards 2015 / Tavtigian 2020 evaluation (allowing both `PM2` Moderate/Supporting and `-1` as LB or VUS); 1,147/1,741 (65.9%) of top-8 mismatches are same-direction adjacent tiers (`LB<->B`, `LP<->P`), whereas 208 (11.9%) report P/LP with VUS code lists. *B.* Unreproducible SCVs across a curated 39-gene ophthalmic Mendelian disease panel (21/345 pure-code SCVs across 10 genes, including retinal, anterior-segment, albinism, and optic-neuropathy genes).]
) <fig-clinvar>

Allowing all eight standard rule variants simultaneously (Richards with/without `PVS >= 2`, Tavtigian with `-1` as LB or VUS, and `PM2` as Moderate or Supporting), *#fmt_int(cv.unreproducible_strict)/#fmt_int(cv.pure_code_scvs) submissions (#pct2(cv.unreproducible_strict, cv.pure_code_scvs))* cannot be reproduced from their reported criterion lists (@fig-clinvar A). A deterministic 200-sample parser audit (100 flagged unreproducible + 100 concordant controls, seed `20261217`, checking unique-base syntax programmatically) verified *100/100* clean parses in the unreproducible stratum and *100/100* in the concordant stratum (exact #ct("clopper1934")[Clopper & Pearson, 1934] 95% CI [0.9638, 1.0000] each). Parse correctness verifies syntactic extraction, not clinical error: submitters may omit strength modifiers, apply gene-specific VCEP rules, or record overrides outside the summary string. Indeed, normalizing by pure-code volume shows wide inter-laboratory rate variation around the 3.40% baseline: Mayo Clinic Laboratories accounts for the largest volume (977/34,588 pure-code SCVs, *2.82%*, below baseline), whereas Montreal Heart Institute (189/2,840, *6.65%*) and National & Kapodistrian University of Athens (159/839, *18.95%*) exhibit elevated rates. Within a 39-gene ophthalmic Mendelian disease panel (spanning inherited retinal degenerations, glaucoma, optic atrophy, aniridia, and albinism; full list in receipts), #cv.ophth_ird_unreproducible_scvs/#cv.ophth_ird_pure_scvs pure-code SCVs across 10 genes (_ABCA4_, _TYR_, _PAX6_, _NR2E3_, _USH2A_, _WFS1_, _CEP290_, _RP2_, _TCF4_, _OPA1_) are unreproducible (@fig-clinvar B).

= Reproducibility, Open-Source Tooling (`cspec-lint`), and Verification

We release `cspec-lint` (`tool/cspec_lint.py`), a zero-dependency Python CLI that parses individual CSpec JSON files or full registry snapshots, checks `mainRules` monotonicity under $A_v (S)$ and `pointRules` interval soundness, emits minimal admissible counterexamples, and applies `--repair` (`repairGe` on `mainRules` and restoring `<=` in Rule 4 `pointRules`), verifying `0/90` and `0/54` post-repair syntactic defects. All 32 theorems in `GenomeLogic` compile under Lean 4.33.1 with zero `sorry`, standard axioms only (`propext`, `Classical.choice`, `Quot.sound`), and pass the standalone `leanchecker` verifier with exit code 0. An independent second Python implementation (`verifier/independent_verify_genomelogic.py`, sharing no code with the primary audit or `cspec-lint`) re-hashed all four raw inputs and independently reproduced all 77 registry, witness, post-repair, eRepo, dependence, stratified missense, ClinVar, and VCI checks with *0 discrepancies*.

= Related Work

Prior studies quantified inter-laboratory ACMG/AMP discordance (#ct("amendola2016")[Amendola et al., 2016]\; #ct("harrison2017")[Harrison et al., 2017]), formalized the Bayesian point framework (#ct("tavtigian2018")[Tavtigian et al., 2018]\; #ct("tavtigian2020")[Tavtigian et al., 2020]), refined population and functional thresholds (#ct("whiffin2017")[Whiffin et al., 2017]\; #ct("ghosh2018")[Ghosh et al., 2018]\; #ct("aboutayoun2018")[Abou Tayoun et al., 2018]\; #ct("brnich2020")[Brnich et al., 2020]), automated counting rules in InterVar (#ct("li2017")[Li & Wang, 2017]), and calibrated computational predictors such as REVEL (#ct("ioannidis2016")[Ioannidis et al., 2016]), BayesDel (#ct("feng2017")[Feng, 2017]), and AlphaMissense (#ct("cheng2023")[Cheng et al., 2023]\; #ct("pejaver2022")[Pejaver et al., 2022]). Our work adds formal proof-assistant analysis of CSpec rule semantics and conservative envelope dichotomy, a full-registry structural audit revealing 19/23 non-monotone `mainRules` templates and 15/54 `pointRules` operator inversions, and within-gene stratified dependence estimates for `PP3 x PM1` beneath Pejaver's 4-point ceiling.

= Limitations, Discussion, and Recommendations

*Limitations.* Three boundaries govern interpretation. First, ClinGen's production VCI runs `PathogenicityCalculator.js` (as an editable suggestion) rather than evaluating published CSpec JSON directly; we name no production clinical laboratory engine currently executing `pointRules` JSON, so the 75/90 and 15/54 defects expose published registry files, downstream parsers, and upcoming point-based pipelines rather than proving misclassification in human VCEP curations. Second, our `51,210`-SCV ClinVar audit spans `0.74%` of submissions that export bare structured code strings; unreproducible records reflect reporting-to-rule gaps rather than confirmed clinical error. Third, our within-gene stratified `PP3 x PM1` estimate (0.452, 95% CI [0.334, 0.714]) controls for direct incorporation bias and gene/consequence mix, but observational `PS3`/`BS3` assay ascertainment can still induce residual selection bias, and pooled eRepo `PP3` aggregates multiple predictors across strength tiers.

*Recommendations.* Three targeted engineering controls address these findings directly: (1) integrate `cspec-lint` into the `cspec.genome.network` publication pipeline to block `==` non-monotonicity and `pointRules` interval inversions (immediately patching `GN009`, `GN019`, `GN104`, `GN165`, and 11 other specifications by restoring `<=` in Rule 4); (2) replace a flat 4-point `PP3 + PM1` ceiling with *strength-stratified, bounded subadditive joint calibration*—never reducing a pair below $max("pts"_A, "pts"_B)$, avoiding the monotonicity violation that a flat subtraction would introduce on 909/1,070 curations; and (3) deploy automated pre-submission rule consistency checks for structured ACMG code lists submitted to ClinVar.

= References

#set text(size: 8.4pt)
#entry("aboutayoun2018")[Abou Tayoun, A. N., Pesaran, T., DiStefano, M. T., et al. (2018). Recommendations for interpreting the loss of function PVS1 ACMG/AMP variant criterion. _Human Mutation_, 39(11), 1517–1524.]
#entry("amendola2016")[Amendola, L. M., Jarvik, G. P., Leo, M. C., et al. (2016). Performance of ACMG-AMP variant-interpretation guidelines among nine laboratories in the Clinical Sequencing Exploratory Research Consortium. _American Journal of Human Genetics_, 98(6), 1067–1076.]
#entry("brnich2020")[Brnich, S. E., Abou Tayoun, A. N., Couch, F. J., et al. (2020). Recommendations for application of the functional evidence PS3/BS3 criterion using the ACMG/AMP sequence variant interpretation framework. _Genome Medicine_, 12, 3.]
#entry("cheng2023")[Cheng, J., Novati, G., Pan, J., et al. (2023). Accurate proteome-wide missense variant effect prediction with AlphaMissense. _Science_, 381(6664), eadg7492.]
#entry("clopper1934")[Clopper, C. J., & Pearson, E. S. (1934). The use of confidence or fiducial limits illustrated in the case of the binomial. _Biometrika_, 26(4), 404–413.]
#entry("demoura2021")[de Moura, L., & Ullrich, S. (2021). The Lean 4 theorem prover and programming language. _CADE-28_, LNCS 12699, 625–635.]
#entry("efron1993")[Efron, B., & Tibshirani, R. J. (1993). _An Introduction to the Bootstrap_. Chapman & Hall/CRC.]
#entry("feng2017")[Feng, B.-J. (2017). PERCH: A unified framework for disease gene prioritization (BayesDel). _Human Mutation_, 38(3), 243–251.]
#entry("ghosh2018")[Ghosh, R., Harrison, S. M., Rehm, H. L., et al. (2018). Updated recommendation for the benign stand-alone ACMG/AMP criterion. _Human Mutation_, 39(11), 1525–1530.]
#entry("harrison2017")[Harrison, S. M., Dolinsky, J. S., Knight Johnson, A. E., et al. (2017). Clinical laboratories collaborate to resolve differences in variant interpretations submitted to ClinVar. _Genetics in Medicine_, 19(10), 1096–1104.]
#entry("ioannidis2016")[Ioannidis, N. M., Rothstein, J. H., Pejaver, V., et al. (2016). REVEL: An ensemble method for predicting the pathogenicity of rare missense variants. _American Journal of Human Genetics_, 99(4), 877–885.]
#entry("landrum2020")[Landrum, M. J., Chitipiralla, S., Brown, G. R., et al. (2020). ClinVar: improvements to accessing data. _Nucleic Acids Research_, 48(D1), D835–D844.]
#entry("li2017")[Li, Q., & Wang, K. (2017). InterVar: Clinical interpretation of genetic variants by the 2015 ACMG-AMP guidelines. _American Journal of Human Genetics_, 100(2), 267–280.]
#entry("pejaver2022")[Pejaver, V., Byrne, A. B., Feng, B.-J., et al. (2022). Calibration of computational tools for missense variant pathogenicity classification and ClinGen recommendations for PP3/BP4 criteria. _American Journal of Human Genetics_, 109(12), 2163–2177.]
#entry("richards2015")[Richards, S., Aziz, N., Bale, S., et al. (2015). Standards and guidelines for the interpretation of sequence variants: a joint consensus recommendation of the ACMG and AMP. _Genetics in Medicine_, 17(5), 405–424.]
#entry("tavtigian2018")[Tavtigian, S. V., Greenblatt, M. S., Harrison, S. M., et al. (2018). Modeling the ACMG/AMP variant classification guidelines as a Bayesian classification framework. _Genetics in Medicine_, 20(9), 1054–1060.]
#entry("tavtigian2020")[Tavtigian, S. V., Harrison, S. M., Boucher, K. M., & Biesecker, L. G. (2020). Fitting a naturally scaled point system to the ACMG/AMP variant classification guidelines. _Human Mutation_, 41(10), 1734–1737.]
#entry("whiffin2017")[Whiffin, N., Minikel, E., Walsh, R., et al. (2017). Using high-resolution variant frequencies to empower clinical genome interpretation. _Genetics in Medicine_, 19(10), 1151–1158.]
