# Additional operational diagnostics

`stopping_reasons.csv` decomposes every workflow by its recorded terminal reason.
No reason is relabelled as another stopping mechanism and failed acquisition
remains charged. The two budget strata are not pooled to hide successful-case
overhead.

`renewal_diagnostics.csv` is an exploratory accounting calculation, not another
frozen success test or an observed field renewal rate. For control expenditure
C, joint expenditure J, common renewal expense H and renewal fraction f, the
ratio of average saved expenditure to average control expenditure is
`(mean(C)-mean(J))/(mean(C)+f*mean(H))`. The reported boundary solves this
expression for the stated reference percentage. Paired blocks are bootstrapped
10,000 times; intervals are descriptive and not multiplicity adjusted.

Boundaries remain unclipped: negative values mean the reference percentage is
not attained even without renewal, and values above one mean it persists over
the entire 0–1 range of this accounting interpolation. This is not a guarantee
for any contract, an estimate of a real evidence-expiry process or a prediction
under changing outcome laws. Each renewal uses the measured historical prefix;
unannounced drift is not detected. The calculation assumes the same renewal
expense is required by every compared method. Secondary traffic sums paths 2–4.
