import sys

from tokenizer import CharStream, RichFile, Tokenizer

if __name__ == "__main__":
    filep = sys.argv[1]
    file = RichFile(filep)
    s = CharStream(file)
    Tokenize = Tokenizer(s)
    tokens = Tokenize.tokenize()
    with open(sys.argv[2], "w") as of:
        for t in tokens:
            _ = of.write(str(t) + "\n")
    # stream = TokenStream(tokens)
    # ast = AST(LANGUAGE["keywords"])
    # res = ast.parse(tokens)
    # for p in res:
    #     print(p)
