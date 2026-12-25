# fang (Blood port)

This directory is a Blood-language port of fang. The original Rattle sources in `src/` are unchanged.

Build (Blood compiler on `PATH`, Clang 16+):

```sh
cd blood
blood pkg lock
blood build fang.main -o fng
```

The binary is `fng`. See `RESULTS.md` for the compiler pin, correctness counts, and measurements.
