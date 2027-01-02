# math

Fields of math beyond the calculator of `std/math`.

```
import ext/math.special as special
```

The package is in the group `ext`. The module `math` itself holds nothing. Each field is a module of its own, and is imported by its name. Without `as`, the prefix is the whole name, as `math.special`.

| Module | What it has |
| --- | --- |
| [math.special](docs/special.md) | the error function and its inverse, the gamma and beta functions with their incomplete forms, digamma, the Bessel functions |
| [math.linalg](docs/linalg.md) | a matrix with its sizes in the type, `Mat<R, C>`, and [the decompositions](docs/decompositions.md) of a matrix of `std/math`: QR, Cholesky, least squares, eigenvalues, singular values |
| [math.matrix](docs/matrix.md) | matrices and vectors over any number type, with exact solutions over a `Rational` |
| [math.dual](docs/algorithms.md) | derivatives with no rule written by hand |
| [math.primes](docs/algorithms.md) | primes, factors and congruences |
| [math.combinatorics](docs/algorithms.md) | orders, choices and splittings, and their counts |
| [math.polynomial](docs/algorithms.md) | polynomials in one variable |
| [math.roots](docs/algorithms.md) | where a function is zero or lowest |
| [math.integrate](docs/algorithms.md) | the area under a function |
| [math.ode](docs/algorithms.md) | differential equations |
| [math.interpolate](docs/algorithms.md) | lines and splines through points |
| [math.regression](docs/algorithms.md) | lines and polynomials by least squares |
| [math.distributions](docs/algorithms.md) | distributions of chance |
| [math.space](docs/space.md) | vectors, matrices of 4 by 4 and quaternions for 3D graphics, over `F32` |
| [math.statistics](docs/statistics.md) | weighted, geometric and harmonic mean, and the mode |

```
special.erf(0.5)    // 0.5204998778130465
special.gamma(5.0)  // 24.0
special.beta(2.0, 3.0)
// 0.08333333333333333
```

A program that imports `math.distributions` allows the effect `Random`, since that module draws samples. The others use no effect, and need no `allow`:

```
[dependencies]
"ext/math" = { version = "0.1",
               allow = ["Random"] }
```

`std/math` has the functions on floats and integers that most programs use. `std/stats` has the mean and its kin, and `std/numerics` the number types.
