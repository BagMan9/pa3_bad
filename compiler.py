import sys
from pathlib import Path

from lang_types import LANGUAGE, TokenStream
from parser import AST
from pretty import pretty_str
from semantic import semanticanalysis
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
    with open(Path(sys.argv[2]), "w") as f:
        semanticanalysis(res)
        for n in res:
            f.write(pretty_str(n))
            f.write("\n")
        # code = codegen(res)
        # codewrite(code, Path("./test.out"))
