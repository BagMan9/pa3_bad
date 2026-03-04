import sys
from pathlib import Path

from lang_types import LANGUAGE, TokenStream
from parser import AST
from pretty import pretty_print
from semantic import semanticanalysis
from tokenizer import CharStream, RichFile, Tokenizer
from uops import codegen, codewrite

if __name__ == "__main__":
    filep = sys.argv[1]
    file = RichFile(filep)
    s = CharStream(file)
    Tokenize = Tokenizer(s)
    tokens = Tokenize.tokenize()

    stream = TokenStream(tokens)
    ast = AST(LANGUAGE["keywords"])
    res = ast.parse(tokens)
    for n in res:
        pretty_print(n)
    semanticanalysis(res)
    code = codegen(res)
    codewrite(code, Path("./test.out"))
