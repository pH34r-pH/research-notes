# Public formal checkpoints

This page connects mathematical results used in the research notes to their public Lean proofs. Each checkpoint states the result in ordinary language, explains why it matters to the research, and keeps the scientific interpretation separate from what the theorem itself establishes.

## LIB-SPH-002 / FRM-000020 — normalization derivative anisotropy

**Statement.** For nonzero `x`, the derivative of `x / ||x||` annihilates the radial direction. Perturbations orthogonal to `x` are scaled by `1 / ||x||`; at unit radius they are preserved to first order.

**Research use.** This gives an exact version of the radial/tangent distinction that motivated later mechanism tests. Normalization is locally anisotropic rather than treating every perturbation direction equally.

**Boundary.** The theorem does not identify radial variation with nuisance information or tangent variation with semantics in a learned representation.

**Used in:** [007 — Derive before training](../../notebooks/007_derive_before_training.ipynb), [008 — What does the sphere actually do?](../../notebooks/008_frozen_mechanism_tests.ipynb)

**Proof:** [Anisotropy.lean](https://github.com/pH34r-pH/theorem-library/blob/0d8b81f81d5fd75fecdd8bd125288e55b8b992c8/TheoremLibrary/Geometry/Sphere/Anisotropy.lean) · [Normalization.lean](https://github.com/pH34r-pH/theorem-library/blob/0d8b81f81d5fd75fecdd8bd125288e55b8b992c8/TheoremLibrary/Geometry/Sphere/Normalization.lean) · [NormDerivative.lean](https://github.com/pH34r-pH/theorem-library/blob/0d8b81f81d5fd75fecdd8bd125288e55b8b992c8/TheoremLibrary/Geometry/Sphere/NormDerivative.lean)

## LIB-SPH-003 / FRM-000021 — scale-invariant loss geometry

**Statement.** Let `x` be nonzero and let the loss be differentiable at the normalized point `x / ||x||`. Composing this loss with exact normalization removes first-order radial sensitivity at `x`. For a step orthogonal to `x`, the initial angular velocity scales with inverse radius. An inverse-square factor requires an additional inverse-radius scaling in the step itself.

**Research use.** These results separate consequences that follow directly from normalization from stronger claims about optimization or learning dynamics.

**Boundary.** They do not imply that a particular optimizer follows an idealized update, or that normalization improves generalization or task performance.

**Used in:** [007 — Derive before training](../../notebooks/007_derive_before_training.ipynb), with later mechanism context in [008](../../notebooks/008_frozen_mechanism_tests.ipynb)

**Proof:** [ScaleInvariantLoss.lean](https://github.com/pH34r-pH/theorem-library/blob/0d8b81f81d5fd75fecdd8bd125288e55b8b992c8/TheoremLibrary/Geometry/Sphere/ScaleInvariantLoss.lean) · [NormalizationGradient.lean](https://github.com/pH34r-pH/theorem-library/blob/0d8b81f81d5fd75fecdd8bd125288e55b8b992c8/TheoremLibrary/Geometry/Sphere/NormalizationGradient.lean)

## LIB-SPH-001/005 / FRM-000023 — positive-scale quotient and radial-memory boundary

**Statement.** Positive rescalings of a nonzero proposal produce the same normalized state. Once proposal radius has been erased at that boundary, deterministic downstream computation starting only from the normalized state cannot determine which positive rescaling produced it.

**Research use.** This identifies one specific kind of information that normalization genuinely discards and gives a precise boundary for radial-memory explanations.

**Boundary.** Upstream computation can encode information previously associated with radius into direction before normalization. The result therefore does not say that every piece of information ever carried by magnitude disappears from the complete recurrence.

**Used in:** [008 — What does the sphere actually do?](../../notebooks/008_frozen_mechanism_tests.ipynb)

**Proof:** [RadialMemory.lean](https://github.com/pH34r-pH/theorem-library/blob/0d8b81f81d5fd75fecdd8bd125288e55b8b992c8/TheoremLibrary/Geometry/Sphere/RadialMemory.lean)

(frm-000133-normalization-spectrum)=
## FRM-000133 — normalization spectrum

**Statement.** At a nonzero vector `x` in a finite-dimensional real inner-product space, the derivative of `x / ||x||` has one radial zero mode and equal gain `1 / ||x||` in all tangent directions. Its kernel, range, rank, and singular values can therefore be characterized exactly.

**Research use.** This turns the qualitative radial/tangent picture into an exact spectral statement and clarifies what one-step normalization can and cannot selectively contract.

**Boundary.** A spectrum for one local derivative does not determine the spectrum or behavior of a finite-horizon recurrent Jacobian product.

**Runtime applicability is unmeasured.** A normalization implementation can
return a constant direction below an epsilon cutoff, giving zero local
tangential gain on that branch. Masked rows can bypass normalization entirely.
The pinned applicability record includes a synthetic example and the
denominators needed to interpret future branch counts. Historical applicability
remains unknown until the observations are tied to an exact operator revision,
dtype, cutoff and mask policy, and eligible population. [Applicability record](https://github.com/pH34r-pH/theorem-library/blob/b3b1d28c060566702922fc1bab9a9001d21b94a2/docs/applicability/frm-000133.json)

**Used in:** [007](../../notebooks/007_derive_before_training.ipynb) and [008](../../notebooks/008_frozen_mechanism_tests.ipynb)

**Proof.** [TheoremLibrary.Geometry.Sphere.normalization_singularValues](https://github.com/pH34r-pH/theorem-library/blob/950b48d502015daa1c648b5ce7a3b72eee367995/TheoremLibrary/Geometry/Sphere/NormalizationSpectrum.lean#L90-L96)

[Claim evidence record](../claim-evidence.json)

## FRM-000149 — composition and gradient boundaries

**Statement.** Suppose a producer has derivative `J` and nonzero output `y`. Exact normalization of that output removes an input perturbation `v` to first order exactly when `J v` lies in the span of `y`. The gradient identities for a loss composed with normalization require the corresponding gradient at the normalized point.

**Research use.** These are boundary results: they prevent a true statement about the normalization operator from being applied automatically to an entire learned recurrence.

**Boundary.** The surrounding network can mix directions before or after normalization, so local radial annihilation does not imply global radial irrelevance.

**Used in:** [008 — What does the sphere actually do?](../../notebooks/008_frozen_mechanism_tests.ipynb)

**Proof:** [NormalizationComposition.lean](https://github.com/pH34r-pH/theorem-library/blob/0d8b81f81d5fd75fecdd8bd125288e55b8b992c8/TheoremLibrary/Geometry/Sphere/NormalizationComposition.lean) · [NormalizationGradient.lean](https://github.com/pH34r-pH/theorem-library/blob/0d8b81f81d5fd75fecdd8bd125288e55b8b992c8/TheoremLibrary/Geometry/Sphere/NormalizationGradient.lean)

## Following a checkpoint

The notebook gives the local explanation needed to follow the research. This index records the statement, research use, and boundary in one place. The linked Lean source is the machine-checkable mathematical version for readers who want to inspect the exact assumptions or proof.

Additional stable formal results can be added here as they become part of the public research narrative.
