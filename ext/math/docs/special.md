# math.special

The error function, the gamma and beta functions, their incomplete forms and the Bessel functions, on `Float`.

```
import ext/math.special as special
```

It is a module of the package `ext/math`. Without `as` its prefix is `math.special`.

```
special.erf(0.5)
// 0.5204998778130465
special.gamma(0.5)
// 1.772453850905516
special.besselJ0(2.5)
// -0.04838377646819801
```

No function has an exit or a `bug`. Outside its domain a function gives a NaN or an infinity, and the text of each says which. A NaN gives a NaN, and `gammaSign` of a NaN is 1.

## The error function

```
pub fn erf(x: Float): Float
pub fn erfc(x: Float): Float
```

- `erf(x)` is the integral of `2 / sqrt(pi) * exp(-t * t)` for `t` from 0 to `x`. It goes from -1 to 1.
- `erfc(x)` is `1 - erf(x)`. It keeps its digits where `erf(x)` is near 1.

```
1.0 - special.erf(10.0)
// 0.0
special.erfc(10.0)
// 2.088487583762545e-45
```

### Their inverses

```
pub fn erfInv(p: Float): Float
pub fn erfcInv(q: Float): Float
```

- `erfInv(p)` is the `x` with `erf(x)` equal to `p`, for a `p` from -1 to 1. At -1 and 1 it is the infinity of that sign.
- `erfcInv(q)` is the `x` with `erfc(x)` equal to `q`, for a `q` from 0 to 2. It is the infinity at 0 and the negative infinity at 2.
- Outside their domains both give a NaN.
- For a `p` near 1, take `erfcInv(1 - p)` with `1 - p` computed on its own. It has more digits, down to the smallest `Float`.

```
special.erfInv(0.5)
// 0.4769362762044699
special.erfcInv(1.0e-300)
// 26.209469960516124
```

## The gamma function

```
pub fn gamma(x: Float): Float
pub fn lnGamma(x: Float): Float
pub fn gammaSign(x: Float): Int
```

- `gamma(n)` is the factorial of `n - 1` for a whole `n` above zero.
- `gamma` is an infinity above 171.6243769563027.
- `lnGamma(x)` is the natural logarithm of the absolute value of `gamma(x)`. It has a value where `gamma` is too large for a `Float`.
- `gammaSign(x)` is the sign of `gamma(x)`, 1 or -1. With `lnGamma` it gives back what the absolute value loses.

```
special.gamma(5.0)
// 24.0
special.lnGamma(1000.0)
// 5905.220423209181
special.gamma(-0.5)
// -3.5449077018110318
special.gammaSign(-0.5)
// -1
```

At the points where the gamma function has no value:

| `x` | `gamma` | `lnGamma` | `gammaSign` |
| --- | --- | --- | --- |
| `0.0` | infinity | infinity | 1 |
| `-0.0` | negative infinity | infinity | -1 |
| a negative whole number | NaN | infinity | 1 |
| the infinity | infinity | infinity | 1 |
| the negative infinity | NaN | infinity | 1 |

### Digamma

```
pub fn digamma(x: Float): Float
```

`digamma(x)` is the derivative of `ln(gamma(x))`. It is minus Euler's constant at 1. It is zero at 1.4616321449683623 and once between each two poles below zero.

```
special.digamma(1.0)
// -0.5772156649015329
special.digamma(-2.5)
// 1.103156640645243
```

It has poles where the gamma function has them. `0.0` gives the negative infinity, which is the limit from above, and `-0.0` gives the infinity. A negative whole number and the negative infinity give a NaN.

## The beta function

```
pub fn beta(a: Float, b: Float): Float
pub fn lnBeta(a: Float, b: Float): Float
```

- `beta(a, b)` is `gamma(a) * gamma(b) / gamma(a + b)`. It has a value where the gamma functions are too large for a `Float`.
- `lnBeta(a, b)` is its natural logarithm. It has a value where `beta` is too small.
- `a` and `b` are above zero. An argument below zero gives a NaN.
- A zero gives an infinity: in `beta` with the sign of the zero, in `lnBeta` the positive one.
- An infinity gives 0 in `beta` and the negative infinity in `lnBeta`. A zero with an infinity gives a NaN.

```
special.beta(2.0, 3.0)
// 0.08333333333333333
special.beta(300.0, 300.0)
// 4.9343262639989395e-182
special.lnBeta(2000.0, 3000.0)
// -3367.6843821531884
```

