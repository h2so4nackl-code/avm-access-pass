# Access Pass PQ budget pilot

The build job compiles and tests the PR. A second job, on a fresh GitHub-hosted
runner, checks out the original verified pilot commit
`da19e33d5aba4b2bf9d03513985f992586899ddc`. It reads the budget policy,
reference report, measurement code and behavioral fixture from that checkout.
Only six freshly built files from the build job cross this boundary: the
WASM, ABI and descriptor for Access Pass and for its wallet. Candidate source,
CI scripts, policies, replacement reports and native binaries are not copied.
The meter creates new observations for the two candidate WASM modules.

The 25% minimum memory margin, +10% FUEL delta and +one WASM page delta are
pilot policy, not official network limits. The pinned reference describes
SDK 0.6.8 and the 11-call, 26-input local replay, not Falcon or Mainnet.

This does not make the check tamper-proof: before requiring it for merge,
ensure the **workflow definition and changes to the pinned commit** are
controlled by trusted reviewers or an externally required workflow. An
editable workflow in a PR cannot itself be a security boundary. This PR
changes no repository permissions, branch protection, upstream PR or
deployment.
