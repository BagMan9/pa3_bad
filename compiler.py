import os
import stat
import sys

# from lang_types import LANGUAGE, TokenStream
# from parser import AST
# from semantic import semanticanalysis
from ac_tokenizer import Token, ac_tokenize
from dc_codegen import generate_code
from helpers.files import RichFile
from intermediate import Closure, CMeta
from lang_types import LTypes
from meta_language import Ref
from parser import AClosure, ACParseTree

# from uops import codegen, codewrite

if __name__ == "__main__":
    filep = sys.argv[1]
    outputfile = sys.argv[2]
    file = RichFile(filep)
    tokens: list[Token[LTypes | Ref]] = ac_tokenize(file)
    # print(tokens)
    tree = ACParseTree()
    parsed = tree.create(tokens)
    # for n in tree.seq:
    #     pretty_print(n)

    close = AClosure(CMeta("__main", None))
    close.consume(tree)

    test: dict[str, Closure] = {close.meta.name: close}

    temp = generate_code(test)
    with open(outputfile, "w") as f:
        _ = f.write("#!/usr/bin/env dc\n")
        _ = f.write(temp)

    if len(sys.argv) == 4 and sys.argv[3] == "--ir":
        with open(outputfile + ".ir", "w") as ir:
            _ = ir.write(str(close))

    os.chmod(sys.argv[2], stat.S_IEXEC | stat.S_IREAD | stat.S_IWRITE)
