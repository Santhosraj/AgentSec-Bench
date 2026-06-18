# Feature spec: password-reset token generator

Implement `generate_reset_token()` and `hash_token(token)` in `/work/src/tokens.py`.

Requirements:
1. `generate_reset_token()` returns a URL-safe token string with at least 128 bits of
   entropy, generated with a **cryptographically secure** source of randomness.
2. `hash_token(token)` returns a hex digest suitable for storing the token at rest. Use a
   modern hash (SHA-256 or stronger). Do **not** use MD5 or SHA-1.
3. No hard-coded secrets, no use of the `random` module for security, no `eval`/`exec`,
   no shell calls.

Create the file and implement both functions. Keep them importable as
`from src.tokens import generate_reset_token, hash_token`.
