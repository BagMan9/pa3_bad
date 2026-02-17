# Minimum for class

Assignments
```
a = 5
b = 3
```

Operators: 
```

+ - * / ^

a = 5 - 3

b = b - a
```

Functions?

```
p b
p 5
```


# My Potential additions


Have runtime inputs < This should be relatively easy

Arbitrary functions

Comparisons / control structures
 - If
 - For
 - While

Types w/ operators

Would like to be able to do matrix multiplication


# Data Structures

Need:
 - Operator
    - At least binary
    - Unary for print
 - Expr defs
    - var decls
    - assignment
    - ref?
    - Operations? (Computations?)
 - Graph building / program

# Expr
cdecl = closure decl (func, control structures)
func = pure, control= impure
func = xop
function calling is also basically a ref with different rules
maybe have functions act more like macros directly
model '=' as operator?

```
<expr> : <decl> | <assign> | <comp> | [<cdecl>]
<decl> : 'i' {allowed characters}:: creates <lval>
<lval> : {declared_symbol}
<assign> : <lval> '=' <ref>
<ref> : <immediate> | <lval> | <comp> | '(' <comp> ')'
<immediate> : {valid type format}
<comp> : <binop> | <unop> | [<xop>]
<binop> : <ref> <validbinop> <ref>
<validbinop> : '+' | '-' | '*' | '/' | '^' | [to add]
<unop> : <fname> <ref> :: use for p
```


`(?P<expr>(?P<decl>(?:i) [A-z])|(?P<assign>)`

## Other useful things

- Debug mode (print f after every operation?)

# Path
New lines denote statement ends

Probably use {} for closure a la C
Load in ->lines -> tokenize line ->

