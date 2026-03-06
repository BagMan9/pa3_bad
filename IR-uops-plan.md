# Program Generic Components

## Meta
 - Types - u?i{8,16,32,64}; f{16,32,64}; char (utype); ptr variants
    - Char / generic bytes may have longer implicit types for bitwise operations 
 - Declarations
 - Casting

## Basic Ops
- (f)add
- (f)sub
- (f)mul
- (f)div
- mod
- Bitwise
 - AND
 - OR
 - NOT
 - XOR
 - L/R shift

## "Complex" Ops

- (f?)exp
- (sq?)root
- invert
...

## Control Flow
- if / else / else if (latter is easy composition of previous 2)
- while / for (latter is syntactic sugar / easier use of former)
- function calling

## Memory
- Arrays
 - Access
 - Creation
 - String is particular form of array
- Pointers

### IR Keywords

Float compatible:
 - add
 - sub
 - mul
 - div
 - exp (impl root?)

Float only:

 - 1/x?


Bitwise (and, or, not, xor, l/r shift)

mod?

branch ({g,l}{e,t}, ne)

# Optimization

## "Generic" Optimization Examples

- Vectorized addition / mult
- Reverse graph building
- Constant Folding
- Loop unrolling

## How to represent

Regex like matching with "basic" (potentially complex) ops?

Like Vectorized add is

```
MATCH(

STATIC_ADDEND: TRUE | FALSE,

OPERATION: fadd{4n + k | n >= 1}
)
```

# Structures

## Language Def

> How to cleanly define full frontend from simple type?
> How to cleanly define full backend from simple type?

Language Enum:

Name(Match string, abstract_operation, value [comptime or static?], location [comptime])


## Frontend

```
Language -> IR
```

### Tokens

Not a ton to change conceptually, but underlying business logic needs to change probably (creation, data structure)

Need:
 - Generic Closure Defs
 - Control flow defs
 - Function defs

### Program Nodes <-- This is what defines my abstract operations, I think


#### Operations -> map to IR, give OR be parse node, typed

ADD(type, type) { Op(num_inputs, [types], symbol, ) }
SUB(type, type)
MUL(type, type)
DIV(type, type)
EXP(type, type)
PRINT(any)
IF(boolexpr, codeblock)
ELSE(boolexpr, codeblock)


TYPENAME(declname, litdef)

META:
FUNCDEF(label, return type, args... [tuple of type, label(?)])

How to encode typed operations in an efficient manner

Creation likely needs change

### Program Tree + Semantic Validity

Unsure where this goes, but will likely need dedicated edge types

Will need type checking here

How to handle typedef'ing?

Custom structures?

### IR Gen

Can directly output or go from IR data structure -> backend directly


## Backend



```
IR -> Target
```


