"""Bounded polynomial arithmetic and symbolic calculus without eval."""
import ast
from fractions import Fraction
MAX_DEGREE=12
def add(a,b):
    c=a.copy()
    for k,v in b.items(): c[k]=c.get(k,Fraction(0))+v
    return checked(c)
def checked(a):
    if any(k>MAX_DEGREE or v.numerator.bit_length()>512 or v.denominator.bit_length()>512 for k,v in a.items()):
        raise ValueError("Expression exceeds calculation limits")
    return {k:v for k,v in a.items() if v}
def mul(a,b):
    c={}
    for i,v in a.items():
        for j,w in b.items(): c[i+j]=c.get(i+j,Fraction(0))+v*w
    return checked(c)
def parse(n):
    if isinstance(n,ast.Constant) and type(n.value) is int and abs(n.value)<=10**12:
        return {0:Fraction(n.value)}
    if isinstance(n,ast.Name) and n.id=="x": return {1:Fraction(1)}
    if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
        return {k:(-v if isinstance(n.op,ast.USub) else v) for k,v in parse(n.operand).items()}
    if isinstance(n,ast.BinOp):
        a,b=parse(n.left),parse(n.right)
        if isinstance(n.op,ast.Add): return add(a,b)
        if isinstance(n.op,ast.Sub): return add(a,{k:-v for k,v in b.items()})
        if isinstance(n.op,ast.Mult): return mul(a,b)
        if isinstance(n.op,ast.Div) and set(b)=={0} and b[0]: return checked({k:v/b[0] for k,v in a.items()})
        if isinstance(n.op,ast.Pow) and isinstance(n.right,ast.Constant) and type(n.right.value) is int and 0<=n.right.value<=12:
            c={0:Fraction(1)}
            for _ in range(n.right.value): c=mul(c,a)
            return c
    raise ValueError("Unsupported expression; use integers, x, +, -, *, / by constants, and ** with small nonnegative integer powers")
def calculate(expression,operation):
    if not isinstance(expression,str) or not 1<=len(expression.strip())<=300: raise ValueError("Invalid expression length")
    try: tree=ast.parse(expression.strip(),mode="eval")
    except (SyntaxError,ValueError,RecursionError): raise ValueError("Invalid expression") from None
    if sum(1 for _ in ast.walk(tree))>100: raise ValueError("Expression too complex")
    p=checked(parse(tree.body))
    if operation=="differentiate": p=checked({k-1:v*k for k,v in p.items() if k})
    elif operation=="integrate": p=checked({k+1:v/(k+1) for k,v in p.items()})
    elif operation=="solve_linear":
        if any(k>1 for k in p): raise ValueError("Only linear equations equal to zero are supported")
        if not p.get(1): return "all real numbers" if not p else "no solution"
        return "x = "+str(-p.get(0,Fraction(0))/p[1])
    elif operation!="simplify": raise ValueError("Unsupported operation")
    result=" + ".join(str(v)+(("*x" if k==1 else "*x**"+str(k)) if k else "") for k,v in sorted(p.items(),reverse=True)) or "0"
    return result+(" + C" if operation=="integrate" else "")
