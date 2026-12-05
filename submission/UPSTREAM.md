# SDK submission

Target: `gosh-sh/avm-sdk`, base source
`072352bac1c682505625d60ed6b92ce6618db63c` (AVM SDK 0.6.8).
The patch adds `examples/access-pass` and an entry in the examples index.
It uses the SDK's own wallet and guest crate; it does not duplicate them.

```bash
git apply --check /path/to/AVM-Access-Pass-SDK-0.6.8.patch
git apply /path/to/AVM-Access-Pass-SDK-0.6.8.patch
bash examples/access-pass/scripts/check.sh /path/to/avm-sdk-linux-x86_64 /path/to/access-pass-local.json
```

Standalone and upstream-layout builds produced the same 41,672-byte WASM:
`da6af29e654a8eba94acbc6cf58db473ce5363b16245440b9efc5e6910ee1b30`
(SHA-256). Their local journeys both passed with an observed peak of
131,072 bytes across 22 guest observations, including replay. The declared
memory cap is 393,216 bytes, not the measured peak.

Suggested PR title: **Add AVM Access Pass example with scoped and expiring grants**

Suggested description: Adds a Rust SDK example for delegated wallet permissions without handing out
the owner key. Access uses a full authenticated DApp/account address, scope,
execution-time expiry and generation. The local stand verifies a real
cross-DApp Wallet→Access Pass call, expected rejections without state changes
and replay. See the accompanying evidence for exact scope and results.
