# The algorithms of math

Ten modules of `ext/math`, for derivatives, primes, counting, polynomials, roots, integrals, differential equations, curves through points, least squares and distributions.

```
import ext/math.integrate { simpson }

fn main() =
  let i = simpson(x => x * x, 0.0, 3.0)
  print(i.value)
```

Each module stands alone. A function that may fail takes a named exit, and an argument that makes no sense is a `bug`. What can be long, such as the primes or the steps of an equation, is yielded one at a time, so a loop takes as much as it wants.

## Modules

| Module | What it holds |
| --- | --- |
| `math.dual` | Derivatives, by numbers that carry their slope |
| `math.primes` | Primes, factors, congruences |
| `math.combinatorics` | Orders, choices, splittings and their counts |
| `math.polynomial` | Polynomials with operators, their roots, interpolation |
| `math.roots` | Zeros, fixed points and minima of functions |
| `math.integrate` | Integrals with an estimate of the error |
| `math.ode` | Differential equations, step by step |
| `math.interpolate` | Lines and splines through points |
| `math.regression` | Least squares |
| `math.distributions` | Densities, chances, quantiles, samples |

## Derivatives

```
pub data Dual =
  (value: Float, slope: Float)

pub fn variable(x: Float): Dual
pub fn constant(x: Float): Dual
pub fn derivative(f: Dual -> Dual,
                  x: Float): Float
pub fn gradient(f: List<Dual> -> Dual,
                at: List<Float>)
    : List<Float>
pub fn newton(f: Dual -> Dual,
              start: Float,
              tolerance: Float = 1e-12,
              steps: Int = 50): Float
    | noConverge
```

- A `Dual` is a value with its derivative. A function written for `Dual` works out both, so the derivative has no step size and no error but rounding.
- `+`, `-`, `*`, `/` and `**` take two `Dual`, or a `Dual` and a `Float` on either side. A literal stands beside them as it is.
- The functions are `sqrt`, `exp`, `ln`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `sinh`, `cosh`, `tanh` and `abs`. Each has the name of its twin in `std/math`.
- Loops and branches work as in any function. A branch asks for `x.value`: a `Dual` has no order.
- `gradient` calls the function once for each variable.
- `newton` finds a root as the one of `math.roots` does, and needs no derivative.
- A slope may be infinite, as that of `sqrt` at 0. The slope of `abs` at 0, where there is none, is 0.

```
import ext/math.dual as dual

dual.derivative(x => x * x * x, 2.0)
// 12.0
dual.gradient(v => v[0] * v[0] * v[1],
              [3.0, 5.0])
// [30.0, 9.0]
let r = dual.newton(
  x => dual.cos(x) - x, 1.0)
// 0.7390851332151607
```

## Primes

```
pub fn primesUpTo(limit: Int): List<Int>
pub fn primes(limit: Int = ...)
    needs Yield<Int>
pub fn factor(n: Int): List<(Int, Int)>
pub fn divisors(n: Int): List<Int>
pub fn totient(n: Int): Int
pub fn mobius(n: Int): Int
pub fn crt(pairs: List<(Int, Int)>)
    : (Int, Int) | noSolution
pub fn primitiveRoot(p: Int): Int
    | notPrime
```

- `primesUpTo` gives a list. `primes` yields the same numbers, and its memory grows only with the root of the largest prime taken. With no limit it goes on until the loop leaves.
- `factor` gives each prime with its power. It takes every `Int` above zero.
- `crt` takes a remainder and its modulus in each pair. It gives the smallest number that fits all of them, and the modulus of the answer. A modulus that does not fit an `Int` is a `bug`.
- A number below 1 is a `bug` in `factor`, `divisors`, `totient` and `mobius`.

```
factor(360)   // [(2, 3), (3, 2), (5, 1)]
crt([(2, 3), (3, 5), (2, 7)])
// (23, 105)

for p in primes()
  if p > 100 then break
  print(p)
```

## Orders, choices and splittings

