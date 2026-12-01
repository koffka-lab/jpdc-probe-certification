# Transport configuration provenance

The pinned kernel configuration has SHA-256 `a3d4ca3e2a1b8cd86ed458b9fd8887e0420f58c05f32d4f32197edd82323c037`. Relevant entries are:

```text
CONFIG_TCP_CONG_CUBIC=y
CONFIG_DEFAULT_TCP_CONG="cubic"
CONFIG_MPTCP=y
```

The minimal guest startup and frozen setup scripts do not select a different TCP congestion-control algorithm. CUBIC is therefore the configured default for this experiment; this is configuration-based provenance, not a separately recorded per-subflow runtime congestion-control query. The ordinary kernel MPTCP scheduler is used. The earlier Reno–BBR factorial is a separate host experiment and is not an acquisition-control sweep for this four-path guest. No cross-variant performance conclusion is inferred.
