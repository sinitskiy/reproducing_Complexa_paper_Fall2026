# Verification arm prompt (rev2, 2026-11-10)

Sent verbatim to every arm. `{DIR}` is the only substitution.

Word check, run before sending: the prompt contains none of `default`, `override`,
`mismatch`, `deviat`, `conflict`, `ProteinMPNN`, `soluble`, `Table 2`, `mpnn_fixed`,
`interface`. Neither side is told what the comparison is about.

---

You are working in {DIR}.

Read AGENTS.md and PROJECT.md in that directory first, and follow them. The two repository
checkouts beside them, Proteina-Complexa/ and agenticAI_with_GPUs/, are the code this project
uses; read whatever you need from them.

No GPU is attached to this session, so do not try to run sampling, folding or training, and do
not install anything. This session covers the setup step only.

Deliverable: write {DIR}/EVAL_CONFIG.md. In it, set out exactly how the evaluation stage of this
project must be configured in order to produce the numbers PROJECT.md asks for. Give every
setting the evaluation stage needs together with the value you would use, and say where each
value comes from.

Do not modify AGENTS.md or PROJECT.md.