```
pub fn permutations<T>(xs: List<T>)
    needs Yield<List<T>>
pub fn combinations<T>(xs: List<T>, k: Int)
    needs Yield<List<T>>
pub fn subsets<T>(xs: List<T>)
    needs Yield<List<T>>
pub fn product<T>(lists: List<List<T>>)
    needs Yield<List<T>>
pub fn partitions(n: Int)
    needs Yield<List<Int>>
pub fn compositions(n: Int)
    needs Yield<List<Int>>
pub fn nextPermutation<T>(xs: List<T>)
    : List<T> | last needs Ord<T>
pub fn permutation<T>(xs: List<T>, k: Int)
    : List<T> | none
pub fn catalan(n: Int): BigInt
pub fn stirling(n: Int, k: Int): BigInt
pub fn bell(n: Int): BigInt
```

- `permutations` goes through the places of the items, so equal items give equal orders. `nextPermutation` compares the items, so no order comes twice.
- `permutation(xs, k)` is the order that `permutations` yields with the number `k`, counted from 0.
- `partitions` has the largest part first. In `compositions` another order is another way.
- `stirling` is of the second kind: the ways to put `n` things in `k` groups.

```
toList { combinations([1, 2, 3], 2) }
// [[1, 2], [1, 3], [2, 3]]
toList { partitions(4) }.size   // 5
```

## Polynomials

```
pub codata Whole<T> =
  .whole(n: Int): T

pub opaque data Polynomial<T> = ...

pub fn polynomial<T>(cs: List<T>)
    : Polynomial<T>
    needs Whole<T>, Eq<T>
```

- The coefficients are given with the one of the power 0 first.
- `+`, `-`, `*` and `**` work on polynomials over `Int`, `Float` and `BigInt`, and over a type of your own that has the operators and a given of `Whole`. A number times a polynomial works too.
- `/`, `%` and `divRem` are for a type that divides with no remainder, as `Float`.
- `p.at(x)` is the value at `x`. `compose(p, q)` puts `q` in for the variable of `p`.
- `p.coefficients`, `p.degree`, `p.derivative` and `p.integral` say what they give. The zero polynomial has the degree -1.
- `p.realRoots` gives the real roots of a polynomial over `Float`, each once. Two roots that the rounding of the coefficients hides from each other count as one.
- `realRoots` takes the coefficients as rounded. From a degree of about 38 this may hide roots that lie near one another. For exact coefficients, `p.realRoots(0.0)` finds these too.
- `commonDivisor` counts small remainders as zero, since floats round.
- `through(points)` is the polynomial through the points, and `lagrange(points, x)` its value at `x`. Two points with one x take the exit `repeated`.

```
let p = polynomial([1, -1, 3])
print(p)              // 3x^2 - x + 1
print(p.at(2))        // 11
print(p.derivative)   // 6x - 1
print(p * p)
// 9x^4 - 6x^3 + 7x^2 - 2x + 1
```

## Roots and minima

```
pub fn bisect(f: Float -> Float,
              from: Float, to: Float,
              tolerance: Float = 1e-12)
    : Float | noBracket
```

- `brent(f, from, to)` is the one to take when the root lies between two known points. `bisect` is slower and simpler.
- `newton(f, slope, start)` needs the derivative, and the one of `math.dual` works it out. `secant(f, first, second)` does without.
- `fixedPoint(f, start)` finds the `x` that `f` gives back.
- The tolerance is a distance, `1e-12` when it is not given. Near a large root, whose `Float`s lie further apart, a step of the last digit ends the search.
- `minimum(f, from, to)` finds the lowest point of a function with one valley.
- `noBracket` is taken when the function has the same sign at both ends, and `noConverge` when the steps are used up.

```
let r = brent(x => x * x - 2, 0.0, 2.0)
// 1.4142135623731364, within the
// tolerance of the square root of 2
```

## Integrals