## The incomplete gamma functions

```
pub fn gammaP(a: Float, x: Float): Float
pub fn gammaQ(a: Float, x: Float): Float
```

- `gammaP(a, x)` is the integral of `t ** (a - 1) * exp(-t)` for `t` from 0 to `x`, over `gamma(a)`. It goes from 0 to 1.
- `gammaQ(a, x)` is `1 - gammaP(a, x)`. Each keeps its digits where it is small, which the subtraction would lose.
- `a` is above zero and `x` is from 0 up. Anything else gives a NaN, and so do two infinities.

```
special.gammaP(2.0, 1.0)
// 0.26424111765711533
1.0 - special.gammaP(2.0, 100.0)
// 0.0
special.gammaQ(2.0, 100.0)
// 3.757276735781044e-42
```

They are the chances of two common distributions. The chance that a Poisson count of the mean `m` is at most `k` is `gammaQ(k + 1, m)`. The chance that a chi-squared value of `n` degrees is at most `x` is `gammaP(n / 2, x / 2)`.

## The incomplete beta function

```
pub fn betaInc(a: Float, b: Float,
               x: Float): Float
pub fn betaIncUpper(a: Float, b: Float,
                    x: Float): Float
```

- `betaInc(a, b, x)` is the integral of `t ** (a - 1) * (1 - t) ** (b - 1)` for `t` from 0 to `x`, over `beta(a, b)`. It goes from 0 to 1.
- `betaIncUpper(a, b, x)` is `1 - betaInc(a, b, x)`. Each keeps its digits where it is small.
- `betaIncUpper(a, b, x)` is `betaInc(b, a, 1 - x)` too, but `1 - x` may round.
- `a` and `b` are above zero and `x` is from 0 to 1. Anything else gives a NaN, and so do two infinities.
- The number of steps grows with the square root of the smaller of `a` and `b`, up to 1e10. From there on it is small.

```
special.betaInc(2.0, 3.0, 0.5)
// 0.6875
special.betaIncUpper(2.0, 30.0, 0.75)
// 2.0383000842727483e-17
```

The chance of at most `k` successes in `n` tries of the chance `p` is `betaIncUpper(k + 1, n - k, p)`, for a `k` below `n`.

## Bessel functions

```
pub fn besselJ0(x: Float): Float
pub fn besselJ1(x: Float): Float
pub fn besselJ(n: Int, x: Float): Float

pub fn besselY0(x: Float): Float
pub fn besselY1(x: Float): Float
pub fn besselY(n: Int, x: Float): Float
```

- `besselJ` is the function of the first kind and `besselY` the one of the second kind, both of the whole order `n`. The names with 0 and 1 are the orders 0 and 1.
- `besselJ(-n, x)` and `besselJ(n, -x)` are `-besselJ(n, x)` for an odd `n`, and `besselJ(n, x)` for an even one. `besselY(-n, x)` follows the same rule.
- `besselY` is the negative infinity at zero, and a NaN for a negative `x`.
- All of them are 0 at the positive infinity.
- `besselJ` and `besselY` take a number of steps that grows with `n`. An order outside `-2147483647..=2147483647` gives a NaN.

```
special.besselJ(3, 2.5)
// 0.2166003910391135
special.besselY(3, 2.5)
// -0.7560554967536708
special.besselY0(0.0)
// the negative infinity
```

## The same result everywhere

The functions are written in Sendurel, with the same steps on every machine.

`erf`, `erfc`, `gamma`, `lnGamma`, `gammaSign` and the Bessel functions follow the C code of FreeBSD's `lib/msun`, and give the same bits as that code. The authors of the C state for `gamma` an error below 0.9 of the last place for `x` above zero, and saw at most 4 below zero.

The others are written from published formulas, and most of their sums hold twice the digits of a `Float`:

- `beta`, `lnBeta`, `digamma` and `betaInc` give the nearest `Float` nearly always, and otherwise the one beside it. `gammaP` and `gammaQ` do so for an `a` below 200.
- `gammaP` and `gammaQ` for a larger `a` are within 2 of the last place.
- `erfInv` and `erfcInv` are within 3 of the last place.
- `digamma` and `lnBeta` keep their digits near the points where they are zero. The error there is within one of the last place or 1e-26, whichever is larger.

These are measured errors, not proven ones.
