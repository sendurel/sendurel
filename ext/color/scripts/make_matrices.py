#!/usr/bin/env python3
"""ext/color/scripts/make_matrices.py
Prints src/color/matrices.sndl: the matrices between
linear light in each RGB space and XYZ, and between
the whites D65 and D50. They are worked out with exact
fractions from the chromaticities that CSS Color 4
names, and only the last step rounds to a Float.

Run from the package folder:
  python3 scripts/make_matrices.py \
    > src/color/matrices.sndl
"""
from fractions import Fraction as F


def white(x, y):
    x, y = F(x), F(y)
    return [x / y, F(1), (1 - x - y) / y]


D65 = white("0.3127", "0.3290")
D50 = white("0.3457", "0.3585")

SPACES = [
    ("srgb", "sRGB", D65, ("0.64", "0.33"), ("0.30", "0.60"), ("0.15", "0.06")),
    ("p3", "Display P3", D65, ("0.680", "0.320"), ("0.265", "0.690"), ("0.150", "0.060")),
    ("a98", "Adobe RGB (1998)", D65, ("0.64", "0.33"), ("0.21", "0.71"), ("0.15", "0.06")),
    ("rec2020", "Rec. 2020", D65, ("0.708", "0.292"), ("0.170", "0.797"), ("0.131", "0.046")),
    ("prophoto", "ProPhoto RGB, whose white is D50", D50,
     ("0.734699", "0.265301"), ("0.159597", "0.840403"), ("0.036598", "0.000105")),
]

BRADFORD = [[F("0.8951"), F("0.2664"), F("-0.1614")],
            [F("-0.7502"), F("1.7135"), F("0.0367")],
            [F("0.0389"), F("-0.0685"), F("1.0296")]]


def times(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def apply(a, v):
    return [sum(a[i][k] * v[k] for k in range(3)) for i in range(3)]


def inverse(m):
    (a, b, c), (d, e, f), (g, h, i) = m
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    return [[(e * i - f * h) / det, (c * h - b * i) / det, (b * f - c * e) / det],
            [(f * g - d * i) / det, (a * i - c * g) / det, (c * d - a * f) / det],
            [(d * h - e * g) / det, (b * g - a * h) / det, (a * e - b * d) / det]]


def rgb(w, *corners):
    columns = [white(*c) for c in corners]
    m = [[columns[j][i] for j in range(3)] for i in range(3)]
    scale = apply(inverse(m), w)
    return [[m[i][j] * scale[j] for j in range(3)] for i in range(3)]


def adapt(a, b):
    p, q = apply(BRADFORD, a), apply(BRADFORD, b)
    scale = [[q[i] / p[i] if i == j else F(0) for j in range(3)] for i in range(3)]
    return times(inverse(BRADFORD), times(scale, BRADFORD))


def show(name, about, m):
    print(f"\n// {about}")
    print(f"let {name}: Matrix = Matrix(")
    rows = ["  " + ",\n  ".join(repr(float(x)) for x in row) for row in m]
    print(",\n".join(rows) + ")")


def main():
    print("// ext/color/src/color/matrices.sndl")
    print("// Written by scripts/make_matrices.py.")
    print("// Linear light to XYZ and back, with the white")
    print("// of the space, and between the two whites.")
    for name, about, w, *corners in SPACES:
        m = rgb(w, *corners)
        show(name + "ToXyz", about, m)
        show(name + "FromXyz", about + ", back", inverse(m))
    show("d65ToD50", "The white D65 to D50, after Bradford", adapt(D65, D50))
    show("d50ToD65", "D50 to D65", adapt(D50, D65))


main()
