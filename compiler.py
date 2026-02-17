import sys

from lang_types import LANGUAGE, TokenStream
from parser import AST
from pretty import pretty_str
from tokenizer import CharStream, RichFile, Tokenizer

if __name__ == "__main__":
    filep = sys.argv[1]
    file = RichFile(filep)
    s = CharStream(file)
    Tokenize = Tokenizer(s)
    tokens = Tokenize.tokenize()

    stream = TokenStream(tokens)
    ast = AST(LANGUAGE["keywords"])
    res = ast.parse(tokens)
    # for t in res:
    #     pretty_print(t)
    with open(sys.argv[2], "w") as of:
        for t in res:
            _ = of.write(pretty_str(t) + "\n")
