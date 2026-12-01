# Archive integrity

The full development archive has SHA-256 `f1cb97a84d29194cf54e618e543f4b1ed610e4cce2facec6b914b16e8d312ad3`, matching the checksum committed before confirmation. The final publication replaces a truncated transport copy of that ZIP with the complete 7,070,731-byte file. The controller, protocol, source hashes and experimental records are unchanged by this transport repair.

All newly published record archives are ordinary ZIP files containing disjoint complete contract records. Their local ZIP integrity checks pass. Each uploaded Git blob SHA is checked against the independently computed SHA of its exact bytes before the final tree is committed. `ARTIFACT_SHA256SUMS.txt` provides end-to-end archive checksums.

Boundary outcomes and unsuccessful development attempts are preserved. The paper's narrower reporting scope does not remove those records or replace any acquired seed.

The earlier `rl_revision/RL_Development_Archive.zip` is also re-uploaded to match its existing published SHA-256 `f6f261e2392368564696bb6b61d7d04f1403e747a2f17c181b60898fad3ce059`. The complete 9,743,003-byte source file is unchanged; its Git blob SHA is `6a17cefc3c5ac121440231793af4fa925c5105b4`. This corrects the previously mismatched transport copy without changing development outcomes.