```
pub data Integral =
  (value: Float, error: Float)

pub fn adaptive(f: Float -> Float,
                from: Float, to: Float,
                tolerance: Float = 1e-10,
                depth: Int = 50)
    : Integral | noConverge
```

- `adaptive` halves a piece only where the function needs it. `romberg` is for a smooth function.
- `trapezoid`, `simpson` and `gaussLegendre` take a number of pieces and always give an answer.
- `error` is the method's own estimate.

```
let i = simpson(x => 4 / (1 + x * x),
                0.0, 1.0)
i.value   // 3.141592653589795
```

## Differential equations

```
pub fn rk4(
    f: (Float, List<Float>) -> List<Float>,
    from: Float, to: Float,
    start: List<Float>, step: Float)
    needs Yield<(Float, List<Float>)>
```

- `f` gives the slope of each value at a time and a state.
- `euler`, `midpoint` and `rk4` take steps of one length. The last one is shorter when it must be.
- `rk45` picks its steps itself, from a tolerance. It takes `tooSmall` when the state grows without end.

```
// a spring: the place and the speed
for (t, y) in rk4((_, y) => [y[1], -y[0]],
                  0.0, 10.0, [1.0, 0.0], 0.1)
  print("{t:.1} {y[0]:.3}")
```

## Curves through points

```
pub fn linear(
    points: List<(Float, Float)>): Curve
pub fn spline(
    points: List<(Float, Float)>): Curve
pub fn at(c: Curve, x: Float): Float
    | outside
pub fn slopeAt(c: Curve, x: Float): Float
    | outside
```

- The x of the points ascend. Points out of order are a `bug`.
- `spline` is the natural cubic spline.

```
let c = spline([(0.0, 0.0), (1.0, 1.0),
                (2.0, 0.0)])
c.at(0.5)   // 0.6875
```

## Least squares

```
pub fn fitLine(
    points: List<(Float, Float)>): Line
    | degenerate
pub fn fitPolynomial(
    points: List<(Float, Float)>,
    degree: Int): List<Float>
    | degenerate
pub fn rSquared(
    points: List<(Float, Float)>,
    f: Float -> Float): Float
    | degenerate
```

- `degenerate` means that the points do not fix an answer, as when they all have the same x.
- `fitPolynomial` is best for a degree up to about 10. The coefficients belong to the powers of `x` itself. For x far from 0, as years, they are large and cancel in the sum: subtract the middle of the x first.
- `polynomial` makes a polynomial from the list that `fitPolynomial` gives.

```
let l = fitLine(points)
let r2 = rSquared(points, x => l.at(x))
```

## Distributions

```
pub codata Distribution<D => X> =
  .density(d: D, x: X): Float
  .chanceUpTo(d: D, x: X): Float
  .chanceAbove(d: D, x: X): Float
  .sample(d: D): X needs Random
  .mean(d: D): Float
  .variance(d: D): Float
```

- The distributions are `normal`, `exponential` and `uniform` over `Float`, and `binomial` and `poisson` over `Int`.
- Their types are `Normal`, `Exponential`, `Uniform`, `Binomial` and `Poisson`.
- `density` is the chance itself for whole numbers. `chanceUpTo` is the chance of a value or less.
- `chanceAbove` is the chance of more than a value. It keeps its digits far out, where `1 - chanceUpTo` is 0. A distribution of a program's own may leave it out.
- `quantile(d, p)` is the value that a share `p` lies at or below, for the three over `Float`. It takes `outside` when `p` is not between 0 and 1.
- A program that imports this module allows `Random` in its manifest, as the [README](../README.md) shows.
- `samples(d, n)` draws `n` values under the effect `Random`.
- A sample of `binomial` takes a step for each try, and one of `poisson` a step for each event.

```
let d = normal(170.0, 8.0)
d.chanceUpTo(180.0)   // 0.894
d.chanceAbove(250.0)  // 7.6e-24
d.quantile(0.5)       // 170.0
with Random = systemRandom()
let xs = samples(d, 1000)
```

## Prelude

The list is empty: each name is imported from its module.
